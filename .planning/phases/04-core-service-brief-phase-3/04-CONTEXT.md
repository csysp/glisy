# Phase 4: Core service (brief phase 3) - Context

**Gathered:** 2026-11-24
**Status:** Ready for planning

<domain>
## Phase Boundary

A command-line service (library plus CLI, no HTTP surface) that fetches the four sources (FRED/ALFRED, ECB, BOJ, PBOC), stores append-only vintages with raw payloads, computes and stores immutable prints from the frozen methodology `GLI v1.0`, and can prove every print is re-derivable (`gli verify`). Requirements: RD-1 to RD-4, RI-3, RI-4, RS-1, RS-2, RO-3, RQ-1. Exit test: the golden files reproduce within the stated tolerance, and a replayed vintage reproduces a stored print. Interfaces (REST, MCP, chart, webhook, scheduler, image) belong to Phase 5.

Server code is now allowed: G2 approved, G3 approved 2026-11-24 (DECISIONS K112), validation v2 closed with the standing line `The index has not been shown to forecast returns.` in force (D12).

</domain>

<decisions>
## Implementation Decisions

### History and print links (owner answers, 2026-11-24)
- **D-01:** Pre-service months (2014 to today) are stored as `kind='final'`, `origin='backfill'` with an explicit `vintage_basis`. They are never presented as live official prints, and no fifth status is introduced (a reading of D7). Every back-test output says it comes from backfill (RD-4). They do not count toward Phase 6's "three Preliminary-to-Final revisions". — **Reversibility:** one-way — the stored schema values and the verify rules depend on it; undoing needs a migration of stored prints.
- **D-02:** A print links to the observation vintages it used by an observation high-water mark, a `known_at` cutoff and policy, plus a per-series digest table (about 12 rows per print), not one link row per observation (a reading of D9). Replay recomputes from stored observations up to that mark. — **Reversibility:** one-way — the schema and the replay contract rest on it.
- **D-03:** "Two consecutive official prints" for a regime change (D6) is derived on read from stored prints, not stored on each print. — **Reversibility:** reversible — nothing stored depends on it.
- **D-04:** Flash is "whatever is complete, remainder carried": it uses every input that has arrived, carries the last growth rate for the rest, reports `fresh_weight_share`, and is flagged `degraded` naming each carried or stale input (S8, RI-3, RI-4). Real BOJ and H.4.1 release lags recorded in Phase 1 (`docs/SOURCES.md`) set the calendar; the planner confirms them.

### Dependencies and layout
- **D-05:** Runtime dependencies are `httpx2` (K24, owner choice 2026-11-23), pandas, numpy, `pydantic` and `tzdata`, plus stdlib sqlite3, argparse and `fcntl`. FastAPI, `mcp` and `uvicorn` arrive in Phase 5. `scipy`, `statsmodels`, notebooks and matplotlib stay in the research group and never enter the image. `pyproject.toml` and `uv.lock` change in this phase for the first time since Phase 3 (record in DECISIONS). `requires-python >= 3.12`.
- **D-06:** The formula is ported once into a new `src/gli` package, driven by `methodology/gli-v1.0.toml` (hash checked on load; a changed file is refused). The frozen research copy `research/phase1/liqindex` and the independent oracle `tests/oracle` stay untouched and act as checks: the goldens must reproduce from `src/gli` and agree with both. K36 (no `src/gli` before G2) is lifted by G2 and G3 approval. — **Reversibility:** costly — the package name and layout are referenced everywhere.

### FRED key and live data
- **D-07:** No FRED API key exists. The key is read only from an environment variable or a mounted file (RO-3); it never appears in the repo, logs, stored fetch records or fixtures. ALFRED backfill is built and proven offline from recorded ALFRED fixtures. The owner adds the key to the `glisy` environment (credential form) later, and one live backfill then runs; Phase 4 does not block on it. The opt-in canary is built but not part of the default test run, and runs live only when the owner allows it.
- **D-08:** Standing data rules carried from owner decisions: use official free endpoints; cache every fetch and never loop over FRED (K30 stance); 2 s politeness per host; comply with each publisher's free-use policy (K29, obligations implemented at G4); fair use assumed (2026-11-23). The recorder's scrub check and allowed-host list govern all network use.

### Process
- **D-09:** Phase 4 has no gate. When its exit test passes, work stays on `claude/admiring-meitner-yupx2k` and the owner merges to `main` (main has the owner's other changes); nothing is pushed to or merged into main by the agent. Work continues into Phase 5 on the feature branch as instructed.

### Settled earlier and carried forward (not reopened)
- D1 to D12 of the brief (first-party core, Python, one SQLite file in WAL mode, GLI v1.0, four statuses, `synthetic dollar index` naming, append-only storage, single-package `gli`, localhost bind, standing disclaimer line).
- Fixtures-first offline tests (`httpx2.MockTransport` over `tests/fixtures*`), connectors with named fallbacks, unit and plausibility-band asserts (a x1000 error is rejected), retry with backoff, failure isolation, PBOC links from the index page and parsed by row label, a manual-override command.
- China M2 / PBOC total assets keep the BIS x10 basis for now (K100); Japan M2 from FRED `MYAGM2JPM189S` (K25); PBOC treated as any API (K28); ICE files stay (K27). SQLite system library at least 3.51.3 for the image (a Phase 5 concern, the store must not rely on a newer API).

### Claude's Discretion
- Schema column details, table names, migration mechanism, module layout inside `src/gli`, CLI flag details, retry and lock-file specifics, and fixture-to-connector mapping, within the decisions above and the design report's schema principles.
- Spike choices for ALFRED realtime-range pagination and row shape, the planner's completeness predicate, and the SQLite source decision (research flag: partial).

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Contract and spec
- `BUILD_BRIEF.md` — locked decisions D1 to D12, requirements, phases, rules of work (sections 5, 7, 8, 10)
- `docs/GLI-design-report.md` — formula, series, calendar, schema, interfaces
- `docs/DECISIONS.md` — K1 to K112; especially K6 (Phase 4 no gate), K24 and K100 (httpx2), K25, K27 to K30, K33 to K36, K53, K67 to K69, K100, K112
- `.planning/ROADMAP.md` (Phase 4 section) and `.planning/REQUIREMENTS.md`

### Research for this phase
- `.planning/research/ARCHITECTURE.md` — components, status machine, schema, S8, S12, S13
- `.planning/research/SUMMARY.md`, `STACK.md`, `PITFALLS.md`, `FEATURES.md`
- `docs/SOURCES.md` — endpoints, units, release lags, terms of use per source
- `research/phase0/series_catalog.json` — draft series catalog (twelve inputs, bands, lags)
- `research/phase0/recorder.py`, `research/phase0/clients.py`, `research/phase0/scrub_check.py` — recorder, clients and the secret scan
- `research/phase1/followup/FINDINGS.md` — Japan M2, PBOC recovered tables, ECB FM, Fed releases

### Frozen formula and proof
- `methodology/gli-v1.0.toml` and `.sha256` — frozen (SHA-256 829b5693...800f8c)
- `research/phase1/liqindex/` — frozen research implementation; `research/phase1/liqio/methodology_file.py` loader pattern
- `tests/oracle/` — independent oracle; `tests/golden/gli-v1.0/` — golden tiers (hand, synthetic, real, cases) and manifest
- `docs/PROTOTYPE.md` — behaviour on real history; `docs/VALIDATION.md` — validation (standing line)

### Fixtures
- `tests/fixtures/{fred,alfred,ecb,boj,pboc,bis,fed,treasury,nyfed,dbnomics,akshare,foundation,terms,ice}/`, `tests/fixtures_history/{boj2,ecb2,fed2,pboc2}`

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- `research/phase0/recorder.py` (redacting recorder, sidecar SHA-256), `clients.py` (httpx/httpx2 parity clients), `parse_pboc.py`: patterns for connectors and the PBOC row-label parser.
- `research/phase1/liqindex/` and `liqio/`: formula and methodology-file loader to port; `goldens.py`, `freeze.py` for the golden tolerance and manifest rules.
- `research/phase0/scrub_check.py`: the secret scan to extend over `src/gli` and stored fetch records.

### Established Patterns
- Offline tests from recorded fixtures with sidecar hashes; request budgets and 2 s politeness; hash-pinned frozen files with refuse-on-change loaders; generated docs with no typed numbers; git-ancestry ordering tests for pre-registered files.
- No `src/` directory exists yet; `pyproject.toml` has `dependencies = []` and a `research` group (`gli-phase0-research` is not the service package).

### Integration Points
- New `src/gli` package, `pyproject.toml` runtime dependencies and a `gli` console script; tests under a new `tests/` area using the same fixtures; `docs/DECISIONS.md` rows from K113.

</code_context>

<specifics>
## Specific Ideas

- Every stored print and every back-test output states its origin (live, or backfill) and its vintage basis.
- The `gli verify` exit is non-zero and names the print on any mismatch, and must be shown failing on a deliberately corrupted print.
- No specific UI: library plus CLI only.

</specifics>

<deferred>
## Deferred Ideas

- Band-trigger (empirical percentile bands) as a v1.1 candidate: parked until after the parallel run (K100).
- Opt-in live canary runs and the one-time live ALFRED backfill: wait for the FRED key.
- Cross-architecture (ARM64) reproduction: tested when an ARM64 environment exists; may complete in Phase 5.
- Deployment host (G4), K29 release obligations (G4), PBOC 2011 to 2014 pages, ECB equity-index history length, akshare host decision, China M2 single-source review.

</deferred>

---

*Phase: 4-Core service (brief phase 3)*
*Context gathered: 2026-11-24*
