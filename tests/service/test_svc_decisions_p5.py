"""Doc-lint for the Phase 5 (brief phase 4) interfaces and packaging section of docs/DECISIONS.md (plan 05-01).

The text above the Phase 5 heading (rows K1 to K139, ending with the Phase 4 owner rulings) is frozen:
its SHA-256 is pinned here. The rows below the heading continue the numbering from K140 without gaps,
have exactly three cells, and each Reason cell cites evidence that exists: a path under one of the listed
roots (``src/gli/``, ``tests/service/``, ``scripts/``, the Phase 5 planning directory and others) or one of
the files ``pyproject.toml``, ``uv.lock``, ``Dockerfile``, ``compose.yaml`` and ``.dockerignore``. Items that
belong to the owner are marked "Open (owner, ...)" first in the Decision cell and never recorded as
decided; answers the owner gave in chat are recorded as "Record (owner answers, <date>)".

The Phase 4 lint (``test_svc_decisions.py``) stops at its own next heading, so each lint keeps exactly its
own scope; this one reads from the Phase 5 heading to the next dated heading or the end of the file.

The two trademarked dollar-index names are built from halves so this file does not contain either one
(D8); the two legacy dollar-index levels are read from the Phase 2 diagnostics results and never typed here.
"""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

import pytest

HEADING = re.compile(
    r"^## \d{4}-\d{2}-\d{2} — GSD Phase 5 \(brief phase 4\) interfaces and packaging$", re.MULTILINE
)
PREVIOUS_HEADING = re.compile(
    r"^## \d{4}-\d{2}-\d{2} — Phase 4 owner rulings \(brief phase 3 closed\)$", re.MULTILINE
)
ROW = re.compile(r"^\| (K\d+) \| ")
FIRST_NEW_ROW = 140
EVIDENCE_PATH = re.compile(
    r"(?:(?:src/gli|tests/service|tests/fixtures_service|tests/fixtures|tests/golden|methodology"
    r"|research/phase0|research/phase1|research/phase2|scripts|docs"
    r"|\.planning/phases/05-interfaces-and-packaging-brief-phase-4)/[A-Za-z0-9_./-]+"
    r"|(?<![A-Za-z0-9_./-])(?:pyproject\.toml|uv\.lock|Dockerfile|compose\.yaml|\.dockerignore))"
)
OPEN_PREFIX = "Open (owner, "
RECORD_PREFIX = "Record (owner answers, 2026-11-25)"
FORBIDDEN = ("DX" + "Y", "US" + "DX")
DIAGNOSTICS_RESULT = "research/phase1/results/03_diagnostics.json"

# Plan 05-16 rows, K156 onward: every topic must appear in at least one of them.
FIRST_GATE_ROW = 156
PHASE5_TOPICS = (
    "operations.py",
    "mcp_server.py",
    "fred_v1",
    "fourteen verbs",
    "sha256:",
    "PoliteClient",
    "attempted",
    "chart_svg",
    "not_found",
    "stateless",
    "exit test",
    "not done",
    "K149",
    "A1",
    "D-09",
)
LAST_ROW_MUST_NAME = ("K149", "A1", "A2", "FRED key", "webhook", "D-09")

# SHA-256 of docs/DECISIONS.md as committed before the Phase 5 section was added (commit bed97b0): the
# whole file, ending after row K139 (a single trailing newline).
ABOVE_HEADING_SHA256 = "09dfb5e0c3c88099bff41b36f93463617e02275d14b931fc2b93abe506e8e3e2"


# -- helpers ----------------------------------------------------------------------


def _split(text: str):
    """Text above the Phase 5 heading and the block below it (``None`` when it is not exactly one)."""
    if len(HEADING.findall(text)) != 1:
        return None
    match = HEADING.search(text)
    below = text[match.end() :]
    # The Phase 5 rows end at the next dated heading, if a later section is ever added.
    following = re.search(r"^## ", below, re.MULTILINE)
    if following:
        below = below[: following.start()]
    return text[: match.start()], below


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


def find_row_problems(text: str, repo_root: Path, *, levels: list[str] | None = None) -> list[str]:
    """Every finding about the Phase 5 heading and its rows; an empty list means they pass."""
    parts = _split(text)
    if parts is None:
        return ["the heading '## <date> — GSD Phase 5 (brief phase 4) interfaces and packaging' must appear exactly once"]
    above, block = parts
    problems: list[str] = []
    if not PREVIOUS_HEADING.search(above):
        problems.append("the Phase 5 heading must come after the Phase 4 owner rulings heading")
    rows = _rows(block)
    if not rows:
        problems.append("no rows under the Phase 5 heading")
    ids = [_number(row_id) for row_id, _ in rows]
    if ids != list(range(FIRST_NEW_ROW, FIRST_NEW_ROW + len(ids))):
        problems.append(f"ids not consecutive from K{FIRST_NEW_ROW}: {ids}")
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
        paths = [p.rstrip(".,;:)") for p in EVIDENCE_PATH.findall(reason)]
        if not paths:
            problems.append(f"{row_id} cites no evidence path")
        for path in paths:
            if not (repo_root / path).exists():
                problems.append(f"{row_id} cites a path that does not exist: {path}")
        bare = decision.lstrip("* ")
        if OPEN_PREFIX in decision and not bare.startswith(OPEN_PREFIX):
            problems.append(f"{row_id}: the open marker is not first")
        if bare.startswith("Decided (owner"):
            problems.append(f"{row_id} records an owner item as decided")
        lowered = re.sub(r"https?://\S+", "", " ".join(cells)).lower()
        for word in FORBIDDEN:
            if word.lower() in lowered:
                problems.append(f"{row_id} contains a forbidden dollar-index name")
        joined = " ".join(cells)
        for _lv, pattern in level_patterns:
            if pattern.search(joined):
                problems.append(f"{row_id} contains a legacy dollar-index level")
                break
    return problems


# -- the real file ----------------------------------------------------------------


@pytest.fixture(scope="module")
def text(repo_root) -> str:
    return (repo_root / "docs" / "DECISIONS.md").read_text(encoding="utf-8")


def _phase5_rows(text: str) -> dict[str, list[str]]:
    rows = _rows(_split(text)[1])
    assert all(cells is not None for _, cells in rows)
    return dict(rows)


def test_heading_appears_once_after_the_phase4_rulings_heading(text):
    parts = _split(text)
    assert parts is not None, "the Phase 5 heading must appear exactly once"
    above, _ = parts
    assert PREVIOUS_HEADING.search(above), "the Phase 4 owner rulings heading must stay above the Phase 5 heading"
    ids_above = [_number(row_id) for row_id, _ in _rows(above)]
    assert ids_above and max(ids_above) == FIRST_NEW_ROW - 1, "the last row above the new heading must be K139"


def test_text_above_the_heading_is_byte_identical(text):
    above, _ = _split(text)
    block = above.rstrip("\n") + "\n"
    assert hashlib.sha256(block.encode("utf-8")).hexdigest() == ABOVE_HEADING_SHA256, (
        "rows K1 to K139 or the text above the Phase 5 heading were edited"
    )


def test_the_real_rows_pass_every_row_check(text, repo_root):
    assert find_row_problems(text, repo_root) == []


def test_k140_records_the_owner_answers_d01_to_d09(text):
    rows = _phase5_rows(text)
    assert "K140" in rows
    decision, reason = rows["K140"][1], rows["K140"][2]
    assert decision.startswith("**" + RECORD_PREFIX)
    for n in range(1, 10):
        assert f"D-0{n}" in decision, f"K140 does not name D-0{n}"
    assert ".planning/phases/05-interfaces-and-packaging-brief-phase-4/05-CONTEXT.md" in reason
    assert not decision.lstrip("* ").startswith("Decided")


def test_k149_is_marked_for_the_owner_to_review(text):
    assert "owner to review" in _phase5_rows(text)["K149"][1]


def test_the_phase5_rows_start_at_k140_and_run_without_a_gap(text):
    ids = [_number(row_id) for row_id in _phase5_rows(text)]
    assert ids[0] == FIRST_NEW_ROW
    assert ids == list(range(FIRST_NEW_ROW, FIRST_NEW_ROW + len(ids)))


def test_the_scaffold_rows_record_each_guard_change(text):
    rows = _phase5_rows(text)
    for row_id, path in (
        ("K141", "research/phase1/tests/test_lock_diff.py"),
        ("K142", "research/phase2/tests/test_stack_phase3.py"),
        ("K143", "tests/service/test_svc_decisions_p5.py"),
        ("K144", "tests/service/test_svc_guards.py"),
    ):
        assert rows[row_id][1].startswith("**Guard change"), row_id
        assert path in rows[row_id][2], f"{row_id} does not cite {path}"


def test_k155_records_the_owners_live_prints_only_ruling(text):
    decision = _phase5_rows(text)["K155"][1]
    assert "Live prints only" in decision
    assert "DEPARTURE" in decision


def test_no_phase5_row_records_an_owner_item_as_decided(text):
    for row_id, cells in _phase5_rows(text).items():
        assert not cells[1].lstrip("* ").startswith("Decided (owner"), row_id


def _gate_rows(text: str) -> dict[str, list[str]]:
    return {rid: cells for rid, cells in _phase5_rows(text).items() if _number(rid) >= FIRST_GATE_ROW}


def test_the_gate_rows_start_at_k156_and_cover_every_phase5_topic(text):
    rows = _gate_rows(text)
    assert rows and next(iter(rows)) == f"K{FIRST_GATE_ROW}"
    body = " ".join(" ".join(cells) for cells in rows.values())
    missing = [topic for topic in PHASE5_TOPICS if topic not in body]
    assert missing == [], f"no row from K{FIRST_GATE_ROW} mentions {missing}"


def test_the_last_row_is_the_open_g4_item_for_the_owner(text):
    rows = _phase5_rows(text)
    last_id = list(rows)[-1]
    decision, reason = rows[last_id][1], rows[last_id][2]
    assert decision.lstrip("* ").startswith("Open (owner, G4)"), last_id
    for name in LAST_ROW_MUST_NAME:
        assert name in decision, f"the last row ({last_id}) does not name {name}"
    assert reason.strip()


def test_no_row_from_k140_starts_as_decided_by_the_owner(text):
    for row_id, cells in _phase5_rows(text).items():
        assert not cells[1].lstrip("* ").startswith("Decided (owner"), row_id


def test_the_gate_rows_do_not_claim_the_host_half_of_the_exit_test(text):
    body = " ".join(" ".join(cells) for cells in _gate_rows(text).values())
    assert "not marked passed" in body
    assert "the image running on the chosen host, is not done" in body


# -- teeth: planted text must be reported -----------------------------------------

LEVELS = ["111.11", "222.22"]
PREVIOUS_LINE = "## 2026-11-25 — Phase 4 owner rulings (brief phase 3 closed)"
P5_LINE = "## 2026-11-25 — GSD Phase 5 (brief phase 4) interfaces and packaging"
EVIDENCE_OK = "Evidence: `src/gli/cli.py`."


def _plant(tmp_path, rows: list[str], *, previous: bool = True, heading: str = P5_LINE) -> str:
    (tmp_path / "src" / "gli").mkdir(parents=True, exist_ok=True)
    (tmp_path / "src" / "gli" / "cli.py").write_text("x = 1\n", encoding="utf-8")
    above = "intro\n\n" + (PREVIOUS_LINE + "\n\n| K139 | a | b |\n\n" if previous else "")
    table = "| # | Decision | Reason |\n|---|---|---|\n"
    return above + heading + "\n\n" + table + "\n".join(rows) + "\n"


GOOD_140 = f"| K140 | **Record (owner answers, 2026-11-25)** a | {EVIDENCE_OK} |"
GOOD_141 = f"| K141 | **Open (owner, G4):** something | {EVIDENCE_OK} |"


def test_planted_good_rows_pass(tmp_path):
    assert find_row_problems(_plant(tmp_path, [GOOD_140, GOOD_141]), tmp_path, levels=LEVELS) == []


def test_planted_missing_heading_is_reported(tmp_path):
    assert find_row_problems("| K140 | a | b |\n", tmp_path, levels=LEVELS)


def test_planted_repeated_heading_is_reported(tmp_path):
    planted = _plant(tmp_path, [GOOD_140]) + "\n" + P5_LINE + "\n"
    problems = find_row_problems(planted, tmp_path, levels=LEVELS)
    assert any("exactly once" in p for p in problems)


def test_planted_heading_before_the_previous_heading_is_reported(tmp_path):
    problems = find_row_problems(_plant(tmp_path, [GOOD_140], previous=False), tmp_path, levels=LEVELS)
    assert any("after the Phase 4 owner rulings heading" in p for p in problems)


def test_planted_id_gap_is_reported(tmp_path):
    rows = [GOOD_140, GOOD_141.replace("K141", "K143")]
    problems = find_row_problems(_plant(tmp_path, rows), tmp_path, levels=LEVELS)
    assert any("consecutive" in p for p in problems)


def test_planted_first_row_not_k140_is_reported(tmp_path):
    problems = find_row_problems(_plant(tmp_path, [GOOD_141]), tmp_path, levels=LEVELS)
    assert any("consecutive" in p for p in problems)


def test_planted_two_cell_row_is_reported(tmp_path):
    problems = find_row_problems(_plant(tmp_path, ["| K140 | only two |"]), tmp_path, levels=LEVELS)
    assert any("K140" in p and "cells" in p for p in problems)


def test_planted_empty_cell_is_reported(tmp_path):
    row = f"| K140 |  | {EVIDENCE_OK} |"
    problems = find_row_problems(_plant(tmp_path, [row]), tmp_path, levels=LEVELS)
    assert any("K140" in p and "empty cell" in p for p in problems)


def test_planted_row_without_a_closing_bar_is_reported(tmp_path):
    problems = find_row_problems(_plant(tmp_path, ["| K140 | a | b"]), tmp_path, levels=LEVELS)
    assert any("closing bar" in p for p in problems)


def test_planted_missing_path_is_reported(tmp_path):
    row = "| K140 | a | Evidence: `src/gli/no_such_file.py`. |"
    problems = find_row_problems(_plant(tmp_path, [row]), tmp_path, levels=LEVELS)
    assert any("does not exist" in p for p in problems)


def test_planted_row_without_evidence_is_reported(tmp_path):
    problems = find_row_problems(_plant(tmp_path, ["| K140 | a | no citation here |"]), tmp_path, levels=LEVELS)
    assert any("no evidence path" in p for p in problems)


def test_a_packaging_file_is_evidence_once_it_exists(tmp_path):
    row = "| K140 | a | Evidence: `Dockerfile`. |"
    planted = _plant(tmp_path, [row])
    assert any("does not exist" in p for p in find_row_problems(planted, tmp_path, levels=LEVELS))
    (tmp_path / "Dockerfile").write_text("FROM scratch\n", encoding="utf-8")
    assert find_row_problems(planted, tmp_path, levels=LEVELS) == []


def test_planted_misplaced_open_marker_is_reported(tmp_path):
    row = f"| K141 | Something first, then Open (owner, G4) | {EVIDENCE_OK} |"
    problems = find_row_problems(_plant(tmp_path, [GOOD_140, row]), tmp_path, levels=LEVELS)
    assert any("open marker is not first" in p for p in problems)


def test_planted_owner_item_recorded_as_decided_is_reported(tmp_path):
    row = f"| K141 | **Decided (owner, G4):** x | {EVIDENCE_OK} |"
    problems = find_row_problems(_plant(tmp_path, [GOOD_140, row]), tmp_path, levels=LEVELS)
    assert any("as decided" in p for p in problems)


@pytest.mark.parametrize("word", FORBIDDEN)
def test_planted_forbidden_name_is_reported(tmp_path, word):
    row = f"| K140 | the {word} index | {EVIDENCE_OK} |"
    problems = find_row_problems(_plant(tmp_path, [row]), tmp_path, levels=LEVELS)
    assert any("forbidden dollar-index name" in p for p in problems)


def test_planted_legacy_level_is_reported_by_whole_number_match(tmp_path):
    bad = f"| K140 | level 111.11 here | {EVIDENCE_OK} |"
    assert any("legacy" in p for p in find_row_problems(_plant(tmp_path, [bad]), tmp_path, levels=LEVELS))
    near = f"| K140 | level 1111.115 and 0.111.11 | {EVIDENCE_OK} |"
    assert find_row_problems(_plant(tmp_path, [near]), tmp_path, levels=LEVELS) == []


def test_a_later_heading_ends_the_phase5_block(tmp_path):
    planted = _plant(tmp_path, [GOOD_140]) + "\n## 2026-12-01 — something later\n\n| K999 | a | b |\n"
    assert find_row_problems(planted, tmp_path, levels=LEVELS) == []


def test_the_legacy_levels_are_read_from_the_results_file_not_typed_here(repo_root):
    levels = legacy_levels(repo_root)
    assert len(levels) == 2
    source = Path(__file__).read_text(encoding="utf-8")
    assert not any(lv in source for lv in levels)
