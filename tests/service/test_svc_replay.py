"""A replayed vintage reproduces a stored print, and gli verify --replay rebuilds the observations (SC1, D-02, T-4-59).

Offline. The store is the one ``gli backfill`` builds from the recorded history. A later vintage is
a recorded-origin copy of the WALCL payload with one August 2026 value revised, ingested through
``ingest_payload`` like any payload; the older prints must still verify from their own high-water
marks, and a re-backfill stores a revision only where the inputs changed.
"""

from __future__ import annotations

import datetime as dt
import json
import sqlite3
import zlib

import pytest
import svc_stores
from svc_stores import copy_store, damage, findings, run_cli, summary
from svc_support import FakeClock

from gli import connectors, prints
from gli.connectors.base import Payload
from gli.connectors.catalog import load_catalog
from gli.ingest import ingest_payload
from gli.redact import canonical_url
from gli.store import open_reader, open_writer, reader

WALCL = "tests/fixtures_history/fred/fredgraph_walcl.csv"
REVISED_DATE = "2026-08-12"
LATER_VINTAGE = "2026-12-02T00:00:00Z"
LATER_CLOCK = dt.datetime(2026, 12, 3, 12, 0, 0, tzinfo=dt.UTC)


@pytest.fixture(scope="module")
def built(tmp_path_factory, repo_root):
    return svc_stores.backfill_store(tmp_path_factory, repo_root)


@pytest.fixture
def work(built, tmp_path):
    return copy_store(built, tmp_path / "gli.db")


def verify(db, repo_root, *extra):
    return run_cli(["verify", "--json", *extra], db, repo_root)


def one(db, sql, params=()):
    raw = sqlite3.connect(db)
    try:
        return raw.execute(sql, params).fetchone()[0]
    finally:
        raw.close()


def ingest_revised_vintage(db, repo_root):
    """Ingest a later copy of the WALCL payload with one 2026-08 value revised; returns the new row count."""
    text = (repo_root / WALCL).read_text(encoding="utf-8")
    old = next(line for line in text.splitlines() if line.startswith(REVISED_DATE))
    value = int(old.split(",")[1])
    revised = text.replace(old, f"{REVISED_DATE},{value + 100000}")
    assert revised != text
    meta = json.loads((repo_root / WALCL).with_name("fredgraph_walcl.meta.json").read_text(encoding="utf-8"))
    connector = connectors.load("fred")
    payload = Payload(
        connector="fred",
        connector_version=connector.version,
        source_key=connector.source_key_for(meta["url"]),
        route="fredgraph",
        url_redacted=canonical_url(meta["url"]),
        status=200,
        content_type="application/csv",
        body=revised.encode("utf-8"),
        fetched_at=LATER_VINTAGE,
        origin="recorded",
    )
    conn = open_writer(db)
    try:
        outcome = ingest_payload(conn, connector, payload, run_id=None, now=LATER_VINTAGE, catalog=load_catalog())
    finally:
        conn.close()
    assert outcome.parse_ok
    return outcome.rows_new


# -- --replay on a clean store ----------------------------------------------------------


def test_replay_rebuilds_every_observation_from_the_stored_payloads(work, repo_root):
    code, out, err = verify(work, repo_root, "--replay")
    assert code == 0, (out[-2000:], err)
    assert findings(out) == []
    assert summary(out)["checks"][-1] == "replay"


def test_replay_does_not_write_the_checked_store(work, repo_root):
    before = svc_stores.file_digest(work)
    assert verify(work, repo_root, "--replay")[0] == 0
    assert svc_stores.file_digest(work) == before


def test_replay_names_a_payload_whose_bytes_were_altered(work, repo_root):
    key = one(
        work,
        "SELECT payload_sha256 FROM source_fetch WHERE request_redacted LIKE '%WALCL%' AND payload_sha256 IS NOT NULL LIMIT 1",
    )
    damage(work, [("UPDATE raw_payload SET body = ? WHERE sha256 = ?", (zlib.compress(b"observation_date,WALCL\n"), key))])
    code, out, _err = verify(work, repo_root, "--replay")
    assert code == 1
    tables = {f["table"] for f in findings(out) if "table" in f}
    assert "raw_payload" in tables and "observation" in tables


def test_replay_names_a_stored_observation_it_cannot_reproduce(work, repo_root):
    obs_id = one(work, "SELECT obs_id FROM observation WHERE series_id = 'us_m2' ORDER BY obs_date DESC LIMIT 1")
    damage(work, [("UPDATE observation SET value = value * 2 WHERE obs_id = ?", (obs_id,))])
    code, out, _err = verify(work, repo_root, "--replay")
    assert code == 1
    named = [f for f in findings(out) if f.get("table") == "observation"]
    assert named and all(f["key"].startswith("us_m2 ") for f in named)


def test_replay_reports_parser_drift(work, repo_root):
    damage(work, ["UPDATE source_fetch SET connector_version = '0.0-old' WHERE fetch_id = (SELECT MIN(fetch_id) FROM source_fetch)"])
    code, out, _err = verify(work, repo_root, "--replay")
    assert code == 1
    problems = [f["problem"] for f in findings(out) if f.get("table") == "source_fetch"]
    assert any(p.startswith("parser drift") for p in problems), problems


def test_replay_reports_an_unknown_connector_as_not_replayable_without_importing_it(work, repo_root):
    damage(work, ["UPDATE source_fetch SET connector = 'os' WHERE fetch_id = (SELECT MIN(fetch_id) FROM source_fetch)"])
    code, out, _err = verify(work, repo_root, "--replay")
    assert code == 1
    problems = [f["problem"] for f in findings(out) if f.get("table") == "source_fetch"]
    assert any(p.startswith("not replayable") for p in problems), problems


# -- the replayed vintage ---------------------------------------------------------------


def test_an_old_print_still_verifies_after_a_later_vintage_revises_its_data(work, repo_root):
    stored = [dict(zip(("print_id", "inputs_hash", "obs_hwm"), r, strict=False)) for r in _rows(work, "SELECT print_id, inputs_hash, obs_hwm FROM print")]
    assert ingest_revised_vintage(work, repo_root) == 1
    top = one(work, "SELECT MAX(obs_id) FROM observation")
    assert top > max(r["obs_hwm"] for r in stored), "the revision sits above every stored high-water mark"
    code, out, _err = verify(work, repo_root)
    assert code == 0 and findings(out) == []
    # teeth: read at the new high-water mark, the 2026-08 print would have other inputs
    conn = open_reader(work)
    try:
        row = next(r for r in _print_rows(conn) if r["ref_period"] == "2026-08")
        params = prints.load_params(conn, row["methodology_hash"])
        spec = prints.SnapshotSpec(top, row["vintage_policy"], row["asof_date"], row["known_at_cutoff"])
        now = prints.compute(conn, params, row["methodology_hash"], kind="final", ref_period="2026-08", spec=spec)
        assert now.inputs_hash != row["inputs_hash"]
    finally:
        conn.close()


def test_a_re_backfill_stores_a_revision_only_where_the_inputs_changed(work, repo_root):
    ingest_revised_vintage(work, repo_root)
    before = {r[0]: (r[1], r[2]) for r in _rows(work, "SELECT ref_period, revision, inputs_hash FROM print")}
    assert {rev for rev, _hash in before.values()} == {0}
    code, out, err = run_cli(
        ["backfill", "--policy", "latest", "--from", "2026-07", "--to", "2026-09", "--json"],
        work,
        repo_root,
        clock=FakeClock(LATER_CLOCK),
    )
    assert code == 0, err
    report = json.loads(out)
    assert (report["prints_stored"], report["prints_existing"]) == (2, 1)
    rows = _rows(work, "SELECT ref_period, revision, inputs_hash FROM print ORDER BY print_id")
    assert [(r[0], r[1]) for r in rows] == [
        ("2026-07", 0),
        ("2026-08", 0),
        ("2026-09", 0),
        ("2026-08", 1),
        ("2026-09", 1),
    ]
    by_month = {(r[0], r[1]): r[2] for r in rows}
    assert by_month[("2026-08", 1)] != by_month[("2026-08", 0)]
    assert by_month[("2026-09", 1)] != by_month[("2026-09", 0)]
    code, out, _err = verify(work, repo_root)
    assert code == 0 and summary(out)["checked_prints"] == 5
    code, out, _err = verify(work, repo_root, "--replay")
    assert code == 0, out[-2000:]


def _rows(db, sql):
    raw = sqlite3.connect(db)
    try:
        return raw.execute(sql).fetchall()
    finally:
        raw.close()


def _print_rows(conn):
    return reader.prints(conn)
