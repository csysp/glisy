"""The shiftable one-year window of the chart page (quick 261213-k55, RA-3).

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
from svc_stores import METHODOLOGY, context
from svc_support import FakeClock
from svc_surfaces import rest_client
from svc_worlds import combined_world, world_copy

from gli import chart, disclaimer, svg
from gli.api import build_app
from gli.config import load_settings
from gli.operations import OPERATIONS, Operation, Ops

HOSTS = ("127.0.0.1:*",)
EDGES = (16.0, 31.0, 69.0, 84.0)
NAMES = ("A", "B", "C", "D", "E")
FORBIDDEN = ("DX" + "Y", "US" + "DX")
SVG_NAMESPACE = "http://www.w3.org/2000/svg"
NODE = shutil.which("node")

# The pins of this change, in one place. The HEAD page hashes are those of f22f349 (sha256 of the page of
# ``render(count[, context=...])`` below); the plain and context script and style hashes are unchanged.
HEAD_PAGE_HASHES = {
    "plain": {
        13: "31ae09ec4bd9ae8208c99ca419ba4f419e0461268210dbe3a1fcbaccdb788fe5",
        130: "4477d8b85e055093101972d49a5029e9df03295371cc5af05a0f4d96a693cefa",
    },
    "three": {
        13: "1460ce695e8a6f8ec1184c7b2f4f29bb9cbcb76c1ff91b745a837230499613cf",
        130: "c944f53e2b26b8334dff1dd6170cbc88536079503661dc9c843c9564cfb95f87",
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
    "three": {
        "max": "3077760710b6078267f1875d1c5c4993ac3cd2e27cda762af712c79ce1a7f566",
        "10y": "4e2cea676c07b025173ea0bdaa91517d4ecb5aa9cb2d37150020a247ac318cb5",
        "5y": "98dfa88c0953769cf35acc6d5f3078cb467015185e46eff80cb9ade483218d3f",
        "1y": "0ed81c2119617fe5ba48ac74dc4a93ef2c4e4f38b8525af7f1a240954a61b43a",
    },
}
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
    r'<div class="span win" id="win-([^"]+)" data-span="1y" data-from="([^"]+)" data-months="12" hidden>\n'
)
SHIFT_GROUP = re.compile(r'<div id="shift" role="group" aria-label="Shift the one year window" hidden>\n(.*?)\n</div>\n', re.DOTALL)
OPTION = re.compile(r'<option value="([^"]*)"( selected)?>([^<]*)</option>')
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


def windows_of(text: str) -> list[tuple[str, str, str]]:
    """``(id month, data-from, body)`` of every window, in page order."""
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
        out.append((found.group(1), found.group(2), body.rstrip("\n")[: -len("\n</div>")]))
    return out


def first_svg(body: str) -> str:
    return body[: body.index("</svg>") + len("</svg>")]


def marker_svg(body: str) -> str:
    found = re.search(r'<svg class="marks" .*?</svg>', body, re.DOTALL)
    return found.group(0) if found else ""


def options_of(text: str) -> list[tuple[str, bool, str]]:
    (group,) = SHIFT_GROUP.findall(text)
    return [(value, bool(selected), label) for value, selected, label in OPTION.findall(group)]


def script_body(text: str) -> str:
    return re.search(r'<script nonce="[^"]*">\n(.*?)</script>', text, re.DOTALL).group(1)


def strip_shift(text: str) -> str:
    """The page without the shift additions (the markup contract): the HEAD bytes, or the text unchanged."""
    if '<div id="shift"' not in text:
        return text
    start = text.index('<div id="shift"')
    end = text.index('<p id="shift-note"')
    end = text.index("</p>\n", end) + len("</p>\n")
    text = text[:start] + text[end:]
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
    from gli.context import view

    key = key or list(chart.CONTEXT_TEXT)[0]
    points = tuple(view.MonthlyPoint(period, f"{period}-28", base + step * i) for i, period in enumerate(periods))
    return view.MonthlySeries(key, "label", "basis", "citation", None, points)


def three_series() -> list:
    keys = list(chart.CONTEXT_TEXT)
    return [
        ramp(months_from(120, 2016, 12), base=100.0, step=3.0, key=keys[0]),
        ramp(months_from(156, 2013, 12), base=50.0, step=1.5, key=keys[1]),
        ramp(months_from(156, 2013, 12), base=100.0, step=0.5, key=keys[2]),
    ]


# -- the constants ------------------------------------------------------------------------------------------


def test_the_shift_constants_and_the_style_suffix():
    assert chart.SHIFT_KEY == "1y" and chart.SHIFT_MONTHS == 12
    assert ("1y", "1y", 12) in chart.SPANS
    assert chart.SHIFT_STYLE.count("\n") == 3
    assert chart.SHIFT_STYLE == (
        "#shift{margin:.25rem 0 .5rem}\n"
        "#shift button,#shift select{font:inherit;margin-right:.25rem}\n"
        "#shift-note{margin:.25rem 0}\n"
    )
    assert "display" not in chart.SHIFT_STYLE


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
    assert block.startswith('<div id="windows">\n<div class="span win" id="win-2014-01" ')
    assert block.count('<div class="span win"') == 1
    assert text.index('<div id="windows">') < text.index('<div class="span" id="span-max"')
    header = '<div class="span win" id="win-2014-01" data-span="1y" data-from="2014-01" data-months="12" hidden>\n'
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
    assert text.count('data-span="1y"') == 3  # the button, the window and the latest year wrapper


def test_the_controls_are_one_hidden_group_and_one_hidden_note_after_the_span_buttons(db, repo_root):
    text = long_page(db, repo_root, 13).text
    (group,) = SHIFT_GROUP.findall(text)
    assert group.split("\n") == [
        '<span class="muted">Start month:</span>',
        '<button type="button" id="shift-prev">Earlier</button>',
        '<select id="shift-from" aria-label="Start month of the one year window">',
        '<option value="2014-01">2014-01 to 2014-12</option>',
        '<option value="2014-02" selected>2014-02 to 2015-01</option>',
        "</select>",
        '<button type="button" id="shift-next">Later</button>',
        '<button type="button" id="shift-latest">Latest year</button>',
    ]
    assert options_of(text) == [("2014-01", False, "2014-01 to 2014-12"), ("2014-02", True, "2014-02 to 2015-01")]
    note = '<p id="shift-note" class="muted" aria-live="polite" hidden></p>\n'
    assert note in text
    assert text.index('<div id="spans"') < text.index('<div id="shift"') < text.index(note)
    assert text.index(note) + len(note) <= text.index('<div id="windows">')
    assert text.index(group) + len(group) + len("\n</div>\n") == text.index(note)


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
def test_removing_the_additions_recovers_the_head_page_without_context(count):
    text = render(count)
    assert text != strip_shift(text)
    assert sha(strip_shift(text)) == HEAD_PAGE_HASHES["plain"][count]


@pytest.mark.parametrize("count", [0, 1, 4, 12])
def test_short_pages_have_no_window_no_shift_and_the_plain_bytes(count):
    text = render(count)
    assert '<div id="windows"' not in text and 'id="shift"' not in text and "id=\"shift-" not in text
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
    assert '<div id="windows"' not in text and 'id="shift"' not in text and "data-from" not in text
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
        "'change'",
        "'mousemove'",
        "pts.slice(-",
        "textContent",
        "location.reload()",
        str(chart.RELOAD_MS),
        "div.span",
        "data-months",
        "data-from",
        "shift-from",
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


@pytest.mark.skipif(NODE is None, reason="node is not installed")
@pytest.mark.parametrize("context_variant", [False, True])
def test_node_accepts_the_shift_script(tmp_path, context_variant):
    path = tmp_path / "page.js"
    path.write_text(script_body(chart._script("n", context=context_variant, shift=True)), encoding="utf-8")
    done = subprocess.run([NODE, "--check", str(path)], capture_output=True, text=True, timeout=30)
    assert done.returncode == 0, done.stderr


STARTS = ["2014-01", "2014-02", "2014-03", "2014-04"]  # the last is the latest year
SERIES_KEYS = list(chart.CONTEXT_TEXT)[:2]

HARNESS = r"""
const fs = require('fs');
const source = fs.readFileSync(process.argv[2], 'utf8');
const cfg = JSON.parse(process.argv[3]);

function plus11(s) {
  const t = Number(s.slice(0, 4)) * 12 + Number(s.slice(5, 7)) - 1 + 11;
  return String(Math.floor(t / 12)).padStart(4, '0') + '-' + String(t % 12 + 1).padStart(2, '0');
}

function el(attrs, extra) {
  return Object.assign({
    attrs: Object.assign({}, attrs), hidden: false, disabled: false, listeners: {}, kids: [], textContent: '',
    getAttribute(name) { return Object.prototype.hasOwnProperty.call(this.attrs, name) ? this.attrs[name] : null; },
    setAttribute(name, value) { this.attrs[name] = String(value); },
    addEventListener(type, fn) { (this.listeners[type] = this.listeners[type] || []).push(fn); },
    appendChild() {},
    querySelectorAll(sel) { return sel === 'div.ctx' ? this.kids.filter(function (k) { return k.tag === 'div'; }) : []; },
    querySelector(sel) { return sel === 'svg' ? this.kids.filter(function (k) { return k.tag === 'svg'; })[0] || null : null; },
    getBoundingClientRect() { return { left: 0, width: 720 }; },
  }, extra || {});
}

function build() {
  const dom = { wraps: [], spanButtons: [], ctxButtons: [], series: [] };
  const specs = [];
  cfg.starts.slice(0, -1).forEach(function (s) { specs.push({ key: 'win-' + s, span: '1y', months: '12', from: s }); });
  specs.push({ key: 'max', span: 'max', months: '0' }, { key: '5y', span: '5y', months: '60' }, { key: '1y', span: '1y', months: '12' });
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
    });
    wrap.hidden = spec.key !== 'max';
    dom.wraps.push(wrap);
  });
  ['max', '5y', '1y'].forEach(function (key) {
    dom.spanButtons.push(el({ 'data-span': key, 'aria-pressed': key === 'max' ? 'true' : 'false' }, { key }));
  });
  if (cfg.ctx) {
    ['none'].concat(cfg.ctxKeys).forEach(function (key) {
      dom.ctxButtons.push(el({ 'data-ctx': key, 'aria-pressed': key === 'none' ? 'true' : 'false' }, { key }));
    });
    dom.note = el({}, { hidden: true });
  }
  dom.group = el({}, { hidden: true });
  dom.select = el({}, {
    options: cfg.starts.map(function (s) { return { value: s, textContent: s + ' to ' + plus11(s) }; }),
    value: cfg.starts[cfg.starts.length - 1],
  });
  dom.prev = el({});
  dom.next = el({});
  dom.latest = el({});
  dom.shiftNote = el({}, { hidden: true });
  dom.readout = el({});
  dom.hover = el({});
  return dom;
}

function snapshot(dom) {
  const visible = dom.series.filter(function (e) { return !e.hidden && !e.wrapper.hidden; })
    .map(function (e) { return e.kind + ':' + e.wrapper.key + ':' + e.attrs['data-series']; });
  return {
    wraps: dom.wraps.filter(function (w) { return !w.hidden; }).map(function (w) { return w.key; }),
    pressedSpan: dom.spanButtons.filter(function (b) { return b.attrs['aria-pressed'] === 'true'; }).map(function (b) { return b.key; }),
    visible: visible,
    pressedCtx: dom.ctxButtons.filter(function (b) { return b.attrs['aria-pressed'] === 'true'; }).map(function (b) { return b.key; }),
    disabled: dom.ctxButtons.filter(function (b) { return b.disabled; }).map(function (b) { return b.key; }),
    noteHidden: dom.note ? dom.note.hidden : true,
    shift: {
      hidden: dom.group.hidden, value: dom.select.value, prev: dom.prev.disabled, next: dom.next.disabled,
      latest: dom.latest.disabled, noteHidden: dom.shiftNote.hidden, noteText: dom.shiftNote.textContent,
    },
  };
}

function start(hash, fetchPoints) {
  const dom = build();
  const windowListeners = {};
  const timers = [];
  const loc = {
    value: hash, writes: 0, reloads: 0,
    get hash() { return this.value; },
    set hash(v) { this.writes += 1; this.value = String(v).charAt(0) === '#' ? String(v) : '#' + String(v); },
    reload() { this.reloads += 1; },
  };
  const ids = {
    readout: dom.readout, hover: dom.hover, 'ctx-note': dom.note || null, shift: dom.group, 'shift-from': dom.select,
    'shift-prev': dom.prev, 'shift-next': dom.next, 'shift-latest': dom.latest, 'shift-note': dom.shiftNote,
  };
  const document = {
    getElementById(id) { return ids[id] || null; },
    querySelectorAll(sel) {
      if (sel === 'div.span') { return dom.wraps; }
      if (sel === '#spans button') { return dom.spanButtons; }
      if (sel === '#overlays button') { return dom.ctxButtons; }
      if (sel === '[data-series]') { return dom.series; }
      return [];
    },
    querySelector() { return null; },
    createElement() { return el({}); },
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
  return {
    dom, loc, timers,
    click(button) { (button.listeners.click || []).forEach(function (fn) { fn(); }); },
    change(value) { dom.select.value = value; (dom.select.listeners.change || []).forEach(function (fn) { fn(); }); },
    hashchange() { (windowListeners.hashchange || []).forEach(function (fn) { fn(); }); },
  };
}

const out = {};
const spanButton = function (run, key) { return run.dom.spanButtons.filter(function (b) { return b.key === key; })[0]; };

for (const hash of cfg.hashes) { out['hash ' + hash] = snapshot(start(hash).dom); }

let run = start('#span=1y');
run.click(run.dom.prev);
out['earlier from the latest year'] = { hash: run.loc.hash, writes: run.loc.writes };
run = start('#span=1y&from=2014-01');
run.click(run.dom.prev);
out['earlier at the first start'] = { hash: run.loc.hash, writes: run.loc.writes };
run = start('#span=1y&from=2014-01');
run.click(run.dom.next);
out['later from the first start'] = { hash: run.loc.hash, writes: run.loc.writes };
run = start('#span=1y&from=2014-03');
run.click(run.dom.next);
out['later reaching the latest year'] = { hash: run.loc.hash, writes: run.loc.writes };
run = start('#span=1y');
run.click(run.dom.next);
out['later at the latest year'] = { hash: run.loc.hash, writes: run.loc.writes };
run = start('#span=1y&from=2014-02');
run.change('2014-04');
out['select the latest start'] = { hash: run.loc.hash, writes: run.loc.writes };
run = start('#span=1y');
run.change('2014-02');
out['select another start'] = { hash: run.loc.hash, writes: run.loc.writes };
run = start('#span=1y&from=2014-02');
run.click(run.dom.latest);
out['latest year button'] = { hash: run.loc.hash, writes: run.loc.writes };
run = start('#span=1y&from=2014-02');
run.click(spanButton(run, '5y'));
out['span click from a shifted window'] = { hash: run.loc.hash, writes: run.loc.writes };
run = start('');
run.click(spanButton(run, '1y'));
out['span click from the default'] = { hash: run.loc.hash, writes: run.loc.writes };
run = start('');
run.loc.hash = 'span=1y&from=2014-02';
run.hashchange();
out['after hashchange to a shifted window'] = snapshot(run.dom);
run.loc.hash = 'span=1y';
run.hashchange();
out['after hashchange back to the latest year'] = snapshot(run.dom);

if (cfg.ctx) {
  const k0 = cfg.ctxKeys[0];
  run = start('#span=1y&from=2014-02');
  run.click(run.dom.ctxButtons[1]);
  out['overlay click keeps the start'] = { hash: run.loc.hash, writes: run.loc.writes };
  run = start('#span=1y&from=2014-02&ctx=' + k0);
  run.click(spanButton(run, '5y'));
  out['span click keeps the series'] = { hash: run.loc.hash, writes: run.loc.writes };
  run = start('#span=1y&from=2014-02&ctx=' + k0);
  run.click(run.dom.latest);
  out['latest year keeps the series'] = { hash: run.loc.hash, writes: run.loc.writes };
  run = start('#span=1y&from=2014-02&ctx=' + k0);
  run.click(run.dom.next);
  out['later keeps the series'] = { hash: run.loc.hash, writes: run.loc.writes };
}

console.log(JSON.stringify(out));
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
        "#span=5y&from=2014-01",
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


@pytest.fixture(scope="module", params=["noctx", "ctx"])
def node_state(request, tmp_path_factory):
    if NODE is None:
        pytest.skip("node is not installed")
    with_ctx = request.param == "ctx"
    folder = tmp_path_factory.mktemp("node-run")
    script, harness = folder / "page.js", folder / "harness.js"
    script.write_text(script_body(chart._script("n", context=with_ctx, shift=True)), encoding="utf-8")
    harness.write_text(HARNESS, encoding="utf-8")
    wrappers = ["max", "5y", "1y", *["win-" + start for start in STARTS[:-1]]]
    series = {key: SERIES_KEYS for key in wrappers} if with_ctx else {}
    cfg = {"starts": STARTS, "ctx": with_ctx, "ctxKeys": SERIES_KEYS, "series": series, "hashes": hostile_hashes()}
    done = subprocess.run(
        [NODE, str(harness), str(script), json.dumps(cfg)], capture_output=True, text=True, timeout=30
    )
    assert done.returncode == 0, done.stderr
    return with_ctx, json.loads(done.stdout)


def snap(with_ctx: bool, **kwargs):
    shift = {"hidden": True, "value": STARTS[-1], "prev": False, "next": True, "latest": True, "noteHidden": True, "noteText": ""}
    shift.update(kwargs.pop("shift", {}))
    base = {
        "wraps": ["max"],
        "pressedSpan": ["max"],
        "visible": [],
        "pressedCtx": ["none"] if with_ctx else [],
        "disabled": [],
        "noteHidden": True,
        "shift": shift,
    }
    base.update(kwargs)
    return base


def test_the_empty_hash_shows_max_with_the_shift_group_hidden(node_state):
    with_ctx, state = node_state
    assert state["hash "] == snap(with_ctx)


def test_the_latest_year_shows_the_group_and_no_note(node_state):
    with_ctx, state = node_state
    expected = snap(
        with_ctx, wraps=["1y"], pressedSpan=["1y"], shift={"hidden": False, "latest": True, "next": True, "prev": False}
    )
    assert state["hash #span=1y"] == expected
    assert state["hash #span=1y&from=2014-04"] == expected  # the latest start means no from


def test_a_shifted_window_is_shown_alone_with_its_note(node_state):
    with_ctx, state = node_state
    assert state["hash #span=1y&from=2014-01"] == snap(
        with_ctx,
        wraps=["win-2014-01"],
        pressedSpan=["1y"],
        shift={
            "hidden": False,
            "value": "2014-01",
            "prev": True,
            "next": False,
            "latest": False,
            "noteHidden": False,
            "noteText": "Shifted window 2014-01 to 2014-12: a view of stored history, not the latest year.",
        },
    )
    note = state["hash #span=1y&from=2014-01"]["shift"]["noteText"]
    assert "a view of stored history" in note
    for word in ("forecast", "predict", "expect"):
        assert word not in note.lower()


def test_every_hostile_or_unknown_hash_resets_the_whole_state_to_max_and_none(node_state):
    with_ctx, state = node_state
    hostile = [
        "#span=1y&from=<img src=x>",
        "#span=1y&from=2014-01<script>",
        "#span=max&from=2014-01",
        "#span=5y&from=2014-01",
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
        assert state["hash " + hash_text] == snap(with_ctx), hash_text


def test_the_series_part_is_accepted_after_the_start_only_when_overlay_buttons_exist(node_state):
    with_ctx, state = node_state
    shown = state[f"hash #span=1y&from=2014-01&ctx={SERIES_KEYS[0]}"]
    if with_ctx:
        assert shown["wraps"] == ["win-2014-01"] and shown["pressedCtx"] == [SERIES_KEYS[0]]
    else:
        assert shown == snap(with_ctx)


def test_clicks_write_the_whole_state_and_never_write_the_latest_start(node_state):
    _with_ctx, state = node_state
    assert state["earlier from the latest year"] == {"hash": "#span=1y&from=2014-03", "writes": 1}
    assert state["earlier at the first start"] == {"hash": "#span=1y&from=2014-01", "writes": 0}
    assert state["later from the first start"] == {"hash": "#span=1y&from=2014-02", "writes": 1}
    assert state["later reaching the latest year"] == {"hash": "#span=1y", "writes": 1}
    assert state["later at the latest year"] == {"hash": "#span=1y", "writes": 0}
    assert state["select the latest start"] == {"hash": "#span=1y", "writes": 1}
    assert state["select another start"] == {"hash": "#span=1y&from=2014-02", "writes": 1}
    assert state["latest year button"] == {"hash": "#span=1y", "writes": 1}
    assert state["span click from a shifted window"] == {"hash": "#span=5y", "writes": 1}
    assert state["span click from the default"] == {"hash": "#span=1y", "writes": 1}


def test_hashchange_applies_a_shifted_window_and_the_way_back(node_state):
    with_ctx, state = node_state
    shifted = state["after hashchange to a shifted window"]
    assert shifted["wraps"] == ["win-2014-02"] and shifted["shift"]["value"] == "2014-02"
    assert shifted["shift"]["noteText"] == (
        "Shifted window 2014-02 to 2015-01: a view of stored history, not the latest year."
    )
    assert state["after hashchange back to the latest year"] == snap(
        with_ctx, wraps=["1y"], pressedSpan=["1y"], shift={"hidden": False, "latest": True}
    )


def test_the_overlay_buttons_keep_the_start_and_the_series_survives_every_move(node_state):
    with_ctx, state = node_state
    if not with_ctx:
        pytest.skip("overlay buttons exist only in the context variant")
    key = SERIES_KEYS[0]
    assert state["overlay click keeps the start"] == {"hash": f"#span=1y&from=2014-02&ctx={SERIES_KEYS[0]}", "writes": 1}
    assert state["span click keeps the series"] == {"hash": f"#span=5y&ctx={key}", "writes": 1}
    assert state["latest year keeps the series"] == {"hash": f"#span=1y&ctx={key}", "writes": 1}
    assert state["later keeps the series"] == {"hash": f"#span=1y&from=2014-03&ctx={key}", "writes": 1}
