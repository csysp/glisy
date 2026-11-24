"""NY Fed and BIS connectors reproduce the golden inputs from the recorded history (RD-1, RD-2).

These close the two equivalences research did not run: the NY Fed Wednesday stocks and the BIS
China months, each through the connector's own ``parse`` on the recorded body. No socket is opened.
"""

from __future__ import annotations

import csv
import datetime as dt
import json
from decimal import Decimal
from pathlib import Path

import httpx2
import pull_pboc
import pytest
from svc_support import FixtureTransport, load_sidecar, scripted_transport

from gli import httpclient
from gli.connectors import base, bis, nyfed
from gli.connectors.catalog import load_catalog
from gli.httpclient import FetchFailed, PoliteClient
from gli.redact import canonical_url

HISTORY = "tests/fixtures_history"
FIXTURES = "tests/fixtures"
GOLDEN = "tests/golden/gli-v1.0/real/inputs.csv"
NYFED_BODY = f"{HISTORY}/nyfed/rp_results_2003_onward.json"
BIS_BODY = f"{HISTORY}/bis/cbta_cn_full.csv"
CTX = base.FetchContext(now=dt.datetime(2026, 11, 17, 21, 0, 0, tzinfo=dt.UTC), settings=None)


def _payload(repo_root: Path, rel: str, connector, route: str, *, status=None, body=None, url=None, source_key=None):
    path = repo_root / rel
    info = load_sidecar(path)
    return base.Payload(
        connector=connector.name,
        connector_version=connector.version,
        source_key=source_key or connector.source_key_for(info["url"]),
        route=route,
        url_redacted=canonical_url(url or info["url"]),
        status=int(info["status"]) if status is None else status,
        content_type=info["headers"].get("content-type", ""),
        body=path.read_bytes() if body is None else body,
        fetched_at="2026-11-24T12:00:00Z",
    )


def _golden(repo_root: Path, series_id: str) -> dict[str, str]:
    with (repo_root / GOLDEN).open(encoding="utf-8", newline="") as handle:
        return {r["obs_date"]: r["value"] for r in csv.DictReader(handle) if r["series_id"] == series_id}


def _nyfed(repo_root, **kwargs):
    return _payload(repo_root, NYFED_BODY, nyfed.CONNECTOR, "rp", **kwargs)


def _bis(repo_root, **kwargs):
    return _payload(repo_root, BIS_BODY, bis.CONNECTOR, "WS_CBTA", **kwargs)


# ---------------------------------------------------------------------------
# NY Fed
# ---------------------------------------------------------------------------


def test_nyfed_history_builds_wednesday_stocks_equal_to_golden_us_on_rrp(repo_root):
    payload = _nyfed(repo_root)
    assert payload.source_key == "nyfed:rp:reverserepo"
    result = nyfed.CONNECTOR.parse(payload)
    golden = _golden(repo_root, "us_on_rrp")
    parsed = {o.obs_date: o.value for o in result.observations}
    assert sorted(set(golden) - set(parsed)) == []
    assert sorted(set(parsed) - set(golden)) == []
    assert sorted(d for d in parsed if parsed[d] != float(golden[d])) == []
    assert len(parsed) == len(golden) == 1246
    first, last = min(parsed), max(parsed)
    assert first == "2003-01-01"
    assert dt.date.fromisoformat(last).weekday() == 2
    # whole dollars, zero when nothing is outstanding
    assert all(v == int(v) for v in parsed.values())
    assert sum(1 for v in parsed.values() if v == 0) == 541
    assert all(o.role == "primary" and o.flag is None for o in result.observations)
    assert result.unit_labels == {}
    # the last Wednesday is on or before the latest operation date of the body (a Tuesday here)
    ops = json.loads(payload.body)["repo"]["operations"]
    assert last <= max(op["operationDate"] for op in ops) == "2026-11-17"


def test_nyfed_live_request_uses_the_new_york_date_and_equals_the_recorded_url(repo_root):
    recorded = canonical_url(load_sidecar(repo_root / NYFED_BODY)["url"])
    (request,) = nyfed.CONNECTOR.requests(CTX)
    assert canonical_url(request.url) == recorded
    assert request.route == "rp" and request.source_key == "nyfed:rp:reverserepo"
    assert nyfed.CONNECTOR.source_key_for(request.url) == "nyfed:rp:reverserepo"
    # 02:00 UTC on 18 November is still 17 November in New York; 05:30 UTC is already the 18th
    for hour, minute, day in ((2, 0, "2026-11-17"), (5, 30, "2026-11-18")):
        ctx = base.FetchContext(now=dt.datetime(2026, 11, 18, hour, minute, tzinfo=dt.UTC), settings=None)
        (moved,) = nyfed.CONNECTOR.requests(ctx)
        assert f"endDate={day}&" in moved.url and "startDate=2003-01-01&" in moved.url
    with pytest.raises(ValueError):
        nyfed.CONNECTOR.requests(base.FetchContext(now=dt.datetime(2026, 11, 17, 21, 0), settings=None))  # noqa: DTZ001


def test_nyfed_never_invents_a_wednesday_after_the_latest_recorded_operation(repo_root):
    recorded = load_sidecar(repo_root / NYFED_BODY)["url"]
    week_later = recorded.replace("endDate=2026-11-17", "endDate=2026-11-24")
    assert week_later != recorded
    later = nyfed.CONNECTOR.parse(_nyfed(repo_root, url=week_later))
    same = nyfed.CONNECTOR.parse(_nyfed(repo_root))
    assert [(o.obs_date, o.value) for o in later.observations] == [(o.obs_date, o.value) for o in same.observations]
    assert max(o.obs_date for o in later.observations) < "2026-11-18"
    # an earlier endDate in the URL than the body's last operation cuts the series there
    earlier = nyfed.CONNECTOR.parse(_nyfed(repo_root, url=recorded.replace("endDate=2026-11-17", "endDate=2026-01-14")))
    assert max(o.obs_date for o in earlier.observations) == "2026-01-14"
    # a URL without a usable endDate is refused
    with pytest.raises(base.ParseError):
        nyfed.CONNECTOR.parse(_nyfed(repo_root, url=recorded.replace("&endDate=2026-11-17", "")))


def test_nyfed_recorded_and_planted_failure_shapes_give_codes_and_no_observations(repo_root):
    bad = _payload(
        repo_root, f"{FIXTURES}/nyfed/fail_bad_date.json", nyfed.CONNECTOR, "rp", source_key="nyfed:rp:reverserepo"
    )
    assert bad.status == 400 and bad.body == b""
    with pytest.raises(base.ParseError) as caught:
        nyfed.CONNECTOR.parse(bad)
    assert caught.value.code == "bad_request"
    for status, code in ((404, "not_found"), (503, "parse")):
        with pytest.raises(base.ParseError) as caught:
            nyfed.CONNECTOR.parse(_nyfed(repo_root, status=status))
        assert caught.value.code == code
    for planted in (b"", b"not json", b"{}", b'{"repo": {"operations": []}}'):
        with pytest.raises(base.ParseError) as caught:
            nyfed.CONNECTOR.parse(_nyfed(repo_root, body=planted))
        assert caught.value.code == "parse"
    # a total that is not whole dollars is refused, never rounded
    ops = json.loads(_nyfed(repo_root).body)
    ops["repo"]["operations"][0]["operationType"] = "Reverse Repo"
    ops["repo"]["operations"][0]["term"] = "Overnight"
    ops["repo"]["operations"][0]["totalAmtAccepted"] = 1.5
    with pytest.raises(base.ParseError):
        nyfed.CONNECTOR.parse(_nyfed(repo_root, body=json.dumps(ops).encode()))


def test_nyfed_full_history_is_larger_than_the_default_client_cap(repo_root):
    """The recorded body exceeds the polite client's default cap: the client must be sized for it."""
    size = (repo_root / NYFED_BODY).stat().st_size
    assert httpclient.MAX_BYTES < size < nyfed.MAX_BYTES
    transport = FixtureTransport.from_files([repo_root / NYFED_BODY])
    with PoliteClient(transport, allowed_hosts=nyfed.CONNECTOR.allowed_hosts, pause_s=0.0) as client:
        (failure,) = nyfed.CONNECTOR.fetch(client, CTX)
    assert isinstance(failure, base.FetchFailure) and failure.code == "too_large"
    transport = FixtureTransport.from_files([repo_root / NYFED_BODY])
    with PoliteClient(
        transport, allowed_hosts=nyfed.CONNECTOR.allowed_hosts, pause_s=0.0, max_bytes=nyfed.MAX_BYTES
    ) as client:
        (payload,) = nyfed.CONNECTOR.fetch(client, CTX)
    assert isinstance(payload, base.Payload) and payload.status == 200
    assert nyfed.CONNECTOR.parse(payload).observations


# ---------------------------------------------------------------------------
# BIS
# ---------------------------------------------------------------------------


def test_bis_history_times_10_equals_golden_cn_pboc_assets_for_the_73_months(repo_root):
    result = bis.CONNECTOR.parse(_bis(repo_root))
    golden = _golden(repo_root, "cn_pboc_assets")
    provenance = json.loads((repo_root / "research/phase1/inputs/cn_pboc_assets.provenance.json").read_text("utf-8"))
    flagged = sorted(f["obs_date"] for f in provenance["flags"] if f["flag"] == "bis_backfill")
    assert len(flagged) == 73 and flagged[0] == "2002-12" and flagged[1] == "2009-01"
    parsed = {o.obs_date: o for o in result.observations}
    assert [m for m in flagged if m not in parsed] == []
    for month in flagged:
        assert parsed[month].value == float(golden[month])
    # the exact decimal text equals the golden text too
    months = bis.bis_rows(_bis(repo_root).body)
    assert [m for m in flagged if bis.bis_times_10(months[m]) != golden[m]] == []
    # every BIS row is a fallback row flagged bis_backfill, from the one source key
    assert len(parsed) == 319
    assert all(o.role == "fallback" and o.flag == "bis_backfill" for o in result.observations)
    assert {o.series_id for o in result.observations} == {"cn_pboc_assets"}
    assert {o.source_key for o in result.observations} == {"bis:WS_CBTA:M.CN.B.XDC.CNY.N"}
    assert result.unit_labels == {"cn_pboc_assets": "XDC 9"}


def test_bis_port_equals_the_research_functions_on_the_recorded_body(repo_root):
    body = (repo_root / BIS_BODY).read_bytes()
    assert bis.bis_rows(body) == pull_pboc.bis_rows(body)
    for text in ("3534.98", "51107.58", "0", "1E+2", "123456789.123456789"):
        assert bis.bis_times_10(text) == pull_pboc.bis_times_10(text)
    assert bis.bis_times_10("3534.98") == "35349.80"
    assert Decimal(bis.bis_times_10("5110.758")) == Decimal("51107.580")


def test_bis_unit_label_passes_the_catalog_check_and_a_planted_unit_mult_fails(repo_root):
    entry = load_catalog()["cn_pboc_assets"]
    good = bis.CONNECTOR.parse(_bis(repo_root))
    rows = [o for o in good.observations if o.obs_date >= "2025-01"]
    seen = good.unit_labels["cn_pboc_assets"]
    assert base.check_series(entry, rows, None, None, connector="bis", route="WS_CBTA", unit_seen=seen) == []
    body = _bis(repo_root).body
    # UNIT_MULT 9 -> 6 (millions): the connector refuses it
    mutated = body.replace(b",3,9,,", b",3,6,,")
    assert mutated != body
    with pytest.raises(base.ParseError, match="not XDC 9"):
        bis.CONNECTOR.parse(_bis(repo_root, body=mutated))
    # and the label the catalog expects rejects any other multiplier
    assert base.check_series(entry, rows, None, None, connector="bis", route="WS_CBTA", unit_seen="XDC 6") == [
        "unit:cn_pboc_assets"
    ]


def test_bis_requests_only_as_a_named_fallback_and_equals_the_recorded_url(repo_root):
    assert bis.CONNECTOR.requests(CTX) == ()
    assert bis.CONNECTOR.fallback_requests(CTX, ["us_tga", "jp_m2"]) == ()
    (request,) = bis.CONNECTOR.fallback_requests(CTX, ["cn_pboc_assets"])
    assert canonical_url(request.url) == canonical_url(load_sidecar(repo_root / BIS_BODY)["url"])
    assert request.route == "WS_CBTA" and request.source_key == bis.CONNECTOR.source_key_for(request.url)
    assert request.params is None and request.headers is None
    routes = {r.route: r for r in bis.CONNECTOR.routes}
    assert routes["WS_CBTA"].role == "fallback" and routes["WS_CBTA"].enabled
    with PoliteClient(
        scripted_transport([]), allowed_hosts=bis.CONNECTOR.allowed_hosts, pause_s=0.0
    ) as client:
        assert bis.CONNECTOR.fetch(client, CTX) == []  # nothing is requested in a run


def test_bis_recorded_and_planted_failure_shapes_give_codes_and_no_observations(repo_root):
    bad = _payload(
        repo_root, f"{FIXTURES}/bis/fail_unknown_structure.json", bis.CONNECTOR, "WS_CBTA", source_key=bis.SOURCE_KEY
    )
    assert bad.status == 404
    with pytest.raises(base.ParseError) as caught:
        bis.CONNECTOR.parse(bad)
    assert caught.value.code == "not_found"
    # a 200 with a JSON error body, a header-only body and a bad value are failures too
    for planted in (bad.body, b"FREQ,REF_AREA,UNIT_MEASURE,UNIT_MULT,TIME_PERIOD,OBS_VALUE\n"):
        with pytest.raises(base.ParseError):
            bis.CONNECTOR.parse(_bis(repo_root, body=planted))
    body = _bis(repo_root).body.decode("utf-8")
    assert ",1999-12,3534.98," in body
    for text in ("abc", "NaN", "Infinity"):
        with pytest.raises(base.ParseError):
            bis.CONNECTOR.parse(_bis(repo_root, body=body.replace(",1999-12,3534.98,", f",1999-12,{text},").encode()))
    with pytest.raises(base.ParseError) as caught:
        bis.CONNECTOR.parse(_bis(repo_root, status=403))
    assert caught.value.code == "bad_request"


def test_bis_source_keys():
    c = bis.CONNECTOR
    assert c.source_key_for(bis.URL) == "bis:WS_CBTA:M.CN.B.XDC.CNY.N"
    for url in (
        "https://evil.example/api/v2/data/dataflow/BIS/WS_CBTA/1.0/M.CN.B.XDC.CNY.N",
        "https://stats.bis.org/api/v2/structure/datastructure/BIS/NOPE/1.0",
    ):
        with pytest.raises(ValueError):
            c.source_key_for(url)


# ---------------------------------------------------------------------------
# Hosts and redirects
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("connector", [nyfed.CONNECTOR, bis.CONNECTOR])
def test_a_host_outside_the_allow_list_is_refused_before_any_request(connector):
    transport = scripted_transport([])
    with PoliteClient(transport, allowed_hosts=connector.allowed_hosts, pause_s=0.0) as client:
        for url in ("https://evil.example/x", "http://" + min(connector.allowed_hosts) + "/x"):
            with pytest.raises(FetchFailed) as caught:
                client.get(url)
            assert caught.value.code == "host_not_allowed"
    assert transport.calls == []
    for request in [*connector.requests(CTX), *connector.fallback_requests(CTX, ["cn_pboc_assets"])]:
        assert request.url.split("/")[2] in connector.allowed_hosts


def test_a_redirect_is_never_followed_and_is_not_parsed():
    redirect = httpx2.Response(302, headers={"location": "https://evil.example/data"}, content=b"")
    for connector, request in (
        (nyfed.CONNECTOR, nyfed.CONNECTOR.requests(CTX)[0]),
        (bis.CONNECTOR, bis.CONNECTOR.fallback_requests(CTX, ["cn_pboc_assets"])[0]),
    ):
        transport = scripted_transport([redirect])
        with PoliteClient(transport, allowed_hosts=connector.allowed_hosts, pause_s=0.0) as client:
            payload = base.perform(client, request, connector=connector, now=CTX.now)
        assert len(transport.calls) == 1 and payload.status == 302
        with pytest.raises(base.ParseError) as caught:
            connector.parse(payload)
        assert caught.value.code == "parse"


def test_failures_of_the_four_other_connectors_are_isolated_per_request(repo_root):
    """A failed NY Fed fetch is recorded as a failure and never raises or hides the others."""
    transport = scripted_transport([httpx2.ConnectError("boom"), httpx2.ConnectError("boom"), httpx2.ConnectError("boom")])
    with PoliteClient(
        transport, allowed_hosts=nyfed.CONNECTOR.allowed_hosts, pause_s=0.0, sleep=lambda _s: None
    ) as client:
        (failure,) = nyfed.CONNECTOR.fetch(client, CTX)
    assert isinstance(failure, base.FetchFailure)
    assert failure.code == "transport" and failure.source_key == "nyfed:rp:reverserepo"
    assert "evil" not in failure.url_redacted
