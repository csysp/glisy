"""Doc-lint for the Phase 4 (brief phase 3) core service section of docs/DECISIONS.md (plan 04-03).

The text above the Phase 4 heading (every row K1 to K93, the earlier headings and the Phase 4
introduction) and the K94 line are frozen: their SHA-256 digests are pinned here. The rows from K94
continue the numbering without gaps, have exactly three non-empty cells, open their Decision cell
with one of the allowed markers, and cite in the Reason cell at least one repository path, every one
of which exists. No Phase 4 row opens with "Decided": items that belong to the owner are recorded as
"Open (owner, G4)" and never as decided. No row contains a forbidden dollar-index name or a legacy
dollar-index level.

The Phase 1, Phase 2 and Phase 3 lints stop at their own headings, so each keeps exactly its own
scope. Plan 04-17 extends this file with topic checks for the rows it writes from K96.

The two trademarked dollar-index names are built from halves so this file does not contain either one
(D8); the legacy levels are read from the Phase 2 diagnostics results and never typed here.
"""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

import pytest

HEADING = re.compile(
    r"^## \d{4}-\d{2}-\d{2} — GSD Phase 4 \(brief phase 3\) core service$", re.MULTILINE
)
PHASE3_HEADING = re.compile(
    r"^## \d{4}-\d{2}-\d{2} — GSD Phase 3 \(brief phase 2\) validation$", re.MULTILINE
)
ROW = re.compile(r"^\| (K\d+) \| ")
FIRST_ROW = 94
ALLOWED_OPENINGS = (
    "**Record",
    "**Guard change",
    "**Deviation",
    "**Finding",
    "**Disclosure",
    "**Open (owner, G4)",
)
OPEN_MARKER = "Open (owner, G4)"
PATH_RE = re.compile(
    r"(?<![A-Za-z0-9_./-])"
    r"(?:(?:research|tests|methodology|docs|src|\.planning)/[A-Za-z0-9_./-]*"
    r"|\.claude/CLAUDE\.md"
    r"|pyproject\.toml|uv\.lock|BUILD_BRIEF\.md)"
    r"(?![A-Za-z0-9_-])"
)
FORBIDDEN = ("DX" + "Y", "US" + "DX")
DIAGNOSTICS_RESULT = "research/phase1/results/03_diagnostics.json"

# SHA-256 of docs/DECISIONS.md above the Phase 4 heading, as committed at the start of plan 04-03
# (the text ends after the last Phase 3 row K93, normalised to a single trailing newline), and of the
# K94 line (without its newline). Computed before row K95 was added; never edit the text they pin.
ABOVE_HEADING_SHA256 = "c3117ee1e17f8cc46303101503a213641a06c88c098422cbefb4430a1e726a5d"
K94_SHA256 = "22c2e12ec3fbf13baf184e575f95cb54980819547256476da835e28494591f39"


# -- helpers ----------------------------------------------------------------------


def _split(text: str):
    """Text above the Phase 4 heading and the block below it (``None`` when it is missing or repeated)."""
    if len(HEADING.findall(text)) != 1:
        return None
    match = HEADING.search(text)
    block = text[match.end() :]
    nxt = re.search(r"^## ", block, re.MULTILINE)
    return text[: match.start()], block[: nxt.start()] if nxt else block


def _rows(block: str) -> list[tuple[str, list[str] | None]]:
    rows = []
    for line in block.splitlines():
        found = ROW.match(line)
        if not found:
            continue
        cells = line[2:-2].split(" | ") if line.endswith(" |") else None
        rows.append((found.group(1), cells))
    return rows


def _number(row_id: str) -> int:
    return int(row_id[1:])


def legacy_levels(repo_root: Path) -> list[str]:
    """The legacy dollar-index levels, formatted with two decimals, read from the results file."""
    data = json.loads((repo_root / DIAGNOSTICS_RESULT).read_text(encoding="utf-8"))
    levels = data["values"]["legacy_level_check"]["value"]["levels"]
    assert levels, "no legacy levels recorded in the diagnostics results"
    return [f"{float(v):.2f}" for v in levels]


def above_digest(text: str) -> str | None:
    """SHA-256 of the text above the Phase 4 heading, normalised to one trailing newline."""
    parts = _split(text)
    if parts is None:
        return None
    return hashlib.sha256((parts[0].rstrip("\n") + "\n").encode("utf-8")).hexdigest()


def find_frozen_problems(
    text: str, *, above_sha: str = ABOVE_HEADING_SHA256, k94_sha: str = K94_SHA256
) -> list[str]:
    """Findings about the frozen text: everything above the heading, and the K94 line."""
    digest = above_digest(text)
    if digest is None:
        return ["the heading '## <date> — GSD Phase 4 (brief phase 3) core service' must appear exactly once"]
    problems: list[str] = []
    if digest != above_sha:
        problems.append("the text above the Phase 4 heading (rows K1 to K93) was edited")
    k94_lines = [line for line in text.splitlines() if line.startswith(f"| K{FIRST_ROW} | ")]
    if len(k94_lines) != 1:
        problems.append(f"expected exactly one K{FIRST_ROW} line, found {len(k94_lines)}")
    elif hashlib.sha256(k94_lines[0].encode("utf-8")).hexdigest() != k94_sha:
        problems.append(f"the K{FIRST_ROW} line was edited")
    return problems


def _cited_paths(reason: str) -> list[str]:
    return [p.rstrip(".,;:)") for p in PATH_RE.findall(reason)]


def find_row_problems(text: str, repo_root: Path, *, levels: list[str] | None = None) -> list[str]:
    """Every finding about the rows under the Phase 4 heading; an empty list means the rows pass."""
    parts = _split(text)
    if parts is None:
        return ["the heading '## <date> — GSD Phase 4 (brief phase 3) core service' must appear exactly once"]
    rows = _rows(parts[1])
    problems: list[str] = []
    if not rows:
        problems.append("no rows under the Phase 4 heading")
    ids = [_number(row_id) for row_id, _ in rows]
    if ids != list(range(FIRST_ROW, FIRST_ROW + len(ids))):
        problems.append(f"ids not consecutive from K{FIRST_ROW}: {ids}")
    if levels is None:
        levels = legacy_levels(repo_root)
    level_patterns = [(lv, re.compile(r"(?<![\d.])" + re.escape(lv) + r"(?!\d)")) for lv in levels]
    for row_id, cells in rows:
        if cells is None:
            problems.append(f"{row_id} does not end with a closing bar")
            continue
        if len(cells) != 3:
            problems.append(f"{row_id} has {len(cells)} cells")
            continue
        if not all(cell.strip() for cell in cells):
            problems.append(f"{row_id} has an empty cell")
            continue
        decision, reason = cells[1], cells[2]
        # the opening marker; a Phase 4 row is never "Decided" (owner items stay Open, G4)
        if decision.lstrip("* ").startswith("Decided"):
            problems.append(f"{row_id} opens with Decided; owner items stay Open (owner, G4)")
        elif not decision.startswith(ALLOWED_OPENINGS):
            problems.append(f"{row_id} does not open with an allowed marker: {decision[:30]!r}")
        if OPEN_MARKER in decision and not decision.lstrip("* ").startswith(OPEN_MARKER):
            problems.append(f"{row_id}: the open marker is not first")
        # evidence: at least one cited repository path, and every cited path exists
        paths = _cited_paths(reason)
        if not paths:
            problems.append(f"{row_id} cites no repository path")
        for path in paths:
            if not (repo_root / path).exists():
                problems.append(f"{row_id} cites a path that does not exist: {path}")
        # naming (D8) and the legacy levels
        joined = " ".join(cells)
        lowered = re.sub(r"https?://\S+", "", joined).lower()
        for word in FORBIDDEN:
            if word.lower() in lowered:
                problems.append(f"{row_id} contains a forbidden dollar-index name")
        for _lv, pattern in level_patterns:
            if pattern.search(joined):
                problems.append(f"{row_id} contains a legacy dollar-index level")
                break
    return problems


# -- the real file ----------------------------------------------------------------


@pytest.fixture(scope="module")
def root(pytestconfig) -> Path:
    return Path(pytestconfig.rootpath)


@pytest.fixture(scope="module")
def text(root) -> str:
    return (root / "docs" / "DECISIONS.md").read_text(encoding="utf-8")


def test_heading_appears_once_after_k93(text):
    parts = _split(text)
    assert parts is not None, "the Phase 4 heading must appear exactly once"
    above, _ = parts
    assert PHASE3_HEADING.search(above), "the Phase 3 heading must stay above the Phase 4 heading"
    ids_above = [_number(row_id) for row_id, _ in _rows(above)]
    assert ids_above and max(ids_above) == 93, "the last row above the new heading must be K93"
    assert "| K93 |" in above


def test_text_above_the_heading_and_the_k94_line_are_byte_identical(text):
    assert find_frozen_problems(text) == []
    assert above_digest(text) == ABOVE_HEADING_SHA256, "rows K1 to K93 or the text above the heading were edited"


def test_exactly_one_k94_line(text):
    assert sum(1 for line in text.splitlines() if line.startswith("| K94 | ")) == 1


def test_the_real_rows_pass_every_row_check(text, root):
    assert find_row_problems(text, root) == []


def test_no_phase4_row_is_decided_by_the_agent(text):
    for row_id, cells in _rows(_split(text)[1]):
        assert cells is not None
        assert not cells[1].lstrip("* ").startswith("Decided"), f"{row_id} claims a decision before G4"


def test_the_legacy_levels_are_read_from_the_results_file_not_typed_here(root):
    levels = legacy_levels(root)
    assert len(levels) == 2
    source = Path(__file__).read_text(encoding="utf-8")
    assert not any(lv in source for lv in levels)


def test_k95_records_the_guard_change(text, root):
    rows = dict(_rows(_split(text)[1]))
    assert "K95" in rows and rows["K95"] is not None, "row K95 is missing"
    decision, reason = rows["K95"][1], rows["K95"][2]
    assert decision.startswith("**Guard change (D-22)")
    for needle in (
        # the eight tests of research Section 6
        "test_no_service_package_directory",
        "test_no_src_gli_and_no_module_named_gli",
        "test_no_gli_module_in_the_new_roots",
        "test_every_new_lock_package_is_reachable_from_the_six",
        "test_phase3_adds_exactly_the_seven_packages",
        "test_baseline_packages_keep_their_versions_unless_allowed",
        "test_pyproject_keeps_runtime_dependencies_empty",
        "pyproject.toml",
        "uv.lock",
        "gli-phase0-research",
        "K70",
    ):
        assert needle in decision, f"K95 decision does not name {needle!r}"
    assert OPEN_MARKER not in decision
    for path in (
        "research/phase0/tests/test_naming.py",
        "research/phase1/tests/test_formula_tracer.py",
        "research/phase1/tests/test_guards_phase1.py",
        "research/phase1/tests/test_lock_diff.py",
        "research/phase2/tests/test_guards_phase3.py",
        "research/phase2/tests/test_stack_phase3.py",
        "pyproject.toml",
    ):
        assert path in reason, f"K95 reason does not cite {path}"
        assert (root / path).is_file(), f"K95 cites a file that does not exist: {path}"
