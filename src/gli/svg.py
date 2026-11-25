"""The stored chart of an official print: a pure, deterministic SVG renderer (RA-3, D-06, D12).

``render_svg`` turns official points, the band edges and names (read from the methodology
parameters by the caller, never typed here) and the standing line into SVG text built from string
pieces: fixed ``viewBox``, coordinates formatted with ``f"{v:.2f}"``, presentation attributes only
(no ``<style>`` element, no ``style=`` attribute, no script, no external reference except the SVG
namespace), and every interpolated string passed through ``html.escape(..., quote=True)``. Two calls
with equal inputs give identical bytes, so a stored chart can be re-rendered later and compared
(``gli verify``, plan 05-08) and the chart page reuses the same function (plan 05-11).

The points of a chart are the official prints of the store: one per reference month, the final over
the preliminary, a live print over a back-test one, then the higher revision, then the higher
``print_id``. ``chart_for_new_print`` (a print about to be stored) and ``chart_for_stored_print`` (a
stored print, from the prints up to and including it) give the same bytes for the same print.
"""

from __future__ import annotations

import hashlib
import html
import sqlite3
from collections.abc import Iterable, Mapping, Sequence
from typing import Any, NamedTuple

OFFICIAL_KINDS = ("preliminary", "final")
DEFAULT_TITLE = "GLI v1.0 official prints"
LEGEND_TEXT = "dashed: back-test from recorded history, not live prints"
EMPTY_TEXT = "no official print yet"

# One light fill per band, lowest band first. The number of fills bounds the number of bands.
BAND_FILLS = ("#f3d6d6", "#f8e8d4", "#eeeeee", "#dcebd9", "#cfe3f1")
BACKTEST_STROKE = "#52606d"
LIVE_STROKE = "#1f2933"
TEXT_FILL = "#1f2933"
AXIS_STROKE = "#7b8794"

# Fixed geometry (viewBox units).
WIDTH = 720
HEIGHT = 300
LEFT = 48
RIGHT = 24
TOP = 28
PLOT_HEIGHT = 184
BOTTOM = TOP + PLOT_HEIGHT  # the y of score 0


class ChartPoint(NamedTuple):
    """One official month of a chart."""

    ref_period: str
    score: float
    origin: str
    kind: str
    print_id: int


def wants_chart(kind: str, origin: str) -> bool:
    """A chart is stored for live preliminary and final prints only (K155)."""
    return origin == "live" and kind in OFFICIAL_KINDS


def chart_digest(text: str) -> str:
    """SHA-256 hex digest of the UTF-8 bytes of a rendered chart."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


# ---------------------------------------------------------------------------
# which prints are drawn
# ---------------------------------------------------------------------------


def _rank(row: Mapping[str, Any]) -> tuple[int, int, int, int]:
    return (
        1 if row["kind"] == "final" else 0,
        1 if row["origin"] == "live" else 0,
        int(row["revision"]),
        int(row["print_id"]),
    )


def select_official(rows: Iterable[Mapping[str, Any]]) -> list[ChartPoint]:
    """One point per reference month, in month order.

    The winner of a month is the final over the preliminary, then a live print over a back-test one,
    then the higher revision, then the higher ``print_id``. Rows of any other kind are ignored.
    """
    best: dict[str, Mapping[str, Any]] = {}
    for row in rows:
        if row["kind"] not in OFFICIAL_KINDS:
            continue
        held = best.get(row["ref_period"])
        if held is None or _rank(row) > _rank(held):
            best[row["ref_period"]] = row
    return [
        ChartPoint(
            ref_period=str(row["ref_period"]),
            score=float(row["score"]),
            origin=str(row["origin"]),
            kind=str(row["kind"]),
            print_id=int(row["print_id"]),
        )
        for _period, row in sorted(best.items())
    ]


def _official_rows(conn: sqlite3.Connection, upto_print_id: int | None) -> list[dict[str, Any]]:
    marks = ", ".join("?" for _ in OFFICIAL_KINDS)
    sql = (
        "SELECT print_id, kind, ref_period, revision, origin, score FROM print "
        f"WHERE kind IN ({marks})"
    )
    params: list[Any] = list(OFFICIAL_KINDS)
    if upto_print_id is not None:
        sql += " AND print_id <= ?"
        params.append(int(upto_print_id))
    sql += " ORDER BY print_id"
    names = ("print_id", "kind", "ref_period", "revision", "origin", "score")
    return [dict(zip(names, row, strict=True)) for row in conn.execute(sql, params).fetchall()]


def official_points(conn: sqlite3.Connection, *, upto_print_id: int | None = None) -> list[ChartPoint]:
    """The official points of a store, or of the prints with ``print_id`` up to ``upto_print_id``."""
    return select_official(_official_rows(conn, upto_print_id))


# ---------------------------------------------------------------------------
# rendering
# ---------------------------------------------------------------------------


def _n(value: float) -> str:
    """A coordinate with two decimals, never ``-0.00``."""
    text = f"{value:.2f}"
    return "0.00" if text == "-0.00" else text


def _e(value: object) -> str:
    return html.escape(str(value), quote=True)


def _y(score: float) -> float:
    clamped = min(max(float(score), 0.0), 100.0)
    return BOTTOM - clamped / 100.0 * PLOT_HEIGHT


def _xs(count: int) -> list[float]:
    left, right = float(LEFT), float(WIDTH - RIGHT)
    if count == 1:
        return [(left + right) / 2.0]
    return [left + index * (right - left) / (count - 1) for index in range(count)]


def render_svg(
    points: Sequence[ChartPoint],
    *,
    edges: Sequence[float],
    names: Sequence[str],
    standing_line: str,
    title: str = DEFAULT_TITLE,
) -> str:
    """The chart of ``points`` (month order) as SVG text.

    ``edges`` are the band edges and ``names`` the band names from the methodology parameters
    (``len(names) == len(edges) + 1``); the standing line is shown as text and in ``<desc>``.
    """
    if len(names) != len(edges) + 1:
        raise ValueError("a chart needs one more band name than band edges")
    if len(names) > len(BAND_FILLS):
        raise ValueError(f"a chart has at most {len(BAND_FILLS)} bands")
    plot_left, plot_right = float(LEFT), float(WIDTH - RIGHT)
    bounds = [0.0, *[float(edge) for edge in edges], 100.0]

    out: list[str] = [
        (
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {HEIGHT}" '
            f'width="{WIDTH}" height="{HEIGHT}" role="img" font-family="sans-serif" font-size="12">'
        ),
        f"<title>{_e(title)}</title>",
        f"<desc>{_e(standing_line)}</desc>",
    ]
    for index in range(len(names)):
        top, bottom = _y(bounds[index + 1]), _y(bounds[index])
        out.append(
            f'<rect class="band" x="{_n(plot_left)}" y="{_n(top)}" width="{_n(plot_right - plot_left)}" '
            f'height="{_n(bottom - top)}" fill="{BAND_FILLS[index]}"/>'
        )
    for index, name in enumerate(names):
        middle = (_y(bounds[index + 1]) + _y(bounds[index])) / 2.0
        out.append(
            f'<text class="band-name" x="{_n(plot_right - 6)}" y="{_n(middle + 4)}" '
            f'text-anchor="end" fill="{TEXT_FILL}" fill-opacity="0.6">{_e(name)}</text>'
        )
    out.append(
        f'<line class="axis" x1="{_n(plot_left)}" y1="{_n(BOTTOM)}" x2="{_n(plot_right)}" y2="{_n(BOTTOM)}" '
        f'stroke="{AXIS_STROKE}" stroke-width="1"/>'
    )
    out.append(
        f'<line class="axis" x1="{_n(plot_left)}" y1="{_n(TOP)}" x2="{_n(plot_left)}" y2="{_n(BOTTOM)}" '
        f'stroke="{AXIS_STROKE}" stroke-width="1"/>'
    )
    if not points:
        out.append(
            f'<text class="empty" x="{_n((plot_left + plot_right) / 2)}" y="{_n((TOP + BOTTOM) / 2)}" '
            f'text-anchor="middle" fill="{TEXT_FILL}">{_e(EMPTY_TEXT)}</text>'
        )
    else:
        xs = _xs(len(points))
        placed = [(x, _y(point.score), point) for x, point in zip(xs, points, strict=True)]
        backtest = [f"{_n(x)},{_n(y)}" for x, y, point in placed if point.origin == "backfill"]
        live = [f"{_n(x)},{_n(y)}" for x, y, point in placed if point.origin != "backfill"]
        if backtest:
            out.append(
                f'<polyline class="backtest" points="{" ".join(backtest)}" fill="none" '
                f'stroke="{BACKTEST_STROKE}" stroke-width="2" stroke-dasharray="4 3"/>'
            )
        if live:
            out.append(
                f'<polyline class="live" points="{" ".join(live)}" fill="none" '
                f'stroke="{LIVE_STROKE}" stroke-width="2"/>'
            )
        end_x, end_y, end = placed[-1]
        out.append(f'<circle class="end" cx="{_n(end_x)}" cy="{_n(end_y)}" r="4" fill="{LIVE_STROKE}"/>')
        out.append(
            f'<text class="end-label" x="{_n(end_x - 8)}" y="{_n(end_y - 8)}" text-anchor="end" '
            f'fill="{TEXT_FILL}">{_e(f"{end.score:.1f}")}</text>'
        )
        first, last = points[0].ref_period, points[-1].ref_period
        if len(points) == 1:
            out.append(
                f'<text class="axis-label" x="{_n(end_x)}" y="{_n(BOTTOM + 16)}" text-anchor="middle" '
                f'fill="{TEXT_FILL}">{_e(first)}</text>'
            )
        else:
            out.append(
                f'<text class="axis-label" x="{_n(plot_left)}" y="{_n(BOTTOM + 16)}" text-anchor="start" '
                f'fill="{TEXT_FILL}">{_e(first)}</text>'
            )
            out.append(
                f'<text class="axis-label" x="{_n(plot_right)}" y="{_n(BOTTOM + 16)}" text-anchor="end" '
                f'fill="{TEXT_FILL}">{_e(last)}</text>'
            )
    out.append(
        f'<text class="legend" x="{_n(plot_left)}" y="{_n(BOTTOM + 36)}" fill="{TEXT_FILL}">{_e(LEGEND_TEXT)}</text>'
    )
    out.append(
        f'<text class="standing-line" x="{_n(plot_left)}" y="{_n(BOTTOM + 56)}" fill="{TEXT_FILL}">'
        f"{_e(standing_line)}</text>"
    )
    out.append("</svg>")
    return "\n".join(out) + "\n"


# ---------------------------------------------------------------------------
# the chart of a print
# ---------------------------------------------------------------------------


def chart_for_new_print(
    conn: sqlite3.Connection,
    *,
    kind: str,
    ref_period: str,
    origin: str,
    revision: int,
    score: float,
    edges: Sequence[float],
    names: Sequence[str],
    standing_line: str,
) -> str:
    """The chart a print will carry, rendered before it is stored.

    The store's official rows plus one row for the new print, with ``print_id`` one above the
    store's maximum (the id the next insert takes), so the bytes equal ``chart_for_stored_print``
    of the same print once it is stored.
    """
    if kind not in OFFICIAL_KINDS:
        raise ValueError(f"{kind!r} is not an official print kind")
    rows = _official_rows(conn, None)
    top = conn.execute("SELECT MAX(print_id) FROM print").fetchone()[0]
    rows.append(
        {
            "print_id": (0 if top is None else int(top)) + 1,
            "kind": kind,
            "ref_period": ref_period,
            "revision": int(revision),
            "origin": origin,
            "score": float(score),
        }
    )
    return render_svg(select_official(rows), edges=edges, names=names, standing_line=standing_line)


def chart_for_stored_print(
    conn: sqlite3.Connection,
    print_row: Mapping[str, Any],
    *,
    edges: Sequence[float],
    names: Sequence[str],
    standing_line: str,
) -> str:
    """The chart of a stored print, from the official prints up to and including it."""
    points = official_points(conn, upto_print_id=int(print_row["print_id"]))
    return render_svg(points, edges=edges, names=names, standing_line=standing_line)


__all__ = [
    "BAND_FILLS",
    "OFFICIAL_KINDS",
    "ChartPoint",
    "chart_digest",
    "chart_for_new_print",
    "chart_for_stored_print",
    "official_points",
    "render_svg",
    "select_official",
    "wants_chart",
]
