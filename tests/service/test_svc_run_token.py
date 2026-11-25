"""The privileged run operation behind the static bearer token (plan 05-09, D-07, D11, RA-1).

``POST /v1/runs`` and the MCP tool ``gli_run`` over Streamable HTTP need ``Authorization: Bearer <token>``
(``GLI_RUN_TOKEN``); read operations need none. The same store and the same clock instant give the same
``RunReport`` JSON from ``gli run --json``, REST and MCP, each run on its own copy of the world. Without a
valid token, or with none configured, both HTTP surfaces answer ``unauthorized`` and create no run row.
Everything is offline (RQ-1); sentinel tokens are built at runtime, never written as literals.
"""

from __future__ import annotations

import datetime as dt
import json
import logging
import sqlite3
import time
from pathlib import Path

import pytest
from svc_stores import METHODOLOGY, context
from svc_support import FakeClock
from svc_surfaces import (
    cli_json,
    mcp_http_call,
    mcp_http_tools,
    mcp_inprocess_call,
    rest_call,
    rest_client,
    same_json,
)
from svc_worlds import combined_world, world_copy

from gli import auth, disclaimer
from gli.api import build_app
from gli.config import load_settings
from gli.errors import MESSAGES
from gli.lock import single_run_lock
from gli.mcp_server import build_server
from gli.operations import Ops
from gli.redact import Secret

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


# -- token edge cases ----------------------------------------------------------------------------

WRONG_TOKEN_STEM = "Zz8wPq3L"


def wrong_token() -> str:
    return "".join([WRONG_TOKEN_STEM] * 8)


def bad_authorization_headers(token: str) -> dict[str, dict[str, str]]:
    return {
        "wrong-token": bearer(wrong_token()),
        "different-case": bearer(token.swapcase()),
        "basic-scheme": {"Authorization": f"Basic {token}"},
        "empty-bearer": {"Authorization": "Bearer "},
        "bare-scheme": {"Authorization": "Bearer"},
        "trailing-space": {"Authorization": f"Bearer {token} "},
        "token-without-scheme": {"Authorization": token},
        "other-header": {"X-Authorization": f"Bearer {token}"},
    }


def test_every_malformed_or_wrong_credential_is_unauthorized_on_rest_and_mcp(world, tmp_path, repo_root):
    token = sentinel_token()
    db = world_copy(world, tmp_path / "gli.db")
    before = run_rows(db)
    for label, headers in bad_authorization_headers(token).items():
        status, doc, response_headers = rest_run(make_app(db, repo_root, token=token), headers=headers)
        assert status == 401, label
        assert doc == unauthorized_body(), label
        assert response_headers["www-authenticate"] == "Bearer", label
        outcome = mcp_http_call(make_app(db, repo_root, token=token), "gli_run", BODY, headers=headers)
        assert outcome.is_error is True, label
        assert same_json(outcome.structured, unauthorized_body()), label
    assert run_rows(db) == before


def test_a_bad_body_without_a_token_is_unauthorized_on_rest_and_never_runs_on_mcp(world, tmp_path, repo_root):
    token = sentinel_token()
    db = world_copy(world, tmp_path / "gli.db")
    before = run_rows(db)
    status, doc, _headers = rest_run(make_app(db, repo_root, token=token), body={"unknown": 1})
    assert status == 401 and doc == unauthorized_body()  # REST: the token is checked before the body
    # MCP: the SDK layer refuses unknown argument names from the public input schema before the tool
    # body (where the token is read) runs; the error names the field only and nothing is executed
    outcome = mcp_http_call(make_app(db, repo_root, token=token), "gli_run", {"unknown": 1})
    assert outcome.is_error is True
    assert outcome.structured["code"] == "bad_request" and outcome.structured["fields"] == ["unknown"]
    assert run_rows(db) == before


def test_with_no_token_configured_even_a_bearer_header_is_unauthorized(world, tmp_path, repo_root):
    db = world_copy(world, tmp_path / "gli.db")
    before = run_rows(db)
    for headers in (bearer(sentinel_token()), {"Authorization": "Bearer x"}, {"Authorization": "Bearer None"}):
        status, doc, _h = rest_run(make_app(db, repo_root, token=None), headers=headers)
        assert status == 401 and doc == unauthorized_body()
        outcome = mcp_http_call(make_app(db, repo_root, token=None), "gli_run", BODY, headers=headers)
        assert outcome.is_error is True and same_json(outcome.structured, unauthorized_body())
    assert run_rows(db) == before


def test_a_token_in_the_query_string_or_the_body_is_refused_as_a_bad_request(world, tmp_path, repo_root):
    token = sentinel_token()
    db = world_copy(world, tmp_path / "gli.db")
    before = run_rows(db)
    for name in ("token", "access_token", "api_key"):
        for headers in (None, bearer(token)):
            status, doc, _h = rest_run(make_app(db, repo_root, token=token), headers=headers, params={name: token})
            assert status == 400, name
            assert doc["code"] == "bad_request" and doc["fields"] == [name], name
            assert token not in json.dumps(doc)
    status, doc, _h = rest_run(
        make_app(db, repo_root, token=token), headers=bearer(token), body={"fetch": False, "token": token}
    )
    assert status == 400
    assert doc["code"] == "bad_request" and doc["fields"] == ["token"]
    assert token not in json.dumps(doc)
    outcome = mcp_http_call(
        make_app(db, repo_root, token=token), "gli_run", {"fetch": False, "token": token}, headers=bearer(token)
    )
    assert outcome.is_error is True
    assert same_json(outcome.structured, doc)
    assert run_rows(db) == before


def test_read_operations_need_no_token(world, tmp_path, repo_root):
    token = sentinel_token()
    db = world_copy(world, tmp_path / "gli.db")
    with rest_client(make_app(db, repo_root, token=token)) as client:
        status, _doc, _h = rest_call(client, "GET", "/v1/latest")
    assert status == 200
    outcome = mcp_http_call(make_app(db, repo_root, token=token), "gli_latest", {})
    assert outcome.is_error is False, outcome.text


class CompareSpy:
    """Replaces ``auth.hmac.compare_digest`` and records each call (two byte strings)."""

    def __init__(self, real):
        self.real = real
        self.calls: list[tuple[bytes, bytes]] = []

    def __call__(self, left, right):
        self.calls.append((left, right))
        return self.real(left, right)


def test_the_token_is_compared_with_hmac_compare_digest_on_bytes_once_per_checked_request(
    world, tmp_path, repo_root, monkeypatch
):
    token = sentinel_token()
    db = world_copy(world, tmp_path / "gli.db")
    spy = CompareSpy(auth.hmac.compare_digest)
    monkeypatch.setattr(auth.hmac, "compare_digest", spy)
    rest_run(make_app(db, repo_root, token=token), headers=bearer(wrong_token()))
    assert len(spy.calls) == 1
    rest_run(make_app(db, repo_root, token=token))  # no header: the comparison still runs, once
    assert len(spy.calls) == 2
    rest_run(make_app(db, repo_root, token=token), headers=bearer(token))
    assert len(spy.calls) == 3
    mcp_http_call(make_app(db, repo_root, token=token), "gli_run", BODY, headers=bearer(token))
    assert len(spy.calls) == 4
    assert all(isinstance(a, bytes) and isinstance(b, bytes) for a, b in spy.calls)
    assert spy.calls[2] == (token.encode(), token.encode())
    before = len(spy.calls)
    rest_run(make_app(db, repo_root, token=None), headers=bearer(token))  # nothing configured: refused unread
    assert len(spy.calls) == before


def test_token_ok_unit_cases():
    token = sentinel_token()
    secret = Secret(token)
    assert auth.token_ok(f"Bearer {token}", secret) is True
    for presented in (None, "", "Bearer", "Bearer ", f"Bearer {token} ", f"bearer {token}", f"Basic {token}", token):
        assert auth.token_ok(presented, secret) is False, presented
    assert auth.token_ok(f"Bearer {token}", None) is False


# -- the stdio-style instance and the over-HTTP instance -----------------------------------------


def test_a_server_built_without_the_token_requirement_runs_gli_run_without_any_header(world, tmp_path, repo_root):
    db = world_copy(world, tmp_path / "gli.db")
    before = run_rows(db)
    server = build_server(make_ops(db, repo_root, token=None), require_token=False)
    outcome = mcp_inprocess_call(server, "gli_run", BODY)
    assert outcome.is_error is False, outcome.text
    assert outcome.structured["run_id"] and outcome.structured["disclaimer"] == disclaimer.STANDING_LINE
    assert run_rows(db) == before + 1


def test_a_server_that_requires_the_token_never_reads_a_missing_header_as_local(world, tmp_path, repo_root):
    token = sentinel_token()
    db = world_copy(world, tmp_path / "gli.db")
    before = run_rows(db)
    server = build_server(make_ops(db, repo_root, token=token), require_token=True, token=Secret(token))
    outcome = mcp_inprocess_call(server, "gli_run", BODY)  # in process there are no headers at all
    assert outcome.is_error is True
    assert same_json(outcome.structured, unauthorized_body())
    assert run_rows(db) == before


def test_the_http_mount_is_built_with_the_token_requirement_whatever_the_settings(world, tmp_path, repo_root):
    db = world_copy(world, tmp_path / "gli.db")
    app = make_app(db, repo_root, token=None)  # no token configured: the HTTP instance still requires one
    outcome = mcp_http_call(app, "gli_run", BODY)
    assert outcome.is_error is True and same_json(outcome.structured, unauthorized_body())


# -- busy ----------------------------------------------------------------------------------------


def test_a_held_lock_answers_busy_at_once_on_rest_and_mcp(world, tmp_path, repo_root):
    token = sentinel_token()
    db = world_copy(world, tmp_path / "gli.db")
    expected = {
        "code": "busy",
        "message": MESSAGES["busy"],
        "fields": [],
        "disclaimer": disclaimer.STANDING_LINE,
    }
    with single_run_lock(db):
        started = time.monotonic()
        status, doc, _h = rest_run(make_app(db, repo_root, token=token), headers=bearer(token))
        outcome = mcp_http_call(make_app(db, repo_root, token=token), "gli_run", BODY, headers=bearer(token))
        elapsed = time.monotonic() - started
    assert status == 409 and doc == expected
    assert outcome.is_error is True and same_json(outcome.structured, expected)
    assert elapsed < 15, elapsed  # a held lock is answered from the flock, nobody waits for it


# -- the OpenAPI document ------------------------------------------------------------------------


def test_the_openapi_document_declares_the_bearer_scheme_on_run_only(world, tmp_path, repo_root):
    token = sentinel_token()
    db = world_copy(world, tmp_path / "gli.db")
    with rest_client(make_app(db, repo_root, token=token)) as client:
        status, doc, _h = rest_call(client, "GET", "/openapi.json")
    assert status == 200
    schemes = doc["components"]["securitySchemes"]
    assert len(schemes) == 1
    (scheme,) = schemes.values()
    assert scheme["type"] == "http" and scheme["scheme"].lower() == "bearer"
    secured = {
        (path, method)
        for path, item in doc["paths"].items()
        for method, operation in item.items()
        if operation.get("security")
    }
    assert secured == {("/v1/runs", "post")}
    assert "401" in doc["paths"]["/v1/runs"]["post"]["responses"]
    assert token not in json.dumps(doc)


# -- the sentinel leak test ----------------------------------------------------------------------


def test_the_sentinel_token_appears_in_no_log_body_header_document_run_row_or_database_file(
    world, tmp_path, repo_root, caplog
):
    token = sentinel_token()
    db = world_copy(world, tmp_path / "gli.db")
    caplog.set_level(logging.DEBUG)
    seen: list[str] = []

    def note(response) -> None:
        seen.append(f"{response.status_code} {response.text} {dict(response.headers)}")

    with rest_client(make_app(db, repo_root, token=token)) as client:
        for params, headers in (
            (None, bearer(token)),  # the one authorized run
            (None, None),
            (None, bearer(wrong_token())),
            ({"token": token}, bearer(token)),
        ):
            note(client.post("/v1/runs", params=params, json=BODY, headers=headers))
        for path in ("/openapi.json", "/v1/latest", "/v1/freshness", "/v1/methodology", "/healthz", "/v1/nope"):
            note(client.get(path, headers=bearer(token)))
        malformed = {**bearer(token), "Content-Type": "application/json"}
        note(client.post("/v1/runs", content=b"{not json", headers=malformed))
    for headers in (bearer(token), None, bearer(wrong_token())):
        outcome = mcp_http_call(make_app(db, repo_root, token=token), "gli_run", BODY, headers=headers)
        seen.append(f"{outcome.is_error} {outcome.text} {outcome.structured}")
    tools, instructions = mcp_http_tools(make_app(db, repo_root, token=token), headers=bearer(token))
    seen.append(f"{sorted(tools)} {instructions} {[t.model_dump_json() for t in tools.values()]}")
    settings = make_ops(db, repo_root, token=token).settings
    seen.append(f"{settings!r} {settings.model_dump_json()} {settings.run_token!r}")
    for blob in seen:
        assert token not in blob, blob[:200]
    assert token not in caplog.text
    conn = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    try:
        report_values = [row[0] for row in conn.execute("SELECT report_json FROM run WHERE report_json IS NOT NULL")]
    finally:
        conn.close()
    assert report_values and all(token not in value for value in report_values)
    for suffix in ("", "-wal", "-shm"):
        path = Path(str(db) + suffix)
        if path.exists():
            assert token.encode() not in path.read_bytes(), path.name
