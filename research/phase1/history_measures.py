"""Measurements on the first real history of GLI v1.0 (plan 02-09; G2 band indicators, 2020 distortion, episodes).

Research tooling, not the ``gli`` package (K36). Nothing here is a second formula: every robust z is
formed by ``liqindex.stages.apply_yardstick`` (the one place a z is formed and clipped) and every
headline by ``stages.headline``; the band of a score is ``g2stats.band_index``. Every rule number
(excluded months, first print month, band edges, episodes) reaches these functions through arguments
read from ``preregistered.toml`` or the methodology file; the only defaults are the pre-registered
excluded range and first month of the 2020 diagnostic, kept so the call reads like the rule.

None of these functions applies anything to the frozen index (D-05): they measure and report.
"""

from __future__ import annotations

import math

import numpy as np
import pandas as pd
from liqindex import stages

import g2stats

PILLARS = ("1", "2", "3")


def band_indicators(scores, edges):
    """(N, len(edges) + 1) array of 0/1 band indicators, lower-inclusive, as ``g2stats.band_index``."""
    index = np.atleast_1d(g2stats.band_index(scores, edges))
    out = np.zeros((index.size, len(edges) + 1), dtype=int)
    out[np.arange(index.size), index] = 1
    return out


# -- 2020 distortion -------------------------------------------------------------------------


def _median_mad(values):
    med = np.median(values, axis=0)
    return med, np.median(np.abs(values - med), axis=0)


def distortion_2020(frame, x, params, *, exclude=("2020-03", "2022-12"), first_month=None):
    """For each print month from ``first_month`` (default the first excluded month), what the excluded months do.

    ``x`` is a DataFrame ``x1, x2, x3`` on a monthly ``PeriodIndex`` (``None`` takes those columns of
    ``frame``). For the window of ``normalisation.window`` months ending at t, the median and
    ``mad_scale`` times MAD of each pillar are computed over the whole window and over the window without
    the months in ``exclude`` (an inclusive month range). The headline is recomputed with the
    excluded-window yardsticks at both stages (every in-window z from the stage-one yardstick without the
    excluded months, the composite of all window months, and the stage-two yardstick of that composite
    without the excluded months), all through ``stages.apply_yardstick``.

    Returns a DataFrame indexed by print month with, per pillar i: ``scale_with{i}``, ``scale_without{i}``
    (``mad_scale`` times MAD), ``log_scale_ratio{i}`` (ln of with over without; NaN when either is 0),
    ``med_with{i}``, ``med_without{i}``; and ``excluded_count``, ``excluded_share`` (of the window),
    ``score_with``, ``score_without``, ``headline_change`` (without minus with), ``band_with``,
    ``band_without`` (band numbers), ``band_changed``. ``frame`` supplies the index and the band edges
    come from ``params``; the "with" headline is recomputed here from ``x`` so the two sides are
    produced by the same code.
    """
    norm = params["normalisation"]
    window, mad_scale, clip = norm["window"], norm["mad_scale"], norm["clip"]
    weights = params["weights"]["base"]
    edges = params["bands"]["edges"]
    signals = frame[["x1", "x2", "x3"]] if x is None else x
    values = signals.to_numpy(dtype=float)
    index = signals.index
    lo, hi = stages.to_period(exclude[0]), stages.to_period(exclude[1])
    excluded = np.array([lo <= p <= hi for p in index])
    first = stages.to_period(first_month if first_month is not None else exclude[0])

    def composite(z):
        c = weights[0] * z[:, 0]
        for i in range(1, len(weights)):
            c = c + weights[i] * z[:, i]
        return c

    def headline_from(z, keep):
        c = composite(z)
        med_c, mad_c = _median_mad(c[keep][:, None])
        zz, _ = stages.apply_yardstick(c[-1], med_c[0], mad_c[0], mad_scale=mad_scale, clip=clip)
        return float(stages.headline(zz))

    rows = {}
    for k in range(window - 1, len(index)):
        t = index[k]
        if t < first:
            continue
        w = values[k - window + 1 : k + 1]
        if np.isnan(w).any():
            continue
        drop = excluded[k - window + 1 : k + 1]
        keep = ~drop
        if not keep.any():
            raise ValueError(f"{t}: every month of the window is excluded")
        med_a, mad_a = _median_mad(w)
        med_b, mad_b = _median_mad(w[keep])
        z_a, _ = stages.apply_yardstick(w, med_a, mad_a, mad_scale=mad_scale, clip=clip)
        z_b, _ = stages.apply_yardstick(w, med_b, mad_b, mad_scale=mad_scale, clip=clip)
        everything = np.ones(window, dtype=bool)
        score_a = headline_from(z_a, everything)
        score_b = headline_from(z_b, keep)
        row = {}
        for i, name in enumerate(PILLARS):
            sa, sb = mad_scale * mad_a[i], mad_scale * mad_b[i]
            row[f"scale_with{name}"] = float(sa)
            row[f"scale_without{name}"] = float(sb)
            row[f"log_scale_ratio{name}"] = float(math.log(sa / sb)) if sa > 0 and sb > 0 else float("nan")
            row[f"med_with{name}"] = float(med_a[i])
            row[f"med_without{name}"] = float(med_b[i])
        row["excluded_count"] = int(drop.sum())
        row["excluded_share"] = float(drop.sum() / window)
        row["score_with"] = score_a
        row["score_without"] = score_b
        row["headline_change"] = score_b - score_a
        row["band_with"] = int(stages.band_index_of(score_a, edges))
        row["band_without"] = int(stages.band_index_of(score_b, edges))
        row["band_changed"] = row["band_with"] != row["band_without"]
        rows[t] = row
    return pd.DataFrame.from_dict(rows, orient="index")


# -- sanity episodes -------------------------------------------------------------------------

_EPISODE_COLUMNS = ("x1", "x2", "x3", "z1", "z2", "z3", "score")


def episode_summary(frame, episodes, *, history_end=None):
    """Mean, minimum, maximum and count of each pillar signal, pillar z and the headline in each episode.

    ``episodes`` are ``"YYYY-MM..YYYY-MM"`` strings; the token ``history_end`` as the end means
    ``history_end`` (default: the last month of ``frame``). No returns or price data is involved; the
    reader compares the signs and sizes with well-known liquidity episodes.
    """
    last = history_end if history_end is not None else str(frame.index[-1])
    out = []
    for episode in episodes:
        start, _, stop = episode.partition("..")
        stop = last if stop == "history_end" else stop
        sub = frame.loc[stages.to_period(start) : stages.to_period(stop)]
        entry = {"episode": episode, "start": start, "end": stop, "months": int(len(sub))}
        for col in _EPISODE_COLUMNS:
            vals = sub[col].dropna().to_numpy(dtype=float)
            entry[col] = (
                {"n": 0, "mean": None, "min": None, "max": None}
                if vals.size == 0
                else {"n": int(vals.size), "mean": float(vals.mean()), "min": float(vals.min()), "max": float(vals.max())}
            )
        out.append(entry)
    return out


# -- working-readings check (D-04) -----------------------------------------------------------


def _runs(months):
    """Maximal runs of consecutive ``Period`` months as ``[(first, last, length)]`` strings."""
    runs, start, prev = [], None, None
    for m in sorted(months):
        if start is None:
            start = prev = m
        elif m == prev + 1:
            prev = m
        else:
            runs.append((str(start), str(prev), (prev - start).n + 1))
            start = prev = m
    if start is not None:
        runs.append((str(start), str(prev), (prev - start).n + 1))
    return runs


def _prints_touching(frame, affected, window):
    """Print months (rows with a score) whose window of ``window`` months holds an affected month."""
    index = frame.index
    pos = {p: k for k, p in enumerate(index)}
    hit_positions = sorted(pos[m] for m in affected if m in pos)
    scored = frame["score"].notna().to_numpy()
    touched = []
    for k in np.flatnonzero(scored):
        if any(k - window + 1 <= h <= k for h in hit_positions):
            touched.append(index[k])
    return touched


def _summary_of_prints(frame, touched):
    total = int(frame["score"].notna().sum())
    touched_set = set(touched)
    official = frame["official"].fillna(False).astype(bool)
    return {
        "prints_touched": len(touched),
        "prints_total": total,
        "official_prints_touched": int(sum(bool(official.loc[p]) for p in touched)),
        "official_prints_total": int(official.sum()),
        "first_touched": str(touched[0]) if touched else None,
        "last_touched": str(touched[-1]) if touched else None,
        "first_print_free": next(
            (str(p) for p in frame.index[frame["score"].notna().to_numpy()] if p not in touched_set), None
        ),
    }


def working_readings_check(frame, census, params):
    """Observations for the owner about where the data meets the working readings K38 and K40 (D-04).

    ``frame`` is the ``compute_monthly`` frame, ``census`` a mapping with ``"provenance"``
    (``{series_id: provenance dict}``, the inputs' provenance files). Returns a list of dicts
    ``{"check", "status", "detail"}``; ``status`` is ``"observation"`` (something the owner should
    know), ``"no_contradiction"`` (the check ran and found nothing against the reading) or
    ``"contradiction"`` (the data contradicts the reading). Nothing is adjusted or removed.
    """
    window = params["normalisation"]["window"]
    lags = [leg["lag"] for leg in params["growth"]["legs"]]
    found = []

    def add(check, status, detail):
        found.append({"check": check, "status": status, "detail": detail})

    printed = frame["score"].notna()

    # MAD-zero windows (K38 S3 reading: z = 0 and a flag).
    zero = {}
    for col in ("mad_zero1", "mad_zero2", "mad_zero3", "mad_zeroC"):
        flags = frame[col].fillna(False).astype(bool) & printed
        zero[col] = [str(p) for p in frame.index[flags.to_numpy()]]
    total = sum(len(v) for v in zero.values())
    add(
        "mad_zero_windows",
        "observation" if total else "no_contradiction",
        {"windows_with_mad_zero": {k: len(v) for k, v in zero.items()}, "months": zero, "prints": int(printed.sum())},
    )

    provenance = census.get("provenance", {})
    # Flags recorded in the inputs' provenance files.
    flags = {}
    for series_id, prov in sorted(provenance.items()):
        for entry in prov.get("flags", []):
            flags.setdefault(series_id, {}).setdefault(entry["flag"], []).append(entry["obs_date"])
    add("provenance_flags", "observation" if flags else "no_contradiction", flags)

    x_ok = {i: frame[f"x{i}"].notna() for i in (1, 2, 3)}

    def affected_growth_months(levels_months, pillar, with_t):
        out = set()
        for s in levels_months:
            for shift in ([0] if with_t else []) + lags:
                m = s + shift
                if m in set(frame.index) and bool(x_ok[pillar].loc[m]):
                    out.add(m)
        return out

    # Japan 2003 definition step (K40 3, K33 open): which print windows hold a growth month that uses it.
    jp_months = [stages.to_period(m) for m in params["inputs"]["jp_m2"].get("definition_step_months", [])]
    jp_affected = affected_growth_months(jp_months, 2, with_t=False)
    jp_touched = _prints_touching(frame, jp_affected, window)
    add(
        "japan_definition_step_in_print_windows",
        "observation" if jp_touched else "no_contradiction",
        {
            "step_months": [str(m) for m in jp_months],
            "growth_months_using_a_step_month_level": sorted(str(m) for m in jp_affected),
            **_summary_of_prints(frame, jp_touched),
        },
    )

    # BIS backfill of China total assets (K40 2).
    bis_months = [stages.to_period(d) for d in flags.get("cn_pboc_assets", {}).get("bis_backfill", [])]
    bis_affected = affected_growth_months(bis_months, 1, with_t=True)
    bis_touched = _prints_touching(frame, bis_affected, window)
    add(
        "bis_backfill_in_print_windows",
        "observation" if bis_touched else "no_contradiction",
        {
            "bis_backfill_months": len(bis_months),
            "runs": _runs(bis_months),
            "growth_months_using_a_backfilled_level": len(bis_affected),
            **_summary_of_prints(frame, bis_touched),
        },
    )

    # ON RRP zero spans (K40 1: a Wednesday stock, zero when nothing is outstanding).
    rrp = frame["agg.us_on_rrp"]
    zero_months = [p for p, v in zip(frame.index, rrp) if v == 0.0]
    add(
        "on_rrp_zero_spans",
        "observation" if zero_months else "no_contradiction",
        {
            "months_with_zero_stock": len(zero_months),
            "runs": _runs(zero_months),
            "zero_months_that_are_print_months": sum(1 for p in zero_months if bool(printed.loc[p])),
        },
    )

    # Plausibility (K38 S4): levels positive, ON RRP not above Fed assets, no gaps among prints.
    problems = []
    for name in ("F", "R", "M", "D"):
        bad = [str(p) for p, v in zip(frame.index, frame[name]) if v == v and v <= 0]
        if bad:
            problems.append({"level": name, "non_positive_months": bad})
    fed = frame["agg.us_fed_total_assets"] * params["inputs"]["us_fed_total_assets"]["scale"]
    rrp_usd = frame["agg.us_on_rrp"] * params["inputs"]["us_on_rrp"]["scale"]
    above = [str(p) for p, a, b in zip(frame.index, rrp_usd, fed) if a == a and b == b and a > b]
    if above:
        problems.append({"on_rrp_above_fed_assets": above})
    add("level_plausibility", "contradiction" if problems else "no_contradiction", problems or "F, R, M, D positive; ON RRP not above Fed assets")

    # First print and window completeness (K40 4, RESEARCH 4.1).
    official = frame["official"].fillna(False).astype(bool)
    first_print = stages.to_period(params["calendar"]["first_print"])
    warm = [stages.to_period(m) for m in params["calendar"].get("warmup_months", [])]
    official_months = list(frame.index[official.to_numpy()])
    span = (
        pd.period_range(official_months[0], official_months[-1], freq="M") if official_months else pd.PeriodIndex([], freq="M")
    )
    gaps = [str(p) for p in span if p not in set(official_months)]
    problems = []
    if not official_months or official_months[0] != first_print:
        problems.append(f"first official print is {official_months[0] if official_months else None}, not {first_print}")
    for m in warm:
        if m in set(official_months):
            problems.append(f"warm-up month {m} is official")
    if gaps:
        problems.append({"months_without_a_print_inside_the_span": gaps})
    add("first_print_and_completeness", "contradiction" if problems else "no_contradiction", problems or {
        "first_official": str(official_months[0]), "last_official": str(official_months[-1]), "prints": len(official_months)})

    # Largest month-to-month log change of each level (K38 S4: a factor slip shows here).
    jumps = {}
    for name in ("F", "R", "M", "D"):
        series = frame[name].astype(float)
        with np.errstate(invalid="ignore", divide="ignore"):  # a non-positive level is reported by level_plausibility
            change = np.log(series / series.shift(1)).abs()
        if change.notna().any():
            k = change.idxmax()
            jumps[name] = {"month": str(k), "abs_log_change": float(change.loc[k])}
    add("largest_monthly_level_changes", "observation", jumps)
    return found
