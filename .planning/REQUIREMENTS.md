# Requirements: Global Liquidity Index (GLI) service

**Defined:** 2026-11-16
**Core Value:** Every published index value is reproducible from a versioned formula and the exact stored data vintages it used — a conditions gauge, never an asserted score.

**Source of truth:** `BUILD_BRIEF.md` section 7. The requirement set is locked by the brief; nothing here adds v1 scope.

**ID convention:** GSD's tooling only recognises IDs shaped `LETTERS-NUMBER`, which the brief's `R-D1` style does not match. Each requirement therefore carries a GSD ID that drops the first hyphen (`RD-1`) and names the brief ID it stands for (`R-D1`). The mapping is one-to-one and is recorded in `docs/DECISIONS.md` (K10).

## v1 Requirements

### Data

- [x] **RD-1** (brief R-D1): Connectors exist for FRED, the ECB Data Portal, the BOJ API and the PBOC tables, using plain HTTP, and each has the fallback named in the design report.
- [x] **RD-2** (brief R-D2): Each connector asserts units and a plausibility band, retries with backoff, and fails without blocking the others.
- [x] **RD-3** (brief R-D3): The PBOC connector finds links from the index page, parses by row label, and has a manual-override command.
- [x] **RD-4** (brief R-D4): US history is backfilled from ALFRED vintages; other sources start vintages at first fetch, and every back-test output says so.

### Index

- [x] **RI-1** (brief R-I1): GLI v1.0 is implemented once, driven by a versioned methodology file stored with its hash.
- [x] **RI-2** (brief R-I2): Golden input and output files pin the formula, in a language-neutral format (CSV or JSON).
- [x] **RI-3** (brief R-I3): Nowcast rules follow the report: stale inputs carry their last growth rate, the yardstick is frozen at the last official month, and the share of weight on fresh data is reported.
- [x] **RI-4** (brief R-I4): A print is flagged degraded when an input is carried or stale, and names which.

### Store

- [x] **RS-1** (brief R-S1): The schema follows the report; `gli verify` recomputes every stored print and fails loudly on any mismatch.
- [x] **RS-2** (brief R-S2): `gli run` is idempotent, holds a single-run lock, and catches up on boot.

### Interfaces

- [ ] **RA-1** (brief R-A1): The eight operations in the report's interface table are available with the same names and JSON across REST, MCP and CLI.
- [ ] **RA-2** (brief R-A2): OpenAPI and MCP tool schemas are generated from the same data models.
- [ ] **RA-3** (brief R-A3): One embedded HTML chart page, a stored SVG per official print, and one outbound webhook for the Monday update and failure alerts.

### Operations

- [ ] **RO-1** (brief R-O1): An in-process scheduler runs the service, and `gli run` can be triggered by host cron or an OpenClaw automation.
- [ ] **RO-2** (brief R-O2): A failure notice is sent on a failed run, and a dead-man alert fires when no run succeeds for several days.
- [x] **RO-3** (brief R-O3): Secrets come from environment or a mounted file; nothing secret is in the repo, the image, logs or `.planning/`.
- [ ] **RO-4** (brief R-O4): Dependencies are locked, the base image is pinned by digest, and system SQLite is at least 3.51.3.

### Quality

- [x] **RQ-1** (brief R-Q1): Tests run offline from recorded HTTP fixtures; a separate, opt-in canary hits live sources.
- [ ] **RQ-2** (brief R-Q2): A README and a runbook contain only commands that exist in the code.

## v2 Requirements

Deferred. Not in the current roadmap; none may be pulled into v1 without the owner.

### Possible later additions (from research)

- **V2-1**: A revision-size statistics view over the published Preliminary-to-Final history.
- **V2-2**: A machine-readable release calendar.
- **V2-3**: Break-adjusted or seasonally adjusted inputs (would be a new methodology version with an overlap period).
- **V2-4**: An OpenBB or FRED MCP sidecar for agents' exploratory questions.
- **V2-5**: A Rust port of the daemon, once the methodology has survived a year of live prints unchanged.

## Out of Scope

| Feature | Reason |
|---------|--------|
| The AMMI index from the source dossier | Brief section 6 |
| Any trading signal, price alert or forecast claim | Brief section 6; the index has not been shown to forecast returns (D12) |
| Matching, splicing or calibrating to the legacy scores | Brief section 6; legacy numbers are non-reproducible and retired |
| An OpenBB or FRED MCP sidecar in v1 | Brief section 6 |
| A Rust implementation in v1 | Brief section 6; D2 |
| Grafana or any dashboard beyond the single built-in chart page | Brief section 6 |
| Public publication of any kind | Brief section 6; private service, source terms not cleared for redistribution |
| Labelling the dollar pillar "DXY" or "USDX" | D8 |
| OAuth on the MCP surface | D11; single-user tailnet |

## Traceability

Filled in by roadmap creation (2026-11-16). Each requirement maps to exactly one phase of brief section 8, the phase where it is delivered and verified. Phases 1 (Source smoke tests) and 2 (Validation) deliver no requirement outright: their exit tests are documents (`docs/SOURCES.md`, `docs/VALIDATION.md`).

| Requirement | Phase | Status |
|-------------|-------|--------|
| RD-1 | Phase 4 | Complete |
| RD-2 | Phase 4 | Complete |
| RD-3 | Phase 4 | Complete |
| RD-4 | Phase 4 | Complete |
| RI-1 | Phase 2 | Complete |
| RI-2 | Phase 2 | Complete |
| RI-3 | Phase 4 | Complete |
| RI-4 | Phase 4 | Complete |
| RS-1 | Phase 4 | Complete |
| RS-2 | Phase 4 | Complete |
| RA-1 | Phase 5 | Pending |
| RA-2 | Phase 5 | Pending |
| RA-3 | Phase 5 | Pending |
| RO-1 | Phase 5 | Pending |
| RO-2 | Phase 5 | Pending |
| RO-3 | Phase 4 | Complete |
| RO-4 | Phase 5 | Pending |
| RQ-1 | Phase 4 | Complete |
| RQ-2 | Phase 6 | Pending |

**Coverage:**
- v1 requirements: 19 total
- Mapped to phases: 19 (Phase 2: 2, Phase 4: 10, Phase 5: 6, Phase 6: 1; Phases 1 and 3: 0 by design)
- Unmapped: 0 ✓

---
*Requirements defined: 2026-11-16*
*Last updated: 2026-11-16 after roadmap creation (traceability filled)*
