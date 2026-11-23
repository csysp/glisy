"""Open the append-only vintage store: SQLite floor, pragmas, schema, guard-trigger check (D-06, D-29).

Every process that touches the store (``gli run``, ``verify``, ``status``, the API) goes through
:func:`open_store`. It refuses a system SQLite below 3.51.3 (the WAL-reset corruption fix) unless the
caller sets ``allow_old_sqlite``, in which case it opens and logs a WARNING. It sets
``recursive_triggers=ON`` so the replace form of insert fires the delete guard, and it compares every
guard trigger in ``sqlite_master`` with the shipped DDL so a trigger dropped or edited out of band is
named, not silently accepted. Triggers are tamper evidence, not security.
"""

from __future__ import annotations

import contextlib
import functools
import itertools
import logging
import sqlite3
from collections.abc import Iterator
from importlib import resources
from pathlib import Path

SQLITE_FLOOR = (3, 51, 3)
SCHEMA_VERSION = 1
BUSY_TIMEOUT_MS = 5000

_log = logging.getLogger("gli.store")
_savepoints = itertools.count(1)


class StoreError(Exception):
    """The store cannot be opened or a write was refused. The message never carries a secret."""


def schema_sql() -> str:
    """The shipped DDL (package data)."""
    return resources.files("gli.store").joinpath("schema.sql").read_text(encoding="utf-8")


def _version_text(info: tuple[int, ...]) -> str:
    return ".".join(str(part) for part in info)


def _check_floor(allow_old_sqlite: bool) -> None:
    info = tuple(sqlite3.sqlite_version_info)
    if info >= SQLITE_FLOOR:
        return
    found = _version_text(info)
    floor = _version_text(SQLITE_FLOOR)
    if not allow_old_sqlite:
        raise StoreError(
            f"system SQLite {found} is below the required {floor} (WAL-reset corruption bug); "
            "use a newer SQLite or set the explicit override"
        )
    _log.warning("opening the store with SQLite %s, below the required %s (override set)", found, floor)


def _normalise(sql: str) -> str:
    return " ".join(sql.split())


@functools.lru_cache(maxsize=1)
def expected_guard_triggers() -> dict[str, str]:
    """Trigger name to normalised CREATE text, derived by building the shipped DDL in memory."""
    con = sqlite3.connect(":memory:", isolation_level=None)
    try:
        con.executescript(schema_sql())
        rows = con.execute("SELECT name, sql FROM sqlite_master WHERE type = 'trigger'").fetchall()
    finally:
        con.close()
    return {name: _normalise(sql) for name, sql in rows}


def guard_trigger_problems(con: sqlite3.Connection) -> list[str]:
    """Name every guard trigger that is missing or whose SQL differs from the shipped DDL."""
    found = {
        name: _normalise(sql)
        for name, sql in con.execute("SELECT name, sql FROM sqlite_master WHERE type = 'trigger'")
    }
    problems: list[str] = []
    for name, sql in sorted(expected_guard_triggers().items()):
        if name not in found:
            problems.append(f"guard trigger missing: {name}")
        elif found[name] != sql:
            problems.append(f"guard trigger altered: {name}")
    return problems


def assert_guard_triggers(con: sqlite3.Connection) -> None:
    problems = guard_trigger_problems(con)
    if problems:
        raise StoreError("append-only guards damaged: " + "; ".join(problems))


def open_store(
    path: str | Path,
    *,
    allow_old_sqlite: bool = False,
    readonly: bool = False,
    check_triggers: bool = True,
    busy_timeout_ms: int = BUSY_TIMEOUT_MS,
) -> sqlite3.Connection:
    """Open (and on first write-open create) the store at ``path``.

    ``check_triggers=False`` lets ``gli verify`` open a damaged store so it can report the damage.
    Readonly opens ``mode=ro`` with ``query_only`` and never creates or migrates anything.
    """
    _check_floor(allow_old_sqlite)
    target = Path(path)
    if readonly:
        if not target.is_file():
            raise StoreError(f"store not found: {target}")
        con = sqlite3.connect(f"{target.resolve().as_uri()}?mode=ro", uri=True, isolation_level=None)
    else:
        con = sqlite3.connect(str(target), isolation_level=None)
    try:
        con.execute(f"PRAGMA busy_timeout={int(busy_timeout_ms)}")
        if not readonly:
            mode = con.execute("PRAGMA journal_mode=WAL").fetchone()[0]
            if str(mode).lower() != "wal":
                raise StoreError(f"could not enable WAL (journal_mode={mode})")
        con.execute("PRAGMA foreign_keys=ON")
        con.execute("PRAGMA recursive_triggers=ON")
        con.execute("PRAGMA synchronous=FULL")
        if readonly:
            con.execute("PRAGMA query_only=1")
        version = int(con.execute("PRAGMA user_version").fetchone()[0])
        if version == 0:
            if readonly:
                raise StoreError(f"store is not initialised: {target}")
            con.executescript(schema_sql())
        elif version != SCHEMA_VERSION:
            raise StoreError(f"unsupported store schema version {version} (expected {SCHEMA_VERSION})")
        if check_triggers:
            assert_guard_triggers(con)
    except BaseException:
        con.close()
        raise
    return con


@contextlib.contextmanager
def transaction(con: sqlite3.Connection) -> Iterator[sqlite3.Connection]:
    """``BEGIN IMMEDIATE`` ... commit, or rollback on any exception.

    Inside an open transaction it nests as a savepoint, so writer functions compose.
    """
    if con.in_transaction:
        name = f"gli_sp_{next(_savepoints)}"
        con.execute(f"SAVEPOINT {name}")
        try:
            yield con
        except BaseException:
            con.execute(f"ROLLBACK TO {name}")
            con.execute(f"RELEASE {name}")
            raise
        con.execute(f"RELEASE {name}")
        return
    con.execute("BEGIN IMMEDIATE")
    try:
        yield con
    except BaseException:
        con.execute("ROLLBACK")
        raise
    con.execute("COMMIT")
