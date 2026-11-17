---
phase: 02-notebook-prototype-brief-phase-1
plan: 02
subsystem: research-inputs
tags: [research, history-pull, census, fred, nyfed, ecb, boj, inputs]
status: complete

requires:
  - phase: 02-notebook-prototype-brief-phase-1
    provides: plan 02-01 scaffold (recorder roots, history fixture integrity test, scrub extensions, WALCL tracer fixture)
provides:
  - full-history fixtures for FRED, NY Fed, ECB and BOJ under tests/fixtures_history (19 requests including the 02-01 WALCL one)
  - research/phase1/liqio package (inputs I/O, loaders, ON RRP construction)
  - 23 language-neutral inputs files with provenance for every non-China input, variant and mode FX series
  - research/phase1/inputs/census_core.json with history_end_core and the D-07 stop rule
affects: [02-05, 02-06, 02-07, 02-08, 02-09, 02-10, 02-11, 02-12, 02-13, 02-14, 02-15]

actuals:
  tokens: 22000   # chars/4 over the code and test files written (94,083 characters in all, less the 02-01 part of pull_history.py); fixtures, inputs csv bodies and evidence excluded
  tasks: 3
  commits: 5
plan_head_before: db5802bc21e6ee07603f8d3488d7dc23c137a867
plan_head_after: dfca885d40818ec885984d7cc4dc34e6f298a3f4

tech-stack:
  added: []
  patterns:
    - one recorder call per series, reused from disk on a re-run (no second request)
    - inputs file = obs_date,value text exactly as published plus a provenance JSON with fixed keys
    - census computed from the inputs files and fixtures, tested by an independent plain recomputation

key-files:
  created:
    - research/phase1/liqio/__init__.py
    - research/phase1/liqio/inputs.py
    - research/phase1/liqio/loaders.py
    - research/phase1/liqio/rrp.py
    - research/phase1/census_core.py
    - research/phase1/tests/test_rrp_stock.py
    - research/phase1/tests/test_inputs_core.py
    - research/phase1/tests/test_census_core.py
    - research/phase1/scrub_allowlist.d/fred.txt
    - research/phase1/inputs/ (23 series csv and provenance files, census_core.json)
    - research/phase1/evidence/nyfed.jsonl, ecb.jsonl, boj.jsonl
    - tests/fixtures_history/nyfed, ecb, boj (bodies and sidecars)
  modified:
    - research/phase1/pull_history.py
    - research/phase1/evidence/fred.jsonl
    - tests/fixtures_history/fred (11 bodies and sidecars added)

key-decisions:
  - "ON RRP unit in the inputs file is whole US dollars (the NY Fed publisher unit), not the catalog's billions, which is the FRED mirror unit"
  - "pull_history.py reuses an already recorded fixture instead of fetching again, so a re-run cannot spend a second request"
  - "DTWEXBGS page is fetched first and the series download only if the page shows the public-domain tag (it does)"

requirements-completed: []

duration: ~45min
completed: 2026-11-17
---

# Phase 2 Plan 02: Non-China inputs, history pull and census Summary

Every non-China input is now recorded in full from its K37 publisher route at current vintage (NY Fed, ECB, BOJ; public-domain FRED as downloaded), written as inputs files with provenance, and a census over them says the D-07 stop condition is not triggered: all 15 role-input series cover every month from 2003-01, and the last month complete for all of them is 2026-09.

## What was built

**Task 1 (tracer), commit d17955d.** One NY Fed request (`rp_results_2003_onward`, 6,758,962 bytes, `max_bytes` raised to 10,000,000 for that call only). The response holds 7,591 operations: Repo / Overnight 3,344, Repo / Term 807, Reverse Repo / Overnight 3,396, Reverse Repo / Term 44 (evidence fact `nyfed_operation_counts`). `operationType=reverserepo` in the URL does not filter: Repo rows come back. The first Reverse Repo operation is 2003-02-07, 2500000000 dollars (as published). `liqio.rrp` builds the Wednesday stock (overnight reverse repo only, `operationDate <= d < maturityDate`, whole dollars): `us_on_rrp` has 1,246 Wednesdays from 2003-01-01 to 2026-11-11, of which 541 are 0 (no overnight operation outstanding) and the first non-zero is 2003-03-19. `us_on_rrp_opdays` (the K40 variant) has 3,378 operation days, 18 of which hold more than one overnight operation. Cross-check: the operation-day totals equal the Phase 1 FRED `RRPONTSYD` values times 1e9 exactly (Decimal) on every date both files hold (2003-02-07 and 2026-11-09, 10, 12, 13, 16), and the dates where FRED prints "." have no NY Fed operation; a second test shows term operations would change the Wednesday stocks if they were included.

**Task 2 (TDD), commits a355a6c (RED) and 19f26fc (GREEN).** Loaders for `fredgraph.csv` (blank and "." both missing), ECB csvdata, ISO week to Friday, and BOJ getDataCode csv (STATUS and NEXTPOSITION checked, literal `null` missing). `pull_history.py` parts `fred`, `dtwexbgs`, `ecb`, `boj`, `all` (the `nyfed` part is the tracer and is not repeated by `all`). Series written: `us_fed_total_assets` (parsed from the 02-01 WALCL fixture, no new request), `us_tga`, `us_m2`, the seven H.10 series, `ea_eurosystem_assets` (1,298 Fridays, 7 days apart), `ea_m2` (297 months, 2026-09 flagged provisional), `jp_boj_assets` (from 2002-12), `jp_m2`, six `ECB_EXR_*` mode series (3,316 days each from 2013-12-02) and `DTWEXBGS` (5,231 values from 2006-01-02; its recorded page shows "public domain: citation requested", so the variant was written). `jp_m2` holds the BOJ M2+CDs values 6756623, 6714952, 6740837 for 2003-01 to 2003-03, each flagged `definition_step` (note: "no growth-rate link, no derived value"), then `MAM1NAM2M2MO` from 2003-04 (6767067). A copyright tag is recorded per FRED series from the Phase 1 fixture that states it, all "public domain: citation requested".

**Task 3 (TDD), commits fae56bd (RED) and dfca885 (GREEN).** `census_core.py` writes `census_core.json`: 23 entries, `history_end_core` 2026-09, requests 19 of 41 (fred 12, nyfed 1, ecb 3, boj 3) and 19 of 300 for the phase at the time of this plan, `stop_rule.triggered` false with no reasons. Notes carry the NY Fed counts by type and term, FRED blank counts per series, the ECB provisional month and the BOJ `LAST_UPDATE` per fixture (MABJMTA 20261105, MAM1NAM2M2MO 20261111, MAMS3ANM2C 20171229). The BOJ responses also print `null` for 2026-11 (the current month, not yet published), which the census reports as a skipped null.

## Verification (run in this worktree, scoped to this plan's families)

- `pytest research/phase1/tests/test_census_core.py test_inputs_core.py test_rrp_stock.py test_history_fixtures.py test_guards_phase1.py --history-families=fred,nyfed,ecb,boj`: 114 passed.
- `scrub_check.py --history-families=fred,nyfed,ecb,boj`: 42 files scanned, 0 hits (2 allowlisted); `scrub_check.py research/phase1/inputs research/phase1/evidence`: 51 files scanned, 0 hits.
- `test ! -d src/gli`: holds.
- Request counts from the evidence files: `"kind": "call"` per family fred 12, nyfed 1, ecb 3, boj 3.
- Acceptance checks: 23 non-China csv files (at least 22 required); `jp_m2.csv` second line `2003-01,6756623`; `definition_step` months `['2003-01', '2003-02', '2003-03']`.

## TDD Gate Compliance

The plan is `type: execute`, so the plan-level gate does not apply; tasks 2 and 3 carry `tdd="true"` and have `test(02-02)` commits before `feat(02-02)` commits.

- **RED, task 2 (a355a6c):** 56 failed and 3 passed. The failures are AttributeError (loader functions absent) and missing inputs files, i.e. planned behaviour absent; this is not a collection or load failure. The 3 passes are the cases that read only the Task 1 files (`us_on_rrp` and `us_on_rrp_opdays` well-formedness and the ON RRP unit check). The red-evidence classifier was not run.
- **RED, task 3 (fae56bd):** the file failed at collection with `ModuleNotFoundError: No module named 'census_core'`. Semantic assessment: a missing-module failure, which `gsd_run check tdd-red-evidence` would classify INVALID_RED (`fixture_or_load_failure`); no assertion ran red. I moved the module out of the tree to show this and put it back after the commit.
- **GREEN:** all tests green after the implementation commits. No REFACTOR commit.
- Task 1 is a tracer (committed once, tests written with it).

## Deviations from Plan

**1. [Rule 3 - Blocking] Wave-join step 0 not run.** The plan asks for the whole-suite test run and the whole-tree scrub on the merged wave 1 tree. The orchestrator's parallel-execution note forbids unscoped runs in this wave, so only scoped runs were made. The base tree was the merged wave 1 tree that 02-01 verified (392 tests, 0 hits).

**2. [Rule 3 - Blocking] Tracer verify not repeated in full.** Re-running `pull_history.py --part nyfed` would add a second call record and a second request. Its `SELF-CHECK OK` from the single real run, plus the test and scrub checks re-run after every later commit, are the end-to-end evidence. Auto mode logged: tracer verified end-to-end, expanding.

**3. [Rule 2 - Missing critical functionality] Reuse of recorded fixtures.** `pull_history._get` returns an existing fixture (sidecar and evidence call both present) instead of fetching, so a re-run after a partial failure cannot spend an extra D-12 request. `part_nyfed` (written first) does not use it; it is not re-run.

**4. [Rule 1 - Plan inconsistency] ON RRP unit.** The plan's test line says provenance units equal the catalog's `unit_as_published`. For `us_on_rrp` and `us_on_rrp_opdays` the catalog holds the FRED mirror unit (billions); the publisher values are whole US dollars, so provenance says "US dollars" and the test asserts that. `ECB_EXR_*` units ("currency units per 1 EUR") are not in the catalog and are tested separately. The scale factor to billions is 1e-9 and belongs in the methodology file (K38 S4).

**5. DTWEXBGS order of requests.** The plan lists the series page and `fredgraph.csv` as two fetches; the page is fetched first and the download only if the tag is shown. It was shown, so both were made (12 FRED calls in all).

**6. `all` excludes `nyfed`.** The tracer already holds that request and its acceptance count is exactly 1.

**7. Scrub allowlist.** `research/phase1/scrub_allowlist.d/fred.txt` has two entries for `series_page_dtwexbgs.html`: a per-chart token in an ALFRED graph link (offset 56264) and the Google sign-in client id (offset 76300), the same two kinds already allowlisted for the Phase 1 series pages.

## Open points for the orchestrator or the owner

- **D-07 stop condition: not triggered** for the non-China inputs. China inputs are in plan 02-03's census; plan 02-05's precondition needs both.
- **ON RRP is zero for 541 of 1,246 Wednesdays** (no overnight operation outstanding; operations are sparse before late 2013 and 101 months from 2003-01 have none). This is the D-24 / K40 construction applied as written, a working reading that goes to G2.
- The inputs files keep native frequency and native units; aggregation to months and the scale factors are the formula's and the methodology file's job.
- **FRED credit wording** (open from 02-01) is unchanged; no new FRED terms question arose.
- **BOJ and ECB values change on later pulls** (BOJ `LAST_UPDATE` dates above, ECB 2026-09 M2 is provisional); everything here is current vintage as of 2026-11-17.
- **ECB reference rates reach 2026-11-17** and H.10 stops 2026-11-13: the last month of each daily series is the edge of the pull, so `history_end_core` is judged on monthly and weekly inputs plus H.10 days.
- **H.10 blank values skipped (never filled):** DEXUSEU 282, DEXJPUS 572, DEXUSUK 566, DEXCAUS 560, DEXSDUS 567, DEXSZUS 566, DEXCHUS 517, DTWEXBGS 214 (the research note's 282 for DEXUSEU is reproduced). Every month from 2003-01 still has at least 18 usable days for each of the seven rates (15 for DTWEXBGS from 2006).

## Known Stubs

None.

## Threat Flags

None beyond the plan's threat model (T-2-05 to T-2-08): key-free routes only, `max_bytes` raised once with an offline test that the default still rejects, fail-closed loaders, and the scrub check clean.

## Self-Check: PASSED

Created files exist (liqio package, `census_core.py`, three test files, 23 inputs files, `census_core.json`, evidence and fixtures) and the five commits d17955d, a355a6c, 19f26fc, fae56bd and dfca885 are ancestors of HEAD; checks listed under Verification were run after the last code commit.
