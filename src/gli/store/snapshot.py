"""Replayable input snapshots over the vintage store (D-08, D-20).

A snapshot is ``(hwm, cutoff, policy)``: per series and date, the row with the latest ``known_at``
(ties by the greatest id) among rows with ``id <= hwm`` that the policy lets through. The high-water
mark bounds replay, so rows appended later never change an earlier snapshot. Two policies:

* ``POLICY_LIVE``: every row with ``known_at <= cutoff``.
* ``POLICY_BACKFILL``: vintage-controlled (``pit``) series obey ``pit_cutoff`` (the as-of date),
  snapshot-only series obey ``cutoff`` (the run time), the two-bound rule of research section 1.
"""

from __future__ import annotations

import hashlib
import sqlite3
from typing import Any

import pandas as pd

from gli.store.writer import check_timestamp

POLICY_LIVE = "known_at<=cutoff"
POLICY_BACKFILL = "pit:known_at<=asof;snapshot:known_at<=cutoff"
POLICIES = (POLICY_LIVE, POLICY_BACKFILL)

# One predicate serves the outer row and the "latest row" subquery: pit rows are bounded by :pit,
# every other row by :cut (for the live policy :pit equals :cut).
_VISIBLE = "{a}.id <= :hwm AND {a}.known_at <= CASE {a}.vintage_kind WHEN 'pit' THEN :pit ELSE :cut END"
_ROWS = (
    "SELECT o.series_id, o.obs_date, o.value, o.value_text, o.known_at, o.flags FROM observation o "
    "WHERE " + _VISIBLE.format(a="o") + " AND o.id = ("
    "SELECT o2.id FROM observation o2 WHERE o2.series_id = o.series_id AND o2.obs_date = o.obs_date AND "
    + _VISIBLE.format(a="o2")
    + " ORDER BY o2.known_at DESC, o2.id DESC LIMIT 1) "
    "ORDER BY o.series_id, o.obs_date"
)


def max_observation_id(con: sqlite3.Connection) -> int:
    """The high-water mark: the greatest observation id stored (0 for an empty store)."""
    return int(con.execute("SELECT COALESCE(MAX(id), 0) FROM observation").fetchone()[0])


def _params(hwm: int, cutoff: str, policy: str, pit_cutoff: str | None) -> dict[str, Any]:
    if policy not in POLICIES:
        raise ValueError(f"unknown snapshot policy {policy!r}")
    check_timestamp(cutoff, "cutoff")
    if policy == POLICY_BACKFILL:
        if pit_cutoff is None:
            raise ValueError("the backfill policy needs pit_cutoff")
        check_timestamp(pit_cutoff, "pit_cutoff")
        pit = pit_cutoff
    else:
        pit = cutoff
    return {"hwm": int(hwm), "cut": cutoff, "pit": pit}


def _visible_rows(
    con: sqlite3.Connection, hwm: int, cutoff: str, policy: str, pit_cutoff: str | None
) -> list[tuple[Any, ...]]:
    return con.execute(_ROWS, _params(hwm, cutoff, policy, pit_cutoff)).fetchall()


def snapshot(
    con: sqlite3.Connection,
    *,
    hwm: int,
    cutoff: str,
    policy: str,
    pit_cutoff: str | None = None,
) -> pd.DataFrame:
    """The visible rows as a frame with columns ``series_id``, ``obs_date``, ``value``.

    Id columns are object dtype (pandas 3 would otherwise return a string dtype from SQL).
    """
    rows = _visible_rows(con, hwm, cutoff, policy, pit_cutoff)
    frame = pd.DataFrame(
        {
            "series_id": pd.Series([r[0] for r in rows], dtype=object),
            "obs_date": pd.Series([r[1] for r in rows], dtype=object),
            "value": pd.Series([r[2] for r in rows], dtype="float64"),
        }
    )
    return frame


def flagged_series(
    con: sqlite3.Connection,
    *,
    hwm: int,
    cutoff: str,
    policy: str,
    pit_cutoff: str | None = None,
    prefix: str = "fallback:",
) -> dict[str, list[str]]:
    """Series whose visible rows carry a flag starting with ``prefix``, with those flags.

    ``flags`` is comma-separated text; a flag looks like ``fallback:bis``.
    """
    found: dict[str, set[str]] = {}
    for row in _visible_rows(con, hwm, cutoff, policy, pit_cutoff):
        flags = row[5]
        if not flags:
            continue
        for flag in str(flags).split(","):
            flag = flag.strip()
            if flag.startswith(prefix):
                found.setdefault(row[0], set()).add(flag)
    return {series: sorted(flags) for series, flags in sorted(found.items())}


def series_digests(
    con: sqlite3.Connection,
    *,
    hwm: int,
    cutoff: str,
    policy: str,
    pit_cutoff: str | None = None,
) -> list[dict[str, Any]]:
    """Per series: ``series_id``, ``n_rows``, ``max_known_at`` and ``digest``.

    The digest is SHA-256 over the canonical ``obs_date,value_text`` lines of the snapshot rows in date
    order, so one changed value changes exactly that series' digest.
    """
    hashes: dict[str, Any] = {}
    counts: dict[str, int] = {}
    latest: dict[str, str] = {}
    for series_id, obs_date, _value, value_text, known_at, _flags in _visible_rows(
        con, hwm, cutoff, policy, pit_cutoff
    ):
        if series_id not in hashes:
            hashes[series_id] = hashlib.sha256()
            counts[series_id] = 0
            latest[series_id] = known_at
        hashes[series_id].update(f"{obs_date},{value_text}\n".encode())
        counts[series_id] += 1
        latest[series_id] = max(latest[series_id], known_at)
    return [
        {
            "series_id": series_id,
            "n_rows": counts[series_id],
            "max_known_at": latest[series_id],
            "digest": hashes[series_id].hexdigest(),
        }
        for series_id in sorted(hashes)
    ]
