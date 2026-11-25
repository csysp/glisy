"""Connection discipline for the vintage store (RESEARCH section 3).

One writer, opened only inside a run, with WAL, foreign keys, a busy timeout, recursive
triggers and explicit ``BEGIN IMMEDIATE`` transactions. Every other handle is read-only
(``mode=ro`` plus ``query_only``). The file is created with mode 0600 (T-4-14).

The floor ``MIN_SQLITE`` guards the WAL-reset corruption bug fixed in 3.51.3 (T-4-15). It
is asserted when a writer opens, with an explicit dev override. The store itself uses no
SQLite feature newer than 3.37.
"""

from __future__ import annotations

import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from urllib.parse import quote

from gli.store import schema

MIN_SQLITE = (3, 51, 3)
BUSY_TIMEOUT_MS = 5000


class SqliteTooOld(Exception):
    """The linked SQLite library is older than the WAL-reset fix."""


class StoreVersionError(Exception):
    """The store was written by a newer schema version than this code knows."""


def _check_sqlite_version(allow_below_floor: bool) -> None:
    found = tuple(sqlite3.sqlite_version_info)
    if found < MIN_SQLITE and not allow_below_floor:
        floor = ".".join(str(p) for p in MIN_SQLITE)
        have = ".".join(str(p) for p in found)
        raise SqliteTooOld(
            f"SQLite {have} is older than the required {floor} (WAL-reset fix); "
            "pass allow_below_floor=True for development only"
        )


def assert_sqlite_floor(*, allow_below_floor: bool = False) -> tuple[int, ...]:
    """Raise ``SqliteTooOld`` when the linked SQLite is below the floor; return the version found.

    ``gli serve`` calls this first, before it touches the store (D-01, RO-4, T-5-49).
    """
    _check_sqlite_version(allow_below_floor)
    return tuple(sqlite3.sqlite_version_info)


def _create_private_file(path: Path) -> None:
    """Create an empty database file with mode 0600 if it does not exist yet."""
    fd = os.open(path, os.O_CREAT | os.O_RDWR, 0o600)
    os.close(fd)


def open_writer(path: str | os.PathLike, *, allow_below_floor: bool = False) -> sqlite3.Connection:
    """Open (creating if needed) the store for writing and bring it to the current schema."""
    _check_sqlite_version(allow_below_floor)
    db_path = Path(path)
    _create_private_file(db_path)
    conn = sqlite3.connect(db_path, isolation_level=None)
    try:
        mode = conn.execute("PRAGMA journal_mode=WAL").fetchone()[0]
        if str(mode).lower() != "wal":
            raise RuntimeError(f"could not enable WAL journal mode (got {mode!r})")
        conn.execute("PRAGMA foreign_keys=ON")
        conn.execute(f"PRAGMA busy_timeout={BUSY_TIMEOUT_MS}")
        conn.execute("PRAGMA recursive_triggers=ON")
        conn.execute("PRAGMA synchronous=FULL")
        migrate(conn)
    except BaseException:
        conn.close()
        raise
    return conn


def open_reader(path: str | os.PathLike) -> sqlite3.Connection:
    """Open the store read-only. Refuses a missing file instead of creating one."""
    db_path = Path(path).resolve()
    if not db_path.is_file():
        raise FileNotFoundError(f"store not found: {db_path}")
    uri = f"file:{quote(str(db_path))}?mode=ro"
    conn = sqlite3.connect(uri, uri=True, isolation_level=None)
    try:
        conn.execute(f"PRAGMA busy_timeout={BUSY_TIMEOUT_MS}")
        conn.execute("PRAGMA query_only=ON")
    except BaseException:
        conn.close()
        raise
    return conn


@contextmanager
def transaction(conn: sqlite3.Connection):
    """``BEGIN IMMEDIATE`` ... ``COMMIT``, rolling back on any exception."""
    conn.execute("BEGIN IMMEDIATE")
    try:
        yield conn
    except BaseException:
        conn.execute("ROLLBACK")
        raise
    else:
        conn.execute("COMMIT")


def user_version(conn: sqlite3.Connection) -> int:
    return int(conn.execute("PRAGMA user_version").fetchone()[0])


def migrate(conn: sqlite3.Connection) -> int:
    """Apply the DDL when the store is new; refuse a store from a newer schema.

    Returns the schema version the store is at afterwards. A store at an older non-zero
    version has no migration path yet (version 1 is the first), so it is refused too.
    """
    current = user_version(conn)
    if current == schema.SCHEMA_VERSION:
        return current
    if current > schema.SCHEMA_VERSION:
        raise StoreVersionError(
            f"store schema version {current} is newer than supported {schema.SCHEMA_VERSION}"
        )
    if current != 0:
        raise StoreVersionError(f"no migration from store schema version {current}")
    with transaction(conn):
        for statement in schema.DDL:
            conn.execute(statement)
        conn.execute(f"PRAGMA user_version = {int(schema.SCHEMA_VERSION)}")
    return schema.SCHEMA_VERSION
