"""Ingestion: recorded bytes through a contract connector into the store (RD-2, RS-2).

Tracer: the recorded WALCL history is ingested, re-ingested as a no-op, and a copy with a unit
error planted in its last value is quarantined. Offline: a minimal connector built on
``gli.connectors.parsers`` stands in for the wave-3 FRED connector (never imported here).
"""

from __future__ import annotations

from pathlib import Path

import pytest
from svc_support import load_sidecar

from gli.connectors import parsers
from gli.connectors.base import Obs, ParseError, ParseResult, Payload
from gli.connectors.catalog import load_catalog
from gli.ingest import IngestOutcome, ingest_payload
from gli.store import max_obs_id, open_writer, snapshot

NOW = "2026-11-24T12:00:00Z"
SERIES = "us_fed_total_assets"
FIXTURE = Path("tests/fixtures_history/fred/fredgraph_walcl.csv")


class MiniFred:
    """The contract surface ingest needs, built on the shared parsers (no network, no fetch)."""

    name = "fred"
    version = "test-1"
    allowed_hosts = frozenset({"fred.stlouisfed.org"})
    routes = ()

    def requests(self, ctx):  # pragma: no cover - not used by ingest
        return ()

    def fallback_requests(self, ctx, series_ids):  # pragma: no cover - not used by ingest
        return ()

    def fetch(self, client, ctx):  # pragma: no cover - not used by ingest
        return ()

    def source_key_for(self, url):
        return "fred:WALCL"

    def parse(self, payload):
        try:
            rows, _skipped = parsers.parse_fredgraph(payload.body.decode("utf-8"), "WALCL")
        except ValueError as exc:
            raise ParseError(str(exc)) from exc
        observations = [
            Obs(SERIES, date, float(value), "fred:WALCL") for date, value in rows if date >= "2002-12"
        ]
        return ParseResult(observations, {SERIES: "Millions of U.S. Dollars"})


@pytest.fixture
def conn(tmp_path):
    connection = open_writer(tmp_path / "gli.db")
    yield connection
    connection.close()


@pytest.fixture(scope="module")
def catalog():
    return load_catalog()


@pytest.fixture(scope="module")
def recorded(pytestconfig):
    path = pytestconfig.rootpath / FIXTURE
    return path.read_bytes(), load_sidecar(path)


def payload_of(body: bytes, meta: dict, *, origin: str = "recorded") -> Payload:
    return Payload(
        connector="fred",
        connector_version="test-1",
        source_key="fred:WALCL",
        route="fredgraph",
        url_redacted=meta["url"],
        status=int(meta["status"]),
        content_type=meta["headers"]["content-type"],
        body=body,
        fetched_at=meta["fetched_utc"],
        origin=origin,
    )


def count(conn, table: str) -> int:
    return conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]


def ingest(conn, payload, catalog, *, run_id=None) -> IngestOutcome:
    return ingest_payload(conn, MiniFred(), payload, run_id=run_id, now=NOW, catalog=catalog)


def parsed_rows(body: bytes) -> list[tuple[str, float]]:
    rows, _ = parsers.parse_fredgraph(body.decode("utf-8"), "WALCL")
    return [(d, float(v)) for d, v in rows if d >= "2002-12"]


def stored_rows(conn) -> list[tuple[str, float]]:
    frame = snapshot(conn, hwm=max_obs_id(conn), policy="latest", asof_date="9999-12-31")
    return list(zip(frame["obs_date"], frame["value"], strict=True))


def test_recorded_bytes_are_ingested_into_the_store(conn, catalog, recorded):
    body, meta = recorded
    expected = parsed_rows(body)
    outcome = ingest(conn, payload_of(body, meta), catalog)

    assert outcome.parse_ok is True and outcome.error_code is None
    assert outcome.rows_seen == len(expected) == outcome.rows_new
    assert count(conn, "raw_payload") == 1
    assert count(conn, "source_fetch") == 1
    assert count(conn, "observation") == len(expected)
    assert stored_rows(conn) == expected

    fetch = conn.execute(
        "SELECT connector, connector_version, parse_ok, rows_seen, rows_new, origin, "
        "payload_sha256, error_code FROM source_fetch"
    ).fetchone()
    assert fetch[:6] == ("fred", "test-1", 1, len(expected), len(expected), "recorded")
    assert fetch[6] is not None and fetch[7] is None
    known = {row[0] for row in conn.execute("SELECT DISTINCT known_at FROM observation")}
    assert known == {meta["fetched_utc"]}


def test_reingesting_identical_bytes_adds_only_a_fetch_row(conn, catalog, recorded):
    body, meta = recorded
    first = ingest(conn, payload_of(body, meta), catalog)
    again = ingest(conn, payload_of(body, meta), catalog)

    assert again.parse_ok is True and again.rows_new == 0 and again.rows_seen == first.rows_seen
    assert again.fetch_id != first.fetch_id
    assert count(conn, "raw_payload") == 1
    assert count(conn, "observation") == first.rows_new
    assert count(conn, "source_fetch") == 2


def test_a_changed_value_adds_exactly_one_observation_and_keeps_older_snapshots(conn, catalog, recorded):
    body, meta = recorded
    ingest(conn, payload_of(body, meta), catalog)
    before_hwm = max_obs_id(conn)
    before = stored_rows(conn)
    lines = body.decode("utf-8").rstrip("\n").split("\n")
    date, value = lines[-1].split(",")
    lines[-1] = f"{date},{int(value) + 1}"
    revised = ("\n".join(lines) + "\n").encode("utf-8")

    outcome = ingest(conn, payload_of(revised, {**meta, "fetched_utc": "2026-11-18T20:00:00Z"}), catalog)

    assert outcome.parse_ok is True and outcome.rows_new == 1
    assert count(conn, "raw_payload") == 2
    assert max_obs_id(conn) == before_hwm + 1
    old = snapshot(conn, hwm=before_hwm, policy="latest", asof_date="9999-12-31")
    assert list(zip(old["obs_date"], old["value"], strict=True)) == before
    assert stored_rows(conn)[-1] == (date, float(int(value) + 1))


def test_a_planted_unit_error_is_quarantined_and_inserts_nothing(conn, catalog, recorded):
    body, meta = recorded
    first = ingest(conn, payload_of(body, meta), catalog)
    lines = body.decode("utf-8").rstrip("\n").split("\n")
    date, value = lines[-1].split(",")
    lines[-1] = f"{date},{float(value) / 1000}"
    bad = ("\n".join(lines) + "\n").encode("utf-8")

    outcome = ingest(conn, payload_of(bad, meta), catalog)

    assert outcome.parse_ok is False and outcome.error_code == "plausibility"
    assert outcome.rows_new == 0 and outcome.rows_seen == first.rows_seen
    assert count(conn, "observation") == first.rows_new
    assert count(conn, "raw_payload") == 2  # the raw bytes are kept for review
    row = conn.execute(
        "SELECT parse_ok, error_code, error_redacted, rows_new, payload_sha256 "
        "FROM source_fetch WHERE fetch_id = ?",
        (outcome.fetch_id,),
    ).fetchone()
    assert row[0] == 0 and row[1] == "plausibility" and row[3] == 0 and row[4] is not None
    assert f"band:{SERIES}:{date}" in row[2] and len(row[2]) <= 200
