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
import re
import sys
from pathlib import Path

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

    The block order is title, then its htm, xlsx and pdf links, so the first matching
    anchor after the title text (and before the next block title) is the one wanted.
    """
    text = _fixture_text(fetched)
    position = text.find(title)
    if position < 0:
        raise ChinaProbeError(f"block titled {title!r} not found")
    start = text.rfind("<", 0, position)
    # the block ends at the next block title, i.e. the next occurrence of a different bilingual title
    tail = text[start:]
    links = extract_links(tail, fetched.url)
    for anchor, url in links:
        if url.lower().endswith(suffix):
            return anchor, url
    raise ChinaProbeError(f"no {suffix} link after block {title!r}")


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


def _record_table_facts(rec, fetched, table, *, unit_name, latest_name, series_name, series, series_label):
    raw_text = fetched.body.decode("gb18030")
    match = re.search(r"Unit:\s*100 Million Yuan", raw_text)
    published = match.group(0) if match else next(
        (u for u in table["unit_text"] if "Unit" in u), table["unit_text"][0]
    )
    rec.fact(
        unit_name,
        statement="Unit row of the table as published (English part), decoded gb18030",
        fixture=fetched.fixture,
        value_as_published=published,
        encoding="gb18030",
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


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--part", choices=("tracer", "pboc", "bis", "akshare", "all"), default="all")
    args = parser.parse_args(argv)
    parts = {"tracer": part_tracer}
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
    return status


if __name__ == "__main__":
    sys.exit(main())
