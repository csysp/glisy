"""The three fallback-only connectors, proven offline against the recorded responses (RD-1, RD-2).

DBnomics (ECB M2 mirror, ``ea_m2``), Treasury Fiscal Data (operating cash balance,
``us_tga``) and the Federal Reserve Board H.6 and H.10 XML packages (``us_m2`` and the six
H.10 rates). Every number the tests compare against is read at test time from the golden
inputs or from the recorded file; no series code or account label is trusted from the
implementation alone. Nothing here opens a socket (the conftest guard is active).
"""

from __future__ import annotations

import csv
import datetime as dt
import functools
import itertools
import json
from pathlib import Path

import pytest
from svc_support import FakeClock, FixtureTransport, load_sidecar

from gli.connectors import dbnomics, treasury
from gli.connectors.base import FetchContext, ParseError, Payload, perform
from gli.httpclient import PoliteClient
from gli.redact import canonical_url

ROOT = Path(__file__).resolve().parents[2]
GOLDEN = ROOT / "tests/golden/gli-v1.0/real/inputs.csv"
DBNOMICS = ROOT / "tests/fixtures/dbnomics"
TREASURY = ROOT / "tests/fixtures/treasury"
FED2 = ROOT / "tests/fixtures_history/fed2"

NOW = dt.datetime(2026, 11, 24, 12, 0, 0, tzinfo=dt.UTC)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


@functools.lru_cache(maxsize=1)
def golden() -> dict[str, dict[str, float]]:
    out: dict[str, dict[str, float]] = {}
    with GOLDEN.open(newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            out.setdefault(row["series_id"], {})[row["obs_date"]] = float(row["value"])
    return out


def stored_payload(body_path: Path, connector, route: str, source_key: str) -> Payload:
    """The recorded response as the store would hold it: bytes, status and content type."""
    info = load_sidecar(body_path)
    return Payload(
        connector=connector.name,
        connector_version=connector.version,
        source_key=source_key,
        route=route,
        url_redacted=canonical_url(info["url"]),
        status=int(info["status"]),
        content_type=(info.get("headers") or {}).get("content-type", ""),
        body=body_path.read_bytes(),
        fetched_at="2026-11-24T12:00:00Z",
        origin="fixture",
    )


def fetch_through_client(connector, request, fixture_bodies, aliases=None) -> tuple[Payload, FixtureTransport]:
    """Send ``request`` through the real PoliteClient on a fixture transport (no socket)."""
    clock = FakeClock(NOW)
    transport = FixtureTransport.from_files(fixture_bodies, aliases)
    client = PoliteClient(
        transport,
        allowed_hosts=connector.allowed_hosts,
        pause_s=0.0,
        sleep=clock.sleep,
        monotonic=clock.monotonic,
        now=clock.now,
    )
    try:
        return perform(client, request, connector=connector, now=clock.now()), transport
    finally:
        client.close()


def ctx() -> FetchContext:
    return FetchContext(now=NOW, settings=None)


# ---------------------------------------------------------------------------
# DBnomics: the euro area M2 mirror (tracer)
# ---------------------------------------------------------------------------

MIRROR = DBNOMICS / "ecb_m2_mirror.json"
MIRROR_FAIL = DBNOMICS / "fail_unknown_series.json"


def test_dbnomics_connector_declares_fallback_only_routes():
    conn = dbnomics.CONNECTOR
    assert conn.name == "dbnomics" and conn.allowed_hosts == frozenset({"api.db.nomics.world"})
    assert list(conn.requests(ctx())) == []
    enabled = [r for r in conn.routes if r.enabled]
    assert [(r.route, r.role, r.series) for r in enabled] == [("ECB_BSI_M2", "fallback", ("ea_m2",))]
    assert all(r.reason for r in conn.routes if not r.enabled)


def test_dbnomics_pinned_series_code_is_the_one_in_the_recorded_file():
    doc = json.loads(MIRROR.read_text(encoding="utf-8"))["series"]["docs"][0]
    assert doc["series_code"] == dbnomics.SERIES_CODE
    assert (doc["provider_code"], doc["dataset_code"]) == (dbnomics.PROVIDER, dbnomics.DATASET)
    assert load_sidecar(MIRROR)["url"].startswith(dbnomics.URL + "?")


def test_dbnomics_request_has_the_recorded_canonical_url():
    (request,) = dbnomics.CONNECTOR.fallback_requests(ctx(), ["ea_m2", "us_tga"])
    assert canonical_url(request.url, request.params) == canonical_url(load_sidecar(MIRROR)["url"])
    assert request.route == "ECB_BSI_M2" and request.source_key == dbnomics.SOURCE_KEY
    assert dbnomics.CONNECTOR.fallback_requests(ctx(), ["us_tga"]) == ()
    assert dbnomics.CONNECTOR.source_key_for(request.url) == dbnomics.SOURCE_KEY
    with pytest.raises(ValueError):
        dbnomics.CONNECTOR.source_key_for("https://api.db.nomics.world/v22/providers")


def test_dbnomics_mirror_equals_golden_ea_m2_on_every_overlapping_month():
    payload = stored_payload(MIRROR, dbnomics.CONNECTOR, "ECB_BSI_M2", dbnomics.SOURCE_KEY)
    result = dbnomics.CONNECTOR.parse(payload)
    rows = result.observations
    assert rows and all(r.role == "fallback" and r.series_id == "ea_m2" for r in rows)
    assert all(r.source_key == dbnomics.SOURCE_KEY for r in rows)
    gold = golden()["ea_m2"]
    overlap = [r for r in rows if r.obs_date in gold]
    assert overlap, "no overlapping month between the mirror and golden ea_m2"
    wrong = [(r.obs_date, r.value, gold[r.obs_date]) for r in overlap if r.value != gold[r.obs_date]]
    assert not wrong, f"mirror differs from golden on {len(wrong)} months, first: {wrong[:3]}"
    # every golden month is in the mirror, so the fallback could replace the whole primary
    assert set(gold) <= {r.obs_date for r in rows}
    print(f"dbnomics ea_m2: {len(rows)} mirror rows, {len(overlap)} overlapping golden months, 0 differences")
    assert result.unit_labels == {}


def test_dbnomics_missing_months_are_skipped_never_zero():
    body = json.loads(MIRROR.read_bytes())
    doc = body["series"]["docs"][0]
    doc["value"][-1] = "NA"
    doc["value"][-2] = None
    payload = stored_payload(MIRROR, dbnomics.CONNECTOR, "ECB_BSI_M2", dbnomics.SOURCE_KEY)
    planted = Payload(**{**payload.__dict__, "body": json.dumps(body).encode()})
    rows = dbnomics.CONNECTOR.parse(planted).observations
    dates = {r.obs_date for r in rows}
    assert doc["period"][-1] not in dates and doc["period"][-2] not in dates
    assert len(rows) == len(doc["period"]) - 2
    assert all(r.value and r.value > 0 for r in rows)


def test_dbnomics_failure_fixture_gives_a_failure_code_and_no_rows():
    payload = stored_payload(MIRROR_FAIL, dbnomics.CONNECTOR, "ECB_BSI_M2", dbnomics.SOURCE_KEY)
    assert payload.status == 404
    with pytest.raises(ParseError) as caught:
        dbnomics.CONNECTOR.parse(payload)
    assert caught.value.code == "not_found"


@pytest.mark.parametrize(
    "mutate",
    [
        lambda b: b["series"]["docs"][0].update(series_code="OTHER"),
        lambda b: b["series"]["docs"][0].update(period=b["series"]["docs"][0]["period"][:-1]),
        lambda b: b["series"]["docs"][0].update(value=["x"] + b["series"]["docs"][0]["value"][1:]),
        lambda b: b["series"]["docs"][0]["period"].__setitem__(0, "1980-1"),
        lambda b: b["series"]["docs"][0]["period"].__setitem__(1, b["series"]["docs"][0]["period"][0]),
        lambda b: b["series"].update(docs=[]),
    ],
)
def test_dbnomics_malformed_documents_fail_closed(mutate):
    body = json.loads(MIRROR.read_bytes())
    mutate(body)
    payload = stored_payload(MIRROR, dbnomics.CONNECTOR, "ECB_BSI_M2", dbnomics.SOURCE_KEY)
    planted = Payload(**{**payload.__dict__, "body": json.dumps(body).encode()})
    with pytest.raises(ParseError):
        dbnomics.CONNECTOR.parse(planted)


def test_dbnomics_tracer_request_through_the_client_to_golden_rows():
    """Request, polite client on a fixture transport, stored payload, parse, compare."""
    (request,) = dbnomics.CONNECTOR.fallback_requests(ctx(), ["ea_m2"])
    payload, transport = fetch_through_client(dbnomics.CONNECTOR, request, [MIRROR])
    assert transport.misses == [] and len(transport.requests) == 1
    assert payload.status == 200 and payload.connector == "dbnomics" and payload.route == "ECB_BSI_M2"
    rows = dbnomics.CONNECTOR.parse(payload).observations
    gold = golden()["ea_m2"]
    assert sum(1 for r in rows if r.obs_date in gold and r.value == gold[r.obs_date]) == len(gold)


# ---------------------------------------------------------------------------
# Treasury Fiscal Data: the TGA closing balance on Wednesdays
# ---------------------------------------------------------------------------

OCB_RECENT = TREASURY / "ocb_recent.json"
OCB_FIRST = TREASURY / "ocb_first.json"
OCB_HOLIDAY = TREASURY / "ocb_holiday_window.json"
OCB_FAIL = TREASURY / "fail_bad_field.json"
TREASURY_FILES = (OCB_RECENT, OCB_FIRST, OCB_HOLIDAY)


def treasury_payload(path: Path = OCB_HOLIDAY, body: bytes | None = None) -> Payload:
    payload = stored_payload(path, treasury.CONNECTOR, treasury.ROUTE, treasury.SOURCE_KEY)
    if body is None:
        return payload
    return Payload(**{**payload.__dict__, "body": body})


def planted_treasury(mutate, path: Path = OCB_HOLIDAY) -> Payload:
    document = json.loads(path.read_bytes())
    mutate(document)
    return treasury_payload(path, json.dumps(document).encode())


def with_wednesday_copy(document: dict, source_date: str = "2026-11-10", new_date: str = "2026-11-11") -> None:
    """Synthetic: copy the recorded rows of ``source_date`` under ``new_date`` (a Wednesday)."""
    assert dt.date.fromisoformat(new_date).weekday() == 2
    copies = [dict(row, record_date=new_date) for row in document["data"] if row["record_date"] == source_date]
    assert len(copies) == 4
    document["data"].extend(copies)


def set_closing_field(document: dict, day: str, field: str, value: str) -> None:
    for row in document["data"]:
        if row["record_date"] == day and row["account_type"] == treasury.CLOSING_LABEL:
            row[field] = value


def recorded_closing_rows() -> list[dict]:
    rows = []
    for path in TREASURY_FILES:
        rows += [r for r in json.loads(path.read_bytes())["data"] if "Closing Balance" in r["account_type"]]
    return rows


def test_treasury_closing_label_is_read_from_the_recorded_response():
    labels = {r["account_type"] for r in recorded_closing_rows() if "Treasury General Account" in r["account_type"]}
    assert labels == {treasury.CLOSING_LABEL}
    assert treasury.CLOSING_LABEL == "Treasury General Account (TGA) Closing Balance"
    meta = json.loads(OCB_HOLIDAY.read_bytes())["meta"]
    assert meta["dataFormats"]["open_today_bal"] == "$1,000,000" == treasury.UNIT_FORMAT
    assert meta["labels"]["close_today_bal"] == "Closing Balance Today"


def test_treasury_connector_declares_fallback_only_routes():
    conn = treasury.CONNECTOR
    assert conn.name == "treasury" and conn.allowed_hosts == frozenset({"api.fiscaldata.treasury.gov"})
    assert list(conn.requests(ctx())) == []
    enabled = [r for r in conn.routes if r.enabled]
    assert [(r.route, r.role, r.series) for r in enabled] == [("dts_operating_cash_balance", "fallback", ("us_tga",))]
    assert all(r.reason for r in conn.routes if not r.enabled)
    assert conn.fallback_requests(ctx(), ["ea_m2"]) == ()


def test_treasury_window_request_has_the_recorded_canonical_url():
    request = treasury.window_request(dt.date(2026, 11, 9), dt.date(2026, 11, 13))
    assert canonical_url(request.url, request.params) == canonical_url(load_sidecar(OCB_HOLIDAY)["url"])
    assert request.route == treasury.ROUTE and request.source_key == treasury.SOURCE_KEY


def test_treasury_fallback_request_spans_the_clock_minus_35_days_with_page_size_100():
    clock = FakeClock(dt.datetime(2026, 11, 13, 9, 0, tzinfo=dt.UTC))
    (request,) = treasury.CONNECTOR.fallback_requests(FetchContext(now=clock.now(), settings=None), ["us_tga"])
    start = (dt.date(2026, 11, 13) - dt.timedelta(days=35)).isoformat()
    assert start == "2026-10-09"
    assert request.params["filter"] == f"record_date:gte:{start},record_date:lte:2026-11-13"
    assert request.params["page[size]"] == "100" and request.params["format"] == "json"
    shape = canonical_url(request.url, request.params)
    recorded = canonical_url(load_sidecar(OCB_HOLIDAY)["url"])
    assert shape.replace(start, "2026-11-09") == recorded
    assert treasury.CONNECTOR.source_key_for(request.url) == treasury.SOURCE_KEY
    with pytest.raises(ValueError):
        treasury.CONNECTOR.source_key_for("https://api.fiscaldata.treasury.gov/services/api/fiscal_service/v1/other")


def test_treasury_holiday_window_gives_no_wednesday_row_never_carried_never_zero():
    document = json.loads(OCB_HOLIDAY.read_bytes())
    dates = sorted({r["record_date"] for r in document["data"]})
    assert dates == ["2026-11-09", "2026-11-10", "2026-11-12", "2026-11-13"]  # no record for the holiday Wednesday
    assert dt.date(2026, 11, 11).weekday() == 2
    assert list(treasury.CONNECTOR.parse(treasury_payload(OCB_HOLIDAY)).observations) == []
    # the two probe pages (small page size, so more than one page exist) are not windows:
    # parse refuses them as truncated, and read directly they hold no Wednesday either
    for probe in (OCB_RECENT, OCB_FIRST):
        with pytest.raises(ParseError, match="paged"):
            treasury.CONNECTOR.parse(treasury_payload(probe))
        days = treasury.closing_balances(json.loads(probe.read_bytes()), allow_paged=True)
        assert all(dt.date.fromisoformat(day).weekday() != 2 for day in days)
    # the 2005 rows use other account types: no TGA closing row at all
    assert treasury.closing_balances(json.loads(OCB_FIRST.read_bytes()), allow_paged=True) == {}
    assert sorted(treasury.closing_balances(json.loads(OCB_RECENT.read_bytes()), allow_paged=True)) == [
        "2026-11-06",
        "2026-11-09",
        "2026-11-10",
        "2026-11-12",
        "2026-11-13",
    ]


def test_treasury_a_wednesday_with_a_record_is_valued_at_the_closing_balance_in_millions():
    payload = planted_treasury(with_wednesday_copy)  # synthetic: Tuesday 2026-11-10 rows re-dated to Wednesday
    (row,) = treasury.CONNECTOR.parse(payload).observations
    assert (row.series_id, row.obs_date, row.value, row.role) == ("us_tga", "2026-11-11", 912134.0, "fallback")
    assert row.source_key == treasury.SOURCE_KEY
    closing = [r for r in json.loads(OCB_HOLIDAY.read_bytes())["data"] if r["record_date"] == "2026-11-10"]
    value = next(r["open_today_bal"] for r in closing if r["account_type"] == treasury.CLOSING_LABEL)
    assert row.value == float(value)


def test_treasury_non_wednesdays_are_never_emitted():
    def add_days(document):
        with_wednesday_copy(document)
        for day in ("2026-11-14", "2026-11-15"):  # Saturday and Sunday, synthetic
            document["data"].extend(
                dict(r, record_date=day) for r in list(document["data"]) if r["record_date"] == "2026-11-10"
            )

    rows = treasury.CONNECTOR.parse(planted_treasury(add_days)).observations
    assert [r.obs_date for r in rows] == ["2026-11-11"]


def test_treasury_null_balances_are_skipped():
    def null_wednesday(document):
        with_wednesday_copy(document)
        set_closing_field(document, "2026-11-11", "open_today_bal", "null")

    assert list(treasury.CONNECTOR.parse(planted_treasury(null_wednesday)).observations) == []


def test_treasury_the_closing_row_is_arithmetically_the_closing_balance():
    """The value sits in open_today_bal of the closing row (close_today_bal is the text null):
    opening + deposits - withdrawals equals it, and the next opening equals the previous closing."""
    data = json.loads(OCB_RECENT.read_bytes())["data"]
    by_day: dict[str, dict[str, int]] = {}
    for r in data:
        by_day.setdefault(r["record_date"], {})[r["account_type"]] = int(r["open_today_bal"])
    assert all(r["close_today_bal"] == "null" for r in data)
    days = sorted(by_day)
    for day in days:
        v = by_day[day]
        opening = v["Treasury General Account (TGA) Opening Balance"]
        net = v["Total TGA Deposits (Table II)"] - v["Total TGA Withdrawals (Table II) (-)"]
        assert opening + net == v[treasury.CLOSING_LABEL], day
    # 2026-11-10 to 2026-11-12 skips the holiday, so it is the next recorded day that must chain
    for prev, nxt in itertools.pairwise(days):
        assert by_day[nxt]["Treasury General Account (TGA) Opening Balance"] == by_day[prev][treasury.CLOSING_LABEL]


def test_treasury_agrees_with_golden_us_tga_where_both_exist_and_reports_the_overlap():
    """Wednesdays in a recorded Treasury response and in golden us_tga: relative difference < 0.05.

    The recorded Treasury responses hold no Wednesday at all (the Wednesday 2026-11-11 is
    Veterans Day with no record), so the overlap is empty and the tolerance loop has nothing to
    compare; the printed report says so. The one recorded comparison there is: golden for the
    holiday Wednesday equals Treasury's closing balance of the previous business day, exactly.
    """
    gold = golden()["us_tga"]
    parsed = {}
    for path in TREASURY_FILES:
        for day, value in treasury.closing_balances(json.loads(path.read_bytes()), allow_paged=True).items():
            if dt.date.fromisoformat(day).weekday() == 2:
                parsed[day] = value
    overlap = sorted(set(parsed) & set(gold))
    worst = 0.0
    for day in overlap:
        rel = abs(parsed[day] - gold[day]) / abs(gold[day])
        worst = max(worst, rel)
        assert rel < 0.05, f"{day}: treasury {parsed[day]} vs golden {gold[day]} (relative {rel:.4f})"
    print(f"treasury us_tga: {len(overlap)} recorded Wednesdays overlap golden, worst relative difference {worst:.4f}")
    closing = {
        r["record_date"]: float(r["open_today_bal"])
        for r in recorded_closing_rows()
        if r["account_type"] == treasury.CLOSING_LABEL
    }
    assert "2026-11-11" not in closing
    assert gold["2026-11-11"] == closing["2026-11-10"] == 912134.0
    print("treasury us_tga: golden Wednesday 2026-11-11 equals Treasury closing balance of 2026-11-10 (912134)")


def test_treasury_failure_fixture_gives_a_failure_code_and_no_rows():
    payload = treasury_payload(OCB_FAIL)
    assert payload.status == 404
    with pytest.raises(ParseError) as caught:
        treasury.CONNECTOR.parse(payload)
    assert caught.value.code == "not_found"


def test_treasury_a_changed_unit_format_or_a_paged_response_fails_closed():
    def unit(document):
        document["meta"]["dataFormats"]["open_today_bal"] = "$1"

    def paged(document):
        document["meta"]["total-pages"] = 2

    def both_filled(document):
        with_wednesday_copy(document)
        set_closing_field(document, "2026-11-11", "close_today_bal", "5")

    def garbled(document):
        with_wednesday_copy(document)
        set_closing_field(document, "2026-11-11", "open_today_bal", "12,5x")

    def duplicated(document):
        with_wednesday_copy(document)
        with_wednesday_copy(document)

    for mutate in (unit, paged, both_filled, garbled, duplicated):
        with pytest.raises(ParseError):
            treasury.CONNECTOR.parse(planted_treasury(mutate))
    with pytest.raises(ParseError):
        treasury.CONNECTOR.parse(treasury_payload(OCB_HOLIDAY, b"<html>not json</html>"))


def test_treasury_request_through_the_client_reads_the_recorded_window():
    now = dt.datetime(2026, 11, 13, 9, 0, tzinfo=dt.UTC)
    (request,) = treasury.CONNECTOR.fallback_requests(FetchContext(now=now, settings=None), ["us_tga"])
    alias = {canonical_url(request.url, request.params): canonical_url(load_sidecar(OCB_HOLIDAY)["url"])}
    payload, transport = fetch_through_client(treasury.CONNECTOR, request, [OCB_HOLIDAY], alias)
    assert transport.misses == [] and payload.status == 200
    assert list(treasury.CONNECTOR.parse(payload).observations) == []
