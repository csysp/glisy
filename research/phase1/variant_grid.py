"""The pre-registered variant grid of brief phase 1 (plan 02-11; D-05, D-10, D-16).

Research tooling, not the ``gli`` package (K36). Every variant is a REPORTED alternative
to the frozen run: nothing here is adopted, recommended or written back to the methodology
file (D-05). A variant is built only from

* a deep copy of the methodology parameters (the loaded dict is never edited),
* a transformed copy of the observation frame, or
* substitute stage functions handed to ``liqindex.pipeline.compute_monthly`` through its
  ``stage_one_fn`` / ``stage_two_fn`` seams,

so ``liqindex`` and ``methodology/gli-v1.0.toml`` stay as they are (T-2-27). The grid, its
ids and the comparison metrics are read from ``research/phase1/preregistered.toml``; this
module holds no grid constant of its own (a rule edited here could not change what the
pre-registration says). Variants with their own second stage use their own composite,
median and MAD, never the frozen run's yardstick (pre-registered note, RESEARCH 4.2).

Readings where the pre-registered definition leaves a detail open are in ``VARIANT_NOTES``
and are recorded next to each variant's metrics; they are readings, not decisions.

Every number is current vintage (D-13). The dollar pillar is the "synthetic dollar index" (D8).
"""

from __future__ import annotations

import copy
import json
import math
import statistics
import tomllib
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
from g2stats import band_index, band_shares, pearson, tv_distance
from liqindex import pipeline, stages

REPO = Path(__file__).resolve().parents[2]
PREREGISTERED = REPO / "research" / "phase1" / "preregistered.toml"
EVIDENCE_FRED = REPO / "research" / "phase1" / "evidence" / "fred.jsonl"

# The four inputs of the month-end-stocks variant (pre-registered definition).
STOCK_INPUTS = ("ea_m2", "jp_boj_assets", "cn_pboc_assets", "cn_m2")
DEFAULT_OWN_FROM = "print_span"  # sentinel: the first month of the pre-registered print span


def load_prereg(path=PREREGISTERED) -> dict:
    """The parsed pre-registered file (read only)."""
    return tomllib.loads(Path(path).read_text(encoding="utf-8"))


_PREREG = load_prereg()
_GRID = _PREREG["variants"]["grid"]
VARIANT_IDS: tuple[str, ...] = tuple(entry["id"] for entry in _GRID)
FROZEN_IDS: tuple[str, ...] = tuple(entry["id"] for entry in _GRID if entry["frozen"])
FAMILIES: dict[str, tuple[str, ...]] = {}
for _entry in _GRID:
    FAMILIES[_entry["family"]] = FAMILIES.get(_entry["family"], ()) + (_entry["id"],)

# A variant's own span starts at the first month it has a score on or after the first
# official print (2014-01), except where the pre-registered definition names another start.
# ``None`` means: from the variant's first scored month (window_60 has prints from 2008-12).
OWN_FROM_OVERRIDES: dict[str, str | None] = {
    "window_60": None,
    "dollar_fed_broad": "2017-01",
}

VARIANT_NOTES: dict[str, str] = {
    "norm_plain_z": "window mean and population standard deviation (ddof 0) replace median and 1.4826 MAD in both stages; same clip",
    "norm_percentile": (
        "reading: each pillar enters the composite as its centred mid-rank p - 0.5 in the window (no clip); the headline is "
        "100 times the mid-rank percentile of C(t) among the window's C; the stage-two Z handed on is the normal quantile of that "
        "percentile so the shared headline function returns it; pillar z columns hold p - 0.5; sub-scores are not meaningful"
    ),
    "window_60": "60 months ending at t; own span starts at the first scored month",
    "window_180": "180 months ending at t",
    "window_expanding": (
        "reading: windows from 2004-01 (the first growth month) to t with at least 120 values, through the same stage kernels "
        "called on one window at a time"
    ),
    "growth_6m": "single leg (1.0, 2, 6); growth starts 2003-07 so windows start earlier, own span starts 2014-01",
    "growth_12m": "single leg (1.0, 1, 12)",
    "growth_3m": "single leg (1.0, 4, 3); growth starts 2003-04 so windows start earlier, own span starts 2014-01",
    "weights_45_35_20": "pillar weights 0.45, 0.35, 0.20 as the base weights; own second stage",
    "weights_equal": "equal pillar weights as the base weights; own second stage",
    "split_dollar_sum": "x1 = g(F + R): growth of the plain dollar sum of the US and foreign balance sheets",
    "split_us_only": "x1 = g(F)",
    "clip_none": "no clipping at either stage (clip set to infinity in a parameter copy)",
    "stocks_two_month_mean": (
        "reading: mean of the current and the previous month-end value of ea_m2, jp_boj_assets, cn_pboc_assets and cn_m2; a month "
        "whose previous month-end is not in the inputs file is missing (cn_m2 starts 2003-01, so 2003-01 is missing)"
    ),
    "jp_m2_no_splice": "the three definition_step months (2003-01 to 2003-03) are dropped; Japan growth is missing for 2004-01 to 2004-03",
    "cn_assets_bis_spliced": "BIS value (converted to the PBOC unit) for every month the BIS file covers, the PBOC table value otherwise",
    "dollar_fed_broad": (
        "reading: g(D) is the growth of the monthly mean of DTWEXBGS (same minimum days per month as the synthetic dollar index); "
        "runs only if the inputs file exists; own span starts 2017-01 as pre-registered"
    ),
    "rrp_opday_average": (
        "reading: monthly mean of the operation-day totals; a month with no overnight operation counts as zero take-up "
        "(the facility had no balance); a month needs one value instead of four"
    ),
}


@dataclass(frozen=True)
class NotRun:
    """A variant that was not run, with the reason (reported, never silently dropped)."""

    reason: str


# -- parameter and observation transforms ------------------------------------------------


def _edited(params, edit):
    """A deep copy of ``params`` after ``edit(copy)``; the original is never touched."""
    clone = copy.deepcopy(params)
    edit(clone)
    return clone


def _with_legs(params, legs):
    def edit(p):
        p["growth"]["legs"] = [dict(leg) for leg in legs]

    return _edited(params, edit)


def _with_window(params, window):
    def edit(p):
        p["normalisation"]["window"] = int(window)

    return _edited(params, edit)


def _with_base_weights(params, weights):
    def edit(p):
        p["weights"]["base"] = list(weights)

    return _edited(params, edit)


def _with_x1_terms(params, terms, aggregates=None):
    def edit(p):
        p["pillars"]["x1"]["terms"] = [dict(t) for t in terms]
        for name, table in (aggregates or {}).items():
            p["aggregates"][name] = copy.deepcopy(table)

    return _edited(params, edit)


def _replace_series(obs, series_id, rows):
    """``obs`` without ``series_id`` plus ``rows`` (a frame with ``obs_date`` and ``value``) under that id."""
    keep = obs.loc[obs["series_id"] != series_id]
    add = rows.loc[:, ["obs_date", "value"]].copy()
    add.insert(0, "series_id", series_id)
    return pd.concat([keep, add], ignore_index=True)


# -- substitute stage kernels --------------------------------------------------------------


def _composite(z, weights):
    """``C(s) = w1 z1(s) + w2 z2(s) + w3 z3(s)`` summed left to right (as the frozen stage two)."""
    z = np.asarray(z, dtype=float)
    if z.shape[-1] != len(weights):
        raise ValueError("one weight per pillar is required")
    C = weights[0] * z[..., 0]
    for i in range(1, len(weights)):
        C = C + weights[i] * z[..., i]
    return C


def plain_stage_one(windows, *, mad_scale, clip):
    """Stage one with the window mean and the population standard deviation (ddof 0).

    ``mad_scale`` is accepted for the seam and not used: the scale is the standard deviation
    itself. ``med`` of the result holds the mean and ``mad`` the standard deviation.
    """
    w = np.asarray(windows, dtype=float)
    mean = w.mean(axis=1)
    sd = w.std(axis=1, ddof=0)
    z, zero = stages.apply_yardstick(w, mean[:, None, :], sd[:, None, :], mad_scale=1.0, clip=clip)
    return stages.StageOne(z, mean, sd, zero[:, 0, :])


def plain_stage_two(z, weights, *, mad_scale, clip):
    """Stage two with the composite's own mean and population standard deviation."""
    C = _composite(z, weights)
    C_t = C[:, -1]
    mean = C.mean(axis=1)
    sd = C.std(axis=1, ddof=0)
    Z, zero = stages.apply_yardstick(C_t, mean, sd, mad_scale=1.0, clip=clip)
    return stages.StageTwo(C, C_t, mean, sd, Z, zero)


def midrank(values):
    """Mid-rank percentile along the last axis: ``(count(v < x) + 0.5 count(v == x)) / n``.

    The count of equal values includes the value itself, so ties count half and the largest
    of ``n`` distinct values has ``(n - 0.5) / n``.
    """
    v = np.asarray(values, dtype=float)
    less = (v[..., None, :] < v[..., :, None]).sum(axis=-1)
    equal = (v[..., None, :] == v[..., :, None]).sum(axis=-1)
    return (less + 0.5 * equal) / v.shape[-1]


def percentile_stage_one(windows, *, mad_scale, clip):
    """Stage one with the centred mid-rank ``p - 0.5`` of every in-window value, no clip."""
    w = np.asarray(windows, dtype=float)
    p = np.swapaxes(midrank(np.swapaxes(w, 1, 2)), 1, 2)  # (n, W, 3)
    med = np.median(w, axis=1)
    mad = np.median(np.abs(w - med[:, None, :]), axis=1)
    return stages.StageOne(p - 0.5, med, mad, np.zeros(med.shape, dtype=bool))


def percentile_stage_two(z, weights, *, mad_scale, clip):
    """Stage two: the headline is the mid-rank percentile of ``C(t)`` among the window's ``C``.

    The ``Z`` returned is the normal quantile of that percentile, so that the shared headline
    function ``100 * Phi(Z)`` gives ``100 * percentile`` (to rounding at 1e-14).
    """
    C = _composite(z, weights)
    C_t = C[:, -1]
    p = midrank(C)[:, -1]
    quantile = statistics.NormalDist().inv_cdf
    Z = np.array([quantile(float(v)) for v in p], dtype=float)
    medC = np.median(C, axis=1)
    madC = np.median(np.abs(C - medC[:, None]), axis=1)
    return stages.StageTwo(C, C_t, medC, madC, Z, np.zeros(C_t.shape, dtype=bool))


# -- the expanding window ------------------------------------------------------------------


def _variant_weight_sets(params):
    sets = {"base": list(params["weights"]["base"])}
    for name, weights in params["weights"].get("variants", {}).items():
        if isinstance(weights, list):
            sets[name] = list(weights)
    return sets


def _expanding_frame(obs, params, *, end):
    """Windows from the first growth month to t (at least ``min_periods`` values), one window at a time.

    Aggregation, levels, growth and the pillar signals come from the frozen pipeline; stage
    one and stage two are the frozen kernels called on each expanding window.
    """
    base = pipeline.compute_monthly(obs, params, end=end)
    norm = params["normalisation"]
    mad_scale, clip = norm["mad_scale"], norm["clip"]
    edges, names = params["bands"]["edges"], params["bands"]["names"]
    x = base[["x1", "x2", "x3"]].to_numpy(dtype=float)
    total = len(base)
    start = base.index.get_loc(stages.to_period(params["calendar"]["growth_start"]))
    minimum = params["calendar"]["min_periods"]
    sets = _variant_weight_sets(params)

    z_t = np.full((total, 3), np.nan)
    med = np.full((total, 3), np.nan)
    mad = np.full((total, 3), np.nan)
    mad_zero = np.zeros((total, 3), dtype=bool)
    two = {name: {k: np.full(total, np.nan) for k in ("C_t", "medC", "madC", "Z")} for name in sets}
    two_zero = {name: np.zeros(total, dtype=bool) for name in sets}
    for t in range(start + minimum - 1, total):
        window = x[start : t + 1]
        if np.isnan(window).any():
            continue
        first = stages.stage_one(window[None], mad_scale=mad_scale, clip=clip)
        z_t[t] = first.z[0, -1]
        med[t] = first.med[0]
        mad[t] = first.mad[0]
        mad_zero[t] = first.mad_zero[0]
        for name, weights in sets.items():
            second = stages.stage_two(first.z, weights, mad_scale=mad_scale, clip=clip)
            two[name]["C_t"][t] = second.C_t[0]
            two[name]["medC"][t] = second.medC[0]
            two[name]["madC"][t] = second.madC[0]
            two[name]["Z"][t] = second.Z[0]
            two_zero[name][t] = second.mad_zero[0]

    cols = {name: base[name] for name in ("D", "F", "R", "M", "g.F", "g.R", "g.M", "g.D", "x1", "x2", "x3")}
    cols.update({c: base[c] for c in base.columns if c.startswith("agg.")})
    for i in range(3):
        cols[f"z{i + 1}"] = z_t[:, i]
        cols[f"med{i + 1}"] = med[:, i]
        cols[f"mad{i + 1}"] = mad[:, i]
        cols[f"mad_zero{i + 1}"] = mad_zero[:, i]
    main = two["base"]
    score = stages.headline(main["Z"])
    cols.update(C=main["C_t"], medC=main["medC"], madC=main["madC"], Z=main["Z"], mad_zeroC=two_zero["base"], score=score)
    for i in range(3):
        cols[f"sub{i + 1}"] = stages.subscore(z_t[:, i])
    cols["band"] = [stages.band_of(s, edges, names) for s in score]
    cols["display"] = [stages.display_score(s) for s in score]
    first_print = stages.to_period(params["calendar"]["first_print"])
    warmup = {stages.to_period(m) for m in params["calendar"].get("warmup_months", [])}
    cols["official"] = np.array([p >= first_print and p not in warmup for p in base.index], dtype=bool) & ~np.isnan(score)
    band_idx = {"base": stages.band_index_of(score, edges)}
    for name in sets:
        if name == "base":
            continue
        sv = stages.headline(two[name]["Z"])
        cols[f"C_{name}"] = two[name]["C_t"]
        cols[f"medC_{name}"] = two[name]["medC"]
        cols[f"madC_{name}"] = two[name]["madC"]
        cols[f"Z_{name}"] = two[name]["Z"]
        cols[f"score_{name}"] = sv
        cols[f"band_{name}"] = [stages.band_of(s, edges, names) for s in sv]
        band_idx[name] = stages.band_index_of(sv, edges)
    stacked = np.vstack(list(band_idx.values()))
    cols["weight_sensitive"] = (stacked != stacked[0]).any(axis=0) & (stacked >= 0).all(axis=0)
    frame = pd.DataFrame({k: (v.to_numpy() if hasattr(v, "to_numpy") else v) for k, v in cols.items()}, index=base.index)
    return frame[pipeline.stage_columns(params)]


# -- observation-level variants -------------------------------------------------------------


def _two_month_mean_obs(obs, params):
    """``obs`` with the four month-end stock inputs replaced by the mean of this and the previous month-end."""
    out = obs
    for name in STOCK_INPUTS:
        sid = params["inputs"][name]["series_id"]
        sub = obs.loc[obs["series_id"] == sid, ["obs_date", "value"]]
        values = dict(zip(sub["obs_date"], sub["value"]))
        rows = []
        for month, value in values.items():
            previous = str(pd.Period(month, freq="M") - 1)
            if previous in values:
                rows.append((month, (float(value) + float(values[previous])) / 2.0))
        out = _replace_series(out, sid, pd.DataFrame(rows, columns=["obs_date", "value"]))
    return out


def _bis_spliced_obs(obs, params):
    """China total assets: the BIS value for every month the BIS file covers, the PBOC value otherwise."""
    sid = params["inputs"]["cn_pboc_assets"]["series_id"]
    bis = obs.loc[obs["series_id"] == "cn_pboc_assets_bis", ["obs_date", "value"]]
    own = obs.loc[obs["series_id"] == sid, ["obs_date", "value"]]
    merged = pd.concat([bis, own[~own["obs_date"].isin(bis["obs_date"])]], ignore_index=True)
    return _replace_series(obs, sid, merged.sort_values("obs_date", kind="stable"))


def _opday_obs(obs, params, end):
    """ON RRP as operation-day totals; a month without an overnight operation gets one zero value."""
    sid = params["inputs"]["us_on_rrp"]["series_id"]
    days = obs.loc[obs["series_id"] == "us_on_rrp_opdays", ["obs_date", "value"]]
    have = set(days["obs_date"].str.slice(0, 7))
    zeros = [(f"{m}-01", 0.0) for m in (str(p) for p in stages.month_index(params, end)) if m not in have]
    rows = pd.concat([days, pd.DataFrame(zeros, columns=["obs_date", "value"])], ignore_index=True)
    return _replace_series(obs, sid, rows.sort_values("obs_date", kind="stable"))


def _fed_broad_reason():
    """The recorded reason, from the FRED evidence file, why DTWEXBGS would be absent."""
    text = "research/phase1/inputs/DTWEXBGS.csv does not exist; the pull record is research/phase1/evidence/fred.jsonl"
    if EVIDENCE_FRED.is_file():
        for line in EVIDENCE_FRED.read_text(encoding="utf-8").splitlines():
            if "DTWEXBGS" in line:
                record = json.loads(line)
                detail = record.get("statement") or record.get("error") or record.get("name")
                return f"{text}: {detail}"
    return text


# -- the runners ---------------------------------------------------------------------------


def _frozen(obs, params, end):
    return pipeline.compute_monthly(obs, params, end=end)


def _run_plain(obs, params, end):
    return pipeline.compute_monthly(obs, params, end=end, stage_one_fn=plain_stage_one, stage_two_fn=plain_stage_two)


def _run_percentile(obs, params, end):
    return pipeline.compute_monthly(
        obs, params, end=end, stage_one_fn=percentile_stage_one, stage_two_fn=percentile_stage_two
    )


def _leg(weight, annualisation, lag):
    return lambda params: _with_legs(params, [{"weight": weight, "annualisation": annualisation, "lag": lag}])


def _dollar_sum(params):
    table = {"terms": list(params["aggregates"]["F"]["terms"]) + list(params["aggregates"]["R"]["terms"])}
    return _with_x1_terms(params, [{"aggregate": "FR", "weight": 1.0}], {"FR": table})


def _clip_none(params):
    def edit(p):
        p["normalisation"]["clip"] = math.inf

    return _edited(params, edit)


# The variants that are a deep copy of the parameters and nothing else; the frozen pipeline runs on the copy.
_PARAM_VARIANTS = {
    "window_60": lambda p: _with_window(p, 60),
    "window_180": lambda p: _with_window(p, 180),
    "growth_6m": _leg(1.0, 2.0, 6),
    "growth_12m": _leg(1.0, 1.0, 12),
    "growth_3m": _leg(1.0, 4.0, 3),
    "weights_45_35_20": lambda p: _with_base_weights(p, [0.45, 0.35, 0.20]),
    "weights_equal": lambda p: _with_base_weights(p, [1.0 / 3.0, 1.0 / 3.0, 1.0 / 3.0]),
    "split_dollar_sum": _dollar_sum,
    "split_us_only": lambda p: _with_x1_terms(p, [{"aggregate": "F", "weight": 1.0}]),
    "clip_none": _clip_none,
}


def params_for(variant_id, params):
    """A deep copy of ``params`` for a parameter-only variant, else ``None``; ``params`` is never edited."""
    edit = _PARAM_VARIANTS.get(variant_id)
    return None if edit is None else edit(params)


def _param_runner(variant_id):
    def run(obs, params, end):
        return pipeline.compute_monthly(obs, params_for(variant_id, params), end=end)

    return run


def _run_stocks(obs, params, end):
    return pipeline.compute_monthly(_two_month_mean_obs(obs, params), params, end=end)


def _run_jp_no_splice(obs, params, end):
    sid = params["inputs"]["jp_m2"]["series_id"]
    dropped = set(params["inputs"]["jp_m2"]["definition_step_months"])
    keep = ~((obs["series_id"] == sid) & obs["obs_date"].isin(dropped))
    return pipeline.compute_monthly(obs.loc[keep], params, end=end)


def _run_bis_spliced(obs, params, end):
    if not (obs["series_id"] == "cn_pboc_assets_bis").any():
        return NotRun("research/phase1/inputs/cn_pboc_assets_bis.csv is absent")
    return pipeline.compute_monthly(_bis_spliced_obs(obs, params), params, end=end)


def _run_fed_broad(obs, params, end):
    if not (obs["series_id"] == "DTWEXBGS").any():
        return NotRun(_fed_broad_reason())

    def edit(p):
        p["dollar_index"]["members"] = [{"series_id": "DTWEXBGS", "currency": "USD", "exponent": 1.0}]

    return pipeline.compute_monthly(obs, _edited(params, edit), end=end)


def _run_rrp_opday(obs, params, end):
    if not (obs["series_id"] == "us_on_rrp_opdays").any():
        return NotRun("research/phase1/inputs/us_on_rrp_opdays.csv is absent")

    def edit(p):
        p["inputs"]["us_on_rrp"]["min_obs_per_month"] = 1

    return pipeline.compute_monthly(_opday_obs(obs, params, end), _edited(params, edit), end=end)


def _run_expanding(obs, params, end):
    return _expanding_frame(obs, params, end=end)


_RUNNERS = {
    "norm_plain_z": _run_plain,
    "norm_percentile": _run_percentile,
    "window_expanding": _run_expanding,
    "stocks_two_month_mean": _run_stocks,
    "jp_m2_no_splice": _run_jp_no_splice,
    "cn_assets_bis_spliced": _run_bis_spliced,
    "dollar_fed_broad": _run_fed_broad,
    "rrp_opday_average": _run_rrp_opday,
    **{variant_id: _param_runner(variant_id) for variant_id in _PARAM_VARIANTS},
}


def run_variant(variant_id, obs, params, *, end):
    """The frame of ``compute_monthly`` for one pre-registered variant, or a ``NotRun`` marker.

    ``params`` is never edited. The frozen ids all run the frozen configuration. ``end`` is
    the history end (the last complete month of the frozen run), used for every variant so
    that spans are comparable.
    """
    if variant_id not in VARIANT_IDS:
        raise ValueError(f"{variant_id!r} is not a pre-registered variant id")
    if variant_id in FROZEN_IDS:
        return _frozen(obs, params, end)
    return _RUNNERS[variant_id](obs, params, end)


# -- comparison metrics ---------------------------------------------------------------------


def own_from_for(variant_id, prereg=None):
    """The first month of the variant's own span: ``None`` for the first scored month, else ``YYYY-MM``.

    The default is the first month of the pre-registered print span (``meta.print_span``).
    """
    if variant_id in OWN_FROM_OVERRIDES:
        return OWN_FROM_OVERRIDES[variant_id]
    prereg = _PREREG if prereg is None else prereg
    return prereg["meta"]["print_span"].split(" ")[0]


def _print_mask(frame, own_from, *, frozen=False):
    if frozen:
        return frame["official"].to_numpy(dtype=bool)
    mask = frame["score"].notna().to_numpy()
    if own_from is not None:
        mask = mask & np.asarray(frame.index >= pd.Period(own_from, freq="M"))
    return mask


def _describe(frame, mask, edges, expected):
    n = int(mask.sum())
    if n == 0:
        return {"N": 0, "first": None, "last": None, "band_shares": None, "tv_distance": None, "r_z1_z2": None}
    index = frame.index[mask]
    score = frame["score"].to_numpy(dtype=float)[mask]
    try:
        r = pearson(frame["z1"].to_numpy(dtype=float)[mask], frame["z2"].to_numpy(dtype=float)[mask])
    except ValueError:
        r = None
    shares = band_shares(score, edges)
    return {
        "N": n,
        "first": str(index[0]),
        "last": str(index[-1]),
        "band_shares": [float(v) for v in shares],
        "tv_distance": float(tv_distance(shares, expected)),
        "r_z1_z2": r,
    }


def variant_metrics(variant_frame, frozen_frame, prereg, *, own_from=DEFAULT_OWN_FROM):
    """The pre-registered metrics of one variant against the frozen run.

    ``common`` holds the metrics on the months common with the frozen run (the frozen run's
    official prints that the variant also scores from ``own_from``), the frozen run's own
    band shares, ``tv_distance`` and ``r_z1_z2`` on the same months, the mean and maximum
    absolute headline difference and the share of common months in a different band. ``own``
    holds the variant's metrics on its own span (its scored months from ``own_from``; the
    first scored month when ``own_from`` is None). N is stated in each block.
    """
    if not variant_frame.index.equals(frozen_frame.index):
        raise ValueError("the variant and the frozen frame must cover the same months")
    if own_from == DEFAULT_OWN_FROM:
        own_from = prereg["meta"]["print_span"].split(" ")[0]
    edges = prereg["expected_band_shares"]["edges"]
    expected = prereg["expected_band_shares"]["shares"]
    own_mask = _print_mask(variant_frame, own_from)
    frozen_mask = _print_mask(frozen_frame, None, frozen=True)
    common = own_mask & frozen_mask
    result = {
        "own_from": own_from,
        "own": _describe(variant_frame, own_mask, edges, expected),
        "common": _describe(variant_frame, common, edges, expected),
    }
    on_common = result["common"]
    frozen_on_common = _describe(frozen_frame, common, edges, expected)
    on_common["frozen_band_shares"] = frozen_on_common["band_shares"]
    on_common["frozen_tv_distance"] = frozen_on_common["tv_distance"]
    on_common["frozen_r_z1_z2"] = frozen_on_common["r_z1_z2"]
    if on_common["N"] == 0:
        on_common.update(mean_abs_diff=None, max_abs_diff=None, share_different_band=None)
        return result
    a = variant_frame["score"].to_numpy(dtype=float)[common]
    b = frozen_frame["score"].to_numpy(dtype=float)[common]
    diff = np.abs(a - b)
    different = band_index(a, edges) != band_index(b, edges)
    on_common["mean_abs_diff"] = float(diff.mean())
    on_common["max_abs_diff"] = float(diff.max())
    on_common["share_different_band"] = float(different.mean())
    return result


def frozen_metrics(frozen_frame, prereg):
    """The frozen run's own metrics over its official print months (N stated)."""
    edges = prereg["expected_band_shares"]["edges"]
    expected = prereg["expected_band_shares"]["shares"]
    return _describe(frozen_frame, _print_mask(frozen_frame, None, frozen=True), edges, expected)


def variant_entry(variant_id, obs, params, frozen_frame, prereg, *, end, cell):
    """The results entry of one pre-registered variant (what ``02_variants.json`` records).

    A frozen id points at the frozen run; every other id has its metrics on the common months
    and on its own span, or a not-run marker with the reason. ``cell`` is the notebook cell
    that produced it. Nothing here adopts a variant (D-05).
    """
    grid = {entry["id"]: entry for entry in prereg["variants"]["grid"]}[variant_id]
    entry = {
        "family": grid["family"],
        "frozen": bool(grid["frozen"]),
        "definition": grid["definition"],
        "cell": cell,
    }
    if grid["frozen"]:
        entry.update(status="frozen_run", points_to="frozen")
        return entry
    entry["note"] = VARIANT_NOTES.get(variant_id, "")
    out = run_variant(variant_id, obs, params, end=end)
    if isinstance(out, NotRun):
        entry.update(status="not_run", reason=out.reason)
        return entry
    scored = out.index[out["score"].notna().to_numpy()]
    entry.update(
        status="run",
        first_scored=str(scored[0]) if len(scored) else None,
        last_scored=str(scored[-1]) if len(scored) else None,
    )
    entry.update(variant_metrics(out, frozen_frame, prereg, own_from=own_from_for(variant_id, prereg)))
    return entry
