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
from gli.connectors.base import FetchFailure, Obs, ParseError, ParseResult, Payload
from gli.connectors.catalog import load_catalog
from gli.ingest import IngestOutcome, ingest_payload, record_failure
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


# -- edge cases (plan 04-11, task 2) ---------------------------------------------------------


class Canned(MiniFred):
    """A connector whose parse answers with a prepared result or raises a prepared exception."""

    def __init__(self, result=None, error=None, name="fred"):
        self._result, self._error = result, error
        self.name = name

    def parse(self, payload):
        if self._error is not None:
            raise self._error
        return self._result


def small_payload(text: str, meta: dict, *, source_key="fred:WALCL") -> Payload:
    return Payload(
        connector="fred",
        connector_version="test-1",
        source_key=source_key,
        route="fredgraph",
        url_redacted=meta["url"],
        status=200,
        content_type="text/csv",
        body=text.encode("utf-8"),
        fetched_at="2026-11-18T09:00:00Z",
        origin="manual",
    )


def obs(date, value, *, role="primary", source="fred:WALCL", known_at=None):
    return Obs(SERIES, date, value, source, role=role, known_at=known_at)


def run_canned(conn, catalog, connector, text="x"):
    meta = {"url": "https://fred.stlouisfed.org/graph/fredgraph.csv?id=WALCL"}
    return ingest_payload(conn, connector, small_payload(text, meta), run_id=None, now=NOW, catalog=catalog)


def test_a_null_first_seen_value_adds_nothing(conn, catalog):
    result = ParseResult([obs("2026-11-04", None), obs("2026-11-11", 6758867.0)], {SERIES: "Millions of U.S. Dollars"})
    outcome = run_canned(conn, catalog, Canned(result))
    assert outcome.parse_ok is True and outcome.rows_seen == 2 and outcome.rows_new == 1
    assert [r[0] for r in conn.execute("SELECT obs_date FROM observation")] == ["2026-11-11"]


def test_a_fallback_row_for_a_date_with_a_primary_row_is_dropped(conn, catalog):
    unit = {SERIES: "Millions of U.S. Dollars"}
    run_canned(conn, catalog, Canned(ParseResult([obs("2026-11-11", 6758867.0)], unit)))
    other = Canned(
        ParseResult(
            [
                obs("2026-11-11", 6758000.0, role="fallback", source="fedboard:h41"),
                obs("2026-11-18", 6760000.0, role="fallback", source="fedboard:h41"),
            ],
            {},
        ),
        name="fedboard",
    )
    outcome = run_canned(conn, catalog, other, text="y")
    assert outcome.parse_ok is True and outcome.rows_seen == 2 and outcome.rows_new == 1
    rows = conn.execute("SELECT obs_date, role, value FROM observation ORDER BY obs_id").fetchall()
    assert rows == [("2026-11-11", "primary", 6758867.0), ("2026-11-18", "fallback", 6760000.0)]


def test_an_exception_inside_the_transaction_leaves_nothing_behind(conn, catalog):
    with pytest.raises(RuntimeError, match="boom"):
        run_canned(conn, catalog, Canned(error=RuntimeError("boom")))
    assert conn.in_transaction is False
    assert [count(conn, t) for t in ("raw_payload", "source_fetch", "observation")] == [0, 0, 0]


def test_a_fault_after_the_checks_rolls_back_the_payload_and_fetch_rows(conn, catalog, monkeypatch):
    unit = {SERIES: "Millions of U.S. Dollars"}

    def broken_insert(*args, **kwargs):
        raise RuntimeError("disk full")

    monkeypatch.setattr("gli.ingest.writer.insert_observations", broken_insert)
    with pytest.raises(RuntimeError, match="disk full"):
        run_canned(conn, catalog, Canned(ParseResult([obs("2026-11-11", 6758867.0)], unit)))
    assert conn.in_transaction is False
    assert [count(conn, t) for t in ("raw_payload", "source_fetch", "observation")] == [0, 0, 0]


def test_a_payload_that_cannot_be_parsed_is_quarantined_with_a_redacted_capped_error(conn, catalog, sentinel_key):
    message = f"cannot read https://fred.stlouisfed.org/x?api_key={sentinel_key}&id=WALCL " + "z" * 400
    outcome = run_canned(conn, catalog, Canned(error=ParseError(message, code="not_found")))
    assert outcome.parse_ok is False and outcome.error_code == "not_found" and outcome.rows_new == 0
    row = conn.execute(
        "SELECT parse_ok, error_code, error_redacted, payload_sha256, origin FROM source_fetch"
    ).fetchone()
    assert row[0] == 0 and row[1] == "not_found" and row[3] is not None and row[4] == "manual"
    assert sentinel_key not in row[2] and "****" in row[2] and len(row[2]) <= 200
    assert count(conn, "raw_payload") == 1 and count(conn, "observation") == 0
    plain = run_canned(conn, catalog, Canned(error=ValueError("unexpected header")), text="z")
    assert plain.error_code == "parse"


def test_a_wrong_unit_label_an_unknown_series_and_a_bad_timestamp_are_quarantined(conn, catalog):
    wrong_unit = ParseResult([obs("2026-11-11", 6758867.0)], {SERIES: "Billions of U.S. Dollars"})
    outcome = run_canned(conn, catalog, Canned(wrong_unit))
    assert outcome.error_code == "plausibility"
    assert f"unit:{SERIES}" in conn.execute("SELECT error_redacted FROM source_fetch").fetchone()[0]

    stray = ParseResult([Obs("not_a_series", "2026-11-11", 1.0, "x")], {})
    assert run_canned(conn, catalog, Canned(stray), text="b").error_code == "plausibility"

    stamped = ParseResult([obs("2026-11-11", 6758867.0, known_at="yesterday")], {SERIES: "Millions of U.S. Dollars"})
    assert run_canned(conn, catalog, Canned(stamped), text="c").error_code == "plausibility"
    assert count(conn, "observation") == 0 and count(conn, "source_fetch") == 3


def test_a_bare_date_known_at_is_stored_as_the_start_of_that_day(conn, catalog):
    unit = {SERIES: "Millions of U.S. Dollars"}
    run_canned(conn, catalog, Canned(ParseResult([obs("2026-11-11", 6758867.0, known_at="2026-11-12")], unit)))
    assert conn.execute("SELECT known_at FROM observation").fetchone()[0] == "2026-11-12T00:00:00Z"


def test_a_payload_with_no_source_key_is_quarantined_not_a_crash(conn, catalog):
    """``pboc.source_key_for`` can return None for a URL no allow-list accepts."""
    meta = {"url": "https://fred.stlouisfed.org/graph/fredgraph.csv?id=WALCL"}
    payload = small_payload("x", meta, source_key=None)
    unit = {SERIES: "Millions of U.S. Dollars"}
    connector = Canned(ParseResult([obs("2026-11-11", 6758867.0)], unit))
    outcome = ingest_payload(conn, connector, payload, run_id=None, now=NOW, catalog=catalog)
    assert outcome.parse_ok is False and outcome.error_code == "source_key" and outcome.rows_new == 0
    row = conn.execute("SELECT source_key, parse_ok, error_code FROM source_fetch").fetchone()
    assert row == ("unknown", 0, "source_key")
    assert count(conn, "raw_payload") == 1 and count(conn, "observation") == 0


def test_history_and_fallback_roles_and_flags_are_kept_as_the_connector_set_them(conn, catalog):
    unit = {SERIES: "Millions of U.S. Dollars"}
    result = ParseResult(
        [
            obs("2026-11-04", 6745635.0, role="history"),
            obs("2026-11-11", 6758867.0, role="history"),
            Obs(SERIES, "2026-11-18", 6760000.0, "bis:cbta", role="fallback", flag="bis_backfill"),
        ],
        unit,
    )
    outcome = run_canned(conn, catalog, Canned(result))
    assert outcome.parse_ok is True and outcome.rows_new == 3
    rows = conn.execute("SELECT obs_date, role, flag FROM observation ORDER BY obs_date").fetchall()
    assert rows == [
        ("2026-11-04", "primary", "history"),
        ("2026-11-11", "primary", "history"),
        ("2026-11-18", "fallback", "bis_backfill"),
    ]
    bad = run_canned(conn, catalog, Canned(ParseResult([obs("2026-11-25", 6.7e6, role="other")], unit)), text="r")
    assert bad.error_code == "plausibility"


def test_a_failed_request_stores_the_code_and_the_redacted_url_only(conn, sentinel_key):
    url = f"https://fred.stlouisfed.org/graph/fredgraph.csv?id=WALCL&api_key={sentinel_key}"
    failure = FetchFailure("fred:WALCL", "fredgraph", "timeout", url)
    fetch_id = record_failure(conn, "fred", failure, run_id=None, now=NOW, origin="live", connector_version="test-1")
    cursor = conn.execute("SELECT * FROM source_fetch WHERE fetch_id = ?", (fetch_id,))
    record = dict(zip([d[0] for d in cursor.description], cursor.fetchone(), strict=True))
    assert record["error_code"] == "timeout" and record["parse_ok"] == 0
    assert record["error_redacted"] is None and record["payload_sha256"] is None and record["http_status"] is None
    assert record["request_redacted"].endswith("id=WALCL&api_key=****")
    assert sentinel_key not in repr(record)
    assert (record["connector"], record["origin"], record["rows_seen"], record["rows_new"]) == ("fred", "live", 0, 0)
    assert count(conn, "raw_payload") == 0 and count(conn, "observation") == 0
    with pytest.raises(ValueError, match="unknown fetch origin"):
        record_failure(conn, "fred", failure, run_id=None, now=NOW, origin="elsewhere")
