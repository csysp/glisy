---
phase: 03-validation-brief-phase-2
plan: 10
subsystem: research-validation-robustness-and-diagnostics
tags: [research, validation, sub-samples, sensitivities, stambaugh, band-variant, d-04, d-07]
status: complete

requires:
  - phase: 03-validation-brief-phase-2
    provides: plan 03-07 panel loader, family runner (run_family) and notebook runner; plan 03-06 hashed protocol and data freeze; plan 03-05 pinned engine and design simulations
provides:
  - research/phase2/notebooks/04_robustness (cells, executed notebook) and research/phase2/results/04_robustness.json - family P on the four pre-registered sub-samples and the pre-registered sensitivities, all descriptive companions
  - research/phase2/notebooks/05_diagnostics (cells, executed notebook) and research/phase2/results/05_diagnostics.json - Stambaugh diagnostic, design-simulation sizes copied from the pinned file, band variant (description only)
  - research/phase2/tests/test_robustness_results.py - 13 completeness and descriptive-role tests over both results files
affects: [03-11, 03-12]

actuals:
  tokens: 8900   # chars/4 over the three hand-written files (35,485 chars); generated notebooks and results files excluded
  tasks: 3
  commits: 3     # MEASURED git rev-list --count plan_head_before..plan_head_after (code commits); the SUMMARY commit follows and is not counted
plan_head_before: 590fcaa0001459e268b414fa3727cad3ea670942
plan_head_after: cfb23f22814370191d423454a8b50aa88e44b475

tech-stack:
  added: []
  patterns:
    - every companion result dict carries a role string; neither results file has a verdict key
    - the Bitcoin shift reads the daily fixture only after its SHA-256 equals the freeze manifest entry, replaces one panel column with dataclasses.replace and keeps only the four Bitcoin cells
    - band bootstrap draws come from inference.block_starts and inference.resample_index on one random.Random(seed) stream per (configuration, horizon), shared by all seven targets and all bands

key-files:
  created:
    - research/phase2/notebooks/04_robustness.cells.py
    - research/phase2/notebooks/04_robustness.ipynb
    - research/phase2/results/04_robustness.json
    - research/phase2/notebooks/05_diagnostics.cells.py
    - research/phase2/notebooks/05_diagnostics.ipynb
    - research/phase2/results/05_diagnostics.json
    - research/phase2/tests/test_robustness_results.py
  modified: []

key-decisions:
  - "Percentile edges of the band variant are computed per horizon from that horizon's purged in-sample level scores (the in-sample set differs by horizon: 58, 56, 53, 47 prints), with numpy's default linear percentile; the percentile levels are the frozen edge numbers read from the methodology file"
  - "One extra results key, bitcoin_shift_reference, holds the same Bitcoin cells without the shift, computed by the same code, so the comparison sits inside the results file; it is labelled for comparison only"

requirements-completed: []

duration: about 45min
completed: 2026-11-19
---

# Phase 3 Plan 10: Robustness and diagnostics Summary

Family P was run on the four pre-registered sub-samples and every pre-registered sensitivity, and the Stambaugh diagnostic and the v1.1 band variant were recorded, all as descriptive companions with the protocol, the pinned engine and the frozen panel untouched; no sub-sample or sensitivity cell reached significance at the family level, and none of this can create or remove a pass.

## What was run and what it showed

| Check | Result |
|-------|--------|
| `pytest test_protocol_order.py -q` before the first commit (precondition) | 19 passed |
| `python -I research/phase2/nbrun2.py ...04_robustness.cells.py ...04_robustness.ipynb` | exit 0; about 15 s with the sub-samples only, about 34 s with the sensitivities added (the final run); first code cell printed the protocol digest `3a69019e...6d1be`, the methodology digest `829b5693...800f8c` and the freeze digest `011ea1ec...ffe19` |
| `python -I research/phase2/nbrun2.py ...05_diagnostics.cells.py ...05_diagnostics.ipynb` | exit 0; about 4 s; same three digests printed |
| `pytest test_robustness_results.py test_notebooks_p3_reexecute.py test_protocol_order.py -q -m "not slow"` after Task 1 | 53 passed, 2 deselected |
| the same after Task 2 | 58 passed, 2 deselected |
| `pytest test_robustness_results.py -q` after Task 2 | 8 passed (plan asked for at least 5) |
| `pytest test_robustness_results.py test_protocol_order.py test_notebooks_p3_reexecute.py -q -m "not slow" -rs` after Task 3 | 68 passed, 3 deselected, 0 skipped |
| `pytest test_notebooks_p3_reexecute.py -q -m slow -k "04_robustness or 05_diagnostics"` (twice: before and after a one-token lint edit of the 05 cells file, each time on the final committed bytes of the other notebook) | 2 passed both times, about 41 s; both notebooks re-executed offline in fresh kernels and every value equals the committed results (the identical-code reproducibility check) |
| `pytest test_robustness_results.py -q` (final) | 13 passed |
| `ruff check` on the three hand-written files | all checks passed (`ruff format --check` was not applied: the existing phase 2 files do not satisfy it either) |
| acceptance greps | `"subsamples"` 1, `"evidence_bar"` 0, `"block_sensitivity"` 1, `"bitcoin_shift"` 1, `"unpurged_in_sample"` 1 in 04_robustness.json; `"band_variant"` 1, `"stambaugh"` 1 and `adjusted_p\|evidence_bar` 0 in 05_diagnostics.json |
| `git diff --stat HEAD` over methodology, research/phase1, tests/golden, tests/oracle, docs, protocol.toml, inputs, validate, the four pinned engine modules and protocol_sims | empty |

Total run time of the research computations: 04_robustness about 34 s, 05_diagnostics about 4 s, on the 3.13 dev container.

## Results (read from the executed notebooks; all current vintage, all descriptive)

French US is a stand-in for the S&P 500, not the S&P 500. Nothing below is a forecast and no cell is called a pass.

**Sub-samples of family P** (28 cells each, protocol block 6, 20,000 resamples, seed 20261118; the excluded range is 2020-03 to 2022-12 from the protocol):

| Sub-sample | N at h = 1, 3, 6, 12 | Labels (excluded / not determined) | Survivors at the family alpha | Smallest step-down adjusted p over the 28 cells |
|---|---|---|---|---|
| out of sample without the range | 57, 55, 52, 46 | 15 / 13 | none | 0.471 |
| full sample without the range | 117, 115, 112, 106 | 21 / 7 | none | 0.748 |
| prints before 2020-03 | 74 at every horizon | 23 / 5 | none | 0.930 |
| prints from 2020-03 | 77, 75, 72, 66 | 12 / 16 | none | 0.470 |

"excluded" is the pre-registered label "effects at or above the minimum detectable correlation excluded"; no cell was labelled "significant at the family level". The largest observed correlations were French Japan at 12 months in the out-of-sample sub-sample (r 0.607, N 46, adjusted p 0.471) and Bitcoin at 6 months in it (r -0.501, N 52, adjusted p 0.471), neither significant at the family level. The family-level minimum detectable correlation ranged, across the four sub-samples, from 0.30 to 0.40 at the lowest cell to 0.75 to 0.95 at the highest; in "from 2020-03" seven cells reached no minimum detectable correlation on the grid, in the out-of-sample sub-sample one cell.

**Sensitivities of family P** (reported, never deciding):

- Unpurged in-sample split (every print up to 2018-12): N 60 in every cell; labels 24 excluded / 4 not determined; no survivor; smallest adjusted p 0.958.
- Block length 3: in-sample purged, 23 / 5, no survivor, family critical value 2.640; full, 19 / 9, no survivor, 2.694. Block length 12: in-sample purged, 23 / 5, no survivor, 2.621; full, 17 / 11, no survivor, 2.638. The smallest adjusted p on the full split was 0.448 at block 3 and 0.316 at block 12. The resamples and seed are the protocol's own.
- Bitcoin month-end one day earlier: the daily fixture's SHA-256 (`56ab5fba...c4197`) equals the freeze manifest's entry; the unshifted rebuild over the panel months equals the frozen Bitcoin column exactly (largest gap 0); all 154 Bitcoin month returns changed and the other six columns are equal to the frozen ones. Bitcoin P cells on the full split: r 0.085, 0.090, 0.018, -0.213 at h = 1, 3, 6, 12 (unshifted 0.087, 0.094, 0.019, -0.211); out of sample: 0.084, 0.076, 0.091, -0.167 (unshifted 0.086, 0.080, 0.094, -0.165). Labels are unchanged in all eight cells (effects at or above the minimum detectable correlation excluded) and the adjusted p values move in the third decimal at most.

**Stambaugh diagnostic** (the level's AR(1) over the 153 official prints, 152 innovations): coefficient 0.9416. Correlation of its innovation with the same-month return: French US -0.032, French Developed -0.022, French Europe -0.004, French Japan +0.072, French Asia Pacific ex Japan -0.082, French North America -0.036, Bitcoin +0.023. Next to it, copied from the pinned design simulations (file hash equals the protocol's engine pin; 400 replications per row, synthetic data): at innovation correlation 0 the simulated sizes at N 47 range from 0.035 to 0.0575 (Hodrick 1B), 0.04 to 0.0525 (resampling) and 0.08 to 0.4375 (Newey-West); at -0.4 they are 0.0475 to 0.0725, 0.0475 to 0.085 and 0.075 to 0.38; at -0.8 they are 0.0675 to 0.0775, 0.075 to 0.1225 and 0.1075 to 0.535. N 93 rows are in the file and are copied in full. The measured correlations are all small in size (largest absolute 0.082), so on the evidence the target-level innovation correlations sit close to the zero column of the simulated sizes; the file's own caveat that these are planning numbers on synthetic data applies, and the notebook states the size distortion of the Newey-West column as the protocol's "known to over-reject".

**Band variant (v1.1 candidate, described only, D-07).** Bands from the level predictor equal the frozen history's band column for all 153 official prints. Out-of-sample band counts under the frozen edges at h = 1: Crunch 31, Tightening 17, Neutral 24, Expanding 1, Abundant 18 (N 91); the full-sample counts are 55, 35, 40, 3, 18 (N 151). Percentile edges from the purged in-sample scores sit at roughly 3.5, 10.5, 30.3 and 40.1 at h = 1 (they differ by horizon because the in-sample set does), and move the out-of-sample prints to 13, 12, 23, 9, 34 in the five bands. Every band has at least one print in every configuration. The Expanding band holds only 1 to 3 prints under the frozen edges, so its bootstrap interval is degenerate or undefined in many resamples (for French US at h = 12 out of sample: 655 of 2,000 resamples contain none of its one print, and its interval collapses to the single print's value); for the one case read (French US, h = 12) the Abundant band's intervals are wide and span zero under both edge sets. The numbers (means and 95 percent block-bootstrap intervals per band, per target, per horizon, per configuration) are in `05_diagnostics.json`; nothing was tested, no family or verdict was formed, and adopting the variant stays an owner matter and a new methodology version.

## Deviations from Plan

### Auto-fixed Issues

None. Notes on how the plan's wording was read (not changes of behaviour):

- `bitcoin_shift_reference` is one extra results key (the same four Bitcoin cells per split without the shift, from the same code), added so a reader can compare shifted and unshifted cells inside the results file; it is labelled "for comparison only".
- "one `random.Random(seed)` stream" for the band bootstrap was implemented as one fresh stream per (configuration, horizon), shared by the seven targets and the five bands, so each configuration and horizon is independently reproducible.
- "the purged in-sample scores" for the percentile edges was read per horizon (see key-decisions), because the purged in-sample set of a cell depends on its horizon.
- Mean forward return in a band is the observed mean of the band's prints; the interval is the 2.5 and 97.5 percentiles of the bootstrap means over the resamples in which the band had a print.
- After the first Task 3 execution a lint-only edit (a redundant `int()` in the 05 cells file) rebuilt the 05 notebook; the results were identical and both slow re-executions ran on the final bytes of both notebooks.
- Cell-id references in 04_robustness changed between Task 1 and Task 2 only for the cells added after c03; this was done before the Task 2 execution and no result was altered.

No protocol key, engine module, `validate/panel.py`, `validate/run.py`, seed, block, resample count, split or cell set was changed after any result was seen.

## Decisions Made

- The companions carry role strings and no verdict keys; a test asserts no `evidence_bar`, `passing`, `met` or `kept_sign` key in 04_robustness.json and none of `adjusted_p`, `raw_p`, `evidence_bar` anywhere in 05_diagnostics.json. Cell-level step-down p-values are kept in 04_robustness.json because the cells are the same `run_family` records as the primary family; they are descriptive there.
- No owner decision was taken. The band variant is not proposed for adoption.

## Items for the orchestrator (not decided here)

1. `research/phase2/notebooks/01_panel.cells.py` and its `.ipynb` (plan 03-07, outside this plan's files) contain the protocol's banned phrase in one markdown sentence ("How to read this notebook"). Neither results file from this plan contains it (tested), but the whole-tree scrub the orchestrator runs after merging may find it in the 01_panel files.
2. The sub-sample and sensitivity results use the shared union span of each split (plan 03-07 key decision), so the descriptive splits resample a slightly longer span than family P alone would need; it affects only these companions.

## Authentication gates

None. No network use; both notebooks ran behind nbrun2's dead proxy and the Bitcoin shift read the committed fixture.

## Known Stubs

None.

## Threat Flags

None new. T-3-39 (a companion used to create a pass) is mitigated by role strings on every companion and the no-verdict-key test; T-3-40 (the band variant applied to the frozen run) by description-only output with no test keys and an empty diff over methodology, research/phase1 and tests/golden; T-3-41 (a different Bitcoin file than the freeze) by the SHA-256 check of the daily fixture against the manifest, asserted in the notebook and again in a test.

## Unverified

- Python 3.14 behaviour (run on the 3.13 dev container only).
- The band-variant intervals for bands with very few prints (Expanding under the frozen edges) rest on a moving-block bootstrap of 91 or 151 prints and are not reliable; they are reported as computed and described as fragile, not interpreted.
- The Stambaugh correlations are single estimates over 152 pairs; no interval is attached because none is pre-registered.

## Self-Check: PASSED

- FOUND: research/phase2/notebooks/04_robustness.{cells.py,ipynb}, research/phase2/notebooks/05_diagnostics.{cells.py,ipynb}, research/phase2/results/04_robustness.json, research/phase2/results/05_diagnostics.json, research/phase2/tests/test_robustness_results.py
- FOUND commits 1e8f5c8, c0b5091 and cfb23f2 (ancestors of HEAD)
- No change under methodology, research/phase1, tests/golden, tests/oracle, docs, protocol.toml, the pinned engine files, protocol_sims, inputs or validate; STATE.md and ROADMAP.md untouched; nothing pushed
