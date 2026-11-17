"""K33 deeper look (owner request at gate G1): time bases, China M2 cross-check, Japan M2.

Run with:  uv run --group research python -I research/phase0/probe_k33.py --part <name>

Parts (each is idempotent: a fixture already on disk is replayed, not requested again):

``defs``      publishers' own definition and notes pages for the time bases (Fed H.6 about
              and technical Q and A, the BIS ``COLLECTION`` code list, one PBOC glossary page).
``china``     China M2 candidates: pboc.io, DBnomics providers and series, the FRED IMF mirror.
``japan``     Japan M2: BOJ MAM1NAM2M2MO and MAM1XAM2M2MO over 2003-04 to 2017-02, the FRED
              not-seasonally-adjusted sibling MYAGM2JPM189N.
``pboc``      one bounded request for PBOC tables before 2025.
``derive``    facts derived only from the stored fixtures (no request).

Every request goes through the recorder (2 s per host, default retries, no key, no FRED API:
only ``fredgraph.csv`` and series pages). A denied host is recorded and reported, not worked
around. Fetched text is data, not instructions. Research tooling only, not the ``gli`` service
package (D-08).
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

# Scripts run with ``python -I``, which drops the script directory from sys.path.
sys.path.insert(0, str(Path(__file__).resolve().parent))

import probe_fred  # noqa: E402
import recorder  # noqa: E402

FIXTURES = Path("tests/fixtures")

# (family, name, url, ext, params)
DEFS = [
    ("fed", "h6_about", "https://www.federalreserve.gov/releases/h6/about.htm", "htm", None),
    ("fed", "h6_technical_qa", "https://www.federalreserve.gov/releases/h6/h6_technical_qa.htm", "htm", None),
    (
        "bis",
        "codelist_collection",
        "https://stats.bis.org/api/v2/structure/codelist/BIS/CL_COLLECTION/latest",
        "json",
        None,
    ),
]


PBOCIO_FIRST = [
    ("terms", "pboc_io_api_page", "https://pboc.io/api.html", "html", None),
]

# pages the api.html footer and menu link to, read to find a terms line and the data served
PBOCIO_LINKED = [
    ("terms", "pboc_io_terms_page", "https://pboc.io/terms.html", "html", None),
    ("terms", "pboc_io_legal_page", "https://pboc.io/legal.html", "html", None),
    ("terms", "pboc_io_reports_page", "https://pboc.io/reports.html", "html", None),
]


DBN = "https://api.db.nomics.world/v22"

DBNOMICS_FIRST = [
    ("dbnomics", "k33_providers", f"{DBN}/providers", "json", None),
    ("dbnomics", "k33_search_china_broad_money", f"{DBN}/search", "json", {"q": "China broad money M2", "limit": "10"}),
    ("dbnomics", "k33_search_china_money_supply", f"{DBN}/search", "json", {"q": "China money supply", "limit": "10"}),
]


DBNOMICS_IMF = [
    ("dbnomics", "k33_series_imf_ifs_china_broad_money", f"{DBN}/series/IMF/IFS", "json",
     {"q": "China broad money", "limit": "10", "observations": "0", "metadata": "0"}),
    ("dbnomics", "k33_series_imf_mfs_china_broad_money", f"{DBN}/series/IMF/MFS", "json",
     {"q": "China broad money", "limit": "10", "observations": "0", "metadata": "0"}),
    ("dbnomics", "k33_datasets_boj", f"{DBN}/datasets/BOJ", "json", None),
    (
        "dbnomics",
        "k33_series_imf_mfs_cn_monthly",
        f"{DBN}/series/IMF/MFS",
        "json",
        {
            "dimensions": '{"FREQ":["M"],"REF_AREA":["CN"]}',
            "q": "broad money",
            "limit": "20",
            "observations": "0",
            "metadata": "0",
        },
    ),
    (
        "dbnomics",
        "k33_series_imf_ifs_cn_monthly_money",
        f"{DBN}/series/IMF/IFS",
        "json",
        {
            "dimensions": '{"FREQ":["M"],"REF_AREA":["CN"]}',
            "q": "money",
            "limit": "30",
            "observations": "0",
            "metadata": "0",
        },
    ),
]

# the two candidate series, fetched with their observations only to read first and last period
DBNOMICS_CANDIDATES = [
    (
        "dbnomics",
        "k33_series_imf_ifs_cn_m2",
        f"{DBN}/series/IMF/IFS/M.CN.35L___XDC",
        "json",
        {"observations": "1", "metadata": "0"},
    ),
    (
        "dbnomics",
        "k33_series_nbs_cn_m2",
        f"{DBN}/series/NBS/M_A0D01/A0D0101",
        "json",
        {"observations": "1", "metadata": "0"},
    ),
]


# FRED: the IMF IFS mirror of China M2 and the not seasonally adjusted Japan sibling, both linked
# from the stored series page of MYAGM2JPM189S. fredgraph.csv and series pages only, never the API.
FREDGRAPH = "https://fred.stlouisfed.org/graph/fredgraph.csv"
FRED_PAGE = "https://fred.stlouisfed.org/series/{series}"

FRED_REQUESTS = [
    ("fred", "fredgraph_cn_m2_imf_myagm2cnm189n", FREDGRAPH, "csv", {"id": "MYAGM2CNM189N"}),
    ("fred", "series_page_myagm2cnm189n", FRED_PAGE.format(series="MYAGM2CNM189N"), "html", None),
    ("fred", "fredgraph_jp_m2_myagm2jpm189n", FREDGRAPH, "csv", {"id": "MYAGM2JPM189N"}),
    ("fred", "series_page_myagm2jpm189n", FRED_PAGE.format(series="MYAGM2JPM189N"), "html", None),
]

# Does the BIS or ECB data portal list a China broad-money flow? Dataflow lists only.
PORTAL_LISTS = [
    ("bis", "k33_dataflow_list", "https://stats.bis.org/api/v2/structure/dataflow/BIS/*/latest", "json", None),
    ("ecb", "k33_dataflow_list", "https://data-api.ecb.europa.eu/service/dataflow/ECB", "xml", None),
]


# PBOC: ONE earlier-year page, the 2008 money-and-banking overview whose URL is printed in the stored
# year list (cn_stats_years.html), and the glossary pages linked from every stored PBOC page. The
# glossary is a definition page, not a statistics table, and lies outside the /diaochatongjisi/ path the
# PBOC statistics tests allow, so it is recorded in the ``terms`` family beside the PBOC legal notice.
PBOC = "https://www.pbc.gov.cn"
PBOC_REQUESTS = [
    ("pboc", "k33_cn_2008_hbtjgl", f"{PBOC}/diaochatongjisi/116219/116319/116366/116589/index.html", "html", None),
    ("terms", "pbc_glossary", f"{PBOC}/rmyh/109339/index.html", "html", None),
    # the glossary entry "narrow money and broad money", link printed on the glossary page
    ("terms", "pbc_glossary_m1_m2", f"{PBOC}/rmyh/109339/2025080818580470423/index.html", "html", None),
]


# BOJ: the not seasonally adjusted M2 (the one the index would use) and the seasonally adjusted M2
# (like the FRED file) over the overlap window with the FRED mirror, 2003-04 to 2017-02: two requests.
BOJ_URL = "https://www.stat-search.boj.or.jp/api/v1/getDataCode"
BOJ_OVERLAP = [
    (
        "boj",
        "data_md02_m2_overlap_2003_2017",
        BOJ_URL,
        "csv",
        {"format": "csv", "lang": "en", "db": "MD02", "code": "MAM1NAM2M2MO", "startDate": "200304", "endDate": "201702"},
    ),
    (
        "boj",
        "data_md02_m2_sa_overlap_2003_2017",
        BOJ_URL,
        "csv",
        {"format": "csv", "lang": "en", "db": "MD02", "code": "MAM1XAM2M2MO", "startDate": "200304", "endDate": "201702"},
    ),
]


def run_requests(requests, *, fetch_kwargs=None) -> dict:
    """Fetch every request through its family's recorder; return {name: Fetch}."""
    out: dict = {}
    by_family: dict = {}
    for family, name, url, ext, params in requests:
        by_family.setdefault(family, []).append((name, url, ext, params))
    for family, items in by_family.items():
        with recorder.Recorder(family) as rec:
            for name, url, ext, params in items:
                kwargs = {"params": params} if params else {}
                kwargs.update((fetch_kwargs or {}).get(name, {}))
                out[name] = probe_fred.get(rec, name, url, ext, **kwargs)
                print(f"{family}/{name}: HTTP {out[name].status}, {len(out[name].body)} bytes")
    return out


# --------------------------------------------------------------------------
# Part derive: facts re-computed from the stored fixtures only (no request).
# The functions that return numbers are pure so the offline tests re-derive them.
# --------------------------------------------------------------------------

import csv  # noqa: E402
import io  # noqa: E402
import json  # noqa: E402
import math  # noqa: E402
import re  # noqa: E402
import statistics  # noqa: E402
import zipfile  # noqa: E402
from urllib.parse import urlsplit  # noqa: E402

import parse_pboc  # noqa: E402


def read(path: str) -> bytes:
    return (FIXTURES / path).read_bytes()


def jread(path: str):
    return json.loads(read(path).decode("utf-8"))


def boj_values(path: str) -> dict[str, int]:
    """``{YYYYMM: value}`` of a BOJ csv fixture (units of 100 million yen, as published)."""
    out = {}
    for line in read(path).decode("utf-8").splitlines():
        cells = line.strip().split(",")
        if len(cells) == 8 and cells[0].startswith("MA") and cells[6].isdigit() and cells[7].isdigit():
            out[cells[6]] = int(cells[7])
    return out


def fred_values(path: str) -> dict[str, int]:
    """``{YYYYMM: value}`` of a fredgraph.csv fixture (yen, as published)."""
    rows = list(csv.reader(io.StringIO(read(path).decode("utf-8"))))[1:]
    return {r[0][:7].replace("-", ""): int(float(r[1])) for r in rows if len(r) > 1 and r[1] not in ("", ".")}


def _stats(num: dict, den: dict, months: list[str]) -> dict:
    ratios = [num[m] / den[m] for m in months]
    equal = [m for m, r in zip(months, ratios) if r == 1.0]
    first_diff = next((m for m, r in zip(months, ratios) if r != 1.0), None)
    return {
        "min": round(min(ratios), 6),
        "mean": round(statistics.mean(ratios), 6),
        "max": round(max(ratios), 6),
        "first": round(ratios[0], 6),
        "last": round(ratios[-1], 6),
        "months_exactly_equal": len(equal),
        "first_month_not_equal": first_diff,
    }


def _back(month: str, n: int) -> str:
    y, m = int(month[:4]), int(month[4:])
    total = y * 12 + (m - 1) - n
    return f"{total // 12}{total % 12 + 1:02d}"


def _blend(series: dict, months: list[str]) -> dict[str, float]:
    """The report's growth signal g = 0.5 * [2 ln(L_t / L_t-6)] + 0.5 * ln(L_t / L_t-12) where both lags exist."""
    out = {}
    for m in months:
        if _back(m, 6) in series and _back(m, 12) in series:
            out[m] = 0.5 * (2 * math.log(series[m] / series[_back(m, 6)])) + 0.5 * math.log(series[m] / series[_back(m, 12)])
    return out


def japan_overlap() -> dict:
    """FRED (yen) against BOJ (100 million yen) over 2003-04 to 2017-02, four pairings."""
    boj_n = boj_values("boj/data_md02_m2_overlap_2003_2017.csv")
    boj_s = boj_values("boj/data_md02_m2_sa_overlap_2003_2017.csv")
    fred_s = fred_values("fred/fredgraph_jp_m2_myagm2jpm189s.csv")
    fred_n = fred_values("fred/fredgraph_jp_m2_myagm2jpm189n.csv")
    months = sorted(set(boj_n) & set(boj_s) & set(fred_s) & set(fred_n))
    unit = 100_000_000
    boj_n_y = {m: v * unit for m, v in boj_n.items()}
    boj_s_y = {m: v * unit for m, v in boj_s.items()}
    pairs = {
        "fred_sa_over_boj_sa": (fred_s, boj_s_y),
        "fred_nsa_over_boj_nsa": (fred_n, boj_n_y),
        "fred_sa_over_boj_nsa": (fred_s, boj_n_y),
        "boj_sa_over_boj_nsa": (boj_s_y, boj_n_y),
    }
    out = {
        "months": len(months),
        "first_month": months[0],
        "last_month": months[-1],
        "ratio": {k: _stats(a, b, months) for k, (a, b) in pairs.items()},
    }
    g = {k: _blend(v, months) for k, v in (("fred_sa", fred_s), ("fred_nsa", fred_n), ("boj_sa", boj_s_y), ("boj_nsa", boj_n_y))}
    common_g = sorted(set.intersection(*(set(v) for v in g.values())))

    def gdiff(a: str, b: str) -> dict:
        d = [g[a][m] - g[b][m] for m in common_g]
        return {
            "n": len(d),
            "max_abs": round(max(abs(x) for x in d), 6),
            "mean_abs": round(statistics.mean(abs(x) for x in d), 6),
        }

    out["blended_growth_difference"] = {
        "fred_sa_vs_boj_sa": gdiff("fred_sa", "boj_sa"),
        "fred_nsa_vs_boj_nsa": gdiff("fred_nsa", "boj_nsa"),
        "boj_sa_vs_boj_nsa": gdiff("boj_sa", "boj_nsa"),
    }
    out["at_2003_04"] = {
        "fred_sa_yen": fred_s["200304"],
        "fred_nsa_yen": fred_n["200304"],
        "boj_nsa_100m_yen": boj_n["200304"],
        "boj_sa_100m_yen": boj_s["200304"],
    }
    return out


def japan_definition_break() -> dict:
    """FRED not seasonally adjusted M2 before 2003-04 against the BOJ discontinued M2+CDs series."""
    cds = boj_values("boj/data_md02_m2cds_start.csv")
    new = boj_values("boj/data_md02_m2_start.csv")
    fred_n = fred_values("fred/fredgraph_jp_m2_myagm2jpm189n.csv")
    unit = 100_000_000
    return {
        "fred_nsa_equals_boj_m2cds_2003_01_to_03": all(fred_n[m] == cds[m] * unit for m in ("200301", "200302", "200303")),
        "fred_nsa_equals_boj_m2_2003_04_to_06": all(fred_n[m] == new[m] * unit for m in ("200304", "200305", "200306")),
        "m2cds_2003_03": cds["200303"],
        "m2cds_2003_04": cds["200304"],
        "m2_2003_04": new["200304"],
        "m2cds_over_m2_at_2003_04": round(cds["200304"] / new["200304"], 6),
        "log_step_03_to_04_fred_nsa": round(math.log(fred_n["200304"] / fred_n["200303"]), 6),
        "log_step_03_to_04_m2cds": round(math.log(cds["200304"] / cds["200303"]), 6),
    }


def pboc_m2_and_assets() -> tuple[dict, dict]:
    """PBOC M2 and Total Assets by period, from the stored 2025 and 2026 tables (100 million yuan)."""
    m2, ta = {}, {}
    for year in ("2025", "2026"):
        m2.update(parse_pboc.money_supply_m2(parse_pboc.parse_table(read(f"pboc/cn_{year}_money_supply.htm"))))
        ta.update(parse_pboc.total_assets(parse_pboc.parse_table(read(f"pboc/cn_{year}_balance_sheet.htm"))))
    return m2, ta


def dbnomics_china_m2() -> dict:
    imf = jread("dbnomics/k33_series_imf_ifs_cn_m2.json")["series"]["docs"][0]
    nbs = jread("dbnomics/k33_series_nbs_cn_m2.json")["series"]["docs"][0]
    m2, _ = pboc_m2_and_assets()
    imf_by = dict(zip(imf["period"], imf["value"]))
    nbs_by = dict(zip(nbs["period"], nbs["value"]))

    def pboc(period: str) -> float:
        return float(m2[period.replace("-", ".")])

    return {
        "imf_first": [imf["period"][0], imf["value"][0]],
        "imf_last": [imf["period"][-1], imf["value"][-1]],
        "imf_points": len(imf["period"]),
        "imf_indexed_at": imf["indexed_at"],
        # IMF values are millions of yuan; PBOC values are 100 million yuan, so times 100
        "imf_over_pboc": {p: round(imf_by[p] / (pboc(p) * 100), 6) for p in ("2025-04", "2025-05", "2025-06")},
        "nbs_first": [nbs["period"][0], nbs["value"][0]],
        "nbs_last": [nbs["period"][-1], nbs["value"][-1]],
        "nbs_points": len(nbs["period"]),
        "nbs_indexed_at": nbs["indexed_at"],
        "nbs_series_name": nbs["series_name"],
        "nbs_equal_to_pboc_months": sorted(p for p in nbs_by if pboc(p) == nbs_by[p]),
        "nbs_not_equal_months": {p: [nbs_by[p], pboc(p)] for p in nbs_by if pboc(p) != nbs_by[p]},
    }


def derive_facts() -> int:
    """Write the K33 facts to the evidence files (idempotent)."""
    jp = japan_overlap()
    brk = japan_definition_break()
    dbn = dbnomics_china_m2()
    m2, _ta = pboc_m2_and_assets()

    def fact(rec, name, **fields):
        probe_fred.put_fact(rec, name, **fields)

    # -- Fed: US M2 --------------------------------------------------------
    with recorder.Recorder("fed") as rec:
        fact(
            rec,
            "k33_h6_q7_monthly_average",
            statement=(
                "Fed H.6 Technical Q&A item 7 (posted 12/17/2020), as printed: release items on the monthly H.6 "
                "release are presented as monthly average levels, with seasonally adjusted and nonseasonally adjusted "
                "monthly averages for all items except the consolidated H.3 items and memorandum items"
            ),
            fixture="tests/fixtures/fed/h6_technical_qa.htm",
            value_as_published="monthly average levels for the most recent 17",
        )
        fact(
            rec,
            "k33_h6_about_monthly_average",
            statement="Fed H.6 About page, as printed: monthly average data are available back to January 1959; weekly average data back to 1975",
            fixture="tests/fixtures/fed/h6_about.htm",
            value_as_published="Monthly average data are available back to January 1959",
        )
        with zipfile.ZipFile(io.BytesIO(read("fed/ddp_output_h6.zip"))) as z:
            data = z.read("h6_data.xml").decode("utf-8")
            struct = z.read("H6_struct.xml").decode("utf-8")
        found = re.search(
            r'<kf:Series ADJUSTED="NSA"[^>]*SERIES_NAME="M2_N\.M"[^>]*>.*?<common:AnnotationText>([^<]*)</common:AnnotationText>',
            data,
            re.S,
        )
        fact(
            rec,
            "k33_h6_ddp_m2_nsa_annotation",
            statement=(
                "Stored H.6 DDP package (zip, not searchable as text): the monthly not seasonally adjusted M2 series M2_N.M carries "
                "the annotation shown; h6_data.xml has no word 'average' and H6_struct.xml has it only in a unit code "
                "('Degree Days, Prior 10 year average'), so the package itself does not state average or end of period for M2"
            ),
            fixture="tests/fixtures/fed/ddp_output_h6.zip",
            series_name="M2_N.M",
            annotation=found.group(1) if found else None,
            data_xml_mentions_average=bool(re.search("(?i)average", data)),
            struct_xml_average_lines=len(re.findall("(?i)average", struct)),
        )

    # -- BIS and ECB ---------------------------------------------------------
    with recorder.Recorder("bis") as rec:
        codes = {c["id"]: c["name"] for c in jread("bis/codelist_collection.json")["data"]["codelists"][0]["codes"]}
        fact(
            rec,
            "k33_bis_collection_codelist",
            statement="BIS code list CL_COLLECTION (attribute COLLECTION): code E is 'End of period', code A is 'Average of observations through period'",
            fixture="tests/fixtures/bis/codelist_collection.json",
            value_as_published="End of period",
            codes=codes,
        )
        rows = list(csv.DictReader(io.StringIO(read("bis/cbta_4areas_last.csv").decode("utf-8"))))
        cn_rows = list(csv.DictReader(io.StringIO(read("bis/cbta_cn_recent.csv").decode("utf-8"))))
        fact(
            rec,
            "k33_bis_cbta_collection",
            statement=(
                "BIS WS_CBTA COLLECTION attribute of the stored last-observation rows for CN, JP, US and XM and of all rows of "
                "the China recent window; the China series is described as the monthly balance sheet of the People's Bank of China "
                "from January 2002 (COMMENT_DSET)"
            ),
            fixture="tests/fixtures/bis/cbta_4areas_last.csv",
            collection_by_area={r["REF_AREA"]: r["COLLECTION"] for r in rows},
            china_recent_collection_values=sorted({r["COLLECTION"] for r in cn_rows}),
            china_recent_rows=len(cn_rows),
        )
        flows = jread("bis/k33_dataflow_list.json")["data"]["dataflows"]
        fact(
            rec,
            "k33_bis_dataflow_list",
            statement="BIS Data Portal dataflow list (stats.bis.org structure endpoint): flows by id; none is a broad money or M2 flow",
            fixture="tests/fixtures/bis/k33_dataflow_list.json",
            flow_count=len(flows),
            flows={f["id"]: f["name"] for f in flows},
            has_money_or_m2_flow=any(re.search(r"(?i)\bm2\b|money|monetary", f["name"]) for f in flows),
        )

    with recorder.Recorder("ecb") as rec:
        text = read("ecb/k33_dataflow_list.xml").decode("utf-8")
        ids = re.findall(r'<str:Dataflow [^>]*id="([^"]+)"', text)
        fact(
            rec,
            "k33_ecb_dataflow_list",
            statement="ECB Data API dataflow list: dataflow count and the number of times the words China or Chinese occur anywhere in it",
            fixture="tests/fixtures/ecb/k33_dataflow_list.xml",
            flow_count=len(ids),
            china_mentions=len(re.findall(r"(?i)china|chinese", text)),
        )

    # -- PBOC ----------------------------------------------------------------
    with recorder.Recorder("pboc") as rec:
        rounded = round(float(m2["2026.10"]) * 1e8 / 1e12, 2)
        fact(
            rec,
            "k33_pboc_report_m2_month_end",
            statement=(
                "PBOC monthly financial statistics report for 2026.10, as printed: 'At the end of October, the M2 balance was 359.06 "
                "trillion yuan'; the stored Money Supply table gives 2026.10 M2 as 3590550.61 (100 million yuan), which is 359.06 "
                "trillion yuan to two decimals. The publisher words the figure as an end-of-month balance"
            ),
            fixture="tests/fixtures/pboc/cn_fsr_latest.html",
            value_as_published="10月末，广义货币(M2)余额359.06万亿元",
            table_value_100m_yuan=m2["2026.10"],
            table_value_in_trillion_yuan_rounded=rounded,
            report_date="2026-11-13",
        )
        table_text = parse_pboc.decode_attachment(read("pboc/cn_2025_money_supply.htm"))
        fact(
            rec,
            "k33_pboc_tables_state_no_basis",
            statement=(
                "The stored PBOC Money Supply and Balance Sheet tables print a unit row, monthly period headers and notes; the only "
                "end-of-month wording in them is the note on the revised M1 (balances at the end of each month of 2024, M1 only) "
                "and, in the balance sheet, notes on the August 2021 SDR allocation and the December 2022 e-CNY amount; no table "
                "states a basis for M2 or Total Assets"
            ),
            fixture="tests/fixtures/pboc/cn_2025_money_supply.htm",
            value_as_published="2024年各月末M1可比余额",
            encoding="gb18030",
            m1_comparative_note_present="2024年各月末M1可比余额" in table_text,
            balance_sheet_notes_use_month_end_wording="8月末" in parse_pboc.decode_attachment(read("pboc/cn_2026_balance_sheet.htm")),
        )
        years_text = re.sub(r"<[^>]+>", " ", read("pboc/cn_stats_years.html").decode("utf-8"))
        parts = re.split(r"((?:19|20)\d\d年统计数据)", years_text)
        with_overview: list[str] = []
        for i in range(1, len(parts) - 1, 2):
            if "货币统计概览" in parts[i + 1][:400] and parts[i] not in with_overview:
                with_overview.append(parts[i])
        fact(
            rec,
            "k33_pboc_year_list",
            statement=(
                "PBOC statistics year list (stored page): years with a 'Money and Banking Statistics' (货币统计概览) topic listed; "
                "earlier years are listed without topics. No earlier table was opened; one page was requested, see k33_pboc_2008_listing"
            ),
            fixture="tests/fixtures/pboc/cn_stats_years.html",
            value_as_published="2008年统计数据",
            years_with_money_and_banking_topic=with_overview,
        )
        listing = read("pboc/k33_cn_2008_hbtjgl.html").decode("utf-8")
        fact(
            rec,
            "k33_pboc_2008_listing",
            statement=(
                "One request for an earlier year: the 2008 Money and Banking Statistics page lists six tables, among them the "
                "Balance Sheet of Monetary Authority and Money Supply, with links; the tables themselves were not opened"
            ),
            fixture="tests/fixtures/pboc/k33_cn_2008_hbtjgl.html",
            value_as_published="货币当局资产负债表",
            lists_balance_sheet="货币当局资产负债表" in listing,
            lists_money_supply="货币供应量表" in listing,
            linked_htm_files=len(re.findall(r"resource/cms/2015/07/2008S\d\d\.htm", listing)),
        )
        if recorder.load_evidence("pboc").get(("pboc", "not_run", "k33_deployment_host_reachability")) is None:
            rec.record(
                "not_run",
                "k33_deployment_host_reachability",
                reason=(
                    "reachability of www.pbc.gov.cn and the other hosts from the deployment host cannot be tested from this "
                    "container; the deployment host is named at G4"
                ),
                closing_phase="brief phase 5 (GSD Phase 6)",
            )

    with recorder.Recorder("terms") as rec:
        entry = read("terms/pbc_glossary_m1_m2.html").decode("utf-8")
        fact(
            rec,
            "k33_pbc_glossary_m2_definition",
            statement=(
                "PBOC glossary entry 'narrow money and broad money' (2025-03-10), as printed: M2 comprises M1, unit and personal time "
                "deposits and other deposits; the entry does not state average or end of period"
            ),
            fixture="tests/fixtures/terms/pbc_glossary_m1_m2.html",
            value_as_published="广义货币（M2）包括狭义货币（M1）、单位和个人定期存款、其他存款",
            mentions_month_end_or_average=bool(re.search("月末|期末|平均", re.sub(r"<[^>]+>", "", entry))),
        )
        api = read("terms/pboc_io_api_page.html").decode("utf-8")
        title = re.search(r"<title>([^<]*)</title>", api)
        og_url = re.search(r'og:url" content="([^"]*)"', api)
        og_image = re.search(r'og:image" content="([^"]*)"', api)
        mail = re.search(r"mailto:([^\"]+)", api)
        fact(
            rec,
            "k33_pboc_io_api_page",
            statement=(
                "https://pboc.io/api.html as fetched once: a page titled 'PBOC | Digital Ledger Initiative' headed 'API & Development', "
                "offering REST and WebSocket APIs with API keys, a sandbox, and JavaScript, Python and Java SDKs; its code sample "
                "fetches 'the latest block' of a ledger. It names no statistical series, no endpoint URL and no data format"
            ),
            fixture="tests/fixtures/terms/pboc_io_api_page.html",
            value_as_published="Digital Ledger Initiative",
            title=title.group(1) if title else None,
            og_url=og_url.group(1) if og_url else None,
            og_image_host=urlsplit(og_image.group(1)).hostname if og_image else None,
            contact_email=mail.group(1) if mail else None,
            sdk_package_names=["@pboc-dli/sdk", "pboc-dli"],
            mentions_m2_or_balance_sheet=bool(
                re.search(r"(?i)\bM2\b|money supply|balance sheet|monetary aggregate", re.sub(r"<[^>]+>", " ", api))
            ),
            last_modified_header=json.loads(read("terms/pboc_io_api_page.meta.json"))["headers"].get("last-modified"),
        )
        terms = read("terms/pboc_io_terms_page.html").decode("utf-8")
        fact(
            rec,
            "k33_pboc_io_terms_page",
            statement=(
                "https://pboc.io/terms.html, as printed: 'This is a static offline snapshot downloaded via wget. No warranties are provided. "
                "For the authoritative and most up-to-date terms, please refer to the official publication channels.' The page has no "
                "permission or licence for any use"
            ),
            fixture="tests/fixtures/terms/pboc_io_terms_page.html",
            value_as_published="static offline snapshot downloaded via",
            authoritative_sentence_present="authoritative and most up-to-date terms, please refer to the official publication channels." in terms,
        )
        legal = read("terms/pboc_io_legal_page.html").decode("utf-8")
        fact(
            rec,
            "k33_pboc_io_legal_page",
            statement=(
                "https://pboc.io/legal.html, as printed: all content on the website is the property of the People's Bank of China "
                "Digital Ledger Initiative and is protected by international copyright laws; terms governed by the laws of the "
                "People's Republic of China; no statement on non-commercial use, scraping or caching"
            ),
            fixture="tests/fixtures/terms/pboc_io_legal_page.html",
            value_as_published="is protected by international copyright laws",
            mentions_non_commercial=bool(re.search(r"(?i)non.?commercial|scrap|cach|licen", re.sub(r"<[^>]+>", " ", legal))),
        )
        reports = re.sub(r"<[^>]+>", " ", read("terms/pboc_io_reports_page.html").decode("utf-8"))
        fact(
            rec,
            "k33_pboc_io_reports_page",
            statement=(
                "https://pboc.io/reports.html lists six PDF reports (transparency, security audit, regulatory directive, network "
                "performance, governance, smart contract audit); none is a monetary statistics table"
            ),
            fixture="tests/fixtures/terms/pboc_io_reports_page.html",
            value_as_published="Access comprehensive reports, audits, and analytical documents",
            mentions_m2_or_balance_sheet=bool(re.search(r"(?i)\bM2\b|money supply|balance sheet|monetary aggregate", reports)),
        )
        pbc_pages = sorted(FIXTURES.glob("pboc/*.htm*")) + sorted(FIXTURES.glob("terms/pbc_*.htm*"))
        fact(
            rec,
            "k33_pboc_io_not_linked_from_pbc_pages",
            statement="No stored page from www.pbc.gov.cn (the pboc fixtures and the pbc_* terms pages) contains the text pboc.io",
            fixture=None,
            pages_checked=len(pbc_pages),
            pages_mentioning_pboc_io=[p.as_posix() for p in pbc_pages if b"pboc.io" in p.read_bytes()],
        )

    # -- DBnomics ------------------------------------------------------------
    with recorder.Recorder("dbnomics") as rec:
        provs = {p["code"]: p for p in jread("dbnomics/k33_providers.json")["providers"]["docs"]}
        keep = ("BIS", "BOJ", "ECB", "FED", "IMF", "NBS", "OECD", "SAFE", "WB")
        fact(
            rec,
            "k33_dbnomics_providers",
            statement="DBnomics provider list: indexed_at and terms_of_use link of the providers relevant to China and Japan money",
            fixture="tests/fixtures/dbnomics/k33_providers.json",
            provider_count=len(provs),
            providers={c: {"indexed_at": provs[c].get("indexed_at"), "terms_of_use": provs[c].get("terms_of_use")} for c in keep},
        )
        boj = jread("dbnomics/k33_datasets_boj.json")["datasets"]["docs"]
        fact(
            rec,
            "k33_dbnomics_boj_datasets",
            statement="DBnomics provider BOJ lists three datasets, none a money stock dataset",
            fixture="tests/fixtures/dbnomics/k33_datasets_boj.json",
            datasets={d["code"]: d["name"] for d in boj},
            indexed_at=sorted({d["indexed_at"] for d in boj}),
        )
        fact(
            rec,
            "k33_dbnomics_imf_china_m2",
            statement=(
                "DBnomics IMF IFS series M.CN.35L___XDC 'Money plus Quasi-Money (Non-Standardized Presentation), Domestic Currency, "
                "Millions': monthly, first and last period, last value, and the ratio to the PBOC M2 for the months 2025-04 to 2025-06"
            ),
            fixture="tests/fixtures/dbnomics/k33_series_imf_ifs_cn_m2.json",
            value_as_published=str(dbn["imf_last"][1]),
            **{k: v for k, v in dbn.items() if k.startswith("imf_")},
        )
        fact(
            rec,
            "k33_dbnomics_nbs_china_m2",
            statement=(
                "DBnomics NBS series M_A0D01/A0D0101 'Money and Quasi-Money (M2) Supply, period-end' (100 million yuan): window, "
                "last period, and the months whose value equals the stored PBOC table value"
            ),
            fixture="tests/fixtures/dbnomics/k33_series_nbs_cn_m2.json",
            value_as_published="Money and Quasi-Money (M2) Supply, period-end",
            **{k: v for k, v in dbn.items() if k.startswith("nbs_")},
        )
        listed = jread("dbnomics/k33_series_imf_ifs_cn_monthly_money.json")["series"]["docs"]
        fact(
            rec,
            "k33_dbnomics_imf_cn_monthly_money_list",
            statement="DBnomics IMF IFS monthly China series whose name contains 'money': 12 series, among them Money plus Quasi-Money; all indexed 2025-08-26",
            fixture="tests/fixtures/dbnomics/k33_series_imf_ifs_cn_monthly_money.json",
            series=[d["series_code"] for d in listed],
            indexed_at=sorted({d["indexed_at"] for d in listed}),
        )

    # -- FRED mirrors ----------------------------------------------------------
    with recorder.Recorder("fred") as rec:
        for series, label, csv_name, page_name in (
            ("MYAGM2CNM189N", "cn_m2_imf", "fredgraph_cn_m2_imf_myagm2cnm189n", "series_page_myagm2cnm189n"),
            ("MYAGM2JPM189N", "jp_m2_nsa", "fredgraph_jp_m2_myagm2jpm189n", "series_page_myagm2jpm189n"),
        ):
            rows = list(csv.reader(io.StringIO(read(f"fred/{csv_name}.csv").decode("utf-8"))))
            data = [r for r in rows[1:] if len(r) > 1 and r[1] not in ("", ".")]
            fact(
                rec,
                f"k33_{label}_series",
                statement=f"FRED {series} through the key-free fredgraph.csv: header, first and last observation and row count, as published",
                fixture=f"tests/fixtures/fred/{csv_name}.csv",
                value_as_published=data[-1][1],
                series=series,
                header=rows[0],
                first_date=data[0][0],
                first_value=data[0][1],
                last_date=data[-1][0],
                last_value=data[-1][1],
                row_count=len(rows) - 1,
                missing_count=len(rows) - 1 - len(data),
            )
            parsed = probe_fred.parse_series_page(read(f"fred/{page_name}.html"))
            fact(
                rec,
                f"k33_{label}_series_page",
                statement=f"Labelled lines of the FRED series page for {series} as printed: units, frequency, updated, release",
                fixture=f"tests/fixtures/fred/{page_name}.html",
                value_as_published=parsed.get("units_first_fragment"),
                series=series,
                **{k: v for k, v in parsed.items() if k != "units_first_fragment"},
            )

    # -- Japan -------------------------------------------------------------------
    with recorder.Recorder("boj") as rec:
        meta = read("boj/metadata_md02.csv").decode("utf-8")
        sa_name = next(line.split(",")[1] for line in meta.splitlines() if line.startswith("MAM1XAM2M2MO,"))
        nsa_name = next(line.split(",")[1] for line in meta.splitlines() if line.startswith("MAM1NAM2M2MO,"))
        fact(
            rec,
            "k33_boj_m2_series_names",
            statement=(
                "BOJ MD02 metadata names, as published: the not seasonally adjusted and the seasonally adjusted M2 series are both "
                "average amounts outstanding, both starting 200304"
            ),
            fixture="tests/fixtures/boj/metadata_md02.csv",
            value_as_published=sa_name,
            nsa_name=nsa_name,
            sa_name=sa_name,
        )
        fact(
            rec,
            "k33_jp_fred_boj_overlap_2003_04_to_2017_02",
            statement=(
                "FRED MYAGM2JPM189S (seasonally adjusted) and MYAGM2JPM189N (not seasonally adjusted), in yen, against BOJ MAM1NAM2M2MO and "
                "MAM1XAM2M2MO (average amounts outstanding, 100 million yen, times 100000000) over 2003-04 to 2017-02: ratios of the four "
                "pairings, and the largest and mean absolute difference of the report's blended growth signal g between pairings"
            ),
            fixture="tests/fixtures/boj/data_md02_m2_overlap_2003_2017.csv",
            compared_fixtures=[
                "tests/fixtures/boj/data_md02_m2_sa_overlap_2003_2017.csv",
                "tests/fixtures/fred/fredgraph_jp_m2_myagm2jpm189s.csv",
                "tests/fixtures/fred/fredgraph_jp_m2_myagm2jpm189n.csv",
            ],
            **jp,
        )
        fact(
            rec,
            "k33_jp_definition_break_2003_04",
            statement=(
                "FRED MYAGM2JPM189N equals the BOJ discontinued M2+CDs series (MAMS3ANM2C) for 2003-01 to 2003-03 and the BOJ M2 series "
                "(MAM1NAM2M2MO) from 2003-04; the two BOJ series differ at 2003-04 (6795761 against 6767067), so the FRED series carries "
                "a definition step at 2003-04"
            ),
            fixture="tests/fixtures/boj/data_md02_m2cds_start.csv",
            compared_fixtures=[
                "tests/fixtures/boj/data_md02_m2_start.csv",
                "tests/fixtures/fred/fredgraph_jp_m2_myagm2jpm189n.csv",
            ],
            **brk,
        )
    return 0


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--part", required=True, choices=["defs", "china", "japan", "pboc", "derive"])
    args = parser.parse_args()
    try:
        if args.part == "defs":
            run_requests(DEFS)
        elif args.part == "china":
            run_requests(PBOCIO_FIRST)
            run_requests(PBOCIO_LINKED)
            run_requests(DBNOMICS_FIRST)
            run_requests(DBNOMICS_IMF)
            run_requests(DBNOMICS_CANDIDATES)
            run_requests(FRED_REQUESTS)
            run_requests(PORTAL_LISTS)
        elif args.part == "japan":
            run_requests(BOJ_OVERLAP)
        elif args.part == "pboc":
            run_requests(PBOC_REQUESTS)
        elif args.part == "derive":
            return derive_facts()
    except recorder.HostDenied as exc:
        print(f"STOP: {exc}. Host policy denial; report, do not route around it.")
        return 3
    return 0


if __name__ == "__main__":
    sys.exit(main())
