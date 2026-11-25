---
phase: 05-interfaces-and-packaging-brief-phase-4
plan: 02
subsystem: operations-layer
tags: [operations-layer, rest, mcp, openapi, schema-parity, contract, tracer, d-06, d10]

requires:
  - phase: 05-interfaces-and-packaging-brief-phase-4
    provides: 05-01 pinned fastapi, uvicorn and mcp, the svc_worlds and svc_surfaces test helpers, the D10 import guards
provides:
  - src/gli/operations.py, one registry of Operation entries (latest, status, methodology, run) and the Ops executor every adapter calls
  - src/gli/api.py, build_app, a FastAPI app generated from the registry with the MCP Streamable HTTP app mounted last
  - src/gli/mcp_server.py, the one module importing mcp, tools generated from the request models
  - src/gli/errors.py, GliError and ErrorBody with fixed messages and the REST status and CLI exit tables
  - tests/service/test_svc_contract_surfaces.py and test_svc_schema_parity.py
affects: [05-07, 05-09, 05-10, 05-11, 05-13]

actuals:
  tokens: 15100   # chars/4 over the files changed (60,416 characters), same scale as the estimate
  tasks: 3
  commits: 3
plan_head_before: e35d695928d1daefd5158c7bb0af0312914e7e68
plan_head_after: 7e6e664f8026afb28bf8056a7ef7adda4df1f42c

tech-stack:
  added: []
  patterns:
    - "one registry, three projections: the REST routes and the MCP tools are loops over ops.operations and hold no logic"
    - "a function signature generated from the request model's fields (inspect.Signature) gives FastAPI and the MCP SDK the same schema source"
    - "an MCPServer subclass overrides the public call_tool and list_tools so argument errors use the service ErrorBody and the advertised schema is strict"

key-files:
  created:
    - src/gli/errors.py
    - src/gli/models.py
    - src/gli/operations.py
    - src/gli/api.py
    - src/gli/mcp_server.py
    - tests/service/test_svc_contract_surfaces.py
    - tests/service/test_svc_schema_parity.py
  modified: []

key-decisions:
  - "Operation handlers take (ops, request) and are synchronous; Ops.run_op is the only place that maps a non-GliError exception to a fault, logging the exception type name only on gli.operations"
  - "FastAPI is built with separate_input_output_schemas=False so the OpenAPI response schemas are the validation-mode model schemas, equal to the MCP output schemas; the unused 422 entries and their schemas are removed from the document because a bad request answers 400 with ErrorBody"
  - "The MCP server advertises additionalProperties false on each tool input schema and refuses unknown arguments by name, as the request models (extra forbid) and REST do"
  - "The empty-argument operation (status) refuses stray query parameters on REST, so REST and MCP agree"

requirements-completed: [RA-1, RA-2]

coverage:
  - id: D1
    description: "latest gives the same JSON, with the standing line, on the CLI, REST and MCP Streamable HTTP in both protocol eras, for no kind, preliminary and final, and the store file is unchanged"
    requirement: RA-1
    verification:
      - kind: integration
        ref: "tests/service/test_svc_contract_surfaces.py#test_latest_is_the_same_json_on_the_cli_rest_and_mcp_in_both_protocol_eras"
        status: pass
    human_judgment: false
  - id: D2
    description: "status (GET /v1/freshness, gli_status) and methodology (GET /v1/methodology, gli_methodology) are equal on the operations layer, REST and MCP, and status equals gli status --json"
    requirement: RA-1
    verification:
      - kind: integration
        ref: "tests/service/test_svc_contract_surfaces.py#test_status_is_the_same_json_on_the_operations_layer_the_cli_rest_and_mcp"
        status: pass
      - kind: integration
        ref: "tests/service/test_svc_contract_surfaces.py#test_methodology_reads_the_stored_methodology_and_is_equal_on_rest_and_mcp"
        status: pass
    human_judgment: false
  - id: D3
    description: "OpenAPI and MCP schemas come from the same models: request and response parity for every projected operation, with planted drifts reported by operation name"
    requirement: RA-2
    verification:
      - kind: unit
        ref: "tests/service/test_svc_schema_parity.py#test_the_real_app_has_no_parity_problem"
        status: pass
      - kind: unit
        ref: "tests/service/test_svc_schema_parity.py#test_a_planted_removed_property_in_an_mcp_tool_is_reported_by_operation"
        status: pass
      - kind: unit
        ref: "tests/service/test_svc_schema_parity.py#test_a_planted_renamed_query_parameter_in_openapi_is_reported_by_operation"
        status: pass
    human_judgment: false
  - id: D4
    description: "One ErrorBody with fixed messages: no_print_yet distinct from fault, bad requests name fields only and never echo the input, exception text and paths never appear, REST and MCP return the same JSON"
    requirement: RA-1
    verification:
      - kind: integration
        ref: "tests/service/test_svc_contract_surfaces.py#test_a_bad_kind_names_the_field_and_never_echoes_the_value_on_rest_and_mcp"
        status: pass
      - kind: integration
        ref: "tests/service/test_svc_contract_surfaces.py#test_a_handler_that_raises_gives_a_fault_without_the_exception_text_or_path"
        status: pass
      - kind: integration
        ref: "tests/service/test_svc_contract_surfaces.py#test_a_handler_raising_no_print_yet_is_distinct_from_a_fault_on_rest_and_mcp"
        status: pass
    human_judgment: false
  - id: D5
    description: "The privileged run operation is registered but projected onto no HTTP surface: no POST /v1/runs route and no gli_run tool; only src/gli/mcp_server.py imports mcp"
    requirement: RA-1
    verification:
      - kind: integration
        ref: "tests/service/test_svc_contract_surfaces.py#test_no_unauthenticated_run_path_exists_on_the_http_surfaces"
        status: pass
      - kind: unit
        ref: "tests/service/test_svc_guards.py#test_only_the_mcp_module_imports_the_mcp_sdk"
        status: pass
    human_judgment: false

duration: about 25 min (the start time was not recorded; estimated from the session)
completed: 2026-11-25
status: complete
---

# Phase 5 Plan 02: Operations layer on REST and MCP Summary

**One operations registry (latest, status, methodology, run) projected onto REST and MCP Streamable HTTP by loops, with latest proven equal on the CLI, REST and MCP in both protocol eras, one leak-free ErrorBody, and a schema-parity test that fails on planted drift.**

## Performance

- **Tasks:** 3 (one tracer, two auto)
- **Files:** 7 created, none modified
- **Commits:** 3 task commits plus the SUMMARY commit

## Accomplishments

- `Ops` validates a payload with the operation's request model, opens a read-only connection (`open_reader`) per handler call, and maps every failure to a `GliError`: a pydantic `ValidationError` becomes `bad_request` with dotted field names only, a missing store or any unexpected exception becomes `fault` (the exception is logged by type name on `gli.operations`), a held lock becomes `busy`. A `BoundedSemaphore(2)` with a 30 s wait guards `heavy` operations (none registered yet).
- `build_app` registers one synchronous route per non-privileged operation with a signature generated from the request model (`Annotated[Model, Query()]` for GET, the model as body for POST), `response_model=op.response`, `operation_id=op.name`, and ErrorBody documented for 400, 404, 409, 500. `/healthz` answers without touching the store; `/v1/{path}` answers 404 `not_found`; docs and redoc pages are off; the MCP app is mounted last and its session manager is entered in the FastAPI lifespan.
- `build_server` adds `gli_<name>` tools with signatures generated from the same models. Argument errors from the SDK (which would echo the rejected value) are replaced by the service ErrorBody through a `call_tool` override; `list_tools` adds `additionalProperties: false` to each input schema, as the request models and REST do.
- `status` and `methodology` are registered; `methodology` reads the version, sha256, weights, variants, band edges and names, pillars, window and clip from the stored methodology parameters (store, else file) and optionally returns the whole mapping. `run` is registered `privileged=True` and skipped by both loops.
- The parity test normalises three renderings of every request and response and reports differences by operation and side.

## Task Commits

1. **Task 1: Tracer, latest through the operations layer on CLI, REST and MCP** - `f387cd0` (feat)
2. **Task 2: status, methodology, run registration and the error taxonomy** - `5938f63` (feat)
3. **Task 3: Schema parity with planted drifts** - `7e6e664` (test)

## Verify results

- Tracer gate (`pytest -q tests/service/test_svc_contract_surfaces.py` at the tracer commit): `4 passed in 10.27s`; re-run at the end of Task 3 with the parity tests: `38 passed in 18.32s`.
- Task 2 command: `26 passed in 17.38s`.
- Task 3 command (`pytest -q tests/service/test_svc_schema_parity.py tests/service/test_svc_contract_surfaces.py`): `38 passed in 18.32s`.
- `pytest -q tests/service -m "not slow"`: `943 passed, 2 skipped, 1 deselected in 236.10s (0:03:56)`.
- `pytest -q tests/service/test_svc_guards.py`: `49 passed`.
- Acceptance greps: `def build_app` 1; `streamable_http_app` 1; `OPERATIONS` names start with `latest`; `/v1/freshness` 1; `privileged=True` 1; `no_print_yet` in errors.py 7; `def parity_problems` 1; `planted` 30.
- Scrubs: `scrub_check.py --tokens-only src/gli`: `108 files scanned, 0 hits`; `scrub_check.py`: `1007 files scanned, 0 hits`. `uv lock --check`: `Resolved 88 packages` (lock unchanged).
- The full `-m "not slow"` suite over `research/` and the other trees was not re-run here; the plan touches no research file and only adds modules under `src/gli` and two files under `tests/service`.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] The MCP SDK echoed the rejected value in its own validation error**
- **Found during:** Task 2 (bad kind on MCP)
- **Issue:** the SDK validates arguments before the tool function runs and reports a pydantic error text that holds the input; it also drops unknown arguments silently. The plan requires the same ErrorBody as REST with no echo.
- **Fix:** `_GliServer(MCPServer)` overrides the public `call_tool` (unknown argument names and a ToolError caused by a ValidationError return the ErrorBody result) and `list_tools` (adds `additionalProperties: false`). It uses only the public SDK methods.
- **Files modified:** `src/gli/mcp_server.py`
- **Verification:** `test_a_bad_kind_names_the_field_and_never_echoes_the_value_on_rest_and_mcp`, `test_an_unknown_argument_is_refused_by_name_on_rest_and_mcp`
- **Commit:** `5938f63` (call_tool) and `7e6e664` (list_tools)

**2. [Rule 1 - Bug] OpenAPI documented a 422 response the service never returns**
- **Found during:** Task 3 (inspecting the OpenAPI document)
- **Issue:** FastAPI adds a 422 `HTTPValidationError` response to every route with parameters; the service answers 400 `ErrorBody`.
- **Fix:** `_document_the_error_taxonomy` removes the 422 entries and the two framework schemas after FastAPI builds the document.
- **Files modified:** `src/gli/api.py`
- **Commit:** `7e6e664`

**3. [Rule 2 - Missing critical] An argument-free operation ignored stray query parameters on REST**
- **Found during:** Task 2
- **Issue:** `Annotated[StatusRequest, Query()]` has no fields, so FastAPI would accept `?stray=1` while MCP refuses it.
- **Fix:** the generated endpoint for an operation without fields takes the Starlette `Request` and answers 400 `bad_request` naming the parameters.
- **Files modified:** `src/gli/api.py`
- **Commit:** `5938f63`

---

**Total deviations:** 3 auto-fixed (two Rule 1, one Rule 2). **Impact on plan:** none on scope; all three are inside the files the plan names. No `docs/DECISIONS.md` row is written here (rows from K156 belong to plan 05-16); the choices above are listed under key-decisions for it.

## Authentication Gates

None.

## Issues Encountered

- A plan check sentence says tests build "an app from a copy of OPERATIONS"; `Ops(operations=...)` is how the tests do it (`dataclasses.replace` on the `latest` entry), and a test asserts the module registry still holds the original handler.
- The OpenAPI query parameters cannot say that unknown parameters are refused, so `parity_problems` compares `additionalProperties` between the model and the MCP tool, and for a GET operation leaves it out of the OpenAPI comparison (stated in the test docstring).

## Known Stubs

None. `run` is intentionally registered but not projected; plan 05-09 adds the bearer check and the projection (T-5-05). The MCP `INSTRUCTIONS` text mentions `gli_run`, which only exists after that plan.

## Threat Flags

None beyond the plan's threat model. New network surface (`/v1/*`, `/healthz`, `/mcp`) is the surface the plan names; the mitigations are tested: T-5-04 (no echo, no exception text), T-5-05 (no run route or tool), T-5-06 (explicit Host allow-list passed to the MCP mount; the REST Host check follows in 05-09), T-5-07 (store file digest unchanged after the contract tests).

## User Setup Required

None.

## Next Phase Readiness

- Later plans add operations by registry entries only: `Operation(name, request, response, handler, method, path, description, heavy=...)` appended in table order (05-07 history and components, 05-10 explain and recompute); the routes and tools appear by the loops. Handler signature is `handler(ops, request)`; use `ops.reader()` and never call `readops` or `prints` from an `async def`.
- `api.build_app` sections are in fixed order for extension: `_add_operation_routes`, `_add_asset_routes` (05-11 adds the chart routes), `_add_fallback_routes`, error handlers, MCP mount. `mcp_server.build_server(ops, require_token=..., token=...)` already takes the arguments 05-09 needs; `scheduler` is duck-typed (`loop()`, `stop()`).
- An MCP session manager can be entered once per server instance, so every test client builds its own app (`make_app` in the contract test).

## Self-Check: PASSED

All seven created files exist; commits `f387cd0`, `5938f63` and `7e6e664` are in the branch history.

---
*Phase: 05-interfaces-and-packaging-brief-phase-4*
*Completed: 2026-11-25*
