"""GLI v1.0 mode rules: flash, nowcast and official-with-missing-input prints (pure).

The ``[modes.*]`` tables of the methodology file define three kinds of print:

* ``official``: H.10 exchange rates, every input at its calendar-month value; an input with
  no value for the reference month is carried and named (the print is degraded);
* ``flash``: the first Monday after month M, reference month M, ECB reference rates;
* ``nowcast``: every Monday, reference month = the month of the as-of date, ECB reference
  rates, daily and weekly inputs averaged over the 28 days ending on the as-of date.

Flash and nowcast freeze the yardstick at the latest official month computable at the as-of
date (stage-one medians and MADs per pillar, stage-two median and MAD per weight variant).

Nothing in this module is a second formula path. Every step that is formula arithmetic is a
call to the stage functions of ``stages`` or to the kernels of ``pipeline``:

    aggregate_inputs, dollar_index_monthly, aggregate_levels, growth, pillar_signals,
    apply_yardstick (frozen yardstick), stage_two (composite), headline, subscore,
    band_of, display_score, pipeline.compute_monthly (the frozen yardstick's window),
    pipeline.score_from_signals (the official window), pipeline.last_complete_month.

What lives here is only what the mode tables add: the publication filter, the carry rule,
the reference-month value per mode, the age, partial and stale lists, the fresh-weight share
and the inputs hash. History is at current vintage, so a past as-of date is pseudo-real-time:
an observation is kept only if it is published on or before the as-of date under its
publication rule (D-13, D-32), and every print says so in ``label``.

Working readings (K38 S7, K40; approved or changed only at gate G2) used here are named
where they are applied. Pure: no file, network or clock access; ``hashlib`` and ``json`` are
used for the inputs hash only.

Ported from the frozen research copy (``research/phase1/liqindex/modes.py``) per D-06; the
research copy and ``tests/oracle`` are the independent checks of this code. The one behaviour
addition is the ``availability`` switch of ``compute_print`` (RESEARCH finding 3): ``"rules"``
applies the publication filter above (the goldens, whose history is at current vintage), and
``"snapshot"`` uses the observations as given, because the store has already limited them to
what was known at the as-of date and a rules filter would mis-date a live print. Everything
else, including ``inputs_canonical`` and ``inputs_hash``, is unchanged.
"""

from __future__ import annotations

import hashlib
import json
import math
from datetime import date, timedelta

import numpy as np
import pandas as pd

from . import pipeline, stages

LABEL = "pseudo-real-time, current vintage"
SNAPSHOT_LABEL = "store snapshot"
AVAILABILITIES = ("rules", "snapshot")
KINDS = ("official", "flash", "nowcast")

_WEEKDAYS = {"monday": 0, "tuesday": 1, "wednesday": 2, "thursday": 3, "friday": 4, "saturday": 5, "sunday": 6}


# -- dates ------------------------------------------------------------------------


def _as_date(value) -> date:
    """A ``date`` from ``YYYY-MM-DD`` text or a date."""
    if isinstance(value, date):
        return value
    return date.fromisoformat(str(value))


def _last_day(month: str) -> date:
    year, mon = int(month[:4]), int(month[5:7])
    first_next = date(year + 1, 1, 1) if mon == 12 else date(year, mon + 1, 1)
    return first_next - timedelta(days=1)


def _month_key(d: date) -> str:
    return f"{d.year:04d}-{d.month:02d}"


# -- publication rules ------------------------------------------------------------


def _publication_table(params) -> dict:
    """``series id -> publication table`` for the inputs, the H.10 rates and the ECB rates."""
    table = {}
    for spec in params["inputs"].values():
        table[spec["series_id"]] = spec["publication"]
    for sid, spec in params["fx_series"].items():
        table[sid] = spec["publication"]
    for sid, spec in params.get("fx_series_ecb", {}).items():
        table[sid] = spec["publication"]
    return table


def _publication(series_id, params) -> dict:
    try:
        return _publication_table(params)[series_id]
    except KeyError:
        raise ValueError(f"series {series_id!r} has no publication rule in the methodology file") from None


def published_on(series_id, obs_date, params) -> date:
    """The date an observation becomes available under its publication rule.

    ``from = observation_date``: the observation date plus ``lag_days``; ``from = period_end``:
    the last day of the observation's month plus ``lag_days``; ``rule = following_monday``:
    the first Monday after the observation date (the H.10 release for the week).
    """
    pub = _publication(series_id, params)
    if "rule" in pub:
        if pub["rule"] != "following_monday":
            raise ValueError(f"{series_id}: unknown publication rule {pub['rule']!r}")
        d = _as_date(obs_date)
        return d + timedelta(days=7 - d.weekday())
    lag = timedelta(days=pub["lag_days"])
    if pub["from"] == "observation_date":
        return _as_date(obs_date) + lag
    if pub["from"] == "period_end":
        return _last_day(str(obs_date)[:7]) + lag
    raise ValueError(f"{series_id}: unknown publication origin {pub['from']!r}")


def _latest_ended_month(day: date) -> str:
    """The latest month whose last day is on or before ``day``."""
    if day == _last_day(_month_key(day)):
        return _month_key(day)
    first = date(day.year, day.month, 1)
    return _month_key(first - timedelta(days=1))


def _keep_mask(pub, obs_dates: pd.Series, asof: date) -> pd.Series:
    """Rows published on or before ``asof``: the inverse of ``published_on``, by string comparison."""
    if "rule" in pub:
        if pub["rule"] != "following_monday":
            raise ValueError(f"unknown publication rule {pub['rule']!r}")
        monday = asof - timedelta(days=asof.weekday())  # an observation is out when a Monday > its date is <= asof
        return obs_dates < monday.isoformat()
    cutoff = asof - timedelta(days=pub["lag_days"])
    if pub["from"] == "observation_date":
        return obs_dates <= cutoff.isoformat()
    if pub["from"] == "period_end":
        return obs_dates.str.slice(0, 7) <= _latest_ended_month(cutoff)
    raise ValueError(f"unknown publication origin {pub['from']!r}")


def pseudo_real_time(obs, params, asof) -> pd.DataFrame:
    """The observations published on or before ``asof``; series with no publication rule are dropped.

    ``obs`` is the long frame ``series_id, obs_date, value``. Kept rows are unchanged. This is
    the look-ahead guard of the history cases (T-2-25): at current vintage a revision cannot be
    removed, so the cases carry the label ``LABEL``.
    """
    asof = _as_date(asof)
    table = _publication_table(params)
    pieces = []
    for sid, group in obs.groupby("series_id", sort=True):
        pub = table.get(sid)
        if pub is None:
            continue
        pieces.append(group[_keep_mask(pub, group["obs_date"], asof)])
    if not pieces:
        return obs.iloc[0:0].copy()
    return pd.concat(pieces, ignore_index=True)


# -- the carry rule ---------------------------------------------------------------


def _value_at(levels, period):
    value = levels.get(period) if hasattr(levels, "get") else None
    if value is None or pd.isna(value) or value <= 0:
        raise ValueError(f"carry needs a positive level at {period}, found {value!r}")
    return float(value)


def carry_level(levels, last_month, ref_month, carry_months) -> float:
    """``L_last * exp(gbar * h)``, ``gbar = ln(L_last / L_(last - carry_months)) / carry_months``.

    ``levels`` is a monthly series (``PeriodIndex``, or anything with ``get`` by ``Period``);
    ``h`` is the number of months from ``last_month`` to ``ref_month`` (``[modes] carry_rule``).
    """
    last = stages.to_period(last_month)
    ref = stages.to_period(ref_month)
    steps = (ref - last).n
    if steps < 0:
        raise ValueError(f"reference month {ref} is before the last observed month {last}")
    l_last = _value_at(levels, last)
    l_anchor = _value_at(levels, last - carry_months)
    gbar = math.log(l_last / l_anchor) / carry_months
    return l_last * math.exp(gbar * steps)


def _carry_trailing(monthly: pd.DataFrame, names, ref, carry_months):
    """Fill, for each input in ``names``, every month after its last value up to ``ref`` by the carry rule.

    Returns ``(frame, detail)`` with ``detail[name] = {"last_month", "months_ahead"}``. A month
    inside the history that is missing is not filled (the window is then incomplete).
    """
    out = monthly.copy()
    detail = {}
    for name in names:
        original = monthly[name]
        observed = original.dropna()
        if observed.empty:
            raise ValueError(f"{name}: no observed month to carry from")
        last = observed.index[-1]
        if last > ref:
            raise ValueError(f"{name}: last observed month {last} is after the reference month {ref}")
        for step in range(1, (ref - last).n + 1):
            month = last + step
            out.loc[month, name] = carry_level(original, last, month, carry_months)
        detail[name] = {"last_month": str(last), "months_ahead": (ref - last).n}
    return out, detail


# -- reference-month values per mode ----------------------------------------------


def _inputs_with(params, *, only_avg: bool, min_obs=None) -> dict:
    """A parameter dict whose ``inputs`` are all inputs (or only the avg inputs), optionally with a new minimum count."""
    chosen = {}
    for name, spec in params["inputs"].items():
        if only_avg and spec["agg"] != "avg":
            continue
        chosen[name] = spec if min_obs is None else {**spec, "min_obs_per_month": min_obs}
    return {**params, "inputs": chosen}


def _relabel(frame: pd.DataFrame, ref: str) -> pd.DataFrame:
    """Observations with the month part of ``obs_date`` replaced by ``ref`` (days keep their own day number).

    A 28-day window never holds two dates with the same day number, so no two rows collide. The
    stage functions group by the month part only; this lets them average a window that straddles
    two calendar months as one reference month.
    """
    out = frame.copy()
    out["obs_date"] = ref + out["obs_date"].str.slice(7)
    return out


def _window_bounds(kind, ref, asof, params):
    """First and last ISO date of the daily and weekly averaging window."""
    if kind == "flash":
        return f"{ref}-01", _last_day(ref).isoformat()
    days = params["modes"]["nowcast"]["window_days"]
    return (asof - timedelta(days=days - 1)).isoformat(), asof.isoformat()


def _expected_last(spec, ref) -> str:
    """The date of the last observation of ``ref`` that an avg input is expected to have (flash)."""
    target = _WEEKDAYS[spec["observation_weekday"]]
    day = _last_day(ref)
    while day.weekday() != target:
        day -= timedelta(days=1)
    return day.isoformat()


def _ecb_series(params) -> list[str]:
    ids = set()
    for member in params["dollar_index"]["ecb_members"]:
        ids.add(member["numerator"])
        if member.get("denominator"):
            ids.add(member["denominator"])
    return sorted(ids)


def _h10_series(params) -> list[str]:
    return [m["series_id"] for m in params["dollar_index"]["members"]]


def _age_days(spec, dates, asof: date):
    """As-of date minus the last calendar day of the latest observed period."""
    if not len(dates):
        return None
    latest = max(dates)
    end = _last_day(latest[:7]) if spec["frequency"] == "monthly" else date.fromisoformat(latest)
    return (asof - end).days


# -- fresh weight -----------------------------------------------------------------


def _level_shares(monthly_row: pd.DataFrame, params, block) -> dict:
    """Level share of each term of aggregate ``block`` in the block's level, from ``aggregate_levels``.

    Each term is turned into a one-term aggregate with sign +1 and sent through
    ``stages.aggregate_levels`` (scale and k applied there), so no level arithmetic is repeated here.
    """
    terms = params["aggregates"][block]["terms"]
    singles = {term["input"]: {"terms": [{**term, "sign": 1.0}]} for term in terms}
    levels = stages.aggregate_levels(monthly_row, pd.Series(dtype=float), {**params, "aggregates": singles})
    row = levels.iloc[0]
    values = {name: float(row[name]) for name in singles}
    if any(not math.isfinite(v) or v <= 0 for v in values.values()):
        raise ValueError(f"block {block}: a term has no positive level at {monthly_row.index[0]}")
    total = math.fsum(values.values())
    return {name: value / total for name, value in values.items()}


def _fresh_weights(params, monthly, share_month, not_fresh):
    """``(fresh_weight_share, fresh unit ids, unit weights)`` (D-32; ``[[modes.fresh_weight_units]]``).

    A unit's weight is ``weights.base[pillar] * block_weight`` times, when ``share_of_block``,
    the unit's 2025-FX level share of its block at ``share_month``. A unit is fresh when none of its
    inputs is carried (a partially observed input counts as fresh); the dollar index unit has no
    inputs and is fresh whenever the print could be computed (never carried).
    """
    order = params["pillars"]["order"]
    base = params["weights"]["base"]
    row = monthly.loc[[share_month]]
    shares = {}
    for unit in params["modes"]["fresh_weight_units"]:
        if unit["share_of_block"] and unit["block"] not in shares:
            shares[unit["block"]] = _level_shares(row, params, unit["block"])
    weights, fresh = {}, []
    for unit in params["modes"]["fresh_weight_units"]:
        weight = base[order.index(unit["pillar"])] * unit["block_weight"]
        if unit["share_of_block"]:
            weight *= shares[unit["block"]][unit["inputs"][0]]
        weights[unit["id"]] = weight
        if not any(name in not_fresh for name in unit["inputs"]):
            fresh.append(unit["id"])
    return math.fsum(weights[u] for u in fresh), fresh, weights


# -- inputs hash ------------------------------------------------------------------


def _consumed_ids(params, kind) -> list[str]:
    ids = {spec["series_id"] for spec in params["inputs"].values()} | set(_h10_series(params))
    if kind in ("flash", "nowcast"):
        ids |= set(_ecb_series(params))
    return sorted(ids)


def inputs_canonical(obs, params, *, kind, ref_period, asof, methodology_sha256, yardstick_month=None) -> str:
    """The canonical JSON text whose SHA-256 is the inputs hash (ARCHITECTURE "Inputs hash").

    Sorted keys, no whitespace. It holds the methodology hash, the kind, the reference period, the
    as-of date and, per consumed series, the ``[obs_date, repr(float(value))]`` pairs sorted by date
    from the start of month ``t - 131`` (the 120-month window plus the 12-month growth lag) to the end
    of the reference month ``t``; flash and nowcast start from ``yardstick_month - 131`` so the frozen
    yardstick's window is inside, and include the ECB reference rates. No computed float is in it.
    ``obs`` must already be the observations available at the as-of date.

    Working reading: ``asof_date`` is included for every kind, official too, because here the
    as-of date decides which observations were published (pseudo-real-time).
    """
    ref = stages.to_period(ref_period)
    first_month = (stages.to_period(yardstick_month) if yardstick_month else ref) - 131
    first_month = max(first_month, stages.to_period(params["calendar"]["inputs_start"]))
    start, end = str(first_month), str(ref)
    series = {}
    for sid in _consumed_ids(params, kind):
        sub = obs[obs["series_id"] == sid]
        sub = sub[(sub["obs_date"] >= start) & (sub["obs_date"].str.slice(0, 7) <= end) & sub["value"].notna()]
        pairs = sorted(zip(sub["obs_date"], sub["value"], strict=False), key=lambda pair: pair[0])
        series[sid] = [[d, repr(float(v))] for d, v in pairs]
    body = {
        "methodology_sha256": methodology_sha256,
        "kind": kind,
        "ref_period": str(ref),
        "asof_date": _as_date(asof).isoformat(),
        "series": series,
    }
    return json.dumps(body, sort_keys=True, separators=(",", ":"), ensure_ascii=True)


def inputs_hash(canonical: str) -> str:
    """Hex SHA-256 of the UTF-8 bytes of ``canonical``."""
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


# -- the print --------------------------------------------------------------------


def _check_schedule(kind, ref: pd.Period, asof: date):
    asof_month = stages.to_period(_month_key(asof))
    if kind == "flash" and ref != asof_month - 1:
        raise ValueError(f"flash: the reference month must be the month before the as-of date's month ({asof_month - 1})")
    if kind == "nowcast" and ref != asof_month:
        raise ValueError(f"nowcast: the reference month must be the as-of date's month ({asof_month})")
    if kind == "official" and ref >= asof_month:
        raise ValueError("official: the reference month must have ended before the as-of date's month")


def _reference_values(kind, obs_f, params, monthly, ref: pd.Period, asof: date):
    """Reference-month value of each input; returns ``(values, partial, carried_names)``.

    * official: the calendar-month aggregation of the observations available (``monthly``); a
      missing value (including an avg month with fewer than ``min_obs_per_month`` observations) is carried;
    * flash and nowcast, daily and weekly inputs: the mean of the observations of the window available at
      the as-of date, when at least one exists (working reading K38 S7: a partial window counts, named in
      ``partial``), else carried; monthly inputs: the reference month if published, else carried.
    """
    key = str(ref)
    values = {name: monthly.loc[ref, name] for name in params["inputs"]}
    partial = []
    if kind != "official":
        lo, hi = _window_bounds(kind, key, asof, params)
        avg_ids = {spec["series_id"]: name for name, spec in params["inputs"].items() if spec["agg"] == "avg"}
        window = obs_f[obs_f["series_id"].isin(avg_ids) & (obs_f["obs_date"] >= lo) & (obs_f["obs_date"] <= hi)]
        means = stages.aggregate_inputs(_relabel(window, key), _inputs_with(params, only_avg=True, min_obs=1), end=key)
        for sid, name in avg_ids.items():
            spec = params["inputs"][name]
            rows = window[window["series_id"] == sid]
            values[name] = means.loc[ref, name] if len(rows) else float("nan")
            if len(rows):
                observed = set(rows["obs_date"])
                last_missing = kind == "flash" and _expected_last(spec, key) not in observed
                if len(rows) < spec["min_obs_per_month"] or last_missing:
                    partial.append(name)
    carried = [name for name in params["inputs"] if pd.isna(values[name])]
    return values, partial, carried


def _dollar_reference(kind, obs_f, params, ref: pd.Period, asof: date) -> float:
    """Reference-month synthetic dollar index: H.10 days (official) or ECB-derived days (flash, nowcast)."""
    key = str(ref)
    if kind == "official":
        series = stages.dollar_index_monthly(obs_f, params, end=key, source="h10")
    else:
        lo, hi = _window_bounds(kind, key, asof, params)
        window = obs_f[obs_f["series_id"].isin(_ecb_series(params)) & (obs_f["obs_date"] >= lo) & (obs_f["obs_date"] <= hi)]
        series = stages.dollar_index_monthly(_relabel(window, key), params, end=key, source="ecb")
    value = series.loc[ref] if len(series) else float("nan")
    if pd.isna(value):
        raise ValueError(f"the synthetic dollar index has too few days in {key} at {asof} ({kind}); no print")
    return float(value)


def compute_print(obs, params, *, kind, ref_period, asof, methodology_sha256, availability) -> dict:
    """One mode print: ``kind`` in ``official``, ``flash``, ``nowcast``, for ``ref_period`` at date ``asof``.

    ``availability`` is required and keyword-only: ``"rules"`` applies the publication filter to ``obs``
    (the long frame of all recorded observations; ``label`` is ``LABEL``), ``"snapshot"`` uses ``obs`` as
    given, already limited to what was known at ``asof`` (``label`` is ``SNAPSHOT_LABEL``).
    Raises ``ValueError`` when the print is not computable (no yardstick window, a window with a
    missing month, the dollar index without enough days, an input with nothing to carry from).

    Result keys: ``kind, ref_period, asof_date, label, yardstick_month, yardstick, x, score, display, band, Z,
    z, sub, variants, weight_sensitive, fresh_weight_share, fresh_units, degraded, carried, partial, stale,
    ages, carry_detail, inputs_canonical, inputs_hash``. ``score`` is full precision; ``x``, ``z`` and ``sub``
    hold the three pillars in order; ``variants`` maps each weight variant to ``score``, ``Z`` and ``band``;
    ``yardstick`` is the frozen stage-one and stage-two yardstick (None for an official print, which uses its
    own window).
    """
    if kind not in KINDS:
        raise ValueError(f"unknown kind {kind!r}")
    if availability not in AVAILABILITIES:
        raise ValueError(f"unknown availability {availability!r}; expected one of {AVAILABILITIES}")
    asof = _as_date(asof)
    ref = stages.to_period(ref_period)
    _check_schedule(kind, ref, asof)
    norm, modes = params["normalisation"], params["modes"]
    edges, names = params["bands"]["edges"], params["bands"]["names"]
    carry_months = modes["carry_months"]
    key = str(ref)

    obs_f = pseudo_real_time(obs, params, asof) if availability == "rules" else obs

    yardstick = None
    if kind != "official":
        yardstick = pipeline.last_complete_month(obs_f, params)
        if stages.to_period(yardstick) >= ref:
            raise ValueError(f"{key} is already complete at {asof} (latest complete month {yardstick}); use official")

    # the monthly table through the reference month, with the mode's value and the carry in the last rows
    monthly = stages.aggregate_inputs(obs_f, params, end=key)
    values, partial, carried = _reference_values(kind, obs_f, params, monthly, ref, asof)
    for name, value in values.items():
        if name not in carried:
            monthly.loc[ref, name] = value
    monthly, carry_detail = _carry_trailing(monthly, carried, ref, carry_months)
    d_monthly = stages.dollar_index_monthly(obs_f, params, end=key, source="h10")
    d_monthly.loc[ref] = _dollar_reference(kind, obs_f, params, ref, asof)
    levels = stages.aggregate_levels(monthly, d_monthly, params)
    x = stages.pillar_signals(stages.growth(levels, params["growth"]["legs"]), params)

    weight_sets = {"base": params["weights"]["base"], **pipeline._variant_weights(params)}
    frozen_yardstick = None
    if kind == "official":
        window = norm["window"]
        tail = x.iloc[-window:]
        if len(tail) < window or tail.isna().any().any():
            raise ValueError(f"{key}: the {window}-month window of pillar signals ending at {key} is incomplete at {asof}")
        scored = {name: pipeline.score_from_signals(tail, params, weights=w) for name, w in weight_sets.items()}
        z = scored["base"]["z_t"][0]
        zz = {name: float(s["Z"][0]) for name, s in scored.items()}
        signal = tail.iloc[-1].to_numpy(dtype=float)
    else:
        hist = pipeline.compute_monthly(obs_f, params, end=yardstick)
        frozen = hist.loc[stages.to_period(yardstick)]
        if pd.isna(frozen["score"]):
            raise ValueError(f"no complete {norm['window']}-month window ends at the yardstick month {yardstick}")
        signal = x.loc[ref].to_numpy(dtype=float)
        if np.isnan(signal).any():
            missing = [n for n, v in zip(x.columns, signal, strict=False) if np.isnan(v)]
            raise ValueError(f"{key}: pillar signal {missing} missing at {asof}")
        med = np.array([frozen[f"med{i}"] for i in (1, 2, 3)], dtype=float)
        mad = np.array([frozen[f"mad{i}"] for i in (1, 2, 3)], dtype=float)
        z, _flags = stages.apply_yardstick(signal, med, mad, mad_scale=norm["mad_scale"], clip=norm["clip"])
        frozen_yardstick = {
            "med": [float(v) for v in med],
            "mad": [float(v) for v in mad],
            "medC": {n: float(frozen["medC" + ("" if n == "base" else f"_{n}")]) for n in weight_sets},
            "madC": {n: float(frozen["madC" + ("" if n == "base" else f"_{n}")]) for n in weight_sets},
        }
        zz = {}
        for name, weights in weight_sets.items():
            suffix = "" if name == "base" else f"_{name}"
            composite = stages.stage_two(z.reshape(1, 1, 3), weights, mad_scale=norm["mad_scale"], clip=norm["clip"]).C_t
            big_z, _zero = stages.apply_yardstick(
                composite[0], frozen[f"medC{suffix}"], frozen[f"madC{suffix}"], mad_scale=norm["mad_scale"], clip=norm["clip"]
            )
            zz[name] = float(big_z)

    score = {name: float(stages.headline(value)) for name, value in zz.items()}
    band = {name: stages.band_of(value, edges, names) for name, value in score.items()}
    variants = {n: {"score": score[n], "Z": zz[n], "band": band[n]} for n in weight_sets if n != "base"}

    # ages, staleness and the fresh weight
    ages, stale = {}, []
    for name, spec in params["inputs"].items():
        dates = obs_f.loc[obs_f["series_id"] == spec["series_id"], "obs_date"]
        ages[name] = _age_days(spec, dates.tolist(), asof)
        if ages[name] is not None and ages[name] > modes["staleness_cutoff_days"]:
            stale.append(name)
    share_month = stages.to_period(yardstick) if yardstick else ref
    fresh_share, fresh_units, _weights = _fresh_weights(params, monthly, share_month, set(carried))

    canonical = inputs_canonical(
        obs_f, params, kind=kind, ref_period=key, asof=asof, methodology_sha256=methodology_sha256, yardstick_month=yardstick
    )
    return {
        "kind": kind,
        "ref_period": key,
        "asof_date": asof.isoformat(),
        "label": LABEL if availability == "rules" else SNAPSHOT_LABEL,
        "yardstick_month": yardstick,
        "yardstick": frozen_yardstick,
        "x": [float(v) for v in signal],
        "score": score["base"],
        "display": stages.display_score(score["base"]),
        "band": band["base"],
        "Z": zz["base"],
        "z": [float(v) for v in z],
        "sub": [float(stages.subscore(v)) for v in z],
        "variants": variants,
        "weight_sensitive": len(set(band.values())) > 1,
        "fresh_weight_share": fresh_share,
        "fresh_units": fresh_units,
        "degraded": bool(carried or partial or stale),
        "carried": carried,
        "partial": partial,
        "stale": stale,
        "ages": ages,
        "carry_detail": carry_detail,
        "inputs_canonical": canonical,
        "inputs_hash": inputs_hash(canonical),
    }
