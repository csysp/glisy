"""The pre-registered validation protocol: content pins, hashes, and a tracer verdict (D-10, D-16).

The file is read as bytes, never edited by a test. The tracer test runs the primary family through
the engine on a synthetic panel only (the standard-library ``random.Random(7)``): nothing here
reads the index or a return file (D-10, T-3-28). Research tooling for brief phase 2, not the
``gli`` package (K36).
"""

from __future__ import annotations

import functools
import hashlib
import itertools
import json
import random
import re
import tomllib
from pathlib import Path

import numpy as np
import pytest

import inference
import power_rules
import pull_returns
import returns_loader

PROTOCOL = "research/phase2/protocol.toml"
PROTOCOL_HASH = "research/phase2/protocol.toml.sha256"

TABLES = (
    "meta", "frozen", "engine", "targets", "cross_check", "construction", "alignment",
    "predictors", "horizons", "lags", "statistic", "families", "null", "intervals", "splits",
    "subsamples", "sensitivities", "evidence_bar", "power", "labels", "diagnostics", "wording",
    "freeze", "order",
)
STAND_IN_CAPTION = "French US is a stand-in for the S&P 500, not the S&P 500."
STANDING_GUARD = "has not been shown to forecast"
FORBIDDEN_KEYS = {"n", "end_month", "e"}


@pytest.fixture(scope="module")
def protocol_bytes(repo_root) -> bytes:
    return (repo_root / PROTOCOL).read_bytes()


@pytest.fixture(scope="module")
def protocol(protocol_bytes) -> dict:
    return tomllib.loads(protocol_bytes.decode("utf-8"))


def _sha256(repo_root, rel: str) -> str:
    return hashlib.sha256((repo_root / rel).read_bytes()).hexdigest()


def _walk_keys(node):
    if isinstance(node, dict):
        for key, value in node.items():
            yield key
            yield from _walk_keys(value)
    elif isinstance(node, list):
        for item in node:
            yield from _walk_keys(item)


# ---- content pins ------------------------------------------------------------------------------


def test_the_file_parses_and_has_every_table(protocol):
    for table in TABLES:
        assert table in protocol, table
    assert sorted(protocol["families"]) == sorted(
        ["alpha_total", "split", "companion", "P", "S1", "S2"]
    )
    assert protocol["meta"]["version"] == 1
    assert protocol["meta"]["vintage"] == "current vintage"
    assert protocol["meta"]["decisions"] == [f"D-{i:02d}" for i in range(1, 19)]


def test_the_numbers_are_pinned(protocol):
    null = protocol["null"]
    assert (null["block"], null["resamples"], null["seed"]) == (6, 20000, 20261118)
    power = protocol["power"]
    assert (power["resamples"], power["seed"], power["target_power"]) == (2000, 20261119, 0.8)
    assert power["grid"] == [round(0.05 * i, 2) for i in range(20)]
    assert protocol["horizons"]["values"] == [1, 3, 6, 12]
    assert protocol["lags"]["values"] == [0, 1, 2, 3, 4, 5, 6]
    assert protocol["predictors"]["ids"] == ["level", "d1", "d3", "d6"]

    fam = protocol["families"]
    assert [fam[k]["alpha"] for k in ("P", "S1", "S2")] == [0.04, 0.008, 0.002]
    assert abs(sum(fam[k]["alpha"] for k in ("P", "S1", "S2")) - fam["alpha_total"]) < 1e-12
    assert fam["alpha_total"] == 0.05
    assert [fam[k]["cells"] for k in ("P", "S1", "S2")] == [28, 84, 672]
    assert fam["P"]["predictors"] == ["level"] and fam["P"]["lags"] == [0]
    assert fam["S1"]["predictors"] == ["d1", "d3", "d6"] and fam["S1"]["lags"] == [0]
    assert fam["S2"]["lags"] == [1, 2, 3, 4, 5, 6]
    assert "confirmatory" in fam["P"]["role"]
    for key in ("S1", "S2"):
        assert "cannot justify weaker wording alone" in fam[key]["role"]

    splits = protocol["splits"]
    assert (splits["is_end"], splits["oos_start"]) == ("2018-12", "2019-01")
    assert protocol["subsamples"]["exclude"] == ["2020-03", "2022-12"]
    assert protocol["sensitivities"]["blocks"] == [3, 12]
    assert protocol["sensitivities"]["bitcoin_shift_days"] == 1
    bar = protocol["evidence_bar"]
    assert bar["family"] == "P" and bar["oos_alpha"] == 0.05
    band = protocol["diagnostics"]["band_variant"]
    assert (band["seed"], band["block"], band["resamples"]) == (20261120, 12, 2000)
    assert band["edges_frozen"] == [16, 31, 69, 84]

    cc = protocol["cross_check"]
    assert (cc["corr_min"], cc["max_abs_diff"], cc["median_abs_diff"]) == (0.99, 0.05, 0.01)
    assert cc["series"] == "CBBTCUSD"
    assert "never a target" in cc["role"] and "never in a family" in cc["role"]


def test_family_cell_counts_follow_from_targets_horizons_predictors_and_lags(protocol):
    n_targets = len(protocol["targets"])
    n_horizons = len(protocol["horizons"]["values"])
    for key in ("P", "S1", "S2"):
        fam = protocol["families"][key]
        assert fam["cells"] == n_targets * n_horizons * len(fam["predictors"]) * len(fam["lags"]), key
    # every predictor and lag of the full grid lies in exactly one family (784 cells in all)
    grid = set(itertools.product(protocol["predictors"]["ids"], protocol["lags"]["values"]))
    covered = []
    for key in ("P", "S1", "S2"):
        fam = protocol["families"][key]
        covered += list(itertools.product(fam["predictors"], fam["lags"]))
    assert sorted(covered) == sorted(grid)


def test_cross_check_status_is_recorded_faithfully_and_the_tolerance_is_not_loosened(repo_root, protocol):
    status = protocol["cross_check"]["status"]
    assert status.startswith("outside tolerance")
    assert "NOT loosened" in status
    assert "fred.jsonl" in protocol["cross_check"]["evidence"]
    # the plan 03-04 evidence agrees with what the protocol says it recorded
    fact = None
    for line in (repo_root / "research/phase2/evidence/fred.jsonl").read_text(encoding="utf-8").splitlines():
        if line.strip():
            record = json.loads(line)
            if record.get("kind") == "fact" and record.get("name") == "cbbtcusd_cross_check":
                fact = record
    assert fact is not None and fact["verdict"] == "outside tolerance"
    assert fact["tolerance"] == {"corr_min": 0.99, "max_abs_diff_max": 0.05, "median_abs_diff_max": 0.01}
    assert f"{fact['max_abs_diff']:.4f}" in status


def test_frozen_inputs_and_the_engine_are_pinned_by_sha256(repo_root, protocol):
    frozen = protocol["frozen"]
    assert frozen["methodology"] == "methodology/gli-v1.0.toml"
    assert frozen["methodology_sha256"] == _sha256(repo_root, frozen["methodology"])
    assert frozen["history"] == "tests/golden/gli-v1.0/real/expected_monthly.csv"
    assert frozen["history_sha256"] == _sha256(repo_root, frozen["history"])
    assert frozen["predictor_column"] == "score" and frozen["print_filter"] == "official == true"

    engine = protocol["engine"]
    assert engine["files"] == [
        "research/phase2/inference.py",
        "research/phase2/power_rules.py",
        "research/phase2/alignment.py",
        "research/phase2/returns_loader.py",
        "research/phase2/protocol_sims/design_sims.json",
    ]
    assert sorted(engine["sha256"]) == sorted(engine["files"])
    for rel, digest in engine["sha256"].items():
        assert re.fullmatch(r"[0-9a-f]{64}", digest), rel
        assert digest == _sha256(repo_root, rel), f"{rel}: bytes changed after the protocol hash"
    assert "amendment" in engine["amendment"]


def test_targets_match_the_loader_and_the_recorded_files(repo_root, protocol):
    targets = protocol["targets"]
    assert [t["id"] for t in targets] == list(returns_loader.TARGET_IDS)
    assert len(targets) == 7
    for target in targets:
        for key in ("id", "label", "source", "fixture", "construction", "stand_in", "note"):
            assert key in target, (target["id"], key)
        if target["construction"] == "french":
            assert target["file"] == pull_returns.FRENCH_FILES[target["id"]]
            assert target["fixture"] == pull_returns.fixture_name(target["file"])
            assert (repo_root / "tests/fixtures_returns/french" / f"{target['fixture']}.zip").is_file()
        else:
            assert target["id"] == "btc_coinmetrics" and target["construction"] == "bitcoin"
            assert target["endpoint"].startswith("https://community-api.coinmetrics.io/")
            assert "metrics=PriceUSD" in target["endpoint"]
            assert (repo_root / "tests/fixtures_returns/coinmetrics" / f"{target['fixture']}.json").is_file()
    stand_ins = [t for t in targets if t["stand_in"]]
    assert [t["id"] for t in stand_ins] == ["french_us"]
    assert stand_ins[0]["caption"] == STAND_IN_CAPTION
    north_america = next(t for t in targets if t["id"] == "french_north_america")
    assert "nearly collinear with French US" in north_america["note"]


def test_the_construction_alignment_and_wording_rules_are_written(protocol):
    construction = protocol["construction"]
    assert construction["first_month"] == "2013-12"
    assert "last calendar day" in construction["bitcoin"]
    assert "fixed closing price of the asset as of 00:00 UTC the following day" in construction["bitcoin"]
    assert "last month present in all seven" in construction["end_month_rule"]
    align = protocol["alignment"]
    assert align["first_admissible_return_month"] == "M+2"
    assert "M+2+l to M+1+l+h" in align["window"]
    assert "never targets" in align["contemporaneous"]
    assert "lag 1" in align["companion"]
    assert "Final-versus-Preliminary" in align["limitations"] and "2025" in align["limitations"]
    wording = protocol["wording"]
    assert "{direction}" in wording["template_met"] and "{horizon}" in wording["template_met"]
    assert "{target_label}" in wording["template_met"]
    assert wording["direction_words"] == ["higher", "lower"]
    assert wording["standing"] == "research/phase2/disclaimer.toml [disclaimer] standing"
    assert protocol["labels"]["banned_phrase"] == power_rules.BANNED_PHRASE
    assert protocol["freeze"]["manifest"] == "research/phase2/inputs/returns_freeze.json"
    assert protocol["freeze"]["series"] == "research/phase2/inputs/returns_monthly.csv"


def test_no_key_holds_a_sample_size_or_an_end_month(protocol):
    keys = {str(k).lower() for k in _walk_keys(protocol)}
    assert not (keys & FORBIDDEN_KEYS), keys & FORBIDDEN_KEYS


def test_the_hash_file_matches_the_bytes(repo_root, protocol_bytes):
    line = (repo_root / PROTOCOL_HASH).read_text(encoding="ascii")
    assert line.endswith("\n") and line.count("\n") == 1
    digest, name = line.rstrip("\n").split("  ")
    assert name == "protocol.toml"
    assert len(digest) == 64 and digest == digest.lower()
    assert re.fullmatch(r"[0-9a-f]{64}", digest)
    assert digest == hashlib.sha256(protocol_bytes).hexdigest()


def test_the_file_has_no_carriage_returns_no_forbidden_names_and_not_the_standing_sentence(protocol_bytes):
    assert b"\r" not in protocol_bytes
    text = protocol_bytes.decode("utf-8")
    for word in ("DX" + "Y", "US" + "DX"):
        assert word not in text
    assert STANDING_GUARD not in text  # D-17: the sentence lives only in disclaimer.toml


# ---- tracer: one primary-family verdict on synthetic data, from the protocol's own numbers ------

N_PRINTS = 90
N_MONTHS = 120
IN_SAMPLE = range(0, 40)
OUT_OF_SAMPLE = range(50, 90)
PLANTED_STANDING = "PLANTED STANDING STRING"


def _synthetic(signal: float):
    """A 7-target panel of Gaussian months and an AR(1) level path; optional planted signal in column 0."""
    rng = random.Random(7)
    panel = np.array([[rng.gauss(0.0, 0.05) for _ in range(7)] for _ in range(N_MONTHS)])
    level, path = 0.0, []
    for _ in range(200 + N_PRINTS):
        level = 0.9 * level + rng.gauss(0.0, 1.0)
        path.append(level)
    x = np.array(path[200:])
    if signal:
        z = (x - x.mean()) / x.std()
        for i in range(N_PRINTS):
            panel[i + 2, 0] += signal * z[i]
    return panel, x


def _cells(protocol, x, prints, target_ids, rows_from):
    horizons = protocol["horizons"]["values"]
    cells = []
    for k, tid in enumerate(target_ids):
        for h in horizons:
            cells.append(
                inference.Cell(
                    cell_id=f"P|{tid}|h{h}|l0|level",
                    target=k,
                    x=x[list(prints)],
                    offsets=np.array([i + 2 - rows_from for i in prints]),
                    lag=0,
                    h=h,
                )
            )
    return cells


def _split_run(protocol, panel, x, prints, target_ids, signs=None):
    """Engine run of family P on one split: only the return months the split uses are resampled."""
    horizons = protocol["horizons"]["values"]
    first = min(prints) + 2
    last = max(prints) + 2 + max(horizons)
    monthly = panel[first:last]
    cells = _cells(protocol, x, prints, target_ids, first)
    null = protocol["null"]
    r_obs = inference.observed_r(monthly, cells)
    r_star = inference.null_r(
        monthly, cells, block=null["block"], resamples=null["resamples"], seed=null["seed"]
    )["r_star"]
    out = {"cells": cells, "r": r_obs, "adjusted": inference.stepdown_maxt(r_obs, r_star)["adjusted_p"]}
    if signs is not None:
        out["one_sided"] = inference.one_sided_p(r_obs, r_star, signs)
    return out


@functools.lru_cache(maxsize=None)
def _verdict_json(signal: float, protocol_text: str) -> str:
    protocol = tomllib.loads(protocol_text)
    target_ids = [t["id"] for t in protocol["targets"]]
    labels = {t["id"]: t["label"] for t in protocol["targets"]}
    panel, x = _synthetic(signal)
    insample = _split_run(protocol, panel, x, IN_SAMPLE, target_ids)
    signs = [1 if r >= 0 else -1 for r in insample["r"]]
    oos = _split_run(protocol, panel, x, OUT_OF_SAMPLE, target_ids, signs=signs)
    horizons = protocol["horizons"]["values"]
    keys = [(k, h) for k in range(len(target_ids)) for h in horizons]

    def dicts(run, with_p):
        rows = []
        for j, (k, h) in enumerate(keys):
            row = {
                "cell_id": f"P|{target_ids[k]}|h{h}|l0|level",
                "family": "P",
                "target": target_ids[k],
                "h": h,
                "lag": 0,
                "predictor": "level",
                "r": float(run["r"][j]),
                "adjusted_p": float(run["adjusted"][j]),
            }
            if with_p:
                row["one_sided_p"] = float(run["one_sided"][j])
            rows.append(row)
        return rows

    bar = power_rules.evidence_bar(
        dicts(insample, False),
        dicts(oos, True),
        family=protocol["evidence_bar"]["family"],
        family_alpha=protocol["families"]["P"]["alpha"],
        oos_alpha=protocol["evidence_bar"]["oos_alpha"],
    )
    wording = power_rules.proposed_wording(
        bar,
        standing=PLANTED_STANDING,
        template=protocol["wording"]["template_met"],
        target_labels=labels,
    )
    return json.dumps({"bar": bar, "wording": wording, "n_cells": len(keys)}, sort_keys=True)


def test_tracer_synthetic_null_panel_leaves_the_standing_wording_in_force(repo_root, protocol_bytes):
    text = protocol_bytes.decode("utf-8")
    verdict = json.loads(_verdict_json(0.0, text))
    assert verdict["n_cells"] == 28
    assert set(verdict["bar"]) == {
        "family", "survivors", "kept_sign", "oos_p", "threshold", "passing", "met",
    }
    assert verdict["bar"]["family"] == "P"
    assert verdict["bar"]["met"] is False
    assert verdict["wording"] == PLANTED_STANDING


def test_tracer_verdict_is_identical_on_a_second_run(protocol_bytes):
    text = protocol_bytes.decode("utf-8")
    first = _verdict_json(0.0, text)
    _verdict_json.cache_clear()
    assert _verdict_json(0.0, text) == first  # fixed seeds, stdlib stream: identical


def test_tracer_planted_signal_meets_the_bar_and_fills_the_protocols_template(protocol, protocol_bytes):
    verdict = json.loads(_verdict_json(0.04, protocol_bytes.decode("utf-8")))
    bar = verdict["bar"]
    assert bar["met"] is True and bar["passing"]
    assert all(cell["target"] == "french_us" for cell in bar["passing"])
    assert bar["threshold"] == protocol["evidence_bar"]["oos_alpha"] / len(bar["survivors"])
    assert verdict["wording"] != PLANTED_STANDING
    assert "French US market return" in verdict["wording"]
    assert "higher" in verdict["wording"] and "month" in verdict["wording"]
    assert power_rules.BANNED_PHRASE not in verdict["wording"].lower()
