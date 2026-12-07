"""Append-only write functions for the vintage store.

Rules (04-RESEARCH.md, "Idempotence rules"):

* Every function takes the connection first, uses parameterised SQL only, and issues no
  conflict-resolution clause. Existence is checked first; the guard triggers are the second
  layer, not the plan.
* Functions that read then write run inside the caller's transaction, or open their own
  ``BEGIN IMMEDIATE`` when none is open, so check-then-insert is safe under the single
  writer lock.
* An observation is stored only when its value differs from the latest visible row, never
  as NULL for a first-seen blank, and a fallback row is never stored for a date that
  already has a primary or manual row.
"""

from __future__ import annotations

import hashlib
import json
import math
import sqlite3
import zlib
from collections.abc import Iterable, Iterator, Mapping, Sequence
from contextlib import contextmanager
from typing import Any

from gli.store.db import transaction

_STRONG_ROLES = ("primary", "manual")

PRINT_COLUMNS = (
    "kind",
    "ref_period",
    "revision",
    "origin",
    "vintage_basis",
    "asof_date",
    "obs_hwm",
    "known_at_cutoff",
    "vintage_policy",
    "methodology_hash",
    "inputs_hash",
    "score",
    "band",
    "degraded",
    "fresh_weight_share",
    "result_json",
    "run_id",
    "code_version",
    "created_at",
)

SERIES_DIGEST_COLUMNS = (
    "series_id",
    "n_rows",
    "first_obs",
    "last_obs",
    "max_known_at",
    "max_obs_id",
    "series_digest",
    "source_keys",
)


@contextmanager
def _atomic(conn: sqlite3.Connection) -> Iterator[sqlite3.Connection]:
    """Use the caller's open transaction, or open one for the duration of the call."""
    if conn.in_transaction:
        yield conn
    else:
        with transaction(conn):
            yield conn


def _rowid(cur: sqlite3.Cursor) -> int:
    """``lastrowid`` of an INSERT; it is never None right after a successful INSERT."""
    if cur.lastrowid is None:
        raise RuntimeError("INSERT produced no rowid")
    return cur.lastrowid


def _clean_value(value: Any) -> float | None:
    """NaN and None become NULL; everything else is a float (REAL round-trips exactly)."""
    if value is None:
        return None
    number = float(value)
    return None if math.isnan(number) else number


# ---------------------------------------------------------------------------
# store_meta, methodology, raw_payload
# ---------------------------------------------------------------------------


def set_meta_once(conn: sqlite3.Connection, key: str, value: str, *, now: str) -> bool:
    """Write a meta fact once. Returns False (and writes nothing) if the key exists."""
    with _atomic(conn):
        if conn.execute("SELECT 1 FROM store_meta WHERE key = ?", (key,)).fetchone():
            return False
        conn.execute(
            "INSERT INTO store_meta (key, value, written_at) VALUES (?, ?, ?)",
            (key, value, now),
        )
    return True


def store_methodology(
    conn: sqlite3.Connection, *, version: str, sha256: str, body: bytes, now: str
) -> bool:
    """Store the exact methodology file bytes once. Returns False if already stored."""
    digest = hashlib.sha256(body).hexdigest()
    if digest != sha256:
        raise ValueError("methodology body does not match its sha256")
    with _atomic(conn):
        if conn.execute("SELECT 1 FROM methodology WHERE sha256 = ?", (sha256,)).fetchone():
            return False
        conn.execute(
            "INSERT INTO methodology (sha256, version, body, stored_at) VALUES (?, ?, ?, ?)",
            (sha256, version, body, now),
        )
    return True


def store_payload(
    conn: sqlite3.Connection, body: bytes, content_type: str | None, *, now: str
) -> str:
    """Store decoded response bytes zlib-compressed, deduplicated by SHA-256 of the bytes."""
    digest = hashlib.sha256(body).hexdigest()
    with _atomic(conn):
        if not conn.execute("SELECT 1 FROM raw_payload WHERE sha256 = ?", (digest,)).fetchone():
            conn.execute(
                "INSERT INTO raw_payload (sha256, body, size, content_type, stored_at) "
                "VALUES (?, ?, ?, ?, ?)",
                (digest, zlib.compress(body, 9), len(body), content_type, now),
            )
    return digest


# ---------------------------------------------------------------------------
# run, run_connector, source_fetch
# ---------------------------------------------------------------------------


def begin_run(conn: sqlite3.Connection, *, trigger: str, now: str, code_version: str) -> int:
    with _atomic(conn):
        cur = conn.execute(
            'INSERT INTO run ("trigger", started_at, code_version) VALUES (?, ?, ?)',
            (trigger, now, code_version),
        )
    return _rowid(cur)


def finish_run(
    conn: sqlite3.Connection,
    run_id: int,
    *,
    status: str,
    report_json: str | None,
    now: str,
) -> None:
    """Close a run. A run can be finished once; a second call is refused by the store."""
    with _atomic(conn):
        cur = conn.execute(
            "UPDATE run SET finished_at = ?, status = ?, report_json = ? WHERE run_id = ?",
            (now, status, report_json, run_id),
        )
        if cur.rowcount != 1:
            raise LookupError(f"run {run_id} not found")


def record_connector(
    conn: sqlite3.Connection,
    *,
    run_id: int,
    connector: str,
    status: str,
    detail: str | None,
    started_at: str,
    finished_at: str,
) -> int:
    with _atomic(conn):
        cur = conn.execute(
            "INSERT INTO run_connector "
            "(run_id, connector, status, detail, started_at, finished_at) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (run_id, connector, status, detail, started_at, finished_at),
        )
    return _rowid(cur)


def record_fetch(
    conn: sqlite3.Connection,
    *,
    run_id: int | None,
    connector: str,
    connector_version: str,
    source_key: str,
    route: str,
    request_redacted: str,
    fetched_at: str,
    http_status: int | None,
    payload_sha256: str | None,
    parse_ok: bool,
    rows_seen: int,
    rows_new: int,
    error_code: str | None,
    error_redacted: str | None,
    origin: str,
) -> int:
    with _atomic(conn):
        cur = conn.execute(
            "INSERT INTO source_fetch (run_id, connector, connector_version, source_key, route, "
            "request_redacted, fetched_at, http_status, payload_sha256, parse_ok, rows_seen, "
            "rows_new, error_code, error_redacted, origin) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                run_id,
                connector,
                connector_version,
                source_key,
                route,
                request_redacted,
                fetched_at,
                http_status,
                payload_sha256,
                1 if parse_ok else 0,
                rows_seen,
                rows_new,
                error_code,
                error_redacted,
                origin,
            ),
        )
    return _rowid(cur)


# ---------------------------------------------------------------------------
# observations
# ---------------------------------------------------------------------------


def _latest_by_date(
    conn: sqlite3.Connection, series_id: str, lo: str, hi: str
) -> tuple[dict[str, tuple[float | None, str]], set[str]]:
    """Latest visible (value, role) per date for one series, plus dates holding a strong row.

    "Latest" is the same ordering the snapshot uses: known_at, then obs_id, descending.
    """
    latest: dict[str, tuple[float | None, str]] = {}
    for obs_date, value, role in conn.execute(
        "SELECT obs_date, value, role FROM ("
        "  SELECT obs_date, value, role, "
        "         ROW_NUMBER() OVER (PARTITION BY obs_date ORDER BY known_at DESC, obs_id DESC) rn "
        "  FROM observation WHERE series_id = ? AND obs_date >= ? AND obs_date <= ?"
        ") WHERE rn = 1",
        (series_id, lo, hi),
    ):
        latest[obs_date] = (value, role)
    strong = {
        row[0]
        for row in conn.execute(
            "SELECT DISTINCT obs_date FROM observation "
            "WHERE series_id = ? AND obs_date >= ? AND obs_date <= ? "
            "AND role IN ('primary', 'manual')",
            (series_id, lo, hi),
        )
    }
    return latest, strong


def new_observation_rows(
    conn: sqlite3.Connection, rows: Iterable[Mapping[str, Any]]
) -> list[dict[str, Any]]:
    """Keep only the rows the store should record, in input order.

    Each row has series_id, obs_date, value, known_at, vintage_kind, role, source_key and
    optionally flag. A row is kept when its value differs from the latest visible row for
    that (series, date), or when that latest row is a fallback and the new row is primary
    or manual (provenance upgrade). A NULL row is kept only as a withdrawal after a real
    value. A fallback row is dropped when a primary or manual row exists for the date.
    Rows earlier in the same batch count as already stored.
    """
    batch = [dict(row) for row in rows]
    by_series: dict[str, list[dict[str, Any]]] = {}
    for row in batch:
        by_series.setdefault(row["series_id"], []).append(row)

    kept_ids: set[int] = set()
    for series_id, series_rows in by_series.items():
        dates = [r["obs_date"] for r in series_rows]
        latest, strong = _latest_by_date(conn, series_id, min(dates), max(dates))
        for row in series_rows:
            date = row["obs_date"]
            role = row["role"]
            value = _clean_value(row.get("value"))
            if role == "fallback" and date in strong:
                continue
            current = latest.get(date)
            if current is None:
                if value is None:
                    continue
                keep = True
            else:
                current_value, current_role = current
                if value is None:
                    keep = current_value is not None
                elif current_value is None:
                    keep = True
                elif value != current_value:
                    keep = True
                else:
                    keep = current_role == "fallback" and role in _STRONG_ROLES
            if keep:
                kept_ids.add(id(row))
                latest[date] = (value, role)
                if role in _STRONG_ROLES:
                    strong.add(date)
    return [row for row in batch if id(row) in kept_ids]


def insert_observations(
    conn: sqlite3.Connection,
    rows: Iterable[Mapping[str, Any]],
    *,
    fetch_id: int,
    recorded_at: str,
) -> int:
    """Insert the rows the store should record (see ``new_observation_rows``); returns the count.

    Filtering happens here too, so a caller that forgot it still cannot store a duplicate,
    a first-seen blank or a shadowed fallback row. The filter is idempotent.
    """
    with _atomic(conn):
        accepted = new_observation_rows(conn, rows)
        conn.executemany(
            "INSERT INTO observation (series_id, obs_date, value, known_at, recorded_at, "
            "vintage_kind, role, fetch_id, source_key, flag) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            [
                (
                    r["series_id"],
                    r["obs_date"],
                    _clean_value(r.get("value")),
                    r["known_at"],
                    recorded_at,
                    r["vintage_kind"],
                    r["role"],
                    fetch_id,
                    r["source_key"],
                    r.get("flag"),
                )
                for r in accepted
            ],
        )
    return len(accepted)


# ---------------------------------------------------------------------------
# prints
# ---------------------------------------------------------------------------


def print_exists(
    conn: sqlite3.Connection,
    *,
    kind: str,
    ref_period: str,
    revision: int,
    methodology_hash: str,
    inputs_hash: str,
) -> int | None:
    row = conn.execute(
        "SELECT print_id FROM print WHERE kind = ? AND ref_period = ? AND revision = ? "
        "AND methodology_hash = ? AND inputs_hash = ?",
        (kind, ref_period, revision, methodology_hash, inputs_hash),
    ).fetchone()
    return None if row is None else int(row[0])


def next_revision(conn: sqlite3.Connection, *, kind: str, ref_period: str, origin: str) -> int:
    """The next revision number for (kind, ref_period, origin); the first one is 1."""
    row = conn.execute(
        "SELECT MAX(revision) FROM print WHERE kind = ? AND ref_period = ? AND origin = ?",
        (kind, ref_period, origin),
    ).fetchone()
    return 1 if row is None or row[0] is None else int(row[0]) + 1


def _source_keys_text(value: Any) -> str:
    if isinstance(value, str):
        return value
    return json.dumps(sorted(str(v) for v in value), separators=(",", ":"))


def insert_print(
    conn: sqlite3.Connection,
    row: Mapping[str, Any],
    series_rows: Sequence[Mapping[str, Any]],
) -> int | None:
    """Insert one print and its per-series digest rows; None when the print already exists."""
    with _atomic(conn):
        existing = print_exists(
            conn,
            kind=row["kind"],
            ref_period=row["ref_period"],
            revision=row["revision"],
            methodology_hash=row["methodology_hash"],
            inputs_hash=row["inputs_hash"],
        )
        if existing is not None:
            return None
        values = [row.get(col) for col in PRINT_COLUMNS]
        values[PRINT_COLUMNS.index("degraded")] = 1 if row["degraded"] else 0
        values[PRINT_COLUMNS.index("score")] = float(row["score"])
        placeholders = ", ".join("?" for _ in PRINT_COLUMNS)
        cur = conn.execute(
            f"INSERT INTO print ({', '.join(PRINT_COLUMNS)}) VALUES ({placeholders})",
            values,
        )
        print_id = _rowid(cur)
        conn.executemany(
            "INSERT INTO print_series (print_id, series_id, n_rows, first_obs, last_obs, "
            "max_known_at, max_obs_id, series_digest, source_keys) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            [
                (
                    print_id,
                    s["series_id"],
                    s["n_rows"],
                    s.get("first_obs"),
                    s.get("last_obs"),
                    s.get("max_known_at"),
                    s.get("max_obs_id"),
                    s["series_digest"],
                    _source_keys_text(s["source_keys"]),
                )
                for s in series_rows
            ],
        )
    return print_id
