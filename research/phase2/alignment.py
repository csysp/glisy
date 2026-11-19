"""Information set and return windows for brief phase 2 (D-08, D-16).

Research tooling for brief phase 2, not the ``gli`` package (K36). Every function is pure: it reads
no file, no network and no environment, and it holds no rule numbers of its own. The split months,
the lags and the horizons reach it as arguments from the hashed protocol, and the Preliminary date
of a print comes from the publication rules of the frozen methodology file (through
``liqindex.modes.published_on``), never from a typed date.

Definitions (months are ``"YYYY-MM"`` strings):

* the Preliminary date of print M is the latest publication date over every input and every FX
  series for month M (weekly inputs observed on their last ``observation_weekday`` of M, monthly
  inputs at M, daily FX at the last weekday of M);
* the first admissible return month is M+2, so months M and M+1 are never targets;
* for lag ``l`` (0 or more) and horizon ``h`` (1 or more) the window is the return months
  M+2+l .. M+1+l+h;
* the purged split puts a print in sample only if its whole window ends on or before the in-sample
  end month, out of sample if its reference month is on or after the out-of-sample start, and in an
  embargo set otherwise.

The module takes no return value and computes no relationship statistic (D-10).
"""

from __future__ import annotations

import calendar
from datetime import date, timedelta
from typing import Iterable

from liqindex import modes

_WEEKDAYS = {"monday": 0, "tuesday": 1, "wednesday": 2, "thursday": 3, "friday": 4, "saturday": 5, "sunday": 6}


def _index(month: str) -> int:
    """Months since year 0 for a ``YYYY-MM`` string."""
    return int(month[:4]) * 12 + (int(month[5:7]) - 1)


def month_add(month: str, k: int) -> str:
    """The ``YYYY-MM`` string ``k`` months after ``month`` (``k`` may be negative)."""
    n = _index(month) + k
    return f"{n // 12:04d}-{n % 12 + 1:02d}"


def last_day(month: str) -> date:
    """The last calendar day of ``month``."""
    year, mon = int(month[:4]), int(month[5:7])
    return date(year, mon, calendar.monthrange(year, mon)[1])


def _last_weekday_on_or_before(day: date, weekday: int) -> date:
    return day - timedelta(days=(day.weekday() - weekday) % 7)


def _last_business_day(month: str) -> date:
    day = last_day(month)
    while day.weekday() >= 5:
        day -= timedelta(days=1)
    return day


def _observation(spec: dict, series_id: str, month: str):
    """The observation of a series that completes month ``month``, as ``published_on`` takes it."""
    freq = spec["frequency"]
    if freq == "weekly":
        weekday = _WEEKDAYS[spec["observation_weekday"]]
        return _last_weekday_on_or_before(last_day(month), weekday).isoformat()
    if freq == "monthly":
        return month
    if freq == "daily":
        return _last_business_day(month).isoformat()
    raise ValueError(f"{series_id}: unsupported frequency {freq!r} (expected weekly, monthly or daily)")


def preliminary_date(month: str, params: dict) -> date:
    """The latest publication date over every input and FX series for month ``month``."""
    dates = []
    for spec in params["inputs"].values():
        sid = spec["series_id"]
        dates.append(modes.published_on(sid, _observation(spec, sid, month), params))
    for table in ("fx_series", "fx_series_ecb"):
        for sid, spec in params.get(table, {}).items():
            dates.append(modes.published_on(sid, _observation(spec, sid, month), params))
    return max(dates)


def first_return_month(month: str) -> str:
    """The first admissible return month of print ``month``: the month after the one holding its Preliminary date."""
    return month_add(month, 2)


def window(month: str, lag: int, h: int) -> tuple[str, str]:
    """The first and last return month of print ``month`` for lag ``lag`` and horizon ``h``."""
    if lag < 0:
        raise ValueError(f"lag must be 0 or more, got {lag}")
    if h < 1:
        raise ValueError(f"horizon must be 1 or more, got {h}")
    return month_add(month, 2 + lag), month_add(month, 1 + lag + h)


def split_purged(month: str, lag: int, h: int, *, is_end: str, oos_start: str) -> str:
    """``in_sample``, ``embargo`` or ``out_of_sample`` for print ``month`` under the purged split.

    Out of sample: the reference month is ``oos_start`` or later. In sample: the whole window ends
    on or before ``is_end``. Embargo: every other print, excluded from both samples so that no
    in-sample window reaches into the out-of-sample period.
    """
    if month >= oos_start:
        return "out_of_sample"
    if window(month, lag, h)[1] <= is_end:
        return "in_sample"
    return "embargo"


def split_unpurged(month: str, *, is_end: str) -> str:
    """The plain split by reference month, kept as a sensitivity: ``in_sample`` up to ``is_end``."""
    return "in_sample" if month <= is_end else "out_of_sample"


def cell_prints(print_months: Iterable[str], lag: int, h: int, end_month: str) -> list[str]:
    """The prints whose window ends on or before ``end_month`` (the prints a cell can use)."""
    return [m for m in print_months if window(m, lag, h)[1] <= end_month]


def counts(print_months: Iterable[str], lag: int, h: int, end_month: str, *, is_end: str, oos_start: str) -> dict:
    """Sample sizes of a cell, over the prints whose window ends on or before ``end_month``.

    ``full`` equals ``in_sample_purged + embargo + out_of_sample``; ``in_sample_unpurged`` counts the
    prints up to ``is_end`` whatever their window.
    """
    kept = cell_prints(print_months, lag, h, end_month)
    labels = [split_purged(m, lag, h, is_end=is_end, oos_start=oos_start) for m in kept]
    return {
        "full": len(kept),
        "in_sample_unpurged": sum(1 for m in kept if split_unpurged(m, is_end=is_end) == "in_sample"),
        "in_sample_purged": labels.count("in_sample"),
        "embargo": labels.count("embargo"),
        "out_of_sample": labels.count("out_of_sample"),
    }
