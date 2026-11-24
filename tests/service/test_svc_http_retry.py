"""PoliteClient behaviour (RD-2, RO-3, D-08), entirely offline.

The 429 and 5xx shapes below are synthetic by necessity: a publisher is never provoked into
rate-limiting or failing on purpose, so every retry shape is scripted through a mock
transport. All time goes through a FakeClock, so no test sleeps in real time, and the
conftest socket guard keeps every test off the network.
"""

from __future__ import annotations

import hashlib
import logging

import httpx2
import pytest

from gli.httpclient import (
    BACKOFF_S,
    MAX_BYTES,
    MAX_WAIT_S,
    FetchFailed,
    PoliteClient,
    Response,
)
from gli.redact import Secret
from svc_support import FakeClock, FixtureTransport, load_sidecar, raising, scripted_transport

FRED = "fred.stlouisfed.org"
URL = f"https://{FRED}/graph/fredgraph.csv"
WALCL = "tests/fixtures_history/fred/fredgraph_walcl.csv"
LOGGERS = ("httpx2", "httpcore2", "httpx", "httpcore")


def make(transport, clock=None, **kwargs):
    clock = clock or FakeClock()
    kwargs.setdefault("allowed_hosts", {FRED})
    client = PoliteClient(
        transport,
        sleep=clock.sleep,
        monotonic=clock.monotonic,
        now=clock.now,
        **kwargs,
    )
    return client, clock


def ok(content=b"a,b\n1,2\n", status=200, headers=None):
    return httpx2.Response(status, content=content, headers=headers or {})


# -- tracer: a keyed GET through the one client, offline -------------------------


def test_keyed_get_over_fixture_transport(repo_root, sentinel_key, caplog):
    body_path = repo_root / WALCL
    sidecar = load_sidecar(body_path)
    transport = FixtureTransport.from_files([body_path])
    client, clock = make(transport)
    for name in LOGGERS:
        logging.getLogger(name).setLevel(logging.DEBUG)  # try to defeat the WARNING pin
    caplog.set_level(logging.DEBUG)

    with client:
        response = client.get(URL, params={"id": "WALCL", "api_key": Secret(sentinel_key)})

    assert isinstance(response, Response)
    assert response.status == 200
    assert hashlib.sha256(response.body).hexdigest() == sidecar["sha256"]
    assert response.url_redacted == sidecar["url"]
    assert sentinel_key not in response.url_redacted
    assert response.fetched_at == clock.now()
    assert transport.requests == [("GET", sidecar["url"])]
    assert transport.misses == []
    assert clock.sleeps == []  # a first request to a host does not wait
    assert sentinel_key not in caplog.text
    assert sentinel_key not in repr(response)
    for record in caplog.records:
        assert sentinel_key not in record.getMessage()


def test_no_redirect_follow_and_no_status_raising_in_source(repo_root):
    source = (repo_root / "src/gli/httpclient.py").read_text(encoding="utf-8")
    assert "follow_redirects=False" in source
    assert "raise_for_status" not in source.replace("``raise_for_status``", "")


# -- retry, backoff, Retry-After -------------------------------------------------


def test_retry_after_seconds_is_honoured():
    transport = scripted_transport([ok(status=429, headers={"Retry-After": "3"}), ok()])
    client, clock = make(transport)
    assert client.get(URL).status == 200
    assert clock.sleeps == [3.0]
    assert len(transport.calls) == 2


def test_retry_after_is_capped():
    transport = scripted_transport([ok(status=429, headers={"Retry-After": "120"}), ok()])
    client, clock = make(transport)
    client.get(URL)
    assert clock.sleeps == [MAX_WAIT_S] == [60.0]


def test_non_numeric_retry_after_falls_back_to_backoff():
    date = "Wed, 21 Oct 2026 07:28:00 GMT"
    transport = scripted_transport([ok(status=429, headers={"Retry-After": date}), ok()])
    client, clock = make(transport)
    client.get(URL)
    assert clock.sleeps == [2.0]


def test_503_503_200_backs_off_two_then_four():
    transport = scripted_transport([ok(status=503), ok(status=503), ok()])
    client, clock = make(transport)
    assert client.get(URL).status == 200
    assert clock.sleeps == list(BACKOFF_S) == [2.0, 4.0]


def test_500_three_times_returns_the_500_after_exactly_three_requests():
    transport = scripted_transport([ok(status=500), ok(status=500), ok(status=500), ok()])
    client, clock = make(transport)
    response = client.get(URL)
    assert response.status == 500
    assert len(transport.calls) == 3  # the scripted fourth answer is never requested
    assert clock.sleeps == [2.0, 4.0]


def test_404_is_returned_without_retry():
    transport = scripted_transport([ok(status=404, content=b"gone")])
    client, clock = make(transport)
    response = client.get(URL)
    assert (response.status, response.body) == (404, b"gone")
    assert clock.sleeps == []


def test_timeout_three_times_raises_timeout_with_no_chain(sentinel_key):
    steps = [raising(httpx2.ReadTimeout), raising(httpx2.ReadTimeout), raising(httpx2.ReadTimeout)]
    transport = scripted_transport(steps)
    client, clock = make(transport)
    with pytest.raises(FetchFailed) as info:
        client.get(URL, params={"id": "WALCL", "api_key": Secret(sentinel_key)})
    exc = info.value
    assert exc.code == "timeout"
    assert len(transport.calls) == 3
    assert exc.__cause__ is None
    assert exc.__suppress_context__ is True
    assert exc.__context__ is None
    assert sentinel_key not in str(exc) and sentinel_key not in repr(exc)
    assert str(exc) == f"timeout: {URL}?id=WALCL"
    # the transport really did receive the key in the query
    assert sentinel_key in str(transport.calls[0].url)


def test_connect_error_then_success_retries_once():
    transport = scripted_transport([raising(httpx2.ConnectError), ok()])
    client, clock = make(transport)
    assert client.get(URL).status == 200
    assert len(transport.calls) == 2
    assert clock.sleeps == [2.0]


def test_transport_error_three_times_raises_transport():
    transport = scripted_transport([raising(httpx2.ConnectError)] * 3)
    client, _ = make(transport)
    with pytest.raises(FetchFailed) as info:
        client.get(URL)
    assert info.value.code == "transport"
    assert len(transport.calls) == 3


# -- allow-list, scheme, userinfo, port, redirects -------------------------------


@pytest.mark.parametrize(
    "url",
    [
        "https://evil.example.org/graph/fredgraph.csv",
        f"http://{FRED}/graph/fredgraph.csv",
        f"https://user:pw@{FRED}/graph/fredgraph.csv",
        f"https://{FRED}:8443/graph/fredgraph.csv",
        f"https://{FRED}.evil.example.org/x",
    ],
)
def test_refused_urls_make_no_request(url):
    transport = scripted_transport([ok()])
    client, clock = make(transport)
    with pytest.raises(FetchFailed) as info:
        client.get(url)
    assert info.value.code == "host_not_allowed"
    assert transport.calls == []
    assert "pw" not in str(info.value)


def test_redirect_is_returned_not_followed():
    redirect = ok(status=302, headers={"Location": "https://evil.example.org/x"}, content=b"")
    transport = scripted_transport([redirect, ok(content=b"never fetched")])
    client, _ = make(transport)
    response = client.get(URL)
    assert response.status == 302
    assert response.headers["location"] == "https://evil.example.org/x"
    assert len(transport.calls) == 1


# -- body cap --------------------------------------------------------------------


def test_body_over_the_cap_raises_too_large():
    transport = scripted_transport([ok(content=b"x" * 11)])
    client, _ = make(transport, max_bytes=10)
    with pytest.raises(FetchFailed) as info:
        client.get(URL)
    assert info.value.code == "too_large"


def test_body_at_the_cap_is_accepted_and_default_cap_is_five_million():
    transport = scripted_transport([ok(content=b"x" * 10)])
    client, _ = make(transport, max_bytes=10)
    assert len(client.get(URL).body) == 10
    assert MAX_BYTES == 5_000_000


# -- politeness ------------------------------------------------------------------


def test_second_get_to_the_same_host_waits_the_pause():
    transport = scripted_transport([ok(), ok()])
    client, clock = make(transport)
    client.get(URL)
    client.get(URL)
    assert clock.sleeps == [2.0]


def test_pause_is_measured_on_the_clock_not_assumed():
    transport = scripted_transport([ok(), ok()])
    client, clock = make(transport)
    client.get(URL)
    clock.advance(seconds=1.5)
    client.get(URL)
    assert clock.sleeps == [0.5]


def test_different_hosts_do_not_wait():
    transport = scripted_transport([ok(), ok()])
    client, clock = make(transport, allowed_hosts={FRED, "data-api.ecb.europa.eu"})
    client.get(URL)
    client.get("https://data-api.ecb.europa.eu/service/data/X")
    assert clock.sleeps == []


def test_user_agent_is_generic():
    seen = []

    def step(request):
        seen.append(request.headers["user-agent"])
        return ok()

    client, _ = make(scripted_transport([step]))
    client.get(URL)
    assert seen == ["gli-service/0.1 (private, non-commercial)"]
