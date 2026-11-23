"""Protocol version 2: content pins, and proof that only the Bitcoin removal differs from version 1 (D-10, D-16).

Version 2 (``research/phase2/v2/protocol.toml``) is version 1 with Bitcoin removed by the owner on
2026-11-23. These tests read both files as bytes and compare them table by table: every rule that does
not name Bitcoin must be identical, the targets must be version 1's first six, and the cell counts must
follow from six targets. Nothing here reads the index or a return file. Research tooling for brief phase 2,
not the ``gli`` package (K36).
"""

from __future__ import annotations

import hashlib
import json
import re
import tomllib

import pytest

import returns_loader

V1 = "research/phase2/protocol.toml"
V2 = "research/phase2/v2/protocol.toml"
V2_HASH = "research/phase2/v2/protocol.toml.sha256"
BITCOIN_WORDS = ("bitcoin", "btc", "coinmetrics", "coin metrics", "cbbtcusd", "priceusd", "spearman")
# Tables of version 2 that must equal version 1 exactly.
SAME_TABLES = (
    "frozen",
    "alignment",
    "predictors",
    "horizons",
    "lags",
    "intervals",
    "splits",
    "subsamples",
    "evidence_bar",
    "power",
    "labels",
    "wording",
)


@pytest.fixture(scope="module")
def v2_bytes(repo_root) -> bytes:
    return (repo_root / V2).read_bytes()


@pytest.fixture(scope="module")
def v2(v2_bytes) -> dict:
    return tomllib.loads(v2_bytes.decode("utf-8"))


@pytest.fixture(scope="module")
def v1(repo_root) -> dict:
    return tomllib.loads((repo_root / V1).read_text(encoding="utf-8"))


def _strings(node):
    if isinstance(node, dict):
        for value in node.values():
            yield from _strings(value)
    elif isinstance(node, list):
        for item in node:
            yield from _strings(item)
    elif isinstance(node, str):
        yield node


def test_the_hash_file_matches_the_bytes(repo_root, v2_bytes):
    line = (repo_root / V2_HASH).read_text(encoding="ascii")
    assert line.endswith("\n") and line.count("\n") == 1
    digest, name = line.rstrip("\n").split("  ")
    assert name == "protocol.toml" and re.fullmatch(r"[0-9a-f]{64}", digest)
    assert digest == hashlib.sha256(v2_bytes).hexdigest()


def test_version_two_and_its_amendment_record(v1, v2, repo_root):
    assert v2["meta"]["version"] == 2 and v1["meta"]["version"] == 1
    assert v2["meta"]["decisions"] == v1["meta"]["decisions"]
    assert v2["meta"]["vintage"] == "current vintage"
    amendment = v2["amendment"]
    v1_digest = (repo_root / "research/phase2/protocol.toml.sha256").read_text(encoding="ascii").split()[0]
    assert amendment["supersedes_sha256"] == v1_digest
    assert "oos_alpha divided by the number of survivors" in amendment["owner_instruction"]
    assert "family-wise correction" in amendment["reason"]


def test_the_targets_are_version_ones_six_french_targets_in_order(v1, v2):
    assert v2["targets"] == v1["targets"][:6]
    assert [t["id"] for t in v2["targets"]] == list(returns_loader.TARGET_IDS[:6])
    assert all(t["construction"] == "french" for t in v2["targets"])
    assert [t["id"] for t in v2["targets"] if t["stand_in"]] == ["french_us"]


def test_the_cell_counts_follow_from_six_targets_and_the_alphas_are_unchanged(v1, v2):
    n = len(v2["targets"]) * len(v2["horizons"]["values"])
    for key in ("P", "S1", "S2"):
        fam2, fam1 = v2["families"][key], v1["families"][key]
        assert fam2["cells"] == n * len(fam2["predictors"]) * len(fam2["lags"])
        assert {k: v for k, v in fam2.items() if k != "cells"} == {k: v for k, v in fam1.items() if k != "cells"}
    assert [v2["families"][k]["cells"] for k in ("P", "S1", "S2")] == [24, 72, 576]
    assert v2["families"]["alpha_total"] == v1["families"]["alpha_total"]
    assert v2["families"]["split"] == v1["families"]["split"]
    assert v2["families"]["companion"] == v1["families"]["companion"].replace("28", "24")


@pytest.mark.parametrize("table", SAME_TABLES)
def test_every_other_rule_equals_version_one(v1, v2, table):
    assert v2[table] == v1[table], table


def test_the_engine_pins_the_same_bytes_and_marks_the_design_file_as_v1_era(repo_root, v1, v2):
    assert v2["engine"]["files"] == v1["engine"]["files"]
    assert v2["engine"]["sha256"] == v1["engine"]["sha256"]
    for rel, digest in v2["engine"]["sha256"].items():
        assert hashlib.sha256((repo_root / rel).read_bytes()).hexdigest() == digest, rel
    assert "version 1 era planning file" in v2["engine"]["design_simulations"]
    assert "seven targets" in v2["engine"]["design_simulations"]


def test_the_null_construction_statistic_sensitivities_and_diagnostics_lose_only_bitcoin(v1, v2):
    assert {k: v for k, v in v2["null"].items() if k != "method"} == {k: v for k, v in v1["null"].items() if k != "method"}
    assert v2["null"]["method"] == v1["null"]["method"].replace("all seven targets", "all six targets")
    kept = ("french", "forward_return", "first_month", "rf_check")
    assert {k: v2["construction"][k] for k in kept} == {k: v1["construction"][k] for k in kept}
    assert sorted(v2["construction"]) == sorted(kept + ("end_month_rule",))
    assert v2["construction"]["end_month_rule"] == v1["construction"]["end_month_rule"].replace("seven", "six")
    assert v2["statistic"] == {k: v for k, v in v1["statistic"].items() if k != "bitcoin_robustness"}
    assert v2["sensitivities"] == {k: v1["sensitivities"][k] for k in ("blocks", "blocks_scope")}
    assert v2["diagnostics"]["stambaugh"] == v1["diagnostics"]["stambaugh"]
    assert v2["diagnostics"]["band_variant"] == v1["diagnostics"]["band_variant"]
    assert sorted(v2["diagnostics"]) == ["band_variant", "stambaugh"]
    assert "cross_check" not in v2


def test_no_rule_names_bitcoin_outside_the_amendment_record(v2):
    rules = {k: v for k, v in v2.items() if k not in ("amendment", "meta", "freeze")}
    # the freeze rule names the Bitcoin fixtures only to say they are kept as the v1 record and not read
    assert "Bitcoin and CBBTCUSD fixtures stay in the repository as the version 1 record and are not read" in v2["freeze"]["rule"]
    assert {k: v for k, v in v2["freeze"].items() if k != "rule"} == {
        "manifest": "research/phase2/v2/inputs/returns_freeze.json",
        "series": "research/phase2/v2/inputs/returns_monthly.csv",
    }
    for text in _strings(rules):
        lowered = text.lower()
        for word in BITCOIN_WORDS:
            assert word not in lowered, f"{word!r} in {text[:80]!r}"


def test_the_freeze_and_order_name_the_v2_paths(v2):
    assert v2["freeze"]["manifest"] == "research/phase2/v2/inputs/returns_freeze.json"
    assert v2["freeze"]["series"] == "research/phase2/v2/inputs/returns_monthly.csv"
    assert "research/phase2/v2/results" in v2["order"]["rule"]


def test_the_file_has_no_carriage_returns_no_forbidden_names_and_not_the_standing_sentence(v2_bytes):
    assert b"\r" not in v2_bytes
    text = v2_bytes.decode("utf-8")
    for word in ("DX" + "Y", "US" + "DX"):
        assert word not in text
    assert "has not been shown to forecast" not in text
    keys = json.dumps(tomllib.loads(text)).lower()
    assert '"end_month":' not in keys and '"n":' not in keys
