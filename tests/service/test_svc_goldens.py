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
import json

import cases
import goldens
import pandas as pd
import pytest
from gli.core import compare, modes, pipeline
from gli.core.methodology import load_methodology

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
        typed = {}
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
            row = {}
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
    problems = []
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
    assert len(expected) == 285 and list(expected)[0] == tier["first_period"] and list(expected)[-1] == tier["last_period"]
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
