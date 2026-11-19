"""Guards over the new Phase 2 trees (V-06, V-14, V-23, V-26; D-01, D-02, D-03, D8, K36).

* K36: the formula lives in research code only; no ``src/gli`` and no module or
  package named ``gli`` anywhere under ``research/``, ``tests/`` or ``methodology/``.
* SC5 / D-02: no returns or price series id in the new trees.
* D8: neither trademarked dollar-index name in any new text root (built from halves
  here so this file holds neither).
* D-03: every notebook carries the canonical Sources and modifications text.

Each guard is a function of a base directory and module-level relative roots, so the
planted-file tests at the bottom run the same function against ``tmp_path``, proving
every guard has teeth. Research tooling, not the ``gli`` package (K36).
"""

from __future__ import annotations

import csv
import json
import re
from pathlib import Path

import pytest

# -- constants --------------------------------------------------------------------

K36_ROOTS = ("research", "tests", "methodology")

EQUITY_IDS = ("SP500", "NASDAQCOM", "DJIA", "^GSPC", "WILL5000", "NIKKEI225")

# The series-id vocabulary every later plan uses (names of inputs files and the
# series_id column of golden inputs).
ALLOWED_SERIES = frozenset(
    {
        "us_fed_total_assets",
        "us_tga",
        "us_on_rrp",
        "us_on_rrp_opdays",
        "ea_eurosystem_assets",
        "jp_boj_assets",
        "cn_pboc_assets",
        "cn_pboc_assets_bis",
        "us_m2",
        "ea_m2",
        "jp_m2",
        "cn_m2",
        "DEXUSEU",
        "DEXJPUS",
        "DEXUSUK",
        "DEXCAUS",
        "DEXSDUS",
        "DEXSZUS",
        "DEXCHUS",
        "DTWEXBGS",
        "ECB_EXR_USD",
        "ECB_EXR_JPY",
        "ECB_EXR_GBP",
        "ECB_EXR_CAD",
        "ECB_EXR_SEK",
        "ECB_EXR_CHF",
    }
)

FORBIDDEN = ("DX" + "Y", "US" + "DX")
URL = re.compile(r"https?://[^\s)>\]\"']+")
TEXT_SUFFIXES = {".py", ".json", ".jsonl", ".md", ".txt", ".toml", ".csv", ".ipynb"}
NAME_SCAN_ROOTS = ("tests/fixtures_history", "tests/golden")
TEXT_SCAN_ROOTS = ("research/phase1", "methodology", "tests/golden", "tests/oracle")
TEXT_SCAN_FILES = ("docs/PROTOTYPE.md", "tests/fixtures_history/README.md")
CODE_SCAN_ROOTS = ("research/phase1", "methodology")
SKIP_PARTS = {"__pycache__", ".ipynb_checkpoints"}

SOURCES_FILE = "research/phase1/sources_and_modifications.md"
NOTEBOOKS_DIR = "research/phase1/notebooks"
INPUTS_DIR = "research/phase1/inputs"
HISTORY_DIR = "tests/fixtures_history"
GOLDEN_DIR = "tests/golden"
PUBLISHERS = (
    "Federal Reserve Bank of St. Louis",
    "Federal Reserve Bank of New York",
    "European Central Bank",
    "Bank of Japan",
    "People's Bank of China",
    "Bank for International Settlements",
)

_EQUITY_RE = re.compile(
    r"(?<![A-Za-z0-9])(" + "|".join(re.escape(i) for i in EQUITY_IDS) + r")(?![A-Za-z0-9])"
)


def _files(root: Path, suffixes=None):
    if not root.is_dir():
        return
    for path in sorted(root.rglob("*")):
        if path.is_file() and not (set(path.parts) & SKIP_PARTS):
            if suffixes is None or path.suffix in suffixes:
                yield path


def _names(root: Path):
    if root.is_dir():
        for path in sorted(root.rglob("*")):
            if not (set(path.parts) & SKIP_PARTS):
                yield path


def _rel(base: Path, path: Path) -> str:
    return path.relative_to(base).as_posix()


# -- K36 --------------------------------------------------------------------------


def find_gli_package(base: Path) -> list[str]:
    problems = []
    for name in K36_ROOTS:
        for path in _names(base / name):
            if (path.is_dir() and path.name == "gli") or (path.is_file() and path.name == "gli.py"):
                problems.append(_rel(base, path))
    return problems


# -- SC5 / D-02 -------------------------------------------------------------------


def _has_equity_id(text: str) -> bool:
    return bool(_EQUITY_RE.search(text))


def find_returns_data(base: Path) -> list[str]:
    problems = []
    for sidecar in sorted((base / HISTORY_DIR).glob("*/*.meta.json")):
        url = json.loads(sidecar.read_text(encoding="utf-8")).get("url", "")
        if any(i.upper() in url.upper() for i in EQUITY_IDS):
            problems.append(f"{_rel(base, sidecar)}: sidecar URL names an equity id")
    for path in sorted((base / INPUTS_DIR).glob("*.csv")):
        if path.stem not in ALLOWED_SERIES:
            problems.append(f"{_rel(base, path)}: stem is not in ALLOWED_SERIES")
    for path in sorted((base / GOLDEN_DIR).rglob("inputs.csv")):
        with path.open(encoding="utf-8", newline="") as fh:
            for row in csv.DictReader(fh):
                series = row.get("series_id")
                if series is None:
                    continue
                if series not in ALLOWED_SERIES and not series.startswith("toy_"):
                    problems.append(f"{_rel(base, path)}: series_id {series!r} not allowed")
                    break
    for name in CODE_SCAN_ROOTS:
        root = base / name
        for path in _files(root, {".py", ".toml"}):
            if path.relative_to(base).parts[:3] == ("research", "phase1", "tests"):
                continue  # the guards themselves name the ids
            if _has_equity_id(path.read_text(encoding="utf-8")):
                problems.append(f"{_rel(base, path)}: names an equity id")
        for path in _files(root, {".ipynb"}):
            nb = json.loads(path.read_text(encoding="utf-8"))
            for cell in nb.get("cells", []):
                if cell.get("cell_type") == "code":
                    source = cell.get("source", "")
                    source = "".join(source) if isinstance(source, list) else source
                    if _has_equity_id(source):
                        problems.append(f"{_rel(base, path)}: a code cell names an equity id")
                        break
    return problems


# -- D8 ---------------------------------------------------------------------------


def find_forbidden_names(base: Path) -> list[str]:
    problems = []
    for name in NAME_SCAN_ROOTS:
        for path in _names(base / name):
            lowered = path.name.lower()
            for word in FORBIDDEN:
                if word.lower() in lowered:
                    problems.append(f"{_rel(base, path)}: forbidden name in a file or directory name")
    files = []
    for name in TEXT_SCAN_ROOTS:
        files += list(_files(base / name, TEXT_SUFFIXES))
    files += [base / f for f in TEXT_SCAN_FILES if (base / f).is_file()]
    for path in files:
        text = URL.sub("", path.read_text(encoding="utf-8", errors="replace")).lower()
        for word in FORBIDDEN:
            if word.lower() in text:
                problems.append(f"{_rel(base, path)}: contains a forbidden name")
    return problems


# -- D-03 -------------------------------------------------------------------------


def find_notebooks_without_sources(base: Path) -> list[str]:
    notebooks = sorted((base / NOTEBOOKS_DIR).glob("*.ipynb"))
    if not notebooks:
        return []  # vacuous until the first notebook exists
    sources = (base / SOURCES_FILE).read_text(encoding="utf-8")
    problems = []
    for path in notebooks:
        nb = json.loads(path.read_text(encoding="utf-8"))
        found = False
        for cell in nb.get("cells", []):
            source = cell.get("source", "")
            source = "".join(source) if isinstance(source, list) else source
            if cell.get("cell_type") == "markdown" and source == sources:
                found = True
                break
        if not found:
            problems.append(_rel(base, path))
    return problems


# -- the real tree ----------------------------------------------------------------


def test_no_module_named_gli_in_the_research_roots(repo_root):
    """V-06, D-01, K36, K95: no module or package named gli under the research roots (src/gli is the service package from Phase 4)."""
    assert find_gli_package(repo_root) == []


def test_no_returns_or_price_series_in_the_new_trees(repo_root):
    """V-14, SC5, D-02."""
    assert find_returns_data(repo_root) == []


def test_no_forbidden_dollar_index_name_in_the_new_text_roots(repo_root):
    """V-26, D8: file and directory names plus text in the new roots (fixture bodies are publisher data)."""
    assert find_forbidden_names(repo_root) == []


def test_every_notebook_carries_the_canonical_sources_text(repo_root):
    """V-23, D-03: vacuous while research/phase1/notebooks/ is empty."""
    assert find_notebooks_without_sources(repo_root) == []


def test_the_sources_file_names_all_six_publishers_and_the_required_phrases(repo_root):
    text = (repo_root / SOURCES_FILE).read_text(encoding="utf-8")
    for publisher in PUBLISHERS:
        assert publisher in text, f"sources file does not name {publisher}"
    assert "modified information" in text
    assert "current vintage" in text
    assert text.startswith("## Sources and modifications")


# -- planted files prove each guard has teeth -------------------------------------


def _touch(base: Path, rel: str, text: str = "x\n") -> Path:
    path = base / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def test_planted_gli_directory_or_file_fails_the_k36_guard(tmp_path):
    assert find_gli_package(tmp_path) == []
    (tmp_path / "research" / "phase1" / "gli").mkdir(parents=True)
    assert find_gli_package(tmp_path) == ["research/phase1/gli"]
    _touch(tmp_path, "tests/oracle/gli.py")
    assert "tests/oracle/gli.py" in find_gli_package(tmp_path)
    # src/gli is the service package from Phase 4 (K95): a planted one is not reported.
    (tmp_path / "src" / "gli").mkdir(parents=True)
    assert "src/gli" not in find_gli_package(tmp_path)


def test_planted_equity_inputs_file_fails_the_no_returns_guard(tmp_path):
    _touch(tmp_path, "research/phase1/inputs/us_fed_total_assets.csv")
    assert find_returns_data(tmp_path) == []
    _touch(tmp_path, "research/phase1/inputs/SP500.csv")
    problems = find_returns_data(tmp_path)
    assert any("SP500.csv" in p for p in problems), problems


def test_planted_equity_id_in_a_sidecar_golden_code_or_notebook_fails(tmp_path):
    sidecar = {"url": "https://fred.stlouisfed.org/graph/fredgraph.csv?id=" + "NASDAQ" + "COM"}
    _touch(tmp_path, "tests/fixtures_history/fred/x.meta.json", json.dumps(sidecar))
    assert any("sidecar URL" in p for p in find_returns_data(tmp_path))
    (tmp_path / "tests/fixtures_history/fred/x.meta.json").unlink()

    _touch(tmp_path, "tests/golden/gli-v1.0/inputs.csv", "series_id,date,value\ntoy_a,2020-01-31,1\nDJ" + "IA,2020-01-31,2\n")
    assert any("not allowed" in p for p in find_returns_data(tmp_path))
    (tmp_path / "tests/golden/gli-v1.0/inputs.csv").unlink()

    _touch(tmp_path, "research/phase1/pipeline.py", "ID = 'WILL" + "5000'\n")
    assert any("pipeline.py" in p for p in find_returns_data(tmp_path))
    (tmp_path / "research/phase1/pipeline.py").unlink()

    nb = {"cells": [{"cell_type": "code", "source": ["x = '^GS" + "PC'\n"]}]}
    _touch(tmp_path, "research/phase1/notebooks/n.ipynb", json.dumps(nb))
    assert any("code cell" in p for p in find_returns_data(tmp_path))


def test_allowed_series_and_toy_ids_pass_the_golden_guard(tmp_path):
    _touch(
        tmp_path,
        "tests/golden/gli-v1.0/inputs.csv",
        "series_id,date,value\nus_tga,2020-01-31,1\ntoy_a,2020-01-31,2\nECB_EXR_USD,2020-01-31,1.1\n",
    )
    assert find_returns_data(tmp_path) == []


@pytest.mark.parametrize(
    "rel",
    [
        "research/phase1/notebooks/n.ipynb",
        "tests/golden/gli-v1.0/inputs.csv",
        "methodology/gli-v1.0.toml",
        "tests/oracle/oracle.py",
        "research/phase1/results/r.json",
    ],
)
@pytest.mark.parametrize("word", FORBIDDEN, ids=["first-name", "second-name"])
def test_planted_forbidden_name_fails_the_naming_guard(tmp_path, rel, word):
    assert find_forbidden_names(tmp_path) == []
    _touch(tmp_path, rel, f"the {word.lower()} pillar\n")
    assert [p for p in find_forbidden_names(tmp_path) if rel in p]


def test_a_forbidden_name_only_inside_a_url_is_ignored_and_in_a_file_name_is_not(tmp_path):
    _touch(tmp_path, "research/phase1/results/r.json", "see https://example.org/" + FORBIDDEN[0] + "/page\n")
    assert find_forbidden_names(tmp_path) == []
    _touch(tmp_path, "tests/golden/" + FORBIDDEN[1].lower() + ".csv", "a\n")
    assert any("file or directory name" in p for p in find_forbidden_names(tmp_path))


def test_a_notebook_without_the_canonical_text_fails_the_sources_guard(tmp_path):
    _touch(tmp_path, SOURCES_FILE, "## Sources and modifications\n\ncredit\n")
    good = {"cells": [{"cell_type": "markdown", "source": "## Sources and modifications\n\ncredit\n"}]}
    bad = {"cells": [{"cell_type": "markdown", "source": "## Sources and modifications\n\nedited\n"}]}
    _touch(tmp_path, "research/phase1/notebooks/good.ipynb", json.dumps(good))
    assert find_notebooks_without_sources(tmp_path) == []
    _touch(tmp_path, "research/phase1/notebooks/bad.ipynb", json.dumps(bad))
    assert find_notebooks_without_sources(tmp_path) == ["research/phase1/notebooks/bad.ipynb"]
