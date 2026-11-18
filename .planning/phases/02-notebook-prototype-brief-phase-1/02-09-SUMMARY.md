---
phase: 02-notebook-prototype-brief-phase-1
plan: 09
subsystem: research-history
tags: [research, notebook, calibration, real-data, g2-triggers, bands, correlations, 2020-distortion]
status: complete

requires:
  - phase: 02-notebook-prototype-brief-phase-1
    provides: plan 02-04 pre-registered rules, 02-06 formula package, 02-07 oracle, 02-08 reconciled formula and oracle, notebook runner nbrun.py
provides:
  - research/phase1/notebooks/00_calibration.{cells.py,ipynb} and results/calibration.json (real-pipeline calibration of the band trigger, synthetic data only)
  - research/phase1/notebooks/01_history.{cells.py,ipynb} and results/01_history.json (first real history of GLI v1.0 and the G2 measurements, current vintage)
  - research/phase1/history_measures.py (band_indicators, distortion_2020, episode_summary, working_readings_check)
  - docs/prototype/gli_history.svg and docs/prototype/pillars.svg
  - tests test_calibration_result, test_history_results, test_real_second_route
affects: [02-13, 02-14, 02-15]

actuals:
  tokens: 18500   # chars/4 over history_measures.py, both cells files and the three test files (74,122 characters); the executed notebooks, results JSON and SVG charts are generated and not counted
  tasks: 3
  commits: 4      # measured: git rev-list --count plan_head_before..plan_head_after; the SUMMARY commit follows and is not counted
plan_head_before: ce393d5a4b7daeff5088a766406f000895b2eff0
plan_head_after: 06357d4f500ea965eec1dcce327a5a32fc3a81eb

key-files:
  created:
    - research/phase1/history_measures.py
    - research/phase1/notebooks/00_calibration.cells.py
    - research/phase1/notebooks/00_calibration.ipynb
    - research/phase1/notebooks/01_history.cells.py
    - research/phase1/notebooks/01_history.ipynb
    - research/phase1/results/calibration.json
    - research/phase1/results/01_history.json
    - docs/prototype/gli_history.svg
    - docs/prototype/pillars.svg
    - research/phase1/tests/test_calibration_result.py
    - research/phase1/tests/test_history_results.py
    - research/phase1/tests/test_real_second_route.py
  modified: []

key-decisions:
  - "No decision taken. The pre-registered rule was applied mechanically: calibration selected `primary` (max_count 99 of 2000), the band trigger is MET under it, the correlation trigger is NOT met. Both are results for the owner at G2, not recommendations."

requirements-completed: []

duration: about 2 h (the calibration notebook alone ran 6 min 51 s)
completed: 2026-11-18
---

# Phase 2 Plan 09: Band-trigger calibration, first real history and G2 measurements Summary

The pre-registered band trigger was calibrated through the real pipeline first (false-alarm rates 0.057 at rho 0.5 and 0.040 at rho 0.9, both under the 0.09 limit, so the primary rule stands), then GLI v1.0 was computed on the recorded inputs for the first time: 153 official prints, 2014-01 to 2026-09, current vintage. Under the pre-registered rules the band trigger is MET (4 of 2000 surrogate distances at least as large as the observed one) and the correlation trigger is NOT met (r(z1, z2) = 0.737, threshold 0.80). The independent oracle agrees with the formula at three real prints in all 58 columns.

All numbers below come from `research/phase1/results/calibration.json` and `research/phase1/results/01_history.json`, written by executed notebooks (nbrun). Everything is current vintage (D-13). Nothing was applied to the frozen index; the proposals the design report attaches to a met trigger are for the owner at G2.

## What was built

**Task 1 (tracer), commit ee64ba3: calibration, synthetic data only.** `00_calibration` runs `g2stats.calibrate` with `liqindex.pipeline.score_from_signals` (the real two-stage pipeline, not a stand-in) on three independent Gaussian AR(1) columns at rho 0.5 and 0.9: 300 replications, 199 surrogates each, max_count 9, seed 20261118, length 119 + N = 272 (history_end 2026-09, N = 153). All of these numbers are read from `preregistered.toml` by the notebook. The real inputs were read only for `last_complete_month`; no index value existed when this commit was made (`results/01_history.json` did not exist, and the commit order is Task 1 before Task 2).

| rho | rejections / 300 | rate (limit 0.09) |
|---|---|---|
| 0.5 | 17 | 0.0567 |
| 0.9 | 12 | 0.0400 |

`primary_passes` is true, so `on_failure` did not trigger: no fallback rerun, `selected_rule = primary`, `max_count = 99` of 2000 surrogates for the real trigger.

**Task 2, commits 50d4d1d (RED) and d3fcaef (GREEN).** `history_measures.py` and notebook `01_history` (16 cells), `results/01_history.json`, and two deterministic SVG charts. Two runs of the notebook give byte-identical results JSON, notebook and SVGs.

**Task 3, commit 06357d4.** `test_real_second_route.py`: the plain-Python oracle recomputes the real prints 2014-01, 2020-06 and 2026-09 from the long-format real inputs; all 58 columns agree under `compare_rows`. Largest relative difference over the compared cells 1.929e-13 (at 2020-06); 4.099e-14 at the first print, 4.829e-14 at the last. The notebook shows the first print side by side (formula against oracle). A perturbed value (score plus 1e-6, wrong band) is reported, so the agreement is not vacuous.

## Results (current vintage; every number from `results/01_history.json`)

**Band frequencies, N = 153 official prints.** Counts 55 / 37 / 40 / 3 / 18 and shares 0.359 / 0.242 / 0.261 / 0.020 / 0.118 for Crunch / Tightening / Neutral / Expanding / Abundant, against expected 0.16 / 0.15 / 0.38 / 0.15 / 0.16. Total-variation distance 0.2913. Descriptive 95 percent moving-block-bootstrap intervals (block 12; 6 and 24 in the results file): Crunch [0.212, 0.571], Tightening [0.147, 0.353], Neutral [0.103, 0.385], Expanding [0.000, 0.026], Abundant [0.000, 0.295]. These are anti-conservative and never decide the trigger (pre-registered).

**G2 band trigger: MET.** Surrogates of x1..x3 (119 + N = 272 months, 2004-02 to 2026-09) through the full pipeline, 2000 surrogates, seed 20261117, rule `primary`: 4 surrogate distances were at least the observed 0.2913 (met iff at most 99), Monte Carlo p = 0.0025. Surrogate distance quantiles p05 0.0594, p50 0.1310, p95 0.2130. Pre-registered proposal, **for the owner at G2, not applied**: "propose replacing band edges with empirical percentiles". The pipeline run on the unmodified signals reproduces the frame's 153 prints (checked in the notebook and in the test).

**G2 correlation trigger: NOT met.** r(z1, z2) = 0.7373 does not exceed 0.80; 95 percent block-bootstrap interval (block 12, 10000 resamples, seed 20261120) [0.1560, 0.8904], N = 153. The interval is wide and reaches above 0.80; the pre-registered rule is the point estimate. Other pairs: r(x1, x2) from 2004-01 = 0.6557 [0.4948, 0.8570], N = 273; r(z1, z3) = 0.4251 [0.1610, 0.6345]; r(z2, z3) = 0.0806 [-0.4264, 0.4169].

**2020 distortion** (79 prints, 2020-03 to 2026-09; excluded range 2020-03 to 2022-12). Largest share of a window occupied by excluded months 0.2833 (34 of 120). Log ratio of scale (with / without) ranges 0.010 to 0.543 for pillar 1, 0.005 to 0.377 for pillar 2, -0.053 to 0.227 for pillar 3; at the last print 0.503, 0.321, 0.135. Largest absolute headline change 18.76 points at 2021-11. 13 prints would change band under the excluded-window yardsticks (2021-09 to 2022-01, 2023-03, 2025-06, 2025-07, 2025-10, 2026-04, 2026-05, 2026-08, 2026-09). The roll-off around 2030 is not observable (pre-registered wording). Reported, never applied.

**Sanity episodes** (no returns data). 2020-03..2021-12: mean x1 0.251, x2 0.108, x3 0.027; z1 and z2 reach the clip at 3.0; headline mean 92.4, max 99.865. 2022-01..2023-12: mean x1 -0.031, x2 0.054, x3 -0.053; mean z1 -1.26, z2 -1.14; headline mean 12.5. 2025-01..2026-09: mean x1 -0.018, x2 0.057, x3 0.026; headline mean 42.5, range 24.5 to 64.2. The full table is in `sanity_episodes`.

**Other recorded values.** 154 scored months (the warm-up row 2013-12 plus 153 official prints); 21.6 percent of the 153 prints are flagged weight-sensitive (`weight_sensitive_share`, working figure for the D5 variants; the full variant grid is plan 02-11).

**Working-readings check (D-04).** No contradiction of a K38 or K40 reading was found: levels F, R, M, D positive throughout; ON RRP never above Fed assets; no MAD-zero window at either stage; first official print 2014-01, 2013-12 not official, no gap in the prints. Observations the owner should see: (1) China total assets use BIS for 73 months (2002-12 and 2009-01 to 2014-12), and because every window holds 120 months of growth, 143 of the 153 official prints have a window containing a growth month that uses a backfilled level; the first print free of it is 2025-12. (2) The 2003 Japan M2 definition step enters growth at 2004-01 to 2004-03, so it sits in the windows of 2 official prints (2014-01, 2014-02) plus the warm-up row; 2014-03 is the first print without it (K33 stays open). (3) ON RRP stock is zero in 109 months, all before 2013-08 and none of them a print month; zero is a level, not a gap, in the F aggregate. (4) The largest monthly level changes are 2008-10 for F (0.525 log), R (0.102) and D (0.060) and 2020-03 for M (0.027).

## Deviations from Plan

**1. [Interpretation] The two trigger statements are displayed by a code cell, not typed in a markdown cell.** The plan asks for a markdown cell stating each trigger as met or not met with N. The project rule is that no number is typed by hand, so cell c12 builds the statements from the recorded values and shows them as Markdown output (and records them as strings in the results file). The pre-registered wording (`wording_not_met` for a not-met band trigger) is used by the code; the phrase stored as `wording_never` is not written anywhere (test checks the cells file, the notebook and the results file). A static number-free markdown cell (c13) states the limits of the readings.

**2. [Interpretation] The pre-registered excluded range holds 34 months, not 46.** The plan and RESEARCH 6.2 say the excluded share is "up to 46 of 120". The range 2020-03 to 2022-12 inclusive is 34 months, so the largest share is 34/120 = 0.2833. The code applies the pre-registered range as written and the test asserts the share is at most 46/120 (true) and records 34. The figure 46 in the plan text appears to be a miscount (it would be the range to 2023-12); I did not change the range.

**3. [Process] Step 0 (wave-join fast suite and scrub) not run.** The parallel-wave instruction forbids the whole-suite and whole-tree scrub runs in this wave; the orchestrator runs them after merging. I ran only the files this plan names, plus `test_guards_phase1`, `test_prereg_order`, `test_dollar_sign` and `test_import_boundary`.

**4. [TDD] RED for Task 2 was shown by moving the module aside.** `history_measures.py` already existed untracked when the test file was written, so the red run was made with the module temporarily moved away (`ModuleNotFoundError` at collection) and the test file committed alone as the RED commit 50d4d1d. Two assertions in the test file were corrected after the first GREEN run because my test, not the module, was wrong (an empty 140-month fixture that ended before 2020, and a headline-change assertion at a month where both sides clip to the same 99.865). Task 3's tests passed on first run against existing code; their evidence is the planted-perturbation test, not a red run.

**5. [Extra beyond the plan]** Intervals for r(z1, z3) and r(z2, z3) (pre-registered only asks for the point estimates; they use the same block, resamples and seed); `distortion_2020_summary`; `official_prints_touched` in the working-readings check so the warm-up row is not counted as a print.

Otherwise the plan executed as written. No pre-registered rule, seed, count or threshold was changed; no result was re-run to see a different outcome (the calibration ran once; the history notebook was re-run only for chart layout and for one added reporting field, and its numbers did not change between runs).

## Things the owner and the next plans should know

- The band trigger is met under the pre-registered primary rule (p = 0.0025). This is a statistical statement that the realised shares are unlike a stationary phase-randomised version of the same signals; it is not a statement about which edges are right, and the surrogate null keeps the pillars' autocorrelation and cross-correlation but not any nonstationarity (the 2020 to 2021 surge is the clearest candidate). The empirical-percentile proposal is the design report's, recorded, not applied (D-05).
- The windows after 2020 hold the surge, which is what the distortion diagnostic measures; 2023 to 2026 headline values would change band in 13 of 79 prints if the 2020 to 2022 months were left out of the yardsticks. This is a diagnostic, not a methodology change (a change would be GLI v1.1 with full recomputation).
- The correlation interval reaches 0.89, so "not met" at the point estimate is not evidence that the two pillars are far from 0.8.
- Plan 02-13 (real tier) can read `monthly_table` from `results/01_history.json`; plan 02-14 (PROTOTYPE.md) must cite numbers from the results files with their cells, never retype them.
- K24, K26, K27, K30 and K33 are untouched; K38 and K40 appear only as the methodology file's working readings. Nothing in this plan is a recommendation to adopt.

## Known Stubs

None.

## Threat Flags

None. T-2-22 (rule chosen after seeing results) mitigated as planned: the calibration commit ee64ba3 precedes every real index value and `test_prereg_order` passes (11 tests, none skipped). T-2-23: every number is in a results file written by an executed cell and recomputed by `test_history_results` from the committed inputs. T-2-24: nbrun runs with a dead proxy and the notebooks read only repository files.

## Verification run

All run in this worktree with `uv run --group research`:
- Task 1: `nbrun.py 00_calibration` exit 0 (6 min 51 s); `test_calibration_result.py` 5 passed; `grep -c '"selected_rule"'` 1; `grep -c score_from_signals` in the cells file 3 (at least 1); `01_history.json` did not exist at the Task 1 commit.
- Task 2: `nbrun.py 01_history` exit 0 (about 10 s), repeated runs byte-identical; `test_history_results.py`, `test_calibration_result.py`, `test_guards_phase1.py` all passed; `grep -c` of the two trigger keys 2 (at least 2); `grep -c 'current vintage'` 16 in the cells file; `grep -c 'the bands are fine'` in the results file 0; both SVGs non-empty (checked layout from a PNG render of the same code).
- Task 3 and plan gate: `test_real_second_route.py test_history_results.py test_calibration_result.py` 23 passed; `test_prereg_order.py` 11 passed, 0 skipped; `test_guards_phase1.py test_dollar_sign.py test_import_boundary.py` passed.
- Not run: the whole fast suite and the whole-tree scrub (wave rule); Python 3.12 or 3.14; another architecture. The calibration and the trigger use the stdlib random stream, so they do not depend on the numpy release, but I did not test that here. `STATE.md`, `ROADMAP.md`, `methodology/gli-v1.0.toml` and `research/phase1/preregistered.toml` are unchanged; nothing pushed; no network call.

## Self-Check: PASSED

Files found: research/phase1/history_measures.py, notebooks/00_calibration.{cells.py,ipynb}, notebooks/01_history.{cells.py,ipynb}, results/calibration.json, results/01_history.json, docs/prototype/{gli_history,pillars}.svg, tests/test_calibration_result.py, tests/test_history_results.py, tests/test_real_second_route.py. Commits ee64ba3, 50d4d1d, d3fcaef, 06357d4 are ancestors of HEAD.
