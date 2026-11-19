---
phase: 03-validation-brief-phase-2
plan: 09
subsystem: research-validation-secondary-families
tags: [research, validation, secondary-families, lags, d-04, d-09, d-16]
status: complete

requires:
  - phase: 03-validation-brief-phase-2
    provides: plan 03-07 panel loader and family runner (validate.panel, validate.run), notebook runner nbrun2, hashed protocol, data freeze
provides:
  - research/phase2/notebooks/03_secondary.{cells.py,ipynb} - S1 and S2 run once on each of the three decision splits
  - research/phase2/results/03_secondary.json - values s1_in_sample_purged, s1_out_of_sample, s1_full, s2_in_sample_purged, s2_out_of_sample, s2_full, companion_lag1_ids, secondary_survivors, label_counts
  - research/phase2/tests/test_secondary_results.py - completeness, rule-consistency and D-16 separation checks
affects: [03-11, 03-12]

actuals:
  tokens: 4100    # chars/4 over the two hand-written files (16,363 chars); the generated notebook and results are excluded
  tasks: 2
  commits: 2      # MEASURED git rev-list --count plan_head_before..plan_head_after (code commits); the SUMMARY commit follows and is not counted
plan_head_before: 590fcaa0001459e268b414fa3727cad3ea670942
plan_head_after: 2fea8e1810a4d052f87bad4c099009b3e2ac3741

tech-stack:
  added: []
  patterns:
    - one run_family call per family and split, protocol settings untouched (20,000 resamples, block 6, seed 20261118, 2,000 power resamples)
    - cell ids and counts recorded as data and re-derived by tests from the protocol and the 01_panel counts

key-files:
  created:
    - research/phase2/notebooks/03_secondary.cells.py
    - research/phase2/notebooks/03_secondary.ipynb
    - research/phase2/results/03_secondary.json
    - research/phase2/tests/test_secondary_results.py
  modified: []

key-decisions:
  - "Labels per family and split (label_counts) and the survivor map are recorded as values in the results file, computed from the stored cell labels, so the owner document cites them from the file and does not recount"
  - "The lag 1 level companion ids are taken from s2_full (the id set is identical across the three splits, tested) and keep their S2-adjusted values; nothing is recomputed for them"

requirements-completed: []

duration: about 25min (of which the notebook run is 2 min 43 s, run three times in total)
completed: 2026-11-19
---

# Phase 3 Plan 09: Secondary families S1 and S2 Summary

Both secondary families of the hashed protocol were run once each on the in-sample (purged), out-of-sample and full splits under the pinned engine: all 84 S1 and all 672 S2 cells are recorded on every split with their pre-registered labels, no cell is a family-level survivor on any split, and the 28 lag 1 level cells (the pre-registered companion of family P) are identifiable.

## What was run and what it showed

| Check | Result |
|-------|--------|
| `pytest research/phase2/tests/test_protocol_order.py -q` before the first commit (precondition) | 19 passed |
| `python -I research/phase2/nbrun2.py ... 03_secondary` after Task 1 (S1 full only) | exit 0, about 19 s |
| `pytest test_secondary_results.py test_notebooks_p3_reexecute.py test_protocol_order.py -q -m "not slow"` after Task 1 | 54 passed, 2 deselected, nothing skipped |
| `python -I research/phase2/nbrun2.py ... 03_secondary` after Task 2 (all six runs) | exit 0, wall time 2 min 43 s (163 s) |
| `pytest research/phase2/tests/test_secondary_results.py -q` after Task 2 | 33 passed (acceptance asked for at least 6) |
| `pytest test_notebooks_p3_reexecute.py -q -m slow -k 03_secondary` | 1 passed in 168 s (notebook re-executed offline in a fresh kernel; every value equal to the committed file within 1e-9) |
| `pytest test_secondary_results.py test_notebooks_p3_reexecute.py test_protocol_order.py -q -m "not slow"` after Task 2 | 83 passed, 2 deselected, nothing skipped |
| acceptance greps | `"s1_full"` 1; `"s2_full"` 1; `"companion_lag1_ids"` 1; `S2|french_us|h12|l6|d6` 3 (one per split); `no relationship` 0 in the results file, the cells file and the notebook |

Runtime: the whole notebook (six `run_family` calls with power) takes about 2 min 43 s, well under the 15-minute limit; no report to the orchestrator was needed. The slow re-execution takes about 2 min 48 s.

### Family-level survivors (adjusted p at most the family alpha), by family and split

| Family (alpha) | In sample (purged) | Out of sample from 2019 | Full |
|----------------|--------------------|-------------------------|------|
| S1 (0.008), 84 cells | 0 | 0 | 0 |
| S2 (0.002), 672 cells | 0 | 0 | 0 |

`secondary_survivors` in the results file is empty for every family and split.

### Labels (pre-registered rule, `power_rules.label_cell`)

"Excluded" is the label "effects at or above the minimum detectable correlation excluded"; "ND" is "not determined". No cell carries the label "significant at the family level".

| Family and split | Excluded | ND | Family critical value |
|------------------|----------|----|-----------------------|
| S1 in sample (purged) | 74 | 10 | 3.2932 |
| S1 out of sample | 32 | 52 | 3.4214 |
| S1 full | 45 | 39 | 3.4789 |
| S2 in sample (purged) | 398 | 274 | 3.9989 |
| S2 out of sample | 406 | 266 | 4.3317 |
| S2 full | 545 | 127 | 4.2893 |

### Descriptive facts from the stored numbers (no interpretation beyond the rule)

- Smallest step-down adjusted p per family and split: S1 in sample 0.4189 (btc_coinmetrics, h3, d6), S1 out of sample 0.1334 (french_us, h3, d3), S1 full 0.0766 (french_north_america, h12, d1); S2 in sample 0.2705 (btc_coinmetrics, h1, lag 6, d1), S2 out of sample 0.3724 (btc_coinmetrics, h1, lag 5, d6), S2 full 0.0635 (btc_coinmetrics, h1, lag 6, d1). None reaches its family alpha.
- Cells with a raw resampling p at most 0.05 (before any family correction, for orientation only): S1 2, 32, 35 and S2 22, 92, 205 (in sample, out of sample, full). These are not findings; the family-level correction is the pre-registered decision rule.
- Lag 1 level companion (28 cells, S2-adjusted values): smallest adjusted p 0.9998 in sample, 0.9931 out of sample, 0.9852 full. Labels: 14 excluded and 14 ND in sample, 14 and 14 out of sample, 21 and 7 full.
- Sample sizes of every cell equal the counts of `01_panel.json` (tested cell by cell for the six runs).

Nothing here is a forecast. S1 and S2 are secondary (D-16): they were not passed to the evidence bar and cannot justify weaker wording alone. French US is a stand-in for the S&P 500, not the S&P 500.

## Deviations from Plan

### Auto-fixed Issues

None - plan executed exactly as written. Notes on how the plan's wording was read (not deviations in behaviour):

- The D-16 test reads `research/phase2/results/02_primary.json` only if it exists. It does not exist in this worktree (plan 03-08 runs in parallel), so that one test passes vacuously here, as the plan allows; the detector it uses is tested separately on planted ids. The phase gate (plan 03-12) must run it with both files present. If 03-08 stores its verdict under a key other than `evidence_bar`, that test fails with a clear message rather than passing silently.
- `label_counts` is an extra recorded value beyond the plan's list, so the SUMMARY and the later document cite the counts from the file.
- The notebook records s1_full in cell c03 (the Task 1 tracer) and the other five runs in c04 to c07; wall times are not stored in the notebook or the results (they would break value-by-value re-execution) and were measured outside with `time`.
- The tracer gate was satisfied by re-running the notebook and the fast tests end-to-end after Task 1 (exit 0, 54 passed) before the expansion task.

## Decisions Made

See key-decisions. No pre-registered quantity was touched: `protocol.toml`, the four pinned engine files, `validate/panel.py`, `validate/run.py`, every seed, block, resample count, split and cell set are unchanged; each family and split was run once and recorded as it came out. The notebook was executed three times in total (the build, then the slow re-execution as an identical-code reproducibility check; the first execution after Task 2 and the re-execution agree to 1e-9).

## Items for the owner and the orchestrator (not decided here)

1. The wording consequence of these secondary results is for the owner document (plan 03-11/03-12) and G3; this plan decides nothing.
2. Open items from earlier plans (evidence-bar threshold reading, the CBBTCUSD cross-check outside tolerance, the Coin Metrics and French licence wording) are unchanged and not touched.
3. Whole-suite and whole-tree scrub runs are for the orchestrator after merge.

## Authentication gates

None. No network use; the notebook ran behind nbrun2's dead proxy.

## Known Stubs

None.

## Threat Flags

None new. T-3-37 (selective reporting) is mitigated by the tests that every target, horizon, lag and predictor combination appears exactly once on each split, and that the three splits hold identical id sets; T-3-38 (secondary result used to justify weaker wording) by the separate `secondary_survivors` map and the test that no S1 or S2 id appears in the primary verdict's `evidence_bar`.

## Unverified

- The D-16 separation test has not yet run against a real `02_primary.json` (not present in this worktree); it passes vacuously here.
- Python 3.14 behaviour (run on the 3.13 dev container only).
- Whole-fast-suite and whole-tree scrub were not run here (parallel-wave rule); only the files of this plan and the order, notebook and secondary tests were.

## Self-Check: PASSED

- FOUND: research/phase2/notebooks/03_secondary.cells.py, research/phase2/notebooks/03_secondary.ipynb, research/phase2/results/03_secondary.json, research/phase2/tests/test_secondary_results.py
- FOUND commits e2c7e4b and 2fea8e1 (ancestors of HEAD)
- No change under methodology, research/phase1, tests/golden, tests/oracle, docs, protocol.toml, the pinned engine files, validate/ or inputs; STATE.md and ROADMAP.md untouched; nothing pushed
