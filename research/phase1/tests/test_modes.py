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
