---
phase: 02-notebook-prototype-brief-phase-1
plan: 10
subsystem: research-modes
tags: [research, modes, flash, nowcast, degraded, inputs-hash, golden-cases, pseudo-real-time]
status: complete

requires:
  - phase: 02-notebook-prototype-brief-phase-1
    provides: plan 02-06 formula package (stages, pipeline), 02-05 methodology file with the [modes] tables, 02-08 goldens writer and comparator, 02-02/02-03 recorded inputs
provides:
  - research/phase1/liqindex/modes.py (published_on, publication_dates, with_publication, pseudo_real_time, carry_level, compute_print, inputs_canonical, inputs_hash, series_needed)
  - research/phase1/cases.py (SYNTHETIC_CASES, REAL_CASES, build_case, write_cases, main, mondays_of, next_month, synthetic_obs, real_obs)
  - six golden mode cases with canonical inputs bytes and SHA-256 (synthetic and real tiers)
  - notebook 04_modes and results/04_modes.json (real case summaries, mode-error distribution, 690 per-print differences)
  - mode-case rules in test_golden_format.py (hash recompute, canonical form, as-of rule)
affects: [02-13, 02-14, 02-15]

actuals:
  tokens: 23300   # chars/4 over the 5 new code, test and cells files (85,136 characters) plus the goldens.py and test_golden_format.py edits (about 7,000); generated JSON (6 case files, results, ipynb) not counted
  tasks: 3
  commits: 3      # measured: git rev-list --count plan_head_before..plan_head_after; the SUMMARY commit follows and is not counted
plan_head_before: ce393d5a4b7daeff5088a766406f000895b2eff0
plan_head_after: 1b433f335350e3b0c6b1287c98ffa7987bb5f438

tech-stack:
  added: []
  patterns:
    - a mode print is the formula's own stage functions plus a publication filter, a carry fill, a frozen yardstick and named degraded lists; no second formula path
    - a precomputed publication-date column makes repeated as-of filters cheap and exact (the scalar rule and the vector rule are tested equal on every synthetic row)
    - case files carry the canonical bytes of the inputs and their hash; replay rebuilds the case from the inputs and compares leaf by leaf with the shared tolerances

key-files:
  created:
    - research/phase1/liqindex/modes.py
    - research/phase1/cases.py
    - research/phase1/tests/test_modes.py
    - research/phase1/tests/test_cases.py
    - research/phase1/notebooks/04_modes.cells.py
    - research/phase1/notebooks/04_modes.ipynb
    - research/phase1/results/04_modes.json
    - tests/golden/gli-v1.0/synthetic/cases/flash-2015-06.json
    - tests/golden/gli-v1.0/synthetic/cases/nowcast-2015-07-13.json
    - tests/golden/gli-v1.0/synthetic/cases/degraded-2015-06.json
    - tests/golden/gli-v1.0/real/cases/flash-2025-10.json
    - tests/golden/gli-v1.0/real/cases/nowcast-2025-11-17.json
    - tests/golden/gli-v1.0/real/cases/degraded-2025-10.json
  modified:
    - research/phase1/goldens.py
    - research/phase1/tests/test_golden_format.py

key-decisions:
  - "The inputs hash of an official print omits asof_date (data, not date, decides), as ARCHITECTURE 'Inputs hash' says; flash and nowcast include it"
  - "A carried input is filled for every month after its last observed month up to the reference month, so an official window stays complete"
  - "The nowcast's partial rule: partial when any expected weekday observation in the 28-day window is not yet published; the flash's: the month's last expected observation is not yet published"
  - "Synthetic ECB reference rates are derived in cases.py (not in inputs.csv) and rounded to 6 decimals"

requirements-completed: [RI-1, RI-2]

duration: about 95 min
completed: 2026-11-18
---

# Phase 2 Plan 10: Flash, nowcast and degraded prints, six golden cases and the mode-error distribution Summary

Flash, nowcast and official-with-missing-input prints are implemented from the `[modes]` tables on top of the formula's own stage functions, pinned in six golden cases (three real, three synthetic) with the canonical bytes and SHA-256 of the inputs each consumed, and measured against the official print in an executed notebook: over 129 months the flash has a mean absolute error of 4.46 index points and lands in the official band 76.0 percent of the time; the nowcast 5.20 points and 75.2 percent (pseudo-real-time, current vintage).

## What was built

**Task 1 (tracer), commit becc982.** `liqindex/modes.py` and `cases.py`; one synthetic flash print (2015-06 at Monday 2015-07-06) runs from the publication filter through the frozen yardstick and the stage functions to `flash-2015-06.json` with its inputs hash. Tracer verify passed (cases CLI exit 0, 59 tests including the import-boundary test); the other tasks followed on a proven slice.

**Task 2, commit 18e9846.** Nowcast, official-with-missing-input, staleness, carry fill and fresh weight; all six case files; `test_cases.py`; mode-case rules in `test_golden_format.py`; `test_modes.py` grown to 36 tests.

**Task 3, commit 1b433f3.** Notebook `04_modes` (11 cells, first code cell is `print_hashes()`, canonical Sources cell, results written by the last cell) and `results/04_modes.json` with `real_cases`, `mode_errors`, `mode_error_rows` (690), `mode_error_failed` (0) and `history_end`. Four tests on the results (V-20 recomputation, row coverage, cell citations, labels and sources).

### How the rules are implemented (all read from `[modes]`, none hard-coded)

- **Publication filter.** `published_on` follows each series' `publication` table (observation date plus `lag_days`, period end plus `lag_days`, or the Monday after the week for H.10). `publication_dates` is the vector form and is tested equal to the scalar rule on every row of the synthetic tier plus its derived ECB series (about 50,000 rows). `pseudo_real_time` keeps an observation only if published on or before the as-of date (inclusive), and refuses a series with no rule, so an unknown series cannot be kept silently (T-2-25).
- **Reference-month value of each input.** Flash: observations of month M published by the as-of date, averaged when at least one exists; partial when the month's last expected observation (last occurrence of the observation weekday) is not published. Nowcast: mean over the 28 days ending on the as-of date; partial when any expected weekday observation in the window is missing. Monthly inputs: the reference month's published value, else carried. Official: the standard monthly aggregate, carried when missing; partial when its last expected observation is absent.
- **Carry.** `carry_level` is `L_last * exp(gbar * h)`, `gbar` the average monthly log growth over `carry_months`; every month after the last observed one up to the reference month is filled the same way.
- **Frozen yardstick (flash, nowcast).** The latest month that is complete under `history_end_rule` and has a full window, taken from `compute_monthly` on the filtered observations: stage-one medians and MADs per pillar and the stage-two median and MAD of each weight variant. z and Z are formed by `stages.apply_yardstick`, the composite by `stages.stage_two` on a one-month window, the headline, sub-scores and band by `headline`, `subscore` and `band_of`. Official prints go through `pipeline.score_from_signals` (the standard window ending at the reference month).
- **Dollar pillar.** Official: `dollar_index_monthly(source="h10")`. Flash and nowcast: ECB reference rates through the `ecb_members` recipe; the nowcast averages the daily index over the 28-day window.
- **Degraded.** `carried`, `partial`, `stale` (age above 75 days; age is the as-of date minus the last day of the latest observed period) and `degraded` (any of them); `ages` for every input and for the synthetic dollar index; `fresh_weight_share` is the sum of the weights of fresh units (`[[modes.fresh_weight_units]]`), level shares from `stages.aggregate_levels` at the yardstick month (official: the reference month).
- **Inputs hash.** Canonical JSON (sorted keys, no whitespace, ASCII) of the methodology hash, kind, reference period, as-of date (flash and nowcast only) and the consumed observations as `[obs_date, repr(float(value))]`: window start of month t-131 (or yardstick month minus 131) to the end of t, the ten inputs and six H.10 members, plus only the ECB reference-period days for flash and nowcast; no computed float.

## The six cases

All six regenerate byte-identically (`cases.py --tier all`, `git status` clean) and replay from the inputs within the shared tolerances.

| Case | Kind, reference month, as-of | Result | Degraded lists | inputs_hash |
|---|---|---|---|---|
| real flash-2025-10 | flash, 2025-10, Mon 2025-11-03 | 31.2 Neutral (later official 29.4) | carried: jp_boj_assets, cn_pboc_assets, us_m2, ea_m2, jp_m2, cn_m2; partial: ea_eurosystem_assets; fresh weight 0.526 | 19a2eb7e...5a31 |
| real nowcast-2025-11-17 | nowcast, 2025-11, Mon 2025-11-17 | 25.9 Tightening (later official 31.2) | same carried list; partial: ea_eurosystem_assets; fresh weight 0.526 | cec76727...7187729 |
| real degraded-2025-10 | official, 2025-10, Thu 2025-11-20 | 28.9 Tightening (later official 29.4) | carried: us_m2, ea_m2 (published 2025-11-27); fresh weight 0.853 | 910aec29...c0432bc |
| synthetic flash-2015-06 | flash, 2015-06, Mon 2015-07-06 | 92.0 Abundant | carried 5 monthly inputs | 127091d4...e0115 |
| synthetic nowcast-2015-07-13 | nowcast, 2015-07, Mon 2015-07-13 | 89.2 Abundant | all 6 monthly inputs carried; fresh weight 0.489 | 042c61f4...2132 |
| synthetic degraded-2015-06 | official, 2015-06, Fri 2015-07-31 | 95.4 Abundant | cn_m2 cut after 2015-02: carried and stale (age 153 days); fresh weight 0.845 | df8f30ef...95a3 |

Real cases are labelled "pseudo-real-time, current vintage" (D-13, D-32). Synthetic cases are labelled "synthetic inputs (made up), pseudo-real-time". The as-of dates in the plan needed no change: every input the rules need existed at each date.

## Mode-error distribution (notebook 04_modes, cells c06 and c07; pseudo-real-time, current vintage)

Pre-registered definition: every month from 2016-01 to the last complete month (2026-09), the flash on the first Monday of M+1 and a nowcast on every Monday of M, against the official print of M. 129 months, 690 prints, none failed. Difference = mode score minus official score, in index points; standard deviation is the sample (n-1) one.

| | n | mean | sd | MAE | p5 | p50 | p95 | same band |
|---|---|---|---|---|---|---|---|---|
| flash | 129 | -0.19 | 6.36 | 4.46 | -8.94 | 0.00 | 11.74 | 76.0% |
| nowcast | 561 | -0.35 | 8.39 | 5.20 | -11.74 | -0.12 | 13.97 | 75.2% |

Nowcast MAE by Monday of the month: 5.98, 5.52, 4.99, 4.73 and 4.05 (fifth Monday, 45 prints). Every print is degraded (monthly inputs of the reference month are never published at a Monday); mean fresh-weight share 0.552 (flash) and 0.530 (nowcast); the euro area balance sheet is partial in 42.6 percent of flashes and in every nowcast. The 2025-11-17 nowcast missed the later official print by 5.3 points and sits in a different band.

Limits, also stated in the notebook: current vintage leaves out revision error, so these are lower bounds on real-time error; prints of one month share a target and most carried inputs, so 129 months, not 690 prints, is the guide to the percentiles; the difference mixes carried inputs, the 28-day against the calendar-month average, ECB against H.10 rates and frozen against window yardstick, and is not decomposed. Whether this error is acceptable is for gate G2, not decided here.

## Deviations from Plan

**1. [Interpretation] The official inputs hash omits `asof_date`.** The plan's behaviour line lists `asof_date` among the canonical fields; ARCHITECTURE "Inputs hash" (the plan's own source for the definition) omits it for official prints because the data, not the date, decides. I followed ARCHITECTURE: flash and nowcast include it, official does not, so two as-of dates that see the same consumed observations give one hash (tested). The case file still carries `asof_date` as a field of its own.

**2. [Rule 3 - Blocking] `goldens._replay_edges` and `test_golden_format.check_json` assumed every file in `cases/` is a signal-level edge case.** Adding the mode cases to the same directory made the edge replay report them as "present in only one" and made the format test reject their keys. Fixed: the edge replay now compares only the two edge case files; `check_json` accepts the mode-case key set when `kind` is flash, nowcast or official; new `check_mode_cases` checks the hash recomputes from the stored bytes, the bytes are canonical JSON, the as-of rule holds and every value is `repr(float)` text; planted bad cases fail each check. Files: `research/phase1/goldens.py`, `research/phase1/tests/test_golden_format.py`. Commit becc982 and 18e9846.

**3. [Interpretation] A carried input is carried for every month after its last observed one.** The plan gives `h` for the reference month only. For an official print the 120-month window would otherwise lose months 2015-03 to 2015-05 in the synthetic degraded case and no print would exist. Gap months are carried with the same rule (their own `h`), so the window stays complete; only the reference month decides the `carried` list. Real degraded case: one month gap (h = 1).

**4. [Composition, recorded as the plan requires] Private stage helpers used.** `stages._daily_dollar_index` (the nowcast's dollar index is the mean of the daily index over a 28-day window that spans two calendar months, so `dollar_index_monthly`'s 15-days-per-month rule cannot apply; also used for the dollar index's age), `pipeline._variant_weights`, `pipeline._last_day` and `pipeline._WEEKDAYS`, all inside the same package. No formula arithmetic was copied: the composite sum is taken from `stages.stage_two` on a one-month window, level shares from `stages.aggregate_levels` with all other inputs set to zero. No edit to `stages.py` or `pipeline.py`.

**5. [Interpretation] Synthetic ECB reference rates are rounded to 6 decimals.** The plan gives the derivation formulas, not the rounding. Rounded so the stored decimal text is the rate and not an artifact of float multiplication order; they exist only inside `cases.synthetic_obs` and the case bytes, not in `inputs.csv` (whose replay is byte-compared).

**6. [Interpretation] The H.10 publication rule is date-granular.** An H.10 rate counts as published on the Monday after its week, so at a Monday as-of date the previous week's rates are in, although the release is in the afternoon. It cannot change a flash or nowcast: they take the reference month's dollar index from ECB rates, and H.10 enters only through earlier, complete months.

**7. [Process] TDD.** The tests were written with or just after the code, not as separate RED commits; their evidence is four mutation runs on `modes.py` (staleness `>` to `>=`, publication `<=` to `<`, carry horizon plus one, nowcast window one day wider). The first three were caught by the existing tests; the window-width mutant first survived because no observation sat on the window edge, so an edge case (as-of Wednesday 2015-07-15, observations on the day before the window and on its first day) was added to `test_the_nowcast_uses_only_the_28_day_window...` and it now kills that mutant. Each mutation was reverted with `git checkout -- <file>`. The red-evidence classifier was not run.

**Total deviations:** 1 Rule 3 fix, 4 interpretations, 1 composition note, 1 process note. Impact: none changes a locked decision; interpretations 1, 3 and 6 are worth a line in `docs/DECISIONS.md` when the freeze plan (02-13) collects them.

## Issues Encountered

None blocking. The first run of every test and of the notebook passed apart from two mistakes in my own tests (a carry test with the missing level in the wrong place; a stray assertion) fixed before commit.

## Known Stubs

None.

## Threat Flags

None. T-2-25 (look-ahead in history cases) is mitigated and tested: the publication filter, `test_no_consumed_observation_is_published_after_the_as_of_date` on all six cases, and `test_a_real_print_is_blind_to_everything_published_after_the_as_of_date` (every observation published after the as-of date is inflated by 10 percent; score and hash do not move), plus the label. T-2-26 (inputs hash drift) is mitigated: canonical JSON, `repr` values, no computed float, the hash recomputed from the stored bytes in `test_cases.py` and in `test_golden_format.py`.

## Verification run

All in this worktree with `uv run --group research`:
- Task 1 verify: `cases.py --tier synthetic --only flash-2015-06` exit 0; `test_modes.py test_import_boundary.py` passed (24 then).
- Task 2 verify: `cases.py --tier all` exit 0; `test_modes.py test_cases.py test_golden_format.py` passed.
- Task 3 verify: `nbrun.py 04_modes.cells.py 04_modes.ipynb` exit 0 (about 2.5 minutes); `test_modes.py test_cases.py test_guards_phase1.py` 93 passed.
- Plan verification: `test_modes.py test_cases.py test_import_boundary.py test_golden_format.py` 101 passed. Whole fast suite `pytest -m "not slow"`: 835 passed, 1 deselected (before the 02-10 tests: 755). Scrub: 861 files, 0 hits.
- Reproducibility: after the last commit the notebook was re-run and `cases.py --tier all` re-run; `git status` clean (ipynb, results JSON and all six case files byte-identical).
- Acceptance: `flash-2015-06.json` non-empty, `"inputs_hash"` count 1, `apply_yardstick` in `modes.py` 4; real cases 3 files, synthetic `flash|nowcast|degraded` 3 files, `pseudo-real-time, current vintage` in the real degraded case 1; `"mode_errors"` in results 1, `pseudo-real-time` in the cells file 4.
- Not run: Python 3.12 or 3.14; another CPU architecture; the red-evidence classifier; a notebook re-execution test (02-15 owns that). `STATE.md`, `ROADMAP.md`, the methodology file (SHA-256 829b5693...), `preregistered.toml`, `stages.py` and `pipeline.py` are unchanged.

## Next phase readiness

- 02-13 (real tier and freeze) can reuse `cases.real_obs`, `cases.build_case` and the mode-case rules in `test_golden_format.py`; the manifest needs the six case files' hashes (the format test already requires the six).
- 02-14/02-15 (PROTOTYPE.md, G2) can cite `results/04_modes.json` keys `real_cases`, `mode_errors`, `mode_error_rows` and the cells c04, c06, c07.
- Open for G2 (working readings, not decided here): the fresh-definition (partial counts as fresh), the 75-day cut-off and the carry window, all from K38 S7. Finding to disclose: every flash and nowcast is degraded by construction (the reference month's monthly inputs are never published at a Monday), so `degraded` carries information only through the named lists and `fresh_weight_share` (about 0.53).

## Self-Check: PASSED

Files found: `research/phase1/liqindex/modes.py`, `research/phase1/cases.py`, `research/phase1/tests/test_modes.py`, `research/phase1/tests/test_cases.py`, `research/phase1/notebooks/04_modes.cells.py`, `research/phase1/notebooks/04_modes.ipynb`, `research/phase1/results/04_modes.json`, the six case files. Commits becc982, 18e9846, 1b433f3 are ancestors of HEAD. STATE.md and ROADMAP.md untouched.
