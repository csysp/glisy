---
phase: 04-core-service-brief-phase-3
plan: 08
subsystem: service-scheduling
tags: [service, calendar, planner, catch-up, lock, print-kinds, d-10, d-16, d-23, d-27, d-31]
status: complete

requires:
  - phase: 04-core-service-brief-phase-3 (plan 04-02)
    provides: service test harness (tmp_data_dir, offline sockets)
  - phase: 04-core-service-brief-phase-3 (plan 04-04)
    provides: gli.core (modes.published_on, pseudo_real_time, pipeline.last_complete_month), hash-checked methodology loader
provides:
  - gli.core.calendar (first Monday, ISO week key, Monday 08:25 New York release, Preliminary date, backstops, backfill Final date)
  - gli.kinds (stored kinds, compute-kind mapping, print keys, backfill basis constant, confirmed_regime)
  - gli.planner (WorkItem, is_complete, due)
  - gli.lock (RunLock, Busy, EXIT_BUSY = 4)
affects: [04-15 runner, 04-09 and later plans that write prints or read regime]

plan_head_before: 8fc8d224bd12d67bb83e6c4f288b805ffa805419
plan_head_after: 82a0f0c7bb729bd1d0d92e5343cd98b2d18c3fc1
commits: 3
actuals:
  tasks: 3
  commits: 3

key-files:
  created:
    - src/gli/core/calendar.py
    - src/gli/kinds.py
    - src/gli/planner.py
    - src/gli/lock.py
    - tests/service/test_svc_calendar.py
    - tests/service/test_svc_planner.py
    - tests/service/test_svc_lock.py
  modified: []

key-decisions:
  - "Final backstop (A4) is the first Monday of M+3 as the plan says; with that value it coincides with the Preliminary(M+1) backstop, so a Final is never due by backstop alone in a normal flow. The branch is kept and tested with inputs cut; reason is 'backstop' when the date is reached, 'next_preliminary' otherwise."
  - "Final(M) counts Preliminary(M) and Preliminary(M+1) as present when stored or planned in the same call, so a catch-up returns both in one pass; output order is P(M), F(M), P(M+1), ..."
  - "Flash and the two backstops compare New York dates only (first Monday of the as-of month), as the plan text says; only the nowcast waits for 08:25."
  - "confirmed_regime takes official bands oldest first and returns the latest band only when the two latest agree."
  - "calendar.py does not import the stdlib calendar module (it is itself named calendar); last day and first Monday are computed with date arithmetic."

requirements-completed: [RS-2, RI-3]

coverage:
  - id: C1
    description: "Release dates, ISO week keys, Monday 08:25 New York across both DST changes, Preliminary date equal to the Phase 2 alignment rule for all 154 months 2013-12 to 2026-09, backstops and backfill Final date"
    requirement: RI-3
    verification:
      - kind: unit
        ref: "tests/service/test_svc_calendar.py#test_preliminary_date_equals_the_alignment_rule_for_every_print_month"
        status: pass
      - kind: unit
        ref: "tests/service/test_svc_calendar.py#test_nowcast_release_follows_both_dst_changes"
        status: pass
    human_judgment: false
  - id: C2
    description: "Planner is pure and level-triggered: idempotent by print key, ordered catch-up, one late nowcast, Flash window, nothing before first_ref"
    requirement: RS-2
    verification:
      - kind: unit
        ref: "tests/service/test_svc_planner.py#test_ten_weeks_without_runs_are_caught_up_in_order_and_idempotently"
        status: pass
      - kind: unit
        ref: "tests/service/test_svc_planner.py#test_a_weekly_runner_stores_each_print_once_and_the_planner_stays_idempotent"
        status: pass
    human_judgment: false
  - id: C3
    description: "is_complete agrees with pipeline.last_complete_month on the real inputs truncated at 14 dates between 2015 and 2026"
    requirement: RS-2
    verification:
      - kind: unit
        ref: "tests/service/test_svc_planner.py#test_is_complete_agrees_with_last_complete_month_when_the_inputs_are_truncated"
        status: pass
    human_judgment: false
  - id: C4
    description: "RunLock refuses a second descriptor and a child process (exit 4), and is free after release or after the holder is killed with SIGKILL"
    requirement: RS-2
    verification:
      - kind: unit
        ref: "tests/service/test_svc_lock.py#test_a_holder_killed_with_sigkill_leaves_the_lock_free"
        status: pass
      - kind: unit
        ref: "tests/service/test_svc_lock.py#test_a_child_process_gets_busy_while_the_lock_is_held_and_runs_once_it_is_released"
        status: pass
    human_judgment: false
---

# Phase 4 Plan 08: Calendar, planner and run lock Summary

Release-date calendar, one vocabulary for print kinds and keys, a pure level-triggered planner with the completeness predicate and catch-up rules, and an flock-based single-run lock.

## Accomplishments

- `gli.core.calendar`: `preliminary_date` equals `research/phase2/alignment.preliminary_date` for every month 2013-12 to 2026-09 and is the 27th of M+1 for the 153 history prints (K74); `nowcast_release` is 13:25Z in winter and 12:25Z in summer and follows both 2026 DST changes.
- `gli.kinds`: four stored kinds, mapping to the three compute kinds (checked equal to `modes.KINDS`), print keys `nowcast:<week>`, `flash:<M>`, `preliminary:<M>:0`, `final:<M>:0`, backfill basis text and code (`us_pit+others_first_fetch`), `confirmed_regime` derived on read.
- `gli.planner`: `is_complete` lifts the per-month predicate of `last_complete_month` (agreement checked month by month around the boundary at 14 dates, and for every month from inputs_start to the boundary at one date). `due` returns, in order, Preliminary and Final by ascending reference month, one Flash, one nowcast. A ten-week gap returns the missed Preliminary/Final items in order, one late nowcast with its true as-of date and no back-filled Mondays; a second call with the keys stored returns nothing; a simulated weekly runner from 2025-09 to 2026-03 stores each print once.
- `gli.lock`: `RunLock` on a 0600 file with `LOCK_EX | LOCK_NB`; a second descriptor and a child process (`python -I`) get Busy / exit 4; free after release and after SIGKILL of the holder; the descriptor is not inherited by children.

## Verification (last lines)

- `uv run --group research pytest tests/service/test_svc_calendar.py tests/service/test_svc_planner.py -q`: 72 passed (run together with the calendar tests; planner file alone 43 passed)
- `uv run --group research pytest tests/service/test_svc_lock.py -q`: 10 passed
- `uv run --group research pytest tests/service -q`: 190 passed in 30.03s
- `uv run mypy`: Success: no issues found in 22 source files
- `uv run ruff check src tests/service`: All checks passed!
- Acceptance greps: `America/New_York` in calendar.py 1; `us_pit+others_first_fetch` in kinds.py 1; `alignment` in test_svc_calendar.py 4; clock/alignment pattern in calendar.py and planner.py 0 each; `def is_complete` 1; `final_backstop` in planner.py 1; `last_complete_month` in test_svc_planner.py 6; lock greps 2 and 1.
- Plan-level `uv run --group research pytest -q -m "not slow"` was started but the process was killed (exit 137) when the container restarted; it was not re-run, so the whole-tree fast suite is NOT reported as passed by this plan. The service tree (190 tests) was re-run after the restart.

## Deviations from Plan

**1. [Test expectation corrected, no code deviation] Degraded golden date does not yield a Preliminary**
- **Found during:** Task 2
- **Issue:** the behaviour list says that on the degraded case's as-of date (2025-11-20) the planner includes the Preliminary for 2025-10. Measured with `pipeline.last_complete_month` on the real inputs filtered at that date: the last complete month is 2025-09, because US and euro area M2 for October arrive on the 27th. Under the plan's own rule (complete, or backstop on the first Monday of M+2) the Preliminary is not due then; the Flash is.
- **Fix:** the test `test_the_degraded_golden_date_is_before_the_month_is_complete_so_the_flash_is_still_the_only_print` asserts the measured behaviour; a separate test plans the Preliminary at its backstop (2025-12-01) with US and euro area M2 cut, checks `reason == "backstop"` and that `compute_print` on that item gives `degraded` true with both inputs carried. The Preliminary is due by completeness on 2025-11-28 with full data (also tested).
- **Files modified:** tests/service/test_svc_planner.py
- **Commit:** eec9c3e

**Total deviations:** 1 (a plan expectation contradicted by measurement). **Impact:** none on code; the committed degraded print is the official computation at that date, reproduced by the 04-04 golden tests.

Note for 04-17 (DECISIONS): A4 (Final backstop = first Monday of M+3) is implemented as written; it equals the Preliminary(M+1) backstop. The `first_ref` rule is implemented as "nothing before first_ref, including the nowcast month"; the runner (04-15) supplies it.

## Auth gates

None.

## Known Stubs

None.

## Threat Flags

None. The lock file holds only a pid and start time, mode 0600 (T-4-23); concurrent writers are refused by flock (T-4-21); duplicates are prevented by keys (T-4-22).

## Self-Check: PASSED

Files created exist (calendar.py, kinds.py, planner.py, lock.py and the three test files); commits 3e98c29, eec9c3e, 82a0f0c are on the branch.
