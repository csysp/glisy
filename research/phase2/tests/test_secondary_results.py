"""Completeness and rule-consistency checks of the recorded secondary results (D-04, D-09, D-13, D-16).

Reads ``research/phase2/results/03_secondary.json`` (written by notebook 03_secondary), the descriptive
panel facts of ``01_panel.json`` and the hashed protocol. It re-derives nothing statistical: it checks that
every cell of families S1 and S2 is present exactly once on each of the three decision splits with the
protocol's alpha, block, resamples and seed, that each label equals the pre-registered rule applied to the
stored numbers, that the sample size of each cell equals the panel's count, that the lag 1 level companion
of family P is identifiable, that the survivor map agrees with the runs, that no secondary cell id appears in
the primary verdict (D-16), and that the banned phrase never appears. Research tooling, not the ``gli``
package (K36).
"""

from __future__ import annotations

import json
import re
import tomllib

import power_rules
import pytest

RESULTS = "research/phase2/results/03_secondary.json"
PANEL_RESULTS = "research/phase2/results/01_panel.json"
PRIMARY_RESULTS = "research/phase2/results/02_primary.json"
PROTOCOL = "research/phase2/protocol.toml"

SPLITS = ("in_sample_purged", "out_of_sample", "full")
RUN_KEYS = [(family, split) for family in ("S1", "S2") for split in SPLITS]
RUN_PARAMS = [pytest.param(family, split, id=f"{family.lower()}_{split}") for family, split in RUN_KEYS]
CELL_ID = re.compile(r"^(S1|S2)\|([a-z_]+)\|h(\d+)\|l(\d+)\|(level|d1|d3|d6)$")
SECONDARY_ID = re.compile(r"\bS[12]\|[a-z_]+\|h\d+\|l\d+\|(level|d1|d3|d6)\b")


@pytest.fixture(scope="module")
def protocol(repo_root):
    return tomllib.loads((repo_root / PROTOCOL).read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def values(repo_root):
    data = json.loads((repo_root / RESULTS).read_text(encoding="utf-8"))
    return {key: entry["value"] for key, entry in data["values"].items()}


@pytest.fixture(scope="module")
def counts(repo_root):
    data = json.loads((repo_root / PANEL_RESULTS).read_text(encoding="utf-8"))
    return data["values"]["cell_counts"]["value"]


def run_of(values, family, split):
    return values[f"{family.lower()}_{split}"]


def expected_ids(protocol, family):
    targets = [t["id"] for t in protocol["targets"]]
    horizons = protocol["horizons"]["values"]
    spec = protocol["families"][family]
    return {
        f"{family}|{t}|h{h}|l{lag}|{p}"
        for t in targets
        for h in horizons
        for lag in spec["lags"]
        for p in spec["predictors"]
    }


def secondary_ids_in(obj) -> list[str]:
    """Every string anywhere inside ``obj`` that is, or contains, an S1 or S2 cell id."""
    found = []
    if isinstance(obj, dict):
        for key, value in obj.items():
            found += secondary_ids_in(key) + secondary_ids_in(value)
    elif isinstance(obj, (list, tuple)):
        for item in obj:
            found += secondary_ids_in(item)
    elif isinstance(obj, str):
        found += [m.group(0) for m in SECONDARY_ID.finditer(obj)]
    return found


def test_the_results_file_holds_the_six_runs_the_companion_and_the_survivor_map(values):
    for family, split in RUN_KEYS:
        assert f"{family.lower()}_{split}" in values
    for key in ("companion_lag1_ids", "secondary_survivors", "label_counts"):
        assert key in values
    assert "s2_full" in values and "s1_full" in values


@pytest.mark.parametrize("family, split", RUN_PARAMS)
def test_every_run_holds_each_cell_once_under_the_protocols_settings(values, protocol, family, split):
    run = run_of(values, family, split)
    ids = [c["cell_id"] for c in run["cells"]]
    spec = protocol["families"][family]
    assert len(ids) == len(set(ids)) == run["n_cells"] == spec["cells"]
    assert set(ids) == expected_ids(protocol, family)  # every target, horizon, lag and predictor exactly once
    for cell_id in ids:
        assert CELL_ID.match(cell_id), cell_id
    assert run["family"] == family and run["split"] == split
    assert run["alpha"] == spec["alpha"] == (0.008 if family == "S1" else 0.002)
    assert run["block"] == protocol["null"]["block"]
    assert run["resamples"] == protocol["null"]["resamples"]
    assert run["seed"] == protocol["null"]["seed"]
    assert run["undefined"] == 0
    assert set(run["survivors"]) == {c["cell_id"] for c in run["cells"] if c["adjusted_p"] <= run["alpha"]}


def test_the_three_splits_of_a_family_hold_the_same_ids(values):
    for family in ("S1", "S2"):
        sets = [{c["cell_id"] for c in run_of(values, family, split)["cells"]} for split in SPLITS]
        assert sets[0] == sets[1] == sets[2]


def test_every_lag_one_to_six_and_every_predictor_is_recorded_for_s2(values, protocol):
    for split in SPLITS:
        cells = run_of(values, "S2", split)["cells"]
        assert {c["lag"] for c in cells} == set(protocol["lags"]["values"][1:]) == {1, 2, 3, 4, 5, 6}
        assert {c["predictor"] for c in cells} == {"level", "d1", "d3", "d6"}
        assert {c["h"] for c in cells} == set(protocol["horizons"]["values"])
        assert {c["target"] for c in cells} == {t["id"] for t in protocol["targets"]}


@pytest.mark.parametrize("family, split", RUN_PARAMS)
def test_every_label_is_the_pre_registered_rule_applied_to_the_stored_numbers(values, family, split):
    run = run_of(values, family, split)
    for cell in run["cells"]:
        expected = power_rules.label_cell(cell["adjusted_p"], run["alpha"], cell["hodrick"]["ci_r"], cell["mdc_family"])
        assert cell["label"] == expected, cell["cell_id"]
        assert power_rules.BANNED_PHRASE not in cell["label"].lower()


@pytest.mark.parametrize("family, split", RUN_PARAMS)
def test_every_newey_west_column_used_maxlags_of_the_horizon_and_the_change_length(values, family, split):
    for cell in run_of(values, family, split)["cells"]:
        predictor = CELL_ID.match(cell["cell_id"]).group(5)
        d = 0 if predictor == "level" else int(predictor[1:])
        assert cell["newey_west"]["maxlags"] == max(cell["h"], d), cell["cell_id"]
        assert cell["predictor"] == predictor


def test_s1_is_the_changes_at_lag_zero_and_s2_every_predictor_at_lags_one_to_six(values):
    for split in SPLITS:
        assert {(c["lag"], c["predictor"]) for c in run_of(values, "S1", split)["cells"]} == {(0, "d1"), (0, "d3"), (0, "d6")}
        assert all(c["lag"] >= 1 for c in run_of(values, "S2", split)["cells"])


@pytest.mark.parametrize("family, split", RUN_PARAMS)
def test_the_sample_size_of_every_cell_equals_the_panels_count(values, counts, family, split):
    for cell in run_of(values, family, split)["cells"]:
        expected = counts[family][split][f"h{cell['h']}"][f"l{cell['lag']}"][cell["predictor"]]
        assert cell["n"] == expected, cell["cell_id"]


def test_the_lag_one_level_companion_is_the_28_s2_cells_one_per_target_and_horizon(values, protocol):
    companion = values["companion_lag1_ids"]
    assert len(companion) == len(set(companion)) == 28
    assert all(CELL_ID.match(i) and CELL_ID.match(i).group(1) == "S2" for i in companion)
    by_id = {c["cell_id"]: c for c in run_of(values, "S2", "full")["cells"]}
    assert set(companion) <= set(by_id)
    assert all(by_id[i]["lag"] == 1 and by_id[i]["predictor"] == "level" for i in companion)
    assert {(by_id[i]["target"], by_id[i]["h"]) for i in companion} == {
        (t["id"], h) for t in protocol["targets"] for h in protocol["horizons"]["values"]
    }
    # no other S2 cell has lag 1 and the level predictor
    assert {i for i, c in by_id.items() if c["lag"] == 1 and c["predictor"] == "level"} == set(companion)


def test_the_survivor_map_and_label_counts_agree_with_the_runs(values):
    survivors = values["secondary_survivors"]
    labels = values["label_counts"]
    assert set(survivors) == set(labels) == {"S1", "S2"}
    for family, split in RUN_KEYS:
        run = run_of(values, family, split)
        assert survivors[family][split] == run["survivors"]
        assert set(survivors[family]) == set(SPLITS)
        stored = labels[family][split]
        recount = {}
        for cell in run["cells"]:
            recount[cell["label"]] = recount.get(cell["label"], 0) + 1
        assert stored == recount
        assert sum(stored.values()) == run["n_cells"]


def test_the_secondary_id_detector_finds_planted_ids_and_ignores_primary_ids():
    assert secondary_ids_in({"passing": ["P|french_us|h12|l0|level"]}) == []
    assert secondary_ids_in({"a": ["S1|french_us|h1|l0|d1"]}) == ["S1|french_us|h1|l0|d1"]
    assert secondary_ids_in({"S2|btc_coinmetrics|h6|l3|level": 1}) == ["S2|btc_coinmetrics|h6|l3|level"]
    assert secondary_ids_in("see S2|french_us|h12|l6|d6 here") == ["S2|french_us|h12|l6|d6"]


def test_no_s1_or_s2_cell_id_appears_in_the_primary_verdict(repo_root):
    path = repo_root / PRIMARY_RESULTS
    if not path.is_file():
        return  # vacuous: 02_primary.json is written by a parallel plan; the phase gate runs this with both present
    data = json.loads(path.read_text(encoding="utf-8"))
    assert "evidence_bar" in data["values"], "02_primary.json holds no evidence_bar value"
    assert secondary_ids_in(data["values"]["evidence_bar"]["value"]) == []


def test_the_banned_phrase_does_not_appear_anywhere_in_the_results_file(repo_root):
    text = (repo_root / RESULTS).read_text(encoding="utf-8").lower()
    assert power_rules.BANNED_PHRASE not in text
