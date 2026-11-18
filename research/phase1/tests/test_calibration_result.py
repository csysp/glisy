"""The recorded calibration of the pre-registered band trigger (plan 02-09 Task 1; D-30, V-19, T-2-22).

``results/calibration.json`` is written by the executed notebook ``00_calibration``. These tests do not
re-run the calibration (it takes minutes); they check that the recorded outcome follows the
pre-registered rule, that the recorded setup is the pre-registered one, that N and the series length
follow from the committed inputs, and that the executed notebook printed both hashes in its first code
cell and called the real pipeline.

The rule selection is re-implemented here from ``preregistered.toml`` alone, not imported from the
notebook, so a notebook that applied the rule wrongly is caught.

Research tooling, not the ``gli`` package (K36).
"""

from __future__ import annotations

import json
import tomllib

import pytest

RESULTS = "research/phase1/results/calibration.json"
NOTEBOOK = "research/phase1/notebooks/00_calibration.ipynb"
CELLS = "research/phase1/notebooks/00_calibration.cells.py"
PREREG = "research/phase1/preregistered.toml"


def select_rule(rates_primary, rates_fallback, prereg):
    """The pre-registered ``on_failure`` rule: (selected_rule, max_count for the real trigger)."""
    cal = prereg["band_trigger"]["calibration"]
    limit = cal["max_rejection_rate"]
    if all(rate <= limit for rate in rates_primary):
        return "primary", prereg["band_trigger"]["max_count"]
    if rates_fallback is not None and all(rate <= limit for rate in rates_fallback):
        return "fallback", cal["fallback_max_count"]
    return "not_determinable", None


@pytest.fixture(scope="module")
def prereg(repo_root):
    with open(repo_root / PREREG, "rb") as fh:
        return tomllib.load(fh)


@pytest.fixture(scope="module")
def recorded(repo_root):
    path = repo_root / RESULTS
    assert path.is_file(), f"{RESULTS} is missing: execute the 00_calibration notebook with nbrun"
    return json.loads(path.read_text(encoding="utf-8"))


def value(recorded, key):
    return recorded["values"][key]["value"]


def test_selected_rule_follows_the_pre_registered_rates(recorded, prereg):
    cal = prereg["band_trigger"]["calibration"]
    rhos = [str(r).replace(".", "_") for r in cal["rho"]]
    primary = [value(recorded, f"primary_rho_{r}") for r in rhos]
    for outcome, rho in zip(primary, cal["rho"]):
        assert outcome["rho"] == rho
        assert outcome["reps"] == cal["reps"]
        assert outcome["surrogates"] == cal["surrogates_per_rep"]
        assert outcome["max_count"] == cal["max_count_per_rep"]
        assert outcome["seed"] == cal["seed"]
        assert outcome["rate"] == outcome["rejections"] / outcome["reps"]
    primary_rates = [o["rate"] for o in primary]
    for r, outcome in zip(rhos, primary):
        assert value(recorded, f"rate_rho_{r}") == outcome["rate"]

    needs_rerun = any(rate > cal["max_rejection_rate"] for rate in primary_rates)
    assert value(recorded, "primary_passes") is (not needs_rerun)
    assert value(recorded, "fallback_rerun") is needs_rerun
    fallback_rates = None
    if needs_rerun:
        fallback = [value(recorded, f"fallback_rho_{r}") for r in rhos]
        for outcome, rho in zip(fallback, cal["rho"]):
            assert outcome["rho"] == rho
            assert outcome["reps"] == cal["reps"]
            assert outcome["surrogates"] == cal["surrogates_per_rep"]
            assert outcome["max_count"] == cal["fallback_max_count_per_rep"]
            assert outcome["seed"] == cal["seed"]
        fallback_rates = [o["rate"] for o in fallback]
    else:
        assert all(value(recorded, f"fallback_rho_{r}") is None for r in rhos)

    rule, max_count = select_rule(primary_rates, fallback_rates, prereg)
    assert value(recorded, "selected_rule") == rule
    assert value(recorded, "max_count") == max_count
    assert rule in ("primary", "fallback", "not_determinable")


def test_the_rule_selection_itself_distinguishes_the_three_outcomes(prereg):
    """Teeth for the check above: the three pre-registered outcomes are told apart."""
    assert select_rule([0.05, 0.09], None, prereg) == ("primary", 99)
    assert select_rule([0.05, 0.10], [0.04, 0.09], prereg) == ("fallback", 49)
    assert select_rule([0.05, 0.10], [0.04, 0.10], prereg) == ("not_determinable", None)
    assert select_rule([0.30, 0.50], None, prereg) == ("not_determinable", None)


def test_n_prints_and_length_follow_from_the_committed_inputs(recorded, prereg):
    """N is the number of months from 2014-01 to the last complete month; length is 119 + N."""
    import pandas as pd
    from liqindex import pipeline
    from liqio import inputs
    from liqio.methodology_file import load_methodology

    params, _sha = load_methodology()
    series = [spec["series_id"] for spec in params["inputs"].values()]
    series += [m["series_id"] for m in params["dollar_index"]["members"]]
    history_end = pipeline.last_complete_month(inputs.load_observations(series), params)
    n_prints = (pd.Period(history_end, "M") - pd.Period("2014-01", "M")).n + 1
    assert value(recorded, "history_end") == history_end
    assert value(recorded, "n_prints") == n_prints
    assert value(recorded, "length") == 119 + n_prints


def test_the_notebook_ran_the_real_pipeline_and_printed_both_hashes_first(repo_root, recorded):
    cells_text = (repo_root / CELLS).read_text(encoding="utf-8")
    assert "score_from_signals" in cells_text
    assert "g2stats.calibrate(" in cells_text
    notebook = json.loads((repo_root / NOTEBOOK).read_text(encoding="utf-8"))
    code_cells = [c for c in notebook["cells"] if c["cell_type"] == "code"]
    assert "nbrun.print_hashes()" in "".join(code_cells[0]["source"])
    printed = "".join(
        "".join(o.get("text", "")) for o in code_cells[0].get("outputs", []) if o.get("output_type") == "stream"
    )
    assert recorded["preregistered_sha256"] in printed
    assert recorded["methodology_sha256"] in printed
    assert printed.count("sha256") >= 2


def test_every_recorded_value_names_an_executed_code_cell_of_the_notebook(repo_root, recorded):
    notebook = json.loads((repo_root / NOTEBOOK).read_text(encoding="utf-8"))
    executed = {c["id"] for c in notebook["cells"] if c["cell_type"] == "code" and c.get("execution_count")}
    assert recorded["vintage"] == "current vintage"
    for key, entry in recorded["values"].items():
        assert entry["cell"] in executed, f"{key} cites {entry['cell']}, which is not an executed code cell"
