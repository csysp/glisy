"""AST import boundary over the formula package (V-04, D-16, T-2-18).

The formula opens no file and no network connection: ``liqindex`` may import only the
standard-library modules listed below, numpy, pandas and itself, and must not call the
name ``open``. The check is the function ``forbidden_imports``; the tests run it on the real
package and on planted temporary modules, so it is shown to fail when it should.
"""

from __future__ import annotations

import ast
from pathlib import Path

LIQINDEX = Path(__file__).resolve().parents[1] / "liqindex"

ALLOWED = frozenset(
    {
        "__future__",
        "math",
        "decimal",
        "dataclasses",
        "typing",
        "collections",
        "itertools",
        "functools",
        "datetime",
        "hashlib",
        "json",
        "numpy",
        "pandas",
        "liqindex",
    }
)
FORBIDDEN = frozenset(
    {
        "os",
        "sys",
        "pathlib",
        "io",
        "subprocess",
        "socket",
        "urllib",
        "http",
        "httpx",
        "httpx2",
        "requests",
        "recorder",
        "clients",
        "parse_pboc",
        "pboc_history",
        "liqio",
        "tomllib",
        "nbclient",
        "scipy",
        "statsmodels",
    }
)
FORBIDDEN_CALLS = frozenset({"open", "__import__"})


def forbidden_imports(paths):
    """Violations (``"<file>:<line>: <what>"``) in the given Python files; empty means clean."""
    violations = []
    for path in sorted(Path(p) for p in paths):
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                roots = [alias.name.split(".")[0] for alias in node.names]
            elif isinstance(node, ast.ImportFrom):
                roots = [] if node.level else [(node.module or "").split(".")[0]]  # relative: inside the package
            else:
                roots = []
            for root in roots:
                if root in FORBIDDEN:
                    violations.append(f"{path.name}:{node.lineno}: imports forbidden module {root}")
                elif root not in ALLOWED:
                    violations.append(f"{path.name}:{node.lineno}: imports {root}, which is not on the allowed list")
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in FORBIDDEN_CALLS:
                violations.append(f"{path.name}:{node.lineno}: calls {node.func.id}()")
    return violations


def _package_files():
    return sorted(LIQINDEX.glob("*.py"))


def test_the_package_files_exist():
    names = {p.name for p in _package_files()}
    assert {"__init__.py", "stages.py", "pipeline.py", "compare.py"} <= names


def test_liqindex_imports_only_what_the_boundary_allows():
    assert forbidden_imports(_package_files()) == []


def test_a_planted_module_importing_os_or_httpx_fails_the_same_check(tmp_path):
    clean = tmp_path / "clean.py"
    clean.write_text("import math\nimport numpy as np\nfrom pandas import Series\nfrom . import stages\n")
    assert forbidden_imports([clean]) == []
    for source in (
        "import os\n",
        "import os.path\n",
        "import httpx\n",
        "from httpx2 import Client\n",
        "from pathlib import Path\n",
        "import scipy.stats\n",
        "from liqio import inputs\n",
        "import tomllib\n",
        "import urllib.request\n",
        "import csv\n",  # not forbidden by name, but not on the allowed list either
    ):
        planted = tmp_path / "planted.py"
        planted.write_text(source)
        assert forbidden_imports([planted]) != [], source


def test_a_planted_open_call_fails_the_same_check(tmp_path):
    planted = tmp_path / "reads.py"
    planted.write_text("import math\n\n\ndef load():\n    return open('methodology/gli-v1.0.toml').read()\n")
    found = forbidden_imports([planted])
    assert len(found) == 1 and "open()" in found[0]
    dynamic = tmp_path / "dynamic.py"
    dynamic.write_text("mod = __import__('os')\n")
    assert forbidden_imports([dynamic]) != []


def test_forbidden_names_are_not_on_the_allowed_list():
    assert not (ALLOWED & FORBIDDEN)
    assert {"os", "sys", "httpx", "recorder", "liqio", "scipy", "statsmodels"} <= FORBIDDEN


def test_no_scipy_anywhere_in_the_formula_text():
    for path in _package_files():
        text = path.read_text(encoding="utf-8")
        assert "import scipy" not in text and "from scipy" not in text, path.name
