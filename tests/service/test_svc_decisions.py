"""Doc-lint for the Phase 4 (brief phase 3) core service section of docs/DECISIONS.md (plan 04-02).

The text above the Phase 4 heading (rows K1 to K112, ending with the G3 answer) is frozen: its
SHA-256 is pinned here. The rows below the heading continue the numbering from K113 without gaps,
have exactly three cells, and each Reason cell cites evidence that exists: a path under ``src/gli/``,
``tests/service/``, ``tests/fixtures_service/`` or one of the other listed roots, or one of the
files ``pyproject.toml``, ``uv.lock`` and ``docs/SOURCES.md``. Items that belong to the owner are
marked "Open (owner, ...)" first in the Decision cell and never recorded as decided; answers the
owner gave in chat are recorded as "Record (owner answers, <date>)", never as decisions.

The Phase 3 lint (``research/phase2/tests/test_decisions_phase3.py``) stops at this section's heading,
so each lint keeps exactly its own scope. The Phase 5 lint (``test_svc_decisions_p5.py``) starts at its
own heading and this lint stops at it, as at every later dated heading.

The two trademarked dollar-index names are built from halves so this file does not contain either
one (D8); the two legacy dollar-index levels are read from the Phase 2 diagnostics results and never
typed here.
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
G3_HEADING = re.compile(
    r"^## \d{4}-\d{2}-\d{2} — Gate G3 answered \(brief phase 2 closed\)$", re.MULTILINE
)
ROW = re.compile(r"^\| (K\d+) \| ")
FIRST_NEW_ROW = 113
EVIDENCE_PATH = re.compile(
    r"(?:(?:src/gli|tests/service|tests/fixtures_service|tests/fixtures_history|tests/fixtures"
    r"|tests/golden|tests/oracle|methodology|research/phase0|research/phase1|research/phase2"
    r"|\.planning/phases/04-core-service-brief-phase-3)/[A-Za-z0-9_./-]+"
    r"|(?<![A-Za-z0-9_./-])(?:pyproject\.toml|uv\.lock|docs/SOURCES\.md))"
)
OPEN_PREFIX = "Open (owner, "
RECORD_PREFIX = "Record (owner answers, 2026-11-24)"
FORBIDDEN = ("DX" + "Y", "US" + "DX")
DIAGNOSTICS_RESULT = "research/phase1/results/03_diagnostics.json"

# SHA-256 of docs/DECISIONS.md as committed at the start of plan 04-02: the whole file, ending
# after row K112 (a single trailing newline).
ABOVE_HEADING_SHA256 = (
    "c4bc8dce89343f99000b216c5079b0ef06ce04e2430f571be8bc24d0d93dc628"
)


# -- helpers ----------------------------------------------------------------------


def _split(text: str):
    """Text above the Phase 4 heading and the block below it (``None`` when it is not exactly one)."""
    if len(HEADING.findall(text)) != 1:
        return None
    match = HEADING.search(text)
    below = text[match.end() :]
    # The Phase 4 rows end at the next dated heading (K139 onward record later owner rulings).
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
    """Every finding about the Phase 4 heading and its rows; an empty list means they pass."""
    parts = _split(text)
    if parts is None:
        return ["the heading '## <date> — GSD Phase 4 (brief phase 3) core service' must appear exactly once"]
    above, block = parts
    problems: list[str] = []
    if not G3_HEADING.search(above):
        problems.append("the Phase 4 heading must come after the Gate G3 heading")
    rows = _rows(block)
    if not rows:
        problems.append("no rows under the Phase 4 heading")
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
        # owner items
        bare = decision.lstrip("* ")
        if OPEN_PREFIX in decision and not bare.startswith(OPEN_PREFIX):
            problems.append(f"{row_id}: the open marker is not first")
        if bare.startswith("Decided (owner"):
            problems.append(f"{row_id} records an owner item as decided")
        # naming (D8) and the legacy levels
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


def _phase4_rows(text: str) -> dict[str, list[str]]:
    rows = _rows(_split(text)[1])
    assert all(cells is not None for _, cells in rows)
    return dict(rows)


def test_heading_appears_once_after_the_g3_heading(text):
    parts = _split(text)
    assert parts is not None, "the Phase 4 heading must appear exactly once"
    above, _ = parts
    assert G3_HEADING.search(above), "the G3 heading must stay above the Phase 4 heading"
    ids_above = [_number(row_id) for row_id, _ in _rows(above)]
    assert ids_above and max(ids_above) == FIRST_NEW_ROW - 1, "the last row above the new heading must be K112"


def test_text_above_the_heading_is_byte_identical(text):
    above, _ = _split(text)
    block = above.rstrip("\n") + "\n"
    assert hashlib.sha256(block.encode("utf-8")).hexdigest() == ABOVE_HEADING_SHA256, (
        "rows K1 to K112 or the text above the Phase 4 heading were edited"
    )


def test_the_real_rows_pass_every_row_check(text, repo_root):
    assert find_row_problems(text, repo_root) == []


def test_k113_records_the_owner_answers_d01_to_d09(text):
    rows = _phase4_rows(text)
    assert "K113" in rows
    decision, reason = rows["K113"][1], rows["K113"][2]
    assert decision.startswith("**" + RECORD_PREFIX)
    for n in range(1, 10):
        assert f"D-0{n}" in decision, f"K113 does not name D-0{n}"
    assert ".planning/phases/04-core-service-brief-phase-3/04-CONTEXT.md" in reason
    assert not decision.lstrip("* ").startswith("Decided")


GUARD_FILES = (
    "research/phase0/tests/test_naming.py",
    "research/phase1/tests/test_formula_tracer.py",
    "research/phase1/tests/test_guards_phase1.py",
    "research/phase2/tests/test_guards_phase3.py",
    "research/phase1/tests/test_lock_diff.py",
    "research/phase2/tests/test_stack_phase3.py",
)


def test_scaffold_rows_record_each_guard_change(text):
    rows = _phase4_rows(text)
    # K114: the package and its dependencies
    k114 = rows["K114"][1]
    for needle in ("D-05", "D-06", "pydantic", "pydantic-core", "annotated-types", "typing-inspection"):
        assert needle in k114, f"K114 does not name {needle!r}"
    # K115 to K120: one row per frozen guard file, in order, naming and citing exactly that file
    named = []
    for number, path in zip(range(115, 121), GUARD_FILES, strict=True):
        decision, reason = rows[f"K{number}"][1], rows[f"K{number}"][2]
        basename = path.rsplit("/", 1)[1]
        assert decision.startswith("**Guard change (K36 lifted"), f"K{number} is not a guard-change row"
        in_decision = [g for g in GUARD_FILES if g.rsplit("/", 1)[1] in decision]
        assert in_decision == [path], f"K{number} must name exactly {basename}, names {in_decision}"
        assert path in reason, f"K{number} does not cite {path}"
        named.append(path)
    assert sorted(named) == sorted(GUARD_FILES)
    # K121: the lint scope change cites both lint files and the service guards
    k121 = rows["K121"][2]
    for path in (
        "research/phase2/tests/test_decisions_phase3.py",
        "tests/service/test_svc_decisions.py",
        "tests/service/test_svc_guards.py",
    ):
        assert path in k121, f"K121 does not cite {path}"


def test_the_guard_files_named_by_the_rows_are_the_ones_plan_04_01_amended(repo_root):
    """Every file the rows name exists, and the six are distinct."""
    assert len(set(GUARD_FILES)) == 6
    for path in GUARD_FILES:
        assert (repo_root / path).is_file(), path


# -- plan 04-16: the implementation rows K122 to K138 ---------------------------------

FIRST_IMPLEMENTATION_ROW = 122
LAST_IMPLEMENTATION_ROW = 138
PHASE4_TOPICS = (
    "availability",
    "is_complete",
    "obs_hwm",
    "16 digest rows",
    "22 for flash",
    "live_from_period",
    "rule Final date",
    "us_pit",
    "fallback_sources",
    "fredgraph",
    "K30",
    "BIS x10",
    "exit code",
    "ratio guard",
    "A1",
    "K25",
    "COVERAGE.md",
    "D-03",
    "D-04",
    "origin recorded",
)
LAST_ROW_NAMES = ("D-07", "K126", "K128", "G4", "D-09")


def find_topic_problems(text: str) -> list[str]:
    """Findings about the implementation rows: every topic in some row from K122, the last row open."""
    parts = _split(text)
    if parts is None:
        return ["the Phase 4 heading is missing"]
    rows = [(row_id, cells) for row_id, cells in _rows(parts[1]) if cells is not None]
    late = [(row_id, cells) for row_id, cells in rows if _number(row_id) >= FIRST_IMPLEMENTATION_ROW]
    problems: list[str] = []
    if not late:
        return [f"no row from K{FIRST_IMPLEMENTATION_ROW}"]
    late_text = " ".join(" ".join(cells) for _, cells in late)
    for topic in PHASE4_TOPICS:
        if topic not in late_text:
            problems.append(f"no row from K{FIRST_IMPLEMENTATION_ROW} mentions {topic!r}")
    last_id, last_cells = rows[-1]
    if not last_cells[1].lstrip("* ").startswith("Open (owner, later gates)"):
        problems.append(f"the last row {last_id} does not start with the open marker")
    for needle in LAST_ROW_NAMES:
        if needle not in " ".join(last_cells):
            problems.append(f"the last row {last_id} does not name {needle}")
    for row_id, cells in rows:
        if cells[1].lstrip("* ").startswith("Decided (owner"):
            problems.append(f"{row_id} starts with 'Decided (owner'")
    return problems


def test_the_implementation_rows_run_from_k122_to_k138(text):
    ids = [_number(row_id) for row_id in _phase4_rows(text)]
    assert ids[0] == FIRST_NEW_ROW
    assert ids[-1] == LAST_IMPLEMENTATION_ROW
    assert ids == list(range(FIRST_NEW_ROW, LAST_IMPLEMENTATION_ROW + 1))


def test_every_phase4_topic_is_in_a_row_from_k122_and_the_last_row_is_open(text):
    assert find_topic_problems(text) == []


def test_no_phase4_row_records_an_owner_item_as_decided(text):
    for row_id, cells in _phase4_rows(text).items():
        assert not cells[1].lstrip("* ").startswith("Decided (owner"), row_id


def test_the_open_rows_are_marked_open_first(text):
    rows = _phase4_rows(text)
    for row_id in ("K126", "K128", "K138"):
        assert rows[row_id][1].lstrip("* ").startswith("Open (owner, later gates)"), row_id


# -- teeth: planted text must be reported -----------------------------------------

LEVELS = ["111.11", "222.22"]
G3_LINE = "## 2026-11-24 — Gate G3 answered (brief phase 2 closed)"
P4_LINE = "## 2026-11-24 — GSD Phase 4 (brief phase 3) core service"
EVIDENCE_OK = "Evidence: `src/gli/cli.py`."


def _plant(tmp_path, rows: list[str], *, g3: bool = True, heading: str = P4_LINE) -> str:
    (tmp_path / "src" / "gli").mkdir(parents=True, exist_ok=True)
    (tmp_path / "src" / "gli" / "cli.py").write_text("x = 1\n", encoding="utf-8")
    above = "intro\n\n" + (G3_LINE + "\n\n| K112 | a | b |\n\n" if g3 else "")
    table = "| # | Decision | Reason |\n|---|---|---|\n"
    return above + heading + "\n\n" + table + "\n".join(rows) + "\n"


GOOD_113 = f"| K113 | **Record (owner answers, 2026-11-24)** a | {EVIDENCE_OK} |"
GOOD_114 = f"| K114 | **Open (owner, G4):** something | {EVIDENCE_OK} |"


def test_planted_good_rows_pass(tmp_path):
    assert find_row_problems(_plant(tmp_path, [GOOD_113, GOOD_114]), tmp_path, levels=LEVELS) == []


def test_planted_missing_heading_is_reported(tmp_path):
    assert find_row_problems("| K113 | a | b |\n", tmp_path, levels=LEVELS)


def test_planted_repeated_heading_is_reported(tmp_path):
    planted = _plant(tmp_path, [GOOD_113]) + "\n" + P4_LINE + "\n"
    problems = find_row_problems(planted, tmp_path, levels=LEVELS)
    assert any("exactly once" in p for p in problems)


def test_planted_heading_before_the_g3_heading_is_reported(tmp_path):
    problems = find_row_problems(_plant(tmp_path, [GOOD_113], g3=False), tmp_path, levels=LEVELS)
    assert any("after the Gate G3 heading" in p for p in problems)


def test_a_phase5_row_under_its_own_heading_never_reaches_the_phase4_lint(text, repo_root):
    """A row under the Phase 5 heading is out of this lint's scope, whatever it cites."""
    planted = (
        text.rstrip("\n")
        + "\n\n## 2026-11-25 — GSD Phase 5 (brief phase 4) interfaces and packaging\n\n"
        + "| # | Decision | Reason |\n|---|---|---|\n"
        + "| K140 | **Record** x | Evidence `Dockerfile`. |\n"
    )
    assert find_row_problems(planted, repo_root) == []


def test_planted_id_gap_is_reported(tmp_path):
    rows = [GOOD_113, GOOD_114.replace("K114", "K116")]
    problems = find_row_problems(_plant(tmp_path, rows), tmp_path, levels=LEVELS)
    assert any("consecutive" in p for p in problems)


def test_planted_first_row_not_k113_is_reported(tmp_path):
    problems = find_row_problems(_plant(tmp_path, [GOOD_114]), tmp_path, levels=LEVELS)
    assert any("consecutive" in p for p in problems)


def test_planted_two_cell_row_is_reported(tmp_path):
    problems = find_row_problems(_plant(tmp_path, ["| K113 | only two |"]), tmp_path, levels=LEVELS)
    assert any("K113" in p and "cells" in p for p in problems)


def test_planted_empty_cell_is_reported(tmp_path):
    row = f"| K113 |  | {EVIDENCE_OK} |"
    problems = find_row_problems(_plant(tmp_path, [row]), tmp_path, levels=LEVELS)
    assert any("K113" in p and "empty cell" in p for p in problems)


def test_planted_row_without_a_closing_bar_is_reported(tmp_path):
    problems = find_row_problems(_plant(tmp_path, ["| K113 | a | b"]), tmp_path, levels=LEVELS)
    assert any("closing bar" in p for p in problems)


def test_planted_missing_path_is_reported(tmp_path):
    row = "| K113 | a | Evidence: `src/gli/no_such_file.py`. |"
    problems = find_row_problems(_plant(tmp_path, [row]), tmp_path, levels=LEVELS)
    assert any("does not exist" in p for p in problems)


def test_planted_row_without_evidence_is_reported(tmp_path):
    problems = find_row_problems(_plant(tmp_path, ["| K113 | a | no citation here |"]), tmp_path, levels=LEVELS)
    assert any("no evidence path" in p for p in problems)


def test_planted_path_outside_the_listed_roots_is_not_evidence(tmp_path):
    (tmp_path / "scripts").mkdir()
    (tmp_path / "scripts" / "x.py").write_text("x = 1\n", encoding="utf-8")
    problems = find_row_problems(
        _plant(tmp_path, ["| K113 | a | Evidence: `scripts/x.py`. |"]), tmp_path, levels=LEVELS
    )
    assert any("no evidence path" in p for p in problems)


def test_planted_misplaced_open_marker_is_reported(tmp_path):
    row = f"| K114 | Something first, then Open (owner, G4) | {EVIDENCE_OK} |"
    problems = find_row_problems(_plant(tmp_path, [GOOD_113, row]), tmp_path, levels=LEVELS)
    assert any("open marker is not first" in p for p in problems)


def test_planted_owner_item_recorded_as_decided_is_reported(tmp_path):
    row = f"| K114 | **Decided (owner, G4):** x | {EVIDENCE_OK} |"
    problems = find_row_problems(_plant(tmp_path, [GOOD_113, row]), tmp_path, levels=LEVELS)
    assert any("as decided" in p for p in problems)


@pytest.mark.parametrize("word", FORBIDDEN)
def test_planted_forbidden_name_is_reported(tmp_path, word):
    row = f"| K113 | the {word} index | {EVIDENCE_OK} |"
    problems = find_row_problems(_plant(tmp_path, [row]), tmp_path, levels=LEVELS)
    assert any("forbidden dollar-index name" in p for p in problems)


def test_a_forbidden_name_inside_a_url_is_not_reported(tmp_path):
    row = f"| K113 | see https://example.org/{FORBIDDEN[0]}/x | {EVIDENCE_OK} |"
    assert find_row_problems(_plant(tmp_path, [row]), tmp_path, levels=LEVELS) == []


def test_planted_legacy_level_is_reported_by_whole_number_match(tmp_path):
    bad = f"| K113 | level 111.11 here | {EVIDENCE_OK} |"
    assert any("legacy" in p for p in find_row_problems(_plant(tmp_path, [bad]), tmp_path, levels=LEVELS))
    near = f"| K113 | level 1111.115 and 0.111.11 | {EVIDENCE_OK} |"
    assert find_row_problems(_plant(tmp_path, [near]), tmp_path, levels=LEVELS) == []


def test_the_legacy_levels_are_read_from_the_results_file_not_typed_here(repo_root):
    levels = legacy_levels(repo_root)
    assert len(levels) == 2
    source = Path(__file__).read_text(encoding="utf-8")
    assert not any(lv in source for lv in levels)


def _planted_topic_text(tmp_path, *, drop: str | None = None, last: str | None = None) -> str:
    body = " ".join(PHASE4_TOPICS)
    if drop is not None:
        body = body.replace(drop, "")
    closing = last or "**Open (owner, later gates): " + " ".join(LAST_ROW_NAMES) + "**"
    rows = [
        GOOD_113,
        f"| K122 | **Record:** {body} | {EVIDENCE_OK} |",
        f"| K123 | {closing} | {EVIDENCE_OK} |",
    ]
    return _plant(tmp_path, rows)


def test_planted_complete_topics_pass(tmp_path):
    assert find_topic_problems(_planted_topic_text(tmp_path)) == []


@pytest.mark.parametrize("topic", PHASE4_TOPICS)
def test_planted_missing_topic_is_reported(tmp_path, topic):
    problems = find_topic_problems(_planted_topic_text(tmp_path, drop=topic))
    assert any(repr(topic) in p for p in problems)


def test_planted_last_row_without_the_open_marker_or_names_is_reported(tmp_path):
    problems = find_topic_problems(_planted_topic_text(tmp_path, last="**Record:** nothing open"))
    assert any("open marker" in p for p in problems)
    assert any("D-09" in p for p in problems)


def test_planted_decided_owner_row_is_reported_by_the_topic_check(tmp_path):
    rows = [GOOD_113, "| K122 | **Decided (owner, G4):** x | " + EVIDENCE_OK + " |"]
    problems = find_topic_problems(_plant(tmp_path, rows))
    assert any("Decided (owner" in p for p in problems)
