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
    (root / "research" / "phase1" / "results" / "01_history.json").write_text(
        json.dumps(data), encoding="utf-8"
    )
    return root


def test_render_leaves_no_template_field_and_is_the_committed_document():
    text = bpd.render()
    assert "{{" not in text and "}}" not in text
    assert DOC.read_text(encoding="utf-8") == text, (
        "docs/PROTOTYPE.md differs from the render; run build_prototype_doc.py"
    )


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
    template = _write_template(
        tmp_path,
        "N {{01_history:n_prints}}, p {{01_history:band_trigger.p_value|.4f}}.\n",
    )
    trace: list = []
    text = bpd.render(str(template), trace=trace)
    n_cell = results["values"]["n_prints"]["cell"]
    t_cell = results["values"]["band_trigger"]["cell"]
    assert (
        f"N {results['values']['n_prints']['value']}<!-- cell:01_history/{n_cell} -->,"
        in text
    )
    assert re.search(rf"p 0\.\d{{4}}<!-- cell:01_history/{t_cell} -->\.", text)
    assert ("cell", "01_history", "n_prints", n_cell) in trace
    assert ("cell", "01_history", "band_trigger", t_cell) in trace


def test_the_verdict_section_states_each_trigger_with_n_and_the_proposal_is_not_applied():
    text = bpd.render()
    section = text.split("## G2 trigger verdict", 1)[1]
    results = json.loads((RESULTS / "01_history.json").read_text(encoding="utf-8"))[
        "values"
    ]
    n = results["n_prints"]["value"]
    band = "met" if results["band_trigger_met"]["value"] else "not met"
    corr = "met" if results["correlation_trigger_met"]["value"] else "not met"
    assert re.search(
        rf"\*\*Band trigger: {band}<!-- [^>]*-->\*\* \(N = {n}<!--", section
    )
    assert re.search(
        rf"\*\*Correlation trigger: {corr}<!-- [^>]*-->\*\* \(N = ", section
    )
    if results["band_trigger_met"]["value"]:
        assert "Proposal for the owner, not applied:" in section
        assert (
            tomllib.loads(PREREG.read_text(encoding="utf-8"))["g2_response"]["band_met"]
            in section
        )


@pytest.mark.parametrize(
    "band_met,corr_met", [(True, True), (False, False), (True, False), (False, True)]
)
def test_both_branches_of_each_verdict(tmp_path, band_met, corr_met):
    root = _planted_root(tmp_path, band_met=band_met, corr_met=corr_met)
    template = _write_template(
        tmp_path,
        "{{verdict:band}} | {{proposal:band}} | {{verdict:correlation}} | {{proposal:correlation}}\n",
    )
    text = bpd.render(str(template), root=root)
    pre = tomllib.loads(PREREG.read_text(encoding="utf-8"))
    band_part, corr_part = text.split(" | ")[0:2], text.split(" | ")[2:4]
    if band_met:
        assert band_part[0].startswith("met<!--")
        assert (
            f"Proposal for the owner, not applied: {pre['g2_response']['band_met']}."
            in band_part[1]
        )
    else:
        assert band_part[0].startswith("not met<!--")
        assert pre["band_trigger"]["wording_not_met"] in band_part[1]
        assert "not applied" not in band_part[1]
    if corr_met:
        assert corr_part[0].startswith("met<!--")
        assert (
            f"Proposal for the owner, not applied: {pre['g2_response']['correlation_met']}."
            in corr_part[1]
        )
    else:
        assert corr_part[0].startswith("not met<!--")
        assert "not applied" not in corr_part[1]


# -- the full document (Task 2, V-22) ---------------------------------------------------

import ast

import nbrun

HEADINGS = [
    "Summary for the owner",
    "What was run",
    "First real history",
    "Band frequencies",
    "Pillar correlations",
    "The 2020 distortion",
    "Variants",
    "Diagnostics",
    "Nowcast, flash and degraded cases",
    "G2 trigger verdict",
    "Assumptions and gaps",
    "Exit test status",
    "Sources and modifications",
    "Owner decisions needed at G2",
    "Appendix: monthly scores",
]
NOTEBOOK_FILES = {
    "calibration": "00_calibration",
    "01_history": "01_history",
    "02_variants": "02_variants",
    "03_diagnostics": "03_diagnostics",
    "04_modes": "04_modes",
}
TEMPLATE = ROOT / "research" / "phase1" / "prototype_template.md"
MARKER = re.compile(r"<!-- cell:([0-9a-z_]+)/(c\d{2,}) -->")
FORBIDDEN = (
    "DX" + "Y",
    "US" + "DX",
)  # built from halves: this file holds neither name (D8)

# Constants of the method that the template may write as text (they cite the methodology or the
# pre-registered file, not a cell), plus small integers. Any other number must come from a field.
ALLOWED_NUMBERS = {
    "10",
    "12",
    "15",
    "16",
    "20",
    "25",
    "31",
    "35",
    "38",
    "40",
    "45",
    "50",
    "69",
    "84",
    "95",
    "100",
    "120",
    "0.80",
    "1.0",
    "0.0",
    "1.4826",
}


def _recorded_keys(cell_source: str) -> tuple[set[str], set[str]]:
    """Exact keys and key prefixes passed as the first argument of a ``.record(...)`` call."""
    exact: set[str] = set()
    prefixes: set[str] = set()
    for node in ast.walk(ast.parse(cell_source)):
        if (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute)
            and node.func.attr == "record"
            and node.args
        ):
            first = node.args[0]
            if isinstance(first, ast.Constant) and isinstance(first.value, str):
                exact.add(first.value)
            elif (
                isinstance(first, ast.BinOp)
                and isinstance(first.left, ast.Constant)
                and isinstance(first.left.value, str)
            ):
                prefixes.add(first.left.value)
            elif (
                isinstance(first, ast.JoinedStr)
                and first.values
                and isinstance(first.values[0], ast.Constant)
            ):
                prefixes.add(first.values[0].value)
    return exact, prefixes


def _cells(nb: str) -> dict[str, tuple[str, str]]:
    path = ROOT / "research" / "phase1" / "notebooks" / f"{NOTEBOOK_FILES[nb]}.cells.py"
    pairs = nbrun.cells_from_percent(
        path.read_text(encoding="utf-8"), sources_text="sources"
    )
    return {f"c{i:02d}": pair for i, pair in enumerate(pairs)}


def _trace() -> tuple[str, list]:
    trace: list = []
    return bpd.render(trace=trace), trace


def test_the_fifteen_headings_are_present_in_order():
    headings = [
        m.group(1)
        for m in re.finditer(
            r"^## (.+)$", DOC.read_text(encoding="utf-8"), flags=re.MULTILINE
        )
    ]
    assert headings == HEADINGS


def test_every_marker_names_a_cell_whose_source_records_that_key():
    text, trace = _trace()
    cell_items = {(nb, key, cell) for kind, nb, key, cell in trace if kind == "cell"}
    assert cell_items, "no value was read from a results file"
    for nb, key, cell in sorted(cell_items):
        cells = _cells(nb)
        assert cell in cells, f"{nb}/{cell} is not a cell of the notebook"
        cell_type, source = cells[cell]
        assert cell_type == "code", f"{nb}/{cell} is not a code cell"
        exact, prefixes = _recorded_keys(source)
        assert key in exact or any(key.startswith(p) for p in prefixes), (
            f"cell {nb}/{cell} does not record {key!r}"
        )
    markers = {(m.group(1), m.group(2)) for m in MARKER.finditer(text)}
    assert markers == {(nb, cell) for nb, _key, cell in cell_items}, (
        "markers and traced reads differ"
    )


def test_the_document_carries_many_markers_and_every_notebook_is_traced():
    text = DOC.read_text(encoding="utf-8")
    assert len(MARKER.findall(text)) >= 30
    for nb in NOTEBOOK_FILES:
        assert f"<!-- cell:{nb}/" in text, f"nothing in the document is traced to {nb}"
    assert "<!-- census:census_pboc.json -->" in text


def _typed_numbers(text: str) -> list[str]:
    """Numbers in template prose that are neither fields, code spans, ids, dates nor method constants."""
    text = re.sub(r"\{\{.+?\}\}", " ", text)
    text = re.sub(r"`[^`]*`", " ", text)
    text = re.sub(r"https?://\S+", " ", text)
    text = text.replace("SHA-256", " ")
    text = re.sub(
        r"\b(?:K|D|G|SC|V|RD|RI|R|T)-?\d+(?:-\d+)?[a-z]?\b", " ", text
    )  # K33, D-22, G2, RD-4, T-2-31
    text = re.sub(r"\b[a-z]+\d+(?:\(|\b)", " ", text)  # z1, x2, r2, g2
    text = re.sub(
        r"(?<![\d.])\d{4}(?:-\d{2})?(?![\d]|\.\d)", " ", text
    )  # years and months, not decimals
    return [
        n
        for n in re.findall(r"\d+(?:\.\d+)?", text)
        if len(n) > 1 and n not in ALLOWED_NUMBERS
    ]


def test_the_template_types_no_result_number():
    """T-2-31: outside fields, code spans, ids and dates the template holds only the method's constants."""
    leftovers = _typed_numbers(TEMPLATE.read_text(encoding="utf-8"))
    assert leftovers == [], f"numbers typed into the template: {leftovers}"


def test_the_typed_number_scan_has_teeth():
    assert _typed_numbers("The share is 37 percent, and 0.2913 is the distance.") == [
        "37",
        "0.2913",
    ]
    assert (
        _typed_numbers(
            "Weights 40/35/25, z1, K33, 2014-01, `02-13` and {{01_history:n_prints}} pass."
        )
        == []
    )


def test_the_document_never_uses_the_forbidden_phrase_or_names_and_labels_every_number_current_vintage():
    text = DOC.read_text(encoding="utf-8")
    never = tomllib.loads(PREREG.read_text(encoding="utf-8"))["band_trigger"][
        "wording_never"
    ]
    assert never.lower() not in text.lower()
    for name in FORBIDDEN:
        assert name.lower() not in text.lower()
    assert "current vintage" in text
    assert "synthetic dollar index" in text


def test_the_sources_section_is_the_canonical_text_with_the_ecb_sentence():
    text = DOC.read_text(encoding="utf-8")
    sources = (
        (ROOT / "research" / "phase1" / "sources_and_modifications.md")
        .read_text(encoding="utf-8")
        .rstrip("\n")
    )
    assert sources in text
    assert "modified information" in text
    assert "the ECB is not responsible for them" in text


def test_the_prose_assumes_the_verdicts_the_results_hold():
    """The interpretation sentences are written for these outcomes; a different result needs a rewrite."""
    hist = json.loads((RESULTS / "01_history.json").read_text(encoding="utf-8"))[
        "values"
    ]
    cal = json.loads((RESULTS / "calibration.json").read_text(encoding="utf-8"))[
        "values"
    ]
    assert hist["band_trigger_met"]["value"] is True
    assert hist["correlation_trigger_met"]["value"] is False
    assert (
        hist["r_z1_z2_interval"]["value"]["upper"]
        > hist["correlation_threshold"]["value"]
    )
    assert (
        cal["primary_passes"]["value"] is True
        and cal["selected_rule"]["value"] == "primary"
    )
    assert cal["fallback_rerun"]["value"] is False


def test_the_results_files_carry_the_digests_stored_beside_the_frozen_files():
    meth = (
        (ROOT / "methodology" / "gli-v1.0.toml.sha256")
        .read_text(encoding="utf-8")
        .split()[0]
    )
    pre = (
        (ROOT / "research" / "phase1" / "preregistered.toml.sha256")
        .read_text(encoding="utf-8")
        .split()[0]
    )
    text = DOC.read_text(encoding="utf-8")
    assert meth in text and pre in text
    for nb in NOTEBOOK_FILES:
        data = json.loads((RESULTS / f"{nb}.json").read_text(encoding="utf-8"))
        assert (
            data["methodology_sha256"] == meth and data["preregistered_sha256"] == pre
        )
        assert data["vintage"] == "current vintage"


def test_the_charts_are_embedded_and_exist_and_the_appendix_holds_every_month():
    text = DOC.read_text(encoding="utf-8")
    for chart in ("docs/prototype/gli_history.svg", "docs/prototype/pillars.svg"):
        assert (ROOT / chart).is_file()
        assert f"(prototype/{Path(chart).name})" in text
    months = json.loads((RESULTS / "01_history.json").read_text(encoding="utf-8"))[
        "values"
    ]["monthly_table"]["value"]
    appendix = text.split("## Appendix: monthly scores", 1)[1]
    rows = [line for line in appendix.splitlines() if re.match(r"\| 20\d\d-\d\d", line)]
    assert len(rows) == len(months)
    assert [r.split("|")[1].strip().split(" ")[0] for r in rows] == [
        m["period"] for m in months
    ]


def test_every_disclosure_of_the_g2_list_is_in_the_document_with_its_evidence():
    text = DOC.read_text(encoding="utf-8").lower()
    required = {
        "band trigger and its proposal": [
            "band trigger: met",
            "empirical percentiles",
            "not applied",
            "calibration passed",
        ],
        "correlation interval": ["correlation trigger: not met", "reaches above"],
        "order of the calibration and the first look": [
            "same parallel wave",
            "synthetic data only",
            "no pre-registered number was changed",
        ],
        "working readings": [
            "k38",
            "k40",
            "working reading",
            "no splice",
            "wednesday",
            "fresh weight",
        ],
        "china and pboc": [
            "404",
            "single source",
            "2005-12",
            "definition change",
            "not adjusted",
        ],
        "weights, seasonality, five wednesdays": [
            "effective weight",
            "china",
            "seasonal",
            "five-wednesday",
            "weight-sensitive",
        ],
        "modes": ["flash", "nowcast", "2020-03", "not investigated", "revisions"],
        "oracle limits": ["oracle", "misreading", "wrote the hand derivations"],
        "legacy level check": ["101.88", "103.41", "not run"],
        "open owner items": ["k24", "k26", "k27", "k30", "k33"],
    }
    missing = {
        name: [p for p in phrases if p not in text]
        for name, phrases in required.items()
    }
    assert {k: v for k, v in missing.items() if v} == {}


def test_the_document_proposes_nothing_as_adopted():
    text = DOC.read_text(encoding="utf-8").lower()
    for phrase in (
        "we recommend",
        "i recommend",
        "should adopt",
        "is adopted",
        "has been adopted",
        "was adopted",
    ):
        assert phrase not in text
    assert "not applied" in text


def test_exit_test_status_names_the_methodology_file_its_hash_and_the_golden_manifest():
    text = DOC.read_text(encoding="utf-8")
    section = text.split("## Exit test status", 1)[1].split("\n## ", 1)[0]
    assert "methodology/gli-v1.0.toml" in section
    meth = (
        (ROOT / "methodology" / "gli-v1.0.toml.sha256")
        .read_text(encoding="utf-8")
        .split()[0]
    )
    assert meth in section
    assert "tests/golden/gli-v1.0/manifest.json" in section
