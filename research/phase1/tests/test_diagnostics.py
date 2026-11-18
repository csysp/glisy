"""The pre-registered diagnostics of plan 02-12, each pinned on synthetic data (RESEARCH pitfall 13).

The frozen goldens cover the frozen pipeline only; the diagnostics run variants of it (windows
rebuilt from pillar signals, a headline without China, a Japan M2 counterfactual), so each
function is tested here on data whose answer is known. Research tooling, not the ``gli``
package (K36).
"""

from __future__ import annotations

import copy
import datetime as dt
import functools
import json
from pathlib import Path

import numpy as np
import pandas as pd

import diagnostics
import obs_builder
from liqindex import pipeline, stages
from liqio.methodology_file import load_methodology

REPO = Path(__file__).resolve().parents[3]
RESULTS = REPO / "research" / "phase1" / "results" / "03_diagnostics.json"
K = 1.4826
END = "2016-12"


@functools.lru_cache(maxsize=None)
def _params():
    params, _digest = load_methodology()
    return params


def _signals(columns, start="2004-01"):
    """A frame of pillar signals ``x1..x3`` on a monthly PeriodIndex from three columns."""
    columns = np.asarray(columns, dtype=float)
    index = pd.period_range(start=start, periods=columns.shape[0], freq="M")
    return pd.DataFrame(columns, index=index, columns=["x1", "x2", "x3"])


# -- effective weights (Task 1) ---------------------------------------------------


def test_independent_equal_variance_columns_give_squared_weight_shares():
    rng = np.random.default_rng(7)
    x = _signals(rng.normal(0.0, 1.0, size=(700, 3)))
    params = _params()
    result = diagnostics.effective_weights(None, x, params)
    w = np.asarray(params["weights"]["base"])
    expected = w**2 / (w**2).sum()
    assert result["n_windows"] == 700 - 120 + 1
    assert np.allclose(result["mean"], expected, atol=0.05), (result["mean"], expected)
    sums = np.array([sum(row) for row in result["by_month"].values()])
    assert np.abs(sums - 1.0).max() < 1e-12
    assert result["max_abs_sum_minus_one"] < 1e-12
    assert result["nominal"] == list(params["weights"]["base"])


def test_a_pillar_with_zero_z_has_zero_share_and_the_others_sum_to_one():
    rng = np.random.default_rng(11)
    columns = rng.normal(0.0, 1.0, size=(400, 3))
    columns[:, 2] = 0.0  # MAD zero in every window, so z3 is identically zero
    result = diagnostics.effective_weights(None, _signals(columns), _params())
    rows = np.array(list(result["by_month"].values()))
    assert (rows[:, 2] == 0.0).all()
    assert np.abs(rows[:, 0] + rows[:, 1] - 1.0).max() < 1e-12
    assert result["min"][2] == 0.0 and result["max"][2] == 0.0


def test_only_official_windows_are_used_when_a_frame_is_given():
    rng = np.random.default_rng(3)
    x = _signals(rng.normal(0.0, 1.0, size=(200, 3)))
    official = np.zeros(len(x), dtype=bool)
    official[150:] = True
    frame = pd.DataFrame({"official": official}, index=x.index)
    result = diagnostics.effective_weights(frame, x, _params())
    assert result["n_windows"] == 50
    assert list(result["by_month"])[0] == str(x.index[150])


def test_the_results_file_holds_effective_weights_with_mean_min_max_and_nominal():
    """The executed notebook 03_diagnostics recorded the effective weights (D-18)."""
    doc = json.loads(RESULTS.read_text(encoding="utf-8"))
    entry = doc["values"]["effective_weights"]["value"]
    assert entry["nominal"] == [0.4, 0.35, 0.25]
    for key in ("mean", "min", "max"):
        assert len(entry[key]) == 3 and all(isinstance(v, float) for v in entry[key])
    assert entry["n_windows"] > 100
    assert doc["vintage"] == "current vintage"


# -- the remaining diagnostics (Task 2) -------------------------------------------


@functools.lru_cache(maxsize=None)
def _obs(seed=5):
    return obs_builder.build(seed)


@functools.lru_cache(maxsize=None)
def _frame(seed=5):
    return pipeline.compute_monthly(_obs(seed), _params(), end=END)


def _window_scales(columns, window=120):
    """1.4826 * MAD per pillar for every window of ``columns``, by plain loops (reference)."""
    out = []
    for end in range(window, columns.shape[0] + 1):
        block = columns[end - window : end]
        row = []
        for i in range(3):
            med = np.median(block[:, i])
            row.append(K * np.median(np.abs(block[:, i] - med)))
        out.append(row)
    return np.array(out)


# mad_floor


def test_mad_floor_returns_the_smallest_scaled_mad_and_counts_a_planted_constant_window():
    rng = np.random.default_rng(21)
    columns = rng.normal(0.0, 0.02, size=(300, 3))
    columns[170:, 1] = 0.01  # the last 130 rows of pillar 2 are constant
    result = diagnostics.mad_floor(None, _signals(columns), _params(), threshold=0.002)
    reference = _window_scales(columns)
    assert result["n_windows"] == len(reference)
    assert np.allclose(result["min"], reference.min(axis=0), rtol=0, atol=1e-15)
    assert result["min"][1] == 0.0
    assert np.allclose(result["share_below"], (reference < 0.002).mean(axis=0))
    assert result["share_below"][1] > 0.0 and result["zero_mad_windows"][1] >= 11
    assert result["threshold"] == 0.002


# clip_share


def test_clip_share_counts_a_planted_outlier_at_both_levels():
    rng = np.random.default_rng(22)
    columns = rng.normal(0.0, 0.02, size=(300, 3))
    columns[-1, 0] = 5.0  # far outside every window that contains it
    result = diagnostics.clip_share(None, _signals(columns), _params())
    n = result["n_windows"]
    assert n == 300 - 120 + 1
    assert result["z_t_share"][0] >= 1.0 / n  # the last window clips z1(t)
    clipped = np.zeros(3)  # reference: clipped in-window z over every window, plain loops
    for end in range(120, 301):
        block = columns[end - 120 : end]
        for i in range(3):
            med = np.median(block[:, i])
            mad = np.median(np.abs(block[:, i] - med))
            clipped[i] += (np.abs((block[:, i] - med) / (K * mad)) >= 3.0).sum()
    assert np.allclose(result["window_z_share"], clipped / (n * 120))
    assert result["window_z_share"][0] > 0.0
    assert 0.0 <= result["Z_share"] <= 1.0


# china dominance


def test_china_contributions_sum_to_the_aggregate_growth_and_level_shares_sum_to_one():
    params = _params()
    before = copy.deepcopy(params["aggregates"])
    result = diagnostics.china_dominance(_obs(), params, end=END)
    frame = _frame()
    for name, regions in (("M", 4), ("R", 3)):
        block = result[name]
        assert block["contribution"].shape[1] == regions
        g = frame[f"g.{name}"]
        have = g.notna()
        assert have.sum() > 100
        assert (block["contribution"].sum(axis=1)[have] - g[have]).abs().max() < 1e-12
        assert (block["level_share"].sum(axis=1).dropna() - 1.0).abs().max() < 1e-12
        assert block["simple_contribution"].shape == block["contribution"].shape
    assert "cn_m2" in result["M"]["contribution"].columns
    assert "cn_pboc_assets" in result["R"]["contribution"].columns
    assert params["aggregates"] == before, "the caller's parameters must not be changed"


def test_the_headline_without_china_is_rebuilt_from_levels_without_the_china_terms():
    params = _params()
    result = diagnostics.china_dominance(_obs(), params, end=END)
    frame, nc = _frame(), result["without_china"]
    monthly = stages.aggregate_inputs(_obs(), params, end=END)
    k = params["fx"]["k"]["CNY"]["value"]
    china_m2 = params["inputs"]["cn_m2"]["scale"] * monthly["cn_m2"] * k
    china_assets = params["inputs"]["cn_pboc_assets"]["scale"] * monthly["cn_pboc_assets"] * k
    m_have, r_have = frame["M"].dropna().index, frame["R"].dropna().index
    assert np.allclose((frame["M"] - nc["M"]).loc[m_have], china_m2.loc[m_have], rtol=1e-12)
    assert np.allclose((frame["R"] - nc["R"]).loc[r_have], china_assets.loc[r_have], rtol=1e-12)
    scored = frame["score"].notna()
    assert scored.sum() > 20 and nc["score"].notna().sum() == scored.sum()
    assert (frame.loc[scored, "score"] - nc.loc[scored, "score"]).abs().max() > 0.0
    assert {"score", "band", "official", "x1", "x2"} <= set(nc.columns)


# seasonality


def test_seasonality_r2_is_one_for_a_pure_month_of_year_pattern_and_near_zero_for_noise():
    index = pd.period_range("2004-01", periods=144, freq="M")
    pattern = pd.Series([0.01 * (p.month**2 % 7) for p in index], index=index)
    assert abs(diagnostics.seasonality_r2(pattern)["r2"] - 1.0) < 1e-12
    noise = pd.Series(np.random.default_rng(5).normal(size=600), index=pd.period_range("1970-01", periods=600, freq="M"))
    assert diagnostics.seasonality_r2(noise)["r2"] < 0.05


def test_seasonality_lists_january_and_february_effects_separately():
    index = pd.period_range("2004-01", periods=144, freq="M")
    values = np.random.default_rng(6).normal(0.0, 0.01, size=144) + np.array([0.05 if p.month == 1 else 0.0 for p in index])
    series = pd.Series(values, index=index)
    result = diagnostics.seasonality_r2(series)
    overall = series.mean()
    jan = series[[p.month == 1 for p in index]].mean()
    feb = series[[p.month == 2 for p in index]].mean()
    assert abs(result["january"]["effect"] - (jan - overall)) < 1e-12
    assert abs(result["february"]["effect"] - (feb - overall)) < 1e-12
    assert result["january"]["effect"] > 0.03
    assert result["n"] == 144


def test_the_six_month_leg_is_twice_the_log_ratio_over_six_calendar_months():
    index = pd.period_range("2003-01", periods=40, freq="M")
    levels = pd.Series(np.exp(0.01 * np.arange(40)), index=index)
    leg = diagnostics.m2_six_month_leg(levels, start="2004-01")
    assert leg.index[0] == pd.Period("2004-01", freq="M") and len(leg) == 28
    assert np.allclose(leg.to_numpy(), 0.12, atol=1e-12)


# growth steps


def test_growth_steps_returns_changes_two_months_either_side_and_marks_the_step_month():
    index = pd.period_range("2014-01", periods=24, freq="M")
    log_level = np.cumsum(np.full(24, 0.001))
    log_level[12:] += np.log(1.10)  # a ten percent step at 2015-01
    series = pd.Series(np.exp(log_level), index=index)
    before = series.copy()
    result = diagnostics.growth_steps(series, ["2015-01"], span=2)
    pd.testing.assert_series_equal(series, before)  # no value is altered
    entry = result["steps"][0]
    assert [row["month"] for row in entry["rows"]] == ["2014-11", "2014-12", "2015-01", "2015-02", "2015-03"]
    assert [row["is_step"] for row in entry["rows"]] == [False, False, True, False, False]
    assert abs(entry["rows"][2]["log_change"] - (0.001 + np.log(1.10))) < 1e-12
    assert abs(entry["rows"][1]["log_change"] - 0.001) < 1e-12
    assert entry["step_log_change"] == entry["rows"][2]["log_change"]
    assert result["n_changes"] == 23


def test_growth_steps_marks_a_month_with_no_previous_month_as_missing_and_handles_weekly_dates():
    index = pd.period_range("2014-01", periods=6, freq="M")
    series = pd.Series(np.exp(np.arange(6) * 0.01), index=index)
    first = diagnostics.growth_steps(series, ["2014-01"], span=2)["steps"][0]
    assert first["rows"][0]["month"] == "2014-01" and first["rows"][0]["log_change"] is None
    days = list(pd.date_range("2022-09-02", "2023-04-28", freq="7D"))  # Fridays
    values = np.exp(np.cumsum(np.full(len(days), 0.001)))
    values[[i for i, d in enumerate(days) if d >= pd.Timestamp("2023-01-06")]] *= 1.05
    weekly = pd.Series(values, index=[d.date().isoformat() for d in days])
    entry = diagnostics.growth_steps(weekly, ["2023-01"], span=2)["steps"][0]
    dates = [row["date"] for row in entry["rows"]]
    assert dates[0] >= "2022-11-01" and dates[-1] <= "2023-03-31"
    flagged = [row for row in entry["rows"] if row["is_step"]]
    assert flagged and all(row["date"].startswith("2023-01") for row in flagged)
    assert abs(entry["step_log_change"] - (0.001 + np.log(1.05))) < 1e-9


# robust-to-plain ratio


def test_robust_plain_ratio_is_near_one_for_gaussian_data_and_matches_a_hand_window():
    columns = np.random.default_rng(31).normal(0.0, 0.03, size=(3000, 3))
    result = diagnostics.robust_plain_ratio(None, _signals(columns), _params())
    assert np.allclose(result["mean"], 1.0, atol=0.05), result["mean"]
    first = columns[:120]
    manual = K * np.median(np.abs(first - np.median(first, axis=0)), axis=0) / first.std(axis=0, ddof=0)
    assert np.allclose(result["by_month"][str(pd.Period("2004-01", freq="M") + 119)], manual, rtol=1e-12)
    heavy = columns.copy()
    heavy[::7, 0] *= 8.0  # fat tails inflate the plain sd, not the MAD
    assert diagnostics.robust_plain_ratio(None, _signals(heavy), _params())["mean"][0] < 0.8


# weight sensitivity


def test_weight_sensitivity_is_the_share_of_print_months_flagged():
    index = pd.period_range("2013-12", periods=5, freq="M")
    frame = pd.DataFrame(
        {"official": [False, True, True, True, True], "weight_sensitive": [True, False, True, False, True]},
        index=index,
    )
    result = diagnostics.weight_sensitivity(frame)
    assert result["n_print"] == 4 and result["n_flagged"] == 2
    assert result["share"] == 0.5
    assert result["flagged_months"] == ["2014-02", "2014-04"]


# five-Wednesday effect


def _wednesdays(year, month):
    day, count = dt.date(year, month, 1), 0
    while day.month == month:
        count += day.weekday() == 2
        day += dt.timedelta(days=1)
    return count


def test_five_wednesday_effect_splits_month_to_month_changes_by_wednesday_count():
    index = pd.period_range("2010-01", periods=120, freq="M")
    counts = np.array([_wednesdays(p.year, p.month) for p in index])
    changes = np.random.default_rng(41).normal(0.0, 1.0, size=120) * np.where(counts == 5, 0.05, 0.01)
    changes[0] = 0.0
    levels = pd.Series(np.exp(np.cumsum(changes)), index=index)
    result = diagnostics.five_wednesday_effect(levels)
    use, delta = counts[1:], changes[1:]
    assert result["four"]["n"] == int((use == 4).sum()) and result["five"]["n"] == int((use == 5).sum())
    assert abs(result["four"]["sd"] - np.std(delta[use == 4], ddof=1)) < 1e-9
    assert abs(result["five"]["sd"] - np.std(delta[use == 5], ddof=1)) < 1e-9
    assert result["five"]["sd"] > 2.0 * result["four"]["sd"]
    assert diagnostics.wednesdays_in_month(pd.Period("2026-07", freq="M")) == _wednesdays(2026, 7)


# Japan M2 definition step


def test_japan_step_effect_is_confined_to_2004_01_to_2004_03_and_matches_a_hand_computation():
    params, obs, frame = _params(), _obs(9), _frame(9)
    jp = obs[(obs["series_id"] == "jp_m2") & (obs["obs_date"] == "2003-04")]["value"].iloc[0]
    result = diagnostics.japan_m2_step(obs, params, frame, end=END, m2cds_2003_04=jp * 1.005)
    ratio = 1.0 / 1.005
    assert abs(result["ratio"] - ratio) < 1e-12
    assert set(result["effect_gM"]) == {"2004-01", "2004-02", "2004-03"}
    monthly = stages.aggregate_inputs(obs, params, end=END)  # hand computation at 2004-01: lag-12 leg reaches 2003-01
    k = {c: params["fx"]["k"][c]["value"] for c in ("EUR", "JPY", "CNY")}
    scale = {name: spec["scale"] for name, spec in params["inputs"].items()}

    def level(month, jp_factor):
        row = monthly.loc[pd.Period(month, freq="M")]
        return (
            scale["us_m2"] * row["us_m2"]
            + scale["ea_m2"] * row["ea_m2"] * k["EUR"]
            + scale["jp_m2"] * row["jp_m2"] * k["JPY"] * jp_factor
            + scale["cn_m2"] * row["cn_m2"] * k["CNY"]
        )

    expected = 0.5 * (
        np.log(level("2004-01", 1.0) / level("2003-01", 1.0)) - np.log(level("2004-01", 1.0) / level("2003-01", ratio))
    )
    assert abs(result["effect_gM"]["2004-01"] - expected) < 1e-12
    first_scale = K * frame.loc[pd.Period("2014-01", freq="M"), "mad2"]
    assert result["scale"]["2014-01"] == first_scale
    for month in ("2004-01", "2004-02", "2004-03"):
        assert result["effect_over_scale"]["2014-01"][month] == result["effect_gM"][month] / first_scale
    assert result["outside_effect_max_abs"] < 1e-15
    same = diagnostics.japan_m2_step(obs, params, frame, end=END, m2cds_2003_04=jp)
    assert abs(same["ratio"] - 1.0) < 1e-12 and max(abs(v) for v in same["effect_gM"].values()) < 1e-15


def test_the_two_boj_definitions_are_read_from_the_inputs_and_the_phase_0_fixture():
    fixture = REPO / "tests" / "fixtures" / "boj" / "data_md02_m2cds_start.csv"
    values = diagnostics.read_m2cds_fixture(fixture)
    assert values["2003-04"] == 6795761.0 and values["2003-01"] == 6756623.0
    from liqio import inputs as inputs_io

    assert float(dict(inputs_io.read_series("jp_m2"))["2003-04"]) == 6767067.0


# legacy level check


def _tree(tmp_path, files):
    for rel, text in files.items():
        path = tmp_path / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    return tmp_path


def test_legacy_check_is_not_run_when_no_file_pairs_a_level_with_a_date(tmp_path):
    _tree(
        tmp_path,
        {
            "docs/a.md": "A dollar index of 103.41 turned up in the transcript. Nothing says when.\n",
            "BUILD_BRIEF.md": "It was 2025. Separately the transcript has 101.88 somewhere.\n",
            ".planning/research/p.md": "Reproduce 101.88 and 103.41 within a few tenths.\n",
        },
    )
    result = diagnostics.legacy_level_check(tmp_path)
    assert result["status"] == "not run"
    assert "date" in result["reason"]
    assert result["levels"] == [101.88, 103.41]


def test_legacy_check_computes_the_synthetic_index_when_a_sentence_gives_a_date(tmp_path):
    params, obs = _params(), _obs(5)
    daily = stages._daily_dollar_index(obs, params, "h10")
    day = daily.index[400]
    _tree(
        tmp_path,
        {
            "docs/GLI-design-report.md": "The service computes 50.14348112 × EURUSD^−0.576 × USDJPY^0.136.\n",
            "docs/notes.md": f"On {day} the transcript printed 101.88 for the index. Later text has no level.\n",
        },
    )
    result = diagnostics.legacy_level_check(tmp_path, obs=obs, params=params)
    assert result["status"] == "run"
    entry = result["comparisons"][0]
    assert entry["date"] == day and entry["legacy_level"] == 101.88
    assert abs(entry["synthetic_level"] - 50.14348112 * daily.loc[day]) < 1e-9
    assert entry["not_relied_on"] is True
    assert "rulebook constant" in result["note"]


# -- the executed notebook and the coverage of the pre-registered list (Task 3) ---------

import hashlib  # noqa: E402
import re  # noqa: E402
import tomllib  # noqa: E402

import pytest  # noqa: E402

NOTEBOOK = REPO / "research" / "phase1" / "notebooks" / "03_diagnostics.ipynb"
CELLS = REPO / "research" / "phase1" / "notebooks" / "03_diagnostics.cells.py"
PREREGISTERED = REPO / "research" / "phase1" / "preregistered.toml"
POINTERS = {"distortion_2020": "01_history", "sanity_episodes": "01_history", "mode_errors": "04_modes"}


def _prereg():
    return tomllib.loads(PREREGISTERED.read_text(encoding="utf-8"))["diagnostics"]


def _values():
    return json.loads(RESULTS.read_text(encoding="utf-8"))["values"]


def _notebook():
    return json.loads(NOTEBOOK.read_text(encoding="utf-8"))


def _source(cell):
    text = cell["source"]
    return "".join(text) if isinstance(text, list) else text


def test_every_preregistered_diagnostic_is_reported_or_points_to_its_notebook():
    values = _values()
    names = list(_prereg())
    assert len(names) == 14
    for name in names:
        assert name in values, f"{name} is neither reported nor pointed to"
    for name, notebook in POINTERS.items():
        assert values[name]["value"]["reported_in"] == notebook
        assert values[name]["value"]["results_file"] == f"research/phase1/results/{notebook}.json"
    for name in set(names) - set(POINTERS):
        assert values[name]["value"], name


def test_the_steps_entry_covers_the_four_families_and_quotes_the_census_definition_notes():
    steps = _values()["steps"]["value"]
    assert set(steps) == {"euro_area", "us_m2", "china_m2", "pboc_assets"}
    prereg = _prereg()["steps"]
    euro = steps["euro_area"]
    assert [e["month"] for e in euro["ea_m2_monthly"]["steps"]] == prereg["euro_area"]
    assert [e["month"] for e in euro["ea_eurosystem_assets_weekly"]["steps"]] == prereg["euro_area"]
    assert steps["us_m2"]["months"] == ["2020-04", "2020-05", "2020-06", "2020-07"]
    assert [e["month"] for e in steps["china_m2"]["series"]["steps"]] == prereg["china_m2"]
    assert [e["month"] for e in steps["pboc_assets"]["series"]["steps"]] == prereg["pboc_assets"]
    census = json.loads((REPO / "research/phase1/inputs/census_pboc.json").read_text(encoding="utf-8"))
    topics = census["definition_checks"]["notes_by_topic"]
    for key, topic in (
        ("china_m2", "housing_fund_deposits_2011_10"),
        ("china_m2", "money_market_funds_2018_01"),
        ("pboc_assets", "net_basis_2017"),
        ("pboc_assets", "sdr_allocation_2021_08"),
    ):
        assert topics[topic]["first_match"] in steps[key]["definition_notes"].values()
    for family in (euro["ea_m2_monthly"], steps["china_m2"]["series"]):
        assert family["adjustment"] == "none"


def test_thresholds_come_from_the_preregistered_file_and_nothing_is_applied_to_the_index():
    values = _values()
    assert values["mad_floor"]["value"]["threshold"] == _prereg()["mad_floor"]["flag_threshold"] == 0.002
    assert values["effective_weights"]["value"]["nominal"] == _prereg()["effective_weights"]["nominal"]
    doc = json.loads(RESULTS.read_text(encoding="utf-8"))
    assert doc["preregistered_sha256"] == hashlib.sha256(PREREGISTERED.read_bytes()).hexdigest()
    methodology = REPO / "methodology" / "gli-v1.0.toml"
    assert doc["methodology_sha256"] == hashlib.sha256(methodology.read_bytes()).hexdigest()
    nb = _notebook()
    code = [_source(c) for c in nb["cells"] if c["cell_type"] == "code"]
    assert all(not re.search(r"\bparams\[[^\]]*\]\s*=[^=]", s) for s in code), "a cell writes into the parameters"
    purpose = _source(nb["cells"][0])
    assert "reported, not applied" in purpose and "(D-05)" in purpose


def test_the_notebook_was_executed_opens_with_the_hashes_and_carries_the_sources_and_vintage():
    nb = _notebook()
    code = [c for c in nb["cells"] if c["cell_type"] == "code"]
    assert "nbrun.print_hashes()" in _source(code[0])
    assert all(c["execution_count"] is not None for c in code)
    assert not [o for c in code for o in c["outputs"] if o["output_type"] == "error"]
    assert _source(code[0]) == "import nbrun\n\nnbrun.print_hashes()"
    sources = (REPO / "research/phase1/sources_and_modifications.md").read_text(encoding="utf-8")
    assert any(c["cell_type"] == "markdown" and _source(c) == sources for c in nb["cells"])
    assert json.loads(RESULTS.read_text(encoding="utf-8"))["vintage"] == "current vintage"


def test_every_recorded_value_names_the_code_cell_that_recorded_it():
    nb = _notebook()
    code = {c["id"]: _source(c) for c in nb["cells"] if c["cell_type"] == "code"}
    for key, entry in _values().items():
        assert entry["cell"] in code, (key, entry["cell"])
        assert f'results.record(\n    "{key}"' in code[entry["cell"]] or f'results.record("{key}"' in code[entry["cell"]], (
            key,
            entry["cell"],
        )


def test_every_finding_cites_a_cell_that_exists_and_states_numbers_that_match_the_results():
    nb = _notebook()
    ids = {c["id"] for c in nb["cells"] if c["cell_type"] == "code"}
    findings = [_source(c) for c in nb["cells"] if c["cell_type"] == "markdown" and _source(c).startswith("**Finding")]
    assert len(findings) == 8
    for text in findings:
        cited = set(re.findall(r"\bc\d{2}\b", " ".join(text.split())))
        assert cited and cited <= ids, text[:60]
    text = " ".join(" ".join(findings).split())
    values = _values()
    ew = values["effective_weights"]["value"]
    assert "{:.3f}, {:.3f} and {:.3f} for pillars 1, 2 and 3".format(*ew["mean"]) in text
    assert f"{values['clip_share']['value']['Z_count']} of the 153 print months" in text
    ws = values["weight_sensitivity"]["value"]
    assert f"{ws['n_flagged']} of the {ws['n_print']} print months ({100 * ws['share']:.1f} percent)" in text
    jp = values["japan_m2_step"]["value"]
    assert f"a ratio of {jp['ratio']:.6f}" in text
    assert values["legacy_level_check"]["value"]["status"] == "not run" and "Not run." in text
    china = values["china_dominance"]["value"]["headline_without_china"]
    assert f"{china['mean_abs_score_difference']:.1f} score" in text
    assert f"{100 * china['share_of_months_in_a_different_band']:.1f} percent of print months" in text


def test_the_pipeline_and_methodology_are_untouched_by_the_diagnostics_module():
    source = (REPO / "research" / "phase1" / "diagnostics.py").read_text(encoding="utf-8")
    assert "deepcopy" in source
    assert "stages.stage_one" in source and "stages.stage_two" in source
    assert not re.search(r"open\([^)]*methodology", source)


@pytest.mark.slow
def test_re_executing_the_notebook_reproduces_the_committed_notebook_and_results(tmp_path, monkeypatch):
    import nbrun

    redirect = tmp_path / "results"
    monkeypatch.setenv("NBRUN_RESULTS_DIR", str(redirect))
    out = tmp_path / "03_diagnostics.ipynb"
    assert nbrun.main([str(CELLS), str(out)]) == 0
    assert out.read_bytes() == NOTEBOOK.read_bytes()
    assert (redirect / "03_diagnostics.json").read_bytes() == RESULTS.read_bytes()
