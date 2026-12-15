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
import html
import re
import shutil
import subprocess
import xml.etree.ElementTree as ET
from pathlib import Path
from types import SimpleNamespace as NS

import pytest
from svc_context import seed_context, standard_bodies
from svc_lazy import old_page, page_tree, reply_tree, run, window_url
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

# The pins of this change, in one place. The plain and context script hashes and the context style hash are unchanged
# (the plain style was re-pinned for the page shell, K203). The page of 12 months or fewer is pinned by
# ``SHORT_PAGE_HASHES`` and was byte-identical to the page before the windows were fetched; a longer
# page is the lazy page (``LAZY_PAGE_HASHES``), and its Max wrapper is the HEAD wrapper (``HEAD_MAX_HASHES``). The
# earlier whole-page pins of the page with its shift additions stripped are not kept: that page no longer exists.
# Re-pinned for the page shell (K203, quick task 261214-sev): 0 was 392938b186d3...0873, 1 was 106262168626...662e and
# 4 was 5b0ae71eb17d...b046, the lazy pages 13 and 130 were 8c6530d23176...7e66 and 2e6e2e36a075...ba8d (plain) and
# dfd90b33cf74...dd81 and 4ce1a3efd081...c02a (two series), and STYLE was 6c041664efff...067a. Re-pinned again for the
# History card (K206, quick task 261215-p2u): 0 was 5061b50853de...dac0, 1 was 6e115b0479a9...007e, 4 was
# bb35488eb14a...3923, the lazy pages 13 and 130 were 21acc6f8d8e7...8e9d and f8e932b40191...9533 (plain) and
# 65d2cf2547f9...8567 and 724f9a599870...a971 (two series), STYLE was b11e3f373716...9ffc, SHIFT_STYLE dfd10d7ee03c...fe62,
# LAZY_STYLE d9c1f197ebe9...19e8, CONTEXT_STYLE 4daf71db91ba...5e82 and the lazy script 3e92dc428b5f...9036.
SHORT_PAGE_HASHES = {
    0: "b3738823496eccce5147a67a6a8263f3d45d3ac7211cca06f7053cf4e627aa15",
    1: "78fd2b537122e3a1783356bf9b4d56a86beeddee298ba7cc05b05df6bb64293b",
    4: "2765008dc465a6b9ca4899fecafacea0c45d775de15e7625096a6c256c899142",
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
LAZY_PAGE_HASHES = {  # observed after the lazy windows (quick 261214-jn1), nonce "n", the pages of ``lazy_render``
    "plain": {
        13: "0be5786f945d9425183a095fa8c119e770efb3f52788fee298dd01eaf2a2729a",
        130: "51655fe6722cf27bb93b80af7938ae35cd78c796589d49d981d6d3a37e176ae6",
    },
    "two": {
        13: "eb71dd77dc0831a73269effb202e56163500fc8b66020b03905ce3ff102238a4",
        130: "8cc9771cd2ba14c34085ab7c3fa4e059ce3e35db91c29cf4b06a7bebc2f452cc",
    },
}
# The Max wrapper of the page as the tree of fd9705a (before the change) wrote it, same inputs, same nonce.
HEAD_MAX_HASHES = {
    "plain": {13: "6bee2b571d5d6314ae7845cb752013a8c348e9665a09bb89f6f4cdc2766c6fcf", 130: HEAD_WRAPPER_HASHES["plain"]["max"]},
    "two": {13: "cc3de9c457a485ded2a7d88d1d948fb8d808071e16475ee35d22e276e93c756c", 130: HEAD_WRAPPER_HASHES["two"]["max"]},
}
LAZY_SCRIPT_SHA256 = "00f135228739db5a0590f7c13a153501a86033004d8afa58a7126e120d11c69b"  # the lazy script, K206 (it was 3e92dc428b5f...9036, K200)
# Observed after the last edit of the shift script (not planner values); the plain and context script variants are
# unchanged. The four styles were re-pinned for the History card (K206): they were STYLE b11e3f373716...9ffc,
# CONTEXT_STYLE 4daf71db91ba...5e82, SHIFT_STYLE dfd10d7ee03c...fe62 and LAZY_STYLE d9c1f197ebe9...19e8.
SHIFT_STYLE_HASH = "a31c56cb49218babde1c3e0b8b220488032b8fb836211acb91cb88c05b63b176"
LAZY_STYLE_HASH = "171d42db504cad0642eaaa83e0efdb1c5753135ea23783d1e7f1c526c4426e79"
STYLE_HASH = "0b45671f13468e63fc78075606822691e28d818ff1df89a75936e96547bd3041"
CONTEXT_STYLE_HASH = "5fd761d9d6b7e1de9356197cd9b6888a2d0bd37be24aee33c3ac37b4bde8033d"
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


def lazy_render(count: int, **kwargs) -> str:
    """The page ``chart.page_html`` serves: the Max chart, the controls and an empty holder for the windows (K197)."""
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


def render(count: int, **kwargs) -> str:
    """The page as it was before the windows were fetched: ``lazy_render`` with every window put back in its wrapper.

    Each body is built by ``svc_lazy.old_page`` from the same ``chart.window_for`` call the route makes, so the
    tests that read the wrappers of a page keep their assertions on the assembled text (K197).
    """
    page = lazy_render(count, **kwargs)
    if count == 0:
        return page
    return old_page(page, direct_points(fake_history(count)), EDGES, NAMES, "S", kwargs.get("context") or [])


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
    assert chart.SHIFT_STYLE.count("\n") == 11
    assert chart.SHIFT_STYLE == (
        ".shift{order:2}\n"
        ".shift button{display:inline-flex;align-items:center;gap:8px;padding:8px 14px;min-height:36px;border:1px solid #DDE1EE;border-radius:999px;background:#fff;color:#2B3150;font:inherit;font-size:13px}\n"
        ".shift-bar{display:flex;flex-wrap:wrap;align-items:center;gap:16px;padding:14px 16px;border-radius:14px;background:#F6F7FB}\n"
        ".shift-earlier{margin-right:-8px}\n"
        ".shift-slide{flex:1 1 280px;min-width:0;display:flex;flex-direction:column;gap:6px}\n"
        ".shift-slide label{font-size:13px}\n"
        ".shift input{width:100%;margin:0;accent-color:#3B4BDB}\n"
        ".shift-read{font-size:15px;font-weight:600;white-space:nowrap}\n"
        ".shift-note{margin:8px 0 0;font-size:13px;line-height:1.5}\n"
        ".shift-note[hidden]{display:block;visibility:hidden}\n"
        "@media (pointer:coarse),(hover:none){.shift button{min-width:44px;min-height:44px}.shift input{min-height:44px}}\n"
    )
    # K206: the group itself keeps no display rule (the hidden attribute hides it); the two flex rows lay the panel out
    # and the only space reserved is the one of the hidden note
    assert re.findall(r"display:[a-z-]+", chart.SHIFT_STYLE) == ["display:inline-flex", "display:flex", "display:flex", "display:block"]
    assert "display:none" not in chart.SHIFT_STYLE and not re.search(r"(^|\n)\.shift\{[^}]*display", chart.SHIFT_STYLE)
    assert "#shift" not in chart.SHIFT_STYLE and "select" not in chart.SHIFT_STYLE


def test_an_unknown_span_key_is_refused_by_shift_windows():
    points = chart_points(fake_history(30))
    with pytest.raises(ValueError):
        chart.shift_windows(points, "nope")
    with pytest.raises(ValueError):
        chart.shift_windows(points, "10y")
    assert chart.shift_windows(points, "1y") is not None


def test_the_page_style_is_pinned_and_the_other_style_and_script_variants_keep_their_head_bytes():
    assert sha(chart.STYLE) == STYLE_HASH
    assert sha(chart.CONTEXT_STYLE) == CONTEXT_STYLE_HASH
    assert sha(chart._script("n")) == PLAIN_SCRIPT_HASH
    assert sha(chart._script("n", context=True)) == CONTEXT_SCRIPT_HASH
    assert chart._script("n", lazy=False) == chart._script("n")
    assert chart._script("n", context=True, lazy=False) == chart._script("n", context=True)
    assert chart._script("n", lazy=True) == chart._script("n", context=True, lazy=True)
    assert chart._script("n", lazy=True) != chart._script("n")


# -- the tracer: one step through GET / -------------------------------------------------------------------


def test_thirteen_months_offer_exactly_one_earlier_window_that_is_the_renderer_output(db, repo_root):
    operations = long_history_operations(13)
    ops = make_ops(db, repo_root, operations=operations)
    history = ops.call("history", {})
    methodology = ops.call("methodology", {})
    text = long_page(db, repo_root, 13).text
    points = chart_points(history)
    assert [p.ref_period for p in points][:1] == ["2014-01"] and points[-1].ref_period == "2015-01"

    # the page holds no window: an empty holder, one wrapper (Max) and the two labels of the group
    assert '<div id="windows"></div>' in text and 'class="span win"' not in text
    assert text.count('<div class="span"') == 1 and list(wrapper_bodies(text)) == ["max"]
    assert text.index('<div id="windows">') < text.index('<div class="span" id="span-max"')
    assert groups_of(text)["1y"][0] == ["2014-01 to 2014-12", "2014-02 to 2015-01"]
    offered = chart.shift_windows(points, "1y")
    assert [w.first for w in offered.windows] == ["2014-01"] and offered.latest_first == "2014-02"

    # the route answers the one earlier window with the renderer output over the first twelve months
    reply = get(db, repo_root, window_url("1y", "2014-01"), operations=operations)
    assert reply.status_code == 200
    window_points = points[0:12]
    expected = svg.render_svg(
        window_points, edges=methodology.band_edges, names=methodology.band_names, standing_line=disclaimer.STANDING_LINE
    ).rstrip("\n")
    shown = [p.ref_period for p in window_points]
    assert shown[0] == "2014-01" and shown[-1] == "2014-12"
    window = chart.window_for(
        points, methodology.band_edges, methodology.band_names, disclaimer.STANDING_LINE, None, "1y", "2014-01", None
    )
    assert window.chart.rstrip("\n") == expected
    assert window.marks == chart.overlay_svg(shown)  # the marker overlay sits second
    assert reply.text == chart.window_xml(window) and expected in reply.text
    assert re.findall(r'class="axis-label"[^>]*>([^<]*)<', expected) == ["2014-01", "2014-12"]
    assert get(db, repo_root, window_url("1y", "2014-02"), operations=operations).status_code == 404  # the latest year

    backtest = re.findall(r'<polyline class="backtest" points="([^"]*)"', expected)
    live = re.findall(r'<polyline class="live" points="([^"]*)"', expected)
    assert len(backtest) == 1 and len(live) == 1
    assert (len(backtest[0].split()), len(live[0].split())) == (11, 1)
    pairs = backtest[0].split() + live[0].split()
    for j, pair in enumerate(pairs):
        x = f"{48 + j * 648 / 11:.2f}"
        y = f"{212 - float((j * 7) % 101) / 100 * 184:.2f}"
        assert pair == f"{x},{y}", j

    # the latest year is the route's span answer without a start, not a wrapper of the page (points 1 to 12)
    latest = get(db, repo_root, window_url("1y"), operations=operations)
    assert latest.status_code == 200
    assert re.findall(r'class="axis-label"[^>]*>([^<]*)<', first_svg(latest.text[latest.text.index("\n") + 1 :])) == [
        "2014-02",
        "2015-01",
    ]
    assert text.count('data-span="1y"') == 2  # the button and the group


def test_the_controls_are_one_hidden_range_group_after_the_hover_line(db, repo_root):
    text = long_page(db, repo_root, 13).text
    assert list(groups_of(text)) == ["1y"]
    labels, lines = groups_of(text)["1y"]
    assert labels == ["2014-01 to 2014-12", "2014-02 to 2015-01"]
    assert lines == [
        '<span class="shift-bar">',
        '<button type="button" class="shift-earlier" aria-label="Earlier">&larr;</button>',
        '<button type="button" class="shift-later" aria-label="Later">&rarr;</button>',
        '<span class="shift-slide">',
        '<label for="shift-1y-range" class="muted">Start month:</label>',
        '<input type="range" id="shift-1y-range" min="0" max="1" step="1" value="1" autocomplete="off">',
        "</span>",
        '<span class="shift-read" aria-hidden="true">2014-02 to 2015-01</span>',
        '<button type="button" class="shift-latest">Latest year</button>',
        "</span>",
        '<p class="shift-note muted" aria-live="polite" hidden>'
        "Shifted window: a view of stored history, not the latest year.</p>",
    ]
    opening = (
        '<div class="shift" id="shift-1y" role="group" aria-label="Shift the one year window" data-span="1y" '
        'data-windows="2014-01 to 2014-12,2014-02 to 2015-01" hidden>\n'
    )
    assert text.count(opening) == 1 and text.count('<div class="shift"') == 1
    hover = '<p id="hover" class="muted" aria-live="polite">Hover the chart for a month.</p>\n'
    assert text.index('<div id="spans"') < text.index('<div id="windows">') < text.index(hover)
    assert text.index(hover) + len(hover) == text.index(opening)  # K206: the group follows the hover line at once
    assert text.count('<input type="range"') == 1 and "<select" not in text and "<option" not in text
    for gone in ("shift-prev", "shift-next", "shift-from", 'id="shift"', 'id="shift-note"'):
        assert gone not in text, gone
    # K206: Earlier and Later are back as two buttons of the group (K190 had removed them, K192 item 3 kept their return open)
    assert text.count('aria-label="Earlier"') == 1 and text.count('aria-label="Later"') == 1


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
def test_the_lazy_page_without_context_has_the_pinned_bytes_and_the_head_max_wrapper(count):
    text = lazy_render(count)
    assert sha(text) == LAZY_PAGE_HASHES["plain"][count]
    assert head_wrapper_hashes(text)["max"] == HEAD_MAX_HASHES["plain"][count]  # the Max wrapper is the HEAD bytes
    assert '<div class="shift"' in text and '<div id="windows"></div>' in text
    assert text != render(count) and chart.SHIFT_STYLE in text


@pytest.mark.parametrize("count", [0, 1, 4, 12])
def test_short_pages_have_no_window_no_shift_and_the_plain_bytes(count):
    text = render(count)
    assert '<div id="windows"' not in text and 'class="shift"' not in text and "id=\"shift-" not in text
    assert "data-from" not in text and "win-" not in text
    assert chart._script("n") in text and chart.SHIFT_STYLE not in text
    if count in SHORT_PAGE_HASHES:
        assert sha(text) == SHORT_PAGE_HASHES[count]


def test_a_history_with_a_hostile_last_period_offers_no_shift():
    history = fake_history(30)
    history.points[-1].ref_period = "<img src=x>"
    text = chart.page_html(history=history, status=None, edges=EDGES, names=NAMES, standing_line="S", nonce="n")
    assert "<img" not in text
    assert chart.shift_windows(direct_points(history), "1y") is None and chart.shift_windows(direct_points(history), "5y") is None
    markup = re.sub(r"<script.*?</script>", "", text, flags=re.DOTALL)
    assert 'class="shift"' not in markup and "data-from" not in markup and "data-windows" not in markup
    assert chart._script("n", lazy=True) in text and chart.SHIFT_STYLE not in text


# -- the script under node ------------------------------------------------------------------------------------


def test_the_lazy_script_obeys_the_page_rules():
    script = script_body(chart._script("n", lazy=True))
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
        "/v1/chart/window?span=",
        "DOMParser",
        "importNode",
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
    for old in ("shift-from", "shift-prev", "shift-next", "Earlier", "Later"):
        assert old not in script, old
    # K206: the groups find their three buttons by class (the Latest button was the first button of its group)
    for hook in ("'.shift-earlier'", "'.shift-later'", "'.shift-latest'"):
        assert script.count(hook) == 1, hook
    assert "g.querySelector('button')" not in script
    assert script.isascii()


@pytest.mark.skipif(NODE is None, reason="node is not installed")
@pytest.mark.parametrize("context_variant", [False, True])
def test_node_accepts_the_lazy_script(tmp_path, context_variant):
    path = tmp_path / "page.js"
    path.write_text(script_body(chart._script("n", context=context_variant, lazy=True)), encoding="utf-8")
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
    operations = long_history_operations(13)
    text = long_page(db, repo_root, 13).text
    labels, _lines = groups_of(text)["1y"]
    assert labels == ["2014-01 to 2014-12", "2014-02 to 2015-01"]
    page, script = page_tree(text)
    replies = {}
    for start in (None, "2014-01"):  # the replies of the real route for the two windows of the page
        url = window_url("1y", start)
        body = get(db, repo_root, url, operations=operations).text
        replies[url] = {"status": 200, "body": body, "tree": reply_tree(body)}
    release = {"op": "change", "span": "1y"}
    state = summarize(
        run(
            tmp_path,
            script,
            page,
            replies,
            [
                scenario("start on the latest year", "#span=1y"),
                scenario("preview", "#span=1y", *drag("1y", [0])),
                scenario("release", "#span=1y", *drag("1y", [0]), release, {"op": "hashchange"}),
                scenario("back to the latest", "#span=1y&from=2014-01", *drag("1y", [1]), release),
                scenario("latest button", "#span=1y&from=2014-01", {"op": "latest", "span": "1y"}),
                scenario("the latest start in the hash", "#span=1y&from=2014-02"),
                scenario("hostile start", "#span=1y&from=2014-03"),
            ],
        )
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
    assert window_url("1y", "2014-01") in preview["fetches"]  # the window came from the route, once
    released = state["release"]
    assert (released["hash"], released["writes"]) == ("#span=1y&from=2014-01", 1)
    assert released["snap"]["wraps"] == ["win-1y-2014-01"]
    assert (state["back to the latest"]["hash"], state["back to the latest"]["writes"]) == ("#span=1y", 1)
    assert (state["latest button"]["hash"], state["latest button"]["writes"]) == ("#span=1y", 1)
    assert state["the latest start in the hash"]["snap"] == state["start on the latest year"]["snap"]
    assert state["hostile start"]["snap"]["wraps"] == ["max"] and state["hostile start"]["writes"] == 0
    assert all(url in replies or url == "/v1/history" for run_ in state.values() for url in run_["fetches"])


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
        "#span=bogus",
        f"#span=bogus&ctx={key}",
    ]


FULL = 154  # the months of the history every stub DOM scenario reads: the page, the replies and the hover all come from it


def descend(node: dict):
    yield node
    for kid in node.get("kids", []):
        if "tag" in kid:
            yield from descend(kid)


def node_page(with_ctx: bool, groups: list[dict]) -> tuple[dict, str]:
    """The served lazy page as a tree for the stub DOM; the range groups named in ``groups`` carry the labels given.

    The page is the real one for ``FULL`` months. Only the labels of a group (and the range that follows them) are
    replaced, so a scenario can work with four positions as the earlier tests of this file did.
    """
    tree, script = page_tree(lazy_render(FULL, context=two_series() if with_ctx else None))
    for node in descend(tree):
        classes = node.get("attrs", {}).get("class", "").split()
        if node.get("tag") != "div" or "shift" not in classes:
            continue
        found = [g for g in groups if g["span"] == node["attrs"]["data-span"]]
        if not found:
            continue
        labels, last = found[0]["labels"], len(found[0]["labels"]) - 1
        node["attrs"]["data-windows"] = ",".join(labels)
        for part in descend(node):
            attrs = part.get("attrs", {})
            if part.get("tag") == "input":
                attrs["max"], attrs["value"] = str(last), str(last)
            if "shift-read" in attrs.get("class", "").split():
                part["kids"] = [{"text": labels[last]}]
            if part.get("tag") == "button":
                attrs["disabled"] = ""
    return tree, script


def wrapper_key(span: str, start: str | None) -> str:
    return span if start is None else f"win-{span}-{start}"


def shaped(body: str, keep: list[str], ctx: str | None) -> str:
    """A real reply with the series it offers cut down to ``keep`` (a window whose months lack a series)."""
    available = ",".join(key for key in SERIES_KEYS if key in keep)
    body = re.sub(r' data-available="[^"]*"', f' data-available="{available}"', body, count=1)
    if ctx is not None and ctx not in keep:
        body = re.sub(r' data-ctx="[^"]*"', "", body, count=1)
        body = re.sub(r'<g class="ctx" data-series="[^"]*">.*?</g>\n', "", body, flags=re.DOTALL)
        body = re.sub(r'<desc class="ctx-legend"[^>]*>.*?</desc>\n', "", body, flags=re.DOTALL)
    return body


def node_replies(with_ctx: bool, groups: list[dict], layout: dict | None) -> dict:
    """The reply of the real window route (``chart.window_for`` and ``chart.window_xml``) for every url a scenario asks."""
    points = direct_points(fake_history(FULL))
    series = [ramp(months_from(FULL), key=key) for key in SERIES_KEYS] if with_ctx else []
    asks = [("max", None), ("10y", None)]
    for group in groups:
        asks += [(group["span"], None)] + [(group["span"], label[:7]) for label in group["labels"][:-1]]
    replies = {}
    for span, start in asks:
        for ctx in [None, *(SERIES_KEYS if with_ctx else [])]:
            window = chart.window_for(points, EDGES, NAMES, "S", series, span, start, ctx)
            assert window is not None, (span, start, ctx)
            body = chart.window_xml(window)
            if with_ctx:
                keep = SERIES_KEYS if layout is None else layout.get(wrapper_key(span, start), [])
                body = shaped(body, keep, ctx)
            replies[window_url(span, start, ctx)] = {"status": 200, "body": body, "tree": reply_tree(body)}
    return replies


def old_wrap(token: str) -> str:
    """``span|from`` as the stub DOM reports a wrapper, to the key the earlier tests of this file used."""
    span, _, start = token.partition("|")
    return f"win-{span}-{start}" if start else span


def old_snap(new: dict) -> dict:
    """The state of a stub DOM run, in the shape these tests assert on (the groups, the buttons, the layers shown)."""
    return {
        "wraps": [old_wrap(t) for t in new["wraps"]],
        "pressedSpan": new["pressed"],
        "visible": [f"{kind}:{old_wrap(token)}:{series}" for kind, token, series in (v.split(":") for v in new["visible"])],
        "pressedCtx": new["ctxPressed"],
        "disabled": new["ctxDisabled"],
        "noteHidden": new["ctxNoteHidden"],
        "groups": {
            span: {
                "hidden": g["hidden"],
                "value": g["value"],
                "read": g["read"],
                "valuetext": g["valuetext"],
                "latest": g["latestDisabled"],
                "noteHidden": g["noteHidden"],
            }
            for span, g in new["groups"].items()
        },
    }


def hover_hash(key: str) -> str:
    if key == "max":
        return ""
    if key.startswith("win-"):
        _w, span, start = key.split("-", 2)
        return f"#span={span}&from={start}"
    return f"#span={key}"


def summarize(done: dict) -> dict:
    """Per scenario: the state after the last operation, the hash, the writes, and one record per operation."""
    out = {}
    for name, result in done.items():
        steps = result["steps"]
        out[name] = {
            "snap": old_snap(steps[-1]["snap"]),
            "hash": result["hash"],
            "writes": sum(step["writes"] for step in steps),
            "events": [
                {"fetches": step["fetches"], "hashWrites": step["writes"], "snap": old_snap(step["snap"])}
                for step in steps[1:]
            ],
            "fetches": [url for step in steps for url in step["fetches"]],
            "initial": old_snap(steps[0]["snap"]),
        }
    return out


def run_node(folder: Path, with_ctx: bool, **cfg_parts) -> dict:
    """Run the served lazy script once under the stub DOM for each scenario, and return the states these tests read.

    Every request is answered with the real reply of the window route for that url (``node_replies``); the
    scenario names, the hashes and the operations are those of the earlier tests of this file. ``series`` is the
    layout of the series each window offers (a key of ``wrapper_key``), ``reloads`` the hashes of the timer runs and
    ``hover`` the periods the history operation returns.
    """
    groups = cfg_parts.get("groups", GROUPS)
    page, script = node_page(with_ctx, groups)
    replies = node_replies(with_ctx, groups, cfg_parts.get("series") if with_ctx and cfg_parts.get("series") else None)
    history = [{"ref_period": p, "display": "d", "band": "b", "backtest": True} for p in cfg_parts.get("hover") or []]
    scenarios = list(cfg_parts.get("scenarios", []))
    reloads = list(cfg_parts.get("reloads", []))
    scenarios += [{"name": "reload " + h, "hash": h, "ops": [{"op": "timer"}]} for h in reloads]
    hovers = []
    if cfg_parts.get("hover"):
        hovers = [
            "max", "10y", "5y", "1y",
            *["win-1y-" + g[:7] for g in next(x for x in groups if x["span"] == "1y")["labels"][:-1]],
            *["win-5y-" + g[:7] for g in next(x for x in groups if x["span"] == "5y")["labels"][:-1]],
        ]  # fmt: skip
        scenarios += [
            {"name": "hover " + k, "hash": hover_hash(k), "ops": [{"op": "hover", "key": old_hover(k), "x": x} for x in (48, 696)]}
            for k in hovers
        ]
    done = run(folder, script, page, replies, scenarios, history=history)
    out = summarize(done)
    fresh = [
        {"name": "fresh " + h, "hash": done["reload " + h]["hash"], "ops": []} for h in reloads
    ]
    again = run(folder, script, page, replies, fresh, history=history) if fresh else {}
    for h in reloads:
        timed = done["reload " + h]
        out["reload " + h] = {
            "delay": chart.RELOAD_MS if chart.RELOAD_MS in timed["timers"] else None, "timers": timed["timers"].count(chart.RELOAD_MS), "reloads": timed["reloads"], "hash": timed["hash"],
            "same": old_snap(again["fresh " + h]["steps"][0]["snap"]) == old_snap(timed["steps"][0]["snap"]),
            "snapshot": old_snap(timed["steps"][0]["snap"]),
        }  # fmt: skip
    if hovers:
        out["hover"] = {
            k: [done["hover " + k]["steps"][i]["snap"]["hoverText"] for i in (1, 2)] for k in hovers
        }
        out["hover"]["lines"] = done["hover max"]["steps"][0]["snap"]["lines"]
    return out


def old_hover(key: str) -> str:
    """The ``span|from`` token of the wrapper whose key the earlier tests used."""
    if key.startswith("win-"):
        _w, span, start = key.split("-", 2)
        return f"{span}|{start}"
    return key + "|"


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
        "#span=bogus",
        f"#span=bogus&ctx={SERIES_KEYS[0]}",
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
    asked = [url for url in run["fetches"] if url != "/v1/history"]
    assert len(asked) == len(set(asked))
    assert set(asked) <= {window_url("5y", start) for start in [None, *STARTS_5Y[:-1]]}
    for i, event in enumerate(run["events"]):
        position = i % 4
        assert event["hashWrites"] == 0
        assert event["snap"]["wraps"] == [shown_key("5y", STARTS_5Y, position)]
        assert event["snap"]["groups"]["5y"] == at_position(position, "5y")
        assert event["snap"]["groups"]["1y"]["hidden"] is True
        assert with_ctx or event["snap"]["visible"] == []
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


def shown_key(span: str, starts: list[str], position: int) -> str:
    """The key of the window in view at ``position``: the last position is the latest window, with no start."""
    return span if position == len(starts) - 1 else f"win-{span}-{starts[position]}"


def test_a_drag_only_toggles_which_fetched_window_is_shown(node_state):
    with_ctx, state = node_state
    run = state["twenty input events"]
    assert len(run["events"]) == 20
    assert run["writes"] == 0 and run["hash"] == "#span=1y"  # nothing is written until the release
    asked = [url for url in run["fetches"] if url != "/v1/history"]
    assert len(asked) == len(set(asked))  # a window is fetched once, then only shown or hidden
    assert set(asked) <= {window_url("1y", start) for start in [None, *STARTS[:-1]]}
    for i, event in enumerate(run["events"]):
        position = i % (LAST + 1)
        assert event["hashWrites"] == 0
        assert event["snap"]["wraps"] == [shown_key("1y", STARTS, position)]  # one window in view, the others hidden
        assert event["snap"]["groups"]["1y"] == at_position(position)  # the read-out and the aria-valuetext follow
        assert with_ctx or event["snap"]["visible"] == []
    # the 20 events move the range over positions 0 to 3 and back: the last one is position (19 % 4) = 3
    assert run["snap"]["wraps"] == ["1y"] and run["snap"]["groups"]["1y"] == at_position(LAST)


def test_a_release_writes_the_hash_once_after_the_input_events_and_a_hashchange_changes_nothing(node_state):
    _with_ctx, state = node_state
    run = state["drag then release then hashchange"]
    events = run["events"]
    assert [e["hashWrites"] for e in events] == [0, 0, 0, 1, 0]  # three inputs, the release, the hashchange
    assert run["hash"] == "#span=1y&from=2014-03"
    assert run["snap"]["groups"]["1y"] == at_position(2) and run["snap"]["wraps"] == ["win-1y-2014-03"]
    assert events[3]["fetches"] == [] and events[3]["snap"] == events[2]["snap"]  # the release only writes the hash
    assert events[4]["fetches"] == [] and events[4]["snap"] == events[3]["snap"]  # the window in view is already the one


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


def without_boxes(body: str) -> str:
    """A lazy wrapper without the empty boxes that wait for a layer."""
    return re.sub(r'<div class="ctx" data-series="[^"]+" hidden></div>\n', "", body)


def without_layers(body: str) -> str:
    return re.sub(r"\n{2,}", "\n", LEGEND.sub("", LAYER.sub("", body))).strip("\n")


@pytest.mark.parametrize("count", [13, 130])
def test_the_lazy_page_with_two_series_has_the_pinned_bytes_and_the_head_max_wrapper(count):
    text = lazy_render(count, context=two_series())
    assert sha(text) == LAZY_PAGE_HASHES["two"][count]
    lazy = wrapper_bodies(text)["max"]
    assert lazy.count('<div class="ctx" data-series="') == (1 if count == 13 else 2)  # an empty box per usable series
    assert "ctx-line" not in lazy and "ctx-legend" not in lazy
    # the Max wrapper as the page held it (chart, markers, layers, legends) is the HEAD bytes ...
    assert head_wrapper_hashes(render(count, context=two_series()))["max"] == HEAD_MAX_HASHES["two"][count]
    held = wrapper_bodies(render(count, context=two_series()))["max"]
    # ... and the lazy wrapper is that wrapper with the layers left to the route: the chart and the markers are equal
    assert without_boxes(lazy) == without_layers(held)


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
    env = {"GLI_CONTEXT": "1"}
    layered = get(db, repo_root, "/", operations=operations, env=env).text
    plain = get(db, repo_root, "/", operations=operations).text
    reply = get(db, repo_root, window_url("1y", "2014-01", key), operations=operations, env=env)
    assert reply.status_code == 200
    body = reply.text
    root = ET.fromstring(body)
    assert (root.get("data-from"), root.get("data-ctx"), root.get("data-available")) == ("2014-01", key, key)
    found = re.search(rf'<g class="ctx" data-series="{key}">\n(<svg .*?</svg>)\n</g>', body, re.DOTALL)
    assert found and list(layers_of(f'<div class="ctx" data-series="{key}" hidden>\n{found.group(1)}\n</div>')) == [key]
    (line,) = polylines(found.group(1))
    assert line[0][1] == "204.00" and line[-1][1] == "36.00" and len(line) == 12
    words = chart.CONTEXT_TEXT[key]
    sentence = (
        f"{words.name}: {words.basis}, rebased to 100 at 2014-01, on its own right-hand scale. "
        f"Context only: not a forecast and not part of the index. Source: {words.source}."
    )
    legend = re.search(rf'<desc class="ctx-legend" data-series="{key}">(.*?)</desc>', body, re.DOTALL)
    assert legend and html.unescape(legend.group(1)) == sentence

    # the page keeps its Max wrapper (with empty boxes where the layers will go), and the window is the plain one plus the layer
    assert without_boxes(wrapper_bodies(layered)["max"]) == wrapper_bodies(plain)["max"]
    plain_reply = get(db, repo_root, window_url("1y", "2014-01"), operations=operations).text
    assert plain_reply.split("\n", 1)[1].rsplit("</svg>\n", 1)[0] in body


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
    for event, new in ((first, "win-1y-2014-02"), (second, "win-1y-2014-03"), (third, "win-1y-2014-01")):
        assert event["snap"]["wraps"] == [new]  # one window in view
        assert all(item.split(":")[1] == new for item in event["snap"]["visible"])  # a layer is shown only inside it
        assert all(f"ctx={K1}" in url for url in event["fetches"])  # the chosen series rides on every request
        assert event["hashWrites"] == 0
    assert first["snap"]["visible"] == [f"layer:win-1y-2014-02:{K1}", f"legend:win-1y-2014-02:{K1}"]  # layer and legend
    assert second["snap"]["visible"] == []  # the window of position 2 holds no layer
    assert third["snap"]["visible"] == run["snap"]["visible"]
    assert release["snap"] == third["snap"] and release["fetches"] == [] and release["hashWrites"] == 1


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
        '<span class="shift-bar">',
        '<button type="button" class="shift-earlier" aria-label="Earlier">&larr;</button>',
        '<button type="button" class="shift-later" aria-label="Later">&rarr;</button>',
        '<span class="shift-slide">',
        '<label for="shift-5y-range" class="muted">Start month (yearly steps):</label>',
        '<input type="range" id="shift-5y-range" min="0" max="8" step="1" value="8" autocomplete="off">',
        "</span>",
        '<span class="shift-read" aria-hidden="true">2021-11 to 2026-10</span>',
        '<button type="button" class="shift-latest">Latest five years</button>',
        "</span>",
        '<p class="shift-note muted" aria-live="polite" hidden>'
        "Shifted window: a view of stored history, not the latest five years.</p>",
    ]
    one_labels, one_lines = groups_of(page154)["1y"]
    assert len(one_labels) == 143 and 'max="142" step="1" value="142"' in one_lines[5]
    opening = (
        '<div class="shift" id="shift-5y" role="group" aria-label="Shift the five year window" data-span="5y" '
        f'data-windows="{",".join(labels)}" hidden>\n'
    )
    assert page154.count(opening) == 1
    first = page154.index('<div class="shift" id="shift-1y"')
    assert page154.index('<div id="overlays"') < page154.index('<div id="windows">') < first < page154.index(opening)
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


def lazy_page_of(history, **kwargs) -> str:
    return chart.page_html(history=history, status=None, edges=EDGES, names=NAMES, standing_line="S", nonce="n", **kwargs)


def page_of(history, **kwargs) -> str:
    """The page of ``lazy_page_of`` with its windows put back in their wrappers (as ``render`` does)."""
    page = lazy_page_of(history, **kwargs)
    return old_page(page, direct_points(history), EDGES, NAMES, "S", kwargs.get("context") or [])


def offers(history, span: str, start: str) -> bool:
    """Whether the route would answer 200 for this start: ``chart.window_for`` is what the route calls."""
    window = chart.window_for(direct_points(history), EDGES, NAMES, "S", None, span, start, None)
    return window is not None


def test_a_hostile_middle_period_gives_no_window_that_covers_it_and_the_lists_agree():
    periods = months_from(40)
    periods[20] = '<img src=x onerror=alert(1)>"&'
    history = history_with(periods)
    text = page_of(history)
    assert "<img" not in text.replace("&lt;img", "")
    offered = [o for o in range(28) if o + 12 <= 20 or o > 20]
    assert [m for m, _s, _b in windows_of(text)] == [periods[o] for o in offered]
    assert [label[:7] for label in groups_of(text)["1y"][0]] == [periods[o] for o in offered] + [periods[28]]
    assert [w.first for w in chart.shift_windows(direct_points(history), "1y").windows] == [periods[o] for o in offered]
    assert [o for o in range(28) if offers(history, "1y", periods[o])] == offered  # the starts the route answers
    assert text.count("<script") == 1
    lazy = lazy_page_of(history)
    assert [label[:7] for label in groups_of(lazy)["1y"][0]] == [periods[o] for o in offered] + [periods[28]]
    assert "<img" not in lazy.replace("&lt;img", "") and lazy.count("<script") == 1


def test_a_missing_month_gives_no_window_across_the_gap_and_the_starts_stay_in_order():
    periods = months_from(41)
    del periods[20]
    history = history_with(periods)
    text = page_of(history)
    offered = [
        o
        for o in range(len(periods) - 12)
        if periods[o : o + 12] == months_from(12, int(periods[o][:4]), int(periods[o][5:]))
    ]
    found = [m for m, _s, _b in windows_of(text)]
    assert found == [periods[o] for o in offered]
    assert [label[:7] for label in groups_of(text)["1y"][0]] == [*found, periods[-12]]
    assert found == sorted(found)
    assert 0 < len(found) < len(periods) - 12
    assert [o for o in range(len(periods) - 12) if offers(history, "1y", periods[o])] == offered  # 404 across the gap


def test_a_hostile_middle_period_gives_no_five_year_window_that_covers_it_and_the_lists_agree():
    periods = months_from(100)
    periods[20] = '<img src=x onerror=alert(1)>"&'
    history = history_with(periods)
    text = page_of(history)
    assert "<img" not in text.replace("&lt;img", "")
    offered = [o for o in range(0, 40, 12) if o + 60 <= 20 or o > 20]
    assert offered == [24, 36]
    found = windows_of(text, "5y")
    assert [m for m, _s, _b in found] == [periods[o] for o in offered]
    labels, lines = groups_of(text)["5y"]
    assert [label[:7] for label in labels] == [periods[o] for o in offered] + [periods[40]]
    assert f'max="{len(offered)}"' in lines[5] and f'value="{len(offered)}"' in lines[5]
    assert [w.first for w in chart.shift_windows(direct_points(history), "5y").windows] == [periods[o] for o in offered]
    assert [o for o in range(0, 40, 12) if offers(history, "5y", periods[o])] == offered  # the starts the route answers
    one = [o for o in range(88) if o + 12 <= 20 or o > 20]
    assert [m for m, _s, _b in windows_of(text)] == [periods[o] for o in one]
    assert text.count("<script") == 1


def test_a_missing_month_gives_no_five_year_window_across_the_gap():
    periods = months_from(100)
    del periods[20]
    history = history_with(periods)
    text = page_of(history)
    offered = [
        o
        for o in range(0, len(periods) - 60, 12)
        if periods[o : o + 60] == months_from(60, int(periods[o][:4]), int(periods[o][5:]))
    ]
    assert offered == [24, 36]
    assert [m for m, _s, _b in windows_of(text, "5y")] == [periods[o] for o in offered]
    labels, _lines = groups_of(text)["5y"]
    assert [label[:7] for label in labels] == [periods[o] for o in offered] + [periods[-60]]
    assert [o for o in range(0, len(periods) - 60, 12) if offers(history, "5y", periods[o])] == offered


def test_a_gap_inside_the_latest_sixty_months_but_outside_the_latest_twelve_gives_a_one_year_group_only():
    periods = months_from(100)
    del periods[70]
    history = history_with(periods)
    lazy = lazy_page_of(history)
    assert list(groups_of(lazy)) == ["1y"]  # only the one year group is on the page
    assert all(not offers(history, "5y", period) for period in periods)  # the route answers 404 for every 5y start
    assert any(offers(history, "1y", period) for period in periods)
    text = page_of(history)
    assert list(groups_of(text)) == ["1y"]
    assert windows_of(text, "5y") == [] and len(windows_of(text)) > 0
    assert 'id="shift-5y' not in text and 'id="win-5y-' not in text
    assert 'data-span="5y"' in text  # the five year span itself is still offered, without its shift


def test_a_hostile_last_period_gives_the_page_without_any_shift_group():
    periods = months_from(130)
    periods[-1] = '"><script>alert(2)</script>'
    history = history_with(periods)
    text = lazy_page_of(history)
    markup = re.sub(r"<script.*?</script>", "", text, flags=re.DOTALL)
    for absent in ('id="windows"></div>\n<div class="span win"', 'class="shift"', "shift-", "data-windows", "win-"):
        assert absent not in markup
    assert chart.SHIFT_STYLE not in text
    assert chart._script("n", lazy=True) in text  # the lazy script is the one on the page (it holds the layers)
    assert text.count("<script") == 1 and "alert(2)</script" not in text
    assert not any(offers(history, span, period) for span in ("1y", "5y") for period in periods)  # the route: 404


def test_a_page_whose_latest_year_has_a_gap_offers_no_shift():
    periods = months_from(40)
    del periods[35]
    history = history_with(periods)
    text = lazy_page_of(history)
    markup = re.sub(r"<script.*?</script>", "", text, flags=re.DOTALL)
    assert 'class="shift"' not in markup and "data-windows" not in markup
    assert chart._script("n", lazy=True) in text
    assert not any(offers(history, "1y", period) for period in periods)  # the route answers 404 for every start
    assert '<div id="windows"' not in page_of(history)


def periods_of(history) -> list[str]:
    return [p.ref_period for p in history.points]


def assert_replies_are_clean(history, context, span: str, starts: list[str], hostile: str) -> None:
    """The reply of the window route for each start, with and without the layer: well formed, no raw hostile text."""
    points = direct_points(history)
    for start in starts:
        for key in (None, *(s.key for s in context)):
            window = chart.window_for(points, EDGES, NAMES, "S", context, span, start, key)
            assert window is not None, (span, start, key)
            body = chart.window_xml(window)
            reply_tree(body)  # well formed xml: raises otherwise
            for raw in (hostile, "<b>x</b>", "alert(3)</", "<img"):
                assert raw not in body
            assert "<script" not in body and " onerror" not in body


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
    lazy = lazy_page_of(history, context=[series])
    assert all(raw not in lazy for raw in (hostile, "<b>x</b>", "alert(3)</", "<img"))
    assert "alert" not in "".join(GROUP.findall(lazy)[0]) and lazy.count("<script") == 1
    assert_replies_are_clean(history, [series], "1y", [periods_of(history)[o] for o in (0, 5, 17)], hostile)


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
    lazy = lazy_page_of(history, context=[series])
    assert all(raw not in lazy for raw in (hostile, "<b>x</b>", "alert(3)</", "<img"))
    assert "alert" not in "".join("".join(parts) for parts in GROUP.findall(lazy)) and lazy.count("<script") == 1
    assert_replies_are_clean(history, [series], "5y", [periods_of(history)[o] for o in (0, 12, 36)], hostile)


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
    assert windows_of(text) == [] and '<div id="windows"></div>' in text  # the page holds no window, the route does
    assert len(groups_of(text)["1y"][0]) == 28 + 1
    assert chart._script(script_nonce, lazy=True) in text and text.count(chart.SHIFT_STYLE) == 1
    assert_nothing_external(text)


# -- the byte cost, decided and guarded ------------------------------------------------------------------------


def test_the_page_at_154_months_stays_under_the_byte_budget():
    # The page ships the Max chart, the controls and an empty holder (K197); the windows are fetched. These are the P11
    # budgets of the lazy page, regression guards on fixed synthetic histories, not limits: the page was about
    # 1.95 MB at 154 months with five series before the windows were fetched, and the first limit of this guard
    # (K185, K187) was 2,000,000. Nothing is raised without the owner.
    five = lazy_render(154, context=five_series())
    size = len(five.encode("utf-8"))
    print(f"page bytes with five series: {size}")
    assert size < 38_000
    assert 'class="span win"' not in five and windows_of(five) == [] and '<div id="windows"></div>' in five
    assert list(wrapper_bodies(five)) == ["max"] and len(groups_of(five)["1y"][0]) == 142 + 1
    plain = lazy_render(154)
    plain_size = len(plain.encode("utf-8"))
    print(f"page bytes without context: {plain_size}")
    assert plain_size < 36_000 and 'class="span win"' not in plain
    long = lazy_render(310, context=five_series())
    long_size = len(long.encode("utf-8"))
    print(f"page bytes with five series at 310 months: {long_size}")
    assert long_size < 46_000 and 'class="span win"' not in long
    assert '<div id="windows"' not in lazy_render(12) and '<div id="windows"' not in lazy_render(12, context=two_series())


def test_five_series_the_buttons_list_is_none_then_every_key_in_order(page154_five):
    assert re.findall(r'data-ctx="([^"]*)"', page154_five) == ["none", *KEYS]
    assert "<button" not in windows_block(page154_five)


def test_five_series_every_window_equals_the_direct_calls(page154_five, db, repo_root, monkeypatch):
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
    # every window with every series, by direct call: the layer and the sentence are those of ``context_layers``
    for span, months, offsets in (("1y", 12, range(142)), ("5y", 60, FIVE_OFFSETS_154)):
        for offset in offsets:
            records = {r.key: r for r in chart.context_layers(periods[offset : offset + months], context_series)}
            for series in context_series:
                window = chart.window_for(points, EDGES, NAMES, "S", context_series, span, periods[offset], series.key)
                assert window is not None
                assert tuple(window.available) == tuple(k for k in KEYS if k in records), (span, offset)
                if series.key in records:
                    assert window.layer.svg == records[series.key].svg and window.layer.sentence == records[series.key].sentence
                else:
                    assert window.layer is None
                reply_tree(chart.window_xml(window))
    # the real route for the first, the middle and the last start of each span with each series: equal to the direct calls
    monkeypatch.setattr(view, "page_series", lambda _settings: five_series())
    operations = long_history_operations(154)
    ops = make_ops(db, repo_root, operations=operations)
    methodology = ops.call("methodology", {})
    served = chart_points(ops.call("history", {}))
    for span, offsets in (("1y", (0, 70, 141)), ("5y", (FIVE_OFFSETS_154[0], FIVE_OFFSETS_154[4], FIVE_OFFSETS_154[-1]))):
        for offset in offsets:
            for series in [None, *context_series]:
                key = None if series is None else series.key
                reply = get(db, repo_root, window_url(span, periods[offset], key), operations=operations)
                assert reply.status_code == 200
                window = chart.window_for(
                    served,
                    methodology.band_edges,
                    methodology.band_names,
                    disclaimer.STANDING_LINE,
                    context_series,
                    span,
                    periods[offset],
                    key,
                )
                assert reply.text == chart.window_xml(window), (span, offset, key)


# -- the pins, observed after the last script edit -------------------------------------------------------------


def test_the_new_style_and_script_are_pinned_and_the_other_variants_stay():
    assert sha(chart.SHIFT_STYLE) == SHIFT_STYLE_HASH and sha(chart.LAZY_STYLE) == LAZY_STYLE_HASH
    lazy = chart._script("n", lazy=True)
    assert sha(lazy) == LAZY_SCRIPT_SHA256  # the pin of the lazy script (nonce "n"), the one of test_svc_chart_lazy
    assert lazy == chart._script("n", context=True, lazy=True)
    assert sha(chart.STYLE) == STYLE_HASH and sha(chart.CONTEXT_STYLE) == CONTEXT_STYLE_HASH
    assert sha(chart._script("n")) == PLAIN_SCRIPT_HASH and sha(chart._script("n", context=True)) == CONTEXT_SCRIPT_HASH


def test_the_lazy_script_has_no_series_key_no_markup_sink_no_double_slash_and_no_on_property():
    script = script_body(chart._script("n", lazy=True))
    for key in KEYS:
        assert key not in script
    for sink in ("innerHTML", "outerHTML", "insertAdjacentHTML", "document.write", "eval(", "new Function"):
        assert sink not in script
    assert "//" not in script and not re.search(r"\.on[a-z]+\b", script)
