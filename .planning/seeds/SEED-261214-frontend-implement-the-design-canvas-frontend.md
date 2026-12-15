---
id: SEED-261214-frontend
status: dormant
planted: 2026-12-14
planted_during: owner approval of the frontend design canvas (quick task 261214-sev, slice 1)
trigger_when: when planning slice 2 or a later slice of the frontend, or any change to the look of the served page at GET /
scope: large
---

# SEED-261214-frontend: Implement the design canvas as the served page

## Why This Matters

On 2026-12-14 the owner approved building the frontend from the design canvas (a light-theme page: a header with the title, the formula line and a service-health dot; a hero card with the latest official print at 72px with its band chip and one line of meaning; an Early readings card (flash and nowcast, each with a Degraded chip); a History card (span switcher, Compare-with chips, the chart with band stripes, the shift controls, legend and caption); three pillar cards (weights 40, 35 and 25 percent, a centred bar, one line of text); a footer with two disclaimer lines). The dark theme in the canvas stays a dormant card (see the last section). The page at `GET /` is one self-contained document built by `src/gli/chart.py` and cached by `src/gli/pagecache.py`; it must stay small, safe and byte-stable where `gli verify` and the pins need it, so the work is cut into slices that each fit one quick task.

## What the page provided before slice 1 and what the canvas needs (read from the code at 074b204)

- **Already on the page:** the latest official point (value, month, band, kind, back-test or live) as one plain line; the chart section (span switcher, one inline svg per span, marker overlay, context layers, shift controls, lazy windows); a hover line; an empty month list; a freshness table; the last run; the standing line. All of it from the operations `history`, `status` and `methodology`.
- **Not on the page, and where it already lives:** the early readings (flash, nowcast) and the three pillar scores and weights are in the existing operation `latest` (`PrintView`, `PillarView`: `z`, `weight`, `degraded`); the service-health dot comes from `status.deadman` (`DeadmanView`: `last_success_at`, `overdue`); the band names, `clip` (3.0) and `window_months` (120) come from `methodology`. No new route and no new operation was needed: slice 1 reads `latest` through `pagecache.py` and passes three more arguments to `page_html` (K203).
- **Hard rules that every slice keeps:** `src/gli/svg.py` is untouched (`gli verify` re-renders stored charts byte for byte and the Max chart on the page equals `svg.render_svg`), so page features live in `chart.py` only; exactly one nonce script and one nonce style; no inline handler, no `src=` or `style=` attribute (the canvas inline styles become classes), no `//`, no external host and no web font (system font stack); dynamic text through `textContent` in the script and `html.escape` in Python; `Cache-Control: no-store`; CSP `frame-ancestors 'none'`; the render cache must still cover the whole page (the status clock appears exactly once on the page); the lazy window route and its pinned script stay; the two trademarked dollar-index names never appear (D8); the wording is a conditions gauge, never a forecast.
- **Budgets (measured at slice 1, nothing raised):** page of 154 months with five series 35,948 bytes and 10,142 gzipped (ceilings 38,000 and 10,500); without series 34,622 and 9,847 (ceilings 36,000 and 10,000, so only about 150 bytes of gzip headroom); 310 months with five series 42,859 and 12,244 (ceilings 46,000 and 13,000); growth per month unchanged. Slice 2 cannot add more than a few hundred bytes of CSS without an owner decision on the budget constants.
- **Contrast and size already checked in slice 1 (by calculation, not by eye):** every text colour of the shell is at least 4.5 to 1 on its background and the bars, dots and focus ring at least 3 to 1 (pinned by a test that reads the colours from the style). One design colour had to change: the canvas bar green #1F9D6B reads 2.97 to 1 on its track, so the page uses #1B8F62 (3.52 to 1); every other canvas colour of slice 1 passes as drawn.

## Slices (ordered, each one quick task; only slice 1 is planned in detail)

1. **Slice 1, quick 261214-sev (planned):** page shell, header with the health line, hero card, Early readings card, three pillar cards, footer; the existing chart section sits unchanged inside a History card (the canvas heading "History"); Months list, hover line and freshness table kept as plain cards. New style, new markup, `latest` read by the cache.
2. **Slice 2, quick 261215-p2u (done, K206 to K209):** the History card: restyle the span switcher as a segmented control, the Compare-with chips (the context overlay buttons, `CONTEXT_STYLE` and the context script), the shift controls (earlier and later buttons, the range, the window label, the Latest-year button), the legend and the caption; the chart filling the card width (the svg carries `width="720" height="300"` and `max-width:100%`, so a CSS `width:100%` on the chart svg scales it); the band stripe colours of the canvas over the stored fills by CSS (a CSS rule beats the presentation attribute, so `svg.py` and `BAND_FILLS` stay untouched; the canvas stripes are Crunch #FDE8E6, Tightening #FFF5E3, Neutral #F3F4F9, Expanding #E4F4EC, Abundant #DDF3EC; the plan uses #EEF8F2 for Expanding, the colour the canvas History chart draws, because #E4F4EC is the hero chip mock); every control at least 44px on touch (`@media (pointer:coarse)` or `hover:none`; the canvas uses 36px); focus-visible on every control; real buttons. This slice touches the pinned styles and scripts of the context, shift and lazy tests, so it needs its own disposition table and an owner decision on the budgets. The owner's instruction of 2026-12-15 (`plan frontend slice and follow the plan`) settles the budget in the plan: fit the existing ceilings if the measured restyle allows it, otherwise raise them by the smallest round amount that leaves 3 percent of headroom and record it as an open owner row; the plan measured that the restyle does not fit (quick 261215-p2u, K207). The plan also brings back the Earlier and Later buttons (K190 had not kept them; the canvas has them), which changes the lazy script by two click handlers.
3. **Slice 3, the rest of the page:** decide the place of the Months list, the hover line and the freshness table (the canvas has no card for them; a collapsed details area below the pillars is the likely answer), the logo icon (slice 1 uses the text "GLI" so that the page keeps exactly two inline svgs), spacing and type polish after the owner has looked in a browser, and whether the relative age of the last run ("checked a minute ago" in the canvas) can be shown without breaking the single status clock and the 15-minute page cache.
4. **Not scheduled:** the dark theme (see below).

## Open questions

- Is the hero marker line ("Latest official print, month, kind") plus the Back-test and Degraded tags acceptable where the canvas shows only the month? (Slice 1 keeps them so that no information the old line carried is lost.)
- Is the Neutral chip grey (the stripe palette of the canvas) acceptable? The canvas hero mock shows a green chip for a Tightening reading, which contradicts its own stripe palette; slice 1 follows the palette by band position.
- Is the wording "close to its ten year middle" (score of 0.3 or less in size) a good line for a pillar near zero? The threshold is a page constant (`PILLAR_NEAR_TENTHS = 3`).
- Should an early reading of the hero month (a flash or nowcast already replaced by the preliminary or final print) stay hidden (slice 1) or be shown as superseded?
- How should the page look on a phone with 44px targets and the 72px value (slice 2 and the owner's eyes)?
- Does the owner want the dark theme at all (it doubles the colour pairs to check and the style bytes)?

## Dark theme (dormant)

The canvas has a dark variant (the older dormant card SEED-261212-dark, "Dark mode for the chart page", is the same wish). It is not planned: it would need a second set of every colour pair checked for contrast, a `prefers-color-scheme` rule or a switch, and style bytes that the budgets do not have. Revisit only after slice 2 and a budget decision.

## Scope Estimate

**Large** overall (three slices, each about the size of a quick task with many pinned tests moving). Slice 1 is planned as quick task 261214-sev.
