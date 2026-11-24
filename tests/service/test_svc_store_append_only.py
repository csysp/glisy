"""Append-only proof for the vintage store (RS-1, T-4-11, T-4-12, T-4-14, T-4-15).

Triggers alone do not stop a replacing insert or a DROP (04-RESEARCH.md, Pitfall 1), so the
tests show each hole and the layer that closes it:

* UPDATE, DELETE, a replacing insert, an ignoring insert and a plain duplicate are refused
  on every history table;
* a dropped trigger, a dropped table, an altered trigger and an extra trigger are named by
  ``schema_problems``;
* a changed payload blob or methodology body is named by the hash checks.

Corruption is applied through a separate raw ``sqlite3`` connection that drops the guard
triggers first, as a careless tool or an attacker would.
"""

from __future__ import annotations

import hashlib
import re
import sqlite3
import zlib
from pathlib import Path

import pytest

from gli.store import (
    APPEND_ONLY,
    SCHEMA_VERSION,
    SqliteTooOld,
    begin_run,
    finish_run,
    insert_print,
    open_reader,
    open_writer,
    store_methodology,
    store_payload,
    transaction,
)
from gli.store import integrity, schema

T0 = "2024-01-01T00:00:00Z"
BODY = b"[methodology]\nversion = 'test'\n"
SHA = hashlib.sha256(BODY).hexdigest()
PAYLOAD_SHA = hashlib.sha256(b"payload").hexdigest()

PRINT_ROW = {
    "print_id": 1,
    "kind": "preliminary",
    "ref_period": "2024-01",
    "revision": 1,
    "origin": "live",
    "vintage_basis": "strict",
    "asof_date": "2024-02-27",
    "obs_hwm": 1,
    "known_at_cutoff": T0,
    "vintage_policy": "strict",
    "methodology_hash": SHA,
    "inputs_hash": "ih",
    "score": 0.5,
    "band": "Neutral",
    "degraded": 0,
    "fresh_weight_share": 1.0,
    "result_json": "{}",
    "run_id": 1,
    "code_version": "t",
    "created_at": T0,
}

# table -> (columns, a stored row, a row with the same key and a different payload, an UPDATE)
CASES = {
    "store_meta": (
        ("key", "value", "written_at"),
        ("k", "v", T0),
        ("k", "other", T0),
        "UPDATE store_meta SET value = 'z'",
    ),
    "methodology": (
        ("sha256", "version", "body", "stored_at"),
        (SHA, "1", BODY, T0),
        (SHA, "2", b"other", T0),
        "UPDATE methodology SET version = 'z'",
    ),
    "raw_payload": (
        ("sha256", "body", "size", "content_type", "stored_at"),
        (PAYLOAD_SHA, zlib.compress(b"payload"), 7, "text/plain", T0),
        (PAYLOAD_SHA, zlib.compress(b"tampered"), 8, "text/plain", T0),
        "UPDATE raw_payload SET size = 9",
    ),
    "run_connector": (
        ("id", "run_id", "connector", "status", "detail", "started_at", "finished_at"),
        (1, 1, "c", "ok", None, T0, T0),
        (1, 1, "c", "failed", None, T0, T0),
        "UPDATE run_connector SET status = 'failed'",
    ),
    "source_fetch": (
        (
            "fetch_id",
            "connector",
            "connector_version",
            "source_key",
            "route",
            "request_redacted",
            "fetched_at",
            "parse_ok",
            "rows_seen",
            "rows_new",
            "origin",
        ),
        (1, "c", "1", "S", "r", "u", T0, 1, 1, 1, "live"),
        (1, "c", "1", "S", "r", "u", T0, 1, 1, 2, "live"),
        "UPDATE source_fetch SET rows_new = 5",
    ),
    "observation": (
        (
            "obs_id",
            "series_id",
            "obs_date",
            "value",
            "known_at",
            "recorded_at",
            "vintage_kind",
            "role",
            "fetch_id",
            "source_key",
        ),
        (1, "s", "2024-01-31", 1.0, T0, T0, "snapshot", "primary", 1, "S"),
        (1, "s", "2024-01-31", 2.0, T0, T0, "snapshot", "primary", 1, "S"),
        "UPDATE observation SET value = 99.0",
    ),
    "print": (
        tuple(PRINT_ROW),
        tuple(PRINT_ROW.values()),
        tuple({**PRINT_ROW, "score": 0.9}.values()),
        "UPDATE print SET score = 0.9",
    ),
    "print_series": (
        ("print_id", "series_id", "n_rows", "series_digest", "source_keys"),
        (1, "s", 1, "d", "[]"),
        (1, "s", 2, "d", "[]"),
        "UPDATE print_series SET n_rows = 9",
    ),
}


def test_cases_cover_every_append_only_table():
    assert set(CASES) == set(APPEND_ONLY)


@pytest.fixture
def db_path(tmp_path):
    return tmp_path / "gli.db"


@pytest.fixture
def conn(db_path):
    connection = open_writer(db_path)
    yield connection
    connection.close()


def raw(path: Path) -> sqlite3.Connection:
    """A separate, unguarded connection: foreign keys and recursive triggers at defaults (off)."""
    return sqlite3.connect(path, isolation_level=None)


def insert_sql(table: str, verb: str = "INSERT INTO") -> str:
    columns = CASES[table][0]
    marks = ", ".join("?" for _ in columns)
    return f"{verb} {table} ({', '.join(columns)}) VALUES ({marks})"


def seed(conn: sqlite3.Connection) -> None:
    """One row in every history table (parents first), through plain inserts."""
    conn.execute(
        "INSERT INTO run (run_id, \"trigger\", started_at, code_version) VALUES (1, 'run', ?, 't')",
        (T0,),
    )
    for table in (
        "store_meta",
        "methodology",
        "raw_payload",
        "run_connector",
        "source_fetch",
        "observation",
        "print",
        "print_series",
    ):
        conn.execute(insert_sql(table), CASES[table][1])


def dump(conn: sqlite3.Connection, table: str) -> list[tuple]:
    return conn.execute(f"SELECT * FROM {table}").fetchall()  # noqa: S608 (constant table names)


@pytest.fixture
def seeded(conn):
    seed(conn)
    return conn


# ---------------------------------------------------------------------------
# Every history table refuses UPDATE, DELETE, replacing inserts and duplicates
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("table", APPEND_ONLY)
def test_update_is_refused(seeded, table):
    before = dump(seeded, table)
    with pytest.raises(sqlite3.DatabaseError, match="append-only"):
        seeded.execute(CASES[table][3])
    assert dump(seeded, table) == before


@pytest.mark.parametrize("table", APPEND_ONLY)
def test_delete_is_refused(seeded, table):
    before = dump(seeded, table)
    with pytest.raises(sqlite3.DatabaseError, match="append-only"):
        seeded.execute(f"DELETE FROM {table}")  # noqa: S608
    assert dump(seeded, table) == before


@pytest.mark.parametrize("table", APPEND_ONLY)
def test_insert_or_replace_is_refused_and_row_unchanged(seeded, table):
    before = dump(seeded, table)
    with pytest.raises(sqlite3.DatabaseError, match="append-only"):
        seeded.execute(insert_sql(table, "INSERT OR REPLACE INTO"), CASES[table][2])
    assert dump(seeded, table) == before


@pytest.mark.parametrize("table", APPEND_ONLY)
def test_replace_into_is_refused_and_row_unchanged(seeded, table):
    before = dump(seeded, table)
    with pytest.raises(sqlite3.DatabaseError, match="append-only"):
        seeded.execute(insert_sql(table, "REPLACE INTO"), CASES[table][2])
    assert dump(seeded, table) == before


@pytest.mark.parametrize("table", APPEND_ONLY)
def test_insert_or_ignore_of_same_key_is_refused(seeded, table):
    # Documented consequence of the guard: the ignoring form is blocked too, which is why
    # the writer checks existence first and never emits it.
    before = dump(seeded, table)
    with pytest.raises(sqlite3.DatabaseError, match="append-only"):
        seeded.execute(insert_sql(table, "INSERT OR IGNORE INTO"), CASES[table][2])
    assert dump(seeded, table) == before


@pytest.mark.parametrize("table", APPEND_ONLY)
def test_plain_duplicate_insert_is_refused(seeded, table):
    before = dump(seeded, table)
    with pytest.raises(sqlite3.DatabaseError):
        seeded.execute(insert_sql(table), CASES[table][1])
    assert dump(seeded, table) == before


def test_print_unique_key_cannot_be_replaced_under_a_new_print_id(seeded):
    # The unique idempotency key is guarded as well as print_id.
    other_id = {**PRINT_ROW, "print_id": 2, "score": 0.9}
    with pytest.raises(sqlite3.DatabaseError, match="append-only"):
        seeded.execute(insert_sql("print", "INSERT OR REPLACE INTO"), tuple(other_id.values()))
    assert [r[0] for r in dump(seeded, "print")] == [1]


# ---------------------------------------------------------------------------
# The holes, and the layer that closes each
# ---------------------------------------------------------------------------


def test_update_and_delete_triggers_alone_do_not_stop_a_replacing_insert():
    """Why the third trigger exists: with only UPDATE and DELETE guards the row is overwritten."""
    bare = sqlite3.connect(":memory:", isolation_level=None)
    bare.execute("CREATE TABLE t (k TEXT PRIMARY KEY, v TEXT NOT NULL) STRICT")
    bare.execute("CREATE TRIGGER t_nu BEFORE UPDATE ON t BEGIN SELECT RAISE(ABORT,'x'); END")
    bare.execute("CREATE TRIGGER t_nd BEFORE DELETE ON t BEGIN SELECT RAISE(ABORT,'x'); END")
    bare.execute("INSERT INTO t VALUES ('a', 'old')")
    bare.execute("INSERT OR REPLACE INTO t VALUES ('a', 'new')")
    assert bare.execute("SELECT v FROM t").fetchall() == [("new",)]


def test_recursive_triggers_alone_block_a_replacing_insert(db_path):
    """Second layer: without the BEFORE INSERT guard, recursive_triggers makes the REPLACE
    delete fire the DELETE guard. Without both, the hole is open."""
    writer = open_writer(db_path)
    with transaction(writer):
        writer.execute(insert_sql("store_meta"), CASES["store_meta"][1])
    writer.close()

    unguarded = raw(db_path)
    unguarded.execute("DROP TRIGGER store_meta_no_replace")
    unguarded.execute("PRAGMA recursive_triggers=OFF")
    unguarded.execute(insert_sql("store_meta", "INSERT OR REPLACE INTO"), CASES["store_meta"][2])
    assert unguarded.execute("SELECT value FROM store_meta").fetchall() == [("other",)]
    unguarded.close()

    # A fresh store: drop only the BEFORE INSERT guard, keep recursive_triggers ON.
    fresh = db_path.with_name("second.db")
    layered = open_writer(fresh)
    layered.execute(insert_sql("store_meta"), CASES["store_meta"][1])
    layered.execute("DROP TRIGGER store_meta_no_replace")
    assert layered.execute("PRAGMA recursive_triggers").fetchone()[0] == 1
    with pytest.raises(sqlite3.DatabaseError, match="append-only"):
        layered.execute(insert_sql("store_meta", "INSERT OR REPLACE INTO"), CASES["store_meta"][2])
    assert layered.execute("SELECT value FROM store_meta").fetchall() == [("v",)]
    layered.close()


def test_writer_code_never_emits_a_conflict_clause():
    pattern = re.compile(
        r"\bOR\s+(REPLACE|IGNORE|ABORT|FAIL|ROLLBACK)\b|\bREPLACE\s+INTO\b|\bON\s+CONFLICT\b",
        re.IGNORECASE,
    )
    # The scan has teeth: it matches the clauses it exists to forbid.
    for sample in ("INSERT OR REPLACE INTO t", "REPLACE INTO t", "INSERT OR IGNORE INTO t"):
        assert pattern.search(sample)
    assert not pattern.search("CHECK (origin = 'live' OR kind = 'final')")
    root = Path(__file__).resolve().parents[2] / "src" / "gli" / "store"
    modules = sorted(root.glob("*.py"))
    assert {m.name for m in modules} >= {"schema.py", "db.py", "writer.py", "reader.py"}
    for module in modules:
        text = module.read_text(encoding="utf-8")
        assert pattern.search(text) is None, module.name


# ---------------------------------------------------------------------------
# run: finished once, never deleted
# ---------------------------------------------------------------------------


def test_run_can_be_finished_once_and_not_deleted(conn):
    run_id = begin_run(conn, trigger="run", now=T0, code_version="t")
    finish_run(conn, run_id, status="ok", report_json="{}", now=T0)
    with pytest.raises(sqlite3.DatabaseError, match="append-only"):
        finish_run(conn, run_id, status="failed", report_json=None, now=T0)
    with pytest.raises(sqlite3.DatabaseError, match="append-only"):
        conn.execute("DELETE FROM run")
    row = conn.execute("SELECT status, finished_at FROM run").fetchone()
    assert row == ("ok", T0)


def test_run_identity_columns_cannot_change(conn):
    run_id = begin_run(conn, trigger="run", now=T0, code_version="t")
    for sql in (
        "UPDATE run SET code_version = 'other'",
        "UPDATE run SET started_at = 'other'",
        "UPDATE run SET \"trigger\" = 'backfill'",
    ):
        with pytest.raises(sqlite3.DatabaseError, match="append-only"):
            conn.execute(sql)
    assert conn.execute("SELECT code_version FROM run WHERE run_id = ?", (run_id,)).fetchone() == (
        "t",
    )


def test_run_cannot_be_replaced(conn):
    begin_run(conn, trigger="run", now=T0, code_version="t")
    with pytest.raises(sqlite3.DatabaseError, match="append-only"):
        conn.execute(
            "INSERT OR REPLACE INTO run (run_id, \"trigger\", started_at, code_version) "
            "VALUES (1, 'backfill', ?, 'x')",
            (T0,),
        )
    assert conn.execute("SELECT \"trigger\" FROM run").fetchall() == [("run",)]


# ---------------------------------------------------------------------------
# print CHECK constraints (D-01)
# ---------------------------------------------------------------------------


def _print_row(**over):
    row = {k: v for k, v in PRINT_ROW.items() if k != "print_id"}
    row.update(over)
    return row


def test_backfill_origin_with_a_non_final_kind_is_refused(conn):
    seed_parents(conn)
    with pytest.raises(sqlite3.IntegrityError, match="CHECK"), transaction(conn):
        insert_print(conn, _print_row(origin="backfill", kind="preliminary"), [])
    # backfill with final is allowed
    with transaction(conn):
        assert insert_print(conn, _print_row(origin="backfill", kind="final"), []) is not None


def test_unknown_kind_is_refused(conn):
    seed_parents(conn)
    with pytest.raises(sqlite3.IntegrityError, match="CHECK"), transaction(conn):
        insert_print(conn, _print_row(kind="official"), [])


def seed_parents(conn):
    begin_run(conn, trigger="run", now=T0, code_version="t")
    store_methodology(conn, version="1", sha256=SHA, body=BODY, now=T0)


# ---------------------------------------------------------------------------
# schema_problems does not trust the triggers
# ---------------------------------------------------------------------------


def names(findings, problem=None):
    return {f["table"] for f in findings if problem is None or f["problem"] == problem}


def test_schema_problems_empty_on_a_fresh_store(conn):
    assert integrity.schema_problems(conn) == []
    assert integrity.expected_schema()


def test_dropped_trigger_is_named(conn, db_path):
    other = raw(db_path)
    other.execute("DROP TRIGGER print_no_update")
    other.close()
    findings = integrity.schema_problems(conn)
    assert names(findings, "missing trigger") == {"print_no_update"}


def test_dropped_table_is_named(conn, db_path):
    other = raw(db_path)  # foreign keys are off on this connection
    other.execute("DROP TABLE print_series")
    other.close()
    findings = integrity.schema_problems(conn)
    assert "print_series" in names(findings, "missing table")


def test_extra_trigger_is_named(conn, db_path):
    other = raw(db_path)
    other.execute("CREATE TRIGGER sneaky BEFORE INSERT ON observation BEGIN SELECT 1; END")
    other.close()
    assert names(integrity.schema_problems(conn), "unexpected object") == {"sneaky"}


def test_weakened_trigger_is_a_changed_definition(conn, db_path):
    other = raw(db_path)
    other.execute("DROP TRIGGER observation_no_update")
    other.execute("CREATE TRIGGER observation_no_update BEFORE UPDATE ON observation BEGIN SELECT 1; END")
    other.close()
    assert names(integrity.schema_problems(conn), "changed definition") == {"observation_no_update"}


def test_dropped_index_and_version_drift_are_reported(conn, db_path):
    other = raw(db_path)
    other.execute("DROP INDEX observation_lookup")
    other.execute("PRAGMA user_version = 7")
    other.close()
    findings = integrity.schema_problems(conn)
    assert "observation_lookup" in names(findings, "missing index")
    assert any("version" in f["problem"] for f in findings)


def test_dropping_a_guard_then_rewriting_history_is_caught(seeded, db_path):
    # The whole attack: drop the guard, rewrite a score, and rely on nobody checking.
    other = raw(db_path)
    other.execute("DROP TRIGGER print_no_update")
    other.execute("UPDATE print SET score = 99.0")
    other.close()
    assert dump(seeded, "print")[0][12] == 99.0  # the rewrite worked: triggers are not enough
    assert "print_no_update" in names(integrity.schema_problems(seeded), "missing trigger")


# ---------------------------------------------------------------------------
# payload and methodology hash checks
# ---------------------------------------------------------------------------


def test_payload_problems(conn, db_path):
    with transaction(conn):
        good = store_payload(conn, b"a payload body", "text/plain", now=T0)
        other = store_payload(conn, b"another body", "text/plain", now=T0)
    assert integrity.payload_problems(conn) == []

    attacker = raw(db_path)
    attacker.execute("DROP TRIGGER raw_payload_no_update")
    attacker.execute(
        "UPDATE raw_payload SET body = ? WHERE sha256 = ?", (zlib.compress(b"evil"), good)
    )
    attacker.execute("UPDATE raw_payload SET body = ? WHERE sha256 = ?", (b"not zlib", other))
    attacker.close()

    findings = integrity.payload_problems(conn)
    assert {f["key"] for f in findings} == {good, other}
    assert all(f["table"] == "raw_payload" for f in findings)


def test_methodology_problems(conn, db_path):
    store_methodology(conn, version="1", sha256=SHA, body=BODY, now=T0)
    assert integrity.methodology_problems(conn) == []
    assert integrity.methodology_problems(conn, file_bytes=BODY) == []

    # A file on disk that differs from the stored body is reported.
    changed_file = BODY + b"# edited\n"
    findings = integrity.methodology_problems(conn, file_bytes=changed_file)
    assert findings and findings[0]["table"] == "methodology"
    # Against the named version it is a mismatch with the stored body.
    by_version = integrity.methodology_problems(conn, file_bytes=changed_file, version="1")
    assert by_version and "differs" in by_version[0]["problem"]

    attacker = raw(db_path)
    attacker.execute("DROP TRIGGER methodology_no_update")
    attacker.execute("UPDATE methodology SET body = ?", (BODY + b"tampered",))
    attacker.close()
    findings = integrity.methodology_problems(conn)
    assert [f["key"] for f in findings] == [SHA]


# ---------------------------------------------------------------------------
# connection discipline
# ---------------------------------------------------------------------------


def test_old_sqlite_is_refused_unless_overridden(tmp_path, monkeypatch):
    monkeypatch.setattr(sqlite3, "sqlite_version_info", (3, 46, 1))
    path = tmp_path / "old.db"
    with pytest.raises(SqliteTooOld):
        open_writer(path)
    assert not path.exists()
    overridden = open_writer(path, allow_below_floor=True)
    try:
        assert overridden.execute("PRAGMA user_version").fetchone()[0] == SCHEMA_VERSION
    finally:
        overridden.close()


def test_reader_cannot_write(conn, db_path):
    reader = open_reader(db_path)
    try:
        with pytest.raises(sqlite3.DatabaseError):
            reader.execute(insert_sql("store_meta"), CASES["store_meta"][1])
        assert reader.execute("SELECT COUNT(*) FROM store_meta").fetchone()[0] == 0
    finally:
        reader.close()


def test_reader_refuses_a_missing_store(tmp_path):
    missing = tmp_path / "absent.db"
    with pytest.raises(FileNotFoundError):
        open_reader(missing)
    assert not missing.exists()


def test_newer_store_version_is_refused(tmp_path):
    path = tmp_path / "future.db"
    open_writer(path).close()
    other = raw(path)
    other.execute(f"PRAGMA user_version = {schema.SCHEMA_VERSION + 1}")
    other.close()
    with pytest.raises(Exception, match="newer"):
        open_writer(path)
