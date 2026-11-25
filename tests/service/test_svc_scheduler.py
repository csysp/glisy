"""The in-process scheduler (plan 05-05, D-08, RO-1): decide from the read side, run off the loop.

Everything is offline and nothing sleeps: a FakeClock stands in for time, the wait of the loop is an
injected callable, and the real runner runs only with ``fetch=False`` over a copy of the shared world
store (RQ-1).
"""

from __future__ import annotations

import asyncio
import datetime as dt
import threading

import pytest
from svc_stores import context, file_digest
from svc_support import FakeClock
from svc_worlds import combined_world, world_copy

from gli import readops, runner
from gli.config import load_settings
from gli.scheduler import Decision, Scheduler, TickOutcome, decide
from gli.store import open_reader

MONDAY = dt.datetime(2026, 12, 14, 14, 0, 0, tzinfo=dt.UTC)  # a Monday, 09:00 America/New_York
METHODOLOGY = "methodology/gli-v1.0.toml"


@pytest.fixture(scope="module")
def world(tmp_path_factory, repo_root):
    return combined_world(tmp_path_factory, repo_root)


def run_rows(db) -> int:
    conn = open_reader(db)
    try:
        return conn.execute("SELECT COUNT(*) FROM run").fetchone()[0]
    finally:
        conn.close()


def real_scheduler(world, tmp_path, repo_root, clock, **overrides):
    db = world_copy(world, tmp_path / "gli.db")
    settings = load_settings({}, db=db, methodology=repo_root / METHODOLOGY)
    ctx = context(clock)
    options = dict(
        settings=settings,
        ctx=ctx,
        tick_seconds=900,
        min_refetch_hours=0,
        run=lambda: runner.run_once(settings, ctx=ctx, fetch=False),
    )
    options.update(overrides)
    return db, Scheduler(**options)


# -- the tracer: a real catch-up tick, then an idle tick ----------------------------------------


def test_a_catch_up_tick_runs_the_real_runner_and_the_next_tick_is_idle(world, tmp_path, repo_root):
    before_world = file_digest(world)
    clock = FakeClock(MONDAY)
    db, scheduler = real_scheduler(world, tmp_path, repo_root, clock)
    rows = run_rows(db)

    first = asyncio.run(scheduler.tick())
    assert first.result == "ran:ok"
    assert first.reason == "due"
    assert run_rows(db) == rows + 1
    assert scheduler.attempted != set()

    clock.advance(minutes=15)
    second = asyncio.run(scheduler.tick())
    assert second.result == "skipped"
    assert second.reason == "idle"
    assert run_rows(db) == rows + 1
    assert [o.result for o in scheduler.history] == ["ran:ok", "skipped"]
    assert file_digest(world) == before_world
    assert scheduler.busy is False
