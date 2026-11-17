"""History census for the non-China inputs of brief phase 1 (D-06, D-07, D-25, D-26).

Run with:  uv run --group research python -I research/phase1/census_core.py

Reads ``research/phase1/inputs/*.csv`` and their provenance (every series whose id does
not start with ``cn_``; plan 02-03 owns the China files and its own census) and writes
``research/phase1/inputs/census_core.json`` before any index value exists. For each
series: first and last observation, the number of months, the months from 2003-01 that
have no usable value, documented gaps, and notes taken from the recorded fixtures. Then
the last month in which every role-input series is complete, the request count against
the plan's share and the phase cap (D-12), and the D-07 stop rule.

Rules (written once here, tested in ``tests/test_census_core.py``):

* A month has a usable value when it has at least ``MIN_OBS[frequency]`` observations:
  1 for monthly series, 4 for weekly (Wednesdays or Fridays), 15 for daily rates.
  ``us_on_rrp_opdays`` (``MIN_OBS_OVERRIDE``) is sparse by construction and is never
  reported as missing.
* ``missing_months_needed`` runs from 2003-01 for ``role == "input"`` series and from
  the series' own first month for ``variant`` and ``mode_fx`` series, to the last month
  of the series; for weekly and daily series the last month is the ragged edge of the
  pull, not a gap, and is judged by ``history_end_core`` instead.
* ``history_end_core`` is the last month in which every role-input series is complete:
  a monthly value present; weekly at least 4 observations and either an observation in
  a later month or one on the month's last Wednesday or Friday; daily at least 15 days
  and an observation in a later month.
* ``stop_rule.triggered`` is true if and only if some role-input series has a missing
  needed month (D-07). Variant and mode series are listed and never trigger it.

Research tooling, not the ``gli`` package (K36).
"""

from __future__ import annotations

import datetime as dt
import json
import sys
from collections import Counter
from pathlib import Path

_HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(_HERE))

from liqio import inputs, loaders  # noqa: E402

REPO = _HERE.parent.parent
EVIDENCE_ROOT = "research/phase1/evidence"
OWN_FAMILIES = ("fred", "nyfed", "ecb", "boj")
SHARE_LIMIT = 41
CAP = 300
FIRST_NEEDED = "2003-01"
MIN_OBS = {"monthly": 1, "weekly": 4, "daily": 15}
MIN_OBS_OVERRIDE = {"us_on_rrp_opdays": 0}
DOCUMENTED_GAP_FLAGS = ("definition_step",)
VINTAGE = "current vintage"


def months_between(first: str, last: str) -> list[str]:
    """Every ``YYYY-MM`` from ``first`` to ``last`` inclusive (empty if ``last < first``)."""
    y, m = int(first[:4]), int(first[5:])
    out = []
    while f"{y:04d}-{m:02d}" <= last:
        out.append(f"{y:04d}-{m:02d}")
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    return out


def previous_month(month: str) -> str:
    y, m = int(month[:4]), int(month[5:])
    return f"{y - 1:04d}-12" if m == 1 else f"{y:04d}-{m - 1:02d}"


def _min_obs(series_id: str, frequency: str) -> int:
    return MIN_OBS_OVERRIDE.get(series_id, MIN_OBS[frequency])


def _last_complete_month(frequency, rows, counts, minimum) -> str:
    """The last month that is complete under the ``history_end_core`` rule."""
    last_date = rows[-1][0]
    month = last_date[:7]
    if frequency == "weekly":
        day = dt.date.fromisoformat(last_date)
        edge_complete = (day + dt.timedelta(days=7)).month != day.month
        if not edge_complete:
            month = previous_month(month)
    elif frequency == "daily":
        month = previous_month(month)  # the month of the last observation is still open
    first_month = rows[0][0][:7]
    while month > first_month and counts.get(month, 0) < max(minimum, 1):
        month = previous_month(month)
    return month


def _resolve(path_text: str) -> Path:
    path = Path(path_text)
    return path if path.is_absolute() else REPO / path


def _fixture_notes(series_id, prov, rows) -> list[str]:
    """Notes computed from the recorded fixtures (skipped when a fixture is absent)."""
    notes: list[str] = []
    fixtures = [_resolve(f) for f in prov["fixtures"]]
    present = [f for f in fixtures if f.is_file()]
    if series_id.startswith("us_on_rrp") and present:
        operations = loaders.parse_nyfed_operations(present[0].read_bytes())
        counts = Counter((op.get("operationType"), op.get("term")) for op in operations)
        listing = "; ".join(f"{t} / {m} {n}" for (t, m), n in sorted(counts.items(), key=str))
        notes.append(
            f"NY Fed operations in {prov['fixtures'][0]} by type and term: {listing} "
            f"({len(operations)} in all); only 'Reverse Repo / Overnight' enters the stock"
        )
        if series_id == "us_on_rrp":
            zero = sum(1 for _, v in rows if v == "0")
            first_nonzero = next((d for d, v in rows if v != "0"), None)
            notes.append(
                f"{zero} of {len(rows)} Wednesday stocks are 0 (no overnight operation "
                f"outstanding); the first non-zero Wednesday is {first_nonzero}"
            )
        else:
            months = {d[:7] for d, _ in rows}
            empty = [m for m in months_between(max(rows[0][0][:7], FIRST_NEEDED), rows[-1][0][:7]) if m not in months]
            notes.append(
                f"operation-day totals are sparse by construction: {len(empty)} months from "
                f"{FIRST_NEEDED} to {rows[-1][0][:7]} have no overnight operation, so they have no row here"
            )
    if series_id == "ea_m2" and present:
        provisional = [
            r["TIME_PERIOD"]
            for r in loaders.parse_ecb_csv(present[0].read_text(encoding="utf-8"))
            if r.get("OBS_STATUS") == "P"
        ]
        notes.append(f"ECB OBS_STATUS=P (provisional) months in the fixture: {provisional}")
    for fixture, name in zip(fixtures, prov["fixtures"]):
        if fixture.is_file() and "/boj/" in name and name.endswith(".csv"):
            _meta, boj_rows = loaders.parse_boj_csv(fixture.read_text(encoding="utf-8"))
            nulls = [r["obs_date"] for r in boj_rows if r["value"] is None]
            notes.append(
                f"BOJ LAST_UPDATE {boj_rows[0]['last_update']} for {boj_rows[0]['series_code']} "
                f"({name}); months printed as null in the fixture: {nulls}"
            )
    return notes


def _blank_note(prov) -> list[str]:
    skipped = prov["missing_values_skipped"]
    if not skipped:
        return []
    fred = any("/fred/" in f for f in prov["fixtures"])
    word = "blank" if fred else "null or blank"
    return [f"{skipped} {word} value(s) skipped in the fixture (never filled)"]


def _gaps(prov) -> list[dict]:
    groups: dict[tuple[str, str], list[str]] = {}
    for flag in prov["flags"]:
        if flag["flag"] in DOCUMENTED_GAP_FLAGS:
            groups.setdefault((flag["flag"], flag["note"]), []).append(flag["obs_date"])
    return [
        {"months": sorted(months), "flag": name, "fill": note}
        for (name, note), months in sorted(groups.items())
    ]


def _entry(series_id: str, directory: str) -> dict:
    rows = inputs.read_series(series_id, directory=directory)
    prov = inputs.read_provenance(series_id, directory=directory)
    frequency, role = prov["frequency"], prov["role"]
    counts = Counter(d[:7] for d, _ in rows)
    minimum = _min_obs(series_id, frequency)
    first_month, last_month = rows[0][0][:7], rows[-1][0][:7]
    start = FIRST_NEEDED if role == "input" else max(first_month, FIRST_NEEDED)
    end = last_month if frequency == "monthly" else previous_month(last_month)
    needed = months_between(start, end)
    missing = [m for m in needed if counts.get(m, 0) < minimum]
    covered = [
        m for m in months_between(max(first_month, FIRST_NEEDED), last_month)
        if counts.get(m, 0) >= max(minimum, 1)
    ]
    observed = [counts.get(m, 0) for m in needed]
    gaps = _gaps(prov)
    notes = _blank_note(prov) + _fixture_notes(series_id, prov, rows)
    if gaps:
        notes.append(f"documented gap: {prov['construction']}")
    if frequency != "monthly" and minimum > 0:
        notes.append(
            f"months with fewer than {max(minimum, 1)} observation(s) are missing; "
            f"the last month ({last_month}) is the edge of the pull"
        )
    return {
        "series_id": series_id,
        "input_id": prov["input_id"],
        "role": role,
        "route_url": prov["route_url"],
        "unit": prov["unit"],
        "frequency": frequency,
        "time_basis": prov["time_basis"],
        "first": rows[0][0],
        "last": rows[-1][0],
        "count": len(rows),
        "months_covered_from_2003_01": len(covered),
        "missing_months_needed": missing,
        "documented_gaps": gaps,
        "observations_per_month_min": min(observed) if observed else 0,
        "copyright_tag": prov["copyright_tag"],
        "notes": notes,
        "_last_complete_month": _last_complete_month(frequency, rows, counts, minimum),
    }


def _count_calls(evidence_root: str, families) -> dict[str, int]:
    out = {}
    root = Path(evidence_root)
    names = families if families is not None else sorted(p.stem for p in root.glob("*.jsonl"))
    for name in names:
        path = root / f"{name}.jsonl"
        total = 0
        if path.is_file():
            for line in path.read_text(encoding="utf-8").splitlines():
                if line.strip() and json.loads(line).get("kind") == "call":
                    total += 1
        out[name] = total
    return out


def build_census(directory: str = inputs.INPUTS_DIR, evidence_root: str = EVIDENCE_ROOT, *, now=None) -> dict:
    """Build the census dict for every non-China series in ``directory``."""
    ids = [s for s in inputs.series_ids(directory=directory) if not s.startswith("cn_")]
    entries = [_entry(s, directory) for s in ids]
    role_inputs = [e for e in entries if e["role"] == "input"]
    history_end = min((e["_last_complete_month"] for e in role_inputs), default=None)
    reasons = []
    for e in role_inputs:
        months = e["missing_months_needed"]
        if months:
            shown = ", ".join(months[:12]) + (" ..." if len(months) > 12 else "")
            reasons.append(
                f"{e['series_id']}: {len(months)} needed month(s) with no usable value "
                f"(first {months[0]}, last {months[-1]}): {shown}"
            )
    for e in entries:
        e.pop("_last_complete_month")
    by_family = _count_calls(evidence_root, OWN_FAMILIES)
    stamp = now or dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    return {
        "census": "core",
        "generated_utc": stamp,
        "vintage": VINTAGE,
        "requests": {
            "total": sum(by_family.values()),
            "by_family": by_family,
            "phase_total": sum(_count_calls(evidence_root, None).values()),
            "share_limit": SHARE_LIMIT,
            "cap": CAP,
        },
        "inputs": entries,
        "history_end_core": history_end,
        "stop_rule": {"triggered": bool(reasons), "reasons": reasons},
    }


def main(argv=None) -> int:
    census = build_census()
    path = Path(inputs.INPUTS_DIR) / "census_core.json"
    path.write_bytes((json.dumps(census, indent=2, sort_keys=True) + "\n").encode("utf-8"))
    req = census["requests"]
    print(f"census_core: {len(census['inputs'])} series, history_end_core {census['history_end_core']}")
    print(f"requests: {req['total']} of {req['share_limit']} (this plan), {req['phase_total']} of {req['cap']} (phase)")
    print(f"stop_rule.triggered: {census['stop_rule']['triggered']}")
    for reason in census["stop_rule"]["reasons"]:
        print(f"  {reason}")
    if req["total"] > SHARE_LIMIT or req["phase_total"] > CAP:
        print("STOP: request share or cap exceeded")
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
