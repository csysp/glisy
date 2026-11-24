---
phase: 04-core-service-brief-phase-3
plan: 13
subsystem: service
tags: [service, planner, runner, gli-run, idempotency, catch-up, lock, failure-isolation, d-04, d-08]
status: complete

requires:
  - phase: 04-core-service-brief-phase-3
    provides: "04-05 lock, polite client and settings; 04-06 connector contract and catalog; 04-07..04-10 connectors and fallbacks; 04-11 ingest, prints, disclaimer"
provides:
  - "gli.planner: ET, asof_date, first_monday, monday_0825, add_months, DueItem, PlannerState, initial_live_from, due (pure, level-triggered)"
  - "gli.runner: RunReport and its parts, run_once, run_arguments, run_main (verb gli run [--force] [--no-fetch] [--json])"
  - "tests/service/test_svc_planner.py (22 tests) and tests/service/test_svc_run_idempotent.py (17 tests)"
affects: [04-14 override and canary, 04-15 verify and readops (status uses planner.due), Phase 5 scheduler (calls run_once)]

actuals:
  tokens: 16100
  tasks: 3
  commits: 5
plan_head_before: 1b9daaa31634dd204be9d8c3db80984cfa22ee82
plan_head_after: c2b9d3c0a2cf4652f3d38de7319c338b5cbb387d

tech-stack:
  added: []
  patterns:
    - "one pure planner function of (clock, live_from marker, stored live prints, completeness predicate); the runner re-evaluates it until a pass stores nothing new"
    - "per-connector error boundary: any exception becomes a failure code fault:<ExceptionType>, never a message"
    - "fallback connectors are wrapped so they report only the series they were asked for"

key-files:
  created:
    - src/gli/planner.py
    - src/gli/runner.py
    - tests/service/test_svc_planner.py
    - tests/service/test_svc_run_idempotent.py
  modified:
    - src/gli/connectors/fred.py

key-decisions:
  - "Live prints are stored with origin live, policy strict, revision 0, known_at cutoff = the run instant, and the planner reason (plus late for a flash a week or more after its Monday) in result_json"
  - "The run instant (one clock read) is the FetchContext time, the ingest time and the strict cutoff, so rows fetched in the run are always visible to the run's own snapshot"
  - "A series needs its named fallbacks when its primary connector failed or was skipped for no key, at connector granularity; a skipped-recent connector triggers none"
  - "The refetch interval counts any recorded fetch of the connector (a failed one too); --force or GLI_MIN_REFETCH_HOURS=0 retries sooner"
  - "Status: ok, partial (some connector failed or quarantined) or failed (every attempted primary failed); exit 0, 2, 1; Busy exits 4; a print that cannot be computed is reported in prints_failed and does not change the status"

patterns-established:
  - "The report holds codes and redacted text only: tests plant a sentinel key in a connector exception and in the environment and find it nowhere in stdout, stderr or any stored column"
  - "Catch-up tests run gli run --no-fetch at later fake clocks over a copy of the store left by the tracer run"

requirements-completed: [RS-2, RD-2, RI-3, RI-4]

coverage:
  - id: D1
    description: "Pure level-triggered planner: nowcast weekly, flash, preliminary with backstop, final, live_from guard, Eastern as-of date, both daylight-saving changes, catch-up"
    requirement: "RS-2"
    verification:
      - kind: unit
        ref: "tests/service/test_svc_planner.py (22 passed)"
        status: pass
    human_judgment: false
  - id: D2
    description: "gli run over recorded fixtures stores the due flash and nowcast; a second run adds no observation, raw payload, print or print_series row"
    requirement: "RS-2"
    verification:
      - kind: integration
        ref: "tests/service/test_svc_run_idempotent.py::test_a_second_identical_run_exits_zero_and_adds_no_stored_data"
        status: pass
    human_judgment: false
  - id: D3
    description: "A failing source never stops the others; named fallbacks are fetched for failed or keyless primaries; fallback rows never replace a primary value"
    requirement: "RD-2"
    verification:
      - kind: integration
        ref: "tests/service/test_svc_run_idempotent.py (ecb 500, no key, fallback never replaces)"
        status: pass
    human_judgment: false
  - id: D4
    description: "6 h refetch interval, single-run lock exit 4 with the file unchanged, no exception text or key in any output"
    requirement: "RS-2"
    verification:
      - kind: integration
        ref: "tests/service/test_svc_run_idempotent.py (refetch interval, held lock, fault, json report)"
        status: pass
    human_judgment: false
  - id: D5
    description: "Catch-up after missed runs: backstop preliminary at the true run date, one nowcast, no invented past flash or nowcast, unreachable prints reported"
    requirement: "RI-3, RI-4"
    verification:
      - kind: integration
        ref: "tests/service/test_svc_run_idempotent.py (catch-up tests at 2026-12-08 and 2027-01-19)"
        status: pass
    human_judgment: false

duration: about 45min (not timed at start)
completed: 2026-11-24
---

# Phase 4 Plan 13: Planner and gli run Summary

**A pure level-triggered planner and `gli run` (lock, per-connector failure isolation, named fallbacks, live_from marker, up to four planner passes over one strict snapshot, exit codes 0/2/4/1), proven offline over recorded fixtures: a second run adds nothing, a failing ECB gives exit 2 with the other sources intact, and catch-up after missed runs stores or reports every due print and invents none.**

## Accomplishments

- `planner.due(now, state, is_complete)` implements the status table exactly: nowcast once per Eastern week from Monday 08:25 ET (as-of date is the Eastern calendar date); flash for the month just ended from the first Monday of the next month while incomplete and neither a preliminary nor a flash is stored, marked late a week or more after that Monday; preliminary when complete or from the first Monday of M+2 (backstop); final once the next month's preliminary is stored; nothing before `live_from`. Output order: preliminaries, finals, flash, nowcast.
- `runner.run_once` takes the lock, fetches the five primaries each in its own error boundary (recent connectors skipped, keyless FRED skipped), fetches fallbacks for failed or keyless primaries, writes `live_from_period` once, then runs the planner passes and stores each due print with origin live, strict policy, revision 0 and the planner reason.
- On the recorded data at a fake 2026-11-24T15:00Z the first run exits 0 with no fixture miss and stores flash 2026-10 (late, degraded, carried inputs) and nowcast 2026-11; the second run exits 0 and adds no row to observation, raw_payload, print or print_series while source_fetch, run and run_connector grow.
- Catch-up through the CLI (`--no-fetch`): at 2026-12-08 the due list is preliminary 2026-10 (backstop), flash 2026-11 and one nowcast; preliminary 2026-10 is stored degraded with `us_m2` and `ea_m2` carried; the flash and nowcast cannot be computed (the synthetic dollar index has too few days in November and December, because the recorded data end in mid-November) and are listed in `prints_failed`, not invented. At 2027-01-19 the due list is preliminary 2026-11 (backstop), flash 2026-12 and one nowcast, all reported as not computable, and no final is due.

## Verification (real runs)

- `uv run --group research pytest tests/service/test_svc_run_idempotent.py -q` after Task 1: `5 passed in 10.76s` (tracer only); after Task 3: 17 passed.
- `uv run --group research pytest tests/service/test_svc_planner.py -q`: `22 passed in 0.04s`.
- Plan verify 1, `pytest tests/service/test_svc_run_idempotent.py tests/service/test_svc_planner.py -q`: `39 passed in 34.07s` (the planner file alone has 22 passed, above the 10 required).
- Plan verify 2, `uv run --group research pytest -q -m "not slow"`: first run `1 failed, 2281 passed, 1 skipped, 18 deselected` (the failure was my own test typing the standing sentence a second time, deviation 2); after the fix `2282 passed, 1 skipped, 18 deselected in 241.94s`.
- `uv run --group research python -I research/phase0/scrub_check.py --tokens-only src/gli`: `scrub check: 85 files scanned, 0 hits`.
- `test_svc_guards.py` (six service guards): 29 passed. `test_svc_fred.py` and `test_svc_fallbacks.py` after the FRED change: 117 passed.
- `ruff check` on the four new files and `fred.py`: all checks passed.
- Mutation spot checks: moving the preliminary backstop from M+2 to M+1 fails 7 planner tests; making the refetch interval never apply fails the refetch test (both restored; note a stale `.pyc` can hide a restore of a same-size edit within one second, delete the cache entry when doing this).
- Acceptance greps: `def run_main` 1, `single_run_lock` 2, `America/New_York` 4, `def initial_live_from` 1, `2026-03-09` 1, `min_refetch_hours` 2, `fallback_requests` 2, `EXIT_BUSY` 2.
- NOT run: anything live, Python 3.14, the Alpine image, the slow marker, a real FRED key (the keyed v1 route is built and tested only through its sentinel-key redaction).

## TDD note

The planner and runner were written together with their tests, not red-first (the three tasks carry `tdd="true"` for the planner and run tests). The mutation checks above are the evidence that the tests have teeth. Said plainly rather than claimed as red-green.

## Deviations from Plan

**1. [Rule 3 - Blocking] The key-free fredgraph route stored the whole history, which the bands quarantine**
- **Found during:** Task 1 (tracer), first run exited 2.
- **Issue:** `fredgraph.csv` cannot be given a start date and returns M2 from 1959 and exchange rates from 1971; `parse_fredgraph` kept every row, and the static bands (computed from 2002-12 on) quarantined three payloads (M2NS, DEXJPUS, DEXSZUS), which also triggered the fallbacks.
- **Fix:** `parse_fredgraph` drops rows dated before `OBSERVATION_START` (2002-12-01), the same window the keyed routes request. The connector test already slices at that date, so it is unchanged.
- **Files modified:** `src/gli/connectors/fred.py` (outside this plan's list, from plan 04-07).
- **Verification:** `test_svc_fred.py` + `test_svc_fallbacks.py` 117 passed; tracer exits 0.
- **Commit:** d617e48.

**2. [Rule 1 - Bug] My test typed the standing sentence**
- **Found during:** whole fast suite (`research/phase2/tests/test_disclaimer.py::test_c_the_standing_sentence_is_in_exactly_one_tracked_source_file`).
- **Fix:** the test reads `disclaimer.STANDING_LINE`.
- **Commit:** c2b9d3c.

**Total deviations:** 2 auto-fixed (1 blocking, 1 bug). **Impact:** deviation 1 touches a connector from an earlier plan; behaviour for keyed routes is unchanged.

## Contract notes and gaps for later plans

- **Revision numbering:** this plan stores live prints at revision 0 (as the plan says, and plan 04-12 says for backfill), while `writer.next_revision` returns 1 for the first print. Nothing here calls `next_revision`; plan 04-16 should record the convention (first print 0, a later different inputs hash max + 1).
- **Report shape for later readers:** `RunReport` has an extra `due` list (every item the planner returned, across passes) beside the plan's fields; `prints_existing` is a list of {kind, ref_period}. The report is also stored in `run.report_json`.
- **Refetch interval reads `reader.last_fetch(conn, name)` by connector name:** any row counts, a failed or quarantined fetch too, and a FRED fallback fetch (the RRPONTSYD mirror) counts for `fred`. `--force` or `GLI_MIN_REFETCH_HOURS=0` retries sooner. Owner may prefer successful fetches only; one condition in `_recent`.
- **Fallback trigger is connector-level:** if ECB fails, DBnomics is requested for `ea_m2` even if ECB's balance-sheet payload was fine; harmless because a fallback row is never stored for a date that has a primary row, but it is one extra request.
- **Fallback fetches are not in `run_connector`** (they are in `source_fetch`, the report and `run.report_json`), so `gli status` per-primary status is not shadowed by a fallback of the same name.
- **NY Fed cap handled:** the client for a connector is built with `max_bytes` from the connector module's `MAX_BYTES` (NY Fed 10,000,000), which resolves the wave-3 note.
- **Private helpers used:** `base._is_fetch_failed`, `pipeline._completeness_index` (to compute the completeness index once per run), `writer`-level `set_meta_once`/`get_meta` for `live_from_period` (value is `YYYY-MM`; plan 04-12 writes the same key and an existing marker is never changed).
- **The recorded data end in mid-November 2026**, so every print for a later month through `--no-fetch` is reported as not computable; this is the expected, honest outcome, not a failure of the run (exit 0).
- **ledger file for the commit count** (`gsd-plan-head-before-04-13`) could not be written from the worktree (the shared `.git` path is outside it); `plan_head_before` is the dispatch base and `commits: 5` is `git rev-list --count` from it, excluding this SUMMARY commit.

## Known Stubs

None.

## Threat Flags

None beyond the plan's register: T-4-49 (lock around the whole run, exit 4, file bytes unchanged, tested), T-4-50 (live_from marker; planner tests including a 2014 start that would fire 100+ months), T-4-51 (per-connector boundary, `fault:<Type>` codes, partial and exit 2), T-4-52 (sentinel key in a connector exception and in the environment absent from stdout, stderr and every stored column), T-4-53 (6 h interval, 2 s pause from the client).

## Self-Check: PASSED

Files present: src/gli/planner.py, src/gli/runner.py, tests/service/test_svc_planner.py, tests/service/test_svc_run_idempotent.py, src/gli/connectors/fred.py (modified). Commits d617e48, fd31c15, fc84a68, 6758768, c2b9d3c are on the branch. STATE.md, ROADMAP.md, frozen paths and DECISIONS.md untouched; nothing pushed.
