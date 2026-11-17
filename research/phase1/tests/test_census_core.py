"""History census for the non-China inputs (D-06, D-07, D-25, D-26).

The real-file cases recompute the census from the inputs files and the evidence files
in a deliberately plain way (dictionaries of month counts) and compare it with
``research/phase1/inputs/census_core.json``. The synthetic cases run
``census_core.build_census`` on small temporary inputs so the stop rule is tested in
both directions. Plan 02-03 owns the ``cn_*`` files and the China census; nothing
here reads them.
"""

from __future__ import annotations

import datetime as dt
import json
from collections import Counter
from pathlib import Path

import pytest

import census_core
from liqio import inputs

ROOT = Path(__file__).resolve().parents[3]
INPUTS = ROOT / "research" / "phase1" / "inputs"
EVIDENCE = ROOT / "research" / "phase1" / "evidence"
CENSUS = INPUTS / "census_core.json"
MIN_OBS = {"monthly": 1, "weekly": 4, "daily": 15}


def months_between(first, last):
    """Every ``YYYY-MM`` from ``first`` to ``last`` inclusive."""
    y, m = int(first[:4]), int(first[5:])
    out = []
    while f"{y:04d}-{m:02d}" <= last:
        out.append(f"{y:04d}-{m:02d}")
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    return out


def previous_month(month):
    y, m = int(month[:4]), int(month[5:])
    return f"{y - 1:04d}-12" if m == 1 else f"{y:04d}-{m - 1:02d}"


def written_series():
    return sorted(p.stem for p in INPUTS.glob("*.csv") if not p.stem.startswith("cn_"))


@pytest.fixture(scope="module")
def census():
    assert CENSUS.is_file(), "census_core.json has not been written"
    return json.loads(CENSUS.read_text(encoding="utf-8"))


def entry(census, series_id):
    return next(e for e in census["inputs"] if e["series_id"] == series_id)


def monthly_counts(series_id):
    return Counter(d[:7] for d, _ in inputs.read_series(series_id))


# -- real files -----------------------------------------------------------------


def test_the_file_is_json_with_the_planned_keys(census):
    raw = CENSUS.read_text(encoding="utf-8")
    assert raw == json.dumps(census, indent=2, sort_keys=True) + "\n"
    assert set(census) == {
        "census", "generated_utc", "vintage", "requests", "inputs", "history_end_core", "stop_rule",
    }
    assert census["census"] == "core" and census["vintage"] == "current vintage"


def test_one_entry_per_series_written_by_this_plan(census):
    assert sorted(e["series_id"] for e in census["inputs"]) == written_series()
    assert not any(e["series_id"].startswith("cn_") for e in census["inputs"])


def test_first_last_and_count_equal_the_inputs_file(census):
    for e in census["inputs"]:
        rows = inputs.read_series(e["series_id"])
        assert (e["first"], e["last"], e["count"]) == (rows[0][0], rows[-1][0], len(rows))
        prov = inputs.read_provenance(e["series_id"])
        assert e["role"] == prov["role"] and e["unit"] == prov["unit"]
        assert e["frequency"] == prov["frequency"] and e["copyright_tag"] == prov["copyright_tag"]


def test_missing_needed_months_recompute_from_the_files(census):
    for e in census["inputs"]:
        counts = monthly_counts(e["series_id"])
        minimum = census_core.MIN_OBS_OVERRIDE.get(e["series_id"], MIN_OBS[e["frequency"]])
        last_month = e["last"][:7]
        if e["role"] == "input":
            start = "2003-01"
            end = last_month if e["frequency"] == "monthly" else previous_month(last_month)
        else:
            start = max(e["first"][:7], "2003-01")
            end = last_month if e["frequency"] == "monthly" else previous_month(last_month)
        expected = [m for m in months_between(start, end) if counts.get(m, 0) < minimum]
        assert e["missing_months_needed"] == expected, e["series_id"]
        assert e["observations_per_month_min"] >= minimum or e["role"] != "input", e["series_id"]


def test_japan_m2_first_quarter_is_a_documented_gap_not_a_missing_month(census):
    e = entry(census, "jp_m2")
    gaps = e["documented_gaps"]
    assert [g["months"] for g in gaps] == [["2003-01", "2003-02", "2003-03"]]
    assert "M2+CDs" in gaps[0]["fill"] and gaps[0]["flag"] == "definition_step"
    assert any("D-26" in n for n in e["notes"])
    assert e["missing_months_needed"] == []


def test_stop_rule_follows_the_role_input_series(census):
    missing = {
        e["series_id"]: e["missing_months_needed"]
        for e in census["inputs"]
        if e["role"] == "input" and e["missing_months_needed"]
    }
    assert census["stop_rule"]["triggered"] is bool(missing)
    reasons = " ".join(census["stop_rule"]["reasons"])
    for series_id, months in missing.items():
        assert series_id in reasons and months[0] in reasons
    if not missing:
        assert census["stop_rule"]["reasons"] == []


def test_variant_and_mode_fx_series_never_trigger_the_stop(census):
    for e in census["inputs"]:
        if e["role"] != "input":
            assert e["series_id"] not in " ".join(census["stop_rule"]["reasons"])


def test_history_end_core_is_the_last_month_complete_for_every_role_input_series(census):
    ends = []
    for e in census["inputs"]:
        if e["role"] != "input":
            continue
        rows = inputs.read_series(e["series_id"])
        counts = monthly_counts(e["series_id"])
        last = rows[-1][0]
        if e["frequency"] == "monthly":
            ends.append(last[:7])
            continue
        month = last[:7]
        if e["frequency"] == "weekly":
            day = dt.date.fromisoformat(last)
            nxt = day + dt.timedelta(days=7)
            complete_edge = nxt.month != day.month  # the last Wednesday or Friday of its month
        else:
            complete_edge = False
        ends.append(month if complete_edge and counts[month] >= MIN_OBS[e["frequency"]] else previous_month(month))
    assert census["history_end_core"] == min(ends)


def test_request_counts_match_the_evidence_files(census):
    own = {}
    for family in ("fred", "nyfed", "ecb", "boj"):
        own[family] = sum(
            1
            for line in (EVIDENCE / f"{family}.jsonl").read_text("utf-8").splitlines()
            if line.strip() and json.loads(line)["kind"] == "call"
        )
    req = census["requests"]
    assert req["by_family"] == own and req["total"] == sum(own.values())
    assert req["total"] <= 41 and req["share_limit"] == 41 and req["cap"] == 300
    # the phase total is counted on every evidence file at the time of the census; other
    # plans add families later, so the file may only be at or below the live count
    live = sum(
        1
        for path in EVIDENCE.glob("*.jsonl")
        for line in path.read_text("utf-8").splitlines()
        if line.strip() and json.loads(line)["kind"] == "call"
    )
    assert req["total"] <= req["phase_total"] <= live <= 300


def test_notes_carry_the_counts_the_plan_asks_for(census):
    text = " ".join(" ".join(e["notes"]) for e in census["inputs"])
    assert "Reverse Repo / Overnight" in text and "Reverse Repo / Term" in text
    assert "LAST_UPDATE" in text and "provisional" in text
    for series_id in ("DEXUSEU", "DEXJPUS"):
        assert any("blank" in n for n in entry(census, series_id)["notes"])


# -- the builder on small synthetic inputs --------------------------------------


def prov(role, frequency, flags=None):
    return {
        "input_id": "toy",
        "role": role,
        "source": "toy",
        "route_url": "https://example.org/toy",
        "fixtures": ["tests/fixtures_history/none/none.csv"],
        "unit": "toy units",
        "frequency": frequency,
        "time_basis": "toy",
        "missing_values_skipped": 0,
        "flags": flags or [],
        "copyright_tag": "toy",
        "construction": "toy",
        "vintage": "current vintage",
    }


def monthly(start_year=2003, months=48, skip=()):
    rows = []
    for i in range(months):
        year, month = start_year + i // 12, i % 12 + 1
        key = f"{year:04d}-{month:02d}"
        if key not in skip:
            rows.append((key, str(100 + i)))
    return rows


def build(tmp_path, evidence=None):
    evidence_dir = evidence or tmp_path / "evidence"
    evidence_dir.mkdir(exist_ok=True)
    return census_core.build_census(directory=str(tmp_path / "inputs"), evidence_root=str(evidence_dir))


def test_a_missing_month_in_a_role_input_series_triggers_the_stop(tmp_path):
    directory = tmp_path / "inputs"
    inputs.write_series("toy_a", monthly(skip={"2005-06"}), prov("input", "monthly"), directory=directory)
    inputs.write_series("toy_b", monthly(), prov("input", "monthly"), directory=directory)
    result = build(tmp_path)
    assert result["stop_rule"]["triggered"] is True
    assert any("toy_a" in r and "2005-06" in r for r in result["stop_rule"]["reasons"])
    assert entry(result, "toy_a")["missing_months_needed"] == ["2005-06"]
    assert result["history_end_core"] == "2006-12"


def test_a_missing_month_in_a_variant_series_does_not_trigger_the_stop(tmp_path):
    directory = tmp_path / "inputs"
    inputs.write_series("toy_a", monthly(), prov("input", "monthly"), directory=directory)
    inputs.write_series("toy_v", monthly(skip={"2005-06"}), prov("variant", "monthly"), directory=directory)
    result = build(tmp_path)
    assert result["stop_rule"] == {"reasons": [], "triggered": False}
    assert entry(result, "toy_v")["missing_months_needed"] == ["2005-06"]


def test_a_flagged_definition_step_is_a_documented_gap(tmp_path):
    directory = tmp_path / "inputs"
    flags = [
        {"obs_date": f"2003-0{m}", "flag": "definition_step", "note": "toy fill (D-26)"} for m in (1, 2)
    ]
    inputs.write_series("toy_a", monthly(), prov("input", "monthly", flags), directory=directory)
    result = build(tmp_path)
    assert entry(result, "toy_a")["documented_gaps"] == [
        {"months": ["2003-01", "2003-02"], "flag": "definition_step", "fill": "toy fill (D-26)"}
    ]
    assert result["stop_rule"]["triggered"] is False


def test_a_weekly_month_with_three_observations_is_missing(tmp_path):
    directory = tmp_path / "inputs"
    day, rows = dt.date(2003, 1, 1), []
    while day <= dt.date(2004, 12, 31):
        if not (dt.date(2003, 3, 1) <= day <= dt.date(2003, 3, 20)):  # March 2003 keeps one Wednesday
            rows.append((day.isoformat(), "5"))
        day += dt.timedelta(days=7)
    inputs.write_series("toy_w", rows, prov("input", "weekly"), directory=directory)
    result = build(tmp_path)
    assert entry(result, "toy_w")["missing_months_needed"] == ["2003-03"]
    assert result["stop_rule"]["triggered"] is True


def test_a_partial_last_weekly_month_ends_the_history_one_month_earlier(tmp_path):
    directory = tmp_path / "inputs"
    # Wednesdays from 2003-01-01 to 2004-06-09: June 2004 has only 2 of its 4 Wednesdays
    day, rows = dt.date(2003, 1, 1), []
    while day <= dt.date(2004, 6, 9):
        rows.append((day.isoformat(), "5"))
        day += dt.timedelta(days=7)
    inputs.write_series("toy_w", rows, prov("input", "weekly"), directory=directory)
    result = build(tmp_path)
    assert result["history_end_core"] == "2004-05"
    assert entry(result, "toy_w")["missing_months_needed"] == []
    # ending on the last Wednesday of the month completes that month
    rows = [r for r in rows if r[0] <= "2004-06-30"]
    while rows[-1][0] < "2004-06-30":
        nxt = dt.date.fromisoformat(rows[-1][0]) + dt.timedelta(days=7)
        if nxt.month != 6:
            break
        rows.append((nxt.isoformat(), "5"))
    inputs.write_series("toy_w", rows, prov("input", "weekly"), directory=directory)
    assert build(tmp_path)["history_end_core"] == "2004-06"
