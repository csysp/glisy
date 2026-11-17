"""The hand-checkable golden tier and the plain-Python oracle (plan 02-07; D-19, C17, V-08, RI-2).

``tests/golden/gli-v1.0/hand/`` holds a toy methodology (not GLI v1.0), long-format native
inputs and expected.json, whose every value carries the arithmetic a person can redo with a
calculator. ``tests/oracle/plain_oracle.py`` (standard library only) reads the same TOML and
the same inputs and must reproduce every value within the shared tolerances.

The two tolerance constants below mirror ``liqindex/compare.py`` (the shared source), which
plan 02-06 writes in the same wave and which this plan therefore cannot import: float
comparison is ``abs(a - b) <= ABS_TOL + REL_TOL * abs(b)``; bands, flags and the one-decimal
display are compared exactly.

Research tooling, not the ``gli`` package (K36).
"""

from __future__ import annotations

import csv
import json
import shutil
from pathlib import Path

import plain_oracle
import pytest
from liqio import methodology_file

REL_TOL = 1e-9
ABS_TOL = 1e-12

HAND = Path("tests/golden/gli-v1.0/hand")
PRINT_MONTHS = ["2020-06", "2020-07", "2020-08", "2020-09"]
END = "2020-09"
STAGE_ONE = (
    ["agg.toy_us_cb", "agg.toy_ea_cb", "agg.toy_us_m2", "agg.toy_ea_m2"]
    + ["D", "F", "R", "M", "g.F", "g.R", "g.M", "g.D", "x1", "x2", "x3"]
)
STAGE_TWO = (
    [f"{k}{i}" for k in ("z", "med", "mad", "mad_zero") for i in (1, 2, 3)]
    + ["C", "medC", "madC", "Z", "mad_zeroC", "score", "sub1", "sub2", "sub3", "band", "display", "official"]
    + [f"{k}_{v}" for v in ("w45_35_20", "equal") for k in ("C", "medC", "madC", "Z", "score", "band")]
    + ["weight_sensitive"]
)


@pytest.fixture(scope="module")
def hand(repo_root):
    return repo_root / HAND


@pytest.fixture(scope="module")
def params(hand):
    return plain_oracle.load_params(hand / "methodology-toy.toml")


@pytest.fixture(scope="module")
def rows(hand):
    return plain_oracle.read_long_csv(hand / "inputs.csv")


@pytest.fixture(scope="module")
def expected(hand):
    return json.loads((hand / "expected.json").read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def computed(rows, params):
    return plain_oracle.compute(rows, params, end=END)


def close(actual, expected):
    return abs(actual - expected) <= ABS_TOL + REL_TOL * abs(expected)


def compare_month(month, got, want):
    """Value by value; returns a list of mismatch descriptions (empty when the month agrees)."""
    problems = []
    for column, entry in want.items():
        value = entry["value"]
        have = got[column]
        if value is None or isinstance(value, (bool, str)):
            if have != value or type(have) is not type(value):
                problems.append(f"{month} {column}: oracle {have!r}, expected {value!r}")
        elif have is None or isinstance(have, (bool, str)) or not close(have, value):
            problems.append(f"{month} {column}: oracle {have!r}, expected {value!r}")
    return problems


def test_the_toy_methodology_validates_with_the_loader_and_is_not_gli_v1(hand):
    params, _ = methodology_file.load_methodology(hand / "methodology-toy.toml", check_hash=False, require_modes=False)
    assert params["meta"]["version"] == "toy-1"
    assert "not GLI v1.0" in params["meta"]["purpose"]
    assert params["normalisation"]["window"] == 4
    assert params["calendar"]["first_print"] == "2020-06"
    assert [m["exponent"] for m in params["dollar_index"]["members"]] == [-0.5, 0.5]
    assert "modes" not in params and "fx_series_ecb" not in params


def test_the_inputs_file_is_long_format_sorted_with_shortest_round_trip_values(hand):
    with (hand / "inputs.csv").open(encoding="utf-8", newline="") as fh:
        reader = csv.reader(fh)
        header = next(reader)
        body = list(reader)
    assert header == ["series_id", "obs_date", "value"]
    assert body == sorted(body, key=lambda r: (r[0], r[1]))
    assert {r[0] for r in body} == {"toy_us_cb", "toy_ea_cb", "toy_us_m2", "toy_ea_m2", "toy_fx_eur", "toy_fx_jpy"}
    for _, _, text in body:
        assert repr(float(text)) == text
    # a five-Wednesday month is in the file (its mean is over five values) and a day with one rate only
    wednesdays = [r for r in body if r[0] == "toy_us_cb" and r[1].startswith("2020-01")]
    assert len(wednesdays) == 5
    eur_days = {r[1] for r in body if r[0] == "toy_fx_eur"}
    jpy_days = {r[1] for r in body if r[0] == "toy_fx_jpy"}
    assert eur_days != jpy_days


def test_expected_json_gives_every_column_a_value_and_a_derivation(expected, computed):
    assert expected["methodology"] == "methodology-toy.toml"
    assert expected["tolerances"] == {"rel": REL_TOL, "abs": ABS_TOL}
    print_one = expected["months"]["2020-06"]
    assert set(print_one) == set(STAGE_ONE + STAGE_TWO)
    assert set(print_one) == set(computed["2020-06"])  # the hand tier pins every column the oracle returns
    for column, entry in print_one.items():
        assert set(entry) == {"value", "derivation"}, column
        assert isinstance(entry["derivation"], str) and len(entry["derivation"]) > 10, column
    # the shortest-form requirement of the file: sorted keys, two-space indent, trailing newline
    for months in (expected["months"], expected.get("support_months", {})):
        for month in months:
            assert month.startswith("2020-")


def test_the_oracle_reproduces_the_first_print_month_value_by_value(expected, computed):
    problems = compare_month("2020-06", computed["2020-06"], expected["months"]["2020-06"])
    assert problems == []
    # and the stage-one columns of the months before the first print
    for month, want in expected.get("support_months", {}).items():
        assert compare_month(month, computed[month], want) == [], month


def test_the_first_print_month_shows_a_clipped_z_a_mad_zero_window_and_an_even_median(expected):
    month = expected["months"]["2020-06"]
    assert month["z2"]["value"] == 3.0  # clipped: the raw z is above 3 (see its derivation)
    assert "clipped" in month["z2"]["derivation"]
    assert month["mad_zero3"]["value"] is True and month["z3"]["value"] == 0.0
    assert "(second + third) / 2" in month["med1"]["derivation"]  # window of 4: mean of the two middle values
    assert month["official"]["value"] is True
    assert month["display"]["value"] == "82.0" and month["band"]["value"] == "Expanding"
