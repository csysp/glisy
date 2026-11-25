"""Call one operation through the CLI, REST and MCP and compare the JSON (plan 05-01, D-06).

Everything is offline (RQ-1): the CLI runs through ``gli.cli.main`` with an injected context, REST
through Starlette's ``TestClient`` and MCP through ``httpx2.ASGITransport`` (Streamable HTTP, both
protocol eras by ``mode``) or an in-process client. No socket is opened. ``fastapi``, ``starlette`` and
``mcp`` are imported inside the functions so importing this module stays cheap.
"""

from __future__ import annotations

import asyncio
import json
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from svc_stores import METHODOLOGY, context
from svc_support import FakeClock

BASE_URL = "http://127.0.0.1:8080"
MCP_URL = BASE_URL + "/mcp"


@dataclass
class ToolOutcome:
    """The part of an MCP ``CallToolResult`` the tests compare."""

    is_error: bool
    structured: Any
    text: str


# -- CLI --------------------------------------------------------------------------------------


def cli_call(argv, db: Path, repo_root: Path, *, clock: FakeClock | None = None, env=None, transport=None):
    """Run ``gli <argv> --db DB --methodology FILE``; returns ``(exit code, stdout, stderr)``."""
    from gli import cli

    ctx = context(clock, env=env, transport=transport)
    args = [*argv, "--db", str(db), "--methodology", str(Path(repo_root) / METHODOLOGY)]
    code = cli.main(args, ctx=ctx)
    return code, ctx.stdout.getvalue(), ctx.stderr.getvalue()


def cli_json(argv, db: Path, repo_root: Path, *, clock: FakeClock | None = None, env=None, transport=None):
    """``cli_call`` with ``--json``; returns ``(exit code, parsed stdout or None, stderr)``."""
    args = list(argv)
    if "--json" not in args:
        args.append("--json")
    code, out, err = cli_call(args, db, repo_root, clock=clock, env=env, transport=transport)
    return code, (json.loads(out) if out.strip() else None), err


# -- REST -------------------------------------------------------------------------------------


def rest_client(app):
    """A ``TestClient`` on the loopback base URL; use it as a context manager so the lifespan runs."""
    from fastapi.testclient import TestClient

    return TestClient(app, base_url=BASE_URL)


def rest_call(client, method: str, path: str, *, params=None, body=None, headers=None):
    """One request; returns ``(status, parsed JSON or None, response headers)``."""
    response = client.request(method, path, params=params, json=body, headers=headers)
    try:
        doc = response.json()
    except ValueError:
        doc = None
    return response.status_code, doc, response.headers


# -- MCP --------------------------------------------------------------------------------------


def _outcome(result) -> ToolOutcome:
    text = "".join(getattr(part, "text", "") for part in result.content)
    return ToolOutcome(bool(result.is_error), result.structured_content, text)


async def _with_http_client(app, headers, mode, work):
    import httpx2
    from mcp import Client
    from mcp.client.streamable_http import streamable_http_client

    async with app.router.lifespan_context(app):
        async with httpx2.AsyncClient(
            transport=httpx2.ASGITransport(app=app), base_url=BASE_URL, headers=headers
        ) as http:
            async with Client(streamable_http_client(MCP_URL, http_client=http), mode=mode) as client:
                return await work(client)


def mcp_http_call(app, tool: str, arguments: Mapping[str, Any] | None, *, headers=None, mode: str = "auto") -> ToolOutcome:
    """Call one tool on the app's ``/mcp`` mount over Streamable HTTP (``mode`` is ``auto`` or ``legacy``)."""

    async def work(client):
        return _outcome(await client.call_tool(tool, dict(arguments or {})))

    return asyncio.run(_with_http_client(app, headers, mode, work))


def mcp_http_tools(app, *, headers=None, mode: str = "auto"):
    """``(dict of tool name to tool, server instructions)`` as a client over Streamable HTTP sees them."""

    async def work(client):
        listed = await client.list_tools()
        return {tool.name: tool for tool in listed.tools}, client.instructions

    return asyncio.run(_with_http_client(app, headers, mode, work))


def mcp_inprocess_call(server, tool: str, arguments: Mapping[str, Any] | None) -> ToolOutcome:
    """Call one tool on an ``MCPServer`` instance without any transport."""
    from mcp import Client

    async def work():
        async with Client(server) as client:
            return _outcome(await client.call_tool(tool, dict(arguments or {})))

    return asyncio.run(work())


# -- comparison -------------------------------------------------------------------------------


def canonical(doc) -> str:
    return json.dumps(doc, sort_keys=True, ensure_ascii=False)


def same_json(*docs) -> bool:
    """True when every document serialises to the same canonical JSON text."""
    texts = {canonical(doc) for doc in docs}
    return len(texts) == 1
