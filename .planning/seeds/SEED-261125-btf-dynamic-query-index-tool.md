---
id: SEED-261125-btf
status: dormant
planted: 2026-11-25
planted_during: Phase 5 planning (Interfaces and packaging, brief phase 4)
trigger_when: when planning a post-v1 milestone (v1.1 or later), or when the set of agent-facing operations grows beyond the eight fixed tools
scope: unknown
---

# SEED-261125-btf: Dynamic tool calls for agents, one query_index(query_type, params) tool

## Why This Matters

v1.0 exposes eight fixed MCP tools (gli_latest, gli_history, gli_components, gli_explain, gli_recompute, gli_status, gli_methodology, gli_run; D10, RA-1). The idea for 1.0+ versions is a single dynamic tool, query_index(query_type, params), that the model reasons about. It scales better as operations are added, because the tool list the agent has to read stays small (OpenClaw also caps server instructions at 2,000 characters).

## When to Surface

**Trigger:** when planning a post-v1 milestone (v1.1 or later), or when the set of agent-facing operations grows beyond the eight fixed tools.

## Constraints to Keep (from the owner's decisions)

- Any dynamic tool must route through the same operations layer as REST, MCP and the CLI (D10), not a second implementation.
- gli_run stays privileged behind the static bearer token (D-07, D11); a dynamic tool must not become a way around it.
- Every response carries the standing line (D12).
- Schemas stay generated from the same pydantic models (RA-2); a schema-parity test must cover the dynamic tool's query_type and params.
- The eight named tools remain the v1.0 contract; this is an addition or later replacement, decided in its own milestone.

## Scope Estimate

**Unknown** — run `/gsd-capture --seed --enrich SEED-261125-btf` to estimate effort.

## Breadcrumbs

- BUILD_BRIEF.md D10 and R-A1 (the eight operations), .planning/phases/05-interfaces-and-packaging-brief-phase-4/05-CONTEXT.md (D-06, D-07)
- docs/GLI-design-report.md interface table (around lines 100 to 113)

## Notes

Captured on 2026-11-25 from the owner's note during Phase 5 planning. Not in scope for Phase 5.
