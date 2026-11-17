"""China history census (D-06, D-07, D-08, D-25, D-33), recomputed from the inputs files,
the recorded fixtures and the evidence. Research tooling, not the gli package (K36).
"""

from __future__ import annotations

import json
import math
import re
import statistics
from decimal import Decimal
from pathlib import Path

import pytest

import census_pboc as cc
import pull_pboc as pp

ROOT = Path(__file__).resolve().parents[3]
INPUTS = ROOT / "research" / "phase1" / "inputs"
EVIDENCE = ROOT / "research" / "phase1" / "evidence"


@pytest.fixture(scope="module")
def census():
    return json.loads((INPUTS / "census_pboc.json").read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def series():
    return pp.build_series()


def read_rows(series_id):
    text = (INPUTS / f"{series_id}.csv").read_text(encoding="utf-8")
    return dict(line.split(",") for line in text.split("\n")[1:] if line)


def calls(*families):
    out = []
    for family in families:
        for line in (EVIDENCE / f"{family}.jsonl").read_text(encoding="utf-8").splitlines():
            if line.strip() and json.loads(line)["kind"] == "call":
                out.append(json.loads(line))
    return out


def test_the_census_file_is_the_current_recompute(census):
    again = json.loads(json.dumps(cc.build_census(), ensure_ascii=False))
    saved = {k: v for k, v in census.items() if k != "generated_utc"}
    again.pop("generated_utc")
    # ``requests.phase_total`` counts every plan's calls, so it moves whenever another plan makes
    # requests; it is checked against the live count in test_request_counts_equal_the_call_records.
    # Every other field, including every other ``requests`` field, must still be equal.
    saved["requests"] = {k: v for k, v in saved["requests"].items() if k != "phase_total"}
    again["requests"] = {k: v for k, v in again["requests"].items() if k != "phase_total"}
    assert again == saved


def test_top_level_keys_and_vintage(census):
    assert set(census) == {
        "census", "generated_utc", "vintage", "requests", "inputs", "tables_by_year",
        "source_chain_counts", "pboc_bis_comparison", "continuity", "definition_checks",
        "same_publisher_check", "single_source", "stop_rule",
    }
    assert census["census"] == "pboc" and census["vintage"] == "current vintage"
    assert (INPUTS / "census_pboc.json").read_bytes().endswith(b"}\n")


def test_one_entry_per_series_matching_the_inputs_files(census):
    assert set(census["inputs"]) == {"cn_m2", "cn_pboc_assets", "cn_pboc_assets_bis"}
    for series_id, entry in census["inputs"].items():
        rows = read_rows(series_id)
        assert (entry["first"], entry["last"], entry["count"]) == (min(rows), max(rows), len(rows))
        needed = pp._all_months("2003-01", max(rows))
        assert entry["missing_months_needed"] == [m for m in needed if m not in rows]
        assert entry["months_covered_from_2003_01"] == len([m for m in needed if m in rows])
        for key in ("series_id", "input_id", "role", "route_url", "unit", "frequency", "time_basis",
                    "documented_gaps", "observations_per_month_min", "copyright_tag", "notes"):
            assert key in entry


def test_bis_months_are_documented_gaps_never_missing(census):
    entry = census["inputs"]["cn_pboc_assets"]
    assert entry["missing_months_needed"] == []
    assert sum(g["count"] for g in entry["documented_gaps"]) == census["source_chain_counts"]["cn_pboc_assets"]["bis"]
    assert all("D-25" in g["fill"] for g in entry["documented_gaps"])


def test_per_year_table_status_covers_both_tables(census, series):
    latest = max(series["years"])
    assert sorted(map(int, census["tables_by_year"])) == list(range(2002, latest + 1))
    for year, row in census["tables_by_year"].items():
        for table in ("balance_sheet", "money_supply"):
            assert row[table]["state"] in {"parsed", "dead", "not linked", "not required"}, (year, table)
        if row["money_supply"]["state"] == "parsed":
            assert row["money_supply"]["values"] >= 1
    assert census["tables_by_year"]["2002"]["balance_sheet"]["state"] == "not required"


def test_source_chain_counts_match_the_provenance(census):
    for series_id in ("cn_pboc_assets", "cn_pboc_assets_bis"):
        prov = json.loads((INPUTS / f"{series_id}.provenance.json").read_text(encoding="utf-8"))
        counts = {s: list(prov["source_chain"].values()).count(s) for s in ("pboc_table", "bis")}
        assert census["source_chain_counts"][series_id] == counts


def test_pboc_bis_comparison_is_recomputed_on_every_common_month(census, series):
    comp = census["pboc_bis_comparison"]
    common = sorted(set(series["pboc_assets"]) & set(series["bis"]))
    assert comp["common_months"] == len(common) and comp["first_common"] == common[0]
    worst_abs, above = Decimal(0), []
    for month in common:
        a, b = Decimal(series["pboc_assets"][month]), Decimal(pp.bis_times_10(series["bis"][month]))
        worst_abs = max(worst_abs, abs(a - b))
        if abs(a - b) / a > Decimal("1e-6"):
            above.append(month)
    assert comp["max_abs_diff"] == str(worst_abs)
    assert [x["month"] for x in comp["months_above_tolerance"]] == above
    assert comp["pboc_months_without_bis"] == sorted(set(series["pboc_assets"]) - set(series["bis"]))


def _robust_z(x, others):
    med = statistics.median(others)
    mad = statistics.median(abs(v - med) for v in others)
    return None if mad == 0 or len(others) < 4 else (x - med) / (1.4826 * mad)


def test_continuity_boundaries_recomputed_and_outliers_listed_not_adjusted(census, series):
    m2 = series["m2"]
    entry = census["continuity"]["cn_m2"]
    by_name = {b["boundary"]: b for b in entry["boundaries"]}
    boundary = by_name["2016-12 to 2017-01"]
    change = math.log(float(m2["2017-01"]) / float(m2["2016-12"]))
    others = []
    for month in pp._all_months("2016-07", "2017-07"):
        if month in ("2017-01", "2016-06"):
            continue
        prev = cc._prev_month(month)
        if month in m2 and prev in m2:
            others.append(math.log(float(m2[month]) / float(m2[prev])))
    assert boundary["log_change"] == pytest.approx(change, abs=1e-6)
    assert boundary["robust_z"] == pytest.approx(_robust_z(change, others), abs=1e-5)
    for series_id, block in census["continuity"].items():
        assert block["outliers"] == [b for b in block["boundaries"] if b["robust_z"] is not None and abs(b["robust_z"]) > 3]
        assert block["boundaries_checked"] == len(block["boundaries"])
    # nothing is adjusted: the inputs files still hold the published text
    assert read_rows("cn_m2") == series["m2"]


def test_robust_z_helper():
    assert cc.robust_z(1.0, [0.0, 1.0, 2.0]) is None  # fewer than 4 points
    assert cc.robust_z(1.0, [1.0, 1.0, 1.0, 1.0]) is None  # MAD 0
    assert cc.robust_z(10.0, [0.0, 1.0, 2.0, 3.0]) == pytest.approx((10 - 1.5) / (1.4826 * 1.0))


def test_runs_helper():
    assert cc._runs(["2003-01", "2003-02", "2003-04"]) == [
        {"first": "2003-01", "last": "2003-02", "count": 2},
        {"first": "2003-04", "last": "2003-04", "count": 1},
    ]
    assert cc._shift("2003-01", -1) == "2002-12" and cc._shift("2002-12", 1) == "2003-01"


def test_definition_checks_notes_jumps_and_band(census, series):
    checks = census["definition_checks"]
    dec_jan = checks["m2_2003_12_to_2004_01"]
    assert dec_jan["computable"] == ("2003-12" in series["m2"] and "2004-01" in series["m2"])
    if not dec_jan["computable"]:
        assert "2003" in dec_jan["reason"] and "2004" in dec_jan["reason"]
    topics = checks["notes_by_topic"]
    assert set(topics) == set(cc.TOPICS)
    for name in ("housing_fund_deposits_2011_10", "money_market_funds_2018_01", "net_basis_2017",
                 "sdr_allocation_2021_08", "e_cny"):
        assert topics[name]["found"], f"no recorded table prints a note for {name}"
        assert (ROOT / topics[name]["first_match"]["fixture"]).is_file()
    assert [j["month"] for j in checks["jumps_reported_not_adjusted"]["cn_pboc_assets"]] == ["2017-01", "2021-08", "2022-12"]
    for series_id, values in (("cn_m2", series["m2"]), ("cn_pboc_assets", series["chain_values"])):
        band = checks["plausibility_band"][series_id]
        assert band["months_checked"] == len(values)
        below = sum(r["count"] for r in band["below_min_runs"])
        above = sum(r["count"] for r in band["above_max_runs"])
        assert band["in_band_months"] == len(values) - below - above


def test_same_publisher_check_compares_the_latest_m2_with_the_monthly_report(census, series):
    check = census["same_publisher_check"]
    last = max(series["m2"])
    assert check["latest_cn_m2_month"] == last == check["report_title_month"]
    assert check["latest_cn_m2_value_100_million_yuan"] == series["m2"][last]
    assert check["stated_balance_trillion_yuan"] == "359.06"
    assert check["agrees"] is True and check["difference_trillion_yuan"] == "0.00"


def test_single_source_statement(census):
    assert census["single_source"]["cn_m2"] is True
    assert "D-08" in census["single_source"]["statement"]


def test_stop_rule_is_triggered_iff_a_needed_month_is_missing(census, series):
    stop = census["stop_rule"]
    missing_m2 = [m for m in pp._all_months("2003-01", max(series["m2"])) if m not in series["m2"]]
    missing_assets = [m for m in pp._all_months("2003-01", max(series["chain_values"])) if m not in series["chain_values"]]
    assert stop["triggered"] is bool(missing_m2 or missing_assets)
    if missing_m2:
        assert any("cn_m2" in r and missing_m2[0] in r for r in stop["reasons"])
        assert sum(r["count"] for r in stop["missing_months"]["cn_m2"]) == len(missing_m2)
    if not missing_assets:
        assert "cn_pboc_assets" not in stop["missing_months"]
    if not stop["triggered"]:
        assert stop["reasons"] == []


def test_request_counts_equal_the_call_records(census):
    total = len(calls("pboc", "bis"))
    req = census["requests"]
    follow_up = [r for r in calls("pboc") if re.fullmatch(r"retry\d*_bs_\d{4}", r["name"])]
    assert req["total"] == total and req["share_limit"] == 110
    assert req["follow_up_budget"] == 14 and req["follow_up_used"] == len(follow_up) <= 14
    assert total - len(follow_up) <= req["share_limit"] and total <= 110 + req["follow_up_budget"]
    assert req["by_family"] == {"pboc": len(calls("pboc")), "bis": len(calls("bis"))}
    # phase_total is written from the live count when the census is generated, so it can be
    # stale once any plan makes a request; the gate is that regenerating makes it equal again.
    live = len(calls(*[p.stem for p in sorted(EVIDENCE.glob("*.jsonl"))]))
    assert req["phase_total"] == live
    assert req["phase_total"] <= req["cap"] == 300
