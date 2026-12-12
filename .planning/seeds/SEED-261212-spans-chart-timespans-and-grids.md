---
id: SEED-261212-spans
status: dormant
planted: 2026-12-12
planted_during: Phase 5 G4 host work (owner dev notes)
trigger_when: when planning chart page work after G4
scope: unknown
---

# SEED-261212-spans: Chart timespans (Max, 10y, 5y, 1y, 3 months, 1 month, 1 week) and grid lines

## Why This Matters

Dev note (owner, 2026-12-12): add timespans (max, 10y, 5y, 1y, 3 months, 1 month, 1 week) and grids to the chart.

## Facts to design around
- The page calls same-origin `/v1/history` and draws one fixed-geometry SVG (720 x 300 viewBox) built by `src/gli/svg.py`.
- Official prints are monthly. A 1 week, 1 month or 3 month window therefore holds zero to three monthly points. Short spans only make sense if the live flash and weekly nowcast prints are drawn too. Decide whether the history operation should return them (a contract change) or whether short spans are hidden when they would be empty.
- Max is 2014-01 to the latest print today (153 back-test months plus live ones).

## Constraint that matters
- `gli verify` re-renders every stored chart of a live official print from `svg.py` and compares it with the stored copy. Changing the SVG renderer makes verify fail on existing stored charts. Do timespans, grids and the cursor in the page script and page CSS, not in `svg.py`, or version the renderer with a new methodology-style note and a recompute rule. A DECISIONS row is needed either way.
- The page policy is strict (nonce script and style, no external hosts); keep it.

## Scope Estimate

**Unknown**: run `/gsd-capture --seed --enrich SEED-261212-spans` to estimate effort.
