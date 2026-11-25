"""Pillars on every print view and the components operation (plan 05-07, D-06, K146, K150).

Everything is offline (RQ-1). The store is a private copy of the combined world (backfill finals
2026-07 to 2026-09; live flash 2026-10, nowcast 2026-11 and preliminary 2026-10). The expected values
are read straight from the stored ``result_json`` and ``print_series`` rows, so a test fails if a view
drifts from what was stored. One handler serves REST and MCP, so their JSON is equal; the store file
digest never changes.
"""

from __future__ import annotations

import datetime as dt
import json
import sqlite3
from pathlib import Path

import pytest
from svc_stores import METHODOLOGY, context, file_digest
from svc_support import FakeClock
from svc_surfaces import canonical, mcp_http_call, rest_call, rest_client, same_json
from svc_worlds import combined_world, empty_store, world_copy

from gli import disclaimer, readops
from gli.api import build_app
from gli.config import load_settings
from gli.errors import MESSAGES
from gli.operations import Ops
from gli.readops import PILLAR_NAMES
from gli.store import open_reader

AT = dt.datetime(2026, 12, 9, 12, 0, 0, tzinfo=dt.UTC)
HOSTS = ("127.0.0.1:*",)
PATH = "/v1/components"
TOOL = "gli_components"
BASE_WEIGHTS = [0.40, 0.35, 0.25]
OFFICIAL_SERIES = 16
EARLY_SERIES = 22


@pytest.fixture(scope="module")
def world(tmp_path_factory, repo_root):
    return combined_world(tmp_path_factory, repo_root)


@pytest.fixture
def db(world, tmp_path):
    """A private copy of the world: a test never writes the shared original."""
    return world_copy(world, tmp_path / "gli.db")


def make_ops(db: Path, repo_root: Path) -> Ops:
    settings = load_settings({}, db=db, methodology=Path(repo_root) / METHODOLOGY)
    return Ops(settings, context(FakeClock(AT)))


def make_app(db: Path, repo_root: Path):
    """A new app each time: an MCP session manager may be entered once per server instance."""
    return build_app(make_ops(db, repo_root), allowed_hosts=HOSTS)


def rest_get(db, repo_root, path, params=None):
    with rest_client(make_app(db, repo_root)) as client:
        return rest_call(client, "GET", path, params=params)


def mcp_call(db, repo_root, tool, arguments=None, *, mode="auto"):
    return mcp_http_call(make_app(db, repo_root), tool, arguments or {}, mode=mode)


def components_everywhere(db, repo_root, arguments):
    """The components JSON from the operations layer, REST and MCP (both protocol eras); all must be equal."""
    expected = make_ops(db, repo_root).call("components", arguments).model_dump(mode="json")
    status, rest_doc, _headers = rest_get(db, repo_root, PATH, arguments or None)
    assert status == 200, rest_doc
    bodies = {"ops": expected, "rest": rest_doc}
    for mode in ("auto", "legacy"):
        outcome = mcp_call(db, repo_root, TOOL, arguments, mode=mode)
        assert outcome.is_error is False, outcome.text
        bodies[f"mcp-{mode}"] = outcome.structured
    assert same_json(*bodies.values()), sorted(bodies)
    return rest_doc


def error_body(code, fields=()):
    return {"code": code, "message": MESSAGES[code], "fields": list(fields), "disclaimer": disclaimer.STANDING_LINE}


def stored(db: Path, print_id: int) -> dict:
    """The stored result of one print, read straight from the file."""
    conn = open_reader(db)
    try:
        row = conn.execute("SELECT result_json FROM print WHERE print_id = ?", (print_id,)).fetchone()
        series = conn.execute(
            "SELECT series_id, n_rows, first_obs, last_obs, max_known_at, series_digest, source_keys "
            "FROM print_series WHERE print_id = ? ORDER BY series_id",
            (print_id,),
        ).fetchall()
    finally:
        conn.close()
    return {"doc": json.loads(row[0]), "series": series}


def assert_pillars(view: dict, doc: dict) -> None:
    """Three pillars with the stored x, z and sub, the methodology weights and contribution = weight * z."""
    pillars = view["pillars"]
    assert [p["id"] for p in pillars] == ["x1", "x2", "x3"]
    assert [p["name"] for p in pillars] == [PILLAR_NAMES[k] for k in ("x1", "x2", "x3")]
    assert [p["weight"] for p in pillars] == BASE_WEIGHTS
    for index, pillar in enumerate(pillars):
        assert pillar["x"] == pytest.approx(doc["x"][index], abs=1e-12)
        assert pillar["z"] == pytest.approx(doc["z"][index], abs=1e-12)
        assert pillar["sub"] == pytest.approx(doc["sub"][index], abs=1e-12)
        assert pillar["contribution"] == pytest.approx(BASE_WEIGHTS[index] * doc["z"][index], abs=1e-12)


# -- pillars on every print view -------------------------------------------------------------------


def test_every_print_in_latest_has_three_pillars_with_weights_and_contributions(db, repo_root):
    status, doc, _headers = rest_get(db, repo_root, "/v1/latest")
    assert status == 200
    assert [p["kind"] for p in doc["prints"]] == ["nowcast", "flash", "preliminary", "final"]
    for view in doc["prints"]:
        assert_pillars(view, stored(db, view["print_id"])["doc"])
    outcome = mcp_call(db, repo_root, "gli_latest")
    assert outcome.is_error is False, outcome.text
    assert same_json(outcome.structured, doc)


def test_the_readops_view_shows_the_same_pillars_as_the_operation(db):
    conn = open_reader(db)
    try:
        view = readops.latest(conn, kind="final")
    finally:
        conn.close()
    [final] = view.prints
    assert_pillars(final.model_dump(mode="json"), stored(db, final.print_id)["doc"])


def test_the_contributions_are_weight_times_z_and_the_composite_is_their_sum(db, repo_root):
    status, doc, _headers = rest_get(db, repo_root, "/v1/latest", {"kind": "preliminary"})
    assert status == 200
    [view] = doc["prints"]
    for pillar in view["pillars"]:
        assert pillar["contribution"] == pytest.approx(pillar["weight"] * pillar["z"], abs=1e-12)
    assert sum(p["weight"] for p in view["pillars"]) == pytest.approx(1.0, abs=1e-12)


def test_a_view_without_stored_pillar_values_gives_none_and_never_an_exception(db):
    conn = sqlite3.connect(db)
    conn.row_factory = sqlite3.Row
    try:
        row = dict(conn.execute("SELECT * FROM print WHERE kind = 'final' ORDER BY print_id LIMIT 1").fetchone())
    finally:
        conn.close()
    reader = open_reader(db)
    try:
        for broken in ("{}", "not json", json.dumps({"x": [1.0], "z": "bad", "sub": [None, True, "s"]})):
            view = readops._view(reader, {**row, "result_json": broken})
            assert [p.id for p in view.pillars] == ["x1", "x2", "x3"]
            assert [p.weight for p in view.pillars] == BASE_WEIGHTS
            assert all(p.contribution is None for p in view.pillars)
            assert all(p.sub is None for p in view.pillars)
        partial = readops._view(reader, {**row, "result_json": json.dumps({"x": [1.0], "z": [2.0]})})
    finally:
        reader.close()
    assert partial.pillars[0].x == 1.0 and partial.pillars[0].contribution == pytest.approx(0.8)
    assert partial.pillars[1].x is None and partial.pillars[1].contribution is None


def test_a_methodology_that_cannot_be_read_gives_pillars_without_weights(db):
    conn = sqlite3.connect(db)
    conn.row_factory = sqlite3.Row
    try:
        row = dict(conn.execute("SELECT * FROM print WHERE kind = 'final' ORDER BY print_id LIMIT 1").fetchone())
    finally:
        conn.close()
    reader = open_reader(db)
    try:
        view = readops._view(reader, {**row, "methodology_hash": "0" * 64})
    finally:
        reader.close()
    assert [p.id for p in view.pillars] == ["x1", "x2", "x3"]
    assert all(p.weight is None and p.contribution is None for p in view.pillars)
    assert all(p.z is not None for p in view.pillars)


# -- components ------------------------------------------------------------------------------------


def test_components_with_no_arguments_is_the_newest_official_print_on_every_surface(db, repo_root):
    before = file_digest(db)
    doc = components_everywhere(db, repo_root, {})
    view = doc["print"]
    assert (view["kind"], view["ref_period"], view["origin"]) == ("preliminary", "2026-10", "live")
    memo = stored(db, view["print_id"])
    assert_pillars(view, memo["doc"])
    assert len(doc["series"]) == OFFICIAL_SERIES
    assert doc["weights_base"] == BASE_WEIGHTS
    assert doc["yardstick_month"] is None
    assert doc["disclaimer"] == disclaimer.STANDING_LINE
    assert file_digest(db) == before


def test_components_series_rows_are_the_stored_digest_rows(db, repo_root):
    doc = components_everywhere(db, repo_root, {})
    memo = stored(db, doc["print"]["print_id"])
    assert [s["series_id"] for s in doc["series"]] == [row[0] for row in memo["series"]]
    for shown, row in zip(doc["series"], memo["series"], strict=True):
        assert (shown["n_rows"], shown["first_obs"], shown["last_obs"]) == (row[1], row[2], row[3])
        assert (shown["max_known_at"], shown["series_digest"]) == (row[4], row[5])
        assert shown["source_keys"] == json.loads(row[6])


def test_components_ages_and_carry_detail_equal_the_stored_result(db, repo_root):
    for arguments in ({}, {"period": "2026-10", "kind": "flash"}, {"kind": "nowcast"}):
        doc = components_everywhere(db, repo_root, arguments)
        stored_doc = stored(db, doc["print"]["print_id"])["doc"]
        assert doc["ages"] == stored_doc["ages"]
        assert doc["carry_detail"] == stored_doc["carry_detail"]
        assert doc["fresh_units"] == stored_doc["fresh_units"]
        assert doc["yardstick_month"] == stored_doc["yardstick_month"]
        assert doc["ages"], arguments


def test_components_of_an_explicit_period_prefers_the_final(db, repo_root):
    doc = components_everywhere(db, repo_root, {"period": "2026-09"})
    view = doc["print"]
    assert (view["kind"], view["ref_period"], view["origin"]) == ("final", "2026-09", "backfill")
    assert view["backtest_note"]
    assert len(doc["series"]) == OFFICIAL_SERIES
    # for 2026-10 with no kind the preliminary wins over the flash
    assert components_everywhere(db, repo_root, {"period": "2026-10"})["print"]["kind"] == "preliminary"


def test_components_of_a_flash_and_a_nowcast_show_the_early_series_set(db, repo_root):
    flash = components_everywhere(db, repo_root, {"period": "2026-10", "kind": "flash"})
    assert (flash["print"]["kind"], flash["print"]["ref_period"]) == ("flash", "2026-10")
    assert len(flash["series"]) == EARLY_SERIES
    assert flash["yardstick_month"]
    nowcast = components_everywhere(db, repo_root, {"kind": "nowcast"})
    assert (nowcast["print"]["kind"], nowcast["print"]["ref_period"]) == ("nowcast", "2026-11")
    assert len(nowcast["series"]) == EARLY_SERIES


def test_components_with_a_kind_only_takes_the_newest_month_of_that_kind(db, repo_root):
    doc = components_everywhere(db, repo_root, {"kind": "final"})
    assert (doc["print"]["kind"], doc["print"]["ref_period"]) == ("final", "2026-09")


def test_components_for_a_period_with_no_print_is_no_print_yet_on_rest_and_mcp(db, repo_root):
    status, rest_doc, _headers = rest_get(db, repo_root, PATH, {"period": "2030-01"})
    assert status == 404
    assert rest_doc == error_body("no_print_yet")
    for mode in ("auto", "legacy"):
        outcome = mcp_call(db, repo_root, TOOL, {"period": "2030-01"}, mode=mode)
        assert outcome.is_error is True
        assert same_json(outcome.structured, rest_doc)
        assert json.loads(outcome.text) == rest_doc
    status, doc, _headers = rest_get(db, repo_root, PATH, {"period": "2026-09", "kind": "flash"})
    assert status == 404 and doc == error_body("no_print_yet")


def test_a_bad_period_is_a_bad_request_naming_the_field_without_echoing_the_value(db, repo_root):
    status, rest_doc, _headers = rest_get(db, repo_root, PATH, {"period": "2026-13"})
    assert status == 400
    assert rest_doc == error_body("bad_request", ["period"])
    assert "2026-13" not in canonical(rest_doc)
    for mode in ("auto", "legacy"):
        outcome = mcp_call(db, repo_root, TOOL, {"period": "2026-13"}, mode=mode)
        assert outcome.is_error is True
        assert same_json(outcome.structured, rest_doc)
        assert "2026-13" not in outcome.text


def test_a_bad_kind_and_an_unknown_parameter_are_refused_by_name(db, repo_root):
    status, doc, _headers = rest_get(db, repo_root, PATH, {"kind": "bogus"})
    assert status == 400 and doc == error_body("bad_request", ["kind"])
    status, doc, _headers = rest_get(db, repo_root, PATH, {"unknown": "1"})
    assert status == 400 and doc == error_body("bad_request", ["unknown"])
    assert "bogus" not in canonical(doc)


def test_components_on_an_empty_store_is_no_print_yet(tmp_path, repo_root):
    empty = empty_store(tmp_path / "empty.db", repo_root)
    status, doc, _headers = rest_get(empty, repo_root, PATH)
    assert status == 404
    assert doc == error_body("no_print_yet")
