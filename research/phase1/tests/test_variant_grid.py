"""The pre-registered variant grid (plan 02-11; D-05, D-10, D-16, V-18).

Variants are reported, never adopted: they run on a deep copy of the parameters, on
substituted stage functions or on a transformed copy of the observations, and the formula
package, the methodology file and the pre-registered file are not touched. The unit tests
use the synthetic observations of ``obs_builder`` (no real index value); the tests that
name the real inputs say so.
"""

from __future__ import annotations

import copy
import functools
import json
import math
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

import obs_builder
import variant_grid as vg
from liqindex import pipeline
from liqio.methodology_file import load_methodology

REPO = Path(__file__).resolve().parents[3]
RESULTS = REPO / "research" / "phase1" / "results" / "02_variants.json"
END = "2016-12"


@functools.lru_cache(maxsize=None)
def _params():
    params, _digest = load_methodology()
    return params


@functools.lru_cache(maxsize=None)
def _obs(seed=11, end=END):
    return obs_builder.build(seed, end=end)


@functools.lru_cache(maxsize=None)
def _frozen(seed=11, end=END):
    return vg.run_variant("norm_robust_z", _obs(seed, end), _params(), end=end)


# -- tracer: growth_6m and the metrics ---------------------------------------------------


def test_growth_6m_uses_a_single_six_month_leg_on_a_copy_of_the_parameters():
    params = _params()
    before = copy.deepcopy(params)
    frame = vg.run_variant("growth_6m", _obs(), params, end=END)
    assert params == before  # the original parameters are unchanged
    assert list(frame.columns) == list(_frozen().columns)
    assert list(vg.variant_params("growth_6m", params)["growth"]["legs"]) == [
        {"weight": 1.0, "annualisation": 2.0, "lag": 6}
    ]
    assert params["growth"]["legs"] != vg.variant_params("growth_6m", params)["growth"]["legs"]
    expected = 2.0 * np.log(frame["F"] / frame["F"].shift(6))
    np.testing.assert_allclose(frame["g.F"].to_numpy(float), expected.to_numpy(float), rtol=1e-12, equal_nan=True)
    assert not frame["x1"].equals(_frozen()["x1"])


def test_the_frozen_ids_all_map_to_the_one_frozen_run():
    frozen = _frozen()
    for variant_id in vg.FROZEN_IDS:
        pd.testing.assert_frame_equal(vg.run_variant(variant_id, _obs(), _params(), end=END), frozen)
    direct = pipeline.compute_monthly(_obs(), _params(), end=END)
    pd.testing.assert_frame_equal(frozen, direct, check_exact=True)


def test_variant_metrics_has_every_pre_registered_statistic_on_both_spans():
    prereg = vg.load_prereg()
    frozen = _frozen()
    metrics = vg.variant_metrics(vg.run_variant("growth_6m", _obs(), _params(), end=END), frozen, prereg)
    own, common = metrics["own_span"], metrics["common_months"]
    assert set(own) == {"n", "first", "last", "band_shares", "tv_distance", "r_z1_z2"}
    assert set(common) == {
        "n", "variant", "frozen", "mean_abs_headline_diff", "max_abs_headline_diff", "share_band_differs"
    }
    assert own["n"] > 0 and common["n"] > 0
    assert common["variant"]["n"] == common["frozen"]["n"] == common["n"]
    assert math.isclose(sum(own["band_shares"]), 1.0)
    assert 0.0 <= own["tv_distance"] <= 1.0
    assert 0.0 <= common["mean_abs_headline_diff"] <= common["max_abs_headline_diff"] <= 100.0
    assert 0.0 <= common["share_band_differs"] <= 1.0
    # the common months are inside both spans and the frozen first print is not the warm-up month
    assert common["frozen"]["first"] == "2014-01"
    assert common["n"] <= own["n"]


def test_comparing_the_frozen_run_with_itself_gives_zero_differences():
    prereg = vg.load_prereg()
    frozen = _frozen()
    metrics = vg.variant_metrics(frozen, frozen, prereg)
    common = metrics["common_months"]
    assert common["n"] == metrics["own_span"]["n"] > 0
    assert common["mean_abs_headline_diff"] == common["max_abs_headline_diff"] == 0.0
    assert common["share_band_differs"] == 0.0
    assert vg.frozen_metrics(frozen, prereg) == metrics["own_span"]


def test_the_variant_table_of_the_executed_notebook_has_growth_6m_and_the_frozen_metrics():
    results = json.loads(RESULTS.read_text(encoding="utf-8"))
    values = results["values"]
    entry = values["variants"]["value"]["growth_6m"]
    assert entry["status"] == "run" and entry["adopted"] is False
    assert entry["metrics"]["own_span"]["n"] > 0
    frozen = values["frozen"]["value"]
    assert frozen["n"] >= entry["metrics"]["common_months"]["n"] > 0
    assert results["notebook"] == "02_variants"
    assert results["vintage"] == "current vintage"


# -- every pre-registered id, with its definition ------------------------------------------

ALL_IDS = [
    "norm_robust_z", "norm_plain_z", "norm_percentile",
    "window_120", "window_60", "window_180", "window_expanding",
    "growth_blend", "growth_6m", "growth_12m", "growth_3m",
    "weights_40_35_25", "weights_45_35_20", "weights_equal",
    "split_50_50", "split_dollar_sum", "split_us_only",
    "clip_3", "clip_none",
    "stocks_as_published", "stocks_two_month_mean",
    "jp_m2_m2cds", "jp_m2_no_splice",
    "cn_assets_pboc_else_bis", "cn_assets_bis_spliced",
    "dollar_synthetic", "dollar_fed_broad",
    "rrp_wednesday_stock", "rrp_opday_average",
]


@functools.lru_cache(maxsize=None)
def _real_obs():
    from liqio.inputs import load_observations

    return load_observations()


@functools.lru_cache(maxsize=None)
def _real_frame(variant_id, end="2016-12"):
    return vg.run_variant(variant_id, _real_obs(), _params(), end=end)


def _first_scored(frame):
    return str(frame.index[frame["score"].notna().to_numpy()][0])


def test_the_grid_ids_are_the_29_pre_registered_ids_and_run_variant_accepts_each():
    assert list(vg.VARIANT_IDS) == ALL_IDS and len(vg.VARIANT_IDS) == 29
    assert set(vg.FROZEN_IDS) == {
        "norm_robust_z", "window_120", "growth_blend", "weights_40_35_25", "split_50_50", "clip_3",
        "stocks_as_published", "jp_m2_m2cds", "cn_assets_pboc_else_bis", "dollar_synthetic",
        "rrp_wednesday_stock",
    }
    with pytest.raises(KeyError):
        vg.run_variant("window_121", _obs(), _params(), end=END)
    for variant_id in vg.VARIANT_IDS:
        result = vg.run_variant(variant_id, _obs(), _params(), end=END)
        assert isinstance(result, (pd.DataFrame, vg.NotRun)), variant_id
        if isinstance(result, pd.DataFrame):
            assert list(result.columns) == list(_frozen().columns), variant_id


def test_the_parameter_numbers_in_the_code_match_the_pre_registered_definitions():
    import re

    spec = {entry["id"]: entry["definition"] for entry in vg.GRID}
    for variant_id, legs in vg.GROWTH_LEGS.items():
        found = re.search(r"\(([\d.]+), ([\d.]+), (\d+)\)", spec[variant_id])
        assert found, variant_id
        assert [(float(found[1]), float(found[2]), int(found[3]))] == [tuple(leg) for leg in legs]
    for variant_id, window in vg.WINDOWS.items():
        assert int(re.match(r"(\d+) months", spec[variant_id])[1]) == window
    assert [float(v) for v in re.findall(r"\d\.\d+", spec["weights_45_35_20"])] == _params()["weights"]["variants"]["w45_35_20"]
    assert vg.FAMILIES == (
        "normalisation", "window", "growth", "weights", "pillar1_split", "clip", "month_end_stocks",
        "japan_m2_2003", "china_assets", "dollar_pillar", "on_rrp_rule",
    )


def test_no_variant_changes_the_parameters_or_the_observations():
    params, obs = _params(), _real_obs()
    params_before, obs_before = copy.deepcopy(params), obs.copy(deep=True)
    for variant_id in vg.VARIANT_IDS:
        vg.run_variant(variant_id, obs, params, end="2016-12")
    assert params == params_before
    pd.testing.assert_frame_equal(obs, obs_before, check_exact=True)


# -- normalisation -------------------------------------------------------------------------


def test_plain_z_uses_the_window_mean_and_population_standard_deviation():
    rng = np.random.default_rng(3)
    windows = rng.normal(size=(2, 30, 3))
    windows[0, 5, 0] = 40.0  # one large outlier
    first = vg.plain_stage_one(windows, mad_scale=1.4826, clip=3.0)
    np.testing.assert_allclose(first.med, windows.mean(axis=1))
    np.testing.assert_allclose(first.mad, windows.std(axis=1, ddof=0))
    robust = vg.stages.stage_one(windows, mad_scale=1.4826, clip=3.0)
    assert first.mad[0, 0] > 3 * 1.4826 * robust.mad[0, 0]  # the outlier inflates the plain scale only
    expected = np.clip((windows - windows.mean(axis=1, keepdims=True)) / windows.std(axis=1, keepdims=True), -3, 3)
    np.testing.assert_allclose(first.z, expected)
    flat = vg.plain_stage_one(np.full((1, 30, 3), 0.5), mad_scale=1.4826, clip=3.0)
    assert flat.mad_zero.all() and (flat.z == 0).all()
    second = vg.plain_stage_two(first.z, [0.4, 0.35, 0.25], mad_scale=1.4826, clip=3.0)
    C = 0.4 * first.z[..., 0] + 0.35 * first.z[..., 1] + 0.25 * first.z[..., 2]
    np.testing.assert_allclose(second.medC, C.mean(axis=1))
    np.testing.assert_allclose(second.madC, C.std(axis=1, ddof=0))


def test_plain_z_through_the_pipeline_has_the_window_mean_as_its_centre():
    frame = vg.run_variant("norm_plain_z", _obs(), _params(), end=END)
    t = frame.index.get_loc(pd.Period("2015-06", "M"))
    window = frame["x1"].to_numpy(float)[t - 119 : t + 1]
    assert math.isclose(frame["med1"].iloc[t], window.mean(), rel_tol=1e-12)
    assert math.isclose(frame["mad1"].iloc[t], window.std(ddof=0), rel_tol=1e-12)
    assert _first_scored(frame) == _first_scored(_frozen())


def test_percentile_headline_is_the_mid_rank_with_ties_counted_as_half():
    z = np.zeros((1, 5, 3))
    z[0, :, 0] = [1.0, 2.0, 2.0, 3.0, 2.0]  # weight 1 on pillar 1: C = z1; C(t) = 2.0 appears three times
    second = vg.percentile_stage_two(z, [1.0, 0.0, 0.0], mad_scale=1.4826, clip=3.0)
    assert second.Z[0] == (1 + 0.5 * 3) / 5  # one value below, three equal (itself included)
    z[0, :, 0] = [1.0, 2.0, 2.0, 3.0, 3.0]  # C(t) = 3.0: three below, two equal
    second = vg.percentile_stage_two(z, [1.0, 0.0, 0.0], mad_scale=1.4826, clip=3.0)
    assert second.Z[0] == (3 + 0.5 * 2) / 5
    windows = np.array([[[1.0, 5.0, 7.0], [2.0, 5.0, 9.0], [2.0, 6.0, 8.0], [3.0, 5.0, 7.0]]])
    first = vg.percentile_stage_one(windows, mad_scale=1.4826, clip=3.0)
    np.testing.assert_allclose(first.z[0, :, 0], [-0.375, 0.0, 0.0, 0.375])  # mid-ranks 1/8, 1/2, 1/2, 7/8, centred
    np.testing.assert_allclose(first.z[0, :, 1], [-0.125, -0.125, 0.375, -0.125])
    np.testing.assert_allclose(first.z[0, :, 2], [-0.25, 0.375, 0.125, -0.25])


def test_percentile_variant_scores_are_100_times_the_mid_rank_with_no_clip():
    frame = vg.run_variant("norm_percentile", _obs(), _params(), end=END)
    scored = frame["score"].notna()
    assert scored.sum() > 30
    np.testing.assert_array_equal(frame.loc[scored, "score"].to_numpy(float), 100 * frame.loc[scored, "Z"].to_numpy(float))
    assert (frame.loc[scored, "score"].between(0, 100)).all()
    n = 120
    t = frame.index.get_loc(pd.Period("2015-06", "M"))
    # by hand from the frame's own pillar signals: z_i(s) = mid-rank - 0.5, C = weighted sum, headline = mid-rank of C(t)
    x = frame[["x1", "x2", "x3"]].to_numpy(float)[t - n + 1 : t + 1]
    mid = np.array([[(np.sum(col < v) + 0.5 * np.sum(col == v)) / n for v in col] for col in x.T]).T - 0.5
    C = mid @ np.array([0.40, 0.35, 0.25])
    expected = 100 * (np.sum(C < C[-1]) + 0.5 * np.sum(C == C[-1])) / n
    assert math.isclose(frame["score"].iloc[t], expected, rel_tol=1e-9)
    assert math.isclose(frame["z1"].iloc[t], mid[-1, 0], rel_tol=1e-9)
    assert frame["band"].iloc[t] == vg.stages.band_of(expected, _params()["bands"]["edges"], _params()["bands"]["names"])


# -- window --------------------------------------------------------------------------------


def test_window_60_and_180_first_prints_follow_from_the_growth_start():
    growth_start = pd.Period(_params()["calendar"]["growth_start"], "M")
    long = "2019-12"
    for variant_id, window in (("window_60", 60), ("window_180", 180)):
        frame = vg.run_variant(variant_id, _obs(11, long), _params(), end=long)
        assert _first_scored(frame) == str(growth_start + (window - 1)), variant_id
    short = vg.run_variant("window_60", _obs(), _params(), end=END)
    assert _first_scored(short) == "2008-12"  # 59 months after 2004-01
    beyond = vg.run_variant("window_180", _obs(), _params(), end=END)  # 2018-12 is past the end
    assert beyond["score"].isna().all()


def test_expanding_window_starts_at_the_first_growth_month_and_matches_the_frozen_run_at_120_values():
    frozen = _frozen()
    frame = vg.run_variant("window_expanding", _obs(), _params(), end=END)
    assert _first_scored(frame) == _first_scored(frozen) == "2013-12"
    first = pd.Period("2013-12", "M")
    for column in ("z1", "z2", "z3", "C", "Z", "score"):
        assert frame.loc[first, column] == frozen.loc[first, column], column
    # a later month uses every month from 2004-01 (the kernels called on that one window)
    t = frame.index.get_loc(pd.Period("2016-06", "M"))
    start = frame.index.get_loc(pd.Period("2004-01", "M"))
    window = frame[["x1", "x2", "x3"]].to_numpy(float)[start : t + 1]
    assert len(window) == t - start + 1 > 120
    one = vg.stages.stage_one(window[None], mad_scale=1.4826, clip=3.0)
    two = vg.stages.stage_two(one.z, [0.40, 0.35, 0.25], mad_scale=1.4826, clip=3.0)
    assert frame["Z"].iloc[t] == two.Z[0] and frame["z2"].iloc[t] == one.z[0, -1, 1]
    assert frame["score"].iloc[t] == vg.stages.headline(two.Z[0])
    assert frame["score"].iloc[t] != frozen["score"].iloc[t]
    # the weight-variant columns are filled the same way
    assert frame["score_equal"].iloc[t] != frame["score"].iloc[t]


# -- growth, weights, split, clip ------------------------------------------------------------


def test_growth_12m_and_3m_use_the_pre_registered_single_legs():
    for variant_id, (weight, annualisation, lag) in (("growth_12m", (1.0, 1.0, 12)), ("growth_3m", (1.0, 4.0, 3))):
        frame = vg.run_variant(variant_id, _obs(), _params(), end=END)
        expected = weight * annualisation * np.log(frame["M"] / frame["M"].shift(lag))
        np.testing.assert_allclose(frame["g.M"].to_numpy(float), expected.to_numpy(float), rtol=1e-12, equal_nan=True)
    short_leg = vg.run_variant("growth_3m", _obs(), _params(), end=END)
    assert _first_scored(short_leg) < _first_scored(_frozen())  # a shorter lag needs less history


def test_weight_variants_reproduce_the_frozen_runs_own_variant_columns_exactly():
    frozen = _frozen()
    for variant_id, column in (("weights_45_35_20", "score_w45_35_20"), ("weights_equal", "score_equal")):
        frame = vg.run_variant(variant_id, _obs(), _params(), end=END)
        np.testing.assert_array_equal(frame["score"].to_numpy(float), frozen[column].to_numpy(float))
        np.testing.assert_array_equal(frame["Z"].to_numpy(float), frozen[column.replace("score", "Z")].to_numpy(float))
        np.testing.assert_array_equal(frame["z1"].to_numpy(float), frozen["z1"].to_numpy(float))  # same clipped z


def test_pillar_one_split_variants():
    us = vg.run_variant("split_us_only", _obs(), _params(), end=END)
    np.testing.assert_array_equal(us["x1"].to_numpy(float), us["g.F"].to_numpy(float))
    np.testing.assert_array_equal(us["x2"].to_numpy(float), _frozen()["x2"].to_numpy(float))
    both = vg.run_variant("split_dollar_sum", _obs(), _params(), end=END)
    level = both["F"] + both["R"]
    expected = 0.5 * 2.0 * np.log(level / level.shift(6)) + 0.5 * 1.0 * np.log(level / level.shift(12))
    np.testing.assert_allclose(both["x1"].to_numpy(float), expected.to_numpy(float), rtol=1e-9, atol=1e-12, equal_nan=True)
    assert not np.allclose(both["x1"].dropna(), _frozen()["x1"].dropna())
    assert "g.FR" not in both.columns and list(both.columns) == list(_frozen().columns)


def test_clip_none_can_exceed_three_on_the_edge_clip_case():
    case = json.loads((REPO / "tests/golden/gli-v1.0/synthetic/cases/edge-clip.json").read_text(encoding="utf-8"))
    x = np.array(case["x"], dtype=float)
    frozen = pipeline.score_from_signals(x, _params())
    free = pipeline.score_from_signals(x, vg.variant_params("clip_none", _params()))
    assert frozen["z_t"][-1, 0] == 3.0
    assert free["z_t"][-1, 0] > 3.5
    assert _params()["normalisation"]["clip"] == 3.0  # the original is untouched


# -- inputs variants (real inputs files) ------------------------------------------------------


def test_japan_m2_no_splice_drops_the_three_definition_step_months_and_starts_in_2014_03():
    frozen, frame = _real_frame("norm_robust_z"), _real_frame("jp_m2_no_splice")
    months = ["2003-01", "2003-02", "2003-03"]
    assert _params()["inputs"]["jp_m2"]["definition_step_months"] == months
    assert frame["agg.jp_m2"].loc[months[0] : months[-1]].isna().all()
    assert frozen["agg.jp_m2"].loc[months[0] : months[-1]].notna().all()
    pd.testing.assert_series_equal(frame["agg.jp_m2"].loc["2003-04":], frozen["agg.jp_m2"].loc["2003-04":])
    assert _first_scored(frozen) == "2013-12"
    assert _first_scored(frame) == "2014-03"
    assert frame.loc["2014-03", "official"] and not frame.loc["2014-02", "official"]


def test_china_assets_bis_spliced_uses_the_bis_file_for_every_month():
    from liqio.inputs import read_series

    frozen, frame = _real_frame("norm_robust_z"), _real_frame("cn_assets_bis_spliced")
    bis = {d: float(v) for d, v in read_series("cn_pboc_assets_bis")}
    got = frame["agg.cn_pboc_assets"]
    for month in ("2003-01", "2009-06", "2015-03", "2016-12"):
        assert got.loc[month] == bis[month]
    for name in frame.columns:
        if name.startswith("agg.") and name != "agg.cn_pboc_assets":
            pd.testing.assert_series_equal(frame[name], frozen[name])
    rel = ((got - frozen["agg.cn_pboc_assets"]).abs() / frozen["agg.cn_pboc_assets"]).max()
    assert rel < 1e-5  # the two sources agree to about 1e-6 where both exist


def test_rrp_opday_average_is_the_mean_of_operation_day_totals_with_zero_for_months_without():
    import csv

    frozen, frame = _real_frame("norm_robust_z"), _real_frame("rrp_opday_average")
    by_month: dict[str, list[float]] = {}
    with (REPO / "research/phase1/inputs/us_on_rrp_opdays.csv").open(encoding="utf-8", newline="") as fh:
        for row in csv.DictReader(fh):
            by_month.setdefault(row["obs_date"][:7], []).append(float(row["value"]))
    got = frame["agg.us_on_rrp"]
    zero_months = [str(p) for p in got.index if str(p) not in by_month]
    assert "2003-01" in zero_months and (got.loc[zero_months] == 0.0).all()
    for month in ("2003-02", "2008-09", "2012-06", "2016-12"):  # the frame ends in 2016-12
        if month in by_month:
            assert math.isclose(got.loc[month], sum(by_month[month]) / len(by_month[month]), rel_tol=1e-12), month
    assert got.notna().all()
    assert not got.equals(frozen["agg.us_on_rrp"])
    for name in frame.columns:
        if name.startswith("agg.") and name != "agg.us_on_rrp":
            pd.testing.assert_series_equal(frame[name], frozen[name])


def test_two_month_mean_changes_only_the_four_month_end_stock_inputs():
    from liqio.inputs import read_series

    frozen, frame = _real_frame("norm_robust_z"), _real_frame("stocks_two_month_mean")
    changed = {"agg.ea_m2", "agg.jp_boj_assets", "agg.cn_pboc_assets", "agg.cn_m2"}
    for name in frame.columns:
        if not name.startswith("agg."):
            continue
        same = frame[name].equals(frozen[name])
        assert same is (name not in changed), name
    ea = {d: float(v) for d, v in read_series("ea_m2")}
    assert math.isclose(frame["agg.ea_m2"].loc["2010-05"], (ea["2010-04"] + ea["2010-05"]) / 2, rel_tol=1e-12)
    cn = {d: float(v) for d, v in read_series("cn_m2")}
    assert min(cn) == "2003-01" and math.isnan(frame["agg.cn_m2"].loc["2003-01"])  # no previous month-end
    assert math.isclose(frame["agg.cn_m2"].loc["2003-02"], (cn["2003-01"] + cn["2003-02"]) / 2, rel_tol=1e-12)
    boj = {d: float(v) for d, v in read_series("jp_boj_assets")}
    assert math.isclose(frame["agg.jp_boj_assets"].loc["2003-01"], (boj["2002-12"] + boj["2003-01"]) / 2, rel_tol=1e-12)


def test_fed_broad_dollar_is_not_run_without_the_input_file_and_uses_its_monthly_mean_with_it():
    absent = vg.run_variant("dollar_fed_broad", _obs(), _params(), end=END)
    assert isinstance(absent, vg.NotRun) and absent.variant_id == "dollar_fed_broad"
    assert "DTWEXBGS" in absent.reason and "not run" in absent.reason.lower()
    end = "2019-12"
    frame = vg.run_variant("dollar_fed_broad", _real_obs(), _params(), end=end)
    sub = _real_obs()
    sub = sub[sub["series_id"] == "DTWEXBGS"]
    months = sub["obs_date"].str.slice(0, 7)
    grouped = sub.groupby(months)["value"].agg(["mean", "count"])
    expected = grouped["mean"].where(grouped["count"] >= _params()["dollar_index"]["min_days_per_month"])
    got = frame["D"].dropna()
    np.testing.assert_allclose(got.to_numpy(), expected.reindex([str(p) for p in got.index]).to_numpy(), rtol=1e-12)
    level = frame["D"]
    x3 = -(0.5 * 2.0 * np.log(level / level.shift(6)) + 0.5 * np.log(level / level.shift(12)))
    np.testing.assert_allclose(frame["x3"].to_numpy(float), x3.to_numpy(float), rtol=1e-9, atol=1e-12, equal_nan=True)
    assert _first_scored(frame) >= "2016-12"  # DTWEXBGS starts in 2006-01: growth 2007-01, first window ends 2016-12
