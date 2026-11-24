"""The pure planner: every status rule, both daylight-saving changes, the live_from guard, catch-up (RS-2, D-04).

``planner.due`` takes plain datetimes, a ``PlannerState`` and a completeness predicate, so each case
here is a state and an instant. America/New_York changes to summer time on 2026-03-08 and back on
2026-11-01: a Monday 08:25 ET is 12:25 UTC after the March change and 13:25 UTC after the November one.
"""

from __future__ import annotations

import datetime as dt

import pytest

from gli import planner
from gli.planner import DueItem, PlannerState

UTC = dt.UTC


def at(year, month, day, hour=15, minute=0) -> dt.datetime:
    return dt.datetime(year, month, day, hour, minute, tzinfo=UTC)


def never(_month: str) -> bool:
    return False


def complete_for(*months: str):
    done = set(months)
    return lambda month: month in done


def state(live_from="2025-01", stored=(), weeks=()) -> PlannerState:
    return PlannerState(live_from, frozenset(stored), frozenset(weeks))


def kinds(items, kind):
    return [item for item in items if item.kind == kind]


# -- nowcast: from Monday 08:25 ET, at both daylight-saving changes ----------------------------------


def test_nowcast_is_due_from_monday_0825_eastern_daylight_time():
    items = planner.due(at(2026, 3, 9, 12, 30), state(), never)  # Monday 08:30 EDT
    assert kinds(items, "nowcast") == [DueItem("nowcast", "2026-03", "2026-03-09", "weekly")]
    assert kinds(planner.due(at(2026, 3, 9, 12, 20), state(), never), "nowcast") == []  # 08:20 EDT


def test_nowcast_is_due_from_monday_0825_eastern_standard_time():
    items = planner.due(at(2026, 11, 2, 13, 30), state(), never)  # Monday 08:30 EST
    assert kinds(items, "nowcast") == [DueItem("nowcast", "2026-11", "2026-11-02", "weekly")]
    assert kinds(planner.due(at(2026, 11, 2, 13, 20), state(), never), "nowcast") == []  # 08:20 EST


def test_the_monday_instant_follows_the_clock_change():
    assert planner.monday_0825(dt.date(2026, 3, 2)) == at(2026, 3, 2, 13, 25)  # before the change: EST
    assert planner.monday_0825(dt.date(2026, 3, 9)) == at(2026, 3, 9, 12, 25)  # after: EDT
    assert planner.monday_0825(dt.date(2026, 10, 28)) == at(2026, 10, 26, 12, 25)  # a Wednesday maps to its Monday
    assert planner.monday_0825(dt.date(2026, 11, 3)) == at(2026, 11, 2, 13, 25)  # after the autumn change
    assert planner.first_monday(2026, 11) == dt.date(2026, 11, 2)
    assert planner.first_monday(2026, 12) == dt.date(2026, 12, 7)


def test_nowcast_is_made_at_most_once_per_eastern_week():
    week_48 = (2026, 48)
    tuesday = planner.due(at(2026, 11, 24), state(weeks=[week_48]), never)
    assert kinds(tuesday, "nowcast") == []
    assert [i.ref_period for i in kinds(planner.due(at(2026, 11, 24), state(), never), "nowcast")] == ["2026-11"]
    next_monday = planner.due(at(2026, 11, 30, 14, 0), state(weeks=[week_48]), never)
    assert [i.asof_date for i in kinds(next_monday, "nowcast")] == ["2026-11-30"]
    # Sunday night still belongs to the week: a second nowcast is not due until Monday 08:25
    sunday = planner.due(at(2026, 11, 30, 4, 0), state(weeks=[week_48]), never)  # Sunday 23:00 EST
    assert kinds(sunday, "nowcast") == []


def test_the_as_of_date_is_the_eastern_calendar_date_of_the_run_instant():
    late_monday = at(2026, 11, 24, 4, 30)  # Monday 2026-11-23, 23:30 EST
    assert planner.asof_date(late_monday) == dt.date(2026, 11, 23)
    (item,) = kinds(planner.due(late_monday, state(), never), "nowcast")
    assert item.asof_date == "2026-11-23" and item.ref_period == "2026-11"
    with pytest.raises(ValueError):
        planner.asof_date(dt.datetime(2026, 11, 24, 4, 30))  # noqa: DTZ001 - a naive clock is refused


def test_a_nowcast_reference_month_is_the_month_of_the_as_of_date():
    (item,) = kinds(planner.due(at(2026, 12, 1, 15), state(), never), "nowcast")  # a Tuesday
    assert item.ref_period == "2026-12" and item.asof_date == "2026-12-01"


# -- flash --------------------------------------------------------------------------------------------


def test_flash_is_due_from_the_first_monday_of_the_next_month_while_incomplete():
    before = planner.due(at(2026, 11, 2, 13, 20), state(), never)
    assert kinds(before, "flash") == []
    after = planner.due(at(2026, 11, 2, 13, 30), state(), never)
    assert kinds(after, "flash") == [DueItem("flash", "2026-10", "2026-11-02", "first_monday")]
    assert kinds(planner.due(at(2026, 11, 2, 13, 30), state(), complete_for("2026-10")), "flash") == []


def test_flash_is_skipped_once_a_preliminary_or_a_flash_of_the_month_is_stored():
    for stored in ({("flash", "2026-10")}, {("preliminary", "2026-10")}):
        assert kinds(planner.due(at(2026, 11, 10), state(stored=stored), never), "flash") == []


def test_flash_is_marked_late_a_week_or_more_after_the_first_monday():
    on_time = kinds(planner.due(at(2026, 11, 8, 15), state(), never), "flash")  # 6 days after Monday 11-02
    late = kinds(planner.due(at(2026, 11, 9, 15), state(), never), "flash")  # 7 days after
    assert [i.late for i in on_time] == [False]
    assert [i.late for i in late] == [True]


def test_flash_is_never_due_for_a_month_two_back():
    items = planner.due(at(2026, 12, 8, 14), state(live_from="2026-09"), never)
    assert [i.ref_period for i in kinds(items, "flash")] == ["2026-11"]


# -- preliminary and final ----------------------------------------------------------------------------


def test_preliminary_is_due_as_soon_as_the_month_is_complete():
    items = planner.due(at(2026, 11, 27, 15), state(live_from="2026-10"), complete_for("2026-10"))
    assert kinds(items, "preliminary") == [DueItem("preliminary", "2026-10", "2026-11-27", "complete")]
    assert kinds(items, "flash") == []  # the month is complete, so no flash


def test_preliminary_has_a_backstop_at_the_first_monday_of_the_second_month_after():
    live = state(live_from="2026-10")
    assert kinds(planner.due(at(2026, 12, 7, 13, 20), live, never), "preliminary") == []  # 08:20 EST
    items = planner.due(at(2026, 12, 7, 13, 30), live, never)
    assert kinds(items, "preliminary") == [DueItem("preliminary", "2026-10", "2026-12-07", "backstop")]


def test_preliminary_is_never_made_twice():
    live = state(live_from="2026-10", stored={("preliminary", "2026-10")})
    assert kinds(planner.due(at(2026, 12, 8, 15), live, complete_for("2026-10")), "preliminary") == []


def test_final_is_due_only_once_the_next_months_preliminary_is_stored():
    live = state(live_from="2026-10", stored={("preliminary", "2026-10")})
    assert kinds(planner.due(at(2026, 12, 8, 15), live, never), "final") == []
    both = state(live_from="2026-10", stored={("preliminary", "2026-10"), ("preliminary", "2026-11")})
    assert kinds(planner.due(at(2027, 1, 8, 15), both, never), "final") == [
        DueItem("final", "2026-10", "2027-01-08", "after_preliminary")
    ]
    done = state(
        live_from="2026-10", stored={("preliminary", "2026-10"), ("preliminary", "2026-11"), ("final", "2026-10")}
    )
    assert kinds(planner.due(at(2027, 1, 8, 15), done, never), "final") == []


def test_items_are_ordered_preliminaries_finals_flash_nowcast():
    live = state(live_from="2026-09", stored={("preliminary", "2026-09"), ("preliminary", "2026-10")})
    items = planner.due(at(2027, 1, 5, 15), live, never)
    order = [i.kind for i in items]
    assert order == sorted(order, key=["preliminary", "final", "flash", "nowcast"].index)
    assert {"preliminary", "final", "flash", "nowcast"} <= set(order)


# -- live_from ----------------------------------------------------------------------------------------


def test_nothing_is_due_for_a_month_before_live_from():
    items = planner.due(at(2027, 1, 5, 15), state(live_from="2026-12"), never)
    assert all(i.ref_period >= "2026-12" for i in items)
    assert [(i.kind, i.ref_period) for i in items] == [("flash", "2026-12"), ("nowcast", "2027-01")]
    # a live_from after the flash month removes the flash as well
    later = planner.due(at(2027, 1, 5, 15), state(live_from="2027-01"), never)
    assert [(i.kind, i.ref_period) for i in later] == [("nowcast", "2027-01")]


def test_a_long_history_with_no_marker_would_fire_but_the_marker_stops_it():
    # without the guard a store with no live prints owes a preliminary for every month back to 2014
    assert len(kinds(planner.due(at(2026, 11, 24), state(live_from="2014-01"), never), "preliminary")) > 100
    assert len(kinds(planner.due(at(2026, 11, 24), state(live_from="2026-10"), never), "preliminary")) == 0


def test_initial_live_from_is_the_later_of_the_month_before_and_the_month_after_the_backfill():
    now = at(2026, 11, 24)
    assert planner.initial_live_from(now, None) == "2026-10"
    assert planner.initial_live_from(now, "2026-08") == "2026-10"  # the month before the as-of month is later
    assert planner.initial_live_from(now, "2026-09") == "2026-10"
    assert planner.initial_live_from(now, "2026-10") == "2026-11"  # the month after the backfill is later
    # 2027-01-02 03:00Z is 2027-01-01 22:00 EST: the as-of month is January, so the month before is December
    assert planner.initial_live_from(at(2027, 1, 2, 3), "2026-06") == "2026-12"
    assert planner.add_months("2026-12", 1) == "2027-01" and planner.add_months("2027-01", -2) == "2026-11"


# -- catch-up -----------------------------------------------------------------------------------------


def test_catch_up_after_missed_runs_makes_the_missed_prints_once_and_invents_no_past_one():
    stored = {("flash", "2026-10"), ("nowcast", "2026-11")}
    when = at(2027, 1, 5, 15)  # Tuesday of ISO week 1 of 2027
    items = planner.due(when, state(live_from="2026-10", stored=stored, weeks=[(2026, 48)]), never)
    got = [(i.kind, i.ref_period, i.reason) for i in items]
    assert got == [
        ("preliminary", "2026-10", "backstop"),
        ("preliminary", "2026-11", "backstop"),
        ("flash", "2026-12", "first_monday"),
        ("nowcast", "2027-01", "weekly"),
    ]
    assert len(kinds(items, "nowcast")) == 1  # none for weeks 49 to 52
    assert not [i for i in items if i.kind == "flash" and i.ref_period == "2026-11"]
    assert all(i.asof_date == "2027-01-05" for i in items)  # computed at the true run date


def test_after_the_catch_up_prints_are_stored_the_next_evaluation_returns_the_final():
    stored = {
        ("flash", "2026-10"),
        ("nowcast", "2026-11"),
        ("preliminary", "2026-10"),
        ("preliminary", "2026-11"),
        ("flash", "2026-12"),
        ("nowcast", "2027-01"),
    }
    live = state(live_from="2026-10", stored=stored, weeks=[(2026, 48), (2027, 1)])
    items = planner.due(at(2027, 1, 5, 15), live, never)
    assert [(i.kind, i.ref_period) for i in items] == [("final", "2026-10")]
    # and once that is stored too, nothing is owed
    live = state(live_from="2026-10", stored=stored | {("final", "2026-10")}, weeks=[(2026, 48), (2027, 1)])
    assert planner.due(at(2027, 1, 5, 15), live, never) == []


def test_catch_up_holds_across_both_daylight_saving_changes():
    live = state(live_from="2026-01", stored={("preliminary", "2026-01")}, weeks=[(2026, 8)])
    items = planner.due(at(2026, 3, 9, 12, 30), live, never)  # just after the March change, Monday 08:30 EDT
    assert [(i.kind, i.ref_period) for i in kinds(items, "nowcast")] == [("nowcast", "2026-03")]
    assert [(i.ref_period, i.late) for i in kinds(items, "flash")] == [("2026-02", True)]  # a week after Mar 2
    assert kinds(items, "preliminary") == []  # the backstop for February is the first Monday of April
    live = state(live_from="2026-09", stored={("preliminary", "2026-09")}, weeks=[(2026, 44)])
    items = planner.due(at(2026, 11, 2, 13, 30), live, never)  # just after the November change
    assert [(i.kind, i.ref_period) for i in kinds(items, "nowcast")] == [("nowcast", "2026-11")]
    assert [(i.kind, i.ref_period) for i in kinds(items, "flash")] == [("flash", "2026-10")]


def test_the_planner_is_deterministic():
    live = state(live_from="2026-09", stored={("flash", "2026-10")}, weeks=[(2026, 47)])
    first = planner.due(at(2026, 12, 8, 14), live, complete_for("2026-09"))
    second = planner.due(at(2026, 12, 8, 14), live, complete_for("2026-09"))
    assert first == second
