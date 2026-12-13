"""In-process scheduler (D-08, RO-1): a small asyncio tick loop around the synchronous run.

Every ``tick_seconds`` (15 minutes by default) the loop reads the status of the store on a read-only
connection and decides, from the read side alone, whether a run is useful. A run is useful when the
planner owes a print this process has not yet attempted, or when a primary connector was last fetched
longer ago than the refetch interval. Otherwise the tick is idle and writes nothing, so a day of ticks
does not become 96 ``run`` rows.

The scheduler never takes a lock of its own. ``runner.run_once`` takes the single-run flock; a run
refused with ``Busy`` (host cron's ``gli run`` holds it) is recorded and left alone. The synchronous
read and run are executed with ``asyncio.to_thread`` so the event loop keeps serving HTTP. Time comes
from the injected context and the wait is an injected callable, so tests drive a fake clock and never
sleep.

Hot-loop guard: a due print that a run reported as not computable stays "due" in the status view. The
set of due items this process has already attempted is kept, and an item in it does not trigger
another run until the due set gains a new member or the refetch interval elapses.

First-store hold: a store that has never been populated (no ``live_from_period`` marker, no run row of
any trigger, no print), or no store file at all, is not populated by the scheduler. The first run of a
store is an operator choice (``gli backfill`` with a vintage policy, or ``gli run``), because a
scheduler run would store current rows for the US series and the ``us_pit`` backfill then refuses the
store (K171 finding 1, ``backfill._check_pit_order``). The hold ends as soon as any one of the three
signs exists. ``gli run`` and ``POST /v1/runs`` are not held. A held tick is recorded as skipped, marks
no attempt and stamps no run time, so the first tick after the hold lifts decides and runs at once.
"""

from __future__ import annotations

import asyncio
import contextlib
import datetime as dt
import logging
from collections.abc import Awaitable, Callable
from typing import TYPE_CHECKING, Any, NamedTuple

from gli import readops, runner
from gli.lock import Busy
from gli.store import open_reader

if TYPE_CHECKING:
    from gli.cli import Context
    from gli.config import Settings

LOG = logging.getLogger("gli.scheduler")

HISTORY_LIMIT = 500
STAMP = "%Y-%m-%dT%H:%M:%SZ"
UNKNOWN_CONNECTOR = "unknown"

# One fixed line per hold reason: no path, no key, no newline.
HOLD_TEXT: dict[str, str] = {
    "no_store": (
        "scheduler: there is no store file yet, so none is created and no current rows are stored; "
        "run `gli backfill --policy us_pit` first, or `gli run` once to start without a backfill"
    ),
    "empty_store": (
        "scheduler: the store has no run, no print and no live_from_period yet, so no current rows are stored; "
        "run `gli backfill --policy us_pit` first, or `gli run` once to start without a backfill"
    ),
}


class Decision(NamedTuple):
    run: bool
    reason: str  # due, refetch, no_store, empty_store or idle
    due: frozenset[tuple[str, str, str]]


class TickOutcome(NamedTuple):
    at: dt.datetime
    reason: str
    result: str  # skipped, ran:<status>, busy, fault:<ExceptionType> or overlap


def _fetched_at(text: Any) -> dt.datetime | None:
    if not isinstance(text, str):
        return None
    try:
        return dt.datetime.strptime(text, STAMP).replace(tzinfo=dt.UTC)
    except ValueError:
        return None


def _stale_connector(view: Any, *, now: dt.datetime, min_refetch_hours: float) -> bool:
    """True when some primary connector has no fetch time or a fetch older than the refetch interval."""
    newest: dict[str, dt.datetime | None] = {}
    for series in view.series:
        connector = series.primary_connector
        if connector == UNKNOWN_CONNECTOR:
            continue
        fetched = _fetched_at(series.last_fetch_at)
        best = newest.get(connector)
        if connector not in newest or (fetched is not None and (best is None or fetched > best)):
            newest[connector] = fetched
    limit = dt.timedelta(hours=min_refetch_hours)
    return any(fetched is None or (now - fetched) >= limit for fetched in newest.values())


def _never_populated(view: Any) -> bool:
    """True when the view shows no marker, no run row of any trigger and no print."""
    return view.live_from_period is None and view.last_run is None and not view.prints_by_origin


def decide(view: Any, *, now: dt.datetime, attempted: set | frozenset, min_refetch_hours: float) -> Decision:
    """Whether a run is useful now, from a ``readops.StatusView`` (or None when there is no store yet).

    No store (``no_store``) and a store nobody has populated (``empty_store``) hold: the first run is the
    operator's choice (see the module docstring). Any sign of use lifts the hold.
    """
    if view is None:
        return Decision(False, "no_store", frozenset())
    if _never_populated(view):
        return Decision(False, "empty_store", frozenset())
    due = frozenset((d.kind, d.ref_period, d.asof_date) for d in view.next_due)
    if any(item not in attempted for item in due):
        return Decision(True, "due", due)
    if min_refetch_hours > 0 and _stale_connector(view, now=now, min_refetch_hours=min_refetch_hours):
        return Decision(True, "refetch", due)
    return Decision(False, "idle", due)


class Scheduler:
    """Asyncio tick loop. ``tick`` is public so tests call it directly with a fake clock."""

    def __init__(
        self,
        *,
        settings: Settings,
        ctx: Context,
        tick_seconds: float,
        min_refetch_hours: float | None = None,
        run: Callable[[], Any] | None = None,
        read_status: Callable[[dt.datetime], Any] | None = None,
        notify: Callable[[Any], None] | None = None,
        notify_fault: Callable[[str], None] | None = None,
        wait: Callable[[float], Awaitable[bool]] | None = None,
    ):
        self._settings = settings
        self._ctx = ctx
        self._tick_seconds = float(tick_seconds)
        self._min_refetch_hours = settings.min_refetch_hours if min_refetch_hours is None else float(min_refetch_hours)
        self._run = run if run is not None else (lambda: runner.run_once(settings, ctx=ctx))
        self._read_status = read_status if read_status is not None else self._default_read_status
        self._notify = notify
        self._notify_fault = notify_fault
        self._wait = wait if wait is not None else self._wait_for_stop
        self._stop = asyncio.Event()
        self._last_run_at: dt.datetime | None = None
        self._announced: str | None = None
        self.enabled = True
        self.attempted: set[tuple[str, str, str]] = set()
        self.history: list[TickOutcome] = []
        self.busy = False

    # -- reading and waiting -----------------------------------------------------------------

    def _default_read_status(self, now: dt.datetime) -> Any:
        try:
            conn = open_reader(self._settings.db_path)
        except FileNotFoundError:
            return None
        try:
            params = readops._params_for(conn, self._settings.methodology_path)
            return readops.status(conn, params, now=now)
        finally:
            conn.close()

    async def _wait_for_stop(self, seconds: float) -> bool:
        with contextlib.suppress(TimeoutError):
            await asyncio.wait_for(self._stop.wait(), seconds)
        return self._stop.is_set()

    # -- one tick ----------------------------------------------------------------------------

    def _record(self, now: dt.datetime, reason: str, result: str) -> TickOutcome:
        outcome = TickOutcome(now, reason, result)
        self.history.append(outcome)
        if len(self.history) > HISTORY_LIMIT:
            del self.history[: len(self.history) - HISTORY_LIMIT]
        return outcome

    def _throttled(self, decision: Decision, now: dt.datetime) -> bool:
        """A refetch or first-store decision is held back while this process ran within the interval.

        The due rule has its own guard (the attempted set). This one covers a connector that never
        writes a fetch row (skipped without a key) and a store that stays missing after a fault.
        """
        if decision.reason == "due" or self._min_refetch_hours <= 0 or self._last_run_at is None:
            return False
        return (now - self._last_run_at) < dt.timedelta(hours=self._min_refetch_hours)

    def _announce(self, decision: Decision) -> None:
        """Log the hold line once per hold episode; any other decision ends the episode."""
        if decision.run or decision.reason not in HOLD_TEXT:
            self._announced = None
            return
        if self._announced != decision.reason:
            LOG.warning("%s", HOLD_TEXT[decision.reason])
            self._announced = decision.reason

    def _call_hook(self, hook: Callable[[Any], None] | None, value: Any) -> None:
        if hook is None:
            return
        try:
            hook(value)
        except Exception as exc:  # noqa: BLE001 - a notice hook must never stop the loop; named by type only
            LOG.warning("scheduler hook failed: %s", type(exc).__name__)

    async def _fault(self, now: dt.datetime, reason: str, exc: BaseException) -> TickOutcome:
        name = type(exc).__name__
        LOG.error("scheduler tick fault: %s", name)
        outcome = self._record(now, reason, f"fault:{name}")
        await asyncio.to_thread(self._call_hook, self._notify_fault, name)
        return outcome

    async def tick(self) -> TickOutcome:
        now = self._ctx.now()
        if self.busy:
            return self._record(now, "overlap", "overlap")
        self.busy = True
        try:
            try:
                view = await asyncio.to_thread(self._read_status, now)
            except Exception as exc:  # noqa: BLE001 - any read fault is recorded by type and the loop goes on
                return await self._fault(now, "read", exc)
            decision = decide(
                view, now=now, attempted=self.attempted, min_refetch_hours=self._min_refetch_hours
            )
            if decision.run and self._throttled(decision, now):
                decision = Decision(False, "idle", decision.due)
            self._announce(decision)
            if not decision.run:
                return self._record(now, decision.reason, "skipped")
            self._last_run_at = now
            try:
                report = await asyncio.to_thread(self._run)
            except Busy:
                return self._record(now, decision.reason, "busy")
            except Exception as exc:  # noqa: BLE001 - any run fault is recorded by type and the loop goes on
                return await self._fault(now, decision.reason, exc)
            self.attempted |= set(decision.due)
            outcome = self._record(now, decision.reason, f"ran:{getattr(report, 'status', 'ok')}")
            await asyncio.to_thread(self._call_hook, self._notify, report)
            return outcome
        finally:
            self.busy = False

    # -- the loop ----------------------------------------------------------------------------

    async def loop(self) -> None:
        """One catch-up tick, then a tick every ``tick_seconds`` until ``stop``."""
        if not self.enabled:
            return
        await self.tick()
        while not self._stop.is_set():
            if await self._wait(self._tick_seconds) or self._stop.is_set():
                break
            await self.tick()

    def stop(self) -> None:
        self._stop.set()
