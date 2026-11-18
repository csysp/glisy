"""The first real history of GLI v1.0 and the G2 measurements (plan 02-09 task 2; D-13, D-14, D-18, V-19).

Two groups:

* unit tests of ``history_measures`` on synthetic frames (no real data), each with a planted
  case that must change the answer, so the measure is not vacuous;
* the recomputation of the recorded results from the committed inputs: N, the monthly table,
  the band shares, the surrogate trigger, ``r(z1, z2)`` and both verdicts. The executed notebook
  wrote ``results/01_history.json``; these tests run the same functions again and require the
  recorded numbers to be equal (exact for N, counts and verdicts, relative 1e-9 for floats).

Research tooling, not the ``gli`` package (K36).
"""

from __future__ import annotations

import functools
import hashlib
import json
import math
import tomllib
from pathlib import Path

import goldens
import g2stats
import history_measures as hm
import numpy as np
import pandas as pd
import pytest
from liqindex import pipeline, stages
from liqio import inputs
from liqio.methodology_file import load_methodology

ROOT = Path(__file__).resolve().parents[3]
RESULTS = ROOT / "research/phase1/results/01_history.json"
CALIBRATION = ROOT / "research/phase1/results/calibration.json"
NOTEBOOK = ROOT / "research/phase1/notebooks/01_history.ipynb"
CELLS = ROOT / "research/phase1/notebooks/01_history.cells.py"
PREREG = ROOT / "research/phase1/preregistered.toml"
SYNTHETIC_INPUTS = "tests/golden/gli-v1.0/synthetic/inputs.csv"


@functools.lru_cache(maxsize=None)
def _params():
    return load_methodology()[0]


@functools.lru_cache(maxsize=None)
def _prereg():
    return tomllib.loads(PREREG.read_text(encoding="utf-8"))


# ---------------------------------------------------------------------------------------
# band_indicators
# ---------------------------------------------------------------------------------------

EDGES = [16.0, 31.0, 69.0, 84.0]


def test_band_indicators_match_the_band_index_and_are_lower_inclusive():
    scores = [0.0, 15.999, 16.0, 30.9, 31.0, 68.9, 69.0, 83.9, 84.0, 100.0]
    ind = hm.band_indicators(scores, EDGES)
    assert ind.shape == (10, 5)
    assert np.all(ind.sum(axis=1) == 1.0)
    assert list(ind.argmax(axis=1)) == list(g2stats.band_index(scores, EDGES)) == [0, 0, 1, 1, 2, 2, 3, 3, 4, 4]
    assert hm.band_indicators([50.0], EDGES).tolist() == [[0.0, 0.0, 1.0, 0.0, 0.0]]


def test_band_indicators_refuse_a_missing_score():
    with pytest.raises(ValueError):
        hm.band_indicators([50.0, float("nan")], EDGES)


# ---------------------------------------------------------------------------------------
# a synthetic frame with a planted shock, shared by the distortion and episode tests
# ---------------------------------------------------------------------------------------


@functools.lru_cache(maxsize=None)
def _shock_frame(shock=True):
    import random

    rng = random.Random(7)
    index = pd.period_range("2003-01", "2024-12", freq="M")
    x = np.array([[rng.gauss(0.0, 0.01) for _ in range(3)] for _ in index])
    if shock:
        for pos, period in enumerate(index):
            if stages.to_period("2020-03") <= period <= stages.to_period("2022-12"):
                x[pos, 0] += 0.25 * (1 if pos % 2 else -1)  # a large swing in pillar 1 only
    scores = np.full(len(index), np.nan)
    scores[119:] = pipeline.score_from_signals(x, _params())["score"]
    frame = pd.DataFrame({"x1": x[:, 0], "x2": x[:, 1], "x3": x[:, 2], "score": scores}, index=index)
    return frame, x


def _reference_distortion(x, index, params, period, exclude):
    """The pre-registered definition written out with plain lists and ``math`` (a second reading)."""
    window = params["normalisation"]["window"]
    scale, clip = params["normalisation"]["mad_scale"], params["normalisation"]["clip"]
    w = params["weights"]["base"]
    pos = list(index).index(stages.to_period(period))
    rows = x[pos - window + 1 : pos + 1]
    lo, hi = stages.to_period(exclude[0]), stages.to_period(exclude[1])
    keep = [not (lo <= index[pos - window + 1 + k] <= hi) for k in range(window)]

    def med(values):
        s = sorted(values)
        n = len(s)
        return s[n // 2] if n % 2 else 0.5 * (s[n // 2 - 1] + s[n // 2])

    def yard(values):
        m = med(values)
        return m, med([abs(v - m) for v in values])

    def clipped(value, m, d):
        if d == 0:
            return 0.0
        return max(-clip, min(clip, (value - m) / (scale * d)))

    yards = [yard([rows[k][i] for k in range(window) if keep[k]]) for i in range(3)]
    full = [yard([rows[k][i] for k in range(window)]) for i in range(3)]

    def score(yd, mask):
        C = []
        for k in range(window):
            c = 0.0
            for i in range(3):
                c = c + w[i] * clipped(rows[k][i], *yd[i])
            C.append(c)
        mC, dC = yard([C[k] for k in range(window) if mask[k]])
        return 100.0 * 0.5 * (1.0 + math.erf(clipped(C[-1], mC, dC) / math.sqrt(2.0)))

    return {
        "ratios": [math.log(full[i][1] / yards[i][1]) for i in range(3)],
        "full": score(full, [True] * window),
        "excl": score(yards, keep),
        "share": keep.count(False) / window,
    }


def test_distortion_2020_starts_in_2020_03_and_counts_the_excluded_share():
    frame, x = _shock_frame()
    out = hm.distortion_2020(frame, x, _params())
    assert str(out.index[0]) == "2020-03" and str(out.index[-1]) == "2024-12"
    assert len(out) == 58
    assert out.loc["2020-03", "excluded_share"] == 1 / 120
    assert out.loc["2022-12", "excluded_share"] == 34 / 120
    assert out["excluded_share"].max() == 34 / 120 <= 46 / 120
    assert out.loc["2022-12", "n_kept"] == 120 - 34
    assert (out["n_kept"] + out["excluded_share"] * 120).round().eq(120).all()


def test_distortion_2020_sees_a_planted_shock_and_reproduces_a_second_reading():
    frame, x = _shock_frame()
    out = hm.distortion_2020(frame, x, _params())
    # the shock sits in pillar 1: its scale is much wider with the shock months than without
    assert out.loc["2022-12", "scale_log_ratio1"] > 0.3
    assert abs(out.loc["2022-12", "scale_log_ratio2"]) < 0.2 and abs(out.loc["2022-12", "scale_log_ratio3"]) < 0.2
    # whole-window score equals the frame's own score: the same formula, not a second one
    assert np.allclose(out["score_full"], frame.loc[out.index, "score"], rtol=1e-12, atol=1e-12)
    for period in ("2020-03", "2021-06", "2022-12", "2023-09"):
        ref = _reference_distortion(x, frame.index, _params(), period, ("2020-03", "2022-12"))
        row = out.loc[period]
        for i in range(3):
            assert row[f"scale_log_ratio{i + 1}"] == pytest.approx(ref["ratios"][i], rel=1e-9, abs=1e-12)
        assert row["score_full"] == pytest.approx(ref["full"], rel=1e-9)
        assert row["score_excl"] == pytest.approx(ref["excl"], rel=1e-9)
        assert row["headline_change"] == pytest.approx(ref["excl"] - ref["full"], rel=1e-9, abs=1e-9)
        assert row["excluded_share"] == ref["share"]
    assert out["headline_change"].abs().max() > 1.0  # the shock moves the headline by more than a point


def test_distortion_2020_is_zero_when_nothing_in_a_window_is_excluded():
    frame, x = _shock_frame(shock=False)
    out = hm.distortion_2020(frame, x, _params(), exclude=("1999-01", "1999-12"))
    assert (out["excluded_share"] == 0.0).all()
    assert np.allclose(out[["scale_log_ratio1", "scale_log_ratio2", "scale_log_ratio3"]], 0.0, atol=1e-12)
    assert np.allclose(out["headline_change"], 0.0, atol=1e-9)


def test_distortion_2020_refuses_a_misshapen_signal_array():
    frame, x = _shock_frame()
    with pytest.raises(ValueError):
        hm.distortion_2020(frame, x[:-1], _params())


# ---------------------------------------------------------------------------------------
# episode_summary
# ---------------------------------------------------------------------------------------


def test_episode_summary_reports_mean_and_range_and_resolves_history_end():
    frame, _x = _shock_frame()
    frame = frame.assign(z1=frame["x1"] * 10.0)
    out = hm.episode_summary(frame, ["2020-03..2021-12", "2024-01..history_end"], columns=("x1", "z1", "score"))
    first, last = out
    assert first["start"] == "2020-03" and first["end"] == "2021-12" and first["months"] == 22
    mask = (frame.index >= "2020-03") & (frame.index <= "2021-12")
    assert first["columns"]["x1"]["mean"] == pytest.approx(frame.loc[mask, "x1"].mean(), rel=1e-12)
    assert first["columns"]["x1"]["min"] == frame.loc[mask, "x1"].min()
    assert first["columns"]["x1"]["max"] == frame.loc[mask, "x1"].max()
    assert first["columns"]["z1"]["mean"] == pytest.approx(10.0 * first["columns"]["x1"]["mean"], rel=1e-12)
    assert last["end"] == "2024-12" and last["months"] == 12
    with pytest.raises(ValueError):
        hm.episode_summary(frame, ["2020-03"])


def test_episode_summary_counts_only_months_with_a_value():
    frame, _x = _shock_frame()
    short = frame.iloc[:130]  # a score only from position 119 (2012-12)
    out = hm.episode_summary(short, ["2012-01..2013-12"], columns=("score",))
    assert out[0]["months"] == 22 and out[0]["columns"]["score"]["n"] == 11


# ---------------------------------------------------------------------------------------
# working_readings_check on a frame built from the synthetic golden inputs
# ---------------------------------------------------------------------------------------


@functools.lru_cache(maxsize=None)
def _synthetic_frame():
    obs = goldens.read_inputs(SYNTHETIC_INPUTS)
    return pipeline.compute_monthly(obs, _params(), end=goldens.SYNTHETIC_END)


def _by_id(items):
    return {item["id"]: item for item in items}


def test_working_readings_check_finds_the_windows_a_flagged_level_reaches():
    frame = _synthetic_frame()
    census = {
        "jp_m2": [{"obs_date": m, "flag": "definition_step", "note": ""} for m in ("2003-01", "2003-02", "2003-03")],
        "cn_pboc_assets": [{"obs_date": "2009-01", "flag": "bis_backfill", "note": ""}],
    }
    items = _by_id(hm.working_readings_check(frame, census, _params()))
    step = items["jp_m2_definition_step"]
    assert step["pillars"] == ["x2"]
    assert step["growth_months_affected"] == ["2004-01", "2004-02", "2004-03"]  # lag 12 only; lags 0 and 6 precede the growth start
    assert (step["count"], step["official_count"]) == (3, 2)  # windows ending 2013-12 (warm-up), 2014-01, 2014-02
    assert (step["first_print_affected"], step["last_print_affected"]) == ("2013-12", "2014-02")
    backfill = items["cn_pboc_assets_bis_backfill"]
    assert backfill["pillars"] == ["x1"]
    assert backfill["growth_months_affected"] == ["2009-01", "2009-07", "2010-01"]
    assert backfill["count"] == 37  # every scored window of the synthetic run contains 2009-01..2010-01


def test_working_readings_check_reports_mad_zero_windows_and_zero_spans_and_gaps():
    frame = _synthetic_frame().copy()
    clean = _by_id(hm.working_readings_check(frame, {}, _params()))
    assert clean["mad_zero_windows"]["count"] == 0
    flagged = frame.copy()
    flagged["mad_zero2"] = flagged["mad_zero2"].astype(object)
    flagged.loc["2015-03", "mad_zero2"] = True
    flagged.loc["2015-04", "mad_zero2"] = True
    flagged.loc["2015-05":"2015-08", "agg.us_on_rrp"] = 0.0
    flagged.loc["2015-09", "agg.us_on_rrp"] = 5.0
    flagged.loc["2015-11", "agg.ea_m2"] = float("nan")
    items = _by_id(hm.working_readings_check(flagged, {}, _params()))
    assert items["mad_zero_windows"]["months"] == ["2015-03", "2015-04"]
    assert items["mad_zero_windows"]["columns"]["mad_zero2"] == 2
    spans = items["us_on_rrp_zero_spans"]["spans"]
    assert {"start": "2015-05", "end": "2015-08", "months": 4} in spans
    assert items["missing_monthly_values"]["months_by_input"]["ea_m2"] == ["2015-11"]
    for item in items.values():
        assert isinstance(item["observation"], str) and item["observation"]


# ---------------------------------------------------------------------------------------
# the recorded results, recomputed from the committed inputs
# ---------------------------------------------------------------------------------------


@pytest.fixture(scope="module")
def results():
    return json.loads(RESULTS.read_text(encoding="utf-8"))


def _value(results, key):
    return results["values"][key]["value"]


@functools.lru_cache(maxsize=None)
def _real_frame():
    params = _params()
    ids = [spec["series_id"] for spec in params["inputs"].values()]
    ids += [member["series_id"] for member in params["dollar_index"]["members"]]
    obs = inputs.load_observations(ids)
    end = pipeline.last_complete_month(obs, params)
    return end, pipeline.compute_monthly(obs, params, end=end)


def _close(a, b):
    return a == pytest.approx(b, rel=1e-9, abs=1e-12)


def test_history_end_n_and_the_monthly_table_are_recomputed_exactly(results):
    params = _params()
    end, frame = _real_frame()
    official = frame[frame["official"]]
    assert _value(results, "history_end") == end
    assert _value(results, "n_prints") == len(official) == (pd.Period(end, freq="M") - pd.Period("2014-01", freq="M")).n + 1
    table = _value(results, "monthly_table")
    scored = frame[frame["score"].notna()]
    assert [row["period"] for row in table] == [str(p) for p in scored.index]
    for row in table:
        rec = frame.loc[row["period"]]
        assert _close(row["score"], rec["score"]) and row["band"] == rec["band"] and row["display"] == rec["display"]
        assert row["official"] == bool(rec["official"]) and row["weight_sensitive"] == bool(rec["weight_sensitive"])
        for name in params["weights"]["variants"]:
            if isinstance(params["weights"]["variants"][name], list):
                assert _close(row[f"score_{name}"], rec[f"score_{name}"]) and row[f"band_{name}"] == rec[f"band_{name}"]
        for k in ("sub1", "sub2", "sub3"):
            assert _close(row[k], rec[k])


def test_band_shares_and_intervals_are_recomputed(results):
    prereg = _prereg()
    _end, frame = _real_frame()
    scores = frame.loc[frame["official"], "score"].to_numpy(dtype=float)
    edges = prereg["expected_band_shares"]["edges"]
    shares = g2stats.band_shares(scores, edges)
    recorded = _value(results, "band_shares")
    assert recorded["n"] == scores.size
    assert [_close(a, b) for a, b in zip(recorded["shares"], shares)] == [True] * 5
    assert [int(c) for c in recorded["counts"]] == [int(round(s * scores.size)) for s in shares]
    ind = hm.band_indicators(scores, edges)
    bi = prereg["band_intervals"]
    for block, key in ((12, "band_intervals_b12"), (6, "band_intervals_b6"), (24, "band_intervals_b24")):
        ci = g2stats.mbb_band_ci(ind, block=block, resamples=bi["resamples"], seed=bi["seed"])
        got = _value(results, key)
        assert got["block"] == block and got["n"] == scores.size
        assert all(_close(a, b) for a, b in zip(got["lower"], ci["lower"]))
        assert all(_close(a, b) for a, b in zip(got["upper"], ci["upper"]))
    assert bi["block_length"] == 12 and bi["sensitivity_block_lengths"] == [6, 24]


def test_the_band_trigger_verdict_is_recomputed_through_the_full_pipeline(results):
    prereg = _prereg()
    params = _params()
    _end, frame = _real_frame()
    calibration = json.loads(CALIBRATION.read_text(encoding="utf-8"))
    rule = calibration["values"]["selected_rule"]["value"]
    max_count = calibration["values"]["max_count"]["value"]
    assert _value(results, "band_rule_used") == rule
    X = frame.loc["2004-02":, ["x1", "x2", "x3"]].to_numpy(dtype=float)
    assert X.shape[0] == 119 + _value(results, "n_prints")
    edges, expected = prereg["expected_band_shares"]["edges"], prereg["expected_band_shares"]["shares"]
    if rule == "not_determinable":
        assert _value(results, "band_trigger_met") is None
        assert _value(results, "count_ge") is None and _value(results, "p_value") is None
        assert _value(results, "band_wording") == "band trigger not determinable; descriptive intervals only"
        return
    assert _value(results, "band_max_count") == max_count
    out = g2stats.surrogate_trigger(
        X,
        lambda a: pipeline.score_from_signals(a, params)["score"],
        edges=edges,
        expected=expected,
        surrogates=prereg["band_trigger"]["surrogates"],
        seed=prereg["band_trigger"]["seed"],
        max_count=max_count,
    )
    assert _value(results, "count_ge") == out["count_ge"]
    assert _value(results, "band_trigger_met") is out["met"]
    assert _close(_value(results, "tv_obs"), out["tv_obs"]) and _close(_value(results, "p_value"), out["p_value"])
    assert _value(results, "band_trigger")["n_prints"] == out["n_prints"] == _value(results, "n_prints")
    if out["met"]:
        assert "proposal for the owner at G2, not applied" in _value(results, "band_wording")
    else:
        assert prereg["band_trigger"]["wording_not_met"] in _value(results, "band_wording")


def test_the_correlation_trigger_is_recomputed(results):
    prereg = _prereg()
    _end, frame = _real_frame()
    ct = prereg["correlation_trigger"]
    scored = frame[frame["official"]]
    r = g2stats.pearson(scored["z1"], scored["z2"])
    ci = g2stats.mbb_corr_ci(scored["z1"], scored["z2"], block=12, resamples=10000, seed=20261120)
    assert ct["threshold"] == 0.80
    assert _close(_value(results, "r_z1_z2"), r)
    got = _value(results, "r_z1_z2_interval")
    assert _close(got["lower"], ci["lower"]) and _close(got["upper"], ci["upper"]) and got["n"] == len(scored)
    assert _value(results, "correlation_trigger_met") is (r > ct["threshold"])
    grown = frame.loc["2004-01":, :]
    assert _close(_value(results, "r_x1_x2"), g2stats.pearson(grown["x1"], grown["x2"]))
    assert _close(_value(results, "r_z1_z3"), g2stats.pearson(scored["z1"], scored["z3"]))
    assert _close(_value(results, "r_z2_z3"), g2stats.pearson(scored["z2"], scored["z3"]))
    wording = _value(results, "correlation_wording")
    if r > ct["threshold"]:
        assert "proposal for the owner at G2, not applied" in wording
    else:
        assert "not met" in wording


def test_the_distortion_table_and_episodes_are_recomputed(results):
    params = _params()
    prereg = _prereg()
    end, frame = _real_frame()
    out = hm.distortion_2020(frame, frame[["x1", "x2", "x3"]], params)
    table = _value(results, "distortion_2020")
    assert [row["period"] for row in table] == [str(p) for p in out.index]
    assert max(row["excluded_share"] for row in table) <= 46 / 120
    assert all(_close(row["headline_change"], out.loc[row["period"], "headline_change"]) for row in table)
    episodes = hm.episode_summary(frame, prereg["diagnostics"]["sanity_episodes"]["episodes"], history_end=end)
    recorded = _value(results, "sanity_episodes")
    assert [e["episode"] for e in recorded] == [e["episode"] for e in episodes]
    assert all(
        _close(a["columns"]["z1"]["mean"], b["columns"]["z1"]["mean"]) for a, b in zip(recorded, episodes)
    )


def test_the_second_route_agrees_on_the_first_print(results):
    second = _value(results, "second_route_first_print")
    assert second["period"] == "2014-01"
    assert second["max_relative_difference"] <= 1e-9
    assert second["cells_compared"] > 50


def test_results_carry_the_hashes_and_never_the_forbidden_wording(results):
    prereg = _prereg()
    assert results["preregistered_sha256"] == hashlib.sha256(PREREG.read_bytes()).hexdigest()
    assert results["vintage"] == "current vintage"
    never = prereg["band_trigger"]["wording_never"]
    for path in (RESULTS, CELLS, NOTEBOOK):
        assert never not in path.read_text(encoding="utf-8"), path.name
    assert "current vintage" in CELLS.read_text(encoding="utf-8")
    notebook = json.loads(NOTEBOOK.read_text(encoding="utf-8"))
    code_ids = {cell["id"] for cell in notebook["cells"] if cell["cell_type"] == "code"}
    assert all(entry["cell"] in code_ids for entry in results["values"].values())
    first = next(cell for cell in notebook["cells"] if cell["cell_type"] == "code")
    text = "".join("".join(o["text"]) if isinstance(o.get("text"), list) else o.get("text", "") for o in first["outputs"])
    assert results["preregistered_sha256"] in text and results["methodology_sha256"] in text
