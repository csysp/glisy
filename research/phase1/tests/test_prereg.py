"""The pre-registered G2 rules file: content pins, hash, and a tracer verdict (D-14, D-30).

The file is read as bytes, never edited by a test. The tracer test runs the
surrogate trigger with a stand-in single-stage score function defined here (never
in g2stats), on synthetic data only.
"""

from __future__ import annotations

import hashlib
import math
import random
import tomllib
from pathlib import Path

import numpy as np
import pytest

import g2stats

PREREG = "research/phase1/preregistered.toml"
PREREG_HASH = "research/phase1/preregistered.toml.sha256"

VARIANT_IDS = [
    "norm_robust_z", "norm_plain_z", "norm_percentile",
    "window_120", "window_60", "window_180", "window_expanding",
    "growth_blend", "growth_6m", "growth_12m", "growth_3m",
    "weights_40_35_25", "weights_45_35_20", "weights_equal",
    "split_50_50", "split_dollar_sum", "split_us_only",
    "clip_3", "clip_none",
    "stocks_as_published", "stocks_two_month_mean",
    "jp_m2_m2cds", "jp_m2_no_splice",
    "cn_assets_pboc_else_bis", "cn_assets_bis_spliced",
    "dollar_synthetic", "dollar_fed_broad",
    "rrp_wednesday_stock", "rrp_opday_average",
]

DIAGNOSTIC_KEYS = [
    "mad_floor", "clip_share", "effective_weights", "distortion_2020", "china_dominance",
    "seasonality", "steps", "robust_plain_ratio", "mode_errors", "weight_sensitivity",
    "legacy_level_check", "sanity_episodes", "five_wednesday_effect", "japan_m2_step",
]


@pytest.fixture(scope="module")
def prereg_bytes(repo_root) -> bytes:
    return (repo_root / PREREG).read_bytes()


@pytest.fixture(scope="module")
def prereg(prereg_bytes) -> dict:
    return tomllib.loads(prereg_bytes.decode("utf-8"))


def test_the_file_parses_and_has_every_table(prereg):
    for table in (
        "meta", "expected_band_shares", "band_trigger", "band_intervals",
        "correlation_trigger", "g2_response", "variants", "diagnostics",
    ):
        assert table in prereg, table
    assert "calibration" in prereg["band_trigger"]


def test_the_numbers_are_pinned(prereg):
    bt = prereg["band_trigger"]
    assert bt["statistic"] == "tv_distance"
    assert bt["surrogates"] == 2000
    assert bt["seed"] == 20261117
    assert bt["max_count"] == 99
    assert bt["wording_not_met"] == "not detectably far from 16/15/38/15/16"
    assert bt["wording_never"] == "the bands are fine"
    # the stated rule is consistent with its own numbers: p = (1 + 99) / (1 + 2000)
    assert (1 + bt["max_count"]) / (1 + bt["surrogates"]) <= 0.05

    cal = bt["calibration"]
    assert cal["rho"] == [0.5, 0.9]
    assert cal["reps"] == 300
    assert cal["surrogates_per_rep"] == 199
    assert cal["max_count_per_rep"] == 9
    assert (1 + cal["max_count_per_rep"]) / (1 + cal["surrogates_per_rep"]) <= 0.05
    assert cal["max_rejection_rate"] == 0.09
    assert "burn-in 200" in cal["process"]
    assert cal["fallback_max_count"] == 49
    assert cal["fallback_max_count_per_rep"] == 4
    assert "fallback_max_count" in cal["on_failure"]

    exp = prereg["expected_band_shares"]
    assert exp["shares"] == [0.16, 0.15, 0.38, 0.15, 0.16]
    assert math.isclose(sum(exp["shares"]), 1.0, abs_tol=1e-12)
    assert exp["edges"] == [16.0, 31.0, 69.0, 84.0]
    assert exp["edge_rule"] == "lower-inclusive"
    assert exp["bands"] == ["Crunch", "Tightening", "Neutral", "Expanding", "Abundant"]

    bi = prereg["band_intervals"]
    assert bi["block_length"] == 12
    assert bi["resamples"] == 10000
    assert bi["sensitivity_block_lengths"] == [6, 24]
    assert "descriptive" in bi["status"]

    ct = prereg["correlation_trigger"]
    assert ct["threshold"] == 0.80
    assert "r > threshold" in ct["rule"]
    assert "10000 resamples" in ct["interval"] and "block 12" in ct["interval"]

    assert prereg["diagnostics"]["mad_floor"]["flag_threshold"] == 0.002
    assert prereg["diagnostics"]["effective_weights"]["nominal"] == [0.40, 0.35, 0.25]
    assert prereg["diagnostics"]["distortion_2020"]["exclude"] == ["2020-03", "2022-12"]


def test_every_diagnostic_is_present_with_a_definition(prereg):
    diag = prereg["diagnostics"]
    assert sorted(diag) == sorted(DIAGNOSTIC_KEYS)
    for key in DIAGNOSTIC_KEYS:
        assert diag[key]["definition"], key


def test_variant_grid_has_exactly_the_listed_ids_and_one_frozen_per_family(prereg):
    grid = prereg["variants"]["grid"]
    assert [v["id"] for v in grid] == VARIANT_IDS
    assert len(set(v["id"] for v in grid)) == 29
    families: dict[str, list[bool]] = {}
    for v in grid:
        assert set(v) == {"id", "family", "frozen", "definition"}, v["id"]
        assert isinstance(v["frozen"], bool) and v["definition"]
        families.setdefault(v["family"], []).append(v["frozen"])
    assert len(families) == 11
    for family, flags in families.items():
        assert sum(flags) == 1, family
    assert sum(1 for v in grid if v["frozen"]) == 11
    assert prereg["variants"]["rule"] == "variants are reported, never adopted (D-05)"


def test_the_hash_file_matches_the_bytes(repo_root, prereg_bytes):
    line = (repo_root / PREREG_HASH).read_text(encoding="ascii")
    assert line.endswith("\n") and line.count("\n") == 1
    digest, name = line.rstrip("\n").split("  ")
    assert name == "preregistered.toml"
    assert len(digest) == 64 and digest == digest.lower()
    assert digest == hashlib.sha256(prereg_bytes).hexdigest()


def test_the_file_has_no_carriage_returns_and_no_forbidden_names(prereg_bytes):
    assert b"\r" not in prereg_bytes
    text = prereg_bytes.decode("utf-8")
    for word in ("DX" + "Y", "US" + "DX"):
        assert word not in text


# ---- tracer: one surrogate-trigger verdict on synthetic data -------------------


def _synthetic_columns(seed: int, length: int, rho: float = 0.6) -> np.ndarray:
    rng = random.Random(seed)
    cols = []
    for _ in range(3):
        x, col = 0.0, []
        for _ in range(length + 50):
            x = rho * x + rng.gauss(0.0, 1.0)
            col.append(x)
        cols.append(col[50:])
    return np.array(cols).T


def _stand_in_scores(X: np.ndarray, window: int = 120) -> list[float]:
    """Single-stage stand-in: rolling robust z of the column mean, inclusive of t."""
    m = np.asarray(X, dtype=float).mean(axis=1)
    out = []
    for t in range(window - 1, m.size):
        win = m[t - window + 1 : t + 1]
        med = float(np.median(win))
        mad = float(np.median(np.abs(win - med)))
        z = 0.0 if mad == 0 else max(-3.0, min(3.0, (m[t] - med) / (1.4826 * mad)))
        out.append(100.0 * 0.5 * (1.0 + math.erf(z / math.sqrt(2.0))))
    return out


def test_tracer_surrogate_trigger_returns_a_verdict_from_the_registered_rule(prereg):
    exp = prereg["expected_band_shares"]
    X = _synthetic_columns(1, 119 + 60)
    verdict = g2stats.surrogate_trigger(
        X, _stand_in_scores,
        edges=exp["edges"], expected=exp["shares"],
        surrogates=99, seed=prereg["band_trigger"]["seed"], max_count=4,
    )
    assert set(verdict) == {
        "n_prints", "shares", "tv_obs", "count_ge", "p_value", "max_count", "met",
        "tv_star_quantiles",
    }
    assert verdict["n_prints"] == 60
    assert math.isclose(sum(verdict["shares"]), 1.0, abs_tol=1e-12)
    assert 0 <= verdict["count_ge"] <= 99
    assert verdict["p_value"] == (1 + verdict["count_ge"]) / 100
    assert verdict["met"] == (verdict["count_ge"] <= verdict["max_count"])
    q = verdict["tv_star_quantiles"]
    assert q["p05"] <= q["p50"] <= q["p95"]
    again = g2stats.surrogate_trigger(
        X, _stand_in_scores,
        edges=exp["edges"], expected=exp["shares"],
        surrogates=99, seed=prereg["band_trigger"]["seed"], max_count=4,
    )
    assert again == verdict  # fixed seed, stdlib stream: identical
