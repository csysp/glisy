"""Tests of the power, labelling, evidence-bar and wording rules (``research/phase2/power_rules.py``).

Research tooling, not the ``gli`` package (K36). The standing disclaimer sentence is never typed
in the module under test (D-17: it lives in ``research/phase2/disclaimer.toml`` only); the tests
here pass planted strings. All data are synthetic.
"""

from __future__ import annotations

import math
import random
from pathlib import Path

import numpy as np
import pytest

import inference as inf
import power_rules as pr

PLANTED_STANDING = "PLANTED STANDING SENTENCE."
PLANTED_TEMPLATE = "the index level was followed by {direction} {horizon}-month {target_label} returns"
LABELS = {"us": "French US (a stand-in for the S&P 500)", "jp": "French Japan"}


def _ar1(n: int, rho: float, seed: int) -> np.ndarray:
    rng = random.Random(seed)
    x = 0.0
    for _ in range(200):
        x = rho * x + rng.gauss(0.0, 1.0)
    out = []
    for _ in range(n):
        x = rho * x + rng.gauss(0.0, 1.0)
        out.append(x)
    return np.array(out)


def _planted_cell(h=3, n=60, seed=5, resamples=600):
    rng = random.Random(seed)
    panel = np.array([[rng.gauss(0.0, 1.0)] for _ in range(n + h + 2)])
    x = _ar1(n, 0.9, seed + 1)
    cell = inf.Cell("c", 0, x, np.arange(n) + 2, 0, h)
    f_star = inf.null_forward_sums(panel, cell, block=6, resamples=resamples, seed=seed + 2)
    return x, f_star


# ---- constants -------------------------------------------------------------------------------------


def test_banned_phrase_is_absent_from_every_label_constant():
    assert pr.BANNED_PHRASE == "no relationship"
    for label in (pr.LABEL_SIGNIFICANT, pr.LABEL_NOT_DETERMINED, pr.LABEL_EXCLUDED):
        assert pr.BANNED_PHRASE not in label.lower()
    assert len({pr.LABEL_SIGNIFICANT, pr.LABEL_NOT_DETERMINED, pr.LABEL_EXCLUDED}) == 3
    assert pr.LABEL_NOT_DETERMINED == "not determined"


def test_the_standing_sentence_is_not_typed_in_the_module():
    source = (Path(pr.__file__)).read_text(encoding="utf-8")
    assert "has not been shown to forecast" not in source  # lives only in disclaimer.toml (D-17)


# ---- effective sample size --------------------------------------------------------------------------


@pytest.mark.parametrize("h", [1, 3, 6, 12])
def test_n_eff_equals_the_overlap_formula_for_a_planted_ar1(h):
    rho = 0.94
    acf = [rho**k for k in range(1, h)]
    want = 1.0 / (1.0 + 2.0 * sum(rho**k * (1.0 - k / h) for k in range(1, h)))
    got = pr.n_eff(acf, h)
    assert got == pytest.approx(want, abs=1e-12)
    if h == 1:
        assert got == 1.0
    else:
        assert 0.0 < got < 1.0
    with pytest.raises(ValueError):
        pr.n_eff(acf[:-1] if h > 1 else [], h + 1)


# ---- power curve and minimum detectable correlation ---------------------------------------------------


def test_power_curve_equals_the_loop_definition_and_is_near_the_size_at_zero():
    x, f_star = _planted_cell()
    s0 = pr.null_r_sd(x, f_star)
    crit = float(np.sort(np.abs(_corr_rows(x, f_star)) / s0)[math.ceil(0.95 * (f_star.shape[0] + 1)) - 1])
    crit *= 1.0 + 1e-7  # off the exact order statistic, so a last-digit difference cannot flip a tie
    grid = [0.0, 0.2, 0.4, 0.6, 0.8]
    got = pr.power_curve(x, f_star, s0, crit, grid)
    zx = (x - x.mean()) / x.std()
    for rho, power in zip(grid, got):
        hits = 0
        for b in range(f_star.shape[0]):
            f = f_star[b]
            zf = (f - f.mean()) / f.std()
            y = rho * zx + math.sqrt(1.0 - rho * rho) * zf
            r = float(np.corrcoef(x, y)[0, 1])
            hits += abs(r) / s0 >= crit
        assert power == pytest.approx(hits / f_star.shape[0], abs=1e-12)
    assert abs(got[0] - 0.05) < 0.02  # null data, rho 0: the size
    assert all(b >= a for a, b in zip(got, got[1:]))  # non-decreasing in rho on this planted case
    assert got[-1] > 0.9


def _corr_rows(x, f_star):
    xc = x - x.mean()
    fc = f_star - f_star.mean(axis=1, keepdims=True)
    return (fc @ xc) / np.sqrt((xc @ xc) * np.einsum("ij,ij->i", fc, fc))


def test_mdc_is_the_smallest_grid_value_reaching_the_target_or_none():
    x, f_star = _planted_cell(seed=9)
    s0 = pr.null_r_sd(x, f_star)
    crit = 2.0
    grid = [round(0.05 * i, 2) for i in range(20)]
    curve = pr.power_curve(x, f_star, s0, crit, grid)
    first = next(g for g, p in zip(grid, curve) if p >= 0.8)
    assert pr.mdc(x, f_star, s0, crit, grid=grid, target_power=0.8) == first
    assert first > 0.0
    # a critical value no correlation can reach: the target is never reached
    assert pr.mdc(x, f_star, s0, 1e9, grid=grid, target_power=0.8) is None
    # a stricter target cannot give a smaller value
    stricter = pr.mdc(x, f_star, s0, crit, grid=grid, target_power=0.95)
    assert stricter is None or stricter >= first


def test_power_curve_refuses_bad_input():
    x, f_star = _planted_cell(resamples=50)
    with pytest.raises(ValueError):
        pr.power_curve(x[:2], f_star[:, :2], 0.1, 2.0, [0.0])
    with pytest.raises(ValueError):
        pr.power_curve(x, f_star[:, :-1], 0.1, 2.0, [0.0])
    with pytest.raises(ValueError):
        pr.power_curve(x, f_star, 0.0, 2.0, [0.0])
    with pytest.raises(ValueError):
        pr.power_curve(np.ones(60), f_star, 0.1, 2.0, [0.0])
    flat = f_star.copy()
    flat[3] = 0.5
    with pytest.raises(ValueError):
        pr.power_curve(x, flat, 0.1, 2.0, [0.0])


# ---- labels --------------------------------------------------------------------------------------------


def test_label_cell_branches():
    # significant at the family level wins whatever the interval says
    assert pr.label_cell(0.03, 0.04, [-0.9, 0.9], 0.3) == pr.LABEL_SIGNIFICANT
    assert pr.label_cell(0.04, 0.04, [0.1, 0.2], None) == pr.LABEL_SIGNIFICANT  # boundary: p <= alpha
    # not significant, the whole interval strictly inside (-mdc, mdc): effects excluded
    assert pr.label_cell(0.5, 0.04, [-0.10, 0.12], 0.3) == pr.LABEL_EXCLUDED
    # not significant, the interval reaches the mdc: not determined (touching the edge is not inside)
    assert pr.label_cell(0.5, 0.04, [-0.10, 0.3], 0.3) == pr.LABEL_NOT_DETERMINED
    assert pr.label_cell(0.5, 0.04, [-0.4, 0.2], 0.3) == pr.LABEL_NOT_DETERMINED
    # no mdc reached: never excluded
    assert pr.label_cell(0.5, 0.04, [-0.01, 0.01], None) == pr.LABEL_NOT_DETERMINED
    for p, ci, m in ((0.03, [-1.0, 1.0], 0.3), (0.5, [-0.1, 0.1], 0.3), (0.5, [-0.4, 0.4], 0.3), (0.5, [0.0, 0.0], None)):
        assert pr.BANNED_PHRASE not in pr.label_cell(p, 0.04, ci, m).lower()
    with pytest.raises(ValueError):
        pr.label_cell(0.5, 0.04, [0.2, -0.2], 0.3)
    with pytest.raises(ValueError):
        pr.label_cell(0.5, 0.04, [0.2], 0.3)


# ---- evidence bar --------------------------------------------------------------------------------------


def _is(cell_id, adjusted_p, r, family="P", target="us", h=3):
    return {"cell_id": cell_id, "family": family, "target": target, "h": h, "lag": 0, "predictor": "level", "r": r, "adjusted_p": adjusted_p}


def _oos(cell_id, one_sided_p, r, family="P", target="us", h=3):
    return {"cell_id": cell_id, "family": family, "target": target, "h": h, "lag": 0, "predictor": "level", "r": r, "adjusted_p": 0.5, "one_sided_p": one_sided_p}


def _bar(is_cells, oos_cells):
    return pr.evidence_bar(is_cells, oos_cells, family="P", family_alpha=0.04, oos_alpha=0.05)


def test_no_survivor_means_the_bar_is_not_met():
    bar = _bar([_is("a", 0.2, 0.3), _is("b", 0.9, -0.1)], [_oos("a", 0.001, 0.4), _oos("b", 0.001, -0.4)])
    assert bar["family"] == "P"
    assert bar["survivors"] == [] and bar["passing"] == [] and bar["met"] is False
    assert bar["threshold"] is None and bar["kept_sign"] == {} and bar["oos_p"] == {}


def test_a_sign_flip_out_of_sample_means_the_bar_is_not_met():
    bar = _bar([_is("a", 0.01, 0.3)], [_oos("a", 0.001, -0.4)])
    assert bar["survivors"] == ["a"] and bar["kept_sign"] == {"a": False}
    assert bar["passing"] == [] and bar["met"] is False
    # an out-of-sample r of exactly zero does not keep the sign either
    assert _bar([_is("a", 0.01, 0.3)], [_oos("a", 0.001, 0.0)])["met"] is False


def test_two_survivors_split_the_out_of_sample_level_and_only_the_second_passes():
    bar = _bar(
        [_is("a", 0.01, 0.3), _is("b", 0.02, -0.35), _is("c", 0.5, 0.1)],
        [_oos("a", 0.03, 0.2), _oos("b", 0.01, -0.3), _oos("c", 0.0001, 0.5)],
    )
    assert bar["survivors"] == ["a", "b"]
    assert bar["threshold"] == pytest.approx(0.025)
    assert bar["kept_sign"] == {"a": True, "b": True}
    assert bar["oos_p"] == {"a": 0.03, "b": 0.01}
    assert [c["cell_id"] for c in bar["passing"]] == ["b"]
    assert bar["met"] is True
    assert bar["passing"][0]["r"] == -0.35 and bar["passing"][0]["h"] == 3 and bar["passing"][0]["target"] == "us"


def test_one_survivor_uses_the_whole_out_of_sample_level():
    assert _bar([_is("a", 0.01, 0.3)], [_oos("a", 0.05, 0.2)])["met"] is True
    assert _bar([_is("a", 0.01, 0.3)], [_oos("a", 0.0501, 0.2)])["met"] is False


def test_the_bar_is_the_primary_family_only():
    with pytest.raises(ValueError):
        pr.evidence_bar([_is("a", 0.01, 0.3, family="S1")], [_oos("a", 0.01, 0.3, family="S1")], family="P", family_alpha=0.04, oos_alpha=0.05)
    with pytest.raises(ValueError):
        pr.evidence_bar([_is("a", 0.01, 0.3)], [_oos("a", 0.01, 0.3, family="S2")], family="P", family_alpha=0.04, oos_alpha=0.05)
    with pytest.raises(ValueError):
        pr.evidence_bar([_is("a", 0.01, 0.3)], [_oos("a", 0.01, 0.3)], family="S1", family_alpha=0.008, oos_alpha=0.05)
    with pytest.raises(ValueError):  # a survivor with no out-of-sample cell is an error, never a silent fail
        _bar([_is("a", 0.01, 0.3)], [_oos("zz", 0.01, 0.3)])


# ---- wording -----------------------------------------------------------------------------------------


def test_wording_returns_the_standing_sentence_unchanged_when_the_bar_is_not_met():
    bar = _bar([_is("a", 0.2, 0.3)], [_oos("a", 0.001, 0.4)])
    got = pr.proposed_wording(bar, standing=PLANTED_STANDING, template=PLANTED_TEMPLATE, target_labels=LABELS)
    assert got == PLANTED_STANDING and got.encode() == PLANTED_STANDING.encode()
    # a bar that is not met returns standing even with a template that would not format
    assert pr.proposed_wording(bar, standing=PLANTED_STANDING, template="{nope}", target_labels={}) == PLANTED_STANDING


def test_wording_fills_the_template_for_every_passing_cell_deterministically():
    bar = _bar(
        [_is("a", 0.01, -0.35, target="us", h=3), _is("b", 0.02, 0.4, target="jp", h=12)],
        [_oos("a", 0.01, -0.3, target="us", h=3), _oos("b", 0.002, 0.3, target="jp", h=12)],
    )
    assert bar["met"] is True and len(bar["passing"]) == 2
    first = pr.proposed_wording(bar, standing=PLANTED_STANDING, template=PLANTED_TEMPLATE, target_labels=LABELS)
    second = pr.proposed_wording(bar, standing=PLANTED_STANDING, template=PLANTED_TEMPLATE, target_labels=LABELS)
    assert first == second
    parts = first.split("; ")
    assert parts[0] == "the index level was followed by lower 3-month French US (a stand-in for the S&P 500) returns"
    assert parts[1] == "the index level was followed by higher 12-month French Japan returns"
    assert PLANTED_STANDING not in first
    assert pr.BANNED_PHRASE not in first.lower()


def test_wording_refuses_an_unknown_target_label_or_a_banned_phrase():
    bar = _bar([_is("a", 0.01, 0.35)], [_oos("a", 0.01, 0.3)])
    with pytest.raises(ValueError):
        pr.proposed_wording(bar, standing=PLANTED_STANDING, template=PLANTED_TEMPLATE, target_labels={"jp": "x"})
    with pytest.raises(ValueError):
        pr.proposed_wording(bar, standing=PLANTED_STANDING, template="there is " + pr.BANNED_PHRASE + " {direction}", target_labels=LABELS)
    broken = dict(bar, passing=[])
    with pytest.raises(ValueError):
        pr.proposed_wording(broken, standing=PLANTED_STANDING, template=PLANTED_TEMPLATE, target_labels=LABELS)
