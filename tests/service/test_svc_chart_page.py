"""The embedded chart page and the per-print SVG route (plan 05-11, RA-3, D-06, D12).

The store is a copy of the shared combined world (backfill finals 2026-07 to 2026-09, live flash,
nowcast and the live preliminary 2026-10). Everything runs offline through Starlette's ``TestClient``.
"""

from __future__ import annotations

import json
import re
import shutil
import sqlite3
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest
from svc_lazy import old_page_for, page_tree, reply_tree, run, window_url
from svc_stores import METHODOLOGY, context
from svc_support import FakeClock
from svc_surfaces import rest_call, rest_client
from svc_worlds import combined_world, world_copy

from gli import chart, disclaimer, prints, svg
from gli.api import build_app
from gli.config import DEFAULT_TICK_MINUTES, load_settings
from gli.operations import OPERATIONS, Operation, Ops
from gli.store import open_reader

HOSTS = ("127.0.0.1:*",)
NODE = shutil.which("node")
SVG_NAMESPACE = "http://www.w3.org/2000/svg"
FORBIDDEN = ("DX" + "Y", "US" + "DX")
PAGE_CSP_PREFIX = "default-src 'none'; script-src 'nonce-"


@pytest.fixture(scope="module")
def world(tmp_path_factory, repo_root):
    return combined_world(tmp_path_factory, repo_root)


@pytest.fixture
def db(world, tmp_path):
    return world_copy(world, tmp_path / "gli.db")


def make_ops(db: Path, repo_root: Path, *, operations=None) -> Ops:
    settings = load_settings({}, db=db, methodology=Path(repo_root) / METHODOLOGY)
    return Ops(settings, context(FakeClock()), operations=operations)


def make_app(db: Path, repo_root: Path, **kwargs):
    return build_app(make_ops(db, repo_root, **kwargs), allowed_hosts=HOSTS)


def get(db, repo_root, path, **kwargs):
    with rest_client(make_app(db, repo_root, **kwargs)) as client:
        return client.get(path)


def stored_prints(db) -> list[dict]:
    conn = open_reader(db)
    try:
        conn.row_factory = sqlite3.Row
        return [dict(r) for r in conn.execute("SELECT * FROM print ORDER BY print_id")]
    finally:
        conn.close()


def print_id_of(db, *, kind, origin) -> int:
    (row,) = [r for r in stored_prints(db) if r["kind"] == kind and r["origin"] == origin and r["ref_period"] == _PERIOD[kind]]
    return row["print_id"]


_PERIOD = {"preliminary": "2026-10", "flash": "2026-10", "nowcast": "2026-11", "final": "2026-09"}


def nonces(response) -> tuple[str, list[str], list[str]]:
    """``(nonce in the CSP header, nonces of the script elements, nonces of the style elements)``."""
    csp = response.headers["content-security-policy"]
    (script_nonce,) = re.findall(r"script-src 'nonce-([^']+)'", csp)
    (style_nonce,) = re.findall(r"style-src 'nonce-([^']+)'", csp)
    assert script_nonce == style_nonce
    text = response.text
    return script_nonce, re.findall(r'<script nonce="([^"]*)"', text), re.findall(r'<style nonce="([^"]*)"', text)


# -- the tracer: GET / ---------------------------------------------------------------------------


def test_the_page_shows_the_chart_the_freshness_table_and_the_standing_line(db, repo_root):
    response = get(db, repo_root, "/")
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/html")
    text = response.text
    assert text.startswith("<!DOCTYPE html>") and '<html lang="en">' in text
    assert "<svg" in text and text.count("</svg>") == 2 and text.count('<svg class="marks"') == 1
    assert text.count('class="band"') == 5  # four edges, five bands
    assert f'<p class="standing">{disclaimer.STANDING_LINE}</p>' in text
    assert "/v1/history" in text
    # one table row per series of the status view
    status = make_ops(db, repo_root).call("status", {})
    assert status.series
    body = re.search(r"<tbody>(.*?)</tbody>", text, re.DOTALL).group(1)
    assert body.count("<tr>") == len(status.series)
    for series in status.series:
        assert f"<td>{series.series_id}</td>" in body
    # the latest official point and the last run are shown
    history = make_ops(db, repo_root).call("history", {})
    assert f'<span class="big">{history.points[-1].display}</span>' in text
    assert history.points[-1].ref_period in text
    assert "Last run" in text


def test_the_bands_come_from_the_methodology_not_from_the_page_module(db, repo_root):
    methodology = make_ops(db, repo_root).call("methodology", {})
    text = get(db, repo_root, "/").text
    for name in methodology.band_names:
        assert f">{name}<" in text


def test_the_csp_nonce_equals_the_nonce_of_the_one_script_and_the_one_style(db, repo_root):
    response = get(db, repo_root, "/")
    header_nonce, script_nonces, style_nonces = nonces(response)
    assert script_nonces == [header_nonce] and style_nonces == [header_nonce]
    assert response.text.count("<script") == 1 and response.text.count("<style") == 1
    csp = response.headers["content-security-policy"]
    assert csp.startswith(PAGE_CSP_PREFIX)
    for directive in (
        "connect-src 'self'",
        "img-src 'self' data:",
        "base-uri 'none'",
        "form-action 'none'",
        "frame-ancestors 'none'",
    ):
        assert directive in csp
    assert response.headers["x-content-type-options"] == "nosniff"
    assert response.headers["referrer-policy"] == "no-referrer"
    assert response.headers["cache-control"] == "no-store"


def test_two_requests_get_different_nonces(db, repo_root):
    with rest_client(make_app(db, repo_root)) as client:
        first = nonces(client.get("/"))[0]
        second = nonces(client.get("/"))[0]
    assert first != second and len(first) >= 16


def test_an_operation_failure_renders_a_not_available_section_and_keeps_the_standing_line(tmp_path, repo_root):
    empty_db = tmp_path / "missing.db"  # no store: every read operation answers fault
    response = get(empty_db, repo_root, "/")
    assert response.status_code == 200
    text = response.text
    assert "not available" in text
    assert disclaimer.STANDING_LINE in text
    assert "<svg" not in text
    header_nonce, script_nonces, style_nonces = nonces(response)
    assert script_nonces == [header_nonce] and style_nonces == [header_nonce]


# -- the per-print SVG route ---------------------------------------------------------------------


def result_chart(db, print_id) -> str:
    row = next(r for r in stored_prints(db) if r["print_id"] == print_id)
    return json.loads(row["result_json"])["chart_svg"]


def test_a_live_preliminary_serves_its_stored_chart_byte_for_byte(db, repo_root):
    pid = print_id_of(db, kind="preliminary", origin="live")
    response = get(db, repo_root, f"/v1/prints/{pid}/chart.svg")
    assert response.status_code == 200
    assert response.headers["content-type"] == "image/svg+xml"
    assert response.headers["X-GLI-Chart-Source"] == "stored"
    assert response.content == result_chart(db, pid).encode("utf-8")
    assert response.headers["content-security-policy"] == "default-src 'none'; style-src 'unsafe-inline'"
    assert response.headers["x-content-type-options"] == "nosniff"


def test_a_backfill_final_is_rendered_on_demand_by_the_same_function(db, repo_root):
    pid = print_id_of(db, kind="final", origin="backfill")
    response = get(db, repo_root, f"/v1/prints/{pid}/chart.svg")
    assert response.status_code == 200
    assert response.headers["X-GLI-Chart-Source"] == "rendered"
    row = next(r for r in stored_prints(db) if r["print_id"] == pid)
    conn = open_reader(db)
    try:
        bands = prints.load_params(conn, row["methodology_hash"])["bands"]
        expected = svg.chart_for_stored_print(
            conn,
            row,
            edges=list(bands["edges"]),
            names=list(bands["names"]),
            standing_line=disclaimer.STANDING_LINE,
        )
    finally:
        conn.close()
    assert response.text == expected
    assert response.text.startswith("<svg ")


@pytest.mark.parametrize("kind", ["flash", "nowcast"])
def test_flash_and_nowcast_prints_have_no_chart(db, repo_root, kind):
    pid = print_id_of(db, kind=kind, origin="live")
    response = get(db, repo_root, f"/v1/prints/{pid}/chart.svg")
    assert response.status_code == 404
    assert response.json()["code"] == "not_found"


def test_an_unknown_id_is_not_found_and_a_bad_id_is_a_bad_request(db, repo_root):
    with rest_client(make_app(db, repo_root)) as client:
        status, doc, _headers = rest_call(client, "GET", "/v1/prints/987654/chart.svg")
        assert (status, doc["code"]) == (404, "not_found")
        status, doc, _headers = rest_call(client, "GET", "/v1/prints/abc/chart.svg")
        assert (status, doc["code"]) == (400, "bad_request")
        status, doc, _headers = rest_call(client, "GET", f"/v1/prints/{2**70}/chart.svg")
        assert (status, doc["code"]) == (400, "bad_request")


def test_the_asset_routes_are_not_operations_and_stay_out_of_the_openapi_document(db, repo_root):
    with rest_client(make_app(db, repo_root)) as client:
        status, openapi, _headers = rest_call(client, "GET", "/openapi.json")
    assert status == 200
    paths = set(openapi["paths"])
    assert paths == {op.path for op in OPERATIONS}
    for hidden in ("/", "/healthz", "/v1/prints/{print_id}/chart.svg"):
        assert hidden not in paths


# -- escaping and no external resource -------------------------------------------------------------

HOSTILE_ID = '<img src=x onerror=alert(1)>"&\''
HOSTILE_CONNECTOR = '"><script>alert(2)</script>&amp;'


def hostile_operations(base: tuple[Operation, ...] = OPERATIONS) -> tuple[Operation, ...]:
    """The registry (``base``) with ``status`` returning hostile series id and connector name."""
    ops_list = []
    for op in base:
        if op.name != "status":
            ops_list.append(op)
            continue

        def handler(ops, req, _real=op.handler):
            view = _real(ops, req)
            series = [
                s.model_copy(update={"series_id": HOSTILE_ID, "primary_connector": HOSTILE_CONNECTOR})
                for s in view.series
            ]
            return view.model_copy(update={"series": series})

        ops_list.append(Operation(**{**op.__dict__, "handler": handler}))
    return tuple(ops_list)


def test_hostile_store_strings_appear_only_in_escaped_form(db, repo_root):
    response = get(db, repo_root, "/", operations=hostile_operations())
    assert response.status_code == 200
    text = response.text
    assert HOSTILE_ID not in text and HOSTILE_CONNECTOR not in text
    assert "&lt;img src=x onerror=alert(1)&gt;&quot;&amp;&#x27;" in text
    assert "&quot;&gt;&lt;script&gt;alert(2)&lt;/script&gt;&amp;amp;" in text
    assert "<img" not in text
    assert text.count("<script") == 1  # only the page's own script
    assert text.count("</script>") == 1


def assert_nothing_external(text: str) -> None:
    """The page loads nothing external, has no inline handler and none of the forbidden names."""
    assert "http://" not in text.replace(SVG_NAMESPACE, "")
    assert "https://" not in text
    assert "//" not in text.replace(SVG_NAMESPACE, "")  # no scheme-relative URL either
    assert "<script src" not in text and "src=" not in text and "<link" not in text and "@import" not in text
    assert not re.search(r"<[^>]*\son[a-z]+\s*=", text)
    assert not re.search(r"\son[a-z]+\s*=", text)
    assert "style=" not in text
    for word in FORBIDDEN:
        assert word.lower() not in text.lower()


def test_the_page_loads_nothing_external_and_has_no_inline_handlers(db, repo_root):
    assert_nothing_external(get(db, repo_root, "/").text)


def test_the_svg_asset_has_no_script_and_no_external_reference(db, repo_root):
    pid = print_id_of(db, kind="preliminary", origin="live")
    text = get(db, repo_root, f"/v1/prints/{pid}/chart.svg").text
    assert "<script" not in text and "http://" not in text.replace(SVG_NAMESPACE, "") and "https://" not in text
    assert not re.search(r"\son[a-z]+\s*=", text)


# -- time spans: one server-rendered svg per span, offered only when the history is longer ---------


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


WRAPPER = re.compile(
    r'<div class="span" id="span-([^"]+)" data-span="([^"]+)" data-months="(\d+)"( hidden)?>\n(.*?)\n</div>', re.DOTALL
)
BUTTON = re.compile(r'<button type="button" data-span="([^"]+)" aria-pressed="(true|false)">([^<]*)</button>')


def split_wrapper_body(body: str) -> tuple[str, str]:
    """``(chart svg text, overlay text)`` of a wrapper body; the overlay is ``""`` when absent."""
    cut = body.index("</svg>") + len("</svg>")
    chart_part, rest = body[:cut], body[cut:]
    if rest:
        assert rest.startswith('\n<svg class="marks" ') and rest.endswith("</svg>")
        assert rest.count("<svg") == 1 and rest.count("</svg>") == 1
        rest = rest[1:]
    return chart_part, rest


def wrappers(text: str) -> list[tuple[str, int, bool, str]]:
    """``(key, months, hidden, chart svg text)`` of every span wrapper, in page order."""
    out = []
    for ident, key, months, hidden, body in WRAPPER.findall(text):
        assert ident == key
        out.append((key, int(months), bool(hidden), split_wrapper_body(body)[0]))
    return out


def overlays(text: str) -> dict[str, str]:
    """Key to the marker overlay text of every span wrapper (``""`` when it has none)."""
    return {key: split_wrapper_body(body)[1] for _ident, key, _months, _hidden, body in WRAPPER.findall(text)}


def buttons(text: str) -> list[tuple[str, str]]:
    return [(key, pressed) for key, pressed, _label in BUTTON.findall(text)]


def old_chart(history, methodology) -> str:
    """The single chart the page drew before the spans: every history point, same call."""
    points = [
        svg.ChartPoint(ref_period=p.ref_period, score=p.score, origin=p.origin, kind=p.kind, print_id=p.print_id)
        for p in history.points
    ]
    return svg.render_svg(
        points, edges=methodology.band_edges, names=methodology.band_names, standing_line=disclaimer.STANDING_LINE
    ).rstrip("\n")


def long_page(db, repo_root, count: int, **kwargs):
    return get(db, repo_root, "/", operations=long_history_operations(count, **kwargs))


def old_text(db, repo_root, count: int | None = None, *, operations=None, **kwargs) -> str:
    """The page text as it was before the windows were fetched (K197): the lazy page with the wrapper of every span
    put back, each body built by ``svc_lazy.old_body`` from the same ``chart.window_for`` call the route makes."""
    ops_tuple = long_history_operations(count, **kwargs) if operations is None else operations
    text = get(db, repo_root, "/", operations=ops_tuple).text
    return old_page_for(text, make_ops(db, repo_root, operations=ops_tuple))


@pytest.mark.parametrize(
    ("count", "expected"),
    [
        (130, ["max", "10y", "5y", "1y"]),
        (121, ["max", "10y", "5y", "1y"]),
        (120, ["max", "5y", "1y"]),
        (61, ["max", "5y", "1y"]),
        (60, ["max", "1y"]),
        (40, ["max", "1y"]),
        (13, ["max", "1y"]),
        (12, ["max"]),
        (1, ["max"]),
    ],
)
def test_a_span_is_offered_only_when_the_history_has_more_months_than_the_span(db, repo_root, count, expected):
    page = long_page(db, repo_root, count).text
    assert [b[0] for b in buttons(page)] == expected  # the page lists the spans (K197: a window is fetched)
    text = old_text(db, repo_root, count)
    found = wrappers(text)
    assert [w[0] for w in found] == expected
    assert [b[0] for b in buttons(text)] == expected
    for key, _months, hidden, body in found:
        assert hidden is (key != "max")
        assert body.startswith("<svg ") and body.endswith("</svg>")
    assert buttons(text) == [(key, "true" if key == "max" else "false") for key in expected]
    windows = (count - 12 if count > 12 else 0) + (len(range(0, count - 60, 12)) if count > 60 else 0)
    # one hidden one-year window per earlier start month, one hidden five-year window per earlier yearly start
    assert text.count("</svg>") == 2 * len(expected) + 2 * windows
    with rest_client(make_app(db, repo_root, operations=long_history_operations(count))) as client:
        for span in ("max", "10y", "5y", "1y"):  # the route answers exactly the spans the page offers
            status = client.get(window_url(span)).status_code
            assert status == (200 if span in expected else 404), (count, span)


def test_each_span_chart_holds_only_its_last_months(db, repo_root):
    count = 130
    ops = make_ops(db, repo_root, operations=long_history_operations(count))
    history = ops.call("history", {})
    methodology = ops.call("methodology", {})
    text = old_text(db, repo_root, count)
    found = {key: (months, body) for key, months, _hidden, body in wrappers(text)}
    for key, months in (("10y", 120), ("5y", 60), ("1y", 12)):
        given_months, body = found[key]
        assert given_months == months
        chosen = [
            svg.ChartPoint(ref_period=p.ref_period, score=p.score, origin=p.origin, kind=p.kind, print_id=p.print_id)
            for p in history.points[-months:]
        ]
        expected = svg.render_svg(
            chosen, edges=methodology.band_edges, names=methodology.band_names, standing_line=disclaimer.STANDING_LINE
        ).rstrip("\n")
        assert body == expected
        pairs = sum(len(v.split()) for v in re.findall(r'points="([^"]*)"', body))
        assert pairs == months
        labels = re.findall(r'class="axis-label"[^>]*>([^<]*)<', body)
        assert labels == [history.points[-months].ref_period, history.points[-1].ref_period]
    assert found["max"][0] == 0


def test_the_max_chart_is_byte_identical_to_the_old_single_chart_on_a_long_history(db, repo_root):
    ops = make_ops(db, repo_root, operations=long_history_operations(130))
    expected = old_chart(ops.call("history", {}), ops.call("methodology", {}))
    found = {key: body for key, _months, _hidden, body in wrappers(long_page(db, repo_root, 130).text)}
    assert found["max"] == expected


def test_the_max_chart_is_byte_identical_to_the_old_single_chart_on_the_real_world(db, repo_root):
    ops = make_ops(db, repo_root)
    expected = old_chart(ops.call("history", {}), ops.call("methodology", {}))
    text = get(db, repo_root, "/").text
    found = wrappers(text)
    assert [w[0] for w in found] == ["max"]
    assert found[0][3] == expected
    assert text.count("</svg>") == 2 and text.count('<svg class="marks"') == 1 and text.count('class="band"') == 5


def test_a_span_whose_chart_cannot_be_rendered_is_left_out(db, repo_root, monkeypatch, tmp_path):
    # K197: the claim moves from the page to the route and the script. The page still lists the span by its month
    # count, the window cannot be drawn, so the route says not_found and the script shows the failed text.
    real = svg.render_svg

    def picky(points, **kwargs):
        if len(points) == 60:
            raise ValueError("no 60 month chart")
        return real(points, **kwargs)

    monkeypatch.setattr(svg, "render_svg", picky)
    operations = long_history_operations(130)
    ops = make_ops(db, repo_root, operations=operations)
    points = [
        svg.ChartPoint(ref_period=p.ref_period, score=p.score, origin=p.origin, kind=p.kind, print_id=p.print_id)
        for p in ops.call("history", {}).points
    ]
    methodology = ops.call("methodology", {})
    assert chart.window_for(points, methodology.band_edges, methodology.band_names, "S", None, "5y") is None
    assert chart.window_for(points, methodology.band_edges, methodology.band_names, "S", None, "10y") is not None
    page = get(db, repo_root, "/", operations=operations).text
    assert [b[0] for b in buttons(page)] == ["max", "10y", "5y", "1y"]
    with rest_client(make_app(db, repo_root, operations=operations)) as client:
        reply = client.get(window_url("5y"))
        assert (reply.status_code, reply.json()["code"]) == (404, "not_found")
        assert client.get(window_url("10y")).status_code == 200
    if NODE is None:
        pytest.skip("node is not installed")
    tree, script = page_tree(page)
    scenario = [{"name": "s", "hash": "", "ops": [{"op": "spanbtn", "key": "5y"}]}]
    out = run(tmp_path, script, tree, {window_url("5y"): {"status": 404, "body": "", "tree": None}}, scenario)["s"]
    after = out["steps"][-1]["snap"]
    assert after["status"] == {
        "hidden": False,
        "text": "The chart could not be loaded. The chart shown is the previous one.",
    }
    assert after["holder"] == [] and after["shownSvgs"] == 2 and out["sinks"] == []


def test_when_no_chart_can_be_rendered_there_is_no_button_and_no_wrapper(db, repo_root, monkeypatch):
    def never(points, **kwargs):
        raise ValueError("no chart")

    monkeypatch.setattr(svg, "render_svg", never)
    text = long_page(db, repo_root, 130).text
    assert "Chart not available." in text
    assert "<button" not in text and 'class="span"' not in text and "<svg" not in text


def test_the_script_reads_each_span_wrapper_and_slices_its_points(db, repo_root):
    text = long_page(db, repo_root, 130).text
    script = text.split("<script", 1)[1]
    assert "div.span" in script and "data-months" in script and "pts.slice(-" in script
    assert "document.querySelector('svg')" not in script


# -- span hash, reload and the page rules on a long history ------------------------------------------

PAGE_CSP_PINNED = (
    "default-src 'none'; script-src 'nonce-abc'; style-src 'nonce-abc'; connect-src 'self'; "
    "img-src 'self' data:; base-uri 'none'; form-action 'none'; frame-ancestors 'none'"
)


def script_text(text: str) -> str:
    """The body of the one nonce script element."""
    return re.search(r'<script nonce="[^"]*">\n(.*?)</script>', text, re.DOTALL).group(1)


def test_the_script_keeps_the_span_in_the_hash_reloads_and_maps_the_hover_per_span(db, repo_root):
    script = script_text(long_page(db, repo_root, 130).text)
    for needed in (
        "location.hash",
        "#span=",
        "location.hash = 'span=' + span",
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
    ):
        assert needed in script, needed
    assert "document.querySelector('svg')" not in script
    assert "innerHTML" not in script
    assert "//" not in script
    assert not re.search(r"\bon[a-z]+\s*=", script)


def test_the_reload_interval_is_the_scheduler_default_tick():
    assert chart.RELOAD_MS == int(DEFAULT_TICK_MINUTES * 60 * 1000) == 900000


def test_the_page_says_nothing_visible_about_the_reload(db, repo_root):
    text = long_page(db, repo_root, 130).text
    visible = re.sub(r"<script.*?</script>", "", text, flags=re.DOTALL).lower()
    assert "reload" not in visible and "minute" not in visible


def test_the_long_page_keeps_one_script_one_style_and_the_pinned_csp(db, repo_root):
    response = long_page(db, repo_root, 130)
    header_nonce, script_nonces, style_nonces = nonces(response)
    assert script_nonces == [header_nonce] and style_nonces == [header_nonce]
    assert response.text.count("<script") == 1 and response.text.count("</script>") == 1
    assert response.text.count("<style") == 1
    assert response.headers["content-security-policy"] == chart.page_csp(header_nonce)
    assert chart.page_csp("abc") == PAGE_CSP_PINNED


def test_hostile_strings_on_a_long_history_appear_only_in_escaped_form(db, repo_root):
    hostile_last = {"ref_period": HOSTILE_ID, "display": HOSTILE_CONNECTOR, "band": '<b>x</b>"'}
    base = long_history_operations(130, last_update=hostile_last)
    response = get(db, repo_root, "/", operations=hostile_operations(base))
    assert response.status_code == 200
    text = response.text
    for raw in (HOSTILE_ID, HOSTILE_CONNECTOR, "<b>x</b>"):
        assert raw not in text
    escaped_id = "&lt;img src=x onerror=alert(1)&gt;&quot;&amp;&#x27;"
    escaped_connector = "&quot;&gt;&lt;script&gt;alert(2)&lt;/script&gt;&amp;amp;"
    assert f"Latest official print &middot; {escaped_id} &middot; " in text
    assert f'<span class="big">{escaped_connector}</span><span class="pill">&lt;b&gt;x&lt;/b&gt;&quot;</span>' in text
    assert f">{escaped_id}</text>" in wrappers(text)[0][3]  # the axis label of the Max chart
    operations = hostile_operations(base)
    full = old_page_for(text, make_ops(db, repo_root, operations=operations))
    assert [w[0] for w in wrappers(full)] == ["max", "10y", "5y", "1y"]
    for key, _months, _hidden, body in wrappers(full):  # the other spans, built as the route builds them
        assert f">{escaped_id}</text>" in body, key
        assert HOSTILE_ID not in body and "<img" not in body, key
    with rest_client(make_app(db, repo_root, operations=operations)) as client:
        for span in ("max", "10y", "5y", "1y"):  # and the replies of the real route, each well-formed xml
            reply = client.get(window_url(span))
            assert reply.status_code == 200
            for raw in (HOSTILE_ID, HOSTILE_CONNECTOR, "<b>x</b>", "<img"):
                assert raw not in reply.text, (span, raw)
            assert ET.fromstring(reply.text) is not None and reply_tree(reply.text)["tag"] == "svg"
    assert "<img" not in text
    assert text.count("<script") == 1 and text.count("</script>") == 1


def test_the_long_page_loads_nothing_external_and_has_no_inline_handlers(db, repo_root):
    assert_nothing_external(long_page(db, repo_root, 130).text)


# -- vertical month and year markers: a separate overlay svg over each span chart (K174) ---------------

MARK_LINE = re.compile(
    r'<line class="(mark|mark-minor)" data-month="([0-9]{4}-[0-9]{2})" x1="([0-9.]+)" y1="([0-9.]+)" '
    r'x2="([0-9.]+)" y2="([0-9.]+)"'
)
MARK_LABEL = re.compile(
    r'<text class="mark-label" data-month="([0-9]{4}-[0-9]{2})" x="([0-9.]+)" y="([0-9.]+)" '
    r'text-anchor="middle" fill="#52606d">([^<]*)</text>'
)
OVERLAY_OPEN = (
    f'<svg class="marks" xmlns="{SVG_NAMESPACE}" viewBox="0 0 {svg.WIDTH} {svg.HEIGHT}" '
    f'width="{svg.WIDTH}" height="{svg.HEIGHT}" aria-hidden="true" pointer-events="none" '
    'font-family="sans-serif" font-size="10">'
)


def month_list(count: int, year: int = 2014, month: int = 1) -> list[str]:
    """``count`` monthly ``YYYY-MM`` strings from ``year`` and ``month``."""
    out = []
    for i in range(count):
        total = year * 12 + (month - 1) + i
        out.append(f"{total // 12}-{total % 12 + 1:02d}")
    return out


def chart_xs(chart_svg: str) -> list[str]:
    """The x strings of the chart's own points: the back-test polyline pairs, then the live pairs."""
    xs: list[str] = []
    for name in ("backtest", "live"):
        for points in re.findall(rf'<polyline class="{name}" points="([^"]*)"', chart_svg):
            xs.extend(pair.split(",")[0] for pair in points.split())
    return xs


def formula_x(i: int, n: int) -> str:
    """The x the chart gives point ``i`` of ``n``: ``svg._xs`` written out, two decimals."""
    left, right = float(svg.LEFT), float(svg.WIDTH - svg.RIGHT)
    value = (left + right) / 2.0 if n == 1 else left + i * (right - left) / (n - 1)
    return f"{value:.2f}"


def parse_overlay(overlay: str) -> tuple[list[tuple], list[tuple]]:
    lines = MARK_LINE.findall(overlay)
    labels = MARK_LABEL.findall(overlay)
    assert overlay.count("<line ") == len(lines) and overlay.count("<text ") == len(labels)
    return lines, labels


def check_overlay_on_chart(overlay: str, chart_svg: str, periods: list[str]) -> None:
    n = len(periods)
    xs = chart_xs(chart_svg)
    assert len(xs) == n
    assert overlay.startswith('<svg class="marks" ') and overlay.endswith("</svg>")
    lines, labels = parse_overlay(overlay)
    assert lines
    label_by_month = {month: (x, y) for month, x, y, _text in labels}
    assert len(label_by_month) == len(labels)
    for css, month, x1, y1, x2, y2 in lines:
        index = periods.index(month)
        assert x1 == x2 == xs[index] == formula_x(index, n)
        assert y1 == f"{svg.TOP:.2f}" and y2 == f"{svg.BOTTOM:.2f}"
        if css == "mark":
            assert label_by_month[month][0] == x1
        else:
            assert month not in label_by_month
    assert sorted(label_by_month) == sorted(month for css, month, *_rest in lines if css == "mark")


@pytest.mark.parametrize("count", [1, 12, 60, 120, 130])
def test_every_marker_line_sits_on_the_x_of_the_chart_point_of_its_month(db, repo_root, count):
    periods = month_list(count)
    text = old_text(db, repo_root, count)
    charts = {key: body for key, _months, _hidden, body in wrappers(text)}
    found = overlays(text)
    assert set(found) == set(charts)
    for key, months, _hidden, _body in wrappers(text):
        shown = periods if months == 0 else periods[-months:]
        assert found[key], key
        check_overlay_on_chart(found[key], charts[key], shown)


def test_the_overlay_follows_the_chart_inside_each_wrapper_and_the_chart_is_unchanged(db, repo_root):
    count = 130
    ops = make_ops(db, repo_root, operations=long_history_operations(count))
    history = ops.call("history", {})
    methodology = ops.call("methodology", {})
    text = old_text(db, repo_root, count)
    bodies = {key: body for _ident, key, _months, _hidden, body in WRAPPER.findall(text)}
    for body in bodies.values():
        chart_part, overlay = split_wrapper_body(body)
        assert body == f"{chart_part}\n{overlay}"
        assert chart_part.startswith("<svg xmlns=") and 'role="img"' in chart_part.split(">", 1)[0]
        assert overlay.startswith(OVERLAY_OPEN)
    assert split_wrapper_body(bodies["max"])[0] == old_chart(history, methodology)


def test_the_real_world_overlay_marks_the_four_months(db, repo_root):
    text = get(db, repo_root, "/").text
    (chart_part,) = [body for _key, _months, _hidden, body in wrappers(text)]
    overlay = overlays(text)["max"]
    lines, labels = parse_overlay(overlay)
    assert [css for css, *_rest in lines] == ["mark"] * 4
    assert [month for _css, month, *_rest in lines] == ["2026-07", "2026-08", "2026-09", "2026-10"]
    assert [label for *_rest, label in labels] == ["Jul 2026", "Aug", "Sep", "Oct"]
    assert [x1 for _css, _month, x1, *_rest in lines] == chart_xs(chart_part)
    assert text.count("</svg>") == 2 and text.count('<svg class="marks"') == 1 and text.count('class="band"') == 5


# -- the label rules per span, crowding, hostile periods and layering (K174) -----------------------------

# R1 of the plan: the quarter labels of the 5y chart are kept, so spacing (not a count of about 13) is the
# crowding guarantee: labels at least 30 viewBox units apart, at most 12 per overlay, 20 for a quarter overlay.
MIN_LABEL_GAP = 30.0
MAX_LABELS = 12
MAX_QUARTER_LABELS = 20

QUARTER_LABELS = ["2020", "Apr", "Jul", "Oct", "2021", "Apr", "Jul", "Oct", "2022", "Apr", "Jul", "Oct"]
QUARTER_LABELS += ["2023", "Apr", "Jul", "Oct", "2024", "Apr", "Jul", "Oct"]
MONTHLY_130_1Y = ["Nov 2023", "Dec", "Jan 2024", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct"]


def overlay_marks(overlay: str) -> tuple[list[str], list[str]]:
    """``(label texts, months of the unlabelled lines)`` of an overlay, in order."""
    lines, labels = parse_overlay(overlay)
    return [text for *_rest, text in labels], [month for css, month, *_rest in lines if css == "mark-minor"]


def overlay_label_xs(overlay: str) -> list[float]:
    return [float(x) for _month, x, _y, _text in parse_overlay(overlay)[1]]


def test_the_label_rules_per_span_on_a_130_month_page(db, repo_root):
    found = overlays(old_text(db, repo_root, 130))
    assert overlay_marks(found["1y"]) == (MONTHLY_130_1Y, [])
    assert overlay_marks(found["5y"]) == (QUARTER_LABELS, [])
    julys = [f"{year}-07" for year in range(2015, 2025)]
    assert overlay_marks(found["10y"]) == ([str(year) for year in range(2015, 2025)], julys)
    assert overlay_marks(found["max"]) == ([str(year) for year in range(2014, 2025)], [])


def labels_of(count: int) -> tuple[list[str], list[str]]:
    found = chart.markers(month_list(count))
    return [m.label for m in found if m.label is not None], [m.month for m in found if m.label is None]


def test_the_max_rule_follows_the_number_of_months_shown():
    assert labels_of(1) == (["Jan 2014"], [])
    assert labels_of(12) == (["Jan 2014"] + [name for name in chart.MONTH_NAMES[1:]], [])
    forty, minor = labels_of(40)
    assert len(forty) == 14 and minor == [] and forty[:5] == ["2014", "Apr", "Jul", "Oct", "2015"]
    hundred_twenty, minor = labels_of(120)
    assert hundred_twenty == [str(year) for year in range(2014, 2024)]
    assert minor == [f"{year}-07" for year in range(2014, 2024)]
    one_fifty_four, minor = labels_of(154)  # the owner's real store length at K172: every second year
    assert one_fifty_four == ["2014", "2016", "2018", "2020", "2022", "2024", "2026"]
    assert minor == [f"{year}-01" for year in (2015, 2017, 2019, 2021, 2023, 2025)]
    four_hundred, minor = labels_of(400)  # the five-year step
    assert four_hundred == ["2015", "2020", "2025", "2030", "2035", "2040", "2045"]
    assert len(minor) == 27


@pytest.mark.parametrize("count", [1, 4, 12, 13, 40, 60, 61, 120, 121, 130, 154])
def test_labels_never_crowd_on_any_page_length(db, repo_root, count):
    found = overlays(old_text(db, repo_root, count))
    assert found
    for key, overlay in found.items():
        if not overlay:
            continue
        xs = overlay_label_xs(overlay)
        shown = {"max": count, "10y": 120, "5y": 60, "1y": 12}[key]
        shown = min(shown, count) if key == "max" else shown
        assert len(xs) <= (MAX_QUARTER_LABELS if 13 <= shown <= 60 else MAX_LABELS), (count, key)
        assert all(svg.LEFT <= x <= svg.WIDTH - svg.RIGHT for x in xs)
        assert all(b - a >= MIN_LABEL_GAP for a, b in zip(xs, xs[1:], strict=False)), (count, key)


@pytest.mark.parametrize("count", [400, 1000])
def test_labels_never_crowd_on_a_very_long_history(count):
    periods = month_list(count)
    xs = _mark_label_xs(periods)
    assert 1 < len(xs) <= MAX_LABELS
    assert all(svg.LEFT <= x <= svg.WIDTH - svg.RIGHT for x in xs)
    assert all(b - a >= MIN_LABEL_GAP for a, b in zip(xs, xs[1:], strict=False))


def _mark_label_xs(periods: list[str]) -> list[float]:
    return [float(formula_x(m.position, len(periods))) for m in chart.markers(periods) if m.label is not None]


def test_a_hostile_ref_period_gives_no_marker():
    periods = ["2024-01", HOSTILE_ID, "2024-13", "2024-00", "24-01", "2024-1", " 2024-01", "２０２４-01"]
    assert chart.markers(periods) == [chart.Marker(0, "2024-01", "Jan 2024")]
    assert chart.overlay_svg([]) == ""
    assert chart.overlay_svg([HOSTILE_ID]) == ""


def test_a_hostile_last_period_is_in_no_overlay(db, repo_root):
    hostile_last = {"ref_period": HOSTILE_ID, "display": HOSTILE_CONNECTOR, "band": '<b>x</b>"'}
    base = long_history_operations(130, last_update=hostile_last)
    text = old_text(db, repo_root, operations=hostile_operations(base))
    escaped_id = "&lt;img src=x onerror=alert(1)&gt;&quot;&amp;&#x27;"
    found = overlays(text)
    assert set(found) == {"max", "10y", "5y", "1y"}
    for overlay in found.values():
        assert overlay
        assert HOSTILE_ID not in overlay and escaped_id not in overlay and "<img" not in overlay
    one_year = found["1y"]
    assert len(MARK_LINE.findall(one_year)) == 11  # the hostile last point (index 11) gets no marker
    assert overlay_marks(one_year)[0] == MONTHLY_130_1Y[:-1]
    assert "<img" not in text and text.count("<script") == 1 and text.count("</script>") == 1


def test_the_layers_stack_chart_first_overlay_second_with_pointer_events_off(db, repo_root):
    text = long_page(db, repo_root, 130).text
    for _ident, key, _months, _hidden, body in WRAPPER.findall(old_text(db, repo_root, 130)):
        chart_part, overlay = split_wrapper_body(body)
        assert chart_part.startswith("<svg xmlns=") and 'role="img"' in chart_part.split(">", 1)[0]
        assert overlay.startswith(OVERLAY_OPEN)
        for banned in ("<script", "<style", "<title", "role=", "style=", 'class="band"'):
            assert banned not in overlay, (key, banned)
    style = re.search(r"<style nonce=\"[^\"]*\">\n(.*?)</style>", text, re.DOTALL).group(1)
    for rule in (
        "div.span{position:relative}",
        "div.span svg{display:block;width:100%}",  # K206: the chart fills the card
        "svg.marks{position:absolute;left:0;top:0;pointer-events:none}",
    ):
        assert rule in style
    assert not re.search(r"div\.span\{[^}]*display", style)
    script = script_text(text)
    assert "w.querySelector('svg')" in script and "'mousemove'" in script
