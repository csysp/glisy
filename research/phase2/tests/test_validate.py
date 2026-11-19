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
