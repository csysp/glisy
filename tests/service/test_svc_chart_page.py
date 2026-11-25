"""The embedded chart page and the per-print SVG route (plan 05-11, RA-3, D-06, D12).

The store is a copy of the shared combined world (backfill finals 2026-07 to 2026-09, live flash,
nowcast and the live preliminary 2026-10). Everything runs offline through Starlette's ``TestClient``.
"""

from __future__ import annotations

import json
import re
import sqlite3
from pathlib import Path

import pytest
from svc_stores import METHODOLOGY, context
from svc_support import FakeClock
from svc_surfaces import rest_call, rest_client
from svc_worlds import combined_world, world_copy

from gli import disclaimer, prints, svg
from gli.api import build_app
from gli.config import load_settings
from gli.operations import OPERATIONS, Operation, Ops
from gli.store import open_reader

HOSTS = ("127.0.0.1:*",)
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
    assert "<svg" in text and text.count("</svg>") == 1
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
    assert f"<strong>{history.points[-1].display}</strong>" in text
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


def hostile_operations() -> tuple[Operation, ...]:
    """The registry with ``status`` returning hostile series id and connector name."""
    ops_list = []
    for op in OPERATIONS:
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


def test_the_page_loads_nothing_external_and_has_no_inline_handlers(db, repo_root):
    text = get(db, repo_root, "/").text
    assert "http://" not in text.replace(SVG_NAMESPACE, "")
    assert "https://" not in text
    assert "//" not in text.replace(SVG_NAMESPACE, "")  # no scheme-relative URL either
    assert "<script src" not in text and "src=" not in text and "<link" not in text and "@import" not in text
    assert not re.search(r"<[^>]*\son[a-z]+\s*=", text)
    assert not re.search(r"\son[a-z]+\s*=", text)
    assert "style=" not in text
    for word in FORBIDDEN:
        assert word.lower() not in text.lower()


def test_the_svg_asset_has_no_script_and_no_external_reference(db, repo_root):
    pid = print_id_of(db, kind="preliminary", origin="live")
    text = get(db, repo_root, f"/v1/prints/{pid}/chart.svg").text
    assert "<script" not in text and "http://" not in text.replace(SVG_NAMESPACE, "") and "https://" not in text
    assert not re.search(r"\son[a-z]+\s*=", text)
