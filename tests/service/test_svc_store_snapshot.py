"""Vintage store: the end-to-end tracer and the snapshot, idempotence and scale rules.

Offline and synthetic only: every value here is made up for the test.
"""

from __future__ import annotations

import hashlib
import os
import stat
import time

import pytest

from gli.store import (
    begin_run,
    finish_run,
    get_meta,
    insert_observations,
    insert_print,
    max_obs_id,
    new_observation_rows,
    next_revision,
    open_reader,
    open_writer,
    print_exists,
    print_row,
    print_series_rows,
    prints,
    recent_values,
    record_connector,
    record_fetch,
    set_meta_once,
    snapshot,
    store_methodology,
    store_payload,
    transaction,
)

T0 = "2024-01-01T00:00:00Z"
METHOD_BODY = b"[methodology]\nversion = 'test'\n"
METHOD_SHA = hashlib.sha256(METHOD_BODY).hexdigest()


@pytest.fixture
def conn(tmp_path):
    connection = open_writer(tmp_path / "gli.db")
    yield connection
    connection.close()


def obs(series, date, value, known_at, *, role="primary", kind="snapshot", source="SRC", flag=None):
    return {
        "series_id": series,
        "obs_date": date,
        "value": value,
        "known_at": known_at,
        "vintage_kind": kind,
        "role": role,
        "source_key": source,
        "flag": flag,
    }


def make_fetch(conn, run_id=None, **over):
    args = {
        "run_id": run_id,
        "connector": "test",
        "connector_version": "1",
        "source_key": "SRC",
        "route": "recorded",
        "request_redacted": "https://example.invalid/series",
        "fetched_at": T0,
        "http_status": 200,
        "payload_sha256": None,
        "parse_ok": True,
        "rows_seen": 1,
        "rows_new": 1,
        "error_code": None,
        "error_redacted": None,
        "origin": "recorded",
    }
    args.update(over)
    return record_fetch(conn, **args)


def make_print(**over):
    row = {
        "kind": "preliminary",
        "ref_period": "2024-01",
        "revision": 1,
        "origin": "live",
        "vintage_basis": "strict at run instant",
        "asof_date": "2024-02-27",
        "obs_hwm": 3,
        "known_at_cutoff": "2024-02-27T12:00:00Z",
        "vintage_policy": "strict",
        "methodology_hash": METHOD_SHA,
        "inputs_hash": "ih-1",
        "score": 0.006691868082201507,
        "band": "Neutral",
        "degraded": False,
        "fresh_weight_share": 1.0,
        "result_json": "{}",
        "run_id": None,
        "code_version": "test",
        "created_at": T0,
    }
    row.update(over)
    return row


def digest_rows(*series):
    return [
        {
            "series_id": s,
            "n_rows": 2,
            "first_obs": "2024-01-31",
            "last_obs": "2024-01-31",
            "max_known_at": "2024-03-01T00:00:00Z",
            "max_obs_id": 2,
            "series_digest": hashlib.sha256(s.encode()).hexdigest(),
            "source_keys": ["SRC"],
        }
        for s in series
    ]


# ---------------------------------------------------------------------------
# Tracer: one end-to-end write path, read back by snapshot
# ---------------------------------------------------------------------------


def test_store_is_wal_and_private(tmp_path):
    path = tmp_path / "private.db"
    connection = open_writer(path)
    try:
        assert connection.execute("PRAGMA journal_mode").fetchone()[0] == "wal"
        assert connection.execute("PRAGMA foreign_keys").fetchone()[0] == 1
        assert connection.execute("PRAGMA recursive_triggers").fetchone()[0] == 1
        assert stat.S_IMODE(os.stat(path).st_mode) == 0o600
    finally:
        connection.close()


def test_tracer_write_and_read_back(conn):
    assert store_methodology(conn, version="test", sha256=METHOD_SHA, body=METHOD_BODY, now=T0)
    assert set_meta_once(conn, "store_created_at", T0, now=T0)
    assert not set_meta_once(conn, "store_created_at", "other", now=T0)
    assert get_meta(conn, "store_created_at") == T0

    run_id = begin_run(conn, trigger="run", now=T0, code_version="test")
    body = b"observation_date,X\n2024-01-31,100\n"
    with transaction(conn):
        first = store_payload(conn, body, "text/csv", now=T0)
        second = store_payload(conn, body, "text/csv", now=T0)
    assert first == second == hashlib.sha256(body).hexdigest()
    assert conn.execute("SELECT COUNT(*) FROM raw_payload").fetchone()[0] == 1

    fetch_id = make_fetch(conn, run_id, payload_sha256=first)
    record_connector(
        conn,
        run_id=run_id,
        connector="test",
        status="ok",
        detail=None,
        started_at=T0,
        finished_at=T0,
    )
    with transaction(conn):
        assert (
            insert_observations(
                conn,
                [
                    obs("us_tga", "2024-01-31", 100.0, "2024-02-01T00:00:00Z"),
                    obs("us_m2", "2024-01-31", 50.0, "2024-02-01T00:00:00Z"),
                ],
                fetch_id=fetch_id,
                recorded_at=T0,
            )
            == 2
        )
    hwm_first = max_obs_id(conn)
    with transaction(conn):
        assert (
            insert_observations(
                conn,
                [obs("us_tga", "2024-01-31", 110.0, "2024-03-01T00:00:00Z")],
                fetch_id=fetch_id,
                recorded_at=T0,
            )
            == 1
        )
    hwm_second = max_obs_id(conn)
    assert hwm_second == hwm_first + 1

    early = snapshot(conn, hwm=hwm_first, policy="latest", asof_date="2024-12-31")
    late = snapshot(conn, hwm=hwm_second, policy="latest", asof_date="2024-12-31")
    assert early.loc[early.series_id == "us_tga", "value"].tolist() == [100.0]
    assert late.loc[late.series_id == "us_tga", "value"].tolist() == [110.0]
    assert late.loc[late.series_id == "us_m2", "value"].tolist() == [50.0]
    assert list(late.columns) == [
        "series_id",
        "obs_date",
        "value",
        "source_key",
        "role",
        "obs_id",
        "known_at",
    ]

    series = digest_rows("us_tga", "us_m2")
    with transaction(conn):
        print_id = insert_print(conn, make_print(obs_hwm=hwm_second, run_id=run_id), series)
    assert print_id is not None
    finish_run(conn, run_id, status="ok", report_json="{}", now=T0)

    row = print_row(conn, print_id)
    expected = make_print(obs_hwm=hwm_second, run_id=run_id)
    for column, value in expected.items():
        if column == "degraded":
            assert row[column] == 0
        else:
            assert row[column] == value, column
    assert row["print_id"] == print_id
    assert row["score"] == 0.006691868082201507
    stored = print_series_rows(conn, print_id)
    assert [r["series_id"] for r in stored] == ["us_m2", "us_tga"]
    assert stored[0]["source_keys"] == '["SRC"]'
    assert [p["print_id"] for p in prints(conn)] == [print_id]
    assert prints(conn, origin="backfill") == []

    # A second handle reads the same data and cannot write.
    reader = open_reader(conn.execute("PRAGMA database_list").fetchone()[2])
    try:
        assert print_row(reader, print_id)["band"] == "Neutral"
    finally:
        reader.close()
