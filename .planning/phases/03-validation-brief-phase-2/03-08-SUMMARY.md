---
phase: 03-validation-brief-phase-2
plan: 08
subsystem: research-validation-primary-family
tags: [research, validation, primary-family, evidence-bar, d-05, d-16]
status: complete

requires:
  - phase: 03-validation-brief-phase-2
    provides: plan 03-07 panel loader, family runner and evidence-bar runner; plans 03-05 and 03-06 pinned engine, power rules, protocol and data freeze
provides:
  - research/phase2/notebooks/02_primary.{cells.py,ipynb} - family P run on three splits plus the evidence bar, offline
  - research/phase2/results/02_primary.json - values p_in_sample_purged, p_out_of_sample, p_full (28 cells each), family_alpha, p_cell_ids, evidence_bar, evidence_bar_met
  - research/phase2/tests/test_primary_results.py - completeness, protocol-settings, label and evidence-bar recomputation checks
affects: [03-09, 03-10, 03-11, 03-12]

actuals:
  tokens: 3550    # chars/4 over the two hand-written files (14,189 chars); the generated notebook and results file are excluded
  tasks: 2
  commits: 2      # MEASURED git rev-list --count plan_head_before..plan_head_after (code commits); the SUMMARY commit follows and is not counted
plan_head_before: 590fcaa0001459e268b414fa3727cad3ea670942
plan_head_after: 62b0ee3d7710e5a913b8e091f6601ac80473f025

tech-stack:
  added: []
  patterns:
    - one run per split with the protocol's settings, no override of block, resamples or seed
    - the evidence-bar rule text printed from protocol.toml by a code cell, never retyped
    - a recomputation test that rebuilds labels and the verdict from stored values with the pinned rules

key-files:
  created:
    - research/phase2/notebooks/02_primary.cells.py
    - research/phase2/notebooks/02_primary.ipynb
    - research/phase2/results/02_primary.json
    - research/phase2/tests/test_primary_results.py
  modified: []

key-decisions:
  - "Ran exactly what the hashed protocol and pinned engine specify, once; no setting, seed, block, split or cell set was changed after a result was seen"
  - "run_evidence_bar re-runs the in-sample and out-of-sample resamplings internally with the same seeds, so its survivors equal the recorded in-sample survivors (tested); the cost is about 8 extra seconds"

requirements-completed: []

duration: about 25min
completed: 2026-11-19
---

# Phase 3 Plan 08: Primary family P and the evidence bar Summary

Family P (the index level at lag 0, seven targets by four horizons, 28 cells) was run once on the purged in-sample, out-of-sample (from 2019) and full splits under the hashed protocol; no cell is significant at the family level on any split, there are no in-sample survivors, and the pre-registered evidence bar is not met.

## Verdict

**The evidence bar of D-05 is not met** (`evidence_bar_met` is false). There are no in-sample survivors, so `survivors`, `kept_sign`, `oos_p` and `passing` are empty and `threshold` is null (0.05 divided by zero survivors is undefined). Under the protocol's wording rule (`proposed equals standing unless the evidence bar is met`), this leaves the standing sentence unchanged. That is a rule consequence, not a decision taken here; the wording itself is for plan 03-12 and the owner at G3.

## What was run and what it showed

| Check | Result |
|-------|--------|
| `pytest test_protocol_order.py -q` before the first commit (precondition) | 19 passed |
| `python -I research/phase2/nbrun2.py ...02_primary.cells.py ...02_primary.ipynb` (Task 1, tracer) | exit 0, about 8 s; in-sample P alone |
| tracer gate: `pytest test_primary_results.py test_notebooks_p3_reexecute.py test_protocol_order.py -q -m "not slow"` | 54 passed, 2 deselected, nothing skipped; logged "Tracer verified end-to-end, expanding" |
| `nbrun2` run of the final notebook (Task 2) | exit 0, about 12 s for all three splits plus the evidence bar |
| `pytest test_primary_results.py -q` | 15 passed (acceptance asked for at least 6) |
| `pytest test_notebooks_p3_reexecute.py -q -m slow -k 02_primary` | 1 passed, 32 deselected, 12 s (fresh kernel, offline, every value reproduced within the shared tolerance) |
| `pytest test_primary_results.py test_notebooks_p3_reexecute.py test_protocol_order.py -q -m "not slow" -rs` after the last commit | 65 passed, 2 deselected, 0 skipped |
| acceptance greps | `"p_in_sample_purged"` 1; `P|french_us|h1|l0|level` 2; `"evidence_bar_met"` 1; `"p_out_of_sample"` 1; `S1|` or `S2|` 0; `no relationship` 0 (results file, notebook, cells file) |

The full-suite run, the whole-tree scrub and the whole slow suite were not run here (the orchestrator runs them after the merge).

Settings recorded on every split equal the protocol: alpha 0.04, block 6, 20,000 resamples, seed 20261118, 0 undefined resamples; the test asserts this. Critical values (family max-T at alpha 0.04): in sample purged 2.640, out of sample 2.600, full 2.668.

## Numbers by split (all 28 cells are in `02_primary.json` with every column)

| Split | N per horizon 1, 3, 6, 12 | Survivors at 0.04 | Significant | Not determined | Effects at or above MDC excluded |
|-------|---------------------------|-------------------|-------------|----------------|----------------------------------|
| in sample, purged (to 2018-12) | 58, 56, 53, 47 | none | 0 | 5 | 23 |
| out of sample (from 2019) | 91, 89, 86, 80 | none | 0 | 8 | 20 |
| full | 151, 149, 146, 140 | none | 0 | 11 | 17 |

- Smallest adjusted p: in sample 0.833 (btc_coinmetrics h12, raw p 0.206); out of sample 0.598 (french_north_america h1, raw 0.143); full 0.350 (french_north_america h1, raw 0.067). No cell has a raw resampling p at or below 0.05 on any split. Smallest Holm p is 1.0 on all three; smallest Benjamini-Hochberg q is 0.933, 0.853 and 0.618.
- Minimum detectable correlation at the family level (80 percent power): 0.40 to 0.90 in sample, 0.30 to 0.95 out of sample, 0.25 to 0.80 full; every cell has one (none "not reached"). Single-cell level: 0.35 to 0.75, 0.25 to 0.80, 0.20 to 0.65.
- Observed r ranges from -0.428 to 0.283 in sample, -0.357 to 0.264 out of sample, -0.211 to 0.217 full. In-sample signs are not stable out of sample for several cells (for example french_us h12 is 0.193 in sample and -0.147 out of sample); this is descriptive, none of those cells is a survivor.
- Comparison columns (known to over-reject, shown for comparison): Newey-West |t| at or above 1.96 in 1 cell in sample (btc_coinmetrics h12), 0 out of sample, 1 on the full split (french_north_america h3). Hodrick 1B interval on r excludes zero in 1 cell in sample (the same Bitcoin cell), 0 out of sample, 0 full. None of these is a decision statistic.

Per-cell r, adjusted p and label, by split (IS in-sample purged, OOS out of sample; excl is "effects at or above the minimum detectable correlation excluded", nd is "not determined"; French US is a stand-in for the S&P 500, not the S&P 500):

| Target | h | IS r | IS adj p | IS label | OOS r | OOS adj p | OOS label | Full r | Full adj p | Full label |
|---|---|---|---|---|---|---|---|---|---|---|
| french_us | 1 | 0.115 | 0.955 | excl | 0.125 | 0.629 | nd | 0.116 | 0.402 | nd |
| french_us | 3 | 0.157 | 0.988 | excl | 0.190 | 0.812 | nd | 0.181 | 0.592 | nd |
| french_us | 6 | 0.283 | 0.941 | nd | 0.114 | 0.997 | excl | 0.166 | 0.906 | nd |
| french_us | 12 | 0.193 | 0.993 | nd | -0.147 | 0.997 | excl | -0.049 | 0.999 | excl |
| french_developed | 1 | 0.109 | 0.975 | excl | 0.121 | 0.679 | nd | 0.116 | 0.442 | nd |
| french_developed | 3 | 0.093 | 0.999 | excl | 0.186 | 0.833 | nd | 0.173 | 0.663 | nd |
| french_developed | 6 | 0.039 | 0.999 | excl | 0.128 | 0.994 | excl | 0.149 | 0.935 | excl |
| french_developed | 12 | 0.055 | 0.999 | excl | -0.111 | 0.997 | excl | -0.021 | 1.000 | excl |
| french_europe | 1 | 0.031 | 0.999 | excl | 0.100 | 0.864 | excl | 0.090 | 0.776 | excl |
| french_europe | 3 | -0.070 | 0.999 | excl | 0.149 | 0.928 | excl | 0.116 | 0.920 | excl |
| french_europe | 6 | -0.239 | 0.975 | excl | 0.113 | 0.997 | excl | 0.080 | 0.992 | excl |
| french_europe | 12 | -0.104 | 0.999 | excl | -0.055 | 0.997 | excl | -0.006 | 1.000 | excl |
| french_japan | 1 | 0.135 | 0.947 | excl | 0.038 | 0.997 | excl | 0.060 | 0.935 | excl |
| french_japan | 3 | 0.143 | 0.993 | excl | 0.028 | 0.997 | excl | 0.067 | 0.985 | excl |
| french_japan | 6 | 0.025 | 0.999 | excl | -0.073 | 0.997 | excl | 0.000 | 1.000 | excl |
| french_japan | 12 | 0.122 | 0.999 | nd | -0.357 | 0.864 | excl | -0.192 | 0.935 | excl |
| french_asia_pacific_ex_japan | 1 | 0.153 | 0.874 | excl | 0.124 | 0.668 | excl | 0.121 | 0.428 | nd |
| french_asia_pacific_ex_japan | 3 | 0.159 | 0.988 | excl | 0.214 | 0.716 | nd | 0.184 | 0.596 | nd |
| french_asia_pacific_ex_japan | 6 | 0.088 | 0.999 | excl | 0.264 | 0.833 | nd | 0.217 | 0.774 | nd |
| french_asia_pacific_ex_japan | 12 | 0.043 | 0.999 | excl | 0.089 | 0.997 | excl | 0.106 | 0.992 | excl |
| french_north_america | 1 | 0.126 | 0.928 | excl | 0.127 | 0.598 | nd | 0.121 | 0.350 | nd |
| french_north_america | 3 | 0.167 | 0.981 | excl | 0.200 | 0.768 | nd | 0.193 | 0.522 | nd |
| french_north_america | 6 | 0.262 | 0.955 | nd | 0.141 | 0.987 | excl | 0.189 | 0.841 | nd |
| french_north_america | 12 | 0.170 | 0.997 | nd | -0.106 | 0.997 | excl | -0.012 | 1.000 | excl |
| btc_coinmetrics | 1 | 0.110 | 0.993 | excl | 0.086 | 0.968 | excl | 0.087 | 0.906 | excl |
| btc_coinmetrics | 3 | 0.153 | 0.993 | excl | 0.080 | 0.997 | excl | 0.094 | 0.967 | excl |
| btc_coinmetrics | 6 | -0.106 | 0.999 | excl | 0.094 | 0.997 | excl | 0.018 | 1.000 | excl |
| btc_coinmetrics | 12 | -0.428 | 0.833 | excl | -0.165 | 0.997 | excl | -0.211 | 0.935 | excl |

The regional French targets overlap in membership with French Developed and French US (protocol notes), so these 28 cells are not 28 independent pieces of evidence; the family-wise correction already treats them as one family of 28.

## Deviations from Plan

None. The plan was executed as written, with the run done once. Notes on how the plan's wording was read (not deviations in behaviour):

- Task 1's tracer notebook (7 cells) was rewritten in Task 2 to the 12-cell final layout, so cell ids in the results file (c02, c03, c04, c05, c08) are those of the final notebook; the Task 1 commit holds the earlier, shorter notebook and its own results file. The final committed notebook, results and test are mutually consistent and re-execute to the same values (slow test passed).
- The Task 2 behaviour line "oos_p ... stored out-of-sample one-sided p values": with no survivors the evidence bar holds no one-sided p, so the recomputation test supplies a neutral 1.0 for non-survivors (the rule never reads it for them) and a separate test (`test_the_rule_the_recomputation_uses_is_not_vacuous_on_planted_survivors`) exercises the survivor path on planted values, because the real result gives the survivor path no inputs. This is a test of the rule, not a result.
- Two shell commands of mine were refused by the worktree guard because of their shape (a compound git command; a python heredoc); they were re-issued as separate plain commands and changed nothing.

## Observations for the owner and the orchestrator (not decided here)

1. **The "excluded" label is weak when the minimum detectable correlation is large.** The pre-registered label rule calls a cell "effects at or above the minimum detectable correlation excluded" whenever the whole Hodrick interval on r lies strictly inside plus or minus the family-level MDC. Here the family-level MDC is as large as 0.90 in sample and 0.95 out of sample, and the Hodrick interval on r is up to about 1.6 wide, so the label is awarded to 23, 20 and 17 of 28 cells on the three splits while saying only that correlations of roughly 0.4 to 0.95 are excluded. The label follows the protocol and the pinned `power_rules.label_cell`; I did not change or reinterpret it. How the document words this (it must not read as "the index has no effect") is a question for plan 03-09 to 03-12 and the owner. The count of "not determined" cells (5, 8, 11) is the count of cells that are neither significant nor excluded by that rule.
2. The in-sample sample sizes (47 to 58) are small against MDCs of 0.4 or more: the data are far from able to detect modest effects, as the protocol's opening note expected (D-09). This is a statement about power, not about the index.
3. The open owner items recorded in the 03-05, 03-06 and 03-07 summaries are unchanged and untouched (the evidence-bar threshold reading as Bonferroni over survivors, the CBBTCUSD cross-check outside tolerance by 0.0034 in one month, and the unverified licence wording). Note that the bar's threshold reading was not exercised here because there are no survivors.

## Decisions Made

- No tuning of any kind: the protocol, the four pinned engine files, `validate/panel.py`, `validate/run.py` and every seed, block, resample count, split and cell set were left as they are; no re-run was made apart from the identical-code reproducibility check of the slow test.
- Nothing from this plan is worded as a forecast, the banned phrase appears nowhere in the notebook, cells file or results (greps and a test), and French US is captioned as a stand-in for the S&P 500 in the notebook.

## Authentication gates

None. No network use; the notebook ran behind nbrun2's dead proxy.

## Known Stubs

None.

## Threat Flags

None new. T-3-34 (selective reporting) is mitigated by the 28 cell ids per split being asserted against the protocol's targets and horizons; T-3-35 (evidence bar drifting from the rule) by the recomputation test of labels and of the verdict with `power_rules`, plus the S1 and S2 absence test; T-3-36 (lowered resamples) by the test that block, resamples and seed equal the protocol's.

## Unverified

- Python 3.14 behaviour (run on the 3.13 dev container only).
- The survivor path of the evidence bar has not been exercised on real data (there are no survivors); it is checked only on planted values and in plan 03-07's tests.
- The sub-sample, block-sensitivity, Bitcoin-shift and diagnostic companions of family P are not part of this plan (plans 03-09 and 03-10); the lag 1 companion belongs to family S2 (plan 03-09).
- The whole fast and slow suites and the whole-tree scrub were not run here; the orchestrator runs them after the merge.

## Self-Check: PASSED

- FOUND: research/phase2/notebooks/02_primary.cells.py, research/phase2/notebooks/02_primary.ipynb, research/phase2/results/02_primary.json, research/phase2/tests/test_primary_results.py
- FOUND commits 147f7db and 62b0ee3 (ancestors of HEAD)
- No change under methodology, research/phase1, tests/golden, tests/oracle, docs, protocol.toml, the pinned engine files, protocol_sims, inputs, validate, or the other notebooks; STATE.md and ROADMAP.md untouched; nothing pushed
