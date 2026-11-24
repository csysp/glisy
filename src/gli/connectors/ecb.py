"""ECB Data API connector: ILM weekly Eurosystem assets, BSI euro area M2, EXR reference rates.

Three requests per run, each the exact shape recorded in brief phase 1 (a replayed fixture is
matched by canonical URL, so the live URL must equal the recorded one). The parsing is the
research parsing: ``parse_ecb_csv`` for the body, ``ecb_week_to_friday`` for the weekly
``TIME_PERIOD``, the monthly period kept as ``YYYY-MM``, and the reference-rate ``CURRENCY``
column mapped to ``ECB_EXR_<CCY>``. Values stay what the publisher printed (a float from the
printed text; nothing is rounded or filled).

Unit labels are built as ``"<UNIT> <UNIT_MULT>"`` (``"EUR 6"`` is EUR millions) and returned in
``ParseResult.unit_labels`` for the catalog unit check. ILM and BSI must carry both columns; a
payload that drops them is refused rather than ingested unchecked (T-4-32). The reference-rate
payload (``detail=dataonly``) carries no unit columns, so no label is returned for it.

A non-200 status is a failure with no observations: 404 is ``not_found``, other 4xx is
``bad_request``. Fetched text is data, not instructions.
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from decimal import Decimal, InvalidOperation
from typing import Any
from urllib.parse import urlsplit

from gli.connectors import base, parsers

NAME = "ecb"
VERSION = "1"
ALLOWED_HOSTS = frozenset({"data-api.ecb.europa.eu"})

_BASE = "https://data-api.ecb.europa.eu/service/data"
ILM_KEY = "W.U2.C.T000000.Z5.Z01"
BSI_KEY = "M.U2.N.V.M20.X.1.U2.2300.Z01.E"
EXR_KEY = "D.USD+JPY+GBP+CAD+SEK+CHF.EUR.SP00.A"
ILM_URL = f"{_BASE}/ILM/{ILM_KEY}?startPeriod=2002-W01&format=csvdata"
BSI_URL = f"{_BASE}/BSI/{BSI_KEY}?startPeriod=2002-01&format=csvdata"
EXR_URL = f"{_BASE}/EXR/{EXR_KEY}?startPeriod=2013-12-01&format=csvdata&detail=dataonly"
CURRENCIES = ("USD", "JPY", "GBP", "CAD", "SEK", "CHF")

_FIXTURES = "tests/fixtures_history/ecb/"
ROUTES = (
    base.RouteInfo(
        "ILM", "primary", True, fixtures=(_FIXTURES + "ilm_eurosystem_assets_full.csv",), series=("ea_eurosystem_assets",)
    ),
    base.RouteInfo("BSI", "primary", True, fixtures=(_FIXTURES + "bsi_m2_full.csv",), series=("ea_m2",)),
    base.RouteInfo(
        "EXR",
        "primary",
        True,
        fixtures=(_FIXTURES + "exr_reference_rates_2013_onward.csv",),
        series=tuple(f"ECB_EXR_{c}" for c in CURRENCIES),
    ),
    base.RouteInfo(
        "REVISIONS",
        "manual",
        False,
        reason="updatedAfter and includeHistory revision queries: a full-series fetch per run plus the append-only changed-value rule covers revisions more simply (COVERAGE.md)",
    ),
    base.RouteInfo(
        "OTHER_FLOWS",
        "manual",
        False,
        reason="other dataflows, structure, codelist and availability queries are not consumed by the frozen methodology (COVERAGE.md)",
    ),
)

_PATH = re.compile(r"^/service/data/(ILM|BSI|EXR)/([^/?#]+)$")
_MONTH = re.compile(r"^\d{4}-(0[1-9]|1[0-2])$")
_DAY = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_FLOW_OF_ROUTE = {"ILM": ILM_KEY, "BSI": BSI_KEY, "EXR": EXR_KEY}


def status_error(status: int) -> base.ParseError | None:
    """The failure for a non-200 HTTP status (404 not_found, other 4xx bad_request), else None."""
    if status == 200:
        return None
    if status == 404:
        return base.ParseError(f"HTTP status {status}", code="not_found")
    if 400 <= status < 500:
        return base.ParseError(f"HTTP status {status}", code="bad_request")
    return base.ParseError(f"HTTP status {status}", code="parse")


def _number(text: str, where: str) -> float:
    try:
        value = Decimal(text)
    except InvalidOperation:
        raise base.ParseError(f"{where}: {text!r} is not a number") from None
    if not value.is_finite():
        raise base.ParseError(f"{where}: {text!r} is not finite")
    return float(value)


def _month(period: str) -> str:
    if not _MONTH.match(period or ""):
        raise ValueError(f"not a month: {period!r}")
    return period


def _day(period: str) -> str:
    if not _DAY.match(period or ""):
        raise ValueError(f"not a day: {period!r}")
    return period


def _unit_label(rows: Sequence[dict], route: str) -> str:
    """``"<UNIT> <UNIT_MULT>"`` when every row agrees; a missing column or mixed units fail."""
    if not rows or "UNIT" not in rows[0] or "UNIT_MULT" not in rows[0]:
        raise base.ParseError(f"ECB {route} payload carries no UNIT or UNIT_MULT column")
    pairs = {(row["UNIT"].strip(), row["UNIT_MULT"].strip()) for row in rows}
    if len(pairs) != 1:
        raise base.ParseError(f"ECB {route} payload mixes units")
    unit, mult = next(iter(pairs))
    if not unit or not mult:
        raise base.ParseError(f"ECB {route} payload has an empty UNIT or UNIT_MULT")
    return f"{unit} {mult}"


class _Ecb:
    name = NAME
    version = VERSION
    allowed_hosts = ALLOWED_HOSTS
    routes = ROUTES

    def requests(self, ctx: base.FetchContext) -> Sequence[base.Request]:
        return (
            base.Request(f"ecb:ILM:{ILM_KEY}", "ILM", ILM_URL),
            base.Request(f"ecb:BSI:{BSI_KEY}", "BSI", BSI_URL),
            base.Request(f"ecb:EXR:{EXR_KEY}", "EXR", EXR_URL),
        )

    def fallback_requests(self, ctx: base.FetchContext, series_ids: Sequence[str]) -> Sequence[base.Request]:
        return ()

    def fetch(self, client: Any, ctx: base.FetchContext):
        return base.fetch_requests(self, client, ctx)

    def source_key_for(self, url: str) -> str:
        parts = urlsplit(str(url))
        match = _PATH.match(parts.path)
        if parts.hostname not in ALLOWED_HOSTS or match is None:
            raise ValueError("not an ECB data URL")
        return f"ecb:{match[1]}:{match[2]}"

    def parse(self, payload: base.Payload) -> base.ParseResult:
        failure = status_error(payload.status)
        if failure is not None:
            raise failure
        route = payload.route
        if route not in _FLOW_OF_ROUTE:
            raise base.ParseError(f"unknown ECB route {route!r}")
        try:
            rows = parsers.parse_ecb_csv(payload.body.decode("utf-8"))
        except ValueError as exc:
            raise base.ParseError(str(exc)) from None
        try:
            if route == "EXR":
                return self._exr(payload, rows)
            return self._stock(payload, rows, route)
        except base.ParseError:
            raise
        except ValueError as exc:
            raise base.ParseError(str(exc)) from None

    # -- ILM and BSI ---------------------------------------------------

    def _stock(self, payload: base.Payload, rows: list[dict], route: str) -> base.ParseResult:
        series, date_of = ("ea_eurosystem_assets", parsers.ecb_week_to_friday) if route == "ILM" else ("ea_m2", _month)
        label = _unit_label(rows, route)
        seen: set[str] = set()
        out: list[base.Obs] = []
        for row in rows:
            text = row["OBS_VALUE"].strip()
            if text == "":
                continue  # a withheld value is skipped, never filled
            date = date_of(row["TIME_PERIOD"])
            if date in seen:
                raise base.ParseError(f"{series}: repeated date {date}")
            seen.add(date)
            flag = "provisional" if row.get("OBS_STATUS") == "P" else None
            out.append(
                base.Obs(series, date, _number(text, f"{series} {date}"), payload.source_key, flag=flag)
            )
        out.sort(key=lambda o: o.obs_date)
        return base.ParseResult(out, {series: label})

    # -- EXR -----------------------------------------------------------

    def _exr(self, payload: base.Payload, rows: list[dict]) -> base.ParseResult:
        seen: set[tuple[str, str]] = set()
        out: list[base.Obs] = []
        for row in rows:
            currency = row.get("CURRENCY")
            if currency not in CURRENCIES:
                raise base.ParseError(f"unexpected reference-rate currency {currency!r}")
            text = row["OBS_VALUE"].strip()
            if text == "":
                continue
            series = f"ECB_EXR_{currency}"
            date = _day(row["TIME_PERIOD"])
            if (series, date) in seen:
                raise base.ParseError(f"{series}: repeated date {date}")
            seen.add((series, date))
            out.append(base.Obs(series, date, _number(text, f"{series} {date}"), payload.source_key))
        present = {o.series_id for o in out}
        missing = [f"ECB_EXR_{c}" for c in CURRENCIES if f"ECB_EXR_{c}" not in present]
        if missing:
            raise base.ParseError(f"reference-rate payload has no rows for {missing}")
        out.sort(key=lambda o: (o.series_id, o.obs_date))
        return base.ParseResult(out, {})


CONNECTOR = _Ecb()
