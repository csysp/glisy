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


# -- part: data ----------------------------------------------------------------

M2_KEY = "BSI/M.U2.N.V.M20.X.1.U2.2300.Z01.E"
EXR_KEY = "EXR/D.USD+JPY+GBP+CAD+SEK+CHF+CNY.EUR.SP00.A"
STRUCTURE_ACCEPT = {"Accept": "application/vnd.sdmx.structure+xml;version=2.1"}
BREAK_MARKERS = ("BREAK", "PRE_BREAK", "COM")

# (fixture name, flow/key, start, end) for the accession-month windows; the weekly
# ILM windows have a date fallback when a weekly period string is refused.
BREAK_WINDOWS = (
    ("bsi_m2_full_2015", M2_KEY, "2014-12", "2015-02"),
    ("bsi_m2_full_2023", M2_KEY, "2022-12", "2023-02"),
    ("bsi_m2_full_2026", M2_KEY, "2025-12", "2026-02"),
    ("ilm_full_2015", ILM_KEY, "2014-W52", "2015-W02"),
    ("ilm_full_2023", ILM_KEY, "2022-W52", "2023-W02"),
    ("ilm_full_2026", ILM_KEY, "2025-W52", "2026-W02"),
)
DATE_FALLBACK = {
    "ilm_full_2015": ("2014-12-20", "2015-01-20"),
    "ilm_full_2023": ("2022-12-20", "2023-01-20"),
    "ilm_full_2026": ("2025-12-20", "2026-01-20"),
}

STRUCTURES = (
    ("dataflow_bsi", "https://data-api.ecb.europa.eu/service/dataflow/ECB/BSI"),
    ("datastructure_ecb_bsi1", "https://data-api.ecb.europa.eu/service/datastructure/ECB/ECB_BSI1"),
    ("datastructure_ecb_ilm1", "https://data-api.ecb.europa.eu/service/datastructure/ECB/ECB_ILM1"),
    ("dataflow_exr", "https://data-api.ecb.europa.eu/service/dataflow/ECB/EXR"),
)

FAILURES = (
    # name, flow/key, expected status, ext, parity
    ("fail_unknown_key", "BSI/M.U2.N.V.M20.X.1.U2.2300.Z01.Q", 404, "json", True),
    ("fail_unknown_flow", "NOPE/M.X", 404, "json", False),
    ("fail_malformed_key", "FM/D+M..._Z.DS.EI..HSTA", 400, "html", False),
)


def break_columns(rows: list[dict]) -> list[str]:
    """Column names that contain BREAK, PRE_BREAK or COM, in file order."""
    if not rows:
        return []
    return [c for c in rows[0] if any(marker in c for marker in BREAK_MARKERS)]


def nonempty_break_values(rows: list[dict]) -> list[dict]:
    """Every non-empty value held by a break or composition column, with its period."""
    found = []
    for row in rows:
        for column in break_columns(rows):
            value = row.get(column)
            if value:
                found.append(
                    {"time_period": row["TIME_PERIOD"], "column": column, "value": value}
                )
    return found


def structure_summary(body: bytes) -> dict:
    """Dimension ids in listed order, or the dataflow id and structure reference.

    A document with a DOCTYPE is not parsed (the body is untrusted data).
    """
    import xml.etree.ElementTree as ET

    if b"<!DOCTYPE" in body or b"<!ENTITY" in body:
        return {"parsed": False, "reason": "DOCTYPE present; not parsed"}
    try:
        root = ET.fromstring(body)
    except ET.ParseError as exc:
        return {"parsed": False, "reason": f"XML parse error: {exc.__class__.__name__}"}

    def local(tag: str) -> str:
        return tag.rsplit("}", 1)[-1]

    dims, time_dims, flows = [], [], []
    for element in root.iter():
        name = local(element.tag)
        if name == "Dimension" and element.get("id"):
            dims.append(element.get("id"))
        elif name == "TimeDimension" and element.get("id"):
            time_dims.append(element.get("id"))
        elif name == "Dataflow" and element.get("id"):
            title = next(
                (c.text for c in element if local(c.tag) == "Name" and c.text), None
            )
            ref = next(
                (
                    dict(r.attrib)
                    for c in element
                    if local(c.tag) == "Structure"
                    for r in c
                    if local(r.tag) == "Ref"
                ),
                None,
            )
            flows.append({"id": element.get("id"), "name": title, "structure_ref": ref})
    return {"parsed": True, "dimensions": dims, "time_dimensions": time_dims, "dataflows": flows}


def _ok(result, name) -> bool:
    if result.status != 200:
        print(f"  {name}: HTTP {result.status}")
        return False
    return True


def part_data() -> int:
    bad = 0
    with recorder.Recorder("ecb") as rec:
        # 1. euro area M2, recent window
        m2 = rec.fetch(
            "bsi_m2_recent",
            f"{DATA}{M2_KEY}?startPeriod=2026-01&format=csvdata",
            "csv",
            parity=True,
        )
        if _ok(m2, "bsi_m2_recent"):
            rows = parse_sdmx_csv(m2.body)
            last = rows[-1]
            rec.fact(
                "bsi_m2_meta",
                statement="Descriptive columns of euro area M2 as published in the CSV",
                fixture=m2.fixture,
                value_as_published=last.get("DECIMALS"),
                series=last.get("KEY"),
                title=last.get("TITLE"),
                title_compl=last.get("TITLE_COMPL"),
                unit=last.get("UNIT"),
                unit_mult=last.get("UNIT_MULT"),
                decimals=last.get("DECIMALS"),
                time_format=last.get("TIME_FORMAT"),
            )
            rec.fact(
                "bsi_m2_latest",
                statement="Latest monthly euro area M2 observation with its status flag",
                fixture=m2.fixture,
                value_as_published=last["OBS_VALUE"],
                time_period=last["TIME_PERIOD"],
                obs_status=last.get("OBS_STATUS"),
                obs_status_values=_distinct(rows, "OBS_STATUS"),
            )
            print(f"M2 latest {last['TIME_PERIOD']} = {last['OBS_VALUE']} [{last.get('OBS_STATUS')}]")
        else:
            bad += 1

        # 2. earliest windows
        m2_first = rec.fetch(
            "bsi_m2_first", f"{DATA}{M2_KEY}?firstNObservations=2&format=csvdata", "csv"
        )
        if _ok(m2_first, "bsi_m2_first"):
            rows = parse_sdmx_csv(m2_first.body)
            rec.fact(
                "bsi_m2_first",
                statement="Earliest euro area M2 observations the API serves",
                fixture=m2_first.fixture,
                value_as_published=rows[0]["OBS_VALUE"],
                time_period=rows[0]["TIME_PERIOD"],
                periods=[r["TIME_PERIOD"] for r in rows],
                obs_status=rows[0].get("OBS_STATUS"),
            )
        else:
            bad += 1
        ilm_first = rec.fetch(
            "ilm_first", f"{DATA}{ILM_KEY}?firstNObservations=2&format=csvdata", "csv"
        )
        if _ok(ilm_first, "ilm_first"):
            rows = parse_sdmx_csv(ilm_first.body)
            rec.fact(
                "ilm_first_obs",
                statement=(
                    "Earliest Eurosystem total assets observations; the first ISO week "
                    "mapped to its Friday"
                ),
                fixture=ilm_first.fixture,
                value_as_published=rows[0]["OBS_VALUE"],
                time_period=rows[0]["TIME_PERIOD"],
                friday=iso_week_friday(rows[0]["TIME_PERIOD"]),
                periods=[r["TIME_PERIOD"] for r in rows],
                fridays=[iso_week_friday(r["TIME_PERIOD"]) for r in rows],
            )
        else:
            bad += 1

        # 3. reference FX
        exr = rec.fetch(
            "exr_recent",
            f"{DATA}{EXR_KEY}?startPeriod=2026-11-02&format=csvdata",
            "csv",
            parity=True,
        )
        if _ok(exr, "exr_recent"):
            rows = parse_sdmx_csv(exr.body)
            per_key: dict[str, dict] = {}
            for row in rows:  # rows are ordered by key then time; the last one per key wins
                per_key[row["KEY"]] = row
            keys = []
            for key, row in per_key.items():
                keys.append(
                    {
                        "key": key,
                        "currency": row.get("CURRENCY"),
                        "title": row.get("TITLE"),
                        "unit": row.get("UNIT"),
                        "latest_date": row["TIME_PERIOD"],
                        "latest_value": row["OBS_VALUE"],
                    }
                )
            titles_per_euro = all(
                k["title"] and "/Euro " in k["title"] + " " for k in keys
            )
            denom = _distinct(rows, "CURRENCY_DENOM")
            unit_is_quoted_currency = all(
                row["UNIT"] == row["CURRENCY"] for row in per_key.values()
            )
            usd = per_key.get("EXR.D.USD.EUR.SP00.A")
            rec.fact(
                "exr_keys",
                statement=(
                    "Reference-rate series returned for USD, JPY, GBP, CAD, SEK, CHF and "
                    "CNY against EUR, with each title, latest date and value string"
                ),
                fixture=exr.fixture,
                value_as_published=usd["OBS_VALUE"] if usd else None,
                keys=keys,
                key_count=len(keys),
                quote_direction="foreign currency per 1 EUR",
                quote_direction_basis=(
                    "CURRENCY_DENOM is EUR and UNIT equals CURRENCY in every row, so each "
                    "value is in units of the foreign currency; the title reads "
                    "'<currency>/Euro' and TITLE_COMPL gives the 2.15 pm (C.E.T.) fixing"
                ),
                currency_denom_values=denom,
                unit_equals_currency=unit_is_quoted_currency,
                title_compl_distinct=_distinct(rows, "TITLE_COMPL"),
                titles_are_currency_over_euro=titles_per_euro,
            )
            for k in keys:
                print(f"  EXR {k['key']}: {k['latest_date']} {k['latest_value']}  [{k['title']}]")
        else:
            bad += 1
        exr_first = rec.fetch(
            "exr_first_usd",
            f"{DATA}EXR/D.USD.EUR.SP00.A?firstNObservations=1&format=csvdata",
            "csv",
        )
        if _ok(exr_first, "exr_first_usd"):
            rows = parse_sdmx_csv(exr_first.body)
            rec.fact(
                "exr_first_usd",
                statement="Earliest EUR/USD reference rate the API serves",
                fixture=exr_first.fixture,
                value_as_published=rows[0]["OBS_VALUE"],
                time_period=rows[0]["TIME_PERIOD"],
            )
        else:
            bad += 1

        # 4. enlargement-break windows with detail=full
        for name, flow_key, start, end in BREAK_WINDOWS:
            used_name, used = name, (start, end)
            result = rec.fetch(
                name,
                f"{DATA}{flow_key}?startPeriod={start}&endPeriod={end}&detail=full&format=csvdata",
                "csv",
            )
            if result.status != 200 and name in DATE_FALLBACK:
                used = DATE_FALLBACK[name]
                used_name = f"{name}_dates"
                result = rec.fetch(
                    used_name,
                    f"{DATA}{flow_key}?startPeriod={used[0]}&endPeriod={used[1]}&detail=full&format=csvdata",
                    "csv",
                )
            if not _ok(result, used_name):
                bad += 1
                continue
            rows = parse_sdmx_csv(result.body)
            held = nonempty_break_values(rows)
            rec.fact(
                f"breaks_{used_name}",
                statement=(
                    "Columns whose name contains BREAK, PRE_BREAK or COM and any "
                    "non-empty value they hold in this window; nothing is inferred "
                    "beyond what the columns show"
                ),
                fixture=result.fixture,
                window=list(used),
                rows=len(rows),
                periods=[r["TIME_PERIOD"] for r in rows],
                columns=break_columns(rows),
                nonempty_values=held,
                # TITLE_COMPL matches the "COM" marker only by its name; its text is
                # the composition wording, kept apart from the break attributes.
                nonempty_break_attribute_values=[
                    v for v in held if v["column"] != "TITLE_COMPL"
                ],
                title_compl_distinct=_distinct(rows, "TITLE_COMPL"),
            )
            print(f"  {used_name}: {len(rows)} rows, {len(held)} non-empty break/composition values")

        # 5. structure endpoints
        for name, url in STRUCTURES:
            result = rec.fetch(name, url, "xml", headers=STRUCTURE_ACCEPT)
            if not _ok(result, name):
                rec.fact(
                    f"structure_{name}",
                    statement="Structure endpoint did not return 200",
                    fixture=result.fixture,
                    status=result.status,
                )
                bad += 1
                continue
            summary = structure_summary(result.body)
            rec.fact(
                f"structure_{name}",
                statement=(
                    "Dimension ids in the order the SDMX structure lists them, or the "
                    "dataflow id and its structure reference"
                ),
                fixture=result.fixture,
                status=result.status,
                **summary,
            )
            print(f"  {name}: {summary.get('dimensions') or summary.get('dataflows')}")

        # 6. failure shapes
        for name, flow_key, expected, ext, parity in FAILURES:
            result = rec.fetch(name, f"{DATA}{flow_key}", ext, parity=parity)
            text = result.body.decode("utf-8", errors="replace")
            rec.fact(
                f"failure_{name}",
                statement=(
                    f"Response shape for a request that should fail with HTTP {expected}"
                ),
                fixture=result.fixture,
                status=result.status,
                expected_status=expected,
                content_type=result.headers.get("content-type"),
                body_start=text[:120],
            )
            print(f"  {name}: HTTP {result.status} {result.headers.get('content-type')}")
            if result.status != expected:
                print(f"  NOTE: {name} returned {result.status}, expected {expected}")
    return 1 if bad else 0


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--part", choices=("tracer", "data", "revisions", "all"), default="all"
    )
    args = parser.parse_args(argv)
    status = 0
    if args.part in ("tracer", "all"):
        status = part_tracer() or status
    if args.part in ("data", "all"):
        status = part_data() or status
    return status


if __name__ == "__main__":
    sys.exit(main())
