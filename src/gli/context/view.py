"""Read side of the context store: month-end series ready to rebase (K176).

Month-end values are derived here, at read time, from the stored daily points: the month-end
of a calendar month is its last stored observation. A month counts only once an observation
of a later month is visible, so the month in progress never appears as a month-end. Nothing
is padded or back-filled: the first month of a series is the first month that has a stored
observation, and ``rebase`` starts from the first month at or after the requested period
that has a value. A Yahoo series is stored one bar per New York month on the first of the month, so the
month-end rule gives the bar itself. These are pure functions with no clock and no network.
"""

from __future__ import annotations

import logging
import sqlite3
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

from gli.config import Settings
from gli.context import fred_context, store, yahoo_context

# The FRED series first, then the Yahoo series: the order of the page's buttons, layers and legends.
REGISTRY: dict[str, fred_context.ContextSeries | yahoo_context.YahooSeries] = {
    **fred_context.SERIES,
    **yahoo_context.SERIES,
}


@dataclass(frozen=True)
class MonthlyPoint:
    ref_period: str  # YYYY-MM
    obs_date: str  # the day of the month-end observation
    value: float


@dataclass(frozen=True)
class MonthlySeries:
    key: str
    label: str
    basis: str
    citation: str
    history_note: str | None
    points: tuple[MonthlyPoint, ...]

    @property
    def first_period(self) -> str | None:
        return self.points[0].ref_period if self.points else None

    @property
    def last_period(self) -> str | None:
        return self.points[-1].ref_period if self.points else None


def monthly_series(conn: sqlite3.Connection, key: str, *, as_of: str | None = None) -> MonthlySeries:
    """The completed month-ends of ``key`` visible at ``as_of`` (default: everything stored)."""
    series = REGISTRY[key]
    rows = store.visible_rows(conn, key, as_of=as_of)
    last_seen = rows[-1][0][:7] if rows else None
    by_month: dict[str, tuple[str, float]] = {}
    for date, value in rows:  # ascending, so the last write per month is its last observation
        by_month[date[:7]] = (date, value)
    points = tuple(
        MonthlyPoint(period, date, value)
        for period, (date, value) in sorted(by_month.items())
        if last_seen is not None and period < last_seen
    )
    return MonthlySeries(
        key=key,
        label=series.label,
        basis=series.basis,
        citation=series.citation,
        history_note=series.history_note,
        points=points,
    )


def read(db_path: str | Path, key: str, *, as_of: str | None = None) -> MonthlySeries | None:
    """Monthly series from the context file beside ``db_path``; None when no such file exists."""
    if key not in REGISTRY:
        raise KeyError(key)
    path = store.context_path(db_path)
    if not path.is_file():
        return None
    conn = store.open_reader(path)
    try:
        return monthly_series(conn, key, as_of=as_of)
    finally:
        conn.close()


def rebase(points: Sequence[MonthlyPoint], from_period: str) -> tuple[tuple[str, float], ...]:
    """``(ref_period, value)`` from the first point at or after ``from_period``, that one = 100.0."""
    kept = [p for p in points if p.ref_period >= from_period]
    if not kept:
        return ()
    first = kept[0].value
    out = [(kept[0].ref_period, 100.0)]
    out.extend((p.ref_period, p.value / first * 100.0) for p in kept[1:])
    return tuple(out)


def page_series(settings: Settings) -> tuple[MonthlySeries, ...]:
    """The series the chart page may overlay, in registry order; never raises.

    Empty unless the context setting is on. A missing file leaves a series out; any read error
    leaves it out too and writes one log line that names only the exception type.
    """
    if not settings.context_enabled:
        return ()
    found: list[MonthlySeries] = []
    for key in REGISTRY:
        try:
            series = read(settings.db_path, key)
        except Exception as exc:
            logging.getLogger("gli.context").warning("context series left out: %s", type(exc).__name__)
            continue
        if series is not None and series.points:
            found.append(series)
    return tuple(found)
