"""The one embedded HTML chart page (RA-3, D-06, D12): server-rendered, self-contained, escaped.

``page_html`` turns the results of the ``history``, ``status`` and ``methodology`` operations into one
HTML5 document: the latest official point, the inline SVG chart of the official history (the same
``svg.render_svg`` the stored charts use), the freshness table, the last run and the standing line.
A few lines of same-origin vanilla JavaScript call ``/v1/history`` for a hover read-out and write text
with ``textContent`` only.

The page loads nothing external: no script source, no font, no image, no stylesheet link, no inline
event-handler attribute. Every string that came from the store or from a data source is passed through
``html.escape(..., quote=True)``: text from a source is data, never markup. The ``<style>`` and the one
``<script>`` carry a per-response nonce that the caller also places in the content security policy
(``page_csp``); the SVG asset route uses ``SVG_CSP``. This module imports the standard library and
``gli.svg`` only.
"""

from __future__ import annotations

import html
from collections.abc import Sequence
from typing import Any

from gli import svg

PAGE_TITLE = "GLI v1.0"
NOT_AVAILABLE = "not available"
SVG_CSP = "default-src 'none'; style-src 'unsafe-inline'"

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
"""


def page_csp(nonce: str) -> str:
    """The content security policy of the page for one response's ``nonce``."""
    quoted = f"'nonce-{nonce}'"
    return (
        f"default-src 'none'; script-src {quoted}; style-src {quoted}; connect-src 'self'; "
        "img-src 'self' data:; base-uri 'none'; form-action 'none'; frame-ancestors 'none'"
    )


def _e(value: object) -> str:
    return html.escape(str(value), quote=True)


def _script(nonce: str) -> str:
    """The hover read-out: same-origin ``fetch('/v1/history')``, text written with ``textContent`` only."""
    left, right, width = svg.LEFT, svg.WIDTH - svg.RIGHT, svg.WIDTH
    body = (
        "(function () {\n"
        "  var list = document.getElementById('readout');\n"
        "  var hover = document.getElementById('hover');\n"
        "  var chart = document.querySelector('svg');\n"
        "  function line(p) {\n"
        "    return p.ref_period + '  ' + p.display + '  ' + p.band + (p.backtest ? '  back-test' : '  live');\n"
        "  }\n"
        "  fetch('/v1/history').then(function (r) { return r.json(); }).then(function (d) {\n"
        "    var pts = d.points || [];\n"
        "    pts.forEach(function (p) {\n"
        "      var li = document.createElement('li');\n"
        "      li.textContent = line(p);\n"
        "      list.appendChild(li);\n"
        "    });\n"
        "    if (!chart || pts.length < 2) { return; }\n"
        "    chart.addEventListener('mousemove', function (e) {\n"
        "      var box = chart.getBoundingClientRect();\n"
        f"      var x = (e.clientX - box.left) / box.width * {width};\n"
        f"      var i = Math.round((x - {left}) / ({right} - {left}) * (pts.length - 1));\n"
        "      i = Math.max(0, Math.min(pts.length - 1, i));\n"
        "      hover.textContent = line(pts[i]);\n"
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
        chart = svg.render_svg(points, edges=edges, names=names, standing_line=standing_line)
    except ValueError:
        return f'<p class="muted">Chart {NOT_AVAILABLE}.</p>'
    return chart.rstrip("\n")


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
