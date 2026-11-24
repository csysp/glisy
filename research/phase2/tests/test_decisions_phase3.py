"""Doc-lint for the Phase 3 (brief phase 2) validation section of docs/DECISIONS.md (plan 03-02).

The text above the new heading (every row K1 to K69) is frozen: its SHA-256 is pinned here.
The rows below the heading continue the numbering from K70 without gaps, have exactly three
cells, and each Reason cell cites evidence that exists: a path under ``research/phase2/``,
``research/phase1/``, ``research/phase0/``, ``tests/fixtures_returns/``, ``tests/golden/`` or
``methodology/``, or ``docs/VALIDATION.md § <heading>`` naming a heading of that file (accepted
only once the file exists). Items that belong to the owner are recorded as "Open (owner, G3)" at
the start of the Decision cell and never as decided.

The Phase 1 and Phase 2 lints (``research/phase0/tests/test_decisions_md.py`` and
``research/phase1/tests/test_decisions_phase2.py``) stop at this section's heading, so each lint
keeps exactly its own scope and Phase 3 rows are not forced to cite Phase 1 or Phase 2 evidence.
This lint in turn stops at the Phase 4 heading; Phase 4 rows are linted by
``tests/service/test_svc_decisions.py``.

The two trademarked dollar-index names are built from halves so this file does not contain either
one (D8); the two legacy dollar-index levels are read from the Phase 2 diagnostics results and never
typed here. Research tooling, not the ``gli`` package (K36).
"""

from __future__ import annotations

import hashlib
import json
import re
import subprocess
from pathlib import Path

import pytest

HEADING = re.compile(
    r"^## \d{4}-\d{2}-\d{2} — GSD Phase 3 \(brief phase 2\) validation$", re.MULTILINE
)
PHASE2_HEADING = re.compile(
    r"^## \d{4}-\d{2}-\d{2} — GSD Phase 2 \(brief phase 1\) results$", re.MULTILINE
)
NEXT_SECTION = re.compile(r"^## \d{4}-\d{2}-\d{2} — GSD Phase 4 \(brief phase 3\)", re.MULTILINE)
ROW = re.compile(r"^\| (K\d+) \| ")
EVIDENCE_PATH = re.compile(
    r"(?:research/phase2|research/phase1|research/phase0|tests/fixtures_returns|tests/golden|methodology)"
    r"/[A-Za-z0-9_./-]+"
)
VALIDATION_DOC = "docs/VALIDATION.md"
VALIDATION_CITE = "docs/VALIDATION.md § "
OPEN_MARKER = "Open (owner, G3)"
FORBIDDEN = ("DX" + "Y", "US" + "DX")
DIAGNOSTICS_RESULT = "research/phase1/results/03_diagnostics.json"

# SHA-256 of docs/DECISIONS.md as committed at the start of plan 03-02: the whole file, ending
# after row K69 (a single trailing newline).
ABOVE_HEADING_SHA256 = (
    "d56c3f3b6947c41caf8012a254dad32ffaa25410c017a1a892c00e9a3a598b55"
)

FIRST_NEW_ROW = 70


# -- helpers ----------------------------------------------------------------------


def _split(text: str):
    """Text above the Phase 3 heading and the block below it, cut at the Phase 4 heading.

    ``None`` when the Phase 3 heading is missing or repeated. Rows of later phases are linted by
    their own phase's lint.
    """
    matches = HEADING.findall(text)
    if len(matches) != 1:
        return None
    match = HEADING.search(text)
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


def validation_headings(repo_root: Path) -> list[str]:
    path = repo_root / VALIDATION_DOC
    if not path.is_file():
        return []
    return re.findall(r"^#{2,3} (.+)$", path.read_text(encoding="utf-8"), re.MULTILINE)


def find_row_problems(text: str, repo_root: Path, *, levels: list[str] | None = None) -> list[str]:
    """Every finding about the rows under the Phase 3 heading; an empty list means the rows pass."""
    parts = _split(text)
    if parts is None:
        return ["the heading '## <date> — GSD Phase 3 (brief phase 2) validation' must appear exactly once"]
    block = parts[1]
    rows = _rows(block)
    problems: list[str] = []
    if not rows:
        problems.append("no rows under the Phase 3 heading")
    ids = [_number(row_id) for row_id, _ in rows]
    if ids != list(range(FIRST_NEW_ROW, FIRST_NEW_ROW + len(ids))):
        problems.append(f"ids not consecutive from K{FIRST_NEW_ROW}: {ids}")
    headings = validation_headings(repo_root)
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
        # evidence: a docs/VALIDATION.md heading that exists, or paths that exist
        cites = [reason[m.end() :] for m in re.finditer(re.escape(VALIDATION_CITE), reason)]
        for tail in cites:
            if not any(tail.startswith(h) for h in headings):
                problems.append(f"{row_id} cites a {VALIDATION_DOC} section that does not exist: {tail[:40]!r}")
        paths = [p.rstrip(".,;:)") for p in EVIDENCE_PATH.findall(reason)]
        if not (cites or paths):
            problems.append(f"{row_id} cites neither a {VALIDATION_DOC} section nor an evidence path")
        for path in paths:
            if not (repo_root / path).exists():
                problems.append(f"{row_id} cites a path that does not exist: {path}")
        # owner items
        if OPEN_MARKER in decision and not decision.lstrip("* ").startswith(OPEN_MARKER):
            problems.append(f"{row_id}: the open marker is not first")
        for stale in ("Open (owner, G1)", "Open (owner, G2)"):
            if stale in decision:
                problems.append(f"{row_id} uses the marker {stale!r} reserved for an earlier gate")
        # naming (D8) and the legacy levels
        lowered = re.sub(r"https?://\S+", "", " ".join(cells)).lower()
        for word in FORBIDDEN:
            if word.lower() in lowered:
                problems.append(f"{row_id} contains a forbidden dollar-index name")
        joined = " ".join(cells)
        for lv, pattern in level_patterns:
            if pattern.search(joined):
                problems.append(f"{row_id} contains a legacy dollar-index level")
                break
    return problems


# -- the real file ----------------------------------------------------------------


@pytest.fixture(scope="module")
def text(repo_root) -> str:
    return (repo_root / "docs" / "DECISIONS.md").read_text(encoding="utf-8")


def test_heading_appears_once_after_k69(text):
    parts = _split(text)
    assert parts is not None, "the Phase 3 heading must appear exactly once"
    above, _ = parts
    assert PHASE2_HEADING.search(above), "the Phase 2 heading must stay above the Phase 3 heading"
    ids_above = [_number(row_id) for row_id, _ in _rows(above)]
    assert ids_above and max(ids_above) == 69, "the last row above the new heading must be K69"
    assert "| K69 |" in above


def test_text_above_the_heading_is_byte_identical(text):
    above, _ = _split(text)
    block = above.rstrip("\n") + "\n"
    assert hashlib.sha256(block.encode("utf-8")).hexdigest() == ABOVE_HEADING_SHA256, (
        "rows K1 to K69 or the text above the Phase 3 heading were edited"
    )


def test_the_real_rows_pass_every_row_check(text, repo_root):
    assert find_row_problems(text, repo_root) == []


def test_k70_records_the_guard_change(text):
    rows = dict(_rows(_split(text)[1]))
    assert "K70" in rows and rows["K70"] is not None
    decision, reason = rows["K70"][1], rows["K70"][2]
    assert decision.startswith("**Guard change (D-12)")
    for needle in (
        "test_guards_phase3.py",
        "scrub_check.py",
        "test_lock_diff.py",
        "tests/fixtures_returns",
        "CBBTCUSD",
    ):
        assert needle in decision, f"K70 decision does not name {needle!r}"
    assert OPEN_MARKER not in decision
    for path in (
        "research/phase2/tests/test_guards_phase3.py",
        "research/phase0/scrub_check.py",
        "research/phase1/tests/test_lock_diff.py",
        "research/phase2/tests/test_decisions_phase3.py",
    ):
        assert path in reason, f"K70 reason does not cite {path}"


def _git(repo_root: Path, *args: str) -> str:
    done = subprocess.run(
        ["git", *args], cwd=repo_root, capture_output=True, text=True, check=True
    )
    return done.stdout.strip()


def test_k71_records_the_protocol_hash_and_order(text, repo_root):
    rows = dict(_rows(_split(text)[1]))
    assert "K71" in rows and rows["K71"] is not None
    decision, reason = rows["K71"][1], rows["K71"][2]
    assert decision.startswith("**Record: the validation protocol was pre-registered")
    # the digest is read from the stored file, never typed here
    digest = (repo_root / "research/phase2/protocol.toml.sha256").read_text(encoding="utf-8").split()[0]
    assert re.fullmatch(r"[0-9a-f]{64}", digest)
    assert digest in decision, "K71 does not quote the digest stored in protocol.toml.sha256"
    assert hashlib.sha256((repo_root / "research/phase2/protocol.toml").read_bytes()).hexdigest() == digest
    # the commit that added the protocol, as git records it
    added = _git(repo_root, "log", "--diff-filter=A", "--format=%H", "--", "research/phase2/protocol.toml")
    assert re.fullmatch(r"[0-9a-f]{40}", added.splitlines()[-1])
    assert added.splitlines()[-1] in decision, "K71 does not quote the commit that added the protocol"
    for needle in ("test_protocol_order.py", "D-10", "[engine]"):
        assert needle in decision, f"K71 decision does not name {needle!r}"
    assert OPEN_MARKER not in decision
    for path in ("research/phase2/protocol.toml", "research/phase2/tests/test_protocol_order.py"):
        assert path in reason, f"K71 reason does not cite {path}"


TOPICS = (
    "protocol.toml",
    "returns_freeze.json",
    "D-01",
    "D-16",
    "D-17",
    "D-18",
    "Preliminary date",
    "CBBTCUSD",
    "Coin Metrics",
    "stand-in",
    "evidence bar",
    "not determined",
)
DEVIATION_WORDS = ("03-02", "lint", "pinned", "pairs", "tolerance")
LAST_ROW_ITEMS = ("K24", "K27", "K30", "K33", "K56", "K35")


def _phase3_rows(text: str) -> list[tuple[str, list[str]]]:
    rows = _rows(_split(text)[1])
    assert all(cells is not None for _, cells in rows)
    return rows


def _row_text(rows, row_id: str) -> str:
    return " ".join(dict(rows)[row_id])


def test_rows_cover_the_required_topics(text):
    block = " ".join(" ".join(cells) for _, cells in _phase3_rows(text))
    for topic in TOPICS:
        assert topic in block, f"no Phase 3 row mentions {topic!r}"


def test_the_recorded_french_footer_is_quoted_from_the_evidence(text, repo_root):
    facts = [
        json.loads(line)
        for line in (repo_root / "research/phase2/evidence/french.jsonl").read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    footer = [f for f in facts if f.get("name") == "french_footer"]
    assert len(footer) == 1
    block = " ".join(" ".join(cells) for _, cells in _phase3_rows(text))
    assert footer[0]["value_as_published"] in block
    assert footer[0]["rendered_without_script"] in block


def test_the_freeze_row_quotes_the_manifest_hashes(text, repo_root):
    manifest = json.loads((repo_root / "research/phase2/inputs/returns_freeze.json").read_text(encoding="utf-8"))
    rows = _phase3_rows(text)
    freeze_rows = [row_id for row_id, cells in rows if "returns_freeze.json" in cells[1] and manifest["download_date"] in cells[1]]
    assert freeze_rows, "no row records the download date of the freeze"
    decision = _row_text(rows, freeze_rows[0])
    for entry in manifest["files"]:
        assert entry["sha256"] in decision, f"the freeze row does not quote the hash of {entry['target']}"
    assert manifest["end_month"] in decision
    assert manifest["monthly_csv_sha256"] in decision
    assert hashlib.sha256((repo_root / "research/phase2/inputs/returns_freeze.json").read_bytes()).hexdigest() in decision


def test_owner_answers_are_records_and_open_items_are_marked(text):
    rows = _phase3_rows(text)
    by_marker = {
        row_id: cells[1] for row_id, cells in rows if cells[1].startswith("**Record (owner answers, 2026-11-18)")
    }
    for needle in ("D-01", "D-02", "D-03", "D-04", "D-05"):
        assert any(needle in decision for decision in by_marker.values()), f"no owner-answer record names {needle}"
    for needle in ("D-16", "D-17", "D-18"):
        assert any(needle in decision for decision in by_marker.values()), f"no owner-answer record names {needle}"
    assert any(
        cells[1].lstrip("* ").startswith(OPEN_MARKER) and "evidence bar" in cells[1].lower() for _, cells in rows
    ), "the evidence-bar verdict row must be an open owner item"


def test_there_are_enough_deviation_rows_covering_the_planned_topics(text):
    rows = _phase3_rows(text)
    deviations = [(row_id, cells) for row_id, cells in rows if cells[1].startswith("**Deviation")]
    assert len(deviations) >= 5
    joined = " ".join(" ".join(cells) for _, cells in deviations)
    for word in DEVIATION_WORDS:
        assert word in joined, f"no Deviation row covers {word!r}"


def decided_rows(rows) -> list[str]:
    """Row ids whose Decision cell starts with 'Decided' (none may before the owner answers G3)."""
    return [row_id for row_id, cells in rows if cells[1].lstrip("* ").startswith("Decided")]


def test_no_phase3_row_starts_with_decided(text):
    assert decided_rows(_phase3_rows(text)) == []


def test_planted_decided_row_is_reported(tmp_path):
    rows = _rows(_split(_plant(tmp_path, [GOOD_70, "| K71 | **Decided (owner, G3):** x | Evidence `research/phase2/protocol.toml`. |"]))[1])
    assert decided_rows(rows) == ["K71"]


def test_the_last_row_lists_the_owner_items_still_open(text):
    """K99 was the last row of the 2026-11-19 section and keeps its check; the last row overall (K111, the
    2026-11-23 amendment) lists what is still open after the owner's answers of that day."""
    rows = _phase3_rows(text)
    k99 = dict(rows)["K99"]
    assert k99[1].lstrip("* ").startswith(OPEN_MARKER)
    for item in LAST_ROW_ITEMS:
        assert item in k99[1], f"K99 does not name {item}"
    # K112 (2026-11-24) records the G3 answer under its own heading; K111 stays the last open-items row.
    last_id, cells = [(i, c) for i, c in rows if i != "K112"][-1]
    assert cells[1].lstrip("* ").startswith(OPEN_MARKER), f"the last row {last_id} must start with {OPEN_MARKER!r}"
    for item in LAST_ROW_ITEMS_2026_11_23:
        assert item in cells[1], f"the last row does not name {item}"


# -- the 2026-11-23 amendment (protocol version 2, Bitcoin removed by the owner) ---------------------------

AMENDMENT_HEADING = re.compile(
    r"^## 2026-11-23 — GSD Phase 3 \(brief phase 2\) amendment: protocol version 2$", re.MULTILINE
)
# SHA-256 of docs/DECISIONS.md as it stood before the amendment rows: the whole file ending after row K99.
THROUGH_K99_SHA256 = "3dba0854b833d04a6e42b000df18f0c1d43bd62997126e3c0f3197ff0d456725"
LAST_ROW_ITEMS_2026_11_23 = ("PBOC", "2011 to 2014", "ECB equity-index", "akshare", "China M2", "deployment host", "K29")
V2_FREEZE = "research/phase2/v2/inputs/returns_freeze.json"


def test_k1_to_k99_are_byte_identical_and_the_amendment_follows(text):
    matches = AMENDMENT_HEADING.findall(text)
    assert len(matches) == 1, "the amendment heading must appear exactly once"
    above = text[: AMENDMENT_HEADING.search(text).start()]
    assert hashlib.sha256((above.rstrip("\n") + "\n").encode("utf-8")).hexdigest() == THROUGH_K99_SHA256, (
        "rows K1 to K99 or the text above the amendment heading were edited"
    )
    below = text[AMENDMENT_HEADING.search(text).end() :]
    ids = [_number(row_id) for row_id, _ in _rows(below)]
    assert ids and ids[0] == 100, "the amendment rows start at K100"


def test_the_amendment_records_the_owner_answers_of_2026_11_23(text):
    rows = _phase3_rows(text)
    records = [cells[1] for _, cells in rows if cells[1].startswith("**Record (owner answers, 2026-11-23)")]
    assert len(records) == 1
    for needle in ("Bitcoin", "Protocol v2 + re-run", "oos_alpha", "K24", "httpx2", "BIS x10", "fair-use", "K27", "K30", "K35", "band"):
        assert needle in records[0], needle


def test_the_v2_protocol_row_quotes_the_v2_digest_and_its_commit(text, repo_root):
    digest = (repo_root / "research/phase2/v2/protocol.toml.sha256").read_text(encoding="utf-8").split()[0]
    added = _git(repo_root, "log", "--diff-filter=A", "--format=%H", "--", "research/phase2/v2/protocol.toml")
    first = added.splitlines()[-1]
    rows = [cells[1] for _, cells in _phase3_rows(text) if digest in cells[1]]
    assert rows and first in rows[0], "no row quotes the v2 protocol digest with the commit that added it"
    assert "test_protocol_order.py" in rows[0] and "amendment" in rows[0]


def test_the_v2_freeze_row_quotes_the_v2_manifest_hashes(text, repo_root):
    manifest = json.loads((repo_root / V2_FREEZE).read_text(encoding="utf-8"))
    digest = hashlib.sha256((repo_root / V2_FREEZE).read_bytes()).hexdigest()
    rows = [cells[1] for _, cells in _phase3_rows(text) if digest in cells[1]]
    assert rows, "no row quotes the SHA-256 of the v2 freeze manifest"
    for entry in manifest["files"]:
        assert entry["sha256"] in rows[0], entry["target"]
    assert manifest["monthly_csv_sha256"] in rows[0] and manifest["end_month"] in rows[0]


def test_items_closed_by_removing_bitcoin_are_recorded_as_such(text):
    rows = _phase3_rows(text)
    closed = [cells[1] for _, cells in rows if "closed by removing Bitcoin" in cells[1]]
    assert closed and "not by a decision on their merits" in closed[0]
    for needle in ("Coin Metrics", "CBBTCUSD"):
        assert needle in closed[0]


# -- teeth: planted text must be reported -------------------------------------------

LEVELS = ["111.11", "222.22"]


def _plant(tmp_path, rows: list[str], *, validation: str | None = None) -> str:
    (tmp_path / "research" / "phase2").mkdir(parents=True, exist_ok=True)
    (tmp_path / "research" / "phase2" / "protocol.toml").write_text("x = 1\n", encoding="utf-8")
    if validation is not None:
        (tmp_path / "docs").mkdir(exist_ok=True)
        (tmp_path / VALIDATION_DOC).write_text(validation, encoding="utf-8")
    header = "## 2026-11-19 — GSD Phase 3 (brief phase 2) validation\n\n| # | Decision | Reason |\n|---|---|---|\n"
    return "intro\n\n" + header + "\n".join(rows) + "\n"


GOOD_70 = "| K70 | **Guard change (D-12)** a | Evidence `research/phase2/protocol.toml`. |"
GOOD_71 = "| K71 | **Open (owner, G3)** something | Evidence `research/phase2/protocol.toml`. |"


def test_planted_good_rows_pass(tmp_path):
    assert find_row_problems(_plant(tmp_path, [GOOD_70, GOOD_71]), tmp_path, levels=LEVELS) == []


def test_rows_under_the_phase4_heading_are_not_read_by_this_lint(tmp_path):
    """A row K113 citing src/gli sits under the Phase 4 heading and must not reach find_row_problems."""
    planted = (
        _plant(tmp_path, [GOOD_70, GOOD_71])
        + "\n## 2026-11-24 — GSD Phase 4 (brief phase 3) core service\n\n"
        + "| # | Decision | Reason |\n|---|---|---|\n"
        + "| K113 | **Record** x | Evidence `src/gli/cli.py`. |\n"
    )
    assert [row_id for row_id, _ in _rows(_split(planted)[1])] == ["K70", "K71"]
    assert find_row_problems(planted, tmp_path, levels=LEVELS) == []


def test_planted_missing_heading_is_reported(tmp_path):
    assert find_row_problems("| K70 | a | b |\n", tmp_path, levels=LEVELS)


def test_planted_id_gap_is_reported(tmp_path):
    rows = [GOOD_70, GOOD_71.replace("K71", "K73")]
    problems = find_row_problems(_plant(tmp_path, rows), tmp_path, levels=LEVELS)
    assert any("consecutive" in p for p in problems)


def test_planted_first_row_not_k70_is_reported(tmp_path):
    problems = find_row_problems(_plant(tmp_path, [GOOD_71]), tmp_path, levels=LEVELS)
    assert any("consecutive" in p for p in problems)


def test_planted_two_cell_row_is_reported(tmp_path):
    problems = find_row_problems(_plant(tmp_path, ["| K70 | only two |"]), tmp_path, levels=LEVELS)
    assert any("K70" in p and "cells" in p for p in problems)


def test_planted_row_without_a_closing_bar_is_reported(tmp_path):
    problems = find_row_problems(_plant(tmp_path, ["| K70 | a | b"]), tmp_path, levels=LEVELS)
    assert any("closing bar" in p for p in problems)


def test_planted_missing_path_is_reported(tmp_path):
    row = "| K70 | a | Evidence `research/phase2/no_such_file.py`. |"
    problems = find_row_problems(_plant(tmp_path, [row]), tmp_path, levels=LEVELS)
    assert any("does not exist" in p for p in problems)


def test_planted_row_without_evidence_is_reported(tmp_path):
    problems = find_row_problems(_plant(tmp_path, ["| K70 | a | no citation here |"]), tmp_path, levels=LEVELS)
    assert any("cites neither" in p for p in problems)


def test_a_validation_citation_needs_an_existing_heading(tmp_path):
    row = "| K70 | a | See docs/VALIDATION.md § Results by target. |"
    absent = find_row_problems(_plant(tmp_path, [row]), tmp_path, levels=LEVELS)
    assert any("does not exist" in p for p in absent)
    present = find_row_problems(_plant(tmp_path, [row], validation="## Results by target\n"), tmp_path, levels=LEVELS)
    assert present == []


def test_planted_misplaced_open_marker_is_reported(tmp_path):
    row = "| K71 | Something first, then Open (owner, G3) | Evidence `research/phase2/protocol.toml`. |"
    problems = find_row_problems(_plant(tmp_path, [GOOD_70, row]), tmp_path, levels=LEVELS)
    assert any("open marker is not first" in p for p in problems)


@pytest.mark.parametrize("stale", ["Open (owner, G1)", "Open (owner, G2)"])
def test_planted_earlier_gate_marker_is_reported(tmp_path, stale):
    row = f"| K71 | **{stale}** x | Evidence `research/phase2/protocol.toml`. |"
    problems = find_row_problems(_plant(tmp_path, [GOOD_70, row]), tmp_path, levels=LEVELS)
    assert any("reserved for an earlier gate" in p for p in problems)


@pytest.mark.parametrize("word", FORBIDDEN)
def test_planted_forbidden_name_is_reported(tmp_path, word):
    row = f"| K70 | the {word} index | Evidence `research/phase2/protocol.toml`. |"
    problems = find_row_problems(_plant(tmp_path, [row]), tmp_path, levels=LEVELS)
    assert any("forbidden dollar-index name" in p for p in problems)


def test_planted_legacy_level_is_reported_by_whole_number_match(tmp_path):
    bad = "| K70 | level 111.11 here | Evidence `research/phase2/protocol.toml`. |"
    assert any("legacy" in p for p in find_row_problems(_plant(tmp_path, [bad]), tmp_path, levels=LEVELS))
    near = "| K70 | level 1111.115 and 0.111.11 | Evidence `research/phase2/protocol.toml`. |"
    assert find_row_problems(_plant(tmp_path, [near]), tmp_path, levels=LEVELS) == []


def test_the_legacy_levels_are_read_from_the_results_file_not_typed_here(repo_root):
    levels = legacy_levels(repo_root)
    assert len(levels) == 2
    source = Path(__file__).read_text(encoding="utf-8")
    assert not any(lv in source for lv in levels)
