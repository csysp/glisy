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


# -- all four print months (task 2) ----------------------------------------------------


def test_expected_json_covers_the_four_print_months_with_every_column(expected, computed):
    assert sorted(expected["months"]) == PRINT_MONTHS
    for month in PRINT_MONTHS:
        entries = expected["months"][month]
        assert set(entries) == set(STAGE_ONE + STAGE_TWO), month
        assert set(entries) == set(computed[month]), month
        for column, entry in entries.items():
            assert set(entry) == {"value", "derivation"}, (month, column)
            assert len(entry["derivation"]) > 10, (month, column)
        # both weight variants carry their own second stage, and weight_sensitive is a flag
        for suffix in ("w45_35_20", "equal"):
            assert isinstance(entries[f"C_{suffix}"]["value"], float)
            assert entries[f"band_{suffix}"]["value"] in ("Crunch", "Tightening", "Neutral", "Expanding", "Abundant")
        assert isinstance(entries["weight_sensitive"]["value"], bool)
    sensitive = [expected["months"][m]["weight_sensitive"]["value"] for m in PRINT_MONTHS]
    assert True in sensitive and False in sensitive  # both outcomes are pinned


def test_the_oracle_reproduces_all_four_print_months_and_the_support_months(expected, computed):
    assert sorted(expected["support_months"]) == ["2020-01", "2020-02", "2020-03", "2020-04", "2020-05"]
    problems = []
    for month in PRINT_MONTHS:
        problems += compare_month(month, computed[month], expected["months"][month])
    for month, want in expected["support_months"].items():
        problems += compare_month(month, computed[month], want)
    assert problems == []


def test_the_hand_tier_pins_a_clip_a_mad_zero_window_and_an_even_median(expected):
    months = expected["months"]
    clipped = [
        (m, c)
        for m in PRINT_MONTHS
        for c in ("z1", "z2", "z3", "Z", "Z_w45_35_20", "Z_equal")
        if abs(months[m][c]["value"]) == 3.0
    ]
    assert ("2020-06", "z2") in clipped
    # a flagged MAD-zero window: the synthetic dollar index is constant up to 2020-06
    assert months["2020-06"]["mad_zero3"]["value"] is True
    assert months["2020-06"]["z3"]["value"] == 0.0
    assert months["2020-06"]["mad3"]["value"] == 0.0
    # every window holds 4 values, so every median is the mean of the two middle values
    for month in PRINT_MONTHS:
        for column in ("med1", "med2", "med3"):
            assert "median of 4 values = (second + third) / 2" in months[month][column]["derivation"], (month, column)
        assert "median of 4 values = (" in months[month]["medC"]["derivation"]
    # the mean of five Wednesdays is in the tier (2020-07 and 2020-09 have five)
    assert "/ 5" in months["2020-07"]["agg.toy_us_cb"]["derivation"]


def test_a_changed_input_changes_the_oracle_output_and_fails_the_comparison(hand, params, expected, tmp_path):
    """Non-vacuity: the comparison has teeth, and the aggregation and dollar-index rules are exercised."""
    original = (hand / "inputs.csv").read_text(encoding="utf-8")
    cases = {
        "a Wednesday value": ("toy_us_cb,2020-06-10,105.0", "toy_us_cb,2020-06-10,105.5", "agg.toy_us_cb"),
        "a native monthly value": ("toy_us_m2,2020-05,205.0", "toy_us_m2,2020-05,205.5", "agg.toy_us_m2"),
        "a rate on a complete day": ("toy_fx_jpy,2020-07-02,26.265625", "toy_fx_jpy,2020-07-02,27.265625", "D"),
    }
    all_months = {**expected["support_months"], **expected["months"]}
    for label, (old, new, column) in cases.items():
        assert old in original, label
        copy = tmp_path / "inputs.csv"
        copy.write_text(original.replace(old, new), encoding="utf-8")
        changed = plain_oracle.compute(plain_oracle.read_long_csv(copy), params, end=END)
        month = old.split(",")[1][:7]
        assert changed[month][column] != all_months[month][column]["value"], label
        problems = []
        for m in PRINT_MONTHS:
            problems += compare_month(m, changed[m], expected["months"][m])
        assert problems, f"changing {label} did not fail the comparison"
    # a day with only one of the two rates must not feed the index: deleting those rows changes nothing
    orphans = ("toy_fx_eur,2020-03-09,2.0", "toy_fx_jpy,2020-03-10,80.0")
    lines = [ln for ln in original.splitlines() if ln not in orphans]
    assert len(lines) == len(original.splitlines()) - 2
    copy = tmp_path / "inputs_no_orphans.csv"
    copy.write_text("\n".join(lines) + "\n", encoding="utf-8")
    again = plain_oracle.compute(plain_oracle.read_long_csv(copy), params, end=END)
    for m in PRINT_MONTHS:
        assert compare_month(m, again[m], expected["months"][m]) == []
