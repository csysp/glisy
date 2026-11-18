"""Pre-registered diagnostics of gate G2, one function per diagnostic (plan 02-12; D-18, D-30, D-33).

Research tooling for brief phase 1, not the gli service package (K36). Every function here
measures and reports; nothing is applied to the index and no threshold acts as a floor or
an adjustment (D-05). Definitions and thresholds are the ``[diagnostics.*]`` tables of
``research/phase1/preregistered.toml``; the functions take a threshold or a month list as an
argument and the notebook reads it from that file.

Window-based diagnostics (``mad_floor``, ``clip_share``, ``effective_weights``,
``robust_plain_ratio``) rebuild the windows of the pipeline from the pillar signals ``x``
(a ``(T, 3)`` array or a frame with columns ``x1, x2, x3`` on the monthly index) and run the
pipeline's own ``stages.stage_one`` and ``stages.stage_two`` on them, so they measure the
standardisation the index uses and not a copy of it. A ``frame`` with an ``official``
column (``liqindex.pipeline.compute_monthly`` output) restricts them to the print months;
``frame=None`` uses every complete window. Variants of the pipeline that these diagnostics
run (the headline without China, the Japan M2 counterfactual) are not covered by the frozen
goldens, so each function is unit-tested on synthetic data (RESEARCH pitfall 13).

Every number is at current vintage (D-13). The dollar pillar is the "synthetic dollar index"
(D8).
"""

from __future__ import annotations

import copy
import datetime as dt
import math
import re
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

from liqindex import pipeline, stages
from liqio import loaders

# -- shared helpers ---------------------------------------------------------------


def _as_array(x) -> np.ndarray:
    arr = x.to_numpy(dtype=float) if hasattr(x, "to_numpy") else np.asarray(x, dtype=float)
    if arr.ndim != 2 or arr.shape[1] != 3:
        raise ValueError("pillar signals must have shape (T, 3)")
    return arr


def _labels(frame, x, total: int) -> list[str]:
    for source in (x, frame):
        index = getattr(source, "index", None)
        if index is not None and len(index) == total:
            return [str(p) for p in index]
    return [str(i) for i in range(total)]


def print_windows(frame, x, params):
    """``(windows, ends, labels)``: the complete windows of the pipeline that end at print months.

    ``windows`` has shape (n, W, 3); ``ends`` are the row positions of the window ends in
    ``x``; ``labels`` the month text of each end. A window with a missing value is not used
    (never shortened); with a ``frame`` that has an ``official`` column only official months
    count.
    """
    arr = _as_array(x)
    window = params["normalisation"]["window"]
    total = arr.shape[0]
    count = total - window + 1
    if count < 1:
        return np.empty((0, window, 3)), np.empty(0, dtype=int), []
    views = np.moveaxis(np.lib.stride_tricks.sliding_window_view(arr, window, axis=0), 2, 1)
    ends = np.arange(window - 1, total)
    keep = ~np.isnan(views).any(axis=(1, 2))
    if frame is not None and "official" in getattr(frame, "columns", ()):
        official = frame["official"].to_numpy(dtype=bool)
        if len(official) != total:
            raise ValueError("frame and x have different lengths")
        keep &= official[ends]
    labels = _labels(frame, x, total)
    return views[keep], ends[keep], [labels[i] for i in ends[keep]]


def _stage_arrays(windows, params):
    norm = params["normalisation"]
    first = stages.stage_one(windows, mad_scale=norm["mad_scale"], clip=norm["clip"])
    second = stages.stage_two(first.z, params["weights"]["base"], mad_scale=norm["mad_scale"], clip=norm["clip"])
    return first, second


def _nan_to_none(value):
    return None if value is None or (isinstance(value, float) and math.isnan(value)) else value


def _per_pillar(values) -> list:
    return [_nan_to_none(float(v)) for v in values]


def _summary(arr) -> dict:
    """Mean, minimum, median and maximum of each column of ``arr`` ignoring NaN (None when empty)."""
    arr = np.asarray(arr, dtype=float)
    out = {}
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        for name, fn in (("mean", np.nanmean), ("min", np.nanmin), ("median", np.nanmedian), ("max", np.nanmax)):
            out[name] = _per_pillar(fn(arr, axis=0)) if arr.shape[0] else [None] * arr.shape[1]
    return out


# -- (c) effective weights --------------------------------------------------------


def effective_weights(frame, x, params) -> dict:
    """Variance share of each standardised pillar in the composite, per print window.

    For the window ending at each print month, ``EW_i = w_i * cov(z_i, C) / var(C)`` over
    the ``normalisation.window`` in-window values of the clipped stage-one ``z_i`` and the
    composite ``C = sum w_i z_i`` that ``stages.stage_one`` and ``stages.stage_two`` produce
    on that window. Population moments (ddof 0), so the three shares of a window sum to 1
    up to rounding. A window whose composite has zero variance has no shares and is counted
    in ``undefined``. ``frame`` restricts to print months (see ``print_windows``); ``x`` is
    the (T, 3) pillar signals. Returns the nominal weights, the mean, minimum and maximum of
    each pillar's share over the windows, the largest ``|sum - 1|`` and the share of each
    window by month.
    """
    windows, _ends, labels = print_windows(frame, x, params)
    weights = [float(w) for w in params["weights"]["base"]]
    out = {
        "nominal": weights,
        "moments": "population (ddof 0)",
        "n_windows": int(len(labels)),
        "undefined": 0,
        "mean": [None] * 3,
        "min": [None] * 3,
        "max": [None] * 3,
        "max_abs_sum_minus_one": None,
        "by_month": {},
    }
    if not len(labels):
        return out
    first, second = _stage_arrays(windows, params)
    z, composite = first.z, second.C
    zc = z - z.mean(axis=1, keepdims=True)
    cc = composite - composite.mean(axis=1, keepdims=True)
    cov = (zc * cc[..., None]).mean(axis=1)
    var = (cc**2).mean(axis=1)
    defined = var > 0
    shares = np.full(cov.shape, np.nan)
    shares[defined] = np.asarray(weights)[None, :] * cov[defined] / var[defined, None]
    out["undefined"] = int((~defined).sum())
    if defined.any():
        kept = shares[defined]
        out["mean"] = [float(v) for v in kept.mean(axis=0)]
        out["min"] = [float(v) for v in kept.min(axis=0)]
        out["max"] = [float(v) for v in kept.max(axis=0)]
        out["max_abs_sum_minus_one"] = float(np.abs(kept.sum(axis=1) - 1.0).max())
    out["by_month"] = {
        label: [_nan_to_none(float(v)) for v in row] for label, row in zip(labels, shares, strict=True)
    }
    return out


# -- (e) MAD floor ----------------------------------------------------------------


def mad_floor(frame, x, params, *, threshold) -> dict:
    """Smallest ``mad_scale * MAD`` per pillar over the print windows and the share below ``threshold``.

    ``threshold`` is the pre-registered flag (0.002, blended annualised log growth); it only
    labels windows in this report and is never a floor applied to the calculation (D-05). A
    window whose MAD is exactly zero (``zero_mad_windows``) is counted and is also below any
    positive threshold.
    """
    windows, _ends, labels = print_windows(frame, x, params)
    out = {
        "threshold": float(threshold),
        "n_windows": int(len(labels)),
        "min": [None] * 3,
        "min_month": [None] * 3,
        "share_below": [None] * 3,
        "count_below": [0, 0, 0],
        "zero_mad_windows": [0, 0, 0],
        "rule": "a reporting flag, never a floor applied (D-05)",
    }
    if not len(labels):
        return out
    mad_scale = params["normalisation"]["mad_scale"]
    first = stages.stage_one(windows, mad_scale=mad_scale, clip=params["normalisation"]["clip"])
    scaled = mad_scale * first.mad
    out["min"] = _per_pillar(scaled.min(axis=0))
    out["min_month"] = [labels[i] for i in scaled.argmin(axis=0)]
    below = scaled < threshold
    out["share_below"] = _per_pillar(below.mean(axis=0))
    out["count_below"] = [int(v) for v in below.sum(axis=0)]
    out["zero_mad_windows"] = [int(v) for v in (first.mad == 0).sum(axis=0)]
    return out


# -- (f) clip share ---------------------------------------------------------------


def clip_share(frame, x, params) -> dict:
    """Share of clipped values: ``z_i(t)`` per pillar and ``Z(t)`` over print months, in-window ``z`` over all windows.

    A value is clipped when its absolute value reaches ``normalisation.clip`` (the clip
    returns exactly plus or minus the bound). ``window_z_share`` counts every in-window
    ``z_i(s)`` of every print window, as pre-registered.
    """
    windows, _ends, labels = print_windows(frame, x, params)
    out = {
        "clip": float(params["normalisation"]["clip"]),
        "n_windows": int(len(labels)),
        "z_t_share": [None] * 3,
        "Z_share": None,
        "window_z_share": [None] * 3,
    }
    if not len(labels):
        return out
    first, second = _stage_arrays(windows, params)
    clip = params["normalisation"]["clip"]
    out["z_t_share"] = _per_pillar((np.abs(first.z[:, -1, :]) >= clip).mean(axis=0))
    out["Z_share"] = float((np.abs(second.Z) >= clip).mean())
    out["window_z_share"] = _per_pillar((np.abs(first.z) >= clip).mean(axis=(0, 1)))
    return out


# -- (i) robust-to-plain scale ratio ----------------------------------------------


def robust_plain_ratio(frame, x, params) -> dict:
    """``mad_scale * MAD / sd`` per pillar per print window (sd with ddof 0); near 1 for Gaussian data.

    A window with zero plain standard deviation has no ratio (None).
    """
    windows, _ends, labels = print_windows(frame, x, params)
    out = {"n_windows": int(len(labels)), "by_month": {}, **_summary(np.empty((0, 3)))}
    if not len(labels):
        return out
    mad_scale = params["normalisation"]["mad_scale"]
    first = stages.stage_one(windows, mad_scale=mad_scale, clip=params["normalisation"]["clip"])
    sd = windows.std(axis=1)
    ratio = np.full(sd.shape, np.nan)
    np.divide(mad_scale * first.mad, sd, out=ratio, where=sd > 0)
    out.update(_summary(ratio))
    out["by_month"] = {label: _per_pillar(row) for label, row in zip(labels, ratio, strict=True)}
    return out


# -- weight sensitivity -----------------------------------------------------------


def weight_sensitivity(frame) -> dict:
    """Share of print months flagged ``weight_sensitive`` (the three weight variants are not all in one band)."""
    official = frame["official"].to_numpy(dtype=bool)
    flagged = np.array([bool(v) if v is not None and v == v else False for v in frame["weight_sensitive"]])
    months = [str(p) for p in frame.index[official & flagged]]
    n_print = int(official.sum())
    return {
        "n_print": n_print,
        "n_flagged": len(months),
        "share": (len(months) / n_print) if n_print else None,
        "flagged_months": months,
    }


# -- (g) month-of-year seasonality of the six-month leg ----------------------------


def m2_six_month_leg(levels, *, start) -> pd.Series:
    """``2 ln(L_t / L_(t-6))`` of a monthly level series from month ``start`` on (calendar months, no filling)."""
    levels = levels.astype(float)
    full = pd.period_range(levels.index[0], levels.index[-1], freq="M")
    levels = levels.reindex(full)
    positive = levels.where(levels > 0)
    leg = 2.0 * np.log(positive / positive.shift(6))
    return leg.loc[pd.Period(start, freq="M") :]


def seasonality_r2(leg) -> dict:
    """Share of the variance of ``leg`` explained by month of year, and the January and February effects.

    ``r2 = SS_between(month of year) / SS_total``. ``leg`` is a series on a monthly
    ``PeriodIndex``; missing months are dropped. ``month_effects`` is each calendar month's
    mean minus the overall mean; ``january`` and ``february`` repeat two of them because
    Chinese New Year moves between them.
    """
    series = leg.dropna().astype(float)
    n = int(len(series))
    out = {"n": n, "r2": None, "month_effects": {}, "january": None, "february": None}
    if n < 2:
        return out
    months = np.array([p.month for p in series.index])
    values = series.to_numpy()
    overall = values.mean()
    total = float(((values - overall) ** 2).sum())
    between, effects, counts = 0.0, {}, {}
    for month in range(1, 13):
        picked = values[months == month]
        if len(picked):
            effects[f"{month:02d}"] = float(picked.mean() - overall)
            counts[f"{month:02d}"] = int(len(picked))
            between += len(picked) * (picked.mean() - overall) ** 2
    out["r2"] = float(between / total) if total > 0 else None
    out["month_effects"] = effects
    out["first"], out["last"] = str(series.index[0]), str(series.index[-1])
    for name, key in (("january", "01"), ("february", "02")):
        if key in effects:
            out[name] = {
                "mean": float(effects[key] + overall),
                "effect": effects[key],
                "n": counts[key],
            }
    return out


# -- (j) growth steps (no adjustment) ---------------------------------------------


def _monthly_index(series) -> bool:
    index = series.index
    return isinstance(index, pd.PeriodIndex) or all(len(str(v)) == 7 for v in index)


def growth_steps(values, months, *, span=2) -> dict:
    """Log changes within ``span`` months either side of each month in ``months``; the step month is marked.

    ``values`` is a monthly series (``PeriodIndex`` or ``YYYY-MM`` text index; changes are
    month to month) or a dated one (``YYYY-MM-DD`` text index, as the weekly assets series;
    changes are between successive observations). Nothing is adjusted and ``values`` is not
    modified. ``scale`` and ``median_change`` describe all changes of the series, and
    ``step_robust_z`` puts the step change on that scale (None when the scale is zero).
    """
    series = values.astype(float)
    entries = []
    if _monthly_index(series):
        index = series.index if isinstance(series.index, pd.PeriodIndex) else pd.PeriodIndex(list(series.index), freq="M")
        monthly = pd.Series(series.to_numpy(), index=index).sort_index()
        monthly = monthly.reindex(pd.period_range(monthly.index[0], monthly.index[-1], freq="M"))
        positive = monthly.where(monthly > 0)
        change = np.log(positive / positive.shift(1))
        all_changes = change.dropna().to_numpy()
    else:
        ordered = series.sort_index()
        dates = [str(v) for v in ordered.index]
        arr = ordered.to_numpy()
        change_values = []
        for i in range(1, len(arr)):
            ok = arr[i] > 0 and arr[i - 1] > 0 and arr[i] == arr[i]
            change_values.append(math.log(arr[i] / arr[i - 1]) if ok and arr[i - 1] == arr[i - 1] else float("nan"))
        change = pd.Series(change_values, index=dates[1:])
        all_changes = change.dropna().to_numpy()
    median = float(np.median(all_changes)) if len(all_changes) else None
    scale = float(1.4826 * np.median(np.abs(all_changes - median))) if len(all_changes) else None
    for month in months:
        target = pd.Period(month, freq="M")
        wanted = {str(target + k) for k in range(-span, span + 1)}
        rows = []
        if isinstance(change.index, pd.PeriodIndex):
            for period, value in change.items():
                if str(period) in wanted:
                    rows.append(
                        {"month": str(period), "log_change": _nan_to_none(float(value)), "is_step": str(period) == month}
                    )
        else:
            for date, value in change.items():
                if date[:7] in wanted:
                    rows.append({"date": date, "log_change": _nan_to_none(float(value)), "is_step": date[:7] == month})
        flagged = [r["log_change"] for r in rows if r["is_step"] and r["log_change"] is not None]
        step_change = max(flagged, key=abs) if flagged else None
        z = None
        if step_change is not None and scale:
            z = (step_change - median) / scale
        entries.append(
            {"month": month, "rows": rows, "step_log_change": step_change, "step_robust_z": z}
        )
    return {
        "span": span,
        "n_changes": int(len(all_changes)),
        "median_change": median,
        "scale": scale,
        "steps": entries,
        "adjustment": "none",
    }


# -- (h) China dominance ----------------------------------------------------------


def _level_terms(monthly, params, aggregate) -> pd.DataFrame:
    """US-dollar level of each term of ``aggregate`` (``sign * scale * value * k``, the order of ``aggregate_levels``)."""
    columns = {}
    for term in params["aggregates"][aggregate]["terms"]:
        spec = params["inputs"][term["input"]]
        k = params["fx"]["k"][term["k"]]["value"] if "k" in term else 1.0
        if term["sign"] != 1.0:
            raise ValueError(f"{aggregate}: a term with sign {term['sign']} has no level share")
        columns[term["input"]] = term["sign"] * spec["scale"] * monthly[term["input"]].to_numpy(dtype=float) * k
    return pd.DataFrame(columns, index=monthly.index)


def _logmean_over(level_t, level_lag) -> np.ndarray:
    """Logarithmic mean ``(a - b) / ln(a / b)`` computed as ``b * expm1(d) / d`` with ``d = ln(a / b)``."""
    d = np.log(level_t / level_lag)
    with np.errstate(invalid="ignore", divide="ignore"):
        factor = np.where(d == 0, 1.0, np.expm1(d) / np.where(d == 0, 1.0, d))
    return level_lag * factor


def _lmdi_contributions(levels, total, legs) -> pd.DataFrame:
    """Exact additive split of ``g(total)`` over the terms (LMDI), one value per term and month.

    For every growth leg ``(weight, annualisation, lag)`` the log change of the total is
    split as ``LM(a_j, b_j) / LM(A, B) * ln(a_j / b_j)`` with ``a`` the level now, ``b`` the
    level ``lag`` months ago and ``LM`` the logarithmic mean; the shares sum to the log
    change of the total exactly, and the legs are combined as ``growth`` combines them.
    """
    out = None
    for leg in legs:
        lag = leg["lag"]
        coefficient = leg["weight"] * leg["annualisation"]
        total_lag = total.shift(lag).to_numpy()
        denominator = _logmean_over(total.to_numpy(), total_lag)
        piece = {}
        for name in levels.columns:
            now, before = levels[name].to_numpy(), levels[name].shift(lag).to_numpy()
            piece[name] = coefficient * _logmean_over(now, before) / denominator * np.log(now / before)
        piece = pd.DataFrame(piece, index=levels.index)
        out = piece if out is None else out + piece
    return out


def china_dominance(obs, params, *, end) -> dict:
    """Level shares at 2025 FX, per-region growth contributions and the headline without China.

    For each of ``M`` and ``R``: ``level_share`` (each term's share of the aggregate),
    ``contribution`` (an exact additive split of ``g`` over the terms, so the columns sum to
    ``g(M)`` or ``g(R)``; see ``_lmdi_contributions``), ``simple_contribution`` (the
    pre-registered wording ``share(t-12) * g_j`` with ``g_j`` the growth of the term's own
    level, which does not sum exactly because the log of a sum is not a sum of logs) and
    ``g``. ``without_china`` is the pipeline rerun on a deep copy of ``params`` with
    ``cn_m2`` removed from ``M`` and ``cn_pboc_assets`` from ``R`` (every stage recomputed);
    the caller's ``params`` is not changed. Nothing here is applied to the index.
    """
    monthly = stages.aggregate_inputs(obs, params, end=end)
    legs = params["growth"]["legs"]
    out = {}
    for name in ("M", "R"):
        levels = _level_terms(monthly, params, name)
        total = levels.sum(axis=1, skipna=False)
        share = levels.div(total, axis=0)
        g_total = stages.growth(pd.DataFrame({name: total}), legs)[f"g.{name}"]
        g_term = stages.growth(levels, legs)
        g_term.columns = [c[2:] for c in g_term.columns]
        out[name] = {
            "regions": list(levels.columns),
            "level": levels,
            "level_share": share,
            "g": g_total,
            "contribution": _lmdi_contributions(levels, total, legs),
            "simple_contribution": share.shift(12) * g_term,
        }
    alt = copy.deepcopy(params)
    for name, drop in (("M", "cn_m2"), ("R", "cn_pboc_assets")):
        alt["aggregates"][name]["terms"] = [t for t in alt["aggregates"][name]["terms"] if t["input"] != drop]
    rerun = pipeline.compute_monthly(obs, alt, end=end, weights_variants=False)
    out["without_china"] = rerun[["M", "R", "x1", "x2", "x3", "score", "band", "display", "official"]]
    return out


# -- five-Wednesday months --------------------------------------------------------


def wednesdays_in_month(period) -> int:
    """Number of Wednesdays in the calendar month of ``period`` (4 or 5)."""
    first = period.start_time.weekday()  # Monday is 0
    return sum(1 for d in range(period.days_in_month) if (first + d) % 7 == 2)


def five_wednesday_effect(levels) -> dict:
    """Standard deviation of month-to-month log changes of ``levels`` in four- and five-Wednesday months.

    ``levels`` is a monthly series of the US net liquidity level F, built from Wednesday
    values; each change is classified by the Wednesday count of the month it ends in. The
    standard deviation uses ddof 1 (None with fewer than two changes).
    """
    series = levels.astype(float)
    series = series.reindex(pd.period_range(series.index[0], series.index[-1], freq="M"))
    positive = series.where(series > 0)
    change = np.log(positive / positive.shift(1)).dropna()
    counts = np.array([wednesdays_in_month(p) for p in change.index])
    out = {"definition": "log(F_t / F_(t-1)) classified by the number of Wednesdays in month t"}
    for label, number in (("four", 4), ("five", 5)):
        picked = change.to_numpy()[counts == number]
        out[label] = {
            "n": int(len(picked)),
            "sd": float(picked.std(ddof=1)) if len(picked) > 1 else None,
            "mean": float(picked.mean()) if len(picked) else None,
        }
    four, five = out["four"]["sd"], out["five"]["sd"]
    out["sd_ratio_five_over_four"] = (five / four) if four and five is not None else None
    return out


# -- Japan M2 definition step -----------------------------------------------------


def read_m2cds_fixture(path) -> dict:
    """``{"YYYY-MM": value}`` of the BOJ M2+CDs series (``MAMS3ANM2C``) in a recorded response."""
    _meta, rows = loaders.parse_boj_csv(Path(path).read_text(encoding="utf-8"))
    return {row["obs_date"]: float(row["value"]) for row in rows if row["value"] is not None}


def _g_of_m(obs, params, end) -> pd.Series:
    monthly = stages.aggregate_inputs(obs, params, end=end)
    no_dollar = pd.Series(np.nan, index=monthly.index)
    levels = stages.aggregate_levels(monthly, no_dollar, params)
    return stages.growth(levels[["M"]], params["growth"]["legs"])["g.M"]


def japan_m2_step(
    obs,
    params,
    frame,
    *,
    end,
    m2cds_2003_04,
    months=("2004-01", "2004-02", "2004-03"),
    scale_months=("2013-12", "2014-01", "2014-02", "2014-03"),
) -> dict:
    """Effect of the 2003-04 BOJ definition change on ``g(M)`` at ``months``, against the pillar-2 scale.

    The frozen series uses the M2+CDs values for 2003-01 to 2003-03 (``definition_step_months``
    of ``inputs.jp_m2``). ``ratio`` is the M2 value of 2003-04 over the M2+CDs value of the
    same month (``m2cds_2003_04``, from the Phase 0 BOJ fixture). The counterfactual
    multiplies the step months by ``ratio``; ``effect_gM`` is ``g(M)`` frozen minus ``g(M)``
    counterfactual, which only the 12-month leg of ``months`` can see. The counterfactual
    is a measurement, never an adjustment. ``effect_over_scale`` divides each effect by
    ``mad_scale * MAD`` of pillar 2 (``x2 = g(M)``) of the windows ending at ``scale_months``
    (``frame``'s ``mad2``); the first window of the warm-up row 2013-12 holds all three
    months, the first print window (2014-01) holds the later two.
    """
    spec = params["inputs"]["jp_m2"]
    step_months = list(spec["definition_step_months"])
    jp = obs[obs["series_id"] == spec["series_id"]]
    m2_value = float(jp.loc[jp["obs_date"] == "2003-04", "value"].iloc[0])
    ratio = m2_value / float(m2cds_2003_04)
    counterfactual = obs.copy()
    mask = (counterfactual["series_id"] == spec["series_id"]) & counterfactual["obs_date"].isin(step_months)
    counterfactual.loc[mask, "value"] = counterfactual.loc[mask, "value"] * ratio
    effect = _g_of_m(obs, params, end) - _g_of_m(counterfactual, params, end)
    wanted = [pd.Period(m, freq="M") for m in months]
    outside = effect[~effect.index.isin(wanted)].dropna()
    mad_scale = params["normalisation"]["mad_scale"]
    scale = {m: float(mad_scale * frame.loc[pd.Period(m, freq="M"), "mad2"]) for m in scale_months}
    effect_gm = {str(p): float(effect.loc[p]) for p in wanted}
    window = params["normalisation"]["window"]
    return {
        "m2_2003_04": m2_value,
        "m2cds_2003_04": float(m2cds_2003_04),
        "ratio": ratio,
        "definition_step_months": step_months,
        "effect_gM": effect_gm,
        "outside_effect_max_abs": float(outside.abs().max()) if len(outside) else 0.0,
        "scale": scale,
        "effect_over_scale": {
            m: {month: value / scale[m] if scale[m] else None for month, value in effect_gm.items()} for m in scale_months
        },
        "month_in_window": {
            m: {month: bool(pd.Period(m, freq="M") - (window - 1) <= pd.Period(month, freq="M")) for month in months}
            for m in scale_months
        },
        "note": "counterfactual measurement only: nothing in the index is adjusted (D-05)",
    }


# -- legacy level check (D-11) ----------------------------------------------------

_FORBIDDEN_NAMES = ("DX" + "Y", "US" + "DX")  # the two names the project never writes (D8)
_MONTHS = {
    name: number
    for number, names in enumerate(
        (
            ("january", "jan"),
            ("february", "feb"),
            ("march", "mar"),
            ("april", "apr"),
            ("may",),
            ("june", "jun"),
            ("july", "jul"),
            ("august", "aug"),
            ("september", "sep", "sept"),
            ("october", "oct"),
            ("november", "nov"),
            ("december", "dec"),
        ),
        start=1,
    )
    for name in names
}
_MONTH_NAMES = "|".join(sorted(_MONTHS, key=len, reverse=True))
_DATE_ISO = re.compile(r"(?<!\d)(\d{4})-(\d{2})-(\d{2})(?!\d)")
_DATE_MDY = re.compile(rf"\b({_MONTH_NAMES})\.? (\d{{1,2}})(?:st|nd|rd|th)?,? (\d{{4}})\b", re.IGNORECASE)
_DATE_DMY = re.compile(rf"\b(\d{{1,2}})(?:st|nd|rd|th)? ({_MONTH_NAMES})\.?,? (\d{{4}})\b", re.IGNORECASE)
_SENTENCE = re.compile(r"(?<=[.!?])\s+(?=[A-Z0-9(\[])|\n+")
_CONSTANT = re.compile(r"(\d+\.\d+)\s*[×x*]\s*EURUSD")
LEGACY_ROOTS = ("docs", "BUILD_BRIEF.md", ".planning/research")


def _dates_in(sentence) -> list[str]:
    found = []
    for match in _DATE_ISO.finditer(sentence):
        found.append((int(match[1]), int(match[2]), int(match[3])))
    for match in _DATE_MDY.finditer(sentence):
        found.append((int(match[3]), _MONTHS[match[1].lower()], int(match[2])))
    for match in _DATE_DMY.finditer(sentence):
        found.append((int(match[3]), _MONTHS[match[2].lower()], int(match[1])))
    out = []
    for year, month, day in found:
        try:
            out.append(dt.date(year, month, day).isoformat())
        except ValueError:
            continue
    return out


def _text_files(repo_root, roots, skip=()):
    skipped = {Path(repo_root) / s for s in skip}
    for root in roots:
        path = Path(repo_root) / root
        if path.is_file():
            candidates = [path]
        elif path.is_dir():
            candidates = [s for s in sorted(path.rglob("*")) if s.is_file() and s.suffix in {".md", ".txt"}]
        else:
            candidates = []
        for candidate in candidates:
            if candidate not in skipped:
                yield candidate


def _clean_sentence(sentence) -> str:
    text = " ".join(sentence.split())
    for word in _FORBIDDEN_NAMES:
        text = re.sub(word, "[name]", text, flags=re.IGNORECASE)
    return text[:300]


def legacy_level_check(
    repo_root, *, obs=None, params=None, levels=(101.88, 103.41), roots=LEGACY_ROOTS, skip=()
) -> dict:
    """D-11: the synthetic dollar index against the legacy transcript's levels, if their dates are in the repository.

    Searches only repository text files under ``roots`` for a sentence that holds one of
    ``levels`` and a calendar date naming a day; it never fetches anything. With no such
    sentence the check is "not run" with the reason. With one, and with ``obs`` and
    ``params`` given, the synthetic dollar index of that day (H.10 rates, the six exponents
    of the methodology file) times the rulebook constant printed in
    ``docs/GLI-design-report.md`` is reported beside the legacy level. The constant was read
    visually from an image (K27) and is not relied on (D-28): the comparison is shown, never
    used. ``skip`` lists repository-relative files left out of the search (a document built
    from this notebook's own results would otherwise feed back into it).
    """
    tokens = {f"{level:.2f}": float(level) for level in levels}
    pattern = re.compile(r"(?<![\d.])(" + "|".join(re.escape(t) for t in tokens) + r")(?!\d)")
    comparisons, undated, searched = [], [], 0
    for path in _text_files(repo_root, roots, skip):
        searched += 1
        rel = path.relative_to(repo_root).as_posix()
        for sentence in _SENTENCE.split(path.read_text(encoding="utf-8", errors="replace")):
            hits = pattern.findall(sentence)
            if not hits:
                continue
            dates = _dates_in(sentence)
            for token in dict.fromkeys(hits):
                if dates:
                    comparisons.append(
                        {
                            "file": rel,
                            "sentence": _clean_sentence(sentence),
                            "legacy_level": tokens[token],
                            "date": dates[0],
                        }
                    )
                else:
                    undated.append({"file": rel, "legacy_level": tokens[token]})
    base = {
        "levels": [float(v) for v in levels],
        "files_searched": searched,
        "mentions_without_a_date": undated,
        "note": "the rulebook constant was read visually from an image (K27) and is not relied on (D-28); shown for comparison only",
    }
    if not comparisons:
        return {
            "status": "not run",
            "reason": "no sentence in the searched files pairs one of the levels with a calendar date that names a day, so the date of the legacy level is not determinable from this repository",
            **base,
        }
    constant = None
    report = Path(repo_root) / "docs" / "GLI-design-report.md"
    if report.is_file():
        match = _CONSTANT.search(report.read_text(encoding="utf-8", errors="replace"))
        constant = float(match[1]) if match else None
    if obs is None or params is None or constant is None:
        return {
            "status": "not run",
            "reason": "a dated level was found but the observations, the parameters or the rulebook constant needed to compute the index were not available",
            "dated_mentions": comparisons,
            **base,
        }
    daily = stages._daily_dollar_index(obs, params, "h10")
    for entry in comparisons:
        value = float(daily.loc[entry["date"]]) if entry["date"] in daily.index else None
        entry["synthetic_level"] = None if value is None else constant * value
        entry["difference"] = None if value is None else constant * value - entry["legacy_level"]
        entry["not_relied_on"] = True
        if value is None:
            entry["reason"] = "no day with all six H.10 rates on that date"
    return {"status": "run", "comparisons": comparisons, "rulebook_constant": constant, **base}
