"""The formula against the independent plain-Python oracle at every stage and month (plan 02-08; V-07, D-19).

``liqindex`` (pandas and numpy, plan 02-06) and ``tests/oracle/plain_oracle.py`` (standard
library only, plan 02-07) are two readings of GLI v1.0 written separately. Both run here on
the committed synthetic inputs with ``methodology/gli-v1.0.toml`` for every month 2003-01 to
2016-12 and every output column, and must agree within relative 1e-9 and absolute 1e-12
(floats), with bands, flags, the display text, ``official`` and ``weight_sensitive`` exact.

Representation difference, not a numeric one: the oracle returns None for a flag of a month
with no complete window; ``goldens.frame_to_records`` gives the formula the same None (the
test first checks that both agree on which months have a window).

Research tooling, not the ``gli`` package (K36).
"""

from __future__ import annotations

import copy
import functools
import math

import goldens
import numpy as np
import pandas as pd
import plain_oracle
import pytest
from liqindex import compare, pipeline
from liqio.methodology_file import load_methodology

INPUTS = "tests/golden/gli-v1.0/synthetic/inputs.csv"
PRINT_MONTHS = [f"{y}-{m:02d}" for y in (2013, 2014, 2015, 2016) for m in range(1, 13)][11:]  # 2013-12 .. 2016-12


@functools.lru_cache(maxsize=None)
def _params():
    return load_methodology()[0]


@functools.lru_cache(maxsize=None)
def _both():
    params = _params()
    obs = goldens.read_inputs(INPUTS)
    frame = pipeline.compute_monthly(obs, params, end=goldens.SYNTHETIC_END)
    formula = dict(goldens.frame_to_records(frame))
    oracle = plain_oracle.compute(plain_oracle.read_long_csv(INPUTS), params, end=goldens.SYNTHETIC_END)
    return frame, formula, oracle


def _relative_difference(a, b):
    return abs(a - b) / max(abs(b), 1e-300)


def test_formula_and_oracle_agree_at_every_stage_and_month():
    frame, formula, oracle = _both()
    columns = list(frame.columns)
    assert list(formula) == list(oracle) and len(formula) == 168
    exact_keys, float_keys = goldens.comparison_keys(columns)
    assert set(columns) == set(next(iter(oracle.values())))  # the same output vocabulary

    problems = []
    max_rel, max_where = 0.0, None
    compared_floats = 0
    for period in formula:
        for message in compare.compare_rows(oracle[period], formula[period], exact_keys=exact_keys, float_keys=float_keys):
            problems.append(f"{period} {message}")
        for key in float_keys:
            a, b = formula[period][key], oracle[period][key]
            if a is not None and b is not None:
                compared_floats += 1
                rel = _relative_difference(a, b)
                if rel > max_rel and abs(a - b) > 0:
                    max_rel, max_where = rel, (period, key)
    print(f"\ncells compared: {len(formula) * len(columns)} ({compared_floats} float cells with a value on both sides)")
    print(f"maximum relative difference over all float cells: {max_rel:.3e} at {max_where}")
    assert not problems, f"{len(problems)} mismatches, first 20:\n" + "\n".join(problems[:20])


def test_both_readings_have_a_window_in_exactly_the_same_37_months():
    _frame, formula, oracle = _both()
    formula_months = [p for p, r in formula.items() if r["score"] is not None]
    oracle_months = [p for p, r in oracle.items() if r["score"] is not None]
    assert formula_months == oracle_months == PRINT_MONTHS and len(PRINT_MONTHS) == 37
    # 2013-12 is the warm-up row: scored but not official; official from 2014-01
    assert oracle["2013-12"]["official"] is False and formula["2013-12"]["official"] is False
    assert all(oracle[p]["official"] is True and formula[p]["official"] is True for p in PRINT_MONTHS[1:])
    # a flag exists exactly where a window exists, on both sides
    assert all(oracle[p]["official"] is None and formula[p]["official"] is None for p in formula if p not in PRINT_MONTHS)


def test_the_synthetic_tier_exercises_the_stages_it_is_meant_to():
    _frame, formula, _oracle = _both()
    scores = [formula[p]["score"] for p in PRINT_MONTHS]
    assert all(0.0 < s < 100.0 for s in scores)
    assert max(scores) - min(scores) > 5.0  # the score moves; a constant column would compare vacuously
    assert len({formula[p]["band"] for p in PRINT_MONTHS}) >= 2
    assert any(formula[p]["z1"] != formula[p]["z2"] for p in PRINT_MONTHS)
    assert all(formula[p]["agg.us_on_rrp"] is not None for p in formula)


def test_score_from_signals_of_the_formula_and_the_oracle_agree_for_every_print_window():
    params = _params()
    frame, _formula, _oracle = _both()
    window = params["normalisation"]["window"]
    x = frame[["x1", "x2", "x3"]].to_numpy(dtype=float)
    weights = {"base": None, **{k: v for k, v in params["weights"]["variants"].items() if isinstance(v, list)}}
    names = params["bands"]["names"]
    seen = 0
    for label, w in weights.items():
        ours = pipeline.score_from_signals(x, params, weights=w)
        scored = ~np.isnan(ours["score"])
        assert int(scored.sum()) == 37
        for n in np.flatnonzero(scored):
            rows = [tuple(r) for r in x[n : n + window]]
            theirs = plain_oracle.score_from_signals(rows, params, weights=w)
            seen += 1
            where = f"{label} window ending {frame.index[n + window - 1]}"
            assert compare.close(ours["score"][n], theirs["score"]), where
            assert compare.close(ours["Z"][n], theirs["Z"]), where
            for i in range(3):
                assert compare.close(ours["z_t"][n][i], theirs[f"z{i + 1}"]), where
                assert bool(ours["mad_zero"][n][i]) is theirs[f"mad_zero{i + 1}"], where
            assert bool(ours["mad_zero_C"][n]) is theirs["mad_zeroC"], where
            assert names[int(ours["band_index"][n])] == theirs["band"], where
    assert seen == 37 * 3


def test_stage_one_internals_agree_the_unscaled_mad_is_what_both_report():
    """mad1..3 and madC are the unscaled MAD in both readings (02-07 hand-off): scaling shows as a factor 1.4826."""
    _frame, formula, oracle = _both()
    scale = _params()["normalisation"]["mad_scale"]
    p = "2015-06"
    for key in ("mad1", "mad2", "mad3", "madC"):
        assert compare.close(formula[p][key], oracle[p][key])
        assert not compare.close(formula[p][key] * scale, oracle[p][key])
    clip = _params()["normalisation"]["clip"]
    for source in (formula, oracle):
        row = source[p]
        by_hand = max(-clip, min(clip, (row["x1"] - row["med1"]) / (scale * row["mad1"])))
        assert compare.close(row["z1"], by_hand)  # z at t from the window's own median and scaled MAD


def test_the_two_readings_agree_on_official_when_warmup_months_reach_past_first_print():
    """A warm-up month after first_print is not an official print in either reading (calendar.warmup_months)."""
    params = copy.deepcopy(_params())
    params["calendar"]["warmup_months"] = ["2013-12", "2014-03"]
    obs = goldens.read_inputs(INPUTS)
    frame = pipeline.compute_monthly(obs, params, end=goldens.SYNTHETIC_END)
    formula = dict(goldens.frame_to_records(frame))
    oracle = plain_oracle.compute(plain_oracle.read_long_csv(INPUTS), params, end=goldens.SYNTHETIC_END)
    assert oracle["2014-03"]["official"] is False
    assert formula["2014-03"]["official"] is False
    assert formula["2014-02"]["official"] is True and formula["2014-04"]["official"] is True


def test_finite_everywhere_a_window_exists():
    _frame, formula, _oracle = _both()
    for p in PRINT_MONTHS:
        for key, value in formula[p].items():
            if isinstance(value, float):
                assert math.isfinite(value), (p, key)


def test_the_agreement_check_has_teeth_a_perturbed_stage_is_reported_with_period_and_column():
    """A formula whose second stage is off by 1e-6 in Z must disagree with the oracle (the check is not vacuous)."""
    params = _params()

    def perturbed(z, weights, *, mad_scale, clip):
        two = pipeline.stages.stage_two(z, weights, mad_scale=mad_scale, clip=clip)
        return two._replace(Z=two.Z + 1e-6)

    frame = pipeline.compute_monthly(goldens.read_inputs(INPUTS), params, end=goldens.SYNTHETIC_END, stage_two_fn=perturbed)
    formula = dict(goldens.frame_to_records(frame))
    _f, _formula, oracle = _both()
    exact_keys, float_keys = goldens.comparison_keys(list(frame.columns))
    problems = [
        f"{p} {m}"
        for p in formula
        for m in compare.compare_rows(oracle[p], formula[p], exact_keys=exact_keys, float_keys=float_keys)
    ]
    assert any(m.startswith("2014-06 Z: ") for m in problems)
    assert any(m.startswith("2014-06 score: ") for m in problems)


def _gapped(rows, seed):
    """Drop observations by a fixed seeded rule: early weekly and daily gaps, one early native month, one last native month."""
    import random

    rng = random.Random(seed)
    kept = []
    for series_id, obs_date, text in rows:
        early = obs_date < "2004-07"
        drop = (series_id.startswith("DEX") and early and rng.random() < 0.2) or (
            series_id in ("us_tga", "us_fed_total_assets", "ea_eurosystem_assets", "us_on_rrp") and early and rng.random() < 0.3
        )
        drop = drop or (series_id == "us_m2" and obs_date[:7] == "2004-03") or (series_id == "jp_m2" and obs_date[:7] == "2016-12")
        if not drop:
            kept.append((series_id, obs_date, text))
    return kept


@pytest.mark.parametrize("seed", [1, 2, 3])
@pytest.mark.parametrize("gapped", [False, True])
def test_agreement_holds_for_other_seeds_and_for_inputs_with_gaps(seed, gapped):
    """Differential run beyond the committed tier: other seeds, and missing observations (no fill, no short window)."""
    import synthetic_inputs

    params = _params()
    rows = synthetic_inputs.generate(seed=seed)
    if gapped:
        rows = _gapped(rows, seed)
    obs = pd.DataFrame([(a, b, float(c)) for a, b, c in rows], columns=["series_id", "obs_date", "value"])
    frame = pipeline.compute_monthly(obs, params, end=goldens.SYNTHETIC_END)
    formula = dict(goldens.frame_to_records(frame))
    oracle = plain_oracle.compute([(a, b, float(c)) for a, b, c in rows], params, end=goldens.SYNTHETIC_END)
    exact_keys, float_keys = goldens.comparison_keys(list(frame.columns))
    problems = [f"{p} {m}" for p in formula for m in compare.compare_rows(oracle[p], formula[p], exact_keys=exact_keys, float_keys=float_keys)]
    assert not problems, "\n".join(problems[:20])
    scored = sum(1 for r in formula.values() if r["score"] is not None)
    if gapped:  # the gaps remove windows (not all of them) and the two readings drop the same ones
        assert 0 < scored < 37
        assert any(v is None for r in formula.values() for k, v in r.items() if k.startswith("agg."))
    else:
        assert scored == 37
