"""The three fallback-only connectors, proven offline against the recorded responses (RD-1, RD-2).

DBnomics (ECB M2 mirror, ``ea_m2``), Treasury Fiscal Data (operating cash balance,
``us_tga``) and the Federal Reserve Board H.6 and H.10 XML packages (``us_m2`` and the six
H.10 rates). Every number the tests compare against is read at test time from the golden
inputs or from the recorded file; no series code or account label is trusted from the
implementation alone. Nothing here opens a socket (the conftest guard is active).
"""

from __future__ import annotations

import csv
import dataclasses
import datetime as dt
import functools
import io
import itertools
import json
import struct
import warnings
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

import pytest
from svc_support import FakeClock, FixtureTransport, load_sidecar

from gli.connectors import dbnomics, fedboard, treasury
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


def _recorded_page_size(url: str) -> str:
    """The request URL with the one deliberate departure from the recording (page 500, recorded at 100) undone."""
    return url.replace("page[size]=500", "page[size]=100")


def test_treasury_window_request_has_the_recorded_canonical_url():
    request = treasury.window_request(dt.date(2026, 11, 9), dt.date(2026, 11, 13))
    assert _recorded_page_size(canonical_url(request.url, request.params)) == canonical_url(
        load_sidecar(OCB_HOLIDAY)["url"]
    )
    assert request.route == treasury.ROUTE and request.source_key == treasury.SOURCE_KEY


def test_treasury_fallback_request_spans_the_clock_minus_35_days_with_page_size_500():
    clock = FakeClock(dt.datetime(2026, 11, 13, 9, 0, tzinfo=dt.UTC))
    (request,) = treasury.CONNECTOR.fallback_requests(FetchContext(now=clock.now(), settings=None), ["us_tga"])
    start = (dt.date(2026, 11, 13) - dt.timedelta(days=35)).isoformat()
    assert start == "2026-10-09"
    assert request.params["filter"] == f"record_date:gte:{start},record_date:lte:2026-11-13"
    assert request.params["page[size]"] == "500" and request.params["format"] == "json"
    shape = _recorded_page_size(canonical_url(request.url, request.params))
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


# ---------------------------------------------------------------------------
# Federal Reserve Board H.6 and H.10 XML packages
# ---------------------------------------------------------------------------

H6_ZIP = FED2 / "h6_xml_zip.zip"
H10_ZIP = FED2 / "h10_xml_zip.zip"
H41_META = FED2 / "h41_xml_zip_head.meta.json"
DEX_SERIES = ("DEXUSEU", "DEXJPUS", "DEXUSUK", "DEXCAUS", "DEXSDUS", "DEXSZUS")
SHORT_DESCRIPTION = "Short Description"


def board_payload(path: Path, route: str, body: bytes | None = None) -> Payload:
    key = f"fedboard:{route}:package"
    payload = stored_payload(path, fedboard.CONNECTOR, route, key)
    return payload if body is None else Payload(**{**payload.__dict__, "body": body})


@functools.lru_cache(maxsize=2)
def parsed_package(route: str) -> tuple:
    path = H6_ZIP if route == "H6" else H10_ZIP
    return tuple(fedboard.CONNECTOR.parse(board_payload(path, route)).observations)


def zip_bytes(members: dict[str, bytes], method: int = zipfile.ZIP_DEFLATED) -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", compression=method) as archive:
        for name, data in members.items():
            archive.writestr(name, data)
    return buffer.getvalue()


def scan_xml(path: Path, member: str):
    """Yield (series attributes, short description, [(date, value, status)]) from a recorded package.

    A second, independent reader of the recorded XML (local names, plain iterparse), used to
    find series codes by their stated description instead of trusting the connector's constants.
    """
    with zipfile.ZipFile(path) as archive:
        stream = io.BytesIO(archive.read(member))
    attrs = desc = last_type = None
    obs: list[tuple[str, str, str]] = []
    for event, el in ET.iterparse(stream, events=("start", "end")):
        tag = el.tag.rsplit("}", 1)[-1]
        if event == "start" and tag == "Series":
            attrs, desc, obs = dict(el.attrib), None, []
        elif event == "end" and tag == "Obs":
            obs.append((el.attrib["TIME_PERIOD"], el.attrib["OBS_VALUE"], el.attrib["OBS_STATUS"]))
            el.clear()
        elif event == "end" and tag == "AnnotationType":
            last_type = el.text
        elif event == "end" and tag == "AnnotationText" and last_type == SHORT_DESCRIPTION and desc is None:
            desc = el.text
        elif event == "end" and tag == "Series":
            yield attrs, desc, obs
            el.clear()


def mini_xml(series: str = "M2_N.M", *, dataset: str = "H6_M2", extra: str = "", status: str = "A", value: str = "100.5",
             attrs: dict | None = None, description: str = "M2; Not seasonally adjusted", period: str = "2026-09-30") -> bytes:
    """A small synthetic H.6-shaped data document (the structure of the recorded one, not its data)."""
    base = {"ADJUSTED": "NSA", "CURRENCY": "USD", "FREQ": "129", "SERIES_NAME": series, "UNIT": "Currency", "UNIT_MULT": "1e+09"}
    base.update(attrs or {})
    attr_text = " ".join(f'{k}="{v}"' for k, v in base.items())
    return (
        '<?xml version="1.0" encoding="UTF-8" standalone="no"?>\n'
        f"{extra}"
        '<message:MessageGroup xmlns:message="urn:m" xmlns:frb="urn:f" xmlns:common="urn:c">'
        f'<frb:DataSet id="{dataset}" xmlns:kf="urn:k"><kf:Series {attr_text}>'
        "<frb:Annotations><common:Annotation><common:AnnotationType>Short Description</common:AnnotationType>"
        f"<common:AnnotationText>{description}</common:AnnotationText></common:Annotation></frb:Annotations>"
        f'<frb:Obs OBS_STATUS="{status}" OBS_VALUE="{value}" TIME_PERIOD="{period}" />'
        "</kf:Series></frb:DataSet></message:MessageGroup>"
    ).encode()


def mini_package(xml: bytes | None = None, member: str = "H6_data.xml") -> bytes:
    return zip_bytes({member: xml if xml is not None else mini_xml(), "H6_struct.xml": b"<s/>"})


def parse_mini(body: bytes, route: str = "H6"):
    payload = board_payload(H6_ZIP, route, body)
    return fedboard.CONNECTOR.parse(payload)


def test_fedboard_connector_declares_fallback_routes_and_the_disabled_h41():
    conn = fedboard.CONNECTOR
    assert conn.name == "fedboard" and conn.allowed_hosts == frozenset({"www.federalreserve.gov"})
    assert list(conn.requests(ctx())) == []
    by_route = {r.route: r for r in conn.routes}
    assert set(by_route) == {"H6", "H10", "H41"}
    assert by_route["H6"].enabled and by_route["H6"].role == "fallback" and by_route["H6"].series == ("us_m2",)
    assert by_route["H10"].enabled and by_route["H10"].role == "fallback" and set(by_route["H10"].series) == set(DEX_SERIES)
    assert not by_route["H41"].enabled and "K26" in by_route["H41"].reason
    # the H.4.1 package was never recorded: head-only sidecar with zero bytes, no body file
    assert json.loads(H41_META.read_text(encoding="utf-8"))["bytes"] == 0
    assert not (FED2 / "h41_xml_zip_head.zip").exists()
    assert conn.fallback_requests(ctx(), ["us_fed_total_assets"]) == ()


def test_fedboard_requests_have_the_recorded_urls():
    (h6,) = fedboard.CONNECTOR.fallback_requests(ctx(), ["us_m2", "us_tga"])
    assert canonical_url(h6.url, h6.params) == load_sidecar(H6_ZIP)["url"] and h6.route == "H6"
    (h10,) = fedboard.CONNECTOR.fallback_requests(ctx(), list(DEX_SERIES))
    assert canonical_url(h10.url, h10.params) == load_sidecar(H10_ZIP)["url"] and h10.route == "H10"
    both = fedboard.CONNECTOR.fallback_requests(ctx(), ["us_m2", "DEXJPUS"])
    assert [r.route for r in both] == ["H6", "H10"]
    assert fedboard.CONNECTOR.fallback_requests(ctx(), ["ea_m2"]) == ()
    assert fedboard.CONNECTOR.source_key_for(h6.url) == "fedboard:H6:package"
    assert fedboard.CONNECTOR.source_key_for(h10.url) == "fedboard:H10:package"
    with pytest.raises(ValueError):
        fedboard.CONNECTOR.source_key_for("https://www.federalreserve.gov/releases/h41/data/FRB_h41_xml.zip")


def test_fedboard_limits_are_the_planned_constants():
    assert (fedboard.MAX_MEMBERS, fedboard.MAX_MEMBER_BYTES, fedboard.MAX_RATIO) == (32, 64_000_000, 100)


def test_fedboard_recorded_packages_read_within_the_limits():
    for path, count, data_name in ((H6_ZIP, 8, "H6_data.xml"), (H10_ZIP, 4, "H10_data.xml")):
        members = fedboard.read_package(path.read_bytes())
        assert len(members) == count and data_name in members
        assert all(isinstance(v, bytes) for v in members.values())
        with zipfile.ZipFile(path) as archive:
            assert {i.filename: i.file_size for i in archive.infolist()} == {k: len(v) for k, v in members.items()}


def test_fedboard_h6_m2_code_is_the_one_the_xml_describes_as_m2_not_seasonally_adjusted():
    found = [
        (attrs["SERIES_NAME"], attrs)
        for attrs, desc, _ in scan_xml(H6_ZIP, "H6_data.xml")
        if desc == "M2; Not seasonally adjusted" and attrs["FREQ"] == "129"
    ]
    assert [name for name, _ in found] == [fedboard.H6_SERIES_CODE]
    attrs = found[0][1]
    assert (attrs["ADJUSTED"], attrs["UNIT_MULT"], attrs["CURRENCY"]) == ("NSA", "1e+09", "USD")


def test_fedboard_h6_package_equals_golden_us_m2_on_every_overlapping_month():
    rows = parsed_package("H6")
    assert rows and {r.series_id for r in rows} == {"us_m2"} and {r.role for r in rows} == {"fallback"}
    assert {r.source_key for r in rows} == {f"fedboard:H6:{fedboard.H6_SERIES_CODE}"}
    gold = golden()["us_m2"]
    overlap = [r for r in rows if r.obs_date in gold]
    wrong = [(r.obs_date, r.value, gold[r.obs_date]) for r in overlap if r.value != gold[r.obs_date]]
    assert not wrong, f"{len(wrong)} months differ, first {wrong[:3]}"
    assert {r.obs_date for r in rows} == set(gold)
    print(f"fedboard H6 us_m2: {len(rows)} rows, {len(overlap)} overlapping golden months, 0 differences")


def test_fedboard_h10_codes_are_mapped_by_currency_and_quote_direction_stated_in_the_xml():
    derived: dict[str, str] = {}
    for attrs, desc, _ in scan_xml(H10_ZIP, "H10_data.xml"):
        if attrs["FREQ"] != "9" or attrs.get("UNIT") != "Currency":
            continue
        for series_id, spec in fedboard.H10_SERIES.items():
            if attrs["FX"] != spec.currency:
                continue
            usd_per = f"(USD per {spec.currency})" in (desc or "")
            if usd_per == (spec.direction == "usd_per_foreign"):
                derived.setdefault(series_id, attrs["SERIES_NAME"])
                assert derived[series_id] == attrs["SERIES_NAME"], f"two series for {series_id}"
    assert set(derived) == set(DEX_SERIES) == set(fedboard.H10_SERIES)
    assert derived == {sid: spec.code for sid, spec in fedboard.H10_SERIES.items()}
    assert {sid for sid, s in fedboard.H10_SERIES.items() if s.direction == "usd_per_foreign"} == {"DEXUSEU", "DEXUSUK"}


def test_fedboard_h10_package_equals_golden_on_overlapping_days_and_drops_nd_rows():
    rows = parsed_package("H10")
    assert {r.series_id for r in rows} == set(DEX_SERIES) and {r.role for r in rows} == {"fallback"}
    assert all(r.value is not None and r.value > 0 for r in rows), "an ND placeholder (-9999) leaked into the rows"
    nd = {}
    for attrs, _desc, obs in scan_xml(H10_ZIP, "H10_data.xml"):
        for series_id, spec in fedboard.H10_SERIES.items():
            if attrs["SERIES_NAME"] == spec.code:
                nd[series_id] = sum(1 for _d, _v, status in obs if status == "ND")
    report = []
    for series_id in DEX_SERIES:
        mine = {r.obs_date: r.value for r in rows if r.series_id == series_id}
        gold = golden()[series_id]
        wrong = [(d, mine[d], gold[d]) for d in mine if d in gold and mine[d] != gold[d]]
        assert not wrong, f"{series_id}: {len(wrong)} differ, first {wrong[:3]}"
        assert set(gold) <= set(mine), f"{series_id}: golden days missing from the package"
        assert set(mine) <= set(gold), f"{series_id}: package days not in golden"
        assert nd[series_id] > 0
        assert {r.source_key for r in rows if r.series_id == series_id} == {
            f"fedboard:H10:{fedboard.H10_SERIES[series_id].code}"
        }
        report.append(f"{series_id} {len(mine)} (ND skipped {nd[series_id]})")
    print("fedboard H10 overlapping golden days, 0 differences: " + ", ".join(report))


def test_fedboard_request_through_the_client_reads_both_recorded_packages():
    for route, path, expected in (("H6", H6_ZIP, 813), ("H10", H10_ZIP, None)):
        series = ["us_m2"] if route == "H6" else list(DEX_SERIES)
        (request,) = fedboard.CONNECTOR.fallback_requests(ctx(), series)
        payload, transport = fetch_through_client(fedboard.CONNECTOR, request, [path])
        assert transport.misses == [] and payload.status == 200 and payload.route == route
        assert payload.body == path.read_bytes()
        rows = fedboard.CONNECTOR.parse(payload).observations
        assert (len(rows) == expected) if expected else (len({r.series_id for r in rows}) == 6)


def test_fedboard_failure_statuses_and_non_zip_bodies_fail_closed():
    missing = dataclasses.replace(board_payload(H6_ZIP, "H6", b"Not Found"), status=404)
    with pytest.raises(ParseError) as caught:
        fedboard.CONNECTOR.parse(missing)
    assert caught.value.code == "not_found"
    for body in (b"", b"<html>nope</html>", b"PK\x03\x04truncated"):
        with pytest.raises(ParseError):
            fedboard.read_package(body)
    with pytest.raises(ParseError):
        fedboard.CONNECTOR.parse(board_payload(H6_ZIP, "H41", b"x"))


# -- hostile archives (T-4-37) ---------------------------------------------


def test_fedboard_more_than_32_members_is_refused_and_exactly_32_is_read():
    ok = zip_bytes({f"m{i}.txt": b"x" for i in range(32)})
    assert len(fedboard.read_package(ok)) == 32
    with pytest.raises(ParseError, match="members"):
        fedboard.read_package(zip_bytes({f"m{i}.txt": b"x" for i in range(33)}))


def test_fedboard_a_member_over_64_000_000_bytes_is_refused_from_its_declared_size():
    body = zip_bytes({"big.xml": bytes(fedboard.MAX_MEMBER_BYTES + 1)})  # zeros, tiny once compressed
    assert len(body) < 1_000_000
    with pytest.raises(ParseError, match="too large"):
        fedboard.read_package(body)


def test_fedboard_the_size_cap_applies_to_incompressible_members_too(monkeypatch):
    """Stored bytes keep the ratio at 1, so only the size cap can refuse this member."""
    monkeypatch.setattr(fedboard, "MAX_MEMBER_BYTES", 1000)
    assert len(fedboard.read_package(zip_bytes({"ok.bin": b"y" * 900}, zipfile.ZIP_STORED))) == 1
    with pytest.raises(ParseError, match="too large"):
        fedboard.read_package(zip_bytes({"a.bin": bytes(range(256)) * 8}, zipfile.ZIP_STORED))


def test_fedboard_a_compression_ratio_over_100_is_refused_even_when_the_size_is_small():
    body = zip_bytes({"bomb.xml": bytes(5_000_000)})
    with zipfile.ZipFile(io.BytesIO(body)) as archive:
        info = archive.infolist()[0]
        assert info.file_size / info.compress_size > fedboard.MAX_RATIO and info.file_size < fedboard.MAX_MEMBER_BYTES
    with pytest.raises(ParseError, match="ratio"):
        fedboard.read_package(body)


def test_fedboard_a_forged_declared_size_cannot_hide_a_compression_bomb():
    body = bytearray(zip_bytes({"bomb.xml": bytes(5_000_000)}))
    central = body.rindex(b"PK\x01\x02")
    struct.pack_into("<I", body, central + 24, 50)  # claims 50 bytes
    with pytest.raises(ParseError):
        fedboard.read_package(bytes(body))


def test_fedboard_nested_archives_are_refused_by_name_and_by_content():
    inner = zip_bytes({"a.txt": b"x"})
    with pytest.raises(ParseError, match="nested"):
        fedboard.read_package(zip_bytes({"inner.zip": inner}))
    with pytest.raises(ParseError, match="nested"):
        fedboard.read_package(zip_bytes({"disguised.xml": inner}))


def test_fedboard_duplicate_member_names_and_encrypted_members_are_refused():
    buffer = io.BytesIO()
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        with zipfile.ZipFile(buffer, "w") as archive:
            archive.writestr("same.txt", b"one")
            archive.writestr("same.txt", b"two")
    with pytest.raises(ParseError, match="duplicate"):
        fedboard.read_package(buffer.getvalue())
    body = bytearray(zip_bytes({"secret.txt": b"hello"}))
    for marker in (b"PK\x03\x04", b"PK\x01\x02"):
        offset = body.rindex(marker) + (6 if marker == b"PK\x03\x04" else 8)
        body[offset] |= 0x01  # general purpose bit 0: encrypted
    with pytest.raises(ParseError, match="encrypted"):
        fedboard.read_package(bytes(body))


def test_fedboard_the_total_size_is_capped(monkeypatch):
    monkeypatch.setattr(fedboard, "MAX_TOTAL_BYTES", 1500)
    members = {f"f{i}.bin": bytes(range(256)) * 2 for i in range(3)}  # 3 x 512 stored
    assert len(fedboard.read_package(zip_bytes({k: v for k, v in list(members.items())[:2]}, zipfile.ZIP_STORED))) == 2
    with pytest.raises(ParseError, match="total"):
        fedboard.read_package(zip_bytes(members | {"f3.bin": bytes(range(256)) * 2}, zipfile.ZIP_STORED))


# -- hostile XML (T-4-38) ------------------------------------------------------

DOCTYPE_ENTITY = '<!DOCTYPE lolz [<!ENTITY lol "lol"><!ENTITY lol2 "&lol;&lol;&lol;">]>\n'


def forbid_parsing(monkeypatch):
    def refuse(*_a, **_k):
        raise AssertionError("the XML parser was reached before the DOCTYPE/ENTITY refusal")

    monkeypatch.setattr(fedboard.ET, "iterparse", refuse)


@pytest.mark.parametrize(
    "declaration",
    [
        DOCTYPE_ENTITY,
        "<!DOCTYPE message:MessageGroup>\n",
        '<!ENTITY x "y">\n',
        "<!doctype x>\n",
        "<! DOCTYPE x>\n",
    ],
)
def test_fedboard_a_doctype_or_entity_declaration_is_refused_before_parsing(monkeypatch, declaration):
    forbid_parsing(monkeypatch)
    with pytest.raises(ParseError, match="DOCTYPE or ENTITY"):
        parse_mini(mini_package(mini_xml(extra=declaration)))


def test_fedboard_the_genuine_packages_hold_a_bare_doctype_only_in_an_unparsed_schema_member():
    for path in (H6_ZIP, H10_ZIP):
        members = fedboard.read_package(path.read_bytes())
        flagged = sorted(n for n, data in members.items() if fedboard._XML_DECLARATION.search(data))
        assert flagged == ["frb_common.xsd"]
        assert b"<!DOCTYPE xs:schema>" in members["frb_common.xsd"] and b"<!ENTITY" not in members["frb_common.xsd"]
        fedboard.refuse_xml_declarations(members)  # no .xml member is flagged: nothing raised


def test_fedboard_an_entity_declaration_in_a_non_data_xml_member_is_also_refused(monkeypatch):
    forbid_parsing(monkeypatch)
    body = zip_bytes({"H6_data.xml": mini_xml(), "H6_struct.xml": DOCTYPE_ENTITY.encode() + b"<s/>"})
    with pytest.raises(ParseError, match="DOCTYPE or ENTITY"):
        parse_mini(body)


def test_fedboard_a_utf16_document_cannot_hide_a_doctype(monkeypatch):
    forbid_parsing(monkeypatch)
    text = '<?xml version="1.0" encoding="UTF-16"?>\n' + DOCTYPE_ENTITY + "<a/>"
    body = zip_bytes({"H6_data.xml": text.encode("utf-16")})
    with pytest.raises(ParseError, match="8-bit"):
        parse_mini(body)


def test_fedboard_parsing_writes_nothing_to_disk(monkeypatch, tmp_path):
    def refuse(*_a, **_k):
        raise AssertionError("an archive member was extracted to disk")

    monkeypatch.setattr(zipfile.ZipFile, "extract", refuse)
    monkeypatch.setattr(zipfile.ZipFile, "extractall", refuse)
    monkeypatch.chdir(tmp_path)
    rows = parse_mini(mini_package()).observations
    assert [(r.series_id, r.obs_date, r.value) for r in rows] == [("us_m2", "2026-09", 100.5)]
    assert list(tmp_path.iterdir()) == []


# -- the series checks on synthetic documents ------------------------------------


def test_fedboard_nd_rows_are_skipped_and_unknown_statuses_fail_closed():
    assert list(parse_mini(mini_package(mini_xml(status="ND", value="-9999"))).observations) == []
    for status in ("E", "P", ""):
        with pytest.raises(ParseError, match="status"):
            parse_mini(mini_package(mini_xml(status=status)))
    with pytest.raises(ParseError, match="placeholder"):
        parse_mini(mini_package(mini_xml(value="-9999")))


@pytest.mark.parametrize(
    "xml",
    [
        mini_xml(attrs={"ADJUSTED": "SA"}),
        mini_xml(attrs={"UNIT_MULT": "1e+06"}),
        mini_xml(attrs={"FREQ": "17"}),
        mini_xml(dataset="H6_M1"),
        mini_xml(description="M2; Seasonally adjusted"),
        mini_xml(period="2026-09-29"),
        mini_xml(value="n/a"),
        mini_xml(value="nan"),
        mini_xml(series="M1_N.M"),
        b"<a><unclosed></a>",
    ],
)
def test_fedboard_a_changed_series_definition_or_bad_value_fails_closed(xml):
    with pytest.raises(ParseError):
        parse_mini(mini_package(xml))


def test_fedboard_a_missing_data_member_or_a_duplicated_series_fails_closed():
    with pytest.raises(ParseError, match="missing"):
        parse_mini(zip_bytes({"other.xml": mini_xml()}))
    twice = mini_xml().replace(b"</frb:DataSet>", b"") .replace(b"</message:MessageGroup>", b"")
    series = mini_xml().split(b"<kf:Series", 1)[1].split(b"</kf:Series>", 1)[0]
    doubled = twice + b"<kf:Series" + series + b"</kf:Series></frb:DataSet></message:MessageGroup>"
    with pytest.raises(ParseError, match="twice"):
        parse_mini(mini_package(doubled))


def test_the_treasury_window_always_fits_one_page_with_room_to_spare():
    from gli.connectors import treasury

    rows_per_business_day = 4  # opening, closing, deposits, withdrawals (recorded in ocb_holiday_window.json)
    calendar_days = treasury.WINDOW_DAYS + 1  # the window is inclusive of both ends
    business_days = -(-calendar_days * 5 // 7) + 1  # worst case across weekday alignments
    assert business_days * rows_per_business_day < treasury.PAGE_SIZE
