"""Tests of the validation panel and of the family runner (D-08, D-10, D-13; T-3-30, T-3-31).

The panel tests read the frozen files (loading and cell construction only: no statistic of the index
against a return is computed on the real panel here). The runner tests use PLANTED synthetic panels built
in this file; the real panel is never run through the runner in this plan. Research tooling, not the
``gli`` package (K36).
"""

from __future__ import annotations

import json
import shutil
from datetime import date

import alignment
import pytest
import returns_loader
from validate import panel as vp

PROTOCOL = "research/phase2/protocol.toml"
FREEZE = "research/phase2/inputs/returns_freeze.json"
CSV = "research/phase2/inputs/returns_monthly.csv"
METHODOLOGY = "methodology/gli-v1.0.toml"
HISTORY = "tests/golden/gli-v1.0/real/expected_monthly.csv"
FROZEN_FILES = (PROTOCOL, PROTOCOL + ".sha256", HISTORY, FREEZE, CSV, METHODOLOGY, METHODOLOGY + ".sha256")


# ---- the real panel (loading and cells only) ---------------------------------------------------


@pytest.fixture(scope="module")
def real(repo_root):
    return vp.load_panel(repo_root)


@pytest.fixture()
def copy_root(repo_root, tmp_path):
    for rel in FROZEN_FILES:
        target = tmp_path / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(repo_root / rel, target)
    return tmp_path


def test_the_unmodified_copy_loads(copy_root):
    assert vp.load_panel(copy_root).end_month


def test_a_protocol_whose_bytes_differ_from_its_hash_is_refused(copy_root):
    with open(copy_root / PROTOCOL, "ab") as handle:
        handle.write(b"# edited\n")
    with pytest.raises(ValueError, match="protocol.toml"):
        vp.load_panel(copy_root)


def test_a_history_that_differs_from_the_pinned_digest_is_refused(copy_root):
    with open(copy_root / HISTORY, "ab") as handle:
        handle.write(b"\n")
    with pytest.raises(ValueError, match="expected_monthly.csv"):
        vp.load_panel(copy_root)


def test_a_freeze_recording_another_protocol_digest_is_refused(copy_root):
    path = copy_root / FREEZE
    data = json.loads(path.read_text(encoding="utf-8"))
    data["protocol_sha256"] = "0" * 64
    path.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    with pytest.raises(ValueError, match="returns_freeze.json"):
        vp.load_panel(copy_root)


def test_a_return_series_that_differs_from_the_freeze_digest_is_refused(copy_root):
    with open(copy_root / CSV, "ab") as handle:
        handle.write(b"\n")
    with pytest.raises(ValueError, match="returns_monthly.csv"):
        vp.load_panel(copy_root)


def test_a_methodology_that_differs_from_its_hash_is_refused(copy_root):
    with open(copy_root / METHODOLOGY, "ab") as handle:
        handle.write(b"\n")
    with pytest.raises(ValueError, match="gli-v1.0.toml"):
        vp.load_panel(copy_root)


def test_the_panel_has_the_frozen_shape(real):
    assert len(real.print_months) == 153
    assert (real.print_months[0], real.print_months[-1]) == ("2014-01", "2026-09")
    assert real.months[0] == "2013-12" and real.months[-1] == real.end_month == real.freeze["end_month"]
    assert real.monthly.shape == (len(real.months), 7) == (real.freeze["months"], 7)
    header = (real.protocol["construction"]["first_month"],) + returns_loader.TARGET_IDS
    assert header[0] == real.months[0]
    assert [t["id"] for t in real.protocol["targets"]] == list(returns_loader.TARGET_IDS)
    level = real.predictors["level"]
    assert list(level) == real.print_months
    assert list(real.predictors["d1"]) == real.print_months[1:]
    assert list(real.predictors["d3"]) == real.print_months[3:]
    assert list(real.predictors["d6"]) == real.print_months[6:]
    assert real.predictors["d3"]["2020-06"] == pytest.approx(level["2020-06"] - level["2020-03"], abs=1e-12)
    assert real.freeze_sha256 and real.protocol_sha256 == real.freeze["protocol_sha256"]


def test_the_columns_follow_the_csv_in_target_order(real, repo_root):
    lines = (repo_root / CSV).read_text(encoding="utf-8").splitlines()
    assert lines[0].split(",") == ["month", *returns_loader.TARGET_IDS]
    last = lines[-1].split(",")
    assert last[0] == real.end_month
    assert [float(v) for v in last[1:]] == [float(v) for v in real.monthly[-1]]


def test_the_panel_refuses_a_wrong_shape(real):
    import dataclasses

    with pytest.raises(ValueError):
        dataclasses.replace(real, monthly=real.monthly[:, :3])
    with pytest.raises(ValueError):
        dataclasses.replace(real, end_month="2026-08")


def test_every_preliminary_date_precedes_the_first_admissible_return_month(real, monkeypatch):
    vp.check_information_set(real)
    dates = vp.preliminary_dates(real)
    assert len(dates) == 153
    for month, day in dates.items():
        assert day < date(int(alignment.month_add(month, 2)[:4]), int(alignment.month_add(month, 2)[5:7]), 1)
    monkeypatch.setattr(alignment, "preliminary_date", lambda month, params: date(2100, 1, 1))
    with pytest.raises(ValueError, match="Preliminary date"):
        vp.check_information_set(real)


@pytest.mark.parametrize("split", vp.SPLITS)
def test_the_family_cell_counts(real, split):
    assert len(vp.family_cells(real, "P", split)) == 28
    assert len(vp.family_cells(real, "S1", split)) == 84
    assert len(vp.family_cells(real, "S2", split)) == 672


def test_cell_ids_follow_the_convention(real):
    ids = [c.cell_id for c in vp.family_cells(real, "P", "full")]
    assert ids[0] == "P|french_us|h1|l0|level"
    assert len(set(ids)) == 28
    assert {i.split("|")[1] for i in ids} == set(returns_loader.TARGET_IDS)
    s2 = [c.cell_id for c in vp.family_cells(real, "S2", "full")]
    assert len(set(s2)) == 672 and "S2|btc_coinmetrics|h12|l6|d6" in s2


@pytest.mark.parametrize("family, split", [("P", s) for s in vp.SPLITS] + [("S1", "full"), ("S2", "in_sample_purged"), ("S2", "out_of_sample"), ("S2", "full")])
def test_every_window_starts_at_m_plus_2_plus_lag_inside_the_span_and_after_the_preliminary_date(real, family, split):
    span = vp.split_span(real, split)
    dates = vp.preliminary_dates(real)
    for spec in vp.cell_specs(real, family, split):
        cell = spec.cell
        assert cell.x.size == len(spec.prints) == cell.offsets.size
        for month, offset in zip(spec.prints, cell.offsets):
            row = span.first_row + int(offset) + cell.lag
            first_window_month = real.months[row]
            assert first_window_month == alignment.month_add(month, 2 + cell.lag)  # M+2+lag, never M or M+1
            assert first_window_month >= alignment.month_add(month, 2)
            last_row = row + cell.h - 1
            assert row >= span.first_row and last_row <= span.last_row
            assert real.months[last_row] <= real.end_month
            first_day = date(int(first_window_month[:4]), int(first_window_month[5:7]), 1)
            assert dates[month] < first_day


def test_the_span_is_shared_by_the_families_of_a_split(real):
    for split in vp.SPLITS:
        span = vp.split_span(real, split)
        firsts, lasts = [], []
        for family in ("P", "S1", "S2"):
            for spec in vp.cell_specs(real, family, split):
                cell = spec.cell
                firsts.append(span.first_row + int(cell.offsets.min()) + cell.lag)
                lasts.append(span.first_row + int(cell.offsets.max()) + cell.lag + cell.h - 1)
        assert min(firsts) == span.first_row and max(lasts) == span.last_row
        assert vp.split_span(real, split) == span


def test_the_decision_split_counts_follow_the_protocol_rules(real):
    rules = real.protocol["splits"]
    for lag in (0, 3):
        for h in (1, 3, 6, 12):
            counts = alignment.counts(real.print_months, lag, h, real.end_month, is_end=rules["is_end"], oos_start=rules["oos_start"])
            assert len(vp.split_prints(real, "full", lag, h)) == counts["full"]
            assert len(vp.split_prints(real, "in_sample_purged", lag, h)) == counts["in_sample_purged"]
            assert len(vp.split_prints(real, "out_of_sample", lag, h)) == counts["out_of_sample"]
            assert len(vp.split_prints(real, "in_sample_unpurged", lag, h)) == counts["in_sample_unpurged"]
    p = {s: [len(c.x) for c in vp.family_cells(real, "P", s) if c.cell_id.startswith("P|french_us|")] for s in vp.SPLITS}
    assert p["full"] == [151, 149, 146, 140]
    assert p["in_sample_purged"] == [58, 56, 53, 47]
    assert p["out_of_sample"] == [91, 89, 86, 80]


def test_the_descriptive_splits_follow_the_subsample_rules(real):
    lo, hi = real.protocol["subsamples"]["exclude"]
    full = vp.split_prints(real, "full", 0, 1)
    assert [m for m in full if m < lo] == vp.split_prints(real, "before_distortion", 0, 1)
    assert [m for m in full if m >= lo] == vp.split_prints(real, "from_distortion", 0, 1)
    ex = vp.split_prints(real, "full_ex_distortion", 0, 1)
    assert ex == [m for m in full if not lo <= m <= hi] and len(ex) < len(full)
    oos_ex = vp.split_prints(real, "out_of_sample_ex_distortion", 0, 1)
    assert oos_ex == [m for m in vp.split_prints(real, "out_of_sample", 0, 1) if not lo <= m <= hi]
    unpurged = vp.split_prints(real, "in_sample_unpurged", 0, 12)
    assert unpurged and max(unpurged) <= real.protocol["splits"]["is_end"]
    assert len(unpurged) > len(vp.split_prints(real, "in_sample_purged", 0, 12))
    with pytest.raises(ValueError):
        vp.split_prints(real, "no_such_split", 0, 1)


def test_an_unknown_family_is_refused(real):
    with pytest.raises(ValueError):
        vp.family_cells(real, "Q", "full")


def test_autocorrelations():
    assert vp.autocorrelations([1, 2, 3, 4, 5], 2) == pytest.approx([0.4, -0.1])
    with pytest.raises(ValueError):
        vp.autocorrelations([1.0, 1.0, 1.0, 1.0], 2)
    with pytest.raises(ValueError):
        vp.autocorrelations([1.0, 2.0], 3)


# ---- the runner, on PLANTED synthetic panels only ----------------------------------------------------------------

import dataclasses  # noqa: E402
import random  # noqa: E402
import re  # noqa: E402
from pathlib import Path  # noqa: E402

import inference  # noqa: E402
import numpy as np  # noqa: E402
import power_rules  # noqa: E402
from validate import run as vr  # noqa: E402

PLANTED_TARGET = "french_japan"
SMALL = 999


def planted_panel(real, *, seed=11, plant=False, strength=1.5, oos_sign=1.0):
    """The frozen panel's structure (months, prints, protocol) filled with synthetic data.

    Predictor: an AR(1) level over the real print months. Returns: independent noise. With ``plant`` the
    return of month M+2 of one target gets ``strength`` noise standard deviations times the standardised
    level of print M (sign flipped from the out-of-sample start by ``oos_sign``).
    """
    rng = random.Random(seed)
    level, x = {}, 0.0
    for month in real.print_months:
        x = 0.94 * x + rng.gauss(0.0, 0.34)
        level[month] = 50.0 + 10.0 * x
    predictors = {"level": level}
    for pid in real.protocol["predictors"]["ids"][1:]:
        k = int(pid[1:])
        predictors[pid] = {m: level[m] - level[alignment.month_add(m, -k)] for m in real.print_months if alignment.month_add(m, -k) in level}
    sd = 0.05
    monthly = np.array([[rng.gauss(0.0, sd) for _ in range(7)] for _ in real.months])
    if plant:
        column = returns_loader.TARGET_IDS.index(PLANTED_TARGET)
        values = np.array(list(level.values()))
        mean, spread = values.mean(), values.std()
        oos_start = real.protocol["splits"]["oos_start"]
        for month in real.print_months:
            target_month = alignment.month_add(month, 2)
            if target_month in real.months:
                z = (level[month] - mean) / spread
                sign = 1.0 if month < oos_start else oos_sign
                monthly[real.months.index(target_month), column] += sign * strength * sd * z
    return dataclasses.replace(real, predictors=predictors, monthly=monthly, freeze={})


@pytest.fixture(scope="module")
def planted(real):
    return planted_panel(real, plant=True)


@pytest.fixture(scope="module")
def null_panel(real):
    return planted_panel(real, seed=5, plant=False)


@pytest.fixture(scope="module")
def planted_full(planted):
    return vr.run_family(planted, "P", "full", resamples=SMALL, power_resamples=399)


CELL_KEYS = {
    "cell_id", "family", "target", "h", "lag", "predictor", "n", "first_print", "last_print", "r", "slope_per_10", "r2",
    "hodrick", "newey_west", "raw_p", "adjusted_p", "holm_p", "bh_q", "sd_null", "mdc_family", "mdc_single", "label",
}  # fmt: skip


def test_the_result_has_the_documented_keys_and_cell_columns(planted_full):
    assert set(planted_full) == {"family", "split", "alpha", "critical_value", "n_cells", "survivors", "block", "resamples", "seed", "undefined", "cells"}
    assert planted_full["n_cells"] == len(planted_full["cells"]) == 28
    assert planted_full["family"] == "P" and planted_full["split"] == "full" and planted_full["undefined"] == 0
    for cell in planted_full["cells"]:
        assert set(cell) - {"spearman"} == CELL_KEYS
        assert ("spearman" in cell) == (cell["target"] == "btc_coinmetrics")
        assert cell["r2"] == pytest.approx(cell["r"] ** 2)
        assert set(cell["hodrick"]) >= {"beta", "se", "t", "ci_beta", "r", "ci_r"} and set(cell["newey_west"]) >= {"beta", "se", "t", "ci_r", "maxlags"}
        assert 0.0 < cell["raw_p"] <= 1.0 and cell["adjusted_p"] >= cell["raw_p"] - 1e-12
        assert cell["holm_p"] >= cell["raw_p"] - 1e-12 and 0.0 < cell["bh_q"] <= 1.0
    json.dumps(planted_full)  # plain types only


def test_a_planted_cell_is_the_survivor_and_labelled_significant(planted_full):
    planted_id = f"P|{PLANTED_TARGET}|h1|l0|level"
    assert planted_id in planted_full["survivors"]
    by_id = {c["cell_id"]: c for c in planted_full["cells"]}
    assert by_id[planted_id]["label"] == power_rules.LABEL_SIGNIFICANT and by_id[planted_id]["r"] > 0.5
    for cell in planted_full["cells"]:
        survivor = cell["cell_id"] in planted_full["survivors"]
        assert (cell["label"] == power_rules.LABEL_SIGNIFICANT) == survivor
        if cell["target"] != PLANTED_TARGET:
            assert not survivor
            assert cell["label"] in (power_rules.LABEL_NOT_DETERMINED, power_rules.LABEL_EXCLUDED)


def test_the_power_columns_are_on_the_grid_and_the_family_level_is_not_easier_than_the_single_cell(planted_full, real):
    grid = {float(g) for g in real.protocol["power"]["grid"]}
    for cell in planted_full["cells"]:
        for key in ("mdc_family", "mdc_single"):
            assert cell[key] is None or cell[key] in grid
        if cell["mdc_family"] is not None:
            assert cell["mdc_single"] is not None and cell["mdc_family"] >= cell["mdc_single"]


def test_a_planted_null_panel_has_no_survivor_and_never_the_banned_phrase(null_panel):
    result = vr.run_family(null_panel, "P", "full", resamples=SMALL, power_resamples=399)
    assert result["survivors"] == []
    for cell in result["cells"]:
        assert cell["label"] in (power_rules.LABEL_NOT_DETERMINED, power_rules.LABEL_EXCLUDED)
    assert power_rules.BANNED_PHRASE not in json.dumps(result).lower()


def test_two_calls_with_the_same_arguments_are_identical(planted):
    first = vr.run_family(planted, "P", "in_sample_purged", resamples=199, power_resamples=99)
    second = vr.run_family(planted, "P", "in_sample_purged", resamples=199, power_resamples=99)
    assert first == second
    other = vr.run_family(planted, "P", "in_sample_purged", resamples=199, seed=7, power=False)
    assert other["seed"] == 7
    assert [c["raw_p"] for c in other["cells"]] != [c["raw_p"] for c in first["cells"]]


def test_block_resamples_and_seed_default_to_the_protocol_and_can_be_overridden(planted, real):
    null = real.protocol["null"]
    default = vr.run_family(planted, "P", "in_sample_purged", power=False)
    assert (default["block"], default["resamples"], default["seed"]) == (null["block"], null["resamples"], null["seed"])
    assert default["alpha"] == real.protocol["families"]["P"]["alpha"]
    changed = vr.run_family(planted, "P", "in_sample_purged", block=3, resamples=99, seed=1, power=False)
    assert (changed["block"], changed["resamples"], changed["seed"]) == (3, 99, 1)
    assert all(c["mdc_family"] is None and c["mdc_single"] is None for c in changed["cells"])
    assert all(c["label"] in (power_rules.LABEL_SIGNIFICANT, power_rules.LABEL_NOT_DETERMINED) for c in changed["cells"])


def test_newey_west_maxlags_is_the_larger_of_the_horizon_and_the_change_length(planted):
    result = vr.run_family(planted, "S1", "in_sample_purged", resamples=99, power=False)
    assert result["n_cells"] == 84
    for cell in result["cells"]:
        d = 0 if cell["predictor"] == "level" else int(cell["predictor"][1:])
        assert cell["newey_west"]["maxlags"] == max(cell["h"], d)
    levels = vr.run_family(planted, "P", "in_sample_purged", resamples=99, power=False)
    assert all(c["newey_west"]["maxlags"] == c["h"] for c in levels["cells"])


def test_the_shared_power_draws_equal_the_engines_null_forward_sums(planted, real):
    split = "in_sample_purged"
    span = vp.split_span(planted, split)
    monthly = planted.monthly[span.first_row : span.last_row + 1]
    power = real.protocol["power"]
    block = real.protocol["null"]["block"]
    cum = vr._power_forward_sums(monthly, block, 60, power["seed"])
    for cell in vp.family_cells(planted, "P", split)[:6]:
        mine = vr._forward_sum_draws(cum, cell)
        theirs = inference.null_forward_sums(monthly, cell, block=block, resamples=60, seed=power["seed"])
        assert np.array_equal(mine, theirs), cell.cell_id


def test_the_runner_refuses_resamples_with_no_correlation(planted):
    constant = dataclasses.replace(planted, monthly=np.zeros_like(planted.monthly))
    with pytest.raises(ValueError):
        vr.run_family(constant, "P", "in_sample_purged", resamples=20, power=False)


# ---- the evidence bar --------------------------------------------------------------------------------------------------


def test_a_planted_consistent_relationship_meets_the_bar(real):
    panel = planted_panel(real, plant=True, oos_sign=1.0)
    bar = vr.run_evidence_bar(panel, resamples=SMALL)
    planted_id = f"P|{PLANTED_TARGET}|h1|l0|level"
    assert bar["met"] and planted_id in bar["survivors"] and planted_id in bar["kept_sign"]
    assert bar["kept_sign"][planted_id] and bar["oos_r"][planted_id] > 0.0
    assert bar["threshold"] == pytest.approx(real.protocol["evidence_bar"]["oos_alpha"] / len(bar["survivors"]))
    assert all(cid.startswith("P|") for cid in bar["survivors"]) and bar["family"] == "P"
    assert set(bar["oos_r"]) == set(bar["survivors"])
    assert planted_id in [c["cell_id"] for c in bar["passing"]]


def test_a_planted_relationship_that_flips_sign_out_of_sample_does_not_meet_the_bar(real):
    panel = planted_panel(real, plant=True, oos_sign=-1.0)
    bar = vr.run_evidence_bar(panel, resamples=SMALL)
    planted_id = f"P|{PLANTED_TARGET}|h1|l0|level"
    assert planted_id in bar["survivors"]  # it survives in sample
    assert bar["kept_sign"][planted_id] is False and bar["oos_r"][planted_id] < 0.0
    assert not bar["met"] and bar["passing"] == []


def test_a_planted_null_panel_has_no_survivors_so_the_bar_is_not_met(null_panel):
    bar = vr.run_evidence_bar(null_panel, resamples=SMALL)
    assert bar["survivors"] == [] and bar["threshold"] is None and not bar["met"] and bar["oos_r"] == {}


def test_secondary_family_cells_are_refused_by_the_evidence_bar_rules(planted):
    s1 = vr.run_family(planted, "S1", "in_sample_purged", resamples=99, power=False)
    with pytest.raises(ValueError, match="primary family"):
        power_rules.evidence_bar(s1["cells"], s1["cells"], family_alpha=0.05, oos_alpha=0.05)


def test_the_runner_module_types_no_protocol_number():
    text = Path(vr.__file__).read_text(encoding="utf-8")
    assert not re.search(r"20000|20261118|0\.04\b", text)
    assert text.count("def run_family") == 1 and text.count("def run_evidence_bar") == 1
