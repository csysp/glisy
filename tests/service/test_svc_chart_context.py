"""The chart page index overlay, slice 2 of 3 (quick 261213-008): hidden context layers and the switcher.

Everything runs offline. The context file is filled through ``refresh_all`` from synthetic bodies, the
page is read through Starlette's ``TestClient``, and the expected geometry is written out here from the
formulas, never taken from the code under test.
"""

from __future__ import annotations

import hashlib
import logging
import re
import shutil
from pathlib import Path
from types import SimpleNamespace as NS

import pytest
from svc_context import seed_context, standard_bodies
from svc_stores import METHODOLOGY, context
from svc_support import FakeClock
from svc_surfaces import rest_call, rest_client
from svc_worlds import combined_world, world_copy

from gli import chart, svg
from gli.api import build_app
from gli.config import load_settings
from gli.context import store as context_store
from gli.context import view
from gli.operations import OPERATIONS, Ops

HOSTS = ("127.0.0.1:*",)
EDGES = (16.0, 31.0, 69.0, 84.0)
NAMES = ("A", "B", "C", "D", "E")

# sha256 of page_html(...) at HEAD 1afc155, per history length, and for no history (see the plan)
PAGE_HASHES = {
    1: "106262168626eda39e4d01dc5846139e947227b57da13e84f22e42eca987662e",
    4: "5b0ae71eb17ded0fb3730d5616b4320eb177ad1386bf26684f4b5a1bb020b046",
    13: "31ae09ec4bd9ae8208c99ca419ba4f419e0461268210dbe3a1fcbaccdb788fe5",
    130: "4477d8b85e055093101972d49a5029e9df03295371cc5af05a0f4d96a693cefa",
    0: "392938b186d333b1bd6fb186611a36f6c0db5cc17350f1f7d475649a08690873",
}
STYLE_HASH = "6c041664efff8c6c0abe5c82c9d31fee6a8d246b5b506b3769a2e8d5f129067a"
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


def test_the_pins_of_the_unchanged_style_and_plain_script():
    assert sha(chart.STYLE) == STYLE_HASH
    assert sha(chart._script("n")) == PLAIN_SCRIPT_HASH


@pytest.mark.parametrize("count", [1, 4, 13, 130, 0])
def test_without_context_the_page_equals_the_pinned_head_bytes(count):
    assert sha(render(count)) == PAGE_HASHES[count]
    assert sha(render(count, context=None)) == PAGE_HASHES[count]
    assert sha(render(count, context=())) == PAGE_HASHES[count]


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
    assert [o.key for o in outcomes] == ["sp500", "nasdaqcom"]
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
    assert '<div id="overlays" role="group" aria-label="Index overlay">' in text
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


def test_page_series_returns_both_series_in_registry_order(db):
    seed_context(db)
    found = view.page_series(settings_for(db))
    assert [s.key for s in found] == ["sp500", "nasdaqcom"]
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
    assert len(lines) == 2
    for line in lines:
        assert line.endswith(("DatabaseError", "OperationalError", "ContextStoreError")) or "Error" in line
        assert str(tmp_path) not in line and "gli.db" not in line and "not a database" not in line
    caplog.clear()
    path.unlink()
    shutil.copyfile(db, path)  # a sqlite file with no context tables: a main store copy
    with caplog.at_level(logging.WARNING, logger="gli.context"):
        assert view.page_series(settings_for(db)) == ()
    lines = [r.getMessage() for r in caplog.records if r.name == "gli.context"]
    assert len(lines) == 2 and all(str(tmp_path) not in line for line in lines)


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
