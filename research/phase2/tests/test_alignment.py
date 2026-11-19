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
from pathlib import Path

import pytest

import alignment
from alignment import first_return_month, last_day, month_add, preliminary_date, window
from liqio.methodology_file import load_methodology
from liqindex.modes import published_on

# Loading refuses a changed methodology file before any date is computed (T-3-11).
PARAMS, _SHA = load_methodology()

GOLDEN = "tests/golden/gli-v1.0/real/expected_monthly.csv"
HORIZONS = (1, 3, 6, 12)
LAGS = tuple(range(7))
# Split months are planted test arguments here; the protocol fixes them for the real run.
IS_END, OOS_START = "2018-12", "2019-01"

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
    bad = {
        "inputs": {"x": {"series_id": "X", "frequency": "quarterly", "publication": {"lag_days": 0, "from": "period_end"}}},
        "fx_series": {},
    }
    with pytest.raises(ValueError, match="quarterly"):
        preliminary_date("2014-01", bad)


# -- every print, every lag and horizon ------------------------------------------------


@pytest.fixture(scope="module")
def prints(repo_root):
    """The official print months of the frozen golden history (the ``period`` and ``official`` columns only)."""
    with (repo_root / GOLDEN).open(newline="", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    return [r["period"] for r in rows if r["official"] == "true"]


def test_there_are_153_official_prints_from_2014_01_to_2026_09(prints):
    assert len(prints) == 153
    assert prints[0] == "2014-01" and prints[-1] == "2026-09"
    assert prints == [month_add("2014-01", i) for i in range(153)]


def test_the_preliminary_date_is_the_27th_of_the_next_month_and_the_maximum(prints):
    for month in prints:
        pre = preliminary_date(month, PARAMS)
        nxt = month_add(month, 1)
        assert pre == date(int(nxt[:4]), int(nxt[5:7]), 27), month
        # It is at least every individual publication date for that month (it is the maximum).
        for spec in PARAMS["inputs"].values():
            obs = alignment._observation(spec, spec["series_id"], month)
            assert pre >= published_on(spec["series_id"], obs, PARAMS), (month, spec["series_id"])
        for sid, spec in PARAMS["fx_series"].items():
            obs = alignment._observation(spec, sid, month)
            assert pre >= published_on(sid, obs, PARAMS), (month, sid)


def test_every_window_starts_after_the_preliminary_date_and_skips_m_and_m_plus_1(prints):
    checked = 0
    for month in prints:
        pre = preliminary_date(month, PARAMS)
        for lag in LAGS:
            for h in HORIZONS:
                start, end = window(month, lag, h)
                assert start == month_add(month, 2 + lag)
                assert end == month_add(month, 1 + lag + h)
                assert alignment._index(end) - alignment._index(start) + 1 == h
                first_day = date(int(start[:4]), int(start[5:7]), 1)
                assert first_day > pre, (month, lag, h)
                months = {month_add(start, i) for i in range(h)}
                assert month not in months and month_add(month, 1) not in months
                checked += 1
    assert checked == 153 * 7 * 4


# -- the purged split ----------------------------------------------------------------


def _purged(month, lag, h):
    return alignment.split_purged(month, lag, h, is_end=IS_END, oos_start=OOS_START)


def test_split_purged_labels():
    assert _purged("2019-01", 0, 12) == "out_of_sample"
    assert _purged("2026-09", 6, 12) == "out_of_sample"
    # Window M+2 .. M+13 ends on or before 2018-12 when M <= 2017-11.
    assert _purged("2017-11", 0, 12) == "in_sample"
    assert _purged("2017-12", 0, 12) == "embargo"
    assert _purged("2018-12", 0, 1) == "embargo"
    # h = 1, lag 0: the window ends at M+2, so M = 2018-10 is in sample and 2018-11 is embargo.
    assert _purged("2018-10", 0, 1) == "in_sample"
    assert _purged("2018-11", 0, 1) == "embargo"


def test_split_unpurged_labels():
    assert alignment.split_unpurged("2018-12", is_end=IS_END) == "in_sample"
    assert alignment.split_unpurged("2014-01", is_end=IS_END) == "in_sample"
    assert alignment.split_unpurged("2019-01", is_end=IS_END) == "out_of_sample"


def test_cell_prints_keeps_prints_whose_window_ends_on_or_before_the_end_month(prints):
    kept = alignment.cell_prints(prints, 0, 12, "2026-09")
    assert kept[0] == "2014-01" and kept[-1] == "2025-08"
    assert len(kept) == 140
    assert all(window(m, 0, 12)[1] <= "2026-09" for m in kept)
    assert alignment.cell_prints(prints, 6, 12, "2026-09")[-1] == "2025-02"


# Research count table at the planted end month 2026-09 (03-RESEARCH Pattern 2):
# (h, lag) -> (full, in-sample unpurged, in-sample purged, out-of-sample).
COUNT_TABLE = {
    (1, 0): (151, 60, 58, 91),
    (3, 0): (149, 60, 56, 89),
    (6, 0): (146, 60, 53, 86),
    (12, 0): (140, 60, 47, 80),
    (1, 6): (145, 60, 52, 85),
    (12, 6): (134, 60, 41, 74),
}


@pytest.mark.parametrize(("h", "lag"), sorted(COUNT_TABLE))
def test_counts_match_the_research_table_at_the_planted_end_month(prints, h, lag):
    full, unpurged, purged, oos = COUNT_TABLE[(h, lag)]
    got = alignment.counts(prints, lag, h, "2026-09", is_end=IS_END, oos_start=OOS_START)
    assert set(got) == {"full", "in_sample_unpurged", "in_sample_purged", "embargo", "out_of_sample"}
    assert got["full"] == full
    assert got["in_sample_unpurged"] == unpurged
    assert got["in_sample_purged"] == purged
    assert got["out_of_sample"] == oos
    assert got["full"] == got["in_sample_purged"] + got["embargo"] + got["out_of_sample"]


# -- import boundary -----------------------------------------------------------------

ALLOWED = frozenset({"__future__", "calendar", "datetime", "typing", "liqindex"})
FORBIDDEN = frozenset(
    {
        "os", "sys", "pathlib", "io", "socket", "httpx", "httpx2", "urllib", "recorder", "clients",
        "returns_loader", "numpy", "pandas", "scipy", "statsmodels",
    }
)
FORBIDDEN_CALLS = frozenset({"open", "__import__"})


def forbidden_imports(paths):
    """Violations (``"<file>:<line>: <what>"``) in the given Python files; empty means clean."""
    violations = []
    for path in sorted(paths):
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                roots = [a.name.split(".")[0] for a in node.names]
            elif isinstance(node, ast.ImportFrom):
                roots = [] if node.level else [(node.module or "").split(".")[0]]
            else:
                roots = []
            for root in roots:
                if root in FORBIDDEN:
                    violations.append(f"{path.name}:{node.lineno}: imports forbidden module {root}")
                elif root not in ALLOWED:
                    violations.append(f"{path.name}:{node.lineno}: imports {root}, which is not on the allowed list")
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in FORBIDDEN_CALLS:
                violations.append(f"{path.name}:{node.lineno}: calls {node.func.id}()")
    return violations


def test_alignment_import_boundary_is_clean():
    assert forbidden_imports([Path(alignment.__file__)]) == []


@pytest.mark.parametrize(
    "source",
    [
        "import pathlib\n",
        "from returns_loader import load\n",
        "import numpy as np\n",
        "from os import path\n",
        "x = open('f')\n",
        "import json\n",
    ],
)
def test_a_planted_module_fails_the_import_boundary(tmp_path, source):
    planted = tmp_path / "planted.py"
    planted.write_text(source, encoding="utf-8")
    assert forbidden_imports([planted]) != []
