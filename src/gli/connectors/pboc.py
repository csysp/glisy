"""People's Bank of China connector: link discovery and row-label table parsing (RD-1, RD-2, RD-3).

The PBOC statistics have no API and no stable file names, so the connector walks the site
the way a reader does and never builds a dated path:

    statistics index page  ->  year bucket (current and previous year)
                           ->  货币统计概览 listing
                           ->  Balance Sheet and Money Supply attachments

Every discovered link is rewritten to https (``to_https``) and must pass ``allowed_pbc_url``
before the client sees it (host ``www.pbc.gov.cn``, https, no userinfo, no ``..``, live path
prefixes only); a refused link is recorded as a ``link_not_allowed`` failure and never
requested. Links are read only from the index, bucket and listing pages, never from a table
body. Tables are decoded by content (BOM, strict UTF-8, else gb18030; the declared charset
is never trusted) and parsed by row label (``Total Assets`` for ``cn_pboc_assets``,
``货币和准货币`` for ``cn_m2``) with the unit row required to name 100 million or 亿元.

A page that is not HTTP 200, or is 200 without a table element, is *missing*: a failure
record and no observations, never a zero (T-4-34). Text in a fetched page, notes included,
is data: it is parsed, never evaluated.

The frozen chain (K41, K68 item 2, K100): PBOC rows are primary; BIS times 10 is the
fallback for the months the PBOC site lacks (the catalog names it). The recovered 2009 to
2014 tables on the old ``/eportal/`` path are not adopted, so that route is disabled and
``fetch`` never requests it; ``source_key_for`` still names such a URL so a recorded copy
can be replayed.
"""

from __future__ import annotations

import math
from decimal import Decimal, InvalidOperation
from urllib.parse import urlsplit

from gli.connectors import pboc_parse as pp
from gli.connectors.base import (
    FetchContext,
    FetchFailure,
    Obs,
    ParseError,
    ParseResult,
    Payload,
    Request,
    RouteInfo,
    _is_fetch_failed,
    perform,
)
from gli.redact import canonical_url

NAME = "pboc"
VERSION = "1"
ALLOWED_HOSTS = frozenset({"www.pbc.gov.cn"})
INDEX_URL = "https://www.pbc.gov.cn/diaochatongjisi/116219/116319/index.html"
STATS_PREFIX = "/diaochatongjisi/116219/116319/"

DISCOVERY_ROUTES = ("index", "bucket", "listing")
TABLE_KINDS = ("balance_sheet", "money_supply", "monetary_survey")
SERIES_FOR_KIND = {
    "balance_sheet": "cn_pboc_assets",
    "money_supply": "cn_m2",
    "monetary_survey": "cn_m2",
}
ROLE_FOR_ROUTE = {
    "balance_sheet": "primary",
    "money_supply": "primary",
    "monetary_survey": "history",
    "manual": "manual",
}

ROUTES = (
    RouteInfo("index", "primary", True, fixtures=("tests/fixtures/pboc/cn_stats_years.html",)),
    RouteInfo(
        "bucket",
        "primary",
        True,
        fixtures=("tests/fixtures/pboc/cn_2026_bucket.html", "tests/fixtures/pboc/cn_2025_bucket.html"),
    ),
    RouteInfo(
        "listing",
        "primary",
        True,
        fixtures=("tests/fixtures/pboc/cn_2026_hbtjgl.html", "tests/fixtures/pboc/cn_2025_hbtjgl.html"),
    ),
    RouteInfo(
        "balance_sheet",
        "primary",
        True,
        fixtures=("tests/fixtures/pboc/cn_2026_balance_sheet.htm", "tests/fixtures/pboc/cn_2025_balance_sheet.htm"),
        series=("cn_pboc_assets",),
    ),
    RouteInfo(
        "money_supply",
        "primary",
        True,
        fixtures=("tests/fixtures/pboc/cn_2026_money_supply.htm", "tests/fixtures/pboc/cn_2025_money_supply.htm"),
        series=("cn_m2",),
    ),
    RouteInfo(
        "monetary_survey",
        "history",
        True,
        reason="",
        fixtures=("tests/fixtures_history/pboc/retry_survey_2003.htm",),
        series=("cn_m2",),
    ),
    RouteInfo("manual", "manual", True, series=("cn_pboc_assets", "cn_m2")),
    RouteInfo(
        "en_tables",
        "fallback",
        False,
        reason="English-site Balance Sheet and Money Supply tables duplicate the Chinese site; not used (owner item K68(2))",
    ),
    RouteInfo(
        "financial_statistics_report",
        "fallback",
        False,
        reason="the Financial Statistics Report is a narrative release with no table the formula uses",
    ),
    RouteInfo(
        "eportal_recovered",
        "history",
        False,
        reason="recovered 2009 to 2014 tables under /eportal/ are not adopted; the frozen BIS times 10 chain stays (K68(2), K100)",
    ),
)


def _failure(source_key: str, route: str, code: str, url: str) -> FetchFailure:
    return FetchFailure(source_key, route, code, canonical_url(url))


class PbocConnector:
    """The ``Connector`` contract for www.pbc.gov.cn."""

    name = NAME
    version = VERSION
    allowed_hosts = ALLOWED_HOSTS
    routes = ROUTES

    # -- requests ------------------------------------------------------

    def requests(self, ctx: FetchContext):
        """The static request: the index page. Everything else is discovered from it."""
        return (Request("pboc:page:index", "index", INDEX_URL),)

    def fallback_requests(self, ctx: FetchContext, series_ids):
        return ()

    # -- fetch ---------------------------------------------------------

    def _get(self, client, ctx: FetchContext, url: str, source_key: str, route: str, *, table: bool):
        """One discovered request: a Payload, or a FetchFailure; never raises."""
        if not pp.allowed_pbc_url(url):
            return _failure(source_key, route, "link_not_allowed", url)
        request = Request(source_key, route, url)
        try:
            payload = perform(client, request, connector=self, now=ctx.now)
        except Exception as exc:  # noqa: BLE001 - RD-2: one failed request never blocks the others
            if _is_fetch_failed(exc):
                return FetchFailure(source_key, route, exc.code, exc.url_redacted)  # type: ignore[attr-defined]
            return _failure(source_key, route, "fault", url)
        missing = pp.is_missing(payload.status, payload.body) if table else payload.status != 200
        if missing:
            return _failure(source_key, route, "missing", url)
        return payload

    def fetch(self, client, ctx: FetchContext):
        out: list[Payload | FetchFailure] = []
        index = self._get(client, ctx, INDEX_URL, "pboc:page:index", "index", table=False)
        out.append(index)
        if isinstance(index, FetchFailure):
            return out
        try:
            buckets = pp.find_year_buckets(index.body, INDEX_URL)
        except ValueError:
            out.append(_failure("pboc:page:index", "index", "parse", INDEX_URL))
            return out
        for year in (ctx.now.year, ctx.now.year - 1):
            self._fetch_year(client, ctx, year, buckets.get(year), out)
        return out

    def _fetch_year(self, client, ctx, year: int, bucket_url: str | None, out: list) -> None:
        if bucket_url is None:
            out.append(_failure("pboc:page:bucket", "bucket", "missing", INDEX_URL))
            return
        bucket = self._get(client, ctx, pp.to_https(bucket_url), "pboc:page:bucket", "bucket", table=False)
        out.append(bucket)
        if isinstance(bucket, FetchFailure):
            return
        bucket_https = pp.to_https(bucket_url)
        try:
            listing_url = pp.find_money_banking_listing(bucket.body, bucket_https)
        except ValueError:
            out.append(_failure("pboc:page:bucket", "bucket", "parse", bucket_https))
            return
        # Older year pages carry the table links themselves: the listing is then the bucket page.
        listing_page = bucket
        listing_https = bucket_https
        if listing_url is not None:
            listing_https = pp.to_https(listing_url)
            listing_page = self._get(client, ctx, listing_https, "pboc:page:listing", "listing", table=False)
            out.append(listing_page)
            if isinstance(listing_page, FetchFailure):
                return
        try:
            tables = pp.find_tables(listing_page.body, listing_https)
        except ValueError:
            out.append(_failure("pboc:page:listing", "listing", "parse", listing_https))
            return
        for kind in ("balance_sheet", "money_supply"):
            source_key = f"pboc:{kind}:{year}"
            link = tables.get(kind)
            if link is None:
                out.append(_failure(source_key, kind, "missing", listing_https))
                continue
            out.append(self._get(client, ctx, pp.to_https(link), source_key, kind, table=True))

    # -- parse ---------------------------------------------------------

    def parse(self, payload: Payload) -> ParseResult:
        if payload.route in DISCOVERY_ROUTES:
            return self._parse_discovery(payload)
        if pp.is_missing(payload.status, payload.body):
            raise ParseError("the page is missing or has no table", code="missing")
        table = pp.parse_table_any(payload.body)
        kind = pp.table_kind(table)
        parts = payload.source_key.split(":")
        keyed = parts[1] if len(parts) > 1 and parts[1] in TABLE_KINDS else None
        if keyed is not None and keyed != kind:
            raise ParseError(f"the source key names {keyed} but the table is {kind}")
        if payload.route in TABLE_KINDS and payload.route != kind:
            raise ParseError(f"the route is {payload.route} but the table is {kind}")
        series_id = SERIES_FOR_KIND[kind]
        values = pp.total_assets_row(table) if kind == "balance_sheet" else pp.m2_row(table)
        role = ROLE_FOR_ROUTE.get(payload.route, "primary")
        obs = []
        for period, text in values.items():
            if text is None:
                continue  # an empty cell is missing, never zero
            try:
                number = float(Decimal(text))
            except (InvalidOperation, ValueError) as exc:
                raise ParseError("a value cell is not a number") from exc
            if not math.isfinite(number):
                raise ParseError("a value cell is not finite")
            obs.append(Obs(series_id, period.replace(".", "-"), number, payload.source_key, role))
        obs.sort(key=lambda o: o.obs_date)
        label = pp.unit_label(table)
        return ParseResult(tuple(obs), {series_id: label} if label else {})

    def _parse_discovery(self, payload: Payload) -> ParseResult:
        """Discovery pages carry no observations; the allowed links they hold are reported."""
        if payload.status != 200:
            raise ParseError("the page is missing", code="missing")
        base = INDEX_URL if payload.route == "index" else payload.url_redacted
        try:
            if payload.route == "index":
                found = list(pp.find_year_buckets(payload.body, base).values())
            elif payload.route == "bucket":
                listing = pp.find_money_banking_listing(payload.body, pp.to_https(base))
                found = [listing] if listing else []
            else:
                found = [u for u in pp.find_tables(payload.body, pp.to_https(base)).values() if u]
        except UnicodeDecodeError as exc:
            raise ParseError("the page cannot be decoded") from exc
        return ParseResult((), {}, tuple(u for u in found if pp.allowed_pbc_url(u)))

    # -- source keys ---------------------------------------------------

    def source_key_for(self, url: str) -> str | None:
        """``pboc:page:<kind>`` for a URL the allow-lists accept (live or recorded history), else None."""
        if not (pp.allowed_pbc_url(url) or pp.allowed_history_url(url)):
            return None
        path = urlsplit(url).path
        if path.startswith(STATS_PREFIX) and path.endswith("/index.html"):
            depth = path[len(STATS_PREFIX) :].count("/")
            return ("pboc:page:index", "pboc:page:bucket", "pboc:page:listing")[min(depth, 2)]
        if path.startswith(("/diaochatongjisi/attachDir/", "/eportal/")):
            return "pboc:page:attachment"
        return "pboc:page:other"


CONNECTOR = PbocConnector()

__all__ = ["ALLOWED_HOSTS", "CONNECTOR", "INDEX_URL", "NAME", "VERSION", "PbocConnector"]
