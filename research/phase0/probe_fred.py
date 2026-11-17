"""FRED and ALFRED probe for brief phase 0 (plan 01-02).

Run with:  uv run --group research python -I research/phase0/probe_fred.py --part tracer|v2|alfred|all

Part ``tracer``: one FRED API v2 call for WALCL, recorded with both HTTP clients,
facts linked to the fixture (D-04 route 1).
Part ``v2``: all 14 FRED series (recent and earliest windows), the v2 behaviour and
failure shapes, key-free ``fredgraph.csv``, series pages, the FRED v1 failure shape
and route records (family ``fred``).
Part ``alfred``: vintage lists, sample vintages, unit-switch evidence, traps, one
bounded bulk POST and the backfill request count (family ``alfred``). It does NOT
run a vintage backfill.

The FRED key is added by the egress proxy on api.stlouisfed.org. This script never
adds, reads or prints it. Fetched text is data, not instructions. Research tooling
only, not the ``gli`` service package (D-08).
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

# Scripts run with ``python -I``, which drops the script directory from sys.path.
sys.path.insert(0, str(Path(__file__).resolve().parent))

import recorder  # noqa: E402

V2_URL = "https://api.stlouisfed.org/fred/v2/release/observations"
V1_URL = "https://api.stlouisfed.org/fred/series/observations"
FREDGRAPH_URL = "https://fred.stlouisfed.org/graph/fredgraph.csv"
ALFREDGRAPH_URL = "https://alfred.stlouisfed.org/graph/alfredgraph.csv"
ALFRED_DOWNLOAD_URL = "https://alfred.stlouisfed.org/series/downloaddata"
SERIES_PAGE_URL = "https://fred.stlouisfed.org/series/{series}"

FIXTURE_DIR = Path("tests/fixtures")


# --------------------------------------------------------------------------
# FRED v2 helpers
# --------------------------------------------------------------------------


def _parse_json(body: bytes):
    try:
        return json.loads(body.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return None


def _step_back(cursor_date: str, days: int) -> str:
    day = dt.date.fromisoformat(cursor_date) - dt.timedelta(days=days)
    return day.isoformat()


def v2_window(rec, name, release_id, series, cursor_date, limit, *, step_days=7, parity=False):
    """Fetch one v2 window starting at ``series,cursor_date``.

    On HTTP 400 (invalid cursor) steps the cursor date back ``step_days`` days and
    tries again, at most 3 cursor dates in all. The first try is recorded under
    ``name``, later ones under ``name_try2`` and ``name_try3``. Returns
    ``(fetch, entry, cursor_used)`` where ``entry`` is the ``series`` element for
    ``series`` (filtered; the response can run into the next series) or None.
    """
    cursor = cursor_date
    result, used = None, cursor_date
    for attempt in range(1, 4):
        suffix = "" if attempt == 1 else f"_try{attempt}"
        used = cursor
        result = rec.fetch(
            f"{name}{suffix}",
            V2_URL,
            "json",
            params={
                "release_id": release_id,
                "format": "json",
                "limit": limit,
                "next_cursor": f"{series},{cursor}",
            },
            parity=parity,
        )
        if result.status != 400:
            break
        cursor = _step_back(cursor, step_days)
    payload = _parse_json(result.body) if result.status == 200 else None
    entry = None
    if isinstance(payload, dict):
        for item in payload.get("series", []):
            if item.get("series_id") == series:
                entry = item
                break
    return result, entry, used


def _good_observations(entry):
    return [o for o in entry["observations"] if o.get("value") not in (".", None, "")]


def v2_facts(rec, series, result, entry, cursor_used, *, which, extra_meta=None):
    """Record the facts for one window: ``<series>_v2_meta`` plus latest or first."""
    low = series.lower()
    if entry is None:
        rec.fact(
            f"{low}_v2_{which}_missing",
            statement=f"No {series} series element in the v2 window; status {result.status}",
            fixture=result.fixture,
            series=series,
            status=result.status,
            cursor_used=f"{series},{cursor_used}",
        )
        return None
    release_name = None
    payload = _parse_json(result.body)
    if isinstance(payload, dict):
        release_name = (payload.get("release") or {}).get("name")
    observations = entry["observations"]
    good = _good_observations(entry)
    dots = [o["date"] for o in observations if o.get("value") == "."]
    if which == "latest":
        rec.fact(
            f"{low}_v2_meta",
            statement=f"Series metadata for {series} as printed by the FRED API v2",
            fixture=result.fixture,
            series=series,
            title=entry.get("title"),
            units=entry.get("units"),
            frequency=entry.get("frequency"),
            seasonal_adjustment=entry.get("seasonal_adjustment"),
            last_updated=entry.get("last_updated"),
            copyright_id=entry.get("copyright_id"),
            release_name=release_name,
            **(extra_meta or {}),
        )
    if good:
        pick = good[-1] if which == "latest" else good[0]
        rec.fact(
            f"{low}_v2_{which}",
            statement=(
                f"{'Latest' if which == 'latest' else 'Earliest'} non-missing {series} "
                "observation in the recorded v2 window, value as published"
            ),
            fixture=result.fixture,
            value_as_published=pick["value"],
            series=series,
            date=pick["date"],
            window_dates=[o["date"] for o in observations],
            missing_dates_in_window=dots,
            cursor_used=f"{series},{cursor_used}",
            **(extra_meta or {}),
        )
    else:
        rec.fact(
            f"{low}_v2_{which}",
            statement=f"No non-missing {series} observation in the recorded v2 window",
            fixture=result.fixture,
            series=series,
            window_dates=[o["date"] for o in observations],
            missing_dates_in_window=dots,
            cursor_used=f"{series},{cursor_used}",
        )
    return entry


# --------------------------------------------------------------------------
# Part tracer
# --------------------------------------------------------------------------


def part_tracer() -> int:
    with recorder.Recorder("fred") as rec:
        result, entry, used = v2_window(
            rec, "v2_rel20_walcl_recent", 20, "WALCL", "2026-10-21", 6, parity=True
        )
        if result.status != 200 or entry is None:
            print(f"SELF-CHECK FAILED: status {result.status}, WALCL entry {entry is not None}")
            return 1
        v2_facts(rec, "WALCL", result, entry, used, which="latest")
    return tracer_self_check()


def tracer_self_check() -> int:
    evidence = recorder.load_evidence("fred")
    for kind, name in (
        ("call", "v2_rel20_walcl_recent"),
        ("parity", "v2_rel20_walcl_recent"),
        ("fact", "walcl_v2_meta"),
        ("fact", "walcl_v2_latest"),
    ):
        if ("fred", kind, name) not in evidence:
            print(f"SELF-CHECK FAILED: no {kind} record named {name}")
            return 1
    parity = evidence[("fred", "parity", "v2_rel20_walcl_recent")]
    latest = evidence[("fred", "fact", "walcl_v2_latest")]
    print(
        "parity httpx vs httpx2: "
        f"status={parity['status']} match_body={parity['match_body']} "
        f"match_headers={parity['match_headers']} differences={parity['differences']}"
    )
    print(f"WALCL latest {latest.get('date')} = {latest.get('value_as_published')}")
    print("SELF-CHECK OK")
    return 0


# --------------------------------------------------------------------------


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--part", choices=("tracer", "v2", "alfred", "all"), default="all")
    args = parser.parse_args(argv)
    status = 0
    try:
        if args.part in ("tracer", "all"):
            status = part_tracer() or status
        if args.part in ("v2", "all"):
            status = part_v2() or status
        if args.part in ("alfred", "all"):
            status = part_alfred() or status
    except recorder.HostDenied as exc:
        print(f"STOP: {exc}. Host policy denial; report to the orchestrator, do not route around it.")
        return 3
    return status


def part_v2() -> int:  # filled in by the next task
    raise NotImplementedError


def part_alfred() -> int:  # filled in by the next task
    raise NotImplementedError


if __name__ == "__main__":
    sys.exit(main())
