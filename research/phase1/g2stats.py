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
