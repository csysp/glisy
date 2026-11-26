"""Phase 5 gate checks (plan 05-16): the interface table across the three surfaces, the stored charts and the frozen trees.

* the report's interface table, held here as data, equals the operations registry, the REST routes of a
  built app, the tools an MCP client lists (both protocol eras) and the verbs of ``gli.cli.VERBS``;
* every operation's response model carries a ``disclaimer`` field that defaults to the standing line;
* in the combined world every live preliminary or final print carries its stored chart and no other print
  does (the owner's "live prints only" ruling, K155);
* the D8 and D10 guard functions of ``test_svc_guards.py`` report nothing;
* the trees the phase must not change are identical to the planning commit, the methodology SHA-256 equals
  its sidecar, the base image digest of the Dockerfile is recorded in the Phase 5 DECISIONS section, and every
  script the build-and-check script calls exists.

The exit test's first half (``gli serve`` on loopback, the MCP smoke on both transports and both protocol
eras, ``gli mcp`` on stdio) is run from the command line and its output is recorded in the plan summary;
the second half (the image on the chosen host) is not run here and is not claimed (D-02).
"""

from __future__ import annotations

import hashlib
import json
import re
import sqlite3
import subprocess
from pathlib import Path

import pytest
import test_svc_guards
from svc_stores import METHODOLOGY, context
from svc_support import FakeClock
from svc_surfaces import mcp_http_tools
from svc_worlds import combined_world, world_copy

from gli import cli, disclaimer
from gli.api import build_app
from gli.config import load_settings
from gli.operations import OPERATIONS, Ops, tool_name
from gli.store import open_reader

PLANNING_COMMIT = "bed97b0"
FROZEN_PATHS = (
    "methodology",
    "tests/golden",
    "tests/oracle",
    "research/phase1/liqindex",
    "research/phase1/liqio",
    "research/phase1/inputs",
    "research/phase1/results",
    "research/phase1/notebooks",
    "research/phase1/preregistered.toml",
    "docs/PROTOTYPE.md",
    "docs/VALIDATION.md",
    "research/phase2/protocol.toml",
    "research/phase2/v2",
    "research/phase2/inputs",
)

# The report's interface table (docs/GLI-design-report.md, "One operation set, projected to HTTP, MCP and a CLI"):
# (operation, REST method, REST path, MCP tool, CLI verb), in table order.
INTERFACE_TABLE = (
    ("latest", "GET", "/v1/latest", "gli_latest", "latest"),
    ("history", "GET", "/v1/history", "gli_history", "history"),
    ("components", "GET", "/v1/components", "gli_components", "components"),
    ("explain", "GET", "/v1/explain", "gli_explain", "explain"),
    ("recompute", "POST", "/v1/recompute", "gli_recompute", "recompute"),
    ("status", "GET", "/v1/freshness", "gli_status", "status"),
    ("methodology", "GET", "/v1/methodology", "gli_methodology", "methodology"),
    ("run", "POST", "/v1/runs", "gli_run", "run"),
)
HOSTS = ("127.0.0.1:*",)


@pytest.fixture(scope="module")
def world(tmp_path_factory, repo_root):
    return combined_world(tmp_path_factory, repo_root)


@pytest.fixture
def db(world, tmp_path):
    return world_copy(world, tmp_path / "gli.db")


def _app(db: Path, repo_root: Path):
    import datetime as dt

    settings = load_settings({}, db=db, methodology=Path(repo_root) / METHODOLOGY)
    clock = FakeClock(dt.datetime(2026, 12, 9, 12, 0, 0, tzinfo=dt.UTC))
    return build_app(Ops(settings, context(clock)), allowed_hosts=HOSTS)


# -- the interface table ----------------------------------------------------------


def test_the_registry_equals_the_interface_table():
    registry = tuple((op.name, op.method, op.path, tool_name(op)) for op in OPERATIONS)
    assert registry == tuple(row[:4] for row in INTERFACE_TABLE)


def test_the_cli_has_a_verb_for_every_row_of_the_interface_table():
    for operation, _method, _path, _tool, verb in INTERFACE_TABLE:
        assert verb in cli.VERBS, f"{operation}: no CLI verb {verb}"


def test_the_rest_routes_of_a_built_app_equal_the_interface_table(db, repo_root):
    from fastapi.routing import APIRoute

    app = _app(db, repo_root)
    names = {row[0] for row in INTERFACE_TABLE}
    # the fallback and the chart asset route live under /v1 too but are not operations; an unknown
    # operation route would still show up here, because only registry names are compared by name
    found = {
        (route.name, method, route.path)
        for route in app.routes
        if isinstance(route, APIRoute) and route.name in names
        for method in route.methods
        if method != "HEAD"
    }
    stray = [r.path for r in app.routes if isinstance(r, APIRoute) and r.path.startswith("/v1/") and r.name not in names]
    assert sorted(stray) == ["/v1/prints/{print_id}/chart.svg", "/v1/{path:path}"]
    expected = {(operation, method, path) for operation, method, path, _tool, _verb in INTERFACE_TABLE}
    assert found == expected


@pytest.mark.parametrize("mode", ["auto", "legacy"])
def test_the_mcp_tools_of_a_built_app_equal_the_interface_table(db, repo_root, mode):
    tools, _instructions = mcp_http_tools(_app(db, repo_root), mode=mode)
    assert sorted(tools) == sorted(row[3] for row in INTERFACE_TABLE)


def test_every_operation_response_model_carries_the_standing_line():
    for op in OPERATIONS:
        field = op.response.model_fields.get("disclaimer")
        assert field is not None, f"{op.name}: the response model has no disclaimer field"
        assert field.default == disclaimer.STANDING_LINE, f"{op.name}: the default is not the standing line"


# -- stored charts (K155) ---------------------------------------------------------


def _prints(db: Path) -> list[sqlite3.Row]:
    conn = open_reader(db)
    try:
        conn.row_factory = sqlite3.Row
        return list(conn.execute("SELECT print_id, origin, kind, ref_period, result_json FROM print ORDER BY print_id"))
    finally:
        conn.close()


def test_every_live_official_print_has_a_stored_chart_and_no_other_print_does(db):
    rows = _prints(db)
    assert {(r["origin"], r["kind"]) for r in rows} >= {("live", "preliminary"), ("backfill", "final"), ("live", "nowcast")}
    for row in rows:
        body = json.loads(row["result_json"])
        live_official = row["origin"] == "live" and row["kind"] in ("preliminary", "final")
        assert ("chart_svg" in body) is live_official, (row["origin"], row["kind"], row["ref_period"])
        assert ("chart_svg_sha256" in body) is live_official, (row["origin"], row["kind"], row["ref_period"])


# -- guards -----------------------------------------------------------------------


def test_the_naming_and_import_guards_report_nothing(repo_root):
    assert test_svc_guards.find_forbidden_names_service(repo_root) == []
    assert test_svc_guards.find_mcp_imports_outside_the_mcp_module(repo_root) == []
    assert test_svc_guards.find_web_imports_in_core(repo_root) == []
    assert test_svc_guards.find_research_imports_in_service(repo_root) == []


# -- frozen trees and the methodology hash ----------------------------------------


def _git(repo_root: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *args], cwd=repo_root, capture_output=True, text=True, check=False)


def test_the_frozen_trees_are_unchanged_since_the_planning_commit(repo_root):
    if _git(repo_root, "cat-file", "-t", PLANNING_COMMIT).stdout.strip() != "commit":
        pytest.skip(f"commit {PLANNING_COMMIT} is not in this clone")
    result = _git(repo_root, "diff", "--stat", PLANNING_COMMIT, "--", *FROZEN_PATHS)
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == "", result.stdout


def test_the_methodology_hash_equals_its_sidecar(repo_root):
    digest = hashlib.sha256((repo_root / METHODOLOGY).read_bytes()).hexdigest()
    sidecar = (repo_root / f"{METHODOLOGY}.sha256").read_text(encoding="utf-8").split()[0]
    assert digest == sidecar


# -- packaging records ------------------------------------------------------------


def test_the_base_image_digest_in_the_dockerfile_is_recorded_in_the_phase5_decisions(repo_root):
    dockerfile = (repo_root / "Dockerfile").read_text(encoding="utf-8")
    digests = set(re.findall(r"sha256:[0-9a-f]{64}", dockerfile))
    assert len(digests) == 1, "the Dockerfile must pin exactly one base image digest"
    decisions = (repo_root / "docs/DECISIONS.md").read_text(encoding="utf-8")
    section = decisions[decisions.index("GSD Phase 5 (brief phase 4) interfaces and packaging") :]
    assert digests.pop() in section, "the base image digest is not recorded in the Phase 5 DECISIONS section"


def test_every_script_the_build_and_check_script_calls_exists(repo_root):
    text = (repo_root / "scripts/build-and-check.sh").read_text(encoding="utf-8")
    named = set(re.findall(r"scripts/[A-Za-z0-9_.-]+", text))
    assert "scripts/mcp_smoke.py" in named
    missing = sorted(name for name in named if not (repo_root / name).is_file())
    assert missing == []
