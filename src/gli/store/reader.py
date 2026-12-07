"""Read side of the vintage store: one snapshot query for compute, verify and replay (D-02).

The snapshot returns the latest visible value per (series, date): the row with the
greatest ``known_at`` then ``obs_id`` among rows with ``obs_id`` at or below the
high-water mark. Policies:

* ``strict``: only rows with ``known_at`` at or before the cutoff are visible.
* ``us_pit``: series named in ``pit_series`` see only point-in-time rows known by the
  cutoff; every other series is read as under ``latest``.
* ``latest``: the high-water mark alone limits visibility.

A winning NULL value means the source withdrew the value, so that date is omitted.
Timestamps are compared as text, so ``known_at`` and ``cutoff`` use the same
``YYYY-MM-DDTHH:MM:SSZ`` form.
"""

from __future__ import annotations

import sqlite3
from collections.abc import Iterable
from typing import Any

import pandas as pd

SNAPSHOT_COLUMNS = ["series_id", "obs_date", "value", "source_key", "role", "obs_id", "known_at"]
POLICIES = ("strict", "latest", "us_pit")


def _dicts(cursor: sqlite3.Cursor) -> list[dict[str, Any]]:
    names = [d[0] for d in cursor.description]
    return [dict(zip(names, row, strict=True)) for row in cursor.fetchall()]


def snapshot(
    conn: sqlite3.Connection,
    *,
    hwm: int,
    policy: str,
    asof_date: str,
    cutoff: str | None = None,
    pit_series: Iterable[str] = (),
) -> pd.DataFrame:
    """The latest visible value per series and date under the stored vintage link."""
    if policy not in POLICIES:
        raise ValueError(f"unknown vintage policy {policy!r}")
    if policy in ("strict", "us_pit") and cutoff is None:
        raise ValueError(f"policy {policy!r} needs a known_at cutoff")

    where = ["obs_id <= ?", "obs_date <= ?"]
    params: list[Any] = [int(hwm), asof_date]
    if policy == "strict":
        where.append("known_at <= ?")
        params.append(cutoff)
    elif policy == "us_pit":
        pit = sorted(set(pit_series))
        if pit:
            marks = ", ".join("?" for _ in pit)
            where.append(
                f"(series_id NOT IN ({marks}) OR (vintage_kind = 'pit' AND known_at <= ?))"
            )
            params.extend(pit)
            params.append(cutoff)
    sql = (
        "SELECT series_id, obs_date, value, source_key, role, obs_id, known_at FROM ("
        "  SELECT series_id, obs_date, value, source_key, role, obs_id, known_at, "
        "         ROW_NUMBER() OVER (PARTITION BY series_id, obs_date "
        "                            ORDER BY known_at DESC, obs_id DESC) AS rn "
        "  FROM observation WHERE " + " AND ".join(where) + " "
        ") WHERE rn = 1 AND value IS NOT NULL ORDER BY series_id, obs_date"
    )
    rows = conn.execute(sql, params).fetchall()
    frame = pd.DataFrame(rows, columns=SNAPSHOT_COLUMNS)
    frame["value"] = frame["value"].astype("float64")
    return frame


def max_obs_id(conn: sqlite3.Connection) -> int:
    row = conn.execute("SELECT MAX(obs_id) FROM observation").fetchone()
    return 0 if row is None or row[0] is None else int(row[0])


def recent_values(conn: sqlite3.Connection, series_id: str, n: int) -> list[tuple[str, float]]:
    """The newest ``n`` latest-visible (obs_date, value) pairs of one series, newest first."""
    rows = conn.execute(
        "SELECT obs_date, value FROM ("
        "  SELECT obs_date, value, "
        "         ROW_NUMBER() OVER (PARTITION BY obs_date ORDER BY known_at DESC, obs_id DESC) rn "
        "  FROM observation WHERE series_id = ?"
        ") WHERE rn = 1 AND value IS NOT NULL ORDER BY obs_date DESC LIMIT ?",
        (series_id, int(n)),
    ).fetchall()
    return [(r[0], r[1]) for r in rows]


def get_meta(conn: sqlite3.Connection, key: str) -> str | None:
    row = conn.execute("SELECT value FROM store_meta WHERE key = ?", (key,)).fetchone()
    return None if row is None else row[0]


def prints(
    conn: sqlite3.Connection, *, origin: str | None = None, kind: str | None = None
) -> list[dict[str, Any]]:
    """Every print row (all columns) in storage order, optionally filtered."""
    where: list[str] = []
    params: list[Any] = []
    if origin is not None:
        where.append("origin = ?")
        params.append(origin)
    if kind is not None:
        where.append("kind = ?")
        params.append(kind)
    sql = "SELECT * FROM print"
    if where:
        sql += " WHERE " + " AND ".join(where)
    sql += " ORDER BY print_id"
    return _dicts(conn.execute(sql, params))


def print_row(conn: sqlite3.Connection, print_id: int) -> dict[str, Any] | None:
    rows = _dicts(conn.execute("SELECT * FROM print WHERE print_id = ?", (print_id,)))
    return rows[0] if rows else None


def print_series_rows(conn: sqlite3.Connection, print_id: int) -> list[dict[str, Any]]:
    return _dicts(
        conn.execute(
            "SELECT * FROM print_series WHERE print_id = ? ORDER BY series_id", (print_id,)
        )
    )


def last_ok_fetch(conn: sqlite3.Connection, connector: str) -> dict[str, Any] | None:
    """The newest fetch of ``connector`` that parsed and was stored (not a failed or quarantined one)."""
    rows = _dicts(
        conn.execute(
            "SELECT * FROM source_fetch WHERE connector = ? AND parse_ok = 1 ORDER BY fetch_id DESC LIMIT 1",
            (connector,),
        )
    )
    return rows[0] if rows else None


def last_fetch(conn: sqlite3.Connection, connector: str) -> dict[str, Any] | None:
    rows = _dicts(
        conn.execute(
            "SELECT * FROM source_fetch WHERE connector = ? ORDER BY fetch_id DESC LIMIT 1",
            (connector,),
        )
    )
    return rows[0] if rows else None
