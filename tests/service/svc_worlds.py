"""Shared Phase 5 worlds (plan 05-01): one store every later Phase 5 test reads.

Test modules must not import each other, so the recorded-transport helpers of
``test_svc_run_idempotent.py`` are copied here. Nothing opens a socket: the store is built through
``gli.cli.main`` with a fake clock and the recorded transport (RQ-1).

``combined_world`` holds the backfill finals 2026-07 to 2026-09 and the live prints a run stores:
flash 2026-10 and nowcast 2026-11 from a forced run at ``RUN1_AT`` (with the key-free FRED route
switched on in the test environment only), then preliminary 2026-10 from a no-fetch run at ``RUN2_AT``.
It is built once per test session; tests read ``world_copy`` copies and never write the original.
"""

from __future__ import annotations

import datetime as dt
import io
from pathlib import Path

from svc_seed import seed_methodology
from svc_stores import METHODOLOGY, copy_store, run_cli
from svc_support import FakeClock, FixtureTransport

from gli import cli
from gli.redact import canonical_url
from gli.store import open_reader, open_writer

RUN1_AT = dt.datetime(2026, 11, 24, 15, 0, 0, tzinfo=dt.UTC)
RUN2_AT = dt.datetime(2026, 12, 8, 14, 0, 0, tzinfo=dt.UTC)

WORLD_BACKFILL = {("final", "2026-07"), ("final", "2026-08"), ("final", "2026-09")}
WORLD_LIVE = {("flash", "2026-10"), ("nowcast", "2026-11"), ("preliminary", "2026-10")}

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
NYFED_URL = (
    "https://markets.newyorkfed.org/api/rp/results/search.json"
    "?startDate=2003-01-01&endDate={end}&operationType=reverserepo"
)
SEED_STAMP = "2026-11-17T00:00:00Z"

_BUILT: dict[str, Path] = {}


def recorded_files(root: Path) -> list[Path]:
    files = [root / HISTORY / "fred" / f"fredgraph_{name}.csv" for name in FRED_FILES]
    files.append(root / HISTORY / "nyfed/rp_results_2003_onward.json")
    files += [
        root / HISTORY / "ecb" / name
        for name in ("bsi_m2_full.csv", "exr_reference_rates_2013_onward.csv", "ilm_eurosystem_assets_full.csv")
    ]
    files += [root / HISTORY / "boj" / name for name in ("bs01_mabjmta_full.csv", "md02_m2_full.csv")]
    files += [root / "tests/fixtures/pboc" / name for name in PBOC_FILES]
    return files


def recorded_transport(repo_root: Path, *, today: str = "2026-11-24") -> FixtureTransport:
    """The recorded sources; the NY Fed request carries today's date, so it is aliased to the recording."""
    aliases = {}
    if today != NYFED_RECORDED_END:
        aliases[canonical_url(NYFED_URL.format(end=today))] = canonical_url(NYFED_URL.format(end=NYFED_RECORDED_END))
    return FixtureTransport.from_files(recorded_files(Path(repo_root)), aliases)


def _run_verb(db: Path, repo_root: Path, clock: FakeClock, flags: list[str], *, transport, env) -> tuple[int, str, str]:
    ctx = cli.Context(
        now=clock.now,
        sleep=clock.sleep,
        monotonic=clock.monotonic,
        transport=transport,
        env=env,
        stdout=io.StringIO(),
        stderr=io.StringIO(),
    )
    args = ["run", "--json", *flags, "--db", str(db), "--methodology", str(Path(repo_root) / METHODOLOGY)]
    code = cli.main(args, ctx=ctx)
    return code, ctx.stdout.getvalue(), ctx.stderr.getvalue()


def print_set(db: Path) -> set[tuple[str, str, str]]:
    """``(origin, kind, ref_period)`` of every stored print."""
    conn = open_reader(db)
    try:
        return {(o, k, p) for o, k, p in conn.execute("SELECT origin, kind, ref_period FROM print")}
    finally:
        conn.close()


def combined_world(tmp_path_factory, repo_root: Path) -> Path:
    """The store of the backfill finals plus the live prints, built once per session; returns its path."""
    if "combined" in _BUILT:
        return _BUILT["combined"]
    repo_root = Path(repo_root)
    db = tmp_path_factory.mktemp("svc-combined-world") / "gli.db"
    code, _out, err = run_cli(
        ["backfill", "--policy", "latest", "--recorded-history", str(repo_root), "--from", "2026-07", "--to", "2026-09"],
        db,
        repo_root,
    )
    assert code == 0, err
    clock = FakeClock(RUN1_AT)
    code, _out, err = _run_verb(
        db,
        repo_root,
        clock,
        ["--force"],
        transport=recorded_transport(repo_root, today=RUN1_AT.date().isoformat()),
        env={"GLI_FRED_KEYLESS_ROUTE": "1"},
    )
    assert code == 0, err
    clock = FakeClock(RUN2_AT)
    code, _out, err = _run_verb(db, repo_root, clock, ["--no-fetch"], transport=FixtureTransport({}), env={})
    assert code == 0, err
    expected = {("backfill", k, p) for k, p in WORLD_BACKFILL} | {("live", k, p) for k, p in WORLD_LIVE}
    found = print_set(db)
    assert found == expected, f"extra: {sorted(found - expected)}; missing: {sorted(expected - found)}"
    # The returned store is itself a backup-API snapshot, so ``world_copy`` (the same call) yields a
    # file with the same digest and the build database, with its write-ahead log, is never read.
    world = copy_store(db, db.with_name("world.db"))
    _BUILT["combined"] = world
    return world


def world_copy(world: Path, target: Path) -> Path:
    """A consistent copy of a world store, so a test never writes the shared original."""
    return copy_store(world, target)


def empty_store(path: Path, repo_root: Path) -> Path:
    """A migrated store holding the methodology and no print and no run."""
    conn = open_writer(path)
    try:
        seed_methodology(conn, Path(repo_root), now=SEED_STAMP)
    finally:
        conn.close()
    return path
