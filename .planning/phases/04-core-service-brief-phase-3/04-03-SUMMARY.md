---
phase: 04-core-service-brief-phase-3
plan: 03
subsystem: formula-core
tags: [service, formula-port, goldens, methodology, import-boundary, d-06]

requires:
  - phase: 04-core-service-brief-phase-3
    provides: plan 04-01 scaffold (src/gli package, offline tests/service infrastructure, lifted K36 guards for src/gli)
provides:
  - GLI v1.0 formula implemented once in the pure package src/gli/core (stages, pipeline, compare, modes, methodology, manifest)
  - hash-checked methodology loader outside the core (gli.methodology_io) with params_from_body for stored bytes
  - golden-tier replay from src/gli (gli.golden_replay) for tests and gli verify --goldens
  - compute_print availability switch (rules or snapshot) and per-series digests (16 rows official, 22 flash and nowcast)
affects: [04-04 store, later plans that call compute_print, series_digests, load_methodology, replay_all]

actuals:
  tokens: 31000   # chars/4 over the 123.6k characters of the files created (core, loader, replay, two test files)
  tasks: 3
  commits: 3
plan_head_before: a8a9e06514c78541d9ed0741b074e88526d0e549
plan_head_after: fdc3a787b1ee5b72737495e86c82e3e3cd58023f

tech-stack:
  added: []
  patterns:
    - "copy the frozen research file with cp, then make only the listed edits; the research copy and tests/oracle stay as the independent checks"
    - "src/gli/core is import-pure (AST test with planted teeth); all file access and tomllib live in gli.methodology_io and gli.golden_replay"
    - "compute_print takes a required keyword-only availability: rules (publication filter, goldens) or snapshot (observations as given, store prints)"

key-files:
  created:
    - src/gli/core/__init__.py
    - src/gli/core/stages.py
    - src/gli/core/pipeline.py
    - src/gli/core/compare.py
    - src/gli/core/modes.py
    - src/gli/core/methodology.py
    - src/gli/core/manifest.py
    - src/gli/methodology_io.py
    - src/gli/golden_replay.py
    - tests/service/test_svc_golden_core.py
    - tests/service/test_svc_core_port.py
  modified: []

key-decisions:
  - "is_complete(obs, params, month, *, index=None): the per-input date index is built once by last_complete_month and passed in, so the loop is not O(months x rows); the result is the original loop's, shown on 286 months"
  - "snapshot prints carry label 'store snapshot'; rules prints keep 'pseudo-real-time, current vintage'"
  - "core.methodology is the pure part of liqio/methodology_file.py (validate, digest); load_methodology returns (params, sha256, body) so the store can keep the exact bytes"

patterns-established:
  - "Golden replay: replay_tier / replay_hand / replay_all return lists of problem strings, empty means reproduced"

requirements-completed: [RS-1, RI-3, RI-4]

duration: 35min
completed: 2026-11-24
status: complete
---

# Phase 4 Plan 03: Formula Port Summary

**GLI v1.0 now lives once in `src/gli/core`, copied from the frozen `liqindex` with an availability switch and an `is_complete` refactor as the only behaviour changes; the hand, synthetic and real golden tiers and all eight case files reproduce from it, bit for bit equal to the frozen copy and within tolerance of the independent oracle.**

## Accomplishments

- Task 1 (tracer, 772ffe3): `stages.py`, `pipeline.py`, `compare.py` copied with `cp`; only docstrings changed, plus `is_complete` factored out of `last_complete_month`. `core/methodology.py` holds the pure `validate` and `digest`; `methodology_io.load_methodology` reads the bytes once, refuses a missing or malformed `.sha256` file and any byte change; `params_from_body` re-checks stored bytes. `golden_replay` replays the hand, synthetic and real tiers and checks every file hash in `manifest.json`.
- Task 2 (51a6fdd): `modes.py` copied; `compute_print` gains the required keyword-only `availability` (`rules` keeps `pseudo_real_time`, `snapshot` uses the observations as given and labels the print `store snapshot`; anything else raises ValueError, a missing argument raises TypeError). `inputs_canonical` is textually identical to the research function. `manifest.py` gives `consumed_ids` and `series_digests`.
- Task 3 (fdc3a78): `tests/service/test_svc_core_port.py` compares `gli.core` with research `liqindex`, `plain_oracle`, the original `last_complete_month` loop and the comparator constants, and proves `src/gli/core` pure with an AST walker.

## Evidence (run, not reasoned)

Scoped verify, run in this worktree:

```
uv run --group research pytest tests/service/test_svc_core_port.py tests/service/test_svc_golden_core.py -q
..................................................                       [100%]
50 passed in 16.71s      (26 in test_svc_golden_core.py, 24 in test_svc_core_port.py)

uv run --group research python research/phase1/freeze.py --check
check: 0 difference(s)

uv run --group research python -I research/phase0/scrub_check.py --tokens-only src/gli
scrub check: 24 files scanned, 0 hits
```

What the passing tests show:

- Real tier (285 months to 2026-09), synthetic tier (168 months to 2016-12) and hand tier reproduce from `src/gli` with no problem string; `replay_all` returns empty lists for `files`, `hand`, `synthetic`, `real` (every manifest file hash matches).
- Non-vacuity: a real `expected_monthly.csv` score moved by 1e-6 gives exactly one problem starting `2026-09 score: expected `; a relative change of 1e-13 gives none; a 1% change to one input value is caught.
- All six mode cases (synthetic and real flash, nowcast, degraded) reproduce with `availability="rules"`, `inputs_hash` and `inputs_canonical` exact; both edge cases (edge-mad-zero, edge-clip) reproduce from `score_from_signals` using the file's signals, which equal the research `_edge_signals`.
- Agreement with the frozen copy: `compute_monthly` equals `liqindex` frame for frame on the real and synthetic inputs (within tolerance and also `DataFrame.equals`, so bit equal); `compute_print` equals `liqindex.modes.compute_print` on the six cases key for key.
- Agreement with the oracle: every month and stage of the synthetic tier agrees with `plain_oracle` (more than 3000 float cells compared), and `score_from_signals` agrees for all 37 print windows across the three weight sets.
- Availability (RESEARCH finding 3), values computed: an official print for 2025-10 at as-of 2025-11-26 lists `['us_m2', 'ea_m2']` as carried under `rules` (degraded) and lists none under `snapshot` on observations limited to `obs_date <= 2025-11-26` (not degraded).
- Digests: 16 rows for the official print, 22 for flash and nowcast; changing one `us_m2` value changes exactly that series' digest and the inputs hash.
- `is_complete` equals a restatement of the original loop for every month 2003-01 to 2026-10 (286 months, both outcomes occur); `last_complete_month` equals the research function on the real inputs and three truncations (us_m2, DEXJPUS, us_tga cuts), which give three different answers.
- Mutation check (not committed): changing `newest > last_day` to `>=` in `is_complete` made the truncation test fail; the file was restored with `git checkout`.
- Import boundary: `forbidden_imports(src/gli/core)` is empty; planted modules importing os, tomllib, pathlib, sqlite3, zoneinfo, httpx, httpx2, scipy, urllib or csv, and planted `open()` or `__import__` calls, are reported.
- Frozen paths: `git diff --stat HEAD -- research methodology tests/golden tests/oracle` printed nothing; `freeze.py --check` reports 0 differences.

## Deviations from Plan

### TDD ordering

Tasks 2 and 3 are marked `tdd="true"`, but the work is a copy of frozen code, so the behaviour was implemented by `cp` plus edits before the tests were written; no red run was recorded for them. The mutation check above is the evidence that the tests can fail. Nothing else in the plan was changed.

### Auto-fixed Issues

**1. [Rule 1 - Bug in my own test] Digest-change test used a weekly series**
- **Found during:** Task 2 first run
- **Issue:** the test picked `us_tga` with `obs_date == "2025-09"`, but that series has day dates, so no row matched
- **Fix:** use `us_m2` (monthly), which has the row `2025-09`
- **Files modified:** tests/service/test_svc_golden_core.py
- **Commit:** 51a6fdd

### Scope notes

- Per the parallel-wave instruction, the whole suite (`pytest -q -m "not slow"`) and the whole-tree scrub were not run; only the scoped commands above. The scrub run was scoped to `src/gli` as the acceptance criterion states.
- `last_complete_month` calls `is_complete` with a precomputed `index` keyword (an addition to the plan's `is_complete(obs, params, month)` signature) so that the search over months does not rebuild the per-series index each time. Without `index` the function has the plan's signature and behaviour.

## Known Stubs

None.

## Threat Flags

None. The only new surface is file reading in `gli.methodology_io` and `gli.golden_replay`, both outside the pure core, with the path always supplied by the caller.

## Self-Check: PASSED

- Files present: src/gli/core/{__init__,stages,pipeline,compare,modes,methodology,manifest}.py, src/gli/methodology_io.py, src/gli/golden_replay.py, tests/service/test_svc_golden_core.py, tests/service/test_svc_core_port.py
- Commits present in this branch: 772ffe3, 51a6fdd, fdc3a78
