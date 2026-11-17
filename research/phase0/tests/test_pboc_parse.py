"""Offline re-parse of the recorded PBOC tables (D-18, ROADMAP SC2).

Everything here reads fixtures under tests/fixtures/pboc/ and the pboc evidence
file; nothing touches the network. The parser must fail closed when the header
row, the unit row or the neighbouring labels are missing.
"""

from __future__ import annotations

import pytest

import parse_pboc as pp
import recorder

FIXTURES = "tests/fixtures/pboc"


@pytest.fixture(scope="module")
def facts(request):
    root = request.config.rootpath
    return recorder.load_evidence("pboc", root=root / "research" / "phase0" / "evidence")


def _fact(facts, name):
    return facts[("pboc", "fact", name)]


def _raw(repo_root, name):
    return (repo_root / FIXTURES / name).read_bytes()


def _synthetic(rows_html: str) -> bytes:
    return f"<html><body><table>{rows_html}</table></body></html>".encode("gb18030")


HEADER = "<tr><td>项目 Item</td><td>2026.01</td><td>2026.02</td></tr>"
UNIT = "<tr><td>Unit: 100 Million Yuan</td></tr>"
TA = "<tr><td>总资产 Total Assets</td><td>1.00</td><td></td></tr>"


# -- Task 1: balance sheet ----------------------------------------------------


def test_balance_sheet_header_unit_and_title(repo_root):
    table = pp.parse_table(_raw(repo_root, "cn_2026_balance_sheet.htm"))
    assert table["periods"][0] == "2026.01"
    assert any("100 Million Yuan" in u for u in table["unit_text"])
    assert any("Balance Sheet of Monetary Authority" in t for t in table["title_rows"])


def test_total_assets_latest_equals_recorded_fact(repo_root, facts):
    table = pp.parse_table(_raw(repo_root, "cn_2026_balance_sheet.htm"))
    series = pp.total_assets(table)
    period, value = pp.latest_period(series)
    fact = _fact(facts, "pboc_total_assets_latest")
    assert (period, value) == (fact["period"], fact["value_as_published"])
    assert fact["encoding"] == "gb18030"
    # empty cells are 'not yet published', never zero
    assert all(v is None or v != "" for v in series.values())
    assert series == _fact(facts, "pboc_total_assets_2026")["values"]


def test_unit_fact_is_the_english_unit_text(repo_root, facts):
    fact = _fact(facts, "pboc_bs_2026_unit")
    assert fact["value_as_published"] in pp.decode_attachment(_raw(repo_root, "cn_2026_balance_sheet.htm"))
    assert "100 Million Yuan" in fact["value_as_published"]


def test_missing_unit_row_fails_closed():
    with pytest.raises(ValueError, match="unit row"):
        pp.parse_table(_synthetic(HEADER + TA))


def test_missing_header_row_fails_closed():
    with pytest.raises(ValueError, match="header row"):
        pp.parse_table(_synthetic(UNIT + TA))


def test_missing_total_assets_label_fails_closed():
    table = pp.parse_table(_synthetic(HEADER + UNIT + "<tr><td>总负债 Total Liabilities</td><td>1</td><td>2</td></tr>"))
    with pytest.raises(ValueError, match="Total Assets"):
        pp.total_assets(table)


def test_empty_cell_is_none_and_latest_skips_it():
    table = pp.parse_table(_synthetic(HEADER + UNIT + TA))
    series = pp.total_assets(table)
    assert series == {"2026.01": "1.00", "2026.02": None}
    assert pp.latest_period(series) == ("2026.01", "1.00")


def test_short_row_fails_closed():
    table = pp.parse_table(_synthetic(HEADER + UNIT + "<tr><td>总资产 Total Assets</td><td>1.00</td></tr>"))
    with pytest.raises(ValueError, match="fewer value cells"):
        pp.total_assets(table)


def test_table_rows_collapses_nbsp_and_entities():
    rows = pp.table_rows("<table><tr><td>a&nbsp;&nbsp;b</td><td> c\n d &amp; e </td></tr></table>")
    assert rows == [["a b", "c d & e"]]


def test_decode_attachment_is_gb18030_not_declared_charset(repo_root):
    raw = _raw(repo_root, "cn_2026_balance_sheet.htm")
    text = pp.decode_attachment(raw)
    assert "总资产" in text and "Total Assets" in text


# -- Task 2: money supply, previous year, English site, release dates ---------------


def test_m2_parse_equals_the_facts(repo_root, facts):
    table = pp.parse_table(_raw(repo_root, "cn_2026_money_supply.htm"))
    series = pp.money_supply_m2(table)
    latest = _fact(facts, "pboc_m2_latest")
    assert pp.latest_period(series) == (latest["period"], latest["value_as_published"])
    assert series == _fact(facts, "pboc_m2_2026")["values"]
    assert any("100 Million Yuan" in u for u in table["unit_text"])


def test_m2_row_without_english_neighbour_fails_closed(repo_root):
    table = pp.parse_table(_raw(repo_root, "cn_2026_money_supply.htm"))
    rows = [r for r in table["rows"] if not any("Money & Quasi-money" in c for c in r)]
    assert len(rows) == len(table["rows"]) - 1  # the English label sits on its own row
    with pytest.raises(ValueError, match="Money & Quasi-money"):
        pp.money_supply_m2({**table, "rows": rows})


def test_m2_label_not_found_fails_closed():
    table = pp.parse_table(_synthetic(HEADER + UNIT + "<tr><td>货币（M1）</td><td>1</td><td>2</td></tr>"))
    with pytest.raises(ValueError, match="货币和准货币"):
        pp.money_supply_m2(table)


def test_previous_year_tables_hold_the_december_base(repo_root, facts):
    for fixture, fact_name in (
        ("cn_2025_balance_sheet.htm", "pboc_total_assets_2025_12"),
        ("cn_2025_money_supply.htm", "pboc_m2_2025_12"),
    ):
        table = pp.parse_table(_raw(repo_root, fixture))
        fact = _fact(facts, fact_name)
        assert table["periods"] == fact["table_periods"]
        assert table["periods"][0] == "2025.01" and table["periods"][-1] == "2025.12"
        series = (
            pp.total_assets(table) if "balance" in fixture else pp.money_supply_m2(table)
        )
        assert series["2025.12"] == fact["value_as_published"]


def test_unit_rows_exclude_footnotes_that_mention_the_word(repo_root):
    table = pp.parse_table(_raw(repo_root, "cn_2025_money_supply.htm"))
    assert all(u.startswith(("Unit", "单位")) for u in table["unit_text"])


def test_bucket_id_scheme_fact_matches_the_recorded_urls(repo_root, facts):
    fact = _fact(facts, "pboc_bucket_id_scheme")
    assert fact["bucket_2025"]["scheme"] == "numeric id"
    assert fact["bucket_2026"]["scheme"] == "slug"


def test_english_latest_period_equals_parsed_fixture(repo_root, facts):
    table = pp.parse_table(_raw(repo_root, "en_balance_sheet.htm"))
    period, value = pp.latest_period(pp.total_assets(table))
    fact = _fact(facts, "pboc_en_latest_period")
    assert (period, value) == (fact["period"], fact["value_as_published"])
    chinese = _fact(facts, "pboc_total_assets_latest")["period"]
    assert fact["english_site_current"] == (period >= chinese)
    assert fact["chinese_site_latest_period"] == chinese


def test_release_dates_match_the_list_fixture(repo_root, facts):
    import probe_china

    path = repo_root / FIXTURES / "cn_fsr_list.html"
    entries = probe_china._report_entries(pp.decode_page(path.read_bytes()), probe_china.FSR_LIST_URL)
    fact = _fact(facts, "pboc_release_dates")
    recorded = [(e["title"], e["published"], e["reference_month"], e["kind"]) for e in fact["entries"]]
    assert recorded == [(t, pub, ref, kind) for t, _u, pub, ref, kind in entries]
    assert fact["value_as_published"] == entries[0][2]
    months = {ref for _t, _p, ref, kind in recorded if kind == "month"}
    assert {"2026-01", "2026-02"} <= months


def test_release_lag_is_month_end_to_last_modified(facts):
    import datetime as dt
    from email.utils import parsedate_to_datetime

    lag = _fact(facts, "pboc_release_lag")["lags"]["total_assets"]
    latest = _fact(facts, "pboc_total_assets_latest")
    modified = parsedate_to_datetime(latest["last_modified"]).date()
    assert lag["last_modified_utc_date"] == modified.isoformat()
    assert lag["lag_days"] == (modified - dt.date.fromisoformat(lag["month_end"])).days


# -- link guard (T-1-14) --------------------------------------------------------


@pytest.mark.parametrize(
    "url",
    [
        "https://example.com/diaochatongjisi/x.htm",
        "http://www.pbc.gov.cn/diaochatongjisi/x.htm",
        "https://www.pbc.gov.cn/other/x.htm",
        "https://www.pbc.gov.cn.evil.example/diaochatongjisi/x.htm",
        "https://user@www.pbc.gov.cn/diaochatongjisi/x.htm",
        "https://www.pbc.gov.cn:8443/diaochatongjisi/x.htm",
        "https://www.pbc.gov.cn/diaochatongjisi/../secret",
    ],
)
def test_allowed_pbc_url_rejects(url):
    assert not pp.allowed_pbc_url(url)


@pytest.mark.parametrize(
    "url",
    [
        "https://www.pbc.gov.cn/diaochatongjisi/116219/index.html",
        "https://www.pbc.gov.cn/en/3688247/3688975/index.html",
    ],
)
def test_allowed_pbc_url_accepts(url):
    assert pp.allowed_pbc_url(url)


def test_extract_links_resolves_relative_and_skips_script_links():
    html_text = '<a href="/diaochatongjisi/a.htm">A</a><a href="javascript:void(0)">J</a><a href="b.htm">B</a>'
    links = pp.extract_links(html_text, "https://www.pbc.gov.cn/diaochatongjisi/x/index.html")
    assert links == [
        ("A", "https://www.pbc.gov.cn/diaochatongjisi/a.htm"),
        ("B", "https://www.pbc.gov.cn/diaochatongjisi/x/b.htm"),
    ]
