"""Guards for the independent test oracle (plan 02-07; D-19, C17, threat T-2-19).

The oracle (``tests/oracle/*.py``) is worth something only while it shares no code with the
formula under test, so two AST checks hold it apart:

* every module in ``tests/oracle/`` imports only the standard library (a short allow-list of
  modules; no pandas, no numpy, nothing from ``research/phase1``);
* no module under ``research/phase1/liqindex/`` (present or not yet present) imports
  ``plain_oracle`` or ``synthetic_inputs`` or anything under ``tests.oracle``.

Each guard is a function of a base directory, so the planted-file tests at the bottom run the
same function against ``tmp_path`` and prove the guard has teeth. The generator and the full
window oracle run are tested further down.

Research tooling, not the ``gli`` package (K36).
"""

from __future__ import annotations

import ast
from pathlib import Path

ORACLE_ROOT = "tests/oracle"
FORMULA_ROOT = "research/phase1/liqindex"
ALLOWED_IMPORTS = frozenset(
    {
        "__future__",
        "tomllib",
        "csv",
        "math",
        "statistics",
        "decimal",
        "datetime",
        "random",
        "json",
        "typing",
        "dataclasses",
        "pathlib",
        "itertools",
        "collections",
        "functools",
    }
)
ORACLE_MODULES = frozenset({"plain_oracle", "synthetic_inputs"})


def _imports(path: Path):
    """Yield ``(dotted module, level)`` for every import statement in the file (names of ``from x import y`` as ``x.y`` too)."""
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                yield alias.name, 0
        elif isinstance(node, ast.ImportFrom):
            module = node.module or ""
            yield module, node.level
            for alias in node.names:
                yield (module + "." + alias.name).lstrip("."), node.level


def find_non_stdlib_oracle_imports(base: Path) -> list[str]:
    problems = []
    for path in sorted((base / ORACLE_ROOT).glob("*.py")):
        for module, level in _imports(path):
            top = module.split(".")[0]
            if level > 0:
                problems.append(f"{path.name}: relative import {module!r}")
            elif top not in ALLOWED_IMPORTS:
                problems.append(f"{path.name}: imports {module!r}")
    return sorted(set(problems))


def find_formula_modules_importing_the_oracle(base: Path) -> list[str]:
    problems = []
    root = base / FORMULA_ROOT
    for path in sorted(root.rglob("*.py")) if root.is_dir() else []:
        for module, _ in _imports(path):
            parts = module.split(".")
            if ORACLE_MODULES & set(parts) or module == "tests.oracle" or module.startswith("tests.oracle."):
                problems.append(f"{path.relative_to(base).as_posix()}: imports {module!r}")
    return sorted(set(problems))


# -- the real tree ------------------------------------------------------------------------


def test_the_oracle_modules_import_only_the_standard_library(repo_root):
    assert (repo_root / ORACLE_ROOT / "plain_oracle.py").is_file()  # not vacuous
    assert find_non_stdlib_oracle_imports(repo_root) == []


def test_no_formula_module_imports_the_oracle_or_the_generator(repo_root):
    assert find_formula_modules_importing_the_oracle(repo_root) == []


# -- planted files prove each guard has teeth ---------------------------------------------


def _write(base: Path, rel: str, text: str) -> None:
    path = base / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def test_planted_third_party_or_package_imports_fail_the_oracle_guard(tmp_path):
    _write(tmp_path, "tests/oracle/ok.py", "from __future__ import annotations\nimport math\nfrom decimal import Decimal\n")
    assert find_non_stdlib_oracle_imports(tmp_path) == []
    for line, needle in (
        ("import numpy as np\n", "numpy"),
        ("import pandas\n", "pandas"),
        ("from liqindex import compare\n", "liqindex"),
        ("import liqindex.pipeline\n", "liqindex.pipeline"),
        ("from liqio import methodology_file\n", "liqio"),
        ("import os\n", "os"),
        ("from . import sibling\n", "relative import"),
    ):
        _write(tmp_path, "tests/oracle/bad.py", line)
        problems = find_non_stdlib_oracle_imports(tmp_path)
        assert any(needle in p for p in problems), (line, problems)
    (tmp_path / "tests/oracle/bad.py").unlink()
    assert find_non_stdlib_oracle_imports(tmp_path) == []


def test_planted_oracle_imports_in_the_formula_package_fail_the_guard(tmp_path):
    assert find_formula_modules_importing_the_oracle(tmp_path) == []  # an absent package passes
    _write(tmp_path, "research/phase1/liqindex/clean.py", "import math\nfrom statistics import median\n")
    assert find_formula_modules_importing_the_oracle(tmp_path) == []
    for line in (
        "import plain_oracle\n",
        "from plain_oracle import compute\n",
        "import synthetic_inputs\n",
        "from synthetic_inputs import generate\n",
        "from tests.oracle import plain_oracle\n",
        "from tests.oracle.plain_oracle import compute\n",
    ):
        _write(tmp_path, "research/phase1/liqindex/bad.py", line)
        problems = find_formula_modules_importing_the_oracle(tmp_path)
        assert problems, line
        assert all(p.startswith("research/phase1/liqindex/bad.py") for p in problems)
    # a mention in a comment or docstring is not an import
    _write(tmp_path, "research/phase1/liqindex/bad.py", '"""compared against plain_oracle in plan 02-08"""\n# plain_oracle\n')
    assert find_formula_modules_importing_the_oracle(tmp_path) == []
