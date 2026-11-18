"""Replay of the committed mode cases and their inputs hashes (plan 02-10; V-20, D-17, D-19, RI-2, T-2-25, T-2-26).

Each committed case file (flash, nowcast and degraded; synthetic and real) is rebuilt with
``cases.build_case`` from the inputs and compared: strings, flags and lists exactly, floats with the
shared comparator's tolerances (relative 1e-9, absolute 1e-12). The inputs hash is recomputed from
the stored canonical bytes, and no observation in those bytes may have a publication date after the
case's as-of date. The helper functions take a case as a dict so planted damage shows that each check
can fail. Research tooling, not the ``gli`` package (K36).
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

NINE_KEYS = {
    "case_id", "kind", "ref_period", "asof_date", "label", "methodology_sha256", "inputs_canonical", "inputs_hash", "expected",
}  # fmt: skip
TIER_CASES = {"synthetic": cases.SYNTHETIC_CASES, "real": cases.REAL_CASES}
REAL_LABEL = "pseudo-real-time, current vintage"


@pytest.fixture(scope="module")
def methodology():
    return load_methodology()


@pytest.fixture(scope="module")
def observations():
    return {tier: cases.load_tier_observations(tier) for tier in TIER_CASES}


def _path(repo_root, tier, case):
    return repo_root / goldens.TIERS_DIR / tier / "cases" / f"{case['case_id']}.json"


def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _all(repo_root):
    return [(tier, case, _path(repo_root, tier, case)) for tier, listed in TIER_CASES.items() for case in listed]


# -- the checks (functions of one case) ---------------------------------------------


def replay_problems(case, committed, obs, params, digest, tier):
    """Differences between a committed case and the case rebuilt from ``obs`` (empty means it replays)."""
    rebuilt = cases.build_case(case, obs, params, digest, tier=tier)
    problems = []
    goldens._compare_json(committed.get("case_id", "?"), committed, rebuilt, problems)
    return problems


def hash_problems(committed):
    """The inputs hash is the SHA-256 of the UTF-8 bytes of ``inputs_canonical``."""
    actual = hashlib.sha256(committed["inputs_canonical"].encode("utf-8")).hexdigest()
    return [] if actual == committed["inputs_hash"] else [f"inputs_hash {committed['inputs_hash']} but the bytes hash to {actual}"]


def canonical_problems(committed, digest):
    """The canonical bytes are sorted-key, whitespace-free JSON with the five documented keys and repr floats."""
    text = committed["inputs_canonical"]
    body = json.loads(text)
    problems = []
    if json.dumps(body, sort_keys=True, separators=(",", ":"), ensure_ascii=True) != text:
        problems.append("canonical bytes are not sorted-key JSON without whitespace")
    if set(body) != {"methodology_sha256", "kind", "ref_period", "asof_date", "series"}:
        problems.append(f"canonical keys are {sorted(body)}")
        return problems
    if body["methodology_sha256"] != digest or committed["methodology_sha256"] != digest:
        problems.append("methodology_sha256 is not the hash of the methodology file")
    for key in ("kind", "ref_period"):
        if body[key] != committed[key]:
            problems.append(f"{key} differs between the canonical bytes and the case")
    if body["asof_date"] != committed["asof_date"]:
        problems.append("asof_date differs between the canonical bytes and the case")
    for sid, pairs in body["series"].items():
        if pairs != sorted(pairs):
            problems.append(f"{sid}: pairs are not sorted by date")
        for _d, value in pairs:
            if not isinstance(value, str) or value != repr(float(value)):
                problems.append(f"{sid}: value {value!r} is not the repr of a float")
                break
    return problems


def lookahead_problems(committed, params):
    """Observations in the canonical bytes whose publication date is after the case's as-of date."""
    asof = date.fromisoformat(committed["asof_date"])
    body = json.loads(committed["inputs_canonical"])
    return [
        f"{sid} {obs_date} is published {modes.published_on(sid, obs_date, params)}, after {asof}"
        for sid, pairs in body["series"].items()
        for obs_date, _value in pairs
        if modes.published_on(sid, obs_date, params) > asof
    ]


# -- the committed files ------------------------------------------------------------


def test_six_cases_are_committed_with_exactly_the_documented_keys(repo_root):
    found = {tier: sorted(p.name for p in (repo_root / goldens.TIERS_DIR / tier / "cases").glob("*.json")) for tier in TIER_CASES}
    assert [n for n in found["real"]] == ["degraded-2025-10.json", "flash-2025-10.json", "nowcast-2025-11-17.json"]
    assert {"degraded-2015-06.json", "flash-2015-06.json", "nowcast-2015-07-13.json"} <= set(found["synthetic"])
    for _tier, _case, path in _all(repo_root):
        assert set(_load(path)) == NINE_KEYS, path.name


def test_each_tier_pins_one_flash_one_nowcast_and_one_degraded_case(repo_root):
    for tier, listed in TIER_CASES.items():
        committed = [_load(_path(repo_root, tier, c)) for c in listed]
        assert sorted(c["kind"] for c in committed) == ["flash", "nowcast", "official"]
        flash, nowcast, degraded = (next(c for c in committed if c["kind"] == k) for k in ("flash", "nowcast", "official"))
        assert flash["expected"]["yardstick_month"] and nowcast["expected"]["yardstick_month"]
        assert degraded["expected"]["yardstick_month"] is None and degraded["expected"]["carried"]
        assert all(c["expected"]["degraded"] for c in committed)
        weekdays = {c["case_id"]: date.fromisoformat(c["asof_date"]).strftime("%A") for c in committed}
        assert weekdays[flash["case_id"]] == weekdays[nowcast["case_id"]] == "Monday"


@pytest.mark.parametrize("tier, case", [(t, c) for t, listed in TIER_CASES.items() for c in listed], ids=lambda v: v if isinstance(v, str) else v["case_id"])
def test_every_committed_case_regenerates_to_equal_values(repo_root, methodology, observations, tier, case):
    params, digest = methodology
    committed = _load(_path(repo_root, tier, case))
    assert replay_problems(case, committed, observations[tier], params, digest, tier) == []


@pytest.mark.parametrize("tier, case", [(t, c) for t, listed in TIER_CASES.items() for c in listed], ids=lambda v: v if isinstance(v, str) else v["case_id"])
def test_every_inputs_hash_recomputes_from_its_stored_bytes_and_the_bytes_are_canonical(repo_root, methodology, tier, case):
    committed = _load(_path(repo_root, tier, case))
    assert hash_problems(committed) == []
    assert canonical_problems(committed, methodology[1]) == []


@pytest.mark.parametrize("tier, case", [(t, c) for t, listed in TIER_CASES.items() for c in listed], ids=lambda v: v if isinstance(v, str) else v["case_id"])
def test_no_observation_in_a_case_is_published_after_its_asof_date(repo_root, methodology, tier, case):
    assert lookahead_problems(_load(_path(repo_root, tier, case)), methodology[0]) == []


def test_every_real_case_is_labelled_pseudo_real_time_current_vintage(repo_root):
    for case in cases.REAL_CASES:
        data = _load(_path(repo_root, "real", case))
        assert data["label"] == REAL_LABEL
    for case in cases.SYNTHETIC_CASES:
        label = _load(_path(repo_root, "synthetic", case))["label"]
        assert label.startswith("synthetic tier") and "not real data" in label


def test_the_real_cases_use_the_recorded_values_and_the_synthetic_ecb_rates_are_the_documented_derivation(repo_root, observations):
    real = observations["real"]
    recorded = {(s, d): v for s, d, v in zip(real["series_id"], real["obs_date"], real["value"])}
    for case in cases.REAL_CASES:
        body = json.loads(_load(_path(repo_root, "real", case))["inputs_canonical"])
        for sid, pairs in body["series"].items():
            assert pairs, sid
            for obs_date, text in pairs:
                assert recorded[(sid, obs_date)] == float(text), (sid, obs_date)
    synth = observations["synthetic"]
    wide = synth.pivot(index="obs_date", columns="series_id", values="value")
    day = "2015-06-15"
    usd = wide.loc[day, "DEXUSEU"]
    assert wide.loc[day, "ECB_EXR_USD"] == round(usd, 4)
    assert wide.loc[day, "ECB_EXR_JPY"] == round(wide.loc[day, "DEXJPUS"] * usd, 4)
    assert wide.loc[day, "ECB_EXR_GBP"] == round(usd / wide.loc[day, "DEXUSUK"], 4)
    assert wide.loc[day, "ECB_EXR_CAD"] == round(wide.loc[day, "DEXCAUS"] * usd, 4)


def test_the_real_degraded_case_is_the_october_official_print_with_us_and_euro_area_m2_carried(repo_root):
    data = _load(_path(repo_root, "real", cases.REAL_CASES[2]))
    assert (data["kind"], data["ref_period"], data["asof_date"]) == ("official", "2025-10", "2025-11-20")
    assert data["expected"]["carried"] == ["us_m2", "ea_m2"]
    assert date(2025, 11, 20).strftime("%A") == "Thursday"
    flash = _load(_path(repo_root, "real", cases.REAL_CASES[0]))
    assert (flash["ref_period"], flash["asof_date"], flash["expected"]["partial"]) == ("2025-10", "2025-11-03", ["ea_eurosystem_assets"])


def test_the_cut_case_labels_the_cut_and_leaves_the_other_inputs_in_the_bytes(repo_root):
    data = _load(_path(repo_root, "synthetic", cases.SYNTHETIC_CASES[2]))
    assert "cn_m2 cut after 2015-02" in data["label"]
    series = json.loads(data["inputs_canonical"])["series"]
    assert max(d for d, _ in series["cn_m2"]) == "2015-02" and max(d for d, _ in series["us_m2"]) == "2015-06"
    assert data["expected"]["carried"] == data["expected"]["stale"] == ["cn_m2"]


# -- the checks fail on planted damage ----------------------------------------------


@pytest.fixture(scope="module")
def good_case(repo_root):
    return _load(_path(repo_root, "synthetic", cases.SYNTHETIC_CASES[0]))


def test_a_score_moved_by_1e_6_is_a_replay_mismatch(good_case, methodology, observations):
    params, digest = methodology
    damaged = copy.deepcopy(good_case)
    damaged["expected"]["score"] += 1e-6
    problems = replay_problems(cases.SYNTHETIC_CASES[0], damaged, observations["synthetic"], params, digest, "synthetic")
    assert problems and "expected.score" in problems[0]
    damaged = copy.deepcopy(good_case)
    damaged["expected"]["partial"] = ["us_tga"]
    assert replay_problems(cases.SYNTHETIC_CASES[0], damaged, observations["synthetic"], params, digest, "synthetic")
    damaged = copy.deepcopy(good_case)
    damaged["expected"]["band"] = "Crunch"
    assert replay_problems(cases.SYNTHETIC_CASES[0], damaged, observations["synthetic"], params, digest, "synthetic")


def test_a_changed_byte_or_hash_fails_the_hash_check(good_case, methodology):
    damaged = copy.deepcopy(good_case)
    damaged["inputs_canonical"] = damaged["inputs_canonical"].replace("2015-06-24", "2015-06-25", 1)
    assert hash_problems(damaged)
    damaged = copy.deepcopy(good_case)
    damaged["inputs_hash"] = "0" * 64
    assert hash_problems(damaged)
    pretty = copy.deepcopy(good_case)
    pretty["inputs_canonical"] = json.dumps(json.loads(good_case["inputs_canonical"]), sort_keys=True, indent=1)
    assert any("whitespace" in p for p in canonical_problems(pretty, methodology[1]))
    wrong = copy.deepcopy(good_case)
    wrong["inputs_canonical"] = good_case["inputs_canonical"].replace(methodology[1], "f" * 64, 1)
    assert any("methodology" in p for p in canonical_problems(wrong, methodology[1]))


def test_an_observation_published_after_the_asof_date_is_found(good_case, methodology):
    params = methodology[0]
    body = json.loads(good_case["inputs_canonical"])
    assert lookahead_problems(good_case, params) == []
    body["series"]["us_tga"].append(["2015-07-08", "1.0"])  # Wednesday, published 2015-07-09, after the 07-06 as-of date
    body["series"]["us_m2"].append(["2015-06", "1.0"])  # June US M2 is published 2015-07-27
    planted = dict(good_case, inputs_canonical=json.dumps(body, sort_keys=True, separators=(",", ":")))
    found = lookahead_problems(planted, params)
    assert len(found) == 2 and any("us_tga 2015-07-08" in p for p in found) and any("us_m2 2015-06" in p for p in found)
