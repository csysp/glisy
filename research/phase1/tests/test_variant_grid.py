"""The pre-registered variant grid (plan 02-11; D-05, D-10, D-16, V-18).

Variants are reported, never adopted: they run on a deep copy of the parameters, on
substituted stage functions or on a transformed copy of the observations, and the formula
package, the methodology file and the pre-registered file are not touched. The unit tests
use the synthetic observations of ``obs_builder`` (no real index value); the tests that
name the real inputs say so.
"""

from __future__ import annotations

import copy
import functools
import json
import math
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

import obs_builder
import variant_grid as vg
from liqindex import pipeline
from liqio.methodology_file import load_methodology

REPO = Path(__file__).resolve().parents[3]
RESULTS = REPO / "research" / "phase1" / "results" / "02_variants.json"
END = "2016-12"


@functools.lru_cache(maxsize=None)
def _params():
    params, _digest = load_methodology()
    return params


@functools.lru_cache(maxsize=None)
def _obs(seed=11, end=END):
    return obs_builder.build(seed, end=end)


@functools.lru_cache(maxsize=None)
def _frozen(seed=11, end=END):
    return vg.run_variant("norm_robust_z", _obs(seed, end), _params(), end=end)


# -- tracer: growth_6m and the metrics ---------------------------------------------------


def test_growth_6m_uses_a_single_six_month_leg_on_a_copy_of_the_parameters():
    params = _params()
    before = copy.deepcopy(params)
    frame = vg.run_variant("growth_6m", _obs(), params, end=END)
    assert params == before  # the original parameters are unchanged
    assert list(frame.columns) == list(_frozen().columns)
    assert list(vg.variant_params("growth_6m", params)["growth"]["legs"]) == [
        {"weight": 1.0, "annualisation": 2.0, "lag": 6}
    ]
    assert params["growth"]["legs"] != vg.variant_params("growth_6m", params)["growth"]["legs"]
    expected = 2.0 * np.log(frame["F"] / frame["F"].shift(6))
    np.testing.assert_allclose(frame["g.F"].to_numpy(float), expected.to_numpy(float), rtol=1e-12, equal_nan=True)
    assert not frame["x1"].equals(_frozen()["x1"])


def test_the_frozen_ids_all_map_to_the_one_frozen_run():
    frozen = _frozen()
    for variant_id in vg.FROZEN_IDS:
        pd.testing.assert_frame_equal(vg.run_variant(variant_id, _obs(), _params(), end=END), frozen)
    direct = pipeline.compute_monthly(_obs(), _params(), end=END)
    pd.testing.assert_frame_equal(frozen, direct, check_exact=True)


def test_variant_metrics_has_every_pre_registered_statistic_on_both_spans():
    prereg = vg.load_prereg()
    frozen = _frozen()
    metrics = vg.variant_metrics(vg.run_variant("growth_6m", _obs(), _params(), end=END), frozen, prereg)
    own, common = metrics["own_span"], metrics["common_months"]
    assert set(own) == {"n", "first", "last", "band_shares", "tv_distance", "r_z1_z2"}
    assert set(common) == {
        "n", "variant", "frozen", "mean_abs_headline_diff", "max_abs_headline_diff", "share_band_differs"
    }
    assert own["n"] > 0 and common["n"] > 0
    assert common["variant"]["n"] == common["frozen"]["n"] == common["n"]
    assert math.isclose(sum(own["band_shares"]), 1.0)
    assert 0.0 <= own["tv_distance"] <= 1.0
    assert 0.0 <= common["mean_abs_headline_diff"] <= common["max_abs_headline_diff"] <= 100.0
    assert 0.0 <= common["share_band_differs"] <= 1.0
    # the common months are inside both spans and the frozen first print is not the warm-up month
    assert common["frozen"]["first"] == "2014-01"
    assert common["n"] <= own["n"]


def test_comparing_the_frozen_run_with_itself_gives_zero_differences():
    prereg = vg.load_prereg()
    frozen = _frozen()
    metrics = vg.variant_metrics(frozen, frozen, prereg)
    common = metrics["common_months"]
    assert common["n"] == metrics["own_span"]["n"] > 0
    assert common["mean_abs_headline_diff"] == common["max_abs_headline_diff"] == 0.0
    assert common["share_band_differs"] == 0.0
    assert vg.frozen_metrics(frozen, prereg) == metrics["own_span"]


def test_the_variant_table_of_the_executed_notebook_has_growth_6m_and_the_frozen_metrics():
    results = json.loads(RESULTS.read_text(encoding="utf-8"))
    values = results["values"]
    entry = values["variants"]["value"]["growth_6m"]
    assert entry["status"] == "run" and entry["adopted"] is False
    assert entry["metrics"]["own_span"]["n"] > 0
    frozen = values["frozen"]["value"]
    assert frozen["n"] >= entry["metrics"]["common_months"]["n"] > 0
    assert results["notebook"] == "02_variants"
    assert results["vintage"] == "current vintage"
