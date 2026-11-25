# Phase 5: Interfaces and packaging (brief phase 4) - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-11-25
**Phase:** 5-Interfaces and packaging (brief phase 4)
**Areas discussed:** Image base and SQLite floor; Alerts and dead-man; Runtime stack and surfaces; Scheduler and run model

---

## Image base and SQLite floor

| Option | Description | Selected |
|--------|-------------|----------|
| python:3.14-alpine3.24 by digest | Small, multi-arch, system SQLite 3.53.x per research | ✓ |
| uv-managed Python on Debian slim | Bundled SQLite; "system SQLite" means bundled | |
| Alpine with Python 3.13 | Same Python as this build container | |

| Option | Description | Selected |
|--------|-------------|----------|
| Build + run proof at G4 on the host | Static tests now; real build and SQLite assertion on the host | ✓ |
| Also try a daemonless build here | Try rootless builder in this container | |

**User's choice:** recommended options (Docker client present, no daemon here).

## Alerts and dead-man

| Option | Description | Selected |
|--------|-------------|----------|
| Generic JSON POST | monday_update / failure / heartbeat events, optional bearer or HMAC | ✓ |
| Slack-compatible incoming webhook | Human-readable text | |
| Plain text (ntfy-style) | Short text with title | |

| Option | Description | Selected |
|--------|-------------|----------|
| Heartbeat + outside watcher | Heartbeat per success, failure notices, receiver or poller alerts on absence | ✓ |
| Poll only | Host cron / OpenClaw polls /v1/freshness | |
| In-process only | Scheduler alerts itself | |

**User's choice:** recommended options.

## Runtime stack and surfaces

| Option | Description | Selected |
|--------|-------------|----------|
| Env var or mounted file token | GLI_RUN_TOKEN, masked Secret, constant-time compare | ✓ |
| Token on every endpoint | Reads need token too | |

| Option | Description | Selected |
|--------|-------------|----------|
| Exact pins, plain packages | fastapi, plain uvicorn, mcp==2.3.0 | ✓ |
| Compatible ranges | Allow minor upgrades | |

**User's choice:** recommended options.

## Scheduler and run model

| Option | Description | Selected |
|--------|-------------|----------|
| Frequent tick, planner decides | 15-minute tick, planner says what is due | ✓ |
| Fixed weekly times | Monday 08:25 ET only | |

| Option | Description | Selected |
|--------|-------------|----------|
| Scheduler on by default, flag to turn off | --no-scheduler; external gli run safe via lock | ✓ |
| Scheduler off by default | Cron-only | |

**User's choice:** recommended options.

## Claude's Discretion

Operation/model naming within the table, module layout, endpoint details, chart layout, SVG generator, Dockerfile structure, README/runbook drafts, research spikes (mcp mounting, Host-header allow-list).

## Deferred Ideas

Real image run, Tailscale Serve, OpenClaw registration (G4); live backfill and canary (FRED key); Phase 6 README/runbook finalisation; band candidate; K138 owner items.
