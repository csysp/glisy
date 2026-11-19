"""Slow null-calibration checks of the statistics engine (brief phase 2, D-10).

Research tooling, not the ``gli`` package (K36). Synthetic data only. The data generating process is
the one in ``research/phase2/protocol_sims/design_sims.py`` (an AR(1) level predictor with
coefficient 0.94, standard normal returns with an assumed one-factor cross-target structure), run
here with a seed different from the one that wrote ``design_sims.json``, so the check is not the
same draw as the committed planning numbers.
"""

from __future__ import annotations

import pytest

from protocol_sims import design_sims as ds

TEST_SEED = 20261121


@pytest.mark.slow
def test_family_wise_error_of_the_28_cell_max_t_is_near_five_percent_on_simulated_nulls():
    out = ds.run_fwer(300, n=88, seed=TEST_SEED)
    assert out["datasets"] == 300 and out["cells"] == 28 and out["resamples"] == 199 and out["block"] == 6
    assert 0.02 <= out["alpha_0.05"] <= 0.085, out


@pytest.mark.slow
def test_the_single_cell_resampling_test_keeps_its_size_at_twelve_months():
    out = ds.run_size_config(93, 12, 0.0, 300, seed=TEST_SEED)
    assert out["reps"] == 300
    assert out["resampling"] <= 0.09, out
