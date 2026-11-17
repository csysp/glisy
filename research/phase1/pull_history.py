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
Plan 02-02 adds the other parts to this file.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import sys
from pathlib import Path
from urllib.parse import parse_qsl, urlsplit

# Scripts run with ``python -I``, which drops the script directory from sys.path;
# the frozen Phase 0 recorder lives next door.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "phase0"))

import recorder  # noqa: E402

FIXTURES_ROOT = "tests/fixtures_history"
EVIDENCE_ROOT = "research/phase1/evidence"
FREDGRAPH_URL = "https://fred.stlouisfed.org/graph/fredgraph.csv"
PARTS = ("walcl",)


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
    return 2  # unreachable: argparse restricts the choices


if __name__ == "__main__":
    sys.exit(main())
