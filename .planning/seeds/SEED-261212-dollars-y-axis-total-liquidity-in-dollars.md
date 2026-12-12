---
id: SEED-261212-dollars
status: dormant
planted: 2026-12-12
planted_during: Phase 5 G4 host work (owner request)
trigger_when: when planning chart page or history work after G4
scope: unknown
---

# SEED-261212-dollars: Y axis that shows total liquidity in dollars, not only the 0 to 100 score, for any chosen month or year

## Why This Matters

Owner request (2026-12-12): update the Y axis to show not only the percentage but the total liquidity in dollars on any chosen month or year.

## Facts to design around
- The headline is 100 times the normal CDF of a composite z score, so it is a position on a 0 to 100 scale relative to the last ten years. It is not a percentage of anything in dollars, and the formula (GLI v1.0) never adds levels together. It uses growth rates of each pillar's series, so no dollar total exists in the index or the stored prints today.
- A dollar total is a new derived quantity, not a view of an existing one. It needs a stated definition: which series count (central bank balance sheets, broad money), which currencies, which FX rates to convert them, and which month's rate (the print's month or a fixed base).
- The inputs are already stored per vintage: the central bank and broad money levels are in their own currencies (US dollars, euros, yen, yuan), and the FX data feeds the synthetic dollar index. A conversion needs FX rates stored with their own vintages, or a documented approximation.
- Any dollar total must be labelled as context, not as the index. It is descriptive and never a forecast (D12 standing line). Mixing it into the headline or the inputs hash would be a methodology change (new version, full recompute, overlap period). Keep it separate, like the planned index overlay context series.
- Page-only work stays in `src/gli/chart.py` (second axis, tick labels, a hover read-out). `src/gli/svg.py` stays untouched so `gli verify` keeps passing. A dollar series needs a new read operation or an extended history response, which is a contract change (REST, MCP and CLI schema parity, a DECISIONS row).
- Chosen month or year: the read-out should follow the cursor or the selected window (see the cursor, shiftable timeframe and overlay seeds).

## Open questions
- What counts as total liquidity: the sum of the central bank and broad money pillars converted to dollars, or something else?
- Which FX source and which rate convention (month-end, month average, constant base)?
- A second right-hand axis in trillions of dollars, a hover read-out only, or a switchable axis (score or dollars)?
- Is this a stop-and-ask item as a new published number? A dollar total that the formula does not define is closer to a second index than a display option.

## Scope Estimate

**Unknown**: run `/gsd-capture --seed --enrich SEED-261212-dollars` to estimate effort.
