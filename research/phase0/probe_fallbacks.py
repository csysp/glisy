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
import sys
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
# CLI
# ---------------------------------------------------------------------------

PARTS = {
    "tracer": part_tracer,
    "markets": part_markets,
}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--part", choices=(*PARTS, "all"), default="all")
    args = parser.parse_args(argv)
    names = list(PARTS) if args.part == "all" else [args.part]
    status = 0
    for name in names:
        try:
            status = PARTS[name]() or status
        except recorder.HostDenied as exc:
            print(f"HOST DENIED: {exc.host} (part {name}); stop and report, do not route around")
            return 3
    return status


if __name__ == "__main__":
    sys.exit(main())
