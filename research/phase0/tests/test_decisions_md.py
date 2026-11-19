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
NEXT_SECTION = re.compile(r"^## \d{4}-\d{2}-\d{2} — GSD Phase 3 \(brief phase 2\)", re.MULTILINE)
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
    """Text above the Phase 1 heading, and the block below it up to the Phase 3 heading.

    Rows of later phases are linted by their own phase's lint.
    """
    match = HEADING.search(text)
    assert match, "the phase heading '## <date> — GSD Phase 1 (brief phase 0) results' is missing"
    assert len(HEADING.findall(text)) == 1, "the phase heading must appear once"
    below = text[match.end():]
    later = NEXT_SECTION.search(below)
    if later:
        below = below[: later.start()]
    return text[: match.start()], below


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


def test_open_owner_items_are_marked_open_not_decided(text):
    _, below = _split(text)
    open_rows = [(i, c) for i, c in _rows(below) if "Open (owner, G1)" in c[1]]
    # The marker sits at the start of the Decision cell, so an open item can
    # never read as decided.
    for row_id, cells in open_rows:
        assert cells[1].lstrip("* ").startswith("Open (owner, G1)"), f"{row_id}: marker is not first"
    assert len(open_rows) >= 4
    joined = " ".join(cells[1] for _, cells in open_rows)
    for topic in ("httpx", "Japan M2", "Fed direct", "ICE", "PBOC", "goldens", "gli.core"):
        assert topic in joined, f"no open row covers {topic!r}"


def test_fred_storing_clauses_row_is_decided_by_owner(text):
    _, below = _split(text)
    rows = [(i, c) for i, c in _rows(below) if "item (p)" in c[1]]
    assert len(rows) == 1
    row_id, cells = rows[0]
    assert "owner decision, 2026-11-17" in cells[1]
    assert "Open (owner, G1)" not in cells[1]
    assert "K14 is not reopened" in cells[1]


def test_deviations_from_the_report_are_recorded(text):
    _, below = _split(text)
    deviations = [c[1] for _, c in _rows(below) if c[1].startswith("**Deviation:")]
    joined = " ".join(deviations)
    for needle in ("PBOC", "BIS", "vintages", "WTREGEN"):
        assert needle in joined, f"no Deviation row covers {needle!r}"


def test_no_forbidden_dollar_index_name(text):
    lowered = re.sub(r"https?://\S+", "", text).lower()
    for word in FORBIDDEN:
        assert word.lower() not in lowered, "docs/DECISIONS.md contains a forbidden dollar-index name"


def test_g1_answer_is_recorded_and_deferred_rows_stay_open(text):
    """The owner's G1 answer (2026-11-17): K25, K28, K29 decided, K33 open, the rest deferred."""
    _, below = _split(text)
    rows = {row_id: cells for row_id, cells in _rows(below)}
    for row_id in ("K25", "K28", "K29"):
        decision = rows[row_id][1]
        assert decision.startswith("**Decided (owner, G1, 2026-11-17)"), row_id
        assert "Open (owner, G1)" not in decision, row_id
    # K25: the series ends in 2017 and the combination is not decided here
    assert "MYAGM2JPM189S" in rows["K25"][1] and "ends in 2017" in rows["K25"][1]
    assert "NOT decided" in rows["K25"][1] and "K33" in rows["K25"][1]
    # K28: the pboc.io domain is cited as the owner's reference, not as evidence
    assert "pboc.io" in rows["K28"][1] and "did not fetch" in rows["K28"][2]
    # K33 stays open, under a deeper look
    assert rows["K33"][1].startswith("**Open (owner, G1)")
    assert "deeper look" in rows["K33"][1]
    # K34 is a record of the outcome and carries the verbatim answer
    k34 = rows["K34"][1]
    assert k34.startswith("**G1 approved with deferrals (owner, 2026-11-17)")
    assert "Open (owner, G1)" not in k34
    assert "approve-defer" in k34 and "approved g1 with some caveats" in k34
    # every other open row keeps its own marker (deferred to Phase 2, not decided)
    for row_id in ("K24", "K26", "K27", "K30", "K31", "K32"):
        assert rows[row_id][1].lstrip("* ").startswith("Open (owner, G1)"), row_id
        assert row_id in k34, row_id


# SHA-256 of the K25, K28 and K29 row lines as the owner's G1 answer was recorded: the K33 follow-up must
# not edit an owner-decided row (it adds K35 as a finding instead).
OWNER_DECIDED_ROW_SHA256 = {
    "K25": "5d03fee7c8d105000c69bfec526c1618415c9d40b84091db17f43de645f3eb3a",
    "K28": "64391912d816825f633920f9fbc183319d48783c43c0b450c384eab11c6d80a8",
    "K29": "70a9e1c7e88a221bd096737a6707c14f72c65eefce2a6721d37963d6b30048d2",
}


def test_owner_decided_rows_are_byte_identical(text):
    lines = {line.split(" | ")[0][2:]: line for line in text.splitlines() if ROW.match(line)}
    for row_id, digest in OWNER_DECIDED_ROW_SHA256.items():
        assert hashlib.sha256(lines[row_id].encode("utf-8")).hexdigest() == digest, f"{row_id} was edited"


def test_k33_stays_open_and_carries_the_follow_up_findings(text):
    _, below = _split(text)
    rows = {row_id: cells for row_id, cells in _rows(below)}
    decision, reason = rows["K33"][1], rows["K33"][2]
    assert decision.startswith("**Open (owner, G1)")
    assert "deeper look" in decision and "nothing is decided here" in decision
    for needle in (
        "K33 follow-up",
        "monthly average",
        "month-end",
        "no independent current machine source",
        "pboc.io/api.html is not a statistics API",
        "0.994024",
        "(A) BOJ only",
        "(E) FRED as a cross-check only",
        "SOURCES.md § K33 deeper look",
    ):
        assert needle in reason, needle
    assert "Decided" not in decision


def test_k35_is_a_finding_not_a_decision(text):
    _, below = _split(text)
    rows = {row_id: cells for row_id, cells in _rows(below)}
    ids = [row_id for row_id, _ in _rows(below)]
    # K35 follows K34; later phases append rows (K36 onwards) after it.
    assert "K35" in ids and ids[ids.index("K35") - 1] == "K34"
    decision = rows["K35"][1]
    assert decision.startswith("**Finding, not a decision")
    assert "Open (owner, G1)" not in decision and "Decided" not in decision
    for needle in ("K25", "K28", "Neither row was edited", "static offline snapshot downloaded via wget"):
        assert needle in decision, needle
