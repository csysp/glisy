"""Guards for brief phase 2 (validation): the D-12 guard change, made once in this scaffold.

Phase 3 adds exactly one new place where return series may live, ``tests/fixtures_returns``
(plus the ``research/phase2`` data roots), and every older root stays closed:

* closed roots (``research/phase1``, ``methodology``, ``tests/golden``, ``tests/oracle`` and the
  sidecars under ``tests/fixtures`` and ``tests/fixtures_history``) reject ``CBBTCUSD``, the
  Phase 3 target ids, the new source markers and the equity ids (D-02, D-12, T-3-03);
* D8: neither trademarked dollar-index name appears in any new text (built from halves here so
  this file holds neither), and the two legacy dollar-index levels never reach Phase 3 prose
  (K53, T-3-05; the levels are read from the Phase 2 diagnostics results at test time);
* K36: no ``gli`` package or module anywhere in the new roots;
* the returns fixture families are a closed list; hashed Phase 3 files carry ``-text`` (T-3-04);
* test basenames are unique across the three research test trees (a duplicate breaks
  whole-suite collection);
* D-10 static pre-check: no validate, notebooks or results root and no ``docs/VALIDATION.md``
  before ``research/phase2/protocol.toml`` exists (the git-ancestry test arrives in plan 03-06).

Each guard is a function of a base directory and module-level relative roots, so the planted-file
tests at the bottom run the same function against ``tmp_path``, proving every guard has teeth.
Research tooling for brief phase 2, not the ``gli`` package (K36).
"""

from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path

import pytest

# -- constants --------------------------------------------------------------------

# Restated from the Phase 2 guard (research/phase1/tests/test_guards_phase1.py).
EQUITY_IDS = ("SP500", "NASDAQCOM", "DJIA", "^GSPC", "WILL5000", "NIKKEI225")

PHASE3_TARGET_IDS = (
    "french_us",
    "french_developed",
    "french_europe",
    "french_japan",
    "french_asia_pacific_ex_japan",
    "french_north_america",
    "btc_coinmetrics",
)

# Ids match as whole tokens, exactly; host and file markers match as case-insensitive substrings.
FILE_MARKERS = ("CBBTCUSD", "PriceUSD", "coinmetrics", "dartmouth", "_3_Factors", "F-F_Research_Data_Factors")
PHASE3_MARKERS = EQUITY_IDS + FILE_MARKERS + PHASE3_TARGET_IDS

RETURNS_FAMILIES = ("french", "coinmetrics", "fred")

CLOSED_CODE_ROOTS = ("research/phase1", "methodology", "tests/golden", "tests/oracle")
CLOSED_CODE_SUFFIXES = {".py", ".toml", ".csv", ".json", ".jsonl", ".ipynb"}
# The Phase 2 guards themselves name the equity ids (they are the guards).
CLOSED_CODE_EXEMPT = ("research/phase1/tests",)
CLOSED_SIDECAR_ROOTS = ("tests/fixtures", "tests/fixtures_history")
# tests/fixtures/validation/*.meta.json legitimately names SP500, NASDAQCOM and DJIA with the
# bodies withheld (Phase 0 guard), so the equity ids apply to the history sidecars only.
EQUITY_EXEMPT_SIDECAR_ROOTS = ("tests/fixtures",)

NEW_TEXT_ROOTS = ("research/phase2",)
NEW_NAME_ROOTS = ("tests/fixtures_returns",)
VALIDATION_DOC = "docs/VALIDATION.md"
TEXT_SUFFIXES = {".py", ".json", ".jsonl", ".md", ".txt", ".toml", ".csv", ".ipynb"}
LEGACY_SUFFIXES = {".md", ".toml"}
DIAGNOSTICS_RESULT = "research/phase1/results/03_diagnostics.json"

GUARDED_ROOTS = (
    "research/phase2/validate",
    "research/phase2/notebooks",
    "research/phase2/results",
    "docs/VALIDATION.md",
)
PROTOCOL = "research/phase2/protocol.toml"

GLI_ROOTS = ("research/phase2", "tests/fixtures_returns")
TEST_TREES = ("research/phase0/tests", "research/phase1/tests", "research/phase2/tests")

TEXT_ATTR_SET = (  # -text must be set (git check-attr text -> "unset")
    "research/phase2/protocol.toml",
    "research/phase2/protocol.toml.sha256",
    "research/phase2/inputs/a.csv",
    "research/phase2/protocol_sims/a.json",
    "research/phase2/inference.py",
    "research/phase2/power_rules.py",
    "research/phase2/alignment.py",
    "research/phase2/returns_loader.py",
    "tests/fixtures_returns/french/a.zip",
)
TEXT_ATTR_UNSET = ("research/phase2/other.py",)

FORBIDDEN = ("DX" + "Y", "US" + "DX")
URL = re.compile(r"https?://[^\s)>\]\"']+")
SKIP_PARTS = {"__pycache__", ".ipynb_checkpoints"}

_ID_RE = re.compile(
    r"(?<![A-Za-z0-9])(" + "|".join(re.escape(i) for i in EQUITY_IDS + PHASE3_TARGET_IDS) + r")(?![A-Za-z0-9])"
)
_GLI_IMPORT_RE = re.compile(r"^[ \t]*(?:import|from)[ \t]+gli\b", re.MULTILINE)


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


def _text(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="replace")


def _file_marker_hit(text: str) -> str | None:
    """The first Phase 3 marker found in ``text`` of a closed code file, or None."""
    match = _ID_RE.search(text)
    if match:
        return match.group(1)
    lowered = text.lower()
    for marker in FILE_MARKERS:
        if marker.lower() in lowered:
            return marker
    return None


# -- D-12 / D-02: the closed roots stay closed ------------------------------------


def find_phase3_markers_in_closed_roots(base: Path) -> list[str]:
    problems = []
    for root in CLOSED_SIDECAR_ROOTS:
        markers = PHASE3_MARKERS
        if root in EQUITY_EXEMPT_SIDECAR_ROOTS:
            markers = tuple(m for m in PHASE3_MARKERS if m not in EQUITY_IDS)
        for sidecar in sorted((base / root).glob("*/*.meta.json")):
            url = json.loads(sidecar.read_text(encoding="utf-8")).get("url", "")
            upper = url.upper()
            for marker in markers:
                if marker.upper() in upper:
                    problems.append(f"{_rel(base, sidecar)}: sidecar URL names {marker}")
                    break
    for root in CLOSED_CODE_ROOTS:
        for path in _files(base / root, CLOSED_CODE_SUFFIXES):
            rel = _rel(base, path)
            if any(rel == e or rel.startswith(e + "/") for e in CLOSED_CODE_EXEMPT):
                continue
            hit = _file_marker_hit(_text(path))
            if hit:
                problems.append(f"{rel}: names {hit}")
    return problems


# -- D8 ---------------------------------------------------------------------------


def find_forbidden_names_phase3(base: Path) -> list[str]:
    problems = []
    for name in NEW_NAME_ROOTS:
        for path in _names(base / name):
            lowered = path.name.lower()
            for word in FORBIDDEN:
                if word.lower() in lowered:
                    problems.append(f"{_rel(base, path)}: forbidden name in a file or directory name")
    files = []
    for name in NEW_TEXT_ROOTS:
        files += list(_files(base / name, TEXT_SUFFIXES))
    if (base / VALIDATION_DOC).is_file():
        files.append(base / VALIDATION_DOC)
    for path in files:
        text = URL.sub("", _text(path)).lower()
        for word in FORBIDDEN:
            if word.lower() in text:
                problems.append(f"{_rel(base, path)}: contains a forbidden name")
    return problems


# -- K53 / T-3-05: the legacy levels --------------------------------------------------


def legacy_levels(base: Path) -> list[str]:
    """The legacy dollar-index levels, formatted with two decimals, read from the results file."""
    data = json.loads((base / DIAGNOSTICS_RESULT).read_text(encoding="utf-8"))
    levels = data["values"]["legacy_level_check"]["value"]["levels"]
    assert levels, "no legacy levels recorded in the diagnostics results"
    return [f"{float(v):.2f}" for v in levels]


def find_legacy_levels(base: Path, levels: list[str]) -> list[str]:
    patterns = [(lv, re.compile(r"(?<![\d.])" + re.escape(lv) + r"(?!\d)")) for lv in levels]
    files = []
    for name in NEW_TEXT_ROOTS:
        files += list(_files(base / name, LEGACY_SUFFIXES))
    if (base / VALIDATION_DOC).is_file():
        files.append(base / VALIDATION_DOC)
    problems = []
    for path in files:
        text = _text(path)
        for lv, pattern in patterns:
            if pattern.search(text):
                problems.append(f"{_rel(base, path)}: contains a legacy level")
                break
    return problems


# -- K36 --------------------------------------------------------------------------


def find_gli_phase3(base: Path) -> list[str]:
    # K36 lifted for src/gli by G2 and G3 approval; see docs/DECISIONS.md GSD Phase 4 rows.
    problems = []
    for name in GLI_ROOTS:
        for path in _names(base / name):
            if (path.is_dir() and path.name == "gli") or (path.is_file() and path.name == "gli.py"):
                problems.append(_rel(base, path))
        for path in _files(base / name, {".py"}):
            if _GLI_IMPORT_RE.search(_text(path)):
                problems.append(f"{_rel(base, path)}: imports gli")
    return problems


# -- D-12: the returns families are a closed list -----------------------------------


def find_unknown_returns_families(base: Path) -> list[str]:
    root = base / "tests" / "fixtures_returns"
    if not root.is_dir():
        return []  # vacuous until the first returns fixture exists
    return [
        f"tests/fixtures_returns/{p.name}: not one of {', '.join(RETURNS_FAMILIES)}"
        for p in sorted(root.iterdir())
        if p.is_dir() and p.name not in RETURNS_FAMILIES
    ]


# -- T-3-04: -text attributes ---------------------------------------------------------


def _check_attr(base: Path, rel: str) -> str:
    result = subprocess.run(
        ["git", "check-attr", "text", "--", rel],
        cwd=base,
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0:
        return f"error: {result.stderr.strip()}"
    return result.stdout.rsplit(":", 1)[-1].strip()


def find_text_attribute_problems(base: Path) -> list[str]:
    problems = []
    for rel in TEXT_ATTR_SET:
        value = _check_attr(base, rel)
        if value != "unset":
            problems.append(f"{rel}: text attribute is {value!r}, expected 'unset' (-text)")
    for rel in TEXT_ATTR_UNSET:
        value = _check_attr(base, rel)
        if value == "unset":
            problems.append(f"{rel}: carries -text but is not a hashed Phase 3 file")
    return problems


# -- unique test basenames --------------------------------------------------------------


def find_duplicate_test_basenames(base: Path) -> list[str]:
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


# -- D-10 static pre-check ------------------------------------------------------------


def find_premature_phase3_roots(base: Path) -> list[str]:
    if (base / PROTOCOL).is_file():
        return []
    problems = []
    for name in GUARDED_ROOTS:
        path = base / name
        if path.is_file() or any(_files(path)):
            problems.append(f"{name}: exists before {PROTOCOL}")
    return problems


# -- the real tree ----------------------------------------------------------------


def test_closed_roots_reject_the_phase3_ids_and_markers(repo_root):
    """T-3-03, D-12, D-02."""
    assert find_phase3_markers_in_closed_roots(repo_root) == []


def test_no_forbidden_dollar_index_name_in_the_new_roots(repo_root):
    """D8: text under research/phase2, docs/VALIDATION.md and names under tests/fixtures_returns."""
    assert find_forbidden_names_phase3(repo_root) == []


def test_no_legacy_level_in_phase3_prose(repo_root):
    """K53, T-3-05: the levels come from the Phase 2 diagnostics results, never from this file."""
    assert find_legacy_levels(repo_root, legacy_levels(repo_root)) == []


def test_no_gli_module_in_the_new_roots(repo_root):
    """K36, D-06."""
    assert find_gli_phase3(repo_root) == []


def test_only_the_known_returns_families_exist(repo_root):
    assert find_unknown_returns_families(repo_root) == []


def test_hashed_phase3_files_carry_the_text_attribute(repo_root):
    """T-3-04: line endings can never change a hash."""
    assert find_text_attribute_problems(repo_root) == []


def test_test_basenames_are_unique_across_the_three_research_trees(repo_root):
    assert find_duplicate_test_basenames(repo_root) == []


def test_no_validate_notebooks_results_or_validation_doc_before_the_protocol(repo_root):
    """D-10 (static pre-check; the ancestry test arrives in plan 03-06)."""
    assert find_premature_phase3_roots(repo_root) == []


# -- planted files prove each guard has teeth -------------------------------------


def _touch(base: Path, rel: str, text: str = "x\n") -> Path:
    path = base / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def test_planted_marker_in_a_closed_root_fails_the_closed_root_guard(tmp_path):
    assert find_phase3_markers_in_closed_roots(tmp_path) == []
    _touch(tmp_path, "research/phase1/inputs/x.csv", "series_id,date,value\nCB" + "BTCUSD,2020-01-31,1\n")
    assert any("research/phase1/inputs/x.csv" in p for p in find_phase3_markers_in_closed_roots(tmp_path))


def test_planted_sidecar_url_and_target_id_fail_the_closed_root_guard(tmp_path):
    host = "https://community-api.coin" + "metrics.io/v4/timeseries/asset-metrics"
    _touch(tmp_path, "tests/fixtures_history/ecb/x.meta.json", json.dumps({"url": host}))
    problems = find_phase3_markers_in_closed_roots(tmp_path)
    assert any("tests/fixtures_history/ecb/x.meta.json" in p for p in problems), problems
    _touch(tmp_path, "tests/fixtures/ecb/y.meta.json", json.dumps({"url": "https://example.org/Price" + "USD"}))
    assert any("tests/fixtures/ecb/y.meta.json" in p for p in find_phase3_markers_in_closed_roots(tmp_path))
    _touch(tmp_path, "tests/golden/x.json", json.dumps({"id": "french" + "_us"}))
    assert any("tests/golden/x.json" in p for p in find_phase3_markers_in_closed_roots(tmp_path))
    _touch(tmp_path, "methodology/m.toml", "source = 'F-F_Research" + "_Data_Factors'\n")
    assert any("methodology/m.toml" in p for p in find_phase3_markers_in_closed_roots(tmp_path))
    _touch(tmp_path, "tests/oracle/o.py", "ID = 'SP" + "500'\n")
    assert any("tests/oracle/o.py" in p for p in find_phase3_markers_in_closed_roots(tmp_path))


def test_equity_ids_in_the_phase0_validation_sidecars_are_allowed_but_not_in_history(tmp_path):
    url = "https://fred.stlouisfed.org/series/SP" + "500"
    _touch(tmp_path, "tests/fixtures/validation/fred_page.meta.json", json.dumps({"url": url}))
    assert find_phase3_markers_in_closed_roots(tmp_path) == []  # Phase 0 sidecar, body withheld
    _touch(tmp_path, "tests/fixtures_history/fred/fred_page.meta.json", json.dumps({"url": url}))
    assert any("tests/fixtures_history/fred" in p for p in find_phase3_markers_in_closed_roots(tmp_path))


def test_the_phase2_guards_own_tests_are_exempt_from_the_closed_code_scan(tmp_path):
    _touch(tmp_path, "research/phase1/tests/test_guards_phase1.py", "EQUITY = 'SP" + "500'\n")
    assert find_phase3_markers_in_closed_roots(tmp_path) == []


def test_an_id_inside_a_longer_token_is_not_a_hit(tmp_path):
    _touch(tmp_path, "research/phase1/x.py", "name = 'french" + "_usable'\n")
    assert find_phase3_markers_in_closed_roots(tmp_path) == []
    _touch(tmp_path, "research/phase1/y.py", "name = 'french" + "_us'\n")
    assert any("research/phase1/y.py" in p for p in find_phase3_markers_in_closed_roots(tmp_path))


@pytest.mark.parametrize("word", FORBIDDEN, ids=["first-name", "second-name"])
def test_planted_forbidden_name_fails_the_naming_guard(tmp_path, word):
    assert find_forbidden_names_phase3(tmp_path) == []
    _touch(tmp_path, "research/phase2/x.md", f"the {word.lower()} pillar\n")
    assert [p for p in find_forbidden_names_phase3(tmp_path) if "research/phase2/x.md" in p]
    _touch(tmp_path, VALIDATION_DOC, f"the {word} pillar\n")
    assert [p for p in find_forbidden_names_phase3(tmp_path) if VALIDATION_DOC in p]


def test_a_forbidden_name_in_a_returns_fixture_name_fails_but_a_url_or_body_does_not(tmp_path):
    _touch(tmp_path, "tests/fixtures_returns/french/body.csv", "the " + FORBIDDEN[0] + " column\n")
    assert find_forbidden_names_phase3(tmp_path) == []  # fixture bodies are publisher data
    _touch(tmp_path, "research/phase2/r.json", "see https://example.org/" + FORBIDDEN[0] + "/page\n")
    assert find_forbidden_names_phase3(tmp_path) == []  # URL substrings are removed first
    _touch(tmp_path, "tests/fixtures_returns/french/" + FORBIDDEN[1].lower() + ".csv", "a\n")
    assert any("file or directory name" in p for p in find_forbidden_names_phase3(tmp_path))


def test_planted_legacy_level_fails_the_level_guard(tmp_path):
    levels = ["123.45", "67.89"]  # synthetic stand-ins; the real levels are read from the results file
    assert find_legacy_levels(tmp_path, levels) == []
    _touch(tmp_path, "research/phase2/x.md", "the index stood at 123.45 that day\n")
    assert any("research/phase2/x.md" in p for p in find_legacy_levels(tmp_path, levels))
    _touch(tmp_path, VALIDATION_DOC, "level 67.89.\n")
    assert any(VALIDATION_DOC in p for p in find_legacy_levels(tmp_path, levels))
    _touch(tmp_path, "research/phase2/p.toml", "note = '67.89'\n")
    assert any("p.toml" in p for p in find_legacy_levels(tmp_path, levels))


def test_a_level_inside_a_longer_number_is_not_a_hit(tmp_path):
    levels = ["123.45"]
    _touch(tmp_path, "research/phase2/x.md", "values 1123.45 and 123.456 and 0.123.45\n")
    assert find_legacy_levels(tmp_path, levels) == []


def test_the_real_levels_are_read_from_the_results_file(repo_root):
    levels = legacy_levels(repo_root)
    assert len(levels) == 2
    assert all(re.fullmatch(r"\d+\.\d\d", lv) for lv in levels)


def test_planted_gli_directory_file_or_import_fails_the_k36_guard(tmp_path):
    assert find_gli_phase3(tmp_path) == []
    (tmp_path / "research" / "phase2" / "gli").mkdir(parents=True)
    assert find_gli_phase3(tmp_path) == ["research/phase2/gli"]
    _touch(tmp_path, "tests/fixtures_returns/gli.py")
    assert "tests/fixtures_returns/gli.py" in find_gli_phase3(tmp_path)
    _touch(tmp_path, "research/phase2/a.py", "import " + "gli\n")
    assert any("a.py: imports gli" in p for p in find_gli_phase3(tmp_path))
    _touch(tmp_path, "research/phase2/b.py", "from " + "gli.core import x\n")
    assert any("b.py: imports gli" in p for p in find_gli_phase3(tmp_path))
    (tmp_path / "src" / "gli").mkdir(parents=True)
    assert "src/gli" not in find_gli_phase3(tmp_path)  # K36 lifted for src/gli only


def test_a_module_that_merely_starts_with_gli_is_not_flagged(tmp_path):
    _touch(tmp_path, "research/phase2/c.py", "import " + "glimpse\n")
    assert find_gli_phase3(tmp_path) == []


def test_unknown_returns_family_fails_and_known_ones_pass(tmp_path):
    assert find_unknown_returns_families(tmp_path) == []  # vacuous without the root
    for family in RETURNS_FAMILIES:
        (tmp_path / "tests" / "fixtures_returns" / family).mkdir(parents=True)
    assert find_unknown_returns_families(tmp_path) == []
    (tmp_path / "tests" / "fixtures_returns" / "sp500").mkdir()
    assert any("sp500" in p for p in find_unknown_returns_families(tmp_path))


def test_the_text_attribute_guard_has_teeth(tmp_path):
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    assert find_text_attribute_problems(tmp_path)  # no .gitattributes: every hashed path is unprotected
    lines = [f"{rel} -text" for rel in TEXT_ATTR_SET]
    _touch(tmp_path, ".gitattributes", "\n".join(lines) + "\n")
    assert find_text_attribute_problems(tmp_path) == []
    _touch(tmp_path, ".gitattributes", "\n".join(lines + ["research/phase2/other.py -text"]) + "\n")
    assert any("other.py" in p for p in find_text_attribute_problems(tmp_path))


def test_duplicate_test_basenames_fail_and_conftest_is_excepted(tmp_path):
    _touch(tmp_path, "research/phase0/tests/conftest.py")
    _touch(tmp_path, "research/phase1/tests/conftest.py")
    _touch(tmp_path, "research/phase0/tests/test_a.py")
    _touch(tmp_path, "research/phase1/tests/test_b.py")
    assert find_duplicate_test_basenames(tmp_path) == []
    _touch(tmp_path, "research/phase2/tests/test_a.py")
    assert find_duplicate_test_basenames(tmp_path) == [
        "research/phase2/tests/test_a.py: same basename as research/phase0/tests/test_a.py"
    ]


@pytest.mark.parametrize(
    "rel",
    [
        "research/phase2/validate/run.py",
        "research/phase2/notebooks/n.ipynb",
        "research/phase2/results/r.json",
        "docs/VALIDATION.md",
    ],
)
def test_a_guarded_root_before_the_protocol_fails_and_after_it_passes(tmp_path, rel):
    assert find_premature_phase3_roots(tmp_path) == []
    _touch(tmp_path, rel)
    problems = find_premature_phase3_roots(tmp_path)
    assert problems and all(p.endswith(f"exists before {PROTOCOL}") for p in problems), problems
    _touch(tmp_path, PROTOCOL, "x = 1\n")
    assert find_premature_phase3_roots(tmp_path) == []
