---
id: SEED-261212-gradation
status: dormant
planted: 2026-12-12
planted_during: Phase 5 G4 host work (owner request)
trigger_when: when planning chart page or history work after G4
scope: unknown
---

# SEED-261212-gradation: Finer gradation of the chart's movement (how much is it moving per N time)

## Why This Matters

Owner request (2026-12-12): a finer gradation of the chart's movements, showing how much the index is actually moving per N time (for example points per month, per quarter, per year), so a reader can tell a fast move from a drift.

## Facts to design around
- Official prints are monthly. "Per N time" is therefore a change over N months (1, 3, 6, 12) of the headline, computed from stored prints; it needs no new data.
- The index is a conditions gauge on a 0 to 100 scale. A rate of change is descriptive only. It must never be read as a forecast (D12 standing line).
- The flash and nowcast live prints are degraded and preliminary. A rate that uses them must say so.
- A finer visual scale (more ticks, y-axis labels, minor grid) is page-only work in `src/gli/chart.py`; `src/gli/svg.py` must stay untouched or `gli verify` fails on stored charts.
- A rate of change shown by the REST or MCP surface is a contract change (schema parity, DECISIONS row).

## Open questions
- Which N values: 1, 3, 6, 12 months?
- A numeric read-out beside the chart, a second small panel (change per N), or a colour or slope encoding on the line?
- Whether the rate is in index points or in the underlying z score units.

## Scope Estimate

**Unknown**: run `/gsd-capture --seed --enrich SEED-261212-gradation` to estimate effort.
