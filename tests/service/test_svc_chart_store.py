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


# -- the kind rule ---------------------------------------------------------------------------


def test_only_live_preliminary_and_final_prints_carry_a_chart(work):
    rows = stored_prints(work)
    assert {(r["origin"], r["kind"]) for r in rows} == {
        ("backfill", "final"),
        ("live", "flash"),
        ("live", "nowcast"),
        ("live", "preliminary"),
    }
    for row in rows:
        has = "chart_svg" in json.loads(row["result_json"])
        has_digest = "chart_svg_sha256" in json.loads(row["result_json"])
        assert has == has_digest == (row["origin"] == "live" and row["kind"] == "preliminary"), row


def test_a_live_final_stored_through_the_runner_path_gets_a_chart_that_rerenders(work, bands, repo_root):
    """The helper builds the extra exactly as ``runner._compute_due`` does, then stores a live final."""
    live_final = _store_live_final(work, repo_root, bands)
    row = next(r for r in stored_prints(work) if r["print_id"] == live_final)
    assert (row["origin"], row["kind"], row["ref_period"]) == ("live", "final", "2026-10")
    body = json.loads(row["result_json"])
    assert body["chart_svg_sha256"] == svg.chart_digest(body["chart_svg"])
    assert rerender(work, row, bands) == body["chart_svg"]
    # the final wins the month: the chart ends on 2026-10 with one point per month
    assert body["chart_svg"].count(">2026-10<") == 1
    code, out, err = verify(work, repo_root)
    assert code == 0, (out, err)
    assert findings(out) == []


def _store_live_final(db, repo_root, bands) -> int:
    pre = preliminary(db)
    conn = open_writer(db)
    try:
        params = prints.load_params(conn, pre["methodology_hash"])
        spec = prints.SnapshotSpec(pre["obs_hwm"], pre["vintage_policy"], pre["asof_date"], pre["known_at_cutoff"])
        result = prints.compute(
            conn, params, pre["methodology_hash"], kind="final", ref_period=pre["ref_period"], spec=spec
        )
        extra = {"planner_reason": "test"}
        assert svg.wants_chart("final", "live")
        extra["chart_svg"] = svg.chart_for_new_print(
            conn,
            kind="final",
            ref_period=pre["ref_period"],
            origin="live",
            revision=0,
            score=result.score,
            edges=params["bands"]["edges"],
            names=params["bands"]["names"],
            standing_line=disclaimer.STANDING_LINE,
        )
        extra["chart_svg_sha256"] = svg.chart_digest(extra["chart_svg"])
        print_id = prints.store(
            conn,
            result,
            origin="live",
            vintage_basis=pre["vintage_basis"],
            revision=0,
            run_id=pre["run_id"],
            code_version=pre["code_version"],
            now=FINAL_AT,
            extra=extra,
        )
        assert print_id is not None
        return print_id
    finally:
        conn.close()


# -- idempotence -----------------------------------------------------------------------------


def test_a_second_identical_no_fetch_run_adds_no_print_and_no_chart(work, repo_root):
    before = [(r["print_id"], r["result_json"]) for r in stored_prints(work)]
    ctx_code, _out, err = svc_worlds._run_verb(
        work, repo_root, FakeClock(RUN2_AT), ["--no-fetch"], transport=FixtureTransport({}), env={}
    )
    assert ctx_code == 0, err
    after = [(r["print_id"], r["result_json"]) for r in stored_prints(work)]
    assert after == before


# -- verify ----------------------------------------------------------------------------------


def test_verify_of_an_untouched_world_is_clean(work, repo_root):
    code, out, err = verify(work, repo_root)
    assert code == 0, (out, err)
    assert findings(out) == []
    assert summary(out)["mismatch_count"] == 0


def _swap_result_json(db, print_id, mutate) -> None:
    row = next(r for r in stored_prints(db) if r["print_id"] == print_id)
    body = json.loads(row["result_json"])
    mutate(body)
    text = json.dumps(body, sort_keys=True, separators=(",", ":"), allow_nan=False)
    damage(db, [("UPDATE print SET result_json = ? WHERE print_id = ?", (text, print_id))])


def test_verify_names_a_tampered_chart(work, repo_root):
    target = preliminary(work)["print_id"]

    def tamper(body):
        text = body["chart_svg"]
        index = text.index("fill=")
        body["chart_svg"] = text[:index] + "FILL=" + text[index + len("fill=") :]

    _swap_result_json(work, target, tamper)
    code, out, _err = verify(work, repo_root)
    assert code == 1
    found = findings(out)
    named = [f for f in found if f.get("field") == "result_json.chart_svg"]
    assert len(named) == 1
    finding = named[0]
    assert (finding["print_id"], finding["kind"], finding["ref_period"]) == (target, "preliminary", "2026-10")
    assert "<svg" not in out and "<svg" not in json.dumps(finding)
    # the digest no longer matches the changed text either, and that is named separately
    assert [f for f in found if f.get("field") == "result_json.chart_svg_sha256"]
    assert {f["print_id"] for f in found} == {target}


def test_verify_names_a_wrong_digest(work, repo_root):
    target = preliminary(work)["print_id"]
    _swap_result_json(work, target, lambda body: body.update(chart_svg_sha256="0" * 64))
    code, out, _err = verify(work, repo_root)
    assert code == 1
    found = findings(out)
    assert [f["field"] for f in found] == ["result_json.chart_svg_sha256"]
    assert found[0]["print_id"] == target
    assert "<svg" not in out
