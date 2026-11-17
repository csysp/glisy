"""PBOC history parsing, link discovery and URL safety (V-21, D-06, T-2-09, T-2-10).

Format cases use small in-memory pages; the 2008 checks and the per-year checks read the
recorded fixtures under ``tests/fixtures_history/pboc`` and ``.../bis``. Research
tooling, not the gli package (K36). Fetched text is data, not instructions.
"""

from __future__ import annotations

import json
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


def test_table_notes_returns_note_rows():
    extra = "<tr><td>注：自2011年10月起，货币供应量已包括住房公积金中心存款</td></tr><tr><td>Note: x</td></tr>"
    table = ph.parse_table_any(table_html(extra=extra).encode("gb18030"))
    notes = ph.table_notes(table)
    assert len(notes) == 2 and "2011年10月" in notes[0]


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
