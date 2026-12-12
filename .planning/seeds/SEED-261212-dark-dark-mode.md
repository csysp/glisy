---
id: SEED-261212-dark
status: dormant
planted: 2026-12-12
planted_during: Phase 5 G4 host work (owner dev notes)
trigger_when: when planning chart page work after G4
scope: unknown
---

# SEED-261212-dark: Dark mode for the chart page

## Why This Matters

Dev note (owner, 2026-12-12): need dark mode.

## Approach to test
- CSS custom properties with `prefers-color-scheme: dark` and an optional toggle in the page, in the page style block (nonce style; the policy allows no external CSS or fonts).
- The band colours must keep contrast against both backgrounds, and the five band names must stay readable.

## Constraint
- The standalone SVG route (`/v1/prints/{print_id}/chart.svg`) and the SVG stored with live prints use fixed presentation attributes and are verified by digest. Do not theme them without a versioned renderer; keep dark mode in the page only, or draw the chart from CSS variables in a separate page-only renderer.

## Scope Estimate

**Unknown**: run `/gsd-capture --seed --enrich SEED-261212-dark` to estimate effort.
