"""The lazy chart page: the Max chart in the page, every other window from ``GET /v1/chart/window`` (quick task
261214-jn1, RA-3, K197 to K199).

Everything runs offline through Starlette's ``TestClient`` and, for the script, through node with the stub DOM of
``svc_lazy``. The expected bytes are always produced by direct calls of the same functions the route calls, and the
chart inside a reply is also compared with a direct ``svg.render_svg`` call over the slice of points, so the route
is checked against the renderer and not only against itself. Browser behaviour is not tested here.
"""

from __future__ import annotations

import copy
import gzip
import hashlib
import json
import re
import subprocess
import xml.etree.ElementTree as ET
from xml.sax.saxutils import escape

import pytest
from svc_lazy import (
    NODE,
    NONCE,
    chart_points,
    fetch,
    five_series,
    long_history_operations,
    make_app,
    make_ops,
    page_of,
    page_tree,
    reply_tree,
    run,
    window_url,
)
from svc_surfaces import rest_call, rest_client
from svc_worlds import combined_world, world_copy

from gli import api, chart, disclaimer, pagecache, svg
from gli.context import view

# The drafted pin 55cfd9a6...1cc9 (13,745 bytes) was superseded: its absorb skipped the legend of every series (found
# by the tests of a series click, a reload with a series and the legend written from the reply; K197).
LAZY_SCRIPT_SHA256 = "00f135228739db5a0590f7c13a153501a86033004d8afa58a7126e120d11c69b"  # K206 (quick task 261215-p2u): Earlier and Later; it was 3e92dc428b5f...9036
LAZY_SCRIPT_BYTES = 15_333  # it was 14_891
SINKS = ("innerHTML", "outerHTML", "insertAdjacentHTML", "document.write", "eval(", "new Function")
FIRST_KEY = list(chart.CONTEXT_TEXT)[0]


@pytest.fixture(scope="module")
def world(tmp_path_factory, repo_root):
    return combined_world(tmp_path_factory, repo_root)


@pytest.fixture
def db(world, tmp_path):
    return world_copy(world, tmp_path / "gli.db")


@pytest.fixture
def long_world(db, repo_root, monkeypatch):
    """The 154-month history with the five budget series: ``(ops, points, edges, names, series)``."""
    monkeypatch.setattr(view, "page_series", lambda _settings: five_series())
    ops = make_ops(db, repo_root, operations=long_history_operations(154))
    methodology = ops.call("methodology", {})
    return ops, chart_points(ops.call("history", {})), methodology.band_edges, methodology.band_names, five_series()


def direct(long_world, span, start=None, series=None):
    _ops, points, edges, names, context = long_world
    return chart.window_for(points, edges, names, disclaimer.STANDING_LINE, context, span, start, series)


# -- the tracer: one earlier window, from the route to the stub DOM ----------------------------------------------


def test_the_route_reply_for_an_earlier_window_is_the_direct_calls(db, repo_root, long_world):
    ops, points, edges, names, _context = long_world
    with rest_client(make_app(db, repo_root, operations=long_history_operations(154))) as client:
        status, headers, raw = fetch(client, window_url("1y", "2020-05", FIRST_KEY), None)
    assert status == 200
    assert headers["content-type"].startswith("image/svg+xml")
    assert headers["content-security-policy"] == chart.SVG_CSP
    text = raw.decode("utf-8")
    window = direct(long_world, "1y", "2020-05", FIRST_KEY)
    assert text == chart.window_xml(window)
    drawn = svg.render_svg(points[76:88], edges=edges, names=names, standing_line=disclaimer.STANDING_LINE)
    assert [p.ref_period for p in points[76:88]][0] == "2020-05"
    assert window.chart == drawn.rstrip("\n")
    assert drawn.rstrip("\n") in text
    assert ET.fromstring(text).get("data-from") == "2020-05"


def test_the_lazy_page_holds_only_the_max_chart_and_a_small_manifest(db, repo_root, long_world):
    _ops, points, edges, names, context = long_world
    page = page_of(db, repo_root, 154, context)
    full = svg.render_svg(points, edges=edges, names=names, standing_line=disclaimer.STANDING_LINE)
    assert page.count('<div class="span win"') == 0
    assert page.count('<div class="span" id="span-max" data-span="max" data-months="0">') == 1
    assert page.count('<div id="windows"></div>') == 1
    assert full.rstrip("\n") in page
    assert page.count("<svg") == 2  # the Max chart and its marker layer; every other window is fetched
    assert len(page.encode("utf-8")) < 40_500  # K207: it was 38_000
    for span in ("1y", "5y", "10y", "max"):
        assert f'<button type="button" data-span="{span}" aria-pressed=' in page


def test_one_earlier_window_is_fetched_and_shown_end_to_end_under_the_stub_dom(db, repo_root, long_world, tmp_path):
    page = page_of(db, repo_root, 154, long_world[4])
    tree, script = page_tree(page)
    replies = {}
    with rest_client(make_app(db, repo_root, operations=long_history_operations(154))) as client:
        for start in ("2020-04", "2020-05", "2020-06"):
            url = window_url("1y", start)
            status, _headers, raw = fetch(client, url, None)
            assert status == 200
            text = raw.decode("utf-8")
            replies[url] = {"status": 200, "body": text, "tree": reply_tree(text)}
    scenarios = [
        {
            "name": "drag",
            "hash": "",
            "ops": [{"op": "input", "span": "1y", "position": 76}, {"op": "change", "span": "1y"}],
        }
    ]
    out = run(tmp_path, script, tree, replies, scenarios)["drag"]
    start, dragged, released = out["steps"]
    assert start["snap"]["wraps"] == ["max|"]
    assert start["fetches"] == ["/v1/history"]
    radius = consts(script)["RADIUS"]
    assert len(dragged["fetches"]) == 1 + 2 * radius  # the wanted window, then the ring around it (the rest answer 404)
    assert dragged["fetches"][:3] == [window_url("1y", s) for s in ("2020-05", "2020-04", "2020-06")]  # wanted, then nearest
    assert dragged["snap"]["wraps"] == ["1y|2020-05"]
    assert dragged["snap"]["shownSvgs"] == 2  # the chart and its markers
    assert dragged["snap"]["status"] == {"hidden": False, "text": ""}
    assert dragged["snap"]["groups"]["1y"]["value"] == "76"
    assert dragged["snap"]["groups"]["1y"]["read"] == "2020-05 to 2021-04"
    assert dragged["writes"] == 0  # a drag previews, only the release writes the hash
    assert released["writes"] == 1
    assert out["hash"] == "#span=1y&from=2020-05"
    assert out["sinks"] == [] and out["reloads"] == 0


def test_the_lazy_script_is_ascii_pinned_and_free_of_markup_sinks(tmp_path):
    script = chart._script("n", lazy=True)
    assert script.isascii() and len(script.encode("utf-8")) == LAZY_SCRIPT_BYTES
    assert hashlib.sha256(script.encode("utf-8")).hexdigest() == LAZY_SCRIPT_SHA256
    for sink in SINKS:
        assert sink not in script, sink
    assert "//" not in script and "=>" not in script and "`" not in script
    for key in chart.CONTEXT_TEXT:
        assert key not in script, key
    assert "DOMParser" in script and "importNode" in script and "location.reload" in script
    body = re.search(r"<script nonce=\"n\">\n(.*)</script>", script, re.DOTALL)
    assert body is not None
    (tmp_path / "lazy.js").write_text(body.group(1), encoding="utf-8")
    checked = subprocess.run([NODE, "--check", str(tmp_path / "lazy.js")], capture_output=True, text=True, timeout=60)
    assert checked.returncode == 0, checked.stderr


def test_every_tag_and_attribute_the_server_emits_is_in_the_script_lists(long_world):
    script = chart._script("n", lazy=True)
    tags = set(re.search(r"var TAGS = \[(.*?)\];", script, re.DOTALL).group(1).replace("'", "").split(", "))
    attrs = set(re.sub(r"[\s']", "", re.search(r"var ATTRS = \[(.*?)\];", script, re.DOTALL).group(1)).split(","))
    _ops, points, _edges, _names, _context = long_world
    starts = {span: [w.first for w in chart.shift_windows(points, span).windows] for span in ("1y", "5y")}
    asked = [("max", None), ("10y", None), ("1y", None), ("5y", None)]
    asked += [(span, found[i]) for span, found in starts.items() for i in (0, len(found) // 2, len(found) - 1)]
    seen_tags: set[str] = set()
    seen_attrs: set[str] = set()
    for span, start in asked:
        for series in (None, *chart.CONTEXT_TEXT):
            window = direct(long_world, span, start, series)
            assert window is not None, (span, start, series)
            root = ET.fromstring(chart.window_xml(window))
            for element in root.iter():
                seen_tags.add(element.tag.rsplit("}", 1)[-1])
                seen_attrs.update(name.rsplit("}", 1)[-1] for name in element.attrib)
    assert seen_tags <= tags, seen_tags - tags
    assert seen_attrs <= attrs, seen_attrs - attrs
    assert {"svg", "g", "desc", "polyline", "text"} <= seen_tags


def test_a_page_of_twelve_months_or_fewer_is_not_lazy_and_a_longer_one_is(db, repo_root):
    lazy = chart._script(NONCE, lazy=True)
    for count in (1, 4, 12):
        page = page_of(db, repo_root, count)
        assert 'id="windows"' not in page and lazy not in page, count
        assert page.count("<script") == 1
    for count in (13, 130):
        page = page_of(db, repo_root, count)
        assert page.count('<div id="windows"></div>') == 1 and lazy in page, count


# -- the shared 154-month app, its direct calls and the replies the scenarios can ask for -----------------------


JN0_VERSION = (pagecache, "data_version")  # the data-version function the route keys its ETag on (K196); a rename is one line
LAST_START = "2025-11"  # the latest one-year window of 154 months from 2014-01
FAILED_TEXT = "The chart could not be loaded. The chart shown is the previous one."
LOADING_TEXT = "Loading the chart."


class Shared:
    """One 154-month app for the module: the client, the direct inputs, the page and a cache of route replies."""

    def __init__(self, client, db, repo_root):
        self.client = client
        ops = make_ops(db, repo_root, operations=long_history_operations(154))
        methodology = ops.call("methodology", {})
        self.history = ops.call("history", {})
        self.points = chart_points(self.history)
        self.edges, self.names = methodology.band_edges, methodology.band_names
        self.series = five_series()
        self.page = page_of(db, repo_root, 154, self.series)
        self.tree, self.script = page_tree(self.page)
        one = chart.shift_windows(self.points, "1y")
        five = chart.shift_windows(self.points, "5y")
        self.starts = {"1y": [w.first for w in one.windows] + [one.latest_first], "5y": [w.first for w in five.windows] + [five.latest_first]}
        self.cache: dict[str, dict] = {}

    def direct(self, span, start=None, series=None):
        return chart.window_for(
            self.points, self.edges, self.names, disclaimer.STANDING_LINE, self.series, span, start, series
        )

    def start_at(self, span: str, position: int):
        """The start the script asks for at a range position: none at the last (latest) position."""
        found = self.starts[span]
        return None if position >= len(found) - 1 else found[position]

    def url(self, span: str, position: int, series=None) -> str:
        return window_url(span, self.start_at(span, position), series)

    def reply(self, url: str) -> dict:
        if url not in self.cache:
            status, _headers, raw = fetch(self.client, url, None)
            assert status == 200, url
            text = raw.decode("utf-8")
            self.cache[url] = {"status": 200, "body": text, "tree": reply_tree(text)}
        return self.cache[url]

    def replies(self, span: str, positions, series=None) -> dict:
        urls = [self.url(span, p, series) for p in positions]
        return {url: self.reply(url) for url in urls}

    def history_points(self) -> list[dict]:
        return [
            {"ref_period": p.ref_period, "display": f"d{p.ref_period}", "band": "B", "backtest": True}
            for p in self.points
        ]


@pytest.fixture(scope="module")
def shared(world, tmp_path_factory, repo_root):
    patch = pytest.MonkeyPatch()
    patch.setattr(view, "page_series", lambda _settings: five_series())
    db = world_copy(world, tmp_path_factory.mktemp("lazy") / "gli.db")
    with rest_client(make_app(db, repo_root, operations=long_history_operations(154))) as client:
        yield Shared(client, db, repo_root)
    patch.undo()


def get(shared, query: str, headers=None, encoding: str | None = None):
    return fetch(shared.client, f"{chart.WINDOW_PATH}?{query}", encoding, headers)


# -- the route contract ----------------------------------------------------------------------------------------


BAD_QUERIES = [
    ("", ["span"], []),
    ("span=1y&span=5y", ["span"], ["5y"]),
    ("span=1y&unknown=1", [], ["unknown"]),
    ("span=1Y", ["span"], ["1Y"]),
    ("span=1y&from=2020-5", ["from"], ["2020-5"]),
    ("span=1y&from=2020-05&from=2020-06", ["from"], ["2020-06"]),
    ("span=abcdefghi", ["span"], ["abcdefghi"]),
    ("span=1y&ctx=" + "a" * 25, ["ctx"], ["a" * 25]),
    ("span=1y&ctx=SP500", ["ctx"], ["SP500"]),
    ("span=1y&from=2020-05-01", ["from"], ["2020-05-01"]),
    ("span=1y&ctx=a%00b", ["ctx"], ["a%00b"]),
    (f"span=1y&ctx={FIRST_KEY}&ctx={FIRST_KEY}", ["ctx"], []),
]


def test_a_bad_query_is_a_bad_request_that_names_fixed_fields_only(shared):
    for query, fields, values in BAD_QUERIES:
        status, _headers, raw = get(shared, query)
        body = json.loads(raw)
        assert status == 400, query
        assert body["code"] == "bad_request", query
        assert body["fields"] == fields, query
        assert set(body["fields"]) <= {"span", "from", "ctx"}, query
        for value in values:
            assert value not in raw.decode("utf-8"), (query, value)


def test_a_well_formed_window_the_page_does_not_offer_is_not_found(shared, db, repo_root):
    asked = [
        "span=zz",
        "span=max&from=2020-05",
        "span=10y&from=2020-05",
        f"span=1y&from={LAST_START}",
        "span=1y&from=2027-01",
        "span=1y&from=2013-01",
        "span=5y&from=2014-02",
        "span=1y&ctx=nope",
    ]
    for query in asked:
        status, _headers, raw = get(shared, query)
        body = json.loads(raw)
        assert status == 404 and body["code"] == "not_found", query
        for value in query.split("&")[-1].split("=")[1:]:
            assert value not in raw.decode("utf-8"), query
    for count, span in ((13, "5y"), (12, "1y")):
        with rest_client(make_app(db, repo_root, operations=long_history_operations(count))) as client:
            status, _headers, raw = fetch(client, window_url(span), None)
        assert status == 404 and json.loads(raw)["code"] == "not_found", (count, span)


def test_a_known_series_with_no_layer_in_a_window_gives_the_window_without_it(shared):
    late = list(chart.CONTEXT_TEXT)[2]  # the ramp that starts in 2017-06
    status, _headers, raw = fetch(shared.client, window_url("1y", "2014-01", late), None)
    assert status == 200
    root = ET.fromstring(raw.decode("utf-8"))
    assert late not in root.get("data-available").split(",")
    assert root.get("data-ctx") is None
    assert not [e for e in root.iter() if e.get("class") in ("ctx", "ctx-legend")]
    assert [child.tag.rsplit("}", 1)[-1] for child in root] == ["svg", "svg"]  # the chart and its markers only
    assert raw.decode("utf-8") == chart.window_xml(shared.direct("1y", "2014-01", late))


def test_ctx_none_is_the_same_reply_as_no_ctx(shared):
    plain = get(shared, "span=1y&from=2020-05")
    none = get(shared, "span=1y&from=2020-05&ctx=none")
    assert plain[0] == none[0] == 200
    assert plain[2] == none[2]
    assert plain[1]["etag"] == none[1]["etag"]


def test_the_route_obeys_the_host_and_token_guards_and_is_not_in_the_openapi_document(shared):
    status, _headers, raw = get(shared, "span=1y", headers={"Host": "evil.example"})
    assert status == 421
    for name in ("token", "access_token", "api_key"):
        status, _headers, raw = get(shared, f"span=1y&{name}=SECRETVALUE")
        assert status == 400 and b"SECRETVALUE" not in raw, name
    status, _headers, raw = get(shared, "span=1y")  # no Authorization header is needed
    assert status == 200
    status, openapi, _headers = rest_call(shared.client, "GET", "/openapi.json")
    assert status == 200 and chart.WINDOW_PATH not in openapi["paths"]


def test_the_headers_of_a_window_reply(shared):
    status, headers, raw = get(shared, "span=1y&from=2020-05", encoding="identity")
    assert status == 200
    assert headers["content-type"].startswith("image/svg+xml")
    assert headers["content-security-policy"] == chart.SVG_CSP
    assert headers["x-content-type-options"] == "nosniff"
    assert headers["cache-control"] == "private, no-cache"
    assert re.fullmatch(r'W/"[0-9a-f]{32}"', headers["etag"])
    assert headers["vary"] == "Accept-Encoding"
    assert "content-encoding" not in headers
    status, again, body = get(shared, "span=1y&from=2020-05", headers={"If-None-Match": headers["etag"]})
    assert status == 304 and body == b""
    for name in ("etag", "content-security-policy", "cache-control", "vary", "x-content-type-options"):
        assert again[name] == headers[name], name


def test_a_matching_if_none_match_gets_304_and_renders_nothing(shared, monkeypatch):
    calls: list[int] = []
    real = chart.window_for
    monkeypatch.setattr(chart, "window_for", lambda *a, **k: calls.append(1) or real(*a, **k))
    etag = get(shared, "span=1y&from=2020-05")[1]["etag"]
    assert len(calls) == 1
    strong = etag.removeprefix("W/")
    for sent in (etag, strong, f'"other", {etag}', f'{etag} , "x"'):
        before = len(calls)
        status, _headers, body = get(shared, "span=1y&from=2020-05", headers={"If-None-Match": sent})
        assert status == 304 and body == b"", sent
        assert len(calls) == before, sent
    for sent in ("*", 'W/"0000"', ""):
        before = len(calls)
        status, _headers, body = get(shared, "span=1y&from=2020-05", headers={"If-None-Match": sent})
        assert status == 200 and body, sent
        assert len(calls) == before + 1, sent


def test_the_etag_changes_with_the_data_version_the_window_and_the_code_version(shared, monkeypatch):
    box = {"value": ("v1",)}
    monkeypatch.setattr(*JN0_VERSION, lambda _ops, _now: box["value"])

    def etag(query: str) -> str:
        return get(shared, query)[1]["etag"]

    old = etag("span=1y&from=2020-05")
    assert etag("span=1y&from=2020-05") == old
    status, _headers, _body = get(shared, "span=1y&from=2020-05", headers={"If-None-Match": old})
    assert status == 304
    box["value"] = ("v2",)  # the data changed: the old tag must never get a 304
    status, headers, _body = get(shared, "span=1y&from=2020-05", headers={"If-None-Match": old})
    assert status == 200 and headers["etag"] != old
    box["value"] = ("v1",)
    assert etag("span=1y&from=2020-05") == old
    others = {
        etag("span=1y&from=2020-06"),
        etag("span=5y&from=2020-01"),
        etag("span=1y"),
        etag(f"span=1y&from=2020-05&ctx={FIRST_KEY}"),
    }
    assert old not in others and len(others) == 4
    monkeypatch.setattr(chart, "WINDOW_FORMAT", "other-format")
    assert etag("span=1y&from=2020-05") != old
    monkeypatch.undo()
    monkeypatch.setattr(*JN0_VERSION, lambda _ops, _now: box["value"])
    monkeypatch.setattr(api, "__version__", "0.0.0-other")
    assert etag("span=1y&from=2020-05") != old


@pytest.fixture
def gzip_calls(monkeypatch) -> list[int]:
    calls: list[int] = []
    real = gzip.compress

    def spy(data, *args, **kwargs):
        calls.append(len(data))
        return real(data, *args, **kwargs)

    monkeypatch.setattr(gzip, "compress", spy)
    return calls


def test_the_window_route_follows_the_gzip_rules_of_the_page(shared, gzip_calls):
    expected = chart.window_xml(shared.direct("1y", "2020-05", FIRST_KEY)).encode("utf-8")
    query = f"span=1y&from=2020-05&ctx={FIRST_KEY}"
    offered = ["gzip", "GZIP", " gzip ", "gzip;q=0.5", "deflate, gzip", "br;q=1.0, gzip;q=0.1"]
    refused = [None, "", "identity", "gzip;q=0", "*", "x-gzip", "gzip;q=abc"]
    packed_bodies = []
    for value in offered:
        gzip_calls.clear()
        status, headers, raw = get(shared, query, encoding=value)
        assert status == 200 and headers["content-encoding"] == "gzip", value
        assert headers["vary"] == "Accept-Encoding" and headers["content-length"] == str(len(raw)), value
        assert raw[:2] == b"\x1f\x8b" and gzip.decompress(raw) == expected, value
        assert gzip_calls == [len(expected)], value
        packed_bodies.append(raw)
    assert len(set(packed_bodies)) == 1  # mtime 0: the same bytes every time
    for value in refused:
        gzip_calls.clear()
        status, headers, raw = get(shared, query, encoding=value)
        assert status == 200 and raw == expected, value
        assert "content-encoding" not in headers and headers["vary"] == "Accept-Encoding", value
        assert headers["content-length"] == str(len(raw)) and gzip_calls == [], value
    etag = get(shared, query, encoding="gzip")[1]["etag"]
    gzip_calls.clear()
    status, headers, body = get(shared, query, headers={"If-None-Match": etag}, encoding="gzip")
    assert status == 304 and body == b"" and gzip_calls == []
    assert headers["vary"] == "Accept-Encoding"


def test_every_window_of_the_154_month_history_through_the_route_equals_the_direct_calls(shared):
    asked: list[tuple[str, str | None, str | None]] = []
    for span in ("1y", "5y"):
        found = shared.starts[span]
        asked += [(span, found[i], None) for i in range(len(found) - 1)] + [(span, None, None)]
        picks = [found[0], found[len(found) // 2], None]
        asked += [(span, start, key) for start in picks for key in chart.CONTEXT_TEXT]
    asked += [(span, None, key) for span in ("10y", "max") for key in (None, *chart.CONTEXT_TEXT)]
    assert len(asked) == 143 + 9 + 30 + 12
    for span, start, series in asked:
        status, _headers, raw = fetch(shared.client, window_url(span, start, series), None)
        assert status == 200, (span, start, series)
        window = shared.direct(span, start, series)
        text = raw.decode("utf-8")
        assert text == chart.window_xml(window), (span, start, series)
        slice_ = window_slice(shared.points, span, start)
        drawn = svg.render_svg(slice_, edges=shared.edges, names=shared.names, standing_line=disclaimer.STANDING_LINE)
        assert drawn.rstrip("\n") in text, (span, start)
        assert ET.fromstring(text).get("data-months") == str({"max": 0, "10y": 120, "5y": 60, "1y": 12}[span])


def window_slice(points, span: str, start: str | None):
    months = {key: n for key, _label, n in chart.SPANS}[span]
    if months == 0:
        return list(points)
    if start is None:
        return list(points[-months:])
    at = [p.ref_period for p in points].index(start)
    return list(points[at : at + months])


def test_the_budgets_of_the_page_its_growth_and_the_windows(db, repo_root, shared):
    def sizes(count, series):
        page = page_of(db, repo_root, count, series).encode("utf-8")
        return page, len(page), len(gzip.compress(page, compresslevel=9, mtime=0))

    page154, plain154, packed154 = sizes(154, five_series())
    _page, plain_no, packed_no = sizes(154, None)
    page310, plain310, packed310 = sizes(310, five_series())
    grow_plain, grow_packed = (plain310 - plain154) / 156, (packed310 - packed154) / 156
    print(f"page 154 months, five series: {plain154} plain, {packed154} gzipped")
    print(f"page 154 months, no series: {plain_no} plain, {packed_no} gzipped")
    print(f"page 310 months, five series: {plain310} plain, {packed310} gzipped")
    print(f"growth per added month: {grow_plain:.1f} plain, {grow_packed:.1f} gzipped")
    # K207 (quick task 261215-p2u): raised for the History card, for the owner to confirm; they were 38_000 and 10_500,
    # 36_000 and 10_000, 46_000 and 13_000 (each now leaves at least 3 per cent of headroom); the per-month growth and
    # the window-reply ceilings below are unchanged
    assert plain154 < 40_500 and packed154 < 11_500
    assert plain_no < 38_500 and packed_no < 11_000
    assert plain310 < 47_500 and packed310 < 13_500
    assert grow_plain < 70 and grow_packed < 30
    assert page154.count(b"<svg") == page310.count(b"<svg") == 2  # the page does not grow by windows
    largest = (0, 0)
    for span in ("1y", "5y"):
        found = shared.starts[span]
        for start in (found[0], found[len(found) // 2], None):
            for series in (None, *chart.CONTEXT_TEXT):
                body = chart.window_xml(shared.direct(span, start, series)).encode("utf-8")
                packed = len(gzip.compress(body, compresslevel=9, mtime=0))
                assert len(body) < 13_000 and packed < 4_000, (span, start, series)
                largest = (max(largest[0], len(body)), max(largest[1], packed))
    for span in ("10y", "max"):
        for series in (None, *chart.CONTEXT_TEXT):
            body = chart.window_xml(shared.direct(span, None, series)).encode("utf-8")
            packed = len(gzip.compress(body, compresslevel=9, mtime=0))
            assert len(body) < 13_000 and packed < 4_000, (span, series)
            largest = (max(largest[0], len(body)), max(largest[1], packed))
    print(f"largest window reply: {largest[0]} plain, {largest[1]} gzipped")


# -- the script against the stub DOM ---------------------------------------------------------------------------


needs_node = pytest.mark.skipif(NODE is None, reason="node is not installed")


def consts(script: str) -> dict[str, int]:
    """The numbers the served script names (``var NAME = 123;``), so the tests follow the script and not a copy."""
    return {name: int(value) for name, value in re.findall(r"var ([A-Z]+) = ([0-9]+);", script)}


def ring(position: int, last: int, radius: int) -> list[int]:
    """The positions around ``position`` on a bar of ``last + 1`` positions, nearest first, the earlier one first."""
    out: list[int] = []
    for d in range(1, radius + 1):
        out += [q for q in (position - d, position + d) if 0 <= q <= last]
    return out


def noted(snap: dict) -> str:
    return snap["status"]["text"]


def play(shared, tmp_path, scenarios, replies, **extra):
    return run(tmp_path, shared.script, shared.tree, replies, scenarios, **extra)


def hostile_variants(good: dict) -> dict[str, dict]:
    """Nine hostile forms of one good reply (a tree each; the body text only names the form)."""

    def variant(edit):
        tree = copy.deepcopy(good["tree"])
        return edit(tree) or tree

    def first(tree, tag):
        return next(node for node in walk(tree) if node.get("tag") == tag)

    def walk(node):
        yield node
        for kid in node.get("kids", []):
            if "tag" in kid:
                yield from walk(kid)

    def add(tree, node):
        tree["kids"].append(node)

    return {
        "script element": variant(lambda t: add(t, {"tag": "script", "attrs": {}, "kids": [{"text": "x"}]})),
        "event attribute": variant(lambda t: t["attrs"].update({"onload": "x()"})),
        "script link": variant(lambda t: add(t, {"tag": "a", "attrs": {"href": "javascript:x()"}, "kids": []})),
        "style attribute": variant(lambda t: first(t, "rect")["attrs"].update({"style": "x:y"})),
        "foreignObject": variant(lambda t: add(t, {"tag": "foreignObject", "attrs": {}, "kids": []})),
        "wrong span": variant(lambda t: t["attrs"].update({"data-span": "5y"})),
        "non-digit months": variant(lambda t: t["attrs"].update({"data-months": "1x"})),
        "comment node": variant(lambda t: add(t, {"comment": "x"})),
        "parser error document": {"tag": "parsererror", "attrs": {}, "kids": [{"text": "x"}]},
    }


@needs_node
@pytest.mark.parametrize("form", list(hostile_variants({"tree": {"tag": "svg", "attrs": {}, "kids": [{"tag": "rect", "attrs": {}, "kids": []}]}})))
def test_a_hostile_reply_is_refused_and_the_previous_chart_stays(shared, tmp_path, form):
    url = shared.url("1y", 76)
    good = shared.reply(url)
    replies = {url: {"status": 200, "body": f"hostile {form}", "tree": hostile_variants(good)[form]}}
    scenarios = [{"name": "s", "hash": "", "ops": [{"op": "input", "span": "1y", "position": 76}]}]
    out = play(shared, tmp_path, scenarios, replies)["s"]
    start, after = out["steps"]
    assert after["fetches"][0] == url
    assert after["snap"]["status"] == {"hidden": False, "text": FAILED_TEXT}
    assert after["snap"]["wraps"] == start["snap"]["wraps"] == ["max|"]
    assert after["snap"]["holder"] == [] and after["snap"]["shownSvgs"] == 2
    assert out["sinks"] == [] and out["hash"] == "" and out["reloads"] == 0
    assert after["writes"] == 0


@needs_node
def test_the_window_cache_is_bounded_and_max_is_never_evicted(shared, tmp_path):
    k = consts(shared.script)
    positions = list(range(40, 100))
    replies = shared.replies("1y", range(40 - k["RADIUS"], 100 + k["RADIUS"] + 1))
    ops = [{"op": "input", "span": "1y", "position": p} for p in positions]
    scenarios = [{"name": "s", "hash": "", "ops": [*ops, {"op": "advance", "ms": 5000}, {"op": "sethash", "hash": ""}]}]
    out = play(shared, tmp_path, scenarios, replies)["s"]
    held = [len(step["snap"]["holder"]) for step in out["steps"]]
    assert max(held) <= k["LIMIT"], held
    assert held[-3] == k["LIMIT"]  # the slide ends with a full cache
    resting = out["steps"][-2]
    assert resting["fetches"] == [] and held[-2] == k["LIMIT"]  # at rest the ring is held: nothing is fetched again and again
    last = out["steps"][-1]
    assert last["snap"]["wraps"] == ["max|"] and last["fetches"] == []
    assert "max|" not in last["snap"]["holder"]
    assert len(positions) > k["LIMIT"]


@needs_node
def test_a_drag_across_thirty_positions_shows_the_previous_chart_and_then_the_final_one(shared, tmp_path):
    k = consts(shared.script)
    last = len(shared.starts["1y"]) - 1
    positions = list(range(60, 90))
    around = ring(89, last, k["RADIUS"])
    replies = shared.replies("1y", [60, 89, *around])
    ops = [{"op": "input", "span": "1y", "position": p} for p in positions] + [{"op": "settle"}] * 40
    out = play(shared, tmp_path, [{"name": "s", "hash": "", "manual": True, "ops": ops}], replies)["s"]
    steps = out["steps"][1:]
    drag, rest = steps[: len(positions)], steps[len(positions) :]
    assert all(step["snap"]["wraps"] == ["max|"] and step["snap"]["shownSvgs"] == 2 for step in drag)  # the previous chart
    assert [step["fetches"] for step in drag] == [[shared.url("1y", 60)]] + [[]] * 29  # one wanted window, none between
    assert [step["snap"]["groups"]["1y"]["value"] for step in drag] == [str(p) for p in positions]
    assert all(step["writes"] == 0 for step in drag)  # a drag only previews
    asked = [url for step in rest for url in step["fetches"]]
    assert rest[0]["snap"]["wraps"] == ["max|"]  # the reply for position 60 came after the thumb had left it
    assert asked[0] == shared.url("1y", 89)  # the last position, then the ring around it, nearest first
    assert asked[1:] == [shared.url("1y", q) for q in around]
    assert len(asked) + 1 <= 2 + 2 * k["RADIUS"]  # the drag asked for 60 and 89 and the ring, nothing else
    assert rest[-1]["snap"]["wraps"] == ["1y|" + shared.start_at("1y", 89)]  # the final chart
    assert max(step["inflight"] for step in out["steps"]) <= 1 + k["AHEAD"]
    assert all(len(step["fetches"]) <= k["AHEAD"] for step in rest[1:])  # no round asks for more than the limit
    assert out["steps"][-1]["writes"] == 0


@needs_node
def test_neighbours_are_fetched_when_idle_and_a_failed_one_is_not_asked_again(shared, tmp_path):
    k = consts(shared.script)
    last = len(shared.starts["1y"]) - 1
    replies = shared.replies("1y", [q for q in [76, *ring(76, last, k["RADIUS"]), 59, 58] if q != 75])
    replies[shared.url("1y", 75)] = {"fail": True}
    ops = [
        {"op": "input", "span": "1y", "position": 76},
        {"op": "input", "span": "1y", "position": 74},
        {"op": "input", "span": "1y", "position": 75},
    ]
    out = play(shared, tmp_path, [{"name": "s", "hash": "", "ops": ops}], replies)["s"]
    _start, first, second, third = out["steps"]
    assert first["fetches"] == [shared.url("1y", p) for p in [76, *ring(76, last, k["RADIUS"])]]  # wanted, then nearest first
    assert second["fetches"] == [shared.url("1y", 59), shared.url("1y", 58)]  # the failed 75 is not asked for again
    assert third["fetches"] == [shared.url("1y", 75)]  # the reader drags to it: asked for again
    assert third["snap"]["status"] == {"hidden": False, "text": FAILED_TEXT}


@needs_node
def test_loading_and_failed_states_use_the_fixed_strings_and_keep_the_previous_chart(shared, tmp_path):
    k = consts(shared.script)
    replies = shared.replies("1y", [76, 60])
    replies[shared.url("1y", 50)] = {"status": 404, "body": "", "tree": None}
    ops = [
        {"op": "input", "span": "1y", "position": 76},
        {"op": "advance", "ms": k["DELAY"]},
        {"op": "settle"},
        {"op": "advance", "ms": k["HOLD"]},
        {"op": "input", "span": "1y", "position": 50},
        {"op": "settle"},
        {"op": "input", "span": "1y", "position": 60},
        {"op": "settle"},
        {"op": "advance", "ms": k["HOLD"]},
    ]
    out = play(shared, tmp_path, [{"name": "s", "hash": "", "manual": True, "ops": ops}], replies)["s"]
    _start, asked, loading, shown, held, failing, failed, loading2, good, cleared = out["steps"]
    assert noted(asked["snap"]) == ""  # a reply within the delay needs no note
    assert loading["snap"]["status"] == {"hidden": False, "text": LOADING_TEXT}
    assert loading["snap"]["wraps"] == ["max|"] and loading["snap"]["shownSvgs"] == 2  # the previous chart stays
    assert shown["snap"]["wraps"] == ["1y|2020-05"] and noted(shown["snap"]) == LOADING_TEXT  # held, not flashed
    assert noted(held["snap"]) == ""  # the hold is over and nothing is wanted
    assert failing["snap"]["status"] == {"hidden": False, "text": ""}  # a new wait starts again from the delay
    assert failed["snap"]["status"] == {"hidden": False, "text": FAILED_TEXT}  # a failure is shown at once
    assert failed["snap"]["wraps"] == ["1y|2020-05"] and failed["writes"] == 0
    assert failed["fetches"] == []  # a window in view that failed stops the prefetch: a failing server is not asked 32 times
    assert loading2["snap"]["status"]["text"] == LOADING_TEXT  # the note is already up: it only changes its words
    assert good["snap"]["wraps"] == ["1y|" + shared.start_at("1y", 60)]
    assert noted(good["snap"]) == LOADING_TEXT and noted(cleared["snap"]) == ""  # held for its minimum, then gone
    assert out["hash"] == "" and out["sinks"] == []


@needs_node
def test_a_reload_with_a_hash_fetches_only_the_window_in_view_and_keeps_the_hash(shared, tmp_path):
    k = consts(shared.script)
    last = len(shared.starts["1y"]) - 1
    hash_text = f"#span=1y&from=2020-05&ctx={FIRST_KEY}"
    replies = shared.replies("1y", [75, 76, 77], FIRST_KEY)
    ops = [{"op": "timer"}]
    scenarios = [
        {"name": "first", "hash": hash_text, "ops": ops},
        {"name": "second", "hash": hash_text, "ops": ops},
    ]
    out = play(shared, tmp_path, scenarios, replies, history=shared.history_points())
    first = out["first"]
    start = first["steps"][0]
    wanted = shared.url("1y", 76, FIRST_KEY)
    assert start["fetches"][0] == wanted and "/v1/history" in start["fetches"]
    around = {shared.url("1y", q, FIRST_KEY) for q in ring(76, last, k["RADIUS"])}
    assert set(start["fetches"]) == {wanted, "/v1/history", *around}  # the window in view, then the ring around it
    assert start["writes"] == 0
    assert start["snap"]["wraps"] == ["1y|2020-05"] and start["snap"]["groups"]["1y"]["read"] == "2020-05 to 2021-04"
    assert [layer.split(":")[:2] for layer in start["snap"]["layers"]] == [["div", FIRST_KEY], ["p", FIRST_KEY]]
    assert first["timers"].count(900_000) == 1 and first["reloads"] == 1
    assert first["hash"] == hash_text
    assert out["second"]["steps"][0]["snap"] == start["snap"] and out["second"]["steps"][1]["fetches"] == []


@needs_node
def test_a_fast_reply_never_shows_the_loading_note(shared, tmp_path):
    k = consts(shared.script)
    replies = shared.replies("1y", [76])
    ops = [
        {"op": "input", "span": "1y", "position": 76},
        {"op": "advance", "ms": k["DELAY"] + k["HOLD"] + 1000},
    ]
    out = play(shared, tmp_path, [{"name": "s", "hash": "", "ops": ops}], replies)["s"]
    _start, answered, later = out["steps"]
    assert answered["snap"]["wraps"] == later["snap"]["wraps"] == ["1y|2020-05"]
    assert all(step["snap"]["status"] == {"hidden": False, "text": ""} for step in out["steps"])
    assert later["snap"]["statusWrites"] == []  # the line was never written, not even with an empty text


@needs_node
def test_a_slow_reply_shows_the_note_after_the_delay_and_keeps_it_for_the_hold(shared, tmp_path):
    k = consts(shared.script)
    replies = shared.replies("1y", [76])
    ops = [
        {"op": "input", "span": "1y", "position": 76},
        {"op": "advance", "ms": k["DELAY"] - 1},
        {"op": "advance", "ms": 1},
        {"op": "settle"},
        {"op": "advance", "ms": k["HOLD"] - 1},
        {"op": "advance", "ms": 1},
    ]
    out = play(shared, tmp_path, [{"name": "s", "hash": "", "manual": True, "ops": ops}], replies)["s"]
    _start, asked, early, due, answered, still, over = out["steps"]
    assert [noted(s["snap"]) for s in (asked, early)] == ["", ""]  # nothing before the delay
    assert noted(due["snap"]) == LOADING_TEXT and due["snap"]["clock"] == k["DELAY"]
    assert due["snap"]["wraps"] == ["max|"]  # the previous chart stays under the note
    assert answered["snap"]["wraps"] == ["1y|2020-05"] and noted(answered["snap"]) == LOADING_TEXT
    assert noted(still["snap"]) == LOADING_TEXT  # the note stays for the hold after it appeared
    assert noted(over["snap"]) == "" and over["snap"]["clock"] == k["DELAY"] + k["HOLD"]
    assert over["snap"]["statusWrites"] == [LOADING_TEXT, ""]  # written twice in all: no flicker
    assert all(s["snap"]["statusHiddenWrites"] == [] for s in out["steps"])


@needs_node
def test_dragging_never_toggles_the_status_line_and_the_page_reserves_its_space(shared, tmp_path):
    k = consts(shared.script)
    last = len(shared.starts["1y"]) - 1
    replies = shared.replies("1y", range(0, last + 1))
    ops = [{"op": "input", "span": "1y", "position": p} for p in range(60, 90)]
    ops += [{"op": "advance", "ms": k["DELAY"] + k["HOLD"]}]
    for manual in (False, True):
        scenarios = [{"name": "s", "hash": "", "manual": manual, "ops": ops + ([{"op": "settle"}] * 5 if manual else [])}]
        out = play(shared, tmp_path, scenarios, replies)["s"]
        for step in out["steps"]:
            assert step["snap"]["status"]["hidden"] is False
            assert step["snap"]["statusHiddenWrites"] == [], manual
    page = shared.page
    assert '<p id="window-status" class="muted" role="status" aria-live="polite"></p>' in page
    assert "hidden" not in re.search(r'<p id="window-status"[^>]*>', page).group(0)
    assert page.count(chart.LAZY_STYLE) == 1 and page.count(chart.SHIFT_STYLE) == 1
    assert chart.LAZY_STYLE == '#window-status{order:1;margin-top:8px;min-height:1.25rem;font-size:13px;line-height:1.25rem}\n'  # K206: it was the same reserve with a .25rem margin
    assert ".shift-note[hidden]{display:block;visibility:hidden}\n" in chart.SHIFT_STYLE
    assert "display" not in chart.LAZY_STYLE and "min-height:1.25rem;" in chart.LAZY_STYLE
    assert "status.hidden" not in shared.script


@needs_node
def test_prefetch_goes_outward_from_the_window_in_view_nearest_first(shared, tmp_path):
    k = consts(shared.script)
    last = len(shared.starts["1y"]) - 1
    around = ring(76, last, k["RADIUS"])
    replies = shared.replies("1y", [76, *around])
    out = play(shared, tmp_path, [{"name": "s", "hash": "", "ops": [{"op": "input", "span": "1y", "position": 76}]}], replies)["s"]
    assert out["steps"][1]["fetches"] == [shared.url("1y", q) for q in [76, *around]]
    assert around[:6] == [75, 77, 74, 78, 73, 79]
    # at the latest window only the earlier side exists: the first drag has its windows waiting
    tail = [last - d for d in range(1, k["RADIUS"] + 1)]
    replies = shared.replies("1y", [last, *tail])
    out = play(shared, tmp_path, [{"name": "s", "hash": "#span=1y", "ops": []}], replies)["s"]
    assert [u for u in out["steps"][0]["fetches"] if u != "/v1/history"] == [shared.url("1y", q) for q in [last, *tail]]
    # a span with few positions is covered whole: nine five year starts, the ring stops at the ends
    five_last = len(shared.starts["5y"]) - 1
    replies = shared.replies("5y", range(0, five_last + 1))
    out = play(shared, tmp_path, [{"name": "s", "hash": "#span=5y&from=" + shared.start_at("5y", 4), "ops": []}], replies)["s"]
    asked = [u for u in out["steps"][0]["fetches"] if u != "/v1/history"]
    assert asked == [shared.url("5y", q) for q in [4, *ring(4, five_last, k["RADIUS"])]] and len(asked) == five_last + 1


@needs_node
def test_prefetch_waits_for_the_wanted_window_and_never_exceeds_the_parallel_limit(shared, tmp_path):
    k = consts(shared.script)
    last = len(shared.starts["1y"]) - 1
    around = ring(76, last, k["RADIUS"])
    replies = shared.replies("1y", [76, *around])
    ops = [{"op": "input", "span": "1y", "position": 76}] + [{"op": "settle"}] * (len(around) + 3)
    out = play(shared, tmp_path, [{"name": "s", "hash": "", "manual": True, "ops": ops}], replies)["s"]
    _start, asked, *rest = out["steps"]
    assert asked["fetches"] == [shared.url("1y", 76)] and asked["inflight"] == 1  # nothing else while it is awaited
    assert [len(s["fetches"]) for s in rest[:3]] == [k["AHEAD"]] * 3  # then AHEAD at a time, nearest first
    assert max(s["inflight"] for s in out["steps"]) <= k["AHEAD"]
    flat = [u for s in out["steps"] for u in s["fetches"] if u != "/v1/history"]
    assert flat == [shared.url("1y", q) for q in [76, *around]]
    assert out["steps"][-1]["inflight"] == 0 and out["steps"][-1]["fetches"] == []  # and then it stops


@needs_node
def test_prefetch_never_starts_while_a_wanted_request_is_in_flight(shared, tmp_path):
    k = consts(shared.script)
    last = len(shared.starts["1y"]) - 1
    held = [76, *ring(76, last, k["RADIUS"])]
    replies = shared.replies("1y", [*held, 40, 59, 58, 57, 56, 55, 54])
    ops = [{"op": "input", "span": "1y", "position": 76}] + [{"op": "settle"}] * (len(held) + 2)
    ops += [
        {"op": "input", "span": "1y", "position": 40},  # not held: asked for at once
        {"op": "input", "span": "1y", "position": 70},  # held: shown at once, and nothing is fetched while 40 is awaited
        {"op": "settle"},
    ]
    out = play(shared, tmp_path, [{"name": "s", "hash": "", "manual": True, "ops": ops}], replies)["s"]
    *_before, far, near, answered = out["steps"]
    assert far["fetches"] == [shared.url("1y", 40)] and far["inflight"] == 1
    assert near["fetches"] == [] and near["inflight"] == 1
    assert near["snap"]["wraps"] == ["1y|" + shared.start_at("1y", 70)]
    assert answered["fetches"][:1] == [shared.url("1y", 59)]  # the answer arrives, then the ring around 70 resumes
    assert answered["snap"]["wraps"] == near["snap"]["wraps"]  # the late window for position 40 is not shown


@needs_node
def test_a_cached_window_is_shown_at_once_and_without_a_request_for_it(shared, tmp_path):
    k = consts(shared.script)
    last = len(shared.starts["1y"]) - 1
    replies = shared.replies("1y", [76, *ring(76, last, k["RADIUS"]), *ring(70, last, k["RADIUS"])])
    ops = [{"op": "input", "span": "1y", "position": 76}, {"op": "input", "span": "1y", "position": 70}]
    out = play(shared, tmp_path, [{"name": "s", "hash": "", "ops": ops}], replies)["s"]
    moved = out["steps"][2]
    assert moved["sync"]["snap"]["wraps"] == ["1y|" + shared.start_at("1y", 70)]  # shown before any reply could arrive
    assert moved["sync"]["snap"]["shownSvgs"] == 2 and moved["sync"]["snap"]["status"]["text"] == ""
    assert shared.url("1y", 70) not in moved["sync"]["fetches"] + moved["fetches"]  # it was held: no request for it


def test_the_smoothness_numbers_are_the_planned_ones_and_hold_together(shared):
    k = consts(shared.script)
    assert {name: k[name] for name in ("LIMIT", "RADIUS", "AHEAD", "DELAY", "HOLD")} == {
        "LIMIT": 48, "RADIUS": 16, "AHEAD": 2, "DELAY": 300, "HOLD": 500,
    }  # fmt: skip
    assert k["LIMIT"] >= 2 * k["RADIUS"] + 1 + 8  # the ring and the window in view fit with room for other spans
    assert 1 <= k["AHEAD"] <= 2 and k["DELAY"] < k["HOLD"] < 1000


@needs_node
def test_a_series_click_fetches_the_layer_into_the_window_and_a_later_click_does_not_fetch(shared, tmp_path):
    keys = list(chart.CONTEXT_TEXT)
    replies = shared.replies("1y", [75, 76, 77])
    for key in keys[:2]:
        replies.update(shared.replies("1y", [75, 76, 77], key))
    ops = [
        {"op": "ctxbtn", "index": 1},
        {"op": "ctxbtn", "index": 0},
        {"op": "ctxbtn", "index": 1},
        {"op": "ctxbtn", "index": 2},
    ]
    out = play(shared, tmp_path, [{"name": "s", "hash": "#span=1y&from=2020-05", "ops": ops}], replies)["s"]
    start, chosen, none, again, other = out["steps"]
    assert start["snap"]["layers"] == []
    assert chosen["fetches"][0] == shared.url("1y", 76, keys[0])  # the held window asked for once, with the series
    assert [layer.split(":")[:2] for layer in chosen["snap"]["layers"]] == [["div", keys[0]], ["p", keys[0]]]
    assert chosen["snap"]["ctxPressed"] == [keys[0]]
    assert none["fetches"] == [] and none["snap"]["layers"] == [] and none["snap"]["ctxPressed"] == ["none"]
    assert again["fetches"] == [] and again["snap"]["ctxPressed"] == [keys[0]]
    assert other["fetches"][0] == shared.url("1y", 76, keys[1])
    assert [layer.split(":")[:2] for layer in other["snap"]["layers"]] == [["div", keys[1]], ["p", keys[1]]]
    assert out["hash"] == f"#span=1y&from=2020-05&ctx={keys[1]}" and out["sinks"] == []


HOSTILE_HASHES = [
    "#span=2y",
    "#span=1y&from=2020-05&from=2020-06",
    "#span=5y&from=2020-05",
    "#span=1y&ctx=nope",
    f"#span=1y&from=2020-05&ctx={FIRST_KEY}&extra=1",
    "#span=1%79",
    "#span=",
    "#span=1y&from=",
    "#span=max&from=2020-05",
    "#span=1y&ctx=",
    "#from=2020-05",
    f"#ctx={FIRST_KEY}&span=1y",
]


@needs_node
def test_a_hostile_hash_is_the_max_chart_with_no_window_fetched(shared, tmp_path):
    replies = {}
    for position in range(60, 80):
        replies.update(shared.replies("1y", [position]))
    scenarios = [{"name": f"h{i}", "hash": h, "ops": []} for i, h in enumerate(HOSTILE_HASHES)]
    out = play(shared, tmp_path, scenarios, replies)
    for i, text in enumerate(HOSTILE_HASHES):
        run_out = out[f"h{i}"]
        (step,) = run_out["steps"]
        assert step["snap"]["wraps"] == ["max|"], text
        assert step["fetches"] == ["/v1/history"], text
        assert step["writes"] == 0 and run_out["hash"] == text, text
        assert step["snap"]["pressed"] == ["max"] and step["snap"]["ctxPressed"] == ["none"], text
        assert step["snap"]["holder"] == [], text


@needs_node
def test_the_markers_the_legend_and_the_layer_come_from_the_reply_through_text_and_import_only(shared, tmp_path):
    url = shared.url("1y", 76, FIRST_KEY)
    good = shared.reply(url)
    sentence = 'Hostile <b>markup</b> & "quotes" <script>x()</script>'
    text = good["body"]
    old = next(e for e in ET.fromstring(text).iter() if e.get("class") == "ctx-legend").text
    changed = text.replace(escape(old), escape(sentence), 1)
    assert changed != text and ET.fromstring(changed) is not None
    replies = {url: {"status": 200, "body": changed, "tree": reply_tree(changed)}}
    scenarios = [{"name": "s", "hash": f"#span=1y&from=2020-05&ctx={FIRST_KEY}", "dump": True, "ops": []}]
    out = play(shared, tmp_path, scenarios, replies)["s"]
    (step,) = out["steps"]
    (wrap,) = step["snap"]["dom"]
    assert wrap["attrs"]["class"] == "span win" and wrap["attrs"]["data-from"] == "2020-05"
    kinds = [kid["tag"] for kid in wrap["kids"]]
    available = ET.fromstring(changed).get("data-available").split(",")
    assert kinds == ["svg", "svg"] + ["div"] * len(available) + ["p"]
    drawn = wrap["kids"][0]
    assert drawn["attrs"]["viewBox"] == f"0 0 {svg.WIDTH} {svg.HEIGHT}"
    assert wrap["kids"][1]["attrs"]["class"] == "marks"  # the marker layer comes second, as the page's wrapper holds it
    boxes = {kid["attrs"]["data-series"]: kid for kid in wrap["kids"] if kid["tag"] == "div"}
    assert [kid["tag"] for kid in boxes[FIRST_KEY]["kids"]] == ["svg"] and boxes[FIRST_KEY]["attrs"]["data-loaded"] == "yes"
    assert all("data-loaded" not in box["attrs"] for key, box in boxes.items() if key != FIRST_KEY)
    legend = wrap["kids"][-1]
    assert legend["attrs"]["class"] == "ctx-legend" and legend["attrs"]["data-series"] == FIRST_KEY
    swatch, words = legend["kids"]
    assert swatch["attrs"]["class"] == "ctx-swatch" and swatch["kids"] == [{"text": "■"}]
    assert words["kids"] == [{"text": " " + sentence}]
    assert 'b' not in {n.get("tag") for n in all_nodes(wrap)} and "script" not in {n.get("tag") for n in all_nodes(wrap)}
    assert out["imported"] == 3 and out["created"] == 1 + len(available) + 3
    assert out["sinks"] == []


def all_nodes(node):
    yield node
    for kid in node.get("kids", []):
        yield from all_nodes(kid)


@needs_node
def test_the_hover_reads_the_points_of_a_fetched_window(shared, tmp_path):
    points = shared.history_points()
    replies = {**shared.replies("1y", [76]), **shared.replies("5y", [4])}
    ops = [
        {"op": "hover", "key": "1y|2020-05", "x": 0},
        {"op": "hover", "key": "1y|2020-05", "x": 720},
        {"op": "sethash", "hash": "#span=5y&from=" + shared.start_at("5y", 4)},
        {"op": "hover", "key": "5y|" + shared.start_at("5y", 4), "x": 720},
    ]
    out = play(shared, tmp_path, [{"name": "s", "hash": "#span=1y&from=2020-05", "ops": ops}], replies, history=points)["s"]
    _start, left, right, _moved, five = out["steps"]
    assert left["snap"]["hoverText"] == "2020-05  d2020-05  B  back-test"
    assert right["snap"]["hoverText"] == "2021-04  d2021-04  B  back-test"  # the 12th month of the window
    first = shared.start_at("5y", 4)
    at = [p["ref_period"] for p in points].index(first)
    assert five["snap"]["hoverText"] == f"{points[at + 59]['ref_period']}  d{points[at + 59]['ref_period']}  B  back-test"
