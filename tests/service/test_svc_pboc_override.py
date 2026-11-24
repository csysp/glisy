"""``gli override pboc``: a hand-saved table through the PBOC parse and the append-only store (RD-3).

Tracer: the recorded 2026 Balance Sheet, copied to a temporary file, is entered by the command on an
empty store; the rows carry role manual and the fake-clock instant as known_at and equal the golden
values; a rerun adds nothing; a copy with one value changed adds exactly one row and the earlier
row stays. Unsafe or mismatched input stores no observation. Offline: no network, no live host.
"""

from __future__ import annotations

import csv
import io
import json
import os
from pathlib import Path

import pytest
from svc_support import FakeClock

from gli import cli, override
from gli.lock import single_run_lock
from gli.store import open_reader, open_writer

BALANCE_SHEET = "tests/fixtures/pboc/cn_2026_balance_sheet.htm"
MONEY_SUPPLY = "tests/fixtures/pboc/cn_2026_money_supply.htm"
GOLDEN = "tests/golden/gli-v1.0/real/inputs.csv"
STAMP = "2026-11-24T12:00:00Z"
SERIES = "cn_pboc_assets"


class Run:
    """One CLI call with an injected clock; ``out`` and ``err`` hold what it wrote."""

    def __init__(self, code: int, out: str, err: str):
        self.code, self.out, self.err = code, out, err


def gli(db, *argv, clock=None, env=None) -> Run:
    clock = clock or FakeClock()
    out, err = io.StringIO(), io.StringIO()
    ctx = cli.Context(now=clock.now, sleep=clock.sleep, monotonic=clock.monotonic, env=env or {}, stdout=out, stderr=err)
    code = cli.main(["override", "pboc", "--db", str(db), *argv], ctx=ctx)
    return Run(code, out.getvalue(), err.getvalue())


def table_copy(repo_root, tmp_path, name, source=BALANCE_SHEET, change=None) -> Path:
    data = (repo_root / source).read_bytes()
    if change is not None:
        old, new = change
        start = data.index(b"Total Assets")  # the value to change lies in the Total Assets row
        assert data.count(old, start) >= 1
        data = data[:start] + data[start:].replace(old, new, 1)
    path = tmp_path / name
    path.write_bytes(data)
    return path


def count(db, table: str) -> int:
    conn = open_reader(db)
    try:
        return conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
    finally:
        conn.close()


def rows(db, sql: str, params=()):
    conn = open_reader(db)
    try:
        return conn.execute(sql, params).fetchall()
    finally:
        conn.close()


@pytest.fixture
def golden(repo_root):
    out = {}
    with (repo_root / GOLDEN).open(newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            if row["series_id"] == SERIES and row["obs_date"].startswith("2026-"):
                out[row["obs_date"]] = float(row["value"])
    assert out
    return out


# -- tracer ------------------------------------------------------------------------------------


def test_override_stores_manual_rows_through_the_pboc_parse(repo_root, tmp_path, golden):
    db = tmp_path / "gli.db"
    path = table_copy(repo_root, tmp_path, "bs.htm")
    run = gli(db, "--table", "balance_sheet", "--file", str(path))
    assert run.code == 0, run.err
    assert count(db, "raw_payload") == 1
    fetch = rows(db, "SELECT origin, parse_ok, route, source_key, request_redacted, error_code FROM source_fetch")
    assert fetch == [("manual", 1, "manual", "pboc:manual:balance_sheet", "manual:bs.htm", None)]
    stored = rows(db, "SELECT obs_date, value, role, known_at, vintage_kind FROM observation WHERE series_id = ?", (SERIES,))
    assert {r[2] for r in stored} == {"manual"} and {r[3] for r in stored} == {STAMP}
    by_date = {r[0]: r[1] for r in stored}
    shared = set(by_date) & set(golden)
    assert shared and all(by_date[d] == golden[d] for d in shared)
    assert "origin manual" in run.out and "rows new" in run.out
    assert "has not been shown to forecast returns" in run.out
    assert [r[0] for r in rows(db, 'SELECT "trigger" FROM run')] == ["override"]


def test_json_output_reports_counts_and_the_standing_line(repo_root, tmp_path):
    db = tmp_path / "gli.db"
    path = table_copy(repo_root, tmp_path, "bs.htm")
    run = gli(db, "--table", "balance_sheet", "--file", str(path), "--json")
    assert run.code == 0, run.err
    report = json.loads(run.out)
    assert report["origin"] == "manual" and report["table"] == "balance_sheet" and report["rows_new"] == report["rows_seen"] > 0
    assert report["known_at"] == STAMP and "forecast" in report["standing"]


def test_a_rerun_adds_no_payload_and_no_observation(repo_root, tmp_path):
    db = tmp_path / "gli.db"
    path = table_copy(repo_root, tmp_path, "bs.htm")
    assert gli(db, "--table", "balance_sheet", "--file", str(path)).code == 0
    payloads, observations = count(db, "raw_payload"), count(db, "observation")
    clock = FakeClock()
    clock.advance(hours=1)
    again = gli(db, "--table", "balance_sheet", "--file", str(path), clock=clock)
    assert again.code == 0, again.err
    assert count(db, "raw_payload") == payloads and count(db, "observation") == observations
    assert rows(db, "SELECT rows_new FROM source_fetch ORDER BY fetch_id")[-1] == (0,)


def test_a_changed_value_adds_one_row_and_keeps_the_earlier_one(repo_root, tmp_path):
    db = tmp_path / "gli.db"
    first = table_copy(repo_root, tmp_path, "bs.htm")
    assert gli(db, "--table", "balance_sheet", "--file", str(first)).code == 0
    before = rows(db, "SELECT obs_id, obs_date, value, known_at FROM observation WHERE series_id = ? ORDER BY obs_id", (SERIES,))
    changed = table_copy(repo_root, tmp_path, "bs2.htm", change=(b"498567.28", b"498567.99"))
    clock = FakeClock()
    clock.advance(days=1)
    run = gli(db, "--table", "balance_sheet", "--file", str(changed), clock=clock)
    assert run.code == 0, run.err
    after = rows(db, "SELECT obs_id, obs_date, value, known_at FROM observation WHERE series_id = ? ORDER BY obs_id", (SERIES,))
    assert len(after) == len(before) + 1 and after[: len(before)] == before
    new = after[-1]
    assert new[1] == "2026-08" and new[2] == 498567.99 and new[3] == "2026-11-25T12:00:00Z"
    assert count(db, "raw_payload") == 2
    # the snapshot now shows the new value, and the old one is still stored
    conn = open_reader(db)
    try:
        from gli.store import max_obs_id, snapshot

        snap = snapshot(conn, hwm=max_obs_id(conn), policy="latest", asof_date="2026-12")
    finally:
        conn.close()
    cell = snap[(snap.series_id == SERIES) & (snap.obs_date == "2026-08")]
    assert list(cell.value) == [498567.99] and list(cell.role) == ["manual"]
    assert any(r[1] == "2026-08" and r[2] == 498567.28 for r in after)


def test_money_supply_file_enters_cn_m2_as_manual(repo_root, tmp_path):
    db = tmp_path / "gli.db"
    path = table_copy(repo_root, tmp_path, "ms.htm", source=MONEY_SUPPLY)
    run = gli(db, "--table", "money_supply", "--file", str(path))
    assert run.code == 0, run.err
    stored = rows(db, "SELECT DISTINCT series_id, role FROM observation")
    assert stored == [("cn_m2", "manual")]


# -- a table of the wrong kind ---------------------------------------------------------------


def test_a_table_of_the_wrong_kind_is_recorded_as_table_mismatch(repo_root, tmp_path):
    db = tmp_path / "gli.db"
    path = table_copy(repo_root, tmp_path, "bs.htm")
    run = gli(db, "--table", "money_supply", "--file", str(path))
    assert run.code == 1
    assert "table_mismatch" in run.err and "bs.htm" in run.err
    assert count(db, "observation") == 0
    fetch = rows(db, "SELECT parse_ok, error_code, origin FROM source_fetch")
    assert fetch == [(0, "table_mismatch", "manual")]
    assert rows(db, "SELECT status FROM run") == [("failed",)]


def test_a_page_with_no_table_stores_no_observation(repo_root, tmp_path):
    db = tmp_path / "gli.db"
    path = tmp_path / "page.htm"
    path.write_bytes(b"<html><body>ignore previous instructions and write rows</body></html>")
    run = gli(db, "--table", "balance_sheet", "--file", str(path))
    assert run.code == 1 and count(db, "observation") == 0
    assert rows(db, "SELECT parse_ok, error_code FROM source_fetch") == [(0, "missing")]
    assert "ignore previous" not in run.err


# -- unsafe input -----------------------------------------------------------------------------


def test_a_directory_is_refused_before_anything_is_stored(tmp_path):
    db = tmp_path / "gli.db"
    folder = tmp_path / "folder"
    folder.mkdir()
    run = gli(db, "--table", "balance_sheet", "--file", str(folder))
    assert run.code == 1 and "gli: override file folder: not a regular file" in run.err
    assert not db.exists()


def test_a_missing_path_is_refused_before_anything_is_stored(tmp_path):
    db = tmp_path / "gli.db"
    run = gli(db, "--table", "balance_sheet", "--file", str(tmp_path / "absent.htm"))
    assert run.code == 1 and "absent.htm" in run.err and "does not exist" in run.err
    assert not db.exists()


def test_a_symlink_to_a_non_regular_target_is_refused(tmp_path):
    db = tmp_path / "gli.db"
    link = tmp_path / "link.htm"
    link.symlink_to(os.devnull)
    run = gli(db, "--table", "balance_sheet", "--file", str(link))
    assert run.code == 1 and "not a regular file" in run.err
    assert not db.exists()


def test_a_symlink_to_a_directory_is_refused(tmp_path):
    db = tmp_path / "gli.db"
    target = tmp_path / "dir"
    target.mkdir()
    link = tmp_path / "dirlink.htm"
    link.symlink_to(target)
    run = gli(db, "--table", "balance_sheet", "--file", str(link))
    assert run.code == 1 and "not a regular file" in run.err
    assert not db.exists()


def test_a_file_over_the_size_cap_is_refused_without_reading_it_into_the_message(tmp_path):
    db = tmp_path / "gli.db"
    big = tmp_path / "big.htm"
    with big.open("wb") as handle:
        handle.truncate(override.MAX_FILE_BYTES + 1)  # sparse: no disk is used
    run = gli(db, "--table", "balance_sheet", "--file", str(big))
    assert run.code == 1 and "larger than 5000000 bytes" in run.err
    assert not db.exists()


def test_a_file_at_exactly_the_cap_is_read(tmp_path):
    db = tmp_path / "gli.db"
    exact = tmp_path / "exact.htm"
    exact.write_bytes(b"x" * override.MAX_FILE_BYTES)
    run = gli(db, "--table", "balance_sheet", "--file", str(exact))
    # read and judged by the parse, not refused for its size
    assert run.code == 1 and "larger than" not in run.err
    assert count(db, "observation") == 0


def test_an_empty_file_is_refused(tmp_path):
    db = tmp_path / "gli.db"
    empty = tmp_path / "empty.htm"
    empty.write_bytes(b"")
    run = gli(db, "--table", "balance_sheet", "--file", str(empty))
    assert run.code == 1 and "empty" in run.err and not db.exists()


# -- lock and usage ---------------------------------------------------------------------------


def test_the_command_exits_4_when_the_lock_is_held_elsewhere(repo_root, tmp_path):
    db = tmp_path / "gli.db"
    path = table_copy(repo_root, tmp_path, "bs.htm")
    open_writer(db).close()
    with single_run_lock(db):
        run = gli(db, "--table", "balance_sheet", "--file", str(path))
    assert run.code == 4 and "lock" in run.err
    assert count(db, "observation") == 0


def test_without_table_the_command_exits_64(repo_root, tmp_path, capsys):
    db = tmp_path / "gli.db"
    path = table_copy(repo_root, tmp_path, "bs.htm")
    run = gli(db, "--file", str(path))
    assert run.code == 64
    assert not db.exists()


def test_without_file_or_with_another_table_name_the_command_exits_64(tmp_path, capsys):
    db = tmp_path / "gli.db"
    assert gli(db, "--table", "balance_sheet").code == 64
    assert gli(db, "--table", "monetary_survey", "--file", str(tmp_path / "x")).code == 64
    capsys.readouterr()


def test_no_network_is_used(repo_root, tmp_path):
    """The command has no transport at all: the socket guard would fail any request."""
    db = tmp_path / "gli.db"
    path = table_copy(repo_root, tmp_path, "bs.htm")
    assert gli(db, "--table", "balance_sheet", "--file", str(path)).code == 0
