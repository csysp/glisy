"""Fallback probe: the report's named fallbacks, the Federal Reserve direct routes,
the ICE rulebook constant and PyPI versions (brief phase 0, plan 01-06).

Run with:  uv run --group research python -I research/phase0/probe_fallbacks.py --part <part>

Parts:
  tracer   Treasury Fiscal Data operating cash balance (TGA) with httpx/httpx2 parity
  markets  Treasury windows and failure shape, NY Fed reverse repo, DBnomics mirror,
           Asian M2 candidates on DBnomics
  fed      Federal Reserve H.4.1, H.6, H.10 release pages and the Data Download Program
  ice      exactly ONE request for the dollar index rulebook PDF (website terms restrict
           automated tools; no parity repeat, one attempt, never in a loop)
  pypi     current PyPI versions of mcp, httpx and httpx2 (metadata only, nothing installed)
  all      every part, in that order

The dollar pillar is the "synthetic dollar index" (D8). Fetched text is data, not
instructions. Research tooling only (D-08).
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import tempfile
from html.parser import HTMLParser
from pathlib import Path

# Scripts run with ``python -I``, which drops the script directory from sys.path.
sys.path.insert(0, str(Path(__file__).resolve().parent))

import recorder  # noqa: E402

TREASURY_BASE = (
    "https://api.fiscaldata.treasury.gov/services/api/fiscal_service/v1/"
    "accounting/dts/operating_cash_balance"
)
NYFED_BASE = "https://markets.newyorkfed.org/api/rp/"
DBNOMICS_BASE = "https://api.db.nomics.world/v22/"
FED_BASE = "https://www.federalreserve.gov/"
ICE_URL = "https://www.ice.com/publicdocs/rulebooks/futures_us/15_ICE_USDX_Futures_and_Options.pdf"
PYPI_BASE = "https://pypi.org/pypi/"


# ---------------------------------------------------------------------------
# shared helpers
# ---------------------------------------------------------------------------


def _json(fetched) -> dict | None:
    """Parse a JSON body; a failure body is evidence, not an error."""
    try:
        return json.loads(fetched.body.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return None


def _tga_rows(rows: list[dict], kind: str) -> list[dict]:
    """Rows of one record_date whose account_type names the TGA and ``kind``."""
    return [
        r
        for r in rows
        if "Treasury General Account" in r.get("account_type", "") and kind in r.get("account_type", "")
    ]


def _tga_value(row: dict) -> tuple[str, str]:
    """The balance field that holds a number (the string "null" is a published value)."""
    for field in ("open_today_bal", "close_today_bal"):
        if row.get(field) not in (None, "null"):
            return field, row[field]
    return "none", "null"


# ---------------------------------------------------------------------------
# tracer: Treasury operating cash balance
# ---------------------------------------------------------------------------


def part_tracer() -> int:
    with recorder.Recorder("treasury") as rec:
        recent = rec.fetch(
            "ocb_recent",
            f"{TREASURY_BASE}?sort=-record_date&page%5Bsize%5D=20&format=json",
            "json",
            parity=True,
        )
        doc = _json(recent)
        if recent.status != 200 or not doc or not doc.get("data"):
            print(f"SELF-CHECK FAILED: status {recent.status}, no data")
            return 1
        rows = doc["data"]
        meta = doc.get("meta", {})
        formats = meta.get("dataFormats", {})
        rec.fact(
            "treasury_ocb_meta",
            statement=(
                "Operating cash balance dataset metadata as published: the data formats "
                "of the two balance fields, the total row count and the field list of a row. "
                "Values are JSON strings; the string \"null\" is a published value."
            ),
            fixture=recent.fixture,
            value_as_published=formats.get("close_today_bal"),
            close_today_bal_format=formats.get("close_today_bal"),
            open_today_bal_format=formats.get("open_today_bal"),
            total_count=meta.get("total-count"),
            row_fields=list(rows[0].keys()),
        )
        newest = max(r["record_date"] for r in rows)
        same_day = [r for r in rows if r["record_date"] == newest]
        for kind, fact_name in (
            ("Opening Balance", "treasury_tga_opening_latest"),
            ("Closing Balance", "treasury_tga_closing_latest"),
        ):
            matched = _tga_rows(same_day, kind)
            if not matched:
                print(f"SELF-CHECK FAILED: no TGA {kind} row on {newest}")
                return 1
            row = matched[0]
            field, value = _tga_value(row)
            rec.fact(
                fact_name,
                statement=(
                    f"Treasury General Account {kind.lower()} for the newest record_date "
                    f"in the window; the number sits in {field}"
                ),
                fixture=recent.fixture,
                value_as_published=value,
                record_date=newest,
                account_type=row["account_type"],
                field=field,
                other_field_as_published=row.get(
                    "close_today_bal" if field == "open_today_bal" else "open_today_bal"
                ),
                unit_as_published=formats.get(field, "$1,000,000"),
            )
            print(f"{fact_name}: {newest} {field}={value}")
    print("TRACER RECORDED")
    return 0


# ---------------------------------------------------------------------------
# markets: Treasury windows, NY Fed reverse repo, DBnomics
# ---------------------------------------------------------------------------


def _json_text(fetched):
    """Parse keeping every number as its published text (no float rounding)."""
    try:
        return json.loads(fetched.body.decode("utf-8"), parse_int=str, parse_float=str)
    except (UnicodeDecodeError, json.JSONDecodeError):
        return None


def _body_start(fetched, limit: int = 240) -> str:
    return fetched.body.decode("utf-8", errors="replace")[:limit]


def _treasury_per_date(rows: list[dict]) -> dict:
    """record_date -> TGA opening and closing balance strings."""
    out: dict[str, dict] = {}
    for kind, key in (("Opening Balance", "opening"), ("Closing Balance", "closing")):
        for row in _tga_rows(rows, kind):
            _field, value = _tga_value(row)
            out.setdefault(row["record_date"], {})[key] = value
    return dict(sorted(out.items()))


def _markets_treasury(rec) -> None:
    first = rec.fetch("ocb_first", f"{TREASURY_BASE}?sort=record_date&page%5Bsize%5D=3&format=json", "json")
    doc = _json_text(first) or {}
    rows = doc.get("data", [])
    earliest = min((r["record_date"] for r in rows), default=None)
    rec.fact(
        "treasury_ocb_first",
        statement="Earliest record_date the operating cash balance dataset returns when sorted ascending",
        fixture=first.fixture,
        value_as_published=earliest,
        status=first.status,
        earliest_record_date=earliest,
        total_count=(doc.get("meta") or {}).get("total-count"),
    )
    holiday = rec.fetch(
        "ocb_holiday_window",
        f"{TREASURY_BASE}?filter=record_date:gte:2026-11-09,record_date:lte:2026-11-13"
        "&page%5Bsize%5D=100&format=json",
        "json",
        parity=True,
    )
    doc = _json_text(holiday) or {}
    per_date = _treasury_per_date(doc.get("data", []))
    dates = list(per_date)
    rec.fact(
        "treasury_holiday_dates",
        statement=(
            "record_dates present in the 2026-11-09..2026-11-13 window and the TGA balances "
            "per date as strings. Veterans Day 2026-11-11 is a Wednesday; whether it is "
            "present is the finding"
        ),
        fixture=holiday.fixture,
        record_dates=dates,
        veterans_day_2026_11_11_present="2026-11-11" in dates,
        tga_by_date=per_date,
    )
    bad = rec.fetch("fail_bad_field", f"{TREASURY_BASE}?fields=no_such_field&format=json", "json")
    rec.fact(
        "treasury_fail_bad_field",
        statement="Failure shape for a request naming a field that does not exist",
        fixture=bad.fixture,
        status=bad.status,
        content_type=bad.headers.get("content-type"),
        body_start=_body_start(bad),
    )
    print(f"treasury: first={earliest} holiday_dates={dates} bad_field_status={bad.status}")


def _nyfed_ops(doc: dict) -> list[dict]:
    repo = (doc or {}).get("repo") or {}
    return repo.get("operations", []) or []


def _markets_nyfed() -> None:
    with recorder.Recorder("nyfed") as rec:
        last2 = rec.fetch("rrp_last2", f"{NYFED_BASE}reverserepo/all/results/last/2.json", "json", parity=True)
        ops = _nyfed_ops(_json_text(last2))
        if ops:
            top = ops[0]
            rec.fact(
                "nyfed_rrp_latest",
                statement=(
                    "Newest reverse repo operation: operation date, total amount accepted "
                    "(exact text of the JSON number) and term"
                ),
                fixture=last2.fixture,
                value_as_published=top["totalAmtAccepted"],
                operation_date=top["operationDate"],
                term=top.get("term"),
                operation_id=top.get("operationId"),
                operations_returned=len(ops),
            )
        rec.fact(
            "nyfed_rrp_unit",
            statement=(
                "totalAmtAccepted is published as a whole number of US dollars (not millions "
                "or billions); FRED RRPONTSYD is in billions, so a fallback needs a 1e9 divisor"
            ),
            fixture=last2.fixture,
            value_as_published="totalAmtAccepted",
            unit_as_published="dollars",
        )
        window = rec.fetch(
            "rrp_search_window",
            f"{NYFED_BASE}reverserepo/propositions/search.json?startDate=2026-11-09&endDate=2026-11-13",
            "json",
        )
        wops = _nyfed_ops(_json_text(window))
        per_date = {o["operationDate"]: o["totalAmtAccepted"] for o in wops}
        rec.fact(
            "nyfed_rrp_window",
            statement=(
                "Operation dates and amounts as strings for 2026-11-09..2026-11-13; "
                "whether Wednesday 2026-11-11 (Veterans Day) has an operation is the finding"
            ),
            fixture=window.fixture,
            operation_dates=sorted(per_date),
            amounts_by_date=dict(sorted(per_date.items())),
            veterans_day_2026_11_11_has_operation="2026-11-11" in per_date,
            status=window.status,
        )
        early = rec.fetch(
            "rrp_early",
            f"{NYFED_BASE}reverserepo/propositions/search.json?startDate=2003-02-01&endDate=2003-02-28",
            "json",
        )
        eops = _nyfed_ops(_json_text(early))
        rec.fact(
            "nyfed_rrp_history_start",
            statement=(
                "What the API returns for February 2003 (FRED RRPONTSYD starts 2003-02-07). "
                "An empty list means the API history starts later than FRED's"
            ),
            fixture=early.fixture,
            status=early.status,
            operations_returned=len(eops),
            first_dates=sorted(o["operationDate"] for o in eops)[:5],
            body_start=_body_start(early, 160),
        )
        badd = rec.fetch(
            "fail_bad_date",
            f"{NYFED_BASE}reverserepo/propositions/search.json?startDate=2026-13-01&endDate=2026-13-02",
            "json",
        )
        rec.fact(
            "nyfed_fail_bad_date",
            statement="Failure shape for an impossible calendar date (month 13)",
            fixture=badd.fixture,
            status=badd.status,
            content_type=badd.headers.get("content-type"),
            body_start=_body_start(badd),
        )
        print(
            f"nyfed: latest={ops[0]['operationDate'] if ops else None} "
            f"window_dates={sorted(per_date)} early_ops={len(eops)} bad_date={badd.status}"
        )


def _dbnomics_last(doc: dict) -> tuple[str | None, str | None]:
    docs = ((doc or {}).get("series") or {}).get("docs") or []
    if not docs:
        return None, None
    periods, values = docs[0].get("period", []), docs[0].get("value", [])
    for period, value in zip(reversed(periods), reversed(values)):
        if value not in ("NA", None):
            return period, value
    return None, None


def _candidate_fact(rec, country: str, fetched) -> list[tuple[str, str]]:
    doc = _json_text(fetched) or {}
    results = ((doc.get("results") or {}).get("docs")) or []
    listed = [
        {
            "provider_code": r.get("provider_code"),
            "dataset_code": r.get("code"),
            "name": r.get("name"),
        }
        for r in results
    ]
    rec.fact(
        f"dbnomics_candidates_{country}",
        statement=(
            f"DBnomics search results ({country.replace('_', ' ')}) for the Asian M2 inputs: candidates for the "
            "owner to consider, never substituted for the primary series"
        ),
        fixture=fetched.fixture,
        status=fetched.status,
        candidates=listed,
        candidates_only=True,
    )
    return [(c["provider_code"], c["dataset_code"]) for c in listed if c["provider_code"]]


def _markets_dbnomics() -> None:
    with recorder.Recorder("dbnomics") as rec:
        mirror = rec.fetch(
            "ecb_m2_mirror",
            f"{DBNOMICS_BASE}series/ECB/BSI/M.U2.N.V.M20.X.1.U2.2300.Z01.E?observations=1&format=json",
            "json",
            parity=True,
        )
        doc = _json_text(mirror)
        period, value = _dbnomics_last(doc)
        rec.fact(
            "dbnomics_ea_m2_latest",
            statement="Last non-NA period and value of the euro area M2 series on the DBnomics ECB mirror, as printed",
            fixture=mirror.fixture,
            value_as_published=value,
            period=period,
            status=mirror.status,
        )
        provider = (doc or {}).get("provider") or {}
        rec.fact(
            "dbnomics_provider_terms",
            statement="Terms of use URL and index time the mirror shows for the ECB provider block",
            fixture=mirror.fixture,
            # the JSON text escapes every slash, so the byte-for-byte form has backslashes
            value_as_published=(provider.get("terms_of_use") or "").replace("/", "\\/") or None,
            terms_of_use=provider.get("terms_of_use"),
            indexed_at=provider.get("indexed_at"),
        )
        unknown = rec.fetch(
            "fail_unknown_series",
            f"{DBNOMICS_BASE}series/ECB/BSI/NOPE?observations=1&format=json",
            "json",
        )
        rec.fact(
            "dbnomics_fail_unknown_series",
            statement="Failure shape for a series code that does not exist",
            fixture=unknown.fixture,
            status=unknown.status,
            content_type=unknown.headers.get("content-type"),
            body_start=_body_start(unknown),
        )
        japan = rec.fetch("search_japan_m2", f"{DBNOMICS_BASE}search?q=Japan%20M2%20money%20stock&limit=5", "json")
        china = rec.fetch("search_china_m2", f"{DBNOMICS_BASE}search?q=China%20M2%20money%20supply&limit=5", "json")
        # One extra Japan query worded the way BOJ names the series: the plan's first query
        # returned no Japanese provider at all, and an empty candidate list tells the owner little.
        japan_boj = rec.fetch(
            "search_japan_m2_boj", f"{DBNOMICS_BASE}search?q=Bank%20of%20Japan%20money%20stock&limit=5", "json"
        )
        _candidate_fact(rec, "japan_boj_query", japan_boj)
        # The follow-up list page is fetched for the central banks and the IMF named in the plan,
        # and for NBS (China's statistics bureau), which is what the China search returned.
        for country, fetched in (("japan", japan), ("china", china)):
            pairs = _candidate_fact(rec, country, fetched)
            seen = set()
            for provider_code, dataset_code in pairs:
                if provider_code.upper() not in {"BOJ", "PBOC", "IMF", "NBS"} or provider_code in seen:
                    continue
                seen.add(provider_code)
                cand = rec.fetch(
                    f"cand_{country}_{provider_code.lower()}",
                    f"{DBNOMICS_BASE}series/{provider_code}/{dataset_code}?limit=5&observations=0&format=json",
                    "json",
                )
                cdoc = _json_text(cand) or {}
                sdocs = (cdoc.get("series") or {}).get("docs") or []
                rec.fact(
                    f"dbnomics_candidate_series_{country}_{provider_code.lower()}",
                    statement=(
                        f"First series listed in {provider_code}/{dataset_code} on DBnomics: "
                        "candidate series for the owner, not a substitute"
                    ),
                    fixture=cand.fixture,
                    status=cand.status,
                    candidate_series=[
                        {
                            "series_code": d.get("series_code"),
                            "series_name": d.get("series_name"),
                            "dataset_code": dataset_code,
                            "frequency": (d.get("dimensions") or {}).get("FREQ")
                            or (d.get("dimensions") or {}).get("freq"),
                        }
                        for d in sdocs
                    ],
                    candidates_only=True,
                )
        print(f"dbnomics: ea_m2_last=({period}, {value}) unknown_status={unknown.status}")


def part_markets() -> int:
    with recorder.Recorder("treasury") as rec:
        _markets_treasury(rec)
    _markets_nyfed()
    _markets_dbnomics()
    print("MARKETS RECORDED")
    return 0


# ---------------------------------------------------------------------------
# fed: Federal Reserve release pages and the Data Download Program
# ---------------------------------------------------------------------------


def _clean(text: str) -> str:
    return re.sub(r"\s+", " ", text.replace("\xa0", " ")).strip()


class TableParser(HTMLParser):
    """Collects every table as rows of cell text, with the text blocks that precede it.

    ``<br>`` is treated as a space so a two-line heading such as
    ``Wednesday<br>Nov 11, 2026`` reads as one string.
    """

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.tables: list[dict] = []
        self._open: list[dict] = []
        self._cell: list[str] | None = None
        self._row: list[str] | None = None
        self._block: list[str] = []
        self.recent: list[str] = []

    def handle_starttag(self, tag, attrs):
        if tag == "table":
            self._flush_block()
            self._open.append({"rows": [], "before": list(self.recent[-3:])})
        elif tag == "tr" and self._open:
            self._row = []
        elif tag in ("td", "th") and self._open:
            self._cell = []
        elif tag == "br":
            self.handle_data(" ")
        elif tag in ("p", "div", "h1", "h2", "h3", "span") and not self._open:
            if tag != "span":
                self._flush_block()

    def handle_endtag(self, tag):
        if tag in ("td", "th") and self._open and self._cell is not None and self._row is not None:
            self._row.append(_clean("".join(self._cell)))
            self._cell = None
        elif tag == "tr" and self._open and self._row is not None:
            self._open[-1]["rows"].append(self._row)
            self._row = None
        elif tag == "table" and self._open:
            self.tables.append(self._open.pop())
        elif tag in ("p", "div", "h1", "h2", "h3") and not self._open:
            self._flush_block()

    def handle_data(self, data):
        if self._cell is not None:
            self._cell.append(data)
        elif not self._open:
            self._block.append(data)

    def _flush_block(self):
        text = _clean("".join(self._block))
        self._block = []
        if text:
            self.recent.append(text)


def _tables(fetched) -> list[dict]:
    parser = TableParser()
    parser.feed(fetched.body.decode("utf-8", errors="replace"))
    parser.close()
    return parser.tables


def _text_after(fetched, label: str) -> str | None:
    """The first text after ``label`` (for example ``Release Date:``), whitespace-normalised."""
    text = _clean(re.sub(r"<[^>]+>", " ", fetched.body.decode("utf-8", errors="replace")))
    match = re.search(re.escape(label) + r"\s*([A-Z][a-z]+\.? \d{1,2}, \d{4})", text)
    return match.group(1) if match else None


def _ddp_notice(fetched) -> dict:
    """The Data Download Program notice text, with every date it states."""
    text = _clean(re.sub(r"<[^>]+>", " ", fetched.body.decode("utf-8", errors="replace")))
    start = text.find("During the week of")
    notice = text[start : text.find("partnership", start) + len("partnership")] if start >= 0 else ""
    dates = re.findall(
        r"(?:week of )?(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.? \d{1,2}(?:, \d{4})?|\b20\d\d-\d\d-\d\d\b",
        notice,
    )
    return {"notice": notice, "dates": dates}


def _fed_h41(rec) -> None:
    page = rec.fetch("h41_current", f"{FED_BASE}releases/h41/current/h41.htm", "htm", parity=True)
    release_date = _text_after(page, "Release Date:")
    for table in _tables(page):
        row = next((r for r in table["rows"] if r and r[0] == "Total assets"), None)
        if row and len(row) >= 3 and "Wednesday" in table["rows"][0][2]:
            heading = table["rows"][0][2]
            rec.fact(
                "fed_h41_total_assets",
                statement=(
                    "H.4.1 table 5 (Consolidated Statement of Condition of All Federal Reserve "
                    "Banks), row Total assets, Wednesday level column, as printed; units line as printed"
                ),
                fixture=page.fixture,
                value_as_published=row[2],
                column_heading=heading,
                eliminations_column_as_published=row[1],
                unit_line_as_published=next((b for b in table["before"] if "of dollars" in b), None),
                table_title_as_published=next((b for b in table["before"] if "Consolidated Statement" in b), None),
                release_date=release_date,
            )
            print(f"fed_h41_total_assets: {heading} = {row[2]} ({release_date})")
            break
    else:
        print("fed_h41_total_assets: row not found")
    notice = _ddp_notice(page)
    rec.fact(
        "fed_ddp_notice",
        statement=(
            "Data Download Program notice printed on the H.4.1 page. It states a week in which "
            "Build Your Package is removed and an eventual retirement without a date"
        ),
        fixture=page.fixture,
        value_as_published="eventual retirement of the DDP" if "eventual retirement of the DDP" in page.body.decode("utf-8", errors="replace") else None,
        notice_text=notice["notice"],
        dates_stated=notice["dates"],
        states_retirement_date=False,
    )


def _fed_h6(rec) -> None:
    page = rec.fetch("h6_current_default", f"{FED_BASE}releases/h6/current/default.htm", "htm")
    release_date = _text_after(page, "Release Date:")
    rec.fact(
        "fed_h6_release_date",
        statement="Release Date line of the H.6 current release page",
        fixture=page.fixture,
        value_as_published=release_date,
        release_date=release_date,
    )
    for table in _tables(page):
        rows = table["rows"]
        if len(rows) < 5 or rows[0][:1] != ["Date"] or "Not seasonally adjusted" not in rows[0]:
            continue
        data = [r for r in rows[3:] if len(r) >= 8 and re.match(r"[A-Z][a-z]+\.? \d{4}$", r[0])]
        if not data:
            continue
        latest = data[-1]
        rec.fact(
            "fed_h6_m2_nsa_latest",
            statement=(
                "H.6 table 1 (Money Stock Measures), latest month, M2 under 'Not seasonally "
                "adjusted' (the second M2 column), as printed"
            ),
            fixture=page.fixture,
            value_as_published=latest[7],
            month_as_published=latest[0],
            seasonally_adjusted_m2_as_published=latest[2],
            unit_line_as_published="Money Stock Measures. Billions of dollars unless otherwise noted.",
            months_in_table=len(data),
            first_month_in_table=data[0][0],
            release_date=release_date,
        )
        print(f"fed_h6_m2_nsa_latest: {latest[0]} = {latest[7]} ({release_date})")
        break
    else:
        print("fed_h6_m2_nsa_latest: table not found")
    stale = rec.fetch("h6_current_stale", f"{FED_BASE}releases/h6/current/h6.htm", "htm")
    stale_date = _text_after(stale, "Release Date:")
    stale_text = _clean(re.sub(r"<[^>]+>", " ", stale.body.decode("utf-8", errors="replace")))
    years = sorted(set(re.findall(r"\b(20\d\d)\b", stale_text)))
    rec.fact(
        "fed_h6_stale_page",
        statement=(
            "The h6.htm page under /current/ (RESEARCH finding 10 saw a 2013 page there): "
            "release date line and the years that occur in its text"
        ),
        fixture=stale.fixture,
        status=stale.status,
        release_date_as_published=stale_date,
        years_in_text=years,
        newest_year_in_text=years[-1] if years else None,
    )
    print(f"h6 stale page: status={stale.status} release_date={stale_date} newest_year={years[-1] if years else None}")


H10_CURRENCIES = (
    ("EUR", "EMU MEMBERS"),
    ("JPY", "JAPAN"),
    ("GBP", "UNITED KINGDOM"),
    ("CAD", "CANADA"),
    ("SEK", "SWEDEN"),
    ("CHF", "SWITZERLAND"),
    ("CNY", "CHINA, P.R."),
)


def _fed_h10(rec) -> None:
    page = rec.fetch("h10_current", f"{FED_BASE}releases/h10/current/", "htm")
    release_date = _text_after(page, "Release Date:")
    tables = _tables(page)
    rates: dict[str, dict] = {}
    columns: list[str] = []
    if tables:
        rows = tables[0]["rows"]
        columns = rows[0][2:]
        for code, country in H10_CURRENCIES:
            row = next((r for r in rows[1:] if r[0].lstrip("*") == country), None)
            if row:
                rates[code] = {
                    "column_label_as_published": f"{row[0]} / {row[1]}",
                    "asterisk_as_published": row[0].startswith("*"),
                    "latest_as_published": row[-1],
                    "values_as_published": dict(zip(columns, row[2:])),
                }
    rec.fact(
        "fed_h10_release",
        statement=(
            "H.10 weekly page: release date, the week's date columns, and for the seven FX inputs "
            "the row label, whether it carries the asterisk (US dollars per unit instead of "
            "units per US dollar) and the latest value as printed; ND marks a day without a rate"
        ),
        fixture=page.fixture,
        value_as_published=release_date,
        release_date=release_date,
        quote_convention_line_as_published="(Rates in currency units per U.S. dollar except as noted by an asterisk)",
        date_columns=columns,
        currencies=rates,
    )
    print(f"fed_h10_release: {release_date} columns={columns} currencies={ {k: v['latest_as_published'] for k, v in rates.items()} }")


def _first_output_link(choose) -> str | None:
    """The first Output.aspx link that offers a CSV or zip package."""
    html = choose.body.decode("utf-8", errors="replace")
    for href in re.findall(r'href="([^"]*Output\.aspx[^"]*)"', html, flags=re.I):
        href = href.replace("&amp;", "&")
        if re.search(r"filetype=(csv|zip)", href, flags=re.I):
            return href
    return None


_MONTHS = {m: i for i, m in enumerate(
    ("jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"), 1)}


def _series_header_before(xml: str, position: int) -> dict:
    """Attributes of the ``<kf:Series ...>`` element that encloses ``position``."""
    start = xml.rfind("<kf:Series ", 0, position)
    end = xml.find(">", start)
    return dict(re.findall(r'([A-Za-z_]+)="([^"]*)"', xml[start:end])) if start >= 0 else {}


def _ddp_expected(rel: str, evidence: dict) -> list[dict]:
    """What each package should hold, taken from the values already read on the release page."""
    out = []
    if rel == "H6":
        fact = evidence.get(("fed", "fact", "fed_h6_m2_nsa_latest"), {})
        month = (fact.get("month_as_published") or "")[:3].lower()
        year = (fact.get("month_as_published") or "")[-4:]
        if month in _MONTHS and fact.get("value_as_published"):
            out.append(
                {
                    "label": "M2 not seasonally adjusted",
                    "value": fact["value_as_published"].replace(",", ""),
                    "period_prefix": f"{year}-{_MONTHS[month]:02d}-",
                    "attributes": {"ADJUSTED": "NSA"},
                }
            )
    if rel == "H10":
        fact = evidence.get(("fed", "fact", "fed_h10_release"), {})
        columns = fact.get("date_columns") or []
        year = (fact.get("release_date") or "")[-4:]
        last = re.match(r"([A-Za-z]{3})[a-z.]* (\d{1,2})$", columns[-1]) if columns else None
        if last and last.group(1).lower() in _MONTHS and year.isdigit():
            period = f"{year}-{_MONTHS[last.group(1).lower()]:02d}-{int(last.group(2)):02d}"
            for code, info in (fact.get("currencies") or {}).items():
                latest = info.get("latest_as_published")
                if latest:
                    out.append(
                        {
                            "label": f"{code} rate on {period}",
                            "value": latest,
                            "period_prefix": period,
                            "attributes": {"CURRENCY": code},
                        }
                    )
    return out


def _check_package(rel: str, body: bytes, evidence: dict) -> dict:
    """Open a DDP zip in memory (never extracted to disk) and look for the expected series."""
    import io
    import zipfile

    result: dict = {"zip_members": [], "expected": [], "source_text": None}
    if body[:2] != b"PK":
        return result
    with zipfile.ZipFile(io.BytesIO(body)) as archive:
        names = archive.namelist()
        result["zip_members"] = names
        data_name = next((n for n in names if n.lower().endswith("_data.xml")), None)
        xml = archive.read(data_name).decode("utf-8", errors="replace") if data_name else ""
    source = re.search(r"<message:Source>(.*?)</message:Source>", xml, flags=re.S)
    result["source_text"] = _clean(source.group(1)) if source else None
    for want in _ddp_expected(rel, evidence):
        pattern = re.compile(
            r'OBS_VALUE="' + re.escape(want["value"]) + r'" TIME_PERIOD="(?P<tp>'
            + (re.escape(want["period_prefix"]) if want["period_prefix"] else "")
            + r'[^"]*)"'
        )
        found = None
        for match in pattern.finditer(xml):
            header = _series_header_before(xml, match.start())
            if all(header.get(k) == v for k, v in want["attributes"].items()):
                found = {k: header.get(k) for k in ("SERIES_NAME", "ADJUSTED", "CURRENCY", "UNIT", "UNIT_MULT", "FREQ")}
                found["time_period"] = match.group("tp")
                break
        result["expected"].append(
            {"label": want["label"], "value": want["value"], "found": bool(found), "series": found}
        )
    return result


def _reuse_or_fetch(rec, evidence: dict, name: str, url: str, ext: str):
    """One request per DDP package: a recorded package that is still on disk is read, not fetched again."""
    import types

    prior = evidence.get(("fed", "call", name))
    if prior and prior.get("fixture") and Path(prior["fixture"]).is_file() and Path(prior["sidecar"]).is_file():
        meta = json.loads(Path(prior["sidecar"]).read_text(encoding="utf-8"))
        body = Path(prior["fixture"]).read_bytes()
        return types.SimpleNamespace(
            status=meta["status"], body=body, headers=meta["headers"], fixture=prior["fixture"]
        )
    return rec.fetch(name, url, ext)


def _fed_ddp(rec, notice_dates: list[str]) -> None:
    evidence = recorder.load_evidence("fed")
    for rel in ("H41", "H6", "H10"):
        choose = rec.fetch(
            f"ddp_choose_{rel.lower()}", f"{FED_BASE}datadownload/Choose.aspx?rel={rel}", "htm"
        )
        html = choose.body.decode("utf-8", errors="replace")
        sentence = re.search(r"[^.<>]*\b2027\b[^.<]*", html)
        retirement = sentence.group(0).strip() if sentence else None
        link = _first_output_link(choose)
        fields: dict = {
            "choose_status": choose.status,
            "output_link_found": link,
            "retirement_sentence_on_choose_page": retirement,
            "retirement_dates_on_choose_page": re.findall(r"[A-Z][a-z]+ \d{1,2}, 20\d\d", retirement or ""),
            "notice_dates_from_h41_page": notice_dates,
        }
        status_text = "no Output.aspx link offering CSV or zip was found on the Choose page"
        if link:
            url = link if link.startswith("http") else f"{FED_BASE}datadownload/{link.lstrip('/')}"
            kind = re.search(r"filetype=(csv|zip)", link, flags=re.I).group(1).lower()
            try:
                if ("fed", "not_run", f"ddp_output_{rel.lower()}") in evidence:
                    # one Output.aspx request per release (T-1-18): a re-run never repeats a
                    # request that already hit the size cap
                    raise recorder.ResponseTooLarge("already recorded as too large")
                out = _reuse_or_fetch(rec, evidence, f"ddp_output_{rel.lower()}", url, kind)
            except recorder.ResponseTooLarge:
                fields.update(outcome="ResponseTooLarge", note="larger than the 5 MB cap; nothing stored")
                status_text = "the package is larger than the 5 MB cap and was not stored"
            else:
                ctype = (out.headers.get("content-type") or "").lower()
                checked = _check_package(rel, out.body, evidence)
                fields.update(
                    outcome="stored",
                    output_status=out.status,
                    content_type=ctype,
                    bytes=len(out.body),
                    output_fixture=out.fixture,
                    package_format="SDMX-ML inside a zip" if checked["zip_members"] else "not a zip",
                    **checked,
                )
                found = [e["label"] for e in checked["expected"] if e["found"]]
                missing = [e["label"] for e in checked["expected"] if not e["found"]]
                status_text = (
                    f"Output.aspx answered {out.status} {ctype} {len(out.body)} bytes; "
                    f"series matched by value: {found}; not matched: {missing}"
                )
        rec.fact(
            f"fed_ddp_status_{rel.lower()}",
            statement=f"DDP route for {rel}: {status_text}",
            fixture=choose.fixture,
            value_as_published=retirement,
            **fields,
        )
        print(f"fed_ddp_status_{rel.lower()}: {status_text}")
        print(f"   retirement text on the Choose page: {retirement}")


def part_fed() -> int:
    with recorder.Recorder("fed") as rec:
        _fed_h41(rec)
        _fed_h6(rec)
        _fed_h10(rec)
        notice = recorder.load_evidence("fed").get(("fed", "fact", "fed_ddp_notice"), {})
        _fed_ddp(rec, notice.get("dates_stated", []))
    print("FED RECORDED")
    return 0


# ---------------------------------------------------------------------------
# pypi: current versions for the platform item (metadata only; nothing is installed)
# ---------------------------------------------------------------------------


def part_pypi() -> int:
    with recorder.Recorder("pypi") as rec:
        for package in ("mcp", "httpx", "httpx2"):
            fetched = rec.fetch(f"{package}_json", f"{PYPI_BASE}{package}/json", "json")
            doc = _json(fetched) or {}
            info = doc.get("info") or {}
            version = info.get("version")
            files = (doc.get("releases") or {}).get(version) or doc.get("urls") or []
            uploaded = min((f.get("upload_time_iso_8601") for f in files if f.get("upload_time_iso_8601")), default=None)
            urls = info.get("project_urls") or {}
            lowered = {k.lower(): u for k, u in urls.items()}
            repo = next(
                (lowered[k] for k in ("source", "repository", "source code", "homepage") if k in lowered),
                None,
            )
            rec.fact(
                f"pypi_{package}_latest",
                statement=f"Latest release of {package} on PyPI as the JSON API reports it (metadata only, not installed)",
                fixture=fetched.fixture,
                value_as_published=version,
                version=version,
                uploaded_iso_8601=uploaded,
                requires_python=info.get("requires_python"),
                source_repository_url=repo,
                project_urls=urls,
                status=fetched.status,
            )
            print(f"pypi_{package}_latest: {version} uploaded {uploaded} requires_python {info.get('requires_python')} repo {repo}")
    print("PYPI RECORDED")
    return 0


# ---------------------------------------------------------------------------
# ice: ONE request for the dollar index rulebook, then read it offline
# ---------------------------------------------------------------------------

ICE_FIXTURE = Path("tests/fixtures/ice/rulebook_dollar_index.pdf")

# What was read from the stored PDF (set after reading it; None until then).
# The probe never invents these: they are what pdftotext and the rendered page showed.
ICE_READ: dict | None = {
    # Read on 2026-11-17 from the stored PDF. The constant is part of the formula image on
    # PDF page 2 (printed page label 15-2): pdftotext does not extract it, so it was read from the
    # page rendered with `pdftoppm -f 2 -l 2 -r 150 -png` and viewed. The six weights are both
    # in the pdftotext output and in the rendered image, and the two agree.
    "constant": "50.14348112",
    "weights": {
        "euro": ".576",
        "japanese_yen": ".136",
        "british_pound_sterling": ".119",
        "canadian_dollar": ".091",
        "swedish_krona": ".042",
        "swiss_franc": ".036",
    },
    "quote_convention_as_printed": (
        "all exchange rates expressed in European terms, i.e., units of Foreign Currency per U.S. dollar"
    ),
    "formula_shape_as_rendered": "constant times the product over the six currencies of (Spot Rate i) raised to (currency weight i)",
    "page": 2,
    "page_label_as_printed": "15-2",
    "reading_method": "weights: pdftotext and rendered page image read visually; constant: rendered page image read visually (pdftotext does not extract the formula)",
    "constant_machine_readable": False,
    "verified_from_ice_document": True,
}


def _run(cmd: list[str], cwd: Path) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=60, check=False)


def part_ice(scratch: str | None = None) -> int:
    evidence = recorder.load_evidence("ice")
    with recorder.Recorder("ice", max_attempts=1) as rec:
        if ("ice", "call", "rulebook_dollar_index") in evidence and ICE_FIXTURE.is_file():
            print("ICE: the single request was already made; reading the stored fixture (no request)")
        else:
            # The ICE website terms restrict automated tools: exactly one request, one attempt,
            # no parity repeat. This is the only place www.ice.com is ever contacted.
            fetched = rec.fetch("rulebook_dollar_index", ICE_URL, "pdf")
            print(f"ICE: single request made, status {fetched.status}, {len(fetched.body)} bytes")
        work = Path(scratch) if scratch else Path(tempfile.mkdtemp(prefix="ice_scratch_"))
        work.mkdir(parents=True, exist_ok=True)
        pdf = ICE_FIXTURE.resolve()
        text_path = work / "rulebook.txt"
        done = _run(["pdftotext", "-layout", str(pdf), str(text_path)], work)
        text = text_path.read_text(encoding="utf-8", errors="replace") if text_path.is_file() else ""
        hits = {
            "constant_50.14348112": "50.14348112" in text,
            "weights_percent": [w for w in ("57.6", "13.6", "11.9", "9.1", "4.2", "3.6") if w in text],
            "weights_decimal": [w for w in (".576", ".136", ".119", ".091", ".042", ".036") if w in text],
        }
        print(f"pdftotext rc={done.returncode} chars={len(text)} found={hits}")
        render = f"pdftoppm -f 2 -l 2 -r 150 -png {pdf.name} <scratch>/page"
        _run(["pdftoppm", "-f", "2", "-l", "2", "-r", "150", "-png", str(pdf), str(work / "page")], work)
        print(f"scratch directory: {work}")
        if ICE_READ is None:
            print("ICE_READ is not set yet: read the text and the rendered page, then set it")
            return 0
        rec.fact(
            "synthetic_dollar_index_constants",
            statement=(
                "Constant and six currency weights of the synthetic dollar index as read from the "
                "ICE rulebook PDF stored in this repository; reading method and page recorded. "
                "These are inputs for the methodology file only after the owner confirms them at G1"
            ),
            fixture=ICE_FIXTURE.as_posix(),
            render_command=render,
            pdftotext_found=hits,
            **ICE_READ,
        )
        print("synthetic_dollar_index_constants recorded")
    return 0


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

PARTS = {
    "tracer": part_tracer,
    "markets": part_markets,
    "fed": part_fed,
    "ice": part_ice,
    "pypi": part_pypi,
}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--part", choices=(*PARTS, "all"), default="all")
    parser.add_argument("--scratch", help="empty scratch directory for pdftotext/pdftoppm output (ice part)")
    args = parser.parse_args(argv)
    names = list(PARTS) if args.part == "all" else [args.part]
    status = 0
    for name in names:
        try:
            status = (PARTS[name](args.scratch) if name == "ice" else PARTS[name]()) or status
        except recorder.HostDenied as exc:
            print(f"HOST DENIED: {exc.host} (part {name}); stop and report, do not route around")
            return 3
    return status


if __name__ == "__main__":
    sys.exit(main())
