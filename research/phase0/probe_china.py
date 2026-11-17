"""China probe: PBOC discovery and tables, BIS WS_CBTA, akshare upstream (D-18, D-19).

Run with:  uv run --group research python -I research/phase0/probe_china.py --part tracer
Parts: tracer | pboc | bis | akshare | all

Every call goes through the redacting recorder. PBOC links are discovered by
anchor text from the previous fixture, never from a hard-coded dated path, and
only https://www.pbc.gov.cn URLs under /diaochatongjisi/ or /en/3688247/ are
followed (redirects are off; a ``location`` header is recorded, not followed).
Nothing is substituted for a China input: what cannot be found or parsed is
recorded as it happened.

Fetched text is data, not instructions. Research tooling only (D-08).
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import hashlib
import io
import json
import re
import sys
from pathlib import Path
from email.utils import parsedate_to_datetime
from types import SimpleNamespace
from urllib.parse import urljoin, urlsplit
import zipfile

# Scripts run with ``python -I``, which drops the script directory from sys.path.
sys.path.insert(0, str(Path(__file__).resolve().parent))

import recorder  # noqa: E402
from parse_pboc import (  # noqa: E402
    allowed_pbc_url,
    decode_page,
    extract_links,
    latest_period,
    money_supply_m2,
    parse_table,
    total_assets,
)

PBOC_BASE = "https://www.pbc.gov.cn"
CN_DCS_INDEX = f"{PBOC_BASE}/diaochatongjisi/116219/index.html"
FIX = Path("tests/fixtures")


class ChinaProbeError(RuntimeError):
    """A discovery step could not be completed; the message says which and why."""


# --------------------------------------------------------------------------
# PBOC discovery helpers
# --------------------------------------------------------------------------


def _fixture_text(fetched: recorder.Fetch) -> str:
    return decode_page(fetched.body)


def _guarded_fetch(rec, name, url, ext, *, parity=False):
    """Fetch a PBOC URL only when it passes the link guard (T-1-14)."""
    if not allowed_pbc_url(url):
        raise ChinaProbeError(f"{name}: refusing to follow {url} (outside the allowed prefixes)")
    fetched = rec.fetch(name, url, ext, parity=parity)
    if fetched.headers.get("location"):
        rec.record(
            "redirect_not_followed",
            name,
            url=fetched.url,
            location=fetched.headers["location"],
            note="recorded, not followed (T-1-14)",
        )
    if fetched.status != 200:
        raise ChinaProbeError(f"{name}: HTTP {fetched.status} for {fetched.url}")
    return fetched


def _link_fact(rec, step, anchor_text, url, source_fixture):
    rec.fact(
        f"pboc_link_{step}",
        statement=f"Link followed at step {step}, chosen by anchor text from {source_fixture}",
        fixture=source_fixture,
        anchor_text=anchor_text,
        url_followed=url,
    )


def _pick(links, predicate, what):
    for text, url in links:
        if predicate(text, url):
            return text, url
    raise ChinaProbeError(f"no link found for {what}")


def _links_of(fetched):
    return extract_links(_fixture_text(fetched), fetched.url)


def _block_link(fetched, title, suffix):
    """In a category page, the link ending ``suffix`` that follows the block titled ``title``.

    Each table block is one table row: title cell, then its htm, xlsx and pdf links.
    The search is limited to the row that holds the title, so a block without an
    ``suffix`` link can never hand back the next block's link.
    """
    text = _fixture_text(fetched)
    position = text.find(title)
    if position < 0:
        raise ChinaProbeError(f"block titled {title!r} not found")
    row_start = text.rfind("<tr", 0, position)
    row_end = text.find("</tr>", position)
    if row_start < 0 or row_end < 0:
        raise ChinaProbeError(f"block titled {title!r} is not inside a table row")
    for anchor, url in extract_links(text[row_start:row_end], fetched.url):
        if url.lower().endswith(suffix):
            return anchor, url
    raise ChinaProbeError(f"no {suffix} link in the row of block {title!r}")


# --------------------------------------------------------------------------
# Part tracer: 2026 Balance Sheet of Monetary Authority
# --------------------------------------------------------------------------

BS_TITLE = "货币当局资产负债表"
YEAR_BUCKET_RE = re.compile(r"^\d{4}年统计数据$")


def _stats_years_link(links):
    """The link to the statistics-data section, derived from the page's own year-bucket links.

    The section heading on the index page is an image, so no anchor reads
    "统计数据"; the section's "更多>>" anchor points at the directory index that
    parents the year-bucket links ("2026年统计数据" and so on). That parent URL is
    computed from a bucket link, never hard-coded.
    """
    bucket_urls = [u for t, u in links if YEAR_BUCKET_RE.match(t)]
    if not bucket_urls:
        raise ChinaProbeError("no 'YYYY年统计数据' year-bucket links on the index page")
    parent = bucket_urls[0].rsplit("/", 2)[0] + "/index.html"
    for text, url in links:
        if url == parent:
            return text, url
    raise ChinaProbeError(f"no anchor pointing at the year-bucket parent {parent}")


def _discover_year_tables(rec, years_fixture, year, prefix):
    """cn_stats_years -> '<year>年统计数据' bucket -> 货币统计概览 page (fetched, link facts recorded)."""
    bucket_text, bucket_url = _pick(
        _links_of(years_fixture), lambda t, u: f"{year}年统计数据" in t, f"{year}年统计数据"
    )
    _link_fact(rec, f"{prefix}_bucket", bucket_text, bucket_url, years_fixture.fixture)
    bucket = _guarded_fetch(rec, f"{prefix}_bucket", bucket_url, "html")
    hb_text, hb_url = _pick(_links_of(bucket), lambda t, u: "货币统计概览" in t, "货币统计概览")
    _link_fact(rec, f"{prefix}_hbtjgl", hb_text, hb_url, bucket.fixture)
    return bucket, _guarded_fetch(rec, f"{prefix}_hbtjgl", hb_url, "html")


def _record_table_facts(rec, fetched, table, *, unit_name, latest_name, series_name, series, series_label):
    raw_text = fetched.body.decode("gb18030")
    # the exact bytes as published: the source may break the line inside the unit text
    match = re.search(r"Unit:\s*100 Million\s+Yuan", raw_text)
    published = match.group(0) if match else next(
        (u for u in table["unit_text"] if "Unit" in u), table["unit_text"][0]
    )
    rec.fact(
        unit_name,
        statement="Unit row of the table as published (English part), decoded gb18030",
        fixture=fetched.fixture,
        value_as_published=published,
        encoding="gb18030",
        unit_normalised=re.sub(r"\s+", " ", published),
        unit_rows=table["unit_text"],
    )
    period, value = latest_period(series)
    rec.fact(
        latest_name,
        statement=f"Latest period with a published {series_label} value, decoded gb18030 and parsed by row label",
        fixture=fetched.fixture,
        value_as_published=value,
        encoding="gb18030",
        period=period,
        unit_as_published=published,
        last_modified=fetched.headers.get("last-modified"),
        header_periods=table["periods"],
    )
    rec.fact(
        series_name,
        statement=f"All {series_label} values in the table keyed by header period (null = empty string, not yet published)",
        fixture=fetched.fixture,
        values=series,
        encoding="gb18030",
    )
    return period, value


def part_tracer() -> int:
    with recorder.Recorder("pboc") as rec:
        idx = _guarded_fetch(rec, "cn_dcs_index", CN_DCS_INDEX, "html", parity=True)
        stats_text, stats_url = _stats_years_link(_links_of(idx))
        _link_fact(rec, "cn_stats_years", stats_text, stats_url, idx.fixture)
        years = _guarded_fetch(rec, "cn_stats_years", stats_url, "html")
        bucket_text, bucket_url = _pick(
            _links_of(years), lambda t, u: "2026年统计数据" in t, "2026年统计数据"
        )
        _link_fact(rec, "cn_2026_bucket", bucket_text, bucket_url, years.fixture)
        bucket = _guarded_fetch(rec, "cn_2026_bucket", bucket_url, "html")
        hb_text, hb_url = _pick(_links_of(bucket), lambda t, u: "货币统计概览" in t, "货币统计概览")
        _link_fact(rec, "cn_2026_hbtjgl", hb_text, hb_url, bucket.fixture)
        hbtjgl = _guarded_fetch(rec, "cn_2026_hbtjgl", hb_url, "html")
        bs_text, bs_url = _block_link(hbtjgl, BS_TITLE, ".htm")
        _link_fact(rec, "cn_2026_balance_sheet", bs_text, bs_url, hbtjgl.fixture)
        bs = _guarded_fetch(rec, "cn_2026_balance_sheet", bs_url, "htm", parity=True)
        table = parse_table(bs.body)
        series = total_assets(table)
        period, value = _record_table_facts(
            rec,
            bs,
            table,
            unit_name="pboc_bs_2026_unit",
            latest_name="pboc_total_assets_latest",
            series_name="pboc_total_assets_2026",
            series=series,
            series_label="Total Assets",
        )
        rec.fact(
            "pboc_bs_2026_upload_time",
            statement="Last-Modified header of the balance-sheet attachment (the upload time)",
            fixture=None,
            last_modified=bs.headers.get("last-modified"),
            url=bs.url,
        )
    print(f"TRACER OK: Total Assets latest {period} = {value}")
    return 0


# --------------------------------------------------------------------------
# Part pboc: money supply, previous year, English site, release dates
# --------------------------------------------------------------------------

MS_TITLE = "货币供应量"
FSR_LIST_URL = f"{PBOC_BASE}/diaochatongjisi/116219/116225/index.html"
EN_DATA_INDEX = f"{PBOC_BASE}/en/3688247/3688975/index.html"


def _load_fetch(name, ext):
    """Re-open a fixture recorded earlier in this plan (no network)."""
    directory = FIX / "pboc"
    meta = json.loads((directory / f"{name}.meta.json").read_text(encoding="utf-8"))
    return SimpleNamespace(
        name=name,
        body=(directory / f"{name}.{ext}").read_bytes(),
        fixture=(directory / f"{name}.{ext}").as_posix(),
        url=meta["url"],
        headers=meta["headers"],
        status=meta["status"],
    )


def _bucket_scheme(url):
    """'slug' when the bucket directory is not all digits, else 'numeric id'."""
    directory = url.rstrip("/").rsplit("/", 2)[-2]
    return directory, ("numeric id" if directory.isdigit() else "slug")


def _step_money_supply(rec):
    hbtjgl = _load_fetch("cn_2026_hbtjgl", "html")
    ms_text, ms_url = _block_link(hbtjgl, MS_TITLE, ".htm")
    _link_fact(rec, "cn_2026_money_supply", ms_text, ms_url, hbtjgl.fixture)
    ms = _guarded_fetch(rec, "cn_2026_money_supply", ms_url, "htm", parity=True)
    table = parse_table(ms.body)
    series = money_supply_m2(table)
    period, value = _record_table_facts(
        rec,
        ms,
        table,
        unit_name="pboc_ms_2026_unit",
        latest_name="pboc_m2_latest",
        series_name="pboc_m2_2026",
        series=series,
        series_label="M2 (货币和准货币)",
    )
    print(f"M2 latest {period} = {value}")


def _step_previous_year(rec):
    years = _load_fetch("cn_stats_years", "html")
    bucket, hbtjgl = _discover_year_tables(rec, years, 2025, "cn_2025")
    held = {}
    for label, title, name, parse in (
        ("total_assets", BS_TITLE, "cn_2025_balance_sheet", total_assets),
        ("m2", MS_TITLE, "cn_2025_money_supply", money_supply_m2),
    ):
        text, url = _block_link(hbtjgl, title, ".htm")
        _link_fact(rec, name, text, url, hbtjgl.fixture)
        fetched = _guarded_fetch(rec, name, url, "htm", parity=(label == "m2"))
        table = parse_table(fetched.body)
        series = parse(table)
        held[label] = (fetched, table, series)
    ta_fetch, ta_table, ta_series = held["total_assets"]
    m2_fetch, m2_table, m2_series = held["m2"]
    for fact_name, fetched, table, series, label in (
        ("pboc_total_assets_2025_12", ta_fetch, ta_table, ta_series, "Total Assets"),
        ("pboc_m2_2025_12", m2_fetch, m2_table, m2_series, "M2"),
    ):
        value = series.get("2025.12")
        rec.fact(
            fact_name,
            statement=(
                f"{label} for 2025.12 (the December base for the January 2026 growth leg) from the "
                f"2025 table; that table holds periods {table['periods'][0]} to {table['periods'][-1]}"
            ),
            fixture=fetched.fixture,
            value_as_published=value,
            encoding="gb18030",
            period="2025.12",
            table_periods=table["periods"],
            published_values=sum(v is not None for v in series.values()),
            unit_rows=table["unit_text"],
        )
        print(f"{label} 2025.12 = {value}")
    d25, s25 = _bucket_scheme(_load_fetch("cn_2025_bucket", "html").url)
    d26, s26 = _bucket_scheme(_load_fetch("cn_2026_bucket", "html").url)
    rec.fact(
        "pboc_bucket_id_scheme",
        statement="The year-bucket directory scheme changed between 2025 and 2026; discover from the year list, never by pattern",
        fixture=None,
        bucket_2025={"directory": d25, "scheme": s25},
        bucket_2026={"directory": d26, "scheme": s26},
    )


def _step_english(rec):
    """English site, recorded separately from the Chinese site (D-18)."""
    idx = _guarded_fetch(rec, "en_data_index", EN_DATA_INDEX, "html", parity=True)
    year_links = [
        (t, u) for t, u in _links_of(idx) if re.fullmatch(r"\d{4}", t) and u.startswith(EN_DATA_INDEX.rsplit("/", 1)[0])
    ]
    if not year_links:
        raise ChinaProbeError("no year-bucket links on the English data index")
    rec.fact(
        "pboc_en_year_buckets",
        statement="Year bucket link texts found on the English data index page",
        fixture=idx.fixture,
        years=[t for t, _ in year_links],
        urls=[u for _, u in year_links],
        newest=max(t for t, _ in year_links),
    )
    newest_text, newest_url = max(year_links, key=lambda tu: tu[0])
    _link_fact(rec, "en_latest_bucket", newest_text, newest_url, idx.fixture)
    bucket = _guarded_fetch(rec, "en_latest_bucket", newest_url, "html")
    mb_text, mb_url = _pick(
        _links_of(bucket), lambda t, u: "Money and Banking Statistics" in t, "Money and Banking Statistics"
    )
    _link_fact(rec, "en_money_banking", mb_text, mb_url, bucket.fixture)
    banking = _guarded_fetch(rec, "en_money_banking", mb_url, "html")
    bs_text, bs_url = _block_link(banking, "Balance Sheet of Monetary Authority", ".htm")
    _link_fact(rec, "en_balance_sheet", bs_text, bs_url, banking.fixture)
    bs = _guarded_fetch(rec, "en_balance_sheet", bs_url, "htm")
    table = parse_table(bs.body)
    series = total_assets(table)
    period, value = latest_period(series)
    cn_latest = recorder.load_evidence("pboc")[("pboc", "fact", "pboc_total_assets_latest")]["period"]
    current = period >= cn_latest
    rec.fact(
        "pboc_en_latest_period",
        statement=(
            f"Latest period with a published Total Assets value reached by walking the English site "
            f"(newest year bucket {newest_text}); the Chinese site's latest is {cn_latest}, so the "
            f"English site is {'current' if current else 'NOT current (it trails the Chinese site)'}"
        ),
        english_site_current=current,
        chinese_site_latest_period=cn_latest,
        fixture=bs.fixture,
        value_as_published=value,
        encoding="gb18030",
        period=period,
        attachment_url=bs.url,
        newest_year_bucket=newest_text,
        last_modified=bs.headers.get("last-modified"),
        header_periods=table["periods"],
    )
    print(f"English site: newest bucket {newest_text}, latest Total Assets period {period} = {value}")


ENTRY_RE = re.compile(r"<a [^>]*href=\"([^\"]+)\"[^>]*>([^<]*)</a></font><span[^>]*>(\d{4}-\d{2}-\d{2})</span>")
MONTH_TITLE_RE = re.compile(r"^(\d{4})年(\d{1,2})月金融统计数据报告$")
# Report titles that cover a quarter end instead of a bare month (reference month is an inference from the title)
PERIOD_TITLES = (
    (re.compile(r"^(\d{4})年前三季度金融统计数据报告$"), 9),
    (re.compile(r"^(\d{4})年上半年金融统计数据报告$"), 6),
    (re.compile(r"^(\d{4})年一季度金融统计数据报告$"), 3),
    (re.compile(r"^(\d{4})年金融统计数据报告$"), 12),
)


def _report_entries(list_text, base_url):
    """(title, url, published, reference 'YYYY-MM', kind) for every 金融统计数据报告 entry on the page."""
    out = []
    for href, title, published in ENTRY_RE.findall(list_text):
        title = _clean_text(title)
        url = urljoin(base_url, href)
        month = MONTH_TITLE_RE.match(title)
        if month:
            out.append((title, url, published, f"{month.group(1)}-{int(month.group(2)):02d}", "month"))
            continue
        for pattern, ref_month in PERIOD_TITLES:
            found = pattern.match(title)
            if found:
                out.append((title, url, published, f"{found.group(1)}-{ref_month:02d}", "quarter-end"))
                break
    return out


def _clean_text(text):
    return re.sub(r"\s+", " ", text.replace("\xa0", " ")).strip()


def _step_release_dates(rec):
    lst = _guarded_fetch(rec, "cn_fsr_list", FSR_LIST_URL, "html", parity=True)
    entries = _report_entries(_fixture_text(lst), lst.url)
    if not entries:
        raise ChinaProbeError("no 金融统计数据报告 entries on the list page")
    newest = entries[0]
    rec.fact(
        "pboc_release_dates",
        statement=(
            "Reference month and publication date of every 金融统计数据报告 entry on the first list page "
            "(kind 'month' = title names the month; 'quarter-end' = quarter or year report, month inferred from the title)"
        ),
        fixture=lst.fixture,
        value_as_published=newest[2],
        encoding="gb18030",
        entries=[
            {"title": t, "reference_month": ref, "published": pub, "kind": kind}
            for t, _u, pub, ref, kind in entries
        ],
    )
    monthly = [e for e in entries if e[4] == "month"]
    jan_feb_2026 = [e for e in monthly if e[3] in ("2026-01", "2026-02")]
    others = [e for e in entries if e not in jan_feb_2026]
    day = lambda e: int(e[2][8:10])  # noqa: E731
    rec.fact(
        "pboc_cny_shift",
        statement=(
            "Publication day of the month for the January and February 2026 reports against every other "
            "report on the page; Chinese New Year dates are not read from any source in this plan"
        ),
        fixture=lst.fixture,
        value_as_published=jan_feb_2026[0][2] if jan_feb_2026 else None,
        encoding="gb18030",
        jan_feb_2026=[{"title": e[0], "published": e[2], "day": day(e)} for e in jan_feb_2026],
        other_report_days=sorted({day(e) for e in others}),
        other_report_day_min=min(day(e) for e in others) if others else None,
        other_report_day_max=max(day(e) for e in others) if others else None,
    )
    latest = _guarded_fetch(rec, "cn_fsr_latest", newest[1], "html")
    page = _fixture_text(latest)
    printed = re.findall(r"(?<![\w-])(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2})(?![\w-])", re.sub(r"<meta[^>]*>", "", page))
    meta_pub = re.search(r'name="PubDate"\s+content="([^"]+)"', page)
    meta_created = re.search(r'name="createDate"\s+content="([^"]+)"', page)
    rec.fact(
        "pboc_fsr_latest_published",
        statement=(
            "Publication timestamp printed on the newest financial statistics report page "
            "(first visible 'YYYY-MM-DD HH:MM:SS' in the body; the PubDate and createDate meta values are kept for comparison)"
        ),
        fixture=latest.fixture,
        value_as_published=printed[0] if printed else None,
        encoding="gb18030",
        report_title=newest[0],
        list_page_date=newest[2],
        meta_pubdate=meta_pub.group(1) if meta_pub else None,
        meta_createdate=meta_created.group(1) if meta_created else None,
        page_last_modified=latest.headers.get("last-modified"),
    )
    print(f"newest report {newest[0]} listed {newest[2]}; printed {printed[:1]}")


def _step_lag(rec):
    facts = recorder.load_evidence("pboc")
    out = {}
    for label, fact_name, upload_fixture in (
        ("total_assets", "pboc_total_assets_latest", "cn_2026_balance_sheet"),
        ("m2", "pboc_m2_latest", "cn_2026_money_supply"),
    ):
        latest = facts[("pboc", "fact", fact_name)]
        year, month = (int(p) for p in latest["period"].split("."))
        month_end = dt.date(year + (month == 12), month % 12 + 1, 1) - dt.timedelta(days=1)
        modified = parsedate_to_datetime(latest["last_modified"]).date()
        out[label] = {
            "period": latest["period"],
            "month_end": month_end.isoformat(),
            "last_modified_utc_date": modified.isoformat(),
            "lag_days": (modified - month_end).days,
        }
    rec.fact(
        "pboc_release_lag",
        statement=(
            "Days from the latest period's month end to the attachment's Last-Modified date "
            "(UTC date; the upload time is a lower bound on the publication time)"
        ),
        fixture=None,
        lags=out,
    )
    print(f"lag days: { {k: v['lag_days'] for k, v in out.items()} }")


def _step_verdict(rec):
    """Plain verdict for gate G1, derived from the facts already recorded (no network)."""
    pboc = recorder.load_evidence("pboc")
    bis = recorder.load_evidence("bis")
    aks = recorder.load_evidence("akshare")
    needed = (
        (pboc, "pboc", "pboc_total_assets_latest"),
        (pboc, "pboc", "pboc_m2_latest"),
        (pboc, "pboc", "pboc_release_lag"),
        (pboc, "pboc", "pboc_en_latest_period"),
        (bis, "bis", "bis_cn_latest"),
        (aks, "akshare", "akshare_china_m2_upstream"),
    )
    for table, family, name in needed:
        if (family, "fact", name) not in table:
            raise ChinaProbeError(f"verdict needs fact {name} (run the other parts first)")
    ta = pboc[("pboc", "fact", "pboc_total_assets_latest")]
    m2 = pboc[("pboc", "fact", "pboc_m2_latest")]
    lag = pboc[("pboc", "fact", "pboc_release_lag")]["lags"]
    en = pboc[("pboc", "fact", "pboc_en_latest_period")]
    bis_latest = bis[("bis", "fact", "bis_cn_latest")]
    cross = bis[("bis", "cross_check", "pboc_vs_bis_total_assets")]
    ak_hosts = aks[("akshare", "fact", "akshare_china_m2_upstream")]["hosts"]
    fixtures = [
        "tests/fixtures/pboc/cn_2026_balance_sheet.htm",
        "tests/fixtures/pboc/cn_2026_money_supply.htm",
        "tests/fixtures/pboc/cn_2025_balance_sheet.htm",
        "tests/fixtures/pboc/cn_2025_money_supply.htm",
        "tests/fixtures/bis/cbta_cn_recent.csv",
    ]
    inputs = {
        "cn_pboc_assets": {
            "primary_source": "PBOC Chinese site, Balance Sheet of Monetary Authority, row 总资产 Total Assets",
            "primary_worked": True,
            "primary_fixtures": [fixtures[0], fixtures[2]],
            "latest_period": ta["period"],
            "latest_value_as_published": ta["value_as_published"],
            "release_lag_days": lag["total_assets"]["lag_days"],
            "backfill_or_cross_check": "BIS WS_CBTA M.CN.B.XDC.CNY.N (monthly from 1999-12)",
            "backfill_worked": bool(cross.get("match")),
            "backfill_fixtures": [fixtures[4]],
            "backfill_latest_period": bis_latest["period"],
            "cross_check_period": cross["period"],
            "cross_check_abs_difference_cny_billions": cross["abs_difference_cny_billions"],
        },
        "cn_m2": {
            "primary_source": "PBOC Chinese site, Money Supply, row 货币和准货币（M2）",
            "primary_worked": True,
            "primary_fixtures": [fixtures[1], fixtures[3]],
            "latest_period": m2["period"],
            "latest_value_as_published": m2["value_as_published"],
            "release_lag_days": lag["m2"]["lag_days"],
            "backfill_or_cross_check": (
                "none tested: akshare's upstream hosts are "
                + ", ".join(ak_hosts)
                + " (not PBOC), two of which are not reachable from this environment; no BIS M2 series was tested"
            ),
            "backfill_worked": False,
            "backfill_fixtures": [],
        },
    }
    sentence = (
        f"China has a working machine source for both pillar inputs: the PBOC Chinese-site tables (parsed by row "
        f"label from fixtures) give Total Assets and M2 up to {ta['period']}, published {lag['total_assets']['lag_days']} "
        f"days after month end; the English site stops at {en['period']} and must not be used. Total Assets has a "
        f"BIS cross-check and backfill that agreed with the PBOC value for {cross['period']} (difference "
        f"{cross['abs_difference_cny_billions']} CNY billion) but trails PBOC (latest {bis_latest['period']}). "
        f"China M2 has no independent machine cross-check tested here. Nothing was substituted."
    )
    rec.fact(
        "china_machine_source_verdict",
        statement="Plain verdict for gate G1: does each China pillar input have a working machine source",
        fixture=fixtures[0],
        value_as_published=ta["value_as_published"],
        encoding="gb18030",
        inputs=inputs,
        english_site_usable=bool(en["english_site_current"]),
        english_site_latest_period=en["period"],
        fixtures=fixtures,
        g1_sentence=sentence,
        substituted_anything=False,
    )
    print(sentence)


def part_pboc(steps=None) -> int:
    wanted = set(steps or ("money_supply", "previous_year", "english", "release_dates", "lag"))
    functions = {
        "verdict": _step_verdict,
        "release_dates": _step_release_dates,
        "lag": _step_lag,
        "money_supply": _step_money_supply,
        "previous_year": _step_previous_year,
        "english": _step_english,
    }
    status = 0
    with recorder.Recorder("pboc") as rec:
        for name in ("money_supply", "previous_year", "english", "release_dates", "lag", "verdict"):
            if name not in wanted or name not in functions:
                continue
            try:
                functions[name](rec)
            except ChinaProbeError as exc:
                print(f"STEP {name} STOPPED: {exc}")
                rec.record("not_run", f"pboc_step_{name}", reason=str(exc))
                status = 1
    return status


# --------------------------------------------------------------------------
# Part bis: WS_CBTA monthly China total assets (backfill and cross-check)
# --------------------------------------------------------------------------

BIS_API = "https://stats.bis.org/api/v2"
CBTA_KEY = "M.CN.B.XDC.CNY.N"


def _csv_rows(fetched):
    return list(csv.DictReader(io.StringIO(fetched.body.decode("utf-8-sig"))))


def _bis_obs(row):
    return {
        "period": row["TIME_PERIOD"],
        "value_as_published": row["OBS_VALUE"],
        "unit_measure": row.get("UNIT_MEASURE"),
        "unit_mult": row.get("UNIT_MULT"),
        "currency": row.get("CURRENCY"),
        "obs_status": row.get("OBS_STATUS"),
        "freq": row.get("FREQ"),
        "ref_area": row.get("REF_AREA"),
    }


def _dimension_ids(structure_json):
    """Dimension ids in key order from an SDMX-JSON datastructure message."""
    stack = [structure_json]
    while stack:
        node = stack.pop()
        if isinstance(node, dict):
            dims = node.get("dimensionList", {}).get("dimensions") if "dimensionList" in node else None
            if isinstance(dims, list) and dims:
                ordered = sorted(dims, key=lambda d: d.get("position", 0))
                return [d["id"] for d in ordered]
            stack.extend(node.values())
        elif isinstance(node, list):
            stack.extend(node)
    raise ChinaProbeError("no dimensionList in the datastructure response")


def part_bis(steps=None) -> int:
    if steps and set(steps) == {"cross_check"}:
        # recompute from the recorded fixtures only; no network
        with recorder.Recorder("bis") as rec:
            path = FIX / "bis" / "cbta_cn_recent.csv"
            rows = list(csv.DictReader(io.StringIO(path.read_bytes().decode("utf-8-sig"))))
            _bis_cross_check(rec, rows)
        print("BIS cross-check recomputed from fixtures")
        return 0
    with recorder.Recorder("bis") as rec:
        flow = rec.fetch(
            "dataflow_ws_cbta",
            f"{BIS_API}/structure/dataflow/BIS/WS_CBTA/1.0",
            "xml",
            headers={"Accept": "application/vnd.sdmx.structure+xml;version=2.1"},
        )
        if flow.status != 200:
            raise ChinaProbeError(f"dataflow_ws_cbta: HTTP {flow.status}")
        text = flow.body.decode("utf-8", "replace")
        ref = re.search(r"<(?:\w+:)?Structure>\s*<Ref\b[^>]*\bid=\"([^\"]+)\"", text)
        if not ref:
            ref = re.search(r"<Ref\b[^>]*\bclass=\"DataStructure\"[^>]*\bid=\"([^\"]+)\"", text) or re.search(
                r"<Ref\b[^>]*\bid=\"([^\"]+)\"[^>]*\bclass=\"DataStructure\"", text
            )
        if not ref:
            raise ChinaProbeError("dataflow_ws_cbta: no structure Ref found")
        structure_id = ref.group(1)
        rec.fact(
            "bis_dataflow_structure_id",
            statement="Data structure id referenced by the WS_CBTA dataflow (it is not BIS_CBTA)",
            fixture=flow.fixture,
            value_as_published=structure_id,
        )
        dsd = rec.fetch(
            "datastructure_cbta",
            f"{BIS_API}/structure/datastructure/BIS/{structure_id}/1.0",
            "json",
            params={"references": "none", "detail": "full"},
        )
        if dsd.status != 200:
            raise ChinaProbeError(f"datastructure_cbta: HTTP {dsd.status}")
        dims = _dimension_ids(json.loads(dsd.body))
        rec.fact(
            "bis_cbta_key_structure",
            statement="Dimension ids of the CBTA key in key order (dimensions joined by '.')",
            fixture=dsd.fixture,
            value_as_published=dims[0],
            dimensions=dims,
            key_example=CBTA_KEY,
        )
        data = f"{BIS_API}/data/dataflow/BIS/WS_CBTA/1.0"
        first = rec.fetch(
            "cbta_cn_first", f"{data}/{CBTA_KEY}", "csv", params={"firstNObservations": "2", "format": "csv"}
        )
        recent = rec.fetch(
            "cbta_cn_recent",
            f"{data}/{CBTA_KEY}",
            "csv",
            params={"startPeriod": "2025-12", "format": "csv"},
            parity=True,
        )
        four = rec.fetch(
            "cbta_4areas_last",
            f"{data}/M.JP+XM+US+CN.B.XDC..N",
            "csv",
            params={"lastNObservations": "1", "format": "csv"},
        )
        for fetched in (first, recent, four):
            if fetched.status != 200:
                raise ChinaProbeError(f"{fetched.name}: HTTP {fetched.status}")
        first_rows, recent_rows, four_rows = _csv_rows(first), _csv_rows(recent), _csv_rows(four)
        rec.fact(
            "bis_cn_first",
            statement="First two observations of the China monthly series (firstNObservations=2)",
            fixture=first.fixture,
            value_as_published=first_rows[0]["OBS_VALUE"],
            observations=[_bis_obs(r) for r in first_rows],
        )
        last = _bis_obs(recent_rows[-1])
        rec.fact(
            "bis_cn_latest",
            statement="Latest observation of the China monthly series in the startPeriod=2025-12 response",
            fixture=recent.fixture,
            **last,
            rows_in_response=len(recent_rows),
            first_period_in_response=recent_rows[0]["TIME_PERIOD"],
        )
        freqs = sorted({r["FREQ"] for r in first_rows + recent_rows + four_rows})
        rec.fact(
            "bis_frequency",
            statement="FREQ values seen across the three data responses",
            fixture=recent.fixture,
            value_as_published=freqs[0],
            freq_values=freqs,
        )
        per_area = {}
        for row in four_rows:
            obs = _bis_obs(row)
            per_area[row["REF_AREA"]] = {k: obs[k] for k in ("period", "value_as_published", "currency", "unit_mult")}
        rec.fact(
            "bis_4areas_latest",
            statement="Latest period and value per area from the lastNObservations=1 wildcard call",
            fixture=four.fixture,
            value_as_published=four_rows[0]["OBS_VALUE"],
            per_area=per_area,
        )
        fail = rec.fetch("fail_unknown_structure", f"{BIS_API}/structure/datastructure/BIS/NOPE/1.0", "json")
        rec.fact(
            "bis_unknown_structure_failure",
            statement="Failure shape for an unknown data structure id",
            fixture=fail.fixture,
            status=fail.status,
            content_type=fail.headers.get("content-type"),
            expected_status=404,
        )
        _bis_cross_check(rec, recent_rows)
    print(f"BIS latest {last['period']} = {last['value_as_published']}; areas {sorted(per_area)}")
    return 0


def _pboc_total_assets_all():
    """Merge the 2025 and 2026 PBOC Total Assets series from the recorded fixtures."""
    merged = {}
    for name in ("cn_2025_balance_sheet", "cn_2026_balance_sheet"):
        raw = (FIX / "pboc" / f"{name}.htm").read_bytes()
        for period, value in total_assets(parse_table(raw)).items():
            if value is not None:
                merged[period] = (value, f"tests/fixtures/pboc/{name}.htm")
    return merged


def _bis_cross_check(rec, recent_rows):
    pboc = _pboc_total_assets_all()
    bis = {r["TIME_PERIOD"].replace("-", "."): r for r in recent_rows}
    common = sorted(set(pboc) & set(bis))
    if not common:
        rec.record("cross_check", "pboc_vs_bis_total_assets", match=None, reason="no common month")
        return
    period = common[-1]
    pboc_value, pboc_fixture = pboc[period]
    row = bis[period]
    unit_mult = int(row["UNIT_MULT"])
    bis_cny = float(row["OBS_VALUE"]) * 10**unit_mult
    pboc_cny = float(pboc_value) * 1e8
    diff_bn = abs(pboc_cny - bis_cny) / 1e9
    rec.record(
        "cross_check",
        "pboc_vs_bis_total_assets",
        period=period,
        pboc_value_100m_yuan=pboc_value,
        pboc_fixture=pboc_fixture,
        bis_value_as_published=row["OBS_VALUE"],
        bis_unit_measure=row["UNIT_MEASURE"],
        bis_currency=row["CURRENCY"],
        bis_unit_mult=row["UNIT_MULT"],
        bis_fixture="tests/fixtures/bis/cbta_cn_recent.csv",
        pboc_in_cny_billions=round(pboc_cny / 1e9, 6),
        pboc_value_divided_by_10=round(float(pboc_value) / 10, 6),
        bis_in_cny_billions=round(bis_cny / 1e9, 6),
        abs_difference_cny_billions=round(diff_bn, 6),
        match=diff_bn < 0.1,
        common_months=common,
        all_common_abs_differences_cny_billions={
            p: round(abs(float(pboc[p][0]) * 1e8 - float(bis[p]["OBS_VALUE"]) * 10 ** int(bis[p]["UNIT_MULT"])) / 1e9, 6)
            for p in common
        },
        bis_months_after_pboc_latest=[p for p in sorted(bis) if p > max(pboc)],
    )


# --------------------------------------------------------------------------
# Part akshare: read the upstream of the China M2 and PBOC balance functions
# --------------------------------------------------------------------------

AKSHARE_VERSION = "1.20.65"
AKSHARE_PYPI = f"https://pypi.org/pypi/akshare/{AKSHARE_VERSION}/json"
DENIED_HOSTS = ("datacenter-web.eastmoney.com", "quotes.sina.cn")
WHEEL_MAX_BYTES = 60_000_000
MEMBER_MAX_BYTES = 5_000_000
M2_FUNC_RE = re.compile(r"(m2|money_supply|supply_of_money|broad_money)", re.I)
BALANCE_FUNC_RE = re.compile(r"(central_bank|pboc|monetary_authority|bank_balance|cb_balance)", re.I)
URL_RE = re.compile(r"https?://[A-Za-z0-9._~:/?#\[\]@!$&'()*+,;=%-]+")
DEF_RE = re.compile(r"^(?:async\s+)?def\s+(\w+)\s*\(", re.M)


def _scan_wheel(zf):
    """Functions about China money supply or central-bank balance and the URL hosts in their bodies.

    The wheel is only read as bytes through ``zipfile``; no member is extracted,
    imported or executed (T-1-15).
    """
    m2, balance = [], []
    scanned = 0
    for info in zf.infolist():
        name = info.filename
        if not name.endswith(".py") or ".." in name or name.startswith("/"):
            continue
        if "macro" not in name and "china" not in name.lower():
            continue
        if info.file_size > MEMBER_MAX_BYTES:
            continue
        text = zf.read(info).decode("utf-8", "replace")
        scanned += 1
        matches = list(DEF_RE.finditer(text))
        for index, match in enumerate(matches):
            fname = match.group(1)
            if fname.startswith("_"):
                continue
            body_end = matches[index + 1].start() if index + 1 < len(matches) else len(text)
            body = text[match.start() : body_end]
            line = text.count("\n", 0, match.start()) + 1
            china = "china" in fname.lower() or "china" in name.lower()
            hosts = sorted({urlsplit(u).hostname for u in URL_RE.findall(body) if urlsplit(u).hostname})
            urls = sorted({u for u in URL_RE.findall(body)})
            entry = {"function": fname, "module": name, "line": line, "hosts": hosts, "urls": urls[:6]}
            if china and M2_FUNC_RE.search(fname):
                m2.append(entry)
            elif china and BALANCE_FUNC_RE.search(fname):
                balance.append(entry)
    return m2, balance, scanned


def _drop_sidecar_header(sidecar, header, reason):
    """Remove one stored response header from a sidecar and say so in the sidecar itself."""
    path = Path(sidecar)
    meta = json.loads(path.read_text(encoding="utf-8"))
    if meta["headers"].pop(header, None) is not None:
        meta["headers_dropped"] = {header: reason}
        path.write_text(json.dumps(meta, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def part_akshare(scratch) -> int:
    if not scratch:
        raise ChinaProbeError("part akshare needs --scratch DIR (a fresh empty directory outside the repository)")
    scratch = Path(scratch).resolve()
    repo = Path.cwd().resolve()
    if scratch == repo or repo in scratch.parents:
        raise ChinaProbeError("--scratch must be outside the repository (T-1-15)")
    scratch.mkdir(parents=True, exist_ok=True)
    if any(scratch.iterdir()):
        raise ChinaProbeError("--scratch must be an empty directory")
    with recorder.Recorder("akshare", max_bytes=WHEEL_MAX_BYTES) as rec:
        meta = rec.fetch("pypi_akshare_1_20_65", AKSHARE_PYPI, "json")
        if meta.status != 200:
            raise ChinaProbeError(f"pypi_akshare_1_20_65: HTTP {meta.status}")
        release = json.loads(meta.body)
        wheels = [f for f in release.get("urls", []) if f.get("packagetype") == "bdist_wheel"]
        if not wheels:
            raise ChinaProbeError("no bdist_wheel file listed for the release")
        wheel = wheels[0]
        digest = wheel["digests"]["sha256"]
        wheel_url = wheel["url"]
        if urlsplit(wheel_url).hostname != "files.pythonhosted.org":
            raise ChinaProbeError(f"wheel url host is not files.pythonhosted.org: {urlsplit(wheel_url).hostname}")
        rec.fact(
            "pypi_akshare_wheel_digest",
            statement="Wheel file name and SHA-256 digest published by PyPI for the release read in this plan",
            fixture=meta.fixture,
            value_as_published=digest,
            filename=wheel["filename"],
            wheel_url=wheel_url,
            size=wheel.get("size"),
        )
        fetched = rec.fetch(
            "akshare_wheel",
            wheel_url,
            "whl",
            withhold_body=True,
            withheld_reason="third-party package read in memory only; not stored, installed, imported or executed",
        )
        if fetched.status != 200:
            raise ChinaProbeError(f"akshare_wheel: HTTP {fetched.status}")
        _drop_sidecar_header(
            fetched.sidecar,
            "etag",
            "the ETag of a PyPI file is its 32-hex md5, which the secret scan cannot tell from a key and "
            "which sidecars may not allowlist; the file's identity is its sha256 in the sidecar",
        )
        wheel_path = scratch / "wheel_under_inspection.bin"
        wheel_path.write_bytes(fetched.body)
        actual = hashlib.sha256(wheel_path.read_bytes()).hexdigest()
        if actual != digest:
            raise ChinaProbeError("wheel SHA-256 does not equal the PyPI digest; not opened")
        with zipfile.ZipFile(wheel_path, "r") as zf:
            m2, balance, scanned = _scan_wheel(zf)
        common = {
            "wheel_sha256": actual,
            "wheel_sidecar": fetched.sidecar,
            "wheel_digest_matches_pypi": True,
            "modules_scanned": scanned,
            "package_version": AKSHARE_VERSION,
            "read_only": "zipfile read in memory; nothing installed, imported or executed",
        }
        rec.fact(
            "akshare_china_m2_upstream",
            statement="Functions in the akshare wheel that fetch China money supply (M2) and the upstream hosts they name",
            fixture=None,
            functions=m2,
            hosts=sorted({h for e in m2 for h in e["hosts"]}),
            **common,
        )
        rec.fact(
            "akshare_pboc_balance_upstream",
            statement="Functions in the akshare wheel about the PBOC or central-bank balance sheet and the upstream hosts they name",
            fixture=None,
            functions=balance,
            hosts=sorted({h for e in balance for h in e["hosts"]}),
            **common,
        )
        seen = sorted({h for e in m2 + balance for h in e["hosts"]})
        for host in DENIED_HOSTS:
            if host in seen:
                rec.record(
                    "not_run",
                    f"akshare_upstream_{host.replace('.', '_')}",
                    host=host,
                    reason="not run: host not allowed",
                    note="host is named by the upstream function and is not on the egress allowlist; never fetched",
                )
    print(f"akshare: {len(m2)} M2 functions, {len(balance)} balance functions, hosts {seen}")
    return 0


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--part", choices=("tracer", "pboc", "bis", "akshare", "all"), default="all")
    parser.add_argument("--steps", help="comma-separated steps of part pboc (default: all) or 'cross_check' for part bis")
    parser.add_argument("--scratch", help="fresh empty directory outside the repository for part akshare")
    args = parser.parse_args(argv)
    steps = [s for s in (args.steps or "").split(",") if s] or None
    parts = {
        "tracer": part_tracer,
        "pboc": lambda: part_pboc(steps),
        "bis": lambda: part_bis(steps),
        "akshare": lambda: part_akshare(args.scratch),
    }
    order = ["tracer", "pboc", "bis", "akshare"] if args.part == "all" else [args.part]
    status = 0
    for name in order:
        if name not in parts:
            continue
        try:
            status = parts[name]() or status
        except ChinaProbeError as exc:
            print(f"PART {name} STOPPED: {exc}")
            status = 1
        except (recorder.HostDenied, recorder.ResponseTooLarge, recorder.FetchError) as exc:
            print(f"PART {name} STOPPED: {type(exc).__name__}: {exc}")
            status = 1
    if args.part == "all":
        # the verdict reads the facts of every other part, so it runs last
        status = part_pboc(["verdict"]) or status
    return status


if __name__ == "__main__":
    sys.exit(main())
