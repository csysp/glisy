---
gsd_state_version: '1.0'
status: planning
progress:
  total_phases: 6
  completed_phases: 0
  total_plans: 0
  completed_plans: 0
  percent: 0
---

# Project State

## Project Reference

See: .planning/PROJECT.md (updated 2026-11-16)

**Core value:** Every published index value is reproducible from a versioned formula and the exact stored data vintages it used, a conditions gauge of where liquidity growth stands relative to the last ten years, never an asserted score.
**Current focus:** Phase 0 - Source smoke tests

## Current Position

Phase: 0 of 5 (Source smoke tests; six phases, numbered 0-5)
Plan: 0 of TBD in current phase
Status: Ready to plan
Last activity: 2026-11-16 - Roadmap created (six fixed phases, 19/19 v1 requirements mapped)

Progress: [░░░░░░░░░░] 0%

## Performance Metrics

**Velocity:**
- Total plans completed: 0
- Average duration: - min
- Total execution time: 0.0 hours

**By Phase:**

| Phase | Plans | Total | Avg/Plan |
|-------|-------|-------|----------|
| - | - | - | - |

**Recent Trend:**
- Last 5 plans: -
- Trend: -

*Updated after each plan completion*

## Accumulated Context

### Decisions

Decisions are logged in PROJECT.md Key Decisions table and in docs/DECISIONS.md.
Recent decisions affecting current work:

- [Roadmap]: Exactly six phases, 0-5, fixed by BUILD_BRIEF.md section 8; gates G1 (after 0), G2 (after 1), G3 (after 2), none (3), G4 (4, before deployment), G5 (5, before retiring the legacy agent)
- [Roadmap]: Phases 0-2 are research; no server code before G2 is approved
- [Roadmap]: Requirements delivered in Phases 1 (2), 3 (10), 4 (6) and 5 (1); Phases 0 and 2 deliver none, their exit tests are documents
- [Kickoff]: Phase 0 runs from the cloud container via the `glisy` environment; FRED key is a proxy-injected Bearer secret (v1 API rejects header-only, v2 accepts)

### Pending Todos

None yet.

### Blockers/Concerns

- [Phase 0]: FRED route for the US leg and ALFRED backfill is unresolved from this container (v1 needs the key as a URL parameter; v2 accepted the Bearer header). Resolve and record in docs/SOURCES.md.
- [Phase 0]: A pillar input with no working source (China M2 and PBOC assets are the fragile ones) is a G1 stop; terms of use that forbid the intended use are a stop.
- [Owner decisions open, not resolved by the roadmap]: httpx vs httpx2 (Phase 0 check, decide before Phase 3); confirm a pure no-I/O `gli.core` in Phase 1 reads "no server code before G2" correctly (confirm at G1); formula ambiguity S1 window (before Phase 1 code); Python version floor; goldens licensing; Flash definition S8 (after Phase 0 lags); D7 history reading, D9 vintage-link reading and D6 regime-change storage (Phase 3); base image SQLite choice and dead-man out-of-process observer (Phase 4, G4).

## Deferred Items

Items acknowledged and deferred at milestone close, most recent first:

| Category | Item | Status | Deferred At | Milestone |
|----------|------|--------|-------------|-----------|
| *(none)* | | | | |

## Session Continuity

Last session: 2026-11-16
Stopped at: Roadmap and state initialised; ready to plan Phase 0
Resume file: None
