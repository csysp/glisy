"""Bank of Japan Time-Series Data Search connector: BS01 total assets and MD02 M2.

Two live requests, each the recorded shape (``format=csv&lang=en``; ``lang=en`` is always sent so
the unit label is the English text the catalog expects). ``endDate`` is the month of the fetch
clock, so with the clock in November 2026 the URLs equal the recorded sidecars. The BOJ manual
limits one ``getDataCode`` request to 250 codes and 60,000 points; one code over 24 years is far
below both.

``MD02`` prints null for 2003-01 to 2003-03 (the M2 definition break). The frozen methodology
fills those three months with the published M2+CDs values of ``MAMS3ANM2C`` (K42, K68 item 1),
flagged ``definition_step``. That route is history only: it appears in the recorded history seed
and is never requested live. Null months are never emitted as observations.

Parsing is ``parsers.parse_boj_csv`` (research parsing), which fails closed on a non-200
``STATUS`` and on a paged response (non-empty ``NEXTPOSITION``). A JSON body where CSV was
requested, or an HTTP error status, gives a failure code and no observations.
"""

from __future__ import annotations

import datetime as dt
import json
from collections.abc import Sequence
from decimal import Decimal, InvalidOperation
from typing import Any, NoReturn
from urllib.parse import parse_qs, urlsplit

from gli.connectors import base, parsers

NAME = "boj"
VERSION = "1"
ALLOWED_HOSTS = frozenset({"www.stat-search.boj.or.jp"})

_BASE = "https://www.stat-search.boj.or.jp/api/v1/getDataCode?format=csv&lang=en"
ASSETS_CODE = "MABJMTA"
M2_CODE = "MAM1NAM2M2MO"
DEFSTEP_CODE = "MAMS3ANM2C"
ASSETS_START = "200212"
M2_START = "200301"
DEFSTEP_START, DEFSTEP_END = "200301", "200303"
FLAG_DEFINITION_STEP = "definition_step"

_FIXTURES = "tests/fixtures_history/boj/"
ROUTES = (
    base.RouteInfo("BS01", "primary", True, fixtures=(_FIXTURES + "bs01_mabjmta_full.csv",), series=("jp_boj_assets",)),
    base.RouteInfo("MD02", "primary", True, fixtures=(_FIXTURES + "md02_m2_full.csv",), series=("jp_m2",)),
    base.RouteInfo(
        "MD02_DEFSTEP",
        "history",
        True,
        reason="history only: the three definition-step months come from MAMS3ANM2C, never requested live (K42)",
        fixtures=(_FIXTURES + "md02_m2cds_2003q1.csv",),
        series=("jp_m2",),
    ),
    base.RouteInfo(
        "GETMETADATA",
        "manual",
        False,
        reason="codes were discovered and pinned in Phase 1; getMetadata is not needed at run time (COVERAGE.md)",
    ),
    base.RouteInfo(
        "GETDATALAYER",
        "manual",
        False,
        reason="codes were discovered and pinned in Phase 1; getDataLayer is not needed at run time (COVERAGE.md)",
    ),
)

# route -> (db, code, series the payload feeds)
_ROUTE_CODE = {
    "BS01": ("BS01", ASSETS_CODE, "jp_boj_assets"),
    "MD02": ("MD02", M2_CODE, "jp_m2"),
    "MD02_DEFSTEP": ("MD02", DEFSTEP_CODE, "jp_m2"),
}


def _status_error(status: int) -> base.ParseError | None:
    if status == 200:
        return None
    if status == 404:
        return base.ParseError(f"HTTP status {status}", code="not_found")
    if 400 <= status < 500:
        return base.ParseError(f"HTTP status {status}", code="bad_request")
    return base.ParseError(f"HTTP status {status}", code="parse")


def _url(db: str, code: str, start: str, end: str) -> str:
    return f"{_BASE}&db={db}&code={code}&startDate={start}&endDate={end}"


def _number(text: str, where: str) -> float:
    try:
        value = Decimal(text)
    except InvalidOperation:
        raise base.ParseError(f"{where}: {text!r} is not a number") from None
    if not value.is_finite():
        raise base.ParseError(f"{where}: {text!r} is not finite")
    return float(value)


def _end_month(now: dt.datetime) -> str:
    """``YYYYMM`` of the fetch clock in UTC."""
    if now.tzinfo is None:
        raise ValueError("fetch time must be timezone aware")
    return now.astimezone(dt.UTC).strftime("%Y%m")


class _Boj:
    name = NAME
    version = VERSION
    allowed_hosts = ALLOWED_HOSTS
    routes = ROUTES

    def requests(self, ctx: base.FetchContext) -> Sequence[base.Request]:
        end = _end_month(ctx.now)
        return (
            base.Request(
                f"boj:BS01:{ASSETS_CODE}", "BS01", _url("BS01", ASSETS_CODE, ASSETS_START, end)
            ),
            base.Request(f"boj:MD02:{M2_CODE}", "MD02", _url("MD02", M2_CODE, M2_START, end)),
        )

    def fallback_requests(self, ctx: base.FetchContext, series_ids: Sequence[str]) -> Sequence[base.Request]:
        return ()

    def fetch(self, client: Any, ctx: base.FetchContext):
        return base.fetch_requests(self, client, ctx)

    def source_key_for(self, url: str) -> str:
        parts = urlsplit(str(url))
        query = parse_qs(parts.query)
        db, code = query.get("db", [""])[0], query.get("code", [""])[0]
        if parts.hostname not in ALLOWED_HOSTS or parts.path != "/api/v1/getDataCode" or not db or not code:
            raise ValueError("not a BOJ getDataCode URL")
        return f"boj:{db}:{code}"

    def parse(self, payload: base.Payload) -> base.ParseResult:
        failure = _status_error(payload.status)
        if failure is not None:
            raise failure
        if payload.route not in _ROUTE_CODE:
            raise base.ParseError(f"unknown BOJ route {payload.route!r}")
        _db, code, series = _ROUTE_CODE[payload.route]
        try:
            text = payload.body.decode("utf-8")
        except ValueError as exc:
            raise base.ParseError(str(exc)) from None
        if text.lstrip("﻿ \t\r\n").startswith("{"):
            self._json_failure(text)
        try:
            _meta, rows = parsers.parse_boj_csv(text)
        except ValueError as exc:
            raise base.ParseError(str(exc)) from None
        unit = self._checked_unit(rows, code)
        if payload.route == "MD02_DEFSTEP":
            observations = self._definition_step(payload, rows, series)
        else:
            observations = self._plain(payload, rows, series)
        return base.ParseResult(observations, {series: unit})

    # -- helpers ---------------------------------------------------------

    @staticmethod
    def _json_failure(text: str) -> NoReturn:
        """A JSON body where CSV was requested is the BOJ error shape: always a failure."""
        try:
            data = json.loads(text)
        except ValueError:
            raise base.ParseError("BOJ body is not CSV") from None
        status = data.get("STATUS") if isinstance(data, dict) else None
        code = "not_found" if status == 404 else "bad_request"
        raise base.ParseError(f"BOJ returned a JSON body where CSV was requested (STATUS {status!r})", code=code)

    @staticmethod
    def _checked_unit(rows: list[dict], code: str) -> str:
        """The single unit label of a payload that holds only ``code``, monthly."""
        if {r["series_code"] for r in rows} != {code}:
            raise base.ParseError(f"BOJ response is not only {code}")
        units = {r["unit"] for r in rows}
        if len(units) != 1:
            raise base.ParseError(f"BOJ {code}: mixed units")
        if {r["frequency"] for r in rows} != {"MONTHLY"}:
            raise base.ParseError(f"BOJ {code}: frequency is not MONTHLY")
        return units.pop()

    @staticmethod
    def _plain(payload: base.Payload, rows: list[dict], series: str) -> list[base.Obs]:
        out: dict[str, base.Obs] = {}
        for row in rows:
            if row["value"] is None:
                continue  # a null month is never emitted
            date = row["obs_date"]
            if date in out:
                raise base.ParseError(f"{series}: repeated date {date}")
            out[date] = base.Obs(series, date, _number(row["value"], f"{series} {date}"), payload.source_key)
        return sorted(out.values(), key=lambda o: o.obs_date)

    @staticmethod
    def _definition_step(payload: base.Payload, rows: list[dict], series: str) -> list[base.Obs]:
        from gli.connectors.catalog import load_catalog

        months = load_catalog()[series].definition_step_months
        by_month = {r["obs_date"]: r["value"] for r in rows}
        missing = [m for m in months if by_month.get(m) is None]
        if missing:
            raise base.ParseError(f"M2+CDs holds no value for the definition-step months {missing}")
        return [
            base.Obs(
                series,
                month,
                _number(by_month[month], f"{series} {month}"),
                payload.source_key,
                role="history",
                flag=FLAG_DEFINITION_STEP,
            )
            for month in sorted(months)
        ]


CONNECTOR = _Boj()
