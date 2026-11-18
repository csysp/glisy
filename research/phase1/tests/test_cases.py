"""The flash, nowcast and degraded golden cases replay from the methodology file (plan 02-10; V-20, D-17, D-19, RI-2).

Every committed case is rebuilt from the recorded or synthetic inputs and compared leaf by leaf
with the shared tolerances (floats within relative 1e-9 and absolute 1e-12; lists, flags, bands
and text exactly), its inputs hash is recomputed from the stored canonical bytes, and no observation
in those bytes may be published after the case's as-of date (T-2-25, T-2-26). Research tooling,
not the ``gli`` package (K36).
"""

from __future__ import annotations

import copy
import hashlib
import json
from datetime import date
from pathlib import Path

import cases
import goldens
import pytest
from liqindex import modes
from liqio.methodology_file import load_methodology

TIERS = {"synthetic": cases.SYNTHETIC_CASES, "real": cases.REAL_CASES}
EXPECTED_FILES = {
    "synthetic": {"flash-2015-06", "nowcast-2015-07-13", "degraded-2015-06"},
    "real": {"flash-2025-10", "nowcast-2025-11-17", "degraded-2025-10"},
}
MODE_KINDS = {"flash", "nowcast", "official"}


@pytest.fixture(scope="module")
def loaded():
    return load_methodology()


@pytest.fixture(scope="module")
def params(loaded):
    return loaded[0]


@pytest.fixture(scope="module")
def digest(loaded):
    return loaded[1]


@pytest.fixture(scope="module")
def observations(params):
    return {"synthetic": cases.synthetic_obs(params), "real": cases.real_obs(params)}


def _case_dir(repo_root: Path, tier: str) -> Path:
    return repo_root / goldens.TIERS_DIR / tier / "cases"


def _committed(repo_root: Path, tier: str) -> dict[str, dict]:
    out = {}
    for path in sorted(_case_dir(repo_root, tier).glob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        if data.get("kind") in MODE_KINDS:
            out[path.stem] = data
    return out


def replay_problems(want: dict, definition: dict, obs, params, digest) -> list[str]:
    """Differences between a committed case and the case rebuilt from its definition and the inputs."""
    got = cases.build_case(definition, obs, params, digest)
    problems: list[str] = []
    goldens._compare_json(definition["case_id"], want, got, problems)
    return problems


def _all_cases():
    return [(tier, definition) for tier, definitions in TIERS.items() for definition in definitions]


# -- the committed cases ---------------------------------------------------------------------------


@pytest.mark.parametrize("tier", sorted(TIERS))
def test_each_tier_holds_exactly_its_flash_nowcast_and_degraded_cases(repo_root, tier):
    assert set(_committed(repo_root, tier)) == EXPECTED_FILES[tier]
    assert {d["case_id"] for d in TIERS[tier]} == EXPECTED_FILES[tier]
    kinds = {d["case_id"].split("-")[0]: d["kind"] for d in TIERS[tier]}
    assert kinds == {"flash": "flash", "nowcast": "nowcast", "degraded": "official"}


@pytest.mark.parametrize("tier, definition", _all_cases(), ids=lambda v: v if isinstance(v, str) else v["case_id"])
def test_every_committed_case_regenerates_to_equal_values(repo_root, params, digest, observations, tier, definition):
    want = _committed(repo_root, tier)[definition["case_id"]]
    assert replay_problems(want, definition, observations[tier], params, digest) == []


@pytest.mark.parametrize("tier, definition", _all_cases(), ids=lambda v: v if isinstance(v, str) else v["case_id"])
def test_every_inputs_hash_recomputes_from_its_canonical_bytes(repo_root, digest, tier, definition):
    case = _committed(repo_root, tier)[definition["case_id"]]
    assert hashlib.sha256(case["inputs_canonical"].encode("utf-8")).hexdigest() == case["inputs_hash"]
    doc = json.loads(case["inputs_canonical"])
    assert case["inputs_canonical"] == json.dumps(doc, sort_keys=True, separators=(",", ":"), allow_nan=False)
    assert doc["methodology_sha256"] == case["methodology_sha256"] == digest
    assert doc["kind"] == case["kind"] and doc["ref_period"] == case["ref_period"]
    assert ("asof_date" in doc) == (case["kind"] != "official")
    assert case["asof_date"] == definition["asof_date"] and case["ref_period"] == definition["ref_period"]


@pytest.mark.parametrize("tier, definition", _all_cases(), ids=lambda v: v if isinstance(v, str) else v["case_id"])
def test_no_consumed_observation_is_published_after_the_as_of_date(repo_root, params, tier, definition):
    case = _committed(repo_root, tier)[definition["case_id"]]
    asof = date.fromisoformat(case["asof_date"])
    doc = json.loads(case["inputs_canonical"])
    checked = 0
    for series_id, pairs in doc["series"].items():
        assert pairs, series_id
        for obs_date, _value in pairs:
            assert modes.published_on(series_id, obs_date, params) <= asof, (series_id, obs_date)
            checked += 1
    assert checked > 1000
    # the window is [start of month t-131, end of t], so nothing after the reference month is in it
    assert max(d[:7] for pairs in doc["series"].values() for d, _v in pairs) <= case["ref_period"]


@pytest.mark.parametrize("tier, definition", _all_cases(), ids=lambda v: v if isinstance(v, str) else v["case_id"])
def test_every_label_says_what_the_case_is(repo_root, tier, definition):
    case = _committed(repo_root, tier)[definition["case_id"]]
    if tier == "real":
        assert case["label"] == "pseudo-real-time, current vintage"
    else:
        assert case["label"].startswith("synthetic") and "pseudo-real-time" in case["label"]


# -- what each case pins ---------------------------------------------------------------------------


def _expected(repo_root, tier, case_id):
    return _committed(repo_root, tier)[case_id]["expected"]


def test_the_real_degraded_case_names_us_m2_and_ea_m2_as_carried(repo_root):
    expected = _expected(repo_root, "real", "degraded-2025-10")
    assert expected["carried"] == ["us_m2", "ea_m2"] and expected["degraded"] is True
    assert expected["yardstick_month"] is None and expected["stale"] == [] and expected["partial"] == []


def test_the_real_flash_and_nowcast_use_a_frozen_yardstick_and_name_partial_and_carried_inputs(repo_root):
    for case_id in ("flash-2025-10", "nowcast-2025-11-17"):
        expected = _expected(repo_root, "real", case_id)
        assert expected["yardstick_month"] == "2025-09" and expected["degraded"] is True
        assert expected["partial"] == ["ea_eurosystem_assets"]
        assert {"jp_boj_assets", "cn_pboc_assets", "us_m2", "ea_m2", "jp_m2", "cn_m2"} == set(expected["carried"])
        assert 0.0 < expected["fresh_weight_share"] < 1.0
        assert set(expected["variants"]) == {"w45_35_20", "equal"}


def test_the_synthetic_degraded_case_is_stale_and_carried_through_the_75_day_cut_off(repo_root, params):
    expected = _expected(repo_root, "synthetic", "degraded-2015-06")
    assert expected["stale"] == ["cn_m2"] and expected["carried"] == ["cn_m2"]
    assert expected["ages"]["cn_m2"] > params["modes"]["staleness_cutoff_days"]
    assert expected["degraded"] is True


def test_the_synthetic_flash_and_nowcast_cases_freeze_the_yardstick_at_the_latest_official_month(repo_root):
    assert _expected(repo_root, "synthetic", "flash-2015-06")["yardstick_month"] == "2015-05"
    assert _expected(repo_root, "synthetic", "nowcast-2015-07-13")["yardstick_month"] == "2015-05"


# -- the replay can fail ---------------------------------------------------------------------------


def test_a_damaged_case_makes_the_replay_report_it(repo_root, params, digest, observations):
    definition = cases.SYNTHETIC_CASES[0]
    want = copy.deepcopy(_committed(repo_root, "synthetic")[definition["case_id"]])
    obs = observations["synthetic"]
    assert replay_problems(want, definition, obs, params, digest) == []
    moved = copy.deepcopy(want)
    moved["expected"]["score"] += 1e-6
    problems = replay_problems(moved, definition, obs, params, digest)
    assert len(problems) == 1 and problems[0].startswith("flash-2015-06.expected.score: ")
    flagged = copy.deepcopy(want)
    flagged["expected"]["carried"] = flagged["expected"]["carried"][:-1]
    assert replay_problems(flagged, definition, obs, params, digest)
    tampered = copy.deepcopy(want)
    tampered["inputs_canonical"] = tampered["inputs_canonical"].replace("1", "2", 1)
    assert replay_problems(tampered, definition, obs, params, digest)
    relabelled = copy.deepcopy(want)
    relabelled["label"] = "current vintage"
    assert replay_problems(relabelled, definition, obs, params, digest)


def test_an_observation_changed_in_the_inputs_changes_the_rebuilt_hash(repo_root, params, digest, observations):
    definition = cases.SYNTHETIC_CASES[0]
    want = _committed(repo_root, "synthetic")[definition["case_id"]]
    obs = observations["synthetic"].copy()
    mask = ((obs["series_id"] == "us_tga") & (obs["obs_date"] == "2015-05-27")).to_numpy()
    assert mask.sum() == 1
    obs.loc[mask, "value"] = obs.loc[mask, "value"] * 1.000001
    problems = replay_problems(want, definition, obs, params, digest)
    assert any(p.startswith("flash-2015-06.inputs_hash") for p in problems)
