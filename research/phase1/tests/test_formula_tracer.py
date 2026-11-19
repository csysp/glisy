"""Tracer for the GLI v1.0 formula: synthetic native observations to prints, every stage.

Synthetic data only; no real index value is computed here (plan 02-06). All parameters
come from ``load_methodology()`` (the hashed methodology file).
"""

from __future__ import annotations

import functools
import math

import numpy as np
import pandas as pd
import pytest

import obs_builder
from liqindex import pipeline, stages
from liqio.methodology_file import load_methodology

END = "2016-12"


@functools.lru_cache(maxsize=None)
def _params():
    params, _digest = load_methodology()
    return params


@functools.lru_cache(maxsize=None)
def _obs(seed=11):
    return obs_builder.build(seed)


@functools.lru_cache(maxsize=None)
def _frame(seed=11):
    return pipeline.compute_monthly(_obs(seed), _params(), end=END)


def test_builder_is_deterministic_and_shaped_like_the_inputs_files():
    first, again, other = obs_builder.build(5), obs_builder.build(5), obs_builder.build(6)
    pd.testing.assert_frame_equal(first, again)
    assert not first["value"].equals(other["value"])
    assert list(first.columns) == ["series_id", "obs_date", "value"]
    assert (first["value"] > 0).all()
    params = _params()
    ids = {spec["series_id"] for spec in params["inputs"].values()}
    ids |= {m["series_id"] for m in params["dollar_index"]["members"]} | set(params["fx"]["k"][c]["series"] for c in params["fx"]["k"])
    assert ids <= set(first["series_id"])
    by = {sid: g["obs_date"] for sid, g in first.groupby("series_id")}
    assert by["us_m2"].str.len().eq(7).all()  # monthly stamps YYYY-MM
    assert by["DEXUSEU"].str.len().eq(10).all()
    wed = pd.to_datetime(by["us_tga"]).dt.day_of_week
    fri = pd.to_datetime(by["ea_eurosystem_assets"]).dt.day_of_week
    assert set(wed) == {2} and set(fri) == {4}
    weekdays = pd.to_datetime(by["DEXJPUS"]).dt.day_of_week
    assert (weekdays < 5).all()
    expected_days = len(pd.bdate_range("2002-12-01", "2016-12-31"))
    assert 0 < expected_days - len(by["DEXJPUS"]) < expected_days * 0.05  # a few missing days


def test_compute_monthly_runs_every_stage_to_official_prints():
    params = _params()
    frame = _frame()
    assert isinstance(frame.index, pd.PeriodIndex)
    assert str(frame.index[0]) == "2003-01" and str(frame.index[-1]) == END and len(frame) == 168
    assert list(frame.columns) == pipeline.stage_columns(params)
    assert pipeline.STAGE_COLUMNS == pipeline.stage_columns(params)[len(params["inputs"]) :]
    for column in pipeline.STAGE_COLUMNS:
        assert column in frame.columns

    prior = frame.loc[: pd.Period("2013-11", "M")]
    assert prior["score"].isna().all()
    printed = frame.loc[pd.Period("2013-12", "M") :]
    assert printed["score"].notna().all() and np.isfinite(printed["score"]).all()
    assert not bool(frame.loc[pd.Period("2013-12", "M"), "official"])
    assert frame.loc[pd.Period("2014-01", "M") :, "official"].all()
    assert not frame.loc[: pd.Period("2013-12", "M"), "official"].any()
    # growth starts 2004-01 (the first 12-month lag), so the window of 2013-12 is the first complete one
    assert frame["x1"].first_valid_index() == pd.Period("2004-01", "M")


def test_last_row_is_a_complete_print():
    params = _params()
    frame = _frame()
    row = frame.iloc[-1]
    assert 0.0 < row["score"] < 100.0
    assert row["band"] in params["bands"]["names"]
    assert row["display"] == stages.display_score(row["score"])
    assert len(row["display"].split(".")[1]) == 1
    for name in ("sub1", "sub2", "sub3"):
        assert 0.0 < row[name] < 100.0
    # the headline is the normal CDF of Z (math.erf), unrounded in the frame
    assert row["score"] == pytest.approx(100.0 * 0.5 * (1.0 + math.erf(row["Z"] / math.sqrt(2.0))), rel=1e-12)
    assert abs(row["Z"]) <= params["normalisation"]["clip"]
    for stem in ("z1", "z2", "z3"):
        assert abs(row[stem]) <= params["normalisation"]["clip"]
    # synthetic levels stay positive so growth exists everywhere after the first lag
    assert (frame[["F", "R", "M", "D"]] > 0).all().all()


def test_no_service_package_directory(repo_root):
    assert not (repo_root / "research" / "phase1" / "gli").exists()
    # src/gli is the service package from Phase 4 (K95), so it is no longer asserted absent.
