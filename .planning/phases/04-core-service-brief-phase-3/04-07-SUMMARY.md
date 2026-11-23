---
phase: 04-core-service-brief-phase-3
plan: 07
subsystem: units-plausibility
tags: [service, units, plausibility, bands, x1000, d-25, rd-2]

requires:
  - phase: 04-core-service-brief-phase-3 (plan 04-02)
    provides: ruff and mypy configuration, service test harness (repo_root fixture, offline sockets)
  - phase: 04-core-service-brief-phase-3 (plan 04-04)
    provides: gli.core.methodology.load_methodology (native_unit strings)
provides:
  - "gli.plausibility: Rejection, PlausibilityError, STEP_MARGIN, derive_bands, build_document, render_document, load_bands, check_level, check_step, check_batch, cross_check_ratio, UNIT_ALIASES, normalise_unit, ecb_unit_text, native_unit, check_unit, raise_if_rejected"
  - "gli/plausibility_bands.json: level bands and increments-only step limits for 23 series, with rule and provenance (path and SHA-256 of the recorded files)"
  - "named rejection layers unit, level, step, cross_check for every x1000 and /1000 error"
affects: [04-05, 04-06, 04-08, every connector that applies units and plausibility, 04-17 (DECISIONS)]

plan_head_before: 8fc8d224bd12d67bb83e6c4f288b805ffa805419
plan_head_after: 348f25af7a925f1e4cbb08227d7ee0c15955c0b9

actuals:
  tokens: 10600
  tasks: 2
  commits: 2

tech-stack:
  added: []
  patterns:
    - "band values are data: derive_bands over recorded history, packaged JSON equals build_document output byte for byte, provenance carries file SHA-256"
    - "history load applies the level band only; increments apply level and step against the last accepted value"
    - "a rejected row is never the reference for the next row"

key-files:
  created:
    - src/gli/plausibility.py
    - src/gli/plausibility_bands.json
    - tests/service/test_svc_bands.py
  modified: []

key-decisions:
  - "Step limit = STEP_MARGIN (1.5) x the largest absolute log step between consecutive positive recorded values; null for a series that records a zero stock (us_on_rrp), where the cross_check layer takes over"
  - "level_min is 0 for a series that records a zero stock (us_on_rrp: 541 zero Wednesdays), otherwise 0.5 x the smallest positive value; level_max is 2 x the largest value (the catalog's own rule on the full history)"
  - "UNIT_ALIASES holds only unit texts that differ from native_unit and appear in recorded fixtures; the BIS fallback (CNY billions, UNIT_MULT 9) and FRED RRPONTSYD (billions of US dollars) are deliberately absent, so the unit layer refuses them until a connector converts"

requirements-completed: [RD-2]

coverage:
  - id: D1
    description: "Level bands and increments-only step limits derived from the full frozen history by the catalog rule; the packaged file equals the derivation and its provenance hashes match the recorded files"
    requirement: RD-2
    verification:
      - kind: unit
        ref: "tests/service/test_svc_bands.py#test_packaged_bands_equal_the_derivation"
        status: pass
    human_judgment: false
  - id: D2
    description: "History loads accept every frozen value (level band only), and the whole history also passes as increments, for all 23 series"
    requirement: RD-2
    verification:
      - kind: unit
        ref: "tests/service/test_svc_bands.py#test_every_frozen_history_value_passes_a_history_load"
        status: pass
      - kind: unit
        ref: "tests/service/test_svc_bands.py#test_the_whole_history_also_passes_as_increments"
        status: pass
    human_judgment: false
  - id: D3
    description: "A x1000 and a /1000 increment of the latest recorded value is rejected by a named layer (level or step) for every series except us_on_rrp; /1000 of us_tga is caught by step alone"
    requirement: RD-2
    verification:
      - kind: unit
        ref: "tests/service/test_svc_bands.py#test_x1000_and_div1000_increments_name_a_layer_for_every_series"
        status: pass
      - kind: unit
        ref: "tests/service/test_svc_bands.py#test_x1000_fed_assets_increment_is_rejected_by_step"
        status: pass
    human_judgment: false
  - id: D4
    description: "us_on_rrp has no step limit; level and step miss a x1000 stock; cross_check_ratio (factor 1e9 against RRPONTSYD operation-day totals) rejects it with layer cross_check and passes equal pairs"
    requirement: RD-2
    verification:
      - kind: unit
        ref: "tests/service/test_svc_bands.py#test_us_on_rrp_has_no_step_limit_and_level_and_step_miss_a_x1000_stock"
        status: pass
      - kind: unit
        ref: "tests/service/test_svc_bands.py#test_cross_check_ratio_rejects_a_scaled_on_rrp_total_and_passes_equal_pairs"
        status: pass
    human_judgment: false
  - id: D5
    description: "Unit assertion accepts the unit text recorded in the FRED, ECB, BOJ and PBOC fixtures (25 texts) and rejects planted units with layer unit; every alias target is a methodology native_unit of its own series"
    requirement: RD-2
    verification:
      - kind: unit
        ref: "tests/service/test_svc_bands.py#test_check_unit_accepts_the_unit_text_recorded_in_each_fixture"
        status: pass
      - kind: unit
        ref: "tests/service/test_svc_bands.py#test_check_unit_rejects_other_units_with_layer_unit"
        status: pass
      - kind: unit
        ref: "tests/service/test_svc_bands.py#test_every_alias_target_is_a_methodology_native_unit_of_its_own_series"
        status: pass
    human_judgment: false
  - id: D6
    description: "The catalog's provisional cn_m2 band would reject the first recorded month and more than 100 others; the service band accepts the whole history (K56)"
    requirement: RD-2
    verification:
      - kind: unit
        ref: "tests/service/test_svc_bands.py#test_the_catalog_band_rejects_the_first_cn_m2_month_and_the_service_band_does_not"
        status: pass
    human_judgment: false

duration: 25min
completed: 2026-11-23
status: complete
---

# Phase 4 Plan 07: Units and plausibility layer Summary

**A `gli.plausibility` module with four named rejection layers (unit, level, step, cross_check) and 23 packaged series bands derived from the recorded history by the catalog's own rule, so every x1000 or /1000 error is refused by name while the whole frozen history loads without a false rejection.**

## Performance

- **Duration:** about 25 min
- **Tasks:** 2 (one tracer, one TDD test task)
- **Files:** 3 created, 0 modified

## Accomplishments

- `derive_bands` computes, per series, `level_min = 0.5 x smallest positive` (0 for a zero-stock series), `level_max = 2 x largest`, and `step_limit = 1.5 x largest absolute log step` (null for a zero-stock series with note "zero stocks; cross_check layer"). `build_document` reads `tests/golden/gli-v1.0/real/inputs.csv` (17 series: the ten inputs and the seven H.10 members) and the six `research/phase1/inputs/ECB_EXR_*.csv` files, giving 23 series, and adds the SHA-256 of each file. `src/gli/plausibility_bands.json` is `render_document(build_document(root))` byte for byte; a test recomputes it and compares the text.
- The derived numbers agree with research section 5 (run, not typed): largest recorded absolute log step 0.216 for us_fed_total_assets, 3.160 for us_tga, 6.745 for us_on_rrp; us_tga level band [796, 3584868]; us_on_rrp [0, 4.7336e12] with no step limit.
- Layers (all tested): unit assertion from source metadata (FRED v2 `units`, ECB `UNIT` and `UNIT_MULT`, BOJ `UNIT`, the PBOC unit row, including the row broken across lines); level band; increments-only step limit against the last accepted value; generic `cross_check_ratio` for ON RRP against RRPONTSYD (factor 1e9, relative tolerance), exercised on the recorded NY Fed and FRED fixtures for five dates.
- Matrix result: for the 22 series other than us_on_rrp, x1000 and /1000 of the latest value are rejected (level and step, or step only). Only `us_tga` /1000 is missed by the level band (912 inside [796, ...]) and is caught by the step layer alone, as research predicted. For us_on_rrp a x1000 stock after a non-zero stock passes level and step and is caught only by `cross_check`.
- All 23 series: 0 rejections on a history load, and 0 when the history is replayed as increments (the step limit exceeds every recorded step by the margin).

## Task Commits

1. **Task 1: Tracer, derive bands from the recorded history, package them, reject a x1000 Fed total assets increment by name** - `587c60f` (feat)
2. **Task 2: x1000 and /1000 matrix, history acceptance, unit assertion, cross-check ratio** - `348f25a` (test)

**Plan metadata:** the commit that adds this SUMMARY (docs: complete plan).

## Files Created/Modified

- `src/gli/plausibility.py` - the layer module (no import from `gli.connectors` or `gli.store`)
- `src/gli/plausibility_bands.json` - `rule`, `step_margin`, `series.<id>.{level_min, level_max, step_limit, step_note, max_abs_log_step, n_values}`, `provenance` (files with SHA-256)
- `tests/service/test_svc_bands.py` - 59 tests counting parametrized cases

## Decisions Made (for 04-17, DECISIONS.md)

- **Step-limit rule:** `step_limit = STEP_MARGIN x largest absolute log step between consecutive positive recorded values`, `STEP_MARGIN = 1.5`. The largest limit of any series that has one is 4.74 (us_tga), below ln(1000) = 6.908, so a x1000 or /1000 error always exceeds it. The margin was not changed, so no regeneration was needed. Increments only; never applied to a history load.
- **Zero stocks:** a series that records a zero value (us_on_rrp) gets `level_min = 0` (zero must pass) and `step_limit = null`; the cross_check layer is its protection. Detected from the data, not by series id.
- **Catalog bands not used (K56):** the catalog's provisional cn_m2 band rejects 170 of 286 months including the first; the service bands accept all of them.
- **Aliases:** only recorded unit texts that differ from `native_unit` are aliased (FRED fallbacks JPNASSETS and ECBASSETSW, ECB `UNIT=..., UNIT_MULT=...` texts, the PBOC unit row). Alias keys are stored in normalised form (white space collapsed, blank after a colon dropped).
- **For connector plans:** NY Fed bodies carry no unit field, so a connector passes the methodology native unit text for `us_on_rrp` (the cross_check layer is the real protection there). The BIS fallback and RRPONTSYD are in other scales and are refused by the unit layer until the connector converts (`bis_to_native`, times 1e9).

## Deviations from Plan

### Plan wording adjusted (no code consequence)

- The plan says `inputs.csv` holds 18 series; it holds 17 (the ten inputs and seven DEX series, DEXCHUS included). With the six ECB reference rates the packaged file has 23 series, which satisfies `>= 23`.
- Band entries carry three extra keys beyond the plan's three (`step_note`, `max_abs_log_step`, `n_values`) so that the file shows why a step limit is null and what recorded step it comes from. `check_unit` and the level and step checks take an optional keyword `obs_date`; `cross_check_ratio` takes `(obs_date, a, b)` triples and an optional `series_id`.
- Ruff format was applied to the three new files (88-column default), as the repository has no format configuration.

**Total deviations:** 0 auto-fixed, 3 plan-wording adjustments.
**Impact on plan:** none; every acceptance criterion holds.

## Issues Encountered

None. One first-run test assertion had a miscounted constant (27 recorded unit texts, actually 25: 12 FRED, 8 ECB, 2 BOJ, 3 PBOC); corrected in the test before the Task 2 commit.

## Verification Results

- `uv run --group research pytest tests/service/test_svc_bands.py -q` -> `59 passed in 0.80s`
- `uv run --group research pytest tests/service -q` -> `167 passed in 14.98s`
- `uv run mypy` -> `Success: no issues found in 17 source files`
- `uv run ruff check src tests/service` -> `All checks passed!`
- Acceptance: `grep -c '"provenance"' src/gli/plausibility_bands.json` prints 1; `grep -c 'def derive_bands' src/gli/plausibility.py` prints 1; `python -I -c "import gli.plausibility as p; b=p.load_bands(); print(len(b['series']) >= 23, b['series']['us_on_rrp']['step_limit'])"` prints `True None`; `grep -c 'cross_check_ratio' tests/service/test_svc_bands.py` prints 6; `grep -c 'history_load=True' tests/service/test_svc_bands.py` prints 2.
- `git diff --stat 8fc8d22 -- research methodology tests/golden tests/fixtures docs` prints nothing.

## Known Stubs

None.

## Threat Flags

None. No network endpoint, auth path or schema was added. T-4-19 (unit or scale errors accepted as data) is mitigated by the four layers and the per-series matrix test; T-4-20 (false rejection of the history load) by the level-only history load and the test that every frozen value passes.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- Connectors (04-05, 04-06, 04-08) call `load_bands()`, `check_unit(series_id, source, unit_text, params)` and `check_batch(..., history_load=...)`, then map `Rejection` (or raise `PlausibilityError` via `raise_if_rejected`) to their own errors. The ON RRP connector also calls `cross_check_ratio` against RRPONTSYD on shared operation dates.
- `plausibility_bands.json` is regenerated only by `render_document(build_document(root))`; a methodology or history change that moves a band is visible as a failing `test_packaged_bands_equal_the_derivation`.

## Self-Check: PASSED

- Created files exist on disk: `src/gli/plausibility.py`, `src/gli/plausibility_bands.json`, `tests/service/test_svc_bands.py`.
- Commits `587c60f` and `348f25a` are ancestors of HEAD.

---
*Phase: 04-core-service-brief-phase-3*
*Completed: 2026-11-23*
