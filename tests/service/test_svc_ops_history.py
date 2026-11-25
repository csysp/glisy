"""The history operation on REST and MCP, with the point-in-time rule (plan 05-07, D-06, K147, K150).

Everything is offline (RQ-1). The store is a private copy of the combined world: finals 2026-07,
2026-08 and 2026-09 (origin backfill, asof_date 2026-09-27, 2026-10-27 and 2026-11-27), the live flash
2026-10 and nowcast 2026-11 (asof_date 2026-11-24) and the live preliminary 2026-10 (asof_date
2026-12-08). One handler serves both surfaces, so the JSON is equal; the file digest never changes
because every read opens the store read-only.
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

from gli import disclaimer
from gli.api import build_app
from gli.config import load_settings
from gli.errors import MESSAGES, GliError
from gli.models import HISTORY_RULE
from gli.operations import Ops

AT = dt.datetime(2026, 12, 9, 12, 0, 0, tzinfo=dt.UTC)
HOSTS = ("127.0.0.1:*",)
PATH = "/v1/history"
TOOL = "gli_history"
ALL_PERIODS = ["2026-07", "2026-08", "2026-09", "2026-10"]


@pytest.fixture(scope="module")
def world(tmp_path_factory, repo_root):
    return combined_world(tmp_path_factory, repo_root)


@pytest.fixture
def db(world, tmp_path):
    """A private copy of the world: a test never writes the shared original."""
    return world_copy(world, tmp_path / "gli.db")


@pytest.fixture
def empty_db(tmp_path, repo_root):
    return empty_store(tmp_path / "empty.db", repo_root)


def make_ops(db: Path, repo_root: Path) -> Ops:
    settings = load_settings({}, db=db, methodology=Path(repo_root) / METHODOLOGY)
    return Ops(settings, context(FakeClock(AT)))


def make_app(db: Path, repo_root: Path):
    """A new app each time: an MCP session manager may be entered once per server instance."""
    return build_app(make_ops(db, repo_root), allowed_hosts=HOSTS)


def rest_get(db, repo_root, params=None):
    with rest_client(make_app(db, repo_root)) as client:
        return rest_call(client, "GET", PATH, params=params)


def mcp_call(db, repo_root, arguments=None, *, mode="auto"):
    return mcp_http_call(make_app(db, repo_root), TOOL, arguments or {}, mode=mode)


def surfaces(db, repo_root, arguments):
    """The history JSON from the operations layer, REST and MCP (both protocol eras); all must be equal."""
    expected = make_ops(db, repo_root).call("history", arguments).model_dump(mode="json")
    status, rest_doc, _headers = rest_get(db, repo_root, arguments or None)
    assert status == 200, rest_doc
    bodies = {"ops": expected, "rest": rest_doc}
    for mode in ("auto", "legacy"):
        outcome = mcp_call(db, repo_root, arguments, mode=mode)
        assert outcome.is_error is False, outcome.text
        bodies[f"mcp-{mode}"] = outcome.structured
    assert same_json(*bodies.values()), sorted(bodies)
    return rest_doc


def error_body(code, fields=()):
    return {"code": code, "message": MESSAGES[code], "fields": list(fields), "disclaimer": disclaimer.STANDING_LINE}


def periods(doc) -> list[str]:
    return [point["ref_period"] for point in doc["points"]]


# -- the tracer ------------------------------------------------------------------------------------


def test_history_with_no_arguments_is_the_same_json_on_every_surface_and_marks_the_back_test(db, repo_root):
    before = file_digest(db)
    doc = surfaces(db, repo_root, {})
    assert periods(doc) == ALL_PERIODS
    assert [p["backtest"] for p in doc["points"]] == [True, True, True, False]
    assert [p["origin"] for p in doc["points"]] == ["backfill", "backfill", "backfill", "live"]
    assert [p["kind"] for p in doc["points"]] == ["final", "final", "final", "preliminary"]
    assert doc["kind"] == "official"
    assert doc["count"] == 4 and doc["truncated"] is False and doc["message"] is None
    assert doc["from_period"] is None and doc["to_period"] is None and doc["asof"] is None
    assert doc["disclaimer"] == disclaimer.STANDING_LINE
    assert doc["rule"] == HISTORY_RULE
    for point in doc["points"]:
        assert point["display"] and point["band"] and point["inputs_hash"] and point["methodology_hash"]
    assert file_digest(db) == before


def test_asof_keeps_only_the_prints_published_on_or_before_that_date(db, repo_root):
    doc = surfaces(db, repo_root, {"asof": "2026-11-24"})
    assert periods(doc) == ["2026-07", "2026-08"]
    assert doc["asof"] == "2026-11-24"
    assert all(p["asof_date"] <= "2026-11-24" for p in doc["points"])


def test_asof_is_inclusive_on_the_day_of_a_print(db, repo_root):
    assert periods(surfaces(db, repo_root, {"asof": "2026-10-27"})) == ["2026-07", "2026-08"]
    assert periods(surfaces(db, repo_root, {"asof": "2026-10-26"})) == ["2026-07"]
    assert periods(surfaces(db, repo_root, {"asof": "2026-11-27"})) == ["2026-07", "2026-08", "2026-09"]
    assert periods(surfaces(db, repo_root, {"asof": "2026-12-08"})) == ALL_PERIODS


def test_the_rule_text_names_the_preferences_and_the_point_in_time_filter(db, repo_root):
    rule = surfaces(db, repo_root, {})["rule"]
    assert "asof_date is on or before asof" in rule
    assert "final over the preliminary" in rule
    assert "live print over a backfill print" in rule
    assert "highest revision" in rule


def test_a_history_response_is_valid_json_text_on_mcp(db, repo_root):
    outcome = mcp_call(db, repo_root, {"from": "2026-09"})
    assert outcome.is_error is False
    assert json.loads(outcome.text) == outcome.structured


# -- ranges, kinds and the limit -------------------------------------------------------------------


def test_from_and_to_bound_the_months_inclusively(db, repo_root):
    assert periods(surfaces(db, repo_root, {"from": "2026-08", "to": "2026-09"})) == ["2026-08", "2026-09"]
    assert periods(surfaces(db, repo_root, {"from": "2026-09"})) == ["2026-09", "2026-10"]
    assert periods(surfaces(db, repo_root, {"to": "2026-07"})) == ["2026-07"]
    doc = surfaces(db, repo_root, {"from": "2026-08", "to": "2026-09"})
    assert (doc["from_period"], doc["to_period"]) == ("2026-08", "2026-09")


def test_the_from_name_and_the_python_name_are_the_same_request(db, repo_root):
    ops = make_ops(db, repo_root)
    by_alias = ops.call("history", {"from": "2026-09"}).model_dump(mode="json")
    by_name = ops.call("history", {"from_": "2026-09"}).model_dump(mode="json")
    assert same_json(by_alias, by_name)


@pytest.mark.parametrize(
    ("kind", "expected_periods", "expected_kinds"),
    [
        pytest.param("flash", ["2026-10"], ["flash"], id="flash"),
        pytest.param("nowcast", ["2026-11"], ["nowcast"], id="nowcast"),
        pytest.param("final", ["2026-07", "2026-08", "2026-09"], ["final"] * 3, id="final"),
        pytest.param("preliminary", ["2026-10"], ["preliminary"], id="preliminary"),
        pytest.param("official", ALL_PERIODS, ["final", "final", "final", "preliminary"], id="official"),
    ],
)
def test_a_kind_selects_that_kind_of_print(db, repo_root, kind, expected_periods, expected_kinds):
    doc = surfaces(db, repo_root, {"kind": kind})
    assert periods(doc) == expected_periods
    assert [p["kind"] for p in doc["points"]] == expected_kinds
    assert doc["kind"] == kind
    assert doc["count"] == len(expected_periods)


def test_a_limit_keeps_the_newest_months_and_says_it_truncated(db, repo_root):
    doc = surfaces(db, repo_root, {"limit": 2})
    assert periods(doc) == ["2026-09", "2026-10"]
    assert doc["truncated"] is True and doc["count"] == 2
    exact = surfaces(db, repo_root, {"limit": 4})
    assert periods(exact) == ALL_PERIODS and exact["truncated"] is False
    assert surfaces(db, repo_root, {"limit": 1000})["truncated"] is False


def test_asof_and_a_range_and_a_limit_combine(db, repo_root):
    doc = surfaces(db, repo_root, {"from": "2026-08", "asof": "2026-11-27", "limit": 1})
    assert periods(doc) == ["2026-09"]
    assert doc["truncated"] is True


def test_a_month_with_a_revised_final_shows_the_highest_revision_and_the_final_over_the_preliminary(db, repo_root):
    conn = sqlite3.connect(db)
    try:
        row = conn.execute("SELECT * FROM print WHERE kind = 'preliminary' AND ref_period = '2026-10'").fetchone()
        names = [d[0] for d in conn.execute("SELECT * FROM print LIMIT 0").description]
    finally:
        conn.close()
    assert row is not None
    base = dict(zip(names, row, strict=True))
    # a live final of 2026-10 (later, revision 1) and a revised live preliminary (revision 2) for the same month
    extra = [
        {**base, "kind": "preliminary", "revision": 2, "inputs_hash": "r2" * 32, "score": 41.5},
        {**base, "kind": "final", "revision": 1, "inputs_hash": "f1" * 32, "score": 42.5, "asof_date": "2026-12-20"},
    ]
    insert_prints(db, extra)
    doc = surfaces(db, repo_root, {})
    last = doc["points"][-1]
    assert (last["ref_period"], last["kind"], last["revision"], last["score"]) == ("2026-10", "final", 1, 42.5)
    # with asof before the final, the revised preliminary is the newest official print of the month
    early = surfaces(db, repo_root, {"asof": "2026-12-10"})["points"][-1]
    assert (early["kind"], early["revision"], early["score"]) == ("preliminary", 2, 41.5)


def insert_prints(db: Path, rows) -> None:
    """Add print rows to a private copy through a raw connection (the guard triggers are kept)."""
    conn = sqlite3.connect(db)
    try:
        for row in rows:
            row = {k: v for k, v in row.items() if k != "print_id"}
            marks = ", ".join("?" for _ in row)
            conn.execute(f"INSERT INTO print ({', '.join(row)}) VALUES ({marks})", list(row.values()))
        conn.commit()
    finally:
        conn.close()


# -- no print yet, an empty store ------------------------------------------------------------------


def test_a_range_with_no_print_is_no_print_yet_on_rest_and_mcp(db, repo_root):
    for params in ({"from": "2030-01", "to": "2030-06"}, {"from": "2030-01"}, {"to": "2020-01"}):
        status, rest_doc, _headers = rest_get(db, repo_root, params)
        assert status == 404, params
        assert rest_doc == error_body("no_print_yet")
        for mode in ("auto", "legacy"):
            outcome = mcp_call(db, repo_root, params, mode=mode)
            assert outcome.is_error is True
            assert same_json(outcome.structured, rest_doc)
            assert json.loads(outcome.text) == rest_doc


def test_a_kind_with_no_print_in_the_range_is_no_print_yet(db, repo_root):
    status, doc, _headers = rest_get(db, repo_root, {"kind": "flash", "from": "2026-11"})
    assert status == 404 and doc == error_body("no_print_yet")


def test_asof_before_every_print_with_no_range_is_an_empty_list_not_an_error(db, repo_root):
    doc = surfaces(db, repo_root, {"asof": "2026-01-01"})
    assert doc["points"] == [] and doc["count"] == 0
    assert doc["message"] == "no print yet"


def test_an_empty_store_answers_an_empty_list_with_the_message_on_every_surface(empty_db, repo_root):
    doc = surfaces(empty_db, repo_root, {})
    assert doc["points"] == [] and doc["count"] == 0 and doc["truncated"] is False
    assert doc["message"] == "no print yet"
    assert doc["disclaimer"] == disclaimer.STANDING_LINE
    assert doc["rule"] == HISTORY_RULE
    status, error, _headers = rest_get(empty_db, repo_root, {"from": "2026-01"})
    assert status == 404 and error == error_body("no_print_yet")


# -- bad requests never echo the input -------------------------------------------------------------

BAD_REQUESTS = [
    pytest.param({"from": "2026-10", "to": "2026-08"}, ["from", "to"], id="from-after-to"),
    pytest.param({"from": "2026-1"}, ["from"], id="short-period"),
    pytest.param({"to": "2026-13"}, ["to"], id="month-13"),
    pytest.param({"asof": "yesterday"}, ["asof"], id="asof-word"),
    pytest.param({"asof": "2026-02-30"}, ["asof"], id="asof-impossible-day"),
    pytest.param({"limit": "0"}, ["limit"], id="limit-0"),
    pytest.param({"limit": "1001"}, ["limit"], id="limit-1001"),
    pytest.param({"limit": "many"}, ["limit"], id="limit-word"),
    pytest.param({"kind": "bogus"}, ["kind"], id="kind"),
    pytest.param({"unknown": "zzq"}, ["unknown"], id="unknown-parameter"),
]


@pytest.mark.parametrize(("params", "fields"), BAD_REQUESTS)
def test_a_bad_request_names_the_fields_on_rest_and_mcp_and_never_echoes_a_value(db, repo_root, params, fields):
    before = file_digest(db)
    status, rest_doc, _headers = rest_get(db, repo_root, params)
    assert status == 400
    assert rest_doc == error_body("bad_request", fields)
    arguments = {k: int(v) if k == "limit" and v.isdigit() else v for k, v in params.items()}
    for mode in ("auto", "legacy"):
        outcome = mcp_call(db, repo_root, arguments, mode=mode)
        assert outcome.is_error is True
        assert same_json(outcome.structured, rest_doc)
        for text in (canonical(rest_doc), outcome.text):
            for value in params.values():
                assert value not in text
    assert file_digest(db) == before


def test_the_operations_layer_refuses_from_after_to_by_field_name(db, repo_root):
    with pytest.raises(GliError) as caught:
        make_ops(db, repo_root).call("history", {"from": "2026-10", "to": "2026-08"})
    assert caught.value.code == "bad_request" and caught.value.fields == ("from", "to")
