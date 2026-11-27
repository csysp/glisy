"""Phase 5 gate checks (plan 05-16): the interface table on all three surfaces, the stored charts, the
guards and the frozen trees.

* the interface table of ``docs/GLI-design-report.md`` (operation, method, path, MCP tool, CLI verb) is held
  here as data and equals the operations registry, the REST routes of a built app (as its OpenAPI document
  lists them), the MCP tools a client sees over Streamable HTTP in both protocol eras, and the entries of
  ``cli.VERBS``;
* every operation's response model carries a ``disclaimer`` field whose default is the standing line;
* in the combined world every live preliminary or final print holds a chart and no other print does (K155);
* the D8 and D10 guard functions of ``test_svc_guards`` report nothing on the real tree;
* the trees the phase must not change are identical to the planning commit ``bed97b0`` (the last commit
  before Phase 5 code), and the methodology file's SHA-256 equals its sidecar;
* the digest the Dockerfile pins is the digest ``docs/DECISIONS.md`` records for the image, and every script
  the build-and-check script runs exists.

The exit test's first half (a real ``gli serve`` on 127.0.0.1 and a real ``gli mcp`` process, driven by
``scripts/mcp_smoke.py``) is run from the command line and recorded in the plan summary and in the Phase 5
rows of ``docs/DECISIONS.md``; nothing here opens a socket (RQ-1).
"""

from __future__ import annotations

import hashlib
import json
import re
import subprocess
from pathlib import Path

import pytest
import test_svc_guards
from svc_stores import METHODOLOGY as METHODOLOGY_PATH
from svc_stores import context
from svc_support import FakeClock
from svc_surfaces import mcp_http_tools
from svc_worlds import combined_world, world_copy

from gli import cli, disclaimer
from gli.api import build_app
from gli.config import load_settings
from gli.operations import OPERATIONS, Ops, tool_name
from gli.store import open_reader

PLANNING_COMMIT = "bed97b0"

# (operation, REST method, REST path, MCP tool, CLI verb): the table of docs/GLI-design-report.md, fixed by the
# brief; the registry, the routes, the tools and the verbs are each compared with it, never with one another.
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
METHODOLOGY = "methodology/gli-v1.0.toml"
DIGEST = re.compile(r"sha256:[0-9a-f]{64}")


def _app(tmp_path: Path, repo_root: Path):
    settings = load_settings({}, db=tmp_path / "gli.db", methodology=Path(repo_root) / METHODOLOGY_PATH)
    return build_app(Ops(settings, context(FakeClock())), allowed_hosts=("127.0.0.1:*",))


def _git(repo_root: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *args], cwd=repo_root, capture_output=True, text=True, check=False)


# -- the interface table ---------------------------------------------------------------------------


def test_the_interface_table_has_the_eight_operations_of_the_report():
    assert [row[0] for row in INTERFACE_TABLE] == [
        "latest",
        "history",
        "components",
        "explain",
        "recompute",
        "status",
        "methodology",
        "run",
    ]
    assert len({row[3] for row in INTERFACE_TABLE}) == 8


def test_the_registry_equals_the_interface_table():
    registry = [(op.name, op.method, op.path, tool_name(op)) for op in OPERATIONS]
    assert registry == [row[:4] for row in INTERFACE_TABLE]
    assert [op.name for op in OPERATIONS if op.privileged] == ["run"]


def test_the_rest_routes_of_a_built_app_equal_the_interface_table(tmp_path, repo_root):
    paths = _app(tmp_path, repo_root).openapi()["paths"]
    listed = {(method.upper(), path) for path, item in paths.items() for method in item if path.startswith("/v1/")}
    assert listed == {(row[1], row[2]) for row in INTERFACE_TABLE}


@pytest.mark.parametrize("mode", ["auto", "legacy"])
def test_the_mcp_tools_over_streamable_http_equal_the_interface_table(tmp_path, repo_root, mode):
    tools, instructions = mcp_http_tools(_app(tmp_path, repo_root), mode=mode)
    assert set(tools) == {row[3] for row in INTERFACE_TABLE}
    assert len(instructions) < 2000 and disclaimer.STANDING_LINE in instructions


def test_the_cli_verbs_include_every_interface_table_verb():
    missing = [row[4] for row in INTERFACE_TABLE if row[4] not in cli.VERBS]
    assert missing == []
    assert len(cli.VERBS) == 14  # the eight operation verbs plus backfill, canary, override, verify, serve, mcp


def test_every_response_model_carries_the_standing_line_by_default():
    problems = []
    for op in OPERATIONS:
        field = op.response.model_fields.get("disclaimer")
        if field is None:
            problems.append(f"{op.name}: {op.response.__name__} has no disclaimer field")
        elif field.default != disclaimer.STANDING_LINE:
            problems.append(f"{op.name}: the default is {field.default!r}")
    assert problems == []


# -- stored charts (K155) --------------------------------------------------------------------------


@pytest.fixture(scope="module")
def world(tmp_path_factory, repo_root):
    return combined_world(tmp_path_factory, repo_root)


def test_only_live_preliminary_and_final_prints_hold_a_stored_chart(world, tmp_path):
    work = world_copy(world, tmp_path / "gli.db")
    conn = open_reader(work)
    try:
        rows = conn.execute("SELECT origin, kind, ref_period, result_json FROM print").fetchall()
    finally:
        conn.close()
    assert rows, "the combined world holds no print"
    problems = []
    live_with_chart = 0
    for origin, kind, period, result_json in rows:
        has_chart = "chart_svg" in json.loads(result_json)
        should_have = origin == "live" and kind in {"preliminary", "final"}
        live_with_chart += int(has_chart and should_have)
        if has_chart != should_have:
            problems.append(f"{origin} {kind} {period}: chart stored {has_chart}, expected {should_have}")
    assert problems == []
    assert live_with_chart >= 1  # the live preliminary 2026-10 is in the world


# -- guards ----------------------------------------------------------------------------------------


def test_the_d8_and_d10_guards_report_nothing_on_the_real_tree(repo_root):
    assert test_svc_guards.find_forbidden_names_service(repo_root) == []
    assert test_svc_guards.find_mcp_imports_outside_the_mcp_module(repo_root) == []
    assert test_svc_guards.find_web_imports_in_core(repo_root) == []
    assert test_svc_guards.find_reserved_module_names(repo_root) == []


# -- frozen trees and the methodology hash ----------------------------------------------------------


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


# -- packaging -------------------------------------------------------------------------------------


def _phase5_section(repo_root: Path) -> str:
    text = (repo_root / "docs/DECISIONS.md").read_text(encoding="utf-8")
    marker = "## 2026-11-25 — GSD Phase 5 (brief phase 4) interfaces and packaging"
    assert text.count(marker) == 1
    return text[text.index(marker) :]


def test_the_dockerfile_digest_is_recorded_in_the_phase5_decisions(repo_root):
    digests = set(DIGEST.findall((repo_root / "Dockerfile").read_text(encoding="utf-8")))
    assert len(digests) == 1, digests
    assert digests <= set(DIGEST.findall(_phase5_section(repo_root)))


def test_every_script_the_build_and_check_script_runs_exists(repo_root):
    body = (repo_root / "scripts/build-and-check.sh").read_text(encoding="utf-8")
    named = set(re.findall(r"scripts/[A-Za-z0-9_.-]+\.(?:py|sh)", body))
    assert "scripts/mcp_smoke.py" in named
    assert [name for name in sorted(named) if not (repo_root / name).is_file()] == []
