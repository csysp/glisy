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
from pathlib import Path

import pytest
from svc_stores import METHODOLOGY, context, file_digest
from svc_support import FakeClock
from svc_surfaces import mcp_http_call, rest_call, rest_client, same_json
from svc_worlds import combined_world, empty_store, world_copy

from gli import disclaimer
from gli.api import build_app
from gli.config import load_settings
from gli.errors import MESSAGES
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
