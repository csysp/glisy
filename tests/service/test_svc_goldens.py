"""The golden tiers reproduced through the service core ``gli.core`` (plan 04-04; exit test, first half).

Every expected value is read from ``tests/golden/gli-v1.0`` at test time, never typed here. Floats
are compared with ``gli.core.compare`` (the tolerances in the manifest); bands, flags, lists,
display text and inputs hashes are compared as written. The tests take the repository root from
``pytestconfig.rootpath`` and import no conftest fixture.

Research modules are used only to build the same observations the golden case files were built
from (``cases``) and to cross-check the local record typing rule (``goldens``); the formula under
test is always ``gli.core``.
"""

from __future__ import annotations

import csv
import hashlib
import json
import shutil
from typing import Any

import cases
import goldens
import pandas as pd
import pytest

from gli.core import compare, modes, pipeline
from gli.core.methodology import MethodologyError, load_methodology

GOLDEN = "tests/golden/gli-v1.0"
FLAG_COLUMNS = ("mad_zero1", "mad_zero2", "mad_zero3", "mad_zeroC", "official", "weight_sensitive")


@pytest.fixture(scope="module")
def root(pytestconfig):
    return pytestconfig.rootpath


@pytest.fixture(scope="module")
def golden(root):
    return root / GOLDEN


@pytest.fixture(scope="module")
def manifest(golden):
    return json.loads((golden / "manifest.json").read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def loaded(root):
    """``(params, sha256)`` of methodology/gli-v1.0.toml through the service loader (hash checked)."""
    return load_methodology(root / "methodology" / "gli-v1.0.toml")


@pytest.fixture(scope="module")
def params(loaded):
    return loaded[0]


@pytest.fixture(scope="module")
def digest(loaded):
    return loaded[1]


# -- helpers ----------------------------------------------------------------------------


def _column_kind(name):
    """``bool`` for the flags, ``text`` for bands and the display, else ``float`` (the golden CSV typing rule)."""
    if name in FLAG_COLUMNS:
        return "bool"
    if name in ("band", "display") or name.startswith("band_"):
        return "text"
    return "float"


def _records(frame):
    """``{period: {column: float | bool | str | None}}`` from a ``compute_monthly`` frame.

    NaN is None; a flag of a month whose window is not complete (``score`` missing) is None because it
    is undefined there (comparing the frame without this rule gives 131 false mismatches on the real tier).
    """
    out = {}
    columns = list(frame.columns)
    for period, row in zip(frame.index, frame.itertuples(index=False, name=None)):
        raw = dict(zip(columns, row))
        has_window = not pd.isna(raw["score"])
        typed: dict[str, Any] = {}
        for name in columns:
            value = raw[name]
            kind = _column_kind(name)
            if kind == "bool":
                typed[name] = bool(value) if has_window else None
            elif pd.isna(value):
                typed[name] = None
            elif kind == "float":
                typed[name] = float(value)
            else:
                typed[name] = str(value)
        out[str(period)] = typed
    return out


def _read_inputs(path):
    """Long-format observations ``series_id, obs_date, value`` of an ``inputs.csv``."""
    with open(path, encoding="utf-8", newline="") as fh:
        rows = [(rec["series_id"], rec["obs_date"], float(rec["value"])) for rec in csv.DictReader(fh)]
    return pd.DataFrame.from_records(rows, columns=["series_id", "obs_date", "value"])


def _read_expected(path):
    """``expected_monthly.csv`` as ``{period: {column: typed value}}`` (an empty field is None)."""
    out = {}
    with open(path, encoding="utf-8", newline="") as fh:
        reader = csv.reader(fh)
        header = next(reader)
        for fields in reader:
            assert len(fields) == len(header), f"{path}: row of {len(fields)} fields, header of {len(header)}"
            row: dict[str, Any] = {}
            for name, text in zip(header[1:], fields[1:]):
                kind = _column_kind(name)
                if text == "":
                    row[name] = None
                elif kind == "bool":
                    assert text in ("true", "false"), f"{path}: {name} holds {text!r}"
                    row[name] = text == "true"
                elif kind == "float":
                    row[name] = float(text)
                else:
                    row[name] = text
            out[fields[0]] = row
    return out


def _monthly_mismatches(expected, actual):
    """``["<period> <column>: expected e got a", ...]`` over every period and column; the comparator is ``gli.core.compare``."""
    problems: list[str] = []
    if list(expected) != list(actual):
        return [f"periods differ: expected {len(expected)} rows, got {len(actual)}"]
    for period, want in expected.items():
        got = actual[period]
        columns = list(want)
        exact_keys = [c for c in columns if _column_kind(c) != "float"]
        float_keys = [c for c in columns if _column_kind(c) == "float"]
        if columns != list(got):
            problems.append(f"{period}: columns differ")
            continue
        problems += [f"{period} {m}" for m in compare.compare_rows(want, got, exact_keys=exact_keys, float_keys=float_keys)]
    return problems


# -- tracer: the real tier and one real case ----------------------------------------------


def test_the_local_record_typing_rule_equals_the_research_one(root, params):
    obs = _read_inputs(root / GOLDEN / "real" / "inputs.csv")
    frame = pipeline.compute_monthly(obs, params, end="2026-09")
    ours = _records(frame)
    theirs = dict(goldens.frame_to_records(frame))
    assert ours == theirs
    # the rule is not vacuous: before the first complete window the flags are None, not False
    assert ours["2003-06"]["official"] is None and ours["2013-12"]["official"] is False


def test_real_tier_reproduces(golden, manifest, params):
    assert manifest["tolerances"] == {"abs": compare.ABS_TOL, "rel": compare.REL_TOL, "display_boundary": compare.BOUNDARY_TOL}
    tier = manifest["tiers"]["real"]
    obs = _read_inputs(golden / tier["inputs"])
    frame = pipeline.compute_monthly(obs, params, end=tier["history_end"])
    expected = _read_expected(golden / tier["expected"])
    assert len(expected) == 285 and next(iter(expected)) == tier["first_period"] and list(expected)[-1] == tier["last_period"]
    assert _monthly_mismatches(expected, _records(frame)) == []


def _case_file(golden, tier, case_id):
    return json.loads((golden / tier / "cases" / f"{case_id}.json").read_text(encoding="utf-8"))


def _print_for(case, tier, params, digest):
    """The print of ``case`` (a definition from ``cases``) through ``gli.core.modes.compute_print``."""
    obs = cases.load_tier_observations(tier)
    return modes.compute_print(
        cases._apply_cut(obs, case.get("cut")),
        params,
        kind=case["kind"],
        ref_period=case["ref_period"],
        asof=case["asof_date"],
        methodology_sha256=digest,
    )


def test_real_flash_case_reproduces(golden, manifest, params, digest):
    case = next(c for c in cases.REAL_CASES if c["case_id"] == "flash-2025-10")
    committed = _case_file(golden, "real", "flash-2025-10")
    result = _print_for(case, "real", params, digest)
    assert result["inputs_canonical"] == committed["inputs_canonical"]
    assert result["inputs_hash"] == committed["inputs_hash"]
    assert committed["methodology_sha256"] == digest
    for field in manifest["exact_fields"]:
        if field in committed["expected"]:
            assert result[field] == committed["expected"][field], field
    assert compare.display_equal(committed["expected"]["display"], result["score"])
    assert compare.close(result["score"], committed["expected"]["score"])
    assert compare.close(result["fresh_weight_share"], committed["expected"]["fresh_weight_share"])


# -- the manifest, the methodology file and the loader -----------------------------------


def _sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_every_manifest_file_has_its_listed_digest_and_no_stray_file_exists(golden, manifest):
    for relative, listed in manifest["files"].items():
        assert _sha256(golden / relative) == listed, relative
    on_disk = {p.relative_to(golden).as_posix() for p in golden.rglob("*") if p.is_file()}
    assert on_disk == set(manifest["files"]) | {"manifest.json"}


def test_the_golden_methodology_digest_is_the_stored_one_and_the_loader_returns_it(root, golden, manifest, digest):
    sidecar = (root / "methodology" / "gli-v1.0.toml.sha256").read_text(encoding="utf-8").split()[0]
    assert digest == sidecar == manifest["methodology_sha256"] == _sha256(golden / "methodology.toml")
    assert (golden / "methodology.toml").read_bytes() == (root / "methodology" / "gli-v1.0.toml").read_bytes()
    assert digest.startswith("829b5693")


def test_a_methodology_copy_with_one_changed_byte_is_refused(root, tmp_path):
    source = root / "methodology" / "gli-v1.0.toml"
    data = source.read_bytes()
    index = data.index(b"version")
    damaged = data[:index] + bytes([data[index] ^ 1]) + data[index + 1 :]
    (tmp_path / "gli-v1.0.toml").write_bytes(damaged)
    (tmp_path / "gli-v1.0.toml.sha256").write_bytes((root / "methodology" / "gli-v1.0.toml.sha256").read_bytes())
    with pytest.raises(MethodologyError) as refused:
        load_methodology(tmp_path / "gli-v1.0.toml")
    message = str(refused.value)
    assert "hash mismatch" in message and str(tmp_path / "gli-v1.0.toml") in message
    assert data[index : index + 40].decode("utf-8") not in message  # names the mismatch, never the contents
    # the untouched copy loads, so the refusal above is the one changed byte and nothing else
    (tmp_path / "gli-v1.0.toml").write_bytes(data)
    assert load_methodology(tmp_path / "gli-v1.0.toml")[1] == _sha256(source)
    # a missing or malformed sidecar is refused too
    (tmp_path / "gli-v1.0.toml.sha256").write_text("not a digest\n", encoding="utf-8")
    with pytest.raises(MethodologyError, match="malformed"):
        load_methodology(tmp_path / "gli-v1.0.toml")
    (tmp_path / "gli-v1.0.toml.sha256").unlink()
    with pytest.raises(MethodologyError, match="missing"):
        load_methodology(tmp_path / "gli-v1.0.toml")


# -- the synthetic tier and the hand tier ------------------------------------------------


def test_the_synthetic_tier_reproduces(golden, manifest, params):
    tier = manifest["tiers"]["synthetic"]
    obs = _read_inputs(golden / tier["inputs"])
    frame = pipeline.compute_monthly(obs, params, end=tier["last_period"])
    expected = _read_expected(golden / tier["expected"])
    assert len(expected) == 168
    assert _monthly_mismatches(expected, _records(frame)) == []


def _hand_mismatches(base):
    """Differences between the formula on the toy methodology and ``hand/expected.json`` under ``base``."""
    toy, _digest = load_methodology(base / "hand" / "methodology-toy.toml", check_hash=False, require_modes=False)
    expected = json.loads((base / "hand" / "expected.json").read_text(encoding="utf-8"))
    obs = _read_inputs(base / "hand" / "inputs.csv")
    records = _records(pipeline.compute_monthly(obs, toy, end="2020-09"))
    problems: list[str] = []
    checked = 0
    for group in ("months", "support_months"):
        for month, entries in expected[group].items():
            want = {name: entry["value"] for name, entry in entries.items()}
            exact_keys = [c for c in want if _column_kind(c) != "float"]
            float_keys = [c for c in want if _column_kind(c) == "float"]
            checked += len(want)
            problems += [f"{month} {m}" for m in compare.compare_rows(want, records[month], exact_keys=exact_keys, float_keys=float_keys)]
    assert checked > 50  # the comparison is not vacuous
    return problems


def test_the_hand_tier_reproduces_with_the_toy_methodology_and_a_changed_value_is_found(golden, tmp_path):
    assert _hand_mismatches(golden) == []
    shutil.copytree(golden / "hand", tmp_path / "hand")
    path = tmp_path / "hand" / "expected.json"
    damaged = json.loads(path.read_text(encoding="utf-8"))
    damaged["months"]["2020-07"]["Z"]["value"] += 1e-6
    path.write_text(json.dumps(damaged), encoding="utf-8")
    problems = _hand_mismatches(tmp_path)
    assert len(problems) == 1 and problems[0].startswith("2020-07 Z: expected ")


# -- the eight cases -------------------------------------------------------------------


def _compare_json(where, want, got, problems):
    """Leaf-wise comparison: floats through ``compare.close``; strings, flags, integers, None and list lengths exactly."""
    if isinstance(want, dict) and isinstance(got, dict):
        for key in sorted(set(want) | set(got)):
            if key not in want or key not in got:
                problems.append(f"{where}.{key}: present in only one of committed and computed")
            else:
                _compare_json(f"{where}.{key}", want[key], got[key], problems)
    elif isinstance(want, list) and isinstance(got, list):
        if len(want) != len(got):
            problems.append(f"{where}: committed length {len(want)}, computed {len(got)}")
            return
        for i, (a, b) in enumerate(zip(want, got)):
            _compare_json(f"{where}[{i}]", a, b, problems)
    elif want is None or got is None or isinstance(want, (bool, str)) or isinstance(got, (bool, str)):
        if want != got or type(want) is not type(got):
            problems.append(f"{where}: committed {want!r}, computed {got!r}")
    elif isinstance(want, int) and isinstance(got, int):
        if want != got:
            problems.append(f"{where}: committed {want!r}, computed {got!r}")
    elif isinstance(want, (int, float)) and isinstance(got, (int, float)):
        if not compare.close(got, want):
            problems.append(f"{where}: committed {want!r}, computed {got!r}")
    else:
        problems.append(f"{where}: committed {want!r}, computed {got!r}: not comparable")


def _case_mismatches(committed, result, exact_fields, digest):
    """Differences between a committed case file and a ``compute_print`` result (empty when it reproduces)."""
    problems: list[str] = []
    for key in ("inputs_canonical", "inputs_hash"):
        if committed[key] != result[key]:
            problems.append(f"{key}: committed and computed differ")
    if committed["methodology_sha256"] != digest:
        problems.append("methodology_sha256: committed and loaded differ")
    expected = committed["expected"]
    _compare_json("expected", expected, {key: result[key] for key in expected}, problems)
    for field in exact_fields:  # the exact fields once more, strictly, so a float-typed edit cannot hide in tolerance
        if field in expected and expected[field] != result[field]:
            problems.append(f"expected.{field}: committed {expected[field]!r}, computed {result[field]!r} (exact field)")
    if not compare.display_equal(expected["display"], result["score"]):
        problems.append(f"expected.display: committed {expected['display']!r}, computed score {result['score']!r}")
    return problems


@pytest.fixture(scope="module")
def tier_observations():
    return {tier: cases.load_tier_observations(tier) for tier in ("synthetic", "real")}


@pytest.fixture(scope="module")
def prints(tier_observations, params, digest):
    """Every mode case of both tiers computed once through ``gli.core.modes.compute_print``."""
    out = {}
    for tier, definitions in (("synthetic", cases.SYNTHETIC_CASES), ("real", cases.REAL_CASES)):
        for case in definitions:
            obs = cases._apply_cut(tier_observations[tier], case.get("cut"))
            out[(tier, case["case_id"])] = modes.compute_print(
                obs, params, kind=case["kind"], ref_period=case["ref_period"], asof=case["asof_date"], methodology_sha256=digest
            )
    return out


MODE_CASES = [("real", c["case_id"]) for c in cases.REAL_CASES] + [("synthetic", c["case_id"]) for c in cases.SYNTHETIC_CASES]


def test_the_six_mode_cases_are_the_committed_ones(golden, manifest):
    committed = sorted(p.relative_to(golden).as_posix() for p in golden.glob("*/cases/*.json") if not p.name.startswith("edge-"))
    assert committed == sorted(f"{tier}/cases/{case_id}.json" for tier, case_id in MODE_CASES)
    assert set(committed) <= set(manifest["cases"])


@pytest.mark.parametrize(("tier", "case_id"), MODE_CASES)
def test_each_mode_case_reproduces_through_compute_print(golden, manifest, digest, prints, tier, case_id):
    committed = _case_file(golden, tier, case_id)
    assert _case_mismatches(committed, prints[(tier, case_id)], manifest["exact_fields"], digest) == []


@pytest.mark.parametrize("case_id", goldens.EDGE_CASES)
def test_each_edge_case_reproduces_through_score_from_signals(golden, params, case_id):
    committed = _case_file(golden, "synthetic", case_id)
    assert committed["kind"] == "signals" and committed["window"] == params["normalisation"]["window"]
    scored = pipeline.score_from_signals(committed["x"], params)
    got = {key: scored[key].tolist() for key in committed["expected"]}
    problems: list[str] = []
    _compare_json("expected", committed["expected"], got, problems)
    assert problems == []
    assert len(committed["expected"]["score"]) == 6  # six windows: the comparison is not vacuous


def test_the_nowcast_flash_and_degraded_cases_carry_their_fields(golden, prints):
    nowcast = _case_file(golden, "real", "nowcast-2025-11-17")["expected"]
    result = prints[("real", "nowcast-2025-11-17")]
    assert nowcast["carried"] and result["carried"] == nowcast["carried"]
    assert 0.0 < nowcast["fresh_weight_share"] < 1.0 and compare.close(result["fresh_weight_share"], nowcast["fresh_weight_share"])
    assert result["partial"] == nowcast["partial"] and result["stale"] == nowcast["stale"] and result["degraded"] is True

    degraded = _case_file(golden, "real", "degraded-2025-10")["expected"]
    result = prints[("real", "degraded-2025-10")]
    assert {"us_m2", "ea_m2"} <= set(degraded["carried"])
    assert result["carried"] == degraded["carried"] and result["partial"] == degraded["partial"]
    assert result["degraded"] is True and result["kind"] == "official" and result["yardstick"] is None

    flash = _case_file(golden, "real", "flash-2025-10")["expected"]
    result = prints[("real", "flash-2025-10")]
    assert result["carried"] == flash["carried"] and result["partial"] == flash["partial"]
    assert result["yardstick_month"] == flash["yardstick_month"] and result["yardstick"] is not None

    stale = _case_file(golden, "synthetic", "degraded-2015-06")["expected"]
    assert stale["stale"] and prints[("synthetic", "degraded-2015-06")]["stale"] == stale["stale"]


# -- planted damage -----------------------------------------------------------------------


def test_a_monthly_value_moved_by_one_millionth_is_named_and_one_by_1e_13_is_not(golden, tmp_path, params):
    folder = tmp_path / "synthetic"
    folder.mkdir()
    for name in ("inputs.csv", "expected_monthly.csv"):
        shutil.copy(golden / "synthetic" / name, folder / name)
    frame = pipeline.compute_monthly(_read_inputs(folder / "inputs.csv"), params, end="2016-12")
    actual = _records(frame)

    path = folder / "expected_monthly.csv"
    lines = path.read_text(encoding="utf-8").split("\n")
    header = lines[0].split(",")
    column = header.index("score")
    original = next(line for line in lines if line.startswith("2014-06,"))

    def edit(delta):
        fields = original.split(",")
        fields[column] = repr(float(fields[column]) + delta)
        rewritten = [",".join(fields) if line == original else line for line in lines]
        path.write_text("\n".join(rewritten), encoding="utf-8", newline="")
        return _monthly_mismatches(_read_expected(path), actual)

    problems = edit(1e-6)
    assert len(problems) == 1 and problems[0].startswith("2014-06 score: expected ")
    assert edit(1e-13) == []  # inside the stated tolerance
    assert edit(0.0) == []


def test_a_changed_band_or_hash_in_a_copied_case_is_named_and_a_changed_input_changes_the_hash(
    golden, manifest, tier_observations, params, digest, prints, tmp_path
):
    source = golden / "real" / "cases" / "flash-2025-10.json"
    (tmp_path / "flash.json").write_bytes(source.read_bytes())
    copied = json.loads((tmp_path / "flash.json").read_text(encoding="utf-8"))
    result = prints[("real", "flash-2025-10")]
    exact = manifest["exact_fields"]
    assert _case_mismatches(copied, result, exact, digest) == []

    copied["expected"]["band"] = "Crunch" if copied["expected"]["band"] != "Crunch" else "Neutral"
    copied["expected"]["carried"].append("us_tga")
    copied["inputs_hash"] = "0" * 64
    problems = _case_mismatches(copied, result, exact, digest)
    assert any(p.startswith("expected.band: ") for p in problems)
    assert any(p.startswith("expected.carried: committed length") for p in problems)
    assert any(p.startswith("inputs_hash: ") for p in problems)

    # one changed input value (one observation inside the hashed window) changes the canonical text and the hash
    body = json.loads(result["inputs_canonical"])
    series_id = next(sid for sid, pairs in sorted(body["series"].items()) if pairs)
    obs_date, text = body["series"][series_id][-1]
    obs = tier_observations["real"].copy()
    row = (obs["series_id"] == series_id) & (obs["obs_date"] == obs_date)
    assert int(row.sum()) == 1 and repr(float(obs.loc[row, "value"].iloc[0])) == text
    obs.loc[row, "value"] = float(text) * 1.000001
    case = next(c for c in cases.REAL_CASES if c["case_id"] == "flash-2025-10")
    changed = modes.compute_print(
        obs, params, kind=case["kind"], ref_period=case["ref_period"], asof=case["asof_date"], methodology_sha256=digest
    )
    assert changed["inputs_hash"] != result["inputs_hash"] and changed["inputs_canonical"] != result["inputs_canonical"]
    assert json.loads(changed["inputs_canonical"])["series"][series_id][-1][0] == obs_date
