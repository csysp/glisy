---
id: SEED-261214-loadtime
status: dormant
planted: 2026-12-14
planted_during: Phase 5 G4 host work (owner request)
trigger_when: when planning the next change to the chart page weight or its data route
scope: unknown
---

# SEED-261214-loadtime: Optimize the chart page load times

## Why This Matters

Owner report (2026-12-14): after deploying gzip (K195) the page still loads slowly on the host. The page is one HTML document of about 1.9 MB uncompressed with five context series (about 63 KB gzipped in the in-process test client; not measured through Tailscale Serve or a browser). Growth is about 14 KB per added month of history, so it gets slower every month.

## Facts to design around
- **Owner measurement (2026-12-14, curl from the owner's device, gzip requested, tailnet URL):** `ttfb=1.10s total=2.05s size=108188B`. So gzip does reach the client through Tailscale Serve (108 KB, not 1.9 MB). About 1.1 s passes before the first byte (server build plus connection setup; not separated) and about 0.95 s more to move 108 KB. Browser parse and layout time is still unmeasured. Baseline for the connection itself (`/healthz` timing) not yet taken.
- **Cause not yet fully measured.** Candidates, in the order to rule out: (1) the browser parsing and laying out a 1.9 MB document that holds every pre-rendered SVG window (hundreds of `<svg>` nodes, mostly `hidden`); (2) gzip not reaching the browser through Tailscale Serve (check `Content-Encoding` on the tailnet URL, not on 127.0.0.1); (3) the 15-minute reload re-fetching everything; (4) the first-paint wait while the server builds the page (every window rendered per request through `svg.render_svg`, plus the context reads); (5) network on the tailnet path. Measure first: server time to first byte, transfer size seen by the browser, parse and layout time. None of these has been measured.
- **The weight comes from design K183 to K185 and K190 to K192:** every window is server-rendered so its geometry equals the stored renderer by construction (a client-drawn window was rejected because JavaScript `toFixed` and Python round 0.125 differently). The price is that all windows ship in one page.
- **Levers, cheapest first:** render only the visible window plus its neighbours and fetch the rest lazily from a data route (new route, so an `api.py` change, a CSP check and a new pin); cache the rendered page server-side per data version, since the content only changes when a new print or context row arrives (nonce per response must stay, so cache the body without the nonce or re-stamp it); make the 5y step coarser or drop 5y offsets; lazy per-series context layers (only the selected series ships); drop the 15-minute full reload in favour of a version check; `Cache-Control: no-store` stays unless a decision row changes it.
- **Page rules stay:** one nonce script and style, no inline handlers, no `src=` or `style=`, no `//`, no external hosts, text via `textContent`, `frame-ancestors 'none'`. `src/gli/svg.py` stays untouched so `gli verify` passes; the Max chart stays byte-identical to the stored renderer.
- **Byte budgets** (2,000,000 with context, 1,000,000 without) and the gzip ceiling (80,000) are test guards; any new design needs new decision rows.

## Open questions
- Where does the time go (server, transfer, browser)? Needs a browser or `curl -w` timing from the owner's device against the tailnet URL.
- Is lazy fetch of windows acceptable given the single-document design and CSP?
- Does the owner want the frontend built from the design canvas first, and have the page built as a thin shell over `/v1` JSON (see the frontend note in the answer of 2026-12-14)?

## Scope Estimate

**Unknown**: run `/gsd-capture --seed --enrich SEED-261214-loadtime` to estimate effort.
