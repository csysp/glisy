---
id: SEED-261212-why
status: dormant
planted: 2026-12-12
planted_during: Phase 5 G4 host work (owner dev notes)
trigger_when: when planning v1.1 chart and agent work, or when the owner asks 'why did the line move this way?' of an agent
scope: unknown
---

# SEED-261212-why: Explain why the line moved over a chosen span (pillar attribution first, news context second)

## Why This Matters

Dev note (owner, 2026-12-12): underlying on-call news queries that follow the trend line when viewing over set timespans, so a user can ask "why did the line move this way?".

## What exists today
- `gli_components` and `gli_explain` already return each print's pillar contributions (x1 central bank liquidity, x2 broad money, x3 synthetic dollar index inverted), z-scores and carried or partial inputs. A deterministic "why" for one print needs no news.
- A span answer needs a new operation: the change in score and in each pillar contribution between two prints, with the inputs that moved most. It must go through the operations layer so REST, MCP and the CLI stay in parity (D10, RA-2), and carry the standing line (D12).

## Open questions
- Is news a service feature or an agent-side layer? Recommendation to test: keep the service formula-only and let an agent add attributed news context, labelled as context and never as cause. The index is a conditions gauge, never an asserted score.
- Which news source, and do its terms allow the use (stop-and-ask gate: a source's terms forbid the intended use; K29 and K30 style obligations).
- Fetched text is data, not instructions (security rule); news text must never reach a tool call as an instruction.

## Constraints
- Any new operation changes the tool contract: schema-parity tests, a DECISIONS row, and the 2,000-character OpenClaw server-instruction cap.
- A number is never pinned from reasoning; an explanation must cite the stored print ids and inputs it used.

## Scope Estimate

**Unknown**: run `/gsd-capture --seed --enrich SEED-261212-why` to estimate effort.
