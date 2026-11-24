"""ECB and BOJ connectors reproduce the golden inputs from the recorded history (RD-1, RD-2).

Every body is a recorded fixture read from disk; no socket is opened (the offline guard in
conftest is active). A golden comparison counts the rows missing from the parse, the extra rows
and the rows whose value differs, and each count must be zero.
"""

from __future__ import annotations

import csv
import datetime as dt
from pathlib import Path

import httpx2
import pytest
from svc_support import FixtureTransport, load_sidecar, scripted_transport

from gli.connectors import base, boj, ecb
from gli.connectors.catalog import load_catalog
from gli.httpclient import FetchFailed, PoliteClient
from gli.redact import canonical_url

HISTORY = "tests/fixtures_history"
FIXTURES = "tests/fixtures"
GOLDEN = "tests/golden/gli-v1.0/real/inputs.csv"
NOW = dt.datetime(2026, 11, 17, 21, 0, 0, tzinfo=dt.UTC)
CTX = base.FetchContext(now=NOW, settings=None)


def _payload(
    repo_root: Path,
    rel: str,
    connector,
    route: str,
    *,
    status: int | None = None,
    body: bytes | None = None,
    source_key: str | None = None,
):
    """A stored payload built from a recorded body and its sidecar (url, status, content type)."""
    path = repo_root / rel
    info = load_sidecar(path)
    return base.Payload(
        connector=connector.name,
        connector_version=connector.version,
        source_key=source_key or connector.source_key_for(info["url"]),
        route=route,
        url_redacted=canonical_url(info["url"]),
        status=int(info["status"]) if status is None else status,
        content_type=info["headers"].get("content-type", ""),
        body=path.read_bytes() if body is None else body,
        fetched_at="2026-11-24T12:00:00Z",
    )


def _golden(repo_root: Path, series_id: str) -> dict[str, str]:
    with (repo_root / GOLDEN).open(encoding="utf-8", newline="") as handle:
        return {r["obs_date"]: r["value"] for r in csv.DictReader(handle) if r["series_id"] == series_id}


def _research_input(repo_root: Path, name: str) -> dict[str, str]:
    path = repo_root / f"research/phase1/inputs/{name}.csv"
    with path.open(encoding="utf-8", newline="") as handle:
        return {r["obs_date"]: r["value"] for r in csv.DictReader(handle)}


def _diff(parsed: dict[str, float], golden: dict[str, str]) -> tuple[list[str], list[str], list[str]]:
    """(missing from the parse, extra in the parse, differing values) against golden text values."""
    missing = sorted(set(golden) - set(parsed))
    extra = sorted(set(parsed) - set(golden))
    differing = sorted(d for d in set(parsed) & set(golden) if parsed[d] != float(golden[d]))
    return missing, extra, differing


def _series(result: base.ParseResult, series_id: str) -> dict[str, float]:
    return {o.obs_date: o.value for o in result.observations if o.series_id == series_id}


# ---------------------------------------------------------------------------
# Task 1 tracer: ILM
# ---------------------------------------------------------------------------


def test_ilm_history_through_the_connector_equals_golden_eurosystem_assets(repo_root):
    payload = _payload(repo_root, f"{HISTORY}/ecb/ilm_eurosystem_assets_full.csv", ecb.CONNECTOR, "ILM")
    assert payload.source_key == "ecb:ILM:W.U2.C.T000000.Z5.Z01"
    result = ecb.CONNECTOR.parse(payload)
    parsed = _series(result, "ea_eurosystem_assets")
    golden = _golden(repo_root, "ea_eurosystem_assets")
    assert _diff(parsed, golden) == ([], [], [])
    assert len(parsed) == len(golden) == 1298
    # from 2002-12 the research count is 1,250 weekly rows
    assert sum(1 for d in parsed if d >= "2002-12") == 1250
    assert {o.series_id for o in result.observations} == {"ea_eurosystem_assets"}
    assert all(o.role == "primary" and o.source_key == payload.source_key for o in result.observations)
    assert result.unit_labels == {"ea_eurosystem_assets": "EUR 6"}


def test_ecb_live_request_urls_equal_the_three_recorded_sidecar_urls(repo_root):
    recorded = {
        "ILM": f"{HISTORY}/ecb/ilm_eurosystem_assets_full.meta.json",
        "BSI": f"{HISTORY}/ecb/bsi_m2_full.meta.json",
        "EXR": f"{HISTORY}/ecb/exr_reference_rates_2013_onward.meta.json",
    }
    requests = {r.route: r for r in ecb.CONNECTOR.requests(CTX)}
    assert set(requests) == set(recorded)
    for route, sidecar in recorded.items():
        expected = canonical_url(load_sidecar(repo_root / sidecar)["url"])
        assert canonical_url(requests[route].url) == expected
        assert requests[route].source_key == ecb.CONNECTOR.source_key_for(expected)
        assert requests[route].params is None and requests[route].headers is None


# ---------------------------------------------------------------------------
# Task 2: BSI, EXR, units
# ---------------------------------------------------------------------------

CURRENCIES = ("USD", "JPY", "GBP", "CAD", "SEK", "CHF")
ECB_BODIES = {
    "ILM": f"{HISTORY}/ecb/ilm_eurosystem_assets_full.csv",
    "BSI": f"{HISTORY}/ecb/bsi_m2_full.csv",
    "EXR": f"{HISTORY}/ecb/exr_reference_rates_2013_onward.csv",
}


def _ecb(repo_root, route, **kwargs):
    return _payload(repo_root, ECB_BODIES[route], ecb.CONNECTOR, route, **kwargs)


def test_bsi_history_equals_golden_ea_m2(repo_root):
    result = ecb.CONNECTOR.parse(_ecb(repo_root, "BSI"))
    parsed = _series(result, "ea_m2")
    golden = _golden(repo_root, "ea_m2")
    assert _diff(parsed, golden) == ([], [], [])
    assert sum(1 for d in parsed if d >= "2002-12") == 286
    assert result.unit_labels == {"ea_m2": "EUR 6"}


@pytest.mark.parametrize("currency", CURRENCIES)
def test_exr_history_equals_the_frozen_reference_rate_input(repo_root, currency):
    result = ecb.CONNECTOR.parse(_ecb(repo_root, "EXR"))
    assert {o.series_id for o in result.observations} == {f"ECB_EXR_{c}" for c in CURRENCIES}
    frozen = _research_input(repo_root, f"ECB_EXR_{currency}")
    assert _diff(_series(result, f"ECB_EXR_{currency}"), frozen) == ([], [], [])
    assert result.unit_labels == {}  # detail=dataonly carries no unit columns


def test_ilm_and_bsi_pass_the_unit_check_and_a_planted_unit_mult_fails_it(repo_root):
    catalog = load_catalog()
    for route, series in (("ILM", "ea_eurosystem_assets"), ("BSI", "ea_m2")):
        entry = catalog[series]
        good = ecb.CONNECTOR.parse(_ecb(repo_root, route))
        rows = [o for o in good.observations if o.series_id == series]
        seen = good.unit_labels[series]
        assert base.check_series(entry, rows, None, None, connector="ecb", route=route, unit_seen=seen) == []
        body = _ecb(repo_root, route).body
        planted = body.replace(b",EUR,6\n", b",EUR,3\n").replace(b",EUR,6\r\n", b",EUR,3\r\n")
        assert planted != body
        result = ecb.CONNECTOR.parse(_ecb(repo_root, route, body=planted))
        assert result.unit_labels == {series: "EUR 3"}
        seen = result.unit_labels[series]
        problems = base.check_series(entry, rows, None, None, connector="ecb", route=route, unit_seen=seen)
        assert problems == [f"unit:{series}"]


def test_ecb_refuses_a_payload_without_unit_columns_or_with_mixed_units(repo_root):
    body = _ecb(repo_root, "BSI").body.decode("utf-8")
    header, first, *rest = body.splitlines()
    stripped = [line.rsplit(",EUR,6", 1)[0] for line in (first, *rest)]
    no_unit = "\n".join([header.replace(",UNIT,UNIT_MULT", ""), *stripped])
    with pytest.raises(base.ParseError):
        ecb.CONNECTOR.parse(_ecb(repo_root, "BSI", body=no_unit.encode()))
    mixed = "\n".join([header, first.replace(",EUR,6", ",EUR,3"), *rest])
    with pytest.raises(base.ParseError):
        ecb.CONNECTOR.parse(_ecb(repo_root, "BSI", body=mixed.encode()))


def test_ecb_failure_shapes_give_codes_and_no_observations(repo_root):
    cases = {
        "fail_unknown_key.json": ("not_found", "BSI"),  # 404 problem+json
        "fail_unknown_flow.json": ("not_found", "ILM"),
        "fail_malformed_key.html": ("bad_request", "ILM"),  # 400 html
    }
    for name, (code, route) in cases.items():
        payload = _payload(repo_root, f"{FIXTURES}/ecb/{name}", ecb.CONNECTOR, route, source_key=f"ecb:{route}:x")
        with pytest.raises(base.ParseError) as caught:
            ecb.CONNECTOR.parse(payload)
        assert caught.value.code == code, name
    # a 200 whose body is not CSV, and an unexpected status, also fail without observations
    html = _payload(
        repo_root, f"{FIXTURES}/ecb/fail_malformed_key.html", ecb.CONNECTOR, "ILM", status=200, source_key="ecb:ILM:x"
    )
    with pytest.raises(base.ParseError) as caught:
        ecb.CONNECTOR.parse(html)
    assert caught.value.code == "parse"
    with pytest.raises(base.ParseError) as caught:
        ecb.CONNECTOR.parse(_ecb(repo_root, "ILM", status=503))
    assert caught.value.code == "parse"


def test_ecb_source_keys_and_unknown_urls():
    c = ecb.CONNECTOR
    assert c.source_key_for(ecb.ILM_URL) == "ecb:ILM:W.U2.C.T000000.Z5.Z01"
    assert c.source_key_for(ecb.BSI_URL) == "ecb:BSI:M.U2.N.V.M20.X.1.U2.2300.Z01.E"
    assert c.source_key_for(ecb.EXR_URL) == "ecb:EXR:D.USD+JPY+GBP+CAD+SEK+CHF.EUR.SP00.A"
    for bad in ("https://evil.example/service/data/ILM/W.U2", "https://data-api.ecb.europa.eu/service/data/FM/D.X"):
        with pytest.raises(ValueError):
            c.source_key_for(bad)
    assert c.fallback_requests(CTX, ["ea_m2"]) == ()


# ---------------------------------------------------------------------------
# Task 2: BOJ
# ---------------------------------------------------------------------------

BOJ_BODIES = {
    "BS01": f"{HISTORY}/boj/bs01_mabjmta_full.csv",
    "MD02": f"{HISTORY}/boj/md02_m2_full.csv",
    "MD02_DEFSTEP": f"{HISTORY}/boj/md02_m2cds_2003q1.csv",
}
DEFINITION_STEP_MONTHS = ["2003-01", "2003-02", "2003-03"]


def _boj(repo_root, route, **kwargs):
    return _payload(repo_root, BOJ_BODIES[route], boj.CONNECTOR, route, **kwargs)


def test_boj_bs01_history_equals_golden_jp_boj_assets(repo_root):
    result = boj.CONNECTOR.parse(_boj(repo_root, "BS01"))
    parsed = _series(result, "jp_boj_assets")
    golden = _golden(repo_root, "jp_boj_assets")
    assert _diff(parsed, golden) == ([], [], [])
    assert len(parsed) == 287
    assert result.unit_labels == {"jp_boj_assets": "100 million yen"}
    assert all(o.flag is None and o.source_key == "boj:BS01:MABJMTA" for o in result.observations)


def test_boj_m2_with_the_definition_step_route_equals_golden_jp_m2(repo_root):
    plain = boj.CONNECTOR.parse(_boj(repo_root, "MD02"))
    step = boj.CONNECTOR.parse(_boj(repo_root, "MD02_DEFSTEP"))
    golden = _golden(repo_root, "jp_m2")
    assert len(golden) == 286
    # MD02 alone misses exactly the three definition-step months (null in that series)
    missing, extra, differing = _diff(_series(plain, "jp_m2"), golden)
    assert (missing, extra, differing) == (DEFINITION_STEP_MONTHS, [], [])
    # null months (the three, and the newest unpublished month) are never emitted
    assert "2026-11" not in _series(plain, "jp_m2")
    assert all(o.flag is None for o in plain.observations)
    merged = {**_series(plain, "jp_m2"), **_series(step, "jp_m2")}
    assert _diff(merged, golden) == ([], [], [])
    flagged = sorted(o.obs_date for o in [*plain.observations, *step.observations] if o.flag == "definition_step")
    assert flagged == DEFINITION_STEP_MONTHS
    assert [o.obs_date for o in step.observations] == DEFINITION_STEP_MONTHS
    assert {o.source_key for o in step.observations} == {"boj:MD02:MAMS3ANM2C"}
    assert plain.unit_labels == step.unit_labels == {"jp_m2": "100 million yen"}


def test_boj_units_pass_the_catalog_check_and_a_planted_unit_fails_it(repo_root):
    entry = load_catalog()["jp_boj_assets"]
    good = boj.CONNECTOR.parse(_boj(repo_root, "BS01"))
    rows = list(good.observations)
    seen = good.unit_labels["jp_boj_assets"]
    assert base.check_series(entry, rows, None, None, connector="boj", route="BS01", unit_seen=seen) == []
    planted = _boj(repo_root, "BS01").body.replace(b",100 million yen,", b",million yen,")
    result = boj.CONNECTOR.parse(_boj(repo_root, "BS01", body=planted))
    seen = result.unit_labels["jp_boj_assets"]
    problems = base.check_series(entry, rows, None, None, connector="boj", route="BS01", unit_seen=seen)
    assert problems == ["unit:jp_boj_assets"]


def test_boj_live_requests_send_lang_en_and_never_the_definition_step_code(repo_root):
    requests = boj.CONNECTOR.requests(CTX)
    assert [r.route for r in requests] == ["BS01", "MD02"]
    assert all("lang=en" in r.url and "format=csv" in r.url for r in requests)
    assert not any("MAMS3ANM2C" in r.url for r in requests)
    assert {r.source_key for r in requests} == {"boj:BS01:MABJMTA", "boj:MD02:MAM1NAM2M2MO"}
    for route in ("BS01", "MD02"):
        sidecar = load_sidecar(repo_root / BOJ_BODIES[route])
        (request,) = [r for r in requests if r.route == route]
        assert canonical_url(request.url) == canonical_url(sidecar["url"])
    # the end date follows the clock
    december = base.FetchContext(now=dt.datetime(2026, 12, 3, 8, 0, tzinfo=dt.UTC), settings=None)
    assert all(r.url.endswith("endDate=202612") for r in boj.CONNECTOR.requests(december))
    # the history-only route is declared and enabled, the other calls are off with a reason
    routes = {r.route: r for r in boj.CONNECTOR.routes}
    assert routes["MD02_DEFSTEP"].role == "history" and routes["MD02_DEFSTEP"].enabled
    assert not routes["GETMETADATA"].enabled and not routes["GETDATALAYER"].enabled
    assert boj.CONNECTOR.fallback_requests(CTX, ["jp_m2"]) == ()
    with pytest.raises(ValueError):
        boj.CONNECTOR.requests(base.FetchContext(now=dt.datetime(2026, 11, 17, 12, 0), settings=None))  # noqa: DTZ001


def test_boj_fails_closed_on_a_paged_response_and_a_json_body(repo_root):
    body = _boj(repo_root, "BS01").body
    paged = body.replace(b"NEXTPOSITION,", b"NEXTPOSITION,251", 1)
    assert paged != body
    with pytest.raises(base.ParseError, match="paged"):
        boj.CONNECTOR.parse(_boj(repo_root, "BS01", body=paged))
    json_body = b'{"STATUS":400,"MESSAGEID":"M181013E","MESSAGE":"x","DATE":"2026-11-17T22:56:43.840+09:00"}'
    with pytest.raises(base.ParseError) as caught:
        boj.CONNECTOR.parse(_boj(repo_root, "BS01", body=json_body))
    assert caught.value.code == "bad_request"
    # a payload holding another code than the route's, or no value for a definition-step month, is refused
    with pytest.raises(base.ParseError):
        boj.CONNECTOR.parse(_boj(repo_root, "MD02", body=body))
    with pytest.raises(base.ParseError):
        boj.CONNECTOR.parse(_boj(repo_root, "MD02_DEFSTEP", body=_boj(repo_root, "MD02").body))


def test_boj_recorded_failure_shapes_give_codes_and_no_observations(repo_root):
    for name in ("fail_csv_requested.csv", "fail_unknown_code.json", "fail_unknown_db.json"):
        payload = _payload(repo_root, f"{FIXTURES}/boj/{name}", boj.CONNECTOR, "BS01", source_key="boj:BS01:x")
        assert payload.status == 400
        with pytest.raises(base.ParseError) as caught:
            boj.CONNECTOR.parse(payload)
        assert caught.value.code == "bad_request", name
    # the same error body under a 200 is still a failure, never data
    ok = _payload(
        repo_root, f"{FIXTURES}/boj/fail_unknown_db.json", boj.CONNECTOR, "BS01", status=200, source_key="boj:BS01:x"
    )
    with pytest.raises(base.ParseError) as caught:
        boj.CONNECTOR.parse(ok)
    assert caught.value.code == "bad_request"


def test_boj_source_keys():
    c = boj.CONNECTOR
    assert c.source_key_for(c.requests(CTX)[0].url) == "boj:BS01:MABJMTA"
    assert c.source_key_for(c.requests(CTX)[1].url) == "boj:MD02:MAM1NAM2M2MO"
    assert c.source_key_for(boj._url("MD02", "MAMS3ANM2C", "200301", "200303")) == "boj:MD02:MAMS3ANM2C"
    with pytest.raises(ValueError):
        c.source_key_for("https://evil.example/api/v1/getDataCode?db=BS01&code=MABJMTA")


# ---------------------------------------------------------------------------
# Hosts, redirects and an end-to-end fetch through the real polite client
# ---------------------------------------------------------------------------


def _client(connector, transport):
    return PoliteClient(transport, allowed_hosts=connector.allowed_hosts, pause_s=0.0)


@pytest.mark.parametrize("connector", [ecb.CONNECTOR, boj.CONNECTOR])
def test_a_host_outside_the_allow_list_is_refused_before_any_request(connector):
    transport = scripted_transport([])
    with _client(connector, transport) as client:
        for url in ("https://evil.example/x", "http://" + min(connector.allowed_hosts) + "/x"):
            with pytest.raises(FetchFailed) as caught:
                client.get(url)
            assert caught.value.code == "host_not_allowed"
    assert transport.calls == []
    for request in connector.requests(CTX):
        assert request.url.split("/")[2] in connector.allowed_hosts


@pytest.mark.parametrize("connector", [ecb.CONNECTOR, boj.CONNECTOR])
def test_a_redirect_is_never_followed_and_is_not_parsed(connector):
    count = len(connector.requests(CTX))
    redirect = httpx2.Response(302, headers={"location": "https://evil.example/data"}, content=b"")
    transport = scripted_transport([redirect] * count)
    with _client(connector, transport) as client:
        payloads = connector.fetch(client, CTX)
    assert len(transport.calls) == count
    assert all(isinstance(p, base.Payload) and p.status == 302 for p in payloads)
    for payload in payloads:
        with pytest.raises(base.ParseError) as caught:
            connector.parse(payload)
        assert caught.value.code == "parse"


def test_ecb_and_boj_fetch_replays_the_recorded_fixtures_through_the_polite_client(repo_root):
    boj_live = {k: v for k, v in BOJ_BODIES.items() if k != "MD02_DEFSTEP"}
    for connector, bodies in ((ecb.CONNECTOR, ECB_BODIES), (boj.CONNECTOR, boj_live)):
        transport = FixtureTransport.from_files([repo_root / rel for rel in bodies.values()])
        with _client(connector, transport) as client:
            payloads = connector.fetch(client, CTX)
        assert transport.misses == []
        assert [p.route for p in payloads] == list(bodies)
        assert all(isinstance(p, base.Payload) and p.status == 200 for p in payloads)
        for payload in payloads:
            assert payload.connector == connector.name and payload.connector_version == connector.version
            assert connector.parse(payload).observations
    # an unrecorded request comes back as a non-200 status and fails without observations
    transport = FixtureTransport.from_files([repo_root / ECB_BODIES["ILM"]])
    with _client(ecb.CONNECTOR, transport) as client:
        payloads = ecb.CONNECTOR.fetch(client, CTX)
    assert [p.status for p in payloads] == [200, 599, 599]
    with pytest.raises(base.ParseError):
        ecb.CONNECTOR.parse(payloads[1])
