---
phase: 04-core-service-brief-phase-3
plan: 12
subsystem: service
tags: [service, backfill, alfred, history-seed, golden-store, exit-test, d-01, d-07]
status: complete

requires:
  - phase: 04-core-service-brief-phase-3
    provides: "04-07 FRED/ALFRED connector, 04-08 ECB/BOJ/NY Fed/BIS, 04-09 PBOC, 04-11 ingest, prints, disclaimer"
provides:
  - "gli.history: HistoryEntry, HistoryReport, HistoryError, load_manifest, ingest_recorded"
  - "src/gli/history_manifest.toml: 59 recorded bodies of the frozen inputs, per connector"
  - "gli.backfill: rule_final_date, eligible_end, default_end, month_range, BackfillReport, BackfillNeedsKey, BackfillStoreOrder, backfill, backfill_arguments, backfill_main (verb gli backfill)"
affects: [04-13 runner, 04-15 verify and replay, 04-16 DECISIONS]

actuals:
  tokens: 18950   # chars/4 over the five files this plan wrote (75,793 characters)
  tasks: 3
  commits: 3
plan_head_before: 1b9daaa31634dd204be9d8c3db80984cfa22ee82
plan_head_after: cb73e7e837142407a7266bc23c23d11c7fd96401

tech-stack:
  added: []
  patterns:
    - "recorded bodies go through the same ingest_payload as live ones (origin recorded, known_at the recording time)"
    - "a backfill print is a function of (hwm taken once after ingest, policy, rule Final date as as-of, cutoff for us_pit)"

key-files:
  created:
    - src/gli/history_manifest.toml
    - src/gli/history.py
    - src/gli/backfill.py
    - tests/service/test_svc_golden_store.py
    - tests/service/test_svc_alfred_backfill.py
  modified: []

key-decisions:
  - "Recorded bodies are cut at 2002-12 (the service's observation start) before the plausibility checks; otherwise full-history FRED files (M2 from 1959, yen from 1971) are quarantined by the catalog bands"
  - "Backfill revision 0 for the first print of a month, max + 1 when the inputs hash changes; same inputs are skipped, so a rerun stores nothing"
  - "live_from_period is written once, and only when a run reaches the last month that can be backfilled today (not for a partial --to), so a trial run cannot cap later default runs"
  - "For us_pit the ALFRED payloads are ingested before the recorded history, and a store that already holds current rows for a point-in-time series without vintages is refused (BackfillStoreOrder, exit 1, no request)"
  - "A run with connector or ingest problems exits 2 (the cli's partial code); unreadable months are reported and exit stays 0"

requirements-completed: [RD-4, RS-1, RO-3]
---

# Phase 4 Plan 12: Recorded-history seed and gli backfill Summary

**Recorded Phase 1 history goes through the real connectors into a scratch store and equals the golden real inputs; `gli backfill --policy latest` stores 153 final, backfill prints (2014-01 to 2026-09) that equal `expected_monthly.csv`; `--policy us_pit` reads the US series from ALFRED point-in-time rows offline, with the key from env or file and no leak.**

## What was built

- `history_manifest.toml` lists 59 recorded bodies (the union of the `fixtures` arrays of the provenance files, minus the two bodies for series the service does not consume: DEXCHUS and DTWEXBGS). `history.ingest_recorded` resolves each path under a root (no absolute or `..` path, no path resolving outside the root, regular files only), checks the body hash against the sidecar `sha256`, orders by sidecar `fetched_utc` then path, builds a `Payload` (origin `recorded`, `known_at` the recording time, route and source key per connector; PBOC kind read from the table title) and calls `ingest_payload`.
- `gli.backfill.backfill` computes kind `final` for each month with `SnapshotSpec(hwm, policy, rule Final date, cutoff, pit_series)` and stores origin `backfill`, revision 0 (max + 1 on changed inputs). Every report and print states origin, vintage basis, the back-test note and the standing line. A month that raises `ValueError` in the formula is listed with its (redacted, capped) reason and never stored.
- `backfill_main` holds the single-run lock for the whole run (busy gives 4), reads the methodology through the hash check and builds the polite client for `us_pit` from the context transport.

## Verification (real runs in this worktree)

- Tracer, `uv run --group research pytest tests/service/test_svc_golden_store.py -q`: `34 passed` (first version of the tracer).
- Task 2 gate `-m "not slow"`: `45 passed, 1 deselected in 51.56s`.
- Task 2 gate `-m slow`: `1 passed, 45 deselected in 138.08s` (all 153 months 2014-01 to 2026-09 equal `expected_monthly.csv`; second pass stores nothing).
- Task 3 gate `tests/service/test_svc_alfred_backfill.py tests/service/test_svc_golden_store.py -q -m "not slow"`: `58 passed, 1 deselected in 74.59s`.
- Whole fast suite `uv run --group research pytest -q -m "not slow"`: `2301 passed, 1 skipped, 19 deselected in 287.52s` (EXIT 0).
- Scrub `uv run --group research python -I research/phase0/scrub_check.py --tokens-only src/gli`: `scrub check: 85 files scanned, 0 hits`.
- `git diff --stat HEAD -- tests/fixtures tests/fixtures_history research` prints nothing; `grep -c '\[\[entry\]\]' src/gli/history_manifest.toml` prints 59.

## What the tests establish

- The store, filled only by connectors from recorded bytes, quarantines no fetch and equals the golden inputs by `repr` (zero missing, extra or differing) for the 16 consumed series from 2002-12, and the six ECB reference rates equal `research/phase1/inputs/ECB_EXR_<CCY>.csv`. The 73 BIS months carry a `bis:` source key and role fallback; the other `cn_pboc_assets` months a `pboc:` key and role primary.
- The manifest equals the provenance union read at test time. Planted absolute, `..`, backslash, symlink-escape, directory, missing-file, missing-sidecar and changed-body inputs are refused and nothing is stored.
- Backfill prints: kind final, origin backfill, revision 0, policy latest, asof the rule Final date, non-empty vintage basis; x, z, sub, Z, score, display, band, both variants and weight_sensitive equal the golden row (a teeth test shows a 1e-6 change, a wrong band or a changed x is caught). Fast run checks 12 months spread over 2014 to 2026; the slow test checks all 153.
- A rerun stores nothing (every month existing); a revised observation (2025-09 WALCL date, +1 percent, later `known_at`) gives revision 1 for the months holding it and leaves 2014-01 at `[0]`; an unreadable month (2013-06) is reported with a reason, not stored, and the run is `partial`.
- us_pit offline: exactly nine requests to `api.stlouisfed.org`, one per series and page; stored pit rows (38,806) have `known_at` equal to `realtime_start`; for every stored print the snapshot rows of the nine PIT series are `pit` with `known_at` at or before the cutoff, the other series are the recorded current vintage; the basis names ALFRED and "first fetch (2026-11-17)". With the synthetic vintages equal to the current values, the six us_pit prints also equal the golden months. Late euro vintages (after the 2014-01 as-of) make 2014-01 not computable and store nothing even though recorded current euro rows exist.
- The sentinel key is absent from the database, its `-wal`, `-shm` and `.lock`, captured log records, stdout, stderr, every `request_redacted`, decompressed raw payloads, prints and run reports; no `api_key` in any fetch row. No key gives exit 1 naming `GLI_FRED_API_KEY` and `GLI_FRED_API_KEY_FILE` with zero requests and no database file; a 0600 key file works like the variable; a failed series gives exit 2.

## Deviations from Plan

**1. [Rule 3 - blocking] Recorded history is cut at 2002-12 before the checks.** The first seed quarantined three full-history FRED files (`fredgraph_m2ns`, `fredgraph_dexjpus`, `fredgraph_dexszus`) with `plausibility` (band: M2 of 1959, the yen of 1971). The catalog bands are derived from 2002-12 onward and the live requests start at 2002-12-01, so `history._FromStart` wraps the connector and drops older rows in `parse`. The plan's comparison is from 2002-12, so the gate is unchanged. Note for the keyless route: a live `fredgraph.csv` request carries no start date, so a live fredgraph fetch of those three series would be quarantined the same way (not changed here; connector file out of scope).

**2. [Rule 2 - correctness] us_pit store-order guard (`BackfillStoreOrder`).** The store keeps a row only when its value differs from the latest visible one, and a current row is newer than any vintage, so ALFRED rows with equal values added after current rows are dropped and the policy would read nothing. The ALFRED payloads are therefore ingested first, and a store holding current rows for a PIT series without any vintage is refused before any request (exit 1). Consequence for the owner: the key-time live backfill must run on a fresh store, or the `latest` set and the `us_pit` set cannot share one database.

**3. [Interpretation] live_from_period.** Written once as the month after the last month of a run, but only when that run reached the last month that can be backfilled today, and never for an explicit `months` list. A partial `--to` run would otherwise cap every later default run (the default end is limited to the month before the marker).

**4. [Addition] Exit 2 on connector or ingest problems in a us_pit run** (the cli's partial-run code); the plan said return 0. Unreadable months alone still give 0.

**5. [Plan wording] Revision.** First backfill print is revision 0 (as the plan's behaviour list says); `writer.next_revision` (first = 1) is not used because it counts from 1 and would make the first backfill print revision 1.

TDD note: the plan marks Tasks 2 and 3 `tdd="true"`; the tests were written together with the code, not red-first. The golden comparison has a teeth test (perturbed score, band, Z and x are caught); no mutation run of the backfill code itself was made.

## Unverified or not run

- The us_pit proof rests on synthetic v1 documents (assumption A1); no keyed ALFRED response was ever seen. Real ALFRED vintages for FX start 2014-03-18 and will differ from the current values, so real us_pit prints will not equal the golden months.
- No live request, no live backfill, no live canary.
- Whether the NY Fed 6.76 MB body fits the client cap does not arise here (recorded bodies are read from disk); the runner (04-13) still needs `max_bytes >= nyfed.MAX_BYTES`.
- Python 3.14 and the Alpine image not run (3.13.18 here).

## Known Stubs

None.

## Threat Flags

None beyond the plan's register: T-4-45 (path and hash checks, tested with planted inputs), T-4-46 (sentinel scan over db, wal, shm, logs, output, fetch rows, payloads, prints, run reports), T-4-47 (CHECK, basis text, note and standing line in every output, marker rule), T-4-48 (request count asserted: nine). T-4-SC: no package added.

## Notes for later plans

- 04-13 (runner): `backfill.default_end`/`eligible_end` give the month a live run starts at once `live_from_period` is read; the runner should refuse to print months before the marker.
- 04-15 (verify): a backfill print's link is `(obs_hwm, vintage_policy, asof_date, known_at_cutoff)`; `prints.recompute` works on it unchanged (tested through the same snapshot).
- 04-16: record the recorded-history 2002-12 cut (deviation 1), the us_pit store-order rule (deviation 2), the marker rule (3), exit 2 (4), backfill revision 0 (5), and that the three FRED fredgraph keyless-route payloads would be quarantined live.

## Self-Check: PASSED

Files present: `src/gli/history_manifest.toml`, `src/gli/history.py`, `src/gli/backfill.py`, `tests/service/test_svc_golden_store.py`, `tests/service/test_svc_alfred_backfill.py`. Commits b372244, 39cb7de, cb73e7e are on the branch. STATE.md, ROADMAP.md, frozen paths and DECISIONS.md untouched; nothing pushed.
