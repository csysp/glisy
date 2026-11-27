---
phase: 05-interfaces-and-packaging-brief-phase-4
plan: 16
subsystem: phase-gate
tags: [phase-gate, exit-test, decisions, evidence, g4, d-01, d-02, d-09]

requires:
  - phase: 05-interfaces-and-packaging-brief-phase-4
    provides: plans 05-01 to 05-15 (operations layer, REST, MCP, CLI, scheduler, webhook, chart, packaging files, docs drafts)
provides:
  - tests/service/test_svc_phase5_gate.py (interface table on four surfaces, stored charts, guards, frozen trees, digest record)
  - docs/DECISIONS.md rows K156 to K167 (K167 is the open G4 owner items row)
  - PHASE5_TOPICS lint, last-row and no-decided checks in tests/service/test_svc_decisions_p5.py
  - the closed 05-VALIDATION.md map
  - the first half of the Phase 5 exit test, observed from the command line
affects: [phase-06-parallel-run]

actuals:
  tokens: 21000   # chars/4 over the files changed (about 84,000 characters, of which about 37,000 are the DECISIONS rows)
  tasks: 3        # tasks 1 to 3; task 4 (gate G4) belongs to the orchestrator and was not executed
  commits: 3      # measured: git rev-list --count abdffe5..HEAD before this SUMMARY commit
plan_head_before: abdffe5dcbe4f909da0400abcd7383845ab6dd21
plan_head_after: 84899d9c552c91400e27769029686b5e0cb69802

tech-stack:
  added: []
  patterns:
    - "the interface table held as data and compared with the registry, the OpenAPI paths, the MCP tool list and the CLI verbs, never with one another"

key-files:
  created:
    - tests/service/test_svc_phase5_gate.py
  modified:
    - docs/DECISIONS.md
    - tests/service/test_svc_decisions_p5.py
    - .planning/phases/05-interfaces-and-packaging-brief-phase-4/05-VALIDATION.md

key-decisions:
  - "K156 to K166 record Phase 5 as built, K167 lists every open owner item for G4; nothing the owner must decide is recorded as decided"
  - "The planned twelve rows K156 to K167 were kept (the plan's acceptance names K167 as the last row), so the extra items the orchestrator listed were folded into the rows they belong to rather than added as new rows"

requirements-completed: []

duration: about 2 sessions (usage limit reset between Task 1 and Task 2)
completed: 2026-11-27
status: complete
---

# Phase 5 Plan 16: Gate, exit-test first half, DECISIONS K156 to K167 Summary

**The MCP smoke test was observed passing from the command line on a real loopback `gli serve` (Streamable HTTP, both protocol eras) and on a real `gli mcp` process (stdio, both eras); the full gate is green; DECISIONS continues to K167 ending with the open G4 owner items; the image-on-a-host half of the exit test is NOT done and NOT claimed.**

G4 outcome: pending owner. Task 4 (the blocking-human checkpoint) was not executed, nothing was presented to the owner, and nothing was run on any host.

## Performance

- **Tasks:** 3 of 4 (Task 1 tracer, Tasks 2 and 3 auto); Task 4 is the orchestrator's.
- **Files:** 1 created, 3 modified.
- **Interpreter:** the repository environment `.venv` was created by uv on CPython 3.14.6 in this worktree; everything below ran on it unless stated. A second run of the fast service tests ran on CPython 3.13 in a scratch environment outside the repository.

## Task Commits

1. **Task 1 (tracer): the exit test's first half and the phase gate test** - `20e73eb` (test)
2. **Task 2: DECISIONS rows K156 to K167 and the Phase 5 topic lint** - `32ab9ee` (docs)
3. **Task 3: full gate and validation map** - `84899d9` (docs)

## Origin of main (D-09)

- At the start: `git rev-parse origin/main` = `42d23f97ab618cc80be46d446cf5d0dd71bda595`; `git rev-parse HEAD` = `abdffe5dcbe4f909da0400abcd7383845ab6dd21` (branch `worktree-agent-ab628e73a193f31c4`, base assertion passed).
- At the end: `git rev-parse origin/main` = `42d23f97ab618cc80be46d446cf5d0dd71bda595` (unchanged). Nothing was pushed, merged or opened as a pull request.

## Task 1 evidence: the exit test's first half (observed output, 2026-11-26, this build container)

Scratch store under the session scratchpad (outside the repository), scheduler off, no outbound network, no token. All commands ran in the worktree root under `uv run --group research`; the `UV_NATIVE_TLS` deprecation warning that uv prints is omitted.

1. Scratch store from recorded history:

```
$ gli backfill --policy latest --recorded-history <repo> --from 2026-07 --to 2026-09 --db <scratch>/gli.db --methodology methodology/gli-v1.0.toml --json
exit=0   (about 17 s)
{ "first_period": "2026-07", "last_period": "2026-09", "months_requested": 3, "not_computable": [],
  "origin": "backfill", "policy": "latest", "prints_existing": 0, "prints_stored": 3,
  "recorded_payloads": 59, "run_id": 1, "source_problems": [], ... }
```

2. Real server on loopback, started in the background (`gli serve --db <scratch>/gli.db --methodology methodology/gli-v1.0.toml --no-scheduler --port 18080`):

```
stderr: gli serve: listening on http://127.0.0.1:18080 (scheduler off)
$ curl -s http://127.0.0.1:18080/healthz      (answered on the first poll, within about 1 s)
{"ok":true,"scheduler":{"enabled":false},"disclaimer":"The index has not been shown to forecast returns."}
```

3. MCP smoke over Streamable HTTP against the live server:

```
$ python scripts/mcp_smoke.py --url http://127.0.0.1:18080/mcp --mode both
mcp smoke: ok (streamable-http, auto)
mcp smoke: ok (streamable-http, legacy)
exit=0
```

4. REST and the CLI on the same store (`curl -s http://127.0.0.1:18080/v1/latest` against `gli latest --json --db <scratch>/gli.db --methodology methodology/gli-v1.0.toml`, both exit 0): parsed JSON equality printed `parsed JSON equal: True`. The answer holds one print, kind final, display 29.7, band Tightening, origin backfill, regime basis "backfill finals (a back-test, not live official prints)". `GET /v1/freshness` and `GET /` also answered (the page: 200 `text/html; charset=utf-8`).

5. Foreign Host and a run without the token:

```
host-421: 421          (curl -H 'Host: evil.example' -X POST http://127.0.0.1:18080/mcp)
run-no-token-401: 401  (curl -X POST http://127.0.0.1:18080/v1/runs -H 'Content-Type: application/json' -d '{}')
HTTP/1.1 401 Unauthorized ... www-authenticate: Bearer ...
{"code":"unauthorized","message":"a valid bearer token is required","fields":[],"disclaimer":"The index has not been shown to forecast returns."}
```

6. Server stopped (SIGTERM to the `gli serve` process; `pgrep -af "gli serve"` printed nothing, exit 1; `curl http://127.0.0.1:18080/healthz` then gave `000`, curl exit 7, connection refused). Re-checked at the start of Task 2 after the usage-limit pause: no `gli serve` or `gli mcp` process was running and the port still refused connections.

7. MCP smoke over stdio against a real `gli mcp` subprocess on the same store:

```
$ python scripts/mcp_smoke.py --stdio --mode both -- <repo>/.venv/bin/python -m gli mcp --db <scratch>/gli.db --methodology <repo>/methodology/gli-v1.0.toml
mcp smoke: ok (stdio, auto)
mcp smoke: ok (stdio, legacy)
exit=0
```

The loopback bind was not refused, so the offline fallback was not needed. `git status --porcelain` listed only files of this plan after Task 1 (the scratch store, logs and the extra virtual environment are outside the repository; `.venv` is gitignored).

Task 1 gate test: `uv run --group research pytest -q tests/service/test_svc_phase5_gate.py tests/service/test_svc_mcp_smoke.py tests/service/test_svc_contract_surfaces.py tests/service/test_svc_schema_parity.py` gave `88 passed in 37.98s` (12 gate tests as first committed, 23 smoke, 41 contract, 12 parity). A mutation (one interface-table path changed in a throwaway copy of the test file) made exactly the registry and the REST-routes tests fail; the copy was removed. `ruff check` on the new test file: all checks passed. Acceptance: `grep -c PLANNING_COMMIT tests/service/test_svc_phase5_gate.py` printed 4.

## Task 2 evidence

- Rows K156 to K167 appended under the Phase 5 heading (K167 once: `grep -c '^| K167 |' docs/DECISIONS.md` printed 1). K1 to K155 are byte-identical (the K1 to K139 hash test passes; K140 to K155 were not touched).
- `uv run --group research pytest -q tests/service/test_svc_decisions_p5.py tests/service/test_svc_decisions.py research/phase2/tests/test_decisions_phase3.py research/phase1/tests/test_decisions_phase2.py research/phase0/tests/test_decisions_md.py tests/service/test_svc_phase5_gate.py`: `174 passed in 16.11s`; after one lint fix (`next(iter(...))`) the two Phase 5 files: `60 passed in 8.43s`.
- `scrub_check.py --tokens-only docs/DECISIONS.md`: `scrub check: 1 files scanned, 0 hits`, exit 0. `grep -c PHASE5_TOPICS tests/service/test_svc_decisions_p5.py` printed 2.
- Items verified against the SUMMARYs and the code before writing (greps of `DOCUMENT_FAMILY`, `GOLDEN_RENDERS`, the three verb-list test names, `run_stdio`, `assert_sqlite_floor`, the lazy `webhook` import in `run_main`, `stateless_http=True`, the 16 KiB and 64 KiB caps, the fault-notice interval in `serve.py`): all found as the SUMMARYs say. The digest was re-read from Docker Hub on 2026-11-26: `sha256:5862d971d1f0ae26b258cefa4e893556b1d3aba81bd2ff30888704ad378bab67`, `last_updated` 2026-11-12T05:08:10Z, amd64 and arm64 present, unchanged.

## Task 3 evidence: the full gate (CPython 3.14.6, `.venv`)

| Command | Exit | Summary line |
|---------|------|--------------|
| `uv lock --check` | 0 | `Resolved 88 packages in 1ms` |
| build command (`python -m compileall -q research/phase0 research/phase1 research/phase2 src`) | 0 | no output |
| `pytest -q -m "not slow"` (whole tree) | 0 (no failure in the summary line) | `3187 passed, 2 skipped, 19 deselected in 488.78s (0:08:08)` (baseline 3,155, +32 from this plan) |
| `pytest -q -m slow tests/service` | 0 | `1 passed, 1557 deselected in 118.46s` |
| `scrub_check.py` (whole tree) | 0 | `scrub check: 1018 files scanned, 0 hits` |
| `scrub_check.py --tokens-only src/gli` | 0 | `188 files scanned, 0 hits` |
| `scrub_check.py tests/fixtures_service` | 0 | `10 files scanned, 0 hits` |
| `scrub_check.py --tokens-only docs/DECISIONS.md docs/README.md docs/RUNBOOK.md docs/SKILL.md` | 0 | `4 files scanned, 0 hits` |
| `scrub_check.py --tokens-only .planning/phases/05-interfaces-and-packaging-brief-phase-4` | 0 | `38 files scanned, 0 hits` (before this SUMMARY was written; re-run result below) |
| `research/phase1/freeze.py --check` | 0 | `check: 0 difference(s)` |
| `research/phase2/freeze_returns.py --check` | 0 | `freeze check: 2 files identical to a fresh build (end month 2026-09)` |
| `research/phase2/freeze_returns.py --version 2 --check` | 0 | `freeze check: 2 files identical to a fresh build (end month 2026-09)` |
| `research/phase2/build_validation_doc.py --check` | 0 | no output (0 differences; the script prints nothing on success) |
| `pytest -q research/phase2/tests/test_protocol_order.py` | 0 | `33 passed in 3.83s` |
| `sha256sum methodology/gli-v1.0.toml` | - | `829b56937576071afc713c6fc68f87c470485a2ae78c8269cf56d068f3800f8c`, equal to the sidecar and to the value recorded in the plan |
| `git diff --stat bed97b0 -- <frozen paths>` | 0 | empty (methodology, tests/golden, tests/oracle, research/phase1 liqindex, liqio, inputs, results, notebooks, preregistered.toml, docs/PROTOTYPE.md, docs/VALIDATION.md, research/phase2 protocol.toml, v2, inputs) |
| `bash -n scripts/build-and-check.sh` | 0 | no output |
| `git rev-parse origin/main` | 0 | `42d23f97ab618cc80be46d446cf5d0dd71bda595` (equal to the start) |

D-01 second interpreter: `UV_PROJECT_ENVIRONMENT=<scratch>/venv313 uv run --python 3.13 --group research pytest -q -m "not slow" tests/service` (run on the Task 1 tree, before the DECISIONS rows were added; `.venv` was not touched): `1535 passed, 2 skipped, 1 deselected in 350.22s (0:05:50)`. The plan's wording expected `.venv` to be CPython 3.13 and the extra run to be 3.14; uv chose CPython 3.14.6 for `.venv` here, so the extra run was done on 3.13 instead. The slow test, the research-tree tests and the DECISIONS rows were not re-run on 3.13.

`05-VALIDATION.md`: 42 of the 43 task rows marked green (each file passed in the full fast suite; the slow suite, `uv lock --check`, `bash -n` and the scrubs also passed), 05-16-T4 and the three manual rows stay pending, Wave 0 ticked, frontmatter `status: complete`, `wave_0_complete: true`, `nyquist_compliant: true` (`grep -c 'nyquist_compliant: true'` printed 1). The "feedback latency under 120 s" sign-off box is left unticked because the whole suite takes about 8 minutes.

Observed, not caused by this plan: `ruff check src/gli` reports 22 findings (ISC004 6, BLE001 5, TRY004 2, I001 2 and singles) in `src/gli` files earlier plans wrote; this plan touched no `src/gli` file, the resume log recorded 6 after wave 4, and the count was not investigated or fixed (out of scope).

## Deviations from Plan

None to scope. Process notes:

**1. [Plan wording] Rows folded into the planned twelve.** The orchestrator's notes asked for rows covering the three verb-list changes, K149 owner review, K155 and the container bind reading, scheduler notice rate limiting, the `gli serve` stderr line, `gli mcp` without the after-run hook, the public `assert_sqlite_floor`, `run_stdio`, the lazy webhook import, history exit 3 and the unverified items. The plan's acceptance names K167 as the last row, so these were folded into K156 to K166 (K158 verbs, K159 bind, K160 import, K161 scheduler and serve, K163 history exit 3, K164 stdio and after-run, K166 unverified) and K149 and the owner review into K167. Every item is in a row; none begins with "Decided".

**2. [Plan ordering] The digest check moved to Task 2.** The plan says the Dockerfile digest is checked against DECISIONS "after Task 2"; that test was added to the gate test in the Task 2 commit so the Task 1 commit stayed green.

**3. [Environment] Extra interpreter.** See Task 3 evidence (3.13 as the extra run, 3.14.6 as `.venv`).

## Unverified and not done (reported, not claimed)

- NOT done, not claimed: the image build and run on the chosen host (the second half of the exit test), the SQLite check inside the image, the multi-arch build, Tailscale Serve, the OpenClaw registration and skill install, the live canary, the live ALFRED backfill, webhook delivery to a real receiver, the FRED key. Nothing was run on any host; `scripts/build-and-check.sh` was only syntax-checked.
- Unverified in tests (also in K166): explain's revision effect never non-zero in a test; the chart hover script not run in a browser; the BOJ parse failure in the combined world at the 2026-12-09 clock not investigated; handlers written before their tests for 05-10, 05-12 and parts of 05-13 and 05-14; no real FRED v1 response seen; the SQLite floor failure path only monkeypatched (container SQLite here 3.53.1).
- The scratch store, logs and the 3.13 environment live under the session scratchpad and are not part of the repository.

## Open owner items (K167)

Host, CPU architecture and memory; tailnet name for `GLI_ALLOWED_HOSTS` (A1); OpenClaw registration details (A2); webhook URL and auth mode; FRED key (K139) as an environment variable or file on the host; approval to run `scripts/build-and-check.sh`; review of K149 and the defaults K146 to K154 (K155 needs no review, owner ruling 2026-11-25); the container bind reading of K159; A5, A6, A7; K126, K128 and the other K138 items; the merge to main by the owner (D-09).

## Known Stubs

None. No placeholder value flows to any output.

## Threat Flags

None. The plan adds a test, documentation rows and a validation map; the loopback server was a build-container check and was stopped.

## G4 outcome: pending owner

Gate G4 (Task 4, `checkpoint:decision`, blocking-human) was not executed here and was not presented to the owner. The orchestrator presents it. The owner's reply is to be recorded by the orchestrator; no answer exists yet.

## Self-Check: PASSED

- FOUND: `tests/service/test_svc_phase5_gate.py`, `docs/DECISIONS.md` (K156 to K167), `tests/service/test_svc_decisions_p5.py`, `05-VALIDATION.md`.
- FOUND commits (ancestors of HEAD): `20e73eb`, `32ab9ee`, `84899d9`.
- `scrub_check.py --tokens-only` on the phase folder with this SUMMARY present: `39 files scanned, 0 hits`.
- `git rev-parse origin/main` still `42d23f97ab618cc80be46d446cf5d0dd71bda595`; no `gli serve` process running.
