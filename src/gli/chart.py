"""The one embedded HTML chart page (RA-3, D-06, D12): server-rendered, self-contained, escaped.

``page_html`` turns the results of the ``history``, ``status``, ``methodology`` and ``latest`` operations into
one HTML5 document: the header with the service-health line, the latest official print (the hero card), the early
readings newer than it, the inline SVG charts of the official history, the pillar cards of the hero print, the
freshness table, the last run and the footer with the standing line. The page draws one chart per offered span (Max, 10y, 5y, 1y;
a span only when the history holds more months than the span) with the same ``svg.render_svg`` the
stored charts use; ``svg.py`` is not changed by the page, so every stored chart still re-renders
identically. Each span chart carries a page-level marker overlay (a second inline svg drawn over the
chart, pointer events off) with month and year markers chosen by the number of months shown; the chart
svg itself is still ``svg.render_svg`` output, unchanged. A few lines of same-origin vanilla JavaScript call ``/v1/history`` for a hover read-out and
write text with ``textContent`` only.

For the one-year and five-year spans the page also carries hidden shifted windows (a view of stored history) and
one control group per span (the five-year span moves in yearly steps): an Earlier and a Later button, a start-month
read-out, a Latest button, an input of type range and a fixed note. The
range has one position per window plus the latest one; dragging only previews (it toggles which pre-rendered
window is hidden), and the position is written to ``location.hash`` when the drag is released; Earlier and Later
write the neighbouring position at once. Every window is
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
.hist{display:flex;flex-wrap:wrap;align-items:center;column-gap:16px}
.hist>*,#windows .span{flex:0 0 100%;margin:20px 0 0}
.hist>h2{flex:1 1 auto;margin-top:0}
.hist>#spans{flex:0 0 auto;margin:0 0 0 auto}
#windows{display:contents}
#hover{order:2;margin-top:4px;font-size:13px}
#spans{display:flex;gap:2px;padding:3px;border-radius:10px;background:#ECEEF6}
#spans button{padding:8px 14px;min-height:36px;border:0;border-radius:8px;background:none;color:#4A5170;font:inherit;font-size:14px}
#spans button[aria-pressed="true"]{background:#fff;color:#14182B;font-weight:600;box-shadow:0 1px 2px rgba(20,24,43,.12)}
button:enabled{cursor:pointer}
button:disabled{opacity:.45}
div.span{position:relative}
div.span svg{display:block;width:100%}
svg.marks{position:absolute;left:0;top:0;pointer-events:none}
.band:nth-of-type(1){fill:#FDE8E6}
.band:nth-of-type(2){fill:#FFF5E3}
.band:nth-of-type(3){fill:#F3F4F9}
.band:nth-of-type(4){fill:#EEF8F2}
.band:nth-of-type(5){fill:#DDF3EC}
.band-name{fill:#59607F;fill-opacity:1}
.live,.backtest{stroke:#3B4BDB;stroke-width:3}
.end{fill:#3B4BDB}
@media (pointer:coarse),(hover:none){#spans button{min-width:44px;min-height:44px}}
"""
    + "".join(f".w{step}{{width:{2 * step}%}}\n" for step in range(1, BAR_STEPS + 1))
)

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
#overlays{display:flex;flex-wrap:wrap;align-items:center;gap:8px}
#overlays .muted,#ctx-note{margin-right:4px;font-size:13px}
#overlays button{display:inline-flex;align-items:center;gap:8px;padding:8px 14px;min-height:36px;border:1px solid #DDE1EE;border-radius:999px;background:#fff;color:#2B3150;font:inherit;font-size:13px}
#overlays button[aria-pressed="true"]{border-color:#14182B;background:#14182B;color:#fff}
#overlays button[aria-pressed="true"]:not([data-ctx=none])::before{content:"";width:9px;height:9px;border-radius:50%;background:#B45309}
div.ctx{position:absolute;left:0;top:0;width:100%;pointer-events:none}
.ctx-line{stroke:#B45309;stroke-dasharray:6 4}
.ctx-point{fill:#B45309}
.ctx-axis,.ctx-tick{stroke:#8A5300}
.ctx-label{fill:#8A5300}
.ctx-legend{margin:12px 0 0;font-size:13px;line-height:1.5;color:#3A4160}
.ctx-swatch{color:#B45309}
@media (pointer:coarse),(hover:none){#overlays button{min-width:44px;min-height:44px}}
"""

SHIFT_STYLE = """\
.shift{order:2}
.shift button{display:inline-flex;align-items:center;gap:8px;padding:8px 14px;min-height:36px;border:1px solid #DDE1EE;border-radius:999px;background:#fff;color:#2B3150;font:inherit;font-size:13px}
.shift-bar{display:flex;flex-wrap:wrap;align-items:center;gap:16px;padding:14px 16px;border-radius:14px;background:#F6F7FB}
.shift-earlier{margin-right:-8px}
.shift-slide{flex:1 1 280px;min-width:0;display:flex;flex-direction:column;gap:6px}
.shift-slide label{font-size:13px}
.shift input{width:100%;margin:0;accent-color:#3B4BDB}
.shift-read{font-size:15px;font-weight:600;white-space:nowrap}
.shift-note{margin:8px 0 0;font-size:13px;line-height:1.5}
.shift-note[hidden]{display:block;visibility:hidden}
@media (pointer:coarse),(hover:none){.shift button{min-width:44px;min-height:44px}.shift input{min-height:44px}}
"""

LAZY_STYLE = """\
#window-status{order:1;margin-top:8px;min-height:1.25rem;font-size:13px;line-height:1.25rem}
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
    svg: str = ""
    sentence: str = ""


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
        records.append(ContextLayer(key, layer, legend, first, last, len(drawn), "\n".join(out), sentence))
    return records


class ShiftWindow(NamedTuple):
    """One offered earlier window: its first and last month and its offset among the points."""

    first: str
    last: str
    offset: int


class ShiftWindows(NamedTuple):
    """The earlier windows of one span in ascending start order, and the first and last month of its latest window."""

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


def shift_windows(points: Sequence[svg.ChartPoint], key: str = SHIFT_SPANS[0].key) -> ShiftWindows | None:
    """The offered earlier windows of the span ``key`` over ``points``, or ``None`` when no shift can be offered.

    A window is ``months`` consecutive valid months. The offered starts are the offsets 0, ``step``, 2 * ``step``
    and so on below the offset of the latest window, counted from the first point. The shift is offered only when
    there are more points than a window, the latest window is valid and at least one earlier window is valid; an
    invalid window is left out. Nothing is drawn here: ``window_for`` draws one window on request.
    """
    specs = {spec.key: spec for spec in SHIFT_SPANS}
    if key not in specs:
        raise ValueError(f"not a shiftable span: {key!r}")
    spec = specs[key]
    count = len(points)
    periods = [p.ref_period for p in points]
    if count <= spec.months or not _consecutive(periods[-spec.months :]):
        return None
    windows = [
        ShiftWindow(periods[offset], periods[offset + spec.months - 1], offset)
        for offset in range(0, count - spec.months, spec.step)
        if _consecutive(periods[offset : offset + spec.months])
    ]
    if not windows:
        return None
    return ShiftWindows(spec, windows, periods[-spec.months], periods[-1])


WINDOW_PATH = "/v1/chart/window"
WINDOW_FORMAT = "1"
SERIES_KEY = re.compile(r"[a-z0-9]{1,24}")
SPAN_KEY = re.compile(r"[a-z0-9]{1,8}")
START_KEY = re.compile(r"[0-9]{4}-[0-9]{2}")


class Window(NamedTuple):
    """One window of one span as the route serves it: the chart, its markers and the layer asked for."""

    span: str
    start: str | None
    months: int
    chart: str
    marks: str
    available: tuple[str, ...]
    layer: ContextLayer | None


def window_for(
    points: Sequence[svg.ChartPoint],
    edges: Sequence[float],
    names: Sequence[str],
    standing_line: str,
    context: Sequence[Any] | None,
    span: str,
    start: str | None = None,
    series: str | None = None,
) -> Window | None:
    """The window ``span`` (an earlier window when ``start`` is given) with the layer of ``series``, or ``None``.

    ``None`` means the page does not offer it: an unknown span, a span with more months than there are points, a
    start that is not one of the offered earlier starts of a shiftable span, a series key that is not in
    ``CONTEXT_TEXT`` or a chart that cannot be drawn. A known series with nothing usable in this window gives a
    window without a layer (its key is then missing from ``available``). The chart is the same
    ``svg.render_svg`` call as every span chart and the markers and the layer are ``overlay_svg`` and
    ``context_layers`` over the window's own months, so the geometry equals the page's by construction.
    """
    months = {key: n for key, _label, n in SPANS}.get(span)
    if months is None or (series is not None and series not in CONTEXT_TEXT):
        return None
    if months == 0:
        if start is not None:
            return None
        shown_points = list(points)
    else:
        if len(points) <= months:
            return None
        if start is None:
            shown_points = list(points[-months:])
        else:
            plan = shift_windows(points, span) if span in {s.key for s in SHIFT_SPANS} else None
            offsets = {w.first: w.offset for w in plan.windows} if plan is not None else {}
            if start not in offsets:
                return None
            shown_points = list(points[offsets[start] : offsets[start] + months])
    try:
        drawn = svg.render_svg(shown_points, edges=edges, names=names, standing_line=standing_line)
    except ValueError:
        return None
    shown = [p.ref_period for p in shown_points]
    records = context_layers(shown, context)
    chosen = next((r for r in records if r.key == series), None) if series is not None else None
    return Window(span, start, months, drawn.rstrip("\n"), overlay_svg(shown), tuple(r.key for r in records), chosen)


def window_xml(window: Window) -> str:
    """The body of the window route: one svg document that holds the chart, the markers and the layer asked for.

    The chart, the markers and the layer are inserted as the renderer wrote them; the legend sentence is the
    text of a ``desc`` element (the page writes it with ``textContent``). The root carries the span, the start,
    the month count, the keys of the series with a usable layer here and the key of the layer present.
    """
    head = (
        f'<svg xmlns="http://www.w3.org/2000/svg" class="gli-window" data-span="{_e(window.span)}"'
        + (f' data-from="{_e(window.start)}"' if window.start is not None else "")
        + f' data-months="{window.months}" data-available="{_e(",".join(window.available))}"'
        + (f' data-ctx="{_e(window.layer.key)}"' if window.layer is not None else "")
        + ">"
    )
    out = [head, window.chart]
    if window.marks:
        out.append(window.marks)
    if window.layer is not None:
        key = _e(window.layer.key)
        out.append(f'<g class="ctx" data-series="{key}">')
        out.append(window.layer.svg)
        out.append("</g>")
        out.append(f'<desc class="ctx-legend" data-series="{key}">{_e(window.layer.sentence)}</desc>')
    out.append("</svg>")
    return "\n".join(out) + "\n"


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


# The lazy page (a page that offers more than Max): the Max chart is in the markup and every other window, and every
# layer, is fetched from WINDOW_PATH when it is wanted. The state is the triple (span, start, series) in location.hash,
# written as #span=<key>[&from=<YYYY-MM>][&ctx=<series>] in that order only; a part that is not on the page's own
# whitelist (the span buttons, the data-windows labels of the control groups, the overlay buttons) sends the whole state
# back to Max and None without rewriting the hash. A drag previews: the read-out follows at once and the chart of the
# position is shown as soon as it is in the cache, otherwise the previous chart stays. The status line is always in
# the page (its height is reserved by LAZY_STYLE) and only its text changes: the loading note appears after DELAY
# milliseconds of waiting and stays at least HOLD milliseconds once it is up, a failure is shown at once. When no
# wanted request is in flight and the window in view is in hand, the windows around it are fetched nearest first,
# at most AHEAD at a time and at most RADIUS positions each side, and at most LIMIT windows are kept. What comes back
# is parsed as svg, checked tag by tag and attribute by attribute against a fixed list, and only then imported node
# by node; text from the reply is written with textContent only.
_SCRIPT_LAZY = (
    "  var picks = Array.prototype.slice.call(document.querySelectorAll('#overlays button'));\n"
    "  var note = document.getElementById('ctx-note');\n"
    "  var status = document.getElementById('window-status');\n"
    "  var holder = document.getElementById('windows');\n"
    "  var groups = Array.prototype.slice.call(document.querySelectorAll('div.shift')).map(function (g) {\n"
    "    var labels = g.getAttribute('data-windows').split(',');\n"
    "    return {\n"
    "      span: g.getAttribute('data-span'),\n"
    "      group: g,\n"
    "      labels: labels,\n"
    "      starts: labels.map(function (l) { return l.slice(0, 7); }),\n"
    "      range: g.querySelector('input'),\n"
    "      read: g.querySelector('.shift-read'),\n"
    "      earlier: g.querySelector('.shift-earlier'),\n"
    "      later: g.querySelector('.shift-later'),\n"
    "      latest: g.querySelector('.shift-latest'),\n"
    "      note: g.querySelector('.shift-note')\n"
    "    };\n"
    "  });\n"
    "  var LIMIT = 48;\n"
    "  var RADIUS = 16;\n"
    "  var AHEAD = 2;\n"
    "  var DELAY = 300;\n"
    "  var HOLD = 500;\n"
    "  var LOADING = 'Loading the chart.';\n"
    "  var FAILED = 'The chart could not be loaded. The chart shown is the previous one.';\n"
    "  var TAGS = ['svg', 'g', 'desc', 'title', 'rect', 'line', 'polyline', 'circle', 'text'];\n"
    "  var ATTRS = ['xmlns', 'viewBox', 'width', 'height', 'role', 'font-family', 'font-size', 'class', 'x', 'y', 'x1', 'y1',\n"
    "    'x2', 'y2', 'cx', 'cy', 'r', 'points', 'fill', 'fill-opacity', 'stroke', 'stroke-width', 'stroke-opacity',\n"
    "    'stroke-dasharray', 'text-anchor', 'aria-hidden', 'pointer-events', 'data-month', 'data-series', 'data-span',\n"
    "    'data-from', 'data-months', 'data-available', 'data-ctx'];\n"
    "  var cache = {};\n"
    "  var order = [];\n"
    "  var pending = {};\n"
    "  var failed = {};\n"
    "  var pts = null;\n"
    "  var busy = false;\n"
    "  var queued = null;\n"
    "  var ahead = 0;\n"
    "  var lit = false;\n"
    "  var holding = false;\n"
    "  var waitTimer = null;\n"
    "  wraps.forEach(function (w) { cache[w.getAttribute('data-span') + '|'] = w; });\n"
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
    "    if (parts.length > 3 || !has(buttons, 'data-span', parts[0])) { return state; }\n"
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
    "  function keyOf(state) {\n"
    "    return state.span + '|' + (state.from === null ? '' : state.from);\n"
    "  }\n"
    "  function wantOf(state) {\n"
    "    return keyOf(state) + '|' + state.ctx;\n"
    "  }\n"
    "  function boxes(wrap) {\n"
    "    return Array.prototype.slice.call(wrap.querySelectorAll('div.ctx'));\n"
    "  }\n"
    "  function needed(state) {\n"
    "    var wrap = cache[keyOf(state)] || null;\n"
    "    if (wrap === null) { return wantOf(state); }\n"
    "    if (state.ctx === 'none') { return null; }\n"
    "    var open = boxes(wrap).filter(function (d) {\n"
    "      return d.getAttribute('data-series') === state.ctx && d.getAttribute('data-loaded') !== 'yes';\n"
    "    });\n"
    "    return open.length > 0 ? wantOf(state) : null;\n"
    "  }\n"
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
    "    var key = keyOf(state);\n"
    "    var target = cache[key] || null;\n"
    "    if (target !== null && target !== shown) {\n"
    "      if (shown !== null) { shown.hidden = true; }\n"
    "      target.hidden = false;\n"
    "      shown = target;\n"
    "      var at = order.indexOf(key);\n"
    "      if (at >= 0) { order.splice(at, 1); order.push(key); }\n"
    "    }\n"
    "    buttons.forEach(function (b) {\n"
    "      b.setAttribute('aria-pressed', b.getAttribute('data-span') === state.span ? 'true' : 'false');\n"
    "    });\n"
    "    if (target !== null) {\n"
    "      var here = boxes(target).map(function (d) { return d.getAttribute('data-series'); });\n"
    "      var effective = here.indexOf(state.ctx) >= 0 ? state.ctx : 'none';\n"
    "      Array.prototype.slice.call(target.querySelectorAll('[data-series]')).forEach(function (e) {\n"
    "        e.hidden = e.getAttribute('data-series') !== effective;\n"
    "      });\n"
    "      picks.forEach(function (b) {\n"
    "        var series = b.getAttribute('data-ctx');\n"
    "        b.disabled = series !== 'none' && here.indexOf(series) < 0;\n"
    "        b.setAttribute('aria-pressed', series === effective ? 'true' : 'false');\n"
    "      });\n"
    "      if (note) { note.hidden = !(state.ctx !== 'none' && effective === 'none'); }\n"
    "    }\n"
    "    var want = needed(state);\n"
    "    inform(want);\n"
    "    groups.forEach(function (g) {\n"
    "      var inView = g.span === state.span;\n"
    "      g.group.hidden = !inView;\n"
    "      if (!inView) { return; }\n"
    "      var p = state.from === null ? g.starts.length - 1 : g.starts.indexOf(state.from);\n"
    "      if (String(g.range.value) !== String(p)) { g.range.value = String(p); }\n"
    "      g.read.textContent = g.labels[p];\n"
    "      g.range.setAttribute('aria-valuetext', g.labels[p]);\n"
    "      g.earlier.disabled = p === 0;\n"
    "      g.later.disabled = p === g.starts.length - 1;\n"
    "      g.latest.disabled = p === g.starts.length - 1;\n"
    "      g.note.hidden = p === g.starts.length - 1;\n"
    "    });\n"
    "  }\n"
    "  function clean(node) {\n"
    "    if (node.nodeType === 3) { return true; }\n"
    "    if (node.nodeType !== 1 || TAGS.indexOf(node.localName) < 0) { return false; }\n"
    "    for (var i = 0; i < node.attributes.length; i += 1) {\n"
    "      if (ATTRS.indexOf(node.attributes[i].name) < 0) { return false; }\n"
    "    }\n"
    "    return Array.prototype.slice.call(node.childNodes).every(clean);\n"
    "  }\n"
    "  function parts(root) {\n"
    "    return Array.prototype.slice.call(root.childNodes).filter(function (n) { return n.nodeType === 1; });\n"
    "  }\n"
    "  function hook(w) {\n"
    "    var chart = w.querySelector('svg');\n"
    "    if (!chart) { return; }\n"
    "    chart.addEventListener('mousemove', function (e) {\n"
    "      if (pts === null) { return; }\n"
    "      var n = Number(w.getAttribute('data-months'));\n"
    "      var span = n > 0 ? pts.slice(-n) : pts;\n"
    "      var from = w.getAttribute('data-from');\n"
    "      if (from) {\n"
    "        var at = -1;\n"
    "        pts.forEach(function (p, k) { if (p.ref_period === from) { at = k; } });\n"
    "        span = at < 0 ? [] : pts.slice(at, at + n);\n"
    "      }\n"
    "      if (span.length < 2) { return; }\n"
    "      var box = chart.getBoundingClientRect();\n"
    "      var x = (e.clientX - box.left) / box.width * 720;\n"
    "      var i = Math.round((x - 48) / (696 - 48) * (span.length - 1));\n"
    "      i = Math.max(0, Math.min(span.length - 1, i));\n"
    "      hover.textContent = line(span[i]);\n"
    "    });\n"
    "  }\n"
    "  function absorb(state, root) {\n"
    "    if (root.getAttribute('data-span') !== state.span) { return false; }\n"
    "    if ((root.getAttribute('data-from') || '') !== (state.from === null ? '' : state.from)) { return false; }\n"
    "    var key = keyOf(state);\n"
    "    var wrap = cache[key] || null;\n"
    "    var items = parts(root);\n"
    "    if (wrap === null) {\n"
    "      var months = root.getAttribute('data-months');\n"
    "      if (!/^[0-9]{1,3}$/.test(months)) { return false; }\n"
    "      wrap = document.createElement('div');\n"
    "      wrap.setAttribute('class', 'span win');\n"
    "      wrap.setAttribute('data-span', state.span);\n"
    "      wrap.setAttribute('data-months', months);\n"
    "      if (state.from !== null) { wrap.setAttribute('data-from', state.from); }\n"
    "      wrap.hidden = true;\n"
    "      items.forEach(function (k) {\n"
    "        if (k.localName === 'svg') { wrap.appendChild(document.importNode(k, true)); }\n"
    "      });\n"
    "      holder.appendChild(wrap);\n"
    "      hook(wrap);\n"
    "      cache[key] = wrap;\n"
    "      order.push(key);\n"
    "    }\n"
    "    var have = {};\n"
    "    boxes(wrap).forEach(function (d) { have[d.getAttribute('data-series')] = d; });\n"
    "    (root.getAttribute('data-available') || '').split(',').forEach(function (s) {\n"
    "      if (s === '' || have[s] || !has(picks, 'data-ctx', s)) { return; }\n"
    "      var box = document.createElement('div');\n"
    "      box.setAttribute('class', 'ctx');\n"
    "      box.setAttribute('data-series', s);\n"
    "      box.hidden = true;\n"
    "      wrap.appendChild(box);\n"
    "      have[s] = box;\n"
    "    });\n"
    "    items.forEach(function (k) {\n"
    "      var s = k.getAttribute('data-series');\n"
    "      var box = s === null ? null : have[s];\n"
    "      if (box === null || box === undefined) { return; }\n"
    "      var legends = Array.prototype.slice.call(wrap.querySelectorAll('p.ctx-legend'));\n"
    "      if (k.localName === 'g' && box.getAttribute('data-loaded') !== 'yes') {\n"
    "        parts(k).forEach(function (layer) {\n"
    "          if (layer.localName === 'svg') { box.appendChild(document.importNode(layer, true)); }\n"
    "        });\n"
    "        box.setAttribute('data-loaded', 'yes');\n"
    "      }\n"
    "      if (k.localName === 'desc' && !has(legends, 'data-series', s)) {\n"
    "        var legend = document.createElement('p');\n"
    "        legend.setAttribute('class', 'ctx-legend');\n"
    "        legend.setAttribute('data-series', s);\n"
    "        legend.hidden = true;\n"
    "        var swatch = document.createElement('span');\n"
    "        swatch.setAttribute('class', 'ctx-swatch');\n"
    "        swatch.textContent = '\\u25a0';\n"
    "        var words = document.createElement('span');\n"
    "        words.textContent = ' ' + k.textContent;\n"
    "        legend.appendChild(swatch);\n"
    "        legend.appendChild(words);\n"
    "        wrap.appendChild(legend);\n"
    "      }\n"
    "    });\n"
    "    var i = 0;\n"
    "    while (order.length > LIMIT && i < order.length) {\n"
    "      if (cache[order[i]] === shown || order[i] === key) { i += 1; } else {\n"
    "        holder.removeChild(cache[order[i]]);\n"
    "        delete cache[order[i]];\n"
    "        order.splice(i, 1);\n"
    "      }\n"
    "    }\n"
    "    return true;\n"
    "  }\n"
    "  function release(wanted) {\n"
    "    if (wanted) { busy = false; } else { ahead -= 1; }\n"
    "    var next = queued;\n"
    "    if (!busy && next !== null) {\n"
    "      queued = null;\n"
    "      var want = needed(next);\n"
    "      if (want !== null && !pending[want] && keyOf(next) === keyOf(current) && next.ctx === current.ctx) {\n"
    "        fetchWindow(next, true);\n"
    "      }\n"
    "    }\n"
    "    pump();\n"
    "  }\n"
    "  function fetchWindow(state, wanted) {\n"
    "    var want = wantOf(state);\n"
    "    pending[want] = true;\n"
    "    if (wanted) { busy = true; } else { ahead += 1; }\n"
    "    var url = '/v1/chart/window?span=' + state.span + (state.from === null ? '' : '&from=' + state.from)\n"
    "      + (state.ctx === 'none' ? '' : '&ctx=' + state.ctx);\n"
    "    fetch(url).then(function (r) {\n"
    "      if (!r.ok) { throw new Error('status'); }\n"
    "      return r.text();\n"
    "    }).then(function (text) {\n"
    "      var root = new DOMParser().parseFromString(text, 'image/svg+xml').documentElement;\n"
    "      if (!root || root.localName !== 'svg' || !clean(root) || !absorb(state, root)) { throw new Error('bundle'); }\n"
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
    "  function go(state) {\n"
    "    current = state;\n"
    "    var want = needed(state);\n"
    "    if (want !== null && !pending[want]) {\n"
    "      delete failed[want];\n"
    "      if (busy) { queued = state; } else { fetchWindow(state, true); }\n"
    "    }\n"
    "    render();\n"
    "    pump();\n"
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
    "    g.earlier.addEventListener('click', function () {\n"
    "      write(g.span, startAt(g, Math.max(0, position(g) - 1)), parse().ctx);\n"
    "    });\n"
    "    g.later.addEventListener('click', function () { write(g.span, startAt(g, position(g) + 1), parse().ctx); });\n"
    "    g.latest.addEventListener('click', function () { write(g.span, null, parse().ctx); });\n"
    "    g.range.addEventListener('input', function () {\n"
    "      go({ span: g.span, from: startAt(g, position(g)), ctx: current.ctx });\n"
    "    });\n"
    "    g.range.addEventListener('change', function () {\n"
    "      write(g.span, startAt(g, position(g)), parse().ctx);\n"
    "    });\n"
    "  });\n"
    "  window.addEventListener('hashchange', function () { go(parse()); });\n"
    "  wraps.forEach(hook);\n"
    "  go(parse());\n"
)


def _script(nonce: str, context: bool = False, lazy: bool = False) -> str:
    """Span toggle (kept in ``location.hash``), hover read-out and reload: same-origin fetch, ``textContent`` only.

    Without ``lazy`` the page holds every chart it offers (the page of at most twelve months). With ``context``
    the state is the pair span and overlay series (``#span=5y&ctx=sp500``) and the overlay buttons are wired;
    without it the text is the span-only script. With ``lazy`` the state is the triple span, start month and series
    (``#span=1y&from=2024-04&ctx=sp500``, in that order only) and the window asked for is fetched from
    ``WINDOW_PATH`` (see ``_SCRIPT_LAZY``); that one variant serves pages with and without context series.
    """
    left, right, width = svg.LEFT, svg.WIDTH - svg.RIGHT, svg.WIDTH
    reload_line = f"  window.setTimeout(function () {{ location.reload(); }}, {RELOAD_MS});\n"
    if lazy:
        body = (
            _SCRIPT_HEAD
            + _SCRIPT_LAZY
            + reload_line
            + "  fetch('/v1/history').then(function (r) { return r.json(); }).then(function (d) {\n"
            "    pts = d.points || [];\n"
            "    pts.forEach(function (p) {\n"
            "      var li = document.createElement('li');\n"
            "      li.textContent = line(p);\n"
            "      list.appendChild(li);\n"
            "    });\n"
            "  }).catch(function () { hover.textContent = 'read-out not available'; });\n"
            "})();\n"
        )
        return f'<script nonce="{_e(nonce)}">\n{body}</script>'
    stateful = _SCRIPT_SPAN_AND_CTX if context else _SCRIPT_SPAN_ONLY
    body = (
        _SCRIPT_HEAD
        + stateful
        + reload_line
        + "  fetch('/v1/history').then(function (r) { return r.json(); }).then(function (d) {\n"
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
        '<span class="shift-bar">',
        '<button type="button" class="shift-earlier" aria-label="Earlier">&larr;</button>',
        '<button type="button" class="shift-later" aria-label="Later">&rarr;</button>',
        '<span class="shift-slide">',
        f'<label for="shift-{key}-range" class="muted">{_e(spec.caption)}</label>',
        f'<input type="range" id="shift-{key}-range" min="0" max="{last}" step="1" value="{last}" '
        'autocomplete="off">',
        "</span>",
        f'<span class="shift-read" aria-hidden="true">{labels[-1]}</span>',
        f'<button type="button" class="shift-latest">{_e(spec.latest)}</button>',
        "</span>",
        f'<p class="shift-note muted" aria-live="polite" hidden>{_e(spec.note)}</p>',
        "</div>",
    ]


STATUS_ID = "window-status"


class ChartBlock(NamedTuple):
    """The chart block, the keys of the context series it offers, whether it offers the shift and whether it is lazy."""

    html: str
    offered: tuple[str, ...]
    shifted: bool
    lazy: bool
    shift_html: str


def _chart_section(
    history: Any,
    edges: Sequence[float] | None,
    names: Sequence[str] | None,
    standing_line: str,
    context: Sequence[Any] | None = None,
) -> ChartBlock:
    """The chart block.

    With nothing but Max to offer (at most twelve months) the block is what it always was: every span chart and
    its layers inline. With more spans the page is lazy: the Max chart and its markers are inline and every other
    window, and every layer, is fetched from ``WINDOW_PATH`` when it is wanted.
    """
    if history is None or edges is None or names is None:
        return ChartBlock(f'<p class="muted">Chart {NOT_AVAILABLE}.</p>', (), False, False, "")
    points = [
        svg.ChartPoint(ref_period=p.ref_period, score=p.score, origin=p.origin, kind=p.kind, print_id=p.print_id)
        for p in history.points
    ]
    try:
        full = svg.render_svg(points, edges=edges, names=names, standing_line=standing_line)
    except ValueError:
        return ChartBlock(f'<p class="muted">Chart {NOT_AVAILABLE}.</p>', (), False, False, "")
    all_periods = [p.ref_period for p in points]
    spans = [(key, label, months) for key, label, months in SPANS if months == 0 or len(points) > months]
    lazy = len(spans) > 1
    layers_of: dict[str, list[ContextLayer]] = {}
    for key, _label, months in spans:
        shown = all_periods if months == 0 else all_periods[-months:]
        layers_of[key] = context_layers(shown, context)
    available: list[str] = []
    for records in layers_of.values():
        for record in records:
            if record.key not in available:
                available.append(record.key)
    lines = ['<div id="spans" role="group" aria-label="Time span">']
    for key, label, _months in spans:
        pressed = "true" if key == "max" else "false"
        lines.append(f'<button type="button" data-span="{_e(key)}" aria-pressed="{pressed}">{_e(label)}</button>')
    lines.append("</div>")
    offered_keys = {key for key, _label, _months in spans}
    shifts = [
        found
        for spec in SHIFT_SPANS
        if spec.key in offered_keys
        for found in [shift_windows(points, spec.key)]
        if found is not None
    ]
    shift_lines: list[str] = []
    for shift in shifts:
        shift_lines.extend(_shift_group(shift))
    if available:
        lines.append('<div id="overlays" role="group" aria-label="Compare with an index">')
        lines.append('<span class="muted">Compare with</span>')
        lines.append('<button type="button" data-ctx="none" aria-pressed="true">None</button>')
        for key in available:
            lines.append(
                f'<button type="button" data-ctx="{key}" aria-pressed="false">{_e(CONTEXT_TEXT[key].name)}</button>'
            )
        lines.append("</div>")
        lines.append(f'<p id="ctx-note" class="muted" hidden>{_e(CONTEXT_NOTE)}</p>')
    if lazy:
        lines.append(f'<p id="{STATUS_ID}" class="muted" role="status" aria-live="polite"></p>')
        lines.append('<div id="windows"></div>')
    lines.append('<div class="span" id="span-max" data-span="max" data-months="0">')
    lines.append(full.rstrip("\n"))
    overlay = overlay_svg(all_periods)
    if overlay:
        lines.append(overlay)
    for record in layers_of["max"]:
        if lazy:  # the layer itself is fetched when it is chosen; the empty box tells the script it exists
            lines.append(f'<div class="ctx" data-series="{record.key}" hidden></div>')
        else:
            lines.append(record.layer)
            lines.append(record.legend)
    lines.append("</div>")
    return ChartBlock("\n".join(lines), tuple(available), bool(shifts), lazy, "\n".join(shift_lines))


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
        '<div class="scroll">\n<table>\n<thead><tr><th>Series</th><th>Last observation</th><th>Age (days)</th>'
        "<th>Connector</th><th>Last fetch</th></tr></thead>\n<tbody>\n"
        + "\n".join(rows)
        + "\n</tbody>\n</table>\n</div>"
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
    latest: Any = None,
    clip: float | None = None,
    window_months: int | None = None,
) -> str:
    """The chart page. ``history`` and ``status`` are the operation results, or ``None`` when one failed.

    ``context`` is an optional sequence of month-end series (``.key`` and ``.points`` with ``.ref_period``
    and ``.value``); with nothing usable in it the page is the same bytes as without it. ``latest`` is the
    result of the ``latest`` operation (the early readings and the pillar cards come from it), ``clip`` and
    ``window_months`` are the methodology's clip and normalisation window (the full length of a pillar bar and
    the "ten year" of its text); a part whose input is ``None`` says it is not available.
    """
    last = None if history is None or not history.points else history.points[-1]
    chart_block, offered, shifted, lazy, shift_block = _chart_section(history, edges, names, standing_line, context)
    style = (STYLE + CONTEXT_STYLE if offered else STYLE) + (SHIFT_STYLE if shifted else "")
    style += LAZY_STYLE if lazy else ""
    parts = [
        "<!DOCTYPE html>",
        '<html lang="en">',
        "<head>",
        '<meta charset="utf-8">',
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
        '<section class="card hist">',
        "<h2>History</h2>",
        chart_block,
        '<p id="hover" class="muted" aria-live="polite">Hover the chart for a month.</p>',
        *([shift_block] if shift_block else []),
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
        "</body>",
        "</html>",
    ]
    return "\n".join(parts) + "\n"


__all__ = ["SVG_CSP", "page_csp", "page_html"]
