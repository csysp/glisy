---
phase: 02-notebook-prototype-brief-phase-1
plan: 12
subsystem: research-diagnostics
tags: [research, diagnostics, notebook, pitfalls, g2-evidence]
status: complete

requires:
  - phase: 02-notebook-prototype-brief-phase-1
    provides: plan 02-06 formula package liqindex, plan 02-08 synthetic goldens and notebook runner conventions, plan 02-04 pre-registered diagnostics
provides:
  - research/phase1/diagnostics.py (eleven pre-registered diagnostic functions plus print_stage, six_month_leg, parse_cds)
  - research/phase1/notebooks/03_diagnostics.{cells.py,ipynb} (executed offline with nbrun, byte-identical on rerun)
  - research/phase1/results/03_diagnostics.json (every [diagnostics.*] name has a value or a pointer)
  - research/phase1/tests/test_diagnostics.py (29 tests)
affects: [02-13, 02-14, 02-15]

actuals:
  tokens: 21100   # chars/4 over the three hand-written files (84,424 characters); the generated .ipynb and results JSON are not counted
  tasks: 3
  commits: 5      # measured: git rev-list --count plan_head_before..plan_head_after; the SUMMARY commit follows and is not counted
plan_head_before: ce393d5a4b7daeff5088a766406f000895b2eff0
plan_head_after: 1e41d2615e6fa2787121e7663bd1b648e5f3715a

tech-stack:
  added: []
  patterns:
    - one function per pre-registered diagnostic, each a pure function of the frozen run's frame, the observations and the parameters
    - a diagnostic that needs a pipeline variant runs the real compute_monthly on a deep copy of the parameters or a copy of the observations
    - a coverage test ties the results file to the pre-registered list, the cell ids to the cells that record them, and the executed notebook to its cells file

key-files:
  created:
    - research/phase1/diagnostics.py
    - research/phase1/notebooks/03_diagnostics.cells.py
    - research/phase1/notebooks/03_diagnostics.ipynb
    - research/phase1/results/03_diagnostics.json
    - research/phase1/tests/test_diagnostics.py
  modified: []

key-decisions:
  - "Diagnostics are measured on the 153 print windows (windows ending at official months, 2014-01 to 2026-09); the warm-up window ending 2013-12 is not a print and is excluded"
  - "China contributions use an exact leg-by-leg split (start-of-leg share times simple growth, scaled by one factor per leg) so the parts sum to g; the literal pre-registered share(t-12) times own growth is recorded beside it with its residual"
  - "The legacy level check is recorded as not run: no repository text file gives a calendar date in the same sentence as 101.88 or 103.41"

requirements-completed: []

duration: about 60 min
completed: 2026-11-18
---

# Phase 2 Plan 12: Pre-registered diagnostics for gate G2 Summary

Every diagnostic that `preregistered.toml` lists under `[diagnostics.*]`, except the three measured by other plans, is now a unit-tested function and a cell of an executed notebook whose numbers sit in `results/03_diagnostics.json`; nothing is applied to the index and nothing is recommended.

## What was built

- **Task 1 (tracer), commit 4a37c67.** `diagnostics.effective_weights` built on `print_stage`, which re-forms the 120-month print windows exactly as `liqindex.pipeline` does and calls `stages.stage_one` and `stages.stage_two` on them. First version of the `03_diagnostics` notebook (hashes, frozen run on the recorded inputs, effective weights, sources cell) executed with nbrun; first four tests.
- **Task 2, RED 25fed2f, GREEN a2438e6.** Twenty tests written first (all failed with `AttributeError`: the functions did not exist), then the ten remaining functions: `mad_floor`, `clip_share`, `china_dominance`, `seasonality_r2` (with `six_month_leg`), `growth_steps`, `robust_plain_ratio`, `weight_sensitivity`, `five_wednesday_effect`, `japan_m2_step` (with `parse_cds`), `legacy_level_check`. All 24 tests passed on first run after implementation.
- **Task 3, RED 8be995a, GREEN 1e41d26.** Five coverage tests written first (failed: the results file lacked the keys and the notebook did not match its cells file), then the notebook was extended to 28 cells (one markdown and one code cell per diagnostic, a pointer cell and the results writer) and executed. 29 tests pass; `test_guards_phase1.py` passes with the notebook present (21 tests).

## Findings measured on the recorded inputs

All numbers are current vintage, from `research/phase1/results/03_diagnostics.json`; each line of the notebook output cites its cell. The frozen run has 153 official prints, 2014-01 to 2026-09 (history_end 2026-09). These are measurements for G2, not recommendations; none is applied.

| Diagnostic (cell) | Measured |
|---|---|
| Effective weights (c05), nominal 0.40 / 0.35 / 0.25 | mean 0.5103 / 0.3841 / 0.1055; min 0.4396 / 0.3016 / -0.0211; max 0.6098 / 0.4579 / 0.1803; largest abs(sum - 1) 3.3e-16 |
| MAD floor (c07), flag 0.002 | smallest scaled MAD x1 0.04477 (2014-09), x2 0.00961 (2017-09), x3 0.06481 (2025-06), composite 0.57095; 0 of 153 windows below the flag for every pillar and the composite |
| Clip share (c09) | months with abs(z(t)) = 3: pillar 1 8 of 153, pillar 2 6, pillar 3 0; abs(Z(t)) = 3 in 8 of 153; in-window clipped share 0.0596 / 0.0400 / 0.0057, all 0.0351 |
| Robust-to-plain ratio (c11) | mean 0.593 (min 0.315, max 0.922) pillar 1; 0.809 (0.627, 1.075) pillar 2; 0.957 (0.858, 1.087) pillar 3 |
| Weight sensitivity (c13) | 33 of 153 print months flagged (0.216) |
| China dominance (c15) | cn_m2 share of M at 2025 FX: mean 0.431, first print 0.364, last print 0.497; contribution to g(M) mean 0.0397, ratio of sums 0.584. cn_pboc_assets share of R: mean 0.366, first print 0.531, last print 0.393; contribution to g(R) mean 0.0132, ratio of sums 0.219. Headline without China over 153 prints: mean abs difference 12.77, max 43.68 (2016-07), different band in 0.340 of months; band shares frozen / without China: Crunch 0.359 / 0.314, Tightening 0.242 / 0.137, Neutral 0.261 / 0.359, Expanding 0.020 / 0.033, Abundant 0.118 / 0.157 |
| Seasonality of the six-month M2 leg (c17), R2 (null expectation 0.040) | us_m2 0.042, ea_m2 0.019, jp_m2 0.295, cn_m2 0.199; China January mean leg 0.1361 (effect +0.0120 against the all-month mean), February 0.1336 (+0.0096), 23 legs each |
| Steps (c19), largest abs log change in the step month(s) against the median of the other rows within two months | ea_m2: 2015-01 0.0045 vs 0.0081, 2023-01 0.0069 vs 0.0003, 2026-01 0.0004 vs 0.0059. Eurosystem assets weekly: 2015-01 0.0301 vs 0.0073, 2023-01 0.0082 vs 0.0008, 2026-01 0.0253 vs 0.0014. US M2 2020-04 to 2020-07: 0.0628 vs 0.0078. cn_m2: 2011-10 0.0367 vs 0.0104, 2018-01 0.0179 vs 0.0064. cn_pboc_assets: 2017-01 0.0132 vs 0.0098, 2021-08 0.0027 vs 0.0160 |
| Five-Wednesday effect (c21) | sd of monthly log change of F: 0.02628 in 185 four-Wednesday months, 0.06079 in 99 five-Wednesday months (ratio 2.313); the M level as control: 0.00484 / 0.00491 (ratio 1.015) |
| Japan M2 step (c23) | BOJ M2+CDs / M2 at 2003-04 = 6795761 / 6767067 = 1.00424; effect on g(M) -0.00052, -0.00051, -0.00051 at 2004-01 to 2004-03; divided by the pillar-2 scale of the window ending 2014-01 (0.01325): -0.0389, -0.0386, -0.0384; headline difference with the three months on the M2 definition: exactly 0.0 at all 153 prints, no band change |
| Legacy level check (c25) | not run: no repository text file pairs 101.88 or 103.41 with a calendar date in one sentence (D-11); 103.41 appears in `docs/GLI-design-report.md` and both levels in `.planning/research/PITFALLS.md` and `.planning/research/SUMMARY.md`, all without a date |

The definition notes for China M2 (2011-10 housing-fund deposits, 2018-01 money-market-fund method) and the PBOC (2017 net basis, 2021-08 SDR allocation) are quoted in the `steps` entry exactly as `census_pboc.json` recorded them (Chinese text), with an English reading marked as the executor's, not a source statement.

## Deviations from Plan

**1. [Interpretation] China contributions.** The pre-registered text says "level share at t-12 at 2025 FX times its growth". With blended log growth that product does not add up to `g(M)` (the plan's own test requires 1e-12). Contributions are therefore an exact leg-by-leg split: share at the start of each leg (t-6 for the six-month leg, t-12 for the twelve-month leg) times the term's simple growth, scaled by one factor `ln(1+R)/R` per leg. The literal pre-registered product (share at t-12 times the term's own blended growth) is computed too and its residual against `g` is recorded: mean 0.0007 and max abs 0.0032 for M, mean 0.0056 and max abs 0.0296 for R. Max abs decomposition error of the exact split: 4.6e-16 (M) and 4.7e-16 (R). The owner can use either reading; the notebook and results show both.

**2. [Interpretation] "Print windows" and "all windows".** The pre-registered file says "all windows ending at print months" for the MAD floor and "over all windows" for the in-window clip share. Both use the 153 windows ending at official months; the warm-up window ending 2013-12 is excluded. The docstrings and results `note` fields say so.

**3. [Interpretation] Weekly steps.** A weekly change is against the previous recorded observation; the "within two months either side" window is by the calendar month of the date. A monthly change is against the previous calendar month and is missing if either month is missing (no fill).

**4. [Process, TDD evidence] RED was a missing-function failure, and the red-evidence classifier was not run.** `gsd check tdd-red-evidence` has no pytest format. The task 2 RED commit has 20 tests failing with `AttributeError: module 'diagnostics' has no attribute ...` (target tests executed and failed, but on the missing function, not on a planned assertion). The task 3 RED commit has five tests failing on planned assertions (`missing == []` on the results keys, a missing `steps` key, a missing `clip_share` key, a notebook that differs from its cells file). Task 1 is a tracer and its tests were committed with the implementation. Semantic assessment: the task 2 tests had not yet exercised their assertions when committed; they passed on the first run after the code was written, so their evidence is the synthetic-data arithmetic they check (hand-computed windows, identities, planted outliers), not a red run on each assertion. I did not run mutations on the diagnostics.

**5. [Plan ordering, for the owner] Real index values were computed in parallel with the trigger calibration.** D-30 and V-19 say the band-trigger calibration (plan 02-09, `00_calibration`) runs before the first look at real index values. This plan computes the frozen run on the real inputs (it has to) in the same wave as 02-09. The diagnostics here do not use the band-trigger rule, thresholds or surrogates, and none of this plan's results feed them, but the ordering "calibration first" is not enforced between the two parallel plans. No earlier plan had computed a real-input index value (02-08 summary).

**6. [Extra beyond the plan]** A control series (the monthly `M` level) beside `F` in the five-Wednesday cell; a `r2_if_month_of_year_explains_nothing = 11 / (n - 1)` reference value beside each seasonality R2; the counterfactual headline comparison for the Japan step; `max_abs_decomposition_error` and the literal share(t-12) comparison for China. All are measurements, none is applied.

Otherwise the plan executed as written. `STATE.md`, `ROADMAP.md`, `methodology/gli-v1.0.toml`, `research/phase1/preregistered.toml` and `research/phase1/liqindex/` are unchanged (`git diff --stat` against the plan base is empty for them). Nothing pushed; no network call; no returns, price or equity series opened.

## Things the owner may want to weigh at G2 (measurements, not decisions)

- Pillar 3 carries a mean effective weight of 0.1055 against the nominal 0.25 and its minimum is negative (-0.0211), while pillar 1 carries 0.5103 against 0.40.
- Removing China from `M` and `R` and recomputing every stage changes the headline by 12.77 points on average and moves 34 percent of months to another band; China M2 is 49.7 percent of `M` at the last print.
- The robust-to-plain ratio of pillar 1 averages 0.593, so its plain spread is far above its robust spread (heavy tails or outliers in the window).
- Euro area and Eurosystem steps: the euro area M2 step months do not stand out against neighbours at 2015-01 and 2026-01; at 2023-01 the step month's change (0.0069) is large against the neighbour median (0.0003). These are values as recorded, with no break flags in the ECB data.
- The five-Wednesday ratio for `F` (2.31) against the control (1.02) is a measurement of month-to-month spread by Wednesday count; RESEARCH A5 had assumed a move of about 0.1 to 0.3 percent and said a larger one would need a variant.
- The Japan definition step moves `g(M)` by about -0.0005 at 2004-01 to 2004-03, about 4 percent of the pillar-2 scale of the first print window, and leaves every score unchanged in this run.
- Decided: none. K24, K26, K27, K30, K33 untouched; K38 and K40 are not touched by this plan.

## Known Stubs

None. The `distortion_2020`, `sanity_episodes` and `mode_errors` keys are pointers to plans 02-09 and 02-10 by design (the plan says so); their notebooks `01_history` and `04_modes` are produced by those plans, not here.

## Threat Flags

None. T-2-28 (a threshold acting as a hidden adjustment) is mitigated as planned: the flag threshold and month lists are read from `preregistered.toml` in the notebook, `diagnostics.py` returns measurements only, formula and methodology are untouched (git diff empty), and every function has a synthetic-data unit test.

## Verification run

All run in this worktree with `uv run --group research`:
- Notebook: `python -I research/phase1/nbrun.py research/phase1/notebooks/03_diagnostics.cells.py research/phase1/notebooks/03_diagnostics.ipynb` exit 0, no Traceback; run three times, the `.ipynb` (sha256 d0d27d61...) and the results JSON (sha256 0499c5eb...) were byte-identical on the last two runs.
- `pytest research/phase1/tests/test_diagnostics.py research/phase1/tests/test_guards_phase1.py -q`: 50 passed (29 plus 21).
- Acceptance greps: `grep -c '"effective_weights"'`, `'"legacy_level_check"'`, `'"china_dominance"'` on the results file each 1; `grep -c '^def ' diagnostics.py` 28; `grep -c deepcopy diagnostics.py` 1.
- `git diff --stat HEAD -- research/phase1/liqindex/ methodology/ research/phase1/preregistered.toml` printed nothing.
- Tracer gate: the tracer's verify commands (notebook run and tests) were re-run end to end after the full notebook was built and passed.
- Not run: the whole fast suite and the whole-tree scrub check (the orchestrator runs them after merging wave 6); Python 3.12 or 3.14 (the research group's interpreter is 3.13); mutation runs on the diagnostics.
- Unverified: whether the BOJ series `MAM1NAM2M2MO` is unadjusted (it is labelled "M2/Average Amounts Outstanding/Money Stock" with no adjustment tag in the recorded response); the seasonality cell treats all four M2 series as recorded.

## Self-Check: PASSED

Files found: research/phase1/diagnostics.py, research/phase1/notebooks/03_diagnostics.{cells.py,ipynb}, research/phase1/results/03_diagnostics.json, research/phase1/tests/test_diagnostics.py. Commits 4a37c67, 25fed2f, a2438e6, 8be995a, 1e41d26 are in the branch history above the plan base ce393d5. STATE.md and ROADMAP.md untouched.
