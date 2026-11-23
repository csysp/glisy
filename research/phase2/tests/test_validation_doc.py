"""The owner's G3 document is generated from the results files and says only what was run (D-09, SC1, SC3).

* ``render()`` replaces every template field; an unknown notebook, key, view, protocol key or
  disclaimer key raises ``ValueError`` that names the field; each value is followed by a marker naming
  the cell recorded in the results file (or the file it came from).
* The evidence-bar section states the verdict from ``evidence_bar_met`` with its survivors and its
  threshold; planted results flip the verdict to prove both branches.
* ``docs/VALIDATION.md`` equals ``render()`` byte for byte, holds the headings in order, publishes every
  cell of every family of protocol version 2 (24, 72 and 576, lags 0 to 6) with its label and minimum
  detectable correlation, carries the stand-in caption above every table that names French US, discloses
  version 1 (seven targets including Bitcoin) in its "Version history" with every version 1 figure read from
  the version 1 results, and types no result number.

Research tooling, not the ``gli`` package (K36).
"""

from __future__ import annotations

import ast
import json
import re
import shutil
import tomllib
from pathlib import Path

import build_validation_doc as bvd
import nbrun2
import pytest

ROOT = Path(__file__).resolve().parents[3]
DOC = ROOT / "docs" / "VALIDATION.md"
RESULTS = ROOT / bvd.RESULTS_DIR
V1_RESULTS = ROOT / bvd.V1_RESULTS_DIR


def _write_template(tmp_path: Path, text: str) -> Path:
    path = tmp_path / "t.md"
    path.write_text(text, encoding="utf-8")
    return path


def _planted_root(tmp_path: Path, *, bar: dict | None = None, notebooks=("02_primary",)) -> Path:
    """A root with copies of the protocol, the disclaimer and some results; ``bar`` replaces the recorded verdict."""
    root = tmp_path / "root"
    (root / bvd.RESULTS_DIR).mkdir(parents=True)
    for rel in (bvd.PROTOCOL, bvd.DISCLAIMER):
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(ROOT / rel, root / rel)
    for nb in notebooks:
        shutil.copy(RESULTS / f"{nb}.json", root / bvd.RESULTS_DIR / f"{nb}.json")
    if bar is not None:
        path = root / bvd.RESULTS_DIR / "02_primary.json"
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
    assert bvd.render(str(template)) == "family P<!-- file:research/phase2/v2/protocol.toml -->.\n"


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


# -- the full document (SC1, SC3, D-09) -------------------------------------------------

PROTOCOL = ROOT / bvd.PROTOCOL
TEMPLATE = ROOT / "research" / "phase2" / "validation_template.md"
SOURCES = ROOT / bvd.SOURCES_FILE
HEADINGS = [
    "Summary for the owner",
    "Version history",
    "What was pre-registered",
    "Data and information set",
    "What the data can detect",
    "Primary family",
    "Evidence bar verdict",
    "Secondary families",
    "Sub-samples and sensitivities",
    "Size distortion and the Stambaugh channel",
    "Band variant (v1.1 candidate, descriptive)",
    "Proposed disclaimer wording",
    "Assumptions and limitations",
    "Sources and modifications",
    "Owner decisions needed at G3",
    "Appendix A: primary family, every cell",
    "Appendix B: family S1, every cell",
    "Appendix C: family S2, every cell",
]
MARKER = re.compile(r"<!-- cell:([0-9a-z_]+)/(c\d{2,}) -->")
CAPTION = "French US is a stand-in for the S&P 500, not the S&P 500."
FORBIDDEN = (
    "DX" + "Y",
    "US" + "DX",
)  # built from halves: this file holds neither name (D8)

# Constants of the method that the template may write as text; small integers pass on their own.
# Every other number must come from a field.
ALLOWED_NUMBERS = {"12", "80", "95"}


def _values(nb: str) -> dict:
    if nb.startswith(bvd.V1_PREFIX):
        return json.loads((V1_RESULTS / f"{nb[len(bvd.V1_PREFIX):]}.json").read_text(encoding="utf-8"))["values"]
    return json.loads((RESULTS / f"{nb}.json").read_text(encoding="utf-8"))["values"]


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
    if nb.startswith(bvd.V1_PREFIX):
        path = ROOT / "research" / "phase2" / "notebooks" / f"{nb[len(bvd.V1_PREFIX):]}.cells.py"
    else:
        path = ROOT / "research" / "phase2" / "v2" / "notebooks" / f"{nb}.cells.py"
    pairs = nbrun2.cells_from_percent(path.read_text(encoding="utf-8"), sources_text="sources")
    return {f"c{i:02d}": pair for i, pair in enumerate(pairs)}


def _typed_numbers(text: str) -> list[str]:
    """Numbers in template prose that are neither fields, code spans, ids, dates nor method constants."""
    text = re.sub(r"\{\{.+?\}\}", " ", text)
    text = re.sub(r"`[^`]*`", " ", text)
    text = re.sub(r"https?://\S+", " ", text)
    text = text.replace("SHA-256", " ")
    text = text.replace("S&P 500", " ")  # the name of an index, not a result
    text = re.sub(r"\b(?:K|D|G|SC|V|RD|RI|R|T)-?\d+(?:-\d+)?[a-z]?\b", " ", text)  # K33, D-22, G3
    text = re.sub(r"\b[a-z]+\d+(?:\(|\b)", " ", text)  # z1, x2, r2, g2, v1
    text = re.sub(r"(?<![\d.])\d{4}-\d{2}-\d{2}(?![\d]|\.\d)", " ", text)  # dates (an owner instruction's day)
    text = re.sub(r"(?<![\d.])\d{4}(?:-\d{2})?(?![\d]|\.\d)", " ", text)  # years and months, not decimals
    return [n for n in re.findall(r"\d+(?:\.\d+)?", text) if len(n) > 1 and n not in ALLOWED_NUMBERS]


def _tables(text: str) -> list[tuple[int, list[str]]]:
    """Each markdown table as (index of its first line, its lines)."""
    lines = text.split("\n")
    out, i = [], 0
    while i < len(lines):
        if lines[i].startswith("|") and (i == 0 or not lines[i - 1].startswith("|")):
            j = i
            while j < len(lines) and lines[j].startswith("|"):
                j += 1
            out.append((i, lines[i:j]))
            i = j
        else:
            i += 1
    return out


def _tables_missing_the_caption(text: str) -> list[int]:
    """Start lines of tables that name French US without the stand-in caption on the line above."""
    lines = text.split("\n")
    return [
        start
        for start, block in _tables(text)
        if any("French US" in line for line in block) and (start == 0 or lines[start - 1] != CAPTION)
    ]


def _section(text: str, heading: str) -> str:
    return text.split(f"\n## {heading}\n", 1)[1].split("\n## ", 1)[0]


def test_the_eighteen_headings_are_present_in_order():
    headings = [m.group(1) for m in re.finditer(r"^## (.+)$", DOC.read_text(encoding="utf-8"), flags=re.MULTILINE)]
    assert headings == HEADINGS


def test_every_marker_names_a_cell_whose_source_records_that_key():
    trace: list = []
    text = bvd.render(trace=trace)
    cell_items = {(nb, key, cell) for kind, nb, key, cell in trace if kind == "cell"}
    assert cell_items, "no value was read from a results file"
    for nb, key, cell in sorted(cell_items):
        cells = _cells(nb)
        assert cell in cells, f"{nb}/{cell} is not a cell of the notebook"
        cell_type, source = cells[cell]
        assert cell_type == "code", f"{nb}/{cell} is not a code cell"
        exact, prefixes = _recorded_keys(source)
        assert key in exact or any(key.startswith(p) for p in prefixes), f"cell {nb}/{cell} does not record {key!r}"
    markers = {(m.group(1), m.group(2)) for m in MARKER.finditer(text)}
    assert markers == {(nb, cell) for nb, _key, cell in cell_items}, "markers and traced reads differ"


def test_the_document_carries_many_markers_and_every_notebook_is_traced():
    text = DOC.read_text(encoding="utf-8")
    # 100 before version 2; the Bitcoin cross-check and shift sections went with Bitcoin
    assert sum(1 for line in text.split("\n") if "<!-- cell:" in line) >= 90
    for nb in bvd.NOTEBOOKS:
        assert f"<!-- cell:{nb}/" in text, f"nothing in the document is traced to {nb}"
    for nb in ("v1_01_panel", "v1_02_primary", "v1_03_secondary"):  # the version history reads version 1 results
        assert f"<!-- cell:{nb}/" in text, f"nothing in the version history is traced to {nb}"
    for path in (
        "research/phase2/v2/protocol.toml",
        "research/phase2/protocol.toml",
        "research/phase2/disclaimer.toml",
        "research/phase2/v2/inputs/returns_freeze.json",
        "research/phase2/inputs/returns_freeze.json",
        "research/phase2/evidence/french.jsonl",
    ):
        assert f"<!-- file:{path} -->" in text


def test_the_template_types_no_result_number():
    """T-3-42: outside fields, code spans, ids and dates the template holds only the method's constants."""
    leftovers = _typed_numbers(TEMPLATE.read_text(encoding="utf-8"))
    assert leftovers == [], f"numbers typed into the template: {leftovers}"


def test_the_typed_number_scan_has_teeth():
    assert _typed_numbers("The share is 37 percent, and 0.73 or 2.5 is the distance.") == ["37", "0.73", "2.5"]
    assert (
        _typed_numbers("Weights 12 and 80 and 95, z1, K33, D-17, 2014-01, 2026-11-23, `02-13`, S&P 500 and {{02_primary:family_alpha|.3f}} pass.")
        == []
    )
    planted = TEMPLATE.read_text(encoding="utf-8") + "\nThe correlation was 0.73.\n"
    assert _typed_numbers(planted) == ["0.73"]


def test_the_document_never_uses_the_banned_phrase_or_the_forbidden_names():
    text = DOC.read_text(encoding="utf-8")
    banned = tomllib.loads(PROTOCOL.read_text(encoding="utf-8"))["labels"]["banned_phrase"]
    assert banned.lower() not in text.lower()
    for name in FORBIDDEN:
        assert name.lower() not in text.lower()
    assert "current vintage" in text
    assert "synthetic dollar index" in text


def test_neither_legacy_dollar_index_level_is_quoted():
    path = ROOT / "research" / "phase1" / "results" / "03_diagnostics.json"
    levels = json.loads(path.read_text(encoding="utf-8"))["values"]["legacy_level_check"]["value"]["levels"]
    assert len(levels) == 2
    text = DOC.read_text(encoding="utf-8")
    for level in levels:
        assert re.search(rf"(?<![\d.]){re.escape(format(level, '.2f'))}(?!\d)", text) is None


def test_the_sources_section_is_the_canonical_text():
    text = DOC.read_text(encoding="utf-8")
    sources = SOURCES.read_text(encoding="utf-8").rstrip("\n")
    assert sources in text
    assert sources.startswith("## Sources and modifications")
    assert "modified information" in text
    assert "not been independently verified" in sources and "fair-use basis" in sources
    assert "unverified" not in sources


def test_the_results_files_carry_the_digests_stored_beside_the_frozen_files():
    meth = (ROOT / "methodology" / "gli-v1.0.toml.sha256").read_text(encoding="utf-8").split()[0]
    proto = (ROOT / (bvd.PROTOCOL + ".sha256")).read_text(encoding="utf-8").split()[0]
    text = DOC.read_text(encoding="utf-8")
    assert meth in text and proto in text
    freeze = None
    for nb in bvd.NOTEBOOKS:
        data = json.loads((RESULTS / f"{nb}.json").read_text(encoding="utf-8"))
        assert data["methodology_sha256"] == meth and data["protocol_sha256"] == proto
        assert data["vintage"] == "current vintage"
        freeze = freeze or data["freeze_sha256"]
        assert data["freeze_sha256"] == freeze
    assert freeze in text


def test_the_appendices_publish_every_cell_of_every_family_exactly_once():
    text = DOC.read_text(encoding="utf-8")
    totals = _values("01_panel")["cell_totals"]["value"]
    primary, secondary = _values("02_primary"), _values("03_secondary")
    expected = {
        "Appendix A: primary family, every cell": ("P", totals["P"]["full"], primary["p_full"]["value"]["cells"]),
        "Appendix B: family S1, every cell": ("S1", totals["S1"]["full"], secondary["s1_full"]["value"]["cells"]),
        "Appendix C: family S2, every cell": ("S2", totals["S2"]["full"], secondary["s2_full"]["value"]["cells"]),
    }
    assert [v[1] for v in expected.values()] == [24, 72, 576]
    lags = set()
    for heading, (fam, count, cells) in expected.items():
        ids = [c["cell_id"] for c in cells]
        rows = [
            line
            for line in _section(text, heading).split("\n")
            if re.match(rf"^\| {fam}\|[a-z_]+\|h\d+\|l\d+\|[a-z0-9]+ \|", line)
        ]
        shown = [line.split(" | ", 1)[0].removeprefix("| ") for line in rows]
        assert len(ids) == count == len(rows)
        assert sorted(shown) == sorted(ids), f"{heading}: the rows are not the cell ids of the results"
        assert len(set(shown)) == len(shown), f"{heading}: a cell id appears twice"
        lags |= {int(re.search(r"\|l(\d+)\|", sid).group(1)) for sid in shown}
        assert len({line.count(" | ") for line in rows}) == 1, f"{heading}: rows of different widths"
    assert lags == set(range(7)), "every lag 0 to 6 is published"


def test_every_row_of_every_table_has_as_many_columns_as_its_header():
    text = DOC.read_text(encoding="utf-8")
    for start, block in _tables(text):
        counts = {line.count("|") for line in block}
        assert len(counts) == 1, f"the table at line {start + 1} has rows of different widths: {sorted(counts)}"


def test_the_primary_family_shows_every_cell_per_split_and_the_lag_1_companion():
    section = _section(DOC.read_text(encoding="utf-8"), "Primary family")
    row = re.compile(r"^\| (French [A-Za-z ()-]+) \| (1|3|6|12) \| ", flags=re.MULTILINE)
    by_heading = {part.split("\n", 1)[0]: part for part in section.split("\n### ")[1:]}
    for heading in ("In sample, purged", "Out of sample from 2019", "Full sample", "The lag 1 companion"):
        assert len(row.findall(by_heading[heading])) == 24, heading
        assert "Bitcoin" not in by_heading[heading]
    assert len(_values("03_secondary")["companion_lag1_ids"]["value"]) == 24
    assert "<!-- cell:03_secondary/" in by_heading["The lag 1 companion"]


def test_every_table_that_names_french_us_carries_the_stand_in_caption_directly_above():
    text = DOC.read_text(encoding="utf-8")
    assert _tables_missing_the_caption(text) == []
    named = [1 for _start, block in _tables(text) if any("French US" in line for line in block)]
    assert len(named) >= 4
    assert text.count(CAPTION) >= 4


def test_the_caption_check_has_teeth():
    good = f"{CAPTION}\n| a | b |\n|---|---|\n| French US (stand-in) | 1 |\n"
    assert _tables_missing_the_caption(good) == []
    assert _tables_missing_the_caption(good.replace(CAPTION, "caption elsewhere")) == [1]
    assert _tables_missing_the_caption(f"{CAPTION}\n\n| a | b |\n|---|---|\n| French US | 1 |\n") == [2]


def test_north_america_is_described_as_nearly_collinear_and_not_independent_evidence():
    text = DOC.read_text(encoding="utf-8")
    assert "North America is nearly collinear with the US" in text
    assert "never independent evidence" in text


def test_the_document_states_what_it_must_and_nothing_it_must_not():
    text = DOC.read_text(encoding="utf-8")
    for phrase in (
        "current vintage",
        "not determined",
        "minimum detectable correlation",
        "out of sample from 2019",
        "Preliminary date",
        "known to over-reject",
        "cannot justify weaker wording",
        "descriptive only",
        "stand-in for the S&P 500",
        "effects at or above",
    ):
        assert phrase in text, phrase
    lowered = text.lower()
    assert bvd.power_rules.BANNED_PHRASE not in lowered
    assert "forecasting power" not in lowered


def test_the_limitations_section_covers_every_disclosed_limit():
    section = _section(DOC.read_text(encoding="utf-8"), "Assumptions and limitations").lower()
    for phrase in (
        "current vintage",
        "final-versus-preliminary",
        "lag 1 companion",
        "constant 2025",
        "overlapping horizons",
        "effective sample size",
        "stambaugh",
        "one regime set",
        "real release dates",
        "french developed-market source data",
        "international indices",
        "names no data vendor",
        "not been independently verified",
        "fair-use basis",
        "k29",
        "not redistributed",
    ):
        assert phrase in section, phrase
    for phrase in ("bitcoin", "coin metrics", "unverified", "as read when the sources were chosen"):
        assert phrase not in section, phrase


def test_the_owner_decisions_are_listed_as_open_and_nothing_is_decided():
    section = _section(DOC.read_text(encoding="utf-8"), "Owner decisions needed at G3")
    for phrase in (
        "K24",
        "httpx2",
        "K27",
        "K30",
        "K33",
        "K56",
        "K35",
        "K29",
        "in_force",
        "union split span",
        "Bonferroni",
        "Preliminary date",
        "v1.1 band candidate",
        "pre-registered amendment",
        "Nothing below is decided",
        "Answered by the owner on 2026-11-23 (recorded, not decided here)",
        "PBOC pages for 2011 to 2014",
        "ECB equity-index history",
        "akshare",
        "China M2 single-source review",
        "deployment host (G4)",
        "fair use",
    ):
        assert phrase in section, phrase
    assert section.count("Open, for the owner") + section.count("open, for the owner") >= 9
    assert "Coin Metrics" not in section and "cross-check" not in section


def test_the_document_proposes_nothing_as_adopted():
    text = DOC.read_text(encoding="utf-8").lower()
    for phrase in ("we recommend", "i recommend", "should adopt"):
        assert phrase not in text
    for sentence in re.split(r"(?<=[.!?])\s+", text):
        if re.search(r"\b(?:is|was|has been|are|were) (?:now )?adopted\b", sentence):
            assert re.search(r"\bnothing\b|\bnot\b|\bno\b", sentence), f"a sentence says something is adopted: {sentence[:120]}"
    assert "nothing is adopted here" in text
    assert bvd.in_force_text() == bvd.read_disclaimer()["standing"], "until G3 the sentence in force is the standing one"


def test_the_prose_assumes_the_results_the_files_hold():
    """The interpretation sentences are written for these outcomes; a different result needs a rewrite."""
    primary = _values("02_primary")
    assert primary["evidence_bar_met"]["value"] is False
    bar = primary["evidence_bar"]["value"]
    assert bar["survivors"] == [] and bar["threshold"] is None
    doc = bvd._Doc(ROOT, None)
    assert bvd._d_survivors_all(doc, [], "") == 0
    for ref in (
        "sub.out_of_sample_ex_distortion",
        "sub.full_ex_distortion",
        "sub.before_distortion",
        "sub.from_distortion",
        "unpurged",
        "block.3.full",
        "block.3.in_sample_purged",
        "block.12.full",
        "block.12.in_sample_purged",
    ):
        assert bvd._run_stats(doc, bvd._run_ref(doc, ref))["survivors"] == 0, ref
    for split in bvd.SPLIT_ORDER:
        stats = bvd._run_stats(doc, bvd._run_ref(doc, f"P.{split}"))
        assert stats["significant"] == 0 and stats["not_determined"] > 0 and stats["excluded"] > 0
        if split != "full":  # the prose interprets the in-sample and out-of-sample MDC only (v2 full: a table value)
            assert stats["mdc_max"] >= 0.8, "the family-level MDC is large, which the prose says"
    # the version history says the version 1 cross-check was outside tolerance and no version 1 cell survived
    cc = _values("v1_01_panel")["cbbtcusd_cross_check"]["value"]
    assert cc["verdict"] == "outside tolerance" and cc["max_abs_diff"] > cc["tolerance"]["max_abs_diff_max"]
    assert bvd._d_survivors_all(doc, ["v1"], "") == 0
    assert _values("v1_02_primary")["evidence_bar_met"]["value"] is False
    variant = _values("05_diagnostics")["band_variant"]["value"]
    for config in variant["configs"].values():
        for horizon in config["by_horizon"].values():
            assert all(b["count"] >= 1 for b in horizon["bands"].values())
    assert variant["configs"]["frozen_edges_full"]["by_horizon"]["h12"]["bands"]["Expanding"]["count"] <= 3
    assert _values("01_panel")["preliminary_dates_all_27th"]["value"] is True


def test_the_recorded_counts_equal_the_counts_the_document_derives():
    doc = bvd._Doc(ROOT, None)
    recorded = _values("03_secondary")["label_counts"]["value"]
    survivors = _values("03_secondary")["secondary_survivors"]["value"]
    for fam in ("S1", "S2"):
        for split in bvd.SPLIT_ORDER:
            stats = bvd._run_stats(doc, bvd._run_ref(doc, f"{fam}.{split}"))
            assert recorded[fam][split]["not determined"] == stats["not_determined"]
            excluded = recorded[fam][split]["effects at or above the minimum detectable correlation excluded"]
            assert excluded == stats["excluded"]
            assert len(survivors[fam][split]) == stats["survivors"]
    for split in bvd.SPLIT_ORDER:
        run = bvd._run_ref(doc, f"P.{split}")
        assert len(run["survivors"]) == bvd._run_stats(doc, run)["survivors"]


def test_a_view_reads_only_recorded_values_and_names_french_us_as_a_stand_in():
    doc = bvd._Doc(ROOT, None)
    for (nb, name), view in bvd.VIEWS.items():
        before = len(doc.trace)
        _headers, rows = view(doc)
        assert rows, f"{nb}:{name} is empty"
        assert len(doc.trace) > before, f"{nb}:{name} read nothing"
        for row in rows:
            for cell in row:
                if str(cell).startswith("French US"):
                    assert "(stand-in)" in str(cell), f"{nb}:{name}: {cell}"
