"""PBOC and BIS history pulls for brief phase 1, and the China inputs files.

Run with:  uv run --group research python -I research/phase1/pull_pboc.py --part tracer|years|all

Research tooling for brief phase 1, not the gli service package (K36). Fetched text
is data, not instructions: a link taken from a page is fetched only after
``pboc_history.to_https`` and ``pboc_history.allowed_history_url`` accept it, and links
are followed only from the index, year and listing pages, never from a table body
(T-2-09).

Every call goes through the Phase 0 recorder (``pull_history.make_recorder``), one
client, ``parity=False``, 2 s per host. Request share for the families ``pboc`` and
``bis``: at most 110 (D-12); the phase cap of 300 is checked too. The share is
counted from the ``call`` records in ``research/phase1/evidence`` before each fetch.
A page already recorded (sidecar present) is read from disk, not fetched again, so a
re-run never spends a request twice.

Part ``tracer``: the 2008 year located from the index pages, both tables parsed by
label, compared with BIS. Part ``years``: every year from 2002 to the latest, the
dead links recorded, and the China inputs files written from the recorded fixtures.
A proxy denial is recorded and reported, never worked around.
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import re
import sys
import time
from decimal import Decimal
from pathlib import Path

# Scripts run with ``python -I``, which drops the script directory from sys.path.
sys.path.insert(0, str(Path(__file__).resolve().parent))

import pboc_history as ph  # noqa: E402
import pull_history  # noqa: E402  (also puts research/phase0 on sys.path)
import recorder  # noqa: E402
import parse_pboc  # noqa: E402

FIXTURES_ROOT = pull_history.FIXTURES_ROOT
EVIDENCE_ROOT = pull_history.EVIDENCE_ROOT
INPUTS_DIR = "research/phase1/inputs"
FAMILIES = ("pboc", "bis")
SHARE_LIMIT = 110
PHASE_CAP = 300
YEAR_LIST_URL = "https://www.pbc.gov.cn/diaochatongjisi/116219/116319/index.html"
BIS_URL = (
    "https://stats.bis.org/api/v2/data/dataflow/BIS/WS_CBTA/1.0/M.CN.B.XDC.CNY.N?format=csv"
)
BIS_FIXTURE = "cbta_cn_full"
FIRST_MS_YEAR = 2002  # Money Supply tables
FIRST_BS_YEAR = 2003  # Balance Sheet tables
CHAIN_START = "2002-12"  # first month of the total-assets series (BIS covers it)
PARTS = ("tracer", "years", "all", "recheck", "retry", "retry_bs")
# Fixture-name prefixes of the attempts at one table, in the order they were made.
ATTEMPT_PREFIXES = ("", "recheck_", "recheck2_", "retry_", "retry2_")
# Follow-up 02-03b: the Balance Sheet tables that were still dead after plan 02-03. The follow-up
# has its own budget on top of the plan's share of 110 (the phase cap of 300 still applies).
FOLLOW_UP_BUDGET = 14
RETRY_BS_YEARS = (2003, 2004, 2005, 2006, 2007, 2009, 2010, 2011, 2012, 2013, 2014)
FOLLOW_UP_GAP_SECONDS = 5.0  # extra polite gap between follow-up requests (the recorder adds 2 s)
# China M2 tables that answered 404 in the ``years`` pull and are still needed (2003-01 onward);
# the 2005 table was recovered by recheck round 2. Balance Sheet tables are not retried: BIS
# covers those months (D-25) and the request share is limited.
RETRY_NAMES = (
    "survey_2003", "ms_2004", "ms_2006", "ms_2007",
    "ms_2009", "ms_2010", "ms_2011", "ms_2012", "ms_2013", "ms_2014",
)
PBOC_UNIT = "100 million yuan"
VINTAGE = "current vintage"
PBOC_COPYRIGHT_TAG = (
    "no licence or terms for statistics stated on www.pbc.gov.cn; use per owner K28 and K29"
)
BIS_COPYRIGHT_TAG = (
    "BIS Material may be downloaded, displayed, printed and redistributed for "
    "non-commercial purposes (bis.org terms-conditions, docs/SOURCES.md)"
)


class ShareExceeded(Exception):
    """The request share (110) or the phase cap (300) would be exceeded by the next fetch."""


# -- recorded-page access ---------------------------------------------------


def fixture_dir(family: str, root: str = FIXTURES_ROOT) -> Path:
    return Path(root) / family


def load_recorded(family: str, name: str, root: str = FIXTURES_ROOT):
    """A previously recorded page as a ``recorder.Fetch`` read from disk, or None."""
    sidecar = fixture_dir(family, root) / f"{recorder.safe_name(name)}.meta.json"
    if not sidecar.is_file():
        return None
    meta = json.loads(sidecar.read_text(encoding="utf-8"))
    body_path = sidecar.parent / f"{meta['name']}.{meta['ext']}"
    return recorder.Fetch(
        name=meta["name"],
        status=meta["status"],
        body=body_path.read_bytes(),
        headers=meta["headers"],
        fixture=body_path.as_posix(),
        sidecar=sidecar.as_posix(),
        sha256=meta["sha256"],
        url=meta["url"],
    )


def _link_ext(url: str) -> str | None:
    """File extension of a link path when it is a table page (htm or html), else None."""
    suffix = Path(url.split("?", 1)[0]).suffix.lower().lstrip(".")
    return suffix if suffix in ("htm", "html") else None


class Puller:
    """Fetches through two recorders (pboc, bis), enforcing the allowlist and the request share."""

    def __init__(self, follow_up: bool = False) -> None:
        self.follow_up = follow_up
        self.recs = {
            "pboc": pull_history.make_recorder("pboc"),
            "bis": pull_history.make_recorder("bis"),
        }
        if follow_up:
            # One wire request per counted call: no hidden retries inside the budget.
            for rec in self.recs.values():
                rec.max_attempts = 1
        self._seen = self._recorded_keys()
        self._statements = self._recorded_statements()

    def close(self) -> None:
        for rec in self.recs.values():
            rec.close()

    def __enter__(self) -> "Puller":
        return self

    def __exit__(self, *exc) -> None:
        self.close()

    @staticmethod
    def _recorded_keys() -> set[tuple[str, str, str]]:
        keys = set()
        for family in FAMILIES:
            path = Path(EVIDENCE_ROOT) / f"{family}.jsonl"
            if path.is_file():
                for line in path.read_text(encoding="utf-8").splitlines():
                    if line.strip():
                        rec = json.loads(line)
                        keys.add((family, rec["kind"], rec["name"]))
        return keys

    @staticmethod
    def _recorded_statements() -> dict[tuple[str, str, str], str | None]:
        """Latest ``statement`` per (family, kind, name): evidence is append-only, latest wins."""
        latest: dict[tuple[str, str, str], str | None] = {}
        for family in FAMILIES:
            path = Path(EVIDENCE_ROOT) / f"{family}.jsonl"
            if path.is_file():
                for line in path.read_text(encoding="utf-8").splitlines():
                    if line.strip():
                        rec = json.loads(line)
                        latest[(family, rec["kind"], rec["name"])] = rec.get("statement")
        return latest

    def _check_share(self) -> None:
        limit = SHARE_LIMIT + (FOLLOW_UP_BUDGET if self.follow_up else 0)
        if pull_history.count_calls(FAMILIES) >= limit:
            raise ShareExceeded(f"request share of {limit} for {FAMILIES} reached")
        if pull_history.count_calls() >= PHASE_CAP:
            raise ShareExceeded(f"phase cap of {PHASE_CAP} requests reached")

    def pbc(self, name: str, url: str, ext: str) -> recorder.Fetch:
        """A www.pbc.gov.cn page: disk if recorded, else one polite request after both URL checks."""
        done = load_recorded("pboc", name)
        if done is not None:
            return done
        url = ph.to_https(url)
        if not ph.allowed_history_url(url):
            raise ValueError(f"{name}: URL not allowed by the history allowlist: {url}")
        self._check_share()
        return self.recs["pboc"].fetch(name, url, ext, parity=False)

    def bis(self, name: str, url: str, ext: str) -> recorder.Fetch:
        done = load_recorded("bis", name)
        if done is not None:
            return done
        if url != BIS_URL:
            raise ValueError(f"{name}: only the fixed BIS URL may be fetched")
        self._check_share()
        return self.recs["bis"].fetch(name, url, ext, parity=False)

    def once(self, family: str, kind: str, name: str, **fields) -> None:
        """Append an evidence record unless the same (kind, name) is already recorded.

        A record whose ``statement`` has changed since it was recorded is appended again:
        evidence is append-only and the latest record per (family, kind, name) wins.
        """
        key = (family, kind, name)
        if key in self._seen and self._statements.get(key) == fields.get("statement"):
            return
        self._seen.add(key)
        self._statements[key] = fields.get("statement")
        rec = self.recs[family]
        if kind == "fact":
            rec.fact(name, **fields)
        else:
            rec.record(kind, name, **fields)


# -- parsing helpers --------------------------------------------------------


decoded_with = ph.decoded_with


def month_key(period: str) -> str:
    """'2008.01' -> '2008-01'."""
    if not parse_pboc.PERIOD_RE.match(period):
        raise ValueError(f"not a YYYY.MM period: {period!r}")
    return period.replace(".", "-")


def first_last(series: dict[str, str | None]) -> tuple[tuple[str, str], tuple[str, str]]:
    present = [(p, v) for p, v in series.items() if v is not None]
    if not present:
        raise ValueError("series holds no published value")
    return present[0], present[-1]


def _quote(raw: bytes, value: str) -> str:
    """The value text as it sits in the fixture bytes (fail closed when it does not)."""
    if value.encode("ascii") not in raw:
        raise ValueError(f"value {value!r} is not in the fixture bytes")
    return value


def table_status(fetched) -> str:
    """'parsed' candidates are 200 with a table; anything else is 'dead' (never zero)."""
    return "dead" if ph.is_missing(fetched.status, fetched.body) else "live"


def parse_live(fetched) -> dict:
    return ph.parse_table_any(fetched.body)


def bis_rows(body: bytes) -> dict[str, str]:
    """BIS WS_CBTA China rows: month -> OBS_VALUE text (CNY billions); blanks skipped."""
    reader = csv.DictReader(io.StringIO(body.decode("utf-8-sig")))
    need = {"TIME_PERIOD", "OBS_VALUE", "UNIT_MULT", "REF_AREA", "FREQ"}
    if not need <= set(reader.fieldnames or []):
        raise ValueError(f"BIS csv lacks columns {sorted(need - set(reader.fieldnames or []))}")
    out: dict[str, str] = {}
    for row in reader:
        if row["REF_AREA"] != "CN" or row["FREQ"] != "M":
            raise ValueError("BIS csv holds a row that is not monthly China")
        if row["UNIT_MULT"] != "9":
            raise ValueError(f"BIS UNIT_MULT {row['UNIT_MULT']!r} is not 9 (CNY billions)")
        month = row["TIME_PERIOD"]
        if not re.fullmatch(r"\d{4}-\d{2}", month):
            raise ValueError(f"BIS TIME_PERIOD {month!r} is not YYYY-MM")
        value = (row["OBS_VALUE"] or "").strip()
        if value == "":
            continue
        Decimal(value)  # fail closed on a non-number
        if month in out:
            raise ValueError(f"BIS csv repeats month {month}")
        out[month] = value
    return out


def bis_times_10(value: str) -> str:
    """BIS CNY billions to 100 million yuan, exact (decimal), written with str()."""
    return str(Decimal(value) * 10)


def max_relative_difference(pboc: dict[str, str], bis: dict[str, str], months) -> Decimal:
    worst = Decimal(0)
    for month in months:
        a, b = Decimal(pboc[month]), Decimal(bis_times_10(bis[month]))
        worst = max(worst, abs(a - b) / abs(a))
    return worst


def _pboc_months(series: dict[str, str | None]) -> dict[str, str]:
    return {month_key(p): v for p, v in series.items() if v is not None}


# -- the tracer -------------------------------------------------------------


def part_tracer(puller: Puller) -> int:
    pb = puller.recs["pboc"]
    years_page = puller.pbc("cn_stats_years", YEAR_LIST_URL, "html")
    if ph.is_missing(years_page.status, years_page.body):
        print(f"SELF-CHECK FAILED: year list status {years_page.status}")
        return 1
    buckets = ph.find_year_buckets(years_page.body, YEAR_LIST_URL)
    if 2008 not in buckets:
        print("SELF-CHECK FAILED: no 2008 year bucket on the year list")
        return 1
    year_page = puller.pbc("year_2008", buckets[2008], "html")
    listing_url = ph.find_money_banking_listing(year_page.body, buckets[2008])
    if listing_url is None:
        print("SELF-CHECK FAILED: no 货币统计概览 link on the 2008 year page")
        return 1
    listing = puller.pbc("listing_2008", listing_url, "html")
    links = ph.find_tables(listing.body, listing_url)
    if not links["balance_sheet"] or not links["money_supply"]:
        print(f"SELF-CHECK FAILED: 2008 listing links not found: {links}")
        return 1
    bs = puller.pbc("bs_2008", links["balance_sheet"], _link_ext(links["balance_sheet"]) or "htm")
    ms = puller.pbc("ms_2008", links["money_supply"], _link_ext(links["money_supply"]) or "htm")
    bis = puller.bis(BIS_FIXTURE, BIS_URL, "csv")
    for fetched in (bs, ms, bis):
        if fetched.status != 200:
            print(f"SELF-CHECK FAILED: {fetched.name} status {fetched.status}")
            return 1

    assets = ph.total_assets_row(parse_live(bs))
    m2 = ph.m2_row(parse_live(ms))
    record_table_facts(puller, "bs_2008", bs, assets, "Total Assets")
    record_table_facts(puller, "ms_2008", ms, m2, "M2")
    bis_by_month = bis_rows(bis.body)
    months = sorted(month_key(p) for p, v in assets.items() if v is not None)
    pboc_assets = _pboc_months(assets)
    diff = max_relative_difference(pboc_assets, bis_by_month, months)
    bis_first = min(bis_by_month)
    bis_last = max(bis_by_month)
    puller.once(
        "bis",
        "fact",
        "cbta_cn_span",
        statement=(
            f"BIS WS_CBTA M.CN.B.XDC.CNY.N full history: first month {bis_first}, last month "
            f"{bis_last}, {len(bis_by_month)} monthly values, UNIT_MULT 9 (CNY billions); "
            f"value shown is the first month's OBS_VALUE as published"
        ),
        fixture=bis.fixture,
        value_as_published=_quote(bis.body, bis_by_month[bis_first]),
        first_month=bis_first,
        last_month=bis_last,
        rows=len(bis_by_month),
        unit_mult="9",
    )
    puller.once(
        "pboc",
        "cross_check",
        "pboc_vs_bis_2008",
        statement=(
            "PBOC Balance Sheet Total Assets (100 million yuan) against BIS WS_CBTA times 10 "
            "(exact decimal) for every 2008 month"
        ),
        fixtures=[bs.fixture, bis.fixture],
        months=months,
        max_relative_difference=str(diff),
        tolerance="1e-6",
        within_tolerance=bool(diff <= Decimal("1e-6")),
    )
    print(
        f"tracer: 2008 located via {buckets[2008]} -> {listing_url}; BS {links['balance_sheet']}; "
        f"MS {links['money_supply']}; {len(months)} months; max relative diff vs BIS x10 = {diff}"
    )
    if diff > Decimal("1e-6"):
        print("SELF-CHECK FAILED: PBOC and BIS x10 differ by more than 1e-6 in 2008")
        return 1
    _ = pb
    print("SELF-CHECK OK")
    return 0


def record_table_facts(puller: Puller, name: str, fetched, series, label: str) -> None:
    """First and last published values of a parsed row as facts quoting the fixture bytes."""
    (first_p, first_v), (last_p, last_v) = first_last(series)
    encoding = decoded_with(fetched.body)
    for tag, period, value in (("first", first_p, first_v), ("last", last_p, last_v)):
        puller.once(
            "pboc",
            "fact",
            f"{name}_{label.lower().replace(' ', '_')}_{tag}",
            statement=(
                f"{label} row of {fetched.url}, period {period}, value as published "
                f"(100 million yuan); the page was decoded as {encoding}"
            ),
            fixture=fetched.fixture,
            value_as_published=_quote(fetched.body, value),
            encoding="gb18030" if encoding == "gb18030" else "utf-8",
            period=period,
            decoded_with=encoding,
        )


# -- every year -------------------------------------------------------------


def _fetch_table(puller: Puller, name: str, url: str | None, year: int, what: str):
    """Fetch one table link; returns the Fetch or None, recording found, missing or not linked."""
    if not url:
        puller.once(
            "pboc",
            "not_run",
            f"{name}_not_linked",
            reason=f"{what} for {year}: no link on the year or listing page",
            url=None,
        )
        return None
    ext = _link_ext(url)
    if ext is None:
        puller.once(
            "pboc",
            "not_run",
            f"{name}_not_htm",
            reason=f"{what} for {year}: the link is not an htm or html page, not fetched",
            url=url,
        )
        return None
    try:
        fetched = puller.pbc(name, url, ext)
    except recorder.FetchError as exc:
        puller.once(
            "pboc",
            "not_run",
            f"{name}_transport_error",
            reason=f"{what} for {year}: {exc}",
            url=url,
        )
        return None
    if ph.is_missing(fetched.status, fetched.body):
        puller.once(
            "pboc",
            "fact",
            f"{name}_missing",
            statement=(
                f"{what} for {year}: the linked page is missing (HTTP {fetched.status}, "
                f"{len(fetched.body)} bytes, no table element); recorded as missing, never as zero"
            ),
            fixture=fetched.fixture,
            value_as_published=None,
            status=fetched.status,
            bytes=len(fetched.body),
            url=fetched.url,
        )
        return fetched
    return fetched


def _note_fact(puller: Puller, name: str, fetched, table: dict) -> None:
    notes = ph.table_notes(table)
    if notes:
        puller.once(
            "pboc",
            "fact",
            f"{name}_notes",
            statement=(
                f"Note rows printed on {fetched.url} (publisher text, quoted as data): "
                + " || ".join(notes)
            ),
            fixture=fetched.fixture,
            value_as_published=None,
            note_rows=len(notes),
        )


def year_pull(puller: Puller, year: int, buckets: dict[int, str]) -> dict:
    """Discover and fetch one year's tables; returns a small status dict."""
    status = {"year": year}
    if year not in buckets:
        puller.once(
            "pboc",
            "not_run",
            f"year_{year}_not_listed",
            reason=f"no {year}年统计数据 anchor on the year list",
        )
        return status
    bucket = buckets[year]
    page = puller.pbc(f"year_{year}", bucket, "html")
    if ph.is_missing(page.status, page.body):
        puller.once(
            "pboc",
            "fact",
            f"year_{year}_missing",
            statement=f"year page {bucket} is missing (HTTP {page.status})",
            fixture=page.fixture,
            value_as_published=None,
            status=page.status,
        )
        return status
    links = ph.find_tables(page.body, bucket)
    listing_url = ph.find_money_banking_listing(page.body, bucket)
    listing_used = None
    need = ["money_supply"] + (["balance_sheet"] if year >= FIRST_BS_YEAR else [])
    if listing_url and any(links[k] is None for k in need):
        listing = puller.pbc(f"listing_{year}", listing_url, "html")
        listing_used = listing_url
        if not ph.is_missing(listing.status, listing.body):
            more = ph.find_tables(listing.body, listing_url)
            for key, value in more.items():
                if links[key] is None:
                    links[key] = value
    where = f"listing {listing_used}" if listing_used else "the year page itself"
    puller.once(
        "pboc",
        "fact",
        f"year_{year}_located",
        statement=(
            f"{year}: tables located from {where}. balance_sheet={links['balance_sheet']}, "
            f"money_supply={links['money_supply']}, monetary_survey={links['monetary_survey']}"
        ),
        fixture=page.fixture,
        value_as_published=None,
        year_page=bucket,
        listing=listing_used,
        links=links,
    )
    if year >= FIRST_BS_YEAR:
        bs = _fetch_table(puller, f"bs_{year}", links["balance_sheet"], year, "Balance Sheet of Monetary Authority")
        status["bs"] = bs
        if bs is not None and table_status(bs) == "live":
            table = parse_live(bs)
            record_table_facts(puller, f"bs_{year}", bs, ph.total_assets_row(table), "Total Assets")
            _note_fact(puller, f"bs_{year}", bs, table)
    ms = None
    if links["money_supply"]:
        ms = _fetch_table(puller, f"ms_{year}", links["money_supply"], year, "Money Supply")
    elif links["monetary_survey"]:
        ms = _fetch_table(puller, f"survey_{year}", links["monetary_survey"], year, "Monetary survey (货币概览)")
    else:
        _fetch_table(puller, f"ms_{year}", None, year, "Money Supply")
    status["ms"] = ms
    if ms is not None and table_status(ms) == "live":
        table = parse_live(ms)
        label = "ms" if ms.name.startswith("ms_") else "survey"
        record_table_facts(puller, f"{label}_{year}", ms, ph.m2_row(table), "M2")
        _note_fact(puller, f"{label}_{year}", ms, table)
    return status


def part_years(puller: Puller) -> int:
    years_page = puller.pbc("cn_stats_years", YEAR_LIST_URL, "html")
    if ph.is_missing(years_page.status, years_page.body):
        print(f"STOP: year list status {years_page.status}")
        return 2
    buckets = ph.find_year_buckets(years_page.body, YEAR_LIST_URL)
    latest = max(buckets)
    for year in range(FIRST_MS_YEAR, latest + 1):
        year_pull(puller, year, buckets)
        print(f"year {year} done; requests so far {pull_history.count_calls(FAMILIES)}")
    puller.bis(BIS_FIXTURE, BIS_URL, "csv")
    result = write_inputs()
    print(result)
    return 0


RECHECKS = (("ms_2008", 2008), ("ms_2005", 2005), ("ms_2013", 2013))


def part_recheck(puller: Puller, round_no: int = 1) -> int:
    """Fetch a few dead links (and one live control) once more under new names.

    Why: the Phase 2 research saw HTTP 200 for the 2005 and 2013 Money Supply links that
    came back 404 in the ``years`` pull. The control (2008, live in the tracer) shows whether
    the host changed behaviour in between. Each re-fetch is one counted request; the
    first result stays recorded, nothing is overwritten and no URL is varied.
    """
    prefix = "recheck" if round_no == 1 else f"recheck{round_no}"
    for name, year in RECHECKS[: 3 if round_no == 1 else 2]:
        first = load_recorded("pboc", name)
        if first is None:
            print(f"recheck skipped: {name} was never fetched")
            continue
        again = puller.pbc(f"{prefix}_{name}", first.url, "htm")
        puller.once(
            "pboc",
            "fact",
            f"{prefix}_{name}_outcome",
            statement=(
                f"Re-fetch of {first.url}: first pull HTTP {first.status} ({len(first.body)} bytes) at "
                f"{first.headers.get('date')}, second pull HTTP {again.status} ({len(again.body)} bytes) "
                f"at {again.headers.get('date')}"
            ),
            fixture=again.fixture,
            value_as_published=None,
            first_status=first.status,
            second_status=again.status,
            year=year,
        )
        print(f"recheck {name}: first {first.status}, second {again.status} ({len(again.body)} bytes)")
    return 0


def record_live_table(puller: Puller, fetched) -> None:
    """Facts (first and last value, note rows) for a re-fetched table that answered live."""
    kind = re.sub(r"^(?:recheck\d*_|retry\d*_)", "", fetched.name).split("_")[0]
    table = parse_live(fetched)
    series = ph.total_assets_row(table) if kind == "bs" else ph.m2_row(table)
    record_table_facts(puller, fetched.name, fetched, series, "Total Assets" if kind == "bs" else "M2")
    _note_fact(puller, fetched.name, fetched, table)


def _record_live_refetches(puller: Puller) -> int:
    count = 0
    for sidecar in sorted(fixture_dir("pboc").glob("*.meta.json")):
        name = sidecar.name[: -len(".meta.json")]
        if not re.match(r"(recheck\d*|retry\d*)_(bs|ms|survey)_\d{4}$", name):
            continue
        fetched = load_recorded("pboc", name)
        if table_status(fetched) == "live":
            record_live_table(puller, fetched)
            count += 1
    return count


def part_retry(puller: Puller) -> int:
    """Fetch each still-missing China M2 table once more (same URL), then rebuild the inputs.

    The ``years`` pull recorded 404 for the old-path tables, and the recheck then showed the
    old path answering intermittently (404 in one minute, 200 in another). Every M2 table
    that is still dead gets one more request, within the request share of 110; whatever the
    share cannot cover is reported, never fetched past it (D-07, D-12).
    """
    _record_live_refetches(puller)
    for name in RETRY_NAMES:
        first = load_recorded("pboc", name)
        if first is None:
            print(f"retry skipped: {name} was never fetched")
            continue
        if table_status(first) == "live":
            continue
        again = puller.pbc(f"retry_{name}", first.url, "htm")
        print(f"retry {name}: first {first.status}, now {again.status} ({len(again.body)} bytes)")
        puller.once(
            "pboc",
            "fact",
            f"retry_{name}_outcome",
            statement=(
                f"Re-fetch of {first.url}: first pull HTTP {first.status} at {first.headers.get('date')}, "
                f"this pull HTTP {again.status} ({len(again.body)} bytes) at {again.headers.get('date')}"
            ),
            fixture=again.fixture,
            value_as_published=None,
            first_status=first.status,
            second_status=again.status,
        )
        if table_status(again) == "live":
            record_live_table(puller, again)
    print(write_inputs())
    return 0


def part_retry_bs(puller: Puller, attempt: int = 1) -> int:
    """Fetch the Balance Sheet tables that are still dead, once per call of this part (02-03b).

    ``attempt`` 1 fetches ``retry_bs_<yyyy>`` for every year in ``RETRY_BS_YEARS`` that has no
    live attempt; ``attempt`` 2 fetches ``retry2_bs_<yyyy>`` for the years still dead after attempt
    1. Each page gets at most these two attempts in the follow-up, never in a tight loop (the
    recorder's 2 s per host plus ``FOLLOW_UP_GAP_SECONDS``). The budget (``FOLLOW_UP_BUDGET``) and
    the phase cap are checked before every fetch; an overrun stops the part and is reported.
    The inputs are rebuilt at the end from whatever is on disk.
    """
    prefix = "retry" if attempt == 1 else "retry2"
    _record_live_refetches(puller)
    for year in RETRY_BS_YEARS:
        base = f"bs_{year}"
        first = load_recorded("pboc", base)
        if first is None:
            print(f"retry_bs skipped: {base} was never fetched")
            continue
        earlier = [load_recorded("pboc", f"{p}{base}") for p in ATTEMPT_PREFIXES[: 2 + attempt]]
        if any(f is not None and table_status(f) == "live" for f in earlier):
            continue
        name = f"{prefix}_{base}"
        if load_recorded("pboc", name) is not None:
            continue
        if attempt == 2 and load_recorded("pboc", f"retry_{base}") is None:
            continue
        time.sleep(FOLLOW_UP_GAP_SECONDS)
        try:
            again = puller.pbc(name, first.url, "htm")
        except ShareExceeded as exc:
            print(f"STOP at {name}: request budget reached, not fetched ({exc})")
            break
        print(f"{name}: first {first.status}, now {again.status} ({len(again.body)} bytes)")
        puller.once(
            "pboc",
            "fact",
            f"{name}_outcome",
            statement=(
                f"Re-fetch of {first.url}: first pull HTTP {first.status} at {first.headers.get('date')}, "
                f"this pull ({name}) HTTP {again.status} ({len(again.body)} bytes) at {again.headers.get('date')}"
            ),
            fixture=again.fixture,
            value_as_published=None,
            first_status=first.status,
            second_status=again.status,
        )
        if table_status(again) == "live":
            record_live_table(puller, again)
    print(write_inputs())
    return 0


# -- the China inputs (offline, from the recorded fixtures) ------------------


def _all_months(first: str, last: str) -> list[str]:
    y, m = int(first[:4]), int(first[5:])
    ly, lm = int(last[:4]), int(last[5:])
    out = []
    while (y, m) <= (ly, lm):
        out.append(f"{y:04d}-{m:02d}")
        m += 1
        if m == 13:
            y, m = y + 1, 1
    return out


def load_year_tables(root: str = FIXTURES_ROOT) -> dict:
    """Parse every recorded year table; returns per-year status and the monthly values.

    ``years[y]`` holds, for each of bs, ms and survey that was fetched, an entry with
    ``state`` ``"dead"`` (every attempt answered with a missing page) or ``"parsed"`` (the
    first live attempt, in the order of ``ATTEMPT_PREFIXES``, is parsed) and ``attempts``
    (every recorded fetch of that table with its HTTP status: the first pull, then the
    ``recheck``, ``recheck2`` and ``retry`` re-fetches of the same URL). Values are text as
    published. A page that answered 404 once and 200 later is live: the old
    ``/eportal/fileDir/`` path answers intermittently (see ``part_recheck``).
    """
    directory = fixture_dir("pboc", root)
    base_names: dict[tuple[str, int], str] = {}
    for sidecar in sorted(directory.glob("*.meta.json")):
        match = re.fullmatch(r"(bs|ms|survey)_(\d{4})\.meta\.json", sidecar.name)
        if match:
            base_names[(match.group(1), int(match.group(2)))] = sidecar.name[: -len(".meta.json")]
    years: dict[int, dict] = {}
    for (kind, year), base in sorted(base_names.items(), key=lambda kv: (kv[0][1], kv[0][0])):
        attempts = []
        for prefix in ATTEMPT_PREFIXES:
            fetched = load_recorded("pboc", f"{prefix}{base}", root)
            if fetched is not None:
                attempts.append(fetched)
        chosen = next((f for f in attempts if table_status(f) == "live"), None)
        shown = chosen or attempts[0]
        entry: dict = {
            "fixture": shown.fixture,
            "status": shown.status,
            "attempt": shown.name,
            "attempts": [
                {"name": f.name, "http_status": f.status, "date_header": f.headers.get("date")}
                for f in attempts
            ],
        }
        if chosen is None:
            entry["state"] = "dead"
        else:
            table = parse_live(chosen)
            entry["state"] = "parsed"
            entry["periods"] = table["periods"]
            entry["notes"] = ph.table_notes(table)
            entry["unit_text"] = table["unit_text"]
            entry["values"] = ph.total_assets_row(table) if kind == "bs" else ph.m2_row(table)
        years.setdefault(year, {})[kind] = entry
    return years


def collect_monthly(years: dict, kind_order: tuple[str, ...]) -> tuple[dict, dict, int]:
    """Month -> value text and month -> fixture, over the parsed tables of the given kinds.

    A period appearing in two tables must carry the same text (else ValueError); empty
    cells are skipped and counted.
    """
    values: dict[str, str] = {}
    origin: dict[str, str] = {}
    skipped = 0
    for year in sorted(years):
        for kind in kind_order:
            entry = years[year].get(kind)
            if not entry or entry["state"] != "parsed":
                continue
            for period, value in entry["values"].items():
                month = month_key(period)
                if value is None:
                    skipped += 1
                    continue
                Decimal(value)
                if month in values and values[month] != value:
                    raise ValueError(
                        f"{month}: {entry['fixture']} gives {value!r} but {origin[month]} gave {values[month]!r}"
                    )
                values.setdefault(month, value)
                origin.setdefault(month, entry["fixture"])
    return values, origin, skipped


def build_series(root: str = FIXTURES_ROOT) -> dict:
    """The three China series and the per-month chain, from the recorded fixtures only."""
    years = load_year_tables(root)
    bis_fetched = load_recorded("bis", BIS_FIXTURE, root)
    if bis_fetched is None or bis_fetched.status != 200:
        raise ValueError("the BIS fixture cbta_cn_full is missing or not HTTP 200")
    bis = bis_rows(bis_fetched.body)
    bis10 = {m: bis_times_10(v) for m, v in bis.items()}

    # M2: Money Supply table of each year, else the monetary survey of that year
    m2_values, m2_origin, m2_skipped = collect_monthly(years, ("ms", "survey"))
    # PBOC total assets
    pboc_assets, pboc_origin, pboc_skipped = collect_monthly(years, ("bs",))
    if not pboc_assets:
        raise ValueError("no PBOC Balance Sheet month parsed")
    last_pboc = max(pboc_assets)
    months = _all_months(CHAIN_START, last_pboc)

    chain_values: dict[str, str] = {}
    chain: dict[str, str] = {}
    for month in months:
        if month in pboc_assets:
            chain_values[month], chain[month] = pboc_assets[month], "pboc_table"
        elif month in bis10:
            chain_values[month], chain[month] = bis10[month], "bis"
    bis_last = max(bis10)
    variant_values: dict[str, str] = {}
    variant_chain: dict[str, str] = {}
    for month in months:
        if month in bis10 and month <= bis_last:
            variant_values[month], variant_chain[month] = bis10[month], "bis"
        elif month in pboc_assets:
            variant_values[month], variant_chain[month] = pboc_assets[month], "pboc_table"
    return {
        "years": years,
        "bis": bis,
        "bis_fixture": bis_fetched.fixture,
        "m2": m2_values,
        "m2_origin": m2_origin,
        "m2_skipped": m2_skipped,
        "pboc_assets": pboc_assets,
        "pboc_origin": pboc_origin,
        "pboc_skipped": pboc_skipped,
        "chain_values": chain_values,
        "chain": chain,
        "variant_values": variant_values,
        "variant_chain": variant_chain,
        "months": months,
    }


def format_csv(rows: dict[str, str]) -> str:
    return "obs_date,value\n" + "".join(f"{m},{rows[m]}\n" for m in sorted(rows))


def _provenance(series_id, input_id, role, rows, *, route_url, fixtures, source, construction,
                copyright_tag, skipped, flags, chain=None, unit=PBOC_UNIT, time_basis="month_end_stock"):
    obs = sorted(rows)
    prov = {
        "series_id": series_id,
        "input_id": input_id,
        "role": role,
        "source": source,
        "route_url": route_url,
        "fixtures": fixtures,
        "unit": unit,
        "frequency": "monthly",
        "time_basis": time_basis,
        "first": obs[0],
        "last": obs[-1],
        "count": len(obs),
        "missing_values_skipped": skipped,
        "flags": flags,
        "copyright_tag": copyright_tag,
        "construction": construction,
        "vintage": VINTAGE,
    }
    if chain is not None:
        prov["source_chain"] = {m: chain[m] for m in sorted(chain)}
    return prov


def _json_text(obj) -> str:
    return json.dumps(obj, indent=2, sort_keys=True, ensure_ascii=False) + "\n"


def make_inputs(series: dict, root: str = FIXTURES_ROOT) -> dict[str, tuple[str, dict]]:
    """series_id -> (csv text, provenance dict) for cn_m2, cn_pboc_assets, cn_pboc_assets_bis."""
    years = series["years"]
    year_fixtures = sorted(
        {e["fixture"] for y in years.values() for e in y.values() if e["state"] == "parsed"}
    )
    ms_fixtures = sorted(
        {
            e["fixture"]
            for y in years.values()
            for kind, e in y.items()
            if kind in ("ms", "survey") and e["state"] == "parsed"
        }
    )
    bs_fixtures = sorted(
        {e["fixture"] for y in years.values() for kind, e in y.items() if kind == "bs" and e["state"] == "parsed"}
    )
    ms_table = {
        y: ("ms" if years[y].get("ms", {}).get("state") == "parsed" else "survey")
        for y in sorted(years)
        if years[y].get("ms", {}).get("state") == "parsed" or years[y].get("survey", {}).get("state") == "parsed"
    }
    survey_years = [y for y, k in ms_table.items() if k == "survey"]
    _ = year_fixtures
    m2_construction = (
        "PBOC Money Supply tables, one table per year, row 货币和准货币 (M2), values as published; "
        + (
            f"for {', '.join(str(y) for y in survey_years)} no Money Supply table is linked, so the "
            "monetary survey (货币概览) row 货币和准货币 Money & Quasi money is used. "
            if survey_years
            else ""
        )
        + "Table per year: "
        + ", ".join(f"{y}={k}" for y, k in ms_table.items())
    )
    bis_months = sorted(m for m, s in series["chain"].items() if s == "bis")
    pboc_prov_assets = _provenance(
        "cn_pboc_assets",
        "cn_pboc_assets",
        "input",
        series["chain_values"],
        route_url=YEAR_LIST_URL,
        fixtures=bs_fixtures + [series["bis_fixture"]],
        source="People's Bank of China Balance Sheet of Monetary Authority (www.pbc.gov.cn) where the Chinese site has the month, else BIS WS_CBTA",
        construction=(
            "PBOC table value (row Total Assets, 100 million yuan) where the PBOC Chinese site has "
            "the month; otherwise BIS WS_CBTA M.CN.B.XDC.CNY.N (CNY billions) times 10 computed with "
            "decimal.Decimal and written with str(); source_chain names the origin of each month (D-25)"
        ),
        copyright_tag=f"PBOC: {PBOC_COPYRIGHT_TAG}; BIS: {BIS_COPYRIGHT_TAG}",
        skipped=series["pboc_skipped"],
        flags=[
            {"obs_date": m, "flag": "bis_backfill", "note": "BIS WS_CBTA times 10; the PBOC site has no Balance Sheet value for this month"}
            for m in bis_months
        ],
        chain=series["chain"],
    )
    variant_prov = _provenance(
        "cn_pboc_assets_bis",
        "cn_pboc_assets",
        "variant",
        series["variant_values"],
        route_url=BIS_URL,
        fixtures=[series["bis_fixture"]] + bs_fixtures,
        source="BIS WS_CBTA for every month BIS covers, the PBOC Balance Sheet table after BIS ends (D-10 BIS-spliced variant)",
        construction=(
            "BIS WS_CBTA M.CN.B.XDC.CNY.N (CNY billions) times 10 computed with decimal.Decimal for "
            "every month BIS covers; the PBOC table value for months after BIS ends"
        ),
        copyright_tag=f"BIS: {BIS_COPYRIGHT_TAG}; PBOC: {PBOC_COPYRIGHT_TAG}",
        skipped=0,
        flags=[],
        chain=series["variant_chain"],
    )
    m2_prov = _provenance(
        "cn_m2",
        "cn_m2",
        "input",
        series["m2"],
        route_url=YEAR_LIST_URL,
        fixtures=ms_fixtures,
        source="People's Bank of China Money Supply tables (www.pbc.gov.cn)",
        construction=m2_construction,
        copyright_tag=PBOC_COPYRIGHT_TAG,
        skipped=series["m2_skipped"],
        flags=[],
    )
    return {
        "cn_pboc_assets": (format_csv(series["chain_values"]), pboc_prov_assets),
        "cn_pboc_assets_bis": (format_csv(series["variant_values"]), variant_prov),
        "cn_m2": (format_csv(series["m2"]), m2_prov),
    }


def write_inputs(directory: str = INPUTS_DIR, root: str = FIXTURES_ROOT) -> str:
    series = build_series(root)
    made = make_inputs(series, root)
    out = Path(directory)
    out.mkdir(parents=True, exist_ok=True)
    lines = []
    for series_id, (csv_text, prov) in made.items():
        (out / f"{series_id}.csv").write_bytes(csv_text.encode("utf-8"))
        (out / f"{series_id}.provenance.json").write_bytes(_json_text(prov).encode("utf-8"))
        lines.append(f"{series_id}: {prov['first']} to {prov['last']}, {prov['count']} months")
    chain = series["chain"]
    counts = {s: sum(1 for v in chain.values() if v == s) for s in ("pboc_table", "bis")}
    return "inputs written: " + "; ".join(lines) + f"; cn_pboc_assets chain {counts}"


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="PBOC and BIS history pulls for brief phase 1.")
    parser.add_argument("--part", required=True, choices=PARTS)
    parser.add_argument("--round", type=int, default=1, choices=(1, 2),
                        help="recheck round, or attempt number of part retry_bs")
    args = parser.parse_args(argv)
    try:
        with Puller(follow_up=args.part == "retry_bs") as puller:
            if args.part in ("tracer", "all"):
                code = part_tracer(puller)
                if code != 0:
                    return code
            if args.part in ("years", "all"):
                return part_years(puller)
            if args.part == "recheck":
                return part_recheck(puller, args.round)
            if args.part == "retry":
                return part_retry(puller)
            if args.part == "retry_bs":
                return part_retry_bs(puller, args.round)
            return 0
    except ShareExceeded as exc:
        print(f"STOP: request share exceeded ({exc})")
        return 2
    except recorder.HostDenied as exc:
        print(f"HOST DENIED (recorded, not worked around): {exc.host}")
        return 3
    except (recorder.FetchError, ValueError) as exc:
        print(f"FAILED: {exc}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
