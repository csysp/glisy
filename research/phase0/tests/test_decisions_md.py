"""Doc-lint for the phase 0 section of docs/DECISIONS.md (plan 01-10).

The rows above the phase heading (K1 to K14) are frozen: their SHA-256 is pinned
here. The rows below it must continue the numbering without gaps, have exactly
three cells, and each Reason cell must cite evidence: a SOURCES.md section or a
``tests/fixtures/`` path that exists. Decisions that belong to the owner are
recorded as "Open (owner, G1)" and never as decided.

The two trademarked dollar-index names are built from halves so this file does
not contain either one (D8).
"""

from __future__ import annotations

import hashlib
import re

import pytest

HEADING = re.compile(r"^## \d{4}-\d{2}-\d{2} — GSD Phase 1 \(brief phase 0\) results$", re.M)
ROW = re.compile(r"^\| (K\d+) \| ")
FIXTURE_PATH = re.compile(r"tests/fixtures/[A-Za-z0-9_./-]+")
FORBIDDEN = ("DX" + "Y", "US" + "DX")

# SHA-256 of docs/DECISIONS.md as committed at the start of plan 01-10: the
# heading, the Kickoff table (K1 to K13) and the K14 table, ending after row K14.
ABOVE_HEADING_SHA256 = "82078deb84c3aa60a08fbe2ccb63f874e95072041d697dd98fbc75e1b8512d17"


@pytest.fixture(scope="module")
def text(repo_root) -> str:
    return (repo_root / "docs" / "DECISIONS.md").read_text(encoding="utf-8")


def _split(text: str):
    match = HEADING.search(text)
    assert match, "the phase heading '## <date> — GSD Phase 1 (brief phase 0) results' is missing"
    assert len(HEADING.findall(text)) == 1, "the phase heading must appear once"
    return text[: match.start()], text[match.end():]


def _rows(block: str) -> list[tuple[str, list[str]]]:
    rows = []
    for line in block.splitlines():
        found = ROW.match(line)
        if not found:
            continue
        assert line.endswith(" |"), f"row {found.group(1)} does not end with a closing bar"
        cells = line[2:-2].split(" | ")
        rows.append((found.group(1), cells))
    return rows


def _number(row_id: str) -> int:
    return int(row_id[1:])


def test_rows_above_heading_are_unchanged(text):
    above, _ = _split(text)
    block = above.rstrip("\n") + "\n"
    assert hashlib.sha256(block.encode("utf-8")).hexdigest() == ABOVE_HEADING_SHA256
    assert "| K1 |" in above and "| K14 |" in above


def test_row_ids_continue_from_k14_without_gaps(text):
    above, below = _split(text)
    highest = max(_number(row_id) for row_id, _ in _rows(above))
    assert highest == 14
    ids = [_number(row_id) for row_id, _ in _rows(below)]
    assert ids, "no rows under the phase heading"
    assert ids == list(range(15, 15 + len(ids))), f"ids not consecutive from K15: {ids}"


def test_every_row_has_three_cells(text):
    _, below = _split(text)
    for row_id, cells in _rows(below):
        assert len(cells) == 3, f"{row_id} has {len(cells)} cells"
        assert all(cell.strip() for cell in cells), f"{row_id} has an empty cell"


def test_every_reason_cites_evidence(text, repo_root):
    _, below = _split(text)
    for row_id, cells in _rows(below):
        reason = cells[2]
        paths = [p.rstrip(".,;:)") for p in FIXTURE_PATH.findall(reason)]
        assert "SOURCES.md" in reason or paths, f"{row_id} cites no SOURCES.md section or fixture"
        for path in paths:
            assert (repo_root / path).exists(), f"{row_id} cites a fixture that does not exist: {path}"


def test_fred_route_row_is_k15_and_names_both_routes(text):
    _, below = _split(text)
    row_id, cells = _rows(below)[0]
    assert row_id == "K15"
    decision = cells[1]
    for needle in ("ALFRED", "alfredgraph.csv", "FRED API v2", "FRED API v1", "removed from logs"):
        assert needle in decision, f"K15 decision does not mention {needle!r}"
    assert "SOURCES.md § FRED access route" in cells[2]
    assert "override" in decision


def test_no_forbidden_dollar_index_name(text):
    lowered = re.sub(r"https?://\S+", "", text).lower()
    for word in FORBIDDEN:
        assert word.lower() not in lowered, "docs/DECISIONS.md contains a forbidden dollar-index name"
