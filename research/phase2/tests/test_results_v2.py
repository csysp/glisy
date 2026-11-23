"""The version 2 results files: every cell recorded, six targets, no Bitcoin, D-16 kept (D-04, D-09, D-16).

Reads ``research/phase2/v2/results/*.json`` and the version 2 protocol; computes no statistic of the index
against a return. Research tooling, not the ``gli`` package (K36).
"""

from __future__ import annotations

import json
import tomllib

import power_rules
import pytest
import returns_loader

RESULTS = "research/phase2/v2/results"
PROTOCOL = "research/phase2/v2/protocol.toml"
SPLITS = ("in_sample_purged", "out_of_sample", "full")
TARGETS = list(returns_loader.TARGET_IDS[:6])
LABELS = {power_rules.LABEL_SIGNIFICANT, power_rules.LABEL_NOT_DETERMINED, power_rules.LABEL_EXCLUDED}


def _values(repo_root, nb: str) -> dict:
    return {k: v["value"] for k, v in json.loads((repo_root / RESULTS / f"{nb}.json").read_text(encoding="utf-8"))["values"].items()}


@pytest.fixture(scope="module")
def protocol(repo_root) -> dict:
    return tomllib.loads((repo_root / PROTOCOL).read_text(encoding="utf-8"))


def _check_run(run, family, split, n_cells, alpha):
    assert run["family"] == family and run["split"] == split and run["n_cells"] == len(run["cells"]) == n_cells
    assert run["alpha"] == alpha and run["undefined"] == 0
    ids = [c["cell_id"] for c in run["cells"]]
    assert len(set(ids)) == n_cells
    assert {c["target"] for c in run["cells"]} == set(TARGETS)
    assert all(c["label"] in LABELS for c in run["cells"])
    assert all("spearman" not in c for c in run["cells"])
    assert run["survivors"] == [c["cell_id"] for c in run["cells"] if c["adjusted_p"] <= alpha]


def test_family_p_has_24_cells_on_every_split_and_the_evidence_bar_is_recorded(repo_root, protocol):
    v = _values(repo_root, "02_primary")
    for split in SPLITS:
        _check_run(v[f"p_{split}"], "P", split, 24, protocol["families"]["P"]["alpha"])
    bar = v["evidence_bar"]
    assert bar["family"] == "P" and bar["met"] is v["evidence_bar_met"]
    assert bar["survivors"] == v["p_in_sample_purged"]["survivors"]
    if bar["survivors"]:
        assert bar["threshold"] == protocol["evidence_bar"]["oos_alpha"] / len(bar["survivors"])
    else:
        assert bar["threshold"] is None and bar["passing"] == [] and bar["met"] is False


def test_the_secondary_families_have_72_and_576_cells_and_never_reach_the_bar(repo_root, protocol):
    v = _values(repo_root, "03_secondary")
    for split in SPLITS:
        _check_run(v[f"s1_{split}"], "S1", split, 72, protocol["families"]["S1"]["alpha"])
        _check_run(v[f"s2_{split}"], "S2", split, 576, protocol["families"]["S2"]["alpha"])
    assert {int(c["lag"]) for c in v["s2_full"]["cells"]} == {1, 2, 3, 4, 5, 6}
    companion = v["companion_lag1_ids"]
    assert len(companion) == len(set(companion)) == 24 and all(i.startswith("S2|") and "|l1|level" in i for i in companion)
    bar = _values(repo_root, "02_primary")["evidence_bar"]
    assert all(i.startswith("P|") for i in bar["survivors"])  # D-16: no secondary cell is passed to the bar


def test_the_robustness_runs_are_family_p_companions_without_a_bitcoin_shift(repo_root, protocol):
    v = _values(repo_root, "04_robustness")
    assert "bitcoin_shift" not in v and "bitcoin_shift_reference" not in v
    alpha = protocol["families"]["P"]["alpha"]
    for split, run in v["subsamples"].items():
        _check_run(run, "P", split, 24, alpha)
        assert "cannot change the evidence bar" in run["role"]
    _check_run(v["unpurged_in_sample"], "P", "in_sample_unpurged", 24, alpha)
    assert v["block_sensitivity_lengths"] == protocol["sensitivities"]["blocks"]
    for block, by_split in v["block_sensitivity"].items():
        for split, run in by_split.items():
            _check_run(run, "P", split, 24, alpha)
            assert run["block"] == int(block)


def test_the_diagnostics_cover_the_six_targets(repo_root):
    v = _values(repo_root, "05_diagnostics")
    assert sorted(v["stambaugh"]) == sorted(TARGETS)
    for config in v["band_variant"]["configs"].values():
        for horizon in config["by_horizon"].values():
            for band in horizon["bands"].values():
                assert sorted(band["targets"]) == sorted(TARGETS)


def test_the_panel_results_name_version_2_and_record_no_bitcoin_fact(repo_root):
    v = _values(repo_root, "01_panel")
    assert v["protocol_version"] == 2 and v["target_ids"] == TARGETS
    assert v["cell_totals"]["P"]["full"] == 24 and v["cell_totals"]["S1"]["full"] == 72 and v["cell_totals"]["S2"]["full"] == 576
    assert "cbbtcusd_cross_check" not in v and "priceusd_definition" not in v


@pytest.mark.parametrize("nb", ["01_panel", "02_primary", "03_secondary", "04_robustness", "05_diagnostics"])
def test_no_v2_results_file_names_bitcoin_or_the_banned_phrase(repo_root, nb):
    text = (repo_root / RESULTS / f"{nb}.json").read_text(encoding="utf-8").lower()
    for word in ("btc_coinmetrics", "bitcoin", "cbbtcusd", "priceusd"):
        assert word not in text, word
    assert power_rules.BANNED_PHRASE not in text


def test_no_v2_notebook_or_sources_text_uses_the_banned_phrase(repo_root):
    """The protocol defines the phrase (labels.banned_phrase); no v2 notebook or sources text may use it."""
    root = repo_root / "research/phase2/v2"
    paths = sorted(p for p in root.glob("notebooks/*") if p.is_file()) + [root / "sources_and_modifications.md"]
    assert paths
    for path in paths:
        assert power_rules.BANNED_PHRASE not in path.read_text(encoding="utf-8").lower(), path.name
