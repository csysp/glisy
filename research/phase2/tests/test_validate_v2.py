"""The version 2 panel: six French targets, 24, 72 and 576 cells, the same months and prints as version 1.

Loading and cell construction only; no statistic of the index against a return is computed here.
Research tooling, not the ``gli`` package (K36).
"""

from __future__ import annotations

import numpy as np
import nbrun2
import pytest
import returns_loader
from validate import panel as vp


@pytest.fixture(scope="module")
def v1(repo_root):
    return vp.load_panel(repo_root)


@pytest.fixture(scope="module")
def v2(repo_root):
    return vp.load_panel(repo_root, vp.PROTOCOL_FILE_V2)


def test_the_v2_panel_has_the_six_french_targets_and_v1_keeps_seven(v1, v2):
    assert v2.target_ids == returns_loader.TARGET_IDS[:6]
    assert v1.target_ids == returns_loader.TARGET_IDS
    assert v2.monthly.shape == (len(v2.months), 6) and v1.monthly.shape[1] == 7
    assert v2.protocol["meta"]["version"] == 2 and v1.protocol["meta"]["version"] == 1


def test_the_v2_panel_shares_prints_months_and_french_returns_with_v1(v1, v2):
    assert v2.print_months == v1.print_months and v2.months == v1.months and v2.end_month == v1.end_month
    assert np.array_equal(v2.monthly, v1.monthly[:, :6])
    assert v2.predictors == v1.predictors
    for split in vp.SPLITS:
        assert vp.split_span(v2, split) == vp.split_span(v1, split), split


@pytest.mark.parametrize("split", vp.DECISION_SPLITS)
def test_the_v2_families_have_24_72_and_576_cells_without_bitcoin(v2, split):
    counts = {fam: len(vp.family_cells(v2, fam, split)) for fam in ("P", "S1", "S2")}
    assert counts == {"P": 24, "S1": 72, "S2": 576}
    ids = [c.cell_id for fam in ("P", "S1", "S2") for c in vp.family_cells(v2, fam, split)]
    assert len(set(ids)) == len(ids) and not any("btc" in i for i in ids)


def test_a_v2_cell_has_the_same_prints_and_offsets_as_its_v1_twin(v1, v2):
    one = {c.cell_id: c for c in vp.family_cells(v1, "S2", "full")}
    for cell in vp.family_cells(v2, "S2", "full"):
        twin = one[cell.cell_id]
        assert cell.target == twin.target
        assert np.array_equal(cell.x, twin.x) and np.array_equal(cell.offsets, twin.offsets)


def test_a_protocol_whose_targets_are_not_a_leading_run_of_the_loader_is_refused():
    protocol = {"meta": {"version": 2}, "targets": [{"id": "french_developed"}, {"id": "french_us"}]}
    with pytest.raises(ValueError, match="leading run"):
        vp._protocol_target_ids(protocol)
    with pytest.raises(ValueError, match="seven targets"):
        vp._protocol_target_ids({"meta": {"version": 1}, "targets": [{"id": "french_us"}]})


def test_nbrun2_names_the_v2_files_and_picks_the_v2_sources_for_v2_cells(repo_root):
    assert nbrun2.V2_PROTOCOL == vp.PROTOCOL_FILE_V2
    assert nbrun2.V2_FREEZE == v2_freeze_path(repo_root)
    assert nbrun2.sources_file_for(repo_root / "research/phase2/v2/notebooks/x.cells.py") == nbrun2.V2_SOURCES_FILE
    assert nbrun2.sources_file_for(repo_root / "research/phase2/notebooks/x.cells.py") == nbrun2.SOURCES_FILE
    with pytest.raises(ValueError, match="unknown protocol version"):
        nbrun2.Results("x", version=3)


def v2_freeze_path(repo_root) -> str:
    import tomllib

    return tomllib.loads((repo_root / vp.PROTOCOL_FILE_V2).read_text(encoding="utf-8"))["freeze"]["manifest"]


def test_the_v2_sources_text_credits_french_assumes_fair_use_and_names_no_bitcoin_source(repo_root):
    text = (repo_root / nbrun2.V2_SOURCES_FILE).read_text(encoding="utf-8")
    assert text.startswith("## Sources and modifications")
    assert "has not been independently verified" in text and "fair-use basis" in text
    assert "not redistributed" in text and "K29" in text and "modified information" in text
    lowered = text.lower()
    for word in ("coin metrics", "cbbtcusd", "bitcoin", "coinbase", "unverified"):
        assert word not in lowered, word
