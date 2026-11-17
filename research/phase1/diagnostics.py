"""Pre-registered diagnostics of gate G2, one function per diagnostic (plan 02-12; D-18, D-30, D-33).

Research tooling for brief phase 1, not the gli service package (K36). Every function here
measures and reports; nothing is applied to the index and no threshold acts as a floor or
an adjustment (D-05). Definitions and thresholds are the ``[diagnostics.*]`` tables of
``research/phase1/preregistered.toml``; the functions take a threshold or a month list as an
argument and the notebook reads it from that file.

Window-based diagnostics (``mad_floor``, ``clip_share``, ``effective_weights``,
``robust_plain_ratio``) rebuild the windows of the pipeline from the pillar signals ``x``
(a ``(T, 3)`` array or a frame with columns ``x1, x2, x3`` on the monthly index) and run the
pipeline's own ``stages.stage_one`` and ``stages.stage_two`` on them, so they measure the
standardisation the index uses and not a copy of it. A ``frame`` with an ``official``
column (``liqindex.pipeline.compute_monthly`` output) restricts them to the print months;
``frame=None`` uses every complete window. Variants of the pipeline that these diagnostics
run (the headline without China, the Japan M2 counterfactual) are not covered by the frozen
goldens, so each function is unit-tested on synthetic data (RESEARCH pitfall 13).

Every number is at current vintage (D-13). The dollar pillar is the "synthetic dollar index"
(D8).
"""

from __future__ import annotations

import math

import numpy as np

from liqindex import stages

# -- shared helpers ---------------------------------------------------------------


def _as_array(x) -> np.ndarray:
    arr = x.to_numpy(dtype=float) if hasattr(x, "to_numpy") else np.asarray(x, dtype=float)
    if arr.ndim != 2 or arr.shape[1] != 3:
        raise ValueError("pillar signals must have shape (T, 3)")
    return arr


def _labels(frame, x, total: int) -> list[str]:
    for source in (x, frame):
        index = getattr(source, "index", None)
        if index is not None and len(index) == total:
            return [str(p) for p in index]
    return [str(i) for i in range(total)]


def print_windows(frame, x, params):
    """``(windows, ends, labels)``: the complete windows of the pipeline that end at print months.

    ``windows`` has shape (n, W, 3); ``ends`` are the row positions of the window ends in
    ``x``; ``labels`` the month text of each end. A window with a missing value is not used
    (never shortened); with a ``frame`` that has an ``official`` column only official months
    count.
    """
    arr = _as_array(x)
    window = params["normalisation"]["window"]
    total = arr.shape[0]
    count = total - window + 1
    if count < 1:
        return np.empty((0, window, 3)), np.empty(0, dtype=int), []
    views = np.moveaxis(np.lib.stride_tricks.sliding_window_view(arr, window, axis=0), 2, 1)
    ends = np.arange(window - 1, total)
    keep = ~np.isnan(views).any(axis=(1, 2))
    if frame is not None and "official" in getattr(frame, "columns", ()):
        official = frame["official"].to_numpy(dtype=bool)
        if len(official) != total:
            raise ValueError("frame and x have different lengths")
        keep &= official[ends]
    labels = _labels(frame, x, total)
    return views[keep], ends[keep], [labels[i] for i in ends[keep]]


def _stage_arrays(windows, params):
    norm = params["normalisation"]
    first = stages.stage_one(windows, mad_scale=norm["mad_scale"], clip=norm["clip"])
    second = stages.stage_two(first.z, params["weights"]["base"], mad_scale=norm["mad_scale"], clip=norm["clip"])
    return first, second


def _nan_to_none(value):
    return None if value is None or (isinstance(value, float) and math.isnan(value)) else value


# -- (c) effective weights --------------------------------------------------------


def effective_weights(frame, x, params) -> dict:
    """Variance share of each standardised pillar in the composite, per print window.

    For the window ending at each print month, ``EW_i = w_i * cov(z_i, C) / var(C)`` over
    the ``normalisation.window`` in-window values of the clipped stage-one ``z_i`` and the
    composite ``C = sum w_i z_i`` that ``stages.stage_one`` and ``stages.stage_two`` produce
    on that window. Population moments (ddof 0), so the three shares of a window sum to 1
    up to rounding. A window whose composite has zero variance has no shares and is counted
    in ``undefined``. ``frame`` restricts to print months (see ``print_windows``); ``x`` is
    the (T, 3) pillar signals. Returns the nominal weights, the mean, minimum and maximum of
    each pillar's share over the windows, the largest ``|sum - 1|`` and the share of each
    window by month.
    """
    windows, _ends, labels = print_windows(frame, x, params)
    weights = [float(w) for w in params["weights"]["base"]]
    out = {
        "nominal": weights,
        "moments": "population (ddof 0)",
        "n_windows": int(len(labels)),
        "undefined": 0,
        "mean": [None] * 3,
        "min": [None] * 3,
        "max": [None] * 3,
        "max_abs_sum_minus_one": None,
        "by_month": {},
    }
    if not len(labels):
        return out
    first, second = _stage_arrays(windows, params)
    z, composite = first.z, second.C
    zc = z - z.mean(axis=1, keepdims=True)
    cc = composite - composite.mean(axis=1, keepdims=True)
    cov = (zc * cc[..., None]).mean(axis=1)
    var = (cc**2).mean(axis=1)
    defined = var > 0
    shares = np.full(cov.shape, np.nan)
    shares[defined] = np.asarray(weights)[None, :] * cov[defined] / var[defined, None]
    out["undefined"] = int((~defined).sum())
    if defined.any():
        kept = shares[defined]
        out["mean"] = [float(v) for v in kept.mean(axis=0)]
        out["min"] = [float(v) for v in kept.min(axis=0)]
        out["max"] = [float(v) for v in kept.max(axis=0)]
        out["max_abs_sum_minus_one"] = float(np.abs(kept.sum(axis=1) - 1.0).max())
    out["by_month"] = {
        label: [_nan_to_none(float(v)) for v in row] for label, row in zip(labels, shares, strict=True)
    }
    return out
