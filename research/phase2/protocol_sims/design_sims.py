"""Pre-hash planning simulations for the brief phase 2 validation protocol.

Synthetic data only: nothing here reads the index, a return file or the network (D-10). The
results are planning numbers that the protocol cites and pins; they are not validation results and
say nothing about the index. Research tooling, not the ``gli`` package (K36).

Run with ``uv run --group research python -I research/phase2/protocol_sims/design_sims.py``; it
writes ``design_sims.json`` beside this file. Every number in that file is produced by this script
(``tests/test_inference.py`` re-runs the small ``repro_check`` configuration and compares).

The simulations call the same ``inference`` and ``power_rules`` functions the results will use:
``null_r``, ``stepdown_maxt``, ``hodrick_1b``, ``newey_west``, ``maxt_critical_value`` and ``mdc``.

Data generating process (the assumptions are written into the JSON, RESEARCH A8):

* predictor: a stationary Gaussian AR(1) state with coefficient 0.94 (the index level's measured
  first-order autocorrelation is 0.942 in RESEARCH); changes are differences of the same state;
* returns: monthly standard normal, no predictability by construction, so every rejection is a
  false one; for the size runs the return of month t has correlation ``c`` with the innovation of
  the predictor in month t (``c`` of 0, -0.4 and -0.8: the Stambaugh channel); for the family runs
  the seven targets share a one-factor structure whose loadings are the correlations of each target
  with the first one (an assumed matrix: 0.95, 0.80, 0.55, 0.65, 0.99 and 0.25 for the others);
* a print ``i`` is at calendar month ``i``; its first admissible return month is ``i + 2``, so a
  window of ``h`` months at lag 0 ends at month ``i + h + 1`` and the panel has ``N + 13`` months.

Seeds: each configuration draws from its own ``random.Random`` seeded by the SHA-256 of the base seed
and a label, so one configuration can be re-run on its own and gives the same numbers.
"""

from __future__ import annotations

import hashlib
import json
import math
import random
import sys
import time
from pathlib import Path
from statistics import NormalDist

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import numpy as np  # noqa: E402

import inference as inf  # noqa: E402
import power_rules as pr  # noqa: E402

OUTPUT = Path(__file__).with_name("design_sims.json")

BASE_SEED = 20261120
RHO = 0.94
BURN_IN = 200
HORIZONS = (1, 3, 6, 12)
MAX_HORIZON = 12
BLOCK = 6
RESAMPLES = 199
TARGET_LOADINGS = (1.0, 0.95, 0.80, 0.55, 0.65, 0.99, 0.25)
ASSUMED_CORRELATION = (
    "one-factor: corr(target i, target j) = loading_i * loading_j; loading_i is the assumed "
    "correlation of target i with target 0 (0.95, 0.80, 0.55, 0.65, 0.99, 0.25)"
)
SIZE_N = (47, 93)
SIZE_CORRELATIONS = (0.0, -0.4, -0.8)
SIZE_REPS = 400
FWER_N = 88
FWER_DATASETS = 300
FWER_ALPHAS = (0.05, 0.04)
CRITICAL_DATASETS = 300
CRITICAL_N_P28 = (47, 53, 88, 93, 145, 153)
CRITICAL_N_S1 = (53, 88, 145)
CHANGE_LENGTHS = (1, 3, 6)
MDC_N = (47, 93, 153)
MDC_RESAMPLES = 1000
MDC_DATASETS = 25
MDC_GRID = tuple(round(0.05 * i, 2) for i in range(20))
MDC_TARGET_POWER = 0.8
MDC_ALPHA = 0.05
REPRO_CHECK = {"n": 47, "h": 3, "innovation_corr": -0.4, "reps": 20}


def derive_seed(label: str) -> int:
    """An integer seed from the base seed and a label (stable across Python versions)."""
    digest = hashlib.sha256(f"{BASE_SEED}|{label}".encode("utf-8")).digest()
    return int.from_bytes(digest[:8], "big")


def _rounded(value, digits: int = 6):
    if isinstance(value, float):
        return round(value, digits)
    if isinstance(value, dict):
        return {k: _rounded(v, digits) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_rounded(v, digits) for v in value]
    return value


# ---- data generating process ---------------------------------------------------------------------


def ar1_state(rng: random.Random, length: int, rho: float = RHO):
    """Stationary AR(1) state of ``length`` months and its innovations (after a burn-in)."""
    x = 0.0
    for _ in range(BURN_IN):
        x = rho * x + rng.gauss(0.0, 1.0)
    state = []
    innovations = []
    for _ in range(length):
        e = rng.gauss(0.0, 1.0)
        x = rho * x + e
        state.append(x)
        innovations.append(e)
    return np.array(state), np.array(innovations)


def factor_panel(rng: random.Random, months: int) -> np.ndarray:
    """Seven standard normal return columns with the assumed one-factor correlation structure."""
    out = np.empty((months, len(TARGET_LOADINGS)))
    for t in range(months):
        factor = rng.gauss(0.0, 1.0)
        for k, loading in enumerate(TARGET_LOADINGS):
            out[t, k] = loading * factor + math.sqrt(max(0.0, 1.0 - loading * loading)) * rng.gauss(0.0, 1.0)
    return out


def _offsets(n: int) -> np.ndarray:
    return np.arange(n, dtype=np.int64) + 2


# ---- size of the three tests ----------------------------------------------------------------------


def run_size_config(n: int, h: int, innovation_corr: float, reps: int, seed: int | None = None) -> dict:
    """Rejection rates at nominal 5 percent on null data, one level cell at horizon ``h``.

    Newey-West uses ``maxlags = h`` (normal critical value), Hodrick 1B the normal critical value,
    and the resampling test is the two-sided resampling p-value from ``null_r`` with ``RESAMPLES``
    resamples and block ``BLOCK``.
    """
    label = f"size|{n}|{h}|{innovation_corr}"
    rng = random.Random(derive_seed(label) if seed is None else seed)
    months = n + MAX_HORIZON + 1
    offsets = _offsets(n)
    reject = {"newey_west": 0, "hodrick_1b": 0, "resampling": 0}
    c = float(innovation_corr)
    for _ in range(int(reps)):
        state, e = ar1_state(rng, months)
        returns = np.array([c * e[t] + math.sqrt(1.0 - c * c) * rng.gauss(0.0, 1.0) for t in range(months)])
        x = state[:n]
        fs = inf.forward_sums(returns[:, None], offsets, 0, h)[:, 0]
        reject["newey_west"] += abs(inf.newey_west(x, fs, h)["t"]) > inf.Z975
        reject["hodrick_1b"] += abs(inf.hodrick_1b(x, returns, offsets, 0, h)["t"]) > inf.Z975
        cell = inf.Cell("level", 0, x, offsets, 0, h)
        null = inf.null_r(returns[:, None], [cell], block=BLOCK, resamples=RESAMPLES, seed=rng.getrandbits(32))
        raw_p = inf.stepdown_maxt(inf.observed_r(returns[:, None], [cell]), null["r_star"])["raw_p"][0]
        reject["resampling"] += raw_p <= 0.05
    reps = int(reps)
    return {
        "n": int(n),
        "h": int(h),
        "innovation_corr": c,
        "reps": reps,
        "rejections": {k: int(v) for k, v in reject.items()},
        "newey_west": reject["newey_west"] / reps,
        "hodrick_1b": reject["hodrick_1b"] / reps,
        "resampling": reject["resampling"] / reps,
    }


# ---- family-wise error and critical values ---------------------------------------------------------


def _level_family(panel: np.ndarray, x: np.ndarray, n: int):
    offsets = _offsets(n)
    return [
        inf.Cell(f"t{k}_h{h}", k, x, offsets, 0, h)
        for k in range(panel.shape[1])
        for h in HORIZONS
    ]


def run_fwer(datasets: int, n: int = FWER_N, seed: int | None = None, alphas=FWER_ALPHAS) -> dict:
    """Family-wise rejection rate of the step-down max-T on the 28-cell level family (null data)."""
    rng = random.Random(derive_seed(f"fwer|{n}") if seed is None else seed)
    months = n + MAX_HORIZON + 1
    rejected = {a: 0 for a in alphas}
    for _ in range(int(datasets)):
        state, _e = ar1_state(rng, months)
        panel = factor_panel(rng, months)
        cells = _level_family(panel, state[:n], n)
        null = inf.null_r(panel, cells, block=BLOCK, resamples=RESAMPLES, seed=rng.getrandbits(32))
        adjusted = inf.stepdown_maxt(inf.observed_r(panel, cells), null["r_star"])["adjusted_p"]
        for a in alphas:
            rejected[a] += min(adjusted) <= a
    out = {
        "n": int(n),
        "cells": 28,
        "datasets": int(datasets),
        "resamples": RESAMPLES,
        "block": BLOCK,
    }
    for a in alphas:
        out[f"alpha_{a}"] = rejected[a] / int(datasets)
        out[f"rejections_alpha_{a}"] = int(rejected[a])
    return out


def _change_family(panel: np.ndarray, state: np.ndarray, n: int):
    offsets = _offsets(n)
    shift = max(CHANGE_LENGTHS)
    cells = []
    for d in CHANGE_LENGTHS:
        x = state[shift : shift + n] - state[shift - d : shift - d + n]
        for k in range(panel.shape[1]):
            for h in HORIZONS:
                cells.append(inf.Cell(f"t{k}_h{h}_d{d}", k, x, offsets, 0, h, d))
    return cells


def run_critical(family: str, n: int, datasets: int = CRITICAL_DATASETS, seed: int | None = None) -> dict:
    """95th percentile of the maximum of studentised ``|r|`` over a family, in null standard deviations.

    ``crit_dgp`` studentises each cell by its standard deviation over the simulated datasets (the
    null standard deviation under the generating process); ``crit_resampling_mean`` is the average
    over datasets of ``maxt_critical_value`` at 5 percent from that dataset's own resampling;
    ``bonferroni_z`` is the two-sided normal critical value at 5 percent divided by the cell count.
    """
    rng = random.Random(derive_seed(f"crit|{family}|{n}") if seed is None else seed)
    months = n + MAX_HORIZON + 1
    shift = max(CHANGE_LENGTHS)
    observed = []
    crits = []
    cell_count = 0
    for _ in range(int(datasets)):
        if family == "P28":
            state, _e = ar1_state(rng, months)
            panel = factor_panel(rng, months)
            cells = _level_family(panel, state[:n], n)
        elif family == "S1_84":
            state, _e = ar1_state(rng, months + shift)
            panel = factor_panel(rng, months)
            cells = _change_family(panel, state, n)
        else:
            raise ValueError(f"unknown family {family!r}")
        cell_count = len(cells)
        observed.append(inf.observed_r(panel, cells))
        null = inf.null_r(panel, cells, block=BLOCK, resamples=RESAMPLES, seed=rng.getrandbits(32))
        crits.append(inf.maxt_critical_value(null["r_star"], 0.05))
    r_obs = np.array(observed)
    sd = r_obs.std(axis=0, ddof=1)
    max_z = (np.abs(r_obs) / sd).max(axis=1)
    return {
        "family": family,
        "n": int(n),
        "cells": int(cell_count),
        "datasets": int(datasets),
        "resamples": RESAMPLES,
        "block": BLOCK,
        "crit_dgp": float(np.quantile(max_z, 0.95)),
        "crit_resampling_mean": float(np.mean(crits)),
        "bonferroni_z": NormalDist().inv_cdf(1.0 - 0.05 / (2.0 * cell_count)),
        "single_cell_z": NormalDist().inv_cdf(0.975),
    }


# ---- minimum detectable correlation ------------------------------------------------------------------


def _summarise(values: list) -> dict:
    """Median, minimum and maximum of grid values where ``None`` (target not reached) counts as above the grid."""
    ranked = sorted(math.inf if v is None else float(v) for v in values)
    def shown(v):
        return None if math.isinf(v) else v
    middle = len(ranked) // 2
    median = ranked[middle] if len(ranked) % 2 else 0.5 * (ranked[middle - 1] + ranked[middle])
    return {
        "median": shown(median),
        "min": shown(ranked[0]),
        "max": shown(ranked[-1]),
        "not_reached": int(sum(1 for v in ranked if math.isinf(v))),
    }


def run_mdc(predictor: str, n: int, h: int, crit_family: float, datasets: int = MDC_DATASETS) -> dict:
    """Minimum detectable correlation at 80 percent power for one planning cell.

    For each of ``datasets`` synthetic draws: one predictor path of ``n`` prints (the level, or its
    three-month change) and standard normal returns; the null forward sums come from
    ``null_forward_sums`` with ``MDC_RESAMPLES`` resamples. ``crit_family`` is the 28-cell max-T value
    at the same ``n`` from the ``critical_values`` run (``crit_dgp``); the single-cell value is the
    draw's own 95th percentile of ``|r*| / sd``. The summary holds the median, minimum and maximum
    over draws (a draw that never reaches the target counts as above the grid).
    """
    rng = random.Random(derive_seed(f"mdc|{predictor}|{n}|{h}"))
    months = n + MAX_HORIZON + 1
    d = {"level": 0, "change3": 3}.get(predictor)
    if d is None:
        raise ValueError(f"unknown predictor {predictor!r}")
    sd_r, crit_abs_single, crit_abs_family, mdc_single, mdc_family = [], [], [], [], []
    for _ in range(int(datasets)):
        state, _e = ar1_state(rng, months + 3)
        x = state[3 : 3 + n] if d == 0 else state[3 : 3 + n] - state[0:n]
        returns = np.array([[rng.gauss(0.0, 1.0)] for _ in range(months)])
        cell = inf.Cell("planning", 0, x, _offsets(n), 0, h, d)
        f_star = inf.null_forward_sums(returns, cell, block=BLOCK, resamples=MDC_RESAMPLES, seed=rng.getrandbits(32))
        xc = x - x.mean()
        fc = f_star - f_star.mean(axis=1, keepdims=True)
        r_star = (fc @ xc) / np.sqrt((xc @ xc) * np.einsum("ij,ij->i", fc, fc))
        s0 = pr.null_r_sd(x, f_star)
        crit_single = inf.maxt_critical_value(r_star[:, None], MDC_ALPHA)
        sd_r.append(s0)
        crit_abs_single.append(crit_single * s0)
        crit_abs_family.append(crit_family * s0)
        mdc_single.append(pr.mdc(x, f_star, s0, crit_single, grid=MDC_GRID, target_power=MDC_TARGET_POWER))
        mdc_family.append(pr.mdc(x, f_star, s0, crit_family, grid=MDC_GRID, target_power=MDC_TARGET_POWER))
    ratio = pr.n_eff([RHO**k for k in range(1, h)], h)
    return {
        "predictor": predictor,
        "n": int(n),
        "h": int(h),
        "datasets": int(datasets),
        "resamples": MDC_RESAMPLES,
        "null_sd_r_median": float(np.median(sd_r)),
        "n_eff_analytic_level": float(n * ratio),
        "single_cell": {
            "critical_abs_r_median": float(np.median(crit_abs_single)),
            "mdc": _summarise(mdc_single),
        },
        "family_28": {
            "crit_sd": float(crit_family),
            "critical_abs_r_median": float(np.median(crit_abs_family)),
            "mdc": _summarise(mdc_family),
        },
    }


# ---- driver ----------------------------------------------------------------------------------------------


def main() -> dict:
    started = time.perf_counter()
    result: dict = {
        "seeds": {"base": BASE_SEED, "derivation": "int(sha256(f'{base}|{label}')[:8]) per configuration"},
        "config": {
            "rho": RHO,
            "burn_in": BURN_IN,
            "horizons": list(HORIZONS),
            "block": BLOCK,
            "resamples": RESAMPLES,
            "size_n": list(SIZE_N),
            "size_innovation_corr": list(SIZE_CORRELATIONS),
            "size_reps": SIZE_REPS,
            "fwer_n": FWER_N,
            "fwer_datasets": FWER_DATASETS,
            "fwer_alphas": list(FWER_ALPHAS),
            "critical_datasets": CRITICAL_DATASETS,
            "critical_n_p28": list(CRITICAL_N_P28),
            "critical_n_s1": list(CRITICAL_N_S1),
            "change_lengths": list(CHANGE_LENGTHS),
            "mdc_n": list(MDC_N),
            "mdc_resamples": MDC_RESAMPLES,
            "mdc_datasets": MDC_DATASETS,
            "mdc_grid": list(MDC_GRID),
            "mdc_target_power": MDC_TARGET_POWER,
            "mdc_alpha": MDC_ALPHA,
            "target_loadings": list(TARGET_LOADINGS),
            "assumed_correlation": ASSUMED_CORRELATION,
            "synthetic_only": True,
            "note": "planning numbers on synthetic data; not validation results",
        },
        "size": {},
        "fwer": {},
        "critical_values": {},
        "mdc_planning": {},
    }
    for n in SIZE_N:
        for h in HORIZONS:
            for c in SIZE_CORRELATIONS:
                result["size"][f"N{n}_h{h}_corr{c}"] = run_size_config(n, h, c, SIZE_REPS)
    result["fwer"] = run_fwer(FWER_DATASETS)
    for n in CRITICAL_N_P28:
        result["critical_values"][f"P28_N{n}"] = run_critical("P28", n)
    for n in CRITICAL_N_S1:
        result["critical_values"][f"S1_84_N{n}"] = run_critical("S1_84", n)
    for predictor in ("level", "change3"):
        for n in MDC_N:
            crit_family = result["critical_values"][f"P28_N{n}"]["crit_dgp"]
            for h in HORIZONS:
                result["mdc_planning"][f"{predictor}_N{n}_h{h}"] = run_mdc(predictor, n, h, crit_family)
    result["repro_check"] = {"config": dict(REPRO_CHECK), "result": run_size_config(**REPRO_CHECK)}
    result["runtime_s"] = round(time.perf_counter() - started, 1)
    OUTPUT.write_text(json.dumps(_rounded(result), indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return result


if __name__ == "__main__":
    main()
