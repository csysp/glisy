"""Sign test for the dollar pillar (V-05, D-16).

A 5 percent rise of the dollar against all six members lowers pillar 3 (x3 = -g(D)) and does
not raise the headline, all else equal. The members enter as ``rate ** exponent`` with the
quote directions of the methodology file, so scaling DEXUSEU and DEXUSUK (US dollars per
unit) by 1/1.05 and DEXJPUS, DEXCAUS, DEXSDUS and DEXSZUS (units per US dollar) by 1.05
moves the index by exactly 1.05 because the six exponents sum to 1.
"""

from __future__ import annotations

import functools

import numpy as np
import pandas as pd

import obs_builder
from liqindex import compare, pipeline
from liqio.methodology_file import load_methodology

START = "2015-03-01"
USD_PER_UNIT = ("DEXUSEU", "DEXUSUK")
UNITS_PER_USD = ("DEXJPUS", "DEXCAUS", "DEXSDUS", "DEXSZUS")


@functools.lru_cache(maxsize=None)
def _params():
    params, _digest = load_methodology()
    return params


@functools.lru_cache(maxsize=None)
def _base():
    return obs_builder.build(41)


@functools.lru_cache(maxsize=None)
def _runs():
    obs = _base()
    shocked = obs.copy()
    late = shocked["obs_date"] >= START
    for sid in USD_PER_UNIT:
        mask = late & (shocked["series_id"] == sid)
        shocked.loc[mask, "value"] = shocked.loc[mask, "value"] / 1.05
    for sid in UNITS_PER_USD:
        mask = late & (shocked["series_id"] == sid)
        shocked.loc[mask, "value"] = shocked.loc[mask, "value"] * 1.05
    params = _params()
    return (
        pipeline.compute_monthly(obs, params, end="2016-12"),
        pipeline.compute_monthly(shocked, params, end="2016-12"),
    )


def test_the_six_exponents_sum_to_one_and_have_the_quote_directions_assumed_here():
    members = {m["series_id"]: m["exponent"] for m in _params()["dollar_index"]["members"]}
    assert abs(sum(abs(e) for e in members.values()) - 1.0) < 1e-12
    assert all(members[s] < 0 for s in USD_PER_UNIT)
    assert all(members[s] > 0 for s in UNITS_PER_USD)
    # dividing a usd-per-unit rate by 1.05 and multiplying a units-per-usd rate by 1.05 multiplies
    # the daily index by 1.05 ** (sum of -exponent over the first group + exponent over the second)
    power = sum(-members[s] for s in USD_PER_UNIT) + sum(members[s] for s in UNITS_PER_USD)
    assert abs(power - 1.0) < 1e-12


def test_a_five_percent_dollar_rise_raises_the_monthly_index_by_five_percent_from_the_change():
    before, after = _runs()
    ratio = after["D"] / before["D"]
    period = pd.Period("2015-03", freq="M")
    assert np.allclose(ratio.loc[period:].to_numpy(), 1.05, rtol=1e-9, atol=0)
    assert np.allclose(ratio.loc[: period - 1].to_numpy(), 1.0, rtol=1e-12, atol=0)


def test_the_dollar_pillar_falls_and_the_headline_does_not_rise():
    before, after = _runs()
    period = pd.Period("2015-03", freq="M")
    assert after.loc[period, "x3"] < before.loc[period, "x3"]
    # growth of D rises by 0.5 * 2 * ln(1.05) + 0.5 * ln(1.05) in the first month, so x3 = -g(D) falls by that much
    assert compare.close(before.loc[period, "x3"] - after.loc[period, "x3"], 1.5 * float(np.log(1.05)), rel=1e-9)
    assert after.loc[period, "z3"] < before.loc[period, "z3"]
    assert after.loc[period, "score"] <= before.loc[period, "score"]
    assert after.loc[period, "score_equal"] <= before.loc[period, "score_equal"]
    assert after.loc[period, "score_w45_35_20"] <= before.loc[period, "score_w45_35_20"]
    # pillars 1 and 2 do not involve the dollar index
    for column in ("x1", "x2", "F", "R", "M"):
        assert np.array_equal(after[column].to_numpy(), before[column].to_numpy(), equal_nan=True)
    # months before the change are untouched
    earlier = pd.Period("2015-02", freq="M")
    assert compare.close(after.loc[earlier, "score"], before.loc[earlier, "score"])
