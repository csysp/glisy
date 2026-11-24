"""Guards for the service trees (plan 04-02): D8 naming, D-06 one formula and one package,
unique test basenames, and the layout of ``tests/service``.

* D8: neither trademarked dollar-index name (built from halves here, so this file holds neither)
  appears in the text or in any file or directory name under ``src/gli``, ``tests/service`` or
  ``tests/fixtures_service``.
* D-06: ``src/gli`` is the only package named ``gli``; the formula exists once. ``src/gli`` imports
  no research module (the frozen research copy and the independent oracle act as checks, never as
  dependencies), and no research code imports ``gli``.
* pytest imports test modules by basename, so basenames must be unique across the three research
  test trees and ``tests/service`` (a duplicate breaks whole-suite collection).
* ``tests/service`` has no ``__init__.py`` and holds only ``conftest.py``, ``test_svc_*.py`` and
  ``svc_*.py`` files, so none of its modules can shadow a research module.

Each guard is a function of a base directory and module-level relative roots, so the planted-file
tests at the bottom run the same function against ``tmp_path`` and prove every guard has teeth.
"""

from __future__ import annotations

import ast
import re
from pathlib import Path

import pytest

# -- constants --------------------------------------------------------------------

FORBIDDEN = ("DX" + "Y", "US" + "DX")
SERVICE_ROOTS = ("src/gli", "tests/service", "tests/fixtures_service")
TEXT_SUFFIXES = {".py", ".toml", ".md", ".json", ".txt", ".csv", ".htm", ".html"}

GLI_SCAN_ROOTS = ("research", "tests", "methodology", "docs")
RESEARCH_ROOTS = ("research/phase0", "research/phase1", "research/phase2", "tests/oracle")
# Research modules the service must never import, named here as well as discovered from the tree.
RESEARCH_MODULES = (
    "liqindex",
    "liqio",
    "goldens",
    "cases",
    "recorder",
    "clients",
    "parse_pboc",
    "pboc_history",
    "plain_oracle",
    "synthetic_inputs",
    "scrub_check",
    "research",
)
TEST_TREES = (
    "research/phase0/tests",
    "research/phase1/tests",
    "research/phase2/tests",
    "tests/service",
)
SERVICE_TESTS = "tests/service"
SERVICE_TEST_NAME = re.compile(r"^(?:conftest|test_svc_[A-Za-z0-9_]+|svc_[A-Za-z0-9_]+)\.py$")
SKIP_DIRS = {"__pycache__", ".ipynb_checkpoints"}


# -- helpers ----------------------------------------------------------------------


def _walk(root: Path):
    """Every path under ``root`` (files and directories), skipping bytecode caches."""
    if not root.exists():
        return
    for path in sorted(root.rglob("*")):
        if any(part in SKIP_DIRS for part in path.relative_to(root).parts):
            continue
        yield path


def _files(root: Path, suffixes: set[str] | None = None):
    for path in _walk(root):
        if path.is_file() and (suffixes is None or path.suffix.lower() in suffixes):
            yield path


def _rel(base: Path, path: Path) -> str:
    return path.relative_to(base).as_posix()


def _imported_modules(path: Path) -> list[str]:
    """Absolute module names imported by a Python file (relative imports stay inside the package)."""
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    names: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            names.append(node.module)
    return names


def _top_level_research_modules(base: Path) -> set[str]:
    """Names importable from the research roots: module stems and directories holding Python."""
    found = set(RESEARCH_MODULES)
    for name in RESEARCH_ROOTS:
        root = base / name
        if not root.is_dir():
            continue
        for child in root.iterdir():
            if child.name in SKIP_DIRS:
                continue
            if child.is_file() and child.suffix == ".py":
                found.add(child.stem)
            elif child.is_dir() and any(child.rglob("*.py")):
                found.add(child.name)
    return found


# -- D8: naming -------------------------------------------------------------------


def find_forbidden_names_service(base: Path) -> list[str]:
    problems = []
    for name in SERVICE_ROOTS:
        root = base / name
        for path in _walk(root):
            rel = _rel(base, path)
            for word in FORBIDDEN:
                if word.lower() in rel.lower():
                    problems.append(f"{rel}: the path contains a forbidden dollar-index name")
            if path.is_file() and path.suffix.lower() in TEXT_SUFFIXES:
                text = re.sub(r"https?://\S+", "", path.read_text(encoding="utf-8", errors="replace")).lower()
                for word in FORBIDDEN:
                    if word.lower() in text:
                        problems.append(f"{rel}: contains a forbidden dollar-index name")
    return sorted(set(problems))


# -- D-06: one package, one direction ---------------------------------------------


def find_second_gli_package(base: Path) -> list[str]:
    problems = []
    for name in GLI_SCAN_ROOTS:
        for path in _walk(base / name):
            if (path.is_dir() and path.name == "gli") or (path.is_file() and path.name == "gli.py"):
                problems.append(_rel(base, path))
    return problems


def find_research_imports_in_service(base: Path) -> list[str]:
    forbidden = _top_level_research_modules(base)
    problems = []
    for path in _files(base / "src" / "gli", {".py"}):
        for module in _imported_modules(path):
            if module.split(".")[0] in forbidden:
                problems.append(f"{_rel(base, path)}: imports research module {module}")
    return problems


def find_gli_imports_in_research(base: Path) -> list[str]:
    problems = []
    for path in _files(base / "research", {".py"}):
        for module in _imported_modules(path):
            if module.split(".")[0] == "gli":
                problems.append(f"{_rel(base, path)}: imports {module}")
    return problems


# -- test layout ------------------------------------------------------------------


def find_duplicate_basenames_all(base: Path) -> list[str]:
    seen: dict[str, str] = {}
    problems = []
    for tree in TEST_TREES:
        for path in _files(base / tree, {".py"}):
            if path.name in ("conftest.py", "__init__.py"):
                continue
            rel = _rel(base, path)
            if path.name in seen:
                problems.append(f"{rel}: same basename as {seen[path.name]}")
            else:
                seen[path.name] = rel
    return problems


def find_service_layout_problems(base: Path) -> list[str]:
    problems = []
    for path in _files(base / SERVICE_TESTS, {".py"}):
        rel = _rel(base, path)
        if path.name == "__init__.py":
            problems.append(f"{rel}: tests/service must not be a package")
        elif not SERVICE_TEST_NAME.match(path.name):
            problems.append(f"{rel}: not conftest.py, test_svc_*.py or svc_*.py")
    return problems


# -- the real tree ----------------------------------------------------------------


def test_no_forbidden_dollar_index_name_in_the_service_trees(repo_root):
    assert find_forbidden_names_service(repo_root) == []


def test_src_gli_is_the_only_gli_package(repo_root):
    assert find_second_gli_package(repo_root) == []
    assert (repo_root / "src" / "gli" / "__init__.py").is_file()


def test_src_gli_imports_no_research_module(repo_root):
    assert find_research_imports_in_service(repo_root) == []


def test_research_imports_no_gli(repo_root):
    assert find_gli_imports_in_research(repo_root) == []


def test_test_basenames_are_unique_across_all_four_trees(repo_root):
    assert find_duplicate_basenames_all(repo_root) == []


def test_tests_service_has_the_agreed_layout(repo_root):
    assert find_service_layout_problems(repo_root) == []


def test_the_research_module_list_is_read_from_the_tree(repo_root):
    found = _top_level_research_modules(repo_root)
    assert {"liqindex", "liqio", "plain_oracle", "synthetic_inputs", "recorder"} <= found
    assert "gli" not in found


# -- teeth: planted files must be reported ----------------------------------------


def _touch(base: Path, rel: str, text: str = "x = 1\n") -> None:
    path = base / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


@pytest.mark.parametrize("word", FORBIDDEN)
def test_planted_forbidden_name_in_src_gli_text_is_reported(tmp_path, word):
    _touch(tmp_path, "src/gli/x.py", f"label = '{word}'\n")
    assert any("src/gli/x.py" in p for p in find_forbidden_names_service(tmp_path))


@pytest.mark.parametrize("word", FORBIDDEN)
def test_planted_forbidden_name_in_a_file_name_under_the_fixtures_is_reported(tmp_path, word):
    _touch(tmp_path, f"tests/fixtures_service/{word.lower()}_x.csv", "a,b\n")
    assert any("fixtures_service" in p and "path" in p for p in find_forbidden_names_service(tmp_path))


def test_planted_forbidden_name_in_a_directory_name_is_reported(tmp_path):
    _touch(tmp_path, f"tests/service/{FORBIDDEN[0].lower()}/ok.py")
    assert find_forbidden_names_service(tmp_path)


def test_a_forbidden_name_inside_a_url_or_outside_the_roots_is_not_reported(tmp_path):
    _touch(tmp_path, "src/gli/x.py", f"# see https://example.org/{FORBIDDEN[0]}/x\n")
    _touch(tmp_path, f"docs/{FORBIDDEN[1]}.md", f"{FORBIDDEN[1]}\n")
    assert find_forbidden_names_service(tmp_path) == []


def test_planted_second_gli_package_or_module_is_reported(tmp_path):
    (tmp_path / "tests" / "service" / "gli").mkdir(parents=True)
    assert "tests/service/gli" in find_second_gli_package(tmp_path)
    _touch(tmp_path, "research/phase2/gli.py")
    assert "research/phase2/gli.py" in find_second_gli_package(tmp_path)
    (tmp_path / "docs" / "gli").mkdir(parents=True)
    assert "docs/gli" in find_second_gli_package(tmp_path)


def test_a_planted_src_gli_package_is_allowed(tmp_path):
    _touch(tmp_path, "src/gli/__init__.py")
    assert find_second_gli_package(tmp_path) == []


@pytest.mark.parametrize(
    "statement",
    [
        "import liqindex\n",
        "from liqindex.core import x\n",
        "from liqio import methodology_file\n",
        "import plain_oracle as oracle\n",
        "from research.phase1 import liqindex\n",
        "import synthetic_inputs\n",
    ],
)
def test_planted_research_import_in_src_gli_is_reported(tmp_path, statement):
    _touch(tmp_path, "src/gli/x.py", statement)
    assert any("src/gli/x.py: imports research module" in p for p in find_research_imports_in_service(tmp_path))


def test_a_research_module_found_in_the_tree_is_also_forbidden(tmp_path):
    _touch(tmp_path, "research/phase2/newthing.py")
    _touch(tmp_path, "src/gli/x.py", "import newthing\n")
    assert find_research_imports_in_service(tmp_path)


def test_ordinary_and_relative_imports_in_src_gli_are_allowed(tmp_path):
    _touch(tmp_path, "src/gli/x.py", "import json\nfrom gli import cli\nfrom . import y\nfrom .z import w\n")
    assert find_research_imports_in_service(tmp_path) == []


def test_planted_gli_import_in_research_is_reported(tmp_path):
    _touch(tmp_path, "research/phase2/x.py", "from gli import cli\n")
    _touch(tmp_path, "research/phase1/y.py", "import gli.core\n")
    problems = find_gli_imports_in_research(tmp_path)
    assert any("research/phase2/x.py" in p for p in problems)
    assert any("research/phase1/y.py" in p for p in problems)


def test_a_module_that_merely_starts_with_gli_is_not_flagged(tmp_path):
    _touch(tmp_path, "research/phase2/x.py", "import glimmer\nfrom gliding import x\n")
    assert find_gli_imports_in_research(tmp_path) == []


def test_planted_duplicate_basename_across_the_trees_is_reported(tmp_path):
    _touch(tmp_path, "research/phase1/tests/test_modes.py")
    _touch(tmp_path, "tests/service/test_modes.py")
    problems = find_duplicate_basenames_all(tmp_path)
    assert any("tests/service/test_modes.py" in p and "same basename" in p for p in problems)


def test_conftest_and_init_may_repeat_across_the_trees(tmp_path):
    for tree in TEST_TREES:
        _touch(tmp_path, f"{tree}/conftest.py")
        _touch(tmp_path, f"{tree}/__init__.py")
    assert find_duplicate_basenames_all(tmp_path) == []


def test_planted_service_layout_violations_are_reported(tmp_path):
    _touch(tmp_path, "tests/service/test_other.py")
    _touch(tmp_path, "tests/service/__init__.py")
    problems = find_service_layout_problems(tmp_path)
    assert any("test_other.py" in p for p in problems)
    assert any("must not be a package" in p for p in problems)


def test_the_agreed_service_names_pass_the_layout_guard(tmp_path):
    for name in ("conftest.py", "test_svc_cli.py", "svc_helpers.py"):
        _touch(tmp_path, f"tests/service/{name}")
    assert find_service_layout_problems(tmp_path) == []
