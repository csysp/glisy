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
