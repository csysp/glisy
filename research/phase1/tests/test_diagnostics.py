"""Unit tests of the pre-registered diagnostics on synthetic data (plan 02-12; RESEARCH pitfall 13).

The diagnostics use variants of the pipeline that the frozen goldens do not cover (a window
of another length, China removed, a counterfactual Japan definition), so each function is
pinned here on made-up data with a known answer. No real index value is computed in this
file; the one test that reads the committed results file only reads it. Research tooling,
not the ``gli`` package (K36).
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

import diagnostics
import obs_builder
from liqindex import pipeline, stages
from liqio.inputs import read_series
from liqio.methodology_file import load_methodology

RESULTS = Path(__file__).resolve().parents[1] / "results" / "03_diagnostics.json"


@functools.lru_cache(maxsize=None)
def _params():
    params, _digest = load_methodology()
    return params


def _frame(x, *, start="1700-01", official=True):
    """A minimal frame for the diagnostics: a monthly index, the x columns and ``official``."""
    index = pd.period_range(start=start, periods=len(x), freq="M")
    frame = pd.DataFrame(np.asarray(x, dtype=float), index=index, columns=["x1", "x2", "x3"])
    frame["official"] = official
    return frame


def _params_with_window(window):
    params = copy.deepcopy(_params())
    params["normalisation"]["window"] = window
    return params


# -- effective weights (c) ----------------------------------------------------------------


def test_independent_equal_variance_pillars_give_shares_close_to_w_squared_over_the_sum():
    window = 4000
    rng = np.random.default_rng(20261121)
    x = rng.standard_normal((window + 5, 3)) * 0.02
    frame = _frame(x)
    params = _params_with_window(window)
    out = diagnostics.effective_weights(frame, frame[["x1", "x2", "x3"]], params)
    w = np.asarray(params["weights"]["base"])
    expected = w**2 / (w**2).sum()
    shares = np.asarray(out["per_window"]["ew"], dtype=float)
    assert shares.shape == (6, 3)
    assert np.abs(shares - expected).max() < 0.05
    assert np.abs(shares.sum(axis=1) - 1.0).max() < 1e-12
    assert out["n_windows"] == 6 and out["n_degenerate"] == 0
    assert out["max_abs_sum_error"] < 1e-12
    assert out["nominal"] == [0.40, 0.35, 0.25]


def test_a_pillar_with_zero_mad_has_share_zero_and_the_other_two_sum_to_one():
    rng = np.random.default_rng(7)
    x = rng.standard_normal((130, 3)) * 0.02
    x[:, 2] = 0.01  # constant: MAD 0, so z3 is 0 in every window (the methodology's MAD-zero rule)
    frame = _frame(x)
    out = diagnostics.effective_weights(frame, frame[["x1", "x2", "x3"]], _params())
    shares = np.asarray(out["per_window"]["ew"], dtype=float)
    assert shares.shape == (11, 3)
    assert (shares[:, 2] == 0.0).all()
    assert np.abs(shares[:, 0] + shares[:, 1] - 1.0).max() < 1e-12
    assert out["min"][2] == 0.0 and out["max"][2] == 0.0


def test_only_print_windows_are_used():
    rng = np.random.default_rng(3)
    x = rng.standard_normal((130, 3)) * 0.02
    flags = np.zeros(130, dtype=bool)
    flags[125:] = True  # five print months
    frame = _frame(x)
    frame["official"] = flags
    out = diagnostics.effective_weights(frame, frame[["x1", "x2", "x3"]], _params())
    assert out["n_windows"] == 5
    assert out["per_window"]["periods"] == [str(p) for p in frame.index[125:]]


def test_the_committed_results_file_holds_the_effective_weights_and_the_nominal_weights():
    assert RESULTS.is_file(), "run the 03_diagnostics notebook first (nbrun.py)"
    values = json.loads(RESULTS.read_text(encoding="utf-8"))["values"]
    ew = values["effective_weights"]["value"]
    assert ew["nominal"] == [0.40, 0.35, 0.25]
    for key in ("mean", "min", "max"):
        assert len(ew[key]) == 3 and all(isinstance(v, float) for v in ew[key])
    for i in range(3):
        assert ew["min"][i] <= ew["mean"][i] <= ew["max"][i]
    assert math.isclose(sum(ew["mean"]), 1.0, abs_tol=1e-9)
    assert values["effective_weights"]["cell"].startswith("c")


# -- shared synthetic inputs for the remaining diagnostics ---------------------------------

END = "2016-12"


@functools.lru_cache(maxsize=None)
def _obs(seed=5):
    return obs_builder.build(seed, end=END)


@functools.lru_cache(maxsize=None)
def _synthetic_frame(seed=5):
    return pipeline.compute_monthly(_obs(seed), _params(), end=END)


def _smooth_x(rows):
    """Deterministic bounded pillar signals: no robust z ever reaches the clip."""
    k = np.arange(rows, dtype=float)
    return np.column_stack([0.02 * np.sin(0.37 * k), 0.02 * np.sin(0.53 * k + 1.0), 0.02 * np.cos(0.71 * k)])


def _wednesdays(period):
    days = pd.date_range(period.start_time, period.end_time, freq="D")
    return int(sum(1 for d in days if d.weekday() == 2))


# -- (e) MAD floor ------------------------------------------------------------------------


def test_mad_floor_counts_a_planted_constant_window_as_zero_and_below_the_flag():
    x = _smooth_x(130)
    x[10:, 0] = 0.01  # the last 120 rows of pillar 1 are constant: MAD 0 in every print window
    frame = _frame(x)
    out = diagnostics.mad_floor(frame, frame[["x1", "x2", "x3"]], _params(), flag_threshold=0.002)
    assert out["n_windows"] == 11
    assert out["x1"]["min_scaled_mad"] == 0.0
    assert out["x1"]["n_below"] == 11 and out["x1"]["share_below"] == 1.0
    assert out["x2"]["n_below"] == 0 and out["x2"]["min_scaled_mad"] > 0.002
    assert out["flag_threshold"] == 0.002


def test_mad_floor_uses_the_scaled_mad_and_a_strict_below_threshold():
    k = np.arange(130)
    sign = np.where(k % 2 == 0, 1.0, -1.0)
    x = np.column_stack([0.01 * sign, 0.001 * sign, 0.02 * sign])  # MAD equals the amplitude in every window
    frame = _frame(x)
    out = diagnostics.mad_floor(frame, frame[["x1", "x2", "x3"]], _params(), flag_threshold=0.002)
    assert out["x2"]["min_scaled_mad"] == pytest.approx(1.4826 * 0.001, abs=1e-12)
    assert out["x2"]["share_below"] == 1.0  # 0.0014826 < 0.002
    assert out["x1"]["min_scaled_mad"] == pytest.approx(1.4826 * 0.01, abs=1e-12)
    assert out["x1"]["share_below"] == 0.0 and out["x3"]["share_below"] == 0.0
    assert out["x2"]["min_period"] == str(frame.index[119])  # ties resolve to the first window


# -- (f) clip share -----------------------------------------------------------------------


def test_clip_share_is_zero_without_outliers_and_counts_a_planted_outlier():
    x = _smooth_x(130)
    frame = _frame(x)
    quiet = diagnostics.clip_share(frame, frame[["x1", "x2", "x3"]], _params())
    assert quiet["n_print_months"] == 11
    assert all(quiet["pillar_month_share"][p] == 0.0 for p in ("x1", "x2", "x3"))
    assert quiet["composite_month_share"] == 0.0
    assert quiet["in_window_share"]["all"] == 0.0

    x[-1, 0] = 1.0  # one huge month in the last window of pillar 1
    loud_frame = _frame(x)
    loud = diagnostics.clip_share(loud_frame, loud_frame[["x1", "x2", "x3"]], _params())
    assert loud["pillar_month_share"]["x1"] == pytest.approx(1 / 11)
    assert loud["pillar_month_share"]["x2"] == 0.0 and loud["pillar_month_share"]["x3"] == 0.0
    assert loud["in_window_share"]["x1"] == pytest.approx(1 / (11 * 120))
    assert loud["in_window_share"]["all"] == pytest.approx(1 / (3 * 11 * 120))
    assert loud["clip"] == 3.0


# -- (h) China dominance -------------------------------------------------------------------


def test_china_contributions_sum_to_the_aggregate_growth_and_level_shares_sum_to_one():
    params, obs, frame = _params(), _obs(), _synthetic_frame()
    before = copy.deepcopy(params)
    out = diagnostics.china_dominance(obs, params, end=END, frame=frame)
    assert params == before  # the real parameters are never edited
    for name, china in (("M", "cn_m2"), ("R", "cn_pboc_assets")):
        series = out["contribution_series"][name]
        g = np.asarray([np.nan if v is None else v for v in series["g"]])
        parts = np.vstack(
            [[np.nan if v is None else v for v in series["contribution"][k]] for k in series["contribution"]]
        )
        live = ~np.isnan(g)
        assert live.sum() > 100
        assert np.abs(parts[:, live].sum(axis=0) - g[live]).max() < 1e-12
        assert china in series["contribution"]
        assert out["max_abs_decomposition_error"][name] < 1e-12
        shares = out["level_share"][name]
        assert sum(v["mean"] for v in shares.values()) == pytest.approx(1.0, abs=1e-12)
        assert all(0.0 < v["min"] <= v["max"] < 1.0 for v in shares.values())
    series = out["contribution_series"]["M"]  # g(M) of the frame is the quantity decomposed
    assert series["g"][series["periods"].index("2010-06")] == pytest.approx(frame.loc["2010-06", "g.M"], abs=1e-15)


def test_headline_without_china_is_a_full_recomputation_on_a_deep_copy():
    params, obs, frame = _params(), _obs(), _synthetic_frame()
    out = diagnostics.china_dominance(obs, params, end=END, frame=frame)
    manual = copy.deepcopy(params)
    for name in ("M", "R"):
        manual["aggregates"][name]["terms"] = [
            t for t in manual["aggregates"][name]["terms"] if t["input"] not in ("cn_m2", "cn_pboc_assets")
        ]
    expected = pipeline.compute_monthly(obs, manual, end=END)
    wc = out["without_china"]
    got = dict(zip(wc["periods"], wc["score"]))
    assert len(got) == int(frame["official"].sum())
    for period, value in got.items():
        assert value == pytest.approx(expected.loc[period, "score"], abs=1e-12)
    assert wc["max_abs_difference"] > 1e-6  # China is not irrelevant on this data
    assert wc["n_common"] == len(got)
    assert 0.0 <= wc["share_in_a_different_band"] <= 1.0
    assert [t["input"] for t in params["aggregates"]["M"]["terms"]][-1] == "cn_m2"  # real parameters untouched


# -- (g) seasonality -----------------------------------------------------------------------


def test_seasonality_r2_is_one_for_a_pure_month_of_year_pattern_and_small_for_noise():
    pattern = np.array([0.05, -0.03, 0.01, 0.0, 0.02, -0.01, 0.04, 0.03, -0.02, 0.0, 0.01, -0.05])
    index = pd.period_range("2004-01", periods=240, freq="M")
    pure = pd.Series(pattern[index.month - 1], index=index)
    out = diagnostics.seasonality_r2(pure)
    assert out["r2"] == pytest.approx(1.0, abs=1e-12)
    assert out["n"] == 240
    assert out["by_month"]["01"]["mean"] == pytest.approx(0.05)
    assert out["by_month"]["02"]["n"] == 20
    assert out["by_month"]["01"]["effect"] == pytest.approx(0.05 - pattern.mean())

    noise_index = pd.period_range("1970-01", periods=600, freq="M")
    noise = pd.Series(np.random.default_rng(1).standard_normal(600), index=noise_index)
    assert diagnostics.seasonality_r2(noise)["r2"] < 0.1


def test_six_month_leg_is_the_annualised_log_change_over_the_growth_span():
    index = pd.period_range("2003-01", periods=40, freq="M")
    level = pd.Series(np.exp(0.01 * np.arange(40)), index=index)
    leg = diagnostics.six_month_leg(level, start="2004-01")
    assert str(leg.index[0]) == "2004-01" and len(leg) == 40 - 12
    assert leg.to_numpy() == pytest.approx(np.full(len(leg), 2.0 * 6 * 0.01))
    gap = level.copy()
    gap.iloc[20] = np.nan
    assert diagnostics.six_month_leg(gap, start="2004-01").isna().sum() == 2  # the gap's own month and t+6


# -- (j) steps -----------------------------------------------------------------------------


def test_growth_steps_reports_log_changes_either_side_of_a_planted_step_without_altering_values():
    index = pd.period_range("2012-01", periods=60, freq="M")
    changes = np.full(60, 0.01)
    changes[index.get_loc(pd.Period("2015-01"))] = 0.06
    level = pd.Series(np.exp(np.cumsum(changes)), index=index)
    original = level.copy()
    out = diagnostics.growth_steps(level, ["2015-01"], span=2)
    assert out["frequency"] == "monthly"
    assert [r["date"] for r in out["rows"]] == ["2014-11", "2014-12", "2015-01", "2015-02", "2015-03"]
    assert [r["step_month"] for r in out["rows"]] == [False, False, True, False, False]
    assert [r["log_change"] for r in out["rows"]] == pytest.approx([0.01, 0.01, 0.06, 0.01, 0.01])
    assert out["step_max_abs"] == pytest.approx(0.06) and out["neighbour_median_abs"] == pytest.approx(0.01)
    pd.testing.assert_series_equal(level, original)  # nothing altered


def test_growth_steps_takes_a_month_range_and_leaves_a_missing_month_missing():
    index = pd.period_range("2019-01", periods=24, freq="M")
    level = pd.Series(np.exp(0.01 * np.arange(24)), index=index)
    level.loc[pd.Period("2020-05")] = np.nan
    out = diagnostics.growth_steps(level, ["2020-04", "2020-05", "2020-06", "2020-07"], span=2)
    dates = [r["date"] for r in out["rows"]]
    assert dates[0] == "2020-02" and dates[-1] == "2020-09"
    flags = {r["date"]: r["step_month"] for r in out["rows"]}
    assert [m for m, v in flags.items() if v] == ["2020-04", "2020-05", "2020-06", "2020-07"]
    changes = {r["date"]: r["log_change"] for r in out["rows"]}
    assert changes["2020-05"] is None and changes["2020-06"] is None  # no fill, no interpolation
    assert changes["2020-07"] == pytest.approx(0.01)  # the level of 2020-06 is present again


def test_growth_steps_on_a_weekly_series_uses_dates_within_two_months_and_consecutive_observations():
    days = pd.date_range("2014-06-06", "2016-06-03", freq="7D")  # Fridays
    values = np.exp(0.002 * np.arange(len(days)))
    series = pd.Series(values, index=[d.date().isoformat() for d in days])
    out = diagnostics.growth_steps(series, ["2015-01"], span=2)
    assert out["frequency"] == "weekly"
    dates = [r["date"] for r in out["rows"]]
    assert dates[0] >= "2014-11-01" and dates[-1] <= "2015-03-31"
    assert dates == sorted(dates) and "2014-11-07" in dates and "2015-03-27" in dates
    assert all(r["log_change"] == pytest.approx(0.002) for r in out["rows"])
    assert {r["date"][:7] for r in out["rows"] if r["step_month"]} == {"2015-01"}


# -- (i) robust versus plain scale ---------------------------------------------------------


def test_robust_plain_ratio_matches_a_hand_computed_window():
    x = np.column_stack([[1.0, 2.0, 3.0, 4.0, 10.0], [1.0, 2.0, 3.0, 4.0, 5.0], [0.0, 0.0, 0.0, 0.0, 0.0]])
    frame = _frame(x)
    out = diagnostics.robust_plain_ratio(frame, frame[["x1", "x2", "x3"]], _params_with_window(5))
    # window 1: median 3, absolute deviations 2 1 0 1 7, MAD 1; population sd sqrt(10)
    assert out["ratio"]["x1"] == pytest.approx([1.4826 * 1.0 / math.sqrt(10.0)], abs=1e-12)
    assert out["ratio"]["x2"] == pytest.approx([1.4826 * 1.0 / math.sqrt(2.0)], abs=1e-12)  # sd of 1..5
    assert out["ratio"]["x3"] == [None]  # zero spread: no ratio
    assert out["n_sd_zero"]["x3"] == 1


def test_robust_plain_ratio_is_close_to_one_for_gaussian_windows():
    rng = np.random.default_rng(11)
    window = 4000
    frame = _frame(rng.standard_normal((window + 4, 3)))
    out = diagnostics.robust_plain_ratio(frame, frame[["x1", "x2", "x3"]], _params_with_window(window))
    for pillar in ("x1", "x2", "x3"):
        assert abs(out["mean"][pillar] - 1.0) < 0.05


# -- weight sensitivity ---------------------------------------------------------------------


def test_weight_sensitivity_is_the_flagged_share_of_print_months_only():
    frame = pd.DataFrame(
        {
            "official": [False, False, True, True, True, True],
            "weight_sensitive": [True, False, False, True, False, True],
        },
        index=pd.period_range("2014-01", periods=6, freq="M"),
    )
    out = diagnostics.weight_sensitivity(frame)
    assert out["n_print_months"] == 4 and out["n_flagged"] == 2 and out["share"] == 0.5
    assert out["periods_flagged"] == ["2014-04", "2014-06"]


# -- five-Wednesday months ------------------------------------------------------------------


def test_five_wednesday_effect_splits_months_by_their_wednesday_count():
    index = pd.period_range("2019-12", periods=3, freq="M")  # January 2020 has five Wednesdays, February four
    level = pd.Series(np.exp([0.0, 0.03, 0.04]), index=index)
    out = diagnostics.five_wednesday_effect(level)
    assert out["five"]["n"] == 1 and out["four"]["n"] == 1
    assert out["five"]["mean"] == pytest.approx(0.03) and out["four"]["mean"] == pytest.approx(0.01)
    assert out["five"]["sd"] is None and out["four"]["sd"] is None  # one change each: no spread


def test_five_wednesday_effect_standard_deviations_use_ddof_one_per_group():
    index = pd.period_range("2005-01", "2019-12", freq="M")
    five = np.array([_wednesdays(p) == 5 for p in index])
    rng = np.random.default_rng(2)
    changes = rng.standard_normal(len(index)) * np.where(five, 0.02, 0.002)
    level = pd.Series(np.exp(np.cumsum(changes)), index=index)
    out = diagnostics.five_wednesday_effect(level)
    live = np.arange(1, len(index))  # the first month has no change
    realised = changes[1:]
    assert out["five"]["n"] == int(five[live].sum()) and out["four"]["n"] == int((~five[live]).sum())
    assert out["five"]["n"] + out["four"]["n"] == len(index) - 1
    assert out["five"]["sd"] == pytest.approx(realised[five[live]].std(ddof=1), rel=1e-9)
    assert out["four"]["sd"] == pytest.approx(realised[~five[live]].std(ddof=1), rel=1e-9)
    assert out["sd_ratio_five_over_four"] > 5.0


# -- Japan M2 definition step -----------------------------------------------------------------

_CDS_HEADER = (
    "STATUS,200\nMESSAGEID,M181000I\nMESSAGE,Successfully completed\nDATE,2026-01-01T00:00:00.000+09:00\n"
    "PARAMETER,FORMAT,CSV\nPARAMETER,LANG,EN\nPARAMETER,DB,MD02\nPARAMETER,STARTDATE,200301\n"
    "PARAMETER,ENDDATE,200304\nPARAMETER,STARTPOSITION,\nNEXTPOSITION,\n"
    "SERIES_CODE,NAME_OF_TIME_SERIES,UNIT,FREQUENCY,CATEGORY,LAST_UPDATE,SURVEY_DATES,VALUES\n"
)


def _cds_csv(values):
    rows = "".join(
        f"MAMS3ANM2C,toy M2+CDs,100 million yen,MONTHLY,Money Stock,20171229,2003{m:02d},{v}\n"
        for m, v in zip((1, 2, 3, 4), values)
    )
    return _CDS_HEADER + rows


def test_japan_m2_step_ratio_and_its_effect_on_g_of_m_follow_the_definition_arithmetic():
    params, obs, frame = _params(), _obs(), _synthetic_frame()
    before = obs.copy()
    jp_04 = float(frame.loc["2003-04", "agg.jp_m2"])
    cds_04 = round(jp_04 * 1.00424)
    csv_text = _cds_csv([6756623, 6714952, 6740837, cds_04])
    out = diagnostics.japan_m2_step(obs, params, cds_csv=csv_text, end=END, frame=frame)
    pd.testing.assert_frame_equal(obs, before)  # the observations are never edited
    ratio = cds_04 / jp_04
    assert out["ratio_2003_04"] == pytest.approx(ratio, rel=1e-12)
    assert out["m2_cds_2003_04"] == cds_04 and out["m2_2003_04"] == jp_04
    k_jpy = params["fx"]["k"]["JPY"]["value"]
    scale = params["inputs"]["jp_m2"]["scale"]
    scale_first = 1.4826 * float(frame.loc["2014-01", "mad2"])
    assert out["pillar2_scale_first_print"] == pytest.approx(scale_first, rel=1e-12)
    assert [r["month"] for r in out["months"]] == ["2004-01", "2004-02", "2004-03"]
    for row in out["months"]:
        period = pd.Period(row["month"], freq="M")
        earlier = period - 12
        share = float(frame.loc[earlier, "agg.jp_m2"]) * scale * k_jpy / float(frame.loc[earlier, "M"])
        expected = 0.5 * math.log(1.0 - share * (1.0 - 1.0 / ratio))  # only the 12-month leg reaches 2003-01..03
        assert row["effect_on_g_m"] == pytest.approx(expected, rel=1e-9, abs=1e-12)
        assert row["effect_on_g_m"] < 0.0
        assert row["effect_over_pillar2_scale"] == pytest.approx(expected / scale_first, rel=1e-9)
        assert row["g_m_frozen"] == pytest.approx(frame.loc[period, "g.M"], abs=1e-15)
    assert out["headline"]["max_abs_difference"] >= 0.0


def test_japan_m2_ratio_on_the_recorded_values_is_the_one_in_the_research_notes():
    root = Path(__file__).resolve().parents[3]
    text = (root / "tests" / "fixtures" / "boj" / "data_md02_m2cds_start.csv").read_text(encoding="utf-8")
    m2_04 = dict(read_series("jp_m2", directory=str(root / "research" / "phase1" / "inputs")))["2003-04"]
    rows = diagnostics.parse_cds(text)
    assert rows["2003-04"] == "6795761" and m2_04 == "6767067"
    assert float(rows["2003-04"]) / float(m2_04) == pytest.approx(1.00424, abs=5e-6)


# -- legacy dollar-index level check ------------------------------------------------------------


def _repo_with(tmp_path, files):
    for rel, text in files.items():
        path = tmp_path / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    return tmp_path


def test_legacy_level_check_is_not_run_when_no_sentence_pairs_a_level_with_a_date(tmp_path):
    repo = _repo_with(
        tmp_path,
        {
            "docs/a.md": "A dollar index of 103.41 turn into pillar scores. The date was 2026-10-31 in another sentence.\n",
            ".planning/research/b.md": "The transcript's 101.88 was reported for October 2026, a month only.\n",
            "BUILD_BRIEF.md": "Nothing here.\n",
        },
    )
    out = diagnostics.legacy_level_check(repo)
    assert out["status"] == "not run"
    assert "date" in out["reason"]
    assert out["levels"] == [101.88, 103.41]
    assert sorted(out["files_naming_a_level_without_a_date"]) == [".planning/research/b.md", "docs/a.md"]


def test_legacy_level_check_compares_when_a_sentence_pairs_a_level_with_a_date(tmp_path):
    obs, params = _obs(), _params()
    daily = stages._daily_dollar_index(obs, params, "h10")
    day = str(daily.index[1000])
    repo = _repo_with(tmp_path, {"docs/c.md": f"On {day} the legacy transcript gave 103.41 for the dollar index.\n"})
    out = diagnostics.legacy_level_check(repo, obs=obs, params=params, rulebook_constant=50.0)
    assert out["status"] == "run"
    (row,) = out["comparisons"]
    assert row["date"] == day and row["legacy_level"] == 103.41 and row["file"] == "docs/c.md"
    assert row["synthetic_dollar_index_x_constant"] == pytest.approx(float(daily[day]) * 50.0, rel=1e-12)
    assert row["difference"] == pytest.approx(row["synthetic_dollar_index_x_constant"] - 103.41, rel=1e-12)
    assert "not relied on" in out["note"]


def test_legacy_level_check_parses_written_out_dates_and_reports_a_missing_observation(tmp_path):
    repo = _repo_with(tmp_path, {"docs/d.md": "On October 31, 2025 the transcript quoted 101.88.\n"})
    out = diagnostics.legacy_level_check(repo, obs=_obs(), params=_params(), rulebook_constant=50.0)
    assert out["status"] == "run"
    assert out["comparisons"][0]["date"] == "2025-10-31"
    assert out["comparisons"][0]["synthetic_dollar_index_x_constant"] is None  # no observation on that date


# -- coverage of the pre-registered list by the executed notebook (plan 02-12, task 3) ----------

REPO = Path(__file__).resolve().parents[3]
NOTEBOOK = REPO / "research" / "phase1" / "notebooks" / "03_diagnostics.ipynb"
CELLS = REPO / "research" / "phase1" / "notebooks" / "03_diagnostics.cells.py"
POINTERS = {"distortion_2020": "01_history", "sanity_episodes": "01_history", "mode_errors": "04_modes"}


def _results():
    return json.loads(RESULTS.read_text(encoding="utf-8"))["values"]


def _prereg_diagnostics():
    import tomllib

    return tomllib.loads((REPO / "research" / "phase1" / "preregistered.toml").read_text(encoding="utf-8"))["diagnostics"]


def _notebook_cells():
    return json.loads(NOTEBOOK.read_text(encoding="utf-8"))["cells"]


def _source(cell):
    source = cell["source"]
    return "".join(source) if isinstance(source, list) else source


def test_the_results_file_has_a_value_for_every_pre_registered_diagnostic_or_a_pointer():
    values = _results()
    names = list(_prereg_diagnostics())
    assert sorted(names) == sorted(
        [
            "mad_floor", "clip_share", "effective_weights", "distortion_2020", "china_dominance", "seasonality",
            "steps", "robust_plain_ratio", "mode_errors", "weight_sensitivity", "legacy_level_check",
            "sanity_episodes", "five_wednesday_effect", "japan_m2_step",
        ]
    ), "the pre-registered [diagnostics.*] list changed; extend the notebook"
    missing = [n for n in names if n not in values]
    assert missing == []
    for name in names:
        value = values[name]["value"]
        if name in POINTERS:
            assert value["pointer"] == POINTERS[name] and value["reported_here"] is False
        else:
            assert "pointer" not in value
    legacy = values["legacy_level_check"]["value"]
    assert legacy["status"] in ("run", "not run")
    if legacy["status"] == "not run":
        assert legacy["reason"] and legacy["levels"] == _prereg_diagnostics()["legacy_level_check"]["legacy_levels"]
    for name in ("china_dominance", "seasonality", "steps", "japan_m2_step", "five_wednesday_effect"):
        assert values[name]["value"]


def test_the_steps_entry_covers_the_pre_registered_months_and_quotes_the_recorded_definition_notes():
    spre = _prereg_diagnostics()["steps"]
    steps = _results()["steps"]["value"]
    assert steps["adjustment_applied"] is False
    for series in ("ea_m2_monthly", "ea_eurosystem_assets_weekly"):
        assert list(steps["euro_area"][series]) == spre["euro_area"]
    assert steps["euro_area"]["ea_eurosystem_assets_weekly"]["2015-01"]["frequency"] == "weekly"
    assert steps["us_m2"]["months"] == ["2020-04", "2020-05", "2020-06", "2020-07"]
    assert steps["china_m2"]["months"] == spre["china_m2"] and list(steps["china_m2"]["result"]) == spre["china_m2"]
    assert steps["pboc_assets"]["months"] == spre["pboc_assets"]
    assert list(steps["pboc_assets"]["result"]) == spre["pboc_assets"]
    census = json.loads((REPO / "research/phase1/inputs/census_pboc.json").read_text(encoding="utf-8"))
    recorded = census["definition_checks"]["notes_by_topic"]
    for block, topics in (
        ("china_m2", ["housing_fund_deposits_2011_10", "money_market_funds_2018_01"]),
        ("pboc_assets", ["net_basis_2017", "sdr_allocation_2021_08"]),
    ):
        quoted = {n["topic"]: n for n in steps[block]["definition_notes"]}
        assert sorted(quoted) == sorted(topics)
        for topic in topics:
            assert quoted[topic]["note_as_recorded"] == recorded[topic]["first_match"]["note"]
            assert quoted[topic]["reading_is"].startswith("the executor's reading")
    rows = steps["us_m2"]["result"]["rows"]
    assert [r["date"] for r in rows if r["step_month"]] == steps["us_m2"]["months"]


def test_every_recorded_cell_id_is_the_code_cell_that_records_it():
    import re

    import nbrun

    sources_text = (REPO / "research" / "phase1" / "sources_and_modifications.md").read_text(encoding="utf-8")
    parsed = nbrun.cells_from_percent(CELLS.read_text(encoding="utf-8"), sources_text=sources_text)
    ids = {f"c{i:02d}": kind for i, (kind, _text) in enumerate(parsed)}
    recorded = {}
    for i, (kind, text) in enumerate(parsed):
        cell_id = f"c{i:02d}"
        if kind == "code":
            for cited in re.findall(r'"(c\d\d)"', text):
                assert cited == cell_id, f"{cell_id} cites {cited}"
            for match in re.finditer(r'res\.record\(\s*(?:"([a-z0-9_]+)"|key)', text):
                if match[1]:
                    recorded[match[1]] = cell_id
        else:
            for cited in re.findall(r"cell (c\d\d)", text):
                assert ids[cited] == "code", f"{cell_id} cites {cited}, which is not a code cell"
                assert int(cited[1:]) == i + 1, f"{cell_id} cites {cited}, which is not the next cell"
    values = _results()
    for name, cell_id in recorded.items():
        assert values[name]["cell"] == cell_id, name
    assert all(values[name]["cell"] in ids for name in values)
    assert {n for n in values if n not in recorded} == set(POINTERS)  # the pointer keys are recorded in a loop


def test_the_executed_notebook_matches_its_cells_file_and_follows_the_text_rules():
    import nbrun

    sources_text = (REPO / "research" / "phase1" / "sources_and_modifications.md").read_text(encoding="utf-8")
    parsed = nbrun.cells_from_percent(CELLS.read_text(encoding="utf-8"), sources_text=sources_text)
    cells = _notebook_cells()
    assert [(c["cell_type"], _source(c)) for c in cells] == parsed  # the notebook is the cells file, executed
    code = [c for c in cells if c["cell_type"] == "code"]
    assert all(c["execution_count"] is not None for c in code)
    assert "nbrun.print_hashes()" in _source(code[0])  # D-14: the first code cell
    assert any(_source(c) == sources_text for c in cells if c["cell_type"] == "markdown")  # D-03
    text = "\n".join(_source(c) for c in cells if c["cell_type"] == "markdown")
    assert "current vintage" in text and "synthetic dollar index" in text
    for phrase in ("was applied", "is applied to the index", "applied as a floor", "we recommend", "recommended change"):
        assert phrase not in text, phrase
    assert "reporting flag" in text and "not a floor" in text  # a threshold is a reporting flag (D-05)
    assert "Finding: cell c" in text


def test_recorded_numbers_agree_with_a_fresh_run_on_the_recorded_inputs():
    from liqio.inputs import load_observations

    params, obs = _params(), load_observations()
    end = pipeline.last_complete_month(obs, params)
    frame = pipeline.compute_monthly(obs, params, end=end)
    x = frame[["x1", "x2", "x3"]]
    values = _results()
    assert values["run_context"]["value"]["history_end"] == end
    assert values["run_context"]["value"]["n_official_prints"] == int(frame["official"].sum())
    fresh = diagnostics.effective_weights(frame, x, params)
    assert values["effective_weights"]["value"]["mean"] == pytest.approx(fresh["mean"], abs=1e-12)
    clip = diagnostics.clip_share(frame, x, params)
    assert values["clip_share"]["value"]["composite_month_count"] == clip["composite_month_count"]
    ws = diagnostics.weight_sensitivity(frame)
    assert values["weight_sensitivity"]["value"]["n_flagged"] == ws["n_flagged"]
