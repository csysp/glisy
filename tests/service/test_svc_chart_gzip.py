"""Transport compression of the chart page (quick task 261213-tnc, RA-3, K195).

``GET /`` is sent gzip-compressed to a client whose ``Accept-Encoding`` offers gzip, and nothing else is.
Everything runs offline through Starlette's ``TestClient``. The expected page is always produced by a
direct call of ``chart.page_html`` with a pinned nonce, never read back from the route, so the identity
body and the decompressed body are compared with an independent build. The raw (still encoded) body is
read with ``client.stream`` because the client decodes ``response.content`` by default.
"""

from __future__ import annotations

import asyncio
import gzip
import json
import re
import types
import zlib
from pathlib import Path

import pytest
from svc_stores import METHODOLOGY, context
from svc_support import FakeClock
from svc_surfaces import BASE_URL, rest_call, rest_client
from svc_worlds import combined_world, world_copy

from gli import api, chart, disclaimer
from gli.api import build_app
from gli.config import load_settings
from gli.context import view
from gli.operations import OPERATIONS, Operation, Ops

HOSTS = ("127.0.0.1:*",)
NONCE = "FIXEDNONCE0123456789ab"
GZIP_MAGIC = b"\x1f\x8b"
PROTOCOLS = ("2025-11-25", "2026-07-28")
# K197 (quick task 261214-jn1): the page holds the Max chart and the controls and every other window is fetched, so the
# 154-month five-series page is about 30.9 KB plain and 8.5 KB gzipped (it was about 1.95 MB and 63.6 KB with the
# ceilings 2,000,000 and 80,000 that stood here). Chosen with about 19 per cent headroom: a regression guard on a fixed
# synthetic history, not a limit; nothing is raised without the owner. K207 (quick task 261215-p2u): raised for the
# History card (about 39.1 KB plain and 10.8 KB gzipped now), for the owner to confirm; they were 10_500 and 38_000.
COMPRESSED_CEILING = 11_500
# Restates the budget of tests/service/test_svc_chart_shift.py and test_svc_chart_lazy.py: the uncompressed page.
UNCOMPRESSED_CEILING = 40_500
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
    """A spy on both compressors a response can reach, delegating to the real ones.

    ``gzip.compress`` (the page of a request the cache cannot serve) records the input length; ``zlib.compressobj``
    (the cached page deflates its parts and its two stamped strings, K196) records -1 for each compressor made.
    """
    calls: list[int] = []
    real_whole, real_part = gzip.compress, zlib.compressobj

    def whole(data, *args, **kwargs):
        calls.append(len(data))
        return real_whole(data, *args, **kwargs)

    def part(*args, **kwargs):
        calls.append(-1)
        return real_part(*args, **kwargs)

    monkeypatch.setattr(gzip, "compress", whole)
    monkeypatch.setattr(zlib, "compressobj", part)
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


def expected_page(db: Path, repo_root: Path, nonce: str = NONCE, *, operations=None) -> bytes:
    """The page bytes built by a direct call, as the store and the operations give them."""
    ops = make_ops(db, repo_root, operations=operations)
    methodology = ops.call("methodology", {})
    return chart.page_html(
        history=ops.call("history", {}),
        status=ops.call("status", {}),
        edges=methodology.band_edges,
        names=methodology.band_names,
        standing_line=disclaimer.STANDING_LINE,
        nonce=nonce,
        context=view.page_series(ops.settings),
        latest=ops.call("latest", {}),
        clip=methodology.clip,
        window_months=methodology.window_months,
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


# -- only the page is compressed -----------------------------------------------------------------------------


def test_nothing_but_the_page_and_the_window_route_go_through_the_compressor(db, repo_root, compress_calls):
    paths = ["/healthz", "/v1/latest", "/v1/history", "/v1/freshness", "/v1/methodology", "/openapi.json", "/v1/nope"]
    with rest_client(make_app(db, repo_root)) as client:
        print_id = make_ops(db, repo_root).call("history", {}).points[-1].print_id
        paths.append(f"/v1/prints/{print_id}/chart.svg")
        for path in paths:
            status, headers, raw = fetch(client, path, "gzip")
            assert status in (200, 404), path
            assert "content-encoding" not in headers and "vary" not in headers, path
            assert raw[:2] != GZIP_MAGIC, path
        assert compress_calls == []
        fetch(client, "/", "identity")  # builds the cached page, which deflates its parts for a client that offers gzip
        assert compress_calls
        compress_calls.clear()
        fetch(client, "/", "identity")
        assert compress_calls == []  # a hit in the identity coding never compresses
        fetch(client, "/", "gzip")
        assert compress_calls == [-1, -1]  # a hit in gzip deflates the two stamped strings (nonce, clock), nothing else
    # the one other route that compresses (K197): a window of a history long enough to offer one
    window = f"{chart.WINDOW_PATH}?span=1y"
    with rest_client(make_app(db, repo_root, operations=long_history_operations(30))) as client:
        compress_calls.clear()
        status, headers, plain = fetch(client, window, "identity")
        assert status == 200 and "content-encoding" not in headers and compress_calls == []
        status, headers, packed = fetch(client, window, "gzip")
        assert status == 200 and headers["content-encoding"] == "gzip"
        assert compress_calls == [len(plain)] and gzip.decompress(packed) == plain


def test_the_middleware_stack_has_no_compressor(db, repo_root):
    app = make_app(db, repo_root)
    assert app.user_middleware
    for entry in app.user_middleware:
        name = f"{entry.cls.__module__}.{entry.cls.__name__}".lower()
        assert "gzip" not in name and "compress" not in name, name


async def _post_mcp(app, protocol: str, body: bytes, accept_encoding: str):
    import httpx2

    headers = {
        "Host": "127.0.0.1:8080",
        "Content-Type": "application/json",
        "Accept": "application/json, text/event-stream",
        "Accept-Encoding": accept_encoding,
        "MCP-Protocol-Version": protocol,
    }
    if protocol != PROTOCOLS[0]:
        headers["Mcp-Method"] = "tools/list"  # the 2026 era names the method in a header too
    client = httpx2.AsyncClient(transport=httpx2.ASGITransport(app=app), base_url=BASE_URL)
    async with app.router.lifespan_context(app), client as http:
        response = await http.post("/mcp", content=body, headers=headers)
        return response.status_code, response.headers, response.content


def initialize_body(protocol: str) -> bytes:
    if protocol == PROTOCOLS[0]:
        message = {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "initialize",
            "params": {
                "protocolVersion": protocol,
                "capabilities": {},
                "clientInfo": {"name": "probe", "version": "0"},
            },
        }
    else:
        meta = {"io.modelcontextprotocol/protocolVersion": protocol, "io.modelcontextprotocol/clientCapabilities": {}}
        message = {"jsonrpc": "2.0", "id": 1, "method": "tools/list", "params": {"_meta": meta}}
    return json.dumps(message).encode()


@pytest.mark.parametrize("protocol", PROTOCOLS)
def test_the_mcp_mount_answers_the_same_bytes_with_and_without_gzip_in_the_request(
    db, repo_root, compress_calls, protocol
):
    body = initialize_body(protocol)
    replies = [
        asyncio.run(_post_mcp(make_app(db, repo_root), protocol, body, accept_encoding))
        for accept_encoding in ("identity", "gzip")
    ]
    for status, headers, content in replies:
        assert status == 200
        assert len(content) > 100
        assert "content-encoding" not in headers and "vary" not in headers
    assert replies[0][2] == replies[1][2]
    assert compress_calls == []


async def _open_event_stream(app) -> dict:
    """GET /mcp as an event stream, run as a raw ASGI call; returns the ``http.response.start`` message."""
    scope = {
        "type": "http",
        "asgi": {"version": "3.0"},
        "http_version": "1.1",
        "method": "GET",
        "scheme": "http",
        "path": "/mcp",
        "raw_path": b"/mcp",
        "query_string": b"",
        "root_path": "",
        "headers": [
            (b"host", b"127.0.0.1:8080"),
            (b"accept", b"text/event-stream"),
            (b"accept-encoding", b"gzip"),
            (b"mcp-protocol-version", PROTOCOLS[0].encode()),
        ],
        "client": ("127.0.0.1", 50000),
        "server": ("127.0.0.1", 8080),
    }
    stop = asyncio.Event()
    sent: list[dict] = []

    async def receive():
        await stop.wait()
        return {"type": "http.disconnect"}

    async def send(message):
        sent.append(message)

    async with app.router.lifespan_context(app):
        task = asyncio.ensure_future(app(scope, receive, send))
        await asyncio.sleep(0.3)
        stop.set()
        await asyncio.wait_for(task, timeout=10)
    starts = [m for m in sent if m["type"] == "http.response.start"]
    assert starts
    return starts[0]


def test_the_mcp_event_stream_is_not_compressed_either(db, repo_root, compress_calls):
    start = asyncio.run(_open_event_stream(make_app(db, repo_root)))
    headers = {k.decode().lower(): v.decode() for k, v in start["headers"]}
    assert start["status"] == 200
    assert headers["content-type"].startswith("text/event-stream")
    assert "content-encoding" not in headers and "vary" not in headers
    assert compress_calls == []


# -- the size ------------------------------------------------------------------------------------------------


def months_from(count: int, year: int = 2014, month: int = 1) -> list[str]:
    out = []
    for i in range(count):
        total = year * 12 + (month - 1) + i
        out.append(f"{total // 12}-{total % 12 + 1:02d}")
    return out


def ramp(periods, *, base=100.0, step=1.0, key=None):
    key = key or list(chart.CONTEXT_TEXT)[0]
    points = tuple(view.MonthlyPoint(period, f"{period}-28", base + step * i) for i, period in enumerate(periods))
    return view.MonthlySeries(key, "label", "basis", "citation", None, points)


def five_series() -> list:
    """The five ramps of the budget measure, in ``chart.CONTEXT_TEXT`` order (K185 item 2, K187)."""
    keys = list(chart.CONTEXT_TEXT)
    assert len(keys) == 5
    return [
        ramp(months_from(120, 2016, 12), base=100.0, step=3.0, key=keys[0]),
        ramp(months_from(156, 2013, 12), base=50.0, step=1.5, key=keys[1]),
        ramp(months_from(114, 2017, 6), base=70.0, step=1.0, key=keys[2]),
        ramp(months_from(156, 2013, 12), base=100.0, step=0.8, key=keys[3]),
        ramp(months_from(156, 2013, 12), base=60.0, step=0.5, key=keys[4]),
    ]


def synthetic_points(history, count: int) -> list:
    """``count`` official months from 2014-01: back-test finals, then two live points."""
    out = []
    for i in range(count):
        score = float((i * 7) % 101)
        live = i >= count - 2
        out.append(
            history.points[0].model_copy(
                update={
                    "print_id": i + 1,
                    "ref_period": f"{2014 + i // 12}-{i % 12 + 1:02d}",
                    "score": score,
                    "display": f"{score:.1f}",
                    "origin": "live" if live else "backfill",
                    "backtest": not live,
                    "kind": "final",
                }
            )
        )
    return out


def long_history_operations(count: int) -> tuple[Operation, ...]:
    """The registry with ``history`` returning ``count`` synthetic official months."""
    ops_list = []
    for op in OPERATIONS:
        if op.name != "history":
            ops_list.append(op)
            continue

        def handler(ops, req, _real=op.handler):
            history = _real(ops, req)
            return history.model_copy(update={"points": synthetic_points(history, count), "count": count})

        ops_list.append(Operation(**{**op.__dict__, "handler": handler}))
    return tuple(ops_list)


def test_the_compressed_page_of_154_months_with_five_series_stays_under_its_ceiling(
    db, repo_root, fixed_nonce, monkeypatch
):
    monkeypatch.setattr(view, "page_series", lambda _settings: five_series())
    operations = long_history_operations(154)
    expected = expected_page(db, repo_root, operations=operations)
    with rest_client(make_app(db, repo_root, operations=operations)) as client:
        _s, _h, plain = fetch(client, "/", None)
        status, headers, packed = fetch(client, "/", "gzip")
    assert status == 200
    assert plain == expected
    assert len(plain) < UNCOMPRESSED_CEILING
    page_text = plain.decode("utf-8")
    assert page_text.count('<div class="span win"') == 0  # K197: the 142 + 8 windows are fetched, not held
    assert page_text.count('<div class="span"') == 1 and page_text.count('<div id="windows"></div>') == 1
    assert headers["content-encoding"] == "gzip"
    assert headers["content-length"] == str(len(packed))
    assert len(packed) < COMPRESSED_CEILING
    assert gzip.decompress(packed) == plain
    print(f"page bytes {len(plain)}, gzipped bytes {len(packed)}, ratio {len(plain) / len(packed):.1f}")


def test_the_openapi_document_says_nothing_about_encodings_and_lists_no_asset_route(db, repo_root):
    with rest_client(make_app(db, repo_root)) as client:
        status, openapi, _headers = rest_call(client, "GET", "/openapi.json")
    assert status == 200
    assert set(openapi["paths"]) == {op.path for op in OPERATIONS}
    text = json.dumps(openapi).lower()
    for word in ("gzip", "accept-encoding", "content-encoding"):
        assert word not in text, word
    for hidden in ("/", "/healthz", "/v1/prints/{print_id}/chart.svg", chart.WINDOW_PATH):
        assert hidden not in openapi["paths"]
