"""The one embedded HTML chart page (RA-3, D-06, D12): server-rendered, self-contained, escaped.

``page_html`` turns the results of the ``history``, ``status`` and ``methodology`` operations into one
HTML5 document: the latest official point, the inline SVG charts of the official history, the freshness
table, the last run and the standing line. The page draws one chart per offered span (Max, 10y, 5y, 1y;
a span only when the history holds more months than the span) with the same ``svg.render_svg`` the
stored charts use; ``svg.py`` is not changed by the page, so every stored chart still re-renders
identically. Each span chart carries a page-level marker overlay (a second inline svg drawn over the
chart, pointer events off) with month and year markers chosen by the number of months shown; the chart
svg itself is still ``svg.render_svg`` output, unchanged. A few lines of same-origin vanilla JavaScript call ``/v1/history`` for a hover read-out and
write text with ``textContent`` only.

For the one-year and five-year spans the page also carries hidden shifted windows (a view of stored history) and
one control group per span (the five-year span moves in yearly steps): a start-month read-out, a Latest button, an input of type range and a fixed note. The
range has one position per window plus the latest one; dragging only previews (it toggles which pre-rendered
window is hidden), and the position is written to ``location.hash`` when the drag is released. Every window is
drawn by the same ``svg.render_svg`` call as the span charts (a one-year window starts at every stored month, a
five-year window at every twelfth stored month counted from the first one, so a start stays valid when months are
added); the marker overlay and the context layers are made from the window's own months.

``page_html(context=...)`` may add hidden context layers (a major index rebased to 100 at the first month of
each span, on a right-hand scale of its own, in a third svg with the chart's own viewBox) and the switcher
that shows one of them; with nothing to offer the page is the same bytes as without ``context``. Every label
of a layer comes from the fixed strings in ``CONTEXT_TEXT`` or from numbers that passed validation: a name,
label or citation inside a context object is never printed.

The page loads nothing external: no script source, no font, no image, no stylesheet link, no inline
event-handler attribute. Every string that came from the store or from a data source is passed through
``html.escape(..., quote=True)``: text from a source is data, never markup. The ``<style>`` and the one
``<script>`` carry a per-response nonce that the caller also places in the content security policy
(``page_csp``); the SVG asset route uses ``SVG_CSP``. This module imports the standard library and
``gli.svg`` only.
"""

from __future__ import annotations

import html
import math
import re
from collections.abc import Sequence
from typing import Any, NamedTuple

from gli import svg

PAGE_TITLE = "GLI v1.0"
NOT_AVAILABLE = "not available"
SVG_CSP = "default-src 'none'; style-src 'unsafe-inline'"
# Matches the scheduler's default 15-minute tick; the page is rendered per request with no-store, so a
# reload shows the latest print.
RELOAD_MS = 15 * 60 * 1000

# (key, button label, months); 0 months means every point. One year is the smallest span (owner, 2026-12-12).
SPANS: tuple[tuple[str, str, int], ...] = (("max", "Max", 0), ("10y", "10y", 120), ("5y", "5y", 60), ("1y", "1y", 12))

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
#spans{margin:.25rem 0 .5rem}
#spans button{font:inherit;margin-right:.25rem}
#spans button[aria-pressed="true"]{font-weight:bold}
div.span{position:relative}
div.span svg{display:block}
svg.marks{position:absolute;left:0;top:0;pointer-events:none}
"""

MONTH_NAMES = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
MARK_FONT_SIZE = 10
MARK_LABEL_Y = svg.TOP - 10  # above the plot area, clear of the chart's own axis labels
MARK_TEXT_FILL = "#52606d"
MARK_OPACITY = "0.45"
MINOR_OPACITY = "0.25"
MIN_LINE_GAP = 16.0  # viewBox units an unlabelled line needs from its neighbour to be drawn
MAX_YEAR_LABELS = 12
YEAR_STEPS = (1, 2, 5, 10)
# The span sizes (12, 60, 120): the 1y, 5y and 10y charts get exactly their rules; Max takes the rule of
# the smallest span that holds it (K174, R2).
MARK_RULE_MONTHS = tuple(sorted(months for _key, _label, months in SPANS if months))
_PERIOD = re.compile(r"([0-9]{4})-([0-9]{2})")


class ContextText(NamedTuple):
    """The fixed display strings of one context series (R4): nothing here comes from a context object."""

    name: str
    basis: str
    limit: str
    source: str


# The registry order is the order of ``view.REGISTRY`` (the FRED series, then the Yahoo series); the names
# and sources equal the registry's labels and citations, and a citation lacks its URL (the page prints no
# URL and no double slash).
CONTEXT_TEXT: dict[str, ContextText] = {
    "sp500": ContextText(
        name="S&P 500",
        basis="month-end close",
        limit="its source keeps only ten years of daily history",
        source="S&P Dow Jones Indices LLC, S&P 500 [SP500], retrieved from FRED, Federal Reserve Bank of St. Louis",
    ),
    "nasdaqcom": ContextText(
        name="Nasdaq Composite",
        basis="month-end close",
        limit="no earlier month of this series is stored",
        source="Nasdaq, Inc., NASDAQ Composite [NASDAQCOM], retrieved from FRED, Federal Reserve Bank of St. Louis",
    ),
    "nasdaqus500ew": ContextText(
        name="Nasdaq US 500 Large Cap Equal Weight",
        basis="month-end close",
        limit="its source starts in June 2017",
        source=(
            "Nasdaq, Inc., Nasdaq US 500 Large Cap Equal Weight Index [NASDAQNQUS500LCE], retrieved from FRED, "
            "Federal Reserve Bank of St. Louis"
        ),
    ),
    "sp500ew": ContextText(
        name="S&P 500 Equal Weight",
        basis="monthly close as served by Yahoo",
        limit="no earlier month of this series is stored",
        source="S&P Dow Jones Indices LLC, S&P 500 Equal Weight Index (price index) [^SP500EW], via Yahoo Finance",
    ),
    "rsp": ContextText(
        name="RSP (S&P 500 equal-weight ETF, dividend-adjusted)",
        basis="monthly close as served by Yahoo, adjusted for dividends",
        limit="no earlier month of this series is stored",
        source="Invesco S&P 500 Equal Weight ETF [RSP], via Yahoo Finance",
    ),
}
CONTEXT_STROKE = "#2b6cb0"
CONTEXT_LINE_WIDTH = "1.5"
CONTEXT_FONT_SIZE = 9
CONTEXT_INSET = 8
CONTEXT_TOP = svg.TOP + CONTEXT_INSET
CONTEXT_BOTTOM = svg.BOTTOM - CONTEXT_INSET
CONTEXT_TICK = 4
CONTEXT_LABEL_X = svg.WIDTH - 2
CONTEXT_MIN_POINTS = 2
CONTEXT_MAX_RAW = 1e12  # a raw level above this is not a plausible index level
CONTEXT_MAX_REBASED = 1e30  # a rebased value above this is dropped, so a tick label never exceeds five characters
CONTEXT_NOTE = "Not shown for this span: fewer than two months of data."
CONTEXT_CLOSING_SENTENCE = " Context only: not a forecast and not part of the index."

CONTEXT_STYLE = """\
#overlays{margin:.25rem 0 .5rem}
#overlays button{font:inherit;margin-right:.25rem}
#overlays button[aria-pressed="true"]{font-weight:bold}
div.ctx{position:absolute;left:0;top:0;width:100%;pointer-events:none}
.ctx-legend{font-size:.85rem;margin:.25rem 0}
.ctx-swatch{color:#2b6cb0}
"""

SHIFT_STYLE = """\
.shift{margin:.25rem 0 .5rem}
.shift button{font:inherit;margin-left:.5rem}
.shift input{width:100%;margin:.25rem 0}
.shift-read{margin-left:.5rem}
.shift-note{margin:.25rem 0}
"""


class ShiftSpec(NamedTuple):
    """A shiftable span: its key and length, the step between offered starts, and its fixed control texts."""

    key: str
    months: int
    step: int
    name: str
    caption: str
    latest: str
    note: str


# The shiftable spans (K183, then the scroll bar): the start offsets of a span are 0, step, 2 * step, ... counted
# from the first stored month, so an offered start stays valid when months are added at the end (anchored at the
# latest month, every start would move at each print). The one-year span offers every month; the five-year span
# offers every twelfth month, because a start at every month would add about 18 KB of page per month of history.
SHIFT_SPANS: tuple[ShiftSpec, ...] = (
    ShiftSpec(
        key="1y",
        months=12,
        step=1,
        name="one year",
        caption="Start month:",
        latest="Latest year",
        note="Shifted window: a view of stored history, not the latest year.",
    ),
    ShiftSpec(
        key="5y",
        months=60,
        step=12,
        name="five year",
        caption="Start month (yearly steps):",
        latest="Latest five years",
        note="Shifted window: a view of stored history, not the latest five years.",
    ),
)


def page_csp(nonce: str) -> str:
    """The content security policy of the page for one response's ``nonce``."""
    quoted = f"'nonce-{nonce}'"
    return (
        f"default-src 'none'; script-src {quoted}; style-src {quoted}; connect-src 'self'; "
        "img-src 'self' data:; base-uri 'none'; form-action 'none'; frame-ancestors 'none'"
    )


def _e(value: object) -> str:
    return html.escape(str(value), quote=True)


def _period(text: str) -> tuple[int, int] | None:
    """``(year, month)`` of a ``YYYY-MM`` reference period written with ASCII digits, else ``None``."""
    found = _PERIOD.fullmatch(text)
    if found is None:
        return None
    year, month = int(found.group(1)), int(found.group(2))
    return (year, month) if 1 <= month <= 12 else None


class Marker(NamedTuple):
    """One vertical marker: the point position, its ``YYYY-MM`` and the label (``None`` for a minor line)."""

    position: int
    month: str
    label: str | None


def markers(periods: Sequence[str]) -> list[Marker]:
    """The markers of a chart that shows ``periods``, in index order; the rule follows the month count."""
    count = len(periods)
    if count == 0:
        return []
    step = (svg.WIDTH - svg.RIGHT - svg.LEFT) / (count - 1) if count > 1 else 0.0
    parsed = [(index, _period(text)) for index, text in enumerate(periods)]
    found = [(index, ym) for index, ym in parsed if ym is not None]
    out: list[Marker] = []

    def add(index: int, year: int, month: int, label: str | None) -> None:
        out.append(Marker(index, f"{year:04d}-{month:02d}", label))

    if count <= MARK_RULE_MONTHS[0]:  # monthly: every month labelled
        for index, (year, month) in found:
            name = MONTH_NAMES[month - 1]
            label = f"{name} {year:04d}" if not out or month == 1 else name
            add(index, year, month, label)
    elif count <= MARK_RULE_MONTHS[1]:  # quarterly: every quarter start labelled
        for index, (year, month) in found:
            if month in (1, 4, 7, 10):
                add(index, year, month, f"{year:04d}" if month == 1 else MONTH_NAMES[month - 1])
    elif count <= MARK_RULE_MONTHS[2]:  # yearly: Januaries labelled, Julys as lines when they fit
        for index, (year, month) in found:
            if month == 1:
                add(index, year, month, f"{year:04d}")
            elif month == 7 and 6 * step >= MIN_LINE_GAP:
                add(index, year, month, None)
    else:  # year step: the smallest step of 1, 2, 5, 10 years that gives at most 12 labels
        januaries = [(index, year) for index, (year, month) in found if month == 1]
        chosen = YEAR_STEPS[-1]
        for candidate in YEAR_STEPS:
            if sum(1 for _index, year in januaries if year % candidate == 0) <= MAX_YEAR_LABELS:
                chosen = candidate
                break
        for index, year in januaries:
            if year % chosen == 0:
                add(index, year, 1, f"{year:04d}")
            elif 12 * step >= MIN_LINE_GAP:
                add(index, year, 1, None)
    return out


def _mark_xs(count: int) -> list[float]:
    # Mirrors svg._xs: svg.py is frozen by ``gli verify``; the tests compare these x with the chart's own.
    left, right = float(svg.LEFT), float(svg.WIDTH - svg.RIGHT)
    if count == 1:
        return [(left + right) / 2.0]
    return [left + index * (right - left) / (count - 1) for index in range(count)]


def _mark_n(value: float) -> str:
    text = f"{value:.2f}"
    return "0.00" if text == "-0.00" else text


def overlay_svg(periods: Sequence[str]) -> str:
    """The marker layer for a chart showing ``periods``: one inline svg, or ``""`` when there is no marker."""
    found = markers(periods)
    if not found:
        return ""
    xs = _mark_xs(len(periods))
    width, height = svg.WIDTH, svg.HEIGHT
    out = [
        f'<svg class="marks" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" '
        f'width="{width}" height="{height}" aria-hidden="true" pointer-events="none" '
        f'font-family="sans-serif" font-size="{MARK_FONT_SIZE}">'
    ]
    for marker in found:
        x = _mark_n(xs[marker.position])
        css = "mark" if marker.label is not None else "mark-minor"
        opacity = MARK_OPACITY if marker.label is not None else MINOR_OPACITY
        out.append(
            f'<line class="{css}" data-month="{_e(marker.month)}" x1="{x}" y1="{_mark_n(svg.TOP)}" '
            f'x2="{x}" y2="{_mark_n(svg.BOTTOM)}" stroke="{svg.AXIS_STROKE}" stroke-width="1" '
            f'stroke-opacity="{opacity}"/>'
        )
    for marker in found:
        if marker.label is None:
            continue
        out.append(
            f'<text class="mark-label" data-month="{_e(marker.month)}" x="{_mark_n(xs[marker.position])}" '
            f'y="{_mark_n(MARK_LABEL_Y)}" text-anchor="middle" fill="{MARK_TEXT_FILL}">{_e(marker.label)}</text>'
        )
    out.append("</svg>")
    return "\n".join(out)


def tick_text(value: float) -> str:
    """ASCII text of at most five characters for a scale end."""
    if value < 1:
        return f"{value:.2f}"
    if value < 10:
        return f"{value:.1f}"
    if value < 1000:
        return f"{value:.0f}"
    if value < 10000:
        return f"{value / 1000:.1f}k"
    if value < 1000000:
        return f"{value / 1000:.0f}k"
    return f"{value:.0e}"


def _context_y(value: float, lows: float, highs: float) -> float:
    """The y of a rebased value on the scale that spans ``lows`` to ``highs``; a flat series sits mid-scale."""
    if highs == lows:
        return (CONTEXT_TOP + CONTEXT_BOTTOM) / 2.0
    return CONTEXT_BOTTOM - (value - lows) / (highs - lows) * (CONTEXT_BOTTOM - CONTEXT_TOP)


class ContextLayer(NamedTuple):
    """One usable series for one span: its hidden layer, its hidden legend and what was drawn."""

    key: str
    layer: str
    legend: str
    first: str
    last: str
    points: int


def _context_level(value: object) -> float | None:
    """The raw level as a float when it is a finite, positive, plausible number, else ``None``."""
    if isinstance(value, bool) or not isinstance(value, int | float):
        return None
    try:
        level = float(value)
    except OverflowError:
        return None
    if not math.isfinite(level) or level <= 0.0 or level > CONTEXT_MAX_RAW:
        return None
    return level


def _context_months(series: Any, index_of: dict[str, int]) -> list[tuple[int, str, float]]:
    """``(index, period, level)`` of the months of ``series`` that are among the span's own, ascending."""
    found: dict[int, tuple[str, float]] = {}
    for point in getattr(series, "points", ()):
        period = getattr(point, "ref_period", None)
        if not isinstance(period, str) or period not in index_of:
            continue
        level = _context_level(getattr(point, "value", None))
        index = index_of[period]
        if level is not None and index not in found:
            found[index] = (period, level)
    return [(index, period, level) for index, (period, level) in sorted(found.items())]


def _context_runs(drawn: list[tuple[int, str, float, float]]) -> list[list[tuple[int, float]]]:
    """Runs of consecutive month indexes; a missing month starts a new run."""
    runs: list[list[tuple[int, float]]] = []
    previous = -2
    for index, _period_text, _level, rebased in drawn:
        if index != previous + 1:
            runs.append([])
        runs[-1].append((index, rebased))
        previous = index
    return runs


def context_layers(periods: Sequence[str], context: Sequence[Any] | None) -> list[ContextLayer]:
    """One record per usable context series for a chart that shows ``periods`` (the span's GLI months)."""
    if not context:
        return []
    index_of: dict[str, int] = {}
    for index, text in enumerate(periods):
        if isinstance(text, str) and _period(text) is not None and text not in index_of:
            index_of[text] = index
    xs = _mark_xs(len(periods))
    records: list[ContextLayer] = []
    seen: set[str] = set()
    for series in context:
        key = getattr(series, "key", None)
        if not isinstance(key, str) or key not in CONTEXT_TEXT or key in seen:
            continue
        months = _context_months(series, index_of)
        if not months:
            continue
        base = months[0][2]
        drawn = [(i, p, v, v / base * 100.0) for i, p, v in months]
        drawn = [m for m in drawn if math.isfinite(m[3]) and m[3] <= CONTEXT_MAX_REBASED]
        if len(drawn) < CONTEXT_MIN_POINTS:
            continue
        seen.add(key)
        words = CONTEXT_TEXT[key]
        lows = min(m[3] for m in drawn)
        highs = max(m[3] for m in drawn)

        def y_of(value: float, lows: float = lows, highs: float = highs) -> float:
            return _context_y(value, lows, highs)

        width, tall, right = svg.WIDTH, svg.HEIGHT, svg.WIDTH - svg.RIGHT
        out = [
            f'<svg class="ctx-layer" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {tall}" '
            f'width="{width}" height="{tall}" aria-hidden="true" pointer-events="none" '
            f'font-family="sans-serif" font-size="{CONTEXT_FONT_SIZE}">'
        ]
        for run in _context_runs(drawn):
            if len(run) > 1:
                pairs = " ".join(f"{_mark_n(xs[i])},{_mark_n(y_of(v))}" for i, v in run)
                out.append(
                    f'<polyline class="ctx-line" points="{pairs}" fill="none" stroke="{CONTEXT_STROKE}" '
                    f'stroke-width="{CONTEXT_LINE_WIDTH}"/>'
                )
            else:
                i, v = run[0]
                out.append(
                    f'<circle class="ctx-point" cx="{_mark_n(xs[i])}" cy="{_mark_n(y_of(v))}" r="2" '
                    f'fill="{CONTEXT_STROKE}"/>'
                )
        out.append(
            f'<line class="ctx-axis" x1="{_mark_n(right)}" y1="{_mark_n(CONTEXT_TOP)}" x2="{_mark_n(right)}" '
            f'y2="{_mark_n(CONTEXT_BOTTOM)}" stroke="{CONTEXT_STROKE}" stroke-width="1"/>'
        )
        ends = [(lows, y_of(lows))] if highs == lows else [(highs, y_of(highs)), (lows, y_of(lows))]
        for level, y in ends:
            out.append(
                f'<line class="ctx-tick" x1="{_mark_n(right)}" y1="{_mark_n(y)}" x2="{_mark_n(right + CONTEXT_TICK)}" '
                f'y2="{_mark_n(y)}" stroke="{CONTEXT_STROKE}" stroke-width="1"/>'
            )
            out.append(
                f'<text class="ctx-label" x="{_mark_n(CONTEXT_LABEL_X)}" y="{_mark_n(y + 3)}" text-anchor="end" '
                f'fill="{CONTEXT_STROKE}">{_e(tick_text(level))}</text>'
            )
        out.append("</svg>")
        first, last = drawn[0][1], drawn[-1][1]
        sentence = f"{words.name}: {words.basis}, rebased to 100 at {first}, on its own right-hand scale."
        if periods and first != periods[0]:
            sentence += f" The chart starts earlier than the line: {words.limit}."
        if periods and last != periods[-1]:
            sentence += f" The line ends at {last}: no later month of this series is stored."
        sentence += CONTEXT_CLOSING_SENTENCE + f" Source: {words.source}."
        layer = f'<div class="ctx" data-series="{key}" hidden>\n' + "\n".join(out) + "\n</div>"
        legend = (
            f'<p class="ctx-legend" data-series="{key}" hidden><span class="ctx-swatch">&#9632;</span> '
            f"{_e(sentence)}</p>"
        )
        records.append(ContextLayer(key, layer, legend, first, last, len(drawn)))
    return records


class ShiftWindow(NamedTuple):
    """One hidden shifted window: its first and last month, its chart text, marker overlay and context layers."""

    first: str
    last: str
    chart: str
    overlay: str
    layers: list[ContextLayer]


class ShiftWindows(NamedTuple):
    """The windows of one span in ascending start order, and the first and last month of its latest window."""

    spec: ShiftSpec
    windows: list[ShiftWindow]
    latest_first: str
    latest_last: str


def _consecutive(periods: Sequence[str]) -> bool:
    """``True`` when every period is a valid ``YYYY-MM`` and each is the month after the one before."""
    previous: int | None = None
    for text in periods:
        found = _period(text) if isinstance(text, str) else None
        if found is None:
            return False
        number = found[0] * 12 + found[1] - 1
        if previous is not None and number != previous + 1:
            return False
        previous = number
    return True


def shift_windows(
    points: Sequence[svg.ChartPoint],
    edges: Sequence[float],
    names: Sequence[str],
    standing_line: str,
    context: Sequence[Any] | None = None,
    key: str = SHIFT_SPANS[0].key,
) -> ShiftWindows | None:
    """One window per offered start of the span ``key`` over ``points``, or ``None`` when no shift can be offered.

    A window is ``months`` consecutive valid months drawn by the same ``svg.render_svg`` call as every span
    chart; its marker overlay and context layers come from ``overlay_svg`` and ``context_layers`` over the
    window's own months, so a layer is rebased to 100 at the window's first month that has a value. The offered
    starts are the offsets 0, ``step``, 2 * ``step`` and so on below the offset of the latest window, counted from
    the first point. The shift is offered only when there are more points than a window, the latest window is
    valid and at least one earlier window is valid; an invalid window, or one that cannot be rendered, is left out.
    """
    specs = {spec.key: spec for spec in SHIFT_SPANS}
    if key not in specs:
        raise ValueError(f"not a shiftable span: {key!r}")
    spec = specs[key]
    count = len(points)
    periods = [p.ref_period for p in points]
    if count <= spec.months or not _consecutive(periods[-spec.months :]):
        return None
    windows: list[ShiftWindow] = []
    for offset in range(0, count - spec.months, spec.step):
        shown = periods[offset : offset + spec.months]
        if not _consecutive(shown):
            continue
        try:
            drawn = svg.render_svg(
                points[offset : offset + spec.months], edges=edges, names=names, standing_line=standing_line
            )
        except ValueError:
            continue
        windows.append(
            ShiftWindow(shown[0], shown[-1], drawn.rstrip("\n"), overlay_svg(shown), context_layers(shown, context))
        )
    if not windows:
        return None
    return ShiftWindows(spec, windows, periods[-spec.months], periods[-1])


_SCRIPT_HEAD = (
    "(function () {\n"
    "  var list = document.getElementById('readout');\n"
    "  var hover = document.getElementById('hover');\n"
    "  var wraps = Array.prototype.slice.call(document.querySelectorAll('div.span'));\n"
    "  var buttons = Array.prototype.slice.call(document.querySelectorAll('#spans button'));\n"
    "  function line(p) {\n"
    "    return p.ref_period + '  ' + p.display + '  ' + p.band + (p.backtest ? '  back-test' : '  live');\n"
    "  }\n"
)

_SCRIPT_SPAN_ONLY = (
    "  function show(key) {\n"
    "    wraps.forEach(function (w) { w.hidden = w.getAttribute('data-span') !== key; });\n"
    "    buttons.forEach(function (b) {\n"
    "      b.setAttribute('aria-pressed', b.getAttribute('data-span') === key ? 'true' : 'false');\n"
    "    });\n"
    "  }\n"
    "  function pick() {\n"
    "    var h = location.hash;\n"
    "    var found = 'max';\n"
    "    if (h.indexOf('#span=') !== 0) { return found; }\n"
    "    var key = h.slice('#span='.length);\n"
    "    wraps.forEach(function (w) { if (w.getAttribute('data-span') === key) { found = key; } });\n"
    "    return found;\n"
    "  }\n"
    "  buttons.forEach(function (b) {\n"
    "    b.addEventListener('click', function () { location.hash = 'span=' + b.getAttribute('data-span'); });\n"
    "  });\n"
    "  window.addEventListener('hashchange', function () { show(pick()); });\n"
    "  show(pick());\n"
)

# The state is the pair (span, series) in location.hash: #span=<key> or #span=<key>&ctx=<series>. Any part that
# is not on the page's own whitelist (the span keys of the wrappers, the data-ctx values of the switcher)
# sends the whole state back to Max and None.
_SCRIPT_SPAN_AND_CTX = (
    "  var picks = Array.prototype.slice.call(document.querySelectorAll('#overlays button'));\n"
    "  var note = document.getElementById('ctx-note');\n"
    "  function has(items, name, value) {\n"
    "    return items.some(function (i) { return i.getAttribute(name) === value; });\n"
    "  }\n"
    "  function parse() {\n"
    "    var state = { span: 'max', ctx: 'none' };\n"
    "    var h = location.hash;\n"
    "    if (h.indexOf('#span=') !== 0) { return state; }\n"
    "    var parts = h.slice('#span='.length).split('&');\n"
    "    if (parts.length > 2 || !has(wraps, 'data-span', parts[0])) { return state; }\n"
    "    if (parts.length === 2) {\n"
    "      if (parts[1].indexOf('ctx=') !== 0) { return state; }\n"
    "      var series = parts[1].slice('ctx='.length);\n"
    "      if (series !== 'none' && !has(picks, 'data-ctx', series)) { return state; }\n"
    "      return { span: parts[0], ctx: series };\n"
    "    }\n"
    "    return { span: parts[0], ctx: 'none' };\n"
    "  }\n"
    "  function write(span, series) {\n"
    "    location.hash = 'span=' + span + (series === 'none' ? '' : '&ctx=' + series);\n"
    "  }\n"
    "  function apply(state) {\n"
    "    var current = null;\n"
    "    wraps.forEach(function (w) {\n"
    "      var chosen = w.getAttribute('data-span') === state.span;\n"
    "      w.hidden = !chosen;\n"
    "      if (chosen) { current = w; }\n"
    "    });\n"
    "    buttons.forEach(function (b) {\n"
    "      b.setAttribute('aria-pressed', b.getAttribute('data-span') === state.span ? 'true' : 'false');\n"
    "    });\n"
    "    var here = [];\n"
    "    if (current) {\n"
    "      Array.prototype.slice.call(current.querySelectorAll('div.ctx')).forEach(function (d) {\n"
    "        here.push(d.getAttribute('data-series'));\n"
    "      });\n"
    "    }\n"
    "    var effective = here.indexOf(state.ctx) >= 0 ? state.ctx : 'none';\n"
    "    Array.prototype.slice.call(document.querySelectorAll('[data-series]')).forEach(function (e) {\n"
    "      e.hidden = e.getAttribute('data-series') !== effective;\n"
    "    });\n"
    "    picks.forEach(function (b) {\n"
    "      var key = b.getAttribute('data-ctx');\n"
    "      b.disabled = key !== 'none' && here.indexOf(key) < 0;\n"
    "      b.setAttribute('aria-pressed', key === effective ? 'true' : 'false');\n"
    "    });\n"
    "    note.hidden = !(state.ctx !== 'none' && effective === 'none');\n"
    "  }\n"
    "  buttons.forEach(function (b) {\n"
    "    b.addEventListener('click', function () { write(b.getAttribute('data-span'), parse().ctx); });\n"
    "  });\n"
    "  picks.forEach(function (b) {\n"
    "    b.addEventListener('click', function () { write(parse().span, b.getAttribute('data-ctx')); });\n"
    "  });\n"
    "  window.addEventListener('hashchange', function () { apply(parse()); });\n"
    "  apply(parse());\n"
)


# One variant serves pages with and without context series: the state is the triple (span, start, series) in
# location.hash, written as #span=<key>[&from=<YYYY-MM>][&ctx=<series>] in that order only. A start is accepted
# only for a span that has a control group and only when it is one of that group's own starts (read from its
# data-windows labels); the last label is the latest window and its start is never written. Any part that is not
# on the page's own whitelist sends the whole state back to Max, no start and no series, without rewriting the
# hash. The range input previews (it hides the window in view and shows the one for the new position) and the
# change event, at the end of a drag or a key press, writes the hash. The script holds no span key and no series
# key: they come from the markup.
_SCRIPT_SHIFT = (
    "  var picks = Array.prototype.slice.call(document.querySelectorAll('#overlays button'));\n"
    "  var note = document.getElementById('ctx-note');\n"
    "  var groups = Array.prototype.slice.call(document.querySelectorAll('div.shift')).map(function (g) {\n"
    "    var labels = g.getAttribute('data-windows').split(',');\n"
    "    return {\n"
    "      span: g.getAttribute('data-span'),\n"
    "      group: g,\n"
    "      labels: labels,\n"
    "      starts: labels.map(function (l) { return l.slice(0, 7); }),\n"
    "      range: g.querySelector('input'),\n"
    "      read: g.querySelector('.shift-read'),\n"
    "      latest: g.querySelector('button'),\n"
    "      note: g.querySelector('.shift-note')\n"
    "    };\n"
    "  });\n"
    "  var table = {};\n"
    "  wraps.forEach(function (w) {\n"
    "    table[w.getAttribute('data-span') + '|' + (w.getAttribute('data-from') || '')] = w;\n"
    "  });\n"
    "  var shown = wraps.filter(function (w) { return !w.hidden; })[0] || null;\n"
    "  var current = { span: 'max', from: null, ctx: 'none' };\n"
    "  function has(items, name, value) {\n"
    "    return items.some(function (i) { return i.getAttribute(name) === value; });\n"
    "  }\n"
    "  function groupOf(span) {\n"
    "    var found = null;\n"
    "    groups.forEach(function (g) { if (g.span === span) { found = g; } });\n"
    "    return found;\n"
    "  }\n"
    "  function startAt(g, p) {\n"
    "    return p >= g.starts.length - 1 ? null : g.starts[p];\n"
    "  }\n"
    "  function parse() {\n"
    "    var state = { span: 'max', from: null, ctx: 'none' };\n"
    "    var h = location.hash;\n"
    "    if (h.indexOf('#span=') !== 0) { return state; }\n"
    "    var parts = h.slice('#span='.length).split('&');\n"
    "    if (parts.length > 3 || !has(wraps, 'data-span', parts[0])) { return state; }\n"
    "    var from = null;\n"
    "    var series = 'none';\n"
    "    var rest = parts.slice(1);\n"
    "    if (rest.length > 0 && rest[0].indexOf('from=') === 0) {\n"
    "      var g = groupOf(parts[0]);\n"
    "      var start = rest[0].slice('from='.length);\n"
    "      if (g === null || g.starts.indexOf(start) < 0) { return state; }\n"
    "      from = start === g.starts[g.starts.length - 1] ? null : start;\n"
    "      rest = rest.slice(1);\n"
    "    }\n"
    "    if (rest.length > 1) { return state; }\n"
    "    if (rest.length === 1) {\n"
    "      if (rest[0].indexOf('ctx=') !== 0) { return state; }\n"
    "      series = rest[0].slice('ctx='.length);\n"
    "      if (series !== 'none' && !has(picks, 'data-ctx', series)) { return state; }\n"
    "    }\n"
    "    return { span: parts[0], from: from, ctx: series };\n"
    "  }\n"
    "  function write(span, from, series) {\n"
    "    location.hash = 'span=' + span + (from === null ? '' : '&from=' + from)\n"
    "      + (series === 'none' ? '' : '&ctx=' + series);\n"
    "  }\n"
    "  function draw(state) {\n"
    "    current = state;\n"
    "    var target = table[state.span + '|' + (state.from === null ? '' : state.from)] || null;\n"
    "    if (target !== shown) {\n"
    "      if (shown !== null) { shown.hidden = true; }\n"
    "      if (target !== null) { target.hidden = false; }\n"
    "      shown = target;\n"
    "    }\n"
    "    buttons.forEach(function (b) {\n"
    "      b.setAttribute('aria-pressed', b.getAttribute('data-span') === state.span ? 'true' : 'false');\n"
    "    });\n"
    "    var here = [];\n"
    "    var layers = [];\n"
    "    if (shown !== null) {\n"
    "      Array.prototype.slice.call(shown.querySelectorAll('div.ctx')).forEach(function (d) {\n"
    "        here.push(d.getAttribute('data-series'));\n"
    "      });\n"
    "      layers = Array.prototype.slice.call(shown.querySelectorAll('[data-series]'));\n"
    "    }\n"
    "    var effective = here.indexOf(state.ctx) >= 0 ? state.ctx : 'none';\n"
    "    layers.forEach(function (e) { e.hidden = e.getAttribute('data-series') !== effective; });\n"
    "    picks.forEach(function (b) {\n"
    "      var key = b.getAttribute('data-ctx');\n"
    "      b.disabled = key !== 'none' && here.indexOf(key) < 0;\n"
    "      b.setAttribute('aria-pressed', key === effective ? 'true' : 'false');\n"
    "    });\n"
    "    if (note) { note.hidden = !(state.ctx !== 'none' && effective === 'none'); }\n"
    "    groups.forEach(function (g) {\n"
    "      var inView = g.span === state.span;\n"
    "      g.group.hidden = !inView;\n"
    "      if (!inView) { return; }\n"
    "      var p = state.from === null ? g.starts.length - 1 : g.starts.indexOf(state.from);\n"
    "      if (String(g.range.value) !== String(p)) { g.range.value = String(p); }\n"
    "      g.read.textContent = g.labels[p];\n"
    "      g.range.setAttribute('aria-valuetext', g.labels[p]);\n"
    "      g.latest.disabled = p === g.starts.length - 1;\n"
    "      g.note.hidden = p === g.starts.length - 1;\n"
    "    });\n"
    "  }\n"
    "  function position(g) {\n"
    "    var p = Math.round(Number(g.range.value));\n"
    "    if (isNaN(p)) { p = g.starts.length - 1; }\n"
    "    return Math.max(0, Math.min(g.starts.length - 1, p));\n"
    "  }\n"
    "  buttons.forEach(function (b) {\n"
    "    b.addEventListener('click', function () { write(b.getAttribute('data-span'), null, parse().ctx); });\n"
    "  });\n"
    "  picks.forEach(function (b) {\n"
    "    b.addEventListener('click', function () {\n"
    "      var state = parse();\n"
    "      write(state.span, state.from, b.getAttribute('data-ctx'));\n"
    "    });\n"
    "  });\n"
    "  groups.forEach(function (g) {\n"
    "    g.latest.addEventListener('click', function () { write(g.span, null, parse().ctx); });\n"
    "    g.range.addEventListener('input', function () {\n"
    "      draw({ span: g.span, from: startAt(g, position(g)), ctx: current.ctx });\n"
    "    });\n"
    "    g.range.addEventListener('change', function () {\n"
    "      write(g.span, startAt(g, position(g)), parse().ctx);\n"
    "    });\n"
    "  });\n"
    "  window.addEventListener('hashchange', function () { draw(parse()); });\n"
    "  draw(parse());\n"
)

# The hover of a window wrapper (data-from): the fetched points that start at that period, as many as it shows.
_SCRIPT_SHIFT_HOVER = (
    "      var from = w.getAttribute('data-from');\n"
    "      if (from) {\n"
    "        var at = -1;\n"
    "        pts.forEach(function (p, k) { if (p.ref_period === from) { at = k; } });\n"
    "        span = at < 0 ? [] : pts.slice(at, at + n);\n"
    "      }\n"
)


def _script(nonce: str, context: bool = False, shift: bool = False) -> str:
    """Span toggle (kept in ``location.hash``), hover read-out and reload: same-origin fetch, ``textContent`` only.

    With ``context`` the state is the pair span and overlay series (``#span=5y&ctx=sp500``) and the overlay
    buttons are wired; without it the text is the span-only script. With ``shift`` the state is the triple span,
    start month and series (``#span=1y&from=2024-04&ctx=sp500``, in that order only) and the control group of
    each shiftable span is wired: an input event on its range only previews (it hides the window in view and
    shows the pre-rendered window of the new position, and sets the read-out), the change event at the end of a
    drag or a key press writes the hash, and the Latest button writes the span without a start. A start is
    accepted only for a span with a group and only when it is one of that group's own starts, read from the
    group's ``data-windows`` labels; the script holds no span key and no series key. The hover of a window
    wrapper reads the months from its start. This one variant serves pages with and without context series, so
    ``shift`` makes ``context`` irrelevant. Without ``shift`` the text is the same as it was before the windows
    existed.
    """
    left, right, width = svg.LEFT, svg.WIDTH - svg.RIGHT, svg.WIDTH
    stateful = _SCRIPT_SHIFT if shift else (_SCRIPT_SPAN_AND_CTX if context else _SCRIPT_SPAN_ONLY)
    body = (
        _SCRIPT_HEAD
        + stateful
        + f"  window.setTimeout(function () {{ location.reload(); }}, {RELOAD_MS});\n"
        "  fetch('/v1/history').then(function (r) { return r.json(); }).then(function (d) {\n"
        "    var pts = d.points || [];\n"
        "    pts.forEach(function (p) {\n"
        "      var li = document.createElement('li');\n"
        "      li.textContent = line(p);\n"
        "      list.appendChild(li);\n"
        "    });\n"
        "    wraps.forEach(function (w) {\n"
        "      var chart = w.querySelector('svg');\n"
        "      var n = Number(w.getAttribute('data-months'));\n"
        "      var span = n > 0 ? pts.slice(-n) : pts;\n"
        + (_SCRIPT_SHIFT_HOVER if shift else "")
        +
        "      if (!chart || span.length < 2) { return; }\n"
        "      chart.addEventListener('mousemove', function (e) {\n"
        "        var box = chart.getBoundingClientRect();\n"
        f"        var x = (e.clientX - box.left) / box.width * {width};\n"
        f"        var i = Math.round((x - {left}) / ({right} - {left}) * (span.length - 1));\n"
        "        i = Math.max(0, Math.min(span.length - 1, i));\n"
        "        hover.textContent = line(span[i]);\n"
        "      });\n"
        "    });\n"
        "  }).catch(function () { hover.textContent = 'read-out not available'; });\n"
        "})();\n"
    )
    return f'<script nonce="{_e(nonce)}">\n{body}</script>'


def _latest_section(points: Sequence[Any]) -> str:
    if not points:
        return f'<p class="muted">{_e(svg.EMPTY_TEXT)}</p>'
    last = points[-1]
    origin = "back-test" if last.backtest else "live"
    return (
        f"<p><strong>{_e(last.display)}</strong> &middot; {_e(last.ref_period)} &middot; "
        f"{_e(last.band)} &middot; {_e(last.kind)} print &middot; {_e(origin)}</p>"
    )


def _shift_labels(shift: ShiftWindows) -> list[str]:
    """``YYYY-MM to YYYY-MM`` for every window in ascending order, the latest window last."""
    labels = [f"{_e(w.first)} to {_e(w.last)}" for w in shift.windows]
    labels.append(f"{_e(shift.latest_first)} to {_e(shift.latest_last)}")
    return labels


def _shift_group(shift: ShiftWindows) -> list[str]:
    """The control group of one span (hidden until the script shows it): the latest window is the last position."""
    spec = shift.spec
    labels = _shift_labels(shift)
    last = len(shift.windows)
    key = _e(spec.key)
    return [
        f'<div class="shift" id="shift-{key}" role="group" aria-label="Shift the {_e(spec.name)} window" '
        f'data-span="{key}" data-windows="{",".join(labels)}" hidden>',
        f'<label for="shift-{key}-range" class="muted">{_e(spec.caption)}</label>',
        f'<span class="shift-read" aria-hidden="true">{labels[-1]}</span>',
        f'<button type="button" class="shift-latest">{_e(spec.latest)}</button>',
        f'<input type="range" id="shift-{key}-range" min="0" max="{last}" step="1" value="{last}" '
        'autocomplete="off">',
        f'<p class="shift-note muted" aria-live="polite" hidden>{_e(spec.note)}</p>',
        "</div>",
    ]


def _windows_container(shifts: Sequence[ShiftWindows]) -> list[str]:
    """One hidden wrapper per window, inside one container that comes before the first span wrapper."""
    lines = ['<div id="windows">']
    for shift in shifts:
        key = _e(shift.spec.key)
        for window in shift.windows:
            first = _e(window.first)
            lines.append(
                f'<div class="span win" id="win-{key}-{first}" data-span="{key}" data-from="{first}" '
                f'data-months="{shift.spec.months}" hidden>'
            )
            lines.append(window.chart)
            if window.overlay:
                lines.append(window.overlay)
            for record in window.layers:
                lines.append(record.layer)
                lines.append(record.legend)
            lines.append("</div>")
    lines.append("</div>")
    return lines


def _chart_section(
    history: Any,
    edges: Sequence[float] | None,
    names: Sequence[str] | None,
    standing_line: str,
    context: Sequence[Any] | None = None,
) -> tuple[str, tuple[str, ...], bool]:
    """The chart block, the keys of the context series it offers and whether it offers the shift.

    With nothing to offer (no context series, no shiftable window) the block is the same bytes as before.
    """
    if history is None or edges is None or names is None:
        return f'<p class="muted">Chart {NOT_AVAILABLE}.</p>', (), False
    points = [
        svg.ChartPoint(
            ref_period=p.ref_period, score=p.score, origin=p.origin, kind=p.kind, print_id=p.print_id
        )
        for p in history.points
    ]
    try:
        full = svg.render_svg(points, edges=edges, names=names, standing_line=standing_line)
    except ValueError:
        return f'<p class="muted">Chart {NOT_AVAILABLE}.</p>', (), False
    all_periods = [p.ref_period for p in points]
    offered: list[tuple[str, str, int, str, str, list[ContextLayer]]] = [
        ("max", "Max", 0, full.rstrip("\n"), overlay_svg(all_periods), context_layers(all_periods, context))
    ]
    for key, label, months in SPANS:
        if months == 0 or len(points) <= months:
            continue
        try:
            span_chart = svg.render_svg(points[-months:], edges=edges, names=names, standing_line=standing_line)
        except ValueError:
            continue
        shown = [p.ref_period for p in points[-months:]]
        offered.append((key, label, months, span_chart.rstrip("\n"), overlay_svg(shown), context_layers(shown, context)))
    available: list[str] = []
    for *_head, layers in offered:
        for record in layers:
            if record.key not in available:
                available.append(record.key)
    lines = ['<div id="spans" role="group" aria-label="Time span">']
    for key, label, _months, _chart, _overlay, _layers in offered:
        pressed = "true" if key == "max" else "false"
        lines.append(f'<button type="button" data-span="{_e(key)}" aria-pressed="{pressed}">{_e(label)}</button>')
    lines.append("</div>")
    offered_keys = {o[0] for o in offered}
    shifts = [
        found
        for spec in SHIFT_SPANS
        if spec.key in offered_keys
        for found in [shift_windows(points, edges, names, standing_line, context, spec.key)]
        if found is not None
    ]
    for shift in shifts:
        lines.extend(_shift_group(shift))
    if available:
        lines.append('<div id="overlays" role="group" aria-label="Index overlay">')
        lines.append('<span class="muted">Overlay:</span>')
        lines.append('<button type="button" data-ctx="none" aria-pressed="true">None</button>')
        for key in available:
            lines.append(
                f'<button type="button" data-ctx="{key}" aria-pressed="false">{_e(CONTEXT_TEXT[key].name)}</button>'
            )
        lines.append("</div>")
        lines.append(f'<p id="ctx-note" class="muted" hidden>{_e(CONTEXT_NOTE)}</p>')
    if shifts:
        lines.extend(_windows_container(shifts))
    for key, _label, months, chart, overlay, layers in offered:
        hidden = "" if key == "max" else " hidden"
        lines.append(
            f'<div class="span" id="span-{_e(key)}" data-span="{_e(key)}" data-months="{_e(months)}"{hidden}>'
        )
        lines.append(chart)
        if overlay:
            lines.append(overlay)
        for record in layers:
            lines.append(record.layer)
            lines.append(record.legend)
        lines.append("</div>")
    return "\n".join(lines), tuple(available), bool(shifts)


def _freshness_section(status: Any) -> str:
    if status is None:
        return f'<p class="muted">Freshness {NOT_AVAILABLE}.</p>'
    rows = []
    for s in status.series:
        age = NOT_AVAILABLE if s.age_days is None else str(s.age_days)
        rows.append(
            "<tr>"
            f"<td>{_e(s.series_id)}</td>"
            f"<td>{_e(s.last_obs_date if s.last_obs_date is not None else NOT_AVAILABLE)}</td>"
            f'<td class="num">{_e(age)}</td>'
            f"<td>{_e(s.primary_connector)}</td>"
            f"<td>{_e(s.last_fetch_status)}</td>"
            "</tr>"
        )
    run = status.last_run
    if run is None:
        last_run = "No run recorded yet."
    else:
        finished = run.finished_at if run.finished_at is not None else "not finished"
        outcome = run.status if run.status is not None else "running"
        last_run = (
            f"Last run {run.run_id} ({run.trigger}): started {run.started_at}, finished {finished}, {outcome}."
        )
    table = (
        "<table>\n<thead><tr><th>Series</th><th>Last observation</th><th>Age (days)</th>"
        "<th>Connector</th><th>Last fetch</th></tr></thead>\n<tbody>\n"
        + "\n".join(rows)
        + "\n</tbody>\n</table>"
    )
    return f"{table}\n<p class=\"muted\">{_e(last_run)} Status as of {_e(status.now)}.</p>"


def page_html(
    *,
    history: Any,
    status: Any,
    edges: Sequence[float] | None,
    names: Sequence[str] | None,
    standing_line: str,
    nonce: str,
    context: Sequence[Any] | None = None,
) -> str:
    """The chart page. ``history`` and ``status`` are the operation results, or ``None`` when one failed.

    ``context`` is an optional sequence of month-end series (``.key`` and ``.points`` with ``.ref_period``
    and ``.value``); with nothing usable in it the page is the same bytes as without it.
    """
    points = [] if history is None else list(history.points)
    latest = _latest_section(points) if history is not None else f'<p class="muted">Latest value {NOT_AVAILABLE}.</p>'
    chart_block, offered, shifted = _chart_section(history, edges, names, standing_line, context)
    style = (STYLE + CONTEXT_STYLE if offered else STYLE) + (SHIFT_STYLE if shifted else "")
    parts = [
        "<!DOCTYPE html>",
        '<html lang="en">',
        "<head>",
        '<meta charset="utf-8">',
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
        _script(nonce, context=bool(offered), shift=shifted),
        "</body>",
        "</html>",
    ]
    return "\n".join(parts) + "\n"


__all__ = ["SVG_CSP", "page_csp", "page_html"]
