"""Release-date arithmetic for the service (D-05, D-23).

Pure: every function computes from its arguments and the methodology parameters, and none reads a
clock. ``now`` always reaches the caller's code as an argument. Months are ``"YYYY-MM"`` strings and
dates are ``datetime.date``; the only zone is the one the weekly release is anchored to.

* the weekly nowcast is released on Monday at 08:25 New York time of each ISO week;
* the Preliminary date of month M is the latest publication date over every input and FX series for M,
  from the publication rules of the methodology file (the same rule the Phase 2 alignment used; the
  service test compares the two for every print month);
* the Preliminary backstop of M is the first Monday of M+2, the Final backstop the first Monday of M+3
  (assumption A4: the report gives none for the Final, so it is set by analogy and recorded);
* the Final of a backfilled month M is dated at the Preliminary date of M+1.
"""

from __future__ import annotations

from datetime import date, datetime, time, timedelta
from typing import Any
from zoneinfo import ZoneInfo

from gli.core import modes

NEW_YORK = ZoneInfo("America/New_York")
NOWCAST_RELEASE_TIME = time(8, 25)

_WEEKDAYS = {"monday": 0, "tuesday": 1, "wednesday": 2, "thursday": 3, "friday": 4, "saturday": 5, "sunday": 6}


def _index(month: str) -> int:
    """Months since year 0 for a ``YYYY-MM`` string."""
    return int(month[:4]) * 12 + (int(month[5:7]) - 1)


def month_add(month: str, k: int) -> str:
    """The ``YYYY-MM`` string ``k`` months after ``month`` (``k`` may be negative)."""
    n = _index(month) + k
    return f"{n // 12:04d}-{n % 12 + 1:02d}"


def month_of(day: date) -> str:
    """The ``YYYY-MM`` key of the month holding ``day``."""
    return f"{day.year:04d}-{day.month:02d}"


def last_day(month: str) -> date:
    """The last calendar day of ``month``."""
    year, mon = int(month[:4]), int(month[5:7])
    first_next = date(year + 1, 1, 1) if mon == 12 else date(year, mon + 1, 1)
    return first_next - timedelta(days=1)


def first_monday(month: str) -> date:
    """The first Monday of ``month`` (day 1 to 7)."""
    first = date(int(month[:4]), int(month[5:7]), 1)
    return first + timedelta(days=(7 - first.weekday()) % 7)


def week_monday(day: date) -> date:
    """The Monday of the ISO week holding ``day``."""
    return day - timedelta(days=day.weekday())


def iso_week_key(day: date) -> str:
    """The ISO week of ``day`` as ``"YYYY-Www"`` (the ISO year, which differs from the calendar year near New Year)."""
    iso_year, iso_week, _ = day.isocalendar()
    return f"{iso_year:04d}-W{iso_week:02d}"


def nowcast_release(monday: date) -> datetime:
    """Monday 08:25 New York time of the week starting ``monday``, as an aware datetime (EST or EDT by date)."""
    return datetime.combine(monday, NOWCAST_RELEASE_TIME, tzinfo=NEW_YORK)


def _observation(spec: dict[str, Any], series_id: str, month: str) -> str:
    """The observation of a series that completes ``month``, as ``modes.published_on`` takes it."""
    freq = spec["frequency"]
    if freq == "weekly":
        target = _WEEKDAYS[spec["observation_weekday"]]
        day = last_day(month)
        return (day - timedelta(days=(day.weekday() - target) % 7)).isoformat()
    if freq == "monthly":
        return month
    if freq == "daily":
        day = last_day(month)
        while day.weekday() >= 5:
            day -= timedelta(days=1)
        return day.isoformat()
    raise ValueError(f"{series_id}: unsupported frequency {freq!r} (expected weekly, monthly or daily)")


def preliminary_date(month: str, params: dict[str, Any]) -> date:
    """The latest publication date over every input and FX series for ``month`` (the Preliminary date)."""
    dates = []
    for spec in params["inputs"].values():
        sid = spec["series_id"]
        dates.append(modes.published_on(sid, _observation(spec, sid, month), params))
    for table in ("fx_series", "fx_series_ecb"):
        for sid, spec in params.get(table, {}).items():
            dates.append(modes.published_on(sid, _observation(spec, sid, month), params))
    return max(dates)


def preliminary_backstop(month: str) -> date:
    """The first Monday of ``month`` + 2: the Preliminary of ``month`` is published then even if inputs are missing."""
    return first_monday(month_add(month, 2))


def final_backstop(month: str) -> date:
    """The first Monday of ``month`` + 3: the Final of ``month`` is published then even if the next Preliminary is not (A4)."""
    return first_monday(month_add(month, 3))


def backfill_final_asof(month: str, params: dict[str, Any]) -> date:
    """The as-of date of a backfilled Final of ``month``: the Preliminary date of the following month."""
    return preliminary_date(month_add(month, 1), params)
