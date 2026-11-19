---
phase: 03-validation-brief-phase-2
plan: 03
subsystem: research-information-set
tags: [research, information-set, alignment, preliminary-date, purged-split, d-08, d-16]
status: complete

requires:
  - phase: 03-validation-brief-phase-2
    provides: plan 03-01 scaffold (research/phase2/tests collected by pytest, conftest repo_root, -text attribute for alignment.py)
  - phase: 02-notebook-prototype-brief-phase-1
    provides: frozen methodology file, liqio.methodology_file.load_methodology, liqindex.modes.published_on
provides:
  - research/phase2/alignment.py, nine pure functions (month_add, last_day, preliminary_date, first_return_month, window, split_purged, split_unpurged, cell_prints, counts) with no rule numbers in the module
  - Preliminary date of every one of the 153 official prints computed from the frozen publication rules and asserted equal to the 27th of M+1
  - Window rule M+2+lag .. M+1+lag+h tested for 153 prints x 7 lags x 4 horizons (4,284 windows), each starting after its Preliminary date and never containing M or M+1
  - Purged and unpurged split counts equal to the research table at the planted end month 2026-09
affects: [03-06]

actuals:
  tokens: 3850    # chars/4 over the two files written (15,397 chars)
  tasks: 2
  commits: 3      # MEASURED git rev-list --count plan_head_before..plan_head_after (code commits); the SUMMARY commit follows and is not counted here
plan_head_before: 32cb4ecf7f1c6feaed34e09443c9a1fd3d57c75a
plan_head_after: b91a39e987b35f67767d1a92b059fde7ed30f69f

tech-stack:
  added: []
  patterns:
    - module is pure and takes the split months, lags and horizons as arguments, so the hashed protocol (plan 03-06) fixes the numbers and this module's SHA-256
    - AST import-boundary test with planted modules in tmp_path, restated from research/phase1/tests/test_import_boundary.py with a Phase 3 allow list

key-files:
  created:
    - research/phase2/alignment.py
    - research/phase2/tests/test_alignment.py
  modified: []

key-decisions:
  - "Preliminary date(M) is the maximum of published_on over inputs, fx_series and fx_series_ecb; the plan named inputs and fx_series, the ECB table was added because the truth statement says every FX series (ECB rates publish on the observation date, so the maximum is unchanged)"
  - "counts() takes the unpurged in-sample count over the cell's prints (window ends on or before the end month), not over all prints; both give 60 at E = 2026-09"

requirements-completed: []

duration: about 20 min
completed: 2026-11-19
---

# Phase 3 Plan 03: Information set and purged split Summary

**Pure alignment module: each print's Preliminary date computed from the frozen methodology file's publication rules (the 27th of M+1 for all 153 prints), return windows M+2+lag .. M+1+lag+h, and a purged in-sample / embargo / out-of-sample split whose counts match the research table.**

## What was built

`research/phase2/alignment.py` (140 lines, SHA-256 `2d9040d24e06880123d52c6a39d226751347e090bca24cb9a3f702f41cf2d512` at the final commit `b91a39e`; plan 03-06 pins the hash it sees at that time) and `research/phase2/tests/test_alignment.py` (230 lines, 24 test cases).

- `preliminary_date(month, params)`: weekly inputs are observed on their last `observation_weekday` of the month, monthly inputs at the month string, daily FX at the last weekday of the month; each goes through `liqindex.modes.published_on`; the result is the maximum. An unsupported frequency raises `ValueError` naming it.
- `first_return_month(M)` is M+2; `window(M, lag, h)` is (M+2+lag, M+1+lag+h) and raises on lag below 0 or h below 1.
- `split_purged`, `split_unpurged`, `cell_prints`, `counts` implement the purged split with the in-sample end month and the out-of-sample start month passed as arguments. The module contains no `"2018-..."` or `"2019-..."` literal.
- The module imports only `__future__`, `calendar`, `datetime`, `typing` and `liqindex.modes`; it reads no file and no returns data (D-10: no relationship statistic is computed here).

## Task commits

| Task | Commit | Content |
| ---- | ------ | ------- |
| 1 (tracer) | `57d1dc9` | `alignment.py` first four functions plus 5 tests; print 2014-01 gives Preliminary date 2014-02-27 and window 2014-03 |
| 2 RED | `030468c` | tests for 153 prints, all lags and horizons, split, counts, import boundary; 9 failed for missing functions, 15 passed |
| 2 GREEN | `b91a39e` | `split_purged`, `split_unpurged`, `cell_prints`, `counts`; 24 passed |

Tracer gate (auto mode active): the `<verify>` command was run end to end after the tracer commit (5 passed) before expansion.

## Evidence (commands run)

- `uv run --group research pytest research/phase2/tests/test_alignment.py -q`: 24 passed.
- `uv run --group research pytest research/phase2/tests/test_guards_phase3.py -q`: 28 passed.
- The tests read the 153 official prints (`official` equal to `true`, 2014-01 to 2026-09) from the frozen golden CSV with the stdlib `csv` module and assert the count 153, contiguity, and that every Preliminary date equals the 27th of the next month and is at least every individual `published_on` value for that print.
- Window test: 153 x 7 x 4 = 4,284 windows checked; each first day is after the print's Preliminary date, has length h, and excludes months M and M+1.
- Count test at the planted end month 2026-09 (h, lag: full / unpurged / purged / out-of-sample) matched the research table for (1,0) 151/60/58/91, (3,0) 149/60/56/89, (6,0) 146/60/53/86, (12,0) 140/60/47/80, (1,6) 145/60/52/85, (12,6) 134/60/41/74, and `full == purged + embargo + out_of_sample` in each.
- Acceptance greps: `def preliminary_date` 1, `published_on` 4, `def split_purged` 1, forbidden top-level imports 0, `"2018-`/`"2019-` literals in the module 0, `153` in the test file 4. A grep for the two forbidden dollar-index names in both files gave 0.
- The methodology file is loaded through `load_methodology()` at test-module import, which refuses a changed file (T-3-11).

## TDD note

Task 1 was a tracer: the 5 tests were written first and failed at collection (`No module named 'alignment'`), then the module was written and they passed; the tracer commit holds both. Task 2 followed RED (`030468c`, 9 failed for the right reason, missing attributes) then GREEN (`b91a39e`). No REFACTOR commit was needed.

## Deviations from Plan

### Auto-fixed Issues

None for correctness. One small scope reading recorded as a decision above: the plan's `<action>` names `params["inputs"]` and `params["fx_series"]`; the module also includes `params["fx_series_ecb"]` (absent tables are tolerated) so that "every FX series" in the plan's truth statement holds literally. The result is unchanged (ECB rates publish on the observation date, lag 0), verified by the 153-print equality test.

The plan-commit ledger file under the git directory (protocol 0c) was not created because the sandbox refused the compound shell command that writes it; the base commit `32cb4ec...` given in the dispatch block is recorded as `plan_head_before` and `commits` was measured with `git rev-list --count` against it.

## Known Stubs

None.

## Threat Flags

None. No network, file access in the module, or new trust boundary.

## Open items for the owner or later plans

- The real Preliminary date can fall a few days after the 27th (research assumption A7: ECB euro-area M2 dates in 2026 were up to three days later); lag 1 is the pre-registered bound. This module computes the rule date only; no historical release dates exist in the repository.
- Plan 03-06 must pin this file's SHA-256 after any later edit; the value above is for commit `b91a39e` only.

## Self-Check: PASSED

- FOUND: research/phase2/alignment.py, research/phase2/tests/test_alignment.py
- FOUND commits (ancestors of HEAD): 57d1dc9, 030468c, b91a39e
- STATE.md, ROADMAP.md and all frozen paths untouched (diff against the base touches only the two plan files before this SUMMARY)
