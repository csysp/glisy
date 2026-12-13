"""ECB monthly EURO STOXX 50 for the chart page overlay (K180).

One series from the ECB data API, dataflow ``FM``, key ``M.U2.EUR.DS.EI.DJES50I.HSTA``: the monthly
average of the historical close, printed one value per ``YYYY-MM``. It is stored as published
(period and value; nothing is converted to a month-end) in the same context store as the FRED
series, and it is not a connector of the index run: nothing it stores reaches a formula input,
``inputs_hash``, a print or ``gli verify``.

The request asks for ``startPeriod=START_MONTH``. Rows before that month are cut here as well, so a
server that ignored the parameter would still store nothing older. The payload must carry the unit
pair ``POINTS`` and ``0`` on every row and a strict ``YYYY-MM`` period; a payload that does not
parse, or whose values are not plausible, is quarantined whole: the raw bytes and one fetch row
are kept, no observation is stored, and nothing is raised. Only the period, the value and the
basis text are stored; every other column (title included) is dropped.
"""

from __future__ import annotations

import csv
import math
import re
import sqlite3
import sys
from collections.abc import Mapping
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from typing import Any

from gli.connectors import base, parsers
from gli.context import store
from gli.context.fred_context import Outcome
from gli.redact import redact_text
from gli.store.db import transaction

NAME = "ecb_context"
VERSION = "1"
ALLOWED_HOSTS = frozenset({"data-api.ecb.europa.eu"})
FLOW_URL_BASE = "https://data-api.ecb.europa.eu/service/data/FM"
START_MONTH = "2013-12"
RATIO_WINDOW = 20
EXPECTED_UNIT = "POINTS"
EXPECTED_UNIT_MULT = "0"
BASIS_STORED = "monthly average of the historical close"
ERROR_TEXT_MAX = 200
_PERIOD = re.compile(r"[0-9]{4}-(0[1-9]|1[0-2])")


class _Connector:
    """What ``base.perform`` reads from a connector: a name and a version."""

    name = NAME
    version = VERSION


CONNECTOR = _Connector()


@dataclass(frozen=True)
class EcbSeries:
    """One monthly context series: the registry entry the page legend and the view read."""

    key: str
    ecb_key: str
    label: str
    basis: str
    citation: str
    history_note: str | None


SERIES: Mapping[str, EcbSeries] = {
    "eurostoxx50": EcbSeries(
        key="eurostoxx50",
        ecb_key="M.U2.EUR.DS.EI.DJES50I.HSTA",
        label="EURO STOXX 50",
        basis=BASIS_STORED,
        citation=(
            "European Central Bank, ECB Data Portal, series FM.M.U2.EUR.DS.EI.DJES50I.HSTA "
            "(EURO STOXX 50 Equity Index, provided by DataStream); "
            f"{FLOW_URL_BASE}/M.U2.EUR.DS.EI.DJES50I.HSTA"
        ),
        history_note=None,
    ),
}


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


def build_request(series: EcbSeries) -> base.Request:
    """The key-free request: ``.../FM/<key>?startPeriod=<START_MONTH>&format=csvdata``. No secret."""
    return base.Request(
        source_key=f"{NAME}:{series.key}",
        route="FM",
        url=f"{FLOW_URL_BASE}/{series.ecb_key}",
        params={"startPeriod": START_MONTH, "format": "csvdata"},
    )


def _number(text: str, period: str) -> float:
    try:
        value = Decimal(text.strip())
    except InvalidOperation:
        raise base.ParseError(f"{period}: not a number") from None
    if not value.is_finite():
        raise base.ParseError(f"{period}: not finite")
    number = float(value)
    if not math.isfinite(number):
        raise base.ParseError(f"{period}: not finite")
    return number


def parse(body: bytes, series: EcbSeries) -> list[tuple[str, float]]:
    """Ascending ``(YYYY-MM, value)`` pairs from ``START_MONTH`` on; ``ParseError`` otherwise."""
    try:
        text = body.decode("utf-8")
    except UnicodeDecodeError:
        raise base.ParseError("body is not valid UTF-8") from None
    try:
        rows = parsers.parse_ecb_csv(text)
    except (ValueError, csv.Error) as exc:
        raise base.ParseError(str(exc)) from None
    if "UNIT" not in rows[0] or "UNIT_MULT" not in rows[0]:
        raise base.ParseError(f"{series.key}: payload carries no UNIT or UNIT_MULT column")
    out: list[tuple[str, float]] = []
    seen: set[str] = set()
    for row in rows:
        if (row["UNIT"].strip(), row["UNIT_MULT"].strip()) != (EXPECTED_UNIT, EXPECTED_UNIT_MULT):
            raise base.ParseError(f"{series.key}: unit is not {EXPECTED_UNIT} {EXPECTED_UNIT_MULT}")
        period = row["TIME_PERIOD"]
        if _PERIOD.fullmatch(period) is None:
            raise base.ParseError(f"{series.key}: bad period")
        if period in seen:
            raise base.ParseError(f"{series.key}: period {period} appears twice")
        seen.add(period)
        if row["OBS_VALUE"].strip() == "" or period < START_MONTH:
            continue
        out.append((period, _number(row["OBS_VALUE"], period)))
    if not out:
        raise base.ParseError(f"{series.key}: no observation from {START_MONTH}")
    out.sort(key=lambda row: row[0])
    return out


def _error_text(text: str) -> str:
    return redact_text(text)[:ERROR_TEXT_MAX]


def ingest(
    conn: sqlite3.Connection, series: EcbSeries, payload: base.Payload, *, now: Any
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
