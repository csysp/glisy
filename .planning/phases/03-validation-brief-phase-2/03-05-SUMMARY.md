---
phase: 03-validation-brief-phase-2
plan: 05
subsystem: research-statistics-engine
tags: [research, statistics, resampling, max-t, hodrick, power, pre-hash-simulations, d-09, d-13]
status: complete

requires:
  - phase: 03-validation-brief-phase-2
    provides: plan 03-01 scaffold (scipy and statsmodels in the research group, research/phase2/tests collected, Phase 3 guards)
provides:
  - research/phase2/inference.py - null-imposed circular block resampling, Westfall-Young step-down max-T, Hodrick 1B, Newey-West and Spearman columns
  - research/phase2/power_rules.py - minimum detectable correlation, labels, primary-family evidence bar, wording rule
  - research/phase2/protocol_sims/design_sims.py and design_sims.json - pre-hash planning simulations on synthetic data
  - AST import boundary for the engine, the rules and the simulation script
affects: [03-06, 03-07, 03-08, 03-09, 03-10, 03-11, 03-12]

actuals:
  tokens: 22000   # chars/4 over the six hand-written files (design_sims.json excluded, it is generated)
  tasks: 3
  commits: 4      # MEASURED git rev-list --count plan_head_before..plan_head_after (code commits); the SUMMARY commit follows and is not counted
plan_head_before: 32cb4ecf7f1c6feaed34e09443c9a1fd3d57c75a
plan_head_after: 24c410babab119449096853ec717219783ac767c

tech-stack:
  added: []
  patterns:
    - one random.Random(seed) stream per call, block starts drawn resample by resample and block by block as int(rng.random() * n); no numpy generator in the engine
    - every column of the engine is tested against a brute-force definition written in plain loops in the test file
    - each simulation configuration seeds its own stream from sha256(base seed | label), so one configuration reruns alone

key-files:
  created:
    - research/phase2/inference.py
    - research/phase2/power_rules.py
    - research/phase2/protocol_sims/design_sims.py
    - research/phase2/protocol_sims/design_sims.json
    - research/phase2/tests/test_inference.py
    - research/phase2/tests/test_power_rules.py
    - research/phase2/tests/test_inference_null.py
  modified: []

key-decisions:
  - "null_r returns a dict (r_star, undefined per cell, block, resamples, seed); a constant resampled forward sum is NaN and counted, never dropped, and the correction functions refuse a NaN"
  - "evidence_bar passing is a list of dicts (cell_id, target, h, lag, predictor, r, oos_r, oos_p) so proposed_wording needs only the bar; survivors is a list of cell ids; kept_sign and oos_p are dicts keyed by cell id; threshold is None with no survivors"
  - "survivor threshold is oos_alpha divided by the number of survivors (Bonferroni over survivors), as the plan's planted case (p 0.03 and 0.01 -> only the second passes) requires; full Holm step-down would also pass the 0.03 cell"
  - "minimum detectable correlation planning numbers are medians over 25 synthetic draws, not one path (see Deviations)"

requirements-completed: []

duration: about 75min
completed: 2026-11-19
---

# Phase 3 Plan 05: Statistics engine and pre-hash design simulations Summary

The engine that will produce every p-value and interval (null-imposed circular block resampling, step-down max-T, Hodrick 1B and Newey-West columns), the labelling, evidence-bar and wording rules, and the synthetic-data planning simulations are written, tested against brute-force definitions, and committed before any protocol exists. Nothing here reads the index, a return file or the network.

## What was run and what it showed

| Check | Result |
|-------|--------|
| `uv run --group research pytest research/phase2/tests/test_inference.py -q` (after Task 1) | 22 passed |
| RED for Task 2 (`test_power_rules.py` before `power_rules.py`) | collection error `No module named 'power_rules'`, committed as the RED commit (094bb5b) |
| `pytest test_power_rules.py test_inference.py -q` (after Task 2) | 40 passed |
| `uv run --group research python -I research/phase2/protocol_sims/design_sims.py` | exit 0, no Traceback, `design_sims.json` written; `runtime_s` 72.9 in the committed file |
| `pytest research/phase2/tests/test_inference_null.py -q -m slow` | 2 passed in 4.1 s |
| `pytest research/phase2/tests -q -m "not slow"` | 100 passed, 2 deselected (28 in test_inference.py, 18 in test_power_rules.py, the Plan 03-01 tests the rest) |
| plan acceptance greps | `def stepdown_maxt` 1, `def hodrick_1b` 1, `default_rng\|np.random` 0, `def evidence_bar` 1, standing sentence in power_rules.py 0, `BANNED_PHRASE` in test_power_rules.py 5, `fixtures_returns\|expected_monthly` in design_sims.py 0 |
| JSON acceptance one-liner (`fwer['alpha_0.05']` in [0.02, 0.085]) | exit 0 (0.036667) |
| `git ls-files` for protocol.toml, validate, notebooks, results | empty |
| scoped scrub over my seven files | 8 files scanned, 0 hits |
| slow tests' actual values (seed 20261121, not the JSON's seed) | step-down max-T rejected 14 of 300 null datasets at 5 percent (0.0467); single-cell resampling at h 12, N 93 rejected 12 of 300 (0.04) |
| engine cost (scratch, not committed) | `null_r` for 672 cells and 2,000 resamples took 2.25 s and `stepdown_maxt` 0.06 s; 20,000 resamples was not run, so about 22 s for S2 is an extrapolation; peak memory not measured |

## Planning numbers next to the research's (synthetic data, committed in `design_sims.json`)

| Quantity | This run | RESEARCH | Reading |
|----------|----------|----------|---------|
| Newey-West size, level, h 12, N 93, corr 0 (400 reps) | 0.275 | about 0.27 | agrees |
| Hodrick 1B size, same cell | 0.07 | about 0.07 | agrees |
| Resampling size, same cell | 0.07 | about 0.05 (0.04 in the research table) | higher; 0.07 is 1.6 standard errors above 0.05 at 400 reps. The other seven corr-0 resampling cells are 0.04, 0.0425, 0.0425, 0.0475, 0.05, 0.0525, 0.0525; the 300-rep slow test at the same configuration gave 0.04. Reported as noise, not resolved |
| Stambaugh corr -0.8, N 93, h 12 | Newey-West 0.34, Hodrick 0.07, resampling 0.1025 | Hodrick 8.8 to 10.0, resampling 7.5 to 10.2 | resampling agrees; Hodrick is a little lower |
| FWER of step-down max-T, 28 cells, N 88, 300 datasets | 0.0367 at 0.05 (11 of 300), 0.0333 at 0.04 | 0.047 over 150 datasets | inside the plan's [0.02, 0.085]; leaning conservative (standard error about 0.011) |
| 95th percentile of the max, 28 cells | 2.597, 2.648, 2.639 at N 53, 88, 145 (dgp column) | 2.54, 2.59, 2.67 | within about 0.06; Bonferroni 3.12 |
| 95th percentile of the max, 84 cells | 3.048, 3.092, 2.983 at N 53, 88, 145 | 2.99, 3.04, 3.07 | within about 0.09; Bonferroni 3.43 |
| Level minimum detectable correlation, N 93, h 1, single cell | median 0.30 over 25 draws (range 0.25 to 0.35); critical abs r 0.193 | 0.37; critical abs r 0.20 | **disagrees by about 0.07**; critical values match, the minimum detectable value does not |
| Level, N 93, h 12, single cell | median 0.70, critical abs r 0.553 | 0.75, 0.56 | same pattern, 0.05 lower |
| Level, N 47, h 12, single cell | median 0.80 (range 0.55 to 0.85) | 0.87 | 0.07 lower, same pattern |
| Level, N 47, h 12, 28-cell family level | not reached on the grid in 15 of 25 draws (median None) | not tabulated | the family-wise level is out of reach for that cell |

The disagreement on the minimum detectable correlation is not reconciled. The research's procedure was a scratch script that is not in the repository, so I could not compare the two line by line. Mine follows the plan's stated construction (`y*(rho) = rho z(x) + sqrt(1 - rho^2) z(f*)`, size-corrected power 0.8, grid step 0.05, median of 25 draws). The protocol will compute its own table from the real N, so these are planning numbers; the plan 03-06 author should cite the committed JSON, not the research table, for the minimum detectable values.

## Deviations from Plan

### Design choices where the plan left room

**1. Minimum detectable correlation planning aggregated over 25 draws (not in the plan)**
- **Found during:** Task 3, first full run of `design_sims.py`.
- **Issue:** my first version used one synthetic predictor path per planning cell. For level, N 93, h 1 it gave 0.25, and a scratch check showed the resampling sd of r on that path was 0.094 against 0.104 for iid draws, so the number was driven by one 106-month panel's block-sum variance.
- **Fix:** `run_mdc` now draws 25 independent synthetic datasets per cell and stores the median, minimum, maximum and the count of draws that never reached 80 percent power (`MDC_DATASETS = 25`, written into `config`). The JSON committed is from this second version. The first version's numbers were discarded; they were planning output, not a result, and the change was made on the basis of the path-noise diagnosis, not to move the number toward the research's 0.37 (it did move it from 0.25 to 0.30; the gap to 0.37 remains).
- **Files modified:** research/phase2/protocol_sims/design_sims.py
- **Commit:** 24c410b

**2. Evidence-bar threshold is Bonferroni over survivors**
- The plan text says "Holm over survivors" and also fixes the planted case (two survivors with out-of-sample p 0.03 and 0.01, only the second passes), which only the Bonferroni threshold `oos_alpha / n_survivors` satisfies. Full Holm step-down would also pass the 0.03 cell (0.01 <= 0.025, then 0.03 <= 0.05). I implemented the threshold as the test states it (the first Holm step applied to all survivors; conservative) and wrote it in the docstring. Plan 03-06 should word the protocol's `evidence_bar.steps` the same way; if the owner meant full Holm, that is a pre-hash change to `power_rules.evidence_bar` and its test.

### TDD shape

- Task 1 is a tracer (tests written with the code, no RED-first); its verify was run to green and re-run before expanding (22 passed).
- Task 2 followed RED then GREEN as two commits (094bb5b, 304b1b0).
- Task 3: not RED-first. The boundary and JSON tests check an artifact the script produces, so the script ran first and the tests were written against its output; their teeth are the planted-module tests (every forbidden module, relative import, `open` and `__import__`, each forbidden string) and the `repro_check` re-run, which reproduces a stored configuration exactly.
- One Task 2 test failure on the first GREEN run was a test artifact (a critical value set exactly on an order statistic flipped on the last digit); the test now sits 1e-7 off the order statistic. The module was not changed for it.

Otherwise none: the plan was executed as written.

## Auth gates

None. No network use except `uv` finding the already-locked environment.

## Known Stubs

None.

## Threat Flags

None. The new surface is pure computation on arrays; the threat register (T-3-21 to T-3-24) is covered by the determinism tests, the grep gate, the AST boundary and the banned-phrase tests.

## Things for the orchestrator, plan 03-06 and the owner

- Nothing for the owner to decide. No open item (K24, K27, K30, K33, K35, band variant) was touched.
- Interfaces later plans rely on: `Cell.target` is an integer column number of `monthly`, not a name. `null_r(...)` returns a dict; use `["r_star"]` and `["undefined"]`. `evidence_bar(...)["passing"]` holds dicts; `survivors` holds cell ids. `power_rules.null_r_sd(x, f_star)` is an extra helper (the null sd of r for `power_curve`'s `s0`). `inference.Z975` is the only constant in the engine.
- Plan 03-06 should pin the SHA-256 of `inference.py`, `power_rules.py` and `design_sims.json` (and may cite `design_sims.py`); `.gitattributes` already marks the first two and `protocol_sims/**` as `-text`.
- Unverified: engine peak memory at 672 cells and 20,000 resamples (design target, not measured); Python 3.14 behaviour of these modules (run on the dev container only); the cross-target correlation matrix is an assumed one-factor structure (RESEARCH A8), recorded in the JSON `config`.
- The D-10 pre-check is untouched: no protocol, validate, notebooks or results path was created. STATE.md, ROADMAP.md and every frozen path are untouched; nothing was pushed.

## Self-Check: PASSED

- FOUND: research/phase2/inference.py, power_rules.py, protocol_sims/design_sims.py, protocol_sims/design_sims.json, tests/test_inference.py, tests/test_power_rules.py, tests/test_inference_null.py
- FOUND commits 2050ca3, 094bb5b, 304b1b0, 24c410b (ancestors of HEAD)
