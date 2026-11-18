---
phase: 02-notebook-prototype-brief-phase-1
plan: 10
subsystem: research-modes
tags: [research, modes, flash, nowcast, degraded, inputs-hash, golden-cases, pseudo-real-time]
status: complete

requires:
  - phase: 02-notebook-prototype-brief-phase-1
    provides: plan 02-05 methodology file and loader, 02-06 formula package (stages, pipeline), 02-08 golden conventions, notebook runner nbrun.py
provides:
  - research/phase1/liqindex/modes.py (publication filter, carry rule, frozen yardstick, fresh weight, degraded lists, inputs canonical bytes and hash)
  - research/phase1/cases.py (case lists, builder, writer, CLI)
  - six pinned mode cases (flash, nowcast, degraded; synthetic and real) with their inputs-hash bytes
  - notebook 04_modes with results/04_modes.json (real case outcomes; flash and nowcast error distribution)
affects: [02-13, 02-14, 02-15]

actuals:
  tokens: 22400   # chars/4 over modes.py, cases.py, the notebook cells file and the two new test files (89,541 characters); the 2.6 MB of generated case files and the 286 KB results file are not counted
  tasks: 3
  commits: 3      # measured: git rev-list --count plan_head_before..plan_head_after; the SUMMARY commit follows and is not counted
plan_head_before: ce393d5a4b7daeff5088a766406f000895b2eff0
plan_head_after: 99b640e4f69e362d07e2f594aaae1eff948a0c49

tech-stack:
  added: []
  patterns:
    - mode prints are the formula's own stage functions called on a table whose last rows the mode rules fill (carry, window mean, ECB rates); no stage arithmetic is repeated
    - a 28-day window that straddles two months is averaged by relabelling the month part of its dates, so aggregate_inputs and dollar_index_monthly are reused unchanged
    - case files hold the exact canonical input bytes, so a later implementation can rebuild the hash before it compares values

key-files:
  created:
    - research/phase1/liqindex/modes.py
    - research/phase1/cases.py
    - research/phase1/notebooks/04_modes.cells.py
    - research/phase1/notebooks/04_modes.ipynb
    - research/phase1/results/04_modes.json
    - research/phase1/tests/test_modes.py
    - research/phase1/tests/test_cases.py
    - tests/golden/gli-v1.0/synthetic/cases/flash-2015-06.json
    - tests/golden/gli-v1.0/synthetic/cases/nowcast-2015-07-13.json
    - tests/golden/gli-v1.0/synthetic/cases/degraded-2015-06.json
    - tests/golden/gli-v1.0/real/cases/flash-2025-10.json
    - tests/golden/gli-v1.0/real/cases/nowcast-2025-11-17.json
    - tests/golden/gli-v1.0/real/cases/degraded-2025-10.json
  modified:
    - research/phase1/tests/test_golden_format.py

key-decisions:
  - "none taken: every reading below is a working reading for gate G2 with its alternative named"

requirements-completed: [RI-1, RI-2]

duration: about 2 h
completed: 2026-11-18
---

# Phase 2 Plan 10: Flash, nowcast and degraded mode prints Summary

The `[modes.*]` rules of the methodology file are implemented in `liqindex/modes.py` on top of the formula's own stage functions, pinned in six golden cases with their inputs hashes (three from the synthetic tier, three from the recorded real inputs), and measured: over 129 months (2016-01 to 2026-09) the flash differs from the later official score by 4.46 points on average in absolute terms and lands in the same band 76 percent of the time; the weekly nowcast by 5.20 points and 75 percent.

## What was built

**Task 1 (tracer), commit 4ebda3e.** `liqindex/modes.py` and `cases.py`; `flash-2015-06.json` written; `test_modes.py` started. A synthetic flash print goes through the publication filter, the frozen yardstick and the stage functions to a case file with its hash. The whole module was written in this commit (nowcast, official and carry are in it), and `test_modes.py` already held the later tests, so the tracer commit is larger than the plan's tracer.

**Task 2, commit 9282d90.** The other five case files, `test_cases.py`, the key-set change in `test_golden_format.py`, and the 28-day boundary-day test.

**Task 3, commit 99b640e.** Notebook `04_modes` (executed with nbrun, offline), `results/04_modes.json`, and the recomputation tests.

## The rules as implemented

| Rule | Where | Reading |
|---|---|---|
| Publication filter | `published_on`, `pseudo_real_time` | the three publication forms of the file; the filter is a vectorised inverse and a test compares it with `published_on` for every row at four as-of dates |
| Carry | `carry_level`, `_carry_trailing` | `L_last * exp(gbar * h)`; applied to every month from the last observed one up to the reference month (see reading 3) |
| Frozen yardstick | `compute_print` | `last_complete_month` of the filtered observations, `compute_monthly` to that month, then `apply_yardstick` with its medians and MADs; the composite is `stage_two` on one window row, Z is `apply_yardstick` with the frozen stage-two yardstick of each weight variant |
| Official with a missing input | `compute_print(kind="official")` | monthly values with the carried rows filled, then `pipeline.score_from_signals` on the 120-month window |
| Fresh weight | `_fresh_weights` | unit weights from `[[modes.fresh_weight_units]]`; level shares of R and M terms come from `stages.aggregate_levels` on one-term aggregates |
| Inputs hash | `inputs_canonical`, `inputs_hash` | sorted-key, whitespace-free JSON of the methodology hash, kind, reference period, as-of date and `[obs_date, repr(float(value))]` per consumed series from month t-131 (yardstick month minus 131 for flash and nowcast) to the end of t |

No second formula path: when nothing is carried, an official mode print equals the last row of `compute_monthly` for the same month (score, Z, three z, three sub-scores, variant scores and bands, display, weight-sensitive flag); a test checks it. Every flash print is checked in `test_modes.py` against the frozen-yardstick arithmetic written out in plain Python (clip, composite, erf).

`stages.py` and `pipeline.py` were not edited. Every needed stage function existed, so nothing was composed around a missing one. The only underscore-named call into the package is `pipeline._variant_weights` (the list of weight variants).

## The six cases

| Case | Kind | Reference month, as-of | Outcome |
|---|---|---|---|
| synthetic flash-2015-06 | flash | 2015-06, Mon 2015-07-06 | yardstick month 2015-05; five monthly inputs carried; nothing partial (the last June Friday is out on 2015-06-30) |
| synthetic nowcast-2015-07-13 | nowcast | 2015-07, Mon 2015-07-13 | six monthly inputs carried; `ea_eurosystem_assets` partial (Friday 07-10 is out on Tuesday 07-14) |
| synthetic degraded-2015-06 | official | 2015-06, Fri 2015-07-31, `cn_m2` cut after 2015-02 | `cn_m2` carried four months and stale (age 153 days); fresh weight 0.845 |
| real flash-2025-10 | flash | 2025-10, Mon 2025-11-03 | score 31.2 Neutral (official of 2025-10: 29.4 Tightening); six monthly inputs carried; `ea_eurosystem_assets` partial; yardstick 2025-09; fresh weight 0.526 |
| real nowcast-2025-11-17 | nowcast | 2025-11, Mon 2025-11-17 | score 25.9 Tightening (official of 2025-11: 31.2 Neutral); same lists; fresh weight 0.526 |
| real degraded-2025-10 | official | 2025-10, Thu 2025-11-20 | `us_m2` and `ea_m2` carried (both published 2025-11-27); score 28.9 Tightening; fresh weight 0.853 |

All six dates fell on the stated weekdays and every input was present; no as-of date was moved. Real cases are labelled "pseudo-real-time, current vintage"; synthetic cases say "synthetic tier (made-up inputs, not real data); pseudo-real-time" and the degraded one names the cut. The synthetic ECB reference series are derived from the tier's H.10 rates (rounded to four decimals as the ECB publishes them) and are labelled synthetic in `cases.py`.

Each case file holds the canonical bytes (0.56 to 1.05 MB each; 5.7 MB in all) so that the hash can be rebuilt in any language.

## The mode-error distribution (cell c07 of `04_modes`)

Every figure below is read from `research/phase1/results/04_modes.json`, written by the executed notebook (cells c04 to c08). Difference = mode score minus the official score of the same month (all current-vintage data, H.10 rates). 129 months, 2016-01 to 2026-09 (the last complete month); 690 prints computed, none not computable.

| | count | mean | sd (n-1) | mean abs | 5th | 50th | 95th | same band |
|---|---|---|---|---|---|---|---|---|
| flash (first Monday of M+1) | 129 | -0.19 | 6.36 | 4.46 | -8.94 | +0.00 | +11.74 | 76.0 % |
| nowcast (each Monday of M) | 561 | -0.35 | 8.39 | 5.20 | -11.74 | -0.12 | +13.97 | 75.2 % |

Descriptive, not pre-registered (cell c08): the nowcast mean absolute difference falls from 5.98 points on the first Monday of the month to 4.99, 4.73 and 4.05 (Mondays 3, 4, 5); the same-band share stays between 74 and 80 percent.

What I can and cannot say. The largest misses are in 2020-03: the official score is 96.81 and the flash (2020-04-06) is 69.47, the nowcasts 39 to 65. I did not investigate the cause; carried M2 and balance-sheet inputs and the frozen yardstick are candidates, unverified. Flash error by year (mean absolute) runs from 1.76 (2018) to 8.15 (2017). A mean absolute difference of about 4 to 5 points against bands that are 15 to 38 points wide, and about a quarter of prints in another band than the official print, is a fact for the owner's judgement at G2; nothing is tuned or adopted here. History is at current vintage, so these errors exclude source revisions that a live print would meet.

## Working readings for gate G2 (none is a decision)

Where the methodology file or the plan left a reading open, this is what the code does, with the alternative:

1. **Partial.** Flash: an average input is partial when it has fewer than `min_obs_per_month` observations in M or the last expected observation of M (the last occurrence of its weekday) is not yet published; nowcast: when the 28-day window holds fewer than `min_obs_per_month`. Consequence: Eurosystem assets (Friday position, published Tuesday) are partial on nearly every Monday nowcast. A partial input counts as fresh, as the file says; the alternative in the file (a partial month is not fresh) is not adopted.
2. **Official mode, an average input with a short month** (fewer than four observations) is missing, so it is carried; it is not named partial. The mode table says an input missing at the as-of date is carried.
3. **Carry fills every month after the last observed one.** `carry_rule` gives the value at the reference month; the 120-month official window also needs the months in between (a series cut after 2015-02 has no March to May), so each missing trailing month is filled by the same rule with its own h. Without it the degraded official print would not exist. A gap inside the history is not filled and makes the window incomplete (a `ValueError`, no print).
4. **Stale is the literal age rule** (as-of date minus the last day of the latest observed period, above 75 days), for any input, carried or not. An input can be stale without being carried only if the as-of date is more than 75 days after the reference month, which no mode schedule produces.
5. **The synthetic dollar index is never carried.** With fewer than 15 usable days in the reference window the print is not computed. It is not listed in `partial`; its unit is fresh whenever the print exists.
6. **Fresh-weight level shares** are taken at the yardstick month for flash and nowcast and at the reference month for official (which has no yardstick).
7. **The as-of date is in the canonical bytes for every kind, official included.** ARCHITECTURE omits it for official ("data, not date, decides"); here the as-of date decides which observations were published (pseudo-real-time), so it is part of the input. Deviation from the architecture text; no D-number to record it in yet.
8. **Nowcast and flash lagged levels** are the official monthly values of H.10-based history; only the reference month's dollar index is ECB-based.

## Deviations from Plan

**1. [Rule 3 - blocking] `test_golden_format.py` edited (not in `files_modified`).** Its check required every file under a `cases` folder to carry the signal-level key set, which the new case files cannot have, and the plan's own verify command runs that file. `check_json` now accepts the mode-case key set when `kind` is flash, nowcast or official, and also checks that `inputs_hash` is the SHA-256 of `inputs_canonical`; a test plants a missing key and a wrong hash. The signal-level rule is unchanged. Plan 02-13 may want to fold this into its own rules.

**2. [Interpretation] Result keys.** `compute_print` also returns `x` (the pillar signals at the reference month), `yardstick` (the frozen medians and MADs), `fresh_units` and `carry_detail`; the case files pin them. The plan listed fewer keys.

**3. [TDD] No red run.** `modes.py` was written whole before its tests, so the unit tests passed at first run and there is no red commit. Evidence that the tests can fail: nine mutations of `modes.py` (stale boundary, window length, carry exponent, following-Monday inclusion, partial rule, lag boundary, partial counted as not fresh, variant yardstick, carried flag) were each caught by `test_modes.py`; one survived at first (the 28-day window was only tested far from its boundary), a boundary-day test was added, and the mutation was then caught. The red-evidence classifier was not run. Planted damage is also caught in `test_cases.py` (a score moved by 1e-6, a changed byte, a wrong hash, a look-ahead observation) and in the stored-difference recomputation.

**4. [Process] Tracer commit is larger than the plan's tracer** (see Task 1 above).

Otherwise the plan executed as written. No as-of date was moved.

## Verification run

All in this worktree with `uv run --group research`:
- Task 1: `cases.py --tier synthetic --only flash-2015-06` exit 0, `test_modes.py` and `test_import_boundary.py` passed (49 tests; `modes.py` passes the AST import boundary).
- Task 2: `cases.py --tier all` exit 0 (six files, 2.6 s); `test_modes.py test_cases.py test_golden_format.py` 86 passed.
- Task 3: `nbrun.py 04_modes` exit 0 (about 6 minutes); `test_modes.py test_cases.py test_guards_phase1.py` 96 passed; final scoped run of those plus `test_import_boundary.py` and `test_golden_format.py`: 118 passed.
- Acceptance greps: real cases 3, synthetic mode cases 3, the label appears in the real degraded file, `"mode_errors"` once in the results file, `pseudo-real-time` twice in the cells file, one `"inputs_hash"` in the flash file, `apply_yardstick` three times in `modes.py`.
- `git diff` against the plan base shows no change to `methodology/`, `research/phase1/preregistered.toml`, `stages.py`, `pipeline.py`, `STATE.md` or `ROADMAP.md`. No network call (the notebook runs with the dead proxy), no package install, nothing pushed, no returns or price series touched.
- A second execution of the notebook (results redirected to a scratch directory) wrote a notebook and a results file byte-identical to the committed ones (`cmp`).

Not run: the whole suite and the whole-tree scrub check (left to the orchestrator after the wave merge); Python 3.12 or 3.14 (the research group runs 3.13); the generic notebook re-execution test (another plan owns it).

## Things the next plans should know

- `cases.build_case(case, obs, params, digest, tier=...)` is the one way a case is rebuilt; `goldens._compare_json` compares a committed case with a rebuilt one (floats within the shared tolerances, the rest exactly). Plan 02-13's manifest needs to list the six new files and their sizes (the largest is 1.05 MB).
- The G2 document can cite `results/04_modes.json` keys `real_cases`, `mode_errors`, `nowcast_by_monday` and `statements` (each carries its cell id). Open items for the owner: readings 1 to 8 above, and whether an error of this size (about a quarter of prints in another band than the official one) is acceptable for flash and nowcast in the service.
- Decisions: none taken. K24, K26, K27, K30 and K33 are untouched; K38 S7 and K40 appear only as the methodology file's working readings.

## Known Stubs

None. The synthetic tier is made-up by design, labelled as such in every file that carries it.

## Threat Flags

None. T-2-25 (look-ahead) is mitigated as planned: the publication filter, a test that no consumed observation is published after the as-of date (replayed on all six case files, with a planted look-ahead observation found), and the label. T-2-26 (hash drift across languages) is mitigated: canonical JSON with repr floats and no computed float, hash recomputed from the stored bytes in `test_cases.py` and checked again in `test_golden_format.py`.

## Self-Check: PASSED

Files found: `liqindex/modes.py`, `cases.py`, `notebooks/04_modes.{cells.py,ipynb}`, `results/04_modes.json`, `tests/test_modes.py`, `tests/test_cases.py`, the six case files under `tests/golden/gli-v1.0/`. Commits 4ebda3e, 9282d90 and 99b640e are in the log of HEAD. `STATE.md`, `ROADMAP.md`, the methodology file and the pre-registered file are untouched.
