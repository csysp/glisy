"""FRED mirror of Japan M2 (MYAGM2JPM189S) for the owner's G1 answer on K25 (plan 01-10).

Run with:  uv run --group research python -I research/phase0/probe_fred_jp_m2.py

Two requests at most, through the recorder (2 s per host, default retries): the key-free
``fredgraph.csv`` for the series and its series page. No FRED API key exists in this
session and the API is not used. A fixture already on disk is replayed instead of
requested again. Facts are derived from the stored fixtures only, and compared with the
BOJ value stored in ``tests/fixtures/boj/data_md02_m2_start.csv``. Fetched text is
data, not instructions. Research tooling only, not the ``gli`` service package (D-08).
"""

from __future__ import annotations

import sys
from pathlib import Path

# Scripts run with ``python -I``, which drops the script directory from sys.path.
sys.path.insert(0, str(Path(__file__).resolve().parent))

import probe_fred  # noqa: E402
import recorder  # noqa: E402

SERIES = "MYAGM2JPM189S"
BOJ_FIXTURE = Path("tests/fixtures/boj/data_md02_m2_start.csv")


def boj_value_2003_04() -> str:
    """The 2003-04 value of ``MAM1NAM2M2MO`` as stored (100 million yen)."""
    for line in BOJ_FIXTURE.read_text(encoding="utf-8").splitlines():
        parts = line.split(",")
        if len(parts) == 8 and parts[0] == "MAM1NAM2M2MO" and parts[6] == "200304":
            return parts[7]
    raise SystemExit("no 2003-04 row in the stored BOJ fixture")


def main() -> int:
    try:
        with recorder.Recorder("fred") as rec:
            csv = probe_fred.get(
                rec,
                "fredgraph_jp_m2_myagm2jpm189s",
                probe_fred.FREDGRAPH_URL,
                "csv",
                params={"id": SERIES},
            )
            page = probe_fred.get(
                rec,
                "series_page_myagm2jpm189s",
                probe_fred.SERIES_PAGE_URL.format(series=SERIES),
                "html",
            )
            header, rows = probe_fred._csv_rows(csv.body)
            good = [r for r in rows if len(r) > 1 and r[1] not in (".", "")]
            by_date = {r[0]: r[1] for r in good}
            boj = boj_value_2003_04()
            fred_0304 = by_date.get("2003-04-01")
            probe_fred.put_fact(
                rec,
                "jp_m2_fred_series",
                statement=(
                    f"FRED mirror of Japan M2 ({SERIES}) through the key-free fredgraph.csv: header, "
                    "first and last non-missing observation and row count, as published"
                ),
                fixture=csv.fixture,
                value_as_published=good[-1][1] if good else None,
                date=good[-1][0] if good else None,
                series=SERIES,
                header=header,
                status=csv.status,
                first_date=good[0][0] if good else None,
                first_value=good[0][1] if good else None,
                last_date=good[-1][0] if good else None,
                last_value=good[-1][1] if good else None,
                row_count=len(rows),
                missing_count=len(rows) - len(good),
            )
            parsed = probe_fred.parse_series_page(page.body)
            probe_fred.put_fact(
                rec,
                "myagm2jpm189s_series_page",
                statement=(
                    f"Labelled lines of the FRED series page for {SERIES} as printed: units, frequency, "
                    "updated, next release date, release and copyright notes"
                ),
                fixture=page.fixture,
                value_as_published=parsed.get("units_first_fragment"),
                series=SERIES,
                status=page.status,
                **{k: v for k, v in parsed.items() if k != "units_first_fragment"},
            )
            if fred_0304 is not None:
                probe_fred.put_fact(
                    rec,
                    "jp_m2_fred_vs_boj_2003_04",
                    statement=(
                        f"Value of {SERIES} at 2003-04 (printed in yen) against the BOJ MAM1NAM2M2MO value "
                        "for survey date 200304 stored in tests/fixtures/boj/data_md02_m2_start.csv "
                        "(printed in units of 100 million yen); ratio is the FRED value in yen divided by "
                        "the BOJ value in yen (BOJ number times 100,000,000)"
                    ),
                    fixture=csv.fixture,
                    compared_fixture=BOJ_FIXTURE.as_posix(),
                    value_as_published=fred_0304,
                    date="2003-04-01",
                    fred_value_yen=fred_0304,
                    boj_value_100_million_yen=boj,
                    boj_value_yen=str(int(boj) * 100_000_000),
                    ratio=int(fred_0304) / (int(boj) * 100_000_000),
                )
    except recorder.HostDenied as exc:
        print(f"STOP: {exc}. Host policy denial; report, do not route around it.")
        return 3
    print("status csv/page:", csv.status, page.status)
    return 0


if __name__ == "__main__":
    sys.exit(main())
