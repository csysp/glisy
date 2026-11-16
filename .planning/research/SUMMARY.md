# Project Research Summary

**Project:** Global Liquidity Index (GLI) service
**Domain:** Self-hosted, single-owner composite-index data service (central-bank liquidity; Python, pandas/numpy, SQLite vintage store, REST + MCP + CLI)
**Researched:** 2026-11-16
**Confidence:** MEDIUM overall (versions HIGH; source behaviour, release calendars, index behaviour and several library mechanics UNVERIFIED until phase 0 and 1 run)

Detail lives in STACK.md, FEATURES.md, ARCHITECTURE.md and PITFALLS.md in this directory. The roadmap is fixed by BUILD_BRIEF.md section 8 (six phases, 0 to 5, gates G1 to G5) and decisions D1 to D12 are locked. Nothing here reopens either; conflicts are listed under "Needs owner decision".

## Executive Summary

GLI is a small, deterministic data product: four heterogeneous public sources (FRED/ALFRED, ECB, BOJ, a scraped PBOC page) feed one fixed formula (growth signals, rolling 120-month robust z, 40/35/25 composite, 100*Phi(Z)). The result is stored as immutable prints and served identically over REST, MCP and CLI. The core value is reproducibility: every print must be re-derivable from the methodology file hash and the exact data vintages. Research agrees on how to build this. Keep the formula as one pure library (`gli.core`, no I/O, one vectorised pipeline where a print is the last row), keep storage bitemporal and append-only with change-only inserts, make all three surfaces thin loops over one operation registry built from shared pydantic models, and make the runner the only writer under an `flock`.

The risk is not in the service code. It is in unverified inputs and in the formula's behaviour: no API has been called, the formula has never run on real data, and the report's series identifiers, units, time bases and release calendars are leads only. The highest-ranked pitfalls are all data-semantics errors that pass "does it parse" checks: unit and scale mismatches (USD millions vs billions, the TGA scale switch), mixed time bases (Wednesday levels vs month-end vs monthly average), look-ahead from current-vintage back-tests, and a fragile PBOC scrape. The yardstick artefacts (MAD collapse, 2020-23 window contamination, double clipping) and validation hygiene (no returns data in phase 1, publication-lag-aware information set in phase 2) follow. The mitigation is process: close the unverified list in phase 0 with recorded fixtures, freeze the methodology and goldens at G2 before any returns data is opened, and keep the oracle for goldens independent of the code under test.

Stack research found three items that touch the brief's wording and one that touches R-O4 on the standard base image (see "Needs owner decision"). Otherwise the stack is conventional and current: Python 3.14 (>=3.12), FastAPI 0.163.1, uvicorn, `mcp` 2.3.0 pinned exactly, pandas 3.1.1, numpy 2.5.5, uv lockfile, stdlib SQLite/argparse/`html.parser`/`fcntl.flock`, no scheduler library. Versions were read from PyPI and Docker Hub on 2026-11-16; behaviour of the young `httpx2` package and of the `mcp` 2.x mounting/lifespan details is unverified until exercised.

## Needs owner decision

These are places where research conflicts with, or reads, the brief's wording. None is resolved here. Each should be recorded in `docs/DECISIONS.md` once decided.

1. **HTTP client: `httpx` (brief section 10, PROJECT.md constraint) vs `httpx2`.** STACK.md finds `httpx` last released 0.28.1 (2024-12-06), 1.0 still dev builds, and Pydantic stewarding a successor `httpx2` (2.16.2, first release 2026-05-11, `import httpx2`). `mcp` 2.x and FastAPI's `standard` extra already depend on `httpx2`. Recommendation in research: `httpx2`, pinned exactly. Fallback: `httpx==0.28.1`, in which case the image carries two HTTP clients. D1 to D12 do not lock the client, but the brief and PROJECT.md name `httpx` in the runtime-dependency list. Related: `respx` and `pytest-httpx` are bound to `httpx` and unusable with `httpx2`; the recommended test route is `MockTransport` plus recorded fixtures. Package is young; API parity with httpx on the four sources is UNVERIFIED (check in phase 0).
2. **R-O4 on the standard base image.** R-O4 requires "system SQLite at least 3.51.3". STACK.md reports `python:3.14-slim` (Debian trixie) ships libsqlite3 3.46.1 (third-party reports, MEDIUM) and so fails R-O4. Recommended: `python:3.14-alpine3.24` pinned by digest (sqlite-libs 3.53.x per Repology, UNVERIFIED inside the image because Docker could not be run during research), or a uv-managed Python bundling SQLite (reported 3.53.1). The latter needs the owner to accept that "system SQLite" means the bundled library. Either way: assert `sqlite3.sqlite_version_info >= (3, 51, 3)` at startup and in the image build. Backports (3.44.6, 3.50.7) and distro patches may make a pure version check false-negative; unverified. Note also that D3 says multi-arch, and the base image choice is a phase 4 / G4 item.
3. **Runtime dependency list beyond the brief's list.** Brief names `httpx`, FastAPI, `mcp`, pandas, numpy, stdlib SQLite. Research adds `uvicorn` (FastAPI ships no server; `mcp` already requires it), `pydantic` (arrives via FastAPI/`mcp`, to be pinned), and `tzdata` (Alpine/slim have no tz database; needed for `America/New_York` and CET release arithmetic). Recommended as clarifications, not new capabilities. Scipy stays out (use `math.erf`).
4. **Python version.** Not locked by the brief beyond "3.12 or later". Research recommends `requires-python >=3.12`, image on 3.14, CI on 3.13 and 3.14. Low-stakes, but confirm.
5. **"No server code before G2" vs `gli.core` created in phase 1.** ARCHITECTURE.md argues the formula must exist exactly once, so the phase 1 notebook should be the first author of the pure `gli.core` library (no I/O), with phase 3 only wrapping it. This reads the brief's "no server code" as excluding services, not a pure library. Recommended reading is stated; the owner should confirm, since the brief's wording is stricter.
6. **Reading of D7 for history (S12).** Pre-service months (2014 to present) are stored as `kind='final'`, `origin='backfill'`, with an explicit `vintage_basis`, never presented as live official prints; no fifth status. Flagged because it is an interpretation of D7's four statuses.
7. **Reading of D9 "link to the observation vintages they used" (S13).** Recommended: a print stores an observation high-water mark, `known_at` cutoff and policy, plus a 12-row per-series digest table, rather than one link row per observation (about 25,000 per print). Interpretation of D9; confirm.
8. **Regime change storage vs derivation (D6).** ARCHITECTURE.md derives the "two consecutive official prints" rule on read (so a print stays a pure function of methodology plus inputs). PITFALLS.md UX table says "implemented in the stored status". The two documents conflict; research favours derive-on-read. D6 is locked as a rule, not as a storage choice, so this is an owner/phase 3 confirmation.
9. **Dead-man alert (R-O2) needs an out-of-process observer.** A dead process cannot alert about itself. Both ARCHITECTURE.md and PITFALLS.md recommend a heartbeat ping plus failure notice with the receiver (or a host cron / OpenClaw automation polling `/v1/freshness`) alerting on absence. This depends on the owner-supplied webhook target (brief section 11, phase 4) and goes slightly beyond "in-process scheduler" wording in R-O1.
10. **Formula ambiguity S1 (two-stage standardisation window).** The report's wording admits two readings. ARCHITECTURE.md argues only the window-local reading fits the stated calendar (inputs 2003-01, growth 2004-01, first print 2014-01), and recommends fixing it in DECISIONS.md before phase 1 code. D4 and the report are the specification; this is a clarification the owner may want to approve rather than a change, and any later change goes through G2.
11. **Report inconsistency S8.** The Flash is described as containing BOJ data, but the report's own October example puts the Flash on 2 November with BOJ assets arriving by 4 November. Recommendation: define Flash as "whatever is complete, remainder carried, `fresh_weight_share` and `degraded` say which". Confirm after phase 0 records real lags.
12. **Licensing of committed goldens.** Real-data goldens put FRED/ECB/BOJ/PBOC values into the repo while redistribution terms are uncleared. Research suggests keeping the repo private and preferring primary-source ECB over copyrighted FRED mirrors in goldens. Owner call, also a possible G1 "terms of use" stop.

## Key Findings

### Recommended Stack

Minimal, current, pinned. `uv.lock` committed; exact pins for `mcp`, `fastapi`, `pandas`, HTTP client. Research tools (`statsmodels`, `scipy`, `matplotlib`, `jupyterlab`) in a `research` extra, excluded from the image. No scheduler library: an asyncio tick loop (15 minutes, plus boot) calling an idempotent `run_if_due()` under a file lock is enough because runs are idempotent and level-triggered. See STACK.md.

**Core technologies:**
- Python 3.14 (`>=3.12`): runtime; numpy 2.5.5 and pandas 3.1.1 ship cp314 musllinux wheels (verified on PyPI).
- FastAPI 0.163.1 plus plain uvicorn 0.54.0: REST `/v1` and OpenAPI; not `fastapi[standard]`.
- `mcp` 2.3.0 (pin exactly): MCP tools over Streamable HTTP and stdio; 1.x import paths are gone (`MCPServer`, not `FastMCP`); confined to one module (D10).
- Pydantic 2.14.3: one model set generating OpenAPI and MCP tool schemas (R-A2).
- pandas 3.1.1 and numpy 2.5.5: formula; `Phi` via `math.erf`; pandas 3 gotchas (copy-on-write, `str` dtype, inferred datetime resolution, `ME`/`QE` aliases) from secondary sources only.
- SQLite via stdlib, WAL, `isolation_level=None` with explicit `BEGIN IMMEDIATE`; version floor 3.51.3 (WAL-reset corruption bug in 3.7.0 to 3.51.2, backports 3.44.6 and 3.50.7).
- HTTP client: `httpx2` 2.16.2 recommended, see "Needs owner decision" item 1.
- stdlib: `argparse` (CLI), `html.parser` (PBOC; a real PBOC page was fetched and parsed during research), `fcntl.flock` (single-run lock), string-built SVG (deterministic), `tzdata`.
- Dev: pytest, ruff, mypy; `MockTransport` plus recorded fixtures instead of respx/pytest-httpx; secrets scrubbed from fixtures.

### Expected Features

The v1 scope is the brief's locked R-ID set; research adds no v1 scope. FEATURES.md confirms the set matches or exceeds what comparable publishers (Chicago Fed NFCI, BIS, CrossBorder, OFR) provide beside their number: methodology, input trail, revision policy, release cadence. It is stricter than peers on vintages (`asof`), degraded flags and reproducibility.

**Must have (table stakes, all locked v1):**
- Data: R-D1 to R-D4 (four connectors with fallbacks, units/plausibility/retry/isolation, PBOC scrape with manual override as a labelled observation, ALFRED vintages and honest back-test labelling). R-D3 PBOC is the highest-risk item.
- Index: R-I1 to R-I4 (one implementation driven by a hashed methodology file, language-neutral goldens, nowcast rules, degraded flag naming carried inputs).
- Store: R-S1 (`gli verify`, the core-value feature), R-S2 (idempotent run, lock, catch-up).
- Interfaces: R-A1 to R-A3 (eight operations over three surfaces, generated schemas, one chart page, SVG per official print, one webhook).
- Operations and quality: R-O1 to R-O4, R-Q1, R-Q2.

**Should have (v1.x or v2 candidates, not v1):**
- Revision-size statistics view once about 6 to 12 Preliminary-to-Final revisions exist.
- Contribution-over-time chart inside the existing page; machine-readable release calendar.

**Defer (v2+):**
- Break-adjusted or seasonally adjusted inputs (methodology v1.1 with overlap), annual source-revision application, BIS/DBnomics cross-checks (terms unchecked), OpenBB/FRED sidecar.

**Anti-features (do not build):** forecast or trading signal, legacy splicing, public publication, "DXY"/"USDX" labels (add a grep lint test), extra dashboards, silent source substitution, history overwrites, persisted `recompute`, implicit methodology edits, OAuth, intraday refresh, a second formula implementation.

### Architecture Approach

One package, one process, one SQLite file. Dependencies point down; `core` is pure and imports nothing from the layers above (enforce with an import-boundary test). Adapters (CLI, REST, MCP, scheduler) are thin loops over an operation registry of eight operations built from pydantic models. The runner is the only writer; every other consumer opens the DB read-only. Writes are level-triggered: a planner computes "what should exist but does not" from store state and `now`, which gives catch-up on boot, idempotency and DST-safety with one mechanism. See ARCHITECTURE.md for the schema, `inputs_hash` definition, status transitions and golden-file format.

**Major components:**
1. `core/` — methodology load/hash, aggregation, growth, window-local robust z, composite, bands and variants, nowcast/flash modes, manifest and `inputs_hash`, calendar math; the only place the formula exists.
2. `connectors/` — per source `fetch()` (bytes plus redacted request) and pure `parse(bytes)`; units/plausibility assertion, retry, fallback chain, PBOC link discovery and manual override.
3. `store/` — schema, migrations, immutability triggers, writer/reader split, snapshot query `(hwm, asof, policy)`, SQLite version assertion.
4. `runner` / `planner` / `scheduler` — `flock` single run, per-connector failure isolation, level-triggered planning, asyncio tick calling the sync runner in a thread.
5. `ops` + `models` — eight operations, shared `Envelope` carrying the D12 line, `GliError` taxonomy ("no print yet" never looks like a fault); `api/rest.py`, `mcp_server.py` (only importer of `mcp`), `cli.py` are generated or mapped from the registry; a three-surface contract test is the real R-A2 guarantee.
6. `verify` / `notify` / `render` — recompute and replay, outbox-backed webhook and heartbeat, deterministic SVG.

Key patterns: one vectorised pipeline with a print as its last row plus a causality test; bitemporal change-only observations (`obs_date`, `known_at`, `recorded_at`); `inputs_hash` over consumed input values only (never computed floats), outputs compared by tolerance (relative 1e-9) so ARM vs x86 does not false-fail; test-only plain-Python oracle for synthetic goldens.

### Critical Pitfalls

Full list C1 to C25 in PITFALLS.md. The five that most shape the roadmap:

1. **Unit and scale errors that pass parsing (C1)** — USD millions vs billions, the TGA scale switch straddling ALFRED vintages, 100-million-yen and yuan units. Assert units from source metadata, add a month-on-month log-jump quarantine (a 1000x error is about 6.9 in log), keep unit factors versioned in the hashed methodology, test with an x1000 fixture.
2. **Mixed time bases (C2) and look-ahead/false vintage claims (C3)** — record the basis per series, aggregate through one function with minimum-count and partial-month flags; every back-test output states "US = ALFRED vintages, others = as first fetched"; record earliest real vintage per series; the constant-2025-FX weights are 2026 knowledge applied to 2014 prints.
3. **Validation contamination and inference errors (C4 to C7)** — no returns data in the phase 1 notebook, freeze methodology at G2 before returns are loaded, pre-register the information set (returns start after the Preliminary date; lag 0 is contemporaneous), HAC bandwidth, block bootstrap, family size and correction, power statement, no "no relationship" for an underpowered null. List the validation target series (history length, licence) in phase 0; FRED `SP500` ten-year limit is recalled, UNVERIFIED.
4. **Yardstick and construction artefacts (C8 to C12)** — MAD collapse, 2020-23 window contamination, double clipping, effective weights differing from 40/35/25, China M2 dominating pillar 2 at 2025 FX, dollar-pillar direction errors (reproduce the transcript's 101.88 and 103.41 and a +5% dollar test), ECB enlargement steps (2015, 2023, 2026), M2 reclassification and seasonality. Measure all in phase 1 and report at G2 with bootstrap intervals for band occupancy.
5. **Fragile ingestion and secrets (C13 to C15, C22)** — PBOC date-stamped URLs, bilingual and NBSP labels, whole-year files, a fetched file whose year differs from the URL path (observed in research), reachability from the deployment host; FRED v1 key only as URL parameter leaking into httpx logs, exceptions, cassettes and `source_fetch`; ALFRED realtime-range pagination and `.` missing markers. One central redaction wrapper, scrubbed fixtures, secret-scan test.

Also high-severity in service phases: non-reproducible prints (C17: hash inputs not outputs, goldens must not be generated by the code under test), SQLite WAL on volumes and the version gate (C20), scheduling/idempotency/silent death (C21), MCP mounting and Host validation behind Tailscale (C23).

## Implications for Roadmap

The structure below maps research onto the brief's six phases as fixed. No phase is added, merged or reordered. If phase 0 turns up something needing a phase, the brief allows `/gsd-phase --insert`; research did not find a need.

### Phase 0: Source smoke tests (gate G1)
**Rationale:** Everything downstream depends on confirmed identifiers, units, time bases, vintage coverage and release calendars; the report's unverified-items table is the work list. Fixtures recorded here feed phase 1 inputs, phase 3 connector tests and `docs/SOURCES.md`.
**Delivers:** `docs/SOURCES.md` (every unverified row confirmed or replaced), recorded and scrubbed fixtures including failure shapes, a machine-readable draft series catalog (id, source, key, unit, freq, aggregation rule, plausibility band, fallback, release rule), recorder script, decision on the FRED access path.
**Addresses:** R-D1, R-D2 (units and bands recorded), R-D3 (parse one real PBOC table), R-D4 (vintage coverage per series), seeds R-Q1 and R-O3.
**Avoids:** C1, C2, C3, C7, C11 to C16, C22, C25.
**Must resolve in this phase:** FRED v1 vs v2 and the key-free route for the US leg and ALFRED backfill from the container (v1 rejects header-only auth; v2 accepted the Bearer header); BOJ series codes via `getMetadata` (`BS01`/`MD02` unconfirmed) and basis; ECB keys including break-adjusted variants and whether `updatedAfter` works; PBOC label/link behaviour, China M2 machine source (G1 question), reachability from a deployment-like host; actual BOJ and H.4.1 release lags (S8); returns-series source and licence for phase 2; terms of use (a forbidding term is a stop condition); `httpx2` parity check (Needs owner decision 1).
**Research flag:** YES, deeper research needed. This phase is itself the research; plan it per source.

### Phase 1: Notebook prototype (gate G2)
**Rationale:** First time the formula meets real data. Parameters (pillar-1 split, 6/12 blend, 120-month window, plus or minus 3 clip) are tested here and changed only through G2. Per ARCHITECTURE.md, this phase authors the pure `gli.core` library so the formula exists once; confirm that reading (Needs owner decision 5).
**Delivers:** Settled S1 to S4, S6, S7 in DECISIONS.md before code; `gli.core` pure pipeline (aggregate, growth, window-local standardise, composite, modes, manifest/`inputs_hash`) with causality and import-boundary tests; `methodology/gli-v1.0.toml` frozen with hash; research notebooks for variant comparison, band occupancy with bootstrap intervals, pillar correlations, effective weights, MAD and clip diagnostics, China dominance and exclusion sensitivity, seasonality, enlargement steps, 2020 distortion, nowcast/flash error distribution; golden files (real-data tier plus a hand-checkable synthetic tier validated against a test-only plain-Python oracle) committed with `manifest.json`, hashes and tolerances.
**Addresses:** R-I1, R-I2, R-I3, R-I4 (rules defined and golden-pinned), vintage labelling for R-D4.
**Avoids:** C2, C5 (no returns data in this notebook), C8 to C10, C12, C18, C19.
**Gate G2 triggers (from brief):** pillars 1 and 2 correlation above about 0.8, or band occupancy far from 16/15/38/15/16. Define "far from" quantitatively (block-bootstrap) before running.
**Research flag:** YES (formula behaviour is unknown; measurement protocol must be fixed before looking).

### Phase 2: Validation (gate G3)
**Rationale:** The standing D12 disclaimer stays until results fix the wording. Protocol is pre-registered before any result is computed, and runs only after the methodology file is frozen.
**Delivers:** Hashed pre-registered protocol config (targets, horizons, lags 0 to 6, nulls, family and correction); `docs/VALIDATION.md` with all lags and all nulls, intervals and a power statement; the disclaimer wording as a single constant to be set after G3.
**Addresses:** D12 wording; supports the "conditions gauge, not signal" framing.
**Avoids:** C4, C5, C6, C7, C24 (wording).
**Uses:** research extra only (`statsmodels`, `scipy`); nothing touches store or adapters; the runtime image must not import `statsmodels` (add a test later).
**Research flag:** YES (HAC bandwidth with overlapping horizons, block bootstrap, small-sample power; information-set definition lagging the Preliminary date).

### Phase 3: Core service (no gate; merges on exit test)
**Rationale:** Library plus CLI, no HTTP, so correctness of ingest, store, planning and verification is established before any network surface exists. Build order from ARCHITECTURE.md: skeleton and config with log redaction; store with immutability triggers and version assertion; raw payload and fetch log; connectors (FRED and ECB first, then BOJ, PBOC last) tested offline over phase 0 fixtures; pure calendar and planner with fake-clock tests; runner with `flock`; ops registry and read operations; `gli backfill`; `verify` and replay; CLI; scheduler tick as a library function with a log-only `Notifier`.
**Delivers:** Connectors with units/plausibility/jump quarantine/retry/isolation/fallback provenance, PBOC with manual override as an appended labelled observation, ALFRED backfill, bitemporal store, level-triggered `gli run` with catch-up, `gli verify` and replay, CLI over the eight operations.
**Addresses:** R-D1 to R-D4, R-S1, R-S2, R-I1 to R-I4 productionised, R-O3, R-Q1 harness; part of R-O1.
**Avoids:** C1, C2 (aggregation function), C13 to C18, C20 (version assertion, backup restore test), C21 (dual-trigger test, frozen-clock DST test), C24 (naming grep test).
**Exit test (brief):** golden files reproduce; a replayed vintage reproduces a stored print. Also tests that stored prints verify across architectures within tolerance.
**Research flag:** PARTIAL. Targeted spikes for ALFRED realtime-range pagination and row shape, the planner's completeness predicate (S10 to S18 settle list), and SQLite source decision. Store, planner and verify follow well-understood patterns; connectors depend on phase 0 evidence.

### Phase 4: Interfaces and packaging (gate G4)
**Rationale:** Thin adapters over a stable registry, then packaging. G4 requires the owner for host, architecture, Tailscale and OpenClaw details; do not touch either host without approval.
**Delivers:** REST generated from the registry (bearer via `hmac.compare_digest` on the privileged operation); `mcp_server.py` on both transports (mounted HTTP with session manager in the host lifespan; Host allow-list for the Tailscale hostname; stdio logging to stderr only; `gli_run` not offered over stdio unless enabled); three-surface contract and schema-parity test; deterministic SVG per official print and the single embedded chart page; outbox webhook with Monday update, failure notice and heartbeat; `gli serve` wiring scheduler plus REST plus MCP with one worker; multi-arch image pinned by digest with SQLite asserted at build and boot; Tailscale Serve; OpenClaw registration and `SKILL.md` naming `gli latest --json` as fallback.
**Addresses:** R-A1, R-A2, R-A3, R-O1, R-O2, R-O4, R-Q2 drafted.
**Avoids:** C20 (image SQLite), C21 (healthcheck, out-of-process heartbeat), C23, C24 (D12 line in all three surfaces and SVG), C25 (webhook and chart content).
**Exit test (brief):** MCP smoke test passes on both transports; image runs on the chosen host.
**Research flag:** YES, short. `mcp` 2.x mounting, lifespan, Host validation and structured output against the pinned version; Alpine vs uv-managed Python decision and verifying SQLite inside the real image; container bind (0.0.0.0 inside, host-loopback publish) with Tailscale Serve.

### Phase 5: Parallel run (gate G5)
**Rationale:** Live evidence the research cannot supply: real release lags, PBOC behaviour from the actual host, real Preliminary-to-Final revisions.
**Delivers:** All four statuses published for three months alongside the legacy agent; weekly opt-in live canary comparing shape (units, last-observation date, label set), not values; recorded planner decisions in the run table; finalised README and runbook with a test that extracts documented commands and checks them against the CLI.
**Addresses:** R-Q1 canary, R-Q2, observation of R-I3 nowcast error against actual revisions; definition of done (`gli verify` on at least three months of live prints, unattended Monday nowcast and monthly official print).
**Avoids:** C13 (canary from real host), C16 (observed release days), C19, C21 (kill-process dead-man test), C22.
**Exit test (brief):** Three Preliminary-to-Final revisions observed and recorded.
**Research flag:** NO new research; operate and observe. Revision-statistics view is a v1.x candidate once about 6 to 12 revisions exist.

### Phase Ordering Rationale

- The order is dictated by dependency: sources and fixtures (0), then formula and goldens (1), then pre-registered validation on the frozen formula (2), then service wrapped around the frozen core (3), adapters and packaging (4), live proof (5).
- `core` born in phase 1 keeps R-I1 true (one implementation) and makes goldens meaningful; the oracle for goldens is the phase 1 notebook plus a test-only reference, never the service.
- Ambiguities that change numbers (S1 window, S2 aggregation rule, S3 edge rules, S4 unit scale placement, S7 mode rules) are settled before phase 1 code; operational ambiguities (S10 to S18) before phase 3 planning.
- Secrets and fixture hygiene start at the first phase 0 recording, because a leaked FRED key in a committed fixture is a high-cost recovery.
- Phase 2 must not see data earlier than the G2 freeze; phase 1 must not load returns.

### Research Flags

Phases likely needing deeper research during planning (`/gsd-plan-phase --research-phase <N>`):
- **Phase 0:** all unverified source behaviour; FRED v1/v2 route, ALFRED coverage and limits, BOJ codes and basis, ECB break-adjusted keys, PBOC reachability, returns source, terms.
- **Phase 1:** diagnostic design (MAD floor policy, effective weights, bootstrap band occupancy, seasonality, 2020 distortion).
- **Phase 2:** inference design (overlapping-horizon HAC, bootstrap, power, information set).
- **Phase 3 (partial):** ALFRED backfill mechanics, SQLite source in the image if not already settled, cross-architecture tolerance policy.
- **Phase 4 (short):** `mcp` 2.x and Tailscale/Host behaviour, image SQLite verification.

Phases with standard patterns (skip dedicated research-phase): **Phase 5** (operate and observe). Within phase 3, schema/store, planner and verify follow established patterns once the settle list is recorded.

## Confidence Assessment

| Area | Confidence | Notes |
|------|------------|-------|
| Stack | MEDIUM-HIGH | Versions read live from PyPI and Docker Hub (HIGH). Base-image SQLite contents from third-party reports (MEDIUM, no Docker daemon). `httpx2` is six months old and API parity unverified. pandas 3 notes from secondary sources. PBOC parsing verified on one real page only. |
| Features | MEDIUM | Requirement set read directly from the brief (HIGH). Peer-practice comparison draws on the report's citations and general knowledge, not re-fetched (MEDIUM; OFR and open-source trackers LOW-MEDIUM). |
| Architecture | MEDIUM-HIGH | Component boundaries, data flow, schema and status machine derive from the brief and report (HIGH). FastAPI/`mcp` mounting, schema parity, `flock` and ALFRED row shape reasoned, not exercised (MEDIUM). S1 and S8 are inconsistencies found by close reading. |
| Pitfalls | MEDIUM | Derived from the documents plus domain knowledge; no live verification performed in the pitfalls pass. Per-item tags in PITFALLS.md; the vintage, release-calendar, WAL and Debian-version claims are recalled, not verified. |

**Overall confidence:** MEDIUM. The service design is well understood; whether the formula behaves, and whether the four sources behave as documented, is not known until phases 0 and 1 run.

### Gaps to Address

- **No data API called yet:** every series identifier, unit, time basis, start date and release date is a lead. Closed by phase 0; never mark an exit test passed on reasoning alone.
- **FRED path for the US leg and ALFRED backfill from the container:** unresolved (v1 rejects header-only key; v2 coverage of vintage queries unconfirmed). Resolve and record in phase 0.
- **China machine source and PBOC reachability from the deployment host:** unknown; G1 stop condition if a pillar has no source.
- **Which series have usable true vintages, and their earliest vintage date:** unknown; drives the back-test labelling.
- **Index behaviour (MAD collapse, clipping share, effective weights, band occupancy, seasonality, enlargement steps):** unknowable before phase 1; thresholds must be pre-declared.
- **Validation target data (series, length, licence):** not in phase 0's stated scope; add it. FRED `SP500` ten-year limit is recalled and UNVERIFIED.
- **SQLite version inside the chosen base image, and whether a distro backport masks the version check:** run `docker run --rm <image> python -c "import sqlite3;print(sqlite3.sqlite_version)"` before pinning (phase 3/4). UNVERIFIED.
- **Starlette `TestClient` HTTP-client dependency (httpx vs httpx2) and `httpx2` parity:** UNVERIFIED; check on first test run.
- **`mcp` 2.x details (session-manager lifespan, Host allow-list, structured output):** read via summaries only; confirm in phase 4 against the pinned version.
- **pandas 3 behaviour and cross-architecture float differences:** secondary sources; golden tolerances stated (relative 1e-9, absolute 1e-12 in the proposed format) and CI on both architectures.
- **Terms of use (FRED, ECB, BOJ, PBOC, ICE dollar-index formulation):** unverified in the report; a term forbidding the intended use is a brief-level stop.
- **Owner-supplied items still open:** FRED key route, webhook target (phase 4), host/architecture/Tailscale/OpenClaw details (G4), optional private GitHub remote.

## Sources

### Primary (HIGH confidence)
- `/home/user/glisy/BUILD_BRIEF.md` and `/home/user/glisy/.planning/PROJECT.md` — locked decisions D1 to D12, requirements, phases, gates, FRED v1/v2 observation of 2026-11-16.
- PyPI JSON API and Docker Hub API, read 2026-11-16 (via STACK.md) — package versions, wheel availability, Python image tags and digests.
- Live fetch and parse of one PBOC "Balance Sheet of Monetary Authority" HTML page, 2026-11-16 (via STACK.md) — structure of that file only.
- sqlite.org WAL bug range and fix version, via search (via STACK.md; direct fetch was blocked).

### Secondary (MEDIUM confidence)
- `/home/user/glisy/docs/GLI-design-report.md` — formula, series table, calendar, schema principles, interface table; its external claims were not re-verified by research.
- MCP Python SDK v2 documentation via summarising fetch; FastAPI release notes via search; pandas 3.0 change summaries (Real Python, InfoQ, heise, community posts).
- Third-party reports on Debian trixie SQLite 3.46.1 and uv-managed Python bundling 3.53.1; Repology/Alpine listings for `sqlite-libs` 3.53.x.
- Chicago Fed NFCI FAQ, CrossBorder Capital note, BIS GLI methodology, open-global-liquidity README as cited in the report (not re-fetched).

### Tertiary (LOW confidence, needs validation)
- Researcher domain knowledge recalled but not fetched: FRED real-time-period and row limits, `.` missing marker, `fredgraph.csv` header naming, FRED `SP500` ten-year limit, May 2020 US M2 reclassification, BOJ 2008 money-stock redefinition, ECB euro-area enlargement dates, httpx INFO-level URL logging, MCP Host-header validation, Debian SQLite package versions.
- OFR Financial Stress Index and open-source net-liquidity tracker practice (general knowledge).

---
*Research completed: 2026-11-16*
*Ready for roadmap: yes*
