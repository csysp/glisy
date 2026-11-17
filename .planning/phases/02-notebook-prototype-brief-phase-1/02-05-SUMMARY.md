---
phase: 02-notebook-prototype-brief-phase-1
plan: 05
subsystem: research-methodology
tags: [research, methodology, hash, constants, modes]
status: complete

requires:
  - phase: 02-notebook-prototype-brief-phase-1
    provides: plan 02-02 and 02-03 inputs files with provenance and both censuses, plan 02-04 pre-registered rules
provides:
  - methodology/gli-v1.0.toml, the GLI v1.0 methodology file (the one interface plans 02-06 and 02-07 read)
  - methodology/gli-v1.0.toml.sha256 (SHA-256 of the file bytes)
  - research/phase1/liqio/methodology_file.py (load_methodology with hash refusal, validate with key-path errors)
  - research/phase1/compute_k.py (k from the committed H.10 inputs)
  - 51 tests (15 hash and mutation, 36 schema and provenance)
affects: [02-06, 02-07, 02-08, 02-09, 02-10, 02-11, 02-12, 02-13, 02-14, 02-15]

actuals:
  tokens: 20500   # chars/4 over the five files written (81,986 characters); no fixtures or inputs
  tasks: 2
  commits: 2     # measured: git rev-list --count plan_head_before..plan_head_after; the SUMMARY commit follows and is not counted
plan_head_before: 673825118af47b8353985f1550df704b8e664cf3
plan_head_after: 7ea29917a7203f8cbe49f92649c781dcc37b738f

tech-stack:
  added: []
  patterns:
    - methodology file written by hand, hashed by bytes, loaded as (params, sha256_hex)
    - validate checks structure and cross-references only, so the toy methodology of plan 02-07 uses the same code with require_modes=False
    - every test literal cites its source; constants checked against recorded files, SOURCES.md rows and the rulebook text

key-files:
  created:
    - methodology/gli-v1.0.toml
    - methodology/gli-v1.0.toml.sha256
    - research/phase1/compute_k.py
    - research/phase1/liqio/methodology_file.py
    - research/phase1/tests/test_methodology_hash.py
    - research/phase1/tests/test_methodology_schema.py
  modified: []

key-decisions:
  - "The methodology file is hand-written ASCII with LF endings; its SHA-256 is 829b56937576071afc713c6fc68f87c470485a2ae78c8269cf56d068f3800f8c"
  - "Fresh-weight units carry numeric block_weight and share_of_block fields (not only a prose weight_rule) so the 'weights sum to 1' property is testable"
  - "A partially observed input counts as fresh for the fresh-weight share and is named in the partial list; this is a working reading for G2, alternative named in the file"

requirements-completed: [RI-1]

duration: about 50 min
completed: 2026-11-17
---

# Phase 2 Plan 05: GLI v1.0 methodology file, hash and loader Summary

GLI v1.0 is now a single hashed TOML file (SHA-256 `829b5693...800f8c`) that holds the report's formula, the per-input scales, lags and aggregation rules, the 2025 constant-FX `k` values recomputed from the committed H.10 inputs, and the mode rules, with a loader that refuses any changed byte and 51 tests that pin every constant to a recorded file, a SOURCES.md row, the rulebook text or a CONTEXT decision.

## Precondition (read before anything was written)

Command run: `python -I -c` reading `research/phase1/inputs/census_core.json` and `census_pboc.json`. Output quoted:

- `core stop_rule {'reasons': [], 'triggered': False}`
- `pboc stop_rule {'missing_months': {}, 'reasons': [], 'rule': 'triggered if and only if cn_m2 lacks a value for some month from 2003-01 to its last month, or cn_pboc_assets lacks a value (PBOC table or BIS) for some month from 2003-01 to its last month (D-07, D-25)', 'triggered': False}`
- `census ok`, `history_end_core 2026-09`.

Wave join step 0 on this tree (base 6738251): `pytest -q -m "not slow"` 574 passed, 1 deselected; `scrub_check.py` 843 files scanned, 0 hits. Both green, so work started.

## What was built

**Task 1 (tracer), commit 9226fab.**

- `compute_k.py`: `compute_k()` takes the daily observations dated 2025-01-01 to 2025-12-31 from `DEXUSEU` (as is), `DEXJPUS` and `DEXCHUS` (1 over the rate), sums with `math.fsum`, and returns value, series, quote, first and last date, count and `reciprocal_of_mean`. Run output (all 250 observations, 2025-01-02 to 2025-12-31):
  - EUR k = 1.1306216
  - JPY k = 0.006691868082201507 (reciprocal of mean rate 0.006685893513506574)
  - CNY k = 0.13914705090369975 (reciprocal of mean rate 0.13912959855323026)
  These agree with the research leads (EUR 1.130622, JPY 0.00669187, CNY 0.13914705) to better than 1e-6 relative; the file holds the recomputed values.
- `liqio/methodology_file.py`: `METHODOLOGY_PATH`, `REQUIRED_TABLES`, `sha256_of`, `validate(params, *, require_modes=True)`, `load_methodology(path, *, check_hash=True, require_modes=True)`. The loader reads the bytes once, compares their digest with the first token of `<path>.sha256` (`ValueError: methodology hash mismatch: <path>`; a missing or malformed hash file also raises, never skips), then parses those same bytes. `validate` checks types, that every term input is in `[inputs]`, every dollar-index member in `[fx_series]`, every `k` currency in `[fx.k]`, every weight list sums to 1 within `weights.sum_tolerance`, bands strictly increasing, growth leg weights sum to 1, `min_periods <= window`, and ECB members cover each dollar-index member once. Errors name the key path.
- `methodology/gli-v1.0.toml` (28,832 bytes, 16 top-level tables, ten inputs, seven H.10 and six ECB series, six dollar-index members and six ECB members, nine fresh-weight units) and its `.sha256` in `<hex>  gli-v1.0.toml` form. `.gitattributes` already had `methodology/*.toml -text` and `methodology/*.sha256 -text` (from plan 02-01); a test asserts both lines.
- `test_methodology_hash.py`: 15 tests. Six mutations of a copy in `tmp_path` (window 120 to 121, clip 3.0 to 2.5, pillar x1 F-term 0.5 to 0.6, first growth leg weight 0.5 to 0.4, base weight 0.40 to 0.41, `window_includes_t` true to false) each change the digest and are refused with the original `.sha256` beside the copy; the weight mutation also fails `validate` with `weights.base: weights sum to ...` when loaded with `check_hash=False`. Further cases: a comment-only edit, CRLF line endings, a malformed and a missing hash file, a hash file holding another file's digest.

**Task 2 (TDD-labelled), commit 7ea2991.** `test_methodology_schema.py`, 36 tests, covering every item of the behaviour list (details under Verification). Whole-file checks that the plan did not list but follow from its purpose: ASCII and LF only; 12 parametrised structural faults each raise `ValueError` naming the key path; `require_modes=False` accepts a methodology without `modes`, `fx_series_ecb` and `ecb_members`; every frozen variant in `preregistered.toml` agrees with the file; both census files report `stop_rule.triggered` false.

## Verification (all run in this worktree)

- `uv run --group research python -I research/phase1/compute_k.py`: three lines naming EUR, JPY, CNY, exit 0.
- `pytest research/phase1/tests/test_methodology_hash.py -q`: 15 passed. With the schema file: 51 passed.
- Acceptance greps: `^[normalisation]` 1, `^level_constant = 1.0` 1, `^first_print = "2014-01"` 1, `compute_k` in the schema test 5; the loader one-liner printed `64 120 [0.4, 0.35, 0.25]`; `sha256sum -c` OK.
- Whole fast suite after the last commit: `pytest -q -m "not slow"` 625 passed, 1 deselected (574 before plus 51). `scrub_check.py`: 845 files scanned, 0 hits. `test ! -d src/gli`: holds. Neither forbidden dollar-index name appears in any of the six files (grep count 0; the naming guard in `test_guards_phase1.py` also passes).
- Constants pinned by test to their evidence: k (two independent routes, one of them Decimal at 50 digits straight from the CSV text), scales, publication lags (parsed from the docs/SOURCES.md "Release calendars and observed lags" table cells), the six dollar-index weights (each found on its own line of `pdftotext -layout` of `tests/fixtures/ice/rulebook_dollar_index.pdf`), the exponent signs (a 5 percent dollar rise multiplies the index by exactly 1.05 from the stored exponents and quote directions), the ECB cross-rate mapping (on the days of 2025-06 the ECB-derived rate has a median within 1 percent of the H.10 rate for all six members, so an inverted ratio would fail), `native_unit`, `time_basis`, `frequency` against each provenance file, `definition_step_months` against the `jp_m2` provenance flags, China `chain` against the `source_chain` values in the `cn_pboc_assets` provenance.
- Teeth of the schema tests: since they passed on first run (see TDD below), I ran 16 temporary mutations of the committed file, each with a regenerated hash so the loader accepted it (scale, a lag, an exponent sign, an exponent value, k, an ECB ratio inverted, the Japan months, a fresh block weight, the staleness cut-off, `bis_to_native`, `first_print`, the level constant, a k count, `mad_scale`, the ON RRP time basis, a native unit). Every one failed at least one named test (one to three each). The file and hash were then restored byte for byte (`sha256sum` re-checked, `git status` clean for `methodology/`). The script lived in the scratchpad and is not committed.
- Not run: nothing here computes an index value, so nothing was run against the formula; the mode tables are pinned as text and numbers only and are not exercised until plans 02-06 to 02-12.

## TDD Gate Compliance

The plan is `type: execute`; Task 2 carries `tdd="true"`. There is no RED commit of the usual kind. The behaviour under test (the file and the loader) was written in Task 1, so every Task 2 test passed on its first run (36 passed, 0 failed). I did not invent a failing state. Commit order is `feat(02-05)` 9226fab (file, loader, hash tests) then `test(02-05)` 7ea2991 (schema tests). The 16 mutation runs above are the substitute evidence that the tests can fail. The red-evidence classifier was not run. Task 1 is a tracer: tests and implementation in one commit.

## Working readings written into the file, for gate G2 (not owner decisions)

The header comment and `meta.working_readings` say "K38 (S1 to S4, S6, S7) and K40; approved only at gate G2". `meta.open_owner_items` says K24, K26, K27, K30 and K33 are open and the file decides none. Where the plan left a point open I wrote a working reading and named the alternative in the file:

1. **Japan M2 2003-01 to 2003-03 (D-26, K33 open).** Default: BOJ M2+CDs values flagged `definition_step` (`definition_step_months`, `definition_step_source`). Alternative named in `reported_alternative`: no splice, first computable print 2014-03.
2. **China total assets (D-25).** `chain = ["pboc_table", "bis"]`, `bis_to_native = 10.0`. Alternative: `cn_pboc_assets_bis`. Per the 02-03b summary the chain is 214 PBOC months and 73 BIS months (2002-12 and 2009-01 to 2014-12); the 72 BIS months 2009-01 to 2014-12 were never compared with a PBOC table.
3. **ON RRP (D-24, K40).** Wednesday stock, monthly mean of Wednesday stocks; alternative `us_on_rrp_opdays`.
4. **Fresh-weight share: is a partially observed input fresh?** The plan left this open. I chose: a unit is fresh when each of its inputs has at least one observation for the reference period published by the as-of date; a partial month counts as fresh and is named in the `partial` list; a carried input is not fresh. The alternative (partial is not fresh) is written in `modes.fresh_definition` and not adopted. This changes the reported fresh-weight share only, not the index value.
5. **Fresh-weight representation.** Units carry `block`, `block_weight` and `share_of_block` numerically in addition to the prose `weight_rule`, so a test shows the unit weights sum to 1 for any non-negative level shares (50 seeded random draws). Plans 02-06 and 02-12 should read these fields, not parse `weight_rule`.
6. **Flash reference month.** The plan gave `reference_month` only for the nowcast. I added `modes.flash.reference_month = "the calendar month before the as-of date's month (M)"` for symmetry. S8 (the ECB Friday of the previous week is not out on the first Monday) is handled by the written partial-month rule, not by a new rule.
7. **Provenance-agreed fields I added** beyond the plan's list: `native_unit` and `frequency` on every FX series and `catalog_id` on inputs; `meta.vintage` and `meta.open_owner_items`; `fx.k_year`, `fx.k_unit`; `modes.fresh_definition`, `modes.fresh_weight_rule`; `fresh_rule` per unit. None changes a number.

## Deviations from Plan

**1. [Rule 1 - plan arithmetic] CNY reciprocal-of-mean difference.** The research (and D-29's "about 0.1 percent" read across both currencies) gives the CNY difference as 0.13 percent. From the recorded data it is 0.0125 percent (0.13914705 against 0.13912960); the JPY difference is 0.0893 percent. The file's `note` fields carry the computed values and the correct percentages. No decision depends on this; D-29 remains a note, not a variant.

**2. [Process] No RED for Task 2** (see TDD Gate Compliance).

**3. [Rule 2 - correctness] Loader and validate cases the plan did not list:** a missing or malformed hash file raises instead of skipping; bytes are hashed and parsed from one read (no time-of-check gap); `min_periods <= window`; growth leg weights sum to 1; `aggregate` and `block` references must name a table, not a stray key.

**4. [Rule 3 - blocking] Wave-join step 0 run on the merged tree as the plan asks** (the orchestrator note lets me run whole-suite checks because this plan runs alone). No other deviation. The pre-registered file was not touched. `STATE.md` and `ROADMAP.md` were not touched. Nothing was pushed. No network call was made.

## Open points for the orchestrator or the owner

- **The stored hash does not protect against someone who edits both files.** The loader refuses a changed methodology file against its stored digest, but an edit that also rewrites the `.sha256` is only visible in git history. Plan 02-13 puts the digest in the golden manifest and freeze test, which closes that. Until then the protection is the commit history plus these tests.
- **K38 and K40 are working readings that go to G2; K24, K26, K27, K30 and K33 are open and untouched.** The six items above are the places where this plan made a reading the owner can overrule at G2; items 4 and 6 are the only ones the plan itself left unspecified.
- **The first print depends on K33.** With the default Japan M2+CDs splice every print from 2014-01 is computable; under "no splice" the first is 2014-03. The file pins `first_print = "2014-01"`.
- **Plausibility bands** of the Phase 0 catalog (too narrow for the full history, per the 02-03 census) are not part of this file and were not adopted.
- **FX `following_monday` and ECB lag 0** are stated rules, not code; the pseudo-real-time logic of plan 02-12 must implement them. The H.10 publication lag of 3 days from Friday is in SOURCES.md only for the last week observed.

## Known Stubs

None. Nothing in the file is a placeholder; `level_constant = 1.0` is the recorded D-28 reading, not a stub.

## Threat Flags

None beyond the plan's register. T-2-15 (silent edit) is mitigated by the stored digest, the refusing loader, 15 mutation and integrity tests and the `.gitattributes -text` lines; T-2-16 (proceeding past a stop rule) by the precondition read above and a test that both censuses report no trigger.

## Self-Check: PASSED

All six created files exist at their paths; commits 9226fab and 7ea2991 are ancestors of HEAD; `sha256sum -c methodology/gli-v1.0.toml.sha256` printed OK; the tests listed under Verification were run after the last code commit (625 passed in the whole fast suite, scrub 0 hits).
