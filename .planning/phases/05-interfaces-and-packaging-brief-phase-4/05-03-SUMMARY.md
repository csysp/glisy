---
phase: 05-interfaces-and-packaging-brief-phase-4
plan: 03
subsystem: svg
tags: [svg, chart, deterministic, golden, d-06]

requires:
  - phase: 05-interfaces-and-packaging-brief-phase-4
    provides: plan 05-01 shared world store (svc_worlds), guards, the Phase 5 DECISIONS section
provides:
  - src/gli/svg.py, a stdlib-only pure renderer (render_svg) and the selection of official points (select_official, official_points)
  - chart_for_new_print and chart_for_stored_print, which give the same bytes for the same print (the contract plan 05-08 stores and verifies)
  - three golden renders under tests/fixtures_service/svg, compared byte for byte
  - fixture-integrity guard scoped to fred_v1 plus an svg rule with teeth
affects: [05-08, 05-11, 05-16]

actuals:
  tokens: 9500   # chars/4 over the diff (about 38,000 chars: svg.py, two test files, README section, three goldens)
  tasks: 2
  commits: 2
plan_head_before: e35d695928d1daefd5158c7bb0af0312914e7e68
plan_head_after: 65d7f2b778834d30122301a8f909f34f1da3fabe

tech-stack:
  added: []
  patterns:
    - "string-built SVG with fixed-precision coordinates, presentation attributes only, html.escape(quote=True) on every interpolated string"
    - "goldens written only by the renderer behind GLI_WRITE_SVG_GOLDENS=1, compared byte for byte otherwise"

key-files:
  created:
    - src/gli/svg.py
    - tests/service/test_svc_chart_svg.py
    - tests/fixtures_service/svg/official_backfill_and_live.svg
    - tests/fixtures_service/svg/single_point.svg
    - tests/fixtures_service/svg/empty.svg
  modified:
    - tests/service/test_svc_fixtures_service.py
    - tests/fixtures_service/README.md

key-decisions:
  - "Band edges and names are parameters of render_svg (the caller passes params['bands']); the module holds no edge or band-name constant"
  - "A month's winner ranks final over preliminary, then live over backfill, then revision, then print_id, exactly as the plan orders it (so a backfill final outranks a live preliminary of the same month)"
  - "svg_problems also reports any top-level file or directory other than README.md, fred_v1/ and svg/, so scoping the document checks to fred_v1 does not leave a stray top-level file unchecked"

requirements-completed: []

coverage:
  - id: D1
    description: "render_svg is a pure deterministic function: two calls give identical bytes and three synthetic point sets equal their golden files byte for byte"
    requirement: RA-3
    verification:
      - kind: unit
        ref: "tests/service/test_svc_chart_svg.py#test_the_mixed_render_equals_its_golden_file"
        status: pass
      - kind: unit
        ref: "tests/service/test_svc_chart_svg.py#test_the_single_point_render_equals_its_golden_file"
        status: pass
      - kind: unit
        ref: "tests/service/test_svc_chart_svg.py#test_the_empty_render_equals_its_golden_file"
        status: pass
      - kind: unit
        ref: "tests/service/test_svc_chart_svg.py#test_two_calls_give_identical_bytes"
        status: pass
    human_judgment: false
  - id: D2
    description: "Band rectangles sit at the methodology edges read from the parameters; backfill is a dashed back-test polyline, live a solid one; the standing line is in desc and as text; no points says no official print yet"
    requirement: RA-3
    verification:
      - kind: unit
        ref: "tests/service/test_svc_chart_svg.py#test_band_rectangles_sit_at_the_methodology_edges"
        status: pass
      - kind: unit
        ref: "tests/service/test_svc_chart_svg.py#test_backfill_is_dashed_and_labelled_and_live_is_solid"
        status: pass
      - kind: unit
        ref: "tests/service/test_svc_chart_svg.py#test_the_standing_line_is_in_the_description_and_as_text"
        status: pass
      - kind: unit
        ref: "tests/service/test_svc_chart_svg.py#test_no_points_says_no_official_print_yet"
        status: pass
    human_judgment: false
  - id: D3
    description: "Every interpolated string is escaped; no script, style, external reference or forbidden dollar-index name in the output (T-5-08)"
    requirement: RA-3
    verification:
      - kind: unit
        ref: "tests/service/test_svc_chart_svg.py#test_hostile_strings_appear_only_escaped"
        status: pass
      - kind: unit
        ref: "tests/service/test_svc_chart_svg.py#test_the_output_has_no_script_style_or_external_reference"
        status: pass
    human_judgment: false
  - id: D4
    description: "official_points selects one official point per month from a real store up to a print_id; a new print charts the same bytes before it is stored as the stored print does after"
    requirement: RA-3
    verification:
      - kind: integration
        ref: "tests/service/test_svc_chart_svg.py#test_official_points_of_the_combined_world"
        status: pass
      - kind: integration
        ref: "tests/service/test_svc_chart_svg.py#test_official_points_up_to_a_print_id_stop_there"
        status: pass
      - kind: integration
        ref: "tests/service/test_svc_chart_svg.py#test_a_new_print_is_charted_the_same_before_and_after_it_is_stored"
        status: pass
      - kind: unit
        ref: "tests/service/test_svc_chart_svg.py#test_select_official_prefers_final_then_live_then_revision_then_print_id"
        status: pass
    human_judgment: false
  - id: D5
    description: "wants_chart is true only for origin live with kind preliminary or final"
    requirement: RA-3
    verification:
      - kind: unit
        ref: "tests/service/test_svc_chart_svg.py#test_wants_chart_is_true_only_for_live_preliminary_and_final"
        status: pass
    human_judgment: false
  - id: D6
    description: "The fixture guard keeps the fred_v1 count and sidecar rules and adds the svg rule; planted unlisted svg, stray directory, stray file and non-svg file are reported (T-5-09)"
    requirement: RA-3
    verification:
      - kind: unit
        ref: "tests/service/test_svc_fixtures_service.py#test_the_committed_fixture_root_is_sound_and_not_empty"
        status: pass
      - kind: unit
        ref: "tests/service/test_svc_fixtures_service.py#test_an_unlisted_svg_file_is_reported"
        status: pass
      - kind: unit
        ref: "tests/service/test_svc_fixtures_service.py#test_a_directory_other_than_the_two_families_is_reported"
        status: pass
      - kind: unit
        ref: "tests/service/test_svc_fixtures_service.py#test_a_non_svg_file_under_svg_is_reported_even_when_listed"
        status: pass
      - kind: unit
        ref: "tests/service/test_svc_fixtures_service.py#test_the_fred_v1_rules_still_apply_next_to_the_svg_rule"
        status: pass
    human_judgment: false
  - id: D7
    description: "How the chart looks to a person (colour contrast of the band fills, label placement, legibility at small sizes)"
    verification: []
    human_judgment: true
    rationale: "The goldens pin the bytes, not that the picture reads well; the owner sees the chart on the page built by plan 05-11."

duration: 8min
completed: 2026-11-25
status: complete
---

# Phase 5 Plan 03: SVG renderer and goldens Summary

**A stdlib-only, deterministic, fully escaped SVG chart renderer (`gli.svg`) with band rectangles drawn from the methodology edges passed in by the caller, dashed back-test and solid live lines, selection of official points from a real store, three byte-for-byte golden renders, and a fixture-integrity guard scoped to `fred_v1` plus a checked `svg/` rule.**

## Performance

- **Duration:** about 8 min
- **Started:** 2026-11-25T17:48Z
- **Completed:** 2026-11-25T17:56Z
- **Tasks:** 2 (one tracer, one auto)
- **Files modified:** 7 (5 created, 2 modified)

## Accomplishments

- `src/gli/svg.py`: `ChartPoint`, `OFFICIAL_KINDS`, `select_official`, `official_points`, `render_svg`, `chart_digest`, `wants_chart`, `chart_for_new_print`, `chart_for_stored_print`. Standard library only (`hashlib`, `html`, `sqlite3`, `typing`); no import of any other `gli` module, so the renderer sits below the REST, MCP and CLI layers.
- The renderer uses a fixed `viewBox="0 0 720 300"`, a plot of 648 by 184 units, two-decimal coordinates (never `-0.00`), presentation attributes only (no `<style>`, no `style=`, no script, no `href`), the SVG namespace as the only URL, and `html.escape(..., quote=True)` on the title, band names, periods, score labels and standing line. A score outside 0 to 100 is clamped for drawing and shown as given.
- Band rectangles are tiled from 0, the four edges and 100 with the five fixed fills; the test recovers each edge from the rectangle geometry and checks it equals `bands.edges` of `methodology/gli-v1.0.toml` (16, 31, 69, 84); other edges move the rectangles.
- Golden renders, written once by the renderer with `GLI_WRITE_SVG_GOLDENS=1` and then compared without the variable:

  | File | Bytes | SHA-256 |
  |---|---|---|
  | `official_backfill_and_live.svg` (6 back-test and 3 live points, scores 0.0, 16.0, 84.0, 100.0 among them) | 2,351 | `35f0c8c6a3fd09d229c9b686163f575f93606206b6b69f9368b88e0a87443307` |
  | `single_point.svg` | 2,043 | `ae6c839674e8c6efb7133e78799ee8c201d1c60fecc3d6fba3d397aefeb56a0a` |
  | `empty.svg` | 1,800 | `4c18a4740288ddc8cad67eb94097ca7ff988ce700c7cbe7c14fa61dfefe02a8b` |

  The mixed golden holds 5 band rectangles, one dashed `backtest` polyline of 6 points, one solid `live` polyline of 3 points, the end circle and the label `49.9`, the axis periods `2026-01` and `2026-09`, the legend and the standing line twice (in `<desc>` and as text).
- `official_points` on the shared combined world returns 2026-07, 2026-08, 2026-09 (backfill finals) and 2026-10 (live preliminary), and 2026-07 to 2026-09 when stopped at the 2026-09 print's id. `chart_for_new_print` before an insert equals `chart_for_stored_print` after it: the test plants a revision-2 live preliminary row in a world copy and compares the two renders byte for byte (the contract plan 05-08 relies on).
- The fixture guard now runs the sidecar and listing rules over `fred_v1/` only (still exactly six files, still regenerated byte for byte), and `svg_problems` requires every file under `svg/` to end in `.svg` and be listed in the README, and reports any other top-level entry. Five planted tests prove the reports; the README gained the `svg/` section.

## Task Commits

1. **Task 1: Tracer, official points from a real store rendered to a deterministic SVG matching three goldens** - `e8c1720` (feat)
2. **Task 2: Fixture-integrity guard scoped to fred_v1 with an svg rule, README section** - `65d7f2b` (test)

**Plan metadata:** the commit holding this SUMMARY (docs).

## Verify results

- Tracer `<verify>` (`pytest -q tests/service/test_svc_chart_svg.py`): `33 passed in 8.08s` after the goldens were written and again at the tracer commit; the tracer gate was re-run in auto mode and passed (tracer verified end to end, expanded to Task 2). The first run, with `GLI_WRITE_SVG_GOLDENS=1`, wrote the goldens; every later run was without it.
- Task 2 command 1 (`pytest -q tests/service/test_svc_fixtures_service.py tests/service/test_svc_chart_svg.py tests/service/test_svc_guards.py`): `98 passed in 9.28s`.
- Task 2 command 2 (`scrub_check.py tests/fixtures_service`): `scrub check: 10 files scanned, 0 hits`.
- Plan acceptance: `grep -c 'def render_svg' src/gli/svg.py` 1; the three golden files exist; `grep -c 'GLI_WRITE_SVG_GOLDENS' tests/service/test_svc_chart_svg.py` 2; `grep -c 'svg_problems' tests/service/test_svc_fixtures_service.py` 4 (at least 2); `grep -c 'svg/' tests/fixtures_service/README.md` 7 (at least 3); `git check-attr text` on a golden prints `unset`.
- `pytest -q tests/service -m "not slow"`: `944 passed, 2 skipped, 1 deselected in 244.63s (0:04:04)`.
- `scrub_check.py --tokens-only src/gli`: `scrub check: 100 files scanned, 0 hits`.
- `ruff check` on `src/gli/svg.py` and `tests/service/test_svc_chart_svg.py`: clean after fixing two findings in my own code.

## Files Created/Modified

- `src/gli/svg.py` - the renderer and the selection of official points
- `tests/service/test_svc_chart_svg.py` - 33 tests: goldens, geometry, escaping, selection, store round trip
- `tests/fixtures_service/svg/*.svg` - three golden renders of synthetic points
- `tests/service/test_svc_fixtures_service.py` - `DOCUMENT_FAMILY`, `GOLDEN_RENDERS`, `svg_problems`, one docstring paragraph, six new tests
- `tests/fixtures_service/README.md` - the `svg/` section with the three file lines

## Decisions Made

- The ranking in `select_official` follows the plan literally (final over preliminary first, then live over backfill). A consequence worth knowing for plan 05-08 and the owner: when a month holds both a backfill final and a live preliminary, the backfill final is drawn. Live finals outrank both, and this case does not arise for live-only stores.
- The plan asked `svg_problems` to report a top-level directory other than the two families. It also reports a top-level file other than `README.md`, because scoping the sidecar rules to `fred_v1` would otherwise leave a stray top-level file unchecked (a planted test covers it). Plan 05-16's DECISIONS row for the guard change can describe it as "fred_v1 family plus an svg rule that also bounds the top level".

## Deviations from Plan

None - plan executed exactly as written, with one addition inside the plan's intent: `svg_problems` also flags stray top-level files (see Decisions Made).

The only edits made while executing were to my own new code: the test regex for coordinates first matched the integer `width`/`height` of the root element and the substring `y` of `fill-opacity`; I restricted it to the body lines and a whitespace-anchored attribute name. Two ruff findings in `src/gli/svg.py` (implicit string concatenation in a list, unsorted `__all__`) were fixed with no change to the output bytes (the goldens still compared equal).

## Authentication Gates

None.

## Issues Encountered

- Task 1 commit leaves `tests/service/test_svc_fixtures_service.py` red until Task 2 (the committed `svg/` files have no sidecar under the old rule); the plan orders it this way and Task 2 followed immediately. The branch is green at the Task 2 commit.
- `ruff check` on `tests/service/test_svc_fixtures_service.py` reports three findings (`I001`, `PLC0206`, `PLW1510`) in lines that were already in the file before this plan; left alone as out of scope.
- The `<acceptance_criteria>` annotations cite `bed97b0` as the planning HEAD; the worktree base is `e35d695`, a descendant, so every check ran as written.

## Known Stubs

None. No stub, placeholder, skipped test or unrun verify was left behind.

## Threat Flags

None. `gli.svg` adds no endpoint, no auth path and no file access; it only formats strings (T-5-08 mitigated and tested; T-5-09 mitigated and tested; T-5-SC accepted, no package added).

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- Plan 05-08 (storage and verify): call `svg.wants_chart(kind, origin)`, then `svg.chart_for_new_print(...)` with `edges` and `names` from `params["bands"]` (via `prints.load_params`) and `disclaimer.STANDING_LINE`; store the text and `svg.chart_digest(text)` in `result_json`; verify with `svg.chart_for_stored_print(conn, print_row, ...)` and a byte comparison.
- Plan 05-11 (chart page) can call `svg.official_points` and `svg.render_svg` directly.
- Plan 05-16 records the guard change in DECISIONS (fixture integrity scoped to `fred_v1` plus an svg rule, K157 per the plan-check note).
- Nothing was pushed or merged.

## Self-Check: PASSED

`src/gli/svg.py`, `tests/service/test_svc_chart_svg.py`, the three `tests/fixtures_service/svg/*.svg` files exist; commits `e8c1720` and `65d7f2b` are in the branch history.

---
*Phase: 05-interfaces-and-packaging-brief-phase-4*
*Completed: 2026-11-25*
