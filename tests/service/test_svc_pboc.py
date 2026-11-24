"""PBOC connector: discovery from the index page, row-label parsing, golden China inputs (RD-1..RD-3).

Everything is offline: pages are served by ``FixtureTransport`` from the recorded live pages
(``tests/fixtures/pboc``, fetched 2026-11-17) and the recorded history tables
(``tests/fixtures_history/pboc``); the conftest socket guard keeps every test off the network.
Golden values and provenance are read at test time, never typed.
"""

from __future__ import annotations

import csv
import datetime as dt
import json
from decimal import Decimal
from pathlib import Path

import pytest

from gli.connectors import pboc
from gli.connectors import pboc_parse as pp
from gli.connectors.base import FetchContext, FetchFailure, ParseError, Payload
from gli.httpclient import PoliteClient
from svc_support import FakeClock, FixtureTransport

LIVE = "tests/fixtures/pboc"
HISTORY = "tests/fixtures_history/pboc"
GOLDEN = "tests/golden/gli-v1.0/real/inputs.csv"
PROVENANCE = "research/phase1/inputs/{}.provenance.json"
LIVE_FILES = (
    "cn_stats_years.html",
    "cn_2026_bucket.html",
    "cn_2025_bucket.html",
    "cn_2026_hbtjgl.html",
    "cn_2025_hbtjgl.html",
    "cn_2026_balance_sheet.htm",
    "cn_2026_money_supply.htm",
    "cn_2025_balance_sheet.htm",
    "cn_2025_money_supply.htm",
)
NOW = dt.datetime(2026, 11, 24, 12, 0, 0, tzinfo=dt.timezone.utc)


class Settings:
    """The connector never reads settings; a bare object stands in."""


def ctx(now=NOW):
    return FetchContext(now=now, settings=Settings())


def make_client(transport, clock=None):
    clock = clock or FakeClock()
    return PoliteClient(
        transport,
        allowed_hosts=pboc.ALLOWED_HOSTS,
        pause_s=0.0,
        sleep=clock.sleep,
        monotonic=clock.monotonic,
        now=clock.now,
    )


@pytest.fixture(scope="module")
def golden(pytestconfig):
    """series_id -> {YYYY-MM: Decimal} for the two China series, read from the golden inputs."""
    out: dict[str, dict[str, Decimal]] = {"cn_pboc_assets": {}, "cn_m2": {}}
    path = pytestconfig.rootpath / GOLDEN
    with path.open(newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            if row["series_id"] in out:
                out[row["series_id"]][row["obs_date"]] = Decimal(row["value"])
    return out


@pytest.fixture
def live_transport(repo_root):
    return FixtureTransport.from_files([repo_root / LIVE / name for name in LIVE_FILES])


def payload_for(path: Path, source_key: str, route: str, status=200, body: bytes | None = None) -> Payload:
    return Payload(
        connector=pboc.NAME,
        connector_version=pboc.VERSION,
        source_key=source_key,
        route=route,
        url_redacted="https://www.pbc.gov.cn/diaochatongjisi/attachDir/x.htm",
        status=status,
        content_type="text/html",
        body=path.read_bytes() if body is None else body,
        fetched_at="2026-11-24T12:00:00Z",
    )


# -- tracer: the index page to the parsed 2026 Balance Sheet ---------------------


def test_discovery_walks_the_recorded_pages_with_no_miss(live_transport):
    results = pboc.CONNECTOR.fetch(make_client(live_transport), ctx())
    assert live_transport.misses == []
    assert all(isinstance(r, Payload) for r in results), [r for r in results if isinstance(r, FetchFailure)]
    requested = [url for _method, url in live_transport.requests]
    assert requested[0] == pboc.INDEX_URL
    assert len(requested) == 9  # index, two buckets, two listings, four attachments
    kinds = [(r.route, r.source_key) for r in results]
    assert kinds == [
        ("index", "pboc:page:index"),
        ("bucket", "pboc:page:bucket"),
        ("listing", "pboc:page:listing"),
        ("balance_sheet", "pboc:balance_sheet:2026"),
        ("money_supply", "pboc:money_supply:2026"),
        ("bucket", "pboc:page:bucket"),
        ("listing", "pboc:page:listing"),
        ("balance_sheet", "pboc:balance_sheet:2025"),
        ("money_supply", "pboc:money_supply:2025"),
    ]
    assert all(pp.allowed_pbc_url(url) for url in requested)


def test_parsed_2026_balance_sheet_equals_golden_assets(live_transport, golden):
    results = pboc.CONNECTOR.fetch(make_client(live_transport), ctx())
    sheet = next(r for r in results if r.source_key == "pboc:balance_sheet:2026")
    parsed = pboc.CONNECTOR.parse(sheet)
    assert parsed.observations, "no 2026 month parsed"
    for obs in parsed.observations:
        assert obs.series_id == "cn_pboc_assets"
        assert obs.role == "primary"
        assert obs.obs_date.startswith("2026-")
        assert obs.value == float(golden["cn_pboc_assets"][obs.obs_date]), obs.obs_date
    months = {o.obs_date for o in parsed.observations}
    assert months == {m for m in golden["cn_pboc_assets"] if m.startswith("2026-")}
    assert parsed.unit_labels == {"cn_pboc_assets": "Unit: 100 Million Yuan"}
