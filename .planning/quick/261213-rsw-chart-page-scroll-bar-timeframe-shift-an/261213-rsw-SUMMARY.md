---
phase: quick-261213-rsw
plan: 01
subsystem: chart-page
tags: [chart, scroll-bar, range-input, shiftable-window, 5y, RA-3]
requires: [K173, K174, K178, K179, K180, K183, K185, K187, K189]
provides: [chart page scroll bar over 1y and 5y shifted windows, K190, K191, K192]
affects: [src/gli/chart.py, tests/service/test_svc_chart_shift.py, tests/service/test_svc_chart_page.py, tests/service/test_svc_chart_context.py, docs/DECISIONS.md]
key-files:
  modified:
    - src/gli/chart.py
    - tests/service/test_svc_chart_shift.py
    - tests/service/test_svc_chart_page.py
    - tests/service/test_svc_chart_context.py
    - docs/DECISIONS.md
key-decisions:
  - "5y windows at a step of 12 months anchored at the first stored month (the only step that fits the unchanged 2,000,000 and 1,000,000 byte limits)"
  - "input event previews by toggling pre-rendered windows; the hash is written on change"
  - "Earlier, Later and the start list are gone; Latest is kept"
status: complete
requirements: [RA-3]
estimate_actuals_note: "actuals are on the plan's own scale (chars/4 over the realized diff of src, tests and docs)"
actuals:
  tokens: 26000
  tasks: 3
  commits: 3
plan_head_before: 1ebe849fac909f713ff41b057c9d94670376bd43
plan_head_after: 8f756b32050488e8ffb0c1767fa31c2f22e07f22
commits: 3
completed: 2026-12-13
---

# Phase quick-261213-rsw Plan 01: Chart page scroll bar and shiftable five year window Summary

The chart page now has, for the 1y and 5y spans, one hidden control group each (caption, start-month read-out, Latest button, an input of type range, a fixed note) that drives pre-rendered windows drawn by the same `svg.render_svg`, `chart.overlay_svg` and `chart.context_layers` calls as the span charts; Earlier, Later and the start list are removed. Dragging only toggles which window is hidden; the hash is written on the change event.

## What was run (and what was not)

All commands below were run in the worktree with the main tree's `.venv/bin/python -I -m pytest -q -p no:cacheprovider`. The pytest `pythonpath` setting puts the worktree's `src` first, which the mutation checks confirm (editing the worktree `chart.py` changed the results).

- Final counts, per file: shift 104 passed and 1 skipped (the overlay click test in the run without overlay buttons); page 60; context 90; chart svg 33; chart store 10; context store 28; context hook 24; context yahoo 73. Together 422 passed, 1 skipped.
- Guard, contract surface, schema parity, phase 5 gate, docs command and settings files: 217 passed. Research guards: 55 passed. `-m "not slow" -k "decision or phase_gate or docs"`: 239 passed, 3354 deselected (run again after DECISIONS.md was edited).
- `ruff check src tests/service`: All checks passed. `mypy`: no issues found in 68 source files. Source token scrub on `src/gli`: 136 files scanned, 0 hits.
- sha256 check of the 21 pinned files: 21 OK (`svg.py` 462f7fd9...e826 and `api.py` b30f6c97...0d24 among them). The four old chart hashes (plain script, context script, `STYLE`, `CONTEXT_STYLE`): unchanged. `node --check` of the four script variants: passed. Changed-file allowlist gate: 0 outside the allowlist; pyproject.toml, uv.lock and fixture roots untouched.
- Node stub-DOM runs of the script taken from the generated page (both groups, with and without overlay buttons): hash grammar, hostile hashes, release and buttons, hashchange, reload timer, hover mapping, toggle-only drag counters.
- Not run: the full not-slow suite and the scrub of the fixture roots (left to the orchestrator, as instructed), any live request.
- Nothing was checked in a browser. Range layout and width, thumb size, pointer and touch drag, key repeat and the history entry per key press, aria-valuetext announcements, range-value restore on reload and the parse time of a page near 1.9 MB are all unverified.

## Measured page size

At 154 months from 2014-01 (the budget test's synthetic world), with 142 one-year windows and 8 five-year windows:

- 1,924,418 bytes with five context series (limit 2,000,000, unchanged; headroom 75,582).
- 902,744 bytes without context (limit 1,000,000, unchanged; headroom 97,256).

The limits were not raised. The planner estimate was about 1.925 MB and 0.90 MB, so the measurement agrees.

## Observed pins (taken after the last script edit; the script was last edited in Task 1, the style in Task 1)

- `chart.SHIFT_STYLE`: 48d259c11960e173d0fbe7d155d91a6f3368513c3437ceeffb7ec8e558e0b34e
- `chart._script('n', shift=True)` (equal to the `context=True` call): 00f7d28d451d7d50f6edae1702f278ee3a1942227a14ce628f5ff93bab31f911
- `PAGE_HASHES[13]`: 147b3ad61db68c99e367cf4878aa2604a9f0752cc0eca96af0ee8a6b4f1efa38
- `PAGE_HASHES[130]`: 0fbd7d64f724c63bd1828026f40803e21a4127a6f9a8ee2ef569ab71b6fe2272
- final `src/gli/chart.py`: efb658a76197eb0eef698865e2ed5e3ddd6349151ceda475a01f3a773837ceda

## Task commits

1. Task 1, scroll bar over the one-year window (tracer): 5c1e9a860d2b51f024e3290f954f478b603ea3b5
2. Task 2, five-year span at a step of 12 months: f82cdd4b42453cacc0533bda27d2f5b859104a4e
3. Task 3, K190 to K192 in `docs/DECISIONS.md`: 8f756b32050488e8ffb0c1767fa31c2f22e07f22

## Mutation checks (each restored; sha256 of `src/gli/chart.py` compared before and after)

Task 1: window slice moved by one month (exact-window tracer test failed); script start validation without the group's-own-starts check (hostile-hash tests failed); input listener writing the hash (drag and release tests failed). Task 2: 5y step 1 (17 failed); 5y offsets starting at 1 (15 failed, but the stability test did not fail, because it checks only that earlier starts persist as months are added); window layers built from the latest window's months (8 failed); group requirement removed from the script's start validation (hostile-hash and pin tests failed); input listener hiding every wrapper (drag counter tests and the script pin failed).

## Deviations from Plan

1. **[Process] No red phase for the first step's implementation.** `src/gli/chart.py` for the 1y group and the script was drafted before the tests were written. The new tests were then run against the unchanged previous `chart.py` (copied aside and restored, sha256 compared): 21 failed, 23 passed, 30 errors of 74 collected (the errors are node runs of the old script). For the 5y step the tests were written and run before the 5y entry was switched on: 30 failed (26 shift file, 4 page file), 133 passed, 1 skipped. New tests that did not fail before the entry: the five-year buttons, drag and hover node tests (they exercise only the generic script), the 5y-group-missing gap test and the one-year starts-at-one-more-month test; the forecasting-wording test was written after the entry.
2. **[Plan wording] `SHIFT_STYLE` range rule.** The plan asked for the range as a "block" of full width and also for no display rule and exactly one `type="range"` in `chart.py`. I used `.shift input{width:100%;margin:.25rem 0}` (no display, no attribute selector), which satisfies the no-display rule and the grep guard.
3. **[Plan wording] 5y marker rule.** The plan said Januaries labelled and Julys as lines on every 5y window; that is the yearly rule of the 10y span. A 60-month chart takes the quarterly rule (quarter starts labelled, `MARK_RULE_MONTHS`), so the label test checks the quarterly rule for all 8 windows and the latest five years.
4. **[Test hygiene] A skip avoided.** A drag-with-layers test that would have added a second skip in the no-context run was folded into the context-only `node_layers` fixture (one skip total, as at HEAD).
5. STATE.md and ROADMAP.md were not updated: this is a quick task outside the phase roadmap, and the orchestrator closes the seed and state. The duration was not measured.

## Existing tests changed

- Page file: only the windows term of the svg count in `test_a_span_is_offered_only_when_the_history_has_more_months_than_the_span` (adds 5y windows).
- Context file: only the two `PAGE_HASHES` values and the comment above them.
- Shift file: removed and replaced (old name to new name): `test_the_controls_are_one_hidden_group_and_one_hidden_note_after_the_span_buttons` to `test_the_controls_are_one_hidden_range_group_after_the_span_buttons`; `test_the_latest_year_shows_the_group_and_no_note` to `test_the_latest_year_shows_the_group_at_the_last_position_and_no_note`; `test_a_shifted_window_is_shown_alone_with_its_note` to `test_a_shifted_window_is_shown_alone_with_its_read_out_and_fixed_note`; `test_clicks_write_the_whole_state_and_never_write_the_latest_start` to `test_the_release_and_the_buttons_write_the_whole_state_and_never_the_latest_start`; `test_earlier_and_later_move_only_among_the_offered_starts` to `test_a_release_writes_the_start_of_the_position_among_the_offered_starts`; `test_only_the_one_year_span_has_windows_and_max_is_the_renderer_output_over_every_point` to `test_only_the_one_year_and_five_year_spans_have_windows_and_max_is_the_renderer_output_over_every_point`. Other tests of the file keep their names with bodies moved to the new readers, ids and harness. No other existing test failed, and none was loosened.

## Known Stubs

None.

## Threat Flags

None. No endpoint, route, auth path or schema was added; the change is page markup and a same-origin script.

## Self-Check: PASSED

- `src/gli/chart.py`, the three test files, `docs/DECISIONS.md` and this summary exist.
- Commits 5c1e9a8, f82cdd4 and 8f756b3 are ancestors of HEAD; `git rev-list --count 1ebe849..HEAD` printed 3 before this summary was committed.
