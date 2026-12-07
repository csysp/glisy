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

import cases as research_cases  # research/phase1/cases.py: the reference loaders of the case inputs
import goldens as research_goldens  # research/phase1/goldens.py: the reference edge signals
import pytest

from gli import golden_replay, methodology_io
from gli.core import compare, manifest, modes, pipeline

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


# -- the eight golden cases ----------------------------------------------------------------


def _leaves(where, want, got, problems):
    """Leaf-wise comparison of two JSON values: floats within the comparator tolerance, the rest exact."""
    if isinstance(want, dict) and isinstance(got, dict):
        for key in sorted(set(want) | set(got)):
            if key not in want or key not in got:
                problems.append(f"{where}.{key}: present in only one side")
            else:
                _leaves(f"{where}.{key}", want[key], got[key], problems)
    elif isinstance(want, list) and isinstance(got, list):
        if len(want) != len(got):
            problems.append(f"{where}: length {len(want)} vs {len(got)}")
            return
        for i, (a, b) in enumerate(zip(want, got, strict=False)):
            _leaves(f"{where}[{i}]", a, b, problems)
    elif isinstance(want, bool) or isinstance(got, bool) or isinstance(want, str) or isinstance(got, str):
        if want != got or type(want) is not type(got):
            problems.append(f"{where}: {want!r} vs {got!r}")
    elif isinstance(want, (int, float)) and isinstance(got, (int, float)):
        if not compare.close(got, want):
            problems.append(f"{where}: {want!r} vs {got!r}")
    elif want != got:
        problems.append(f"{where}: {want!r} vs {got!r}")


def _case_definition(tier, case_id):
    defs = research_cases.SYNTHETIC_CASES if tier == "synthetic" else research_cases.REAL_CASES
    return next(c for c in defs if c["case_id"] == case_id)


def _manifest_cases():
    with open(TIERS + "/manifest.json", encoding="utf-8") as fh:
        return json.load(fh)["cases"]


_MODE_CASES = [c for c in _manifest_cases() if "/edge-" not in c]
_EDGE_CASES = [c for c in _manifest_cases() if "/edge-" in c]


@pytest.fixture(scope="module")
def tier_obs():
    return {tier: research_cases.load_tier_observations(tier) for tier in ("synthetic", "real")}


def test_the_manifest_lists_six_mode_cases_and_two_edge_cases():
    assert len(_MODE_CASES) == 6 and len(_EDGE_CASES) == 2


@pytest.mark.parametrize("case_path", _MODE_CASES)
def test_mode_case_reproduces_from_gli_core_with_exact_inputs_hash(case_path, tiers, params, loaded, tier_obs):
    tier = case_path.split("/")[0]
    committed = json.loads((tiers / case_path).read_text(encoding="utf-8"))
    definition = _case_definition(tier, committed["case_id"])
    obs = research_cases._apply_cut(tier_obs[tier], definition.get("cut"))
    result = modes.compute_print(
        obs,
        params,
        kind=definition["kind"],
        ref_period=definition["ref_period"],
        asof=definition["asof_date"],
        methodology_sha256=loaded[1],
        availability="rules",
    )
    assert committed["methodology_sha256"] == loaded[1]
    assert result["inputs_hash"] == committed["inputs_hash"]
    assert result["inputs_canonical"] == committed["inputs_canonical"]
    assert result["label"] == modes.LABEL
    assert set(committed["expected"]) == set(research_cases.EXPECTED_KEYS)
    problems: list[str] = []
    _leaves("expected", committed["expected"], {key: result[key] for key in committed["expected"]}, problems)
    assert problems == []


@pytest.mark.parametrize("case_path", _EDGE_CASES)
def test_edge_case_reproduces_from_gli_core_score_from_signals(case_path, tiers, params):
    committed = json.loads((tiers / case_path).read_text(encoding="utf-8"))
    assert committed["x"] == research_goldens._edge_signals(committed["case_id"])  # the signals are the research case's
    scored = pipeline.score_from_signals(committed["x"], params)
    got = {
        "score": scored["score"].tolist(),
        "Z": scored["Z"].tolist(),
        "z_t": scored["z_t"].tolist(),
        "band_index": scored["band_index"].tolist(),
        "mad_zero": scored["mad_zero"].tolist(),
        "mad_zero_C": scored["mad_zero_C"].tolist(),
    }
    problems: list[str] = []
    _leaves("expected", committed["expected"], got, problems)
    assert problems == []


def test_leaf_comparison_has_teeth():
    problems: list[str] = []
    _leaves("e", {"a": [1.0, 2.0], "b": "x", "c": True}, {"a": [1.0, 2.0 + 1e-6], "b": "y", "c": False}, problems)
    assert len(problems) == 3
    problems = []
    _leaves("e", {"a": 2.0}, {"a": 2.0 * (1 + 1e-13)}, problems)
    assert problems == []


def test_compute_print_requires_an_explicit_availability(params, loaded, tier_obs):
    common = dict(kind="official", ref_period="2025-10", asof="2025-11-26", methodology_sha256=loaded[1])
    with pytest.raises(TypeError, match="availability"):
        modes.compute_print(tier_obs["real"], params, **common)
    with pytest.raises(ValueError, match="unknown availability"):
        modes.compute_print(tier_obs["real"], params, availability="vintage", **common)


def test_the_publication_filter_mis_dates_a_live_print_and_the_snapshot_switch_does_not(params, loaded, tier_obs):
    obs = tier_obs["real"]
    common = dict(kind="official", ref_period="2025-10", asof="2025-11-26", methodology_sha256=loaded[1])
    by_rules = modes.compute_print(obs, params, availability="rules", **common)
    snapshot = obs[obs["obs_date"] <= "2025-11-26"]
    by_snapshot = modes.compute_print(snapshot, params, availability="snapshot", **common)
    assert {"us_m2", "ea_m2"} <= set(by_rules["carried"])
    assert not {"us_m2", "ea_m2"} & set(by_snapshot["carried"])
    assert by_rules["label"] == modes.LABEL and by_snapshot["label"] == modes.SNAPSHOT_LABEL
    assert by_snapshot["degraded"] is False


# -- per-series digests --------------------------------------------------------------------


def _print(obs, params, sha, kind, ref, asof):
    return modes.compute_print(
        obs, params, kind=kind, ref_period=ref, asof=asof, methodology_sha256=sha, availability="rules"
    )


def test_series_digests_are_16_rows_for_official_and_22_for_flash_and_nowcast(params, loaded, tier_obs):
    obs, sha = tier_obs["real"], loaded[1]
    prints = {
        "official": _print(obs, params, sha, "official", "2025-10", "2025-11-20"),
        "flash": _print(obs, params, sha, "flash", "2025-10", "2025-11-03"),
        "nowcast": _print(obs, params, sha, "nowcast", "2025-11", "2025-11-17"),
    }
    rows = {kind: manifest.series_digests(result["inputs_canonical"]) for kind, result in prints.items()}
    assert [len(rows[k]) for k in ("official", "flash", "nowcast")] == [16, 22, 22]
    for kind in prints:
        assert [r["series_id"] for r in rows[kind]] == manifest.consumed_ids(params, kind)
    for row in rows["flash"]:
        assert set(row) == {"series_id", "n_rows", "first_obs", "last_obs", "digest"}
        assert row["n_rows"] > 0 and row["first_obs"] <= row["last_obs"] and len(row["digest"]) == 64


def test_one_changed_value_changes_exactly_that_series_digest(params, loaded, tier_obs):
    obs, sha = tier_obs["real"], loaded[1]
    base = _print(obs, params, sha, "flash", "2025-10", "2025-11-03")
    changed = obs.copy()
    hit = changed.index[(changed["series_id"] == "us_m2") & (changed["obs_date"] == "2025-09")]
    assert len(hit) == 1
    changed.loc[hit, "value"] = changed.loc[hit, "value"] + 1.0
    other = _print(changed, params, sha, "flash", "2025-10", "2025-11-03")
    a = {r["series_id"]: r["digest"] for r in manifest.series_digests(base["inputs_canonical"])}
    b = {r["series_id"]: r["digest"] for r in manifest.series_digests(other["inputs_canonical"])}
    assert [k for k in a if a[k] != b[k]] == ["us_m2"]
    assert base["inputs_hash"] != other["inputs_hash"]
