---
id: SEED-261214-smooth
status: dormant
planted: 2026-12-14
planted_during: Phase 5 G4 host work (owner request)
trigger_when: when planning the next change to the chart page scroll bar, its loading note or its window fetching
scope: unknown
---

# SEED-261214-smooth: Smooth the lazy window scroll bar

## Why This Matters

Owner report (2026-12-14, the real page in Chrome, after quick tasks jn0 render cache and jn1 lazy windows, K196 to K199): the page now loads in about 20 ms to first byte at 8.7 KB gzipped, but the scroll bar is laggy. Dragging it shows a "Loading the chart." note that appears and disappears quickly, which makes the page hard to read. The browser was not available to the planner, so nothing below was seen; it is read from the code.

## Facts to design around
- **The note toggles on every position change and moves the page.** In `src/gli/chart.py` (`_SCRIPT_LAZY`, `render()`) the status paragraph `#window-status` is written `hidden` in the markup and `status.hidden` is set from `needed(state) === null` on every render, so the browser applies `display: none` (the `hidden` attribute) and the paragraph leaves and enters the layout. The paragraph sits between the overlay buttons and the chart, so every toggle moves the chart by one line. Confirmed from the code.
- **The note is shown at once.** There is no delay: a position that is not in the cache sets the text in the same call, and the reply clears it. With the owner's 20 ms page time plus about 10 ms in the route (9 to 15 ms in process, measured earlier by the orchestrator) a window plausibly arrives in a few tens of ms, so the note would show for about that long and hide again. Inferred, not observed.
- **A second layout toggle is in the drag path.** `g.note.hidden = p === last` shows the shifted-window note (a paragraph under the range) the moment the thumb leaves the latest position, which moves the chart down one or two lines at the start of every drag. Confirmed from the code.
- **Under a fast drag the chart does not change.** The cache holds 12 windows and only the two neighbours of the window in view are fetched, and only after the wanted reply. One wanted request is in flight and the last position is queued. `render()` shows only the exact current position, so a reply for a position the thumb has already left is stored and not shown, and with a thumb that moves faster than one round trip the previous chart stays until the thumb stops. Confirmed from the code; the rule that the previous chart stays while loading is kept.
- **Per-window numbers measured in planning (scratch, nothing in the repo):** at 154 months a one-year window is 5,763 bytes (1,219 gzipped), 48 elements and 24 text nodes; with a layer 7,078 bytes (1,609 gzipped), 57 and 27; a five-year window 8,477 bytes (1,739 gzipped), 64 and 32; 10y 8,275 bytes (2,120 gzipped), 55 and 22. `window_for` plus `window_xml` take about 1.2 to 1.8 ms in process; the rest of the 9 to 15 ms of the route is the operation reads, the data version, the gzip and the framework (not split). Holding every window of the world as DOM would be 154 windows and 11,304 nodes at 154 months (19,752 with every layer) and 323 windows and 23,793 nodes at 310 months (38,685 with every layer).
- **The 304 helps bytes, not the first drag.** `Cache-Control: private, no-cache` makes the browser revalidate, and a 304 skips the render and the gzip, but the route reads `history`, `methodology` and the context file before it compares the tag, so a 304 still pays most of the route's time. The in-script cache is what saves requests within a page's life.
- **Page rules stay:** one nonce script and style, no inline handlers, no `src=` or `style=`, no `//`, no external hosts, text via `textContent`, DOMParser as xml, allow-lists, `importNode`, `frame-ancestors 'none'`, the hash grammar. `src/gli/svg.py` stays untouched so `gli verify` passes.
- **Not decided by this card:** a bulk window route (several windows in one reply), reordering the route so the ETag is answered before the reads, a server-side window cache, `max-age` instead of `no-cache`, prefetching the latest window of the other spans on load. Each is an `api.py` or `pagecache.py` change and needs its own decision.

## Open questions
- Does a real browser show the note for slow loads only, and is a blank reserved line between the overlay buttons and the chart acceptable? Needs the owner's eyes.
- Is prefetch of up to 16 windows each side of the thumb (33 requests, about 40 KB gzipped, about 0.3 to 0.5 s of route time) acceptable on the host, and does Tailscale Serve keep up with three requests in flight?
- Does a touch drag on a phone feel smooth, and does the blank line under the range at the latest position look wrong?
- If the drag is still laggy: which of the levers in the last fact is worth an `api.py` change?

## Scope Estimate

**Unknown**: run `/gsd-capture --seed --enrich SEED-261214-smooth` to estimate effort. Planned as quick task 261214-pgu.
