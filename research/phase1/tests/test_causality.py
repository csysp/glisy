"""Causality of the GLI v1.0 formula (V-03, D-16).

The value at month t is unchanged when later observations are appended, dropped or
altered: every window ends at t and the pipeline is one vectorised path, so a print is the
last row of the history. Synthetic observations only.
"""

from __future__ import annotations

import functools

import numpy as np
import pandas as pd
import pytest

import obs_builder
from liqindex import compare, pipeline
from liqio.methodology_file import load_methodology

MONTHS = ("2013-12", "2014-01", "2015-06", "2016-12")
END = "2016-12"


@functools.lru_cache(maxsize=None)
def _params():
    params, _digest = load_methodology()
    return params


@functools.lru_cache(maxsize=None)
def _obs():
    return obs_builder.build(31)


@functools.lru_cache(maxsize=None)
def _full():
    return pipeline.compute_monthly(_obs(), _params(), end=END)


def _month_end_stamp(month):
    return f"{month}-31"  # sorts after every date of the month and before every later date


def _row_problems(expected, actual):
    """Every column compared: floats by ``close``, bands, flags and display text exactly."""
    problems = []
    for column in expected.index:
        e, a = expected[column], actual[column]
        if isinstance(e, (float, np.floating)) and isinstance(a, (float, np.floating)):
            same = compare.close(float(a), float(e))
        else:
            same = compare.compare_rows({column: e}, {column: a}, exact_keys=(column,), float_keys=()) == []
        if not same:
            problems.append(f"{column}: expected {e} got {a}")
    return problems


@pytest.mark.parametrize("month", MONTHS)
def test_the_value_at_t_does_not_depend_on_observations_after_t(month):
    params = _params()
    period = pd.Period(month, freq="M")
    columns = pipeline.stage_columns(params)
    upto = _obs()[_obs()["obs_date"] <= _month_end_stamp(month)]
    short = pipeline.compute_monthly(upto, params, end=month)
    assert short.index[-1] == period
    expected, actual = _full().loc[period], short.loc[period]
    assert list(short.columns) == columns
    assert _row_problems(expected, actual) == []
    assert np.isfinite(actual["score"])  # a scored month, not an all-missing row that trivially agrees


@pytest.mark.parametrize("month", MONTHS)
def test_altering_observations_after_t_leaves_row_t_unchanged(month):
    params = _params()
    period = pd.Period(month, freq="M")
    later = _obs()["obs_date"] > _month_end_stamp(month)
    assert later.any() or month == END
    uniform = _obs().copy()
    uniform.loc[later, "value"] = uniform.loc[later, "value"] * 1.5  # the plan's alteration
    jagged = _obs().copy()  # a non-uniform alteration does not cancel in growth rates
    factors = 1.0 + 0.5 * (np.arange(int(later.sum())) % 7) / 6.0
    jagged.loc[later, "value"] = jagged.loc[later, "value"].to_numpy() * factors
    for altered in (uniform, jagged):
        run = pipeline.compute_monthly(altered, params, end=END)
        assert _row_problems(_full().loc[period], run.loc[period]) == []
        if month != END:
            # later rows do change, so the agreement at t is not vacuous
            after = period + 1
            assert not compare.close(float(run.loc[after, "x2"]), float(_full().loc[after, "x2"]))


@pytest.mark.parametrize("month", MONTHS)
def test_the_check_would_notice_an_altered_observation_in_month_t(month):
    params = _params()
    period = pd.Period(month, freq="M")
    altered = _obs().copy()
    mask = (altered["series_id"] == "us_m2") & (altered["obs_date"] == month)
    assert mask.sum() == 1
    altered.loc[mask, "value"] = altered.loc[mask, "value"] * 1.5
    run = pipeline.compute_monthly(altered, params, end=END)
    assert _row_problems(_full().loc[period], run.loc[period]) != []
