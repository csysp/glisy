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
import json
from pathlib import Path

import pytest
from svc_support import FakeClock, FixtureTransport, load_sidecar

from gli.connectors import dbnomics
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
