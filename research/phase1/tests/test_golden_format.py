"""Every golden file is language-neutral (plan 02-08; V-10, RI-2, D-19).

A golden file must be readable by a later implementation in any language: CSV, JSON or a
TOML methodology copy, plain decimal text, no NaN, no binary formats. The checks are
functions of a base directory, so planted bad files show that each one fails (the checks
are not vacuous). Plans 02-10 and 02-13 add the rules for inputs hashes, the manifest and
the real-data tier.

Research tooling, not the ``gli`` package (K36).
"""

from __future__ import annotations

import csv
import hashlib
import json
import math
import re
from pathlib import Path

import goldens
import pytest
from liqindex import pipeline
from liqio.methodology_file import load_methodology

ALLOWED_SUFFIXES = {".csv", ".json", ".toml"}
DECIMAL = re.compile(r"^-?[0-9]+(\.[0-9]+)?$")
FLOAT_TEXT = re.compile(r"^-?[0-9]+(\.[0-9]+)?([eE][-+]?[0-9]+)?$")
CASE_KEYS = {"case_id", "kind", "window", "weights", "x", "expected"}  # signal-level edge cases
MODE_CASE_KEYS = {
    "case_id",
    "kind",
    "ref_period",
    "asof_date",
    "label",
    "methodology_sha256",
    "inputs_canonical",
    "inputs_hash",
    "expected",
}  # flash, nowcast and official-with-missing-input cases (plan 02-10)
MODE_KINDS = {"flash", "nowcast", "official"}
TIER = "tests/golden/gli-v1.0"


def _files(base: Path):
    return sorted(p for p in base.rglob("*") if p.is_file())


def check_suffixes(base: Path):
    return [f"{p.relative_to(base)}: suffix {p.suffix!r} is not csv, json or toml" for p in _files(base) if p.suffix not in ALLOWED_SUFFIXES]


def check_inputs(base: Path):
    problems = []
    for path in _files(base):
        if path.name != "inputs.csv":
            continue
        name = path.relative_to(base)
        with path.open(encoding="utf-8", newline="") as fh:
            reader = csv.reader(fh)
            header = next(reader, None)
            if header != ["series_id", "obs_date", "value"]:
                problems.append(f"{name}: header {header!r}")
                continue
            body = list(reader)
        if body != sorted(body, key=lambda r: (r[0], r[1])):
            problems.append(f"{name}: rows are not sorted by series id then date")
        for row in body:
            if len(row) != 3 or not DECIMAL.match(row[2]):
                problems.append(f"{name}: value {row[-1]!r} in {row[:2]} is not a plain decimal")
                break
    return problems


def check_expected_monthly(base: Path):
    problems = []
    for path in _files(base):
        if path.name != "expected_monthly.csv":
            continue
        name = path.relative_to(base)
        text = path.read_text(encoding="utf-8")
        if re.search(r"nan|inf", text, flags=re.IGNORECASE):
            problems.append(f"{name}: contains NaN or inf text")
        with path.open(encoding="utf-8", newline="") as fh:
            reader = csv.reader(fh)
            header = next(reader)
            if header[0] != "period" or header[-len(pipeline.STAGE_COLUMNS) :] != pipeline.STAGE_COLUMNS:
                problems.append(f"{name}: header is not 'period', the agg.* columns, then STAGE_COLUMNS")
                continue
            previous = ""
            for fields in reader:
                period = fields[0]
                if len(fields) != len(header) or not re.match(r"^[0-9]{4}-[0-9]{2}$", period) or period <= previous:
                    problems.append(f"{name}: bad or out-of-order row {period!r}")
                    break
                previous = period
                for column, value in zip(header[1:], fields[1:]):
                    kind = goldens.column_kind(column)
                    if value == "":
                        continue  # missing is an empty field
                    if kind == "bool" and value not in ("true", "false"):
                        problems.append(f"{name}: {period} {column} holds {value!r}, not true or false")
                    elif kind == "float" and (not FLOAT_TEXT.match(value) or not math.isfinite(float(value))):
                        problems.append(f"{name}: {period} {column} holds {value!r}, not a finite decimal")
    return problems


def check_json(base: Path):
    problems = []
    for path in _files(base):
        if path.suffix != ".json":
            continue
        name = path.relative_to(base)
        try:
            data = json.loads(path.read_text(encoding="utf-8"), parse_constant=lambda c: (_ for _ in ()).throw(ValueError(c)))
        except ValueError as error:
            problems.append(f"{name}: does not parse as plain JSON ({error})")
            continue
        if path.parent.name == "cases":
            wanted = MODE_CASE_KEYS if isinstance(data, dict) and data.get("kind") in MODE_KINDS else CASE_KEYS
            if set(data) != wanted:
                problems.append(f"{name}: keys {sorted(data)} are not {sorted(wanted)}")
    return problems


def check_mode_cases(base: Path):
    """Inputs-hash rules for the mode cases: the hash recomputes from the stored bytes, which are canonical JSON."""
    problems = []
    for path in _files(base):
        if path.suffix != ".json" or path.parent.name != "cases":
            continue
        name = path.relative_to(base)
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except ValueError:
            continue  # reported by check_json
        if not isinstance(data, dict) or data.get("kind") not in MODE_KINDS or set(data) != MODE_CASE_KEYS:
            continue
        canonical = data["inputs_canonical"]
        if hashlib.sha256(canonical.encode("utf-8")).hexdigest() != data["inputs_hash"]:
            problems.append(f"{name}: inputs_hash is not the SHA-256 of inputs_canonical")
        try:
            doc = json.loads(canonical, parse_constant=lambda c: (_ for _ in ()).throw(ValueError(c)))
        except ValueError as error:
            problems.append(f"{name}: inputs_canonical is not plain JSON ({error})")
            continue
        if json.dumps(doc, sort_keys=True, separators=(",", ":"), allow_nan=False) != canonical:
            problems.append(f"{name}: inputs_canonical is not canonical JSON (sorted keys, no whitespace)")
        for key in ("kind", "ref_period", "methodology_sha256"):
            if doc.get(key) != data[key]:
                problems.append(f"{name}: inputs_canonical {key} differs from the case's")
        if ("asof_date" in doc) != (data["kind"] != "official") or (data["kind"] != "official" and doc.get("asof_date") != data["asof_date"]):
            problems.append(f"{name}: inputs_canonical as-of date does not follow the rule (flash and nowcast only, equal to the case's)")
        for series_id, pairs in doc.get("series", {}).items():
            if any(not isinstance(v, str) or repr(float(v)) != v for _d, v in pairs) or pairs != sorted(pairs, key=lambda p: p[0]):
                problems.append(f"{name}: series {series_id} has a value that is not repr(float) text or is out of order")
    return problems


def check_all(base: Path):
    return (
        check_suffixes(base) + check_inputs(base) + check_expected_monthly(base) + check_json(base) + check_mode_cases(base)
    )


@pytest.fixture(scope="module")
def tier(repo_root):
    return repo_root / "tests" / "golden"


def test_every_golden_file_is_language_neutral(tier):
    assert check_all(tier) == []


def test_the_tiers_this_plan_writes_are_all_found_by_the_checks(tier):
    names = {str(p.relative_to(tier)) for p in _files(tier)}
    assert {
        "gli-v1.0/hand/inputs.csv",
        "gli-v1.0/hand/expected.json",
        "gli-v1.0/hand/methodology-toy.toml",
        "gli-v1.0/synthetic/inputs.csv",
        "gli-v1.0/synthetic/expected_monthly.csv",
        "gli-v1.0/synthetic/cases/edge-mad-zero.json",
        "gli-v1.0/synthetic/cases/edge-clip.json",
    } <= names


def test_the_expected_header_is_period_then_the_stage_columns_of_the_methodology_file(tier):
    params, _digest = load_methodology()
    with (tier / "gli-v1.0" / "synthetic" / "expected_monthly.csv").open(encoding="utf-8", newline="") as fh:
        header = next(csv.reader(fh))
    assert header == ["period"] + pipeline.stage_columns(params)
    assert header[-len(pipeline.STAGE_COLUMNS) :] == pipeline.STAGE_COLUMNS


@pytest.mark.parametrize(
    "relative, content, fragment",
    [
        ("a/notes.txt", "x", "suffix"),
        ("a/data.parquet", "x", "suffix"),
        ("a/inputs.csv", "series,obs_date,value\n", "header"),
        ("a/inputs.csv", "series_id,obs_date,value\nb,2020-01,1\na,2020-01,1\n", "not sorted"),
        ("a/inputs.csv", "series_id,obs_date,value\na,2020-01,1e5\n", "plain decimal"),
        ("a/inputs.csv", "series_id,obs_date,value\na,2020-01,NaN\n", "plain decimal"),
        ("a/expected_monthly.csv", "period," + ",".join(pipeline.STAGE_COLUMNS) + "\n2020-01," + ",".join(["nan"] * len(pipeline.STAGE_COLUMNS)) + "\n", "NaN or inf"),
        ("a/expected_monthly.csv", "period,score\n2020-01,1\n", "header"),
        ("a/x.json", "{\"a\": NaN}", "plain JSON"),
        ("a/x.json", "{not json", "plain JSON"),
        ("a/cases/c.json", "{\"case_id\": \"c\"}", "keys"),
    ],
)
def test_a_planted_bad_golden_file_fails_the_matching_check(tmp_path, relative, content, fragment):
    target = tmp_path / relative
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding="utf-8")
    problems = check_all(tmp_path)
    assert any(fragment in p for p in problems), problems


def test_a_flag_that_is_not_true_or_false_and_an_unordered_period_fail(tmp_path):
    columns = pipeline.STAGE_COLUMNS
    row = ["0.5" if goldens.column_kind(c) == "float" else ("true" if goldens.column_kind(c) == "bool" else "Neutral") for c in columns]
    header = "period," + ",".join(columns) + "\n"
    good = header + "2020-02," + ",".join(row) + "\n2020-03," + ",".join(row) + "\n"
    folder = tmp_path / "t"
    folder.mkdir()
    (folder / "expected_monthly.csv").write_text(good, encoding="utf-8")
    assert check_expected_monthly(tmp_path) == []
    (folder / "expected_monthly.csv").write_text(good.replace("true", "yes", 1), encoding="utf-8")
    assert any("not true or false" in p for p in check_expected_monthly(tmp_path))
    (folder / "expected_monthly.csv").write_text(header + "2020-03," + ",".join(row) + "\n2020-02," + ",".join(row) + "\n", encoding="utf-8")
    assert any("out-of-order" in p for p in check_expected_monthly(tmp_path))


# -- mode cases: flash, nowcast, degraded (plan 02-10) ---------------------------------------------


def _mode_case(**changes):
    canonical = json.dumps(
        {
            "asof_date": "2020-01-06",
            "kind": "flash",
            "methodology_sha256": "0" * 64,
            "ref_period": "2019-12",
            "series": {"s": [["2019-12-02", "1.5"], ["2019-12-03", "2.0"]]},
        },
        sort_keys=True,
        separators=(",", ":"),
    )
    case = {
        "case_id": "flash-2019-12",
        "kind": "flash",
        "ref_period": "2019-12",
        "asof_date": "2020-01-06",
        "label": "synthetic inputs (made up), pseudo-real-time",
        "methodology_sha256": "0" * 64,
        "inputs_canonical": canonical,
        "inputs_hash": hashlib.sha256(canonical.encode("utf-8")).hexdigest(),
        "expected": {"score": 50.0},
    }
    case.update(changes)
    return case


def _plant(tmp_path, case):
    target = tmp_path / "t" / "cases" / "c.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(goldens.dump_json(case), encoding="utf-8")


def test_a_well_formed_mode_case_passes_every_check(tmp_path):
    _plant(tmp_path, _mode_case())
    assert check_all(tmp_path) == []


@pytest.mark.parametrize(
    "changes, fragment",
    [
        ({"inputs_hash": "0" * 64}, "not the SHA-256"),
        ({"ref_period": "2019-11"}, "ref_period differs"),
        ({"asof_date": "2020-01-13"}, "as-of date does not follow"),
        ({"kind": "official"}, "as-of date does not follow"),
    ],
)
def test_a_planted_bad_mode_case_fails_the_matching_check(tmp_path, changes, fragment):
    _plant(tmp_path, _mode_case(**changes))
    assert any(fragment in p for p in check_mode_cases(tmp_path)), check_mode_cases(tmp_path)


@pytest.mark.parametrize(
    "document, fragment",
    [
        (None, "not canonical JSON"),
        ({"series": {"s": [["2019-12-02", "1.50"]]}}, "repr(float) text"),
    ],
)
def test_non_canonical_or_non_repr_inputs_bytes_fail_the_mode_case_check(tmp_path, document, fragment):
    doc = {"asof_date": "2020-01-06", "kind": "flash", "methodology_sha256": "0" * 64, "ref_period": "2019-12", "series": {}}
    if document is None:
        canonical = json.dumps(doc, sort_keys=True)  # spaces after the separators
    else:
        doc.update(document)
        canonical = json.dumps(doc, sort_keys=True, separators=(",", ":"))
    _plant(tmp_path, _mode_case(inputs_canonical=canonical, inputs_hash=hashlib.sha256(canonical.encode("utf-8")).hexdigest()))
    assert any(fragment in p for p in check_mode_cases(tmp_path)), check_mode_cases(tmp_path)


def test_the_committed_mode_cases_are_found_by_the_checks(tier):
    names = {str(p.relative_to(tier)) for p in _files(tier)}
    wanted = {
        f"gli-v1.0/{t}/cases/{case}.json"
        for t, ids in (
            ("synthetic", ("flash-2015-06", "nowcast-2015-07-13", "degraded-2015-06")),
            ("real", ("flash-2025-10", "nowcast-2025-11-17", "degraded-2025-10")),
        )
        for case in ids
    }
    assert wanted <= names
    assert check_mode_cases(tier) == []
