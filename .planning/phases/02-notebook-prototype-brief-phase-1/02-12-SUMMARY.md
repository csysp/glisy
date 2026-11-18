---
phase: 02-notebook-prototype-brief-phase-1
plan: 12
subsystem: research-diagnostics
tags: [research, diagnostics, notebook, pitfalls, g2]
status: complete

requires:
  - phase: 02-notebook-prototype-brief-phase-1
    provides: plan 02-06 formula package research/phase1/liqindex (compute_monthly, stages) and plan 02-08 goldens and oracle agreement
  - phase: 02-notebook-prototype-brief-phase-1
    provides: plan 02-04 preregistered.toml ([diagnostics.*] definitions and thresholds), plan 02-01 nbrun (print_hashes, Results)
provides:
  - research/phase1/diagnostics.py (eleven public diagnostic functions plus print_windows, wednesdays_in_month, m2_six_month_leg, read_m2cds_fixture)
  - notebook 03_diagnostics (cells file and executed ipynb) and results/03_diagnostics.json (14 values named after the [diagnostics.*] tables)
  - research/phase1/tests/test_diagnostics.py (33 tests, one of them slow)
affects: [02-13, 02-14, 02-15]

actuals:
  tokens: 20435   # chars/4 over diagnostics.py, test_diagnostics.py and 03_diagnostics.cells.py (81,740 characters); the generated notebook and results JSON are not counted
  tasks: 3
  commits: 4      # measured: git rev-list --count plan_head_before..plan_head_after; the SUMMARY commit follows and is not counted
plan_head_before: ce393d5a4b7daeff5088a766406f000895b2eff0
plan_head_after: 30d0c43f558f4386f9b03849aa80cd01dc6d29ef

tech-stack:
  added: []
  patterns:
    - window-based diagnostics rebuild the pipeline's windows from the pillar signals and call stages.stage_one and stages.stage_two, so they measure the standardisation the index uses
    - a variant of the pipeline (headline without China, Japan counterfactual) runs on a deep-copied params dict or a copied observation frame; the caller's inputs are never changed
    - every recorded value carries the id of the code cell that recorded it, and a test checks that the id is that cell

key-files:
  created:
    - research/phase1/diagnostics.py
    - research/phase1/notebooks/03_diagnostics.cells.py
    - research/phase1/notebooks/03_diagnostics.ipynb
    - research/phase1/results/03_diagnostics.json
    - research/phase1/tests/test_diagnostics.py
  modified: []

key-decisions:
  - "China contributions are reported as an exact additive (LMDI) split of the log growth so they sum to g(M) and g(R); the pre-registered share(t-12) times g_j is recorded beside it with its gap"
  - "legacy_level_check takes a skip list; the notebook skips docs/PROTOTYPE.md so a document built from these results cannot feed back into the search"

requirements-completed: []

coverage:
  - id: D1
    description: "Effective weights, MAD floor, clip share, robust-to-plain ratio and weight sensitivity measured from the pipeline's own windows on the recorded inputs and reported from an executed notebook"
    verification:
      - kind: unit
        ref: "research/phase1/tests/test_diagnostics.py (effective weights, mad_floor, clip_share, robust_plain_ratio, weight_sensitivity tests)"
        status: pass
      - kind: other
        ref: "uv run --group research python -I research/phase1/nbrun.py research/phase1/notebooks/03_diagnostics.cells.py research/phase1/notebooks/03_diagnostics.ipynb"
        status: pass
    human_judgment: false
  - id: D2
    description: "China dominance and the headline without China, seasonality of the six-month M2 leg, five-Wednesday effect and the Japan M2 definition step"
    verification:
      - kind: unit
        ref: "research/phase1/tests/test_diagnostics.py (china, seasonality, five_wednesday, japan tests)"
        status: pass
    human_judgment: true
    rationale: "Whether these sensitivities matter for the method is the owner's reading at G2; the tests pin the arithmetic only"
  - id: D3
    description: "Growth steps around the euro area enlargements, the US M2 reclassification, the China M2 definition changes, the PBOC net basis and the August 2021 SDR allocation, reported with no adjustment"
    verification:
      - kind: unit
        ref: "research/phase1/tests/test_diagnostics.py::test_the_steps_entry_covers_the_four_families_and_quotes_the_census_definition_notes"
        status: pass
    human_judgment: true
    rationale: "Attributing a change to a definition change or to economics is an interpretation, not an assertion a test can make"
  - id: D4
    description: "Legacy dollar-index level check attempted only from repository files; recorded as not run with the reason"
    verification:
      - kind: unit
        ref: "research/phase1/tests/test_diagnostics.py (legacy check tests, planted trees)"
        status: pass
    human_judgment: false
  - id: D5
    description: "Every pre-registered [diagnostics.*] name reported or pointed to; every finding cites its cell and states numbers that match the results"
    verification:
      - kind: unit
        ref: "research/phase1/tests/test_diagnostics.py::test_every_preregistered_diagnostic_is_reported_or_points_to_its_notebook"
        status: pass
      - kind: unit
        ref: "research/phase1/tests/test_diagnostics.py::test_every_finding_cites_a_cell_that_exists_and_states_numbers_that_match_the_results"
        status: pass
    human_judgment: false

duration: about 1h
completed: 2026-11-18
---

# Phase 2 Plan 12: Pre-registered diagnostics Summary

Eleven pre-registered diagnostics are measured on the recorded inputs at current vintage from an executed notebook (`03_diagnostics`, 14 values in the results file); on the frozen method the effective pillar weights are about 51/38/11 rather than 40/35/25 and China M2 is the largest contributor to `g(M)` in 90 percent of print months. Nothing is applied to the index.

## What was built

**Task 1 (tracer), commit 0c77e84.** `diagnostics.effective_weights` and the shared `print_windows`: for each print window `EW_i = w_i cov(z_i, C) / var(C)` over the 120 in-window values (population moments), with `z` and `C` taken from `stages.stage_one` and `stages.stage_two` on the same windows the pipeline uses. The notebook (hashes, frozen run, effective-weights cell, canonical sources cell, results write) was built and executed with nbrun; four tests. Tracer gate: auto mode, `<verify>` re-run end to end (notebook rebuilt byte-identically, tests pass) before expansion.

**Task 2, commits 6f2231a (RED) and 145ffff (GREEN).** The other ten functions and helpers: `mad_floor`, `clip_share`, `robust_plain_ratio`, `weight_sensitivity`, `china_dominance`, `seasonality_r2` (with `m2_six_month_leg`), `growth_steps`, `five_wednesday_effect` (with `wednesdays_in_month`), `japan_m2_step` (with `read_m2cds_fixture`), `legacy_level_check`. Sixteen tests on synthetic data, each against an independent reference (plain loops for windows, hand arithmetic for the Japan counterfactual and the Wednesday classes, a planted outlier, a planted constant window, a planted pure month-of-year pattern, planted trees for the legacy search).

**Task 3, commit 30d0c43.** One notebook cell per diagnostic, pointer records for `distortion_2020`, `sanity_episodes` (notebook `01_history`) and `mode_errors` (notebook `04_modes`), eight markdown findings that cite their cells, and the coverage tests: every `[diagnostics.*]` name has a value or a pointer, the steps entry covers all four families with the census definition notes, thresholds come from the pre-registered file, the notebook is executed with no errors, every recorded value names the code cell that recorded it, finding text agrees with the results, and a slow test shows re-execution reproduces the committed notebook and results byte for byte.

## Results (all current vintage; numbers are in `research/phase1/results/03_diagnostics.json`, each with its cell)

| Diagnostic (cell) | Result |
|---|---|
| Effective weights (c04), 153 print windows 2014-01 to 2026-09 | mean 0.510, 0.384, 0.106 against nominal 0.40, 0.35, 0.25; pillar 1 range 0.440 to 0.610, pillar 2 0.302 to 0.458, pillar 3 -0.021 to 0.180; shares sum to 1 (3.3e-16) |
| MAD floor (c07) | smallest 1.4826 MAD 0.0448, 0.0096, 0.0648; none below the 0.002 flag, none zero |
| Clip share (c08) | z_i(t) at the clip in 5.2, 3.9, 0 percent of print months; |Z(t)| = 3 in 8 of 153; in-window z clipped 6.0, 4.0, 0.6 percent |
| China dominance (c11) | China M2 43.1 percent of M on average, largest absolute contributor to g(M) in 90.2 percent of prints; PBOC 36.6 percent of R, 21.9 percent of mean g(R); headline without China differs by 12.8 points on average (max 43.7 in 2016-07), 34.0 percent of prints in a different band, last print 38.9 against 29.7 |
| Seasonality (c14) | month of year explains 29.5 (Japan), 19.9 (China), 4.2 (US), 1.9 (euro area) percent of the six-month leg variance; China January effect +0.0120, February +0.0096 |
| Steps (c17) | euro area M2 no step; weekly Eurosystem assets large in 2015-01 (z 5.36) and 2026-01 (z 4.48), not in 2023-01; US M2 +0.063, +0.038, +0.019, +0.008 over 2020-04 to 2020-07; China M2 +0.0367 (2011-10, z 3.05) and +0.0179 (2018-01, z 0.95); PBOC assets +0.0132 (2017-01) and -0.0027 (2021-08), neither stands out |
| Robust-to-plain ratio (c20) | mean 0.593, 0.809, 0.957 |
| Weight sensitivity (c21) | 33 of 153 print months (21.6 percent) |
| Five-Wednesday effect (c22) | sd of month-to-month log change of F 0.0608 (99 months) against 0.0263 (185) for all months; 0.0398 (54) against 0.0216 (99) from 2013-12 |
| Japan M2 step (c25) | 2003-04 ratio of the two BOJ definitions 0.995778; effect on g(M) -0.000516, -0.000512, -0.000508 at 2004-01 to 2004-03, about 4 percent of the first print window's pillar-2 scale (0.01325) |
| Legacy level check (c28) | not run: no repository sentence pairs 101.88 or 103.41 with a day-level date |

## Deviations from Plan

**1. [Interpretation] China contributions are an exact additive split, not the plain product.** The plan asks that contributions sum to `g(M)` and `g(R)` within 1e-12 and the pre-registered wording is `share(t-12) * g_j`. The two cannot both hold: `g` is the log of a sum, and the share-weighted sum of the terms' own log growth differs from it (largest gap in the real data 0.0030 for M and 0.0166 for R). `contribution` is therefore an exact logarithmic-mean (LMDI) split per growth leg, summing to `g` within 5e-16 on the real data and 1e-12 in the test; `simple_contribution` is `share(t-12) * g_j` as pre-registered, and its largest gap is recorded as `simple_wording_max_abs_gap`. G2 should know which of the two a "China share of growth" statement uses; the findings use the exact split.

**2. [Interpretation] Japan scale windows.** "Pillar-2 scale of the first print windows" is reported for the windows ending 2013-12, 2014-01, 2014-02 and 2014-03, with the ratio against each and a membership flag. The window ending 2014-01 starts at 2004-02, so it holds only two of the three affected months; the warm-up window ending 2013-12 holds all three. The findings quote the 2014-01 scale as the first print window.

**3. [Interpretation] The legacy search has a skip list and the recorded result omits the file count.** `docs/PROTOTYPE.md` (written by plan 02-14 from these results) is skipped and `files_searched` is not recorded, so adding documents later does not change the notebook's bytes. The list of undated mentions (11 mentions in 3 files today) does depend on repository text: if a later plan writes 101.88 or 103.41 into `docs/DECISIONS.md` or `docs/SOURCES.md`, re-executing the notebook changes that list and the slow re-execution test fails until the results file is regenerated.

**4. [Process] RED evidence.** The RED commit (6f2231a) fails 16 of 20 tests with `AttributeError: module 'diagnostics' has no attribute ...`: the target functions do not exist yet, which is the intended reason but is a missing-symbol failure, not an assertion on behaviour. The red-evidence classifier (`gsd_run check tdd-red-evidence`) was not run. All 16 passed on the first GREEN run, so the evidence that the tests can fail is the planted-data design (independent references, planted outlier and constant window, planted legacy trees), not a red run against a wrong implementation.

**5. [Process] Plan commit ledger.** The `gsd-plan-head-before` ledger file under the git directory could not be written (the worktree guard refuses commands that name the git directory). `commits` is measured against the base SHA given in the dispatch (`ce393d5...`), which is the same value.

Otherwise the plan executed as written. `methodology/`, `research/phase1/liqindex/` and `research/phase1/preregistered.toml` are unchanged (`git diff --stat HEAD` over them prints nothing). STATE.md and ROADMAP.md are untouched (the orchestrator owns them). Nothing pushed; no network; no returns data.

## Things the next plans should know

- `diag["..."]` thresholds and month lists are read from `preregistered.toml` in the notebook; the functions take them as arguments.
- Plan 02-14 can cite `research/phase1/results/03_diagnostics.json` by key and cell. Keys: `effective_weights`, `mad_floor`, `clip_share`, `china_dominance`, `seasonality`, `steps`, `robust_plain_ratio`, `weight_sensitivity`, `five_wednesday_effect`, `japan_m2_step`, `legacy_level_check`, and pointers `distortion_2020`, `sanity_episodes` (to `01_history`) and `mode_errors` (to `04_modes`). The pointers assume those two notebook names; if plan 02-09 or 02-10 chose different names, the `reported_in` strings need updating (and the coverage test's `POINTERS` constant).
- The effective-weight result (pillar 3 carries about 0.11 against a nominal 0.25) and the China sensitivity (34 percent of print months change band without China) are the two measurements most likely to matter to the owner at G2; both are reported, neither is a reason to change anything in this phase (D-05).
- The five-Wednesday cause is not examined: F is a monthly mean of Wednesday values, so 4 against 5 Wednesdays changes the averaging window and the data it contains; whether that is noise or a level effect was not separated.
- The weekly Eurosystem assets changes in 2015-01 and 2026-01 cannot be attributed to the enlargements from this data (no break flags in the ECB series).

## Known Stubs

None.

## Threat Flags

None. T-2-28 (a diagnostic threshold acting as a hidden adjustment) is mitigated as planned: thresholds are read from the pre-registered file and only label results, no cell writes into `params`, the methodology hash in the results file equals the file's hash, `git diff` over the formula, methodology and pre-registered file is empty, and each function is tested on synthetic data.

## Verification run

All run in this worktree with `uv run --group research`:
- `python -I research/phase1/nbrun.py research/phase1/notebooks/03_diagnostics.cells.py research/phase1/notebooks/03_diagnostics.ipynb`: exit 0, no "Traceback" or "CellExecutionError"; reruns are byte-identical.
- `pytest research/phase1/tests/test_diagnostics.py research/phase1/tests/test_guards_phase1.py -q`: 49 passed (including the slow re-execution test).
- Whole fast suite `pytest -q -m "not slow"`: 782 passed, 2 deselected. `scrub_check.py`: 855 files, 0 hits.
- Acceptance: `grep -c '"effective_weights"'`, `'"legacy_level_check"'`, `'"china_dominance"'` on the results file each print 1; `grep -c '^def ' diagnostics.py` prints 29; `grep -c deepcopy diagnostics.py` prints 1; `git diff --stat HEAD -- methodology/ research/phase1/liqindex/ research/phase1/preregistered.toml` prints nothing.
- Not run: Python 3.12 or 3.14 (the research group's interpreter is 3.13); no mutation run on `diagnostics.py`.

## Self-Check: PASSED

Files found: research/phase1/diagnostics.py, research/phase1/notebooks/03_diagnostics.cells.py, research/phase1/notebooks/03_diagnostics.ipynb, research/phase1/results/03_diagnostics.json, research/phase1/tests/test_diagnostics.py. Commits 0c77e84, 6f2231a, 145ffff and 30d0c43 are ancestors of HEAD. STATE.md and ROADMAP.md untouched.
