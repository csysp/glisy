"""Stage semantics of the GLI v1.0 formula (RESEARCH 4.2, 4.3; plan 02-06 Task 2).

Every case is built by hand or from the seeded synthetic observations; parameters come from
``load_methodology()``. The naive reference in this file (``statistics.median`` and plain
loops) reads the written algorithm of RESEARCH 4.2 a second time inside the test; it is not
the independent oracle of plan 02-07.
"""

from __future__ import annotations

import copy
import functools
import math
import statistics

import numpy as np
import pandas as pd
import pytest

import obs_builder
from liqindex import compare, pipeline, stages
from liqio.methodology_file import load_methodology

K, CLIP = 1.4826, 3.0


@functools.lru_cache(maxsize=None)
def _params():
    params, _digest = load_methodology()
    return params


@functools.lru_cache(maxsize=None)
def _obs(seed=21):
    return obs_builder.build(seed)


@functools.lru_cache(maxsize=None)
def _frame(seed=21):
    return pipeline.compute_monthly(_obs(seed), _params(), end="2016-12")


def _rows(series_id, pairs):
    return [(series_id, d, float(v)) for d, v in pairs]


def _obs_frame(records):
    frame = pd.DataFrame.from_records(records, columns=["series_id", "obs_date", "value"])
    frame["series_id"] = frame["series_id"].astype(object)
    frame["obs_date"] = frame["obs_date"].astype(object)
    return frame


def _p(text):
    return pd.Period(text, freq="M")


# -- aggregation -------------------------------------------------------------------


def test_avg_aggregation_counts_observations_and_never_fills():
    wednesdays_2020_01 = ["2020-01-01", "2020-01-08", "2020-01-15", "2020-01-22", "2020-01-29"]
    records = _rows("us_tga", zip(wednesdays_2020_01, [10, 20, 30, 40, 50]))  # five Wednesdays
    records += _rows("us_tga", zip(["2020-02-05", "2020-02-12", "2020-02-19", "2020-02-26"], [1, 2, 3, 6]))
    records += _rows("us_tga", zip(["2020-03-04", "2020-03-11", "2020-03-18"], [7, 8, 9]))  # only three
    monthly = stages.aggregate_inputs(_obs_frame(records), _params(), end="2020-04")
    assert monthly.loc[_p("2020-01"), "us_tga"] == 30.0  # mean of five values
    assert monthly.loc[_p("2020-02"), "us_tga"] == 3.0  # mean of four values
    assert math.isnan(monthly.loc[_p("2020-03"), "us_tga"])  # three observations: missing
    assert math.isnan(monthly.loc[_p("2020-04"), "us_tga"])  # no observation: missing, not filled
    assert monthly["us_fed_total_assets"].isna().all()  # a series with no observations is all missing


def test_native_aggregation_passes_months_through_and_ignores_outside_dates():
    records = _rows("jp_boj_assets", [("2003-01", 11), ("2020-01", 5), ("2020-03", 7), ("2021-01", 99)])
    records += _rows("us_tga", [("2002-12-04", 1e9), ("2002-12-11", 1e9), ("2002-12-18", 1e9), ("2002-12-25", 1e9)])
    monthly = stages.aggregate_inputs(_obs_frame(records), _params(), end="2020-06")
    assert str(monthly.index[0]) == "2003-01" and str(monthly.index[-1]) == "2020-06"
    assert monthly.loc[_p("2020-01"), "jp_boj_assets"] == 5.0
    assert monthly.loc[_p("2020-03"), "jp_boj_assets"] == 7.0
    assert math.isnan(monthly.loc[_p("2020-02"), "jp_boj_assets"])
    assert monthly.loc[_p("2003-01"), "jp_boj_assets"] == 11.0
    assert monthly["jp_boj_assets"].notna().sum() == 3  # 2021-01 is after the end month
    assert monthly["us_tga"].isna().all()  # December 2002 is before inputs_start


def test_native_input_with_two_values_in_a_month_is_an_error():
    records = _rows("jp_boj_assets", [("2020-01", 5), ("2020-01", 6)])
    with pytest.raises(ValueError):
        stages.aggregate_inputs(_obs_frame(records), _params(), end="2020-02")


# -- dollar index ------------------------------------------------------------------


def _weekdays(year, month):
    return [d.date().isoformat() for d in pd.bdate_range(f"{year}-{month:02d}-01", periods=40) if d.month == month]


def _h10_records(days, *, drop=None):
    """Six H.10 members with strongly varying rates; ``drop`` maps series id to days left out."""
    base = {"DEXUSEU": 1.1, "DEXJPUS": 110.0, "DEXUSUK": 1.3, "DEXCAUS": 1.35, "DEXSDUS": 9.5, "DEXSZUS": 0.95}
    out = []
    for n, day in enumerate(days):
        for sid, level in base.items():
            if drop and day in drop.get(sid, ()):
                continue
            out.append((sid, day, level * (1.0 + 0.15 * math.sin(n + len(sid)))))
    return out


def _naive_daily_index(params, rates):
    value = params["dollar_index"]["level_constant"]
    for member in params["dollar_index"]["members"]:
        value *= rates[member["series_id"]] ** member["exponent"]
    return value


def test_dollar_index_is_the_mean_of_daily_values_not_the_index_of_mean_rates():
    params = _params()
    days = _weekdays(2020, 6)
    records = _h10_records(days)
    monthly = stages.dollar_index_monthly(_obs_frame(records), params, end="2020-06")
    by_day = {}
    for sid, day, value in records:
        by_day.setdefault(day, {})[sid] = value
    daily = [_naive_daily_index(params, by_day[d]) for d in days]
    expected = sum(daily) / len(daily)
    assert compare.close(monthly.loc[_p("2020-06")], expected)
    mean_rates = {sid: sum(by_day[d][sid] for d in days) / len(days) for sid in by_day[days[0]]}
    index_of_means = _naive_daily_index(params, mean_rates)
    assert not compare.close(expected, index_of_means, rel=1e-4)  # the two readings genuinely differ
    assert not compare.close(monthly.loc[_p("2020-06")], index_of_means, rel=1e-4)


def test_dollar_index_skips_days_missing_a_member_and_needs_fifteen_days():
    params = _params()
    assert params["dollar_index"]["min_days_per_month"] == 15
    days = _weekdays(2020, 6)  # 22 weekdays
    one_missing = _h10_records(days, drop={"DEXJPUS": {days[3]}})
    monthly = stages.dollar_index_monthly(_obs_frame(one_missing), params, end="2020-06")
    kept = [d for d in days if d != days[3]]
    by_day = {}
    for sid, day, value in one_missing:
        by_day.setdefault(day, {})[sid] = value
    expected = sum(_naive_daily_index(params, by_day[d]) for d in kept) / len(kept)
    assert compare.close(monthly.loc[_p("2020-06")], expected)

    def with_usable_days(count):
        drop = {"DEXCAUS": set(days[count:])}  # all other days lack one member
        return stages.dollar_index_monthly(_obs_frame(_h10_records(days, drop=drop)), params, end="2020-06")

    assert math.isnan(with_usable_days(14).loc[_p("2020-06")])  # 14 usable days: missing
    assert np.isfinite(with_usable_days(15).loc[_p("2020-06")])  # 15 usable days: a value


def test_dollar_index_ecb_members_give_the_same_index_as_the_equivalent_h10_rates():
    params = _params()
    days = _weekdays(2020, 6)
    usd, jpy, gbp, cad, sek, chf = 1.1, 120.0, 1.3, 1.3, 10.0, 0.9  # H.10 style rates
    ecb = []
    for day in days:
        ecb += [
            ("ECB_EXR_USD", day, usd),  # USD per EUR
            ("ECB_EXR_JPY", day, jpy * usd),  # JPY per EUR
            ("ECB_EXR_GBP", day, usd / gbp),  # GBP per EUR
            ("ECB_EXR_CAD", day, cad * usd),
            ("ECB_EXR_SEK", day, sek * usd),
            ("ECB_EXR_CHF", day, chf * usd),
        ]
    obs = _obs_frame(ecb)
    value = stages.dollar_index_monthly(obs, params, end="2020-06", source="ecb").loc[_p("2020-06")]
    rates = {"DEXUSEU": usd, "DEXJPUS": jpy, "DEXUSUK": gbp, "DEXCAUS": cad, "DEXSDUS": sek, "DEXSZUS": chf}
    assert compare.close(value, _naive_daily_index(params, rates))
    # a day on which the ECB lacks one currency is skipped; H.10 days are never mixed in
    short = obs[~((obs["series_id"] == "ECB_EXR_CHF") & (obs["obs_date"].isin(days[:7])))]  # 15 usable days
    value_short = stages.dollar_index_monthly(short, params, end="2020-06", source="ecb").loc[_p("2020-06")]
    assert compare.close(value_short, value)  # constant rates, so the mean of the remaining days is the same
    shorter = obs[~((obs["series_id"] == "ECB_EXR_CHF") & (obs["obs_date"].isin(days[:8])))]  # 14 usable days
    assert math.isnan(stages.dollar_index_monthly(shorter, params, end="2020-06", source="ecb").loc[_p("2020-06")])


# -- levels, growth, pillars -------------------------------------------------------


def test_levels_apply_sign_scale_and_k_in_listed_order():
    params = _params()
    index = pd.period_range("2020-01", "2020-01", freq="M")
    monthly = pd.DataFrame({name: [float(i + 2)] for i, name in enumerate(params["inputs"])}, index=index)
    d = pd.Series([1.5], index=index)
    levels = stages.aggregate_levels(monthly, d, params)
    inputs = params["inputs"]
    k = {c: v["value"] for c, v in params["fx"]["k"].items()}

    def usd(name, sign=1.0, cur=None):
        return sign * inputs[name]["scale"] * monthly[name].iloc[0] * (k[cur] if cur else 1.0)

    f = usd("us_fed_total_assets") + usd("us_tga", -1.0) + usd("us_on_rrp", -1.0)
    r = usd("ea_eurosystem_assets", cur="EUR") + usd("jp_boj_assets", cur="JPY") + usd("cn_pboc_assets", cur="CNY")
    m = usd("us_m2") + usd("ea_m2", cur="EUR") + usd("jp_m2", cur="JPY") + usd("cn_m2", cur="CNY")
    assert list(levels.columns) == ["F", "R", "M", "D"]
    assert compare.close(levels["F"].iloc[0], f)
    assert compare.close(levels["R"].iloc[0], r)
    assert compare.close(levels["M"].iloc[0], m)
    assert levels["D"].iloc[0] == 1.5
    monthly.loc[index[0], "us_tga"] = math.nan  # a missing term makes the level missing
    assert math.isnan(stages.aggregate_levels(monthly, d, params)["F"].iloc[0])


def test_growth_of_a_series_doubling_every_twelve_months_is_ln_two():
    legs = _params()["growth"]["legs"]
    index = pd.period_range("2010-01", "2013-12", freq="M")
    level = pd.Series([2.0 ** (n / 12.0) for n in range(len(index))], index=index)
    g = stages.growth(pd.DataFrame({"F": level}), legs)
    assert list(g.columns) == ["g.F"]
    assert g["g.F"].iloc[:12].isna().all() and g["g.F"].iloc[12:].notna().all()
    # 0.5 * 2 * ln(2^(6/12)) + 0.5 * ln(2) = ln(2)
    assert np.allclose(g["g.F"].iloc[12:].to_numpy(), math.log(2.0), rtol=0, atol=1e-12)


def test_growth_lags_count_calendar_months_across_a_gap():
    legs = _params()["growth"]["legs"]
    index = pd.period_range("2010-01", "2012-12", freq="M")
    level = pd.Series([100.0 * 1.01 ** n for n in range(len(index))], index=index)
    gapped = level.copy()
    gapped.loc[_p("2011-03")] = math.nan  # a missing month stays in the index
    g = stages.growth(pd.DataFrame({"F": gapped}), legs)["g.F"]
    clean = stages.growth(pd.DataFrame({"F": level}), legs)["g.F"]
    # the gap removes t = 2011-03 itself, t - 6 = 2011-03 (t = 2011-09) and t - 12 = 2011-03 (t = 2012-03)
    assert set(g.index[g.isna() & clean.notna()]) == {_p("2011-03"), _p("2011-09"), _p("2012-03")}
    assert compare.close(g.loc[_p("2012-06")], clean.loc[_p("2012-06")])
    # with rows removed instead of NaN the index has a gap and is refused, never silently shifted by rows
    with pytest.raises(ValueError):
        stages.growth(pd.DataFrame({"F": level.drop(_p("2011-03"))}), legs)


def test_growth_refuses_a_non_positive_level():
    index = pd.period_range("2010-01", "2011-06", freq="M")
    level = pd.Series(np.linspace(1.0, 2.0, len(index)), index=index)
    level.iloc[5] = -1.0
    with pytest.raises(ValueError):
        stages.growth(pd.DataFrame({"F": level}), _params()["growth"]["legs"])


def test_pillar_signals_follow_the_listed_terms():
    params = _params()
    index = pd.period_range("2020-01", "2020-03", freq="M")
    g = pd.DataFrame(
        {"g.F": [0.1, 0.2, 0.3], "g.R": [0.0, 0.1, 0.2], "g.M": [0.05, 0.06, 0.07], "g.D": [0.01, -0.02, 0.03]},
        index=index,
    )
    x = stages.pillar_signals(g, params)
    assert list(x.columns) == ["x1", "x2", "x3"]
    assert np.allclose(x["x1"], 0.5 * g["g.F"] + 0.5 * g["g.R"], rtol=0, atol=1e-15)
    assert np.allclose(x["x2"], g["g.M"], rtol=0, atol=1e-15)
    assert np.allclose(x["x3"], -g["g.D"], rtol=0, atol=1e-15)


# -- stage one and stage two -------------------------------------------------------


def test_stage_one_on_a_hand_built_window():
    pillar1 = [1.0, 2.0, 3.0, 10.0]  # median 2.5 (mean of 2 and 3), |dev| = 1.5, .5, .5, 7.5, MAD = 1.0
    pillar2 = [-100.0, 0.0, 1.0, 2.0]  # median 0.5, MAD 1.0
    pillar3 = [4.0, 4.0, 4.0, 4.0]  # constant: MAD 0
    windows = np.array([list(zip(pillar1, pillar2, pillar3))])  # (1, 4, 3)
    out = stages.stage_one(windows, mad_scale=K, clip=CLIP)
    assert out.med.shape == (1, 3) and out.z.shape == (1, 4, 3)
    assert out.med[0].tolist() == [2.5, 0.5, 4.0]
    assert out.mad[0].tolist() == [1.0, 1.0, 0.0]
    assert out.mad_zero[0].tolist() == [False, False, True]
    assert out.z[0, :, 0].tolist() == pytest.approx([-1.5 / K, -0.5 / K, 0.5 / K, 3.0])  # 7.5 / K clipped to 3
    assert out.z[0, :, 1].tolist() == pytest.approx([-3.0, -0.5 / K, 0.5 / K, 1.5 / K])  # -100.5 / K clipped to -3
    assert out.z[0, :, 2].tolist() == [0.0, 0.0, 0.0, 0.0]  # constant pillar: z = 0 everywhere


def test_apply_yardstick_is_the_one_place_a_z_is_formed():
    z, zero = stages.apply_yardstick(np.array([0.0, 1.0, 100.0, -100.0]), 1.0, 2.0, mad_scale=K, clip=CLIP)
    assert z.tolist() == pytest.approx([-1.0 / (2 * K), 0.0, 3.0, -3.0])
    assert not zero
    z0, zero0 = stages.apply_yardstick(np.array([5.0, 6.0]), 5.0, 0.0, mad_scale=K, clip=CLIP)
    assert z0.tolist() == [0.0, 0.0] and bool(zero0)
    zn, _ = stages.apply_yardstick(np.array([math.nan]), 5.0, 1.0, mad_scale=K, clip=CLIP)
    assert math.isnan(zn[0])  # a missing value stays missing


def _naive_window(xs, weights):
    """xs: three lists of W window values; returns z, C, median and MAD of C, Z and score."""
    z = []
    for column in xs:
        m = statistics.median(column)
        d = statistics.median([abs(v - m) for v in column])
        z.append([0.0 if d == 0 else max(-CLIP, min(CLIP, (v - m) / (K * d))) for v in column])
    width = len(xs[0])
    C = [weights[0] * z[0][s] + weights[1] * z[1][s] + weights[2] * z[2][s] for s in range(width)]
    mc = statistics.median(C)
    dc = statistics.median([abs(v - mc) for v in C])
    Z = 0.0 if dc == 0 else max(-CLIP, min(CLIP, (C[-1] - mc) / (K * dc)))
    return z, C, mc, dc, Z, 100.0 * 0.5 * (1.0 + math.erf(Z / math.sqrt(2.0)))


def test_stage_two_uses_the_current_windows_z_and_matches_a_naive_reading():
    rng = np.random.default_rng(5)
    x = np.cumsum(rng.normal(size=(30, 3)), axis=0)
    width = 12
    windows = np.moveaxis(np.lib.stride_tricks.sliding_window_view(x, width, axis=0), 2, 1)  # (19, 12, 3)
    one = stages.stage_one(windows, mad_scale=K, clip=CLIP)
    # a month shared by two windows has a different z in each: the z history is never reused
    assert one.z[0, 1, 0] != one.z[1, 0, 0]
    weights = [0.40, 0.35, 0.25]
    two = stages.stage_two(one.z, weights, mad_scale=K, clip=CLIP)
    assert two.C.shape == (19, width) and two.Z.shape == (19,)
    for w in (0, 1, 7, 18):
        columns = [x[w : w + width, i].tolist() for i in range(3)]
        z, C, mc, dc, Z, _ = _naive_window(columns, weights)
        assert np.allclose(one.z[w, :, 0], z[0], rtol=0, atol=1e-12)
        assert np.allclose(two.C[w], C, rtol=0, atol=1e-12)  # C of every in-window month from THIS window's z
        assert compare.close(float(two.medC[w]), mc) and compare.close(float(two.madC[w]), dc)
        assert compare.close(float(two.Z[w]), Z)
        assert two.C_t[w] == two.C[w, -1]
    # a weight variant has its own second stage: its own median, MAD and Z over the same z
    variant = stages.stage_two(one.z, [0.45, 0.35, 0.20], mad_scale=K, clip=CLIP)
    for w in (0, 9):
        columns = [x[w : w + width, i].tolist() for i in range(3)]
        _, _, mc, dc, Z, _ = _naive_window(columns, [0.45, 0.35, 0.20])
        assert compare.close(float(variant.medC[w]), mc) and compare.close(float(variant.madC[w]), dc)
        assert compare.close(float(variant.Z[w]), Z)
    assert not np.allclose(variant.medC, two.medC)


def test_stage_two_sums_left_to_right_and_flags_a_zero_mad_composite():
    z = np.zeros((1, 5, 3))
    two = stages.stage_two(z, [0.4, 0.35, 0.25], mad_scale=K, clip=CLIP)
    assert two.Z.tolist() == [0.0] and two.mad_zero.tolist() == [True]
    z = np.array([[[0.1, 0.2, 0.3], [0.0, 0.0, 0.0], [1.0, 1.0, 1.0]]])
    two = stages.stage_two(z, [0.4, 0.35, 0.25], mad_scale=K, clip=CLIP)
    assert two.C[0, 0] == (0.4 * 0.1 + 0.35 * 0.2) + 0.25 * 0.3
    with pytest.raises(ValueError):
        stages.stage_two(z, [0.5, 0.5], mad_scale=K, clip=CLIP)


# -- headline, bands, display ------------------------------------------------------


def test_headline_and_subscore_are_the_normal_cdf_on_a_hundred_scale():
    assert stages.headline(0.0) == 50.0
    assert stages.headline(3.0) == pytest.approx(99.8650101968, abs=1e-9)
    assert stages.headline(-3.0) == pytest.approx(0.1349898032, abs=1e-9)
    assert stages.subscore(0.0) == 50.0
    assert stages.headline(1.0) == 100.0 * 0.5 * (1.0 + math.erf(1.0 / math.sqrt(2.0)))
    out = stages.headline(np.array([-1.0, 0.0, math.nan, 2.0]))
    assert out[1] == 50.0 and math.isnan(out[2]) and out[0] < 50.0 < out[3]


def test_bands_are_lower_inclusive_and_use_the_unrounded_score():
    edges, names = _params()["bands"]["edges"], _params()["bands"]["names"]
    assert stages.band_of(16.0, edges, names) == "Tightening"
    assert stages.band_of(15.999999999, edges, names) == "Crunch"
    assert stages.band_of(84.0, edges, names) == "Abundant"
    assert stages.band_of(83.999999999, edges, names) == "Expanding"
    assert stages.band_of(31.0, edges, names) == "Neutral"
    assert stages.band_of(30.999999999, edges, names) == "Tightening"
    assert stages.band_of(69.0, edges, names) == "Expanding"
    assert stages.band_of(68.999999999, edges, names) == "Neutral"
    assert stages.band_of(0.0, edges, names) == "Crunch" and stages.band_of(100.0, edges, names) == "Abundant"
    assert stages.band_of(math.nan, edges, names) is None
    # 15.96 displays as 16.0 but is still Crunch: the band comes from the unrounded score
    assert stages.display_score(15.96) == "16.0" and stages.band_of(15.96, edges, names) == "Crunch"
    assert stages.band_index_of(np.array([0.0, 16.0, 31.0, 69.0, 84.0, math.nan]), edges).tolist() == [0, 1, 2, 3, 4, -1]


def test_display_is_half_even_on_the_decimal_repr():
    assert stages.display_score(15.95) == "16.0"  # 15.95 is a tie: the even digit wins (16.0)
    assert stages.display_score(16.05) == "16.0"
    assert stages.display_score(16.15) == "16.2"
    assert stages.display_score(50.0) == "50.0" and stages.display_score(100.0) == "100.0"
    assert stages.display_score(np.float64(49.96)) == "50.0"
    assert stages.display_score(0.04) == "0.0"
    assert stages.display_score(math.nan) is None


# -- pipeline-level behaviour ------------------------------------------------------


def test_score_from_signals_reproduces_compute_monthly_exactly():
    params, frame = _params(), _frame()
    x = frame[["x1", "x2", "x3"]].to_numpy()
    out = pipeline.score_from_signals(x, params)
    width = params["normalisation"]["window"]
    assert len(out["score"]) == len(frame) - width + 1
    tail = frame.iloc[width - 1 :]
    assert np.array_equal(out["score"], tail["score"].to_numpy(), equal_nan=True)
    assert np.array_equal(out["Z"], tail["Z"].to_numpy(), equal_nan=True)
    assert np.array_equal(out["z_t"], tail[["z1", "z2", "z3"]].to_numpy(), equal_nan=True)
    names = params["bands"]["names"]
    bands = [None if i < 0 else names[i] for i in out["band_index"]]
    assert bands == [None if isinstance(b, float) else b for b in tail["band"]]
    # a DataFrame, a different window and different weights go through the same kernels
    again = pipeline.score_from_signals(frame[["x1", "x2", "x3"]], params)
    assert np.array_equal(again["score"], out["score"], equal_nan=True)
    variant = pipeline.score_from_signals(x, params, weights=params["weights"]["variants"]["equal"])
    assert np.array_equal(variant["score"], tail["score_equal"].to_numpy(), equal_nan=True)


def test_the_window_comes_from_the_methodology_dict():
    params = copy.deepcopy(_params())
    params["normalisation"]["window"] = 60
    frame60 = pipeline.compute_monthly(_obs(), params, end="2016-12")
    assert frame60["score"].first_valid_index() == _p("2008-12")  # x starts 2004-01; 60 months later
    out = pipeline.score_from_signals(frame60[["x1", "x2", "x3"]].to_numpy(), params)
    assert np.array_equal(out["score"], frame60["score"].iloc[59:].to_numpy(), equal_nan=True)
    explicit = pipeline.score_from_signals(frame60[["x1", "x2", "x3"]].to_numpy(), _params(), window=60)
    assert np.array_equal(explicit["score"], out["score"], equal_nan=True)


def test_stage_seams_are_substitutable_without_editing_the_package():
    calls = []

    def one(windows, *, mad_scale, clip):
        calls.append("one")
        return stages.stage_one(windows, mad_scale=mad_scale, clip=clip)

    def two(z, weights, *, mad_scale, clip):
        calls.append("two")
        return stages.stage_two(z, weights, mad_scale=mad_scale, clip=clip)

    frame = pipeline.compute_monthly(_obs(), _params(), end="2016-12", stage_one_fn=one, stage_two_fn=two)
    assert calls == ["one", "two", "two", "two"]  # one stage one, then base and each of the two variants
    pd.testing.assert_frame_equal(frame, _frame(), check_exact=True)
    narrow = pipeline.compute_monthly(_obs(), _params(), end="2016-12", weights_variants=False)
    assert "score_equal" not in narrow.columns and "weight_sensitive" not in narrow.columns
    assert list(narrow.columns) == pipeline.stage_columns(_params(), weights_variants=False)
    assert np.array_equal(narrow["score"], _frame()["score"], equal_nan=True)


def test_every_print_matches_a_naive_reading_of_the_written_algorithm():
    params, frame = _params(), _frame()
    width = params["normalisation"]["window"]
    variants = params["weights"]["variants"]
    sets = {"": params["weights"]["base"], "_w45_35_20": variants["w45_35_20"], "_equal": variants["equal"]}
    for month in ("2013-12", "2014-01", "2015-06", "2016-12"):
        t = frame.index.get_loc(_p(month))
        window = frame.iloc[t - width + 1 : t + 1]
        xs = [window[f"x{i}"].tolist() for i in (1, 2, 3)]
        for suffix, weights in sets.items():
            z, C, mc, dc, Z, score = _naive_window(xs, weights)
            row = frame.iloc[t]
            assert compare.close(row[f"medC{suffix}"], mc) and compare.close(row[f"madC{suffix}"], dc)
            assert compare.close(row[f"C{suffix}"], C[-1])
            assert compare.close(row[f"Z{suffix}"], Z)
            assert compare.close(row[f"score{suffix}"], score)
            if suffix == "":
                assert [compare.close(row[f"z{i + 1}"], z[i][-1]) for i in range(3)] == [True] * 3
                assert row["band"] == stages.band_of(score, params["bands"]["edges"], params["bands"]["names"])
                assert [compare.close(row[f"sub{i + 1}"], 100 * 0.5 * (1 + math.erf(z[i][-1] / math.sqrt(2)))) for i in range(3)] == [True] * 3


def test_weight_sensitive_marks_prints_whose_three_bands_differ():
    frame = _frame()
    printed = frame[frame["score"].notna()]
    differ = (printed["band"] != printed["band_w45_35_20"]) | (printed["band"] != printed["band_equal"])
    assert printed["weight_sensitive"].tolist() == differ.tolist()
    assert not frame.loc[frame["score"].isna(), "weight_sensitive"].any()
    assert frame["weight_sensitive"].dtype == bool


def test_a_constant_pillar_gives_z_zero_and_a_mad_zero_flag():
    obs = _obs().copy()
    members = [m["series_id"] for m in _params()["dollar_index"]["members"]]
    # every member rate 1.0 makes the daily and monthly index exactly 1.0, so g(D) and x3 are exactly 0
    obs.loc[obs["series_id"].isin(members), "value"] = 1.0
    frame = pipeline.compute_monthly(obs, _params(), end="2016-12")
    printed = frame[frame["score"].notna()]
    assert len(printed) == 37
    assert (printed["x3"] == 0).all() and printed["mad_zero3"].all() and (printed["z3"] == 0).all()
    assert not printed["mad_zero1"].any() and not printed["mad_zero2"].any()
    assert np.isfinite(printed["score"]).all()


def test_a_window_with_a_missing_month_gives_no_print_and_no_short_window():
    long_obs = obs_builder.build(21, end="2019-12")
    clean = pipeline.compute_monthly(long_obs, _params(), end="2019-12")
    hole = long_obs[~((long_obs["series_id"] == "us_m2") & (long_obs["obs_date"] == "2008-06"))]
    frame = pipeline.compute_monthly(hole, _params(), end="2019-12")
    # M is missing for 2008-06, so g(M) is missing at 2008-06, 2008-12 (6-month leg) and 2009-06 (12-month leg)
    assert frame["x2"].isna().loc[[_p("2008-06"), _p("2008-12"), _p("2009-06")]].all()
    assert frame["x2"].isna().sum() == clean["x2"].isna().sum() + 3
    # every window containing one of those months is unscored: the first scored one is 2009-07 to 2019-06
    assert frame["score"].first_valid_index() == _p("2019-06")
    assert clean["score"].first_valid_index() == _p("2013-12")
    # scored windows do not depend on the hole: they equal the clean run exactly
    tail = frame.loc[_p("2019-06") :, "score"].to_numpy()
    assert np.array_equal(tail, clean.loc[_p("2019-06") :, "score"].to_numpy())


def test_last_complete_month_follows_the_history_end_rule():
    params = _params()
    obs = _obs()
    assert pipeline.last_complete_month(obs, params) == "2016-11"  # no member observation dated after 2016-12
    shorter = obs[~((obs["series_id"] == "ea_m2") & (obs["obs_date"] >= "2016-10"))]
    assert pipeline.last_complete_month(shorter, params) == "2016-09"  # a native input stops after 2016-09
    # an avg input must have its last weekday occurrence (or a later date) in the month
    wednesdays = obs[(obs["series_id"] == "us_tga")]["obs_date"]
    cut = obs[~((obs["series_id"] == "us_tga") & (obs["obs_date"] >= "2016-11-30"))]
    assert "2016-11-30" in set(wednesdays)  # the last Wednesday of 2016-11
    assert pipeline.last_complete_month(cut, params) == "2016-10"
    with pytest.raises(ValueError):
        pipeline.last_complete_month(obs[obs["series_id"] != "us_m2"], params)
