---
phase: quick-261214-sev
plan: 01
type: execute
wave: 1
depends_on: []
files_modified:
  - src/gli/chart.py
  - src/gli/pagecache.py
  - tests/service/svc_lazy.py
  - tests/service/test_svc_chart_shell.py
  - tests/service/test_svc_chart_cache.py
  - tests/service/test_svc_chart_gzip.py
  - tests/service/test_svc_chart_page.py
  - tests/service/test_svc_chart_context.py
  - tests/service/test_svc_chart_shift.py
  - docs/DECISIONS.md
autonomous: true
requirements: [RA-3]

estimate:
  tokens: 260000
  raw_tokens: 260000
  tasks: 3
  confidence: low   # estimate-calibration returned factor 1, applied false, sample_count 0, confidence low (run in this planning session)

must_haves:
  truths:
    - "The page at GET / is the shell of the design canvas, light theme: a header (the title Global Liquidity Index, the line `Formula GLI v1.0 · monthly · private service`, a service-health dot and line from the dead-man state), a hero card (the latest official print, the 72px value, the band chip, the Back-test and Degraded tags that apply, one line of meaning), an Early readings card, a History card around the unchanged chart section, three pillar cards and a footer with the design's two disclaimer lines"
    - "No new route and no operation change: the page reads one more existing operation (`latest`) through src/gli/pagecache.py and gets three more arguments (`latest`, `clip`, `window_months`); api.py, svg.py, readops.py, operations.py, models.py, the plain, context, shift and lazy scripts and the three small page styles are unchanged (sha256 pinned), and the Max chart is still svg.render_svg output"
    - "The early readings are the flash and the nowcast that are newer than the hero's month (one Degraded tag per degraded print, none for a print that is not); the pillar cards are those of the print the hero shows (found by print id), with the weight as a whole percentage, the signed score, a bar whose half length is |z| over the methodology clip in 25 steps of 2 percent drawn by width classes, and one plain line whose years come from the methodology window"
    - "The page keeps every rule: exactly one nonce style and one nonce script, no inline handler, no src or style attribute (the canvas inline styles are classes), no `//`, no external host or font (system font stack), all dynamic text escaped, the status clock appears exactly once so the render cache still covers the whole page, the page stays inside every unchanged size budget, no trademarked dollar-index name (D8), and the wording is a conditions gauge, never a forecast"
    - "Every colour pair of the shell is checked by a test that reads the colours from the style: text at least 4.5 to 1, bars, dots and the focus ring at least 3 to 1; every class the page uses outside the charts has a rule; the grids wrap and no fixed width is over 320 px"
    - "Seventeen existing test functions fail by design and are repaired with their claims kept (table in the interfaces, three renamed, none removed), three helpers that build the expected page gain the three new arguments, 29 new shell test functions (69 items), two new cache test functions and one new cache case pass, and each of the 38 mutation rows makes its named test fail"
    - "docs/DECISIONS.md ends with the heading `## 2026-12-14 — Frontend slice 1` and rows K203 (decision and change), K204 (record of what was run and printed) and K205 (open for the owner), after K202"
  artifacts:
    - path: src/gli/chart.py
      provides: "the shell: PAGE_HEADING, the header, hero, early readings, pillar and footer helpers and constants, BAR_STEPS and the new STYLE, the History card, page_html with latest, clip and window_months"
      contains: "def _pillar_card"
    - path: src/gli/pagecache.py
      provides: "the read of the latest operation and the three new arguments of page_html"
      contains: "_try_call(ops, \"latest\")"
    - path: tests/service/test_svc_chart_shell.py
      provides: "the shell tests: the tracer on the stored world and 28 more test functions (29 in all, 69 items)"
      contains: "def test_the_served_page_is_the_shell_of_the_design_filled_from_the_stored_world"
    - path: docs/DECISIONS.md
      provides: "K203 to K205 under the new dated heading"
      contains: "| K203 |"
  key_links:
    - from: src/gli/pagecache.py
      to: src/gli/chart.py
      via: "page_html(latest=..., clip=..., window_months=...) with the LatestView and the methodology's clip and window_months"
    - from: tests/service/test_svc_chart_shell.py
      to: src/gli/chart.py
      via: "the served page of the stored world and page_html with stand-in objects; the colours and classes are read from chart.STYLE"
    - from: tests/service/test_svc_chart_context.py
      to: src/gli/chart.py
      via: "PAGE_HASHES and STYLE_HASH restate the new page bytes; the head wrapper pins are unchanged and prove the chart section is untouched"
    - from: docs/DECISIONS.md
      to: .planning/seeds/SEED-261214-frontend-implement-the-design-canvas-frontend.md
      via: "K203 to K205 cite this plan and the seed card, which lists the later slices"
---

<objective>
Slice 1 of the frontend: serve the page at GET / in the look of the design canvas (light theme): the page shell, the header with the service-health line, the hero card, the Early readings card, the three pillar cards and the two-line footer, with the existing chart section kept working, unchanged, inside a History card. Source: the owner's approval of 2026-12-14 to implement the frontend from the design canvas (dark mode stays a dormant card). Slices 2 and 3 (the History card restyle, the rest of the page) are listed in the seed card `.planning/seeds/SEED-261214-frontend-implement-the-design-canvas-frontend.md` and are not planned here.

Purpose: a reader opening the page sees at once where liquidity growth stands (the latest official print, its band and its one line of meaning), whether a flash or nowcast is open, what each of the three pillars is doing, and whether the service is alive, in a layout that works on a phone, with the chart below as before. The index stays a conditions gauge: the page never forecasts. `src/gli/svg.py` is untouched, so `gli verify` still re-renders every stored chart byte for byte and the Max chart on the page is still `svg.render_svg` output.

Output: `src/gli/chart.py` (the new style and the shell), `src/gli/pagecache.py` (one more operation read and three more arguments), `tests/service/test_svc_chart_shell.py` (new), edits of `tests/service/svc_lazy.py` and of five chart test files (three helpers and sixteen test edits, the pins moved), and K203 to K205 at the end of `docs/DECISIONS.md` under a new dated heading. The seed card was written by the planner and is committed with the K rows.

Owner requirements (O1 to O12), each covered below and in the source audit:
- O1 work out from the code what the served page already provides and which design parts need data that is not yet on it (section R). O2 slice the frontend into ordered quick-sized slices and plan only slice 1 in detail; the later slices are in the seed card. O3 slice 1 is one coherent, testable plan: header (title, formula line, health dot), hero (latest official print, 72px value, band chip, one line of meaning), Early readings (flash and nowcast, each with a Degraded chip), three pillar cards (weights 40, 35 and 25, a centred bar, one line), the footer with the two disclaimer lines, the chart section kept working inside the shell. O4 reuse the existing operations, no new route unless unavoidable, any backend change recorded in K numbers (none was unavoidable: P1). O5 the page rules stay: svg.py untouched, page features in chart.py, one nonce script and one nonce style, no inline handler, no src or style attribute, no `//`, no external host or font, text through escaping or `textContent`, `Cache-Control: no-store`, CSP `frame-ancestors 'none'`. O6 D8: never the two trademarked dollar-index names; the wording is a conditions gauge, never a forecast or an asserted score; the design's disclaimer text is kept. O7 band names come from the methodology and no methodology-owned number is hardcoded without a pin: the band thresholds are not used by the shell at all, the clip and the window come from the methodology, the pillar ids x1 to x3 are the methodology's. O8 the page works at phone width, contrast is at least 4.5 to 1, focus-visible, real buttons (slice 1 adds no control, so the 44px touch targets belong to slice 2). O9 the page stays small (the gzip and plain budget tests), the render cache still covers the whole page, the lazy window route is not broken. O10 a full disposition table of the tests that change, claim-preserving rewrites, and mutation rows for the new behaviour (sections T and M). O11 the house format: handshake of file shas at HEAD, derived pins, executor stop rules, three tasks with the tracer first, K numbers from K203 under a new heading, gate commands with baselines, owner browser checks. O12 every command was run at HEAD or on the drafted tree in a scratch copy before it was written down; executors do not run the full suite.

Planner resolutions (read before Task 1; each is recorded in K203 as a decision, without these labels):
- P1, the data: no new route and no operation change. `GET /` already read `history`, `status` and `methodology`; `src/gli/pagecache.py` now reads the existing operation `latest` too (the early readings and the pillars are in its prints: `degraded`, `display`, `pillars` with `z` and `weight`) and passes `latest`, `clip` and `window_months` (the methodology's) to `page_html`. A failed `latest` is handled like a failed history, status or methodology: the page is built for that request alone, not cached, and its two parts say they are not available. The key (`data_version`) is unchanged because `latest` reads only what the existing key covers (the existing test that the build reads only tables the key covers passes with the new read). `api.py`, `svg.py`, `readops.py`, `operations.py`, `models.py` are untouched.
- P2, the hero: the newest official point of `history` (no operation needed). The canvas eyebrow reads `Latest official print · 2026-10`; the page keeps what the old line carried so that no fact is lost: `Latest official print · {month} · {kind}`, a Back-test tag for a back-test point and a Degraded tag for a degraded point (a deviation from the canvas, listed in K203 and K205). The value is the print's own `display` string; the band chip carries the band name from the history point.
- P3, the band chip tone: by the band's place in the methodology's list of names, never by its name and never by a number: the lowest, second, fourth and highest are tinted (the stripe palette of the canvas: red, amber, green, deep green), the middle band is the neutral grey chip. The canvas hero mock shows a green chip for a Tightening reading, which contradicts its own stripe palette; the palette wins (K205).
- P4, the meaning line: `Where liquidity growth stands compared with the last ten years. It is a conditions gauge, not a forecast.` The years come from the methodology window (120 months is ten years; 60 is five; a window that is not a whole number of years says months; an unknown window says `its own history`).
- P5, the early readings: the newest flash and the newest nowcast of `latest`, in that order, each shown only if its month is later than the hero's month (a flash or nowcast of the hero's own month or an older one has been replaced by a later print and is not shown; this hides the stored world's flash 2026-10 beside the preliminary 2026-10), each with a Degraded tag exactly when the print is degraded; when none is newer the card says `No early reading is open.`; when `latest` is not available it says `Early readings not available.` With no official point at all every flash and nowcast is shown.
- P6, the health line: from `status.deadman` (an operation the page already reads): `Service healthy · last successful run YYYY-MM-DD` with a green dot, `Service overdue · last successful run YYYY-MM-DD` with an amber dot, `No successful run yet`, or `Service state not available` with a grey dot. The canvas shows a relative age ("checked a minute ago"); it is not built because the cached page can be up to 15 minutes old and the page must carry the status clock exactly once (the cache cuts the page at it); a date is true whatever the age of the page (K203, K205, the seed card).
- P7, the pillar cards: the print the hero shows is found in `latest.prints` by print id (a print without pillars, or none found, gives one note `Pillars not available.`); each card has the design's label for the methodology's pillar id (x1 Central bank liquidity, x2 Broad money, x3 Synthetic dollar index (inverted); an unknown id is shown escaped), the weight of the print as a whole percentage (40, 35, 25 in the stored world), the signed score with one decimal and a true minus, a bar whose half length is the score's size over the methodology clip (3.0), capped at the clip, in 25 steps of 2 percent (classes w1 to w25, so no style attribute), and one line: `Pillar score +0.8, above its ten year middle`, `below` for a negative one, `close to` when the shown score is 0.3 or less in size (`PILLAR_NEAR_TENTHS`, an owner question in K205), and for the dollar pillar `a weaker dollar than usual` or `a stronger dollar than usual` because the pillar is inverted. A missing score gives `Pillar score not available` and no bar.
- P8, the structure and names: `<title>` and `<h1>` read `Global Liquidity Index` (the title was `GLI v1.0`); the canvas heading `History` replaces `Official history`; the logo is the text GLI in a rounded square (no inline svg, so the page still holds exactly two svgs and the existing counts of `</svg>` stand); the Months list, the hover line and the freshness table are kept as plain cards because the canvas has no place for them (slice 3 decides); the chart section is inserted unchanged: the History card holds the chart block and then the hover line, in the order that the lazy-page tests (`OLD_REGION`) need, and the chart renders at its natural size inside the card (filling the card is slice 2).
- P9, the style: one new `STYLE` (system font stack, no web font, the canvas colours, grids that wrap by `minmax(min(var(--m),100%),1fr)` so a column never forces a page wider than a phone, a `scroll` wrapper for the freshness table, the canvas inline styles as classes, 25 width classes built from `BAR_STEPS`); the old chart rules (`#readout`, `#spans`, `div.span`, `svg.marks`) are kept at its end byte for byte; the old `.standing` box and the `body` max width are dropped; `CONTEXT_STYLE`, `SHIFT_STYLE`, `LAZY_STYLE` are untouched. Contrast was computed from the colours (ink 16.4 to 1, muted text 5.76 to 1 on the page and 6.17 on a card, the five chips 5.57 to 10.9 to 1, the bar red 3.42 and the bar green 3.52 on the track). The canvas bar green (#1F9D6B) reads 2.97 to 1 on its track, so the page uses #1B8F62 for the bar (K203). The focus ring is 2px #3B4BDB.
- P10, size: the first draft of the style broke the no-series gzip budget (10,008 against 10,000); it was cut (25 width classes at 2 percent, no media query, grouped selectors, a short font stack) and the drafted tree measures (budget test, scratch, Python 3.13): 154 months with five series 35,948 bytes plain and 10,142 gzipped (they were 32,049 and 8,795; ceilings 38,000 and 10,500), without series 34,622 and 9,847 (were 30,723 and 8,500; ceilings 36,000 and 10,000, so only 153 bytes of gzip headroom), 310 months 42,859 and 12,244 (ceilings 46,000 and 13,000), growth per added month 44.3 plain and 13.5 gzipped (ceilings 70 and 30, unchanged), the largest window reply 11,151 and 3,327 (unchanged). The budget constants are not moved: if the executor observes a size at or above a ceiling it stops and reports. Slice 2 cannot add much style without an owner decision on the budgets (seed card).
- P11, what stays byte for byte: the chart section (markup, ids, wrappers, overlays, controls, scripts), `CONTEXT_STYLE`, `SHIFT_STYLE`, `LAZY_STYLE`, the plain, context and lazy scripts, the page CSP and `no-store`, the window route, the nonce handling and `NONCE_MARK` and `NOW_MARK` of the cache. The pins of the head wrappers in the context and shift tests stay and prove it.
- P12, sequencing: Task 1 is the tracer (one test on the served page of the stored world, red at HEAD, green after all source edits) and applies the whole source change in one state, because `STYLE` is rewritten as a whole and the markup of the page changes at once; the tree is intentionally red for the 17 functions of the table until Task 3. Task 2 adds the other shell tests, the new cache tests and the mutation rows. Task 3 repairs the 17 functions, records K203 to K205 and runs the gate. No commit before the end of Task 3 step 4; two commits in all.
- P13, not built (not in this plan): the History card restyle, the compare chips, the shift controls, the 44px touch targets, the chart at full card width, the stripe colours of the canvas over the stored fills, the details area for Months and Freshness, the logo icon, the relative age of the last run, the dark theme, any budget change, any change to api.py, svg.py, the scripts or the CSP (all in the seed card as slices 2 and 3 or as open questions).

Unverified (say so in K204): everything about a real browser (how the page looks, the 72px value and the grids at phone width, the font that `system-ui` resolves to, touch, focus rings on screen, a screen reader), Tailscale Serve, Python 3.14 and the Alpine image, and the page against the real store (the stored world used by the tests is the shared combined world; the real store's pillar scores and prints were not read here).
</objective>

<execution_context>
@/home/user/glisy/.claude/gsd-core/workflows/execute-plan.md
@/home/user/glisy/.claude/gsd-core/templates/summary.md
</execution_context>

<context>
@.planning/STATE.md
@.claude/CLAUDE.md
@.planning/seeds/SEED-261214-frontend-implement-the-design-canvas-frontend.md
@src/gli/chart.py
@src/gli/pagecache.py
@tests/service/svc_lazy.py

<interfaces>
Everything in this block was drafted and run in a scratch copy of the repository at 074b204 (nothing in the repo): the edits reproduce the draft files byte for byte (a script applied them in order to a clean copy and compared the sha256 of every file, then ran the three tasks' commands), and the drafted shas below are what the executor's files must hash to when the handshake passes. The executor never takes a value from here as an observation: pins are derived by running the code (Task 3) and compared with the drafted values; a difference is a stop. The design canvas itself is not in the repository; every design fact the plan needs is written into it.

## S. HANDSHAKE (Task 1 step 1; any failure is a STOP, report it, change nothing)

- S1. `git rev-parse HEAD` prints 074b2041e337bbd3aa5edf9081bf914c354bd8b5 or a descendant, and `git status --short` shows only planning files (the seed card is untracked).
- S2. The sha256 of the files this plan reads or edits are the drafted HEAD values:
  - `src/gli/chart.py` b93792fd5a3706c37fd9515003696c86a4139388b216145fee48643514b7af95
  - `src/gli/api.py` 50b5347f35c33c048e02e0c56d9eabe2c5c85574e80517a98cc04e43409524c8
  - `src/gli/pagecache.py` e804ed428dd7b200f762bdaa808506656e0634316e65fefbeeee83cff18d8803
  - `src/gli/svg.py` 462f7fd94ec0d132e41c042bbdc2203f5beaef6d403ac33836965239d8a4e826
  - `src/gli/readops.py` 646de97a9771b6c0005e15ae88bbaaa97fb77d3b2f3b07d8d00596c630af3dbe
  - `src/gli/operations.py` 41deb171dafc13d93690885842bb60849ac877292879ac191ddf5f5506499f5e
  - `src/gli/models.py` 0953e8a886cbdc71cc9579de1692bf0d6ef38c6c229acc0f6aacd1685a2be594
  - `tests/service/svc_lazy.py` 6cebe86c61d280e3076b2dffc07069da96d535dbbef74bc9e6addf3d0ba06e8c
  - `tests/service/test_svc_chart_lazy.py` eee9afd75ad133d257c7de4d43280cea76327dca0097ae640f25243a3d3dcb5a
  - `tests/service/test_svc_chart_cache.py` 5858674be5c3995855e40d2091573c69a6008f95e0f5768ddda0b5317c8513e3
  - `tests/service/test_svc_chart_gzip.py` bbe2c12fc5b33ef6da623d04b10a4414ef36af841de70297df4a03e96fa9beef
  - `tests/service/test_svc_chart_page.py` 65a2719023a228029f9feca50b26caccbdaba1a64e2081d9293e2570bb1098fe
  - `tests/service/test_svc_chart_context.py` 434a817598f5dd7364aaab966e3bb70681091bac4e2a31b45f47d26a06d4c1af
  - `tests/service/test_svc_chart_shift.py` cc482475f9d52c53d72c2f5612d66557ec900b8ad73b89df2ac2ebcb0fb1122a
  - `tests/service/test_svc_chart_svg.py` e4bdacd80821719c05cada8223a86eb12bfdacb08b6f2e08cff5eed6d2b11bf0
  - `tests/service/test_svc_chart_store.py` af97b840d61aca019bc59081b842585675250345ea3a1f2419c66802c318fdd4
  - the same check as one command: `printf '%s  %s\n' b93792fd5a3706c37fd9515003696c86a4139388b216145fee48643514b7af95 src/gli/chart.py 50b5347f35c33c048e02e0c56d9eabe2c5c85574e80517a98cc04e43409524c8 src/gli/api.py e804ed428dd7b200f762bdaa808506656e0634316e65fefbeeee83cff18d8803 src/gli/pagecache.py 462f7fd94ec0d132e41c042bbdc2203f5beaef6d403ac33836965239d8a4e826 src/gli/svg.py 646de97a9771b6c0005e15ae88bbaaa97fb77d3b2f3b07d8d00596c630af3dbe src/gli/readops.py 41deb171dafc13d93690885842bb60849ac877292879ac191ddf5f5506499f5e src/gli/operations.py 0953e8a886cbdc71cc9579de1692bf0d6ef38c6c229acc0f6aacd1685a2be594 src/gli/models.py 6cebe86c61d280e3076b2dffc07069da96d535dbbef74bc9e6addf3d0ba06e8c tests/service/svc_lazy.py eee9afd75ad133d257c7de4d43280cea76327dca0097ae640f25243a3d3dcb5a tests/service/test_svc_chart_lazy.py 5858674be5c3995855e40d2091573c69a6008f95e0f5768ddda0b5317c8513e3 tests/service/test_svc_chart_cache.py bbe2c12fc5b33ef6da623d04b10a4414ef36af841de70297df4a03e96fa9beef tests/service/test_svc_chart_gzip.py 65a2719023a228029f9feca50b26caccbdaba1a64e2081d9293e2570bb1098fe tests/service/test_svc_chart_page.py 434a817598f5dd7364aaab966e3bb70681091bac4e2a31b45f47d26a06d4c1af tests/service/test_svc_chart_context.py cc482475f9d52c53d72c2f5612d66557ec900b8ad73b89df2ac2ebcb0fb1122a tests/service/test_svc_chart_shift.py e4bdacd80821719c05cada8223a86eb12bfdacb08b6f2e08cff5eed6d2b11bf0 tests/service/test_svc_chart_svg.py af97b840d61aca019bc59081b842585675250345ea3a1f2419c66802c318fdd4 tests/service/test_svc_chart_store.py | sha256sum -c - | grep -c ': OK$'` prints 16 [HEAD=16 EXPECT==16]; any other value is a STOP.
- S3. `docs/DECISIONS.md` has exactly one row starting `| K202 |`, no row starting `| K203 |` and no heading `## 2026-12-14 — Frontend slice 1`. If another task has already taken K203, stop and report; renumbering is the owner's call.
- S4. `node --version` prints a version (the baseline counts of the lazy file need node); `.venv/bin/python -I -c "from gli import chart"` imports.
- S5. Every OLD block of E1 to E8, P1 to P3 and of the test edits occurs exactly once in its file. The Edit tool enforces exactly-once: an Edit that reports no match or more than one match is a STOP. Never adapt an anchor to what is found.
- S6. The names the shell tests use exist: `make_app` and `make_ops` in `tests/service/svc_lazy.py`, `rest_client` in `tests/service/svc_surfaces.py`, `combined_world` and `world_copy` in `tests/service/svc_worlds.py`, the `repo_root` fixture of `tests/service/conftest.py`, `chart.page_html`, `disclaimer.STANDING_LINE`, `svg.EMPTY_TEXT`.
- S7. Baselines: run the commands of the Task 3 named gate that print counts once before any edit and keep the printed values in `${TMPDIR:-/tmp}/sev-baseline.txt`; they must equal the `[HEAD=...]` values written beside each command (they were measured in planning on the clean tree at 074b204).

## R. WHAT THE PAGE PROVIDES AND WHAT IT NEEDS (read from the code at HEAD; nothing was seen in a browser)

| Canvas part | The page at HEAD | Data and where it lives | Slice 1 |
|-------------|------------------|-------------------------|---------|
| header: title, formula line, health dot | `<h1>GLI v1.0 Global Liquidity Index</h1>`, no health | the title is a constant; the health is `status.deadman` (`last_success_at`, `overdue`) of the `status` operation the page already reads | new header |
| hero: latest official print, 72px value, band chip, meaning | one line `<p><strong>value</strong> · month · band · kind print · live or back-test</p>` | `history.points[-1]` (already read: `display`, `band`, `ref_period`, `kind`, `backtest`, `degraded`, `print_id`); the band names and `window_months` of `methodology` (already read) | new hero card |
| Early readings (flash, nowcast, Degraded chip) | not on the page | `latest.prints` (operation `latest`, not read by the page at HEAD): `kind`, `ref_period`, `display`, `degraded` | new card; `pagecache.py` reads `latest` |
| History card: span switcher, compare chips, chart with band stripes, shift controls, legend, caption | `<h2>Official history</h2>`, the chart section, the hover line, all in the old look | the chart section is built by `_chart_section` from `history`, the band edges and names and the context series | wrapped in a card titled History; the controls and the chart keep their old look (slice 2) |
| three pillar cards: weights 40, 35, 25, centred bar, one line | not on the page | `latest.prints[].pillars` (`id`, `z`, `weight`) of the print the hero shows, and `methodology.clip` and `window_months` | new cards |
| footer with two disclaimer lines | the standing line only, in a bordered box | the first line is page text (the canvas wording), the second is the standing line already passed in | footer |
| Months list, hover line, Freshness table | plain headings with a list, a line and a table | unchanged | plain cards (the freshness table in a scroll wrapper) |

Backend change: one source file besides `chart.py`, `src/gli/pagecache.py` (P1). The three operations the page already read and the new one are called once per build; a hit calls none (the cache test pins four calls for the first request and none after).

## D. DRAFTED NUMBERS AND SHAS

| File | HEAD (handshake) | After Task 1 | After Task 2 | After Task 3 |
|------|------------------|--------------|--------------|--------------|
| src/gli/chart.py | b93792fd5a3706c37fd9515003696c86a4139388b216145fee48643514b7af95 | dc8c79bcb438bf0736c5ac71cd9e112e46012e87097044b343edd819ccbbc4d0 | same | same |
| src/gli/pagecache.py | e804ed428dd7b200f762bdaa808506656e0634316e65fefbeeee83cff18d8803 | aefe585ac94aa2ab5b0adfadec216345a8c801d1f7c25bc0616b48558bbd3460 | same | same |
| tests/service/svc_lazy.py | 6cebe86c61d280e3076b2dffc07069da96d535dbbef74bc9e6addf3d0ba06e8c | 144276b1186e5b84b79ba1478e682e9b16f467e53d38b1028ad776c926b0c957 | same | same |
| tests/service/test_svc_chart_shell.py | absent | c2358bdc53d2312d6c7822299579864e56a94a9a5b342843e75cd290c14a19de | 8009a0164c17df74f781019652699e47f1026093365a6e4a1c043dea9c34ff0e | same |
| tests/service/test_svc_chart_cache.py | 5858674be5c3995855e40d2091573c69a6008f95e0f5768ddda0b5317c8513e3 | 392db2ce432cc82d9a619d60720e5f30ffb942f0e9edb08a16cbbff59bd0d9d0 | d6691628150fe1d8d91b6bc801b91fa74dd36aec49cacca0dcefa3a27a36b752 | 0edf8a53e5fa36ed3ba67e5a6871cb51c6f8e35a4e35691b25e36c3da8f469ea |
| tests/service/test_svc_chart_gzip.py | bbe2c12fc5b33ef6da623d04b10a4414ef36af841de70297df4a03e96fa9beef | 696d553d7e8b9f41c50660c90f3190b771260566e8b04e9d61a6af128b11b1bd | same | same |
| tests/service/test_svc_chart_page.py | 65a2719023a228029f9feca50b26caccbdaba1a64e2081d9293e2570bb1098fe | same | same | 59209f0eac4a5acb95051793ee74607032c0e17f12c2f45cd58fa6c28f0a80b7 |
| tests/service/test_svc_chart_context.py | 434a817598f5dd7364aaab966e3bb70681091bac4e2a31b45f47d26a06d4c1af | same | same | 18b10ae1ecaac25eaed1c71a8264e69dd83ade6db423d3f9052364b498e7b966 |
| tests/service/test_svc_chart_shift.py | cc482475f9d52c53d72c2f5612d66557ec900b8ad73b89df2ac2ebcb0fb1122a | same | same | af00f8bd6fbc2fe353e6b6ce05db1ff3bf45b1053fab3a7337c6bbd99aabbadd |
| src/gli/api.py, readops.py, operations.py, models.py, svg.py | 50b5347f..., 646de97a..., 41deb171..., 0953e8a8..., 462f7fd9... | same | same | same |

Drafted values the executor must reproduce when it derives them (Task 3): the pin values are in the edits of section X and Y; `STYLE` hashes to b11e3f3737163c48e6f1ea89154615f289fc5ec3b8aceeb291405ddf353d9ffc (it was 6c041664efff8c6c0abe5c82c9d31fee6a8d246b5b506b3769a2e8d5f129067a); unchanged and must stay: the plain script b15c70994d7fb8a7139475e94afba37cd8a7d294fccbd4ea2bad5874a1cc5f54, the context script 4bec74e04dcb67962e7f3fa7749988da5d5a3a225c4308a7ca15379590c733eb, the lazy script 3e92dc428b5fed1ba1f3f91a572b0e2607f1520c9e94664a703776a0007f9036, CONTEXT_STYLE 4daf71db91ba1dcbeb132c7ff73f9adf0dfda7cd198a7676695eab5b605d5e82, SHIFT_STYLE dfd10d7ee03caea1c71f1c69747516d4477e569313608f0e1b6d6ecd39b5fe62 and LAZY_STYLE d9c1f197ebe9520bf929d5183b060a3e3f1b4d8ce81454040013086aa18919e8.
## E. EDITS TO src/gli/chart.py (Task 1; Edit tool, exact text, applied in this order; the backslash-n sequences are two characters in the file)

Each block gives the OLD text, which must occur exactly once in `src/gli/chart.py` at HEAD (the tool refuses anything else), and the NEW text that replaces it. After all eight the file must hash to the drafted Task 1 value of section D. Do not run `ruff format` on any file (the repository is not format-clean at HEAD and a format run rewrites unrelated lines). Every fenced block is whole lines: the line break after its last line belongs to the text (OLD and NEW are read alike, so an Edit that drops it from both gives the same file), blank lines, indentation and every backslash are exact. The same holds for every block of the sections H, C, Q, X and Y.

**E1** (the module docstring names the operations and the parts of the page).
OLD, which must occur exactly once in src/gli/chart.py:

```text
``page_html`` turns the results of the ``history``, ``status`` and ``methodology`` operations into one
HTML5 document: the latest official point, the inline SVG charts of the official history, the freshness
table, the last run and the standing line. The page draws one chart per offered span (Max, 10y, 5y, 1y;
a span only when the history holds more months than the span) with the same ``svg.render_svg`` the
```

NEW, which replaces it:

```text
``page_html`` turns the results of the ``history``, ``status``, ``methodology`` and ``latest`` operations into
one HTML5 document: the header with the service-health line, the latest official print (the hero card), the early
readings newer than it, the inline SVG charts of the official history, the pillar cards of the hero print, the
freshness table, the last run and the footer with the standing line. The page draws one chart per offered span (Max, 10y, 5y, 1y;
a span only when the history holds more months than the span) with the same ``svg.render_svg`` the
```

**E2** (the new `STYLE`: its head. `BAR_STEPS` is defined above it; the canvas colours, the layout classes and the width-class rules come from this block and E3; the chart rules at its end stay byte for byte).
OLD, which must occur exactly once in src/gli/chart.py:

```text
STYLE = """\
body{font-family:sans-serif;margin:1.5rem auto;max-width:46rem;padding:0 1rem;color:#1f2933;background:#ffffff}
h1{font-size:1.4rem;margin:0 0 .5rem}
h2{font-size:1.05rem;margin:1.5rem 0 .4rem}
svg{max-width:100%;height:auto}
table{border-collapse:collapse;width:100%;font-size:.9rem}
th,td{border-bottom:1px solid #cbd2d9;padding:.25rem .5rem;text-align:left}
td.num{text-align:right}
.standing{margin-top:1.5rem;padding:.5rem .75rem;border-left:4px solid #7b8794;background:#f5f7fa}
.muted{color:#52606d}
#readout{columns:2;font-size:.85rem;padding-left:1.25rem}
```

NEW, which replaces it:

```text
BAR_STEPS = 25  # the half bar of a pillar card is drawn in steps of 2 percent of the bar: one width class per step

STYLE = (
    """\
body{margin:0;background:#F6F7FB;color:#14182B;font-family:system-ui,sans-serif;font-variant-numeric:tabular-nums}
button:focus-visible,input:focus-visible{outline:2px solid #3B4BDB;outline-offset:2px}
.wrap{max-width:1152px;margin:0 auto;padding:32px 24px 56px;display:flex;flex-direction:column;gap:24px}
h1{font-size:20px;margin:0}
h2{font-size:18px;margin:0 0 .75rem}
svg{max-width:100%;height:auto}
table{border-collapse:collapse;width:100%;font-size:.9rem}
th,td{border-bottom:1px solid #E3E6F1;padding:.25rem .5rem;text-align:left}
td.num{text-align:right}
.scroll{overflow-x:auto}
.muted,.sub,.health,.eyebrow,.rs,.pw,.pt,.foot{color:#59607F}
.card{background:#fff;border:1px solid #E3E6F1;border-radius:20px;padding:24px;min-width:0}
.stack{display:flex;flex-direction:column;gap:12px}
.g2,.g3{display:grid;gap:16px;grid-template-columns:repeat(auto-fit,minmax(min(var(--m),100%),1fr))}
.g2{--m:300px}
.g3{--m:260px}
.top{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:12px}
.brand,.health{display:flex;align-items:center;gap:12px}
.logo{width:36px;height:36px;border-radius:10px;background:#3B4BDB;color:#fff;display:flex;align-items:center;justify-content:center;font-size:12px;font-weight:700}
.sub,.health,.rs,.pt,.foot{font-size:13px}
.dot{width:9px;height:9px;border-radius:50%;background:#7A8099}
.dot.ok{background:#1F9D6B}
.dot.late{background:#B7791F}
.eyebrow{font-size:13px;font-weight:600;letter-spacing:.04em;text-transform:uppercase;margin:0}
.val{display:flex;align-items:baseline;gap:14px;flex-wrap:wrap}
.big{font-size:72px;line-height:1;font-weight:700;letter-spacing:-.03em}
.pill{border-radius:999px;padding:6px 14px;font-size:14px;font-weight:600;background:#ECEEF6;color:#2B3150}
.p0{background:#FDE8E6;color:#A33A31}
.p1{background:#FFF5E3;color:#8A5300}
.p3{background:#E4F4EC;color:#13694A}
.p4{background:#DDF3EC;color:#0F5C42}
.mean{margin:0;font-size:15px;line-height:1.5;color:#3A4160;max-width:46ch}
.row,.ph{display:flex;justify-content:space-between;gap:12px}
.row{align-items:center}
.row+.row{border-top:1px solid #EEF0F7;padding-top:14px}
.rt{font-size:15px;font-weight:600}
.rv{display:flex;align-items:center;gap:10px}
.rn{font-size:24px;font-weight:700}
.tag{font-size:12px;background:#FFF1D6;color:#8A5300;border-radius:6px;padding:3px 8px;font-weight:600}
.pn{font-size:14px;margin:0}
.bar{height:8px;background:#ECEEF6;border-radius:4px;position:relative}
.fill{position:absolute;top:0;bottom:0;border-radius:4px}
.pos{left:50%;background:#1B8F62}
.neg{right:50%;background:#D9534F}
.pt{margin:0}
.foot{line-height:1.6;display:flex;flex-direction:column;gap:6px}
.foot p{margin:0}
.foot .standing{color:#3A4160}
#readout{columns:2;font-size:.85rem;padding-left:1.25rem}
```

**E3** (the end of `STYLE`: the 25 width classes `.w1{width:2%}` to `.w25{width:50%}` are appended by a generator expression over `BAR_STEPS`, so the style is a parenthesised sum of two strings).
OLD, which must occur exactly once in src/gli/chart.py:

```text
svg.marks{position:absolute;left:0;top:0;pointer-events:none}
"""
```

NEW, which replaces it:

```text
svg.marks{position:absolute;left:0;top:0;pointer-events:none}
"""
    + "".join(f".w{step}{{width:{2 * step}%}}\n" for step in range(1, BAR_STEPS + 1))
)
```

**E4** (the shell: `_latest_section` is replaced by the constants and helpers of the header, the hero, the early readings and the pillar cards; the wording of the page lives in the constants).
OLD, which must occur exactly once in src/gli/chart.py:

```text
def _latest_section(points: Sequence[Any]) -> str:
    if not points:
        return f'<p class="muted">{_e(svg.EMPTY_TEXT)}</p>'
    last = points[-1]
    origin = "back-test" if last.backtest else "live"
    return (
        f"<p><strong>{_e(last.display)}</strong> &middot; {_e(last.ref_period)} &middot; "
        f"{_e(last.band)} &middot; {_e(last.kind)} print &middot; {_e(origin)}</p>"
    )
```

NEW, which replaces it:

```text
PAGE_HEADING = "Global Liquidity Index"
FORMULA_LINE = f"Formula {PAGE_TITLE} &middot; monthly &middot; private service"
LOGO_TEXT = "GLI"
HERO_EYEBROW = "Latest official print"
HERO_MEANING = "Where liquidity growth stands compared with {span}. It is a conditions gauge, not a forecast."
EARLY_TITLE = "Early readings"
EARLY_KINDS: tuple[tuple[str, str], ...] = (
    ("flash", "Some inputs not yet published"),
    ("nowcast", "Estimated from partial data"),
)
EARLY_NONE = "No early reading is open."
DEGRADED_TEXT = "Degraded"
BACKTEST_TEXT = "Back-test"
PILLAR_UP = "above its {w} middle"
PILLAR_DOWN = "below its {w} middle"
PILLAR_NEAR = "close to its {w} middle"
PILLAR_TEXT: dict[str, tuple[str, str, str]] = {
    # pillar id: (label, phrase for a score above the middle, phrase for a score below it); {w} is the window words
    "x1": ("Central bank liquidity", PILLAR_UP, PILLAR_DOWN),
    "x2": ("Broad money", PILLAR_UP, PILLAR_DOWN),
    "x3": ("Synthetic dollar index (inverted)", "a weaker dollar than usual", "a stronger dollar than usual"),
}
PILLAR_NEAR_TENTHS = 3  # a pillar score that shows as 0.3 or less in magnitude reads as close to its middle
FOOTER_LINE = (
    "Every value is reproducible from the versioned formula and the stored data vintages it used. "
    "Prints are monthly; flash and nowcast readings are degraded and may change."
)
YEAR_WORDS = ("two", "three", "four", "five", "six", "seven", "eight", "nine", "ten")  # 2 to 10 whole years


def _finite(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def _span_words(months: int | None) -> tuple[str, str]:
    """``("the last ten years", "ten year")`` for a window of ``months``; ``("its own history", "")`` when unknown."""
    if months is None or months < 1:
        return "its own history", ""
    years, rest = divmod(months, 12)
    if rest == 0 and 2 <= years <= len(YEAR_WORDS) + 1:
        word = YEAR_WORDS[years - 2]
        return f"the last {word} years", f"{word} year"
    if rest == 0 and years > 1:
        return f"the last {years} years", f"{years} year"
    return f"the last {months} months", f"{months} month"


def _tone(band: Any, names: Sequence[str] | None) -> str:
    """The colour class of a band chip: the lowest, second, fourth and highest band of the methodology are tinted."""
    if names is None or band not in names:
        return ""
    index = list(names).index(band)
    return f" p{index}" if index in (0, 1, 3, 4) else ""


def _header(status: Any) -> str:
    """The title, the formula line and the service-health line (the dead-man state of ``status``)."""
    deadman = None if status is None else getattr(status, "deadman", None)
    if deadman is None:
        tone, text = "", f"Service state {NOT_AVAILABLE}"
    elif deadman.last_success_at is None:
        tone, text = ("late" if deadman.overdue else ""), "No successful run yet"
    else:
        since = f"last successful run {_e(str(deadman.last_success_at)[:10])}"
        tone, text = ("late", f"Service overdue &middot; {since}") if deadman.overdue else ("ok", f"Service healthy &middot; {since}")
    return "\n".join(
        [
            '<header class="top">',
            f'<div class="brand"><div class="logo" aria-hidden="true">{LOGO_TEXT}</div>',
            f'<div><h1>{PAGE_HEADING}</h1><div class="sub">{FORMULA_LINE}</div></div></div>',
            f'<div class="health"><span class="{f"dot {tone}".strip()}" aria-hidden="true"></span><span>{text}</span></div>',
            "</header>",
        ]
    )


def _hero(history: Any, last: Any, names: Sequence[str] | None, window_months: int | None) -> str:
    """The latest official print ``last``: the value, its band chip, the flags that apply and the one-line meaning."""
    if history is None:
        return f'<section class="card"><p class="muted">Latest value {NOT_AVAILABLE}.</p></section>'
    if last is None:
        return f'<section class="card"><p class="muted">{_e(svg.EMPTY_TEXT)}</p></section>'
    chips = [f'<span class="pill{_tone(last.band, names)}">{_e(last.band)}</span>']
    if last.backtest:
        chips.append(f'<span class="tag">{BACKTEST_TEXT}</span>')
    if getattr(last, "degraded", False):
        chips.append(f'<span class="tag">{DEGRADED_TEXT}</span>')
    return "\n".join(
        [
            '<section class="card stack">',
            f'<h2 class="eyebrow">{HERO_EYEBROW} &middot; {_e(last.ref_period)} &middot; {_e(last.kind)}</h2>',
            f'<div class="val"><span class="big">{_e(last.display)}</span>{"".join(chips)}</div>',
            f'<p class="mean">{HERO_MEANING.format(span=_span_words(window_months)[0])}</p>',
            "</section>",
        ]
    )


def _early(last: Any, latest: Any) -> str:
    """The flash and the nowcast that are newer than the latest official month, each with its degraded flag."""
    rows: list[str] = []
    for kind, line in EARLY_KINDS:
        item = None if latest is None else next((p for p in latest.prints if p.kind == kind), None)
        if item is None or (last is not None and item.ref_period <= last.ref_period):
            continue
        tag = f'<span class="tag">{DEGRADED_TEXT}</span>' if item.degraded else ""
        rows.append(
            f'<div class="row"><div><div class="rt">{_e(item.ref_period)} {kind}</div><div class="rs">{line}</div></div>'
            f'<div class="rv"><span class="rn">{_e(item.display)}</span>{tag}</div></div>'
        )
    if not rows:
        rows.append(f'<p class="muted">{f"Early readings {NOT_AVAILABLE}." if latest is None else EARLY_NONE}</p>')
    return "\n".join(['<section class="card stack">', f'<h2 class="eyebrow">{EARLY_TITLE}</h2>', *rows, "</section>"])


def _signed(value: float) -> str:
    """A pillar score with one decimal and an explicit sign (a true minus); zero is written without a sign."""
    text = f"{value:+.1f}"
    return "0.0" if float(text) == 0 else text.replace("-", "&minus;")


def _pillar_card(pillar: Any, clip: float | None, window: str) -> str:
    label, up, down = PILLAR_TEXT.get(pillar.id, (_e(pillar.id), PILLAR_UP, PILLAR_DOWN))
    weight = f'<span class="pw">{round(pillar.weight * 100)}%</span>' if _finite(pillar.weight) else ""
    fill, line = "", f"Pillar score {NOT_AVAILABLE}"
    if _finite(pillar.z):
        tenths = round(float(f"{pillar.z:.1f}") * 10)
        phrase = PILLAR_NEAR if abs(tenths) <= PILLAR_NEAR_TENTHS else (up if tenths > 0 else down)
        line = f"Pillar score {_signed(pillar.z)}, " + " ".join(phrase.format(w=window).split())
        if clip is not None and _finite(clip) and clip > 0:
            steps = round(min(abs(pillar.z), clip) / clip * BAR_STEPS)
            if steps > 0:
                fill = f'<span class="fill {"pos" if pillar.z > 0 else "neg"} w{steps}"></span>'
    return (
        '<article class="card stack">\n'
        f'<div class="ph"><h2 class="pn">{label}</h2>{weight}</div>\n'
        f'<div class="bar" aria-hidden="true">{fill}</div>\n'
        f'<p class="pt">{line}</p>\n'
        "</article>"
    )


def _pillars(last: Any, latest: Any, clip: float | None, window_months: int | None) -> str:
    """The pillar cards of the print the hero shows (found by its print id), or one note when they are not known."""
    shown = None
    if latest is not None and last is not None:
        shown = next((p for p in latest.prints if p.print_id == last.print_id and p.pillars), None)
    if shown is None:
        return f'<section class="card"><p class="muted">Pillars {NOT_AVAILABLE}.</p></section>'
    window = _span_words(window_months)[1]
    cards = "\n".join(_pillar_card(p, clip, window) for p in shown.pillars)
    return f'<section class="g3" aria-label="Pillars of the latest official print">\n{cards}\n</section>'
```

**E5** (the freshness table sits in a scroll wrapper so a narrow phone scrolls the table, not the page).
OLD, which must occur exactly once in src/gli/chart.py:

```text
    table = (
        "<table>\n<thead><tr><th>Series</th><th>Last observation</th><th>Age (days)</th>"
        "<th>Connector</th><th>Last fetch</th></tr></thead>\n<tbody>\n"
        + "\n".join(rows)
        + "\n</tbody>\n</table>"
    )
```

NEW, which replaces it:

```text
    table = (
        '<div class="scroll">\n<table>\n<thead><tr><th>Series</th><th>Last observation</th><th>Age (days)</th>'
        "<th>Connector</th><th>Last fetch</th></tr></thead>\n<tbody>\n"
        + "\n".join(rows)
        + "\n</tbody>\n</table>\n</div>"
    )
```

**E6** (`page_html` takes the three new keyword arguments, all optional, so every existing caller keeps working).
OLD, which must occur exactly once in src/gli/chart.py:

```text
    context: Sequence[Any] | None = None,
) -> str:
```

NEW, which replaces it:

```text
    context: Sequence[Any] | None = None,
    latest: Any = None,
    clip: float | None = None,
    window_months: int | None = None,
) -> str:
```

**E7** (the docstring of `page_html` and the newest official point, which replaces the old `points` and `latest` locals).
OLD, which must occur exactly once in src/gli/chart.py:

```text
    ``context`` is an optional sequence of month-end series (``.key`` and ``.points`` with ``.ref_period``
    and ``.value``); with nothing usable in it the page is the same bytes as without it.
    """
    points = [] if history is None else list(history.points)
    latest = _latest_section(points) if history is not None else f'<p class="muted">Latest value {NOT_AVAILABLE}.</p>'
    chart_block, offered, shifted, lazy = _chart_section(history, edges, names, standing_line, context)
```

NEW, which replaces it:

```text
    ``context`` is an optional sequence of month-end series (``.key`` and ``.points`` with ``.ref_period``
    and ``.value``); with nothing usable in it the page is the same bytes as without it. ``latest`` is the
    result of the ``latest`` operation (the early readings and the pillar cards come from it), ``clip`` and
    ``window_months`` are the methodology's clip and normalisation window (the full length of a pillar bar and
    the "ten year" of its text); a part whose input is ``None`` says it is not available.
    """
    last = None if history is None or not history.points else history.points[-1]
    chart_block, offered, shifted, lazy = _chart_section(history, edges, names, standing_line, context)
```

**E8** (the body of the page: the wrapper, the header, the two cards of the hero row, the History card around the unchanged chart block and the hover line, the pillar cards, the plain Months and Freshness cards and the footer; the title reads Global Liquidity Index).
OLD, which must occur exactly once in src/gli/chart.py:

```text
        '<meta name="viewport" content="width=device-width, initial-scale=1">',
        f"<title>{_e(PAGE_TITLE)}</title>",
        f'<style nonce="{_e(nonce)}">\n{style}</style>',
        "</head>",
        "<body>",
        f"<h1>{_e(PAGE_TITLE)} Global Liquidity Index</h1>",
        latest,
        "<h2>Official history</h2>",
        chart_block,
        '<p id="hover" class="muted" aria-live="polite">Hover the chart for a month.</p>',
        "<h2>Months</h2>",
        '<ol id="readout"></ol>',
        "<h2>Freshness</h2>",
        _freshness_section(status),
        f'<p class="standing">{_e(standing_line)}</p>',
        _script(nonce, context=bool(offered), lazy=lazy),
```

NEW, which replaces it:

```text
        '<meta name="viewport" content="width=device-width, initial-scale=1">',
        f"<title>{PAGE_HEADING}</title>",
        f'<style nonce="{_e(nonce)}">\n{style}</style>',
        "</head>",
        "<body>",
        '<div class="wrap">',
        _header(status),
        '<section class="g2">',
        _hero(history, last, names, window_months),
        _early(last, latest),
        "</section>",
        '<section class="card">',
        "<h2>History</h2>",
        chart_block,
        '<p id="hover" class="muted" aria-live="polite">Hover the chart for a month.</p>',
        "</section>",
        _pillars(last, latest, clip, window_months),
        '<section class="card">',
        "<h2>Months</h2>",
        '<ol id="readout"></ol>',
        "</section>",
        '<section class="card">',
        "<h2>Freshness</h2>",
        _freshness_section(status),
        "</section>",
        '<footer class="foot">',
        f"<p>{FOOTER_LINE}</p>",
        f'<p class="standing">{_e(standing_line)}</p>',
        "</footer>",
        "</div>",
        _script(nonce, context=bool(offered), lazy=lazy),
```

## P. EDITS TO src/gli/pagecache.py (Task 1; Edit tool, exact text, applied in this order)

**P1** (the inputs are four operations: `latest` is read with the other three).
OLD, which must occur exactly once in src/gli/pagecache.py:

```text
    def _inputs(self) -> tuple[Any, Any, Any]:
        ops = self._ops
        return _try_call(ops, "history"), _try_call(ops, "status"), _try_call(ops, "methodology")

    def _page(self, inputs: tuple[Any, Any, Any], nonce: str) -> str:
        history, status, methodology = inputs
        return chart.page_html(
```

NEW, which replaces it:

```text
    def _inputs(self) -> tuple[Any, Any, Any, Any]:
        ops = self._ops
        return _try_call(ops, "history"), _try_call(ops, "status"), _try_call(ops, "methodology"), _try_call(ops, "latest")

    def _page(self, inputs: tuple[Any, Any, Any, Any], nonce: str) -> str:
        history, status, methodology, latest = inputs
        return chart.page_html(
```

**P2** (the three new arguments of `page_html`: the view, and the methodology's clip and normalisation window).
OLD, which must occur exactly once in src/gli/pagecache.py:

```text
            context=context_view.page_series(self._ops.settings),
        )
```

NEW, which replaces it:

```text
            context=context_view.page_series(self._ops.settings),
            latest=latest,
            clip=None if methodology is None else methodology.clip,
            window_months=None if methodology is None else methodology.window_months,
        )
```

**P3** (a failed `latest` makes the build uncachable, like a failed history, status or methodology; the clock marker is still stamped into the status copy only).
OLD, which must occur exactly once in src/gli/pagecache.py:

```text
    def _build(self, key: tuple[Any, ...]) -> _Entry | None:
        history, status, methodology = self._inputs()
        if history is None or status is None or methodology is None:
            return None
        body = self._page((history, status.model_copy(update={"now": NOW_MARK}), methodology), NONCE_MARK)
        pieces = _MARKS.split(body)
```

NEW, which replaces it:

```text
    def _build(self, key: tuple[Any, ...]) -> _Entry | None:
        history, status, methodology, latest = self._inputs()
        if history is None or status is None or methodology is None or latest is None:
            return None
        body = self._page((history, status.model_copy(update={"now": NOW_MARK}), methodology, latest), NONCE_MARK)
        pieces = _MARKS.split(body)
```

## H. THE THREE HELPERS THAT BUILD THE EXPECTED PAGE (Task 1, after E and P; these are helpers, not tests: each passes the new arguments exactly as `pagecache.py` does, so the claim of every test that uses them is kept)

**H1** in `tests/service/svc_lazy.py` (`page_of`, used by the lazy, gzip and shift tests).
OLD, which must occur exactly once in tests/service/svc_lazy.py:

```text
        context=series,
    )
```

NEW, which replaces it:

```text
        context=series,
        latest=ops.call("latest", {}),
        clip=methodology.clip,
        window_months=methodology.window_months,
    )
```

**G1** in `tests/service/test_svc_chart_gzip.py` (`expected_page`).
OLD, which must occur exactly once in tests/service/test_svc_chart_gzip.py:

```text
        context=view.page_series(ops.settings),
    ).encode("utf-8")
```

NEW, which replaces it:

```text
        context=view.page_series(ops.settings),
        latest=ops.call("latest", {}),
        clip=methodology.clip,
        window_months=methodology.window_months,
    ).encode("utf-8")
```

**C1** in `tests/service/test_svc_chart_cache.py` (`expected_page`).
OLD, which must occur exactly once in tests/service/test_svc_chart_cache.py:

```text
        context=view.page_series(ops.settings),
    ).encode("utf-8")
```

NEW, which replaces it:

```text
        context=view.page_series(ops.settings),
        latest=ops.call("latest", {}),
        clip=methodology.clip,
        window_months=methodology.window_months,
    ).encode("utf-8")
```

## L. THE NEW TEST FILE tests/service/test_svc_chart_shell.py

### Task 1: the file with the imports it needs and the tracer test (a new file; create it with the Write tool, exactly this text including the line break after its last line; it hashes to the drafted Task 1 value)
```python
"""The chart page shell, slice 1 of the frontend (quick 261214-sev, RA-3, K203): header, hero, early readings, pillars.

The page gets its look from the design canvas: a header with the service-health line, the hero card (the latest
official print), the early readings (a flash or nowcast newer than that print), the History card around the chart
section that was already there, three pillar cards and a footer with two disclaimer lines. Everything runs offline:
the served page through Starlette's ``TestClient`` on a copy of the shared combined world, and the parts one by one
through ``chart.page_html`` with small stand-in objects. Expected values are written out here or read from the
operations, never from the page code under test.
"""

from __future__ import annotations

import re

import pytest
from svc_lazy import make_app, make_ops
from svc_surfaces import rest_client
from svc_worlds import combined_world, world_copy

from gli import disclaimer

FORBIDDEN = ("DX" + "Y", "US" + "DX")
EDGES = (16.0, 31.0, 69.0, 84.0)
NAMES = ("Crunch", "Tightening", "Neutral", "Expanding", "Abundant")
HOSTILE = "<img src=x onerror=alert(1)>\"&'"
HOOKS = {"shift-latest"}  # a class the shift script looks up and no rule styles (it has been so since the shift controls)
ESCAPED = "&lt;img src=x onerror=alert(1)&gt;&quot;&amp;&#x27;"


@pytest.fixture(scope="module")
def world(tmp_path_factory, repo_root):
    return combined_world(tmp_path_factory, repo_root)


@pytest.fixture
def db(world, tmp_path):
    return world_copy(world, tmp_path / "gli.db")


def served(db, repo_root) -> str:
    with rest_client(make_app(db, repo_root)) as client:
        response = client.get("/")
    assert response.status_code == 200
    return response.text


def cards(text: str) -> list[tuple]:
    """``(label, weight text or None, the classes of the fill or None, the line)`` of every pillar card."""
    out = []
    for body in re.findall(r'<article class="card stack">\n(.*?)\n</article>', text, re.DOTALL):
        found = re.fullmatch(
            r'<div class="ph"><h2 class="pn">(.*?)</h2>(?:<span class="pw">(.*?)</span>)?</div>\n'
            r'<div class="bar" aria-hidden="true">(?:<span class="fill ([a-z0-9 ]+)"></span>)?</div>\n'
            r'<p class="pt">(.*?)</p>',
            body,
        )
        assert found, body
        out.append(found.groups())
    return out


def rows(text: str) -> list[tuple]:
    """``(title, line, value, has the degraded tag)`` of every early reading."""
    pattern = (
        r'<div class="row"><div><div class="rt">(.*?)</div><div class="rs">(.*?)</div></div>'
        r'<div class="rv"><span class="rn">(.*?)</span>(<span class="tag">Degraded</span>)?</div></div>'
    )
    return [(t, line, value, bool(tag)) for t, line, value, tag in re.findall(pattern, text)]


def hero(text: str) -> str:
    found = re.search(r'<section class="card stack">\n<h2 class="eyebrow">Latest official print.*?\n</section>', text, re.DOTALL)
    assert found, text[:500]
    return found.group(0)


def early_section(text: str) -> str:
    found = re.search(r'<section class="card stack">\n<h2 class="eyebrow">Early readings</h2>.*?\n</section>', text, re.DOTALL)
    assert found
    return found.group(0)


# -- the tracer: GET / on the stored world ----------------------------------------------------------------------


def test_the_served_page_is_the_shell_of_the_design_filled_from_the_stored_world(db, repo_root):
    ops = make_ops(db, repo_root)
    last = ops.call("history", {}).points[-1]
    prints = ops.call("latest", {}).prints
    deadman = ops.call("status", {}).deadman
    methodology = ops.call("methodology", {})
    text = served(db, repo_root)
    # the header: the title, the formula line and the health line from the dead-man state
    assert text.count("<h1>") == 1 and "<h1>Global Liquidity Index</h1>" in text
    assert "<title>Global Liquidity Index</title>" in text
    assert '<div class="sub">Formula GLI v1.0 &middot; monthly &middot; private service</div>' in text
    assert not deadman.overdue and deadman.last_success_at
    assert (
        f'<div class="health"><span class="dot ok" aria-hidden="true"></span>'
        f"<span>Service healthy &middot; last successful run {deadman.last_success_at[:10]}</span></div>"
    ) in text
    # the hero: the newest official point, its band chip (tone by the band's place in the methodology), its flags
    tone = {0: " p0", 1: " p1", 2: "", 3: " p3", 4: " p4"}[list(methodology.band_names).index(last.band)]
    flags = '<span class="tag">Degraded</span>' if last.degraded else ""
    assert last.degraded is True  # the stored world's newest official month is the degraded preliminary 2026-10
    assert (
        f'<h2 class="eyebrow">Latest official print &middot; {last.ref_period} &middot; {last.kind}</h2>\n'
        f'<div class="val"><span class="big">{last.display}</span><span class="pill{tone}">{last.band}</span>{flags}</div>\n'
        '<p class="mean">Where liquidity growth stands compared with the last ten years. '
        "It is a conditions gauge, not a forecast.</p>"
    ) in hero(text)
    # the early readings: only what is newer than the hero, the nowcast here (the flash is the hero's own month)
    newer = [p for p in prints if p.kind in ("flash", "nowcast") and p.ref_period > last.ref_period]
    assert [p.kind for p in newer] == ["nowcast"] and any(p.kind == "flash" for p in prints)
    assert rows(early_section(text)) == [
        (f"{p.ref_period} {p.kind}", "Estimated from partial data", p.display, p.degraded) for p in newer
    ]
    # the pillar cards of the hero's print, in the order of the print, with their weights
    shown = next(p for p in prints if p.print_id == last.print_id)
    found = cards(text)
    assert [c[1] for c in found] == ["40%", "35%", "25%"]
    assert [c[0] for c in found] == ["Central bank liquidity", "Broad money", "Synthetic dollar index (inverted)"]
    assert len(found) == len(shown.pillars) == 3
    # the footer: the design's two lines, the second one the standing line
    assert (
        '<footer class="foot">\n<p>Every value is reproducible from the versioned formula and the stored data vintages '
        "it used. Prints are monthly; flash and nowcast readings are degraded and may change.</p>\n"
        f'<p class="standing">{disclaimer.STANDING_LINE}</p>\n</footer>'
    ) in text
    # the chart section is still there, inside the History card, with its hover line directly after it
    assert text.index("<h2>History</h2>") < text.index('id="spans"') < text.index('<p id="hover"') < text.index("<h2>Months</h2>")
    assert text.count("</svg>") == 2 and text.count("<style") == 1 and text.count("<script") == 1
```

### Task 2: the imports gain what the other tests use, and the other 28 test functions follow the tracer (Edit tool, exactly)

**L2a** the two import edits (OLD occurs once each).
OLD, which must occur exactly once in tests/service/test_svc_chart_shell.py:

```text
import re

import pytest
```

NEW, which replaces it:

```text
import math
import re
from types import SimpleNamespace as NS

import pytest
```

and OLD (occurs once):

```text
from gli import disclaimer
```

NEW:

```text
from gli import chart, disclaimer, svg
```

**L2b** append the rest of the file: the stand-in builders, then every other test. Anchor: the last line of the tracer test, which occurs once. OLD:
```text
    assert text.count("</svg>") == 2 and text.count("<style") == 1 and text.count("<script") == 1
```

NEW (the same line, a blank line, and the rest of the file):
```text
    assert text.count("</svg>") == 2 and text.count("<style") == 1 and text.count("<script") == 1


def point(**kw):
    base = {
        "ref_period": "2026-10", "score": 27.6, "origin": "live", "kind": "preliminary", "print_id": 7,
        "display": "27.6", "band": "Tightening", "backtest": False, "degraded": False,
    }  # fmt: skip
    return NS(**{**base, **kw})


def history(*points):
    return NS(points=list(points), count=len(points))


def pillar(pid="x1", z=0.8, weight=0.4):
    return NS(id=pid, name=pid, z=z, weight=weight)


def early(kind, ref_period="2026-11", display="24.9", degraded=True, print_id=100, pillars=()):
    return NS(kind=kind, ref_period=ref_period, display=display, degraded=degraded, print_id=print_id, pillars=list(pillars))


def latest(*prints):
    return NS(prints=list(prints))


def page(**kw) -> str:
    args = {
        "history": history(point()), "status": None, "edges": EDGES, "names": NAMES, "standing_line": "S",
        "nonce": "n", "latest": None, "clip": 3.0, "window_months": 120,
    }  # fmt: skip
    return chart.page_html(**{**args, **kw})


# -- the hero --------------------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("backtest", "degraded", "tags"),
    [(False, False, []), (True, False, ["Back-test"]), (False, True, ["Degraded"]), (True, True, ["Back-test", "Degraded"])],
)
def test_the_hero_carries_the_back_test_and_degraded_flags_of_its_point(backtest, degraded, tags):
    text = hero(page(history=history(point(backtest=backtest, degraded=degraded))))
    assert re.findall(r'<span class="tag">(.*?)</span>', text) == tags
    assert text.count('<span class="big">27.6</span>') == 1 and text.count('<span class="pill p1">Tightening</span>') == 1


def test_a_point_without_a_degraded_flag_shows_no_degraded_tag():
    bare = point()
    del bare.degraded
    assert "Degraded" not in hero(page(history=history(bare)))


def test_the_hero_shows_the_newest_point_and_names_its_month_and_kind():
    older = point(ref_period="2026-09", kind="final", display="31.0", band="Neutral", print_id=6)
    text = hero(page(history=history(older, point())))
    assert "Latest official print &middot; 2026-10 &middot; preliminary" in text and "31.0" not in text


def test_hostile_strings_in_the_hero_and_the_early_readings_appear_only_in_escaped_form():
    hostile = point(ref_period=HOSTILE, kind=HOSTILE, display=HOSTILE, band=HOSTILE)
    text = page(history=history(hostile))
    assert "<img" not in text and HOSTILE not in text
    assert (
        f'<h2 class="eyebrow">Latest official print &middot; {ESCAPED} &middot; {ESCAPED}</h2>\n'
        f'<div class="val"><span class="big">{ESCAPED}</span><span class="pill">{ESCAPED}</span></div>'
    ) in hero(text)
    newer = page(latest=latest(early("flash", ref_period="2026-11", display=HOSTILE), early("nowcast", ref_period="2026-12", display=HOSTILE)))
    assert "<img" not in newer and HOSTILE not in newer
    assert [r[2] for r in rows(early_section(newer))] == [ESCAPED, ESCAPED]


def test_the_band_chip_tone_follows_the_place_of_the_band_in_the_methodology():
    assert [chart._tone(name, NAMES) for name in NAMES] == [" p0", " p1", "", " p3", " p4"]
    assert chart._tone("Neutral", ("Neutral", "B", "C", "D", "E")) == " p0"  # by place, not by name
    assert chart._tone("Nowhere", NAMES) == "" and chart._tone("Crunch", None) == "" and chart._tone(None, NAMES) == ""


def test_the_meaning_line_and_the_pillar_text_take_the_years_from_the_methodology_window():
    assert chart._span_words(120) == ("the last ten years", "ten year")
    assert chart._span_words(60) == ("the last five years", "five year")
    assert chart._span_words(24) == ("the last two years", "two year")
    assert chart._span_words(132) == ("the last 11 years", "11 year")
    assert chart._span_words(90) == ("the last 90 months", "90 month")
    assert chart._span_words(None) == ("its own history", "") and chart._span_words(0) == ("its own history", "")
    text = page(history=history(point()), latest=latest(early("preliminary", "2026-10", print_id=7, pillars=[pillar()])),
                window_months=60)  # fmt: skip
    assert "compared with the last five years." in text and "above its five year middle" in text
    unknown = page(history=history(point()), latest=latest(early("preliminary", "2026-10", print_id=7, pillars=[pillar()])),
                   window_months=None)  # fmt: skip
    assert "compared with its own history." in unknown and "above its middle" in unknown


def test_with_no_history_the_hero_says_so_and_with_no_point_it_says_the_empty_text():
    none = page(history=None, edges=None, names=None)
    assert '<section class="card"><p class="muted">Latest value not available.</p></section>' in none
    assert "Latest official print" not in none
    empty = page(history=history())
    assert f'<section class="card"><p class="muted">{svg.EMPTY_TEXT}</p></section>' in empty
    assert "Latest official print" not in empty


# -- the early readings ------------------------------------------------------------------------------------------


def test_the_early_readings_are_the_flash_then_the_nowcast_that_are_newer_than_the_hero():
    both = latest(
        early("nowcast", "2026-12", "25.0", degraded=True, print_id=3),
        early("flash", "2026-11", "26.0", degraded=False, print_id=2),
        early("preliminary", "2026-10", "27.6", print_id=7),
    )
    assert rows(early_section(page(latest=both))) == [
        ("2026-11 flash", "Some inputs not yet published", "26.0", False),
        ("2026-12 nowcast", "Estimated from partial data", "25.0", True),
    ]


def test_a_flash_or_nowcast_of_the_hero_month_or_an_older_one_is_not_shown():
    same = latest(early("flash", "2026-10", "26.0"), early("nowcast", "2026-09", "25.0"))
    text = early_section(page(latest=same))
    assert rows(text) == [] and "No early reading is open." in text and text.count("<p ") == 1
    only = latest(early("nowcast", "2026-11", "24.9", degraded=False), early("flash", "2026-10", "26.0"))
    assert rows(early_section(page(latest=only))) == [("2026-11 nowcast", "Estimated from partial data", "24.9", False)]


def test_with_no_official_point_every_early_reading_is_shown():
    both = latest(early("flash", "2026-11"), early("nowcast", "2026-12"))
    assert [r[0] for r in rows(early_section(page(history=history(), latest=both)))] == ["2026-11 flash", "2026-12 nowcast"]


def test_with_no_latest_view_the_early_readings_say_they_are_not_available():
    text = early_section(page(latest=None))
    assert "Early readings not available." in text and rows(text) == []
    assert "No early reading is open." not in text


# -- the pillar cards --------------------------------------------------------------------------------------------


def cards_of(*pillars, clip=3.0, window_months=120):
    shown = early("preliminary", "2026-10", "27.6", print_id=7, pillars=pillars)
    return cards(page(latest=latest(shown), clip=clip, window_months=window_months))


@pytest.mark.parametrize(
    ("z", "clip", "classes"),
    [
        (0.6, 3.0, "pos w5"), (-1.2, 3.0, "neg w10"), (3.0, 3.0, "pos w25"), (7.5, 3.0, "pos w25"), (-9.0, 3.0, "neg w25"),
        (0.05, 3.0, None), (0.0, 3.0, None), (-0.05, 3.0, None), (0.72, 6.0, "pos w3"), (-0.6, 1.0, "neg w15"),
        (0.6, None, None), (0.6, 0.0, None), (0.6, -3.0, None), (0.6, math.nan, None), (0.6, math.inf, None),
        (None, 3.0, None), (math.nan, 3.0, None), (math.inf, 3.0, None),
    ],
)  # fmt: skip
def test_a_pillar_bar_has_the_width_class_of_its_score_over_the_clip(z, clip, classes):
    ((_label, _weight, fill, _line),) = cards_of(pillar(z=z), clip=clip)
    assert fill == classes


@pytest.mark.parametrize(
    ("pid", "z", "line"),
    [
        ("x1", 0.8, "Pillar score +0.8, above its ten year middle"),
        ("x2", -0.9, "Pillar score &minus;0.9, below its ten year middle"),
        ("x1", 0.4, "Pillar score +0.4, above its ten year middle"),
        ("x1", -0.4, "Pillar score &minus;0.4, below its ten year middle"),
        ("x1", 0.3, "Pillar score +0.3, close to its ten year middle"),
        ("x1", -0.3, "Pillar score &minus;0.3, close to its ten year middle"),
        ("x1", 0.34, "Pillar score +0.3, close to its ten year middle"),
        ("x1", 0.36, "Pillar score +0.4, above its ten year middle"),
        ("x1", -0.04, "Pillar score 0.0, close to its ten year middle"),
        ("x1", 0.0, "Pillar score 0.0, close to its ten year middle"),
        ("x3", 0.8, "Pillar score +0.8, a weaker dollar than usual"),
        ("x3", -0.6, "Pillar score &minus;0.6, a stronger dollar than usual"),
        ("x3", 0.2, "Pillar score +0.2, close to its ten year middle"),
        ("x1", None, "Pillar score not available"),
        ("x1", math.nan, "Pillar score not available"),
    ],
)  # fmt: skip
def test_a_pillar_line_gives_the_signed_score_and_one_plain_phrase(pid, z, line):
    ((_label, _weight, _fill, found),) = cards_of(pillar(pid, z=z))
    assert found == line


def test_a_pillar_card_gives_its_label_and_its_weight_as_a_whole_percentage():
    found = cards_of(pillar("x1", weight=0.4), pillar("x2", weight=0.35), pillar("x3", weight=0.25), pillar("x9", weight=None))
    assert [(c[0], c[1]) for c in found] == [
        ("Central bank liquidity", "40%"), ("Broad money", "35%"), ("Synthetic dollar index (inverted)", "25%"), ("x9", None),
    ]  # fmt: skip
    assert cards_of(pillar(weight=math.nan))[0][1] is None and cards_of(pillar(weight=0.3333))[0][1] == "33%"


def test_a_pillar_of_an_unknown_id_is_named_by_its_escaped_id_and_gets_the_plain_phrases():
    ((label, _w, _f, line),) = cards_of(pillar(HOSTILE, z=0.8))
    assert label == ESCAPED and line == "Pillar score +0.8, above its ten year middle"
    assert "<img" not in page(latest=latest(early("preliminary", "2026-10", print_id=7, pillars=[pillar(HOSTILE)])))


def test_the_pillar_cards_are_those_of_the_print_the_hero_shows_found_by_its_print_id():
    other = early("final", "2026-09", print_id=6, pillars=[pillar("x1", z=-2.0)])
    shown = early("preliminary", "2026-10", print_id=7, pillars=[pillar("x2", z=1.8)])
    found = cards(page(latest=latest(other, shown)))
    assert [c[0] for c in found] == ["Broad money"] and found[0][2] == "pos w15"


@pytest.mark.parametrize("given", ["none", "unmatched", "no_pillars"])
def test_when_the_pillars_of_the_hero_print_are_not_known_one_note_says_so(given):
    views = {
        "none": None,
        "unmatched": latest(early("preliminary", "2026-10", print_id=99, pillars=[pillar()])),
        "no_pillars": latest(early("preliminary", "2026-10", print_id=7, pillars=[])),
    }
    text = page(latest=views[given])
    assert cards(text) == [] and '<section class="card"><p class="muted">Pillars not available.</p></section>' in text
    assert "<article" not in text


def test_with_no_history_there_are_no_pillar_cards_but_the_page_still_ends_with_the_footer():
    text = page(history=None, edges=None, names=None, latest=latest(early("preliminary", "2026-10", print_id=7, pillars=[pillar()])))
    assert "Pillars not available." in text and "<article" not in text
    assert text.endswith("</html>\n") and '<p class="standing">S</p>' in text


# -- the header ---------------------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("deadman", "dot", "words"),
    [
        (NS(last_success_at="2026-12-08T14:00:00Z", overdue=False), "dot ok", "Service healthy &middot; last successful run 2026-12-08"),
        (NS(last_success_at="2026-12-01T14:00:00Z", overdue=True), "dot late", "Service overdue &middot; last successful run 2026-12-01"),
        (NS(last_success_at=None, overdue=False), "dot", "No successful run yet"),
        (NS(last_success_at=None, overdue=True), "dot late", "No successful run yet"),
        (None, "dot", "Service state not available"),
    ],
)  # fmt: skip
def test_the_health_line_follows_the_dead_man_state(deadman, dot, words):
    status = None if deadman is None else NS(deadman=deadman)
    assert f'<div class="health"><span class="{dot}" aria-hidden="true"></span><span>{words}</span></div>' in chart._header(status)
    assert chart._header(None).count("not available") == 1


def test_a_hostile_last_success_date_is_escaped_and_cut_to_ten_characters():
    header = chart._header(NS(deadman=NS(last_success_at=HOSTILE + "0123456789", overdue=False)))
    assert "<img" not in header and HOSTILE[:10] not in header


def test_the_header_prints_no_clock_so_the_status_stamp_stays_the_only_one_on_the_page():
    status = NS(now="NOWSTAMP", deadman=NS(last_success_at="2026-12-08T14:00:00Z", overdue=False), series=[], last_run=None)
    assert "NOWSTAMP" not in chart._header(status)
    assert chart._freshness_section(status).count("NOWSTAMP") == 1


# -- the rules the page keeps --------------------------------------------------------------------------------------


def test_the_shell_wording_is_a_conditions_gauge_and_never_a_forecast():
    text = re.sub(r"<(script|style|svg)\b.*?</\1>", "", page(latest=latest(early("flash", "2026-11")), standing_line=disclaimer.STANDING_LINE), flags=re.DOTALL)
    visible = re.sub(r"<[^>]*>", " ", text).lower()
    allowed = visible.replace("not a forecast", "").replace("forecast returns", "")
    assert "forecast" not in allowed
    for word in ("predict", "will rise", "will fall", "expected to", "outlook", "recommend"):
        assert word not in visible
    assert "not a forecast" in visible and "conditions gauge" in visible


def test_the_shell_names_the_dollar_pillar_the_synthetic_dollar_index_and_never_by_a_trade_name():
    texts = [page(latest=latest(early("preliminary", "2026-10", print_id=7, pillars=[pillar("x3")])))]
    texts += [value for value in vars(chart).values() if isinstance(value, str)]
    texts += [part for value in vars(chart).values() if isinstance(value, (tuple, dict)) for part in map(str, value)]
    assert "Synthetic dollar index (inverted)" in texts[0]
    for text in texts:
        for word in FORBIDDEN:
            assert word.lower() not in text.lower()


def style_text(text: str) -> str:
    return re.search(r'<style nonce="[^"]*">\n(.*?)</style>', text, re.DOTALL).group(1)


def test_every_class_the_page_uses_outside_the_charts_has_a_rule_in_its_one_style(db, repo_root):
    long_page = page(history=history(*[point(ref_period=f"{2014 + i // 12}-{i % 12 + 1:02d}", print_id=i + 1) for i in range(40)]))
    for text in (served(db, repo_root), page(), long_page):
        body = re.sub(r"<(script|svg)\b.*?</\1>", "", text.split("<body>")[1], flags=re.DOTALL)
        used = {name for value in re.findall(r'class="([^"]*)"', body) for name in value.split()}
        style = style_text(text)
        missing = {n for n in used - HOOKS if not re.search(rf"\.{re.escape(n)}(?![\w-])", style)}
        assert not missing, missing


def test_the_bar_width_classes_are_the_steps_of_one_half_of_the_bar():
    assert chart.BAR_STEPS == 25
    style = chart.STYLE
    for step in range(1, chart.BAR_STEPS + 1):
        assert f".w{step}{{width:{2 * step}%}}\n" in style
    assert f".w{chart.BAR_STEPS + 1}{{" not in style and ".w0{" not in style
    assert re.search(r"\.pos\{left:50%;", style) and re.search(r"\.neg\{right:50%;", style)
    assert re.search(r"\.bar\{[^}]*position:relative", style) and re.search(r"\.fill\{position:absolute;", style)


def css(*selectors: str) -> dict[str, str]:
    """The declarations of the page style for the given selectors, merged in the order given (a later one wins)."""
    merged: dict[str, str] = {}
    for wanted in selectors:
        for block in re.finditer(r"^([^{}\n]+)\{([^{}]*)\}$", chart.STYLE, re.MULTILINE):
            if wanted in [s.strip() for s in block.group(1).split(",")]:
                merged.update(dict(item.split(":", 1) for item in block.group(2).split(";") if item))
    assert merged, wanted
    return merged


def luminance(colour: str) -> float:
    if len(colour) == 4:  # #abc is #aabbcc
        colour = "#" + "".join(c * 2 for c in colour[1:])
    channels = [int(colour[i : i + 2], 16) / 255 for i in (1, 3, 5)]
    lin = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


def ratio(a: str, b: str) -> float:
    high, low = sorted((luminance(a), luminance(b)), reverse=True)
    return (high + 0.05) / (low + 0.05)


def test_the_text_colours_of_the_shell_reach_the_contrast_of_four_and_a_half_to_one():
    page_bg, card_bg = css("body")["background"], css(".card")["background"]
    pairs = [(css("body")["color"], page_bg), (css("body")["color"], card_bg), (css(".mean")["color"], card_bg)]
    pairs += [(css(".foot .standing")["color"], page_bg)]
    pairs += [(css(name)["color"], bg) for name in (".muted", ".sub", ".health", ".eyebrow", ".rs", ".pw", ".pt", ".foot") for bg in (page_bg, card_bg)]
    pairs += [(css(".logo")["color"], css(".logo")["background"]), (css(".tag")["color"], css(".tag")["background"])]
    pairs += [(css(".pill", tone)["color"], css(".pill", tone)["background"]) for tone in (".p0", ".p1", ".p3", ".p4")]
    pairs += [(css(".pill")["color"], css(".pill")["background"])]
    assert len(pairs) == 27
    for fore, back in pairs:
        assert ratio(fore, back) >= 4.5, (fore, back, ratio(fore, back))


def test_the_bars_the_dots_and_the_focus_ring_reach_the_contrast_of_three_to_one():
    page_bg, card_bg, track = css("body")["background"], css(".card")["background"], css(".bar")["background"]
    pairs = [(css(".pos")["background"], track), (css(".neg")["background"], track)]
    pairs += [(css(".dot", tone)["background"], page_bg) for tone in (".dot", ".dot.ok", ".dot.late")]
    ring = css("button:focus-visible")["outline"].split()[-1]
    pairs += [(ring, page_bg), (ring, card_bg)]
    for fore, back in pairs:
        assert ratio(fore, back) >= 3.0, (fore, back, ratio(fore, back))
    assert "button:focus-visible,input:focus-visible{outline:2px solid " in chart.STYLE


def test_the_shell_fits_a_phone_it_wraps_its_grids_and_fixes_no_width_over_320_pixels():
    style = chart.STYLE
    assert "grid-template-columns:repeat(auto-fit,minmax(min(var(--m),100%),1fr))" in style
    assert css(".card")["min-width"] == "0"
    assert css(".val")["flex-wrap"] == "wrap" and css(".top")["flex-wrap"] == "wrap" and css(".scroll")["overflow-x"] == "auto"
    for name, value in re.findall(r"(?<![\w-])((?:min-)?width):(\d+)px", style):
        assert int(value) <= 320, (name, value)
    assert re.search(r"font-family:system-ui,sans-serif", style)
    for banned in ("@font-face", "url(", "@import", "@media", "expression("):
        assert banned not in style
    assert css(".wrap")["max-width"] == "1152px"
```

## C. NEW AND REPAIRED TESTS IN tests/service/test_svc_chart_cache.py

### Task 2 (new: the early readings are part of the cache key and a failed `latest` is not cached)

**C2** (a helper that adds one early print).
OLD, which must occur exactly once in tests/service/test_svc_chart_cache.py:

```text
def add_observation(db: Path) -> str:
```

NEW, which replaces it:

```text
def add_early_print(db: Path, ref_period: str = "2026-12") -> None:
    """One more early reading, a copy of the newest nowcast under a newer month and a new input hash."""
    conn = writer(db)
    try:
        row = dict(conn.execute("SELECT * FROM print WHERE kind = 'nowcast' ORDER BY print_id DESC LIMIT 1").fetchone())
        row.pop("print_id")
        row.update(ref_period=ref_period, inputs_hash="e" * 64, score=48.5)
        columns = list(row)
        conn.execute(
            f"INSERT INTO print ({', '.join(columns)}) VALUES ({', '.join('?' for _ in columns)})",
            [row[c] for c in columns],
        )
    finally:
        conn.close()


def add_observation(db: Path) -> str:
```

**C3** (one more case of the invalidation test: a new nowcast changes the page and equals a fresh build).
OLD, which must occur exactly once in tests/service/test_svc_chart_cache.py:

```text
        "a_new_official_print": lambda db, clock: add_print(db),
```

NEW, which replaces it:

```text
        "a_new_official_print": lambda db, clock: add_print(db),
        "a_new_early_reading": lambda db, clock: add_early_print(db),
```

**C4** (two new tests before the existing `test_a_key_that_cannot_be_read_serves_the_page_without_the_cache`).
OLD, which must occur exactly once in tests/service/test_svc_chart_cache.py:

```text
def test_a_key_that_cannot_be_read_serves_the_page_without_the_cache(db, repo_root, builds, monkeypatch):
```

NEW, which replaces it:

```text
def test_a_failed_latest_operation_leaves_the_rest_of_the_page_and_is_not_cached(db, repo_root, builds):
    def failing(base=OPERATIONS):
        out = []
        for op in base:
            if op.name != "latest":
                out.append(op)
                continue

            def handler(_ops, _req):
                raise GliError("fault")

            out.append(Operation(**{**op.__dict__, "handler": handler}))
        return tuple(out)

    ops = make_ops(db, repo_root, operations=failing())
    cache = pagecache.ChartPageCache(ops)
    for packed in (False, True):
        body = cache.render(NONCE, packed=packed)
        text = (gzip.decompress(body) if packed else body).decode()
        assert text.count("Early readings not available.") == 1 and text.count("Pillars not available.") == 1
        assert text.count("Latest official print") == 1 and text.count('<span class="big">') == 1
        assert "Freshness not available." not in text and "Service healthy" in text
    assert cache.size == 0 and len(builds) == 2


def test_the_page_is_given_the_latest_view_and_the_clip_and_the_window_of_the_methodology(db, repo_root, monkeypatch):
    seen: list[dict] = []
    real = chart.page_html
    monkeypatch.setattr(chart, "page_html", lambda **kwargs: seen.append(kwargs) or real(**kwargs))
    ops = make_ops(db, repo_root)
    methodology = ops.call("methodology", {})
    pagecache.ChartPageCache(ops).render(NONCE, packed=False)
    (kwargs,) = seen
    assert kwargs["clip"] == methodology.clip > 0 and kwargs["window_months"] == methodology.window_months > 0
    assert kwargs["latest"] == ops.call("latest", {}) and kwargs["latest"].prints


def test_a_key_that_cannot_be_read_serves_the_page_without_the_cache(db, repo_root, builds, monkeypatch):
```

### Task 3 (repaired: the two functions of the table)

**C5**
OLD, which must occur exactly once in tests/service/test_svc_chart_cache.py:

```text
        warm = (len(builds), len(op_calls), len(series_reads))
        for coding in ("gzip", None, "gzip"):
            assert fetch(client, coding)[0] == 200
    assert warm == (1, 3, 1)  # history, status and methodology once each
```

NEW, which replaces it:

```text
        warm = (len(builds), len(op_calls), len(series_reads))
        assert sorted(op_calls) == ["history", "latest", "methodology", "status"]
        for coding in ("gzip", None, "gzip"):
            assert fetch(client, coding)[0] == 200
    assert warm == (1, 4, 1)  # history, status, methodology and latest once each
```

**C6**
OLD, which must occur exactly once in tests/service/test_svc_chart_cache.py:

```text
    assert b"2026-12" not in first.split(b"Months")[0]
    assert second == expected_page(ops) and second != first
```

NEW, which replaces it:

```text
    assert b"Latest official print &middot; 2026-12" not in first
    assert b"Latest official print &middot; 2026-12" in second
    assert second == expected_page(ops) and second != first
```

## Q. EDITS TO tests/service/test_svc_chart_page.py (Task 3)

**Q1**
OLD, which must occur exactly once in tests/service/test_svc_chart_page.py:

```text
    assert f"<strong>{history.points[-1].display}</strong>" in text
```

NEW, which replaces it:

```text
    assert f'<span class="big">{history.points[-1].display}</span>' in text
```

**Q2**
OLD, which must occur exactly once in tests/service/test_svc_chart_page.py:

```text
    assert f"<strong>{escaped_connector}</strong> &middot; {escaped_id} &middot; &lt;b&gt;x&lt;/b&gt;&quot;" in text
```

NEW, which replaces it:

```text
    assert f"Latest official print &middot; {escaped_id} &middot; " in text
    assert f'<span class="big">{escaped_connector}</span><span class="pill">&lt;b&gt;x&lt;/b&gt;&quot;</span>' in text
```

## X. EDITS TO tests/service/test_svc_chart_context.py (Task 3; the pin values were derived from the drafted tree and are re-derived by the executor first, step 1)

**X1** (`PAGE_HASHES`, the five page pins, with the record of the old values).
OLD, which must occur exactly once in tests/service/test_svc_chart_context.py:

```text
# wrapper bytes of the old page are still pinned (HEAD_WRAPPER_HASHES below).
PAGE_HASHES = {
    1: "106262168626eda39e4d01dc5846139e947227b57da13e84f22e42eca987662e",
    4: "5b0ae71eb17ded0fb3730d5616b4320eb177ad1386bf26684f4b5a1bb020b046",
    13: "8c6530d231a66b487040ab84767a7b26d05619508ce15994e4b104cc090a7e66",
    130: "2e6e2e36a075cc88536bf47a90501b22647e7a174d687d9602de46352653ba8d",
    0: "392938b186d333b1bd6fb186611a36f6c0db5cc17350f1f7d475649a08690873",
```

NEW, which replaces it:

```text
# wrapper bytes of the old page are still pinned (HEAD_WRAPPER_HASHES below). All five were re-pinned for the page
# shell (K203, quick task 261214-sev: the header, the hero, the early readings, the pillars and the footer round the
# chart section, and the new style); they were 1 106262168626...662e, 4 5b0ae71eb17d...b046, 13 8c6530d23176...7e66,
# 130 2e6e2e36a075...ba8d and 0 392938b186d3...0873.
PAGE_HASHES = {
    1: "6e115b0479a92f2ff71bd8d26364e34128501b255436feed0c84f4de03cb007e",
    4: "bb35488eb14a952953f46a78ee27edc6782681c4450647c80415718709bd3923",
    13: "21acc6f8d8e74bfb56ce333a67811d40cd067717dd73687423393ff6a3b78e9d",
    130: "f8e932b40191ea52c1c3a313dcc0ad8adf8efaec9a33558d5b186bec60da9533",
    0: "5061b50853ded5f22fb92425cb8e1419e674d5dcebb2e7f02f023d423a38dac0",
```

**X2** (`STYLE_HASH`).
OLD, which must occur exactly once in tests/service/test_svc_chart_context.py:

```text
STYLE_HASH = "6c041664efff8c6c0abe5c82c9d31fee6a8d246b5b506b3769a2e8d5f129067a"
```

NEW, which replaces it:

```text
STYLE_HASH = "b11e3f3737163c48e6f1ea89154615f289fc5ec3b8aceeb291405ddf353d9ffc"  # K203; it was 6c041664efff...067a
```

**X3** (the one rename: the style is no longer unchanged).
OLD, which must occur exactly once in tests/service/test_svc_chart_context.py:

```text
def test_the_pins_of_the_unchanged_style_and_plain_script():
```

NEW, which replaces it:

```text
def test_the_pins_of_the_page_style_and_the_plain_script():
```

## Y. EDITS TO tests/service/test_svc_chart_shift.py (Task 3)

**Y1** (the comment above the pins).
OLD, which must occur exactly once in tests/service/test_svc_chart_shift.py:

```text
# The pins of this change, in one place. The plain and context script and style hashes are unchanged. The page of
# 12 months or fewer is byte-identical to the page before the windows were fetched (``SHORT_PAGE_HASHES``); a longer
```

NEW, which replaces it:

```text
# The pins of this change, in one place. The plain and context script hashes and the context style hash are unchanged
# (the plain style was re-pinned for the page shell, K203). The page of 12 months or fewer is pinned by
# ``SHORT_PAGE_HASHES`` and was byte-identical to the page before the windows were fetched; a longer
```

**Y2** (`SHORT_PAGE_HASHES`).
OLD, which must occur exactly once in tests/service/test_svc_chart_shift.py:

```text
SHORT_PAGE_HASHES = {
    0: "392938b186d333b1bd6fb186611a36f6c0db5cc17350f1f7d475649a08690873",
    1: "106262168626eda39e4d01dc5846139e947227b57da13e84f22e42eca987662e",
    4: "5b0ae71eb17ded0fb3730d5616b4320eb177ad1386bf26684f4b5a1bb020b046",
}
```

NEW, which replaces it:

```text
# Re-pinned for the page shell (K203, quick task 261214-sev): 0 was 392938b186d3...0873, 1 was 106262168626...662e and
# 4 was 5b0ae71eb17d...b046, the lazy pages 13 and 130 were 8c6530d23176...7e66 and 2e6e2e36a075...ba8d (plain) and
# dfd90b33cf74...dd81 and 4ce1a3efd081...c02a (two series), and STYLE was 6c041664efff...067a.
SHORT_PAGE_HASHES = {
    0: "5061b50853ded5f22fb92425cb8e1419e674d5dcebb2e7f02f023d423a38dac0",
    1: "6e115b0479a92f2ff71bd8d26364e34128501b255436feed0c84f4de03cb007e",
    4: "bb35488eb14a952953f46a78ee27edc6782681c4450647c80415718709bd3923",
}
```

**Y3** (`LAZY_PAGE_HASHES`, plain and two series).
OLD, which must occur exactly once in tests/service/test_svc_chart_shift.py:

```text
        13: "8c6530d231a66b487040ab84767a7b26d05619508ce15994e4b104cc090a7e66",
        130: "2e6e2e36a075cc88536bf47a90501b22647e7a174d687d9602de46352653ba8d",
    },
    "two": {
        13: "dfd90b33cf74c5c151f3cada007c052741f0bdbcead33f032c94e35b8bc5dd81",
        130: "4ce1a3efd08198ddc1b5619ecf2f0a0e6f8408fe249843fc358a5aaefd17c02a",
    },
```

NEW, which replaces it:

```text
        13: "21acc6f8d8e74bfb56ce333a67811d40cd067717dd73687423393ff6a3b78e9d",
        130: "f8e932b40191ea52c1c3a313dcc0ad8adf8efaec9a33558d5b186bec60da9533",
    },
    "two": {
        13: "65d2cf2547f9a1c229382b1af7da860af99be212f6c49092576c06a199578567",
        130: "724f9a599870c5dc1e8ef3136d8f9e0f822db0ea70cc2a9d0e9a12a48308a971",
    },
```

**Y4** (`STYLE_HASH`).
OLD, which must occur exactly once in tests/service/test_svc_chart_shift.py:

```text
STYLE_HASH = "6c041664efff8c6c0abe5c82c9d31fee6a8d246b5b506b3769a2e8d5f129067a"
```

NEW, which replaces it:

```text
STYLE_HASH = "b11e3f3737163c48e6f1ea89154615f289fc5ec3b8aceeb291405ddf353d9ffc"
```

**Y5** (a rename: the claim stays, the word "old" was no longer true of the page style).
OLD, which must occur exactly once in tests/service/test_svc_chart_shift.py:

```text
def test_the_old_script_and_style_variants_keep_their_head_bytes():
```

NEW, which replaces it:

```text
def test_the_page_style_is_pinned_and_the_other_style_and_script_variants_keep_their_head_bytes():
```

**Y6** (a rename: the claim stays, the word "old" was no longer true of the page style and the other variants).
OLD, which must occur exactly once in tests/service/test_svc_chart_shift.py:

```text
def test_the_new_style_and_script_are_pinned_and_the_old_ones_stay():
```

NEW, which replaces it:

```text
def test_the_new_style_and_script_are_pinned_and_the_other_variants_stay():
```

Pin printer (Task 3 step 1; write it to `${TMPDIR:-/tmp}/sev-pins.py` outside the repository and run it from the repository root with `.venv/bin/python -I "${TMPDIR:-/tmp}/sev-pins.py" "$PWD"` BEFORE the Task 3 edits, so the observed values come from the unedited test modules and the drafted source):
```python
import sys, hashlib
root = sys.argv[1]
sys.path[:0] = [f"{root}/{p}" for p in ("research/phase0", "research/phase1", "research/phase2", "tests/oracle", "src", "tests/service")]
import test_svc_chart_context as cx
import test_svc_chart_shift as sh
from gli import chart
def sha(t): return hashlib.sha256(t.encode()).hexdigest()
print("STYLE", sha(chart.STYLE))
print("CONTEXT_STYLE", sha(chart.CONTEXT_STYLE), "SHIFT_STYLE", sha(chart.SHIFT_STYLE), "LAZY_STYLE", sha(chart.LAZY_STYLE))
print("PLAIN_SCRIPT", sha(chart._script("n")), "CONTEXT_SCRIPT", sha(chart._script("n", context=True)), "LAZY_SCRIPT", sha(chart._script("n", lazy=True)))
print("context PAGE_HASHES")
for c in (1, 4, 13, 130, 0):
    print(" ", c, sha(cx.render(c)))
print("shift SHORT_PAGE_HASHES")
for c in (0, 1, 4):
    print(" ", c, sha(sh.render(c)), sha(sh.lazy_render(c)))
print("shift LAZY plain")
for c in (13, 130):
    print(" ", c, sha(sh.lazy_render(c)))
print("shift LAZY two")
for c in (13, 130):
    print(" ", c, sha(sh.lazy_render(c, context=sh.two_series())))
```

## T. TEST DISPOSITION (every existing test function that fails by design; `sev-red.txt` holds these 17 names, the names at HEAD)

Write the names to `${TMPDIR:-/tmp}/sev-red.txt` once, in Task 1 step 1, with:

```bash
printf '%s\n' test_a_change_that_lands_during_a_build_is_picked_up_by_the_next_request test_a_context_with_nothing_usable_leaves_the_page_unchanged test_a_hit_reads_no_operation_renders_nothing_and_draws_no_context_series test_a_series_with_no_span_at_all_has_no_button_no_layer_and_the_pinned_page test_hostile_keys_labels_and_citations_never_reach_the_page test_hostile_strings_on_a_long_history_appear_only_in_escaped_form test_legacy_ecb_key_in_a_caller_object_gives_the_pinned_page_bytes test_short_pages_have_no_window_no_shift_and_the_plain_bytes test_the_context_script_holds_no_series_key_and_keeps_its_pin test_the_lazy_page_with_two_series_has_the_pinned_bytes_and_the_head_max_wrapper test_the_lazy_page_without_context_has_the_pinned_bytes_and_the_head_max_wrapper test_the_new_style_and_script_are_pinned_and_the_old_ones_stay test_the_old_script_and_style_variants_keep_their_head_bytes test_the_page_shows_the_chart_the_freshness_table_and_the_standing_line test_the_pins_of_the_unchanged_style_and_plain_script test_without_context_the_lazy_page_has_the_pinned_bytes_and_the_head_wrappers test_without_context_the_page_equals_the_pinned_head_bytes | sort -u > "${TMPDIR:-/tmp}/sev-red.txt"
```

| # | File | Function (at HEAD) | Red at the end of | Why it fails by design | How its claim is kept |
|---|------|--------------------|-------------------|------------------------|-----------------------|
| 1 | `test_svc_chart_cache.py` | `test_a_hit_reads_no_operation_renders_nothing_and_draws_no_context_series` | Task 1 | counts three operation calls for the first request (history, status, methodology); the page now reads `latest` too | rewritten (C5): four calls and their names are asserted; a hit still reads no operation, renders nothing and draws no context series |
| 2 | `test_svc_chart_cache.py` | `test_a_change_that_lands_during_a_build_is_picked_up_by_the_next_request` | Task 1 | looks for the text `2026-12` before the Months heading of the first page; the header now carries the date of the last successful run (2026-12-08 in the stored world) | rewritten (C6): the first page does not hold the hero line of the new month, the second does, and the second equals a fresh page and differs from the first |
| 3 | `test_svc_chart_page.py` | `test_the_page_shows_the_chart_the_freshness_table_and_the_standing_line` | Task 1 | expects the old `<strong>value</strong>` | Q1: the value is looked up in its new element; every other assertion (the svg counts, the table rows, the standing line in its paragraph, the last run) is unchanged |
| 4 | `test_svc_chart_page.py` | `test_hostile_strings_on_a_long_history_appear_only_in_escaped_form` | Task 1 | expects the old `<strong>..</strong> · .. · ..` line | Q2: the same three hostile strings are expected escaped in the eyebrow, the value and the band chip; the axis, the other spans and the route replies are unchanged |
| 5 | `test_svc_chart_context.py` | `test_the_pins_of_the_unchanged_style_and_plain_script` | Task 1 | pins the old `STYLE` | X2 moves the pin; RENAMED `test_the_pins_of_the_page_style_and_the_plain_script` (X3) because the style is no longer unchanged; the plain script pin stays |
| 6 | `test_svc_chart_context.py` | `test_without_context_the_page_equals_the_pinned_head_bytes` (1, 4, 0) | Task 1 | pins the page text | X1: the page pins restate the new page; the claim (a missing or empty context gives the same bytes) is unchanged |
| 7 | `test_svc_chart_context.py` | `test_without_context_the_lazy_page_has_the_pinned_bytes_and_the_head_wrappers` (13, 130) | Task 1 | same page pins | X1; the head wrapper pins are untouched and still hold, which proves the chart section is byte for byte what it was |
| 8 | `test_svc_chart_context.py` | `test_a_context_with_nothing_usable_leaves_the_page_unchanged` (1, 4, 13, 130, 0) | Task 1 | same page pins | X1; the claim (an unusable context changes nothing) is unchanged |
| 9 | `test_svc_chart_context.py` | `test_a_series_with_no_span_at_all_has_no_button_no_layer_and_the_pinned_page` | Task 1 | same page pin | X1; the no-button and no-layer claims are unchanged |
| 10 | `test_svc_chart_context.py` | `test_hostile_keys_labels_and_citations_never_reach_the_page` | Task 1 | same page pin | X1; the hostile-text claims are unchanged |
| 11 | `test_svc_chart_context.py` | `test_legacy_ecb_key_in_a_caller_object_gives_the_pinned_page_bytes` | Task 1 | same page pins | X1; the legacy-key claim is unchanged |
| 12 | `test_svc_chart_context.py` | `test_the_context_script_holds_no_series_key_and_keeps_its_pin` | Task 1 | its last line pins `STYLE_HASH` | X2; the script has no series key, the context script and context style pins are unchanged |
| 13 | `test_svc_chart_shift.py` | `test_the_old_script_and_style_variants_keep_their_head_bytes` | Task 1 | pins the old `STYLE` | Y4 moves the pin; RENAMED `test_the_page_style_is_pinned_and_the_other_style_and_script_variants_keep_their_head_bytes` (Y5); the context style and the plain and context script pins stay |
| 14 | `test_svc_chart_shift.py` | `test_short_pages_have_no_window_no_shift_and_the_plain_bytes` (0, 1, 4) | Task 1 | pins the short page text | Y2; the no-window and no-shift claims are unchanged |
| 15 | `test_svc_chart_shift.py` | `test_the_lazy_page_without_context_has_the_pinned_bytes_and_the_head_max_wrapper` (13, 130) | Task 1 | pins the lazy page text | Y3; the head Max wrapper pin is unchanged and holds |
| 16 | `test_svc_chart_shift.py` | `test_the_lazy_page_with_two_series_has_the_pinned_bytes_and_the_head_max_wrapper` (13, 130) | Task 1 | pins the lazy page text with two series | Y3; the head Max wrapper pin is unchanged and holds |
| 17 | `test_svc_chart_shift.py` | `test_the_new_style_and_script_are_pinned_and_the_old_ones_stay` | Task 1 | pins the old `STYLE` | Y4; RENAMED `test_the_new_style_and_script_are_pinned_and_the_other_variants_stay` (Y6); the shift and lazy style pins, the lazy script pin and the other script pins are unchanged |

The failing functions found by the gate must be a subset of this table at every step: 17 at the end of Task 1 and of Task 2 (28 items: the parametrised ones fail in every case), none at the end of Task 3. Any failing function outside the table is a STOP: report its name and the assertion, change nothing more. The lazy, gzip, svg and store files pass at every step after the helpers are repaired (H1, G1, C1); before them 65 items fail on the unexpected shape of the expected page, which is why the helpers are applied in the same step as the source.

Unchanged tests that exercise the same code and stay green unedited (observed in planning): every lazy-route and stub-DOM test, the marker, overlay and hover tests of the page file, the budget test, `test_the_build_reads_only_tables_the_key_covers` and `test_the_key_queries_read_exactly_the_tables_they_declare` of the cache file (the new `latest` read stays inside the tables the key covers), the three CSP and nonce tests, the nothing-external tests (they now also cover the shell markup).

## M. MUTATION RUNNER AND ROWS (Task 2)

Write this file to `${TMPDIR:-/tmp}/sev-mutate.py` (outside the repository) and run it from the repository root. It edits `src/gli/chart.py` or `src/gli/pagecache.py` in place row by row, runs the named tests, restores the file after every row (also on error) and compares the sha256 of both files before and after. Each row's third and fourth strings are the OLD and NEW text; the first names it. A row passes when at least one test whose name contains one of the listed substrings fails. The run takes about 20 minutes.

```python
"""Mutation runner of quick 261214-sev (kept outside the repository): edits one source file in place per row, runs the
named tests, restores the file and checks its sha256 after every row.

Usage from the repository root:  .venv/bin/python -I "${TMPDIR:-/tmp}/sev-mutate.py" [M1 M2 ...]   (no argument: every row)
It prints and logs one line per row to ${TMPDIR:-/tmp}/sev-mutations.txt: the row, then the failed test names.
A row whose anchor does not occur exactly once is reported as ANCHOR COUNT and is a stop.
"""

from __future__ import annotations

import hashlib
import os
import subprocess
import sys
from pathlib import Path

CHART = Path("src/gli/chart.py")
CACHE = Path("src/gli/pagecache.py")
PY = ".venv/bin/python"
SHELL = "tests/service/test_svc_chart_shell.py"
CACHE_TESTS = "tests/service/test_svc_chart_cache.py"
PAGE_TESTS = "tests/service/test_svc_chart_page.py"
LOG = Path(os.environ.get("TMPDIR", "/tmp")) / "sev-mutations.txt"

# (row, file, old text, new text, [(test file, -k expression or "")], failing test-name substrings; one of them must fail)
MUTATIONS = [
    (
        "M1 the hero shows the oldest point",
        CHART,
        "last = None if history is None or not history.points else history.points[-1]",
        "last = None if history is None or not history.points else history.points[0]",
        [(SHELL, "")],
        ["test_the_served_page_is_the_shell", "test_the_hero_shows_the_newest_point"],
    ),
    (
        "M2 the neutral band is tinted",
        CHART,
        'return f" p{index}" if index in (0, 1, 3, 4) else ""',
        'return f" p{index}" if index in (0, 1, 2, 3, 4) else ""',
        [(SHELL, "")],
        ["test_the_band_chip_tone_follows"],
    ),
    (
        "M3 the band tone is chosen by the name Crunch and not by the place",
        CHART,
        "    index = list(names).index(band)\n",
        "    index = {'Crunch': 0, 'Tightening': 1, 'Expanding': 3, 'Abundant': 4}.get(band, 2)\n",
        [(SHELL, "")],
        ["test_the_band_chip_tone_follows"],
    ),
    (
        "M4 the meaning line has a fixed ten years",
        CHART,
        "HERO_MEANING.format(span=_span_words(window_months)[0])",
        'HERO_MEANING.format(span="the last ten years")',
        [(SHELL, "")],
        ["test_the_meaning_line_and_the_pillar_text"],
    ),
    (
        "M5 the pillar text has a fixed ten year",
        CHART,
        "window = _span_words(window_months)[1]",
        'window = "ten year"',
        [(SHELL, "")],
        ["test_the_meaning_line_and_the_pillar_text"],
    ),
    (
        "M6 an early reading of the hero month is shown",
        CHART,
        "item.ref_period <= last.ref_period",
        "item.ref_period < last.ref_period",
        [(SHELL, "")],
        ["test_the_served_page_is_the_shell", "test_a_flash_or_nowcast_of_the_hero_month"],
    ),
    (
        "M7 the nowcast is listed before the flash",
        CHART,
        '    ("flash", "Some inputs not yet published"),\n    ("nowcast", "Estimated from partial data"),\n',
        '    ("nowcast", "Estimated from partial data"),\n    ("flash", "Some inputs not yet published"),\n',
        [(SHELL, "")],
        ["test_the_early_readings_are_the_flash_then_the_nowcast"],
    ),
    (
        "M8 every early reading carries the degraded tag",
        CHART,
        "if item.degraded else \"\"",
        "if True else \"\"",
        [(SHELL, "")],
        ["test_the_early_readings_are_the_flash_then_the_nowcast", "test_the_served_page_is_the_shell"],
    ),
    (
        "M9 a missing latest view reads as no early reading",
        CHART,
        'f"Early readings {NOT_AVAILABLE}." if latest is None else EARLY_NONE',
        "EARLY_NONE",
        [(SHELL, "")],
        ["test_with_no_latest_view_the_early_readings"],
    ),
    (
        "M10 the hero drops the degraded tag",
        CHART,
        'if getattr(last, "degraded", False):',
        "if False:",
        [(SHELL, "")],
        ["test_the_hero_carries_the_back_test_and_degraded_flags", "test_the_served_page_is_the_shell"],
    ),
    (
        "M11 the hero drops the back-test tag",
        CHART,
        "    if last.backtest:\n",
        "    if False:\n",
        [(SHELL, "")],
        ["test_the_hero_carries_the_back_test_and_degraded_flags"],
    ),
    (
        "M12 a pillar bar is not clipped at the methodology clip",
        CHART,
        "steps = round(min(abs(pillar.z), clip) / clip * BAR_STEPS)",
        "steps = round(abs(pillar.z) / clip * BAR_STEPS)",
        [(SHELL, "")],
        ["test_a_pillar_bar_has_the_width_class"],
    ),
    (
        "M13 the bar sides are swapped",
        CHART,
        '"pos" if pillar.z > 0 else "neg"',
        '"neg" if pillar.z > 0 else "pos"',
        [(SHELL, "")],
        ["test_a_pillar_bar_has_the_width_class", "test_the_pillar_cards_are_those_of_the_print_the_hero_shows"],
    ),
    (
        "M14 the near rule is five tenths",
        CHART,
        "PILLAR_NEAR_TENTHS = 3 ",
        "PILLAR_NEAR_TENTHS = 5 ",
        [(SHELL, "")],
        ["test_a_pillar_line_gives_the_signed_score"],
    ),
    (
        "M15 the dollar phrases are swapped",
        CHART,
        '"a weaker dollar than usual", "a stronger dollar than usual"',
        '"a stronger dollar than usual", "a weaker dollar than usual"',
        [(SHELL, "")],
        ["test_a_pillar_line_gives_the_signed_score"],
    ),
    (
        "M16 the weight is not a percentage",
        CHART,
        "round(pillar.weight * 100)",
        "round(pillar.weight * 10)",
        [(SHELL, "")],
        ["test_a_pillar_card_gives_its_label_and_its_weight", "test_the_served_page_is_the_shell"],
    ),
    (
        "M17 the pillars are those of the first print that has any",
        CHART,
        "p.print_id == last.print_id and p.pillars",
        "p.pillars",
        [(SHELL, "")],
        ["test_the_pillar_cards_are_those_of_the_print_the_hero_shows", "test_when_the_pillars_of_the_hero_print_are_not_known"],
    ),
    (
        "M18 an overdue service reads healthy",
        CHART,
        'tone, text = ("late", f"Service overdue &middot; {since}") if deadman.overdue else ("ok", f"Service healthy &middot; {since}")',
        'tone, text = ("ok", f"Service healthy &middot; {since}")',
        [(SHELL, "")],
        ["test_the_health_line_follows_the_dead_man_state"],
    ),
    (
        "M19 the header prints the status clock",
        CHART,
        "since = f\"last successful run {_e(str(deadman.last_success_at)[:10])}\"",
        "since = f\"last successful run {_e(str(deadman.last_success_at)[:10])} {_e(status.now)}\"",
        [(SHELL, ""), (CACHE_TESTS, "test_the_page_is_built_once or test_the_status_clock")],
        ["test_the_header_prints_no_clock", "test_the_served_page_is_the_shell", "test_the_page_is_built_once", "test_the_status_clock"],
    ),
    (
        "M20 the last success date is not escaped",
        CHART,
        "since = f\"last successful run {_e(str(deadman.last_success_at)[:10])}\"",
        "since = f\"last successful run {str(deadman.last_success_at)[:10]}\"",
        [(SHELL, "")],
        ["test_a_hostile_last_success_date"],
    ),
    (
        "M21 the hero value is not escaped",
        CHART,
        '<span class="big">{_e(last.display)}</span>',
        '<span class="big">{last.display}</span>',
        [(SHELL, "")],
        ["test_hostile_strings_in_the_hero"],
    ),
    (
        "M22 an early value is not escaped",
        CHART,
        '<span class="rn">{_e(item.display)}</span>',
        '<span class="rn">{item.display}</span>',
        [(SHELL, "")],
        ["test_hostile_strings_in_the_hero"],
    ),
    (
        "M23 an unknown pillar id is not escaped",
        CHART,
        "PILLAR_TEXT.get(pillar.id, (_e(pillar.id), PILLAR_UP, PILLAR_DOWN))",
        "PILLAR_TEXT.get(pillar.id, (pillar.id, PILLAR_UP, PILLAR_DOWN))",
        [(SHELL, "")],
        ["test_a_pillar_of_an_unknown_id"],
    ),
    (
        "M24 the first footer line is dropped",
        CHART,
        '        f"<p>{FOOTER_LINE}</p>",\n',
        "",
        [(SHELL, "")],
        ["test_the_served_page_is_the_shell"],
    ),
    (
        "M25 the hover line comes before the chart",
        CHART,
        "        chart_block,\n        '<p id=\"hover\" class=\"muted\" aria-live=\"polite\">Hover the chart for a month.</p>',\n",
        "        '<p id=\"hover\" class=\"muted\" aria-live=\"polite\">Hover the chart for a month.</p>',\n        chart_block,\n",
        [(SHELL, "")],
        ["test_the_served_page_is_the_shell"],
    ),
    (
        "M26 the meaning line becomes a forecast",
        CHART,
        "It is a conditions gauge, not a forecast.",
        "It is a forecast of liquidity growth.",
        [(SHELL, "")],
        ["test_the_shell_wording_is_a_conditions_gauge", "test_the_served_page_is_the_shell"],
    ),
    (
        "M27 the dollar pillar is named by a trade name",
        CHART,
        '"Synthetic dollar index (inverted)"',
        '"DX" + "Y (inverted)"',
        [(SHELL, "")],
        ["test_the_shell_names_the_dollar_pillar", "test_the_served_page_is_the_shell"],
    ),
    (
        "M28 the last width class is missing",
        CHART,
        'for step in range(1, BAR_STEPS + 1))',
        'for step in range(1, BAR_STEPS))',
        [(SHELL, "")],
        ["test_the_bar_width_classes", "test_every_class_the_page_uses"],
    ),
    (
        "M29 the muted colour loses contrast",
        CHART,
        ".rs,.pw,.pt,.foot{color:#59607F}",
        ".rs,.pw,.pt,.foot{color:#8A90A8}",
        [(SHELL, "")],
        ["test_the_text_colours_of_the_shell"],
    ),
    (
        "M30 a grid column has a fixed minimum again",
        CHART,
        "minmax(min(var(--m),100%),1fr)",
        "minmax(var(--m),1fr)",
        [(SHELL, "")],
        ["test_the_shell_fits_a_phone"],
    ),
    (
        "M31 a style attribute in the markup",
        CHART,
        '<div class="bar" aria-hidden="true">{fill}</div>',
        '<div class="bar" aria-hidden="true" style="height:8px">{fill}</div>',
        [(PAGE_TESTS, "test_the_page_loads_nothing_external")],
        ["test_the_page_loads_nothing_external"],
    ),
    (
        "M32 the positive bar loses contrast",
        CHART,
        ".pos{left:50%;background:#1B8F62}",
        ".pos{left:50%;background:#1F9D6B}",
        [(SHELL, "")],
        ["test_the_bars_the_dots_and_the_focus_ring"],
    ),
    (
        "M33 a class of the markup has no rule",
        CHART,
        '<div class="health">',
        '<div class="healthy">',
        [(SHELL, "")],
        ["test_every_class_the_page_uses", "test_the_served_page_is_the_shell"],
    ),
    (
        "M34 the early readings never show",
        CHART,
        "    for kind, line in EARLY_KINDS:\n",
        "    for kind, line in ():\n",
        [(SHELL, ""), (CACHE_TESTS, "a_new_early_reading")],
        ["test_the_served_page_is_the_shell", "test_the_early_readings_are_the_flash", "test_a_changed_input_builds_a_new_page"],
    ),
    (
        "M35 the cache does not pass the latest view",
        CACHE,
        "            latest=latest,\n",
        "            latest=None,\n",
        [(CACHE_TESTS, "test_the_page_is_given or test_the_page_is_built_once or test_a_hit_reads")],
        ["test_the_page_is_given_the_latest_view", "test_the_page_is_built_once"],
    ),
    (
        "M36 the cache does not pass the clip",
        CACHE,
        "            clip=None if methodology is None else methodology.clip,\n",
        "            clip=None,\n",
        [(CACHE_TESTS, "test_the_page_is_given or test_the_page_is_built_once")],
        ["test_the_page_is_given_the_latest_view", "test_the_page_is_built_once"],
    ),
    (
        "M37 the cache does not pass the window",
        CACHE,
        "            window_months=None if methodology is None else methodology.window_months,\n",
        "            window_months=None,\n",
        [(CACHE_TESTS, "test_the_page_is_given or test_the_page_is_built_once")],
        ["test_the_page_is_given_the_latest_view", "test_the_page_is_built_once"],
    ),
    (
        "M38 a failed latest view is cached",
        CACHE,
        " or methodology is None or latest is None:",
        " or methodology is None:",
        [(CACHE_TESTS, "test_a_failed_latest_operation")],
        ["test_a_failed_latest_operation_leaves_the_rest_of_the_page_and_is_not_cached"],
    ),
]


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def failed_tests(selection: list[tuple[str, str]]) -> list[str]:
    names: list[str] = []
    for test_file, expr in selection:
        cmd = [PY, "-I", "-m", "pytest", "-q", "-p", "no:cacheprovider", "--tb=no", "-rf", test_file]
        if expr:
            cmd += ["-k", expr]
        out = subprocess.run(cmd, capture_output=True, text=True).stdout
        for line in out.splitlines():
            if line.startswith("FAILED "):
                names.append(line.split("::", 1)[1].split(" - ")[0])
    return names


def main() -> int:
    wanted = set(sys.argv[1:])
    before = {CHART: sha(CHART), CACHE: sha(CACHE)}
    bad = 0
    lines: list[str] = []
    for row, path, old, new, selection, substrings in MUTATIONS:
        key = row.split(" ", 1)[0]
        if wanted and key not in wanted:
            continue
        text = path.read_text(encoding="utf-8")
        if text.count(old) != 1:
            line = f"{row}: ANCHOR COUNT {text.count(old)}"
            bad += 1
        else:
            try:
                path.write_text(text.replace(old, new), encoding="utf-8")
                failed = failed_tests([(f, e) for f, e in selection])
            finally:
                path.write_text(text, encoding="utf-8")
            hit = [n for n in failed if any(s in n for s in substrings)]
            line = f"{row}: failed: {sorted(set(failed))}"
            if not hit:
                line = f"{row}: SURVIVED (expected one of {substrings}) failed: {sorted(set(failed))}"
                bad += 1
        print(line, flush=True)
        lines.append(line)
    LOG.write_text("\n".join(lines) + "\n", encoding="utf-8")
    after = {CHART: sha(CHART), CACHE: sha(CACHE)}
    if after != before:
        print("FILE NOT RESTORED", before, after)
        return 2
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
```

The rows and the tests that failed in planning (each row made at least one listed test fail; the full lists are in the log):

| Row | Test functions that failed in planning |
|-----|-----------------------------------------|
| M1 the hero shows the oldest point | `test_the_hero_shows_the_newest_point_and_names_its_month_and_kind`, `test_the_served_page_is_the_shell_of_the_design_filled_from_the_stored_world` |
| M2 the neutral band is tinted | `test_the_band_chip_tone_follows_the_place_of_the_band_in_the_methodology` |
| M3 the band tone is chosen by the name Crunch and not by the place | `test_the_band_chip_tone_follows_the_place_of_the_band_in_the_methodology` |
| M4 the meaning line has a fixed ten years | `test_the_meaning_line_and_the_pillar_text_take_the_years_from_the_methodology_window` |
| M5 the pillar text has a fixed ten year | `test_the_meaning_line_and_the_pillar_text_take_the_years_from_the_methodology_window` |
| M6 an early reading of the hero month is shown | `test_a_flash_or_nowcast_of_the_hero_month_or_an_older_one_is_not_shown`, `test_the_served_page_is_the_shell_of_the_design_filled_from_the_stored_world` |
| M7 the nowcast is listed before the flash | `test_the_early_readings_are_the_flash_then_the_nowcast_that_are_newer_than_the_hero`, `test_with_no_official_point_every_early_reading_is_shown` |
| M8 every early reading carries the degraded tag | `test_a_flash_or_nowcast_of_the_hero_month_or_an_older_one_is_not_shown`, `test_the_early_readings_are_the_flash_then_the_nowcast_that_are_newer_than_the_hero` |
| M9 a missing latest view reads as no early reading | `test_with_no_latest_view_the_early_readings_say_they_are_not_available` |
| M10 the hero drops the degraded tag | `test_the_hero_carries_the_back_test_and_degraded_flags_of_its_point`, `test_the_served_page_is_the_shell_of_the_design_filled_from_the_stored_world` |
| M11 the hero drops the back-test tag | `test_the_hero_carries_the_back_test_and_degraded_flags_of_its_point` |
| M12 a pillar bar is not clipped at the methodology clip | `test_a_pillar_bar_has_the_width_class_of_its_score_over_the_clip` |
| M13 the bar sides are swapped | `test_a_pillar_bar_has_the_width_class_of_its_score_over_the_clip`, `test_the_pillar_cards_are_those_of_the_print_the_hero_shows_found_by_its_print_id` |
| M14 the near rule is five tenths | `test_a_pillar_line_gives_the_signed_score_and_one_plain_phrase` |
| M15 the dollar phrases are swapped | `test_a_pillar_line_gives_the_signed_score_and_one_plain_phrase` |
| M16 the weight is not a percentage | `test_a_pillar_card_gives_its_label_and_its_weight_as_a_whole_percentage`, `test_the_served_page_is_the_shell_of_the_design_filled_from_the_stored_world` |
| M17 the pillars are those of the first print that has any | `test_the_pillar_cards_are_those_of_the_print_the_hero_shows_found_by_its_print_id`, `test_when_the_pillars_of_the_hero_print_are_not_known_one_note_says_so` |
| M18 an overdue service reads healthy | `test_the_health_line_follows_the_dead_man_state` |
| M19 the header prints the status clock | `test_a_hostile_last_success_date_is_escaped_and_cut_to_ten_characters`, `test_the_header_prints_no_clock_so_the_status_stamp_stays_the_only_one_on_the_page`, `test_the_health_line_follows_the_dead_man_state`, `test_the_page_is_built_once_and_every_later_request_is_a_hit_in_both_codings`, `test_the_served_page_is_the_shell_of_the_design_filled_from_the_stored_world`, `test_the_status_clock_is_the_clock_of_the_response_not_of_the_build` |
| M20 the last success date is not escaped | `test_a_hostile_last_success_date_is_escaped_and_cut_to_ten_characters` |
| M21 the hero value is not escaped | `test_hostile_strings_in_the_hero_and_the_early_readings_appear_only_in_escaped_form` |
| M22 an early value is not escaped | `test_hostile_strings_in_the_hero_and_the_early_readings_appear_only_in_escaped_form` |
| M23 an unknown pillar id is not escaped | `test_a_pillar_of_an_unknown_id_is_named_by_its_escaped_id_and_gets_the_plain_phrases` |
| M24 the first footer line is dropped | `test_the_served_page_is_the_shell_of_the_design_filled_from_the_stored_world` |
| M25 the hover line comes before the chart | `test_the_served_page_is_the_shell_of_the_design_filled_from_the_stored_world` |
| M26 the meaning line becomes a forecast | `test_the_served_page_is_the_shell_of_the_design_filled_from_the_stored_world`, `test_the_shell_wording_is_a_conditions_gauge_and_never_a_forecast` |
| M27 the dollar pillar is named by a trade name | `test_a_pillar_card_gives_its_label_and_its_weight_as_a_whole_percentage`, `test_the_served_page_is_the_shell_of_the_design_filled_from_the_stored_world`, `test_the_shell_names_the_dollar_pillar_the_synthetic_dollar_index_and_never_by_a_trade_name` |
| M28 the last width class is missing | `test_the_bar_width_classes_are_the_steps_of_one_half_of_the_bar` |
| M29 the muted colour loses contrast | `test_the_text_colours_of_the_shell_reach_the_contrast_of_four_and_a_half_to_one` |
| M30 a grid column has a fixed minimum again | `test_the_shell_fits_a_phone_it_wraps_its_grids_and_fixes_no_width_over_320_pixels` |
| M31 a style attribute in the markup | `test_the_page_loads_nothing_external_and_has_no_inline_handlers` |
| M32 the positive bar loses contrast | `test_the_bars_the_dots_and_the_focus_ring_reach_the_contrast_of_three_to_one` |
| M33 a class of the markup has no rule | `test_every_class_the_page_uses_outside_the_charts_has_a_rule_in_its_one_style`, `test_the_health_line_follows_the_dead_man_state`, `test_the_served_page_is_the_shell_of_the_design_filled_from_the_stored_world` |
| M34 the early readings never show | `test_a_changed_input_builds_a_new_page_that_equals_a_fresh_one`, `test_a_flash_or_nowcast_of_the_hero_month_or_an_older_one_is_not_shown`, `test_hostile_strings_in_the_hero_and_the_early_readings_appear_only_in_escaped_form`, `test_the_early_readings_are_the_flash_then_the_nowcast_that_are_newer_than_the_hero`, `test_the_served_page_is_the_shell_of_the_design_filled_from_the_stored_world`, `test_with_no_official_point_every_early_reading_is_shown` |
| M35 the cache does not pass the latest view | `test_a_hit_reads_no_operation_renders_nothing_and_draws_no_context_series`, `test_the_page_is_built_once_and_every_later_request_is_a_hit_in_both_codings`, `test_the_page_is_given_the_latest_view_and_the_clip_and_the_window_of_the_methodology` |
| M36 the cache does not pass the clip | `test_the_page_is_built_once_and_every_later_request_is_a_hit_in_both_codings`, `test_the_page_is_given_the_latest_view_and_the_clip_and_the_window_of_the_methodology` |
| M37 the cache does not pass the window | `test_the_page_is_built_once_and_every_later_request_is_a_hit_in_both_codings`, `test_the_page_is_given_the_latest_view_and_the_clip_and_the_window_of_the_methodology` |
| M38 a failed latest view is cached | `test_a_failed_latest_operation_leaves_the_rest_of_the_page_and_is_not_cached` |

## K. K ROWS (Task 3; outline, the executor writes the rows with its own printed values)

Append to `docs/DECISIONS.md`, after the last row (K202), one blank line, the heading `## 2026-12-14 — Frontend slice 1`, a blank line, the sentence `Rows K203 to K205 continue the numbering after K202. This heading is outside every phase lint.`, a blank line, the table header `| # | Decision | Reason |` with its separator `|---|---|---|`, and three rows of three cells, no pipe character inside a cell, the file ends with exactly one newline.

- K203, Decision and change (owner approval of 2026-12-14 to build the frontend from the design canvas, seed SEED-261214-frontend, plan 261214-sev): slice 1 of the frontend. State: the page at GET / is the shell of the canvas in its light theme (the header with the health line from `status.deadman`, the hero from the newest official point, the early readings and the pillar cards from the existing `latest` operation, the History card around the unchanged chart section, the footer with the canvas's two lines); the only backend change is that `pagecache.py` reads the existing operation `latest` and passes `latest`, `clip` and `window_months` to `page_html`; no new route; `api.py`, `svg.py` and every script and the three small styles are unchanged; the new `STYLE` (system font stack, classes for the canvas inline styles, 25 width classes, the bar green #1B8F62 instead of the canvas #1F9D6B for contrast); the budgets are not moved and the measured sizes are in K204. List the deviations from the canvas with their reasons: the hero eyebrow also carries the kind and the Back-test and Degraded tags; the chip tones follow the band's place and the stripe palette (Neutral is grey, the canvas mock shows green); the logo is the text GLI (no new svg); no relative age of the last run (cache and single clock); a flash or nowcast of the hero's month or older is hidden; the title and heading read Global Liquidity Index and History; the Months list, the hover line and the freshness table are kept as plain cards. State that 17 test functions were repaired with their claims kept and three renamed.
- K204, Record (quick 261214-sev): every value printed in the executor session with the command that printed it: the handshake values, the shas of the nine edited source and test files (before and after), the pins (old and new) of the context and shift files, the sizes printed by the budget test, the 38 mutation rows with the failing tests of each, the three renames (old to new), the counts of every command of the named gate; what was NOT run (the full suite, any browser, Tailscale Serve, the host, touch input, Python 3.14 and the Alpine image) and what is unverified.
- K205, Open for the owner, not decided here: (1) the browser checks listed in the success criteria; (2) the deviations above (kind and tags in the hero eyebrow, the grey Neutral chip, the text logo, the date instead of a relative age, the hidden superseded early readings, the headings); (3) `PILLAR_NEAR_TENTHS = 3` (a pillar score of 0.3 or less in size reads as close to its middle) and the wording of the pillar lines; (4) the thin headroom (the no-series gzipped page is 9,847 bytes against 10,000) and that slice 2 needs a budget decision; (5) the later slices listed in the seed card (the History card restyle with 44px targets and a full-width chart, the place of the Months list, hover line and freshness table, the logo icon, the dark theme left dormant).
</interfaces>
</context>

<tasks>

<task type="tracer" tdd="true">
  <name>Task 1: Tracer: the served page of the stored world as the shell of the design, from the cache read to the footer</name>
  <files>tests/service/test_svc_chart_shell.py, src/gli/chart.py, src/gli/pagecache.py, tests/service/svc_lazy.py, tests/service/test_svc_chart_gzip.py, tests/service/test_svc_chart_cache.py</files>
  <precondition>Handshake S1 to S4 of the interfaces passed, `git status --short` shows only planning files, and `node --version` prints a version.</precondition>
  <reversibility rating="costly">The markup and the style of the page and the reads of the page cache change and the pins of three other test files move later; all of it reverts with the commit, no data, stored chart, route, script or CSP is touched, and the three small page styles and the three scripts stay byte for byte.</reversibility>
  <read_first>src/gli/chart.py (the anchors of E1 to E8: the module docstring, `STYLE`, `_latest_section`, `_freshness_section`, `page_html`), src/gli/pagecache.py (`_inputs`, `_page`, `_build`), src/gli/readops.py (`PillarView`, `PrintView`, `LatestView`, `DeadmanView`), tests/service/svc_lazy.py (`page_of`), tests/service/test_svc_chart_cache.py and tests/service/test_svc_chart_gzip.py (`expected_page`), tests/service/test_svc_chart_page.py (the fixtures and the first test)</read_first>
  <behavior>
    - T1 test_the_served_page_is_the_shell_of_the_design_filled_from_the_stored_world: GET / of the stored combined world has the one h1 and the title Global Liquidity Index, the formula line, the healthy dot and line with the date of the last successful run from the status operation, the hero (eyebrow with month and kind, the 72px value from the newest official point, a band chip whose tone follows the band's place in the methodology, the Degraded tag because that print is degraded, the one line of meaning), exactly one early reading (the nowcast, because the flash is the hero's own month), three pillar cards (weights 40%, 35% and 25%, the design's three labels), the footer with the two lines and the standing line, the History heading before the span switcher before the hover line before the Months heading, two charts, one style and one script. Every expected value is read from the operations or written out in the test.
  </behavior>
  <action>
    This is the tracer: one slice (the page a reader opens) wired through every layer the plan changes, end to end: the cache's read of `latest`, the arguments of `page_html`, the new style, the header, hero, early-reading, History, pillar and footer markup, and the served bytes of the stored world. It is written for keeps: Tasks 2 and 3 build on it. The source is applied in one state because `STYLE` is rewritten as a whole and the markup of the page changes at once. Work in this order and do not skip the red step.

    Step 1, handshake and baselines. Run S1 to S7 of the interfaces. Write `git rev-parse HEAD` to `${TMPDIR:-/tmp}/sev-base.txt`. Write the 17 names of the disposition table to `${TMPDIR:-/tmp}/sev-red.txt` with the command of section T and check it has 17 lines. Run the baseline commands of the Task 3 named gate that print counts and keep the printed values in `${TMPDIR:-/tmp}/sev-baseline.txt`; every later gate compares with them.

    Step 2, red. Create `tests/service/test_svc_chart_shell.py` with the Write tool, exactly the text of L1 (the imports it needs, the fixtures, the four readers and the tracer test). Run the tracer test at the unedited source: it must fail (planning observed one failure, on the missing hero markup). A new test that passes here is wrong, not the source.

    Step 3, green. Apply E1 to E8 to src/gli/chart.py and P1 to P3 to src/gli/pagecache.py with the Edit tool, exactly, in order (per P1 to P11 of the objective: the data, the hero, the early readings, the health line, the pillar cards, the style, the structure). Do not run ruff format on any file; do not touch api.py, svg.py, readops.py, operations.py, models.py, the scripts or the three small page styles. Then apply H1, G1 and C1 to the three helpers that build the expected page (the same three arguments the cache passes).

    Step 4, check. The tracer test passes. Running the lazy, context, shift, page, gzip, cache and shell files now fails exactly the 17 functions of the table (28 items) and no other: any other failing function is a STOP, report its name and assertion. The six files hash to the drafted Task 1 values of section D, `STYLE` hashes to its drafted value and the three scripts and three small styles to the unchanged values, only chart.py and pagecache.py changed under src, ruff and mypy pass. If a hash differs while the tests pass, re-apply the block from the plan text and compare again; do not edit a pin to fit.

    The tree is intentionally red for the 17 functions of the table until Task 3 ends; do not commit now (P12).
  </action>
  <verify>
    <automated>.venv/bin/python -I -m pytest -q -p no:cacheprovider tests/service/test_svc_chart_shell.py -k "test_the_served_page_is_the_shell" 2>&1 | tail -1 | grep -o -E '^[0-9]+ passed' | grep -o -E '^[0-9]+'   # [HEAD=absent EXPECT==1] the tracer passes (at the unedited source it failed in planning); the value is empty when anything fails or the file is absent</automated>
    <automated>.venv/bin/python -I -m pytest -q -p no:cacheprovider tests/service/test_svc_chart_lazy.py tests/service/test_svc_chart_context.py tests/service/test_svc_chart_shift.py tests/service/test_svc_chart_page.py tests/service/test_svc_chart_gzip.py tests/service/test_svc_chart_cache.py tests/service/test_svc_chart_shell.py --tb=no -rfE | grep -E '^(FAILED|ERROR) ' | sed -E 's/^(FAILED|ERROR) //; s/ - .*//; s/\[.*$//' | awk -F'::' '{print $2}' | sort -u | comm -12 "${TMPDIR:-/tmp}/sev-red.txt" - | wc -l   # [HEAD=0 EXPECT==17] the functions of the table that fail at the end of Task 1 (2 cache, 2 page, 8 context, 5 shift)</automated>
    <automated>.venv/bin/python -I -m pytest -q -p no:cacheprovider tests/service/test_svc_chart_lazy.py tests/service/test_svc_chart_context.py tests/service/test_svc_chart_shift.py tests/service/test_svc_chart_page.py tests/service/test_svc_chart_gzip.py tests/service/test_svc_chart_cache.py tests/service/test_svc_chart_shell.py --tb=no -rfE | grep -E '^(FAILED|ERROR) ' | sed -E 's/^(FAILED|ERROR) //; s/ - .*//; s/\[.*$//' | awk -F'::' '{print $2}' | sort -u | comm -13 "${TMPDIR:-/tmp}/sev-red.txt" - | wc -l   # [HEAD=0 EXPECT==0 GUARD MUTATION: any failing function outside the table makes the count non-zero]</automated>
    <automated>printf '%s  %s\n' dc8c79bcb438bf0736c5ac71cd9e112e46012e87097044b343edd819ccbbc4d0 src/gli/chart.py aefe585ac94aa2ab5b0adfadec216345a8c801d1f7c25bc0616b48558bbd3460 src/gli/pagecache.py 144276b1186e5b84b79ba1478e682e9b16f467e53d38b1028ad776c926b0c957 tests/service/svc_lazy.py 696d553d7e8b9f41c50660c90f3190b771260566e8b04e9d61a6af128b11b1bd tests/service/test_svc_chart_gzip.py 392db2ce432cc82d9a619d60720e5f30ffb942f0e9edb08a16cbbff59bd0d9d0 tests/service/test_svc_chart_cache.py c2358bdc53d2312d6c7822299579864e56a94a9a5b342843e75cd290c14a19de tests/service/test_svc_chart_shell.py | sha256sum -c - | grep -c ': OK$'   # [HEAD=0 EXPECT==6 GUARD MUTATION: any byte of the six files that differs from the drafted Task 1 state drops the count]</automated>
    <automated>test "$(.venv/bin/python -I -c "import hashlib;from gli import chart;h=lambda t:hashlib.sha256(t.encode()).hexdigest();print(h(chart._script('n')),h(chart._script('n',context=True)),h(chart._script('n',lazy=True)),h(chart.CONTEXT_STYLE),h(chart.SHIFT_STYLE),h(chart.LAZY_STYLE),h(chart.STYLE))")" = "b15c70994d7fb8a7139475e94afba37cd8a7d294fccbd4ea2bad5874a1cc5f54 4bec74e04dcb67962e7f3fa7749988da5d5a3a225c4308a7ca15379590c733eb 3e92dc428b5fed1ba1f3f91a572b0e2607f1520c9e94664a703776a0007f9036 4daf71db91ba1dcbeb132c7ff73f9adf0dfda7cd198a7676695eab5b605d5e82 dfd10d7ee03caea1c71f1c69747516d4477e569313608f0e1b6d6ecd39b5fe62 d9c1f197ebe9520bf929d5183b060a3e3f1b4d8ce81454040013086aa18919e8 b11e3f3737163c48e6f1ea89154615f289fc5ec3b8aceeb291405ddf353d9ffc" && echo 1 || echo 0   # [HEAD=0 EXPECT==1 GUARD MUTATION: any edit of a script, of CONTEXT_STYLE, SHIFT_STYLE or LAZY_STYLE, or of the new STYLE makes the printed value 0] at HEAD only the last of the seven differs</automated>
    <automated>B=$(cat "${TMPDIR:-/tmp}/sev-base.txt") && out=$(git diff --name-only "$B" -- src) && printf '%s\n' "$out" | grep -v -E '^src/gli/(chart|pagecache)\.py$' | sed '/^$/d' | wc -l   # [HEAD=0 EXPECT==0 GUARD MUTATION: any changed source file other than chart.py and pagecache.py makes the count non-zero] api.py, svg.py and the operations included</automated>
    <automated>printf '%s  %s\n' 50b5347f35c33c048e02e0c56d9eabe2c5c85574e80517a98cc04e43409524c8 src/gli/api.py 646de97a9771b6c0005e15ae88bbaaa97fb77d3b2f3b07d8d00596c630af3dbe src/gli/readops.py 0953e8a886cbdc71cc9579de1692bf0d6ef38c6c229acc0f6aacd1685a2be594 src/gli/models.py | sha256sum -c - | grep -c ': OK$'   # [HEAD=3 EXPECT==3 GUARD MUTATION: any edit of api.py, readops.py or models.py drops the count] no new route and no operation or model change</automated>
    <automated>printf '%s  %s\n' 462f7fd94ec0d132e41c042bbdc2203f5beaef6d403ac33836965239d8a4e826 src/gli/svg.py 71f6e814b839fcb9f0181b2f23e20f7107da728141d14e242682bd91fed36e59 src/gli/connectors/fred.py 5fa61a0183de9805d5b2d0e0d7d92603436fc71d74d0b15eeea5e91cb6d30b39 src/gli/connectors/__init__.py c06efd13f952bf426822e1f91ed6b83b36146f40b5ce11b5774dc1a862c9eb26 src/gli/store/schema.py 00a25827b3dfe0ac5af38593fe064430b4b1d847861f0fd69c7c37e0f3e7a65d src/gli/store/db.py 1135de58e9f4f7a1fb3a2baa2cc8c9d525dc60402150423dbc5d6b9d020bafa9 src/gli/store/integrity.py 1d83493a37a968b12d1602f75d368ff06c1709ecc4d61bf17485e4dd082c509c src/gli/verify.py 41deb171dafc13d93690885842bb60849ac877292879ac191ddf5f5506499f5e src/gli/operations.py 0da01c3f5afd321ebad948d037265889004d94bb20a31dff16fcc0af89301519 src/gli/prints.py 34b6ee610e22b419e111ff72b969673cda3795ddd599c564a5ea5c5ed2c2dd9d src/gli/connectors/base.py e6b1104bba0051e832010c5b447cfaa6ec0c94a9e9e3fac282519b18907ba028 src/gli/httpclient.py c1d91aa87f45d57acbfb1fd61e3dc372541fb2a136bfd950d96efae41f62acff src/gli/context/store.py 28e9a8029e0d64d60ff0e41bf9e5255f68fb9074d7eda0d4d11f292f5b2b0033 src/gli/context/fred_context.py befb6ea77d2f82cae22688599562fee36541395e7d2a926b1b7963e532e9656e src/gli/config.py d1f29ecb893e0b32be0496582b63b96d07da5949f10901a08e43be6e9b06512f src/gli/runner.py 829914ba3fa4d4a5000bc2773fc91bd2c99202f8d333775ccc36797a1ceaec8f src/gli/connectors/ecb.py 46455f456264af931e24286f3458cb4507df490d50e76a31dca8944a66b30f7c src/gli/connectors/parsers.py 3fa2b5043c813be0c4efd4c6c05ce1478ef440878880786bdc9c396f7675c6fa src/gli/context/view.py 8a949d8ea3ae5dc964428c5343000d794ede8096470bc3f1729eb3161c15c37e src/gli/context/refresh.py 04a1e0101c6992919b7ba2707358596dcf8b4e3a0e379e261f04976455e8a624 src/gli/context/yahoo_context.py | sha256sum -c - | grep -c ': OK$'   # [HEAD=20 EXPECT==20 GUARD MUTATION: any edit to svg.py or to one of the 19 other pinned files drops the count] svg.py and 19 more are untouched</automated>
    <automated>.venv/bin/ruff check src tests/service >/dev/null 2>&1; echo $?   # [HEAD=0 EXPECT==0 GUARD MUTATION: a lint error in any file under src or tests/service makes the value 1] ruff check only: never ruff format (the repository is not format-clean at HEAD)</automated>
    <automated>.venv/bin/mypy >/dev/null 2>&1; echo $?   # [HEAD=0 EXPECT==0 GUARD MUTATION: a type error in any checked file makes the value 1] 69 source files at HEAD</automated>
    <automated>cat src/gli/chart.py src/gli/pagecache.py tests/service/svc_lazy.py tests/service/test_svc_chart_shell.py tests/service/test_svc_chart_cache.py tests/service/test_svc_chart_gzip.py | grep -c -i -E 'dx[y]|usd[x]'   # [HEAD=0 EXPECT==0 GUARD MUTATION: writing either trademarked dollar-index name in these files makes the count non-zero (D8)]</automated>
    <automated>(cd methodology && sha256sum -c gli-v1.0.toml.sha256 | grep -c ': OK$')   # [HEAD=1 EXPECT==1 GUARD MUTATION: any edit of the frozen methodology file drops the count]</automated>
  </verify>
  <done>The page at GET / of the stored world is the shell of the design: the header with the health line, the hero with the value, the band chip and the Degraded tag, the one early reading, the three pillar cards, the History card around the unchanged chart section and the two-line footer; the cache reads `latest`; the tracer test passed after failing at HEAD; the failing set across the seven chart files is exactly the 17 functions of the table; the six files hash to their drafted Task 1 state; the scripts and the three small styles are unchanged; api.py, svg.py and the other pinned files are untouched; nothing is committed.</done>
</task>

<task type="auto" tdd="true">
  <name>Task 2: Expansion: the other shell tests, the two new cache tests and 38 mutation rows</name>
  <files>tests/service/test_svc_chart_shell.py, tests/service/test_svc_chart_cache.py</files>
  <precondition>Task 1 is done: the tracer test passes, `${TMPDIR:-/tmp}/sev-red.txt` and `${TMPDIR:-/tmp}/sev-base.txt` exist, and chart.py hashes to the drafted value.</precondition>
  <reversibility rating="reversible">Tests only; the mutation rows edit chart.py and pagecache.py in place and restore them from a recorded sha256.</reversibility>
  <read_first>tests/service/test_svc_chart_shell.py (the tracer and the four readers), tests/service/test_svc_chart_cache.py (`make_ops`, `fetch`, `writer`, `add_print`, `changes`, `test_a_failed_operation_degrades_the_page_as_before_and_is_not_cached`), src/gli/chart.py (the shell block E4), tests/service/test_svc_chart_context.py (`fake_history`, for the shape of the stand-in objects)</read_first>
  <behavior>
    - The hero: the flags of the point (back-test and degraded, four combinations; no degraded attribute means no tag), the newest point is shown, hostile strings are escaped everywhere, the tone follows the band's place in the methodology (not its name), the years come from the methodology window (120, 60, 24, 132, 90 months, none), the empty and missing cases.
    - The early readings: flash then nowcast, only newer than the hero, the Degraded tag by flag, none open, no official point, no `latest` view.
    - The pillar cards: the bar class by score over the clip (18 cases including the cap, the sign, tiny scores, a missing, zero, negative, infinite or not-a-number clip or score), the line by score (15 cases: sign, the close-to rule at 0.3, rounding at 0.34 and 0.36, the dollar phrases, a missing score), the label and the whole-percentage weight, an unknown escaped id, the print found by print id, the three cases with no pillars, no history.
    - The header and the rules: the five health states, a hostile date, no clock in the header; the wording lint; the dollar pillar named without a trade name; every class has a rule; the 25 width classes; the contrast of 27 text pairs at 4.5 and of the bars, dots and ring at 3; the phone rules.
    - The cache: a new early reading changes the cached page and equals a fresh build; a failed `latest` leaves the rest of the page and is not cached; the page is given the view, the clip and the window of the methodology.
  </behavior>
  <action>
    Step 1, edits. Apply L2a and L2b to tests/service/test_svc_chart_shell.py and C2, C3 and C4 to tests/service/test_svc_chart_cache.py with the Edit tool, exactly. Check that `grep -c '^def test_'` gives 29 for the shell file and 27 for the cache file (25 at HEAD). Every expected value in a new test is written out in the test, read from an operation or computed by the test's own formula (the contrast formula and the colours read from the style), never taken from the page code under test.

    Step 2, run. The shell file passes with 69 items. The cache file has 36 items: 34 pass and the two functions of the table (C5 and C6 of Task 3) still fail. If a new test fails because the drafted behaviour and the drafted test disagree, stop and report the failing assertion; do not patch either to fit.

    Step 3, mutation rows. Record `sha256sum src/gli/chart.py src/gli/pagecache.py` in `${TMPDIR:-/tmp}/sev-src-sha.txt` (sha256sum format). Write the runner of section M to `${TMPDIR:-/tmp}/sev-mutate.py` and run it from the repository root for every row (about 20 minutes). The runner writes `${TMPDIR:-/tmp}/sev-mutations.txt`, one line per row with the failed test names; every one of the 38 rows must show at least one failed test of its list and both source files must hash to the recorded values afterwards. A surviving row is a defect of the tests: strengthen the test and rerun the whole row, never weaken the row or the source.

    Step 4, sizes. Run the budget test of the lazy file with `-s` once and keep the printed page sizes (plain, gzipped, growth per month, largest window) for K204; compare them with the planning values of P10. The budget constants are not changed. If any observed size is at or above its ceiling, stop and report instead of raising anything; if the headroom of any page size is below 3 per cent report it in K205 (planning: the no-series gzipped page has 1.5 per cent).

    Step 5, check. The failing set of the seven chart files is exactly the 17 functions of the table, ruff and mypy pass, the source files are as after Task 1, and nothing is committed.
  </action>
  <verify>
    <automated>.venv/bin/python -I -m pytest -q -p no:cacheprovider tests/service/test_svc_chart_shell.py 2>&1 | tail -1 | grep -o -E '^[0-9]+ passed' | grep -o -E '^[0-9]+'   # [HEAD=absent EXPECT==69] every item of the shell file passes (29 functions)</automated>
    <automated>grep -c '^def test_' tests/service/test_svc_chart_shell.py tests/service/test_svc_chart_cache.py | tr '\n' ' '   # [HEAD=error:2 EXPECT=="tests/service/test_svc_chart_shell.py:29 tests/service/test_svc_chart_cache.py:27 "] 29 shell functions; 27 cache functions (25 at HEAD, 2 new)</automated>
    <automated>.venv/bin/python -I -m pytest -q -p no:cacheprovider tests/service/test_svc_chart_cache.py --tb=no 2>&1 | tail -1 | grep -o -E '^[0-9]+ failed, [0-9]+ passed'   # [HEAD=error:1 EXPECT=="2 failed, 34 passed"] the two functions of the table still fail; the three new items and the 31 others pass</automated>
    <automated>printf '%s  %s\n' dc8c79bcb438bf0736c5ac71cd9e112e46012e87097044b343edd819ccbbc4d0 src/gli/chart.py aefe585ac94aa2ab5b0adfadec216345a8c801d1f7c25bc0616b48558bbd3460 src/gli/pagecache.py 8009a0164c17df74f781019652699e47f1026093365a6e4a1c043dea9c34ff0e tests/service/test_svc_chart_shell.py d6691628150fe1d8d91b6bc801b91fa74dd36aec49cacca0dcefa3a27a36b752 tests/service/test_svc_chart_cache.py | sha256sum -c - | grep -c ': OK$'   # [HEAD=0 EXPECT==4 GUARD MUTATION: any byte of the four files that differs from the drafted Task 2 state drops the count]</automated>
    <automated>sha256sum -c "${TMPDIR:-/tmp}/sev-src-sha.txt" | grep -c ': OK$'   # [HEAD=error:2 EXPECT==2 GUARD MUTATION: leaving any mutation in chart.py or pagecache.py drops the count] both files are back to their Task 2 values after the mutation rows</automated>
    <automated>grep -c -F " failed: ['" "${TMPDIR:-/tmp}/sev-mutations.txt"   # [HEAD=error:2 EXPECT==38 GUARD MUTATION: a row with an empty failed list, a SURVIVED line or an ANCHOR COUNT line lowers the count] every mutation row made at least one named test fail</automated>
    <automated>.venv/bin/python -I -m pytest -q -p no:cacheprovider tests/service/test_svc_chart_lazy.py tests/service/test_svc_chart_context.py tests/service/test_svc_chart_shift.py tests/service/test_svc_chart_page.py tests/service/test_svc_chart_gzip.py tests/service/test_svc_chart_cache.py tests/service/test_svc_chart_shell.py --tb=no -rfE | grep -E '^(FAILED|ERROR) ' | sed -E 's/^(FAILED|ERROR) //; s/ - .*//; s/\[.*$//' | awk -F'::' '{print $2}' | sort -u | comm -12 "${TMPDIR:-/tmp}/sev-red.txt" - | wc -l   # [HEAD=0 EXPECT==17] the same 17 functions still fail</automated>
    <automated>.venv/bin/python -I -m pytest -q -p no:cacheprovider tests/service/test_svc_chart_lazy.py tests/service/test_svc_chart_context.py tests/service/test_svc_chart_shift.py tests/service/test_svc_chart_page.py tests/service/test_svc_chart_gzip.py tests/service/test_svc_chart_cache.py tests/service/test_svc_chart_shell.py --tb=no -rfE | grep -E '^(FAILED|ERROR) ' | sed -E 's/^(FAILED|ERROR) //; s/ - .*//; s/\[.*$//' | awk -F'::' '{print $2}' | sort -u | comm -13 "${TMPDIR:-/tmp}/sev-red.txt" - | wc -l   # [HEAD=0 EXPECT==0 GUARD MUTATION: any failing function outside the table makes the count non-zero]</automated>
    <automated>.venv/bin/python -I -m pytest -q -p no:cacheprovider -s tests/service/test_svc_chart_lazy.py -k "budgets_of_the_page" 2>&1 | grep -E "^page 154|^page 310|^growth|^largest|passed"   # a measurement and a gate: the test asserts every ceiling; record the printed sizes for K204 (planning: 35,948 and 10,142; 34,622 and 9,847; 42,859 and 12,244; 44.3 and 13.5; 11,151 and 3,327)</automated>
    <automated>test "$(.venv/bin/python -I -c "import hashlib;from gli import chart;h=lambda t:hashlib.sha256(t.encode()).hexdigest();print(h(chart._script('n')),h(chart._script('n',context=True)),h(chart._script('n',lazy=True)),h(chart.CONTEXT_STYLE),h(chart.SHIFT_STYLE),h(chart.LAZY_STYLE),h(chart.STYLE))")" = "b15c70994d7fb8a7139475e94afba37cd8a7d294fccbd4ea2bad5874a1cc5f54 4bec74e04dcb67962e7f3fa7749988da5d5a3a225c4308a7ca15379590c733eb 3e92dc428b5fed1ba1f3f91a572b0e2607f1520c9e94664a703776a0007f9036 4daf71db91ba1dcbeb132c7ff73f9adf0dfda7cd198a7676695eab5b605d5e82 dfd10d7ee03caea1c71f1c69747516d4477e569313608f0e1b6d6ecd39b5fe62 d9c1f197ebe9520bf929d5183b060a3e3f1b4d8ce81454040013086aa18919e8 b11e3f3737163c48e6f1ea89154615f289fc5ec3b8aceeb291405ddf353d9ffc" && echo 1 || echo 0   # [HEAD=0 EXPECT==1 GUARD MUTATION: any edit of a script, of CONTEXT_STYLE, SHIFT_STYLE or LAZY_STYLE, or of the new STYLE makes the printed value 0]</automated>
    <automated>B=$(cat "${TMPDIR:-/tmp}/sev-base.txt") && out=$(git diff --name-only "$B" -- src) && printf '%s\n' "$out" | grep -v -E '^src/gli/(chart|pagecache)\.py$' | sed '/^$/d' | wc -l   # [HEAD=0 EXPECT==0 GUARD MUTATION: any changed source file other than chart.py and pagecache.py makes the count non-zero]</automated>
    <automated>.venv/bin/ruff check src tests/service >/dev/null 2>&1; echo $?   # [HEAD=0 EXPECT==0 GUARD MUTATION: a lint error in any file under src or tests/service makes the value 1] ruff check only: never ruff format</automated>
    <automated>.venv/bin/mypy >/dev/null 2>&1; echo $?   # [HEAD=0 EXPECT==0 GUARD MUTATION: a type error in any checked file makes the value 1] 69 source files at HEAD</automated>
    <automated>cat src/gli/chart.py src/gli/pagecache.py tests/service/test_svc_chart_shell.py tests/service/test_svc_chart_cache.py | grep -c -i -E 'dx[y]|usd[x]'   # [HEAD=0 EXPECT==0 GUARD MUTATION: writing either trademarked dollar-index name in these files makes the count non-zero (D8)]</automated>
    <automated>grep -c -E '^(import|from) test_' tests/service/test_svc_chart_shell.py tests/service/test_svc_chart_cache.py | grep -c -v ':0$'   # [HEAD=0 EXPECT==0 GUARD MUTATION: importing another test module from either file makes the count non-zero]</automated>
  </verify>
  <done>The 28 other shell tests and the two new cache tests pass (69 and 36 items, the two repair functions of the cache file still red), each of the 38 mutation rows made a named test fail and both sources were restored to their recorded hashes, the sizes are measured and inside the unchanged budgets, the failing set across the seven chart files is still exactly the 17 functions of the table, and nothing is committed.</done>
</task>

<task type="auto">
  <name>Task 3: Repair the 17 functions and the pins, record K203 to K205, run the named gate and commit</name>
  <files>tests/service/test_svc_chart_cache.py, tests/service/test_svc_chart_page.py, tests/service/test_svc_chart_context.py, tests/service/test_svc_chart_shift.py, docs/DECISIONS.md</files>
  <precondition>Task 2 is done: the shell file passes, the failing set of the seven chart files is exactly the 17 functions of the table, and both sources hash to their drafted values.</precondition>
  <reversibility rating="reversible">Pins, two rewritten assertions and three renames in four test files, and one appended section of three rows; both revert with the commits.</reversibility>
  <read_first>tests/service/test_svc_chart_context.py (`PAGE_HASHES`, `STYLE_HASH`, the first pin test), tests/service/test_svc_chart_shift.py (the pin constants, `SHORT_PAGE_HASHES`, `LAZY_PAGE_HASHES`, the two style tests), tests/service/test_svc_chart_page.py (the two tests of Q1 and Q2), tests/service/test_svc_chart_cache.py (the two tests of C5 and C6), docs/DECISIONS.md (the heading and rows K200 to K202 for tone, shape and the K-row lint), the observed output of Tasks 1 and 2</read_first>
  <action>
    Step 1, derive the pins. Write the pin printer of section Y to `${TMPDIR:-/tmp}/sev-pins.py` and run it from the repository root before any edit of Task 3. Compare each printed value with the drafted `+` value of X1, X2, Y2, Y3 and Y4 (they must be equal, the tree being the drafted tree) and with the drafted script and style hashes; a difference is a stop: report both values and change nothing.

    Step 2, edit. Apply C5 and C6 to the cache file, Q1 and Q2 to the page file, X1 to X3 to the context file and Y1 to Y6 to the shift file with the Edit tool, exactly (they move pinned values, restate two assertions and rename three functions; each pin carries the K203 reason). Run each file after its edits. Then run all eight chart test files and the shell file: nothing fails. Check that the five files hash to their drafted final values. Do not run ruff format.

    Step 3, first commit. When every chart file passes, make the first commit with plain git: `src/gli/chart.py`, `src/gli/pagecache.py`, `tests/service/svc_lazy.py`, `tests/service/test_svc_chart_shell.py`, `tests/service/test_svc_chart_cache.py`, `tests/service/test_svc_chart_gzip.py`, `tests/service/test_svc_chart_page.py`, `tests/service/test_svc_chart_context.py`, `tests/service/test_svc_chart_shift.py`; message `feat(chart): serve the page as the design shell, slice 1 (quick-261214-sev)` with the trailer lines of the session. Do not add any other file.

    Step 4, records. Append the section of the K ROWS outline (section K) to docs/DECISIONS.md: the heading, the sentence, the table header and separator, and rows K203, K204 and K205. Write only what was run: every count, size and hash in K204 is the value printed in the executor session with the command that printed it; what was not run is said as not run and what is unverified is called unverified. Do not use the two trademarked dollar-index names (D8), do not edit or renumber any existing row, and keep the file ending with exactly one newline.

    Step 5, the named gate. Run every command of the verify list below in full and record each printed result in K204 before finishing the file. The full suite is not run by the executor (the orchestrator runs it, with the scrub of the fixture roots). Make the second commit: `docs/DECISIONS.md` and the seed card `.planning/seeds/SEED-261214-frontend-implement-the-design-canvas-frontend.md`, message `docs(quick-261214-sev): record K203 to K205, frontend slice 1` with the trailer lines. Write the summary to the path of the output section.
  </action>
  <verify>
    <automated>.venv/bin/python -I -m pytest -q -p no:cacheprovider tests/service/test_svc_chart_lazy.py tests/service/test_svc_chart_gzip.py tests/service/test_svc_chart_cache.py 2>&1 | tail -1 | grep -o -E '^[0-9]+ passed' | grep -o -E '^[0-9]+'   # [HEAD=104 EXPECT==107] the lazy file (43 items), the gzip file (28) and the cache file (36) all pass</automated>
    <automated>.venv/bin/python -I -m pytest -q -p no:cacheprovider tests/service/test_svc_chart_page.py tests/service/test_svc_chart_context.py tests/service/test_svc_chart_shift.py 2>&1 | tail -1 | grep -o -E '^[0-9]+ passed' | grep -o -E '^[0-9]+'   # [HEAD=254 EXPECT==254 GUARD MUTATION: a failing or erroring test in the three files makes the value empty] page, context and shift after the pins moved, 1 skipped as at HEAD (255 collected)</automated>
    <automated>.venv/bin/python -I -m pytest -q -p no:cacheprovider tests/service/test_svc_chart_shell.py 2>&1 | tail -1 | grep -o -E '^[0-9]+ passed' | grep -o -E '^[0-9]+'   # [HEAD=absent EXPECT==69 GUARD MUTATION: a failing test in the shell file makes the value empty]</automated>
    <automated>.venv/bin/python -I -m pytest -q -p no:cacheprovider tests/service/test_svc_chart_svg.py tests/service/test_svc_chart_store.py 2>&1 | tail -1 | grep -o -E '^[0-9]+ passed' | grep -o -E '^[0-9]+'   # [HEAD=43 EXPECT==43 GUARD MUTATION: a failing test in the two unedited files makes the value empty] svg (33) and store (10)</automated>
    <automated>printf '%s  %s\n' dc8c79bcb438bf0736c5ac71cd9e112e46012e87097044b343edd819ccbbc4d0 src/gli/chart.py aefe585ac94aa2ab5b0adfadec216345a8c801d1f7c25bc0616b48558bbd3460 src/gli/pagecache.py 144276b1186e5b84b79ba1478e682e9b16f467e53d38b1028ad776c926b0c957 tests/service/svc_lazy.py 8009a0164c17df74f781019652699e47f1026093365a6e4a1c043dea9c34ff0e tests/service/test_svc_chart_shell.py 0edf8a53e5fa36ed3ba67e5a6871cb51c6f8e35a4e35691b25e36c3da8f469ea tests/service/test_svc_chart_cache.py 696d553d7e8b9f41c50660c90f3190b771260566e8b04e9d61a6af128b11b1bd tests/service/test_svc_chart_gzip.py 59209f0eac4a5acb95051793ee74607032c0e17f12c2f45cd58fa6c28f0a80b7 tests/service/test_svc_chart_page.py 18b10ae1ecaac25eaed1c71a8264e69dd83ade6db423d3f9052364b498e7b966 tests/service/test_svc_chart_context.py af00f8bd6fbc2fe353e6b6ce05db1ff3bf45b1053fab3a7337c6bbd99aabbadd tests/service/test_svc_chart_shift.py | sha256sum -c - | grep -c ': OK$'   # [HEAD=0 EXPECT==9 GUARD MUTATION: any byte of the nine edited files that differs from the drafted final state drops the count]</automated>
    <automated>.venv/bin/python -I -m pytest -q -p no:cacheprovider tests/service/test_svc_guards.py tests/service/test_svc_contract_surfaces.py tests/service/test_svc_schema_parity.py tests/service/test_svc_phase5_gate.py tests/service/test_svc_docs_commands.py tests/service/test_svc_settings_p5.py 2>&1 | tail -1 | grep -o -E '^[0-9]+ passed' | grep -o -E '^[0-9]+'   # [HEAD=217 EXPECT>=217 GUARD MUTATION: a failing test in these files makes the value empty] guard, contract surface, schema parity, phase 5 gate, docs and settings</automated>
    <automated>.venv/bin/python -I -m pytest -q -p no:cacheprovider research/phase2/tests/test_guards_phase3.py research/phase0/tests/test_no_returns_data.py research/phase1/tests/test_guards_phase1.py 2>&1 | tail -1 | grep -o -E '^[0-9]+ passed' | grep -o -E '^[0-9]+'   # [HEAD=55 EXPECT==55 GUARD MUTATION: a failing guard makes the value empty] the equity-id and closed-root guards</automated>
    <automated>.venv/bin/python -I -m pytest -q -p no:cacheprovider -m "not slow" -k "decision or phase_gate or docs" 2>&1 | tail -1 | grep -o -E '^[0-9]+ passed' | grep -o -E '^[0-9]+'   # [HEAD=239 EXPECT>=239 GUARD MUTATION: a failing test in the selection makes the value empty] the decision selection (239 passed at HEAD)</automated>
    <automated>.venv/bin/ruff check src tests/service >/dev/null 2>&1; echo $?   # [HEAD=0 EXPECT==0 GUARD MUTATION: a lint error in any file under src or tests/service makes the value 1] ruff check only: never ruff format (the repository is not format-clean at HEAD)</automated>
    <automated>.venv/bin/mypy >/dev/null 2>&1; echo $?   # [HEAD=0 EXPECT==0 GUARD MUTATION: a type error in any checked file makes the value 1] 69 source files at HEAD</automated>
    <automated>.venv/bin/python -I research/phase0/scrub_check.py --tokens-only src/gli | grep -c ', 0 hits'   # [HEAD=1 EXPECT==1 GUARD MUTATION: a hit in a scanned file makes the count 0] the token scrub</automated>
    <automated>.venv/bin/python -I research/phase0/scrub_check.py | grep -c '^ALLOWED'   # [HEAD=1835 EXPECT==1835 GUARD MUTATION: a new allow-list entry or a new un-allowlisted match changes the count or adds a HIT line] the allow-list is unchanged</automated>
    <automated>.venv/bin/python -I research/phase0/scrub_check.py | grep -c -E '^(HIT|BAD-ALLOWLIST)'   # [HEAD=0 EXPECT==0 GUARD MUTATION: a secret-shaped literal in a scanned file, or a stale allow-list entry, makes the count non-zero]</automated>
    <automated>printf '%s  %s\n' 462f7fd94ec0d132e41c042bbdc2203f5beaef6d403ac33836965239d8a4e826 src/gli/svg.py 71f6e814b839fcb9f0181b2f23e20f7107da728141d14e242682bd91fed36e59 src/gli/connectors/fred.py 5fa61a0183de9805d5b2d0e0d7d92603436fc71d74d0b15eeea5e91cb6d30b39 src/gli/connectors/__init__.py c06efd13f952bf426822e1f91ed6b83b36146f40b5ce11b5774dc1a862c9eb26 src/gli/store/schema.py 00a25827b3dfe0ac5af38593fe064430b4b1d847861f0fd69c7c37e0f3e7a65d src/gli/store/db.py 1135de58e9f4f7a1fb3a2baa2cc8c9d525dc60402150423dbc5d6b9d020bafa9 src/gli/store/integrity.py 1d83493a37a968b12d1602f75d368ff06c1709ecc4d61bf17485e4dd082c509c src/gli/verify.py 41deb171dafc13d93690885842bb60849ac877292879ac191ddf5f5506499f5e src/gli/operations.py 0da01c3f5afd321ebad948d037265889004d94bb20a31dff16fcc0af89301519 src/gli/prints.py 34b6ee610e22b419e111ff72b969673cda3795ddd599c564a5ea5c5ed2c2dd9d src/gli/connectors/base.py e6b1104bba0051e832010c5b447cfaa6ec0c94a9e9e3fac282519b18907ba028 src/gli/httpclient.py c1d91aa87f45d57acbfb1fd61e3dc372541fb2a136bfd950d96efae41f62acff src/gli/context/store.py 28e9a8029e0d64d60ff0e41bf9e5255f68fb9074d7eda0d4d11f292f5b2b0033 src/gli/context/fred_context.py befb6ea77d2f82cae22688599562fee36541395e7d2a926b1b7963e532e9656e src/gli/config.py d1f29ecb893e0b32be0496582b63b96d07da5949f10901a08e43be6e9b06512f src/gli/runner.py 829914ba3fa4d4a5000bc2773fc91bd2c99202f8d333775ccc36797a1ceaec8f src/gli/connectors/ecb.py 46455f456264af931e24286f3458cb4507df490d50e76a31dca8944a66b30f7c src/gli/connectors/parsers.py 3fa2b5043c813be0c4efd4c6c05ce1478ef440878880786bdc9c396f7675c6fa src/gli/context/view.py 8a949d8ea3ae5dc964428c5343000d794ede8096470bc3f1729eb3161c15c37e src/gli/context/refresh.py 04a1e0101c6992919b7ba2707358596dcf8b4e3a0e379e261f04976455e8a624 src/gli/context/yahoo_context.py | sha256sum -c - | grep -c ': OK$'   # [HEAD=20 EXPECT==20 GUARD MUTATION: any edit to svg.py or to one of the 19 other pinned files drops the count] svg.py and 19 more are untouched</automated>
    <automated>printf '%s  %s\n' 50b5347f35c33c048e02e0c56d9eabe2c5c85574e80517a98cc04e43409524c8 src/gli/api.py 646de97a9771b6c0005e15ae88bbaaa97fb77d3b2f3b07d8d00596c630af3dbe src/gli/readops.py 0953e8a886cbdc71cc9579de1692bf0d6ef38c6c229acc0f6aacd1685a2be594 src/gli/models.py | sha256sum -c - | grep -c ': OK$'   # [HEAD=3 EXPECT==3 GUARD MUTATION: any edit of api.py, readops.py or models.py drops the count]</automated>
    <automated>test "$(.venv/bin/python -I -c "import hashlib;from gli import chart;h=lambda t:hashlib.sha256(t.encode()).hexdigest();print(h(chart._script('n')),h(chart._script('n',context=True)),h(chart._script('n',lazy=True)),h(chart.CONTEXT_STYLE),h(chart.SHIFT_STYLE),h(chart.LAZY_STYLE),h(chart.STYLE))")" = "b15c70994d7fb8a7139475e94afba37cd8a7d294fccbd4ea2bad5874a1cc5f54 4bec74e04dcb67962e7f3fa7749988da5d5a3a225c4308a7ca15379590c733eb 3e92dc428b5fed1ba1f3f91a572b0e2607f1520c9e94664a703776a0007f9036 4daf71db91ba1dcbeb132c7ff73f9adf0dfda7cd198a7676695eab5b605d5e82 dfd10d7ee03caea1c71f1c69747516d4477e569313608f0e1b6d6ecd39b5fe62 d9c1f197ebe9520bf929d5183b060a3e3f1b4d8ce81454040013086aa18919e8 b11e3f3737163c48e6f1ea89154615f289fc5ec3b8aceeb291405ddf353d9ffc" && echo 1 || echo 0   # [HEAD=0 EXPECT==1 GUARD MUTATION: any edit of a script, of CONTEXT_STYLE, SHIFT_STYLE or LAZY_STYLE, or of the new STYLE makes the printed value 0]</automated>
    <automated>(cd methodology && sha256sum -c gli-v1.0.toml.sha256 | grep -c ': OK$')   # [HEAD=1 EXPECT==1 GUARD MUTATION: any edit of the frozen methodology file drops the count]</automated>
    <automated>B=$(cat "${TMPDIR:-/tmp}/sev-base.txt") && out=$(git diff --name-only "$B" -- pyproject.toml uv.lock tests/fixtures tests/fixtures_history tests/fixtures_returns tests/fixtures_service tests/golden tests/oracle research methodology Dockerfile compose.yaml .dockerignore) && printf '%s\n' "$out" | sed '/^$/d' | wc -l   # [HEAD=0 EXPECT==0 GUARD MUTATION: editing pyproject.toml, uv.lock, packaging, or any file under a fixture or closed root makes the count non-zero] no dependency, fixture or packaging change</automated>
    <automated>B=$(cat "${TMPDIR:-/tmp}/sev-base.txt") && out=$({ git diff --name-only "$B" && git ls-files --others --exclude-standard; }) && printf '%s\n' "$out" | sort -u | grep -v -E '^(src/gli/chart\.py|src/gli/pagecache\.py|tests/service/svc_lazy\.py|tests/service/test_svc_chart_shell\.py|tests/service/test_svc_chart_cache\.py|tests/service/test_svc_chart_gzip\.py|tests/service/test_svc_chart_page\.py|tests/service/test_svc_chart_context\.py|tests/service/test_svc_chart_shift\.py|docs/DECISIONS\.md)$|^\.planning/' | sed '/^$/d' | wc -l   # [HEAD=0 EXPECT==0 GUARD MUTATION: any changed or new file outside files_modified and .planning/ makes the count non-zero] the changed-file set is exactly files_modified plus planning artefacts</automated>
    <automated>grep -c "^## 2026-12-14 — Frontend slice 1$" docs/DECISIONS.md   # [HEAD=0 EXPECT==1]</automated>
    <automated>python3 -I -c "import sys;t=open('docs/DECISIONS.md',encoding='utf-8').read();h='## 2026-12-14 — Frontend slice 1\n';block=t.split(h)[1].split('\n## ')[0] if t.count(h)==1 else '';r=[l for l in block.splitlines() if l.startswith('| K')];n=sum(t.lower().count(w) for w in ('dx'+'y','us'+'dx'));ok=len(r)==3 and [x.split(' | ')[0] for x in r]==['| K203','| K204','| K205'] and all(x.endswith(' |') and len(x[2:-2].split(' | '))==3 for x in r) and n==0 and t.endswith('|\n') and not t.endswith('\n\n');print(int(ok));sys.exit(not ok)"   # [HEAD=0 EXPECT==1] K203 to K205 are the only rows under their heading, three cells each, no forbidden names, one trailing newline</automated>
    <automated>B=$(cat "${TMPDIR:-/tmp}/sev-base.txt") && n=$(git diff --numstat "$B" -- docs/DECISIONS.md) && printf '%s\n' "$n" | cut -f2 | sed 's/^$/0/'   # [HEAD=0 EXPECT==0 GUARD MUTATION: removing or changing any existing line of DECISIONS.md makes the count non-zero] no existing line was removed or changed</automated>
    <automated>B=$(cat "${TMPDIR:-/tmp}/sev-base.txt") && python3 -I -c "import re,subprocess,sys;B=sys.argv[1];F=sys.argv[2:];pat=re.compile(r'^def (test_[a-z0-9_]+)\(',re.M);old=set(n for f in F for n in pat.findall(subprocess.run(['git','show',B+':'+f],capture_output=True,text=True).stdout));new=set(n for f in F for n in pat.findall(open(f).read()));gone=old-new;added=new-old;want_gone={'test_the_pins_of_the_unchanged_style_and_plain_script','test_the_old_script_and_style_variants_keep_their_head_bytes','test_the_new_style_and_script_are_pinned_and_the_old_ones_stay'};want_added={'test_the_pins_of_the_page_style_and_the_plain_script','test_the_page_style_is_pinned_and_the_other_style_and_script_variants_keep_their_head_bytes','test_the_new_style_and_script_are_pinned_and_the_other_variants_stay','test_a_failed_latest_operation_leaves_the_rest_of_the_page_and_is_not_cached','test_the_page_is_given_the_latest_view_and_the_clip_and_the_window_of_the_methodology'};ok=gone==want_gone and added==want_added;print(int(ok));sys.exit(not ok)" "$B" tests/service/test_svc_chart_context.py tests/service/test_svc_chart_shift.py tests/service/test_svc_chart_cache.py tests/service/test_svc_chart_page.py tests/service/test_svc_chart_lazy.py tests/service/test_svc_chart_gzip.py   # [HEAD=0 EXPECT==1 GUARD MUTATION: removing or renaming any test function beyond the three planned renames, or adding any beyond the two planned, makes it 0] exactly the three old names are gone and exactly the three new names and the two new cache tests are added</automated>
    <automated>cat src/gli/chart.py src/gli/pagecache.py docs/DECISIONS.md tests/service/svc_lazy.py tests/service/test_svc_chart_shell.py tests/service/test_svc_chart_cache.py tests/service/test_svc_chart_gzip.py tests/service/test_svc_chart_page.py tests/service/test_svc_chart_context.py tests/service/test_svc_chart_shift.py | grep -c -i -E 'dx[y]|usd[x]'   # [HEAD=0 EXPECT==0 GUARD MUTATION: writing either trademarked dollar-index name in these files makes the count non-zero (D8)]</automated>
    <automated>n=$(git log --oneline "$(cat "${TMPDIR:-/tmp}/sev-base.txt")"..HEAD) && printf '%s\n' "$n" | sed '/^$/d' | wc -l   # [HEAD=error:1 EXPECT==2] the two commits of this task (the sources and tests, then the records)</automated>
    <automated>sha256sum src/gli/chart.py src/gli/pagecache.py tests/service/svc_lazy.py tests/service/test_svc_chart_shell.py tests/service/test_svc_chart_cache.py tests/service/test_svc_chart_gzip.py tests/service/test_svc_chart_page.py tests/service/test_svc_chart_context.py tests/service/test_svc_chart_shift.py   # a measurement, not a gate: record the nine values for K204 (chart.py was b93792fd...5601 at 074b204)</automated>
  </verify>
  <done>The pins of the context and shift files carry the derived values (equal to the drafted ones), the two assertions of the page file and the two functions of the cache file are repaired with every claim kept, three functions are renamed and none removed, all chart files pass (107, 254 and 43 passed and the shell file's 69, one skip as at HEAD), the guard, research, decision-selection, lint, type and scrub gates hold at their HEAD values, svg.py, api.py, the three scripts, the three small styles, the other pinned files and the methodology are unchanged, no dependency or fixture changed, K203 to K205 are the only rows under the new heading with every printed value recorded, and the work is in two commits.</done>
</task>

</tasks>

<threat_model>
## Trust Boundaries

| Boundary | Description |
|----------|-------------|
| stored prints and status to the page markup | New: the hero value, band, month and kind, the early-reading values and the pillar ids, the health date come from stored data and are written into HTML by `chart.py`; text that came from data sources is data, never markup or instruction |
| the page cache to the served bytes | The cache now stores a page that depends on one more operation; a stale or wrongly shared page would show an old reading |
| the page to the reader's judgement | The page states where liquidity stands; wording that reads as a forecast or an asserted score would mislead |
| the pinned tests to the served bytes | The pins restate the new bytes; a wrong pin would let a wrong page pass |
| the page to the CSP | The one nonce style and script and no inline style are what the CSP allows; a style attribute or a second element would be blocked or open a hole |

## STRIDE Threat Register

Threat IDs are unique within the phase; the earlier quick tasks number their threats under their own phase ids, so no number is reused. `T-sev-SC` is the reserved supply-chain row.

| Threat ID | Category | Component | Severity | Disposition | Mitigation Plan |
|-----------|----------|-----------|----------|-------------|-----------------|
| T-sev-01 | Tampering | script or markup injected through a stored value (the hero value, band, month and kind, an early-reading value, a pillar id, the health date) | high | mitigate | every stored string goes through `html.escape` (`_e`) before it is written; the constants are fixed text; the hostile tests (hero, early readings, unknown pillar id, health date) and mutation rows M20 to M23 prove each path is escaped, and the existing nothing-external and no-inline-handler tests now also scan the shell markup |
| T-sev-02 | Tampering | a stale or shared page in the render cache that omits the new inputs | medium | mitigate | the key already covers the tables `latest` reads (the existing key-coverage tests pass with the new read); a new early print changes the cached page and equals a fresh build (cache case a_new_early_reading, row M34); the page is given the view, clip and window (rows M35 to M37); a failed `latest` is not cached (row M38) |
| T-sev-03 | Repudiation | wording that reads as a forecast, an advice or an asserted score | medium | mitigate | the meaning line says conditions gauge and not a forecast; the pillar lines state the score and its place against the ten year middle, nothing about the future; a lint test finds the word forecast only inside the two permitted sentences and rejects predict, will rise, will fall, expected to, outlook and recommend (row M26); the owner reads the wording in K205 |
| T-sev-04 | Spoofing | a health line that says healthy when the service is overdue or unknown | medium | mitigate | the line follows `status.deadman` only: overdue gives an amber dot and the word overdue, no run and unknown say so; the five states are tested (row M18); a date is shown, never a relative age that a cached page could make false |
| T-sev-05 | Denial of service | page size and build cost (one more operation read per build; about 3.9 KB more plain and 1.3 KB more gzipped) | low | mitigate | the build still happens once per data version; the budget tests and ceilings are unchanged and pass; the no-series gzipped page has 153 bytes of headroom, reported for the owner (K205) |
| T-sev-06 | Elevation of privilege | an inline style attribute or a second style or script element (blocked by the CSP, or a way around it) | medium | mitigate | the canvas inline styles are classes (the bar widths are 25 fixed classes), the page keeps one nonce style and one nonce script, the CSP and the nonce tests are unedited and pass, a style attribute in the markup fails the nothing-external test (row M31) |
| T-sev-07 | Tampering | a stale or wrong pin passing a wrong page, or a pin edited to fit | medium | mitigate | the executor derives each pin by running the code and compares it with the drafted value and with the final shas of the edited files (a difference is a stop); the head wrapper pins prove the chart section is untouched; the three scripts, the three small styles, the 20 pinned files, api.py, readops.py and models.py are gated unchanged; 38 mutation rows show the new tests have teeth |
| T-sev-08 | Information disclosure | the date of the last successful run on the page | low | accept | the date is already on the page in the freshness section (the last run's start and finish times); the service is private behind Tailscale and single-owner |
| T-sev-SC | Tampering | npm/pip/cargo installs | high | mitigate | no package is installed or added: pyproject.toml and uv.lock are untouched (gate), the tests use pytest and the repository's own helpers, the page uses no script, font or image from outside; the package-legitimacy gate has nothing to check, and a task that needed an install would stop for a blocking human checkpoint |
</threat_model>

<verification>
Source audit (all four artefact types; every item is covered by a task; none is missing):

| Source | Item | Covered by |
|--------|------|------------|
| GOAL | the owner approved implementing the frontend from the design canvas: header, hero, early readings, History card, pillar cards, footer, light theme only, dark mode a dormant card | the whole plan for the parts of slice 1; the History card controls and chart look (slice 2) and the rest (slice 3) are in the seed card; the dark theme is a dormant card in the seed |
| GOAL | work out what the page already provides and what needs new data (O1) | section R, P1, K203 |
| GOAL | ordered quick-sized slices, only slice 1 planned in detail, later slices listed in the seed card (O2) | the objective, the seed card |
| GOAL | slice 1 contents: shell, header, hero, early readings, pillar cards, chart section kept working inside (O3) | P2 to P9, E1 to E8, Tasks 1 and 2, the tracer and every shell test |
| GOAL | prefer existing operations, no new routes, backend changes in K numbers (O4) | P1, P1 to P3 of section P, the sha gates on api.py, readops.py and models.py, K203 |
| GOAL | page rules: svg.py untouched, one nonce script and style, no inline handler, no src or style attribute, no `//`, no external host or font, escaping, no-store, CSP (O5) | P8, P9, P11, the nothing-external tests (now covering the shell), the class-rule test, the font and phone test, the pinned scripts and styles, the 20-file gate |
| GOAL | D8 and the wording rule (O6) | the D8 gates, the wording lint, the dollar-pillar test, rows M26 and M27 |
| GOAL | methodology-owned numbers come from the methodology, not hardcoded (O7) | P3 (tone by place), P4 and P7 (window and clip passed from the methodology), the window-words test, rows M4, M5, M12, M36, M37 |
| GOAL | phone width, contrast 4.5 to 1, focus-visible, real buttons, 44px touch targets (O8) | the phone, contrast and focus-ring tests (rows M29, M30, M32); slice 1 adds no control, the 44px targets belong to slice 2 (seed card) |
| GOAL | small page, budgets, the render cache covers the whole page, the lazy route unbroken (O9) | P10, the budget test, the cache tests, the header-prints-no-clock test, the unedited lazy tests |
| GOAL | disposition table, claim-preserving rewrites, mutation rows (O10) | section T (17 rows), section M (38 rows) |
| GOAL | house format (O11) and verified commands (O12) | sections S, D, E to Y, tasks, K rows; every command was run on the drafted tree in a scratch copy |
| REQ | RA-3 (one embedded HTML chart page, a stored SVG per print, one webhook) | the page stays one embedded document; the stored per-print charts and the webhook are untouched; frontmatter requirements |
| RESEARCH | the design canvas and the seed card: the parts, the texts, the palette, the open questions | P2 to P9, the seed card, K203 to K205 |
| RESEARCH | K183 (geometry equal by construction), K190 (shift controls), K196 (cache), K197 to K202 (lazy windows) | P11, the head wrapper pins, the unedited lazy tests and cache tests |
| CONTEXT | D8 (never the two trademarked dollar-index names); K196 to K202 (the page cache, the lazy windows, the budgets); the standing line wording | the D8 gates, P10, P11, the footer test |

Exclusions, not gaps: the History card restyle (span switcher, compare chips, shift controls, legend, caption, full-width chart, the stripe colours of the canvas, 44px touch targets), the details area for Months and Freshness, the logo icon, the relative age of the last run, the dark theme, any budget change, any change to api.py, svg.py, the scripts, the CSP or the methodology (P13, the seed card).

Gates (run by the executor, values recorded in K204): the verify lists of Tasks 1, 2 and 3 above. Baselines named HEAD were measured in planning at 074b204 (lazy 43 items, gzip 28, cache 33: 104; page plus context plus shift 254 passed and 1 skipped; svg 33 and store 10: 43; guards 217; research guards 55; decision selection 239; ruff 0; mypy 0; token scrub 0 hits; default scrub 1835 allowed and 0 hits; 20 pinned files; one methodology line OK); the executor re-measures them before editing (S7).

Not run by the executor: the full `pytest -q -m "not slow"` and the scrub of the fixture roots (the orchestrator runs them), any browser, any request through Tailscale Serve or to the host, the page against the real store. K204 must say so.

What a human must check in a browser (nothing here could; mark each result in K205 when done):
1. On a laptop, open the page: the header, the hero (the 72px value, the band chip, the one line), the Early readings, the History card with the chart as before, the three pillar cards and the footer match the design canvas in order, spacing and colours; the chart still hovers, the span buttons, the compare buttons and the range still work (they keep their old look until slice 2).
2. On a phone (about 360 px wide): nothing scrolls sideways, the 72px value and its chips wrap, the cards stack to one column, the freshness table scrolls inside its card, the chart fits the card.
3. The health dot and line: green with the date of the last successful run when the service is healthy; the amber overdue state was not exercised (it needs a stopped scheduler).
4. The Early readings card shows a flash or nowcast only when it is newer than the latest official month, each with its Degraded chip, and says `No early reading is open.` otherwise.
5. The pillar cards: the bar grows right and green from the centre for a positive score and left and red for a negative one, in proportion to the score over the clip, the weights read 40, 35 and 25 percent, and each line reads as plain words (the wording and the 0.3 rule are an owner decision, K205).
6. Tab through the page: every existing button and the range show a visible focus ring; at 200 percent zoom nothing overlaps; the contrast looks right on the screen the owner uses.
7. In the Network panel: a second request is as fast as before (the cache still hits), the transfer is about 10 KB gzipped, and one more read of the `latest` operation happens only when the data changes.
8. A screen reader and keyboard order are unverified; the page is light only (a dark-mode system keeps the light page).
</verification>

<success_criteria>
- The page at GET / is the shell of the design canvas in its light theme: the header with the title, the formula line and the health line from the dead-man state; the hero with the 72px value of the newest official point, a band chip whose tone follows the band's place in the methodology, the Back-test and Degraded tags that apply and one line of meaning; the Early readings (flash then nowcast, only newer than the hero, each with its Degraded tag); the History card around the unchanged chart section; three pillar cards (weight, signed score, a bar of |z| over the methodology clip in 25 classes, one plain line); the footer with the canvas's two lines.
- No new route and no operation change: `pagecache.py` reads the existing `latest` and passes `latest`, `clip` and `window_months`; api.py, svg.py, readops.py, operations.py, models.py, the three scripts, CONTEXT_STYLE, SHIFT_STYLE and LAZY_STYLE and the 20 pinned files are unchanged (sha256 gates); the head wrapper pins of the context and shift tests still hold, so the chart section is byte for byte what it was.
- The page keeps one nonce style and one nonce script, no inline handler, no src or style attribute, no `//`, no external host or font, escaped text, `no-store`, the CSP; every class has a rule; every colour pair is checked (27 text pairs at 4.5 to 1, bars, dots and the ring at 3 to 1); the status clock appears once so the cache covers the whole page; the sizes stay inside the unchanged budgets (35,948 and 10,142; 34,622 and 9,847; 42,859 and 12,244 in planning); no trademarked dollar-index name; the wording is a conditions gauge.
- Seventeen existing test functions that fail by design are repaired with their claims kept (three renamed, none removed), three helpers build the expected page with the new arguments, 29 shell test functions (69 items) and two cache test functions pass, the 38 mutation rows bite, the failing set was within the table at every step and is empty at the end, and the named gate holds at the values written beside each command.
- K203 to K205 are recorded after K202 under the new heading, K203 lists every deviation from the canvas with its reason; the work is two commits plus the planning artefacts.
- Unverified and handed to the owner: every browser, phone, touch, screen reader, Tailscale Serve and real-store check listed above.
</success_criteria>

<output>
Create `.planning/quick/261214-sev-frontend-slice-1-page-shell-hero-print-e/261214-sev-SUMMARY.md` when done
</output>
