"""Schema parity across the model, OpenAPI and MCP (plan 05-02, RA-2, D-06).

The OpenAPI document and the MCP tool schemas must come from the same pydantic models. ``parity_problems``
is a pure function that compares, for every projected operation, three renderings of the request
(the model's JSON schema, the MCP tool's input schema, the OpenAPI query parameters or request body)
and three of the response (the model, the MCP output schema, the OpenAPI 200 response), after
normalising them: every ``$ref`` is resolved inline, ``title`` is dropped at every level, the top-level
``description`` and a ``default: null`` are dropped. The function takes plain dictionaries so planted
drifts can run it against deep copies and must be reported by operation name.

OpenAPI query parameters cannot say that unknown parameters are refused, so for a GET operation
``additionalProperties`` is compared between the model and the MCP tool only.
"""

from __future__ import annotations

import copy
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

import pytest
from svc_stores import METHODOLOGY, context
from svc_support import FakeClock
from svc_surfaces import mcp_http_tools, rest_call, rest_client

from gli.api import build_app
from gli.config import load_settings
from gli.operations import OPERATIONS, Operation, Ops, tool_name

# The interface table of docs/GLI-design-report.md (fixed by the brief, D10); the CLI column is not checked here.
INTERFACE_TABLE = {
    "latest": ("GET", "/v1/latest"),
    "history": ("GET", "/v1/history"),
    "components": ("GET", "/v1/components"),
    "explain": ("GET", "/v1/explain"),
    "recompute": ("POST", "/v1/recompute"),
    "status": ("GET", "/v1/freshness"),
    "methodology": ("GET", "/v1/methodology"),
    "run": ("POST", "/v1/runs"),
}

SCHEMA_MAP_KEYS = {"properties", "patternProperties", "$defs", "definitions"}
DROPPED_KEYS = {"$defs", "definitions"}


# -- normalisation ---------------------------------------------------------------------------------


def _resolve(schema: Any, defs: Mapping[str, Any], seen: tuple[str, ...]) -> Any:
    if isinstance(schema, list):
        return [_resolve(item, defs, seen) for item in schema]
    if not isinstance(schema, dict):
        return schema
    out: dict[str, Any] = {}
    for key, value in schema.items():
        if key == "title":
            continue
        if key in DROPPED_KEYS:
            continue
        if key == "default" and value is None:
            continue
        if key in SCHEMA_MAP_KEYS and isinstance(value, dict):
            out[key] = {name: _resolve(sub, defs, seen) for name, sub in value.items()}
        elif key == "$ref":
            name = str(value).rsplit("/", 1)[-1]
            if name in seen or name not in defs:
                out[key] = value
            else:
                out = {**_resolve(defs[name], defs, (*seen, name)), **out}
        else:
            out[key] = _resolve(value, defs, seen)
    if isinstance(out.get("required"), list):
        out["required"] = sorted(out["required"])
    return out


def normalise(schema: Mapping[str, Any], defs: Mapping[str, Any]) -> dict[str, Any]:
    """The schema with refs resolved inline, ``title`` dropped everywhere and the top-level ``description`` dropped."""
    out = _resolve(dict(schema), defs, ())
    out.pop("description", None)
    return out


def own_defs(schema: Mapping[str, Any]) -> Mapping[str, Any]:
    return schema.get("$defs") or schema.get("definitions") or {}


# -- the renderings --------------------------------------------------------------------------------


def openapi_request_schema(openapi: Mapping[str, Any], op: Operation) -> dict[str, Any]:
    """An object schema from the GET query parameters (name, required flag, schema) or the POST request body."""
    defs = openapi.get("components", {}).get("schemas", {})
    item = openapi.get("paths", {}).get(op.path, {}).get(op.method.lower())
    if item is None:
        raise KeyError(f"{op.method} {op.path}")
    if op.method == "GET":
        properties: dict[str, Any] = {}
        required: list[str] = []
        for param in item.get("parameters", []):
            if param.get("in") != "query":
                continue
            properties[param["name"]] = param.get("schema", {})
            if param.get("required"):
                required.append(param["name"])
        schema: dict[str, Any] = {"type": "object", "properties": properties}
        if required:
            schema["required"] = required
        return normalise(schema, defs)
    body = item.get("requestBody", {}).get("content", {}).get("application/json", {}).get("schema", {})
    return normalise(body, defs)


def openapi_response_schema(openapi: Mapping[str, Any], op: Operation) -> dict[str, Any]:
    defs = openapi.get("components", {}).get("schemas", {})
    item = openapi["paths"][op.path][op.method.lower()]
    body = item["responses"]["200"]["content"]["application/json"]["schema"]
    return normalise(body, defs)


def tool_schemas(tools: Mapping[str, Any]) -> dict[str, dict[str, Any]]:
    """Plain dictionaries of the input and output schemas of the MCP tools a client lists."""
    return {
        name: {"input": copy.deepcopy(tool.input_schema), "output": copy.deepcopy(tool.output_schema)}
        for name, tool in tools.items()
    }


def _differences(left: Mapping[str, Any], right: Mapping[str, Any]) -> str:
    """The property names that differ, for the problem line; never the whole schema."""
    names = []
    for key in sorted(set(left) | set(right)):
        if key == "properties":
            lp, rp = left.get("properties", {}), right.get("properties", {})
            names += [f"property {p}" for p in sorted(set(lp) | set(rp)) if lp.get(p) != rp.get(p)]
        elif left.get(key) != right.get(key):
            names.append(f"keyword {key}")
    return ", ".join(names) or "unknown"


def _query_shape(schema: Mapping[str, Any]) -> dict[str, Any]:
    """A request schema without ``additionalProperties``, which OpenAPI query parameters cannot express."""
    return {k: v for k, v in schema.items() if k != "additionalProperties"}


def parity_problems(
    openapi: Mapping[str, Any],
    tools: Mapping[str, Mapping[str, Any]],
    operations: Sequence[Operation],
) -> list[str]:
    """One line per difference between the model, the MCP tool and the OpenAPI document, by operation."""
    problems: list[str] = []
    projected = [op for op in operations if not op.privileged]
    expected_tools = {tool_name(op) for op in projected}
    for extra in sorted(set(tools) - expected_tools):
        problems.append(f"MCP: tool {extra} is not a projected operation")
    expected_paths = {op.path for op in projected}
    for extra in sorted(set(openapi.get("paths", {})) - expected_paths):
        problems.append(f"OpenAPI: path {extra} is not a projected operation")
    for op in projected:
        tool = tools.get(tool_name(op))
        if tool is None:
            problems.append(f"{op.name}: MCP tool {tool_name(op)} is missing")
            continue
        try:
            oa_request = openapi_request_schema(openapi, op)
            oa_response = openapi_response_schema(openapi, op)
        except KeyError as exc:
            problems.append(f"{op.name}: OpenAPI has no {exc.args[0]}")
            continue
        model_request = normalise(op.request.model_json_schema(), own_defs(op.request.model_json_schema()))
        mcp_request = normalise(tool["input"], own_defs(tool["input"]))
        if model_request != mcp_request:
            problems.append(f"{op.name}: request differs between the model and MCP ({_differences(model_request, mcp_request)})")
        if op.method == "GET":
            same = _query_shape(model_request) == _query_shape(oa_request)
        else:
            same = model_request == oa_request
        if not same:
            problems.append(f"{op.name}: request differs between the model and OpenAPI ({_differences(model_request, oa_request)})")
        model_schema = op.response.model_json_schema()
        model_response = normalise(model_schema, own_defs(model_schema))
        output = tool.get("output")
        if output is None:
            problems.append(f"{op.name}: MCP tool has no output schema")
        else:
            mcp_response = normalise(output, own_defs(output))
            if model_response != mcp_response:
                problems.append(f"{op.name}: response differs between the model and MCP ({_differences(model_response, mcp_response)})")
        if model_response != oa_response:
            problems.append(f"{op.name}: response differs between the model and OpenAPI ({_differences(model_response, oa_response)})")
    return problems


# -- the real app ----------------------------------------------------------------------------------


def _app(tmp_path: Path, repo_root: Path):
    settings = load_settings({}, db=tmp_path / "gli.db", methodology=Path(repo_root) / METHODOLOGY)
    return build_app(Ops(settings, context(FakeClock())), allowed_hosts=("127.0.0.1:*",))


@pytest.fixture(scope="module")
def documents(tmp_path_factory, repo_root):
    """``(openapi document, MCP tool schemas)`` of one build; neither opens the store."""
    tmp = tmp_path_factory.mktemp("svc-parity")
    with rest_client(_app(tmp, repo_root)) as client:
        status, openapi, _headers = rest_call(client, "GET", "/openapi.json")
    assert status == 200
    tools, _instructions = mcp_http_tools(_app(tmp, repo_root))
    return openapi, tool_schemas(tools)


def test_the_real_app_has_no_parity_problem(documents):
    openapi, tools = documents
    assert parity_problems(openapi, tools, OPERATIONS) == []


def test_both_protocol_eras_list_the_same_tool_schemas(tmp_path, repo_root, documents):
    _openapi, auto = documents
    legacy, _instructions = mcp_http_tools(_app(tmp_path, repo_root), mode="legacy")
    assert tool_schemas(legacy) == auto


def test_tool_names_are_gli_plus_each_projected_operation_name(documents):
    _openapi, tools = documents
    assert set(tools) == {"gli_" + op.name for op in OPERATIONS if not op.privileged}


def test_each_operation_has_the_method_and_path_of_the_interface_table(documents):
    openapi, _tools = documents
    for op in OPERATIONS:
        assert (op.method, op.path) == INTERFACE_TABLE[op.name], op.name
        if not op.privileged:
            assert op.method.lower() in openapi["paths"][op.path], op.name
    assert set(openapi["paths"]) == {op.path for op in OPERATIONS if not op.privileged}


def test_the_openapi_document_exposes_error_body_and_documents_no_validation_422(documents):
    openapi, _tools = documents
    schemas = openapi["components"]["schemas"]
    assert "ErrorBody" in schemas
    assert "HTTPValidationError" not in schemas
    for item in openapi["paths"].values():
        for operation in item.values():
            assert "422" not in operation["responses"]
            assert operation["responses"]["400"]["content"]["application/json"]["schema"] == {
                "$ref": "#/components/schemas/ErrorBody"
            }


def test_there_are_no_docs_or_redoc_pages(tmp_path, repo_root):
    with rest_client(_app(tmp_path, repo_root)) as client:
        for path in ("/docs", "/redoc"):
            status, _doc, _headers = rest_call(client, "GET", path)
            assert status == 404, path


# -- planted drifts --------------------------------------------------------------------------------


def test_normalise_resolves_refs_and_drops_titles_and_null_defaults():
    defs = {"Inner": {"title": "Inner", "type": "object", "properties": {"a": {"title": "A", "type": "integer"}}}}
    schema = {
        "title": "Top",
        "description": "dropped",
        "type": "object",
        "properties": {"title": {"type": "string"}, "inner": {"$ref": "#/$defs/Inner", "default": None}},
    }
    assert normalise(schema, defs) == {
        "type": "object",
        "properties": {
            "title": {"type": "string"},
            "inner": {"type": "object", "properties": {"a": {"type": "integer"}}},
        },
    }


def test_a_planted_removed_property_in_an_mcp_tool_is_reported_by_operation(documents):
    openapi, tools = documents
    planted = copy.deepcopy(tools)
    del planted["gli_latest"]["input"]["properties"]["kind"]
    problems = parity_problems(openapi, planted, OPERATIONS)
    assert any(p.startswith("latest:") and "MCP" in p and "kind" in p for p in problems), problems
    assert not any(p.startswith(("status:", "methodology:")) for p in problems), problems


def test_a_planted_changed_constraint_in_an_mcp_tool_is_reported_by_operation(documents):
    openapi, tools = documents
    planted = copy.deepcopy(tools)
    variants = planted["gli_latest"]["input"]["properties"]["kind"]["anyOf"]
    variants[0]["enum"] = [v for v in variants[0]["enum"] if v != "final"]
    planted["gli_methodology"]["input"]["properties"]["include_params"]["type"] = "string"
    problems = parity_problems(openapi, planted, OPERATIONS)
    assert any(p.startswith("latest:") and "MCP" in p for p in problems), problems
    assert any(p.startswith("methodology:") and "MCP" in p for p in problems), problems


def test_a_planted_renamed_query_parameter_in_openapi_is_reported_by_operation(documents):
    openapi, tools = documents
    planted = copy.deepcopy(openapi)
    for param in planted["paths"]["/v1/latest"]["get"]["parameters"]:
        if param["name"] == "kind":
            param["name"] = "type"
    problems = parity_problems(planted, tools, OPERATIONS)
    assert any(p.startswith("latest:") and "OpenAPI" in p for p in problems), problems
    assert not any("MCP" in p for p in problems), problems


def test_a_planted_response_drift_on_either_side_is_reported_by_operation(documents):
    openapi, tools = documents
    planted_tools = copy.deepcopy(tools)
    del planted_tools["gli_status"]["output"]["properties"]["next_due"]
    problems = parity_problems(openapi, planted_tools, OPERATIONS)
    assert any(p.startswith("status:") and "response" in p and "MCP" in p for p in problems), problems
    planted_openapi = copy.deepcopy(openapi)
    schemas = planted_openapi["components"]["schemas"]
    del schemas["MethodologyView"]["properties"]["band_edges"]
    problems = parity_problems(planted_openapi, tools, OPERATIONS)
    assert any(p.startswith("methodology:") and "response" in p and "OpenAPI" in p for p in problems), problems


def test_a_planted_extra_tool_or_path_and_a_missing_tool_are_reported(documents):
    openapi, tools = documents
    planted_tools = copy.deepcopy(tools)
    planted_tools["gli_run"] = planted_tools["gli_status"]
    del planted_tools["gli_methodology"]
    problems = parity_problems(openapi, planted_tools, OPERATIONS)
    assert any("gli_run" in p for p in problems), problems
    assert any(p.startswith("methodology:") and "missing" in p for p in problems), problems
    planted_openapi = copy.deepcopy(openapi)
    planted_openapi["paths"]["/v1/runs"] = planted_openapi["paths"]["/v1/freshness"]
    assert any("/v1/runs" in p for p in parity_problems(planted_openapi, tools, OPERATIONS))
