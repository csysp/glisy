"""The shared tolerant comparator (V-12; D-19).

One comparator serves every golden and test comparison: floats within relative 1e-9 and
absolute 1e-12, bands and flags exactly, and the one-decimal headline exactly except
within 1e-9 of a rounding boundary (where a different architecture may round the other way).
"""

from __future__ import annotations

import math

import pytest

from liqindex import compare


def test_tolerances_are_the_pinned_values():
    assert compare.REL_TOL == 1e-9
    assert compare.ABS_TOL == 1e-12
    assert compare.BOUNDARY_TOL == 1e-9


def test_close_relative_and_absolute_tolerance():
    assert compare.close(1.0, 1.0 + 5e-10)
    assert not compare.close(1.0, 1.0 + 2e-9)
    assert compare.close(0.0, 5e-13)
    assert not compare.close(0.0, 5e-12)
    assert compare.close(1e6, 1e6 * (1 + 5e-10))
    assert not compare.close(1e6, 1e6 * (1 + 2e-9))
    # the reference value is the second argument, as the tolerance formula says
    assert compare.close(100.0, 100.0 + 5e-8)
    assert not compare.close(100.0, 100.0 + 5e-7)


def test_close_missing_values():
    assert compare.close(None, None)
    assert compare.close(math.nan, None)
    assert compare.close(math.nan, math.nan)
    assert not compare.close(None, 1.0)
    assert not compare.close(1.0, math.nan)
    assert not compare.close(0.0, None)


def test_close_custom_tolerances():
    assert compare.close(1.0, 1.0 + 1e-6, rel=1e-5)
    assert not compare.close(1.0, 1.0 + 1e-6, rel=1e-9, abs_=0.0)


def test_compare_rows_reports_every_difference_as_text():
    expected = {"score": 50.0, "band": "Neutral", "mad_zero1": False, "display": "50.0", "extra": 1.0}
    same = dict(expected, score=50.0 + 1e-11, extra=1.0 + 1e-12)
    assert compare.compare_rows(expected, same, exact_keys=("band", "mad_zero1", "display"), float_keys=("score", "extra")) == []

    wrong = dict(same, band="Expanding", mad_zero1=True, score=50.5)
    problems = compare.compare_rows(
        expected, wrong, exact_keys=("band", "mad_zero1", "display"), float_keys=("score", "extra")
    )
    assert sorted(p.split(":")[0] for p in problems) == ["band", "mad_zero1", "score"]
    assert "band: expected Neutral got Expanding" in problems
    assert any(p.startswith("score: expected 50.0 got 50.5") for p in problems)


def test_compare_rows_bands_and_flags_have_no_tolerance():
    expected = {"band": "Tightening", "flag": 1}
    # a float key near equal passes, an exact key that differs at all does not
    assert compare.compare_rows({"v": 1.0}, {"v": 1.0 + 1e-10}, exact_keys=(), float_keys=("v",)) == []
    assert compare.compare_rows(expected, {"band": "Crunch", "flag": 1}, exact_keys=("band", "flag"), float_keys=()) == [
        "band: expected Tightening got Crunch"
    ]
    assert compare.compare_rows({"flag": 1}, {"flag": 1.0 + 1e-12}, exact_keys=("flag",), float_keys=()) != []


def test_compare_rows_missing_values_and_missing_keys():
    nan = math.nan
    assert compare.compare_rows({"a": nan, "b": None}, {"a": None, "b": nan}, exact_keys=("b",), float_keys=("a",)) == []
    out = compare.compare_rows({"a": 1.0}, {"a": nan}, exact_keys=(), float_keys=("a",))
    assert len(out) == 1 and out[0].startswith("a: expected 1.0 got")
    out = compare.compare_rows({"a": 1.0}, {}, exact_keys=(), float_keys=("a",))
    assert len(out) == 1 and out[0].startswith("a: expected 1.0 got")


def test_display_equal_exact_away_from_rounding_boundaries():
    assert compare.display_equal("49.9", 49.9)
    assert compare.display_equal("50.0", 50.0)
    assert not compare.display_equal("49.9", 49.8)
    assert not compare.display_equal("49.9", 49.96)


def test_display_equal_within_boundary_tolerance_of_a_rounding_boundary():
    # 49.95 is the boundary between "49.9" and "50.0"; 1e-11 above it rounds to 50.0 here
    assert compare.display_equal("49.9", 49.95000000001)
    assert compare.display_equal("50.0", 49.95000000001)
    assert compare.display_equal("50.0", 49.94999999999)
    assert compare.display_equal("49.9", 49.94999999999)
    # 1e-8 away is outside the boundary tolerance: only the exact rounding counts
    assert not compare.display_equal("49.9", 49.95000001)
    assert compare.display_equal("50.0", 49.95000001)
    # another boundary, and the two ends of the scale
    assert compare.display_equal("16.0", 16.05000000001)
    assert compare.display_equal("16.1", 16.05000000001)
    assert compare.display_equal("100.0", 100.0)
    assert not compare.display_equal("99.9", 100.0)


def test_display_equal_missing():
    assert compare.display_equal(None, math.nan)
    assert not compare.display_equal("50.0", math.nan)
    assert not compare.display_equal(None, 50.0)


@pytest.mark.parametrize("expected,actual", [("0.0", 0.0), ("0.1", 0.1), ("31.0", 31.0), ("69.0", 69.0)])
def test_display_equal_exact_cases(expected, actual):
    assert compare.display_equal(expected, actual)
