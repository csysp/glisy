"""The owner's G2 document is generated from the results files and says only what was run (D-22, SC2, V-22).

* ``render()`` replaces every template field; an unknown notebook or key raises ``ValueError`` that
  names the field; each value is followed by a marker naming the cell recorded in the results file.
* The G2 verdict section states each trigger as met or not met with N, uses the pre-registered
  wording when the band trigger is not met, and labels a proposal "not applied" when it is met
  (planted results flip the verdicts to prove both branches).
* ``docs/PROTOTYPE.md`` equals ``render()`` byte for byte.

Research tooling, not the ``gli`` package (K36).
"""

from __future__ import annotations

import json
import re
import shutil
import tomllib
from pathlib import Path

import build_prototype_doc as bpd
import pytest

ROOT = Path(__file__).resolve().parents[3]
DOC = ROOT / "docs" / "PROTOTYPE.md"
RESULTS = ROOT / "research" / "phase1" / "results"
PREREG = ROOT / "research" / "phase1" / "preregistered.toml"


def _write_template(tmp_path: Path, text: str) -> Path:
    path = tmp_path / "t.md"
    path.write_text(text, encoding="utf-8")
    return path


def _planted_root(tmp_path: Path, *, band_met: bool, corr_met: bool) -> Path:
    """A root with copies of the history results (verdicts overwritten) and the pre-registered file."""
    root = tmp_path / "root"
    (root / "research" / "phase1" / "results").mkdir(parents=True)
    shutil.copy(PREREG, root / "research" / "phase1" / "preregistered.toml")
    data = json.loads((RESULTS / "01_history.json").read_text(encoding="utf-8"))
    data["values"]["band_trigger_met"]["value"] = band_met
    data["values"]["correlation_trigger_met"]["value"] = corr_met
    (root / "research" / "phase1" / "results" / "01_history.json").write_text(json.dumps(data), encoding="utf-8")
    return root


def test_render_leaves_no_template_field_and_is_the_committed_document():
    text = bpd.render()
    assert "{{" not in text and "}}" not in text
    assert DOC.read_text(encoding="utf-8") == text, "docs/PROTOTYPE.md differs from the render; run build_prototype_doc.py"


@pytest.mark.parametrize(
    "field",
    [
        "{{no_such_notebook:n_prints}}",
        "{{01_history:no_such_key}}",
        "{{01_history:band_trigger.no_such_path}}",
        "{{01_history:band_shares|.3f}}",  # a list cannot be formatted as a float
        "{{01_history:tv_distance_observed}}",  # a float needs an explicit format
        "{{census:pboc:no_such_path}}",
        "{{derive:no_such_value}}",
    ],
)
def test_a_bad_field_raises_value_error_naming_it(tmp_path, field):
    template = _write_template(tmp_path, f"text {field} more\n")
    with pytest.raises(ValueError) as info:
        bpd.render(str(template))
    assert field in str(info.value), "the message names the template field"


def test_a_value_is_followed_by_the_marker_of_the_cell_that_recorded_it(tmp_path):
    results = json.loads((RESULTS / "01_history.json").read_text(encoding="utf-8"))
    template = _write_template(tmp_path, "N {{01_history:n_prints}}, p {{01_history:band_trigger.p_value|.4f}}.\n")
    trace: list = []
    text = bpd.render(str(template), trace=trace)
    n_cell = results["values"]["n_prints"]["cell"]
    t_cell = results["values"]["band_trigger"]["cell"]
    assert f"N {results['values']['n_prints']['value']}<!-- cell:01_history/{n_cell} -->," in text
    assert re.search(rf"p 0\.\d{{4}}<!-- cell:01_history/{t_cell} -->\.", text)
    assert ("cell", "01_history", "n_prints", n_cell) in trace
    assert ("cell", "01_history", "band_trigger", t_cell) in trace


def test_the_verdict_section_states_each_trigger_with_n_and_the_proposal_is_not_applied():
    text = bpd.render()
    section = text.split("## G2 trigger verdict", 1)[1]
    results = json.loads((RESULTS / "01_history.json").read_text(encoding="utf-8"))["values"]
    n = results["n_prints"]["value"]
    band = "met" if results["band_trigger_met"]["value"] else "not met"
    corr = "met" if results["correlation_trigger_met"]["value"] else "not met"
    assert re.search(rf"\*\*Band trigger: {band}<!-- [^>]*-->\*\* \(N = {n}<!--", section)
    assert re.search(rf"\*\*Correlation trigger: {corr}<!-- [^>]*-->\*\* \(N = ", section)
    if results["band_trigger_met"]["value"]:
        assert "Proposal for the owner, not applied:" in section
        assert tomllib.loads(PREREG.read_text(encoding="utf-8"))["g2_response"]["band_met"] in section


@pytest.mark.parametrize("band_met,corr_met", [(True, True), (False, False), (True, False), (False, True)])
def test_both_branches_of_each_verdict(tmp_path, band_met, corr_met):
    root = _planted_root(tmp_path, band_met=band_met, corr_met=corr_met)
    template = _write_template(
        tmp_path, "{{verdict:band}} | {{proposal:band}} | {{verdict:correlation}} | {{proposal:correlation}}\n"
    )
    text = bpd.render(str(template), root=root)
    pre = tomllib.loads(PREREG.read_text(encoding="utf-8"))
    band_part, corr_part = text.split(" | ")[0:2], text.split(" | ")[2:4]
    if band_met:
        assert band_part[0].startswith("met<!--")
        assert f"Proposal for the owner, not applied: {pre['g2_response']['band_met']}." in band_part[1]
    else:
        assert band_part[0].startswith("not met<!--")
        assert pre["band_trigger"]["wording_not_met"] in band_part[1]
        assert "not applied" not in band_part[1]
    if corr_met:
        assert corr_part[0].startswith("met<!--")
        assert f"Proposal for the owner, not applied: {pre['g2_response']['correlation_met']}." in corr_part[1]
    else:
        assert corr_part[0].startswith("not met<!--")
        assert "not applied" not in corr_part[1]
