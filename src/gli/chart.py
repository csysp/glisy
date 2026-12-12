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

The page loads nothing external: no script source, no font, no image, no stylesheet link, no inline
event-handler attribute. Every string that came from the store or from a data source is passed through
``html.escape(..., quote=True)``: text from a source is data, never markup. The ``<style>`` and the one
``<script>`` carry a per-response nonce that the caller also places in the content security policy
(``page_csp``); the SVG asset route uses ``SVG_CSP``. This module imports the standard library and
``gli.svg`` only.
"""

from __future__ import annotations

import html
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


def _script(nonce: str) -> str:
    """Span toggle (kept in ``location.hash``), hover read-out and reload: same-origin fetch, ``textContent`` only."""
    left, right, width = svg.LEFT, svg.WIDTH - svg.RIGHT, svg.WIDTH
    body = (
        "(function () {\n"
        "  var list = document.getElementById('readout');\n"
        "  var hover = document.getElementById('hover');\n"
        "  var wraps = Array.prototype.slice.call(document.querySelectorAll('div.span'));\n"
        "  var buttons = Array.prototype.slice.call(document.querySelectorAll('#spans button'));\n"
        "  function line(p) {\n"
        "    return p.ref_period + '  ' + p.display + '  ' + p.band + (p.backtest ? '  back-test' : '  live');\n"
        "  }\n"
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
        f"  window.setTimeout(function () {{ location.reload(); }}, {RELOAD_MS});\n"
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


def _chart_section(history: Any, edges: Sequence[float] | None, names: Sequence[str] | None, standing_line: str) -> str:
    if history is None or edges is None or names is None:
        return f'<p class="muted">Chart {NOT_AVAILABLE}.</p>'
    points = [
        svg.ChartPoint(
            ref_period=p.ref_period, score=p.score, origin=p.origin, kind=p.kind, print_id=p.print_id
        )
        for p in history.points
    ]
    try:
        full = svg.render_svg(points, edges=edges, names=names, standing_line=standing_line)
    except ValueError:
        return f'<p class="muted">Chart {NOT_AVAILABLE}.</p>'
    offered: list[tuple[str, str, int, str, str]] = [
        ("max", "Max", 0, full.rstrip("\n"), overlay_svg([p.ref_period for p in points]))
    ]
    for key, label, months in SPANS:
        if months == 0 or len(points) <= months:
            continue
        try:
            span_chart = svg.render_svg(points[-months:], edges=edges, names=names, standing_line=standing_line)
        except ValueError:
            continue
        shown = [p.ref_period for p in points[-months:]]
        offered.append((key, label, months, span_chart.rstrip("\n"), overlay_svg(shown)))
    lines = ['<div id="spans" role="group" aria-label="Time span">']
    for key, label, _months, _chart, _overlay in offered:
        pressed = "true" if key == "max" else "false"
        lines.append(f'<button type="button" data-span="{_e(key)}" aria-pressed="{pressed}">{_e(label)}</button>')
    lines.append("</div>")
    for key, _label, months, chart, overlay in offered:
        hidden = "" if key == "max" else " hidden"
        lines.append(
            f'<div class="span" id="span-{_e(key)}" data-span="{_e(key)}" data-months="{_e(months)}"{hidden}>'
        )
        lines.append(chart)
        if overlay:
            lines.append(overlay)
        lines.append("</div>")
    return "\n".join(lines)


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
) -> str:
    """The chart page. ``history`` and ``status`` are the operation results, or ``None`` when one failed."""
    points = [] if history is None else list(history.points)
    latest = _latest_section(points) if history is not None else f'<p class="muted">Latest value {NOT_AVAILABLE}.</p>'
    parts = [
        "<!DOCTYPE html>",
        '<html lang="en">',
        "<head>",
        '<meta charset="utf-8">',
        '<meta name="viewport" content="width=device-width, initial-scale=1">',
        f"<title>{_e(PAGE_TITLE)}</title>",
        f'<style nonce="{_e(nonce)}">\n{STYLE}</style>',
        "</head>",
        "<body>",
        f"<h1>{_e(PAGE_TITLE)} Global Liquidity Index</h1>",
        latest,
        "<h2>Official history</h2>",
        _chart_section(history, edges, names, standing_line),
        '<p id="hover" class="muted" aria-live="polite">Hover the chart for a month.</p>',
        "<h2>Months</h2>",
        '<ol id="readout"></ol>',
        "<h2>Freshness</h2>",
        _freshness_section(status),
        f'<p class="standing">{_e(standing_line)}</p>',
        _script(nonce),
        "</body>",
        "</html>",
    ]
    return "\n".join(parts) + "\n"


__all__ = ["SVG_CSP", "page_csp", "page_html"]
