"""The pre-registered variant grid (plan 02-11; D-05, D-10, D-16, V-18).

Unit tests run on the synthetic observations of ``obs_builder`` (made-up, no meaning) unless
a test names the real inputs. Research tooling, not the ``gli`` package (K36).
"""

from __future__ import annotations

import copy
import functools
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

import obs_builder
import variant_grid
from liqindex import pipeline
from liqio.methodology_file import load_methodology

REPO = Path(__file__).resolve().parents[3]
END = "2016-12"


@functools.lru_cache(maxsize=None)
def _params():
    params, _digest = load_methodology()
    return params


@functools.lru_cache(maxsize=None)
def _obs():
    return obs_builder.build(11)


@functools.lru_cache(maxsize=None)
def _frozen():
    return pipeline.compute_monthly(_obs(), _params(), end=END)


@functools.lru_cache(maxsize=None)
def _prereg():
    return variant_grid.load_prereg()


# -- the tracer: one variant (6-month growth only) through the real pipeline ----------------


def test_growth_6m_runs_on_a_copy_of_the_parameters_and_keeps_the_stage_columns():
    params = _params()
    before = copy.deepcopy(params)
    frame = variant_grid.run_variant("growth_6m", _obs(), params, end=END)
    assert params == before  # the original parameter dict is unchanged
    assert list(frame.columns) == pipeline.stage_columns(params)
    assert list(frame.index) == list(_frozen().index)
    # one leg (weight 1.0, annualisation 2.0, lag 6): g = 2 ln(L_t / L_(t-6))
    for name in ("F", "R", "M", "D"):
        level = frame[name]
        expected = 2.0 * np.log(level / level.shift(6))
        pd.testing.assert_series_equal(frame[f"g.{name}"], expected, check_names=False, rtol=1e-12, atol=1e-15)
    both = frame["x2"].notna() & _frozen()["x2"].notna()
    assert both.any() and not np.allclose(frame.loc[both, "x2"], _frozen().loc[both, "x2"])


def test_a_frozen_id_runs_the_frozen_configuration_and_an_unknown_id_is_an_error():
    frame = variant_grid.run_variant("norm_robust_z", _obs(), _params(), end=END)
    pd.testing.assert_frame_equal(frame, _frozen())
    with pytest.raises(ValueError, match="not a pre-registered variant id"):
        variant_grid.run_variant("window_61", _obs(), _params(), end=END)


def test_variant_metrics_carry_every_pre_registered_metric_with_n_stated():
    frame = variant_grid.run_variant("growth_6m", _obs(), _params(), end=END)
    metrics = variant_grid.variant_metrics(frame, _frozen(), _prereg())
    prereg_metrics = _prereg()["variants"]["metrics"]
    assert "N" in prereg_metrics
    for block in ("common", "own"):
        for key in ("N", "first", "last", "band_shares", "tv_distance", "r_z1_z2"):
            assert key in metrics[block], (block, key)
        assert metrics[block]["N"] > 0
        assert len(metrics[block]["band_shares"]) == 5
        assert sum(metrics[block]["band_shares"]) == pytest.approx(1.0)
    for key in ("mean_abs_diff", "max_abs_diff", "share_different_band", "frozen_band_shares"):
        assert key in metrics["common"]
    # the common months are the frozen run's official prints that the variant also scores
    official = _frozen()["official"].to_numpy()
    scored = frame["score"].notna().to_numpy() & (frame.index >= pd.Period("2014-01", freq="M"))
    assert metrics["common"]["N"] == int((official & scored).sum())
    assert metrics["own"]["N"] == int(scored.sum())
    assert metrics["common"]["first"] >= "2014-01"


def test_a_frame_compared_with_itself_differs_by_nothing():
    frozen = _frozen()
    metrics = variant_grid.variant_metrics(frozen, frozen, _prereg())
    common = metrics["common"]
    assert common["N"] == int(frozen["official"].sum())
    assert common["mean_abs_diff"] == 0.0
    assert common["max_abs_diff"] == 0.0
    assert common["share_different_band"] == 0.0
    assert common["tv_distance"] == common["frozen_tv_distance"]
    assert variant_grid.frozen_metrics(frozen, _prereg())["N"] == common["N"]


def test_the_results_file_holds_growth_6m_and_the_frozen_run():
    path = REPO / "research/phase1/results/02_variants.json"
    results = json.loads(path.read_text(encoding="utf-8"))
    values = results["values"]
    assert results["vintage"] == "current vintage"
    assert "growth_6m" in values["variants"]["value"]
    assert values["frozen"]["value"]["N"] > 0
    entry = values["variants"]["value"]["growth_6m"]
    assert entry["common"]["N"] > 0 and entry["own"]["N"] > 0


# -- every pre-registered variant, synthetic tier (plan 02-11 task 2) -------------------------

import math  # noqa: E402

from liqindex import stages  # noqa: E402
from liqio.inputs import load_observations  # noqa: E402

STEP_MONTHS = ("2003-01", "2003-02", "2003-03")
LONG_END = "2020-12"
OPDAYS = (("2010-05-05", 100_000_000_000.0), ("2010-05-19", 300_000_000_000.0), ("2012-01-04", 50_000_000_000.0))


def _extras(obs):
    """The three variant-only inputs, made up from the synthetic series (no meaning)."""
    fx = obs.loc[obs["series_id"] == "DEXUSEU", ["obs_date", "value"]].copy()
    fx["value"] = fx["value"] * 100.0
    fx.insert(0, "series_id", "DTWEXBGS")
    bis = obs.loc[obs["series_id"] == "cn_pboc_assets", ["obs_date", "value"]].copy()
    bis["value"] = bis["value"] * 1.01
    bis.insert(0, "series_id", "cn_pboc_assets_bis")
    ops = pd.DataFrame(OPDAYS, columns=["obs_date", "value"])
    ops.insert(0, "series_id", "us_on_rrp_opdays")
    return pd.concat([obs, fx, bis, ops], ignore_index=True)


@functools.lru_cache(maxsize=None)
def _obs_x():
    return _extras(_obs())


@functools.lru_cache(maxsize=None)
def _long_obs():
    return obs_builder.build(11, end=LONG_END)


@functools.lru_cache(maxsize=None)
def _long_frozen():
    return pipeline.compute_monthly(_long_obs(), _params(), end=LONG_END)


@functools.lru_cache(maxsize=None)
def _real():
    obs = load_observations()
    params = _params()
    end = pipeline.last_complete_month(obs, params)
    return obs, end


def _first_scored(frame):
    return str(frame.index[frame["score"].notna().to_numpy()][0])


def _growth_start_plus(months):
    return str(stages.to_period(_params()["calendar"]["growth_start"]) + months)


def test_the_grid_has_the_29_pre_registered_ids_and_run_variant_accepts_each():
    ids = [entry["id"] for entry in _prereg()["variants"]["grid"]]
    assert len(ids) == 29 and set(variant_grid.VARIANT_IDS) == set(ids)
    assert variant_grid.VARIANT_IDS == tuple(ids)
    before = copy.deepcopy(_params())
    for variant_id in ids:
        frame = variant_grid.run_variant(variant_id, _obs_x(), _params(), end=END)
        assert isinstance(frame, pd.DataFrame), variant_id
        assert list(frame.index) == list(_frozen().index), variant_id
        assert list(frame.columns) == pipeline.stage_columns(_params()), variant_id
    assert _params() == before  # no runner edits the parameters


def test_plain_z_uses_the_window_mean_and_population_sd_and_exceeds_the_robust_scale_on_an_outlier():
    rng = np.random.default_rng(3)
    window = rng.normal(size=(1, 120, 3))
    window[0, 7, :] = 40.0  # one large outlier
    first = variant_grid.plain_stage_one(window, mad_scale=1.4826, clip=3.0)
    np.testing.assert_allclose(first.med[0], window[0].mean(axis=0), rtol=1e-12)
    np.testing.assert_allclose(first.mad[0], window[0].std(axis=0, ddof=0), rtol=1e-12)
    robust = stages.stage_one(window, mad_scale=1.4826, clip=3.0)
    assert (first.mad[0] > 1.4826 * robust.mad[0]).all()
    expected_z = np.clip((window[0, -1] - window[0].mean(axis=0)) / window[0].std(axis=0, ddof=0), -3.0, 3.0)
    np.testing.assert_allclose(first.z[0, -1], expected_z, rtol=1e-12)
    # a constant window has scale 0: z = 0 and the flag is set (as the frozen kernel)
    flat = variant_grid.plain_stage_one(np.ones((1, 120, 3)), mad_scale=1.4826, clip=3.0)
    assert flat.mad_zero.all() and (flat.z == 0).all()
    frame = variant_grid.run_variant("norm_plain_z", _obs(), _params(), end=END)
    assert frame["score"].notna().sum() == _frozen()["score"].notna().sum()
    assert not np.allclose(frame["score"].dropna(), _frozen()["score"].dropna())


def test_percentile_headline_is_the_mid_rank_with_ties_counted_half():
    values = np.array([1.0, 3.0, 2.0, 10.0, 2.0])  # x = 2.0 is last: count(v < x) = 1, count(v == x) = 2
    assert variant_grid.midrank(values)[-1] == pytest.approx((1 + 0.5 * 2) / 5)
    z = np.zeros((1, 5, 3))
    z[0, :, 0] = values
    second = variant_grid.percentile_stage_two(z, [1.0, 0.0, 0.0], mad_scale=1.4826, clip=3.0)
    assert stages.headline(second.Z)[0] == pytest.approx(100.0 * (1 + 0.5 * 2) / 5, abs=1e-9)
    # the unique maximum of n distinct values has (n - 0.5) / n
    distinct = np.arange(10.0)
    assert variant_grid.midrank(distinct)[-1] == pytest.approx(9.5 / 10)
    assert variant_grid.midrank(distinct)[0] == pytest.approx(0.5 / 10)
    # the whole pipeline: headline in (0, 100), no clip, pillar z columns are p - 0.5
    frame = variant_grid.run_variant("norm_percentile", _obs(), _params(), end=END)
    score = frame["score"].dropna()
    assert len(score) == _frozen()["score"].notna().sum() and score.between(0.0, 100.0).all()
    z1 = frame["z1"].dropna()
    assert z1.between(-0.5, 0.5).all()


def test_window_variants_start_where_the_window_allows():
    start = _growth_start_plus
    assert _first_scored(_long_frozen()) == start(119)
    assert _first_scored(variant_grid.run_variant("window_60", _long_obs(), _params(), end=LONG_END)) == start(59)
    assert _first_scored(variant_grid.run_variant("window_180", _long_obs(), _params(), end=LONG_END)) == start(179)
    expanding = variant_grid.run_variant("window_expanding", _long_obs(), _params(), end=LONG_END)
    assert _first_scored(expanding) == _first_scored(_long_frozen())
    # at the first computable month the expanding window is the frozen window
    first = _first_scored(expanding)
    assert expanding.loc[first, "score"] == pytest.approx(_long_frozen().loc[first, "score"], rel=1e-12)
    # a later month uses every value from the first growth month: compare with the kernels on that slice
    x = _long_frozen()[["x1", "x2", "x3"]]
    t = str(stages.to_period(first) + 30)
    sliced = x.loc[_params()["calendar"]["growth_start"] : t]
    out = pipeline.score_from_signals(sliced, _params(), window=len(sliced))
    assert expanding.loc[t, "score"] == pytest.approx(float(out["score"][0]), rel=1e-12)
    assert expanding.loc[t, "score"] != pytest.approx(_long_frozen().loc[t, "score"], rel=1e-6)


def test_growth_legs_and_the_pillar_one_splits_use_the_pre_registered_definitions():
    for variant_id, annualisation, lag in (("growth_12m", 1.0, 12), ("growth_3m", 4.0, 3), ("growth_6m", 2.0, 6)):
        frame = variant_grid.run_variant(variant_id, _obs(), _params(), end=END)
        level = frame["M"]
        expected = annualisation * np.log(level / level.shift(lag))
        pd.testing.assert_series_equal(frame["g.M"], expected, check_names=False, rtol=1e-12, atol=1e-15)
    us_only = variant_grid.run_variant("split_us_only", _obs(), _params(), end=END)
    pd.testing.assert_series_equal(us_only["x1"], us_only["g.F"], check_names=False, rtol=1e-12, atol=1e-15)
    dollar_sum = variant_grid.run_variant("split_dollar_sum", _obs(), _params(), end=END)
    total = (_frozen()["F"] + _frozen()["R"]).to_frame("S")
    expected = stages.growth(total, _params()["growth"]["legs"])["g.S"]
    pd.testing.assert_series_equal(dollar_sum["x1"], expected, check_names=False, rtol=1e-12, atol=1e-15)
    assert not np.allclose(dollar_sum["x1"].dropna(), _frozen()["x1"].dropna())
    # the other pillars are not touched by a pillar-one split
    pd.testing.assert_series_equal(us_only["x2"], _frozen()["x2"])
    pd.testing.assert_series_equal(us_only["x3"], _frozen()["x3"])


def test_clip_none_can_exceed_three_on_the_edge_clip_case():
    case = json.loads((REPO / "tests/golden/gli-v1.0/synthetic/cases/edge-clip.json").read_text(encoding="utf-8"))
    x = np.array(case["x"], dtype=float)
    frozen = pipeline.score_from_signals(x, _params())
    assert np.nanmax(np.abs(frozen["z_t"])) <= 3.0
    unclipped = pipeline.score_from_signals(x, variant_grid.params_for("clip_none", _params()))
    assert np.nanmax(np.abs(unclipped["z_t"])) > 3.0
    assert _params()["normalisation"]["clip"] == 3.0  # the loaded parameters kept their clip
    assert variant_grid.params_for("norm_plain_z", _params()) is None  # not a parameter-only variant


def test_japan_without_the_splice_has_its_first_print_in_2014_03_on_the_real_inputs():
    obs, end = _real()
    frozen = pipeline.compute_monthly(obs, _params(), end=end)
    frame = variant_grid.run_variant("jp_m2_no_splice", obs, _params(), end=end)
    assert _first_scored(frozen) == "2013-12"
    assert _first_scored(frame) == "2014-03"
    assert frame.loc[list(STEP_MONTHS), "agg.jp_m2"].isna().all()
    assert frame.loc["2003-04", "agg.jp_m2"] == frozen.loc["2003-04", "agg.jp_m2"]
    assert frame.loc["2004-01":"2004-03", "g.M"].isna().all()


def test_china_assets_from_bis_and_on_rrp_from_operation_days_swap_their_inputs():
    bis = variant_grid.run_variant("cn_assets_bis_spliced", _obs_x(), _params(), end=END)
    base = _frozen()["agg.cn_pboc_assets"]
    np.testing.assert_allclose(bis["agg.cn_pboc_assets"].to_numpy(), base.to_numpy() * 1.01, rtol=1e-12)
    for column in bis.columns:
        if column != "agg.cn_pboc_assets" and column.startswith("agg."):
            pd.testing.assert_series_equal(bis[column], _frozen()[column])
    rrp = variant_grid.run_variant("rrp_opday_average", _obs_x(), _params(), end=END)
    assert rrp.loc["2010-05", "agg.us_on_rrp"] == pytest.approx(200_000_000_000.0)  # mean of the two operation-day totals
    assert rrp.loc["2012-01", "agg.us_on_rrp"] == pytest.approx(50_000_000_000.0)
    assert rrp.loc["2010-06", "agg.us_on_rrp"] == 0.0  # no operation: zero take-up
    assert rrp.loc["2005-03", "agg.us_on_rrp"] == 0.0
    for column in rrp.columns:
        if column.startswith("agg.") and column != "agg.us_on_rrp":
            pd.testing.assert_series_equal(rrp[column], _frozen()[column])


def test_the_two_month_mean_changes_only_the_four_month_end_stocks():
    frame = variant_grid.run_variant("stocks_two_month_mean", _obs(), _params(), end=END)
    frozen = _frozen()
    changed = {"ea_m2", "jp_boj_assets", "cn_pboc_assets", "cn_m2"}
    for name in _params()["inputs"]:
        column = f"agg.{name}"
        if name in changed:
            expected = (frozen[column] + frozen[column].shift(1)) / 2.0
            pd.testing.assert_series_equal(frame[column].iloc[2:], expected.iloc[2:], rtol=1e-12, atol=0.0)
            assert not np.allclose(frame[column].iloc[2:], frozen[column].iloc[2:])
        else:
            pd.testing.assert_series_equal(frame[column], frozen[column])


def test_weight_variants_reproduce_the_frozen_runs_own_variant_columns_exactly():
    for variant_id, column in (("weights_45_35_20", "score_w45_35_20"), ("weights_equal", "score_equal")):
        frame = variant_grid.run_variant(variant_id, _obs(), _params(), end=END)
        pd.testing.assert_series_equal(frame["score"], _frozen()[column], check_names=False, check_exact=True)
        # the pillar z are the frozen ones: only the second stage differs
        pd.testing.assert_series_equal(frame["z1"], _frozen()["z1"], check_exact=True)


def test_the_fed_broad_dollar_variant_is_not_run_without_its_inputs_file_and_runs_with_it():
    marker = variant_grid.run_variant("dollar_fed_broad", _obs(), _params(), end=END)
    assert isinstance(marker, variant_grid.NotRun)
    assert "DTWEXBGS.csv" in marker.reason and "fred.jsonl" in marker.reason
    frame = variant_grid.run_variant("dollar_fed_broad", _obs_x(), _params(), end=END)
    daily = _obs_x().loc[lambda d: d["series_id"] == "DTWEXBGS"].copy()
    daily["month"] = daily["obs_date"].str.slice(0, 7)
    monthly = daily.groupby("month")["value"].mean()
    d = pd.Series(monthly.reindex([str(p) for p in frame.index]).to_numpy(), index=frame.index)
    expected = -1.0 * stages.growth(d.to_frame("D"), _params()["growth"]["legs"])["g.D"]
    pd.testing.assert_series_equal(frame["x3"], expected, check_names=False, rtol=1e-12, atol=1e-15)
    assert not math.isnan(frame["score"].dropna().iloc[0])


# -- the full grid, grid completeness and no adoption (plan 02-11 task 3, V-18) ------------------

import re  # noqa: E402
import subprocess  # noqa: E402

RESULTS = REPO / "research/phase1/results/02_variants.json"
NOTEBOOK = REPO / "research/phase1/notebooks/02_variants.ipynb"
CELLS = REPO / "research/phase1/notebooks/02_variants.cells.py"
PROTECTED = ("methodology", "research/phase1/liqindex", "research/phase1/preregistered.toml")


def _results():
    return json.loads(RESULTS.read_text(encoding="utf-8"))


def _cells():
    nb = json.loads(NOTEBOOK.read_text(encoding="utf-8"))
    return {cell["id"]: cell for cell in nb["cells"]}


def _source(cell):
    source = cell["source"]
    return "".join(source) if isinstance(source, list) else source


def test_the_results_file_has_one_entry_per_pre_registered_id():
    values = _results()["values"]
    variants = values["variants"]["value"]
    assert set(variants) == {entry["id"] for entry in _prereg()["variants"]["grid"]}
    assert len(variants) == 29
    assert values["frozen"]["value"]["N"] > 0
    for variant_id, entry in variants.items():
        grid = {e["id"]: e for e in _prereg()["variants"]["grid"]}[variant_id]
        assert entry["family"] == grid["family"] and entry["definition"] == grid["definition"]
        if grid["frozen"]:
            assert entry["status"] == "frozen_run" and entry["points_to"] == "frozen", variant_id
        elif entry["status"] == "not_run":
            assert entry["reason"], variant_id
        else:
            assert entry["status"] == "run", variant_id
            for block in ("common", "own"):
                assert entry[block]["N"] > 0, (variant_id, block)
            for key in ("mean_abs_diff", "max_abs_diff", "share_different_band"):
                assert entry["common"][key] is not None, (variant_id, key)


def test_the_grid_ran_without_touching_the_methodology_or_the_pre_registration():
    results = _results()
    params, digest = load_methodology()  # raises if the stored hash differs
    assert results["methodology_sha256"] == digest
    stored = (REPO / "methodology/gli-v1.0.toml.sha256").read_text(encoding="utf-8").split()[0]
    assert digest == stored
    prereg_stored = (REPO / "research/phase1/preregistered.toml.sha256").read_text(encoding="utf-8").split()[0]
    assert results["preregistered_sha256"] == prereg_stored
    assert results["values"]["methodology_unchanged"]["value"] is True
    assert params["normalisation"]["clip"] == 3.0 and params["growth"]["legs"][0]["lag"] == 6
    if (REPO / ".git").exists():
        for path in PROTECTED:
            done = subprocess.run(
                ["git", "diff", "--quiet", "HEAD", "--", path], cwd=REPO, capture_output=True, check=False
            )
            assert done.returncode == 0, f"{path} differs from HEAD"


def test_every_variant_cites_a_code_cell_that_runs_it_and_no_variant_is_adopted():
    cells = _cells()
    variants = _results()["values"]["variants"]["value"]
    for variant_id, entry in variants.items():
        cell = cells[entry["cell"]]
        assert cell["cell_type"] == "code", variant_id
        text = _source(cell)
        family = entry["family"]
        assert f'"{family}"' in text, (variant_id, entry["cell"])
        assert f"run_family({chr(34)}{family}{chr(34)}, {chr(34)}{entry['cell']}{chr(34)})" in text
    assert "variant_grid.variant_entry(" in _source(cells["c01"])  # the helper every family cell calls
    markdown = [_source(c) for c in cells.values() if c["cell_type"] == "markdown"]
    assert any("not adopted" in m for m in markdown)
    for family, ids in variant_grid.FAMILIES.items():
        owner = {variants[i]["cell"] for i in ids}
        assert len(owner) == 1, family  # one cell per family
        cell_id = owner.pop()
        index = int(cell_id[1:])
        reading = _source(cells[f"c{index + 1:02d}"])  # the markdown cell right after the family's code cell
        assert cells[f"c{index + 1:02d}"]["cell_type"] == "markdown", family
        assert family in reading and cell_id in reading, (family, reading[:80])
    # no recommendation words about a variant
    joined = " ".join(markdown).lower()
    assert "we recommend" not in joined and "should be adopted" not in joined and "best variant" not in joined


def test_the_notebook_text_holds_the_canonical_hash_call_and_no_timing_in_the_results():
    text = CELLS.read_text(encoding="utf-8")
    assert "nbrun.print_hashes()" in text and "not adopted" in text
    assert re.search(r"seconds|elapsed|time\.time|perf_counter", text) is None
    assert re.search(r"seconds|elapsed", RESULTS.read_text(encoding="utf-8")) is None
