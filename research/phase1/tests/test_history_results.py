"""History measures and the recorded first real history (plan 02-09 Task 2; SC2, SC3, D-14, D-15, D-18, D-30).

Two kinds of test:

* unit tests of ``history_measures`` on small synthetic frames (planted shocks, planted flags, planted
  defects), which prove each measure can fail;
* a recomputation from the committed inputs: N, the band shares, r(z1, z2), the band-trigger verdict
  (surrogates through the full pipeline, with the rule recorded by the calibration) and the correlation
  trigger verdict are recomputed with ``compute_monthly`` and ``g2stats`` and compared with
  ``results/01_history.json`` (exact for N, counts and verdicts, relative 1e-9 for floats).

Research tooling, not the ``gli`` package (K36).
"""

from __future__ import annotations

import functools
import json
import tomllib

import g2stats
import history_measures as hm
import numpy as np
import pandas as pd
import pytest
from liqindex import pipeline, stages
from liqio import inputs
from liqio.methodology_file import load_methodology

RESULTS = "research/phase1/results/01_history.json"
CALIBRATION = "research/phase1/results/calibration.json"
NOTEBOOK = "research/phase1/notebooks/01_history.ipynb"
CELLS = "research/phase1/notebooks/01_history.cells.py"
PREREG = "research/phase1/preregistered.toml"

EDGES = [16.0, 31.0, 69.0, 84.0]


@functools.lru_cache(maxsize=None)
def _params():
    return load_methodology()[0]


# -- band_indicators -------------------------------------------------------------------------


def test_band_indicators_match_the_g2stats_band_index_lower_inclusive():
    scores = [0.0, 15.99, 16.0, 30.9, 31.0, 68.9, 69.0, 83.9, 84.0, 100.0]
    ind = hm.band_indicators(scores, EDGES)
    assert ind.shape == (10, 5)
    assert set(np.unique(ind)) == {0, 1}
    assert (ind.sum(axis=1) == 1).all()
    assert list(ind.argmax(axis=1)) == list(g2stats.band_index(scores, EDGES))
    assert list(ind.argmax(axis=1)) == [0, 0, 1, 1, 2, 2, 3, 3, 4, 4]  # an exact edge belongs to the band above


def test_band_indicators_refuse_a_non_finite_score():
    with pytest.raises(ValueError):
        hm.band_indicators([10.0, float("nan")], EDGES)


# -- synthetic frames ------------------------------------------------------------------------


def _signals(months=252, shock=None, seed=7):
    """x1..x3 from 2004-01 with noise, optionally plus ``shock`` over the pre-registered excluded range."""
    import random

    rng = random.Random(seed)
    index = pd.period_range("2004-01", periods=months, freq="M")
    values = np.array([[rng.gauss(0.0, 0.01) for _ in range(3)] for _ in range(months)])
    if shock is not None:
        mask = np.array([pd.Period("2020-03", "M") <= p <= pd.Period("2022-12", "M") for p in index])
        values[mask] += shock
    return pd.DataFrame(values, index=index, columns=["x1", "x2", "x3"])


def _frame_from(x, params):
    """A frame holding x, the headline and the pillar z at the print months (via score_from_signals)."""
    out = pipeline.score_from_signals(x, params)
    window = params["normalisation"]["window"]
    frame = x.copy()
    frame["score"] = np.nan
    for i in range(3):
        frame[f"z{i + 1}"] = np.nan
    frame.iloc[window - 1 :, frame.columns.get_loc("score")] = out["score"]
    for i in range(3):
        frame.iloc[window - 1 :, frame.columns.get_loc(f"z{i + 1}")] = out["z_t"][:, i]
    return frame


def test_distortion_2020_on_a_planted_shock():
    params = _params()
    x = _signals(shock=0.2)
    frame = _frame_from(x, params)
    table = hm.distortion_2020(frame, x, params)
    assert table.index[0] == pd.Period("2020-03", "M") and table.index[-1] == pd.Period("2024-12", "M")
    assert len(table) == 58
    assert (table["excluded_share"] <= 46 / 120).all()
    assert table.loc[pd.Period("2020-03", "M"), "excluded_count"] == 1
    assert table.loc[pd.Period("2022-12", "M"), "excluded_count"] == 34
    last = table.loc[pd.Period("2022-12", "M")]
    for name in ("1", "2", "3"):
        # the shock fattens the window's scale, so the scale with the months is larger than without
        assert last[f"log_scale_ratio{name}"] > 0.2
        assert last[f"scale_with{name}"] > last[f"scale_without{name}"] > 0
    # after the shock the excluded-window yardstick moves the headline (while the shock is in, both sides clip)
    assert abs(table.loc[pd.Period("2023-09", "M"), "headline_change"]) > 1.0
    assert table["headline_change"].abs().max() > 10.0
    # the "with" side is the frame's own headline
    assert np.allclose(table["score_with"].to_numpy(), frame.loc[table.index, "score"].to_numpy(), rtol=1e-12, atol=1e-12)


def test_distortion_2020_is_the_identity_when_nothing_is_excluded():
    """Teeth: an excluded range outside the data leaves every ratio at 0 and the headline unchanged."""
    params = _params()
    x = _signals(shock=0.2)
    frame = _frame_from(x, params)
    table = hm.distortion_2020(frame, x, params, exclude=("2100-01", "2100-02"), first_month="2020-03")
    assert (table["excluded_count"] == 0).all()
    assert np.allclose(table[["log_scale_ratio1", "log_scale_ratio2", "log_scale_ratio3"]].to_numpy(), 0.0, atol=1e-12)
    assert np.allclose(table["headline_change"].to_numpy(), 0.0, atol=1e-9)
    assert not table["band_changed"].any()


def test_distortion_2020_uses_apply_yardstick_for_both_stages(monkeypatch):
    """The single place a z is formed: counting calls shows both stages go through it."""
    params = _params()
    x = _signals(months=200, shock=0.2)
    frame = _frame_from(x, params)
    calls = []
    original = stages.apply_yardstick

    def spy(values, med, mad, **kw):
        calls.append(np.asarray(values).shape)
        return original(values, med, mad, **kw)

    monkeypatch.setattr(stages, "apply_yardstick", spy)
    table = hm.distortion_2020(frame, x, params, first_month="2020-03")
    stage_one = [s for s in calls if s == (120, 3)]
    stage_two = [s for s in calls if s == ()]
    assert len(stage_one) == len(stage_two) == 2 * len(table) > 0  # with and without, per print month


def test_distortion_2020_without_a_shock_barely_moves_the_headline():
    params = _params()
    x = _signals(shock=None)
    frame = _frame_from(x, params)
    table = hm.distortion_2020(frame, x, params)
    assert table["headline_change"].abs().max() < 20.0
    assert (table[["log_scale_ratio1", "log_scale_ratio2", "log_scale_ratio3"]].abs().max() < 0.5).all()


# -- episode_summary -------------------------------------------------------------------------


def test_episode_summary_statistics_and_the_history_end_token():
    params = _params()
    x = _signals(shock=0.2)
    frame = _frame_from(x, params)
    out = hm.episode_summary(frame, ["2020-03..2021-12", "2024-01..history_end", "2090-01..2090-12"])
    first = out[0]
    sub = frame.loc[pd.Period("2020-03", "M") : pd.Period("2021-12", "M")]
    assert first["months"] == 22
    assert first["x1"]["n"] == 22
    assert first["x1"]["mean"] == pytest.approx(sub["x1"].mean(), rel=1e-12)
    assert first["z2"]["min"] == pytest.approx(sub["z2"].min(), rel=1e-12)
    assert first["score"]["max"] == pytest.approx(sub["score"].max(), rel=1e-12)
    assert out[1]["end"] == str(frame.index[-1]) and out[1]["months"] == 12
    assert out[2]["months"] == 0 and out[2]["x1"] == {"n": 0, "mean": None, "min": None, "max": None}


# -- working_readings_check ------------------------------------------------------------------


def _readings_frame(params):
    index = pd.period_range("2003-01", "2016-12", freq="M")
    x = _signals(months=len(index) - 12)  # x from 2004-01
    frame = pd.DataFrame(index=index)
    for col in ("x1", "x2", "x3"):
        frame[col] = x[col].reindex(index)
    scored = _frame_from(x, params)["score"].reindex(index)
    frame["score"] = scored
    for col in ("mad_zero1", "mad_zero2", "mad_zero3", "mad_zeroC"):
        frame[col] = False
    frame["agg.us_on_rrp"] = 100.0
    frame["agg.us_fed_total_assets"] = 5000.0
    for name in ("F", "R", "M", "D"):
        frame[name] = 1.0 + np.arange(len(index)) * 0.001
    first_print = stages.to_period(params["calendar"]["first_print"])
    frame["official"] = scored.notna() & (index >= first_print)
    return frame


def _by_check(found):
    return {entry["check"]: entry for entry in found}


def test_working_readings_check_reports_the_planted_observations():
    params = _params()
    frame = _readings_frame(params)
    frame.loc[pd.Period("2015-06", "M"), "mad_zero2"] = True
    frame.loc[pd.Period("2003-01", "M") : pd.Period("2003-06", "M"), "agg.us_on_rrp"] = 0.0
    census = {
        "provenance": {
            "cn_pboc_assets": {
                "flags": [{"obs_date": m, "flag": "bis_backfill", "note": "n"} for m in ("2005-01", "2005-02", "2005-03")]
            },
            "jp_m2": {"flags": [{"obs_date": "2003-01", "flag": "definition_step", "note": "n"}]},
        }
    }
    found = _by_check(hm.working_readings_check(frame, census, params))
    assert found["mad_zero_windows"]["status"] == "observation"
    assert found["mad_zero_windows"]["detail"]["months"]["mad_zero2"] == ["2015-06"]
    japan = found["japan_definition_step_in_print_windows"]["detail"]
    # step months 2003-01..03 enter growth at 2004-01..03 (12-month leg); windows ending 2013-12..2014-02 hold them
    assert japan["prints_touched"] == 3
    assert (japan["first_touched"], japan["last_touched"]) == ("2013-12", "2014-02")
    assert japan["first_print_free"] == "2014-03"
    bis = found["bis_backfill_in_print_windows"]["detail"]
    assert bis["bis_backfill_months"] == 3
    assert bis["runs"] == [("2005-01", "2005-03", 3)]
    assert bis["prints_touched"] >= 1 and bis["first_touched"] == "2013-12"
    rrp = found["on_rrp_zero_spans"]["detail"]
    assert rrp["runs"] == [("2003-01", "2003-06", 6)] and rrp["months_with_zero_stock"] == 6
    assert found["level_plausibility"]["status"] == "no_contradiction"
    assert found["first_print_and_completeness"]["status"] == "no_contradiction"
    assert "provenance_flags" in found


def test_working_readings_check_reports_contradictions_when_the_data_breaks_a_reading():
    params = _params()
    frame = _readings_frame(params)
    frame.loc[pd.Period("2010-05", "M"), "F"] = -1.0
    frame.loc[pd.Period("2014-05", "M"), "agg.us_on_rrp"] = 9.0e9  # above Fed assets in dollars
    frame.loc[pd.Period("2013-12", "M"), "official"] = True  # the warm-up month must not be official
    found = _by_check(hm.working_readings_check(frame, {"provenance": {}}, params))
    assert found["level_plausibility"]["status"] == "contradiction"
    assert found["first_print_and_completeness"]["status"] == "contradiction"


# -- the recorded history: recomputation from the committed inputs ---------------------------


@pytest.fixture(scope="module")
def recorded(repo_root):
    path = repo_root / RESULTS
    assert path.is_file(), f"{RESULTS} is missing: execute the 01_history notebook with nbrun"
    return json.loads(path.read_text(encoding="utf-8"))


def value(recorded, key):
    return recorded["values"][key]["value"]


@pytest.fixture(scope="module")
def prereg(repo_root):
    with open(repo_root / PREREG, "rb") as fh:
        return tomllib.load(fh)


@pytest.fixture(scope="module")
def calibration(repo_root):
    return json.loads((repo_root / CALIBRATION).read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def recomputed():
    params = _params()
    series = [spec["series_id"] for spec in params["inputs"].values()]
    series += [m["series_id"] for m in params["dollar_index"]["members"]]
    obs = inputs.load_observations(series)
    end = pipeline.last_complete_month(obs, params)
    frame = pipeline.compute_monthly(obs, params, end=end)
    return params, end, frame


def _close(a, b, rel=1e-9):
    return a == pytest.approx(b, rel=rel, abs=1e-12)


def test_n_history_end_and_band_shares_equal_the_recomputation(recorded, recomputed, prereg):
    params, end, frame = recomputed
    official = frame[frame["official"]]
    assert value(recorded, "history_end") == end
    assert value(recorded, "n_prints") == len(official)
    shares = hm.band_indicators(official["score"].to_numpy(), params["bands"]["edges"]).mean(axis=0)
    got = value(recorded, "band_shares")
    assert len(got) == 5
    for a, b in zip(got, shares):
        assert _close(a, float(b))
    assert _close(sum(got), 1.0)
    # the warm-up row is in the table, flagged not official
    table = value(recorded, "monthly_table")
    assert table[0]["period"] == "2013-12" and table[0]["official"] is False
    assert sum(1 for row in table if row["official"]) == len(official)
    assert [row["period"] for row in table][-1] == end


def test_correlation_trigger_equals_the_recomputation(recorded, recomputed, prereg):
    params, end, frame = recomputed
    official = frame[frame["official"]]
    r = g2stats.pearson(official["z1"], official["z2"])
    assert _close(value(recorded, "r_z1_z2"), r)
    threshold = prereg["correlation_trigger"]["threshold"]
    assert value(recorded, "correlation_trigger_met") is bool(r > threshold)
    interval = value(recorded, "r_z1_z2_interval")
    assert interval["lower"] <= interval["upper"]
    assert _close(interval["r"], r)
    cfg = prereg["correlation_trigger"]
    assert interval["block"] == 12 and interval["resamples"] == 10000 and interval["seed"] == 20261120
    x = frame.loc[pd.Period("2004-01", "M") :, ["x1", "x2"]]
    assert _close(value(recorded, "r_x1_x2"), g2stats.pearson(x["x1"], x["x2"]))
    assert cfg["threshold"] == 0.80


def test_band_trigger_equals_the_recomputation_under_the_calibrated_rule(recorded, recomputed, prereg, calibration):
    params, end, frame = recomputed
    rule = calibration["values"]["selected_rule"]["value"]
    assert value(recorded, "rule_used") == rule
    if rule == "not_determinable":
        assert value(recorded, "band_trigger_met") is None
        assert "not determinable" in json.dumps(value(recorded, "band_trigger"))
        return
    max_count = calibration["values"]["max_count"]["value"]
    trig = prereg["band_trigger"]
    x = frame.loc[pd.Period("2004-02", "M") :, ["x1", "x2", "x3"]].to_numpy()
    assert x.shape[0] == 119 + value(recorded, "n_prints")
    verdict = g2stats.surrogate_trigger(
        x,
        lambda arr: pipeline.score_from_signals(arr, params)["score"],
        edges=prereg["expected_band_shares"]["edges"],
        expected=prereg["expected_band_shares"]["shares"],
        surrogates=trig["surrogates"],
        seed=trig["seed"],
        max_count=max_count,
    )
    recorded_trigger = value(recorded, "band_trigger")
    assert recorded_trigger["count_ge"] == verdict["count_ge"] == value(recorded, "count_ge")
    assert _close(recorded_trigger["tv_obs"], verdict["tv_obs"]) and _close(value(recorded, "tv_obs"), verdict["tv_obs"])
    assert value(recorded, "band_trigger_met") is verdict["met"]
    assert _close(value(recorded, "p_value"), verdict["p_value"])
    assert recorded_trigger["max_count"] == max_count


def test_pre_registered_wording_is_used_and_the_forbidden_phrase_never(repo_root, recorded, prereg):
    never = prereg["band_trigger"]["wording_never"]
    cells = (repo_root / CELLS).read_text(encoding="utf-8")
    notebook = (repo_root / NOTEBOOK).read_text(encoding="utf-8")
    text = (repo_root / RESULTS).read_text(encoding="utf-8")
    for body in (text, notebook):
        assert never not in body
    # the phrase may be named only through the pre-registered key in the cells file, never written out
    assert never not in cells
    if value(recorded, "band_trigger_met") is False:
        assert prereg["band_trigger"]["wording_not_met"] in notebook


def test_the_notebook_printed_both_hashes_in_its_first_code_cell_and_cites_only_executed_cells(repo_root, recorded):
    notebook = json.loads((repo_root / NOTEBOOK).read_text(encoding="utf-8"))
    code = [c for c in notebook["cells"] if c["cell_type"] == "code"]
    assert "nbrun.print_hashes()" in "".join(code[0]["source"])
    printed = "".join("".join(o.get("text", "")) for o in code[0]["outputs"] if o.get("output_type") == "stream")
    assert recorded["preregistered_sha256"] in printed and recorded["methodology_sha256"] in printed
    executed = {c["id"] for c in code if c.get("execution_count")}
    assert recorded["vintage"] == "current vintage"
    for key, entry in recorded["values"].items():
        assert entry["cell"] in executed, f"{key} cites {entry['cell']}"
    markdown = " ".join("".join(c["source"]) for c in notebook["cells"] if c["cell_type"] == "markdown")
    assert "current vintage" in markdown
