---
phase: quick-261212-spf
plan: 01
type: execute
wave: 1
depends_on: []
files_modified:
  - src/gli/chart.py
  - tests/service/test_svc_chart_page.py
  - docs/DECISIONS.md
autonomous: true
requirements: [RA-3]

estimate:
  tokens: 45000
  raw_tokens: 45000
  tasks: 3
  confidence: low

must_haves:
  truths:
    - "On a history longer than 120 months the chart page offers four span buttons (Max, 10y, 5y, 1y) and four span charts; Max is the default, visible, and the other three carry the hidden attribute"
    - "A span of N months (10y = 120, 5y = 60, 1y = 12) is offered (button and chart) only when the history has MORE than N months; 1 year is the smallest span (owner ruling 2026-12-12); Max is always offered when the chart renders"
    - "Each span chart is svg.render_svg over the last N official months only; the Max chart is byte-identical to the single chart the page drew before this change"
    - "The selected span is kept in location.hash (#span=5y) and restored on load; an unknown or unavailable value shows Max"
    - "The hover read-out maps the pointer over the visible span's own svg into that span's points (pts.slice(-N), all points for Max)"
    - "The page reloads itself every 15 minutes (the scheduler's default tick) keeping the span through the hash, with no visible text about it"
    - "src/gli/svg.py and src/gli/api.py are byte-unchanged; page_csp is unchanged; one nonce script, one nonce style, every store string escaped, nothing external, no inline handlers"
    - "docs/DECISIONS.md has row K173 under a new heading '## 2026-12-12 — Chart page timespans' at the end of the file"
  artifacts:
    - path: src/gli/chart.py
      provides: "span buttons, one server-rendered svg per span, span toggle + hash + per-span hover + 15-minute reload in the single nonce script"
      contains: "RELOAD_MS"
    - path: tests/service/test_svc_chart_page.py
      provides: "span offering, span content, Max byte identity, script content, CSP/escaping/no-external checks on a long history"
      contains: "span-max"
    - path: docs/DECISIONS.md
      provides: "K173 row under the new dated heading"
      contains: "| K173 |"
  key_links:
    - from: src/gli/chart.py
      to: src/gli/svg.py
      via: "svg.render_svg called unchanged over points[-N:] per span and over all points for Max"
      pattern: "svg\\.render_svg\\("
    - from: src/gli/chart.py
      to: src/gli/api.py
      via: "chart.page_html (signature unchanged) and chart.page_csp (text unchanged) called by the GET / route"
      pattern: "page_html|page_csp"
    - from: src/gli/chart.py
      to: src/gli/chart.py
      via: "script reads data-span / data-months of each div.span wrapper and slices the /v1/history points for that span"
      pattern: "data-months"
---

<objective>
Add time spans to the one embedded chart page: buttons Max, 10y (120 months), 5y (60), 1y (12), with one server-rendered inline SVG per span from the existing `svg.render_svg`, a span offered only when the history has more months than the span, the chosen span kept in `location.hash`, the hover read-out following the visible span, and a 15-minute self-reload. Record the change as DECISIONS row K173.

Purpose: owner dev note 2026-12-12 (`.planning/seeds/SEED-261212-spans-chart-timespans-and-grids.md`), with 1 year as the smallest span by owner ruling 2026-12-12. This is a PAGE-ONLY change: `src/gli/svg.py` is not touched because `gli verify` re-renders every stored chart of a live official print from it and compares byte for byte.

Output: changed `src/gli/chart.py`, extended `tests/service/test_svc_chart_page.py`, one new section with row K173 at the end of `docs/DECISIONS.md`.
</objective>

<execution_context>
@/home/user/glisy/.claude/gsd-core/workflows/execute-plan.md
@/home/user/glisy/.claude/gsd-core/templates/summary.md
</execution_context>

<context>
@.planning/STATE.md
@.claude/CLAUDE.md
@src/gli/chart.py
@src/gli/svg.py
@tests/service/test_svc_chart_page.py
@.planning/seeds/SEED-261212-spans-chart-timespans-and-grids.md

<interfaces>
Facts read from the tree at HEAD 5240334 (do not re-derive):

- `src/gli/api.py` GET `/` calls `chart.page_html(history=..., status=..., edges=methodology.band_edges, names=methodology.band_names, standing_line=disclaimer.STANDING_LINE, nonce=...)` and sends `chart.page_csp(nonce)`, `Cache-Control: no-store`. `history` is the result of `ops.call("history", {})` (default kind official, limit 1000) and is the same list the script gets from `fetch('/v1/history')`. Neither the signature of `page_html` nor the text of `page_csp` may change; api.py is not edited.
- `chart._chart_section(history, edges, names, standing_line)` today builds `svg.ChartPoint(ref_period, score, origin, kind, print_id)` for every `history.points` item, calls `svg.render_svg(points, edges=edges, names=names, standing_line=standing_line)`, returns the text `.rstrip("\n")`, and returns `<p class="muted">Chart not available.</p>` when history/edges/names is None or render_svg raises ValueError.
- `svg.render_svg` emits one `<svg ...>...</svg>`; every official point is one `x,y` pair in exactly one of the `points="..."` attributes (polyline `backtest` for origin backfill, `live` otherwise); x-axis labels are `<text class="axis-label" ...>FIRST</text>` and `...>LAST</text>`. Geometry constants `svg.LEFT = 48`, `svg.WIDTH = 720`, `svg.RIGHT = 24`.
- `gli.config.DEFAULT_TICK_MINUTES = 15.0` is the scheduler's default tick. `chart.py` must keep importing only the standard library and `gli.svg` (module docstring), so the reload constant lives in chart.py and the TEST cross-checks it against `DEFAULT_TICK_MINUTES`.
- Page text tests (existing, must keep passing) forbid in the whole page: the substring of two slashes outside the SVG namespace, `http://` outside the namespace, `https://`, `src=`, `<link`, `@import`, `style=`, `<img`, any match of the regex for whitespace + `on` + lowercase letters + optional space + `=` (so no JS identifier like a word starting with lowercase `on` followed by `=`), more than one `<script`, more than one `</script>`, more than one `<style`. The 4-month test world (2026-07 to 2026-10) must still give exactly one `</svg>` and exactly five `class="band"`.
- Baselines: `sha256sum src/gli/svg.py` = `462f7fd94ec0d132e41c042bbdc2203f5beaef6d403ac33836965239d8a4e826`; `sha256sum src/gli/api.py` = `278393ff5722934f09765fbe5e3041eadd181cd26d6f037f1ce4705077bc11b8`; the chart gate (`test_svc_chart_page.py test_svc_chart_svg.py test_svc_chart_store.py`) = 57 passed at HEAD.
</interfaces>
</context>

<tasks>

<task type="tracer" tdd="true">
  <name>Task 1: Span buttons and one svg per span, end to end through GET / (with per-span hover)</name>
  <files>src/gli/chart.py, tests/service/test_svc_chart_page.py</files>
  <behavior>
    - Through GET / with the history operation replaced by N synthetic official months: N=130 and N=121 offer buttons and span charts [max, 10y, 5y, 1y]; N=120 and N=61 offer [max, 5y, 1y]; N=60, 40 and 13 offer [max, 1y]; N=12 and N=1 offer [max] only.
    - In every case the Max wrapper has no hidden attribute and its button has aria-pressed="true"; every other wrapper carries hidden and its button aria-pressed="false"; button order equals wrapper order.
    - For N=130 each span chart equals `svg.render_svg` over the last N points (rstrip of the trailing newline), holds exactly N coordinate pairs across its points attributes, and its axis labels are points[-N].ref_period and points[-1].ref_period.
    - The Max chart equals the old code path byte for byte: render_svg over ALL points (ChartPoint built from every history point exactly as today) with the methodology band edges and names and `disclaimer.STANDING_LINE`; checked on N=130 and on the real 4-month world.
    - If render_svg raises ValueError only for the 60-month input, the 5y button and wrapper are absent and the others remain; if it always raises, the page shows "Chart not available." with no button and no span wrapper (monkeypatch `gli.svg.render_svg`).
  </behavior>
  <action>
In `src/gli/chart.py` (the ONLY source file touched in this plan; never edit `src/gli/svg.py` or `src/gli/api.py`):

1. Add a module constant `SPANS: tuple[tuple[str, str, int], ...]` = (("max", "Max", 0), ("10y", "10y", 120), ("5y", "5y", 60), ("1y", "1y", 12)) — key, button label, months (0 means all points). Order is the button and wrapper order. 1 year is the smallest span by owner ruling 2026-12-12; do not add the seed's 3 month, 1 month or 1 week spans.

2. Rework `_chart_section` (same parameters, same None handling): build the ChartPoint list exactly as today. Render Max first with exactly today's call `svg.render_svg(points, edges=edges, names=names, standing_line=standing_line)`; if that raises ValueError return today's `<p class="muted">Chart not available.</p>` unchanged (no buttons, no wrappers). Then for each other span with months N, only when `len(points) > N`, render `svg.render_svg(points[-N:], edges=..., names=..., standing_line=...)` (no other argument, default title); a ValueError omits that span (no button, no wrapper). Do not slice by calendar date; the last N official months is the definition.

3. Emit, joined with newlines: a button group line `<div id="spans" role="group" aria-label="Time span">`, then one line per offered span `<button type="button" data-span="KEY" aria-pressed="true|false">LABEL</button>` (true only for max), then `</div>`; then per offered span a wrapper `<div class="span" id="span-KEY" data-span="KEY" data-months="N">` (Max: `data-months="0"`, no hidden; every other span adds ` hidden` right before `>`), a newline, the svg text with its trailing newline stripped, a newline, `</div>`. Pass KEY, LABEL and N through `_e` even though they are constants. The wrapper class must not be `band` (an existing test counts `class="band"`). The Max svg text must be byte-identical to today's chart (no attribute added inside any svg; hidden lives on the wrapper).

4. Add to `STYLE` only small rules for the button group (e.g. `#spans{margin:.25rem 0 .5rem}`, `#spans button{font:inherit;margin-right:.25rem}`, `#spans button[aria-pressed="true"]{font-weight:bold}`). No `style=` attribute anywhere, no new style element.

5. Rewrite the hover part of `_script` (still one function, still one nonce script, text written with `textContent` only, behaviour attached with `addEventListener` only): keep `list`, `hover`, `line(p)`, the same-origin `fetch('/v1/history')` and the Months list exactly. Collect the span wrappers with `document.querySelectorAll('div.span')` and the buttons with `document.querySelectorAll('#spans button')` (convert to arrays with `Array.prototype.slice.call`). Add `show(key)` that sets each wrapper's `hidden` property to whether its `data-span` differs from key and sets each button's `aria-pressed` to 'true' or 'false'. Attach a `click` listener to each button that calls `show` with that button's `data-span` (Task 2 swaps this for the hash). Replace today's first-svg lookup: after the fetch, for EACH wrapper take its own svg via the wrapper's `querySelector('svg')`, read `n = Number(getAttribute('data-months'))`, set the span's points to `pts.slice(-n)` when n is above 0 and to `pts` otherwise, skip the wrapper when it has no svg or fewer than 2 points, and attach a `mousemove` listener on that svg that maps the pointer with the SAME constants as today (`svg.LEFT`, `svg.WIDTH - svg.RIGHT`, `svg.WIDTH`, interpolated from Python) into that span's points and clamps the index. Hidden svgs receive no pointer events, so the visible span drives the read-out. Do not write JavaScript line comments (two slashes) and do not name any JS identifier starting with lowercase `on`.

6. Update the module docstring to say the page draws one chart per offered span (Max, 10y, 5y, 1y; a span only when the history is longer) with the same `svg.render_svg`, and that `svg.py` is not changed by the page.

In `tests/service/test_svc_chart_page.py` (follow its fixtures, helpers and style; write these tests first and see them fail):
- `synthetic_points(view, count)`: `count` copies of `view.points[0]` via `model_copy(update=...)` with print_id i+1, ref_period monthly from 2014-01 (`f"{2014 + i // 12}-{i % 12 + 1:02d}"`), a varying score (for example `float((i * 7) % 101)`), display `f"{score:.1f}"`, origin "backfill" and backtest True for all but the last two (origin "live", backtest False), kind "final".
- `long_history_operations(count)`: modeled on `hostile_operations`, replaces the `history` handler with one returning the real view `model_copy(update={"points": synthetic_points(view, count), "count": count})`.
- A regex helper that parses each wrapper into (key, months, hidden, svg text) and one that lists button keys and their aria-pressed values; a helper `old_chart(history, methodology)` that reproduces today's single-chart call over all points.
- The parametrized offering test (counts and expected keys listed in behavior), the N=130 span-content test, the Max byte-identity tests (N=130 and the real world), and the two ValueError tests (monkeypatch `svg.render_svg` with a wrapper around the original that raises on `len(points) == 60`, and one that always raises).
  </action>
  <verify>
    <automated>uv run --group research python -I -m pytest -q -p no:cacheprovider tests/service/test_svc_chart_page.py</automated>
    <automated>printf '%s  %s\n' 462f7fd94ec0d132e41c042bbdc2203f5beaef6d403ac33836965239d8a4e826 src/gli/svg.py 278393ff5722934f09765fbe5e3041eadd181cd26d6f037f1ce4705077bc11b8 src/gli/api.py | sha256sum -c - | grep -c ': OK$'   # [HEAD=2 EXPECT==2 @5240334 GUARD MUTATION: any edit to src/gli/svg.py or src/gli/api.py drops the count below 2] both files must keep the HEAD hashes</automated>
  </verify>
  <done>All existing page tests still pass unchanged (4-month world: one `</svg>`, five bands, one script, one style); the new offering, span-content, Max byte-identity and ValueError tests pass; svg.py and api.py hashes equal the baselines; committed.</done>
</task>

<task type="auto" tdd="true">
  <name>Task 2: Span kept in location.hash, 15-minute reload, and the page rules re-proved on a long history</name>
  <files>src/gli/chart.py, tests/service/test_svc_chart_page.py</files>
  <behavior>
    - The script text (extracted from the single nonce script of GET / on N=130) contains `location.hash`, the prefix `#span=`, a `hashchange` listener, a `click` listener, `pts.slice(-`, `textContent`, `location.reload()`, `str(chart.RELOAD_MS)`, and the strings of `svg.LEFT`, `svg.WIDTH - svg.RIGHT`, `svg.WIDTH`; it does not contain the old first-svg lookup (the querySelector call with the bare svg selector) and does not contain `innerHTML`.
    - `chart.RELOAD_MS == int(DEFAULT_TICK_MINUTES * 60 * 1000) == 900000` (import `DEFAULT_TICK_MINUTES` from `gli.config`).
    - The page text with the script element removed contains neither "reload" nor "minute" (case-insensitive): no visible text about the auto-update.
    - On N=130: the CSP header nonce equals the nonce of the one script and the one style, `<script` and `<style` each appear once, and `chart.page_csp("abc")` equals the exact string it returns at HEAD (pin it literally, including `frame-ancestors 'none'`).
    - On N=130 with hostile strings on the last synthetic point (ref_period, display and band set to the existing HOSTILE_ID / HOSTILE_CONNECTOR style payloads) plus the hostile status operation: no raw payload appears, the escaped forms appear, no `<img`, exactly one `<script` and one `</script>`.
    - On N=130 the "nothing external / no inline handlers / no forbidden names" checks of `test_the_page_loads_nothing_external_and_has_no_inline_handlers` hold (factor them into one helper used by both the existing test and the new one).
  </behavior>
  <action>
In `src/gli/chart.py`:

1. Add `RELOAD_MS = 15 * 60 * 1000` with a one-line comment that it matches the scheduler's default 15-minute tick (the page is server-rendered per request with no-store, so a reload shows the latest print).

2. In `_script`, add hash handling to the same function body: `pick()` returns the text after the `#span=` prefix of `location.hash` when it equals the `data-span` of one of the wrappers on this page (compare with `getAttribute` equality while looping over the wrapper array; NEVER build a CSS selector or markup from the hash), otherwise `'max'`. Change each button's `click` listener to set `location.hash = 'span=' + key` (key from the button's `data-span`) instead of calling `show` directly; add `window.addEventListener('hashchange', ...)` that calls `show(pick())`; call `show(pick())` once synchronously before the fetch so a restored hash takes effect at load (an unknown or unavailable value falls back to Max). Add `window.setTimeout(function () { location.reload(); }, RELOAD_MS)` with `RELOAD_MS` interpolated from Python; the reload keeps the URL hash, so the span survives. Add no visible text about the reload. Keep: one script element, nonce unchanged, `textContent` only, `addEventListener` only, no JavaScript line comments (two slashes), no identifier starting with lowercase `on`.

3. Do not touch `page_csp`, `SVG_CSP`, `page_html`'s signature, `src/gli/svg.py` or `src/gli/api.py`.

In `tests/service/test_svc_chart_page.py`: add the tests in behavior (a `script_text(response_text)` helper that takes the body between the nonce script's opening tag and `</script>`; a helper `assert_nothing_external(text)` holding the existing checks, used by the existing no-external test and the new N=130 one; a variant of `hostile_operations` that also applies `long_history_operations` with hostile values on the last point). Keep every existing test.

Then check the generated script is valid JavaScript with node (offline syntax check only; node 22 is on PATH in this container).
  </action>
  <verify>
    <automated>uv run --group research python -I -m pytest -q -p no:cacheprovider tests/service/test_svc_chart_page.py tests/service/test_svc_chart_svg.py tests/service/test_svc_chart_store.py</automated>
    <automated>f=$(mktemp --suffix=.js) && uv run --group research python -I -c "import re;from gli import chart;print(re.search(r'<script nonce=\"n\">\n(.*)</script>', chart.page_html(history=None,status=None,edges=None,names=None,standing_line='s',nonce='n'), re.S).group(1))" > "$f" && node --check "$f" && echo NODE_CHECK_OK; rm -f "$f"   # [HEAD=present EXPECT==present @5240334 GUARD MUTATION: a JavaScript syntax error in the rewritten _script removes the NODE_CHECK_OK line] the script must stay valid JavaScript</automated>
    <automated>grep -c "location.reload()" src/gli/chart.py   # [HEAD=0 EXPECT>=1]</automated>
    <automated>printf '%s  %s\n' 462f7fd94ec0d132e41c042bbdc2203f5beaef6d403ac33836965239d8a4e826 src/gli/svg.py 278393ff5722934f09765fbe5e3041eadd181cd26d6f037f1ce4705077bc11b8 src/gli/api.py | sha256sum -c - | grep -c ': OK$'   # [HEAD=2 EXPECT==2 @5240334 GUARD MUTATION: any edit to src/gli/svg.py or src/gli/api.py drops the count below 2] both files must keep the HEAD hashes</automated>
  </verify>
  <done>Chart gate passes with more than 57 tests; node syntax check prints NODE_CHECK_OK; svg.py and api.py unchanged; committed.</done>
</task>

<task type="auto">
  <name>Task 3: DECISIONS row K173 under a new dated heading, then the gate</name>
  <files>docs/DECISIONS.md</files>
  <action>
Append to the END of `docs/DECISIONS.md` (after the K172 row; keep exactly one trailing newline; use Edit, never rewrite the file) a new section in the format of the `## 2026-12-12 — G4 host work...` section: a blank line, the heading line `## 2026-12-12 — Chart page timespans`, a blank line, the intro line `Rows continue the numbering from K172 (K173). This heading is outside every phase lint.`, a blank line, the header `| # | Decision | Reason |`, the separator `|---|---|---|`, and one row `| K173 | **...** ... | ... |`.

The row (three cells; the text of a cell must never contain space-bar-space; never write either trademarked dollar-index name) says, in the style of K170 to K172:
- Lead (bold): Decision (owner, 2026-12-12) and change: the chart page offers time spans Max, 10y, 5y and 1y, with 1 year the smallest span by owner ruling 2026-12-12; the change is page-only and `src/gli/svg.py` and the stored charts are unchanged.
- Body: only `src/gli/chart.py` changed; each span is `svg.render_svg` over the last N official months (120, 60, 12), offered (button and chart) only when the history holds more than N months; Max is the default and is byte-identical to the previous single chart; still one page, one nonce script, one nonce style, `page_csp` unchanged, buttons wired with `addEventListener`, text written with `textContent` only; the span is kept in `location.hash` (`#span=5y`) and an unknown or unavailable value falls back to Max; the hover read-out uses the visible span's svg and points (`pts.slice(-N)`); the page reloads every 15 minutes (the scheduler's default tick, `DEFAULT_TICK_MINUTES` in `src/gli/config.py`) and keeps the span through the hash, with no visible text; `gli verify` still re-renders every stored chart identically because the renderer is untouched (state the svg.py SHA-256 before and after as observed). The seed's 3 month, 1 month and 1 week spans are not offered (official prints are monthly; owner ruling). Grids, the cursor, resize and dark mode stay seeds (`.planning/seeds/SEED-261212-spans-chart-timespans-and-grids.md` for grids, `.planning/seeds/SEED-261212-cursor-chart-cursor.md`, `.planning/seeds/SEED-261212-resize-resizable-chart.md`, `.planning/seeds/SEED-261212-dark-dark-mode.md`). Report the gate commands of this plan with the pass counts actually observed in this session; never claim anything not run (the full not-slow run and scrub are run by the orchestrator afterwards; say they are not yet run by this task).
- Reason cell: the owner's dev note and ruling of 2026-12-12; `svg.py` stays fixed so stored charts stay reproducible; evidence paths `src/gli/chart.py`, `tests/service/test_svc_chart_page.py`, `.planning/seeds/SEED-261212-spans-chart-timespans-and-grids.md`.

Then run the whole gate below and fix anything it reports before marking done.
  </action>
  <verify>
    <automated>uv run --group research python -I -m pytest -q -p no:cacheprovider tests/service/test_svc_chart_page.py tests/service/test_svc_chart_svg.py tests/service/test_svc_chart_store.py</automated>
    <automated>uv run --group research ruff check src tests/service</automated>
    <automated>uv run --group research mypy</automated>
    <automated>uv run --group research python -I -m pytest -q -p no:cacheprovider -m "not slow" -k "decision or phase_gate or docs"   # 239 tests selected at HEAD (collected without -m)</automated>
    <automated>grep -c "^## 2026-12-12 — Chart page timespans$" docs/DECISIONS.md   # [HEAD=0 EXPECT==1]</automated>
    <automated>grep -c "^| K173 | " docs/DECISIONS.md   # [HEAD=0 EXPECT==1]</automated>
    <automated>python3 -I -c "import sys;t=open('docs/DECISIONS.md',encoding='utf-8').read();r=[l for l in t.splitlines() if l.startswith('| K173 | ')];n=sum(t.lower().count(w) for w in ('dx'+'y','us'+'dx'));ok=len(r)==1 and len(r[0][2:-2].split(' | '))==3 and n==0 and t.endswith('|\n') and not t.endswith('\n\n');print(int(ok));sys.exit(not ok)"   # [HEAD=0 EXPECT==1] prints 1 and exit 0 only for one K173 row with three cells, count 0, single trailing newline</automated>
    <automated>printf '%s  %s\n' 462f7fd94ec0d132e41c042bbdc2203f5beaef6d403ac33836965239d8a4e826 src/gli/svg.py 278393ff5722934f09765fbe5e3041eadd181cd26d6f037f1ce4705077bc11b8 src/gli/api.py | sha256sum -c - | grep -c ': OK$'   # [HEAD=2 EXPECT==2 @5240334 GUARD MUTATION: any edit to src/gli/svg.py or src/gli/api.py drops the count below 2] both files must keep the HEAD hashes</automated>
  </verify>
  <done>K173 is the only row under the new last heading, has three cells, cites existing evidence paths and states only observed results; chart gate, ruff, mypy and the decision/phase_gate/docs selection all pass; svg.py and api.py byte-unchanged; committed. The full `pytest -m "not slow"` and the scrub are left to the orchestrator.</done>
</task>

</tasks>

<threat_model>
## Trust Boundaries

| Boundary | Description |
|----------|-------------|
| store / data source -> HTML page | ref_period, display, band, kind, series ids and connector names come from the store and from fetched text; they are data, never markup |
| URL fragment -> page script | `location.hash` is attacker-controllable through a crafted link |
| page script -> same-origin API | `fetch('/v1/history')` JSON is store-derived data written into the page |
| stored chart -> `gli verify` | stored SVGs of live official prints must re-render byte for byte from `svg.py` |

## STRIDE Threat Register

| Threat ID | Category | Component | Severity | Disposition | Mitigation Plan |
|-----------|----------|-----------|----------|-------------|-----------------|
| T-spf-01 | Tampering (XSS) | `chart._chart_section` span wrappers and svgs | high | mitigate | span svgs come only from `svg.render_svg` (escapes every string); wrapper keys, labels and months pass through `_e`; Task 2 hostile test on a 130-month history asserts raw payloads absent and escaped forms present |
| T-spf-02 | Tampering | `location.hash` handling in `_script` | medium | mitigate | `pick()` accepts a value only by `getAttribute` equality against the page's own wrappers, falls back to `'max'`, never builds a selector or markup from the hash; script writes with `textContent` only (Task 2 asserts no `innerHTML`) |
| T-spf-03 | Elevation of privilege | page CSP / inline code | high | mitigate | `page_csp` text pinned literally by a test; exactly one nonce script and one nonce style; buttons wired with `addEventListener`, inline-handler regex check re-run on the 130-month page |
| T-spf-04 | Repudiation / integrity | `gli verify` over stored charts | high | mitigate | `src/gli/svg.py` not edited: `sha256sum` gate equals `462f7fd9...e826` in every task; Max chart asserted byte-identical to the old single chart |
| T-spf-05 | Denial of service | 15-minute `location.reload()` | low | accept | one GET / per open tab per 15 minutes on a single-owner tailnet service; same cadence as the scheduler tick |
| T-spf-SC | Tampering | npm/pip/cargo installs | high | mitigate | no package is installed or added by this plan; if any task appears to need one, stop and ask (package-legitimacy gate) |
</threat_model>

<verification>
- Chart gate: `uv run --group research python -I -m pytest -q -p no:cacheprovider tests/service/test_svc_chart_page.py tests/service/test_svc_chart_svg.py tests/service/test_svc_chart_store.py` passes (HEAD baseline 57 passed; expect more).
- `uv run --group research ruff check src tests/service` and `uv run --group research mypy` pass.
- `uv run --group research python -I -m pytest -q -p no:cacheprovider -m "not slow" -k "decision or phase_gate or docs"` passes.
- `sha256sum src/gli/svg.py src/gli/api.py` equals the HEAD baselines.
- The generated script passes `node --check`.
- JS behaviour (toggle, hash restore, hover) is proven here by script-text tests and a syntax check only; a browser check on the host is the owner's, and the SUMMARY must say so.
</verification>

<success_criteria>
- Span buttons and charts appear exactly for spans shorter than the history (boundaries 121/120, 61/60, 13/12 covered); Max always, default, visible.
- Each span chart holds only its last N months; Max is byte-identical to the previous chart.
- Hash restore with Max fallback, per-span hover, 15-minute reload present in the single nonce script; no visible reload text.
- CSP, one script, one style, escaping, nothing external, no inline handlers all still proven by tests.
- `svg.py` and `api.py` unchanged; K173 recorded under `## 2026-12-12 — Chart page timespans`.
</success_criteria>

<output>
Create `.planning/quick/261212-spf-chart-page-timespans-max-10y-5y-1y-small/261212-spf-SUMMARY.md` when done
</output>
