"""FRED daily index closes for the chart page overlay (K175, K176).

Three series, the S&P 500 (FRED ``SP500``), the Nasdaq Composite (FRED ``NASDAQCOM``) and the Nasdaq
US 500 Large Cap Equal Weight index (FRED ``NASDAQNQUS500LCE``), are
fetched from the key-free ``fredgraph.csv`` route and stored in the context store. This is
not a connector of the index run: it is outside ``connectors.KNOWN`` and
``connectors.PRIMARY_ORDER`` and nothing it stores reaches a formula input, ``inputs_hash``,
a print or ``gli verify``.

The route is asked for ``cosd=START_DATE``: the research observed it honoured on 2026-12-12
(HTTP 200, first row after the date). Rows before ``START_DATE`` are cut here as well, so a
server that ignored the parameter would still store nothing older. A payload that fails to
parse, or whose values are not plausible, is quarantined whole: the raw bytes and one fetch
row are kept, no observation is stored, and nothing is raised.
"""

from __future__ import annotations

import math
import sqlite3
import sys
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from gli.connectors import base
from gli.connectors.fred import FREDGRAPH_URL
from gli.connectors.parsers import parse_fredgraph
from gli.context import store
from gli.redact import redact_text
from gli.store.db import transaction

NAME = "fred_context"
VERSION = "1"
ALLOWED_HOSTS = frozenset({"fred.stlouisfed.org"})
# cosd was observed to be honoured on 2026-12-12; rows before it are cut on this side as well
START_DATE = "2013-12-01"
RATIO_WINDOW = 20
BASIS_STORED = "daily close"
ERROR_TEXT_MAX = 200


class _Connector:
    """What ``base.perform`` reads from a connector: a name and a version."""

    name = NAME
    version = VERSION


CONNECTOR = _Connector()


@dataclass(frozen=True)
class ContextSeries:
    """One context series: the registry entry slice 2 reads for the page legend."""

    key: str
    fred_id: str
    label: str
    basis: str
    citation: str
    history_note: str | None


SERIES: Mapping[str, ContextSeries] = {
    "sp500": ContextSeries(
        key="sp500",
        fred_id="SP500",
        label="S&P 500",
        basis="month-end close of the daily value",
        citation=(
            "S&P Dow Jones Indices LLC, S&P 500 [SP500], retrieved from FRED, "
            "Federal Reserve Bank of St. Louis; https://fred.stlouisfed.org/series/SP500"
        ),
        history_note=(
            "FRED and its associated services will include 10 years of daily history "
            "for Standard & Poors and Dow Jones Averages series."
        ),
    ),
    "nasdaqcom": ContextSeries(
        key="nasdaqcom",
        fred_id="NASDAQCOM",
        label="Nasdaq Composite",
        basis="month-end close of the daily value (index Feb 5, 1971 = 100)",
        citation=(
            "Nasdaq, Inc., NASDAQ Composite [NASDAQCOM], retrieved from FRED, "
            "Federal Reserve Bank of St. Louis; https://fred.stlouisfed.org/series/NASDAQCOM"
        ),
        history_note=None,
    ),
    "nasdaqus500ew": ContextSeries(
        key="nasdaqus500ew",
        fred_id="NASDAQNQUS500LCE",
        label="Nasdaq US 500 Large Cap Equal Weight",
        basis="month-end close of the daily value",
        citation=(
            "Nasdaq, Inc., Nasdaq US 500 Large Cap Equal Weight Index [NASDAQNQUS500LCE], retrieved from FRED, "
            "Federal Reserve Bank of St. Louis; https://fred.stlouisfed.org/series/NASDAQNQUS500LCE"
        ),
        history_note=(
            "Observed on FRED on 2026-12-13: the first observation is 2017-06-22 and a request with "
            "cosd=2013-12-01 returned no earlier row."
        ),
    ),
}


@dataclass(frozen=True)
class Outcome:
    """The result of one series refresh. ``status`` is ok, skipped or failed."""

    key: str
    status: str
    rows_seen: int = 0
    rows_new: int = 0
    code: str | None = None


class _Entry:
    """The entry object ``base.check_series`` reads: a strictly positive, finite band (K176)."""

    zero_allowed = False
    ratio_window = RATIO_WINDOW
    ratio_scope = "all"
    band = (sys.float_info.min, math.inf)

    def __init__(self, series_id: str) -> None:
        self.series_id = series_id

    def labels_for(self, connector: str | None, route: str | None) -> tuple[str, ...]:
        return ()


def build_request(series: ContextSeries) -> base.Request:
    """The key-free request: ``...fredgraph.csv?id=<ID>&cosd=<START_DATE>``. No secret anywhere."""
    return base.Request(
        source_key=f"{NAME}:{series.key}",
        route="fredgraph",
        url=FREDGRAPH_URL,
        params={"id": series.fred_id, "cosd": START_DATE},
    )


def parse(body: bytes, series: ContextSeries) -> list[tuple[str, float]]:
    """Ascending ``(date, value)`` pairs on or after ``START_DATE``; ``ParseError`` otherwise."""
    try:
        text = body.decode("utf-8")
    except UnicodeDecodeError:
        raise base.ParseError("body is not valid UTF-8") from None
    try:
        rows, _skipped = parse_fredgraph(text, series.fred_id)
    except ValueError as exc:
        raise base.ParseError(str(exc)) from None
    out: list[tuple[str, float]] = []
    seen: set[str] = set()
    for date, value in rows:
        if date in seen:
            raise base.ParseError(f"{series.fred_id}: date {date} appears twice")
        seen.add(date)
        if date < START_DATE:
            continue
        out.append((date, float(value)))
    if not out:
        raise base.ParseError(f"{series.fred_id}: no observation on or after {START_DATE}")
    out.sort(key=lambda row: row[0])
    return out


def _error_text(text: str) -> str:
    return redact_text(text)[:ERROR_TEXT_MAX]


def ingest(
    conn: sqlite3.Connection, series: ContextSeries, payload: base.Payload, *, now: Any
) -> Outcome:
    """Store one 200 answer: raw bytes, one fetch row and the changed observations, atomically."""
    known_at = base.utc_text(now)
    with transaction(conn):
        digest = store.store_payload(conn, payload.body, payload.content_type, now=known_at)
        quarantine: tuple[str, str] | None = None
        rows: list[tuple[str, float]] = []
        try:
            rows = parse(payload.body, series)
        except base.ParseError as exc:
            quarantine = (exc.code, _error_text(str(exc)))
        if quarantine is None:
            first = rows[0][0]
            stored_before = [v for d, v in store.visible_rows(conn, series.key) if d < first]
            problems = base.check_series(
                _Entry(series.key),
                rows,
                stored_before[-RATIO_WINDOW:],
                store.previous_by_date(conn, series.key, [d for d, _ in rows]),
            )
            if problems:
                quarantine = ("plausibility", _error_text(",".join(problems[:5])))
        if quarantine is not None:
            code, text = quarantine
            store.record_fetch(
                conn,
                series_key=series.key,
                request_redacted=payload.url_redacted,
                fetched_at=known_at,
                http_status=payload.status,
                payload_sha256=digest,
                parse_ok=False,
                rows_seen=len(rows),
                rows_new=0,
                error_code=code,
                error_redacted=text,
            )
            return Outcome(series.key, "failed", rows_seen=len(rows), code=code)
        changed = store.changed_rows(conn, series.key, rows)
        fetch_id = store.record_fetch(
            conn,
            series_key=series.key,
            request_redacted=payload.url_redacted,
            fetched_at=known_at,
            http_status=payload.status,
            payload_sha256=digest,
            parse_ok=True,
            rows_seen=len(rows),
            rows_new=len(changed),
            error_code=None,
            error_redacted=None,
        )
        inserted = store.insert_observations(
            conn, series.key, changed, fetch_id=fetch_id, known_at=known_at, basis=BASIS_STORED
        )
    return Outcome(series.key, "ok", rows_seen=len(rows), rows_new=inserted)


def refresh_series(
    conn: sqlite3.Connection, client: Any, key: str, *, now: Any, force: bool = False
) -> Outcome:
    """Fetch one series unless it already had a good fetch on this UTC day; never raises for a bad answer."""
    series = SERIES[key]
    stamp = base.utc_text(now)
    if not force:
        last = store.last_ok_fetch_time(conn, key)
        if last is not None and last[:10] == stamp[:10]:
            return Outcome(key, "skipped", code="today")
    request = build_request(series)
    try:
        payload = base.perform(client, request, connector=CONNECTOR, now=now)
    except Exception as exc:
        if not base._is_fetch_failed(exc):
            raise
        store.record_fetch(
            conn,
            series_key=key,
            request_redacted=exc.url_redacted,  # type: ignore[attr-defined]
            fetched_at=stamp,
            http_status=None,
            payload_sha256=None,
            parse_ok=False,
            rows_seen=0,
            rows_new=0,
            error_code=exc.code,  # type: ignore[attr-defined]
            error_redacted=None,
        )
        return Outcome(key, "failed", code=exc.code)  # type: ignore[attr-defined]
    if payload.status != 200:
        code = f"http_{payload.status}"
        store.record_fetch(
            conn,
            series_key=key,
            request_redacted=payload.url_redacted,
            fetched_at=stamp,
            http_status=payload.status,
            payload_sha256=None,
            parse_ok=False,
            rows_seen=0,
            rows_new=0,
            error_code=code,
            error_redacted=None,
        )
        return Outcome(key, "failed", code=code)
    return ingest(conn, series, payload, now=now)
