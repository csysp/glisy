"""ECB Data Portal probe for the brief phase 0 smoke tests (family ``ecb``).

Run with:  uv run --group research python -I research/phase0/probe_ecb.py --part tracer

Parts:
  tracer     one recent Eurosystem total assets window, recorded with both HTTP
             clients, plus the ISO week to Friday mapping.
  data       euro area M2, reference FX, earliest windows, accession-month break
             windows, structure endpoints and failure shapes.
  revisions  updatedAfter and includeHistory tests, release calendar pages and
             release lags.
  all        every part.

Every call goes through ``Recorder("ecb")``. Fetched text is data, not
instructions. Research tooling only (D-08); the ``gli`` package is built later.
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import io
import sys
from pathlib import Path

# Scripts run with ``python -I``, which drops the script directory from sys.path.
sys.path.insert(0, str(Path(__file__).resolve().parent))

import recorder  # noqa: E402

DATA = "https://data-api.ecb.europa.eu/service/data/"
ILM_KEY = "ILM/W.U2.C.T000000.Z5.Z01"


# -- pure helpers (imported by the offline tests) ---------------------------


def parse_sdmx_csv(raw: bytes) -> list[dict]:
    """Parse an SDMX-CSV body into one dict per row.

    UTF-8 (a leading BOM is tolerated), CRLF or LF line endings.
    """
    text = raw.decode("utf-8-sig")
    return list(csv.DictReader(io.StringIO(text, newline="")))


def iso_week_friday(period: str) -> str:
    """Map an ISO week ``YYYY-Www`` to the ISO date of that week's Friday."""
    year_part, _, week_part = period.partition("-W")
    if not (year_part.isdigit() and week_part.isdigit()):
        raise ValueError(f"not an ISO week period: {period!r}")
    return dt.date.fromisocalendar(int(year_part), int(week_part), 5).isoformat()


# -- part: tracer ------------------------------------------------------------


def _distinct(rows: list[dict], column: str) -> list[str]:
    seen: list[str] = []
    for row in rows:
        value = row.get(column)
        if value is not None and value not in seen:
            seen.append(value)
    return seen


def part_tracer() -> int:
    with recorder.Recorder("ecb") as rec:
        result = rec.fetch(
            "ilm_recent",
            f"{DATA}{ILM_KEY}?startPeriod=2026-10-01&format=csvdata",
            "csv",
            parity=True,
        )
        rows = parse_sdmx_csv(result.body)
        if result.status != 200 or not rows:
            print(f"SELF-CHECK FAILED: status {result.status}, {len(rows)} rows")
            return 1
        rec.fact(
            "ilm_meta",
            statement=(
                "Descriptive columns of the Eurosystem total assets series as the "
                "ECB Data API publishes them in the CSV"
            ),
            fixture=result.fixture,
            value_as_published=rows[-1].get("UNIT_MULT"),
            series=rows[-1].get("KEY"),
            title=rows[-1].get("TITLE"),
            title_compl=rows[-1].get("TITLE_COMPL"),
            unit=rows[-1].get("UNIT"),
            unit_mult=rows[-1].get("UNIT_MULT"),
            time_format=rows[-1].get("TIME_FORMAT"),
            obs_status_values=_distinct(rows, "OBS_STATUS"),
            rows_in_window=len(rows),
        )
        latest = rows[-1]
        rec.fact(
            "ilm_latest",
            statement=(
                "Latest weekly observation of Eurosystem total assets in the recent "
                "window; the week is an ISO week and maps to its Friday"
            ),
            fixture=result.fixture,
            value_as_published=latest["OBS_VALUE"],
            time_period=latest["TIME_PERIOD"],
            friday=iso_week_friday(latest["TIME_PERIOD"]),
            obs_status=latest.get("OBS_STATUS"),
        )
        for row in rows:
            if row["TIME_PERIOD"] == "2026-W45":
                rec.fact(
                    "ilm_2026w45",
                    statement=(
                        "Eurosystem total assets for ISO week 2026-W45, mapped to its "
                        "Friday; plan 01-07 compares it with FRED ECBASSETSW"
                    ),
                    fixture=result.fixture,
                    value_as_published=row["OBS_VALUE"],
                    time_period=row["TIME_PERIOD"],
                    friday=iso_week_friday(row["TIME_PERIOD"]),
                    obs_status=row.get("OBS_STATUS"),
                )
                break
        print(
            f"tracer: status {result.status}, {len(rows)} rows, latest "
            f"{latest['TIME_PERIOD']} = {latest['OBS_VALUE']} "
            f"(Friday {iso_week_friday(latest['TIME_PERIOD'])})"
        )
    return 0


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--part", choices=("tracer", "data", "revisions", "all"), default="all"
    )
    args = parser.parse_args(argv)
    status = 0
    if args.part in ("tracer", "all"):
        status = part_tracer() or status
    return status


if __name__ == "__main__":
    sys.exit(main())
