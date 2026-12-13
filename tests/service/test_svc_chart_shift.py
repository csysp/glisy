"""The shift controls of the chart page: a scroll bar over shiftable windows (quick 261213-k55 and 261213-rsw, RA-3).

Everything runs offline. The page is read through Starlette's ``TestClient`` over the shared combined world
with the history operation replaced by synthetic official months, or rendered directly with
``chart.page_html`` over a synthetic history. The expected geometry is written out here from the formulas of
the renderer, never taken from the code under test; the equality tests compare the page with direct calls of
``svg.render_svg``, ``chart.overlay_svg`` and ``chart.context_layers``. Nothing here was looked at in a browser:
the script is only checked by ``node --check`` and by a run against a stub DOM.
"""

from __future__ import annotations

import hashlib
import json
import re
import shutil
import subprocess
from pathlib import Path
from types import SimpleNamespace as NS

import pytest
from svc_context import seed_context, standard_bodies
from svc_stores import METHODOLOGY, context
from svc_support import FakeClock
from svc_surfaces import rest_client
from svc_worlds import combined_world, world_copy

from gli import chart, disclaimer, svg
from gli.api import build_app
from gli.config import load_settings
from gli.context import view
from gli.operations import OPERATIONS, Operation, Ops

HOSTS = ("127.0.0.1:*",)
EDGES = (16.0, 31.0, 69.0, 84.0)
NAMES = ("A", "B", "C", "D", "E")
FORBIDDEN = ("DX" + "Y", "US" + "DX")
SVG_NAMESPACE = "http://www.w3.org/2000/svg"
NODE = shutil.which("node")

# The pins of this change, in one place. The HEAD page hashes are those of f22f349 (sha256 of the page of
# ``render(count[, context=...])`` below); the plain and context script and style hashes are unchanged. The
# "two" values (the two FRED series, the ramps of ``two_series``) were observed in the planning session of quick
# 261213-mha with the pre-shift code of f22f349 extracted by git archive; the strip tests reproduce them from the
# current tree. The "plain" values are unchanged. The earlier three-series values are not kept: no code can
# produce them any more.
HEAD_PAGE_HASHES = {
    "plain": {
        13: "31ae09ec4bd9ae8208c99ca419ba4f419e0461268210dbe3a1fcbaccdb788fe5",
        130: "4477d8b85e055093101972d49a5029e9df03295371cc5af05a0f4d96a693cefa",
    },
    "two": {
        13: "05d749dffdff419b8070069059e1ec85923ef47419c9ac99b43af1fb8dcac9fe",
        130: "c7fc19492123a5dbb7c895815c40c66fd523da2371a432d42f8a2b3fd0ff96e2",
    },
}
SHORT_PAGE_HASHES = {
    0: "392938b186d333b1bd6fb186611a36f6c0db5cc17350f1f7d475649a08690873",
    1: "106262168626eda39e4d01dc5846139e947227b57da13e84f22e42eca987662e",
    4: "5b0ae71eb17ded0fb3730d5616b4320eb177ad1386bf26684f4b5a1bb020b046",
}
HEAD_WRAPPER_HASHES = {
    "plain": {
        "max": "dccce31e311766be0bc35629af3dd15bb74686ee40b3f77aaf9d9c7658b8ffef",
        "10y": "9fae59d0484a47562fb845c0ee97504abe964b6cc0cc37197528918148ee97cc",
        "5y": "80e12f22e37365a16e9ec11388e5689f396dddd522299b88899d48deeacf9022",
        "1y": "496c6d331d467d66e5b7fbb3e1748af527bf4a87997806e9d7ac86d9da1e138e",
    },
    "two": {
        "max": "fbb637aa920dfe838b5131eaede468c5126e94b72b361ac8c2cc601960ec40b8",
        "10y": "7e9a69e99068fc85939dd5a45b3888b96f47f7f68e0b739def358723ba7b32fc",
        "5y": "ef4eed3c369fc1a49e3a3bcf5eee3f06fcfa5d1a117d8368f9df206a36f9b74b",
        "1y": "2addc7af176826c0c5d78ea905d017f0147b4a018c5d7d8e3a9e242bd8f7096d",
    },
}
# Observed after the last edit of the shift script (not planner values); the plain and context variants are unchanged.
SHIFT_STYLE_HASH = "48d259c11960e173d0fbe7d155d91a6f3368513c3437ceeffb7ec8e558e0b34e"
SHIFT_SCRIPT_HASH = "00f7d28d451d7d50f6edae1702f278ee3a1942227a14ce628f5ff93bab31f911"
STYLE_HASH = "6c041664efff8c6c0abe5c82c9d31fee6a8d246b5b506b3769a2e8d5f129067a"
CONTEXT_STYLE_HASH = "4daf71db91ba1dcbeb132c7ff73f9adf0dfda7cd198a7676695eab5b605d5e82"
PLAIN_SCRIPT_HASH = "b15c70994d7fb8a7139475e94afba37cd8a7d294fccbd4ea2bad5874a1cc5f54"
CONTEXT_SCRIPT_HASH = "4bec74e04dcb67962e7f3fa7749988da5d5a3a225c4308a7ca15379590c733eb"
PAGE_CSP_PINNED = (
    "default-src 'none'; script-src 'nonce-abc'; style-src 'nonce-abc'; connect-src 'self'; "
    "img-src 'self' data:; base-uri 'none'; form-action 'none'; frame-ancestors 'none'"
)


def sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


# -- the page rendered directly -------------------------------------------------------------------------


def fake_history(count: int):
    pts = []
    for i in range(count):
        live = i >= count - 2
        score = float((i * 7) % 101)
        pts.append(
            NS(
                ref_period=f"{2014 + i // 12}-{i % 12 + 1:02d}",
                score=score,
                origin="live" if live else "backfill",
                kind="final",
                print_id=i + 1,
                display=f"{score:.1f}",
                band="B",
                backtest=not live,
            )
        )
    return NS(points=pts, count=count)


def render(count: int, **kwargs) -> str:
    history = None if count == 0 else fake_history(count)
    return chart.page_html(
        history=history,
        status=None,
        edges=None if count == 0 else EDGES,
        names=None if count == 0 else NAMES,
        standing_line="S",
        nonce="n",
        **kwargs,
    )


def months_from(count: int, year: int = 2014, month: int = 1) -> list[str]:
    out = []
    for i in range(count):
        total = year * 12 + (month - 1) + i
        out.append(f"{total // 12}-{total % 12 + 1:02d}")
    return out


# -- the page read through GET / ----------------------------------------------------------------------------


@pytest.fixture(scope="module")
def world(tmp_path_factory, repo_root):
    return combined_world(tmp_path_factory, repo_root)


@pytest.fixture
def db(world, tmp_path):
    return world_copy(world, tmp_path / "gli.db")


def make_ops(db: Path, repo_root: Path, *, operations=None, env: dict[str, str] | None = None) -> Ops:
    settings = load_settings(env or {}, db=db, methodology=Path(repo_root) / METHODOLOGY)
    return Ops(settings, context(FakeClock()), operations=operations)


def get(db, repo_root, path, **kwargs):
    with rest_client(build_app(make_ops(db, repo_root, **kwargs), allowed_hosts=HOSTS)) as client:
        return client.get(path)


def synthetic_points(view, count: int) -> list:
    """``count`` official months from 2014-01: back-test finals, then two live points."""
    out = []
    for i in range(count):
        score = float((i * 7) % 101)
        live = i >= count - 2
        out.append(
            view.points[0].model_copy(
                update={
                    "print_id": i + 1,
                    "ref_period": f"{2014 + i // 12}-{i % 12 + 1:02d}",
                    "score": score,
                    "display": f"{score:.1f}",
                    "origin": "live" if live else "backfill",
                    "backtest": not live,
                    "kind": "final",
                }
            )
        )
    return out


def long_history_operations(count: int, *, last_update: dict | None = None) -> tuple[Operation, ...]:
    """The registry with ``history`` returning ``count`` synthetic official months."""
    ops_list = []
    for op in OPERATIONS:
        if op.name != "history":
            ops_list.append(op)
            continue

        def handler(ops, req, _real=op.handler):
            view = _real(ops, req)
            points = synthetic_points(view, count)
            if last_update:
                points[-1] = points[-1].model_copy(update=last_update)
            return view.model_copy(update={"points": points, "count": count})

        ops_list.append(Operation(**{**op.__dict__, "handler": handler}))
    return tuple(ops_list)


def long_page(db, repo_root, count: int, **kwargs):
    return get(db, repo_root, "/", operations=long_history_operations(count, **kwargs))


def chart_points(history) -> list[svg.ChartPoint]:
    return [
        svg.ChartPoint(ref_period=p.ref_period, score=p.score, origin=p.origin, kind=p.kind, print_id=p.print_id)
        for p in history.points
    ]


# -- reading the page -------------------------------------------------------------------------------------

WRAPPER_START = re.compile(r'<div class="span" id="span-([^"]+)" data-span="([^"]+)" data-months="(\d+)"( hidden)?>\n')
WINDOW_START = re.compile(
    r'<div class="span win" id="win-([a-z0-9]+)-([0-9]{4}-[0-9]{2})" data-span="([a-z0-9]+)" '
    r'data-from="([0-9]{4}-[0-9]{2})" data-months="(12|60)" hidden>\n'
)
GROUP = re.compile(
    r'<div class="shift" id="shift-([a-z0-9]+)" role="group" aria-label="Shift the ([a-z ]+) window" '
    r'data-span="([a-z0-9]+)" data-windows="([^"]*)" hidden>\n(.*?)\n</div>\n',
    re.DOTALL,
)
HEAD_WRAPPER = re.compile(
    r'<div class="span" id="span-([^"]+)" data-span="([^"]+)" data-months="(\d+)"( hidden)?>\n(.*?)\n</div>\n'
    r'(?=<div class="span"|<p id="hover")',
    re.DOTALL,
)


def wrapper_bodies(text: str) -> dict[str, str]:
    """Key to the inside of every span wrapper (``div.span`` only; a window is ``div.span.win``)."""
    starts = list(WRAPPER_START.finditer(text))
    out = {}
    for i, found in enumerate(starts):
        end = starts[i + 1].start() if i + 1 < len(starts) else text.index('<p id="hover"')
        out[found.group(1)] = text[found.end() : end].rstrip("\n")
    return out


def head_wrapper_hashes(text: str) -> dict[str, str]:
    """Key to the sha256 of the body of every span wrapper, found with the regular expression of the pins."""
    return {key: sha(body) for _ident, key, _months, _hidden, body in HEAD_WRAPPER.findall(text)}


def windows_block(text: str) -> str:
    """The whole windows container, from its opening tag to its closing tag, or ``""``."""
    if '<div id="windows">\n' not in text:
        return ""
    start = text.index('<div id="windows">\n')
    end = text.index('<div class="span" id="span-max"')
    block = text[start:end]
    assert block.endswith("\n</div>\n")
    return block


def windows_of(text: str, key: str = "1y") -> list[tuple[str, str, str]]:
    """``(id month, data-from, body)`` of every window of the span ``key``, in page order."""
    block = windows_block(text)
    if not block:
        return []
    inner = block[len('<div id="windows">\n') : -len("\n</div>\n")]
    starts = list(WINDOW_START.finditer(inner))
    out = []
    for i, found in enumerate(starts):
        end = starts[i + 1].start() if i + 1 < len(starts) else len(inner)
        body = inner[found.end() : end]
        assert body.endswith("\n</div>") or body.endswith("\n</div>\n")
        assert found.group(1) == found.group(3) and found.group(2) == found.group(4)
        if found.group(1) == key:
            out.append((found.group(2), found.group(4), body.rstrip("\n")[: -len("\n</div>")]))
    return out


def first_svg(body: str) -> str:
    return body[: body.index("</svg>") + len("</svg>")]


def marker_svg(body: str) -> str:
    found = re.search(r'<svg class="marks" .*?</svg>', body, re.DOTALL)
    return found.group(0) if found else ""


def groups_of(text: str) -> dict[str, tuple[list[str], list[str]]]:
    """Span key to ``(data-windows labels, the six inner lines)`` of every control group, in page order."""
    out = {}
    for key, _name, span, windows, inner in GROUP.findall(text):
        assert key == span
        out[key] = (windows.split(","), inner.split("\n"))
    return out


def script_body(text: str) -> str:
    return re.search(r'<script nonce="[^"]*">\n(.*?)</script>', text, re.DOTALL).group(1)


def strip_shift(text: str) -> str:
    """The page without the shift additions (the markup contract): the HEAD bytes, or the text unchanged."""
    if '<div class="shift"' not in text:
        return text
    text, removed = GROUP.subn("", text)
    assert removed >= 1
    block = windows_block(text)
    assert block
    text = text.replace(block, "", 1)
    assert text.count(chart.SHIFT_STYLE + "</style>") == 1
    text = text.replace(chart.SHIFT_STYLE + "</style>", "</style>")
    offered = '<div id="overlays"' in text
    shifted = chart._script("n", context=offered, shift=True)
    assert text.count(shifted) == 1
    return text.replace(shifted, chart._script("n", context=offered))


def ramp(periods, *, base=100.0, step=1.0, key=None):
    key = key or list(chart.CONTEXT_TEXT)[0]
    points = tuple(view.MonthlyPoint(period, f"{period}-28", base + step * i) for i, period in enumerate(periods))
    return view.MonthlySeries(key, "label", "basis", "citation", None, points)


def five_series() -> list:
    """The five ramps of the budget measure, in ``chart.CONTEXT_TEXT`` order (K185 item 2, K187)."""
    keys = list(chart.CONTEXT_TEXT)
    assert len(keys) == 5
    return [
        ramp(months_from(120, 2016, 12), base=100.0, step=3.0, key=keys[0]),
        ramp(months_from(156, 2013, 12), base=50.0, step=1.5, key=keys[1]),
        ramp(months_from(114, 2017, 6), base=70.0, step=1.0, key=keys[2]),
        ramp(months_from(156, 2013, 12), base=100.0, step=0.8, key=keys[3]),
        ramp(months_from(156, 2013, 12), base=60.0, step=0.5, key=keys[4]),
    ]


def two_series() -> list:
    keys = list(chart.CONTEXT_TEXT)
    return [
        ramp(months_from(120, 2016, 12), base=100.0, step=3.0, key=keys[0]),
        ramp(months_from(156, 2013, 12), base=50.0, step=1.5, key=keys[1]),
    ]


# -- the constants ------------------------------------------------------------------------------------------


def test_the_shift_constants_and_the_style_suffix():
    assert [(s.key, s.months, s.step) for s in chart.SHIFT_SPANS] == [("1y", 12, 1), ("5y", 60, 12)]
    assert ("5y", "5y", 60) in chart.SPANS
    assert ("1y", "1y", 12) in chart.SPANS
    assert not hasattr(chart, "SHIFT_KEY") and not hasattr(chart, "SHIFT_MONTHS")
    first = chart.SHIFT_SPANS[0]
    assert (first.name, first.caption, first.latest) == ("one year", "Start month:", "Latest year")
    assert first.note == "Shifted window: a view of stored history, not the latest year."
    second = chart.SHIFT_SPANS[1]
    assert (second.name, second.caption, second.latest) == ("five year", "Start month (yearly steps):", "Latest five years")
    assert second.note == "Shifted window: a view of stored history, not the latest five years."
    assert chart.SHIFT_STYLE.count("\n") == 5
    assert chart.SHIFT_STYLE == (
        ".shift{margin:.25rem 0 .5rem}\n"
        ".shift button{font:inherit;margin-left:.5rem}\n"
        ".shift input{width:100%;margin:.25rem 0}\n"
        ".shift-read{margin-left:.5rem}\n"
        ".shift-note{margin:.25rem 0}\n"
    )
    assert "display" not in chart.SHIFT_STYLE
    assert "#shift" not in chart.SHIFT_STYLE and "select" not in chart.SHIFT_STYLE


def test_an_unknown_span_key_is_refused_by_shift_windows():
    points = chart_points(fake_history(30))
    with pytest.raises(ValueError):
        chart.shift_windows(points, EDGES, NAMES, "S", None, "10y")
    assert chart.shift_windows(points, EDGES, NAMES, "S", None, "1y") is not None


def test_the_old_script_and_style_variants_keep_their_head_bytes():
    assert sha(chart.STYLE) == STYLE_HASH
    assert sha(chart.CONTEXT_STYLE) == CONTEXT_STYLE_HASH
    assert sha(chart._script("n")) == PLAIN_SCRIPT_HASH
    assert sha(chart._script("n", context=True)) == CONTEXT_SCRIPT_HASH
    assert chart._script("n", shift=False) == chart._script("n")
    assert chart._script("n", context=True, shift=False) == chart._script("n", context=True)
    assert chart._script("n", shift=True) == chart._script("n", context=True, shift=True)
    assert chart._script("n", shift=True) != chart._script("n")


# -- the tracer: one step through GET / -------------------------------------------------------------------


def test_thirteen_months_give_exactly_one_hidden_window_that_is_the_renderer_output(db, repo_root):
    ops = make_ops(db, repo_root, operations=long_history_operations(13))
    history = ops.call("history", {})
    methodology = ops.call("methodology", {})
    text = long_page(db, repo_root, 13).text
    points = chart_points(history)
    assert [p.ref_period for p in points][:1] == ["2014-01"] and points[-1].ref_period == "2015-01"

    block = windows_block(text)
    assert block.startswith('<div id="windows">\n<div class="span win" id="win-1y-2014-01" ')
    assert block.count('<div class="span win"') == 1
    assert text.index('<div id="windows">') < text.index('<div class="span" id="span-max"')
    header = '<div class="span win" id="win-1y-2014-01" data-span="1y" data-from="2014-01" data-months="12" hidden>\n'
    assert header in block
    ((month, start, body),) = windows_of(text)
    assert (month, start) == ("2014-01", "2014-01")

    window_points = points[0:12]
    expected = svg.render_svg(
        window_points, edges=methodology.band_edges, names=methodology.band_names, standing_line=disclaimer.STANDING_LINE
    ).rstrip("\n")
    assert first_svg(body) == expected
    shown = [p.ref_period for p in window_points]
    assert shown[0] == "2014-01" and shown[-1] == "2014-12"
    assert body == expected + "\n" + chart.overlay_svg(shown)  # the marker overlay sits second
    assert re.findall(r'class="axis-label"[^>]*>([^<]*)<', expected) == ["2014-01", "2014-12"]

    backtest = re.findall(r'<polyline class="backtest" points="([^"]*)"', expected)
    live = re.findall(r'<polyline class="live" points="([^"]*)"', expected)
    assert len(backtest) == 1 and len(live) == 1
    assert (len(backtest[0].split()), len(live[0].split())) == (11, 1)
    pairs = backtest[0].split() + live[0].split()
    for j, pair in enumerate(pairs):
        x = f"{48 + j * 648 / 11:.2f}"
        y = f"{212 - float((j * 7) % 101) / 100 * 184:.2f}"
        assert pair == f"{x},{y}", j

    # the latest year is the existing 1y wrapper, not duplicated (points 1 to 12)
    latest = wrapper_bodies(text)["1y"]
    assert re.findall(r'class="axis-label"[^>]*>([^<]*)<', first_svg(latest)) == ["2014-02", "2015-01"]
    assert text.count('data-span="1y"') == 4  # the button, the group, the window and the latest year wrapper


def test_the_controls_are_one_hidden_range_group_after_the_span_buttons(db, repo_root):
    text = long_page(db, repo_root, 13).text
    assert list(groups_of(text)) == ["1y"]
    labels, lines = groups_of(text)["1y"]
    assert labels == ["2014-01 to 2014-12", "2014-02 to 2015-01"]
    assert lines == [
        '<label for="shift-1y-range" class="muted">Start month:</label>',
        '<span class="shift-read" aria-hidden="true">2014-02 to 2015-01</span>',
        '<button type="button" class="shift-latest">Latest year</button>',
        '<input type="range" id="shift-1y-range" min="0" max="1" step="1" value="1" autocomplete="off">',
        '<p class="shift-note muted" aria-live="polite" hidden>'
        "Shifted window: a view of stored history, not the latest year.</p>",
    ]
    opening = (
        '<div class="shift" id="shift-1y" role="group" aria-label="Shift the one year window" data-span="1y" '
        'data-windows="2014-01 to 2014-12,2014-02 to 2015-01" hidden>\n'
    )
    assert text.count(opening) == 1 and text.count('<div class="shift"') == 1
    assert text.index('<div id="spans"') < text.index(opening) < text.index('<div id="windows">')
    spans_end = text.index("</div>\n", text.index('<div id="spans"')) + len("</div>\n")
    assert spans_end == text.index(opening)  # the group follows the span buttons at once
    assert text.count('<input type="range"') == 1 and "<select" not in text and "<option" not in text
    for gone in ("Earlier", "Later", "shift-prev", "shift-next", "shift-from", 'id="shift"', 'id="shift-note"'):
        assert gone not in text, gone


def test_the_four_existing_span_wrapper_bodies_of_the_130_month_page_are_unchanged():
    assert head_wrapper_hashes(render(130)) == HEAD_WRAPPER_HASHES["plain"]


def test_the_max_chart_is_the_renderer_output_over_every_point(db, repo_root):
    ops = make_ops(db, repo_root, operations=long_history_operations(13))
    methodology = ops.call("methodology", {})
    points = chart_points(ops.call("history", {}))
    expected = svg.render_svg(
        points, edges=methodology.band_edges, names=methodology.band_names, standing_line=disclaimer.STANDING_LINE
    ).rstrip("\n")
    assert first_svg(wrapper_bodies(long_page(db, repo_root, 13).text)["max"]) == expected


@pytest.mark.parametrize("count", [13, 130])
def test_strip_removing_the_additions_recovers_the_head_page_without_context(count):
    text = render(count)
    assert text != strip_shift(text)
    assert sha(strip_shift(text)) == HEAD_PAGE_HASHES["plain"][count]


@pytest.mark.parametrize("count", [0, 1, 4, 12])
def test_short_pages_have_no_window_no_shift_and_the_plain_bytes(count):
    text = render(count)
    assert '<div id="windows"' not in text and 'class="shift"' not in text and "id=\"shift-" not in text
    assert "data-from" not in text and "win-" not in text
    assert chart._script("n") in text and chart.SHIFT_STYLE not in text
    assert strip_shift(text) == text
    if count in SHORT_PAGE_HASHES:
        assert sha(text) == SHORT_PAGE_HASHES[count]


def test_a_history_with_a_hostile_last_period_offers_no_shift():
    history = fake_history(30)
    history.points[-1].ref_period = "<img src=x>"
    text = chart.page_html(history=history, status=None, edges=EDGES, names=NAMES, standing_line="S", nonce="n")
    assert "<img" not in text
    assert '<div id="windows"' not in text and 'class="shift"' not in text and "data-from" not in text
    assert chart._script("n") in text and chart.SHIFT_STYLE not in text


# -- the script under node ------------------------------------------------------------------------------------


def test_the_shift_script_obeys_the_page_rules():
    script = script_body(chart._script("n", shift=True))
    for needed in (
        "location.hash",
        "#span=",
        "location.hash = 'span=' + span",
        "&from=",
        "&ctx=",
        "hashchange",
        "'click'",
        "'input'",
        "'change'",
        "'mousemove'",
        "pts.slice(-",
        "textContent",
        "location.reload()",
        str(chart.RELOAD_MS),
        "div.span",
        "div.shift",
        "data-months",
        "data-from",
        "data-windows",
        "aria-valuetext",
        "#spans button",
        "#overlays button",
    ):
        assert needed in script, needed
    for forbidden in ("innerHTML", "outerHTML", "insertAdjacentHTML", "document.write", "eval(", "new Function", "=>", "`"):
        assert forbidden not in script
    assert "//" not in script
    assert "document.querySelector('svg')" not in script and "w.querySelector('svg')" in script
    assert not re.search(r"\bon[a-z]+\s*=", script)
    assert not re.search(r"\.on[a-z]+\b", script)
    for key in chart.CONTEXT_TEXT:
        assert key not in script
    for old in ("shift-from", "shift-prev", "shift-next", "shift-latest", "Earlier", "Later"):
        assert old not in script, old


@pytest.mark.skipif(NODE is None, reason="node is not installed")
@pytest.mark.parametrize("context_variant", [False, True])
def test_node_accepts_the_shift_script(tmp_path, context_variant):
    path = tmp_path / "page.js"
    path.write_text(script_body(chart._script("n", context=context_variant, shift=True)), encoding="utf-8")
    done = subprocess.run([NODE, "--check", str(path)], capture_output=True, text=True, timeout=30)
    assert done.returncode == 0, done.stderr


def window_labels(starts: list[str], months: int = 12) -> list[str]:
    """``YYYY-MM to YYYY-MM`` for every start; the last start is the latest window."""
    out = []
    for start in starts:
        year, month = int(start[:4]), int(start[5:])
        out.append(f"{start} to {months_from(months, year, month)[-1]}")
    return out


@pytest.mark.skipif(NODE is None, reason="node is not installed")
def test_the_script_and_labels_of_the_served_page_drive_the_one_window_of_the_tracer(db, repo_root, tmp_path):
    text = long_page(db, repo_root, 13).text
    labels, _lines = groups_of(text)["1y"]
    assert labels == ["2014-01 to 2014-12", "2014-02 to 2015-01"]
    release = {"op": "change", "span": "1y"}
    state = run_node(
        tmp_path,
        False,
        script=script_body(text),
        groups=[{"span": "1y", "months": 12, "labels": labels}],
        spans=[["max", 0], ["1y", 12]],
        scenarios=[
            scenario("start on the latest year", "#span=1y"),
            scenario("preview", "#span=1y", *drag("1y", [0])),
            scenario("release", "#span=1y", *drag("1y", [0]), release, {"op": "hashchange"}),
            scenario("back to the latest", "#span=1y&from=2014-01", *drag("1y", [1]), release),
            scenario("latest button", "#span=1y&from=2014-01", {"op": "latest", "span": "1y"}),
            scenario("the latest start in the hash", "#span=1y&from=2014-02"),
            scenario("hostile start", "#span=1y&from=2014-03"),
        ],
    )
    group = state["start on the latest year"]["snap"]
    assert group["wraps"] == ["1y"] and group["groups"]["1y"] == {
        "hidden": False,
        "value": "1",
        "read": "2014-02 to 2015-01",
        "valuetext": "2014-02 to 2015-01",
        "latest": True,
        "noteHidden": True,
    }
    preview = state["preview"]
    assert preview["snap"]["wraps"] == ["win-1y-2014-01"] and preview["writes"] == 0
    assert preview["snap"]["groups"]["1y"] == {
        "hidden": False,
        "value": "0",
        "read": "2014-01 to 2014-12",
        "valuetext": "2014-01 to 2014-12",
        "latest": False,
        "noteHidden": False,
    }
    released = state["release"]
    assert (released["hash"], released["writes"]) == ("#span=1y&from=2014-01", 1)
    assert released["snap"]["wraps"] == ["win-1y-2014-01"]
    assert (state["back to the latest"]["hash"], state["back to the latest"]["writes"]) == ("#span=1y", 1)
    assert (state["latest button"]["hash"], state["latest button"]["writes"]) == ("#span=1y", 1)
    assert state["the latest start in the hash"]["snap"] == state["start on the latest year"]["snap"]
    assert state["hostile start"]["snap"]["wraps"] == ["max"] and state["hostile start"]["writes"] == 0


STARTS = ["2014-01", "2014-02", "2014-03", "2014-04"]  # the last is the latest year
LABELS = window_labels(STARTS)
STARTS_5Y = ["2014-01", "2015-01", "2016-01", "2016-08"]  # yearly steps, then a shorter last step to the latest
LABELS_5Y = window_labels(STARTS_5Y, 60)
GROUPS = [
    {"span": "1y", "months": 12, "labels": LABELS},
    {"span": "5y", "months": 60, "labels": LABELS_5Y},
]
SERIES_KEYS = list(chart.CONTEXT_TEXT)[:2]
SPAN_ROWS = [["max", 0], ["10y", 120], ["5y", 60], ["1y", 12]]

HARNESS = r"""
const fs = require('fs');
const source = fs.readFileSync(process.argv[2], 'utf8');
const cfg = JSON.parse(process.argv[3]);

let stats = null;
function resetStats() { stats = { created: 0, appended: 0, hidden: [], hashWrites: 0, read: 0, valuetext: 0 }; }
resetStats();

function sinkTrap(obj) {
  ['innerHTML', 'outerHTML'].forEach(function (name) {
    Object.defineProperty(obj, name, { get() { return ''; }, set() { throw new Error('markup sink ' + name); } });
  });
  obj.insertAdjacentHTML = function () { throw new Error('markup sink insertAdjacentHTML'); };
}

function el(attrs, extra) {
  const e = Object.assign({
    attrs: Object.assign({}, attrs), hidden: false, disabled: false, listeners: {}, kids: [], textContent: '',
    getAttribute(name) { return Object.prototype.hasOwnProperty.call(this.attrs, name) ? this.attrs[name] : null; },
    setAttribute(name, value) { this.attrs[name] = String(value); },
    addEventListener(type, fn) { (this.listeners[type] = this.listeners[type] || []).push(fn); },
    appendChild(k) { stats.appended += 1; this.kids.push(k); },
    querySelectorAll(sel) {
      if (sel === 'div.ctx') { return this.kids.filter(function (k) { return k.kind === 'layer'; }); }
      if (sel === '[data-series]') { return this.kids.filter(function (k) { return k.kind === 'layer' || k.kind === 'legend'; }); }
      return [];
    },
    querySelector(sel) { return sel === 'svg' ? this.kids.filter(function (k) { return k.tag === 'svg'; })[0] || null : null; },
    getBoundingClientRect() { return { left: 0, width: 720 }; },
  }, extra || {});
  sinkTrap(e);
  return e;
}

function track(e, kind, key) {
  let v = e.hidden;
  Object.defineProperty(e, 'hidden', {
    get() { return v; }, set(x) { v = x; stats.hidden.push({ kind, key }); }, enumerable: true, configurable: true,
  });
}

function trackText(e) {
  let v = e.textContent;
  Object.defineProperty(e, 'textContent', {
    get() { return v; }, set(x) { v = String(x); stats.read += 1; }, enumerable: true, configurable: true,
  });
  const inner = e.setAttribute;
  e.setAttribute = function (name, value) {
    if (name === 'aria-valuetext') { stats.valuetext += 1; }
    inner.call(this, name, value);
  };
}

function build() {
  const dom = { wraps: [], spanButtons: [], ctxButtons: [], series: [], groups: [] };
  const specs = [];
  cfg.groups.forEach(function (g) {
    g.labels.slice(0, -1).forEach(function (label) {
      const s = label.slice(0, 7);
      specs.push({ key: 'win-' + g.span + '-' + s, span: g.span, months: String(g.months), from: s });
    });
  });
  cfg.spans.forEach(function (row) { specs.push({ key: row[0], span: row[0], months: String(row[1]) }); });
  specs.forEach(function (spec) {
    const attrs = { 'data-span': spec.span, 'data-months': spec.months };
    if (spec.from) { attrs['data-from'] = spec.from; }
    const wrap = el(attrs);
    wrap.key = spec.key;
    wrap.kids.push(el({}, { tag: 'svg' }));
    (cfg.series[spec.key] || []).forEach(function (s) {
      const layer = el({ 'data-series': s }, { tag: 'div', hidden: true, wrapper: wrap, kind: 'layer' });
      const legend = el({ 'data-series': s }, { tag: 'p', hidden: true, wrapper: wrap, kind: 'legend' });
      wrap.kids.push(layer, legend);
      dom.series.push(layer, legend);
      track(layer, 'layer', spec.key);
      track(legend, 'layer', spec.key);
    });
    wrap.hidden = spec.key !== 'max';
    track(wrap, 'wrap', spec.key);
    dom.wraps.push(wrap);
  });
  cfg.spans.forEach(function (row) {
    dom.spanButtons.push(el({ 'data-span': row[0], 'aria-pressed': row[0] === 'max' ? 'true' : 'false' }, { key: row[0] }));
  });
  if (cfg.ctx) {
    ['none'].concat(cfg.ctxKeys).forEach(function (key) {
      dom.ctxButtons.push(el({ 'data-ctx': key, 'aria-pressed': key === 'none' ? 'true' : 'false' }, { key }));
    });
    dom.note = el({}, { hidden: true });
  }
  cfg.groups.forEach(function (g) {
    const last = g.labels.length - 1;
    const range = el({}, { value: String(last) });
    const read = el({}, { textContent: g.labels[last] });
    const latest = el({}, { disabled: true });
    const note = el({}, { hidden: true });
    const group = el({ 'data-span': g.span, 'data-windows': g.labels.join(',') }, { hidden: true });
    const parts = { 'input': range, '.shift-read': read, 'button': latest, '.shift-note': note };
    group.querySelector = function (sel) { return Object.prototype.hasOwnProperty.call(parts, sel) ? parts[sel] : null; };
    trackText(read);
    trackText(range);
    dom.groups.push({ span: g.span, group, range, read, latest, note });
  });
  dom.readout = el({});
  dom.hover = el({});
  return dom;
}

function snapshot(dom) {
  const visible = dom.series.filter(function (e) { return !e.hidden && !e.wrapper.hidden; })
    .map(function (e) { return e.kind + ':' + e.wrapper.key + ':' + e.attrs['data-series']; });
  const groups = {};
  dom.groups.forEach(function (g) {
    groups[g.span] = {
      hidden: g.group.hidden, value: g.range.value, read: g.read.textContent,
      valuetext: g.range.getAttribute('aria-valuetext'), latest: g.latest.disabled,
      noteHidden: g.note.hidden,
    };
  });
  return {
    wraps: dom.wraps.filter(function (w) { return !w.hidden; }).map(function (w) { return w.key; }),
    pressedSpan: dom.spanButtons.filter(function (b) { return b.attrs['aria-pressed'] === 'true'; }).map(function (b) { return b.key; }),
    visible: visible,
    pressedCtx: dom.ctxButtons.filter(function (b) { return b.attrs['aria-pressed'] === 'true'; }).map(function (b) { return b.key; }),
    disabled: dom.ctxButtons.filter(function (b) { return b.disabled; }).map(function (b) { return b.key; }),
    noteHidden: dom.note ? dom.note.hidden : true,
    groups: groups,
  };
}

function start(hash, fetchPoints) {
  resetStats();
  const dom = build();
  const windowListeners = {};
  const timers = [];
  const loc = {
    value: hash, writes: 0, reloads: 0,
    get hash() { return this.value; },
    set hash(v) { this.writes += 1; stats.hashWrites += 1; this.value = String(v).charAt(0) === '#' ? String(v) : '#' + String(v); },
    reload() { this.reloads += 1; },
  };
  const ids = { readout: dom.readout, hover: dom.hover, 'ctx-note': dom.note || null };
  const document = {
    getElementById(id) { return ids[id] || null; },
    querySelectorAll(sel) {
      if (sel === 'div.span') { return dom.wraps; }
      if (sel === 'div.shift') { return dom.groups.map(function (g) { return g.group; }); }
      if (sel === '#spans button') { return dom.spanButtons; }
      if (sel === '#overlays button') { return dom.ctxButtons; }
      return [];
    },
    querySelector() { return null; },
    createElement() { stats.created += 1; return el({}); },
    write() { throw new Error('markup sink document.write'); },
  };
  const win = {
    addEventListener(type, fn) { (windowListeners[type] = windowListeners[type] || []).push(fn); },
    setTimeout(fn, ms) { timers.push({ fn, ms }); return 1; },
  };
  const fetchStub = function () {
    if (!fetchPoints) { return new Promise(function () {}); }
    return Promise.resolve({ json() { return { points: fetchPoints }; } });
  };
  new Function('document', 'window', 'location', 'fetch', source)(document, win, loc, fetchStub);
  const fire = function (target, type) { (target.listeners[type] || []).forEach(function (fn) { fn(); }); };
  const groupOf = function (span) { return dom.groups.filter(function (g) { return g.span === span; })[0]; };
  return {
    dom, loc, timers,
    exec(op) {
      resetStats();
      if (op.op === 'input') { const g = groupOf(op.span); g.range.value = String(op.position); fire(g.range, 'input'); }
      if (op.op === 'change') { fire(groupOf(op.span).range, 'change'); }
      if (op.op === 'latest') { fire(groupOf(op.span).latest, 'click'); }
      if (op.op === 'spanbtn') { fire(dom.spanButtons.filter(function (b) { return b.key === op.key; })[0], 'click'); }
      if (op.op === 'ctxbtn') { fire(dom.ctxButtons[op.index], 'click'); }
      if (op.op === 'hashchange') { (windowListeners.hashchange || []).forEach(function (fn) { fn(); }); }
      if (op.op === 'sethash') { loc.value = op.hash; }
      return { created: stats.created, appended: stats.appended, hidden: stats.hidden.slice(), hashWrites: stats.hashWrites,
        read: stats.read, valuetext: stats.valuetext };
    },
  };
}

const out = {};
for (const sc of cfg.scenarios) {
  const run = start(sc.hash);
  const events = (sc.ops || []).map(function (op) { return run.exec(op); });
  out[sc.name] = { snap: snapshot(run.dom), hash: run.loc.value, writes: run.loc.writes, events: events };
}

for (const hash of cfg.reloads || []) {
  const a = start(hash);
  const before = snapshot(a.dom);
  const timer = a.timers[0];
  timer.fn();
  out['reload ' + hash] = {
    delay: timer.ms, timers: a.timers.length, reloads: a.loc.reloads, hash: a.loc.hash,
    same: JSON.stringify(snapshot(start(a.loc.hash).dom)) === JSON.stringify(before), snapshot: before,
  };
}

(async function () {
  if (cfg.hover) {
    const pts = cfg.hover.map(function (p) { return { ref_period: p, display: 'd', band: 'b', backtest: true }; });
    const a = start('', pts);
    await new Promise(function (resolve) { setTimeout(resolve, 0); });
    out.hover = {};
    a.dom.wraps.forEach(function (w) {
      const chart = w.kids[0];
      const moves = chart.listeners.mousemove || [];
      out.hover[w.key] = moves.length === 0 ? null : [48, 696].map(function (x) {
        moves[0]({ clientX: x });
        return a.dom.hover.textContent;
      });
    });
    out.hover.lines = a.dom.readout.kids.length;
  }
  console.log(JSON.stringify(out));
})();
"""


def hostile_hashes() -> list[str]:
    key = SERIES_KEYS[0]
    return [
        "",
        "#span=1y",
        "#span=1y&from=2014-01",
        "#span=1y&from=2014-04",
        "#span=1y&from=<img src=x>",
        "#span=1y&from=2014-01<script>",
        "#span=max&from=2014-01",
        "#span=10y&from=2014-01",
        "#span=1y&from=2013-12",
        "#span=1y&from=2014-05",
        "#span=1y&from=",
        "#span=1y&from=2014-01&",
        "#span=1y&from=2014-01&from=2014-02",
        "#span=1y&from=2014-01&from=2014-01",
        f"#span=1y&ctx={key}&from=2014-01",
        f"#span=1y&from=2014-01&ctx={key}",
        "#span=1y&from=2014-01&ctx=none&x=1",
        "#span=1y&x=2014-01",
        "#from=2014-01",
        "#span=1y&from=2014-01&ctx=<img src=x>",
        "#span=bogus&from=2014-01",
    ]


def run_node(folder: Path, with_ctx: bool, script: str | None = None, **cfg_parts) -> dict:
    """Run the shift script once under the stub DOM and return the scenario outputs (by default the generated one)."""
    source, harness = folder / "page.js", folder / "harness.js"
    source.write_text(script or script_body(chart._script("n", context=with_ctx, shift=True)), encoding="utf-8")
    harness.write_text(HARNESS, encoding="utf-8")
    cfg = {
        "groups": GROUPS,
        "spans": SPAN_ROWS,
        "ctx": with_ctx,
        "ctxKeys": SERIES_KEYS,
        "series": {},
        "scenarios": [],
    } | cfg_parts
    done = subprocess.run([NODE, str(harness), str(source), json.dumps(cfg)], capture_output=True, text=True, timeout=60)
    assert done.returncode == 0, done.stderr
    return json.loads(done.stdout)


def hash_scenarios(hashes: list[str]) -> list[dict]:
    return [{"name": "hash " + h, "hash": h} for h in hashes]


def drag(span: str, positions: list[int]) -> list[dict]:
    return [{"op": "input", "span": span, "position": p} for p in positions]


def scenario(name: str, hash_text: str, *ops: dict) -> dict:
    return {"name": name, "hash": hash_text, "ops": list(ops)}


HOVER_PERIODS = months_from(154)
RELOAD_HASHES = [
    "#span=1y&from=2014-02",
    "#span=1y",
    "#span=1y&from=2013-12",
    "#span=5y&from=2015-01",
    "#span=5y",
    "#span=5y&from=2014-02",
]
LAST = len(STARTS) - 1


def release_scenarios(with_ctx: bool) -> list[dict]:
    key = SERIES_KEYS[0]
    release = {"op": "change", "span": "1y"}
    always = [
        scenario("release at a start", "#span=1y", *drag("1y", [0]), release),
        scenario("release at the latest start", "#span=1y&from=2014-02", *drag("1y", [LAST]), release),
        scenario("latest button", "#span=1y&from=2014-02", {"op": "latest", "span": "1y"}),
        scenario("span click from a shifted window", "#span=1y&from=2014-02", {"op": "spanbtn", "key": "5y"}),
        scenario("span click from the default", "", {"op": "spanbtn", "key": "1y"}),
        scenario(
            "hashchange to a shifted window", "", {"op": "sethash", "hash": "#span=1y&from=2014-02"}, {"op": "hashchange"}
        ),
        scenario(
            "hashchange back to the latest year",
            "#span=1y&from=2014-02",
            {"op": "sethash", "hash": "#span=1y"},
            {"op": "hashchange"},
        ),
        scenario(
            "drag then release then hashchange",
            "#span=1y",
            *drag("1y", [0, 1, 2]),
            {"op": "change", "span": "1y"},
            {"op": "hashchange"},
        ),
        scenario("twenty input events", "#span=1y", *drag("1y", [i % (LAST + 1) for i in range(20)])),
    ]
    if not with_ctx:
        return always
    return [
        *always,
        scenario("release with a series", f"#span=1y&ctx={key}", *drag("1y", [1]), release),
        scenario("overlay click keeps the start", "#span=1y&from=2014-02", {"op": "ctxbtn", "index": 1}),
        scenario("span click keeps the series", f"#span=1y&from=2014-02&ctx={key}", {"op": "spanbtn", "key": "5y"}),
        scenario("latest keeps the series", f"#span=1y&from=2014-02&ctx={key}", {"op": "latest", "span": "1y"}),
        scenario("release keeps the series", f"#span=1y&from=2014-03&ctx={key}", *drag("1y", [1]), release),
    ]


def five_scenarios(with_ctx: bool) -> list[dict]:
    key = SERIES_KEYS[0]
    release = {"op": "change", "span": "5y"}
    hashes = [
        "#span=5y",
        "#span=5y&from=2015-01",
        "#span=5y&from=2016-08",
        "#span=5y&from=2014-02",
        "#span=10y&from=2015-01",
        "#span=max&from=2015-01",
        "#span=1y&from=2015-01",
        "#span=5y&from=2015-01&from=2016-01",
        "#span=5y&from=2015-01&x=1",
        "#span=5y&from=2014-01&",
        "#span=5y&from=2015-01&ctx=<img src=x>",
        f"#span=5y&ctx={key}&from=2015-01",
        f"#span=5y&from=2015-01&ctx={key}",
    ]
    always = [
        *hash_scenarios(hashes),
        scenario("five span click from a shifted window", "#span=5y&from=2015-01", {"op": "spanbtn", "key": "1y"}),
        scenario("five latest button", "#span=5y&from=2015-01", {"op": "latest", "span": "5y"}),
        scenario("five release at a start", "#span=5y", *drag("5y", [0]), release),
        scenario("five release at the latest start", "#span=5y&from=2015-01", *drag("5y", [3]), release),
        scenario("five twenty input events", "#span=5y", *drag("5y", [i % 4 for i in range(20)])),
    ]
    if not with_ctx:
        return always
    return [
        *always,
        scenario("five overlay click keeps the start", "#span=5y&from=2015-01", {"op": "ctxbtn", "index": 1}),
        scenario("five span click keeps the series", f"#span=5y&from=2015-01&ctx={key}", {"op": "spanbtn", "key": "max"}),
        scenario("five latest keeps the series", f"#span=5y&from=2015-01&ctx={key}", {"op": "latest", "span": "5y"}),
        scenario("five release keeps the series", f"#span=5y&from=2016-01&ctx={key}", *drag("5y", [1]), release),
    ]


@pytest.fixture(scope="module", params=["noctx", "ctx"])
def node_state(request, tmp_path_factory):
    if NODE is None:
        pytest.skip("node is not installed")
    with_ctx = request.param == "ctx"
    wrappers = [
        "max",
        "10y",
        "5y",
        "1y",
        *["win-1y-" + start for start in STARTS[:-1]],
        *["win-5y-" + start for start in STARTS_5Y[:-1]],
    ]
    series = {key: SERIES_KEYS for key in wrappers} if with_ctx else {}
    state = run_node(
        tmp_path_factory.mktemp("node-run"),
        with_ctx,
        series=series,
        scenarios=hash_scenarios(hostile_hashes()) + release_scenarios(with_ctx) + five_scenarios(with_ctx),
        reloads=RELOAD_HASHES,
        hover=HOVER_PERIODS,
    )
    return with_ctx, state


def group_state(span: str = "1y", **kwargs) -> dict:
    """The stub state of a group when its span is not in view (hidden, at the latest position)."""
    labels = LABELS if span == "1y" else LABELS_5Y
    base = {
        "hidden": True,
        "value": str(len(labels) - 1),
        "read": labels[-1],
        "valuetext": None,
        "latest": True,
        "noteHidden": True,
    }
    return base | kwargs


def snap(with_ctx: bool, **kwargs):
    one = group_state("1y", **kwargs.pop("group", {}))
    five = group_state("5y", **kwargs.pop("group5", {}))
    base = {
        "wraps": ["max"],
        "pressedSpan": ["max"],
        "visible": [],
        "pressedCtx": ["none"] if with_ctx else [],
        "disabled": [],
        "noteHidden": True,
        "groups": {"1y": one, "5y": five},
    }
    base.update(kwargs)
    return base


def at_position(p: int, span: str = "1y") -> dict:
    """The group state when the window of position ``p`` is in view."""
    labels = LABELS if span == "1y" else LABELS_5Y
    last = p == len(labels) - 1
    return {
        "hidden": False,
        "value": str(p),
        "read": labels[p],
        "valuetext": labels[p],
        "latest": last,
        "noteHidden": last,
    }


def test_the_empty_hash_shows_max_with_the_shift_group_hidden(node_state):
    with_ctx, state = node_state
    assert state["hash "]["snap"] == snap(with_ctx)


def test_the_latest_year_shows_the_group_at_the_last_position_and_no_note(node_state):
    with_ctx, state = node_state
    expected = snap(with_ctx, wraps=["1y"], pressedSpan=["1y"], group=at_position(LAST))
    assert state["hash #span=1y"]["snap"] == expected
    assert state["hash #span=1y&from=2014-04"]["snap"] == expected  # the latest start means no from
    assert expected["groups"]["1y"]["latest"] is True and expected["groups"]["1y"]["noteHidden"] is True


def test_a_shifted_window_is_shown_alone_with_its_read_out_and_fixed_note(node_state):
    with_ctx, state = node_state
    shown = state["hash #span=1y&from=2014-01"]["snap"]
    assert shown == snap(with_ctx, wraps=["win-1y-2014-01"], pressedSpan=["1y"], group=at_position(0))
    group = shown["groups"]["1y"]
    assert group["read"] == group["valuetext"] == "2014-01 to 2014-12"
    assert group["latest"] is False and group["noteHidden"] is False
    note = chart.SHIFT_SPANS[0].note
    assert "a view of stored history" in note
    for word in ("forecast", "predict", "expect"):
        assert word not in note.lower()


def test_every_hostile_or_unknown_hash_resets_the_whole_state_to_max_and_none(node_state):
    with_ctx, state = node_state
    hostile = [
        "#span=1y&from=<img src=x>",
        "#span=1y&from=2014-01<script>",
        "#span=max&from=2014-01",
        "#span=10y&from=2014-01",
        "#span=1y&from=2013-12",
        "#span=1y&from=2014-05",
        "#span=1y&from=",
        "#span=1y&from=2014-01&",
        "#span=1y&from=2014-01&from=2014-02",
        "#span=1y&from=2014-01&from=2014-01",
        f"#span=1y&ctx={SERIES_KEYS[0]}&from=2014-01",
        "#span=1y&from=2014-01&ctx=none&x=1",
        "#span=1y&x=2014-01",
        "#from=2014-01",
        "#span=1y&from=2014-01&ctx=<img src=x>",
        "#span=bogus&from=2014-01",
    ]
    for hash_text in hostile:
        run = state["hash " + hash_text]
        assert run["snap"] == snap(with_ctx), hash_text
        assert run["writes"] == 0 and run["hash"] == hash_text  # the hash is never rewritten


def test_the_series_part_is_accepted_after_the_start_only_when_overlay_buttons_exist(node_state):
    with_ctx, state = node_state
    shown = state[f"hash #span=1y&from=2014-01&ctx={SERIES_KEYS[0]}"]["snap"]
    if with_ctx:
        assert shown["wraps"] == ["win-1y-2014-01"] and shown["pressedCtx"] == [SERIES_KEYS[0]]
    else:
        assert shown == snap(with_ctx)


def test_the_release_and_the_buttons_write_the_whole_state_and_never_the_latest_start(node_state):
    _with_ctx, state = node_state
    result = {
        name: (run["hash"], run["writes"])
        for name, run in state.items()
        if not name.startswith(("hash ", "reload ")) and name != "hover"
    }
    assert result["release at a start"] == ("#span=1y&from=2014-01", 1)
    assert result["release at the latest start"] == ("#span=1y", 1)
    assert result["latest button"] == ("#span=1y", 1)
    assert result["span click from a shifted window"] == ("#span=5y", 1)
    assert result["span click from the default"] == ("#span=1y", 1)


def test_hashchange_applies_a_shifted_window_and_the_way_back(node_state):
    with_ctx, state = node_state
    shifted = state["hashchange to a shifted window"]["snap"]
    assert shifted["wraps"] == ["win-1y-2014-02"] and shifted["groups"]["1y"] == at_position(1)
    assert state["hashchange back to the latest year"]["snap"] == snap(
        with_ctx, wraps=["1y"], pressedSpan=["1y"], group=at_position(LAST)
    )


def test_a_five_year_hash_shows_its_own_group_alone_and_a_shifted_start_shows_only_that_window(node_state):
    with_ctx, state = node_state
    latest = state["hash #span=5y"]["snap"]
    assert latest == snap(with_ctx, wraps=["5y"], pressedSpan=["5y"], group5=at_position(3, "5y"))
    assert latest["groups"]["1y"]["hidden"] is True and latest["groups"]["5y"]["hidden"] is False
    assert state["hash #span=5y&from=2016-08"]["snap"] == latest  # the latest start means no from
    shifted = state["hash #span=5y&from=2015-01"]["snap"]
    assert shifted == snap(with_ctx, wraps=["win-5y-2015-01"], pressedSpan=["5y"], group5=at_position(1, "5y"))
    group = shifted["groups"]["5y"]
    assert group["read"] == group["valuetext"] == LABELS_5Y[1] == "2015-01 to 2019-12"
    assert group["latest"] is False and group["noteHidden"] is False
    assert shifted["groups"]["1y"]["hidden"] is True
    assert "not the latest five years" in chart.SHIFT_SPANS[1].note


def test_a_start_that_is_not_a_five_year_start_or_belongs_to_another_span_resets_to_max_and_none(node_state):
    with_ctx, state = node_state
    key = SERIES_KEYS[0]
    for hash_text in (
        "#span=5y&from=2014-02",
        "#span=10y&from=2015-01",
        "#span=max&from=2015-01",
        "#span=1y&from=2015-01",
        "#span=5y&from=2015-01&from=2016-01",
        "#span=5y&from=2015-01&x=1",
        "#span=5y&from=2014-01&",
        "#span=5y&from=2015-01&ctx=<img src=x>",
        f"#span=5y&ctx={key}&from=2015-01",
    ):
        run = state["hash " + hash_text]
        assert run["snap"] == snap(with_ctx), hash_text
        assert run["writes"] == 0 and run["hash"] == hash_text
    assert state["hash #span=1y&from=2014-01"]["snap"]["wraps"] == ["win-1y-2014-01"]  # a 1y start is valid for 1y


def test_the_five_year_buttons_write_the_whole_state(node_state):
    with_ctx, state = node_state
    pairs = {name: (run["hash"], run["writes"]) for name, run in state.items() if name.startswith("five ")}
    assert pairs["five span click from a shifted window"] == ("#span=1y", 1)
    assert pairs["five latest button"] == ("#span=5y", 1)
    assert pairs["five release at a start"] == ("#span=5y&from=2014-01", 1)
    assert pairs["five release at the latest start"] == ("#span=5y", 1)
    if with_ctx:
        key = SERIES_KEYS[0]
        assert pairs["five overlay click keeps the start"] == (f"#span=5y&from=2015-01&ctx={key}", 1)
        assert pairs["five span click keeps the series"] == (f"#span=max&ctx={key}", 1)
        assert pairs["five latest keeps the series"] == (f"#span=5y&ctx={key}", 1)
        assert pairs["five release keeps the series"] == (f"#span=5y&from=2015-01&ctx={key}", 1)
        shown = state[f"hash #span=5y&from=2015-01&ctx={key}"]["snap"]
        assert shown["wraps"] == ["win-5y-2015-01"] and shown["pressedCtx"] == [key]
        assert shown["visible"] == [f"layer:win-5y-2015-01:{key}", f"legend:win-5y-2015-01:{key}"]


def test_a_five_year_drag_only_toggles_and_leaves_the_other_group_hidden(node_state):
    with_ctx, state = node_state
    run = state["five twenty input events"]
    assert len(run["events"]) == 20 and run["writes"] == 0 and run["hash"] == "#span=5y"
    for event in run["events"]:
        assert event["created"] == 0 and event["appended"] == 0 and event["hashWrites"] == 0
        assert event["read"] == 1 and event["valuetext"] == 1
        assert len([w for w in event["hidden"] if w["kind"] == "wrap"]) <= 2
        layers = [w["key"] for w in event["hidden"] if w["kind"] == "layer"]
        assert all(key == "5y" or key.startswith("win-5y-") for key in layers)
        assert with_ctx or layers == []
    assert run["snap"]["wraps"] == ["5y"] and run["snap"]["groups"]["5y"] == at_position(3, "5y")
    assert run["snap"]["groups"]["1y"]["hidden"] is True


def test_the_reload_keeps_a_shifted_five_year_window_and_an_unknown_start_resets(node_state):
    with_ctx, state = node_state
    shifted = state["reload #span=5y&from=2015-01"]
    assert shifted["delay"] == chart.RELOAD_MS and shifted["timers"] == 1 and shifted["reloads"] == 1
    assert shifted["same"] is True and shifted["hash"] == "#span=5y&from=2015-01"
    assert shifted["snapshot"]["wraps"] == ["win-5y-2015-01"] and shifted["snapshot"]["groups"]["5y"] == at_position(1, "5y")
    latest = state["reload #span=5y"]
    assert latest["same"] is True and latest["hash"] == "#span=5y" and latest["snapshot"]["wraps"] == ["5y"]
    unknown = state["reload #span=5y&from=2014-02"]
    assert unknown["reloads"] == 1 and unknown["hash"] == "#span=5y&from=2014-02" and unknown["snapshot"] == snap(with_ctx)


def test_no_shift_string_uses_forecasting_wording(page154):
    markup = "".join("".join(parts) for parts in GROUP.findall(page154))
    for spec in chart.SHIFT_SPANS:
        for text in (spec.note, spec.caption, spec.latest, spec.name):
            assert text in markup or text == spec.name
            for word in ("forecast", "predict", "expect"):
                assert word not in text.lower()
    assert "a view of stored history" in markup and markup.count("Shifted window: a view of stored history, not the latest") == 2


def test_the_overlay_buttons_keep_the_start_and_the_series_survives_every_move(node_state):
    with_ctx, state = node_state
    if not with_ctx:
        pytest.skip("overlay buttons exist only in the context variant")
    key = SERIES_KEYS[0]
    assert state["overlay click keeps the start"]["hash"] == f"#span=1y&from=2014-02&ctx={SERIES_KEYS[0]}"
    assert state["span click keeps the series"]["hash"] == f"#span=5y&ctx={key}"
    assert state["latest keeps the series"]["hash"] == f"#span=1y&ctx={key}"
    assert state["release keeps the series"]["hash"] == f"#span=1y&from=2014-02&ctx={key}"
    assert state["release with a series"]["hash"] == f"#span=1y&from=2014-02&ctx={key}"
    assert all(state[name]["writes"] == 1 for name in ("overlay click keeps the start", "release keeps the series"))


def test_a_drag_only_toggles_which_prerendered_window_is_hidden(node_state):
    with_ctx, state = node_state
    run = state["twenty input events"]
    assert len(run["events"]) == 20
    assert run["writes"] == 0 and run["hash"] == "#span=1y"  # nothing is written until the release
    for event in run["events"]:
        assert event["created"] == 0 and event["appended"] == 0 and event["hashWrites"] == 0
        assert event["read"] == 1 and event["valuetext"] == 1  # one read-out write and one aria-valuetext write
        wraps = [w for w in event["hidden"] if w["kind"] == "wrap"]
        assert len(wraps) <= 2
        layers = [w for w in event["hidden"] if w["kind"] == "layer"]
        if not with_ctx:
            assert layers == []
    # the 20 events move the range over positions 0 to 3 and back: the last one is position (19 % 4) = 3
    assert run["snap"]["wraps"] == ["1y"] and run["snap"]["groups"]["1y"] == at_position(LAST)


def test_a_release_writes_the_hash_once_after_the_input_events_and_a_hashchange_changes_nothing(node_state):
    _with_ctx, state = node_state
    run = state["drag then release then hashchange"]
    events = run["events"]
    assert [e["hashWrites"] for e in events] == [0, 0, 0, 1, 0]  # three inputs, the release, the hashchange
    assert run["hash"] == "#span=1y&from=2014-03"
    assert run["snap"]["groups"]["1y"] == at_position(2) and run["snap"]["wraps"] == ["win-1y-2014-03"]
    assert events[3]["hidden"] == []  # the release only writes the hash
    assert [w for w in events[4]["hidden"] if w["kind"] == "wrap"] == []  # the window in view is already the one


# =============================================================================================================
# The overlay in every window, all offsets, hash state with layers, reload, hover, hostile cases, budget, pins
# =============================================================================================================

LAYER = re.compile(r'<div class="ctx" data-series="([^"]+)" hidden>\n(<svg .*?</svg>)\n</div>', re.DOTALL)
LEGEND = re.compile(r'<p class="ctx-legend" data-series="([^"]+)" hidden>(.*?)</p>', re.DOTALL)
KEYS = list(chart.CONTEXT_TEXT)


def layers_of(body: str) -> dict[str, str]:
    return {key: layer for key, layer in LAYER.findall(body)}


def legends_of(body: str) -> dict[str, str]:
    return {key: text for key, text in LEGEND.findall(body)}


def polylines(layer: str) -> list[list[tuple[str, str]]]:
    return [
        [tuple(pair.split(",")) for pair in points.split()]  # type: ignore[misc]
        for points in re.findall(r'<polyline class="ctx-line" points="([^"]*)"', layer)
    ]


def formula_x(i: int, n: int) -> str:
    left, right = float(svg.LEFT), float(svg.WIDTH - svg.RIGHT)
    value = (left + right) / 2.0 if n == 1 else left + i * (right - left) / (n - 1)
    return f"{value:.2f}"


def expected_line(periods: list[str], series):
    """``([(x, y)], first period, last period)`` of the rebased line, written out from the formulas of K174."""
    levels = {p.ref_period: p.value for p in series.points}
    inside = [(i, p) for i, p in enumerate(periods) if p in levels]
    base = levels[inside[0][1]]
    values = [levels[p] / base * 100.0 for _i, p in inside]
    lo, hi = min(values), max(values)
    pairs = [
        (formula_x(i, len(periods)), f"{204 - (v - lo) / (hi - lo) * 168:.2f}")
        for (i, _p), v in zip(inside, values, strict=True)
    ]
    return pairs, inside[0][1], inside[-1][1]


def direct_points(history) -> list[svg.ChartPoint]:
    return chart_points(history)


def direct_body(points, periods, offset, context, months: int = 12) -> str:
    """The window body from direct calls of the three public functions over ``points[offset:offset + months]``."""
    shown = periods[offset : offset + months]
    parts = [svg.render_svg(points[offset : offset + months], edges=EDGES, names=NAMES, standing_line="S").rstrip("\n")]
    overlay = chart.overlay_svg(shown)
    if overlay:
        parts.append(overlay)
    for record in chart.context_layers(shown, context):
        parts += [record.layer, record.legend]
    return "\n".join(parts)


FIVE_OFFSETS_154 = [0, 12, 24, 36, 48, 60, 72, 84]  # the 5y starts of 154 months: a step of 12 from the first month


@pytest.fixture(scope="module")
def page154() -> str:
    return render(154, context=two_series())


@pytest.fixture(scope="module")
def page154_five() -> str:
    return render(154, context=five_series())


def test_every_window_of_a_154_month_history_equals_the_direct_calls(page154):
    history = fake_history(154)
    points = direct_points(history)
    periods = [p.ref_period for p in points]
    context_series = two_series()
    windows = windows_of(page154)
    assert len(windows) == 142
    seen = {key: 0 for key in KEYS}
    for offset, (month, start, body) in enumerate(windows):
        assert (month, start) == (periods[offset], periods[offset])
        assert body == direct_body(points, periods, offset, context_series), offset
        for key in layers_of(body):
            seen[key] += 1
    assert seen[KEYS[1]] == 142 and 0 < seen[KEYS[0]] < 142
    five = windows_of(page154, "5y")
    assert [month for month, _s, _b in five] == [periods[o] for o in FIVE_OFFSETS_154]
    for offset, (month, start, body) in zip(FIVE_OFFSETS_154, five, strict=True):
        assert (month, start) == (periods[offset], periods[offset])
        assert body == direct_body(points, periods, offset, context_series, 60), offset


def test_sample_windows_match_the_formulas_with_the_overlay_rebased_at_their_first_month_with_a_value(page154):
    context_series = {s.key: s for s in two_series()}
    periods = months_from(154)
    windows = windows_of(page154)
    for offset in (0, 70, 141):
        shown = periods[offset : offset + 12]
        body = windows[offset][2]
        layers, legends = layers_of(body), legends_of(body)
        assert list(layers) == list(legends)
        for key, series in context_series.items():
            levels = {p.ref_period for p in series.points}
            inside = [p for p in shown if p in levels]
            if len(inside) < 2:
                assert key not in layers
                continue
            pairs, first, last = expected_line(shown, series)
            (line,) = polylines(layers[key])
            assert line == pairs
            assert f"rebased to 100 at {first}," in legends[key]
            assert first == inside[0] and last == inside[-1]
    # the first window holds no month of the first series, and the rising ramps run from the bottom to the top
    assert KEYS[0] not in layers_of(windows[0][2])
    (line,) = polylines(layers_of(windows[0][2])[KEYS[1]])
    assert line[0][1] == "204.00" and line[-1][1] == "36.00"
    assert KEYS[0] in layers_of(windows[70][2])


def test_a_series_that_starts_or_ends_inside_a_window_says_so_with_the_fixed_sentences():
    key = KEYS[1]
    series = ramp(months_from(60, 2016, 9), key=key)  # 2016-09 to 2021-08
    periods = months_from(154)
    text = render(154, context=[series, ramp(months_from(156, 2013, 12), key=KEYS[0])])
    windows = windows_of(text)
    start = periods.index("2016-06")  # the window 2016-06 to 2017-05 starts before the line
    legend = legends_of(windows[start][2])[key]
    assert "rebased to 100 at 2016-09, on its own right-hand scale." in legend
    assert " The chart starts earlier than the line: no earlier month of this series is stored." in legend
    (line,) = polylines(layers_of(windows[start][2])[key])
    assert line[0][0] == formula_x(3, 12)
    end = periods.index("2020-10")  # the window 2020-10 to 2021-09 ends after the line (last month 2021-08)
    legend = legends_of(windows[end][2])[key]
    assert " The line ends at 2021-08: no later month of this series is stored." in legend
    assert "The chart starts earlier" not in legend


def test_a_series_with_one_month_in_a_window_has_no_layer_there_and_the_others_stay():
    thin = ramp(months_from(13, 2013, 1), key=KEYS[1])  # 2013-01 to 2014-01: one month in the first window
    full = ramp(months_from(156, 2013, 12), key=KEYS[0])
    windows = windows_of(render(40, context=[thin, full]))
    assert KEYS[1] not in layers_of(windows[0][2])
    assert all(list(layers_of(body)) == [KEYS[0]] for _m, _s, body in windows)


def test_a_series_whose_months_lie_outside_every_window_gives_no_layer_and_the_plain_page():
    outside = ramp(months_from(30, 1990, 1), key=KEYS[0])
    assert render(154, context=[outside]) == render(154)
    assert render(154, context=[ramp(months_from(40, 2000, 1), key=KEYS[0])]) == render(154)


def test_the_overlay_buttons_are_those_of_the_spans_and_no_window_holds_a_button(page154):
    assert re.findall(r'data-ctx="([^"]*)"', page154) == ["none", *SERIES_KEYS]
    assert "<button" not in windows_block(page154) and "<select" not in windows_block(page154)


def test_only_the_one_year_and_five_year_spans_have_windows_and_max_is_the_renderer_output_over_every_point(page154):
    assert page154.count('data-from="') == 142 + 8
    wrapper_tags = re.findall(r'<div class="span[^"]*"[^>]*>', page154)
    assert len(wrapper_tags) == 142 + 8 + 4
    for tag in wrapper_tags:
        assert ("data-from=" in tag) is ('class="span win"' in tag)
        if "data-from=" in tag:
            assert ('data-span="1y"' in tag and 'data-months="12"' in tag) or (
                'data-span="5y"' in tag and 'data-months="60"' in tag
            )
    for key in ("max", "10y"):
        assert f'<div class="span" id="span-{key}"' in page154 and f'id="win-{key}-' not in page154
    points = direct_points(fake_history(154))
    expected = svg.render_svg(points, edges=EDGES, names=NAMES, standing_line="S").rstrip("\n")
    assert first_svg(wrapper_bodies(page154)["max"]) == expected


def test_the_eight_wrapper_bodies_of_the_130_month_page_are_the_pinned_values_with_and_without_context():
    assert head_wrapper_hashes(render(130)) == HEAD_WRAPPER_HASHES["plain"]
    assert head_wrapper_hashes(render(130, context=two_series())) == HEAD_WRAPPER_HASHES["two"]


def test_the_labels_of_every_window_and_of_the_latest_year_keep_the_monthly_rule(page154):
    bodies = [body for _m, _s, body in windows_of(page154)] + [wrapper_bodies(page154)["1y"]]
    for body in bodies:
        xs = [float(x) for x in re.findall(r'<text class="mark-label" data-month="[^"]*" x="([0-9.]+)"', body)]
        assert len(xs) == 12
        assert all(b - a >= 30.0 for a, b in zip(xs, xs[1:], strict=False))


@pytest.mark.parametrize("count", [13, 130])
def test_strip_removing_the_additions_recovers_the_head_page_with_two_series(count):
    text = render(count, context=two_series())
    assert text != strip_shift(text)
    assert sha(strip_shift(text)) == HEAD_PAGE_HASHES["two"][count]


@pytest.mark.parametrize("count", [13, 130])
def test_a_context_with_nothing_usable_leaves_a_shifted_page_equal_to_the_page_without_context(count):
    months = months_from(count)
    for ctx in ([ramp(months, key="spx")], [ramp(months[:1], key=KEYS[0])], [ramp(months_from(5, 1990, 1), key=KEYS[0])]):
        assert render(count, context=ctx) == render(count)


def test_through_the_store_the_window_holds_the_seeded_layer_and_the_other_wrappers_are_unchanged(db, repo_root):
    outcomes = seed_context(db, bodies={"NASDAQCOM": standard_bodies()["NASDAQCOM"]})
    assert outcomes[1].status == "ok"
    key = KEYS[1]
    operations = long_history_operations(13)
    layered = get(db, repo_root, "/", operations=operations, env={"GLI_CONTEXT": "1"}).text
    plain = get(db, repo_root, "/", operations=operations).text
    ((month, _start, body),) = windows_of(layered)
    assert month == "2014-01"
    assert list(layers_of(body)) == [key]
    (line,) = polylines(layers_of(body)[key])
    assert line[0][1] == "204.00" and line[-1][1] == "36.00" and len(line) == 12
    words = chart.CONTEXT_TEXT[key]
    sentence = (
        f"{words.name}: {words.basis}, rebased to 100 at 2014-01, on its own right-hand scale. "
        f"Context only: not a forecast and not part of the index. Source: {words.source}."
    )
    assert legends_of(body)[key] == f'<span class="ctx-swatch">&#9632;</span> {html_escape(sentence)}'

    def bare(text: str) -> str:
        return re.sub(r"\n{2,}", "\n", LEGEND.sub("", LAYER.sub("", text))).strip("\n")

    for name in ("max", "1y"):
        assert bare(wrapper_bodies(layered)[name]) == wrapper_bodies(plain)[name]
    assert bare(body) == windows_of(plain)[0][2]


def html_escape(text: str) -> str:
    import html

    return html.escape(text, quote=True)


# -- the node runs with layers, the reload and the hover -------------------------------------------------------

K0, K1 = SERIES_KEYS
LAYOUT = {
    "max": [K0, K1],
    "10y": [K0, K1],
    "5y": [K0, K1],
    "1y": [K1],
    "win-1y-2014-01": [K0, K1],
    "win-1y-2014-02": [K1],
    "win-1y-2014-03": [],
}


@pytest.fixture(scope="module")
def node_layers(tmp_path_factory):
    if NODE is None:
        pytest.skip("node is not installed")
    hashes = [
        f"#span=1y&from=2014-01&ctx={K0}",
        f"#span=1y&from=2014-02&ctx={K0}",
        f"#span=1y&from=2014-03&ctx={K1}",
        f"#span=1y&ctx={K1}",
        f"#span=1y&ctx={K0}",
        f"#span=max&from=2014-01&ctx={K0}",
        f"#span=10y&from=2014-01&ctx={K0}",
        f"#span=1y&from=2014-01&ctx={K0}&from=2014-02",
        f"#span=5y&ctx={K0}",
    ]
    return run_node(
        tmp_path_factory.mktemp("node-layers"),
        True,
        series=LAYOUT,
        scenarios=hash_scenarios(hashes)
        + [scenario("layered drag", f"#span=1y&ctx={K1}", *drag("1y", [1, 2, 0]), {"op": "change", "span": "1y"})],
        reloads=[hashes[0], hashes[1], f"#span=1y&from=2012-01&ctx={K0}"],
    )


def test_a_window_shows_only_the_layer_and_legend_of_the_chosen_series(node_layers):
    shown = node_layers[f"hash #span=1y&from=2014-01&ctx={K0}"]["snap"]
    assert shown["wraps"] == ["win-1y-2014-01"]
    assert shown["visible"] == [f"layer:win-1y-2014-01:{K0}", f"legend:win-1y-2014-01:{K0}"]
    assert shown["pressedCtx"] == [K0] and shown["disabled"] == [] and shown["noteHidden"] is True
    assert shown["groups"]["1y"]["value"] == "0" and shown["groups"]["1y"]["noteHidden"] is False
    latest = node_layers[f"hash #span=1y&ctx={K1}"]["snap"]
    assert latest["wraps"] == ["1y"] and latest["visible"] == [f"layer:1y:{K1}", f"legend:1y:{K1}"]
    assert latest["disabled"] == [K0] and latest["groups"]["1y"]["noteHidden"] is True


def test_a_window_without_that_series_disables_its_button_and_shows_the_context_note(node_layers):
    state = node_layers[f"hash #span=1y&from=2014-02&ctx={K0}"]["snap"]
    assert state["wraps"] == ["win-1y-2014-02"] and state["visible"] == []
    assert state["disabled"] == [K0] and state["pressedCtx"] == ["none"] and state["noteHidden"] is False
    empty = node_layers[f"hash #span=1y&from=2014-03&ctx={K1}"]["snap"]
    assert empty["disabled"] == [K0, K1] and empty["noteHidden"] is False and empty["visible"] == []
    latest = node_layers[f"hash #span=1y&ctx={K0}"]["snap"]
    assert latest["noteHidden"] is False and latest["disabled"] == [K0]


def test_with_overlay_buttons_a_drag_event_writes_flags_only_inside_the_newly_shown_window(node_layers):
    run = node_layers["layered drag"]
    first, second, third, release = run["events"]
    assert run["snap"]["wraps"] == ["win-1y-2014-01"]
    assert run["snap"]["visible"] == [f"layer:win-1y-2014-01:{K1}", f"legend:win-1y-2014-01:{K1}"]
    assert run["hash"] == f"#span=1y&from=2014-01&ctx={K1}"
    for event, old, new in ((first, "1y", "win-1y-2014-02"), (second, "win-1y-2014-02", "win-1y-2014-03"), (third, "win-1y-2014-03", "win-1y-2014-01")):
        assert [w for w in event["hidden"] if w["kind"] == "wrap"] == [
            {"kind": "wrap", "key": old},
            {"kind": "wrap", "key": new},
        ]
        assert all(w["key"] == new for w in event["hidden"] if w["kind"] == "layer")
        assert event["created"] == 0 and event["appended"] == 0 and event["hashWrites"] == 0
    assert [w["key"] for w in first["hidden"] if w["kind"] == "layer"] == ["win-1y-2014-02"] * 2  # layer and legend
    assert [w for w in second["hidden"] if w["kind"] == "layer"] == []  # the window of position 2 holds no layer
    assert release["hidden"] == [] and release["hashWrites"] == 1


def test_a_start_with_another_span_or_a_repeated_start_resets_to_max_and_none_with_layers(node_layers):
    for hash_text in (
        f"#span=10y&from=2014-01&ctx={K0}",
        f"#span=max&from=2014-01&ctx={K0}",
        f"#span=1y&from=2014-01&ctx={K0}&from=2014-02",
    ):
        state = node_layers["hash " + hash_text]["snap"]
        assert state["wraps"] == ["max"] and state["pressedCtx"] == ["none"] and state["visible"] == []
        assert state["groups"]["1y"]["hidden"] is True
    assert node_layers[f"hash #span=5y&ctx={K0}"]["snap"]["visible"] == [f"layer:5y:{K0}", f"legend:5y:{K0}"]


def test_the_reload_timer_reloads_once_keeps_the_hash_and_a_fresh_run_reproduces_the_state(node_layers):
    for hash_text in (f"#span=1y&from=2014-01&ctx={K0}", f"#span=1y&from=2014-02&ctx={K0}"):
        run = node_layers["reload " + hash_text]
        assert run["delay"] == chart.RELOAD_MS and run["timers"] == 1
        assert run["reloads"] == 1 and run["hash"] == hash_text and run["same"] is True
        assert run["snapshot"]["groups"]["1y"]["noteHidden"] is False
    gone = node_layers[f"reload #span=1y&from=2012-01&ctx={K0}"]
    assert gone["reloads"] == 1 and gone["hash"] == f"#span=1y&from=2012-01&ctx={K0}"
    assert gone["snapshot"]["wraps"] == ["max"] and gone["snapshot"]["pressedCtx"] == ["none"]


def test_the_reload_keeps_a_shifted_window_and_a_latest_year_reader_stays_on_the_latest_year(node_state):
    with_ctx, state = node_state
    shifted = state["reload #span=1y&from=2014-02"]
    assert shifted["delay"] == chart.RELOAD_MS and shifted["reloads"] == 1 and shifted["same"] is True
    assert shifted["hash"] == "#span=1y&from=2014-02" and shifted["snapshot"]["wraps"] == ["win-1y-2014-02"]
    assert shifted["snapshot"]["groups"]["1y"] == at_position(1)
    latest = state["reload #span=1y"]
    assert latest["hash"] == "#span=1y" and latest["same"] is True and latest["snapshot"]["wraps"] == ["1y"]
    assert latest["snapshot"]["groups"]["1y"]["noteHidden"] is True
    unknown = state["reload #span=1y&from=2013-12"]
    assert unknown["hash"] == "#span=1y&from=2013-12" and unknown["snapshot"] == snap(with_ctx)


def hover_line(period: str) -> str:
    return f"{period}  d  b  back-test"


def test_the_hover_of_a_window_reads_the_twelve_months_that_start_at_its_period(node_state):
    _with_ctx, state = node_state
    hover = state["hover"]
    for start in STARTS[:-1]:
        index = HOVER_PERIODS.index(start)
        assert hover["win-1y-" + start] == [hover_line(HOVER_PERIODS[index]), hover_line(HOVER_PERIODS[index + 11])]
    assert hover["1y"] == [hover_line(HOVER_PERIODS[142]), hover_line(HOVER_PERIODS[153])]
    assert hover["5y"] == [hover_line(HOVER_PERIODS[94]), hover_line(HOVER_PERIODS[153])]
    assert hover["10y"] == [hover_line(HOVER_PERIODS[34]), hover_line(HOVER_PERIODS[153])]
    assert hover["max"] == [hover_line(HOVER_PERIODS[0]), hover_line(HOVER_PERIODS[153])]
    assert hover["lines"] == 154


def test_the_hover_of_a_five_year_window_reads_the_sixty_months_that_start_at_its_period(node_state):
    _with_ctx, state = node_state
    hover = state["hover"]
    for start in STARTS_5Y[:-1]:
        index = HOVER_PERIODS.index(start)
        assert hover["win-5y-" + start] == [hover_line(HOVER_PERIODS[index]), hover_line(HOVER_PERIODS[index + 59])]
    assert hover["win-5y-2015-01"] == [hover_line("2015-01"), hover_line("2019-12")]
    assert hover["5y"] == [hover_line(HOVER_PERIODS[94]), hover_line(HOVER_PERIODS[153])]
    assert hover["10y"] == [hover_line(HOVER_PERIODS[34]), hover_line(HOVER_PERIODS[153])]
    assert hover["max"] == [hover_line(HOVER_PERIODS[0]), hover_line(HOVER_PERIODS[153])]


GAP_STARTS = ["2014-01", "2014-02", "2014-05", "2014-06"]  # offered starts need not be consecutive months


@pytest.fixture(scope="module")
def node_gaps(tmp_path_factory):
    if NODE is None:
        pytest.skip("node is not installed")
    labels = window_labels(GAP_STARTS)
    scenarios = [
        scenario(f"release at {p}", "#span=1y", *drag("1y", [p]), {"op": "change", "span": "1y"})
        for p in range(len(GAP_STARTS))
    ]
    return run_node(
        tmp_path_factory.mktemp("node-gaps"),
        True,
        groups=[{"span": "1y", "months": 12, "labels": labels}],
        scenarios=scenarios,
    )


def test_a_release_writes_the_start_of_the_position_among_the_offered_starts(node_gaps):
    for p, start in enumerate(GAP_STARTS):
        run = node_gaps[f"release at {p}"]
        expected = "#span=1y" if p == len(GAP_STARTS) - 1 else f"#span=1y&from={start}"
        assert (run["hash"], run["writes"]) == (expected, 1)
        assert run["snap"]["groups"]["1y"]["read"] == window_labels(GAP_STARTS)[p]


# -- the five year span: the starts, the group, the samples, the labels, the stability of the starts --------------------

MONTH_ABBREVIATIONS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")


def five_year_offsets(count: int) -> list[int]:
    """The start offsets of the five year windows: 0, 12, 24 ... below the offset of the latest window."""
    return [offset for offset in range(count - 60) if offset % 12 == 0]


@pytest.mark.parametrize("count", [60, 61, 72, 73, 120, 121, 130, 154])
def test_the_five_year_starts_are_a_step_of_twelve_months_from_the_first_stored_month(count):
    text = render(count)
    periods = months_from(count)
    offsets = five_year_offsets(count)
    assert len(offsets) == {60: 0, 61: 1, 72: 1, 73: 2, 120: 5, 121: 6, 130: 6, 154: 8}[count]
    assert [month for month, _start, _body in windows_of(text, "5y")] == [periods[o] for o in offsets]
    assert ("5y" in groups_of(text)) is bool(offsets)
    if offsets:
        labels, _lines = groups_of(text)["5y"]
        assert labels == [f"{periods[o]} to {periods[o + 59]}" for o in offsets] + [f"{periods[-60]} to {periods[-1]}"]
    else:
        assert 'id="shift-5y' not in text and 'data-span="5y" data-from' not in text


def test_the_five_year_group_follows_the_one_year_group_and_holds_one_range_of_nine_positions(page154):
    assert list(groups_of(page154)) == ["1y", "5y"]
    labels, lines = groups_of(page154)["5y"]
    assert len(labels) == 9 and labels[0] == "2014-01 to 2018-12" and labels[-1] == "2021-11 to 2026-10"
    assert [label[:7] for label in labels[:-1]] == [
        "2014-01", "2015-01", "2016-01", "2017-01", "2018-01", "2019-01", "2020-01", "2021-01"
    ]
    assert lines == [
        '<label for="shift-5y-range" class="muted">Start month (yearly steps):</label>',
        '<span class="shift-read" aria-hidden="true">2021-11 to 2026-10</span>',
        '<button type="button" class="shift-latest">Latest five years</button>',
        '<input type="range" id="shift-5y-range" min="0" max="8" step="1" value="8" autocomplete="off">',
        '<p class="shift-note muted" aria-live="polite" hidden>'
        "Shifted window: a view of stored history, not the latest five years.</p>",
    ]
    one_labels, one_lines = groups_of(page154)["1y"]
    assert len(one_labels) == 143 and 'max="142" step="1" value="142"' in one_lines[3]
    opening = (
        '<div class="shift" id="shift-5y" role="group" aria-label="Shift the five year window" data-span="5y" '
        f'data-windows="{",".join(labels)}" hidden>\n'
    )
    assert page154.count(opening) == 1
    first = page154.index('<div class="shift" id="shift-1y"')
    assert first < page154.index(opening) < page154.index('<div id="overlays"') < page154.index('<div id="windows">')
    assert page154.index(opening) == page154.index("</div>\n", first) + len("</div>\n")  # the groups are consecutive
    order = re.findall(r'<div class="span win" id="win-(1y|5y)-', windows_block(page154))
    assert order == ["1y"] * 142 + ["5y"] * 8
    assert page154.count('type="range"') == 2


def tick_label(value: float) -> str:
    """Scale-end text of at most five characters, written out from the rule of K178."""
    if value < 1:
        return f"{value:.2f}"
    if value < 10:
        return f"{value:.1f}"
    if value < 1000:
        return f"{value:.0f}"
    if value < 10000:
        return f"{value / 1000:.1f}k"
    return f"{value / 1000:.0f}k"


def rebased_values(shown: list[str], series) -> list[float]:
    levels = {p.ref_period: p.value for p in series.points}
    inside = [p for p in shown if p in levels]
    return [levels[p] / levels[inside[0]] * 100.0 for p in inside]


def test_sample_five_year_windows_match_the_formulas_with_the_overlay_rebased_at_their_first_month(page154):
    context_series = {s.key: s for s in two_series()}
    periods = months_from(154)
    windows = windows_of(page154, "5y")
    for index in (0, 3, 7):  # the first window, the one at offset 36 and the last (offset 84)
        offset = FIVE_OFFSETS_154[index]
        month, start, body = windows[index]
        shown = periods[offset : offset + 60]
        assert (month, start) == (shown[0], shown[0])
        drawn = first_svg(body)
        assert re.findall(r'class="axis-label"[^>]*>([^<]*)<', drawn) == [shown[0], shown[-1]]
        (backtest,) = re.findall(r'<polyline class="backtest" points="([^"]*)"', drawn)
        assert "polyline class=\"live\"" not in drawn
        pairs = backtest.split()
        assert len(pairs) == 60
        for j, pair in enumerate(pairs):
            x = f"{48 + j * 648 / 59:.2f}"
            y = f"{212 - float(((offset + j) * 7) % 101) / 100 * 184:.2f}"
            assert pair == f"{x},{y}", (offset, j)
        layers, legends = layers_of(body), legends_of(body)
        assert list(layers) == list(legends) == [k for k in KEYS if k in layers]
        for key, series in context_series.items():
            levels = {p.ref_period for p in series.points}
            inside = [p for p in shown if p in levels]
            if len(inside) < 2:
                assert key not in layers
                continue
            expected, first, last = expected_line(shown, series)
            (line,) = polylines(layers[key])
            assert line == expected and len(line) == len(inside)
            assert f"rebased to 100 at {first}," in legends[key]
            assert (first, last) == (inside[0], inside[-1])
            values = rebased_values(shown, series)
            assert re.findall(r'class="ctx-label"[^>]*>([^<]*)<', layers[key]) == [
                tick_label(max(values)),
                tick_label(min(values)),
            ]
    first_body = windows[0][2]
    assert KEYS[0] in layers_of(first_body) and KEYS[1] in layers_of(first_body)
    assert "The chart starts earlier than the line: its source keeps only ten years of daily history." in (
        legends_of(first_body)[KEYS[0]]
    )  # the first series starts in 2016-12, inside the first window
    assert "The chart starts earlier" not in legends_of(windows[3][2])[KEYS[0]]
    assert "The chart starts earlier" not in legends_of(first_body)[KEYS[1]]
    (line,) = polylines(layers_of(first_body)[KEYS[1]])
    assert line[0][1] == "204.00" and line[-1][1] == "36.00"  # a rising ramp runs from the bottom to the top


def test_a_series_that_starts_or_ends_inside_a_five_year_window_says_so_with_the_fixed_sentences():
    key = KEYS[1]
    series = ramp(months_from(80, 2016, 9), key=key)  # 2016-09 to 2023-04
    periods = months_from(154)
    windows = windows_of(render(154, context=[series, ramp(months_from(156, 2013, 12), key=KEYS[0])]), "5y")
    by_start = {month: body for month, _s, body in windows}
    body = by_start["2016-01"]  # the window 2016-01 to 2020-12 starts before the line
    legend = legends_of(body)[key]
    assert "rebased to 100 at 2016-09, on its own right-hand scale." in legend
    assert " The chart starts earlier than the line: no earlier month of this series is stored." in legend
    (line,) = polylines(layers_of(body)[key])
    assert line[0][0] == formula_x(periods.index("2016-09") - periods.index("2016-01"), 60) and len(line) == 52
    body = by_start["2019-01"]  # the window 2019-01 to 2023-12 ends after the line (last month 2023-04)
    legend = legends_of(body)[key]
    assert " The line ends at 2023-04: no later month of this series is stored." in legend
    assert "The chart starts earlier" not in legend
    assert " The line ends at 2023-04: no later month of this series is stored." in legends_of(by_start["2021-01"])[key]


def test_the_labels_of_every_five_year_window_and_of_the_latest_five_years_keep_the_quarterly_rule(page154):
    periods = months_from(154)
    cases = [(periods[o : o + 60], body) for o, (_m, _s, body) in zip(FIVE_OFFSETS_154, windows_of(page154, "5y"), strict=True)]
    cases.append((periods[-60:], wrapper_bodies(page154)["5y"]))
    for shown, body in cases:
        expected = []
        for period in shown:
            year, month = int(period[:4]), int(period[5:])
            if month in (1, 4, 7, 10):
                expected.append(str(year) if month == 1 else MONTH_ABBREVIATIONS[month - 1])
        assert re.findall(r'<text class="mark-label" [^>]*>([^<]*)</text>', body) == expected, shown[0]
        xs = [float(x) for x in re.findall(r'<text class="mark-label" data-month="[^"]*" x="([0-9.]+)"', body)]
        assert all(b - a >= 30.0 for a, b in zip(xs, xs[1:], strict=False))


def offered_starts(count: int, key: str) -> list[str]:
    labels, _lines = groups_of(render(count))[key]
    return [label[:7] for label in labels]


def test_the_five_year_starts_stay_valid_when_months_are_added():
    base = offered_starts(154, "5y")
    assert len(base) == 9
    for count in (155, 160, 166, 170):
        later = offered_starts(count, "5y")
        assert later[: len(base) - 1] == base[:-1], count  # every earlier start is still offered, in the same place
        assert len(later) == len(five_year_offsets(count)) + 1


def test_the_one_year_starts_at_one_more_month_are_those_before_plus_the_previous_latest_start():
    for count in (30, 154):
        before = offered_starts(count, "1y")
        after = offered_starts(count + 1, "1y")
        assert after[:-1] == before and len(after) == len(before) + 1
        assert after[-1] == months_from(count + 1)[count + 1 - 12]  # the latest start of the longer history


# -- hostile data and gaps ------------------------------------------------------------------------------------


def history_with(periods: list[str]):
    history = fake_history(len(periods))
    for point, period in zip(history.points, periods, strict=True):
        point.ref_period = period
    return history


def page_of(history, **kwargs) -> str:
    return chart.page_html(history=history, status=None, edges=EDGES, names=NAMES, standing_line="S", nonce="n", **kwargs)


def test_a_hostile_middle_period_gives_no_window_that_covers_it_and_the_lists_agree():
    periods = months_from(40)
    periods[20] = '<img src=x onerror=alert(1)>"&'
    text = page_of(history_with(periods))
    assert "<img" not in text.replace("&lt;img", "")
    offered = [o for o in range(28) if o + 12 <= 20 or o > 20]
    assert [m for m, _s, _b in windows_of(text)] == [periods[o] for o in offered]
    assert [label[:7] for label in groups_of(text)["1y"][0]] == [periods[o] for o in offered] + [periods[28]]
    assert text.count("<script") == 1


def test_a_missing_month_gives_no_window_across_the_gap_and_the_starts_stay_in_order():
    periods = months_from(41)
    del periods[20]
    text = page_of(history_with(periods))
    offered = [
        o
        for o in range(len(periods) - 12)
        if periods[o : o + 12] == months_from(12, int(periods[o][:4]), int(periods[o][5:]))
    ]
    found = [m for m, _s, _b in windows_of(text)]
    assert found == [periods[o] for o in offered]
    assert [label[:7] for label in groups_of(text)["1y"][0]] == [*found, periods[-12]]
    assert 0 < len(found) < len(periods) - 12


def test_a_hostile_middle_period_gives_no_five_year_window_that_covers_it_and_the_lists_agree():
    periods = months_from(100)
    periods[20] = '<img src=x onerror=alert(1)>"&'
    text = page_of(history_with(periods))
    assert "<img" not in text.replace("&lt;img", "")
    offered = [o for o in range(0, 40, 12) if o + 60 <= 20 or o > 20]
    assert offered == [24, 36]
    found = windows_of(text, "5y")
    assert [m for m, _s, _b in found] == [periods[o] for o in offered]
    labels, lines = groups_of(text)["5y"]
    assert [label[:7] for label in labels] == [periods[o] for o in offered] + [periods[40]]
    assert f'max="{len(offered)}"' in lines[3] and f'value="{len(offered)}"' in lines[3]
    one = [o for o in range(88) if o + 12 <= 20 or o > 20]
    assert [m for m, _s, _b in windows_of(text)] == [periods[o] for o in one]
    assert text.count("<script") == 1


def test_a_missing_month_gives_no_five_year_window_across_the_gap():
    periods = months_from(100)
    del periods[20]
    text = page_of(history_with(periods))
    offered = [
        o
        for o in range(0, len(periods) - 60, 12)
        if periods[o : o + 60] == months_from(60, int(periods[o][:4]), int(periods[o][5:]))
    ]
    assert offered == [24, 36]
    assert [m for m, _s, _b in windows_of(text, "5y")] == [periods[o] for o in offered]
    labels, _lines = groups_of(text)["5y"]
    assert [label[:7] for label in labels] == [periods[o] for o in offered] + [periods[-60]]


def test_a_gap_inside_the_latest_sixty_months_but_outside_the_latest_twelve_gives_a_one_year_group_only():
    periods = months_from(100)
    del periods[70]
    text = page_of(history_with(periods))
    assert list(groups_of(text)) == ["1y"]
    assert windows_of(text, "5y") == [] and len(windows_of(text)) > 0
    assert 'id="shift-5y' not in text and 'id="win-5y-' not in text
    assert 'data-span="5y"' in text  # the five year span itself is still drawn, without its shift


def test_a_hostile_last_period_gives_the_page_without_any_shift_code():
    periods = months_from(130)
    periods[-1] = '"><script>alert(2)</script>'
    text = page_of(history_with(periods))
    for absent in ('id="windows"', 'class="shift"', "shift-", "data-from", "win-"):
        assert absent not in text
    assert chart._script("n") in text and chart.SHIFT_STYLE not in text
    assert text.count("<script") == 1 and "alert(2)</script" not in text


def test_a_page_whose_latest_year_has_a_gap_offers_no_shift():
    periods = months_from(40)
    del periods[35]
    text = page_of(history_with(periods))
    assert 'id="windows"' not in text and chart._script("n") in text


def test_hostile_reference_display_band_and_context_strings_never_reach_a_window_or_an_option():
    history = fake_history(30)
    hostile = '<b>x</b>"&\'<img src=x onerror=alert(3)>'
    history.points[5].display = hostile
    history.points[5].band = hostile
    key = KEYS[1]
    points = tuple(view.MonthlyPoint(p, p + "-28", 100.0 + i) for i, p in enumerate(months_from(30)))
    series = view.MonthlySeries(key, hostile, hostile, hostile, hostile, points)
    text = page_of(history, context=[series])
    for raw in (hostile, "<b>x</b>", "alert(3)</", "<img"):
        assert raw not in text
    assert windows_of(text) and layers_of(windows_block(text))
    block = windows_block(text) + "".join(GROUP.findall(text)[0])
    assert "alert" not in block and "&lt;" not in block
    assert text.count("<script") == 1 and text.count("</script>") == 1 and text.count("<style") == 1


def test_hostile_strings_never_reach_a_five_year_window_a_label_or_an_attribute():
    history = fake_history(100)
    hostile = '<b>x</b>"&\'<img src=x onerror=alert(3)>'
    history.points[50].display = hostile
    history.points[50].band = hostile
    key = KEYS[1]
    points = tuple(view.MonthlyPoint(p, p + "-28", 100.0 + i) for i, p in enumerate(months_from(100)))
    series = view.MonthlySeries(key, hostile, hostile, hostile, hostile, points)
    text = page_of(history, context=[series])
    for raw in (hostile, "<b>x</b>", "alert(3)</", "<img"):
        assert raw not in text
    assert windows_of(text, "5y") and layers_of(windows_block(text))
    markup = windows_block(text) + "".join("".join(parts) for parts in GROUP.findall(text))
    assert "alert" not in markup and "&lt;" not in markup
    assert text.count("<script") == 1 and text.count("</script>") == 1 and text.count("<style") == 1


def assert_nothing_external(text: str) -> None:
    assert "http://" not in text.replace(SVG_NAMESPACE, "")
    assert "https://" not in text
    assert "//" not in text.replace(SVG_NAMESPACE, "")
    assert "<script src" not in text and "src=" not in text and "<link" not in text and "@import" not in text
    assert not re.search(r"\son[a-z]+\s*=", text)
    assert "style=" not in text
    for word in FORBIDDEN:
        assert word.lower() not in text.lower()


def test_the_shifted_page_keeps_the_page_rules(page154):
    assert_nothing_external(page154)
    assert page154.count("<script") == 1 and page154.count("</script>") == 1
    assert page154.count("<style") == 1 and page154.count("</style>") == 1
    assert chart.page_csp("abc") == PAGE_CSP_PINNED
    shift_markup = "".join("".join(parts) for parts in GROUP.findall(page154)) + windows_block(page154)
    assert "style=" not in shift_markup and "src=" not in shift_markup and "onclick" not in shift_markup
    assert not re.search(r"\son[a-z]+\s*=", shift_markup)


def test_through_get_the_shifted_page_has_one_script_one_style_and_the_pinned_policy(db, repo_root):
    response = long_page(db, repo_root, 40)
    text = response.text
    (script_nonce,) = re.findall(r"script-src 'nonce-([^']+)'", response.headers["content-security-policy"])
    assert re.findall(r'<script nonce="([^"]*)"', text) == [script_nonce]
    assert re.findall(r'<style nonce="([^"]*)"', text) == [script_nonce]
    assert response.headers["content-security-policy"] == chart.page_csp(script_nonce)
    assert len(windows_of(text)) == 28
    assert_nothing_external(text)


# -- the byte cost, decided and guarded ------------------------------------------------------------------------


def test_the_page_at_154_months_stays_under_the_byte_budget(page154_five):
    # The threshold with series was 1,600,000 with two series (K185); five series measured about 1.78 MB in the
    # synthetic world before the windows of the five year span (K187), so it was 2,000,000 and stays 2,000,000 (the
    # literal below) with 142 one year windows and 8 five year windows. A regression guard on a fixed 154-month
    # history, not a limit: nothing is raised past 3,000,000 without the owner.
    size = len(page154_five.encode("utf-8"))
    print(f"page bytes with five series: {size}")
    assert size < 2_000_000
    assert page154_five.count('<div class="span win"') == 142 + 8
    assert len(windows_of(page154_five)) == 142 and len(windows_of(page154_five, "5y")) == 8
    plain = render(154)
    plain_size = len(plain.encode("utf-8"))
    print(f"page bytes without context: {plain_size}")
    assert plain_size < 1_000_000 and plain.count('<div class="span win"') == 142 + 8
    assert len(windows_of(plain)) == 142 and len(windows_of(plain, "5y")) == 8
    assert '<div id="windows"' not in render(12) and '<div id="windows"' not in render(12, context=two_series())


def test_five_series_the_buttons_list_is_none_then_every_key_in_order(page154_five):
    assert re.findall(r'data-ctx="([^"]*)"', page154_five) == ["none", *KEYS]
    assert "<button" not in windows_block(page154_five)


def test_five_series_every_window_equals_the_direct_calls(page154_five):
    history = fake_history(154)
    points = direct_points(history)
    periods = [p.ref_period for p in points]
    context_series = five_series()
    windows = windows_of(page154_five)
    assert len(windows) == 142
    for offset, (month, start, body) in enumerate(windows):
        assert (month, start) == (periods[offset], periods[offset])
        assert body == direct_body(points, periods, offset, context_series), offset
    five = windows_of(page154_five, "5y")
    assert len(five) == 8
    for offset, (month, start, body) in zip(FIVE_OFFSETS_154, five, strict=True):
        assert (month, start) == (periods[offset], periods[offset])
        assert body == direct_body(points, periods, offset, context_series, 60), offset


# -- the pins, observed after the last script edit -------------------------------------------------------------


def test_the_new_style_and_script_are_pinned_and_the_old_ones_stay():
    assert sha(chart.SHIFT_STYLE) == SHIFT_STYLE_HASH
    assert sha(chart._script("n", shift=True)) == SHIFT_SCRIPT_HASH
    assert chart._script("n", shift=True) == chart._script("n", context=True, shift=True)
    assert sha(chart.STYLE) == STYLE_HASH and sha(chart.CONTEXT_STYLE) == CONTEXT_STYLE_HASH
    assert sha(chart._script("n")) == PLAIN_SCRIPT_HASH and sha(chart._script("n", context=True)) == CONTEXT_SCRIPT_HASH


def test_the_shift_script_has_no_series_key_no_markup_sink_no_double_slash_and_no_on_property():
    script = script_body(chart._script("n", shift=True))
    for key in KEYS:
        assert key not in script
    for sink in ("innerHTML", "outerHTML", "insertAdjacentHTML", "document.write", "eval(", "new Function"):
        assert sink not in script
    assert "//" not in script and not re.search(r"\.on[a-z]+\b", script)
