"""The robustness results are complete and stay descriptive (plan 03-10, D-04, D-07, T-3-39, T-3-40).

Reads the committed results of notebooks 04_robustness and 05_diagnostics and checks, from the files only:

* the four pre-registered sub-samples of family P are present, each with its 28 cells and a role string that
  says it is a descriptive companion that cannot change the evidence bar;
* every label is one of the three pre-registered label constants, and the banned phrase never appears;
* neither results file has a key named ``evidence_bar`` (the verdict lives only in the primary notebook).

Research tooling for brief phase 2, not the ``gli`` package (K36).
"""

from __future__ import annotations

import json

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
