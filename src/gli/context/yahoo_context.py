"""Yahoo Finance monthly closes for the chart page overlay (K187 to K189).

Series fetched here (see ``SERIES``): the S&P 500 Equal Weight index price series (Yahoo symbol
``^SP500EW``) and RSP, the Invesco S&P 500 Equal Weight ETF, read from its adjusted close. They come from the undocumented ``v8/finance/chart`` endpoint and are stored in the
context store. This is not a connector of the index run: it is outside ``connectors.KNOWN`` and
``connectors.PRIMARY_ORDER`` and nothing it stores reaches a formula input, ``inputs_hash``, a print or
``gli verify``.

The request is the one the owner observed on 2026-12-13: ``range=max`` and ``interval=1d``, the
User-Agent ``Mozilla/5.0``, the caret of the index symbol sent as ``%5E``. That request returned
monthly bars, not daily ones; the response, not the request spelling, decides what the bars are. Each bar
is stamped at New York midnight on the first of its month and the final row is a live quote of the
current month. The parser maps every bar to its New York month, drops the live row, and stores one value
per month under the first of that month; the month in progress is stored too and is never read as a
month (``view.monthly_series`` counts a month only once a later month exists).

RSP's ``adjclose`` is dividend-adjusted back from the present: the owner's run shows it about 0.70 of
``close`` in 2003 and equal to it in the latest rows, so every history value is restated whenever a
dividend is paid. The overlay reads ``adjclose`` (never ``close``), the raw payload keeps both lists, and
each restatement is a new stored row under the same first-of-month date with a later ``known_at``: the
store is append-only, so an earlier view stays reproducible with ``as_of``. A restatement of a few percent
is accepted; a change beyond ``RESTATE_FACTOR`` (a 10x, 100x or 1000x rescale, a split) is quarantined.

What is unverified, and stated as such (K187): cookie or crumb behaviour from other networks, rate
limits and error statuses, the terms text, the values of ``dataGranularity`` and ``validRanges``,
whether the bar close is the month's last close, and the value of ``meta.symbol``. A body that is not
what the owner observed is quarantined whole: the raw bytes and one fetch row are kept, no observation
is stored, and nothing is raised.

``yfinance`` is not used: CLAUDE.md lists it under what not to use, so this is plain HTTP through the
polite client over ``httpx2``, like the other context fetchers (recorded in K187).
"""

from __future__ import annotations

import datetime as dt
import json
import math
import sqlite3
import sys
import zoneinfo
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any
from urllib.parse import quote

from gli.connectors import base
from gli.context import fred_context, store
from gli.context.fred_context import Outcome
from gli.redact import redact_text
from gli.store.db import transaction

NAME = "yahoo_context"
VERSION = "1"
ALLOWED_HOSTS = frozenset({"query1.finance.yahoo.com"})
CHART_URL_BASE = "https://query1.finance.yahoo.com/v8/finance/chart"
REQUEST_PARAMS = {"range": "max", "interval": "1d"}
USER_AGENT = "Mozilla/5.0"
NEW_YORK = zoneinfo.ZoneInfo("America/New_York")
# one definition of the window start, shared with the FRED fetcher
START_DATE = fred_context.START_DATE
RATIO_WINDOW = 20
# A restated value for a stored date may differ from the stored one by this factor in either direction.
# CHOSEN, NOT OBSERVED: the owner's run shows RSP adjclose about 0.70 of close in 2003 and equal in the
# latest rows, so the whole 23-year restatement is about 1.43 and one dividend is a small part of it. The
# bound sits above any single restatement and far below the 100x ratio guard of ``base.check_series``,
# which cannot see a uniform rescale of a whole history. A split or a special dividend beyond it
# quarantines the series until the owner decides (K189).
RESTATE_FACTOR = 1.5
EXPECTED_CURRENCY = "USD"
ERROR_TEXT_MAX = 200
SOURCE_CODE_MAX = 40


class _Connector:
    """What ``base.perform`` reads from a connector: a name and a version."""

    name = NAME
    version = VERSION


CONNECTOR = _Connector()


@dataclass(frozen=True)
class YahooSeries:
    """One Yahoo series: the registry entry the page reads for the legend (``view.REGISTRY``)."""

    key: str
    symbol: str
    label: str
    basis: str
    citation: str
    history_note: str | None
    value_field: str
    instrument_type: str


SERIES: Mapping[str, YahooSeries] = {
    "sp500ew": YahooSeries(
        key="sp500ew",
        symbol="^SP500EW",
        label="S&P 500 Equal Weight",
        basis="monthly close as served by Yahoo",
        citation=(
            "S&P Dow Jones Indices LLC, S&P 500 Equal Weight Index (price index) [^SP500EW], via Yahoo Finance; "
            "https://query1.finance.yahoo.com/v8/finance/chart/%5ESP500EW"
        ),
        history_note=(
            "The first monthly bar on Yahoo is 2007-01 (owner run, 2026-12-13); "
            "months before 2013-12 are not stored."
        ),
        value_field="close",
        instrument_type="INDEX",
    ),
    "rsp": YahooSeries(
        key="rsp",
        symbol="RSP",
        label="RSP (S&P 500 equal-weight ETF, dividend-adjusted)",
        basis="monthly close as served by Yahoo, adjusted for dividends",
        citation=(
            "Invesco S&P 500 Equal Weight ETF [RSP], via Yahoo Finance; "
            "https://query1.finance.yahoo.com/v8/finance/chart/RSP"
        ),
        history_note=(
            "The first monthly bar on Yahoo is 2003-05 (owner run, 2026-12-13); months before 2013-12 are not "
            "stored. The adjusted close is restated by the source whenever a dividend is paid, and each "
            "restatement is a new stored vintage."
        ),
        value_field="adjclose",
        instrument_type="ETF",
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


def build_request(series: YahooSeries) -> base.Request:
    """``.../v8/finance/chart/<symbol>?range=max&interval=1d`` with the one User-Agent. No date, no key."""
    return base.Request(
        source_key=f"{NAME}:{series.key}",
        route="chart",
        url=f"{CHART_URL_BASE}/{quote(series.symbol, safe='')}",
        params=dict(REQUEST_PARAMS),
        headers={"User-Agent": USER_AGENT},
    )


def _refuse_constant(_name: str) -> Any:
    raise ValueError("non-finite number token")


def _object(value: Any, name: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise base.ParseError(f"{name} is not an object")
    return value


def _list(value: Any, name: str) -> list[Any]:
    if not isinstance(value, list):
        raise base.ParseError(f"{name} is not a list")
    return value


def _first_object(value: Any, name: str) -> dict[str, Any]:
    items = _list(value, name)
    if not items:
        raise base.ParseError(f"{name} is empty")
    return _object(items[0], f"{name}[0]")


def parse(body: bytes, series: YahooSeries) -> list[tuple[str, float]]:
    """Ascending ``(YYYY-MM-01, value)`` pairs on or after ``START_DATE``; ``ParseError`` otherwise.

    Every message is fixed text, a key path or a count, never a fragment of the body.
    """
    try:
        text = body.decode("utf-8")
    except UnicodeDecodeError:
        raise base.ParseError("body is not valid UTF-8") from None
    try:
        document = json.loads(text, parse_constant=_refuse_constant)
    except (ValueError, RecursionError):
        raise base.ParseError("body is not valid JSON") from None
    chart = _object(_object(document, "document").get("chart"), "chart")
    error = chart.get("error")
    if error is not None:
        code = error.get("code") if isinstance(error, dict) else None
        shown = code[:SOURCE_CODE_MAX] if isinstance(code, str) and code else "error object"
        raise base.ParseError(shown, code="source_error")
    result = _first_object(chart.get("result"), "chart.result")
    meta = _object(result.get("meta"), "meta")
    if meta.get("currency") != EXPECTED_CURRENCY:
        raise base.ParseError("meta.currency is not the expected value")
    if meta.get("instrumentType") != series.instrument_type:
        raise base.ParseError("meta.instrumentType is not the expected value")
    stamps = _list(result.get("timestamp"), "timestamp")
    for stamp in stamps:
        if isinstance(stamp, bool) or not isinstance(stamp, int):
            raise base.ParseError("timestamp holds a value that is not an integer")
    if any(later <= earlier for earlier, later in zip(stamps, stamps[1:], strict=False)):
        raise base.ParseError("timestamps are not strictly ascending")
    indicators = _object(result.get("indicators"), "indicators")
    quote_block = _first_object(indicators.get("quote"), "indicators.quote")
    closes = _list(quote_block.get("close"), "indicators.quote[0].close")
    if len(closes) != len(stamps):
        raise base.ParseError("close and timestamp differ in length")
    if series.value_field == "adjclose":
        adj_block = _first_object(indicators.get("adjclose"), "indicators.adjclose")
        values = _list(adj_block.get("adjclose"), "indicators.adjclose[0].adjclose")
        if len(values) != len(stamps):
            raise base.ParseError("adjclose and timestamp differ in length")
    else:
        values = closes
    try:
        moments = [dt.datetime.fromtimestamp(stamp, NEW_YORK) for stamp in stamps]
    except (OverflowError, OSError, ValueError):
        raise base.ParseError("a timestamp is out of range") from None
    # the final row is a live quote: it is not on the first of a month, or it repeats the month before it
    if moments and (
        moments[-1].day != 1
        or (len(moments) >= 2 and (moments[-1].year, moments[-1].month) == (moments[-2].year, moments[-2].month))
    ):
        moments.pop()
        values = values[: len(moments)]
    out: list[tuple[str, float]] = []
    seen: set[str] = set()
    for moment, value in zip(moments, values, strict=True):
        if moment.day != 1:
            raise base.ParseError("a bar is not on the first of a month: the granularity changed")
        date = f"{moment.year:04d}-{moment.month:02d}-01"
        if date in seen:
            raise base.ParseError("two bars in one month: the granularity changed")
        seen.add(date)
        if value is None:
            continue
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise base.ParseError("a value is not a number")
        number = float(value)
        if not math.isfinite(number):
            raise base.ParseError("a value is not finite")
        if date < START_DATE:
            continue
        out.append((date, number))
    if not out:
        raise base.ParseError(f"no usable bar on or after {START_DATE}")
    return out


def _error_text(text: str) -> str:
    return redact_text(text)[:ERROR_TEXT_MAX]


def _restated(
    series: YahooSeries, rows: list[tuple[str, float]], previous: Mapping[str, float]
) -> list[str]:
    """``restated:<key>:<date>`` for each date whose new value is beyond ``RESTATE_FACTOR`` of the stored one."""
    problems: list[str] = []
    for date, value in rows:
        stored = previous.get(date)
        if stored is None or stored <= 0.0 or value <= 0.0:
            continue
        if max(value / stored, stored / value) > RESTATE_FACTOR:
            problems.append(f"restated:{series.key}:{date}")
    return problems


def ingest(
    conn: sqlite3.Connection, series: YahooSeries, payload: base.Payload, *, now: Any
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
            previous = store.previous_by_date(conn, series.key, [d for d, _ in rows])
            problems = base.check_series(
                _Entry(series.key), rows, stored_before[-RATIO_WINDOW:], previous
            )
            problems += _restated(series, rows, previous)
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
            conn, series.key, changed, fetch_id=fetch_id, known_at=known_at, basis=series.basis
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
