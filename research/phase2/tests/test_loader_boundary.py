"""Boundary rules for the returns loader and the pull script (D-10, D-14, T-3-13, T-3-20).

``returns_loader.py`` may import only a short standard-library list, and may never extract an
archive, evaluate text or open a path built from an archive member name. Neither
``returns_loader.py`` nor ``pull_returns.py`` may import the index code or a statistics or data
frame package, or name the golden, expected-value or Phase 2 results roots. The checks are functions of a
file path, so planted files in ``tmp_path`` prove each rule has teeth. Research tooling for
brief phase 2, not the ``gli`` package (K36).
"""

from __future__ import annotations

import ast
from pathlib import Path

LOADER = "research/phase2/returns_loader.py"
PULL = "research/phase2/pull_returns.py"

LOADER_ALLOWED_IMPORTS = {
    "__future__",
    "csv",
    "dataclasses",
    "datetime",
    "io",
    "json",
    "math",
    "re",
    "typing",
    "zipfile",
}
FORBIDDEN_IMPORTS = {
    "liqindex",
    "liqio",
    "inference",
    "power_rules",
    "alignment",
    "validate",
    "numpy",
    "pandas",
    "scipy",
    "statsmodels",
}
FORBIDDEN_STRINGS = ("tests/golden", "expected_monthly", "phase1/results")
FORBIDDEN_CALLS = {"extractall", "extract", "eval", "exec"}
MEMBER_NAMES = {"member", "info", "infos", "zinfo", "filename", "arcname"}


def _imports(tree: ast.AST) -> set[str]:
    found = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            found.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            found.add(node.module.split(".")[0])
    return found


def _call_name(node: ast.Call) -> str:
    if isinstance(node.func, ast.Attribute):
        return node.func.attr
    if isinstance(node.func, ast.Name):
        return node.func.id
    return ""


def loader_violations(path: Path) -> list[str]:
    """Rule breaks in a loader-like file: imports, extraction, eval, member-named opens."""
    tree = ast.parse(path.read_text(encoding="utf-8"))
    problems = [f"imports {name}" for name in sorted(_imports(tree) - LOADER_ALLOWED_IMPORTS)]
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        name = _call_name(node)
        if name in FORBIDDEN_CALLS:
            problems.append(f"calls {name}")
        if name == "open" and isinstance(node.func, ast.Name):
            names = {n.id for arg in node.args for n in ast.walk(arg) if isinstance(n, ast.Name)}
            if names & MEMBER_NAMES:
                problems.append("opens a path built from an archive member name")
    return problems


def common_violations(path: Path) -> list[str]:
    """Rule breaks for any file that must not see the index or a statistics package."""
    text = path.read_text(encoding="utf-8")
    tree = ast.parse(text)
    problems = [f"imports {name}" for name in sorted(_imports(tree) & FORBIDDEN_IMPORTS)]
    problems += [f"names {s!r}" for s in FORBIDDEN_STRINGS if s in text]
    return problems


def test_loader_imports_only_the_allowed_standard_library(repo_root):
    assert loader_violations(repo_root / LOADER) == []


def test_loader_and_pull_script_cannot_see_the_index_or_statistics(repo_root):
    assert common_violations(repo_root / LOADER) == []
    assert common_violations(repo_root / PULL) == []


def test_pull_script_calls_no_extraction_or_eval(repo_root):
    tree = ast.parse((repo_root / PULL).read_text(encoding="utf-8"))
    called = {_call_name(n) for n in ast.walk(tree) if isinstance(n, ast.Call)}
    assert not (called & FORBIDDEN_CALLS)


def test_a_planted_index_import_fails_the_boundary(tmp_path):
    planted = tmp_path / "loader.py"
    planted.write_text("import liqindex\nimport pandas as pd\n", encoding="utf-8")
    assert {"imports liqindex", "imports pandas"} <= set(loader_violations(planted))
    assert {"imports liqindex", "imports pandas"} <= set(common_violations(planted))


def test_a_planted_extractall_or_eval_fails_the_boundary(tmp_path):
    planted = tmp_path / "loader.py"
    planted.write_text("import zipfile\nzipfile.ZipFile('a').extractall('.')\neval('1')\n", encoding="utf-8")
    assert {"calls extractall", "calls eval"} <= set(loader_violations(planted))


def test_a_planted_open_of_a_member_name_fails_the_boundary(tmp_path):
    planted = tmp_path / "loader.py"
    planted.write_text("def f(member):\n    return open('out/' + member)\n", encoding="utf-8")
    assert "opens a path built from an archive member name" in loader_violations(planted)


def test_a_planted_golden_path_fails_the_boundary(tmp_path):
    planted = tmp_path / "pull.py"
    planted.write_text("ROOT = 'tests/golden'\nX = 'expected_monthly'\n", encoding="utf-8")
    assert len(common_violations(planted)) == 2
