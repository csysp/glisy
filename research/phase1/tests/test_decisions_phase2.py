"""Doc-lint for the Phase 2 (brief phase 1) results section of docs/DECISIONS.md (plan 02-15).

The text above the new heading (every row K1 to K40) is frozen: its SHA-256 is pinned
here. The rows below the heading continue the numbering from K41 without gaps, have
exactly three cells, and each Reason cell cites evidence: ``docs/PROTOTYPE.md`` with a
section that exists, or an existing path under ``research/phase1/``,
``tests/fixtures_history/``, ``tests/golden/`` or ``methodology/``, and also a
``SOURCES.md`` section or an existing ``tests/fixtures/`` path (the Phase 1 lint
``research/phase0/tests/test_decisions_md.py`` reads these rows too).

Items that belong to the owner are recorded as "Open (owner, G2)" at the start of the
Decision cell and never as decided. The two trademarked dollar-index names are built
from halves so this file does not contain either one (D8). Research tooling, not the
``gli`` package (K36).
"""

from __future__ import annotations

import hashlib
import re

import pytest

HEADING = re.compile(
    r"^## \d{4}-\d{2}-\d{2} — GSD Phase 2 \(brief phase 1\) results$", re.MULTILINE
)
PHASE1_HEADING = re.compile(
    r"^## \d{4}-\d{2}-\d{2} — GSD Phase 1 \(brief phase 0\) results$", re.MULTILINE
)
NEXT_SECTION = re.compile(r"^## \d{4}-\d{2}-\d{2} — GSD Phase 3 \(brief phase 2\)", re.MULTILINE)
ROW = re.compile(r"^\| (K\d+) \| ")
FIXTURE_PATH = re.compile(r"tests/fixtures/[A-Za-z0-9_./-]+")
EVIDENCE_PATH = re.compile(
    r"(?:research/phase1|tests/fixtures_history|tests/golden|methodology)/[A-Za-z0-9_./-]+"
)
PROTOTYPE_CITE = "docs/PROTOTYPE.md § "
OPEN_MARKER = "Open (owner, G2)"
FORBIDDEN = ("DX" + "Y", "US" + "DX")

# SHA-256 of docs/DECISIONS.md as committed at the start of plan 02-15: the whole file,
# ending after row K40 (a single trailing newline).
ABOVE_HEADING_SHA256 = (
    "fdafcfff316a69f5972cdb18c3146f165a9990c8faeab7a36159e65e103ed618"
)

FIRST_NEW_ROW = 41


@pytest.fixture(scope="module")
def text(repo_root) -> str:
    return (repo_root / "docs" / "DECISIONS.md").read_text(encoding="utf-8")


@pytest.fixture(scope="module")
def prototype_headings(repo_root) -> list[str]:
    body = (repo_root / "docs" / "PROTOTYPE.md").read_text(encoding="utf-8")
    return re.findall(r"^#{2,3} (.+)$", body, re.MULTILINE)


def _split(text: str):
    """Text above the Phase 2 results heading, and the block below it up to the Phase 3 heading.

    Rows of later phases are linted by their own phase's lint.
    """
    match = HEADING.search(text)
    assert match, (
        "the heading '## <date> — GSD Phase 2 (brief phase 1) results' is missing"
    )
    assert len(HEADING.findall(text)) == 1, (
        "the Phase 2 results heading must appear once"
    )
    below = text[match.end() :]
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
        assert line.endswith(" |"), (
            f"row {found.group(1)} does not end with a closing bar"
        )
        cells = line[2:-2].split(" | ")
        rows.append((found.group(1), cells))
    return rows


def _number(row_id: str) -> int:
    return int(row_id[1:])


def _new_rows(text: str) -> list[tuple[str, list[str]]]:
    return _rows(_split(text)[1])


def test_heading_appears_once_after_k40(text):
    above, _ = _split(text)
    assert PHASE1_HEADING.search(above), (
        "the Phase 1 heading must stay above the Phase 2 results heading"
    )
    ids_above = [_number(row_id) for row_id, _ in _rows(above)]
    assert ids_above and max(ids_above) == 40, (
        "the last row above the new heading must be K40"
    )
    assert "| K40 |" in above


def test_text_above_the_heading_is_byte_identical(text):
    above, _ = _split(text)
    block = above.rstrip("\n") + "\n"
    assert hashlib.sha256(block.encode("utf-8")).hexdigest() == ABOVE_HEADING_SHA256, (
        "rows K1 to K40 or the text above the Phase 2 results heading were edited"
    )


def test_row_ids_continue_from_k41_without_gaps(text):
    ids = [_number(row_id) for row_id, _ in _new_rows(text)]
    assert ids, "no rows under the Phase 2 results heading"
    assert ids == list(range(FIRST_NEW_ROW, FIRST_NEW_ROW + len(ids))), (
        f"ids not consecutive from K41: {ids}"
    )


def test_every_row_has_three_cells(text):
    for row_id, cells in _new_rows(text):
        assert len(cells) == 3, f"{row_id} has {len(cells)} cells"
        assert all(cell.strip() for cell in cells), f"{row_id} has an empty cell"


def test_every_reason_cites_evidence(text, repo_root, prototype_headings):
    for row_id, cells in _new_rows(text):
        reason = cells[2]
        # (1) docs/PROTOTYPE.md with a section that exists, or a path that exists
        cites = [
            reason[m.end() :] for m in re.finditer(re.escape(PROTOTYPE_CITE), reason)
        ]
        for tail in cites:
            assert any(tail.startswith(h) for h in prototype_headings), (
                f"{row_id} cites a docs/PROTOTYPE.md section that does not exist: {tail[:40]!r}"
            )
        paths = [p.rstrip(".,;:)") for p in EVIDENCE_PATH.findall(reason)]
        assert cites or paths, (
            f"{row_id} cites neither a docs/PROTOTYPE.md section nor an evidence path"
        )
        for path in paths:
            assert (repo_root / path).exists(), (
                f"{row_id} cites a path that does not exist: {path}"
            )
        # (2) the Phase 1 rule: SOURCES.md or an existing tests/fixtures/ path
        fixtures = [p.rstrip(".,;:)") for p in FIXTURE_PATH.findall(reason)]
        assert "SOURCES.md" in reason or fixtures, (
            f"{row_id} cites no SOURCES.md section or fixture"
        )
        for path in fixtures:
            assert (repo_root / path).exists(), (
                f"{row_id} cites a fixture that does not exist: {path}"
            )


def test_open_marker_is_first_in_the_decision_cell(text):
    for row_id, cells in _new_rows(text):
        decision = cells[1]
        if OPEN_MARKER in decision:
            assert decision.lstrip("* ").startswith(OPEN_MARKER), (
                f"{row_id}: the open marker is not first"
            )
        assert "Open (owner, G1)" not in decision, (
            f"{row_id} uses the marker reserved for the G1 rows"
        )


def test_no_forbidden_dollar_index_name(text):
    lowered = re.sub(r"https?://\S+", "", text).lower()
    for word in FORBIDDEN:
        assert word.lower() not in lowered, (
            "docs/DECISIONS.md contains a forbidden dollar-index name"
        )


def test_k41_is_the_china_total_assets_disclosure(text):
    rows = dict(_new_rows(text))
    assert "K41" in rows
    decision, reason = rows["K41"][1], rows["K41"][2]
    assert decision.startswith("**Disclosure (D-25): China total assets use the PBOC")
    # the month counts, the dead years and the agreement figure come from the census file
    for needle in (
        "214",
        "73",
        "2009",
        "2014",
        "1.235E-6",
        "BIS WS_CBTA times 10",
        "not a silent substitution",
        "D-07",
    ):
        assert needle in decision, f"K41 decision does not mention {needle!r}"
    assert "docs/PROTOTYPE.md § Assumptions and gaps" in reason
    assert "research/phase1/inputs/census_pboc.json" in reason
    assert "SOURCES.md § Findings by source" in reason
    assert OPEN_MARKER not in decision


TOPICS = (
    "China total assets",
    "Japan M2",
    "ON RRP",
    "first_print",
    "methodology/gli-v1.0.toml",
    "manifest.json",
    "band trigger",
    "correlation",
    "DTWEXBGS",
    "legacy",
)

# Disclosure-list items of docs/PROTOTYPE.md that each need a row (plan 02-15 and orchestrator note).
DISCLOSURE_NEEDLES = (
    "2005-12 to 2006-01",  # the seam
    "follow-up budget of 14",  # plan 02-03b
    "calibration",  # ordering of calibration and first look
    "2020-03",  # flash and nowcast misses, not investigated
    "K29",  # publisher obligations
    "retry",  # PBOC 404 intermittency
)


def test_rows_cover_the_required_topics(text):
    rows = _new_rows(text)
    decisions = " ".join(cells[1] for _, cells in rows)
    for topic in TOPICS:
        assert topic in decisions, f"no row covers {topic!r}"
    joined = " ".join(" ".join(cells) for _, cells in rows)
    for needle in DISCLOSURE_NEEDLES:
        assert needle in joined, f"no row covers the disclosure {needle!r}"


def test_remaining_rows_exist_and_open_items_are_listed(text):
    rows = _new_rows(text)
    ids = [_number(row_id) for row_id, _ in rows]
    assert max(ids) >= 49, "rows K42 onward are missing"
    assert sum(1 for i in ids if i >= 42) >= 8
    open_rows = [(i, c) for i, c in rows if OPEN_MARKER in c[1]]
    assert len(open_rows) >= 2
    # Before gate G2 the last row (K66) lists the owner items still open, including the deferred ones.
    # The owner answered G2 on 2026-11-18 (rows K67 to K69), so the check applies to K66 and the new
    # last row (K69) must list what is still open afterwards.
    pre_g2 = [(i, c) for i, c in rows if _number(i) <= 66]
    _, k66_cells = pre_g2[-1]
    assert k66_cells[1].lstrip("* ").startswith(OPEN_MARKER)
    for item in ("K24", "K26", "K27", "K30", "K33", "K38", "K40"):
        assert item in k66_cells[1], f"the K66 row does not list {item}"
    _, last_cells = rows[-1]
    assert last_cells[1].lstrip("* ").startswith("Open (owner,")
    for item in ("K24", "K27", "K30", "K33"):
        assert item in last_cells[1], f"the last row does not list {item}"


def test_nothing_is_decided_for_the_owner(text):
    # Rows up to K66 were written before the owner answered G2 and must not record decisions.
    # K67 and K68 record the owner's G2 answers of 2026-11-18 (checked by the next test).
    for row_id, cells in _new_rows(text):
        if _number(row_id) > 66:
            continue
        assert not cells[1].lstrip("* ").startswith("Decided"), (
            f"{row_id} records a decision as if the owner made it"
        )


def test_the_g2_outcome_rows_record_the_owners_answers(text):
    rows = dict(_new_rows(text))
    k67, k68, k69 = (rows[f"K{n}"][1] for n in (67, 68, 69))
    assert k67.lstrip("* ").startswith("G2 approved with answers (owner, 2026-11-18)")
    assert "approve-with-answers" in k67 and "not an open item" in k67
    for answer in ("Keep frozen default", "Keep BIS x10 for now", "Carry to Phase 3"):
        assert answer in k67, f"K67 does not quote the owner's answer {answer!r}"
    assert k68.lstrip("* ").startswith("Decided (owner, G2, 2026-11-18)")
    assert "829b56937576071afc713c6fc68f87c470485a2ae78c8269cf56d068f3800f8c" in k67
    assert k69.lstrip("* ").startswith("Open (owner, later gates)")


def test_deviation_rows_are_marked(text):
    deviations = [
        c[1] for _, c in _new_rows(text) if c[1].lstrip("* ").startswith("Deviation")
    ]
    assert len(deviations) >= 5
    joined = " ".join(deviations)
    for needle in ("PBOC", "calibration", "wave", "oracle", "follow-up"):
        assert needle in joined, f"no Deviation row covers {needle!r}"
