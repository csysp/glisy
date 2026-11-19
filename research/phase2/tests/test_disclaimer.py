"""The disclaimer constant: one file, one sentence, one edit to change what is in force (D-05, D-17).

* ``research/phase2/disclaimer.toml`` holds ``standing``, ``proposed`` and ``in_force`` and nothing else.
* ``proposed`` is computed from the evidence-bar verdict by the pre-registered wording rule: equal to
  ``standing`` when the bar is not met.

The standing sentence is never typed in this file: every test reads it from the disclaimer file.

Research tooling, not the ``gli`` package (K36).
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
import tomllib
from pathlib import Path

import build_validation_doc as bvd
import power_rules
import pytest

ROOT = Path(__file__).resolve().parents[3]
DISCLAIMER = ROOT / "research" / "phase2" / "disclaimer.toml"
RESULTS = ROOT / "research" / "phase2" / "results"


def _table(path: Path = DISCLAIMER) -> dict:
    return tomllib.loads(path.read_text(encoding="utf-8"))["disclaimer"]


def _planted_root(tmp_path: Path, *, bar: dict, in_force: str = "standing") -> Path:
    """A root with the protocol, a disclaimer file and a 02_primary results file holding ``bar``."""
    root = tmp_path / "root"
    (root / "research" / "phase2" / "results").mkdir(parents=True)
    shutil.copy(ROOT / "research" / "phase2" / "protocol.toml", root / "research" / "phase2" / "protocol.toml")
    text = DISCLAIMER.read_text(encoding="utf-8").replace('in_force = "standing"', f'in_force = "{in_force}"')
    (root / "research" / "phase2" / "disclaimer.toml").write_text(text, encoding="utf-8")
    data = json.loads((RESULTS / "02_primary.json").read_text(encoding="utf-8"))
    data["values"]["evidence_bar"]["value"] = bar
    data["values"]["evidence_bar_met"]["value"] = bool(bar["met"])
    (root / "research" / "phase2" / "results" / "02_primary.json").write_text(json.dumps(data), encoding="utf-8")
    return root


def _recorded_bar() -> dict:
    return json.loads((RESULTS / "02_primary.json").read_text(encoding="utf-8"))["values"]["evidence_bar"]["value"]


def test_the_file_parses_to_exactly_three_keys_and_in_force_is_standing():
    table = _table()
    assert sorted(table) == ["in_force", "proposed", "standing"]
    assert table["in_force"] == "standing"
    assert bvd.read_disclaimer()["standing"] == table["standing"]


def test_the_sentence_in_force_is_the_one_the_key_names():
    table = _table()
    assert bvd.in_force_text() == table["standing"]


def test_the_proposed_wording_is_the_rules_output_for_the_recorded_verdict():
    bar = _recorded_bar()
    protocol = tomllib.loads((ROOT / "research" / "phase2" / "protocol.toml").read_text(encoding="utf-8"))
    labels = {t["id"]: t["label"] + (" (stand-in for the S&P 500, not the S&P 500)" if t["stand_in"] else "") for t in protocol["targets"]}
    expected = power_rules.proposed_wording(
        bar,
        standing=_table()["standing"],
        template=protocol["wording"]["template_met"],
        target_labels=labels,
    )
    assert bvd.proposed_from_results() == expected
    assert bar["met"] is False
    assert expected == _table()["standing"], "the bar is not met, so the proposal equals the standing sentence"
    assert _table()["proposed"] == expected, "the committed proposed line is the computed one"


def test_the_builder_rewrites_only_the_proposed_line(tmp_path):
    root = _planted_root(tmp_path, bar=_recorded_bar())
    path = root / "research" / "phase2" / "disclaimer.toml"
    before = path.read_text(encoding="utf-8")
    (root / "research" / "phase2" / "validation_template.md").write_text("x\n", encoding="utf-8")
    (root / "research" / "phase2" / "sources_and_modifications.md").write_text("s\n", encoding="utf-8")
    assert bvd.main([], root=root) == 0
    assert path.read_text(encoding="utf-8") == before, "the bar is not met, so the file is unchanged"


def test_a_malformed_disclaimer_file_is_rejected(tmp_path):
    root = tmp_path / "root"
    (root / "research" / "phase2").mkdir(parents=True)
    path = root / "research" / "phase2" / "disclaimer.toml"
    path.write_text('[disclaimer]\nstanding = "a"\nproposed = "b"\n', encoding="utf-8")
    with pytest.raises(ValueError, match="exactly the keys"):
        bvd.read_disclaimer(root)
    path.write_text('[disclaimer]\nstanding = "a"\nproposed = "b"\nin_force = "other"\n', encoding="utf-8")
    with pytest.raises(ValueError, match="in_force must be"):
        bvd.in_force_text(root)


# -- the five pins (D-17), the planted wording branches and the check mode ---------------

BRIEF = ROOT / "BUILD_BRIEF.md"
DOC = ROOT / "docs" / "VALIDATION.md"
SUFFIXES = (".py", ".toml", ".json", ".csv", ".txt")
SCANNED_ROOTS = ("research", "tests", "methodology")
FILE_MARKER = "<!-- file:research/phase2/disclaimer.toml -->"
CAPTION_STAND_IN = "stand-in"

_PASSING = {
    "cell_id": "P|french_us|h3|l0|level",
    "target": "french_us",
    "h": 3,
    "lag": 0,
    "predictor": "level",
    "r": -0.31,
    "oos_r": -0.22,
    "oos_p": 0.004,
}
_MET_BAR = {
    "family": "P",
    "survivors": ["P|french_us|h3|l0|level"],
    "kept_sign": {"P|french_us|h3|l0|level": True},
    "oos_p": {"P|french_us|h3|l0|level": 0.004},
    "threshold": 0.05,
    "passing": [_PASSING],
    "met": True,
}


def _d12_sentence() -> str:
    """The D12 clause of BUILD_BRIEF.md as one sentence: capital first letter, full stop."""
    match = re.search(r"Every response carries the line that (the index has not been shown to forecast returns),", BRIEF.read_text(encoding="utf-8"))
    assert match, "the D12 clause is not in BUILD_BRIEF.md"
    clause = match.group(1)
    return clause[0].upper() + clause[1:] + "."


def _tracked_text_files() -> list[str]:
    out = subprocess.run(
        ["git", "ls-files", "--", *SCANNED_ROOTS], cwd=ROOT, capture_output=True, text=True, check=True
    ).stdout
    return [line for line in out.splitlines() if line.endswith(SUFFIXES)]


def _full_root(tmp_path: Path) -> Path:
    """A root with everything the builder reads, copied from the repository."""
    root = tmp_path / "full"
    for rel in (
        "research/phase2/protocol.toml",
        "research/phase2/protocol.toml.sha256",
        "research/phase2/disclaimer.toml",
        "research/phase2/validation_template.md",
        "research/phase2/sources_and_modifications.md",
        "research/phase2/inputs/returns_freeze.json",
        "methodology/gli-v1.0.toml",
        "methodology/gli-v1.0.toml.sha256",
        "docs/VALIDATION.md",
        *(f"research/phase2/results/{nb}.json" for nb in bvd.NOTEBOOKS),
    ):
        target = root / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(ROOT / rel, target)
    return root


def _minimal_template(root: Path) -> None:
    (root / "research" / "phase2" / "validation_template.md").write_text("{{disclaimer:proposed}}\n", encoding="utf-8")
    (root / "research" / "phase2" / "sources_and_modifications.md").write_text("s\n", encoding="utf-8")


def _lines(path: Path) -> dict[str, str]:
    return {line.split(" = ", 1)[0]: line for line in path.read_text(encoding="utf-8").splitlines() if " = " in line}


# (a) the standing sentence is D12 and D-17, byte for byte
def test_a_the_standing_sentence_is_the_d12_clause_as_one_sentence():
    standing = _table()["standing"]
    assert standing == _d12_sentence()
    assert standing[0].isupper() and standing.endswith(".") and standing.count(".") == 1
    context = ROOT / ".planning" / "phases" / "03-validation-brief-phase-2" / "03-CONTEXT.md"
    if context.is_file():
        assert f'**"{standing}"**' in context.read_text(encoding="utf-8"), "D-17 names this sentence"


# (b) in_force names standing or proposed, and one edit changes what is in force
def test_b_in_force_names_a_sentence_and_one_edit_changes_the_wording(tmp_path):
    table = _table()
    assert table["in_force"] in ("standing", "proposed")
    assert bvd.in_force_text() == table[table["in_force"]]
    root = _planted_root(tmp_path, bar=_MET_BAR)
    (root / "research" / "phase2" / "validation_template.md").write_text("x\n", encoding="utf-8")
    (root / "research" / "phase2" / "sources_and_modifications.md").write_text("s\n", encoding="utf-8")
    assert bvd.main([], root=root) == 0
    path = root / "research" / "phase2" / "disclaimer.toml"
    standing_text = bvd.in_force_text(root)
    assert standing_text == bvd.read_disclaimer(root)["standing"]
    edited = path.read_text(encoding="utf-8").replace('in_force = "standing"', 'in_force = "proposed"')
    assert edited != path.read_text(encoding="utf-8"), "exactly one edit"
    path.write_text(edited, encoding="utf-8")
    proposed_text = bvd.in_force_text(root)
    assert proposed_text == bvd.read_disclaimer(root)["proposed"] != standing_text


# (c) the sentence lives in exactly one source file
def _holders(base: Path, rels: list[str], sentence: bytes) -> list[str]:
    return [rel for rel in rels if (base / rel).is_file() and sentence in (base / rel).read_bytes()]


def test_c_the_standing_sentence_is_in_exactly_one_tracked_source_file():
    sentence = _table()["standing"].encode("utf-8")
    assert _holders(ROOT, _tracked_text_files(), sentence) == ["research/phase2/disclaimer.toml"]


def test_c_the_holder_scan_has_teeth(tmp_path):
    sentence = _table()["standing"].encode("utf-8")
    (tmp_path / "a.toml").write_bytes(b"x = " + sentence)
    (tmp_path / "b.py").write_bytes(b"# " + sentence + b"\n")
    (tmp_path / "c.json").write_bytes(b"{}")
    assert _holders(tmp_path, ["a.toml", "b.py", "c.json", "missing.txt"], sentence) == ["a.toml", "b.py"]


# (d) the document quotes all three, each with the file marker
def test_d_the_document_quotes_standing_proposed_and_in_force_with_the_file_marker():
    text = DOC.read_text(encoding="utf-8")
    table = _table()
    for sentence in (table["standing"], table["proposed"], bvd.in_force_text()):
        assert f"{sentence}{FILE_MARKER}" in text
    section = text.split("## Proposed disclaimer wording", 1)[1].split("\n## ", 1)[0]
    assert section.count(FILE_MARKER) >= 3


# (e) both branches of the wording rule on planted results
def test_e_not_met_leaves_the_proposal_equal_to_the_standing_sentence(tmp_path):
    root = _planted_root(tmp_path, bar=_recorded_bar())
    _minimal_template(root)
    path = root / "research" / "phase2" / "disclaimer.toml"
    before = _lines(path)
    assert bvd.proposed_from_results(root) == bvd.read_disclaimer(root)["standing"]
    assert bvd.main([], root=root) == 0
    after = _lines(path)
    assert after == before, "nothing changes when the bar is not met"


def test_e_met_gives_the_filled_template_and_the_rewrite_touches_only_the_proposed_line(tmp_path):
    root = _planted_root(tmp_path, bar=_MET_BAR)
    _minimal_template(root)
    path = root / "research" / "phase2" / "disclaimer.toml"
    before_bytes = path.read_bytes()
    before = _lines(path)
    standing = bvd.read_disclaimer(root)["standing"]
    proposed = bvd.proposed_from_results(root)
    assert proposed != standing
    assert "lower" in proposed and "3-month" in proposed
    assert "French US" in proposed and CAPTION_STAND_IN in proposed
    assert power_rules.BANNED_PHRASE not in proposed.lower()
    assert bvd.main([], root=root) == 0
    after = _lines(path)
    assert after["standing"] == before["standing"] and after["in_force"] == before["in_force"]
    assert after["proposed"] != before["proposed"]
    assert bvd.read_disclaimer(root)["proposed"] == proposed
    rendered = (root / "docs" / "VALIDATION.md").read_text(encoding="utf-8")
    assert rendered.startswith(proposed + FILE_MARKER)
    # the rewrite is idempotent
    after_bytes = path.read_bytes()
    assert after_bytes != before_bytes
    assert bvd.main([], root=root) == 0
    assert path.read_bytes() == after_bytes
    assert (root / "docs" / "VALIDATION.md").read_text(encoding="utf-8") == rendered


def test_a_positive_sign_gives_higher(tmp_path):
    bar = json.loads(json.dumps(_MET_BAR))
    bar["passing"][0]["r"] = 0.31
    root = _planted_root(tmp_path, bar=bar)
    assert "higher" in bvd.proposed_from_results(root)


def test_a_verdict_and_a_recorded_flag_that_disagree_are_rejected(tmp_path):
    root = _planted_root(tmp_path, bar=_MET_BAR)
    path = root / "research" / "phase2" / "results" / "02_primary.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    data["values"]["evidence_bar_met"]["value"] = False
    path.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(ValueError, match="disagree"):
        bvd.proposed_from_results(root)


def test_the_toml_string_escaping_round_trips():
    for text in ('plain', 'with "quotes"', "back\\slash", "tab\there"):
        assert tomllib.loads(f"x = {bvd._toml_string(text)}")["x"] == text


# the check mode
def test_check_exits_zero_on_the_committed_files():
    assert bvd.main(["--check"]) == 0


def test_check_exits_one_naming_the_document_when_a_planted_copy_differs(tmp_path, capsys):
    root = _full_root(tmp_path)
    assert bvd.main(["--check"], root=root) == 0
    doc = root / "docs" / "VALIDATION.md"
    doc.write_text(doc.read_text(encoding="utf-8") + "an edit by hand\n", encoding="utf-8")
    assert bvd.main(["--check"], root=root) == 1
    err = capsys.readouterr().err
    assert "docs/VALIDATION.md" in err and "research/phase2/disclaimer.toml" not in err


def test_check_names_the_disclaimer_file_when_its_proposed_line_is_stale(tmp_path, capsys):
    root = _full_root(tmp_path)
    path = root / "research" / "phase2" / "disclaimer.toml"
    table = bvd.read_disclaimer(root)
    path.write_text(
        path.read_text(encoding="utf-8").replace(f'proposed = "{table["proposed"]}"', 'proposed = "an older sentence"'),
        encoding="utf-8",
    )
    assert bvd.main(["--check"], root=root) == 1
    assert "research/phase2/disclaimer.toml" in capsys.readouterr().err


def test_the_command_line_rejects_unknown_arguments(capsys):
    assert bvd.main(["--write-everything"]) == 2
    assert "usage" in capsys.readouterr().err


def test_running_the_script_with_check_exits_zero():
    result = subprocess.run(
        [sys.executable, "-I", str(ROOT / "research" / "phase2" / "build_validation_doc.py"), "--check"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr
