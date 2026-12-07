"""``gli run`` over recorded fixtures: idempotency, failure isolation, fallbacks, lock, catch-up (RS-2, RD-2).

Everything is offline. A fake clock stands at 2026-11-24T15:00Z; the transport serves the recorded
history files (the key-free FRED route is switched on in the test environment only); the store is
seeded with the real golden inputs, which is what a run after a backfill finds. Counts of rows are
read straight from the database file.
"""

from __future__ import annotations

import datetime as dt
import io
import json
import shutil
import sqlite3
from pathlib import Path

import httpx2
import pytest
from svc_seed import golden_real_frame, seed_methodology, seed_observations
from svc_support import FakeClock, FixtureTransport

from gli import cli, disclaimer, planner
from gli.connectors import fred
from gli.lock import single_run_lock
from gli.redact import canonical_url
from gli.store import open_reader, open_writer

NOW = dt.datetime(2026, 11, 24, 15, 0, 0, tzinfo=dt.UTC)
METHODOLOGY = "methodology/gli-v1.0.toml"
HISTORY = "tests/fixtures_history"
FRED_FILES = (
    "walcl",
    "wdtgal",
    "m2ns",
    "dexuseu",
    "dexusuk",
    "dexjpus",
    "dexcaus",
    "dexsdus",
    "dexszus",
)
PBOC_FILES = (
    "cn_stats_years.html",
    "cn_2026_bucket.html",
    "cn_2025_bucket.html",
    "cn_2026_hbtjgl.html",
    "cn_2025_hbtjgl.html",
    "cn_2026_balance_sheet.htm",
    "cn_2026_money_supply.htm",
    "cn_2025_balance_sheet.htm",
    "cn_2025_money_supply.htm",
)
NYFED_RECORDED_END = "2026-11-17"
NYFED_URL = "https://markets.newyorkfed.org/api/rp/results/search.json?startDate=2003-01-01&endDate={end}&operationType=reverserepo"
COUNTED = ("observation", "raw_payload", "print", "print_series")
GROWING = ("source_fetch", "run", "run_connector")
STANDING = disclaimer.STANDING_LINE  # never typed here: one tracked file holds the sentence


# -- support ---------------------------------------------------------------------------------


def recorded_files(root: Path) -> list[Path]:
    files = [root / HISTORY / "fred" / f"fredgraph_{name}.csv" for name in FRED_FILES]
    files.append(root / HISTORY / "nyfed/rp_results_2003_onward.json")
    files += [root / HISTORY / "ecb" / name for name in ("bsi_m2_full.csv", "exr_reference_rates_2013_onward.csv", "ilm_eurosystem_assets_full.csv")]
    files += [root / HISTORY / "boj" / name for name in ("bs01_mabjmta_full.csv", "md02_m2_full.csv")]
    files += [root / "tests/fixtures/pboc" / name for name in PBOC_FILES]
    return files


def recorded_transport(root: Path, *, today: str = "2026-11-24") -> FixtureTransport:
    """The recorded sources; the NY Fed request carries today's date, so it is aliased to the recording."""
    aliases = {}
    if today != NYFED_RECORDED_END:
        aliases[canonical_url(NYFED_URL.format(end=today))] = canonical_url(NYFED_URL.format(end=NYFED_RECORDED_END))
    return FixtureTransport.from_files(recorded_files(root), aliases)


def make_context(transport, clock: FakeClock, env: dict | None = None) -> cli.Context:
    return cli.Context(
        now=clock.now,
        sleep=clock.sleep,
        monotonic=clock.monotonic,
        transport=transport,
        env={"GLI_FRED_KEYLESS_ROUTE": "1", **(env or {})},
        stdout=io.StringIO(),
        stderr=io.StringIO(),
    )


def run_gli(db: Path, root: Path, ctx: cli.Context, *flags: str) -> int:
    return cli.main(["run", "--json", *flags, "--db", str(db), "--methodology", str(root / METHODOLOGY)], ctx=ctx)


def report_of(ctx: cli.Context) -> dict:
    return json.loads(ctx.stdout.getvalue())


def counts(db: Path, tables) -> dict[str, int]:
    conn = open_reader(db)
    try:
        return {t: conn.execute(f'SELECT COUNT(*) FROM "{t}"').fetchone()[0] for t in tables}
    finally:
        conn.close()


def live_prints(db: Path) -> list[dict]:
    conn = open_reader(db)
    try:
        conn.row_factory = sqlite3.Row
        return [dict(r) for r in conn.execute("SELECT * FROM print WHERE origin = 'live' ORDER BY print_id")]
    finally:
        conn.close()


def seeded_db(path: Path, root: Path) -> Path:
    conn = open_writer(path)
    try:
        stamp = "2026-11-17T00:00:00Z"
        seed_methodology(conn, root, now=stamp)
        seed_observations(conn, golden_real_frame(root), now=stamp)
    finally:
        conn.close()
    return path


@pytest.fixture(scope="module")
def world(repo_root, tmp_path_factory):
    """A seeded store, a first run (forced) and a second identical run, with the table counts between."""
    folder = tmp_path_factory.mktemp("run_world")
    db = seeded_db(folder / "gli.db", repo_root)
    clock = FakeClock(NOW)
    before = counts(db, COUNTED + GROWING)
    transport1 = recorded_transport(repo_root)
    ctx1 = make_context(transport1, clock)
    code1 = run_gli(db, repo_root, ctx1, "--force")
    after_first = counts(db, COUNTED + GROWING)
    shutil.copy2(db, folder / "after_first.db")
    transport2 = recorded_transport(repo_root)
    ctx2 = make_context(transport2, clock)
    code2 = run_gli(db, repo_root, ctx2, "--force")
    after_second = counts(db, COUNTED + GROWING)
    return {
        "folder": folder,
        "db": db,
        "first_db": folder / "after_first.db",
        "clock_end": clock.now(),
        "before": before,
        "after_first": after_first,
        "after_second": after_second,
        "code1": code1,
        "code2": code2,
        "ctx1": ctx1,
        "ctx2": ctx2,
        "transport1": transport1,
        "transport2": transport2,
    }


# -- tracer: gli run over recorded fixtures, then again -------------------------------------------


def test_the_first_run_exits_zero_and_replays_every_request_from_a_fixture(world):
    ctx = world["ctx1"]
    assert world["code1"] == 0, ctx.stderr.getvalue()
    assert world["transport1"].misses == []
    report = report_of(ctx)
    assert report["status"] == "ok"
    assert [c["name"] for c in report["connectors"]] == ["fred", "nyfed", "ecb", "boj", "pboc"]
    assert {c["status"] for c in report["connectors"]} == {"ok"}
    assert report["fallbacks_used"] == []


def test_the_first_run_stores_the_due_flash_and_nowcast_as_live_strict_prints(world):
    rows = {(p["kind"], p["ref_period"]): p for p in live_prints(world["first_db"])}
    assert set(rows) == {("flash", "2026-10"), ("nowcast", "2026-11")}
    for row in rows.values():
        assert row["origin"] == "live"
        assert row["vintage_policy"] == "strict"
        assert row["asof_date"] == "2026-11-24"
        assert row["known_at_cutoff"] == "2026-11-24T15:00:00Z"
        assert "strict" in row["vintage_basis"]
        body = json.loads(row["result_json"])
        assert body["disclaimer"] == STANDING
        assert body["planner_reason"] in ("first_monday", "weekly")
    flash = json.loads(rows[("flash", "2026-10")]["result_json"])
    assert flash["late"] is True  # 22 days after the first Monday of November
    assert flash["degraded"] is True and flash["carried"]


def test_the_report_names_the_stored_prints_and_the_live_from_marker(world):
    report = report_of(world["ctx1"])
    assert {(p["kind"], p["ref_period"]) for p in report["prints_stored"]} == {("flash", "2026-10"), ("nowcast", "2026-11")}
    assert report["prints_failed"] == []
    assert report["live_from_period"] == "2026-10"
    assert report["disclaimer"] == disclaimer.STANDING_LINE


def test_a_second_identical_run_exits_zero_and_adds_no_stored_data(world):
    assert world["code2"] == 0, world["ctx2"].stderr.getvalue()
    assert world["transport2"].misses == []
    first, second = world["after_first"], world["after_second"]
    for table in COUNTED:
        assert second[table] == first[table], table
    for table in GROWING:  # the fetch log and the run rows grow, by design
        assert second[table] > first[table], table
    report = report_of(world["ctx2"])
    assert report["prints_stored"] == [] and report["prints_failed"] == [] and report["due"] == []


def test_the_first_run_added_data_to_the_seeded_store(world):
    before, first = world["before"], world["after_first"]
    assert first["print"] == before["print"] + 2
    assert first["source_fetch"] > before["source_fetch"]
    assert first["raw_payload"] > before["raw_payload"]


# -- failure isolation, fallbacks, refetch interval, lock --------------------------------------------


def fresh_copy(world, tmp_path) -> Path:
    db = tmp_path / "gli.db"
    shutil.copy2(world["first_db"], db)
    return db


def status_rows(db: Path) -> dict[str, tuple[str, str]]:
    conn = open_reader(db)
    try:
        last = conn.execute("SELECT MAX(run_id) FROM run").fetchone()[0]
        rows = conn.execute("SELECT connector, status, detail FROM run_connector WHERE run_id = ?", (last,)).fetchall()
        return {c: (s, d) for c, s, d in rows}
    finally:
        conn.close()


class Wrapped(httpx2.MockTransport):
    """Answers ``broken`` hosts with a status and everything else from ``inner``."""

    def __init__(self, inner: FixtureTransport, broken: dict[str, int]):
        self.inner, self.broken = inner, broken
        self.seen: list[str] = []
        super().__init__(self._handle)

    def _handle(self, request: httpx2.Request) -> httpx2.Response:
        self.seen.append(str(request.url.host) + str(request.url.path))
        status = self.broken.get(request.url.host)
        if status is not None:
            return httpx2.Response(status, content=b"unavailable")
        return self.inner.handle_request(request)


def test_a_failing_ecb_does_not_stop_the_others_and_the_dbnomics_fallback_is_requested(world, repo_root, tmp_path):
    db = fresh_copy(world, tmp_path)
    clock = FakeClock(NOW + dt.timedelta(days=1))
    inner = recorded_transport(repo_root, today="2026-11-25")
    transport = Wrapped(inner, {"data-api.ecb.europa.eu": 500})
    ctx = make_context(transport, clock)
    code = run_gli(db, repo_root, ctx, "--force")
    assert code == 2, ctx.stderr.getvalue()
    report = report_of(ctx)
    assert report["status"] == "partial"
    by_name = {c["name"]: c for c in report["connectors"]}
    assert by_name["ecb"]["status"] == "failed" and by_name["ecb"]["failure_codes"]
    for name in ("fred", "nyfed", "boj", "pboc"):
        assert by_name[name]["status"] == "ok", name
        assert by_name[name]["payloads"] > 0
    conn = open_reader(db)
    try:
        run = conn.execute("SELECT status FROM run ORDER BY run_id DESC LIMIT 1").fetchone()[0]
    finally:
        conn.close()
    assert run == "partial"
    assert status_rows(db)["ecb"][0] == "failed"
    used = {f["connector"]: f for f in report["fallbacks_used"]}
    assert "dbnomics" in used and used["dbnomics"]["series"] == ["ea_m2"]
    assert any("api.db.nomics.world" in seen for seen in transport.seen)


def test_a_fallback_row_never_replaces_a_primary_value(world, repo_root, tmp_path):
    db = fresh_copy(world, tmp_path)
    clock = FakeClock(NOW + dt.timedelta(days=1))
    ctx = make_context(Wrapped(recorded_transport(repo_root, today="2026-11-25"), {"data-api.ecb.europa.eu": 500}), clock)
    run_gli(db, repo_root, ctx, "--force")
    conn = open_reader(db)
    try:
        primary = {
            (d, v)
            for d, v in conn.execute("SELECT obs_date, value FROM observation WHERE series_id = 'ea_m2' AND role != 'fallback'")
        }
        fallback_dates = {d for (d,) in conn.execute("SELECT obs_date FROM observation WHERE series_id = 'ea_m2' AND role = 'fallback'")}
    finally:
        conn.close()
    assert primary  # the earlier primary history is intact
    assert not ({d for d, _v in primary} & fallback_dates)  # a fallback never covers a date a primary has


def test_with_no_fred_key_and_the_keyless_route_off_fred_is_skipped_and_the_package_fallbacks_are_requested(
    world, repo_root, tmp_path
):
    db = fresh_copy(world, tmp_path)
    clock = FakeClock(NOW + dt.timedelta(days=1))
    inner = recorded_transport(repo_root, today="2026-11-25")
    ctx = make_context(inner, clock, {"GLI_FRED_KEYLESS_ROUTE": "0"})
    code = run_gli(db, repo_root, ctx, "--force")
    assert code == 0, ctx.stderr.getvalue()
    report = report_of(ctx)
    by_name = {c["name"]: c for c in report["connectors"]}
    assert by_name["fred"]["status"] == "skipped" and by_name["fred"]["detail"] == "no key"
    assert by_name["fred"]["failure_codes"] == []
    assert report["status"] == "ok"
    used = {f["connector"]: f for f in report["fallbacks_used"]}
    assert used["treasury"]["series"] == ["us_tga"]
    assert "us_m2" in used["fedboard"]["series"]
    assert used["fred"]["status"] == "skipped" and used["fred"]["detail"] == "no key"
    hosts = {url.split("/")[2] if "//" in url else url.split("/")[0] for _m, url in inner.requests}
    assert "api.fiscaldata.treasury.gov" in hosts and "www.federalreserve.gov" in hosts
    assert not any(host.endswith("stlouisfed.org") for host in hosts)


def test_a_run_inside_the_refetch_interval_fetches_nothing_unless_forced(world, repo_root, tmp_path):
    db = fresh_copy(world, tmp_path)
    clock = FakeClock(world["clock_end"] + dt.timedelta(hours=1))
    transport = recorded_transport(repo_root, today="2026-11-24")
    ctx = make_context(transport, clock)
    code = run_gli(db, repo_root, ctx)
    assert code == 0, ctx.stderr.getvalue()
    assert transport.requests == []
    report = report_of(ctx)
    assert [(c["name"], c["status"], c["detail"]) for c in report["connectors"]] == [
        (name, "skipped", "recent") for name in ("fred", "nyfed", "ecb", "boj", "pboc")
    ]
    assert report["fallbacks_used"] == []
    # the environment can switch the interval off
    transport = recorded_transport(repo_root, today="2026-11-24")
    ctx = make_context(transport, clock, {"GLI_MIN_REFETCH_HOURS": "0"})
    assert run_gli(db, repo_root, ctx) == 0
    assert transport.requests != []
    assert {c["status"] for c in report_of(ctx)["connectors"]} == {"ok"}


def test_a_failed_fetch_does_not_count_as_recent_so_the_next_run_retries_it(world, repo_root, tmp_path):
    db = fresh_copy(world, tmp_path)
    clock = FakeClock(NOW + dt.timedelta(days=1))
    broken = Wrapped(recorded_transport(repo_root, today="2026-11-25"), {"data-api.ecb.europa.eu": 500})
    first = make_context(broken, clock)
    assert run_gli(db, repo_root, first, "--force") == 2  # ecb failed, the others fetched
    assert status_rows(db)["ecb"][0] == "failed"
    # half an hour later, inside the six-hour interval, ECB works again: only the failed connector is retried
    clock.advance(minutes=30)
    transport = recorded_transport(repo_root, today="2026-11-25")
    ctx = make_context(transport, clock)
    assert run_gli(db, repo_root, ctx) == 0, ctx.stderr.getvalue()
    by_name = {c["name"]: c for c in report_of(ctx)["connectors"]}
    assert by_name["ecb"]["status"] == "ok" and by_name["ecb"]["payloads"] > 0
    for name in ("fred", "nyfed", "boj", "pboc"):
        assert (by_name[name]["status"], by_name[name]["detail"]) == ("skipped", "recent"), name
    assert transport.requests, "the failed connector was not requested again"
    assert status_rows(db)["ecb"][0] == "ok"


def test_a_run_after_the_interval_fetches_again(world, repo_root, tmp_path):
    db = fresh_copy(world, tmp_path)
    clock = FakeClock(world["clock_end"] + dt.timedelta(hours=7))
    transport = recorded_transport(repo_root, today="2026-11-24")
    ctx = make_context(transport, clock)
    assert run_gli(db, repo_root, ctx) == 0
    assert transport.requests != []


def test_a_held_lock_gives_exit_four_and_leaves_the_database_unchanged(world, repo_root, tmp_path):
    db = fresh_copy(world, tmp_path)
    before = db.read_bytes()
    clock = FakeClock(NOW + dt.timedelta(days=1))
    transport = recorded_transport(repo_root)
    ctx = make_context(transport, clock)
    with single_run_lock(db):
        code = run_gli(db, repo_root, ctx, "--force")
    assert code == 4
    assert ctx.stderr.getvalue().strip() == "gli: another run holds the lock"
    assert ctx.stdout.getvalue() == ""
    assert transport.requests == []
    assert db.read_bytes() == before
    assert not Path(f"{db}-wal").exists()


def test_a_fault_in_one_connector_is_a_code_never_a_message(world, repo_root, tmp_path, monkeypatch, sentinel_key):
    db = fresh_copy(world, tmp_path)
    from gli.connectors import boj

    def boom(self, client, ctx):
        raise RuntimeError(f"upstream said https://example.invalid/x?api_key={sentinel_key}")

    monkeypatch.setattr(type(boj.CONNECTOR), "fetch", boom)
    clock = FakeClock(NOW + dt.timedelta(days=1))
    ctx = make_context(recorded_transport(repo_root, today="2026-11-25"), clock)
    code = run_gli(db, repo_root, ctx, "--force")
    assert code == 2
    report = report_of(ctx)
    by_name = {c["name"]: c for c in report["connectors"]}
    assert by_name["boj"]["status"] == "failed" and by_name["boj"]["failure_codes"] == ["fault:RuntimeError"]
    assert by_name["ecb"]["status"] == "ok"
    text = ctx.stdout.getvalue() + ctx.stderr.getvalue()
    assert sentinel_key not in text and "upstream said" not in text
    conn = open_reader(db)
    try:
        dump = "\n".join(str(row) for row in conn.iterdump()) if hasattr(conn, "iterdump") else ""
    finally:
        conn.close()
    assert sentinel_key not in dump


def test_the_json_report_has_no_keyed_url_no_exception_text_and_the_standing_line(world, repo_root, tmp_path, sentinel_key):
    db = fresh_copy(world, tmp_path)
    clock = FakeClock(NOW + dt.timedelta(days=1))
    ctx = make_context(recorded_transport(repo_root, today="2026-11-25"), clock, {"GLI_FRED_API_KEY": sentinel_key})
    # with a key the FRED v1 route is requested; no fixture exists for it, so every request misses (599)
    run_gli(db, repo_root, ctx, "--force")
    text = ctx.stdout.getvalue()
    report = json.loads(text)
    assert sentinel_key not in text
    assert "api_key" not in text and "Traceback" not in text
    assert report["disclaimer"] == STANDING
    conn = open_reader(db)
    try:
        stored = " ".join(str(v) for (v,) in conn.execute("SELECT request_redacted FROM source_fetch"))
        stored += " ".join(str(v) for (v,) in conn.execute("SELECT COALESCE(error_redacted, '') FROM source_fetch"))
        stored += " ".join(str(v) for (v,) in conn.execute("SELECT COALESCE(report_json, '') FROM run"))
    finally:
        conn.close()
    assert sentinel_key not in stored


# -- catch-up through the CLI ----------------------------------------------------------------------


def run_no_fetch(db: Path, root: Path, when: dt.datetime) -> tuple[int, dict]:
    transport = FixtureTransport({})
    ctx = make_context(transport, FakeClock(when))
    code = run_gli(db, root, ctx, "--no-fetch")
    assert transport.requests == []
    return code, report_of(ctx)


def accounted(report: dict) -> None:
    """Every due item is stored, already existing, or reported as not computable: none is dropped."""
    outcome = (
        {(p["kind"], p["ref_period"]) for p in report["prints_stored"]}
        | {(p["kind"], p["ref_period"]) for p in report["prints_existing"]}
        | {(p["kind"], p["ref_period"]) for p in report["prints_failed"]}
    )
    assert {(d["kind"], d["ref_period"]) for d in report["due"]} == outcome


def test_catch_up_after_missed_runs_computes_the_backstop_preliminary_and_one_nowcast(world, repo_root, tmp_path):
    db = tmp_path / "gli.db"
    shutil.copy2(world["first_db"], db)
    code, report = run_no_fetch(db, repo_root, dt.datetime(2026, 12, 8, 14, 0, 0, tzinfo=dt.UTC))
    assert code == 0
    due = {(d["kind"], d["ref_period"]): d for d in report["due"]}
    assert due[("preliminary", "2026-10")]["reason"] == "backstop"
    assert ("flash", "2026-11") in due
    assert [d for d in report["due"] if d["kind"] == "nowcast"] == [
        {"kind": "nowcast", "ref_period": "2026-12", "reason": "weekly", "late": False}
    ]
    assert ("flash", "2026-10") not in due  # a past flash is never invented
    assert not [d for d in report["due"] if d["kind"] == "final"]
    accounted(report)
    rows = {(p["kind"], p["ref_period"]): p for p in live_prints(db)}
    assert ("preliminary", "2026-10") in rows
    prelim = json.loads(rows[("preliminary", "2026-10")]["result_json"])
    assert prelim["degraded"] is True
    assert {"us_m2", "ea_m2"} <= set(prelim["carried"])
    assert prelim["planner_reason"] == "backstop"
    weeks = {dt.date.fromisoformat(p["asof_date"]).isocalendar()[1] for p in rows.values() if p["kind"] == "nowcast"}
    assert 49 not in weeks  # the missed week (2026-11-30 to 2026-12-06) has no nowcast


def test_catch_up_later_returns_exactly_what_the_planner_owes_for_the_stored_state(world, repo_root, tmp_path):
    db = tmp_path / "gli.db"
    shutil.copy2(world["first_db"], db)
    run_no_fetch(db, repo_root, dt.datetime(2026, 12, 8, 14, 0, 0, tzinfo=dt.UTC))
    code, report = run_no_fetch(db, repo_root, dt.datetime(2027, 1, 19, 14, 0, 0, tzinfo=dt.UTC))
    assert code == 0
    kinds = {(d["kind"], d["ref_period"]): d["reason"] for d in report["due"]}
    assert kinds[("preliminary", "2026-11")] == "backstop"
    assert ("flash", "2026-12") in kinds
    assert [d["ref_period"] for d in report["due"] if d["kind"] == "nowcast"] == ["2027-01"]
    finals = {ref for (kind, ref) in kinds if kind == "final"}
    stored_prelim_nov = ("preliminary", "2026-11") in {(p["kind"], p["ref_period"]) for p in report["prints_stored"]}
    assert (finals == {"2026-10"}) if stored_prelim_nov else (finals == set())
    accounted(report)


def test_after_the_run_the_planner_agrees_with_the_store_and_owes_nothing(world, tmp_path):
    db = tmp_path / "gli.db"
    shutil.copy2(world["first_db"], db)
    # after the second run, nothing is owed on the same day: the planner agrees with the store
    conn = open_reader(db)
    try:
        stored = frozenset((k, r) for k, r in conn.execute("SELECT kind, ref_period FROM print WHERE origin = 'live'"))
        weeks = frozenset(
            dt.date.fromisoformat(a).isocalendar()[:2]
            for (a,) in conn.execute("SELECT asof_date FROM print WHERE origin = 'live' AND kind = 'nowcast'")
        )
    finally:
        conn.close()
    state = planner.PlannerState("2026-10", stored, weeks)
    assert planner.due(NOW, state, lambda _month: False) == []


def test_the_run_report_is_written_into_the_run_row(world):
    conn = open_reader(world["first_db"])
    try:
        text = conn.execute("SELECT report_json FROM run WHERE \"trigger\" = 'run' ORDER BY run_id LIMIT 1").fetchone()[0]
    finally:
        conn.close()
    stored = json.loads(text)
    assert stored["status"] == "ok" and stored["live_from_period"] == "2026-10"
    assert fred.NAME == "fred"
