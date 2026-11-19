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


# ---- diagnostics (Task 3) -----------------------------------------------------------------------

DIAGNOSTICS = "research/phase2/results/05_diagnostics.json"
DESIGN = "research/phase2/protocol_sims/design_sims.json"
METHODOLOGY = "methodology/gli-v1.0.toml"
TARGETS = (
    "french_us",
    "french_developed",
    "french_europe",
    "french_japan",
    "french_asia_pacific_ex_japan",
    "french_north_america",
    "btc_coinmetrics",
)
BAND_ROLE = "descriptive only (D-07): no test, in no family, no effect on the frozen run or the evidence bar"
BAND_CONFIGS = ("frozen_edges_full", "frozen_edges_out_of_sample", "percentile_edges_out_of_sample")
FORBIDDEN_KEY_PARTS = ("adjusted_p", "raw_p", "evidence_bar")


@pytest.fixture(scope="module")
def diagnostics(repo_root):
    return _values(repo_root, DIAGNOSTICS)


def test_the_stambaugh_diagnostic_covers_the_seven_targets_with_a_correlation_and_n(diagnostics):
    stambaugh = diagnostics["stambaugh"]
    assert set(stambaugh) == set(TARGETS)
    n_prints = diagnostics["n_prints"]
    for target, row in stambaugh.items():
        assert set(row) >= {"ar1", "innovation_corr", "n"}, target
        assert row["n"] == n_prints - 1  # one innovation per print after the first
        assert -1.0 < row["innovation_corr"] < 1.0
        assert 0.0 < row["ar1"] < 1.0
    assert len({row["ar1"] for row in stambaugh.values()}) == 1  # the level's AR(1) is one number


def test_the_design_sizes_are_copied_from_the_pinned_file_at_the_three_innovation_correlations(repo_root, diagnostics):
    protocol = _protocol(repo_root)
    sizes = diagnostics["design_sizes"]
    pin = protocol["engine"]["sha256"][DESIGN]
    actual = hashlib.sha256((repo_root / DESIGN).read_bytes()).hexdigest()
    assert sizes["sha256"] == sizes["pinned_sha256"] == pin == actual
    sims = json.loads((repo_root / DESIGN).read_text(encoding="utf-8"))
    assert sorted(sizes["innovation_corrs"]) == [-0.8, -0.4, 0.0]
    assert sizes["rows"] == sims["size"]
    assert {row["innovation_corr"] for row in sizes["rows"].values()} == {0.0, -0.4, -0.8}


def test_the_band_variant_holds_the_three_configurations_by_horizon_and_band_with_the_protocols_settings(repo_root, diagnostics):
    protocol = _protocol(repo_root)
    rules = protocol["diagnostics"]["band_variant"]
    variant = diagnostics["band_variant"]
    assert variant["role"] == BAND_ROLE
    assert (variant["block"], variant["resamples"], variant["seed"]) == (rules["block"], rules["resamples"], rules["seed"])
    assert set(variant["configs"]) == set(BAND_CONFIGS)
    names = variant["band_names"]
    assert len(names) == 5
    for config in variant["configs"].values():
        assert set(config["by_horizon"]) == {"h1", "h3", "h6", "h12"}
        for block in config["by_horizon"].values():
            assert set(block["bands"]) == set(names)
            assert sum(entry["count"] for entry in block["bands"].values()) == block["n"]
            assert block["edges"] == sorted(block["edges"]) and len(block["edges"]) == 4
            for entry in block["bands"].values():
                assert set(entry["targets"]) == set(TARGETS)
                assert entry["undefined_resamples"] + entry["defined_resamples"] == variant["resamples"]
                for cell in entry["targets"].values():
                    if entry["count"] == 0:
                        assert cell == {"mean": None, "ci_low": None, "ci_high": None}
                    elif entry["defined_resamples"]:
                        assert cell["ci_low"] <= cell["ci_high"]


def test_the_frozen_edges_come_from_the_methodology_and_equal_the_history_bands(repo_root, diagnostics):
    methodology = tomllib.loads((repo_root / METHODOLOGY).read_text(encoding="utf-8"))
    assert diagnostics["edges_frozen"] == [float(e) for e in methodology["bands"]["edges"]]
    assert diagnostics["band_names"] == methodology["bands"]["names"]
    assert diagnostics["frozen_bands_equal_history"] is True and diagnostics["frozen_bands_checked"] == diagnostics["n_prints"]
    variant = diagnostics["band_variant"]
    for key in ("frozen_edges_full", "frozen_edges_out_of_sample"):
        for block in variant["configs"][key]["by_horizon"].values():
            assert block["edges"] == diagnostics["edges_frozen"]


def test_the_diagnostics_hold_no_test_key_and_no_banned_phrase(repo_root):
    data = _load(repo_root, DIAGNOSTICS)
    keys = set(_all_keys(data))
    assert not [k for k in keys if any(part in k for part in FORBIDDEN_KEY_PARTS)]
    text = (repo_root / DIAGNOSTICS).read_text(encoding="utf-8")
    assert not any(part in text for part in FORBIDDEN_KEY_PARTS)
    assert power_rules.BANNED_PHRASE not in text.lower()
