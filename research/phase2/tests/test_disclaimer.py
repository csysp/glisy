"""The disclaimer constant: one file, one sentence, one edit to change what is in force (D-05, D-17).

* ``research/phase2/disclaimer.toml`` holds ``standing``, ``proposed`` and ``in_force`` and nothing else.
* ``proposed`` is computed from the evidence-bar verdict by the pre-registered wording rule: equal to
  ``standing`` when the bar is not met.

The standing sentence is never typed in this file: every test reads it from the disclaimer file.

Research tooling, not the ``gli`` package (K36).
"""

from __future__ import annotations

import json
import shutil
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
