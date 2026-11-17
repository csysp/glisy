"""Unit tests for g2stats on synthetic data only (V-19, D-30).

The stand-in score function used by the trigger and calibration tests lives here,
never in g2stats: it is a single-stage rolling robust z of the column mean, not the
real two-stage pipeline (that runs in plan 02-09).
"""

from __future__ import annotations

import math
import random

import numpy as np
import pytest

import g2stats

EDGES = [16.0, 31.0, 69.0, 84.0]
EXPECTED = [0.16, 0.15, 0.38, 0.15, 0.16]


def stand_in_scores(X, window: int = 120) -> list[float]:
    m = np.asarray(X, dtype=float).mean(axis=1)
    out = []
    for t in range(window - 1, m.size):
        win = m[t - window + 1 : t + 1]
        med = float(np.median(win))
        mad = float(np.median(np.abs(win - med)))
        z = 0.0 if mad == 0 else max(-3.0, min(3.0, (m[t] - med) / (1.4826 * mad)))
        out.append(100.0 * 0.5 * (1.0 + math.erf(z / math.sqrt(2.0))))
    return out


# ---- bands and distance -----------------------------------------------------------


def test_tv_distance_of_identical_vectors_is_zero_and_of_a_point_mass_is_0_84():
    assert g2stats.tv_distance(EXPECTED, EXPECTED) == 0.0
    assert g2stats.tv_distance([1, 0, 0, 0, 0], EXPECTED) == pytest.approx(0.84, abs=1e-15)
    with pytest.raises(ValueError):
        g2stats.tv_distance([1, 0], EXPECTED)


def test_band_index_is_lower_inclusive_at_every_edge():
    assert g2stats.band_index(16.0, EDGES) == 1
    assert g2stats.band_index(15.999999, EDGES) == 0
    assert g2stats.band_index(84.0, EDGES) == 4
    assert g2stats.band_index(100.0, EDGES) == 4
    assert g2stats.band_index(0.0, EDGES) == 0
    assert g2stats.band_index(31.0, EDGES) == 2
    assert g2stats.band_index(68.999999, EDGES) == 2
    assert g2stats.band_index(69.0, EDGES) == 3
    assert list(g2stats.band_index([5.0, 20.0, 50.0, 70.0, 90.0], EDGES)) == [0, 1, 2, 3, 4]
    with pytest.raises(ValueError):
        g2stats.band_index(float("nan"), EDGES)


def test_band_shares_count_each_band_and_sum_to_one():
    shares = g2stats.band_shares([5.0, 16.0, 40.0, 50.0, 90.0, 99.0, 50.0, 50.0], EDGES)
    assert list(shares) == [1 / 8, 1 / 8, 4 / 8, 0.0, 2 / 8]
    assert shares.sum() == pytest.approx(1.0, abs=1e-15)


# ---- phase surrogate ----------------------------------------------------------------


@pytest.mark.parametrize("T", [180, 181])
def test_phase_surrogate_preserves_periodograms_and_circular_cross_covariance(T):
    rng = random.Random(3)
    base = np.array([[rng.gauss(0, 1) for _ in range(3)] for _ in range(T)])
    X = np.cumsum(base, axis=0) * 0.1 + base  # autocorrelated, with cross-correlation
    X[:, 1] += 0.5 * X[:, 0]
    S = g2stats.phase_surrogate(X, random.Random(11).random)
    assert S.shape == X.shape
    np.testing.assert_allclose(np.abs(np.fft.rfft(S, axis=0)) ** 2,
                               np.abs(np.fft.rfft(X, axis=0)) ** 2, rtol=1e-9, atol=1e-9)
    np.testing.assert_allclose(S.mean(axis=0), X.mean(axis=0), atol=1e-9)
    for lag in range(0, 13):
        for i, j in ((0, 1), (0, 2), (1, 2)):
            ours = np.mean(S[:, i] * np.roll(S[:, j], -lag))
            theirs = np.mean(X[:, i] * np.roll(X[:, j], -lag))
            assert abs(ours - theirs) < 1e-9, (lag, i, j)
    assert not np.allclose(S, X)  # actually randomised


def test_phase_surrogate_is_deterministic_per_seed_and_differs_across_seeds():
    X = np.array([[math.sin(0.3 * t), math.cos(0.17 * t), (t % 7) / 7.0] for t in range(100)])
    a = g2stats.phase_surrogate(X, random.Random(5).random)
    b = g2stats.phase_surrogate(X, random.Random(5).random)
    c = g2stats.phase_surrogate(X, random.Random(6).random)
    assert np.array_equal(a, b)
    assert not np.allclose(a, c)
    with pytest.raises(ValueError):
        g2stats.phase_surrogate(np.zeros(10), random.Random(1).random)


# ---- block bootstraps and correlation ------------------------------------------------


def test_mbb_band_ci_on_constant_indicators_is_degenerate_and_deterministic():
    ind = np.zeros((60, 5))
    ind[:, 3] = 1.0
    ci = g2stats.mbb_band_ci(ind, block=12, resamples=500, seed=7)
    assert ci["lower"] == [0.0, 0.0, 0.0, 1.0, 0.0]
    assert ci["upper"] == [0.0, 0.0, 0.0, 1.0, 0.0]
    rng = random.Random(2)
    mixed = np.eye(5)[[rng.randrange(5) for _ in range(80)]]
    one = g2stats.mbb_band_ci(mixed, block=12, resamples=500, seed=9)
    two = g2stats.mbb_band_ci(mixed, block=12, resamples=500, seed=9)
    other = g2stats.mbb_band_ci(mixed, block=12, resamples=500, seed=10)
    assert one == two
    assert one != other
    for lo, hi, share in zip(one["lower"], one["upper"], mixed.mean(axis=0)):
        assert lo <= share <= hi
    with pytest.raises(ValueError):
        g2stats.mbb_band_ci(np.zeros((5, 5)), block=12, resamples=10, seed=1)


def test_pearson_matches_numpy_corrcoef():
    rng = random.Random(4)
    a = [rng.gauss(0, 1) for _ in range(200)]
    b = [0.6 * x + rng.gauss(0, 1) for x in a]
    assert abs(g2stats.pearson(a, b) - float(np.corrcoef(a, b)[0, 1])) < 1e-12
    assert g2stats.pearson(a, a) == pytest.approx(1.0, abs=1e-12)
    with pytest.raises(ValueError):
        g2stats.pearson(a, [1.0] * 200)
    with pytest.raises(ValueError):
        g2stats.pearson(a, b[:-1])


def test_mbb_corr_ci_is_deterministic_and_brackets_a_correlated_pair():
    rng = random.Random(8)
    a = [rng.gauss(0, 1) for _ in range(150)]
    b = [0.7 * x + 0.5 * rng.gauss(0, 1) for x in a]
    one = g2stats.mbb_corr_ci(a, b, block=12, resamples=1000, seed=3)
    two = g2stats.mbb_corr_ci(a, b, block=12, resamples=1000, seed=3)
    other = g2stats.mbb_corr_ci(a, b, block=12, resamples=1000, seed=4)
    assert one == two
    assert one != other
    assert one["r"] == pytest.approx(g2stats.pearson(a, b), abs=1e-15)
    assert one["lower"] < one["r"] < one["upper"]
    assert one["upper"] <= 1.0 and one["lower"] > 0.0


# ---- AR(1) columns and calibration ----------------------------------------------------


def test_ar1_columns_has_the_requested_lag_one_autocorrelation_and_is_seeded():
    for rho in (0.5, 0.9):
        X = g2stats.ar1_columns(rho, 20000, 3, random.Random(21))
        assert X.shape == (20000, 3)
        for k in range(3):
            c = X[:, k] - X[:, k].mean()
            r1 = float(np.sum(c[1:] * c[:-1]) / np.sum(c * c))
            assert abs(r1 - rho) < 0.05, (rho, k, r1)
    a = g2stats.ar1_columns(0.5, 50, 3, random.Random(1))
    b = g2stats.ar1_columns(0.5, 50, 3, random.Random(1))
    assert np.array_equal(a, b)
    with pytest.raises(ValueError):
        g2stats.ar1_columns(1.0, 50, 3, random.Random(1))


def test_calibrate_reports_rate_as_rejections_over_reps_and_passes_seeds_through():
    kwargs = dict(rho=0.5, reps=6, surrogates=19, max_count=0, seed=123,
                  length=119 + 30, edges=EDGES, expected=EXPECTED)
    one = g2stats.calibrate(stand_in_scores, **kwargs)
    two = g2stats.calibrate(stand_in_scores, **kwargs)
    assert one == two
    assert set(one) == {"rho", "reps", "rejections", "rate", "surrogates", "max_count", "seed"}
    assert one["rate"] == one["rejections"] / one["reps"] == one["rejections"] / 6
    assert (one["rho"], one["reps"], one["surrogates"], one["max_count"], one["seed"]) == (
        0.5, 6, 19, 0, 123)
    other = g2stats.calibrate(stand_in_scores, **{**kwargs, "seed": 124})
    assert other["seed"] == 124


@pytest.mark.slow
def test_calibration_with_the_stand_in_pipeline_has_a_low_rejection_rate():
    result = g2stats.calibrate(
        stand_in_scores, rho=0.5, reps=100, surrogates=99, max_count=4,
        seed=20261118, length=119 + 151, edges=EDGES, expected=EXPECTED,
    )
    assert result["reps"] == 100
    assert result["rate"] <= 0.12, result
