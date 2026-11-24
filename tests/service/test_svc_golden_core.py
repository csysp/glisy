"""The ported formula in ``gli.core`` reproduces every committed golden (D-06, RS-1, RI-3, RI-4).

The golden tiers (hand, synthetic, real) and the eight case files under ``tests/golden/gli-v1.0``
were produced by the frozen research copy and checked by the independent oracle. Here they are
recomputed from ``src/gli`` under the one comparator (floats within relative 1e-9 and absolute
1e-12, bands, flags, lists and inputs hashes exact). The methodology is read only through the
hash-checked loader.
"""

from __future__ import annotations

import hashlib
import json
import shutil

import pytest

from gli import golden_replay, methodology_io
from gli.core import compare

TIERS = "tests/golden/gli-v1.0"
METHODOLOGY = "methodology/gli-v1.0.toml"


@pytest.fixture(scope="module")
def tiers(pytestconfig):
    return pytestconfig.rootpath / TIERS


@pytest.fixture(scope="module")
def loaded(pytestconfig):
    return methodology_io.load_methodology(pytestconfig.rootpath / METHODOLOGY)


@pytest.fixture(scope="module")
def params(loaded):
    return loaded[0]


@pytest.fixture(scope="module")
def tier_manifest(tiers):
    return json.loads((tiers / "manifest.json").read_text(encoding="utf-8"))


# -- the methodology loader --------------------------------------------------------------


def test_methodology_loads_with_hash_check_and_matches_the_manifest(loaded, tier_manifest, pytestconfig):
    params, sha, body = loaded
    assert sha == tier_manifest["methodology_sha256"]
    assert hashlib.sha256(body).hexdigest() == sha
    assert params["meta"]["version"] == methodology_io.METHODOLOGY_VERSION
    assert body == (pytestconfig.rootpath / METHODOLOGY).read_bytes()


def test_a_methodology_copy_with_one_changed_byte_is_refused(tmp_path, pytestconfig):
    source = pytestconfig.rootpath / METHODOLOGY
    data = bytearray(source.read_bytes())
    data[-2] ^= 0x01  # flip one bit near the end; the stored hash still names the original bytes
    target = tmp_path / source.name
    target.write_bytes(bytes(data))
    shutil.copy(str(source) + ".sha256", str(target) + ".sha256")
    with pytest.raises(ValueError, match="methodology hash mismatch: gli-v1.0.toml"):
        methodology_io.load_methodology(target)


def test_a_missing_or_malformed_hash_file_is_refused(tmp_path, pytestconfig):
    source = pytestconfig.rootpath / METHODOLOGY
    target = tmp_path / source.name
    shutil.copy(source, target)
    with pytest.raises(ValueError, match="hash file missing"):
        methodology_io.load_methodology(target)
    (tmp_path / (source.name + ".sha256")).write_text("not-a-hash  gli-v1.0.toml\n", encoding="utf-8")
    with pytest.raises(ValueError, match="hash file malformed"):
        methodology_io.load_methodology(target)


def test_params_from_stored_bytes_checks_the_digest(loaded):
    params, sha, body = loaded
    assert methodology_io.params_from_body(body, sha) == params
    changed = bytearray(body)
    changed[-2] ^= 0x01
    with pytest.raises(ValueError, match="methodology hash mismatch"):
        methodology_io.params_from_body(bytes(changed), sha)


def test_the_comparator_constants_are_the_manifest_tolerances(tier_manifest):
    tol = tier_manifest["tolerances"]
    assert compare.REL_TOL == tol["rel"] == 1e-9
    assert compare.ABS_TOL == tol["abs"] == 1e-12
    assert compare.BOUNDARY_TOL == tol["display_boundary"] == 1e-9


# -- the golden tiers --------------------------------------------------------------------


def test_the_real_tier_reproduces_from_gli_core(tiers, params, tier_manifest):
    end = tier_manifest["tiers"]["real"]["last_period"]
    assert golden_replay.replay_tier(tiers / "real", params, end=end) == []


def test_the_synthetic_tier_reproduces_from_gli_core(tiers, params):
    assert golden_replay.replay_tier(tiers / "synthetic", params, end="2016-12") == []


def test_the_hand_tier_reproduces_from_gli_core(tiers):
    assert golden_replay.replay_hand(tiers / "hand") == []


def test_replay_all_is_empty_for_every_tier_and_every_manifest_file_hash(tiers, params):
    result = golden_replay.replay_all(tiers, params)
    assert sorted(result) == ["files", "hand", "real", "synthetic"]
    assert result == {"files": [], "hand": [], "real": [], "synthetic": []}


def test_a_real_expected_score_moved_by_one_millionth_is_one_problem_naming_period_and_column(tiers, params, tmp_path, tier_manifest):
    tier = tmp_path / "real"
    shutil.copytree(tiers / "real", tier)
    path = tier / "expected_monthly.csv"
    lines = path.read_text(encoding="utf-8").split("\n")
    col = lines[0].split(",").index("score")
    for i, line in enumerate(lines):
        if line.startswith("2026-09,"):
            fields = line.split(",")
            fields[col] = repr(float(fields[col]) + 1e-6)
            lines[i] = ",".join(fields)
    path.write_text("\n".join(lines), encoding="utf-8", newline="")
    problems = golden_replay.replay_tier(tier, params, end=tier_manifest["tiers"]["real"]["last_period"])
    assert len(problems) == 1
    assert problems[0].startswith("2026-09 score: expected ")


def test_a_relative_change_of_1e_13_is_inside_the_tolerance(tiers, params, tmp_path, tier_manifest):
    tier = tmp_path / "real"
    shutil.copytree(tiers / "real", tier)
    path = tier / "expected_monthly.csv"
    lines = path.read_text(encoding="utf-8").split("\n")
    col = lines[0].split(",").index("score")
    for i, line in enumerate(lines):
        if line.startswith("2026-09,"):
            fields = line.split(",")
            fields[col] = repr(float(fields[col]) * (1 + 1e-13))
            lines[i] = ",".join(fields)
    path.write_text("\n".join(lines), encoding="utf-8", newline="")
    assert golden_replay.replay_tier(tier, params, end=tier_manifest["tiers"]["real"]["last_period"]) == []


def test_a_changed_input_value_is_caught_by_the_replay(tiers, params, tmp_path, tier_manifest):
    tier = tmp_path / "real"
    shutil.copytree(tiers / "real", tier)
    path = tier / "inputs.csv"
    lines = path.read_text(encoding="utf-8").split("\n")
    for i, line in enumerate(lines):
        if line.startswith("us_m2,2026-08"):
            sid, day, value = line.split(",")
            lines[i] = f"{sid},{day},{float(value) * 1.01!r}"
            break
    else:  # pragma: no cover - the tier always holds this month
        raise AssertionError("no us_m2 2026-08 row in the real tier")
    path.write_text("\n".join(lines), encoding="utf-8", newline="")
    assert golden_replay.replay_tier(tier, params, end=tier_manifest["tiers"]["real"]["last_period"]) != []
