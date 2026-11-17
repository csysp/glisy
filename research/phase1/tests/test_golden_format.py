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
CASE_KEYS = {"case_id", "kind", "window", "weights", "x", "expected"}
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
        if path.parent.name == "cases" and set(data) != CASE_KEYS:
            problems.append(f"{name}: keys {sorted(data)} are not {sorted(CASE_KEYS)}")
    return problems


def check_all(base: Path):
    return check_suffixes(base) + check_inputs(base) + check_expected_monthly(base) + check_json(base)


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
