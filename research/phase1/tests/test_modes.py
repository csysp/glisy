"""Mode rules: publication filter, carry, frozen yardstick, fresh weight, degraded lists, inputs hash (plan 02-10).

Every rule under test is read from the ``[modes]`` tables of the methodology file (D-17, D-32).
The synthetic tier carries the cases that need controlled inputs; the real-data checks read the
committed publisher inputs. Research tooling, not the ``gli`` package (K36).
"""

from __future__ import annotations

import hashlib
import json
import math
from datetime import date

import cases
import numpy as np
import pandas as pd
import pytest
from liqindex import compare, modes, pipeline, stages
from liqio.methodology_file import load_methodology


@pytest.fixture(scope="module")
def loaded():
    return load_methodology()


@pytest.fixture(scope="module")
def params(loaded):
    return loaded[0]


@pytest.fixture(scope="module")
def digest(loaded):
    return loaded[1]


@pytest.fixture(scope="module")
def synth(params):
    return cases.synthetic_obs(params)


def _flash(synth, params, digest, **kw):
    return modes.compute_print(
        synth, params, kind="flash", ref_period="2015-06", asof="2015-07-06", methodology_sha256=digest, **kw
    )


# -- publication rules ------------------------------------------------------------------------


@pytest.mark.parametrize(
    "series_id, obs_date, expected",
    [
        ("us_fed_total_assets", "2015-06-10", date(2015, 6, 11)),  # Wednesday level, lag 1 from the observation
        ("us_on_rrp", "2015-06-10", date(2015, 6, 10)),  # lag 0
        ("ea_eurosystem_assets", "2015-06-26", date(2015, 6, 30)),  # Friday position, Tuesday statement
        ("jp_boj_assets", "2015-06", date(2015, 7, 5)),  # period end plus 5
        ("cn_m2", "2015-06", date(2015, 7, 13)),  # period end plus 13
        ("us_m2", "2015-05", date(2015, 6, 27)),  # period end plus 27
        ("DEXUSEU", "2015-06-26", date(2015, 6, 29)),  # Friday: the next Monday
        ("DEXUSEU", "2015-06-22", date(2015, 6, 29)),  # Monday: the Monday a week later
        ("DEXJPUS", "2015-06-24", date(2015, 6, 29)),  # Wednesday
        ("ECB_EXR_CHF", "2015-06-26", date(2015, 6, 26)),  # ECB reference rates: same day
    ],
)
def test_published_on_follows_the_publication_table(params, series_id, obs_date, expected):
    assert modes.published_on(series_id, obs_date, params) == expected


def test_published_on_refuses_a_series_without_a_rule_and_a_malformed_date(params):
    with pytest.raises(ValueError, match="no publication rule"):
        modes.published_on("not_a_series", "2015-06-10", params)
    with pytest.raises(ValueError, match="ISO day"):
        modes.published_on("us_tga", "2015-06", params)


def test_the_vector_publication_dates_equal_the_scalar_rule_for_every_row(params, synth):
    vector = modes.publication_dates(synth.drop(columns="published"), params)
    scalar = [modes.published_on(s, d, params).isoformat() for s, d in zip(synth["series_id"], synth["obs_date"])]
    assert vector.tolist() == scalar


def test_pseudo_real_time_drops_what_is_published_after_the_as_of_date_and_keeps_the_rest(params, synth):
    plain = synth.drop(columns="published")
    asof = "2015-07-06"
    kept = modes.pseudo_real_time(plain, params, asof)
    expected = [
        modes.published_on(s, d, params) <= date.fromisoformat(asof) for s, d in zip(plain["series_id"], plain["obs_date"])
    ]
    assert kept.index.tolist() == plain.index[expected].tolist()
    pd.testing.assert_frame_equal(kept, plain[expected])
    assert len(kept) < len(plain)
    # the boundary is inclusive: an observation published on the as-of date is kept
    boundary = plain[(plain["series_id"] == "us_tga") & (plain["obs_date"] == "2015-07-01")]  # Wednesday, published 07-02
    assert not modes.pseudo_real_time(boundary, params, "2015-07-01").size
    assert modes.pseudo_real_time(boundary, params, "2015-07-02").shape[0] == 1
    # the precomputed column gives the same answer
    pd.testing.assert_frame_equal(modes.pseudo_real_time(synth, params, asof).drop(columns="published"), kept)


def test_a_series_with_no_publication_rule_is_refused_not_kept_silently(params, synth):
    extra = pd.concat(
        [synth.drop(columns="published").head(3), pd.DataFrame([("mystery", "2015-06-10", 1.0)], columns=["series_id", "obs_date", "value"])]
    )
    with pytest.raises(ValueError, match="no publication rule"):
        modes.pseudo_real_time(extra, params, "2015-07-06")


# -- the flash tracer print ---------------------------------------------------------------------


def test_a_synthetic_flash_print_has_every_field(params, synth, digest):
    result = _flash(synth, params, digest)
    assert result["kind"] == "flash" and result["ref_period"] == "2015-06" and result["asof_date"] == "2015-07-06"
    assert result["label"] == modes.PSEUDO_LABEL
    assert 0.0 <= result["score"] <= 100.0
    assert result["display"] == stages.display_score(result["score"])
    assert result["band"] == stages.band_of(result["score"], params["bands"]["edges"], params["bands"]["names"])
    assert math.isfinite(result["Z"]) and len(result["z"]) == 3 and len(result["sub"]) == 3 and len(result["x"]) == 3
    assert abs(result["Z"]) <= params["normalisation"]["clip"]
    assert set(result["variants"]) == {"w45_35_20", "equal"}
    for variant in result["variants"].values():
        assert set(variant) == {"score", "Z", "band", "display"}
    assert isinstance(result["weight_sensitive"], bool)
    assert result["yardstick_month"] == "2015-05"
    assert 0.0 <= result["fresh_weight_share"] <= 1.0
    for key in ("degraded", "carried", "partial", "stale", "ages"):
        assert key in result
    assert result["degraded"] is bool(result["carried"] or result["partial"] or result["stale"])
    assert result["inputs_canonical"] and result["inputs_hash"]


def test_the_frozen_yardstick_is_the_compute_monthly_row_at_the_yardstick_month(params, synth, digest):
    result = _flash(synth, params, digest)
    filt = modes.pseudo_real_time(synth, params, "2015-07-06")
    assert result["yardstick_month"] == pipeline.last_complete_month(filt, params)
    row = pipeline.compute_monthly(filt, params, end=result["yardstick_month"]).loc[pd.Period(result["yardstick_month"], freq="M")]
    yard = result["yardstick"]
    for i in (1, 2, 3):
        assert yard["med"][i - 1] == row[f"med{i}"] and yard["mad"][i - 1] == row[f"mad{i}"]
    assert yard["medC"] == row["medC"] and yard["madC"] == row["madC"]
    for name, pair in yard["variants"].items():
        assert pair["medC"] == row[f"medC_{name}"] and pair["madC"] == row[f"madC_{name}"]


def test_the_frozen_kernel_reproduces_the_window_score_at_the_yardstick_month(params, synth):
    """At the yardstick month itself the frozen yardstick is the window's own, so the two paths must agree."""
    filt = modes.pseudo_real_time(synth, params, "2016-12-30")
    frame = pipeline.compute_monthly(filt, params, end="2016-06")
    row = frame.loc[pd.Period("2016-06", freq="M")]
    weight_sets = {"base": params["weights"]["base"], **pipeline._variant_weights(params)}
    z, out = modes._frozen_score([row["x1"], row["x2"], row["x3"]], row, weight_sets, params)
    assert compare.close(float(z[0]), row["z1"]) and compare.close(float(z[1]), row["z2"]) and compare.close(float(z[2]), row["z3"])
    assert compare.close(out["base"][1], row["Z"]) and compare.close(out["base"][2], row["score"])
    for name in pipeline._variant_weights(params):
        assert compare.close(out[name][1], row[f"Z_{name}"]) and compare.close(out[name][2], row[f"score_{name}"])


def test_the_inputs_hash_is_the_sha256_of_the_canonical_bytes(params, synth, digest):
    result = _flash(synth, params, digest)
    canonical = result["inputs_canonical"]
    assert result["inputs_hash"] == hashlib.sha256(canonical.encode("utf-8")).hexdigest() == modes.inputs_hash(canonical)
    doc = json.loads(canonical)
    assert canonical == json.dumps(doc, sort_keys=True, separators=(",", ":"), allow_nan=False)
    assert doc["methodology_sha256"] == digest and doc["kind"] == "flash"
    assert doc["ref_period"] == "2015-06" and doc["asof_date"] == "2015-07-06"
    assert set(doc["series"]) >= set(modes.series_needed(params))
    for pairs in doc["series"].values():
        assert pairs == sorted(pairs, key=lambda p: p[0])
        for obs_date, value in pairs:
            assert isinstance(value, str) and repr(float(value)) == value


# -- carry rule ---------------------------------------------------------------------------------


def _levels(values, start="2015-01"):
    index = pd.period_range(start=start, periods=len(values), freq="M")
    return pd.Series(values, index=index, dtype=float)


def test_carry_level_continues_the_last_three_month_average_growth():
    levels = _levels([100.0 * 1.01**k for k in range(4)])  # grows exactly 1 percent a month
    last = levels.index[-1]
    got = modes.carry_level(levels, last, last + 2, 3)
    assert abs(got - levels.iloc[-1] * math.exp(2 * math.log(1.01))) <= 1e-12 * got
    assert modes.carry_level(levels, last, last, 3) == levels.iloc[-1]  # h = 0
    # the rate is the average over carry_months, not the last month's: a jump at the end is smoothed
    jumpy = _levels([100.0, 100.0, 100.0, 110.0])
    expected = 110.0 * math.exp(math.log(1.10) / 3)  # gbar = ln(110 / 100) / 3, one month ahead
    assert abs(modes.carry_level(jumpy, jumpy.index[-1], jumpy.index[-1] + 1, 3) - expected) < 1e-9 * expected


def test_carry_level_refuses_a_negative_horizon_a_missing_level_and_a_non_positive_level():
    levels = _levels([100.0, 101.0, 102.0, 103.0])
    with pytest.raises(ValueError, match="before the last observed month"):
        modes.carry_level(levels, levels.index[-1], levels.index[-2], 3)
    holey = _levels([float("nan"), 101.0, 102.0, 103.0])  # the level three months before the last is missing
    with pytest.raises(ValueError, match="positive"):
        modes.carry_level(holey, holey.index[-1], holey.index[-1] + 1, 3)
    with pytest.raises(KeyError):
        modes.carry_level(levels, levels.index[1], levels.index[1] + 1, 3)  # no level three months before


# -- helpers for the print tests -----------------------------------------------------------------


def _print(obs, params, digest, kind, ref, asof, **kw):
    return modes.compute_print(obs, params, kind=kind, ref_period=ref, asof=asof, methodology_sha256=digest, **kw)


def _scaled(obs, series_id, obs_date, factor):
    out = obs.copy()
    mask = (out["series_id"] == series_id) & (out["obs_date"] == obs_date)
    assert mask.sum() == 1, (series_id, obs_date)
    out.loc[mask, "value"] = out.loc[mask, "value"] * factor
    return out


def _without(obs, series_id, *, from_month=None, after_month=None):
    month = obs["obs_date"].str.slice(0, 7)
    drop = obs["series_id"] == series_id
    if from_month is not None:
        drop &= month >= from_month
    if after_month is not None:
        drop &= month > after_month
    return obs[~drop]


# -- nowcast window and carried monthly inputs ----------------------------------------------------


def test_the_nowcast_uses_only_the_28_day_window_for_weekly_inputs_and_carries_every_monthly_input(params, synth, digest):
    base = _print(synth, params, digest, "nowcast", "2015-07", "2015-07-13")
    monthly = [n for n, s in params["inputs"].items() if s["agg"] == "native"]
    assert base["carried"] == monthly  # the reference month is never published by then
    assert base["yardstick_month"] == "2015-05"
    # the window is 2015-06-16 to 2015-07-13: 2015-06-10 is outside it, 2015-06-17 and 2015-07-08 are inside
    outside = _print(_scaled(synth, "us_tga", "2015-06-10", 1.5), params, digest, "nowcast", "2015-07", "2015-07-13")
    assert outside["x"] == base["x"] and outside["score"] == base["score"]
    for inside_day in ("2015-06-17", "2015-07-08"):
        inside = _print(_scaled(synth, "us_tga", inside_day, 1.5), params, digest, "nowcast", "2015-07", "2015-07-13")
        assert inside["x"][0] != base["x"][0]
    # the edge: with the as-of date on Wednesday 2015-07-15 the window is 2015-06-18 to 2015-07-15, 28 days
    edge_base = _print(synth, params, digest, "nowcast", "2015-07", "2015-07-15")
    for series_id, day in (("us_tga", "2015-06-17"), ("ECB_EXR_USD", "2015-06-17")):  # the day before the window
        out = _print(_scaled(synth, series_id, day, 1.5), params, digest, "nowcast", "2015-07", "2015-07-15")
        assert out["x"] == edge_base["x"], (series_id, day)
    first = _print(_scaled(synth, "ECB_EXR_USD", "2015-06-18", 1.5), params, digest, "nowcast", "2015-07", "2015-07-15")
    assert first["x"][2] != edge_base["x"][2]  # the window's first day is in
    # an observation published after the as-of date is not used: Wednesday 2015-07-08 is published on 07-09
    early = _print(_scaled(synth, "us_tga", "2015-07-08", 1.5), params, digest, "nowcast", "2015-07", "2015-07-08")
    same = _print(synth, params, digest, "nowcast", "2015-07", "2015-07-08")
    assert early["x"] == same["x"]


# -- partial month, staleness, degraded ------------------------------------------------------------


def test_a_flash_before_the_months_last_ecb_friday_is_published_names_it_partial(params, synth, digest):
    # Friday 2015-10-30 is the last Friday of October; its statement is published Tuesday 2015-11-03
    early = _print(synth, params, digest, "flash", "2015-10", "2015-11-02")
    assert early["partial"] == ["ea_eurosystem_assets"] and early["degraded"] is True
    assert "ea_eurosystem_assets" not in early["carried"]  # the earlier Fridays are published, so it is used
    late = _print(synth, params, digest, "flash", "2015-10", "2015-11-03")
    assert late["partial"] == []
    # the partial month is the mean of the published Fridays only
    assert early["x"][0] != late["x"][0]


def test_an_input_older_than_75_days_is_stale_and_carried_and_75_days_is_not(params, synth, digest):
    cut = _without(synth, "cn_m2", after_month="2015-03")  # last observed period 2015-03, ending 2015-03-31
    at_75 = _print(cut, params, digest, "official", "2015-05", "2015-06-14")  # 75 days after 2015-03-31
    assert at_75["ages"]["cn_m2"] == 75 and "cn_m2" not in at_75["stale"] and "cn_m2" in at_75["carried"]
    at_76 = _print(cut, params, digest, "official", "2015-05", "2015-06-15")
    assert at_76["ages"]["cn_m2"] == 76 and at_76["stale"] == ["cn_m2"] and "cn_m2" in at_76["carried"]
    assert at_76["degraded"] is True
    far = _print(_without(synth, "cn_m2", after_month="2015-02"), params, digest, "official", "2015-06", "2015-07-31")
    assert far["stale"] == ["cn_m2"] and far["ages"]["cn_m2"] == 153 and "cn_m2" in far["carried"]


def test_a_carried_input_is_filled_for_every_month_after_its_last_observation(params, synth, digest):
    """The official window must stay complete, so the gap months of a carried input are carried too."""
    result = _print(_without(synth, "cn_m2", after_month="2015-02"), params, digest, "official", "2015-06", "2015-07-31")
    assert math.isfinite(result["score"]) and result["carried"] == ["cn_m2"]
    full = _print(synth, params, digest, "official", "2015-06", "2015-07-31")
    assert full["carried"] == [] and full["degraded"] is False
    assert result["x"][1] != full["x"][1]  # pillar 2 moved because cn_m2 is now an extrapolation


# -- official mode with nothing missing is the standard window ----------------------------------------


def test_an_official_print_with_nothing_missing_equals_compute_monthly(params, synth, digest):
    result = _print(synth, params, digest, "official", "2016-06", "2016-08-01")
    row = pipeline.compute_monthly(synth, params, end="2016-06").loc[pd.Period("2016-06", freq="M")]
    assert result["carried"] == result["partial"] == result["stale"] == [] and result["degraded"] is False
    assert result["yardstick_month"] is None and result["yardstick"] is None
    assert compare.close(result["score"], row["score"]) and compare.close(result["Z"], row["Z"])
    assert result["band"] == row["band"] and result["display"] == row["display"]
    for i in (1, 2, 3):
        assert compare.close(result["z"][i - 1], row[f"z{i}"]) and compare.close(result["sub"][i - 1], row[f"sub{i}"])
        assert compare.close(result["x"][i - 1], row[f"x{i}"])
    for name, variant in result["variants"].items():
        assert compare.close(variant["score"], row[f"score_{name}"]) and variant["band"] == row[f"band_{name}"]
    assert result["weight_sensitive"] == bool(row["weight_sensitive"])
    assert math.isclose(result["fresh_weight_share"], 1.0, abs_tol=1e-12)


def test_every_mode_print_goes_through_the_one_apply_yardstick(params, synth, digest, monkeypatch):
    calls = []
    real = stages.apply_yardstick

    def spy(values, med, mad, **kw):
        calls.append(1)
        return real(values, med, mad, **kw)

    monkeypatch.setattr(stages, "apply_yardstick", spy)
    _print(synth, params, digest, "flash", "2015-06", "2015-07-06", with_inputs=False)
    flash_calls = len(calls)
    assert flash_calls >= 1 + 3  # the stage-one z and a stage-two Z per weight set
    calls.clear()
    _print(synth, params, digest, "official", "2016-06", "2016-08-01", with_inputs=False)
    assert len(calls) >= 1  # official reaches it through score_from_signals


def test_a_reference_month_that_does_not_fit_the_mode_is_refused(params, synth, digest):
    with pytest.raises(ValueError, match="flash"):
        _print(synth, params, digest, "flash", "2015-05", "2015-07-06")
    with pytest.raises(ValueError, match="nowcast"):
        _print(synth, params, digest, "nowcast", "2015-06", "2015-07-13")
    with pytest.raises(ValueError, match="after the as-of"):
        _print(synth, params, digest, "official", "2015-08", "2015-07-13")
    with pytest.raises(ValueError, match="kind"):
        _print(synth, params, digest, "weekly", "2015-07", "2015-07-13")


# -- fresh weight ----------------------------------------------------------------------------------


def _month_row(params, synth, month):
    frame = pipeline.compute_monthly(synth, params, end=month)
    row = frame.loc[pd.Period(month, freq="M")]
    return pd.Series({name: row[f"agg.{name}"] for name in params["inputs"]})


def _block_level(params, row, input_name, block):
    """Independent level of one term: scale * value * k, no stage function."""
    term = next(t for t in params["aggregates"][block]["terms"] if t["input"] == input_name)
    k = params["fx"]["k"][term["k"]]["value"] if "k" in term else 1.0
    return params["inputs"][input_name]["scale"] * float(row[input_name]) * k


def test_the_unit_weights_sum_to_one(params, synth):
    row = _month_row(params, synth, "2016-06")
    assert math.isclose(modes._fresh_weight_share(params, row, []), 1.0, abs_tol=1e-12)
    # the unit weights before the level share are the pillar weight times the block weight
    by_id = {unit["id"]: weight for unit, weight in modes._unit_weights(params)}
    assert math.isclose(by_id["us_net_liquidity"], 0.20) and math.isclose(by_id["synthetic_dollar_index"], 0.25)


def test_fresh_weight_share_loses_the_weight_of_a_carried_unit(params, synth, digest):
    row = _month_row(params, synth, "2016-06")
    # us_tga carried: the US net liquidity unit (0.40 * 0.5) is not fresh
    assert math.isclose(modes._fresh_weight_share(params, row, ["us_tga"]), 1.0 - 0.20, abs_tol=1e-12)
    # cn_m2 carried: 0.35 times cn_m2's 2025-FX level share of the M block
    terms = [t["input"] for t in params["aggregates"]["M"]["terms"]]
    levels = {n: _block_level(params, row, n, "M") for n in terms}
    share = levels["cn_m2"] / sum(levels.values())
    assert math.isclose(modes._fresh_weight_share(params, row, ["cn_m2"]), 1.0 - 0.35 * share, abs_tol=1e-12)
    # the dollar pillar carried: 0.25 is lost; a partial input is not named here, so it keeps its weight
    assert math.isclose(modes._fresh_weight_share(params, row, [modes.SDI]), 0.75, abs_tol=1e-12)
    # a foreign balance sheet: 0.40 * 0.5 times its share of R
    r_terms = [t["input"] for t in params["aggregates"]["R"]["terms"]]
    r_levels = {n: _block_level(params, row, n, "R") for n in r_terms}
    assert math.isclose(
        modes._fresh_weight_share(params, row, ["jp_boj_assets"]), 1.0 - 0.20 * r_levels["jp_boj_assets"] / sum(r_levels.values()), abs_tol=1e-12
    )


def test_fresh_weight_share_of_a_print_follows_what_is_carried(params, synth, digest):
    # nothing missing: 1.0; only us_tga carried (cut after 2016-05, age 68 days at 2016-08-01): 0.80
    whole = _print(synth, params, digest, "official", "2016-06", "2016-08-01", with_inputs=False)
    assert math.isclose(whole["fresh_weight_share"], 1.0, abs_tol=1e-12)
    cut = _print(_without(synth, "us_tga", from_month="2016-06"), params, digest, "official", "2016-06", "2016-08-01", with_inputs=False)
    assert cut["carried"] == ["us_tga"] and cut["stale"] == [] and cut["partial"] == []
    assert math.isclose(cut["fresh_weight_share"], 0.80, abs_tol=1e-12)
    # a partial input counts as fresh (K38 S7 working reading)
    partial = _print(synth, params, digest, "flash", "2015-10", "2015-11-02", with_inputs=False)
    assert partial["partial"] == ["ea_eurosystem_assets"]
    assert modes.SDI not in partial["carried"] and "ea_eurosystem_assets" not in partial["carried"]


# -- inputs hash ------------------------------------------------------------------------------------


def test_an_official_hash_does_not_depend_on_the_as_of_date_but_a_flash_hash_does(params, synth, digest):
    one = _print(synth, params, digest, "official", "2016-06", "2016-08-02")
    two = _print(synth, params, digest, "official", "2016-06", "2016-08-03")
    assert one["inputs_hash"] == two["inputs_hash"] and one["inputs_canonical"] == two["inputs_canonical"]
    assert "asof_date" not in json.loads(one["inputs_canonical"])
    flash_a = _print(synth, params, digest, "flash", "2015-06", "2015-07-06")
    flash_b = _print(synth, params, digest, "flash", "2015-06", "2015-07-07")
    assert flash_a["inputs_hash"] != flash_b["inputs_hash"]


def test_the_hash_changes_with_a_consumed_value_and_is_blind_to_one_published_later(params, synth, digest):
    base = _print(synth, params, digest, "flash", "2015-06", "2015-07-06")
    changed = _print(_scaled(synth, "us_m2", "2015-03", 1.0001), params, digest, "flash", "2015-06", "2015-07-06")
    assert changed["inputs_hash"] != base["inputs_hash"]
    later = _print(_scaled(synth, "us_m2", "2015-06", 1.5), params, digest, "flash", "2015-06", "2015-07-06")  # published 07-27
    assert later["inputs_hash"] == base["inputs_hash"] and later["score"] == base["score"]
    # the window is [start of month t-131, end of t]: an older observation is not in the manifest
    older = _scaled(synth, "us_m2", "2003-03", 1.5)
    assert _print(older, params, digest, "flash", "2015-06", "2015-07-06")["inputs_hash"] == base["inputs_hash"]


def test_the_manifest_holds_the_ecb_days_of_the_reference_period_only(params, synth, digest):
    doc = json.loads(_print(synth, params, digest, "flash", "2015-06", "2015-07-06")["inputs_canonical"])
    for series_id in params["fx_series_ecb"]:
        days = [d for d, _v in doc["series"][series_id]]
        assert days and min(days) >= "2015-06-01" and max(days) <= "2015-06-30"
    nowcast = json.loads(_print(synth, params, digest, "nowcast", "2015-07", "2015-07-13")["inputs_canonical"])
    days = [d for d, _v in nowcast["series"]["ECB_EXR_USD"]]
    assert min(days) >= "2015-06-16" and max(days) <= "2015-07-13"
    official = json.loads(_print(synth, params, digest, "official", "2016-06", "2016-08-01")["inputs_canonical"])
    assert not any(s.startswith("ECB_") for s in official["series"])


# -- real data -------------------------------------------------------------------------------------


@pytest.fixture(scope="module")
def real(params):
    return cases.real_obs(params)


def test_the_real_flash_for_2025_10_names_the_partial_ecb_friday_and_the_carried_monthly_inputs(params, real, digest):
    result = _print(real, params, digest, "flash", "2025-10", "2025-11-03")
    assert result["partial"] == ["ea_eurosystem_assets"]  # Friday 2025-10-31 is published on 2025-11-04
    assert result["carried"] == [n for n, s in params["inputs"].items() if s["agg"] == "native"]
    assert result["stale"] == [] and result["yardstick_month"] == "2025-09"
    assert result["label"] == "pseudo-real-time, current vintage"


def test_the_real_official_degraded_print_for_2025_10_lists_us_m2_and_ea_m2_as_carried(params, real, digest):
    result = _print(real, params, digest, "official", "2025-10", "2025-11-20")
    assert result["carried"] == ["us_m2", "ea_m2"]  # both October values are published on 2025-11-27
    assert result["degraded"] is True and result["partial"] == [] and result["stale"] == []
    assert 0.0 < result["fresh_weight_share"] < 1.0


RESULTS = "research/phase1/results/04_modes.json"
NOTEBOOK = "research/phase1/notebooks/04_modes.ipynb"
PREREGISTERED = "research/phase1/preregistered.toml"


@pytest.fixture(scope="module")
def results(repo_root):
    return json.loads((repo_root / RESULTS).read_text(encoding="utf-8"))


def _summary(rows, percentiles):
    d = np.array([r["difference"] for r in rows], dtype=float)
    lo, mid, hi = np.percentile(d, percentiles)
    return {
        "count": len(d),
        "mean": float(d.mean()),
        "std": float(d.std(ddof=1)),
        "mae": float(np.abs(d).mean()),
        "p5": float(lo),
        "p50": float(mid),
        "p95": float(hi),
        "same_band_share": float(np.mean([r["same_band"] for r in rows])),
    }


def test_the_mode_error_summary_is_recomputed_from_the_stored_per_month_differences(repo_root, results):
    import tomllib

    prereg = tomllib.loads((repo_root / PREREGISTERED).read_text(encoding="utf-8"))["diagnostics"]["mode_errors"]
    values = results["values"]
    rows = values["mode_error_rows"]["value"]
    stored = values["mode_errors"]["value"]
    assert stored["first_month"] == prereg["first_month"] and stored["label"] == "pseudo-real-time, current vintage"
    for kind in ("flash", "nowcast"):
        sub = [r for r in rows if r["kind"] == kind]
        assert sub, kind
        got = _summary(sub, prereg["percentiles"])
        for key, value in got.items():
            assert math.isclose(stored[kind][key], value, rel_tol=1e-12, abs_tol=1e-12), (kind, key)
    for r in rows:
        assert math.isclose(r["difference"], r["score"] - r["official_score"], abs_tol=1e-12)
        assert r["same_band"] == (r["band"] == r["official_band"])
        assert r["kind"] in ("flash", "nowcast") and r["ref_period"] >= prereg["first_month"]
        assert (r["kind"] == "flash") == (r["monday_number"] == 0)


def test_the_mode_error_rows_cover_every_month_and_account_for_every_print_that_failed(results):
    values = results["values"]
    rows, failed = values["mode_error_rows"]["value"], values["mode_error_failed"]["value"]
    last = values["mode_errors"]["value"]["last_month"]
    months = {r["ref_period"] for r in rows} | {f["ref_period"] for f in failed}
    assert min(months) == "2016-01" and max(months) == last
    for month in months:
        flash = [r for r in rows if r["ref_period"] == month and r["kind"] == "flash"] + [f for f in failed if f["ref_period"] == month and f["kind"] == "flash"]
        assert len(flash) == 1, month  # one flash per month, made or listed as failed
        nowcasts = [r for r in rows if r["ref_period"] == month and r["kind"] == "nowcast"] + [f for f in failed if f["ref_period"] == month and f["kind"] == "nowcast"]
        assert 4 <= len(nowcasts) <= 5, month  # one per Monday of the month
    assert all(f["reason"] for f in failed)


def test_every_recorded_number_cites_a_notebook_cell_that_records_it(repo_root, results):
    import nbformat

    nb = nbformat.read(str(repo_root / NOTEBOOK), as_version=4)
    cells = {c.id: c for c in nb.cells}
    assert results["notebook"] == "04_modes" and results["vintage"] == "current vintage"
    first_code = next(c for c in nb.cells if c.cell_type == "code")
    assert "nbrun.print_hashes()" in first_code.source
    for key, entry in results["values"].items():
        cell = cells[entry["cell"]]
        assert cell.cell_type == "code" and f'res.record("{key}"' in cell.source, key
        assert any(o.get("output_type") == "stream" for o in cell.outputs) or key == "history_end"
    assert results["methodology_sha256"] == hashlib.sha256((repo_root / "methodology" / "gli-v1.0.toml").read_bytes()).hexdigest()
    assert results["preregistered_sha256"] == hashlib.sha256((repo_root / PREREGISTERED).read_bytes()).hexdigest()
    cited = " ".join(c.source for c in nb.cells if c.cell_type == "markdown")
    for cell_id in ("c04", "c06", "c07"):
        assert cell_id in cited  # the prose cites the cells that produced its numbers


def test_the_notebook_labels_its_results_and_ends_with_the_canonical_sources_text(repo_root):
    import nbformat

    nb = nbformat.read(str(repo_root / NOTEBOOK), as_version=4)
    sources = (repo_root / "research/phase1/sources_and_modifications.md").read_text(encoding="utf-8")
    assert any(c.cell_type == "markdown" and c.source == sources for c in nb.cells)
    assert "pseudo-real-time" in nb.cells[0].source and "current vintage" in nb.cells[0].source


def test_a_real_print_is_blind_to_everything_published_after_the_as_of_date(params, real, digest):
    for kind, ref, asof in (("flash", "2025-10", "2025-11-03"), ("nowcast", "2025-11", "2025-11-17"), ("official", "2025-10", "2025-11-20")):
        base = _print(real, params, digest, kind, ref, asof)
        leaked = real.copy()
        late = (leaked["published"] > asof).to_numpy()
        assert late.any()
        leaked.loc[late, "value"] = leaked.loc[late, "value"] * 1.1
        again = _print(leaked, params, digest, kind, ref, asof)
        assert again["inputs_hash"] == base["inputs_hash"] and again["score"] == base["score"], kind
        # and what is published by then does matter
        used = (leaked["published"] <= asof) & (leaked["series_id"] == "us_fed_total_assets") & (leaked["obs_date"].str.slice(0, 7) == "2024-12")
        moved = real.copy()
        moved.loc[used.to_numpy(), "value"] = moved.loc[used.to_numpy(), "value"] * 1.1
        assert _print(moved, params, digest, kind, ref, asof)["inputs_hash"] != base["inputs_hash"], kind
