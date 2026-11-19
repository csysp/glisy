"""The robustness results are complete and stay descriptive (plan 03-10, D-04, D-07, T-3-39, T-3-40).

Reads the committed results of notebooks 04_robustness and 05_diagnostics and checks, from the files only:

* the four pre-registered sub-samples of family P are present, each with its 28 cells and a role string that
  says it is a descriptive companion that cannot change the evidence bar;
* every label is one of the three pre-registered label constants, and the banned phrase never appears;
* neither results file has a key named ``evidence_bar`` (the verdict lives only in the primary notebook).

Research tooling for brief phase 2, not the ``gli`` package (K36).
"""

from __future__ import annotations

import hashlib
import json
import tomllib

import power_rules
import pytest

ROBUSTNESS = "research/phase2/results/04_robustness.json"

SUBSAMPLE_SPLITS = ("out_of_sample_ex_distortion", "full_ex_distortion", "before_distortion", "from_distortion")
LABELS = {power_rules.LABEL_SIGNIFICANT, power_rules.LABEL_NOT_DETERMINED, power_rules.LABEL_EXCLUDED}


def _load(repo_root, rel):
    return json.loads((repo_root / rel).read_text(encoding="utf-8"))


def _values(repo_root, rel):
    return {key: entry["value"] for key, entry in _load(repo_root, rel)["values"].items()}


def _all_keys(node):
    if isinstance(node, dict):
        for key, value in node.items():
            yield key
            yield from _all_keys(value)
    elif isinstance(node, list):
        for item in node:
            yield from _all_keys(item)


def _all_labels(node):
    if isinstance(node, dict):
        for key, value in node.items():
            if key == "label" and isinstance(value, str):
                yield value
            else:
                yield from _all_labels(value)
    elif isinstance(node, list):
        for item in node:
            yield from _all_labels(item)


@pytest.fixture(scope="module")
def robustness(repo_root):
    return _values(repo_root, ROBUSTNESS)


def test_the_four_subsamples_are_present_with_28_family_p_cells_and_a_companion_role(robustness):
    subsamples = robustness["subsamples"]
    assert set(subsamples) == set(SUBSAMPLE_SPLITS)
    for split, outcome in subsamples.items():
        assert outcome["family"] == "P" and outcome["split"] == split
        assert outcome["n_cells"] == 28 and len(outcome["cells"]) == 28, split
        assert outcome["role"] == "descriptive companion of P; cannot change the evidence bar"
        assert {c["predictor"] for c in outcome["cells"]} == {"level"}
        assert {c["lag"] for c in outcome["cells"]} == {0}
        assert {c["h"] for c in outcome["cells"]} == {1, 3, 6, 12}
        assert len({c["target"] for c in outcome["cells"]}) == 7


def test_every_label_is_a_pre_registered_label_and_the_banned_phrase_never_appears(repo_root, robustness):
    labels = set(_all_labels(robustness))
    assert labels and labels <= LABELS
    text = (repo_root / ROBUSTNESS).read_text(encoding="utf-8").lower()
    assert power_rules.BANNED_PHRASE not in text


def test_the_robustness_results_hold_no_evidence_bar_key(repo_root):
    data = _load(repo_root, ROBUSTNESS)
    assert "evidence_bar" not in set(_all_keys(data))


# ---- sensitivities (Task 2) ---------------------------------------------------------------------

PROTOCOL = "research/phase2/protocol.toml"
FREEZE = "research/phase2/inputs/returns_freeze.json"
BITCOIN_FIXTURE = "tests/fixtures_returns/coinmetrics/priceusd_btc_1d.json"
ROLE_WORDS = ("reported", "never deciding")


def _protocol(repo_root):
    return tomllib.loads((repo_root / PROTOCOL).read_text(encoding="utf-8"))


def _is_family_p_result(outcome, split):
    return outcome["family"] == "P" and outcome["split"] == split and outcome["n_cells"] == 28 and len(outcome["cells"]) == 28


def test_the_unpurged_in_sample_split_is_family_p_with_28_cells_and_a_role(robustness):
    outcome = robustness["unpurged_in_sample"]
    assert _is_family_p_result(outcome, "in_sample_unpurged")
    assert all(word in outcome["role"] for word in ROLE_WORDS)
    assert {c["n"] for c in outcome["cells"]} == {60}  # every print up to the in-sample end, windows may reach into 2019


def test_the_block_sensitivity_runs_blocks_3_and_12_with_the_protocols_resamples_and_seed(repo_root, robustness):
    protocol = _protocol(repo_root)
    sensitivity = robustness["block_sensitivity"]
    assert set(sensitivity) == {"3", "12"}
    assert [int(b) for b in protocol["sensitivities"]["blocks"]] == [3, 12]
    for block, by_split in sensitivity.items():
        assert set(by_split) == {"in_sample_purged", "full"}
        for split, outcome in by_split.items():
            assert _is_family_p_result(outcome, split)
            assert outcome["block"] == int(block)
            assert outcome["resamples"] == int(protocol["null"]["resamples"])
            assert outcome["seed"] == int(protocol["null"]["seed"])
            assert all(word in outcome["role"] for word in ROLE_WORDS)


def test_the_bitcoin_shift_holds_the_four_bitcoin_cells_per_split_and_its_fixture_hash_equals_the_freeze(repo_root, robustness):
    shift = robustness["bitcoin_shift"]
    freeze = json.loads((repo_root / FREEZE).read_text(encoding="utf-8"))
    entry = next(f for f in freeze["files"] if f["fixture"] == "coinmetrics/priceusd_btc_1d.json")
    actual = hashlib.sha256((repo_root / BITCOIN_FIXTURE).read_bytes()).hexdigest()
    assert shift["daily_fixture_sha256"] == entry["sha256"] == actual
    assert shift["hash_matches"] is True and shift["shift_days"] == _protocol(repo_root)["sensitivities"]["bitcoin_shift_days"]
    for split in ("full", "out_of_sample"):
        outcome = shift[split]
        assert outcome["split"] == split and outcome["family"] == "P"
        assert [(c["target"], c["h"]) for c in outcome["cells"]] == [("btc_coinmetrics", h) for h in (1, 3, 6, 12)]
        assert all(c["lag"] == 0 and c["predictor"] == "level" and "spearman" in c for c in outcome["cells"])
        assert all(word in outcome["role"] for word in ROLE_WORDS)


def test_a_shifted_bitcoin_cell_has_the_same_prints_as_its_unshifted_reference_and_a_different_r(robustness):
    shift, reference = robustness["bitcoin_shift"], robustness["bitcoin_shift_reference"]
    for split in ("full", "out_of_sample"):
        for moved, plain in zip(shift[split]["cells"], reference[split]["cells"]):
            assert (moved["cell_id"], moved["n"], moved["first_print"], moved["last_print"]) == (
                plain["cell_id"],
                plain["n"],
                plain["first_print"],
                plain["last_print"],
            )
            assert moved["r"] != plain["r"]


def test_every_sensitivity_carries_a_role_and_no_result_is_a_verdict(repo_root, robustness):
    data = _load(repo_root, ROBUSTNESS)
    assert not {"evidence_bar", "passing", "met", "kept_sign"} & set(_all_keys(data))
    assert "role" in robustness["unpurged_in_sample"]
    assert all("role" in o for by_split in robustness["block_sensitivity"].values() for o in by_split.values())
