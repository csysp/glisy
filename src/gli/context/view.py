"""Read side of the context store: monthly series ready to rebase (K176, K180).

Daily series (the two FRED closes): the month-end of a calendar month is its last stored
observation, derived here at read time. A month counts only once an observation of a later
month is visible, so the month in progress never appears as a month-end.

Monthly series (the ECB EURO STOXX 50 average) are stored one value per month as published. A
stored month counts only when it is earlier than the calendar month of the latest successful
fetch (at or before ``as_of`` when given): a value the source prints for the month in progress
is a running average, so it is not drawn, and the month appears once a later fetch still
carries it. Nothing is padded or back-filled: the first month of a series is the first month
that has a stored observation, and ``rebase`` starts from the first month at or after the
requested period that has a value. These are pure functions with no clock and no network.
"""

from __future__ import annotations

import logging
import sqlite3
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

from gli.config import Settings
from gli.context import ecb_context, fred_context, store

REGISTRY: dict[str, fred_context.ContextSeries | ecb_context.EcbSeries] = {
    **fred_context.SERIES,
    **ecb_context.SERIES,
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


def _fetch_month(conn: sqlite3.Connection, key: str, as_of: str | None) -> str | None:
    """The calendar month (``YYYY-MM``) of the latest successful fetch of ``key``, or None."""
    sql = "SELECT MAX(fetched_at) FROM ctx_fetch WHERE series_key = ? AND parse_ok = 1"
    params: list[str] = [key]
    if as_of is not None:
        sql += " AND fetched_at <= ?"
        params.append(as_of)
    row = conn.execute(sql, params).fetchone()
    return None if row is None or row[0] is None else str(row[0])[:7]


def monthly_series(conn: sqlite3.Connection, key: str, *, as_of: str | None = None) -> MonthlySeries:
    """The completed months of ``key`` visible at ``as_of`` (default: everything stored)."""
    series = REGISTRY[key]
    rows = store.visible_rows(conn, key, as_of=as_of)
    if key in ecb_context.SERIES:
        edge = _fetch_month(conn, key, as_of)
    else:
        edge = rows[-1][0][:7] if rows else None
    by_month: dict[str, tuple[str, float]] = {}
    for date, value in rows:  # ascending, so the last write per month is its last observation
        by_month[date[:7]] = (date, value)
    points = tuple(
        MonthlyPoint(period, date, value)
        for period, (date, value) in sorted(by_month.items())
        if edge is not None and period < edge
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
