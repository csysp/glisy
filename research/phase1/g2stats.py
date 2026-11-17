"""Statistics for gate G2 (brief phase 1, notebook prototype).

Research tooling, not the ``gli`` package (K36). Every rule number (surrogate count,
seeds, block length, maximum count, band edges, expected shares) lives in
``research/phase1/preregistered.toml`` and reaches this module through arguments;
this module holds no rule constants of its own, so editing a rule here cannot
change a pre-registered verdict.

Random numbers for every published statistic come from the standard-library
stream ``random.Random(seed).random()`` (or ``.gauss``), never from numpy's
generators, so results do not depend on the numpy release (RESEARCH sections 10
and 11). No scipy: the arithmetic is numpy and the standard library.

Conventions fixed here (and tested in ``tests/test_g2stats.py``):

* Bands are lower-inclusive: with edges ``(16, 31, 69, 84)`` a score of exactly 16.0
  is in band 1 and exactly 84.0 is in band 4.
* The surrogate test is one-sided on the total-variation distance between the
  realised band shares and the expected shares. It is met if and only if at most
  ``max_count`` surrogate distances are at least the observed one.
"""

from __future__ import annotations

import math
import random
from typing import Callable, Sequence

import numpy as np


def band_index(scores, edges: Sequence[float]):
    """Band number (0 to len(edges)) of each score, lower-inclusive.

    A score equal to an edge belongs to the band above that edge. A non-finite
    score is an error, never a silent band.
    """
    arr = np.asarray(scores, dtype=float)
    if not np.all(np.isfinite(arr)):
        raise ValueError("band_index: scores must be finite")
    out = np.searchsorted(np.asarray(edges, dtype=float), arr, side="right")
    return int(out) if arr.ndim == 0 else out


def band_shares(scores, edges: Sequence[float]) -> np.ndarray:
    """Share of the scores in each band (length len(edges) + 1, sums to 1)."""
    arr = np.asarray(scores, dtype=float).ravel()
    if arr.size == 0:
        raise ValueError("band_shares: no scores")
    counts = np.bincount(band_index(arr, edges), minlength=len(edges) + 1)
    return counts / arr.size


def tv_distance(f: Sequence[float], e: Sequence[float]) -> float:
    """Total-variation distance: 0.5 times the sum of absolute share differences."""
    fa = np.asarray(f, dtype=float)
    ea = np.asarray(e, dtype=float)
    if fa.shape != ea.shape:
        raise ValueError("tv_distance: shares must have the same length")
    return float(0.5 * np.abs(fa - ea).sum())


def phase_surrogate(X, uniform: Callable[[], float]) -> np.ndarray:
    """Multivariate phase-randomised surrogate of the columns of ``X`` (T by k).

    FFT each column, multiply by exp(i theta_k) with the SAME phases for every
    column, inverse FFT. The same phases preserve each column's periodogram and
    the circular cross-covariances between columns. Phase 0 at frequency 0 and,
    when T is even, at the Nyquist frequency, so the output is real and keeps the
    column means. ``uniform()`` returns U[0, 1); one draw per frequency, in
    frequency order (T // 2 + 1 draws, including the two that are then fixed at 0),
    so the stream consumed per surrogate does not depend on T's parity rule.
    """
    arr = np.asarray(X, dtype=float)
    if arr.ndim != 2:
        raise ValueError("phase_surrogate: X must be two-dimensional (T by k)")
    T = arr.shape[0]
    spectrum = np.fft.rfft(arr, axis=0)
    theta = 2.0 * np.pi * np.array([uniform() for _ in range(spectrum.shape[0])])
    theta[0] = 0.0
    if T % 2 == 0:
        theta[-1] = 0.0
    return np.fft.irfft(spectrum * np.exp(1j * theta)[:, None], n=T, axis=0)


def _check_shares(edges: Sequence[float], expected: Sequence[float]) -> None:
    if len(expected) != len(edges) + 1:
        raise ValueError("expected shares must have one more entry than edges")
    if abs(math.fsum(expected) - 1.0) > 1e-9:
        raise ValueError("expected shares must sum to 1")


def _trigger_with_rng(X, score_fn, *, edges, expected, surrogates, rng, max_count) -> dict:
    """The surrogate trigger drawing its phases from an existing stdlib stream."""
    _check_shares(edges, expected)
    if int(surrogates) < 1:
        raise ValueError("surrogates must be at least 1")
    if int(max_count) < 0:
        raise ValueError("max_count must not be negative")
    arr = np.asarray(X, dtype=float)
    obs_scores = np.asarray(score_fn(arr), dtype=float)
    shares = band_shares(obs_scores, edges)
    tv_obs = tv_distance(shares, expected)
    tv_star = np.empty(int(surrogates))
    for i in range(int(surrogates)):
        surrogate = phase_surrogate(arr, rng.random)
        tv_star[i] = tv_distance(band_shares(score_fn(surrogate), edges), expected)
    count_ge = int(np.sum(tv_star >= tv_obs))
    q5, q50, q95 = np.percentile(tv_star, [5, 50, 95])
    return {
        "n_prints": int(obs_scores.size),
        "shares": [float(v) for v in shares],
        "tv_obs": float(tv_obs),
        "count_ge": count_ge,
        "p_value": (1 + count_ge) / (1 + int(surrogates)),
        "max_count": int(max_count),
        "met": count_ge <= int(max_count),
        "tv_star_quantiles": {"p05": float(q5), "p50": float(q50), "p95": float(q95)},
    }


def surrogate_trigger(
    X,
    score_fn: Callable[[np.ndarray], Sequence[float]],
    *,
    edges: Sequence[float],
    expected: Sequence[float],
    surrogates: int,
    seed: int,
    max_count: int,
) -> dict:
    """The G2 band trigger: total-variation distance against phase surrogates.

    ``score_fn(X)`` returns the headline scores of the print months (the last N
    rows' worth of scores) for a (T by 3) array of pillar signals; it is injected so
    the real two-stage pipeline plugs in later and a stand-in plugs in for tests.
    The observed distance and ``surrogates`` surrogate distances are computed with
    the same function. Met if and only if ``count_ge <= max_count``, where
    ``count_ge`` is the number of surrogate distances at least the observed one;
    the Monte Carlo p-value is ``(1 + count_ge) / (1 + surrogates)``.
    """
    return _trigger_with_rng(
        X,
        score_fn,
        edges=edges,
        expected=expected,
        surrogates=surrogates,
        rng=random.Random(seed),
        max_count=max_count,
    )


# ---- descriptive moving-block bootstraps ------------------------------------------


def _block_starts(n: int, block: int, resamples: int, rng: random.Random) -> np.ndarray:
    """Block start indices, shape (resamples, ceil(n / block)).

    One stdlib draw per block, resample after resample: ``int(rng.random() * (n - block + 1))``.
    """
    if block < 1 or int(resamples) < 1:
        raise ValueError("block and resamples must be at least 1")
    if n < block:
        raise ValueError(f"series of length {n} is shorter than the block length {block}")
    starts = n - block + 1
    n_blocks = -(-n // block)
    return np.array(
        [[int(rng.random() * starts) for _ in range(n_blocks)] for _ in range(int(resamples))],
        dtype=np.int64,
    )


def mbb_band_ci(indicators, *, block: int, resamples: int, seed: int) -> dict:
    """Moving-block-bootstrap interval of each band share (descriptive only, D-15).

    ``indicators`` is (N, bands) of 0/1 band indicators over the print months.
    ``ceil(N / block)`` overlapping blocks per resample, denominator
    ``blocks * block``, numpy.percentile default method at 2.5 and 97.5 (the
    convention of RESEARCH 11.3, so the scratch calibration table applies).
    """
    ind = np.asarray(indicators, dtype=float)
    if ind.ndim != 2:
        raise ValueError("mbb_band_ci: indicators must be two-dimensional (N by bands)")
    n = ind.shape[0]
    idx = _block_starts(n, block, resamples, random.Random(seed))
    n_blocks = idx.shape[1]
    cs = np.vstack([np.zeros((1, ind.shape[1])), np.cumsum(ind, axis=0)])
    shares = (cs[idx + block] - cs[idx]).sum(axis=1) / (n_blocks * block)
    lower, upper = np.percentile(shares, [2.5, 97.5], axis=0)
    return {
        "lower": [float(v) for v in lower],
        "upper": [float(v) for v in upper],
        "n": int(n),
        "block": int(block),
        "resamples": int(resamples),
        "seed": int(seed),
    }


def pearson(a, b) -> float:
    """Pearson correlation of two equal-length series (error on constant input)."""
    x = np.asarray(a, dtype=float).ravel()
    y = np.asarray(b, dtype=float).ravel()
    if x.size != y.size:
        raise ValueError("pearson: series must have the same length")
    if x.size < 2:
        raise ValueError("pearson: need at least two observations")
    dx = x - x.mean()
    dy = y - y.mean()
    denom = math.sqrt(float(dx @ dx) * float(dy @ dy))
    if denom == 0.0:
        raise ValueError("pearson: a series has zero variance")
    return float(dx @ dy) / denom


def mbb_corr_ci(a, b, *, block: int, resamples: int, seed: int) -> dict:
    """Moving-block-bootstrap interval of the Pearson correlation (descriptive).

    Month pairs are resampled together by the same block starts (the convention of
    ``mbb_band_ci``). A resample with a constant column has no correlation and is
    left out of the percentiles; the number left out is reported as ``undefined``.
    """
    x = np.asarray(a, dtype=float).ravel()
    y = np.asarray(b, dtype=float).ravel()
    if x.size != y.size:
        raise ValueError("mbb_corr_ci: series must have the same length")
    r_obs = pearson(x, y)
    starts = _block_starts(x.size, block, resamples, random.Random(seed))
    idx = (starts[:, :, None] + np.arange(block)[None, None, :]).reshape(starts.shape[0], -1)
    xs = x[idx]
    ys = y[idx]
    dx = xs - xs.mean(axis=1, keepdims=True)
    dy = ys - ys.mean(axis=1, keepdims=True)
    num = (dx * dy).sum(axis=1)
    den = np.sqrt((dx * dx).sum(axis=1) * (dy * dy).sum(axis=1))
    ok = den > 0.0
    r_star = num[ok] / den[ok]
    if r_star.size == 0:
        raise ValueError("mbb_corr_ci: every resample had a constant column")
    lower, upper = np.percentile(r_star, [2.5, 97.5])
    return {
        "r": r_obs,
        "lower": float(lower),
        "upper": float(upper),
        "n": int(x.size),
        "block": int(block),
        "resamples": int(resamples),
        "seed": int(seed),
        "undefined": int((~ok).sum()),
    }


# ---- calibration ---------------------------------------------------------------------


def ar1_columns(rho: float, length: int, columns: int, rng, *, burn_in: int = 200) -> np.ndarray:
    """Independent stationary Gaussian AR(1) columns, shape (length, columns).

    x_t = rho * x_{t-1} + e_t with e_t = ``rng.gauss(0.0, 1.0)`` (unit innovation
    variance), started at 0 and run for ``burn_in`` steps that are discarded.
    Draw order: column by column, burn-in steps first, then the kept steps.
    """
    if not -1.0 < rho < 1.0:
        raise ValueError("ar1_columns: rho must be inside (-1, 1)")
    out = np.empty((int(length), int(columns)))
    for k in range(int(columns)):
        x = 0.0
        for _ in range(int(burn_in)):
            x = rho * x + rng.gauss(0.0, 1.0)
        for t in range(int(length)):
            x = rho * x + rng.gauss(0.0, 1.0)
            out[t, k] = x
    return out


def calibrate(
    score_fn: Callable[[np.ndarray], Sequence[float]],
    *,
    rho: float,
    reps: int,
    surrogates: int,
    max_count: int,
    seed: int,
    length: int,
    edges: Sequence[float],
    expected: Sequence[float],
) -> dict:
    """Rejection rate of the surrogate trigger on fresh stationary AR(1) data.

    One ``random.Random(seed)`` stream draws each replication's three AR(1) columns
    and then that replication's surrogate phases, in replication order. A
    replication is a rejection when the trigger is met at ``max_count``. The real
    pipeline is the caller's ``score_fn`` (plan 02-09); this function only runs the
    harness. ``rate = rejections / reps``.
    """
    if int(reps) < 1:
        raise ValueError("reps must be at least 1")
    rng = random.Random(seed)
    rejections = 0
    for _ in range(int(reps)):
        X = ar1_columns(rho, length, 3, rng)
        verdict = _trigger_with_rng(
            X, score_fn, edges=edges, expected=expected,
            surrogates=surrogates, rng=rng, max_count=max_count,
        )
        rejections += bool(verdict["met"])
    return {
        "rho": rho,
        "reps": int(reps),
        "rejections": int(rejections),
        "rate": rejections / int(reps),
        "surrogates": int(surrogates),
        "max_count": int(max_count),
        "seed": int(seed),
    }
