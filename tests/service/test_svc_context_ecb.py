"""The ECB EURO STOXX 50 series in the context store and the shared refresh hook (K180).

Bodies are generated in memory (``svc_context``); nothing is committed under a fixture root and no real
index level appears. Expected numbers come from the generator, never from a typed level. The claims:
one hook and one client fetch the three series over exactly two hosts; a payload that is not what the
source prints is quarantined whole and never raised; the run is identical with the setting on or off.
"""

from __future__ import annotations

import csv
import datetime as dt
import io
import json
import sqlite3
import zlib
from pathlib import Path
from urllib.parse import urlsplit

import httpx2
import pytest
import svc_context as ctxs
from svc_stores import context as make_context
from svc_stores import run_cli
from svc_support import FakeClock
from svc_worlds import combined_world, recorded_transport, world_copy

from gli.context import ecb_context, fred_context, refresh, store, view
from gli.httpclient import FetchFailed, PoliteClient
from gli.runner import STATUS_EXIT

START = dt.datetime(2026, 12, 12, 12, 0, 0, tzinfo=dt.UTC)
LATER = dt.datetime(2026, 12, 20, 12, 0, 0, tzinfo=dt.UTC)
FRED_ENV = {"GLI_FRED_KEYLESS_ROUTE": "1"}
ON_ENV = {**FRED_ENV, "GLI_CONTEXT": "1"}
ECB_URL = (
    "https://data-api.ecb.europa.eu/service/data/FM/M.U2.EUR.DS.EI.DJES50I.HSTA"
    "?startPeriod=2013-12&format=csvdata"
)
HOSTS = frozenset({"fred.stlouisfed.org", "data-api.ecb.europa.eu"})
FRENCH_HOST_HALVES = ("mba.tuck.", "dart", "mouth.edu")


def rows_of(path: Path, sql: str, params=()):
    conn = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    try:
        return conn.execute(sql, params).fetchall()
    finally:
        conn.close()


def small_body(**kwargs) -> bytes:
    return ctxs.synthetic_ecb_csv("2019-01", "2021-12", base_value=100.0, step=0.5, **kwargs)


def tweak(body: bytes, month: str, text: str) -> bytes:
    """The body with the OBS_VALUE cell of ``month`` replaced by ``text``."""
    out = io.StringIO()
    writer = csv.writer(out, lineterminator="\n")
    for row in csv.reader(io.StringIO(body.decode("utf-8"))):
        if row[3] == month:
            row[4] = text
        writer.writerow(row)
    return out.getvalue().encode("utf-8")


def fetch_ecb(tmp_path: Path, body: bytes | None = None, *, now=START, force=True, **transport_args):
    """One ``ecb_context.refresh_series`` through a real PoliteClient into ``tmp_path/gli.context.db``."""
    clock = FakeClock(now)
    log: list[str] = []
    transport = ctxs.context_transport({}, log=log, ecb=body, **transport_args)
    ctx_file = store.context_path(tmp_path / "gli.db")
    conn = store.open_writer(ctx_file)
    try:
        with ctxs.polite_client(transport, clock, frozenset({ctxs.ECB_HOST})) as client:
            outcome = ecb_context.refresh_series(conn, client, "eurostoxx50", now=clock.now(), force=force)
    finally:
        conn.close()
    return outcome, log, ctx_file


# -- the quarantine --------------------------------------------------------------------------------------------


def with_text(body: bytes, old: bytes, new: bytes) -> bytes:
    assert old in body
    return body.replace(old, new, 1)


QUARANTINE = {
    "other unit": (lambda: small_body(unit="EUR"), "parse"),
    "other unit multiplier": (lambda: small_body(unit_mult="6"), "parse"),
    "no unit column": (lambda: with_text(small_body(), b"OBS_STATUS,UNIT,", b"OBS_STATUS,UNIX,"), "parse"),
    "month 13": (lambda: with_text(small_body(), b",2020-01,", b",2020-13,"), "parse"),
    "short month": (lambda: with_text(small_body(), b",2020-01,", b",2020-1,"), "parse"),
    "fullwidth digits": (lambda: with_text(small_body(), b",2020-01,", ",２０２０-０１,".encode()), "parse"),
    "repeated period": (lambda: with_text(small_body(), b",2020-02,", b",2020-01,"), "parse"),
    "not a number": (lambda: tweak(small_body(), "2020-03", "twelve"), "parse"),
    "infinite": (lambda: tweak(small_body(), "2020-03", "inf"), "parse"),
    "overflow to infinity": (lambda: tweak(small_body(), "2020-03", "1e999"), "parse"),
    "nan": (lambda: tweak(small_body(), "2020-03", "NaN"), "parse"),
    "zero": (lambda: tweak(small_body(), "2020-03", "0"), "plausibility"),
    "negative": (lambda: tweak(small_body(), "2020-03", "-5.0"), "plausibility"),
    "not csv": (lambda: b"<html>no</html>", "parse"),
    "not utf-8": (lambda: b"\xff\xfe\x00", "parse"),
}


@pytest.mark.parametrize("name", sorted(QUARANTINE))
def test_a_payload_that_is_not_what_the_source_prints_is_quarantined_whole(name, tmp_path):
    make, code = QUARANTINE[name]
    body = make()
    outcome, log, ctx_file = fetch_ecb(tmp_path, body)
    assert (outcome.status, outcome.code) == ("failed", code)
    assert log == [ECB_URL]
    assert rows_of(ctx_file, "SELECT parse_ok, error_code, http_status FROM ctx_fetch") == [(0, code, 200)]
    assert [zlib.decompress(stored) for (stored,) in rows_of(ctx_file, "SELECT body FROM ctx_raw_payload")] == [body]
    assert rows_of(ctx_file, "SELECT COUNT(*) FROM ctx_observation") == [(0,)]


def test_a_payload_with_no_row_from_the_start_month_is_quarantined(tmp_path):
    early = ctxs.synthetic_ecb_csv("2010-01", "2013-11", base_value=100.0, step=0.5)
    outcome, _log, ctx_file = fetch_ecb(tmp_path, early, ignore_start=True)
    assert (outcome.status, outcome.code) == ("failed", "parse")
    assert rows_of(ctx_file, "SELECT COUNT(*) FROM ctx_observation") == [(0,)]
    honoured = tmp_path / "honoured"
    honoured.mkdir()
    outcome, _log, _file = fetch_ecb(honoured, early)  # a server that honours startPeriod: header only
    assert outcome.status == "failed"


def test_a_value_scaled_by_a_thousand_against_stored_data_is_quarantined(tmp_path):
    good, _log, ctx_file = fetch_ecb(tmp_path, small_body())
    assert good.status == "ok"
    scaled = ctxs.synthetic_ecb_csv("2019-01", "2021-12", base_value=100000.0, step=500.0)
    outcome, _log, _file = fetch_ecb(tmp_path, scaled, now=LATER)
    assert (outcome.status, outcome.code) == ("failed", "plausibility")
    assert rows_of(ctx_file, "SELECT parse_ok, error_code FROM ctx_fetch ORDER BY fetch_id") == [
        (1, None),
        (0, "plausibility"),
    ]
    assert rows_of(ctx_file, "SELECT COUNT(*) FROM ctx_observation") == [(36,)]
    assert rows_of(ctx_file, "SELECT COUNT(*) FROM ctx_raw_payload") == [(2,)]


def test_a_blank_value_is_skipped_and_never_filled(tmp_path):
    outcome, _log, ctx_file = fetch_ecb(tmp_path, small_body(blanks=("2020-05",)))
    assert (outcome.status, outcome.rows_seen) == ("ok", 35)
    months = [d for (d,) in rows_of(ctx_file, "SELECT obs_date FROM ctx_observation")]
    assert "2020-05" not in months and len(months) == 35


def test_a_server_that_ignores_the_start_period_stores_nothing_before_the_start_month(tmp_path):
    body = ctxs.synthetic_ecb_csv("2010-01", "2026-11", base_value=100.0, step=0.5)
    outcome, _log, ctx_file = fetch_ecb(tmp_path, body, ignore_start=True)
    assert outcome.status == "ok"
    assert rows_of(ctx_file, "SELECT MIN(obs_date), MAX(obs_date), COUNT(*) FROM ctx_observation") == [
        ("2013-12", "2026-11", 156)
    ]
    assert rows_of(ctx_file, "SELECT rows_seen FROM ctx_fetch") == [(156,)]


def test_a_restated_value_is_a_new_row_and_the_earlier_view_stays_reproducible(tmp_path):
    first, _log, ctx_file = fetch_ecb(tmp_path, small_body())
    assert (first.rows_seen, first.rows_new) == (36, 36)
    original = ctxs.ecb_values("2019-01", "2021-12", base_value=100.0, step=0.5)["2020-05"]
    again, _log, _file = fetch_ecb(tmp_path, small_body(overrides={"2020-05": original + 1.0}), now=LATER)
    assert (again.status, again.rows_new) == ("ok", 1)
    assert rows_of(ctx_file, "SELECT COUNT(*) FROM ctx_observation WHERE obs_date = '2020-05'") == [(2,)]
    conn = store.open_reader(ctx_file)
    try:
        now_view = view.monthly_series(conn, "eurostoxx50")
        then_view = view.monthly_series(conn, "eurostoxx50", as_of="2026-12-15T00:00:00Z")
    finally:
        conn.close()
    assert {p.ref_period: p.value for p in now_view.points}["2020-05"] == original + 1.0
    assert {p.ref_period: p.value for p in then_view.points}["2020-05"] == original


def test_identical_bytes_on_a_forced_refetch_add_a_fetch_row_and_nothing_else(tmp_path):
    body = small_body()
    fetch_ecb(tmp_path, body)
    outcome, _log, ctx_file = fetch_ecb(tmp_path, body, now=LATER)
    assert (outcome.status, outcome.rows_seen, outcome.rows_new) == ("ok", 36, 0)
    assert rows_of(ctx_file, "SELECT COUNT(*) FROM ctx_fetch") == [(2,)]
    assert rows_of(ctx_file, "SELECT COUNT(*) FROM ctx_raw_payload") == [(1,)]
    assert rows_of(ctx_file, "SELECT COUNT(*) FROM ctx_observation") == [(36,)]


def test_a_byte_order_mark_before_the_header_is_accepted(tmp_path):
    outcome, _log, ctx_file = fetch_ecb(tmp_path, small_body(bom=True))
    assert (outcome.status, outcome.rows_new) == ("ok", 36)
    assert rows_of(ctx_file, "SELECT MIN(obs_date) FROM ctx_observation") == [("2019-01",)]


def test_a_hostile_title_is_never_stored_in_an_observation_or_a_fetch_row(tmp_path):
    hostile = '<script>alert(1)</script>"&'
    outcome, _log, ctx_file = fetch_ecb(tmp_path, small_body(title=hostile))
    assert outcome.status == "ok"
    conn = sqlite3.connect(f"file:{ctx_file}?mode=ro", uri=True)
    try:
        for table in ("ctx_observation", "ctx_fetch"):
            assert "alert" not in repr(conn.execute(f"SELECT * FROM {table}").fetchall())
    finally:
        conn.close()
    assert rows_of(ctx_file, "SELECT DISTINCT basis FROM ctx_observation") == [
        ("monthly average of the historical close",)
    ]


def test_a_failed_http_answer_is_a_fetch_row_with_its_status_code(tmp_path):
    outcome, _log, ctx_file = fetch_ecb(tmp_path, b"gone", ecb_status=404)
    assert (outcome.status, outcome.code) == ("failed", "http_404")
    assert rows_of(ctx_file, "SELECT parse_ok, error_code, payload_sha256 FROM ctx_fetch") == [(0, "http_404", None)]
    assert rows_of(ctx_file, "SELECT COUNT(*) FROM ctx_raw_payload") == [(0,)]


# -- the hook ----------------------------------------------------------------------------------------------------


def settings_for(tmp_path, env=None):
    from gli.config import load_settings

    return load_settings(
        {"GLI_CONTEXT": "1", **(env or {})}, db=tmp_path / "gli.db", methodology=tmp_path / "gli-v1.0.toml"
    )


def hook_context(transport):
    return make_context(FakeClock(START), env={}, transport=transport)


def full_transport(**kwargs):
    return ctxs.context_transport(ctxs.standard_bodies(), ecb=ctxs.standard_ecb(), **kwargs)


def raising_for_ecb(inner: httpx2.MockTransport) -> httpx2.MockTransport:
    def handle(request: httpx2.Request) -> httpx2.Response:
        if urlsplit(str(request.url)).hostname == ctxs.ECB_HOST:
            raise httpx2.ConnectError("boom", request=request)
        return inner.handle_request(request)

    return httpx2.MockTransport(handle)


def test_the_hook_allows_exactly_the_two_hosts_and_no_module_names_the_french_host(repo_root):
    assert refresh.ALLOWED_HOSTS == HOSTS
    assert fred_context.ALLOWED_HOSTS | ecb_context.ALLOWED_HOSTS == HOSTS
    needle = "".join(FRENCH_HOST_HALVES[1:])
    named = [
        str(path)
        for path in (Path(repo_root) / "src" / "gli").rglob("*.py")
        if needle in path.read_text(encoding="utf-8").lower()
    ]
    assert named == []


def test_the_registry_order_is_the_two_fred_keys_then_the_ecb_key(tmp_path):
    outcomes = refresh.refresh_all(settings_for(tmp_path), hook_context(full_transport()))
    assert [(o.key, o.status) for o in outcomes] == [("sp500", "ok"), ("nasdaqcom", "ok"), ("eurostoxx50", "ok")]
    assert list(view.REGISTRY) == [o.key for o in outcomes]


def test_one_client_is_built_and_closed_once_for_all_three_series(tmp_path, monkeypatch):
    built: list[frozenset[str]] = []
    closed: list[int] = []

    class Spy(PoliteClient):
        def __init__(self, *args, **kwargs):
            built.append(frozenset(kwargs["allowed_hosts"]))
            super().__init__(*args, **kwargs)

        def close(self) -> None:
            closed.append(1)
            super().close()

    monkeypatch.setattr(refresh, "PoliteClient", Spy)
    refresh.refresh_all(settings_for(tmp_path), hook_context(full_transport()))
    assert built == [HOSTS] and closed == [1]


def test_an_ecb_failure_leaves_the_two_fred_series_stored(tmp_path):
    cases = {
        "404": ctxs.context_transport(ctxs.standard_bodies(), ecb=b"gone", ecb_status=404),
        "500": ctxs.context_transport(ctxs.standard_bodies(), ecb=b"oops", ecb_status=500),
        "transport": raising_for_ecb(ctxs.context_transport(ctxs.standard_bodies())),
        "unparseable": ctxs.context_transport(ctxs.standard_bodies(), ecb=b"<html>no</html>"),
    }
    for name, transport in cases.items():
        folder = tmp_path / name
        folder.mkdir()
        outcomes = refresh.refresh_all(settings_for(folder), hook_context(transport))
        assert [(o.key, o.status) for o in outcomes] == [
            ("sp500", "ok"),
            ("nasdaqcom", "ok"),
            ("eurostoxx50", "failed"),
        ], name
        ctx_file = store.context_path(folder / "gli.db")
        assert rows_of(ctx_file, "SELECT DISTINCT series_key FROM ctx_observation ORDER BY 1") == [
            ("nasdaqcom",),
            ("sp500",),
        ], name
        assert rows_of(ctx_file, "SELECT parse_ok FROM ctx_fetch WHERE series_key = 'eurostoxx50'") == [(0,)], name


def test_a_fred_failure_leaves_the_ecb_series_stored(tmp_path):
    transport = full_transport(status={"SP500": 500, "NASDAQCOM": 404})
    outcomes = refresh.refresh_all(settings_for(tmp_path), hook_context(transport))
    assert [(o.key, o.status) for o in outcomes] == [
        ("sp500", "failed"),
        ("nasdaqcom", "failed"),
        ("eurostoxx50", "ok"),
    ]
    ctx_file = store.context_path(tmp_path / "gli.db")
    assert rows_of(ctx_file, "SELECT DISTINCT series_key FROM ctx_observation") == [("eurostoxx50",)]


def test_an_unexpected_exception_for_the_ecb_key_becomes_a_fault_outcome_and_nothing_else_stops(tmp_path, monkeypatch):
    def boom(conn, client, key, **kw):
        raise RuntimeError("detail that must not be stored")

    monkeypatch.setattr(ecb_context, "refresh_series", boom)
    outcomes = refresh.refresh_all(settings_for(tmp_path), hook_context(full_transport()))
    assert [(o.key, o.status, o.code) for o in outcomes] == [
        ("sp500", "ok", None),
        ("nasdaqcom", "ok", None),
        ("eurostoxx50", "failed", "fault:RuntimeError"),
    ]


def test_a_request_to_a_host_outside_the_two_is_refused(tmp_path, monkeypatch):
    clock = FakeClock(START)
    transport = full_transport()
    with ctxs.polite_client(transport, clock, refresh.ALLOWED_HOSTS) as client:
        with pytest.raises(FetchFailed) as caught:
            client.get("https://example.org/service/data/FM/x")
        assert caught.value.code == "host_not_allowed"
    elsewhere = ecb_context.build_request(ecb_context.SERIES["eurostoxx50"])
    moved = type(elsewhere)(elsewhere.source_key, elsewhere.route, "https://example.org/FM/x", elsewhere.params)
    monkeypatch.setattr(ecb_context, "build_request", lambda series: moved)
    conn = store.open_writer(store.context_path(tmp_path / "gli.db"))
    try:
        with ctxs.polite_client(transport, clock, refresh.ALLOWED_HOSTS) as client:
            outcome = ecb_context.refresh_series(conn, client, "eurostoxx50", now=clock.now())
    finally:
        conn.close()
    assert (outcome.status, outcome.code) == ("failed", "host_not_allowed")


def test_the_seeded_helper_and_the_hook_store_the_same_rows(tmp_path):
    a, b = tmp_path / "a", tmp_path / "b"
    a.mkdir()
    b.mkdir()
    ctxs.seed_ecb(a / "gli.db")
    refresh.refresh_all(settings_for(b), hook_context(full_transport()))
    sql = "SELECT obs_date, value, basis FROM ctx_observation WHERE series_key = 'eurostoxx50' ORDER BY obs_date"
    assert rows_of(store.context_path(a / "gli.db"), sql) == rows_of(store.context_path(b / "gli.db"), sql)


# -- the run ------------------------------------------------------------------------------------------------------


@pytest.fixture(scope="module")
def world(tmp_path_factory, repo_root):
    return combined_world(tmp_path_factory, repo_root)


def make_run(world, root: Path, name: str, repo_root, *, env, ecb: bytes | None = None, with_ecb=False):
    folder = root / name
    folder.mkdir()
    db = world_copy(world, folder / "gli.db")
    clock = FakeClock(ctxs.RUN_AT)
    inner = recorded_transport(repo_root, today=clock.now().date().isoformat())
    log: list[str] = []
    context = ctxs.context_transport(ctxs.standard_bodies(), log=log, ecb=ecb)
    transport = ctxs.combined_transport(inner, context, with_ecb=with_ecb)
    code, out, err = ctxs.run_gli(db, repo_root, env=env, transport=transport, clock=clock)
    return {"code": code, "out": out, "err": err, "db": db, "log": log}


@pytest.fixture(scope="module")
def off_run(world, tmp_path_factory, repo_root):
    return make_run(world, tmp_path_factory.mktemp("ecb-off"), "off", repo_root, env=FRED_ENV)


def test_setting_on_or_off_the_run_is_identical_and_the_context_file_holds_the_three_series(
    world, off_run, tmp_path, repo_root
):
    on = make_run(world, tmp_path, "on", repo_root, env=ON_ENV, ecb=ctxs.standard_ecb(), with_ecb=True)
    assert on["code"] == off_run["code"] == STATUS_EXIT[json.loads(on["out"])["status"]]
    assert on["out"] == off_run["out"] and on["err"] == off_run["err"]
    assert ctxs.dump_tables(on["db"]) == ctxs.dump_tables(off_run["db"])
    ctx_file = store.context_path(on["db"])
    assert rows_of(ctx_file, "SELECT DISTINCT series_key FROM ctx_observation ORDER BY 1") == [
        ("eurostoxx50",),
        ("nasdaqcom",),
        ("sp500",),
    ]
    assert len(on["log"]) == 3 and on["log"][2] == ECB_URL
    assert "stoxx" not in on["out"].lower() and "context" not in on["out"].lower()
    assert "eurostoxx" not in repr(ctxs.dump_tables(on["db"])).lower()
    on_verify = run_cli(["verify", "--json"], on["db"], repo_root)
    off_verify = run_cli(["verify", "--json"], off_run["db"], repo_root)
    assert on_verify == off_verify


def test_an_ecb_request_the_recorded_world_cannot_answer_leaves_the_run_identical(world, off_run, tmp_path, repo_root):
    run = make_run(world, tmp_path, "unanswered", repo_root, env=ON_ENV)
    assert run["code"] == off_run["code"] and run["out"] == off_run["out"]
    assert ctxs.dump_tables(run["db"]) == ctxs.dump_tables(off_run["db"])
    ctx_file = store.context_path(run["db"])
    assert rows_of(ctx_file, "SELECT parse_ok, error_code FROM ctx_fetch WHERE series_key = 'eurostoxx50'") == [
        (0, "http_599")
    ]
