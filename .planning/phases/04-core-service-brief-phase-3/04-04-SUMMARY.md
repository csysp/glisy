---
phase: 04-core-service-brief-phase-3
plan: 04
subsystem: store
tags: [service, store, sqlite, wal, append-only, snapshot, d-01, d-02]
status: complete

requires:
  - phase: 04-core-service-brief-phase-3
    provides: "04-01 installable gli package, tests/service offline infrastructure"
provides:
  - append-only WAL SQLite vintage store (schema, connection discipline, writer, reader, integrity)
  - one snapshot query (strict, latest, us_pit) for compute, verify and replay
  - integrity checks that do not trust triggers (schema, payload hash, methodology hash)
affects: [04-05 onward store consumers, runner, planner, backfill, verify, Phase 5 image floor check]

actuals:
  tokens: 19800   # chars/4 over the 8 files created (79,256 characters)
  tasks: 3
  commits: 3
plan_head_before: a8a9e06514c78541d9ed0741b074e88526d0e549
plan_head_after: 4d086fa296480e3bc83ce3a7795351fb585cf05a

tech-stack:
  added: []
  patterns:
    - "three guard triggers per history table (no_update, no_delete, BEFORE INSERT no_replace) plus recursive_triggers ON; writer pre-checks existence and never emits a conflict clause"
    - "integrity compares live sqlite_master with a schema built in memory from the same DDL"
    - "write functions join the caller's transaction or open BEGIN IMMEDIATE themselves"

key-files:
  created:
    - src/gli/store/__init__.py
    - src/gli/store/schema.py
    - src/gli/store/db.py
    - src/gli/store/writer.py
    - src/gli/store/reader.py
    - src/gli/store/integrity.py
    - tests/service/test_svc_store_append_only.py
    - tests/service/test_svc_store_snapshot.py
  modified: []

key-decisions:
  - "The BEFORE INSERT guard checks every key group of a table (print: print_id and the unique idempotency key) so a replacing insert under a new print_id with an existing key is also refused"
  - "run gets run_no_replace in addition to the planned run_no_delete and run_finish_once; run_finish_once also refuses a change of run_id, trigger, started_at or code_version"
  - "insert_observations applies the new_observation_rows filter itself (idempotent), so a caller that forgets the filter cannot store a duplicate, first-seen blank or shadowed fallback row"
  - "First revision number is 1; next_revision returns max + 1 for (kind, ref_period, origin)"
  - "methodology_problems(conn, file_bytes, version=None): a file is compared with the stored body of the named version, or must equal some stored body when no version is given"

requirements-completed: [RS-1]

duration: 40min
completed: 2026-11-24
---

# Phase 04 Plan 04: Append-only vintage store Summary

Append-only WAL SQLite store with guard triggers that close the replacing-insert hole, a single snapshot query with three vintage policies, and integrity checks that detect dropped or altered triggers, tables, payloads and methodology bodies.

## What was built

- `src/gli/store/schema.py`: `SCHEMA_VERSION = 1`, `APPEND_ONLY`, `DDL` (STRICT tables `store_meta`, `methodology`, `raw_payload`, `run`, `run_connector`, `source_fetch`, `observation` with index `observation_lookup`, `print`, `print_series`; triggers `<table>_no_update`, `_no_delete`, `_no_replace`, plus `run_no_delete`, `run_no_replace`, `run_finish_once`). D-01: `CHECK (origin = 'live' OR kind = 'final')`, kinds nowcast, flash, preliminary, final. D-02: `obs_hwm`, `known_at_cutoff`, `vintage_policy` on the print and one `print_series` digest row per consumed series.
- `src/gli/store/db.py`: `open_writer` (WAL asserted, foreign_keys ON, busy_timeout 5000, recursive_triggers ON, synchronous FULL, mode 0600 at creation, `MIN_SQLITE = (3, 51, 3)` asserted before the file is touched unless `allow_below_floor`), `open_reader` (`file:...?mode=ro` plus `query_only`, refuses a missing file), `migrate` (single transaction, refuses a newer or unmigratable version), `transaction` (BEGIN IMMEDIATE / COMMIT / ROLLBACK).
- `src/gli/store/writer.py`: every write function from the plan, parameterised SQL only, no conflict clause in the source (statically scanned by a test).
- `src/gli/store/reader.py`: `snapshot` (ROW_NUMBER over known_at DESC, obs_id DESC, bounded by hwm and asof_date; strict adds the cutoff; us_pit applies pit rows and cutoff only to the named series; NULL winners dropped), `max_obs_id`, `recent_values`, `get_meta`, `prints`, `print_row`, `print_series_rows`, `last_fetch`.
- `src/gli/store/integrity.py`: `expected_schema`, `schema_problems`, `payload_problems`, `methodology_problems`.

## Evidence (everything below was run in this worktree, SQLite 3.53.1, Python 3.13.18)

Final scoped run: `uv run --group research pytest tests/service/test_svc_store_snapshot.py tests/service/test_svc_store_append_only.py -q` gave `90 passed in 1.72s` (the plan asks for at least 40).

Append-only holes, each proven closed on all eight history tables (parametrized over `APPEND_ONLY`) with the stored rows asserted unchanged afterwards: UPDATE, DELETE, `INSERT OR REPLACE`, `REPLACE INTO`, `INSERT OR IGNORE` of the same key and a plain duplicate INSERT all raise (message `<table> is append-only`). DROP is not preventable, so it is detected: `schema_problems` named a dropped trigger (`print_no_update`), a dropped table (`print_series`), a dropped index, an extra trigger, a weakened trigger (changed definition) and a user_version drift; `payload_problems` named a replaced blob and a non-zlib blob; `methodology_problems` named a tampered body and a file that differs from the stored body.

Holes shown, not assumed:
- A bare table with only UPDATE and DELETE triggers was overwritten by a replacing insert (test `test_update_and_delete_triggers_alone_do_not_stop_a_replacing_insert`).
- With the BEFORE INSERT guard dropped and `recursive_triggers` OFF, the replacing insert on `store_meta` succeeded; with the guard dropped and `recursive_triggers` ON it was refused by the delete guard (the second layer).
- Dropping a guard through a raw connection and rewriting a print score succeeded, and `schema_problems` then named the missing trigger.

Fail-first (honest limits): Task 2 was red first for real (the first run failed at collection, `ImportError: cannot import name 'integrity'`). The trigger and writer behaviours could not be red-first because the plan puts the schema, writer and reader in Task 1 (tracer), so those tests passed on first run. To show the tests have teeth I ran mutants from a scratch copy outside the repo (never committed): removing the `_no_replace` triggers and turning `recursive_triggers` OFF failed 26 of the append-only tests (all 24 REPLACE, REPLACE INTO and IGNORE parametrized cases plus two more); removing the fallback-shadow rule, the first-seen-NULL rule, the provenance upgrade and the strict cutoff failed 4 snapshot tests.

Other checks: file mode 0600 asserted; `journal_mode` reads `wal`; a writer with `sqlite_version_info` monkeypatched to (3, 46, 1) raises `SqliteTooOld` and creates no file, and opens with `allow_below_floor=True`; a reader refuses an INSERT; a floats test shows 0.006691868082201507, 0.1 + 0.2, 1/3, 1e-300 and 123456789.12345678 round-trip with equal repr; a 100k-row store (95,000 distinct dates, about 5 percent revisions) returned the full snapshot well under 2 s (the whole test including the 100k inserts took 0.83 s). Acceptance greps all at least 1; `scrub_check.py --tokens-only src/gli/store` gave `12 files scanned, 0 hits`; `research/phase2/tests/test_guards_phase3.py` and `research/phase0/tests/test_naming.py` still pass (31 passed). No forbidden dollar-index names anywhere in the new files.

## Deviations from Plan

### Auto-fixed / additions

**1. [Rule 2 - Missing critical functionality] run_no_replace trigger and wider run_finish_once**
- Found during: Task 1 design (a replacing insert on `run` with an existing run_id would delete the row without the delete guard unless recursive triggers are on).
- Fix: added `run_no_replace`; `run_finish_once` also refuses a change of any identity column. Tested.
- Files: `src/gli/store/schema.py`, `tests/service/test_svc_store_append_only.py`.

**2. [Rule 2 - Missing critical functionality] print guard covers print_id as well as the unique key**
- Issue: guarding only the unique idempotency key (RESEARCH Pattern 4) leaves a replacing insert with an existing print_id and a different key open.
- Fix: the guard trigger ORs every key group per table. Tested by a replacing insert under an existing print_id and by one under a new print_id with an existing key.

**3. [Rule 2] insert_observations re-applies the filter; write functions join or open a transaction**
- Reason: the "never store a duplicate or first-seen blank" truth should not depend on every caller remembering the filter, and the check-then-insert must be atomic under the writer lock. Behaviour for callers that pass pre-filtered rows is unchanged.

**4. Scoped verification instead of the plan's whole-suite command**
- The orchestrator instructed this wave not to run the whole suite or the unscoped scrub; I ran only the scoped commands above. `uv run --group research pytest -q -m "not slow"` and `scrub_check.py --tokens-only src/gli` (whole package) were NOT run by me and are left to the orchestrator after the merge.

**5. Explicit dev override is a parameter only**
- The research mentions a "documented dev override environment variable" (S17); the plan's action specifies the `allow_below_floor` argument, which I implemented. No environment variable was added.

## Auth gates

None.

## Known Stubs

None.

## Threat Flags

None beyond the plan's threat model. T-4-11 to T-4-15 are mitigated as described and tested; the version floor for the image (3.51.3) remains a Phase 5 check, and this container has 3.53.1.

## Unverified

- Behaviour on SQLite versions between 3.37 and 3.51.2 (the store uses no feature newer than 3.37 by design, but only 3.53.1 was run).
- Concurrent writer plus reader behaviour under load; only a sequential reader after a writer was tested.
- Snapshot timing was measured on this container only.

## Commits

- b21fab9 feat(04-04): tracer for the append-only WAL vintage store
- c99332b feat(04-04): prove the store append-only and add integrity checks that do not trust triggers
- 4d086fa test(04-04): snapshot policies, idempotent observation rules, precedence and scale

## Self-Check: PASSED

Files found: all eight listed files exist; commits b21fab9, c99332b and 4d086fa are ancestors of HEAD (checked below).
