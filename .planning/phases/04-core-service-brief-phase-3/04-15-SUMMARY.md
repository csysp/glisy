---
phase: 04-core-service-brief-phase-3
plan: 15
subsystem: service
tags: [service, verify, replay, corruption, latest, status, regime, exit-test, d-02, d-03]
status: complete

requires:
  - phase: 04-core-service-brief-phase-3
    provides: "04-11 prints (recompute, compare_results), ingest, disclaimer; 04-12 backfill and recorded-history seed; 04-13 planner; 04-04 store integrity checks"
provides:
  - "gli.verify: VerifyReport, verify_store, verify_arguments, verify_main (verb gli verify [--replay] [--goldens DIR] [--json])"
  - "gli.readops: PrintView, LatestView, RegimeView, StatusView, latest, regime, regime_of, status, latest_main, status_main (verbs gli latest [--kind K], gli status)"
  - "tests/service/svc_stores.py: build-once backfill store, backup-API copy, raw damage helper that drops and recreates the guard triggers"
affects: [04-16 exit test and DECISIONS, Phase 5 REST/MCP (same operations)]

actuals:
  tokens: 18300   # chars/4 over the six files this plan wrote (73,293 characters)
  tasks: 3
  commits: 3
plan_head_before: 0b9ccce1dd8e81edb6c660e1d46aea8fcf55ca86
plan_head_after: 5a05670b5c4accd0adbb89aeb11fbbc1daa6cef2

tech-stack:
  added: []
  patterns:
    - "verify trusts nothing it reads: schema text, payload hashes, methodology bodies, then a full recompute of every print from its own stored link"
    - "findings hold fixed words, ids, field names and numbers; a recompute that raises is named by exception type only"
    - "the regime is a pure function of stored official prints, derived on every read"

key-files:
  created:
    - src/gli/verify.py
    - src/gli/readops.py
    - tests/service/svc_stores.py
    - tests/service/test_svc_verify_corruption.py
    - tests/service/test_svc_replay.py
    - tests/service/test_svc_readops.py
  modified: []

key-decisions:
  - "Replay walks source_fetch in fetch_id order (the order the rows were ingested), not fetched_at order: a us_pit backfill ingests ALFRED rows (fetched later) before the recorded history, and only the ingest order reproduces the store"
  - "Replay wraps a recorded-origin fetch in history._FromStart (the 2002-12 cut the seed used) and a live fetch by a fallback-only connector in the runner's _Scoped, scoped to the series its stored rows came from"
  - "--json prints one JSON line per finding and a last JSON line with summary=true (checked_prints, mismatch_count, checks, standing line); plain text prints MISMATCH lines then the 'verify: N prints checked, M mismatches' line"
  - "Print-level result_json differences are named result_json.<field>; column differences use the bare field name (score, band, degraded, fresh_weight_share)"
  - "Regime: with two or more live official months it is read from them alone; with fewer, from backfill finals followed by the live months, and basis says so"

requirements-completed: [RS-1, RI-4, RD-4]

coverage:
  - id: D1
    description: "gli verify recomputes every stored print from its link and fails naming print and field; five corruption kinds each fail, tolerance holds"
    requirement: "RS-1"
    verification:
      - kind: integration
        ref: "tests/service/test_svc_verify_corruption.py (13 passed)"
        status: pass
    human_judgment: false
  - id: D2
    description: "A replayed vintage reproduces a stored print; re-backfill stores revision 1 only where inputs changed; verify --replay rebuilds observations from raw payloads"
    requirement: "RS-1"
    verification:
      - kind: integration
        ref: "tests/service/test_svc_replay.py (8 passed, last test shows verify and verify --replay exit 0 over 5 prints)"
        status: pass
    human_judgment: false
  - id: D3
    description: "latest and status are read-only, label origin, vintage basis, degraded inputs, back-test note and the standing line; regime derived on read"
    requirement: "RI-4, RD-4"
    verification:
      - kind: integration
        ref: "tests/service/test_svc_readops.py (20 passed)"
        status: pass
    human_judgment: false

duration: about 70min (not timed at start)
completed: 2026-11-24
---

# Phase 4 Plan 15: gli verify, replay and read operations Summary

**`gli verify` opens the store read-only and recomputes every stored print from its own link, failing with a named print and field on five deliberate corruption kinds (each shown passing before and failing after); a later vintage that revises old data leaves the earlier prints verifying from their high-water marks; `gli latest` and `gli status` label origin, vintage basis, degraded inputs and the standing line, with the regime derived on read from two consecutive official months.**

## What was built

- `verify.py`: `verify_store` runs `schema_problems`, `payload_problems` and `methodology_problems` (with the methodology file bytes), then for each print rebuilds the methodology from the stored body, calls `prints.recompute` and compares: `inputs_hash` exact, every `print_series` row (digest, n_rows, first and last obs, max known_at, max obs id, source keys), the stored columns, and `compare_results` on `result_json`. `--replay` re-ingests every stored payload into a scratch store in a temporary directory with the same connector code and compares the observation multisets and the parse outcome per fetch. `--goldens DIR` adds `golden_replay.replay_all`.
- `readops.py`: `latest` (newest print per kind, ties prefer live), `regime` / `regime_of`, `status` (22 consumed series with last observation, age at the clock, primary connector and its last fetch status; last run; `live_from_period`; next due items from `planner.due` on a strict snapshot).
- Tests: `svc_stores.py` builds the backfill store once (three final prints 2026-07..09, policy latest, fake clock 2026-12-01), copies it through the sqlite backup API and damages a copy through a raw connection that drops the guard triggers, runs its statements, and recreates each trigger from its original `sqlite_master` text.

## Verification (real runs)

- Task 1, `pytest tests/service/test_svc_verify_corruption.py -q`: `5 passed in 14.33s` (tracer).
- Task 2, `pytest tests/service/test_svc_verify_corruption.py tests/service/test_svc_replay.py -q`: `21 passed in 66.50s` (required at least 12).
- Task 3, `pytest tests/service/test_svc_readops.py tests/service/test_svc_verify_corruption.py tests/service/test_svc_replay.py -q`: `41 passed in 73.52s`.
- `pytest -q -m "not slow"`: `2420 passed, 2 skipped, 19 deselected in 400.07s`.
- `pytest -q -m slow tests/service`: `1 passed, 793 deselected in 135.07s` (the 153-month golden backfill).
- `python -I research/phase0/scrub_check.py --tokens-only src/gli`: `scrub check: 98 files scanned, 0 hits`.
- Mutation check: setting the regime confirmation count to 1 failed four regime tests (restored; final run above is with 2).
- Acceptance greps: `def verify_store` 1; `open_reader` and `open_writer` both present in verify.py (the writer only opens the scratch store); `parser drift` present; `STANDING_LINE`, `BACKFILL_NOTE`, `def status_main` present in readops.py; `revision` and `methodology` present in the test files.

## What the tests establish

- Clean store: exit 0, three prints checked, store file bytes identical after verify and after `--replay`.
- Corruption (each on its own copy, each exit 1): score +0.5 names the print and field `score` with no schema finding; one `us_m2` observation inside every window names all three prints with `inputs_hash` and `print_series.us_m2` (no other series digest) ; a replaced raw payload names `raw_payload` and its key; `DROP TRIGGER print_no_delete` gives exactly one finding `{table: print_no_delete, problem: missing trigger}`; an altered methodology body names table `methodology` twice (hash differs from key, file differs from the stored body) and each print as `recompute`.
- Tolerance: score x (1 + 1e-13) passes, x (1 + 1e-6) fails.
- Goldens: `--goldens tests/golden/gli-v1.0` exits 0; a tmp copy with 2025-09 `score` changed by 1e-6 relative exits 1 with a finding on `real` starting `2025-09 score`.
- Replay: clean store reproduces every observation and parse outcome; an altered payload names `raw_payload` and `observation`; an altered observation names `us_m2 <date>`; a changed `connector_version` reports `parser drift`; a connector name outside KNOWN (the string `os`) is reported `not replayable` and never imported.
- Replayed vintage: after a recorded-origin WALCL payload with one 2026-08 value revised is ingested (one new observation above every stored `obs_hwm`), `gli verify` still exits 0, and a teeth check shows a recompute at the new high-water mark would give a different 2026-08 inputs hash. A re-backfill at a later clock stores revision 1 for 2026-08 and 2026-09 only (2 stored, 1 existing, new inputs hashes), and verify and verify --replay exit 0 over the five prints.
- Read operations: backfill store `latest` returns one final print, origin backfill, policy latest, the vintage basis text, back-test note, methodology version and hash, inputs hash, two weight variants and the standing line; a store with live nowcast, flash, preliminary and final returns four items with no back-test note and degraded inputs named; `--kind flash` returns the flash only; empty store exits 0 with "no print yet"; missing store exits 1 `gli: no store at <path>`. Regime cases: N,E,N,E,E gives Neutral until month five, then Expanding since month five; preliminary plus final of one month count once with the final preferred; a later revision replaces an earlier one; fewer than two live months reads backfill finals and says so; two live months read alone; a missing month restarts the count; flash and nowcast never enter. `status` is read-only (bytes unchanged), lists 22 series, the backfill run, `live_from_period` 2026-10 and exactly one due item (nowcast 2026-12, weekly) at the fake clock 2026-12-01.

## Deviations from Plan

**1. [Rule 1 - Bug avoided] Replay order is fetch_id, not fetched_at.** The plan says "in fetched_at order". A us_pit backfill ingests the ALFRED payloads (fetched at run time) before the recorded history (fetched earlier), and the store keeps a row only when its value differs from the latest visible one, so fetched_at order would rebuild a different store. fetch_id is the real ingest order. For recorded seeds and live runs the two orders agree.

**2. [Rule 3 - Blocking] Replay needs the ingest-time connector wrappers.** The recorded seed cuts bodies at 2002-12 through `history._FromStart`, and the runner reads fallback-only connectors through `_Scoped`. Without them the replay of the seeded store quarantines the full-history FRED bodies and a live store with a used fallback would differ on every other series of the fallback package. `_replay_connector` applies `_FromStart` to recorded fetches and `_Scoped` (scoped to the series the fetch's stored rows came from) to successful live fetches of fallback-only connectors. Both are private names of sibling modules.

**3. [Interpretation] JSON output.** The plan ends output with the text line `verify: N prints checked, M mismatches`. In `--json` mode that line is a JSON object (`summary: true`, counts, checks run, standing line) so the stream is pure JSON lines; the text line is printed without `--json`.

**4. [Addition] Regime and print views.** `LatestView` also carries the regime; `PrintView` carries `late` (from the planner's flag in `result_json`).

**5. [Addition] Test support file `tests/service/svc_stores.py`** (not in the plan's file list) shared by the three test files.

TDD note: the plan marks Tasks 2 and 3 `tdd="true"`; code and tests were written together, not red-first. The corruption tests are red-by-construction (each fails verify only after the damage), and the regime mutation check above shows the regime tests have teeth. No mutation run was made on the replay code.

## Unverified or not run

- The `_Scoped` replay path for live fallback fetches (deviation 2) has no test: no store here holds a live fallback fetch. It reads the scope back from the rows each fetch stored; a quarantined fallback fetch is replayed unscoped. Treat as untested.
- A us_pit store replay (ALFRED payloads) was not run; the fetch_id ordering argument above is reasoning, not a run.
- `status` freshness for a non-primary connector's fetches is not shown; only the series' primary connector.
- Python 3.14 and the Alpine image not run (3.13.18 here). No live request of any kind.
- `--goldens` reads the methodology from `--methodology` (hash-checked), not from the store.
- Pre-existing, not mine: the `--tokens-only` scrub over `tests/service` flags `tests/service/__pycache__/conftest.cpython-313-pytest-9.2.0.pyc` (`"ab12cd34" * 4` folded to a 32-character constant in the existing conftest). The gate scrub (`src/gli`) is clean.

## Known Stubs

None.

## Threat Flags

None beyond the plan's register: T-4-58 (five corruption kinds each fail, tolerance pinned), T-4-59 (`connectors.load` accepts KNOWN names only; `os` reported not replayable), T-4-60 (`open_reader`; file bytes compared before and after verify, replay, latest and status), T-4-61 (origin, vintage basis, degraded lists, back-test note and standing line on every print view and in text output), T-4-SC (no package added).

## Notes for later plans

- 04-16: record deviations 1 and 2 (replay order and the two connector wrappers), the `gli verify` JSON line shape, the regime rule text (live-only from two live official months, else backfill finals plus live months), and that `latest` prefers a live print over a backfill print of the same reference month.
- Phase 5 (REST/MCP): `latest`, `regime` and `status` return pydantic models; the same functions should back the endpoints.

## Self-Check: PASSED

Files present: `src/gli/verify.py`, `src/gli/readops.py`, `tests/service/svc_stores.py`, `tests/service/test_svc_verify_corruption.py`, `tests/service/test_svc_replay.py`, `tests/service/test_svc_readops.py`. Commits 4893357, 1bbbb76, 5a05670 are on the branch. STATE.md, ROADMAP.md, frozen paths and DECISIONS.md untouched; nothing pushed.
