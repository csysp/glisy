"""Unit tests of the pre-registered diagnostics on synthetic data (plan 02-12; RESEARCH pitfall 13).

The diagnostics use variants of the pipeline that the frozen goldens do not cover (a window
of another length, China removed, a counterfactual Japan definition), so each function is
pinned here on made-up data with a known answer. No real index value is computed in this
file; the one test that reads the committed results file only reads it. Research tooling,
not the ``gli`` package (K36).
"""

from __future__ import annotations

import copy
import functools
import json
import math
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

import diagnostics
from liqio.methodology_file import load_methodology

RESULTS = Path(__file__).resolve().parents[1] / "results" / "03_diagnostics.json"


@functools.lru_cache(maxsize=None)
def _params():
    params, _digest = load_methodology()
    return params


def _frame(x, *, start="1700-01", official=True):
    """A minimal frame for the diagnostics: a monthly index, the x columns and ``official``."""
    index = pd.period_range(start=start, periods=len(x), freq="M")
    frame = pd.DataFrame(np.asarray(x, dtype=float), index=index, columns=["x1", "x2", "x3"])
    frame["official"] = official
    return frame


def _params_with_window(window):
    params = copy.deepcopy(_params())
    params["normalisation"]["window"] = window
    return params


# -- effective weights (c) ----------------------------------------------------------------


def test_independent_equal_variance_pillars_give_shares_close_to_w_squared_over_the_sum():
    window = 4000
    rng = np.random.default_rng(20261121)
    x = rng.standard_normal((window + 5, 3)) * 0.02
    frame = _frame(x)
    params = _params_with_window(window)
    out = diagnostics.effective_weights(frame, frame[["x1", "x2", "x3"]], params)
    w = np.asarray(params["weights"]["base"])
    expected = w**2 / (w**2).sum()
    shares = np.asarray(out["per_window"]["ew"], dtype=float)
    assert shares.shape == (6, 3)
    assert np.abs(shares - expected).max() < 0.05
    assert np.abs(shares.sum(axis=1) - 1.0).max() < 1e-12
    assert out["n_windows"] == 6 and out["n_degenerate"] == 0
    assert out["max_abs_sum_error"] < 1e-12
    assert out["nominal"] == [0.40, 0.35, 0.25]


def test_a_pillar_with_zero_mad_has_share_zero_and_the_other_two_sum_to_one():
    rng = np.random.default_rng(7)
    x = rng.standard_normal((130, 3)) * 0.02
    x[:, 2] = 0.01  # constant: MAD 0, so z3 is 0 in every window (the methodology's MAD-zero rule)
    frame = _frame(x)
    out = diagnostics.effective_weights(frame, frame[["x1", "x2", "x3"]], _params())
    shares = np.asarray(out["per_window"]["ew"], dtype=float)
    assert shares.shape == (11, 3)
    assert (shares[:, 2] == 0.0).all()
    assert np.abs(shares[:, 0] + shares[:, 1] - 1.0).max() < 1e-12
    assert out["min"][2] == 0.0 and out["max"][2] == 0.0


def test_only_print_windows_are_used():
    rng = np.random.default_rng(3)
    x = rng.standard_normal((130, 3)) * 0.02
    flags = np.zeros(130, dtype=bool)
    flags[125:] = True  # five print months
    frame = _frame(x)
    frame["official"] = flags
    out = diagnostics.effective_weights(frame, frame[["x1", "x2", "x3"]], _params())
    assert out["n_windows"] == 5
    assert out["per_window"]["periods"] == [str(p) for p in frame.index[125:]]


def test_the_committed_results_file_holds_the_effective_weights_and_the_nominal_weights():
    assert RESULTS.is_file(), "run the 03_diagnostics notebook first (nbrun.py)"
    values = json.loads(RESULTS.read_text(encoding="utf-8"))["values"]
    ew = values["effective_weights"]["value"]
    assert ew["nominal"] == [0.40, 0.35, 0.25]
    for key in ("mean", "min", "max"):
        assert len(ew[key]) == 3 and all(isinstance(v, float) for v in ew[key])
    for i in range(3):
        assert ew["min"][i] <= ew["mean"][i] <= ew["max"][i]
    assert math.isclose(sum(ew["mean"]), 1.0, abs_tol=1e-9)
    assert values["effective_weights"]["cell"].startswith("c")
