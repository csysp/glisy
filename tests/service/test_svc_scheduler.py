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
from svc_stores import backfill_store, context, copy_store, file_digest
from svc_support import FakeClock
from svc_surfaces import cli_call
from svc_worlds import combined_world, world_copy

from gli import readops, runner
from gli.config import load_settings
from gli.lock import single_run_lock
from gli.scheduler import Decision, Scheduler, TickOutcome, decide
from gli.store import open_reader, open_writer

MONDAY = dt.datetime(2026, 12, 14, 14, 0, 0, tzinfo=dt.UTC)  # a Monday, 09:00 America/New_York
NEXT_MONDAY = dt.datetime(2026, 12, 21, 13, 25, 0, tzinfo=dt.UTC)  # Monday 08:25 America/New_York (EST)
METHODOLOGY = "methodology/gli-v1.0.toml"
STAMP = "%Y-%m-%dT%H:%M:%SZ"
NOWCAST_1214 = ("nowcast", "2026-12", "2026-12-14")
FLASH_1214 = ("flash", "2026-11", "2026-12-14")
NOWCAST_1221 = ("nowcast", "2026-12", "2026-12-21")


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
    """A scheduler over a copy of the world store whose run is the real runner without fetching."""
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


# -- hand-built views and fake callables --------------------------------------------------------


def stamp(when):
    return None if when is None else when.strftime(STAMP)


def make_view(now, *, due=(), fetched=None, connectors=("fred", "ecb"), live_from="2026-11", **fields):
    """A ``StatusView`` with the given due items; ``fetched`` is a datetime, None, or one per connector.

    ``live_from`` is the live_from_period marker; the default is a populated store, ``None`` is a store
    nobody has populated. Extra keyword arguments are forwarded to the view.
    """
    series = [
        readops.SeriesStatus(
            series_id=f"S_{name}",
            last_obs_date="2026-11",
            age_days=3,
            primary_connector=name,
            last_fetch_at=stamp(fetched.get(name) if isinstance(fetched, dict) else fetched),
            last_fetch_status="ok",
        )
        for name in connectors
    ]
    items = [readops.DueView(kind=k, ref_period=p, asof_date=a, reason="week") for k, p, a in due]
    return readops.StatusView(now=stamp(now), series=series, next_due=items, live_from_period=live_from, **fields)


class Report:
    """The part of a ``RunReport`` the scheduler reads."""

    def __init__(self, status="ok", prints_failed=()):
        self.status = status
        self.prints_failed = list(prints_failed)


def fake_scheduler(clock, *, view, run, min_refetch_hours=6, **overrides):
    """A scheduler over fake ``run`` and ``read_status`` callables."""
    options = dict(
        settings=load_settings({}, db="unused.db", methodology=METHODOLOGY),
        ctx=context(clock),
        tick_seconds=900,
        min_refetch_hours=min_refetch_hours,
        run=run,
        read_status=view,
    )
    options.update(overrides)
    return Scheduler(**options)


def drive(scheduler, clock, ticks, *, minutes=15):
    """Tick ``ticks`` times, advancing the fake clock between ticks; returns the outcomes."""

    async def go():
        out = []
        for index in range(ticks):
            if index:
                clock.advance(minutes=minutes)
            out.append(await scheduler.tick())
        return out

    return asyncio.run(go())


def fixed_view(due=(), fetched=MONDAY):
    return lambda now: make_view(now, due=due, fetched=fetched)


# -- decide -------------------------------------------------------------------------------------


def test_decide_runs_for_a_new_due_item():
    view = make_view(MONDAY, due=[NOWCAST_1214], fetched=MONDAY)
    decision = decide(view, now=MONDAY, attempted=set(), min_refetch_hours=6)
    assert decision == Decision(True, "due", frozenset({NOWCAST_1214}))


def test_decide_is_idle_for_an_attempted_item_with_fresh_fetches():
    view = make_view(MONDAY, due=[NOWCAST_1214], fetched=MONDAY - dt.timedelta(hours=1))
    decision = decide(view, now=MONDAY, attempted={NOWCAST_1214}, min_refetch_hours=6)
    assert (decision.run, decision.reason) == (False, "idle")


def test_decide_runs_when_one_new_member_joins_an_attempted_set():
    view = make_view(MONDAY, due=[NOWCAST_1214, FLASH_1214], fetched=MONDAY)
    decision = decide(view, now=MONDAY, attempted={NOWCAST_1214}, min_refetch_hours=6)
    assert (decision.run, decision.reason) == (True, "due")


def test_decide_refetches_when_a_primary_connector_is_older_than_the_interval():
    stale = MONDAY - dt.timedelta(hours=7)
    view = make_view(MONDAY, due=[NOWCAST_1214], fetched={"fred": MONDAY, "ecb": stale})
    decision = decide(view, now=MONDAY, attempted={NOWCAST_1214}, min_refetch_hours=6)
    assert (decision.run, decision.reason) == (True, "refetch")
    fresh = decide(view, now=MONDAY - dt.timedelta(hours=2), attempted={NOWCAST_1214}, min_refetch_hours=6)
    assert (fresh.run, fresh.reason) == (False, "idle")


def test_decide_refetches_a_connector_that_was_never_fetched():
    view = make_view(MONDAY, due=[], fetched={"fred": MONDAY, "ecb": None})
    decision = decide(view, now=MONDAY, attempted=set(), min_refetch_hours=6)
    assert (decision.run, decision.reason) == (True, "refetch")


def test_decide_holds_when_there_is_no_store_file():
    decision = decide(None, now=MONDAY, attempted=set(), min_refetch_hours=6)
    assert decision == Decision(False, "no_store", frozenset())


def test_decide_with_the_refetch_rule_off_stays_idle_for_attempted_items():
    view = make_view(MONDAY, due=[NOWCAST_1214], fetched=None)
    decision = decide(view, now=MONDAY, attempted={NOWCAST_1214}, min_refetch_hours=0)
    assert (decision.run, decision.reason) == (False, "idle")


def test_decide_ignores_a_connector_the_catalogue_does_not_know():
    view = make_view(MONDAY, due=[], fetched=None, connectors=("unknown",))
    assert decide(view, now=MONDAY, attempted=set(), min_refetch_hours=6).run is False


# -- the hot-loop guard -------------------------------------------------------------------------


def test_an_uncomputable_due_item_does_not_run_on_every_tick():
    clock = FakeClock(MONDAY)
    calls = []
    state = {"due": [NOWCAST_1214], "fetched": MONDAY}

    def run():
        calls.append(clock.now())
        return Report(prints_failed=["nowcast 2026-12"])

    # status keeps listing the nowcast as due (it cannot be computed); the connectors were fetched at T0
    scheduler = fake_scheduler(clock, view=lambda now: make_view(now, **state), run=run)
    outcomes = drive(scheduler, clock, 10)
    assert len(calls) == 1
    assert [o.result for o in outcomes] == ["ran:ok"] + ["skipped"] * 9

    # the next Monday 08:25 America/New_York: a new nowcast week is due and the fetches are fresh
    clock.advance(seconds=(NEXT_MONDAY - clock.now()).total_seconds())
    state.update(due=[NOWCAST_1214, NOWCAST_1221], fetched=NEXT_MONDAY)
    again = asyncio.run(scheduler.tick())
    assert (again.reason, again.result) == ("due", "ran:ok")
    assert len(calls) == 2
    assert NOWCAST_1221 in scheduler.attempted


def test_the_refetch_interval_lets_an_attempted_item_run_again():
    clock = FakeClock(MONDAY)
    calls = []
    scheduler = fake_scheduler(
        clock, view=fixed_view([NOWCAST_1214]), run=lambda: calls.append(1) or Report()
    )
    drive(scheduler, clock, 3)
    assert len(calls) == 1
    clock.advance(hours=7)  # the connectors fetched at T0 are now older than six hours
    outcome = asyncio.run(scheduler.tick())
    assert (outcome.reason, outcome.result) == ("refetch", "ran:ok")
    assert len(calls) == 2


def test_a_connector_that_never_records_a_fetch_runs_once_per_interval_not_per_tick():
    clock = FakeClock(MONDAY)
    calls = []
    scheduler = fake_scheduler(
        clock, view=fixed_view(fetched=None), run=lambda: calls.append(1) or Report()
    )
    outcomes = drive(scheduler, clock, 10)
    assert len(calls) == 1
    assert outcomes[0].reason == "refetch"
    clock.advance(hours=6)
    asyncio.run(scheduler.tick())
    assert len(calls) == 2


def test_a_missing_store_file_is_held_never_created_and_announced_once(tmp_path, caplog):
    clock = FakeClock(MONDAY)
    calls = []
    db = tmp_path / "missing.db"
    settings = load_settings({}, db=db, methodology=METHODOLOGY)
    scheduler = Scheduler(
        settings=settings,
        ctx=context(clock),
        tick_seconds=900,
        run=lambda: calls.append(1) or Report(),
    )
    with caplog.at_level("WARNING", logger="gli.scheduler"):
        outcomes = drive(scheduler, clock, 4)  # the default read side finds no file and reports no store
    assert [(o.reason, o.result) for o in outcomes] == [("no_store", "skipped")] * 4
    assert calls == []
    assert not db.exists()
    records = [r for r in caplog.records if r.name == "gli.scheduler" and r.levelname == "WARNING"]
    assert len(records) == 1
    assert "no store file" in records[0].getMessage() and "\n" not in records[0].getMessage()


# -- the first-store hold -----------------------------------------------------------------------


def test_decide_holds_a_store_with_no_run_no_print_and_no_marker():
    # a due item and never-fetched connectors would each run on a populated store
    view = make_view(MONDAY, due=[NOWCAST_1214], fetched=None, live_from=None)
    for hours in (6, 0):
        decision = decide(view, now=MONDAY, attempted=set(), min_refetch_hours=hours)
        assert decision == Decision(False, "empty_store", frozenset())


SIGNS_OF_USE = {
    "marker": dict(live_from="2026-11"),
    "run_row": dict(
        live_from=None,
        last_run=readops.RunStatus(
            run_id=1, trigger="backfill", started_at=MONDAY.strftime(STAMP), finished_at=None, status=None
        ),
    ),
    "print": dict(live_from=None, prints_by_origin={"backfill": 1}),
}


@pytest.mark.parametrize("sign", sorted(SIGNS_OF_USE))
def test_decide_lifts_the_hold_for_each_one_sign_of_use(sign):
    view = make_view(MONDAY, fetched=None, **SIGNS_OF_USE[sign])
    decision = decide(view, now=MONDAY, attempted=set(), min_refetch_hours=6)
    assert decision == Decision(True, "refetch", frozenset())


def test_a_held_tick_runs_nothing_and_the_tick_after_the_lift_runs_at_once():
    clock = FakeClock(MONDAY)
    calls = []
    state = {"live_from": None}
    scheduler = fake_scheduler(
        clock,
        view=lambda now: make_view(now, fetched=None, live_from=state["live_from"]),
        run=lambda: calls.append(1) or Report(),
    )
    held = drive(scheduler, clock, 3)
    assert [(o.reason, o.result) for o in held] == [("empty_store", "skipped")] * 3
    assert calls == []
    assert scheduler.attempted == set()

    # a hold neither marks an attempt nor stamps the throttle: the six-hour default does not delay this run
    state["live_from"] = "2026-11"
    clock.advance(minutes=15)
    lifted = asyncio.run(scheduler.tick())
    assert (lifted.reason, lifted.result) == ("refetch", "ran:ok")
    assert len(calls) == 1


def test_the_hold_is_announced_once_in_one_line_and_again_after_it_lifted_and_returned(caplog):
    clock = FakeClock(MONDAY)
    state = {"live_from": None}
    scheduler = fake_scheduler(
        clock,
        view=lambda now: make_view(now, fetched=None, live_from=state["live_from"]),
        run=lambda: Report(),
    )

    def lines():
        return [r.getMessage() for r in caplog.records if r.name == "gli.scheduler" and r.levelname == "WARNING"]

    with caplog.at_level("WARNING", logger="gli.scheduler"):
        drive(scheduler, clock, 3)
        first = lines()
        assert len(first) == 1
        line = first[0]
        assert "\n" not in line and len(line) < 300
        assert "no run, no print and no live_from_period" in line
        assert "gli backfill --policy us_pit" in line and "gli run" in line

        state["live_from"] = "2026-11"  # lifted: this tick runs
        clock.advance(minutes=15)
        assert asyncio.run(scheduler.tick()).result == "ran:ok"
        state["live_from"] = None  # the store returns to the held state
        clock.advance(minutes=15)
        drive(scheduler, clock, 2)
    assert lines() == [line, line]


def test_a_real_empty_store_is_held_and_left_byte_for_byte_alone(tmp_path, repo_root):
    db = tmp_path / "gli.db"
    open_writer(db).close()  # what `gli serve` does at start-up
    before = file_digest(db)
    calls = []
    settings = load_settings({}, db=db, methodology=repo_root / METHODOLOGY)
    scheduler = Scheduler(
        settings=settings,
        ctx=context(FakeClock(MONDAY)),
        tick_seconds=900,
        run=lambda: calls.append(1) or Report(),
    )
    assert asyncio.run(scheduler.tick()) == TickOutcome(MONDAY, "empty_store", "skipped")
    assert calls == []
    assert file_digest(db) == before
    assert run_rows(db) == 0


@pytest.fixture(scope="module")
def backfilled(tmp_path_factory, repo_root):
    """The runbook order: a store made by `gli backfill` alone, before the service starts."""
    return copy_store(backfill_store(tmp_path_factory, repo_root), tmp_path_factory.mktemp("svc-backfilled") / "gli.db")


def test_a_store_after_a_backfill_alone_is_not_held(backfilled, repo_root):
    calls = []
    settings = load_settings({}, db=backfilled, methodology=repo_root / METHODOLOGY)
    scheduler = Scheduler(
        settings=settings,
        ctx=context(FakeClock(MONDAY)),
        tick_seconds=900,
        run=lambda: calls.append(1) or Report(),
    )
    outcome = asyncio.run(scheduler.tick())
    assert outcome.reason != "empty_store"
    assert outcome.result == "ran:ok"
    assert len(calls) == 1


# -- overlap, Busy, host cron -------------------------------------------------------------------


def test_ticks_never_overlap():
    clock = FakeClock(MONDAY)
    started, release = threading.Event(), threading.Event()
    calls = []

    def run():
        calls.append(1)
        started.set()
        assert release.wait(30)
        return Report()

    scheduler = fake_scheduler(clock, view=fixed_view([NOWCAST_1214]), run=run)

    async def go():
        async def releaser():
            await asyncio.to_thread(started.wait, 30)
            release.set()

        first, second, _ = await asyncio.gather(scheduler.tick(), scheduler.tick(), releaser())
        return first, second

    first, second = asyncio.run(go())
    assert (first.result, second.result) == ("ran:ok", "overlap")
    assert len(calls) == 1
    assert scheduler.busy is False


def test_a_run_refused_with_busy_is_recorded_and_changes_nothing(world, tmp_path, repo_root):
    clock = FakeClock(MONDAY)
    notified, faults = [], []
    db, scheduler = real_scheduler(
        world, tmp_path, repo_root, clock, notify=notified.append, notify_fault=faults.append
    )
    rows = run_rows(db)
    digest = file_digest(db)
    with single_run_lock(db):
        outcome = asyncio.run(scheduler.tick())
    assert outcome.result == "busy"
    assert notified == [] and faults == []
    assert run_rows(db) == rows
    assert file_digest(db) == digest
    assert scheduler.attempted == set()  # not attempted, so the next tick tries again
    clock.advance(minutes=15)
    assert asyncio.run(scheduler.tick()).result == "ran:ok"
    assert len(notified) == 1
    assert run_rows(db) == rows + 1


def test_gli_run_beside_a_scheduler_run_exits_four(world, tmp_path, repo_root):
    clock = FakeClock(MONDAY)
    db = world_copy(world, tmp_path / "gli.db")
    held, release = threading.Event(), threading.Event()

    def run():
        with single_run_lock(db):  # what run_once does for the length of a run
            held.set()
            assert release.wait(30)
        return Report()

    scheduler = fake_scheduler(clock, view=fixed_view([NOWCAST_1214]), run=run)

    async def go():
        task = asyncio.create_task(scheduler.tick())
        await asyncio.to_thread(held.wait, 30)
        try:
            return cli_call(["run", "--no-fetch"], db, repo_root, clock=clock)
        finally:
            release.set()
            await task

    code, out, err = asyncio.run(go())
    assert code == 4
    assert out == ""
    assert "another run holds the lock" in err
    assert scheduler.history[-1].result == "ran:ok"


# -- faults and hooks ---------------------------------------------------------------------------


def test_a_run_fault_is_recorded_by_type_reported_and_the_next_tick_still_runs(caplog, sentinel_key):
    clock = FakeClock(MONDAY)
    faults, notified, calls = [], [], []

    def run():
        calls.append(1)
        if len(calls) == 1:
            raise RuntimeError(f"upstream said https://example.invalid/x?api_key={sentinel_key}")
        return Report()

    scheduler = fake_scheduler(
        clock,
        view=fixed_view([NOWCAST_1214]),
        run=run,
        notify=notified.append,
        notify_fault=faults.append,
    )
    with caplog.at_level("DEBUG", logger="gli.scheduler"):
        first = asyncio.run(scheduler.tick())
        clock.advance(minutes=15)
        second = asyncio.run(scheduler.tick())
    assert first.result == "fault:RuntimeError"
    assert faults == ["RuntimeError"]
    assert second.result == "ran:ok"
    assert len(notified) == 1
    assert sentinel_key not in caplog.text
    assert sentinel_key not in repr(scheduler.history)
    assert scheduler.busy is False


def test_a_failing_status_read_is_a_fault_not_a_crash():
    clock = FakeClock(MONDAY)
    faults = []

    def view(now):
        raise OSError("disk went away")

    scheduler = fake_scheduler(clock, view=view, run=lambda: Report(), notify_fault=faults.append)
    outcome = asyncio.run(scheduler.tick())
    assert outcome.result == "fault:OSError"
    assert faults == ["OSError"]
    assert scheduler.busy is False


def test_a_failing_notice_hook_never_stops_the_scheduler():
    clock = FakeClock(MONDAY)

    def notify(report):
        raise ValueError("webhook down")

    scheduler = fake_scheduler(
        clock,
        view=fixed_view([NOWCAST_1214]),
        run=lambda: Report(status="partial"),
        notify=notify,
    )
    outcome = asyncio.run(scheduler.tick())
    assert outcome.result == "ran:partial"
    assert NOWCAST_1214 in scheduler.attempted


# -- the loop and a graceful stop ---------------------------------------------------------------


def idle_scheduler(clock, **overrides):
    return fake_scheduler(clock, view=fixed_view(), run=lambda: Report(), **overrides)


def test_the_loop_makes_a_catch_up_tick_and_timed_ticks_until_the_wait_reports_a_stop():
    clock = FakeClock(MONDAY)
    waits = []

    async def wait(seconds):
        waits.append(seconds)
        return len(waits) == 3

    scheduler = idle_scheduler(clock, wait=wait)
    asyncio.run(scheduler.loop())
    assert waits == [900, 900, 900]
    assert len(scheduler.history) == 3  # one catch-up tick and two timed ticks


def test_stop_before_the_loop_still_allows_the_catch_up_tick():
    clock = FakeClock(MONDAY)

    async def wait(seconds):
        raise AssertionError("the loop waited after a stop")

    scheduler = idle_scheduler(clock, wait=wait)
    scheduler.stop()
    asyncio.run(scheduler.loop())
    assert len(scheduler.history) == 1


def test_stop_ends_a_loop_that_is_waiting_on_the_real_event():
    clock = FakeClock(MONDAY)
    scheduler = idle_scheduler(clock, tick_seconds=3600)  # the default wait is a real event wait

    async def go():
        task = asyncio.create_task(scheduler.loop())
        while not scheduler.history:
            await asyncio.sleep(0)
        scheduler.stop()
        await asyncio.wait_for(task, 10)

    asyncio.run(go())
    assert len(scheduler.history) == 1


def test_a_disabled_scheduler_does_not_tick():
    clock = FakeClock(MONDAY)
    scheduler = idle_scheduler(clock)
    scheduler.enabled = False
    asyncio.run(scheduler.loop())
    assert scheduler.history == []


def test_tick_outcomes_carry_the_time_reason_and_result():
    clock = FakeClock(MONDAY)
    scheduler = idle_scheduler(clock)
    outcome = asyncio.run(scheduler.tick())
    assert isinstance(outcome, TickOutcome)
    assert outcome == TickOutcome(MONDAY, "idle", "skipped")
