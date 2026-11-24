"""NY Fed Markets API connector: reverse repo operations built into Wednesday stocks (K37, K40).

One request, the recorded shape: every reverse repo operation from 2003-01-01 to today's
America/New_York date. The parse keeps the overnight reverse repo operations and builds the
stock outstanding on each Wednesday (``rrp.wednesday_stocks``): whole US dollars, zero where
nothing is outstanding.

A Wednesday is built only when the response covers it. The last Wednesday is the one on or
before the earlier of the ``endDate`` in the request URL and the latest ``operationDate`` in the
payload, so a body that stops on a Tuesday never yields an invented zero for the Wednesday
after it.

Size note: the recorded full-history body is about 6.8 MB decoded, above the polite client's
default 5,000,000-byte cap, so the client that fetches this connector must be built with
``max_bytes >= MAX_BYTES`` (a request that is too large is a ``too_large`` failure, not data).
"""

from __future__ import annotations

import datetime as dt
from collections.abc import Sequence
from typing import Any
from urllib.parse import parse_qs, urlsplit
from zoneinfo import ZoneInfo

from gli.connectors import base, parsers, rrp

NAME = "nyfed"
VERSION = "1"
ALLOWED_HOSTS = frozenset({"markets.newyorkfed.org"})
MAX_BYTES = 10_000_000  # response cap the fetching client must allow (see the module docstring)

SERIES = "us_on_rrp"
SOURCE_KEY = "nyfed:rp:reverserepo"
START_DATE = "2003-01-01"
_NEW_YORK = ZoneInfo("America/New_York")
_BASE = "https://markets.newyorkfed.org/api/rp/results/search.json"

ROUTES = (
    base.RouteInfo(
        "rp",
        "primary",
        True,
        fixtures=("tests/fixtures_history/nyfed/rp_results_2003_onward.json",),
        series=(SERIES,),
    ),
    base.RouteInfo(
        "OTHER_ENDPOINTS",
        "manual",
        False,
        reason="other NY Fed Markets API endpoints are not consumed by the frozen methodology (COVERAGE.md)",
    ),
)


def _status_error(status: int) -> base.ParseError | None:
    if status == 200:
        return None
    if status == 404:
        return base.ParseError(f"HTTP status {status}", code="not_found")
    if 400 <= status < 500:
        return base.ParseError(f"HTTP status {status}", code="bad_request")
    return base.ParseError(f"HTTP status {status}", code="parse")


def _query_date(url: str, name: str) -> dt.date:
    values = parse_qs(urlsplit(url).query).get(name)
    if not values:
        raise base.ParseError(f"payload URL has no {name}")
    try:
        return dt.date.fromisoformat(values[0])
    except ValueError:
        raise base.ParseError(f"payload URL {name} is not an ISO date") from None


class _NyFed:
    name = NAME
    version = VERSION
    allowed_hosts = ALLOWED_HOSTS
    routes = ROUTES

    def requests(self, ctx: base.FetchContext) -> Sequence[base.Request]:
        if ctx.now.tzinfo is None:
            raise ValueError("fetch time must be timezone aware")
        today = ctx.now.astimezone(_NEW_YORK).date().isoformat()
        url = f"{_BASE}?startDate={START_DATE}&endDate={today}&operationType=reverserepo"
        return (base.Request(SOURCE_KEY, "rp", url),)

    def fallback_requests(self, ctx: base.FetchContext, series_ids: Sequence[str]) -> Sequence[base.Request]:
        return ()

    def fetch(self, client: Any, ctx: base.FetchContext):
        return base.fetch_requests(self, client, ctx)

    def source_key_for(self, url: str) -> str:
        parts = urlsplit(str(url))
        query = parse_qs(parts.query)
        if (
            parts.hostname not in ALLOWED_HOSTS
            or parts.path != "/api/rp/results/search.json"
            or query.get("operationType") != ["reverserepo"]
        ):
            raise ValueError("not a NY Fed reverse repo results URL")
        return SOURCE_KEY

    def parse(self, payload: base.Payload) -> base.ParseResult:
        failure = _status_error(payload.status)
        if failure is not None:
            raise failure
        if payload.route != "rp":
            raise base.ParseError(f"unknown NY Fed route {payload.route!r}")
        try:
            operations = parsers.parse_nyfed_operations(payload.body)
            if not operations:
                raise base.ParseError("NY Fed response holds no operations")
            latest = max(dt.date.fromisoformat(op["operationDate"]) for op in operations)
            end = min(_query_date(payload.url_redacted, "endDate"), latest)
            start = _query_date(payload.url_redacted, "startDate")
            stocks = rrp.wednesday_stocks(rrp.overnight_reverse_repo(operations), start, end)
        except base.ParseError:
            raise
        except (ValueError, KeyError, TypeError, AttributeError) as exc:
            raise base.ParseError(str(exc)) from None
        if not stocks:
            raise base.ParseError("NY Fed response covers no Wednesday")
        observations = [base.Obs(SERIES, day, float(dollars), payload.source_key) for day, dollars in stocks]
        return base.ParseResult(observations, {})


CONNECTOR = _NyFed()
