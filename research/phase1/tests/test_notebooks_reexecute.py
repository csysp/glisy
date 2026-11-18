"""Every notebook re-executes offline and reproduces its committed results (plan 02-13; V-15, D-21, T-2-30).

Fast checks (static): no code cell of a committed notebook imports or names a network or recorder
module or calls a fetch function; each committed ``.ipynb`` is exactly what ``nbrun.build`` makes
from its percent-format cells file (same cell sources, same order, same ids); the five notebooks
exist and each carries the canonical sources cell.

Slow checks: each notebook is executed by ``nbrun`` in a fresh kernel with a dead proxy, with the
results redirected to a temporary directory (``NBRUN_RESULTS_DIR``) and the executed notebook
written there too, so the committed notebooks and results files are never overwritten. The results
file written by the re-execution must equal the committed one value by value: numbers within
relative 1e-9 (the shared comparator), strings, booleans and lists of strings exactly. A mismatch
is reported with the notebook, the key path and both values; it is not patched here. Charts a
notebook writes under ``docs/prototype/`` are restored after the run and must have had identical
bytes.

Research tooling, not the ``gli`` package (K36).
"""

from __future__ import annotations

import ast
import json
from pathlib import Path

import nbformat
import nbrun
import pytest
from liqindex import compare

NOTEBOOKS = ("00_calibration", "01_history", "02_variants", "03_diagnostics", "04_modes")
FORBIDDEN_MODULES = {"httpx", "httpx2", "requests", "urllib", "urllib3", "socket", "recorder", "clients", "pull_history", "pull_pboc"}
FETCH_CALL_PREFIXES = ("fetch", "pull_", "download", "urlopen", "urlretrieve")
NOTEBOOK_DIR = "research/phase1/notebooks"
RESULTS_DIR = "research/phase1/results"
CHART_DIR = "docs/prototype"


@pytest.fixture(scope="module")
def notebook_dir(repo_root):
    return repo_root / NOTEBOOK_DIR


def network_names(source: str) -> list[str]:
    """Network or recorder modules a code cell imports or names, and fetch calls it makes."""
    found = []
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            found += [a.name for a in node.names if a.name.split(".")[0] in FORBIDDEN_MODULES]
        elif isinstance(node, ast.ImportFrom):
            if node.module and node.module.split(".")[0] in FORBIDDEN_MODULES:
                found.append(node.module)
        elif isinstance(node, ast.Name) and node.id in FORBIDDEN_MODULES:
            found.append(node.id)
        elif isinstance(node, ast.Call):
            func = node.func
            name = func.id if isinstance(func, ast.Name) else func.attr if isinstance(func, ast.Attribute) else ""
            if name.startswith(FETCH_CALL_PREFIXES):
                found.append(f"{name}()")
    return found


def read_notebook(path: Path):
    return nbformat.read(str(path), as_version=4)


def cell_triples(nb):
    return [(cell.cell_type, cell.source, cell.id) for cell in nb.cells]


# -- fast: static checks ------------------------------------------------------------------


def test_at_least_five_notebooks_exist_and_each_has_its_cells_file(notebook_dir):
    committed = sorted(p.stem for p in notebook_dir.glob("*.ipynb"))
    assert committed == list(NOTEBOOKS)
    for name in NOTEBOOKS:
        assert (notebook_dir / f"{name}.cells.py").is_file()


@pytest.mark.parametrize("name", NOTEBOOKS)
def test_each_notebook_carries_the_canonical_sources_cell(notebook_dir, repo_root, name):
    sources = (repo_root / nbrun.SOURCES_FILE).read_text(encoding="utf-8")
    nb = read_notebook(notebook_dir / f"{name}.ipynb")
    markdown = [cell.source for cell in nb.cells if cell.cell_type == "markdown"]
    assert sources in markdown


@pytest.mark.parametrize("name", NOTEBOOKS)
def test_no_code_cell_imports_a_network_or_recorder_module_or_fetches(notebook_dir, name):
    nb = read_notebook(notebook_dir / f"{name}.ipynb")
    code = [cell for cell in nb.cells if cell.cell_type == "code"]
    assert code, name
    for cell in code:
        assert network_names(cell.source) == [], f"{name} {cell.id}"


@pytest.mark.parametrize(
    "source, expected",
    [
        ("import httpx", ["httpx"]),
        ("import httpx2 as h", ["httpx2"]),
        ("from urllib import request", ["urllib"]),
        ("import urllib.request", ["urllib.request"]),
        ("import socket", ["socket"]),
        ("import recorder", ["recorder"]),
        ("from clients.fred import x", ["clients.fred"]),
        ("requests.get('x')", ["requests"]),
        ("urlopen('x')", ["urlopen()"]),
        ("pull_history.run()", ["pull_history"]),
        ("fetch_series('x')", ["fetch_series()"]),
        ("import numpy as np\nx = np.zeros(3)", []),
    ],
)
def test_the_static_scan_finds_planted_network_code_and_passes_plain_code(source, expected):
    found = network_names(source)
    if expected:
        assert any(e in found for e in expected), found
    else:
        assert found == []


@pytest.mark.parametrize("name", NOTEBOOKS)
def test_each_committed_notebook_is_what_nbrun_builds_from_its_cells_file(notebook_dir, name):
    built = nbrun.build(notebook_dir / f"{name}.cells.py")
    committed = read_notebook(notebook_dir / f"{name}.ipynb")
    assert cell_triples(built) == cell_triples(committed)
    assert [t[2] for t in cell_triples(built)] == [f"c{i:02d}" for i in range(len(built.cells))]  # deterministic ids


def test_an_edited_cell_makes_the_notebook_differ_from_its_cells_file(notebook_dir):
    built = nbrun.build(notebook_dir / "01_history.cells.py")
    committed = read_notebook(notebook_dir / "01_history.ipynb")
    committed.cells[2].source += "\n# edited"
    assert cell_triples(built) != cell_triples(committed)
    committed.cells[2].source = committed.cells[2].source[: -len("\n# edited")]
    committed.cells.pop()
    assert cell_triples(built) != cell_triples(committed)


# -- the value-by-value comparison of two results files ---------------------------------------


def result_differences(committed, rerun, where="values") -> list[str]:
    """Differences between two parsed results files: numbers within the shared tolerance, the rest exactly."""
    if isinstance(committed, dict) and isinstance(rerun, dict):
        problems = []
        for key in sorted(set(committed) | set(rerun)):
            if key not in committed or key not in rerun:
                problems.append(f"{where}.{key}: present in only one of committed {key in committed} and re-executed {key in rerun}")
            else:
                problems += result_differences(committed[key], rerun[key], f"{where}.{key}")
        return problems
    if isinstance(committed, list) and isinstance(rerun, list):
        if len(committed) != len(rerun):
            return [f"{where}: committed length {len(committed)}, re-executed {len(rerun)}"]
        problems = []
        for i, (a, b) in enumerate(zip(committed, rerun)):
            problems += result_differences(a, b, f"{where}[{i}]")
        return problems
    if isinstance(committed, bool) or isinstance(rerun, bool) or isinstance(committed, str) or isinstance(rerun, str) or committed is None or rerun is None:
        same = committed == rerun and type(committed) is type(rerun)
    elif isinstance(committed, (int, float)) and isinstance(rerun, (int, float)):
        same = compare.close(rerun, committed)
    else:
        same = committed == rerun
    return [] if same else [f"{where}: committed {committed!r}, re-executed {rerun!r}"]


def test_the_result_comparison_accepts_the_tolerance_and_finds_each_kind_of_change():
    base = {"a": {"value": 1.5, "cell": "c01"}, "b": {"value": ["x", "y"], "cell": "c02"}, "c": {"value": True, "cell": "c03"}, "d": {"value": "text", "cell": "c04"}, "e": {"value": None, "cell": "c05"}}
    assert result_differences(base, json.loads(json.dumps(base))) == []

    def changed(key, value):
        other = json.loads(json.dumps(base))
        other[key]["value"] = value
        return result_differences(base, other)

    assert changed("a", 1.5 * (1 + 1e-10)) == []  # inside the relative tolerance
    assert len(changed("a", 1.5 * (1 + 1e-6))) == 1 and changed("a", 1.5 * (1 + 1e-6))[0].startswith("values.a.value: committed 1.5")
    assert len(changed("a", 2)) == 1
    assert len(changed("b", ["x", "z"])) == 1 and len(changed("b", ["x"])) == 1
    assert len(changed("c", False)) == 1 and len(changed("c", 1)) == 1  # a boolean is not a number
    assert len(changed("d", "texT")) == 1
    assert len(changed("e", 0.0)) == 1
    missing = json.loads(json.dumps(base))
    del missing["d"]
    assert len(result_differences(base, missing)) == 1


def test_every_committed_results_file_parses_as_plain_json_with_values(repo_root):
    for path in sorted((repo_root / RESULTS_DIR).glob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"), parse_constant=lambda c: (_ for _ in ()).throw(ValueError(c)))
        assert set(data) == {"notebook", "vintage", "preregistered_sha256", "methodology_sha256", "values"}, path.name
        assert data["vintage"] == "current vintage" and data["values"], path.name


# -- slow: re-execute each notebook offline ---------------------------------------------------


def _chart_snapshot(repo_root):
    folder = repo_root / CHART_DIR
    return {p: p.read_bytes() for p in sorted(folder.glob("*.svg"))} if folder.is_dir() else {}


@pytest.mark.slow
@pytest.mark.parametrize("name", NOTEBOOKS)
def test_re_executing_a_notebook_offline_reproduces_its_committed_results(name, tmp_path, monkeypatch, repo_root):
    monkeypatch.setenv("NBRUN_RESULTS_DIR", str(tmp_path))
    before = _chart_snapshot(repo_root)
    changed = []
    try:
        nb = nbrun.build(repo_root / NOTEBOOK_DIR / f"{name}.cells.py")
        nbrun.execute(nb, repo_root)
        nbrun.write(nb, tmp_path / f"{name}.ipynb")
    finally:
        for path, data in before.items():  # a notebook's charts are restored: committed files are never left changed
            if path.read_bytes() != data:
                changed.append(path.name)
                path.write_bytes(data)
    written = sorted(p for p in tmp_path.glob("*.json"))
    assert len(written) == 1, f"{name} wrote {[p.name for p in written]} to the results directory"
    committed = json.loads((repo_root / RESULTS_DIR / written[0].name).read_text(encoding="utf-8"))
    rerun = json.loads(written[0].read_text(encoding="utf-8"))
    assert committed["notebook"] == rerun["notebook"]
    problems = result_differences(committed, rerun, "results")
    assert not problems, f"{name}: " + "\n".join(problems[:20])
    assert not changed, f"{name} wrote charts that differ from the committed bytes: {changed}"
