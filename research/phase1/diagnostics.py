"""Pre-registered diagnostics for gate G2 (plan 02-12; D-18, D-33, D-05, D-30).

One function per pre-registered diagnostic (``research/phase1/preregistered.toml``,
``[diagnostics.*]``). Every function only MEASURES: nothing here adjusts, floors or
replaces a value of the frozen index, and a threshold is a reporting flag (D-05). A
diagnostic that needs a variant of the pipeline (China removed, a counterfactual Japan
definition) runs the real ``liqindex`` code on a deep copy of the parameters or the
observations and never touches the originals (RESEARCH pitfall 13: variants are not
covered by the frozen goldens, so each function has a synthetic-data unit test).

"Print windows" are the 120-month windows ending at the months that carry an official
print (``frame["official"]``): 2014-01 to the last complete month. All numbers are
current vintage (D-13). Pure functions of their arguments except ``legacy_level_check``,
which reads repository text files and never fetches anything. Research tooling, not the
``gli`` service package (K36). The dollar pillar is the "synthetic dollar index" (D8).
"""

from __future__ import annotations

import calendar
import copy
import math
import re
from datetime import date
from pathlib import Path
from typing import NamedTuple

import numpy as np
import pandas as pd
from liqindex import pipeline, stages
from liqio.loaders import parse_boj_csv

_PILLARS = ("x1", "x2", "x3")


# -- shared pieces ----------------------------------------------------------------------


def _x_array(x) -> np.ndarray:
    arr = x.to_numpy(dtype=float) if hasattr(x, "to_numpy") else np.asarray(x, dtype=float)
    if arr.ndim != 2 or arr.shape[1] != 3:
        raise ValueError("x must have shape (T, 3): the three pillar signals")
    return arr


def _float(value):
    """A plain float, or None for a missing value."""
    value = float(value)
    return None if math.isnan(value) else value


def _floats(values) -> list:
    return [_float(v) for v in np.asarray(values, dtype=float).ravel()]


class PrintStage(NamedTuple):
    """Stage one and stage two on every print window, exactly as the pipeline forms them."""

    periods: list  # "YYYY-MM" of the window ends
    one: stages.StageOne  # z (m, W, 3), med, mad (unscaled), mad_zero
    two: stages.StageTwo  # C (m, W), C_t, medC, madC (unscaled), Z, mad_zero
    mad_scale: float
    clip: float
    weights: list
    windows: np.ndarray  # (m, W, 3): the raw pillar signals of each print window


def print_stage(frame, x, params) -> PrintStage:
    """``stage_one`` and ``stage_two`` on the windows ending at print months.

    ``frame`` is the ``compute_monthly`` frame (its index and its ``official`` flag choose
    the windows); ``x`` holds the three pillar signals aligned with ``frame`` (the frame's
    own ``x1``, ``x2``, ``x3`` columns for the frozen run). The windows are built exactly
    as ``liqindex.pipeline`` builds them: ``normalisation.window`` months ending at t,
    t included, complete for all three signals.
    """
    norm = params["normalisation"]
    window, mad_scale, clip = norm["window"], norm["mad_scale"], norm["clip"]
    arr = _x_array(x)
    if len(arr) != len(frame):
        raise ValueError("x and frame must have the same length")
    n = len(arr) - window + 1
    if n < 1:
        raise ValueError("fewer months than one window")
    windows = np.moveaxis(np.lib.stride_tricks.sliding_window_view(arr, window, axis=0), 2, 1)  # (n, W, 3)
    complete = ~np.isnan(windows).any(axis=(1, 2))
    official = frame["official"].to_numpy(dtype=bool)[window - 1 :]
    select = complete & official
    if not select.any():
        raise ValueError("no print window: no official month has a complete window")
    one = stages.stage_one(windows[select], mad_scale=mad_scale, clip=clip)
    weights = list(params["weights"]["base"])
    two = stages.stage_two(one.z, weights, mad_scale=mad_scale, clip=clip)
    periods = [str(p) for p in frame.index[window - 1 :][select]]
    return PrintStage(periods, one, two, mad_scale, clip, weights, windows[select])


def _summary(values) -> dict:
    """Mean, minimum and maximum of the finite values of ``values`` per column."""
    arr = np.asarray(values, dtype=float)
    return {
        "mean": [_float(v) for v in np.nanmean(arr, axis=0)],
        "min": [_float(v) for v in np.nanmin(arr, axis=0)],
        "max": [_float(v) for v in np.nanmax(arr, axis=0)],
    }


# -- (c) effective weights --------------------------------------------------------------


def effective_weights(frame, x, params) -> dict:
    """Variance share of each standardised pillar in the composite, per print window.

    For the window ending at each print month, with the in-window clipped z of stage one
    (the window's own median and MAD) and the composite C of stage two,

        EW_i = w_i * cov(z_i, C) / var(C)

    over the 120 in-window values, population moments (ddof 0); the three shares of a
    window sum to 1 because ``C = sum w_i z_i``. A window in which C has zero variance has
    no shares (reported as missing and counted in ``n_degenerate``). Returned: the
    nominal weights, the mean, minimum and maximum of each pillar's share over the print
    months, ``max_abs_sum_error`` (largest ``|sum - 1|`` over the windows with shares) and
    the per-window shares. Reported, never applied (D-05).
    """
    ps = print_stage(frame, x, params)
    z, C = ps.one.z, ps.two.C  # (m, W, 3), (m, W)
    zc = z - z.mean(axis=1, keepdims=True)
    cc = C - C.mean(axis=1, keepdims=True)
    cov = (zc * cc[..., None]).mean(axis=1)  # (m, 3)
    var = (cc**2).mean(axis=1)  # (m,)
    degenerate = var <= 0.0
    weights = np.asarray(ps.weights, dtype=float)
    with np.errstate(divide="ignore", invalid="ignore"):
        ew = weights[None, :] * cov / var[:, None]
    ew[degenerate] = np.nan
    sums = ew.sum(axis=1)
    live = ~degenerate
    summary = _summary(ew[live]) if live.any() else {"mean": [None] * 3, "min": [None] * 3, "max": [None] * 3}
    return {
        "nominal": [float(w) for w in weights],
        "moments": "population (ddof 0) over the in-window values of each print window",
        "n_windows": int(len(ps.periods)),
        "n_degenerate": int(degenerate.sum()),
        **summary,
        "max_abs_sum_error": _float(np.abs(sums[live] - 1.0).max()) if live.any() else None,
        "per_window": {"periods": ps.periods, "ew": [_floats(row) for row in ew]},
    }


# -- (e) MAD floor ----------------------------------------------------------------------


def mad_floor(frame, x, params, *, flag_threshold) -> dict:
    """Smallest ``mad_scale * MAD`` per pillar (and of the composite) over the print windows.

    Also the number and share of print windows whose scaled MAD is strictly below
    ``flag_threshold`` (the pre-registered 0.002 reads "0.2 percentage points of blended
    annualised log growth"). A window with MAD 0 has z = 0 by the methodology's MAD-zero
    rule and is counted here. The threshold is a reporting flag, never a floor applied to
    the calculation (D-05). Ties for the smallest value resolve to the earliest window.
    """
    ps = print_stage(frame, x, params)
    columns = {name: ps.mad_scale * ps.one.mad[:, i] for i, name in enumerate(_PILLARS)}
    columns["C"] = ps.mad_scale * ps.two.madC
    out = {
        "flag_threshold": float(flag_threshold),
        "n_windows": int(len(ps.periods)),
        "mad_scale": float(ps.mad_scale),
        "rule": "a reporting flag, never a floor applied (D-05)",
    }
    for name, column in columns.items():
        position = int(np.argmin(column))
        below = column < flag_threshold
        out[name] = {
            "min_scaled_mad": _float(column[position]),
            "min_period": ps.periods[position],
            "n_below": int(below.sum()),
            "share_below": float(below.mean()),
        }
    return out


# -- (f) clip share ---------------------------------------------------------------------


def clip_share(frame, x, params) -> dict:
    """How often the clip at plus or minus ``clip`` binds, over the print windows.

    ``pillar_month_share``: share of print months with ``|z_i(t)| = clip`` per pillar (the
    current window's z at its last month); ``composite_month_share``: share with
    ``|Z(t)| = clip``; ``in_window_share``: share of the clipped in-window ``z_i(s)`` over
    all print windows per pillar and for all three together. A window with MAD 0 has z = 0
    and nothing clipped.
    """
    ps = print_stage(frame, x, params)
    clipped = np.abs(ps.one.z) >= ps.clip  # (m, W, 3); np.clip leaves exactly +-clip
    at_t = clipped[:, -1, :]
    composite = np.abs(ps.two.Z) >= ps.clip
    return {
        "clip": float(ps.clip),
        "n_print_months": int(len(ps.periods)),
        "pillar_month_count": {name: int(at_t[:, i].sum()) for i, name in enumerate(_PILLARS)},
        "pillar_month_share": {name: float(at_t[:, i].mean()) for i, name in enumerate(_PILLARS)},
        "composite_month_count": int(composite.sum()),
        "composite_month_share": float(composite.mean()),
        "in_window_share": {
            **{name: float(clipped[:, :, i].mean()) for i, name in enumerate(_PILLARS)},
            "all": float(clipped.mean()),
        },
        "note": "|Z| = 3 is a score of 0.135 or 99.865, which the displayed headline shows as 0.1 or 99.9",
    }


# -- (h) China dominance ----------------------------------------------------------------

CHINA_INPUTS = ("cn_m2", "cn_pboc_assets")


def _term_levels(frame, params, name) -> pd.DataFrame:
    """Level of each term of aggregate ``name`` in US dollars: ``sign * scale * value * k``."""
    columns = {}
    for term in params["aggregates"][name]["terms"]:
        spec = params["inputs"][term["input"]]
        k = params["fx"]["k"][term["k"]]["value"] if "k" in term else 1.0
        columns[term["input"]] = term["sign"] * spec["scale"] * frame[f"agg.{term['input']}"] * k
    return pd.DataFrame(columns, index=frame.index)


def _log1p_over(r: pd.Series) -> pd.Series:
    """``ln(1 + r) / r``, with its series ``1 - r/2 + r^2/3`` where ``|r|`` is tiny."""
    small = r.abs() < 1e-8
    safe = r.where(~small, 1.0)
    return (np.log1p(safe) / safe).where(~small, 1.0 - r / 2.0 + r**2 / 3.0)


def _decompose(terms: pd.DataFrame, legs) -> tuple[pd.Series, pd.DataFrame]:
    """Exact leg-by-leg split of the blended log growth of ``terms.sum(axis=1)`` by term.

    For a leg (weight w, annualisation a, lag L) with start shares ``s_j = term_j(t-L) / L(t-L)``
    and simple growth ``r_j = term_j(t) / term_j(t-L) - 1``: ``L(t)/L(t-L) = 1 + R`` with
    ``R = sum_j s_j r_j``, and the leg's ``w a ln(1 + R)`` is split as
    ``c_j = w a s_j r_j ln(1 + R) / R``. That is the pre-registered "level share at the start
    of the leg times the term's growth", scaled by the common factor ``ln(1 + R) / R`` so the
    parts add up to the aggregate's log growth exactly. Returns ``(g, contributions)``.
    """
    n = len(terms.columns)
    g = pd.Series(0.0, index=terms.index)
    contribution = pd.DataFrame(0.0, index=terms.index, columns=terms.columns)
    for leg in legs:
        previous = terms.shift(leg["lag"])
        share = previous.div(previous.sum(axis=1, min_count=n), axis=0)
        simple = terms / previous - 1.0
        part = share * simple
        total = part.sum(axis=1, min_count=n)
        factor = _log1p_over(total)
        scale = leg["weight"] * leg["annualisation"]
        g = g + scale * np.log1p(total)
        contribution = contribution + scale * part.mul(factor, axis=0)
    return g, contribution


def _stat(values: pd.Series) -> dict:
    live = values.dropna()
    if live.empty:
        return {"mean": None, "min": None, "max": None, "first": None, "last": None}
    return {
        "mean": float(live.mean()),
        "min": float(live.min()),
        "max": float(live.max()),
        "first": float(live.iloc[0]),
        "last": float(live.iloc[-1]),
    }


def china_dominance(obs, params, *, end, frame=None, china_inputs=CHINA_INPUTS) -> dict:
    """How much of ``g(M)`` and ``g(R)`` comes from China, and the headline without China.

    Level shares of each term in ``M`` and ``R`` at 2025 FX (the constant-FX levels the
    pipeline uses); the contribution of each term to the aggregate's blended log growth
    (exact leg-by-leg split, see ``_decompose``); the literal pre-registered product
    ``share(t-12) * own growth g_j`` with its residual against ``g`` for comparison; and
    the headline recomputed with the China terms (``cn_m2`` in ``M``, ``cn_pboc_assets``
    in ``R``) removed from a deep copy of the parameters, every stage recomputed with its
    own windows and yardsticks. Summaries are over the print months; the full monthly
    series are returned too. Nothing is adjusted (D-05).
    """
    if frame is None:
        frame = pipeline.compute_monthly(obs, params, end=end)
    legs = params["growth"]["legs"]
    official = frame["official"].to_numpy(dtype=bool)
    out = {
        "k_year": params["fx"]["k_year"],
        "china_inputs": list(china_inputs),
        "level_share": {},
        "contribution": {},
        "china_share_of_growth": {},
        "share_t12_times_own_g": {},
        "max_abs_decomposition_error": {},
        "contribution_series": {},
    }
    for name in ("M", "R"):
        terms = _term_levels(frame, params, name)
        g, contribution = _decompose(terms, legs)
        frame_g = frame[f"g.{name}"]
        level = terms.sum(axis=1, min_count=len(terms.columns))
        shares = terms.div(level, axis=0)
        live = frame_g.notna()
        error = (contribution.sum(axis=1, min_count=len(terms.columns)) - frame_g).abs()
        out["max_abs_decomposition_error"][name] = float(error[live].max())
        out["level_share"][name] = {col: _stat(shares[col][official]) for col in terms.columns}
        out["contribution"][name] = {col: _stat(contribution[col][official]) for col in terms.columns}
        denominator = float(frame_g[official].dropna().sum())
        out["china_share_of_growth"][name] = {
            col: (float(contribution[col][official].dropna().sum()) / denominator if denominator else None)
            for col in terms.columns
            if col in china_inputs
        }
        own_g = pd.DataFrame({col: stages.growth(terms[[col]], legs)[f"g.{col}"] for col in terms.columns})
        literal = (terms.shift(12).div(terms.shift(12).sum(axis=1, min_count=len(terms.columns)), axis=0) * own_g).sum(
            axis=1, min_count=len(terms.columns)
        )
        residual = (frame_g - literal)[official].dropna()
        out["share_t12_times_own_g"][name] = {
            "residual_mean": float(residual.mean()),
            "residual_max_abs": float(residual.abs().max()),
            "note": "sum over terms of share(t-12) * own blended growth, minus g; shown for comparison, not used",
        }
        out["contribution_series"][name] = {
            "periods": [str(p) for p in frame.index],
            "g": [_float(v) for v in frame_g],
            "contribution": {col: [_float(v) for v in contribution[col].where(live)] for col in terms.columns},
        }
    alt = copy.deepcopy(params)
    for name in ("M", "R"):
        alt["aggregates"][name]["terms"] = [t for t in alt["aggregates"][name]["terms"] if t["input"] not in china_inputs]
    without = pipeline.compute_monthly(obs, alt, end=end)
    common = official & without["score"].notna().to_numpy() & frame["score"].notna().to_numpy()
    diff = (without["score"] - frame["score"])[common]
    different = (without["band"] != frame["band"])[common]
    names = params["bands"]["names"]
    out["without_china"] = {
        "removed_terms": {"M": "cn_m2", "R": "cn_pboc_assets"},
        "periods": [str(p) for p in frame.index[common]],
        "score": [_float(v) for v in without["score"][common]],
        "frozen_score": [_float(v) for v in frame["score"][common]],
        "n_common": int(common.sum()),
        "mean_abs_difference": float(diff.abs().mean()),
        "max_abs_difference": float(diff.abs().max()),
        "period_of_max_abs_difference": str(diff.abs().idxmax()),
        "share_in_a_different_band": float(different.mean()),
        "band_shares_without_china": {n: float((without["band"][common] == n).mean()) for n in names},
        "band_shares_frozen": {n: float((frame["band"][common] == n).mean()) for n in names},
        "note": "every stage recomputed on a deep copy of the parameters; the frozen run is unchanged",
    }
    return out


# -- (g) seasonality --------------------------------------------------------------------


def six_month_leg(level, *, start=None, annualisation=2.0, lag=6) -> pd.Series:
    """``annualisation * ln(L_t / L_(t-lag))`` of a monthly level (the frozen six-month leg).

    ``level`` is indexed by a monthly period index (or ``YYYY-MM`` text) without gaps; a
    missing level makes its own leg and the leg ``lag`` months later missing. ``start``
    drops the months before it (the growth span begins at ``calendar.growth_start``).
    """
    s = pd.Series(level)
    s.index = pd.PeriodIndex(s.index, freq="M")
    leg = annualisation * np.log(s.astype(float) / s.astype(float).shift(lag))
    if start is not None:
        leg = leg[leg.index >= pd.Period(start, freq="M")]
    return leg


def seasonality_r2(leg) -> dict:
    """Share of the variance of ``leg`` explained by month of year: ``SS_between / SS_total``.

    ``by_month`` lists, per calendar month, the number of values, their mean and the
    ``effect`` (that mean minus the overall mean); the notebook reads January and
    February from it for China (Chinese New Year timing). Missing values are dropped.
    """
    s = pd.Series(leg).dropna()
    s.index = pd.PeriodIndex(s.index, freq="M")
    grand = float(s.mean())
    total = float(((s - grand) ** 2).sum())
    months = s.index.month
    between = 0.0
    by_month = {}
    for month in range(1, 13):
        part = s[months == month]
        if part.empty:
            continue
        mean = float(part.mean())
        between += len(part) * (mean - grand) ** 2
        by_month[f"{month:02d}"] = {"n": int(len(part)), "mean": mean, "effect": mean - grand}
    return {
        "r2": between / total if total > 0 else None,
        "n": int(len(s)),
        "first": str(s.index[0]),
        "last": str(s.index[-1]),
        "overall_mean": grand,
        "ss_between": between,
        "ss_total": total,
        "by_month": by_month,
    }


# -- (j) steps --------------------------------------------------------------------------


def growth_steps(series, months, *, span=2) -> dict:
    """Log changes within ``span`` months either side of each of ``months``; no value altered.

    ``series`` is indexed by ``YYYY-MM`` (or a monthly period index) for a monthly series and
    by ISO dates for a weekly one. A monthly change is ``ln(v_m / v_(m-1))`` against the
    previous calendar month (missing when either month is missing: nothing is filled or
    interpolated); a weekly change is against the previous observation. Rows are the
    changes dated in ``[min(months) - span, max(months) + span]`` months around the listed
    months, with ``step_month`` true for those in ``months``. ``step_max_abs`` is the largest
    absolute change in a step month and ``neighbour_median_abs`` the median absolute change
    in the other rows.
    """
    s = pd.Series(series)
    keys = [str(k) for k in s.index]
    if keys != sorted(keys) or len(set(keys)) != len(keys):
        raise ValueError("series must be sorted by date without duplicates")
    lengths = {len(k) for k in keys}
    if lengths == {7}:
        frequency = "monthly"
    elif lengths == {10}:
        frequency = "weekly"
    else:
        raise ValueError("series keys must all be YYYY-MM or all YYYY-MM-DD")
    values = s.to_numpy(dtype=float)
    if (values[~np.isnan(values)] <= 0).any():
        raise ValueError("a non-positive level has no logarithm")
    wanted = [str(pd.Period(m, freq="M")) for m in months]
    window = set()
    for month in wanted:
        base = pd.Period(month, freq="M")
        for shift in range(-span, span + 1):
            window.add(str(base + shift))
    by_key = dict(zip(keys, values))
    rows = []
    for i, key in enumerate(keys):
        month = key[:7]
        if month not in window:
            continue
        if frequency == "monthly":
            previous = by_key.get(str(pd.Period(key, freq="M") - 1), float("nan"))
        else:
            previous = values[i - 1] if i > 0 else float("nan")
        current = values[i]
        change = None if math.isnan(previous) or math.isnan(current) else math.log(current / previous)
        rows.append({"date": key, "log_change": change, "step_month": month in wanted})
    step = [abs(r["log_change"]) for r in rows if r["step_month"] and r["log_change"] is not None]
    neighbours = [abs(r["log_change"]) for r in rows if not r["step_month"] and r["log_change"] is not None]
    return {
        "frequency": frequency,
        "months": wanted,
        "span": int(span),
        "rows": rows,
        "step_max_abs": max(step) if step else None,
        "neighbour_median_abs": float(np.median(neighbours)) if neighbours else None,
        "note": "log changes as recorded; no adjustment applied (D-05, D-33)",
    }


# -- (i) robust versus plain scale -------------------------------------------------------


def robust_plain_ratio(frame, x, params) -> dict:
    """``mad_scale * MAD / sd`` per pillar for the window ending at each print month.

    ``sd`` is the population standard deviation (ddof 0) of the window's raw pillar
    values; a window with ``sd = 0`` has no ratio (missing, counted in ``n_sd_zero``).
    About 1 for Gaussian data; below 1 when outliers inflate the plain spread.
    """
    ps = print_stage(frame, x, params)
    sd = ps.windows.std(axis=1)  # (m, 3)
    robust = ps.mad_scale * ps.one.mad
    with np.errstate(divide="ignore", invalid="ignore"):
        ratio = np.where(sd > 0.0, robust / np.where(sd > 0.0, sd, 1.0), np.nan)
    out = {"periods": ps.periods, "n_windows": int(len(ps.periods)), "ratio": {}, "mean": {}, "min": {}, "max": {}, "n_sd_zero": {}}
    for i, name in enumerate(_PILLARS):
        column = ratio[:, i]
        out["ratio"][name] = _floats(column)
        finite = column[~np.isnan(column)]
        out["mean"][name] = float(finite.mean()) if finite.size else None
        out["min"][name] = float(finite.min()) if finite.size else None
        out["max"][name] = float(finite.max()) if finite.size else None
        out["n_sd_zero"][name] = int((sd[:, i] <= 0.0).sum())
    return out


# -- weight sensitivity -------------------------------------------------------------------


def weight_sensitivity(frame) -> dict:
    """Share of print months flagged ``weight_sensitive`` (the three weight sets not all in one band)."""
    official = frame["official"].to_numpy(dtype=bool)
    flagged = frame["weight_sensitive"].fillna(False).to_numpy(dtype=bool)
    n = int(official.sum())
    hits = official & flagged
    return {
        "n_print_months": n,
        "n_flagged": int(hits.sum()),
        "share": float(hits.sum()) / n if n else None,
        "periods_flagged": [str(p) for p in frame.index[hits]],
        "rule": "flag when the base, 45/35/20 and equal weight sets are not all in the same band (methodology bands.weight_sensitive_rule)",
    }


# -- five-Wednesday months ----------------------------------------------------------------


def _group_stats(changes: np.ndarray) -> dict:
    n = int(len(changes))
    return {
        "n": n,
        "mean": float(changes.mean()) if n else None,
        "sd": float(changes.std(ddof=1)) if n > 1 else None,
        "mean_abs": float(np.abs(changes).mean()) if n else None,
    }


def five_wednesday_effect(level, *, weekday=2) -> dict:
    """Spread of month-to-month log changes in four-``weekday`` and five-``weekday`` months.

    A change is ``ln(level_m / level_(m-1))`` and belongs to the group of month m (the
    month whose average has four or five Wednesdays in it; ``weekday`` 2 is Wednesday).
    ``sd`` uses ddof 1. ``sd_ratio_five_over_four`` is the five-Wednesday spread over the
    four-Wednesday spread. A month with a missing level or a missing predecessor has no change.
    """
    s = pd.Series(level).astype(float)
    s.index = pd.PeriodIndex(s.index, freq="M")
    s = s.sort_index()
    s = s.reindex(pd.period_range(s.index[0], s.index[-1], freq="M"))
    change = np.log(s / s.shift(1)).dropna()
    counts = np.array(
        [sum(1 for week in calendar.monthcalendar(p.year, p.month) if week[weekday] != 0) for p in change.index]
    )
    values = change.to_numpy()
    four, five = _group_stats(values[counts == 4]), _group_stats(values[counts == 5])
    ratio = five["sd"] / four["sd"] if five["sd"] is not None and four["sd"] else None
    return {
        "weekday": int(weekday),
        "four": four,
        "five": five,
        "sd_ratio_five_over_four": ratio,
        "n_changes": int(len(values)),
        "first": str(change.index[0]),
        "last": str(change.index[-1]),
    }


# -- Japan M2 definition step -------------------------------------------------------------


def parse_cds(text) -> dict:
    """``{"YYYY-MM": value text}`` from a BOJ ``getDataCode`` csv of the M2+CDs series."""
    _meta, rows = parse_boj_csv(text)
    return {row["obs_date"]: row["value"] for row in rows}


def japan_m2_step(obs, params, *, cds_csv, end, frame=None, months=("2004-01", "2004-02", "2004-03")) -> dict:
    """Size of the 2003 BOJ definition step in ``g(M)`` and against the pillar-2 scale.

    ``ratio_2003_04`` is the BOJ M2+CDs value over the BOJ M2 value for 2003-04 (M2+CDs from
    ``cds_csv``, M2 from the inputs: the one month where both definitions are recorded). The
    frozen run uses M2+CDs for the ``definition_step_months`` (2003-01 to 2003-03). The
    effect is measured against a counterfactual in which those months are put on the M2
    definition by dividing by the ratio (a diagnostic counterfactual only; it fabricates a
    value no source published and is never used, RESEARCH 4.1): ``effect_on_g_m`` is the frozen
    ``g(M)`` minus the counterfactual ``g(M)`` at each of ``months``, and
    ``effect_over_pillar2_scale`` divides it by ``mad_scale * MAD`` of pillar 2 over the
    window ending at the first print. ``headline`` compares the two runs' scores.
    """
    spec = params["inputs"]["jp_m2"]
    series_id = spec["series_id"]
    step_months = list(spec["definition_step_months"])
    cds = parse_cds(cds_csv)
    rows = obs[obs["series_id"] == series_id]
    m2_value = float(rows.loc[rows["obs_date"] == "2003-04", "value"].iloc[0])
    cds_value = float(cds["2003-04"])
    ratio = cds_value / m2_value
    if frame is None:
        frame = pipeline.compute_monthly(obs, params, end=end)
    counterfactual = obs.copy()
    mask = (counterfactual["series_id"] == series_id) & counterfactual["obs_date"].isin(step_months)
    counterfactual.loc[mask, "value"] = counterfactual.loc[mask, "value"] / ratio
    alt = pipeline.compute_monthly(counterfactual, params, end=end)
    first_print = stages.to_period(params["calendar"]["first_print"])
    scale = float(params["normalisation"]["mad_scale"] * frame.loc[first_print, "mad2"])
    out_months = []
    for month in months:
        period = stages.to_period(month)
        frozen, other = float(frame.loc[period, "g.M"]), float(alt.loc[period, "g.M"])
        effect = frozen - other
        out_months.append(
            {
                "month": str(period),
                "g_m_frozen": frozen,
                "g_m_counterfactual": other,
                "effect_on_g_m": effect,
                "effect_over_pillar2_scale": effect / scale if scale > 0 else None,
            }
        )
    common = frame["official"].to_numpy(dtype=bool) & frame["score"].notna().to_numpy() & alt["score"].notna().to_numpy()
    diff = (alt["score"] - frame["score"])[common]
    first = [str(first_print + k) for k in range(3)]
    return {
        "step_months": step_months,
        "m2_2003_04": m2_value,
        "m2_cds_2003_04": cds_value,
        "ratio_2003_04": ratio,
        "pillar2_scale_first_print": scale,
        "first_print": str(first_print),
        "months": out_months,
        "headline": {
            "n_common": int(common.sum()),
            "max_abs_difference": float(diff.abs().max()),
            "period_of_max_abs_difference": str(diff.abs().idxmax()),
            "mean_abs_difference": float(diff.abs().mean()),
            "first_prints": {p: _float(diff.get(pd.Period(p, freq="M"), float("nan"))) for p in first},
            "share_in_a_different_band": float((alt["band"] != frame["band"])[common].mean()),
        },
        "note": "counterfactual measured for the diagnostic only; no splice or growth-rate link is made (RESEARCH 4.1)",
    }


# -- D-11 legacy level check --------------------------------------------------------------

LEGACY_LEVELS = (101.88, 103.41)
LEGACY_ROOTS = ("docs", "BUILD_BRIEF.md", ".planning/research")
_MONTH_NAMES = (
    r"(?P<mon>Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|June?|July?|Aug(?:ust)?|"
    r"Sep(?:t(?:ember)?)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)"
)
_ISO_DATE = re.compile(r"(?<!\d)(\d{4})-(\d{2})-(\d{2})(?!\d)")
_MONTH_FIRST = re.compile(_MONTH_NAMES + r"\.? (?P<d>\d{1,2})(?:st|nd|rd|th)?,? (?P<y>\d{4})(?!\d)")
_DAY_FIRST = re.compile(r"(?<![\d-])(?P<d>\d{1,2})(?:st|nd|rd|th)? " + _MONTH_NAMES + r"\.?,? (?P<y>\d{4})(?!\d)")
_MONTH_NUMBER = {name: i for i, name in enumerate(["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"], 1)}
_BLOCK_START = re.compile(r"^\s*([-*|#]|\d+\.\s)")


def _blocks(text: str):
    block: list[str] = []
    for line in text.splitlines():
        if not line.strip():
            if block:
                yield " ".join(block)
            block = []
        elif _BLOCK_START.match(line):
            if block:
                yield " ".join(block)
            block = [line.strip()]
        else:
            block.append(line.strip())
    if block:
        yield " ".join(block)


def _sentences(text: str):
    for block in _blocks(text):
        yield from (part for part in re.split(r"(?<=[.!?])\s+", block) if part)


def _determinable_dates(sentence: str) -> list[str]:
    found = []
    for match in _ISO_DATE.finditer(sentence):
        found.append((int(match[1]), int(match[2]), int(match[3])))
    for pattern in (_MONTH_FIRST, _DAY_FIRST):
        for match in pattern.finditer(sentence):
            found.append((int(match["y"]), _MONTH_NUMBER[match["mon"][:3].lower()], int(match["d"])))
    dates = []
    for year, month, day in found:
        try:
            dates.append(date(year, month, day).isoformat())
        except ValueError:
            continue
    return sorted(set(dates))


def _level_in(sentence: str, level: float) -> bool:
    return re.search(r"(?<![\d.])" + re.escape(f"{level:.2f}") + r"(?!\d)", sentence) is not None


def _scan_repository(repo_root: Path, levels):
    """``(pairs, without_date)``: (file, level, date, sentence count) pairs and the files naming a level undated."""
    pairs, undated = [], set()
    for root in LEGACY_ROOTS:
        base = repo_root / root
        if base.is_file():
            files = [base]
        elif base.is_dir():
            files = sorted(p for p in base.rglob("*") if p.is_file() and p.suffix in (".md", ".txt"))
        else:
            continue
        for path in files:
            rel = path.relative_to(repo_root).as_posix()
            for sentence in _sentences(path.read_text(encoding="utf-8", errors="replace")):
                named = [lv for lv in levels if _level_in(sentence, lv)]
                if not named:
                    continue
                dates = _determinable_dates(sentence)
                if not dates:
                    undated.add(rel)
                    continue
                unique = len(named) == 1 and len(dates) == 1
                for lv in named:
                    for day in dates:
                        pairs.append({"file": rel, "legacy_level": lv, "date": day, "pairing": "unique" if unique else "ambiguous"})
    return pairs, sorted(undated)


def legacy_level_check(repo_root, *, levels=LEGACY_LEVELS, obs=None, params=None, rulebook_constant=None) -> dict:
    """D-11: the synthetic dollar index against the legacy transcript's 101.88 and 103.41.

    Attempted only when a repository text file (``docs/``, ``BUILD_BRIEF.md``,
    ``.planning/research/``) has a sentence that names one of the levels and a calendar date
    (``YYYY-MM-DD`` or a written-out day, month and year; a month alone is not a date);
    otherwise ``{"status": "not run", "reason": ...}``. Nothing is fetched. When a pair is
    found, the daily synthetic dollar index on that date (H.10 rates, as the frozen run reads
    them) times ``rulebook_constant`` is shown beside the legacy level; the constant was read
    visually from an image (K27), is not relied on (D-28), and the comparison is a plausibility
    check only. A date without an observation gives ``None``.
    """
    repo_root = Path(repo_root)
    pairs, undated = _scan_repository(repo_root, levels)
    base = {"levels": [float(v) for v in levels], "searched": list(LEGACY_ROOTS)}
    if not pairs:
        return {
            **base,
            "status": "not run",
            "reason": (
                "no repository text file pairs 101.88 or 103.41 with a calendar date in the same sentence, "
                "so the dates behind the legacy levels are not determinable from this repository (D-11)"
            ),
            "files_naming_a_level_without_a_date": undated,
        }
    if obs is None or params is None or rulebook_constant is None:
        raise ValueError("obs, params and rulebook_constant are required to compare a level with a date")
    daily = stages._daily_dollar_index(obs, params, "h10")
    comparisons = []
    for pair in pairs:
        value = float(daily[pair["date"]]) * float(rulebook_constant) if pair["date"] in daily.index else None
        comparisons.append(
            {
                **pair,
                "synthetic_dollar_index_x_constant": value,
                "difference": None if value is None else value - pair["legacy_level"],
            }
        )
    return {
        **base,
        "status": "run",
        "comparisons": comparisons,
        "files_naming_a_level_without_a_date": undated,
        "note": "the rulebook constant was read visually from an image (K27) and is not relied on (D-28); plausibility check only",
    }
