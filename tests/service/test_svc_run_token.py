"""The privileged run operation behind the static bearer token (plan 05-09, D-07, D11, RA-1).

``POST /v1/runs`` and the MCP tool ``gli_run`` over Streamable HTTP need ``Authorization: Bearer <token>``
(``GLI_RUN_TOKEN``); read operations need none. The same store and the same clock instant give the same
``RunReport`` JSON from ``gli run --json``, REST and MCP, each run on its own copy of the world. Without a
valid token, or with none configured, both HTTP surfaces answer ``unauthorized`` and create no run row.
Everything is offline (RQ-1); sentinel tokens are built at runtime, never written as literals.
"""

from __future__ import annotations

import datetime as dt
import sqlite3
from pathlib import Path

import pytest
from svc_stores import METHODOLOGY, context
from svc_support import FakeClock
from svc_surfaces import (
    cli_json,
    mcp_http_call,
    rest_call,
    rest_client,
    same_json,
)
from svc_worlds import combined_world, world_copy

from gli import disclaimer
from gli.api import build_app
from gli.config import load_settings
from gli.errors import MESSAGES
from gli.operations import Ops

AT = dt.datetime(2026, 12, 9, 12, 0, 0, tzinfo=dt.UTC)
TOKEN_STEM = "Tk9xQ2mB"
BODY = {"fetch": False}


def sentinel_token() -> str:
    """A 64-character token built at run time, so no token-shaped literal sits in the source."""
    return "".join([TOKEN_STEM] * 8)


def bearer(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def unauthorized_body() -> dict:
    return {
        "code": "unauthorized",
        "message": MESSAGES["unauthorized"],
        "fields": [],
        "disclaimer": disclaimer.STANDING_LINE,
    }


@pytest.fixture(scope="module")
def world(tmp_path_factory, repo_root):
    return combined_world(tmp_path_factory, repo_root)


def make_ops(db: Path, repo_root: Path, *, token: str | None, **kwargs) -> Ops:
    env = {"GLI_RUN_TOKEN": token} if token else {}
    settings = load_settings(env, db=db, methodology=Path(repo_root) / METHODOLOGY)
    return Ops(settings, context(FakeClock(AT)), **kwargs)


def make_app(db: Path, repo_root: Path, *, token: str | None, **kwargs):
    """A new app each time: an MCP session manager may be entered once per server instance."""
    return build_app(make_ops(db, repo_root, token=token, **kwargs))


def run_rows(db: Path) -> int:
    conn = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    try:
        return conn.execute("SELECT COUNT(*) FROM run").fetchone()[0]
    finally:
        conn.close()


def rest_run(app, *, headers=None, params=None, body=BODY):
    with rest_client(app) as client:
        return rest_call(client, "POST", "/v1/runs", params=params, body=body, headers=headers)


# -- the tracer ----------------------------------------------------------------------------------


def test_run_with_the_token_is_the_same_json_on_the_cli_rest_and_mcp(world, tmp_path, repo_root):
    token = sentinel_token()
    db_cli = world_copy(world, tmp_path / "cli.db")
    db_rest = world_copy(world, tmp_path / "rest.db")
    db_mcp = world_copy(world, tmp_path / "mcp.db")
    before = run_rows(db_cli)
    code, cli_doc, err = cli_json(["run", "--no-fetch"], db_cli, repo_root, clock=FakeClock(AT))
    assert code == 0, err
    status, rest_doc, _headers = rest_run(make_app(db_rest, repo_root, token=token), headers=bearer(token))
    assert status == 200
    outcome = mcp_http_call(make_app(db_mcp, repo_root, token=token), "gli_run", BODY, headers=bearer(token))
    assert outcome.is_error is False, outcome.text
    assert same_json(cli_doc, rest_doc, outcome.structured)
    assert cli_doc["status"] in ("ok", "partial")
    assert run_rows(db_cli) == run_rows(db_rest) == run_rows(db_mcp) == before + 1


def test_run_without_the_token_fails_closed_on_rest_and_mcp_and_creates_no_run(world, tmp_path, repo_root):
    token = sentinel_token()
    db_rest = world_copy(world, tmp_path / "rest.db")
    db_mcp = world_copy(world, tmp_path / "mcp.db")
    before = run_rows(db_rest)
    status, doc, headers = rest_run(make_app(db_rest, repo_root, token=token))
    assert status == 401
    assert headers["www-authenticate"] == "Bearer"
    assert doc == unauthorized_body()
    outcome = mcp_http_call(make_app(db_mcp, repo_root, token=token), "gli_run", BODY)
    assert outcome.is_error is True
    assert same_json(outcome.structured, doc)
    assert run_rows(db_rest) == before and run_rows(db_mcp) == before
