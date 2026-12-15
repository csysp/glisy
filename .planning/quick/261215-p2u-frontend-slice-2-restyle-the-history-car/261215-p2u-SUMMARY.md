---
phase: quick-261215-p2u
plan: 01
subsystem: chart-page
tags: [frontend, history-card, css, lazy-script, earlier-later, size-budget]
requires:
  - phase: quick-261214-sev
    provides: frontend slice 1 (the page shell, K203 to K205)
provides:
  - the History card of the page at GET / as the design canvas draws it (light theme)
  - Earlier and Later buttons in the shift group (lazy script, two click handlers)
  - 13 History card tests and a stub DOM harness with the earlier and later operations
affects: [chart page, size budgets, slice 3 of the frontend seed card]
tech-stack:
  added: []
  patterns:
    - "canvas colours as CSS rules over unchanged svg presentation attributes (svg.py untouched)"
    - "CSS order only on boxes that never take focus, so focus order equals document order"
key-files:
  created:
    - tests/service/test_svc_chart_history.py
  modified:
    - src/gli/chart.py
    - tests/service/svc_lazy.py
    - tests/service/test_svc_chart_lazy.py
    - tests/service/test_svc_chart_gzip.py
    - tests/service/test_svc_chart_page.py
    - tests/service/test_svc_chart_shell.py
    - tests/service/test_svc_chart_context.py
    - tests/service/test_svc_chart_shift.py
    - docs/DECISIONS.md
    - .planning/seeds/SEED-261214-frontend-implement-the-design-canvas-frontend.md
key-decisions:
  - "K206: History card by CSS in chart.py only; Earlier and Later return (reverses that part of K190)"
  - "K207 (Open (owner)): six size ceilings raised to the smallest multiple of 500 leaving 3 per cent headroom"
requirements-completed: [RA-3]
status: complete
estimate:
  tokens: 240000
  raw_tokens: 240000
  tasks: 3
  confidence: low
actuals:
  tokens: 25287
  tasks: 3
  commits: 2
plan_head_before: 2f7b9111b19b5a38f3020c7e03d209abffb99b1b
plan_head_after: 878e8718ebe264675cbaeb5582ae0696f2c92220
commits: 2
completed: 2026-12-15
---

# Phase quick-261215-p2u Plan 01: Frontend slice 2, the History card Summary

**The History card is now the design canvas card (segmented span switcher, Compare with chips, full-width chart with canvas stripe colours, grey shift panel with Earlier and Later), done as CSS in `chart.py` over unchanged svg attributes, with the lazy script gaining two click handlers.**

## What was built

- `src/gli/chart.py` (only file changed under `src`): the four style constants restyled, the shift group markup (`shift-bar`, `shift-slide`, Earlier and Later buttons), `ChartBlock.shift_html` so the groups follow the hover line, the Compare with label, and in the lazy script the three buttons found by class, the disabled flags for Earlier and Later, and the two click handlers that write the neighbouring position through the existing writer.
- `tests/service/test_svc_chart_history.py`: 13 test functions (the tracer on the 154-month served page and the stub DOM, markup, style, colours, contrast computed from the style, touch sizes, Earlier and Later steps and flags).
- `tests/service/svc_lazy.py`: H1 and H2 (buttons by class, operations `earlier` and `later`).
- 29 existing test functions repaired with their claims kept, one renamed (`..._after_the_span_buttons` to `..._after_the_hover_line`), none removed; six size ceilings raised (K207).
- `docs/DECISIONS.md`: heading `## 2026-12-15 — Frontend slice 2` with K206 to K209; seed card says slice 2 done and still lists slice 3.

## Commits

- `1a16044cc8682e7c9a2187706f1bddcbc4a89f57` feat(chart): restyle the History card to the design, slice 2 (quick-261215-p2u)
- `878e8718ebe264675cbaeb5582ae0696f2c92220` docs(quick-261215-p2u): record K206 to K209, frontend slice 2

Branch: `worktree-agent-a622ffa3139c403de` (base 2f7b911). `git rev-list --count 2f7b911..HEAD` printed 2.

## Measured sizes and ceilings (budget test, python 3.13)

| Page | Plain | Gzipped | Old ceilings | New ceilings | Headroom |
|------|-------|---------|--------------|--------------|----------|
| 154 months, five series | 39,066 | 10,829 | 38,000 / 10,500 | 40,500 / 11,500 | 1,434 (3.54%) / 671 (5.83%) |
| 154 months, no series | 37,066 | 10,412 | 36,000 / 10,000 | 38,500 / 11,000 | 1,434 (3.73%) / 588 (5.35%) |
| 310 months, five series | 45,977 | 12,922 | 46,000 / 13,000 | 47,500 / 13,500 | 1,523 (3.21%) / 578 (4.28%) |

Growth per added month 44.3 plain and 13.4 gzipped (ceilings 70 and 30, unchanged); largest window reply 11,151 plain and 3,327 gzipped (ceilings 13,000 and 4,000, unchanged). The ceiling printer gave `plain154 40500 packed154 11500 plain_no 38500 packed_no 11000 plain310 47500 packed310 13500`, equal to the drafted values. No size hit its (new) ceiling.

## Checks actually run (all in this session)

- Handshake S1 to S6: HEAD 2f7b911 (descendant of 7753e62), 17 of 17 file shas OK, K205 present once and no K206, history file absent, node v22.23.4, 17 of 17 names present.
- Baselines S7 (before any edit): 107, 254, 69, 43, 217, 55, 239, ruff 0, mypy 0, token scrub 1, scrub 1835 allowed and 0 hits, methodology 1; all equal to the plan values.
- Tracer red at the unedited source (1 failed), green after E1 to E16 and H1 and H2.
- After Task 1 and again after Task 2: the eight chart files gave 40 failed (391 passed, 1 skipped; then 403 passed, 1 skipped), failing functions = exactly the 29 of the table, 0 outside it.
- Task 2: history file 13 passed; 34 mutation rows all bit (no SURVIVED, no ANCHOR COUNT, `chart.py` restored to its recorded sha); ceilings equal drafted.
- Task 3: pin printer diff against the drafted output empty (20 pins); nine edited files hash to the drafted final shas; lazy plus gzip plus cache 107, page plus context plus shift 254, shell 69, history 13, svg plus store 43, guards 217, research guards 55, decision selection 239 (also re-run after K206 to K209 were written: 217 and 239), ruff 0, mypy 0, token scrub 1, scrub 1835 allowed and 0 hits, methodology 1, the 20 pinned files and the 4 untouched files OK, no fixture or packaging change, no file outside the plan list, forbidden-name count 0, test-name check 1, K206 to K209 lint 1, seed card checks 1 and 1.
- Not run: the full suite and the fixture-root scrub (the orchestrator runs them), any browser, Tailscale Serve, touch hardware, a screen reader, Python 3.14 and the Alpine image, the real store.

## Deviations from Plan

None - the plan was executed as written. Every edit block applied exactly once, every derived pin, size and ceiling equalled the drafted value, and no stop condition was met.

Environment note (not a deviation of the code): the worktree had no `.venv`, so a local one was built from symlinks to the main virtual environment with the scripts' shebangs and `gli.pth` pointing at this worktree (S4 allows this; `.venv` is git-ignored). The main checkout was not touched.

## Known Stubs

None.

## Threat Flags

None - only constant text, CSS and two buttons were added; no new endpoint, auth path or schema.

## Open for the owner

K207 (budget raise, Open (owner)) and K209 (browser checks, the return of Earlier and Later, the colour deviations, the chip border contrast, slice 3). Nothing was seen in a real browser.

## Self-Check: PASSED

- `src/gli/chart.py`, `tests/service/test_svc_chart_history.py`, `docs/DECISIONS.md`, the seed card and this file exist.
- Commits `1a16044` and `878e871` are ancestors of HEAD.
