---
phase: 05-interfaces-and-packaging-brief-phase-4
plan: 14
subsystem: serve
tags: [serve, uvicorn, scheduler-wiring, mcp-stdio, mcp-smoke, sqlite-floor, notifications, d-01, d-07, d-08]
status: complete

requires:
  - phase: 05-interfaces-and-packaging-brief-phase-4
    provides: "api.build_app with a duck-typed scheduler (05-02, 05-11), Scheduler (05-05), webhook notify hooks (05-04, 05-12), mcp_server.build_server(require_token) (05-09), Ops(after_run) (05-02), the twelve-verb CLI (05-13)"
provides:
  - "gli serve: uvicorn programmatically, one worker, 127.0.0.1:8080 by default, no access log, redacting stderr handler, in-process scheduler unless --no-scheduler, SQLite floor assertion and store creation under the single-run lock at start-up"
  - "gli mcp: MCP over stdio with the same eight tools, no token, nothing on stdout, read-only store handling"
  - "failure, heartbeat and monday_update notifications from the scheduler and from POST /v1/runs (and a failure notice for a run that raises on that route)"
  - "scripts/mcp_smoke.py: the MCP smoke over a Streamable HTTP URL or a stdio command, both protocol eras, reusable at G4"
  - "store.db.assert_sqlite_floor (public) and mcp_server.run_stdio"
affects: [05-15 (Dockerfile CMD and compose use gli serve --host 0.0.0.0), 05-16 (DECISIONS rows, real loopback and stdio proof from the command line, verb-list changes), G4 (mcp_smoke.py against the image on the host)]

actuals:
  tokens: 40000
  tasks: 3
  commits: 3

commits: 3
plan_head_before: edbd68dc58bc076161c8291c8ca5b812dcf73b7c
plan_head_after: af8805ff76ea675bc824088fb2fb6665604ebec9

tech-stack:
  added: []
  patterns:
    - "entry-point modules stay stdlib at import time; web libraries and the scheduler class are reached through functions (_run_server, _scheduler_class) so tests replace them and never bind a socket"
    - "one _Notices object owns the webhook hooks of a serve process: after_run for the scheduler and POST /v1/runs, a rate-limited scheduler fault notice, an unthrottled run-route fault notice"

key-files:
  created:
    - src/gli/serve.py
    - scripts/mcp_smoke.py
    - tests/service/test_svc_serve_cli.py
    - tests/service/test_svc_mcp_smoke.py
  modified:
    - src/gli/cli.py
    - src/gli/store/db.py
    - src/gli/mcp_server.py
    - tests/service/test_svc_phase_gate.py
    - tests/service/test_svc_cli.py
    - tests/service/test_svc_ops_cli.py

key-decisions:
  - "Scheduler failure notices are sent at most once per exception type per refetch interval (GLI_MIN_REFETCH_HOURS, default 6 h); a run that finishes clears the memory so the next fault after a recovery is announced at once. Plan 05-05 left the cadence to this plan; without it a persistent fault would notify on every 15-minute tick"
  - "A run that raises on POST /v1/runs sends one failure notice with the exception type only, as gli run does; busy and other GliError refusals send nothing. This is done by wrapping the privileged operation's handler in serve.py (Ops(operations=...)), so operations.py is untouched"
  - "gli mcp builds Ops(settings, ctx) with no after_run: gli_run over stdio runs run_once like gli run and needs no token (D-07), and the notification hooks belong to the long-lived serve process"
  - "gli serve writes one line to stderr (listening address and scheduler state) because the root logger sits at WARNING and uvicorn's own start-up line would be silent; stdout stays empty"
  - "--tick-minutes is bounded 1 to 1440, the same range GLI_TICK_MINUTES accepts"
  - "gli mcp with a missing store exits 1 with 'gli: no store at <path>' and never creates one; only serve creates the store"

requirements-completed: [RO-1, RA-1, RO-4]
---

# Phase 5 Plan 14: gli serve, gli mcp, MCP smoke on both transports Summary

`gli serve` and `gli mcp` exist and are tested offline, the notification hooks are wired into the scheduler and `POST /v1/runs`, and the MCP smoke passes over Streamable HTTP (both protocol eras) and over a real `python -m gli mcp` subprocess (both eras). The image-on-the-host half of the exit test is a G4 step and is not claimed.

## Accomplishments

- **`gli serve`** (`src/gli/serve.py`): `--host` (default `127.0.0.1`), `--port` (1 to 65535, default 8080), `--no-scheduler`, `--tick-minutes`. Start-up order: logging (one stderr handler on the root logger at WARNING, then `install_log_redaction`), settings (a `ConfigError` names the variable, exit 1), SQLite floor assertion (exit 1 with `gli: SQLite <have> is older than the required 3.51.3`; `GLI_ALLOW_OLD_SQLITE=1` lets it continue), then the store is created or migrated under `single_run_lock` with up to 30 attempts 2 s apart through `ctx.sleep` while the lock is held (after that: serve if the store file exists, else exit 4). Then `Ops` with the notification hooks, the scheduler (tick from `--tick-minutes` or settings), `api.build_app(ops, scheduler=...)` and `uvicorn.Config(..., workers=1, log_config=None, access_log=False, server_header=False, proxy_headers=False, lifespan="on")`.
- **`gli mcp`**: logging is configured before `mcp_server` is imported; missing store exits 1; `mcp_server.run_stdio(Ops(settings, ctx))` builds the server with `require_token=False` and runs stdio. Nothing is written to `ctx.stdout`.
- **Notifications**: `_Notices` gives the scheduler `notify` (events of a finished run) and `notify_fault` (rate limited, see decisions), gives `POST /v1/runs` the same `after_run`, and announces a run that raises on that route with a type-name-only failure notice. The runner's lock and idempotence behaviour and the `run` exit codes are unchanged (`runner.py` and `operations.py` untouched).
- **`store.db.assert_sqlite_floor`** is public (returns the version found).
- **`scripts/mcp_smoke.py`**: `async smoke(client, *, check_run, expected_latest)` returns problems; `main` takes `--url` or `--stdio -- COMMAND`, `--mode auto|legacy|both`, `--timeout`; prints `mcp smoke: ok (<transport>, <mode>)` and exits 0, else lists problems on stderr and exits 1. Checks: exactly the eight tools, instructions under 2,000 characters with the standing line, seven read-only tools and `gli_run` not, `gli_latest` and `gli_status` carry the standing line, `gli_run` without a token refused over HTTP (not called over stdio), `gli_latest` equal to `GET /v1/latest` (with `--url`). It never prints a URL, a token or a body.

## Task Commits

1. Task 1 (tracer): `9b52745` feat(05-14): gli serve boots the full app with the scheduler and the startup checks
2. Task 2: `1195526` feat(05-14): gli mcp over stdio, serve start-up, notification and scheduler wiring
3. Task 3: `af8805f` test(05-14): MCP smoke on Streamable HTTP and stdio in both protocol eras, and the reusable smoke script

Tracer gate (auto mode): after Task 1 the `<verify>` command was re-run end to end (152 passed, 1 skipped on the scoped files) before expanding: "Tracer verified end-to-end, expanding".

## Evidence (everything below was run in this worktree)

- Scoped: `uv run --group research pytest -q tests/service/test_svc_serve_cli.py` 40 passed; `tests/service/test_svc_mcp_smoke.py` 23 passed, none skipped; `tests/service/test_svc_guards.py` 49 passed.
- **Whole fast suite**: `uv run --group research pytest -q -m "not slow"` gave `3112 passed, 2 skipped, 19 deselected in 470.60s` (baseline 3,047 passed, 2 skipped, 19 deselected; +65 = 40 serve/mcp + 23 smoke + 2 parametrised phase-gate verb cases).
- Scrub: whole tree `scrub check: 1008 files scanned, 0 hits`; `--tokens-only src/gli`: `126 files scanned, 0 hits`; `tests/fixtures_service`: `10 files scanned, 0 hits`. The file counts differ from the wave-5 report (1013 and 180); this worktree is a fresh checkout without untracked or generated files, and I did not investigate further. Hit count is 0 in all three.
- Freeze: `git diff --stat edbd68d..HEAD` over `methodology`, `research/phase1/{preregistered.toml,liqindex,liqio,inputs,results,notebooks}`, `tests/golden`, `tests/oracle`, `docs`, `research/phase2`, `.planning/STATE.md`, `.planning/ROADMAP.md` is empty. The research freeze tests, lock-diff tests and the order test are part of the fast suite and passed.
- `ruff check` on the files this plan created or changed (`serve.py`, `mcp_server.py`, `scripts/mcp_smoke.py`, the new tests): all checks passed. `cli.py` has two pre-existing BLE001 findings (lines of the dispatcher's own catch-alls), not from this plan.

### MCP smoke timings (recorded by the smoke test, seconds, wall clock in this container)

| Transport | auto (2026-07-28) | legacy (2025-11-25) |
|-----------|-------------------|---------------------|
| Streamable HTTP, list tools (ASGI transport) | 0.01 | 0.02 |
| Streamable HTTP, calls (latest, run refused) | 0.07 | 0.03 |
| Streamable HTTP, smoke script | 0.24 | 0.24 |
| stdio subprocess, list and gli_latest | 0.99 | 0.90 |
| stdio subprocess, smoke script | 1.15 | 1.23 |
| `script.main(["--stdio", "--", ...])` both eras | 2.57 total | |

### Mutation checks (witnessed failures, then restored)

Removing the fault-notice interval check, passing `after_run=None`, not wrapping the run operation, skipping `assert_sqlite_floor`, and building the stdio server with `require_token=True` each made exactly the intended test fail.

## Deviations from Plan

### Auto-fixed / added

**1. [Rule 3 - Blocking] Verb-count assertion in `tests/service/test_svc_ops_cli.py`**
- **Found during:** Task 1
- **Issue:** `test_help_lists_the_twelve_verbs` asserts `len(cli.VERBS) == 12`; adding `serve` and `mcp` breaks it. This file is not in the plan's `files_modified` (the orchestrator named only `test_svc_cli.py` as the extra file).
- **Fix:** renamed to `test_help_lists_every_verb` and changed the count to 14 (13 after Task 1, 14 after Task 2).
- **Files modified:** tests/service/test_svc_ops_cli.py
- **Commit:** 9b52745, 1195526

**2. [Rule 2 - Missing critical functionality] Fault-notice rate limit and a failure notice for a run that raises on `POST /v1/runs`**
- **Found during:** Task 2
- **Issue:** plan 05-05 and the wave-4 note leave the cadence of the scheduler's fault notice to this plan (a persistent fault retries every tick, so a notice per tick); and `Ops.after_run` fires only for a run that returned, so a raising run on the HTTP route (which `gli run` does announce) would send nothing.
- **Fix:** `_Notices` in `serve.py` (see decisions). `operations.py` was not touched; the run operation's handler is wrapped through `Ops(operations=...)`.
- **Files modified:** src/gli/serve.py
- **Commit:** 1195526

**3. Test names** - the phase-gate test is `test_the_phase5_verbs_are_the_agreed_ones` as the plan says; `test_svc_cli.py`'s help test was renamed `test_help_lists_every_verb_and_returns_zero` (it said "twelve").

None of these is an owner decision; D-01 to D-09 were not reopened.

## Verbs lists changed (for the 05-16 DECISIONS rows)

- `tests/service/test_svc_phase_gate.py`: `test_the_twelve_verbs_are_the_agreed_ones` became `test_the_phase5_verbs_are_the_agreed_ones` and lists fourteen verbs (adds `mcp`, `serve`).
- `tests/service/test_svc_cli.py`: `VERB_NAMES` gains `serve`, `mcp` in dispatcher order (the test asserts `tuple(cli.VERBS) == VERB_NAMES`).
- `tests/service/test_svc_ops_cli.py`: count 12 to 14 (item 1 above).

## Known limitations and unverified items (reported honestly)

- **No real listener was started.** `uvicorn.Server.run` is replaced in the default tests; the socket guard is on. That a real `gli serve` answers `/healthz`, `/v1/latest` and `/mcp` over loopback and that `gli mcp` answers over real stdio from the command line is plan 05-16's proof. Streamable HTTP was proven through `httpx2.ASGITransport` against the exact app `serve_main` builds; stdio was proven through a real subprocess (pipes).
- **Red-first was witnessed only for Task 1** (`ImportError: cannot import name 'serve'` before the module existed). For Tasks 2 and 3 the implementation was written before the tests; the mutation checks above are the evidence that those tests can fail. The smoke script's own checks are shown to fail by the stand-in server cases, a command that is not an MCP server, and an unreachable URL.
- **Not exercised:** the `--url` path of `scripts/mcp_smoke.py` against a real HTTP server (only against the ASGI transport through `run_checks`, and an unreachable URL through `main`); the `GET /v1/latest` comparison inside `main` for `--url` (it needs a live origin; `run_checks` takes `expected_latest` and that is what the tests exercise); `docker run ... gli mcp` as the stdio command (G4).
- **Real SQLite floor in this container is 3.53.1** (above the floor); the below-floor path is exercised by monkeypatching `sqlite3.sqlite_version_info`.
- The stdio `gli_run` test creates one run row in a copy of the world store at the real clock with `fetch: false`; no network is used.
- `gli serve` does not install signal handling of its own: uvicorn's graceful shutdown stops the lifespan, which stops the scheduler and waits for a run in a worker thread (research Pattern 7 item 5; the compose `stop_grace_period` is plan 05-15's).

## Known Stubs

None. No placeholder values flow to any output.

## Threat Flags

None beyond the plan's register. T-5-46 (default `--host 127.0.0.1`, tested), T-5-47 (stderr handler with redaction, `log_config=None`, `access_log=False`; tests check a sentinel token and webhook secret never reach stderr), T-5-49 (`assert_sqlite_floor` runs before the store is touched; override only via `GLI_ALLOW_OLD_SQLITE=1`, tested) are mitigated; T-5-48 is accepted as planned (stdio `gli_run` needs no token, tested).

## Self-Check: PASSED

- Files exist: `src/gli/serve.py`, `scripts/mcp_smoke.py`, `tests/service/test_svc_serve_cli.py`, `tests/service/test_svc_mcp_smoke.py` (all FOUND).
- Commits `9b52745`, `1195526`, `af8805f` are ancestors of HEAD (verified with `git log`; `git rev-list --count edbd68d..HEAD` was 3 before this SUMMARY commit).
- STATE.md, ROADMAP.md, DECISIONS.md and all frozen paths are unchanged; nothing was pushed.
