"""Information set, windows and purged split for brief phase 2 (D-08, D-16, T-3-10 to T-3-12).

The Preliminary date of a print is computed from the frozen methodology file's publication rules
(never typed); the first admissible return month is M+2 and the window for lag ``l`` and horizon
``h`` is the return months M+2+l .. M+1+l+h. The module under test is pure: split months, lags and
horizons reach it as arguments. The tests read files (the module may not).
Research tooling for brief phase 2, not the ``gli`` package (K36).
"""

from __future__ import annotations

import ast
import csv
from datetime import date

import pytest

import alignment
from alignment import first_return_month, last_day, month_add, preliminary_date, window
from liqio.methodology_file import load_methodology
from liqindex.modes import published_on

# Loading refuses a changed methodology file before any date is computed (T-3-11).
PARAMS, _SHA = load_methodology()

# -- tracer: print 2014-01 ----------------------------------------------------------


def test_preliminary_date_of_the_first_print_is_the_27th_of_the_next_month():
    assert preliminary_date("2014-01", PARAMS) == date(2014, 2, 27)


def test_first_return_month_and_windows_of_the_first_print():
    assert first_return_month("2014-01") == "2014-03"
    assert window("2014-01", 0, 1) == ("2014-03", "2014-03")
    assert window("2014-01", 1, 12) == ("2014-04", "2015-03")


def test_month_arithmetic_and_last_day():
    assert month_add("2014-11", 3) == "2015-02"
    assert month_add("2014-01", 0) == "2014-01"
    assert month_add("2014-12", 1) == "2015-01"
    assert month_add("2015-02", -2) == "2014-12"
    assert last_day("2016-02") == date(2016, 2, 29)
    assert last_day("2015-02") == date(2015, 2, 28)
    assert last_day("2014-12") == date(2014, 12, 31)


def test_window_rejects_a_negative_lag_and_a_zero_horizon():
    with pytest.raises(ValueError):
        window("2014-01", -1, 1)
    with pytest.raises(ValueError):
        window("2014-01", 0, 0)


def test_an_unknown_frequency_is_named_in_the_error():
    bad = {"inputs": {"x": {"series_id": "X", "frequency": "quarterly", "publication": {"lag_days": 0, "from": "period_end"}}}, "fx_series": {}}
    with pytest.raises(ValueError, match="quarterly"):
        preliminary_date("2014-01", bad)
