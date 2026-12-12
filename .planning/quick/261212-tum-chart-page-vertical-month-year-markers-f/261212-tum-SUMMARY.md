---
phase: quick-261212-tum
plan: 01
subsystem: chart-page
tags: [chart, svg, markers, page-only]
requires: []
provides:
  - "chart.markers, chart.overlay_svg: vertical month and year markers as a separate overlay svg per span chart"
  - "DECISIONS row K174"
affects: [src/gli/chart.py, tests/service/test_svc_chart_page.py, docs/DECISIONS.md]
tech-stack:
  added: []
  patterns: ["page-level overlay svg beside the unchanged stored-chart svg"]
key-files:
  created: []
  modified:
    - src/gli/chart.py
    - tests/service/test_svc_chart_page.py
    - docs/DECISIONS.md
key-decisions:
  - "R1: 5y keeps all 20 quarter labels; crowding is bounded by spacing (>= 30 viewBox units), caps 12 labels per overlay and 20 for a quarter overlay"
  - "R2: marker rule picked by months shown with thresholds 12, 60, 120 taken from SPANS; a short Max takes the rule of the smallest span that holds it"
  - "R3: labels sit above the plot area at y 18; known limit: a near-100 end score label can touch a marker label at the right end"
requirements-completed: [RA-3]
status: complete
actuals:
  tokens: 40000
  tasks: 3
  commits: 4
plan_head_before: d3b58e316e08285c7b7ac243f806c176d6997ae3
plan_head_after: c7e247f1329bdb455dcbd6d6122e290de081ca68
completed: 2026-12-12
---

# Quick 261212-tum Plan 01: Chart page vertical month and year markers Summary

Each span chart of the embedded chart page now has a second inline svg (class `marks`) drawn over it, holding vertical month and year marker lines and labels placed on the chart's own point x; `svg.py`, `api.py` and the generated page script are unchanged.

## Planner decisions (recorded in K174)

- **R1, 5y label count.** The request asked for every quarter start labelled and for about 13 labels at most; both cannot hold (a 60-month window has exactly 20 quarter starts). The quarter labels are kept and "never crowd" is enforced by spacing: adjacent labels at least 30 viewBox units apart (32.95 at 60 months), at most 12 labels per overlay, 20 for a quarter overlay (5y, or a Max of 13 to 60 months). A one-line rule change if the owner prefers fewer labels.
- **R2, Max on a short history.** The rule is picked by the number of months shown, with thresholds 12, 60 and 120 taken from `SPANS`: 1y, 5y and 10y get exactly their rules; Max takes the rule of the smallest span that holds it, or the year-step rule above 120 months (the owner's 154-month store gets a label every second year).
- **R3, label placement.** Labels sit above the plot area (y = svg.TOP - 10 = 18), clear of the band shading and of the chart's own axis labels. Known visual limit: when the last score is near 100 its end label (near y 20) can touch a marker label at the right end; accepted.

## What was built

- `src/gli/chart.py`: `_period` (ASCII-digit YYYY-MM only), `Marker`, `markers`, `_mark_xs`/`_mark_n` (mirror `svg._xs`/`svg._n`), `overlay_svg`; overlay emitted after each span chart inside its wrapper; three CSS rules appended to the single nonce style; docstring updated.
- `tests/service/test_svc_chart_page.py`: `wrappers()` now returns the chart part only, new `overlays()`; three `</svg>` counts updated; tests for marker x equal to the chart point x on 1, 12, 60, 120, 130 months and the real world; exact label lists per span and per Max length (1, 12, 40, 120, 154, 400); crowding bounds on 11 page lengths plus 400 and 1000 months; hostile periods (including full-width digits) give no marker; layering and CSS-rule checks.
- `docs/DECISIONS.md`: new section `## 2026-12-12 — Chart page month and year markers` with the single row K174.

## Gate results actually run (executor)

- Chart gate (`tests/service/test_svc_chart_page.py test_svc_chart_svg.py test_svc_chart_store.py`): 103 passed (78 at the starting commit).
- `ruff check src tests/service`: all checks passed.
- `mypy`: no issues in 62 source files.
- `-m "not slow" -k "decision or phase_gate or docs"`: 239 passed.
- K174 grep and structure checks: one heading, one row, three cells, no forbidden names, single trailing newline.
- SHA-256 guards: `src/gli/svg.py` and `src/gli/api.py` both match the baselines (count 2); `sha256(chart._script('n'))` equals `b15c7099...5f54` (SCRIPT_UNCHANGED).
- NOT run, left to the orchestrator: the full `pytest -m "not slow"` and the scrub.

## Not checked in a browser

The overlay's layout over the chart (CSS positioning of the second svg) and the hover read-out through the overlay (pointer events off) were verified only by markup and CSS-text tests, not in a browser. A browser check is left to the owner.

## Deviations from Plan

**1. [Rule 1 - Bug] `Marker.index` renamed to `Marker.position`**
- **Found during:** Task 3 gate (`mypy`)
- **Issue:** a NamedTuple field named `index` shadows `tuple.index`; mypy reported an assignment error.
- **Fix:** field renamed to `position` in `src/gli/chart.py` and the one test use. No behaviour change.
- **Commit:** aeb9a72

**2. Process note (TDD order).** Task 1 and Task 2 code and tests were written together and the tests were run green; a separate failing-first run was not recorded.

## Known Stubs

None.

## Threat Flags

None. No new endpoint, auth path or file access; the overlay is page markup built from integers parsed from ASCII-digit YYYY-MM strings.

## Commits

- ab993cc feat: marker overlay on every span chart (Task 1)
- 8c8d5fa test: label rules, crowding, hostile periods, layering (Task 2)
- aeb9a72 fix: rename Marker.index to position
- c7e247f docs: K174 (Task 3)

## Self-Check: PASSED

Files exist (`src/gli/chart.py`, `tests/service/test_svc_chart_page.py`, `docs/DECISIONS.md`); commits ab993cc, 8c8d5fa, aeb9a72, c7e247f are ancestors of HEAD.
