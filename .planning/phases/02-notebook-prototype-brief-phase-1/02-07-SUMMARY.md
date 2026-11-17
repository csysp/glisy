---
phase: 02-notebook-prototype-brief-phase-1
plan: 07
subsystem: research-oracle
tags: [research, oracle, golden, hand-checkable, synthetic-generator]
status: complete

requires:
  - phase: 02-notebook-prototype-brief-phase-1
    provides: plan 02-05 methodology file schema (methodology/gli-v1.0.toml) and loader (liqio.methodology_file)
provides:
  - tests/oracle/plain_oracle.py, a stdlib-only second reading of the written algorithm (load_params, read_long_csv, compute, score_from_signals)
  - tests/oracle/synthetic_inputs.py, a seeded generator (SEED 20261117) for the full-spec synthetic tier (generate, write_long_csv)
  - tests/golden/gli-v1.0/hand/ (toy methodology, long-format inputs, expected.json with a derivation for every value)
  - 19 tests (9 hand tier, 10 guards and generator)
affects: [02-08]

actuals:
  tokens: 30900   # chars/4 over the seven committed files (123,466 characters; expected.json is 66,604 of them)
  tasks: 3
  commits: 3     # measured: git rev-list --count plan_head_before..plan_head_after; the SUMMARY commit follows and is not counted
plan_head_before: cf43e21ed3470bbdaeecbbf9ebd3c994bf2c4529
plan_head_after: df6ff34f8899103f5326f0395af084db02a1f696

tech-stack:
  added: []
  patterns:
    - oracle reads the same TOML schema as the formula but shares no code with it (AST guards both ways)
    - golden values carry the arithmetic that produced them, one derivation string per value
    - helper functions of a base directory so planted-file tests prove each guard has teeth

key-files:
  created:
    - tests/oracle/plain_oracle.py
    - tests/oracle/synthetic_inputs.py
    - tests/golden/gli-v1.0/hand/methodology-toy.toml
    - tests/golden/gli-v1.0/hand/inputs.csv
    - tests/golden/gli-v1.0/hand/expected.json
    - research/phase1/tests/test_oracle_hand.py
    - research/phase1/tests/test_oracle_guards.py
  modified: []

key-decisions:
  - "The oracle's mad1..mad3 and madC columns are the UNSCALED MAD (median of absolute deviations from the window median), as methodology normalisation.mad_definition says; 1.4826 is applied only inside z and Z. Plan 02-08 must compare like with like."
  - "The oracle requires a complete window (exactly normalisation.window months, every pillar present) and refuses min_periods != window or window_includes_t = false; it never computes a short window."
  - "official is None for a month with no complete window, False for a computed month before first_print or in warmup_months, True otherwise."

requirements-completed: [RI-2]

duration: about 70 min
completed: 2026-11-17
---

# Phase 2 Plan 07: Plain-Python test oracle, hand-checkable golden tier and seeded generator Summary

A stdlib-only oracle reads the same methodology TOML schema as the formula and computes every stage from native observations; it reproduces, within relative 1e-9 and absolute 1e-12, a toy golden tier whose 283 recorded values each carry their arithmetic, and a seeded generator supplies the full 120-month synthetic inputs on which the oracle returns finite scores for 2013-12 to 2016-12.

## What was built

**Task 1 (tracer), commit in the log as `test(02-07): toy methodology, hand inputs, one derived print and the plain-Python oracle`.**

- `methodology-toy.toml`: same tables and key names as GLI v1.0, no `[modes]`, no `[fx_series_ecb]`; `[meta] version = "toy-1"`, purpose "hand-checkable golden tier only; not GLI v1.0 (D-19)". Window 4 (so every median is the mean of two middle values), growth legs lag 1 and lag 2, calendar 2020-01 inputs, 2020-03 growth, first print 2020-06. Four inputs (`toy_us_cb` weekly Wednesday average with `min_obs_per_month = 4`, three monthly natives), F = `toy_us_cb`, R = 1.25 x `toy_ea_cb`, M = `toy_us_m2` + 1.25 x `toy_ea_m2`, two-member synthetic dollar index (exponents -0.5 and 0.5, so a daily value is sqrt(jpy / eur)), `min_days_per_month = 3`. It passes `liqio.methodology_file.load_methodology(..., check_hash=False, require_modes=False)` (a test asserts this).
- `inputs.csv`: 135 rows, header `series_id,obs_date,value`, sorted by series then date, values as `repr(float)`. Choices that exercise rules: January, April, July and September have five Wednesdays (mean over five values); the dollar index is exactly 5 on every complete day from January to June (with different rate pairs, all exact in binary), so the 2020-06 window of x3 is all zero; 2020-03 holds one day with only the euro rate and one with only the yen rate, which must not feed the index (a test deletes them and shows nothing changes).
- `plain_oracle.py`: aggregation (avg with minimum count, native), dollar index (daily product on days with every member, monthly mean, minimum days), F, R, M as `sign * scale * value * k` in term order, growth legs with `math.log(a / b)`, pillars, window-local two-stage standardisation with `statistics.median` on every window, clip, left-to-right composite, the two weight-variant second stages, headline with `math.erf`, subscores, lower-inclusive bands from the unrounded score, `Decimal` half-even display, `official`, `weight_sensitive`, and `score_from_signals(x_rows, params, *, weights=None)`.

**Task 2 (commit `test(02-07): hand tier for four print months...`).**

- `expected.json` now holds print months 2020-06 to 2020-09 (52 columns each, both weight variants, `weight_sensitive`) plus a `support_months` block (2020-01 to 2020-05, stage-one columns only) so the earlier x values in each window have their own derivation. Keys: `methodology`, `tolerances`, `months`, `support_months`; each entry is `{"value", "derivation"}`. 283 `"derivation"` strings in all.
- What the four months pin (read from the file, asserted by tests): 2020-06 `z2` is clipped at 3 (raw 7.498...); 2020-06 and 2020-07 have `mad_zero3` true with `z3` 0 (in 2020-07 the window holds three zeros and one non-zero value, so the MAD is still 0); every median is the mean of the two middle values of 4; `weight_sensitive` is true in 2020-06 and 2020-09 and false in 2020-07 and 2020-08; displays 82.0, 94.9, 90.9, 16.0 (2020-09: unrounded 16.03, Tightening).
- `test_oracle_guards.py`: an AST check that every `tests/oracle/*.py` imports only `__future__, tomllib, csv, math, statistics, decimal, datetime, random, json, typing, dataclasses, pathlib, itertools, collections, functools` (a relative import also fails), and a check that no `research/phase1/liqindex/*.py` (the directory does not exist in this tree yet) imports `plain_oracle`, `synthetic_inputs` or anything under `tests.oracle`; a mention in a comment or docstring is not an import. Planted-file tests show both guards fail on a bad import.
- Non-vacuity: changing one hand input (a Wednesday value, a native monthly value, a rate on a complete day) changes the corresponding oracle column and makes the comparison against `expected.json` fail.

**Task 3 (commit `test(02-07): seeded generator...`).**

- `synthetic_inputs.py`: `SEED = 20261117`, `generate(seed=SEED, start="2002-12", end="2016-12")` returns `(series_id, obs_date, value_text)` for the ten inputs and seven H.10 rates; Wednesdays for Fed assets, TGA and ON RRP, Fridays for the Eurosystem, `YYYY-MM` for the six monthly inputs, weekdays minus a fixed rule-based US holiday set for the rates. `random.Random("<seed>:<series id>")` per series (stdlib only), geometric walks with drift and drift regime shifts, native-unit scales, ON RRP zero until 2013-09 and capped at 10 percent of Fed assets, TGA capped at 25 percent of Fed assets, values rounded to 2 decimals (levels) or 4 (rates) and written as `repr`. `write_long_csv(rows, path)` sorts by series then date.
- Tests: deterministic and seed-dependent (same dates, different values), every id in `ALLOWED_SERIES`, weekday and month rules, holidays absent (2013-12-25, 2014-01-01, 2016-07-04), values positive and round-trip, ON RRP never above Fed assets and F positive, CSV round trip through `plain_oracle.read_long_csv`.
- The full-window oracle run: with `methodology/gli-v1.0.toml` and end 2016-12 the oracle returns no score before 2013-12, finite scores (base, both variants, Z, C, three subscores) for all 37 months 2013-12 to 2016-12, `official` False for 2013-12 and True from 2014-01. It runs in well under a second on this machine, so no test carries `@pytest.mark.slow`.

## How the hand values were derived (read this before trusting them)

The expected values were computed by a separate straight-line scratch script (not committed; it hard-codes the toy numbers, uses no loops over the methodology and does not import the oracle) that follows the written algorithm stage by stage and renders each stage's arithmetic into the `derivation` text. Python was the calculator, as the plan allows. A person can redo any value from its derivation with a calculator, for example `g.F` for 2020-06: ln(106 / 107) = -0.00938974035 and ln(106 / 103) = 0.02871010588, so g = 0.5 x 2 x (-0.00938974035) + 0.5 x 1 x 0.02871010588 = 0.004965312591. I spot-checked 2020-09 `g.D` and `x2` again with a separate one-line calculation; they matched to the last digit. I did not redo all 283 derivations by hand; no person other than the script has checked them.

## Deviations from Plan

**Corrections to the oracle after hand values exposed a misreading:** none were needed. The oracle matched every hand value on its first run. This is weaker evidence than it sounds: one author wrote the scratch derivation script and the oracle in the same session, so a shared misreading of the written algorithm would not show. What independence there is comes from two separate code paths (one unrolled for the toy numbers, one driven by the TOML) and from the plan 02-08 comparison with the formula that plan 02-06 writes separately.

**1. [Rule 2 - missing critical functionality] `support_months` block in expected.json.**
- **Found during:** Task 1
- **Issue:** the 2020-06 window of x uses 2020-03 to 2020-05, whose values appear in no print month, so their derivations would be missing.
- **Fix:** added `support_months` (2020-01 to 2020-05, stage-one columns) next to `months`. The plan's acceptance check `sorted(e['months'])` still prints the four print months.
- **Files modified:** tests/golden/gli-v1.0/hand/expected.json
- **Commit:** the Task 1 and Task 2 commits

**2. [Interpretation] Window completeness.** The plan does not say what the oracle does when `min_periods < window`. Methodology text says "no short window", so the oracle raises for that case rather than inventing a short-window rule.

Otherwise the plan executed as written. Plan 02-06's files were never read or imported (`research/phase1/liqindex` does not exist in this tree).

## Things plan 02-08 and the owner should know

- **Column semantics to align with plan 02-06:** the oracle's `mad1..3` and `madC` are unscaled (see key-decisions); `z`, `Z` apply 1.4826. `display` is a string such as `"82.0"`. `official` is None, False or True as described above. If plan 02-06 defines `mad` columns as scaled, the comparison in 02-08 will show it as a systematic factor 1.4826, not a formula error.
- The shared tolerance constants (`REL_TOL = 1e-9`, `ABS_TOL = 1e-12`, comparator `abs(a - b) <= ABS_TOL + REL_TOL * abs(b)`) are defined locally in `test_oracle_hand.py` with a comment naming `liqindex/compare.py` as the shared source; 02-08 should confirm the two agree.
- The oracle reads `methodology/gli-v1.0.toml` with `tomllib` directly and does not check its SHA-256 (the loader's job, tested in plan 02-05). `tests/golden/gli-v1.0/synthetic/` is not written here; plan 02-08 writes it from this generator.
- Decisions: none taken. K24, K26, K27, K30 and K33 are untouched; K38 and K40 readings appear only as the methodology file's working readings, and the toy tier does not depend on them.

## Known Stubs

None. The synthetic values are made up by design (a generator for test input), not a stub standing in for data.

## Threat Flags

None. No network, no secrets, no real data, no new trust boundary. T-2-19 is mitigated as planned (stdlib-only oracle, AST guards both ways, derivations, non-vacuity test); T-2-20 is mitigated by the fixed seed, stdlib `random` and the determinism test.

## Verification run

- `uv run --group research pytest research/phase1/tests/test_oracle_hand.py research/phase1/tests/test_oracle_guards.py research/phase1/tests/test_guards_phase1.py -q`: 40 passed (9 hand, 10 guards and generator, 21 existing phase-1 guards, which accept the `toy_` ids, the new golden tree and `tests/oracle`).
- Acceptance greps: `window = 4` count 1; `grep -c` of numpy, pandas or liqindex imports in `plain_oracle.py` prints 0; `"derivation"` count 283; four print months in `expected.json`; `SEED = 20261117` count 1; `tests/golden/gli-v1.0/synthetic` absent.
- Not run, by the wave rule: the whole suite and the whole-tree scrub check (the orchestrator runs them after merging plans 02-06 and 02-07).

## Self-Check: PASSED

Files found: tests/oracle/plain_oracle.py, tests/oracle/synthetic_inputs.py, tests/golden/gli-v1.0/hand/methodology-toy.toml, inputs.csv, expected.json, research/phase1/tests/test_oracle_hand.py, test_oracle_guards.py. Commits are ancestors of HEAD (three task commits since cf43e21). STATE.md and ROADMAP.md untouched.
