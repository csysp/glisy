"""Completeness and rule-consistency checks of the recorded secondary results (D-04, D-09, D-13, D-16).

Reads ``research/phase2/results/03_secondary.json`` (written by notebook 03_secondary) and the hashed
protocol. It re-derives nothing statistical: it checks that every cell of family S1 is present exactly
once with the protocol's alpha, block, resamples and seed, that each label equals the pre-registered rule
applied to the stored numbers, and that the banned phrase never appears. Research tooling, not the ``gli``
package (K36).
"""

from __future__ import annotations

import json
import re
import tomllib

import power_rules
import pytest

RESULTS = "research/phase2/results/03_secondary.json"
PROTOCOL = "research/phase2/protocol.toml"

CELL_ID = re.compile(r"^(S1)\|([a-z_]+)\|h(\d+)\|l(\d+)\|(d1|d3|d6)$")


@pytest.fixture(scope="module")
def protocol(repo_root):
    return tomllib.loads((repo_root / PROTOCOL).read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def values(repo_root):
    data = json.loads((repo_root / RESULTS).read_text(encoding="utf-8"))
    return {key: entry["value"] for key, entry in data["values"].items()}


def _expected_s1_ids(protocol):
    targets = [t["id"] for t in protocol["targets"]]
    horizons = protocol["horizons"]["values"]
    predictors = protocol["families"]["S1"]["predictors"]
    return {f"S1|{t}|h{h}|l0|{p}" for t in targets for h in horizons for p in predictors}


def test_s1_full_holds_the_84_cells_once_each_under_the_protocols_settings(values, protocol):
    s1 = values["s1_full"]
    ids = [c["cell_id"] for c in s1["cells"]]
    assert len(ids) == len(set(ids)) == s1["n_cells"] == protocol["families"]["S1"]["cells"] == 84
    assert set(ids) == _expected_s1_ids(protocol)
    for cell_id in ids:
        assert CELL_ID.match(cell_id), cell_id
    assert s1["family"] == "S1" and s1["split"] == "full"
    assert s1["alpha"] == protocol["families"]["S1"]["alpha"] == 0.008
    assert s1["block"] == protocol["null"]["block"]
    assert s1["resamples"] == protocol["null"]["resamples"]
    assert s1["seed"] == protocol["null"]["seed"]
    assert s1["undefined"] == 0
    assert set(s1["survivors"]) <= set(ids)
    assert set(s1["survivors"]) == {c["cell_id"] for c in s1["cells"] if c["adjusted_p"] <= s1["alpha"]}


def test_every_s1_label_is_the_pre_registered_rule_applied_to_the_stored_numbers(values):
    s1 = values["s1_full"]
    for cell in s1["cells"]:
        expected = power_rules.label_cell(cell["adjusted_p"], s1["alpha"], cell["hodrick"]["ci_r"], cell["mdc_family"])
        assert cell["label"] == expected, cell["cell_id"]
        assert power_rules.BANNED_PHRASE not in cell["label"].lower()


def test_every_s1_newey_west_column_used_maxlags_of_the_horizon_and_the_change_length(values):
    for cell in values["s1_full"]["cells"]:
        d = int(CELL_ID.match(cell["cell_id"]).group(5)[1:])
        assert cell["newey_west"]["maxlags"] == max(cell["h"], d), cell["cell_id"]
        assert cell["lag"] == 0 and cell["predictor"] in ("d1", "d3", "d6")


def test_the_banned_phrase_does_not_appear_anywhere_in_the_results_file(repo_root):
    text = (repo_root / RESULTS).read_text(encoding="utf-8").lower()
    assert power_rules.BANNED_PHRASE not in text
