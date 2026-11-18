"""The pre-registered variant grid of brief phase 1 (D-10), run beside the frozen index.

Research tooling, not the ``gli`` package (K36). Every variant is a *reported* alternative;
none is adopted (D-05). A variant replaces a stage function, edits a deep copy of the
methodology parameters or transforms a copy of the observations, inside this module only
(D-16): ``liqindex``, ``methodology/`` and ``preregistered.toml`` are never written, and
the ``params`` and ``obs`` passed in are never changed.

Public interface:

    VARIANT_IDS                                   the ids of ``[[variants.grid]]``, in file order
    run_variant(variant_id, obs, params, *, end)  the variant's monthly frame (same columns as
                                                  ``compute_monthly``) or a ``NotRun`` marker
    variant_metrics(variant_frame, frozen_frame, prereg)
                                                  the pre-registered comparison metrics

What "print months" means here. A variant's *own span* is every month with a score, except
a month listed in ``calendar.warmup_months`` that is the variant's first scored month (the
frozen run's first window, 2013-12, is a warm-up row and not a print; a variant with a
shorter window has prints before 2014-01). The frozen run's own span is therefore its
official prints. *Common months* are the months that are print months of both. Every
statistic carries its N.

Seams used (``liqindex`` is not edited): ``compute_monthly``'s ``stage_one_fn`` and
``stage_two_fn`` (plain z, percentile), a deep copy of the parameters (windows, growth legs,
weights, pillar-1 split, clip, the dollar construction), a transformed copy of the
observations (Japan M2, China assets, month-end stocks, ON RRP), and, for the expanding
window only, the exported stage kernels called on one window at a time.
"""

from __future__ import annotations

import copy
import json
import tomllib
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

import g2stats
from liqindex import pipeline, stages

REPO_ROOT = Path(__file__).resolve().parents[2]
PREREGISTERED = REPO_ROOT / "research" / "phase1" / "preregistered.toml"
EVIDENCE_FRED = REPO_ROOT / "research" / "phase1" / "evidence" / "fred.jsonl"
FROZEN_ID = "norm_robust_z"


def load_prereg(path=PREREGISTERED) -> dict:
    """The parsed pre-registered rules file (read only)."""
    return tomllib.loads(Path(path).read_text(encoding="utf-8"))


_PREREG = load_prereg()
GRID = tuple(_PREREG["variants"]["grid"])
VARIANT_IDS = tuple(entry["id"] for entry in GRID)
FROZEN_IDS = tuple(entry["id"] for entry in GRID if entry["frozen"])
FAMILIES = tuple(dict.fromkeys(entry["family"] for entry in GRID))


@dataclass(frozen=True)
class NotRun:
    """A variant that could not run, with the reason; reported, never hidden."""

    variant_id: str
    reason: str


# -- numbers taken from the pre-registered definitions (a test compares them with the text) ---

# (weight, annualisation, lag) of each single-leg growth variant.
GROWTH_LEGS = {
    "growth_6m": ((1.0, 2.0, 6),),
    "growth_12m": ((1.0, 1.0, 12),),
    "growth_3m": ((1.0, 4.0, 3),),
}
WINDOWS = {"window_60": 60, "window_180": 180}
# the weight variants are the frozen methodology's own ``weights.variants`` entries
WEIGHT_VARIANT_KEYS = {"weights_45_35_20": "w45_35_20", "weights_equal": "equal"}
TWO_MONTH_MEAN_INPUTS = ("ea_m2", "jp_boj_assets", "cn_pboc_assets", "cn_m2")


# -- stage kernels substituted for the frozen ones --------------------------------------------


def plain_stage_one(windows, *, mad_scale, clip):
    """Stage one with the window mean and population standard deviation (ddof 0), same clip.

    ``mad_scale`` is ignored. The returned ``med`` and ``mad`` hold the mean and the
    standard deviation (the pipeline places them in the ``med<i>`` and ``mad<i>`` columns).
    """
    windows = np.asarray(windows, dtype=float)
    mean = windows.mean(axis=1)
    std = windows.std(axis=1, ddof=0)
    z, zero = stages.apply_yardstick(windows, mean[:, None, :], std[:, None, :], mad_scale=1.0, clip=clip)
    return stages.StageOne(z, mean, std, zero[:, 0, :])


def _composite(z, weights):
    z = np.asarray(z, dtype=float)
    if z.shape[-1] != len(weights):
        raise ValueError("one weight per pillar is required")
    C = weights[0] * z[..., 0]
    for i in range(1, len(weights)):
        C = C + weights[i] * z[..., i]
    return C


def plain_stage_two(z, weights, *, mad_scale, clip):
    """Stage two with the composite's window mean and population standard deviation, same clip."""
    C = _composite(z, weights)
    C_t = C[:, -1]
    mean, std = C.mean(axis=1), C.std(axis=1, ddof=0)
    Z, zero = stages.apply_yardstick(C_t, mean, std, mad_scale=1.0, clip=clip)
    return stages.StageTwo(C, C_t, mean, std, Z, zero)


def _midrank(values):
    """``(count(v < x) + 0.5 count(v == x)) / n`` of every value among its own window.

    ``values`` has shape (n, W, k); the count includes the value itself in the equal count.
    """
    v = np.asarray(values, dtype=float)
    below = (v[:, None, :, :] < v[:, :, None, :]).sum(axis=2)
    equal = (v[:, None, :, :] == v[:, :, None, :]).sum(axis=2)
    return (below + 0.5 * equal) / v.shape[1]


def percentile_stage_one(windows, *, mad_scale, clip):
    """Stage one as the centred mid-rank percentile (mid-rank minus 0.5) of every in-window value.

    No clip applies. There is no median or MAD, so ``med`` and ``mad`` are NaN.
    """
    windows = np.asarray(windows, dtype=float)
    n = windows.shape[0]
    nan = np.full((n, windows.shape[2]), np.nan)
    return stages.StageOne(_midrank(windows) - 0.5, nan, nan.copy(), np.zeros((n, windows.shape[2]), dtype=bool))


def percentile_stage_two(z, weights, *, mad_scale, clip):
    """Stage two: composite of the centred mid-ranks, then the mid-rank of ``C(t)`` among the window's ``C``.

    ``Z`` holds that mid-rank (0 to 1), not a z; the headline is 100 times it (the runner
    rescored the frame accordingly). ``medC`` and ``madC`` are NaN; no clip applies.
    """
    C = _composite(z, weights)
    n = C.shape[0]
    rank = _midrank(C[..., None])[..., 0]
    nan = np.full(n, np.nan)
    return stages.StageTwo(C, C[:, -1], nan, nan.copy(), rank[:, -1], np.zeros(n, dtype=bool))


# -- parameter edits (always on a deep copy) --------------------------------------------------


def _legs(spec):
    return [{"weight": w, "annualisation": a, "lag": lag} for w, a, lag in spec]


def variant_params(variant_id, params):
    """A deep copy of ``params`` with the variant's parameter edit applied (never the original).

    Frozen ids, and variants that change observations or stage functions instead, get an
    unedited copy.
    """
    edited = copy.deepcopy(params)
    if variant_id in GROWTH_LEGS:
        edited["growth"]["legs"] = _legs(GROWTH_LEGS[variant_id])
    elif variant_id in WINDOWS:
        edited["normalisation"]["window"] = WINDOWS[variant_id]
        edited["calendar"]["min_periods"] = WINDOWS[variant_id]
    elif variant_id in WEIGHT_VARIANT_KEYS:
        edited["weights"]["base"] = list(params["weights"]["variants"][WEIGHT_VARIANT_KEYS[variant_id]])
    elif variant_id == "split_us_only":
        edited["pillars"]["x1"]["terms"] = [{"aggregate": "F", "weight": 1.0}]
    elif variant_id == "split_dollar_sum":
        terms = list(params["aggregates"]["F"]["terms"]) + list(params["aggregates"]["R"]["terms"])
        edited["aggregates"]["FR"] = {"terms": copy.deepcopy(terms)}
        edited["pillars"]["x1"]["terms"] = [{"aggregate": "FR", "weight": 1.0}]
    elif variant_id == "clip_none":
        edited["normalisation"]["clip"] = float("inf")
    elif variant_id == "dollar_fed_broad":
        edited["dollar_index"]["members"] = [{"series_id": "DTWEXBGS", "currency": "USD", "exponent": 1.0}]
    elif variant_id == "rrp_opday_average":
        edited["inputs"]["us_on_rrp"]["agg"] = "native"
    return edited


# -- observation transforms (always on a copy) --------------------------------------------------


def _with_series(obs, series_id, rows):
    """A copy of ``obs`` whose ``series_id`` rows are replaced by ``rows`` ``(series_id, obs_date, value)``."""
    new = pd.DataFrame.from_records(rows, columns=["series_id", "obs_date", "value"])
    new["series_id"] = new["series_id"].astype(object)
    new["obs_date"] = new["obs_date"].astype(object)
    new["value"] = new["value"].astype(float)
    return pd.concat([obs[obs["series_id"] != series_id], new], ignore_index=True)


def _has(obs, series_id):
    return bool((obs["series_id"] == series_id).any())


def _fred_evidence(series_id):
    """The recorded fact line about ``series_id`` in the FRED evidence file, if there is one."""
    try:
        lines = EVIDENCE_FRED.read_text(encoding="utf-8").splitlines()
    except OSError:
        return ""
    for line in lines:
        record = json.loads(line)
        if record.get("kind") == "fact" and record.get("name", "").startswith(series_id):
            return f" Evidence: {record.get('statement')} (first {record.get('first_date')}, last {record.get('last_date')})."
    return ""


def _two_month_mean_obs(obs, params):
    """Monthly values of the four month-end stock inputs replaced by the mean of this and the previous month-end.

    A month without a previous month-end value in the inputs file has no value (missing).
    """
    out = obs
    for name in TWO_MONTH_MEAN_INPUTS:
        series_id = params["inputs"][name]["series_id"]
        sub = obs[obs["series_id"] == series_id]
        values = dict(zip(sub["obs_date"], sub["value"].astype(float)))
        rows = []
        for month in sorted(values):
            previous = str(stages.to_period(month) - 1)
            if previous in values:
                rows.append((series_id, month, (values[month] + values[previous]) / 2.0))
        out = _with_series(out, series_id, rows)
    return out


def _opday_monthly_obs(obs, params, end):
    """One ``us_on_rrp`` value per month: mean of the operation-day totals, 0 for a month with no operation."""
    ops = obs[obs["series_id"] == "us_on_rrp_opdays"]
    months = ops["obs_date"].str.slice(0, 7)
    means = ops["value"].astype(float).groupby(months).mean()
    series_id = params["inputs"]["us_on_rrp"]["series_id"]
    rows = [(series_id, str(p), float(means.get(str(p), 0.0))) for p in stages.month_index(params, end)]
    return _with_series(obs, series_id, rows)


# -- standardisation written to a frame ---------------------------------------------------------


def _rescore(frame, params, score_of, sub_of):
    """Recompute score, sub-scores, bands, display, ``official`` and the weight-variant columns of ``frame``.

    Everything is derived from the frame's ``Z``, ``z1`` to ``z3`` and ``Z_<variant>`` columns
    exactly as ``compute_monthly`` derives it (``score_of`` maps Z to the headline, ``sub_of``
    maps a pillar z to its sub-score).
    """
    edges, names = params["bands"]["edges"], params["bands"]["names"]
    score = np.asarray(score_of(frame["Z"].to_numpy(float)), dtype=float)
    frame["score"] = score
    for i in (1, 2, 3):
        frame[f"sub{i}"] = np.asarray(sub_of(frame[f"z{i}"].to_numpy(float)), dtype=float)
    frame["band"] = [stages.band_of(s, edges, names) for s in score]
    frame["display"] = [stages.display_score(s) for s in score]
    first_print = stages.to_period(params["calendar"]["first_print"])
    warmup = {stages.to_period(m) for m in params["calendar"].get("warmup_months", [])}
    frame["official"] = np.array([p >= first_print and p not in warmup for p in frame.index], dtype=bool) & ~np.isnan(score)
    band_idx = {"base": stages.band_index_of(score, edges)}
    for name in [c[2:] for c in frame.columns if c.startswith("Z_")]:
        sv = np.asarray(score_of(frame[f"Z_{name}"].to_numpy(float)), dtype=float)
        frame[f"score_{name}"] = sv
        frame[f"band_{name}"] = [stages.band_of(s, edges, names) for s in sv]
        band_idx[name] = stages.band_index_of(sv, edges)
    if "weight_sensitive" in frame.columns:
        stacked = np.vstack(list(band_idx.values()))
        frame["weight_sensitive"] = (stacked != stacked[0]).any(axis=0) & (stacked >= 0).all(axis=0)
    return frame


# -- runners: one small function per variant id -------------------------------------------------


def _frozen_run(obs, params, end):
    return pipeline.compute_monthly(obs, copy.deepcopy(params), end=end)


def _param_runner(variant_id):
    def run(obs, params, end):
        return pipeline.compute_monthly(obs, variant_params(variant_id, params), end=end)

    return run


def _run_norm_plain_z(obs, params, end):
    return pipeline.compute_monthly(
        obs, variant_params("norm_plain_z", params), end=end, stage_one_fn=plain_stage_one, stage_two_fn=plain_stage_two
    )


def _run_norm_percentile(obs, params, end):
    p = variant_params("norm_percentile", params)
    frame = pipeline.compute_monthly(
        obs, p, end=end, stage_one_fn=percentile_stage_one, stage_two_fn=percentile_stage_two
    )
    return _rescore(frame, p, lambda Z: 100.0 * np.asarray(Z, dtype=float), lambda z: 100.0 * (np.asarray(z, dtype=float) + 0.5))


def _run_window_expanding(obs, params, end):
    """Windows from the first growth month to ``t`` with at least ``calendar.min_periods`` values.

    The pipeline gives levels, growth and pillar signals; the stage kernels are then called
    on one window at a time. A window with a missing value gives no print (never shortened).
    """
    p = variant_params("window_expanding", params)
    frame = pipeline.compute_monthly(obs, p, end=end)
    norm = p["normalisation"]
    mad_scale, clip = norm["mad_scale"], norm["clip"]
    min_periods = p["calendar"]["min_periods"]
    sets = {"base": p["weights"]["base"]}
    sets.update({k: v for k, v in p["weights"].get("variants", {}).items() if isinstance(v, list)})
    x = frame[["x1", "x2", "x3"]].to_numpy(float)
    total = len(frame)
    start = frame.index.get_loc(stages.to_period(p["calendar"]["growth_start"]))
    z_t, med, mad = (np.full((total, 3), np.nan) for _ in range(3))
    mad_zero = np.zeros((total, 3), dtype=bool)
    two = {
        name: {
            "C_t": np.full(total, np.nan), "medC": np.full(total, np.nan), "madC": np.full(total, np.nan),
            "Z": np.full(total, np.nan), "mad_zero": np.zeros(total, dtype=bool),
        }
        for name in sets
    }
    for t in range(start + min_periods - 1, total):
        window = x[start : t + 1]
        if np.isnan(window).any():
            continue
        first = stages.stage_one(window[None], mad_scale=mad_scale, clip=clip)
        z_t[t], med[t], mad[t], mad_zero[t] = first.z[0, -1], first.med[0], first.mad[0], first.mad_zero[0]
        for name, weights in sets.items():
            second = stages.stage_two(first.z, weights, mad_scale=mad_scale, clip=clip)
            target = two[name]
            target["C_t"][t], target["medC"][t], target["madC"][t] = second.C_t[0], second.medC[0], second.madC[0]
            target["Z"][t], target["mad_zero"][t] = second.Z[0], second.mad_zero[0]
    for i in range(3):
        frame[f"z{i + 1}"], frame[f"med{i + 1}"] = z_t[:, i], med[:, i]
        frame[f"mad{i + 1}"], frame[f"mad_zero{i + 1}"] = mad[:, i], mad_zero[:, i]
    base = two["base"]
    frame["C"], frame["medC"], frame["madC"] = base["C_t"], base["medC"], base["madC"]
    frame["Z"], frame["mad_zeroC"] = base["Z"], base["mad_zero"]
    for name in sets:
        if name != "base":
            frame[f"C_{name}"], frame[f"medC_{name}"], frame[f"madC_{name}"] = two[name]["C_t"], two[name]["medC"], two[name]["madC"]
            frame[f"Z_{name}"] = two[name]["Z"]
    return _rescore(frame, p, stages.headline, stages.subscore)


def _run_stocks_two_month_mean(obs, params, end):
    return pipeline.compute_monthly(obs=_two_month_mean_obs(obs, params), params=variant_params("stocks_two_month_mean", params), end=end)


def _run_jp_m2_no_splice(obs, params, end):
    spec = params["inputs"]["jp_m2"]
    dropped = obs["series_id"].eq(spec["series_id"]) & obs["obs_date"].isin(spec["definition_step_months"])
    return pipeline.compute_monthly(obs[~dropped], variant_params("jp_m2_no_splice", params), end=end)


def _run_cn_assets_bis_spliced(obs, params, end):
    if not _has(obs, "cn_pboc_assets_bis"):
        return NotRun("cn_assets_bis_spliced", "not run: cn_pboc_assets_bis is not among the observations")
    bis = obs[obs["series_id"] == "cn_pboc_assets_bis"]
    series_id = params["inputs"]["cn_pboc_assets"]["series_id"]
    rows = [(series_id, d, v) for d, v in zip(bis["obs_date"], bis["value"].astype(float))]
    return pipeline.compute_monthly(_with_series(obs, series_id, rows), variant_params("cn_assets_bis_spliced", params), end=end)


def _run_dollar_fed_broad(obs, params, end):
    if not _has(obs, "DTWEXBGS"):
        return NotRun(
            "dollar_fed_broad",
            "not run: research/phase1/inputs/DTWEXBGS.csv is absent, and the variant runs only if it exists." + _fred_evidence("DTWEXBGS"),
        )
    return pipeline.compute_monthly(obs, variant_params("dollar_fed_broad", params), end=end)


def _run_rrp_opday_average(obs, params, end):
    if not _has(obs, "us_on_rrp_opdays"):
        return NotRun("rrp_opday_average", "not run: us_on_rrp_opdays is not among the observations")
    return pipeline.compute_monthly(
        _opday_monthly_obs(obs, params, end), variant_params("rrp_opday_average", params), end=end
    )


_RUNNERS = {variant_id: _frozen_run for variant_id in FROZEN_IDS}
_RUNNERS.update(
    {
        "norm_plain_z": _run_norm_plain_z,
        "norm_percentile": _run_norm_percentile,
        "window_60": _param_runner("window_60"),
        "window_180": _param_runner("window_180"),
        "window_expanding": _run_window_expanding,
        "growth_6m": _param_runner("growth_6m"),
        "growth_12m": _param_runner("growth_12m"),
        "growth_3m": _param_runner("growth_3m"),
        "weights_45_35_20": _param_runner("weights_45_35_20"),
        "weights_equal": _param_runner("weights_equal"),
        "split_dollar_sum": _param_runner("split_dollar_sum"),
        "split_us_only": _param_runner("split_us_only"),
        "clip_none": _param_runner("clip_none"),
        "stocks_two_month_mean": _run_stocks_two_month_mean,
        "jp_m2_no_splice": _run_jp_m2_no_splice,
        "cn_assets_bis_spliced": _run_cn_assets_bis_spliced,
        "dollar_fed_broad": _run_dollar_fed_broad,
        "rrp_opday_average": _run_rrp_opday_average,
    }
)
if set(_RUNNERS) != set(VARIANT_IDS):  # the registry and the pre-registered grid must be the same set
    raise RuntimeError(f"runner registry differs from the grid: {sorted(set(_RUNNERS) ^ set(VARIANT_IDS))}")


def _finish(frame, variant_id, params):
    frame.attrs["variant_id"] = variant_id
    frame.attrs["warmup_months"] = list(params["calendar"].get("warmup_months", []))
    return frame


def run_variant(variant_id, obs, params, *, end):
    """The monthly frame of ``variant_id`` (columns of ``compute_monthly``), or a ``NotRun``.

    ``params`` and ``obs`` are not changed. Frozen ids return the frozen run.
    """
    if variant_id not in VARIANT_IDS:
        raise KeyError(f"{variant_id!r} is not a pre-registered variant id")
    result = _RUNNERS[variant_id](obs, params, end)
    if isinstance(result, NotRun):
        return result
    return _finish(result, variant_id, params)


# -- metrics ------------------------------------------------------------------------------


def print_mask(frame, warmup=None):
    """Boolean array over ``frame.index``: the print months of the frame (see the module docstring)."""
    scored = frame["score"].notna().to_numpy()
    mask = scored.copy()
    if scored.any():
        first = int(np.flatnonzero(scored)[0])
        warm = frame.attrs.get("warmup_months", ()) if warmup is None else warmup
        if str(frame.index[first]) in set(warm):
            mask[first] = False
    return mask


def _r(a, b):
    if len(a) < 2:
        return None
    try:
        return g2stats.pearson(a, b)
    except ValueError:
        return None


def _stats(frame, prereg):
    """N, first and last month, band shares, tv_distance and r(z1, z2) of the rows of ``frame``."""
    n = len(frame)
    if n == 0:
        return {"n": 0, "first": None, "last": None, "band_shares": None, "tv_distance": None, "r_z1_z2": None}
    expected = prereg["expected_band_shares"]
    shares = g2stats.band_shares(frame["score"].to_numpy(float), expected["edges"])
    return {
        "n": int(n),
        "first": str(frame.index[0]),
        "last": str(frame.index[-1]),
        "band_shares": [float(v) for v in shares],
        "tv_distance": g2stats.tv_distance(shares, expected["shares"]),
        "r_z1_z2": _r(frame["z1"].to_numpy(float), frame["z2"].to_numpy(float)),
    }


def frozen_metrics(frozen_frame, prereg):
    """The frozen run on its own span (its official prints)."""
    return _stats(frozen_frame.loc[print_mask(frozen_frame)], prereg)


def variant_metrics(variant_frame, frozen_frame, prereg):
    """The pre-registered comparison of a variant with the frozen run.

    ``own_span``: the variant's statistics on its own print months. ``common_months``: the
    variant's and the frozen run's statistics on the months that are print months of both,
    the mean and maximum absolute headline difference (score points) and the share of
    those months in a different band (edges from ``[expected_band_shares]``, lower-inclusive).
    """
    own = variant_frame.loc[print_mask(variant_frame)]
    ref = frozen_frame.loc[print_mask(frozen_frame)]
    common = own.index.intersection(ref.index)
    v, f = own.loc[common], ref.loc[common]
    block = {"n": int(len(common)), "variant": _stats(v, prereg), "frozen": _stats(f, prereg)}
    if len(common):
        diff = np.abs(v["score"].to_numpy(float) - f["score"].to_numpy(float))
        edges = prereg["expected_band_shares"]["edges"]
        differs = g2stats.band_index(v["score"].to_numpy(float), edges) != g2stats.band_index(
            f["score"].to_numpy(float), edges
        )
        block.update(
            mean_abs_headline_diff=float(diff.mean()),
            max_abs_headline_diff=float(diff.max()),
            share_band_differs=float(differs.mean()),
        )
    else:
        block.update(mean_abs_headline_diff=None, max_abs_headline_diff=None, share_band_differs=None)
    return {"own_span": _stats(own, prereg), "common_months": block}


# -- the table the notebook records -------------------------------------------------------

# Where the pre-registered definition leaves a detail open, the reading used here (reported
# with the variant, never adopted).
VARIANT_NOTES = {
    "norm_plain_z": "window mean and population standard deviation (ddof 0) replace median and 1.4826 MAD in both stages; same clip; the med and mad columns of the variant hold the mean and the standard deviation",
    "norm_percentile": "pillar z is the centred mid-rank p - 0.5 of each pillar value in its window; the composite is built from those; the headline is 100 times the mid-rank percentile of C(t) among the window's C; no clip at either stage; sub-scores are 100 p",
    "window_60": "normalisation.window 60 on a deep copy of the parameters; prints from 2008-12; own span includes months before the frozen first print",
    "window_180": "normalisation.window 180; prints from 2018-12 at the earliest, so 2014 to 2018 cannot be covered; common months are 2018-12 on",
    "window_expanding": "windows from 2004-01 (calendar.growth_start) to t with at least 120 values (calendar.min_periods), the stage kernels called on one window at a time; a window with a missing value gives no print",
    "growth_6m": "single leg (1.0, 2, 6) on a deep copy of the growth parameters; a shorter lag needs less history, so the first print is earlier than the frozen one",
    "growth_12m": "single leg (1.0, 1, 12) on a deep copy of the growth parameters",
    "growth_3m": "single leg (1.0, 4, 3) on a deep copy of the growth parameters; a shorter lag needs less history, so the first print is earlier than the frozen one",
    "weights_45_35_20": "weights.base replaced by the methodology file's own weights.variants entry w45_35_20 on a deep copy; same clipped z, separate second stage; identical to the frozen run's score_w45_35_20 column",
    "weights_equal": "weights.base replaced by the methodology file's own weights.variants entry equal on a deep copy; separate second stage; identical to the frozen run's score_equal column",
    "split_dollar_sum": "an aggregate FR with the terms of F then the terms of R is added to a deep copy of the parameters and x1 = g(FR), the growth of the plain dollar sum",
    "split_us_only": "x1 = g(F) on a deep copy of the parameters (the one pillar-1 term is F with weight 1)",
    "clip_none": "normalisation.clip set to infinity on a deep copy, so neither stage clips",
    "stocks_two_month_mean": "ea_m2, jp_boj_assets, cn_pboc_assets and cn_m2 each replaced by the mean of the current and the previous month-end value of its inputs file; a month with no previous month-end value (cn_m2 2003-01) is missing; the other six inputs are unchanged",
    "jp_m2_no_splice": "the three definition_step months (2003-01 to 2003-03) of jp_m2 are dropped from a copy of the observations, so Japan M2 growth is missing for 2004-01 to 2004-03",
    "cn_assets_bis_spliced": "cn_pboc_assets replaced by the cn_pboc_assets_bis file (BIS for every month it covers, in the PBOC unit) in a copy of the observations",
    "dollar_fed_broad": "x3 = -g of the monthly mean of DTWEXBGS: the dollar construction of a deep copy uses the one member DTWEXBGS with exponent 1 and the same 15-day month rule; runs only if DTWEXBGS is in the observations",
    "rrp_opday_average": "us_on_rrp becomes one value per month, the mean of the operation-day totals of us_on_rrp_opdays, and 0 for a month with no overnight operation (the facility had no balance); the input is read as a native monthly value",
}


def grid_spec(variant_id):
    return next(entry for entry in GRID if entry["id"] == variant_id)


def grid_entry(variant_id, obs, params, prereg, *, end, frozen_frame, cell):
    """One row of the variant table: definition, reading, status and metrics (never adopted)."""
    spec = grid_spec(variant_id)
    entry = {
        "id": variant_id,
        "family": spec["family"],
        "frozen": bool(spec["frozen"]),
        "adopted": False,
        "definition": spec["definition"],
        "note": VARIANT_NOTES.get(variant_id, "the frozen run"),
        "cell": cell,
    }
    if spec["frozen"]:
        entry.update(status="frozen_run", points_to="frozen", metrics=None, reason=None)
        return entry
    result = run_variant(variant_id, obs, params, end=end)
    if isinstance(result, NotRun):
        entry.update(status="not_run", points_to=None, metrics=None, reason=result.reason)
        return entry
    entry.update(status="run", points_to=None, metrics=variant_metrics(result, frozen_frame, prereg), reason=None)
    return entry


def run_family(family, obs, params, prereg, *, end, frozen_frame, cell, only=None):
    """``{variant id: entry}`` for every grid id of ``family`` (or just ``only``), in grid order."""
    return {
        spec["id"]: grid_entry(spec["id"], obs, params, prereg, end=end, frozen_frame=frozen_frame, cell=cell)
        for spec in GRID
        if spec["family"] == family and (only is None or spec["id"] in only)
    }


def _fmt(value, spec):
    return "-" if value is None else format(value, spec)


def _shares(stats):
    return "/".join(f"{100 * s:.0f}" for s in stats["band_shares"]) if stats["band_shares"] else "-"


def format_family(entries, frozen_stats):
    """A fixed-width text table of the entries (deterministic; no timings)."""
    lines = [
        f"{'id':<26}{'own N':>6} {'first':<8}{'last':<8}{'tv':>7}{'r12':>7}"
        f"{'common N':>9}{'mean|d|':>10}{'max|d|':>10}{'band chg':>10}   band shares (Cr/Ti/Ne/Ex/Ab, %)",
        f"{'frozen (reference)':<26}{frozen_stats['n']:>6} {frozen_stats['first']:<8}{frozen_stats['last']:<8}"
        f"{_fmt(frozen_stats['tv_distance'], '.3f'):>7}{_fmt(frozen_stats['r_z1_z2'], '.3f'):>7}"
        f"{'':>9}{'':>10}{'':>10}{'':>10}   {_shares(frozen_stats)}",
    ]
    for variant_id, entry in entries.items():
        if entry["status"] == "frozen_run":
            lines.append(f"{variant_id:<26}  is the frozen run")
        elif entry["status"] == "not_run":
            lines.append(f"{variant_id:<26}  NOT RUN: {entry['reason']}")
        else:
            own, com = entry["metrics"]["own_span"], entry["metrics"]["common_months"]
            chg = None if com["share_band_differs"] is None else 100 * com["share_band_differs"]
            lines.append(
                f"{variant_id:<26}{own['n']:>6} {_fmt(own['first'], ''):<8}{_fmt(own['last'], ''):<8}"
                f"{_fmt(own['tv_distance'], '.3f'):>7}{_fmt(own['r_z1_z2'], '.3f'):>7}"
                f"{com['n']:>9}{_fmt(com['mean_abs_headline_diff'], '.3g'):>10}"
                f"{_fmt(com['max_abs_headline_diff'], '.3g'):>10}{_fmt(chg, '.1f'):>9}%"
                f"   {_shares(own)}"
            )
    return "\n".join(lines)
