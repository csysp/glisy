---
phase: quick-261212-spf
plan: 01
subsystem: chart-page
tags: [chart, spans, html, javascript, decisions]
requires: []
provides: ["chart page time spans Max/10y/5y/1y", "K173"]
affects: [src/gli/chart.py]
key-files:
  modified:
    - src/gli/chart.py
    - tests/service/test_svc_chart_page.py
    - docs/DECISIONS.md
decisions:
  - "K173: chart page offers spans Max, 10y, 5y, 1y (1 year smallest, owner ruling 2026-12-12); page-only, svg.py untouched"
status: complete
commits: 3
plan_head_before: afcef84f38affe17d185c429104164f5127a62ba
plan_head_after: 809823e3bcac87338b3b68399875234dd4fb83bd
actuals:
  tasks: 3
  commits: 3
---

# Quick 261212-spf: Chart page timespans Summary

The embedded chart page now offers span buttons Max, 10y, 5y and 1y, with one server-rendered `svg.render_svg` chart per offered span, the chosen span kept in `location.hash`, a per-span hover read-out and a 15-minute self-reload.

## What changed

- `src/gli/chart.py`: `SPANS` constant, `_chart_section` renders Max over all points (byte-identical to the old single chart) and each other span over the last N official months, only when the history has more than N months (a span whose render raises ValueError is left out). Button group plus `div.span` wrappers (non-Max carry `hidden`). Single nonce script: `show`, `pick` (hash value accepted only by equality with the page's own wrappers, else `max`), click sets `location.hash`, `hashchange` listener, per-wrapper hover using `pts.slice(-N)`, `RELOAD_MS` (900000) `location.reload()` timer. Small button styles in the single nonce style.
- `tests/service/test_svc_chart_page.py`: offering boundaries (130, 121, 120, 61, 60, 40, 13, 12, 1), span content (last N points, pair count, axis labels), Max byte identity (130-month synthetic and real world), ValueError handling, script-text checks, reload constant equals `DEFAULT_TICK_MINUTES`, no visible reload text, one script/style, pinned `page_csp`, hostile strings on a long history, nothing-external helper.
- `docs/DECISIONS.md`: new heading `## 2026-12-12 — Chart page timespans` with row K173.

## Observed results (run in this session)

- Chart gate (`test_svc_chart_page.py`, `test_svc_chart_svg.py`, `test_svc_chart_store.py`): 78 passed (57 at the starting commit).
- `ruff check src tests/service`: all checks passed. `mypy`: no issues in 62 source files.
- Decision/phase_gate/docs selection of not-slow tests: 239 passed (before and after adding K173).
- `node --check` on the generated script: NODE_CHECK_OK.
- `sha256sum -c` of `src/gli/svg.py` and `src/gli/api.py` against the plan baselines: 2 of 2 OK after every task (both files unchanged).
- K173 checks: heading count 1, row count 1, three cells, no forbidden names, single trailing newline.

## JavaScript verification limit

The JavaScript behaviour (span toggling, hash restore, hover mapping, reload) is covered only by script-text tests and `node --check` (syntax only). It was NOT run in a browser. A browser check is left to the owner.

The full `pytest -m "not slow"` run and the scrub were not run by this task (left to the orchestrator).

## Deviations from Plan

None. The plan was executed as written. One small test wording point: the hash-click assertion checks the literal `location.hash = 'span=' + b.getAttribute('data-span')` in the script, which is how the click listener derives the key.

## Known Stubs

None.

## Threat Flags

None. No new endpoints or trust boundaries; `location.hash` is only compared by equality, never used to build selectors or markup.
