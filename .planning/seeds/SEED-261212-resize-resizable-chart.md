---
id: SEED-261212-resize
status: dormant
planted: 2026-12-12
planted_during: Phase 5 G4 host work (owner dev notes)
trigger_when: when planning chart page work after G4
scope: unknown
---

# SEED-261212-resize: Resizable chart window

## Why This Matters

Dev note (owner, 2026-12-12): need a resizable graph window.

## Facts
- The SVG has a fixed 720 x 300 viewBox, so it scales to the container width in the browser but keeps its aspect ratio. "Resizable" may mean responsive layout, a drag handle, or a larger view for a dashboard. Clarify which.
- If the page is ever shown inside another page (the OpenClaw dashboard), it currently sends `frame-ancestors 'none'`, so it cannot be embedded. Allowing the OpenClaw origin is a security-header change that needs a decision and tests.

## Constraints
- Page CSS and script only; `svg.py` unchanged (see the timespans card).

## Scope Estimate

**Unknown**: run `/gsd-capture --seed --enrich SEED-261212-resize` to estimate effort.
