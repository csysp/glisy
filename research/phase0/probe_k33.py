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
    except recorder.HostDenied as exc:
        print(f"STOP: {exc}. Host policy denial; report, do not route around it.")
        return 3
    return 0


if __name__ == "__main__":
    sys.exit(main())
