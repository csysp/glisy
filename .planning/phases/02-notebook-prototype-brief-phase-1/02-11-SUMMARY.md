---
phase: 02-notebook-prototype-brief-phase-1
plan: 11
subsystem: research-variants
tags: [research, variants, notebook, robustness]
status: complete

requires:
  - phase: 02-notebook-prototype-brief-phase-1
    provides: plan 02-06 formula package research/phase1/liqindex (stage seams stage_one_fn, stage_two_fn), 02-08 goldens and the synthetic tier, 02-05 methodology file, 02-04 pre-registered grid, 02-02 and 02-03 inputs files
provides:
  - research/phase1/variant_grid.py (VARIANT_IDS, run_variant, variant_metrics, variant_params, NotRun, plain and percentile stage kernels)
  - notebook 02_variants (executed offline) and research/phase1/results/02_variants.json (all 29 pre-registered ids)
  - test_variant_grid.py (30 tests; V-18)
affects: [02-13, 02-14, 02-15]

actuals:
  tokens: 17991   # chars/4 over variant_grid.py, 02_variants.cells.py and test_variant_grid.py (71,966 characters); the generated .ipynb and .json are not counted
  tasks: 3
  commits: 4      # measured: git rev-list --count plan_head_before..plan_head_after; the SUMMARY commit follows and is not counted
plan_head_before: ce393d5a4b7daeff5088a766406f000895b2eff0
plan_head_after: c78cc64e6c03986da739712b9a4169471e08dbe3

tech-stack:
  added: []
  patterns:
    - variants are stage-function substitutes, deep-copied parameter edits or transformed copies of the observations; nothing in liqindex, methodology/ or preregistered.toml is written
    - one registry of runners checked against the pre-registered grid at import time
    - notebook cells write each output with one stdout write so the stored notebook is byte-identical on re-execution

key-files:
  created:
    - research/phase1/variant_grid.py
    - research/phase1/notebooks/02_variants.cells.py
    - research/phase1/notebooks/02_variants.ipynb
    - research/phase1/results/02_variants.json
    - research/phase1/tests/test_variant_grid.py
  modified: []

key-decisions:
  - "None taken. Every variant is reported and not adopted (D-05); K24, K26, K27, K30 and K33 are untouched and K33 is named as still open in the Japan M2 reading."

requirements-completed: []

duration: about 12 min
completed: 2026-11-18
---

# Phase 2 Plan 11: Pre-registered variant grid Summary

All 29 pre-registered variant ids are reported from one executed notebook: 11 are the frozen run, 18 alternatives ran (none "not run"), and no variant is adopted. The 18 alternatives differ from the frozen headline by between 0 and 14.7 score points on average over the common months; the methodology file, its hash, `liqindex/` and `preregistered.toml` are unchanged.

## What was built

**Task 1 (tracer), commit 5ba4ec2.** `variant_grid.py` with `VARIANT_IDS` read from `[[variants.grid]]`, `run_variant` (frozen ids and `growth_6m` on a deep copy of the parameters) and `variant_metrics`; notebook `02_variants` with one variant; `results/02_variants.json`; five tests. Tracer gate: the verify commands were re-run after the commit, the notebook and results were byte-identical on re-execution, and `git diff HEAD` on `methodology/`, `preregistered.toml` and `liqindex/` was empty.

**Task 2 (TDD), commits 5e51f1a (RED) and c6c4d4a (GREEN).** A runner for each of the other 28 ids and 18 further tests (23 passing). Variants enter `compute_monthly` only through its seams:

| Mechanism | Variants |
|---|---|
| `stage_one_fn` and `stage_two_fn` substitutes | `norm_plain_z`, `norm_percentile` |
| deep-copied parameters | `window_60`, `window_180`, `growth_6m`, `growth_12m`, `growth_3m`, `weights_45_35_20`, `weights_equal`, `split_us_only`, `split_dollar_sum` (an extra aggregate `FR`), `clip_none` (clip set to infinity), `dollar_fed_broad` (one dollar-index member, DTWEXBGS, exponent 1) |
| transformed copy of the observations | `jp_m2_no_splice`, `cn_assets_bis_spliced`, `stocks_two_month_mean`, `rrp_opday_average` (with `us_on_rrp` read as a native monthly value) |
| exported stage kernels, one window at a time | `window_expanding` |

`run_variant` returns a `NotRun(variant_id, reason)` marker when a needed input is absent (`dollar_fed_broad` on the synthetic tier, whose reason quotes the FRED evidence line for DTWEXBGS). The seam for `window_expanding` is missing in `liqindex` (the window length is one constant per call), so it is composed in `variant_grid.py` from the exported `stages.stage_one` and `stages.stage_two` and written back to the frame with the same derivation of score, bands, `official` and weight-variant columns as `compute_monthly`; at 2013-12 (120 values) it equals the frozen run exactly (tested). The percentile variant needs a headline of 100 times a mid-rank rather than 100 Phi(Z), so its frame is re-scored from its `Z` columns after `compute_monthly` (also tested against a hand computation).

**Task 3, commit c78cc64.** The notebook runs all 11 families (one code cell and one reading cell each), a summary cell (ids equal the grid in order, parameters and observations unchanged, methodology digest re-checked, ranking by mean absolute headline difference), the canonical sources cell and the results cell. V-18 tests added.

## Results (current vintage; history end 2026-09; frozen run N = 153, 2014-01 to 2026-09, `tv` 0.291, r(z1, z2) 0.737, band shares 36/24/26/2/12 percent)

Mean and maximum absolute headline difference are in score points on the common months; N is the number of common months.

| Variant | Own span (N) | Common N | Mean / max | Band changes | `tv` (own span) |
|---|---|---|---|---|---|
| `growth_3m` | 2013-03 to 2026-09 (163) | 153 | 14.7 / 63.9 | 48.4% | 0.175 |
| `window_60` | 2008-12 to 2026-09 (214) | 153 | 9.69 / 28.6 | 37.3% | 0.114 |
| `split_us_only` | 153 | 153 | 7.60 / 27.7 | 34.0% | 0.246 |
| `window_expanding` | 153 | 153 | 7.45 / 36.0 | 28.1% | 0.402 |
| `growth_12m` | 153 | 153 | 7.08 / 24.3 | 30.7% | 0.311 |
| `split_dollar_sum` | 153 | 153 | 6.81 / 27.5 | 24.2% | 0.232 |
| `growth_6m` | 2013-06 to 2026-09 (160) | 153 | 6.14 / 29.1 | 24.2% | 0.234 |
| `window_180` | 2018-12 to 2026-09 (94) | 94 | 5.70 / 16.4 | 22.3% | 0.350 |
| `norm_plain_z` | 153 | 153 | 4.47 / 27.1 | 13.7% | 0.304 |
| `norm_percentile` | 153 | 153 | 3.58 / 12.1 | 11.1% | 0.311 |
| `weights_equal` | 153 | 153 | 2.91 / 11.6 | 14.4% | 0.265 |
| `dollar_fed_broad` | 2016-12 to 2026-09 (118) | 118 | 1.99 / 8.70 | 11.0% | 0.259 |
| `stocks_two_month_mean` | 153 | 153 | 1.93 / 10.3 | 12.4% | 0.304 |
| `weights_45_35_20` | 153 | 153 | 1.64 / 6.74 | 7.8% | 0.317 |
| `rrp_opday_average` (K40) | 153 | 153 | 0.35 / 1.69 | 1.3% | 0.298 |
| `clip_none` | 153 | 153 | 0.00998 / 0.495 | 0.0% | 0.291 |
| `cn_assets_bis_spliced` (K40) | 153 | 153 | 1.24e-05 / 7.84e-05 | 0.0% | 0.291 |
| `jp_m2_no_splice` (K40) | 2014-03 to 2026-09 (151) | 151 | 0 / 0 | 0.0% | 0.299 |

What the grid shows, as the notebook reads it (cells c03 to c25): the growth horizon, the window length and the pillar-1 split change the headline by 6 to 15 points on average and the band in a quarter to a half of the months; the weights, the normalisation and the month-end-stock choices by 1.6 to 4.5 points; the clip and the three K40 data-source variants by less than 0.4 points. The Japan splice changes nothing on the 151 common months (every window ending 2014-03 or later starts after the three affected growth months) and only removes the first two prints. No alternative brings the shares near 16/15/38/15/16; the smallest `tv` values (0.114 and 0.175) are on spans of 214 and 163 months, not the frozen 153, and are reported as found, not as a reason to choose them.

Slowest variant run time: `stocks_two_month_mean`, about 0.2 s (`window_expanding` 0.18 s, `norm_percentile` 0.17 s); the whole grid takes a few seconds. The re-execution test takes about 5 s.

## Readings where the definition left a detail open (recorded in the variant's `note` in the results; none adopted)

- `norm_percentile`: pillar z is the centred mid-rank p - 0.5; headline is 100 times the mid-rank percentile of C(t) among the window's C; no clip; `med` and `mad` columns are NaN.
- `norm_plain_z`: the `med` and `mad` columns hold the window mean and standard deviation.
- `rrp_opday_average`: a month with no overnight operation counts as zero take-up; otherwise the mean of the operation-day totals. 2003-01 is such a month.
- `stocks_two_month_mean`: the previous month-end comes from the inputs files; 2002-12 exists for `jp_boj_assets` and `cn_pboc_assets`, `ea_m2` starts earlier, but `cn_m2` starts 2003-01, so its 2003-01 value is missing (the plan allowed this). The first print is unchanged (2014-01).
- `dollar_fed_broad`: the input file exists, so the variant ran; the 15-day month rule of the frozen dollar index is applied to DTWEXBGS.
- `window_expanding`: windows from `calendar.growth_start` (2004-01) to t with at least `calendar.min_periods` (120) values; a window with a missing value gives no print.

## Deviations from Plan

**1. [Interpretation] What counts as a print month.** The plan asks for "own span" metrics without defining the span for variants whose first scored month differs from the frozen one. A variant's own span is every month with a score, except that a `calendar.warmup_months` month that is the variant's first scored month is dropped (so the frozen span is its 153 official prints, and `window_60` has prints from 2008-12). Common months are the months in both spans. Stated in the module docstring and the notebook's first cell. `tv` of runs with different spans is therefore not like-for-like, and the notebook says so.

**2. [Finding, no action] Shorter growth lags have earlier first prints.** `growth_6m` and `growth_3m` have own spans from 2013-06 and 2013-03 because they need 6 and 3 months of history, not 12; the comparison with the frozen run is on the 153 common months.

**3. [Finding, no action] `dollar_fed_broad` first print is 2016-12, not 2017-01.** DTWEXBGS starts 2006-01, so growth starts 2007-01 and the first 120-month window ends 2016-12. The pre-registered text says "from 2017-01". The file was not edited (D-05, D-30); the notebook states the discrepancy, and 2016-12 is counted as a print because it is not in the frozen warm-up list.

**4. [Scope] `variant_grid.py` changed again in Task 3.** Only the table formatting (three significant figures, wider columns so values such as 1.24e-05 are readable). It is not in Task 3's `files_modified` list but is one of the plan's five files overall.

**5. [Process] TDD evidence.** Task 2: the RED run (commit 5e51f1a) was 18 failed, 5 passed; the 18 failures were `NotImplementedError` from `run_variant` or a missing stage function or constant, not the planned assertions (the features did not exist yet). The `gsd_run check tdd-red-evidence` classifier was not run (pytest output is not one of its listed report formats). GREEN: 23 passed after fixing one wrong month in my own RRP test (2021-06 is past the 2016-12 frame end). Task 3: the V-18 tests were written after the notebook run, so there is no red run for them; their teeth are the planted-damage test (seven damaged results objects fail, an allowed not-run entry passes) and a fresh-run reproduction of four recorded variants.

**6. [Process] Notebook output determinism.** A first version printed with several `print` arguments; re-execution split a stream output across two chunks once. Cells now write each output with one `sys.stdout.write`; three consecutive re-executions were byte-identical. `nbrun.print_hashes()` (first cell, two `print` calls) is the framework's own and was not changed.

**7. [Dependency note] History end.** This plan depends only on 02-08, so the history end is `pipeline.last_complete_month` (2026-09, 153 official prints). If 02-09 defines the history end differently, 02-13 should re-run this notebook; it takes seconds.

Total deviations: 0 auto-fixed bugs; 3 interpretations or findings, 1 scope note, 2 process notes. Impact: none on the methodology or other plans.

## Verification run

All in this worktree with `uv run --group research`:
- `nbrun.py` on `02_variants.cells.py`: exit 0, no Traceback; re-execution byte-identical (also asserted by the slow test, three runs).
- `pytest research/phase1/tests/test_variant_grid.py research/phase1/tests/test_guards_phase1.py research/phase1/tests/test_methodology_hash.py -q`: 66 passed (test_variant_grid alone: 30 passed).
- Whole fast suite `pytest -q -m "not slow"`: 784 passed, 2 deselected; `scrub_check.py`: 855 files, 0 hits.
- Acceptance: `grep -c '"growth_6m"'` on the results file 2 (at least 1); `len(variant_grid.VARIANT_IDS)` 29; `len(results['values']['variants']['value'])` 29; `grep -c 'not adopted'` on the cells file 3; `git diff --stat HEAD -- methodology/ research/phase1/preregistered.toml research/phase1/liqindex/` empty.
- Plan verification: `pytest test_variant_grid.py test_methodology_hash.py` exits 0; the guarded paths show no diff.
- Not run: Python 3.12 or 3.14 (the research group is 3.13); no mutation run on `variant_grid.py`; no network was used.

## Known Stubs

None.

## Threat Flags

None. T-2-27 (a variant silently adopted or a parameter tuned) is mitigated as planned: deep-copied parameters and stage seams only, `liqindex/`, `methodology/` and `preregistered.toml` show no diff, the methodology hash is re-checked after the grid in both the notebook and a test, the grid ids are pinned to the pre-registered list in the module (an import-time check) and in V-18, and every entry carries `adopted: false`.

## Things the next plans should know

- `variant_grid.run_variant(id, obs, params, end=...)` and `variant_grid.variant_params(id, params)` are importable for 02-13 and 02-14; `results/02_variants.json` holds `variants` (29 entries, keys sorted as the nbrun writer sorts them), `frozen`, `end_month`, `ranking_mean_abs_headline_diff` and `methodology_unchanged`.
- A variant's own span depends on the warm-up rule above; the G2 write-up should say "N" with each number.
- K33 (Japan M2 2003) remains open for the owner; this plan shows the no-splice choice has no effect on the 151 common months.

## Self-Check: PASSED

Files found: research/phase1/variant_grid.py, research/phase1/notebooks/02_variants.cells.py, research/phase1/notebooks/02_variants.ipynb, research/phase1/results/02_variants.json, research/phase1/tests/test_variant_grid.py. Commits 5ba4ec2, 5e51f1a, c6c4d4a and c78cc64 are ancestors of HEAD. STATE.md and ROADMAP.md untouched.
