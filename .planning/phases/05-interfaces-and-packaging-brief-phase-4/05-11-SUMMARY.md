---
phase: 05-interfaces-and-packaging-brief-phase-4
plan: 11
subsystem: interfaces
tags: [chart-page, html, csp, svg, freshness, d-06]
requires:
  - phase: 05-03
    provides: svg.render_svg, svg.chart_for_stored_print
  - phase: 05-08
    provides: stored chart_svg in result_json of live preliminary and final prints
  - phase: 05-09
    provides: Host allow-list, body cap and security-header middlewares on build_app
provides:
  - "GET / : one server-rendered chart page (inline SVG, latest official value, freshness table, last run, standing line, nonce'd hover script)"
  - "GET /v1/prints/{print_id}/chart.svg : stored SVG for live official prints, on-demand rendered SVG for backfill official prints"
  - "gli.chart.page_html, page_csp, SVG_CSP"
affects: [05-12, packaging, G4]
tech-stack:
  added: []
  patterns:
    - "Asset routes live in api._add_asset_routes, include_in_schema=False, before the /v1 fallback and the MCP mount"
    - "Per-response CSP nonce from secrets.token_urlsafe(16); every dynamic string through html.escape(quote=True)"
key-files:
  created:
    - src/gli/chart.py
    - tests/service/test_svc_chart_page.py
  modified:
    - src/gli/api.py
key-decisions:
  - "Backfill official prints are rendered on demand with the same deterministic renderer and answered with X-GLI-Chart-Source: rendered (owner ruling: stored SVGs are for live prints only)"
  - "A failed operation call degrades the page to an escaped 'not available' section instead of an error; the standing line always shows"
  - "print_id is bounded 1..2**63-1 by the path validator so an oversized id is a 400 bad_request, not a SQLite overflow fault"
patterns-established:
  - "The hover script's chart geometry (width, left, right) is read from svg.WIDTH/LEFT/RIGHT, not retyped"
requirements-completed: [RA-3]
duration: 35min
completed: 2026-11-25
status: complete
commits: 3
plan_head_before: 74d6b00fe5dfb2763cd7e55f83a267c5dc32257c
plan_head_after: e749ce3bc843371d160f6d49f53aff93c831455a
actuals:
  tokens: 5700
  tasks: 2
  commits: 3
---

# Phase 5 Plan 11: Chart page and per-print SVG route Summary

One self-contained, escaped HTML chart page at `GET /` (inline SVG from the same `svg.render_svg` the stored charts use, freshness table, standing line, nonce'd same-origin hover read-out under a `default-src 'none'` CSP) and a stable `GET /v1/prints/{id}/chart.svg` route serving the stored chart of a live official print or an on-demand render of a backfill one.

## What was built

- `src/gli/chart.py` (stdlib plus `gli.svg` only): `page_html(history, status, edges, names, standing_line, nonce)`, `page_csp(nonce)`, `SVG_CSP`. HTML5 document, one `<style nonce>` and one `<script nonce>`; the script calls `fetch('/v1/history')` and writes text with `textContent` only; no inline handler attributes, no `src`, no link, no external URL.
- `src/gli/api.py`: `GET /` (calls `history`, `status` and `methodology` through `ops.call`; headers CSP with nonce, nosniff, no-referrer, no-store) and `GET /v1/prints/{print_id}/chart.svg` (`print_row` through `ops.reader()`; kinds other than preliminary and final or no row give `not_found`; stored `chart_svg` returned byte for byte with `X-GLI-Chart-Source: stored`, otherwise `svg.chart_for_stored_print` with the print's own methodology bands and `rendered`). Both `include_in_schema=False`, added before the `/v1` fallback and the MCP mount.
- `tests/service/test_svc_chart_page.py`: 14 tests on a copy of the combined world.

## Task commits

| Task | Commit | Description |
|------|--------|-------------|
| 1 (tracer) | c938602 | GET / page, nonce CSP, degraded page; 5 tests |
| 2 RED | 69ed888 | Route, escaping and no-external-resource tests |
| 2 GREEN | e749ce3 | chart.svg route |

## Verification (real output)

- Tracer, after Task 1: `uv run --group research pytest -q tests/service/test_svc_chart_page.py` -> `5 passed in 11.11s`.
- Task 2 RED (route absent): `3 failed, 11 passed` (stored, rendered and bad-id tests failed with 404; flash/nowcast not_found tests passed trivially through the existing `/v1` fallback, and the escaping tests passed because they target `GET /`, which Task 1 already covered).
- Task 2 plan verify: `pytest -q tests/service/test_svc_chart_page.py tests/service/test_svc_schema_parity.py tests/service/test_svc_request_bounds.py` -> `108 passed in 16.86s`.
- Final run of the page file: `14 passed in 11.70s`.
- Scoped neighbours (page, contract surfaces, fallbacks, guards, secrets, chart svg, chart store, image static; `-m "not slow"`): `255 passed in 36.86s`. The guards file covers the D8 name scan and the MCP-import-isolation scan over `api.py` and `chart.py`.
- Acceptance greps: `def page_html` 1, `token_urlsafe` 1 in api.py, `chart.svg` 2 in api.py, `X-GLI-Chart-Source` 2 in the test file.
- `ruff check` on the three files: all checks passed.

## Not run

- The plan's second Task 2 verify command (`pytest tests/service -m "not slow"`, whole service suite) and the unscoped scrub scan were NOT run, per the wave instruction (the orchestrator runs them after merging 05-10, 05-11 and 05-12).
- No browser run: the hover script was not executed in a browser (no browser in this environment). Its text is asserted only as page content; the JS behaviour is unverified.
- Tracer red-first: Task 1 tests were written together with the code and passed on first run (no separate red); Task 2 was red-first as above.

## Deviations from Plan

None to scope. Minor notes:

- **[Rule 2 - Missing critical] oversized `print_id`:** a path id above 2**63-1 would raise a SQLite overflow; the route validates `1 <= print_id <= 2**63-1` so it answers 400 `bad_request` (tested).
- **[Rule 1 - lint] BLE001:** `except Exception` in the route was replaced by a specific tuple (`sqlite3.Error, LookupError, ValueError, TypeError, OSError`) that logs the exception type only and raises `GliError("fault")`; a `GliError` passes through untouched. `ruff check src/gli` still reports 6 findings in files this plan did not touch (pre-existing; `operations.py` has the same BLE001 pattern).
- `ruff format` was not applied: the repository's existing code is not formatted to its defaults.

## Known Stubs

None.

## Threat Flags

None beyond the plan's threat model. Mitigations present and tested: T-5-37 (escaping, nonce CSP, `textContent`, hostile-string test), T-5-38 (no external URL, `connect-src 'self'`, no-referrer), T-5-39 (SVG route CSP, nosniff, `image/svg+xml`, no script in the asset).

## Self-Check: PASSED

- Files exist: src/gli/chart.py, src/gli/api.py, tests/service/test_svc_chart_page.py.
- Commits c938602, 69ed888, e749ce3 are ancestors of HEAD; `git rev-list --count 74d6b00..HEAD` was 3 before this summary commit.
- STATE.md, ROADMAP.md and frozen paths untouched; nothing pushed.
