"""Offline checks of the fallback facts against their fixtures (plan 01-06).

Reads only the fixtures and evidence of this plan's families: treasury, nyfed,
dbnomics, fed, ice and pypi. A test whose family has not been recorded yet skips
nothing silently: it asserts that the evidence it needs exists.
"""

from __future__ import annotations

import json

import recorder


def _evidence(repo_root, family):
    return recorder.load_evidence(family, root=repo_root / "research" / "phase0" / "evidence")


def _fact(repo_root, family, name):
    key = (family, "fact", name)
    evidence = _evidence(repo_root, family)
    assert key in evidence, f"no fact {name} in evidence/{family}.jsonl"
    return evidence[key]


def _json_fixture(repo_root, fact):
    return json.loads((repo_root / fact["fixture"]).read_text(encoding="utf-8"))


def test_tga_facts_occur_in_the_recent_fixture_for_their_record_date(repo_root):
    for name, kind in (
        ("treasury_tga_opening_latest", "Opening Balance"),
        ("treasury_tga_closing_latest", "Closing Balance"),
    ):
        fact = _fact(repo_root, "treasury", name)
        doc = _json_fixture(repo_root, fact)
        hits = [
            r
            for r in doc["data"]
            if r["record_date"] == fact["record_date"]
            and "Treasury General Account" in r["account_type"]
            and kind in r["account_type"]
        ]
        assert hits, f"{name}: no {kind} TGA row on {fact['record_date']}"
        assert hits[0][fact["field"]] == fact["value_as_published"], name
        assert fact["value_as_published"] != "null", f"{name}: the number must come from the other field"


def test_treasury_holiday_dates_equal_the_record_dates_in_the_fixture(repo_root):
    fact = _fact(repo_root, "treasury", "treasury_holiday_dates")
    doc = _json_fixture(repo_root, fact)
    in_fixture = sorted({r["record_date"] for r in doc["data"]})
    assert fact["record_dates"] == in_fixture
    assert fact["veterans_day_2026_11_11_present"] == ("2026-11-11" in in_fixture)
    for date, balances in fact["tga_by_date"].items():
        for kind, key in (("Opening Balance", "opening"), ("Closing Balance", "closing")):
            rows = [
                r
                for r in doc["data"]
                if r["record_date"] == date
                and "Treasury General Account" in r["account_type"]
                and kind in r["account_type"]
            ]
            published = {r["open_today_bal"] for r in rows} | {r["close_today_bal"] for r in rows}
            assert balances[key] in published, f"{date} {key}"


def test_nyfed_latest_amount_occurs_in_the_last2_fixture(repo_root):
    fact = _fact(repo_root, "nyfed", "nyfed_rrp_latest")
    text = (repo_root / fact["fixture"]).read_text(encoding="utf-8")
    compact = text.replace(" ", "")
    assert f'"totalAmtAccepted":{fact["value_as_published"]}' in compact
    assert f'"operationDate":"{fact["operation_date"]}"' in compact
    unit = _fact(repo_root, "nyfed", "nyfed_rrp_unit")
    assert unit["unit_as_published"] == "dollars"


def test_dbnomics_euro_area_m2_period_and_value_occur_in_the_mirror_fixture(repo_root):
    fact = _fact(repo_root, "dbnomics", "dbnomics_ea_m2_latest")
    doc = _json_fixture(repo_root, fact)
    series = doc["series"]["docs"][0]
    assert fact["period"] in series["period"]
    index = series["period"].index(fact["period"])
    assert float(series["value"][index]) == float(fact["value_as_published"])
    assert fact["period"] == series["period"][-1] or series["value"][-1] in ("NA", None)


def test_dbnomics_candidates_are_marked_candidates_only(repo_root):
    for name in ("dbnomics_candidates_japan", "dbnomics_candidates_china"):
        fact = _fact(repo_root, "dbnomics", name)
        assert fact["candidates_only"] is True
        listed = _json_fixture(repo_root, fact)["results"]["docs"]
        assert [c["code"] for c in listed] == [c["dataset_code"] for c in fact["candidates"]]


def test_every_failure_fixture_sidecar_status_equals_its_fact(repo_root):
    pairs = (
        ("treasury", "fail_bad_field", "treasury_fail_bad_field"),
        ("nyfed", "fail_bad_date", "nyfed_fail_bad_date"),
        ("dbnomics", "fail_unknown_series", "dbnomics_fail_unknown_series"),
    )
    for family, fixture_name, fact_name in pairs:
        fact = _fact(repo_root, family, fact_name)
        sidecar = json.loads(
            (repo_root / "tests" / "fixtures" / family / f"{fixture_name}.meta.json").read_text(encoding="utf-8")
        )
        assert fact["status"] == sidecar["status"], fact_name
        assert fact["status"] >= 400, f"{fact_name}: a failure fixture must hold a failure status"
