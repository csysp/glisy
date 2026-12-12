---
phase: quick-261212-tum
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
  tokens: 50000
  raw_tokens: 50000
  tasks: 3
  confidence: low

must_haves:
  truths:
    - "Inside every span wrapper of GET / the chart svg comes first, byte-unchanged, and is followed by a separate overlay svg (class marks, same viewBox, width and height as the chart, aria-hidden, pointer-events none) that holds the vertical marker lines and labels"
    - "Every marker line's x equals the x the chart's own polyline uses for the point of that month (svg._xs expression, including the one-point centre case), checked against the rendered chart on 1, 12, 60, 120 and 130 month histories"
    - "The marker rule is picked by the number of months the chart shows, with thresholds equal to the 1y, 5y and 10y span sizes taken from SPANS: up to 12 months every month labelled (month name; month and year at the first marker and at each January); up to 60 every quarter start labelled (year at January, month name at Apr, Jul and Oct); up to 120 every January labelled with the year plus unlabelled July lines when they fit; above 120 Januaries labelled every 1, 2, 5 or 10 years (the smallest step that gives at most 12 labels) with the other Januaries as unlabelled lines when they fit"
    - "Labels never crowd: adjacent labels are at least 30 viewBox units apart in every overlay; an overlay holds at most 12 labels, except a quarter overlay (5y, or a Max of 13 to 60 months), which holds at most 20"
    - "Labels are built only from a ref_period that parses as YYYY-MM with ASCII digits and a month 1 to 12; a hostile ref_period gives no marker and never appears in an overlay, raw or escaped"
    - "src/gli/svg.py and src/gli/api.py are byte-unchanged; the generated page script is unchanged; page_csp is unchanged; one nonce script, one nonce style, no style= attribute, no src=, nothing external, no inline handlers"
    - "docs/DECISIONS.md ends with a new heading '## 2026-12-12 — Chart page month and year markers' holding the single row K174"
  artifacts:
    - path: src/gli/chart.py
      provides: "markers(periods) rules, overlay_svg(periods), overlay emitted after each span chart, overlay CSS in the single nonce style"
      contains: 'class="marks"'
    - path: tests/service/test_svc_chart_page.py
      provides: "marker x equals chart point x, exact labels per span, crowding bounds, hostile periods, layering checks; existing assertions updated for the overlay"
      contains: "mark-label"
    - path: docs/DECISIONS.md
      provides: "K174 under the new dated heading"
      contains: "| K174 |"
  key_links:
    - from: src/gli/chart.py
      to: src/gli/svg.py
      via: "overlay x mirrors svg._xs using svg.LEFT, svg.WIDTH, svg.RIGHT; y uses svg.TOP and svg.BOTTOM; render_svg output is inserted unchanged"
      pattern: "svg\\.(LEFT|TOP|BOTTOM)"
    - from: src/gli/chart.py
      to: src/gli/chart.py
      via: "_chart_section passes the same point list it gives render_svg (all points for Max, points[-N:] for a span) to overlay_svg"
      pattern: "overlay_svg\\("
    - from: src/gli/chart.py
      to: src/gli/chart.py
      via: "the unchanged script finds the chart with w.querySelector('svg') because the chart is the wrapper's first svg; the overlay ignores pointer events (CSS rule and attribute)"
      pattern: "pointer-events"
---

<objective>
Add vertical month and year markers to every span chart of the embedded chart page, chosen by the span so labels never crowd, as a separate page-level SVG layer drawn over each chart. Owner request 2026-12-12: "Vertical month/year markers following the selected timeframe." Record it as DECISIONS row K174.

Purpose: orientation in time on the Max, 10y, 5y and 1y charts. This is a PAGE-ONLY change. `src/gli/svg.py` and `src/gli/api.py` are not touched: `gli verify` re-renders every stored chart of a live official print from `svg.py` and compares byte for byte, and the Max chart must stay byte-identical to `svg.render_svg` over all points. So the markers live in a second inline svg next to each chart (option (a) of the request), never inside the string `render_svg` returned.

Output: changed `src/gli/chart.py`, extended `tests/service/test_svc_chart_page.py`, one new section with row K174 at the end of `docs/DECISIONS.md`.

Planner resolutions (read before Task 1; each is recorded in K174):
- R1, the 5y label count. The request says "5y: every quarter start labelled" and also asks for a test of "never more than about 13 labels per overlay". Both cannot hold: every 60-month window holds exactly 20 quarter starts. This plan keeps the explicit quarter labels and makes "labels never crowd" testable by spacing instead: adjacent labels at least 30 viewBox units apart (the quarter rule gives 32.95 at 60 months; the year at January is the year alone, the other quarter starts are three-letter month names). The count cap is 12 for every overlay except a quarter overlay, whose cap is 20. If the owner prefers the cap, the quarter rule changes to year labels with unlabelled quarter lines, a one-line change to the rule.
- R2, Max on a short history. A literal "Max: years" rule gives no marker at all on a history without a January (the four-month test world 2026-07 to 2026-10 would get none). The rule is therefore picked by the number of months the chart shows, with thresholds equal to the span sizes from `SPANS` (12, 60, 120): the 1y, 5y and 10y charts get exactly their rules, and Max gets the rule of the smallest span that holds it, or the year-step rule beyond 120 months (the owner's real store, 154 months at K172, gets labels every second year).
- R3, label placement. Labels sit above the plot area (baseline y = svg.TOP - 10 = 18), outside the band shading and clear of the chart's own first/last axis labels at y = svg.BOTTOM + 16. Known visual limit: when the last score is near 100 its end label (y = end_y - 8, near 20) can touch a marker label at the right end; accepted, stated in the SUMMARY.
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
@.planning/quick/261212-spf-chart-page-timespans-max-10y-5y-1y-small/261212-spf-SUMMARY.md
@.planning/seeds/SEED-261212-spans-chart-timespans-and-grids.md

<interfaces>
Facts read from the tree at HEAD 5520c8d (do not re-derive):

- `svg._xs(count)` (confirmed by reading svg.py): `left, right = float(LEFT), float(WIDTH - RIGHT)`; when `count == 1` it returns `[(left + right) / 2.0]` (the single point is centred, 372.00); otherwise `[left + index * (right - left) / (count - 1) for index in range(count)]`. Note the expression order: index times width, then divided by (count - 1). `svg._n(value)` formats `f"{value:.2f}"` and maps `-0.00` to `0.00`. Constants: `LEFT = 48`, `WIDTH = 720`, `RIGHT = 24`, `HEIGHT = 300`, `TOP = 28`, `PLOT_HEIGHT = 184`, `BOTTOM = 212`, `AXIS_STROKE = "#7b8794"`. Points are placed by index only (no calendar gaps); a point with origin backfill goes in the `backtest` polyline, any other in the `live` polyline, each in month order.
- `render_svg` draws text at: axis labels y = BOTTOM + 16 (first period at x = LEFT anchored start, last at x = WIDTH - RIGHT anchored end, or one centred label for a single point), legend y = BOTTOM + 36, standing line y = BOTTOM + 56, band names right-aligned inside the bands, the end score label at (end_x - 8, end_y - 8). The area above y = TOP is empty. The chart's root tag begins `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 720 300" width="720" height="300" role="img"`.
- `chart._chart_section` builds `svg.ChartPoint` for every history point, renders Max with `svg.render_svg(points, ...)` (ValueError returns `<p class="muted">Chart not available.</p>`), then each other span of `SPANS` with `points[-months:]` only when `len(points) > months` (ValueError drops that span). It emits the button group, then per offered span the wrapper line `<div class="span" id="span-KEY" data-span="KEY" data-months="N">` (non-Max add ` hidden` before `>`), a line with the chart text (`.rstrip("\n")`), and `</div>`.
- The script (`chart._script`) collects wrappers with `document.querySelectorAll('div.span')`, takes each wrapper's chart with `w.querySelector('svg')` (the FIRST svg in the wrapper), and attaches `mousemove` to it. It needs no change. Baseline: `sha256(chart._script('n'))` = `b15c70994d7fb8a7139475e94afba37cd8a7d294fccbd4ea2bad5874a1cc5f54`.
- `STYLE` already has `svg{max-width:100%;height:auto}`. The `hidden` attribute hides a wrapper only through the browser's default `[hidden]{display:none}`: any author rule that sets `display` on `div.span` would show hidden spans, so no such rule may be added.
- Tests: `wrappers(text)` returns `(key, months, hidden, body)` where body is everything between the wrapper line and `\n</div>`; several existing tests compare that body with `svg.render_svg` output, and three assert a `</svg>` count (line 92: `== 1` on the real world; line 388: `== len(expected)` in the offering test; line 430: `== 1` on the real world). `synthetic_points(view, count)` makes months from 2014-01 (backfill, the last two live); `long_history_operations(count, last_update=...)` and `long_page(db, repo_root, count)` serve them through GET /. The real test world has 4 official months, 2026-07 to 2026-10.
- Baselines at HEAD 5520c8d: `sha256sum src/gli/svg.py` = `462f7fd94ec0d132e41c042bbdc2203f5beaef6d403ac33836965239d8a4e826`; `sha256sum src/gli/api.py` = `278393ff5722934f09765fbe5e3041eadd181cd26d6f037f1ce4705077bc11b8`; chart gate (`test_svc_chart_page.py test_svc_chart_svg.py test_svc_chart_store.py`) 78 passed; `-m "not slow" -k "decision or phase_gate or docs"` selects 239 tests; node v22 at `/opt/node22/bin/node`.
- Expected marker outputs (computed by the planner from the rules below with the svg formula; the tests pin them):
  - 130 months from 2014-01, 1y (2023-11 to 2024-10): labels `Nov 2023, Dec, Jan 2024, Feb, Mar, Apr, May, Jun, Jul, Aug, Sep, Oct`, no minor line.
  - 130, 5y (2019-11 to 2024-10): labels `2020, Apr, Jul, Oct` then the same pattern for 2021, 2022, 2023, 2024 (20 labels), no minor line.
  - 130, 10y (2014-11 to 2024-10): labels `2015` to `2024` (10), minor lines at the Julys 2015-07 to 2024-07 (10).
  - 130, Max: labels `2014` to `2024` (11), no minor line.
  - Max on 154 months (2014-01 to 2026-10): labels `2014, 2016, 2018, 2020, 2022, 2024, 2026`, 6 minor lines (the odd-year Januaries).
  - Max on 400 months: labels `2015, 2020, 2025, 2030, 2035, 2040, 2045`, 27 minor lines.
  - Max on 12 months: `Jan 2014, Feb, ..., Dec`; on 40 months: 14 quarter labels; on 120 months: `2014` to `2023` plus 10 minor Julys; on 1 month: `Jan 2014` at x 372.00.
  - Real 4-month world: `Jul 2026, Aug, Sep, Oct`.
  - Smallest gap between adjacent labels: 58.91 (monthly at 12 points), 32.95 (quarterly at 60), 65.34 (yearly at 120), at least 50 for the year-step rule.
</interfaces>
</context>

<tasks>

<task type="tracer" tdd="true">
  <name>Task 1: Marker overlay per span chart, end to end through GET /, with every line on the chart's own point x</name>
  <files>src/gli/chart.py, tests/service/test_svc_chart_page.py</files>
  <behavior>
    - Through GET / with 1, 12, 60, 120 and 130 synthetic months: every offered span wrapper body is the chart svg, a newline, then one overlay svg whose opening tag starts with `<svg class="marks" `; the chart part still equals the existing expected `svg.render_svg` text for that span (the existing equality and Max byte-identity tests keep passing through the updated `wrappers()` helper).
    - For every overlay line: its data-month is one of the span's ref_periods at index i; x1 == x2 == the chart's own polyline x string for point i == the formula string (svg._xs expression, `.2f`, centre for one point); y1 == `f"{svg.TOP:.2f}"` and y2 == `f"{svg.BOTTOM:.2f}"`.
    - Every `mark` line has exactly one `mark-label` with the same data-month and the same x; `mark-minor` lines have no label; the count of `<line ` and `<text ` elements in an overlay equals the parsed line and label counts.
    - Real 4-month world: one wrapper (max), one overlay with 4 `mark` lines and labels `Jul 2026, Aug, Sep, Oct`; `</svg>` appears twice and `<svg class="marks"` once; five `class="band"` as before.
    - Offering test: `</svg>` count is twice the number of offered spans for every parametrized count (each offered span has a non-empty overlay at these lengths).
  </behavior>
  <action>
In `src/gli/chart.py` (the ONLY source file touched by this plan; never edit `src/gli/svg.py` or `src/gli/api.py`, and do not change `_script`, `page_csp`, `SVG_CSP`, `RELOAD_MS`, `SPANS` or the signature of `page_html`):

1. Add `import re` and `from typing import NamedTuple` (standard library only; the docstring's "imports the standard library and gli.svg only" stays true). Add constants: `MONTH_NAMES` (the twelve English three-letter month abbreviations, Jan to Dec); `MARK_FONT_SIZE = 10`; `MARK_LABEL_Y = svg.TOP - 10`; `MARK_TEXT_FILL = "#52606d"` (the page's muted colour); `MARK_OPACITY = "0.45"`; `MINOR_OPACITY = "0.25"`; `MIN_LINE_GAP = 16.0` (viewBox units an unlabelled line needs from its neighbour to be drawn); `MAX_YEAR_LABELS = 12`; `YEAR_STEPS = (1, 2, 5, 10)`; and `MARK_RULE_MONTHS`, the sorted non-zero month counts of `SPANS` (12, 60, 120), so the 1y, 5y and 10y spans map to their rules by construction (per R2).

2. Add `_period(text) -> tuple[int, int] | None`: `re.fullmatch` with the pattern of four ASCII digits, a hyphen, two ASCII digits written with the character class 0-9 (NOT the backslash-d class, which also matches non-ASCII digits), and a month from 1 to 12; anything else returns None. Labels and data-month values are built only from these two integers, never from the raw string.

3. Add `class Marker(NamedTuple)` with fields `index: int`, `month: str` (formatted `f"{year:04d}-{month:02d}"`) and `label: str | None` (None marks an unlabelled minor line). Add `markers(periods: Sequence[str]) -> list[Marker]`, in index order, with `n = len(periods)`, `step = (svg.WIDTH - svg.RIGHT - svg.LEFT) / (n - 1)` when n > 1, unparseable periods skipped, and the rule picked by n against `MARK_RULE_MONTHS` (per R2):
   - n up to 12 (monthly, the 1y rule): a marker at every parseable point; label is the month name, or month name, a space and the four-digit year for the first emitted marker and for every January.
   - n up to 60 (quarterly, the 5y rule, per R1): a marker at every point whose month is 1, 4, 7 or 10; label is the four-digit year at January and the month name otherwise.
   - n up to 120 (yearly, the 10y rule): a labelled marker (four-digit year) at every January; an unlabelled marker at every July only when `6 * step >= MIN_LINE_GAP`.
   - n above 120 (year step, the Max rule): among the Januaries pick the first step in `YEAR_STEPS` for which the number of Januaries whose year is divisible by the step is at most `MAX_YEAR_LABELS` (fall back to the last step); a labelled marker (four-digit year) at those Januaries; an unlabelled marker at the other Januaries only when `12 * step >= MIN_LINE_GAP`.
   An empty list gives no markers.

4. Add `_mark_xs(count)` and `_mark_n(value)` that mirror `svg._xs` and `svg._n` exactly (same float expression order `left + index * (right - left) / (count - 1)`, the count == 1 centre case, the `-0.00` fix), with a one-line comment that svg.py is frozen by `gli verify` and the tests compare these x values with the rendered chart's own coordinates. Do not import private names from svg.

5. Add `overlay_svg(periods: Sequence[str]) -> str`: return the empty string when `markers(periods)` is empty; otherwise lines joined with a newline and no trailing newline: the opening tag `<svg class="marks" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 W H" width="W" height="H" aria-hidden="true" pointer-events="none" font-family="sans-serif" font-size="10">` (W, H, 10 from `svg.WIDTH`, `svg.HEIGHT`, `MARK_FONT_SIZE`); then one line element per marker in index order, attribute order exactly `class`, `data-month`, `x1`, `y1`, `x2`, `y2`, `stroke`, `stroke-width`, `stroke-opacity`: class `mark` (labelled) or `mark-minor` (unlabelled), x1 = x2 = `_mark_n` of `_mark_xs(len(periods))[index]`, y1 = `_mark_n(svg.TOP)`, y2 = `_mark_n(svg.BOTTOM)`, stroke `svg.AXIS_STROKE`, stroke-width `1`, stroke-opacity `MARK_OPACITY` or `MINOR_OPACITY`, self-closed; then one text element per labelled marker in index order, attribute order exactly `class="mark-label"`, `data-month`, `x` (same x string as its line), `y` = `_mark_n(MARK_LABEL_Y)`, `text-anchor="middle"`, `fill` = `MARK_TEXT_FILL`, content the label; then `</svg>`. Pass data-month and label through `_e`. Use presentation attributes only (no `style=`, no `<style>`, no `<title>`, no `role`), and no class named `band`.

6. In `_chart_section`, keep every chart call and the button group exactly as they are; extend each offered entry with the overlay built from the ref_periods of the SAME point list given to `render_svg` (all points for Max, `points[-months:]` for a span), and when the overlay is not empty emit it as one more line right after the chart line inside the wrapper (wrapper line, chart, overlay, `</div>`). The chart text is inserted unchanged; the chart stays the first svg in the wrapper so the unchanged script's `w.querySelector('svg')` still finds the chart.

7. Append to `STYLE` exactly three rules: `div.span{position:relative}`, `div.span svg{display:block}` and `svg.marks{position:absolute;left:0;top:0;pointer-events:none}`. The existing `svg{max-width:100%;height:auto}` sizes both svgs from the same width and height attributes against the same containing block, so the overlay covers the chart exactly. Never set `display` on `div.span` itself (it would override the hidden attribute). No `style=` attribute anywhere, no second style element.

8. Update the module docstring: each span chart carries a page-level marker overlay (a second inline svg over the chart, pointer-events none) with month and year markers chosen by the number of months shown; the chart svg itself is still `svg.render_svg` output, unchanged.

In `tests/service/test_svc_chart_page.py` (write these first and see them fail; keep every existing test):
- Change `wrappers(text)` so the fourth item is the chart part only: the body up to and including its first `</svg>`; assert the remainder is either empty or a newline followed by one svg that starts with `<svg class="marks" ` and ends with `</svg>`. Add `overlays(text) -> dict[str, str]` (key to overlay text, empty string when absent) using the same parse.
- Change the three `</svg>` count assertions: line 92 and line 430 expect 2 and add `text.count('<svg class="marks"') == 1`; line 388 expects `2 * len(expected)`.
- Add regexes `MARK_LINE` (class mark or mark-minor, data-month of four and two ASCII digits, then x1, y1, x2, y2 as digit-and-dot strings, in that attribute order) and `MARK_LABEL` (`class="mark-label"`, data-month, x, y, `text-anchor="middle"`, `fill="#52606d"`, content up to `<`), a helper `chart_xs(chart_svg)` returning the x strings of the `backtest` polyline pairs followed by the `live` pairs (index order for the synthetic and real histories), and `formula_x(i, n)` written from the svg expression above.
- Add the parametrized test over counts 1, 12, 60, 120 and 130 that checks every behavior bullet above for every wrapper, the span's periods being the synthetic periods (all for Max, the last `months` otherwise); and the real-world overlay test (4 lines, labels `Jul 2026, Aug, Sep, Oct`, line x equal to the chart's 4 point x).
  </action>
  <verify>
    <automated>uv run --group research python -I -m pytest -q -p no:cacheprovider tests/service/test_svc_chart_page.py</automated>
    <automated>printf '%s  %s\n' 462f7fd94ec0d132e41c042bbdc2203f5beaef6d403ac33836965239d8a4e826 src/gli/svg.py 278393ff5722934f09765fbe5e3041eadd181cd26d6f037f1ce4705077bc11b8 src/gli/api.py | sha256sum -c - | grep -c ': OK$'   # [HEAD=2 EXPECT==2 @5520c8d GUARD MUTATION: any edit to src/gli/svg.py or src/gli/api.py drops the count below 2]</automated>
    <automated>test "$(uv run --group research python -I -c "import hashlib;from gli import chart;print(hashlib.sha256(chart._script('n').encode()).hexdigest())")" = b15c70994d7fb8a7139475e94afba37cd8a7d294fccbd4ea2bad5874a1cc5f54 && echo SCRIPT_UNCHANGED   # [HEAD=SCRIPT_UNCHANGED EXPECT==SCRIPT_UNCHANGED @5520c8d] if this ever fails, run node --check on the generated script as in the previous plan</automated>
    <automated>grep -c 'class="marks"' src/gli/chart.py   # [HEAD=0 EXPECT>=1]</automated>
  </verify>
  <done>Every existing page test passes with the updated helper and counts; the overlay x test passes on 1, 12, 60, 120 and 130 months and on the real world; svg.py and api.py hashes equal the baselines; the generated script hash equals the baseline; committed.</done>
</task>

<task type="auto" tdd="true">
  <name>Task 2: Label rules per span, crowding bounds, hostile periods and the layering rules, proved by tests</name>
  <files>src/gli/chart.py, tests/service/test_svc_chart_page.py</files>
  <behavior>
    - GET / on 130 months: the label texts and minor-line months of each overlay equal the 130-month lists in the interfaces block exactly (1y with the year at the first marker Nov 2023 and at Jan 2024; 5y the 20 quarter labels; 10y years 2015 to 2024 plus minor Julys; Max years 2014 to 2024).
    - `chart.markers` on generated month lists from 2014-01: Max lengths 1, 12, 40, 120, 154 and 400 give the label lists and minor counts in the interfaces block (154 is the owner's real store length at K172: every second year; 400 exercises the five-year step).
    - Crowding, for every overlay of GET / on counts 1, 4, 12, 13, 40, 60, 61, 120, 121, 130 and 154 and for `chart.markers` on 400 and 1000 months: adjacent label x values differ by at least 30.0 (a test constant `MIN_LABEL_GAP`), every label x lies within [svg.LEFT, svg.WIDTH - svg.RIGHT], label count is at most 20 for a chart of 13 to 60 months and at most 12 for any other length.
    - Hostile periods: `chart.markers` over `["2024-01", HOSTILE_ID, "2024-13", "2024-00", "24-01", "2024-1", " 2024-01", "２０２４-01"]` (the last uses full-width digits) yields exactly one marker, index 0, label `Jan 2024`; `chart.overlay_svg([])` and `chart.overlay_svg([HOSTILE_ID])` are empty strings. On GET / with 130 months, the hostile last point (existing `hostile_last` payloads) and the hostile status: no overlay contains the raw or the escaped hostile id, the 1y overlay has no marker at the last index, and the existing raw-absent, `<img`-absent, one-script checks hold.
    - Layering on GET / with 130 months: each wrapper body starts with the chart root tag (`<svg xmlns=` and contains `role="img"`) and its overlay tag equals the exact opening tag of Task 1 built from `svg.WIDTH`, `svg.HEIGHT`; the overlay has no `<script`, `<style`, `<title`, `role=` or `style=`; the style element contains the three Task 1 rules and no rule matching `div\.span\{[^}]*display`; the script still contains `w.querySelector('svg')` and `'mousemove'`; one script, one style and the pinned `page_csp` hold (existing tests).
  </behavior>
  <action>
In `tests/service/test_svc_chart_page.py`, add the tests in behavior, following the file's helpers (`long_page`, `long_history_operations`, `hostile_operations`, `wrappers`, `overlays`, `MARK_LINE`, `MARK_LABEL`, `script_text`) and a small local helper that generates `count` ref_period strings from a start year and month (monthly, `f"{year}-{month:02d}"`). Name the constant `MIN_LABEL_GAP = 30.0` and the caps 12 and 20 in the test module with a one-line comment citing R1 of this plan (quarter labels kept; spacing is the crowding guarantee). For the hostile page test reuse the dict `{"ref_period": HOSTILE_ID, "display": HOSTILE_CONNECTOR, "band": '<b>x</b>"'}` from `test_hostile_strings_on_a_long_history_appear_only_in_escaped_form` (lift it to a module constant if both tests need it).

In `src/gli/chart.py`: change nothing unless a new test exposes a rule bug; then fix the rule in `markers` or `overlay_svg` only, keeping every Task 1 format and the guards (svg.py, api.py, the script hash). Do not add JavaScript.
  </action>
  <verify>
    <automated>uv run --group research python -I -m pytest -q -p no:cacheprovider tests/service/test_svc_chart_page.py tests/service/test_svc_chart_svg.py tests/service/test_svc_chart_store.py   # [HEAD=78 passed EXPECT>78 passed]</automated>
    <automated>printf '%s  %s\n' 462f7fd94ec0d132e41c042bbdc2203f5beaef6d403ac33836965239d8a4e826 src/gli/svg.py 278393ff5722934f09765fbe5e3041eadd181cd26d6f037f1ce4705077bc11b8 src/gli/api.py | sha256sum -c - | grep -c ': OK$'   # [HEAD=2 EXPECT==2 @5520c8d GUARD MUTATION: any edit to src/gli/svg.py or src/gli/api.py drops the count below 2]</automated>
    <automated>test "$(uv run --group research python -I -c "import hashlib;from gli import chart;print(hashlib.sha256(chart._script('n').encode()).hexdigest())")" = b15c70994d7fb8a7139475e94afba37cd8a7d294fccbd4ea2bad5874a1cc5f54 && echo SCRIPT_UNCHANGED   # [HEAD=SCRIPT_UNCHANGED EXPECT==SCRIPT_UNCHANGED @5520c8d]</automated>
  </verify>
  <done>Chart gate passes with more than 78 tests; exact label lists, crowding bounds, hostile-period, and layering tests pass; svg.py and api.py byte-unchanged; script unchanged; committed.</done>
</task>

<task type="auto">
  <name>Task 3: DECISIONS row K174 under a new dated heading, then the named gate</name>
  <files>docs/DECISIONS.md</files>
  <action>
Append to the END of `docs/DECISIONS.md`, after the K173 row (use Edit, never rewrite the file; keep exactly one trailing newline), a new section in the format of the `## 2026-12-12 — Chart page timespans` section: a blank line, the heading `## 2026-12-12 — Chart page month and year markers`, a blank line, the intro `Rows continue the numbering from K173 (K174). This heading is outside every phase lint.`, a blank line, the header `| # | Decision | Reason |`, the separator `|---|---|---|`, and one row `| K174 | **...** ... | ... |`.

The row has three cells; no cell may contain space-bar-space; never write either trademarked dollar-index name. In the style of K173:
- Lead (bold): Decision (owner request, 2026-12-12) and change: the chart page draws vertical month and year markers on every span chart, chosen by the span; the change is page-only, and `src/gli/svg.py`, `src/gli/api.py` and the stored charts are unchanged.
- Body: only `src/gli/chart.py` changed (and its tests); the markers are a separate inline svg per span chart (class `marks`, same viewBox, width and height as the chart, `aria-hidden`, pointer events off by attribute and CSS) positioned over the chart by three CSS rules in the single nonce style; the chart svg is still `svg.render_svg` output, first in its wrapper, and the Max chart is byte-identical to the previous one; the page script is unchanged (state the observed script hash check). Marker x equals the chart's own point x (the same index formula as the chart, centred for one point; a test compares it with the rendered chart on 1, 12, 60, 120 and 130 months). The rules by months shown: up to 12, every month (year at the first marker and each January); up to 60, every quarter start (year at January); up to 120, every January with the year plus unlabelled July lines when they fit; above 120, Januaries every 1, 2, 5 or 10 years so at most 12 labels, other Januaries unlabelled. The thresholds are the 1y, 5y and 10y span sizes, so a short Max takes the rule of the smallest span that holds it (R2). The 5y chart labels all 20 quarter starts, so the "about 13 labels" cap of the request is replaced by a spacing bound of at least 30 viewBox units between labels (R1; a one-line rule change if the owner prefers fewer labels). Labels sit above the plot area, are built only from a ref_period that parses as YYYY-MM, and a hostile ref_period gives no marker. One nonce script, one nonce style, `page_csp` unchanged, no `style=` attribute, nothing external. State the svg.py and api.py SHA-256 checks as observed. Not part of this row: the data overlay of other indexes stays open pending the owner's choice of data source (licensing); general grids, the cursor, resize and dark mode stay seeds (`.planning/seeds/SEED-261212-spans-chart-timespans-and-grids.md`, `.planning/seeds/SEED-261212-cursor-chart-cursor.md`, `.planning/seeds/SEED-261212-resize-resizable-chart.md`, `.planning/seeds/SEED-261212-dark-dark-mode.md`). Report the gate commands of this plan with the pass counts actually observed in this session; the layout over the chart and the hover were not checked in a browser (left to the owner); the full not-slow run and the scrub are not yet run by this task.
- Reason cell: the owner's request of 2026-12-12; a separate layer keeps `svg.py` fixed so stored charts stay reproducible byte for byte; evidence paths `src/gli/chart.py`, `tests/service/test_svc_chart_page.py`, `.planning/quick/261212-tum-chart-page-vertical-month-year-markers-f/261212-tum-PLAN.md`.

Check every path named in the row exists before writing it. Then run the gate below (the executor must NOT run the full `pytest -m "not slow"` or the scrub; the orchestrator runs them afterwards) and fix anything it reports before marking done.
  </action>
  <verify>
    <automated>uv run --group research python -I -m pytest -q -p no:cacheprovider tests/service/test_svc_chart_page.py tests/service/test_svc_chart_svg.py tests/service/test_svc_chart_store.py</automated>
    <automated>uv run --group research ruff check src tests/service</automated>
    <automated>uv run --group research mypy</automated>
    <automated>uv run --group research python -I -m pytest -q -p no:cacheprovider -m "not slow" -k "decision or phase_gate or docs"   # [HEAD=239 selected, all pass EXPECT all pass]</automated>
    <automated>grep -c "^## 2026-12-12 — Chart page month and year markers$" docs/DECISIONS.md   # [HEAD=0 EXPECT==1]</automated>
    <automated>grep -c "^| K174 | " docs/DECISIONS.md   # [HEAD=0 EXPECT==1]</automated>
    <automated>python3 -I -c "import sys;t=open('docs/DECISIONS.md',encoding='utf-8').read();h='## 2026-12-12 — Chart page month and year markers\n';tail=t.split(h)[-1] if t.count(h)==1 else '';r=[l for l in tail.splitlines() if l.startswith('| K')];n=sum(t.lower().count(w) for w in ('dx'+'y','us'+'dx'));ok=len(r)==1 and r[0].startswith('| K174 | ') and len(r[0][2:-2].split(' | '))==3 and n==0 and t.endswith('|\n') and not t.endswith('\n\n');print(int(ok));sys.exit(not ok)"   # [HEAD=0 EXPECT==1] one K174 row, the only row under the last heading, three cells, no forbidden names, single trailing newline</automated>
    <automated>printf '%s  %s\n' 462f7fd94ec0d132e41c042bbdc2203f5beaef6d403ac33836965239d8a4e826 src/gli/svg.py 278393ff5722934f09765fbe5e3041eadd181cd26d6f037f1ce4705077bc11b8 src/gli/api.py | sha256sum -c - | grep -c ': OK$'   # [HEAD=2 EXPECT==2 @5520c8d GUARD MUTATION: any edit to src/gli/svg.py or src/gli/api.py drops the count below 2]</automated>
    <automated>test "$(uv run --group research python -I -c "import hashlib;from gli import chart;print(hashlib.sha256(chart._script('n').encode()).hexdigest())")" = b15c70994d7fb8a7139475e94afba37cd8a7d294fccbd4ea2bad5874a1cc5f54 && echo SCRIPT_UNCHANGED   # [HEAD=SCRIPT_UNCHANGED EXPECT==SCRIPT_UNCHANGED @5520c8d] the script did not change, so no node --check is needed; if it did change, extract it as the previous plan did and run node --check</automated>
  </verify>
  <done>K174 is the only row under the new last heading, has three cells, cites existing evidence paths and states only observed results; the chart gate, ruff, mypy and the decision/phase_gate/docs selection all pass; svg.py and api.py byte-unchanged; script unchanged; committed. The full `pytest -m "not slow"` and the scrub are left to the orchestrator.</done>
</task>

</tasks>

<threat_model>
## Trust Boundaries

| Boundary | Description |
|----------|-------------|
| store / data source -> HTML page | ref_period strings come from the store; they are data, never markup, and now also feed marker labels |
| page layer -> chart svg | the overlay sits over the chart and must not take its pointer events or change its bytes |
| stored chart -> `gli verify` | stored SVGs of live official prints must re-render byte for byte from `svg.py` |

## STRIDE Threat Register

| Threat ID | Category | Component | Severity | Disposition | Mitigation Plan |
|-----------|----------|-----------|----------|-------------|-----------------|
| T-tum-01 | Tampering (XSS) | `chart.markers` / `chart.overlay_svg` labels and data-month | high | mitigate | labels and data-month are built only from two integers parsed by a full match on ASCII digits with month 1 to 12, then passed through `_e`; Task 2 asserts a hostile ref_period gives no marker and appears in no overlay, raw or escaped |
| T-tum-02 | Elevation of privilege | page CSP / inline code | high | mitigate | no script change (hash guard in every task), no new style element, no `style=` attribute, presentation attributes only; existing one-script, one-style, pinned `page_csp`, nothing-external and inline-handler tests run on the 130-month page with overlays |
| T-tum-03 | Repudiation / integrity | `gli verify` over stored charts | high | mitigate | `src/gli/svg.py` and `src/gli/api.py` not edited (`sha256sum` guard in every task); the chart part of every wrapper is compared with `svg.render_svg` output and the Max chart with the old single chart |
| T-tum-04 | Denial of service (of the read-out) | overlay over the chart | low | mitigate | overlay carries `pointer-events="none"` and the CSS rule, comes after the chart in the wrapper so `w.querySelector('svg')` finds the chart; Task 2 asserts both; browser check left to the owner |
| T-tum-SC | Tampering | npm/pip/cargo installs | high | mitigate | no package is installed or added by this plan; if any task appears to need one, stop and ask (package-legitimacy gate) |
</threat_model>

<verification>
- Chart gate: `uv run --group research python -I -m pytest -q -p no:cacheprovider tests/service/test_svc_chart_page.py tests/service/test_svc_chart_svg.py tests/service/test_svc_chart_store.py` passes (78 at HEAD 5520c8d; expect more).
- `uv run --group research ruff check src tests/service` and `uv run --group research mypy` pass.
- `uv run --group research python -I -m pytest -q -p no:cacheprovider -m "not slow" -k "decision or phase_gate or docs"` passes (239 selected at HEAD).
- `sha256sum src/gli/svg.py src/gli/api.py` equals the HEAD baselines; the generated script hash equals `b15c7099...5f54`, so no `node --check` is needed.
- Not run by the executor: the full `pytest -m "not slow"` and the scrub (the orchestrator runs them). The overlay's position over the chart and the hover are proven only by markup and CSS-text tests; a browser check is the owner's, and the SUMMARY must say so and must name the known end-label limit of R3.
</verification>

<success_criteria>
- Every span chart has a marker overlay whose lines sit exactly on the chart's own point x for their months.
- 1y labels every month with the year at the first marker and at January; 5y labels the quarter starts with the year at January; 10y labels the years with unlabelled half-year lines; Max steps the years to at most 12 labels, or takes the rule of the smallest span that holds a shorter history.
- Labels at least 30 viewBox units apart; at most 12 labels per overlay, 20 for a quarter overlay.
- Max chart bytes unchanged; svg.py, api.py and the page script unchanged; one script, one style, CSP unchanged, escaping, nothing external, no inline handlers.
- K174 recorded under `## 2026-12-12 — Chart page month and year markers`.
</success_criteria>

<output>
Create `.planning/quick/261212-tum-chart-page-vertical-month-year-markers-f/261212-tum-SUMMARY.md` when done
</output>