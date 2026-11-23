"""Release-date arithmetic of ``gli.core.calendar`` (plan 04-08, D-05, D-23).

The Preliminary date is checked against the Phase 2 alignment module for every print month, and the
two backstops and the backfill Final date against the rules in the plan. The research module is
imported by this test only; ``gli.core.calendar`` imports no research code.
"""

from __future__ import annotations

import ast
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

import alignment
import pytest

from gli.core import calendar
from gli.core.methodology import load_methodology


@pytest.fixture(scope="module")
def params(pytestconfig):
    return load_methodology(pytestconfig.rootpath / "methodology" / "gli-v1.0.toml")[0]


def _months(first: str, last: str):
    month = first
    while month <= last:
        yield month
        month = calendar.month_add(month, 1)


# -- months and Mondays ----------------------------------------------------------------------


def test_month_add_crosses_year_ends_in_both_directions():
    assert calendar.month_add("2025-11", 1) == "2025-12"
    assert calendar.month_add("2025-11", 2) == "2026-01"
    assert calendar.month_add("2026-01", -1) == "2025-12"
    assert calendar.month_add("2026-01", -13) == "2024-12"
    assert calendar.month_add("2026-09", 0) == "2026-09"


@pytest.mark.parametrize(
    ("month", "expected"),
    [
        ("2025-11", date(2025, 11, 3)),
        ("2026-06", date(2026, 6, 1)),
        ("2026-02", date(2026, 2, 2)),
        ("2025-09", date(2025, 9, 1)),
        ("2026-01", date(2026, 1, 5)),
        ("2025-12", date(2025, 12, 1)),
    ],
)
def test_first_monday_of_several_months(month, expected):
    assert calendar.first_monday(month) == expected


def test_first_monday_is_a_monday_in_the_first_week_for_every_month_to_2035():
    for month in _months("2013-12", "2035-12"):
        monday = calendar.first_monday(month)
        assert monday.weekday() == 0
        assert 1 <= monday.day <= 7
        assert calendar.month_of(monday) == month


def test_last_day_handles_leap_years_and_december():
    assert calendar.last_day("2024-02") == date(2024, 2, 29)
    assert calendar.last_day("2025-02") == date(2025, 2, 28)
    assert calendar.last_day("2025-12") == date(2025, 12, 31)


# -- ISO weeks -------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("day", "key"),
    [
        (date(2024, 12, 30), "2025-W01"),  # the Monday that opens ISO 2025
        (date(2025, 1, 5), "2025-W01"),
        (date(2021, 1, 3), "2020-W53"),  # a Sunday that still belongs to ISO 2020
        (date(2026, 1, 1), "2026-W01"),
        (date(2025, 11, 17), "2025-W47"),
        (date(2025, 12, 31), "2026-W01"),
    ],
)
def test_iso_week_keys_across_a_year_boundary(day, key):
    assert calendar.iso_week_key(day) == key


def test_week_monday_is_the_monday_of_the_same_iso_week():
    for offset in range(800):
        day = date(2024, 1, 1) + timedelta(days=offset)
        monday = calendar.week_monday(day)
        assert monday.weekday() == 0
        assert 0 <= (day - monday).days <= 6
        assert calendar.iso_week_key(monday) == calendar.iso_week_key(day)


# -- Monday 08:25 New York ---------------------------------------------------------------------


def test_nowcast_release_is_1325z_in_winter_and_1225z_in_summer():
    winter = calendar.nowcast_release(date(2026, 1, 5))
    summer = calendar.nowcast_release(date(2026, 7, 6))
    assert winter.utcoffset() is not None and summer.utcoffset() is not None
    assert winter.astimezone(UTC) == datetime(2026, 1, 5, 13, 25, tzinfo=UTC)
    assert summer.astimezone(UTC) == datetime(2026, 7, 6, 12, 25, tzinfo=UTC)
    assert (winter.hour, winter.minute) == (8, 25)


@pytest.mark.parametrize(
    ("monday", "utc_hour"),
    [
        (date(2026, 3, 2), 13),  # the Monday before the spring change (8 March 2026)
        (date(2026, 3, 9), 12),  # the Monday after it
        (date(2026, 10, 26), 12),  # the Monday before the autumn change (1 November 2026)
        (date(2026, 11, 2), 13),  # the Monday after it
        (date(2025, 3, 10), 12),
        (date(2025, 11, 3), 13),
    ],
)
def test_nowcast_release_follows_both_dst_changes(monday, utc_hour):
    assert monday.weekday() == 0
    assert calendar.nowcast_release(monday).astimezone(UTC) == datetime(monday.year, monday.month, monday.day, utc_hour, 25, tzinfo=UTC)


# -- the Preliminary date and the backstops ----------------------------------------------------


def test_preliminary_date_equals_the_alignment_rule_for_every_print_month(params):
    months = list(_months("2013-12", "2026-09"))
    assert len(months) == 154
    for month in months:
        assert calendar.preliminary_date(month, params) == alignment.preliminary_date(month, params), month


def test_preliminary_date_is_the_27th_of_the_next_month_for_every_history_print(params):
    # K74: the date of all 153 prints (2014-01 to 2026-09) is the 27th of M+1, set by US and euro area M2.
    for month in _months("2014-01", "2026-09"):
        expected = calendar.last_day(month) + timedelta(days=27)
        assert calendar.preliminary_date(month, params) == expected, month


def test_the_backstops_are_the_first_mondays_of_m_plus_2_and_m_plus_3():
    assert calendar.preliminary_backstop("2025-10") == date(2025, 12, 1)
    assert calendar.final_backstop("2025-10") == date(2026, 1, 5)
    assert calendar.preliminary_backstop("2025-11") == date(2026, 1, 5)
    assert calendar.final_backstop("2025-11") == date(2026, 2, 2)
    for month in _months("2014-01", "2026-09"):
        assert calendar.preliminary_backstop(month) == calendar.first_monday(calendar.month_add(month, 2))
        assert calendar.final_backstop(month) == calendar.first_monday(calendar.month_add(month, 3))


def test_the_backstop_never_comes_before_the_normal_preliminary_date(params):
    for month in _months("2014-01", "2026-09"):
        assert calendar.preliminary_backstop(month) > calendar.preliminary_date(month, params)
        assert calendar.final_backstop(month) > calendar.preliminary_date(calendar.month_add(month, 1), params)


def test_backfill_final_asof_is_the_preliminary_date_of_the_next_month(params):
    for month in _months("2014-01", "2026-08"):
        assert calendar.backfill_final_asof(month, params) == calendar.preliminary_date(calendar.month_add(month, 1), params)
    assert calendar.backfill_final_asof("2025-10", params) == date(2025, 12, 27)


# -- no clock ----------------------------------------------------------------------------------


def test_calendar_and_planner_read_no_clock():
    src = Path(calendar.__file__).parents[1]
    for path in (src / "core" / "calendar.py", src / "planner.py"):
        if not path.exists():
            continue
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Attribute) and node.attr in {"now", "today", "utcnow", "time", "monotonic", "perf_counter"}:
                pytest.fail(f"{path.name}:{node.lineno}: reads a clock through .{node.attr}")
            if isinstance(node, (ast.Import, ast.ImportFrom)):
                names = [a.name for a in node.names] if isinstance(node, ast.Import) else [node.module or ""]
                assert "time" not in names, f"{path.name}:{node.lineno}: imports the time module"
