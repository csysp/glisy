---
phase: 02-notebook-prototype-brief-phase-1
plan: 04
subsystem: research-preregistration
tags: [research, pre-registration, statistics, bootstrap, surrogates, g2-triggers]
status: complete

requires:
  - phase: 02-notebook-prototype-brief-phase-1
    provides: plan 02-01 scaffold (conftest repo_root fixture, .gitattributes -text lines, pyproject pythonpath and slow marker, guard tests)
provides:
  - research/phase1/preregistered.toml with its SHA-256 (67972ef4362cc6af9b32143c784d4d7f1d45be88bf6f852e8994206dff5c9671), committed before any index module, notebook, results file or golden
  - research/phase1/g2stats.py (band shares, distance, phase surrogates, surrogate trigger, block bootstraps, Pearson, AR(1) columns, calibration harness)
  - git-history proof of pre-registration order (V-13) with a reusable helper prereg_precedes
affects: [02-05, 02-06, 02-07, 02-08, 02-09, 02-10, 02-11, 02-12, 02-13, 02-14, 02-15]

actuals:
  tokens: 13400   # chars/4 over the realized diff (53,639 characters in the six files, hash file excluded)
  tasks: 3
  commits: 5
plan_head_before: db5802bc21e6ee07603f8d3488d7dc23c137a867
plan_head_after: ac331a983b27dce6e527f6a169e300e1a8e648af

tech-stack:
  added: []
  patterns:
    - rule numbers live only in preregistered.toml and reach g2stats through arguments; g2stats holds no rule constants
    - one stdlib random.Random stream per call, phases and AR(1) innovations drawn in a documented order
    - checker helpers take a repo path so the same code runs on the real checkout and on throwaway repositories

key-files:
  created:
    - research/phase1/preregistered.toml
    - research/phase1/preregistered.toml.sha256
    - research/phase1/g2stats.py
    - research/phase1/tests/test_prereg.py
    - research/phase1/tests/test_g2stats.py
    - research/phase1/tests/test_prereg_order.py
  modified: []

key-decisions:
  - "The pre-registered file was committed alone (e855fbb), before g2stats.py or any test, so the order is visible even inside this plan"
  - "No new dependency; numpy and the standard library only, no scipy"

requirements-completed: []

duration: 12min
completed: 2026-11-17
---

# Phase 2 Plan 04: Pre-registered G2 rules and statistics Summary

The G2 rules (band trigger, calibration with its pre-committed fallback, correlation trigger, descriptive bootstrap intervals, 29-variant grid, 14 diagnostics) are committed with their SHA-256 before any index code exists, and `g2stats.py` plus a git-ancestry test are in place to evaluate and enforce them. No index value was computed, no network call was made, no data file was read.

## What was built

**Task 1 (tracer), commits e855fbb and dcbce6a.** `research/phase1/preregistered.toml` was written by hand with the tables the plan names and committed on its own in e855fbb together with `preregistered.toml.sha256` (sha256sum format, digest above). The second commit dcbce6a adds `g2stats.py` (`band_index`, `band_shares`, `tv_distance`, `phase_surrogate`, `surrogate_trigger`) and `test_prereg.py`. The band rule is fixed as: total-variation distance against (0.16, 0.15, 0.38, 0.15, 0.16); 2000 multivariate phase surrogates through the full two-stage pipeline; seed 20261117; met if and only if at most 99 surrogate distances are at least the observed one. Calibration is fixed at AR(1) rho 0.5 and 0.9, 300 replications, 199 surrogates (at most 9 per replication), rejection rate at most 0.09, through the real pipeline in plan 02-09. The fallback if calibration fails is also fixed now: `max_count` 49 (4 per replication), calibration rerun once with the same seeds, and the verdict reported as not determinable if it still fails. The tracer verdict on three synthetic seeded AR(1)-like columns (stand-in single-stage score function defined in the test, 99 surrogates) returns all eight result keys, `p_value == (1 + count_ge) / 100`, and is identical on a rerun with the same seed.

**Task 2 (TDD), commits 0ed5693 (RED) and 089fb3a (GREEN).** `mbb_band_ci`, `mbb_corr_ci`, `pearson`, `ar1_columns` and `calibrate` were added. `calibrate` and `surrogate_trigger` share one internal loop, so the calibration measures the same code that produces the published verdict; one `random.Random(seed)` stream draws each replication's AR(1) data and then its surrogate phases.

**Task 3 (TDD-labelled), commit ac331a9.** `test_prereg_order.py` defines `prereg_precedes(repo, prereg_path, guarded_roots)`, which lists files committed at HEAD under `research/phase1/liqindex`, `research/phase1/notebooks`, `research/phase1/results` and `tests/golden`, finds each one's adding commit (`git log --diff-filter=A`, last line) and requires `git merge-base --is-ancestor` to succeed for every commit that touched the pre-registered file, with the commits differing. It is exercised on throwaway repositories for: guarded file before the rules (violation), after (pass), same commit (violation), rules edited after a notebook exists (violation), no rules file at all (violation), untracked guarded file (ignored), empty repository (vacuous). It also holds the notebook first-code-cell hash check (vacuous until a notebook exists, with a synthetic notebook unit test).

## Verification (all run in this worktree, scoped to this plan's files)

- `uv run --group research pytest research/phase1/tests/test_prereg.py -q`: 7 passed.
- Hash check one-liner: `hash ok`. Variant grid: `29 11`. `grep -c '^\[band_trigger\]'`: 1.
- `uv run --group research pytest research/phase1/tests/test_g2stats.py -q -m "not slow"`: 11 passed, 1 deselected. `-m slow`: 1 passed (33 s).
- `uv run --group research pytest research/phase1/tests/test_prereg_order.py research/phase1/tests/test_prereg.py -q -rs`: 18 passed, 0 skipped.
- Combined scoped run with `test_guards_phase1.py` (naming, no-returns, K36 guards over the new files): 50 passed.
- `grep -c 'def calibrate'`: 1. `grep -c 'import scipy\|from scipy'`: 0. `research/phase1/liqindex`, `notebooks`, `results` and `tests/golden` do not exist.
- Not run (same-wave isolation): the whole suite and the unscoped scrub check; the orchestrator runs them after the merge.

The slow stand-in calibration (rho 0.5, 100 replications, 99 surrogates, at most 4 per replication, seed 20261118) gave 6 rejections in 100 (rate 0.06), measured by running the same call outside pytest. This is a harness check on a single-stage stand-in, not a calibration of the real pipeline; that is plan 02-09's job and nothing here says it will pass.

## TDD Gate Compliance

The plan is `type: execute`, so the plan-level gate is not enforced. Task 2: `test(02-04)` 0ed5693 precedes `feat(02-04)` 089fb3a.

- **RED, task 2:** 5 of 11 non-slow tests failed, each with `AttributeError: module 'g2stats' has no attribute ...` for `mbb_band_ci`, `pearson`, `mbb_corr_ci`, `ar1_columns` and `calibrate`; the other 6 already passed because they test Task 1's functions. Semantic assessment: the target tests ran and failed on the missing feature, not on collection, import or fixture faults, but the failure is an attribute error rather than an assertion, which a strict classifier may call a non-assertion failure. `gsd_run check tdd-red-evidence` was not run (no record file produced), as in plan 02-01. One test of mine was wrong at first (a miscounted expected share list in `test_band_shares`); it was corrected before the RED commit, and no implementation was changed for it.
- **GREEN:** all 11 non-slow and the 1 slow test pass.
- **Task 3:** no RED commit. The helper under test lives in the test file itself, so a test cannot fail before the helper exists; its proof is the planted-repository tests, which fail if the check is removed or inverted (not mutation-run here).

## Deviations from Plan

**1. [Process] Task 1 is two commits, not one.** The plan says to commit the pre-registered file in the task's commit; it was committed alone first (e855fbb) and the module and tests followed (dcbce6a), so the rules precede every other file of this plan too. No content change.

**2. [Rule 2 - correctness] Validation and return shapes the plan left open.** `surrogate_trigger` checks that expected shares sum to 1 and have one more entry than the edges; `band_index` rejects non-finite scores; `pearson` raises on constant input rather than returning NaN; `ar1_columns` requires |rho| below 1. `tv_star_quantiles` is a dict with keys `p05`, `p50`, `p95`. `mbb_band_ci` and `mbb_corr_ci` return dicts (`lower`, `upper`, plus `n`, `block`, `resamples`, `seed`; the correlation version adds `r` and `undefined`, the number of resamples with a constant column excluded from the percentiles). Later plans should read these keys.

**3. [Rule 1 - reading of the report] Pillar-1 split wording.** The plan's text for `split_50_50` named no definition; it is written from the report's table (x1 = 0.5 g(F) + 0.5 g(R)), and `split_dollar_sum` is x1 = g(F + R) with R the foreign balance sheets.

Additional descriptive keys not named in the plan were added to the file (`statistic_definition`, `unit`, `exclude_kind`, `legacy_levels`, `first_month`, `percentiles`, notes). All are inside the hashed file and none changes a rule.

No change to `docs/DECISIONS.md` rows; no deviation from the brief or report.

## Open points for the orchestrator or the owner

- **Order test after the merge.** The test passed here on a linear history and on throwaway repositories; it has not been run on the merged history of the three parallel plans. It should pass as long as no merged plan adds a guarded path before this plan's commit e855fbb is an ancestor of the merge. Re-run `test_prereg_order.py` after merging.
- **K38 and K40 working readings.** The file records the ON RRP Wednesday stock as frozen (D-24, K40) and the operation-day average as the reported variant, and the Japan M2+CDs splice as frozen (D-26) with no-splice as the variant; both are written as working readings for G2, not decided. K24, K26, K27, K30 and K33 are untouched.
- **Fallback rule.** The pre-committed alternative (max count 49 of 2000) is a proposal that the owner approved only in shape (D-30). If the real-pipeline calibration in plan 02-09 passes at 99, it is never used.
- **Interpretation to confirm.** The 2020 distortion range, the US M2 range and the first-print wording are copied from the plan; "us_m2 = [2020-04, 2020-07]" is stored as an inclusive month range, noted in the file.
- **Calibration length.** The file says `119 + N`, with N from the inputs before any index value exists; plan 02-09 must fix that number before running.

## Known Stubs

None.

## Threat Flags

None. No network, no data read, no new file-access surface; the git history is read through `git` subprocess calls with fixed arguments in a test. T-2-13 (rules edited after the first look) is mitigated by commit order, the stored hash and `test_prereg_order.py`; T-2-14 (irreproducible random numbers) by the stdlib stream with fixed seeds and the determinism tests.

## Self-Check: PASSED

All six created files exist at their paths; the five commits (e855fbb, dcbce6a, 0ed5693, 089fb3a, ac331a9) are ancestors of HEAD; the tests listed under Verification were run after the last code commit.
