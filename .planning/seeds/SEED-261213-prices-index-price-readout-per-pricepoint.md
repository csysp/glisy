---
id: SEED-261213-prices
status: dormant
planted: 2026-12-13
planted_during: Phase 5 G4 host work (owner request)
trigger_when: when planning chart page work after the overlay and cursor work
scope: unknown
---

# SEED-261213-prices: List the price of each overlay index at each price point

## Why This Matters

Owner request (2026-12-13): list prices for each index at each price point, so a reader can see the actual price level behind the rebased overlay line (the line is rebased to 100 and has its own right-hand scale, so the real level is not visible today).

## Facts to design around
- The overlay series are price levels: S&P 500 and Nasdaq composite daily closes from FRED reduced to month-end, and the EURO STOXX 50 monthly average from the ECB. Stored in the separate context store (`src/gli/context/`), raw bytes kept; the page draws them rebased to 100.
- "Each price point" is one value per month shown (the overlay is monthly). Daily closes exist in the store but the page uses month-end values. Decide whether the list is monthly only or also offers the daily closes.
- The EURO STOXX 50 value is a monthly average, not a month-end close. The list must label it so, and must not be set beside month-end closes as if they were the same kind of number.
- The page server-renders the overlay per span with no data fetch from the script (slice 2 design). A price list is either server-rendered text in the page (a table per series and span, which grows the page) or shown by the cursor read-out for the month under the pointer (see the cursor seed). Decide the size and the form.
- Licence: showing raw S&P 500 levels is closer to "reproduction" than a rebased line. FRED's S&P page says reproduction in any form is prohibited. The owner accepted private non-commercial use on 2026-12-12 (K175), but a visible price table is a stronger use than a rebased line and the reading in K175 should be checked and, if needed, extended by a new DECISIONS row. Also keep the table out of any stored artifact (stored SVG, the REST and MCP responses, exports).
- Page rules stay: one nonce script and style, no external hosts, text via `textContent`, fixed strings plus validated numbers. `src/gli/svg.py` stays untouched so `gli verify` keeps passing, and the page with no context stays byte-identical.
- Not a forecast, not trading advice; descriptive only (D12 standing line).

## Open questions
- Hover read-out per month (cursor), a table below the chart, or a downloadable list (a new surface, a contract change)?
- Month-end close or monthly average, and daily closes too?
- Price decimals and currency or unit: index points for all three, with no currency symbol.
- Does the list follow the selected span and the shifted window (see the shiftable-timeframe seed)?

## Scope Estimate

**Unknown**: run `/gsd-capture --seed --enrich SEED-261213-prices` to estimate effort.
