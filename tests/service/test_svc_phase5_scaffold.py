"""Phase 5 scaffold (plan 05-01): the new dependencies work offline in this environment.

Everything here runs under the autouse socket guard (RQ-1): requests go through
Starlette's ``TestClient`` and in-process MCP clients only, never a loopback socket.
Later plans reuse the helpers in ``svc_worlds`` and ``svc_surfaces``.
"""

from __future__ import annotations

from importlib import metadata

import httpx2
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import BaseModel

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
