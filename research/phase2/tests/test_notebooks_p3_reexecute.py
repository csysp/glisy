"""Every Phase 3 notebook re-executes offline and reproduces its committed results (V-15, D-10, T-3-32, T-3-33).

The notebooks are discovered from the ``*.cells.py`` files under ``research/phase2/notebooks`` (protocol
version 1, superseded and kept reproducible) and ``research/phase2/v2/notebooks`` (protocol version 2, Bitcoin
removed by the owner on 2026-11-23), so the plans that add a notebook need not edit this file. Each version is
checked against its own protocol digest, freeze manifest and results directory.

Fast checks (static): no code cell of a committed notebook imports or names a network, recorder or
return-pull module or calls a fetch function; each committed ``.ipynb`` is exactly what ``nbrun2.build``
makes from its percent-format cells file (same cell sources, same order, same ids); each carries the
canonical sources cell; each has a results file with the protocol digest, the methodology digest and the
digest of the freeze manifest.

Slow checks: each notebook is executed by ``nbrun2`` in a fresh kernel with a dead proxy and the results
redirected to a temporary directory (``NBRUN_RESULTS_DIR``), so the committed notebook and results are
never overwritten. The re-executed results must equal the committed ones value by value: numbers within
relative 1e-9 (the shared comparator), strings, booleans and lists of strings exactly. A mismatch is
reported with the notebook, the key path and both values; it is not patched here.

Research tooling, not the ``gli`` package (K36).
"""

from __future__ import annotations

import ast
import hashlib
import json
from pathlib import Path

import nbformat
import nbrun2
import pytest
from liqindex import compare

REPO = Path(__file__).resolve().parents[3]
NOTEBOOK_DIR = "research/phase2/notebooks"
RESULTS_DIR = "research/phase2/results"
PROTOCOL_HASH = "research/phase2/protocol.toml.sha256"
FREEZE = "research/phase2/inputs/returns_freeze.json"
METHODOLOGY_HASH = "methodology/gli-v1.0.toml.sha256"
VERSIONS = {
    "v1": {"notebooks": NOTEBOOK_DIR, "results": RESULTS_DIR, "protocol_hash": PROTOCOL_HASH, "freeze": FREEZE, "sources": nbrun2.SOURCES_FILE},
    "v2": {
        "notebooks": "research/phase2/v2/notebooks",
        "results": "research/phase2/v2/results",
        "protocol_hash": "research/phase2/v2/protocol.toml.sha256",
        "freeze": "research/phase2/v2/inputs/returns_freeze.json",
        "sources": nbrun2.V2_SOURCES_FILE,
    },
}

FORBIDDEN_MODULES = {
    "httpx",
    "httpx2",
    "requests",
    "urllib",
    "urllib3",
    "socket",
    "recorder",
    "clients",
    "pull_history",
    "pull_pboc",
    "pull_returns",
    "freeze_returns",
}
FETCH_CALL_PREFIXES = ("fetch", "pull_", "download", "urlopen", "urlretrieve")
RESULT_KEYS = {"notebook", "vintage", "protocol_sha256", "methodology_sha256", "freeze_sha256", "values"}


def discovered_notebooks(version: str = "v1") -> list[str]:
    folder = REPO / VERSIONS[version]["notebooks"]
    return sorted(p.name[: -len(".cells.py")] for p in folder.glob("*.cells.py"))


NOTEBOOKS = discovered_notebooks()
ALL = [(v, name) for v in VERSIONS for name in discovered_notebooks(v)]
ALL_IDS = [f"{v}-{name}" for v, name in ALL]


@pytest.fixture(scope="module")
def notebook_dir(repo_root):
    return repo_root / NOTEBOOK_DIR


def _dir(repo_root, version: str, kind: str) -> Path:
    return repo_root / VERSIONS[version][kind]


def network_names(source: str) -> list[str]:
    """Network, recorder or return-pull modules a code cell imports or names, and fetch calls it makes."""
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


def _sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _stored(path: Path) -> str:
    return path.read_text(encoding="ascii").split()[0]


# -- fast: static checks ------------------------------------------------------------------


@pytest.mark.parametrize("version", list(VERSIONS))
def test_the_panel_notebook_exists_and_every_notebook_has_its_cells_file(repo_root, version):
    names = discovered_notebooks(version)
    assert names == ["01_panel", "02_primary", "03_secondary", "04_robustness", "05_diagnostics"]
    committed = sorted(p.name[: -len(".ipynb")] for p in _dir(repo_root, version, "notebooks").glob("*.ipynb"))
    assert committed == names


@pytest.mark.parametrize("version, name", ALL, ids=ALL_IDS)
def test_each_notebook_carries_the_canonical_sources_cell(repo_root, version, name):
    sources = (repo_root / VERSIONS[version]["sources"]).read_text(encoding="utf-8")
    nb = read_notebook(_dir(repo_root, version, "notebooks") / f"{name}.ipynb")
    markdown = [cell.source for cell in nb.cells if cell.cell_type == "markdown"]
    assert sources in markdown
    assert nbrun2.sources_file_for(_dir(repo_root, version, "notebooks") / f"{name}.cells.py") == VERSIONS[version]["sources"]


@pytest.mark.parametrize("version, name", ALL, ids=ALL_IDS)
def test_no_code_cell_imports_a_network_or_recorder_module_or_fetches(repo_root, version, name):
    nb = read_notebook(_dir(repo_root, version, "notebooks") / f"{name}.ipynb")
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
        ("import pull_returns", ["pull_returns"]),
        ("from freeze_returns import build", ["freeze_returns"]),
        ("fetch_series('x')", ["fetch_series()"]),
        ("downloader.download_all()", ["download_all()"]),
        ("import numpy as np\nx = np.zeros(3)", []),
        ("import nbrun2\nnbrun2.print_hashes()", []),
        ("freeze['download_date']", []),
    ],
)
def test_the_static_scan_finds_planted_network_code_and_passes_plain_code(source, expected):
    found = network_names(source)
    if expected:
        assert any(e in found for e in expected), found
    else:
        assert found == []


@pytest.mark.parametrize("version, name", ALL, ids=ALL_IDS)
def test_each_committed_notebook_is_what_nbrun2_builds_from_its_cells_file(repo_root, version, name):
    folder = _dir(repo_root, version, "notebooks")
    built = nbrun2.build(folder / f"{name}.cells.py")
    committed = read_notebook(folder / f"{name}.ipynb")
    assert cell_triples(built) == cell_triples(committed)
    assert [t[2] for t in cell_triples(built)] == [f"c{i:02d}" for i in range(len(built.cells))]  # deterministic ids


@pytest.mark.parametrize("version, name", ALL, ids=ALL_IDS)
def test_the_first_code_cell_calls_the_hash_printer_and_its_output_has_the_protocol_digest(repo_root, version, name):
    nb = read_notebook(_dir(repo_root, version, "notebooks") / f"{name}.ipynb")
    first = next(cell for cell in nb.cells if cell.cell_type == "code")
    assert ("nbrun2.print_hashes()" if version == "v1" else "nbrun2.print_hashes(version=2)") in first.source
    digest = _stored(repo_root / VERSIONS[version]["protocol_hash"])
    printed = "".join(o.get("text", "") for o in first.outputs)
    assert digest in printed


def test_an_edited_cell_makes_the_notebook_differ_from_its_cells_file(notebook_dir):
    built = nbrun2.build(notebook_dir / "01_panel.cells.py")
    committed = read_notebook(notebook_dir / "01_panel.ipynb")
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
        same = (committed == rerun) if isinstance(committed, int) and isinstance(rerun, int) else compare.close(rerun, committed)
    else:
        same = committed == rerun
    return [] if same else [f"{where}: committed {committed!r}, re-executed {rerun!r}"]


def test_the_result_comparison_accepts_the_tolerance_and_finds_each_kind_of_change():
    base = {
        "a": {"value": 1.5, "cell": "c01"},
        "b": {"value": ["x", "y"], "cell": "c02"},
        "c": {"value": True, "cell": "c03"},
        "d": {"value": "text", "cell": "c04"},
        "e": {"value": None, "cell": "c05"},
        "f": {"value": 153, "cell": "c06"},
    }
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
    assert len(changed("f", 154)) == 1 and changed("f", 153) == []  # integers are compared exactly
    missing = json.loads(json.dumps(base))
    del missing["d"]
    assert len(result_differences(base, missing)) == 1


# -- the committed results files ---------------------------------------------------------------


def _reject_constant(value):
    raise ValueError(f"non-finite constant {value} in a results file")


@pytest.mark.parametrize("version, name", ALL, ids=ALL_IDS)
def test_each_results_file_parses_as_plain_json_and_carries_the_digests(repo_root, version, name):
    path = _dir(repo_root, version, "results") / f"{name}.json"
    assert path.is_file(), f"{name}: no results file"
    data = json.loads(path.read_text(encoding="utf-8"), parse_constant=_reject_constant)
    assert set(data) == RESULT_KEYS, name
    assert data["notebook"] == name
    assert data["vintage"] == "current vintage" and data["values"], name
    assert data["protocol_sha256"] == _stored(repo_root / VERSIONS[version]["protocol_hash"])
    assert data["methodology_sha256"] == _stored(repo_root / METHODOLOGY_HASH)
    assert data["freeze_sha256"] == _sha256_file(repo_root / VERSIONS[version]["freeze"])
    for key, entry in data["values"].items():
        assert set(entry) == {"value", "cell"}, f"{name}.{key}"


@pytest.mark.parametrize("version", list(VERSIONS))
def test_every_results_file_belongs_to_a_notebook(repo_root, version):
    stems = sorted(p.stem for p in _dir(repo_root, version, "results").glob("*.json"))
    assert stems == discovered_notebooks(version)


# -- slow: re-execute each notebook offline ---------------------------------------------------


@pytest.mark.slow
@pytest.mark.parametrize("version, name", ALL, ids=ALL_IDS)
def test_re_executing_a_notebook_offline_reproduces_its_committed_results(version, name, tmp_path, monkeypatch, repo_root):
    monkeypatch.setenv("NBRUN_RESULTS_DIR", str(tmp_path))
    nb = nbrun2.build(_dir(repo_root, version, "notebooks") / f"{name}.cells.py")
    nbrun2.execute(nb, repo_root)
    nbrun2.write(nb, tmp_path / f"{name}.ipynb")
    written = sorted(p for p in tmp_path.glob("*.json"))
    assert len(written) == 1, f"{name} wrote {[p.name for p in written]} to the results directory"
    committed = json.loads((_dir(repo_root, version, "results") / written[0].name).read_text(encoding="utf-8"))
    rerun = json.loads(written[0].read_text(encoding="utf-8"))
    assert committed["notebook"] == rerun["notebook"] == name
    problems = result_differences(committed, rerun, "results")
    assert not problems, f"{name}: " + "\n".join(problems[:20])
