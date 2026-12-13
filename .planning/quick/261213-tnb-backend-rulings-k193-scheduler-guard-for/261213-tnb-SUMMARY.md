---
phase: quick-261213-tnb
plan: 01
subsystem: scheduler, store connection guards, decision log
tags: [scheduler, k171, us_pit, mutation-tests, decisions]
requires: []
provides:
  - first-store hold in the scheduler (empty_store, no_store)
  - mutation-proof tests of open_reader guards and the 0600 file mode
  - K193 and K194 in docs/DECISIONS.md
affects: [src/gli/scheduler.py]
key-files:
  modified:
    - src/gli/scheduler.py
    - tests/service/test_svc_scheduler.py
    - tests/service/test_svc_alfred_backfill.py
    - docs/DECISIONS.md
  created:
    - tests/service/test_svc_store_reader_guards.py
status: complete
commits: 3
plan_head_before: 2882269f5267438db84adbb2c2c4dba272fb2711
plan_head_after: c1f70f1
actuals:
  tasks: 3
  commits: 3
---

# Phase quick-261213-tnb Plan 01: scheduler first-store hold and reader guard tests Summary

A scheduler tick on a store nobody has populated (no marker, no run row, no print) or on a missing store file now records `empty_store` or `no_store`, runs nothing, logs one WARNING line, and leaves the `us_pit` backfill possible; two new tests make the `open_reader` read-only guards and the 0600 file mode fail when removed.

## Commits

- bec55eb feat: the hold in `decide` and `tick`, the end-to-end tracer, forced test edits
- 729f821 test: eight hold tests, two store guard tests, scratch-copy mutation proof
- c1f70f1 docs: K193 and K194

## Evidence (as printed)

- Red run of the tracer on the unchanged scheduler: facts ('refetch', 'ran:ok', 1, 62157, False); backfill exit 1 with the "ALFRED vintages stored before" refusal naming nine series. Green after the change: 1 passed, 12 deselected.
- Scheduler plus alfred files 37 passed; five consumer files 104; scheduler plus reader files 34; twelve-file gate 267 passed; guards 217; research guards 55; decision selection 239 passed, 3365 deselected; ruff and mypy clean; scrub 137 files, 0 hits; 21 and 5 sha256 pins OK; `gli verify` hash 81d23c5f... unchanged.
- Mutations in a scratch copy: all eleven caught; three differed from the prediction by extra failures (listed in K194).

## Deviations from Plan

None in behaviour. Notes: the base HEAD was 2882269 (00704311 plus the plan file), so all gates were taken against 00704311; the mutation rows are labelled in words in K194 (the plan forbids resolution labels in the decision rows); the worktree has no virtual environment, so tests ran with the main checkout's interpreter and the repository's pytest path override (worktree `src` is first on the path).

## Known Stubs

None.

## Not run

Full not-slow suite and fixture-root scrub (left to the orchestrator), any `gli serve` process, host, live or keyed request, arm64, webhook. STATE.md and ROADMAP.md were not touched (quick task; orchestrator owns them).

## Self-Check: PASSED

Files exist (scheduler.py, the three test files, DECISIONS.md rows K193 and K194); commits bec55eb, 729f821, c1f70f1 are ancestors of HEAD.
