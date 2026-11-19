"""The owner's G3 document is generated from the results files and says only what was run (D-09, SC1, SC3).

* ``render()`` replaces every template field; an unknown notebook, key, view, protocol key or
  disclaimer key raises ``ValueError`` that names the field; each value is followed by a marker naming
  the cell recorded in the results file (or the file it came from).
* The evidence-bar section states the verdict from ``evidence_bar_met`` with its survivors and its
  threshold; planted results flip the verdict to prove both branches.
* ``docs/VALIDATION.md`` equals ``render()`` byte for byte.

Research tooling, not the ``gli`` package (K36).
"""

from __future__ import annotations

import json
import re
import shutil
from pathlib import Path

import build_validation_doc as bvd
import pytest

ROOT = Path(__file__).resolve().parents[3]
DOC = ROOT / "docs" / "VALIDATION.md"
RESULTS = ROOT / "research" / "phase2" / "results"


def _write_template(tmp_path: Path, text: str) -> Path:
    path = tmp_path / "t.md"
    path.write_text(text, encoding="utf-8")
    return path


def _planted_root(tmp_path: Path, *, bar: dict | None = None, notebooks=("02_primary",)) -> Path:
    """A root with copies of the protocol, the disclaimer and some results; ``bar`` replaces the recorded verdict."""
    root = tmp_path / "root"
    (root / "research" / "phase2" / "results").mkdir(parents=True)
    for rel in ("research/phase2/protocol.toml", "research/phase2/disclaimer.toml"):
        shutil.copy(ROOT / rel, root / rel)
    for nb in notebooks:
        shutil.copy(RESULTS / f"{nb}.json", root / "research" / "phase2" / "results" / f"{nb}.json")
    if bar is not None:
        path = root / "research" / "phase2" / "results" / "02_primary.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        data["values"]["evidence_bar"]["value"] = bar
        data["values"]["evidence_bar_met"]["value"] = bool(bar["met"])
        path.write_text(json.dumps(data), encoding="utf-8")
    return root


def test_render_leaves_no_template_field_and_is_the_committed_document():
    text = bvd.render()
    assert "{{" not in text and "}}" not in text
    assert DOC.read_text(encoding="utf-8") == text, "docs/VALIDATION.md differs from the render; run build_validation_doc.py"


@pytest.mark.parametrize(
    "field",
    [
        "{{no_such_notebook:n_prints}}",
        "{{02_primary:no_such_key}}",
        "{{02_primary:evidence_bar.no_such_path}}",
        "{{02_primary:evidence_bar.survivors|.3f}}",  # a list cannot be formatted as a float
        "{{02_primary:family_alpha}}",  # a float needs an explicit format
        "{{protocol:no_such_key}}",
        "{{disclaimer:no_such_key}}",
        "{{hash:no_such_file}}",
        "{{verdict:no_such_verdict}}",
        "{{table:02_primary:no_such_view}}",
        "{{table:no_such_notebook:evidence_bar}}",
    ],
)
def test_a_bad_field_raises_value_error_naming_it(tmp_path, field):
    template = _write_template(tmp_path, f"text\n{field}\nmore\n" if field.startswith("{{table") else f"text {field} more\n")
    with pytest.raises(ValueError) as info:
        bvd.render(str(template))
    assert field in str(info.value), "the message names the template field"


def test_a_table_or_sources_field_must_be_alone_on_its_line(tmp_path):
    template = _write_template(tmp_path, "see {{table:02_primary:evidence_bar}} here\n")
    with pytest.raises(ValueError, match="alone on its line"):
        bvd.render(str(template))


def test_a_value_is_followed_by_the_marker_of_the_cell_that_recorded_it(tmp_path):
    results = json.loads((RESULTS / "02_primary.json").read_text(encoding="utf-8"))["values"]
    template = _write_template(tmp_path, "alpha {{02_primary:family_alpha|.3f}}, survivors {{02_primary:evidence_bar.survivors|len}}.\n")
    trace: list = []
    text = bvd.render(str(template), trace=trace)
    a_cell = results["family_alpha"]["cell"]
    b_cell = results["evidence_bar"]["cell"]
    assert f"alpha 0.040<!-- cell:02_primary/{a_cell} -->," in text
    assert f"survivors 0<!-- cell:02_primary/{b_cell} -->." in text
    assert ("cell", "02_primary", "family_alpha", a_cell) in trace
    assert ("cell", "02_primary", "evidence_bar", b_cell) in trace


def test_a_protocol_value_is_followed_by_the_protocol_file_marker(tmp_path):
    template = _write_template(tmp_path, "family {{protocol:evidence_bar.family}}.\n")
    assert bvd.render(str(template)) == "family P<!-- file:research/phase2/protocol.toml -->.\n"


def test_the_verdict_section_states_the_verdict_survivors_and_threshold_with_markers():
    text = bvd.render()
    section = text.split("## Evidence bar verdict", 1)[1].split("\n## ", 1)[0]
    bar = json.loads((RESULTS / "02_primary.json").read_text(encoding="utf-8"))["values"]
    met = bar["evidence_bar_met"]["value"]
    word = "met" if met else "not met"
    assert re.search(rf"\*\*Evidence bar: {word}<!-- cell:02_primary/c\d+ -->\*\*", section)
    survivors = len(bar["evidence_bar"]["value"]["survivors"])
    assert f"in-sample survivors: {survivors}<!-- cell:02_primary/" in section
    assert "threshold for an out-of-sample pass: " in section and "<!-- cell:02_primary/" in section
    assert section.count("<!-- cell:02_primary/") >= 2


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


@pytest.mark.parametrize("met", [True, False])
def test_both_branches_of_the_verdict_section(tmp_path, met):
    bar = _MET_BAR if met else json.loads((RESULTS / "02_primary.json").read_text(encoding="utf-8"))["values"]["evidence_bar"]["value"]
    root = _planted_root(tmp_path, bar=bar, notebooks=("01_panel", "02_primary"))
    template = _write_template(
        tmp_path,
        "{{verdict:evidence_bar}} | {{02_primary:evidence_bar.threshold|.4f?}}\n\n{{table:02_primary:evidence_bar}}\n",
    )
    text = bvd.render(str(template), root=root)
    first = text.split("\n", 1)[0]
    if met:
        assert first.startswith("met<!--")
        assert "0.0500<!--" in first
        assert "| French US (stand-in) | yes | 0.0040 | yes |" in text
        assert "P / french_us / h3 / l0 / level" in text
        assert "French US is a stand-in for the S&P 500, not the S&P 500.\n| In-sample survivor" in text
    else:
        assert first.startswith("not met<!--")
        assert "not defined<!--" in first
        assert "none: no cell of family P" in text
