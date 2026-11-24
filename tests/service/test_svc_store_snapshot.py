"""Vintage store: the end-to-end tracer and the snapshot, idempotence and scale rules.

Offline and synthetic only: every value here is made up for the test.
"""

from __future__ import annotations

import datetime
import hashlib
import os
import sqlite3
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


# ---------------------------------------------------------------------------
# Idempotent observation rules and source precedence
# ---------------------------------------------------------------------------


@pytest.fixture
def fetch_id(conn):
    return make_fetch(conn)


def ingest(conn, fetch_id, rows):
    with transaction(conn):
        return insert_observations(conn, rows, fetch_id=fetch_id, recorded_at=T0)


def latest(conn, **over):
    args = {"hwm": max_obs_id(conn), "policy": "latest", "asof_date": "2099-12-31"}
    args.update(over)
    return snapshot(conn, **args)


def count_rows(conn):
    return conn.execute("SELECT COUNT(*) FROM observation").fetchone()[0]


def test_equal_value_is_dropped_and_changed_value_kept(conn, fetch_id):
    row = obs("s", "2024-01-31", 1.0, "2024-02-01T00:00:00Z")
    assert ingest(conn, fetch_id, [row]) == 1
    assert ingest(conn, fetch_id, [dict(row, known_at="2024-02-08T00:00:00Z")]) == 0
    assert new_observation_rows(conn, [row]) == []
    assert ingest(conn, fetch_id, [dict(row, value=2.0, known_at="2024-03-01T00:00:00Z")]) == 1
    assert count_rows(conn) == 2
    assert latest(conn)["value"].tolist() == [2.0]


def test_duplicates_inside_one_batch_count_once(conn, fetch_id):
    row = obs("s", "2024-01-31", 1.0, "2024-02-01T00:00:00Z")
    assert ingest(conn, fetch_id, [row, dict(row)]) == 1


def test_first_seen_blank_is_never_stored_but_a_withdrawal_is(conn, fetch_id):
    blank = obs("s", "2024-01-31", None, "2024-02-01T00:00:00Z")
    nan = obs("s", "2024-01-30", float("nan"), "2024-02-01T00:00:00Z")
    assert ingest(conn, fetch_id, [blank, nan]) == 0
    assert count_rows(conn) == 0

    assert ingest(conn, fetch_id, [obs("s", "2024-01-31", 5.0, "2024-02-02T00:00:00Z")]) == 1
    assert latest(conn)["obs_date"].tolist() == ["2024-01-31"]
    # The source later withdraws the value: a NULL row is kept and the date disappears.
    withdrawal = obs("s", "2024-01-31", None, "2024-03-01T00:00:00Z")
    assert ingest(conn, fetch_id, [withdrawal]) == 1
    assert latest(conn).empty
    # A repeated blank is not stored again, and a real value after it is.
    assert ingest(conn, fetch_id, [dict(withdrawal, known_at="2024-04-01T00:00:00Z")]) == 0
    assert ingest(conn, fetch_id, [obs("s", "2024-01-31", 6.0, "2024-05-01T00:00:00Z")]) == 1
    assert latest(conn)["value"].tolist() == [6.0]
    # An old snapshot still shows the value that was visible then.
    assert snapshot(conn, hwm=1, policy="latest", asof_date="2099-12-31")["value"].tolist() == [5.0]


def test_fallback_never_shadows_primary_or_manual(conn, fetch_id):
    ingest(conn, fetch_id, [obs("s", "2024-01-31", 1.0, "2024-02-01T00:00:00Z", role="primary")])
    ingest(conn, fetch_id, [obs("m", "2024-01-31", 7.0, "2024-02-01T00:00:00Z", role="manual")])
    before = count_rows(conn)
    rows = [
        obs("s", "2024-01-31", 1.5, "2024-02-02T00:00:00Z", role="fallback", source="ALT"),
        obs("m", "2024-01-31", 8.0, "2024-02-02T00:00:00Z", role="fallback", source="ALT"),
    ]
    assert ingest(conn, fetch_id, rows) == 0
    assert count_rows(conn) == before
    # Inside one batch, a fallback listed after a primary row for the date is dropped too.
    batch = [
        obs("t", "2024-01-31", 3.0, "2024-02-01T00:00:00Z", role="primary"),
        obs("t", "2024-01-31", 3.5, "2024-02-01T00:00:00Z", role="fallback", source="ALT"),
    ]
    assert [r["role"] for r in new_observation_rows(conn, batch)] == ["primary"]


def test_fallback_is_kept_without_primary_and_primary_upgrades_provenance(conn, fetch_id):
    fallback = obs("s", "2024-01-31", 4.0, "2024-02-01T00:00:00Z", role="fallback", source="ALT")
    assert ingest(conn, fetch_id, [fallback]) == 1
    assert latest(conn)["source_key"].tolist() == ["ALT"]
    # A primary row with the SAME value is still kept: provenance upgrade.
    primary = obs("s", "2024-01-31", 4.0, "2024-02-02T00:00:00Z", role="primary", source="MAIN")
    assert ingest(conn, fetch_id, [primary]) == 1
    snap = latest(conn)
    assert snap["source_key"].tolist() == ["MAIN"]
    assert snap["role"].tolist() == ["primary"]
    # And once upgraded, the same primary value is not stored again.
    assert ingest(conn, fetch_id, [dict(primary, known_at="2024-02-09T00:00:00Z")]) == 0


# ---------------------------------------------------------------------------
# Snapshot policies
# ---------------------------------------------------------------------------


def test_strict_policy_hides_rows_known_after_the_cutoff(conn, fetch_id):
    ingest(conn, fetch_id, [obs("s", "2024-01-31", 1.0, "2024-02-01T00:00:00Z")])
    ingest(conn, fetch_id, [obs("s", "2024-01-31", 2.0, "2024-03-01T00:00:00Z")])
    ingest(conn, fetch_id, [obs("n", "2024-01-31", 9.0, "2024-04-01T00:00:00Z")])
    hwm = max_obs_id(conn)
    strict = snapshot(
        conn, hwm=hwm, policy="strict", asof_date="2099-12-31", cutoff="2024-02-15T00:00:00Z"
    )
    assert strict["series_id"].tolist() == ["s"]
    assert strict["value"].tolist() == [1.0]
    wide = snapshot(
        conn, hwm=hwm, policy="strict", asof_date="2099-12-31", cutoff="2024-03-01T00:00:00Z"
    )
    assert dict(zip(wide["series_id"], wide["value"], strict=True)) == {"s": 2.0}
    with pytest.raises(ValueError):
        snapshot(conn, hwm=hwm, policy="strict", asof_date="2099-12-31")
    with pytest.raises(ValueError):
        snapshot(conn, hwm=hwm, policy="bogus", asof_date="2099-12-31")


def test_us_pit_policy_uses_pit_rows_only_for_the_named_series(conn, fetch_id):
    ingest(conn, fetch_id, [obs("us_tga", "2024-01-31", 100.0, "2024-02-01T00:00:00Z", kind="pit")])
    ingest(conn, fetch_id, [obs("us_tga", "2024-01-31", 150.0, "2024-06-01T00:00:00Z", kind="pit")])
    ingest(conn, fetch_id, [obs("us_tga", "2024-01-31", 200.0, "2024-01-15T00:00:00Z")])
    ingest(conn, fetch_id, [obs("us_m2", "2024-01-31", 50.0, "2024-07-01T00:00:00Z")])
    hwm = max_obs_id(conn)
    snap = snapshot(
        conn,
        hwm=hwm,
        policy="us_pit",
        asof_date="2099-12-31",
        cutoff="2024-03-01T00:00:00Z",
        pit_series=["us_tga"],
    )
    values = dict(zip(snap["series_id"], snap["value"], strict=True))
    # us_tga: only pit rows known by the cutoff (100), not the later pit row, not the snapshot row.
    # us_m2: not a pit series, so its latest row shows even though it is known after the cutoff.
    assert values == {"us_tga": 100.0, "us_m2": 50.0}
    with pytest.raises(ValueError):
        snapshot(conn, hwm=hwm, policy="us_pit", asof_date="2099-12-31", pit_series=["us_tga"])
    # Policy latest ignores known_at and vintage kind entirely: the newest row wins.
    snap_latest = snapshot(conn, hwm=hwm, policy="latest", asof_date="2099-12-31")
    assert dict(zip(snap_latest["series_id"], snap_latest["value"], strict=True)) == {
        "us_m2": 50.0,
        "us_tga": 150.0,
    }


def test_asof_date_and_high_water_mark_bound_the_snapshot(conn, fetch_id):
    ingest(
        conn,
        fetch_id,
        [
            obs("s", "2024-01-31", 1.0, "2024-02-01T00:00:00Z"),
            obs("s", "2024-02-29", 2.0, "2024-03-01T00:00:00Z"),
        ],
    )
    hwm_before_revision = max_obs_id(conn)
    ingest(conn, fetch_id, [obs("s", "2024-01-31", 1.1, "2024-04-01T00:00:00Z")])
    january = snapshot(conn, hwm=hwm_before_revision, policy="latest", asof_date="2024-01-31")
    assert january["obs_date"].tolist() == ["2024-01-31"]
    # A later revision does not change a snapshot taken at the earlier mark.
    old = snapshot(conn, hwm=hwm_before_revision, policy="latest", asof_date="2099-12-31")
    assert old["value"].tolist() == [1.0, 2.0]
    assert latest(conn)["value"].tolist() == [1.1, 2.0]
    assert snapshot(conn, hwm=0, policy="latest", asof_date="2099-12-31").empty


def test_recent_values_returns_latest_visible_newest_first(conn, fetch_id):
    ingest(
        conn,
        fetch_id,
        [obs("s", f"2024-0{m}-28", float(m), "2024-06-01T00:00:00Z") for m in range(1, 6)],
    )
    ingest(conn, fetch_id, [obs("s", "2024-05-28", 55.0, "2024-07-01T00:00:00Z")])
    assert recent_values(conn, "s", 2) == [("2024-05-28", 55.0), ("2024-04-28", 4.0)]
    assert recent_values(conn, "absent", 3) == []


# ---------------------------------------------------------------------------
# Float round trip
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "value", [0.006691868082201507, 0.1 + 0.2, 1 / 3, 1e-300, 123456789.12345678]
)
def test_real_values_round_trip_exactly(conn, fetch_id, value):
    ingest(conn, fetch_id, [obs("s", "2024-01-31", value, "2024-02-01T00:00:00Z")])
    got = latest(conn)["value"].tolist()[0]
    assert repr(got) == repr(value)
    assert got == value


# ---------------------------------------------------------------------------
# Prints: idempotency key and revisions
# ---------------------------------------------------------------------------


def test_insert_print_is_idempotent_and_revisions_count_up(conn):
    begin_run(conn, trigger="run", now=T0, code_version="t")
    store_methodology(conn, version="test", sha256=METHOD_SHA, body=METHOD_BODY, now=T0)
    assert next_revision(conn, kind="preliminary", ref_period="2024-01", origin="live") == 1
    with transaction(conn):
        first = insert_print(conn, make_print(), digest_rows("a"))
    assert first is not None

    def counts():
        return (
            conn.execute("SELECT COUNT(*) FROM print").fetchone()[0],
            conn.execute("SELECT COUNT(*) FROM print_series").fetchone()[0],
        )

    before = counts()
    with transaction(conn):
        assert insert_print(conn, make_print(), digest_rows("a", "b")) is None
    assert before == counts() == (1, 1)
    assert (
        print_exists(
            conn,
            kind="preliminary",
            ref_period="2024-01",
            revision=1,
            methodology_hash=METHOD_SHA,
            inputs_hash="ih-1",
        )
        == first
    )
    assert next_revision(conn, kind="preliminary", ref_period="2024-01", origin="live") == 2
    assert next_revision(conn, kind="preliminary", ref_period="2024-02", origin="live") == 1
    assert next_revision(conn, kind="final", ref_period="2024-01", origin="live") == 1
    with transaction(conn):
        second = insert_print(conn, make_print(revision=2, inputs_hash="ih-2"), digest_rows("a"))
    assert second not in (None, first)
    assert [p["revision"] for p in prints(conn, kind="preliminary")] == [1, 2]


def test_failed_print_insert_leaves_no_partial_rows(conn):
    begin_run(conn, trigger="run", now=T0, code_version="t")
    store_methodology(conn, version="test", sha256=METHOD_SHA, body=METHOD_BODY, now=T0)
    bad_series = digest_rows("a")
    bad_series[0]["series_digest"] = None  # NOT NULL violation after the print row is written
    with pytest.raises(sqlite3.IntegrityError):
        insert_print(conn, make_print(), bad_series)
    assert not conn.in_transaction
    assert conn.execute("SELECT COUNT(*) FROM print").fetchone()[0] == 0


# ---------------------------------------------------------------------------
# Scale
# ---------------------------------------------------------------------------


def test_full_history_snapshot_of_100k_rows_is_fast(conn, fetch_id):
    base = datetime.date(2000, 1, 1)
    rows = []
    for sid in (f"s{i}" for i in range(10)):
        for day in range(9500):
            date = (base + datetime.timedelta(days=day)).isoformat()
            rows.append(
                (sid, date, float(day), "2024-02-01T00:00:00Z", T0, "snapshot", "primary", fetch_id, "S", None)
            )
    for row in rows[: len(rows) // 20]:  # about 5 percent revisions
        rows.append((row[0], row[1], row[2] + 1.0, "2024-06-01T00:00:00Z", *row[4:]))
    with transaction(conn):
        conn.executemany(
            "INSERT INTO observation (series_id, obs_date, value, known_at, recorded_at, "
            "vintage_kind, role, fetch_id, source_key, flag) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            rows,
        )
    assert count_rows(conn) >= 99_000
    started = time.perf_counter()
    snap = latest(conn)
    elapsed = time.perf_counter() - started
    assert len(snap) == 95_000
    assert elapsed < 2.0, f"snapshot took {elapsed:.2f}s"
