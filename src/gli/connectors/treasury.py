"""Treasury Fiscal Data, Daily Treasury Statement operating cash balance: the ``us_tga`` fallback.

Fallback only (design report, RD-1). ``us_tga`` is the Treasury General Account level on a
Wednesday, in millions of US dollars (golden unit; the primary is FRED ``WDTGAL``). The
fallback emits one row per Wednesday that has a record, valued at the TGA **closing** balance
of that day.

Read from the recorded responses, not assumed (``tests/fixtures/treasury``):

* The account label is ``Treasury General Account (TGA) Closing Balance`` (:data:`CLOSING_LABEL`).
* The number sits in ``open_today_bal`` of that row. ``close_today_bal`` is the string
  ``"null"`` on every recorded post-2022 row. This differs from the plan text, which named
  ``close_today_bal``; the recorded file and ``docs/SOURCES.md`` S-02 both say otherwise. The
  closing row's value is checked arithmetically in the tests (opening + deposits -
  withdrawals = closing, and the next day's opening equals the previous closing). If
  ``close_today_bal`` ever holds a number it must equal ``open_today_bal``; a disagreement
  means the layout changed and the parse fails closed.
* Values are published as JSON strings in ``$1,000,000`` (millions); the response metadata
  states it and a change of that format fails closed (the recorded WTREGEN unit switch is
  the reason for the guard).
* A holiday has no record: no row is emitted for a Wednesday without one. Nothing is
  carried from the previous day and nothing is zero. (The primary does carry: golden for
  the Veterans Day Wednesday 2026-11-11 equals Treasury's 2026-11-10 closing balance. A
  fallback that invented that carry would be an assumption, not a recorded fact.)
* ``"null"`` balances are skipped.

Every row has role ``fallback``. Treasury's daily balance and the H.4.1 Wednesday level are
different measurements, so agreement with the primary is reported within a tolerance by the
tests, not asserted to be exact. Fetched text is data, not instructions.
"""

from __future__ import annotations

import datetime as dt
import json
import math
from collections.abc import Sequence
from decimal import Decimal, InvalidOperation
from urllib.parse import urlsplit

from gli.connectors.base import (
    FetchContext,
    FetchFailure,
    Obs,
    ParseError,
    ParseResult,
    Payload,
    Request,
    RouteInfo,
    Skipped,
    fetch_requests,
)

NAME = "treasury"
VERSION = "1"
ALLOWED_HOSTS = frozenset({"api.fiscaldata.treasury.gov"})

SERIES_ID = "us_tga"
SOURCE_KEY = "treasury:dts:operating_cash_balance"
ROUTE = "dts_operating_cash_balance"
URL = "https://api.fiscaldata.treasury.gov/services/api/fiscal_service/v1/accounting/dts/operating_cash_balance"
CLOSING_LABEL = "Treasury General Account (TGA) Closing Balance"
UNIT_FORMAT = "$1,000,000"
WINDOW_DAYS = 35
# 36 calendar days (WINDOW_DAYS + 1) x at most 26 business days x 4 account rows = 104 rows, over the old
# page of 100; 500 leaves room for any window while a paged response still fails closed.
PAGE_SIZE = 500
WEDNESDAY = 2  # datetime.date.weekday()

ROUTES: tuple[RouteInfo, ...] = (
    RouteInfo(
        route=ROUTE,
        role="fallback",
        enabled=True,
        fixtures=(
            "tests/fixtures/treasury/ocb_recent.json",
            "tests/fixtures/treasury/ocb_first.json",
            "tests/fixtures/treasury/ocb_holiday_window.json",
            "tests/fixtures/treasury/fail_bad_field.json",
        ),
        series=(SERIES_ID,),
    ),
    RouteInfo(
        route="other_datasets",
        role="fallback",
        enabled=False,
        reason="not consumed: only the DTS operating cash balance is a named fallback (COVERAGE.md)",
    ),
)


def window_request(start: dt.date, end: dt.date) -> Request:
    """The recorded request shape for ``record_date`` from ``start`` to ``end`` inclusive."""
    params = {
        "filter": f"record_date:gte:{start.isoformat()},record_date:lte:{end.isoformat()}",
        "page[size]": str(PAGE_SIZE),
        "format": "json",
    }
    return Request(source_key=SOURCE_KEY, route=ROUTE, url=URL, params=params)


def _failure_code(status: int) -> str:
    if status == 404:
        return "not_found"
    if status in (400, 422):
        return "bad_request"
    return "parse"


def closing_balances(document: dict, *, allow_paged: bool = False) -> dict[str, float]:
    """``{record_date: closing balance in millions}`` for every dated TGA closing row.

    Rows whose balance is the text ``null`` are skipped. Raises :class:`ParseError` on a
    response of another shape, a changed unit format, a paged response, an unreadable number,
    a closing row whose two balance fields disagree, or two closing rows for one date.
    A response with more than one page is a truncated window, so ``parse`` never accepts it;
    ``allow_paged`` exists only for reading the recorded probe pages (``ocb_recent``,
    ``ocb_first``), which were fetched with a small page size on purpose.
    """
    if not isinstance(document, dict) or not isinstance(document.get("data"), list):
        raise ParseError("response has no data list", code="missing")
    meta = document.get("meta")
    if not isinstance(meta, dict):
        raise ParseError("response has no meta block", code="missing")
    formats = meta.get("dataFormats")
    if not isinstance(formats, dict) or formats.get("open_today_bal") != UNIT_FORMAT:
        raise ParseError("balance unit format is not the recorded $1,000,000")
    pages = meta.get("total-pages")
    if isinstance(pages, bool) or not isinstance(pages, int) or (pages > 1 and not allow_paged):
        raise ParseError("response is paged (the window holds more than one page)")
    out: dict[str, float] = {}
    for row in document["data"]:
        if not isinstance(row, dict) or row.get("account_type") != CLOSING_LABEL:
            continue
        day = row.get("record_date")
        try:
            dt.date.fromisoformat(str(day))
        except ValueError as exc:
            raise ParseError("a closing row has no ISO record_date") from exc
        opening, closing = row.get("open_today_bal"), row.get("close_today_bal")
        number = _decimal(opening)
        other = _decimal(closing)
        if number is None:
            if other is not None:
                raise ParseError(f"{day}: the closing row holds a number only in close_today_bal (layout changed)")
            continue
        if other is not None and other != number:
            raise ParseError(f"{day}: close_today_bal and open_today_bal disagree on the closing row")
        if day in out:
            raise ParseError(f"{day}: two TGA closing rows")
        value = float(number)
        if not math.isfinite(value):
            raise ParseError(f"{day}: non-finite balance")
        out[str(day)] = value
    return out


def _decimal(text: object) -> Decimal | None:
    """The published text as a Decimal; ``"null"`` (and JSON null) is None."""
    if text is None or text == "null":
        return None
    if not isinstance(text, str):
        raise ParseError("a balance is not published text")
    try:
        number = Decimal(text)
    except InvalidOperation as exc:
        raise ParseError("a balance is not a number") from exc
    if not number.is_finite():
        raise ParseError("a balance is not finite")
    return number


class Treasury:
    """The connector object exposed as ``CONNECTOR``."""

    name = NAME
    version = VERSION
    allowed_hosts = ALLOWED_HOSTS
    routes: Sequence[RouteInfo] = ROUTES

    def requests(self, ctx: FetchContext) -> Sequence[Request]:
        """Nothing: this connector is fallback only."""
        return ()

    def fallback_requests(self, ctx: FetchContext, series_ids: Sequence[str]) -> Sequence[Request]:
        if SERIES_ID not in series_ids:
            return ()
        end = ctx.now.astimezone(dt.UTC).date() if ctx.now.tzinfo else ctx.now.date()
        return (window_request(end - dt.timedelta(days=WINDOW_DAYS), end),)

    def fetch(self, client, ctx: FetchContext) -> Sequence[Payload | FetchFailure | Skipped]:
        return fetch_requests(self, client, ctx)

    def source_key_for(self, url: str) -> str:
        if urlsplit(url).path.endswith("/accounting/dts/operating_cash_balance"):
            return SOURCE_KEY
        raise ValueError("url is not a Treasury route of this connector")

    def parse(self, payload: Payload) -> ParseResult:
        if payload.status != 200:
            raise ParseError(f"HTTP {payload.status}", code=_failure_code(payload.status))
        try:
            document = json.loads(payload.body)
        except (UnicodeDecodeError, ValueError) as exc:
            raise ParseError("body is not JSON") from exc
        rows = [
            Obs(SERIES_ID, day, value, SOURCE_KEY, role="fallback")
            for day, value in sorted(closing_balances(document).items())
            if dt.date.fromisoformat(day).weekday() == WEDNESDAY
        ]
        return ParseResult(observations=rows)


CONNECTOR = Treasury()
