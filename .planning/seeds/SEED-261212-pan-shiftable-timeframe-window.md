---
id: SEED-261212-pan
status: dormant
planted: 2026-12-12
planted_during: Phase 5 G4 host work (owner request)
trigger_when: when planning chart page work after G4
scope: unknown
---

# SEED-261212-pan: Shiftable timeframe window (view one year, or any short span, at any point in time)

## Why This Matters

Owner request (2026-12-12): make the timeframe shiftable at the lower N years or months, so a reader can view one year (for example a fiscal year) at any point on the graph, not only the latest N months.

## Facts to design around
- The chart page now offers Max, 10y, 5y and 1y. Each span is a server-rendered SVG of the latest N points, with the 1 year span as the smallest by owner ruling (K173). Every span ends at the latest print.
- A shiftable window means the start (or end) is chosen by the reader: a slider, drag, arrow buttons, or a start-month picker. A fiscal year needs a chosen start month (calendar year, or a fiscal year starting in another month).
- The page already holds the whole history from `/v1/history`. Drawing a window from any offset can be done in the page script with no new data.
- The page must stay inside the strict policy (one nonce script, one nonce style, no external hosts, text via `textContent`).
- `gli verify` re-renders stored charts from `src/gli/svg.py` and compares them byte for byte, so the shifted view must be page-only (`src/gli/chart.py`) and `svg.py` stays untouched. The Max chart must stay byte-identical to `svg.render_svg`.
- The vertical month and year markers (K174) and the index overlay (quick task 261212-wf8) both follow the selected window, so a shifted window must feed them the same start and end points and the same rebasing to 100 at the window start.
- Auto reload (`RELOAD_MS`) must not snap a shifted window back to the latest print without the reader knowing.

## Open questions
- Window length choices when shifted (12 months only, or also 3 and 6 months, which the owner earlier floated and later capped at 1 year)?
- Control: drag, slider, previous/next buttons, or a fiscal-year picker?
- Should the chosen window live in the URL hash (`#span=1y&from=2021-04`) so it can be shared and bookmarked?

## Scope Estimate

**Unknown**: run `/gsd-capture --seed --enrich SEED-261212-pan` to estimate effort.
