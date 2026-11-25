---
phase: 05-interfaces-and-packaging-brief-phase-4
plan: 08
subsystem: runner-verify
tags: [svg, chart, prints, verify, append-only, d-06]
status: complete

requires:
  - phase: 05-interfaces-and-packaging-brief-phase-4
    provides: plan 05-03 svg.py (wants_chart, chart_for_new_print, chart_for_stored_print, chart_digest)
provides:
  - chart_svg and chart_svg_sha256 stored in result_json of every live preliminary and final print, through the existing extra mechanism
  - gli verify re-render check of the stored chart and its digest (fields result_json.chart_svg and result_json.chart_svg_sha256)
affects: [05-11]

actuals:
  tokens: 5200   # chars/4 over the diff (runner.py, verify.py, one new test file)
  tasks: 2
  commits: 2
plan_head_before: 2b660965edd0299798c2d2d2c310ba3e62a1bca9
plan_head_after: 7160bec69dc8fbbc7655e530e0133d0a2e6a6a04

tech-stack:
  added: []
  patterns:
    - "a derived artefact rides in result_json via prints.store(extra=...) so the schema and SCHEMA_VERSION stay untouched"
    - "verify names a chart mismatch by print, kind, period and field with fixed words, never the SVG text"

key-files:
  created:
    - tests/service/test_svc_chart_store.py
  modified:
    - src/gli/runner.py
    - src/gli/verify.py

key-decisions:
  - "No new report.checks entry: the chart check lives inside the per-print findings, so the replay-last assertion still holds"
  - "A stored chart that is not text, or a re-render that raises, is a finding named by a fixed phrase or the exception type only"

requirements-completed: [RA-3]
---

# Phase 5 Plan 08: Stored chart per live official print Summary

**Live preliminary and final prints are stored with their deterministic chart SVG and its SHA-256 in result_json, and `gli verify` re-renders every stored chart and flags a changed chart or a wrong digest, with no schema change.**

## What was built

- `src/gli/runner.py` `_compute_due`: when `svg.wants_chart(item.kind, "live")`, the extra holds `chart_svg` (from `svg.chart_for_new_print` with the methodology band edges and names and the standing line) and `chart_svg_sha256`. Nowcast and flash prints get neither key. `run_once` is otherwise unchanged.
- `src/gli/verify.py`: `_chart_findings`, called at the end of `_print_findings`. For a print whose result_json holds `chart_svg` it re-renders from the immutable rows up to and including the print (`svg.chart_for_stored_print`) and reports `result_json.chart_svg` on any byte difference and `result_json.chart_svg_sha256` when the stored digest is not the digest of the stored text. Prints without a chart are not checked.
- `tests/service/test_svc_chart_store.py` (10 tests), on copies of the combined world built through the runner.

## Verification (all run offline in this worktree)

- `uv run --group research pytest -q tests/service/test_svc_chart_store.py tests/service/test_svc_run_idempotent.py`: 21 passed (tracer gate, task 1).
- `uv run --group research pytest -q tests/service/test_svc_chart_store.py tests/service/test_svc_verify_corruption.py tests/service/test_svc_replay.py`: 31 passed.
- `uv run --group research pytest -q tests/service -m "not slow"`: 1131 passed, 2 skipped, 1 deselected.
- `uv run --group research python -I research/phase0/scrub_check.py --tokens-only src/gli`: 114 files scanned, 0 hits.
- Acceptance greps: `chart_svg` in runner.py 2 (>=2), `SCHEMA_VERSION = 1` 1, `chart_for_stored_print` in verify.py 1, `result_json.chart_svg` in the new test 3 (>=1).

## Behaviours shown by tests

- The world's live preliminary 2026-10 carries `chart_svg` and a matching `chart_svg_sha256`; re-rendering from the store gives the stored bytes exactly; the chart has a dashed backfill polyline of three points and a solid live polyline of one, and its `<desc>` holds the standing line.
- Flash 2026-10, nowcast 2026-11 and the three backfill finals have no chart keys.
- A live final stored through the runner's own extra-building path (helper in the test) gets a chart that re-renders byte for byte, and verify stays clean.
- A second identical no-fetch run leaves every print row, result_json included, unchanged.
- Verify of an untouched world exits 0 with no finding. A one-character change to `chart_svg` exits 1 with a finding for the preliminary (print id, kind, 2026-10, field `result_json.chart_svg`) and no `<svg` in the output; a changed digest alone gives exactly one finding, `result_json.chart_svg_sha256`.

## Deviations from Plan

None - plan executed as written. In the tamper test the digest finding appears next to the chart finding (the digest no longer matches the altered text), which the plan's behaviour list allows; the wrong-digest test shows it alone.

## Known Stubs

None.

## Threat Flags

None. No new endpoint, auth path or schema change; T-5-26 and T-5-27 are covered by the tamper tests and the unchanged `SCHEMA_VERSION = 1`.

## Notes

- The repo has no ruff configuration and existing files are not ruff-format clean, so only the pyflakes rules (F) were checked on the touched files; they pass.
- STATE.md and ROADMAP.md were not modified (the orchestrator owns them in this wave).

## Self-Check: PASSED

- src/gli/runner.py, src/gli/verify.py, tests/service/test_svc_chart_store.py: present.
- Commits 26543aa and 7160bec are on the branch.
