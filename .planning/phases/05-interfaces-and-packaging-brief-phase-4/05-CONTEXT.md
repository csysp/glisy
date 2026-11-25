# Phase 5: Interfaces and packaging (brief phase 4) - Context

**Gathered:** 2026-11-25
**Status:** Ready for planning

<domain>
## Phase Boundary

The same eight operations (`gli_latest`, `gli_history`, `gli_components`, `gli_explain`, `gli_recompute`, `gli_status` (REST `/v1/freshness`), `gli_methodology`, `gli_run` (REST `POST /v1/runs`)) with the same names and JSON across REST `/v1`, MCP (Streamable HTTP and stdio) and the CLI; OpenAPI and MCP tool schemas generated from the same pydantic models; one embedded HTML chart page; a stored SVG per official print; one outbound webhook (Monday update, failure notice, heartbeat); an in-process scheduler plus `gli run` for host cron; a pinned multi-arch image. Requirements: RA-1, RA-2, RA-3, RO-1, RO-2, RO-4. README and runbook are drafted here and finalised in Phase 6 (RQ-2).

**Gate G4 (before deployment).** Build and test everything that does not need a host, then stop and ask the owner for the host (AI box or OpenClaw machine) and its CPU architecture, Tailscale and OpenClaw details, the webhook target and the FRED key. Do not change anything on any host without approval. The "image runs on the chosen host" half of the exit test, Tailscale Serve and the OpenClaw registration and skill file are completed only after G4 approval. The live canary, the one live ALFRED backfill, Python 3.14 / Alpine / SQLite-floor / ARM64 checks also wait for G4 inputs.

Phase 4 (core service) is complete: `src/gli` has the store, connectors, `gli run`, `gli backfill`, `gli verify`, `gli latest`, `gli status`, `gli override pboc`, `gli canary`. Phase 5 adds the surfaces and packaging on top of that library; it does not change the formula, the store schema's append-only rules or the frozen methodology.

</domain>

<decisions>
## Implementation Decisions

### Image and SQLite floor (owner answers, 2026-11-25)
- **D-01:** Base image is `python:3.14-alpine3.24`, pinned by index digest (re-read and pin the digest when the Dockerfile is written; tags move weekly). Multi-arch: x86-64 and ARM64. System SQLite must be at least 3.51.3 (Alpine 3.24 ships 3.53.x per research; unverified until run inside the image). The version is asserted at image build and at service startup (the store already refuses a SQLite older than the floor). `requires-python` stays `>=3.12`; CI-style checks should run on 3.13 and 3.14 where available (Python 3.14 is not available in this build container). — **Reversibility:** costly — the base image, libc (musl) and Python minor version are baked into the build and the test matrix.
- **D-02:** The image is NOT built or run in this build container (a Docker client exists, but there is no Docker daemon and no rootless builder). Now: write the Dockerfile and a build-and-check script, and test everything static (pinned digest, locked dependencies, no secrets in the image, non-root user, localhost bind, SQLite assertion code path, `uv sync --frozen --no-dev` excluding the research group). At G4, on the host the owner chooses, run the real build, the SQLite assertion inside the image and the MCP smoke test. The "image runs on the chosen host" half of the exit test is not marked passed until then.

### Alerts and webhook
- **D-03:** One outbound webhook, generic JSON POST: event types `monday_update`, `failure` and `heartbeat`; body carries the event type, period, status (nowcast/flash/preliminary/final), score, band, degraded flag with stale inputs, freshness, the standing line (D12, read from the in-force disclaimer) and a timestamp; an optional bearer or HMAC header from a secret read only from environment or a mounted file (never logged, never in the repo). The target URL is supplied by the owner (brief section 11) before G4; until then the sender is built and proven against a fake receiver (`httpx2.MockTransport`) only. No outbound call is made in default tests.
- **D-04:** Dead-man alert = heartbeat plus outside watcher. Each successful run sends a `heartbeat` event, a failed run sends a `failure` notice, and the receiver, or a host cron / OpenClaw automation polling `/v1/freshness`, alerts when heartbeats stop for N days (default 5, configurable). This goes slightly beyond the "in-process scheduler" wording of RO-1/RO-2 because a dead process cannot alert about itself. The success criterion's "dead-man alert fires when runs stop" is proven by a test in which runs stop (fake clock; the freshness endpoint reports the overdue condition and the heartbeat is absent).

### Runtime stack and surfaces
- **D-05:** Runtime dependencies added: `fastapi` (not `fastapi[standard]`), plain `uvicorn` (one worker), and the official `mcp` SDK pinned exactly (`mcp==2.3.0`, kept in ONE module per D10) with exact pins for the others too; the lock is committed and the lock-diff test proves exactly which packages were added. `fastapi[standard]` extras, scipy and statsmodels stay out. Python only (D2).
- **D-06:** One operations layer shared by REST, MCP and CLI (D10), with pydantic models as the single source of the OpenAPI document and the MCP tool schemas (RA-2); a schema-parity test fails if they drift; a three-surface contract test proves the eight operations return the same names and JSON. Every response carries the D12 line. Errors distinguish "no print yet for this period" from a fault.
- **D-07:** The bearer token for the one privileged operation (`POST /v1/runs`, `gli_run`) is read only from the environment variable `GLI_RUN_TOKEN` or a mounted file (a masked `Secret`, same discipline as the FRED key), checked with a constant-time compare, 401 without it, never logged or stored; reads need no token on the tailnet (D11). MCP over Streamable HTTP uses the same token for `gli_run`; stdio MCP is local and has none. A leak test with a sentinel token is required. — **Reversibility:** costly — clients (OpenClaw registration) depend on the contract.

### Scheduler and run model
- **D-08:** `gli serve` runs an in-process scheduler by default (`--no-scheduler` turns it off). It ticks every 15 minutes (configurable) and asks the Phase 4 planner what is due (Nowcast weekly, Flash first Monday of M+1, Preliminary when the last input arrives, Final one cycle later), catches up after downtime on boot, and relies on idempotence plus the single-run lock (second concurrent run refused, exit 4) so an external `gli run` from host cron or an OpenClaw automation is always safe. Real time zones via `zoneinfo`/`tzdata` (America/New_York, Europe/Berlin).

### Process (carried forward)
- **D-09:** Work stays on `claude/admiring-meitner-yupx2k`; nothing is pushed to or merged into `main` and no PR is opened by the agent (the owner merges). The FRED key, host, architecture, Tailscale/OpenClaw details and webhook URL are owner inputs due at or before G4.

### Settled earlier and carried forward (not reopened)
- D1 to D12 of the brief: first-party core, Python, one container / one process / one SQLite file in WAL mode, localhost bind with Tailscale Serve for the tailnet address, static bearer token on the one privileged operation, MCP lives in one module, the standing line on every response, "synthetic dollar index" naming (never the forbidden short names, D8).
- MCP targets the 2026-07-28 spec revision and also serves the prior revision from the same server; read-only tools for ordinary agents, an approval prompt on `gli_run`, server instructions under OpenClaw's 2,000-character cap, a small SKILL.md naming `gli latest --json` as the CLI fallback (OpenClaw registration is a G4 step).
- Phase 4 rulings: fallback opt-outs accepted (K133, K134); FRED key added before G4 for the one live backfill and the canary (K139); `fredgraph.csv` route stays off for live runs (K128); the Phase 4 records K113 to K139 are binding.

### Claude's Discretion
- Operation and model names within the interface table, module layout under `src/gli`, endpoint details (`/v1` paths in the table), pagination and `asof` parameter handling, the chart page's layout (a single server-rendered page with inline SVG and a few lines of vanilla JS calling `/v1/history`, no CDN), the deterministic per-print SVG generator, tick-loop internals, heartbeat cadence, retry and backoff for the webhook, the Dockerfile structure (multi-stage, non-root, healthcheck) and build script, README/runbook drafts containing only commands that exist.
- Research spikes: `mcp` 2.x mounting under FastAPI, lifespan, the Host-header allow-list for the Tailscale hostname, structured output against the pinned version; verification approach for image SQLite.

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Contract and spec
- `BUILD_BRIEF.md` — locked decisions D1 to D12, requirements R-A1 to R-A3, R-O1 to R-O4, phases and gates (sections 5, 7, 8, 9, 10, 11)
- `docs/GLI-design-report.md` — interface table (lines ~100 to 113), MCP and OpenClaw integration, calendar and statuses
- `.planning/ROADMAP.md` (Phase 5 section) and `.planning/REQUIREMENTS.md`
- `docs/DECISIONS.md` — K1 to K139; especially K24 and K100 (httpx2), K113 to K139 (Phase 4), K128 (fredgraph route), K133/K134 (opt-outs), K139 (Phase 4 rulings), K26 (Fed packages end 2027-03-31)

### Earlier phase context
- `.planning/phases/04-core-service-brief-phase-3/04-CONTEXT.md`, `04-RESEARCH.md`, `04-VERIFICATION.md`, `RESUME-LOG.md`, `COVERAGE.md`
- `.planning/research/ARCHITECTURE.md`, `STACK.md` (image, uvicorn, mcp 2.3.0, SQLite 3.51.3 floor, scheduler notes), `PITFALLS.md`, `SUMMARY.md`
- `docs/VALIDATION.md` — the standing line stays in force (`research/phase2/disclaimer.toml`)

### Code the new surfaces sit on
- `src/gli/` — `cli.py` (lazy dispatcher, exit codes 0/1/2/4/64), `runner.py`, `readops.py` (latest, status), `verify.py`, `backfill.py`, `prints.py`, `disclaimer.py`, `config.py` (Settings, Secret), `httpclient.py`, `lock.py`, `store/`, `connectors/`, `core/`
- `tests/service/` — offline service tests (socket guard, canary marker), `tests/fixtures_service/`

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- `src/gli/readops.py` and `src/gli/prints.py`: the existing `latest` and `status` read operations and print/result JSON; the operations layer should wrap these.
- `src/gli/config.py` (Settings, `Secret`, env-or-file key loading), `src/gli/lock.py` (flock, exit 4), `src/gli/redact.py`: patterns for the token, the webhook secret and the single-run lock.
- `src/gli/runner.py` and the Phase 4 planner: what the scheduler calls.
- `src/gli/disclaimer.py`: source of the standing line for every response and webhook body.

### Established Patterns
- Lazy CLI verb dispatch with modules imported on demand (cli.py); pydantic, argparse and stdlib only in the CLI path; tests use `httpx2.MockTransport` and a socket guard; unique `test_svc_*.py` basenames; synthetic fixtures labelled synthetic.
- Decision rows continue from K140 under a new dated heading; the lint scopes each section to the next heading.

### Integration Points
- New console verbs (`serve`, `mcp`, `history`, `components`, `explain`, `recompute`, `methodology`) plus the existing `run`/`status`/`latest` map onto the eight operations; new modules for the REST app, the MCP module, the chart page, SVG, webhook, scheduler; `pyproject.toml` runtime dependencies; Dockerfile and build script at the repo root.

</code_context>

<specifics>
## Specific Ideas

- Heartbeat default of 5 days without a success for the dead-man condition; scheduler tick default 15 minutes.
- "Errors distinguish no print yet for this period from a fault."
- The image must be provable offline-statically now and for real at G4.

</specifics>

<deferred>
## Deferred Ideas

- Real image build and run, Tailscale Serve, OpenClaw `openclaw mcp add` registration and SKILL.md installation: G4, on the owner's chosen host.
- Live ALFRED backfill, opt-in canary, real FRED v1 fixture: need the FRED key (before G4).
- Phase 6 items: README/runbook finalisation (RQ-2), three-month parallel run, weekly canary.
- Band-trigger v1.1 candidate: parked until after the parallel run (K100).
- Open owner items carried (K138): PBOC 2011 to 2014 tables, China M2 single-source review, akshare host, K29 publisher obligations at release, K26.

</deferred>

---

*Phase: 5-Interfaces and packaging (brief phase 4)*
*Context gathered: 2026-11-25*
