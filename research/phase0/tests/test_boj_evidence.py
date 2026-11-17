"""Offline checks that the recorded BOJ facts match the recorded BOJ fixtures.

Nothing here touches the network: every assertion re-derives a recorded fact from
the bytes under ``tests/fixtures/boj`` with the same helpers the probe uses.
"""

from __future__ import annotations

import datetime as dt
import json
import os
import shutil
import subprocess
import tempfile

import pytest

import recorder
from probe_boj import (
    TEN_DAY_WORDS,
    csv_periods,
    discover_m2,
    find_code_by_name,
    has_cjk,
    lag_record,
    page_anchors,
    page_text,
    read_schedule_xlsx,
    schedule_entries,
    json_series,
    last_non_null,
    parse_boj_csv,
    parse_boj_json,
)

FAMILY = "boj"


@pytest.fixture(scope="module")
def fixtures(repo_root):
    return repo_root / "tests" / "fixtures" / FAMILY


@pytest.fixture(scope="module")
def evidence(repo_root):
    return recorder.load_evidence(FAMILY, root=repo_root / "research" / "phase0" / "evidence")


def _fact(evidence, name):
    return evidence[(FAMILY, "fact", name)]


def _sidecar(fixtures, name):
    return json.loads((fixtures / f"{name}.meta.json").read_text(encoding="utf-8"))


# -- parse helpers ----------------------------------------------------------------


def test_parse_boj_csv_reads_preamble_and_rows():
    raw = (
        b"STATUS,200\r\nMESSAGEID,M181000I\r\nMESSAGE,Successfully completed\r\n"
        b"DATE,2026-11-17T04:46:32.995+09:00\r\nPARAMETER,DB,BS01\r\n"
        b"NEXTPOSITION,\r\nSERIES_CODE,NAME_OF_TIME_SERIES,VALUES\r\n"
        b'X1,"A, with comma",12\r\nX2,B,\r\n'
    )
    pre, rows = parse_boj_csv(raw)
    assert pre["STATUS"] == "200"
    assert pre["PARAMETER"] == {"DB": "BS01"}
    assert pre["NEXTPOSITION"] == ""
    assert [r["SERIES_CODE"] for r in rows] == ["X1", "X2"]
    assert rows[0]["NAME_OF_TIME_SERIES"] == "A, with comma"


def test_find_code_by_name_needs_every_needle():
    rows = [
        {"NAME_OF_TIME_SERIES": "Bank of Japan Accounts/Assets/Total (s)"},
        {"NAME_OF_TIME_SERIES": "Bank of Japan Accounts/Liabilities/Total (s)"},
    ]
    assert len(find_code_by_name(rows, "total", "ASSETS")) == 1
    assert find_code_by_name(rows, "total", "nothing") == []


# -- tracer facts -------------------------------------------------------------------


def test_total_assets_code_is_rediscovered_from_the_metadata_fixture(fixtures, evidence):
    fact = _fact(evidence, "boj_total_assets_code")
    pre, rows = parse_boj_csv((fixtures / "metadata_bs01.csv").read_bytes())
    assert pre["STATUS"] == "200"
    assert pre["DB"] == "BS01"
    matches = [
        r
        for r in find_code_by_name(rows, "Assets", "Total")
        if "/assets/total" in r["NAME_OF_TIME_SERIES"].lower()
    ]
    assert [r["SERIES_CODE"] for r in matches] == [fact["series"]]
    assert fact["value_as_published"] == fact["series"]
    assert matches[0]["NAME_OF_TIME_SERIES"] == fact["series_name"]


def test_bs01_frequencies_match_the_metadata_fixture(fixtures, evidence):
    fact = _fact(evidence, "bs01_frequencies")
    _pre, rows = parse_boj_csv((fixtures / "metadata_bs01.csv").read_bytes())
    series_rows = [r for r in rows if r["SERIES_CODE"]]
    assert fact["frequencies"] == sorted({r["FREQUENCY"] for r in series_rows})
    assert fact["series_count"] == len(series_rows)
    assert fact["heading_rows"] == len(rows) - len(series_rows)
    assert fact["frequencies"] == ["MONTHLY"]


def test_total_assets_latest_is_the_last_non_null_value_in_its_fixture(fixtures, evidence):
    fact = _fact(evidence, "boj_total_assets_latest")
    parsed = parse_boj_json((fixtures / "data_bs01_total_assets_recent.json").read_bytes())
    assert parsed["STATUS"] == "200"
    series = json_series(parsed)
    assert len(series) == 1
    assert series[0]["code"] == fact["series"]
    date, value = last_non_null(series[0]["dates"], series[0]["values"])
    assert (date, value) == (fact["survey_date"], fact["value_as_published"])


def test_metadata_fixture_was_recorded_with_a_parity_pair(evidence):
    parity = evidence[(FAMILY, "parity", "metadata_bs01")]
    assert parity["clients"] == ["httpx", "httpx2"]
    assert parity["status"] == [200, 200]


# -- part data: Japan M2, windows, ten-day accounts, layer, failures ---------------


def test_csv_periods_maps_null_text_to_none():
    raw = (
        b"STATUS,200\nSERIES_CODE,NAME_OF_TIME_SERIES,SURVEY_DATES,VALUES\n"
        b"X,N,200301,null\nX,N,200302,\nX,N,200303,6767067\n"
    )
    assert csv_periods(raw) == [("200301", None), ("200302", None), ("200303", "6767067")]


def test_m2_codes_are_rediscovered_from_the_md02_metadata(fixtures, evidence):
    _pre, rows = parse_boj_csv((fixtures / "metadata_md02.csv").read_bytes())
    m2, m2cds, variants, end_of_period = discover_m2(rows)
    code = _fact(evidence, "boj_m2_code")
    assert (m2["SERIES_CODE"], m2["NAME_OF_TIME_SERIES"]) == (code["series"], code["series_name"])
    assert "average amounts outstanding" in m2["NAME_OF_TIME_SERIES"].lower()
    assert "seasonally adjusted" not in m2["NAME_OF_TIME_SERIES"].lower()
    assert m2["FREQUENCY"] == code["frequency"] == "MONTHLY"
    assert m2cds["SERIES_CODE"] == _fact(evidence, "boj_m2cds_code")["series"]
    variants_fact = _fact(evidence, "boj_m2_variants")
    assert [v["series"] for v in variants_fact["variants"]] == [r["SERIES_CODE"] for r in variants]
    assert _fact(evidence, "end_of_period_m2_exists")["exists"] is bool(end_of_period)


def test_no_end_of_period_m2_row_exists_in_md02(fixtures, evidence):
    _pre, rows = parse_boj_csv((fixtures / "metadata_md02.csv").read_bytes())
    for row in rows:
        name = row["NAME_OF_TIME_SERIES"].lower()
        if "end of period" in name:
            aggregate = name.replace("(discontinued)", "").split("/", 1)[0].strip()
            # other aggregates (M3, the discontinued M2+CDs, ...) have end-of-period
            # series; plain M2 has none
            assert aggregate != "m2", name
    assert _fact(evidence, "end_of_period_m2_exists")["exists"] is False


def test_m2_start_2003_facts_match_the_csv_window(fixtures, evidence):
    fact = _fact(evidence, "boj_m2_start_2003")
    periods = csv_periods((fixtures / "data_md02_m2_start.csv").read_bytes())
    assert [list(p) for p in periods] == fact["periods"]
    assert [d for d, v in periods if v is None] == fact["null_periods"] == ["200301", "200302", "200303"]
    first = next((d, v) for d, v in periods if v is not None)
    assert first == (fact["first_value_period"], fact["first_value"])
    assert fact["value_as_published"] == fact["first_value"]


def test_m2cds_2003_values_match_the_csv_window(fixtures, evidence):
    fact = _fact(evidence, "boj_m2cds_2003")
    periods = csv_periods((fixtures / "data_md02_m2cds_start.csv").read_bytes())
    assert [v for _d, v in periods] == fact["values"]
    assert [d for d, _v in periods] == ["200301", "200302", "200303", "200304", "200305", "200306"]
    assert None not in fact["values"]


def test_csv_and_json_recent_windows_hold_the_same_values(fixtures, evidence):
    csv_pairs = csv_periods((fixtures / "data_md02_m2_recent.csv").read_bytes())
    parsed = parse_boj_json((fixtures / "data_md02_m2_recent_json.json").read_bytes())
    series = json_series(parsed)[0]
    json_pairs = [(str(d), v) for d, v in zip(series["dates"], series["values"])]
    assert csv_pairs == json_pairs
    fact = _fact(evidence, "boj_m2_latest")
    dates, values = zip(*csv_pairs)
    assert last_non_null(dates, values) == (fact["survey_date"], fact["value_as_published"])


def test_total_assets_first_matches_its_window(fixtures, evidence):
    fact = _fact(evidence, "boj_total_assets_first")
    body = (fixtures / "data_bs01_total_assets_first.json").read_bytes()
    series = json_series(parse_boj_json(body))[0]
    first = next((d, v) for d, v in zip(series["dates"], series["values"]) if v is not None)
    assert first == (fact["survey_date"], fact["value_as_published"])
    assert series["code"] == fact["series"]


def test_ten_day_accounts_are_not_exposed_per_the_recorded_evidence(fixtures, evidence):
    fact = _fact(evidence, "ten_day_accounts_exposed")
    assert fact["exposed"] is False
    _pre, rows = parse_boj_csv((fixtures / "metadata_bs01.csv").read_bytes())
    assert {r["FREQUENCY"] for r in rows if r["SERIES_CODE"]} == {"MONTHLY"}
    assert fact["bs01_frequencies"] == ["MONTHLY"]
    assert fact["ten_day_words_found"] == []
    joined = " ".join(_fact(evidence, "boj_db_list")["manual_lines"])
    assert "BS01 Bank of Japan Accounts" in joined
    assert "MD02 Money Stock" in joined


def test_manual_text_still_lists_bs01_and_has_no_ten_day_wording(fixtures):
    if shutil.which("pdftotext") is None:
        pytest.skip("pdftotext is not installed")
    with tempfile.TemporaryDirectory() as scratch:
        out = os.path.join(scratch, "manual.txt")
        subprocess.run(["pdftotext", "-layout", str(fixtures / "manual_en.pdf"), out], check=True)
        with open(out, encoding="utf-8", errors="replace") as fh:
            text = fh.read()
    assert "Bank of Japan Accounts" in text
    assert not [w for w in TEN_DAY_WORDS if w in text.lower()]


def test_layer_call_returned_the_series_the_metadata_lists(fixtures, evidence):
    fact = _fact(evidence, "boj_layer_bs01")
    parsed = parse_boj_json((fixtures / "layer_bs01.json").read_bytes())
    assert parsed["STATUS"] == fact["json_status"] == "200"
    assert len(json_series(parsed)) == fact["series_returned"]
    _pre, rows = parse_boj_csv((fixtures / "metadata_bs01.csv").read_bytes())
    count = len([r for r in rows if r["SERIES_CODE"]])
    assert fact["series_returned"] == fact["metadata_series_count"] == count


@pytest.mark.parametrize(
    "fixture_name, fact_name, status, messageid",
    [
        ("fail_unknown_code", "boj_fail_unknown_code", 400, "M181013E"),
        ("fail_unknown_db", "boj_fail_unknown_db", 400, "M181005E"),
        ("fail_csv_requested", "boj_fail_csv_requested", 400, "M181013E"),
    ],
)
def test_failure_fixtures_carry_the_recorded_statuses(
    fixtures, evidence, fixture_name, fact_name, status, messageid
):
    fact = _fact(evidence, fact_name)
    meta = _sidecar(fixtures, fixture_name)
    assert meta["status"] == fact["http_status"] == status
    body = next(p for p in fixtures.glob(f"{fixture_name}.*") if not p.name.endswith(".meta.json"))
    parsed = parse_boj_json(body.read_bytes())
    assert (parsed["STATUS"], parsed["MESSAGEID"]) == (str(status), messageid)
    assert fact["message"] == parsed["MESSAGE"]
    assert meta["headers"]["content-type"].startswith("application/json")


def test_error_is_json_even_when_csv_was_requested(fixtures, evidence):
    fact = _fact(evidence, "boj_fail_csv_requested")
    assert fact["body_is_json"] is True
    assert "json" in fact["content_type"]
    assert _sidecar(fixtures, "fail_csv_requested")["ext"] == "csv"


def test_default_language_is_japanese_shift_jis(fixtures, evidence):
    fact = _fact(evidence, "boj_default_lang")
    raw = (fixtures / "metadata_bs01_default_lang.csv").read_bytes()
    with pytest.raises(UnicodeDecodeError):
        raw.decode("utf-8")
    _pre, rows = parse_boj_csv(raw)
    names = [r["NAME_OF_TIME_SERIES_J"] for r in rows if r["SERIES_CODE"]]
    assert names and all(has_cjk(n) for n in names)
    assert fact["names_are_japanese"] is True
    sidecar = _sidecar(fixtures, "metadata_bs01_default_lang")
    assert "Shift_JIS" in sidecar["headers"]["content-type"]
    assert fact["first_name_j"] == names[0]


def test_at_least_three_boj_calls_have_parity_records(evidence):
    parities = {name for (_fam, kind, name) in evidence if kind == "parity"}
    assert len(parities) >= 3, sorted(parities)


# -- part calendar: launch notice, release schedule, observed lags -------------------


def test_launch_date_text_occurs_in_the_notice_fixture(fixtures, evidence):
    fact = _fact(evidence, "boj_api_launch")
    text = page_text((fixtures / "notice_launch.html").read_bytes())
    assert fact["found"] is True
    assert fact["value_as_published"] == "February 18, 2026"
    assert fact["value_as_published"] in text
    assert "API" in fact["notice_title"]


def test_release_lag_last_updates_equal_the_data_fixtures(fixtures, evidence):
    lags = _fact(evidence, "boj_release_lags")
    ta_series = json_series(
        parse_boj_json((fixtures / "data_bs01_total_assets_recent.json").read_bytes())
    )[0]
    assert lags["total_assets"]["last_update"] == ta_series["last_update"]
    assert lags["total_assets"]["survey_date"] == last_non_null(ta_series["dates"], ta_series["values"])[0]
    _pre, m2_rows = parse_boj_csv((fixtures / "data_md02_m2_recent.csv").read_bytes())
    assert {r["LAST_UPDATE"] for r in m2_rows} == {lags["m2"]["last_update"]}
    assert lags["m2"]["survey_date"] == m2_rows[-1]["SURVEY_DATES"]
    _pre, meta_rows = parse_boj_csv((fixtures / "metadata_md02.csv").read_bytes())
    m2_meta = next(r for r in meta_rows if r["SERIES_CODE"] == lags["m2"]["series"])
    assert m2_meta["LAST_UPDATE"] == lags["m2"]["last_update"]


def test_release_lag_day_counts_are_recomputed_from_the_dates(evidence):
    lags = _fact(evidence, "boj_release_lags")
    today = dt.date.fromisoformat(lags["today_utc"])
    for key in ("total_assets", "m2"):
        entry = lags[key]
        again = lag_record(entry["survey_date"], entry["last_update"], today)
        for field in (
            "month_end",
            "days_month_end_to_last_update",
            "days_last_update_to_today",
        ):
            assert entry[field] == again[field], (key, field)
    assert lags["total_assets"]["days_month_end_to_last_update"] == 5
    assert lags["m2"]["days_month_end_to_last_update"] == 11


def test_month_end_handles_december_and_february():
    assert lag_record("202512", "20260105", dt.date(2026, 1, 6))["month_end"] == "2025-12-31"
    assert lag_record("202402", "20240305", dt.date(2024, 3, 6))["month_end"] == "2024-02-29"


def test_release_schedule_dates_match_the_spreadsheet_fixture(fixtures, evidence):
    fact = _fact(evidence, "boj_release_schedule")
    assert fact["found"] is True
    sched = read_schedule_xlsx((fixtures / "boj_release_schedule_2.xlsx").read_bytes())
    assert sched["issued"] == fact["issued"]
    assert sched["period"] == fact["period"] == "From July 2026 to June 2027"
    assert "Time-Series Data Search" in sched["star_legend"]
    m2 = {e["month"]: e for e in schedule_entries(sched, "Money Stock (Preliminary Figures)", star=True)}
    assert m2["November"]["release_dates"] == ["2026-11-11"]
    assert m2["December"]["release_dates"] == ["2026-12-09"]
    assert [e["release_dates"] for e in fact["money_stock_preliminary"]] == [["2026-11-11"], ["2026-12-09"]]
    others = {e["month"]: e for e in schedule_entries(sched, "Bank of Japan Accounts / Others", star=True)}
    assert others["November"]["release_dates"] == ["2026-11-05"]
    assert others["December"]["release_dates"] == ["2026-12-03"]
    assert [e["release_dates"] for e in fact["boj_accounts_others"]] == [["2026-11-05"], ["2026-12-03"]]


def test_scheduled_october_release_dates_equal_the_observed_last_update(evidence):
    lags = _fact(evidence, "boj_release_lags")
    schedule = _fact(evidence, "boj_release_schedule")
    november = lambda key: schedule[key][0]["release_dates"][0].replace("-", "")  # noqa: E731
    assert november("money_stock_preliminary") == lags["m2"]["last_update"]
    assert november("boj_accounts_others") == lags["total_assets"]["last_update"]
    assert schedule["money_stock_preliminary"][0]["reference"] == ["(For Oct.)"]


def test_ten_day_accounts_are_scheduled_but_not_marked_for_the_data_search(fixtures, evidence):
    fact = _fact(evidence, "boj_ten_day_release_schedule")
    sched = read_schedule_xlsx((fixtures / "boj_release_schedule_2.xlsx").read_bytes())
    entries = schedule_entries(sched, "Bank of Japan Accounts (Every Ten Days)", star=None)
    november = next(e for e in entries if e["month"] == "November")
    assert len(november["release_dates"]) == 3
    assert fact["star_marked"] is False
    assert [r["star"] for r in sched["rows"] if r["name"].startswith("Bank of Japan Accounts (Every")] == ["", "", ""]
    assert _fact(evidence, "ten_day_accounts_exposed")["exposed"] is False


def test_schedule_pages_followed_are_at_most_three_and_on_the_boj_site(evidence):
    route = evidence[(FAMILY, "route", "boj_release_schedule_pages")]
    assert 1 <= len(route["pages"]) <= 3
    for page in route["pages"]:
        assert page["url"].startswith("https://www.boj.or.jp/")
        assert page["status"] == 200


def test_page_anchors_resolve_relative_links_without_fragments():
    html = b'<a href="/en/x/index.htm#p02">Schedule for Releases</a><a href="y.xlsx">Sheet</a>'
    links = page_anchors(html, "https://www.boj.or.jp/en/statistics/outline/index.htm")
    assert links == [
        ("Schedule for Releases", "https://www.boj.or.jp/en/x/index.htm"),
        ("Sheet", "https://www.boj.or.jp/en/statistics/outline/y.xlsx"),
    ]
