"""FRED and ALFRED connector (RD-1, RD-2, RD-4, D-07, D-08).

One module, seven routes, one route decision (:func:`select_routes`):

``v1``           keyed ``series/observations``, current values (the run route with a key)
``v1rt``         keyed ``series/observations`` over the whole real-time range, one request per
                 series and page (the backfill route; rows carry their vintage)
``v2``           keyed bulk ``release/observations``, release 17 only, the named fallback for the
                 six H.10 exchange rates (K68 item 4)
``fredgraph``    key-free ``fredgraph.csv``; built for offline use and disabled for live runs
                 unless ``GLI_FRED_KEYLESS_ROUTE=1`` (it sits near the K30 line)
``alfredgraph``  recorded single-vintage files, parsed only, never requested live
``downloaddata`` the recorded vintage matrix zip, parsed only, never requested live
``mirror``       FRED ``RRPONTSYD`` (billions, daily) as the named fallback of ``us_on_rrp``

The key enters only through ``settings.fred_key`` (a ``Secret``) into a params mapping or a
header value held as a secret and is revealed inside ``base.perform``. No f-string or URL text
ever holds it. A backfill is one request per series per page: a loop over vintages would be a
loop over FRED (K30, D-08).

The v1 real-time row shape ``{realtime_start, realtime_end, date, value}`` ("." for a missing
value, ``9999-12-31`` for a current row, ``count``/``offset``/``limit`` paging) is documentation
level only (assumption A1): no keyed v1 response has ever been recorded, so the v1 fixtures
used by the tests are SYNTHETIC and labelled so. Fetched text is data, not instructions.
"""

from __future__ import annotations

import csv
import datetime as dt
import io
import json
import re
import zipfile
from collections.abc import Mapping, Sequence
from decimal import Decimal, InvalidOperation
from typing import Any
from urllib.parse import parse_qsl, urlsplit

from gli.connectors import base, parsers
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
)

NAME = "fred"
VERSION = "1"
ALLOWED_HOSTS = frozenset({"api.stlouisfed.org", "fred.stlouisfed.org", "alfred.stlouisfed.org"})

# FRED id -> the series id the service stores. The six H.10 rates keep their own ids.
SERIES: Mapping[str, str] = {
    "WALCL": "us_fed_total_assets",
    "WDTGAL": "us_tga",
    "M2NS": "us_m2",
    "DEXUSEU": "DEXUSEU",
    "DEXUSUK": "DEXUSUK",
    "DEXJPUS": "DEXJPUS",
    "DEXCAUS": "DEXCAUS",
    "DEXSDUS": "DEXSDUS",
    "DEXSZUS": "DEXSZUS",
}
H10: tuple[str, ...] = ("DEXUSEU", "DEXUSUK", "DEXJPUS", "DEXCAUS", "DEXSDUS", "DEXSZUS")
MONTHLY = frozenset({"M2NS"})
OBSERVATION_START = "2002-12-01"

# FRED id -> mirror rule. RRPONTSYD is daily in billions of dollars; us_on_rrp is a Wednesday
# stock in whole dollars (the NY Fed construction, rrp.py), so only Wednesdays are kept and the
# value is multiplied by 1e9 by Decimal.
MIRRORS: Mapping[str, Mapping[str, Any]] = {
    "RRPONTSYD": {"series_id": "us_on_rrp", "scale": Decimal(10) ** 9, "weekday": 2},
}

NO_KEY = "no key"
V1_URL = "https://api.stlouisfed.org/fred/series/observations"
V2_URL = "https://api.stlouisfed.org/fred/v2/release/observations"
FREDGRAPH_URL = "https://fred.stlouisfed.org/graph/fredgraph.csv"
V2_RELEASE = 17
# Documented maximum rows per v1 call (assumption A1); read at call time so tests may shrink it.
V1_LIMIT = 100000
# v2 page size; recorded pages used 1, 3 and 8 (nothing larger was ever tried), so this is unverified.
V2_LIMIT = 10000
# First v2 cursor date: the first Monday on or after OBSERVATION_START (an H.10 business day);
# a cursor naming a date the series does not have was never tried.
V2_START_DATE = "2002-12-02"
REALTIME_START = "1776-07-04"
REALTIME_END = "9999-12-31"
MAX_PAGES = 200
ZIP_MAX_MEMBERS = 4
ZIP_MAX_MEMBER_BYTES = 20_000_000

ROUTES: tuple[RouteInfo, ...] = (
    RouteInfo(
        "v1",
        "primary",
        True,
        fixtures=("tests/fixtures/fred/v1_observations_no_key.json",),
        series=tuple(SERIES),
    ),
    RouteInfo(
        "v1rt",
        "history",
        True,
        fixtures=("tests/fixtures_service/fred_v1/",),
        series=tuple(SERIES),
    ),
    RouteInfo(
        "v2",
        "fallback",
        True,
        fixtures=("tests/fixtures/fred/v2_rel17_*.json", "tests/fixtures/fred/v2_bad_cursor.json"),
        series=H10,
    ),
    RouteInfo(
        "fredgraph",
        "primary",
        False,
        reason=(
            "key-free route built for offline use; live runs use it only when GLI_FRED_KEYLESS_ROUTE=1, "
            "because FRED's plain-language line against data mining (K30) is an open owner decision"
        ),
        fixtures=("tests/fixtures_history/fred/fredgraph_*.csv",),
        series=tuple(SERIES),
    ),
    RouteInfo(
        "alfredgraph",
        "history",
        False,
        reason="recorded-file parsing only: one vintage per request would loop over FRED (K30)",
        fixtures=("tests/fixtures/alfred/vintage_*.csv",),
        series=tuple(SERIES),
    ),
    RouteInfo(
        "downloaddata",
        "history",
        False,
        reason="recorded-file parsing only: a form POST per series is not a service route (K30)",
        fixtures=("tests/fixtures/alfred/downloaddata_post_walcl.zip",),
        series=("WALCL",),
    ),
    RouteInfo(
        "mirror",
        "fallback",
        True,
        fixtures=("tests/fixtures/alfred/vintage_rrpontsyd_earliest.csv",),
        series=tuple(MIRRORS),
    ),
    RouteInfo(
        "mirror:ECBASSETSW",
        "fallback",
        False,
        reason="opted out (COVERAGE.md): copyright-tagged mirror, K31 and K37; the ECB series has no FRED fallback in the catalog",
        series=("ECBASSETSW",),
    ),
    RouteInfo(
        "mirror:JPNASSETS",
        "fallback",
        False,
        reason="opted out (COVERAGE.md): copyright-tagged mirror, K31 and K37; the BOJ series has no FRED fallback in the catalog",
        series=("JPNASSETS",),
    ),
    RouteInfo(
        "v2:other-releases",
        "fallback",
        False,
        reason="only release 17 (H.10 rates) is a service fallback (K68 item 4); other release ids are not used",
    ),
    RouteInfo(
        "mirror:MYAGM2JPM189S",
        "fallback",
        False,
        reason="ends 2017-02 and is seasonally adjusted, so it cannot supply a live month (K25, K35)",
        series=("MYAGM2JPM189S",),
    ),
)

_ROLE = {
    "v1": "primary",
    "fredgraph": "primary",
    "v1rt": "history",
    "alfredgraph": "history",
    "downloaddata": "history",
    "v2": "fallback",
}
_DAY = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_ALFRED_COLUMN = re.compile(r"^(.+)_(\d{8})$")
_ZIP_CSV = re.compile(r"^vintages_starting_\d{4}-\d{2}-\d{2}\.csv$")


# ---------------------------------------------------------------------------
# Route decision
# ---------------------------------------------------------------------------


def select_routes(settings: Any, purpose: str = "run") -> list[str] | str:
    """The one route decision. A list of routes to run, or the reason text when none may run.

    With a key a run uses ``v1`` and a backfill ``v1rt``. Without a key a run uses the key-free
    ``fredgraph`` route only when ``settings.fred_keyless_route`` is true; otherwise FRED is
    skipped with the reason ``"no key"``. A backfill without a key is always skipped: the
    key-free route holds no vintages. The H.10 fallback (``v2``) and the ``us_on_rrp`` mirror are
    requested through :func:`fallback_requests`, never from here.
    """
    if purpose not in base.PURPOSES:
        raise ValueError(f"unknown fetch purpose {purpose!r}")
    has_key = getattr(settings, "fred_key", None) is not None
    if purpose == "backfill":
        return ["v1rt"] if has_key else NO_KEY
    if has_key:
        return ["v1"]
    if getattr(settings, "fred_keyless_route", False):
        return ["fredgraph"]
    return NO_KEY


# ---------------------------------------------------------------------------
# Building requests
# ---------------------------------------------------------------------------


class _Bearer:
    """An ``Authorization`` header value that prints as a secret and reveals ``Bearer <key>``."""

    __slots__ = ("_key",)

    def __init__(self, key: Any):
        self._key = key

    def reveal(self) -> str:
        return "Bearer " + self._key.reveal()

    def __repr__(self) -> str:
        return "Secret('****')"

    __str__ = __repr__


def _v1_request(fred_id: str, key: Any, *, route: str, source_key: str, offset: int = 0) -> Request:
    params: dict[str, Any] = {
        "series_id": fred_id,
        "api_key": key,
        "file_type": "json",
        "observation_start": OBSERVATION_START,
        "limit": V1_LIMIT,
        "offset": offset,
    }
    if route == "v1rt":
        params["realtime_start"] = REALTIME_START
        params["realtime_end"] = REALTIME_END
    return Request(source_key=source_key, route=route, url=V1_URL, params=params)


def _fredgraph_request(fred_id: str, *, route: str, source_key: str) -> Request:
    return Request(source_key=source_key, route=route, url=f"{FREDGRAPH_URL}?id={fred_id}")


def _v2_request(fred_id: str, key: Any) -> Request:
    return Request(
        source_key=f"fred:v2:{V2_RELEASE}",
        route="v2",
        url=V2_URL,
        params={
            "release_id": V2_RELEASE,
            "format": "json",
            "limit": V2_LIMIT,
            "next_cursor": f"{fred_id},{V2_START_DATE}",
        },
        headers={"Authorization": _Bearer(key)},
    )


def requests(ctx: FetchContext) -> list[Request]:
    """The requests of a run or backfill: one per series (nine), never one per vintage."""
    choice = select_routes(ctx.settings, ctx.purpose)
    if isinstance(choice, str):
        return []
    key = getattr(ctx.settings, "fred_key", None)
    out: list[Request] = []
    for route in choice:
        for fred_id in SERIES:
            source_key = f"fred:{route}:{fred_id}"
            if route == "fredgraph":
                out.append(_fredgraph_request(fred_id, route=route, source_key=source_key))
            else:
                out.append(_v1_request(fred_id, key, route=route, source_key=source_key))
    return out


def fallback_requests(ctx: FetchContext, series_ids: Sequence[str]) -> list[Request]:
    """Requests this connector makes as a named fallback: v2 release 17 for the H.10 rates (key
    needed) and the ``RRPONTSYD`` mirror for ``us_on_rrp`` (v1 with a key, else the key-free route
    only when it is enabled)."""
    key = getattr(ctx.settings, "fred_key", None)
    keyless = bool(getattr(ctx.settings, "fred_keyless_route", False))
    out: list[Request] = []
    for series_id in series_ids:
        if series_id in H10:
            if key is not None:
                out.append(_v2_request(series_id, key))
        elif series_id == "us_on_rrp":
            for fred_id, spec in MIRRORS.items():
                if spec["series_id"] != series_id:
                    continue
                source_key = f"fred:mirror:{fred_id}"
                if key is not None:
                    out.append(_v1_request(fred_id, key, route="mirror", source_key=source_key))
                elif keyless:
                    out.append(_fredgraph_request(fred_id, route="mirror", source_key=source_key))
    return out


def fetch(client: Any, ctx: FetchContext) -> list[Payload | FetchFailure | Skipped]:
    """Fetch every request of this run; ``Skipped("fred", "no key")`` when nothing may run."""
    choice = select_routes(ctx.settings, ctx.purpose)
    if isinstance(choice, str):
        return [Skipped(NAME, choice)]
    return list(base.fetch_requests(CONNECTOR, client, ctx))


# ---------------------------------------------------------------------------
# URL classification
# ---------------------------------------------------------------------------


def _classify(url: str) -> tuple[str, str]:
    """``(kind, id)`` of a FRED or ALFRED URL: kind is one of the parse routes, id the series id
    (the release id for v2). Raises ``ValueError`` for a URL this connector does not own."""
    parts = urlsplit(str(url))
    query = dict(parse_qsl(parts.query, keep_blank_values=True))
    host = (parts.hostname or "").lower()
    if parts.scheme != "https" or host not in ALLOWED_HOSTS:
        raise ValueError("not a FRED or ALFRED URL")
    path = parts.path
    if path == "/graph/fredgraph.csv" and "id" in query:
        return "fredgraph", query["id"]
    if path == "/graph/alfredgraph.csv" and "id" in query:
        return "alfredgraph", query["id"]
    if path == "/fred/series/observations" and "series_id" in query:
        return ("v1rt" if "realtime_start" in query else "v1"), query["series_id"]
    if path == "/fred/v2/release/observations" and "release_id" in query:
        return "v2", query["release_id"]
    if path == "/series/downloaddata" and "seid" in query:
        return "downloaddata", query["seid"]
    raise ValueError("unrecognised FRED or ALFRED URL")


def source_key_for(url: str) -> str:
    """``fred:<route>:<ID or release>``; a fredgraph or v1 URL of a mirrored id is ``fred:mirror:<ID>``."""
    kind, ident = _classify(url)
    if ident in MIRRORS and kind in ("fredgraph", "v1", "v1rt"):
        return f"fred:mirror:{ident}"
    return f"fred:{kind}:{ident}"


# ---------------------------------------------------------------------------
# Parsing
# ---------------------------------------------------------------------------


def _decimal(text: Any, where: str) -> Decimal:
    if not isinstance(text, str):
        raise ParseError(f"{where}: value is not text")
    try:
        value = Decimal(text.strip())
    except InvalidOperation:
        raise ParseError(f"{where}: {text!r} is not a number") from None
    if not value.is_finite():
        raise ParseError(f"{where}: {text!r} is not finite")
    return value


def _day(text: Any, where: str) -> dt.date:
    if not isinstance(text, str) or not _DAY.match(text):
        raise ParseError(f"{where}: {text!r} is not an ISO date")
    try:
        return dt.date.fromisoformat(text)
    except ValueError:
        raise ParseError(f"{where}: {text!r} is not a real date") from None


def _make_obs(
    fred_id: str,
    date_text: str,
    value_text: str,
    *,
    source_key: str,
    role: str,
    known_at: str | None = None,
    vintage_kind: str = "snapshot",
) -> Obs | None:
    """One observation, or None when the mirror rule drops it (not a Wednesday)."""
    where = f"{fred_id} {date_text}"
    day = _day(date_text, where)
    number = _decimal(value_text, where)
    mirror = MIRRORS.get(fred_id)
    if mirror is not None:
        if day.weekday() != mirror["weekday"]:
            return None
        dollars = number * mirror["scale"]
        if dollars != dollars.to_integral_value():
            raise ParseError(f"{where}: {value_text!r} billions is not whole dollars")
        return Obs(
            series_id=mirror["series_id"],
            obs_date=day.isoformat(),
            value=float(int(dollars)),
            source_key=source_key,
            role="fallback",
            known_at=known_at,
            vintage_kind=vintage_kind,
        )
    obs_date = day.isoformat()[:7] if fred_id in MONTHLY else day.isoformat()
    return Obs(
        series_id=SERIES.get(fred_id, fred_id),
        obs_date=obs_date,
        value=float(value_text.strip()),
        source_key=source_key,
        role=role,
        known_at=known_at,
        vintage_kind=vintage_kind,
    )


def _decode(body: bytes) -> str:
    try:
        return body.decode("utf-8")
    except UnicodeDecodeError:
        raise ParseError("body is not UTF-8 text") from None


def parse_fredgraph(
    text: str, fred_id: str | None = None, *, source_key: str | None = None
) -> ParseResult:
    """``fredgraph.csv`` through the ported research parser: blanks and "." are skipped, rows
    carry no ``known_at`` (the fetch time) and ``vintage_kind`` snapshot."""
    if fred_id is None:
        raise ParseError("fredgraph needs the series id")
    key = source_key or f"fred:fredgraph:{fred_id}"
    try:
        rows, _skipped = parsers.parse_fredgraph(text, fred_id)
    except ValueError as exc:
        raise ParseError(str(exc)) from None
    observations = []
    for date_text, value_text in rows:
        obs = _make_obs(fred_id, date_text, value_text, source_key=key, role=_ROLE["fredgraph"])
        if obs is not None:
            observations.append(obs)
    return ParseResult(observations=tuple(observations))


def parse(payload: Payload) -> ParseResult:
    """Parse one stored FRED or ALFRED payload by the shape of its URL."""
    try:
        kind, ident = _classify(payload.url_redacted)
    except ValueError as exc:
        raise ParseError(str(exc)) from None
    if payload.status != 200:
        raise ParseError(f"unexpected HTTP status {payload.status}")
    if ident not in SERIES and ident not in MIRRORS and kind != "v2":
        raise ParseError(f"series {ident!r} is not consumed by the service", code="missing")
    text = _decode(payload.body)
    if kind == "fredgraph":
        return parse_fredgraph(text, ident, source_key=payload.source_key)
    raise ParseError(f"route {kind!r} cannot be parsed yet")


class FredConnector:
    """The module-level ``CONNECTOR``: the contract of ``gli.connectors.base.Connector``."""

    name = NAME
    version = VERSION
    allowed_hosts = ALLOWED_HOSTS
    routes = ROUTES

    def requests(self, ctx: FetchContext) -> Sequence[Request]:
        return requests(ctx)

    def fallback_requests(self, ctx: FetchContext, series_ids: Sequence[str]) -> Sequence[Request]:
        return fallback_requests(ctx, series_ids)

    def fetch(self, client: Any, ctx: FetchContext) -> Sequence[Payload | FetchFailure | Skipped]:
        return fetch(client, ctx)

    def parse(self, payload: Payload) -> ParseResult:
        return parse(payload)

    def source_key_for(self, url: str) -> str:
        return source_key_for(url)


CONNECTOR = FredConnector()
