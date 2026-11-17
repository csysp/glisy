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
# CLI
# ---------------------------------------------------------------------------

PARTS = {
    "tracer": part_tracer,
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
