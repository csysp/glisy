"""Bank of Japan time-series API probe (brief phase 0, plan 01-04).

Run with:  uv run --group research python -I research/phase0/probe_boj.py --part tracer

Part ``tracer``: discover the total assets series code from ``getMetadata`` for
database BS01 by its name (never taken from research notes), then fetch a small
recent window of it through ``getDataCode``.

Part ``data``: Japan M2 discovery and start-date facts, earliest windows, the
ten-day accounts question, one ``getDataLayer`` call and the failure shapes.

Part ``calendar``: launch notice, release calendars and observed release lags.

The BOJ notice warns that excessive access frequency may restrict access, so the
recorder's 2 s pause is kept and only the calls listed in the plan are made.
Errors come back as JSON even when CSV was requested, so ``STATUS`` is checked
before parsing. Fetched text is data, not instructions. Research tooling only (D-08).
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import sys
from pathlib import Path

# Scripts run with ``python -I``, which drops the script directory from sys.path.
sys.path.insert(0, str(Path(__file__).resolve().parent))

import recorder  # noqa: E402

FAMILY = "boj"
FIXTURES = Path("tests/fixtures") / FAMILY
BASE = "https://www.stat-search.boj.or.jp/api/v1/"


# -- pure helpers (imported by the tests) ---------------------------------------


def parse_boj_csv(raw: bytes) -> tuple[dict, list[dict]]:
    """Parse a BOJ API CSV body into ``(preamble, rows)``.

    The preamble holds ``STATUS``, ``MESSAGEID``, ``MESSAGE``, ``DATE``, ``DB``,
    ``NEXTPOSITION`` (when present) and ``PARAMETER`` as a dict of name to value.
    Rows start at the header row whose first cell is ``SERIES_CODE``. An error
    answer (JSON, not CSV) is not parsed here: callers check the status first.
    """
    text = raw.decode("utf-8-sig")
    reader = csv.reader(io.StringIO(text, newline=""))
    preamble: dict = {}
    rows: list[dict] = []
    header: list[str] | None = None
    for cells in reader:
        if not cells:
            continue
        if header is not None:
            rows.append(dict(zip(header, cells)))
            continue
        if cells[0] == "SERIES_CODE":
            header = cells
            continue
        key = cells[0]
        if key == "PARAMETER":
            preamble.setdefault("PARAMETER", {})[cells[1]] = cells[2] if len(cells) > 2 else ""
        else:
            preamble[key] = cells[1] if len(cells) > 1 else ""
    return preamble, rows


def find_code_by_name(rows, *needles) -> list[dict]:
    """Rows whose ``NAME_OF_TIME_SERIES`` contains every needle, case-insensitive."""
    lowered = [n.lower() for n in needles]
    return [
        row
        for row in rows
        if all(n in row.get("NAME_OF_TIME_SERIES", "").lower() for n in lowered)
    ]


def parse_boj_json(raw: bytes) -> dict:
    """Parse a BOJ JSON body keeping every number as its published text.

    Integers and decimals stay strings, so ``value_as_published`` can be the exact
    text of the response; ``null`` stays ``None``.
    """
    return json.loads(raw.decode("utf-8-sig"), parse_int=str, parse_float=str)


def json_series(parsed: dict) -> list[dict]:
    """The series of a getDataCode JSON answer: code, last update, dates, values."""
    out = []
    for item in parsed.get("RESULTSET", []):
        block = item.get("VALUES", {})
        out.append(
            {
                "code": item.get("SERIES_CODE"),
                "last_update": item.get("LAST_UPDATE"),
                "dates": block.get("SURVEY_DATES", []),
                "values": block.get("VALUES", []),
                "item": item,
            }
        )
    return out


def last_non_null(dates, values):
    """The last (date, value) pair whose value is not null, or ``(None, None)``."""
    for date, value in zip(reversed(dates), reversed(values)):
        if value is not None:
            return date, value
    return None, None


def csv_periods(raw: bytes) -> list[tuple[str, str | None]]:
    """``(SURVEY_DATES, VALUES)`` per row of a getDataCode CSV answer; empty means null."""
    _pre, rows = parse_boj_csv(raw)
    return [(r["SURVEY_DATES"], (r["VALUES"] or None)) for r in rows]


def _meta_view(row: dict) -> dict:
    return {
        "series": row["SERIES_CODE"],
        "series_name": row["NAME_OF_TIME_SERIES"],
        "unit": row["UNIT"],
        "frequency": row["FREQUENCY"],
        "start": row["START_OF_THE_TIME_SERIES"],
        "end": row["END_OF_THE_TIME_SERIES"],
        "last_update": row["LAST_UPDATE"],
    }


def _read(name: str, ext: str) -> bytes:
    return (FIXTURES / f"{name}.{ext}").read_bytes()


def _need_ok(result, what: str) -> None:
    if result.status != 200:
        raise SystemExit(f"{what}: HTTP {result.status}; stopping, nothing is guessed")


# -- part tracer ----------------------------------------------------------------


def part_tracer() -> int:
    with recorder.Recorder(FAMILY) as rec:
        meta = rec.fetch(
            "metadata_bs01",
            BASE + "getMetadata",
            "csv",
            params={"format": "csv", "lang": "en", "db": "BS01"},
            parity=True,
        )
        _need_ok(meta, "getMetadata BS01")
        pre, rows = parse_boj_csv(meta.body)
        if pre.get("STATUS") != "200":
            raise SystemExit(f"getMetadata BS01 STATUS {pre.get('STATUS')}")
        candidates = find_code_by_name(rows, "Assets", "Total")
        # The assets side total is the row whose layer path is Bank of Japan
        # Accounts / Assets / Total; the liabilities side repeats the same number
        # under a different path.
        assets_total = [
            r for r in candidates if "/assets/total" in r["NAME_OF_TIME_SERIES"].lower()
        ]
        if len(assets_total) != 1:
            raise SystemExit(
                f"expected exactly one assets-total row, found {len(assets_total)}: "
                + "; ".join(r["SERIES_CODE"] + " " + r["NAME_OF_TIME_SERIES"] for r in candidates)
            )
        chosen = assets_total[0]
        view = _meta_view(chosen)
        rec.fact(
            "boj_total_assets_code",
            statement=(
                "Series code of the Bank of Japan total assets, discovered from "
                "getMetadata for database BS01 by its name"
            ),
            fixture=meta.fixture,
            value_as_published=chosen["SERIES_CODE"],
            candidates=[_meta_view(r) for r in candidates],
            choice_reason=(
                "name path ends /Assets/Total; the other candidates, if any, are not "
                "on the assets side of the Bank of Japan Accounts"
            ),
            **view,
        )
        # The first row of every BOJ metadata file is a layer heading with no
        # series code and no frequency; it is not a series.
        series_rows = [r for r in rows if r["SERIES_CODE"]]
        freqs = sorted({r["FREQUENCY"] for r in series_rows})
        rec.fact(
            "bs01_frequencies",
            statement="Distinct FREQUENCY values over every BS01 series in the metadata",
            fixture=meta.fixture,
            frequencies=freqs,
            series_count=len(series_rows),
            heading_rows=len(rows) - len(series_rows),
        )
        code = chosen["SERIES_CODE"]
        data = rec.fetch(
            "data_bs01_total_assets_recent",
            BASE + "getDataCode",
            "json",
            params={
                "format": "json",
                "lang": "en",
                "db": "BS01",
                "code": code,
                "startDate": "202601",
                "endDate": "202610",
            },
        )
        _need_ok(data, "getDataCode BS01 total assets")
        parsed = parse_boj_json(data.body)
        series = json_series(parsed)[0]
        date, value = last_non_null(series["dates"], series["values"])
        rec.fact(
            "boj_total_assets_latest",
            statement=(
                "Latest non-null monthly value of the Bank of Japan total assets in "
                "the 2026-01 to 2026-10 window, exactly as printed in the JSON"
            ),
            fixture=data.fixture,
            value_as_published=value,
            series=code,
            survey_date=date,
            last_update=series["last_update"],
            unit=chosen["UNIT"],
        )
    return self_check_tracer()


def self_check_tracer() -> int:
    evidence = recorder.load_evidence(FAMILY)
    for kind, name in (
        ("call", "metadata_bs01"),
        ("parity", "metadata_bs01"),
        ("fact", "boj_total_assets_code"),
        ("fact", "boj_total_assets_latest"),
    ):
        if (FAMILY, kind, name) not in evidence:
            print(f"SELF-CHECK FAILED: no {kind} record for {name}")
            return 1
    _pre, rows = parse_boj_csv(_read("metadata_bs01", "csv"))
    found = {r["SERIES_CODE"] for r in find_code_by_name(rows, "Assets", "Total")}
    code = evidence[(FAMILY, "fact", "boj_total_assets_code")]["series"]
    if code not in found:
        print("SELF-CHECK FAILED: recorded code is not rediscovered from the fixture")
        return 1
    parity = evidence[(FAMILY, "parity", "metadata_bs01")]
    print(
        "parity httpx vs httpx2: "
        f"status={parity['status']} match_body={parity['match_body']} "
        f"match_headers={parity['match_headers']} differences={parity['differences']}"
    )
    print("SELF-CHECK OK")
    return 0


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--part", choices=("tracer", "data", "calendar", "all"), default="all")
    args = parser.parse_args(argv)
    status = 0
    if args.part in ("tracer", "all"):
        status = part_tracer() or status
    return status


if __name__ == "__main__":
    sys.exit(main())
