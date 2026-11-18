"""Mode rules: flash, nowcast and official-with-missing-input prints (plan 02-10; V-19, V-20, D-17, D-32, RI-1).

The synthetic tier is used for the behaviour tests (made-up inputs, ECB reference rates derived
for the tier by ``cases.synthetic_ecb``); two tests read the recorded real inputs. Every
expectation below is written out here from the methodology file's mode tables, not read back from
the code under test. Research tooling, not the ``gli`` package (K36).
"""

from __future__ import annotations

import functools
import hashlib
import json
import math
from datetime import date, timedelta

import cases
import numpy as np
import pandas as pd
import pytest
from liqindex import modes, pipeline, stages
from liqio.methodology_file import load_methodology

NORM_CLIP, NORM_SCALE = 3.0, 1.4826


@functools.lru_cache(maxsize=None)
def _params():
    return load_methodology()


@pytest.fixture(scope="module")
def params():
    return _params()[0]


@pytest.fixture(scope="module")
def digest():
    return _params()[1]


@pytest.fixture(scope="module")
def synth():
    return cases.load_tier_observations("synthetic")


@pytest.fixture(scope="module")
def flash(synth, params, digest):
    return modes.compute_print(synth, params, kind="flash", ref_period="2015-06", asof="2015-07-06", methodology_sha256=digest)


def _print(obs, params, digest, kind, ref, asof):
    return modes.compute_print(obs, params, kind=kind, ref_period=ref, asof=asof, methodology_sha256=digest)


def _cut(obs, series_id, after):
    return obs[~((obs["series_id"] == series_id) & (obs["obs_date"] > after))].reset_index(drop=True)


# -- publication rules --------------------------------------------------------------


@pytest.mark.parametrize(
    "series_id, obs_date, expected",
    [
        ("us_fed_total_assets", "2025-10-29", date(2025, 10, 30)),  # observation date + 1
        ("us_on_rrp", "2025-10-29", date(2025, 10, 29)),  # same day
        ("ea_eurosystem_assets", "2025-10-31", date(2025, 11, 4)),  # Friday position, published Tuesday
        ("jp_boj_assets", "2025-10", date(2025, 11, 5)),  # period end + 5
        ("cn_pboc_assets", "2025-10", date(2025, 11, 13)),  # period end + 13
        ("us_m2", "2025-10", date(2025, 11, 27)),  # period end + 27
        ("ea_m2", "2025-02", date(2025, 3, 27)),  # February is 28 days
        ("ECB_EXR_USD", "2025-11-03", date(2025, 11, 3)),  # same day
        ("DEXUSEU", "2025-10-31", date(2025, 11, 3)),  # Friday -> the following Monday
        ("DEXUSEU", "2025-11-03", date(2025, 11, 10)),  # a Monday is published the Monday after
        ("DEXJPUS", "2025-11-05", date(2025, 11, 10)),  # Wednesday
        ("DEXJPUS", "2025-11-09", date(2025, 11, 10)),  # Sunday (never observed, but the rule is defined)
    ],
)
def test_published_on_follows_each_publication_rule(params, series_id, obs_date, expected):
    assert modes.published_on(series_id, obs_date, params) == expected


def test_published_on_refuses_a_series_without_a_rule(params):
    with pytest.raises(ValueError, match="no publication rule"):
        modes.published_on("not_a_series", "2025-01-01", params)


def test_pseudo_real_time_keeps_exactly_the_rows_published_by_the_asof_date(params):
    rows = [
        ("us_tga", "2025-10-29", 1.0),  # out 2025-10-30
        ("us_tga", "2025-11-05", 2.0),  # out 2025-11-06
        ("ea_eurosystem_assets", "2025-10-31", 3.0),  # out 2025-11-04
        ("us_m2", "2025-09", 4.0),  # out 2025-10-27
        ("us_m2", "2025-10", 5.0),  # out 2025-11-27
        ("DEXUSEU", "2025-10-31", 6.0),  # out 2025-11-03
        ("DEXUSEU", "2025-11-03", 7.0),  # out 2025-11-10
        ("not_a_series", "2025-01-01", 8.0),  # no rule: dropped
    ]
    obs = pd.DataFrame(rows, columns=["series_id", "obs_date", "value"])
    kept = lambda asof: sorted(modes.pseudo_real_time(obs, params, asof)["value"])  # noqa: E731
    assert kept("2025-10-29") == [4.0]  # the Wednesday is not out until the next day
    assert kept("2025-10-30") == [1.0, 4.0]
    assert kept("2025-11-03") == [1.0, 4.0, 6.0]  # the Friday ECB position is out on Tuesday 2025-11-04
    assert kept("2025-11-04") == [1.0, 3.0, 4.0, 6.0]
    assert kept("2025-11-27") == [1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0]  # the unknown series (8.0) never comes back
    kept_frame = modes.pseudo_real_time(obs, params, "2025-11-04")
    assert list(kept_frame.columns) == list(obs.columns)  # rows are unchanged, only removed


@pytest.mark.parametrize("asof", ["2015-03-02", "2015-07-06", "2015-07-31", "2016-01-04"])
def test_the_vectorised_filter_agrees_with_published_on_for_every_row(synth, params, asof):
    kept = modes.pseudo_real_time(synth, params, asof)
    asof_date = date.fromisoformat(asof)
    known = synth[synth["series_id"].isin(set(modes._publication_table(params)))]
    expected = {
        (sid, d)
        for sid, d in zip(known["series_id"], known["obs_date"])
        if modes.published_on(sid, d, params) <= asof_date
    }
    assert set(zip(kept["series_id"], kept["obs_date"])) == expected
    assert len(kept) == len(expected)


# -- the tracer: one synthetic flash print ------------------------------------------


def test_the_flash_print_has_every_documented_key(flash):
    keys = {
        "kind", "ref_period", "asof_date", "label", "yardstick_month", "yardstick", "x", "score", "display", "band",
        "Z", "z", "sub", "variants", "weight_sensitive", "fresh_weight_share", "fresh_units", "degraded", "carried",
        "partial", "stale", "ages", "carry_detail", "inputs_canonical", "inputs_hash",
    }  # fmt: skip
    assert set(flash) == keys
    assert (flash["kind"], flash["ref_period"], flash["asof_date"]) == ("flash", "2015-06", "2015-07-06")
    assert flash["label"] == "pseudo-real-time, current vintage"
    assert 0.0 <= flash["score"] <= 100.0 and flash["band"] in _params()[0]["bands"]["names"]
    assert set(flash["variants"]) == {"w45_35_20", "equal"}
    assert 0.0 <= flash["fresh_weight_share"] <= 1.0
    assert len(flash["z"]) == len(flash["sub"]) == len(flash["x"]) == 3
    assert flash["degraded"] is True and flash["carried"]  # the monthly inputs not yet published are carried


def test_the_frozen_yardstick_is_the_official_window_at_the_latest_complete_month(synth, params, flash):
    filtered = modes.pseudo_real_time(synth, params, "2015-07-06")
    month = pipeline.last_complete_month(filtered, params)
    assert flash["yardstick_month"] == month == "2015-05"
    row = pipeline.compute_monthly(filtered, params, end=month).loc[pd.Period(month, freq="M")]
    yard = flash["yardstick"]
    assert yard["med"] == [row["med1"], row["med2"], row["med3"]]
    assert yard["mad"] == [row["mad1"], row["mad2"], row["mad3"]]
    assert yard["medC"] == {"base": row["medC"], "w45_35_20": row["medC_w45_35_20"], "equal": row["medC_equal"]}
    assert yard["madC"] == {"base": row["madC"], "w45_35_20": row["madC_w45_35_20"], "equal": row["madC_equal"]}


def _clip(v):
    return max(-NORM_CLIP, min(NORM_CLIP, v))


def _score(z):
    return 100.0 * 0.5 * (1.0 + math.erf(z / math.sqrt(2.0)))


def test_the_print_is_the_frozen_yardstick_applied_to_the_signal_written_out_by_hand(flash, params):
    yard, x = flash["yardstick"], flash["x"]
    z = [_clip((x[i] - yard["med"][i]) / (NORM_SCALE * yard["mad"][i])) for i in range(3)]
    assert flash["z"] == pytest.approx(z, rel=1e-12)
    assert flash["sub"] == pytest.approx([_score(v) for v in z], rel=1e-12)
    for name, weights in (("base", params["weights"]["base"]), *params["weights"]["variants"].items()):
        if not isinstance(weights, list):
            continue
        composite = weights[0] * z[0] + weights[1] * z[1] + weights[2] * z[2]
        big_z = _clip((composite - yard["medC"][name]) / (NORM_SCALE * yard["madC"][name]))
        got = flash if name == "base" else flash["variants"][name]
        assert got["Z"] == pytest.approx(big_z, rel=1e-12)
        assert got["score"] == pytest.approx(_score(big_z), rel=1e-12)


def test_the_inputs_hash_is_the_sha256_of_the_canonical_bytes(flash, digest):
    canonical = flash["inputs_canonical"]
    assert flash["inputs_hash"] == hashlib.sha256(canonical.encode("utf-8")).hexdigest() == modes.inputs_hash(canonical)
    body = json.loads(canonical)
    assert json.dumps(body, sort_keys=True, separators=(",", ":")) == canonical  # sorted keys, no whitespace
    assert set(body) == {"methodology_sha256", "kind", "ref_period", "asof_date", "series"}
    assert body["methodology_sha256"] == digest
    assert (body["kind"], body["ref_period"], body["asof_date"]) == ("flash", "2015-06", "2015-07-06")
    series = body["series"]
    assert list(series) == sorted(series)
    for pairs in series.values():
        assert pairs == sorted(pairs)
        for obs_date, text in pairs:
            assert text == repr(float(text)) and "nan" not in text.lower()  # shortest round-trip decimal text
    assert {"ECB_EXR_USD", "ECB_EXR_JPY", "DEXUSEU", "us_m2", "cn_m2"} <= set(series)  # ECB rates ride along on a flash
    assert "DEXCHUS" not in series  # k only, not an input of any print


def test_the_canonical_window_is_131_months_back_from_the_yardstick_to_the_end_of_the_reference_month(flash):
    series = json.loads(flash["inputs_canonical"])["series"]
    every = [d for pairs in series.values() for d, _ in pairs]
    assert min(every) >= "2004-06"  # yardstick 2015-05 minus 131 months
    assert max(d[:7] for d in every) <= "2015-06"
    assert [d for d, _ in series["us_tga"]][0] >= "2004-06"
    assert "2015-06-24" in [d for d, _ in series["us_tga"]]  # the last Wednesday of the reference month


def test_the_hash_changes_with_one_observation_and_not_with_a_second_run(synth, params, digest, flash):
    again = _print(synth, params, digest, "flash", "2015-06", "2015-07-06")
    assert again["inputs_hash"] == flash["inputs_hash"] and again["score"] == flash["score"]
    changed = synth.copy()
    row = changed.index[(changed["series_id"] == "us_tga") & (changed["obs_date"] == "2015-06-24")][0]
    changed.loc[row, "value"] += 1.0
    other = _print(changed, params, digest, "flash", "2015-06", "2015-07-06")
    assert other["inputs_hash"] != flash["inputs_hash"]
    # an observation of the reference month that is published after the as-of date (US M2 for June: 2015-07-27)
    # enters neither the hash nor the score
    later = synth.copy()
    row = later.index[(later["series_id"] == "us_m2") & (later["obs_date"] == "2015-06")][0]
    later.loc[row, "value"] *= 1.5
    unchanged = _print(later, params, digest, "flash", "2015-06", "2015-07-06")
    assert unchanged["inputs_hash"] == flash["inputs_hash"] and unchanged["score"] == flash["score"]


def test_a_reference_month_that_does_not_fit_the_mode_is_refused(synth, params, digest):
    for kind, ref, asof in (
        ("flash", "2015-07", "2015-07-06"),
        ("flash", "2015-05", "2015-07-06"),
        ("nowcast", "2015-06", "2015-07-13"),
        ("official", "2015-07", "2015-07-31"),
        ("quarterly", "2015-06", "2015-07-06"),
    ):
        with pytest.raises(ValueError):
            _print(synth, params, digest, kind, ref, asof)


# -- the carry rule -----------------------------------------------------------------


def test_carry_level_grows_at_the_last_three_month_average_rate():
    months = pd.period_range("2015-01", periods=4, freq="M")
    levels = pd.Series([100.0 * 1.01**i for i in range(4)], index=months)
    last = levels.iloc[-1]
    assert modes.carry_level(levels, "2015-04", "2015-06", 3) == pytest.approx(last * math.exp(2 * math.log(1.01)), rel=1e-12)
    assert modes.carry_level(levels, "2015-04", "2015-04", 3) == last
    assert modes.carry_level(levels, months[-1], months[-1] + 1, 3) == pytest.approx(last * 1.01, rel=1e-12)
    with pytest.raises(ValueError):
        modes.carry_level(levels, "2015-04", "2015-03", 3)  # not backwards
    with pytest.raises(ValueError):
        modes.carry_level(levels, "2015-02", "2015-03", 3)  # no level three months before the last
    with pytest.raises(ValueError):
        modes.carry_level(levels.where(levels > 0).mask(levels.index == months[0]), "2015-04", "2015-05", 3)


def test_the_carry_uses_the_arithmetic_mean_of_log_growth_not_the_last_month():
    months = pd.period_range("2015-01", periods=4, freq="M")
    levels = pd.Series([100.0, 120.0, 100.0, 110.0], index=months)  # last month +10 percent, three-month average +3.2 percent
    gbar = math.log(110.0 / 100.0) / 3
    assert modes.carry_level(levels, "2015-04", "2015-05", 3) == pytest.approx(110.0 * math.exp(gbar), rel=1e-12)


# -- nowcast ------------------------------------------------------------------------


def test_a_nowcast_carries_every_monthly_input_and_names_the_unpublished_friday(synth, params, digest):
    now = _print(synth, params, digest, "nowcast", "2015-07", "2015-07-13")
    monthly = [n for n, s in params["inputs"].items() if s["agg"] == "native"]
    assert set(now["carried"]) == set(monthly)  # the reference month is never published by the 13th
    assert now["partial"] == ["ea_eurosystem_assets"]  # Friday 2015-07-10 is out on Tuesday 2015-07-14: three of four
    assert now["degraded"] is True and now["yardstick_month"] == "2015-05"
    for name, detail in now["carry_detail"].items():
        assert detail["months_ahead"] == (stages.to_period("2015-07") - stages.to_period(detail["last_month"])).n


def test_a_nowcast_uses_only_the_28_days_ending_on_the_asof_date(synth, params, digest):
    base = _print(synth, params, digest, "nowcast", "2015-07", "2015-07-13")

    def moved(series_id, obs_date):
        changed = synth.copy()
        row = changed.index[(changed["series_id"] == series_id) & (changed["obs_date"] == obs_date)][0]
        changed.loc[row, "value"] *= 1.5
        return _print(changed, params, digest, "nowcast", "2015-07", "2015-07-13")

    # the 28 days ending 2015-07-13 are 06-16 to 07-13: Wednesday 06-10 is outside, 06-17 and 07-08 are inside
    assert moved("us_tga", "2015-06-10")["score"] == base["score"]
    assert moved("us_tga", "2015-06-17")["score"] != base["score"]
    assert moved("us_tga", "2015-07-08")["score"] != base["score"]
    # the ECB reference rates follow the same window: 06-12 is outside, 06-18 and 07-08 are inside
    assert moved("ECB_EXR_JPY", "2015-06-12")["score"] == base["score"]
    assert moved("ECB_EXR_JPY", "2015-06-15")["score"] == base["score"]  # the 29th day back: just outside
    assert moved("ECB_EXR_JPY", "2015-06-16")["score"] != base["score"]  # the 28th day back: the first day inside
    assert moved("ECB_EXR_JPY", "2015-06-18")["score"] != base["score"]
    assert moved("ECB_EXR_JPY", "2015-07-08")["score"] != base["score"]
    # H.10 is not a nowcast rate source: an H.10 day inside the window changes nothing
    assert moved("DEXJPUS", "2015-07-08")["score"] == base["score"]


def test_flash_and_nowcast_read_the_ecb_rates_and_official_reads_h10(synth, params, digest):
    ecb_moved = synth.copy()
    mask = (ecb_moved["series_id"] == "ECB_EXR_JPY") & (ecb_moved["obs_date"].str.startswith("2015-06"))
    ecb_moved.loc[mask, "value"] *= 1.2
    h10_moved = synth.copy()
    mask = (h10_moved["series_id"] == "DEXJPUS") & (h10_moved["obs_date"].str.startswith("2015-06"))
    h10_moved.loc[mask, "value"] *= 1.2
    base = _print(synth, params, digest, "flash", "2015-06", "2015-07-06")
    assert _print(ecb_moved, params, digest, "flash", "2015-06", "2015-07-06")["x"][2] != base["x"][2]
    assert _print(h10_moved, params, digest, "flash", "2015-06", "2015-07-06")["x"][2] == base["x"][2]
    official = _print(synth, params, digest, "official", "2015-06", "2015-07-31")
    assert _print(ecb_moved, params, digest, "official", "2015-06", "2015-07-31")["x"][2] == official["x"][2]
    assert _print(h10_moved, params, digest, "official", "2015-06", "2015-07-31")["x"][2] != official["x"][2]


# -- flash: partial month -----------------------------------------------------------


def test_a_flash_before_the_last_ecb_friday_is_published_names_the_input_partial(synth, params, digest):
    # 2015-10-30 is the last Friday of October; its position is published Tuesday 2015-11-03
    assert "2015-10-30" in set(synth.loc[synth["series_id"] == "ea_eurosystem_assets", "obs_date"])
    early = _print(synth, params, digest, "flash", "2015-10", "2015-11-02")
    assert early["partial"] == ["ea_eurosystem_assets"] and early["degraded"] is True
    assert "ea_eurosystem_assets" not in early["carried"]  # a partial month is averaged, not carried
    after = _print(synth, params, digest, "flash", "2015-10", "2015-11-04")
    assert after["partial"] == []
    # the average of the four Fridays out is what enters: moving the unpublished Friday changes nothing
    moved = synth.copy()
    row = moved.index[(moved["series_id"] == "ea_eurosystem_assets") & (moved["obs_date"] == "2015-10-30")][0]
    moved.loc[row, "value"] *= 2
    assert _print(moved, params, digest, "flash", "2015-10", "2015-11-02")["score"] == early["score"]
    assert _print(moved, params, digest, "flash", "2015-10", "2015-11-04")["score"] != after["score"]


def test_a_weekly_input_with_nothing_published_for_the_month_is_carried_not_partial(synth, params, digest):
    cut = _cut(synth, "us_tga", "2015-05-31")  # no June observation at all
    flash = _print(cut, params, digest, "flash", "2015-06", "2015-07-06")
    assert "us_tga" in flash["carried"] and "us_tga" not in flash["partial"]
    assert flash["carry_detail"]["us_tga"] == {"last_month": "2015-05", "months_ahead": 1}


# -- staleness, degraded, fresh weight ----------------------------------------------


def test_an_input_older_than_75_days_is_stale_and_carried_and_75_days_is_not(synth, params, digest):
    # cn_m2 cut after 2015-04: the last period ends 2015-04-30; 2015-07-14 is 75 days later
    cut = _cut(synth, "cn_m2", "2015-04")
    at_75 = _print(cut, params, digest, "official", "2015-06", "2015-07-14")
    assert at_75["ages"]["cn_m2"] == 75 and "cn_m2" not in at_75["stale"]
    assert "cn_m2" in at_75["carried"] and at_75["degraded"] is True  # carried, so still degraded
    at_76 = _print(cut, params, digest, "official", "2015-06", "2015-07-15")
    assert at_76["ages"]["cn_m2"] == 76 and "cn_m2" in at_76["stale"] and "cn_m2" in at_76["carried"]
    assert at_76["degraded"] is True
    assert params["modes"]["staleness_cutoff_days"] == 75


def test_the_synthetic_degraded_case_names_the_cut_series_carried_and_stale(synth, params, digest):
    cut = _cut(synth, "cn_m2", "2015-02")
    out = _print(cut, params, digest, "official", "2015-06", "2015-07-31")
    assert (out["carried"], out["stale"], out["partial"]) == (["cn_m2"], ["cn_m2"], [])
    assert out["ages"]["cn_m2"] == (date(2015, 7, 31) - date(2015, 2, 28)).days > 75
    assert out["carry_detail"] == {"cn_m2": {"last_month": "2015-02", "months_ahead": 4}}
    assert out["degraded"] is True and out["yardstick_month"] is None and out["yardstick"] is None


def test_official_with_nothing_missing_is_the_standard_print_and_not_degraded(synth, params, digest):
    out = _print(synth, params, digest, "official", "2015-06", "2015-07-31")
    row = pipeline.compute_monthly(synth, params, end="2015-06").loc[pd.Period("2015-06", freq="M")]
    assert (out["carried"], out["partial"], out["stale"], out["degraded"]) == ([], [], [], False)
    assert out["score"] == pytest.approx(row["score"], rel=1e-12)
    assert out["Z"] == pytest.approx(row["Z"], rel=1e-12)
    assert out["z"] == pytest.approx([row["z1"], row["z2"], row["z3"]], rel=1e-12)
    assert out["sub"] == pytest.approx([row["sub1"], row["sub2"], row["sub3"]], rel=1e-12)
    assert out["variants"]["equal"]["score"] == pytest.approx(row["score_equal"], rel=1e-12)
    assert out["variants"]["w45_35_20"]["band"] == row["band_w45_35_20"]
    assert out["band"] == row["band"] and out["display"] == row["display"]
    assert out["weight_sensitive"] == bool(row["weight_sensitive"])
    assert out["fresh_weight_share"] == pytest.approx(1.0, abs=1e-12)


def test_the_fresh_weight_share_is_one_when_nothing_is_carried_or_partial(synth, params, digest):
    out = _print(synth, params, digest, "official", "2015-06", "2015-07-31")
    assert out["fresh_weight_share"] == pytest.approx(1.0, abs=1e-12)
    assert len(out["fresh_units"]) == len(params["modes"]["fresh_weight_units"])


def test_carrying_only_tga_removes_the_us_net_liquidity_weight_of_0_20(synth, params, digest):
    cut = _cut(synth, "us_tga", "2015-05-31")
    out = _print(cut, params, digest, "official", "2015-06", "2015-07-31")
    assert (out["carried"], out["stale"]) == (["us_tga"], [])
    assert out["fresh_weight_share"] == pytest.approx(1.0 - 0.20, abs=1e-12)
    assert "us_net_liquidity" not in out["fresh_units"]


def test_carrying_only_cn_m2_removes_035_times_its_level_share_in_m(synth, params, digest):
    cut = _cut(synth, "cn_m2", "2015-05")
    out = _print(cut, params, digest, "official", "2015-06", "2015-07-31")
    assert (out["carried"], out["stale"]) == (["cn_m2"], [])
    # level share of cn_m2 in M at the reference month, written out from the aggregation table
    frame = pipeline.compute_monthly(synth, params, end="2015-06")
    value = {n: frame.loc[pd.Period("2015-06", freq="M"), f"agg.{n}"] for n in ("us_m2", "ea_m2", "jp_m2", "cn_m2")}
    series = pipeline.compute_monthly(cut, params, end="2015-05")["agg.cn_m2"]
    value["cn_m2"] = modes.carry_level(series, "2015-05", "2015-06", 3)
    k = {"us_m2": 1.0, "ea_m2": params["fx"]["k"]["EUR"]["value"], "jp_m2": params["fx"]["k"]["JPY"]["value"], "cn_m2": params["fx"]["k"]["CNY"]["value"]}
    level = {n: params["inputs"][n]["scale"] * value[n] * k[n] for n in value}
    share = level["cn_m2"] / sum(level.values())
    assert out["fresh_weight_share"] == pytest.approx(1.0 - 0.35 * share, abs=1e-9)


def test_unit_weights_sum_to_one_for_any_level_shares(params):
    months = pd.period_range("2015-01", periods=1, freq="M")
    rng = np.random.default_rng(3)
    for _ in range(5):
        row = pd.DataFrame({n: rng.uniform(1.0, 9.0, 1) * 10 for n in params["inputs"]}, index=months)
        share, fresh, weights = modes._fresh_weights(params, row, months[0], set())
        assert math.fsum(weights.values()) == pytest.approx(1.0, abs=1e-12)
        assert share == pytest.approx(1.0, abs=1e-12) and len(fresh) == len(weights)
        none, _fresh, _w = modes._fresh_weights(params, row, months[0], set(params["inputs"]))
        assert none == pytest.approx(0.25, abs=1e-12)  # only the synthetic dollar index has no inputs to carry


def test_a_partial_input_counts_as_fresh_and_a_carried_one_does_not(synth, params, digest):
    early = _print(synth, params, digest, "flash", "2015-10", "2015-11-02")
    assert "ea_eurosystem_assets" in early["partial"] and "ea_eurosystem_assets" in early["fresh_units"]
    assert "us_m2" in early["carried"] and "us_m2" not in early["fresh_units"]
    assert "synthetic_dollar_index" in early["fresh_units"]


# -- the recorded real inputs -------------------------------------------------------


@pytest.fixture(scope="module")
def real():
    return cases.load_tier_observations("real")


def test_the_real_degraded_case_carries_us_m2_and_ea_m2_before_their_october_releases(real, params, digest):
    out = _print(real, params, digest, "official", "2025-10", "2025-11-20")
    assert out["carried"] == ["us_m2", "ea_m2"]  # published 2025-11-27 under the 27-day rule
    assert out["stale"] == [] and out["partial"] == [] and out["degraded"] is True
    assert out["label"] == "pseudo-real-time, current vintage"
    assert 0.0 < out["fresh_weight_share"] < 1.0


def test_the_real_flash_names_the_ecb_friday_partial(real, params, digest):
    out = _print(real, params, digest, "flash", "2025-10", "2025-11-03")
    assert out["partial"] == ["ea_eurosystem_assets"]  # Friday 2025-10-31 is published Tuesday 2025-11-04
    assert out["yardstick_month"] == "2025-09"
    assert date(2025, 11, 3).weekday() == 0


def test_no_observation_in_a_print_is_published_after_the_asof_date(real, params, digest):
    out = _print(real, params, digest, "nowcast", "2025-11", "2025-11-17")
    body = json.loads(out["inputs_canonical"])
    latest = date(2025, 11, 17)
    for sid, pairs in body["series"].items():
        assert all(modes.published_on(sid, d, params) <= latest for d, _ in pairs), sid
    assert max(d for d, _ in body["series"]["ECB_EXR_USD"]) == "2025-11-17"  # published the day it refers to
    assert max(d for d, _ in body["series"]["DEXUSEU"]) == "2025-11-14"  # H.10 of the week to Friday 11-14 comes out Monday 11-17
    assert max(d for d, _ in body["series"]["us_tga"]) == "2025-11-12"  # Wednesday 11-12, out on 11-13


# -- the mode-error results of notebook 04_modes ------------------------------------

RESULTS = "research/phase1/results/04_modes.json"
NOTEBOOK = "research/phase1/notebooks/04_modes.ipynb"


def _percentile(values, p):
    """Linear interpolation between order statistics, written out in plain Python (the notebook uses numpy)."""
    ordered = sorted(values)
    position = (len(ordered) - 1) * p / 100.0
    low = math.floor(position)
    high = min(low + 1, len(ordered) - 1)
    return ordered[low] + (ordered[high] - ordered[low]) * (position - low)


def _summary(records):
    diffs = [r["diff"] for r in records]
    n = len(diffs)
    mean = math.fsum(diffs) / n
    return {
        "count": n,
        "mean": mean,
        "std": math.sqrt(math.fsum((d - mean) ** 2 for d in diffs) / (n - 1)),
        "mae": math.fsum(abs(d) for d in diffs) / n,
        "percentiles": {f"p{p}": _percentile(diffs, p) for p in (5, 50, 95)},
        "same_band_share": sum(1 for r in records if r["same_band"]) / n,
    }


def mode_error_problems(mode_errors, params):
    """Mismatches between the stored summaries and the per-month differences they come from."""
    problems = []
    records = mode_errors["records"]
    edges = params["bands"]["edges"]
    names = params["bands"]["names"]

    def band(score):
        return names[sum(1 for e in edges if score >= e)]

    for r in records:
        if r["diff"] != pytest.approx(r["mode_score"] - r["official_score"], abs=1e-12):
            problems.append(f"{r['kind']} {r['ref_period']} {r['asof_date']}: diff is not mode minus official")
        if band(r["mode_score"]) != r["mode_band"] or band(r["official_score"]) != r["official_band"]:
            problems.append(f"{r['kind']} {r['ref_period']} {r['asof_date']}: a stored band does not follow the 16/31/69/84 edges")
        if r["same_band"] != (r["mode_band"] == r["official_band"]):
            problems.append(f"{r['kind']} {r['ref_period']} {r['asof_date']}: same_band does not follow the stored bands")
    for kind in ("flash", "nowcast"):
        chosen = [r for r in records if r["kind"] == kind]
        want, got = _summary(chosen), mode_errors[kind]
        for key in ("count", "mean", "std", "mae", "same_band_share"):
            if got[key] != pytest.approx(want[key], rel=1e-9, abs=1e-12):
                problems.append(f"{kind} {key}: stored {got[key]} recomputes to {want[key]}")
        for key, value in want["percentiles"].items():
            if got["percentiles"][key] != pytest.approx(value, rel=1e-9, abs=1e-12):
                problems.append(f"{kind} {key}: stored {got['percentiles'][key]} recomputes to {value}")
    return problems


@pytest.fixture(scope="module")
def results_file(repo_root):
    return json.loads((repo_root / RESULTS).read_text(encoding="utf-8"))


def test_the_stored_summary_statistics_recompute_from_the_per_month_differences(results_file, params):
    mode_errors = results_file["values"]["mode_errors"]["value"]
    assert mode_error_problems(mode_errors, params) == []
    assert mode_errors["flash"]["count"] > 100 and mode_errors["nowcast"]["count"] > 4 * mode_errors["flash"]["count"] * 0.9


def test_a_damaged_difference_or_summary_is_found_by_the_recomputation(results_file, params):
    original = results_file["values"]["mode_errors"]["value"]
    damaged = json.loads(json.dumps(original))
    damaged["records"][0]["diff"] += 0.5
    assert mode_error_problems(damaged, params)
    damaged = json.loads(json.dumps(original))
    damaged["nowcast"]["mae"] *= 1.01
    assert any("nowcast mae" in p for p in mode_error_problems(damaged, params))
    damaged = json.loads(json.dumps(original))
    damaged["flash"]["percentiles"]["p95"] += 0.01
    assert any("flash p95" in p for p in mode_error_problems(damaged, params))
    damaged = json.loads(json.dumps(original))
    damaged["records"][1]["same_band"] = not damaged["records"][1]["same_band"]
    assert mode_error_problems(damaged, params)


def test_every_month_has_its_flash_and_one_nowcast_per_monday_or_a_listed_reason(results_file):
    import calendar

    mode_errors = results_file["values"]["mode_errors"]["value"]
    first, last = mode_errors["first_month"], mode_errors["last_month"]
    assert first == "2016-01"  # the pre-registered first month
    months = [str(p) for p in pd.period_range(first, last, freq="M")]
    seen = {}
    for item in mode_errors["records"] + mode_errors["not_computable"]:
        seen.setdefault((item["kind"], item["ref_period"]), []).append(item["asof_date"])
    for month in months:
        assert len(seen.get(("flash", month), [])) == 1, month
        year, mon = int(month[:4]), int(month[5:7])
        mondays = [date(year, mon, d) for d in range(1, calendar.monthrange(year, mon)[1] + 1) if date(year, mon, d).weekday() == 0]
        assert sorted(seen.get(("nowcast", month), [])) == [m.isoformat() for m in mondays], month
        flash_day = date.fromisoformat(seen[("flash", month)][0])
        assert flash_day.weekday() == 0 and flash_day.day <= 7 and (flash_day.year, flash_day.month) == ((year + 1, 1) if mon == 12 else (year, mon + 1))


def test_the_results_file_cites_the_notebook_cells_that_wrote_each_value(results_file, repo_root, digest):
    notebook = json.loads((repo_root / NOTEBOOK).read_text(encoding="utf-8"))
    code = {c["id"]: "".join(c["source"]) if isinstance(c["source"], list) else c["source"] for c in notebook["cells"] if c["cell_type"] == "code"}
    assert results_file["vintage"] == "current vintage" and results_file["methodology_sha256"] == digest
    for key, item in results_file["values"].items():
        assert f'results.record("{key}"' in code[item["cell"]], key
    assert {"real_cases", "mode_errors"} <= set(results_file["values"])


def test_the_recorded_real_cases_are_the_pinned_case_files(results_file, repo_root):
    for case in cases.REAL_CASES:
        pinned = json.loads((repo_root / "tests/golden/gli-v1.0/real/cases" / f"{case['case_id']}.json").read_text(encoding="utf-8"))
        recorded = results_file["values"]["real_cases"]["value"][case["case_id"]]
        assert recorded["inputs_hash"] == pinned["inputs_hash"] and recorded["label"] == "pseudo-real-time, current vintage"
        for key in ("score", "fresh_weight_share"):
            assert recorded[key] == pytest.approx(pinned["expected"][key], rel=1e-9)
        for key in ("band", "display", "carried", "partial", "stale", "degraded", "yardstick_month"):
            assert recorded[key] == pinned["expected"][key]
