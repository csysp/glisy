"""Request bounds on REST and MCP (plan 05-09, D11, D-06, T-5-30 to T-5-33).

One Host allow-list guards every path: a foreign Host answers 421 on REST and on ``/mcp`` in both
protocol eras, the loopback hosts always pass (the container healthcheck), REST bodies are capped at
16 KiB and MCP bodies at 64 KiB, a token in the query string is refused, every REST response carries the
security headers, and no error body holds a store path, SQL, a traceback or an offending value. All
requests are in process through ASGI transports (RQ-1).
"""

from __future__ import annotations

import asyncio
import datetime as dt
import json
from pathlib import Path

import pytest
from svc_stores import METHODOLOGY, context
from svc_support import FakeClock
from svc_surfaces import BASE_URL, rest_client
from svc_worlds import combined_world, world_copy

from gli import auth, disclaimer
from gli.api import MAX_REST_BODY_BYTES, build_app
from gli.config import load_settings
from gli.errors import MESSAGES
from gli.operations import Ops

AT = dt.datetime(2026, 12, 9, 12, 0, 0, tzinfo=dt.UTC)
TAILNET = "gli.example.ts.net"
HOSTS = (TAILNET, "127.0.0.1:*")
HOSTILE = "HOSTILE-9f3a-<script>alert(1)</script>"
TOKEN_STEM = "Qm7vXc2D"
PROTOCOLS = ("2025-11-25", "2026-07-28")
MCP_LIMIT = 65536


def run_token() -> str:
    return "".join([TOKEN_STEM] * 8)


def bearer() -> dict[str, str]:
    return {"Authorization": f"Bearer {run_token()}"}


def error_body(code: str, fields=()) -> dict:
    return {"code": code, "message": MESSAGES[code], "fields": list(fields), "disclaimer": disclaimer.STANDING_LINE}


@pytest.fixture(scope="module")
def world(tmp_path_factory, repo_root):
    return combined_world(tmp_path_factory, repo_root)


@pytest.fixture
def db(world, tmp_path):
    return world_copy(world, tmp_path / "gli.db")


def make_app(db: Path, repo_root: Path, *, hosts=HOSTS):
    env = {"GLI_RUN_TOKEN": run_token()}
    settings = load_settings(env, db=db, methodology=Path(repo_root) / METHODOLOGY)
    return build_app(Ops(settings, context(FakeClock(AT))), allowed_hosts=hosts)


def assert_no_leak(text: str, db: Path, *extra: str) -> None:
    for needle in (HOSTILE, "Traceback", "SELECT", str(db), str(db.parent), "sqlite", *extra):
        assert needle not in text, needle


# -- the Host allow-list matcher ---------------------------------------------------------------------


@pytest.mark.parametrize(
    ("host", "allowed", "expected"),
    [
        ("gli.example.ts.net", ["gli.example.ts.net"], True),
        ("GLI.Example.TS.net", ["gli.example.ts.net"], True),
        ("gli.example.ts.net:8443", ["gli.example.ts.net"], False),
        ("gli.example.ts.net:8443", ["gli.example.ts.net:*"], True),
        ("gli.example.ts.net", ["gli.example.ts.net:*"], False),
        ("gli.example.ts.net:8443", ["gli.example.ts.net:8443"], True),
        ("gli.example.ts.net:9000", ["gli.example.ts.net:8443"], False),
        ("127.0.0.1:8080", ["127.0.0.1:*"], True),
        ("[::1]:8080", ["[::1]:*"], True),
        ("[::1]", ["[::1]"], True),
        ("[::1]:8080", ["[::1]"], False),
        ("::1", ["[::1]", "[::1]:*"], False),
        ("evil.example", list(HOSTS), False),
        ("evil.example:8080", list(HOSTS), False),
        ("127.0.0.1.evil.example", list(HOSTS), False),
        ("gli.example.ts.net.evil.example", list(HOSTS), False),
        ("127.0.0.1:abc", ["127.0.0.1:*"], False),
        ("127.0.0.1:*", ["127.0.0.1:*"], False),
        ("", list(HOSTS), False),
        (None, list(HOSTS), False),
        ("gli.example.ts.net", [], False),
    ],
)
def test_host_allowed_matches_the_sdk_semantics(host, allowed, expected):
    assert auth.host_allowed(host, allowed) is expected


def test_the_loopback_hosts_are_always_added_to_the_configured_list():
    effective = auth.effective_hosts([TAILNET])
    assert effective[0] == TAILNET
    for host in ("127.0.0.1:8080", "127.0.0.1", "localhost:8080", "localhost", "[::1]:8080", "[::1]"):
        assert auth.host_allowed(host, effective), host
    assert auth.effective_hosts(["127.0.0.1:*"]).count("127.0.0.1:*") == 1


# -- Host on REST ------------------------------------------------------------------------------------


def rest_status(app, method, path, **kwargs):
    with rest_client(app) as client:
        response = client.request(method, path, **kwargs)
    return response


@pytest.mark.parametrize("host", [TAILNET, "127.0.0.1:8080"])
@pytest.mark.parametrize("path", ["/v1/latest", "/healthz"])
def test_an_allowed_host_passes_on_rest(db, repo_root, host, path):
    response = rest_status(make_app(db, repo_root), "GET", path, headers={"Host": host})
    assert response.status_code == 200, response.text


@pytest.mark.parametrize("host", ["127.0.0.1:8080", "localhost", "localhost:8080", "[::1]:8080"])
def test_the_loopback_hosts_pass_even_when_the_list_names_only_the_tailnet_host(db, repo_root, host):
    app = make_app(db, repo_root, hosts=(TAILNET,))
    response = rest_status(app, "GET", "/healthz", headers={"Host": host})
    assert response.status_code == 200, response.text
    assert response.json()["ok"] is True


@pytest.mark.parametrize("host", ["evil.example", "evil.example:8080", f"{TAILNET}:8443", "127.0.0.1.evil.example"])
@pytest.mark.parametrize("path", ["/v1/latest", "/healthz", "/openapi.json", "/v1/nope", "/anything"])
def test_a_foreign_host_answers_421_with_a_bad_request_body_on_rest(db, repo_root, host, path):
    response = rest_status(make_app(db, repo_root), "GET", path, headers={"Host": host})
    assert response.status_code == 421
    assert response.json() == error_body("bad_request")
    assert response.headers["x-content-type-options"] == "nosniff"
    assert_no_leak(response.text, db, host)


def test_a_foreign_host_is_refused_before_the_bearer_check_and_runs_nothing(db, repo_root):
    response = rest_status(
        make_app(db, repo_root), "POST", "/v1/runs", json={"fetch": False}, headers={**bearer(), "Host": "evil.example"}
    )
    assert response.status_code == 421


# -- Host on /mcp, both protocol eras ----------------------------------------------------------------


def initialize_body(protocol: str) -> bytes:
    """A valid first request of the era: ``initialize`` (2025) or a stateless ``tools/list`` (2026)."""
    if protocol == PROTOCOLS[0]:
        message = {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "initialize",
            "params": {"protocolVersion": protocol, "capabilities": {}, "clientInfo": {"name": "probe", "version": "0"}},
        }
    else:
        meta = {
            "io.modelcontextprotocol/protocolVersion": protocol,
            "io.modelcontextprotocol/clientCapabilities": {},
        }
        message = {"jsonrpc": "2.0", "id": 1, "method": "tools/list", "params": {"_meta": meta}}
    return json.dumps(message).encode()


async def _post_mcp(app, host: str, protocol: str, body: bytes):
    import httpx2

    headers = {
        "Host": host,
        "Content-Type": "application/json",
        "Accept": "application/json, text/event-stream",
        "MCP-Protocol-Version": protocol,
    }
    if protocol != PROTOCOLS[0]:
        headers["Mcp-Method"] = "tools/list"  # the 2026 era names the method in a header too
    client = httpx2.AsyncClient(transport=httpx2.ASGITransport(app=app), base_url=BASE_URL)
    async with app.router.lifespan_context(app), client as http:
        return await http.post("/mcp", content=body, headers=headers)


def post_mcp(app, host: str, protocol: str, body: bytes | None = None):
    return asyncio.run(_post_mcp(app, host, protocol, initialize_body(protocol) if body is None else body))


@pytest.mark.parametrize("protocol", PROTOCOLS)
@pytest.mark.parametrize("host", ["evil.example", f"{TAILNET}:8443", "evil.example:8080"])
def test_a_foreign_host_answers_421_on_mcp_in_both_protocol_eras(db, repo_root, host, protocol):
    response = post_mcp(make_app(db, repo_root), host, protocol)
    assert response.status_code == 421
    assert_no_leak(response.text, db)


@pytest.mark.parametrize("protocol", PROTOCOLS)
@pytest.mark.parametrize("host", [TAILNET, "127.0.0.1:8080", "localhost"])
def test_an_allowed_host_passes_on_mcp_in_both_protocol_eras(db, repo_root, host, protocol):
    response = post_mcp(make_app(db, repo_root), host, protocol)
    assert response.status_code != 421, response.text
    assert response.status_code == 200, response.text


@pytest.mark.parametrize("host", ["127.0.0.1:8080", "localhost"])
def test_the_loopback_hosts_pass_on_mcp_when_the_list_names_only_the_tailnet_host(db, repo_root, host):
    response = post_mcp(make_app(db, repo_root, hosts=(TAILNET,)), host, PROTOCOLS[0])
    assert response.status_code == 200, response.text


# -- body caps ---------------------------------------------------------------------------------------


def padded_body(size: int) -> bytes:
    """A JSON object of exactly ``size`` bytes: an unknown field holding padding."""
    prefix = b'{"pad": "'
    suffix = b'"}'
    return prefix + b"x" * (size - len(prefix) - len(suffix)) + suffix


def test_a_rest_body_over_the_cap_by_content_length_answers_413(db, repo_root):
    body = padded_body(MAX_REST_BODY_BYTES + 1)
    response = rest_status(make_app(db, repo_root), "POST", "/v1/runs", content=body, headers=bearer())
    assert response.status_code == 413
    assert response.json() == error_body("bad_request")
    assert_no_leak(response.text, db)


def test_a_streamed_rest_body_over_the_cap_without_content_length_answers_413(db, repo_root):
    def chunks():
        for _ in range(MAX_REST_BODY_BYTES // 1024 + 2):
            yield b"x" * 1024

    with rest_client(make_app(db, repo_root)) as client:
        request = client.build_request("POST", "/v1/runs", content=chunks(), headers=bearer())
        assert "content-length" not in request.headers  # chunked: the cap has to count the stream
        response = client.send(request)
    assert response.status_code == 413
    assert response.json() == error_body("bad_request")


def test_a_rest_body_exactly_at_the_cap_is_read_and_judged_by_the_request_model(db, repo_root):
    body = padded_body(MAX_REST_BODY_BYTES)
    response = rest_status(make_app(db, repo_root), "POST", "/v1/runs", content=body, headers={**bearer(), "Content-Type": "application/json"})
    assert response.status_code == 400
    assert response.json() == error_body("bad_request", ["pad"])


def test_the_body_cap_applies_before_the_token_check(db, repo_root):
    response = rest_status(make_app(db, repo_root), "POST", "/v1/runs", content=padded_body(MAX_REST_BODY_BYTES + 1))
    assert response.status_code == 413


def test_an_mcp_body_over_the_sdk_cap_is_refused_and_one_between_the_caps_is_not(db, repo_root):
    big = padded_body(MCP_LIMIT + 1024)
    response = post_mcp(make_app(db, repo_root), TAILNET, PROTOCOLS[0], big)
    assert response.status_code == 413
    between = padded_body(MAX_REST_BODY_BYTES + 4096)
    response = post_mcp(make_app(db, repo_root), TAILNET, PROTOCOLS[0], between)
    assert response.status_code != 413  # the REST cap does not apply to /mcp


# -- bounds errors are uniform and leak nothing ------------------------------------------------------


def test_a_hostile_kind_is_a_bad_request_naming_the_field_only(db, repo_root):
    response = rest_status(make_app(db, repo_root), "GET", "/v1/latest", params={"kind": HOSTILE})
    assert response.status_code == 400
    assert response.json() == error_body("bad_request", ["kind"])
    assert_no_leak(response.text, db)


def test_a_bad_include_params_is_a_bad_request_naming_the_field_only(db, repo_root):
    response = rest_status(make_app(db, repo_root), "GET", "/v1/methodology", params={"include_params": "maybe"})
    assert response.status_code == 400
    assert response.json() == error_body("bad_request", ["include_params"])
    assert_no_leak(response.text, db, "maybe")


def test_a_stray_query_parameter_is_refused_by_name(db, repo_root):
    response = rest_status(make_app(db, repo_root), "GET", "/v1/freshness", params={"stray": HOSTILE})
    assert response.status_code == 400
    assert response.json() == error_body("bad_request", ["stray"])
    assert_no_leak(response.text, db)


def test_run_with_an_unknown_body_field_or_a_non_json_body_is_a_bad_request(db, repo_root):
    app = make_app(db, repo_root)
    response = rest_status(app, "POST", "/v1/runs", json={"fetch": False, "nope": HOSTILE}, headers=bearer())
    assert response.status_code == 400
    assert response.json() == error_body("bad_request", ["nope"])
    assert_no_leak(response.text, db)
    headers = {**bearer(), "Content-Type": "application/json"}
    for payload in (b"{not json " + HOSTILE.encode(), b"\xff\xfe\x00", b"[1, 2]", b'{"fetch": "' + HOSTILE.encode() + b'"}'):
        response = rest_status(make_app(db, repo_root), "POST", "/v1/runs", content=payload, headers=headers)
        assert response.status_code == 400, payload
        assert response.json()["code"] == "bad_request", payload
        assert_no_leak(response.text, db)


def test_a_wrong_method_on_a_known_path_is_405_mapped_to_bad_request(db, repo_root):
    app = make_app(db, repo_root)
    response = rest_status(app, "GET", "/v1/runs")
    assert response.status_code == 405
    assert response.json() == error_body("bad_request")
    assert response.headers["allow"] == "POST"
    response = rest_status(make_app(db, repo_root), "DELETE", "/v1/latest")
    assert response.status_code == 405 and response.headers["allow"] == "GET"


def test_an_unknown_path_is_not_found_with_the_standing_line(db, repo_root):
    response = rest_status(make_app(db, repo_root), "GET", "/v1/does-not-exist")
    assert response.status_code == 404
    assert response.json() == error_body("not_found")
    assert response.json()["disclaimer"] == disclaimer.STANDING_LINE


@pytest.mark.parametrize("name", ["token", "access_token", "api_key", "TOKEN", "Api_Key"])
def test_a_secret_in_the_query_string_is_refused_on_every_rest_path_and_never_echoed(db, repo_root, name):
    value = run_token()
    for path in ("/v1/latest", "/v1/runs", "/healthz", "/v1/nope"):
        response = rest_status(make_app(db, repo_root), "GET", path, params={name: value})
        assert response.status_code == 400, path
        assert response.json()["code"] == "bad_request"
        assert value not in response.text


# -- security headers --------------------------------------------------------------------------------


def test_every_rest_response_carries_the_security_headers(db, repo_root):
    cases = [
        ("GET", "/v1/latest", {}),  # 200
        ("GET", "/healthz", {}),  # 200
        ("GET", "/openapi.json", {}),  # 200
        ("GET", "/v1/latest", {"params": {"kind": "bogus"}}),  # 400
        ("POST", "/v1/runs", {"json": {"fetch": False}}),  # 401
        ("GET", "/v1/nope", {}),  # 404
        ("GET", "/v1/runs", {}),  # 405
        ("POST", "/v1/runs", {"content": padded_body(MAX_REST_BODY_BYTES + 1)}),  # 413
        ("GET", "/healthz", {"headers": {"Host": "evil.example"}}),  # 421
    ]
    seen = set()
    for method, path, kwargs in cases:
        response = rest_status(make_app(db, repo_root), method, path, **kwargs)
        seen.add(response.status_code)
        assert response.headers["x-content-type-options"] == "nosniff", (method, path)
        assert response.headers["referrer-policy"] == "no-referrer", (method, path)
    assert seen == {200, 400, 401, 404, 405, 413, 421}
