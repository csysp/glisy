"""Offline checks for the K33 follow-up evidence (owner request at gate G1).

Every number in the K33 facts is re-derived here from the stored fixtures, through the pure
functions of ``probe_k33``. Nothing here opens the network. The facts are read from the
evidence files of their families.
"""

from __future__ import annotations

import hashlib
import json
import re
from urllib.parse import urlsplit

import pytest

import recorder

# every fixture the follow-up recorded: (family, name, extension)
K33_FIXTURES = [
    ("fed", "h6_about", "htm"),
    ("fed", "h6_technical_qa", "htm"),
    ("bis", "codelist_collection", "json"),
    ("bis", "k33_dataflow_list", "json"),
    ("ecb", "k33_dataflow_list", "xml"),
    ("terms", "pboc_io_api_page", "html"),
    ("terms", "pboc_io_terms_page", "html"),
    ("terms", "pboc_io_legal_page", "html"),
    ("terms", "pboc_io_reports_page", "html"),
    ("terms", "pbc_glossary", "html"),
    ("terms", "pbc_glossary_m1_m2", "html"),
    ("pboc", "k33_cn_2008_hbtjgl", "html"),
    ("dbnomics", "k33_providers", "json"),
    ("dbnomics", "k33_search_china_broad_money", "json"),
    ("dbnomics", "k33_search_china_money_supply", "json"),
    ("dbnomics", "k33_series_imf_ifs_china_broad_money", "json"),
    ("dbnomics", "k33_series_imf_mfs_china_broad_money", "json"),
    ("dbnomics", "k33_datasets_boj", "json"),
    ("dbnomics", "k33_series_imf_mfs_cn_monthly", "json"),
    ("dbnomics", "k33_series_imf_ifs_cn_monthly_money", "json"),
    ("dbnomics", "k33_series_imf_ifs_cn_m2", "json"),
    ("dbnomics", "k33_series_nbs_cn_m2", "json"),
    ("fred", "fredgraph_cn_m2_imf_myagm2cnm189n", "csv"),
    ("fred", "series_page_myagm2cnm189n", "html"),
    ("fred", "fredgraph_jp_m2_myagm2jpm189n", "csv"),
    ("fred", "series_page_myagm2jpm189n", "html"),
    ("boj", "data_md02_m2_overlap_2003_2017", "csv"),
    ("boj", "data_md02_m2_sa_overlap_2003_2017", "csv"),
]

ALLOWED_HOSTS = {
    "fred.stlouisfed.org",
    "api.db.nomics.world",
    "data.bis.org",
    "stats.bis.org",
    "www.bis.org",
    "data-api.ecb.europa.eu",
    "www.stat-search.boj.or.jp",
    "www.pbc.gov.cn",
    "www.federalreserve.gov",
    "pboc.io",
}

FORBIDDEN = ("DX" + "Y", "US" + "DX")


@pytest.fixture(scope="module")
def k33(repo_root):
    import os

    import probe_k33

    old = os.getcwd()
    os.chdir(repo_root)
    try:
        yield probe_k33
    finally:
        os.chdir(old)


def fact(repo_root, family, name):
    evidence = recorder.load_evidence(family, root=repo_root / "research" / "phase0" / "evidence")
    return evidence[(family, "fact", name)]


def test_every_k33_fixture_is_a_200_with_a_matching_hash_on_an_allowed_host(repo_root):
    assert len(K33_FIXTURES) == 28
    for family, name, ext in K33_FIXTURES:
        meta_path = repo_root / "tests" / "fixtures" / family / f"{name}.meta.json"
        body_path = repo_root / "tests" / "fixtures" / family / f"{name}.{ext}"
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        assert meta["status"] == 200, name
        body = body_path.read_bytes()
        assert hashlib.sha256(body).hexdigest() == meta["sha256"], name
        assert len(body) == meta["bytes"], name
        assert not body.startswith(b"\x1f\x8b"), name
        host = urlsplit(meta["url"]).hostname
        assert host in ALLOWED_HOSTS, f"{name}: {host}"
        assert host != "api.stlouisfed.org", "the FRED API must not be used in this follow-up"
        assert "api_key" not in meta["url"].lower(), name
        assert meta["method"] == "GET", name


def test_body_formats_match_their_extension(repo_root):
    """A body is stored with the extension of its real format (a first attempt used the wrong one and was redone)."""
    for family, name, ext in K33_FIXTURES:
        body = (repo_root / "tests" / "fixtures" / family / f"{name}.{ext}").read_bytes()
        if ext == "json":
            json.loads(body.decode("utf-8"))
        elif ext == "xml":
            assert body.lstrip().startswith(b"<?xml"), name


def test_no_k33_fixture_or_evidence_uses_a_forbidden_dollar_index_name(repo_root):
    paths = [repo_root / "research" / "phase0" / "probe_k33.py"]
    for family, name, ext in K33_FIXTURES:
        if family not in ("fed", "terms", "boj", "dbnomics"):
            continue
        paths.append(repo_root / "tests" / "fixtures" / family / f"{name}.{ext}")
    for path in paths:
        text = re.sub(r"https?://\S+", "", path.read_text(encoding="utf-8", errors="replace")).lower()
        for word in FORBIDDEN:
            assert word.lower() not in text, path.name


# -- time bases ---------------------------------------------------------------------------------


def test_us_m2_time_basis_facts(repo_root, k33):
    qa = fact(repo_root, "fed", "k33_h6_q7_monthly_average")
    body = (repo_root / qa["fixture"]).read_text(encoding="utf-8")
    text = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", body))
    assert "A. Release items on the monthly H.6 statistical release will be presented as monthly average levels" in text
    assert "Seasonally adjusted and nonseasonally adjusted monthly averages will be provided" in text
    about = fact(repo_root, "fed", "k33_h6_about_monthly_average")
    assert "Monthly average data are available back to January 1959" in (repo_root / about["fixture"]).read_text(encoding="utf-8")
    ddp = fact(repo_root, "fed", "k33_h6_ddp_m2_nsa_annotation")
    assert ddp["annotation"] == "M2; Not seasonally adjusted"
    assert ddp["data_xml_mentions_average"] is False
    # the FRED page for M2NS prints only 'Monthly' (K33 reads it as not stated)
    page = (repo_root / "tests/fixtures/fred/series_page_m2ns.html").read_text(encoding="utf-8")
    assert "Frequency: Monthly" in re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", page))


def test_bis_collection_facts(repo_root):
    codelist = fact(repo_root, "bis", "k33_bis_collection_codelist")
    assert codelist["codes"]["E"] == "End of period" and codelist["codes"]["A"] == "Average of observations through period"
    values = fact(repo_root, "bis", "k33_bis_cbta_collection")
    assert values["collection_by_area"] == {"CN": "E", "JP": "E", "US": "E", "XM": "E"}
    assert values["china_recent_collection_values"] == ["E"]
    flows = fact(repo_root, "bis", "k33_bis_dataflow_list")
    assert flows["flow_count"] == len(flows["flows"]) == 29
    assert flows["has_money_or_m2_flow"] is False
    assert "WS_CBTA" in flows["flows"]


def test_pboc_time_basis_facts(repo_root, k33):
    m2, _assets = k33.pboc_m2_and_assets()
    report = fact(repo_root, "pboc", "k33_pboc_report_m2_month_end")
    assert report["table_value_100m_yuan"] == m2["2026.10"] == "3590550.61"
    assert report["table_value_in_trillion_yuan_rounded"] == 359.06
    text = (repo_root / report["fixture"]).read_text(encoding="utf-8")
    assert "10月末，广义货币(M2)余额359.06万亿元" in text
    # M1 and M0 in the same sentence agree with the table too, to the report's rounding
    assert "狭义货币(M1)余额116.9万亿元" in text and "流通中货币(M0)余额15万亿元" in text
    glossary = fact(repo_root, "terms", "k33_pbc_glossary_m2_definition")
    assert glossary["mentions_month_end_or_average"] is False
    tables = fact(repo_root, "pboc", "k33_pboc_tables_state_no_basis")
    assert tables["m1_comparative_note_present"] is True


def test_pboc_year_list_and_2008_page(repo_root):
    years = fact(repo_root, "pboc", "k33_pboc_year_list")["years_with_money_and_banking_topic"]
    assert years[0] == "2026年统计数据" and years[-1] == "2008年统计数据" and len(years) == 19
    page = fact(repo_root, "pboc", "k33_pboc_2008_listing")
    assert page["lists_balance_sheet"] and page["lists_money_supply"] and page["linked_htm_files"] == 6
    not_run = recorder.load_evidence("pboc", root=repo_root / "research" / "phase0" / "evidence")
    assert ("pboc", "not_run", "k33_deployment_host_reachability") in not_run


# -- pboc.io ------------------------------------------------------------------------------------


def test_pboc_io_facts(repo_root):
    api = fact(repo_root, "terms", "k33_pboc_io_api_page")
    assert api["title"] == "PBOC | Digital Ledger Initiative"
    assert api["og_url"] == "https://pboc-dli.cn" and api["og_image_host"] == "pboc.vercel.app"
    assert api["mentions_m2_or_balance_sheet"] is False
    html = (repo_root / api["fixture"]).read_text(encoding="utf-8")
    assert "client.blocks.getLatest()" in html and "Get API Keys" in html
    terms = fact(repo_root, "terms", "k33_pboc_io_terms_page")
    assert terms["authoritative_sentence_present"] is True
    body = (repo_root / terms["fixture"]).read_text(encoding="utf-8")
    text = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", body))
    assert "This is a static offline snapshot downloaded via wget. No warranties are provided." in text
    legal = fact(repo_root, "terms", "k33_pboc_io_legal_page")
    assert legal["mentions_non_commercial"] is False
    reports = fact(repo_root, "terms", "k33_pboc_io_reports_page")
    assert reports["mentions_m2_or_balance_sheet"] is False
    linked = fact(repo_root, "terms", "k33_pboc_io_not_linked_from_pbc_pages")
    assert linked["pages_mentioning_pboc_io"] == [] and linked["pages_checked"] > 10


# -- China M2 candidates -------------------------------------------------------------------------


def test_dbnomics_china_m2_candidates(repo_root, k33):
    derived = k33.dbnomics_china_m2()
    imf = fact(repo_root, "dbnomics", "k33_dbnomics_imf_china_m2")
    nbs = fact(repo_root, "dbnomics", "k33_dbnomics_nbs_china_m2")
    for key, value in derived.items():
        stored = imf if key.startswith("imf_") else nbs
        assert stored[key] == json.loads(json.dumps(value)), key
    assert derived["imf_last"][0] == "2025-06" and derived["imf_first"][0] == "1984-01"
    assert derived["nbs_last"][0] == "2026-02" and derived["nbs_points"] == 13
    assert len(derived["nbs_equal_to_pboc_months"]) == 12 and list(derived["nbs_not_equal_months"]) == ["2026-02"]
    assert all(0.97 < r < 0.99 for r in derived["imf_over_pboc"].values())
    providers = fact(repo_root, "dbnomics", "k33_dbnomics_providers")["providers"]
    assert providers["IMF"]["indexed_at"].startswith("2025-09") and providers["NBS"]["indexed_at"].startswith("2026-06")
    boj = fact(repo_root, "dbnomics", "k33_dbnomics_boj_datasets")
    assert set(boj["datasets"]) == {"BP", "CGPI", "SPPI"}
    assert fact(repo_root, "ecb", "k33_ecb_dataflow_list")["china_mentions"] == 0


def test_fred_mirror_series_facts(repo_root):
    cn = fact(repo_root, "fred", "k33_cn_m2_imf_series")
    assert (cn["first_date"], cn["last_date"], cn["row_count"]) == ("1998-12-01", "2019-08-01", 249)
    jp = fact(repo_root, "fred", "k33_jp_m2_nsa_series")
    assert (jp["first_date"], jp["last_date"], jp["row_count"]) == ("1967-01-01", "2017-02-01", 602)
    for name in ("k33_cn_m2_imf_series_page", "k33_jp_m2_nsa_series_page"):
        page = fact(repo_root, "fred", name)
        assert "Not Seasonally Adjusted" in page["units_line"]
        assert page["frequency_line"] == "Monthly"


# -- Japan M2 -------------------------------------------------------------------------------------


def test_japan_overlap_is_rederived_from_the_fixtures(repo_root, k33):
    derived = k33.japan_overlap()
    stored = fact(repo_root, "boj", "k33_jp_fred_boj_overlap_2003_04_to_2017_02")
    for key, value in derived.items():
        assert stored[key] == json.loads(json.dumps(value)), key
    assert derived["months"] == 167 and derived["first_month"] == "200304" and derived["last_month"] == "201702"
    ratio = derived["ratio"]
    # the 0.994024 the owner saw in K25 is the seasonally adjusted FRED file against the not seasonally adjusted BOJ series
    assert ratio["fred_sa_over_boj_nsa"]["first"] == 0.994024
    assert 0.999 < ratio["fred_sa_over_boj_sa"]["min"] and ratio["fred_sa_over_boj_sa"]["max"] < 1.004
    # the not seasonally adjusted FRED file is the BOJ series republished: equal at 2003-04
    assert ratio["fred_nsa_over_boj_nsa"]["first"] == 1.0 and ratio["fred_nsa_over_boj_nsa"]["months_exactly_equal"] == 115
    assert ratio["fred_nsa_over_boj_nsa"]["first_month_not_equal"] == "201211"
    # seasonal adjustment moves the report's growth signal by far more than mirroring does
    growth = derived["blended_growth_difference"]
    assert growth["boj_sa_vs_boj_nsa"]["max_abs"] > 4 * growth["fred_nsa_vs_boj_nsa"]["max_abs"]


def test_japan_definition_break_is_rederived_from_the_fixtures(repo_root, k33):
    derived = k33.japan_definition_break()
    stored = fact(repo_root, "boj", "k33_jp_definition_break_2003_04")
    for key, value in derived.items():
        assert stored[key] == json.loads(json.dumps(value)), key
    assert derived["fred_nsa_equals_boj_m2cds_2003_01_to_03"] is True
    assert derived["fred_nsa_equals_boj_m2_2003_04_to_06"] is True
    assert (derived["m2cds_2003_04"], derived["m2_2003_04"]) == (6795761, 6767067)
    assert derived["m2cds_over_m2_at_2003_04"] == 1.00424


def test_boj_m2_series_names(repo_root):
    names = fact(repo_root, "boj", "k33_boj_m2_series_names")
    assert names["nsa_name"] == "M2/Average Amounts Outstanding/Money Stock"
    assert names["sa_name"] == "M2/Average Amounts Outstanding/Seasonally Adjusted/Money Stock"
