---
phase: 02-notebook-prototype-brief-phase-1
plan: 11
subsystem: research-variants
tags: [research, variants, notebook, robustness]
status: complete

requires:
  - phase: 02-notebook-prototype-brief-phase-1
    provides: plan 02-06 formula package (compute_monthly stage seams), 02-02 recorded inputs, 02-03 pre-registered grid and metrics, 02-08 notebook runner conventions
provides:
  - research/phase1/variant_grid.py (VARIANT_IDS, run_variant, variant_metrics, variant_entry, params_for, stage kernels for plain z, percentile and the expanding window)
  - notebook 02_variants (cells file and executed ipynb) and results/02_variants.json (29 variant entries plus the frozen run's metrics)
  - tests/test_variant_grid.py (20 tests, V-18)
affects: [02-12, 02-13, 02-14, 02-15]

requirements-completed: []

actuals:
  tokens: 15223   # chars/4 over variant_grid.py, test_variant_grid.py and 02_variants.cells.py (60,892 characters); the executed ipynb and the results JSON are not counted
  tasks: 3
  commits: 5      # measured: git rev-list --count plan_head_before..plan_head_after; the SUMMARY commit follows and is not counted
plan_head_before: ce393d5a4b7daeff5088a766406f000895b2eff0
plan_head_after: 629a3e160ef65c0e77ad2ed2b542924082a556f5

tech-stack:
  added: []
  patterns:
    - a variant is a deep copy of the parameters, a transformed copy of the observation frame, or substitute stage kernels handed to compute_monthly; liqindex is never edited
    - the results file records, per id, the notebook cell that produced it; a test checks that the cell exists and runs that family
    - timing is measured outside the notebook so the ipynb and the results JSON stay byte-identical on rerun

key-files:
  created:
    - research/phase1/variant_grid.py
    - research/phase1/notebooks/02_variants.cells.py
    - research/phase1/notebooks/02_variants.ipynb
    - research/phase1/results/02_variants.json
    - research/phase1/tests/test_variant_grid.py
  modified: []

key-decisions:
  - "No variant is adopted or recommended; the owner judges at G2 (D-05). No decision of K24, K26, K27, K30 or K33 was taken."
  - "A variant's own span starts at 2014-01 (the pre-registered print span) except window_60 (its first scored month, 2008-12) and dollar_fed_broad (2017-01, as pre-registered)"

duration: about 75 min
completed: 2026-11-18
---

# Phase 2 Plan 11: Pre-registered variant grid against the frozen run Summary

All 29 pre-registered variant ids are reported from an executed notebook: 11 frozen ids point to the one frozen run, 18 variants were run on the recorded inputs and compared with the frozen run on the common months and on their own spans with the pre-registered metrics and N stated, and none was "not run". Nothing is adopted; the methodology file, its hash, the pre-registered file and `liqindex/` are unchanged (checked by hash and by `git diff`).

## What was built

**Task 1 (tracer), commit dac9e5e.** `variant_grid.py` with `VARIANT_IDS` read from `[[variants.grid]]`, `run_variant` (growth_6m and the frozen ids), `variant_metrics`, `frozen_metrics`, `variant_entry`; notebook `02_variants` with the frozen run and growth_6m; `results/02_variants.json`; five tests. The tracer module was cut from a fuller draft so that the next task started from a real RED.

**Task 2, commits cc0337a (RED) and 2f37c8f (GREEN).** 11 new tests failed against the tracer module with `NotImplementedError`; the full runner set made all 16 pass. Mutation spot checks on the finished code (population standard deviation changed to ddof 1, tie weight 0.5 changed to 1.0, window 60 changed to 61, the operation-day minimum count changed back to 4, a zero take-up month changed to 1.0, the previous-month lookup moved back by two months) each made a test fail.

**Task 3, commits aebd523 (RED) and 629a3e1 (GREEN).** Two V-18 tests failed against the one-variant results file; the full notebook (one code cell per family, a reading cell after each citing that cell, a summary table, a closing cell that checks parameters and hash) made all pass.

## Results (current vintage; read from `results/02_variants.json`, cell citations in the file)

History end 2026-09. Frozen run: N 153 prints, 2014-01 to 2026-09, band shares 36/24/26/2/12 percent, total-variation distance 0.291 from 16/15/38/15/16, r(z1, z2) 0.737. Mean and largest absolute headline difference against the frozen run on common months, and share of common months in a different band (N is the common-month count):

| Family | Variant | N own | N common | Mean abs diff | Max abs diff | Different band |
|---|---|---|---|---|---|---|
| normalisation | norm_plain_z | 153 | 153 | 4.471 | 27.056 | 0.137 |
| normalisation | norm_percentile | 153 | 153 | 3.582 | 12.103 | 0.111 |
| window | window_60 | 214 | 153 | 9.688 | 28.639 | 0.373 |
| window | window_180 | 94 | 94 | 5.698 | 16.354 | 0.223 |
| window | window_expanding | 153 | 153 | 7.448 | 36.004 | 0.281 |
| growth | growth_6m | 153 | 153 | 6.145 | 29.098 | 0.242 |
| growth | growth_12m | 153 | 153 | 7.079 | 24.255 | 0.307 |
| growth | growth_3m | 153 | 153 | 14.661 | 63.894 | 0.484 |
| weights | weights_45_35_20 | 153 | 153 | 1.645 | 6.740 | 0.078 |
| weights | weights_equal | 153 | 153 | 2.911 | 11.572 | 0.144 |
| pillar1_split | split_dollar_sum | 153 | 153 | 6.808 | 27.531 | 0.242 |
| pillar1_split | split_us_only | 153 | 153 | 7.599 | 27.693 | 0.340 |
| clip | clip_none | 153 | 153 | 0.010 | 0.495 | 0.000 |
| month_end_stocks | stocks_two_month_mean | 153 | 153 | 1.932 | 10.347 | 0.124 |
| japan_m2_2003 | jp_m2_no_splice | 151 | 151 | 0.000 | 0.000 | 0.000 |
| china_assets | cn_assets_bis_spliced | 153 | 153 | 0.000 | 0.0001 | 0.000 |
| dollar_pillar | dollar_fed_broad | 117 | 117 | 2.000 | 8.701 | 0.111 |
| on_rrp_rule | rrp_opday_average | 153 | 153 | 0.350 | 1.689 | 0.013 |

Band shares, total-variation distance and r(z1, z2) of each variant (on its own span and, with the frozen run's value on the same months, on the common months) are in the notebook output (cells c03 to c23) and the results file. Points worth the owner's attention at G2, stated without recommending anything:

- The three-month growth leg and the window length move the headline most; clip, China BIS, Japan no-splice and the ON RRP operation-day variant move it least.
- Japan without the splice (K33, open) only loses the first two frozen prints (2014-01 and 2014-02); the other 151 prints are identical to the frozen run, because later windows no longer contain 2004-01 to 2004-03.
- window_180 cannot cover 2014 to 2018 and dollar_fed_broad cannot cover 2014 to 2016; N differs from 153 in those rows, so they are compared on the common months.
- Removing the clip hardly changes the headline but raises r(z1, z2) from 0.737 to 0.830.
- On their own spans the variants' total-variation distance from 16/15/38/15/16 runs from 0.114 (window_60, shares 20/19/41/7/12 percent) to 0.402 (window_expanding), against 0.291 for the frozen run; the clip, China BIS, Japan no-splice variants leave it at about the frozen value. These are descriptive; the band verdict is plan 02-09's surrogate test, not this grid.

Run time (measured outside the notebook, so the committed files stay byte-identical): the whole grid takes about 3.7 s; the slowest variant is stocks_two_month_mean at about 0.2 s.

## Deviations from Plan

**1. [Interpretation] Own-span start.** The pre-registered metrics say "the variant's own span" without defining its start. Reading used: scored months from 2014-01 (the pre-registered print span), except window_60 (from its first scored month, 2008-12, as its definition says) and dollar_fed_broad (from 2017-01, as its definition says; its first scored month is 2016-12, which is not counted). Consequence: growth_6m and growth_3m have scored months from 2013-06 and 2013-03 that are not counted; stocks_two_month_mean first scores 2014-01 (not 2013-12) because cn_m2 has no 2002-12 value, so 2003-01 is missing; if the owner wants the other reading (all scored months) the data to redo it are in the notebook.

**2. [Interpretation] Readings from the plan, applied as written.** norm_percentile (centred mid-rank p - 0.5 per pillar, headline 100 times the mid-rank percentile of C(t), no clip; implemented by handing the shared headline function the normal quantile of that percentile, accurate to about 1e-14, so the sub-score columns of this variant are not meaningful), rrp_opday_average (zero take-up for a month without an overnight operation, a month needs one value), window_expanding (windows from 2004-01 to t, at least 120 values, frozen kernels called one window at a time), dollar_fed_broad (monthly mean of DTWEXBGS through a deep-copied dollar-index member list, same 15-day minimum). All are recorded in each variant's `note` in the results file. None is a decision.

**3. [Additions beyond the plan's signatures]** `variant_metrics` takes a keyword `own_from`; `variant_grid` also exports `frozen_metrics`, `variant_entry`, `params_for`, `own_from_for`, `NotRun` and the stage kernels. No seam was missing from `liqindex`, so nothing was composed around the package except the expanding window, which assembles its columns from the exported `stages` functions (the frozen pipeline builds fixed-length windows only).

**4. [Process] Plan commit ledger (protocol 0c).** My attempt to write the per-plan ledger file was refused by the tool harness (a compound command), so `plan_head_before` is the known worktree base commit ce393d5; the commit count is measured from it.

**5. [Scope] Same-wave isolation.** Only the plan's own verify commands were run (`test_variant_grid.py`, `test_guards_phase1.py`, `test_methodology_hash.py`, the notebook). The whole suite and the whole-tree scrub check were not run.

Otherwise the plan executed as written. `STATE.md`, `ROADMAP.md`, `methodology/gli-v1.0.toml` (SHA-256 829b5693...), `research/phase1/preregistered.toml` (SHA-256 67972ef4...) and `liqindex/` are unchanged (`git diff --stat` against the plan base prints nothing). Nothing pushed; no network.

## Not verified

- Only Python 3.13 (the research group's interpreter); no 3.12 or 3.14 run.
- The variant kernels (plain z, mid-rank percentile, expanding window) were checked by unit tests against numpy and hand values and by mutation spot checks, not against the independent plain-Python oracle (the oracle covers the frozen formula only).
- The synthetic-tier unit tests use made-up series; the real-input numbers above are only as good as the inputs files from plans 02-02 and 02-03 and were not cross-checked against a second source here.
- `test_the_grid_ran_without_touching...` compares against HEAD, so it proves the committed tree is unchanged only at the time it is run; the hash checks are the durable part.

## Things the owner must decide at G2

Nothing in this plan needs a decision to proceed. Open and untouched: K24, K26, K27, K30, K33 (the Japan no-splice row is information for K33, not a choice); K38 and K40 are working readings only (the ON RRP operation-day variant is the K40 reported variant).

## Known Stubs

None.

## Threat Flags

None. T-2-27 (a variant silently adopted or a parameter tuned) is mitigated as planned: deep-copied parameters, stage seams only, grid ids read from the pre-registered file and checked against the results, hash and `git diff` checks of the methodology, formula package and pre-registered file.

## Verification run

All in this worktree, `uv run --group research`:
- `python -I research/phase1/nbrun.py research/phase1/notebooks/02_variants.cells.py research/phase1/notebooks/02_variants.ipynb`: exit 0, no traceback; a second run wrote byte-identical ipynb and results files.
- `pytest research/phase1/tests/test_variant_grid.py research/phase1/tests/test_guards_phase1.py research/phase1/tests/test_methodology_hash.py -q`: 56 passed (20 in `test_variant_grid.py`).
- Acceptance: `variant_grid.VARIANT_IDS` has length 29; `grep -c '"growth_6m"'` on the results file prints 1; the results `variants` value has 29 entries; `grep -c 'not adopted'` on the cells file prints 12; `git diff --stat HEAD -- methodology/ research/phase1/preregistered.toml research/phase1/liqindex/` prints nothing; no forbidden dollar-index name in the new files.

## Self-Check: PASSED

Files found: research/phase1/variant_grid.py, research/phase1/notebooks/02_variants.cells.py, research/phase1/notebooks/02_variants.ipynb, research/phase1/results/02_variants.json, research/phase1/tests/test_variant_grid.py. Commits dac9e5e, cc0337a, 2f37c8f, aebd523, 629a3e1 are ancestors of HEAD. STATE.md and ROADMAP.md untouched.
