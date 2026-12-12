"""The context store, its fetcher and its read function (K175, K176): SP500 end to end.

Bodies are generated in memory (``svc_context``); nothing is committed under a fixture root and
no real level appears. Expected numbers come from the generator, never from a typed price.
"""

from __future__ import annotations

import datetime as dt
import sqlite3
import stat
import zlib
from pathlib import Path

import httpx2
import pytest
import svc_context as ctxs
from svc_stores import damage, file_digest
from svc_support import FakeClock, raising, scripted_transport

from gli.connectors import base
from gli.context import fred_context, store, view
from gli.store import open_writer as open_main_writer

START = dt.datetime(2026, 12, 12, 12, 0, 0, tzinfo=dt.UTC)
CTX_KEY = "sp500"
SP_URL = "https://fred.stlouisfed.org/graph/fredgraph.csv?id=SP500&cosd=2013-12-01"

# blank days chosen as a month-end weekday and a mid-month weekday; one dot day
BLANKS = ("2019-05-31", "2019-08-14")
DOTS = ("2020-02-12",)


def sp_rows():
    return ctxs.synthetic_rows(
        "2016-12-12", "2026-12-11", base_value=100.0, step=0.5, blanks=BLANKS, dots=DOTS
    )


def sp_body():
    return ctxs.render("SP500", sp_rows(), dots=DOTS)


def fetch(tmp_path: Path, body: bytes, *, clock: FakeClock | None = None, force=False, **transport_args):
    """One refresh through a real PoliteClient into ``tmp_path/gli.context.db``."""
    clock = clock or FakeClock(START)
    log: list[str] = []
    transport = ctxs.context_transport({"SP500": body}, log=log, **transport_args)
    conn = store.open_writer(store.context_path(tmp_path / "gli.db"))
    try:
        with ctxs.polite_client(transport, clock) as client:
            outcome = fred_context.refresh_series(conn, client, CTX_KEY, now=clock.now(), force=force)
    finally:
        conn.close()
    return outcome, log


def rows_of(db: Path, sql: str, params=()):
    conn = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    try:
        return conn.execute(sql, params).fetchall()
    finally:
        conn.close()


# -- tracer ---------------------------------------------------------------


def test_sp500_goes_end_to_end_into_the_context_store_and_back_out_as_month_ends(tmp_path):
    outcome, log = fetch(tmp_path, sp_body())
    assert outcome.status == "ok", outcome
    assert log == [SP_URL]  # the one request, with the start date
    main = tmp_path / "gli.db"
    ctx_file = store.context_path(main)
    assert ctx_file == tmp_path / "gli.context.db"
    assert stat.S_IMODE(ctx_file.stat().st_mode) == 0o600
    assert not main.exists()  # the main store is never opened from the context package

    series = view.read(main, "sp500")
    assert series is not None
    expected = ctxs.month_ends(sp_rows())
    periods = sorted(p for p in expected if p < "2026-12")
    assert len(periods) == 120 and periods[0] == "2016-12" and periods[-1] == "2026-11"
    assert [p.ref_period for p in series.points] == periods  # the in-progress 2026-12 is absent
    for point in series.points:
        date, value = expected[point.ref_period]
        assert (point.obs_date, point.value) == (date, value)
    assert series.points[0].obs_date == "2016-12-30"
    # the month whose last weekday is blank falls back to the weekday before it
    may = next(p for p in series.points if p.ref_period == "2019-05")
    assert may.obs_date == "2019-05-30"
    # blank and dot days are never stored
    stored = {d for (d,) in rows_of(ctx_file, "SELECT obs_date FROM ctx_observation")}
    assert not stored & set(BLANKS) and not stored & set(DOTS)
    assert series.label == "S&P 500"


def test_the_first_month_is_the_first_stored_month_and_rebase_sets_it_to_100(tmp_path):
    fetch(tmp_path, sp_body())
    series = view.read(tmp_path / "gli.db", "sp500")
    assert series is not None
    first_row = sp_rows()[0][0]
    ctx_file = store.context_path(tmp_path / "gli.db")
    assert rows_of(ctx_file, "SELECT MIN(obs_date) FROM ctx_observation") == [(first_row,)]
    assert first_row == "2016-12-12" and series.first_period == "2016-12"
    assert series.last_period == "2026-11"
    points = series.points
    rebased = view.rebase(points, "2014-01")  # asked for an earlier start: nothing is invented
    assert rebased[0] == ("2016-12", 100.0)
    assert len(rebased) == len(points)
    for (period, value), point in zip(rebased[1:], points[1:], strict=True):
        assert period == point.ref_period
        assert value == point.value / points[0].value * 100.0
    later = view.rebase(points, "2020-03")
    assert later[0] == ("2020-03", 100.0) and later[1][0] == "2020-04"
    assert view.rebase(points, "2030-01") == () and view.rebase((), "2020-01") == ()


def test_a_server_that_ignores_cosd_stores_nothing_before_the_start_date(tmp_path):
    body = ctxs.synthetic_fredgraph("SP500", "2005-01-03", "2026-12-11", base_value=100.0, step=0.5)
    outcome, _log = fetch(tmp_path, body, ignore_cosd=True)
    assert outcome.status == "ok"
    ctx_file = store.context_path(tmp_path / "gli.db")
    (first,) = rows_of(ctx_file, "SELECT MIN(obs_date) FROM ctx_observation")[0]
    assert first >= fred_context.START_DATE
    assert first == "2013-12-02"  # the first weekday on or after 2013-12-01
    # the whole body is kept as the raw payload, the cut is only on the observations
    assert rows_of(ctx_file, "SELECT COUNT(*) FROM ctx_raw_payload") == [(1,)]


def test_a_missing_context_file_reads_as_none_and_an_unknown_key_raises(tmp_path):
    assert view.read(tmp_path / "gli.db", "sp500") is None
    with pytest.raises(KeyError):
        view.read(tmp_path / "gli.db", "no-such-series")


# -- append-only ----------------------------------------------------------


@pytest.mark.parametrize(
    "sql",
    [
        "UPDATE ctx_raw_payload SET size = 1",
        "DELETE FROM ctx_raw_payload",
        "INSERT OR REPLACE INTO ctx_raw_payload (sha256, body, size, content_type, stored_at) "
        "SELECT sha256, body, size, content_type, stored_at FROM ctx_raw_payload",
        "UPDATE ctx_fetch SET rows_seen = 1",
        "DELETE FROM ctx_fetch",
        "INSERT OR REPLACE INTO ctx_fetch (fetch_id, series_key, request_redacted, fetched_at, parse_ok, "
        "rows_seen, rows_new) VALUES (1, 'sp500', 'u', 't', 1, 0, 0)",
        "UPDATE ctx_observation SET value = 1.0",
        "DELETE FROM ctx_observation",
        "INSERT OR REPLACE INTO ctx_observation (obs_id, series_key, obs_date, value, known_at, fetch_id, basis) "
        "VALUES (1, 'sp500', '2020-01-01', 1.0, 't', 1, 'b')",
    ],
)
def test_every_context_table_is_append_only(tmp_path, sql):
    fetch(tmp_path, ctxs.synthetic_fredgraph("SP500", "2016-12-12", "2017-02-28", base_value=100.0, step=0.5))
    conn = store.open_writer(store.context_path(tmp_path / "gli.db"))
    try:
        with pytest.raises(sqlite3.DatabaseError, match="append-only"):
            conn.execute(sql)
    finally:
        conn.close()


# -- idempotence and vintages ---------------------------------------------


def test_an_identical_refetch_stores_nothing_new_and_a_restatement_is_a_new_vintage(tmp_path):
    clock = FakeClock(START)
    first_rows = ctxs.synthetic_rows("2016-12-12", "2026-12-11", base_value=100.0, step=0.5)
    first = ctxs.render("SP500", first_rows)
    out1, _ = fetch(tmp_path, first, clock=clock)
    ctx_file = store.context_path(tmp_path / "gli.db")
    count = rows_of(ctx_file, "SELECT COUNT(*) FROM ctx_observation")[0][0]
    t1 = clock.now()

    clock.advance(days=1)
    out2, _ = fetch(tmp_path, first, clock=clock)
    assert (out1.rows_new, out2.rows_new) == (count, 0) and out2.status == "ok"
    assert rows_of(ctx_file, "SELECT COUNT(*) FROM ctx_observation")[0][0] == count
    assert rows_of(ctx_file, "SELECT COUNT(*) FROM ctx_fetch")[0][0] == 2
    assert rows_of(ctx_file, "SELECT COUNT(*) FROM ctx_raw_payload")[0][0] == 1  # deduplicated
    assert rows_of(ctx_file, "SELECT rows_new FROM ctx_fetch ORDER BY fetch_id") == [(count,), (0,)]
    t2 = clock.now()

    restated_day = "2017-06-30"  # a month-end, so the monthly view shows the change
    old_value = dict(first_rows)[restated_day]
    assert old_value is not None
    second_rows = ctxs.synthetic_rows(
        "2016-12-12", "2026-12-16", base_value=100.0, step=0.5, overrides={restated_day: old_value + 7.0}
    )
    clock.advance(days=1)
    out3, _ = fetch(tmp_path, ctxs.render("SP500", second_rows), clock=clock)
    new_days = [d for d, _ in second_rows if d > "2026-12-11"]
    assert out3.rows_new == 1 + len(new_days) and len(new_days) == 3

    main = tmp_path / "gli.db"
    conn = store.open_reader(store.context_path(main))
    try:
        before = view.monthly_series(conn, "sp500", as_of=base.utc_text(t2 + dt.timedelta(hours=1)))
        after = view.monthly_series(conn, "sp500")
    finally:
        conn.close()
    pick = lambda s: next(p for p in s.points if p.ref_period == "2017-06")  # noqa: E731
    assert pick(before).value == old_value
    assert pick(after).value == old_value + 7.0
    assert t1 < t2


def test_a_second_fetch_on_the_same_utc_day_is_skipped_unless_forced(tmp_path):
    clock = FakeClock(START)
    body = ctxs.synthetic_fredgraph("SP500", "2016-12-12", "2017-03-31", base_value=100.0, step=0.5)
    fetch(tmp_path, body, clock=clock)
    clock.advance(hours=3)
    out, log = fetch(tmp_path, body, clock=clock)
    assert (out.status, out.code, log) == ("skipped", "today", [])
    out, log = fetch(tmp_path, body, clock=clock, force=True)
    assert out.status == "ok" and out.rows_new == 0 and len(log) == 1


# -- quarantine -----------------------------------------------------------


def _ramp(n=40, **kw):
    return ctxs.synthetic_rows("2020-01-01", "2030-01-01", base_value=100.0, step=0.5, **kw)[:n]


QUARANTINE = {
    "wrong_header": (b"observation_date,WRONG\n2020-01-01,1.0\n", "parse"),
    "non_numeric": (b"observation_date,SP500\n2020-01-01,abc\n", "parse"),
    "negative": (ctxs.render("SP500", _ramp(overrides={"2020-01-20": -5.0})), "plausibility"),
    "thousand_fold_jump": (ctxs.render("SP500", _ramp(overrides={"2020-01-22": 100.0 * 1000})), "plausibility"),
    "duplicate_date": (b"observation_date,SP500\n2020-01-01,1.0\n2020-01-01,2.0\n", "parse"),
    "not_utf8": (b"observation_date,SP500\n\xff\xfe,1.0\n", "parse"),
    "html_page": (b"<html><body>captcha</body></html>", "parse"),
}


@pytest.mark.parametrize("name", sorted(QUARANTINE))
def test_a_bad_payload_is_quarantined_whole_and_never_raises(tmp_path, name):
    body, code = QUARANTINE[name]
    outcome, _log = fetch(tmp_path, body)
    assert (outcome.status, outcome.code) == ("failed", code)
    ctx_file = store.context_path(tmp_path / "gli.db")
    assert rows_of(ctx_file, "SELECT COUNT(*) FROM ctx_observation") == [(0,)]
    ((parse_ok, error_code, sha),) = rows_of(ctx_file, "SELECT parse_ok, error_code, payload_sha256 FROM ctx_fetch")
    assert (parse_ok, error_code) == (0, code) and sha is not None  # the raw bytes are kept
    assert rows_of(ctx_file, "SELECT COUNT(*) FROM ctx_raw_payload") == [(1,)]
    assert view.read(tmp_path / "gli.db", "sp500").points == ()  # type: ignore[union-attr]


def test_a_quarantined_vintage_leaves_the_earlier_good_data_alone(tmp_path):
    clock = FakeClock(START)
    good = ctxs.synthetic_fredgraph("SP500", "2016-12-12", "2017-03-31", base_value=100.0, step=0.5)
    fetch(tmp_path, good, clock=clock)
    ctx_file = store.context_path(tmp_path / "gli.db")
    before = rows_of(ctx_file, "SELECT * FROM ctx_observation ORDER BY obs_id")
    clock.advance(days=1)
    scaled = ctxs.synthetic_fredgraph("SP500", "2016-12-12", "2017-03-31", base_value=100000.0, step=500.0)
    outcome, _ = fetch(tmp_path, scaled, clock=clock)
    assert (outcome.status, outcome.code) == ("failed", "plausibility")  # the unit-switch guard
    assert rows_of(ctx_file, "SELECT * FROM ctx_observation ORDER BY obs_id") == before


def test_an_http_error_records_its_code_with_no_payload(tmp_path):
    outcome, _ = fetch(tmp_path, b"gone", status={"SP500": 404})
    assert (outcome.status, outcome.code) == ("failed", "http_404")
    ctx_file = store.context_path(tmp_path / "gli.db")
    assert rows_of(ctx_file, "SELECT http_status, error_code, payload_sha256, parse_ok FROM ctx_fetch") == [
        (404, "http_404", None, 0)
    ]
    assert rows_of(ctx_file, "SELECT COUNT(*) FROM ctx_raw_payload") == [(0,)]


def test_a_transport_failure_records_the_client_code_and_no_exception_text(tmp_path):
    clock = FakeClock(START)
    transport = scripted_transport([raising(httpx2.ConnectError)] * 3)
    conn = store.open_writer(store.context_path(tmp_path / "gli.db"))
    try:
        with ctxs.polite_client(transport, clock) as client:
            outcome = fred_context.refresh_series(conn, client, CTX_KEY, now=clock.now())
    finally:
        conn.close()
    assert (outcome.status, outcome.code) == ("failed", "transport")
    ctx_file = store.context_path(tmp_path / "gli.db")
    ((url, status, code, text, sha),) = rows_of(
        ctx_file, "SELECT request_redacted, http_status, error_code, error_redacted, payload_sha256 FROM ctx_fetch"
    )
    assert (status, code, text, sha) == (None, "transport", None, None)
    assert url == SP_URL
    dump = ctxs.dump_tables(ctx_file)
    assert "simulated failure" not in repr(dump) and "api_key" not in repr(dump)


# -- store discipline -----------------------------------------------------


def test_the_context_file_is_private_and_a_main_store_is_refused_untouched(tmp_path):
    ctx_file = store.context_path(tmp_path / "gli.db")
    store.open_writer(ctx_file).close()
    assert stat.S_IMODE(ctx_file.stat().st_mode) == 0o600
    store.open_writer(ctx_file).close()  # reopening a context store is accepted

    main = tmp_path / "main.db"
    open_main_writer(main).close()
    before = file_digest(main)
    with pytest.raises(store.ContextStoreError):
        store.open_writer(main)
    assert file_digest(main) == before

    foreign = tmp_path / "foreign.db"
    raw = sqlite3.connect(foreign)
    raw.execute("CREATE TABLE other (a INTEGER)")
    raw.commit()
    raw.close()
    before = file_digest(foreign)
    with pytest.raises(store.ContextStoreError):
        store.open_writer(foreign)
    assert file_digest(foreign) == before

    junk = tmp_path / "junk.db"
    junk.write_bytes(b"this is not a database at all, not even close")
    before = file_digest(junk)
    with pytest.raises(store.ContextStoreError):
        store.open_writer(junk)
    assert file_digest(junk) == before


# -- integrity ------------------------------------------------------------


def _findings(tmp_path):
    conn = store.open_reader(store.context_path(tmp_path / "gli.db"))
    try:
        return store.integrity_problems(conn)
    finally:
        conn.close()


def test_integrity_is_clean_on_a_fresh_store_and_names_each_kind_of_damage(tmp_path):
    fetch(tmp_path, ctxs.synthetic_fredgraph("SP500", "2016-12-12", "2017-03-31", base_value=100.0, step=0.5))
    assert _findings(tmp_path) == []
    ctx_file = store.context_path(tmp_path / "gli.db")

    damage(ctx_file, [], keep_triggers=["ctx_observation_no_delete"])
    assert {"table": "ctx_observation_no_delete", "problem": "missing trigger"} in _findings(tmp_path)


def test_integrity_names_a_changed_table_and_a_tampered_payload(tmp_path):
    fetch(tmp_path, ctxs.synthetic_fredgraph("SP500", "2016-12-12", "2017-03-31", base_value=100.0, step=0.5))
    ctx_file = store.context_path(tmp_path / "gli.db")
    damage(ctx_file, ["ALTER TABLE ctx_observation ADD COLUMN extra TEXT"])
    assert {"table": "ctx_observation", "problem": "changed definition"} in _findings(tmp_path)

    forged = zlib.compress(b"observation_date,SP500\n2020-01-01,1.0\n")
    damage(ctx_file, [("UPDATE ctx_raw_payload SET body = ?", (forged,))])
    problems = [f for f in _findings(tmp_path) if f["table"] == "ctx_raw_payload"]
    assert [f["problem"] for f in problems] == ["payload hash differs from key"]
