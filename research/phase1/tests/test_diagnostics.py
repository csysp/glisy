"""The pre-registered diagnostics of plan 02-12, each pinned on synthetic data (RESEARCH pitfall 13).

The frozen goldens cover the frozen pipeline only; the diagnostics run variants of it (windows
rebuilt from pillar signals, a headline without China, a Japan M2 counterfactual), so each
function is tested here on data whose answer is known. Research tooling, not the ``gli``
package (K36).
"""

from __future__ import annotations

import functools
import json
from pathlib import Path

import numpy as np
import pandas as pd

import diagnostics
from liqio.methodology_file import load_methodology

REPO = Path(__file__).resolve().parents[3]
RESULTS = REPO / "research" / "phase1" / "results" / "03_diagnostics.json"


@functools.lru_cache(maxsize=None)
def _params():
    params, _digest = load_methodology()
    return params


def _signals(columns, start="2004-01"):
    """A frame of pillar signals ``x1..x3`` on a monthly PeriodIndex from three columns."""
    columns = np.asarray(columns, dtype=float)
    index = pd.period_range(start=start, periods=columns.shape[0], freq="M")
    return pd.DataFrame(columns, index=index, columns=["x1", "x2", "x3"])


# -- effective weights (Task 1) ---------------------------------------------------


def test_independent_equal_variance_columns_give_squared_weight_shares():
    rng = np.random.default_rng(7)
    x = _signals(rng.normal(0.0, 1.0, size=(700, 3)))
    params = _params()
    result = diagnostics.effective_weights(None, x, params)
    w = np.asarray(params["weights"]["base"])
    expected = w**2 / (w**2).sum()
    assert result["n_windows"] == 700 - 120 + 1
    assert np.allclose(result["mean"], expected, atol=0.05), (result["mean"], expected)
    sums = np.array([sum(row) for row in result["by_month"].values()])
    assert np.abs(sums - 1.0).max() < 1e-12
    assert result["max_abs_sum_minus_one"] < 1e-12
    assert result["nominal"] == list(params["weights"]["base"])


def test_a_pillar_with_zero_z_has_zero_share_and_the_others_sum_to_one():
    rng = np.random.default_rng(11)
    columns = rng.normal(0.0, 1.0, size=(400, 3))
    columns[:, 2] = 0.0  # MAD zero in every window, so z3 is identically zero
    result = diagnostics.effective_weights(None, _signals(columns), _params())
    rows = np.array(list(result["by_month"].values()))
    assert (rows[:, 2] == 0.0).all()
    assert np.abs(rows[:, 0] + rows[:, 1] - 1.0).max() < 1e-12
    assert result["min"][2] == 0.0 and result["max"][2] == 0.0


def test_only_official_windows_are_used_when_a_frame_is_given():
    rng = np.random.default_rng(3)
    x = _signals(rng.normal(0.0, 1.0, size=(200, 3)))
    official = np.zeros(len(x), dtype=bool)
    official[150:] = True
    frame = pd.DataFrame({"official": official}, index=x.index)
    result = diagnostics.effective_weights(frame, x, _params())
    assert result["n_windows"] == 50
    assert list(result["by_month"])[0] == str(x.index[150])


def test_the_results_file_holds_effective_weights_with_mean_min_max_and_nominal():
    """The executed notebook 03_diagnostics recorded the effective weights (D-18)."""
    doc = json.loads(RESULTS.read_text(encoding="utf-8"))
    entry = doc["values"]["effective_weights"]["value"]
    assert entry["nominal"] == [0.4, 0.35, 0.25]
    for key in ("mean", "min", "max"):
        assert len(entry[key]) == 3 and all(isinstance(v, float) for v in entry[key])
    assert entry["n_windows"] > 100
    assert doc["vintage"] == "current vintage"
