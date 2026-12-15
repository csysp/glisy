"""The chart page shell, slice 1 of the frontend (quick 261214-sev, RA-3, K203): header, hero, early readings, pillars.

The page gets its look from the design canvas: a header with the service-health line, the hero card (the latest
official print), the early readings (a flash or nowcast newer than that print), the History card around the chart
section that was already there, three pillar cards and a footer with two disclaimer lines. Everything runs offline:
the served page through Starlette's ``TestClient`` on a copy of the shared combined world, and the parts one by one
through ``chart.page_html`` with small stand-in objects. Expected values are written out here or read from the
operations, never from the page code under test.
"""

from __future__ import annotations

import math
import re
from types import SimpleNamespace as NS

import pytest
from svc_lazy import make_app, make_ops
from svc_surfaces import rest_client
from svc_worlds import combined_world, world_copy

from gli import chart, disclaimer, svg

FORBIDDEN = ("DX" + "Y", "US" + "DX")
EDGES = (16.0, 31.0, 69.0, 84.0)
NAMES = ("Crunch", "Tightening", "Neutral", "Expanding", "Abundant")
HOSTILE = "<img src=x onerror=alert(1)>\"&'"
HOOKS = {"shift-latest", "shift-later"}  # classes the shift script looks up and no rule styles (K206: Later joins Latest)
ESCAPED = "&lt;img src=x onerror=alert(1)&gt;&quot;&amp;&#x27;"


@pytest.fixture(scope="module")
def world(tmp_path_factory, repo_root):
    return combined_world(tmp_path_factory, repo_root)


@pytest.fixture
def db(world, tmp_path):
    return world_copy(world, tmp_path / "gli.db")


def served(db, repo_root) -> str:
    with rest_client(make_app(db, repo_root)) as client:
        response = client.get("/")
    assert response.status_code == 200
    return response.text


def cards(text: str) -> list[tuple]:
    """``(label, weight text or None, the classes of the fill or None, the line)`` of every pillar card."""
    out = []
    for body in re.findall(r'<article class="card stack">\n(.*?)\n</article>', text, re.DOTALL):
        found = re.fullmatch(
            r'<div class="ph"><h2 class="pn">(.*?)</h2>(?:<span class="pw">(.*?)</span>)?</div>\n'
            r'<div class="bar" aria-hidden="true">(?:<span class="fill ([a-z0-9 ]+)"></span>)?</div>\n'
            r'<p class="pt">(.*?)</p>',
            body,
        )
        assert found, body
        out.append(found.groups())
    return out


def rows(text: str) -> list[tuple]:
    """``(title, line, value, has the degraded tag)`` of every early reading."""
    pattern = (
        r'<div class="row"><div><div class="rt">(.*?)</div><div class="rs">(.*?)</div></div>'
        r'<div class="rv"><span class="rn">(.*?)</span>(<span class="tag">Degraded</span>)?</div></div>'
    )
    return [(t, line, value, bool(tag)) for t, line, value, tag in re.findall(pattern, text)]


def hero(text: str) -> str:
    found = re.search(r'<section class="card stack">\n<h2 class="eyebrow">Latest official print.*?\n</section>', text, re.DOTALL)
    assert found, text[:500]
    return found.group(0)


def early_section(text: str) -> str:
    found = re.search(r'<section class="card stack">\n<h2 class="eyebrow">Early readings</h2>.*?\n</section>', text, re.DOTALL)
    assert found
    return found.group(0)


# -- the tracer: GET / on the stored world ----------------------------------------------------------------------


def test_the_served_page_is_the_shell_of_the_design_filled_from_the_stored_world(db, repo_root):
    ops = make_ops(db, repo_root)
    last = ops.call("history", {}).points[-1]
    prints = ops.call("latest", {}).prints
    deadman = ops.call("status", {}).deadman
    methodology = ops.call("methodology", {})
    text = served(db, repo_root)
    # the header: the title, the formula line and the health line from the dead-man state
    assert text.count("<h1>") == 1 and "<h1>Global Liquidity Index</h1>" in text
    assert "<title>Global Liquidity Index</title>" in text
    assert '<div class="sub">Formula GLI v1.0 &middot; monthly &middot; private service</div>' in text
    assert not deadman.overdue and deadman.last_success_at
    assert (
        f'<div class="health"><span class="dot ok" aria-hidden="true"></span>'
        f"<span>Service healthy &middot; last successful run {deadman.last_success_at[:10]}</span></div>"
    ) in text
    # the hero: the newest official point, its band chip (tone by the band's place in the methodology), its flags
    tone = {0: " p0", 1: " p1", 2: "", 3: " p3", 4: " p4"}[list(methodology.band_names).index(last.band)]
    flags = '<span class="tag">Degraded</span>' if last.degraded else ""
    assert last.degraded is True  # the stored world's newest official month is the degraded preliminary 2026-10
    assert (
        f'<h2 class="eyebrow">Latest official print &middot; {last.ref_period} &middot; {last.kind}</h2>\n'
        f'<div class="val"><span class="big">{last.display}</span><span class="pill{tone}">{last.band}</span>{flags}</div>\n'
        '<p class="mean">Where liquidity growth stands compared with the last ten years. '
        "It is a conditions gauge, not a forecast.</p>"
    ) in hero(text)
    # the early readings: only what is newer than the hero, the nowcast here (the flash is the hero's own month)
    newer = [p for p in prints if p.kind in ("flash", "nowcast") and p.ref_period > last.ref_period]
    assert [p.kind for p in newer] == ["nowcast"] and any(p.kind == "flash" for p in prints)
    assert rows(early_section(text)) == [
        (f"{p.ref_period} {p.kind}", "Estimated from partial data", p.display, p.degraded) for p in newer
    ]
    # the pillar cards of the hero's print, in the order of the print, with their weights
    shown = next(p for p in prints if p.print_id == last.print_id)
    found = cards(text)
    assert [c[1] for c in found] == ["40%", "35%", "25%"]
    assert [c[0] for c in found] == ["Central bank liquidity", "Broad money", "Synthetic dollar index (inverted)"]
    assert len(found) == len(shown.pillars) == 3
    # the footer: the design's two lines, the second one the standing line
    assert (
        '<footer class="foot">\n<p>Every value is reproducible from the versioned formula and the stored data vintages '
        "it used. Prints are monthly; flash and nowcast readings are degraded and may change.</p>\n"
        f'<p class="standing">{disclaimer.STANDING_LINE}</p>\n</footer>'
    ) in text
    # the chart section is still there, inside the History card, with its hover line directly after it
    assert text.index("<h2>History</h2>") < text.index('id="spans"') < text.index('<p id="hover"') < text.index("<h2>Months</h2>")
    assert text.count("</svg>") == 2 and text.count("<style") == 1 and text.count("<script") == 1


def point(**kw):
    base = {
        "ref_period": "2026-10", "score": 27.6, "origin": "live", "kind": "preliminary", "print_id": 7,
        "display": "27.6", "band": "Tightening", "backtest": False, "degraded": False,
    }  # fmt: skip
    return NS(**{**base, **kw})


def history(*points):
    return NS(points=list(points), count=len(points))


def pillar(pid="x1", z=0.8, weight=0.4):
    return NS(id=pid, name=pid, z=z, weight=weight)


def early(kind, ref_period="2026-11", display="24.9", degraded=True, print_id=100, pillars=()):
    return NS(kind=kind, ref_period=ref_period, display=display, degraded=degraded, print_id=print_id, pillars=list(pillars))


def latest(*prints):
    return NS(prints=list(prints))


def page(**kw) -> str:
    args = {
        "history": history(point()), "status": None, "edges": EDGES, "names": NAMES, "standing_line": "S",
        "nonce": "n", "latest": None, "clip": 3.0, "window_months": 120,
    }  # fmt: skip
    return chart.page_html(**{**args, **kw})


# -- the hero --------------------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("backtest", "degraded", "tags"),
    [(False, False, []), (True, False, ["Back-test"]), (False, True, ["Degraded"]), (True, True, ["Back-test", "Degraded"])],
)
def test_the_hero_carries_the_back_test_and_degraded_flags_of_its_point(backtest, degraded, tags):
    text = hero(page(history=history(point(backtest=backtest, degraded=degraded))))
    assert re.findall(r'<span class="tag">(.*?)</span>', text) == tags
    assert text.count('<span class="big">27.6</span>') == 1 and text.count('<span class="pill p1">Tightening</span>') == 1


def test_a_point_without_a_degraded_flag_shows_no_degraded_tag():
    bare = point()
    del bare.degraded
    assert "Degraded" not in hero(page(history=history(bare)))


def test_the_hero_shows_the_newest_point_and_names_its_month_and_kind():
    older = point(ref_period="2026-09", kind="final", display="31.0", band="Neutral", print_id=6)
    text = hero(page(history=history(older, point())))
    assert "Latest official print &middot; 2026-10 &middot; preliminary" in text and "31.0" not in text


def test_hostile_strings_in_the_hero_and_the_early_readings_appear_only_in_escaped_form():
    hostile = point(ref_period=HOSTILE, kind=HOSTILE, display=HOSTILE, band=HOSTILE)
    text = page(history=history(hostile))
    assert "<img" not in text and HOSTILE not in text
    assert (
        f'<h2 class="eyebrow">Latest official print &middot; {ESCAPED} &middot; {ESCAPED}</h2>\n'
        f'<div class="val"><span class="big">{ESCAPED}</span><span class="pill">{ESCAPED}</span></div>'
    ) in hero(text)
    newer = page(latest=latest(early("flash", ref_period="2026-11", display=HOSTILE), early("nowcast", ref_period="2026-12", display=HOSTILE)))
    assert "<img" not in newer and HOSTILE not in newer
    assert [r[2] for r in rows(early_section(newer))] == [ESCAPED, ESCAPED]


def test_the_band_chip_tone_follows_the_place_of_the_band_in_the_methodology():
    assert [chart._tone(name, NAMES) for name in NAMES] == [" p0", " p1", "", " p3", " p4"]
    assert chart._tone("Neutral", ("Neutral", "B", "C", "D", "E")) == " p0"  # by place, not by name
    assert chart._tone("Nowhere", NAMES) == "" and chart._tone("Crunch", None) == "" and chart._tone(None, NAMES) == ""


def test_the_meaning_line_and_the_pillar_text_take_the_years_from_the_methodology_window():
    assert chart._span_words(120) == ("the last ten years", "ten year")
    assert chart._span_words(60) == ("the last five years", "five year")
    assert chart._span_words(24) == ("the last two years", "two year")
    assert chart._span_words(132) == ("the last 11 years", "11 year")
    assert chart._span_words(90) == ("the last 90 months", "90 month")
    assert chart._span_words(None) == ("its own history", "") and chart._span_words(0) == ("its own history", "")
    text = page(history=history(point()), latest=latest(early("preliminary", "2026-10", print_id=7, pillars=[pillar()])),
                window_months=60)  # fmt: skip
    assert "compared with the last five years." in text and "above its five year middle" in text
    unknown = page(history=history(point()), latest=latest(early("preliminary", "2026-10", print_id=7, pillars=[pillar()])),
                   window_months=None)  # fmt: skip
    assert "compared with its own history." in unknown and "above its middle" in unknown


def test_with_no_history_the_hero_says_so_and_with_no_point_it_says_the_empty_text():
    none = page(history=None, edges=None, names=None)
    assert '<section class="card"><p class="muted">Latest value not available.</p></section>' in none
    assert "Latest official print" not in none
    empty = page(history=history())
    assert f'<section class="card"><p class="muted">{svg.EMPTY_TEXT}</p></section>' in empty
    assert "Latest official print" not in empty


# -- the early readings ------------------------------------------------------------------------------------------


def test_the_early_readings_are_the_flash_then_the_nowcast_that_are_newer_than_the_hero():
    both = latest(
        early("nowcast", "2026-12", "25.0", degraded=True, print_id=3),
        early("flash", "2026-11", "26.0", degraded=False, print_id=2),
        early("preliminary", "2026-10", "27.6", print_id=7),
    )
    assert rows(early_section(page(latest=both))) == [
        ("2026-11 flash", "Some inputs not yet published", "26.0", False),
        ("2026-12 nowcast", "Estimated from partial data", "25.0", True),
    ]


def test_a_flash_or_nowcast_of_the_hero_month_or_an_older_one_is_not_shown():
    same = latest(early("flash", "2026-10", "26.0"), early("nowcast", "2026-09", "25.0"))
    text = early_section(page(latest=same))
    assert rows(text) == [] and "No early reading is open." in text and text.count("<p ") == 1
    only = latest(early("nowcast", "2026-11", "24.9", degraded=False), early("flash", "2026-10", "26.0"))
    assert rows(early_section(page(latest=only))) == [("2026-11 nowcast", "Estimated from partial data", "24.9", False)]


def test_with_no_official_point_every_early_reading_is_shown():
    both = latest(early("flash", "2026-11"), early("nowcast", "2026-12"))
    assert [r[0] for r in rows(early_section(page(history=history(), latest=both)))] == ["2026-11 flash", "2026-12 nowcast"]


def test_with_no_latest_view_the_early_readings_say_they_are_not_available():
    text = early_section(page(latest=None))
    assert "Early readings not available." in text and rows(text) == []
    assert "No early reading is open." not in text


# -- the pillar cards --------------------------------------------------------------------------------------------


def cards_of(*pillars, clip=3.0, window_months=120):
    shown = early("preliminary", "2026-10", "27.6", print_id=7, pillars=pillars)
    return cards(page(latest=latest(shown), clip=clip, window_months=window_months))


@pytest.mark.parametrize(
    ("z", "clip", "classes"),
    [
        (0.6, 3.0, "pos w5"), (-1.2, 3.0, "neg w10"), (3.0, 3.0, "pos w25"), (7.5, 3.0, "pos w25"), (-9.0, 3.0, "neg w25"),
        (0.05, 3.0, None), (0.0, 3.0, None), (-0.05, 3.0, None), (0.72, 6.0, "pos w3"), (-0.6, 1.0, "neg w15"),
        (0.6, None, None), (0.6, 0.0, None), (0.6, -3.0, None), (0.6, math.nan, None), (0.6, math.inf, None),
        (None, 3.0, None), (math.nan, 3.0, None), (math.inf, 3.0, None),
    ],
)  # fmt: skip
def test_a_pillar_bar_has_the_width_class_of_its_score_over_the_clip(z, clip, classes):
    ((_label, _weight, fill, _line),) = cards_of(pillar(z=z), clip=clip)
    assert fill == classes


@pytest.mark.parametrize(
    ("pid", "z", "line"),
    [
        ("x1", 0.8, "Pillar score +0.8, above its ten year middle"),
        ("x2", -0.9, "Pillar score &minus;0.9, below its ten year middle"),
        ("x1", 0.4, "Pillar score +0.4, above its ten year middle"),
        ("x1", -0.4, "Pillar score &minus;0.4, below its ten year middle"),
        ("x1", 0.3, "Pillar score +0.3, close to its ten year middle"),
        ("x1", -0.3, "Pillar score &minus;0.3, close to its ten year middle"),
        ("x1", 0.34, "Pillar score +0.3, close to its ten year middle"),
        ("x1", 0.36, "Pillar score +0.4, above its ten year middle"),
        ("x1", -0.04, "Pillar score 0.0, close to its ten year middle"),
        ("x1", 0.0, "Pillar score 0.0, close to its ten year middle"),
        ("x3", 0.8, "Pillar score +0.8, a weaker dollar than usual"),
        ("x3", -0.6, "Pillar score &minus;0.6, a stronger dollar than usual"),
        ("x3", 0.2, "Pillar score +0.2, close to its ten year middle"),
        ("x1", None, "Pillar score not available"),
        ("x1", math.nan, "Pillar score not available"),
    ],
)  # fmt: skip
def test_a_pillar_line_gives_the_signed_score_and_one_plain_phrase(pid, z, line):
    ((_label, _weight, _fill, found),) = cards_of(pillar(pid, z=z))
    assert found == line


def test_a_pillar_card_gives_its_label_and_its_weight_as_a_whole_percentage():
    found = cards_of(pillar("x1", weight=0.4), pillar("x2", weight=0.35), pillar("x3", weight=0.25), pillar("x9", weight=None))
    assert [(c[0], c[1]) for c in found] == [
        ("Central bank liquidity", "40%"), ("Broad money", "35%"), ("Synthetic dollar index (inverted)", "25%"), ("x9", None),
    ]  # fmt: skip
    assert cards_of(pillar(weight=math.nan))[0][1] is None and cards_of(pillar(weight=0.3333))[0][1] == "33%"


def test_a_pillar_of_an_unknown_id_is_named_by_its_escaped_id_and_gets_the_plain_phrases():
    ((label, _w, _f, line),) = cards_of(pillar(HOSTILE, z=0.8))
    assert label == ESCAPED and line == "Pillar score +0.8, above its ten year middle"
    assert "<img" not in page(latest=latest(early("preliminary", "2026-10", print_id=7, pillars=[pillar(HOSTILE)])))


def test_the_pillar_cards_are_those_of_the_print_the_hero_shows_found_by_its_print_id():
    other = early("final", "2026-09", print_id=6, pillars=[pillar("x1", z=-2.0)])
    shown = early("preliminary", "2026-10", print_id=7, pillars=[pillar("x2", z=1.8)])
    found = cards(page(latest=latest(other, shown)))
    assert [c[0] for c in found] == ["Broad money"] and found[0][2] == "pos w15"


@pytest.mark.parametrize("given", ["none", "unmatched", "no_pillars"])
def test_when_the_pillars_of_the_hero_print_are_not_known_one_note_says_so(given):
    views = {
        "none": None,
        "unmatched": latest(early("preliminary", "2026-10", print_id=99, pillars=[pillar()])),
        "no_pillars": latest(early("preliminary", "2026-10", print_id=7, pillars=[])),
    }
    text = page(latest=views[given])
    assert cards(text) == [] and '<section class="card"><p class="muted">Pillars not available.</p></section>' in text
    assert "<article" not in text


def test_with_no_history_there_are_no_pillar_cards_but_the_page_still_ends_with_the_footer():
    text = page(history=None, edges=None, names=None, latest=latest(early("preliminary", "2026-10", print_id=7, pillars=[pillar()])))
    assert "Pillars not available." in text and "<article" not in text
    assert text.endswith("</html>\n") and '<p class="standing">S</p>' in text


# -- the header ---------------------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("deadman", "dot", "words"),
    [
        (NS(last_success_at="2026-12-08T14:00:00Z", overdue=False), "dot ok", "Service healthy &middot; last successful run 2026-12-08"),
        (NS(last_success_at="2026-12-01T14:00:00Z", overdue=True), "dot late", "Service overdue &middot; last successful run 2026-12-01"),
        (NS(last_success_at=None, overdue=False), "dot", "No successful run yet"),
        (NS(last_success_at=None, overdue=True), "dot late", "No successful run yet"),
        (None, "dot", "Service state not available"),
    ],
)  # fmt: skip
def test_the_health_line_follows_the_dead_man_state(deadman, dot, words):
    status = None if deadman is None else NS(deadman=deadman)
    assert f'<div class="health"><span class="{dot}" aria-hidden="true"></span><span>{words}</span></div>' in chart._header(status)
    assert chart._header(None).count("not available") == 1


def test_a_hostile_last_success_date_is_escaped_and_cut_to_ten_characters():
    header = chart._header(NS(deadman=NS(last_success_at=HOSTILE + "0123456789", overdue=False)))
    assert "<img" not in header and HOSTILE[:10] not in header


def test_the_header_prints_no_clock_so_the_status_stamp_stays_the_only_one_on_the_page():
    status = NS(now="NOWSTAMP", deadman=NS(last_success_at="2026-12-08T14:00:00Z", overdue=False), series=[], last_run=None)
    assert "NOWSTAMP" not in chart._header(status)
    assert chart._freshness_section(status).count("NOWSTAMP") == 1


# -- the rules the page keeps --------------------------------------------------------------------------------------


def test_the_shell_wording_is_a_conditions_gauge_and_never_a_forecast():
    text = re.sub(r"<(script|style|svg)\b.*?</\1>", "", page(latest=latest(early("flash", "2026-11")), standing_line=disclaimer.STANDING_LINE), flags=re.DOTALL)
    visible = re.sub(r"<[^>]*>", " ", text).lower()
    allowed = visible.replace("not a forecast", "").replace("forecast returns", "")
    assert "forecast" not in allowed
    for word in ("predict", "will rise", "will fall", "expected to", "outlook", "recommend"):
        assert word not in visible
    assert "not a forecast" in visible and "conditions gauge" in visible


def test_the_shell_names_the_dollar_pillar_the_synthetic_dollar_index_and_never_by_a_trade_name():
    texts = [page(latest=latest(early("preliminary", "2026-10", print_id=7, pillars=[pillar("x3")])))]
    texts += [value for value in vars(chart).values() if isinstance(value, str)]
    texts += [part for value in vars(chart).values() if isinstance(value, (tuple, dict)) for part in map(str, value)]
    assert "Synthetic dollar index (inverted)" in texts[0]
    for text in texts:
        for word in FORBIDDEN:
            assert word.lower() not in text.lower()


def style_text(text: str) -> str:
    return re.search(r'<style nonce="[^"]*">\n(.*?)</style>', text, re.DOTALL).group(1)


def test_every_class_the_page_uses_outside_the_charts_has_a_rule_in_its_one_style(db, repo_root):
    long_page = page(history=history(*[point(ref_period=f"{2014 + i // 12}-{i % 12 + 1:02d}", print_id=i + 1) for i in range(40)]))
    for text in (served(db, repo_root), page(), long_page):
        body = re.sub(r"<(script|svg)\b.*?</\1>", "", text.split("<body>")[1], flags=re.DOTALL)
        used = {name for value in re.findall(r'class="([^"]*)"', body) for name in value.split()}
        style = style_text(text)
        missing = {n for n in used - HOOKS if not re.search(rf"\.{re.escape(n)}(?![\w-])", style)}
        assert not missing, missing


def test_the_bar_width_classes_are_the_steps_of_one_half_of_the_bar():
    assert chart.BAR_STEPS == 25
    style = chart.STYLE
    for step in range(1, chart.BAR_STEPS + 1):
        assert f".w{step}{{width:{2 * step}%}}\n" in style
    assert f".w{chart.BAR_STEPS + 1}{{" not in style and ".w0{" not in style
    assert re.search(r"\.pos\{left:50%;", style) and re.search(r"\.neg\{right:50%;", style)
    assert re.search(r"\.bar\{[^}]*position:relative", style) and re.search(r"\.fill\{position:absolute;", style)


def css(*selectors: str) -> dict[str, str]:
    """The declarations of the page style for the given selectors, merged in the order given (a later one wins)."""
    merged: dict[str, str] = {}
    for wanted in selectors:
        for block in re.finditer(r"^([^{}\n]+)\{([^{}]*)\}$", chart.STYLE, re.MULTILINE):
            if wanted in [s.strip() for s in block.group(1).split(",")]:
                merged.update(dict(item.split(":", 1) for item in block.group(2).split(";") if item))
    assert merged, wanted
    return merged


def luminance(colour: str) -> float:
    if len(colour) == 4:  # #abc is #aabbcc
        colour = "#" + "".join(c * 2 for c in colour[1:])
    channels = [int(colour[i : i + 2], 16) / 255 for i in (1, 3, 5)]
    lin = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


def ratio(a: str, b: str) -> float:
    high, low = sorted((luminance(a), luminance(b)), reverse=True)
    return (high + 0.05) / (low + 0.05)


def test_the_text_colours_of_the_shell_reach_the_contrast_of_four_and_a_half_to_one():
    page_bg, card_bg = css("body")["background"], css(".card")["background"]
    pairs = [(css("body")["color"], page_bg), (css("body")["color"], card_bg), (css(".mean")["color"], card_bg)]
    pairs += [(css(".foot .standing")["color"], page_bg)]
    pairs += [(css(name)["color"], bg) for name in (".muted", ".sub", ".health", ".eyebrow", ".rs", ".pw", ".pt", ".foot") for bg in (page_bg, card_bg)]
    pairs += [(css(".logo")["color"], css(".logo")["background"]), (css(".tag")["color"], css(".tag")["background"])]
    pairs += [(css(".pill", tone)["color"], css(".pill", tone)["background"]) for tone in (".p0", ".p1", ".p3", ".p4")]
    pairs += [(css(".pill")["color"], css(".pill")["background"])]
    assert len(pairs) == 27
    for fore, back in pairs:
        assert ratio(fore, back) >= 4.5, (fore, back, ratio(fore, back))


def test_the_bars_the_dots_and_the_focus_ring_reach_the_contrast_of_three_to_one():
    page_bg, card_bg, track = css("body")["background"], css(".card")["background"], css(".bar")["background"]
    pairs = [(css(".pos")["background"], track), (css(".neg")["background"], track)]
    pairs += [(css(".dot", tone)["background"], page_bg) for tone in (".dot", ".dot.ok", ".dot.late")]
    ring = css("button:focus-visible")["outline"].split()[-1]
    pairs += [(ring, page_bg), (ring, card_bg)]
    for fore, back in pairs:
        assert ratio(fore, back) >= 3.0, (fore, back, ratio(fore, back))
    assert "button:focus-visible,input:focus-visible{outline:2px solid " in chart.STYLE


def test_the_shell_fits_a_phone_it_wraps_its_grids_and_fixes_no_width_over_320_pixels():
    style = chart.STYLE
    assert "grid-template-columns:repeat(auto-fit,minmax(min(var(--m),100%),1fr))" in style
    assert css(".card")["min-width"] == "0"
    assert css(".val")["flex-wrap"] == "wrap" and css(".top")["flex-wrap"] == "wrap" and css(".scroll")["overflow-x"] == "auto"
    for name, value in re.findall(r"(?<![\w-])((?:min-)?width):(\d+)px", style):
        assert int(value) <= 320, (name, value)
    assert re.search(r"font-family:system-ui,sans-serif", style)
    for banned in ("@font-face", "url(", "@import", "expression("):
        assert banned not in style
    # K206: the media rule is the touch rule (a coarse pointer or no hover), one in each part of the style that holds
    # controls; no layout depends on a width
    for part in (chart.STYLE, chart.CONTEXT_STYLE, chart.SHIFT_STYLE):
        assert re.findall(r"@media[^{]*", part) == ["@media (pointer:coarse),(hover:none)"]
    assert "@media" not in chart.LAZY_STYLE
    assert css(".wrap")["max-width"] == "1152px"
