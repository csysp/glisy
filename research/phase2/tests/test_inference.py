"""Tests of the brief phase 2 statistics engine (``research/phase2/inference.py``).

Research tooling, not the ``gli`` package (K36). Everything runs on synthetic data produced in
this file with the stdlib stream; each column of the engine is compared with a brute-force
definition written out here in plain loops (D-04, D-13).
"""

from __future__ import annotations

import math
import random
import statistics

import numpy as np
import pytest
import statsmodels.api as sm

import inference as inf


def _gauss_panel(rows: int, cols: int, seed: int) -> np.ndarray:
    rng = random.Random(seed)
    return np.array([[rng.gauss(0.0, 1.0) for _ in range(cols)] for _ in range(rows)])


def _ar1(n: int, rho: float, seed: int) -> np.ndarray:
    rng = random.Random(seed)
    x = 0.0
    for _ in range(200):
        x = rho * x + rng.gauss(0.0, 1.0)
    out = []
    for _ in range(n):
        x = rho * x + rng.gauss(0.0, 1.0)
        out.append(x)
    return np.array(out)


def _pearson_loop(a, b) -> float:
    n = len(a)
    ma = sum(a) / n
    mb = sum(b) / n
    sab = sum((p - ma) * (q - mb) for p, q in zip(a, b))
    saa = sum((p - ma) ** 2 for p in a)
    sbb = sum((q - mb) ** 2 for q in b)
    return sab / math.sqrt(saa * sbb)


def _fwd_loop(col, offsets, lag, h):
    return [sum(col[o + lag + j] for j in range(h)) for o in offsets]


def _cell(panel, target, h, lag=0, d=0, n=40, seed=1, cell_id=None):
    x = _ar1(n, 0.9, seed)
    offsets = np.arange(n) + 2
    return inf.Cell(cell_id or f"c{target}_{h}_{lag}", target, x, offsets, lag, h, d)


# ---- forward sums ---------------------------------------------------------------------------


@pytest.mark.parametrize("lag,h", [(0, 1), (0, 3), (2, 1), (2, 3)])
def test_forward_sums_equals_explicit_loops(lag, h):
    panel = _gauss_panel(30, 2, 5)
    offsets = np.array([2, 3, 5, 7, 9, 10])
    got = inf.forward_sums(panel, offsets, lag, h)
    assert got.shape == (6, 2)
    for k in range(2):
        want = _fwd_loop(panel[:, k], offsets, lag, h)
        assert np.allclose(got[:, k], want, rtol=0.0, atol=1e-12)


def test_forward_sums_refuses_a_window_beyond_the_panel():
    panel = _gauss_panel(30, 2, 5)
    with pytest.raises(ValueError):
        inf.forward_sums(panel, np.array([27]), 0, 4)  # rows 27..30 do not exist
    with pytest.raises(ValueError):
        inf.forward_sums(panel, np.array([-1]), 0, 1)
    inf.forward_sums(panel, np.array([26]), 0, 4)  # rows 26..29: the last window that fits


# ---- block starts and the circular index -------------------------------------------------------


def test_block_starts_shape_range_and_seed():
    a = inf.block_starts(50, 6, 20, random.Random(3))
    b = inf.block_starts(50, 6, 20, random.Random(3))
    c = inf.block_starts(50, 6, 20, random.Random(4))
    assert a.shape == (20, math.ceil(50 / 6))
    assert a.min() >= 0 and a.max() <= 49
    assert np.array_equal(a, b)
    assert not np.array_equal(a, c)
    # the documented draw: resample by resample, block by block, int(random() * n)
    rng = random.Random(3)
    expect = [[int(rng.random() * 50) for _ in range(9)] for _ in range(20)]
    assert a.tolist() == expect


def test_resample_index_wraps_circularly_and_has_length_n():
    starts = np.array([[8, 3, 5], [0, 9, 2]])
    idx = inf.resample_index(10, 4, starts)
    assert idx.shape == (2, 10)
    assert idx[0].tolist() == [8, 9, 0, 1, 3, 4, 5, 6, 5, 6]  # wraps 9 -> 0, trimmed to n
    assert idx[1].tolist() == [0, 1, 2, 3, 9, 0, 1, 2, 2, 3]
    assert inf.resample_index(10, 4, np.array([8, 3, 5])).tolist() == idx[0].tolist()
    with pytest.raises(ValueError):
        inf.resample_index(10, 4, np.array([[1, 2, 3, 4]]))


# ---- null resampling ----------------------------------------------------------------------------


def _null_by_hand(panel, cell, block, resamples, seed):
    """Brute force: explicit resampled panel, explicit forward sums, fixed predictor."""
    n = panel.shape[0]
    starts = inf.block_starts(n, block, resamples, random.Random(seed))
    out = []
    for b in range(resamples):
        idx = inf.resample_index(n, block, starts[b])
        col = panel[idx, cell.target]
        out.append(_pearson_loop(list(cell.x), _fwd_loop(col, cell.offsets.tolist(), cell.lag, cell.h)))
    return out


def test_null_r_equals_the_brute_force_resample_and_keeps_the_predictor_fixed():
    panel = _gauss_panel(60, 3, 11)
    cells = [_cell(panel, 1, 3, 0, seed=2), _cell(panel, 2, 1, 1, seed=2)]
    out = inf.null_r(panel, cells, block=6, resamples=25, seed=9)
    assert out["r_star"].shape == (25, 2)
    assert out["undefined"] == [0, 0]
    for j, cell in enumerate(cells):
        want = _null_by_hand(panel, cell, 6, 25, 9)
        assert np.allclose(out["r_star"][:, j], want, rtol=0.0, atol=1e-12)


def test_null_r_is_deterministic_and_seed_sensitive():
    panel = _gauss_panel(60, 3, 11)
    cells = [_cell(panel, 0, 6, 0, seed=4), _cell(panel, 1, 12, 0, seed=4)]
    a = inf.null_r(panel, cells, block=6, resamples=40, seed=5)
    b = inf.null_r(panel, cells, block=6, resamples=40, seed=5)
    c = inf.null_r(panel, cells, block=6, resamples=40, seed=6)
    assert np.array_equal(a["r_star"], b["r_star"])
    assert not np.array_equal(a["r_star"], c["r_star"])
    chunked = inf.null_r(panel, cells, block=6, resamples=40, seed=5, chunk=7)
    assert np.allclose(a["r_star"], chunked["r_star"], rtol=0.0, atol=1e-12)


def test_identical_target_columns_get_identical_null_columns():
    base = _gauss_panel(60, 1, 12)
    panel = np.hstack([base, base, _gauss_panel(60, 1, 13)])
    x = _ar1(40, 0.9, 6)
    off = np.arange(40) + 2
    cells = [inf.Cell("a", 0, x, off, 0, 3), inf.Cell("b", 1, x, off, 0, 3), inf.Cell("c", 2, x, off, 0, 3)]
    star = inf.null_r(panel, cells, block=6, resamples=30, seed=1)["r_star"]
    assert np.array_equal(star[:, 0], star[:, 1])
    assert not np.array_equal(star[:, 0], star[:, 2])


def test_a_constant_resample_is_reported_as_undefined_not_dropped():
    panel = _gauss_panel(60, 2, 14)
    panel[:, 1] = 0.25  # every forward sum of this target is constant
    cells = [_cell(panel, 0, 3, 0), _cell(panel, 1, 3, 0)]
    out = inf.null_r(panel, cells, block=6, resamples=20, seed=2)
    assert out["undefined"] == [0, 20]
    assert out["r_star"].shape == (20, 2) and np.isnan(out["r_star"][:, 1]).all()
    with pytest.raises(ValueError):
        inf.stepdown_maxt([0.1, 0.1], out["r_star"])


def test_null_forward_sums_are_the_resampled_forward_sums():
    panel = _gauss_panel(60, 2, 15)
    cell = _cell(panel, 1, 3, 1)
    fs = inf.null_forward_sums(panel, cell, block=6, resamples=12, seed=3)
    assert fs.shape == (12, 40)
    starts = inf.block_starts(60, 6, 12, random.Random(3))
    for b in (0, 5, 11):
        idx = inf.resample_index(60, 6, starts[b])
        want = _fwd_loop(panel[idx, 1], cell.offsets.tolist(), 1, 3)
        assert np.allclose(fs[b], want, rtol=0.0, atol=1e-12)
    # the same stream gives the same correlations as null_r
    r = inf.null_r(panel, [cell], block=6, resamples=12, seed=3)["r_star"][:, 0]
    assert np.allclose([_pearson_loop(list(cell.x), list(row)) for row in fs], r, rtol=0.0, atol=1e-12)


def test_observed_r_equals_the_loop_definition():
    panel = _gauss_panel(60, 3, 16)
    cells = [_cell(panel, 2, 6, 2, seed=7), _cell(panel, 0, 1, 0, seed=8)]
    got = inf.observed_r(panel, cells)
    for r, cell in zip(got, cells):
        want = _pearson_loop(list(cell.x), _fwd_loop(panel[:, cell.target], cell.offsets.tolist(), cell.lag, cell.h))
        assert r == pytest.approx(want, abs=1e-12)


# ---- step-down max-T ------------------------------------------------------------------------------


def _brute_stepdown(r_obs, r_star):
    big_b = len(r_star)
    cells = len(r_obs)
    sd = [statistics.stdev([r_star[b][k] for b in range(big_b)]) for k in range(cells)]
    z_obs = [abs(r_obs[k]) / sd[k] for k in range(cells)]
    z_star = [[abs(r_star[b][k]) / sd[k] for k in range(cells)] for b in range(big_b)]
    order = sorted(range(cells), key=lambda k: (-z_obs[k], k))
    p_step = []
    for j in range(cells):
        tail = order[j:]
        count = sum(1 for b in range(big_b) if max(z_star[b][k] for k in tail) >= z_obs[order[j]])
        p_step.append((1 + count) / (big_b + 1))
    adjusted = [0.0] * cells
    running = 0.0
    for j, k in enumerate(order):
        running = max(running, p_step[j])
        adjusted[k] = running
    raw = [(1 + sum(1 for b in range(big_b) if z_star[b][k] >= z_obs[k])) / (big_b + 1) for k in range(cells)]
    return raw, adjusted, sd, z_obs


def _planted_null(cells, resamples, seed):
    rng = random.Random(seed)
    common = [rng.gauss(0.0, 1.0) for _ in range(resamples)]
    return np.array([[0.7 * common[b] + rng.gauss(0.0, 0.5 + 0.1 * k) for k in range(cells)] for b in range(resamples)])


def test_stepdown_maxt_equals_the_brute_force_definition_on_planted_cases():
    star = _planted_null(4, 50, 21)
    for obs in ([0.9, -0.4, 0.2, 1.1], [0.05, 0.05, -0.05, 0.0], [-2.0, 1.5, 0.3, -0.1]):
        got = inf.stepdown_maxt(obs, star)
        raw, adjusted, sd, z_obs = _brute_stepdown(obs, star.tolist())
        assert got["raw_p"] == pytest.approx(raw, abs=1e-12)
        assert got["adjusted_p"] == pytest.approx(adjusted, abs=1e-12)
        assert got["sd"] == pytest.approx(sd, rel=1e-12)
        assert got["z_obs"] == pytest.approx(z_obs, rel=1e-12)


def test_a_one_cell_family_has_adjusted_p_equal_to_its_raw_p():
    star = _planted_null(1, 80, 22)
    got = inf.stepdown_maxt([0.8], star)
    assert got["adjusted_p"] == got["raw_p"]
    # the p-value is the two-sided resampling p: count of |r*| >= |r_obs| over (B + 1)
    sd = star[:, 0].std(ddof=1)
    count = sum(1 for v in star[:, 0] if abs(v) / sd >= abs(0.8) / sd)
    assert got["raw_p"][0] == pytest.approx((1 + count) / 81, abs=1e-12)


def test_maxt_critical_value_is_the_kth_smallest_maximum_and_matches_the_first_cell_decision():
    big_b = 199
    star = _planted_null(4, big_b, 23)
    sd = star.std(axis=0, ddof=1)
    maxima = np.sort((np.abs(star) / sd).max(axis=1))
    k = math.ceil((1 - 0.05) * (big_b + 1))
    crit = inf.maxt_critical_value(star, 0.05)
    assert k == 190 and crit == maxima[k - 1]
    for sign, expect_reject in ((+1, True), (-1, False)):
        z = crit * (1.0 + sign * 1e-9)
        obs = [z * sd[0] * (1 if sign > 0 else -1), 0.0, 0.0, 0.0]
        adjusted = inf.stepdown_maxt(obs, star)["adjusted_p"][0]
        assert (adjusted <= 0.05) is expect_reject
    # capped at B when the resolution alpha * (B + 1) is below one
    assert inf.maxt_critical_value(star[:30], 0.01) == np.sort((np.abs(star[:30]) / star[:30].std(axis=0, ddof=1)).max(axis=1))[29]
    with pytest.raises(ValueError):
        inf.maxt_critical_value(star, 1.0)


def test_one_sided_p_holm_and_bh_equal_their_definitions():
    star = _planted_null(3, 99, 24)
    obs = np.array([0.6, -0.5, 0.1])
    got = inf.one_sided_p(obs, star, np.array([1, -1, 1]))
    for k, s in enumerate((1, -1, 1)):
        count = sum(1 for b in range(99) if s * star[b, k] >= s * obs[k])
        assert got[k] == pytest.approx((1 + count) / 100, abs=1e-12)
    assert inf.one_sided_p([0.6], star[:, 0], 1) == [got[0]]
    with pytest.raises(ValueError):
        inf.one_sided_p(obs, star, 0)
    p = [0.04, 0.001, 0.30, 0.012, 0.012, 0.75]
    order = sorted(range(6), key=lambda i: p[i])
    holm_want = [0.0] * 6
    running = 0.0
    for rank, i in enumerate(order):
        running = max(running, (6 - rank) * p[i])
        holm_want[i] = min(1.0, running)
    assert inf.holm(p) == pytest.approx(holm_want, abs=1e-12)
    bh_want = [0.0] * 6
    running = 1.0
    for rank in range(5, -1, -1):
        i = order[rank]
        running = min(running, p[i] * 6 / (rank + 1))
        bh_want[i] = running
    assert inf.bh_q(p) == pytest.approx(bh_want, abs=1e-12)
    with pytest.raises(ValueError):
        inf.holm([0.5, 1.5])


# ---- Hodrick 1B, Newey-West, Spearman ----------------------------------------------------------


def test_hodrick_1b_equals_the_double_loop_definition():
    rng = random.Random(31)
    n, h, lag = 10, 3, 1
    x = [rng.gauss(0.0, 1.0) for _ in range(n)]
    offsets = [i + 2 for i in range(n)]
    col = [rng.gauss(0.0, 1.0) for _ in range(offsets[-1] + lag + h)]
    got = inf.hodrick_1b(x, col, offsets, lag, h)
    xbar = sum(x) / n
    xc = [v - xbar for v in x]
    sxx = sum(v * v for v in xc)
    fs = _fwd_loop(col, offsets, lag, h)
    fbar = sum(fs) / n
    beta = sum(a * (f - fbar) for a, f in zip(xc, fs)) / sxx
    covered = sorted({o + lag + j for o in offsets for j in range(h)})
    rbar = sum(col[s] for s in covered) / len(covered)
    meat = 0.0
    for s in covered:
        z_s = sum(xc[i] for i in range(n) if offsets[i] + lag <= s <= offsets[i] + lag + h - 1)
        meat += (z_s * (col[s] - rbar)) ** 2
    se = math.sqrt(meat) / sxx
    sd_x = statistics.stdev(x)
    sd_f = statistics.stdev(fs)
    assert got["beta"] == pytest.approx(beta, abs=1e-12)
    assert got["se"] == pytest.approx(se, abs=1e-12)
    assert got["t"] == pytest.approx(beta / se, abs=1e-12)
    assert got["ci_beta"] == pytest.approx([beta - 1.959963984540054 * se, beta + 1.959963984540054 * se], abs=1e-12)
    assert got["r"] == pytest.approx(beta * sd_x / sd_f, abs=1e-12)
    assert got["r"] == pytest.approx(_pearson_loop(x, fs), abs=1e-12)
    assert got["ci_r"] == pytest.approx([v * sd_x / sd_f for v in got["ci_beta"]], abs=1e-12)


def _hac_by_hand(x, y, lags):
    n = len(x)
    exog = np.column_stack([np.ones(n), x])
    xtx_inv = np.linalg.inv(exog.T @ exog)
    resid = y - exog @ (xtx_inv @ exog.T @ y)
    scores = exog * resid[:, None]
    meat = scores.T @ scores
    for j in range(1, lags + 1):
        gamma = scores[j:].T @ scores[:-j]
        meat = meat + (1.0 - j / (lags + 1.0)) * (gamma + gamma.T)
    cov = xtx_inv @ meat @ xtx_inv * (n / (n - 2))
    return float((xtx_inv @ exog.T @ y)[1]), float(math.sqrt(cov[1, 1]))


def test_newey_west_equals_statsmodels_and_an_independent_bartlett_sandwich():
    rng = random.Random(41)
    x = np.array([rng.gauss(0.0, 1.0) for _ in range(70)])
    y = 0.3 * x + np.array([rng.gauss(0.0, 1.0) for _ in range(70)])
    for lags in (1, 3, 6):
        got = inf.newey_west(x, y, lags)
        fit = sm.OLS(y, sm.add_constant(x)).fit(
            cov_type="HAC", cov_kwds={"maxlags": lags, "kernel": "bartlett", "use_correction": True}
        )
        assert got["maxlags"] == lags
        assert got["beta"] == pytest.approx(float(fit.params[1]), abs=1e-12)
        assert got["se"] == pytest.approx(float(fit.bse[1]), abs=1e-12)
        assert got["t"] == pytest.approx(float(fit.tvalues[1]), abs=1e-12)
        beta, se = _hac_by_hand(x, y, lags)
        assert got["beta"] == pytest.approx(beta, abs=1e-12)
        assert got["se"] == pytest.approx(se, rel=1e-10)
        scale = float(x.std(ddof=1) / y.std(ddof=1))
        assert got["ci_r"] == pytest.approx([v * scale for v in got["ci_beta"]], abs=1e-12)


def test_spearman_is_pearson_on_mid_ranks_with_ties():
    x = [3.0, 1.0, 2.0, 2.0, 5.0, 4.0]
    y = [1.0, 2.0, 2.0, 7.0, 3.0, 3.0]

    def mid(v):
        return [sum(1 for u in v if u < a) + (sum(1 for u in v if u == a) + 1) / 2.0 for a in v]

    assert mid(x) == [4.0, 1.0, 2.5, 2.5, 6.0, 5.0]
    assert inf.spearman(x, y) == pytest.approx(_pearson_loop(mid(x), mid(y)), abs=1e-12)
    assert inf.spearman([1, 2, 3, 4], [4, 3, 2, 1]) == pytest.approx(-1.0, abs=1e-12)


def test_every_function_refuses_too_few_observations_or_a_constant_input():
    panel = _gauss_panel(30, 2, 51)
    with pytest.raises(ValueError):
        inf.spearman([1.0, 2.0], [1.0, 2.0])
    with pytest.raises(ValueError):
        inf.spearman([1.0, 1.0, 1.0, 1.0], [1.0, 2.0, 3.0, 4.0])
    with pytest.raises(ValueError):
        inf.newey_west([1.0, 2.0], [1.0, 2.0], 1)
    with pytest.raises(ValueError):
        inf.newey_west([1.0, 1.0, 1.0, 1.0], [1.0, 2.0, 3.0, 5.0], 1)
    with pytest.raises(ValueError):
        inf.hodrick_1b([1.0, 2.0], panel[:, 0], [2, 3], 0, 1)
    with pytest.raises(ValueError):
        inf.hodrick_1b([1.0, 1.0, 1.0, 1.0], panel[:, 0], [2, 3, 4, 5], 0, 1)
    flat = np.zeros((30, 1)) + 0.1
    with pytest.raises(ValueError):
        inf.hodrick_1b(np.arange(5.0), flat[:, 0], [2, 3, 4, 5, 6], 0, 2)
    with pytest.raises(ValueError):
        inf.observed_r(panel, [inf.Cell("k", 0, [1.0, 1.0, 1.0, 1.0], np.arange(4) + 2, 0, 1)])
    with pytest.raises(ValueError):
        inf.observed_r(flat, [inf.Cell("k", 0, [1.0, 2.0, 4.0, 9.0], np.arange(4) + 2, 0, 3)])
    with pytest.raises(ValueError):
        inf.observed_r(panel, [inf.Cell("k", 0, [1.0, 2.0], np.array([2, 3]), 0, 1)])
    with pytest.raises(ValueError):
        inf.null_r(panel, [], block=6, resamples=5, seed=1)


# ---- the tracer: one synthetic 28-cell family end to end -----------------------------------------


def _tracer_run():
    panel = _gauss_panel(160, 7, 71)
    x = _ar1(120, 0.94, 72)
    offsets = np.arange(120) + 2
    cells = [
        inf.Cell(f"t{t}_h{h}", t, x, offsets, 0, h)
        for t in range(7)
        for h in (1, 3, 6, 12)
    ]
    r_obs = inf.observed_r(panel, cells)
    null = inf.null_r(panel, cells, block=6, resamples=400, seed=20261118)
    res = inf.stepdown_maxt(r_obs, null["r_star"])
    crit = inf.maxt_critical_value(null["r_star"], 0.05)
    hodrick = [
        inf.hodrick_1b(c.x, panel[:, c.target], c.offsets, c.lag, c.h) for c in cells[:4]
    ]
    nw = [
        inf.newey_west(c.x, inf.forward_sums(panel, c.offsets, c.lag, c.h)[:, c.target], max(c.h, c.d))
        for c in cells[:4]
    ]
    return {
        "r_obs": r_obs.tolist(),
        "result": res,
        "undefined": null["undefined"],
        "crit": crit,
        "hodrick": hodrick,
        "newey_west": nw,
    }


def test_the_tracer_family_runs_end_to_end_deterministically():
    first = _tracer_run()
    second = _tracer_run()
    assert first == second
    res = first["result"]
    assert len(res["adjusted_p"]) == 28 and first["undefined"] == [0] * 28
    for raw, adj in zip(res["raw_p"], res["adjusted_p"]):
        assert 0.0 < raw <= 1.0 and 0.0 < adj <= 1.0
        assert adj >= raw - 1e-15
    assert first["crit"] > 0.0
    for col in first["hodrick"] + first["newey_west"]:
        assert all(math.isfinite(v) for v in (col["beta"], col["se"], col["t"], col["r"]))
        assert col["ci_r"][0] < col["r"] < col["ci_r"][1]
