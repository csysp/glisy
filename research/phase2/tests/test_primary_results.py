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
    "p_out_of_sample": "out_of_sample",
    "p_full": "full",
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


# ---- the evidence bar (D-05, D-16) -----------------------------------------------------------------


def _walk_strings(node):
    if isinstance(node, str):
        yield node
    elif isinstance(node, dict):
        for key, value in node.items():
            yield from _walk_strings(key)
            yield from _walk_strings(value)
    elif isinstance(node, list):
        for item in node:
            yield from _walk_strings(item)


def _recompute_bar(values, protocol):
    bar = values["evidence_bar"]
    in_sample = values["p_in_sample_purged"]
    # a survivor's stored one-sided out-of-sample p is the only value the rule reads besides the cells
    oos_cells = [dict(c, one_sided_p=bar["oos_p"].get(c["cell_id"], 1.0)) for c in values["p_out_of_sample"]["cells"]]
    return power_rules.evidence_bar(
        in_sample["cells"],
        oos_cells,
        family="P",
        family_alpha=in_sample["alpha"],
        oos_alpha=float(protocol["evidence_bar"]["oos_alpha"]),
    )


def test_the_recorded_evidence_bar_equals_the_pinned_rule_recomputed_from_the_stored_cells(values, protocol):
    bar = values["evidence_bar"]
    stored = {k: v for k, v in bar.items() if k != "oos_r"}
    assert stored == _recompute_bar(values, protocol)
    assert set(bar) == {"family", "survivors", "kept_sign", "oos_p", "threshold", "passing", "met", "oos_r"}
    assert bar["family"] == "P"


def test_the_survivors_are_the_in_sample_cells_at_or_below_the_family_alpha_and_the_threshold_follows(values, protocol):
    bar = values["evidence_bar"]
    in_sample = values["p_in_sample_purged"]
    survivors = [c["cell_id"] for c in in_sample["cells"] if c["adjusted_p"] <= float(protocol["families"]["P"]["alpha"])]
    assert bar["survivors"] == survivors == in_sample["survivors"]
    assert set(bar["kept_sign"]) == set(bar["oos_p"]) == set(bar["oos_r"]) == set(survivors)
    oos_alpha = float(protocol["evidence_bar"]["oos_alpha"])
    assert bar["threshold"] == (oos_alpha / len(survivors) if survivors else None)
    assert [c["cell_id"] for c in bar["passing"]] == [
        cid for cid in survivors if bar["kept_sign"][cid] and bar["oos_p"][cid] <= bar["threshold"]
    ]
    assert bar["met"] is bool(bar["passing"])


def test_evidence_bar_met_is_a_bool_equal_to_the_bars_verdict(values):
    assert isinstance(values["evidence_bar_met"], bool)
    assert values["evidence_bar_met"] == values["evidence_bar"]["met"]


def test_no_secondary_family_cell_appears_in_the_evidence_bar_or_anywhere_in_the_file(values, repo_root):
    for text in _walk_strings(values["evidence_bar"]):
        assert not text.startswith(("S1|", "S2|")), text
    raw = (repo_root / RESULTS).read_text(encoding="utf-8")
    assert "S1|" not in raw and "S2|" not in raw


def _planted(cell_id, r, adjusted_p, one_sided_p=None, family="P"):
    cell = {"cell_id": cell_id, "family": family, "target": "t", "h": 1, "lag": 0, "predictor": "level", "r": r, "adjusted_p": adjusted_p}
    if one_sided_p is not None:
        cell["one_sided_p"] = one_sided_p
    return cell


def test_the_rule_the_recomputation_uses_is_not_vacuous_on_planted_survivors():
    in_sample = [_planted("a", 0.4, 0.01), _planted("b", -0.4, 0.03), _planted("c", 0.3, 0.2)]
    oos = [_planted("a", 0.2, 0.5, 0.02), _planted("b", 0.2, 0.5, 0.001), _planted("c", 0.3, 0.5, 0.0001)]
    bar = power_rules.evidence_bar(in_sample, oos, family="P", family_alpha=0.04, oos_alpha=0.05)
    assert bar["survivors"] == ["a", "b"] and bar["threshold"] == 0.025  # 0.05 divided by two survivors
    assert bar["kept_sign"] == {"a": True, "b": False}  # b flipped sign out of sample, so it cannot pass
    assert [c["cell_id"] for c in bar["passing"]] == ["a"] and bar["met"] is True
    with pytest.raises(ValueError, match="primary family"):
        power_rules.evidence_bar(in_sample, oos, family="S1", family_alpha=0.008, oos_alpha=0.05)
    secondary = [_planted("s", 0.5, 0.0, family="S1")]
    with pytest.raises(ValueError, match="primary family only"):
        power_rules.evidence_bar(secondary, [_planted("s", 0.5, 0.0, 0.0, family="S1")], family_alpha=0.04, oos_alpha=0.05)
