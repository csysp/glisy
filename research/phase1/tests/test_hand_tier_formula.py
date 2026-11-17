"""The formula against the hand-checkable golden tier (plan 02-08; V-08, D-19).

``tests/golden/gli-v1.0/hand/expected.json`` holds values whose arithmetic a person can redo
with a calculator (plan 02-07), for the toy methodology (window 4, two-member dollar index).
The oracle reproduces them in ``test_oracle_hand.py``; here the pandas and numpy formula
(``liqindex``) must reproduce every value of the four print months 2020-06 to 2020-09 and of
the five support months 2020-01 to 2020-05 (stage-one columns), within relative 1e-9 and
absolute 1e-12 (floats), with bands, flags, display text, ``official`` and ``weight_sensitive``
exact.

Research tooling, not the ``gli`` package (K36).
"""

from __future__ import annotations

import json
from pathlib import Path

import goldens
import pytest
from liqindex import compare, pipeline
from liqio.methodology_file import load_methodology

HAND = Path("tests/golden/gli-v1.0/hand")
END = "2020-09"


@pytest.fixture(scope="module")
def toy(repo_root):
    params, _digest = load_methodology(repo_root / HAND / "methodology-toy.toml", check_hash=False, require_modes=False)
    return params


@pytest.fixture(scope="module")
def expected(repo_root):
    return json.loads((repo_root / HAND / "expected.json").read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def computed(repo_root, toy):
    obs = goldens.read_inputs(repo_root / HAND / "inputs.csv")
    frame = pipeline.compute_monthly(obs, toy, end=END)
    return dict(goldens.frame_to_records(frame)), frame


def _check(month, entries, record):
    want = {name: entry["value"] for name, entry in entries.items()}
    exact_keys, float_keys = goldens.comparison_keys(list(want))
    return [f"{month} {m}" for m in compare.compare_rows(want, record, exact_keys=exact_keys, float_keys=float_keys)]


def test_the_toy_methodology_drives_the_formula_with_a_window_of_four(toy, computed):
    _records, frame = computed
    assert toy["normalisation"]["window"] == 4
    assert list(frame.columns) == pipeline.stage_columns(toy)
    assert str(frame.index[0]) == toy["calendar"]["inputs_start"] and str(frame.index[-1]) == END


def test_the_formula_reproduces_every_value_of_the_four_print_months(expected, computed):
    records, _frame = computed
    assert expected["tolerances"] == {"rel": compare.REL_TOL, "abs": compare.ABS_TOL}  # the hand tier uses the shared tolerances
    assert list(expected["months"]) == ["2020-06", "2020-07", "2020-08", "2020-09"]
    problems = []
    checked = 0
    for month, entries in expected["months"].items():
        problems += _check(month, entries, records[month])
        checked += len(entries)
    assert checked == 4 * 52
    assert not problems, "\n".join(problems[:20])


def test_the_formula_reproduces_the_stage_one_values_of_the_support_months(expected, computed):
    records, _frame = computed
    problems = []
    for month, entries in expected["support_months"].items():
        problems += _check(month, entries, records[month])
    assert list(expected["support_months"]) == ["2020-01", "2020-02", "2020-03", "2020-04", "2020-05"]
    assert not problems, "\n".join(problems[:20])


def test_the_hand_tier_pins_the_rules_the_formula_must_keep(expected, computed):
    """Read from expected.json (derived by hand), then required of the formula: clip, MAD zero, bands, display."""
    records, _frame = computed
    months = {m: {k: v["value"] for k, v in e.items()} for m, e in expected["months"].items()}
    assert months["2020-06"]["z2"] == 3.0 and records["2020-06"]["z2"] == 3.0  # clipped
    assert months["2020-06"]["mad_zero3"] is True and records["2020-06"]["mad_zero3"] is True and records["2020-06"]["z3"] == 0.0
    assert months["2020-07"]["mad_zero3"] is True and records["2020-07"]["z3"] == 0.0
    assert [records[m]["display"] for m in months] == ["82.0", "94.9", "90.9", "16.0"]
    assert [records[m]["weight_sensitive"] for m in months] == [True, False, False, True]
    assert records["2020-09"]["band"] == "Tightening" and records["2020-06"]["band"] == "Expanding"


def test_a_changed_hand_input_changes_the_formula_so_the_comparison_cannot_pass_vacuously(repo_root, toy, expected):
    obs = goldens.read_inputs(repo_root / HAND / "inputs.csv")
    row = obs.index[(obs["series_id"] == "toy_ea_m2") & (obs["obs_date"] == "2020-05")][0]
    obs.loc[row, "value"] = obs.loc[row, "value"] * 1.01
    records = dict(goldens.frame_to_records(pipeline.compute_monthly(obs, toy, end=END)))
    problems = []
    for month, entries in expected["months"].items():
        problems += _check(month, entries, records[month])
    assert problems and any("agg.toy_ea_m2" in p or "M:" in p for p in problems)
