"""Phase 4 gate checks (plan 04-16): completeness of the verbs and routes, and the frozen trees.

* every verb of ``gli.cli.VERBS`` imports and exposes ``<prefix>_arguments`` and ``<prefix>_main``,
  and ``gli --help`` lists all of them;
* every connector in ``gli.connectors.KNOWN`` declares routes: an enabled route names recorded
  fixtures that exist on disk, a disabled route carries a reason (a route is judged by what it
  names, never by what it should do);
* the trees the phase must not change (the frozen research formula and loader, the oracle, the
  goldens, the methodology) are identical to the planning commit, and the methodology file's
  SHA-256 equals its sidecar and the golden manifest;
* ``src/gli`` imports no research module (the guard function of ``test_svc_guards`` is re-run).

The exit test itself (``gli backfill``, ``gli verify``, ``gli verify --replay``, ``gli verify --goldens``
and a corrupted copy) is run from the command line and recorded in the plan summary; the corruption
and replay behaviour is covered in ``test_svc_verify_corruption.py`` and ``test_svc_replay.py``.
"""

from __future__ import annotations

import hashlib
import io
import json
import shutil
import subprocess
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

import pytest

from gli import cli, connectors
from gli.connectors import base

import test_svc_guards

PLANNING_COMMIT = "4f54bfc"
FROZEN_CODE_TREES = (
    "research/phase1/liqindex",
    "research/phase1/liqio",
    "tests/oracle",
    "tests/golden",
    "methodology",
)
FROZEN_DATA_TREES = ("tests/fixtures", "tests/fixtures_history", "tests/fixtures_returns")
METHODOLOGY = "methodology/gli-v1.0.toml"


# -- verbs ------------------------------------------------------------------------


def test_the_phase5_verbs_are_the_agreed_ones():
    """Plan 05-13 added history, components, explain, recompute and methodology (generated from the registry);
    plan 05-14 added the process entry points serve and mcp (D-06, D-08)."""
    assert sorted(cli.VERBS) == [
        "backfill",
        "canary",
        "components",
        "explain",
        "history",
        "latest",
        "mcp",
        "methodology",
        "override",
        "recompute",
        "run",
        "serve",
        "status",
        "verify",
    ]


@pytest.mark.parametrize("verb", sorted(cli.VERBS))
def test_every_verb_imports_with_its_arguments_and_main_functions(verb):
    import importlib

    module_name, prefix = cli.VERBS[verb]
    module = importlib.import_module(module_name)
    assert callable(getattr(module, f"{prefix}_arguments", None)), f"{module_name}.{prefix}_arguments"
    assert callable(getattr(module, f"{prefix}_main", None)), f"{module_name}.{prefix}_main"


def test_the_help_text_lists_every_verb():
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        code = cli.main(["--help"], ctx=cli.Context(stdout=out, stderr=err))
    assert code == 0
    text = out.getvalue() + err.getvalue()
    for verb in cli.VERBS:
        assert verb in text, f"gli --help does not list {verb}"


# -- connector routes -------------------------------------------------------------


def _routes():
    for name in connectors.KNOWN:
        connector = connectors.load(name)
        routes = getattr(connector, "routes", None)
        yield name, routes


def test_every_known_connector_declares_routes():
    for name, routes in _routes():
        assert routes, f"{name} declares no routes"
        assert all(isinstance(r, base.RouteInfo) for r in routes), name


def _fixture_exists(repo_root: Path, spec: str) -> bool:
    """A fixture spec is a file, a directory (trailing slash, holding at least one file) or a glob."""
    if "*" in spec:
        return any(path.is_file() for path in repo_root.glob(spec))
    path = repo_root / spec
    if spec.endswith("/"):
        return path.is_dir() and any(p.is_file() for p in path.iterdir())
    return path.is_file()


# A manual route takes a table the operator downloaded, so it has no recorded fixture of its own;
# ``test_svc_pboc_override.py`` proves it through the recorded balance sheet and money supply files.
MANUAL_ROLE = "manual"


def test_every_enabled_route_names_recorded_fixtures_that_exist(repo_root):
    problems = []
    enabled = 0
    for name, routes in _routes():
        for route in routes:
            if not route.enabled:
                continue
            enabled += 1
            if not route.fixtures and route.role != MANUAL_ROLE:
                problems.append(f"{name}:{route.route} is enabled and names no fixture")
            for fixture in route.fixtures:
                if not _fixture_exists(repo_root, fixture):
                    problems.append(f"{name}:{route.route} names a fixture that does not exist: {fixture}")
    assert enabled > 0
    assert problems == []


def test_disabled_routes_that_name_fixtures_name_existing_ones(repo_root):
    problems = [
        f"{name}:{route.route}: {fixture}"
        for name, routes in _routes()
        for route in routes
        if not route.enabled
        for fixture in route.fixtures
        if not _fixture_exists(repo_root, fixture)
    ]
    assert problems == []


def test_the_fixture_check_has_teeth(tmp_path):
    (tmp_path / "d").mkdir()
    (tmp_path / "d" / "a.json").write_text("{}", encoding="utf-8")
    (tmp_path / "empty").mkdir()
    assert _fixture_exists(tmp_path, "d/a.json")
    assert _fixture_exists(tmp_path, "d/")
    assert _fixture_exists(tmp_path, "d/*.json")
    assert not _fixture_exists(tmp_path, "d/missing.json")
    assert not _fixture_exists(tmp_path, "d/*.csv")
    assert not _fixture_exists(tmp_path, "empty/")
    assert not _fixture_exists(tmp_path, "nodir/")


def test_only_the_pboc_manual_route_has_no_recorded_fixture():
    bare = [
        f"{name}:{route.route}"
        for name, routes in _routes()
        for route in routes
        if route.enabled and not route.fixtures
    ]
    assert bare == ["pboc:manual"]


def test_every_disabled_route_carries_a_reason():
    problems = []
    disabled = 0
    for name, routes in _routes():
        for route in routes:
            if route.enabled:
                continue
            disabled += 1
            if not route.reason.strip():
                problems.append(f"{name}:{route.route} is disabled without a reason")
    assert disabled > 0
    assert problems == []


def test_a_planted_route_without_fixtures_or_reason_would_be_refused():
    with pytest.raises(ValueError):
        base.RouteInfo("X", "primary", False)  # disabled routes need a reason
    # an enabled route with no fixtures is constructible, so the check above is what catches it
    assert base.RouteInfo("X", "primary", True).fixtures == ()


# -- frozen trees -----------------------------------------------------------------


def _git(repo_root: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *args], cwd=repo_root, capture_output=True, text=True, check=False)


def _planning_commit_present(repo_root: Path) -> bool:
    return _git(repo_root, "cat-file", "-t", PLANNING_COMMIT).stdout.strip() == "commit"


@pytest.mark.parametrize("trees", [FROZEN_CODE_TREES, FROZEN_DATA_TREES], ids=["code", "data"])
def test_the_frozen_trees_are_unchanged_since_the_planning_commit(repo_root, trees):
    if not _planning_commit_present(repo_root):
        pytest.skip(f"commit {PLANNING_COMMIT} is not in this clone")
    result = _git(repo_root, "diff", "--stat", PLANNING_COMMIT, "--", *trees)
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == "", result.stdout


def test_the_methodology_hash_equals_its_sidecar_and_the_golden_manifest(repo_root):
    body = (repo_root / METHODOLOGY).read_bytes()
    digest = hashlib.sha256(body).hexdigest()
    sidecar = (repo_root / f"{METHODOLOGY}.sha256").read_text(encoding="utf-8").split()[0]
    manifest = json.loads((repo_root / "tests/golden/gli-v1.0/manifest.json").read_text(encoding="utf-8"))
    assert digest == sidecar
    assert digest == manifest["methodology_sha256"]


def test_the_frozen_tree_check_has_teeth(tmp_path):
    """A planted change in a throwaway repository shows up in the same ``git diff --stat`` call."""
    if shutil.which("git") is None:
        pytest.skip("git is not installed")
    (tmp_path / "methodology").mkdir()
    target = tmp_path / "methodology" / "m.toml"
    target.write_text("a = 1\n", encoding="utf-8")
    env = ["-c", "user.name=t", "-c", "user.email=t@example.org", "-c", "commit.gpgsign=false"]
    for args in (["init", "-q"], ["add", "."], [*env, "commit", "-q", "-m", "base"]):
        assert _git(tmp_path, *args).returncode == 0
    assert _git(tmp_path, "diff", "--stat", "HEAD", "--", "methodology").stdout.strip() == ""
    target.write_text("a = 2\n", encoding="utf-8")
    assert "m.toml" in _git(tmp_path, "diff", "--stat", "HEAD", "--", "methodology").stdout


# -- import direction -------------------------------------------------------------


def test_no_file_under_src_gli_imports_a_research_module(repo_root):
    assert test_svc_guards.find_research_imports_in_service(repo_root) == []
