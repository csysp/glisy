---
phase: 05-interfaces-and-packaging-brief-phase-4
plan: 01
subsystem: scaffold
tags: [scaffold, dependencies, lock, guards, decisions, test-helpers, d-05, d-09]

requires:
  - phase: 04-core-service-brief-phase-3
    provides: src/gli core service, store, runner, backfill, readops, the Phase 4 test helpers and DECISIONS K1 to K139
provides:
  - fastapi 0.163.1, uvicorn 0.54.0 and mcp 2.3.0 pinned exactly in the runtime dependencies and locked (13 packages added, none moved)
  - docs/DECISIONS.md Phase 5 section, rows K140 to K155, with its own lint pinning K1 to K139
  - amended guards (lock-diff, stack list, Phase 4 lint scope, service guards with the D8 packaging scan and the D10 import rules)
  - tests/service/svc_worlds.py (session-cached combined world store) and tests/service/svc_surfaces.py (one operation through CLI, REST and MCP)
affects: [05-02, 05-03, 05-04, 05-05, 05-06, 05-07, 05-08, 05-09, 05-10, 05-11, 05-12, 05-13, 05-14, 05-15, 05-16]

actuals:
  tokens: 17700   # chars/4 over the diff, uv.lock excluded (about 70,966 chars)
  tasks: 3
  commits: 3
plan_head_before: 1e5a123a1ef1d4754c228bd20b20b17fff526d16
plan_head_after: c8f1cb0814ef66db5cc65b6a620d610f10186a12

tech-stack:
  added: [fastapi==0.163.1, uvicorn==0.54.0, mcp==2.3.0]
  patterns:
    - "the combined world store is itself a backup-API snapshot, so world_copy (same call) gives a byte-identical file"
    - "one MCPServer / session manager per app: tests build a fresh minimal app for each client"

key-files:
  created:
    - tests/service/svc_worlds.py
    - tests/service/svc_surfaces.py
    - tests/service/test_svc_decisions_p5.py
    - tests/service/test_svc_phase5_scaffold.py
  modified:
    - pyproject.toml
    - uv.lock
    - research/phase1/tests/test_lock_diff.py
    - research/phase2/tests/test_stack_phase3.py
    - tests/service/test_svc_decisions.py
    - tests/service/test_svc_guards.py
    - docs/DECISIONS.md

key-decisions:
  - "Rows K140 to K155 written as the plan specifies; K155 records the owner's 2026-11-25 'Live prints only' ruling as a departure from the literal SC3 / R-A3 wording"
  - "combined_world returns a backup-API snapshot of the build database rather than the build database, so the digest of world_copy equals the original's"

requirements-completed: [RO-4, RA-1]

coverage:
  - id: D1
    description: "Runtime dependencies gain fastapi==0.163.1, uvicorn==0.54.0 and mcp==2.3.0 (exact, no extras); uv.lock gains exactly the 13 researched packages and no earlier version moves"
    requirement: RO-4
    verification:
      - kind: unit
        ref: "research/phase1/tests/test_lock_diff.py#test_phase5_adds_exactly_the_thirteen_packages"
        status: pass
      - kind: unit
        ref: "research/phase1/tests/test_lock_diff.py#test_no_package_present_before_phase5_moved"
        status: pass
      - kind: unit
        ref: "research/phase2/tests/test_stack_phase3.py#test_pyproject_runtime_dependencies_are_the_phase5_list"
        status: pass
      - kind: other
        ref: "uv lock --check"
        status: pass
    human_judgment: false
  - id: D2
    description: "A collected tests/service test answers a FastAPI request and an MCP tool call (in-process and over Streamable HTTP, both protocol eras) offline"
    requirement: RA-1
    verification:
      - kind: integration
        ref: "tests/service/test_svc_phase5_scaffold.py#test_mcp_http_call_answers_in_both_protocol_eras"
        status: pass
      - kind: integration
        ref: "tests/service/test_svc_phase5_scaffold.py#test_rest_call_answers_with_status_document_and_headers"
        status: pass
    human_judgment: false
  - id: D3
    description: "svc_worlds builds once per session the store of backfill finals 2026-07 to 2026-09 and live flash 2026-10, nowcast 2026-11 and preliminary 2026-10"
    requirement: RA-1
    verification:
      - kind: integration
        ref: "tests/service/test_svc_phase5_scaffold.py#test_the_combined_world_holds_the_backfill_finals_and_the_live_prints"
        status: pass
      - kind: integration
        ref: "tests/service/test_svc_phase5_scaffold.py#test_a_world_copy_has_the_digest_of_the_original_and_the_original_stays_unchanged"
        status: pass
    human_judgment: false
  - id: D4
    description: "DECISIONS Phase 5 section K140 to K155 with its own lint and a frozen hash of K1 to K139; rows additions only"
    requirement: RA-1
    verification:
      - kind: unit
        ref: "tests/service/test_svc_decisions_p5.py#test_text_above_the_heading_is_byte_identical"
        status: pass
      - kind: unit
        ref: "tests/service/test_svc_decisions_p5.py#test_the_real_rows_pass_every_row_check"
        status: pass
    human_judgment: false
  - id: D5
    description: "Guards amended minimally with teeth: D8 scan widened to packaging files and SVG; only src/gli/mcp_server.py may import mcp; core imports no web framework"
    requirement: RA-1
    verification:
      - kind: unit
        ref: "tests/service/test_svc_guards.py#test_planted_mcp_import_outside_the_mcp_module_is_reported"
        status: pass
      - kind: unit
        ref: "tests/service/test_svc_guards.py#test_planted_web_import_in_core_is_reported"
        status: pass
    human_judgment: false
  - id: D6
    description: "The owner's approval of the K140 to K155 wording (the research defaults K146 to K154 are research recommendations, K149 is marked for the owner to review at G4)"
    verification: []
    human_judgment: true
    rationale: "The defaults are choices, not findings; the owner reviews them at G4 and nothing tests that they are the choices the owner wants."

duration: 15min
completed: 2026-11-25
status: complete
---

# Phase 5 Plan 01: Scaffold Summary

**fastapi 0.163.1, uvicorn 0.54.0 and mcp 2.3.0 locked with exact pins (13 packages added, none moved), the Phase 5 DECISIONS section K140 to K155 with its own lint, amended guards, and the shared world store and three-surface test helpers every later Phase 5 plan uses.**

## Performance

- **Duration:** about 15 min
- **Started:** 2026-11-25T17:27Z
- **Completed:** 2026-11-25T17:42Z
- **Tasks:** 3 (one tracer, two auto)
- **Files modified:** 11 (4 created, 7 modified)

## Accomplishments

- `uv lock` added exactly the 13 packages the research measured (annotated-doc 0.0.7, click 8.5.1, cryptography 50.0.2, fastapi 0.163.1, mcp 2.3.0, mcp-types 2.3.0, opentelemetry-api 1.45.2, pyjwt 2.15.1, python-multipart 0.0.34, pywin32 312, sse-starlette 3.7.1, starlette 1.10.0, uvicorn 0.54.0); the lock holds 88 packages, and a before/after comparison of all 75 earlier name and version pairs showed no change. pywin32 is reached only through a `sys_platform == 'win32'` marker on `mcp`, and a test pins that.
- The lock-diff test now carries `PRE_PHASE5` (75 pairs) and `PHASE5` (13 pairs) and three new tests; the stack test expects the eight-entry runtime list in order with no extras; both the earlier tests keep their intent.
- DECISIONS gained the heading "GSD Phase 5 (brief phase 4) interfaces and packaging" and rows K140 to K155. `git diff --numstat` shows 23 additions and 0 deletions; the SHA-256 of the text above the heading equals the hash of the file at bed97b0 (`09dfb5e0...e3e2`), pinned in the new lint.
- Guards: the D8 scan covers SVG, YAML and shell text and the packaging paths; three D10 guards (mcp imports only in `src/gli/mcp_server.py`, no web framework in `src/gli/core`, no `src/gli/mcp.py` or `src/gli/mcp/`), each with planted tests.
- `svc_worlds.combined_world` builds the shared store once per session in about 8 seconds (finals 2026-07 to 2026-09 from backfill, live flash 2026-10 and nowcast 2026-11 from the forced run at 2026-11-24T15:00Z, live preliminary 2026-10 from the no-fetch run at 2026-12-08T14:00Z; run table backfill, run, run all `ok`). `svc_surfaces` calls one operation through the CLI, the REST `TestClient` and MCP over `httpx2.ASGITransport` (both protocol eras) or in process.

## Task Commits

1. **Task 1: Tracer, the three pins lock to exactly 13 new packages and a collected test answers a REST and an MCP call offline** - `ba2c90c` (feat)
2. **Task 2: Guard amendments, the Phase 5 DECISIONS section from K140 and its lint** - `9ebbafa` (feat)
3. **Task 3: svc_worlds and svc_surfaces** - `c8f1cb0` (test)

**Plan metadata:** the commit holding this SUMMARY (docs).

## Verify results

- `uv lock --check`: `Resolved 88 packages in 1ms`, exit 0.
- Task 1 command (`pytest -q research/phase1/tests/test_lock_diff.py research/phase2/tests/test_stack_phase3.py tests/service/test_svc_phase5_scaffold.py`): `19 passed in 13.97s` (tracer commit state).
- Task 2 command (decisions lints, guards, the three earlier DECISIONS lints): `191 passed in 1.28s`; `scrub_check.py --tokens-only docs/DECISIONS.md`: `1 files scanned, 0 hits`.
- Task 3: `pytest -q tests/service/test_svc_phase5_scaffold.py`: `17 passed in 8.34s`.
- `uv run --group research pytest -q -m "not slow"`: `2537 passed, 2 skipped, 19 deselected in 313.13s (0:05:13)`.
- Scrubs: `scrub_check.py`: `scrub check: 1008 files scanned, 0 hits`; `--tokens-only src/gli`: `98 files scanned, 0 hits`; `tests/fixtures_service`: `7 files scanned, 0 hits`.
- Acceptance greps: `name = ` count 88; `mcp==2.3.0` 1; `PHASE5` 10 (at least 3); `..._phase5_list` 1; `GSD Phase 5 (brief phase 4) interfaces and packaging` 1; `^| K155 |` 1; `find_mcp_imports_outside_the_mcp_module` 5 (at least 2); planted scope test 1; `git diff --numstat bed97b0 -- docs/DECISIONS.md` `23 0`; frozen paths diff empty; `def combined_world` 1; `def mcp_http_call` 1; `git rev-parse origin/main` 42d23f97ab618cc80be46d446cf5d0dd71bda595.

## Files Created/Modified

- `pyproject.toml`, `uv.lock` - three exact runtime pins and the 13-package lock addition
- `research/phase1/tests/test_lock_diff.py` - `PRE_PHASE5`, `PHASE5`, `_phase5_names`, three new tests, runtime-dependency test renamed and extended
- `research/phase2/tests/test_stack_phase3.py` - `test_pyproject_runtime_dependencies_are_the_phase5_list`; the "nowhere in the file" check for fastapi, mcp and uvicorn became "nowhere in the research group"
- `tests/service/test_svc_decisions.py` - one docstring sentence and the planted Phase 5 scope test
- `tests/service/test_svc_guards.py` - D8 scope (suffixes, packaging paths) and the three D10 guards with planted tests
- `docs/DECISIONS.md` - Phase 5 heading and K140 to K155 (additions only)
- `tests/service/test_svc_decisions_p5.py` - the Phase 5 lint with the frozen hash
- `tests/service/svc_worlds.py`, `tests/service/svc_surfaces.py` - shared helpers
- `tests/service/test_svc_phase5_scaffold.py` - tracer and helper tests

## Decisions Made

- Followed the plan's row text for K140 to K155. The plan gave K145 as "twelve SUS flags" without saying which one of the 13 was unchecked; the research table shows pywin32 was not audited (only Windows installs would fetch it), so K145 says "twelve of the 13" and names pywin32.
- K155 is written as the plan specifies, including the explicit DEPARTURE sentence and the owner's "Live prints only" ruling.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] `world_copy` could not give a byte-identical file from the build database**
- **Found during:** Task 3 (the world-copy digest test)
- **Issue:** the plan wants `world_copy` (the sqlite backup API through `svc_stores.copy_store`) to give a file whose digest equals the original's, but a backup of the WAL-mode build database differs from it byte for byte.
- **Fix:** `combined_world` returns `copy_store(build_db, world.db)`, a backup-API snapshot of the build database, so `world_copy` (the same call on the snapshot) reproduces its bytes exactly; the WAL-mode build database is never handed to tests.
- **Files modified:** `tests/service/svc_worlds.py`
- **Verification:** `test_a_world_copy_has_the_digest_of_the_original_and_the_original_stays_unchanged` passes.
- **Committed in:** `c8f1cb0`

**2. [Rule 1 - Bug] One MCP session manager per app in the three-rendering test**
- **Found during:** Task 3
- **Issue:** `StreamableHTTPSessionManager.run()` can be entered once per instance (research Pattern 2 says so); the draft test reused one app for the REST client and the MCP client.
- **Fix:** the test builds a fresh minimal app for each client.
- **Files modified:** `tests/service/test_svc_phase5_scaffold.py`
- **Committed in:** `c8f1cb0`

---

**Total deviations:** 2 auto-fixed (both Rule 1, in new test code).
**Impact on plan:** none on scope; no behaviour of `src/gli` changed. Neither deviation touches a frozen path.

## Authentication Gates

None.

## Issues Encountered

- The task `<automated>` and `<acceptance_criteria>` commands cite `bed97b0` as the planning HEAD; the worktree base is `1e5a123`, a descendant that only adds planning documents, and `bed97b0` is in its history, so every `git diff bed97b0` check was run as written.
- No package install failed; the package-legitimacy checkpoint was not needed (K145, lock-diff test in place of a human checkpoint under K7).

## Known Stubs

None. No stub, placeholder, skipped test or unrun verify was left behind.

## Threat Flags

None. The plan adds no network endpoint, auth path or file-access pattern to `src`; the helpers use in-process transports under the socket guard (T-5-03).

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- Wave 2 plans can import `svc_worlds` (`combined_world`, `world_copy`, `empty_store`, `recorded_transport`, `RUN1_AT`, `RUN2_AT`, `WORLD_BACKFILL`, `WORLD_LIVE`, `print_set`) and `svc_surfaces` (`cli_call`, `cli_json`, `rest_client`, `rest_call`, `mcp_http_call`, `mcp_http_tools`, `mcp_inprocess_call`, `canonical`, `same_json`, `ToolOutcome`).
- Contract for later plans: only `src/gli/mcp_server.py` may import `mcp`; DECISIONS rows from K156 are written only by plan 05-16. The 05-16 plan must keep the Phase 5 block's ids consecutive from K140 (the new lint checks it).
- Nothing was pushed or merged; `origin/main` is still 42d23f97ab618cc80be46d446cf5d0dd71bda595.

## Self-Check: PASSED

All four created test files exist; commits `ba2c90c`, `9ebbafa` and `c8f1cb0` are in the branch history.

---
*Phase: 05-interfaces-and-packaging-brief-phase-4*
*Completed: 2026-11-25*
