"""Append-only store: version floor, pragmas, triggers, redaction, idempotent writes (plan 04-05).

T-4-11 (rewrite paths), T-4-12 (triggers dropped out of band), T-4-13 (secrets in stored text),
T-4-14 (old SQLite, concurrent writers). Stores live under ``tmp_data_dir``; secret-looking sentinels
are built at run time.
"""

from __future__ import annotations

import hashlib
import logging
import sqlite3
from typing import Any

import pytest

from gli.store import db
from gli.store.db import (
    SQLITE_FLOOR,
    StoreError,
    guard_trigger_problems,
    open_store,
    transaction,
)
from gli.store.writer import (
    finish_run,
    insert_observations,
    insert_print,
    record_fetch,
    record_run_connector,
    register_methodology,
    start_run,
    store_payload,
)

T1 = "2026-01-05T08:30:00Z"
T2 = "2026-01-12T08:30:00Z"
METHOD = b'version = "gli-v1.0"\n'
METHOD_SHA = hashlib.sha256(METHOD).hexdigest()
GUARDED = ("raw_payload", "fetch", "observation", "methodology", "print", "print_series", "component")


def sentinel() -> str:
    return "".join(["k3y9"] * 8)


@pytest.fixture
def con(tmp_data_dir):
    connection = open_store(tmp_data_dir / "gli.sqlite3")
    yield connection
    connection.close()


def print_row(key="official|final|2025-12|0", **over):
    row = {
        "print_key": key,
        "kind": "final",
        "origin": "live",
        "ref_period": "2025-12",
        "revision": 0,
        "asof_date": "2026-03-02",
        "known_at_cutoff": T1,
        "obs_hwm": 1,
        "policy": "known_at<=cutoff",
        "methodology_version": "gli-v1.0",
        "methodology_sha256": METHOD_SHA,
        "inputs_hash": "ab" * 32,
        "score": 55.5,
        "official": True,
    }
    row.update(over)
    return row


def populate(con):
    """One row in every table."""
    register_methodology(con, "gli-v1.0", METHOD, METHOD_SHA)
    sha = store_payload(con, b"1,2\n", "text/csv")
    run_id = start_run(con, "test")
    fetch_id = record_fetch(
        con,
        source="fred",
        series_key="WALCL",
        url_redacted="https://example.invalid/series?id=WALCL",
        fetched_at=T1,
        origin="fixture",
        payload_sha256=sha,
        parse_ok=True,
    )
    insert_observations(
        con,
        fetch_id=fetch_id,
        series_id="WALCL",
        rows=[("2025-12-31", "100", 100.0, None)],
        known_at=T1,
        vintage_kind="snapshot",
    )
    print_id = insert_print(
        con,
        print_row(run_id=run_id),
        [{"series_id": "WALCL", "n_rows": 1, "max_known_at": T1, "digest": "00" * 32}],
        [{"kind": "pillar", "name": "us", "value": 1.0, "fresh": True}],
    )
    assert print_id is not None
    return {"run_id": run_id, "fetch_id": fetch_id, "print_id": print_id, "sha": sha}


# -- SQLite floor and pragmas (D-06, D-29, T-4-14) --------------------------------------


def test_floor_refuses_old_sqlite_and_names_versions(tmp_data_dir, monkeypatch):
    monkeypatch.setattr(sqlite3, "sqlite_version_info", (3, 51, 2))
    with pytest.raises(StoreError) as raised:
        open_store(tmp_data_dir / "gli.sqlite3")
    assert "3.51.2" in str(raised.value)
    assert "3.51.3" in str(raised.value)
    assert not (tmp_data_dir / "gli.sqlite3").exists()
    assert SQLITE_FLOOR == (3, 51, 3)


def test_override_opens_with_one_warning_and_floor_is_silent(tmp_data_dir, monkeypatch, caplog):
    monkeypatch.setattr(sqlite3, "sqlite_version_info", (3, 51, 2))
    with caplog.at_level(logging.WARNING, logger="gli.store"):
        con = open_store(tmp_data_dir / "old.sqlite3", allow_old_sqlite=True)
    con.close()
    warnings = [r for r in caplog.records if r.levelno == logging.WARNING and r.name == "gli.store"]
    assert len(warnings) == 1
    assert "3.51.2" in warnings[0].getMessage()

    caplog.clear()
    monkeypatch.setattr(sqlite3, "sqlite_version_info", (3, 51, 3))
    with caplog.at_level(logging.WARNING, logger="gli.store"):
        open_store(tmp_data_dir / "floor.sqlite3").close()
    assert not [r for r in caplog.records if r.name == "gli.store"]


def test_pragmas_and_wal_files(tmp_data_dir):
    path = tmp_data_dir / "gli.sqlite3"
    con = open_store(path)
    try:
        populate(con)
        assert con.execute("PRAGMA journal_mode").fetchone()[0] == "wal"
        assert con.execute("PRAGMA foreign_keys").fetchone()[0] == 1
        assert con.execute("PRAGMA recursive_triggers").fetchone()[0] == 1
        assert con.execute("PRAGMA synchronous").fetchone()[0] == 2
        assert con.execute("PRAGMA busy_timeout").fetchone()[0] == 5000
        assert con.execute("PRAGMA user_version").fetchone()[0] == 1
        assert (tmp_data_dir / "gli.sqlite3-wal").exists()
        assert (tmp_data_dir / "gli.sqlite3-shm").exists()
    finally:
        con.close()


def test_readonly_reads_but_cannot_write(tmp_data_dir):
    path = tmp_data_dir / "gli.sqlite3"
    rw = open_store(path)
    populate(rw)
    ro = open_store(path, readonly=True)
    try:
        assert ro.execute("SELECT COUNT(*) FROM observation").fetchone()[0] == 1
        with pytest.raises(sqlite3.OperationalError):
            ro.execute("INSERT INTO raw_payload (sha256, body, size) VALUES ('x', x'00', 1)")
    finally:
        ro.close()
        rw.close()
    with pytest.raises(StoreError):
        open_store(tmp_data_dir / "absent.sqlite3", readonly=True)


# -- append-only enforcement (D-06, T-4-11) ---------------------------------------------


@pytest.mark.parametrize("table", GUARDED)
def test_update_is_refused(con, table):
    populate(con)
    column = con.execute(f"SELECT name FROM pragma_table_info('{table}') LIMIT 1").fetchone()[0]
    with pytest.raises(sqlite3.IntegrityError, match="append-only"):
        con.execute(f"UPDATE {table} SET {column} = {column}")


@pytest.mark.parametrize("table", GUARDED)
def test_delete_is_refused(con, table):
    populate(con)
    with pytest.raises(sqlite3.IntegrityError, match="append-only"):
        con.execute(f"DELETE FROM {table}")
    assert con.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0] >= 1


def test_conflict_replace_form_is_refused_and_value_unchanged(con):
    ids = populate(con)
    row_id = con.execute("SELECT id FROM observation").fetchone()[0]
    with pytest.raises(sqlite3.IntegrityError, match="append-only"):
        con.execute(
            "INSERT OR REPLACE INTO observation (id, series_id, obs_date, value, value_text, "
            "known_at, recorded_at, vintage_kind) VALUES (?, 'WALCL', '2025-12-31', 999.0, '999', ?, ?, 'snapshot')",
            (row_id, T2, T2),
        )
    assert con.execute("SELECT value FROM observation WHERE id = ?", (row_id,)).fetchone()[0] == 100.0
    with pytest.raises(sqlite3.IntegrityError, match="append-only"):
        con.execute(
            "INSERT OR REPLACE INTO raw_payload (sha256, body, size) VALUES (?, x'00', 1)", (ids["sha"],)
        )


def test_run_cannot_change_once_finished(con):
    run_id = start_run(con, "cron")
    finish_run(con, run_id, "ok", "fine")
    with pytest.raises(sqlite3.IntegrityError, match="append-only"):
        con.execute("UPDATE run SET status = 'failed' WHERE id = ?", (run_id,))
    with pytest.raises(StoreError):
        finish_run(con, run_id, "ok")


def test_print_has_unique_key_checks_and_no_regime_column(con):
    populate(con)
    assert insert_print(con, print_row(score=1.0), [], []) is None
    assert con.execute("SELECT score FROM print").fetchone()[0] == 55.5
    with pytest.raises(sqlite3.IntegrityError):
        insert_print(con, print_row("k2", kind="draft"), [], [])
    with pytest.raises(sqlite3.IntegrityError):
        insert_print(con, print_row("k3", origin="replay"), [], [])
    with pytest.raises(sqlite3.IntegrityError):
        insert_print(con, print_row("k4", origin="backfill"), [], [])
    assert insert_print(con, print_row("k5", origin="backfill", vintage_basis="alfred:2025-12-31"), [], [])
    columns = [r[0] for r in con.execute("SELECT name FROM pragma_table_info('print')")]
    assert not [c for c in columns if "regime" in c.lower()]


def test_insert_print_is_all_or_nothing(con):
    populate(con)
    with pytest.raises(sqlite3.IntegrityError):
        insert_print(
            con,
            print_row("k9"),
            [{"series_id": "WALCL", "n_rows": 1, "digest": "d"}],
            [{"kind": "pillar", "name": "x", "fresh": 7}],
        )
    assert con.execute("SELECT COUNT(*) FROM print WHERE print_key = 'k9'").fetchone()[0] == 0
    assert con.execute("SELECT COUNT(*) FROM print_series").fetchone()[0] == 1


# -- trigger presence (D-29, T-4-12) ---------------------------------------------------


def test_dropped_guard_trigger_is_named_at_open(tmp_data_dir):
    path = tmp_data_dir / "gli.sqlite3"
    con = open_store(path)
    con.execute("DROP TRIGGER observation_no_update")
    con.close()
    with pytest.raises(StoreError, match="observation_no_update"):
        open_store(path)
    damaged = open_store(path, check_triggers=False)
    try:
        assert guard_trigger_problems(damaged) == ["guard trigger missing: observation_no_update"]
    finally:
        damaged.close()


def test_altered_guard_trigger_is_named_at_open(tmp_data_dir):
    path = tmp_data_dir / "gli.sqlite3"
    con = open_store(path)
    con.execute("DROP TRIGGER print_no_delete")
    con.execute(
        "CREATE TRIGGER print_no_delete BEFORE DELETE ON print WHEN 0 "
        "BEGIN SELECT RAISE(ABORT, 'append-only: print'); END"
    )
    con.close()
    with pytest.raises(StoreError, match="altered: print_no_delete"):
        open_store(path)


def test_intact_store_has_no_trigger_problems(con):
    assert guard_trigger_problems(con) == []
    assert db.expected_guard_triggers().keys() >= {f"{t}_no_update" for t in GUARDED}


# -- redaction (RO-3, T-4-13) ----------------------------------------------------------


@pytest.mark.parametrize(
    "field,text",
    [
        ("url_redacted", "https://example.invalid/fred?series_id=X&api_key={key}"),
        ("url_redacted", "https://example.invalid/x?access_token={key}"),
        ("url_redacted", "https://user:{key}@example.invalid/x"),
        ("error_redacted", "request failed with Bearer {key}"),
        ("error_redacted", 'body {{"api_key": "{key}"}}'),
    ],
)
def test_record_fetch_refuses_secrets_and_stores_nothing(con, field, text):
    values: dict[str, Any] = {"url_redacted": "https://example.invalid/x", "error_redacted": None}
    values[field] = text.format(key=sentinel())
    with pytest.raises(StoreError) as raised:
        record_fetch(con, source="fred", fetched_at=T1, origin="live", **values)
    assert sentinel() not in str(raised.value)
    assert con.execute("SELECT COUNT(*) FROM fetch").fetchone()[0] == 0


def test_record_fetch_accepts_a_clean_url_and_run_text_is_checked(con):
    record_fetch(
        con,
        source="fred",
        fetched_at=T1,
        origin="live",
        url_redacted="https://example.invalid/fred?series_id=WALCL&file_type=json",
        error_redacted="HTTP 429 token bucket empty",
    )
    run_id = start_run(con, "test")
    with pytest.raises(StoreError):
        record_run_connector(con, run_id, source="fred", status="error", detail_redacted="api_key=" + sentinel())
    with pytest.raises(ValueError, match="UTC text"):
        record_fetch(con, source="x", fetched_at="2026-01-05", origin="live", url_redacted="https://a.invalid/")


# -- idempotent writes -----------------------------------------------------------------


def test_observations_insert_only_on_change(con):
    rows = [("2025-11-30", "10", 10.0, None), ("2025-12-31", "11", 11.0, None)]

    def put(items, known_at):
        return insert_observations(
            con, fetch_id=None, series_id="S", rows=items, known_at=known_at, vintage_kind="snapshot"
        )

    assert put(rows, T1) == 2
    assert put(rows, T2) == 0
    assert put([rows[0], ("2025-12-31", "12", 12.0, "fallback:bis")], T2) == 1
    assert con.execute("SELECT COUNT(*) FROM observation").fetchone()[0] == 3
    # A later load of the older value is a change against the latest row, so it is stored again.
    assert put([("2025-12-31", "11", 11.0, None)], "2026-01-19T08:30:00Z") == 1
    with pytest.raises(ValueError):
        put([("2026-01-31", "nan", float("nan"), None)], T2)
    with pytest.raises(ValueError, match="duplicate"):
        put([rows[0], rows[0]], T2)


def test_observation_diff_is_per_vintage_kind(con):
    row = [("2025-12-31", "11", 11.0, None)]
    kwargs: dict[str, Any] = {"fetch_id": None, "series_id": "S", "rows": row, "known_at": T1}
    assert insert_observations(con, vintage_kind="snapshot", **kwargs) == 1
    assert insert_observations(con, vintage_kind="pit", **kwargs) == 1
    assert insert_observations(con, vintage_kind="pit", **kwargs) == 0


def test_payload_is_stored_once_by_sha256(con):
    first = store_payload(con, b"same bytes", "text/csv")
    second = store_payload(con, b"same bytes", "text/csv")
    assert first == second == hashlib.sha256(b"same bytes").hexdigest()
    assert con.execute("SELECT COUNT(*) FROM raw_payload").fetchone()[0] == 1
    row = con.execute("SELECT size, content_type, body FROM raw_payload").fetchone()
    assert row == (10, "text/csv", b"same bytes")


def test_register_methodology_checks_digest_and_is_idempotent(con):
    with pytest.raises(StoreError, match="SHA-256"):
        register_methodology(con, "gli-v1.0", METHOD, "0" * 64)
    assert con.execute("SELECT COUNT(*) FROM methodology").fetchone()[0] == 0
    register_methodology(con, "gli-v1.0", METHOD, METHOD_SHA)
    register_methodology(con, "gli-v1.0", METHOD, METHOD_SHA)
    assert con.execute("SELECT COUNT(*) FROM methodology").fetchone()[0] == 1
    other = b'version = "gli-v1.0"\n# edited\n'
    with pytest.raises(StoreError, match="different body"):
        register_methodology(con, "gli-v1.0", other, hashlib.sha256(other).hexdigest())


# -- concurrent writers (D-06, T-4-14) --------------------------------------------------


def test_second_writer_waits_then_fails_and_reader_sees_committed_rows(tmp_data_dir):
    path = tmp_data_dir / "gli.sqlite3"
    first = open_store(path)
    second = open_store(path, busy_timeout_ms=100)
    reader = open_store(path, readonly=True)
    try:
        store_payload(first, b"committed", None)
        with transaction(first):
            first.execute(
                "INSERT INTO raw_payload (sha256, body, size) VALUES ('pending', x'00', 1)"
            )
            with pytest.raises(sqlite3.OperationalError, match="database is locked"):
                second.execute("BEGIN IMMEDIATE")
            assert reader.execute("SELECT COUNT(*) FROM raw_payload").fetchone()[0] == 1
        assert reader.execute("SELECT COUNT(*) FROM raw_payload").fetchone()[0] == 2
        second.execute("BEGIN IMMEDIATE")
        second.execute("ROLLBACK")
    finally:
        reader.close()
        second.close()
        first.close()


def test_transaction_rolls_back_on_error_and_nests(con):
    with pytest.raises(RuntimeError), transaction(con):
        store_payload(con, b"inner", None)
        raise RuntimeError("boom")
    assert con.execute("SELECT COUNT(*) FROM raw_payload").fetchone()[0] == 0
    with transaction(con):
        store_payload(con, b"outer", None)
        with pytest.raises(RuntimeError), transaction(con):
            store_payload(con, b"nested", None)
            raise RuntimeError("boom")
    assert con.execute("SELECT COUNT(*) FROM raw_payload").fetchone()[0] == 1
