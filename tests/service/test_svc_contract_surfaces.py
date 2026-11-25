"""Contract of the operations across the CLI, REST and MCP (plan 05-02, D-06, RA-1).

One operation gives the same JSON on every surface, each body carrying the standing line (D12). The
store is a copy of the shared world; its file digest must not change, because every read handler opens
the store read-only (T-5-07). Everything runs offline (RQ-1): the CLI through ``gli.cli.main``, REST
through Starlette's ``TestClient`` and MCP through ``httpx2.ASGITransport`` in both protocol eras.
"""

from __future__ import annotations

import datetime as dt
from pathlib import Path

import pytest
from svc_stores import METHODOLOGY, context, file_digest
from svc_support import FakeClock
from svc_surfaces import cli_json, mcp_http_call, rest_call, rest_client, same_json
from svc_worlds import combined_world, world_copy

from gli import disclaimer
from gli.api import build_app
from gli.config import load_settings
from gli.operations import Ops

AT = dt.datetime(2026, 12, 9, 12, 0, 0, tzinfo=dt.UTC)
HOSTS = ("127.0.0.1:*",)


@pytest.fixture(scope="module")
def world(tmp_path_factory, repo_root):
    return combined_world(tmp_path_factory, repo_root)


@pytest.fixture
def db(world, tmp_path):
    """A private copy of the world: a test never writes the shared original."""
    return world_copy(world, tmp_path / "gli.db")


def make_ops(db: Path, repo_root: Path, **kwargs) -> Ops:
    settings = load_settings({}, db=db, methodology=Path(repo_root) / METHODOLOGY)
    return Ops(settings, context(FakeClock(AT)), **kwargs)


def make_app(db: Path, repo_root: Path, **kwargs):
    """A new app each time: an MCP session manager may be entered once per server instance."""
    return build_app(make_ops(db, repo_root, **kwargs), allowed_hosts=HOSTS)


def rest_get(db, repo_root, path, params=None):
    with rest_client(make_app(db, repo_root)) as client:
        return rest_call(client, "GET", path, params=params)


# -- the tracer: latest on all three surfaces ------------------------------------------------------

LATEST_CASES = [
    pytest.param({}, [], id="no-kind"),
    pytest.param({"kind": "preliminary"}, ["--kind", "preliminary"], id="preliminary"),
    pytest.param({"kind": "final"}, ["--kind", "final"], id="final"),
]


@pytest.mark.parametrize(("arguments", "cli_args"), LATEST_CASES)
def test_latest_is_the_same_json_on_the_cli_rest_and_mcp_in_both_protocol_eras(db, repo_root, arguments, cli_args):
    before = file_digest(db)
    code, cli_doc, err = cli_json(["latest", *cli_args], db, repo_root, clock=FakeClock(AT))
    assert code == 0, err
    status, rest_doc, _headers = rest_get(db, repo_root, "/v1/latest", params=arguments or None)
    assert status == 200
    bodies = {"cli": cli_doc, "rest": rest_doc}
    for mode in ("auto", "legacy"):
        outcome = mcp_http_call(make_app(db, repo_root), "gli_latest", arguments, mode=mode)
        assert outcome.is_error is False, outcome.text
        bodies[f"mcp-{mode}"] = outcome.structured
    assert same_json(*bodies.values()), sorted(bodies)
    for name, body in bodies.items():
        assert body["disclaimer"] == disclaimer.STANDING_LINE, name
    kinds = [p["kind"] for p in cli_doc["prints"]]
    assert kinds == ([arguments["kind"]] if arguments else ["nowcast", "flash", "preliminary", "final"])
    assert file_digest(db) == before


def test_the_openapi_document_carries_the_latest_route_and_the_standing_line(db, repo_root):
    status, doc, _headers = rest_get(db, repo_root, "/openapi.json")
    assert status == 200
    assert "/v1/latest" in doc["paths"]
    assert disclaimer.STANDING_LINE in doc["info"]["description"]
