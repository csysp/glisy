"""NASDAQCOM, the GLI_CONTEXT setting and the run hook (K175, K176).

The claim under test: with the setting on or off, an index run's report, exit code, stdout,
stderr, main-store rows and ``gli verify`` output are identical, also when the context fetch
fails and when the hook itself raises. Bodies are synthetic and generated in memory.
"""

from __future__ import annotations

import datetime as dt
import json
import sqlite3
from pathlib import Path

import httpx2
import pytest
import svc_context as ctxs
from svc_stores import context as make_context
from svc_stores import run_cli
from svc_support import FakeClock
from svc_worlds import combined_world, recorded_transport, world_copy

from gli import connectors, operations
from gli.config import load_settings
from gli.context import fred_context, refresh, store
from gli.httpclient import PoliteClient
from gli.runner import STATUS_EXIT, RunReport

START = dt.datetime(2026, 12, 12, 12, 0, 0, tzinfo=dt.UTC)
FRED_ENV = {"GLI_FRED_KEYLESS_ROUTE": "1"}
ON_ENV = {**FRED_ENV, "GLI_CONTEXT": "1"}
STDERR_LINE = "gli: context fetch failed (RuntimeError)\n"


def ctx_rows(db: Path, sql: str, params=()):
    conn = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    try:
        return conn.execute(sql, params).fetchall()
    finally:
        conn.close()


# -- NASDAQCOM goes through the same code ----------------------------------


def test_the_registry_holds_sp500_then_nasdaqcom():
    assert list(fred_context.SERIES) == ["sp500", "nasdaqcom"]
    nasdaq = fred_context.SERIES["nasdaqcom"]
    assert (nasdaq.fred_id, nasdaq.label, nasdaq.history_note) == ("NASDAQCOM", "Nasdaq Composite", None)
    assert "NASDAQCOM" in nasdaq.citation and "retrieved from FRED" in nasdaq.citation
    assert fred_context.SERIES["sp500"].history_note is not None


@pytest.mark.parametrize("ignore_cosd", [False, True])
def test_nasdaqcom_is_stored_from_the_start_date_whether_or_not_the_server_honours_cosd(tmp_path, ignore_cosd):
    clock = FakeClock(START)
    body = ctxs.standard_bodies()["NASDAQCOM"]
    log: list[str] = []
    transport = ctxs.context_transport({"NASDAQCOM": body}, ignore_cosd=ignore_cosd, log=log)
    ctx_file = store.context_path(tmp_path / "gli.db")
    conn = store.open_writer(ctx_file)
    try:
        with ctxs.polite_client(transport, clock) as client:
            outcome = fred_context.refresh_series(conn, client, "nasdaqcom", now=clock.now())
    finally:
        conn.close()
    assert outcome.status == "ok"
    assert log == ["https://fred.stlouisfed.org/graph/fredgraph.csv?id=NASDAQCOM&cosd=2013-12-01"]
    assert ctx_rows(ctx_file, "SELECT MIN(obs_date) FROM ctx_observation") == [("2013-12-02",)]


# -- refresh_all ------------------------------------------------------------


def settings_for(tmp_path, env=None):
    return load_settings(
        {"GLI_CONTEXT": "1", **(env or {})}, db=tmp_path / "gli.db", methodology=tmp_path / "gli-v1.0.toml"
    )


def context_for(clock, transport):
    return make_context(clock, env={}, transport=transport)


def test_refresh_all_fetches_every_series_in_order_once_per_utc_day(tmp_path):
    clock = FakeClock(START)
    log: list[str] = []
    transport = ctxs.context_transport(ctxs.standard_bodies(), log=log, ecb=ctxs.standard_ecb())
    settings, ctx = settings_for(tmp_path), context_for(clock, transport)

    first = refresh.refresh_all(settings, ctx)
    assert [(o.key, o.status) for o in first] == [("sp500", "ok"), ("nasdaqcom", "ok"), ("eurostoxx50", "ok")]
    assert [u.split("id=")[1].split("&")[0] for u in log[:2]] == ["SP500", "NASDAQCOM"]
    assert log[2].startswith("https://data-api.ecb.europa.eu/service/data/FM/") and len(log) == 3

    clock.advance(hours=2)
    again = refresh.refresh_all(settings, ctx)
    assert [(o.key, o.status, o.code) for o in again] == [
        ("sp500", "skipped", "today"),
        ("nasdaqcom", "skipped", "today"),
        ("eurostoxx50", "skipped", "today"),
    ]
    assert len(log) == 3  # the transport saw only the first three requests

    forced = refresh.refresh_all(settings, ctx, force=True)
    assert [(o.status, o.rows_new) for o in forced] == [("ok", 0), ("ok", 0), ("ok", 0)]
    assert len(log) == 6
    ctx_file = store.context_path(settings.db_path)
    assert ctx_rows(ctx_file, "SELECT COUNT(*) FROM ctx_raw_payload") == [(3,)]  # identical bytes, not duplicated
    assert ctx_rows(ctx_file, "SELECT COUNT(*) FROM ctx_fetch") == [(6,)]

    clock.advance(days=1)
    nextday = refresh.refresh_all(settings, ctx)
    assert [o.status for o in nextday] == ["ok", "ok", "ok"] and len(log) == 9


def test_a_failing_series_does_not_stop_the_other(tmp_path):
    clock = FakeClock(START)
    transport = ctxs.context_transport(ctxs.standard_bodies(), status={"SP500": 404}, ecb=ctxs.standard_ecb())
    outcomes = refresh.refresh_all(settings_for(tmp_path), context_for(clock, transport))
    assert [(o.key, o.status, o.code) for o in outcomes] == [
        ("sp500", "failed", "http_404"),
        ("nasdaqcom", "ok", None),
        ("eurostoxx50", "ok", None),
    ]


def test_an_unexpected_exception_for_one_key_becomes_a_fault_outcome(tmp_path, monkeypatch):
    real = fred_context.refresh_series

    def flaky(conn, client, key, **kw):
        if key == "sp500":
            raise RuntimeError("detail that must not be stored")
        return real(conn, client, key, **kw)

    monkeypatch.setattr(fred_context, "refresh_series", flaky)
    clock = FakeClock(START)
    transport = ctxs.context_transport(ctxs.standard_bodies(), ecb=ctxs.standard_ecb())
    outcomes = refresh.refresh_all(settings_for(tmp_path), context_for(clock, transport))
    assert [(o.key, o.status, o.code) for o in outcomes] == [
        ("sp500", "failed", "fault:RuntimeError"),
        ("nasdaqcom", "ok", None),
        ("eurostoxx50", "ok", None),
    ]


def test_refresh_all_closes_its_client_and_its_connection(tmp_path, monkeypatch):
    closed: list[int] = []

    class Spy(PoliteClient):
        def close(self) -> None:
            closed.append(1)
            super().close()

    monkeypatch.setattr(refresh, "PoliteClient", Spy)
    clock = FakeClock(START)
    transport = ctxs.context_transport(ctxs.standard_bodies())
    settings = settings_for(tmp_path)
    refresh.refresh_all(settings, context_for(clock, transport))
    assert closed == [1]
    probe = sqlite3.connect(store.context_path(settings.db_path), isolation_level=None, timeout=0.1)
    try:
        probe.execute("BEGIN IMMEDIATE")  # no writer is left holding the file
        probe.execute("ROLLBACK")
    finally:
        probe.close()


# -- the setting ------------------------------------------------------------


def test_the_setting_defaults_off_and_only_the_exact_text_1_enables_it(tmp_path):
    def make(env):
        return load_settings(env, db=tmp_path / "gli.db", methodology=tmp_path / "m.toml")

    assert make({}).context_enabled is False
    assert make({"GLI_CONTEXT": "1"}).context_enabled is True
    for text in ("0", "", "true", "yes", "2", "on"):
        assert make({"GLI_CONTEXT": text}).context_enabled is False, text


def test_the_settings_dump_still_masks_every_secret_and_holds_no_new_secret(tmp_path, sentinel_key):
    settings = load_settings(
        {"GLI_FRED_API_KEY": sentinel_key, "GLI_CONTEXT": "1"}, db=tmp_path / "gli.db", methodology=tmp_path / "m.toml"
    )
    dump = settings.model_dump()
    assert sentinel_key not in repr(dump) and dump["fred_key"] != sentinel_key
    assert dump["context_enabled"] is True
    secrets = {name for name, value in dump.items() if value == dump["fred_key"] and value is not None}
    assert secrets == {"fred_key"}


# -- registries and surfaces unchanged -------------------------------------


def test_nothing_context_is_registered_as_a_connector_a_report_field_or_an_operation():
    assert len(connectors.KNOWN) == 9 and len(connectors.PRIMARY_ORDER) == 5
    for name in (*connectors.KNOWN, *connectors.PRIMARY_ORDER):
        assert "context" not in name and name not in {"sp500", "nasdaqcom"}
    assert not [f for f in RunReport.model_fields if "context" in f or "sp500" in f]
    assert [op.name for op in operations.OPERATIONS] == [
        "latest",
        "history",
        "components",
        "explain",
        "recompute",
        "status",
        "methodology",
        "run",
    ]


# -- the hook on a real run -------------------------------------------------


@pytest.fixture(scope="module")
def world(tmp_path_factory, repo_root):
    return combined_world(tmp_path_factory, repo_root)


def make_run(world, root: Path, name: str, repo_root, *, env, context=None, flags=("--force",), clock=None):
    """Copy the world store, run ``gli run`` over it, and return what a test compares."""
    folder = root / name
    folder.mkdir()
    db = world_copy(world, folder / "gli.db")
    clock = clock or FakeClock(ctxs.RUN_AT)
    inner = recorded_transport(repo_root, today=clock.now().date().isoformat())
    log: list[str] = []
    ctx_transport = context if context is not None else ctxs.context_transport(ctxs.standard_bodies(), log=log)
    transport = ctxs.combined_transport(inner, ctx_transport)
    code, out, err = ctxs.run_gli(db, repo_root, env=env, transport=transport, clock=clock, flags=flags)
    return {"code": code, "out": out, "err": err, "db": db, "log": log, "inner": inner}


@pytest.fixture(scope="module")
def off_run(world, tmp_path_factory, repo_root):
    return make_run(world, tmp_path_factory.mktemp("off"), "off", repo_root, env=FRED_ENV)


def assert_same_as_off(run, off):
    assert run["code"] == off["code"]
    assert run["out"] == off["out"]
    assert ctxs.dump_tables(run["db"]) == ctxs.dump_tables(off["db"])


def test_with_the_setting_off_no_context_request_is_made_and_no_file_appears(off_run):
    assert off_run["log"] == []
    assert not store.context_path(off_run["db"]).exists()
    report = json.loads(off_run["out"])
    assert off_run["code"] == STATUS_EXIT[report["status"]]


def test_setting_on_or_off_the_run_is_identical_and_the_context_file_holds_both_series(
    world, off_run, tmp_path, repo_root
):
    on = make_run(world, tmp_path, "on", repo_root, env=ON_ENV)
    assert_same_as_off(on, off_run)
    assert on["err"] == off_run["err"]
    assert on["code"] == STATUS_EXIT[json.loads(on["out"])["status"]]
    ctx_file = store.context_path(on["db"])
    assert ctx_file.exists() and ctx_file.parent == on["db"].parent
    assert ctx_rows(ctx_file, "SELECT DISTINCT series_key FROM ctx_observation ORDER BY 1") == [
        ("nasdaqcom",),
        ("sp500",),
    ]
    assert len(on["log"]) == 2
    lowered = on["out"].lower()
    assert "sp500" not in lowered and "nasdaq" not in lowered and "context" not in lowered
    # the main store holds no trace of either series
    main_dump = repr(ctxs.dump_tables(on["db"])).lower()
    assert "sp500" not in main_dump and "nasdaqcom" not in main_dump and "fred_context" not in main_dump
    # gli verify on the two result stores prints identical output
    code_on, out_on, err_on = run_cli(["verify", "--json"], on["db"], repo_root)
    code_off, out_off, err_off = run_cli(["verify", "--json"], off_run["db"], repo_root)
    assert (code_on, out_on, err_on) == (code_off, out_off, err_off)


def test_no_fetch_with_the_setting_on_makes_no_context_request_and_creates_no_file(
    world, tmp_path, repo_root
):
    run = make_run(world, tmp_path, "nofetch", repo_root, env=ON_ENV, flags=("--no-fetch",))
    assert run["log"] == []
    assert not store.context_path(run["db"]).exists()


def test_an_unforced_run_fetches_at_most_once_per_series_per_utc_day(world, tmp_path, repo_root):
    folder = tmp_path / "daily"
    folder.mkdir()
    db = world_copy(world, folder / "gli.db")
    clock = FakeClock(ctxs.RUN_AT)
    log: list[str] = []
    transport = ctxs.combined_transport(
        recorded_transport(repo_root, today=clock.now().date().isoformat()),
        ctxs.context_transport(ctxs.standard_bodies(), log=log),
    )

    def run_again():
        return ctxs.run_gli(db, repo_root, env=ON_ENV, transport=transport, clock=clock, flags=())

    run_again()
    assert len(log) == 2
    clock.advance(hours=7)
    run_again()
    assert len(log) == 2  # the same UTC day: no context request
    clock.advance(days=1)
    transport = ctxs.combined_transport(
        recorded_transport(repo_root, today=clock.now().date().isoformat()),
        ctxs.context_transport(ctxs.standard_bodies(), log=log),
    )
    run_again()
    assert len(log) == 4


FAILURES = {
    "http_500": lambda: ctxs.context_transport(ctxs.standard_bodies(), status={"SP500": 500, "NASDAQCOM": 500}),
    "unparseable": lambda: ctxs.context_transport({"SP500": b"<html>no</html>", "NASDAQCOM": b"\xff\xfe\x00"}),
    "transport": lambda: ctxs.failing_transport(lambda request: httpx2.ConnectError("boom", request=request)),
}


@pytest.mark.parametrize("name", sorted(FAILURES))
def test_a_failing_context_fetch_leaves_the_run_identical_and_shows_only_as_fetch_rows(
    name, world, off_run, tmp_path, repo_root
):
    run = make_run(world, tmp_path, name, repo_root, env=ON_ENV, context=FAILURES[name]())
    assert_same_as_off(run, off_run)
    assert run["err"] == off_run["err"]  # a recorded failure writes nothing to stderr
    ctx_file = store.context_path(run["db"])
    assert ctx_rows(ctx_file, "SELECT series_key, parse_ok FROM ctx_fetch ORDER BY fetch_id") == [
        ("sp500", 0),
        ("nasdaqcom", 0),
        ("eurostoxx50", 0),
    ]
    assert ctx_rows(ctx_file, "SELECT COUNT(*) FROM ctx_observation") == [(0,)]


def test_a_fault_in_the_hook_leaves_the_run_identical_and_writes_one_type_name_line(
    world, off_run, tmp_path, repo_root, monkeypatch
):
    def boom(*_args, **_kwargs):
        raise RuntimeError("secret detail that must not reach stderr")

    monkeypatch.setattr(refresh, "refresh_all", boom)
    run = make_run(world, tmp_path, "fault", repo_root, env=ON_ENV)
    assert_same_as_off(run, off_run)
    assert run["err"] == off_run["err"] + STDERR_LINE
    assert run["err"].count("gli: context fetch failed") == 1
    assert "secret detail" not in run["err"]
    assert not store.context_path(run["db"]).exists()
