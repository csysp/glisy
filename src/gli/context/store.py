"""The context store: a small append-only SQLite file beside the main store (K176).

The file is ``context_path(db_path)``, the main database path with the suffix
``.context.db``. It has its own three tables, each guarded like the main store (no update,
no delete, no replacing insert), raw response bytes kept zlib-compressed and deduplicated by
SHA-256 (D9), and every observation carries ``known_at`` (the fetch time), so a restated
value is a new row and an earlier view stays reproducible.

Only ``gli.store.db`` helpers are used (floor check, transaction, read-only opener). The main
store schema, writer and integrity modules are never imported, and a main store handed to
``open_writer`` is refused without a byte written.
"""

from __future__ import annotations

import hashlib
import os
import sqlite3
import zlib
from collections.abc import Iterable, Iterator, Sequence
from contextlib import contextmanager
from pathlib import Path
from typing import Any

from gli.store import db as store_db

CTX_SCHEMA_VERSION = 1
CONTEXT_SUFFIX = ".context.db"
APPEND_ONLY = ("ctx_raw_payload", "ctx_fetch", "ctx_observation")

open_reader = store_db.open_reader

Finding = dict[str, Any]


class ContextStoreError(Exception):
    """The file is not a context store (a main store, a foreign file, another version)."""


_TABLES = (
    """CREATE TABLE ctx_raw_payload (
  sha256 TEXT PRIMARY KEY,
  body BLOB NOT NULL,
  size INTEGER NOT NULL,
  content_type TEXT,
  stored_at TEXT NOT NULL
) STRICT""",
    """CREATE TABLE ctx_fetch (
  fetch_id INTEGER PRIMARY KEY AUTOINCREMENT,
  series_key TEXT NOT NULL,
  request_redacted TEXT NOT NULL,
  fetched_at TEXT NOT NULL,
  http_status INTEGER,
  payload_sha256 TEXT REFERENCES ctx_raw_payload(sha256),
  parse_ok INTEGER NOT NULL CHECK (parse_ok IN (0, 1)),
  rows_seen INTEGER NOT NULL,
  rows_new INTEGER NOT NULL,
  error_code TEXT,
  error_redacted TEXT
) STRICT""",
    """CREATE TABLE ctx_observation (
  obs_id INTEGER PRIMARY KEY AUTOINCREMENT,
  series_key TEXT NOT NULL,
  obs_date TEXT NOT NULL,
  value REAL NOT NULL,
  known_at TEXT NOT NULL,
  fetch_id INTEGER NOT NULL REFERENCES ctx_fetch(fetch_id),
  basis TEXT NOT NULL
) STRICT""",
)

_INDEXES = (
    "CREATE INDEX ctx_observation_lookup ON ctx_observation (series_key, obs_date, known_at)",
)

_KEYS = {
    "ctx_raw_payload": "sha256",
    "ctx_fetch": "fetch_id",
    "ctx_observation": "obs_id",
}


def _guard_triggers(table: str) -> tuple[str, ...]:
    message = f"{table} is append-only"
    key = _KEYS[table]
    return (
        f"CREATE TRIGGER {table}_no_update BEFORE UPDATE ON {table} "
        f"BEGIN SELECT RAISE(ABORT, '{message}'); END",
        f"CREATE TRIGGER {table}_no_delete BEFORE DELETE ON {table} "
        f"BEGIN SELECT RAISE(ABORT, '{message}'); END",
        f"CREATE TRIGGER {table}_no_replace BEFORE INSERT ON {table} "
        f"WHEN EXISTS (SELECT 1 FROM {table} WHERE {key} = NEW.{key}) "
        f"BEGIN SELECT RAISE(ABORT, '{message}'); END",
    )


DDL: tuple[str, ...] = (
    *_TABLES,
    *_INDEXES,
    *(stmt for table in APPEND_ONLY for stmt in _guard_triggers(table)),
)


def context_path(db_path: str | os.PathLike) -> Path:
    """The context file that belongs to the main store at ``db_path``."""
    return Path(db_path).with_suffix(CONTEXT_SUFFIX)


# ---------------------------------------------------------------------------
# opening
# ---------------------------------------------------------------------------


def _inspect(conn: sqlite3.Connection) -> tuple[int, set[str]]:
    """(user_version, table names) read without writing anything."""
    try:
        version = int(conn.execute("PRAGMA user_version").fetchone()[0])
        names = {row[0] for row in conn.execute("SELECT name FROM sqlite_master")}
    except sqlite3.DatabaseError as exc:
        raise ContextStoreError("not a context store: the file is not a readable database") from exc
    return version, names


def open_writer(path: str | os.PathLike, *, allow_below_floor: bool = False) -> sqlite3.Connection:
    """Open (creating if needed) the context store for writing.

    A new empty file is initialised; a file already at ``CTX_SCHEMA_VERSION`` that holds the
    three context tables is accepted; anything else raises ``ContextStoreError`` and the
    file is left as found.
    """
    store_db.assert_sqlite_floor(allow_below_floor=allow_below_floor)
    file_path = Path(path)
    fd = os.open(file_path, os.O_CREAT | os.O_RDWR, 0o600)
    os.close(fd)
    conn = sqlite3.connect(file_path, isolation_level=None)
    try:
        version, names = _inspect(conn)
        fresh = version == 0 and not names
        known = version == CTX_SCHEMA_VERSION and set(APPEND_ONLY) <= names
        if not (fresh or known):
            raise ContextStoreError("not a context store: refusing to write to this file")
        mode = conn.execute("PRAGMA journal_mode=WAL").fetchone()[0]
        if str(mode).lower() != "wal":
            raise RuntimeError(f"could not enable WAL journal mode (got {mode!r})")
        conn.execute("PRAGMA foreign_keys=ON")
        conn.execute(f"PRAGMA busy_timeout={store_db.BUSY_TIMEOUT_MS}")
        conn.execute("PRAGMA recursive_triggers=ON")
        conn.execute("PRAGMA synchronous=FULL")
        if fresh:
            with store_db.transaction(conn):
                for statement in DDL:
                    conn.execute(statement)
                conn.execute(f"PRAGMA user_version = {int(CTX_SCHEMA_VERSION)}")
    except BaseException:
        conn.close()
        raise
    return conn


# ---------------------------------------------------------------------------
# writers
# ---------------------------------------------------------------------------


@contextmanager
def _atomic(conn: sqlite3.Connection) -> Iterator[sqlite3.Connection]:
    """Join the caller's transaction, or open ``BEGIN IMMEDIATE`` when none is open."""
    if conn.in_transaction:
        yield conn
    else:
        with store_db.transaction(conn):
            yield conn


def store_payload(conn: sqlite3.Connection, body: bytes, content_type: str | None, *, now: str) -> str:
    """Store decoded response bytes zlib-compressed, deduplicated by SHA-256 of the bytes."""
    digest = hashlib.sha256(body).hexdigest()
    with _atomic(conn):
        if not conn.execute("SELECT 1 FROM ctx_raw_payload WHERE sha256 = ?", (digest,)).fetchone():
            conn.execute(
                "INSERT INTO ctx_raw_payload (sha256, body, size, content_type, stored_at) "
                "VALUES (?, ?, ?, ?, ?)",
                (digest, zlib.compress(body, 9), len(body), content_type, now),
            )
    return digest


def record_fetch(
    conn: sqlite3.Connection,
    *,
    series_key: str,
    request_redacted: str,
    fetched_at: str,
    http_status: int | None,
    payload_sha256: str | None,
    parse_ok: bool,
    rows_seen: int,
    rows_new: int,
    error_code: str | None,
    error_redacted: str | None,
) -> int:
    with _atomic(conn):
        cur = conn.execute(
            "INSERT INTO ctx_fetch (series_key, request_redacted, fetched_at, http_status, "
            "payload_sha256, parse_ok, rows_seen, rows_new, error_code, error_redacted) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                series_key,
                request_redacted,
                fetched_at,
                http_status,
                payload_sha256,
                1 if parse_ok else 0,
                rows_seen,
                rows_new,
                error_code,
                error_redacted,
            ),
        )
    rowid = cur.lastrowid
    assert rowid is not None
    return int(rowid)


def _latest_values(conn: sqlite3.Connection, series_key: str, dates: Sequence[str]) -> dict[str, float]:
    """Latest visible value per date for the given dates (the main writer's window pattern)."""
    if not dates:
        return {}
    lo, hi = min(dates), max(dates)
    return {
        date: value
        for date, value in conn.execute(
            "SELECT obs_date, value FROM ("
            "  SELECT obs_date, value, "
            "         ROW_NUMBER() OVER (PARTITION BY obs_date ORDER BY known_at DESC, obs_id DESC) rn "
            "  FROM ctx_observation WHERE series_key = ? AND obs_date >= ? AND obs_date <= ?"
            ") WHERE rn = 1",
            (series_key, lo, hi),
        )
    }


def changed_rows(
    conn: sqlite3.Connection, series_key: str, rows: Iterable[tuple[str, float]]
) -> list[tuple[str, float]]:
    """The ``(obs_date, value)`` pairs that differ from the latest visible row, in input order.

    A pair equal to the latest stored value for its date is dropped (exact float comparison);
    the first value for a date is kept. A later pair for a date repeated in the batch is
    compared with the one before it.
    """
    batch = list(rows)
    latest = _latest_values(conn, series_key, [date for date, _ in batch])
    kept: list[tuple[str, float]] = []
    for date, value in batch:
        number = float(value)
        if date in latest and latest[date] == number:
            continue
        latest[date] = number
        kept.append((date, number))
    return kept


def insert_observations(
    conn: sqlite3.Connection,
    series_key: str,
    rows: Iterable[tuple[str, float]],
    *,
    fetch_id: int,
    known_at: str,
    basis: str,
) -> int:
    """Insert the pairs ``changed_rows`` keeps; returns the number inserted."""
    with _atomic(conn):
        kept = changed_rows(conn, series_key, rows)
        for date, value in kept:
            conn.execute(
                "INSERT INTO ctx_observation (series_key, obs_date, value, known_at, fetch_id, basis) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (series_key, date, value, known_at, fetch_id, basis),
            )
    return len(kept)


# ---------------------------------------------------------------------------
# readers
# ---------------------------------------------------------------------------


def visible_rows(
    conn: sqlite3.Connection, series_key: str, *, as_of: str | None = None
) -> list[tuple[str, float]]:
    """Latest visible value per date, ordered by date; ``as_of`` hides rows known later."""
    sql = (
        "SELECT obs_date, value FROM ("
        "  SELECT obs_date, value, "
        "         ROW_NUMBER() OVER (PARTITION BY obs_date ORDER BY known_at DESC, obs_id DESC) rn "
        "  FROM ctx_observation WHERE series_key = ?"
    )
    params: list[Any] = [series_key]
    if as_of is not None:
        sql += " AND known_at <= ?"
        params.append(as_of)
    sql += ") WHERE rn = 1 ORDER BY obs_date"
    return [(date, float(value)) for date, value in conn.execute(sql, params)]


def recent_values(conn: sqlite3.Connection, series_key: str, limit: int) -> list[tuple[str, float]]:
    """The newest ``limit`` visible values, newest first."""
    return list(reversed(visible_rows(conn, series_key)))[: max(int(limit), 0)]


def previous_by_date(
    conn: sqlite3.Connection, series_key: str, dates: Sequence[str]
) -> dict[str, float]:
    """Latest visible value for each of ``dates`` that already has one."""
    return _latest_values(conn, series_key, list(dates))


def last_ok_fetch_time(conn: sqlite3.Connection, series_key: str) -> str | None:
    """The newest ``fetched_at`` of a fetch that parsed, or None."""
    row = conn.execute(
        "SELECT MAX(fetched_at) FROM ctx_fetch WHERE series_key = ? AND parse_ok = 1",
        (series_key,),
    ).fetchone()
    return None if row is None or row[0] is None else str(row[0])


# ---------------------------------------------------------------------------
# integrity (a function and tests only; not wired into ``gli verify``)
# ---------------------------------------------------------------------------


def _normalise(sql: str | None) -> str:
    return " ".join((sql or "").split())


def _objects(conn: sqlite3.Connection) -> dict[tuple[str, str], tuple[str, str]]:
    found: dict[tuple[str, str], tuple[str, str]] = {}
    for kind, name, tbl_name, sql in conn.execute(
        "SELECT type, name, tbl_name, sql FROM sqlite_master WHERE name NOT LIKE 'sqlite\\_%' ESCAPE '\\'"
    ):
        found[(kind, name)] = (tbl_name, _normalise(sql))
    return found


def _expected_objects() -> dict[tuple[str, str], tuple[str, str]]:
    memory = sqlite3.connect(":memory:", isolation_level=None)
    try:
        for statement in DDL:
            memory.execute(statement)
        return _objects(memory)
    finally:
        memory.close()


def integrity_problems(conn: sqlite3.Connection) -> list[Finding]:
    """Findings (``table``, ``problem`` and, per row, ``key``) that do not trust the triggers.

    Compares ``sqlite_master`` with a store built from ``DDL`` (missing, changed and unexpected
    objects), the user version, and recomputes the SHA-256 and size of every stored payload.
    """
    expected = _expected_objects()
    live = _objects(conn)
    findings: list[Finding] = []
    for (kind, name), definition in sorted(expected.items()):
        if (kind, name) not in live:
            findings.append({"table": name, "problem": f"missing {kind}"})
        elif live[(kind, name)] != definition:
            findings.append({"table": name, "problem": "changed definition"})
    for _kind, name in sorted(set(live) - set(expected)):
        findings.append({"table": name, "problem": "unexpected object"})
    version = int(conn.execute("PRAGMA user_version").fetchone()[0])
    if version != CTX_SCHEMA_VERSION:
        findings.append(
            {"table": "(store)", "problem": f"schema version {version} differs from {CTX_SCHEMA_VERSION}"}
        )
    if ("table", "ctx_raw_payload") in live:
        for key, body, size in conn.execute("SELECT sha256, body, size FROM ctx_raw_payload ORDER BY sha256"):
            try:
                data = zlib.decompress(body)
            except (zlib.error, TypeError):
                findings.append(
                    {"table": "ctx_raw_payload", "key": key, "problem": "payload cannot be decompressed"}
                )
                continue
            if hashlib.sha256(data).hexdigest() != key:
                findings.append(
                    {"table": "ctx_raw_payload", "key": key, "problem": "payload hash differs from key"}
                )
            elif len(data) != size:
                findings.append(
                    {"table": "ctx_raw_payload", "key": key, "problem": "payload size differs from record"}
                )
    return findings
