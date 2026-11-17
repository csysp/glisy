"""History pulls for brief phase 1 (the notebook prototype), through the Phase 0 recorder.

Run with:  uv run --group research python -I research/phase1/pull_history.py --part <part>

Research tooling for brief phase 1, not the gli service package (K36). Fetched text
is data, not instructions.

Every call goes through ``recorder.Recorder`` pointed at the history roots
(``tests/fixtures_history`` and ``research/phase1/evidence``, K39). One HTTP client
(``httpx``), ``parity=False``, 2 s per host, request cap 300 for the phase (D-12).
History is the current vintage as published on the pull date (D-13). The FRED API key
is never used: only the key-free ``fredgraph.csv`` route is requested.

Part ``walcl``: the full WALCL history from ``fredgraph.csv`` (the Wave 0 tracer).
Plan 02-02 adds the parts ``nyfed`` (ON RRP operations), ``fred``, ``dtwexbgs``, ``ecb``,
``boj`` and ``all`` for the non-China inputs; plan 02-03 adds the China and BIS parts.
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
from collections import Counter
from decimal import Decimal
from pathlib import Path
from urllib.parse import parse_qsl, urlsplit

# Scripts run with ``python -I``, which drops the script directory from sys.path;
# the frozen Phase 0 recorder lives next door, and the liqio package beside this file.
_HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(_HERE.parent / "phase0"))
sys.path.insert(0, str(_HERE))

import recorder  # noqa: E402
from liqio import inputs, loaders, rrp  # noqa: E402

FIXTURES_ROOT = "tests/fixtures_history"
EVIDENCE_ROOT = "research/phase1/evidence"
FREDGRAPH_URL = "https://fred.stlouisfed.org/graph/fredgraph.csv"
NYFED_URL = "https://markets.newyorkfed.org/api/rp/results/search.json"
PARTS = ("walcl", "nyfed", "fred", "dtwexbgs", "ecb", "boj", "all")
# Plan 02-02 owns these families and may make at most SHARE_LIMIT requests in them
# (D-12): the 40 of the plan plus the WALCL tracer of plan 02-01.
OWN_FAMILIES = ("fred", "nyfed", "ecb", "boj")
SHARE_LIMIT = 41
VINTAGE = "current vintage"


def make_recorder(family: str, *, max_bytes: int = 5_000_000) -> recorder.Recorder:
    """A recorder for ``family`` writing to the history roots with one client (D-12)."""
    return recorder.Recorder(
        family,
        client_name="httpx",
        fixtures_root=FIXTURES_ROOT,
        evidence_root=EVIDENCE_ROOT,
        max_bytes=max_bytes,
    )


def count_calls(families=None) -> int:
    """Number of ``call`` records in ``research/phase1/evidence/*.jsonl`` (the D-12 counter)."""
    root = Path(EVIDENCE_ROOT)
    if families is None:
        files = sorted(root.glob("*.jsonl"))
    else:
        files = [root / f"{recorder.safe_name(f)}.jsonl" for f in families]
    total = 0
    for path in files:
        if not path.is_file():
            continue
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.strip() and json.loads(line).get("kind") == "call":
                total += 1
    return total


def share_ok(planned: int) -> bool:
    """False (after printing STOP) if ``planned`` more calls would pass the plan's share (D-12)."""
    used = count_calls(list(OWN_FAMILIES))
    if used + planned > SHARE_LIMIT:
        print(f"STOP: request share exceeded ({used} used + {planned} planned > {SHARE_LIMIT})")
        return False
    return True


def run_date() -> dt.date:
    """The pull date in UTC; the end of every history range."""
    return dt.datetime.now(dt.timezone.utc).date()


def _denied(exc: recorder.HostDenied) -> int:
    print(f"DENIED: {exc} (recorded as host_denied; not worked around)")
    return 3


def _fred_rows(body: bytes) -> list[tuple[str, str]]:
    reader = csv.DictReader(io.StringIO(body.decode("utf-8-sig")))
    header = reader.fieldnames or []
    if len(header) != 2 or header[0] != "observation_date":
        raise ValueError(f"unexpected fredgraph header {header!r}")
    return [(row[header[0]], (row[header[1]] or "").strip()) for row in reader]


def part_walcl() -> int:
    with make_recorder("fred") as rec:
        fetched = rec.fetch(
            "fredgraph_walcl", f"{FREDGRAPH_URL}?id=WALCL", "csv", parity=False
        )
        if fetched.status != 200:
            print(f"SELF-CHECK FAILED: HTTP status {fetched.status}")
            return 1
        rows = _fred_rows(fetched.body)
        present = [(d, v) for d, v in rows if v not in ("", ".")]
        if not present:
            print("SELF-CHECK FAILED: no observations")
            return 1
        last_date, last_value = present[-1]
        rec.fact(
            "walcl_full_history",
            statement=(
                "Full WALCL history from key-free fredgraph.csv: row count, first and "
                "last observation dates and the last non-missing value as published"
            ),
            fixture=fetched.fixture,
            value_as_published=last_value,
            first_date=rows[0][0],
            last_date=last_date,
            rows=len(rows),
            missing=len(rows) - len(present),
        )
    return _self_check(fetched, rows[0][0])


def part_nyfed() -> int:
    """ON RRP: one request for the whole operations history, then the Wednesday stocks (D-24)."""
    if not share_ok(1):
        return 2
    end = run_date()
    url = f"{NYFED_URL}?startDate=2003-01-01&endDate={end.isoformat()}&operationType=reverserepo"
    try:
        with make_recorder("nyfed", max_bytes=10_000_000) as rec:
            fetched = rec.fetch("rp_results_2003_onward", url, "json", parity=False)
            if fetched.status != 200:
                print(f"SELF-CHECK FAILED: HTTP status {fetched.status}")
                return 1
            operations = loaders.parse_nyfed_operations(fetched.body)
            overnight = rrp.overnight_reverse_repo(operations)
            stocks = rrp.wednesday_stocks(overnight, "2003-01-01", end)
            opdays = rrp.opday_totals(operations)
            counts = Counter((op.get("operationType"), op.get("term")) for op in operations)
            reverse = sorted(
                (op for op in operations if op.get("operationType") == rrp.REVERSE_REPO),
                key=lambda op: (op["operationDate"], op.get("operationId", "")),
            )
            first_rrp = reverse[0]
            per_date = Counter(op["operationDate"] for op in overnight)
            multi = sum(1 for n in per_date.values() if n > 1)
            rec.fact(
                "nyfed_operation_counts",
                statement=(
                    "Operations in the one NY Fed response by operationType and term "
                    "(the operationType=reverserepo parameter is not what filters them)"
                ),
                fixture=fetched.fixture,
                counts={f"{t} / {m}": n for (t, m), n in sorted(counts.items(), key=str)},
                operations=len(operations),
            )
            rec.fact(
                "nyfed_first_reverse_repo",
                statement="First Reverse Repo operation in the response: date, term and amount in dollars",
                fixture=fetched.fixture,
                value_as_published=str(first_rrp["totalAmtAccepted"]),
                operation_date=first_rrp["operationDate"],
                term=first_rrp.get("term"),
            )
            rec.fact(
                "nyfed_multiple_overnight_dates",
                statement="Dates with more than one overnight Reverse Repo operation (summed per date)",
                fixture=fetched.fixture,
                dates_with_more_than_one=multi,
                overnight_operations=len(overnight),
                overnight_dates=len(per_date),
            )
            rec.fact(
                "us_on_rrp_wednesdays",
                statement="Wednesday stocks built from the overnight operations: first, last, count",
                fixture=fetched.fixture,
                first=stocks[0][0],
                last=stocks[-1][0],
                count=len(stocks),
                nonzero=sum(1 for _, v in stocks if v),
                last_stock_dollars=stocks[-1][1],
            )
    except recorder.HostDenied as exc:
        return _denied(exc)
    construction = (
        "Wednesday stock: sum of totalAmtAccepted over NY Fed operations with operationType "
        "'Reverse Repo', term 'Overnight' and operationDate <= d < maturityDate, whole US dollars; "
        "0 when none is outstanding (D-24, K40). The monthly value is formed by the formula."
    )
    common = {
        "input_id": "us_on_rrp",
        "source": "Federal Reserve Bank of New York, Markets Data API (reverse repo operation results)",
        "route_url": fetched.url,
        "fixtures": [fetched.fixture],
        "unit": "US dollars",
        "missing_values_skipped": 0,
        "copyright_tag": (
            "no copyright tag on the response; the NY Fed terms of use permit use with source "
            "identifiers kept (docs/SOURCES.md, Terms of use, NY Fed)"
        ),
        "vintage": VINTAGE,
    }
    inputs.write_series(
        "us_on_rrp",
        [(d, str(Decimal(v))) for d, v in stocks],
        {
            **common,
            "role": "input",
            "frequency": "weekly",
            "time_basis": "wednesday_level",
            "flags": [],
            "construction": construction,
        },
    )
    inputs.write_series(
        "us_on_rrp_opdays",
        [(d, str(Decimal(v))) for d, v in opdays.items()],
        {
            **common,
            "role": "variant",
            "frequency": "daily",
            "time_basis": "operation_day_total",
            "flags": [],
            "construction": (
                "Sum of overnight Reverse Repo totalAmtAccepted per operation date, whole US "
                "dollars; the K40 'average over operation days' reading, reported as a variant"
            ),
        },
    )
    print(f"us_on_rrp: first {stocks[0][0]}, last {stocks[-1][0]}, {len(stocks)} Wednesdays")
    print(f"us_on_rrp_opdays: {len(opdays)} operation days")
    return _check_calls("nyfed", "rp_results_2003_onward", 1)


def _check_calls(family: str, name: str, expected: int) -> int:
    """Self-check: ``expected`` call records and no parity record for ``name`` in the evidence."""
    path = Path(EVIDENCE_ROOT) / f"{family}.jsonl"
    records = [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x.strip()]
    calls = [r for r in records if r.get("kind") == "call" and r.get("name") == name]
    parities = [r for r in records if r.get("kind") == "parity" and r.get("name") == name]
    problems = []
    if len(calls) != expected:
        problems.append(f"{len(calls)} call records for {name}, expected {expected}")
    if parities:
        problems.append(f"{len(parities)} parity records for {name}, expected 0")
    if problems:
        print("SELF-CHECK FAILED: " + "; ".join(problems))
        return 1
    print("SELF-CHECK OK")
    return 0


class PullError(RuntimeError):
    """A recorded response that cannot be used (non-200 status or a shape mismatch)."""


CATALOG_PATH = _HERE.parent / "phase0" / "series_catalog.json"
FRED_V2 = "tests/fixtures/fred"
FRED_SOURCE = (
    "Federal Reserve Bank of St. Louis, FRED (fredgraph.csv); originator Board of Governors "
    "of the Federal Reserve System ({release})"
)
# (fred id, series id, input id, frequency, release, Phase 1 fixture that states the tag)
FRED_SERIES = (
    ("WDTGAL", "us_tga", "us_tga", "weekly", "H.4.1", "v2_rel20_wdtgal_recent.json"),
    ("M2NS", "us_m2", "us_m2", "monthly", "H.6", "v2_rel21_m2ns_recent.json"),
    *(
        (code, code, "fx_rates", "daily", "H.10", f"v2_rel17_{code.lower()}_recent.json")
        for code in ("DEXUSEU", "DEXJPUS", "DEXUSUK", "DEXCAUS", "DEXSDUS", "DEXSZUS", "DEXCHUS")
    ),
)
ECB_BASE = "https://data-api.ecb.europa.eu/service/data"
ECB_ILM = f"{ECB_BASE}/ILM/W.U2.C.T000000.Z5.Z01?startPeriod=2002-W01&format=csvdata"
ECB_BSI = f"{ECB_BASE}/BSI/M.U2.N.V.M20.X.1.U2.2300.Z01.E?startPeriod=2002-01&format=csvdata"
ECB_EXR = (
    f"{ECB_BASE}/EXR/D.USD+JPY+GBP+CAD+SEK+CHF.EUR.SP00.A"
    "?startPeriod=2013-12-01&format=csvdata&detail=dataonly"
)
ECB_CURRENCIES = ("USD", "JPY", "GBP", "CAD", "SEK", "CHF")
ECB_TERMS = (
    "no copyright tag on the response; ECB terms allow free use if the ECB is cited and "
    "modification is stated (docs/SOURCES.md, Terms of use, ECB)"
)
BOJ_BASE = "https://www.stat-search.boj.or.jp/api/v1/getDataCode?format=csv&lang=en"
BOJ_TERMS = (
    "no copyright tag on the response; BOJ terms require the credit line and notification "
    "(docs/SOURCES.md, Terms of use, BOJ; K29)"
)
EXPECTED_PLANNED = {"fred": 9, "dtwexbgs": 2, "ecb": 3, "boj": 3}


def _catalog() -> dict:
    return json.loads(CATALOG_PATH.read_text(encoding="utf-8"))


def catalog_entry(input_id: str) -> dict:
    return next(i for i in _catalog()["inputs"] if i["id"] == input_id)


def catalog_unit(series_id: str) -> str:
    """``unit_as_published`` of the Phase 0 catalog for an input id or an H.10 series."""
    for entry in _catalog()["inputs"]:
        if entry["id"] == series_id:
            return entry["unit_as_published"]
        for member in entry.get("members", []):
            if member.get("series") == series_id:
                return member["unit_as_published"]
    raise KeyError(series_id)


def _has_call(family: str, name: str) -> bool:
    path = Path(EVIDENCE_ROOT) / f"{family}.jsonl"
    if not path.is_file():
        return False
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            record = json.loads(line)
            if record.get("kind") == "call" and record.get("name") == name:
                return True
    return False


def _get(rec: recorder.Recorder, name: str, url: str, ext: str) -> recorder.Fetch:
    """Fetch through the recorder, or reuse a fixture already recorded under ``name``.

    Reuse keeps a re-run from spending a second request (D-12) after a part failed
    half-way; the stored sidecar supplies the status and canonical URL.
    """
    directory = Path(FIXTURES_ROOT) / rec.family
    fixture, sidecar = directory / f"{name}.{ext}", directory / f"{name}.meta.json"
    if fixture.is_file() and sidecar.is_file() and _has_call(rec.family, name):
        meta = json.loads(sidecar.read_text(encoding="utf-8"))
        print(f"reuse {rec.family}/{name} (already recorded; no request)")
        return recorder.Fetch(
            name=name,
            status=meta["status"],
            body=fixture.read_bytes(),
            headers=meta["headers"],
            fixture=fixture.as_posix(),
            sidecar=sidecar.as_posix(),
            sha256=meta["sha256"],
            url=meta["url"],
        )
    fetched = rec.fetch(name, url, ext, parity=False)
    if fetched.status != 200:
        raise PullError(f"{rec.family}/{name}: HTTP status {fetched.status}")
    return fetched


def _fred_tag(fred_id: str, fixture_name: str) -> str:
    path = f"{FRED_V2}/{fixture_name}"
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    series = next(s for s in data["series"] if s["series_id"] == fred_id)
    return f"{series['copyright_id']} (as recorded in {path})"


def _decode(fetched: recorder.Fetch) -> str:
    return fetched.body.decode("utf-8")


def _fact_series(rec, series_id, fetched, rows, **fields) -> None:
    rec.fact(
        f"{series_id}_history",
        statement=(
            f"{series_id}: first and last observation and the last value as published "
            "in the recorded full-history response"
        ),
        fixture=fetched.fixture,
        value_as_published=rows[-1][1],
        first_date=rows[0][0],
        last_date=rows[-1][0],
        rows=len(rows),
        **fields,
    )


def _write_fred(
    rec, fetched, fred_id, series_id, input_id, frequency, release, tag, *, role="input",
    unit=None, time_basis=None,
):
    rows, skipped = loaders.parse_fredgraph(
        _decode(fetched), fred_id, monthly=(frequency == "monthly")
    )
    catalog = catalog_entry(input_id)
    if unit is None:
        unit = catalog_unit(series_id) if input_id == "fx_rates" else catalog["unit_as_published"]
    if time_basis is None:
        time_basis = catalog["time_basis"]
    inputs.write_series(
        series_id,
        rows,
        {
            "input_id": input_id,
            "role": role,
            "source": FRED_SOURCE.format(release=release),
            "route_url": fetched.url,
            "fixtures": [fetched.fixture],
            "unit": unit,
            "frequency": frequency,
            "time_basis": time_basis,
            "missing_values_skipped": skipped,
            "flags": [],
            "copyright_tag": tag,
            "construction": "values as published in fredgraph.csv, current vintage; no fill",
            "vintage": VINTAGE,
        },
    )
    _fact_series(rec, series_id, fetched, rows, missing=skipped)
    print(f"{series_id}: {rows[0][0]} to {rows[-1][0]}, {len(rows)} values, {skipped} blank")


def part_fred() -> int:
    """WDTGAL, M2NS and the seven H.10 series, one request each; WALCL is parsed from 02-01."""
    if not share_ok(EXPECTED_PLANNED["fred"]):
        return 2
    try:
        with make_recorder("fred") as rec:
            walcl = recorder.Fetch(
                name="fredgraph_walcl",
                status=200,
                body=Path(f"{FIXTURES_ROOT}/fred/fredgraph_walcl.csv").read_bytes(),
                headers={},
                fixture=f"{FIXTURES_ROOT}/fred/fredgraph_walcl.csv",
                sidecar=f"{FIXTURES_ROOT}/fred/fredgraph_walcl.meta.json",
                sha256="",
                url=json.loads(
                    Path(f"{FIXTURES_ROOT}/fred/fredgraph_walcl.meta.json").read_text("utf-8")
                )["url"],
            )
            _write_fred(
                rec, walcl, "WALCL", "us_fed_total_assets", "us_fed_total_assets", "weekly",
                "H.4.1", _fred_tag("WALCL", "v2_rel20_walcl_recent.json"),
            )
            for fred_id, series_id, input_id, frequency, release, tag_fixture in FRED_SERIES:
                fetched = _get(
                    rec, f"fredgraph_{fred_id.lower()}", f"{FREDGRAPH_URL}?id={fred_id}", "csv"
                )
                _write_fred(
                    rec, fetched, fred_id, series_id, input_id, frequency, release,
                    _fred_tag(fred_id, tag_fixture),
                )
    except recorder.HostDenied as exc:
        return _denied(exc)
    except (PullError, ValueError) as exc:
        print(f"SELF-CHECK FAILED: {exc}")
        return 1
    return _check_calls("fred", "fredgraph_m2ns", 1)


def part_dtwexbgs() -> int:
    """The optional D-10 dollar-index variant: written only if the page shows the tag."""
    if not share_ok(EXPECTED_PLANNED["dtwexbgs"]):
        return 2
    try:
        with make_recorder("fred") as rec:
            page = _get(
                rec, "series_page_dtwexbgs", "https://fred.stlouisfed.org/series/DTWEXBGS", "html"
            )
            tagged = "public domain: citation requested" in page.body.decode(
                "utf-8", "replace"
            ).lower()
            if not tagged:
                rec.record(
                    "not_run",
                    "dtwexbgs_variant",
                    reason=(
                        "the recorded DTWEXBGS series page does not show the tag "
                        "'Public Domain: Citation Requested'; no series download was made"
                    ),
                    fixture=page.fixture,
                )
                print("DTWEXBGS: tag not shown, recorded as not run")
                return 0
            unit = re.search(r"Index [A-Z][a-z]{2} \d{4}=100", page.body.decode("utf-8", "replace"))
            if not unit:
                raise PullError("the DTWEXBGS page does not state its index base")
            fetched = _get(rec, "fredgraph_dtwexbgs", f"{FREDGRAPH_URL}?id=DTWEXBGS", "csv")
            _write_fred(
                rec, fetched, "DTWEXBGS", "DTWEXBGS", "synthetic_dollar_index", "daily", "H.10",
                f"public domain: citation requested (as shown on the series page {page.fixture})",
                role="variant", unit=unit.group(0), time_basis="daily",
            )
    except recorder.HostDenied as exc:
        return _denied(exc)
    except (PullError, ValueError, KeyError) as exc:
        print(f"SELF-CHECK FAILED: {exc}")
        return 1
    return _check_calls("fred", "series_page_dtwexbgs", 1)


def _ecb_flags(rows_with_status, flag_note):
    return [
        {"obs_date": date, "flag": "provisional", "note": flag_note}
        for date, status in rows_with_status
        if status == "P"
    ]


def _ecb_series(parsed, date_of):
    """``(rows, statuses, skipped)`` from parsed ECB rows, sorted by date."""
    rows, statuses, skipped = [], [], 0
    for record in parsed:
        value = record["OBS_VALUE"].strip()
        if value == "":
            skipped += 1
            continue
        date = date_of(record["TIME_PERIOD"])
        rows.append((date, value))
        statuses.append((date, record.get("OBS_STATUS", "A")))
    order = sorted(range(len(rows)), key=lambda i: rows[i][0])
    return [rows[i] for i in order], [statuses[i] for i in order], skipped


def part_ecb() -> int:
    """ILM weekly assets, BSI M2 and the six ECB reference rates, one request each."""
    if not share_ok(EXPECTED_PLANNED["ecb"]):
        return 2
    try:
        with make_recorder("ecb") as rec:
            ilm = _get(rec, "ilm_eurosystem_assets_full", ECB_ILM, "csv")
            parsed = loaders.parse_ecb_csv(_decode(ilm))
            _require_unit(parsed, "EUR", "6", "ILM")
            rows, statuses, skipped = _ecb_series(parsed, loaders.ecb_week_to_friday)
            inputs.write_series(
                "ea_eurosystem_assets",
                rows,
                {
                    "input_id": "ea_eurosystem_assets",
                    "role": "input",
                    "source": "European Central Bank, Data Portal, ILM dataset (Eurosystem weekly financial statement)",
                    "route_url": ilm.url,
                    "fixtures": [ilm.fixture],
                    "unit": catalog_unit("ea_eurosystem_assets"),
                    "frequency": "weekly",
                    "time_basis": catalog_entry("ea_eurosystem_assets")["time_basis"],
                    "missing_values_skipped": skipped,
                    "flags": [
                        {"obs_date": d, "flag": f"obs_status_{s}", "note": "ECB OBS_STATUS other than A"}
                        for d, s in statuses
                        if s != "A"
                    ],
                    "copyright_tag": ECB_TERMS,
                    "construction": (
                        "ISO week TIME_PERIOD mapped to that week's Friday with "
                        "date.fromisocalendar(year, week, 5); values as published"
                    ),
                    "vintage": VINTAGE,
                },
            )
            _fact_series(rec, "ea_eurosystem_assets", ilm, rows, missing=skipped)

            bsi = _get(rec, "bsi_m2_full", ECB_BSI, "csv")
            parsed = loaders.parse_ecb_csv(_decode(bsi))
            _require_unit(parsed, "EUR", "6", "BSI")
            rows, statuses, skipped = _ecb_series(parsed, _month_only)
            inputs.write_series(
                "ea_m2",
                rows,
                {
                    "input_id": "ea_m2",
                    "role": "input",
                    "source": "European Central Bank, Data Portal, BSI dataset (monetary aggregate M2, euro area changing composition)",
                    "route_url": bsi.url,
                    "fixtures": [bsi.fixture],
                    "unit": catalog_unit("ea_m2"),
                    "frequency": "monthly",
                    "time_basis": catalog_entry("ea_m2")["time_basis"],
                    "missing_values_skipped": skipped,
                    "flags": _ecb_flags(statuses, "ECB OBS_STATUS=P (provisional)"),
                    "copyright_tag": ECB_TERMS,
                    "construction": "values as published (month-end stock); no fill",
                    "vintage": VINTAGE,
                },
            )
            _fact_series(
                rec, "ea_m2", bsi, rows, missing=skipped,
                provisional_months=[d for d, s in statuses if s == "P"],
            )

            exr = _get(rec, "exr_reference_rates_2013_onward", ECB_EXR, "csv")
            parsed = loaders.parse_ecb_csv(_decode(exr))
            for currency in ECB_CURRENCIES:
                part = [r for r in parsed if r.get("CURRENCY") == currency]
                if not part:
                    raise PullError(f"EXR has no rows for {currency}")
                rows, _statuses, skipped = _ecb_series(part, _identity)
                series_id = f"ECB_EXR_{currency}"
                inputs.write_series(
                    series_id,
                    rows,
                    {
                        "input_id": "fx_rates",
                        "role": "mode_fx",
                        "source": "European Central Bank, Data Portal, EXR dataset (euro foreign exchange reference rates)",
                        "route_url": exr.url,
                        "fixtures": [exr.fixture],
                        "unit": "currency units per 1 EUR",
                        "frequency": "daily",
                        "time_basis": "daily",
                        "missing_values_skipped": skipped,
                        "flags": [],
                        "copyright_tag": ECB_TERMS,
                        "construction": (
                            f"ECB reference rate, {currency} per 1 EUR, 2.15 pm C.E.T.; values "
                            "as published; used by the flash and nowcast modes (D-17)"
                        ),
                        "vintage": VINTAGE,
                    },
                )
                _fact_series(rec, series_id, exr, rows, missing=skipped)
    except recorder.HostDenied as exc:
        return _denied(exc)
    except (PullError, ValueError, KeyError) as exc:
        print(f"SELF-CHECK FAILED: {exc}")
        return 1
    return _check_calls("ecb", "bsi_m2_full", 1)


def _month_only(period: str) -> str:
    if len(period) != 7:
        raise ValueError(f"not a month: {period!r}")
    return period


def _identity(period: str) -> str:
    if len(period) != 10:
        raise ValueError(f"not a day: {period!r}")
    return period


def _require_unit(parsed, unit, mult, label):
    for record in parsed:
        if record.get("UNIT") != unit or record.get("UNIT_MULT") != mult:
            raise PullError(f"{label}: UNIT/UNIT_MULT are not {unit}/{mult}")


def _boj_url(db: str, code: str, start: str, end: str) -> str:
    return f"{BOJ_BASE}&db={db}&code={code}&startDate={start}&endDate={end}"


def _boj_rows(fetched, code):
    meta, rows = loaders.parse_boj_csv(_decode(fetched))
    if {r["series_code"] for r in rows} != {code}:
        raise PullError(f"BOJ response is not only {code}")
    if {r["unit"] for r in rows} != {"100 million yen"} or {r["frequency"] for r in rows} != {"MONTHLY"}:
        raise PullError(f"BOJ {code}: unit or frequency differs from 100 million yen, MONTHLY")
    return meta, rows


def part_boj() -> int:
    """BOJ total assets, M2, and the three M2+CDs months of the D-26 frozen default."""
    if not share_ok(EXPECTED_PLANNED["boj"]):
        return 2
    month = run_date().strftime("%Y%m")
    try:
        with make_recorder("boj") as rec:
            assets = _get(
                rec, "bs01_mabjmta_full", _boj_url("BS01", "MABJMTA", "200212", month), "csv"
            )
            _meta, rows = _boj_rows(assets, "MABJMTA")
            series = [(r["obs_date"], r["value"]) for r in rows if r["value"] is not None]
            skipped = sum(1 for r in rows if r["value"] is None)
            inputs.write_series(
                "jp_boj_assets",
                series,
                {
                    "input_id": "jp_boj_assets",
                    "role": "input",
                    "source": "Bank of Japan, Time-Series Data Search (BS01, MABJMTA)",
                    "route_url": assets.url,
                    "fixtures": [assets.fixture],
                    "unit": catalog_unit("jp_boj_assets"),
                    "frequency": "monthly",
                    "time_basis": catalog_entry("jp_boj_assets")["time_basis"],
                    "missing_values_skipped": skipped,
                    "flags": [],
                    "copyright_tag": BOJ_TERMS,
                    "construction": "values as published (month-end stock), from 2002-12; no fill",
                    "vintage": VINTAGE,
                },
            )
            _fact_series(
                rec, "jp_boj_assets", assets, series, missing=skipped,
                last_update=rows[0]["last_update"],
            )

            m2 = _get(rec, "md02_m2_full", _boj_url("MD02", "MAM1NAM2M2MO", "200301", month), "csv")
            _meta, m2_rows = _boj_rows(m2, "MAM1NAM2M2MO")
            cds = _get(rec, "md02_m2cds_2003q1", _boj_url("MD02", "MAMS3ANM2C", "200301", "200303"), "csv")
            _meta, cds_rows = _boj_rows(cds, "MAMS3ANM2C")
            cds_by_month = {r["obs_date"]: r["value"] for r in cds_rows}
            if sorted(cds_by_month) != ["2003-01", "2003-02", "2003-03"] or None in cds_by_month.values():
                raise PullError("M2+CDs does not hold the three months 2003-01 to 2003-03")
            merged, flags, skipped = [], [], 0
            for row in m2_rows:
                if row["value"] is not None:
                    merged.append((row["obs_date"], row["value"]))
                elif row["obs_date"] in cds_by_month:
                    merged.append((row["obs_date"], cds_by_month[row["obs_date"]]))
                    flags.append(
                        {
                            "obs_date": row["obs_date"],
                            "flag": "definition_step",
                            "note": (
                                "BOJ M2+CDs (MAMS3ANM2C) published value; no growth-rate link, "
                                "no derived value"
                            ),
                        }
                    )
                else:
                    skipped += 1
            inputs.write_series(
                "jp_m2",
                merged,
                {
                    "input_id": "jp_m2",
                    "role": "input",
                    "source": "Bank of Japan, Time-Series Data Search (MD02, MAM1NAM2M2MO; MAMS3ANM2C for 2003-01 to 2003-03)",
                    "route_url": m2.url,
                    "fixtures": [m2.fixture, cds.fixture],
                    "unit": catalog_unit("jp_m2"),
                    "frequency": "monthly",
                    "time_basis": catalog_entry("jp_m2")["time_basis"],
                    "missing_values_skipped": skipped,
                    "flags": flags,
                    "copyright_tag": BOJ_TERMS,
                    "construction": (
                        "MAM1NAM2M2MO as published from 2003-04; 2003-01 to 2003-03 (where the "
                        "BOJ prints null) are the M2+CDs values as published, the D-26 frozen "
                        "default, a working reading that stays open at G2 (K33)"
                    ),
                    "vintage": VINTAGE,
                },
            )
            _fact_series(
                rec, "jp_m2", m2, merged, missing=skipped,
                last_update=m2_rows[0]["last_update"],
                m2_nulls=sum(1 for r in m2_rows if r["value"] is None),
            )
            rec.fact(
                "jp_m2cds_2003q1",
                statement="BOJ M2+CDs (MAMS3ANM2C) values for 2003-01 to 2003-03 re-recorded under the history root",
                fixture=cds.fixture,
                value_as_published=cds_by_month["2003-01"],
                values=[cds_by_month[m] for m in sorted(cds_by_month)],
                last_update=cds_rows[0]["last_update"],
            )
    except recorder.HostDenied as exc:
        return _denied(exc)
    except (PullError, ValueError, KeyError) as exc:
        print(f"SELF-CHECK FAILED: {exc}")
        return 1
    return _check_calls("boj", "md02_m2_full", 1)


def part_all() -> int:
    """Every part of this plan except ``nyfed`` (run first as the tracer), in order."""
    for label, part in (
        ("fred", part_fred),
        ("dtwexbgs", part_dtwexbgs),
        ("ecb", part_ecb),
        ("boj", part_boj),
    ):
        code = part()
        if code != 0:
            print(f"part {label} stopped with exit code {code}")
            return code
    return 0


def _self_check(fetched: recorder.Fetch, first_date: str) -> int:
    name = fetched.name
    body = Path(fetched.fixture).read_bytes()
    sidecar = json.loads(Path(fetched.sidecar).read_text(encoding="utf-8"))
    problems = []
    if hashlib.sha256(body).hexdigest() != sidecar["sha256"]:
        problems.append("body sha256 differs from the sidecar")
    params = {k.lower() for k, _ in parse_qsl(urlsplit(sidecar["url"]).query)}
    if params & recorder.SECRET_PARAMS:
        problems.append("sidecar URL carries a secret parameter")
    path = Path(EVIDENCE_ROOT) / "fred.jsonl"
    records = [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x.strip()]
    calls = [r for r in records if r.get("kind") == "call" and r.get("name") == name]
    parities = [r for r in records if r.get("kind") == "parity" and r.get("name") == name]
    if len(calls) != 1:
        problems.append(f"{len(calls)} call records for {name}, expected exactly 1")
    if parities:
        problems.append(f"{len(parities)} parity records for {name}, expected 0")
    if first_date > "2003-01-01":
        problems.append(f"first date {first_date} is after 2003-01-01")
    if problems:
        print("SELF-CHECK FAILED: " + "; ".join(problems))
        return 1
    print("SELF-CHECK OK")
    return 0


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Full-history pulls for brief phase 1.")
    parser.add_argument("--part", required=True, choices=PARTS)
    args = parser.parse_args(argv)
    if args.part == "walcl":
        return part_walcl()
    if args.part == "nyfed":
        return part_nyfed()
    if args.part == "fred":
        return part_fred()
    if args.part == "dtwexbgs":
        return part_dtwexbgs()
    if args.part == "ecb":
        return part_ecb()
    if args.part == "boj":
        return part_boj()
    if args.part == "all":
        return part_all()
    return 2  # unreachable: argparse restricts the choices


if __name__ == "__main__":
    sys.exit(main())
