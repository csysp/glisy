"""A live official print is stored with its chart, and verify re-renders it (plan 05-08, RA-3, D-06, K155).

The combined world (backfill finals 2026-07 to 2026-09, then live flash and nowcast, then the live
preliminary 2026-10) is built through the runner, so the charts under test are the ones a real run
stores. Every test works on a copy and damages the copy through ``svc_stores.damage``.
"""

from __future__ import annotations

import json
import re
import sqlite3
import tomllib

import pytest
import svc_worlds
from svc_stores import damage, findings, run_cli, summary
from svc_support import FakeClock, FixtureTransport
from svc_worlds import RUN2_AT, combined_world, world_copy

from gli import disclaimer, prints, svg
from gli.store import open_reader, open_writer

FINAL_AT = RUN2_AT


@pytest.fixture(scope="module")
def world(tmp_path_factory, repo_root):
    return combined_world(tmp_path_factory, repo_root)


@pytest.fixture
def work(world, tmp_path):
    return world_copy(world, tmp_path / "gli.db")


@pytest.fixture(scope="module")
def bands(repo_root):
    parsed = tomllib.loads((repo_root / "methodology/gli-v1.0.toml").read_text(encoding="utf-8"))["bands"]
    return {"edges": list(parsed["edges"]), "names": list(parsed["names"])}


def stored_prints(db) -> list[dict]:
    conn = open_reader(db)
    try:
        conn.row_factory = sqlite3.Row
        return [dict(r) for r in conn.execute("SELECT * FROM print ORDER BY print_id")]
    finally:
        conn.close()


def preliminary(db) -> dict:
    (row,) = [r for r in stored_prints(db) if r["origin"] == "live" and r["kind"] == "preliminary"]
    return row


def rerender(db, row, bands) -> str:
    conn = open_reader(db)
    try:
        return svg.chart_for_stored_print(
            conn, row, edges=bands["edges"], names=bands["names"], standing_line=disclaimer.STANDING_LINE
        )
    finally:
        conn.close()


def verify(db, repo_root):
    return run_cli(["verify", "--json"], db, repo_root)


# -- the tracer: a run stores the chart with the print -------------------------------------


def test_the_live_preliminary_carries_its_chart_and_digest(work, bands):
    row = preliminary(work)
    assert row["ref_period"] == "2026-10"
    body = json.loads(row["result_json"])
    assert body["chart_svg"].startswith("<svg ")
    assert body["chart_svg_sha256"] == svg.chart_digest(body["chart_svg"])


def test_the_stored_chart_equals_a_fresh_rerender_byte_for_byte(work, bands):
    row = preliminary(work)
    assert rerender(work, row, bands) == json.loads(row["result_json"])["chart_svg"]


def test_the_chart_covers_the_official_history_with_backfill_dashed_and_live_solid(work):
    text = json.loads(preliminary(work)["result_json"])["chart_svg"]
    assert text.count('class="backtest"') == 1 and text.count('class="live"') == 1
    assert text.count('class="axis-label"') == 2
    assert ">2026-07<" in text and ">2026-10<" in text
    backtest = re.search(r'<polyline class="backtest" points="([^"]*)"', text).group(1).split()
    live = re.search(r'<polyline class="live" points="([^"]*)"', text).group(1).split()
    assert len(backtest) == 3 and len(live) == 1  # three backfill finals, then the live preliminary
    assert f"<desc>{disclaimer.STANDING_LINE}</desc>" in text.replace("&#x27;", "'")


def test_the_schema_version_is_unchanged(repo_root):
    source = (repo_root / "src/gli/store/schema.py").read_text(encoding="utf-8")
    assert source.count("SCHEMA_VERSION = 1") == 1
