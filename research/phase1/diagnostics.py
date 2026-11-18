"""Pre-registered diagnostics for gate G2 (plan 02-12; D-18, D-33, D-05, D-30).

One function per pre-registered diagnostic (``research/phase1/preregistered.toml``,
``[diagnostics.*]``). Every function only MEASURES: nothing here adjusts, floors or
replaces a value of the frozen index, and a threshold is a reporting flag (D-05). A
diagnostic that needs a variant of the pipeline (China removed, a counterfactual Japan
definition) runs the real ``liqindex`` code on a deep copy of the parameters or the
observations and never touches the originals (RESEARCH pitfall 13: variants are not
covered by the frozen goldens, so each function has a synthetic-data unit test).

"Print windows" are the 120-month windows ending at the months that carry an official
print (``frame["official"]``): 2014-01 to the last complete month. All numbers are
current vintage (D-13). Pure functions of their arguments except ``legacy_level_check``,
which reads repository text files and never fetches anything. Research tooling, not the
``gli`` service package (K36). The dollar pillar is the "synthetic dollar index" (D8).
"""

from __future__ import annotations

import math
from typing import NamedTuple

import numpy as np
from liqindex import stages

_PILLARS = ("x1", "x2", "x3")


# -- shared pieces ----------------------------------------------------------------------


def _x_array(x) -> np.ndarray:
    arr = x.to_numpy(dtype=float) if hasattr(x, "to_numpy") else np.asarray(x, dtype=float)
    if arr.ndim != 2 or arr.shape[1] != 3:
        raise ValueError("x must have shape (T, 3): the three pillar signals")
    return arr


def _float(value):
    """A plain float, or None for a missing value."""
    value = float(value)
    return None if math.isnan(value) else value


def _floats(values) -> list:
    return [_float(v) for v in np.asarray(values, dtype=float).ravel()]


class PrintStage(NamedTuple):
    """Stage one and stage two on every print window, exactly as the pipeline forms them."""

    periods: list  # "YYYY-MM" of the window ends
    one: stages.StageOne  # z (m, W, 3), med, mad (unscaled), mad_zero
    two: stages.StageTwo  # C (m, W), C_t, medC, madC (unscaled), Z, mad_zero
    mad_scale: float
    clip: float
    weights: list


def print_stage(frame, x, params) -> PrintStage:
    """``stage_one`` and ``stage_two`` on the windows ending at print months.

    ``frame`` is the ``compute_monthly`` frame (its index and its ``official`` flag choose
    the windows); ``x`` holds the three pillar signals aligned with ``frame`` (the frame's
    own ``x1``, ``x2``, ``x3`` columns for the frozen run). The windows are built exactly
    as ``liqindex.pipeline`` builds them: ``normalisation.window`` months ending at t,
    t included, complete for all three signals.
    """
    norm = params["normalisation"]
    window, mad_scale, clip = norm["window"], norm["mad_scale"], norm["clip"]
    arr = _x_array(x)
    if len(arr) != len(frame):
        raise ValueError("x and frame must have the same length")
    n = len(arr) - window + 1
    if n < 1:
        raise ValueError("fewer months than one window")
    windows = np.moveaxis(np.lib.stride_tricks.sliding_window_view(arr, window, axis=0), 2, 1)  # (n, W, 3)
    complete = ~np.isnan(windows).any(axis=(1, 2))
    official = frame["official"].to_numpy(dtype=bool)[window - 1 :]
    select = complete & official
    if not select.any():
        raise ValueError("no print window: no official month has a complete window")
    one = stages.stage_one(windows[select], mad_scale=mad_scale, clip=clip)
    weights = list(params["weights"]["base"])
    two = stages.stage_two(one.z, weights, mad_scale=mad_scale, clip=clip)
    periods = [str(p) for p in frame.index[window - 1 :][select]]
    return PrintStage(periods, one, two, mad_scale, clip, weights)


def _summary(values) -> dict:
    """Mean, minimum and maximum of the finite values of ``values`` per column."""
    arr = np.asarray(values, dtype=float)
    return {
        "mean": [_float(v) for v in np.nanmean(arr, axis=0)],
        "min": [_float(v) for v in np.nanmin(arr, axis=0)],
        "max": [_float(v) for v in np.nanmax(arr, axis=0)],
    }


# -- (c) effective weights --------------------------------------------------------------


def effective_weights(frame, x, params) -> dict:
    """Variance share of each standardised pillar in the composite, per print window.

    For the window ending at each print month, with the in-window clipped z of stage one
    (the window's own median and MAD) and the composite C of stage two,

        EW_i = w_i * cov(z_i, C) / var(C)

    over the 120 in-window values, population moments (ddof 0); the three shares of a
    window sum to 1 because ``C = sum w_i z_i``. A window in which C has zero variance has
    no shares (reported as missing and counted in ``n_degenerate``). Returned: the
    nominal weights, the mean, minimum and maximum of each pillar's share over the print
    months, ``max_abs_sum_error`` (largest ``|sum - 1|`` over the windows with shares) and
    the per-window shares. Reported, never applied (D-05).
    """
    ps = print_stage(frame, x, params)
    z, C = ps.one.z, ps.two.C  # (m, W, 3), (m, W)
    zc = z - z.mean(axis=1, keepdims=True)
    cc = C - C.mean(axis=1, keepdims=True)
    cov = (zc * cc[..., None]).mean(axis=1)  # (m, 3)
    var = (cc**2).mean(axis=1)  # (m,)
    degenerate = var <= 0.0
    weights = np.asarray(ps.weights, dtype=float)
    with np.errstate(divide="ignore", invalid="ignore"):
        ew = weights[None, :] * cov / var[:, None]
    ew[degenerate] = np.nan
    sums = ew.sum(axis=1)
    live = ~degenerate
    summary = _summary(ew[live]) if live.any() else {"mean": [None] * 3, "min": [None] * 3, "max": [None] * 3}
    return {
        "nominal": [float(w) for w in weights],
        "moments": "population (ddof 0) over the in-window values of each print window",
        "n_windows": int(len(ps.periods)),
        "n_degenerate": int(degenerate.sum()),
        **summary,
        "max_abs_sum_error": _float(np.abs(sums[live] - 1.0).max()) if live.any() else None,
        "per_window": {"periods": ps.periods, "ew": [_floats(row) for row in ew]},
    }
