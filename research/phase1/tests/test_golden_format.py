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
CASE_KEYS = {"case_id", "kind", "window", "weights", "x", "expected"}  # signal-level cases (plan 02-08)
MODE_CASE_KEYS = {  # flash, nowcast and degraded cases with their inputs-hash bytes (plan 02-10)
    "case_id", "kind", "ref_period", "asof_date", "label", "methodology_sha256", "inputs_canonical", "inputs_hash", "expected",
}  # fmt: skip
MODE_KINDS = {"flash", "nowcast", "official"}
TIER = "tests/golden/gli-v1.0"
REAL_PLAIN = re.compile(r"^-?[0-9]+(\.[0-9]+)?$")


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
            elif wanted is MODE_CASE_KEYS and hashlib.sha256(data["inputs_canonical"].encode("utf-8")).hexdigest() != data["inputs_hash"]:
                problems.append(f"{name}: inputs_hash is not the SHA-256 of inputs_canonical")
    return problems


def check_real_inputs(base: Path):
    """``real/inputs.csv`` holds exactly the frozen series, once each (plan 02-13, K37)."""
    problems = []
    for path in _files(base):
        if path.name != "inputs.csv" or path.parent.name != "real":
            continue
        name = path.relative_to(base)
        with path.open(encoding="utf-8", newline="") as fh:
            reader = csv.reader(fh)
            next(reader, None)
            seen = []
            for row in reader:
                if not seen or seen[-1] != row[0]:
                    seen.append(row[0])
                if not REAL_PLAIN.match(row[2]):
                    problems.append(f"{name}: value {row[2]!r} in {row[:2]} is not a plain decimal as published")
                    break
        if sorted(seen) != sorted(set(seen)) or set(seen) != set(goldens.REAL_SERIES):
            problems.append(f"{name}: series ids {sorted(set(seen))} are not exactly the frozen set")
    return problems


def check_real_expected(base: Path):
    """``real/expected_monthly.csv`` has the header ``period`` plus the stage columns and consecutive months."""
    problems = []
    params, _digest = load_methodology()
    for path in _files(base):
        if path.name != "expected_monthly.csv" or path.parent.name != "real":
            continue
        name = path.relative_to(base)
        with path.open(encoding="utf-8", newline="") as fh:
            reader = csv.reader(fh)
            header = next(reader)
            periods = [row[0] for row in reader]
        if header != ["period"] + pipeline.stage_columns(params):
            problems.append(f"{name}: header is not 'period' plus the stage columns of the methodology file")
        months = [(int(p[:4]), int(p[5:7])) for p in periods]
        if not months or any((y * 12 + m) != (months[0][0] * 12 + months[0][1]) + i for i, (y, m) in enumerate(months)):
            problems.append(f"{name}: months are not consecutive")
    return problems


def check_case_form(base: Path):
    """Every case file is ``dump_json`` text; the canonical inputs of a mode case are sorted-key JSON without whitespace."""
    problems = []
    for path in _files(base):
        if path.suffix != ".json" or path.parent.name != "cases":
            continue
        name = path.relative_to(base)
        text = path.read_text(encoding="utf-8")
        try:
            data = json.loads(text)
        except ValueError:
            continue  # check_json reports it
        if text != goldens.dump_json(data):
            problems.append(f"{name}: not canonical JSON (indent 2, sorted keys, one final newline)")
        if isinstance(data, dict) and isinstance(data.get("inputs_canonical"), str):
            canonical = data["inputs_canonical"]
            try:
                again = json.dumps(json.loads(canonical), sort_keys=True, separators=(",", ":"), allow_nan=False)
            except ValueError:
                problems.append(f"{name}: inputs_canonical is not plain JSON")
                continue
            if again != canonical or re.search(r"\s", canonical):
                problems.append(f"{name}: inputs_canonical is not sorted-key JSON without whitespace")
    return problems


def check_all(base: Path):
    return (
        check_suffixes(base)
        + check_inputs(base)
        + check_expected_monthly(base)
        + check_json(base)
        + check_real_inputs(base)
        + check_real_expected(base)
        + check_case_form(base)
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
        # plan 02-13
        "gli-v1.0/manifest.json",
        "gli-v1.0/methodology.toml",
        "gli-v1.0/real/inputs.csv",
        "gli-v1.0/real/expected_monthly.csv",
        "gli-v1.0/real/cases/flash-2025-10.json",
        "gli-v1.0/real/cases/nowcast-2025-11-17.json",
        "gli-v1.0/real/cases/degraded-2025-10.json",
        "gli-v1.0/synthetic/cases/flash-2015-06.json",
        "gli-v1.0/synthetic/cases/nowcast-2015-07-13.json",
        "gli-v1.0/synthetic/cases/degraded-2015-06.json",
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


def test_a_mode_case_is_checked_for_its_keys_and_for_the_hash_of_its_bytes(tmp_path):
    canonical = '{"series":{}}'
    case = {
        "case_id": "c", "kind": "flash", "ref_period": "2015-06", "asof_date": "2015-07-06", "label": "x",
        "methodology_sha256": "0" * 64, "inputs_canonical": canonical, "inputs_hash": hashlib.sha256(canonical.encode("utf-8")).hexdigest(),
        "expected": {},
    }  # fmt: skip
    folder = tmp_path / "t" / "cases"
    folder.mkdir(parents=True)
    (folder / "c.json").write_text(goldens.dump_json(case), encoding="utf-8")
    assert check_all(tmp_path) == []
    (folder / "c.json").write_text(goldens.dump_json(dict(case, inputs_hash="1" * 64)), encoding="utf-8")
    assert any("SHA-256 of inputs_canonical" in p for p in check_all(tmp_path))
    missing = {k: v for k, v in case.items() if k != "label"}
    (folder / "c.json").write_text(goldens.dump_json(missing), encoding="utf-8")
    assert any("keys" in p for p in check_all(tmp_path))


# -- plan 02-13: the real tier and the case files ---------------------------------------


def test_the_real_tier_files_follow_the_format_rules(tier):
    base = tier / "gli-v1.0"
    assert check_real_inputs(tier) == [] and check_real_expected(tier) == [] and check_case_form(tier) == []
    with (base / "real" / "expected_monthly.csv").open(encoding="utf-8", newline="") as fh:
        header = next(csv.reader(fh))
    params, _digest = load_methodology()
    assert header == ["period"] + pipeline.stage_columns(params) and header[-len(pipeline.STAGE_COLUMNS) :] == pipeline.STAGE_COLUMNS


def test_the_real_inputs_hold_the_frozen_series_in_plain_decimal_text_as_recorded(tier, repo_root):
    from liqio import inputs as recorded

    rows = {}
    with (tier / "gli-v1.0" / "real" / "inputs.csv").open(encoding="utf-8", newline="") as fh:
        reader = csv.reader(fh)
        assert next(reader) == ["series_id", "obs_date", "value"]
        for series_id, obs_date, value in reader:
            rows.setdefault(series_id, []).append((obs_date, value))
    assert sorted(rows) == sorted(goldens.REAL_SERIES)
    for series_id, got in rows.items():
        # the value text as published, untouched
        assert got == recorded.read_series(series_id, directory=repo_root / recorded.INPUTS_DIR), series_id


def test_every_committed_case_file_has_its_keys_a_matching_hash_and_canonical_form(tier):
    paths = sorted((tier / "gli-v1.0").glob("*/cases/*.json"))
    assert len(paths) == 8
    mode = 0
    for path in paths:
        data = json.loads(path.read_text(encoding="utf-8"))
        if data["kind"] in MODE_KINDS:
            mode += 1
            assert set(data) == MODE_CASE_KEYS, path.name
            assert hashlib.sha256(data["inputs_canonical"].encode("utf-8")).hexdigest() == data["inputs_hash"], path.name
            assert data["methodology_sha256"] == hashlib.sha256((tier / "gli-v1.0" / "methodology.toml").read_bytes()).hexdigest()
        else:
            assert set(data) == CASE_KEYS, path.name
    assert mode == 6


@pytest.mark.parametrize(
    "relative, content, fragment",
    [
        ("a/real/inputs.csv", "series_id,obs_date,value\nRRPONTSYD,2020-01-02,1.1\n", "frozen set"),
        ("a/real/inputs.csv", "series_id,obs_date,value\nDEXUSEU,2020-01-02,1e0\n", "plain decimal"),
        ("a/real/expected_monthly.csv", "period,score\n2020-01,1\n", "stage columns"),
    ],
)
def test_a_planted_bad_real_file_fails_the_matching_check(tmp_path, relative, content, fragment):
    target = tmp_path / relative
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding="utf-8")
    assert any(fragment in p for p in check_all(tmp_path)), check_all(tmp_path)


def test_the_real_rules_apply_to_a_folder_named_real_only(tmp_path):
    target = tmp_path / "a" / "inputs.csv"
    target.parent.mkdir()
    target.write_text("series_id,obs_date,value\nDEXUSEU,2020-01-02,1.1\n", encoding="utf-8")
    assert check_all(tmp_path) == []


def test_a_real_expected_file_with_a_missing_month_is_found(tmp_path):
    params, _digest = load_methodology()
    columns = ["period"] + pipeline.stage_columns(params)
    folder = tmp_path / "real"
    folder.mkdir()
    (folder / "expected_monthly.csv").write_text(",".join(columns) + "\n2020-01\n2020-03\n", encoding="utf-8")
    assert any("not consecutive" in p for p in check_real_expected(tmp_path))


def test_a_case_file_that_is_not_canonical_json_or_has_loose_canonical_inputs_is_found(tmp_path):
    canonical = '{"series":{}}'
    case = {
        "case_id": "c", "kind": "flash", "ref_period": "2015-06", "asof_date": "2015-07-06", "label": "x",
        "methodology_sha256": "0" * 64, "inputs_canonical": canonical, "inputs_hash": hashlib.sha256(canonical.encode("utf-8")).hexdigest(),
        "expected": {},
    }  # fmt: skip
    folder = tmp_path / "t" / "cases"
    folder.mkdir(parents=True)
    (folder / "c.json").write_text(json.dumps(case, indent=2, sort_keys=True), encoding="utf-8")  # no final newline
    assert any("not canonical JSON" in p for p in check_all(tmp_path))
    for loose in ('{"series": {}}', '{"b":1,"a":2}'):
        edited = dict(case, inputs_canonical=loose, inputs_hash=hashlib.sha256(loose.encode("utf-8")).hexdigest())
        (folder / "c.json").write_text(goldens.dump_json(edited), encoding="utf-8")
        assert any("without whitespace" in p for p in check_all(tmp_path)), loose
