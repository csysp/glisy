---
phase: 04-core-service-brief-phase-3
plan: 11
subsystem: service
tags: [ingest, prints, quarantine, snapshot, modes, d-02, d-04, disclaimer]
status: complete

requires:
  - phase: 04-core-service-brief-phase-3
    provides: "04-03 formula port (compute_print availability switch, series digests), 04-04 append-only store and snapshot reader, 04-06 connector contract and catalog"
provides:
  - "gli.ingest: ingest_payload (one transaction, quarantine, change-only insert), record_failure, IngestOutcome"
  - "gli.prints: SnapshotSpec, PrintResult, compute, store, recompute, compare_results, load_params, spec_of, result_json, CORE_KIND, PIT_SERIES, SERVICE_KINDS"
  - "gli.disclaimer: STANDING_LINE, IN_FORCE, BACKFILL_NOTE, ORIGIN_TEXT, vintage_basis_text"
  - "tests/service/svc_seed.py: golden_real_frame, seed_observations, seed_methodology"
affects: [04-12 runner, 04-13 backfill, 04-14 override, 04-15 verify and replay]

actuals:
  tokens: 18455
  tasks: 3
  commits: 4
plan_head_before: 76031406609b6d2647570397ff322e026a943602
plan_head_after: 080a3100f168a66c98393ac0cbe77372da471275

tech-stack:
  added: []
  patterns:
    - "one ingest path for live, recorded and manual payloads; checks run before any insert inside one transaction"
    - "a print is a function of (methodology, obs_hwm, policy, as-of date, known_at cutoff); recompute rebuilds the snapshot from the stored link"

key-files:
  created:
    - src/gli/ingest.py
    - src/gli/prints.py
    - src/gli/disclaimer.py
    - tests/service/svc_seed.py
    - tests/service/test_svc_ingest.py
    - tests/service/test_svc_prints.py
    - tests/service/test_svc_modes_store.py
  modified: []

key-decisions:
  - "A payload with any plausibility problem is quarantined whole (payload and fetch row kept, parse_ok 0, code plausibility); an unknown series, role, vintage kind or timestamp shape also quarantines (fail closed)"
  - "Observation role history (BOJ definition_step months) is stored as primary with flag history, because the store CHECK has no history role; fallback role and connector flags pass through unchanged"
  - "A payload with no source key (pboc.source_key_for may return None) is quarantined with code source_key and stored under source_key unknown"
  - "The ratio-guard window is seeded with stored values dated before the payload's first date, so a full-history rewrite is not judged against today's levels"
  - "result_json carries the standing disclaimer line, fallback_sources, service_kind and the label; never inputs_canonical or NaN"

patterns-established:
  - "Quarantine keeps raw bytes and a fetch row; a fault (non-parse exception) rolls the whole transaction back"
  - "Tests pin the snapshot by the high-water mark taken after seeding, so later appended observations cannot disturb them"

requirements-completed: [RD-2, RI-3, RI-4, RS-1, RS-2]
---

# Phase 4 Plan 11: Ingest, Prints and Mode Cases Through the Store Summary

**One ingest path with quarantine and idempotence, one print path computed from a store snapshot with D-02 links, per-series digests and exact recompute, and the six golden mode cases reproduced through the store.**

## Accomplishments

- `ingest_payload` stores the raw bytes, parses, runs the unit label, band, ratio and unit-switch checks per series and inserts only changed rows, all in one transaction. Failures quarantine; faults roll back.
- `prints.compute` reads `reader.snapshot` and calls `compute_print(..., availability="snapshot")`; `store` writes the print with obs_hwm, known_at_cutoff, policy, as-of date, 16 or 22 digest rows (with n_rows, first and last obs, max_known_at, max_obs_id, source keys), and `recompute` rebuilds the same snapshot from the row.
- The golden 2025-09 final reproduces from the store within the manifest tolerance (bands, display, flags exact), and each of the six mode cases reproduces every key of its `expected` block plus the exact inputs hash and canonical text.

## Verification (real runs)

- Task 1: `tests/service/test_svc_ingest.py` 4 passed (tracer).
- Tasks 1 and 2: `test_svc_ingest.py` + `test_svc_prints.py` 26 passed (before the later hardening).
- Task 3: `test_svc_modes_store.py` 18 passed in 13.47 s.
- Final scoped run of the three plan files: `46 passed in 27.47s`. With `test_svc_guards.py` added: 75 passed.
- `research/phase2/tests/test_disclaimer.py` + `test_svc_guards.py`: 49 passed (the standing sentence is not typed under tests/).
- Scoped scrub (`--tokens-only`) over the 7 files: 7 files scanned, 0 hits.
- Mutation spot check: disabling the quarantine branch made two ingest tests fail (restored).
- NOT run, by instruction of this wave: the whole fast suite and the unscoped `src/gli` scrub (the orchestrator runs them after merging).

## TDD note

The tests were written together with the code, not red-first; the tracer and the two `tdd="true"` tasks were driven by the plan's behaviour lists. The mutation check above is the only evidence the tests have teeth. Said plainly rather than claimed as red-green.

## Deviations from Plan

### Auto-fixed / added

**1. [Rule 2 - Missing critical] Source-key and history-role handling in ingest** (from the coordinator's wave-3 notes)
- `pboc.source_key_for` can return None; the fetch column is NOT NULL, so ingest now quarantines with code `source_key` instead of crashing.
- `Obs.role == "history"` (BOJ definition_step months) would have been rejected by the store CHECK; stored as primary with flag `history` (see decisions). The connector's own flag, if any, is kept.
- Commit f47f0c4, tests in `test_svc_ingest.py`.

**2. [Rule 2 - Missing critical] Extra validation in ingest:** unknown series ids (not in the catalog), unknown role or vintage kind and mis-shaped `known_at` quarantine; a bare-date `known_at` becomes `YYYY-MM-DDTHH:MM:SSZ` at start of day.

**3. Additions beyond the plan's artifact list:** `prints.load_params`, `prints.spec_of`, `prints.result_json`; `svc_seed.seed_methodology`; `record_failure` takes optional `connector_version`; `store(kind=...)` is optional and must equal the computed kind; `result_json` also holds `disclaimer` (project note: every print carries the standing line).

## Contract notes and gaps for later plans

- **Coordinator fact 1 (NY Fed size cap):** the NY Fed full-history body (6,758,962 bytes) exceeds the PoliteClient default of 5,000,000. Ingest builds no client and takes payloads already fetched, so nothing here could apply it. Plan 04-12 (runner) must build the NY Fed client with `max_bytes >= gli.connectors.nyfed.MAX_BYTES` (10,000,000). Not verified here: the nyfed module is not in this worktree.
- **Private store helpers:** `ingest.py` imports `writer._atomic` and `writer._latest_by_date`. Suggest exposing them if plan 04-04's module is touched.
- **History role:** whether the store should grow a `history` role (schema change, owner-level) is open; the flag keeps the information meanwhile.
- **Snapshot date filter:** `reader.snapshot` filters `obs_date <= asof_date` as text, so a monthly row for the as-of month is visible. Live correctness therefore rests on `known_at` under the `strict` policy; the `latest` policy used in these tests is a back-test reading (stated by `vintage_basis_text`).
- **PIT_SERIES** is a fixed tuple of nine ids; a test pins it to the methodology's dollar-index members plus the three FRED-sourced US inputs.
- Python 3.14 and Alpine image not run (SQLite 3.53.1 in this environment).

## Known Stubs

None.

## Threat Flags

None beyond the plan's register: T-4-41 (checks before insert, rollback tests), T-4-42 (link and recompute tests, later revision does not move recompute), T-4-43 (redact_text and 200-character cap tested with a planted key), T-4-44 (origin and basis texts; CHECK refuses a backfill preliminary, tested).

## Self-Check: PASSED

Files present: src/gli/ingest.py, src/gli/prints.py, src/gli/disclaimer.py, tests/service/svc_seed.py, tests/service/test_svc_ingest.py, tests/service/test_svc_prints.py, tests/service/test_svc_modes_store.py. Commits feb78b3, 29bafde, f47f0c4, 080a310 are on the branch. STATE.md, ROADMAP.md, frozen paths and DECISIONS.md untouched; nothing pushed.
