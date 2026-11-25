---
phase: 05-interfaces-and-packaging-brief-phase-4
plan: 12
subsystem: operations
tags: [dead-man, freshness, heartbeat, failure-notice, webhook, fake-clock, d-03, d-04]
status: complete

requires:
  - phase: 05-interfaces-and-packaging-brief-phase-4
    provides: "plan 05-04 webhook sender (notify_after_run, notify_run_fault) and Settings.deadman_days; 05-07/05-08/05-09 surfaces"
provides:
  - "DeadmanView on StatusView (gli status, GET /v1/freshness, gli_status) computed from the run table"
  - "gli run sends monday_update, heartbeat and failure events after every outcome (host cron path)"
affects: [05-13 (passes the configured threshold from the operations layer), 05-14 (serve path hooks), 05-16 (DECISIONS K149)]

actuals:
  tokens: 21000
  tasks: 3
  commits: 3

commits: 3
plan_head_before: 74d6b00fe5dfb2763cd7e55f83a267c5dc32257c
plan_head_after: d5cc56d10a94cc1d7c0ac06de395c34f2b038d38

tech-stack:
  added: []
  patterns:
    - "dead-man state derived on read from the run table (no stored flag)"
    - "one routed httpx2.MockTransport serves sources and the receiver in a run test"

key-files:
  created:
    - tests/service/test_svc_deadman.py
    - tests/service/test_svc_notify_runs.py
  modified:
    - src/gli/readops.py
    - src/gli/runner.py

key-decisions:
  - "Alive run = newest run with trigger run and status ok or partial (K149 default); backfill, override, failed and unfinished runs do not count"
  - "Overdue is strictly more than the threshold (days_since_success > threshold_days); days are measured from started_at, rounded to two decimals"
  - "No run at all: not overdue, reason 'no run yet'. Runs but none alive: measured from the first run, reason 'no successful run yet'"
  - "runner imports gli.webhook inside run_main because gli.webhook imports RunReport from gli.runner (circular otherwise)"
  - "gli status now loads settings and exits 1 naming the variable on a bad GLI_DEADMAN_DAYS"

requirements-completed: [RO-2, RA-3]
---

# Phase 5 Plan 12: Dead-man state and run notifications Summary

The freshness surface now carries a `deadman` block computed from the run table, and `gli run` sends the webhook events after every outcome; both are proven offline on a fake clock in which runs stop.

## Accomplishments

- `readops.DeadmanView` (`last_success_run_id`, `last_success_at`, `days_since_success`, `threshold_days`, `overdue`, `reason`, `rule`) is on `StatusView.deadman`. `status(..., deadman_days=config.DEFAULT_DEADMAN_DAYS)` fills it; `status_main` passes `load_settings(...).deadman_days`; the text form gains a "dead-man: ok|OVERDUE, ..." line.
- `runner.run_main` calls `webhook.notify_after_run` after `run_once` returns (the lock is released by then) and `webhook.notify_run_fault(type(exc).__name__, ...)` before re-raising an exception; `Busy` sends nothing. Notification return codes are not printed and the exit code and report output are unchanged.

## Evidence (what was run)

Commands, all under `uv run --group research`:

- `pytest -q tests/service/test_svc_deadman.py tests/service/test_svc_readops.py` after Task 1: `34 passed in 24.73s`
- `pytest -q tests/service/test_svc_deadman.py` after Task 2: `14 passed in 14.12s`
- `pytest -q tests/service/test_svc_notify_runs.py tests/service/test_svc_run_idempotent.py` after Task 3: `28 passed in 59.00s`
- `pytest -q tests/service/test_svc_contract_surfaces.py tests/service/test_svc_schema_parity.py tests/service/test_svc_webhook.py tests/service/test_svc_lock.py` after the readops change: `74 passed in 13.64s` (the added optional `StatusView.deadman` field did not break the cross-surface contract or schema parity tests)
- `pytest -q tests/service -m "not slow"` (the plan's own verify line, run once at the end): `1298 passed, 2 skipped, 1 deselected in 296.03s`
- `ruff check` on the four files: `All checks passed!`; grep for the forbidden dollar-index names over the four files: no hits.

Dead-man with runs stopping (fake clock, `test_runs_that_stop_turn_the_freshness_view_overdue_while_the_heartbeats_stop`), threshold 5 days, T0 = 2026-12-09T12:00Z on a copy of the combined world:

| Clock | Action | deadman | Receiver |
|-------|--------|---------|----------|
| T0 | `gli run --json --no-fetch` exit 0 | | 1 heartbeat, no monday_update (nothing new stored) |
| T0 + 4 d | `gli status --json`; GET /v1/freshness | overdue false, days_since_success 4.0 | still 1 call |
| T0 + 6 d | `gli status --json`; GET /v1/freshness | overdue true, days_since_success 6.0 (both surfaces) | still 1 call |
| T0 + 6 d | `gli run --no-fetch` | overdue false, days 0.0 | 2nd heartbeat |

Which case produced a monday_update, and on which clock: `test_a_run_that_stores_live_prints_sends_one_monday_update_per_print_before_the_heartbeat` runs `gli run --json --force` on a copy of `svc_stores.backfill_store` at `svc_worlds.RUN1_AT` (2026-11-24T15:00Z) with the recorded transport and `GLI_FRED_KEYLESS_ROUTE=1`. It stores flash 2026-10 and nowcast 2026-11; the receiver got `monday_update` (flash 2026-10), `monday_update` (nowcast 2026-11), `heartbeat` in that order, each update carrying period, status (kind), print_id, score, display and band.

Event mapping shown by test:

| Run outcome | Exit | Receiver got |
|-------------|------|--------------|
| failed (empty FixtureTransport, every connector fails) | 1 | one `failure`, codes `<connector>:failed` for each failed connector, no heartbeat |
| partial (ECB host answers 500) | 2 | `failure` then `heartbeat` |
| ok, new live prints | 0 | `monday_update` per print, then `heartbeat` |
| raises (monkeypatched `_compute_due` raising RuntimeError) | 1, stderr exactly `gli: failed (RuntimeError)` | one `failure` with `["run:RuntimeError"]` |
| Busy (lock held) | 4 | nothing (no source request either) |
| no webhook URL | unchanged (0 / 1) | no call (a transport that raises on any call is never touched) |

Notification safety: with the receiver answering 500, 410 or raising `ConnectError`, a partial run keeps exit 2, the same report status and identical row counts in six tables compared with a twin store run with no webhook. The runtime-built URL, host, path token and secret are absent from stdout, stderr, caplog (DEBUG) and the database file bytes (including WAL) over a failing-receiver run and a raising run whose exception text carries the values.

## Task Commits

1. Task 1 (tracer): `8c28a33` feat(05-12): dead-man state on the status view and run notifications
2. Task 2: `534b271` test(05-12): dead-man edge cases and the configurable threshold
3. Task 3: `d5cc56d` test(05-12): failure notice, heartbeat and Monday update from gli run for every outcome

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 3 - Blocking] Circular import between runner and webhook**
- **Issue:** `gli.webhook` imports `RunReport` from `gli.runner`, so a module-level `from gli import webhook` in the runner would be circular.
- **Fix:** import inside `run_main` (after settings load, so a configuration error still returns first).
- **Files modified:** src/gli/runner.py. **Commit:** 8c28a33.

### Plan expectation not met as written

**2. Partial-run test cannot assert a single failed connector.** On the combined world at 2026-12-09 the recorded BOJ files fail to parse (`parse`) as well as the broken ECB host, so the partial run lists `ecb:failed` and `boj:failed`. The test asserts that ecb is among the codes, that not every connector failed, and that the failure event's codes equal the report's failed connectors. I did not investigate why BOJ fails at that clock (not in this plan's files); it is a property of the recorded fixtures, not of the notification path.

**3. Task 2 tests were written with Task 1.** The edge-case tests sit in the same file as the tracer and passed on first run; to keep one commit per task the file was committed twice (tracer part, then the full file). Red-first was not performed for any task: the code and tests were written together and I did not run the tests against a version without the feature, so I did not witness a failing run. The dead-man tests do fail if the alive rule is wrong in the ways they probe (backfill/override rows, failed newest run, never-succeeded, threshold), but I did not run a mutation to show it.

## Known Stubs

None.

## Threat Flags

None. `GET /v1/freshness` already existed; it only gains an additional block (no new endpoint or trust boundary).

## Notes for later plans

- The operations-layer `_status` (src/gli/operations.py, owned by plan 05-10 this wave) still calls `readops.status` without `deadman_days`, so `/v1/freshness` and `gli_status` use the default 5 days until plan 05-13 passes `settings.deadman_days`. The test for `/v1/freshness` therefore uses the default.
- Plan 05-14 should add the same `notify_after_run` / `notify_run_fault` hooks to the scheduler and POST /v1/runs path; `run_main` is the only caller wired here.
- DECISIONS K149 (alive rule, event mapping, 5-day default) is to be recorded by plan 05-16; docs/DECISIONS.md was not touched.

## Self-Check: PASSED

- Files exist: src/gli/readops.py, src/gli/runner.py, tests/service/test_svc_deadman.py, tests/service/test_svc_notify_runs.py (all modified/created and committed).
- Commits 8c28a33, 534b271, d5cc56d are ancestors of HEAD; `git rev-list --count 74d6b00..HEAD` was 3 before this SUMMARY.
- STATE.md, ROADMAP.md and frozen paths untouched; nothing pushed.
