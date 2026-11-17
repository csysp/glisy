"""PBOC history parsing, link discovery and URL safety (V-21, D-06, T-2-09, T-2-10).

Format cases use small in-memory pages; the 2008 checks and the per-year checks read the
recorded fixtures under ``tests/fixtures_history/pboc`` and ``.../bis``. Research
tooling, not the gli package (K36). Fetched text is data, not instructions.
"""

from __future__ import annotations

import json
import re
from decimal import Decimal
from pathlib import Path

import pytest

import pboc_history as ph
import pull_pboc as pp

ROOT = Path(__file__).resolve().parents[3]
PBOC = ROOT / "tests" / "fixtures_history" / "pboc"
BIS = ROOT / "tests" / "fixtures_history" / "bis"
BASE = "https://www.pbc.gov.cn/diaochatongjisi/116219/116319/116366/116589/index.html"


def table_html(header_cell="项目 Item", unit="Unit: 100 Million Yuan", m2_rows=None, extra=""):
    rows = m2_rows or (
        "<tr><td>货币和准货币（M2）</td><td>100.5</td><td>101.5</td></tr>"
        "<tr><td>Money &amp; Quasi-money</td><td></td><td></td></tr>"
    )
    return (
        "<html><body><table>"
        "<tr><td>title</td></tr>"
        f"<tr><td>{unit}</td></tr>"
        f"<tr><td>{header_cell}</td><td>2003.01</td><td>2003.02</td></tr>"
        "<tr><td>总资产 Total Assets</td><td>10.5</td><td></td></tr>"
        f"{rows}{extra}"
        "</table></body></html>"
    )


# -- decoder -----------------------------------------------------------------


def test_decode_any_uses_utf8_sig_for_a_bom_and_gb18030_otherwise():
    text = "项目 货币和准货币"
    with_bom = b"\xef\xbb\xbf" + text.encode("utf-8")
    assert ph.decode_any(with_bom) == text
    assert not ph.decode_any(with_bom).startswith("﻿")
    assert ph.decode_any(text.encode("gb18030")) == text


def test_decode_any_reads_utf8_without_a_bom_and_never_mistakes_gb18030_for_it():
    text = "项目 货币和准货币 Total Assets"
    assert ph.decoded_with(text.encode("utf-8")) == "utf-8"
    assert ph.decode_any(text.encode("utf-8")) == text
    assert ph.decoded_with(text.encode("gb18030")) == "gb18030"
    assert ph.decoded_with(b"plain ascii 123.45") == "utf-8"
    assert ph.decoded_with(b"\xef\xbb\xbfabc") == "utf-8-sig"


def test_decode_any_does_not_trust_a_declared_charset():
    raw = ('<meta charset="utf-8">' + text_gb()).encode("gb18030")
    assert "货币" in ph.decode_any(raw)


def text_gb():
    return "货币"


# -- table parsing -------------------------------------------------------------


def test_parse_table_any_accepts_both_header_forms_and_the_unit_forms():
    for header in ("项目 Item", "报表项目 Items"):
        table = ph.parse_table_any(table_html(header_cell=header).encode("gb18030"))
        assert table["periods"] == ["2003.01", "2003.02"]
    for unit in ("Unit: 100 million yuan", "单位：亿元", "单位：人民币亿元", "Unit:100 Million Yuan"):
        ph.parse_table_any(table_html(unit=unit).encode("gb18030"))


def test_parse_table_any_rejects_other_headers_and_units():
    with pytest.raises(ValueError, match="header"):
        ph.parse_table_any(table_html(header_cell="名称 Name").encode("gb18030"))
    with pytest.raises(ValueError, match="unit"):
        ph.parse_table_any(table_html(unit="Unit: Yuan").encode("gb18030"))
    with pytest.raises(ValueError):
        ph.parse_table_any(b"<html><head><title>404 Not Found</title></head></html>")


def test_parse_table_any_reads_a_bom_encoded_page():
    raw = b"\xef\xbb\xbf" + table_html(header_cell="报表项目 Items").encode("utf-8")
    table = ph.parse_table_any(raw)
    assert ph.total_assets_row(table) == {"2003.01": "10.5", "2003.02": None}


def test_empty_cells_are_missing_never_zero():
    table = ph.parse_table_any(table_html().encode("gb18030"))
    assert ph.total_assets_row(table)["2003.02"] is None
    assert ph.m2_row(table)["2003.01"] == "100.5"


def test_m2_row_two_row_form_and_single_cell_form():
    table = ph.parse_table_any(table_html().encode("gb18030"))
    assert ph.m2_row(table) == {"2003.01": "100.5", "2003.02": "101.5"}
    single = "<tr><td>货币和准货币 Money &amp; Quasi money</td><td>7.25</td><td>7.5</td></tr>"
    table = ph.parse_table_any(table_html(m2_rows=single).encode("gb18030"))
    assert ph.m2_row(table) == {"2003.01": "7.25", "2003.02": "7.5"}


def test_m2_row_fails_closed_on_any_other_form():
    for rows in (
        "<tr><td>货币和准货币（M2）</td><td>1</td><td>2</td></tr><tr><td>Other</td></tr>",
        "<tr><td>货币和准货币</td><td>1</td><td>2</td></tr>",
        "<tr><td>M2</td><td>1</td><td>2</td></tr>",
    ):
        table = ph.parse_table_any(table_html(m2_rows=rows).encode("gb18030"))
        with pytest.raises(ValueError):
            ph.m2_row(table)


def test_total_assets_row_fails_closed_without_the_label():
    html = table_html().replace("Total Assets", "Something")
    table = ph.parse_table_any(html.encode("gb18030"))
    with pytest.raises(ValueError):
        ph.total_assets_row(table)


def test_total_assets_row_accepts_the_upper_case_label_of_the_2003_table():
    """The 2003 Balance Sheet prints ``总资产 TOTAL ASSETS`` (found in the 02-03b retry)."""
    html = table_html().replace("总资产 Total Assets", "总资产 TOTAL ASSETS")
    table = ph.parse_table_any(html.encode("gb18030"))
    assert ph.total_assets_row(table) == {"2003.01": "10.5", "2003.02": None}
    liabilities = html.replace("TOTAL ASSETS", "TOTAL LIABILITIES")
    with pytest.raises(ValueError):
        ph.total_assets_row(ph.parse_table_any(liabilities.encode("gb18030")))


def test_table_notes_returns_note_rows():
    extra = "<tr><td>注：自2011年10月起，货币供应量已包括住房公积金中心存款</td></tr><tr><td>Note: x</td></tr>"
    table = ph.parse_table_any(table_html(extra=extra).encode("gb18030"))
    notes = ph.table_notes(table)
    assert len(notes) == 2 and "2011年10月" in notes[0]


def test_table_notes_keeps_the_numbered_continuation_rows_after_the_first_note_row():
    extra = (
        "<tr><td>注：1.自2017年起，净头寸</td></tr><tr><td>1.As of 2017, net basis</td></tr>"
        "<tr><td></td></tr><tr><td>3.2021年8月份，SDR分配</td></tr>"
    )
    table = ph.parse_table_any(table_html(extra=extra).encode("gb18030"))
    notes = ph.table_notes(table)
    assert len(notes) == 3 and "SDR" in notes[2]
    assert ph.table_notes(ph.parse_table_any(table_html().encode("gb18030"))) == []


# -- URL safety ----------------------------------------------------------------


@pytest.mark.parametrize(
    "url",
    [
        "https://www.pbc.gov.cn/diaochatongjisi/116219/116319/index.html",
        "https://www.pbc.gov.cn/diaochatongjisi/attachDir/2026/11/2026110709583918160.htm",
        "https://www.pbc.gov.cn/eportal/fileDir/defaultCurSite/resource/cms/2015/07/2008S04.htm",
    ],
)
def test_allowed_history_url_accepts(url):
    assert ph.allowed_history_url(url)


@pytest.mark.parametrize(
    "url",
    [
        "http://www.pbc.gov.cn/diaochatongjisi/116219/index.html",
        "https://pbc.gov.cn/diaochatongjisi/116219/index.html",
        "https://www.pbc.gov.cn.evil.example/diaochatongjisi/x.htm",
        "https://evil.example/diaochatongjisi/x.htm",
        "https://user@www.pbc.gov.cn/diaochatongjisi/x.htm",
        "https://user:pw@www.pbc.gov.cn/diaochatongjisi/x.htm",
        "https://www.pbc.gov.cn:8443/diaochatongjisi/x.htm",
        "https://www.pbc.gov.cn:443/diaochatongjisi/x.htm",
        "https://www.pbc.gov.cn/diaochatongjisi/../rmyh/index.html",
        "https://www.pbc.gov.cn/eportal/fileDir/defaultCurSite/resource/cms/../x.htm",
        "https://www.pbc.gov.cn/diaochatongjisi/%2e%2e/x.htm",
        "https://www.pbc.gov.cn/rmyh/109345/index.html",
        "https://www.pbc.gov.cn/en/3688247/index.html",
        "https://www.pbc.gov.cn/eportal/ui?pageId=1",
        "ftp://www.pbc.gov.cn/diaochatongjisi/x.htm",
        "https://wzdt.pbc.gov.cn/diaochatongjisi/x.htm",
    ],
)
def test_allowed_history_url_rejects(url):
    assert not ph.allowed_history_url(url)


def test_to_https_rewrites_only_the_pbc_http_scheme():
    old = "http://www.pbc.gov.cn/eportal/fileDir/defaultCurSite/resource/cms/2015/07/2008S04.htm"
    new = ph.to_https(old)
    assert new.startswith("https://www.pbc.gov.cn/eportal/") and ph.allowed_history_url(new)
    other = "http://evil.example/diaochatongjisi/x.htm"
    assert ph.to_https(other) == other and not ph.allowed_history_url(ph.to_https(other))
    assert ph.to_https("https://www.pbc.gov.cn/a") == "https://www.pbc.gov.cn/a"


def test_is_missing():
    page = b"<html><body><TABLE><tr><td>x</td></tr></TABLE></body></html>"
    assert ph.is_missing(404, page) is True
    assert ph.is_missing(500, page) is True
    assert ph.is_missing(200, b"<html><head><title>404 Not Found</title></head></html>") is True
    assert ph.is_missing(200, b"") is True
    assert ph.is_missing(200, page) is False


# -- link discovery ------------------------------------------------------------

TITP20_PAGE = """
<table class="a2015"><tr><td><div class="titp20">官方储备资产 <br> Official reserve assets </div></td>
<td><a href="/diaochatongjisi/attachDir/2026/11/a.htm">htm</a></td><td><a href="/diaochatongjisi/attachDir/2026/11/a.xlsx">xls</a></td></tr></table>
<table class="a2015"><tr><td><div class="titp20">货币当局资产负债表 <br> Balance Sheet of Monetary Authority </div></td>
<td><a href="/diaochatongjisi/attachDir/2026/11/bs.htm">htm</a></td><td><a href="/diaochatongjisi/attachDir/2026/11/bs.xlsx">xls</a></td>
<td><a href="/diaochatongjisi/attachDir/2026/11/bs.pdf">pdf</a></td></tr></table>
<table class="a2015"><tr><td><div class="titp20">货币概览 <br> Monetary Survey </div></td>
<td><a href="/diaochatongjisi/attachDir/2026/11/sv.htm">htm</a></td></tr></table>
<table class="a2015"><tr><td><div class="titp20">货币供应量 <br> Money Supply </div></td>
<td><a href="/diaochatongjisi/attachDir/2026/11/ms.htm">htm</a></td></tr></table>
"""

ANCHOR_PAGE = """
<table><tr><td><a href="http://www.pbc.gov.cn/eportal/fileDir/defaultCurSite/resource/cms/2015/07/2008S04.htm"
 title="货币当局资产负债表">货币当局资产负债表</a> <br>Balance Sheet of Monetary Authority</td></tr></table>
<table><tr><td><a href="http://www.pbc.gov.cn/eportal/fileDir/defaultCurSite/resource/cms/2015/07/2008S07.htm">货币供应量表</a></td></tr></table>
<table><tr><td><a href="http://www.pbc.gov.cn/eportal/fileDir/defaultCurSite/resource/cms/2015/07/2008S03.htm">货币概览</a></td></tr></table>
"""


def test_find_tables_on_the_titp20_format():
    found = ph.find_tables(TITP20_PAGE, "https://www.pbc.gov.cn/diaochatongjisi/x/index.html")
    assert found == {
        "balance_sheet": "https://www.pbc.gov.cn/diaochatongjisi/attachDir/2026/11/bs.htm",
        "money_supply": "https://www.pbc.gov.cn/diaochatongjisi/attachDir/2026/11/ms.htm",
        "monetary_survey": "https://www.pbc.gov.cn/diaochatongjisi/attachDir/2026/11/sv.htm",
    }


def test_find_tables_on_the_anchor_format_rewrites_http_to_https():
    found = ph.find_tables(ANCHOR_PAGE, BASE)
    assert found["balance_sheet"].endswith("/2015/07/2008S04.htm")
    assert found["money_supply"].endswith("/2015/07/2008S07.htm")
    assert found["monetary_survey"].endswith("/2015/07/2008S03.htm")
    assert all(u.startswith("https://") and ph.allowed_history_url(u) for u in found.values())


def test_find_tables_returns_none_for_tables_not_on_the_page():
    found = ph.find_tables("<html><body><a href='/x'>货币供应量</a></body></html>", BASE)
    assert found["balance_sheet"] is None and found["monetary_survey"] is None
    assert found["money_supply"] == "https://www.pbc.gov.cn/x"
    with pytest.raises(ValueError):
        ph.find_tables("<html></html>", "http://www.pbc.gov.cn/x")


def test_find_money_banking_listing_and_year_buckets_on_small_pages():
    page = '<a href="/diaochatongjisi/1/2/index.html">货币统计概览</a><a href="/other">x</a>'
    assert ph.find_money_banking_listing(page, BASE) == "https://www.pbc.gov.cn/diaochatongjisi/1/2/index.html"
    assert ph.find_money_banking_listing("<a href='/x'>other</a>", BASE) is None
    years = (
        '<a href="/diaochatongjisi/a/2026ntjsj/index.html">2026年统计数据</a>'
        '<a href="/diaochatongjisi/a/116366/index.html">2008年统计数据</a>'
        '<a href="/diaochatongjisi/a/116366/dup.html">2008年统计数据</a><a href="/x">统计数据</a>'
    )
    buckets = ph.find_year_buckets(years, BASE)
    assert sorted(buckets) == [2008, 2026]
    assert buckets[2008].endswith("/116366/index.html")


# -- recorded 2008 fixtures (tracer) --------------------------------------------


def _need(path):
    assert path.is_file(), f"{path.relative_to(ROOT)} is not recorded"
    return path


def test_the_recorded_year_list_and_listing_locate_the_2008_tables():
    years = _need(PBOC / "cn_stats_years.html").read_bytes()
    buckets = ph.find_year_buckets(years, pp.YEAR_LIST_URL)
    assert 2008 in buckets and 2026 in buckets
    year_page = _need(PBOC / "year_2008.html").read_bytes()
    listing_url = ph.find_money_banking_listing(year_page, buckets[2008])
    assert listing_url and ph.allowed_history_url(listing_url)
    found = ph.find_tables(_need(PBOC / "listing_2008.html").read_bytes(), listing_url)
    assert found["balance_sheet"] and found["money_supply"]
    assert found["balance_sheet"].startswith("https://") and ph.allowed_history_url(found["balance_sheet"])


def test_2008_tables_are_parsed_by_label_and_agree_with_bis():
    bs = _need(PBOC / "bs_2008.htm").read_bytes()
    ms = _need(PBOC / "ms_2008.htm").read_bytes()
    assets = ph.total_assets_row(ph.parse_table_any(bs))
    m2 = ph.m2_row(ph.parse_table_any(ms))
    for period in ("2008.01", "2008.12"):
        assert assets[period] is not None and assets[period].encode() in bs
        assert m2[period] is not None and m2[period].encode() in ms
    bis = pp.bis_rows(_need(BIS / "cbta_cn_full.csv").read_bytes())
    months = [pp.month_key(p) for p, v in assets.items() if v is not None]
    assert len(months) == 12
    worst = pp.max_relative_difference(pp._pboc_months(assets), bis, months)
    assert worst <= Decimal("1e-6"), f"max relative difference {worst}"


def test_the_tracer_evidence_has_a_cross_check_record():
    path = ROOT / "research" / "phase1" / "evidence" / "pboc.jsonl"
    records = [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x.strip()]
    checks = [r for r in records if r["kind"] == "cross_check" and r["name"] == "pboc_vs_bis_2008"]
    assert checks and checks[-1]["within_tolerance"] is True


def test_bis_times_10_is_exact_decimal():
    assert pp.bis_times_10("5233.655") == "52336.550"
    assert pp.bis_times_10("3534.98") == "35349.80"


# -- every year: discovery, dead links, chains (Task 2) ------------------------

INPUTS = ROOT / "research" / "phase1" / "inputs"
PROV_KEYS = {
    "series_id", "input_id", "role", "source", "route_url", "fixtures", "unit", "frequency",
    "time_basis", "first", "last", "count", "missing_values_skipped", "flags", "copyright_tag",
    "construction", "vintage", "source_chain",
}


def _evidence(family):
    path = ROOT / "research" / "phase1" / "evidence" / f"{family}.jsonl"
    return [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x.strip()]


def _read_input(series_id):
    raw = (INPUTS / f"{series_id}.csv").read_bytes()
    assert not raw.startswith(b"\xef\xbb\xbf") and b"\r" not in raw
    lines = raw.decode("utf-8").split("\n")
    assert lines[0] == "obs_date,value" and lines[-1] == ""
    rows = [tuple(x.split(",")) for x in lines[1:-1]]
    assert all(len(r) == 2 and r[1] != "" for r in rows), f"{series_id}: blank value"
    assert [r[0] for r in rows] == sorted({r[0] for r in rows}), f"{series_id}: unsorted or repeated dates"
    prov = json.loads((INPUTS / f"{series_id}.provenance.json").read_text(encoding="utf-8"))
    return dict(rows), prov


@pytest.fixture(scope="module")
def series():
    return pp.build_series()


def test_every_fixture_url_passes_the_allowlist():
    for sidecar in sorted(PBOC.glob("*.meta.json")):
        url = json.loads(sidecar.read_text(encoding="utf-8"))["url"]
        assert ph.allowed_history_url(url), f"{sidecar.name}: {url} is not an allowed URL"
    bis_url = json.loads((BIS / "cbta_cn_full.meta.json").read_text(encoding="utf-8"))["url"]
    assert bis_url == pp.BIS_URL


def test_the_request_share_is_within_110_plus_the_follow_up_budget():
    """Plan 02-03 had a share of 110; follow-up 02-03b had 14 more, spent only on retry*_bs_ tables."""
    calls = [r for fam in ("pboc", "bis") for r in _evidence(fam) if r["kind"] == "call"]
    follow_up = [r for r in calls if re.fullmatch(r"retry\d*_bs_\d{4}", r["name"])]
    assert len(calls) - len(follow_up) <= pp.SHARE_LIMIT
    assert len(follow_up) <= pp.FOLLOW_UP_BUDGET and len(calls) <= pp.SHARE_LIMIT + pp.FOLLOW_UP_BUDGET
    assert all(
        int(r["name"].split("_")[-1]) in pp.RETRY_BS_YEARS for r in follow_up
    ), "the follow-up budget was spent on a table outside RETRY_BS_YEARS"
    assert len({(r["family"], r["name"]) for r in calls}) == len(calls), "a page was fetched twice"


def test_every_year_from_2002_has_a_year_page_and_a_recorded_outcome_per_table(series):
    years = pp.fixture_dir("pboc")
    latest = max(series["years"])
    assert latest >= 2026
    notes = {(r["kind"], r["name"]) for r in _evidence("pboc")}
    for year in range(pp.FIRST_MS_YEAR, latest + 1):
        assert (years / f"year_{year}.meta.json").is_file(), f"year page {year} not recorded"
        assert ("fact", f"year_{year}_located") in notes, f"year {year}: located fact missing"
        entry = series["years"].get(year, {})
        if year >= pp.FIRST_BS_YEAR:
            outcome = "bs" in entry or ("not_run", f"bs_{year}_not_linked") in notes
            assert outcome, f"{year}: Balance Sheet has neither a fixture nor a not-linked record"
        ms_outcome = "ms" in entry or "survey" in entry or ("not_run", f"ms_{year}_not_linked") in notes
        assert ms_outcome, f"{year}: Money Supply has neither a fixture nor a not-linked record"


def test_a_dead_link_is_marked_missing_and_never_parsed_as_zero(series):
    evidence = {(r["kind"], r["name"]) for r in _evidence("pboc")}
    for year, kinds in series["years"].items():
        for kind, entry in kinds.items():
            if entry["state"] == "dead":
                assert ("fact", f"{kind}_{year}_missing") in evidence
                assert "values" not in entry
            else:
                assert 1 <= len(entry["periods"]) <= 12
                assert all(p.startswith(f"{year}.") for p in entry["periods"]), f"{kind}_{year}: foreign periods"
    for values in (series["m2"], series["pboc_assets"]):
        assert all(Decimal(v) > 0 for v in values.values())


def test_cn_m2_equals_the_recompute_and_every_missing_month_has_a_dead_or_unlinked_table(series):
    """Months absent from cn_m2.csv are exactly those whose year has no live Money Supply or survey table."""
    rows, prov = _read_input("cn_m2")
    assert rows == series["m2"]
    for month in pp._all_months("2003-01", max(rows)):
        if month in rows:
            continue
        kinds = series["years"].get(int(month[:4]), {})
        live = [e for k, e in kinds.items() if k in ("ms", "survey") and e["state"] == "parsed"]
        for entry in live:  # a live table may only lack the month as an empty cell
            assert entry["values"].get(month.replace("-", ".")) is None, f"{month} is in a table but not in the csv"
    assert prov["series_id"] == "cn_m2" and prov["role"] == "input" and prov["time_basis"] == "month_end_stock"
    assert prov["first"] == min(rows) and prov["count"] == len(rows) and prov["last"] == max(rows)
    assert set(prov) == PROV_KEYS - {"source_chain"}
    assert prov["vintage"] == "current vintage" and prov["unit"] == "100 million yuan"
    for fixture in prov["fixtures"]:
        assert (ROOT / fixture).is_file()


def test_cn_m2_covers_every_month_from_2003_01_to_the_latest_pboc_month(series):
    rows, prov = _read_input("cn_m2")
    months = pp._all_months("2003-01", max(rows))
    assert [m for m in months if m not in rows] == []
    assert min(rows) == "2003-01" and max(rows) == max(series["pboc_assets"])
    assert any("survey_2003" in f for f in prov["fixtures"]), "2003 comes from the monetary survey table"
    assert "survey" in prov["construction"] and "2003=survey" in prov["construction"]


def test_cn_pboc_assets_takes_the_pboc_value_else_bis_times_10(series):
    rows, prov = _read_input("cn_pboc_assets")
    pboc, bis10 = series["pboc_assets"], {m: pp.bis_times_10(v) for m, v in series["bis"].items()}
    last_pboc = max(pboc)
    expected = {}
    for month in pp._all_months("2002-12", last_pboc):
        if month in pboc:
            expected[month] = (pboc[month], "pboc_table")
        elif month in bis10:
            expected[month] = (bis10[month], "bis")
    assert rows == {m: v for m, (v, _s) in expected.items()}
    assert prov["source_chain"] == {m: s for m, (_v, s) in expected.items()}
    assert set(prov) == PROV_KEYS and set(prov["source_chain"].values()) <= {"pboc_table", "bis"}
    bis_months = sorted(m for m, s in prov["source_chain"].items() if s == "bis")
    assert [f["obs_date"] for f in prov["flags"]] == bis_months
    assert all(f["flag"] == "bis_backfill" for f in prov["flags"])
    assert prov["first"] == "2002-12" and prov["last"] == last_pboc and prov["count"] == len(rows)


def test_cn_pboc_assets_bis_is_bis_where_bis_covers_else_pboc(series):
    rows, prov = _read_input("cn_pboc_assets_bis")
    bis10 = {m: pp.bis_times_10(v) for m, v in series["bis"].items()}
    bis_last = max(bis10)
    assert prov["role"] == "variant" and prov["input_id"] == "cn_pboc_assets"
    for month, value in rows.items():
        if month <= bis_last and month in bis10:
            assert value == bis10[month] and prov["source_chain"][month] == "bis"
        else:
            assert value == series["pboc_assets"][month] and prov["source_chain"][month] == "pboc_table"
    assert max(rows) == max(series["pboc_assets"])


def _write_fixture(root, name, status, body):
    directory = root / "pboc"
    directory.mkdir(parents=True, exist_ok=True)
    (directory / f"{name}.htm").write_bytes(body)
    meta = {"name": name, "ext": "htm", "status": status, "headers": {"date": "d"}, "sha256": "x",
            "url": f"https://www.pbc.gov.cn/diaochatongjisi/{name}.htm"}
    (directory / f"{name}.meta.json").write_text(json.dumps(meta), encoding="utf-8")


def test_a_table_that_answered_404_and_later_200_is_live_and_a_never_live_one_stays_dead(tmp_path):
    live = table_html().encode("gb18030")
    dead = b"<html><head><title>404 Not Found</title></head></html>"
    _write_fixture(tmp_path, "ms_2005", 404, dead)
    _write_fixture(tmp_path, "recheck_ms_2005", 404, dead)
    _write_fixture(tmp_path, "recheck2_ms_2005", 200, live)
    _write_fixture(tmp_path, "ms_2006", 404, dead)
    _write_fixture(tmp_path, "retry_ms_2006", 404, dead)
    years = pp.load_year_tables(str(tmp_path))
    flipped, never = years[2005]["ms"], years[2006]["ms"]
    assert flipped["state"] == "parsed" and flipped["attempt"] == "recheck2_ms_2005"
    assert [a["http_status"] for a in flipped["attempts"]] == [404, 404, 200]
    assert flipped["values"]["2003.01"] == "100.5"
    assert never["state"] == "dead" and "values" not in never
    assert [a["name"] for a in never["attempts"]] == ["ms_2006", "retry_ms_2006"]
    values, origin, _skipped = pp.collect_monthly(years, ("ms", "survey"))
    assert set(origin.values()) == {flipped["fixture"]} and "2003-01" in values


def test_balance_sheet_follow_up_attempts_are_kept_in_order_and_the_budget_is_enforced(tmp_path, monkeypatch):
    live = table_html().encode("gb18030")
    dead = b"<html><head><title>404 Not Found</title></head></html>"
    _write_fixture(tmp_path, "bs_2005", 404, dead)
    _write_fixture(tmp_path, "retry_bs_2005", 404, dead)
    _write_fixture(tmp_path, "retry2_bs_2005", 200, live)
    _write_fixture(tmp_path, "bs_2006", 404, dead)
    _write_fixture(tmp_path, "retry_bs_2006", 404, dead)
    years = pp.load_year_tables(str(tmp_path))
    assert [a["name"] for a in years[2005]["bs"]["attempts"]] == ["bs_2005", "retry_bs_2005", "retry2_bs_2005"]
    assert years[2005]["bs"]["state"] == "parsed" and years[2005]["bs"]["attempt"] == "retry2_bs_2005"
    assert years[2006]["bs"]["state"] == "dead"
    # the follow-up Puller raises the share to 110 + 14 and no further
    monkeypatch.setattr(pp.pull_history, "count_calls", lambda families=None: 110 if families else 130)
    pp.Puller(follow_up=True)._check_share()
    monkeypatch.setattr(pp.pull_history, "count_calls", lambda families=None: 124 if families else 130)
    with pytest.raises(pp.ShareExceeded):
        pp.Puller(follow_up=True)._check_share()
    monkeypatch.setattr(pp.pull_history, "count_calls", lambda families=None: 110 if families else 130)
    with pytest.raises(pp.ShareExceeded):
        pp.Puller()._check_share()


def test_a_month_given_two_different_values_by_two_tables_fails_closed(tmp_path):
    live_a = table_html().encode("gb18030")
    live_b = table_html().replace("100.5", "999.9").encode("gb18030")
    _write_fixture(tmp_path, "ms_2005", 200, live_a)
    _write_fixture(tmp_path, "survey_2005", 200, live_b)
    with pytest.raises(ValueError, match="2003-01"):
        pp.collect_monthly(pp.load_year_tables(str(tmp_path)), ("ms", "survey"))


def test_the_two_chains_agree_to_rounding_where_both_sources_exist(series):
    common = sorted(set(series["pboc_assets"]) & set(series["bis"]))
    assert common, "no common month between the PBOC tables and BIS"
    worst = pp.max_relative_difference(series["pboc_assets"], series["bis"], common)
    assert worst < Decimal("1e-5"), f"PBOC and BIS x10 differ by {worst}"
