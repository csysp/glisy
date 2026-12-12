---
id: SEED-261212-ontology
status: dormant
planted: 2026-12-12
planted_during: Phase 5 G4 host work (owner dev notes)
trigger_when: when the orchestration layer on the OpenClaw host and nodeone is deployed, or when planning Phase 6 integration
scope: unknown
---

# SEED-261212-ontology: How does GLI tie into the ontology and the orchestrator? (open question)

## Why This Matters

Dev note (owner, 2026-12-12): how does this tie into our ontology and orchestrator?

## What I know
- From the architecture sketch the owner pasted on 2026-12-12: the orchestration layer is designed but not deployed. nodeone is planned to host a hub (ontology MCP server on :8700, node sync on :8701) and an executor; five `orch-*` agents each hold their own bearer token for the ontology server; nodes report state to the hub; restart, deploy and drain actions wait for a person.
- GLI runs on the OpenClaw gateway host (`https://<tailnet-name>:8443/mcp`), registered on the owner's gateway as `gli` (read tools) and `gli-run` (run tool with approval).
- I have not read the orchestration repo, so everything below is a proposal, not a fact.

## Candidate shapes to decide between
1. GLI stays a tool server the agents call; the ontology holds a small entity for it (service, host, endpoint, last print) written by the hub's sync agent from `gli_status`.
2. The hub's ontology ingests index prints as observations (read-only, with print id, vintage basis and the standing line); GLI stays the system of record.
3. The orchestrator owns scheduling of `gli_run` (replacing the in-process scheduler); this needs the lock and one-writer behaviour kept and a decision on who holds the run token.

## Open questions
- Which of the three; who holds the run token; whether the five `orch-*` agents get read tools only.
- What the ontology must never store (the index is a conditions gauge, not a forecast; the standing line travels with every value).
- Read the orchestration repo before deciding.

## Scope Estimate

**Unknown**: run `/gsd-capture --seed --enrich SEED-261212-ontology` to estimate effort.
