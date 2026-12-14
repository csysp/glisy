---
phase: quick-261214-pgu
plan: 01
type: execute
wave: 1
depends_on: []
files_modified:
  - src/gli/chart.py
  - tests/service/svc_lazy.py
  - tests/service/test_svc_chart_lazy.py
  - tests/service/test_svc_chart_context.py
  - tests/service/test_svc_chart_shift.py
  - docs/DECISIONS.md
autonomous: true
requirements: [RA-3]

estimate:
  tokens: 180000
  raw_tokens: 180000
  tasks: 3
  confidence: low   # estimate-calibration returned factor 1, applied false, sample_count 0, confidence low (run in this planning session)

must_haves:
  truths:
    - "Dragging the lazy scroll bar never moves the page: the status line is always in the markup with no hidden attribute and its height is reserved by the new LAZY_STYLE (min-height 1.25rem), the script only changes its text; the shift note keeps its box while hidden (SHIFT_STYLE gains the one reserve rule); the script no longer writes the hidden property of the status line anywhere"
    - "The loading note never flashes: the text `Loading the chart.` is written only after DELAY = 300 ms of waiting for the window in view (a reply inside 300 ms never writes the line at all), once written it stays at least HOLD = 500 ms, and the failure text `The chart could not be loaded. The chart shown is the previous one.` is written at once; both strings are unchanged; the previous chart stays in view while a window loads and a window already held is shown at once with no request for it"
    - "A rest after a drag prefetches outward from the window in view, nearest first (earlier side first at equal distance), RADIUS = 16 positions each side, at most AHEAD = 2 prefetch requests in flight, only when no wanted request is in flight or queued and the window in view is in hand; a window that failed is not asked for again until the reader asks for it and a failing window in view stops the prefetch; Max and the 10y span (no scroll bar) never prefetch"
    - "The window cache holds at most LIMIT = 48 fetched windows (Max never evicted, least recently shown evicted first); LIMIT is chosen from measured node cost (at most about 108 nodes per window, about 5.2 thousand nodes at the limit whatever the history length, against 11.3 and 23.8 thousand nodes if every window of the 154 and 310 month worlds were held); browser memory per node is unverified"
    - "A 30 position drag in the stub DOM keeps the previous chart in view throughout, ends on the chart of the last position and asks for 34 windows in all (the first position, the last position, and the 32 around the last one), with at most 1 wanted plus AHEAD requests in flight at any step"
    - "src/gli/svg.py, src/gli/api.py and src/gli/pagecache.py are unchanged (sha256 pinned), the page CSP, the hash grammar, the safe-insertion rules (DOMParser as xml, allow-lists, importNode, textContent only, no markup sink), the plain and context scripts and STYLE and CONTEXT_STYLE are byte for byte unchanged, no dependency changes, the methodology hash is unchanged, no trademarked dollar-index name appears"
    - "Every test that pinned the old loading-note, cache or neighbour behaviour is rewritten with its claim kept (table in the interfaces, one rename recorded), eight new stub-DOM tests with fake timers pin the new behaviour, and each of the 17 mutation rows makes its named test fail"
    - "docs/DECISIONS.md ends with the heading `## 2026-12-14 — Lazy window scroll smoothness` and rows K200 (decision and change, with what it supersedes in K197), K201 (record of what was run and printed) and K202 (open owner items), after K199"
  artifacts:
    - path: src/gli/chart.py
      provides: "LAZY_STYLE, the reserve rule in SHIFT_STYLE, the status line without a hidden attribute, and the lazy script with DELAY, HOLD, LIMIT, RADIUS, AHEAD, the delayed note and the outward prefetch pump"
      contains: "LAZY_STYLE"
    - path: tests/service/svc_lazy.py
      provides: "the stub-DOM harness with fake timers, a virtual clock, an advance step, status-line write logs and per-step in-flight counts"
      contains: "async function advance"
    - path: tests/service/test_svc_chart_lazy.py
      provides: "35 test functions: the 27 of jn1 (six rewritten, one renamed) and eight new smoothness tests"
      contains: "def test_the_smoothness_numbers_are_the_planned_ones_and_hold_together"
    - path: docs/DECISIONS.md
      provides: "K200 to K202 under the new dated heading"
      contains: "| K200 |"
  key_links:
    - from: src/gli/chart.py
      to: tests/service/svc_lazy.py
      via: "the harness runs the served script against a stub DOM with a virtual clock; every constant the tests use (LIMIT, RADIUS, AHEAD, DELAY, HOLD) is read back from the served script text"
    - from: tests/service/test_svc_chart_lazy.py
      to: tests/service/svc_lazy.py
      via: "play and run drive the scenarios, advance moves the virtual clock, statusWrites and statusHiddenWrites carry the log of the one status line"
    - from: tests/service/test_svc_chart_shift.py
      to: src/gli/chart.py
      via: "LAZY_STYLE_HASH, SHIFT_STYLE_HASH, LAZY_SCRIPT_SHA256 and the lazy page pins restate the new bytes; the reload tests find the reload timer by its delay"
    - from: docs/DECISIONS.md
      to: .planning/seeds/SEED-261214-smooth-scroll-bar-smooth-the-lazy-window-scroll-bar.md
      via: "K200 to K202 cite this plan and the seed card and amend three phrases of K197"
---

<objective>
Make dragging the lazy chart scroll bar smooth: no layout shift, no flashing note, previous chart kept, windows already in hand shown at once, and the windows around the reader fetched ahead of the drag in idle time. Source: the owner's report of 2026-12-14 after quick tasks jn0 and jn1 (K196 to K199, deployed): the page opens in about 20 ms to first byte at 8.7 KB gzipped, but the scroll bar is laggy, and dragging shows a "Loading the chart." note that appears and disappears so quickly it cannot be read. No browser was available while planning, so nothing below was seen: what is called confirmed is confirmed from the code, what is called inferred is inferred from measured timings, and what is called unverified needs the owner's eyes.

Purpose: a reader dragging the range sees the read-out follow, the chart stay put under a quiet reserved line, a held window appear at once, a missing window arrive without a flash, and a note only when something is really slow (and then readable). The geometry of every window stays equal to the stored renderer's (K183), `src/gli/svg.py`, `src/gli/api.py` and `src/gli/pagecache.py` are untouched, and no dependency is added.

Output: `src/gli/chart.py` (two page styles, the status line markup and the lazy script), `tests/service/svc_lazy.py` (harness with fake timers), `tests/service/test_svc_chart_lazy.py` (six rewritten tests, one rename, eight new), `tests/service/test_svc_chart_context.py` and `tests/service/test_svc_chart_shift.py` (pins and one style expectation moved), and K200 to K202 at the end of `docs/DECISIONS.md` under a new dated heading. The seed card `.planning/seeds/SEED-261214-smooth-scroll-bar-smooth-the-lazy-window-scroll-bar.md` was written by the planner and is committed with the K rows.

Owner requirements (O1 to O12), each covered below and in the source audit:
- O1 confirm or refute from the code the four suspected causes (status line toggling `hidden`; note shown at once; 12-window cache with neighbour-only prefetch and last-position-wins; per-request tailnet cost) without claiming to have seen a flicker. O2 no layout shift: reserve the line, change text and visibility, never `display`. O3 the loading note only after a short delay (the value is chosen and stated), never a flash, previous chart stays while loading. O4 smooth drag: idle-time outward prefetch, nearest first, concurrency 1 to 2, bounded memory, the cache size decided from measured DOM node cost in the 154 and 310 month worlds, a held window shown at once. O5 weigh ETag/304 and the server cost per window with numbers; `api.py` unchanged unless justified. O6 keep the safe-insertion rules, the hash grammar, one nonce script and style, no inline handler, no external host, the CSP, and `svg.py` unchanged. O7 the script and `chart.py` change with new pins derived by the executor, who stops if a documented anchor is missing. O8 the tests that pin loading-note behaviour are rewritten with claims kept (named below), and new stub-DOM fake-timer tests cover: no note for a fast reply, a note after the delay for a slow reply, no layout-affecting hidden toggle, outward prefetch order, a bounded cache, and a 30 position drag showing the previous chart and then the final one with at most the planned number of requests, each with a mutation check. O9 say plainly what cannot be verified here and list the owner checks. O10 the named gate as in earlier plans; executors do not run the full suite. O11 hard guards: no new dependency, methodology hash unchanged, no trademarked dollar-index name (D8), no secrets. O12 three tasks, tracer first; K200 onward under a new dated heading.

Planner resolutions (read before Task 1; each is recorded in K200 as a decision, without these labels):
- P1, the status line: it is always in the page, its `hidden` attribute is gone from the markup and the script never sets the `hidden` property of it again; the height is reserved by a new constant `LAZY_STYLE` (`#window-status{margin:.25rem 0;min-height:1.25rem;line-height:1.25rem}`) written into the page style on a lazy page only; the script only changes the text. `role="status" aria-live="polite"` stay (whether a screen reader announces the delayed note as intended is unverified). The line costs one reserved line (about 1.5rem with its margins) on a lazy page at all times: that is the price of no shift and is listed for the owner.
- P2, the second layout shift: the shift note (`.shift-note`, text "Shifted window: a view of stored history, not the latest five years." and its one year twin) is hidden with the `hidden` attribute when the reader is on the latest window and shown on any other, so the first drag away from the latest window used to push the chart down by one line. SHIFT_STYLE gains `.shift-note[hidden]{display:block;visibility:hidden}`: the box is reserved while the note is hidden and nothing moves. The rule is in SHIFT_STYLE and not in LAZY_STYLE because pages without a shift group must not contain the word `shift-` (an existing test pins that), and SHIFT_STYLE is only written when a shift group is.
- P3, the note: `DELAY = 300` ms, `HOLD = 500` ms. These two values are design choices, not measurements: the owner's own numbers (about 20 ms to first byte, 9 to 15 ms in process per window) say a window usually arrives in tens of milliseconds, so a note that waits 300 ms is never seen for a normal reply and is seen for a real stall; once it is up it stays 500 ms so that it can be read (the owner could not read it). The note is written only when the reader still waits for the window in view after DELAY; a reply inside DELAY cancels the timer and the line is never written; a failure is shown at once (a failure is news and is not delayed); when the note is up and the reader moves to another missing window it changes its words and keeps its hold. The two strings are unchanged.
- P4, previous chart: while a window loads the previous chart stays in view. A cached chart of a nearer position is NOT substituted for the missing one, because it would show a chart of one window under the read-out of another; smoothness comes from having the windows in hand (P5), not from showing the wrong one.
- P5, prefetch: after a wanted window has arrived and nothing wanted is in flight or queued, a pump walks outward from the window in view: positions p-1, p+1, p-2, p+2 and so on up to RADIUS = 16 each side, skipping what is held, pending or failed, with at most AHEAD = 2 prefetch requests in flight. It stops while a wanted request is in flight or queued (the reader's window always goes first), it does not start while the window in view is itself missing or failed, and a failed window is asked for again only when the reader drags to it. It runs only for a span that has a scroll-bar group (1y and 5y); Max and 10y never prefetch, so a page opened without a hash costs no extra request. There is no idle timer: idle means that no wanted request is in flight or queued. The request count after a rest is 1 wanted plus up to 32 ring windows (33; 17 at the latest start where only the earlier side exists), about 40 KB gzipped in all at the planning window sizes and about 0.3 to 0.5 s of route time spread over the rest (9 to 15 ms each, the caller's measurement).
- P6, the cache size (O4): LIMIT = 48 (was 12). Measured in planning (scratch, Python 3.13, synthetic ramps; the executor re-derives nothing here, the numbers decide the constant and are recorded in K201 from the tests): one window is 48 elements plus 24 text nodes for a one year window (5,763 bytes, 1,219 gzipped), 57+27 with a layer, 64+32 for five years (8,477 bytes), 73+35 for five years with a layer, 55+22 for ten years. Holding every window as DOM would be 154 windows and 11,304 nodes (19,752 with every layer) in the 154 month world and 323 windows and 23,793 nodes (38,685 with every layer) in the 310 month world, growing with history. At LIMIT 48 the worst case is about 48 times 108, about 5.2 thousand nodes, whatever the history length, and the ring of P5 (33 windows) plus the window in view fits with room for another span. Caching the reply text instead of the DOM was considered and rejected: a cached window must show at once, and showing a text means a parse, an allow-list walk and an import on every show during a drag. What a browser pays per node is unverified.
- P7, ETag and 304 (O5): not a lever, so `src/gli/api.py` and `src/gli/pagecache.py` stay unchanged (sha256 pinned). Measured in planning in a scratch copy: building one window (`window_for` plus `window_xml`) takes about 1.2 to 1.8 ms and gzip level 9 of a 5.7 KB window about 0.05 ms, so about 7.5 to 13 ms of the 9 to 15 ms per request is the operation reads, the data version, and the framework; and in `api.py` `chart_window` those reads happen before the ETag check, so a 304 saves only about 1.3 to 1.9 ms and the body (1.2 to 3.3 KB gzipped). The levers measured and NOT built are listed in K202: a bulk window route (one request for a ring), checking the ETag before the reads, a server window cache, `max-age` on the reply, prefetching the latest window of the other spans on load, and showing the shift note by layout instead of the `hidden` toggle.
- P8, what stays: the safe-insertion rules, `absorb`, `clean` and the allow-lists, the hash grammar and write rules, the `input` preview and `change` hash write, `RELOAD_MS` (900,000 ms), one nonce script and one nonce style, no inline handler, no external host, the page CSP, the plain and context scripts and both of their styles. Max is never evicted. A page of twelve months or fewer is byte for byte what it was (the SHORT page pins stay).
- P9, budgets: the lazy script grows from 13,867 to 14,891 bytes and the page by 1,141 bytes plain and 324 gzipped at 154 months with five series (draft, service-built pages through the budget test: 32,049 and 8,795, were 30,908 and 8,471; without series 30,723 and 8,500, were 29,582 and 8,179; 310 months with five series 39,117 and 10,936, were 37,976 and 10,608; growth 45.3 plain and 13.7 gzipped per month, unchanged; largest window reply 11,151 and 3,327, unchanged). The budget constants (38,000 and 10,500 with series, 36,000 and 10,000 without, 46,000 and 13,000 at 310 months, 70 and 30 per month, 13,000 and 4,000 per window) are NOT moved: the draft stays 17 to 19 per cent under every one. If the executor observes a value within 10 per cent of a constant it stops and reports; nothing is raised without the owner.
- P10, sequencing: Task 1 is the tracer (one slice through page markup, page style, script and stub DOM) and leaves the tree red for the 17 functions of the table that Task 1 breaks; Task 2 finishes the script and repairs the lazy file (13 functions of the table stay red until Task 3); Task 3 repairs the rest, records K200 to K202 and runs the gate. No commit before the end of Task 3 step 4; two commits in all.
- P11, not built and why (not in this plan): any change to `api.py`, `pagecache.py`, `svg.py`, the stored charts, the page CSP, the plain or context script, the methodology, compression, `max-age`, a bulk route, prefetching other spans, a service worker, and any attempt to measure Tailscale (nothing here can reach it).

Unverified (say so in K201): everything about a real browser (the feel of the drag, touch drag on the range, whether the reserved line looks acceptable, `[hidden]` CSS overriding in a real engine, `aria-live` behaviour, browser memory per node, frame rate while 33 windows are imported), Tailscale Serve latency per request and per prefetch burst, server CPU on the host while a ring is fetched, Python 3.14 and the Alpine image. The stub DOM is a node program with fake timers; it proves the script's decisions and its request sequence, not a screen.
</objective>

<execution_context>
@/home/user/glisy/.claude/gsd-core/workflows/execute-plan.md
@/home/user/glisy/.claude/gsd-core/templates/summary.md
</execution_context>

<context>
@.planning/STATE.md
@.claude/CLAUDE.md
@.planning/seeds/SEED-261214-smooth-scroll-bar-smooth-the-lazy-window-scroll-bar.md
@.planning/seeds/SEED-261213-scrollbar-timeframe-scroll-bar-and-5y-shift.md
@.planning/seeds/SEED-261214-loadtime-optimize-chart-page-load-times.md
@src/gli/chart.py
@tests/service/svc_lazy.py
@tests/service/test_svc_chart_lazy.py

<interfaces>
Everything in this block was drafted and run in a scratch copy of the repository at 06d6a25 (nothing in the repo): the chart.py edits reproduce the draft byte for byte, the harness patches reproduce the draft `svc_lazy.py` byte for byte, the test pieces reproduce the draft `test_svc_chart_lazy.py` byte for byte, and the drafted shas below are what the executor's files must hash to when the handshake passes. The executor never takes a value from here as an observation: pins are derived by running the code (Task 3) and compared with the drafted values; a difference is a stop.

## S. HANDSHAKE (Task 1 step 1; any failure is a STOP, report it, change nothing)

- S1. `git rev-parse HEAD` prints 06d6a251c56cb948e81f4bd772c56561b9ea215b or a descendant, and `git status --short` shows only planning files (the seed card is untracked).
- S2. The sha256 of the files this plan reads or edits are the drafted HEAD values:
  - `src/gli/chart.py` 0d6d012cc63fa2694831ddaa41dbc5f80a5e60ace735086b7f16bc91cc835601
  - `src/gli/api.py` 50b5347f35c33c048e02e0c56d9eabe2c5c85574e80517a98cc04e43409524c8
  - `src/gli/pagecache.py` e804ed428dd7b200f762bdaa808506656e0634316e65fefbeeee83cff18d8803
  - `src/gli/svg.py` 462f7fd94ec0d132e41c042bbdc2203f5beaef6d403ac33836965239d8a4e826
  - `tests/service/svc_lazy.py` ffcdb6d248136ef9e8c21fc5d50e41ba122ae3fa146e6b88b04385a72cf8d91e
  - `tests/service/test_svc_chart_lazy.py` e67bcb248b4edc371b4dada66eecea5f368416ceca2ba2290b00e019363a3e79
  - `tests/service/test_svc_chart_context.py` 5090c706682e3eb79df04656a4481142d94d122cbac3198a96d116af2d2dfa7b
  - `tests/service/test_svc_chart_shift.py` 239670dabbc9db7c0cb842a4094bbde2af2aec225444f4bc7273e2ba13f82f03
- S3. `docs/DECISIONS.md` has exactly one row starting `| K199 |`, no row starting `| K200 |` and no heading `## 2026-12-14 — Lazy window scroll smoothness`. If another task has already taken K200, stop and report; renumbering is the owner's call.
- S4. `node --version` prints a version (the stub-DOM tests need node); `.venv/bin/python -I -c "from gli import chart"` imports.
- S5. Every OLD block of E1 to E15 occurs exactly once in `src/gli/chart.py` and every OLD block of H1 to H10 occurs exactly once in `tests/service/svc_lazy.py`. The Edit tool enforces exactly-once: an Edit that reports no match or more than one match is a STOP. Never adapt an anchor to what is found.
- S6. The names the new tests use exist in `tests/service/test_svc_chart_lazy.py` at HEAD: `needs_node`, `page_of`, `page_tree`, `reply_tree`, `rest_client`, `make_app`, `long_history_operations`, `window_url`, `fetch`, `run`, `play`, `FIRST_KEY`, `FAILED_TEXT`, `LOADING_TEXT`, `re`, `chart`, the `Shared` class and the `shared` fixture. Read the file once before editing it.
- S7. Baselines: run the commands of the Task 3 named gate that print counts once before any edit and keep the printed values in `${TMPDIR:-/tmp}/pgu-baseline.txt`; they must equal the `[HEAD=...]` values written beside each command (they were measured in planning at 06d6a25).

## R. ROOT CAUSES (read from the code at HEAD; not observed in a browser)

| # | Suspected cause | Verdict | Evidence in the code of `_SCRIPT_LAZY` (src/gli/chart.py at HEAD) |
|---|-----------------|---------|----------------------------------------------------------------|
| 1 | The status line toggles `hidden` on every position change, so the layout shifts | CONFIRMED from code | `render()` runs on every `input` event and ends with a write of the `hidden` property of the status line (true when the window in view is held, false when it is missing) and a write of its text. A hidden paragraph is `display:none`, so the page below the line (the chart) moves up and down by one line each time. The same function sets `g.note.hidden = p === last`: the first drag away from the latest window shows the shift note and pushes the chart down a second time (a second shift, found while planning). That a reader sees these as a jump is inferred, not seen |
| 2 | The note is shown immediately even if the window arrives in tens of milliseconds | CONFIRMED that it is shown at once (no delay anywhere); INFERRED that it is then on screen only for tens of milliseconds | the note text is written in `render()` before the request is even sent and cleared in `render()` after the reply is absorbed. With the owner's numbers (about 20 ms first byte, 9 to 15 ms in process per window) the note is on screen about as long as the reply takes: the "appears and disappears quickly, hard to read" report. The duration is inferred from timings, not observed |
| 3 | A 12-window cache, neighbour-only prefetch and one request in flight with last position wins show the previous chart for most of a fast drag | CONFIRMED from code | `render()` shows only the window of the exact current position; a window that arrives for a position the thumb has already left is cached but not shown; `LIMIT = 12`; the prefetch asks for one earlier and one later window only after a wanted reply; one wanted request in flight, the last position queued. Under a fast drag the reader sees the previous chart until the thumb rests and then waits for one round trip. Any drag longer than 12 positions evicts windows already fetched |
| 4 | Per-request cost over the tailnet | UNVERIFIABLE here | nothing here can reach Tailscale Serve or the host; the owner's 20 ms first byte for the page says the round trip is small, but a window request pays the route's 9 to 15 ms and the transfer; owner check |

## D. DRAFTED NUMBERS AND SHAS

| File | HEAD (handshake) | After Task 1 | After Task 2 | After Task 3 |
|------|------------------|--------------|--------------|--------------|
| src/gli/chart.py | 0d6d012cc63fa2694831ddaa41dbc5f80a5e60ace735086b7f16bc91cc835601 | c7c7f298439496f17d4f43989f2ebc64fec6dce69896f30332cdbf30f2f83a62 | b93792fd5a3706c37fd9515003696c86a4139388b216145fee48643514b7af95 | same |
| tests/service/svc_lazy.py | ffcdb6d248136ef9e8c21fc5d50e41ba122ae3fa146e6b88b04385a72cf8d91e | 6cebe86c61d280e3076b2dffc07069da96d535dbbef74bc9e6addf3d0ba06e8c | same | same |
| tests/service/test_svc_chart_lazy.py | e67bcb248b4edc371b4dada66eecea5f368416ceca2ba2290b00e019363a3e79 | 6f2b20a7310f18ee38eb9dadd106372c19df652031eeee627e211841fd90052e | eee9afd75ad133d257c7de4d43280cea76327dca0097ae640f25243a3d3dcb5a | same |
| tests/service/test_svc_chart_context.py | 5090c706682e3eb79df04656a4481142d94d122cbac3198a96d116af2d2dfa7b | same | same | 434a817598f5dd7364aaab966e3bb70681091bac4e2a31b45f47d26a06d4c1af |
| tests/service/test_svc_chart_shift.py | 239670dabbc9db7c0cb842a4094bbde2af2aec225444f4bc7273e2ba13f82f03 | same | same | cc482475f9d52c53d72c2f5612d66557ec900b8ad73b89df2ac2ebcb0fb1122a |
| src/gli/api.py, src/gli/pagecache.py, src/gli/svg.py | 50b5347f..., e804ed42..., 462f7fd9... | same | same | same |

Drafted values the executor must reproduce when it derives them (Task 3): the pin values are in the diffs of section X; the lazy script is 14,891 bytes of ASCII with sha256 3e92dc428b5fed1ba1f3f91a572b0e2607f1520c9e94664a703776a0007f9036 (nonce `n`); `SHIFT_STYLE` hashes to dfd10d7ee03caea1c71f1c69747516d4477e569313608f0e1b6d6ecd39b5fe62 and `LAZY_STYLE` to d9c1f197ebe9520bf929d5183b060a3e3f1b4d8ce81454040013086aa18919e8; unchanged and must stay: plain script b15c70994d7fb8a7139475e94afba37cd8a7d294fccbd4ea2bad5874a1cc5f54, context script 4bec74e04dcb67962e7f3fa7749988da5d5a3a225c4308a7ca15379590c733eb, STYLE 6c041664efff8c6c0abe5c82c9d31fee6a8d246b5b506b3769a2e8d5f129067a, CONTEXT_STYLE 4daf71db91ba1dcbeb132c7ff73f9adf0dfda7cd198a7676695eab5b605d5e82.

## E. EDITS TO src/gli/chart.py (Edit tool, exact text, applied in this order; the backslash-n sequences are two characters in the file)

### Task 1 edits (E1 to E8)

**E1** (the page styles: the reserve of the hidden shift note and the new LAZY_STYLE). OLD, which must occur exactly once in src/gli/chart.py:

```text
.shift-note{margin:.25rem 0}
"""


class ShiftSpec(NamedTuple):
```

NEW, which replaces it:

```text
.shift-note{margin:.25rem 0}
.shift-note[hidden]{display:block;visibility:hidden}
"""

LAZY_STYLE = """\
#window-status{margin:.25rem 0;min-height:1.25rem;line-height:1.25rem}
"""


class ShiftSpec(NamedTuple):
```

**E2** (the comment above _SCRIPT_LAZY (no effect on any byte served)). OLD, which must occur exactly once in src/gli/chart.py:

```text
# back to Max and None without rewriting the hash. A drag previews: the read-out follows at once and the chart of the
# position is shown as soon as it is in the cache, otherwise the previous chart stays with a fixed loading note. What
# comes back is parsed as svg, checked tag by tag and attribute by attribute against a fixed list, and only then
# imported node by node; text from the reply is written with textContent only.
```

NEW, which replaces it:

```text
# back to Max and None without rewriting the hash. A drag previews: the read-out follows at once and the chart of the
# position is shown as soon as it is in the cache, otherwise the previous chart stays. The status line is always in
# the page (its height is reserved by LAZY_STYLE) and only its text changes: the loading note appears after DELAY
# milliseconds of waiting and stays at least HOLD milliseconds once it is up, a failure is shown at once. When no
# wanted request is in flight and the window in view is in hand, the windows around it are fetched nearest first,
# at most AHEAD at a time and at most RADIUS positions each side, and at most LIMIT windows are kept. What comes back
# is parsed as svg, checked tag by tag and attribute by attribute against a fixed list, and only then imported node
# by node; text from the reply is written with textContent only.
```

**E3** (the two timing constants of the script (the limit stays 12 until Task 2)). OLD, which must occur exactly once in src/gli/chart.py:

```text
    "  var LIMIT = 12;\n"
    "  var LOADING = 'Loading the chart.';\n"
```

NEW, which replaces it:

```text
    "  var LIMIT = 12;\n"
    "  var DELAY = 300;\n"
    "  var HOLD = 500;\n"
    "  var LOADING = 'Loading the chart.';\n"
```

**E4** (the three state variables of the note). OLD, which must occur exactly once in src/gli/chart.py:

```text
    "  var queued = null;\n"
```

NEW, which replaces it:

```text
    "  var queued = null;\n"
    "  var lit = false;\n"
    "  var holding = false;\n"
    "  var waitTimer = null;\n"
```

**E5** (show and inform, before render). OLD, which must occur exactly once in src/gli/chart.py:

```text
    "  function render() {\n"
    "    var state = current;\n"
```

NEW, which replaces it:

```text
    "  function show(text) {\n"
    "    if (status.textContent !== text) { status.textContent = text; }\n"
    "    if (lit) { return; }\n"
    "    lit = true;\n"
    "    holding = true;\n"
    "    window.setTimeout(function () {\n"
    "      holding = false;\n"
    "      inform(needed(current));\n"
    "    }, HOLD);\n"
    "  }\n"
    "  function inform(want) {\n"
    "    if (!status) { return; }\n"
    "    if (want === null || failed[want]) {\n"
    "      if (waitTimer !== null) { window.clearTimeout(waitTimer); waitTimer = null; }\n"
    "    }\n"
    "    if (want === null) {\n"
    "      if (lit && !holding) { status.textContent = ''; lit = false; }\n"
    "    } else if (failed[want]) {\n"
    "      show(FAILED);\n"
    "    } else if (lit) {\n"
    "      show(LOADING);\n"
    "    } else if (waitTimer === null) {\n"
    "      waitTimer = window.setTimeout(function () {\n"
    "        waitTimer = null;\n"
    "        var now = needed(current);\n"
    "        if (now !== null && !failed[now]) { show(LOADING); }\n"
    "      }, DELAY);\n"
    "    }\n"
    "  }\n"
    "  function render() {\n"
    "    var state = current;\n"
```

**E6** (render writes the status line only through inform). OLD, which must occur exactly once in src/gli/chart.py:

```text
    "    if (status) {\n"
    "      status.hidden = want === null;\n"
    "      status.textContent = want === null ? '' : (failed[want] ? FAILED : LOADING);\n"
    "    }\n"
```

NEW, which replaces it:

```text
    "    inform(want);\n"
```

**E7** (the status line in the markup has no hidden attribute). OLD, which must occur exactly once in src/gli/chart.py:

```text
        lines.append(f'<p id="{STATUS_ID}" class="muted" role="status" aria-live="polite" hidden></p>')
```

NEW, which replaces it:

```text
        lines.append(f'<p id="{STATUS_ID}" class="muted" role="status" aria-live="polite"></p>')
```

**E8** (page_html adds LAZY_STYLE on a lazy page). OLD, which must occur exactly once in src/gli/chart.py:

```text
    style = (STYLE + CONTEXT_STYLE if offered else STYLE) + (SHIFT_STYLE if shifted else "")
```

NEW, which replaces it:

```text
    style = (STYLE + CONTEXT_STYLE if offered else STYLE) + (SHIFT_STYLE if shifted else "")
    style += LAZY_STYLE if lazy else ""
```


### Task 2 edits (E9 to E15)

**E9** (the limit and the two prefetch constants). OLD, which must occur exactly once in src/gli/chart.py:

```text
    "  var LIMIT = 12;\n"
```

NEW, which replaces it:

```text
    "  var LIMIT = 48;\n"
    "  var RADIUS = 16;\n"
    "  var AHEAD = 2;\n"
```

**E10** (the count of prefetch requests in flight). OLD, which must occur exactly once in src/gli/chart.py:

```text
    "  var queued = null;\n"
    "  var lit = false;\n"
```

NEW, which replaces it:

```text
    "  var queued = null;\n"
    "  var ahead = 0;\n"
    "  var lit = false;\n"
```

**E11** (release no longer takes the state and counts prefetch requests down; fetchWindow counts them up). OLD, which must occur exactly once in src/gli/chart.py:

```text
    "  function release(state, wanted) {\n"
    "    if (wanted) { busy = false; }\n"
```

NEW, which replaces it:

```text
    "  function release(wanted) {\n"
    "    if (wanted) { busy = false; } else { ahead -= 1; }\n"
```

**E12** (release ends in pump; fetchWindow counts the prefetch up). OLD, which must occur exactly once in src/gli/chart.py:

```text
    "    if (!busy && keyOf(state) === keyOf(current)) { neighbours(state); }\n"
    "  }\n"
    "  function fetchWindow(state, wanted) {\n"
    "    var want = wantOf(state);\n"
    "    pending[want] = true;\n"
    "    if (wanted) { busy = true; }\n"
```

NEW, which replaces it:

```text
    "    pump();\n"
    "  }\n"
    "  function fetchWindow(state, wanted) {\n"
    "    var want = wantOf(state);\n"
    "    pending[want] = true;\n"
    "    if (wanted) { busy = true; } else { ahead += 1; }\n"
```

**E13** (the two release calls of fetchWindow). OLD, which must occur exactly once in src/gli/chart.py:

```text
    "      delete pending[want];\n"
    "      render();\n"
    "      release(state, wanted);\n"
    "    }).catch(function () {\n"
    "      delete pending[want];\n"
    "      failed[want] = true;\n"
    "      render();\n"
    "      release(state, wanted);\n"
    "    });\n"
    "  }\n"
```

NEW, which replaces it:

```text
    "      delete pending[want];\n"
    "      render();\n"
    "      release(wanted);\n"
    "    }).catch(function () {\n"
    "      delete pending[want];\n"
    "      failed[want] = true;\n"
    "      render();\n"
    "      release(wanted);\n"
    "    });\n"
    "  }\n"
```

**E14** (neighbours becomes pump: the ring around the window in view, nearest first). OLD, which must occur exactly once in src/gli/chart.py:

```text
    "  function neighbours(state) {\n"
    "    var g = groupOf(state.span);\n"
    "    if (g === null) { return; }\n"
    "    var p = state.from === null ? g.starts.length - 1 : g.starts.indexOf(state.from);\n"
    "    [p - 1, p + 1].forEach(function (q) {\n"
    "      if (q < 0 || q >= g.starts.length) { return; }\n"
    "      var next = { span: state.span, from: startAt(g, q), ctx: state.ctx };\n"
    "      var want = needed(next);\n"
    "      if (want !== null && !pending[want] && !failed[want]) { fetchWindow(next, false); }\n"
    "    });\n"
    "  }\n"
```

NEW, which replaces it:

```text
    "  function pump() {\n"
    "    if (busy || queued !== null || needed(current) !== null) { return; }\n"
    "    var g = groupOf(current.span);\n"
    "    if (g === null) { return; }\n"
    "    var p = current.from === null ? g.starts.length - 1 : g.starts.indexOf(current.from);\n"
    "    for (var d = 1; d <= RADIUS; d += 1) {\n"
    "      [p - d, p + d].forEach(function (q) {\n"
    "        if (ahead >= AHEAD || q < 0 || q >= g.starts.length) { return; }\n"
    "        var next = { span: current.span, from: startAt(g, q), ctx: current.ctx };\n"
    "        var want = needed(next);\n"
    "        if (want !== null && !pending[want] && !failed[want]) { fetchWindow(next, false); }\n"
    "      });\n"
    "    }\n"
    "  }\n"
```

**E15** (go ends by pumping). OLD, which must occur exactly once in src/gli/chart.py:

```text
    "      if (busy) { queued = state; } else { fetchWindow(state, true); }\n"
    "    }\n"
    "    render();\n"
    "  }\n"
```

NEW, which replaces it:

```text
    "      if (busy) { queued = state; } else { fetchWindow(state, true); }\n"
    "    }\n"
    "    render();\n"
    "    pump();\n"
    "  }\n"
```


## H. PATCHES TO tests/service/svc_lazy.py (the `HARNESS` raw string; Task 1)

The harness gains fake timers (a virtual clock, ids, `clearTimeout`, an `advance` step that runs the due timers in order and drains promises after each), logs of every write to the text and the hidden property of the one status line, the in-flight request count per step and a snapshot taken right after an operation before any promise settles. Every patch is backward compatible: the 35 test items of the HEAD lazy file pass unchanged with the patched harness and the unedited chart.py (observed in planning). Each OLD occurs exactly once in the file.

**H1**. OLD, which must occur exactly once in tests/service/svc_lazy.py:

```javascript
  set hidden(v) { this._hidden = !!v; if (v) { this.attrmap.hidden = ''; } else { delete this.attrmap.hidden; } }
```

NEW:

```javascript
  set hidden(v) { if (this.hlog) { this.hlog.push(!!v); } this._hidden = !!v; if (v) { this.attrmap.hidden = ''; } else { delete this.attrmap.hidden; } }
```

**H2**. OLD, which must occur exactly once in tests/service/svc_lazy.py:

```javascript
  setAttribute(n, v) { this.attrmap[n] = String(v); }
```

NEW:

```javascript
  setAttribute(n, v) { if (this.hlog && n === 'hidden') { this.hlog.push(true); } this.attrmap[n] = String(v); }
```

**H3**. OLD, which must occur exactly once in tests/service/svc_lazy.py:

```javascript
  set textContent(v) { this.childNodes.forEach
```

NEW:

```javascript
  set textContent(v) { if (this.tlog) { this.tlog.push(String(v)); } this.childNodes.forEach
```

**H4**. OLD, which must occur exactly once in tests/service/svc_lazy.py:

```javascript
  const winL = {}; const win = { listeners: winL, addEventListener(t, f) { (winL[t] = winL[t] || []).push(f); }, setTimeout(f, ms) { timers.push({ f, ms }); return 1; } };
  const timers = [];
```

NEW:

```javascript
  const clock = { now: 0, next: 1 }; const timers = [];
  const winL = {}; const win = { listeners: winL, addEventListener(t, f) { (winL[t] = winL[t] || []).push(f); }, setTimeout(f, ms) { const t = { id: clock.next++, f, ms, due: clock.now + ms, live: true }; timers.push(t); return t.id; }, clearTimeout(id) { const t = timers.find((x) => x.id === id); if (t) { t.live = false; } } };
```

**H5**. OLD, which must occur exactly once in tests/service/svc_lazy.py:

```javascript
  return { root, byId, all, doc, loc, win, timers, log, pending, settle, sc };
```

NEW:

```javascript
  const st = byId['window-status']; if (st) { st.tlog = []; st.hlog = []; }
  return { root, byId, all, doc, loc, win, timers, clock, log, pending, settle, sc };
```

**H6**. OLD, which must occur exactly once in tests/service/svc_lazy.py:

```javascript
async function drain(n) { for (let i = 0; i < (n || 6); i += 1) { await tick(); } }
```

NEW:

```javascript
async function drain(n) { for (let i = 0; i < (n || 6); i += 1) { await tick(); } }
async function advance(run, ms) {
  const end = run.clock.now + ms;
  for (;;) {
    const due = run.timers.filter((t) => t.live && t.due <= end).sort((a, b) => a.due - b.due || a.id - b.id)[0];
    if (!due) { break; }
    run.clock.now = due.due; due.live = false; due.f(); await drain();
  }
  run.clock.now = end;
}
```

**H7**. OLD, which must occur exactly once in tests/service/svc_lazy.py:

```javascript
status: status ? { hidden: status.hidden, text: status.textContent } : null, groups: g,
```

NEW:

```javascript
status: status ? { hidden: status.hidden, text: status.textContent } : null, statusWrites: status ? status.tlog.slice() : [], statusHiddenWrites: status ? status.hlog.slice() : [], clock: run.clock.now, groups: g,
```

**H8**. OLD, which must occur exactly once in tests/service/svc_lazy.py:

```javascript
      if (op.op === 'timer') { run.timers[0].f(); }
```

NEW:

```javascript
      if (op.op === 'timer') { run.timers.filter((t) => t.ms === (cfg.reloadMs || 900000))[0].f(); }
      if (op.op === 'advance') { await advance(run, op.ms); }
```

**H9**. OLD, which must occur exactly once in tests/service/svc_lazy.py:

```javascript
    const steps = [{ snap: snap(run), fetches: run.log.fetches.slice(), writes: run.log.writes }];
```

NEW:

```javascript
    const steps = [{ snap: snap(run), fetches: run.log.fetches.slice(), writes: run.log.writes, inflight: run.pending.length }];
```

**H10**. OLD, which must occur exactly once in tests/service/svc_lazy.py:

```javascript
      await drain();
      steps.push({ snap: snap(run), fetches: run.log.fetches.slice(), writes: run.log.writes });
```

NEW:

```javascript
      const sync = { snap: snap(run), fetches: run.log.fetches.slice() };
      await drain();
      steps.push({ snap: snap(run), fetches: run.log.fetches.slice(), writes: run.log.writes, sync, inflight: run.pending.length });
```


## L. EDITS TO tests/service/test_svc_chart_lazy.py

### Task 1: helpers, `Shared.page` and the three tracer tests

1. Insert these helpers immediately before the line `def play(shared, tmp_path, scenarios, replies, **extra):` (two blank lines between the helpers and `def play`):

```python
def consts(script: str) -> dict[str, int]:
    """The numbers the served script names (``var NAME = 123;``), so the tests follow the script and not a copy."""
    return {name: int(value) for name, value in re.findall(r"var ([A-Z]+) = ([0-9]+);", script)}


def ring(position: int, last: int, radius: int) -> list[int]:
    """The positions around ``position`` on a bar of ``last + 1`` positions, nearest first, the earlier one first."""
    out: list[int] = []
    for d in range(1, radius + 1):
        out += [q for q in (position - d, position + d) if 0 <= q <= last]
    return out


def noted(snap: dict) -> str:
    return snap["status"]["text"]
```

2. In `Shared.__init__` replace the line

```python
        self.tree, self.script = page_tree(page_of(db, repo_root, 154, self.series))
```

with the two lines

```python
        self.page = page_of(db, repo_root, 154, self.series)
        self.tree, self.script = page_tree(self.page)
```

3. Insert these three tests immediately before the line pair `@needs_node` / `def test_a_series_click_fetches_the_layer_into_the_window_and_a_later_click_does_not_fetch` (two blank lines between each function):

```python
@needs_node
def test_a_fast_reply_never_shows_the_loading_note(shared, tmp_path):
    k = consts(shared.script)
    replies = shared.replies("1y", [76])
    ops = [
        {"op": "input", "span": "1y", "position": 76},
        {"op": "advance", "ms": k["DELAY"] + k["HOLD"] + 1000},
    ]
    out = play(shared, tmp_path, [{"name": "s", "hash": "", "ops": ops}], replies)["s"]
    _start, answered, later = out["steps"]
    assert answered["snap"]["wraps"] == later["snap"]["wraps"] == ["1y|2020-05"]
    assert all(step["snap"]["status"] == {"hidden": False, "text": ""} for step in out["steps"])
    assert later["snap"]["statusWrites"] == []  # the line was never written, not even with an empty text


@needs_node
def test_a_slow_reply_shows_the_note_after_the_delay_and_keeps_it_for_the_hold(shared, tmp_path):
    k = consts(shared.script)
    replies = shared.replies("1y", [76])
    ops = [
        {"op": "input", "span": "1y", "position": 76},
        {"op": "advance", "ms": k["DELAY"] - 1},
        {"op": "advance", "ms": 1},
        {"op": "settle"},
        {"op": "advance", "ms": k["HOLD"] - 1},
        {"op": "advance", "ms": 1},
    ]
    out = play(shared, tmp_path, [{"name": "s", "hash": "", "manual": True, "ops": ops}], replies)["s"]
    _start, asked, early, due, answered, still, over = out["steps"]
    assert [noted(s["snap"]) for s in (asked, early)] == ["", ""]  # nothing before the delay
    assert noted(due["snap"]) == LOADING_TEXT and due["snap"]["clock"] == k["DELAY"]
    assert due["snap"]["wraps"] == ["max|"]  # the previous chart stays under the note
    assert answered["snap"]["wraps"] == ["1y|2020-05"] and noted(answered["snap"]) == LOADING_TEXT
    assert noted(still["snap"]) == LOADING_TEXT  # the note stays for the hold after it appeared
    assert noted(over["snap"]) == "" and over["snap"]["clock"] == k["DELAY"] + k["HOLD"]
    assert over["snap"]["statusWrites"] == [LOADING_TEXT, ""]  # written twice in all: no flicker
    assert all(s["snap"]["statusHiddenWrites"] == [] for s in out["steps"])


@needs_node
def test_dragging_never_toggles_the_status_line_and_the_page_reserves_its_space(shared, tmp_path):
    k = consts(shared.script)
    last = len(shared.starts["1y"]) - 1
    replies = shared.replies("1y", range(0, last + 1))
    ops = [{"op": "input", "span": "1y", "position": p} for p in range(60, 90)]
    ops += [{"op": "advance", "ms": k["DELAY"] + k["HOLD"]}]
    for manual in (False, True):
        scenarios = [{"name": "s", "hash": "", "manual": manual, "ops": ops + ([{"op": "settle"}] * 5 if manual else [])}]
        out = play(shared, tmp_path, scenarios, replies)["s"]
        for step in out["steps"]:
            assert step["snap"]["status"]["hidden"] is False
            assert step["snap"]["statusHiddenWrites"] == [], manual
    page = shared.page
    assert '<p id="window-status" class="muted" role="status" aria-live="polite"></p>' in page
    assert "hidden" not in re.search(r'<p id="window-status"[^>]*>', page).group(0)
    assert page.count(chart.LAZY_STYLE) == 1 and page.count(chart.SHIFT_STYLE) == 1
    assert chart.LAZY_STYLE == "#window-status{margin:.25rem 0;min-height:1.25rem;line-height:1.25rem}\n"
    assert ".shift-note[hidden]{display:block;visibility:hidden}\n" in chart.SHIFT_STYLE
    assert "display" not in chart.LAZY_STYLE and chart.SHIFT_STYLE.count("display") == 1
    assert "status.hidden" not in shared.script
```

### Task 2: the six rewritten tests, the five other new tests and the script pin

4. Replace each of the six functions below, whole (from its decorator line, or its `def` line when it has none, down to the line before the next top-level `@`, `def`, `class` or `# --` line), with the block shown. Keep the function names exactly, except that the fast-drag test is renamed (record old to new in K201).

Replace `test_one_earlier_window_is_fetched_and_shown_end_to_end_under_the_stub_dom` by this:

```python
def test_one_earlier_window_is_fetched_and_shown_end_to_end_under_the_stub_dom(db, repo_root, long_world, tmp_path):
    page = page_of(db, repo_root, 154, long_world[4])
    tree, script = page_tree(page)
    replies = {}
    with rest_client(make_app(db, repo_root, operations=long_history_operations(154))) as client:
        for start in ("2020-04", "2020-05", "2020-06"):
            url = window_url("1y", start)
            status, _headers, raw = fetch(client, url, None)
            assert status == 200
            text = raw.decode("utf-8")
            replies[url] = {"status": 200, "body": text, "tree": reply_tree(text)}
    scenarios = [
        {
            "name": "drag",
            "hash": "",
            "ops": [{"op": "input", "span": "1y", "position": 76}, {"op": "change", "span": "1y"}],
        }
    ]
    out = run(tmp_path, script, tree, replies, scenarios)["drag"]
    start, dragged, released = out["steps"]
    assert start["snap"]["wraps"] == ["max|"]
    assert start["fetches"] == ["/v1/history"]
    radius = consts(script)["RADIUS"]
    assert len(dragged["fetches"]) == 1 + 2 * radius  # the wanted window, then the ring around it (the rest answer 404)
    assert dragged["fetches"][:3] == [window_url("1y", s) for s in ("2020-05", "2020-04", "2020-06")]  # wanted, then nearest
    assert dragged["snap"]["wraps"] == ["1y|2020-05"]
    assert dragged["snap"]["shownSvgs"] == 2  # the chart and its markers
    assert dragged["snap"]["status"] == {"hidden": False, "text": ""}
    assert dragged["snap"]["groups"]["1y"]["value"] == "76"
    assert dragged["snap"]["groups"]["1y"]["read"] == "2020-05 to 2021-04"
    assert dragged["writes"] == 0  # a drag previews, only the release writes the hash
    assert released["writes"] == 1
    assert out["hash"] == "#span=1y&from=2020-05"
    assert out["sinks"] == [] and out["reloads"] == 0
```

Replace `test_the_window_cache_is_bounded_and_max_is_never_evicted` by this:

```python
@needs_node
def test_the_window_cache_is_bounded_and_max_is_never_evicted(shared, tmp_path):
    k = consts(shared.script)
    positions = list(range(40, 100))
    replies = shared.replies("1y", range(40 - k["RADIUS"], 100 + k["RADIUS"] + 1))
    ops = [{"op": "input", "span": "1y", "position": p} for p in positions]
    scenarios = [{"name": "s", "hash": "", "ops": [*ops, {"op": "advance", "ms": 5000}, {"op": "sethash", "hash": ""}]}]
    out = play(shared, tmp_path, scenarios, replies)["s"]
    held = [len(step["snap"]["holder"]) for step in out["steps"]]
    assert max(held) <= k["LIMIT"], held
    assert held[-3] == k["LIMIT"]  # the slide ends with a full cache
    resting = out["steps"][-2]
    assert resting["fetches"] == [] and held[-2] == k["LIMIT"]  # at rest the ring is held: nothing is fetched again and again
    last = out["steps"][-1]
    assert last["snap"]["wraps"] == ["max|"] and last["fetches"] == []
    assert "max|" not in last["snap"]["holder"]
    assert len(positions) > k["LIMIT"]
```

Replace `test_a_fast_drag_asks_for_one_wanted_window_and_then_the_last_position` by this (renamed from `test_a_fast_drag_asks_for_one_wanted_window_and_then_the_last_position`):

```python
@needs_node
def test_a_drag_across_thirty_positions_shows_the_previous_chart_and_then_the_final_one(shared, tmp_path):
    k = consts(shared.script)
    last = len(shared.starts["1y"]) - 1
    positions = list(range(60, 90))
    around = ring(89, last, k["RADIUS"])
    replies = shared.replies("1y", [60, 89, *around])
    ops = [{"op": "input", "span": "1y", "position": p} for p in positions] + [{"op": "settle"}] * 40
    out = play(shared, tmp_path, [{"name": "s", "hash": "", "manual": True, "ops": ops}], replies)["s"]
    steps = out["steps"][1:]
    drag, rest = steps[: len(positions)], steps[len(positions) :]
    assert all(step["snap"]["wraps"] == ["max|"] and step["snap"]["shownSvgs"] == 2 for step in drag)  # the previous chart
    assert [step["fetches"] for step in drag] == [[shared.url("1y", 60)]] + [[]] * 29  # one wanted window, none between
    assert [step["snap"]["groups"]["1y"]["value"] for step in drag] == [str(p) for p in positions]
    assert all(step["writes"] == 0 for step in drag)  # a drag only previews
    asked = [url for step in rest for url in step["fetches"]]
    assert rest[0]["snap"]["wraps"] == ["max|"]  # the reply for position 60 came after the thumb had left it
    assert asked[0] == shared.url("1y", 89)  # the last position, then the ring around it, nearest first
    assert asked[1:] == [shared.url("1y", q) for q in around]
    assert len(asked) + 1 <= 2 + 2 * k["RADIUS"]  # the drag asked for 60 and 89 and the ring, nothing else
    assert rest[-1]["snap"]["wraps"] == ["1y|" + shared.start_at("1y", 89)]  # the final chart
    assert max(step["inflight"] for step in out["steps"]) <= 1 + k["AHEAD"]
    assert all(len(step["fetches"]) <= k["AHEAD"] for step in rest[1:])  # no round asks for more than the limit
    assert out["steps"][-1]["writes"] == 0
```

Replace `test_neighbours_are_fetched_when_idle_and_a_failed_one_is_not_asked_again` by this:

```python
@needs_node
def test_neighbours_are_fetched_when_idle_and_a_failed_one_is_not_asked_again(shared, tmp_path):
    k = consts(shared.script)
    last = len(shared.starts["1y"]) - 1
    replies = shared.replies("1y", [q for q in [76, *ring(76, last, k["RADIUS"]), 59, 58] if q != 75])
    replies[shared.url("1y", 75)] = {"fail": True}
    ops = [
        {"op": "input", "span": "1y", "position": 76},
        {"op": "input", "span": "1y", "position": 74},
        {"op": "input", "span": "1y", "position": 75},
    ]
    out = play(shared, tmp_path, [{"name": "s", "hash": "", "ops": ops}], replies)["s"]
    _start, first, second, third = out["steps"]
    assert first["fetches"] == [shared.url("1y", p) for p in [76, *ring(76, last, k["RADIUS"])]]  # wanted, then nearest first
    assert second["fetches"] == [shared.url("1y", 59), shared.url("1y", 58)]  # the failed 75 is not asked for again
    assert third["fetches"] == [shared.url("1y", 75)]  # the reader drags to it: asked for again
    assert third["snap"]["status"] == {"hidden": False, "text": FAILED_TEXT}
```

Replace `test_loading_and_failed_states_use_the_fixed_strings_and_keep_the_previous_chart` by this:

```python
@needs_node
def test_loading_and_failed_states_use_the_fixed_strings_and_keep_the_previous_chart(shared, tmp_path):
    k = consts(shared.script)
    replies = shared.replies("1y", [76, 60])
    replies[shared.url("1y", 50)] = {"status": 404, "body": "", "tree": None}
    ops = [
        {"op": "input", "span": "1y", "position": 76},
        {"op": "advance", "ms": k["DELAY"]},
        {"op": "settle"},
        {"op": "advance", "ms": k["HOLD"]},
        {"op": "input", "span": "1y", "position": 50},
        {"op": "settle"},
        {"op": "input", "span": "1y", "position": 60},
        {"op": "settle"},
        {"op": "advance", "ms": k["HOLD"]},
    ]
    out = play(shared, tmp_path, [{"name": "s", "hash": "", "manual": True, "ops": ops}], replies)["s"]
    _start, asked, loading, shown, held, failing, failed, loading2, good, cleared = out["steps"]
    assert noted(asked["snap"]) == ""  # a reply within the delay needs no note
    assert loading["snap"]["status"] == {"hidden": False, "text": LOADING_TEXT}
    assert loading["snap"]["wraps"] == ["max|"] and loading["snap"]["shownSvgs"] == 2  # the previous chart stays
    assert shown["snap"]["wraps"] == ["1y|2020-05"] and noted(shown["snap"]) == LOADING_TEXT  # held, not flashed
    assert noted(held["snap"]) == ""  # the hold is over and nothing is wanted
    assert failing["snap"]["status"] == {"hidden": False, "text": ""}  # a new wait starts again from the delay
    assert failed["snap"]["status"] == {"hidden": False, "text": FAILED_TEXT}  # a failure is shown at once
    assert failed["snap"]["wraps"] == ["1y|2020-05"] and failed["writes"] == 0
    assert failed["fetches"] == []  # a window in view that failed stops the prefetch: a failing server is not asked 32 times
    assert loading2["snap"]["status"]["text"] == LOADING_TEXT  # the note is already up: it only changes its words
    assert good["snap"]["wraps"] == ["1y|" + shared.start_at("1y", 60)]
    assert noted(good["snap"]) == LOADING_TEXT and noted(cleared["snap"]) == ""  # held for its minimum, then gone
    assert out["hash"] == "" and out["sinks"] == []
```

Replace `test_a_reload_with_a_hash_fetches_only_the_window_in_view_and_keeps_the_hash` by this:

```python
@needs_node
def test_a_reload_with_a_hash_fetches_only_the_window_in_view_and_keeps_the_hash(shared, tmp_path):
    k = consts(shared.script)
    last = len(shared.starts["1y"]) - 1
    hash_text = f"#span=1y&from=2020-05&ctx={FIRST_KEY}"
    replies = shared.replies("1y", [75, 76, 77], FIRST_KEY)
    ops = [{"op": "timer"}]
    scenarios = [
        {"name": "first", "hash": hash_text, "ops": ops},
        {"name": "second", "hash": hash_text, "ops": ops},
    ]
    out = play(shared, tmp_path, scenarios, replies, history=shared.history_points())
    first = out["first"]
    start = first["steps"][0]
    wanted = shared.url("1y", 76, FIRST_KEY)
    assert start["fetches"][0] == wanted and "/v1/history" in start["fetches"]
    around = {shared.url("1y", q, FIRST_KEY) for q in ring(76, last, k["RADIUS"])}
    assert set(start["fetches"]) == {wanted, "/v1/history", *around}  # the window in view, then the ring around it
    assert start["writes"] == 0
    assert start["snap"]["wraps"] == ["1y|2020-05"] and start["snap"]["groups"]["1y"]["read"] == "2020-05 to 2021-04"
    assert [layer.split(":")[:2] for layer in start["snap"]["layers"]] == [["div", FIRST_KEY], ["p", FIRST_KEY]]
    assert first["timers"].count(900_000) == 1 and first["reloads"] == 1
    assert first["hash"] == hash_text
    assert out["second"]["steps"][0]["snap"] == start["snap"] and out["second"]["steps"][1]["fetches"] == []
```


5. Insert these five tests immediately before the same `@needs_node` / `def test_a_series_click_fetches_...` pair (after the three of Task 1; two blank lines between each function):

```python
@needs_node
def test_prefetch_goes_outward_from_the_window_in_view_nearest_first(shared, tmp_path):
    k = consts(shared.script)
    last = len(shared.starts["1y"]) - 1
    around = ring(76, last, k["RADIUS"])
    replies = shared.replies("1y", [76, *around])
    out = play(shared, tmp_path, [{"name": "s", "hash": "", "ops": [{"op": "input", "span": "1y", "position": 76}]}], replies)["s"]
    assert out["steps"][1]["fetches"] == [shared.url("1y", q) for q in [76, *around]]
    assert around[:6] == [75, 77, 74, 78, 73, 79]
    # at the latest window only the earlier side exists: the first drag has its windows waiting
    tail = [last - d for d in range(1, k["RADIUS"] + 1)]
    replies = shared.replies("1y", [last, *tail])
    out = play(shared, tmp_path, [{"name": "s", "hash": "#span=1y", "ops": []}], replies)["s"]
    assert [u for u in out["steps"][0]["fetches"] if u != "/v1/history"] == [shared.url("1y", q) for q in [last, *tail]]
    # a span with few positions is covered whole: nine five year starts, the ring stops at the ends
    five_last = len(shared.starts["5y"]) - 1
    replies = shared.replies("5y", range(0, five_last + 1))
    out = play(shared, tmp_path, [{"name": "s", "hash": "#span=5y&from=" + shared.start_at("5y", 4), "ops": []}], replies)["s"]
    asked = [u for u in out["steps"][0]["fetches"] if u != "/v1/history"]
    assert asked == [shared.url("5y", q) for q in [4, *ring(4, five_last, k["RADIUS"])]] and len(asked) == five_last + 1


@needs_node
def test_prefetch_waits_for_the_wanted_window_and_never_exceeds_the_parallel_limit(shared, tmp_path):
    k = consts(shared.script)
    last = len(shared.starts["1y"]) - 1
    around = ring(76, last, k["RADIUS"])
    replies = shared.replies("1y", [76, *around])
    ops = [{"op": "input", "span": "1y", "position": 76}] + [{"op": "settle"}] * (len(around) + 3)
    out = play(shared, tmp_path, [{"name": "s", "hash": "", "manual": True, "ops": ops}], replies)["s"]
    _start, asked, *rest = out["steps"]
    assert asked["fetches"] == [shared.url("1y", 76)] and asked["inflight"] == 1  # nothing else while it is awaited
    assert [len(s["fetches"]) for s in rest[:3]] == [k["AHEAD"]] * 3  # then AHEAD at a time, nearest first
    assert max(s["inflight"] for s in out["steps"]) <= k["AHEAD"]
    flat = [u for s in out["steps"] for u in s["fetches"] if u != "/v1/history"]
    assert flat == [shared.url("1y", q) for q in [76, *around]]
    assert out["steps"][-1]["inflight"] == 0 and out["steps"][-1]["fetches"] == []  # and then it stops


@needs_node
def test_prefetch_never_starts_while_a_wanted_request_is_in_flight(shared, tmp_path):
    k = consts(shared.script)
    last = len(shared.starts["1y"]) - 1
    held = [76, *ring(76, last, k["RADIUS"])]
    replies = shared.replies("1y", [*held, 40, 59, 58, 57, 56, 55, 54])
    ops = [{"op": "input", "span": "1y", "position": 76}] + [{"op": "settle"}] * (len(held) + 2)
    ops += [
        {"op": "input", "span": "1y", "position": 40},  # not held: asked for at once
        {"op": "input", "span": "1y", "position": 70},  # held: shown at once, and nothing is fetched while 40 is awaited
        {"op": "settle"},
    ]
    out = play(shared, tmp_path, [{"name": "s", "hash": "", "manual": True, "ops": ops}], replies)["s"]
    *_before, far, near, answered = out["steps"]
    assert far["fetches"] == [shared.url("1y", 40)] and far["inflight"] == 1
    assert near["fetches"] == [] and near["inflight"] == 1
    assert near["snap"]["wraps"] == ["1y|" + shared.start_at("1y", 70)]
    assert answered["fetches"][:1] == [shared.url("1y", 59)]  # the answer arrives, then the ring around 70 resumes
    assert answered["snap"]["wraps"] == near["snap"]["wraps"]  # the late window for position 40 is not shown


@needs_node
def test_a_cached_window_is_shown_at_once_and_without_a_request_for_it(shared, tmp_path):
    k = consts(shared.script)
    last = len(shared.starts["1y"]) - 1
    replies = shared.replies("1y", [76, *ring(76, last, k["RADIUS"]), *ring(70, last, k["RADIUS"])])
    ops = [{"op": "input", "span": "1y", "position": 76}, {"op": "input", "span": "1y", "position": 70}]
    out = play(shared, tmp_path, [{"name": "s", "hash": "", "ops": ops}], replies)["s"]
    moved = out["steps"][2]
    assert moved["sync"]["snap"]["wraps"] == ["1y|" + shared.start_at("1y", 70)]  # shown before any reply could arrive
    assert moved["sync"]["snap"]["shownSvgs"] == 2 and moved["sync"]["snap"]["status"]["text"] == ""
    assert shared.url("1y", 70) not in moved["sync"]["fetches"] + moved["fetches"]  # it was held: no request for it


def test_the_smoothness_numbers_are_the_planned_ones_and_hold_together(shared):
    k = consts(shared.script)
    assert {name: k[name] for name in ("LIMIT", "RADIUS", "AHEAD", "DELAY", "HOLD")} == {
        "LIMIT": 48, "RADIUS": 16, "AHEAD": 2, "DELAY": 300, "HOLD": 500,
    }  # fmt: skip
    assert k["LIMIT"] >= 2 * k["RADIUS"] + 1 + 8  # the ring and the window in view fit with room for other spans
    assert 1 <= k["AHEAD"] <= 2 and k["DELAY"] < k["HOLD"] < 1000
```

6. Replace the two pin lines near the top of the file (the sha256 and the byte count of the lazy script) by the new ones:

```python
LAZY_SCRIPT_SHA256 = "d1f278b143b20a1f4381aeb8c3cf3ca3edb32dafb1c342fbe1f9fbf7798e3473"
LAZY_SCRIPT_BYTES = 13_867
```

with

```python
LAZY_SCRIPT_SHA256 = "3e92dc428b5fed1ba1f3f91a572b0e2607f1520c9e94664a703776a0007f9036"
LAZY_SCRIPT_BYTES = 14_891
```

## X. EDITS TO THE OTHER TWO TEST FILES (Task 3; unified diffs of the drafted files against HEAD; apply each hunk with the Edit tool)

Derive each pinned value first: run the unedited file, read the observed value from the failing assertion (use `-vv` when pytest abbreviates it) and compare it with the `+` line of the hunk; they must be equal. A pin whose observed value differs from the drafted value is a STOP (report both). The hashes of the two styles and of the script are also printed by the Task 1 and Task 2 verify commands.

### tests/service/test_svc_chart_context.py

```diff
--- a/tests/service/test_svc_chart_context.py
+++ b/tests/service/test_svc_chart_context.py
@@ -57,4 +57,4 @@
     4: "5b0ae71eb17ded0fb3730d5616b4320eb177ad1386bf26684f4b5a1bb020b046",
-    13: "6290aee19a4bfb0fa889c25e7e58c06ba040ae6f8a397f0e69d163cbd548ec56",
-    130: "c6adfe95f582472e398087f8c20d5f1cdf3d72141f37b1e31d0b7de7daed9b91",
+    13: "8c6530d231a66b487040ab84767a7b26d05619508ce15994e4b104cc090a7e66",
+    130: "2e6e2e36a075cc88536bf47a90501b22647e7a174d687d9602de46352653ba8d",
     0: "392938b186d333b1bd6fb186611a36f6c0db5cc17350f1f7d475649a08690873",
@@ -751,5 +751,5 @@
     style = re.search(r"<style nonce=\"n\">\n(.*?)</style>", page([sp_like()]), re.DOTALL).group(1)
-    assert style == chart.STYLE + chart.CONTEXT_STYLE + chart.SHIFT_STYLE
+    assert style == chart.STYLE + chart.CONTEXT_STYLE + chart.SHIFT_STYLE + chart.LAZY_STYLE
     plain = re.search(r"<style nonce=\"n\">\n(.*?)</style>", page([]), re.DOTALL).group(1)
-    assert plain == chart.STYLE + chart.SHIFT_STYLE
+    assert plain == chart.STYLE + chart.SHIFT_STYLE + chart.LAZY_STYLE
     assert "display" not in chart.CONTEXT_STYLE and "display:none" not in chart.CONTEXT_STYLE
```

### tests/service/test_svc_chart_shift.py

The `run_node` driver edit makes the five reload tests unedited: the reload timer is now one of two timers (the 300 ms note timer and the reload timer), so the driver counts the timers whose delay is `RELOAD_MS` and reports that delay.

```diff
--- a/tests/service/test_svc_chart_shift.py
+++ b/tests/service/test_svc_chart_shift.py
@@ -67,8 +67,8 @@
     "plain": {
-        13: "6290aee19a4bfb0fa889c25e7e58c06ba040ae6f8a397f0e69d163cbd548ec56",
-        130: "c6adfe95f582472e398087f8c20d5f1cdf3d72141f37b1e31d0b7de7daed9b91",
+        13: "8c6530d231a66b487040ab84767a7b26d05619508ce15994e4b104cc090a7e66",
+        130: "2e6e2e36a075cc88536bf47a90501b22647e7a174d687d9602de46352653ba8d",
     },
     "two": {
-        13: "fda024aad8e81214b5385360b77cf25189e713f187784136a13f4058802eacaa",
-        130: "7cce2976e46c6070913004abc97ca84fe4047f68b08277eea3f24a5d73ea6cc5",
+        13: "dfd90b33cf74c5c151f3cada007c052741f0bdbcead33f032c94e35b8bc5dd81",
+        130: "4ce1a3efd08198ddc1b5619ecf2f0a0e6f8408fe249843fc358a5aaefd17c02a",
     },
@@ -80,5 +80,6 @@
 }
-LAZY_SCRIPT_SHA256 = "d1f278b143b20a1f4381aeb8c3cf3ca3edb32dafb1c342fbe1f9fbf7798e3473"  # the lazy script, K197
+LAZY_SCRIPT_SHA256 = "3e92dc428b5fed1ba1f3f91a572b0e2607f1520c9e94664a703776a0007f9036"  # the lazy script, K200
 # Observed after the last edit of the shift script (not planner values); the plain and context variants are unchanged.
-SHIFT_STYLE_HASH = "48d259c11960e173d0fbe7d155d91a6f3368513c3437ceeffb7ec8e558e0b34e"
+SHIFT_STYLE_HASH = "dfd10d7ee03caea1c71f1c69747516d4477e569313608f0e1b6d6ecd39b5fe62"
+LAZY_STYLE_HASH = "d9c1f197ebe9520bf929d5183b060a3e3f1b4d8ce81454040013086aa18919e8"
 STYLE_HASH = "6c041664efff8c6c0abe5c82c9d31fee6a8d246b5b506b3769a2e8d5f129067a"
@@ -355,3 +356,3 @@
     assert second.note == "Shifted window: a view of stored history, not the latest five years."
-    assert chart.SHIFT_STYLE.count("\n") == 5
+    assert chart.SHIFT_STYLE.count("\n") == 6
     assert chart.SHIFT_STYLE == (
@@ -362,4 +363,5 @@
         ".shift-note{margin:.25rem 0}\n"
+        ".shift-note[hidden]{display:block;visibility:hidden}\n"
     )
-    assert "display" not in chart.SHIFT_STYLE
+    assert chart.SHIFT_STYLE.count("display") == 1 and "display:none" not in chart.SHIFT_STYLE  # only the reserve of the hidden note
     assert "#shift" not in chart.SHIFT_STYLE and "select" not in chart.SHIFT_STYLE
@@ -843,3 +845,3 @@
         out["reload " + h] = {
-            "delay": timed["timers"][0], "timers": len(timed["timers"]), "reloads": timed["reloads"], "hash": timed["hash"],
+            "delay": chart.RELOAD_MS if chart.RELOAD_MS in timed["timers"] else None, "timers": timed["timers"].count(chart.RELOAD_MS), "reloads": timed["reloads"], "hash": timed["hash"],
             "same": old_snap(again["fresh " + h]["steps"][0]["snap"]) == old_snap(timed["steps"][0]["snap"]),
@@ -2175,3 +2177,3 @@
 def test_the_new_style_and_script_are_pinned_and_the_old_ones_stay():
-    assert sha(chart.SHIFT_STYLE) == SHIFT_STYLE_HASH
+    assert sha(chart.SHIFT_STYLE) == SHIFT_STYLE_HASH and sha(chart.LAZY_STYLE) == LAZY_STYLE_HASH
     lazy = chart._script("n", lazy=True)
```

## T. TEST DISPOSITION (every existing test that fails by design; `pgu-red.txt` holds these 20 names)

Write the names to `${TMPDIR:-/tmp}/pgu-red.txt` once, in Task 1 step 1, with:

```bash
printf '%s\n' test_a_context_with_nothing_usable_leaves_the_page_unchanged test_a_fast_drag_asks_for_one_wanted_window_and_then_the_last_position test_a_reload_with_a_hash_fetches_only_the_window_in_view_and_keeps_the_hash test_a_series_with_no_span_at_all_has_no_button_no_layer_and_the_pinned_page test_hostile_keys_labels_and_citations_never_reach_the_page test_legacy_ecb_key_in_a_caller_object_gives_the_pinned_page_bytes test_loading_and_failed_states_use_the_fixed_strings_and_keep_the_previous_chart test_neighbours_are_fetched_when_idle_and_a_failed_one_is_not_asked_again test_one_earlier_window_is_fetched_and_shown_end_to_end_under_the_stub_dom test_the_lazy_page_with_two_series_has_the_pinned_bytes_and_the_head_max_wrapper test_the_lazy_page_without_context_has_the_pinned_bytes_and_the_head_max_wrapper test_the_lazy_script_is_ascii_pinned_and_free_of_markup_sinks test_the_new_style_and_script_are_pinned_and_the_old_ones_stay test_the_reload_keeps_a_shifted_five_year_window_and_an_unknown_start_resets test_the_reload_keeps_a_shifted_window_and_a_latest_year_reader_stays_on_the_latest_year test_the_reload_timer_reloads_once_keeps_the_hash_and_a_fresh_run_reproduces_the_state test_the_shift_constants_and_the_style_suffix test_the_style_grows_only_when_a_series_is_offered test_the_window_cache_is_bounded_and_max_is_never_evicted test_without_context_the_lazy_page_has_the_pinned_bytes_and_the_head_wrappers | sort -u > "${TMPDIR:-/tmp}/pgu-red.txt"
```

| # | File | Function | Red at the end of | Why it fails by design | How its claim is kept |
|---|------|----------|-------------------|------------------------|-----------------------|
| 1 | `test_svc_chart_lazy.py` | `test_one_earlier_window_is_fetched_and_shown_end_to_end_under_the_stub_dom` | Task 1 | asserts the old two neighbour requests after the wanted one and a hidden status line | rewritten (Task 2, L item 4): the wanted window first and then the ring around it, nearest first (1 + 2 * RADIUS requests, the rest answer 404); the status line is present with an empty text; the shown chart and its marks, the read-out, no hash write on a drag, one write on release and no sink are unchanged |
| 2 | `test_svc_chart_lazy.py` | `test_the_lazy_script_is_ascii_pinned_and_free_of_markup_sinks` | Task 1 | pins the old script (13,867 bytes and its sha256) | the two pin constants move to 14,891 bytes and the new sha256 (L item 6); ASCII, no sink, no double slash, no arrow function, no backtick and `node --check` are unchanged |
| 3 | `test_svc_chart_lazy.py` | `test_the_window_cache_is_bounded_and_max_is_never_evicted` | Task 2 (green at the end of Task 1) | holds the literal 12 against the new limit | rewritten: the limit is read from the served script (48); at most LIMIT windows at every step of a 60 position slide, full at the end, Max never evicted, a reset to the empty hash shows Max with no request; added: nothing is fetched at rest |
| 4 | `test_svc_chart_lazy.py` | `test_a_fast_drag_asks_for_one_wanted_window_and_then_the_last_position` | Task 2 (green at the end of Task 1) | expects two requests in all (no ring) and 20 positions | rewritten and RENAMED to test_a_drag_across_thirty_positions_shows_the_previous_chart_and_then_the_final_one: one wanted request in the drag and none between positions, then the last position, then its ring in order; adds that the previous chart stays throughout and that no more than 1 + AHEAD are in flight |
| 5 | `test_svc_chart_lazy.py` | `test_neighbours_are_fetched_when_idle_and_a_failed_one_is_not_asked_again` | Task 2 (green at the end of Task 1) | expects one earlier and one later neighbour only | rewritten: the ring is asked nearest first when idle, a failed window is not asked again at the next rest and is asked again when the reader drags to it, and then shows the failure text |
| 6 | `test_svc_chart_lazy.py` | `test_loading_and_failed_states_use_the_fixed_strings_and_keep_the_previous_chart` | Task 1 | expects the note at once, before the reply, in a visible status line | rewritten: the two fixed strings, the previous chart kept, no hash write, a good reply clears the note; the note now appears after DELAY and is kept HOLD, a failure is shown at once, and a failing window in view stops the prefetch |
| 7 | `test_svc_chart_lazy.py` | `test_a_reload_with_a_hash_fetches_only_the_window_in_view_and_keeps_the_hash` | Task 1 | takes the first timer for the reload timer and expects two neighbours | rewritten: the window in view and its ring (and the history) and nothing else, no hash write, the layer held, exactly one reload timer of 900,000 ms found by its delay, a second fresh run gives the same state |
| 8 | `test_svc_chart_context.py` | `test_without_context_the_lazy_page_has_the_pinned_bytes_and_the_head_wrappers` | Task 1 | pins the page text (13 and 130 months); the status line, the style and the script bytes changed | pin values moved (X): the page pins `PAGE_HASHES[13]` and `[130]` now restate the new page; the head-wrapper claim is unchanged |
| 9 | `test_svc_chart_context.py` | `test_a_context_with_nothing_usable_leaves_the_page_unchanged` | Task 1 | same page pin | pin values moved (same two values); the claim (an unusable context changes nothing) is unchanged |
| 10 | `test_svc_chart_context.py` | `test_a_series_with_no_span_at_all_has_no_button_no_layer_and_the_pinned_page` | Task 1 | same page pin | pin value moved (same value); the no-button and no-layer claims are unchanged |
| 11 | `test_svc_chart_context.py` | `test_hostile_keys_labels_and_citations_never_reach_the_page` | Task 1 | same page pin | pin value moved (same value); the hostile-text claims are unchanged |
| 12 | `test_svc_chart_context.py` | `test_legacy_ecb_key_in_a_caller_object_gives_the_pinned_page_bytes` | Task 1 | same page pins | pin values moved (same values); the legacy-key claim is unchanged |
| 13 | `test_svc_chart_context.py` | `test_the_style_grows_only_when_a_series_is_offered` | Task 1 | expects the page style to be STYLE plus CONTEXT_STYLE plus SHIFT_STYLE; a lazy page now ends with LAZY_STYLE | both expectations gain `chart.LAZY_STYLE` at the end; the claim (the style grows only when a series is offered) is unchanged |
| 14 | `test_svc_chart_shift.py` | `test_the_shift_constants_and_the_style_suffix` | Task 1 | expects SHIFT_STYLE to have five lines and no `display` at all | six lines with the reserve rule; exactly one `display` and no `display:none`, with a comment that it is only the reserve of the hidden note |
| 15 | `test_svc_chart_shift.py` | `test_the_lazy_page_without_context_has_the_pinned_bytes_and_the_head_max_wrapper` | Task 1 | pins the lazy page text (plain) | pin values moved (X); the head Max wrapper claim is unchanged |
| 16 | `test_svc_chart_shift.py` | `test_the_lazy_page_with_two_series_has_the_pinned_bytes_and_the_head_max_wrapper` | Task 1 | pins the lazy page text (two series) | pin values moved (X); the head Max wrapper claim is unchanged |
| 17 | `test_svc_chart_shift.py` | `test_the_new_style_and_script_are_pinned_and_the_old_ones_stay` | Task 1 | pins the old SHIFT_STYLE hash and the old lazy script hash | SHIFT_STYLE_HASH and LAZY_SCRIPT_SHA256 move, LAZY_STYLE_HASH is added and asserted; the plain and context scripts and STYLE and CONTEXT_STYLE pins are unchanged and stay asserted |
| 18 | `test_svc_chart_shift.py` | `test_the_reload_keeps_a_shifted_five_year_window_and_an_unknown_start_resets` | Task 1 | the node driver takes the first timer for the reload timer; the note timer is now first | driver edit only (X): it counts the timers whose delay is `RELOAD_MS` and reports that delay; the assertions are untouched |
| 19 | `test_svc_chart_shift.py` | `test_the_reload_keeps_a_shifted_window_and_a_latest_year_reader_stays_on_the_latest_year` | Task 1 | same driver | same driver edit; the assertions are untouched |
| 20 | `test_svc_chart_shift.py` | `test_the_reload_timer_reloads_once_keeps_the_hash_and_a_fresh_run_reproduces_the_state` | Task 1 | same driver | same driver edit; the assertions are untouched |

The failing functions found by the gate must be a subset of this table at every step: 17 of them at the end of Task 1 (rows 1, 2, 6 and 7 of the lazy file and all of context and shift), 13 at the end of Task 2 (all of context and shift), none at the end of Task 3. Any failing function outside the table is a STOP: report its name and the assertion, change nothing more. The remaining files of the gate (`test_svc_chart_page.py`, `test_svc_chart_gzip.py`, `test_svc_chart_cache.py`, `test_svc_chart_store.py`, `test_svc_chart_svg.py`) pass unedited at every step (observed in planning).

Unchanged tests that exercise the same code and stay green unedited (observed in planning): the nine items of `test_a_hostile_reply_is_refused_and_the_previous_chart_stays`, the series-click, hostile-hash, hover, marker and legend tests of the lazy file, and every route test.

## M. MUTATION RUNNER AND ROWS (Task 2)

Write this file to `${TMPDIR:-/tmp}/pgu-mutate.py` (outside the repository) and run it from the repository root. It edits `src/gli/chart.py` in place row by row, runs only the named tests of the lazy file, restores the file after every row (also on error) and compares its sha256. Each row's second and third strings are the OLD and NEW text; the first string of a row names it.

```python
"""Mutation runner of quick 261214-pgu (kept outside the repository): edits src/gli/chart.py in place, runs the named
tests of tests/service/test_svc_chart_lazy.py, restores the file and checks its sha256 after every row.

Usage from the repository root:  .venv/bin/python -I "${TMPDIR:-/tmp}/pgu-mutate.py" [M1 M2 ...]   (no argument: every row)
It prints and logs one line per row to ${TMPDIR:-/tmp}/pgu-mutations.txt: the row, then the failed test names.
A row whose anchor does not occur exactly once is reported as ANCHOR COUNT and is a stop.
"""

from __future__ import annotations

import hashlib
import os
import subprocess
import sys
from pathlib import Path

CHART = Path("src/gli/chart.py")
PY = ".venv/bin/python"
LOG = Path(os.environ.get("TMPDIR", "/tmp")) / "pgu-mutations.txt"

# (row, old text, new text, test-name substrings; a failure of any of them in the lazy file is the proof)
MUTATIONS = [
    (
        "M1 note shown at once, no delay",
        '"    } else if (waitTimer === null) {\\n"\n    "      waitTimer = window.setTimeout(function () {\\n"\n    "        waitTimer = null;\\n"\n    "        var now = needed(current);\\n"\n    "        if (now !== null && !failed[now]) { show(LOADING); }\\n"\n    "      }, DELAY);\\n"\n    "    }\\n"',
        '"    } else {\\n"\n    "      show(LOADING);\\n"\n    "    }\\n"',
        ["test_a_fast_reply_never_shows", "test_a_slow_reply_shows", "test_loading_and_failed"],
    ),
    (
        "M2 no minimum hold",
        "if (lit && !holding) { status.textContent = ''; lit = false; }",
        "if (lit) { status.textContent = ''; lit = false; }",
        ["test_a_slow_reply_shows", "test_loading_and_failed"],
    ),
    (
        "M3 status line toggled with hidden again",
        '"    inform(want);\\n"',
        '"    if (status) { status.hidden = want === null; }\\n"\n    "    inform(want);\\n"',
        ["test_dragging_never_toggles"],
    ),
    (
        "M4 ring order later side first",
        "[p - d, p + d].forEach",
        "[p + d, p - d].forEach",
        ["test_prefetch_goes_outward", "test_neighbours_are_fetched", "test_a_drag_across_thirty", "test_one_earlier_window"],
    ),
    (
        "M5 cache limit raised out of reach",
        "var LIMIT = 48;",
        "var LIMIT = 4800;",
        ["test_the_window_cache_is_bounded", "test_the_smoothness_numbers"],
    ),
    (
        "M6 parallel limit raised",
        "var AHEAD = 2;",
        "var AHEAD = 6;",
        ["test_prefetch_waits_for_the_wanted", "test_a_drag_across_thirty", "test_the_smoothness_numbers"],
    ),
    (
        "M6b parallel counter never counts",
        "if (wanted) { busy = true; } else { ahead += 1; }",
        "if (wanted) { busy = true; }",
        ["test_prefetch_waits_for_the_wanted", "test_a_drag_across_thirty"],
    ),
    (
        "M7 prefetch while a wanted request is in flight",
        "if (busy || queued !== null || needed(current) !== null) { return; }",
        "if (needed(current) !== null) { return; }",
        ["test_prefetch_never_starts_while_a_wanted"],
    ),
    (
        "M8 radius raised",
        "var RADIUS = 16;",
        "var RADIUS = 40;",
        ["test_prefetch_goes_outward", "test_a_drag_across_thirty", "test_the_smoothness_numbers"],
    ),
    (
        "M9 cached window not shown at once",
        '"    render();\\n"\n    "    pump();\\n"\n    "  }\\n"\n    "  function position(g) {\\n"',
        '"    if (want !== null) { render(); }\\n"\n    "    pump();\\n"\n    "  }\\n"\n    "  function position(g) {\\n"',
        ["test_a_cached_window_is_shown_at_once", "test_prefetch_never_starts_while_a_wanted", "test_the_window_cache_is_bounded"],
    ),
    (
        "M10 previous chart removed while loading",
        '"    var target = cache[key] || null;\\n"',
        '"    var target = cache[key] || null;\\n"\n    "    if (target === null && shown !== null) { shown.hidden = true; shown = null; }\\n"',
        ["test_a_drag_across_thirty", "test_a_slow_reply_shows", "test_loading_and_failed"],
    ),
    (
        "M11 a failed window is asked again by the prefetch",
        "if (want !== null && !pending[want] && !failed[want]) { fetchWindow(next, false); }",
        "if (want !== null && !pending[want]) { fetchWindow(next, false); }",
        ["test_neighbours_are_fetched"],
    ),
    (
        "M12 a failure waits for the delay like a load",
        '"    } else if (failed[want]) {\\n"\n    "      show(FAILED);\\n"',
        '"    } else if (failed[want] && lit) {\\n"\n    "      show(FAILED);\\n"',
        ["test_loading_and_failed", "test_a_hostile_reply", "test_neighbours_are_fetched"],
    ),
    (
        "M13 prefetch goes on after the window in view failed",
        "|| needed(current) !== null) { return; }",
        ") { return; }",
        ["test_loading_and_failed"],
    ),
    (
        "M14 status line hidden attribute back in the markup",
        'role="status" aria-live="polite"></p>\'',
        'role="status" aria-live="polite" hidden></p>\'',
        ["test_dragging_never_toggles"],
    ),
    (
        "M16 reserve of the hidden shift note removed",
        ".shift-note[hidden]{display:block;visibility:hidden}\n",
        "",
        ["test_dragging_never_toggles"],
    ),
    (
        "M15 lazy style left out of the page",
        'style += LAZY_STYLE if lazy else ""',
        'style += ""',
        ["test_dragging_never_toggles"],
    ),
]


def run(names: list[str]) -> tuple[int, str]:
    done = subprocess.run(
        [PY, "-I", "-m", "pytest", "tests/service/test_svc_chart_lazy.py", "-q", "-p", "no:cacheprovider",
         "--no-header", "--tb=no", "-rf", "-k", " or ".join(names)],
        capture_output=True, text=True,
    )
    return done.returncode, done.stdout


def main(only: list[str]) -> None:
    original = CHART.read_text(encoding="utf-8")
    before = hashlib.sha256(original.encode()).hexdigest()
    lines = []
    for ident, old, new, names in MUTATIONS:
        if only and ident.split()[0] not in only:
            continue
        count = original.count(old)
        if count != 1:
            lines.append(f"{ident.split()[0]} ANCHOR COUNT {count}")
            continue
        CHART.write_text(original.replace(old, new), encoding="utf-8")
        try:
            code, out = run(names)
        finally:
            CHART.write_text(original, encoding="utf-8")
        failed = [line.split("::")[1].split(" ")[0] for line in out.splitlines() if line.startswith("FAILED")]
        lines.append(f"{ident.split()[0]} -> exit {code} failed: {failed}")
        assert hashlib.sha256(CHART.read_text(encoding="utf-8").encode()).hexdigest() == before, "chart.py not restored"
    LOG.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    print("restored", before[:12])


if __name__ == "__main__":
    main(sys.argv[1:])
```

Outcome of each row in planning (all 17 bite; the executor must see each named test fail, not necessarily the same extra ones):

| Row | What the row changes | Tests that failed in planning |
|-----|----------------------|-------------------------------|
| M1 | note shown at once, no delay | `test_loading_and_failed_states_use_the_fixed_strings_and_keep_the_previous_chart`, `test_a_fast_reply_never_shows_the_loading_note`, `test_a_slow_reply_shows_the_note_after_the_delay_and_keeps_it_for_the_hold` |
| M2 | no minimum hold | `test_loading_and_failed_states_use_the_fixed_strings_and_keep_the_previous_chart`, `test_a_slow_reply_shows_the_note_after_the_delay_and_keeps_it_for_the_hold` |
| M3 | status line toggled with hidden again | `test_dragging_never_toggles_the_status_line_and_the_page_reserves_its_space` |
| M4 | ring order later side first | `test_one_earlier_window_is_fetched_and_shown_end_to_end_under_the_stub_dom`, `test_a_drag_across_thirty_positions_shows_the_previous_chart_and_then_the_final_one`, `test_neighbours_are_fetched_when_idle_and_a_failed_one_is_not_asked_again`, `test_prefetch_goes_outward_from_the_window_in_view_nearest_first` |
| M5 | cache limit raised out of reach | `test_the_window_cache_is_bounded_and_max_is_never_evicted`, `test_the_smoothness_numbers_are_the_planned_ones_and_hold_together` |
| M6 | parallel limit raised | `test_the_smoothness_numbers_are_the_planned_ones_and_hold_together` |
| M6b | parallel counter never counts | `test_a_drag_across_thirty_positions_shows_the_previous_chart_and_then_the_final_one`, `test_prefetch_waits_for_the_wanted_window_and_never_exceeds_the_parallel_limit` |
| M7 | prefetch while a wanted request is in flight | `test_prefetch_never_starts_while_a_wanted_request_is_in_flight` |
| M8 | radius raised | `test_a_drag_across_thirty_positions_shows_the_previous_chart_and_then_the_final_one`, `test_prefetch_goes_outward_from_the_window_in_view_nearest_first`, `test_the_smoothness_numbers_are_the_planned_ones_and_hold_together` |
| M9 | cached window not shown at once | `test_the_window_cache_is_bounded_and_max_is_never_evicted`, `test_prefetch_never_starts_while_a_wanted_request_is_in_flight`, `test_a_cached_window_is_shown_at_once_and_without_a_request_for_it` |
| M10 | previous chart removed while loading | `test_a_drag_across_thirty_positions_shows_the_previous_chart_and_then_the_final_one`, `test_loading_and_failed_states_use_the_fixed_strings_and_keep_the_previous_chart`, `test_a_slow_reply_shows_the_note_after_the_delay_and_keeps_it_for_the_hold` |
| M11 | a failed window is asked again by the prefetch | `test_neighbours_are_fetched_when_idle_and_a_failed_one_is_not_asked_again` |
| M12 | a failure waits for the delay like a load | the nine items of test_a_hostile_reply_is_refused_and_the_previous_chart_stays, `test_neighbours_are_fetched_when_idle_and_a_failed_one_is_not_asked_again`, `test_loading_and_failed_states_use_the_fixed_strings_and_keep_the_previous_chart` |
| M13 | prefetch goes on after the window in view failed | `test_loading_and_failed_states_use_the_fixed_strings_and_keep_the_previous_chart` |
| M14 | status line hidden attribute back in the markup | `test_dragging_never_toggles_the_status_line_and_the_page_reserves_its_space` |
| M16 | reserve of the hidden shift note removed | `test_dragging_never_toggles_the_status_line_and_the_page_reserves_its_space` |
| M15 | lazy style left out of the page | `test_dragging_never_toggles_the_status_line_and_the_page_reserves_its_space` |

A row where none of the named tests fails is a defect of the test, not of the source: strengthen the test (never weaken the source or the row) and rerun the whole row. A row reporting ANCHOR COUNT is a stop.

## K. K ROWS (Task 3; outline, the executor writes the rows with its own printed values)

Append to `docs/DECISIONS.md`, after the last row (K199), one blank line, the heading `## 2026-12-14 — Lazy window scroll smoothness`, a blank line, the sentence `Rows K200 to K202 continue the numbering after K199. This heading is outside every phase lint.`, a blank line, the table header `| # | Decision | Reason |` with its separator `|---|---|---|`, and three rows of three cells, no pipe character inside a cell, the file ends with exactly one newline.

- K200, Decision and change (owner report of 2026-12-14 after K196 to K199, seed SEED-261214-smooth): the lazy scroll bar is made smooth. State: the status line is always in the markup with no hidden attribute and its height reserved by `LAZY_STYLE`, only its text changes; the shift note keeps its box while hidden (the reserve rule in `SHIFT_STYLE`); the note appears only after `DELAY = 300` ms of waiting and stays at least `HOLD = 500` ms, a failure is shown at once, the two strings unchanged; the previous chart stays while loading, no nearer cached chart is substituted; a held window is shown at once; outward prefetch nearest first, `RADIUS = 16` each side, `AHEAD = 2` in flight, only when idle, a failed window not asked again, a failing window in view stops it, Max and 10y never prefetch; `LIMIT = 48` with the measured node cost; the lazy script is 14,891 bytes; the page grows by the measured bytes; `api.py`, `pagecache.py`, `svg.py`, the CSP and every pin not named stay. Say which of the four suspected causes were confirmed from code (1, 3), confirmed in part and inferred in part (2) and unverifiable here (4), and that nothing was seen in a browser. State the amendments to K197: its hidden status line, its limit of 12 windows and its neighbours-only prefetch (it keeps everything else). State the ETag/304 and server-cost finding of P7 and that `api.py` is unchanged because of it.
- K201, Record (quick 261214-pgu): every value printed in the executor session with the command that printed it: the handshake values and the two shas of `chart.py` (before and after) and the shas of the five edited files; the new pins (old and new) of the context and shift files; the sizes printed by the budget test; the DOM node numbers if the executor re-measured them (otherwise say they are the planning numbers); the 17 mutation rows with the failing tests of each; the one rename (old to new); the counts of every command of the named gate; what was NOT run (the full suite, any browser, Tailscale Serve, the host, touch input, Python 3.14 and the Alpine image).
- K202, Open for the owner, not decided here: (1) the browser checks listed in the success criteria; (2) whether the reserved lines (about one line for the status and one for the shift note) are acceptable on a phone; (3) the levers measured and not built (bulk route, ETag before reads, server cache, `max-age`, prefetching other spans, layout-only shift note); (4) the values DELAY 300, HOLD 500, LIMIT 48, RADIUS 16 and AHEAD 2 are design choices to tune after the owner has looked; (5) the 15-minute reload now asks for the window in view and its ring (up to 33 requests, conditional) when a hash names a window; (6) the real store's window sizes and the host CPU during a ring.
</interfaces>
</context>

<tasks>

<task type="tracer" tdd="true">
  <name>Task 1: Tracer: a quiet, reserved status line with a delayed note, from the page markup to the stub DOM clock</name>
  <files>tests/service/svc_lazy.py, tests/service/test_svc_chart_lazy.py, src/gli/chart.py</files>
  <precondition>Handshake S1 to S4 of the interfaces passed, `git status --short` shows only planning files, and `node --version` prints a version.</precondition>
  <reversibility rating="costly">The lazy page markup, the page style and the lazy script change and the pins of two other test files move later; all of it reverts with the commit, no data, stored chart or other source is touched, and a page of twelve months or fewer does not change.</reversibility>
  <read_first>src/gli/chart.py (the anchors of E1 to E8: the end of SHIFT_STYLE, the comment above `_SCRIPT_LAZY`, the script constants and state, `render`, the status line markup in `_chart_section`, `page_html`), tests/service/svc_lazy.py (the whole `HARNESS` string and `run`, `snap`), tests/service/test_svc_chart_lazy.py (`Shared`, `play`, the tracer test and the loading-and-failed test)</read_first>
  <behavior>
    - N1 test_a_fast_reply_never_shows_the_loading_note: a position whose window replies at once leaves the status line text empty at every step, the line was never written (no text writes at all, not even an empty one), and the window is shown.
    - N2 test_a_slow_reply_shows_the_note_after_the_delay_and_keeps_it_for_the_hold: with the reply held back, nothing is written at DELAY minus 1 ms, the loading text appears at exactly DELAY on the virtual clock with the previous (Max) chart still shown, the reply then shows the window and the note stays, still there one millisecond before HOLD after it appeared, gone at exactly DELAY plus HOLD, written twice in all (the text and then empty), and the hidden property of the line is never written.
    - N3 test_dragging_never_toggles_the_status_line_and_the_page_reserves_its_space: a 30 position drag, with and without settling, never writes the hidden property of the status line and it is never hidden; the page text holds the status paragraph without a hidden attribute, `LAZY_STYLE` exactly once and `SHIFT_STYLE` exactly once, `LAZY_STYLE` has the reserved height and no `display`, `SHIFT_STYLE` has exactly one `display` (the reserve of the hidden note), and the script does not write the hidden property of the status line.
  </behavior>
  <action>
    This is the tracer: one slice (the reader's wait for a window) wired through every layer the plan changes, end to end: page markup (the status line), page style (the reserved height and the reserved note), script (the delay, the hold and the single place that writes the line) and the stub-DOM harness with a virtual clock. It is written for keeps: Tasks 2 and 3 build on it. Work in this order and do not skip the red step.

    Step 1, handshake and baselines. Run S1 to S7 of the interfaces. Write `git rev-parse HEAD` to `${TMPDIR:-/tmp}/pgu-base.txt`. Write the names of the disposition table to `${TMPDIR:-/tmp}/pgu-red.txt` with the command of section T and check it has 20 lines. Run the baseline commands of the Task 3 named gate (counts only) and keep the printed values in `${TMPDIR:-/tmp}/pgu-baseline.txt`; every later gate compares with them.

    Step 2, harness. Apply patches H1 to H10 to tests/service/svc_lazy.py with the Edit tool, exactly. When all are applied the file must hash to the drafted value of section D. Run tests/service/test_svc_chart_lazy.py now: every one of the 35 items still passes (the patches only add capability).

    Step 3, red. Add the helpers, the `Shared.page` edit and the three tracer tests of section L (Task 1 items 1 to 3) to tests/service/test_svc_chart_lazy.py. Run the three new tests at the unedited chart.py: all three must fail (planning observed three of three failing, on the missing script constants and the missing style constant). A new test that passes here is wrong, not the source.

    Step 4, green. Apply E1 to E8 to src/gli/chart.py with the Edit tool, exactly (per P1, P2 and P3 of the objective: the reserve of the status line, the reserve of the hidden shift note, the delayed and held note, the failure shown at once). The lazy script keeps `LIMIT = 12` and the neighbour prefetch until Task 2. Do not run ruff format on any file (the repository is not format-clean at HEAD and a format run rewrites unrelated lines); do not touch any other source file, the CSP, the plain or context script, STYLE or CONTEXT_STYLE.

    Step 5, check. The three new tests pass. Running the whole lazy file now fails exactly four of the old tests and no other (the end-to-end tracer, the script pin, the loading and failed states, the reload with a hash: rows 1, 2, 6 and 7 of the table); running the context and shift files fails only functions of the table. The chart.py hash equals the drafted Task 1 value, the lazy test file and svc_lazy.py hash to their drafted Task 1 values, the status line is no longer written through its hidden property anywhere in the lazy script, and ruff and mypy pass. If a hash differs while the tests pass, re-apply the block from the plan text and compare again; do not edit a pin to fit.

    The tree is intentionally red for the 17 functions of the table until Task 3 ends; do not commit now (P10).
  </action>
  <verify>
    <automated>.venv/bin/python -I -m pytest -q -p no:cacheprovider tests/service/test_svc_chart_lazy.py -k "test_a_fast_reply_never or test_a_slow_reply_shows or test_dragging_never_toggles" 2>&1 | tail -1 | grep -o -E '^[0-9]+ passed' | grep -o -E '^[0-9]+'   # [HEAD=absent EXPECT==3] the three tracer tests pass (at the unedited source the same three failed in planning); the value is empty when anything fails</automated>
    <automated>.venv/bin/python -I -m pytest -q -p no:cacheprovider tests/service/test_svc_chart_lazy.py tests/service/test_svc_chart_context.py tests/service/test_svc_chart_shift.py tests/service/test_svc_chart_page.py tests/service/test_svc_chart_gzip.py --tb=no -rfE | grep -E '^(FAILED|ERROR) ' | sed -E 's/^(FAILED|ERROR) //; s/ - .*//; s/\[.*$//' | awk -F'::' '{print $2}' | sort -u | comm -12 "${TMPDIR:-/tmp}/pgu-red.txt" - | wc -l   # [HEAD=0 EXPECT==17] the functions of the table that fail at the end of Task 1 (4 lazy, 6 context, 7 shift)</automated>
    <automated>.venv/bin/python -I -m pytest -q -p no:cacheprovider tests/service/test_svc_chart_lazy.py tests/service/test_svc_chart_context.py tests/service/test_svc_chart_shift.py tests/service/test_svc_chart_page.py tests/service/test_svc_chart_gzip.py --tb=no -rfE | grep -E '^(FAILED|ERROR) ' | sed -E 's/^(FAILED|ERROR) //; s/ - .*//; s/\[.*$//' | awk -F'::' '{print $2}' | sort -u | comm -13 "${TMPDIR:-/tmp}/pgu-red.txt" - | wc -l   # [HEAD=0 EXPECT==0 GUARD MUTATION: any failing function outside the table makes the count non-zero]</automated>
    <automated>.venv/bin/python -I -c "from gli import chart;s=chart._script('n',lazy=True);print(s.count('status.hidden'))"   # [HEAD=1 EXPECT==0 GUARD MUTATION: writing the hidden property of the status line anywhere in the lazy script makes the count non-zero]</automated>
    <automated>test "$(.venv/bin/python -I -c "import hashlib;from gli import chart;h=lambda t:hashlib.sha256(t.encode()).hexdigest();print(h(chart.SHIFT_STYLE),h(chart.LAZY_STYLE))" 2>/dev/null)" = "dfd10d7ee03caea1c71f1c69747516d4477e569313608f0e1b6d6ecd39b5fe62 d9c1f197ebe9520bf929d5183b060a3e3f1b4d8ce81454040013086aa18919e8" && echo 1 || echo 0   # [HEAD=0 EXPECT==1 GUARD MUTATION: any edit of the reserve rule or of the lazy style changes the value to 0] the two styles of E1 hash to the drafted values (at HEAD LAZY_STYLE does not exist)</automated>
    <automated>printf '%s  %s\n' c7c7f298439496f17d4f43989f2ebc64fec6dce69896f30332cdbf30f2f83a62 src/gli/chart.py 6cebe86c61d280e3076b2dffc07069da96d535dbbef74bc9e6addf3d0ba06e8c tests/service/svc_lazy.py 6f2b20a7310f18ee38eb9dadd106372c19df652031eeee627e211841fd90052e tests/service/test_svc_chart_lazy.py | sha256sum -c - | grep -c ': OK$'   # [HEAD=0 EXPECT==3 GUARD MUTATION: any byte of chart.py, svc_lazy.py or the lazy test file that differs from the drafted Task 1 state drops the count] chart.py, svc_lazy.py and test_svc_chart_lazy.py as drafted</automated>
    <automated>.venv/bin/python -I -c "from gli import chart;s=chart._script('n',lazy=True);print(sum(s.count(k) for k in ('innerHTML','outerHTML','insertAdjacentHTML','document.write','eval(','new Function','//','=>',chr(96))))"   # [HEAD=0 EXPECT==0 GUARD MUTATION: adding any markup sink, a double slash, an arrow function or a backtick to the lazy script makes the count non-zero] scanned on the script text only, not on the file</automated>
    <automated>test "$(.venv/bin/python -I -c "import hashlib;from gli import chart;h=lambda t:hashlib.sha256(t.encode()).hexdigest();print(h(chart._script('n')),h(chart._script('n',context=True)),h(chart.STYLE),h(chart.CONTEXT_STYLE))")" = "b15c70994d7fb8a7139475e94afba37cd8a7d294fccbd4ea2bad5874a1cc5f54 4bec74e04dcb67962e7f3fa7749988da5d5a3a225c4308a7ca15379590c733eb 6c041664efff8c6c0abe5c82c9d31fee6a8d246b5b506b3769a2e8d5f129067a 4daf71db91ba1dcbeb132c7ff73f9adf0dfda7cd198a7676695eab5b605d5e82" && echo 1 || echo 0   # [HEAD=1 EXPECT==1 GUARD MUTATION: any edit that changes the plain or context script, STYLE or CONTEXT_STYLE makes the printed value 0]</automated>
    <automated>B=$(cat "${TMPDIR:-/tmp}/pgu-base.txt") && out=$(git diff --name-only "$B" -- src) && printf '%s\n' "$out" | grep -v -E '^src/gli/chart\.py$' | sed '/^$/d' | wc -l   # [HEAD=0 EXPECT==0 GUARD MUTATION: any changed source file other than chart.py makes the count non-zero] api.py, pagecache.py and svg.py included</automated>
    <automated>printf '%s  %s\n' 462f7fd94ec0d132e41c042bbdc2203f5beaef6d403ac33836965239d8a4e826 src/gli/svg.py 71f6e814b839fcb9f0181b2f23e20f7107da728141d14e242682bd91fed36e59 src/gli/connectors/fred.py 5fa61a0183de9805d5b2d0e0d7d92603436fc71d74d0b15eeea5e91cb6d30b39 src/gli/connectors/__init__.py c06efd13f952bf426822e1f91ed6b83b36146f40b5ce11b5774dc1a862c9eb26 src/gli/store/schema.py 00a25827b3dfe0ac5af38593fe064430b4b1d847861f0fd69c7c37e0f3e7a65d src/gli/store/db.py 1135de58e9f4f7a1fb3a2baa2cc8c9d525dc60402150423dbc5d6b9d020bafa9 src/gli/store/integrity.py 1d83493a37a968b12d1602f75d368ff06c1709ecc4d61bf17485e4dd082c509c src/gli/verify.py 41deb171dafc13d93690885842bb60849ac877292879ac191ddf5f5506499f5e src/gli/operations.py 0da01c3f5afd321ebad948d037265889004d94bb20a31dff16fcc0af89301519 src/gli/prints.py 34b6ee610e22b419e111ff72b969673cda3795ddd599c564a5ea5c5ed2c2dd9d src/gli/connectors/base.py e6b1104bba0051e832010c5b447cfaa6ec0c94a9e9e3fac282519b18907ba028 src/gli/httpclient.py c1d91aa87f45d57acbfb1fd61e3dc372541fb2a136bfd950d96efae41f62acff src/gli/context/store.py 28e9a8029e0d64d60ff0e41bf9e5255f68fb9074d7eda0d4d11f292f5b2b0033 src/gli/context/fred_context.py befb6ea77d2f82cae22688599562fee36541395e7d2a926b1b7963e532e9656e src/gli/config.py d1f29ecb893e0b32be0496582b63b96d07da5949f10901a08e43be6e9b06512f src/gli/runner.py 829914ba3fa4d4a5000bc2773fc91bd2c99202f8d333775ccc36797a1ceaec8f src/gli/connectors/ecb.py 46455f456264af931e24286f3458cb4507df490d50e76a31dca8944a66b30f7c src/gli/connectors/parsers.py 3fa2b5043c813be0c4efd4c6c05ce1478ef440878880786bdc9c396f7675c6fa src/gli/context/view.py 8a949d8ea3ae5dc964428c5343000d794ede8096470bc3f1729eb3161c15c37e src/gli/context/refresh.py 04a1e0101c6992919b7ba2707358596dcf8b4e3a0e379e261f04976455e8a624 src/gli/context/yahoo_context.py | sha256sum -c - | grep -c ': OK$'   # [HEAD=20 EXPECT==20 GUARD MUTATION: any edit to svg.py or to one of the 19 other pinned files drops the count] svg.py and 19 more are untouched</automated>
    <automated>.venv/bin/ruff check src tests/service >/dev/null 2>&1; echo $?   # [HEAD=0 EXPECT==0 GUARD MUTATION: a lint error in any file under src or tests/service makes the value 1] ruff check only: never ruff format (the repository is not format-clean at HEAD)</automated>
    <automated>.venv/bin/mypy >/dev/null 2>&1; echo $?   # [HEAD=0 EXPECT==0 GUARD MUTATION: a type error in any checked file makes the value 1] 69 source files at HEAD</automated>
    <automated>cat src/gli/chart.py tests/service/svc_lazy.py tests/service/test_svc_chart_lazy.py | grep -c -i -E 'dx[y]|usd[x]'   # [HEAD=0 EXPECT==0 GUARD MUTATION: writing either trademarked dollar-index name in these files makes the count non-zero (D8)]</automated>
    <automated>(cd methodology && sha256sum -c gli-v1.0.toml.sha256 | grep -c ': OK$')   # [HEAD=1 EXPECT==1 GUARD MUTATION: any edit of the frozen methodology file drops the count]</automated>
  </verify>
  <done>The status line is always in the page with its height reserved and is never hidden, the hidden shift note keeps its box, the loading text appears only after 300 ms of waiting and stays 500 ms, a fast reply never writes the line, the failure text is written at once, the stub DOM has a virtual clock, the three new tests pass and failed before the change, the failing set across the five chart files is exactly the 17 functions of the table, the script holds no markup sink, the plain and context scripts and their styles are unchanged, svg.py and the other pinned files are untouched, the three files hash to their drafted Task 1 state, and nothing is committed.</done>
</task>

<task type="auto" tdd="true">
  <name>Task 2: Expansion: the outward prefetch pump, the 48-window cache, the rewritten and new script tests and 17 mutation rows</name>
  <files>src/gli/chart.py, tests/service/test_svc_chart_lazy.py</files>
  <precondition>Task 1 is done: the three tracer tests pass, `${TMPDIR:-/tmp}/pgu-red.txt` and `${TMPDIR:-/tmp}/pgu-base.txt` exist, and chart.py hashes to the drafted Task 1 value.</precondition>
  <reversibility rating="reversible">One more script change in the file Task 1 already changed, plus tests; the mutation rows edit chart.py in place and restore it from a recorded sha256.</reversibility>
  <read_first>src/gli/chart.py (the regions E9 to E15 replace: the constants, `release`, `fetchWindow`, `neighbours`, `go`), tests/service/test_svc_chart_lazy.py (the six tests being rewritten, `Shared.replies`, `Shared.url`, `Shared.start_at`, `Shared.starts`, `play`), tests/service/svc_lazy.py (the harness as patched, `advance`, the snapshot fields)</read_first>
  <behavior>
    - The six rewritten tests (section L, items 4): the end-to-end tracer asks for the wanted window and then the ring around it, nearest first; the cache test holds at most LIMIT (read from the served script) windows at every step of a 60 position slide, is full at the end of the slide, fetches nothing at rest and never evicts Max; the 30 position drag test (renamed) keeps the previous chart for 30 positions, makes one wanted request in the drag and asks for the last position and then its ring in order, at most 2 + 2 * RADIUS requests in all, at most 1 + AHEAD in flight, and ends on the chart of position 89; the neighbour test asks the ring nearest first, does not ask for a failed window again and asks for it when the reader drags to it; the loading and failed test keeps the fixed strings, the delay, the hold, the previous chart and no prefetch while the window in view has failed; the reload test fetches the window in view and its ring, writes no hash and finds exactly one reload timer of 900,000 ms.
    - N4 test_prefetch_goes_outward_from_the_window_in_view_nearest_first: the ring order [75, 77, 74, 78, 73, 79 ...] around 76, at the latest start only the earlier side, a five year span with nine starts is covered whole and stops at both ends.
    - N5 test_prefetch_waits_for_the_wanted_window_and_never_exceeds_the_parallel_limit: only the wanted window is in flight until it arrives, then AHEAD at a time, nearest first, in flight never above AHEAD after the first reply, and the prefetch stops by itself.
    - N6 test_prefetch_never_starts_while_a_wanted_request_is_in_flight: with a far position awaited, a held window shown at once makes no request, and the ring around the new position resumes only when the awaited reply is in.
    - N7 test_a_cached_window_is_shown_at_once_and_without_a_request_for_it: a held window is the window shown in the snapshot taken right after the input, before any promise settles, with no loading text and no request for it.
    - N8 test_the_smoothness_numbers_are_the_planned_ones_and_hold_together: the served script names LIMIT 48, RADIUS 16, AHEAD 2, DELAY 300, HOLD 500, the cache fits the ring plus the window in view plus room for another span, AHEAD is 1 or 2, and DELAY is below HOLD is below 1000.
  </behavior>
  <action>
    Step 1, script. Apply E9 to E15 to src/gli/chart.py with the Edit tool, exactly (per P5 and P6 of the objective: the pump, the ring, AHEAD, RADIUS, LIMIT 48). The chart.py hash must now equal the drafted final value of section D and the lazy script must be 14,891 bytes with the drafted sha256 (the old pin test fails until step 2 repairs it). Do not run ruff format.

    Step 2, tests. In tests/service/test_svc_chart_lazy.py apply items 4 to 6 of section L: replace the six functions, insert the five new tests, replace the two pin lines. Record the one rename (old name to new name) for K201 and check that no other test function was renamed or removed with the count command of the verify list (27 functions at HEAD, 35 after). Every expected value in a rewritten or new test is read from the served script (`consts`), from `ring` or from a direct call and never from the behaviour under test. Run the lazy file: 43 items pass, 0 skipped. If a test fails because the drafted behaviour and the drafted test disagree, stop and report the failing assertion; do not patch either to fit.

    Step 3, mutation rows. Record `sha256sum src/gli/chart.py` in `${TMPDIR:-/tmp}/pgu-src-sha.txt` (sha256sum format). Write the runner of section M to `${TMPDIR:-/tmp}/pgu-mutate.py` and run it from the repository root for every row (about five minutes). The runner writes `${TMPDIR:-/tmp}/pgu-mutations.txt`, one line per row with the failed test names; every one of the 17 rows must show at least one failed test of its list and chart.py must hash to the recorded value afterwards. A surviving row is a defect of the tests: strengthen the test and rerun the whole row, never weaken the row or the source.

    Step 4, sizes. Run the budget test of the lazy file with `-s` once, keep the printed page sizes (plain, gzipped, growth per month, largest window) for K201 and compare them with the planning values of P9; the budget constants are not changed. If any observed size is within 10 per cent of its constant, stop and report instead of raising anything.

    Step 5, check. The failing set of the five chart files is exactly the 13 functions of context and shift of the table (the lazy file is green), ruff and mypy pass, and nothing is committed.
  </action>
  <verify>
    <automated>.venv/bin/python -I -m pytest -q -p no:cacheprovider tests/service/test_svc_chart_lazy.py 2>&1 | tail -1 | grep -o -E '^[0-9]+ passed' | grep -o -E '^[0-9]+'   # [HEAD=35 EXPECT==43] all items of the lazy file pass (35 functions, 9 hostile-reply items, 0 skipped); the value is empty when anything fails</automated>
    <automated>grep -c '^def test_' tests/service/test_svc_chart_lazy.py   # [HEAD=27 EXPECT==35] 27 functions at HEAD, 8 new, none removed (one renamed)</automated>
    <automated>printf '%s  %s\n' b93792fd5a3706c37fd9515003696c86a4139388b216145fee48643514b7af95 src/gli/chart.py eee9afd75ad133d257c7de4d43280cea76327dca0097ae640f25243a3d3dcb5a tests/service/test_svc_chart_lazy.py | sha256sum -c - | grep -c ': OK$'   # [HEAD=0 EXPECT==2 GUARD MUTATION: any byte of chart.py or of the lazy test file that differs from the drafted Task 2 state drops the count]</automated>
    <automated>.venv/bin/python -I -c "import hashlib;from gli import chart;s=chart._script('n',lazy=True);print(int(s.isascii() and len(s.encode())==14891 and hashlib.sha256(s.encode()).hexdigest()=='3e92dc428b5fed1ba1f3f91a572b0e2607f1520c9e94664a703776a0007f9036'))"   # [HEAD=0 EXPECT==1 GUARD MUTATION: any edit of the lazy script text changes the value to 0]</automated>
    <automated>sha256sum -c "${TMPDIR:-/tmp}/pgu-src-sha.txt" | grep -c ': OK$'   # [HEAD=0 EXPECT==1 GUARD MUTATION: leaving any mutation in chart.py drops the count] chart.py is back to its Task 2 value after the mutation rows</automated>
    <automated>grep -c -F " failed: ['" "${TMPDIR:-/tmp}/pgu-mutations.txt"   # [HEAD=error:2 EXPECT==17 GUARD MUTATION: a row with an empty failed list, or an ANCHOR COUNT line, lowers the count] every mutation row made at least one named test fail</automated>
    <automated>.venv/bin/python -I -m pytest -q -p no:cacheprovider tests/service/test_svc_chart_lazy.py tests/service/test_svc_chart_context.py tests/service/test_svc_chart_shift.py tests/service/test_svc_chart_page.py tests/service/test_svc_chart_gzip.py --tb=no -rfE | grep -E '^(FAILED|ERROR) ' | sed -E 's/^(FAILED|ERROR) //; s/ - .*//; s/\[.*$//' | awk -F'::' '{print $2}' | sort -u | comm -12 "${TMPDIR:-/tmp}/pgu-red.txt" - | wc -l   # [HEAD=0 EXPECT==13] only the context and shift functions of the table still fail</automated>
    <automated>.venv/bin/python -I -m pytest -q -p no:cacheprovider tests/service/test_svc_chart_lazy.py tests/service/test_svc_chart_context.py tests/service/test_svc_chart_shift.py tests/service/test_svc_chart_page.py tests/service/test_svc_chart_gzip.py --tb=no -rfE | grep -E '^(FAILED|ERROR) ' | sed -E 's/^(FAILED|ERROR) //; s/ - .*//; s/\[.*$//' | awk -F'::' '{print $2}' | sort -u | comm -13 "${TMPDIR:-/tmp}/pgu-red.txt" - | wc -l   # [HEAD=0 EXPECT==0 GUARD MUTATION: any failing function outside the table makes the count non-zero]</automated>
    <automated>.venv/bin/python -I -c "from gli import chart;s=chart._script('n',lazy=True);print(sum(s.count(k) for k in ('innerHTML','outerHTML','insertAdjacentHTML','document.write','eval(','new Function','//','=>',chr(96))))"   # [HEAD=0 EXPECT==0 GUARD MUTATION: adding any markup sink, a double slash, an arrow function or a backtick to the lazy script makes the count non-zero] scanned on the script text only, not on the file</automated>
    <automated>test "$(.venv/bin/python -I -c "import hashlib;from gli import chart;h=lambda t:hashlib.sha256(t.encode()).hexdigest();print(h(chart._script('n')),h(chart._script('n',context=True)),h(chart.STYLE),h(chart.CONTEXT_STYLE))")" = "b15c70994d7fb8a7139475e94afba37cd8a7d294fccbd4ea2bad5874a1cc5f54 4bec74e04dcb67962e7f3fa7749988da5d5a3a225c4308a7ca15379590c733eb 6c041664efff8c6c0abe5c82c9d31fee6a8d246b5b506b3769a2e8d5f129067a 4daf71db91ba1dcbeb132c7ff73f9adf0dfda7cd198a7676695eab5b605d5e82" && echo 1 || echo 0   # [HEAD=1 EXPECT==1 GUARD MUTATION: any edit that changes the plain or context script, STYLE or CONTEXT_STYLE makes the printed value 0]</automated>
    <automated>B=$(cat "${TMPDIR:-/tmp}/pgu-base.txt") && out=$(git diff --name-only "$B" -- src) && printf '%s\n' "$out" | grep -v -E '^src/gli/chart\.py$' | sed '/^$/d' | wc -l   # [HEAD=0 EXPECT==0 GUARD MUTATION: any changed source file other than chart.py makes the count non-zero] api.py, pagecache.py and svg.py included</automated>
    <automated>printf '%s  %s\n' 462f7fd94ec0d132e41c042bbdc2203f5beaef6d403ac33836965239d8a4e826 src/gli/svg.py 71f6e814b839fcb9f0181b2f23e20f7107da728141d14e242682bd91fed36e59 src/gli/connectors/fred.py 5fa61a0183de9805d5b2d0e0d7d92603436fc71d74d0b15eeea5e91cb6d30b39 src/gli/connectors/__init__.py c06efd13f952bf426822e1f91ed6b83b36146f40b5ce11b5774dc1a862c9eb26 src/gli/store/schema.py 00a25827b3dfe0ac5af38593fe064430b4b1d847861f0fd69c7c37e0f3e7a65d src/gli/store/db.py 1135de58e9f4f7a1fb3a2baa2cc8c9d525dc60402150423dbc5d6b9d020bafa9 src/gli/store/integrity.py 1d83493a37a968b12d1602f75d368ff06c1709ecc4d61bf17485e4dd082c509c src/gli/verify.py 41deb171dafc13d93690885842bb60849ac877292879ac191ddf5f5506499f5e src/gli/operations.py 0da01c3f5afd321ebad948d037265889004d94bb20a31dff16fcc0af89301519 src/gli/prints.py 34b6ee610e22b419e111ff72b969673cda3795ddd599c564a5ea5c5ed2c2dd9d src/gli/connectors/base.py e6b1104bba0051e832010c5b447cfaa6ec0c94a9e9e3fac282519b18907ba028 src/gli/httpclient.py c1d91aa87f45d57acbfb1fd61e3dc372541fb2a136bfd950d96efae41f62acff src/gli/context/store.py 28e9a8029e0d64d60ff0e41bf9e5255f68fb9074d7eda0d4d11f292f5b2b0033 src/gli/context/fred_context.py befb6ea77d2f82cae22688599562fee36541395e7d2a926b1b7963e532e9656e src/gli/config.py d1f29ecb893e0b32be0496582b63b96d07da5949f10901a08e43be6e9b06512f src/gli/runner.py 829914ba3fa4d4a5000bc2773fc91bd2c99202f8d333775ccc36797a1ceaec8f src/gli/connectors/ecb.py 46455f456264af931e24286f3458cb4507df490d50e76a31dca8944a66b30f7c src/gli/connectors/parsers.py 3fa2b5043c813be0c4efd4c6c05ce1478ef440878880786bdc9c396f7675c6fa src/gli/context/view.py 8a949d8ea3ae5dc964428c5343000d794ede8096470bc3f1729eb3161c15c37e src/gli/context/refresh.py 04a1e0101c6992919b7ba2707358596dcf8b4e3a0e379e261f04976455e8a624 src/gli/context/yahoo_context.py | sha256sum -c - | grep -c ': OK$'   # [HEAD=20 EXPECT==20 GUARD MUTATION: any edit to svg.py or to one of the 19 other pinned files drops the count] svg.py and 19 more are untouched</automated>
    <automated>.venv/bin/ruff check src tests/service >/dev/null 2>&1; echo $?   # [HEAD=0 EXPECT==0 GUARD MUTATION: a lint error in any file under src or tests/service makes the value 1] ruff check only: never ruff format (the repository is not format-clean at HEAD)</automated>
    <automated>.venv/bin/mypy >/dev/null 2>&1; echo $?   # [HEAD=0 EXPECT==0 GUARD MUTATION: a type error in any checked file makes the value 1] 69 source files at HEAD</automated>
    <automated>cat src/gli/chart.py tests/service/svc_lazy.py tests/service/test_svc_chart_lazy.py | grep -c -i -E 'dx[y]|usd[x]'   # [HEAD=0 EXPECT==0 GUARD MUTATION: writing either trademarked dollar-index name in these files makes the count non-zero (D8)]</automated>
    <automated>grep -c -E '^(import|from) test_' tests/service/test_svc_chart_lazy.py tests/service/svc_lazy.py | grep -c -v ':0$'   # [HEAD=0 EXPECT==0 GUARD MUTATION: importing another test module from the lazy files makes the count non-zero]</automated>
  </verify>
  <done>The script prefetches outward in idle time, keeps 48 windows, shows a held window at once and keeps the previous chart otherwise; the six pinned tests are rewritten with their claims kept (one rename), eight new tests pass, the lazy file passes at 43 items and 35 functions, each of the 17 mutation rows made a named test fail and chart.py was restored to its recorded hash, the sizes are measured and inside the unchanged budgets, the failing set across the five chart files is the 13 context and shift functions of the table, and nothing is committed.</done>
</task>

<task type="auto">
  <name>Task 3: Repair the pins of the context and shift files, record K200 to K202, run the named gate and commit</name>
  <files>tests/service/test_svc_chart_context.py, tests/service/test_svc_chart_shift.py, docs/DECISIONS.md</files>
  <precondition>Task 2 is done: the lazy file passes, the failing set of the five chart files is exactly the 13 context and shift functions of the table, and chart.py hashes to the drafted final value.</precondition>
  <reversibility rating="reversible">Pins and one style expectation in two test files, and one appended section of three rows; both revert with the commits.</reversibility>
  <read_first>tests/service/test_svc_chart_context.py (`PAGE_HASHES`, `test_the_style_grows_only_when_a_series_is_offered`), tests/service/test_svc_chart_shift.py (`LAZY_PAGE_HASHES`, the hash constants, `test_the_shift_constants_and_the_style_suffix`, the `run_node` driver and `test_the_new_style_and_script_are_pinned_and_the_old_ones_stay`), docs/DECISIONS.md (the heading and rows K196 to K199 for tone, shape and the K-row lint), the observed output of Tasks 1 and 2</read_first>
  <action>
    Step 1, derive the pins. Run the context and shift files unedited with `--tb=short -rf -vv` and write down, for each pinned page value and each style or script hash that fails, the observed value. Compare each with the drafted `+` value of section X (they must be equal, the tree being the drafted tree); a difference is a stop: report both values and change nothing.

    Step 2, edit. Apply the hunks of section X to the two test files with the Edit tool, exactly (they change pinned values and one style expectation, move the shift-style constants, add the lazy-style hash and edit the reload driver; each pin carries the K200 reason where the hunk says so). Run each file after its edits: context and shift pass with at most one skip across the three chart files together as at HEAD. Check that the files hash to their drafted final values. Then run all eight chart test files (lazy, gzip, cache, page, context, shift, store, svg): nothing fails. Do not run ruff format.

    Step 3, first commit. When every chart file passes, make the first commit with plain git: `src/gli/chart.py`, `tests/service/svc_lazy.py`, `tests/service/test_svc_chart_lazy.py`, `tests/service/test_svc_chart_context.py`, `tests/service/test_svc_chart_shift.py`; message `feat(chart): smooth the lazy window scroll bar (quick-261214-pgu)` with the trailer lines of the session. Do not add any other file.

    Step 4, records. Append the section of the K ROWS outline (section K) to docs/DECISIONS.md: the heading, the sentence, the table header and separator, and rows K200, K201 and K202. Write only what was run: every count, size and hash in K201 is the value printed in the executor session with the command that printed it; what was not run is said as not run and what is unverified is called unverified. Do not use the two trademarked dollar-index names (D8), do not edit or renumber any existing row, and keep the file ending with exactly one newline.

    Step 5, the named gate. Run every command of the verify list below in full and record each printed result in K201 before finishing the file. The full suite is not run by the executor (the orchestrator runs it, with the scrub of the fixture roots). Make the second commit: `docs/DECISIONS.md` and the seed card `.planning/seeds/SEED-261214-smooth-scroll-bar-smooth-the-lazy-window-scroll-bar.md`, message `docs(quick-261214-pgu): record K200 to K202, smooth lazy window scroll bar` with the trailer lines. Write the summary to the path of the output section.
  </action>
  <verify>
    <automated>.venv/bin/python -I -m pytest -q -p no:cacheprovider tests/service/test_svc_chart_lazy.py tests/service/test_svc_chart_gzip.py tests/service/test_svc_chart_cache.py 2>&1 | tail -1 | grep -o -E '^[0-9]+ passed' | grep -o -E '^[0-9]+'   # [HEAD=96 EXPECT==104] the lazy file (43 items), the gzip file (28) and the cache file (33) all pass</automated>
    <automated>.venv/bin/python -I -m pytest -q -p no:cacheprovider tests/service/test_svc_chart_page.py tests/service/test_svc_chart_context.py tests/service/test_svc_chart_shift.py 2>&1 | tail -1 | grep -o -E '^[0-9]+ passed' | grep -o -E '^[0-9]+'   # [HEAD=254 EXPECT==254 GUARD MUTATION: a failing or erroring test in the three files makes the value empty] page, context and shift after the pins moved, 1 skipped as at HEAD (255 collected)</automated>
    <automated>.venv/bin/python -I -m pytest -q -p no:cacheprovider tests/service/test_svc_chart_svg.py tests/service/test_svc_chart_store.py 2>&1 | tail -1 | grep -o -E '^[0-9]+ passed' | grep -o -E '^[0-9]+'   # [HEAD=43 EXPECT==43 GUARD MUTATION: a failing test in the two unedited files makes the value empty] svg (33) and store (10)</automated>
    <automated>printf '%s  %s\n' b93792fd5a3706c37fd9515003696c86a4139388b216145fee48643514b7af95 src/gli/chart.py 6cebe86c61d280e3076b2dffc07069da96d535dbbef74bc9e6addf3d0ba06e8c tests/service/svc_lazy.py eee9afd75ad133d257c7de4d43280cea76327dca0097ae640f25243a3d3dcb5a tests/service/test_svc_chart_lazy.py 434a817598f5dd7364aaab966e3bb70681091bac4e2a31b45f47d26a06d4c1af tests/service/test_svc_chart_context.py cc482475f9d52c53d72c2f5612d66557ec900b8ad73b89df2ac2ebcb0fb1122a tests/service/test_svc_chart_shift.py | sha256sum -c - | grep -c ': OK$'   # [HEAD=0 EXPECT==5 GUARD MUTATION: any byte of the five edited files that differs from the drafted final state drops the count]</automated>
    <automated>.venv/bin/python -I -m pytest -q -p no:cacheprovider tests/service/test_svc_guards.py tests/service/test_svc_contract_surfaces.py tests/service/test_svc_schema_parity.py tests/service/test_svc_phase5_gate.py tests/service/test_svc_docs_commands.py tests/service/test_svc_settings_p5.py 2>&1 | tail -1 | grep -o -E '^[0-9]+ passed' | grep -o -E '^[0-9]+'   # [HEAD=217 EXPECT>=217 GUARD MUTATION: a failing test in these files makes the value empty] guard, contract surface, schema parity, phase 5 gate, docs and settings</automated>
    <automated>.venv/bin/python -I -m pytest -q -p no:cacheprovider research/phase2/tests/test_guards_phase3.py research/phase0/tests/test_no_returns_data.py research/phase1/tests/test_guards_phase1.py 2>&1 | tail -1 | grep -o -E '^[0-9]+ passed' | grep -o -E '^[0-9]+'   # [HEAD=55 EXPECT==55 GUARD MUTATION: a failing guard makes the value empty] the equity-id and closed-root guards</automated>
    <automated>.venv/bin/python -I -m pytest -q -p no:cacheprovider -m "not slow" -k "decision or phase_gate or docs" 2>&1 | tail -1 | grep -o -E '^[0-9]+ passed' | grep -o -E '^[0-9]+'   # [HEAD=239 EXPECT>=239 GUARD MUTATION: a failing test in the selection makes the value empty] the decision selection (239 passed at HEAD)</automated>
    <automated>.venv/bin/ruff check src tests/service >/dev/null 2>&1; echo $?   # [HEAD=0 EXPECT==0 GUARD MUTATION: a lint error in any file under src or tests/service makes the value 1] ruff check only: never ruff format (the repository is not format-clean at HEAD)</automated>
    <automated>.venv/bin/mypy >/dev/null 2>&1; echo $?   # [HEAD=0 EXPECT==0 GUARD MUTATION: a type error in any checked file makes the value 1] 69 source files at HEAD</automated>
    <automated>.venv/bin/python -I research/phase0/scrub_check.py --tokens-only src/gli | grep -c ', 0 hits'   # [HEAD=1 EXPECT==1 GUARD MUTATION: a hit in a scanned file makes the count 0] the token scrub (147 files at HEAD; the scanned count varies with caches)</automated>
    <automated>.venv/bin/python -I research/phase0/scrub_check.py | grep -c '^ALLOWED'   # [HEAD=1835 EXPECT==1835 GUARD MUTATION: a new allow-list entry or a new un-allowlisted match changes the count or adds a HIT line] the allow-list is unchanged</automated>
    <automated>.venv/bin/python -I research/phase0/scrub_check.py | grep -c -E '^(HIT|BAD-ALLOWLIST)'   # [HEAD=0 EXPECT==0 GUARD MUTATION: a secret-shaped literal in a scanned file, or a stale allow-list entry, makes the count non-zero]</automated>
    <automated>printf '%s  %s\n' 462f7fd94ec0d132e41c042bbdc2203f5beaef6d403ac33836965239d8a4e826 src/gli/svg.py 71f6e814b839fcb9f0181b2f23e20f7107da728141d14e242682bd91fed36e59 src/gli/connectors/fred.py 5fa61a0183de9805d5b2d0e0d7d92603436fc71d74d0b15eeea5e91cb6d30b39 src/gli/connectors/__init__.py c06efd13f952bf426822e1f91ed6b83b36146f40b5ce11b5774dc1a862c9eb26 src/gli/store/schema.py 00a25827b3dfe0ac5af38593fe064430b4b1d847861f0fd69c7c37e0f3e7a65d src/gli/store/db.py 1135de58e9f4f7a1fb3a2baa2cc8c9d525dc60402150423dbc5d6b9d020bafa9 src/gli/store/integrity.py 1d83493a37a968b12d1602f75d368ff06c1709ecc4d61bf17485e4dd082c509c src/gli/verify.py 41deb171dafc13d93690885842bb60849ac877292879ac191ddf5f5506499f5e src/gli/operations.py 0da01c3f5afd321ebad948d037265889004d94bb20a31dff16fcc0af89301519 src/gli/prints.py 34b6ee610e22b419e111ff72b969673cda3795ddd599c564a5ea5c5ed2c2dd9d src/gli/connectors/base.py e6b1104bba0051e832010c5b447cfaa6ec0c94a9e9e3fac282519b18907ba028 src/gli/httpclient.py c1d91aa87f45d57acbfb1fd61e3dc372541fb2a136bfd950d96efae41f62acff src/gli/context/store.py 28e9a8029e0d64d60ff0e41bf9e5255f68fb9074d7eda0d4d11f292f5b2b0033 src/gli/context/fred_context.py befb6ea77d2f82cae22688599562fee36541395e7d2a926b1b7963e532e9656e src/gli/config.py d1f29ecb893e0b32be0496582b63b96d07da5949f10901a08e43be6e9b06512f src/gli/runner.py 829914ba3fa4d4a5000bc2773fc91bd2c99202f8d333775ccc36797a1ceaec8f src/gli/connectors/ecb.py 46455f456264af931e24286f3458cb4507df490d50e76a31dca8944a66b30f7c src/gli/connectors/parsers.py 3fa2b5043c813be0c4efd4c6c05ce1478ef440878880786bdc9c396f7675c6fa src/gli/context/view.py 8a949d8ea3ae5dc964428c5343000d794ede8096470bc3f1729eb3161c15c37e src/gli/context/refresh.py 04a1e0101c6992919b7ba2707358596dcf8b4e3a0e379e261f04976455e8a624 src/gli/context/yahoo_context.py | sha256sum -c - | grep -c ': OK$'   # [HEAD=20 EXPECT==20 GUARD MUTATION: any edit to svg.py or to one of the 19 other pinned files drops the count] svg.py and 19 more are untouched</automated>
    <automated>test "$(.venv/bin/python -I -c "import hashlib;from gli import chart;h=lambda t:hashlib.sha256(t.encode()).hexdigest();print(h(chart._script('n')),h(chart._script('n',context=True)),h(chart.STYLE),h(chart.CONTEXT_STYLE))")" = "b15c70994d7fb8a7139475e94afba37cd8a7d294fccbd4ea2bad5874a1cc5f54 4bec74e04dcb67962e7f3fa7749988da5d5a3a225c4308a7ca15379590c733eb 6c041664efff8c6c0abe5c82c9d31fee6a8d246b5b506b3769a2e8d5f129067a 4daf71db91ba1dcbeb132c7ff73f9adf0dfda7cd198a7676695eab5b605d5e82" && echo 1 || echo 0   # [HEAD=1 EXPECT==1 GUARD MUTATION: any edit that changes the plain or context script, STYLE or CONTEXT_STYLE makes the printed value 0]</automated>
    <automated>.venv/bin/python -I -c "from gli import chart;s=chart._script('n',lazy=True);print(sum(s.count(k) for k in ('innerHTML','outerHTML','insertAdjacentHTML','document.write','eval(','new Function','//','=>',chr(96))))"   # [HEAD=0 EXPECT==0 GUARD MUTATION: adding any markup sink, a double slash, an arrow function or a backtick to the lazy script makes the count non-zero] scanned on the script text only, not on the file</automated>
    <automated>.venv/bin/python -I -c "import hashlib;from gli import chart;s=chart._script('n',lazy=True);print(int(hashlib.sha256(s.encode()).hexdigest()=='3e92dc428b5fed1ba1f3f91a572b0e2607f1520c9e94664a703776a0007f9036'))"   # [HEAD=0 EXPECT==1 GUARD MUTATION: any edit of the lazy script text changes the value to 0]</automated>
    <automated>(cd methodology && sha256sum -c gli-v1.0.toml.sha256 | grep -c ': OK$')   # [HEAD=1 EXPECT==1 GUARD MUTATION: any edit of the frozen methodology file drops the count]</automated>
    <automated>printf '%s  %s\n' 50b5347f35c33c048e02e0c56d9eabe2c5c85574e80517a98cc04e43409524c8 src/gli/api.py e804ed428dd7b200f762bdaa808506656e0634316e65fefbeeee83cff18d8803 src/gli/pagecache.py | sha256sum -c - | grep -c ': OK$'   # [HEAD=2 EXPECT==2 GUARD MUTATION: any edit of api.py or pagecache.py drops the count]</automated>
    <automated>B=$(cat "${TMPDIR:-/tmp}/pgu-base.txt") && out=$(git diff --name-only "$B" -- pyproject.toml uv.lock tests/fixtures tests/fixtures_history tests/fixtures_returns tests/fixtures_service tests/golden tests/oracle research methodology Dockerfile compose.yaml .dockerignore) && printf '%s\n' "$out" | sed '/^$/d' | wc -l   # [HEAD=0 EXPECT==0 GUARD MUTATION: editing pyproject.toml, uv.lock, packaging, or any file under a fixture or closed root makes the count non-zero] no dependency, fixture or packaging change</automated>
    <automated>B=$(cat "${TMPDIR:-/tmp}/pgu-base.txt") && out=$({ git diff --name-only "$B" && git ls-files --others --exclude-standard; }) && printf '%s\n' "$out" | sort -u | grep -v -E '^(src/gli/chart\.py|tests/service/svc_lazy\.py|tests/service/test_svc_chart_lazy\.py|tests/service/test_svc_chart_context\.py|tests/service/test_svc_chart_shift\.py|docs/DECISIONS\.md)$|^\.planning/' | sed '/^$/d' | wc -l   # [HEAD=0 EXPECT==0 GUARD MUTATION: any changed or new file outside files_modified and .planning/ makes the count non-zero] the changed-file set is exactly files_modified plus planning artefacts</automated>
    <automated>grep -c "^## 2026-12-14 — Lazy window scroll smoothness$" docs/DECISIONS.md   # [HEAD=0 EXPECT==1]</automated>
    <automated>python3 -I -c "import sys;t=open('docs/DECISIONS.md',encoding='utf-8').read();h='## 2026-12-14 — Lazy window scroll smoothness\n';block=t.split(h)[1].split('\n## ')[0] if t.count(h)==1 else '';r=[l for l in block.splitlines() if l.startswith('| K')];n=sum(t.lower().count(w) for w in ('dx'+'y','us'+'dx'));ok=len(r)==3 and [x.split(' | ')[0] for x in r]==['| K200','| K201','| K202'] and all(x.endswith(' |') and len(x[2:-2].split(' | '))==3 for x in r) and n==0 and t.endswith('|\n') and not t.endswith('\n\n');print(int(ok));sys.exit(not ok)"   # [HEAD=0 EXPECT==1] K200 to K202 are the only rows under their heading, three cells each, no forbidden names, one trailing newline</automated>
    <automated>B=$(cat "${TMPDIR:-/tmp}/pgu-base.txt") && n=$(git diff --numstat "$B" -- docs/DECISIONS.md) && printf '%s\n' "$n" | cut -f2 | sed 's/^$/0/'   # [HEAD=0 EXPECT==0 GUARD MUTATION: removing or changing any existing line of DECISIONS.md makes the count non-zero] no existing line was removed or changed</automated>
    <automated>B=$(cat "${TMPDIR:-/tmp}/pgu-base.txt") && python3 -I -c "import re,subprocess,sys;B=sys.argv[1];F=sys.argv[2:];pat=re.compile(r'^def (test_[a-z0-9_]+)\(',re.M);old=set(n for f in F for n in pat.findall(subprocess.run(['git','show',B+':'+f],capture_output=True,text=True).stdout));new=set(n for f in F for n in pat.findall(open(f).read()));gone=old-new;ok=gone=={'test_a_fast_drag_asks_for_one_wanted_window_and_then_the_last_position'} and {'test_a_drag_across_thirty_positions_shows_the_previous_chart_and_then_the_final_one'}<=new and len(new-old)==9;print(int(ok));sys.exit(not ok)" "$B" tests/service/test_svc_chart_lazy.py tests/service/test_svc_chart_context.py tests/service/test_svc_chart_shift.py   # [HEAD=0 EXPECT==1 GUARD MUTATION: removing or renaming any test function beyond the one planned rename makes it 0] exactly one test function name is gone (the renamed one) and nine are new (the renamed one and the eight new tests)</automated>
    <automated>cat src/gli/chart.py docs/DECISIONS.md tests/service/svc_lazy.py tests/service/test_svc_chart_lazy.py tests/service/test_svc_chart_context.py tests/service/test_svc_chart_shift.py | grep -c -i -E 'dx[y]|usd[x]'   # [HEAD=0 EXPECT==0 GUARD MUTATION: writing either trademarked dollar-index name in these files makes the count non-zero (D8)]</automated>
    <automated>n=$(git log --oneline "$(cat "${TMPDIR:-/tmp}/pgu-base.txt")"..HEAD) && printf '%s\n' "$n" | sed '/^$/d' | wc -l   # [HEAD=error:1 EXPECT==2] the two commits of this task (the sources and tests, then the records)</automated>
    <automated>sha256sum src/gli/chart.py tests/service/svc_lazy.py tests/service/test_svc_chart_lazy.py tests/service/test_svc_chart_context.py tests/service/test_svc_chart_shift.py   # a measurement, not a gate: record the five values for K201 (chart.py was 0d6d012c...5601 at 06d6a25)</automated>
  </verify>
  <done>The pins of the context and shift files carry the derived values (equal to the drafted ones), the style expectations and the reload driver are repaired with every claim kept, all eight chart files pass (104, 254 and 43 passed, one skip as at HEAD), the guard, research, decision-selection, lint, type and scrub gates hold at their HEAD values, svg.py, api.py, pagecache.py and the other pinned files, the plain and context scripts and the methodology are unchanged, no dependency or fixture changed, K200 to K202 are the only rows under the new heading with every printed value recorded, exactly one test was renamed and none removed, and the work is in two commits.</done>
</task>

</tasks>

<threat_model>
## Trust Boundaries

| Boundary | Description |
|----------|-------------|
| window reply to the page script | Unchanged by this plan: a reply is data the script parses and imports; text in it that came from data sources is data, never markup or instruction |
| location.hash to the script | Unchanged: the hash is untrusted input checked against whitelists read from the page |
| the reader's drag to the server | New load shape: one drag can now cause up to 33 requests of the same read-only route in a rest, bounded by RADIUS, AHEAD and the idle rule |
| the script to the user's eyes | The loading and failure texts are the only user-visible status; a note that never shows could hide a real stall |
| the pinned tests to the served bytes | The pins restate the new bytes; a wrong pin would let a wrong page pass |

## STRIDE Threat Register

Threat IDs are unique within the phase; the earlier quick tasks number their threats under their own phase ids, so no number is reused. `T-pgu-SC` is the reserved supply-chain row.

| Threat ID | Category | Component | Severity | Disposition | Mitigation Plan |
|-----------|----------|-----------|----------|-------------|-----------------|
| T-pgu-01 | Tampering | script text written to the DOM (cross-site scripting) through the new status text or the prefetch | high | mitigate | the only new text writes are the two fixed strings through `textContent`; the insertion path (`DOMParser` as xml, allow-lists, `importNode`, `textContent`) is untouched and prefetched windows go through the same `absorb`; the sink scan of the script text, the nine hostile-reply tests, the vocabulary test and the page CSP stay and are re-run in every task |
| T-pgu-02 | Denial of service | the route (a drag now causes up to 33 requests per rest, 17 at the latest start) | medium | accept | the service is private behind Tailscale and single-owner; the pump waits for the wanted window, runs at most AHEAD = 2 requests at once, only RADIUS = 16 positions each side, only on a rest, never for Max or 10y, never while the window in view has failed (a failing server is asked once, not 32 times: pinned by the loading test and mutation row M13), and a held or pending window is never asked again; each request is a pool-thread read of 9 to 15 ms and 1.2 to 3.3 KB gzipped; the host CPU during a ring is unverified and is an owner check |
| T-pgu-03 | Denial of service | the browser (DOM growth from a larger cache) | low | mitigate | LIMIT = 48 windows is bounded at about 5.2 thousand nodes whatever the history length (measured node cost, section P6), Max never evicted, the window in view and the one just fetched never evicted; the bound test and mutation row M5 pin it; browser memory per node is unverified |
| T-pgu-04 | Repudiation | the reader not told about a real stall (the note waits 300 ms; a failure is shown at once) | low | mitigate | a wait past DELAY always shows the note, and a failure is never delayed (rows M1 and M12); the previous chart under the note is labelled by the read-out of the position asked for; K200 records the delay as a design value to tune after the owner has looked |
| T-pgu-05 | Spoofing | location.hash selecting a window the page does not offer | medium | mitigate | the hash grammar, the whitelist and every hostile-hash test are unchanged and unedited; a restored hash fetches the window in view and the ring around it, all inside the offered starts (the pump takes starts from the page's own list) |
| T-pgu-06 | Tampering | a stale or wrong pin passing a wrong page, or a pin edited to fit | medium | mitigate | the executor derives each pin by running the code and compares it with the drafted value and with the final shas of the edited files (a difference is a stop); the plain and context scripts, STYLE and CONTEXT_STYLE, the 20 pinned files, api.py and pagecache.py are gated unchanged; 17 mutation rows show the new tests have teeth |
| T-pgu-07 | Information disclosure | logs and error bodies | low | accept | no server code changes; the script writes no value into the page except the two fixed strings; the route's 400 and 404 bodies are unchanged |
| T-pgu-08 | Elevation of privilege | an unauthenticated read-only route being hit more often | low | accept | the same read-only data as `/v1/history` and the page, behind Tailscale, no write path and no credential added; the prefetch uses the same route with the same guards |
| T-pgu-SC | Tampering | npm/pip/cargo installs | high | mitigate | no package is installed or added: pyproject.toml and uv.lock are untouched (gate), the script uses browser built-ins only, the tests use node, pytest and the repository's own helpers; the package-legitimacy gate has nothing to check, and a task that needed an install would stop for a blocking human checkpoint |
</threat_model>

<verification>
Source audit (all four artefact types; every item is covered by a task; none is missing):

| Source | Item | Covered by |
|--------|------|------------|
| GOAL | the scroll bar is smooth: no layout shift, no flashing note, previous chart kept, windows in hand shown at once, windows fetched ahead of the drag | P1 to P6, E1 to E15, Tasks 1 and 2, N1 to N8 |
| GOAL | the four suspected causes confirmed or refuted from the code, with no claim of a browser observation (O1) | section R, P7, K200, the objective's unverified list |
| GOAL | no layout shift: reserve the line, change text and visibility, not `display` (O2) | P1, P2, E1, E6, E7, E8, N3, mutation rows M3, M14, M15, M16 |
| GOAL | the note only after a short delay, the value stated, never a flash, previous chart stays (O3) | P3, P4, E3 to E6, N1, N2, the loading test, rows M1, M2, M10, M12 |
| GOAL | idle-time outward prefetch, nearest first, concurrency 1 to 2, bounded memory, the cache size from measured node cost, held window shown at once (O4) | P5, P6, E9 to E15, N4 to N8, the drag, neighbour and bound tests, rows M4 to M9, M11, M13 |
| GOAL | ETag/304 and server cost weighed with numbers, api.py unchanged unless justified (O5) | P7, the sha gate on api.py and pagecache.py, K200, K202 |
| GOAL | safe insertion, hash grammar, one nonce script and style, no inline handler, no external host, CSP and svg.py unchanged (O6) | P8, the sink scan, the unchanged hash gate, the 20-file pin gate, the unedited hostile-reply and hostile-hash tests |
| GOAL | new pins derived by the executor, stop on a missing anchor (O7) | section S (S5), section X, Task 3 step 1, T-pgu-06 |
| GOAL | pinned tests rewritten with claims kept and named; six kinds of new fake-timer tests each with a mutation check (O8) | section T, section L, section M (17 rows) |
| GOAL | what is unverifiable stated, owner checks listed (O9) | the objective's unverified list, the success criteria, K201 and K202 |
| GOAL | named gate, no full suite (O10); hard guards (O11); three tasks, tracer first, K200 onward under a new dated heading (O12) | Task 3 verify list, T-pgu-SC and the guard gates, task order, section K |
| REQ | RA-3 (one embedded HTML chart page, a stored SVG per print, one webhook) | the page stays one embedded document; the stored per-print charts and the webhook are untouched; frontmatter requirements |
| RESEARCH | the seed card of this task: confirmed causes, per-window measurements, the 304 finding, the page rules, the levers not built | P1 to P11, section R, K200 and K202 |
| RESEARCH | SEED-261213-scrollbar and K190 (scroll-bar behaviour, the shift note, the read-out), SEED-261214-loadtime and K195 to K199 (page weight, lazy windows, route and cache) | P2, P8, the amendments to K197 in K200 |
| CONTEXT | D8 (never the two trademarked dollar-index names), K183 (geometry equal by construction, client-drawn rejected), K190 (grammar, notes), K197 (lazy windows: three phrases amended, the rest kept), K198 (the record shape) | the D8 gates, P8, the amendment list of K200, section K |

Exclusions, not gaps: any server change (api.py, pagecache.py), a bulk route, a server window cache, `max-age`, prefetching other spans, layout-only shift note, compression changes, a service worker, any change to svg.py, the stored charts, the page CSP, the plain or context script, the methodology (P11).

Gates (run by the executor, values recorded in K201): the verify lists of Tasks 1, 2 and 3 above. Baselines named HEAD were measured in planning at 06d6a25 (lazy 35 items, gzip 28, cache 33, page plus context plus shift 254 passed and 1 skipped, svg 33 and store 10, guards 217, research guards 55, decision selection 239, ruff 0, mypy 0, token scrub 0 hits, default scrub 1835 allowed and 0 hits, 20 pinned files, one methodology line OK); the executor re-measures them before editing (S7).

Not run by the executor: the full `pytest -q -m "not slow"` and the scrub of the fixture roots (the orchestrator runs them), any browser, any request through Tailscale Serve or to the host, the real store's window sizes. K201 must say so.

What a human must check in a browser and on the tailnet (nothing here could; mark each result in K202 when done):
1. On a laptop, click 1y and drag the range slowly and then fast across 30 positions or more: the chart must not jump up or down at any point (the reserved status line and the reserved shift note), the read-out follows the thumb, the previous chart stays until a window is there, and most positions show a chart the moment the thumb rests. Nothing here was seen.
2. On a phone (touch drag on the range): the same, and no blank line under the slider that looks wrong at the latest window (the reserved space).
3. Throttle the network in the developer tools (Slow 3G or similar) and drag: no note for a fast window, the note appears after about 0.3 s of waiting and stays at least 0.5 s so that it can be read; with the network offline the failure text shows at once and the previous chart stays.
4. In the Network panel after clicking 1y at the latest window: about 17 window requests (1 wanted and 16 earlier ring windows) and none for Max, 10y or a page opened without a hash; after a drag to the middle and a rest: up to 33, at most 2 at a time, none while a wanted window is awaited; after a reload with a hash: the window in view and its ring.
5. In the Memory or Elements panel after a long drag: the number of DOM nodes under the window holder stays bounded (about 5 thousand at most), and a held window appears without any request.
6. Over the tailnet: the time of one window request (the planning route cost is 9 to 15 ms in process), and the host CPU while a ring of 33 windows is fetched; whether Tailscale Serve passes the prefetch burst without trouble.
7. A screen reader or the `aria-live` behaviour for the delayed note is unverified.
</verification>

<success_criteria>
- The status line is in the page at all times with a reserved height and is never hidden; the hidden shift note keeps its box; the script never writes the hidden property of the status line; dragging moves nothing on the page (confirmed by the stub-DOM logs; the screen is unverified).
- The loading text appears only after 300 ms of waiting, stays at least 500 ms, is never written for a fast reply, and the failure text is written at once; both strings are unchanged; the previous chart stays under the note; a held window is shown at once with no request for it.
- At a rest the script prefetches outward from the window in view, nearest first, 16 positions each side, at most 2 requests at once, never while a wanted request is in flight or queued, never for Max or 10y, and a failed window is asked once; the cache holds 48 windows with Max pinned; a 30 position drag ends on the right chart with 34 window requests and never more than 1 + 2 in flight.
- The lazy script is 14,891 bytes of ASCII with the drafted sha256 and holds no markup sink; the plain and context scripts, STYLE, CONTEXT_STYLE, the page CSP, svg.py, api.py, pagecache.py, the 20 pinned files, the methodology and the dependencies are unchanged; the page grows by about 1.1 KB plain and 0.3 KB gzipped and stays inside every unchanged budget.
- Seven existing lazy tests that fail by design are repaired with their claims kept (six rewritten, the script pin by its two constants, one of the six renamed, none removed), eight new tests pass, the 17 mutation rows bite, the failing set was within the table at every step and is empty at the end, and the named gate holds at the values written beside each command.
- K200 to K202 are recorded after K199 under the new heading, K200 amends three phrases of K197 and states which suspected causes were confirmed from code, which inferred and which are unverifiable; the work is two commits plus the planning artefacts.
- Unverified and handed to the owner: every browser, touch, Tailscale Serve and host check listed above.
</success_criteria>

<output>
Create `.planning/quick/261214-pgu-scroll-bar-loading-flicker-prefetch-lazy/261214-pgu-SUMMARY.md` when done
</output>
