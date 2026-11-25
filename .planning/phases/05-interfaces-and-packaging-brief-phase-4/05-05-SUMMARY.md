---
phase: 05-interfaces-and-packaging-brief-phase-4
plan: 05
subsystem: scheduler
tags: [scheduler, asyncio, planner, single-run-lock, fake-clock, d-08]

requires:
  - phase: 05-interfaces-and-packaging-brief-phase-4 (plan 05-01)
    provides: shared combined world store and svc_worlds/svc_surfaces test helpers
  - phase: 04-core-service-brief-phase-3
    provides: runner.run_once, readops.status, gli.lock.single_run_lock, planner
provides:
  - "src/gli/scheduler.py: Decision, decide, TickOutcome, Scheduler (tick, loop, stop, enabled, attempted, history, busy)"
  - "tests/service/test_svc_scheduler.py: 32-test fake-clock suite (with test_svc_lock)"
affects: [05-14 (serve wiring, webhook and dead-man hooks), 05-13 (healthz scheduler block)]

plan_head_before: e35d695928d1daefd5158c7bb0af0312914e7e68
plan_head_after: 3d4ee81
actuals:
  tokens: 7000
  tasks: 2
  commits: 2

tech-stack:
  added: []
  patterns:
    - "read-side decision before any write: status view on a read-only connection decides whether a run is useful"
    - "no second lock: run_once's flock is the only writer gate; Busy is a recorded outcome"
    - "injected now (ctx.now) and wait callable so tests never sleep"

key-files:
  created:
    - src/gli/scheduler.py
    - tests/service/test_svc_scheduler.py
  modified: []

key-decisions:
  - "Beside the attempted-set guard, refetch and no_store decisions are throttled to one run per min_refetch_hours per process, so a connector that never writes a fetch row (skipped, no key) or a store that stays missing cannot spin"
  - "A fault in the status read is a fault outcome like a run fault; notify_fault receives the exception type name only"
  - "A run fault does not add the due set to attempted, so a persistent fault retries each tick (visible, not silent); a tick-by-tick fault notice cadence is for plan 05-14's webhook to rate-limit if wanted"

requirements-completed: [RO-1]

duration: 35min
completed: 2026-11-25
status: complete
---

# Phase 5 Plan 05: Scheduler Summary

**An asyncio tick loop that decides from the read side whether a run is useful, runs the synchronous `run_once` in a worker thread, and defers to the single-run flock, with a hot-loop guard proven on a fake clock.**

## Performance

- **Tasks:** 2 (a tracer and one TDD task)
- **Files created:** 2 (`src/gli/scheduler.py`, `tests/service/test_svc_scheduler.py`)

## Accomplishments

- `decide(view, *, now, attempted, min_refetch_hours)` returns `due` for a planner-due item this process has not attempted, `refetch` when a primary connector's newest `last_fetch_at` is missing or older than the refetch interval, `no_store` when there is no store, else `idle`; with `min_refetch_hours <= 0` the refetch rule is off.
- `Scheduler.tick()` reads the status on a read-only connection and runs `run_once` with `asyncio.to_thread`; an idle tick records "skipped" and writes no `run` row. On the real combined world at Monday 2026-12-14T14:00Z a catch-up tick ran (`ran:ok`, one new run row) and the next tick 15 minutes later was skipped with no new row; the shared world file was unchanged.
- Hot-loop guard: ten ticks over a status view that keeps listing an uncomputable nowcast call run once; a new due member (next Monday 08:25 America/New_York) or the elapsed refetch interval runs again.
- Single-run lock: no second lock is taken. A held flock yields `busy` with no notice, no new run row, byte-identical store and an empty `attempted` (so the next tick retries); while a scheduler run holds the lock, `cli.main(["run", "--no-fetch"])` exits 4.
- Ticks never overlap (`overlap` outcome, one run call); run and read faults are recorded as `fault:<Type>` (log carries the type only; an api-key-shaped sentinel in the exception text never reaches the log or history) and handed to `notify_fault`; hook exceptions are swallowed; `loop()` does a catch-up tick then timed ticks, stops on an injected wait returning True or on `stop()` (including a real event wait) and does nothing when `enabled` is false.

## Task Commits

1. **Task 1: Tracer (catch-up tick on the real world store, idle tick adds no run row)** - `1f3b111` (feat)
2. **Task 2: Hot-loop guard, refetch rule, overlap, Busy, host cron, fault hook, graceful stop** - `3d4ee81` (feat)

## Verification (last lines)

- `uv run --group research pytest -q tests/service/test_svc_scheduler.py tests/service/test_svc_lock.py` -> `32 passed in 11.35s`
- `uv run --group research pytest -q tests/service -m "not slow"` -> `929 passed, 2 skipped, 1 deselected in 251.22s (0:04:11)`
- `uv run --group research python -I research/phase0/scrub_check.py --tokens-only src/gli` -> `scrub check: 100 files scanned, 0 hits`
- `ruff check src/gli/scheduler.py` -> `All checks passed!`
- Acceptance greps: `class Scheduler` 1, `to_thread` 5, `def decide` 1; tests: `overlap` 3, `single_run_lock` 3.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug prevention] Throttle for refetch and no_store decisions**
- **Found during:** Task 1 design, against the research hot-loop finding
- **Issue:** `decide` as specified fires "refetch" whenever a primary connector has no `last_fetch_at` or a stale one. A connector that never writes a fetch row (FRED skipped without a key) or a failed run that leaves the store missing would keep deciding "run" on every tick, the exact 96-run-rows-a-day failure the plan guards against; the attempted set only protects the "due" rule.
- **Fix:** `Scheduler.tick` turns a "refetch" or "no_store" decision into an idle skip when this process started a run less than `min_refetch_hours` ago (private `_throttled`, no new public name; `decide` itself keeps the specified signature and rules). Tested by `test_a_connector_that_never_records_a_fetch_runs_once_per_interval_not_per_tick` and `test_no_store_runs_once_and_is_then_held_back_for_the_interval`.
- **Files modified:** src/gli/scheduler.py, tests/service/test_svc_scheduler.py
- **Committed in:** 1f3b111 and 3d4ee81

**Total deviations:** 1 (a hardening within the plan's intent). **Impact:** none on the interface the plan fixes.

## Issues Encountered

- `ruff` BLE001 flagged the three deliberate broad catches; each carries a `noqa` with its reason, as `verify.py` does.

## Known limits

- A persistent run fault retries on every tick (each retry creates a failed run row and calls `notify_fault`); `due` items are added to `attempted` only after a run returns a report. Plan 05-14 owns the failure-notice hook and may rate-limit it.
- The first tick after boot reads the planner state (about 0.26 s) in a worker thread; shutdown waits for an in-flight `run_once` (a `to_thread` job cannot be cancelled), as the research notes.

## Known Stubs

None.

## Threat Flags

None. The module adds no network surface; threats T-5-15, T-5-16 and T-5-17 are mitigated as planned and covered by the tests above.

## Next Phase Readiness

- Plan 05-14 can wire `Scheduler(settings=..., ctx=..., tick_seconds=settings.tick_minutes*60, notify=..., notify_fault=...)` into `gli serve` and read `enabled`, `history` and `attempted` for the healthz block.

## Self-Check: PASSED

- FOUND: src/gli/scheduler.py, tests/service/test_svc_scheduler.py
- FOUND commits: 1f3b111, 3d4ee81 (ancestors of HEAD)

---
*Phase: 05-interfaces-and-packaging-brief-phase-4*
*Completed: 2026-11-25*
