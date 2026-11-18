"""GLI v1.0 mode rules: flash, nowcast and official-with-missing-inputs prints (pure).

Every rule here is read from the ``[modes]`` tables of the methodology file (D-17, D-32,
K38 S7, S8; working readings approved only at G2). There is no second formula path: a mode
print builds its levels, growth and pillar signals with the same stage functions as
``pipeline.compute_monthly`` (``aggregate_inputs``, ``dollar_index_monthly``,
``aggregate_levels``, ``growth``, ``pillar_signals``), forms every z through
``stages.apply_yardstick`` and takes the headline, sub-scores and bands from the same
``headline``, ``subscore`` and ``band_of``. What this module adds is only what the mode
tables define: the publication filter, the reference-month value of each input, the carry
rule, the frozen yardstick, the fresh-weight share, the degraded lists and the inputs hash.

* ``published_on`` / ``publication_dates`` / ``pseudo_real_time``: an observation is used at
  an as-of date only if its publication rule puts it on or before that date. History is
  current vintage, so a past as-of print is pseudo-real-time (D-13, D-32).
* ``carry_level``: ``L_last * exp(gbar * h)``, ``gbar`` the average monthly log growth of the
  last ``carry_months`` months.
* ``compute_print``: ``kind`` is ``official``, ``flash`` or ``nowcast``. Flash and nowcast
  freeze the yardstick (stage-one and stage-two medians and MADs) at the latest official
  month computable at the as-of date and use ECB reference rates for the reference month's
  synthetic dollar index; official uses H.10 and the standard window ending at the reference
  month. A missing input is carried and named; a partly observed input is named; an input
  older than ``staleness_cutoff_days`` is named (``carried``, ``partial``, ``stale``).
* ``inputs_canonical`` / ``inputs_hash``: ARCHITECTURE "Inputs hash (idempotent prints)":
  canonical JSON (sorted keys, no whitespace) of the methodology hash, the mode, the period,
  the as-of date (flash and nowcast only) and the consumed observations as
  ``[obs_date, repr(float(value))]``; never a computed float.

Pure: no file, network or clock access; ``hashlib`` and ``json`` are used for the hash only.
Research tooling, not the ``gli`` package (K36). The dollar pillar is the "synthetic dollar
index" (D8).
"""

from __future__ import annotations

import hashlib
import json
import math
from datetime import date, timedelta

import numpy as np
import pandas as pd

from . import pipeline, stages

KINDS = ("official", "flash", "nowcast")
PSEUDO_LABEL = "pseudo-real-time, current vintage"
SDI = "synthetic_dollar_index"  # the name of the dollar pillar's unit in the carried, partial and stale lists
_WEEKDAYS = pipeline._WEEKDAYS


# -- publication rules -------------------------------------------------------------------


def _publication_rule(series_id, params):
    """The ``publication`` table of an input series, an H.10 rate or an ECB reference rate."""
    for spec in params["inputs"].values():
        if spec["series_id"] == series_id:
            return spec["publication"]
    for table in ("fx_series", "fx_series_ecb"):
        spec = params.get(table, {}).get(series_id)
        if spec is not None:
            return spec["publication"]
    raise ValueError(f"{series_id}: no publication rule in the methodology file")


def series_needed(params):
    """Series ids a mode print reads: the inputs, the six H.10 members and the ECB reference rates."""
    ids = [spec["series_id"] for spec in params["inputs"].values()]
    ids += [member["series_id"] for member in params["dollar_index"]["members"]]
    ids += list(params.get("fx_series_ecb", {}))
    return list(dict.fromkeys(ids))


def _iso(value):
    return value.isoformat() if isinstance(value, date) else str(value)


def _day(obs_date):
    if len(obs_date) != 10:
        raise ValueError(f"{obs_date!r} is not an ISO day (YYYY-MM-DD)")
    return date.fromisoformat(obs_date)


def published_on(series_id, obs_date, params):
    """The date an observation becomes available, under the series' publication rule.

    ``from = observation_date``: the day plus ``lag_days``; ``from = period_end``: the last day
    of the observation's month plus ``lag_days``; ``rule = following_monday``: the Monday after
    the observation's week (H.10).
    """
    rule = _publication_rule(series_id, params)
    if "rule" in rule:
        if rule["rule"] != "following_monday":
            raise ValueError(f"{series_id}: unknown publication rule {rule['rule']!r}")
        day = _day(obs_date)
        return day + timedelta(days=7 - day.weekday())
    if rule["from"] == "observation_date":
        base = _day(obs_date)
    elif rule["from"] == "period_end":
        base = pipeline._last_day(obs_date[:7])
    else:
        raise ValueError(f"{series_id}: unknown publication origin {rule['from']!r}")
    return base + timedelta(days=rule["lag_days"])


def _publication_vector(rule, dates):
    """ISO publication dates of ``dates`` (a list of observation-date text), same rules as ``published_on``."""
    if not dates:
        return np.array([], dtype=object)
    if "rule" in rule:
        stamps = pd.DatetimeIndex(pd.to_datetime(dates, format="%Y-%m-%d"))
        published = stamps + pd.to_timedelta(7 - stamps.day_of_week, unit="D")
    elif rule["from"] == "observation_date":
        published = pd.DatetimeIndex(pd.to_datetime(dates, format="%Y-%m-%d")) + pd.Timedelta(days=rule["lag_days"])
    else:
        months = pd.PeriodIndex([text[:7] for text in dates], freq="M")
        published = months.end_time.normalize() + pd.Timedelta(days=rule["lag_days"])
    return np.asarray(published.strftime("%Y-%m-%d"), dtype=object)


def publication_dates(obs, params):
    """ISO publication date of every row of ``obs`` (a Series aligned with ``obs``)."""
    series = obs["series_id"].to_numpy(dtype=object)
    dates = obs["obs_date"].to_numpy(dtype=object)
    result = np.empty(len(obs), dtype=object)
    for series_id in dict.fromkeys(series.tolist()):
        positions = np.flatnonzero(series == series_id)
        result[positions] = _publication_vector(_publication_rule(series_id, params), dates[positions].tolist())
    return pd.Series(result, index=obs.index)


def with_publication(obs, params):
    """A copy of ``obs`` with a ``published`` column, so repeated as-of filters do not recompute it."""
    out = obs.copy()
    out["published"] = publication_dates(obs, params)
    return out


def pseudo_real_time(obs, params, asof):
    """The observations available at ``asof``: those whose publication date is on or before it.

    The rows kept are unchanged. A ``published`` column (``with_publication``) is used when
    present. Every series must have a publication rule: a series without one would otherwise be
    kept silently, which is how a look-ahead leaks (T-2-25).
    """
    published = obs["published"] if "published" in obs.columns else publication_dates(obs, params)
    keep = (published <= _iso(asof)).to_numpy(dtype=bool)
    return obs[keep]


# -- carry rule ---------------------------------------------------------------------------


def carry_level(levels, last_month, ref_month, carry_months):
    """``L_last * exp(gbar * h)`` with ``gbar = ln(L_last / L_(last - carry_months)) / carry_months``.

    ``levels`` is a monthly ``PeriodIndex`` series; ``h`` counts calendar months from
    ``last_month`` to ``ref_month`` (``[modes] carry_rule``).
    """
    last = stages.to_period(last_month)
    ref = stages.to_period(ref_month)
    horizon = (ref - last).n
    if horizon < 0:
        raise ValueError(f"reference month {ref} is before the last observed month {last}")
    l_last = float(levels.loc[last])
    l_back = float(levels.loc[last - carry_months])
    if not (l_last > 0 and l_back > 0):
        raise ValueError(f"cannot carry: levels at {last} and {last - carry_months} must both be positive")
    gbar = math.log(l_last / l_back) / carry_months
    return l_last * math.exp(gbar * horizon)


def _carry_fill(series, ref, carry_months, name):
    """``series`` with every month after its last observed month, up to ``ref``, carried."""
    valid = series.dropna()
    valid = valid[valid.index < ref]
    if valid.empty:
        raise ValueError(f"{name}: no observed month before {ref} to carry from")
    last = valid.index[-1]
    out = series.copy()
    month = last + 1
    while month <= ref:
        out.loc[month] = carry_level(series, last, month, carry_months)
        month += 1
    return out


# -- small calendar helpers ----------------------------------------------------------------


def _last_weekday_in_month(month_text, weekday):
    day = pipeline._last_day(month_text)
    while day.weekday() != weekday:
        day -= timedelta(days=1)
    return day


def _weekday_dates(first, last, weekday):
    day = first
    while day.weekday() != weekday:
        day += timedelta(days=1)
    out = []
    while day <= last:
        out.append(day.isoformat())
        day += timedelta(days=7)
    return out


def _age_days(asof, spec, latest):
    """As-of date minus the last day of the latest observed period (the day itself for weekly or daily)."""
    if latest is None:
        return None
    last_day = pipeline._last_day(latest[:7]) if spec["frequency"] == "monthly" else date.fromisoformat(latest)
    return (asof - last_day).days


# -- the print -----------------------------------------------------------------------------


def _check_reference(kind, ref, asof):
    asof_month = stages.to_period(asof.strftime("%Y-%m"))
    if kind == "flash" and ref != asof_month - 1:
        raise ValueError(f"a flash print's reference month is the month before the as-of date's month, not {ref}")
    if kind == "nowcast" and ref != asof_month:
        raise ValueError(f"a nowcast's reference month is the as-of date's month, not {ref}")
    if kind == "official" and ref > asof_month:
        raise ValueError(f"reference month {ref} is after the as-of date")


def _avg_reference(sub, spec, kind, ref, asof, params, aggregated):
    """``(value or nan, partial)`` of a weekly or daily input for the reference month, per mode."""
    if kind == "official":
        value = aggregated
        if value != value:
            return float("nan"), False
        sub_m = sub[sub["obs_date"].str.slice(0, 7) == str(ref)]
        last_expected = _last_weekday_in_month(str(ref), _WEEKDAYS[spec["observation_weekday"]]).isoformat()
        return float(value), last_expected not in set(sub_m["obs_date"])
    if kind == "flash":
        window = sub[sub["obs_date"].str.slice(0, 7) == str(ref)]
        expected = [_last_weekday_in_month(str(ref), _WEEKDAYS[spec["observation_weekday"]]).isoformat()]
    else:
        days = params["modes"]["nowcast"]["window_days"]
        first = asof - timedelta(days=days - 1)
        window = sub[(sub["obs_date"] >= first.isoformat()) & (sub["obs_date"] <= asof.isoformat())]
        expected = _weekday_dates(first, asof, _WEEKDAYS[spec["observation_weekday"]])
    if window.empty:
        return float("nan"), False
    have = set(window["obs_date"])
    return float(window["value"].astype(float).mean()), any(day not in have for day in expected)


def _unit_weights(params):
    """``(unit, weight)`` for every ``[[modes.fresh_weight_units]]`` entry before the level share."""
    order = params["pillars"]["order"]
    base = params["weights"]["base"]
    return [(unit, base[order.index(unit["pillar"])] * unit["block_weight"]) for unit in params["modes"]["fresh_weight_units"]]


def _term_level(params, row, input_name, block):
    """Level of one term of ``block`` in US dollars, through ``stages.aggregate_levels`` (all other inputs 0)."""
    names = list(params["inputs"])
    index = pd.period_range(start=stages.to_period(params["calendar"]["inputs_start"]), periods=1, freq="M")
    one = pd.DataFrame({n: [float(row[n]) if n == input_name else 0.0] for n in names}, index=index)
    levels = stages.aggregate_levels(one, pd.Series([1.0], index=index), params)
    return float(levels[block].iloc[0])


def _fresh_weight_share(params, row, carried):
    """Sum of the weights of fresh units (``fresh_definition``); level shares from ``row`` (a month of native values)."""
    total = 0.0
    for unit, weight in _unit_weights(params):
        share = 1.0
        if unit["share_of_block"]:
            terms = [t["input"] for t in params["aggregates"][unit["block"]]["terms"]]
            levels = {name: _term_level(params, row, name, unit["block"]) for name in terms}
            share = levels[unit["inputs"][0]] / sum(levels.values())
        fresh = SDI not in carried if not unit["inputs"] else not any(name in carried for name in unit["inputs"])
        if fresh:
            total += weight * share
    return float(total)


def _frozen_score(x_t, row, weights_sets, params):
    """z, sub-scores and, per weight set, ``(C, Z, score)`` of the pillar signals ``x_t`` against a frozen yardstick ``row``.

    ``row`` is a ``compute_monthly`` row at the yardstick month (its ``med1..``, ``mad1..``,
    ``medC``, ``madC`` and the variants' ``medC_<v>``, ``madC_<v>``). Stage one and stage two go
    through the same ``apply_yardstick`` and the same composite sum as the window version.
    """
    norm = params["normalisation"]
    scale, clip = norm["mad_scale"], norm["clip"]
    med = np.array([row[f"med{i}"] for i in (1, 2, 3)], dtype=float)
    mad = np.array([row[f"mad{i}"] for i in (1, 2, 3)], dtype=float)
    z, _zero = stages.apply_yardstick(x_t, med, mad, mad_scale=scale, clip=clip)
    out = {}
    for name, weights in weights_sets.items():
        suffix = "" if name == "base" else f"_{name}"
        composite = stages.stage_two(z.reshape(1, 1, 3), weights, mad_scale=scale, clip=clip).C_t[0]
        Z, _zero_c = stages.apply_yardstick(composite, row[f"medC{suffix}"], row[f"madC{suffix}"], mad_scale=scale, clip=clip)
        out[name] = (float(composite), float(Z), float(stages.headline(float(Z))))
    return z, out


def _consumed(filt, params, *, ref, yardstick, kind, ecb_first, ecb_last):
    """The observations a print consumed: ``{series_id: [[obs_date, repr(value)], ...]}``."""
    start = (ref if yardstick is None else min(ref, yardstick)) - 131
    start_m, end_m = str(start), str(ref)
    ids = [spec["series_id"] for spec in params["inputs"].values()]
    ids += [member["series_id"] for member in params["dollar_index"]["members"]]
    months = filt["obs_date"].str.slice(0, 7)
    keep = filt["series_id"].isin(ids) & (months >= start_m) & (months <= end_m)
    if kind != "official":
        ecb = filt["series_id"].isin(list(params["fx_series_ecb"])) & (filt["obs_date"] >= ecb_first) & (filt["obs_date"] <= ecb_last)
        keep = keep | ecb
    series = {}
    for series_id, group in filt[keep].groupby("series_id"):
        ordered = group.sort_values("obs_date")
        series[str(series_id)] = [[d, repr(float(v))] for d, v in zip(ordered["obs_date"], ordered["value"])]
    return series


def inputs_canonical(series, *, methodology_sha256, kind, ref_period, asof_date=None):
    """Canonical JSON text of a print's inputs (sorted keys, no whitespace, ASCII).

    ``asof_date`` is part of a flash or nowcast and omitted for an official print, whose data
    decide it (ARCHITECTURE "Inputs hash").
    """
    doc = {"methodology_sha256": methodology_sha256, "kind": kind, "ref_period": str(ref_period), "series": series}
    if kind != "official":
        if asof_date is None:
            raise ValueError("a flash or nowcast needs its as-of date")
        doc["asof_date"] = _iso(asof_date)
    return json.dumps(doc, sort_keys=True, separators=(",", ":"), allow_nan=False)


def inputs_hash(canonical):
    """SHA-256 hex of the canonical bytes (UTF-8)."""
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def compute_print(
    obs,
    params,
    *,
    kind,
    ref_period,
    asof,
    methodology_sha256,
    label=PSEUDO_LABEL,
    with_inputs=True,
):
    """A flash, nowcast or official print for ``ref_period`` as known at ``asof``.

    ``obs`` is the long frame ``series_id, obs_date, value`` of everything recorded (an optional
    ``published`` column from ``with_publication`` is used); only the observations published on
    or before ``asof`` are used. Returns a dict with ``kind, ref_period, asof_date, label,
    yardstick_month, score, display, band, Z, z, sub, x, yardstick, variants, weight_sensitive,
    fresh_weight_share, degraded, carried, partial, stale, ages, inputs_canonical,
    inputs_hash`` (the last two are ``None`` when ``with_inputs`` is false). ``score`` is full
    precision; ``z``, ``sub`` and ``x`` are the three pillars in ``pillars.order``.
    """
    if kind not in KINDS:
        raise ValueError(f"kind {kind!r} is not one of {KINDS}")
    asof_day = asof if isinstance(asof, date) else date.fromisoformat(asof)
    ref = stages.to_period(ref_period)
    _check_reference(kind, ref, asof_day)
    modes = params["modes"]
    carry_months = modes["carry_months"]
    cutoff = modes["staleness_cutoff_days"]
    norm = params["normalisation"]
    edges, names = params["bands"]["edges"], params["bands"]["names"]

    wanted = obs["series_id"].isin(series_needed(params)).to_numpy(dtype=bool)
    filt = pseudo_real_time(obs[wanted], params, asof_day)

    monthly = stages.aggregate_inputs(filt, params, end=ref)
    d_hist = stages.dollar_index_monthly(filt, params, end=ref, source="h10")

    # reference-month value, partial flag, age and carried / stale decision of every input
    values, carried, partial, stale, ages = {}, [], [], [], {}
    latest = filt.groupby("series_id")["obs_date"].max()
    for name, spec in params["inputs"].items():
        sub = filt[filt["series_id"] == spec["series_id"]]
        if spec["agg"] == "avg":
            value, is_partial = _avg_reference(sub, spec, kind, ref, asof_day, params, float(monthly.loc[ref, name]))
        else:
            value, is_partial = float(monthly.loc[ref, name]), False
        age = _age_days(asof_day, spec, latest.get(spec["series_id"]))
        if age is None:
            raise ValueError(f"{name}: no observation published by {asof_day}")
        ages[name] = age
        values[name] = value
        if value != value:
            carried.append(name)
        elif is_partial:
            partial.append(name)
        if age > cutoff:
            stale.append(name)

    # the dollar pillar: ECB reference rates for flash and nowcast, H.10 for official
    recent = (asof_day - timedelta(days=400)).isoformat()
    if kind == "official":
        first_day, last_day = f"{ref}-01", pipeline._last_day(str(ref)).isoformat()
        members = [m["series_id"] for m in params["dollar_index"]["members"]]
        daily_all = stages._daily_dollar_index(filt[filt["series_id"].isin(members) & (filt["obs_date"] >= recent)], params, "h10")
        d_ref = float(d_hist.loc[ref])
    else:
        if kind == "flash":
            first_day, last_day = f"{ref}-01", pipeline._last_day(str(ref)).isoformat()
        else:
            first_day = (asof_day - timedelta(days=modes["nowcast"]["window_days"] - 1)).isoformat()
            last_day = asof_day.isoformat()
        ecb_ids = list(params["fx_series_ecb"])
        daily_all = stages._daily_dollar_index(filt[filt["series_id"].isin(ecb_ids) & (filt["obs_date"] >= recent)], params, "ecb")
        used = daily_all[(daily_all.index >= first_day) & (daily_all.index <= last_day)]
        d_ref = float(used.mean()) if len(used) else float("nan")
    if len(daily_all) == 0:
        raise ValueError("no synthetic dollar index day published by the as-of date")
    ages[SDI] = (asof_day - date.fromisoformat(str(daily_all.index.max()))).days
    if d_ref != d_ref:
        carried.append(SDI)
    if ages[SDI] > cutoff:
        stale.append(SDI)

    # fill carried inputs (every month after the last observed one, up to the reference month)
    filled = monthly.copy()
    for name in params["inputs"]:
        if name in carried:
            filled[name] = _carry_fill(monthly[name], ref, carry_months, name)
        else:
            filled.loc[ref, name] = values[name]
    d_series = d_hist.copy()
    if SDI in carried:
        d_series = _carry_fill(d_hist.where(d_hist.index < ref), ref, carry_months, SDI)
    elif kind != "official":
        d_series.loc[ref] = d_ref

    levels = stages.aggregate_levels(filled, d_series, params)
    growth = stages.growth(levels, params["growth"]["legs"])
    signals = stages.pillar_signals(growth, params)
    x_t = signals.loc[ref].to_numpy(dtype=float)
    if np.isnan(x_t).any():
        raise ValueError(f"cannot score {kind} {ref} at {asof_day}: a pillar signal is missing (a lagged level is unobserved)")

    weight_sets = {"base": params["weights"]["base"]}
    weight_sets.update(pipeline._variant_weights(params))
    yardstick_month, yardstick = None, None
    if kind == "official":
        score_sets = {}
        z = None
        for name, weights in weight_sets.items():
            res = pipeline.score_from_signals(signals.to_numpy(dtype=float), params, weights=weights)
            if np.isnan(res["Z"][-1]):
                raise ValueError(f"official {ref} at {asof_day}: no complete {norm['window']}-month window of pillar signals")
            score_sets[name] = (None, float(res["Z"][-1]), float(res["score"][-1]))
            if name == "base":
                z = np.asarray(res["z_t"][-1], dtype=float)
        share_row = filled.loc[ref]
    else:
        hist_end = pipeline.compute_monthly(filt, params, end=pipeline.last_complete_month(filt, params))
        scored = hist_end.index[hist_end["score"].notna()]
        if len(scored) == 0:
            raise ValueError(f"no official month with a complete window is known at {asof_day}")
        y = scored[-1]
        if y >= ref:
            raise ValueError(f"the latest official month {y} is not before the reference month {ref}")
        yardstick_month = str(y)
        row = hist_end.loc[y]
        z, score_sets = _frozen_score(x_t, row, weight_sets, params)
        yardstick = {
            "med": [float(row[f"med{i}"]) for i in (1, 2, 3)],
            "mad": [float(row[f"mad{i}"]) for i in (1, 2, 3)],
            "medC": float(row["medC"]),
            "madC": float(row["madC"]),
            "variants": {
                name: {"medC": float(row[f"medC_{name}"]), "madC": float(row[f"madC_{name}"])}
                for name in weight_sets
                if name != "base"
            },
        }
        share_row = monthly.loc[y]

    _composite, Z, score = score_sets["base"]
    variants = {}
    for name in weight_sets:
        if name == "base":
            continue
        _c, Zv, sv = score_sets[name]
        variants[name] = {"score": sv, "Z": Zv, "band": stages.band_of(sv, edges, names), "display": stages.display_score(sv)}
    bands = [stages.band_of(score, edges, names)] + [v["band"] for v in variants.values()]

    result = {
        "kind": kind,
        "ref_period": str(ref),
        "asof_date": asof_day.isoformat(),
        "label": label,
        "yardstick_month": yardstick_month,
        "score": score,
        "display": stages.display_score(score),
        "band": bands[0],
        "Z": Z,
        "z": [float(v) for v in z],
        "sub": [float(stages.subscore(float(v))) for v in z],
        "x": [float(v) for v in x_t],
        "yardstick": yardstick,
        "variants": variants,
        "weight_sensitive": len(set(bands)) > 1,
        "fresh_weight_share": _fresh_weight_share(params, share_row, carried),
        "degraded": bool(carried or partial or stale),
        "carried": carried,
        "partial": partial,
        "stale": stale,
        "ages": ages,
        "inputs_canonical": None,
        "inputs_hash": None,
    }
    if with_inputs:
        series = _consumed(
            filt, params, ref=ref, yardstick=None if yardstick_month is None else stages.to_period(yardstick_month),
            kind=kind, ecb_first=first_day, ecb_last=last_day,
        )
        canonical = inputs_canonical(series, methodology_sha256=methodology_sha256, kind=kind, ref_period=ref, asof_date=asof_day)
        result["inputs_canonical"] = canonical
        result["inputs_hash"] = inputs_hash(canonical)
    return result
