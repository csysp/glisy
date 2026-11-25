"""The CLI verbs generated from the operations registry (plan 05-13, D-06, RA-1, DECISIONS K150).

``gli history``, ``components``, ``explain``, ``recompute`` and ``methodology`` take their flags from the
request models and call the same ``Ops.call`` as REST and MCP, so ``--json`` prints the JSON the other
surfaces return. Everything is offline (RQ-1): the CLI runs through ``gli.cli.main`` with an injected
context and a fixed clock; REST uses Starlette's ``TestClient`` and MCP ``httpx2.ASGITransport``.
"""

from __future__ import annotations

import datetime as dt
import io
import json
import subprocess
import sys
from pathlib import Path

import pytest
from svc_stores import METHODOLOGY, context, file_digest
from svc_support import FakeClock
from svc_surfaces import cli_call, cli_json, mcp_http_call, rest_call, rest_client, same_json
from svc_worlds import combined_world, empty_store, world_copy

from gli import cli, disclaimer, errors
from gli.api import build_app
from gli.config import load_settings
from gli.errors import MESSAGES
from gli.operations import Ops

AT = dt.datetime(2026, 12, 9, 12, 0, 0, tzinfo=dt.UTC)
HOSTS = ("127.0.0.1:*",)


@pytest.fixture(scope="module")
def world(tmp_path_factory, repo_root):
    return combined_world(tmp_path_factory, repo_root)


@pytest.fixture
def db(world, tmp_path):
    return world_copy(world, tmp_path / "gli.db")


@pytest.fixture
def empty_db(tmp_path, repo_root):
    return empty_store(tmp_path / "empty.db", repo_root)


def make_app(db: Path, repo_root: Path, *, env=None):
    settings = load_settings(env or {}, db=db, methodology=Path(repo_root) / METHODOLOGY)
    return build_app(Ops(settings, context(FakeClock(AT), env=env)), allowed_hosts=HOSTS)


def rest_get(db, repo_root, path, params=None, *, env=None):
    with rest_client(make_app(db, repo_root, env=env)) as client:
        return rest_call(client, "GET", path, params=params)


def error_body(code, fields=()):
    return {"code": code, "message": MESSAGES[code], "fields": list(fields), "disclaimer": disclaimer.STANDING_LINE}


# -- tracer: gli history --json equals REST and MCP ----------------------------------------------

HISTORY_CASES = [
    pytest.param([], None, {}, id="default"),
    pytest.param(["--asof", "2026-11-24"], {"asof": "2026-11-24"}, {"asof": "2026-11-24"}, id="asof"),
    pytest.param(["--kind", "flash"], {"kind": "flash"}, {"kind": "flash"}, id="kind-flash"),
    pytest.param(["--from", "2026-08", "--to", "2026-09"], {"from": "2026-08", "to": "2026-09"}, {"from": "2026-08", "to": "2026-09"}, id="range"),
    pytest.param(["--limit", "2"], {"limit": "2"}, {"limit": 2}, id="limit"),
]


@pytest.mark.parametrize(("cli_args", "rest_params", "mcp_args"), HISTORY_CASES)
def test_history_json_is_what_rest_and_mcp_return(db, repo_root, cli_args, rest_params, mcp_args):
    before = file_digest(db)
    code, cli_doc, err = cli_json(["history", *cli_args], db, repo_root, clock=FakeClock(AT))
    assert code == 0, err
    status, rest_doc, _headers = rest_get(db, repo_root, "/v1/history", rest_params)
    assert status == 200
    bodies = {"cli": cli_doc, "rest": rest_doc}
    for mode in ("auto", "legacy"):
        outcome = mcp_http_call(make_app(db, repo_root), "gli_history", mcp_args, mode=mode)
        assert outcome.is_error is False, outcome.text
        bodies[f"mcp-{mode}"] = outcome.structured
    assert same_json(*bodies.values()), sorted(bodies)
    assert cli_doc["disclaimer"] == disclaimer.STANDING_LINE
    assert cli_doc["points"], "the world holds official points"
    assert file_digest(db) == before


def test_history_flags_are_derived_from_the_request_model(db, repo_root):
    code, doc, err = cli_json(["history", "--kind", "flash"], db, repo_root, clock=FakeClock(AT))
    assert code == 0, err
    assert doc["kind"] == "flash"
    assert {p["kind"] for p in doc["points"]} == {"flash"}


def test_help_lists_the_twelve_verbs(capsys):
    assert cli.main(["--help"]) == 0
    out = capsys.readouterr().out
    assert len(cli.VERBS) == 12
    for verb in cli.VERBS:
        assert verb in out, verb
    for verb in ("history", "components", "explain", "recompute", "methodology"):
        assert cli.VERBS[verb] == ("gli.opscli", verb)


def test_the_dispatcher_and_the_verb_module_import_no_server_library():
    code = (
        "import sys, gli.cli, gli.opscli; "
        "bad = {'fastapi', 'starlette', 'uvicorn', 'mcp'} & set(sys.modules); assert not bad, bad"
    )
    result = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, check=False)
    assert result.returncode == 0, result.stderr
