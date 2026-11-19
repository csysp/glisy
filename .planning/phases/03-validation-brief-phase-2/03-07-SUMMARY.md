---
phase: 03-validation-brief-phase-2
plan: 07
subsystem: research-validation-panel-runner
tags: [research, validation, panel, family-runner, notebooks, re-execution, d-08, d-13]
status: complete

requires:
  - phase: 03-validation-brief-phase-2
    provides: plan 03-02 notebook runner nbrun2, plan 03-03 alignment, plan 03-05 engine and power rules, plan 03-06 protocol, hash and data freeze
provides:
  - research/phase2/validate/panel.py - frozen-input loading with every hash checked, split spans, cell construction (Panel, load_protocol, load_panel, split_span, family_cells, plus Span, CellSpec, cell_specs, split_prints, families, preliminary_dates, check_information_set, autocorrelations)
  - research/phase2/validate/run.py - run_family and run_evidence_bar
  - notebook 01_panel (cells file, executed notebook, results) - descriptive panel facts only
  - research/phase2/tests/test_notebooks_p3_reexecute.py - static and slow re-execution checks that discover every Phase 3 notebook by file name
  - research/phase2/tests/test_validate.py - panel tests on the frozen files and planted copies, runner tests on planted synthetic panels
affects: [03-08, 03-09, 03-10, 03-11, 03-12]

actuals:
  tokens: 17400   # chars/4 over the six hand-written files (69,490 chars); the generated notebook and results file are excluded
  tasks: 2
  commits: 2      # MEASURED git rev-list --count plan_head_before..plan_head_after (code commits); the SUMMARY commit follows and is not counted
plan_head_before: ea411f917a6a943265f7112986ab835fce794fb3
plan_head_after: 87c19e7261e597f94e86c53fc94a17fff2996788

tech-stack:
  added: []
  patterns:
    - one split span shared by every family of a split, so one resampled stream serves P, S1 and S2
    - power draws made once per call from the engine's own block-start and resample-index primitives and proven identical to inference.null_forward_sums
    - planted synthetic panels (real print months and protocol, synthetic data) as the only way the runner is exercised in this plan

key-files:
  created:
    - research/phase2/validate/__init__.py
    - research/phase2/validate/panel.py
    - research/phase2/validate/run.py
    - research/phase2/notebooks/01_panel.cells.py
    - research/phase2/notebooks/01_panel.ipynb
    - research/phase2/results/01_panel.json
    - research/phase2/tests/test_notebooks_p3_reexecute.py
    - research/phase2/tests/test_validate.py
  modified: []

key-decisions:
  - "One span per split, taken over every family's lags and every horizon, shared by all families and by the descriptive splits too (the descriptive splits resample the same union span, not a family-P-only span)"
  - "run_family's power block is the block used for the null (so a block sensitivity reports its own minimum detectable correlations), and the single-cell critical value is inference.maxt_critical_value on that cell's own column at alpha_total"
  - "The power null sd is the cell's sd from the 20,000-draw main resampling (the unit of the critical values), not a second sd from the 2,000 power draws"
  - "Timing of run_family on S2 was measured on a synthetic null panel, not on the real panel (the real runner run belongs to plans 03-08 to 03-10)"

requirements-completed: []

duration: about 60min
completed: 2026-11-19
---

# Phase 3 Plan 07: Panel, family runner and notebook 01_panel Summary

The frozen history and return series load through `validate.panel` with the protocol, history, freeze and return-series digests checked, `validate.run` applies the pre-registered engine to any family and split (proven only on planted synthetic panels), and notebook 01_panel records the descriptive panel facts offline; no statistic pairing the index with a return was computed on real data.

## What was run and what it showed

| Check | Result |
|-------|--------|
| `pytest research/phase2/tests/test_protocol_order.py -q` before the first commit (precondition, D-10) | 19 passed |
| `python -I research/phase2/nbrun2.py research/phase2/notebooks/01_panel.cells.py research/phase2/notebooks/01_panel.ipynb` | exit 0, about 5 s; first code cell printed the protocol digest `3a69019e...6d1be`, the methodology digest `829b5693...800f8c` and the freeze digest `011ea1ec...ffe19` |
| `pytest test_notebooks_p3_reexecute.py test_protocol_order.py test_validate.py -q -m "not slow"` (after Task 1) | 81 passed, 1 deselected, nothing skipped |
| `pytest test_notebooks_p3_reexecute.py -q -m slow` (after Task 1) | 1 passed (01_panel re-executed offline in a fresh kernel, results redirected with `NBRUN_RESULTS_DIR`, every value equal to the committed file) |
| `pytest research/phase2/tests/test_validate.py -q` (after Task 2) | 50 passed (acceptance asked for at least 6) |
| `pytest -m "not slow" -q` (whole fast suite, alone in the wave, after Task 2) | 1385 passed, 9 deselected, 117.7 s (1309 before this plan) |
| `pytest -m slow -q` (whole slow suite, after Task 2) | 9 passed, 1385 deselected, 792.7 s (includes the 01_panel re-execution) |
| `scrub_check.py` (default paths) | 996 files scanned, 0 hits |
| `pytest research/phase2/tests/test_protocol_order.py -q -rs` after both commits | 19 passed, 0 skipped |
| acceptance greps | `"protocol_sha256"` 1 and `preliminary_dates_all_27th` 1 in the results file; `print_hashes` 1, and `import httpx\|import urllib\|pull_returns` 0 in the cells file; `def run_family` 1, `def run_evidence_bar` 1, `20000\|20261118\|0\.04\b` 0 in run.py |
| `git diff --stat` base..HEAD over methodology, research/phase1, tests/golden, tests/oracle, docs, .planning, protocol.toml, the four pinned engine files, protocol_sims and inputs | empty (only the eight new files exist in the diff) |

Wall time of `run_family` with the protocol's settings (20,000 resamples, block 6, 2,000 power resamples) on the FULL split, measured on a synthetic null panel of the real shape (a scratch script; the real return values were not used): family P (28 cells) 3.8 s, S1 (84 cells) 10.4 s, S2 (672 cells) 78.4 s with power and 27.3 s without power. The whole S2 full run is therefore about a minute and a quarter, so the slow re-execution budget of plans 03-09 and 03-10 is comfortable.

## What the panel facts are (from the executed notebook, descriptive only)

- 153 official prints, 2014-01 to 2026-09; return months 2013-12 to 2026-09 (154 rows, seven targets); E, the last common month, is 2026-09; download date 2026-11-19.
- Every print's Preliminary date is the 27th of M+1 and falls before the first admissible return month M+2 (`preliminary_dates_all_27th` true, `preliminary_before_first_admissible_month` true); first Preliminary date 2014-02-27, last 2026-10-27.
- Cells per family: P 28, S1 84, S2 672 in every split. For family P at lag 0 and horizons 1, 3, 6, 12 the number of observations (N) is 151, 149, 146, 140 (full), 58, 56, 53, 47 (in-sample purged), 91, 89, 86, 80 (out-of-sample); these equal the counts the research phase computed independently.
- Split spans (return months resampled): in-sample purged 2014-03 to 2018-12 (58 months), out-of-sample 2019-03 to 2026-09 (91), full 2014-03 to 2026-09 (151); descriptive: in-sample unpurged 2014-03 to 2020-07 (77), before the distortion range 2014-03 to 2021-09 (91), from it 2020-05 to 2026-09 (77).
- Level autocorrelation at lag 1 is 0.942; the analytic effective sample size for the level is about 151 at h=1 and falls to about 16 at h=12 (full split); d1 keeps most of its sample, d3 and d6 lose much of it. This is why most cells are expected to be reported as not determined (D-09).

## Deviations from Plan

### Auto-fixed Issues

None. Notes on how the plan's wording was read (not deviations in behaviour):

- `test_validate.py` is a Task 2 file in the plan, but Task 1's behaviours (hash refusals on planted copies, panel shape, cell counts, windows) need tests, so Task 1 created it with the panel tests and Task 2 appended the runner tests.
- `cell_counts` in the notebook results has one more level than the plan's "family to split to h to lag to N": family, split, `h<h>`, `l<lag>`, predictor, N, because the change predictors lose prints at the start of the history and differ in N from the level.
- `Panel` has one extra trailing field, `freeze` (the parsed manifest, empty for a hand-built panel); the notebook needs the manifest facts and the panel is the object that already holds the verified bytes.
- The result dict of `run_family` has exactly the documented keys; `undefined` is the number of undefined resamples and is always 0 in a returned result because a cell with any undefined resample raises (the engine refuses to correct around it). `run_evidence_bar` adds only `oos_r` to `power_rules.evidence_bar`'s dict. Extra keyword arguments `power_resamples` and `power_seed` on `run_family` (default to the protocol) and `block`, `resamples`, `seed` on `run_evidence_bar` exist so tests and sensitivities can pass small counts.
- The wall-time measurement of S2 used a synthetic null panel because the project rule for this plan is that the runner is not run on the real panel here.

## Decisions Made

- **One span per split for all families** (see key-decisions): the in-sample span is 2014-03 to 2018-12 for P, S1 and S2 alike, so the families of a split share the same resampled draws exactly as the protocol's `null.rng` says. The descriptive splits use the same union-of-lags span; for family P only, that is a slightly longer span than P alone would need (for example in-sample unpurged ends 2020-07). It affects only descriptive companions.
- **Power block and critical values** (see key-decisions): documented in the module docstring and tested (`test_the_shared_power_draws_equal_the_engines_null_forward_sums`, `test_the_power_columns_are_on_the_grid_and_the_family_level_is_not_easier_than_the_single_cell`).
- **No relationship statistic on real data**: the only real-data code paths run in this plan are loading, cell construction, counts, autocorrelation of the index with itself, and return descriptives (each return series on its own).

## Items for the owner and the orchestrator (not decided here)

1. The open owner items from plans 03-05 and 03-06 are unchanged and not touched: the evidence-bar threshold (`oos_alpha` divided by the number of survivors, not full Holm), the CBBTCUSD cross-check outside tolerance (maximum absolute difference 0.0534 against 0.05, one month; copied into `01_panel.json` exactly as the freeze records it, verdict "outside tolerance"), and the unverified Coin Metrics credit/licence and French licence wording.
2. If plan 03-10 wants the descriptive sub-samples to resample a family-P-only span rather than the shared union span, that is a one-line change to `split_span` before any result exists; I chose the shared span for consistency and recorded it.

## Authentication gates

None. No network use; the notebook ran behind nbrun2's dead proxy.

## Known Stubs

None.

## Threat Flags

None new. T-3-30 (altered frozen files) is mitigated by `load_panel`'s four digest checks, each tested on planted copies; T-3-31 (look-ahead) by cells built at M+2+lag and a test that every window of every family and split starts at M+2+lag or later, lies inside its span and begins after the print's Preliminary date; T-3-32 (network in notebooks) by nbrun2's dead proxy and the static scan, which now also forbids `pull_returns` and `freeze_returns`; T-3-33 (unreproducible results) by stdlib-seeded draws from the protocol and the slow re-execution test.

## Unverified

- The runner has run on planted synthetic panels only; its behaviour on the real panel (including the real minimum detectable correlations and whether any real cell has a constant resampled forward sum) is untested until plans 03-08 to 03-10.
- The planted-null tests (no survivor, labels not significant) hold for the seeds used; a null panel has about a 4 percent chance of a family-wise false positive by design, so a different seed could in principle flag a survivor.
- Python 3.14 behaviour (run on the 3.13 dev container only).

## Self-Check: PASSED

- FOUND: research/phase2/validate/{__init__,panel,run}.py, research/phase2/notebooks/01_panel.{cells.py,ipynb}, research/phase2/results/01_panel.json, research/phase2/tests/test_validate.py, research/phase2/tests/test_notebooks_p3_reexecute.py
- FOUND commits 6647d21 and 87c19e7 (ancestors of HEAD)
- No change under methodology, research/phase1, tests/golden, tests/oracle, docs, protocol.toml, the pinned engine files, protocol_sims or inputs; STATE.md and ROADMAP.md untouched; nothing pushed
