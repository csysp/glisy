---
id: SEED-261212-cursor
status: dormant
planted: 2026-12-12
planted_during: Phase 5 G4 host work (owner dev notes)
trigger_when: when planning chart page work after G4
scope: unknown
---

# SEED-261212-cursor: A cursor on the chart (crosshair with the month, score and band)

## Why This Matters

Dev note (owner, 2026-12-12): need a cursor.

## Facts
- The page already has a hover read-out: a line of text under the chart that a small same-origin script fills in from `/v1/history` (`src/gli/chart.py`, element `hover`). In the screenshot of 2026-12-12 no visible cursor or vertical line was drawn, and I did not see the hover text in use. Verify it in a browser first; the card may be a visual crosshair on top of the existing read-out.
- Text is written with `textContent` only, never HTML (keep).

## Constraints
- Page script and CSS only; do not change `svg.py` (stored charts are verified against it).
- Touch support, keyboard access and `aria-live` for the read-out.

## Scope Estimate

**Unknown**: run `/gsd-capture --seed --enrich SEED-261212-cursor` to estimate effort.
