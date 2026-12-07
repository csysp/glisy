"""The stored chart: a deterministic, escaped SVG renderer with golden files (plan 05-03, RA-3, D-06).

Everything drawn here is SYNTHETIC: the three point sets below are typed in this test, rendered by
``gli.svg.render_svg`` and compared byte for byte with the files under ``tests/fixtures_service/svg``.
The goldens are written by the renderer, never by hand: run once with ``GLI_WRITE_SVG_GOLDENS=1`` to
(re)write them, and never in the gate. The band edges and names are read from the methodology file,
and the standing line from ``gli.disclaimer``, exactly as the callers read them. Selecting official
points from a real store uses the shared combined world (backfill finals 2026-07 to 2026-09 and the
live prints a run stores).
"""

from __future__ import annotations

import os
import re
import tomllib
from pathlib import Path

import pytest
from svc_worlds import combined_world, world_copy

from gli import disclaimer, svg
from gli.store import open_reader, open_writer, reader
from gli.svg import ChartPoint

GOLDEN_DIR = "tests/fixtures_service/svg"
WRITE_ENV = "GLI_WRITE_SVG_GOLDENS"
NAMESPACE = "http://www.w3.org/2000/svg"
FORBIDDEN = ("DX" + "Y", "US" + "DX")

BACKFILL = [
    ChartPoint("2026-01", 0.0, "backfill", "final", 1),
    ChartPoint("2026-02", 12.5, "backfill", "final", 2),
    ChartPoint("2026-03", 16.0, "backfill", "final", 3),
    ChartPoint("2026-04", 33.3, "backfill", "final", 4),
    ChartPoint("2026-05", 58.7, "backfill", "final", 5),
    ChartPoint("2026-06", 84.0, "backfill", "final", 6),
]
LIVE = [
    ChartPoint("2026-07", 100.0, "live", "final", 7),
    ChartPoint("2026-08", 71.25, "live", "final", 8),
    ChartPoint("2026-09", 49.9, "live", "preliminary", 9),
]
MIXED = BACKFILL + LIVE
SINGLE = [ChartPoint("2026-09", 47.5, "live", "preliminary", 1)]


@pytest.fixture(scope="module")
def bands(repo_root):
    parsed = tomllib.loads((repo_root / "methodology/gli-v1.0.toml").read_text(encoding="utf-8"))["bands"]
    return {"edges": list(parsed["edges"]), "names": list(parsed["names"])}


def render(points, bands, **overrides):
    arguments = {"edges": bands["edges"], "names": bands["names"], "standing_line": disclaimer.STANDING_LINE}
    arguments.update(overrides)
    return svg.render_svg(points, **arguments)


def check_golden(repo_root: Path, name: str, text: str) -> None:
    path = repo_root / GOLDEN_DIR / name
    data = text.encode("utf-8")
    if os.environ.get(WRITE_ENV) == "1":
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    assert path.read_bytes() == data, f"{name} differs from the renderer output"


# -- golden files ------------------------------------------------------------------------------


def test_the_mixed_render_equals_its_golden_file(repo_root, bands):
    check_golden(repo_root, "official_backfill_and_live.svg", render(MIXED, bands))


def test_the_single_point_render_equals_its_golden_file(repo_root, bands):
    check_golden(repo_root, "single_point.svg", render(SINGLE, bands))


def test_the_empty_render_equals_its_golden_file(repo_root, bands):
    check_golden(repo_root, "empty.svg", render([], bands))


def test_two_calls_give_identical_bytes(bands):
    first, second = render(MIXED, bands), render(list(MIXED), bands)
    assert first == second
    assert first.encode("utf-8") == second.encode("utf-8")
    assert svg.chart_digest(first) == svg.chart_digest(second)
    assert re.fullmatch(r"[0-9a-f]{64}", svg.chart_digest(first))


# -- what is drawn ------------------------------------------------------------------------------


def _rects(text):
    found = re.findall(r'<rect class="band" x="[^"]+" y="([^"]+)" width="[^"]+" height="([^"]+)" fill="([^"]+)"/>', text)
    return [(float(y), float(h), fill) for y, h, fill in found]


def test_band_rectangles_sit_at_the_methodology_edges(bands):
    rects = _rects(render(MIXED, bands))
    assert len(rects) == len(bands["names"]) == 5
    zero_y = rects[0][0] + rects[0][1]  # the bottom of the lowest band is score 0
    hundred_y = rects[-1][0]  # the top of the highest band is score 100
    for rect, edge in zip(rects[1:], bands["edges"], strict=True):
        score = (zero_y - (rect[0] + rect[1])) / (zero_y - hundred_y) * 100
        assert score == pytest.approx(edge, abs=0.01)
    for (top, height, _), (next_top, _next_height, _) in zip(rects[1:], rects[:-1], strict=True):
        assert top + height == pytest.approx(next_top, abs=0.011)  # the bands tile the plot
    assert len({fill for _, _, fill in rects}) == 5


def test_other_edges_move_the_rectangles(bands):
    moved = render(MIXED, bands, edges=[10.0, 20.0, 30.0, 40.0])
    assert _rects(moved) != _rects(render(MIXED, bands))


def test_band_names_are_drawn(bands):
    text = render(MIXED, bands)
    for name in bands["names"]:
        assert f">{name}</text>" in text


def test_backfill_is_dashed_and_labelled_and_live_is_solid(bands):
    text = render(MIXED, bands)
    dashed = re.findall(r'<polyline class="backtest" points="([^"]+)"[^>]*stroke-dasharray="4 3"/>', text)
    solid = re.findall(r'<polyline class="live" points="([^"]+)"([^>]*)/>', text)
    assert len(dashed) == 1 and len(dashed[0].split()) == len(BACKFILL)
    assert len(solid) == 1 and len(solid[0][0].split()) == len(LIVE)
    assert "stroke-dasharray" not in solid[0][1]
    assert svg.LEGEND_TEXT in text
    assert "back-test" in text


def test_only_the_classes_that_have_points_are_drawn(bands):
    only_live = render(SINGLE, bands)
    assert 'class="live"' in only_live and 'class="backtest"' not in only_live
    only_backtest = render(BACKFILL, bands)
    assert 'class="backtest"' in only_backtest and 'class="live"' not in only_backtest


def test_the_standing_line_is_in_the_description_and_as_text(bands):
    text = render(MIXED, bands)
    assert f"<desc>{disclaimer.STANDING_LINE}</desc>" in text
    assert '<text class="standing-line"' in text
    assert f"{disclaimer.STANDING_LINE}</text>" in text


def test_the_end_point_and_the_axis_periods_are_drawn(bands):
    text = render(MIXED, bands)
    assert text.count('<circle class="end"') == 1
    assert ">49.9</text>" in text
    assert ">2026-01</text>" in text and ">2026-09</text>" in text
    single = render(SINGLE, bands)
    assert single.count(">2026-09</text>") == 1 and ">47.5</text>" in single


def test_no_points_says_no_official_print_yet(bands):
    text = render([], bands)
    assert "no official print yet" in text
    assert "<polyline" not in text and "<circle" not in text
    assert len(_rects(text)) == 5


def test_a_score_outside_the_range_is_clamped_to_the_plot(bands):
    text = render([ChartPoint("2026-09", 120.0, "live", "final", 1)], bands)
    assert ">120.0</text>" in text
    top = _rects(text)[-1][0]
    assert f'cy="{top:.2f}"' in text


def test_the_band_count_must_match_the_edges(bands):
    with pytest.raises(ValueError):
        render(MIXED, bands, names=bands["names"][:-1])
    with pytest.raises(ValueError):
        render(MIXED, bands, edges=[10, 20, 30, 40, 50, 60], names=list("abcdefg"))


def test_coordinates_have_two_decimals_and_no_negative_zero(bands):
    text = render(MIXED, bands)
    assert "-0.00" not in text
    body = text.split("\n", 1)[1]  # the first line is the <svg> element with its integer viewBox size
    numbers = re.findall(r'\s(?:x|y|cx|cy|width|height|x1|x2|y1|y2)="(-?[0-9.]+)"', body)
    assert numbers
    for number in numbers:
        assert re.fullmatch(r"-?[0-9]+\.[0-9]{2}", number), number


# -- escaping (T-5-08) -----------------------------------------------------------------------------


HOSTILE = '<script>alert("x")</script> & \'quote\' <svg onload=alert(1)>'


def test_hostile_strings_appear_only_escaped(bands):
    names = [f"{HOSTILE}{index}" for index in range(5)]
    points = [ChartPoint(f"2026-0{index + 1}<b>", 10.0 * (index + 1), "live", "final", index + 1) for index in range(3)]
    text = render(points, bands, names=names, title=HOSTILE, standing_line=HOSTILE)
    assert "<script" not in text.lower()
    assert "onload=alert(1)>" not in text
    assert "<b>" not in text
    assert "&lt;script&gt;" in text and "&amp;" in text and "&quot;x&quot;" in text and "&#x27;quote&#x27;" in text
    # every tag in the output is one of the fixed element names
    tags = set(re.findall(r"</?([A-Za-z]+)", text))
    assert tags <= {"svg", "title", "desc", "rect", "text", "line", "polyline", "circle"}


def test_the_output_has_no_script_style_or_external_reference(bands):
    text = render(MIXED, bands)
    assert "<script" not in text and "<style" not in text and "style=" not in text
    assert "href" not in text and "url(" not in text and "@import" not in text
    assert "http" not in text.replace(NAMESPACE, "")
    lowered = text.lower()
    for word in FORBIDDEN:
        assert word.lower() not in lowered


def test_the_standing_line_text_is_the_disclaimer_constant(bands):
    assert disclaimer.STANDING_LINE in render([], bands)


# -- wants_chart -----------------------------------------------------------------------------------


@pytest.mark.parametrize("kind", ["nowcast", "flash", "preliminary", "final"])
@pytest.mark.parametrize("origin", ["live", "backfill"])
def test_wants_chart_is_true_only_for_live_preliminary_and_final(kind, origin):
    assert svg.wants_chart(kind, origin) is (origin == "live" and kind in ("preliminary", "final"))


# -- which prints are drawn ------------------------------------------------------------------------


def _row(print_id, kind, period, revision, origin, score):
    return {
        "print_id": print_id,
        "kind": kind,
        "ref_period": period,
        "revision": revision,
        "origin": origin,
        "score": score,
    }


def test_select_official_prefers_final_then_live_then_revision_then_print_id():
    month = "2026-05"
    rows = [
        _row(1, "preliminary", month, 1, "live", 10.0),
        _row(2, "final", month, 1, "backfill", 20.0),
    ]
    assert svg.select_official(rows)[0].score == 20.0  # a final beats a live preliminary
    rows.append(_row(3, "final", month, 1, "live", 30.0))
    assert svg.select_official(rows)[0].score == 30.0  # a live print beats a back-test one
    rows.append(_row(4, "final", month, 2, "backfill", 40.0))
    assert svg.select_official(rows)[0].score == 30.0  # origin ranks before revision
    rows.append(_row(5, "final", month, 2, "live", 50.0))
    assert svg.select_official(rows)[0].score == 50.0  # then the higher revision
    rows.append(_row(6, "final", month, 2, "live", 60.0))
    assert svg.select_official(rows)[0].score == 60.0  # then the higher print_id
    assert len(svg.select_official(rows)) == 1


def test_select_official_sorts_by_month_and_ignores_other_kinds():
    rows = [
        _row(3, "final", "2026-03", 1, "backfill", 3.0),
        _row(1, "final", "2026-01", 1, "backfill", 1.0),
        _row(2, "flash", "2026-02", 1, "live", 2.0),
        _row(4, "nowcast", "2026-04", 1, "live", 4.0),
    ]
    points = svg.select_official(rows)
    assert [(p.ref_period, p.score) for p in points] == [("2026-01", 1.0), ("2026-03", 3.0)]
    assert all(isinstance(p, ChartPoint) for p in points)


@pytest.fixture(scope="module")
def world(tmp_path_factory, repo_root):
    return combined_world(tmp_path_factory, repo_root)


def _id_of(world, kind, period):
    conn = open_reader(world)
    try:
        row = conn.execute("SELECT print_id FROM print WHERE kind = ? AND ref_period = ?", (kind, period)).fetchone()
    finally:
        conn.close()
    return row[0]


def test_official_points_of_the_combined_world(world):
    conn = open_reader(world)
    try:
        points = svg.official_points(conn)
    finally:
        conn.close()
    assert [(p.ref_period, p.origin, p.kind) for p in points] == [
        ("2026-07", "backfill", "final"),
        ("2026-08", "backfill", "final"),
        ("2026-09", "backfill", "final"),
        ("2026-10", "live", "preliminary"),
    ]
    assert all(isinstance(p.score, float) for p in points)


def test_official_points_up_to_a_print_id_stop_there(world):
    upto = _id_of(world, "final", "2026-09")
    conn = open_reader(world)
    try:
        points = svg.official_points(conn, upto_print_id=upto)
    finally:
        conn.close()
    assert [p.ref_period for p in points] == ["2026-07", "2026-08", "2026-09"]
    assert max(p.print_id for p in points) <= upto


def test_the_chart_of_a_stored_print_is_a_function_of_the_prints_up_to_it(world, bands):
    first = _id_of(world, "final", "2026-08")
    conn = open_reader(world)
    try:
        row = reader.print_row(conn, first)
        early = svg.chart_for_stored_print(conn, row, **_chart_arguments(bands))
        again = svg.chart_for_stored_print(conn, row, **_chart_arguments(bands))
        newest = svg.chart_for_stored_print(
            conn, reader.print_row(conn, _id_of(world, "preliminary", "2026-10")), **_chart_arguments(bands)
        )
    finally:
        conn.close()
    assert early == again
    assert early != newest
    assert "2026-10" not in early and "2026-10" in newest


def _chart_arguments(bands):
    return {"edges": bands["edges"], "names": bands["names"], "standing_line": disclaimer.STANDING_LINE}


def test_a_new_print_is_charted_the_same_before_and_after_it_is_stored(world, bands, tmp_path):
    copy = world_copy(world, tmp_path / "copy.db")
    source = _id_of(copy, "preliminary", "2026-10")
    conn = open_writer(copy)
    try:
        row = reader.print_row(conn, source)
        before = svg.chart_for_new_print(
            conn,
            kind="preliminary",
            ref_period="2026-10",
            origin="live",
            revision=row["revision"] + 1,
            score=55.5,
            **_chart_arguments(bands),
        )
        conn.execute(
            "INSERT INTO print (kind, ref_period, revision, origin, vintage_basis, asof_date, obs_hwm, "
            "known_at_cutoff, vintage_policy, methodology_hash, inputs_hash, score, band, degraded, "
            "fresh_weight_share, result_json, run_id, code_version, created_at) "
            "SELECT kind, ref_period, revision + 1, origin, vintage_basis, asof_date, obs_hwm, "
            "known_at_cutoff, vintage_policy, methodology_hash, 'planted-' || inputs_hash, 55.5, band, degraded, "
            "fresh_weight_share, result_json, run_id, code_version, created_at FROM print WHERE print_id = ?",
            (source,),
        )
        conn.commit()
        stored_id = conn.execute("SELECT MAX(print_id) FROM print").fetchone()[0]
        stored_row = reader.print_row(conn, stored_id)
        after = svg.chart_for_stored_print(conn, stored_row, **_chart_arguments(bands))
    finally:
        conn.close()
    assert stored_row["score"] == 55.5
    assert before == after
    assert ">55.5</text>" in before


def test_a_new_print_of_an_unofficial_kind_is_refused(world, bands):
    conn = open_reader(world)
    try:
        with pytest.raises(ValueError):
            svg.chart_for_new_print(
                conn,
                kind="flash",
                ref_period="2026-11",
                origin="live",
                revision=1,
                score=50.0,
                **_chart_arguments(bands),
            )
    finally:
        conn.close()
