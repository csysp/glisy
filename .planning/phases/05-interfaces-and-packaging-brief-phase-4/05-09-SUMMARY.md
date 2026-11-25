---
phase: 05-interfaces-and-packaging-brief-phase-4
plan: 09
subsystem: auth-and-request-bounds
tags: [auth, bearer-token, privileged, host-allow-list, request-bounds, rest, mcp, d-07]

requires:
  - phase: 05-interfaces-and-packaging-brief-phase-4
    provides: 05-02 operations registry with run registered privileged, build_app and build_server(require_token, token); 05-04 Settings.run_token and Settings.allowed_hosts
provides:
  - src/gli/auth.py, token_ok (constant-time bearer check, fails closed), host_allowed (SDK semantics), effective_hosts (configured list plus loopback)
  - POST /v1/runs behind a bearer dependency (401 with WWW-Authenticate: Bearer, documented in OpenAPI on that route only)
  - gli_run over Streamable HTTP with the token check in the tool body; require_token=False instance for stdio (wired by 05-14)
  - pure ASGI guards on the whole app: Host allow-list (421), REST body cap 16 KiB (413), query-string secret refusal (400), nosniff and no-referrer headers
affects: [05-13, 05-14, 05-15, 05-16]

actuals:
  tokens: 22900   # chars/4 over the files changed (91,630 characters), same scale as the estimate
  tasks: 3
  commits: 3
plan_head_before: 2b660965edd0299798c2d2d2c310ba3e62a1bca9
plan_head_after: a634b38331604bed25a4382ac9f110a41915cf93

tech-stack:
  added: []
  patterns:
    - "the privileged operation is projected by the same registry loops as the read operations; only a dependency (REST) and a guarded tool body (MCP) differ"
    - "two MCP server instances decide token policy at build time (require_token), never from the presence of a header, so a missing header over HTTP fails closed"
    - "pure ASGI middlewares on the FastAPI app cover the mounted MCP app too, with one shared allow-list passed to the SDK transport security as well"

key-files:
  created:
    - src/gli/auth.py
    - tests/service/test_svc_run_token.py
    - tests/service/test_svc_request_bounds.py
  modified:
    - src/gli/api.py
    - src/gli/mcp_server.py
    - tests/service/test_svc_contract_surfaces.py
    - tests/service/test_svc_schema_parity.py

key-decisions:
  - "token_ok always runs one hmac comparison on UTF-8 bytes when a token is configured (also for a missing or malformed header); with no token configured it returns False without comparing"
  - "The loopback hosts (127.0.0.1, localhost, [::1], with and without a port) are always added to GLI_ALLOWED_HOSTS, on REST and on the SDK allow-list of /mcp, so the container healthcheck cannot turn unhealthy under a tailnet-only list"
  - "REST checks the token before the request body; on MCP the SDK layer refuses unknown argument names (public schema) before the tool body, where the token is read, runs; nothing is executed either way"
  - "A known /v1 path with another method answers 405 with an Allow header and a bad_request ErrorBody (it was a 404 not_found); an unknown /v1 path stays 404 not_found"
  - "The REST body cap reads the body to the cap and replays it to the app (Content-Length check first, then counted chunks); /mcp is left to the SDK's 64 KiB cap"

requirements-completed: [RA-1, RA-2]

coverage:
  - id: D1
    description: "POST /v1/runs and gli_run with the bearer token return the same RunReport JSON as gli run --json (separate copies of one store, one clock instant); each adds exactly one run row"
    requirement: RA-1
    verification:
      - kind: integration
        ref: "tests/service/test_svc_run_token.py#test_run_with_the_token_is_the_same_json_on_the_cli_rest_and_mcp"
        status: pass
    human_judgment: false
  - id: D2
    description: "Without the token, with a wrong, malformed or differently cased one, or with no token configured, REST answers 401 with WWW-Authenticate: Bearer and MCP answers isError with the same unauthorized ErrorBody; no run row is created; read operations need no token"
    requirement: RA-1
    verification:
      - kind: integration
        ref: "tests/service/test_svc_run_token.py#test_every_malformed_or_wrong_credential_is_unauthorized_on_rest_and_mcp"
        status: pass
      - kind: integration
        ref: "tests/service/test_svc_run_token.py#test_with_no_token_configured_even_a_bearer_header_is_unauthorized"
        status: pass
      - kind: integration
        ref: "tests/service/test_svc_run_token.py#test_read_operations_need_no_token"
        status: pass
    human_judgment: false
  - id: D3
    description: "A token in the query string or a body field is refused as bad_request; the token is compared with the standard-library constant-time function on bytes, once per checked request (spy)"
    requirement: RA-1
    verification:
      - kind: integration
        ref: "tests/service/test_svc_run_token.py#test_a_token_in_the_query_string_or_the_body_is_refused_as_a_bad_request"
        status: pass
      - kind: integration
        ref: "tests/service/test_svc_run_token.py#test_the_token_is_compared_with_hmac_compare_digest_on_bytes_once_per_checked_request"
        status: pass
    human_judgment: false
  - id: D4
    description: "A server built with require_token=False runs gli_run without a header; one built with require_token=True and the HTTP mount never read a missing header as local; a held lock answers busy at once on REST (409) and MCP"
    requirement: RA-1
    verification:
      - kind: integration
        ref: "tests/service/test_svc_run_token.py#test_a_server_built_without_the_token_requirement_runs_gli_run_without_any_header"
        status: pass
      - kind: integration
        ref: "tests/service/test_svc_run_token.py#test_the_http_mount_is_built_with_the_token_requirement_whatever_the_settings"
        status: pass
      - kind: integration
        ref: "tests/service/test_svc_run_token.py#test_a_held_lock_answers_busy_at_once_on_rest_and_mcp"
        status: pass
    human_judgment: false
  - id: D5
    description: "The sentinel token appears in no log record, response body or header, the OpenAPI document, the settings dumps, run.report_json, or the bytes of the database and its WAL; OpenAPI declares one bearer scheme on POST /v1/runs only"
    requirement: RA-2
    verification:
      - kind: integration
        ref: "tests/service/test_svc_run_token.py#test_the_sentinel_token_appears_in_no_log_body_header_document_run_row_or_database_file"
        status: pass
      - kind: integration
        ref: "tests/service/test_svc_run_token.py#test_the_openapi_document_declares_the_bearer_scheme_on_run_only"
        status: pass
    human_judgment: false
  - id: D6
    description: "A foreign Host answers 421 on REST and on /mcp in both protocol eras (also a tailnet host with a port the bare entry does not cover); loopback hosts always pass; REST bodies over 16 KiB answer 413 by Content-Length and by streamed chunks; the MCP SDK refuses over 64 KiB; every REST status carries nosniff and no-referrer"
    requirement: RA-1
    verification:
      - kind: integration
        ref: "tests/service/test_svc_request_bounds.py#test_a_foreign_host_answers_421_on_mcp_in_both_protocol_eras"
        status: pass
      - kind: integration
        ref: "tests/service/test_svc_request_bounds.py#test_the_loopback_hosts_pass_even_when_the_list_names_only_the_tailnet_host"
        status: pass
      - kind: integration
        ref: "tests/service/test_svc_request_bounds.py#test_a_streamed_rest_body_over_the_cap_without_content_length_answers_413"
        status: pass
      - kind: integration
        ref: "tests/service/test_svc_request_bounds.py#test_every_rest_response_carries_the_security_headers"
        status: pass
    human_judgment: false
  - id: D7
    description: "Hostile kind, include_params, unknown field and non-JSON bodies answer 400 bad_request naming fields only; no body holds the hostile value, a traceback, SQL or the store path; a wrong method on a known path is 405 bad_request; an unknown path is 404 not_found"
    requirement: RA-1
    verification:
      - kind: integration
        ref: "tests/service/test_svc_request_bounds.py#test_run_with_an_unknown_body_field_or_a_non_json_body_is_a_bad_request"
        status: pass
      - kind: integration
        ref: "tests/service/test_svc_request_bounds.py#test_a_wrong_method_on_a_known_path_is_405_mapped_to_bad_request"
        status: pass
    human_judgment: false

duration: about 40 min (the start time was not recorded; estimated from the session)
completed: 2026-11-25
status: complete
---

# Phase 5 Plan 09: Bearer-token run and HTTP request bounds Summary

**The privileged run is projected onto POST /v1/runs and gli_run behind a constant-time static bearer token that fails closed, and both HTTP surfaces now refuse foreign Host headers (421), oversized bodies (413) and query-string secrets (400), with leak-free errors and security headers.**

## Performance

- **Tasks:** 3 (one tracer, two auto with tdd)
- **Files:** 3 created, 4 modified
- **Commits:** 3 task commits plus this SUMMARY commit

## Accomplishments

- `auth.token_ok` accepts only `Bearer <token>`, compares UTF-8 bytes with the standard-library constant-time function exactly once per checked request when a token is configured, and returns False when none is. `auth.host_allowed` has the MCP SDK's matching rules (`name:*`, `name:port`, bare `name` only without a port, bracketed IPv6, case-insensitive); `auth.effective_hosts` adds the loopback hosts to whatever `GLI_ALLOWED_HOSTS` holds.
- REST: the registry loop now projects `run` as `POST /v1/runs` with a bearer dependency (declared through `HTTPBearer(auto_error=False)`, so OpenAPI shows one bearer scheme on that route only). The ErrorBody handler adds `WWW-Authenticate: Bearer` to every unauthorized answer. `build_app(ops, *, allowed_hosts=None, run_token=None, scheduler=None)` defaults both to `ops.settings`.
- MCP: `gli_run` has an injected `ctx` parameter (left out of the input schema by the SDK); with `require_token` the tool body reads `ctx.headers["authorization"]` and returns the unauthorized ErrorBody as an `isError` result before the operation runs. The HTTP mount always uses a `require_token=True` instance; a `require_token=False` instance (for `gli mcp` in plan 05-14) runs without a header. Annotations: not read-only, not destructive, idempotent, open world.
- Four pure ASGI guards on the FastAPI app (so they also cover the mounted MCP app), outermost first: security headers on every response, Host allow-list (421 `bad_request`), REST body cap of 16 KiB (413, Content-Length then counted chunks, `/mcp` left to the SDK's 64 KiB), query-string secret refusal (400, field name only). The same effective host list is passed to the SDK transport security of `/mcp`.
- A known `/v1` path with another method now answers 405 with an `Allow` header and a `bad_request` body; a malformed non-JSON-parsable body answers 400 `bad_request` instead of the previous 500 fault.

## Task Commits

1. **Task 1: Tracer, run with the bearer token on all three surfaces and fail closed without it** - `06837b6` (feat). This commit also holds the Host, body-cap, query-token and security-header guards, because they sit in the same `build_app` and the 405 change; Task 3 added their tests.
2. **Task 2: Token edge cases, stdio-style instance, busy and the sentinel leak test** - `03b30da` (test)
3. **Task 3: Host allow-list, body caps, security headers and bounds errors tests** - `a634b38` (test)

## Verify results

- Task 1 command `pytest -q tests/service/test_svc_run_token.py`: `2 passed in 10.79s` (at the tracer commit); acceptance greps: `compare_digest` in auth.py 1, `WWW-Authenticate` in api.py 1; `pytest -q tests/service/test_svc_guards.py tests/service/test_svc_schema_parity.py tests/service/test_svc_contract_surfaces.py` all passed (`89 passed`).
- Task 2 command (`pytest -q tests/service/test_svc_run_token.py`): `15 passed in 16.93s`; greps: `require_token=False` 1, `report_json` 1.
- Task 3 command (`pytest -q tests/service/test_svc_request_bounds.py tests/service/test_svc_run_token.py tests/service/test_svc_contract_surfaces.py`): `123 passed in 24.70s`; greps: `host_allowed` in api.py 1, `421` in test_svc_request_bounds.py 9.
- `pytest -q tests/service -m "not slow"`: `1218 passed, 2 skipped, 1 deselected in 234.80s (0:03:54)`.
- `scrub_check.py --tokens-only src/gli`: `106 files scanned, 0 hits`; full `scrub_check.py`: `1007 files scanned, 0 hits`.
- `ruff check` on the new and changed files: no finding in lines this plan wrote (`src/gli` has pre-existing findings in other files).

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 3 - Blocking] Existing tests asserted that run has no HTTP projection**
- **Found during:** Task 1
- **Issue:** `test_no_unauthenticated_run_path_exists_on_the_http_surfaces` (05-02) and four tests in `test_svc_schema_parity.py` filtered privileged operations out of the expected tool and path sets; projecting run, as this plan requires, made them fail. The plan's acceptance line also requires the parity test to cover run.
- **Fix:** the contract test became `test_run_is_projected_only_behind_the_bearer_token_on_both_http_surfaces` (401 and unauthorized ErrorBody on REST and MCP, `gli_run` listed); `parity_problems` and the three registry-shaped tests treat every operation as projected; the planted-extra-tool test plants `gli_extra` and `/v1/extra` instead of the now real `gli_run` and `/v1/runs`.
- **Files modified:** `tests/service/test_svc_contract_surfaces.py`, `tests/service/test_svc_schema_parity.py` (outside the plan's file list)
- **Commit:** `06837b6`

**2. [Rule 1 - Bug] A wrong method on a known path was a 404, but the plan asks for 405 mapped to bad_request**
- **Found during:** Task 3 design (the catch-all `/v1/{path}` route matches every method, so Starlette never reaches its own 405)
- **Fix:** the `/v1` fallback looks the path up in the registry and raises a 405 with `Allow` when the method differs; the HTTP-exception handler keeps status 405 with the `bad_request` body and now also maps 400 to `bad_request` (a body FastAPI could not decode, such as invalid UTF-8, was a 500 `fault`). The 05-02 test `test_a_wrong_method_on_a_known_path_is_not_found_not_a_server_error` was renamed and now expects 405, `bad_request` and `Allow: GET`.
- **Files modified:** `src/gli/api.py`, `tests/service/test_svc_contract_surfaces.py`
- **Commit:** `06837b6`

**3. [Rule 1 - Bug] MCP validates unknown arguments before the token check**
- **Found during:** Task 2 (the behaviour list implied the token check comes first on both surfaces)
- **Issue:** `_GliServer.call_tool` (05-02) refuses unknown argument names before the tool body runs, so an unauthenticated MCP caller with a bad argument name gets `bad_request` naming that field, not `unauthorized`.
- **Decision:** left as is. The names checked are the public input schema (`tools/list` needs no token), nothing runs, no state is revealed. REST does check the token first. The test states both orders. Moving the check into `call_tool` would need the request headers there; a later hardening could do it.
- **Files modified:** none beyond the test
- **Commit:** `03b30da`

---

**Total deviations:** 3 (one Rule 3, two Rule 1). **Impact on plan:** none on scope; the first two touch earlier plans' tests, which the plan itself implies. No `docs/DECISIONS.md` row is written here (rows from K156 belong to plan 05-16); key-decisions above are the candidates (Host list always includes loopback, 405 for a known path, REST token before body versus MCP argument names before token, body cap by read-and-replay).

## Authentication Gates

None.

## Issues Encountered

- The first FastAPI dependency used a local `Annotated[..., Depends(scheme)]`; with `from __future__ import annotations` pydantic could not resolve the local name. The scheme is now a module constant `BEARER_SCHEME`.
- MCP era 2026-07-28 needs an `Mcp-Method` header and a `_meta` envelope on a raw POST; the 2025 era uses `initialize`. The bounds tests build the first valid request of each era.

## Known Stubs

None.

## Threat Flags

None beyond the plan's threat model. The mitigations T-5-28 to T-5-33 are each covered by a test named in the coverage block. T-5-28 depends on tailnet ACLs and the client approval prompt at G4, which are owner steps.

## User Setup Required

None. `GLI_RUN_TOKEN` (or `GLI_RUN_TOKEN_FILE`) and `GLI_ALLOWED_HOSTS` are already part of the settings of plan 05-04; the host list must name the tailnet host (bare, since Tailscale Serve on 443 sends no port) and is verified at G4 with a request through the real hostname.

## Next Phase Readiness

- Plan 05-14 builds the stdio instance with `mcp_server.build_server(ops, require_token=False)` and the HTTP app through `api.build_app(ops, scheduler=...)`; `allowed_hosts` and `run_token` default to the settings, so `gli serve` passes nothing extra.
- Plan 05-11 adds the chart page routes in `_add_asset_routes`; the Host guard and the nosniff and no-referrer headers already cover them, and its CSP is added on top.
- Later operations registered with `privileged=True` get the bearer dependency and the guarded MCP tool by the same loops.

## Self-Check: PASSED

Files exist: `src/gli/auth.py`, `tests/service/test_svc_run_token.py`, `tests/service/test_svc_request_bounds.py`, this SUMMARY. Commits `06837b6`, `03b30da` and `a634b38` are in the branch history; `git rev-list --count` from the recorded base gives 3.

---
*Phase: 05-interfaces-and-packaging-brief-phase-4*
*Completed: 2026-11-25*
