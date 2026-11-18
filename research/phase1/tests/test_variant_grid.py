"""The pre-registered variant grid (plan 02-11; D-05, D-10, D-16, V-18).

Unit tests run on the synthetic observations of ``obs_builder`` (made-up, no meaning) unless
a test names the real inputs. Research tooling, not the ``gli`` package (K36).
"""

from __future__ import annotations

import copy
import functools
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

import obs_builder
import variant_grid
from liqindex import pipeline
from liqio.methodology_file import load_methodology

REPO = Path(__file__).resolve().parents[3]
END = "2016-12"


@functools.lru_cache(maxsize=None)
def _params():
    params, _digest = load_methodology()
    return params


@functools.lru_cache(maxsize=None)
def _obs():
    return obs_builder.build(11)


@functools.lru_cache(maxsize=None)
def _frozen():
    return pipeline.compute_monthly(_obs(), _params(), end=END)


@functools.lru_cache(maxsize=None)
def _prereg():
    return variant_grid.load_prereg()


# -- the tracer: one variant (6-month growth only) through the real pipeline ----------------


def test_growth_6m_runs_on_a_copy_of_the_parameters_and_keeps_the_stage_columns():
    params = _params()
    before = copy.deepcopy(params)
    frame = variant_grid.run_variant("growth_6m", _obs(), params, end=END)
    assert params == before  # the original parameter dict is unchanged
    assert list(frame.columns) == pipeline.stage_columns(params)
    assert list(frame.index) == list(_frozen().index)
    # one leg (weight 1.0, annualisation 2.0, lag 6): g = 2 ln(L_t / L_(t-6))
    for name in ("F", "R", "M", "D"):
        level = frame[name]
        expected = 2.0 * np.log(level / level.shift(6))
        pd.testing.assert_series_equal(frame[f"g.{name}"], expected, check_names=False, rtol=1e-12, atol=1e-15)
    both = frame["x2"].notna() & _frozen()["x2"].notna()
    assert both.any() and not np.allclose(frame.loc[both, "x2"], _frozen().loc[both, "x2"])


def test_a_frozen_id_runs_the_frozen_configuration_and_an_unknown_id_is_an_error():
    frame = variant_grid.run_variant("norm_robust_z", _obs(), _params(), end=END)
    pd.testing.assert_frame_equal(frame, _frozen())
    with pytest.raises(ValueError, match="not a pre-registered variant id"):
        variant_grid.run_variant("window_61", _obs(), _params(), end=END)


def test_variant_metrics_carry_every_pre_registered_metric_with_n_stated():
    frame = variant_grid.run_variant("growth_6m", _obs(), _params(), end=END)
    metrics = variant_grid.variant_metrics(frame, _frozen(), _prereg())
    prereg_metrics = _prereg()["variants"]["metrics"]
    assert "N" in prereg_metrics
    for block in ("common", "own"):
        for key in ("N", "first", "last", "band_shares", "tv_distance", "r_z1_z2"):
            assert key in metrics[block], (block, key)
        assert metrics[block]["N"] > 0
        assert len(metrics[block]["band_shares"]) == 5
        assert sum(metrics[block]["band_shares"]) == pytest.approx(1.0)
    for key in ("mean_abs_diff", "max_abs_diff", "share_different_band", "frozen_band_shares"):
        assert key in metrics["common"]
    # the common months are the frozen run's official prints that the variant also scores
    official = _frozen()["official"].to_numpy()
    scored = frame["score"].notna().to_numpy() & (frame.index >= pd.Period("2014-01", freq="M"))
    assert metrics["common"]["N"] == int((official & scored).sum())
    assert metrics["own"]["N"] == int(scored.sum())
    assert metrics["common"]["first"] >= "2014-01"


def test_a_frame_compared_with_itself_differs_by_nothing():
    frozen = _frozen()
    metrics = variant_grid.variant_metrics(frozen, frozen, _prereg())
    common = metrics["common"]
    assert common["N"] == int(frozen["official"].sum())
    assert common["mean_abs_diff"] == 0.0
    assert common["max_abs_diff"] == 0.0
    assert common["share_different_band"] == 0.0
    assert common["tv_distance"] == common["frozen_tv_distance"]
    assert variant_grid.frozen_metrics(frozen, _prereg())["N"] == common["N"]


def test_the_results_file_holds_growth_6m_and_the_frozen_run():
    path = REPO / "research/phase1/results/02_variants.json"
    results = json.loads(path.read_text(encoding="utf-8"))
    values = results["values"]
    assert results["vintage"] == "current vintage"
    assert "growth_6m" in values["variants"]["value"]
    assert values["frozen"]["value"]["N"] > 0
    entry = values["variants"]["value"]["growth_6m"]
    assert entry["common"]["N"] > 0 and entry["own"]["N"] > 0
