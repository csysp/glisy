"""Completeness and rule-consistency of the recorded results of family P (D-04, D-05, D-09, D-16; T-3-34 to T-3-36).

These tests read ``research/phase2/results/02_primary.json`` and the pre-registered protocol. They compute no
statistic of the index against a return: they check that every one of the 28 cells is recorded for each split,
that the run settings equal the protocol's (resamples are never lowered), that each recorded label equals the
pinned labelling rule recomputed from the recorded values, and that the sample sizes equal the counts of the
panel notebook. Research tooling, not the ``gli`` package (K36).
"""

from __future__ import annotations

import json
import tomllib

import power_rules
import pytest

RESULTS = "research/phase2/results/02_primary.json"
PANEL_RESULTS = "research/phase2/results/01_panel.json"
PROTOCOL = "research/phase2/protocol.toml"
LABELS = {power_rules.LABEL_SIGNIFICANT, power_rules.LABEL_NOT_DETERMINED, power_rules.LABEL_EXCLUDED}
SPLIT_KEYS = {
    "p_in_sample_purged": "in_sample_purged",
}


@pytest.fixture(scope="module")
def protocol(repo_root):
    return tomllib.loads((repo_root / PROTOCOL).read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def values(repo_root):
    data = json.loads((repo_root / RESULTS).read_text(encoding="utf-8"))
    return {key: entry["value"] for key, entry in data["values"].items()}


@pytest.fixture(scope="module")
def panel_counts(repo_root):
    data = json.loads((repo_root / PANEL_RESULTS).read_text(encoding="utf-8"))
    return data["values"]["cell_counts"]["value"]["P"]


@pytest.fixture(scope="module")
def expected_ids(protocol):
    horizons = [int(h) for h in protocol["horizons"]["values"]]
    return [f"P|{t['id']}|h{h}|l0|level" for t in protocol["targets"] for h in horizons]


@pytest.mark.parametrize("key", sorted(SPLIT_KEYS))
def test_every_cell_of_family_p_is_recorded_once_with_the_protocols_settings(values, protocol, expected_ids, key):
    result = values[key]
    assert result["family"] == "P" and result["split"] == SPLIT_KEYS[key]
    ids = [c["cell_id"] for c in result["cells"]]
    assert len(ids) == len(set(ids)) == result["n_cells"] == 28 == int(protocol["families"]["P"]["cells"])
    assert ids == expected_ids == values["p_cell_ids"]
    assert result["alpha"] == float(protocol["families"]["P"]["alpha"]) == values["family_alpha"] == 0.04
    assert result["block"] == int(protocol["null"]["block"]) == 6
    assert result["resamples"] == int(protocol["null"]["resamples"]) == 20000
    assert result["seed"] == int(protocol["null"]["seed"]) == 20261118
    assert result["undefined"] == 0
    assert result["survivors"] == [c["cell_id"] for c in result["cells"] if c["adjusted_p"] <= result["alpha"]]


@pytest.mark.parametrize("key", sorted(SPLIT_KEYS))
def test_each_label_is_a_registered_label_and_equals_the_pinned_rule_recomputed(values, key):
    result = values[key]
    for cell in result["cells"]:
        assert cell["label"] in LABELS, cell["cell_id"]
        recomputed = power_rules.label_cell(cell["adjusted_p"], result["alpha"], cell["hodrick"]["ci_r"], cell["mdc_family"])
        assert cell["label"] == recomputed, cell["cell_id"]


@pytest.mark.parametrize("key", sorted(SPLIT_KEYS))
def test_adjusted_p_is_not_below_raw_p_and_n_equals_the_panel_notebooks_count(values, panel_counts, key):
    result = values[key]
    split = SPLIT_KEYS[key]
    for cell in result["cells"]:
        assert cell["adjusted_p"] >= cell["raw_p"], cell["cell_id"]
        assert 0.0 < cell["raw_p"] <= 1.0 and cell["adjusted_p"] <= 1.0
        expected_n = panel_counts[split][f"h{cell['h']}"][f"l{cell['lag']}"]["level"]
        assert cell["n"] == expected_n, cell["cell_id"]


def test_the_results_file_never_uses_the_banned_phrase(repo_root):
    text = (repo_root / RESULTS).read_text(encoding="utf-8")
    assert power_rules.BANNED_PHRASE not in text.lower()
