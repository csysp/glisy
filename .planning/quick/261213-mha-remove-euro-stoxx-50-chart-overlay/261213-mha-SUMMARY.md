---
phase: quick-261213-mha
plan: 01
subsystem: chart-page
tags: [chart, context-overlay, removal, tests, decisions]
status: complete

requires:
  - phase: quick-261213-guw
    provides: the EURO STOXX 50 overlay (slice 3) that this change removes
provides:
  - the chart page and the refresh hook know two series (S&P 500, Nasdaq Composite) and one host
  - six tests for a context file that still holds the removed series' stored rows
  - K186 in docs/DECISIONS.md
affects: [chart page, context refresh hook, docs/DECISIONS.md]

actuals:
  tokens: 27477   # chars/4 over the diff of src, tests and docs between the plan base and HEAD (before this file)
  tasks: 2
  commits: 2
plan_head_before: 0d31d50ff9f16f5af0074c85336cd9e929af235e
plan_head_after: 49ed3f1b6e49b6adb3c15bb1f3680c00d447981f

tech-stack:
  added: []
  patterns: [restore changed files to a named earlier commit instead of hand-reverting]

key-files:
  created: []
  modified:
    - src/gli/chart.py
    - src/gli/context/view.py
    - src/gli/context/refresh.py
    - tests/service/svc_context.py
    - tests/service/test_svc_context_hook.py
    - tests/service/test_svc_chart_context.py
    - tests/service/test_svc_chart_shift.py
    - docs/README.md
    - docs/DECISIONS.md
  deleted:
    - src/gli/context/ecb_context.py
    - tests/service/test_svc_context_ecb.py

key-decisions:
  - "K186: the EURO STOXX 50 overlay is removed (owner, 2026-12-13); the monthly completeness branch of view.py goes with it"

requirements-completed: [RA-3]

duration: about 40 minutes
completed: 2026-12-13
---

# Quick 261213-mha Plan 01: Remove the EURO STOXX 50 chart overlay Summary

The EURO STOXX 50 overlay is removed end to end: the fetcher module, its registry entry, its fixed strings, its share of the refresh hook (which now asks fred.stlouisfed.org only, as before slice 3) and the tests that existed only for it. A context file that still holds the stored ECB rows is neither read nor written, and the page for it is byte-equal to the page without those rows.

## Commits

| Task | Commit | What |
|------|--------|------|
| 1 | bbf1c7547b9421be1a062e69ff8bb194973614ef | series removed along the path a stored row takes; six `legacy_ecb` tests red first, then green |
| 2 | 49ed3f1b6e49b6adb3c15bb1f3680c00d447981f | shift tests back to two series, README clause, K186 |

Nothing was pushed or merged. The commit that holds this file comes after these two.

## What was run (each result as printed)

Red first (Task 1, before any source edit): the six `legacy_ecb` tests all failed against the unchanged sources, for these reasons: the page with stored rows offered an extra EURO STOXX 50 button; the page of a file with only stored rows differed from the page of the setting off (overlay group and styles present); `page_series` returned three keys; the hook returned an outcome for the old key; the module was still importable; a caller object under the old key changed the pinned page bytes. After the removal: `6 passed, 78 deselected`.

Task 1 gate:
- chart and context files without the shift file (`test_svc_chart_context.py`, `test_svc_context_hook.py`, `test_svc_context_store.py`, `test_svc_chart_page.py`, `test_svc_chart_svg.py`, `test_svc_chart_store.py`): `233 passed`.
- `git diff --quiet 48585bb` on the four restored paths: exit 0. Deleted files still present: 0. ECB-name grep over `src`: 0. Files naming the module outside the chart context test: 0. Files naming the ECB test helpers outside the shift file: 0. `find src/gli -name '*.py'`: 67 (68 before).
- chart.py numstat against 20e6c10: 4 added, 13 removed (printed as 413).
- sha256 check of 20 pinned files (svg.py, api.py, 16 more, restored view.py and refresh.py): 20 OK. At baseline, before the restore, the 18 pinned files: 18 OK.
- six script and style hashes: unchanged (exit 0, at baseline and again at the end).
- `ruff check src tests/service`: All checks passed. `mypy`: no issues found in 67 source files.

Mutation checks of Task 1, each restored and confirmed by sha256 before and after: adding the literal ECB host to the hook's host set failed the hook test (1 failed, 5 passed); making `page_series` loop over the registry keys plus the old key failed the view test on its log assertion (1 failed, 5 passed). The mutations were not committed.

Task 2 gate:
- `test_svc_chart_shift.py` alone: `64 passed, 1 skipped`. The two-series pins were not edited after the first run: the observed values equal the values the plan gave.
- budget test printed `page bytes with two series: 1206611` and `page bytes without context: 839169` (both equal the planning observations); thresholds 1,600,000 and 1,000,000 unchanged.
- pin mutation: changing one hex character of the 13-month two-series page pin failed `test_strip_removing_the_additions_recovers_the_head_page_with_two_series[13]`; file restored, sha256 equal before and after (401b96b5...aaba).
- seven chart and context files including the shift file: `297 passed, 1 skipped`.
- guard, contract surface, schema parity, phase 5 gate, docs command and settings files: `217 passed`.
- research guards: `55 passed`.
- decision selection (`-m "not slow" -k "decision or phase_gate or docs"`): `239 passed, 3229 deselected` before K186, and `239 passed, 3229 deselected` again after K186 was written.
- `ruff check src tests/service`: All checks passed. `mypy`: no issues found in 67 source files.
- token scrub `--tokens-only src/gli`: `scrub check: 136 files scanned, 0 hits`.
- 7-file pin check (svg.py, api.py, ecb.py, parsers.py, fred_context.py, view.py, refresh.py): 7 OK.
- `node --check` of the four script variants: NODE_CHECK_FOUR_VARIANTS_OK.
- README: `EURO STOXX` count 0; README numstat 1 added, 1 removed (printed as 101).
- K186 heading count 1; K186 structure check printed 1 (one row, three cells, no forbidden names, one trailing newline); removed lines in DECISIONS.md: 0.
- fixture roots and packaging (pyproject.toml, uv.lock, fixtures, closed roots) changed files: 0. Changed-file set outside the allow-list: 0.
- sha256 of final `src/gli/chart.py`: c04f5b988e8d21a3dbfb433d8386535a494bdb1995718d8c4f40b55b86634015.

## Not run

- the full not-slow suite and the scrub of the fixture roots (left to the orchestrator, as the plan says);
- any browser: nothing was looked at on screen;
- any live request (the offline guard forbids it);
- the real store of the owner: the legacy rows in the tests are synthetic.

## Deviations from Plan

None in substance. Two small notes:
- The three chart.py edits were applied with a short scripted exact-string replace (each string asserted to occur once) instead of the Edit tool; the result is the numstat the plan requires.
- The sixth test loops over the two history lengths (13 and 130) instead of being parametrized, so that the plan's `-k legacy_ecb` selection collects exactly six tests.

STATE.md and ROADMAP.md were not touched: this is a quick task with no phase row, and the orchestrator owns them. `.planning/WINDOWS.md` was not touched: no stub, skipped test or unrun verify was left.

## Known Stubs

None.

## Threat Flags

None. No new endpoint, auth path, file access or schema change; egress of the context hook shrank from two hosts to one.

## Self-Check: PASSED

Both commits exist (`git merge-base --is-ancestor` on bbf1c75 and 49ed3f1 against HEAD), the two deleted files are absent, the changed files listed above exist, and every gate result above was printed in this session.
