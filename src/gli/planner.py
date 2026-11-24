"""The level-triggered print planner (RS-2, D-04, T-4-50).

``due`` is a pure function of the clock, the ``live_from_period`` marker, the live prints already
stored and a completeness predicate. It never reads a file, a database or a clock of its own, so a
fake clock drives every rule in a test. "Level-triggered" means the answer depends only on the
state, never on how many runs happened before: after missed runs the next call returns whatever
is still owed, and a print is never invented for a moment that has passed (a past Monday's
knowledge cannot be recreated, so there is no past nowcast and no past flash).

Rules (RESEARCH section 2; every instant is America/New_York wall time, converted with
``zoneinfo``; ``M`` is a reference month, ``M+1`` the month after it):

* nowcast: once per ET week, from Monday 08:25 ET; the reference month is the month of the
  as-of date;
* flash for ``M``: from the first Monday of ``M+1`` at 08:25 ET, while ``M`` is not complete and
  has neither a preliminary nor a flash; only for the month just ended (the formula refuses a
  flash two months back); ``late`` when the run date is a week or more after that Monday;
* preliminary for ``M``: as soon as ``M`` is complete on the store snapshot, or, as a backstop,
  from the first Monday of ``M+2`` at 08:25 ET (the print is then computed with the missing input
  carried and says so: degraded);
* final for ``M``: once the preliminary of ``M+1`` is stored;
* nothing of any kind for a month before ``live_from`` (history is stored as backfill, never as
  a live print).

The as-of date is the America/New_York calendar date of the run instant.
"""

from __future__ import annotations

import datetime as dt
from collections.abc import Callable
from dataclasses import dataclass, field
from zoneinfo import ZoneInfo

ET = ZoneInfo("America/New_York")
MONDAY = 0
LATE_AFTER_DAYS = 7

REASONS = ("complete", "backstop", "first_monday", "weekly", "after_preliminary")


@dataclass(frozen=True)
class DueItem:
    """One print owed now. ``asof_date`` and ``ref_period`` are ISO text (``YYYY-MM-DD``, ``YYYY-MM``)."""

    kind: str
    ref_period: str
    asof_date: str
    reason: str
    late: bool = False


@dataclass(frozen=True)
class PlannerState:
    """What the planner may know about the store.

    ``live_from`` is the ``live_from_period`` marker (``YYYY-MM``); ``stored`` the set of
    ``(kind, ref_period)`` of live prints; ``nowcast_weeks`` the ISO ``(year, week)`` of the
    as-of dates of the stored live nowcasts.
    """

    live_from: str
    stored: frozenset[tuple[str, str]] = field(default_factory=frozenset)
    nowcast_weeks: frozenset[tuple[int, int]] = field(default_factory=frozenset)


# ---------------------------------------------------------------------------
# calendar helpers
# ---------------------------------------------------------------------------


def asof_date(now: dt.datetime) -> dt.date:
    """The America/New_York calendar date of the instant ``now`` (which must be timezone aware)."""
    if now.tzinfo is None:
        raise ValueError("the planner clock must be timezone aware")
    return now.astimezone(ET).date()


def first_monday(year: int, month: int) -> dt.date:
    """The first Monday of the month."""
    first = dt.date(year, month, 1)
    return first + dt.timedelta(days=(MONDAY - first.weekday()) % 7)


def monday_0825(day: dt.date) -> dt.datetime:
    """The UTC instant of 08:25 ET on the Monday of the ET week that contains ``day``."""
    monday = day - dt.timedelta(days=day.weekday())
    return dt.datetime.combine(monday, dt.time(8, 25), tzinfo=ET).astimezone(dt.UTC)


def _month_key(day: dt.date) -> str:
    return f"{day.year:04d}-{day.month:02d}"


def _split(month: str) -> tuple[int, int]:
    return int(month[:4]), int(month[5:7])


def add_months(month: str, count: int) -> str:
    """``month`` (``YYYY-MM``) shifted by ``count`` months, which may be negative."""
    year, mon = _split(month)
    index = year * 12 + (mon - 1) + count
    return f"{index // 12:04d}-{index % 12 + 1:02d}"


def _backstop_instant(month: str) -> dt.datetime:
    """08:25 ET on the first Monday of ``month + 2``, the backstop of a preliminary for ``month``."""
    year, mon = _split(add_months(month, 2))
    return monday_0825(first_monday(year, mon))


def initial_live_from(now: dt.datetime, last_backfilled: str | None) -> str:
    """The first reference month that may be a live print.

    The later of the month before the as-of month and the month after the last backfilled month
    (``None`` when nothing was backfilled).
    """
    candidate = add_months(_month_key(asof_date(now)), -1)
    if last_backfilled is not None:
        candidate = max(candidate, add_months(last_backfilled, 1))
    return candidate


# ---------------------------------------------------------------------------
# the planner
# ---------------------------------------------------------------------------


def due(now: dt.datetime, state: PlannerState, is_complete: Callable[[str], bool]) -> list[DueItem]:
    """The prints owed at ``now``, ordered preliminaries, finals, flash, nowcast.

    ``is_complete(month)`` is the completeness predicate on a store snapshot. Pure: the same
    inputs always give the same list.
    """
    today = asof_date(now)
    asof_text = today.isoformat()
    current = _month_key(today)
    previous = add_months(current, -1)
    out: list[DueItem] = []

    # preliminaries: complete now, or past the backstop; one per month, never twice
    month = state.live_from
    while month < current:
        if ("preliminary", month) not in state.stored:
            if is_complete(month):
                out.append(DueItem("preliminary", month, asof_text, "complete"))
            elif now >= _backstop_instant(month):
                out.append(DueItem("preliminary", month, asof_text, "backstop"))
        month = add_months(month, 1)

    # finals: the preliminary of the next month is stored
    month = state.live_from
    while month < current:
        if ("final", month) not in state.stored and ("preliminary", add_months(month, 1)) in state.stored:
            out.append(DueItem("final", month, asof_text, "after_preliminary"))
        month = add_months(month, 1)

    # flash for the month just ended
    if (
        previous >= state.live_from
        and ("preliminary", previous) not in state.stored
        and ("flash", previous) not in state.stored
    ):
        monday = first_monday(today.year, today.month)
        if now >= monday_0825(monday) and not is_complete(previous):
            late = (today - monday).days >= LATE_AFTER_DAYS
            out.append(DueItem("flash", previous, asof_text, "first_monday", late))

    # nowcast: once per ET week, from Monday 08:25 ET
    iso = today.isocalendar()
    week = (iso.year, iso.week)
    if current >= state.live_from and week not in state.nowcast_weeks and now >= monday_0825(today):
        out.append(DueItem("nowcast", current, asof_text, "weekly"))
    return out


__all__ = [
    "ET",
    "REASONS",
    "DueItem",
    "PlannerState",
    "add_months",
    "asof_date",
    "due",
    "first_monday",
    "initial_live_from",
    "monday_0825",
]
