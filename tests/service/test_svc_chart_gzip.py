"""Transport compression of the chart page (quick task 261213-tnc, RA-3, K195).

``GET /`` is sent gzip-compressed to a client whose ``Accept-Encoding`` offers gzip, and nothing else is.
Everything runs offline through Starlette's ``TestClient``. The expected page is always produced by a
direct call of ``chart.page_html`` with a pinned nonce, never read back from the route, so the identity
body and the decompressed body are compared with an independent build. The raw (still encoded) body is
read with ``client.stream`` because the client decodes ``response.content`` by default.
"""

from __future__ import annotations

import gzip
import re
import types
from pathlib import Path

import pytest
from svc_stores import METHODOLOGY, context
from svc_support import FakeClock
from svc_surfaces import rest_client
from svc_worlds import combined_world, world_copy

from gli import api, chart, disclaimer
from gli.api import build_app
from gli.config import load_settings
from gli.context import view
from gli.operations import Ops

HOSTS = ("127.0.0.1:*",)
NONCE = "FIXEDNONCE0123456789ab"
GZIP_MAGIC = b"\x1f\x8b"
SAME_HEADERS = ("content-security-policy", "x-content-type-options", "referrer-policy", "cache-control", "content-type")


@pytest.fixture(scope="module")
def world(tmp_path_factory, repo_root):
    return combined_world(tmp_path_factory, repo_root)


@pytest.fixture
def db(world, tmp_path):
    return world_copy(world, tmp_path / "gli.db")


@pytest.fixture
def fixed_nonce(monkeypatch):
    """Every response of ``gli.api`` draws ``NONCE`` (the module's ``secrets`` name is replaced)."""
    monkeypatch.setattr(api, "secrets", types.SimpleNamespace(token_urlsafe=lambda _n: NONCE))


@pytest.fixture
def compress_calls(monkeypatch) -> list[int]:
    """A spy on ``gzip.compress``: the input length of each call, delegating to the real function."""
    calls: list[int] = []
    real = gzip.compress

    def spy(data, *args, **kwargs):
        calls.append(len(data))
        return real(data, *args, **kwargs)

    monkeypatch.setattr(gzip, "compress", spy)
    return calls


def make_ops(db: Path, repo_root: Path, *, operations=None) -> Ops:
    settings = load_settings({}, db=db, methodology=Path(repo_root) / METHODOLOGY)
    return Ops(settings, context(FakeClock()), operations=operations)


def make_app(db: Path, repo_root: Path, **kwargs):
    return build_app(make_ops(db, repo_root, **kwargs), allowed_hosts=HOSTS)


def fetch(client, path: str, accept_encoding: str | None):
    """One raw request: ``(status, headers, undecoded body bytes)``; ``None`` sends no Accept-Encoding."""
    client.headers.pop("accept-encoding", None)
    headers = {} if accept_encoding is None else {"Accept-Encoding": accept_encoding}
    with client.stream("GET", path, headers=headers) as response:
        raw = b"".join(response.iter_raw())
        return response.status_code, response.headers, raw


def expected_page(db: Path, repo_root: Path, nonce: str = NONCE) -> bytes:
    """The page bytes built by a direct call, as the store and the operations give them."""
    ops = make_ops(db, repo_root)
    methodology = ops.call("methodology", {})
    return chart.page_html(
        history=ops.call("history", {}),
        status=ops.call("status", {}),
        edges=methodology.band_edges,
        names=methodology.band_names,
        standing_line=disclaimer.STANDING_LINE,
        nonce=nonce,
        context=view.page_series(ops.settings),
    ).encode("utf-8")


# -- the tracer: GET / in both codings ----------------------------------------------------------------------


def test_a_gzip_client_gets_a_compressed_page_whose_bytes_are_the_page(db, repo_root, fixed_nonce):
    expected = expected_page(db, repo_root)
    with rest_client(make_app(db, repo_root)) as client:
        status, headers, raw = fetch(client, "/", "gzip")
    assert status == 200
    assert headers["content-encoding"] == "gzip"
    assert headers["vary"] == "Accept-Encoding"
    assert headers["content-length"] == str(len(raw))
    assert raw[:2] == GZIP_MAGIC
    assert gzip.decompress(raw) == expected
    assert headers["content-type"].startswith("text/html")
    assert headers["content-security-policy"] == chart.page_csp(NONCE)
    assert headers["cache-control"] == "no-store"
    assert headers["x-content-type-options"] == "nosniff"
    assert headers["referrer-policy"] == "no-referrer"


@pytest.mark.parametrize(
    "accept_encoding",
    [None, "", "identity", "deflate, br", "gzip;q=0", "gzip;q=0.0", "gzip ; q=0", "*", "x-gzip", "gzip;q=abc"],
)
def test_a_client_without_gzip_gets_the_uncompressed_page_byte_for_byte(db, repo_root, fixed_nonce, accept_encoding):
    expected = expected_page(db, repo_root)
    with rest_client(make_app(db, repo_root)) as client:
        status, headers, raw = fetch(client, "/", accept_encoding)
    assert status == 200
    assert raw == expected
    assert "content-encoding" not in headers
    assert headers["content-length"] == str(len(raw))
    assert headers["vary"] == "Accept-Encoding"
    assert headers["content-security-policy"] == chart.page_csp(NONCE)


@pytest.mark.parametrize(
    "accept_encoding",
    ["gzip", "GZIP", " gzip ", "gzip, deflate", "deflate, gzip;q=1.0, br", "gzip; q=0.5", "br;q=1.0, gzip;q=0.1"],
)
def test_every_form_that_offers_gzip_gets_the_compressed_page(db, repo_root, fixed_nonce, accept_encoding):
    expected = expected_page(db, repo_root)
    with rest_client(make_app(db, repo_root)) as client:
        status, headers, raw = fetch(client, "/", accept_encoding)
    assert status == 200
    assert headers["content-encoding"] == "gzip"
    assert headers["vary"] == "Accept-Encoding"
    assert gzip.decompress(raw) == expected


def test_accepts_gzip_reads_the_header_value_by_token_and_quality():
    refused = [
        None, "", "identity", "x-gzip", "gzipx", "xgzip", "*", "br, zstd", "gzip;q=0", "gzip;q=0.0", "gzip;q=-1",
        "gzip;q=abc", "gzip;q=nan", "gzip;q=1.5", "gzip;q=0.0005", "gzip;level=1", "gzip;q=0.5;x=1", "gzip;q=0, gzip",
    ]  # fmt: skip
    offered = [
        "gzip", "GZIP", " gzip ", "deflate,gzip", "gzip;q=1", "gzip;q=1.000", "gzip;q=0.001", "GZIP;Q=0.5",
        "br;q=1.0, gzip;q=0.1",
    ]  # fmt: skip
    assert [value for value in refused if api._accepts_gzip(value)] == []
    assert [value for value in offered if not api._accepts_gzip(value)] == []


def test_the_headers_of_both_encodings_are_the_same_but_the_encoding_and_the_length(db, repo_root, fixed_nonce):
    with rest_client(make_app(db, repo_root)) as client:
        _s1, packed, _r1 = fetch(client, "/", "gzip")
        _s2, plain, _r2 = fetch(client, "/", None)
    for name in SAME_HEADERS:
        assert packed[name] == plain[name], name
    names_packed = {name.lower() for name in packed}
    names_plain = {name.lower() for name in plain}
    assert names_packed - names_plain == {"content-encoding"}
    assert names_plain - names_packed == set()
    assert packed["vary"] == plain["vary"] == "Accept-Encoding"
    assert packed["content-length"] != plain["content-length"]


def test_one_nonce_gives_one_compressed_body_and_a_fresh_nonce_a_fresh_one(db, repo_root, monkeypatch):
    seen = []
    with rest_client(make_app(db, repo_root)) as client:  # one lifespan: the MCP session manager runs once
        with monkeypatch.context() as fixed:
            fixed.setattr(api, "secrets", types.SimpleNamespace(token_urlsafe=lambda _n: NONCE))
            _s, _h, first = fetch(client, "/", "gzip")
            _s, _h, second = fetch(client, "/", "gzip")
        for _ in range(2):  # the real ``secrets`` again
            status, headers, raw = fetch(client, "/", "gzip")
            assert status == 200
            text = gzip.decompress(raw).decode("utf-8")
            (header_nonce,) = re.findall(r"script-src 'nonce-([^']+)'", headers["content-security-policy"])
            assert re.findall(r'<script nonce="([^"]*)"', text) == [header_nonce]
            assert headers["cache-control"] == "no-store"
            seen.append((header_nonce, raw))
    assert first == second
    assert first[4:8] == b"\x00\x00\x00\x00"  # the gzip header clock field is zero
    assert seen[0][0] != seen[1][0]
    assert seen[0][1] != seen[1][1]
