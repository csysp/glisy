# Phase 5: Interfaces and packaging (brief phase 4) - Research

**Researched:** 2026-11-25
**Domain:** REST + MCP (Streamable HTTP and stdio) + CLI over one operations layer, chart page and deterministic SVG, outbound webhook, in-process scheduler, pinned multi-arch Alpine image
**Confidence:** HIGH for the MCP/FastAPI/uvicorn mechanics, the existing-code gap list, the image contents and the wheel matrix (all run or read this session); MEDIUM for the Host header Tailscale Serve forwards and for OpenClaw's client behaviour (both unreachable from this session, G4 items)

Method note: every behavioural claim marked `[VERIFIED: ran ...]` was run in scratch environments under `/tmp/claude-0/-home-user-glisy/e8fd2fbd-8e73-5204-9ec2-62b566551c49/scratchpad/` (`mcpvenv` on Python 3.13.18, `venv312` on 3.12.13, `venv314` on 3.14.6, `projcopy` and `dfcopy` project copies). No repo file other than this one was touched; `git status` was clean after the spikes. Identifiers in skeletons that are not quoted from the repo (module names, env var names, event names beyond D-03) are proposals within Claude's Discretion, not claims about existing code.

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions

- **D-01:** Base image is `python:3.14-alpine3.24`, pinned by index digest (re-read and pin the digest when the Dockerfile is written; tags move weekly). Multi-arch: x86-64 and ARM64. System SQLite must be at least 3.51.3 (Alpine 3.24 ships 3.53.x per research; unverified until run inside the image). The version is asserted at image build and at service startup (the store already refuses a SQLite older than the floor). `requires-python` stays `>=3.12`; CI-style checks should run on 3.13 and 3.14 where available (Python 3.14 is not available in this build container). Reversibility: costly.
- **D-02:** The image is NOT built or run in this build container (a Docker client exists, but there is no Docker daemon and no rootless builder). Now: write the Dockerfile and a build-and-check script, and test everything static (pinned digest, locked dependencies, no secrets in the image, non-root user, localhost bind, SQLite assertion code path, `uv sync --frozen --no-dev` excluding the research group). At G4, on the host the owner chooses, run the real build, the SQLite assertion inside the image and the MCP smoke test. The "image runs on the chosen host" half of the exit test is not marked passed until then.
- **D-03:** One outbound webhook, generic JSON POST: event types `monday_update`, `failure` and `heartbeat`; body carries the event type, period, status (nowcast/flash/preliminary/final), score, band, degraded flag with stale inputs, freshness, the standing line (D12, read from the in-force disclaimer) and a timestamp; an optional bearer or HMAC header from a secret read only from environment or a mounted file (never logged, never in the repo). The target URL is supplied by the owner (brief section 11) before G4; until then the sender is built and proven against a fake receiver (`httpx2.MockTransport`) only. No outbound call is made in default tests.
- **D-04:** Dead-man alert = heartbeat plus outside watcher. Each successful run sends a `heartbeat` event, a failed run sends a `failure` notice, and the receiver, or a host cron / OpenClaw automation polling `/v1/freshness`, alerts when heartbeats stop for N days (default 5, configurable). This goes slightly beyond the "in-process scheduler" wording of RO-1/RO-2 because a dead process cannot alert about itself. The success criterion's "dead-man alert fires when runs stop" is proven by a test in which runs stop (fake clock; the freshness endpoint reports the overdue condition and the heartbeat is absent).
- **D-05:** Runtime dependencies added: `fastapi` (not `fastapi[standard]`), plain `uvicorn` (one worker), and the official `mcp` SDK pinned exactly (`mcp==2.3.0`, kept in ONE module per D10) with exact pins for the others too; the lock is committed and the lock-diff test proves exactly which packages were added. `fastapi[standard]` extras, scipy and statsmodels stay out. Python only (D2).
- **D-06:** One operations layer shared by REST, MCP and CLI (D10), with pydantic models as the single source of the OpenAPI document and the MCP tool schemas (RA-2); a schema-parity test fails if they drift; a three-surface contract test proves the eight operations return the same names and JSON. Every response carries the D12 line. Errors distinguish "no print yet for this period" from a fault.
- **D-07:** The bearer token for the one privileged operation (`POST /v1/runs`, `gli_run`) is read only from the environment variable `GLI_RUN_TOKEN` or a mounted file (a masked `Secret`, same discipline as the FRED key), checked with a constant-time compare, 401 without it, never logged or stored; reads need no token on the tailnet (D11). MCP over Streamable HTTP uses the same token for `gli_run`; stdio MCP is local and has none. A leak test with a sentinel token is required. Reversibility: costly.
- **D-08:** `gli serve` runs an in-process scheduler by default (`--no-scheduler` turns it off). It ticks every 15 minutes (configurable) and asks the Phase 4 planner what is due (Nowcast weekly, Flash first Monday of M+1, Preliminary when the last input arrives, Final one cycle later), catches up after downtime on boot, and relies on idempotence plus the single-run lock (second concurrent run refused, exit 4) so an external `gli run` from host cron or an OpenClaw automation is always safe. Real time zones via `zoneinfo`/`tzdata` (America/New_York, Europe/Berlin).
- **D-09:** Work stays on `claude/admiring-meitner-yupx2k`; nothing is pushed to or merged into `main` and no PR is opened by the agent (the owner merges). The FRED key, host, architecture, Tailscale/OpenClaw details and webhook URL are owner inputs due at or before G4.
- **Settled earlier and carried forward (not reopened):** D1 to D12 of the brief: first-party core, Python, one container / one process / one SQLite file in WAL mode, localhost bind with Tailscale Serve for the tailnet address, static bearer token on the one privileged operation, MCP lives in one module, the standing line on every response, "synthetic dollar index" naming (never the forbidden short names, D8). MCP targets the 2026-07-28 spec revision and also serves the prior revision from the same server; read-only tools for ordinary agents, an approval prompt on `gli_run`, server instructions under OpenClaw's 2,000-character cap, a small SKILL.md naming `gli latest --json` as the CLI fallback (OpenClaw registration is a G4 step). Phase 4 rulings: fallback opt-outs accepted (K133, K134); FRED key added before G4 for the one live backfill and the canary (K139); `fredgraph.csv` route stays off for live runs (K128); the Phase 4 records K113 to K139 are binding.

### Claude's Discretion

Operation and model names within the interface table, module layout under `src/gli`, endpoint details (`/v1` paths in the table), pagination and `asof` parameter handling, the chart page's layout (a single server-rendered page with inline SVG and a few lines of vanilla JS calling `/v1/history`, no CDN), the deterministic per-print SVG generator, tick-loop internals, heartbeat cadence, retry and backoff for the webhook, the Dockerfile structure (multi-stage, non-root, healthcheck) and build script, README/runbook drafts containing only commands that exist. Research spikes: `mcp` 2.x mounting under FastAPI, lifespan, the Host-header allow-list for the Tailscale hostname, structured output against the pinned version; verification approach for image SQLite.

### Deferred Ideas (OUT OF SCOPE)

- Real image build and run, Tailscale Serve, OpenClaw `openclaw mcp add` registration and SKILL.md installation: G4, on the owner's chosen host.
- Live ALFRED backfill, opt-in canary, real FRED v1 fixture: need the FRED key (before G4).
- Phase 6 items: README/runbook finalisation (RQ-2), three-month parallel run, weekly canary.
- Band-trigger v1.1 candidate: parked until after the parallel run (K100).
- Open owner items carried (K138): PBOC 2011 to 2014 tables, China M2 single-source review, akshare host, K29 publisher obligations at release, K26.
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| RA-1 | The eight operations in the report's interface table are available with the same names and JSON across REST, MCP and CLI | Gap table (section "What exists"), ops registry pattern, dynamic-signature MCP tools, contract test (Validation Architecture) |
| RA-2 | OpenAPI and MCP tool schemas are generated from the same data models | Verified: MCP input schema equals `Model.model_json_schema()` (titles aside); output schema equals the model schema; FastAPI components equal it after `$ref` rewrite; parity normaliser spec |
| RA-3 | One embedded HTML chart page, a stored SVG per official print, one outbound webhook for the Monday update and failure alerts | SVG spike (deterministic on 3.12/3.13/3.14), `result_json` extra as the storage place (no schema change), webhook design, chart page CSP |
| RO-1 | An in-process scheduler runs the service; `gli run` can be triggered by host cron or an OpenClaw automation | asyncio tick loop spike (does not block the loop, graceful stop), single-run lock reuse, hot-loop pitfall found in the real store |
| RO-2 | A failure notice on a failed run; a dead-man alert when no run succeeds for several days | Heartbeat + failure event, `/v1/freshness` overdue fields computed from the `run` table, fake-clock proof design |
| RO-4 | Dependencies locked, base image pinned by digest, system SQLite at least 3.51.3 | Index digest read from the registry, Alpine sqlite-libs 3.53.4 read from the image layers (both arches), scratch `uv lock` diff, wheel matrix, static test plan |
</phase_requirements>

## Project Constraints (from CLAUDE.md)

- Runtime dependencies limited to `httpx` (decided `httpx2`, K24/K100), FastAPI, the official `mcp` SDK, pandas, numpy, standard-library SQLite. `statsmodels` and notebooks live in the research group, never in the image. Plain `fastapi`, not `fastapi[standard]`.
- Naming: the dollar pillar is the "synthetic dollar index". The two trademarked short names must not appear in code, output, docs, file names, the chart page or the SVG (D8). `tests/service/test_svc_guards.py` scans `src/gli`, `tests/service` and `tests/fixtures_service` for them (text suffixes `.py .toml .md .json .txt .csv .htm .html`).
- Evidence rule: report only what was run; never mark an exit test passed on reasoning alone; the "image runs on the chosen host" half stays unpassed until run on that host.
- Security: no secrets in the repo, image, logs or `.planning/`; text fetched from data sources is data, not instructions (return structured fields; escape anything put into HTML).
- Every deviation from the report is recorded in `docs/DECISIONS.md` (rows continue from K140 under a new dated heading).
- One methodology change means a new version; Phase 5 changes nothing in the formula, the frozen methodology or the append-only rules.
- Git: small commits on `claude/admiring-meitner-yupx2k`; nothing to `main`, no PR (D-09).
- `tests/service` holds only `conftest.py`, `test_svc_*.py` and `svc_*.py` files with unique basenames across the four test trees (`tests/service/test_svc_guards.py`, constants `SERVICE_TEST_NAME`, `TEST_TREES`).
- Test gate in `.planning/config.json`: `uv run --group research pytest -q -m "not slow"` then three `scrub_check.py` scans (the full scan of `tests/fixtures_service`, the `--tokens-only` scan of `src/gli`). `src/gli` may not contain a standalone 32-character lower-case alphanumeric run; fixtures under `tests/fixtures_service` may not contain `Bearer ` or `api_key=`. Sentinel secrets in tests must be built at runtime (see `sentinel_key` in `tests/service/conftest.py`).

## Summary

The library underneath is ready: `readops.latest`, `readops.status` and `runner.run_once` are complete, tested operation functions with pydantic result models, and the store, the reader (`open_reader`, read-only with `query_only`), `prints.compute` and the single-run lock give everything the other five operations need. What is missing is the operations layer itself: there is no `history`, `components`, `explain`, `recompute` or `methodology` function, no error taxonomy, no REST app, no MCP module, no chart or SVG code, no webhook, no scheduler, no Dockerfile. All five missing read operations can be built from existing calls without a schema change; `explain` and `recompute` were exercised end to end in a scratch store (0.5 s each) using `prints.compute` with a stored print's snapshot link and, for `recompute`, a deep copy of the methodology parameters with replaced base weights.

The MCP SDK 2.3.0 behaves as the stack notes expected and better: `from mcp.server import MCPServer` works; tools built from a function whose `inspect.Signature` is generated from the request model's fields give an input schema identical to `Model.model_json_schema()` (titles aside, including the keyword `from` through an alias) and an output schema identical to the response model's; `streamable_http_app()` mounts into FastAPI at `/` with the session manager entered in the outer lifespan; the Host/Origin allow-list (`TransportSecuritySettings`) rejects a foreign Host with 421 on both the 2026-07-28 and the 2025-11-25 protocol paths; a bearer check for one tool works from `ctx.headers`; stdio works through a subprocess; and all of it runs offline under the repo's socket guard (Starlette `TestClient`, `httpx2.ASGITransport`, in-process `Client(server)`, stdio subprocess). Everything also ran on Python 3.12.13, 3.13.18 and 3.14.6, and `gli verify` on a Python 3.13 store reproduced 3 of 3 prints with 0 mismatches on 3.12 and 3.14.

For the image, the registry was reachable: the index digest of `python:3.14-alpine3.24` today is `sha256:5862d971d1f0ae26b258cefa4e893556b1d3aba81bd2ff30888704ad378bab67` (16 manifests, amd64 and arm64/v8 among them); the image layers show Alpine 3.24.4, `sqlite-libs 3.53.4-r0` on both architectures and a CPython 3.14 `_sqlite3` that dynamically links `libsqlite3.so.0`, so the floor of 3.51.3 is met by package metadata (running it stays a G4 step). The locked runtime closure has musllinux cp314 (or pure) wheels for x86-64 and aarch64 for every package, so `--no-build` works and no compiler is needed.

**Primary recommendation:** Build one `ops` layer (request/response pydantic models plus eight handler functions over a read-only connection) and project it three ways by loops over a registry: FastAPI routes with `response_model`, `MCPServer.add_tool` with model-derived signatures (one module imports `mcp`), argparse verbs through the existing lazy dispatcher. Store the per-print SVG inside the print's `result_json` via the existing `extra` mechanism (no schema change). Make the scheduler a thin asyncio loop that offloads the synchronous `run_once` with `asyncio.to_thread` and never re-attempts a due item it already failed this process. Pin `fastapi==0.163.1`, `uvicorn==0.54.0`, `mcp==2.3.0`; the scratch `uv lock` adds exactly 13 packages and changes no existing version.

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| The eight operations (read) | API / Backend (`ops` layer over `open_reader`) | Database / Storage (store reader, print rows) | Logic lives once; adapters are loops over a registry (D10). Reads use a read-only handle |
| `run` (privileged) | API / Backend (calls `runner.run_once` in a worker thread) | Database / Storage (writer inside the lock) | Only the runner writes; lock refuses a second run |
| Bearer check on `run` | API / Backend (REST dependency; MCP tool body via `ctx.headers`) | CDN / Static (Tailscale Serve terminates TLS; tailnet ACLs) | Serve does not authenticate callers; token is the second layer |
| Host-header / DNS-rebinding allow-list | API / Backend (`TransportSecuritySettings` on the MCP mount; own check for REST if added) | Tailscale Serve (supplies the tailnet Host) | Allow-list must name the tailnet hostname the owner supplies at G4 |
| Chart page and freshness table | Frontend Server (server-rendered HTML + inline SVG) | Browser (a few lines of vanilla JS calling `/v1/history`) | One page, no CDN, no frontend app |
| Per-print SVG | API / Backend (pure render function at print time) | Database / Storage (stored in the print's `result_json`) | Immutable with the print; deterministic so `verify` can re-render |
| Webhook sender | API / Backend (called after a run by the scheduler, `POST /v1/runs` handler and `gli run`) | External receiver | Never blocks or fails a run |
| Scheduler | API / Backend (asyncio task in the uvicorn lifespan) | Database / Storage (planner reads, runner writes) | Correctness comes from idempotence and the lock, not from ticks |
| Dead-man detection | Database / Storage (`run` table) read by `/v1/freshness` | External watcher (receiver or host cron) | A dead process cannot alert about itself (D-04) |
| Image, digest pin, SQLite floor | CDN / Static (build artefact) | Host (G4 run) | Static proofs now, runtime proofs at G4 |

## What exists in `src/gli` today (and the gaps)

Read this session: `cli.py`, `readops.py`, `runner.py`, `prints.py`, `config.py`, `disclaimer.py`, `lock.py`, `planner.py`, `redact.py`, `httpclient.py`, `methodology_io.py`, `store/{__init__,db,schema,reader,integrity}.py`, `core/modes.py` (compute_print and its result keys), `pipeline.py`.

| Operation | Exists | Function and JSON today | Gap |
|-----------|--------|-------------------------|-----|
| `latest` | yes | `readops.latest(conn, *, kind=None) -> LatestView`; verb `latest` with `--kind`, `--json` (`model_dump_json(indent=2)`). `LatestView{prints: list[PrintView], regime, message, disclaimer}` | `PrintView` does not carry the pillar values (`x`, `z`, `sub`, `Z`), `ages`, `carry_detail`, `fresh_units`, `yardstick_month`, although the report says every response is self-describing with "pillar sub-scores and z-space contributions". They are in `result_json` (verified keys: `Z ages asof_date band carried carry_detail degraded disclaimer display fallback_sources fresh_units fresh_weight_share inputs_hash kind label late partial planner_reason ref_period score service_kind stale sub variants weight_sensitive x yardstick yardstick_month z`). Decide: add a `pillars` list to `PrintView` additively, or give them to `components` only |
| `history` (+ `asof`) | **no** | Note: `src/gli/history.py` is the recorded-history seeder (`HistoryEntry`, `ingest_recorded`), not this operation; do not reuse that module name or the verb will import the wrong module | New function: select prints by `ref_period` range; for point-in-time, filter on a print timestamp column (see Open Question 2) |
| `components` | **no** | Data available: `result_json` (`x`, `z`, `sub`, `variants`, `ages`, `carry_detail`, `fresh_units`, `carried`, `partial`, `stale`) and `reader.print_series_rows(conn, print_id)` (16 digest rows official, 22 flash/nowcast: `series_id, n_rows, first_obs, last_obs, max_known_at, max_obs_id, series_digest, source_keys`) | New function; pillar weights and term structure from the methodology (`[weights] base`, `[pillars.x1..x3] terms`); contribution = weight x z |
| `explain` | **no** | Machinery verified: `prints.compute(conn, params, sha, kind=old.kind, ref_period=old.ref_period, spec=prints.spec_of(new_row))` recomputes the older period on the newer print's snapshot (0.51 s; revision effect 0.0 on a same-hwm backfill store, data effect -0.00766) | New function; semantics S15 in `.planning/research/ARCHITECTURE.md`: data effect = print(M) vs print(M-1) on the new snapshot; revision effect = print(M-1) on the new snapshot vs print(M-1) as stored; in z-space per pillar. A flash/nowcast may be "not computable at this snapshot" (`ValueError`), so the revision effect must be nullable with a reason |
| `recompute` | **no** | Verified: deep copy of `params`, replace `params["weights"]["base"]`, call `prints.compute(...)` with the stored print's `spec_of(row)` on an `open_reader` connection (0.50 s; base weights 0.5/0.3/0.2 on the 2026-09 print gave score 31.275, band Neutral vs stored 29.671 Tightening). `open_reader` sets `PRAGMA query_only=ON`, so "never stored" is enforced by the handle | New function and request model; weights validation (Security Domain) |
| `status` / `/v1/freshness` | yes | `readops.status(conn, params, *, now) -> StatusView{now, series[], last_run, live_from_period, next_due[], next_due_note, prints_by_origin, disclaimer}`; 0.26 s per call on a 62,828-observation store with a live marker (snapshot of the whole store inside the planner) | Dead-man fields are missing (last successful run, days since, overdue, threshold). `last_run` is the newest run of any status. `_params_for` is private to `readops` (the new layer needs it) |
| `methodology` | **no** | `methodology_io.load_methodology(path) -> (params, sha256, body)`, `prints.load_params(conn, sha)`, `readops._params_for(conn, path)`; parsed params are JSON-safe (`json.dumps` of the 16 top-level sections = 21,326 bytes; file 28,832 bytes) | New function: typed summary (version, sha256, weights, bands, window, series list) plus optional full `params` |
| `run` | library only | `runner.run_once(settings, *, ctx, force=False, fetch=True) -> RunReport`, raises `gli.lock.Busy`; `run_main` maps `RunReport.status` through `STATUS_EXIT`. `RunReport{run_id, status, started_at, finished_at, connectors, fallbacks_used, due, prints_stored, prints_existing, prints_failed, live_from_period, disclaimer}` | REST/MCP wrappers, token check, worker thread, notification after the run |

Other gaps:

- **No error taxonomy.** `readops.latest` raises `ValueError` for an unknown kind; a missing store is `FileNotFoundError` turned into `gli: no store at <path>` and exit 1 by `readops._open`. "No print yet" today is a normal answer (exit 0, `message="no print yet"`). Phase 5 needs one `GliError(code, message)` with codes (proposal) `no_print_yet`, `bad_request`, `unauthorized`, `busy`, `fault`, mapped per adapter.
- **Settings** (`config.Settings`, frozen pydantic model: `db_path, methodology_path, fred_key, fred_keyless_route, allow_old_sqlite, min_refetch_hours, pause_s`) has no run token, webhook URL or secret, allowed hosts, tick interval or dead-man days. The file-loader pattern to copy is `config._key_from_file` (regular file, size cap 256, ASCII, errors name the variable never the value).
- **SQLite floor.** `store/db.py:22`: `MIN_SQLITE = (3, 51, 3)`; `_check_sqlite_version(allow_below_floor)` is private and runs only in `open_writer`. For startup assertion in `gli serve` either call `open_writer` once under the lock at boot (also guarantees the store file exists for readers) or expose a public `assert_sqlite_floor()`.
- **Schema.** `store/schema.py:24`: `SCHEMA_VERSION = 1`; `db.migrate` refuses any store at a non-zero older version ("no migration from store schema version"), and `integrity.schema_problems` flags any object not in `schema.DDL`. A new table therefore needs a version bump, a migration and changes to the append-only test matrix (`assert set(CASES) == set(APPEND_ONLY)` in `tests/service/test_svc_store_append_only.py`). This is why the SVG should go into `result_json` (below).
- **CLI.** `cli.py:34-42`: `VERBS` holds `run, verify, backfill, override, latest, status, canary` as `verb -> (module, prefix)`; a verb module provides `<prefix>_arguments(parser)` and `<prefix>_main(args, ctx) -> int`; `--db`, `--methodology`, `--json` are added to every verb. Exit codes (`cli.py:27-31`): `EXIT_OK = 0`, `EXIT_FAULT = 1`, `EXIT_PARTIAL = 2`, `EXIT_BUSY = 4`, `EXIT_USAGE = 64`. The dispatcher picks the first argument equal to a verb name, so option values equal to a verb name (`--vs latest`) are safe only because the verb comes first. `gli latest --json` cold start measured 0.42 s.
- **Standing line.** `disclaimer.py:17`: `STANDING_LINE = "The index has not been shown to forecast returns."`; every existing view model carries `disclaimer: str = disclaimer.STANDING_LINE`.

## Standard Stack

### Core (added by this phase; D-05)

| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| fastapi | 0.163.1 (installed and run; the registry's latest is now 0.165.0, pin stays) | REST `/v1`, OpenAPI | Named in the brief; `Annotated[Model, Query()]` query models and `response_model` verified to emit the shared models |
| uvicorn | 0.54.0 (latest on PyPI today) | ASGI server, one worker, programmatic `uvicorn.Server` | Plain (no `[standard]`); required by `mcp` anyway |
| mcp | 2.3.0 (latest on PyPI today) | MCP tools, Streamable HTTP and stdio | Official SDK; import isolated in one module |

Resolved transitive set (scratch `uv lock` in a copy of the project, `uv 0.11.32`): `starlette 1.10.0`, `pydantic 2.14.4` (unchanged), `httpx2 2.16.2` (unchanged), `pydantic-core 2.50.5` (unchanged), `mcp-types 2.3.0`, `sse-starlette 3.7.1`, `pyjwt 2.15.1` (with `cryptography 50.0.2` through `pyjwt[crypto]`), `python-multipart 0.0.34`, `click 8.5.1`, `opentelemetry-api 1.45.2`, `annotated-doc 0.0.7`, `pywin32 312` (win32 only, never installed on Linux). **The lock gains exactly 13 packages and no existing package changes version or disappears** [VERIFIED: ran `uv lock` in `projcopy`, compared the two lock files with `tomllib`]. The 13: `annotated-doc, click, cryptography, fastapi, mcp, mcp-types, opentelemetry-api, pyjwt, python-multipart, pywin32, sse-starlette, starlette, uvicorn`.

`uv export --frozen --no-dev --no-hashes --no-emit-project` of that lock lists 35 runtime packages and none of `scipy, statsmodels, matplotlib, ipykernel, httpx, nbclient, pytest` (the `research` group is not default, so a plain `uv sync --frozen --no-dev` excludes it) [VERIFIED: ran].

### Supporting

| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| httpx2 | 2.16.2 (already pinned) | Webhook POST; test transports (`MockTransport`, `ASGITransport`) | Sender and offline tests |
| tzdata + zoneinfo | 2026.6 / stdlib | ET and CET dates | Already used by `planner.ET` |
| hmac, hashlib, html, string-built SVG | stdlib | Token compare, webhook signature, escaping, chart | No new dependency |

### Alternatives Considered

| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| `MCPServer.add_tool` with generated signatures | Low-level `mcp.server.Server` with `on_list_tools`/`on_call_tool` | Byte-exact schemas by construction, but you validate arguments, build `CallToolResult` and return types yourself; the high-level path already gave schema equality in the spike. Keep the low-level path as the fallback if a later 2.x minor changes `func_metadata` |
| Own 25-line ASGI body-size middleware for REST | `mcp.server.transport_security.RequestBodyLimitMiddleware` | The SDK class works, but importing it outside the MCP module breaks D10 |
| SVG in `result_json` | New append-only `print_chart` table (schema v2) | Cleaner separation, but needs `SCHEMA_VERSION = 2`, a v1 to v2 migration (none exists), changes to `APPEND_ONLY`, `_KEY_GROUPS`, the append-only test matrix and `integrity`; Phase 5 context says the schema's append-only rules are not changed |

**Installation (pyproject runtime list after Phase 5; existing entries unchanged):**
```bash
# dependencies = ["httpx2==2.16.2","numpy==2.5.5","pandas==3.1.1","pydantic>=2.12,<3","tzdata",
#                 "fastapi==0.163.1","uvicorn==0.54.0","mcp==2.3.0"]
uv lock          # NOT --upgrade; verified to move no existing version
uv sync --frozen --no-dev --no-install-project --no-build   # dependency wheels only
uv sync --frozen --no-dev --no-editable                     # then the project
```
`--no-build` plus `--no-install-project`, then a second sync for the project, ran clean on Python 3.14.6 in `dfcopy`; the project installs non-editable and ships its package data (`connectors/catalog.toml`, `history_manifest.toml`) [VERIFIED: ran, listed `site-packages/gli`]. `methodology/` is outside the package and must be copied into the image separately.

**Version verification:** `pip`/PyPI JSON read 2026-11-25: fastapi latest 0.165.0 (first upload 2018-12-08, 371 versions), uvicorn 0.54.0 (first upload 2017-06-05, 204 versions), mcp 2.3.0 (first upload 2024-11-20, 73 versions), uv 0.13.10 (2026-11-24; the local `uv --version` is 0.11.32).

## Package Legitimacy Audit

Ran `gsd-tools query package-legitimacy check --ecosystem pypi` on the three named packages and the nine new transitive ones.

| Package | Registry | Age (first upload) | Downloads | Source Repo | Verdict | Disposition |
|---------|----------|--------------------|-----------|-------------|---------|-------------|
| fastapi | PyPI | 2018-12 (371 versions) | not available from the seam | github.com/fastapi/fastapi | SUS (`too-new`, `unknown-downloads`) | Keep; see note |
| uvicorn | PyPI | 2017-06 (204 versions) | not available | github.com/Kludex/uvicorn | SUS (`unknown-downloads`) | Keep; see note |
| mcp | PyPI | 2024-11 (73 versions) | not available | modelcontextprotocol.io | SUS (`unknown-downloads`) | Keep; see note |
| mcp-types | PyPI | with mcp 2.x | not available | modelcontextprotocol.io | SUS (`unknown-downloads`) | Keep (pinned by `mcp` itself) |
| starlette | PyPI | long-standing | not available | github.com/Kludex/starlette | SUS (`unknown-downloads`) | Keep (FastAPI/mcp dependency) |
| sse-starlette | PyPI | long-standing | not available | github.com/sysid/sse-starlette | SUS (`too-new`, `unknown-downloads`) | Keep (mcp dependency) |
| pyjwt | PyPI | long-standing | not available | github.com/jpadilla/pyjwt | SUS (`unknown-downloads`) | Keep (mcp dependency) |
| cryptography | PyPI | long-standing | not available | none listed by the seam | SUS (`unknown-downloads`, `no-repository`) | Keep (pyjwt[crypto]) |
| python-multipart | PyPI | long-standing | not available | github.com/Kludex/python-multipart | SUS (`too-new`, `unknown-downloads`) | Keep (mcp dependency) |
| click | PyPI | long-standing | not available | github.com/pallets/click | SUS (`too-new`, `unknown-downloads`) | Keep (mcp dependency) |
| opentelemetry-api | PyPI | long-standing | not available | github.com/open-telemetry/opentelemetry-python | SUS (`too-new`, `unknown-downloads`) | Keep (mcp dependency) |
| annotated-doc | PyPI | recent | not available | github.com/fastapi/annotated-doc | SUS (`too-new`, `unknown-downloads`) | Keep (fastapi dependency) |

**Packages removed due to SLOP verdict:** none.
**Packages flagged SUS:** all twelve, but every reason is `unknown-downloads` (the seam has no PyPI download data) or `too-new`, which here means the latest release date is recent, not that the package is new (fastapi and uvicorn have 7 to 9 year histories and 200+ versions; verified from the PyPI JSON). No `postinstall` signal exists for PyPI wheels. The three top-level packages are named by the owner in the brief (D-05). The project's precedent for this exact situation is K7/D-31 (gates-only autonomy): an automated lock-diff test replaces a human install checkpoint. Recommendation to the planner: treat the lock-diff test (exactly these 13 added, no version moved, exact pins for the three) as the check; if the planner prefers the protocol's letter, add one `checkpoint:human-verify` before the dependency task. This is the planner's call, not decided here.

## Architecture Patterns

### System Architecture Diagram

```
                  tailnet client / OpenClaw / browser                 host cron / OpenClaw automation
                              |                                                    |
                   Tailscale Serve (TLS, tailnet name)  [G4]                       |  gli run  (flock)
                              |                                                    v
                 127.0.0.1:PORT (host)  --publish-->  0.0.0.0:8080 (container)   runner.run_once
                              |                                                    ^
        +---------------------v-----------------------------------+                |
        |  uvicorn (1 worker)  ->  FastAPI app                    |                |
        |   GET  /v1/latest|history|components|explain|freshness  |                |
        |        /methodology   POST /v1/recompute  POST /v1/runs |-- token ------+
        |   GET  /  (chart page)  /v1/prints/{id}/chart.svg  /healthz               |
        |   mount "/" -> MCP Streamable HTTP app at /mcp          |                |
        |        (Host allow-list, body cap, stateless, JSON)     |                |
        |   lifespan: session_manager.run() + scheduler task      |                |
        +----+--------------------------+-------------------------+                |
             |                          |                                          |
     ops layer (models + 8 handlers)    |  asyncio tick (15 min) -> planner.due? --+-> to_thread(run_once)
             |  open_reader (query_only)                                           |        |
             v                                                                     |        v
      SQLite (WAL) /data/gli.db  <-----------------------------------------------  +--  notify(report) -> webhook POST (retry, HMAC)
                                                                                           |
   stdio:  gli mcp  (subprocess, same ops, no token)   CLI: gli latest|history|... --json    v
                                                                                   external receiver / watcher (dead-man)
```

### Recommended Project Structure (names are proposals)

```
src/gli/
  errors.py          # GliError(code, message) + code -> HTTP / exit code tables
  models.py          # pydantic request + response models; Envelope fields (disclaimer); ErrorBody
  ops.py             # Ops(settings, ctx): 8 handlers returning models; registry of Operation(name, request, response, handler, privileged, rest)
  api.py             # build_app(ops, ...) FastAPI factory: loops over the registry; chart page; healthz; mounts MCP
  mcp_server.py      # ONLY file that imports `mcp`: build_server(ops, require_token), http_app(...), run_stdio(...)
  chart.py           # render_svg(points, standing) pure function; page HTML builder
  webhook.py         # event models, validate_url, sign, send with retry; notify_after_run(report, ...)
  scheduler.py       # Scheduler(tick, clock, run, notify) with tick() testable without sleeping
  serve.py           # verbs `serve` and `mcp` (lazy imports; uvicorn.Server with log_config=None)
  opscli.py          # verbs history, components, explain, recompute, methodology (<prefix>_arguments/_main)
Dockerfile  .dockerignore  compose.yaml  scripts/build-and-check.sh  scripts/mcp_smoke.py
tests/fixtures_service/svg/*.svg   # golden SVG files (not under tests/service, which may hold only svc_* and test_svc_* files)
```
Do not name a module `mcp.py` or reuse `history.py` (it exists).

### Pattern 1: One registry, three projections

**What:** `Operation(name, request_model, response_model, handler, privileged, rest=("GET","/v1/latest"))` for the eight operations; names `latest, history, components, explain, recompute, status, methodology, run`; tools `gli_<name>`; REST path for `status` is `/v1/freshness` (report interface table).
**When to use:** always; REST/MCP/CLI adapters contain no logic.
**Verified skeleton (MCP projection)** [VERIFIED: ran spike2/3/4/5/8 on mcp 2.3.0]:
```python
# Source: mcp 2.3.0 source (mcp/server/mcpserver/server.py, tools/base.py) and scratchpad/spike/spike3.py
import inspect
from typing import Annotated
from mcp.server import MCPServer
from mcp.server.mcpserver import Context
from mcp.server.mcpserver.exceptions import ToolError
from mcp_types import CallToolResult, TextContent, ToolAnnotations

def add_op(server, name, req_model, resp_model, handler, *, description, read_only, wants_ctx=False):
    params = []
    for fname, finfo in req_model.model_fields.items():          # fname is a valid identifier ("from_"),
        default = inspect.Parameter.empty if finfo.is_required() else finfo.default
        params.append(inspect.Parameter(fname, inspect.Parameter.KEYWORD_ONLY,
                      annotation=Annotated[finfo.annotation, finfo], default=default))  # alias "from" survives
    if wants_ctx:
        params.append(inspect.Parameter("ctx", inspect.Parameter.KEYWORD_ONLY, annotation=Context))
    def fn(**kw):                                                # sync: the SDK runs it in a worker thread
        ctx = kw.pop("ctx", None)
        return handler(req_model.model_validate(kw), ctx)        # one validation path, same as REST/CLI
    fn.__signature__ = inspect.Signature(params, return_annotation=resp_model)
    fn.__annotations__ = {p.name: p.annotation for p in params} | {"return": resp_model}
    fn.__name__ = name
    server.add_tool(fn, name=name, description=description,
                    annotations=ToolAnnotations(read_only_hint=read_only, idempotent_hint=read_only, open_world_hint=False))
```
Observed: input schema from this equals `Req.model_json_schema()` except the top-level `title` (`gli_historyArguments` vs `HistoryRequest`) and the SDK adds per-property `title` the same way pydantic does; constraints (`pattern`, `minimum`, `maximum`, `default`) and the alias `from` carry through. Output schema is exactly `Resp.model_json_schema()` (validation mode, `$defs`). A return of a model gives `structured_content` equal to `model_dump()`; a returned `CallToolResult(content=[TextContent(...)], structured_content=err, is_error=True)` passes through the client unchanged even though the tool declares a different output schema, so errors can carry the same `ErrorBody` JSON as REST. Raising `ToolError("...")` gives `is_error=True` with text `Error executing tool <name>: <message>`; raising any other exception gives the text `Error executing tool <name>` only and logs a stack trace server side (nothing from the exception reaches the client; the SDK source says so in `Tool.run`).

### Pattern 2: Mounting MCP Streamable HTTP into FastAPI

**Verified** [VERIFIED: ran spike3/spike4, four transport configurations x two protocol eras]:
```python
mcp_app = server.streamable_http_app(streamable_http_path="/mcp", stateless_http=True, json_response=True,
            max_request_body_size=64 * 1024,
            transport_security=TransportSecuritySettings(enable_dns_rebinding_protection=True,
                allowed_hosts=[...], allowed_origins=[]))
@contextlib.asynccontextmanager
async def lifespan(app):                    # the mounted sub-app's own lifespan is NOT run by FastAPI
    async with server.session_manager.run():   # may be entered once per server instance
        task = asyncio.create_task(scheduler.loop())
        try: yield
        finally: scheduler.stop.set(); await task
app = FastAPI(lifespan=lifespan, docs_url=None, redoc_url=None)
... add /v1 routes and "/" chart route first ...
app.mount("/", mcp_app)                     # last: only unmatched paths reach the MCP app; POST /mcp answers 200
```
- All four combinations (`stateless_http` x `json_response`) worked with a client in `mode="auto"` (negotiated `2026-07-28`) and `mode="legacy"` (negotiated `2025-11-25`), through `httpx2.ASGITransport` with the lifespan entered by `app.router.lifespan_context(app)`. Recommend `stateless_http=True, json_response=True`: no session table (default would be up to 10,000 sessions, 30 minute idle), plain JSON replies that survive proxies. The server must be built once per app: `session_manager.run()` raises on a second entry.
- `mcp.version`/`instructions` reach the client: `Client.instructions == 'GLI tools'` in the spike. Keep instructions below 2,000 characters (OpenClaw cap per the report) with a unit test on `len(instructions)`.
- Default host protection: with `transport_security=None` the SDK enables rebinding protection only if `host` is `127.0.0.1`/`localhost`/`::1` (allow-list `127.0.0.1:*`, `localhost:*`, `[::1]:*`); otherwise none. Pass explicit settings. A wrong Host answered `421 Invalid Host header` on both protocol eras (spike4: `evil host proto 2026-07-28 -> 421`, `2025-11-25 -> 421`). Wildcard form is `host:*`; an exact `host` entry matches only a Host header without a port. Tailscale Serve on 443 sends no port, so the allow-list needs the bare tailnet name, e.g. `gli.<tailnet>.ts.net` (and `127.0.0.1:*`, `localhost:*` for the health check and local use). **What Host header Tailscale Serve forwards is `[ASSUMED]` (tailscale.com is not reachable from this session); make the list an env var (`GLI_ALLOWED_HOSTS`) and verify at G4 with a request through the real hostname.**
- Tool body reads `ctx.headers` (a Starlette `Headers`, case-insensitive) on HTTP and `None` on stdio and in-process. Do not decide "local" by `headers is None` at request time: build two server instances, `require_token=True` for the HTTP mount and `False` for `gli mcp`, so a missing header on HTTP fails closed. A tool that raises `ToolError("unauthorized")` returned `isError: true` with `Error executing tool gli_run: unauthorized`; with the token it returned `{'ok': True}`.
- Logging: `MCPServer(...)` calls `logging.basicConfig(...)` at construction (stderr stream handler when `rich` is absent), so install our own root handler first and pass `log_level="WARNING"`; INFO logs print `Created new transport with session ID ...` and `HTTP Request: POST ...` lines. Add `install_log_redaction()` (`redact.py`) after configuring handlers.

### Pattern 3: stdio entry

`MCPServer.run("stdio")` (blocking, `anyio.run`) works; a raw `initialize` over stdin got a valid JSON-RPC result with `protocolVersion 2025-11-25`; a `Client(StdioServerParameters(command=sys.executable, args=["-I", script], env={}))` negotiated `2026-07-28` in auto mode and `2025-11-25` in legacy mode and called a structured tool [VERIFIED: ran]. Two subprocess starts took 2.3 s in total. The `gli mcp` verb must write nothing to stdout besides the protocol (`ctx.stdout` is not used; logs to stderr), and must open the store read-only (`open_reader`), never the writer.

### Pattern 4: REST routes from the same models

```python
# Source: scratchpad/spike/spike5.py, spike6.py (FastAPI 0.163.1, pydantic 2.14.4)
@app.get("/v1/history", response_model=HistoryOut, responses={404: {"model": ErrorBody}})
def history(req: Annotated[HistoryRequest, Query()]): ...
@app.post("/v1/recompute", response_model=RecomputeOut)
def recompute(req: RecomputeRequest): ...
```
Verified: a query model with an alias (`from_` aliased to `from`), `extra="forbid"`, `pattern`, `ge`/`le` works; a bad value gives 422 with `loc ['query','from']`; an unknown parameter gives 422 `extra_forbidden`. OpenAPI shows query parameters named `from`, `to`, `asof`, `limit` with the same constraint fragments as the MCP schema, and a `$ref` to `#/components/schemas/<Model>` for responses. FastAPI's default 422 body echoes the offending `input`; replace it with a handler returning `ErrorBody` (`code="bad_request"`, field names only). `docs_url=None, redoc_url=None` removes the CDN-loading docs pages (keep `/openapi.json`). Starlette's `TestClient` is an `httpx2.Client` subclass and works without `httpx` installed [VERIFIED: `TestClient.__mro__[1]` is `httpx2.Client`; the STACK.md "UNVERIFIED" note is resolved].

### Pattern 5: Schema parity test (RA-2)

For each operation, compare three renderings and fail on any difference after normalisation: (a) `Req.model_json_schema()`; (b) the MCP tool's `input_schema` from `list_tools()`; (c) the OpenAPI query parameters (GET) or `requestBody` schema (POST). Normaliser: drop `title` everywhere and top-level `description`, drop `default: null`, rewrite `#/components/schemas/X` to `#/$defs/X` (or inline refs), compare `properties`, `required` and each property schema. For responses compare `Resp.model_json_schema()`, the MCP `output_schema` and `openapi["components"]["schemas"][Resp]` after the same ref rewrite (observed identical bar the ref prefix). Also assert: tool names equal `gli_` + operation name; the eight names exactly; each REST path and method equals the report's table; the OpenAPI document contains no path outside `/v1`, `/openapi.json`, `/`, `/healthz`.

### Pattern 6: Three-surface contract test

For each operation and one fixture store with a fixed fake clock: CLI via `cli.main([...,"--json"], ctx=Context(stdout=io.StringIO(), now=clock.now))` (the established `run_cli` helper in `tests/service/svc_stores.py`), REST via `TestClient(app)`, MCP via `Client(server)` in-process (read `structured_content`). Assert `json.loads` equality of the three bodies and `json.dumps(sort_keys=True)` equality, and that each contains `disclaimer == disclaimer.STANDING_LINE`. For error cases (`no_print_yet`, `bad_request`) assert the same `ErrorBody` JSON and the documented status/exit mapping. Requires models without response aliases (REST serialises by alias; CLI `model_dump_json()` must be called with `by_alias=True` anyway as a guard).

### Pattern 7: Scheduler (D-08)

```python
# Source: scratchpad/spike/spike7.py (ran under real uvicorn in a thread)
class Scheduler:
    async def tick(self):                       # public, called directly by tests with a fake clock
        if self.busy: return
        self.busy = True
        try: await asyncio.to_thread(self.run)  # run_once opens its own sqlite connection inside the thread
        finally: self.busy = False
    async def loop(self):
        await self.tick()                       # catch-up on boot
        while not self.stop.is_set():
            with contextlib.suppress(asyncio.TimeoutError):
                await asyncio.wait_for(self.stop.wait(), self.tick_s)
            if self.stop.is_set(): break
            await self.tick()
```
Measured: a 1.5 s blocking job in the worker thread left `/ping` answering in 0.032 s; shutdown (`should_exit`) completed the lifespan; two ticks ran, each on a thread named `asyncio_0`. `runner.run_once` is synchronous, takes the flock itself and opens its own writer (`open_writer`) so each call is thread-confined; no connection is shared. Real findings for the design:

1. **Do not run on every tick.** `run_once` always creates a `run` row; ticking every 15 minutes would create 96 rows a day. The tick should first decide whether a run is useful using the read side only: run if some primary connector's last fetch is older than `settings.min_refetch_hours` (the runner's own `_recent` rule, default 6 h) or `planner.due(...)` returns an item not yet attempted by this process.
2. **Hot-loop trap, observed:** on the scratch store a real `gli run --no-fetch` reported `not computed nowcast 2026-11: the synthetic dollar index has too few days in 2026-11 at 2026-11-25 (nowcast); no print`, and `status` then still lists `nowcast` as due. A scheduler that runs "whenever the planner says something is due" would run every tick until the data arrives. Keep an in-memory set of `(kind, ref_period, asof_date)` attempted; re-run when the set of due items gains a new member or the refetch interval elapses.
3. Reading the planner state costs about 0.26 s (snapshot of 62,828 observations); fine at 15 minute ticks, wrong for a health check.
4. Catch-up on boot is the first `tick()`; the planner is level-triggered and never invents a past Monday print (`planner.py` docstring), so after downtime the first run stores only what is still owed.
5. Graceful shutdown: a `to_thread` job cannot be cancelled; uvicorn waits for it. The run holds the flock, and a kill mid-run leaves per-ingest transactions rolled back and the flock released by the kernel. Give the container a `stop_grace_period` (compose) of about 60 s and document that a SIGKILL during a run is safe but loses that run.
6. `--no-scheduler` skips creating the task; `/healthz` reports `scheduler: {"enabled": false}` and must stay healthy.
7. Fake clock: `Scheduler` takes `now`, `run` and `notify` callables and exposes `tick(now)`; tests advance `svc_support.FakeClock` and never sleep; one DST test (Monday 08:25 ET before and after the March and November changes) uses `planner.due` directly, as `tests/service/test_svc_planner.py` already does.

### Pattern 8: Webhook (D-03, D-04)

- **Sender:** a small `httpx2.Client` POST (not `PoliteClient`, which is GET only, https-only, port 443 only and allow-list based). Reuse `httpclient.RETRY_STATUS`, `ATTEMPTS = 3`, `wait_seconds(attempt, retry_after)` (backoff 2 s then 4 s, `Retry-After` capped at 60 s), `follow_redirects=False`, timeout 10 s, `install_log_redaction()`. Retry on timeouts, transport errors and 429/5xx; no retry on other 4xx; a failed delivery is logged as a code only and never fails or delays the run beyond the bounded retries (run in the worker thread after the report is stored).
- **Auth header (optional):** bearer (`Authorization: Bearer <secret>`) or HMAC-SHA256 of the raw body in `X-GLI-Signature: sha256=<hex>` with the timestamp included in the signed string (`<timestamp>.<body>`) and sent as `X-GLI-Timestamp`; secret read as a `Secret` from `GLI_WEBHOOK_SECRET` or `GLI_WEBHOOK_SECRET_FILE`; URL from `GLI_WEBHOOK_URL` or `_FILE` as a `Secret` (a webhook URL is often itself a secret, PITFALLS Security Mistakes). Names are proposals.
- **Events:** `monday_update` for each live print newly stored by a run (any of nowcast/flash/preliminary/final, since D-03's body carries the status; the planner may narrow it to nowcast/flash), `failure` for a run with status `failed` and a run with `partial` carrying `failure_codes`, `heartbeat` for each run that finished `ok`. Body (pydantic `WebhookEvent`): `event, event_id, sent_at, run_id, run_status, period, status, score, display, band, degraded, stale, carried, freshness (max_age_days, overdue), methodology_version, inputs_hash, disclaimer`. `event_id` = hash of event, run id, kind, period so receivers deduplicate (delivery is at-least-once, best effort, no outbox table, no schema change). Only structured fields; no upstream text (PITFALLS: fetched text must not be interpolated into alerts).
- **Where it is called:** after `run_once` in three places (scheduler, the `run` operation, `run_main`), through one `notify_after_run(report, settings, ctx)` that does nothing unless a URL is configured, so default tests make no call. `run_once` itself stays untouched.
- **Test:** `httpx2.MockTransport` receiver (`svc_support.scripted_transport` gives ordered responses and `.calls`); assert body fields, headers (HMAC recomputed in the test), retry sequence 503, 503, 200 with `FakeClock.sleep` recording 2 s and 4 s, no retry on 400, no redirect following, sentinel secret absent from logs and from the body.

### Pattern 9: Dead-man (D-04)

Compute from the store, not from memory: `last_success` = newest `run` row with `"trigger" = 'run'` and `status = 'ok'` (`run.status` takes `ok`, `partial`, `failed`, or NULL while unfinished; `trigger` takes `run`, `backfill`, `override`: DDL quoted in `store/schema.py`). `/v1/freshness` (the `StatusView`, extended additively) reports `last_success_at`, `days_since_success`, `deadman_days` (default 5, `GLI_DEADMAN_DAYS`), `overdue`. Edge cases to specify: no run at all (`overdue = false`, reason "no run yet"); never succeeded (measure from the first run's `started_at`; the schema comment mentions a `store_created_at` meta key but nothing writes it). Test with the fake clock: run ok on day 0 (one heartbeat recorded), advance 4 days with no runs (`overdue` false), advance to 6 days (`overdue` true, no new heartbeat in the recorded calls), run again (`overdue` false). Whether a `partial` run counts as success is Open Question 4.

### Pattern 10: Chart page and SVG (RA-3)

- **SVG:** pure `render_svg(points, standing_line) -> str`, built from string pieces with fixed-precision formatting (`f"{v:.2f}"`), band rectangles at `bands.edges = [16.0, 31.0, 69.0, 84.0]` (from the methodology file, not constants), band names from `bands.names`, a polyline of official scores, an end marker, the standing line as `<text>`, `escape()` on every interpolated string. A 12 point spike produced 1,306 bytes and the identical SHA-256 (`e3d8600ffd7edfb5...`) on Python 3.12.13, 3.13.18 and 3.14.6 [VERIFIED: ran `svgspike.py`]. Inputs are the stored `score` REAL and `ref_period` strings, so it is deterministic from the store. Golden files go under `tests/fixtures_service/svg/`; the full scrub scan of that directory forbids `Bearer ` and `api_key=` text and the D8 scan forbids the two short names.
- **Where stored:** into the print's `result_json` through the existing `extra` mechanism (`prints.store(..., extra={"planner_reason": ..., "late": ...})` in `runner._compute_due`; `prints.result_json` raises if an extra key would overwrite a computed field). Add `chart_svg` (and optionally `chart_svg_sha256`) for live `preliminary` and `final` prints only (backfill finals are back-tests, not live official prints, K124). No schema change, no migration, append-only holds because the print row is immutable. `gli verify` ignores unknown `result_json` keys (`prints.compare_results` reads fixed field names), so add a check that re-renders from prints with `print_id` up to and including this one and compares bytes. Existing prints (none are live yet) fall back to rendering on demand with the same function. Serve it at `GET /v1/prints/{print_id}/chart.svg` with `Content-Type: image/svg+xml`, `X-Content-Type-Options: nosniff` and a CSP of `default-src 'none'; style-src 'unsafe-inline'`; this is an asset route, not a ninth operation.
- **Page:** `GET /` returns one HTML document: server-rendered inline SVG of the official history (from the same `history` operation), the freshness table (from `status`), the standing line, a few lines of vanilla JS that `fetch('/v1/history')` and re-render or add a hover read-out. No CDN, no external fonts. CSP with a per-response nonce: `default-src 'none'; script-src 'nonce-<n>'; style-src 'nonce-<n>'; connect-src 'self'; img-src 'self' data:; base-uri 'none'; form-action 'none'; frame-ancestors 'none'`. Every dynamic string (series ids, connector names, band names, dates) goes through `html.escape`. Band colours and contrast should follow the `dataviz` skill palette rules; chart text must not contain the two forbidden short names.
- Performance: `status` costs ~0.26 s; the page renders it per request, which is fine on a tailnet; do not use it for the healthcheck.

### Pattern 11: Image (RO-4)

Structure (multi-stage, both stages `FROM python:3.14-alpine3.24@sha256:5862d971d1f0ae26b258cefa4e893556b1d3aba81bd2ff30888704ad378bab67`):

1. `builder`: `pip install uv==<exact>` (or copy the pinned uv image; the lock was written by `uv 0.11.32`; `uv 0.13.10` exists), `ENV UV_PYTHON_DOWNLOADS=never UV_LINK_MODE=copy UV_COMPILE_BYTECODE=1`, copy `pyproject.toml uv.lock`, `uv sync --frozen --no-dev --no-install-project --no-build`, copy `src/`, `uv sync --frozen --no-dev --no-editable` into `/app/.venv`.
2. final: `apk` nothing added (the base already has `sqlite-libs`, `tzdata`, `ca-certificates-bundle`, busybox `wget`/`nc`/`adduser`), `adduser -D -u 10001 gli`, `COPY --from=builder /app/.venv`, `COPY methodology/ /app/methodology/`, `RUN python -I -c "import sqlite3,sys; assert sqlite3.sqlite_version_info >= (3,51,3), sqlite3.sqlite_version"` (build-time assertion; value must equal `MIN_SQLITE`), `ENV GLI_DB=/data/gli.db GLI_METHODOLOGY=/app/methodology/gli-v1.0.toml PATH=/app/.venv/bin:$PATH`, `USER gli`, `VOLUME /data` (mount the directory, not the file: WAL needs `-wal`, `-shm` and the `.lock` file beside the database), `EXPOSE 8080`, `HEALTHCHECK` using busybox `wget -q -O /dev/null http://127.0.0.1:8080/healthz`, `ENTRYPOINT ["gli"]`, `CMD ["serve","--host","0.0.0.0","--port","8080"]`. Never set `GLI_ALLOW_OLD_SQLITE`.
3. `gli serve` defaults to `--host 127.0.0.1`; inside the container it must be `0.0.0.0` (a loopback bind inside the container is unreachable from the host and from Serve, PITFALLS C23). The localhost property is the published port: `compose.yaml` `ports: ["127.0.0.1:8080:8080"]`. Static tests assert both.
4. Secrets only as env or files mounted at run time (`GLI_FRED_API_KEY_FILE`, `GLI_RUN_TOKEN_FILE`, `GLI_WEBHOOK_URL_FILE`, `GLI_WEBHOOK_SECRET_FILE`); `.dockerignore` excludes `.git .planning .claude research tests docs .venv *.db* .env* *.pem`.
5. Multi-arch: one Dockerfile, no per-arch branches; `docker buildx build --platform linux/amd64,linux/arm64` needs QEMU/binfmt on an x86 builder or a native arm64 builder (G4 note). Nothing in the Dockerfile depends on the build architecture because the base index digest resolves each platform's manifest.

**Facts read from the registry and the image layers (digest-pinned index)** [VERIFIED: registry API + layer download, extracted only `lib/apk/db/installed`, `etc/alpine-release`, the `_sqlite3` `.so` and `Makefile` text from each layer]:

| Item | amd64 manifest `sha256:76c65fc8...aa77` | arm64/v8 manifest `sha256:f0b25c48...dc03` |
|------|-----|-----|
| Alpine release (`etc/alpine-release`) | 3.24.4 | 3.24.4 |
| `sqlite-libs` (apk db) | 3.53.4-r0 | 3.53.4-r0 |
| `musl`, `libssl3`, `tzdata`, `ca-certificates-bundle` | 1.2.6-r3, 3.5.9-r0, 2026f-r0, 20261020-r0 | same |
| `_sqlite3.cpython-314-<arch>-linux-musl.so` NEEDED | `libsqlite3.so.0` | `libsqlite3.so.0` |
| CPython configure args | `--enable-loadable-sqlite-extensions --enable-shared --with-lto --with-ensurepip` (no bundled SQLite) | not read |
| Tools present | `/bin/busybox`, `usr/bin/wget`, `usr/bin/nc`, `usr/sbin/adduser`, `etc/ssl/certs/ca-certificates.crt` | same |

The index digest equals the tag's `digest` field from `hub.docker.com/v2/repositories/library/python/tags/3.14-alpine3.24` (`last_updated` 2026-11-12) and was requested by digest from `registry-1.docker.io` (OCI index, 16 manifests). It is identical to the digest STACK.md read on 2026-11-16, so it did not move that week. The `python3.14.10` tag points at the same digest. This proves the package that provides the library `_sqlite3` links against is 3.53.4 and satisfies 3.51.3; it does not prove the process loads it (that is the G4 run inside the image). Distro backports could in principle make a version check false-negative for older versions; not an issue at 3.53.4.

**Wheel matrix** [VERIFIED: read the scratch `uv.lock` wheel URL lists]: `numpy 2.5.5`, `pandas 3.1.1`, `pydantic-core 2.50.5`, `rpds-py 2026.9.1`, `cffi 2.1.1` all have `cp314-cp314-musllinux_1_2_{x86_64,aarch64}` wheels (`pydantic_core` is `musllinux_1_1`); `cryptography 50.0.2` has `cp311-abi3-musllinux_1_2_{x86_64,aarch64}`; every other runtime package is a pure `py3-none-any` wheel. `pywin32` has no Linux wheels and is win32-only. So no compiler or `apk add` is needed, `--no-build` is safe, and a static test can enforce it from `uv.lock` alone.

**Static-test plan (no Docker daemon needed; `docker info` fails with "failed to connect to the docker API at unix:///var/run/docker.sock")**: parse `Dockerfile`, `.dockerignore`, `compose.yaml` as text and `uv.lock` with `tomllib`. See Validation Architecture, plan "image static".

### Anti-Patterns to Avoid

- **Per-adapter logic or per-adapter models** (breaks RA-1/RA-2): adapters only validate with the request model and call the handler.
- **`fastapi[standard]`, `mcp[cli]`, `mcp[rich]`** pull extra packages and break the lock-diff.
- **Entering `session_manager.run()` twice** or building the MCP server at import time (module-global) so tests share one: build per app.
- **Deciding "local MCP" by a missing header** on the HTTP server (fail-open); use two server instances.
- **Opening the writer in request handlers** or in `gli mcp`; only `run_once` writes.
- **Returning upstream text** (connector error bodies, PBOC labels) in alerts, tool results or HTML.
- **Calling `status()` for a health check.**
- **Naming a module `gli/mcp.py` or `gli/history.py`** (the latter exists).
- **Echoing FastAPI/pydantic validation `input` and `ctx` back** in error bodies.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| JSON schemas for REST, MCP, OpenAPI | Hand-written schema dicts | pydantic `model_json_schema()` through FastAPI and the SDK | Verified equality; drift test then catches only intentional divergence |
| Token compare | `==` on strings | `hmac.compare_digest(a.encode(), b.encode())` | Constant time; bytes avoid the `TypeError` on non-ASCII `str` input |
| Single-run lock | A lock row or a PID file | `gli.lock.single_run_lock` (flock) | Already tested; the scheduler, REST, MCP and cron all go through `run_once` |
| Secret handling and log scrubbing | New masking code | `redact.Secret`, `redact_text`, `RedactingFilter`, `install_log_redaction()` | Registered secrets are scrubbed from logs, tracebacks and Authorization patterns |
| Retry/backoff | A new policy | `httpclient.wait_seconds`, `RETRY_STATUS`, `ATTEMPTS` | Same behaviour and tests as connectors |
| Host-header protection | Own middleware | `TransportSecuritySettings` on the MCP mount (and a small allow-list check for the rest if desired) | Verified 421 on both protocol eras |
| Request body cap | Reading bodies by hand | MCP: `max_request_body_size`; REST: a ~25-line ASGI middleware checking `Content-Length` and streamed size | Bounded and testable |
| Time zones | UTC offsets | `planner.ET` / `zoneinfo` | DST correct; tests exist |
| Config files for secrets | New parser | Copy `config._key_from_file` pattern | Same size cap, regular-file check, no value in errors |
| Weights, scores, bands | Re-implementing the formula in `recompute` | `prints.compute` with changed params | One formula (D-06) |
| Chart library | matplotlib, pygal, JS chart lib | String-built SVG | Deterministic, no image bloat (STACK.md) |
| Docker digest lookup in code | Parsing registries at runtime | Static pin plus a G4 script step | The pin is a constant in the Dockerfile |

**Key insight:** the risky parts of this phase are glue, not algorithms: lifespans, header checks, thread offloading, schema equality. Each has a verified minimal pattern above; deviating from them (generated signatures, per-app server instances, offload with `to_thread`) is where bugs would enter.

## Runtime State Inventory

Not a rename or migration phase. Omitted. (The one stateful addition is `chart_svg` inside new live prints' `result_json`; no existing store row changes.)

## Common Pitfalls

### Pitfall 1: The mounted MCP app's lifespan never runs
**What goes wrong:** requests to `/mcp` raise "Task group is not initialized" (`StreamableHTTPSessionManager._handle_request`).
**Why:** Starlette does not run a mounted sub-app's lifespan.
**How to avoid:** enter `server.session_manager.run()` in the FastAPI lifespan (Pattern 2); test with `TestClient(app)` as a context manager and with `app.router.lifespan_context(app)` for ASGI clients.
**Warning signs:** a 500 on the first MCP call in the contract test.

### Pitfall 2: Host allow-list lacks the tailnet name
**What goes wrong:** every request through Tailscale Serve answers 421.
**How to avoid:** `GLI_ALLOWED_HOSTS` with bare name and `host:*` forms, default loopback only; add a documented G4 check (`curl -H 'Host: <name>'` through the Serve URL). A wrong host returning 421 is itself a test (the spike shows the exact text `Invalid Host header`).
**Warning signs:** works on `127.0.0.1`, fails on the `ts.net` name.

### Pitfall 3: Bind address
**What goes wrong:** `--host 127.0.0.1` inside the container makes the port unreachable; `0.0.0.0` without `127.0.0.1:` in the publish exposes it on the LAN.
**How to avoid:** CLI default loopback; Dockerfile CMD `0.0.0.0`; compose publishes `127.0.0.1:8080:8080`; both asserted statically.

### Pitfall 4: Scheduler hot loop and run-row spam (found in the real store)
See Pattern 7 items 1 and 2. A due print that cannot be computed stays due.

### Pitfall 5: Sync work on the event loop
`readops`, `prints.compute` (0.5 s) and `run_once` are synchronous. FastAPI `def` handlers and MCP sync tools already run in worker threads (the SDK runs sync tools through `anyio.to_thread.run_sync`, seen in the traceback); never write `async def` handlers that call them directly. Bound CPU-heavy operations (`recompute`, `explain`) with a small semaphore (for example 2).

### Pitfall 6: stdout corruption on stdio
Any `print` or default handler on stdout breaks the protocol. `gli mcp` imports modules that may log; configure the root logger to stderr before importing the MCP module. `cli.main` itself catches exceptions and prints only the exception class to stderr.

### Pitfall 7: Existing guard tests that this phase must amend (each needs a K-row "Guard change")
- `research/phase1/tests/test_lock_diff.py`: `test_gli_lock_entry_is_editable_with_the_d05_dependencies` asserts the five names; `test_every_new_lock_package_is_reachable_from_the_six`, `test_phase3_adds_exactly_the_seven_packages` and `test_phase4_adds_exactly_pydantic_its_three_dependencies_and_the_rename` subtract known sets and would fail on the 13 new packages. Add a `PHASE5` set (13 names with versions) and exclude it in `_phase4_names` and the Phase 4 test, plus an exact-13 test.
- `research/phase2/tests/test_stack_phase3.py::test_pyproject_runtime_dependencies_are_the_d05_list` asserts the exact five-entry list and that `fastapi`, `mcp`, `uvicorn` appear nowhere in `pyproject.toml`; change to the eight-entry list.
- `tests/service/test_svc_decisions.py` lints the Phase 4 section only (its `EVIDENCE_PATH` roots do not include `Dockerfile`, `compose.yaml` or `.planning/phases/05-...`); add a Phase 5 lint for K140+ with its own roots and keep the "frozen above the heading" hash discipline.
- `tests/service/test_svc_guards.py` already scans new files for the forbidden names and enforces basenames.
- Add an AST test that only `src/gli/mcp_server.py` imports `mcp` and that no module under `src/gli/core` imports `fastapi`, `mcp` or `uvicorn` (D10 and the pure-core rule).

### Pitfall 8: Starting the store
A fresh deployment has no database file; `open_reader` raises `FileNotFoundError` (turned into `gli: no store at <path>` by the CLI). At `gli serve` boot create/migrate the store under the single-run lock (`single_run_lock` + `open_writer` + close) so readers always find a file, and treat a held lock as "wait and retry", not an error.

### Pitfall 9: A run can be slow
`run_once` paces requests 2 s per host and has five primary connectors (`PRIMARY_ORDER = ("fred", "nyfed", "ecb", "boj", "pboc")`, `connectors/__init__.py:13`). A synchronous `POST /v1/runs` or `gli_run` may hold a connection for minutes. See Open Question 3.

### Pitfall 10: Test environment
The socket guard patches `socket.socket.connect`, `connect_ex`, `socket.create_connection` and `getaddrinfo` (`tests/service/conftest.py`). Real uvicorn plus a loopback client fails under it. Use the four offline designs that were verified under the same patch: `TestClient(app)` with lifespan, `httpx2.ASGITransport` + `mcp.client.streamable_http.streamable_http_client(url, http_client=...)`, in-process `Client(server)`, and a stdio subprocess (4 tests passed in 6.2 s with `pytest 9.2.0`). One caution: a stray `inspect.py` in the scratchpad root shadows the stdlib when Python runs with the scratchpad as cwd; run spikes with `-I` or from another directory.

## Code Examples

### Bearer check for the one privileged operation (REST dependency and MCP body share one function)
```python
# Source: spike4.py (MCP, ran) + FastAPI standard dependency pattern (not run here for REST; the compare is the same call)
import hmac
def token_ok(presented: str | None, expected: Secret | None) -> bool:
    if expected is None or not presented or not presented.startswith("Bearer "):
        return False                                   # fail closed when no token is configured
    return hmac.compare_digest(presented[7:].encode(), expected.reveal().encode())
```
REST: `Header(alias="authorization")` or `HTTPBearer(auto_error=False)` (documents the security scheme in OpenAPI); on failure return 401 with `ErrorBody(code="unauthorized")` and `WWW-Authenticate: Bearer`. MCP HTTP: in the `gli_run` handler, `if require_token and not token_ok(ctx.headers.get("authorization") if ctx.headers else None, token): raise ToolError("unauthorized")`.

### Running the offline MCP smoke over both transports (becomes `scripts/mcp_smoke.py`, reused at G4)
```python
# Source: guardtest/test_guard.py (ran, 4 passed under the repo's socket-guard patch)
async with app.router.lifespan_context(app):
    async with httpx2.AsyncClient(transport=httpx2.ASGITransport(app=app), base_url="http://127.0.0.1:8080") as http:
        async with Client(streamable_http_client("http://127.0.0.1:8080/mcp", http_client=http)) as c:
            tools = {t.name for t in (await c.list_tools()).tools}
            assert tools == {"gli_latest", "gli_history", "gli_components", "gli_explain", "gli_recompute",
                             "gli_status", "gli_methodology", "gli_run"}
            r = await c.call_tool("gli_latest", {})
# stdio: Client(StdioServerParameters(command=sys.executable, args=["-m", "gli", "mcp", "--db", db], env={...}))
```
`Client(..., mode="legacy")` repeats the call on the 2025-11-25 path.

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| `from mcp.server.fastmcp import FastMCP` | `from mcp.server import MCPServer` (module `mcp.server.fastmcp` now raises `ModuleNotFoundError` with a migration message) | mcp 2.0 | Use `MCPServer`; do not use 1.x docs |
| `Client` needed an initialize handshake | `Client(mode="auto")` probes `server/discover` and negotiates `2026-07-28` (modern) or falls back to the initialize handshake (`2025-11-25`) | mcp 2.x | Both eras served by one server; test both with `mode` |
| `httpx` | `httpx2` (K24/K100); Starlette's `TestClient` imports `httpx2` first and warns that `httpx` is deprecated | 2026 | No `httpx` in the image; `respx`/`pytest-httpx` unusable |
| `fastapi[standard]` | plain `fastapi` + `uvicorn` | n/a | Keeps the lock small |

**Deprecated/outdated:** SSE transport (`sse_app`, `run_sse_async`) and WebSocket are not used; only Streamable HTTP and stdio. `fastapi` 0.165.0 exists; the pin is 0.163.1 by D-05.

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | Tailscale Serve forwards the tailnet hostname unchanged in the `Host` header (no port on 443) | Pattern 2 | Allow-list must include a different value; discovered at G4 by a 421; mitigated by an env-configurable list |
| A2 | OpenClaw accepts a static bearer header on a Streamable HTTP server and honours an include filter and a per-tool approval (report text; docs.openclaw.ai is not reachable here) | Summary / G4 | Registration commands in the runbook may need changes at G4 |
| A3 | `asof` for `history` should mean "prints whose `asof_date` is on or before the date" | Open Question 2 | Alternative `created_at` semantics hides backfill history before the backfill date |
| A4 | Partial runs count as "alive" for heartbeat and dead-man purposes | Pattern 9 | A permanently failing connector would either spam failure notices or trigger a false dead-man |
| A5 | Synchronous `run` over REST/MCP is acceptable for client timeouts (duration unmeasured; no live run exists) | Pitfall 9 | Clients time out; fall back to 202 + poll |
| A6 | `tailscale serve` forwards to `127.0.0.1:8080` over plain HTTP so the app needs no TLS | Pattern 11 | A `proxy_headers`/scheme issue would show only at G4 |
| A7 | The `gli` image does not need `libgcc`/other apk packages beyond the base (all runtime wheels are musllinux or pure) | Pattern 11 | A missing shared library shows at the first import in the image (G4) |
| A8 | A `monday_update` should be sent for every newly stored live print, not only nowcast and flash | Pattern 8 | Receiver sees more or fewer events than the owner expects |

## Open Questions

1. **Pillars in `PrintView`.** What we know: `latest` omits `x/z/sub/Z/ages`, the report promises them in every response. Unclear: add to `PrintView` (additive change to `gli latest --json` and its tests in `tests/service/test_svc_readops.py`) or only in `components`. Recommendation: add a `pillars` list (id, name, x, z, sub, weight, contribution) to `PrintView`; `components` then adds series-level digests and input ages. This is Claude's discretion, record it as a K-row.
2. **`history` point-in-time semantics.** `asof` on `asof_date` (the date the print was computed as of; for backfill finals the rule Final date, the 27th of M+2, K125) versus on `created_at` (when the service stored it; every backfill print would be "created" on the backfill day). Recommendation: `asof_date <= asof`, newest revision per `(kind, ref_period)`, final preferred over preliminary, live preferred over backfill (the same tie-break `readops._latest_row` uses), default `kind` = official (preliminary and final), echo `asof` and the rule in the response. Needs a one-line statement in the OpenAPI description.
3. **`run` response shape.** Synchronous `RunReport` (same JSON on all three surfaces; duration unmeasured, probably tens of seconds to minutes because of the 2 s pacing) versus `202 {run_id}` plus polling `/v1/freshness`. Recommendation: synchronous with `busy` returned immediately (409 / `isError` / exit 4); measure at the G4 canary and switch only if a client times out.
4. **Meaning of "successful run".** D-04 says successful runs heartbeat and failed runs notify; the report status has a third value `partial` (some connector failed, prints still computed). Recommendation: `ok` -> heartbeat; `partial` -> heartbeat plus `failure` event carrying the codes; `failed` -> `failure`; dead-man counts `ok` and `partial` as alive. Needs the planner's confirmation (it fixes what the owner's watcher sees).
5. **Exit code for "no print yet"** on `components`, `explain`, `recompute`, `history` with an explicit period that has no print: proposal 3 (the unused code between 2 and 4, as ARCHITECTURE.md suggested), while `latest` keeps exit 0 with `message`. Record in DECISIONS.
6. **Pinning the existing loose entries.** D-05 says exact pins "for the others too"; `pydantic>=2.12,<3` and `tzdata` are unpinned in `pyproject.toml` today (the lock pins them). Recommendation: pin only the three new entries exactly and leave K114's list otherwise unchanged, to avoid a gratuitous guard change.
7. **uv version in the Dockerfile.** `uv 0.11.32` wrote the lock (`revision = 3`); `uv 0.13.10` is current and has musllinux wheels. Pin one exactly and let the G4 build confirm.

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| Python 3.13 | tests | yes | 3.13.18 (repo `.venv`) | - |
| Python 3.12 / 3.14 | CI-style checks (D-01) | yes, installed this session with `uv python install` into uv's user directory (outside the repo) | 3.12.13, 3.14.6 (glibc, not musl) | - |
| uv | lock, sync | yes | 0.11.32 | - |
| Docker client | Dockerfile authoring only | yes | 29.9.2 (compose plugin v5.6.1) | - |
| Docker daemon / buildx run | image build and run | **no** (`failed to connect to the docker API at unix:///var/run/docker.sock`) | - | static tests now; real build, SQLite assertion inside the image and smoke at G4 |
| hub.docker.com, registry-1.docker.io, auth.docker.io | digest and layer facts | yes (one unauthenticated rate-limit reply, then fine) | - | re-read the digest at G4 |
| pypi.org | wheel and version checks | yes | - | - |
| tailscale.com, docs.openclaw.ai | Serve/OpenClaw behaviour | **no** (`getaddrinfo ENOTFOUND`; they must be allowed in the session's network settings to be read) | - | G4 owner inputs; A1 and A2 stay assumed |
| pytest 9.2.0 (repo `.venv`, research group) | tests | yes | 9.2.0 | - |

**Missing dependencies with no fallback:** none for the buildable scope.
**Missing with fallback:** Docker daemon (static tests now, real run at G4); tailscale.com and docs.openclaw.ai (assumptions flagged).

## Validation Architecture

`workflow.nyquist_validation` is not set to false in `.planning/config.json`, so this section applies.

### Test Framework

| Property | Value |
|----------|-------|
| Framework | pytest 9.2.0 (research group); `pytest.ini_options` in `pyproject.toml` (`testpaths` include `tests/service`; `pythonpath` includes `src` and `tests/service`; markers `slow`, `canary`) |
| Config file | `pyproject.toml`; `tests/service/conftest.py` (socket guard, canary marker) |
| Quick run command | `uv run --group research pytest -q -m "not slow" tests/service/test_svc_<new_file>.py` (a world fixture costs about 10 s once per module; the store backfill helper about 6 s) |
| Full suite command | `uv run --group research pytest -q -m "not slow" && uv run --group research python -I research/phase0/scrub_check.py && uv run --group research python -I research/phase0/scrub_check.py --tokens-only src/gli && uv run --group research python -I research/phase0/scrub_check.py tests/fixtures_service` (baseline 2468 passed, 2 skipped, 19 deselected; 2470 collected today, 842 of them in `tests/service`; about 7 minutes) |

### Phase Requirements -> Test Map (test names are proposals; every basename is unique and starts `test_svc_`)

| Req / success criterion | Behavior | Test Type | Automated Command | File Exists? |
|---------|----------|-----------|-------------------|-------------|
| RA-1, SC2 | Three-surface contract: eight operations, same names and JSON on CLI, REST, MCP; D12 line in every body; errors map `no_print_yet` vs fault | integration | `pytest -q tests/service/test_svc_contract_surfaces.py` | Wave 0 |
| RA-1 | History/components/explain/recompute/methodology handlers: values, ranges, `asof`, nullable revision effect, never-stored (row counts unchanged, `query_only`) | unit/integration | `pytest -q tests/service/test_svc_ops_handlers.py` | Wave 0 |
| RA-2, SC2 | Schema parity: model vs OpenAPI vs MCP input and output; tool names; path/method table; drift planted in a copy fails | unit | `pytest -q tests/service/test_svc_schema_parity.py` | Wave 0 |
| RA-1, SC1 | MCP smoke on Streamable HTTP (ASGI transport, both protocol eras, stateless+JSON) and stdio (subprocess `python -m gli mcp`); tool list, instructions length under 2,000, annotations | integration | `pytest -q tests/service/test_svc_mcp_smoke.py` | Wave 0 |
| SC2 (D-07) | Bearer: 401/`unauthorized` without or with a wrong token, success with it, fail-closed when unconfigured, stdio needs none, constant-time function used, sentinel token absent from logs, bodies, OpenAPI, stored `run.report_json`, webhook body | integration | `pytest -q tests/service/test_svc_run_token.py` | Wave 0 |
| RA-1 (D-06) | Request bounds: bad period/asof/kind/limit, unknown parameter, oversized body, malformed weights give `bad_request` without echoing input; Host header 421 on MCP; error bodies carry no path, SQL or traceback | integration | `pytest -q tests/service/test_svc_request_bounds.py` | Wave 0 |
| RA-3, SC3 | `render_svg` golden files, determinism (two calls equal), standing line present, forbidden names absent, escaping of hostile strings | unit | `pytest -q tests/service/test_svc_chart_svg.py` | Wave 0 |
| RA-3, SC3 | Stored SVG: a run storing a live preliminary/final puts `chart_svg` in `result_json`; backfill prints do not; re-render equals stored; `/v1/prints/{id}/chart.svg` headers; `gli verify` flags a tampered SVG | integration | `pytest -q tests/service/test_svc_chart_store.py` | Wave 0 |
| RA-3, SC3 | Chart page: server-rendered SVG and freshness table from fixture store, CSP nonce, no external URL, no `<script src>`, escaping, standing line | integration | `pytest -q tests/service/test_svc_chart_page.py` | Wave 0 |
| RA-3, RO-2, SC3 | Webhook: events and bodies, HMAC and bearer headers, retry 503/503/200 with recorded sleeps 2 s and 4 s, no retry on 400, no redirect, URL validation (https only, no userinfo, no fragment; loopback http only with opt-in), no call when unconfigured, sentinel secret never logged | unit/integration | `pytest -q tests/service/test_svc_webhook.py` | Wave 0 |
| RO-2, SC4 | Dead-man: fake-clock scenario (runs stop; `overdue` flips at the threshold; no heartbeat after the last run); failure event on a failed run; edge cases (no runs, never succeeded) | integration | `pytest -q tests/service/test_svc_deadman.py` | Wave 0 |
| RO-1, SC4 | Scheduler: catch-up on first tick, no overlapping runs, hot-loop guard (uncomputable due item not re-run), run only when useful, `--no-scheduler`, graceful stop; `gli run` while serve holds the lock exits 4 | unit/integration | `pytest -q tests/service/test_svc_scheduler.py` | Wave 0 |
| RO-1, SC4 | `serve` and `mcp` verbs: argument parsing, defaults (`--host 127.0.0.1`, one worker, `log_config=None`), `uvicorn.run` monkeypatched, startup SQLite assertion path, store created under the lock | unit | `pytest -q tests/service/test_svc_serve_cli.py` | Wave 0 |
| RA-1, SC1 | New CLI verbs through `cli.main`: exit codes (0, 1, 3, 4, 64), `--json` equals REST, stdout carries only JSON | integration | `pytest -q tests/service/test_svc_ops_cli.py` | Wave 0 |
| RO-4, SC5 | Image static: digest-pinned `FROM` (64 hex) for every stage, `USER` non-root, `HEALTHCHECK`, `uv sync --frozen --no-dev` and `--no-build`, no research group, SQLite assertion RUN with the floor equal to `store.MIN_SQLITE`, no secret-looking ENV/ARG/COPY, `GLI_ALLOW_OLD_SQLITE` absent, `.dockerignore` entries, compose publishes `127.0.0.1:`, CMD binds `0.0.0.0` in the container and the CLI default is loopback, entrypoint `gli` | unit | `pytest -q tests/service/test_svc_image_static.py` | Wave 0 |
| RO-4, SC5 | Lock: runtime closure from `uv.lock` has musllinux cp314 or pure wheels for x86_64 and aarch64 for every package (pywin32 excluded by marker); exact 13 added; no existing version moved; pins exact for the three | unit | `pytest -q research/phase1/tests/test_lock_diff.py tests/service/test_svc_image_static.py` | amend + Wave 0 |
| D10 | Only `gli/mcp_server.py` imports `mcp`; `core` imports no web framework; no module named `mcp.py` | unit (AST) | `pytest -q tests/service/test_svc_guards.py` (amend) | amend |
| RQ-2 (draft) | README/runbook commands exist: every `gli <verb> ...` line parses with the real parser; flags exist | unit | `pytest -q tests/service/test_svc_docs_commands.py` | Wave 0 |
| SC1 second half, SC5 runtime | Image runs on the chosen host; SQLite asserted inside the image; Serve; OpenClaw `mcp doctor --probe` | manual at G4 | `scripts/build-and-check.sh` then `scripts/mcp_smoke.py` | G4 only; never marked passed here |

### Sampling Rate
- **Per task commit:** the single new test file for that task, `-q -m "not slow"` (seconds to ~15 s).
- **Per wave merge:** `pytest -q -m "not slow" tests/service` (842 tests today plus the new ones) plus the three scrub scans.
- **Phase gate:** the full suite command above green before `/gsd-verify-work`; then stop at G4.

### Wave 0 Gaps
- [ ] `tests/service/svc_worlds.py`: a shared builder for stores with live nowcast, flash, preliminary and final prints (the world in `test_svc_run_idempotent.py` is module-local; test modules should not import each other) and for the backfill store (`svc_stores.backfill_store` exists).
- [ ] `tests/service/svc_surfaces.py`: helpers that call one operation through CLI, `TestClient` and in-process `Client`, with the fixed clock; an offline MCP helper (`ASGITransport` + `streamable_http_client`).
- [ ] The test files listed above; golden SVGs under `tests/fixtures_service/svg/`.
- [ ] Amend `research/phase1/tests/test_lock_diff.py`, `research/phase2/tests/test_stack_phase3.py`, `tests/service/test_svc_guards.py`; add the Phase 5 DECISIONS lint (K140 onward, new dated heading, own evidence roots including `Dockerfile`, `compose.yaml`, `scripts/`).
- [ ] Framework install: none (pytest 9.2.0 and httpx2 are in the lock; `fastapi`, `uvicorn` and `mcp` arrive with the dependency task). Run `uv sync` for the research group before the first new test.

Proof design for the criteria that sound hardest: SC4 dead-man is the fake-clock scenario in Pattern 9; SC1 exit test is the two smoke tests plus the G4 manual half; SC5 "SQLite asserted at build and startup" is covered statically (Dockerfile RUN line text, `MIN_SQLITE` equality, a unit test that `_check_sqlite_version` raises `SqliteTooOld` below the floor, and a `serve` boot test that calls the assertion) with the runtime half at G4.

## Security Domain

`security_enforcement` is on (ASVS level 1, block on high).

### Applicable ASVS Categories

| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V2 Authentication | yes (one static token) | `GLI_RUN_TOKEN` / `_FILE` as `Secret`, `hmac.compare_digest`, fail closed when unset; reads are intentionally open on the tailnet (D11) |
| V3 Session Management | no sessions | MCP `stateless_http=True`, no cookies |
| V4 Access Control | yes | Only `run` is privileged (REST dependency and MCP tool body); read-only handles for everything else; tool annotations mark read tools read-only |
| V5 Input Validation | yes | One pydantic request model per operation used by all three surfaces: `period` regex `^\d{4}-(0[1-9]|1[0-2])$`, `asof`/`from`/`to` as typed dates or the same regex, `kind` as `Literal`, `limit` 1..1000, `extra="forbid"`, weights 3 finite numbers >= 0 and not all zero (normalise to sum 1 and echo the normalised vector), body size cap |
| V6 Cryptography | yes (webhook signature) | stdlib `hmac`/`hashlib` SHA-256, timestamp in the signed string; no hand-rolled crypto; `cryptography` arrives only as an `mcp` dependency |
| V7 Error handling and logging | yes | `ErrorBody{code, message, disclaimer}` with fixed messages; custom 422 handler; unexpected exceptions return `fault` with no text; logs go through `RedactingFilter`; uvicorn and MCP loggers configured with `log_config=None` plus our handler; no access-log line carries the Authorization header |
| V8 Data Protection | yes | Secrets only from env or mounted files; `Settings` serialisers mask; token and webhook secret never stored in the DB, `run.report_json`, fixtures or the image |
| V9 Communications | yes | TLS terminated by Tailscale Serve; webhook URL must be `https` (loopback `http` only with an explicit opt-in); no redirects; the container publishes on host loopback only |
| V10 Malicious code / supply chain | yes | exact pins, committed lock, lock-diff test, base image digest, `--no-build` wheels only, non-root user, no build tools in the final stage |
| V12 Files | yes | token/secret file loader: regular file, size cap, ASCII; DB path from config only, never from a request |
| V13 API | yes | `extra="forbid"`, method/route table fixed, OpenAPI docs pages disabled, `/openapi.json` only |
| V14 Configuration | yes | security headers on the HTML and SVG routes (CSP with nonce, `X-Content-Type-Options`, `Referrer-Policy: no-referrer`, `frame-ancestors 'none'`), `.dockerignore`, read-only data mount not required |

### Known Threat Patterns for this stack

| Pattern | STRIDE | Standard Mitigation |
|---------|--------|---------------------|
| DNS rebinding against the MCP/REST endpoint | Spoofing/Tampering | `TransportSecuritySettings` allow-list (verified 421); same check for REST via a small middleware on `/v1` and `/`, using one shared allow-list; default loopback only |
| Token compare timing / token in logs, URL or query | Information disclosure | `compare_digest` on bytes, header only (reject `?token=`), `Secret` masking, redaction filter, sentinel leak test over logs, bodies, OpenAPI, DB rows, webhook payload |
| `gli_run` called by any tailnet peer | Elevation of privilege | Bearer token on REST and MCP-HTTP `run`; tailnet ACLs; approval prompt in OpenClaw (G4) |
| Webhook SSRF | Tampering/Information disclosure | URL comes only from owner configuration (never from a request, tool argument or fetched text); scheme/host/userinfo/fragment validation; `follow_redirects=False`; response body not read beyond a small cap and never logged; no request data in the URL |
| Webhook secret or URL leak | Information disclosure | `Secret` wrapper, never in logs (`redact_text` registers every `Secret`), never in the repo; URL treated as a secret |
| Resource exhaustion (`recompute` and `explain` cost ~0.5 s of CPU each) | Denial of service | semaphore of 2, body cap 16 KiB (REST) / 64 KiB (MCP), `limit` cap, a single uvicorn worker, `--limit-concurrency` optional |
| Stored/reflected XSS in the chart page | Tampering | `html.escape` on every dynamic string, CSP nonce with `default-src 'none'`, SVG built from escaped parts, `nosniff`, no inline event handlers |
| Prompt injection through returned text (an agent reads `explain`/`status`) | Tampering | Return structured fields only; no upstream error bodies, PBOC labels or exception text in any response, alert or tool result; `ErrorBody.message` from a fixed table |
| Error-body leakage (paths, SQL, stack traces, pydantic `input`/`ctx`) | Information disclosure | Custom handlers; MCP unexpected exceptions already return only `Error executing tool <name>` (SDK `Tool.run`); test asserts no store path or `Traceback` in any error body |
| Path traversal / SQL injection via `period`, `asof`, `kind` | Tampering | Strict models; parameterised SQL only (as in `readops`); DB path never request-controlled |
| Log injection | Tampering | Never log raw request values; the SDK logs only field names for rejected tool arguments |
| Supply-chain substitution (slopsquat, moved tag) | Tampering | Lock-diff, exact pins, index digest pin, wheels only; re-read the digest at G4 |
| Container exposure | Information disclosure | Publish `127.0.0.1:8080:8080` only; non-root user; secrets as mounted files; writable `/data` only |

## Sources

### Primary (HIGH confidence)
- mcp 2.3.0 source read in `mcpvenv/lib/python3.13/site-packages/mcp/`: `server/__init__.py`, `server/fastmcp.py`, `server/mcpserver/server.py`, `server/mcpserver/tools/base.py`, `server/lowlevel/server.py` (`streamable_http_app`), `server/streamable_http_manager.py`, `server/transport_security.py`, `server/context.py`, `server/mcpserver/context.py`, `server/mcpserver/utilities/logging.py`, `client/client.py`, `client/streamable_http.py`; run via spike1 to spike8 and `guardtest/test_guard.py`
- Starlette 1.10.0 `testclient.py` and `METADATA`; FastAPI 0.163.1 behaviour from `spike5.py`/`spike6.py`
- Repo files read this session (paths in the gap table), `docs/GLI-design-report.md` lines 85 to 125, `BUILD_BRIEF.md` lines 95 to 182, `.planning/ROADMAP.md` Phase 5, `.planning/research/{ARCHITECTURE,PITFALLS,STACK}.md`
- Docker Hub API and registry (`hub.docker.com/v2/repositories/library/python/tags/3.14-alpine3.24`, `registry-1.docker.io/v2/library/python/{manifests,blobs}/...`), image layers for both architectures
- PyPI JSON for fastapi, uvicorn, mcp, uv, uv_build; scratch `uv lock`, `uv export`, `uv sync --no-build` runs

### Secondary (MEDIUM confidence)
- `.planning/research/PITFALLS.md` C20, C21, C23 for bind address, flock, healthcheck and Host-validation reasoning (confirmed against the SDK source where testable)

### Tertiary (LOW confidence / not reachable)
- Tailscale Serve Host and identity-header behaviour and OpenClaw client behaviour: only from the report; `tailscale.com` and `docs.openclaw.ai` could not be fetched (`getaddrinfo ENOTFOUND`), so they have to be allowed in the session's network settings to be read. G4 items.

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH (installed, locked, run on three Python versions)
- Architecture: HIGH for the verified patterns; MEDIUM for proposals not yet built (page layout, webhook bodies)
- Pitfalls: HIGH where reproduced (lifespan, hot loop, guards, schema), MEDIUM where from PITFALLS.md (Serve behaviour)
- Image: HIGH for package facts read from the digest-pinned layers; the runtime proof is G4

**Research date:** 2026-11-25
**Valid until:** 2026-12-09 (14 days: the `mcp` SDK shipped 2.0 to 2.3 in ten weeks and the base image tag moves; re-read the digest and `pip index versions mcp` when the Dockerfile is written)
