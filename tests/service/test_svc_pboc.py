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


# -- history tables and live M2 equal the golden China inputs --------------------

KIND_OF_PREFIX = {"bs": "balance_sheet", "ms": "money_supply", "survey": "monetary_survey"}


def provenance(repo_root, series_id):
    return json.loads((repo_root / PROVENANCE.format(series_id)).read_text(encoding="utf-8"))


def history_payload(repo_root, rel: str) -> Payload:
    """A recorded history table as the payload the connector would have stored for it."""
    path = repo_root / rel
    stem = path.name.rsplit(".", 1)[0]
    prefix, year = stem.split("_")[-2], stem.split("_")[-1]
    kind = KIND_OF_PREFIX[prefix]
    return payload_for(path, f"pboc:{kind}:{year}", kind)


def parsed_months(repo_root, series_id):
    """month -> value over every PBOC table the provenance lists, with the fixture it came from."""
    values: dict[str, float] = {}
    origin: dict[str, str] = {}
    for rel in provenance(repo_root, series_id)["fixtures"]:
        if not rel.startswith(HISTORY + "/"):
            continue  # the BIS csv is not a PBOC table
        parsed = pboc.CONNECTOR.parse(history_payload(repo_root, rel))
        for obs in parsed.observations:
            assert obs.series_id == series_id, rel
            if obs.obs_date in values:
                assert values[obs.obs_date] == obs.value, f"{obs.obs_date}: {rel} vs {origin[obs.obs_date]}"
            values.setdefault(obs.obs_date, obs.value)
            origin.setdefault(obs.obs_date, rel)
    return values, origin


def test_history_balance_sheets_equal_golden_assets_for_every_pboc_month(repo_root, golden):
    prov = provenance(repo_root, "cn_pboc_assets")
    flagged = {f["obs_date"] for f in prov["flags"] if f["flag"] == "bis_backfill"}
    values, origin = parsed_months(repo_root, "cn_pboc_assets")
    expected = {m: v for m, v in golden["cn_pboc_assets"].items() if m not in flagged}
    assert len(expected) == 214
    assert set(values) == set(expected), sorted(set(values) ^ set(expected))
    for month, want in expected.items():
        assert values[month] == float(want), (month, origin[month])


def test_no_bis_backfill_month_is_supplied_by_a_pboc_table(repo_root, golden):
    prov = provenance(repo_root, "cn_pboc_assets")
    flagged = {f["obs_date"] for f in prov["flags"] if f["flag"] == "bis_backfill"}
    assert len(flagged) == 73  # 2002-12 and 2009-01 to 2014-12
    values, _origin = parsed_months(repo_root, "cn_pboc_assets")
    assert flagged.isdisjoint(values)
    # the recovered tables are not among the listed fixtures (K68 item 2, K100)
    for series_id in ("cn_pboc_assets", "cn_m2"):
        assert not any("pboc2" in rel for rel in provenance(repo_root, series_id)["fixtures"])


def test_history_money_supply_and_survey_equal_golden_m2_for_all_months(repo_root, golden):
    values, origin = parsed_months(repo_root, "cn_m2")
    assert len(golden["cn_m2"]) == 286
    assert set(values) == set(golden["cn_m2"]), sorted(set(values) ^ set(golden["cn_m2"]))
    for month, want in golden["cn_m2"].items():
        assert values[month] == float(want), (month, origin[month])
    survey = [m for m in values if origin[m].endswith("retry_survey_2003.htm")]
    assert survey and all(m.startswith("2003-") for m in survey)  # the 2003 monetary survey


def test_survey_observations_carry_the_history_role(repo_root):
    parsed = pboc.CONNECTOR.parse(history_payload(repo_root, f"{HISTORY}/retry_survey_2003.htm"))
    assert {o.role for o in parsed.observations} == {"history"}
    assert {o.series_id for o in parsed.observations} == {"cn_m2"}


def test_live_money_supply_equals_golden_m2(live_transport, golden):
    results = pboc.CONNECTOR.fetch(make_client(live_transport), ctx())
    seen = set()
    for key in ("pboc:money_supply:2026", "pboc:money_supply:2025"):
        parsed = pboc.CONNECTOR.parse(next(r for r in results if r.source_key == key))
        assert parsed.unit_labels == {"cn_m2": "Unit:100 Million Yuan"}
        for obs in parsed.observations:
            assert obs.series_id == "cn_m2" and obs.role == "primary"
            assert obs.value == float(golden["cn_m2"][obs.obs_date]), obs.obs_date
            seen.add(obs.obs_date)
    assert {m for m in golden["cn_m2"] if m.startswith(("2025-", "2026-"))} == seen


def test_live_2025_balance_sheet_equals_golden_assets(live_transport, golden):
    results = pboc.CONNECTOR.fetch(make_client(live_transport), ctx())
    parsed = pboc.CONNECTOR.parse(next(r for r in results if r.source_key == "pboc:balance_sheet:2025"))
    months = {o.obs_date for o in parsed.observations}
    assert months == {m for m in golden["cn_pboc_assets"] if m.startswith("2025-")}
    for obs in parsed.observations:
        assert obs.value == float(golden["cn_pboc_assets"][obs.obs_date])


def test_source_key_for_accepts_a_recorded_eportal_url_but_fetch_never_requests_one(repo_root, live_transport):
    eportal = json.loads((repo_root / HISTORY / "ms_2008.meta.json").read_text(encoding="utf-8"))["url"]
    assert "/eportal/" in eportal
    assert pboc.CONNECTOR.source_key_for(eportal) == "pboc:page:attachment"
    assert not pp.allowed_pbc_url(eportal)  # the live allow-list refuses it
    pboc.CONNECTOR.fetch(make_client(live_transport), ctx())
    assert not any("/eportal/" in url for _m, url in live_transport.requests)


def test_source_key_for_names_pages_and_refuses_other_urls():
    sk = pboc.CONNECTOR.source_key_for
    assert sk(pboc.INDEX_URL) == "pboc:page:index"
    root = "https://www.pbc.gov.cn/diaochatongjisi/116219/116319/"
    assert sk(root + "2026ntjsj/index.html") == "pboc:page:bucket"
    assert sk(root + "5570903/5570886/index.html") == "pboc:page:listing"
    assert sk("https://www.pbc.gov.cn/diaochatongjisi/attachDir/2026/11/x.htm") == "pboc:page:attachment"
    for bad in (
        "https://evil.example/diaochatongjisi/x.htm",
        "http://www.pbc.gov.cn/diaochatongjisi/x.htm",
        "https://www.pbc.gov.cn/other/x.htm",
    ):
        assert sk(bad) is None


# -- the service parsers equal the research copies on every recorded page --------

import parse_pboc as research_base  # noqa: E402 - research copies, on the pytest pythonpath
import pboc_history as research  # noqa: E402


def recorded_bodies(repo_root, suffixes):
    for root in (LIVE, HISTORY):
        for path in sorted((repo_root / root).glob("*")):
            if path.suffix in suffixes:
                yield path


def test_table_parsing_equals_the_research_copy_on_every_recorded_table(repo_root):
    checked = 0
    for path in recorded_bodies(repo_root, {".htm"}):
        raw = path.read_bytes()
        if pp.is_missing(200, raw):
            assert research.is_missing(200, raw)
            continue
        ours = pp.parse_table_any(raw)
        assert ours == research.parse_table_any(raw), path.name
        for ours_fn, ref_fn in ((pp.total_assets_row, research.total_assets_row), (pp.m2_row, research.m2_row)):
            try:
                want = ref_fn(ours)
            except ValueError:
                with pytest.raises(ValueError):
                    ours_fn(ours)
            else:
                assert ours_fn(ours) == want, path.name
        assert pp.table_notes(ours) == research.table_notes(ours), path.name
        assert pp.decoded_with(raw) == research.decoded_with(raw), path.name
        assert pp.table_kind(ours) in KIND_OF_PREFIX.values()
        checked += 1
    assert checked >= 40


def test_link_discovery_equals_the_research_copy_on_every_recorded_page(repo_root):
    years = repo_root / HISTORY / "cn_stats_years.html"
    base = json.loads(years.with_suffix(".meta.json").read_text(encoding="utf-8"))["url"]
    assert pp.find_year_buckets(years.read_bytes(), base) == research.find_year_buckets(years.read_bytes(), base)
    checked = 0
    for path in recorded_bodies(repo_root, {".html"}):
        raw = path.read_bytes()
        url = json.loads(path.with_suffix(".meta.json").read_text(encoding="utf-8"))["url"]
        if not url.startswith("https://www.pbc.gov.cn/diaochatongjisi/"):
            continue
        assert pp.find_money_banking_listing(raw, url) == research.find_money_banking_listing(raw, url), path.name
        assert pp.find_tables(raw, url) == research.find_tables(raw, url), path.name
        checked += 1
    assert checked >= 30


def test_row_parsing_equals_the_strict_phase_zero_parser(repo_root):
    raw = (repo_root / LIVE / "cn_2026_balance_sheet.htm").read_bytes()
    assert pp.parse_table(raw) == research_base.parse_table(raw)
    assert pp.total_assets(pp.parse_table(raw)) == research_base.total_assets(research_base.parse_table(raw))
    raw = (repo_root / LIVE / "cn_2026_money_supply.htm").read_bytes()
    assert pp.money_supply_m2(pp.parse_table(raw)) == research_base.money_supply_m2(research_base.parse_table(raw))
