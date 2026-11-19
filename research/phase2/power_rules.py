"""Power, labelling, evidence-bar and wording rules for brief phase 2 (validation).

Research tooling, not the ``gli`` package (K36). Every rule number (alphas, grids, target power,
critical values) and every piece of text (the standing disclaimer sentence, the wording template,
the target labels) reaches this module through arguments from ``research/phase2/protocol.toml`` and
``research/phase2/disclaimer.toml``; the standing sentence is never typed here (the single-constant
rule, D-17). This module is pinned by SHA-256 in the protocol, so a change after the hash is a
recorded protocol amendment (D-10). It cannot read data or the network: it works on arrays and
dicts handed to it, and an AST test limits its imports.

Rules fixed here (D-05, D-09, D-16):

* Minimum detectable correlation: the smallest grid value of a true correlation ``rho`` whose
  size-corrected power reaches the target, where the alternative mixes the standardised predictor
  into the standardised resampled null forward sum of the cell,
  ``y*(rho) = rho z(x) + sqrt(1 - rho^2) z(f*)``.
* Labels: a non-significant cell is ``not determined`` unless its whole 95 percent interval lies
  strictly inside plus or minus its minimum detectable correlation. The phrase held in
  ``BANNED_PHRASE`` is never produced.
* Evidence bar: primary family only. Survivors are the in-sample cells at the family level; a
  survivor passes when its out-of-sample r keeps the sign and its one-sided out-of-sample p is at
  most ``oos_alpha`` divided by the number of survivors (the first Holm step applied to every
  survivor, the conservative reading; a survivor can only pass at that bound).
* Wording: the standing sentence, byte for byte, unless the bar is met.
"""

from __future__ import annotations

import math

import numpy as np

BANNED_PHRASE = "no relationship"
LABEL_SIGNIFICANT = "significant at the family level"
LABEL_NOT_DETERMINED = "not determined"
LABEL_EXCLUDED = "effects at or above the minimum detectable correlation excluded"

PRIMARY_FAMILY = "P"

_CONSTANT_RTOL = 1e-12


def n_eff(acf, h: int) -> float:
    """Effective-sample-size ratio ``N_eff / N`` of overlapping ``h``-month sums.

    ``1 / (1 + 2 * sum_{k=1}^{h-1} acf_k * (1 - k / h))`` with ``acf`` the autocorrelations at lags
    1 to h-1 (extra entries are ignored). Equal to 1 for ``h = 1``.
    """
    horizon = int(h)
    if horizon < 1:
        raise ValueError("n_eff: h must be at least 1")
    values = [float(v) for v in acf]
    if len(values) < horizon - 1:
        raise ValueError("n_eff: acf must hold the autocorrelations at lags 1 to h-1")
    denominator = 1.0 + 2.0 * sum(values[k - 1] * (1.0 - k / horizon) for k in range(1, horizon))
    if denominator <= 0.0:
        raise ValueError("n_eff: the autocorrelations give a non-positive variance factor")
    return 1.0 / denominator


def _correlations_with(x: np.ndarray, f_star: np.ndarray) -> np.ndarray:
    xc = x - x.mean()
    fc = f_star - f_star.mean(axis=1, keepdims=True)
    return (fc @ xc) / np.sqrt((xc @ xc) * np.einsum("ij,ij->i", fc, fc))


def _check_cell(x, f_star):
    xv = np.asarray(x, dtype=float).ravel()
    fs = np.asarray(f_star, dtype=float)
    if xv.size < 3:
        raise ValueError("need at least three observations")
    if fs.ndim != 2 or fs.shape[1] != xv.size or fs.shape[0] < 2:
        raise ValueError("f_star must be (resamples, N) with N equal to the length of x")
    if not (np.all(np.isfinite(xv)) and np.all(np.isfinite(fs))):
        raise ValueError("values must be finite")
    if float(np.ptp(xv)) <= _CONSTANT_RTOL * float(np.max(np.abs(xv))):
        raise ValueError("the predictor is constant")
    spread = np.ptp(fs, axis=1)
    if np.any(spread <= _CONSTANT_RTOL * np.max(np.abs(fs), axis=1)):
        raise ValueError("a resampled forward-sum vector is constant")
    return xv, fs


def null_r_sd(x, f_star) -> float:
    """Standard deviation (ddof 1) over resamples of the correlation of ``x`` with each row of ``f_star``."""
    xv, fs = _check_cell(x, f_star)
    return float(np.std(_correlations_with(xv, fs), ddof=1))


def power_curve(x, f_star, s0: float, crit: float, grid) -> list:
    """Power at each true correlation in ``grid``.

    The share of resamples ``b`` with ``|corr(x, y*_b(rho))| / s0 >= crit``, where
    ``y*_b(rho) = rho * z(x) + sqrt(1 - rho^2) * z(f*_b)`` and ``z`` standardises over the cell's
    prints. ``s0`` is the cell's null standard deviation of r and ``crit`` the critical value in
    null standard deviations (the family's max-T value or the cell's own 95th percentile).
    """
    xv, fs = _check_cell(x, f_star)
    if not float(s0) > 0.0:
        raise ValueError("s0 must be positive")
    if float(crit) < 0.0:
        raise ValueError("crit must not be negative")
    rhos = [float(g) for g in grid]
    if any(not 0.0 <= g <= 1.0 for g in rhos):
        raise ValueError("grid values must lie in [0, 1]")
    n = xv.size
    zx = (xv - xv.mean()) / xv.std()
    fc = fs - fs.mean(axis=1, keepdims=True)
    zf = fc / fc.std(axis=1, keepdims=True)
    out = []
    for rho in rhos:
        y = rho * zx + math.sqrt(1.0 - rho * rho) * zf
        yc = y - y.mean(axis=1, keepdims=True)
        corr = (y @ zx / n) / np.sqrt(np.mean(yc * yc, axis=1))
        out.append(float(np.mean(np.abs(corr) / float(s0) >= float(crit))))
    return out


def mdc(x, f_star, s0: float, crit: float, *, grid, target_power: float):
    """Smallest grid value whose power reaches ``target_power``, or ``None`` when none does."""
    rhos = [float(g) for g in grid]
    for rho, power in zip(rhos, power_curve(x, f_star, s0, crit, rhos)):
        if power >= float(target_power):
            return rho
    return None


def label_cell(adjusted_p: float, alpha: float, ci_r, mdc) -> str:
    """The pre-registered label of one cell (D-09).

    Significant when ``adjusted_p <= alpha``; otherwise ``effects ... excluded`` only when the
    minimum detectable correlation exists and the whole interval lies strictly inside
    ``(-mdc, mdc)``; otherwise ``not determined``.
    """
    interval = [float(v) for v in ci_r]
    if len(interval) != 2 or interval[0] > interval[1]:
        raise ValueError("ci_r must be an ordered pair (lower, upper)")
    if float(adjusted_p) <= float(alpha):
        return LABEL_SIGNIFICANT
    if mdc is not None and interval[0] > -float(mdc) and interval[1] < float(mdc):
        return LABEL_EXCLUDED
    return LABEL_NOT_DETERMINED


_CELL_KEYS = ("cell_id", "family", "target", "h", "lag", "predictor", "r", "adjusted_p")


def _check_cells(cells, *, out_of_sample: bool) -> list:
    out = []
    required = _CELL_KEYS + (("one_sided_p",) if out_of_sample else ())
    for cell in cells:
        missing = [k for k in required if k not in cell]
        if missing:
            raise ValueError(f"cell {cell.get('cell_id', '?')}: missing {', '.join(missing)}")
        if cell["family"] != PRIMARY_FAMILY:
            raise ValueError(
                f"cell {cell['cell_id']}: family {cell['family']!r}; the evidence bar uses the primary family only (D-16)"
            )
        out.append(cell)
    return out


def _sign(value: float) -> int:
    return (value > 0.0) - (value < 0.0)


def evidence_bar(is_cells, oos_cells, *, family: str = PRIMARY_FAMILY, family_alpha: float, oos_alpha: float) -> dict:
    """The D-05 evidence bar on the primary family (D-16).

    ``is_cells`` and ``oos_cells`` are dicts with ``cell_id, family, target, h, lag, predictor, r,
    adjusted_p``; out-of-sample cells also hold ``one_sided_p`` (resampling p in the direction of
    the in-sample sign). Survivors are the in-sample cells with ``adjusted_p <= family_alpha``. A
    survivor passes when its out-of-sample r has the same non-zero sign and its ``one_sided_p`` is at
    most ``oos_alpha / number of survivors``. Met when at least one survivor passes. Returns
    ``{"family", "survivors" (cell ids), "kept_sign" ({id: bool}), "oos_p" ({id: p}), "threshold"
    (or None without survivors), "passing" (dicts with cell_id, target, h, lag, predictor, r,
    oos_r, oos_p), "met"}``.
    """
    if family != PRIMARY_FAMILY:
        raise ValueError(f"the evidence bar applies to the primary family {PRIMARY_FAMILY!r} only, not {family!r} (D-16)")
    in_sample = _check_cells(is_cells, out_of_sample=False)
    out_sample = _check_cells(oos_cells, out_of_sample=True)
    by_id = {}
    for cell in out_sample:
        if cell["cell_id"] in by_id:
            raise ValueError(f"duplicate out-of-sample cell {cell['cell_id']}")
        by_id[cell["cell_id"]] = cell
    survivors = [c for c in in_sample if float(c["adjusted_p"]) <= float(family_alpha)]
    threshold = float(oos_alpha) / len(survivors) if survivors else None
    kept_sign: dict = {}
    oos_p: dict = {}
    passing = []
    for cell in survivors:
        cid = cell["cell_id"]
        other = by_id.get(cid)
        if other is None:
            raise ValueError(f"survivor {cid} has no out-of-sample cell")
        kept = _sign(float(other["r"])) != 0 and _sign(float(other["r"])) == _sign(float(cell["r"]))
        kept_sign[cid] = bool(kept)
        oos_p[cid] = float(other["one_sided_p"])
        if kept and oos_p[cid] <= threshold:
            passing.append(
                {
                    "cell_id": cid,
                    "target": cell["target"],
                    "h": cell["h"],
                    "lag": cell["lag"],
                    "predictor": cell["predictor"],
                    "r": float(cell["r"]),
                    "oos_r": float(other["r"]),
                    "oos_p": oos_p[cid],
                }
            )
    return {
        "family": PRIMARY_FAMILY,
        "survivors": [c["cell_id"] for c in survivors],
        "kept_sign": kept_sign,
        "oos_p": oos_p,
        "threshold": threshold,
        "passing": passing,
        "met": bool(passing),
    }


def proposed_wording(bar: dict, *, standing: str, template: str, target_labels: dict) -> str:
    """The proposed disclaimer wording (D-05, D-17).

    Returns ``standing`` unchanged, byte for byte, when ``bar["met"]`` is false. When met, fills
    ``template`` for each passing cell (``direction`` is ``higher`` for a positive in-sample r and
    ``lower`` for a negative one; ``horizon`` in months; ``target_label`` from ``target_labels``; also
    available: ``target``, ``lag``, ``predictor``) and joins them with ``"; "``. Never produces
    ``BANNED_PHRASE``.
    """
    if not bar.get("met"):
        return standing
    passing = bar.get("passing") or []
    if not passing:
        raise ValueError("the bar is met but no passing cell is listed")
    parts = []
    for cell in passing:
        if cell["target"] not in target_labels:
            raise ValueError(f"no label for target {cell['target']!r}")
        parts.append(
            template.format(
                direction="higher" if float(cell["r"]) > 0.0 else "lower",
                horizon=int(cell["h"]),
                target_label=target_labels[cell["target"]],
                target=cell["target"],
                lag=int(cell["lag"]),
                predictor=cell["predictor"],
            )
        )
    text = "; ".join(parts)
    if BANNED_PHRASE in text.lower():
        raise ValueError(f"the wording would contain the banned phrase {BANNED_PHRASE!r}")
    return text
