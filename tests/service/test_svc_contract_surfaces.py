"""Contract of the operations across the CLI, REST and MCP (plan 05-02, D-06, RA-1).

One operation gives the same JSON on every surface, each body carrying the standing line (D12). The
store is a copy of the shared world; its file digest must not change, because every read handler opens
the store read-only (T-5-07). Everything runs offline (RQ-1): the CLI through ``gli.cli.main``, REST
through Starlette's ``TestClient`` and MCP through ``httpx2.ASGITransport`` in both protocol eras.
Errors use one ``ErrorBody`` with fixed messages: they name fields and never echo an input value, an
exception text or a path (T-5-04), and the privileged run operation has no HTTP route yet (T-5-05).
"""

from __future__ import annotations

import dataclasses
import datetime as dt
import json
import logging
from pathlib import Path

import pytest
from svc_stores import METHODOLOGY, context, file_digest
from svc_support import FakeClock
from svc_surfaces import canonical, cli_json, mcp_http_call, mcp_http_tools, rest_call, rest_client, same_json
from svc_worlds import combined_world, empty_store, world_copy

from gli import disclaimer
from gli.api import build_app
from gli.config import load_settings
from gli.errors import CODES, EXIT_CODE, HTTP_STATUS, MESSAGES, GliError
from gli.lock import single_run_lock
from gli.operations import OPERATIONS, Ops, by_name, tool_name
from gli.runner import RunReport

AT = dt.datetime(2026, 12, 9, 12, 0, 0, tzinfo=dt.UTC)
HOSTS = ("127.0.0.1:*",)


@pytest.fixture(scope="module")
def world(tmp_path_factory, repo_root):
    return combined_world(tmp_path_factory, repo_root)


@pytest.fixture
def db(world, tmp_path):
    """A private copy of the world: a test never writes the shared original."""
    return world_copy(world, tmp_path / "gli.db")


def make_ops(db: Path, repo_root: Path, **kwargs) -> Ops:
    settings = load_settings({}, db=db, methodology=Path(repo_root) / METHODOLOGY)
    return Ops(settings, context(FakeClock(AT)), **kwargs)


def make_app(db: Path, repo_root: Path, **kwargs):
    """A new app each time: an MCP session manager may be entered once per server instance."""
    return build_app(make_ops(db, repo_root, **kwargs), allowed_hosts=HOSTS)


def rest_get(db, repo_root, path, params=None, **kwargs):
    with rest_client(make_app(db, repo_root, **kwargs)) as client:
        return rest_call(client, "GET", path, params=params)


def mcp_call(db, repo_root, tool, arguments=None, *, mode="auto", **kwargs):
    return mcp_http_call(make_app(db, repo_root, **kwargs), tool, arguments or {}, mode=mode)


def sidecar_hash(repo_root) -> str:
    return (Path(repo_root) / (METHODOLOGY + ".sha256")).read_text(encoding="utf-8").split()[0]


def error_body(code, fields=()):
    return {"code": code, "message": MESSAGES[code], "fields": list(fields), "disclaimer": disclaimer.STANDING_LINE}


# -- the tracer: latest on all three surfaces ------------------------------------------------------

LATEST_CASES = [
    pytest.param({}, [], id="no-kind"),
    pytest.param({"kind": "preliminary"}, ["--kind", "preliminary"], id="preliminary"),
    pytest.param({"kind": "final"}, ["--kind", "final"], id="final"),
]


@pytest.mark.parametrize(("arguments", "cli_args"), LATEST_CASES)
def test_latest_is_the_same_json_on_the_cli_rest_and_mcp_in_both_protocol_eras(db, repo_root, arguments, cli_args):
    before = file_digest(db)
    code, cli_doc, err = cli_json(["latest", *cli_args], db, repo_root, clock=FakeClock(AT))
    assert code == 0, err
    status, rest_doc, _headers = rest_get(db, repo_root, "/v1/latest", params=arguments or None)
    assert status == 200
    bodies = {"cli": cli_doc, "rest": rest_doc}
    for mode in ("auto", "legacy"):
        outcome = mcp_call(db, repo_root, "gli_latest", arguments, mode=mode)
        assert outcome.is_error is False, outcome.text
        bodies[f"mcp-{mode}"] = outcome.structured
    assert same_json(*bodies.values()), sorted(bodies)
    for name, body in bodies.items():
        assert body["disclaimer"] == disclaimer.STANDING_LINE, name
    kinds = [p["kind"] for p in cli_doc["prints"]]
    assert kinds == ([arguments["kind"]] if arguments else ["nowcast", "flash", "preliminary", "final"])
    assert file_digest(db) == before


def test_the_openapi_document_carries_the_latest_route_and_the_standing_line(db, repo_root):
    status, doc, _headers = rest_get(db, repo_root, "/openapi.json")
    assert status == 200
    assert "/v1/latest" in doc["paths"]
    assert disclaimer.STANDING_LINE in doc["info"]["description"]


# -- status and methodology ----------------------------------------------------------------------


def test_status_is_the_same_json_on_the_operations_layer_the_cli_rest_and_mcp(db, repo_root):
    expected = make_ops(db, repo_root).call("status").model_dump(mode="json")
    code, cli_doc, err = cli_json(["status"], db, repo_root, clock=FakeClock(AT))
    assert code == 0, err
    status, rest_doc, _headers = rest_get(db, repo_root, "/v1/freshness")
    assert status == 200
    bodies = [expected, cli_doc, rest_doc]
    for mode in ("auto", "legacy"):
        outcome = mcp_call(db, repo_root, "gli_status", mode=mode)
        assert outcome.is_error is False, outcome.text
        bodies.append(outcome.structured)
    assert same_json(*bodies)
    assert expected["disclaimer"] == disclaimer.STANDING_LINE
    assert expected["now"] == "2026-12-09T12:00:00Z"
    assert expected["series"] and expected["last_run"]["status"] == "ok"


def test_methodology_reads_the_stored_methodology_and_is_equal_on_rest_and_mcp(db, repo_root):
    status, rest_doc, _headers = rest_get(db, repo_root, "/v1/methodology")
    assert status == 200
    assert rest_doc["version"] == "1.0"
    assert rest_doc["sha256"] == sidecar_hash(repo_root)
    assert rest_doc["source"] == "store"
    assert rest_doc["weights_base"] == [0.40, 0.35, 0.25]
    assert sorted(rest_doc["weight_variants"]) == ["equal", "w45_35_20"]
    assert rest_doc["band_edges"] == [16.0, 31.0, 69.0, 84.0]
    assert rest_doc["band_names"] == ["Crunch", "Tightening", "Neutral", "Expanding", "Abundant"]
    assert [p["id"] for p in rest_doc["pillars"]] == ["x1", "x2", "x3"]
    assert rest_doc["params"] is None
    assert rest_doc["disclaimer"] == disclaimer.STANDING_LINE
    for mode in ("auto", "legacy"):
        outcome = mcp_call(db, repo_root, "gli_methodology", mode=mode)
        assert outcome.is_error is False, outcome.text
        assert same_json(outcome.structured, rest_doc)
    assert same_json(rest_doc, make_ops(db, repo_root).call("methodology").model_dump(mode="json"))


def test_methodology_with_params_adds_the_full_mapping_on_rest_and_mcp(db, repo_root):
    status, rest_doc, _headers = rest_get(db, repo_root, "/v1/methodology", params={"include_params": "true"})
    assert status == 200
    assert rest_doc["params"]["weights"]["base"] == [0.40, 0.35, 0.25]
    assert rest_doc["params"]["meta"]["version"] == "1.0"
    outcome = mcp_call(db, repo_root, "gli_methodology", {"include_params": True})
    assert outcome.is_error is False, outcome.text
    assert same_json(outcome.structured, rest_doc)


# -- an empty store: no print yet is an answer, not an error --------------------------------------


@pytest.fixture
def empty_db(tmp_path, repo_root):
    return empty_store(tmp_path / "empty.db", repo_root)


def test_latest_on_an_empty_store_says_no_print_yet_on_every_surface(empty_db, repo_root):
    code, cli_doc, err = cli_json(["latest"], empty_db, repo_root, clock=FakeClock(AT))
    assert code == 0, err
    status, rest_doc, _headers = rest_get(empty_db, repo_root, "/v1/latest")
    assert status == 200
    bodies = [cli_doc, rest_doc]
    for mode in ("auto", "legacy"):
        outcome = mcp_call(empty_db, repo_root, "gli_latest", mode=mode)
        assert outcome.is_error is False, outcome.text
        bodies.append(outcome.structured)
    assert same_json(*bodies)
    assert rest_doc["message"] == "no print yet"
    assert rest_doc["prints"] == []
    assert rest_doc["disclaimer"] == disclaimer.STANDING_LINE


def test_methodology_on_an_empty_store_falls_back_to_the_stored_methodology_row(empty_db, repo_root):
    status, doc, _headers = rest_get(empty_db, repo_root, "/v1/methodology")
    assert status == 200
    assert doc["source"] == "store"
    assert doc["sha256"] == sidecar_hash(repo_root)


# -- the error taxonomy ----------------------------------------------------------------------------


def test_every_code_has_a_fixed_message_a_status_and_an_exit_code():
    assert set(MESSAGES) == set(CODES) == set(HTTP_STATUS) == set(EXIT_CODE)
    assert len(set(MESSAGES.values())) == len(CODES)
    assert HTTP_STATUS["no_print_yet"] == 404 and HTTP_STATUS["fault"] == 500
    assert EXIT_CODE["no_print_yet"] == 3 and EXIT_CODE["busy"] == 4
    assert GliError("no_print_yet").body().code != GliError("fault").body().code


def test_a_bad_kind_names_the_field_and_never_echoes_the_value_on_rest_and_mcp(db, repo_root):
    status, rest_doc, _headers = rest_get(db, repo_root, "/v1/latest", params={"kind": "bogus"})
    assert status == 400
    assert rest_doc == error_body("bad_request", ["kind"])
    assert "bogus" not in canonical(rest_doc)
    for mode in ("auto", "legacy"):
        outcome = mcp_call(db, repo_root, "gli_latest", {"kind": "bogus"}, mode=mode)
        assert outcome.is_error is True
        assert same_json(outcome.structured, rest_doc)
        assert "bogus" not in outcome.text
        assert json.loads(outcome.text) == rest_doc


def test_an_unknown_argument_is_refused_by_name_on_rest_and_mcp(db, repo_root):
    status, rest_doc, _headers = rest_get(db, repo_root, "/v1/latest", params={"unknown": "1"})
    assert status == 400
    assert rest_doc == error_body("bad_request", ["unknown"])
    outcome = mcp_call(db, repo_root, "gli_latest", {"unknown": 1})
    assert outcome.is_error is True
    assert same_json(outcome.structured, rest_doc)


def test_an_operation_without_arguments_refuses_one_on_rest_and_mcp(db, repo_root):
    status, rest_doc, _headers = rest_get(db, repo_root, "/v1/freshness", params={"stray": "1"})
    assert status == 400
    assert rest_doc == error_body("bad_request", ["stray"])
    outcome = mcp_call(db, repo_root, "gli_status", {"stray": 1})
    assert outcome.is_error is True
    assert same_json(outcome.structured, rest_doc)


def test_an_unknown_path_under_v1_is_not_found_with_the_standing_line(db, repo_root):
    status, doc, _headers = rest_get(db, repo_root, "/v1/nope")
    assert status == 404
    assert doc == error_body("not_found")


def test_a_wrong_method_on_a_known_path_is_a_405_bad_request_not_a_server_error(db, repo_root):
    with rest_client(make_app(db, repo_root)) as client:
        status, doc, headers = rest_call(client, "POST", "/v1/latest", body={})
    assert status == 405
    assert doc == error_body("bad_request")
    assert headers["allow"] == "GET"


def replaced_latest(handler):
    """A copy of the registry whose ``latest`` handler is ``handler``; the module global is never patched."""
    return [dataclasses.replace(op, handler=handler) if op.name == "latest" else op for op in OPERATIONS]


def test_a_handler_that_raises_gives_a_fault_without_the_exception_text_or_path(db, repo_root, caplog):
    def boom(_ops, _request):
        raise RuntimeError("secret path /x")

    operations = replaced_latest(boom)
    caplog.set_level(logging.INFO)
    status, rest_doc, _headers = rest_get(db, repo_root, "/v1/latest", operations=operations)
    assert status == 500
    assert rest_doc == error_body("fault")
    outcome = mcp_call(db, repo_root, "gli_latest", operations=operations)
    assert outcome.is_error is True
    assert same_json(outcome.structured, rest_doc)
    for text in (canonical(rest_doc), outcome.text):
        assert "secret" not in text and "/x" not in text
    assert "RuntimeError" in caplog.text
    assert "secret path" not in caplog.text


def test_a_handler_raising_no_print_yet_is_distinct_from_a_fault_on_rest_and_mcp(db, repo_root):
    def empty(_ops, _request):
        raise GliError("no_print_yet")

    operations = replaced_latest(empty)
    status, rest_doc, _headers = rest_get(db, repo_root, "/v1/latest", operations=operations)
    assert status == 404
    assert rest_doc == error_body("no_print_yet")
    outcome = mcp_call(db, repo_root, "gli_latest", operations=operations)
    assert outcome.is_error is True
    assert same_json(outcome.structured, rest_doc)


def test_a_missing_store_is_a_fault_without_the_path(tmp_path, repo_root):
    missing = tmp_path / "private-dir" / "gone.db"
    status, doc, _headers = rest_get(missing, repo_root, "/v1/latest")
    assert status == 500
    assert doc == error_body("fault")
    assert "private-dir" not in canonical(doc)


def test_the_registry_replacement_leaves_the_module_registry_unchanged():
    assert by_name("latest").handler.__name__ == "_latest"


# -- the privileged run operation ------------------------------------------------------------------


TABLE_ORDER = ["latest", "history", "components", "explain", "recompute", "status", "methodology", "run"]
TABLE_ROUTES = {
    "latest": ("GET", "/v1/latest"),
    "history": ("GET", "/v1/history"),
    "components": ("GET", "/v1/components"),
    "status": ("GET", "/v1/freshness"),
    "methodology": ("GET", "/v1/methodology"),
    "run": ("POST", "/v1/runs"),
}


def test_the_registry_keeps_the_interface_table_order_and_only_run_is_privileged():
    names = [op.name for op in OPERATIONS]
    assert {"latest", "status", "methodology", "run"} <= set(names)
    assert names == [name for name in TABLE_ORDER if name in names]
    assert [op.name for op in OPERATIONS if op.privileged] == ["run"]
    for op in OPERATIONS:
        if op.name in TABLE_ROUTES:
            assert (op.method, op.path) == TABLE_ROUTES[op.name], op.name


def test_run_is_projected_only_behind_the_bearer_token_on_both_http_surfaces(db, repo_root):
    with rest_client(make_app(db, repo_root)) as client:
        status, doc, headers = rest_call(client, "POST", "/v1/runs", body={})
        _s, openapi, _h = rest_call(client, "GET", "/openapi.json")
    assert status == 401
    assert doc == error_body("unauthorized")
    assert headers["www-authenticate"] == "Bearer"
    assert "/v1/runs" in openapi["paths"]
    tools, _instructions = mcp_http_tools(make_app(db, repo_root))
    assert set(tools) == {tool_name(op) for op in OPERATIONS}
    assert {"gli_latest", "gli_status", "gli_methodology", "gli_run"} <= set(tools)
    outcome = mcp_call(db, repo_root, "gli_run", {"fetch": False})
    assert outcome.is_error is True
    assert same_json(outcome.structured, error_body("unauthorized"))


def test_the_run_handler_maps_a_held_lock_to_busy(db, repo_root):
    ops = make_ops(db, repo_root)
    with single_run_lock(db), pytest.raises(GliError) as caught:
        ops.call("run", {"fetch": False})
    assert caught.value.code == "busy"


def test_the_run_handler_runs_once_and_a_failing_after_run_hook_is_swallowed(db, repo_root, caplog):
    seen = []

    def hook(report):
        seen.append(report)
        raise RuntimeError("hook secret")

    caplog.set_level(logging.INFO)
    report = make_ops(db, repo_root, after_run=hook).call("run", {"fetch": False})
    assert isinstance(report, RunReport)
    assert seen == [report]
    assert "RuntimeError" in caplog.text and "hook secret" not in caplog.text


def test_run_rejects_a_bad_argument_by_name(db, repo_root):
    with pytest.raises(GliError) as caught:
        make_ops(db, repo_root).call("run", {"force": "maybe"})
    assert caught.value.code == "bad_request" and caught.value.fields == ("force",)


def test_the_healthz_route_answers_without_the_store(tmp_path, repo_root):
    status, doc, _headers = rest_get(tmp_path / "none.db", repo_root, "/healthz")
    assert status == 200
    assert doc == {"ok": True, "scheduler": {"enabled": False}, "disclaimer": disclaimer.STANDING_LINE}


def test_the_mcp_instructions_stay_under_the_client_cap_and_carry_the_standing_line(db, repo_root):
    _tools, instructions = mcp_http_tools(make_app(db, repo_root))
    assert len(instructions) < 2000
    assert disclaimer.STANDING_LINE in instructions
    assert "gli latest --json" in instructions
