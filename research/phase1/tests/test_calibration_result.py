"""The recorded real-pipeline calibration of the band trigger (plan 02-09 task 1; D-14, D-30, V-19).

The notebook ``00_calibration`` ran ``g2stats.calibrate`` with ``liqindex.pipeline.score_from_signals``
on stationary AR(1) data and applied the pre-registered ``on_failure`` rule. These tests re-derive
what can be re-derived without the hours of simulation: the selected rule from the recorded rates
and the pre-registered thresholds, N and the length from the committed inputs, the counts that were
fixed in advance, and the hashes the first code cell printed.

Research tooling, not the ``gli`` package (K36).
"""

from __future__ import annotations

import hashlib
import json
import tomllib
from pathlib import Path

import pandas as pd
import pytest
from liqindex import pipeline
from liqio import inputs
from liqio.methodology_file import load_methodology

ROOT = Path(__file__).resolve().parents[3]
RESULTS = ROOT / "research/phase1/results/calibration.json"
NOTEBOOK = ROOT / "research/phase1/notebooks/00_calibration.ipynb"
CELLS = ROOT / "research/phase1/notebooks/00_calibration.cells.py"
PREREG = ROOT / "research/phase1/preregistered.toml"
METHODOLOGY = ROOT / "methodology/gli-v1.0.toml"


@pytest.fixture(scope="module")
def prereg():
    return tomllib.loads(PREREG.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def results():
    return json.loads(RESULTS.read_text(encoding="utf-8"))


def _value(results, key):
    return results["values"][key]["value"]


def select_rule(primary_rates, fallback_rates, limit):
    """The pre-registered ``on_failure`` rule as a function of the recorded rates."""
    if all(rate <= limit for rate in primary_rates):
        return "primary"
    if fallback_rates is not None and all(rate <= limit for rate in fallback_rates):
        return "fallback"
    return "not_determinable"


def test_the_selected_rule_follows_from_the_recorded_rates_and_the_thresholds(results, prereg):
    cal = prereg["band_trigger"]["calibration"]
    limit = cal["max_rejection_rate"]
    primary = [_value(results, "rate_rho_0_5"), _value(results, "rate_rho_0_9")]
    fb = [_value(results, "fallback_rate_rho_0_5"), _value(results, "fallback_rate_rho_0_9")]
    ran_fallback = any(rate is not None for rate in primary) and not all(rate <= limit for rate in primary)
    if ran_fallback:
        assert None not in fb, "the primary rule failed, so the rerun at the fallback level must be recorded"
    else:
        assert fb == [None, None], "a rerun was recorded although the primary rule passed"
    expected = select_rule(primary, fb if ran_fallback else None, limit)
    assert _value(results, "selected_rule") == expected
    max_count = {
        "primary": prereg["band_trigger"]["max_count"],
        "fallback": cal["fallback_max_count"],
        "not_determinable": None,
    }[expected]
    assert _value(results, "max_count") == max_count
    # rates are rejections / reps, the arithmetic is recomputable
    reps = _value(results, "reps")
    assert _value(results, "rate_rho_0_5") == _value(results, "rejections_rho_0_5") / reps
    assert _value(results, "rate_rho_0_9") == _value(results, "rejections_rho_0_9") / reps
    if ran_fallback:
        assert _value(results, "fallback_rate_rho_0_5") == _value(results, "fallback_rejections_rho_0_5") / reps
        assert _value(results, "fallback_rate_rho_0_9") == _value(results, "fallback_rejections_rho_0_9") / reps
        # same seeds and surrogates, a stricter count: a rejection at the stricter level was one at the looser level
        assert _value(results, "fallback_rejections_rho_0_5") <= _value(results, "rejections_rho_0_5")
        assert _value(results, "fallback_rejections_rho_0_9") <= _value(results, "rejections_rho_0_9")


def test_the_pre_registered_counts_were_used_unreduced(results, prereg):
    cal = prereg["band_trigger"]["calibration"]
    assert _value(results, "reps") == cal["reps"] == 300
    assert _value(results, "surrogates_per_rep") == cal["surrogates_per_rep"] == 199
    assert _value(results, "max_count_per_rep") == cal["max_count_per_rep"] == 9
    assert _value(results, "seed") == cal["seed"] == 20261118
    assert _value(results, "max_rejection_rate") == cal["max_rejection_rate"]
    assert 0 <= _value(results, "rejections_rho_0_5") <= 300
    assert 0 <= _value(results, "rejections_rho_0_9") <= 300


def test_n_prints_and_length_follow_from_the_committed_inputs(results):
    params = load_methodology()[0]
    ids = [spec["series_id"] for spec in params["inputs"].values()]
    ids += [member["series_id"] for member in params["dollar_index"]["members"]]
    obs = inputs.load_observations(ids)
    history_end = pipeline.last_complete_month(obs, params)
    n_prints = (pd.Period(history_end, freq="M") - pd.Period(params["calendar"]["first_print"], freq="M")).n + 1
    assert _value(results, "history_end") == history_end
    assert _value(results, "n_prints") == n_prints
    assert _value(results, "length") == 119 + n_prints


def test_the_notebook_first_code_cell_prints_the_registered_and_methodology_hashes():
    notebook = json.loads(NOTEBOOK.read_text(encoding="utf-8"))
    code_cells = [cell for cell in notebook["cells"] if cell["cell_type"] == "code"]
    first = code_cells[0]
    source = "".join(first["source"]) if isinstance(first["source"], list) else first["source"]
    assert "print_hashes" in source
    text = "".join("".join(o["text"]) if isinstance(o.get("text"), list) else o.get("text", "") for o in first["outputs"])
    assert hashlib.sha256(PREREG.read_bytes()).hexdigest() in text
    assert hashlib.sha256(METHODOLOGY.read_bytes()).hexdigest() in text


def test_the_results_file_records_the_hashes_the_cells_cite_and_a_real_cell_per_value(results):
    assert results["preregistered_sha256"] == hashlib.sha256(PREREG.read_bytes()).hexdigest()
    assert results["methodology_sha256"] == hashlib.sha256(METHODOLOGY.read_bytes()).hexdigest()
    assert results["vintage"] == "current vintage"
    notebook = json.loads(NOTEBOOK.read_text(encoding="utf-8"))
    code_ids = {cell["id"] for cell in notebook["cells"] if cell["cell_type"] == "code"}
    assert all(entry["cell"] in code_ids for entry in results["values"].values())


def test_the_calibration_goes_through_the_real_pipeline_and_computes_no_index_value():
    source = CELLS.read_text(encoding="utf-8")
    assert "score_from_signals" in source
    assert "compute_monthly" not in source  # no real index value in this notebook
    assert "g2stats.calibrate" in source


def test_select_rule_has_teeth():
    assert select_rule([0.05, 0.08], None, 0.09) == "primary"
    assert select_rule([0.05, 0.10], [0.02, 0.03], 0.09) == "fallback"
    assert select_rule([0.05, 0.10], [0.02, 0.12], 0.09) == "not_determinable"
    assert select_rule([0.09, 0.09], None, 0.09) == "primary"  # at the limit is not over it
