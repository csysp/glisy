"""Statistics engine for brief phase 2 (validation of the headline index against returns).

Research tooling, not the ``gli`` package (K36). Every rule number (block length, number of
resamples, seeds, alphas, grids, horizons) lives in ``research/phase2/protocol.toml`` and reaches
this module through arguments, as in ``research/phase1/g2stats.py``; this module holds no rule
constants of its own except the 95 percent normal quantile used for descriptive intervals.

This module is pinned by SHA-256 in the protocol, so any change after the hash is a recorded
protocol amendment, not an edit (D-10). It cannot read the index, a return file or the network:
an AST test lets it import only the standard-library modules listed in that test, numpy and the
two statsmodels helpers named below. Everything here runs on arrays handed to it.

Conventions (fixed here, used by every later plan):

* ``monthly`` is a float array of shape (T, K); row ``t`` is calendar month ``t`` of the panel and
  column ``k`` is one target's monthly log return.
* A ``Cell`` names one target column (``target``, an integer column number), the predictor values
  ``x`` over its prints (shape N), ``offsets`` (shape N, integer: the row of each print's first
  admissible return month, M+2), ``lag``, ``h`` and ``d`` (0 for the level, otherwise the change
  length). The forward sum of print ``i`` is the sum of rows ``offsets[i] + lag`` to
  ``offsets[i] + lag + h - 1`` of the target column.
* Randomness: one ``random.Random(seed)`` stream per call. Block starts are drawn resample by
  resample and block by block as ``int(rng.random() * n)`` (circular blocks), so published
  numbers do not depend on the numpy release (RESEARCH Pattern 3, ``g2stats.py`` header).

The null test: circular moving-block resampling of the monthly return panel, all targets resampled
with the same block indices (cross-target dependence is kept), the predictor path held fixed. The
resampled returns are therefore independent of the predictor by construction (the null is
imposed) while keeping the within-block serial and cross-target dependence of the returns.
Family correction is the Westfall-Young step-down max-T on cell-wise studentised ``|r|``.
Hodrick (1992) "1B" and Newey-West are descriptive columns next to it; Newey-West is a labelled
comparison column because it over-rejects at these sample sizes (RESEARCH Pattern 3).

Every function raises ``ValueError`` on fewer than three observations or a constant input, as
``g2stats.pearson`` does. A resampled forward-sum vector that is constant has no correlation: it
is reported as ``undefined`` by ``null_r`` (a NaN in ``r_star`` and a count per cell), never
silently dropped, and the functions that need complete resamples refuse a NaN.
"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass

import numpy as np
import statsmodels.api as sm
from statsmodels.stats.multitest import multipletests

Z975 = 1.959963984540054
"""Standard normal 97.5 percent quantile, for the descriptive 95 percent intervals."""

_CONSTANT_RTOL = 1e-12
"""A vector is constant when its range is at most this fraction of its largest magnitude."""


@dataclass(frozen=True, eq=False)
class Cell:
    """One test cell: a predictor path against one target at one lag and horizon."""

    cell_id: str
    target: int
    x: np.ndarray
    offsets: np.ndarray
    lag: int
    h: int
    d: int = 0

    def __post_init__(self) -> None:
        x = np.asarray(self.x, dtype=float).ravel()
        offsets = np.asarray(self.offsets)
        if offsets.ndim != 1 or not np.issubdtype(offsets.dtype, np.integer):
            raise ValueError("Cell: offsets must be a one-dimensional integer array")
        if x.size != offsets.size:
            raise ValueError("Cell: x and offsets must have the same length")
        if int(self.h) < 1 or int(self.lag) < 0 or int(self.d) < 0 or int(self.target) < 0:
            raise ValueError("Cell: h must be at least 1 and lag, d and target not negative")
        object.__setattr__(self, "x", x)
        object.__setattr__(self, "offsets", offsets.astype(np.int64))
        object.__setattr__(self, "lag", int(self.lag))
        object.__setattr__(self, "h", int(self.h))
        object.__setattr__(self, "d", int(self.d))
        object.__setattr__(self, "target", int(self.target))


# ---- helpers -----------------------------------------------------------------------------


def _panel(monthly) -> np.ndarray:
    arr = np.asarray(monthly, dtype=float)
    if arr.ndim != 2:
        raise ValueError("monthly must be two-dimensional (months by targets)")
    if not np.all(np.isfinite(arr)):
        raise ValueError("monthly must be finite")
    return arr


def _is_constant(values: np.ndarray) -> bool:
    top = float(np.max(np.abs(values)))
    return float(np.ptp(values)) <= _CONSTANT_RTOL * top


def _vector(values, name: str) -> np.ndarray:
    arr = np.asarray(values, dtype=float).ravel()
    if arr.size < 3:
        raise ValueError(f"{name}: need at least three observations")
    if not np.all(np.isfinite(arr)):
        raise ValueError(f"{name}: values must be finite")
    return arr


def _pearson(x, y) -> float:
    a = _vector(x, "pearson")
    b = _vector(y, "pearson")
    if a.size != b.size:
        raise ValueError("pearson: series must have the same length")
    if _is_constant(a) or _is_constant(b):
        raise ValueError("pearson: a series has zero variance")
    da = a - a.mean()
    db = b - b.mean()
    return float(da @ db) / math.sqrt(float(da @ da) * float(db @ db))


def _window_start(offsets, lag: int, h: int, n_months: int) -> np.ndarray:
    if int(h) < 1 or int(lag) < 0:
        raise ValueError("h must be at least 1 and lag not negative")
    start = np.asarray(offsets, dtype=np.int64) + int(lag)
    if start.size and (int(start.min()) < 0 or int((start + int(h)).max()) > n_months):
        raise ValueError("a forward-sum window lies outside the panel")
    return start


def _cell_parts(monthly: np.ndarray, cell: Cell):
    if cell.target >= monthly.shape[1]:
        raise ValueError(f"cell {cell.cell_id}: target column {cell.target} is not in the panel")
    x = _vector(cell.x, f"cell {cell.cell_id} predictor")
    if _is_constant(x):
        raise ValueError(f"cell {cell.cell_id}: the predictor is constant")
    start = _window_start(cell.offsets, cell.lag, cell.h, monthly.shape[0])
    xc = x - x.mean()
    return start, xc, float(xc @ xc)


def _cumulative(panel: np.ndarray) -> np.ndarray:
    return np.vstack([np.zeros((1, panel.shape[1])), np.cumsum(panel, axis=0)])


def _row_correlations(xc: np.ndarray, sxx: float, fs: np.ndarray) -> np.ndarray:
    """Pearson r of the fixed (demeaned) predictor with each row of ``fs``; NaN if a row is constant."""
    top = np.max(np.abs(fs), axis=1)
    constant = np.ptp(fs, axis=1) <= _CONSTANT_RTOL * top
    fc = fs - fs.mean(axis=1, keepdims=True)
    syy = np.einsum("ij,ij->i", fc, fc)
    with np.errstate(divide="ignore", invalid="ignore"):
        r = (fc @ xc) / np.sqrt(sxx * syy)
    r[constant] = np.nan
    return r


# ---- forward sums and resampling ----------------------------------------------------------


def forward_sums(monthly, offsets, lag: int, h: int) -> np.ndarray:
    """Forward cumulative sums, shape (N, K): rows ``offsets + lag`` to ``offsets + lag + h - 1``."""
    panel = _panel(monthly)
    start = _window_start(offsets, lag, h, panel.shape[0])
    cum = _cumulative(panel)
    return cum[start + int(h)] - cum[start]


def block_starts(n: int, block: int, resamples: int, rng: random.Random) -> np.ndarray:
    """Circular block start indices, shape (resamples, ceil(n / block)), values in 0..n-1.

    One stdlib draw per block, resample after resample: ``int(rng.random() * n)``.
    """
    if int(n) < 1 or int(block) < 1 or int(resamples) < 1:
        raise ValueError("n, block and resamples must be at least 1")
    n_blocks = -(-int(n) // int(block))
    return np.array(
        [[int(rng.random() * int(n)) for _ in range(n_blocks)] for _ in range(int(resamples))],
        dtype=np.int64,
    )


def resample_index(n: int, block: int, starts) -> np.ndarray:
    """Row indices of the resampled panel: blocks wrap circularly, each row has length ``n``."""
    st = np.asarray(starts, dtype=np.int64)
    if st.ndim == 1:
        return resample_index(n, block, st[None, :])[0]
    if int(n) < 1 or int(block) < 1:
        raise ValueError("n and block must be at least 1")
    if st.shape[1] != -(-int(n) // int(block)):
        raise ValueError("starts must have ceil(n / block) columns")
    idx = (st[:, :, None] + np.arange(int(block))[None, None, :]) % int(n)
    return idx.reshape(st.shape[0], -1)[:, : int(n)]


def observed_r(monthly, cells) -> np.ndarray:
    """Pearson r of each cell's predictor with its forward sums, shape (cells,)."""
    panel = _panel(monthly)
    cum = _cumulative(panel)
    out = []
    for cell in cells:
        start, _, _ = _cell_parts(panel, cell)
        fs = cum[start + cell.h, cell.target] - cum[start, cell.target]
        out.append(_pearson(cell.x, fs))
    if not out:
        raise ValueError("observed_r: no cells")
    return np.array(out, dtype=float)


def null_r(monthly, cells, *, block: int, resamples: int, seed: int, chunk: int = 1000) -> dict:
    """Null-imposed resampled correlations of every cell.

    All block starts are drawn first from one ``random.Random(seed)``; the work is then done in
    chunks of ``chunk`` resamples through cumulative sums of the resampled panel, so peak memory
    stays near ``chunk * T * K`` floats (a few tens of megabytes) plus the (resamples, cells)
    result. Every target uses the same block indices; the predictor is never resampled.

    Returns ``{"r_star": (resamples, cells) array, "undefined": [count per cell], "block",
    "resamples", "seed"}``. A resample whose forward sums are constant has no correlation: its
    entry is NaN and it is counted in ``undefined``.
    """
    panel = _panel(monthly)
    cell_list = list(cells)
    if not cell_list:
        raise ValueError("null_r: no cells")
    if int(chunk) < 1:
        raise ValueError("chunk must be at least 1")
    n_months, n_targets = panel.shape
    prepared = [(cell, *_cell_parts(panel, cell)) for cell in cell_list]
    starts = block_starts(n_months, int(block), int(resamples), random.Random(int(seed)))
    total = starts.shape[0]
    r_star = np.empty((total, len(cell_list)))
    for a in range(0, total, int(chunk)):
        idx = resample_index(n_months, int(block), starts[a : a + int(chunk)])
        size = idx.shape[0]
        cum = np.zeros((size, n_months + 1, n_targets))
        np.cumsum(panel[idx], axis=1, out=cum[:, 1:, :])
        for j, (cell, start, xc, sxx) in enumerate(prepared):
            fs = cum[:, start + cell.h, cell.target] - cum[:, start, cell.target]
            r_star[a : a + size, j] = _row_correlations(xc, sxx, fs)
    return {
        "r_star": r_star,
        "undefined": [int(v) for v in np.isnan(r_star).sum(axis=0)],
        "block": int(block),
        "resamples": int(resamples),
        "seed": int(seed),
    }


def null_forward_sums(monthly, cell: Cell, *, block: int, resamples: int, seed: int) -> np.ndarray:
    """The (resamples, N) resampled forward sums of one cell, from the same stream as ``null_r``."""
    panel = _panel(monthly)
    start, _, _ = _cell_parts(panel, cell)
    n_months = panel.shape[0]
    starts = block_starts(n_months, int(block), int(resamples), random.Random(int(seed)))
    out = np.empty((starts.shape[0], start.size))
    column = panel[:, cell.target]
    for a in range(0, starts.shape[0], 1000):
        idx = resample_index(n_months, int(block), starts[a : a + 1000])
        cum = np.zeros((idx.shape[0], n_months + 1))
        np.cumsum(column[idx], axis=1, out=cum[:, 1:])
        out[a : a + idx.shape[0]] = cum[:, start + cell.h] - cum[:, start]
    return out


# ---- family correction ---------------------------------------------------------------------


def _check_null(r_obs, r_star):
    obs = np.asarray(r_obs, dtype=float).ravel()
    star = np.asarray(r_star, dtype=float)
    if star.ndim == 1:
        star = star[:, None]
    if star.ndim != 2 or star.shape[1] != obs.size:
        raise ValueError("r_star must have one column per observed correlation")
    if star.shape[0] < 2:
        raise ValueError("at least two resamples are needed")
    if not np.all(np.isfinite(obs)):
        raise ValueError("observed correlations must be finite")
    if not np.all(np.isfinite(star)):
        raise ValueError("r_star holds an undefined (NaN) resample; refuse to correct around it")
    return obs, star


def _null_sd(star: np.ndarray) -> np.ndarray:
    sd = star.std(axis=0, ddof=1)
    if np.any(sd <= 0.0):
        raise ValueError("a cell has zero resampling standard deviation")
    return sd


def stepdown_maxt(r_obs, r_star) -> dict:
    """Westfall-Young step-down max-T adjusted p-values for a family of cells.

    ``z = |r| / sd`` with ``sd`` the cell's resampling standard deviation (ddof 1). Cells are
    ordered by ``z_obs`` descending (ties by position); for position ``j`` the raw step-down
    p-value is ``(1 + #{b : max over the cells at positions j.. of z*_b >= z_(j)}) / (B + 1)`` and
    the adjusted p-value is the running maximum over positions. ``raw_p`` is the cell's own
    two-sided resampling p-value, so a one-cell family has ``adjusted_p == raw_p``.
    """
    obs, star = _check_null(r_obs, r_star)
    total, cells = star.shape
    sd = _null_sd(star)
    z_obs = np.abs(obs) / sd
    order = np.argsort(-z_obs, kind="stable")
    ordered_obs = z_obs[order]
    counts = np.zeros(cells, dtype=np.int64)
    raw_counts = np.zeros(cells, dtype=np.int64)
    for a in range(0, total, 2000):
        z_star = np.abs(star[a : a + 2000]) / sd
        raw_counts += (z_star >= z_obs).sum(axis=0)
        tail_max = np.maximum.accumulate(z_star[:, order][:, ::-1], axis=1)[:, ::-1]
        counts += (tail_max >= ordered_obs).sum(axis=0)
    step_p = (1 + counts) / (total + 1)
    adjusted_ordered = np.maximum.accumulate(step_p)
    adjusted = np.empty(cells)
    adjusted[order] = adjusted_ordered
    return {
        "raw_p": [float(v) for v in (1 + raw_counts) / (total + 1)],
        "adjusted_p": [float(v) for v in adjusted],
        "sd": [float(v) for v in sd],
        "z_obs": [float(v) for v in z_obs],
    }


def maxt_critical_value(r_star, alpha: float) -> float:
    """Family critical value in null standard deviations.

    The ``k``-th smallest of the B per-resample maxima of ``|r*| / sd`` over the cells, with
    ``k = B + 1 - floor(alpha * (B + 1)) = ceil((1 - alpha) * (B + 1))``, capped at ``B`` (so a
    family whose resolution ``alpha * (B + 1)`` is below one can never reject). A first-ranked
    cell has adjusted p at most ``alpha`` exactly when its ``z_obs`` exceeds this value.
    """
    if not 0.0 < float(alpha) < 1.0:
        raise ValueError("alpha must lie strictly between 0 and 1")
    star = np.asarray(r_star, dtype=float)
    if star.ndim == 1:
        star = star[:, None]
    if star.ndim != 2 or star.shape[0] < 2:
        raise ValueError("r_star must be (resamples, cells) with at least two resamples")
    if not np.all(np.isfinite(star)):
        raise ValueError("r_star holds an undefined (NaN) resample")
    total = star.shape[0]
    maxima = np.sort((np.abs(star) / _null_sd(star)).max(axis=1))
    allowed = math.floor(float(alpha) * (total + 1) + 1e-9)
    k = min(max(total + 1 - allowed, 1), total)
    return float(maxima[k - 1])


def one_sided_p(r_obs, r_star, sign) -> list:
    """``(1 + #{sign * r* >= sign * r_obs}) / (B + 1)`` per cell; ``sign`` is +1 or -1 (scalar or per cell)."""
    obs = np.asarray(r_obs, dtype=float).ravel()
    star = np.asarray(r_star, dtype=float)
    if star.ndim == 1:
        star = star[:, None]
    if star.ndim != 2 or star.shape[1] != obs.size:
        raise ValueError("r_star must have one column per observed correlation")
    if not np.all(np.isfinite(star)) or not np.all(np.isfinite(obs)):
        raise ValueError("one_sided_p: values must be finite")
    sgn = np.broadcast_to(np.asarray(sign, dtype=float), obs.shape)
    if not np.all(np.abs(sgn) == 1.0):
        raise ValueError("sign must be +1 or -1")
    counts = (sgn * star >= sgn * obs).sum(axis=0)
    return [float(v) for v in (1 + counts) / (star.shape[0] + 1)]


def _adjust(p, method: str) -> list:
    arr = np.asarray(p, dtype=float).ravel()
    if arr.size == 0 or not np.all((arr >= 0.0) & (arr <= 1.0)):
        raise ValueError("p-values must be a non-empty list inside [0, 1]")
    return [float(v) for v in multipletests(arr, alpha=0.05, method=method)[1]]


def holm(p) -> list:
    """Holm step-down adjusted p-values (statsmodels ``multipletests``)."""
    return _adjust(p, "holm")


def bh_q(p) -> list:
    """Benjamini-Hochberg q-values (statsmodels ``fdr_bh``); a descriptive screen only."""
    return _adjust(p, "fdr_bh")


# ---- descriptive interval columns ------------------------------------------------------------


def hodrick_1b(x, monthly_col, offsets, lag: int, h: int) -> dict:
    """Hodrick (1992) "1B" slope, standard error, t, 95 percent intervals and r.

    ``beta`` is the OLS slope of the forward sums on ``x``. With ``xc`` the demeaned predictor,
    ``u_s`` the demeaned monthly return over the months covered by any print's window and
    ``z_s`` the sum of ``xc`` over the prints whose window contains month ``s``::

        se = sqrt(sum_s (z_s * u_s) ** 2) / sum_i xc_i ** 2,    t = beta / se

    ``r`` and ``ci_r`` are ``beta`` and ``ci_beta`` times ``sd(x) / sd(forward sums)``.
    """
    xv = _vector(x, "hodrick_1b")
    col = np.asarray(monthly_col, dtype=float).ravel()
    if not np.all(np.isfinite(col)):
        raise ValueError("hodrick_1b: returns must be finite")
    off = np.asarray(offsets)
    if off.ndim != 1 or off.size != xv.size:
        raise ValueError("hodrick_1b: offsets must match x in length")
    start = _window_start(off, lag, h, col.size)
    if _is_constant(xv):
        raise ValueError("hodrick_1b: the predictor is constant")
    cum = np.concatenate([[0.0], np.cumsum(col)])
    fs = cum[start + int(h)] - cum[start]
    if _is_constant(fs):
        raise ValueError("hodrick_1b: the forward sums are constant")
    xc = xv - xv.mean()
    sxx = float(xc @ xc)
    beta = float(xc @ (fs - fs.mean())) / sxx
    diff_z = np.zeros(col.size + 1)
    diff_n = np.zeros(col.size + 1, dtype=np.int64)
    np.add.at(diff_z, start, xc)
    np.add.at(diff_z, start + int(h), -xc)
    np.add.at(diff_n, start, 1)
    np.add.at(diff_n, start + int(h), -1)
    z = np.cumsum(diff_z)[:-1]
    covered = np.cumsum(diff_n)[:-1] > 0
    u = np.where(covered, col - col[covered].mean(), 0.0)
    se = math.sqrt(float(np.sum((z * u) ** 2))) / sxx
    if se <= 0.0:
        raise ValueError("hodrick_1b: zero standard error")
    scale = float(xv.std(ddof=1) / fs.std(ddof=1))
    ci_beta = [beta - Z975 * se, beta + Z975 * se]
    return {
        "beta": beta,
        "se": se,
        "t": beta / se,
        "ci_beta": ci_beta,
        "r": beta * scale,
        "ci_r": [v * scale for v in ci_beta],
    }


def newey_west(x, y, maxlags: int) -> dict:
    """Newey-West comparison column: OLS slope of ``y`` on ``x`` with a Bartlett HAC covariance.

    statsmodels ``OLS(...).fit(cov_type="HAC", cov_kwds={"maxlags": L, "kernel": "bartlett",
    "use_correction": True})``; normal-based 95 percent interval. ``ci_r`` is the slope interval
    rescaled by ``sd(x) / sd(y)``. Known to over-reject at these sample sizes: shown for comparison.
    """
    xv = _vector(x, "newey_west")
    yv = _vector(y, "newey_west")
    if xv.size != yv.size:
        raise ValueError("newey_west: series must have the same length")
    if _is_constant(xv) or _is_constant(yv):
        raise ValueError("newey_west: a series has zero variance")
    lags = int(maxlags)
    if lags < 0 or lags >= xv.size:
        raise ValueError("newey_west: maxlags must be inside 0..N-1")
    fit = sm.OLS(yv, sm.add_constant(xv)).fit(
        cov_type="HAC", cov_kwds={"maxlags": lags, "kernel": "bartlett", "use_correction": True}
    )
    beta = float(fit.params[1])
    se = float(fit.bse[1])
    scale = float(xv.std(ddof=1) / yv.std(ddof=1))
    ci_beta = [beta - Z975 * se, beta + Z975 * se]
    return {
        "beta": beta,
        "se": se,
        "t": float(fit.tvalues[1]),
        "ci_beta": ci_beta,
        "r": beta * scale,
        "ci_r": [v * scale for v in ci_beta],
        "maxlags": lags,
    }


def spearman(x, y) -> float:
    """Spearman rank correlation: Pearson on mid-ranks (a robustness column, never a decision statistic)."""
    return _pearson(_mid_ranks(_vector(x, "spearman")), _mid_ranks(_vector(y, "spearman")))


def _mid_ranks(values: np.ndarray) -> np.ndarray:
    _, inverse, counts = np.unique(values, return_inverse=True, return_counts=True)
    upper = np.cumsum(counts)
    return (upper - (counts - 1) / 2.0)[inverse]
