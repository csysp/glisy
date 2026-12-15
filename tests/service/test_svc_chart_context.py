"""The chart page index overlay, slice 2 of 3 (quick 261213-008): hidden context layers and the switcher.

Everything runs offline. The context file is filled through ``refresh_all`` from synthetic bodies, the
page is read through Starlette's ``TestClient``, and the expected geometry is written out here from the
formulas, never taken from the code under test.
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
import logging
import re
import shutil
import subprocess
from pathlib import Path
from types import SimpleNamespace as NS

import pytest
from svc_context import (
    ALL_KEYS,
    RUN_AT,
    YAHOO_HOST,
    context_transport,
    seed_context,
    seed_yahoo,
    standard_bodies,
    yahoo_body,
    yahoo_doc,
)
from svc_lazy import old_page
from svc_stores import METHODOLOGY, context
from svc_support import FakeClock
from svc_surfaces import rest_call, rest_client
from svc_worlds import combined_world, world_copy

from gli import chart, svg
from gli.api import build_app
from gli.config import load_settings
from gli.context import fred_context, refresh, view, yahoo_context
from gli.context import store as context_store
from gli.httpclient import PoliteClient
from gli.operations import OPERATIONS, Ops

HOSTS = ("127.0.0.1:*",)
EDGES = (16.0, 31.0, 69.0, 84.0)
NAMES = ("A", "B", "C", "D", "E")

# sha256 of page_html(...) at HEAD 1afc155, per history length, and for no history (see the plan). The 13 and 130
# entries were re-pinned for the range controls (windows, scroll-bar groups, style suffix, shift script) and again
# for the lazy page (K197, quick task 261214-jn1): 13 was 147b3ad6...1efa38 and 130 was 0fbd7d64...e2272 when the
# page held every window; a page of more than twelve months now holds the Max chart and fetches the rest. The
# wrapper bytes of the old page are still pinned (HEAD_WRAPPER_HASHES below). All five were re-pinned for the page
# shell (K203, quick task 261214-sev: the header, the hero, the early readings, the pillars and the footer round the
# chart section, and the new style) and again for the History card (K206, quick task 261215-p2u: the new style and
# the shift groups); the K203 values were 1 6e115b0479a9...007e, 4 bb35488eb14a...3923, 13 21acc6f8d8e7...8e9d,
# 130 f8e932b40191...9533 and 0 5061b50853de...dac0.
PAGE_HASHES = {
    1: "78fd2b537122e3a1783356bf9b4d56a86beeddee298ba7cc05b05df6bb64293b",
    4: "2765008dc465a6b9ca4899fecafacea0c45d775de15e7625096a6c256c899142",
    13: "0be5786f945d9425183a095fa8c119e770efb3f52788fee298dd01eaf2a2729a",
    130: "51655fe6722cf27bb93b80af7938ae35cd78c796589d49d981d6d3a37e176ae6",
    0: "b3738823496eccce5147a67a6a8263f3d45d3ac7211cca06f7053cf4e627aa15",
}
HEAD_WRAPPER = re.compile(
    r'<div class="span" id="span-([^"]+)" data-span="([^"]+)" data-months="(\d+)"( hidden)?>\n(.*?)\n</div>\n'
    r'(?=<div class="span"|<p id="hover")',
    re.DOTALL,
)
# The HEAD wrapper bytes of the 130-month page without context (the same values test_svc_chart_shift.py pins).
HEAD_WRAPPER_HASHES = {
    "max": "dccce31e311766be0bc35629af3dd15bb74686ee40b3f77aaf9d9c7658b8ffef",
    "10y": "9fae59d0484a47562fb845c0ee97504abe964b6cc0cc37197528918148ee97cc",
    "5y": "80e12f22e37365a16e9ec11388e5689f396dddd522299b88899d48deeacf9022",
    "1y": "496c6d331d467d66e5b7fbb3e1748af527bf4a87997806e9d7ac86d9da1e138e",
}
STYLE_HASH = "0b45671f13468e63fc78075606822691e28d818ff1df89a75936e96547bd3041"  # K206; it was b11e3f373716...9ffc (K203) and 6c041664efff...067a
PLAIN_SCRIPT_HASH = "b15c70994d7fb8a7139475e94afba37cd8a7d294fccbd4ea2bad5874a1cc5f54"


def sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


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


def ramp(periods, *, base=100.0, step=1.0, key="sp500") -> view.MonthlySeries:
    """A series that rises by ``step`` per listed month; built as the view's own objects."""
    points = tuple(
        view.MonthlyPoint(period, f"{period}-28", base + step * i) for i, period in enumerate(periods)
    )
    return view.MonthlySeries(key, "label", "basis", "citation", None, points)


def formula_x(i: int, n: int) -> str:
    left, right = float(svg.LEFT), float(svg.WIDTH - svg.RIGHT)
    value = (left + right) / 2.0 if n == 1 else left + i * (right - left) / (n - 1)
    return f"{value:.2f}"


# -- the identity: nothing to offer means today's bytes ---------------------------------------------


def test_the_pins_of_the_page_style_and_the_plain_script():
    assert sha(chart.STYLE) == STYLE_HASH
    assert sha(chart._script("n")) == PLAIN_SCRIPT_HASH


@pytest.mark.parametrize("count", [1, 4, 0])
def test_without_context_the_page_equals_the_pinned_head_bytes(count):
    assert sha(render(count)) == PAGE_HASHES[count]
    assert sha(render(count, context=None)) == PAGE_HASHES[count]
    assert sha(render(count, context=())) == PAGE_HASHES[count]


@pytest.mark.parametrize("count", [13, 130])
def test_without_context_the_lazy_page_has_the_pinned_bytes_and_the_head_wrappers(count):
    # K197: the page of more than twelve months is lazy; its bytes are pinned anew and the wrapper bytes of the old
    # page, rebuilt from the direct calls the window route makes, still hash to the HEAD values (130 months).
    assert sha(render(count)) == PAGE_HASHES[count]
    assert sha(render(count, context=None)) == PAGE_HASHES[count]
    assert sha(render(count, context=())) == PAGE_HASHES[count]
    lazy = render(count)
    assert lazy.count('<div id="windows"></div>') == 1 and lazy.count('<div class="span win"') == 0
    held = wrapper_bodies(lazy)
    rebuilt = wrapper_bodies(old_form(None, count))
    assert held["max"] == rebuilt["max"]  # without context the Max wrapper of the page is the old one
    if count == 130:
        found = HEAD_WRAPPER.findall(old_form(None, count))
        assert {key: sha(body) for _ident, key, _months, _hidden, body in found} == HEAD_WRAPPER_HASHES


@pytest.mark.parametrize("count", [1, 4, 13, 130, 0])
def test_a_context_with_nothing_usable_leaves_the_page_unchanged(count):
    months = months_from(max(count, 1))
    unknown = ramp(months, key="spx")
    one_month = ramp(months[:1])
    outside = ramp(months_from(5, 1990, 1))
    two_months_no_history = ramp(months_from(2))
    for ctx in (
        [unknown],
        [one_month],
        [outside],
        [ramp(months_from(40, 2000, 1))],
        [two_months_no_history] if count == 0 else [],
    ):
        assert sha(render(count, context=ctx)) == PAGE_HASHES[count]
        if count > 12:  # the lazy page: byte for byte the page without context, no placeholder, no layer in any reply
            assert render(count, context=ctx) == render(count)
            assert 'class="ctx"' not in render(count, context=ctx)
            for span, months in SPAN_MONTHS.items():
                if months and count <= months:
                    continue
                for series in [item.key for item in ctx if item.key in chart.CONTEXT_TEXT]:
                    window = chart.window_for(
                        chart_points(count), EDGES, NAMES, "S", ctx, span, None, series
                    )
                    assert window is not None and window.available == () and window.layer is None
                    assert "data-available=\"\"" in chart.window_xml(window) and "ctx-legend" not in chart.window_xml(window)


# -- the tracer: GET / ------------------------------------------------------------------------------


@pytest.fixture(scope="module")
def world(tmp_path_factory, repo_root):
    return combined_world(tmp_path_factory, repo_root)


@pytest.fixture
def db(world, tmp_path):
    return world_copy(world, tmp_path / "gli.db")


def make_app(db: Path, repo_root: Path, env: dict[str, str]):
    settings = load_settings(env, db=db, methodology=Path(repo_root) / METHODOLOGY)
    return build_app(Ops(settings, context(FakeClock())), allowed_hosts=HOSTS)


def get(db, repo_root, path: str, env: dict[str, str] | None = None):
    with rest_client(make_app(db, repo_root, env or {})) as client:
        return client.get(path)


def normalised(response) -> str:
    text = response.text
    (nonce,) = re.findall(r"script-src 'nonce-([^']+)'", response.headers["content-security-policy"])
    return text.replace(nonce, "NONCE")


WRAPPER_START = re.compile(r'<div class="span" id="span-([^"]+)" data-span="([^"]+)" data-months="(\d+)"( hidden)?>\n')
LAYER = re.compile(r'<div class="ctx" data-series="([^"]+)" hidden>\n(<svg .*?</svg>)\n</div>', re.DOTALL)
LEGEND = re.compile(r'<p class="ctx-legend" data-series="([^"]+)" hidden>(.*?)</p>', re.DOTALL)


def wrapper_bodies(text: str) -> dict[str, str]:
    """Key to the inside of every span wrapper (a context page nests a div, so cut at the next start)."""
    starts = list(WRAPPER_START.finditer(text))
    out = {}
    for i, found in enumerate(starts):
        end = starts[i + 1].start() if i + 1 < len(starts) else text.index('<p id="hover"')
        out[found.group(1)] = text[found.end() : end].rstrip("\n")
    return out


def first_svg(body: str) -> str:
    return body[: body.index("</svg>") + len("</svg>")]


def marker_svg(body: str) -> str:
    found = re.search(r'<svg class="marks" .*?</svg>', body, re.DOTALL)
    return found.group(0) if found else ""


def layers_of(body: str) -> dict[str, str]:
    return {key: layer for key, layer in LAYER.findall(body)}


def legends_of(body: str) -> dict[str, str]:
    return {key: text for key, text in LEGEND.findall(body)}


def polylines(layer: str) -> list[list[tuple[str, str]]]:
    return [
        [tuple(pair.split(",")) for pair in points.split()]  # type: ignore[misc]
        for points in re.findall(r'<polyline class="ctx-line" points="([^"]*)"', layer)
    ]


def labels(layer: str) -> list[tuple[str, str, str]]:
    return re.findall(r'<text class="ctx-label" x="([0-9.]+)" y="([0-9.]+)" text-anchor="end" fill="#2b6cb0">([^<]*)</text>', layer)


def stored_months(db: Path, key: str):
    series = view.read(db, key)
    assert series is not None
    return series.points


LEGEND_TEXT = (
    "S&amp;P 500: month-end close, rebased to 100 at 2026-07, on its own right-hand scale. "
    "Context only: not a forecast and not part of the index. "
    "Source: S&amp;P Dow Jones Indices LLC, S&amp;P 500 [SP500], retrieved from FRED, "
    "Federal Reserve Bank of St. Louis."
)


@pytest.fixture
def seeded(db):
    outcomes = seed_context(db, bodies={"SP500": standard_bodies()["SP500"]})
    assert [o.key for o in outcomes] == ALL_KEYS
    return db


def test_get_root_draws_the_sp500_layer_on_the_max_span(seeded, repo_root):
    response = get(seeded, repo_root, "/", {"GLI_CONTEXT": "1"})
    assert response.status_code == 200
    text = response.text
    bodies = wrapper_bodies(text)
    assert list(bodies) == ["max"]
    body = bodies["max"]
    # order: the chart svg, the marker svg, then the one hidden layer and its legend
    layers = layers_of(body)
    assert list(layers) == ["sp500"]
    assert body.index("<svg ") == 0
    assert body.index('<svg class="marks"') < body.index('<div class="ctx"')
    assert body.index('<div class="ctx"') < body.index('<p class="ctx-legend"')
    assert body.count("<svg") == 3 and body.count("</svg>") == 3
    # x equals the chart's own point x, y is on the scale of the shown months
    months = [p for p in stored_months(seeded, "sp500") if "2026-07" <= p.ref_period <= "2026-10"]
    assert [p.ref_period for p in months] == ["2026-07", "2026-08", "2026-09", "2026-10"]
    rebased = view.rebase(stored_months(seeded, "sp500"), "2026-07")
    rebased = tuple(item for item in rebased if item[0] <= "2026-10")
    values = [value for _period, value in rebased]
    assert values[0] == 100.0 and values == sorted(values)
    (line,) = polylines(layers["sp500"])
    assert [x for x, _y in line] == [formula_x(i, 4) for i in range(4)]
    lo, hi = min(values), max(values)
    expected_y = [f"{204 - (v - lo) / (hi - lo) * 168:.2f}" for v in values]
    assert [y for _x, y in line] == expected_y
    assert line[0][1] == "204.00" and line[-1][1] == "36.00"
    ys = [float(y) for _x, y in line]
    assert ys == sorted(ys, reverse=True)
    # two tick labels, in the right margin
    assert [(x, text) for x, _y, text in labels(layers["sp500"])] == [
        ("718.00", chart.tick_text(hi)),
        ("718.00", chart.tick_text(lo)),
    ]
    assert chart.tick_text(lo) == "100"
    # the legend is exactly the sentence of the plan
    legend = legends_of(body)["sp500"]
    assert legend == f'<span class="ctx-swatch">&#9632;</span> {LEGEND_TEXT}'
    # the switcher: None pressed, S&P 500 not pressed, no Nasdaq button
    buttons = re.findall(r'<button type="button" data-ctx="([^"]+)" aria-pressed="(true|false)">([^<]*)</button>', text)
    assert buttons == [("none", "true", "None"), ("sp500", "false", "S&amp;P 500")]
    assert '<p id="ctx-note" class="muted" hidden>Not shown for this span: fewer than two months of data.</p>' in text
    assert '<div id="overlays" role="group" aria-label="Compare with an index">' in text  # K206: it was Index overlay
    assert '<span class="muted">Compare with</span>' in text and "Overlay:" not in text
    assert text.count("<script") == 1 and text.count("<style") == 1


def test_the_chart_inside_the_wrapper_is_the_same_with_and_without_the_layer(seeded, repo_root):
    plain = get(seeded, repo_root, "/")
    layered = get(seeded, repo_root, "/", {"GLI_CONTEXT": "1"})
    a, b = wrapper_bodies(plain.text)["max"], wrapper_bodies(layered.text)["max"]
    assert first_svg(a) == first_svg(b)
    assert marker_svg(a) == marker_svg(b) != ""


def test_off_no_file_and_no_store_give_equal_pages(world, db, repo_root, tmp_path):
    populated = tmp_path / "with-context" / "gli.db"
    populated.parent.mkdir()
    world_copy(world, populated)
    seed_context(populated)
    off = normalised(get(populated, repo_root, "/"))
    no_file = normalised(get(db, repo_root, "/", {"GLI_CONTEXT": "1"}))
    no_store = normalised(get(tmp_path / "nothing" / "gli.db", repo_root, "/", {"GLI_CONTEXT": "1"}))
    assert off == no_file
    assert "ctx" not in off.replace("context", "")
    assert no_store != off  # a page without any store has no chart at all


def test_a_missing_context_file_equals_the_page_with_the_setting_off(db, repo_root):
    assert normalised(get(db, repo_root, "/", {"GLI_CONTEXT": "1"})) == normalised(get(db, repo_root, "/"))


# -- page_series ------------------------------------------------------------------------------------


def settings_for(db: Path, *, on: bool = True):
    env = {"GLI_CONTEXT": "1"} if on else {}
    return load_settings(env, db=db, methodology=Path(METHODOLOGY))


def test_page_series_is_empty_when_the_setting_is_off_even_with_a_file(db):
    seed_context(db)
    assert view.page_series(settings_for(db, on=False)) == ()


def test_page_series_returns_every_series_in_registry_order(db):
    seed_context(db)
    found = view.page_series(settings_for(db))
    assert [s.key for s in found] == ALL_KEYS
    assert all(s.points for s in found)


def test_page_series_with_one_body_returns_that_series_only(db):
    seed_context(db, bodies={"NASDAQCOM": standard_bodies()["NASDAQCOM"]})
    assert [s.key for s in view.page_series(settings_for(db))] == ["nasdaqcom"]


def test_page_series_is_empty_without_a_file_and_with_an_empty_store(db, caplog):
    assert view.page_series(settings_for(db)) == ()
    seed_context(db, bodies={})
    with caplog.at_level(logging.WARNING, logger="gli.context"):
        assert view.page_series(settings_for(db)) == ()


def test_garbage_and_foreign_files_leave_the_series_out_and_log_the_exception_type_only(db, tmp_path, caplog):
    path = context_store.context_path(db)
    path.write_bytes(b"this is not a database " * 200)
    with caplog.at_level(logging.WARNING, logger="gli.context"):
        assert view.page_series(settings_for(db)) == ()
    lines = [r.getMessage() for r in caplog.records if r.name == "gli.context"]
    assert len(lines) == len(ALL_KEYS)
    for line in lines:
        assert line.endswith(("DatabaseError", "OperationalError", "ContextStoreError")) or "Error" in line
        assert str(tmp_path) not in line and "gli.db" not in line and "not a database" not in line
    caplog.clear()
    path.unlink()
    shutil.copyfile(db, path)  # a sqlite file with no context tables: a main store copy
    with caplog.at_level(logging.WARNING, logger="gli.context"):
        assert view.page_series(settings_for(db)) == ()
    lines = [r.getMessage() for r in caplog.records if r.name == "gli.context"]
    assert len(lines) == len(ALL_KEYS) and all(str(tmp_path) not in line for line in lines)


def test_a_broken_context_file_does_not_fail_the_page(db, repo_root):
    context_store.context_path(db).write_bytes(b"garbage" * 500)
    plain = normalised(get(db, repo_root, "/"))
    assert normalised(get(db, repo_root, "/", {"GLI_CONTEXT": "1"})) == plain


# -- surfaces ---------------------------------------------------------------------------------------


def test_the_context_never_reaches_rest_the_openapi_document_or_a_context_route(seeded, repo_root):
    env = {"GLI_CONTEXT": "1"}
    with rest_client(make_app(seeded, repo_root, env)) as client:
        status, openapi, _headers = rest_call(client, "GET", "/openapi.json")
        assert status == 200
        assert set(openapi["paths"]) == {op.path for op in OPERATIONS}
        history = client.get("/v1/history")
        assert history.status_code == 200
        assert "sp500" not in history.text.lower() and "S&P" not in history.text
        missing = client.get("/v1/context")
        assert missing.status_code == 404
        assert missing.json()["code"] == "not_found"


# -- every span and both series -----------------------------------------------------------------------

SVG_NAMESPACE = "http://www.w3.org/2000/svg"
FORBIDDEN = ("DX" + "Y", "US" + "DX")
PAGE_CSP_PINNED = (
    "default-src 'none'; script-src 'nonce-abc'; style-src 'nonce-abc'; connect-src 'self'; "
    "img-src 'self' data:; base-uri 'none'; form-action 'none'; frame-ancestors 'none'"
)
GLI_MONTHS = months_from(130)  # 2014-01 to 2024-10
SPAN_MONTHS = {"max": 0, "10y": 120, "5y": 60, "1y": 12}


def span_periods(key: str) -> list[str]:
    count = SPAN_MONTHS[key]
    return GLI_MONTHS[-count:] if count else GLI_MONTHS


def sp_like(**kwargs) -> view.MonthlySeries:
    return ramp(months_from(120, 2016, 12), base=100.0, step=3.0, key="sp500", **kwargs)  # to 2026-11


def nq_like(**kwargs) -> view.MonthlySeries:
    return ramp(months_from(156, 2013, 12), base=50.0, step=1.5, key="nasdaqcom", **kwargs)  # to 2026-11


def page(context, count: int = 130) -> str:
    return render(count, context=context)


def old_form(context, count: int = 130) -> str:
    """The page as it was before the windows were fetched: the lazy page with every span wrapper put back (K197)."""
    return old_page(render(count, context=context), chart_points(count), EDGES, NAMES, "S", context)


def expected_line(periods: list[str], series: view.MonthlySeries):
    """``([(x, y)], [rebased values], first period, last period)`` written out from the formulas."""
    levels = {p.ref_period: p.value for p in series.points}
    inside = [(i, p) for i, p in enumerate(periods) if p in levels]
    base = levels[inside[0][1]]
    values = [levels[p] / base * 100.0 for _i, p in inside]
    lo, hi = min(values), max(values)
    pairs = [
        (formula_x(i, len(periods)), f"{204 - (v - lo) / (hi - lo) * 168:.2f}")
        for (i, _p), v in zip(inside, values, strict=True)
    ]
    return pairs, values, inside[0][1], inside[-1][1]


@pytest.mark.parametrize("key", ["max", "10y", "5y", "1y"])
@pytest.mark.parametrize("series_fn", [sp_like, nq_like])
def test_each_span_holds_its_own_rebased_layer_for_both_series(key, series_fn):
    series = series_fn()
    periods = span_periods(key)
    bodies = wrapper_bodies(old_form([sp_like(), nq_like()]))
    layer = layers_of(bodies[key])[series.key]
    pairs, values, first, last = expected_line(periods, series)
    (line,) = polylines(layer)
    assert line == pairs
    assert line[0][1] == "204.00" and line[-1][1] == "36.00"
    assert last == "2024-10"  # months after the history's last month are never drawn
    assert len(line) == len([p for p in periods if p in {q.ref_period for q in series.points}])
    inside = tuple((p, v) for p, v in view.rebase(series.points, periods[0]) if p <= periods[-1])
    assert [v for _p, v in inside] == values
    legend = legends_of(bodies[key])[series.key]
    assert f"rebased to 100 at {first}," in legend
    assert [t for _x, _y, t in labels(layer)] == [chart.tick_text(max(values)), chart.tick_text(min(values))]


def test_the_late_start_of_the_sp500_is_stated_where_it_applies():
    bodies = wrapper_bodies(old_form([sp_like(), nq_like()]))
    late = " The chart starts earlier than the line: its source keeps only ten years of daily history."
    for key, starts_late in (("max", True), ("10y", True), ("5y", False), ("1y", False)):
        legend = legends_of(bodies[key])["sp500"]
        assert (late in legend) is starts_late, key
        if starts_late:
            first = "2016-12"
            assert f"rebased to 100 at {first}, on its own right-hand scale.{late} Context only:" in legend
        assert "no earlier month" not in legends_of(bodies[key])["nasdaqcom"]
        assert "The chart starts earlier" not in legends_of(bodies[key])["nasdaqcom"]
    # the first point of the late line sits right of the first month of the chart
    (line,) = polylines(layers_of(bodies["max"])["sp500"])
    assert float(line[0][0]) > float(svg.LEFT)
    assert line[0][0] == formula_x(GLI_MONTHS.index("2016-12"), 130)


def test_a_series_with_no_ten_year_note_uses_its_own_fixed_limit_words():
    late = ramp(months_from(40, 2020, 1), key="nasdaqcom")
    legend = legends_of(wrapper_bodies(old_form([late]))["max"])["nasdaqcom"]
    assert "The chart starts earlier than the line: no earlier month of this series is stored." in legend


def test_an_early_end_is_stated_and_nothing_is_drawn_beyond_it():
    ending = ramp(months_from(80, 2016, 12), key="sp500")  # 2016-12 to 2023-07
    bodies = wrapper_bodies(old_form([ending]))
    for key in ("max", "10y", "5y", "1y"):
        legend = legends_of(bodies.get(key, ""))
        if "sp500" not in legend:
            continue
        sentence = " The line ends at 2023-07: no later month of this series is stored."
        assert sentence in legend["sp500"]
        (line,) = polylines(layers_of(bodies[key])["sp500"])
        n = len(span_periods(key))
        assert line[-1][0] == formula_x(span_periods(key).index("2023-07"), n)
        assert float(line[-1][0]) < float(svg.WIDTH - svg.RIGHT)
    full = legends_of(wrapper_bodies(old_form([sp_like()]))["max"])["sp500"]
    assert "The line ends at" not in full


def test_a_series_with_one_month_in_a_span_has_no_layer_there_but_keeps_the_others():
    one_in_1y = ramp(months_from(119, 2014, 1), key="sp500")  # 2014-01 to 2023-11: one month in the 1y span
    bodies = wrapper_bodies(old_form([one_in_1y]))
    assert set(layers_of(bodies["1y"])) == set() and legends_of(bodies["1y"]) == {}
    for key in ("max", "10y", "5y"):
        assert set(layers_of(bodies[key])) == {"sp500"} and set(legends_of(bodies[key])) == {"sp500"}
    text = page([one_in_1y])
    assert 'data-ctx="sp500"' in text  # a layer in at least one span: the button exists
    # through the route's own calls: the 1y window lacks the key in data-available and carries no layer (K197)
    points = chart_points(130)
    window = chart.window_for(points, EDGES, NAMES, "S", [one_in_1y], "1y", None, "sp500")
    assert window is not None and window.available == () and window.layer is None
    other = chart.window_for(points, EDGES, NAMES, "S", [one_in_1y], "5y", None, "sp500")
    assert other is not None and other.available == ("sp500",) and other.layer is not None


def test_a_series_with_no_span_at_all_has_no_button_no_layer_and_the_pinned_page():
    outside = ramp(months_from(30, 1990, 1), key="sp500")
    text = page([outside])
    assert sha(text) == PAGE_HASHES[130]  # K197: the pin of the lazy page; it was 0fbd7d64...e2272
    assert text == render(130) and 'class="ctx"' not in wrapper_bodies(text)["max"]  # no placeholder
    for span in SPAN_MONTHS:  # and no reply carries a layer or a series
        window = chart.window_for(chart_points(130), EDGES, NAMES, "S", [outside], span, None, "sp500")
        assert window is not None and window.available == () and window.layer is None
    # The one shift script serves pages with and without context (K183), so its text legitimately contains
    # overlays and ctx; the claim (no overlay markup) is checked on everything outside the script element,
    # and the overlay group element is refused on the full text.
    assert 'id="overlays"' not in text
    outside = re.sub(r"<script.*?</script>", "", text, flags=re.DOTALL)
    assert "overlays" not in outside
    assert "ctx" not in outside.replace("context", "") and "data-ctx" not in outside


def test_a_missing_month_breaks_the_line_and_an_isolated_month_is_a_circle():
    periods = months_from(8)
    levels = {periods[i]: 100.0 + i for i in (0, 1, 3, 5, 6)}
    series = view.MonthlySeries(
        "sp500", "l", "b", "c", None, tuple(view.MonthlyPoint(p, p + "-28", v) for p, v in levels.items())
    )
    (record,) = chart.context_layers(periods, [series])
    runs = polylines(record.layer)
    assert [[x for x, _y in run] for run in runs] == [
        [formula_x(0, 8), formula_x(1, 8)],
        [formula_x(5, 8), formula_x(6, 8)],
    ]
    circles = re.findall(r'<circle class="ctx-point" cx="([0-9.]+)" cy="([0-9.]+)" r="2"', record.layer)
    assert [cx for cx, _cy in circles] == [formula_x(3, 8)]
    assert record.points == 5 and (record.first, record.last) == ("2014-01", "2014-07")


def test_a_flat_series_sits_mid_scale_with_one_tick_and_one_label():
    periods = months_from(6)
    flat = ramp(periods, base=250.0, step=0.0)
    (record,) = chart.context_layers(periods, [flat])
    (line,) = polylines(record.layer)
    assert {y for _x, y in line} == {"120.00"}
    assert record.layer.count('class="ctx-tick"') == 1 and record.layer.count('class="ctx-label"') == 1
    assert labels(record.layer) == [("718.00", "123.00", "100")]


@pytest.mark.parametrize(
    ("value", "text"),
    [(0.5, "0.50"), (9.5, "9.5"), (95.4, "95"), (412.6, "413"), (1234.0, "1.2k"), (15000.0, "15k")],
)
def test_tick_text_rounds_by_magnitude(value, text):
    assert chart.tick_text(value) == text


@pytest.mark.parametrize("value", [0.5, 9.5, 95.4, 412.6, 1234.0, 15000.0, 2500000.0, 999999.0, 1e30, 3e-9])
def test_tick_text_is_ascii_and_at_most_five_characters(value):
    text = chart.tick_text(value)
    assert text.isascii() and 0 < len(text) <= 5
    assert chart.tick_text(2500000.0)[1:].startswith("e+")


def test_the_axis_sits_in_the_right_margin():
    periods = months_from(6)
    (record,) = chart.context_layers(periods, [ramp(periods)])
    right = svg.WIDTH - svg.RIGHT
    assert f'<line class="ctx-axis" x1="{right}.00" y1="36.00" x2="{right}.00" y2="204.00"' in record.layer
    ticks = re.findall(r'<line class="ctx-tick" x1="([0-9.]+)" y1="([0-9.]+)" x2="([0-9.]+)" y2="([0-9.]+)"', record.layer)
    assert [(a, b, c, d) for a, b, c, d in ticks] == [("696.00", "36.00", "700.00", "36.00"), ("696.00", "204.00", "700.00", "204.00")]
    assert [x for x, _y, _t in labels(record.layer)] == ["718.00", "718.00"]


# -- validation and hostile data ---------------------------------------------------------------------------


def objects(periods, values, **extra):
    points = [NS(ref_period=p, value=v) for p, v in zip(periods, values, strict=False)]
    return NS(key=extra.pop("key", "sp500"), points=points, **extra)


def test_invalid_levels_are_skipped_and_a_repeated_period_keeps_its_first_value():
    periods = months_from(12)
    values = [100.0, float("nan"), float("inf"), float("-inf"), 0, -1.0, True, "5", None, 1e308, 10**400, 150.0]
    series = objects(periods, values)
    series.points.append(NS(ref_period=periods[0], value=999.0))  # repeated period: the first value stays
    series.points.append(NS(ref_period=periods[11], value=1.0))
    (record,) = chart.context_layers(periods, [series])
    assert record.points == 2 and (record.first, record.last) == ("2014-01", "2014-12")
    ys = re.findall(r'<circle class="ctx-point" cx="[0-9.]+" cy="([0-9.]+)"', record.layer)
    assert ys == ["204.00", "36.00"]
    assert [t for _x, _y, t in labels(record.layer)] == [chart.tick_text(150.0), "100"]


def test_invalid_periods_are_skipped():
    periods = months_from(6)
    bad = ["2024-13", "2024-00", " 2014-01", "2014-01 ", "２０１４-０２", "<b>2014-03</b>", "2014-1", None, 7, "2014-01\n"]
    good = [NS(ref_period=periods[0], value=10.0), NS(ref_period=periods[1], value=11.0)]
    series = NS(key="sp500", points=[NS(ref_period=p, value=5.0) for p in bad] + good)
    (record,) = chart.context_layers(periods, [series])
    assert record.points == 2


def test_hostile_keys_labels_and_citations_never_reach_the_page():
    hostile = '"><script>alert(1)</script>&amp;'
    ok = ramp(months_from(120, 2016, 12), key="sp500")
    named = NS(key="sp500", label=hostile, basis=hostile, citation=hostile, history_note=hostile, points=ok.points)
    stranger = NS(key=hostile, label=hostile, points=ok.points)
    text = page([named, stranger])
    assert hostile not in text and "<script>alert" not in text and "alert(1)" not in text
    assert text.count("<script") == 1 and text.count("</script>") == 1
    assert [m for m in re.findall(r'data-ctx="([^"]*)"', text)] == ["none", "sp500"]
    assert wrapper_bodies(text)["max"].count('<div class="ctx" data-series="sp500" hidden></div>') == 1
    assert sha(page([stranger])) == PAGE_HASHES[130]
    full = old_form([named, stranger])
    assert hostile not in full and set(layers_of(wrapper_bodies(full)["max"])) == {"sp500"}
    for span in SPAN_MONTHS:  # no reply holds a hostile string either, and the stranger has no layer
        for series in ("sp500", None):
            window = chart.window_for(chart_points(130), EDGES, NAMES, "S", [named, stranger], span, None, series)
            xml = chart.window_xml(window)
            assert hostile not in xml and "alert(1)" not in xml and "<script" not in xml
            assert window.available == ("sp500",)


def test_hostile_gli_periods_and_display_strings_never_appear_inside_a_layer():
    hostile = '<img src=x onerror=alert(1)>"&'
    periods = months_from(6)
    shown = [hostile, *periods[1:]]
    (record,) = chart.context_layers(shown, [ramp(periods)])
    assert hostile not in record.layer and hostile not in record.legend
    assert "<img" not in record.layer and "<img" not in record.legend
    assert "The chart starts earlier than the line" in record.legend  # the first GLI month is not a month
    assert record.first == "2014-02"


def test_a_layer_and_a_legend_hold_only_fixed_text_and_numbers():
    periods = months_from(6)
    (record,) = chart.context_layers(periods, [ramp(periods)])
    words = chart.CONTEXT_TEXT["sp500"]
    assert words.name in record.legend.replace("&amp;", "&")
    assert re.fullmatch(r"[A-Za-z0-9 .,:;&#\[\]<>/=\"'-]*", record.legend)
    assert not re.search(r"https?:", record.legend + record.layer.replace(SVG_NAMESPACE, ""))


# -- layering and the page rules -----------------------------------------------------------------------------


def chart_points(count: int):
    return [
        svg.ChartPoint(ref_period=p.ref_period, score=p.score, origin=p.origin, kind=p.kind, print_id=p.print_id)
        for p in fake_history(count).points
    ]


def test_the_chart_and_the_marker_layer_are_the_old_bytes_and_come_before_every_layer():
    bodies = wrapper_bodies(old_form([sp_like(), nq_like()]))
    points = chart_points(130)
    for key, count in SPAN_MONTHS.items():
        body = bodies[key]
        shown = points[-count:] if count else points
        expected = svg.render_svg(shown, edges=EDGES, names=NAMES, standing_line="S").rstrip("\n")
        assert first_svg(body) == expected
        periods = [p.ref_period for p in shown]
        assert marker_svg(body) == chart.overlay_svg(periods)
        assert body.index('<svg class="marks"') < body.index('<div class="ctx"')
        assert list(layers_of(body)) == ["sp500", "nasdaqcom"]
        for layer in layers_of(body).values():
            assert '<svg class="ctx-layer"' in layer and 'pointer-events="none"' in layer and 'aria-hidden="true"' in layer
            assert f'viewBox="0 0 {svg.WIDTH} {svg.HEIGHT}" width="{svg.WIDTH}" height="{svg.HEIGHT}"' in layer
        assert 'pointer-events="none"' in marker_svg(body)
    old = svg.render_svg(points, edges=EDGES, names=NAMES, standing_line="S").rstrip("\n")
    assert first_svg(bodies["max"]) == old


def assert_nothing_external(text: str) -> None:
    assert "http://" not in text.replace(SVG_NAMESPACE, "")
    assert "https://" not in text
    assert "//" not in text.replace(SVG_NAMESPACE, "")
    assert "<script src" not in text and "src=" not in text and "<link" not in text and "@import" not in text
    assert not re.search(r"\son[a-z]+\s*=", text)
    assert "style=" not in text
    for word in FORBIDDEN:
        assert word.lower() not in text.lower()


def test_a_page_with_both_series_keeps_the_page_rules():
    text = page([sp_like(), nq_like()])
    assert_nothing_external(text)
    assert text.count("<script") == 1 and text.count("</script>") == 1
    assert text.count("<style") == 1 and text.count("</style>") == 1
    assert chart.page_csp("abc") == PAGE_CSP_PINNED
    assert re.findall(r'data-ctx="([^"]*)"', text) == ["none", "sp500", "nasdaqcom"]


def test_the_style_grows_only_when_a_series_is_offered():
    style = re.search(r"<style nonce=\"n\">\n(.*?)</style>", page([sp_like()]), re.DOTALL).group(1)
    assert style == chart.STYLE + chart.CONTEXT_STYLE + chart.SHIFT_STYLE + chart.LAZY_STYLE
    plain = re.search(r"<style nonce=\"n\">\n(.*?)</style>", page([]), re.DOTALL).group(1)
    assert plain == chart.STYLE + chart.SHIFT_STYLE + chart.LAZY_STYLE
    # K206: the only display rules are the chip row and its chips; nothing the script hides (a layer, a legend, the note) gets one
    assert re.findall(r"display:[a-z-]+", chart.CONTEXT_STYLE) == ["display:flex", "display:inline-flex"]
    assert "display:none" not in chart.CONTEXT_STYLE and chart.CONTEXT_STYLE.count("\n") == 13


def test_the_script_variant_is_used_exactly_when_a_series_is_offered():
    # K197: a page of at most twelve months keeps the plain and the context script; a longer page is lazy and one
    # lazy script serves it with and without a series.
    lazy = chart._script("n", lazy=True)
    assert lazy in page([sp_like()]) and lazy in page([])
    assert chart._script("n", context=True) not in page([sp_like()]) and chart._script("n") not in page([])
    short = ramp(months_from(12))
    assert chart._script("n", context=True) in render(12, context=[short])
    assert chart._script("n") in render(12, context=[]) and chart._script("n") in render(12)
    assert chart._script("n", lazy=True) not in render(12, context=[short])
    assert chart._script("n", context=True) != chart._script("n")
    assert chart._script("n") == chart._script("n", context=False)
    assert sha(chart._script("n")) == PLAIN_SCRIPT_HASH


def script_body(text: str) -> str:
    return re.search(r'<script nonce="[^"]*">\n(.*?)</script>', text, re.DOTALL).group(1)


def test_the_context_script_keeps_the_old_tokens_and_adds_the_new_ones():
    script = script_body(chart._script("n", context=True))
    for needed in (
        "location.hash",
        "#span=",
        "&ctx=",
        "span=",
        "hashchange",
        "'click'",
        "'mousemove'",
        "pts.slice(-",
        "textContent",
        "location.reload()",
        str(chart.RELOAD_MS),
        str(svg.LEFT),
        str(svg.WIDTH - svg.RIGHT),
        str(svg.WIDTH),
        "div.span",
        "data-months",
        "#overlays button",
        "[data-series]",
        "data-ctx",
        "disabled",
        "ctx-note",
    ):
        assert needed in script, needed
    assert "document.querySelector('svg')" not in script and "w.querySelector('svg')" in script
    for forbidden in ("innerHTML", "outerHTML", "insertAdjacentHTML", "document.write", "eval(", "new Function"):
        assert forbidden not in script
    assert "//" not in script
    assert not re.search(r"\bon[a-z]+\s*=", script)
    assert not re.search(r"\.on[a-z]+\b", script)


# -- the script under node ---------------------------------------------------------------------------------------

NODE = shutil.which("node")


def run_node(tmp_path: Path, args: list[str]) -> subprocess.CompletedProcess:
    return subprocess.run(args, capture_output=True, text=True, timeout=30)


@pytest.mark.skipif(NODE is None, reason="node is not installed")
@pytest.mark.parametrize("context", [False, True])
def test_node_accepts_both_script_variants(tmp_path, context):
    path = tmp_path / "page.js"
    path.write_text(script_body(chart._script("n", context=context)), encoding="utf-8")
    done = run_node(tmp_path, [NODE, "--check", str(path)])
    assert done.returncode == 0, done.stderr


HARNESS = r"""
const fs = require('fs');
const source = fs.readFileSync(process.argv[2], 'utf8');

function el(attrs, extra) {
  return Object.assign({
    attrs: Object.assign({}, attrs), hidden: false, disabled: false, listeners: {}, kids: [], text: '',
    getAttribute(name) { return Object.prototype.hasOwnProperty.call(this.attrs, name) ? this.attrs[name] : null; },
    setAttribute(name, value) { this.attrs[name] = String(value); },
    addEventListener(type, fn) { (this.listeners[type] = this.listeners[type] || []).push(fn); },
    appendChild() {},
    querySelectorAll(sel) { return sel === 'div.ctx' ? this.kids.filter(function (k) { return k.tag === 'div'; }) : []; },
    querySelector(sel) { return sel === 'svg' ? this.kids.filter(function (k) { return k.tag === 'svg'; })[0] || null : null; },
    getBoundingClientRect() { return { left: 0, width: 720 }; },
  }, extra || {});
}

const WRAPS = { max: ['sp500', 'nasdaqcom'], '5y': ['sp500', 'nasdaqcom'], '1y': ['nasdaqcom'] };

function build() {
  const dom = { wraps: [], spanButtons: [], ctxButtons: [], series: [] };
  for (const key of Object.keys(WRAPS)) {
    const wrap = el({ 'data-span': key, 'data-months': key === 'max' ? '0' : key === '5y' ? '60' : '12' });
    wrap.key = key;
    wrap.kids.push(el({}, { tag: 'svg' }));
    for (const s of WRAPS[key]) {
      const layer = el({ 'data-series': s }, { tag: 'div', hidden: true, wrapper: wrap, kind: 'layer' });
      const legend = el({ 'data-series': s }, { tag: 'p', hidden: true, wrapper: wrap, kind: 'legend' });
      wrap.kids.push(layer, legend);
      dom.series.push(layer, legend);
    }
    wrap.hidden = key !== 'max';
    dom.wraps.push(wrap);
    dom.spanButtons.push(el({ 'data-span': key, 'aria-pressed': key === 'max' ? 'true' : 'false' }, { key }));
  }
  for (const key of ['none', 'sp500', 'nasdaqcom']) {
    dom.ctxButtons.push(el({ 'data-ctx': key, 'aria-pressed': key === 'none' ? 'true' : 'false' }, { key }));
  }
  dom.note = el({}, { hidden: true });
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
    noteHidden: dom.note.hidden,
  };
}

function start(hash) {
  const dom = build();
  const windowListeners = {};
  const loc = {
    value: '',
    get hash() { return this.value; },
    set hash(v) { this.value = String(v).charAt(0) === '#' ? String(v) : '#' + String(v); },
    reload() {},
  };
  loc.value = hash;
  const document = {
    getElementById(id) { return { readout: dom.readout, hover: dom.hover, 'ctx-note': dom.note }[id] || null; },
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
    setTimeout() { return 1; },
  };
  const fetchStub = function () { return new Promise(function () {}); };
  new Function('document', 'window', 'location', 'fetch', source)(document, win, loc, fetchStub);
  return {
    dom, loc,
    click(button) { (button.listeners.click || []).forEach(function (fn) { fn(); }); },
    hashchange() { (windowListeners.hashchange || []).forEach(function (fn) { fn(); }); },
  };
}

const out = {};
for (const hash of ['', '#span=5y&ctx=sp500', '#span=1y&ctx=sp500', '#span=bogus', '#span=5y&ctx=<img src=x>',
                    '#ctx=sp500', '#span=5y&ctx=sp500&x=1', '#span=5y', '#span=1y&ctx=nasdaqcom', '#span=5y&ctx=none']) {
  out['hash ' + hash] = snapshot(start(hash).dom);
}
let run = start('#span=5y');
run.click(run.dom.ctxButtons[1]);
out['click sp500 at 5y'] = run.loc.hash;
run = start('#span=5y&ctx=nasdaqcom');
run.click(run.dom.spanButtons[2]);
out['span click keeps ctx'] = run.loc.hash;
run = start('#span=5y&ctx=sp500');
run.click(run.dom.ctxButtons[0]);
out['click none'] = run.loc.hash;
run = start('');
run.click(run.dom.spanButtons[1]);
out['span click from default'] = run.loc.hash;
run = start('');
run.loc.hash = 'span=1y&ctx=nasdaqcom';
run.hashchange();
out['after hashchange'] = snapshot(run.dom);
console.log(JSON.stringify(out));
"""


@pytest.fixture(scope="module")
def node_state(tmp_path_factory):
    if NODE is None:
        pytest.skip("node is not installed")
    folder = tmp_path_factory.mktemp("node-run")
    script, harness = folder / "page.js", folder / "harness.js"
    script.write_text(script_body(chart._script("n", context=True)), encoding="utf-8")
    harness.write_text(HARNESS, encoding="utf-8")
    done = subprocess.run([NODE, str(harness), str(script)], capture_output=True, text=True, timeout=30)
    assert done.returncode == 0, done.stderr
    return json.loads(done.stdout)


def default_snapshot(**kwargs):
    base = {
        "wraps": ["max"],
        "pressedSpan": ["max"],
        "visible": [],
        "pressedCtx": ["none"],
        "disabled": [],
        "noteHidden": True,
    }
    base.update(kwargs)
    return base


@pytest.mark.skipif(NODE is None, reason="node is not installed")
def test_the_empty_hash_shows_max_and_none_with_every_layer_hidden(node_state):
    assert node_state["hash "] == default_snapshot()


@pytest.mark.skipif(NODE is None, reason="node is not installed")
def test_a_span_and_a_series_in_the_hash_show_only_that_layer_and_legend(node_state):
    assert node_state["hash #span=5y&ctx=sp500"] == default_snapshot(
        wraps=["5y"], pressedSpan=["5y"], visible=["layer:5y:sp500", "legend:5y:sp500"], pressedCtx=["sp500"]
    )
    assert node_state["hash #span=1y&ctx=nasdaqcom"] == default_snapshot(
        wraps=["1y"],
        pressedSpan=["1y"],
        visible=["layer:1y:nasdaqcom", "legend:1y:nasdaqcom"],
        pressedCtx=["nasdaqcom"],
        disabled=["sp500"],
    )
    assert node_state["hash #span=5y"] == default_snapshot(wraps=["5y"], pressedSpan=["5y"])
    assert node_state["hash #span=5y&ctx=none"] == node_state["hash #span=5y"]


@pytest.mark.skipif(NODE is None, reason="node is not installed")
def test_a_series_without_a_layer_in_the_span_is_disabled_and_the_note_is_shown(node_state):
    assert node_state["hash #span=1y&ctx=sp500"] == default_snapshot(
        wraps=["1y"], pressedSpan=["1y"], disabled=["sp500"], noteHidden=False
    )


@pytest.mark.skipif(NODE is None, reason="node is not installed")
@pytest.mark.parametrize(
    "hash_text", ["#span=bogus", "#span=5y&ctx=<img src=x>", "#ctx=sp500", "#span=5y&ctx=sp500&x=1"]
)
def test_an_unknown_or_hostile_hash_falls_back_to_max_and_none(node_state, hash_text):
    assert node_state["hash " + hash_text] == default_snapshot()


@pytest.mark.skipif(NODE is None, reason="node is not installed")
def test_clicks_write_the_whole_state_and_hashchange_applies_it(node_state):
    assert node_state["click sp500 at 5y"] == "#span=5y&ctx=sp500"
    assert node_state["span click keeps ctx"] == "#span=1y&ctx=nasdaqcom"
    assert node_state["click none"] == "#span=5y"
    assert node_state["span click from default"] == "#span=5y"
    assert node_state["after hashchange"] == default_snapshot(
        wraps=["1y"],
        pressedSpan=["1y"],
        visible=["layer:1y:nasdaqcom", "legend:1y:nasdaqcom"],
        pressedCtx=["nasdaqcom"],
        disabled=["sp500"],
    )


# -- parity with the registry and the view ------------------------------------------------------------------------


def test_the_fixed_strings_equal_the_registry():
    assert list(chart.CONTEXT_TEXT) == list(view.REGISTRY)
    for key, series in view.REGISTRY.items():
        words = chart.CONTEXT_TEXT[key]
        assert words.name == series.label
        assert words.source == series.citation.split("; https://")[0]
        assert "https://" not in words.source and "//" not in words.source
        if isinstance(series, fred_context.ContextSeries):
            assert words.basis == "month-end close" and series.basis.startswith("month-end close")
        else:
            assert words.basis == series.basis
    assert "ten years" in chart.CONTEXT_TEXT["sp500"].limit
    assert "10 years" in (fred_context.SERIES["sp500"].history_note or "")
    assert "June 2017" in chart.CONTEXT_TEXT["nasdaqus500ew"].limit
    assert "2017-06-22" in (fred_context.SERIES["nasdaqus500ew"].history_note or "")
    rsp = chart.CONTEXT_TEXT["rsp"]
    assert "dividend-adjusted" in rsp.name and "ETF" in rsp.name
    assert rsp.name not in {words.name for key, words in chart.CONTEXT_TEXT.items() if key != "rsp"}
    assert "dividend" in rsp.basis
    for key in yahoo_context.SERIES:
        assert chart.CONTEXT_TEXT[key].basis.startswith("monthly close as served by Yahoo")


def test_the_page_rebase_equals_the_view_rebase():
    periods = months_from(30)
    series = ramp(periods, base=37.0, step=2.5)
    (record,) = chart.context_layers(periods, [series])
    values = [v for _p, v in view.rebase(series.points, periods[0])]
    assert [t for _x, _y, t in labels(record.layer)] == [chart.tick_text(max(values)), chart.tick_text(min(values))]
    assert record.points == len(values)


# -- two series through the real route -----------------------------------------------------------------------------

NASDAQ_LEGEND_TEXT = (
    "Nasdaq Composite: month-end close, rebased to 100 at 2026-07, on its own right-hand scale. "
    "Context only: not a forecast and not part of the index. "
    "Source: Nasdaq, Inc., NASDAQ Composite [NASDAQCOM], retrieved from FRED, "
    "Federal Reserve Bank of St. Louis."
)


NASDAQ_EQUAL_LEGEND_TEXT = (
    "Nasdaq US 500 Large Cap Equal Weight: month-end close, rebased to 100 at 2026-07, on its own right-hand scale. "
    "Context only: not a forecast and not part of the index. "
    "Source: Nasdaq, Inc., Nasdaq US 500 Large Cap Equal Weight Index [NASDAQNQUS500LCE], retrieved from FRED, "
    "Federal Reserve Bank of St. Louis."
)
RSP_LEGEND_TEXT = (
    "RSP (S&amp;P 500 equal-weight ETF, dividend-adjusted): monthly close as served by Yahoo, adjusted for dividends, "
    "rebased to 100 at 2026-07, on its own right-hand scale. "
    "Context only: not a forecast and not part of the index. "
    "Source: Invesco S&amp;P 500 Equal Weight ETF [RSP], via Yahoo Finance."
)


@pytest.fixture
def seeded_all(db):
    outcomes = seed_context(db)
    assert [(o.key, o.status) for o in outcomes] == [(key, "ok") for key in ALL_KEYS]
    return db


def test_get_root_offers_five_layers_five_legends_and_six_buttons(seeded_all, repo_root):
    response = get(seeded_all, repo_root, "/", {"GLI_CONTEXT": "1"})
    assert response.status_code == 200
    text = response.text
    body = wrapper_bodies(text)["max"]
    assert list(layers_of(body)) == ALL_KEYS
    legends = legends_of(body)
    assert list(legends) == ALL_KEYS
    swatch = '<span class="ctx-swatch">&#9632;</span> '
    assert legends["sp500"] == swatch + LEGEND_TEXT
    assert legends["nasdaqcom"] == swatch + NASDAQ_LEGEND_TEXT
    assert legends["nasdaqus500ew"] == swatch + NASDAQ_EQUAL_LEGEND_TEXT
    assert legends["sp500ew"] == swatch + YAHOO_LEGEND_TEXT
    assert legends["rsp"] == swatch + RSP_LEGEND_TEXT
    buttons = re.findall(r'<button type="button" data-ctx="([^"]+)" aria-pressed="(true|false)">([^<]*)</button>', text)
    assert buttons == [
        ("none", "true", "None"),
        ("sp500", "false", "S&amp;P 500"),
        ("nasdaqcom", "false", "Nasdaq Composite"),
        ("nasdaqus500ew", "false", "Nasdaq US 500 Large Cap Equal Weight"),
        ("sp500ew", "false", "S&amp;P 500 Equal Weight"),
        ("rsp", "false", "RSP (S&amp;P 500 equal-weight ETF, dividend-adjusted)"),
    ]
    plain = wrapper_bodies(get(seeded_all, repo_root, "/").text)["max"]
    assert first_svg(plain) == first_svg(body)
    assert marker_svg(plain) == marker_svg(body) != ""
    assert_nothing_external(text)
    assert text.count("<script") == 1 and text.count("</script>") == 1
    assert text.count("<style") == 1 and text.count("</style>") == 1
    assert chart.page_csp("abc") == PAGE_CSP_PINNED


def test_the_context_script_holds_no_series_key_and_keeps_its_pin():
    script = chart._script("n", context=True)
    for key in ALL_KEYS:
        assert key not in script
    assert sha(script) == "4bec74e04dcb67962e7f3fa7749988da5d5a3a225c4308a7ca15379590c733eb"
    assert sha(chart.CONTEXT_STYLE) == "5fd761d9d6b7e1de9356197cd9b6888a2d0bd37be24aee33c3ac37b4bde8033d"  # K206; it was 4daf71db91ba...5e82
    assert sha(chart.STYLE) == STYLE_HASH and sha(chart._script("n")) == PLAIN_SCRIPT_HASH


# -- the overlay was removed (K186): a context file that still holds its rows ------------------------------------
#
# The context file is append-only, so rows stored under the old key stay in it. Nothing reads or writes them any
# more. These tests describe a store that still holds them; every value written here is synthetic.

OLD_KEY = "eurostoxx50"
OLD_BASIS = "monthly average of the historical close"
OLD_REQUEST = (
    "https://data-api.ecb.europa.eu/service/data/FM/M.U2.EUR.DS.EI.DJES50I.HSTA?startPeriod=2013-12&format=csvdata"
)
OLD_STAMP = "2026-12-12T12:00:00Z"
FRED_HOST = "fred.stlouisfed.org"


def seed_legacy_ecb_rows(db: Path) -> str:
    """Write one fetch row, 156 monthly rows and one payload under the old key; returns the payload digest."""
    conn = context_store.open_writer(context_store.context_path(db))
    try:
        digest = context_store.store_payload(conn, b"synthetic legacy body\n", "text/csv", now=OLD_STAMP)
        fetch_id = context_store.record_fetch(
            conn,
            series_key=OLD_KEY,
            request_redacted=OLD_REQUEST,
            fetched_at=OLD_STAMP,
            http_status=200,
            payload_sha256=digest,
            parse_ok=True,
            rows_seen=156,
            rows_new=156,
            error_code=None,
            error_redacted=None,
        )
        rows = [(period, 100.0 + 0.5 * i) for i, period in enumerate(months_from(156, 2013, 12))]
        added = context_store.insert_observations(
            conn, OLD_KEY, rows, fetch_id=fetch_id, known_at=OLD_STAMP, basis=OLD_BASIS
        )
    finally:
        conn.close()
    assert added == 156
    return digest


def ctx_rows(db: Path, sql: str, params=()):
    conn = context_store.open_reader(context_store.context_path(db))
    try:
        return conn.execute(sql, params).fetchall()
    finally:
        conn.close()


BUTTON = re.compile(r'<button type="button" data-ctx="([^"]+)" aria-pressed="(true|false)">([^<]*)</button>')


def test_legacy_ecb_rows_in_the_context_file_leave_the_page_equal_to_the_page_without_them(world, db, repo_root, tmp_path):
    seed_context(db, bodies={"SP500": standard_bodies()["SP500"]})
    seed_legacy_ecb_rows(db)
    clean = tmp_path / "without-rows" / "gli.db"
    clean.parent.mkdir()
    world_copy(world, clean)
    seed_context(clean, bodies={"SP500": standard_bodies()["SP500"]})
    env = {"GLI_CONTEXT": "1"}
    with_rows = get(db, repo_root, "/", env)
    assert with_rows.status_code == 200
    assert normalised(with_rows) == normalised(get(clean, repo_root, "/", env))
    text = with_rows.text
    body = wrapper_bodies(text)["max"]
    assert list(layers_of(body)) == ["sp500"] and list(legends_of(body)) == ["sp500"]
    assert BUTTON.findall(text) == [("none", "true", "None"), ("sp500", "false", "S&amp;P 500")]
    assert "stoxx" not in text.lower() and "djes50i" not in text.lower() and "datastream" not in text.lower()
    assert ctx_rows(db, "SELECT COUNT(*) FROM ctx_observation WHERE series_key = ?", (OLD_KEY,)) == [(156,)]


def test_a_context_file_with_only_legacy_ecb_rows_gives_the_page_of_the_setting_off(db, repo_root):
    seed_legacy_ecb_rows(db)
    on = get(db, repo_root, "/", {"GLI_CONTEXT": "1"})
    assert on.status_code == 200
    assert normalised(on) == normalised(get(db, repo_root, "/"))
    assert 'id="overlays"' not in on.text and not LAYER.findall(on.text) and not LEGEND.findall(on.text)
    outside = re.sub(r"<script.*?</script>", "", on.text, flags=re.DOTALL)
    assert "data-ctx" not in outside and "stoxx" not in on.text.lower()


def test_legacy_ecb_rows_are_unknown_to_page_series_read_and_monthly_series(db, caplog):
    seed_context(db)
    seed_legacy_ecb_rows(db)
    with caplog.at_level(logging.WARNING, logger="gli.context"):
        found = view.page_series(settings_for(db))
    assert [s.key for s in found] == ALL_KEYS
    assert [r for r in caplog.records if r.name == "gli.context"] == []
    with pytest.raises(KeyError):
        view.read(db, OLD_KEY)
    conn = context_store.open_reader(context_store.context_path(db))
    try:
        with pytest.raises(KeyError):
            view.monthly_series(conn, OLD_KEY)
        rows = context_store.visible_rows(conn, OLD_KEY)  # the rows are still there, just not read by the view
    finally:
        conn.close()
    assert len(rows) == 156 and rows[0] == ("2013-12", 100.0) and rows[-1] == ("2026-11", 100.0 + 0.5 * 155)


def test_the_hook_over_legacy_ecb_rows_asks_the_fred_and_yahoo_hosts_only_and_leaves_them_byte_identical(db, monkeypatch):
    digest = seed_legacy_ecb_rows(db)
    queries = (
        ("SELECT * FROM ctx_fetch WHERE series_key = ? ORDER BY fetch_id", (OLD_KEY,)),
        ("SELECT * FROM ctx_observation WHERE series_key = ? ORDER BY obs_id", (OLD_KEY,)),
        ("SELECT sha256, body, size, content_type, stored_at FROM ctx_raw_payload WHERE sha256 = ?", (digest,)),
    )
    before = [ctx_rows(db, sql, params) for sql, params in queries]
    assert [len(rows) for rows in before] == [1, 156, 1]
    built: list[frozenset[str]] = []

    class Spy(PoliteClient):
        def __init__(self, *args, **kwargs):
            built.append(frozenset(kwargs["allowed_hosts"]))
            super().__init__(*args, **kwargs)

    monkeypatch.setattr(refresh, "PoliteClient", Spy)
    log: list[str] = []
    transport = context_transport(standard_bodies(), log=log)
    outcomes = refresh.refresh_all(settings_for(db), context(FakeClock(RUN_AT), transport=transport), force=True)
    assert [(o.key, o.status) for o in outcomes] == [(key, "ok") for key in ALL_KEYS]
    assert built == [frozenset({FRED_HOST, YAHOO_HOST})]
    assert len(log) == len(ALL_KEYS) and {url.split("/")[2] for url in log} == {FRED_HOST, YAHOO_HOST}
    assert [ctx_rows(db, sql, params) for sql, params in queries] == before


def test_legacy_ecb_absence_no_module_no_fixed_text_and_the_fred_host_unchanged():
    assert importlib.util.find_spec("gli.context.ecb_context") is None
    assert list(chart.CONTEXT_TEXT) == list(view.REGISTRY) == ALL_KEYS
    assert OLD_KEY not in chart.CONTEXT_TEXT
    assert fred_context.ALLOWED_HOSTS == frozenset({FRED_HOST})
    assert not [name for name in vars(refresh) if "ecb" in name.lower()]


def test_legacy_ecb_key_in_a_caller_object_gives_the_pinned_page_bytes():
    for count in (13, 130):
        stray = ramp(months_from(count), base=100.0, step=2.0, key=OLD_KEY)
        assert sha(render(count, context=[stray])) == PAGE_HASHES[count], count  # the lazy pin of K197
        assert render(count, context=[stray]) == render(count), count  # the same page without that object


# -- the Yahoo series (K187): S&P 500 Equal Weight through the real route ------------------------------------------

YAHOO_LEGEND_TEXT = (
    "S&amp;P 500 Equal Weight: monthly close as served by Yahoo, rebased to 100 at 2026-07, on its own right-hand "
    "scale. Context only: not a forecast and not part of the index. "
    "Source: S&amp;P Dow Jones Indices LLC, S&amp;P 500 Equal Weight Index (price index) [^SP500EW], via Yahoo Finance."
)
SWATCH = '<span class="ctx-swatch">&#9632;</span> '


@pytest.fixture
def seeded_yahoo(db):
    seed_context(db, bodies={"SP500": standard_bodies()["SP500"]})
    outcomes = seed_yahoo(db, bodies={"^SP500EW": standard_bodies()["^SP500EW"]})
    assert [(o.key, o.status) for o in outcomes] == [("sp500ew", "ok"), ("rsp", "failed")]
    return db


def test_get_root_offers_the_yahoo_layer_after_the_fred_layer_yahoo_overlay(seeded_yahoo, repo_root):
    response = get(seeded_yahoo, repo_root, "/", {"GLI_CONTEXT": "1"})
    assert response.status_code == 200
    text = response.text
    body = wrapper_bodies(text)["max"]
    assert list(layers_of(body)) == ["sp500", "sp500ew"]
    legends = legends_of(body)
    assert list(legends) == ["sp500", "sp500ew"]
    assert legends["sp500"] == SWATCH + LEGEND_TEXT
    assert legends["sp500ew"] == SWATCH + YAHOO_LEGEND_TEXT
    assert BUTTON.findall(text) == [
        ("none", "true", "None"),
        ("sp500", "false", "S&amp;P 500"),
        ("sp500ew", "false", "S&amp;P 500 Equal Weight"),
    ]
    plain = wrapper_bodies(get(seeded_yahoo, repo_root, "/").text)["max"]
    assert first_svg(plain) == first_svg(body)
    assert marker_svg(plain) == marker_svg(body) != ""
    assert_nothing_external(text)
    assert text.count("<script") == 1 and text.count("</script>") == 1
    assert text.count("<style") == 1 and text.count("</style>") == 1
    assert chart.page_csp("abc") == PAGE_CSP_PINNED


def test_the_yahoo_series_is_read_by_the_view_as_first_of_month_bars_yahoo_overlay(seeded_yahoo):
    series = view.read(seeded_yahoo, "sp500ew")
    assert series is not None
    assert (series.first_period, series.last_period) == ("2013-12", "2026-11")
    assert series.basis == "monthly close as served by Yahoo"
    assert all(p.obs_date == p.ref_period + "-01" for p in series.points)
    assert [s.key for s in view.page_series(settings_for(seeded_yahoo))] == ["sp500", "sp500ew"]
    stored = ctx_rows(seeded_yahoo, "SELECT DISTINCT basis FROM ctx_observation WHERE series_key = ?", ("sp500ew",))
    assert stored == [("monthly close as served by Yahoo",)]


def test_a_hostile_meta_text_in_the_body_never_reaches_the_page_yahoo_overlay(db, repo_root):
    document = yahoo_doc(
        "^SP500EW", first="2007-01", last="2026-12", base_value=100.0, step=0.8, instrument_type="INDEX"
    )
    meta = document["chart"]["result"][0]["meta"]
    for name in ("longName", "shortName", "exchangeName", "symbol"):
        meta[name] = "<script>alert(1)</script>HOSTILE"
    seed_context(db, bodies={"SP500": standard_bodies()["SP500"]})
    outcomes = seed_yahoo(db, bodies={"^SP500EW": yahoo_body(document)})
    assert [(o.key, o.status) for o in outcomes] == [("sp500ew", "ok"), ("rsp", "failed")]
    text = get(db, repo_root, "/", {"GLI_CONTEXT": "1"}).text
    assert "alert(1)" not in text and "HOSTILE" not in text
    assert legends_of(wrapper_bodies(text)["max"])["sp500ew"] == SWATCH + YAHOO_LEGEND_TEXT


# -- RSP and the Nasdaq US 500 line (K187) -------------------------------------------------------------------------


def test_the_nasdaqus500ew_line_says_its_source_starts_in_june_2017_when_the_chart_starts_earlier_yahoo_overlay():
    series = ramp(months_from(114, 2017, 6), base=70.0, step=0.4, key="nasdaqus500ew")  # to 2026-11
    bodies = wrapper_bodies(old_form([series], 154))
    legend = legends_of(bodies["max"])["nasdaqus500ew"]
    assert "rebased to 100 at 2017-06," in legend
    assert " The chart starts earlier than the line: its source starts in June 2017." in legend
    assert legend.startswith('<span class="ctx-swatch">&#9632;</span> Nasdaq US 500 Large Cap Equal Weight: month-end close,')
    assert legend.endswith("Federal Reserve Bank of St. Louis.")


def test_an_rsp_object_with_the_index_name_still_prints_only_the_rsp_fixed_strings_yahoo_overlay():
    points = tuple(
        view.MonthlyPoint(period, f"{period}-01", 100.0 + 2.0 * i) for i, period in enumerate(months_from(156, 2013, 12))
    )
    impostor = view.MonthlySeries("rsp", "S&P 500 Equal Weight", "basis", "HOSTILE citation", None, points)
    text = render(154, context=[impostor])
    bodies = wrapper_bodies(old_form([impostor], 154))
    legend = legends_of(bodies["max"])["rsp"]
    assert legend == '<span class="ctx-swatch">&#9632;</span> ' + RSP_LEGEND_TEXT.replace("2026-07", "2014-01")
    assert "HOSTILE" not in text and re.findall(r'data-ctx="([^"]*)"', text) == ["none", "rsp"]
    assert "S&amp;P 500 Equal Weight:" not in text  # the index name never heads a legend of this layer


def test_a_restated_rsp_vintage_changes_only_the_rsp_layer_of_the_page_yahoo_overlay(world, tmp_path, repo_root):
    first = yahoo_doc(
        "RSP", first="2003-05", last="2026-12", base_value=60.0, step=0.5, instrument_type="ETF", adj_first_ratio=0.7
    )
    second = json.loads(json.dumps(first))
    adjusted = second["chart"]["result"][0]["indicators"]["adjclose"][0]["adjclose"]
    july = (2026 - 2003) * 12 + (7 - 5)  # the bar of 2026-07
    adjusted[july] = adjusted[july] * 0.99  # a restatement of a percent: accepted
    pages: dict[str, str] = {}
    for name, documents in (("v1", [first]), ("v2", [first, second])):
        folder = tmp_path / name
        folder.mkdir()
        target = world_copy(world, folder / "gli.db")
        seed_context(target, bodies={"SP500": standard_bodies()["SP500"]})
        for step, document in enumerate(documents):
            outcomes = seed_yahoo(
                target, bodies={"RSP": yahoo_body(document)}, now=RUN_AT.replace(day=RUN_AT.day + step)
            )
            assert outcomes[-1].status == "ok"
        pages[name] = normalised(get(target, repo_root, "/", {"GLI_CONTEXT": "1"}))
    layers = {name: layers_of(wrapper_bodies(text)["max"])["rsp"] for name, text in pages.items()}
    assert layers["v1"] != layers["v2"]
    # the second vintage's line is the formula over its own values
    values = [adjusted[july + i] / adjusted[july] * 100.0 for i in range(4)]
    lo, hi = min(values), max(values)
    expected = [f"{204 - (v - lo) / (hi - lo) * 168:.2f}" for v in values]
    (line,) = polylines(layers["v2"])
    assert [y for _x, y in line] == expected
    stripped = {name: LAYER.sub("", text.replace(layers[name], "")) for name, text in pages.items()}
    assert stripped["v1"] == stripped["v2"]
