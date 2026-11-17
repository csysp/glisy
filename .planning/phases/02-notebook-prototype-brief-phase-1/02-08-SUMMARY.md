---
phase: 02-notebook-prototype-brief-phase-1
plan: 08
subsystem: research-goldens
tags: [research, golden, oracle-agreement, replay, language-neutral]
status: complete

requires:
  - phase: 02-notebook-prototype-brief-phase-1
    provides: plan 02-06 formula package research/phase1/liqindex and comparator
  - phase: 02-notebook-prototype-brief-phase-1
    provides: plan 02-07 plain-Python oracle (tests/oracle), hand tier (tests/golden/gli-v1.0/hand) and seeded generator
provides:
  - research/phase1/goldens.py (writer, reader, build_synthetic, build_edges, replay, CLI)
  - tests/golden/gli-v1.0/synthetic/{inputs.csv, expected_monthly.csv} (168 months, 37 with a score)
  - tests/golden/gli-v1.0/synthetic/cases/{edge-mad-zero.json, edge-clip.json}
  - tests test_golden_replay, test_oracle_agreement, test_hand_tier_formula, test_golden_format (46 tests)
  - one fix to liqindex/pipeline.py (official honours calendar.warmup_months)
affects: [02-09, 02-10, 02-11, 02-12, 02-13, 02-14, 02-15]

actuals:
  tokens: 20200   # chars/4 over the 5 new/edited code and test files plus pipeline.py (80,682 characters); the 861,304 characters of committed generated CSV and JSON are not counted
  tasks: 3
  commits: 3      # measured: git rev-list --count plan_head_before..plan_head_after; the SUMMARY commit follows and is not counted
plan_head_before: 352b1c5a7d8601f6015d1acfb250088681557ad6
plan_head_after: 1ebab3494bd1bcdcfa010bedf31f54ced11fc8e0

tech-stack:
  added: []
  patterns:
    - golden checks are functions of a base directory, so planted bad files prove each check can fail
    - one typing function (goldens.frame_to_records) turns a formula frame into records for the golden writer and for the oracle comparison
    - replay regenerates into a temporary directory and compares with the shared comparator; inputs byte for byte

key-files:
  created:
    - research/phase1/goldens.py
    - tests/golden/gli-v1.0/synthetic/inputs.csv
    - tests/golden/gli-v1.0/synthetic/expected_monthly.csv
    - tests/golden/gli-v1.0/synthetic/cases/edge-mad-zero.json
    - tests/golden/gli-v1.0/synthetic/cases/edge-clip.json
    - research/phase1/tests/test_golden_replay.py
    - research/phase1/tests/test_oracle_agreement.py
    - research/phase1/tests/test_hand_tier_formula.py
    - research/phase1/tests/test_golden_format.py
  modified:
    - research/phase1/liqindex/pipeline.py

key-decisions:
  - "expected_monthly.csv header is period, then stage_columns(params) (the ten agg.<input id> columns first, then STAGE_COLUMNS); a flag of a month with no complete window is an empty field, not false"
  - "official in the formula now honours calendar.warmup_months, as the methodology file and the oracle do"

requirements-completed: [RI-2]

duration: about 55 min
completed: 2026-11-17
---

# Phase 2 Plan 08: Synthetic golden tier, formula-oracle agreement and hand-tier reproduction Summary

The formula (pandas and numpy) and the independent oracle (standard library only) agree on the full synthetic tier at all 168 months and all 58 columns, and the formula reproduces all of the hand tier; the only disagreement found was a latent one in the `official` flag, fixed in the formula. The synthetic tier and two signal-level edge cases are committed as CSV and JSON and replay from the methodology file.

## What was built

**Task 1 (tracer), commit e4ffa0d.** `research/phase1/goldens.py` and the synthetic tier. `build_synthetic` writes `inputs.csv` from `generate(SEED)` (28,804 rows, 10 inputs and 7 H.10 rates, 2002-12 to 2016-12) and `expected_monthly.csv` from `compute_monthly(..., end="2016-12")`, with the formula reading the inputs back from the file it just wrote (floats via `float()` on the text, so the committed inputs are exactly what produced the committed outputs). 168 rows (2003-01 to 2016-12); 37 have a score (2013-12 to 2016-12); 2013-12 has `official` false; no NaN or inf text. `replay` regenerates in a temporary directory and compares: `inputs.csv` byte for byte, `expected_monthly.csv` per row through `compare_rows` (floats within relative 1e-9 and absolute 1e-12, bands, flags, display and `official` exact). Non-vacuity tests: a committed score moved by 1e-6 gives exactly one mismatch naming `2014-06 score`; a changed band or flag, an extra input byte and a missing file each give a mismatch.

**Task 2, commit 1419e43.** `test_oracle_agreement.py` (14 tests) and `test_hand_tier_formula.py` (5 tests); one fix to `liqindex/pipeline.py`.

**Task 3, commit 1ebab34.** `build_edges` and the two cases, replay extended to the edge tier, `test_golden_format.py` (15 tests).

## Formula-oracle reconciliation

This is the first time the formula and the oracle were compared. Result of the first run, before any change to either:

| Check | Result |
|---|---|
| Synthetic tier, 168 months x 58 columns (9,744 cells; 4,443 float cells with a value on both sides), `compare_rows` | 0 mismatches |
| Maximum relative difference over all float cells | 6.751e-13, at (2005-01, `g.D`); a few orders below the 1e-9 tolerance |
| Both readings have a window in exactly the same 37 months (2013-12 to 2016-12); `official` false for 2013-12, true from 2014-01 | agree |
| `score_from_signals` of the formula against the oracle, every print window (37), for base, `w45_35_20` and `equal` weights | agree on score, Z, z at t, band, both MAD-zero flags |
| Formula against the hand tier, 2020-06 to 2020-09 (4 x 52 values) and support months 2020-01 to 2020-05 | all values reproduced |
| Differential runs beyond the committed tier: seeds 1, 2, 3, each complete and with seeded gaps (missing weekly and daily observations, one native month early, one native month in the last month) | 0 mismatches; the gapped runs score 18 of 37 windows and both readings drop the same ones |

**Discrepancy 1 (the only one): `official` and `calendar.warmup_months`.**
- *What differed:* with `warmup_months = ["2013-12", "2014-03"]`, the oracle gave `official = False` for 2014-03 and the formula gave `True`. The formula defined `official` as "score exists and period >= first_print" and did not read `calendar.warmup_months`.
- *How large:* a flag, not a number. For GLI v1.0 as frozen it makes no difference: the only warm-up month is 2013-12, which is before `first_print` 2014-01, so both readings already give the same flags on every committed value. It showed only on a params copy with a later warm-up month (test `test_the_two_readings_agree_on_official_when_warmup_months_reach_past_first_print`).
- *Who was wrong:* the formula. The methodology file lists the warm-up months as a parameter and says that 2013-12 is "computed as a warm-up row that is not an official print"; RESEARCH 4.1 says the same. The oracle read the parameter; the formula left it unread.
- *Evidence:* the test above failed (`assert True is False` on the formula side) before the fix and passes after it.
- *Fix:* `liqindex/pipeline.py`, `official` is now `period >= first_print and period not in warmup_months and score exists` (the key is read with `.get(..., [])`; the file always has it). The oracle was not changed. The synthetic tier was regenerated afterwards and came out byte-identical, so no golden value changed.

No numeric disagreement was found, so no tolerance, hand-tier value, methodology file or pre-registered file was touched. The hand tier was not corrected.

Representation difference, not a discrepancy: for a month with no complete window the oracle returns None for the flags (`mad_zero*`, `official`, `weight_sensitive`) and the formula frame holds False. `goldens.frame_to_records` gives the formula the same None (the golden file leaves the field empty), and the agreement test first checks that both readings have a window in exactly the same months, so the mapping cannot hide a completeness disagreement.

The agreement is a result with a limit stated in the 02-07 summary and still true: the formula and the oracle were written by different agents, but the oracle's author also wrote the hand derivations in the same session, and all three read the same written algorithm (RESEARCH 4.2), so a misreading shared by every reader of that text would not show here. I re-read RESEARCH 4.2 and 4.3 and the design report's formula table against both codes while reconciling, and found them consistent with it.

## Teeth of the checks

- `test_the_agreement_check_has_teeth...`: the formula run with a second stage that adds 1e-6 to Z is reported with `2014-06 Z:` and `2014-06 score:` mismatches.
- Hand tier: multiplying one hand input by 1.01 makes the comparison fail.
- Replay: see Task 1. Edge replay: a score moved by 1e-6 gives one mismatch naming `edge-clip.json.expected.score[5]`; a missing case file is reported.
- Format test: 11 planted bad files (wrong suffix, parquet, wrong header, unsorted rows, exponent value, NaN value, NaN text in expected, wrong expected header, NaN in JSON, broken JSON, wrong case keys) each fail the matching check; a flag holding `yes` and out-of-order periods fail.

I did not run mutations on the formula source in this plan (02-06 did, ten of them); the perturbed-stage test uses the formula's own `stage_two_fn` seam instead.

## Edge cases

Two files under `synthetic/cases/`, keys `case_id, kind, window, weights, x, expected`; `x` is 125 rows of three pillar signals (stdlib `random`, 6 decimals), `expected` holds, for each of the 6 windows, `score`, `Z`, `z_t`, `band_index`, `mad_zero` and `mad_zero_C` (the last is an addition to the plan's list).
- `edge-mad-zero`: x3 is exactly 0.01 over the last 120 rows; the first five rows differ. Every window has a pillar-3 MAD of exactly 0 (the five differing values are fewer than half of any window, so the median is the constant), so z3 = 0 and `mad_zero3` is true in all six windows; the last window holds only constant values. Pillars 1 and 2 and the composite are not flagged.
- `edge-clip`: the last month of x1 is 0.2 (raw z above 3.5 in its window). z1 at that month is exactly 3.0; no other window is clipped; with the clip raised to 1e9 the score at that month differs by more than 0.1 percent, so the composite is built from the clipped z. The oracle reproduces every window of both cases.

## Deviations from Plan

**1. [Interpretation] Header and column list of `expected_monthly.csv`.** The plan says `period` followed by `STAGE_COLUMNS`; 02-06 defined `STAGE_COLUMNS` without the ten `agg.<input id>` columns. The file holds the agg columns too (header `period`, then `stage_columns(params)`), so every stage from native monthly values on is recorded; `test_golden_format` requires the header to end with `STAGE_COLUMNS`. A reader that expects the header to be `period` plus `STAGE_COLUMNS` exactly must skip the first ten columns.

**2. [Interpretation] Empty flags.** A flag with no complete window is an empty field (undefined), not `false`; `official` for 2013-12 is `false`, as the plan requires. Reason: the oracle gives None there and a later implementation should not have to guess.

**3. [Rule 1 - bug in the formula] `official` ignored `warmup_months`.** See "Discrepancy 1".

**4. [Process] Task 1 file contains `build_edges`.** `goldens.py` was written once with the edge builder in it (Task 3 uses it); only Task 3 ran it and committed its outputs.

**5. [TDD] One real RED.** The warm-up test was run against the unfixed formula and failed; the test and the fix are in one commit (1419e43), so the RED is not visible in history. The other new tests ran against existing code and passed first time, so their evidence is the teeth checks above, not a red run. The red-evidence classifier was not run.

**6. [Extra beyond the plan]** Differential runs for seeds 1 to 3 with and without gaps, the warm-up months test and the perturbation test are in `test_oracle_agreement.py`.

Otherwise the plan executed as written. `STATE.md`, `ROADMAP.md`, `methodology/gli-v1.0.toml` (SHA-256 829b5693...), `research/phase1/preregistered.toml`, the hand tier and `tests/oracle/` are unchanged (checked with `git diff` against the plan base). Nothing pushed; no network; no real data touched; no index value from real inputs was computed.

## Things the next plans should know

- Plan 02-13 (real tier) can reuse `goldens.write_expected_monthly`, `read_expected_monthly`, `frame_to_records` and `replay`; `replay("synthetic")` already loads the methodology with its hash check, and `tiers_dir` lets a test replay a damaged copy.
- `goldens.py` puts `research/phase1` and `tests/oracle` on `sys.path` itself because `python -I` drops the script directory; it imports `synthetic_inputs` (the generator), not the oracle.
- `test_golden_format.check_*` functions take a base directory; 02-10 and 02-13 can add rules there. The NaN check is a case-insensitive text search for `nan` or `inf`, so a band name or series id containing those letters would trip it.
- Decisions: none taken. K24, K26, K27, K30 and K33 are untouched; K38 and K40 appear only as the methodology file's working readings.

## Known Stubs

None. The synthetic inputs are made-up by design (generator output, no meaning), not a stub.

## Threat Flags

None. T-2-21 (goldens that pin a misreading) is mitigated as planned: full-stage oracle agreement and hand-tier reproduction before any real value is computed, tolerances unchanged, the one fix recorded, replay and agreement checks shown to fail on planted damage.

## Verification run

All run in this worktree, `uv run --group research`:
- Wave-join step 0 on the merged wave 4 tree: `pytest -q -m "not slow"` 709 passed; `scrub_check.py` 848 files, 0 hits.
- Task 1: `goldens.py --tier synthetic` exit 0; `test_golden_replay.py` 6 passed (12 after Task 3).
- Task 2: `test_oracle_agreement.py test_hand_tier_formula.py test_oracle_hand.py` 22 passed (before the differential tests were added; `test_oracle_agreement.py` is 14 passed now); earlier-plan tests `test_formula_tracer test_stages test_causality test_import_boundary test_dollar_sign test_oracle_guards` 61 passed after the fix.
- Task 3: `test_golden_format.py test_golden_replay.py` 27 passed; whole fast suite 755 passed, 1 deselected; whole-tree scrub: 852 files scanned, 0 hits.
- `goldens.py --tier all` regenerates all four committed files byte-identically (`git status` clean for them).
- Acceptance greps: `head -1 inputs.csv` is `series_id,obs_date,value`; `grep -c '^2013-12,'` 1; `grep -c -i nan expected_monthly.csv` 0; `grep -c plain_oracle test_oracle_agreement.py` at least 1; `grep -c expected.json test_hand_tier_formula.py` at least 1; both case files non-empty; `grep -c '"mad_zero"'` in `edge-mad-zero.json` 1.
- Not run: Python 3.12 or 3.14 (the research group's interpreter is 3.13); no mutation run on the formula source in this plan; no check on another architecture, so the cross-architecture claim of the tolerance (RESEARCH 4.4) is untested here.

## Self-Check: PASSED

Files found: research/phase1/goldens.py, tests/golden/gli-v1.0/synthetic/{inputs.csv, expected_monthly.csv, cases/edge-mad-zero.json, cases/edge-clip.json}, research/phase1/tests/{test_golden_replay, test_oracle_agreement, test_hand_tier_formula, test_golden_format}.py. Commits e4ffa0d, 1419e43, 1ebab34 are ancestors of HEAD. STATE.md and ROADMAP.md untouched.
