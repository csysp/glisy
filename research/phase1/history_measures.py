"""Measures over the first real history of GLI v1.0 (plan 02-09; D-04, D-14, D-18).

Research tooling, not the ``gli`` package (K36). Every function reads its numbers from the
methodology dict or from its arguments and uses the stage functions of ``liqindex`` (in
particular ``stages.apply_yardstick``), never a second formula.

* ``band_indicators``: the 0/1 band indicator matrix, from ``g2stats.band_index`` so the
  bands have one definition.
* ``distortion_2020``: what the 2020 to 2022 months do to the yardsticks (pre-registered
  ``[diagnostics.distortion_2020]``). Reported, never applied (D-05).
* ``episode_summary``: mean and range of each pillar signal, pillar z and the score in the
  pre-registered sanity episodes. No returns data (SC5).
* ``working_readings_check``: observations for the owner where the real data touches a
  working reading (D-04): MAD-zero windows, months where the Japan definition step or the BIS
  backfill enter a print window, ON RRP zero spans, missing monthly values.
"""

from __future__ import annotations

import math

import g2stats
import numpy as np
import pandas as pd
from liqindex import stages


def band_indicators(scores, edges) -> np.ndarray:
    """(N, len(edges) + 1) array of 0/1 band indicators of ``scores`` (lower-inclusive)."""
    idx = np.asarray(g2stats.band_index(scores, edges)).ravel()
    out = np.zeros((idx.size, len(edges) + 1))
    out[np.arange(idx.size), idx] = 1.0
    return out


def _median_mad(values):
    """Median and unscaled MAD about the median of a 1-D array, or (nan, nan) when empty."""
    if values.size == 0:
        return float("nan"), float("nan")
    med = float(np.median(values))
    return med, float(np.median(np.abs(values - med)))


def distortion_2020(frame, x, params, *, exclude=("2020-03", "2022-12"), first_print_month="2020-03"):
    """Effect of the excluded months on the yardsticks of each print window.

    ``frame`` is the monthly frame of ``compute_monthly`` (its ``PeriodIndex`` and a ``score`` that
    is present exactly in the print months); ``x`` holds the pillar signals ``x1..x3`` for the same
    index (a DataFrame with those columns, or a (T, 3) array). For each print month from
    ``first_print_month`` the window is the ``normalisation.window`` months ending at the print
    month, ``exclude`` is an inclusive month range, and the yardsticks are formed twice: from the
    whole window and from the window without the excluded months.

    Columns of the returned frame (indexed by print month):

    ``scale_full<i>``, ``scale_excl<i>``  ``mad_scale`` times the MAD of pillar ``i`` with and without the excluded months
    ``scale_log_ratio<i>``  ``ln(scale_full / scale_excl)``: positive when the excluded months widen the scale
                            (missing when either scale is zero)
    ``score_full``  headline from the whole-window yardsticks, both stages (the frozen computation)
    ``score_excl``  headline when stage one uses the excluded-window median and MAD of each pillar
                    (applied to every month of the window) and stage two uses the median and MAD of the
                    composite over the months that are not excluded
    ``headline_change``  ``score_excl - score_full``
    ``excluded_share``  excluded months in the window divided by the window length
    ``n_kept``  months of the window that are not excluded

    Both stages use ``stages.apply_yardstick`` (clip and the zero-MAD rule included).
    """
    norm = params["normalisation"]
    window, mad_scale, clip = norm["window"], norm["mad_scale"], norm["clip"]
    weights = params["weights"]["base"]
    xa = x[["x1", "x2", "x3"]].to_numpy(dtype=float) if hasattr(x, "columns") else np.asarray(x, dtype=float)
    index = frame.index
    if xa.shape != (len(index), 3):
        raise ValueError("x must have one row per month of frame and three pillar columns")
    lo, hi = stages.to_period(exclude[0]), stages.to_period(exclude[1])
    excluded = np.array([lo <= p <= hi for p in index])
    first = stages.to_period(first_print_month)
    scores = frame["score"].to_numpy(dtype=float)

    def composite(z):
        total = weights[0] * z[:, 0]
        for i in range(1, len(weights)):
            total = total + weights[i] * z[:, i]
        return total

    rows, labels = [], []
    for pos in range(window - 1, len(index)):
        period = index[pos]
        if period < first or np.isnan(scores[pos]):
            continue
        win = xa[pos - window + 1 : pos + 1]
        keep = ~excluded[pos - window + 1 : pos + 1]
        if not keep.any():
            raise ValueError(f"{period}: the window holds only excluded months")
        row = {}
        med_f = np.empty(3)
        mad_f = np.empty(3)
        med_e = np.empty(3)
        mad_e = np.empty(3)
        for i in range(3):
            med_f[i], mad_f[i] = _median_mad(win[:, i])
            med_e[i], mad_e[i] = _median_mad(win[keep, i])
            full, excl = mad_scale * mad_f[i], mad_scale * mad_e[i]
            row[f"scale_full{i + 1}"] = float(full)
            row[f"scale_excl{i + 1}"] = float(excl)
            row[f"scale_log_ratio{i + 1}"] = math.log(full / excl) if full > 0 and excl > 0 else float("nan")

        def score_with(med, mad, keep_mask):
            z, _ = stages.apply_yardstick(win, med[None, :], mad[None, :], mad_scale=mad_scale, clip=clip)
            c = composite(z)
            med_c, mad_c = _median_mad(c[keep_mask])
            z_t, _ = stages.apply_yardstick(c[-1], med_c, mad_c, mad_scale=mad_scale, clip=clip)
            return float(stages.headline(z_t))

        score_full = score_with(med_f, mad_f, np.ones_like(keep))
        score_excl = score_with(med_e, mad_e, keep)
        row.update(
            score_full=score_full,
            score_excl=score_excl,
            headline_change=score_excl - score_full,
            excluded_share=float((~keep).sum() / window),
            n_kept=int(keep.sum()),
        )
        rows.append(row)
        labels.append(period)
    return pd.DataFrame(rows, index=pd.PeriodIndex(labels, freq="M"))


def _episode_bounds(text, history_end):
    start, separator, end = text.partition("..")
    if not separator:
        raise ValueError(f"episode {text!r} is not of the form 'YYYY-MM..YYYY-MM'")
    return stages.to_period(start), stages.to_period(history_end if end == "history_end" else end)


def episode_summary(frame, episodes, *, history_end=None, columns=("x1", "x2", "x3", "z1", "z2", "z3", "score")):
    """Mean and range of ``columns`` over each episode (inclusive month ranges, ``"A..B"`` text).

    ``"..history_end"`` as the end means the last month of ``history_end`` (default: the last month of
    ``frame``). Only months where the column has a value count; ``n`` is that count, so an episode
    that starts before the first print reports ``n`` for ``z`` and ``score`` honestly.
    """
    end_default = history_end if history_end is not None else str(frame.index[-1])
    out = []
    for text in episodes:
        start, end = _episode_bounds(text, end_default)
        mask = np.array([start <= p <= end for p in frame.index])
        entry = {"episode": text, "start": str(start), "end": str(end), "months": int(mask.sum()), "columns": {}}
        for name in columns:
            values = frame.loc[mask, name].dropna().to_numpy(dtype=float)
            entry["columns"][name] = {
                "n": int(values.size),
                "mean": float(values.mean()) if values.size else None,
                "min": float(values.min()) if values.size else None,
                "max": float(values.max()) if values.size else None,
            }
        out.append(entry)
    return out


def _spans(flags):
    """Consecutive runs of True in a boolean sequence as ``(start_pos, end_pos)`` pairs."""
    runs, begin = [], None
    for pos, flag in enumerate(flags):
        if flag and begin is None:
            begin = pos
        elif not flag and begin is not None:
            runs.append((begin, pos - 1))
            begin = None
    if begin is not None:
        runs.append((begin, len(flags) - 1))
    return runs


def _pillars_using(input_id, params):
    """Pillar names whose signal depends on ``input_id`` through the aggregates."""
    aggregates = [
        name
        for name, table in params["aggregates"].items()
        if isinstance(table, dict) and any(term["input"] == input_id for term in table.get("terms", []))
    ]
    return [
        name
        for name in params["pillars"]["order"]
        if any(term["aggregate"] in aggregates for term in params["pillars"][name]["terms"])
    ]


def working_readings_check(frame, census, params):
    """Observations for the owner where real data touches a working reading (D-04).

    ``census`` maps an input id to its provenance flags, ``[{"obs_date": "YYYY-MM", "flag": ...}]``
    (the ``flags`` list of ``research/phase1/inputs/<id>.provenance.json``). Returns a list of
    dicts ``{"id", "kind", "observation", ...details}``; an item with ``count`` 0 states that the
    thing looked for does not occur. Nothing here changes a value (D-05).
    """
    window = params["normalisation"]["window"]
    index = frame.index
    first_print = stages.to_period(params["calendar"]["first_print"])
    growth_start = stages.to_period(params["calendar"]["growth_start"])
    lags = sorted({0, *(leg["lag"] for leg in params["growth"]["legs"])})
    has_score = ~frame["score"].isna().to_numpy()
    official = frame["official"].to_numpy(dtype=bool)
    items = []

    zero_cols = [c for c in ("mad_zero1", "mad_zero2", "mad_zero3", "mad_zeroC") if c in frame.columns]
    zero_rows = frame.loc[has_score, zero_cols].fillna(False).astype(bool)
    flagged = zero_rows.any(axis=1)
    items.append(
        {
            "id": "mad_zero_windows",
            "kind": "mad_zero",
            "count": int(flagged.sum()),
            "months": [str(p) for p in zero_rows.index[flagged.to_numpy()]],
            "columns": {c: int(zero_rows[c].sum()) for c in zero_cols},
            "observation": (
                f"{int(flagged.sum())} of {len(zero_rows)} scored windows have a MAD of exactly zero in at least one "
                "pillar or in the composite (z set to 0 under the working reading K38 S1)"
            ),
        }
    )

    for input_id, flags in census.items():
        by_kind = {}
        for entry in flags:
            by_kind.setdefault(entry["flag"], []).append(entry["obs_date"])
        for kind, months in sorted(by_kind.items()):
            affected = set()
            for month in months:
                for lag in lags:
                    target = stages.to_period(month) + lag
                    if growth_start <= target <= index[-1]:
                        affected.add(target)
            hit_positions = [
                pos
                for pos in range(window - 1, len(index))
                if has_score[pos] and any(index[pos - window + 1] <= m <= index[pos] for m in affected)
            ]
            pillars = _pillars_using(input_id, params)
            hit_months = [str(index[p]) for p in hit_positions]
            hit_official = [str(index[p]) for p in hit_positions if official[p]]
            items.append(
                {
                    "id": f"{input_id}_{kind}",
                    "kind": kind,
                    "input": input_id,
                    "pillars": pillars,
                    "flagged_levels": sorted(months),
                    "growth_months_affected": sorted(str(m) for m in affected),
                    "count": len(hit_months),
                    "official_count": len(hit_official),
                    "first_print_affected": hit_months[0] if hit_months else None,
                    "last_print_affected": hit_months[-1] if hit_months else None,
                    "observation": (
                        f"{len(months)} flagged {kind} level month(s) of {input_id} ({min(months)} to {max(months)}) "
                        f"reach the growth of month(s) {min(map(str, affected)) if affected else 'none'} to "
                        f"{max(map(str, affected)) if affected else 'none'} of pillar(s) {', '.join(pillars) or 'none'}; "
                        f"{len(hit_months)} scored window(s) contain such a month, {len(hit_official)} of them official prints"
                    ),
                }
            )

    if "agg.us_on_rrp" in frame.columns:
        zero = (frame["agg.us_on_rrp"].to_numpy(dtype=float) == 0.0).tolist()
        spans = [
            {"start": str(index[a]), "end": str(index[b]), "months": b - a + 1} for a, b in _spans(zero)
        ]
        items.append(
            {
                "id": "us_on_rrp_zero_spans",
                "kind": "zero_span",
                "count": int(sum(zero)),
                "spans": spans,
                "observation": (
                    f"the monthly ON RRP value is exactly zero in {int(sum(zero))} month(s) over {len(spans)} span(s); "
                    "a Wednesday stock of zero is the working reading K40 (1) and means no operation was outstanding"
                ),
            }
        )

    missing = {}
    for column in [c for c in frame.columns if c.startswith("agg.")]:
        gaps = [str(p) for p in index[frame[column].isna().to_numpy()] if p >= growth_start]
        if gaps:
            missing[column[4:]] = gaps
    items.append(
        {
            "id": "missing_monthly_values",
            "kind": "missing",
            "count": int(sum(len(v) for v in missing.values())),
            "months_by_input": missing,
            "observation": (
                "months from the growth start with no monthly value (no fill, K38 S2): "
                + (", ".join(f"{k} {len(v)}" for k, v in missing.items()) if missing else "none")
            ),
        }
    )
    return items
