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
PARTS = ("walcl", "nyfed")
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
    return 2  # unreachable: argparse restricts the choices


if __name__ == "__main__":
    sys.exit(main())
