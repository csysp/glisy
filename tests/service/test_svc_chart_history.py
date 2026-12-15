"""The History card of the chart page, slice 2 of the frontend (quick 261215-p2u, RA-3, K206).

The card is the one of the design canvas: the title and the span switcher as a segmented control, the Compare with
chips, the chart over the whole width of the card with the stripe colours of the canvas, then the hover line, the
control group of a shiftable span (Earlier and Later, the range with its label, the window label, the Latest button) and
the caption. It is all style (``chart.STYLE`` and its three parts) over the markup that was already there, plus the
two buttons Earlier and Later and the one wrapper span of the controls. Everything runs offline: the served page
through Starlette's ``TestClient`` on a copy of the shared combined world, and the served script under node against the
stub DOM of ``svc_lazy``. Expected values are written out here or read from the operations, never from the code
under test; the colours are read from the style and the contrast is computed here. No browser is run.
"""

from __future__ import annotations

import re

import pytest
from svc_lazy import (
    NODE,
    fetch,
    five_series,
    long_history_operations,
    make_app,
    page_tree,
    reply_tree,
    run,
    window_url,
)
from svc_surfaces import rest_client
from svc_worlds import combined_world, world_copy

from gli import chart, svg
from gli.context import view

SERIES = ("sp500", "nasdaqcom", "nasdaqus500ew", "sp500ew", "rsp")
NAMES = ("S&amp;P 500", "Nasdaq Composite", "Nasdaq US 500 Large Cap Equal Weight", "S&amp;P 500 Equal Weight")
CANVAS_STRIPES = ("#FDE8E6", "#FFF5E3", "#F3F4F9", "#EEF8F2", "#DDF3EC")  # Crunch to Abundant, read from the canvas
TOUCH = "@media (pointer:coarse),(hover:none)"
needs_node = pytest.mark.skipif(NODE is None, reason="node is not installed")


@pytest.fixture(scope="module")
def world(tmp_path_factory, repo_root):
    return combined_world(tmp_path_factory, repo_root)


@pytest.fixture
def db(world, tmp_path):
    return world_copy(world, tmp_path / "gli.db")


@pytest.fixture
def long_site(db, repo_root, monkeypatch):
    """The served app over 154 synthetic months with the five budget series: ``(client, page text)``."""
    monkeypatch.setattr(view, "page_series", lambda _settings: five_series())
    with rest_client(make_app(db, repo_root, operations=long_history_operations(154))) as client:
        yield client, client.get("/").text


def card(text: str) -> str:
    found = re.search(r'<section class="card hist">\n(.*?)\n</section>', text, re.DOTALL)
    assert found, text[:300]
    return found.group(1)


def style_of(text: str) -> str:
    return re.search(r'<style nonce="[^"]*">\n(.*?)</style>', text, re.DOTALL).group(1)


def rules(style: str, selector: str) -> dict[str, str]:
    """The declarations of every one-line rule of ``style`` whose selector list holds ``selector``, merged in order."""
    merged: dict[str, str] = {}
    for block in re.finditer(r"^([^{}@\n][^{}\n]*)\{([^{}]*)\}$", style, re.MULTILINE):
        if selector in [s.strip() for s in block.group(1).split(",")]:
            merged.update(dict(item.split(":", 1) for item in block.group(2).split(";") if item))
    assert merged, selector
    return merged


def touch_rules(style: str) -> dict[str, dict[str, str]]:
    """The rules inside the one touch media rule of ``style``: selector to declarations."""
    found = re.search(re.escape(TOUCH) + r"\{(.*)\}$", style, re.MULTILINE)
    assert found, style
    return {
        sel: dict(item.split(":", 1) for item in body.split(";") if item)
        for sel, body in re.findall(r"([^{}]+)\{([^{}]*)\}", found.group(1))
    }


def luminance(colour: str) -> float:
    if len(colour) == 4:  # #rgb is #rrggbb
        colour = "#" + "".join(c * 2 for c in colour[1:])
    channels = [int(colour[i : i + 2], 16) / 255 for i in (1, 3, 5)]
    lin = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


def ratio(a: str, b: str) -> float:
    high, low = sorted((luminance(a), luminance(b)), reverse=True)
    return (high + 0.05) / (low + 0.05)


def stripe(index: int) -> str:
    return rules(chart.STYLE, f".band:nth-of-type({index})")["fill"]


def window_reply(client, span: str, start: str | None, series: str | None = None) -> dict:
    url = window_url(span, start, series)
    status, _headers, raw = fetch(client, url, None)
    assert status == 200, url
    text = raw.decode("utf-8")
    return {"status": 200, "body": text, "tree": reply_tree(text)}


def groups(snap: dict) -> dict:
    return snap["groups"]


# -- the tracer: GET / over a long history, then Earlier under the served script -------------------------------


@needs_node
def test_the_served_history_card_reads_in_the_order_of_the_design_and_earlier_moves_the_window_end_to_end(
    long_site, tmp_path
):
    client, text = long_site
    body = card(text)
    order = [
        "<h2>History</h2>",
        '<div id="spans" role="group" aria-label="Time span">',
        '<div id="overlays" role="group" aria-label="Compare with an index">',
        '<p id="ctx-note" class="muted" hidden>',
        '<p id="window-status" class="muted" role="status" aria-live="polite"></p>',
        '<div id="windows"></div>',
        '<div class="span" id="span-max"',
        '<p id="hover" class="muted" aria-live="polite">Hover the chart for a month.</p>',
        '<div class="shift" id="shift-1y"',
        '<div class="shift" id="shift-5y"',
    ]
    at = [body.index(part) for part in order]
    assert at == sorted(at) and len(set(at)) == len(order)
    assert body.rstrip().endswith("</div>") and body.count('<div class="shift"') == 2
    group = re.search(r'<div class="shift" id="shift-1y".*?\n</div>', body, re.DOTALL).group(0).split("\n")
    assert group[1:11] == [
        '<span class="shift-bar">',
        '<button type="button" class="shift-earlier" aria-label="Earlier">&larr;</button>',
        '<button type="button" class="shift-later" aria-label="Later">&rarr;</button>',
        '<span class="shift-slide">',
        '<label for="shift-1y-range" class="muted">Start month:</label>',
        '<input type="range" id="shift-1y-range" min="0" max="142" step="1" value="142" autocomplete="off">',
        "</span>",
        '<span class="shift-read" aria-hidden="true">2025-11 to 2026-10</span>',
        '<button type="button" class="shift-latest">Latest year</button>',
        "</span>",
    ]
    # the served script: Earlier from the latest window writes the neighbouring start, and the page follows it
    tree, script = page_tree(text)
    replies = {window_url("1y", s): window_reply(client, "1y", s) for s in ("2025-09", "2025-10")}
    scenario = {"name": "earlier", "hash": "#span=1y", "ops": [{"op": "earlier", "span": "1y"}, {"op": "hashchange"}]}
    out = run(tmp_path, script, tree, replies, [scenario])["earlier"]
    start, clicked, followed = out["steps"]
    assert groups(start["snap"])["1y"]["value"] == "142" and groups(start["snap"])["1y"]["laterDisabled"] is True
    assert clicked["writes"] == 1 and out["hash"] == "#span=1y&from=2025-10"
    after = groups(followed["snap"])["1y"]
    assert after["value"] == "141" and after["read"] == "2025-10 to 2026-09" and after["hidden"] is False
    assert (after["earlierDisabled"], after["laterDisabled"], after["latestDisabled"]) == (False, False, False)
    assert after["noteHidden"] is False and followed["snap"]["wraps"] == ["1y|2025-10"]


# -- the markup ---------------------------------------------------------------------------------------------------


def test_every_control_of_the_card_is_a_real_button_or_range_with_a_name(long_site):
    _client, text = long_site
    body = card(text)
    buttons = re.findall(r"<button\b([^>]*)>([^<]*)</button>", body)
    assert len(buttons) == 4 + 6 + 2 * 3  # the spans, None and five series, Earlier, Later and Latest of two groups
    assert all(attrs.startswith(' type="button"') for attrs, _label in buttons)
    named = {re.search(r'aria-label="([^"]*)"', a).group(1) for a, _l in buttons if "aria-label=" in a}
    assert named == {"Earlier", "Later"}
    assert all(label.strip() for attrs, label in buttons if "aria-label=" not in attrs)
    for key in ("1y", "5y"):
        assert f'<label for="shift-{key}-range" class="muted">' in body and f'<input type="range" id="shift-{key}-range"' in body
    for hostile in ("onclick", "tabindex", "role=\"button\"", "style=", "src=", "<a "):
        assert hostile not in body, hostile
    assert text.count("<button") == text.count("</button>") == len(buttons)


def test_the_compare_with_chips_are_none_then_the_series_in_the_order_of_the_registry(long_site):
    _client, text = long_site
    body = card(text)
    chips = re.search(r'<div id="overlays".*?\n</div>', body, re.DOTALL).group(0)
    assert chips.split("\n")[1] == '<span class="muted">Compare with</span>'
    found = re.findall(r'<button type="button" data-ctx="([^"]+)" aria-pressed="(true|false)">([^<]*)</button>', chips)
    assert [(k, p) for k, p, _n in found] == [("none", "true")] + [(k, "false") for k in SERIES]
    assert [n for _k, _p, n in found[1:3]] == list(NAMES[:2]) and found[0][2] == "None"
    assert "Overlay:" not in text and 'aria-label="Index overlay"' not in text


def test_a_short_page_has_the_card_with_one_span_button_and_no_shift_group_and_no_chips_without_a_series(
    db, repo_root
):
    with rest_client(make_app(db, repo_root)) as client:
        text = client.get("/").text
    body = card(text)
    assert re.findall(r'<button type="button" data-span="([a-z0-9]+)"', body) == ["max"]
    for gone in ('class="shift"', "shift-earlier", 'id="overlays"', "Compare with", 'id="windows"', 'id="window-status"'):
        assert gone not in body, gone
    assert body.index("<h2>History</h2>") < body.index('id="spans"') < body.index('<div class="span" id="span-max"')
    assert body.index('<div class="span" id="span-max"') < body.index('<p id="hover"')


# -- the style -------------------------------------------------------------------------------------------------------


def test_the_card_is_a_wrapping_flex_card_and_no_rule_gives_display_to_an_element_the_script_hides(long_site):
    _client, text = long_site
    style = style_of(text)
    hist = rules(chart.STYLE, ".hist")
    assert (hist["display"], hist["flex-wrap"]) == ("flex", "wrap")
    assert rules(chart.STYLE, ".hist>*")["flex"] == "0 0 100%" and rules(chart.STYLE, "#windows")["display"] == "contents"
    assert rules(chart.STYLE, ".hist>h2")["flex"] == "1 1 auto" and rules(chart.STYLE, ".hist>#spans")["margin"] == "0 0 0 auto"
    assert rules(chart.STYLE, "#spans")["display"] == "flex" and rules(chart.CONTEXT_STYLE, "#overlays")["display"] == "flex"
    # the script hides these by the hidden attribute; an author display rule on any of them would show them again
    hidden_by_script = (".shift", "#ctx-note", ".ctx", "div.ctx", ".ctx-legend", ".span", "div.span", ".win", "#windows .span")
    for block in re.finditer(r"^([^{}@\n][^{}\n]*)\{([^{}]*)\}$", style, re.MULTILINE):
        selectors = [s.strip() for s in block.group(1).split(",")]
        if any(s in hidden_by_script for s in selectors):
            assert "display" not in block.group(2), block.group(0)
    assert not re.search(r"\.shift\{[^}]*display", style) and "display:none" not in style
    assert rules(chart.SHIFT_STYLE, ".shift-note[hidden]") == {"display": "block", "visibility": "hidden"}  # the reserve


def test_the_focus_order_is_the_document_order_because_only_unfocusable_boxes_are_ordered(long_site):
    _client, text = long_site
    style = style_of(text)
    ordered = {
        block.group(1).strip(): re.search(r"(?:^|;)order:([^;]*)", block.group(2)).group(1)
        for block in re.finditer(r"^([^{}@\n][^{}\n]*)\{([^{}]*)\}$", style, re.MULTILINE)
        if re.search(r"(?:^|;)order:", block.group(2))
    }
    # the hover line and the status line (never focusable) sit under the chart, the groups under them; the controls
    # that take focus (spans, chips, groups) follow the document order and the groups come last in the document too
    assert ordered == {"#hover": "2", ".shift": "2", "#window-status": "1"}
    body = card(text)
    focusable = re.findall(r'<button type="button" (?:data-span|data-ctx|class)="([^"]+)"|<input type="range" id="([^"]+)"', body)
    flat = [a or b for a, b in focusable]
    assert flat == (
        ["max", "10y", "5y", "1y", "none", *SERIES]
        + ["shift-earlier", "shift-later", "shift-1y-range", "shift-latest"]
        + ["shift-earlier", "shift-later", "shift-5y-range", "shift-latest"]
    )


def test_the_chart_fills_the_card_and_its_layers_follow_it(long_site):
    _client, text = long_site
    style = style_of(text)
    assert rules(chart.STYLE, "div.span svg") == {"display": "block", "width": "100%"}
    assert rules(chart.STYLE, "svg.marks") == {"position": "absolute", "left": "0", "top": "0", "pointer-events": "none"}
    assert rules(chart.CONTEXT_STYLE, "div.ctx")["width"] == "100%" and rules(chart.STYLE, "div.span")["position"] == "relative"
    assert rules(chart.STYLE, "svg")["height"] == "auto"  # the viewBox keeps the shape, the attributes stay the ones svg.py writes
    max_chart = re.search(r'<div class="span" id="span-max".*?\n(<svg .*?>)', card(text), re.DOTALL).group(1)
    assert 'viewBox="0 0 720 300"' in max_chart and 'width="720" height="300"' in max_chart
    assert style.count("width:100%") >= 3 and "px" not in rules(chart.STYLE, "div.span svg")["width"]


def test_the_canvas_stripe_colours_cover_the_five_bands_by_position_over_the_stored_fills(long_site):
    _client, text = long_site
    assert [stripe(i) for i in range(1, 6)] == list(CANVAS_STRIPES)
    chart_svg = re.search(r'<div class="span" id="span-max".*?\n(<svg .*?</svg>)', card(text), re.DOTALL).group(1)
    rects = re.findall(r'<rect class="band"[^>]* fill="(#[0-9a-f]{6})"/>', chart_svg)
    assert rects == list(svg.BAND_FILLS) and chart_svg.count("<rect") == 5  # the stored fills stay; the style overrides them
    assert rules(chart.STYLE, ".band-name") == {"fill": "#59607F", "fill-opacity": "1"}


def test_the_chart_line_and_the_overlay_take_the_canvas_colours_in_css_only(long_site):
    _client, text = long_site
    assert rules(chart.STYLE, ".live") == {"stroke": "#3B4BDB", "stroke-width": "3"} == rules(chart.STYLE, ".backtest")
    assert rules(chart.STYLE, ".end") == {"fill": "#3B4BDB"}
    assert rules(chart.CONTEXT_STYLE, ".ctx-line") == {"stroke": "#B45309", "stroke-dasharray": "6 4"}
    assert rules(chart.CONTEXT_STYLE, ".ctx-swatch") == {"color": "#B45309"}
    assert rules(chart.CONTEXT_STYLE, ".ctx-axis") == rules(chart.CONTEXT_STYLE, ".ctx-tick") == {"stroke": "#8A5300"}
    assert rules(chart.CONTEXT_STYLE, ".ctx-label") == {"fill": "#8A5300"} and rules(chart.CONTEXT_STYLE, ".ctx-point") == {"fill": "#B45309"}
    dot = '#overlays button[aria-pressed="true"]:not([data-ctx=none])::before'
    assert rules(chart.CONTEXT_STYLE, dot)["background"] == "#B45309"  # the chip dot is the colour of the line it shows
    # the layer markup keeps the attributes chart.py wrote (the style wins over them), so the stored bytes are unchanged
    assert 'stroke="#2b6cb0"' in chart.context_layers(["2014-01", "2014-02"], five_series())[0].layer


def test_every_text_pair_of_the_card_is_4_5_to_1_and_every_mark_3_to_1(long_site):
    _client, text = long_site
    style = style_of(text)
    panel = rules(chart.SHIFT_STYLE, ".shift-bar")["background"]
    white = rules(chart.STYLE, ".card")["background"]
    seg, chip = rules(chart.STYLE, "#spans"), rules(chart.CONTEXT_STYLE, "#overlays button")
    on = lambda sel, part: rules(part, sel + '[aria-pressed="true"]')  # noqa: E731
    texts = {
        "span button": (rules(chart.STYLE, "#spans button")["color"], seg["background"]),
        "span button pressed": (on("#spans button", chart.STYLE)["color"], on("#spans button", chart.STYLE)["background"]),
        "chip": (chip["color"], chip["background"]),
        "chip pressed": (on("#overlays button", chart.CONTEXT_STYLE)["color"], on("#overlays button", chart.CONTEXT_STYLE)["background"]),
        "shift chip": (rules(chart.SHIFT_STYLE, ".shift button")["color"], rules(chart.SHIFT_STYLE, ".shift button")["background"]),
        "label on the panel": (rules(chart.STYLE, ".muted")["color"], panel),
        "window label on the panel": (rules(chart.STYLE, "body")["color"], panel),
        "caption": (rules(chart.CONTEXT_STYLE, ".ctx-legend")["color"], white),
        "caption note": (rules(chart.STYLE, ".muted")["color"], white),
        "overlay scale label": (rules(chart.CONTEXT_STYLE, ".ctx-label")["fill"], white),
    }
    for index in range(1, 6):
        texts[f"band name on stripe {index}"] = (rules(chart.STYLE, ".band-name")["fill"], stripe(index))
        texts[f"overlay scale label on stripe {index}"] = (rules(chart.CONTEXT_STYLE, ".ctx-label")["fill"], stripe(index))
    for name, (fore, back) in texts.items():
        assert ratio(fore, back) >= 4.5, (name, fore, back, ratio(fore, back))
    dot = rules(chart.CONTEXT_STYLE, '#overlays button[aria-pressed="true"]:not([data-ctx=none])::before')["background"]
    line, over = rules(chart.STYLE, ".live")["stroke"], rules(chart.CONTEXT_STYLE, ".ctx-line")["stroke"]
    ring = re.search(r"#[0-9A-Fa-f]{6}", rules(chart.STYLE, "button:focus-visible")["outline"]).group(0)
    marks = {
        "dot on its chip": (dot, on("#overlays button", chart.CONTEXT_STYLE)["background"]),
        "range accent on the panel": (rules(chart.SHIFT_STYLE, ".shift input")["accent-color"], panel),
        "focus ring on the panel": (ring, panel),
        "focus ring on the segmented control": (ring, seg["background"]),
        "focus ring on a chip": (ring, chip["background"]),
        "overlay axis on white": (rules(chart.CONTEXT_STYLE, ".ctx-axis")["stroke"], white),
    }
    for index in range(1, 6):
        marks[f"index line on stripe {index}"] = (line, stripe(index))
        marks[f"overlay line on stripe {index}"] = (over, stripe(index))
    for name, (fore, back) in marks.items():
        assert ratio(fore, back) >= 3.0, (name, fore, back, ratio(fore, back))
    assert style.count(line) >= 3


def test_every_control_is_36_pixels_tall_and_44_on_a_coarse_pointer(long_site):
    _client, text = long_site
    parts = {
        "#spans button": chart.STYLE,
        "#overlays button": chart.CONTEXT_STYLE,
        ".shift button": chart.SHIFT_STYLE,
    }
    for selector, part in parts.items():
        assert rules(part, selector)["min-height"] == "36px", selector
        assert touch_rules(part)[selector] == {"min-width": "44px", "min-height": "44px"}, selector
    assert touch_rules(chart.SHIFT_STYLE)[".shift input"] == {"min-height": "44px"}
    for part in (chart.STYLE, chart.CONTEXT_STYLE, chart.SHIFT_STYLE):
        assert part.count("@media") == 1 and part.count(TOUCH) == 1
    assert style_of(text).count(TOUCH) == 3 and "(max-width" not in style_of(text) and "(min-width" not in style_of(text)


# -- Earlier and Later under the served script -------------------------------------------------------------------------


def scenario(name: str, hash_: str, *ops: dict) -> dict:
    return {"name": name, "hash": hash_, "ops": [*ops, {"op": "hashchange"}]}


@needs_node
def test_earlier_and_later_step_one_position_and_never_past_the_ends(long_site, tmp_path):
    client, text = long_site
    tree, script = page_tree(text)
    starts = {"1y": ("2014-01", "2025-04", "2025-05", "2025-06", "2025-10"), "5y": ("2021-01", "2020-01")}
    replies = {
        window_url(span, start): window_reply(client, span, start) for span, found in starts.items() for start in found
    }
    one = lambda op: {"op": op, "span": "1y"}  # noqa: E731
    five = lambda op: {"op": op, "span": "5y"}  # noqa: E731
    scenarios = [
        scenario("earlier", "#span=1y&from=2025-05", one("earlier")),
        scenario("later", "#span=1y&from=2025-05", one("later")),
        scenario("later to latest", "#span=1y&from=2025-10", one("later")),
        scenario("earlier at the first window", "#span=1y&from=2014-01", one("earlier")),
        scenario("five years earlier", "#span=5y", five("earlier")),
        scenario("five years earlier again", "#span=5y&from=2021-01", five("earlier")),
        scenario("five years later", "#span=5y&from=2021-01", five("later")),
    ]
    out = run(tmp_path, script, tree, replies, scenarios)
    expect = {
        "earlier": ("#span=1y&from=2025-04", "1y", "135", "2025-04 to 2026-03"),
        "later": ("#span=1y&from=2025-06", "1y", "137", "2025-06 to 2026-05"),
        "later to latest": ("#span=1y", "1y", "142", "2025-11 to 2026-10"),
        "earlier at the first window": ("#span=1y&from=2014-01", "1y", "0", "2014-01 to 2014-12"),
        "five years earlier": ("#span=5y&from=2021-01", "5y", "7", "2021-01 to 2025-12"),
        "five years earlier again": ("#span=5y&from=2020-01", "5y", "6", "2020-01 to 2024-12"),
        "five years later": ("#span=5y", "5y", "8", "2021-11 to 2026-10"),
    }
    for name, (hash_, span, value, read) in expect.items():
        steps = out[name]["steps"]
        assert out[name]["hash"] == hash_, name
        shown = groups(steps[-1]["snap"])[span]
        assert (shown["value"], shown["read"], shown["valuetext"]) == (value, read, read), name
        assert steps[1]["writes"] == 1, name  # one click writes the hash once; the page follows on the hashchange


@needs_node
def test_the_buttons_disable_at_the_ends_and_a_step_keeps_the_series(long_site, tmp_path):
    client, text = long_site
    tree, script = page_tree(text)
    replies = {
        window_url("1y", start, series): window_reply(client, "1y", start, series)
        for start in ("2025-04", "2025-05", "2025-06")
        for series in (None, "sp500")
    }
    scenarios = [
        scenario("first", "#span=1y&from=2014-01"),
        scenario("middle", "#span=1y&from=2025-05"),
        scenario("latest", "#span=1y"),
        scenario("series earlier", "#span=1y&from=2025-05&ctx=sp500", {"op": "earlier", "span": "1y"}),
        scenario("series later", "#span=1y&from=2025-05&ctx=sp500", {"op": "later", "span": "1y"}),
    ]
    out = run(tmp_path, script, tree, replies, scenarios)
    flags = {
        name: (g["earlierDisabled"], g["laterDisabled"], g["latestDisabled"])
        for name in ("first", "middle", "latest")
        for g in [groups(out[name]["steps"][-1]["snap"])["1y"]]
    }
    assert flags == {"first": (True, False, False), "middle": (False, False, False), "latest": (False, True, True)}
    assert out["series earlier"]["hash"] == "#span=1y&from=2025-04&ctx=sp500"
    assert out["series later"]["hash"] == "#span=1y&from=2025-06&ctx=sp500"
    assert out["series earlier"]["steps"][-1]["snap"]["ctxPressed"] == ["sp500"]
    assert all(out[name]["sinks"] == [] and out[name]["reloads"] == 0 for name in out)
