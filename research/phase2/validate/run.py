"""The family runner and the evidence-bar runner (brief phase 2, D-04, D-05, D-09, D-13, D-16).

Research tooling, not the ``gli`` package (K36). Written after the protocol hash and the data freeze
(D-10). Every number comes from the protocol (block, resamples, seeds, alphas, grid, target power) or
from the data; none is typed here. The statistics come from the pinned engine (``inference``,
``power_rules``); this module only wires them to the cells built by ``validate.panel``.

``run_family(panel, family, split)``
    Observed Pearson r of every cell, the null-imposed circular moving-block resampling of the split's
    return span (the same draws for every family of a split, one fresh stream per call), the
    Westfall-Young step-down max-T adjusted p, Holm and Benjamini-Hochberg on the raw resampling p, the
    family's critical value and survivors, Hodrick 1B and Newey-West columns (maxlags ``max(h, d)``),
    the slope per +10 index points and R squared, Spearman for Bitcoin cells, and, with ``power`` true,
    the minimum detectable correlation at the family-level critical value and at the cell's own
    single-cell critical value, then the pre-registered label.

``run_evidence_bar(panel)``
    Family P only. In-sample purged survivors, one-sided out-of-sample resampling p in the in-sample
    sign direction (resampling the out-of-sample months only), then ``power_rules.evidence_bar``.

The power draws depend only on the span length, the block, the number of power resamples and the power
seed, so they are drawn once per call (with ``inference.block_starts`` and ``inference.resample_index``,
the same stream ``inference.null_forward_sums`` uses) and shared by every cell; the numbers equal those
of ``inference.null_forward_sums`` cell by cell (tested).
"""

from __future__ import annotations

import random

import inference
import numpy as np
import power_rules
from validate import panel as vp

SLOPE_UNIT = 10.0
"""The slope is reported per +10 index points (protocol, statistic.also)."""

__all__ = ["run_family", "run_evidence_bar", "SLOPE_UNIT"]


def _null_settings(panel, block, resamples, seed) -> tuple[int, int, int]:
    null = panel.protocol["null"]
    return (
        int(null["block"] if block is None else block),
        int(null["resamples"] if resamples is None else resamples),
        int(null["seed"] if seed is None else seed),
    )


def _power_forward_sums(monthly, block: int, resamples: int, seed: int) -> np.ndarray:
    """Cumulative sums of the resampled panel, shape (resamples, months + 1, targets), for the power draws."""
    n = monthly.shape[0]
    starts = inference.block_starts(n, block, resamples, random.Random(seed))
    index = inference.resample_index(n, block, starts)
    cum = np.zeros((index.shape[0], n + 1, monthly.shape[1]))
    np.cumsum(monthly[index], axis=1, out=cum[:, 1:, :])
    return cum


def _forward_sum_draws(cum, cell) -> np.ndarray:
    """The (resamples, N) resampled forward sums of one cell from the shared cumulative draws."""
    start = cell.offsets + cell.lag
    return cum[:, start + cell.h, cell.target] - cum[:, start, cell.target]


def _run(panel, family, split, *, block, resamples, seed, power, power_resamples, power_seed):
    """The result dict of ``run_family`` and the internals the evidence bar reuses."""
    specs = vp.cell_specs(panel, family, split)
    span = vp.split_span(panel, split)
    monthly = panel.monthly[span.first_row : span.last_row + 1]
    cells = [spec.cell for spec in specs]
    block, resamples, seed = _null_settings(panel, block, resamples, seed)
    alpha = float(vp.families(panel)[family]["alpha"])

    r_obs = inference.observed_r(monthly, cells)
    null = inference.null_r(monthly, cells, block=block, resamples=resamples, seed=seed)
    undefined = {cells[j].cell_id: n for j, n in enumerate(null["undefined"]) if n}
    if undefined:
        raise ValueError(f"{family} {split}: resampled forward sums were constant (no correlation) in cells {sorted(undefined)}")
    r_star = null["r_star"]
    adjusted = inference.stepdown_maxt(r_obs, r_star)
    critical = inference.maxt_critical_value(r_star, alpha)
    holm = inference.holm(adjusted["raw_p"])
    bh = inference.bh_q(adjusted["raw_p"])

    draws = None
    if power:
        settings = panel.protocol["power"]
        grid = [float(g) for g in settings["grid"]]
        target_power = float(settings["target_power"])
        single_alpha = float(panel.protocol["families"]["alpha_total"])
        power_resamples = int(settings["resamples"] if power_resamples is None else power_resamples)
        power_seed = int(settings["seed"] if power_seed is None else power_seed)
        draws = _power_forward_sums(monthly, block, power_resamples, power_seed)

    bitcoin_ids = {t["id"] for t in panel.protocol["targets"] if t["construction"] == "bitcoin"}
    out_cells = []
    for j, spec in enumerate(specs):
        cell = spec.cell
        column = monthly[:, cell.target]
        forward = inference.forward_sums(monthly, cell.offsets, cell.lag, cell.h)[:, cell.target]
        hodrick = inference.hodrick_1b(cell.x, column, cell.offsets, cell.lag, cell.h)
        newey_west = inference.newey_west(cell.x, forward, max(cell.h, cell.d))
        mdc_family = mdc_single = None
        if power:
            fs = _forward_sum_draws(draws, cell)
            sd = adjusted["sd"][j]
            mdc_family = power_rules.mdc(cell.x, fs, sd, critical, grid=grid, target_power=target_power)
            single = inference.maxt_critical_value(r_star[:, [j]], single_alpha)
            mdc_single = power_rules.mdc(cell.x, fs, sd, single, grid=grid, target_power=target_power)
        entry = {
            "cell_id": cell.cell_id,
            "family": family,
            "target": spec.target_id,
            "h": cell.h,
            "lag": cell.lag,
            "predictor": spec.predictor,
            "n": len(spec.prints),
            "first_print": spec.prints[0],
            "last_print": spec.prints[-1],
            "r": float(r_obs[j]),
            "slope_per_10": float(hodrick["beta"]) * SLOPE_UNIT,
            "r2": float(r_obs[j]) ** 2,
            "hodrick": hodrick,
            "newey_west": newey_west,
            "raw_p": adjusted["raw_p"][j],
            "adjusted_p": adjusted["adjusted_p"][j],
            "holm_p": holm[j],
            "bh_q": bh[j],
            "sd_null": adjusted["sd"][j],
            "mdc_family": mdc_family,
            "mdc_single": mdc_single,
            "label": power_rules.label_cell(adjusted["adjusted_p"][j], alpha, hodrick["ci_r"], mdc_family),
        }
        if spec.target_id in bitcoin_ids:
            entry["spearman"] = float(inference.spearman(cell.x, forward))
        out_cells.append(entry)

    result = {
        "family": family,
        "split": split,
        "alpha": alpha,
        "critical_value": critical,
        "n_cells": len(out_cells),
        "survivors": [c["cell_id"] for c in out_cells if c["adjusted_p"] <= alpha],
        "block": block,
        "resamples": resamples,
        "seed": seed,
        "undefined": 0,
        "cells": out_cells,
    }
    return result, {"r_obs": r_obs, "r_star": r_star}


def run_family(panel, family, split, *, block=None, resamples=None, seed=None, power=True, power_resamples=None, power_seed=None) -> dict:
    """Run one family of cells on one split with the pre-registered engine.

    ``block``, ``resamples`` and ``seed`` default to the protocol's ``null`` table and can be overridden
    (the sensitivities do); ``power`` switches the minimum detectable correlations off (labels are then
    significant or not determined only). ``power_resamples`` and ``power_seed`` default to the protocol's
    ``power`` table. Returns the dict described in the module docstring: keys ``family, split, alpha,
    critical_value, n_cells, survivors, block, resamples, seed, undefined, cells``; ``undefined`` is the
    number of undefined resamples and is always 0 in a returned result (a cell with any raises).
    """
    result, _ = _run(
        panel, family, split, block=block, resamples=resamples, seed=seed, power=power, power_resamples=power_resamples, power_seed=power_seed
    )
    return result


def run_evidence_bar(panel, *, block=None, resamples=None, seed=None) -> dict:
    """The D-05 evidence bar on family P (D-16), from the in-sample purged and out-of-sample splits.

    Returns ``power_rules.evidence_bar``'s dict (``family, survivors, kept_sign, oos_p, threshold,
    passing, met``) plus ``oos_r``, the out-of-sample r of each survivor. The out-of-sample p is the
    one-sided resampling p in the in-sample sign direction, resampling the out-of-sample months only; a
    cell whose in-sample r is exactly zero is tested in the positive direction. Only family P is ever
    passed to ``power_rules.evidence_bar``, which refuses any other.
    """
    bar = panel.protocol["evidence_bar"]
    family = bar["family"]
    in_sample, _ = _run(
        panel, family, "in_sample_purged", block=block, resamples=resamples, seed=seed, power=False, power_resamples=None, power_seed=None
    )
    out_sample, internals = _run(
        panel, family, "out_of_sample", block=block, resamples=resamples, seed=seed, power=False, power_resamples=None, power_seed=None
    )
    in_r = {c["cell_id"]: c["r"] for c in in_sample["cells"]}
    sign = np.array([1.0 if in_r[c["cell_id"]] >= 0.0 else -1.0 for c in out_sample["cells"]])
    one_sided = inference.one_sided_p(internals["r_obs"], internals["r_star"], sign)
    oos_cells = [dict(c, one_sided_p=p) for c, p in zip(out_sample["cells"], one_sided)]
    result = power_rules.evidence_bar(
        in_sample["cells"], oos_cells, family=family, family_alpha=in_sample["alpha"], oos_alpha=float(bar["oos_alpha"])
    )
    by_id = {c["cell_id"]: c for c in out_sample["cells"]}
    result["oos_r"] = {cid: by_id[cid]["r"] for cid in result["survivors"]}
    return result
