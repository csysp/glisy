---
phase: 04-core-service-brief-phase-3
plan: 04
subsystem: core-formula
tags: [service, core, formula-port, goldens, oracle, exit-test, d-01, d-31]

requires:
  - phase: 04-core-service-brief-phase-3 (plan 04-01)
    provides: gli src-layout package, uv_build backend, lock with pinned runtime dependencies
provides:
  - gli.core, the one implementation of GLI v1.0 (stages, pipeline, compare byte-identical to research; modes with NotComputable)
  - gli.core.methodology, the hash-checked loader with a required path and MethodologyError
  - golden reproduction through the service core (first half of the phase exit test)
  - guards that keep the port identical to research, in agreement with the oracle, and free of I/O imports
affects: [04-05, 04-06, 04-07, 04-08, 04-09, every plan that prints, verifies or recomputes through gli.core]

plan_head_before: 4b442436f41e1c68dcff7b24d311b5bc03cab780
plan_head_after: c46bbdfdc9e5f1c05954ac98a303f67d243bb372

actuals:
  tokens: 29000
  tasks: 3
  commits: 3

tech-stack:
  added: []
  patterns:
    - "verbatim port with a mechanical, test-proven diff (modes.py minus the NotComputable block, NotComputable( mapped back to ValueError(, equals research byte for byte)"
    - "AST import boundary with per-file allowances (methodology.py: tomllib, pathlib, re; calendar.py: zoneinfo, calendar)"
    - "tests take the repository root from pytestconfig.rootpath, no conftest dependency"

key-files:
  created:
    - src/gli/core/__init__.py
    - src/gli/core/stages.py
    - src/gli/core/pipeline.py
    - src/gli/core/modes.py
    - src/gli/core/compare.py
    - src/gli/core/methodology.py
    - tests/service/test_svc_goldens.py
    - tests/service/test_svc_core_guards.py
  modified: []

key-decisions:
  - "NotComputable is raised at 11 of the 14 sites the research notes listed; lines 177, 199 and 438 of research modes.py keep ValueError (argument or invariant errors, see Deviations)"
  - "MethodologyError(ValueError) is also what validate() raises (via _fail), so one except clause covers a bad hash and a bad structure; message names path and mismatch, never contents"
  - "The two signal-level edge cases reproduce through pipeline.score_from_signals, not compute_print (they are signal-level files, kind 'signals')"

patterns-established:
  - "Port-diff test pins the converted-site count (11) because mapping back hides which sites were converted"
  - "Planted damage works on copies in tmp_path or in memory, never on tests/golden"

requirements-completed: [RI-3, RI-4]

coverage:
  - id: D1
    description: "The real tier (285 monthly rows), the synthetic tier (168 rows) and the hand tier (toy methodology) reproduce through gli.core with 0 mismatching rows under the manifest tolerances"
    requirement: RI-3
    verification:
      - kind: unit
        ref: "tests/service/test_svc_goldens.py#test_real_tier_reproduces"
        status: pass
      - kind: unit
        ref: "tests/service/test_svc_goldens.py#test_the_synthetic_tier_reproduces"
        status: pass
      - kind: unit
        ref: "tests/service/test_svc_goldens.py#test_the_hand_tier_reproduces_with_the_toy_methodology_and_a_changed_value_is_found"
        status: pass
    human_judgment: false
  - id: D2
    description: "All eight golden cases reproduce: six mode cases through compute_print (inputs_canonical and inputs_hash exact, carried, partial, stale, degraded, fresh_weight_share), two edge cases through score_from_signals"
    requirement: RI-4
    verification:
      - kind: unit
        ref: "tests/service/test_svc_goldens.py#test_each_mode_case_reproduces_through_compute_print"
        status: pass
      - kind: unit
        ref: "tests/service/test_svc_goldens.py#test_each_edge_case_reproduces_through_score_from_signals"
        status: pass
      - kind: unit
        ref: "tests/service/test_svc_goldens.py#test_the_nowcast_flash_and_degraded_cases_carry_their_fields"
        status: pass
    human_judgment: false
  - id: D3
    description: "Planted damage is named: a 1e-6 monthly edit is a mismatch naming period and column, 1e-13 is not; a changed band, list or hash and a changed input value are found"
    requirement: RI-3
    verification:
      - kind: unit
        ref: "tests/service/test_svc_goldens.py#test_a_monthly_value_moved_by_one_millionth_is_named_and_one_by_1e_13_is_not"
        status: pass
      - kind: unit
        ref: "tests/service/test_svc_goldens.py#test_a_changed_band_or_hash_in_a_copied_case_is_named_and_a_changed_input_changes_the_hash"
        status: pass
    human_judgment: false
  - id: D4
    description: "gli.core equals the research code on the real and synthetic inputs and the golden cases, and the plain-Python oracle agrees at every stage and month"
    requirement: RI-3
    verification:
      - kind: unit
        ref: "tests/service/test_svc_core_guards.py#test_compute_monthly_equals_the_research_frame_on_the_golden_inputs"
        status: pass
      - kind: unit
        ref: "tests/service/test_svc_core_guards.py#test_gli_core_and_the_oracle_agree_at_every_stage_and_month"
        status: pass
    human_judgment: false
  - id: D5
    description: "Port-diff: stages, pipeline and compare byte-identical to research; modes differs only by NotComputable; loader returns the research parameters and refuses a changed byte"
    requirement: RI-3
    verification:
      - kind: unit
        ref: "tests/service/test_svc_core_guards.py#test_modes_differs_from_research_only_by_the_notcomputable_signal"
        status: pass
      - kind: unit
        ref: "tests/service/test_svc_goldens.py#test_a_methodology_copy_with_one_changed_byte_is_refused"
        status: pass
    human_judgment: false
  - id: D6
    description: "An AST import boundary keeps file, network, clock and research imports out of gli.core and fails on planted modules"
    verification:
      - kind: unit
        ref: "tests/service/test_svc_core_guards.py#test_gli_core_imports_only_what_the_boundary_allows"
        status: pass
      - kind: unit
        ref: "tests/service/test_svc_core_guards.py#test_a_planted_module_fails_the_boundary_check"
        status: pass
    human_judgment: false

duration: 45min
completed: 2026-11-23
status: complete
---

# Phase 4 Plan 04: Core formula port Summary

**GLI v1.0 ported once into `gli.core` (stages, pipeline and compare byte-identical to the research code, modes with a typed `NotComputable(ValueError)`), reproducing all three golden tiers and all eight cases with 0 mismatching rows, in agreement with the plain-Python oracle.**

## Performance

- **Duration:** about 45 min
- **Completed:** 2026-11-23T23:20:00Z
- **Tasks:** 3 (one tracer, two TDD test tasks)
- **Files:** 8 created, 0 modified

## Accomplishments

- `src/gli/core` holds the formula once. `stages.py`, `pipeline.py` and `compare.py` are `cmp`-identical to `research/phase1/liqindex`; `modes.py` is research `modes.py` plus the `NotComputable` block and 11 converted raise sites; `methodology.py` is the research loader with a required path, `MethodologyError` and `METHODOLOGY_FILENAME`.
- Golden reproduction through the service core: real tier 285 rows, synthetic tier 168 rows, hand tier on the toy methodology (`load_methodology(toy, check_hash=False, require_modes=False)`), six mode cases through `compute_print` with `inputs_canonical` and `inputs_hash` exact, two signal-level edge cases through `score_from_signals`. 0 mismatching rows; tolerances read from the manifest (abs 1e-12, rel 1e-9, display boundary 1e-9) and asserted equal to `gli.core.compare`.
- Three real-case facts read from the case files, not typed: nowcast has a non-empty `carried` and `fresh_weight_share` 0.526 (below 1); the real degraded case carries `us_m2` and `ea_m2`; the synthetic degraded case has `cn_m2` stale.
- Guards (T-4-09, T-4-10): differential against `liqindex` (`DataFrame.equals` on both tiers, deep equality on the six prints, array equality on the edge cases), oracle agreement at every stage and month plus window scores for every weight set (3 sets x 37 windows), a perturbed stage named by period and column, port-diff, loader equality, and the AST import boundary shown to fail on 15 planted modules.

### Converted NotComputable sites (research `modes.py` line numbers)

163 (carry needs a positive level), 196 (no observed month to carry from), 286 (a block term has no positive level), 371, 373, 375 (flash, nowcast and official schedule not reached or already official), 419 (dollar index with too few days), 453 (month already complete: use official), 473 (official window incomplete), 482 (no complete window at the yardstick month), 486 (pillar signal missing). That is 11 sites.

Kept as `ValueError`: 177 (`carry_level` reference month before the last observed month: an argument error on a public function; `_carry_trailing` can only call it with steps >= 1), 199 (last observed month after the reference month: unreachable, the monthly table is cut at the reference month, so it is an invariant error), 438 (`unknown kind`: an argument error). Also kept: the publication-rule and unknown-origin errors (lines 90, 103, 111, 126, 134), which are methodology/configuration errors.

## Task Commits

1. **Task 1: Tracer, gli.core copied with NotComputable, loader ported, real tier and real flash case reproduced** - `0a95f56` (feat)
2. **Task 2: Every golden tier and case through gli.core, with planted damage** - `02835ef` (test)
3. **Task 3: Differential, oracle, port-diff and import boundary** - `c46bbdf` (test)

**Plan metadata:** the commit that adds this SUMMARY (docs: complete plan).

## Files Created/Modified

- `src/gli/core/__init__.py` - docstring only
- `src/gli/core/stages.py`, `pipeline.py`, `compare.py` - byte-identical copies of research `liqindex`
- `src/gli/core/modes.py` - research `modes.py` plus `NotComputable(ValueError)` between the D-31 comment lines and 11 converted raise sites
- `src/gli/core/methodology.py` - `sha256_of`, `validate`, `load_methodology(path, *, check_hash=True, require_modes=True)`, `METHODOLOGY_FILENAME`, `MethodologyError`, `REQUIRED_TABLES`, `MODE_TABLES`
- `tests/service/test_svc_goldens.py` - 20 tests (counting parametrized cases): manifest digests and stray files, methodology digest and refused byte, the three tiers, eight cases, planted damage
- `tests/service/test_svc_core_guards.py` - 43 tests (counting parametrized cases): differential, oracle, port-diff, loader equality, import boundary

## Decisions Made

- 11 of the 14 sites listed in research get `NotComputable`; three keep `ValueError` because they signal argument or invariant errors (a swallowed bug is worse than a loud one, per the research recommendation).
- `validate` raises `MethodologyError` (a `ValueError` subclass) so a caller needs one except clause; messages never carry file contents. A missing methodology file also raises `MethodologyError`.
- The converted-site count (11) is pinned by a test, because the port-diff maps the signal back to `ValueError` and so cannot see which sites were converted.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] Dropped space in `LABEL = ` of modes.py**
- **Found during:** Task 3 (the port-diff test)
- **Issue:** the Task 1 edit tool call trimmed the trailing space of an `old_string`/`new_string` pair, leaving `LABEL ="pseudo-real-time, current vintage"` in the port. No numeric or behavioural effect, but it broke the "no other edit" rule and the byte-level port-diff.
- **Fix:** restored `LABEL = `; the port-diff test now also has a teeth check that includes this spacing.
- **Files modified:** `src/gli/core/modes.py`
- **Verification:** `tests/service/test_svc_core_guards.py::test_modes_differs_from_research_only_by_the_notcomputable_signal` passes
- **Committed in:** `c46bbdf`

### Plan wording adjusted (no code consequence)

- The plan lists lines 177, 199 and 438 among the sites to convert and says "confirm each site by reading it; a site that signals a programming or argument error keeps ValueError". Reading them: all three are argument or invariant errors (see above), so they keep `ValueError`. Recorded here for 04-17 (DECISIONS).
- The plan's behaviour text says "each of the eight cases (three real, five synthetic) reproduces through compute_print". Two of the five synthetic files are signal-level edge cases (`kind: "signals"`, no inputs, no as-of date), so they reproduce through `pipeline.score_from_signals`, exactly as the research replay does. The other six go through `compute_print`.
- Observations for the real and synthetic mode cases are built with the research helpers `cases.load_tier_observations` and `cases._apply_cut` (the real tier's mode inputs, including the ECB reference rates and the synthetic cut of `cn_m2`, are not in `real/inputs.csv`; the manifest says each case carries its own canonical bytes). The formula under test is always `gli.core`; research is imported only in tests.

---

**Total deviations:** 1 auto-fixed (Rule 1, whitespace), 3 plan-wording adjustments.
**Impact on plan:** none on numerics. Every plan acceptance criterion holds.

## Issues Encountered

None. The first run of the guard test file failed once, on the whitespace defect above, which is what the test is for.

## Verification Results

- `uv run --group research pytest tests/service/test_svc_goldens.py -q` -> `20 passed in 4.91s`
- `uv run --group research pytest tests/service/test_svc_core_guards.py tests/service/test_svc_goldens.py -q` -> `63 passed in 10.67s`
- `uv run --group research python -I -c "import gli.core.modes as m; print(issubclass(m.NotComputable, ValueError), m.KINDS)"` -> `True ('official', 'flash', 'nowcast')`
- `uv run ruff check src/gli/core/methodology.py tests/service/test_svc_goldens.py tests/service/test_svc_core_guards.py` -> `All checks passed!`
- `uv run --group research pytest -q -m "not slow"` -> `1537 passed, 13 deselected in 126.81s` (the default testpaths do not include `tests/service`, so this is the research suite with `src/gli/core` present)
- `sha256sum methodology/gli-v1.0.toml` -> `829b56937576071afc713c6fc68f87c470485a2ae78c8269cf56d068f3800f8c`
- Acceptance: `cmp` of stages, pipeline, compare exits 0; `grep -c 'class NotComputable(ValueError)'` prints 1; `grep -c '_REPO'` prints 0; `grep -c 'liqindex'` prints 0 for `modes.py` and `methodology.py`; no `import liqindex|liqio` anywhere under `src`; `git diff --stat 4b44243 -- research methodology tests/golden tests/oracle docs` prints nothing; `git status --porcelain tests/golden` prints nothing.

## Known Stubs

None.

## Threat Flags

None. No network endpoint, auth path or schema was added; `gli.core.methodology` reads one methodology file and its `.sha256` sidecar (T-4-10 mitigated by the hash check and a planted one-byte change that is refused).

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- `gli.core` is the import target for 04-05 onward: `from gli.core import modes, pipeline, stages, compare` and `from gli.core.methodology import load_methodology, MethodologyError`; `modes.NotComputable` is the signal a run records as a skip.
- Plan 04-02 (ruff and mypy configuration) needs a per-file ignore for the verbatim modules (`stages.py`, `pipeline.py`, `compare.py`, `modes.py`); this plan ran ruff only on `methodology.py` and the two test files, as instructed. With no ruff configuration in the base, ruff 0.17.5 defaults pass on those three files.
- Plan 04-08 adds `gli/core/calendar.py`; the import-boundary test already carries its `zoneinfo` and `calendar` allowance.
- For plan 04-17 (DECISIONS): record the three sites kept as `ValueError`, the edge cases going through `score_from_signals`, and `MethodologyError` as the loader's refusal type.

## Self-Check: PASSED

- Created files exist on disk: `src/gli/core/{__init__,stages,pipeline,modes,compare,methodology}.py`, `tests/service/test_svc_goldens.py`, `tests/service/test_svc_core_guards.py`.
- Commits `0a95f56`, `02835ef`, `c46bbdf` are ancestors of HEAD.

---
*Phase: 04-core-service-brief-phase-3*
*Completed: 2026-11-23*
