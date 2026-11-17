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


# -- Federal Reserve -------------------------------------------------------


def _text(repo_root, fact):
    return (repo_root / fact["fixture"]).read_text(encoding="utf-8")


def test_fed_h41_total_assets_value_occurs_in_the_release_page(repo_root):
    fact = _fact(repo_root, "fed", "fed_h41_total_assets")
    html = _text(repo_root, fact)
    assert fact["value_as_published"] in html
    assert "Millions of dollars" in " ".join(fact["unit_line_as_published"].split()) or (
        "of dollars" in fact["unit_line_as_published"]
    )
    assert fact["release_date"] in " ".join(html.split())


def test_fed_h6_and_h10_facts_occur_in_their_pages(repo_root):
    h6 = _fact(repo_root, "fed", "fed_h6_m2_nsa_latest")
    assert h6["value_as_published"] in _text(repo_root, h6)
    assert h6["month_as_published"] in _text(repo_root, h6)
    stale = _fact(repo_root, "fed", "fed_h6_stale_page")
    assert stale["newest_year_in_text"] == "2013", "the stale h6.htm page is a 2013 page, not current"
    h10 = _fact(repo_root, "fed", "fed_h10_release")
    html = _text(repo_root, h10)
    assert set(h10["currencies"]) == {"EUR", "JPY", "GBP", "CAD", "SEK", "CHF", "CNY"}
    for code, info in h10["currencies"].items():
        assert info["latest_as_published"] in html, code
    assert h10["currencies"]["EUR"]["asterisk_as_published"] is True
    assert h10["currencies"]["JPY"]["asterisk_as_published"] is False


def test_fed_ddp_notice_and_retirement_dates_come_from_the_fed_text(repo_root):
    notice = _fact(repo_root, "fed", "fed_ddp_notice")
    assert notice["states_retirement_date"] is False
    assert "eventual retirement" in _text(repo_root, notice)
    for rel in ("h41", "h6", "h10"):
        status = _fact(repo_root, "fed", f"fed_ddp_status_{rel}")
        assert status["retirement_dates_on_choose_page"] == ["March 31, 2027", "July 1, 2027"], rel
        assert status["retirement_sentence_on_choose_page"] in _text(repo_root, status), rel
        assert status["outcome"] in {"stored", "ResponseTooLarge"}, rel
        if status["outcome"] == "stored":
            for want in status["expected"]:
                assert want["found"], f"{rel}: {want['label']} not found in the package"


# -- ICE ---------------------------------------------------------------------


def _raw_records(repo_root, family):
    path = repo_root / "research" / "phase0" / "evidence" / f"{family}.jsonl"
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def test_ice_was_requested_exactly_once_and_never_repeated(repo_root):
    records = _raw_records(repo_root, "ice")
    assert [r["kind"] for r in records].count("call") == 1
    assert not [r for r in records if r["kind"] == "parity"]
    assert not [r for r in records if r["kind"] in ("not_run", "host_denied")]
    sidecars = sorted((repo_root / "tests" / "fixtures" / "ice").glob("*.meta.json"))
    assert len(sidecars) == 1
    meta = json.loads(sidecars[0].read_text(encoding="utf-8"))
    assert meta["url"].startswith("https://www.ice.com/publicdocs/rulebooks/")


def test_synthetic_dollar_index_weights_sum_to_one_and_agree_with_the_pdf_text(repo_root, tmp_path):
    import shutil
    import subprocess

    fact = _fact(repo_root, "ice", "synthetic_dollar_index_constants")
    if fact["verified_from_ice_document"]:
        weights = fact["weights"]
        assert len(weights) == 6
        assert abs(sum(float(w) for w in weights.values()) - 1.0) < 1e-9
        assert fact["constant"] == "50.14348112"
    else:
        assert fact["reading_method"], "an unread constant must say why"
    pdftotext = shutil.which("pdftotext")
    assert pdftotext, "pdftotext is needed to re-read the weights from the stored PDF"
    out = tmp_path / "rulebook.txt"
    subprocess.run([pdftotext, "-layout", str(repo_root / fact["fixture"]), str(out)], check=True, timeout=60)
    text = out.read_text(encoding="utf-8", errors="replace")
    for weight in fact["weights"].values():
        assert weight in text, f"weight {weight} not in the pdftotext output"
    assert fact["constant_machine_readable"] is False
    assert fact["constant"] not in text, "if pdftotext now extracts the constant, record that in the fact"
    assert fact["quote_convention_as_printed"].split(", i.e., ")[1] in " ".join(text.split())


# -- PyPI ------------------------------------------------------------------


def test_pypi_versions_occur_in_their_fixtures(repo_root):
    for package in ("mcp", "httpx", "httpx2"):
        fact = _fact(repo_root, "pypi", f"pypi_{package}_latest")
        doc = _json_fixture(repo_root, fact)
        assert doc["info"]["version"] == fact["value_as_published"], package
        assert doc["info"]["name"].lower().replace("_", "-") == package
        assert fact["uploaded_iso_8601"], package


# -- naming ----------------------------------------------------------------

_FORBIDDEN = ("DX" + "Y", "US" + "DX")
_URL = __import__("re").compile(r"https?://[^\s)>\]\"']+")


def test_no_record_of_this_plan_contains_a_trademarked_index_name(repo_root):
    for family in ("treasury", "nyfed", "dbnomics", "fed", "ice", "pypi"):
        for record in _raw_records(repo_root, family):
            text = _URL.sub("", json.dumps(record)).lower()
            for word in _FORBIDDEN:
                assert word.lower() not in text, f"{family}/{record['kind']}/{record['name']}"
