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

import pytest
from svc_seed import golden_real_frame, seed_methodology, seed_observations
from svc_support import FakeClock, FixtureTransport

from gli import cli, disclaimer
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
STANDING = "The index has not been shown to forecast returns."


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

