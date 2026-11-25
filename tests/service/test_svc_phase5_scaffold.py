"""Phase 5 scaffold (plan 05-01): the new dependencies and the shared helpers work offline.

Everything here runs under the autouse socket guard (RQ-1): requests go through
Starlette's ``TestClient``, ``httpx2.ASGITransport`` and in-process MCP clients only, never a
loopback socket. Later plans reuse the helpers in ``svc_worlds`` (the shared fixture world) and
``svc_surfaces`` (one operation through the CLI, REST and MCP).
"""

from __future__ import annotations

import contextlib
import json
import sqlite3
from importlib import metadata

import httpx2
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import BaseModel
from svc_stores import file_digest
from svc_surfaces import (
    canonical,
    cli_json,
    mcp_http_call,
    mcp_http_tools,
    mcp_inprocess_call,
    rest_call,
    rest_client,
    same_json,
)
from svc_support import FakeClock
from svc_worlds import (
    RUN2_AT,
    WORLD_BACKFILL,
    WORLD_LIVE,
    combined_world,
    empty_store,
    print_set,
    world_copy,
)

from gli import disclaimer, readops
from gli.store import open_reader

PINNED = {"fastapi": "0.163.1", "uvicorn": "0.54.0", "mcp": "2.3.0", "starlette": "1.10.0"}


class Pong(BaseModel):
    ok: bool
    n: int


def test_installed_versions_are_the_pinned_ones():
    for name, version in PINNED.items():
        assert metadata.version(name) == version, name


def test_starlette_test_client_is_an_httpx2_client():
    assert TestClient.__mro__[1] is httpx2.Client


def test_fastapi_app_answers_through_the_test_client():
    app = FastAPI(docs_url=None, redoc_url=None)

    @app.get("/v1/ping", response_model=Pong)
    def ping() -> Pong:
        return Pong(ok=True, n=7)

    with TestClient(app, base_url="http://127.0.0.1:8080") as client:
        response = client.get("/v1/ping")
    assert response.status_code == 200
    assert response.json() == Pong(ok=True, n=7).model_dump()


def test_mcp_server_answers_an_in_process_call():
    import asyncio

    from mcp import Client
    from mcp.server import MCPServer

    server = MCPServer("gli-scaffold")

    @server.tool(name="ping")
    def ping(n: int = 1) -> Pong:
        return Pong(ok=True, n=n)

    async def call():
        async with Client(server) as client:
            return await client.call_tool("ping", {"n": 3})

    result = asyncio.run(call())
    assert result.is_error is False
    assert result.structured_content == Pong(ok=True, n=3).model_dump()


# -- the shared world --------------------------------------------------------------------------


@pytest.fixture(scope="module")
def world(tmp_path_factory, repo_root):
    return combined_world(tmp_path_factory, repo_root)


def test_the_combined_world_holds_the_backfill_finals_and_the_live_prints(world):
    found = print_set(world)
    assert found == {("backfill", k, p) for k, p in WORLD_BACKFILL} | {("live", k, p) for k, p in WORLD_LIVE}


def test_the_combined_world_has_one_backfill_run_and_two_ok_runs(world):
    conn = open_reader(world)
    try:
        rows = conn.execute('SELECT "trigger", status FROM run ORDER BY run_id').fetchall()
    finally:
        conn.close()
    assert rows == [("backfill", "ok"), ("run", "ok"), ("run", "ok")]


def test_a_second_call_returns_the_same_path_without_rebuilding(world, tmp_path_factory, repo_root):
    assert combined_world(tmp_path_factory, repo_root) == world


def test_a_world_copy_has_the_digest_of_the_original_and_the_original_stays_unchanged(world, tmp_path):
    before = file_digest(world)
    copy = world_copy(world, tmp_path / "copy.db")
    assert file_digest(copy) == before
    conn = sqlite3.connect(copy)
    try:
        conn.execute("CREATE TABLE scratch (x INTEGER)")
        conn.commit()
    finally:
        conn.close()
    assert file_digest(world) == before


def test_an_empty_store_has_the_methodology_and_no_print_and_no_run(tmp_path, repo_root):
    db = empty_store(tmp_path / "empty.db", repo_root)
    conn = open_reader(db)
    try:
        counts = {t: conn.execute(f'SELECT COUNT(*) FROM "{t}"').fetchone()[0] for t in ("methodology", "print", "run")}
    finally:
        conn.close()
    assert counts == {"methodology": 1, "print": 0, "run": 0}


def test_cli_json_latest_equals_the_read_operation_on_the_same_store(world, repo_root):
    code, doc, err = cli_json(["latest"], world, repo_root, clock=FakeClock(RUN2_AT))
    assert code == 0, err
    conn = open_reader(world)
    try:
        expected = json.loads(readops.latest(conn).model_dump_json())
    finally:
        conn.close()
    assert same_json(doc, expected)
    assert doc["disclaimer"] == disclaimer.STANDING_LINE


# -- the three-surface helpers on a minimal app ---------------------------------------------------


def minimal_app() -> FastAPI:
    """``/v1/ping`` plus a one-tool MCP server mounted last at ``/mcp`` (research Pattern 2)."""
    from mcp.server import MCPServer
    from mcp.server.transport_security import TransportSecuritySettings

    server = MCPServer("gli-scaffold", instructions="scaffold tools")

    @server.tool(name="ping")
    def ping(n: int = 1) -> Pong:
        return Pong(ok=True, n=n)

    mcp_app = server.streamable_http_app(
        streamable_http_path="/mcp",
        stateless_http=True,
        json_response=True,
        transport_security=TransportSecuritySettings(
            enable_dns_rebinding_protection=True, allowed_hosts=["127.0.0.1:*"], allowed_origins=[]
        ),
    )

    @contextlib.asynccontextmanager
    async def lifespan(_app):
        async with server.session_manager.run():
            yield

    app = FastAPI(lifespan=lifespan, docs_url=None, redoc_url=None)

    @app.get("/v1/ping", response_model=Pong)
    def rest_ping(n: int = 1) -> Pong:
        return Pong(ok=True, n=n)

    app.mount("/", mcp_app)
    return app


def test_rest_call_answers_with_status_document_and_headers():
    with rest_client(minimal_app()) as client:
        status, doc, headers = rest_call(client, "GET", "/v1/ping", params={"n": 5})
    assert status == 200
    assert doc == {"ok": True, "n": 5}
    assert headers["content-type"].startswith("application/json")


@pytest.mark.parametrize("mode", ["auto", "legacy"])
def test_mcp_http_call_answers_in_both_protocol_eras(mode):
    outcome = mcp_http_call(minimal_app(), "ping", {"n": 4}, mode=mode)
    assert outcome.is_error is False
    assert outcome.structured == {"ok": True, "n": 4}
    assert json.loads(outcome.text) == {"ok": True, "n": 4}


@pytest.mark.parametrize("mode", ["auto", "legacy"])
def test_mcp_http_tools_lists_the_tool_and_the_instructions(mode):
    tools, instructions = mcp_http_tools(minimal_app(), mode=mode)
    assert set(tools) == {"ping"}
    assert instructions == "scaffold tools"


def test_the_three_renderings_of_one_operation_are_the_same_json():
    # the session manager may be entered once per server instance, so each client gets its own app
    with rest_client(minimal_app()) as client:
        _status, rest_doc, _headers = rest_call(client, "GET", "/v1/ping", params={"n": 2})
    mcp_doc = mcp_http_call(minimal_app(), "ping", {"n": 2}).structured
    assert same_json(rest_doc, mcp_doc, Pong(ok=True, n=2).model_dump())
    assert canonical({"b": 1, "a": 2}) == '{"a": 2, "b": 1}'
    assert not same_json({"a": 1}, {"a": 2})


def test_mcp_inprocess_call_returns_the_structured_content():
    from mcp.server import MCPServer

    server = MCPServer("gli-scaffold")

    @server.tool(name="ping")
    def ping(n: int = 1) -> Pong:
        return Pong(ok=True, n=n)

    outcome = mcp_inprocess_call(server, "ping", {"n": 9})
    assert outcome.is_error is False
    assert outcome.structured == {"ok": True, "n": 9}
