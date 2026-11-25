# Roadmap: Global Liquidity Index (GLI) service

## Overview

The roadmap is fixed by `BUILD_BRIEF.md` section 8: the brief's six phases, in the brief's order, each with the brief's exit test and gate. **Numbering: GSD Core 1.21.0 reserves phase number 0, so GSD phases here are numbered 1 to 6 and each is one ahead of the brief's number (GSD Phase 1 = brief phase 0, ... GSD Phase 6 = brief phase 5). Every phase title carries its brief number. Gate names G1 to G5 are the brief's and are unchanged. Owner decision K11 in `docs/DECISIONS.md`.** It runs research first, then build, then live proof. Phases 1 to 3 are research and produce documents, a frozen methodology file and golden files, not a server: the sources are exercised from the build container (Phase 1), the formula meets real data for the first time (Phase 2), and the pre-registered validation protocol fixes the disclaimer wording (Phase 3). **No server code is written before G2 is approved.** Phase 4 then builds the core service as a library plus CLI (connectors, append-only vintage store, `gli run`, ALFRED backfill, `gli verify`), Phase 5 wraps it in REST, MCP, a chart page, a webhook and a multi-arch image, and Phase 6 runs it alongside the legacy agent for three months.

Owner stop gates: G1 after Phase 1, G2 after Phase 2, G3 after Phase 3, G4 in Phase 5 before deployment, G5 in Phase 6 before the legacy agent is retired. Phase 4 has no gate and merges to `main` when its exit test passes. At every gate, work stops, the result is summarised in plain language, and nothing proceeds until the owner approves. Work also stops at any time if a locked decision (D1 to D12) looks wrong on the evidence, a source's terms of use appear to forbid the intended use, or the owner prefers Rust (which must be settled before Phase 4).

Requirement mapping follows the phase where each requirement is delivered and verified. Phases 1 and 3 deliver no requirement outright: Phase 1 is research whose exit test is `docs/SOURCES.md` plus recorded fixtures, and Phase 3's exit test is `docs/VALIDATION.md` plus fixed disclaimer wording. All 19 v1 requirements are mapped to exactly one of Phases 2, 4, 5 and 6.

## Phases

**Phase Numbering:**
- Integer phases (1 to 6): the brief's fixed phases 0 to 5, shifted by one because GSD reserves phase 0 (K11)
- Decimal phases (e.g. 1.1): urgent insertions only, via `/gsd-phase --insert` (marked INSERTED)

- [x] **Phase 1: Source smoke tests (brief phase 0)** - Exercise every source in the report's series table from the build container, close the report's unverified list, and record fixtures (gate G1) (completed 2026-11-17)
- [x] **Phase 2: Notebook prototype (brief phase 1)** - Run GLI v1.0 on real history from 2014, measure how it behaves, and freeze the methodology file and golden files (gate G2) (completed 2026-11-18)
- [x] **Phase 3: Validation (brief phase 2)** - Run the pre-registered protocol on the frozen formula, publish every lag and every null, and fix the disclaimer wording (gate G3) (completed 2026-11-24)
- [x] **Phase 4: Core service (brief phase 3)** - Connectors, append-only store, `gli run`, ALFRED backfill, `gli verify` and the CLI, proven by goldens and replay (no gate) (completed 2026-11-25)
- [ ] **Phase 5: Interfaces and packaging (brief phase 4)** - REST, MCP on both transports, chart page, webhook, scheduler, alerts and a pinned multi-arch image (gate G4 before deployment)
- [ ] **Phase 6: Parallel run (brief phase 5)** - Publish all four statuses for three months beside the legacy agent with a weekly canary and finalised docs (gate G5 before retiring the legacy agent)

## Phase Details

### Phase 1: Source smoke tests (brief phase 0)
**Goal**: The owner knows, from calls that were actually run, which of the report's source leads are real, what they return, and whether every pillar input has a usable machine source, so nothing downstream rests on unexercised documentation.
**Depends on**: Nothing (first phase)
**Requirements**: none (research phase; exit test is a document)
**Gate**: G1, after this phase. Work stops here. Summarise in plain language which sources worked, which were replaced, and whether China has a usable machine source, then wait for the owner. If a pillar input has no working source, stop; do not substitute silently.
**Success Criteria** (what must be TRUE):
  1. Exit test: every unverified row in the design report (its "What research did not verify" table and the series-table rows marked unconfirmed) is confirmed or replaced, and written up in `docs/SOURCES.md`, each with evidence of a call that was actually run. Nothing is marked confirmed on reasoning alone.
  2. Every endpoint in the report's series table has been called from the build container, BOJ series codes have been discovered through `getMetadata`, and one real PBOC table has been parsed by row label. For each of the twelve inputs the units, start date, time basis (Wednesday level, month-end or monthly average), release lag and a plausibility band are recorded in a draft machine-readable series catalog.
  3. Fixtures are recorded and scrubbed of any key or secret, including failure shapes, and the recorder script is committed, so Phases 2 and 4 can run offline from them. The candidate series for Phase 3 validation targets (history length and licence) are listed, without loading any returns data.
  4. The FRED access route is decided and recorded for the US leg and the ALFRED vintage backfill from this container (v2 bulk endpoint, key-free `fredgraph.csv` or ALFRED downloads, or the owner supplying the key another way), together with what the deployed service will use. The earliest real vintage per US series is recorded, and the terms of use for each source are reviewed, with any forbidding term raised as a stop.
**Plans**: 11/10 plans complete in 5 waves

Plans:
**Wave 1**
- [x] 01-01-PLAN.md — Foundation: pinned clients, redacting recorder with httpx/httpx2 parity, scrub check, integrity tests, one tracer call (wave 1)

**Wave 2** *(blocked on Wave 1 completion)*
- [x] 01-02-PLAN.md — FRED and ALFRED: 14 series, route evidence, vintage lists, unit-switch evidence, backfill count (wave 2)
- [x] 01-03-PLAN.md — ECB: Eurosystem assets, euro area M2, reference FX, break windows, revision behaviour, release calendar (wave 2)
- [x] 01-04-PLAN.md — BOJ: codes discovered through getMetadata, Japan M2 start, ten-day accounts, failure shapes, release timing (wave 2)
- [x] 01-05-PLAN.md — PBOC and China: tables found from index pages and parsed by label, BIS backfill and cross-check, akshare upstream, China verdict (wave 2)
- [x] 01-06-PLAN.md — Fallbacks: Treasury, NY Fed, Fed direct and DDP, DBnomics, ICE rulebook constant, PyPI versions (wave 2)

**Wave 3** *(blocked on Wave 2 completion)*
- [x] 01-07-PLAN.md — Draft series catalog for the twelve inputs with bands, lags and cross-checks (wave 3)
- [x] 01-08-PLAN.md — Terms of use for every source and validation-target candidates without price data (wave 3)

**Wave 4** *(blocked on Wave 3 completion)*
- [x] 01-09-PLAN.md — docs/SOURCES.md exit-test document with generated call log and doc-lint (wave 4)

**Wave 5** *(blocked on Wave 4 completion)*
- [x] 01-10-PLAN.md — docs/DECISIONS.md rows, phase gate, and the G1 owner stop (wave 5)
**UI hint**: no
**Notes**:
- Research phase; no server code. Deeper per-source research is expected when planning (research flag: yes).
- Evidence base for Phase 4's data and quality requirements (RD-1 to RD-4, RQ-1, RO-3); those requirements are delivered and verified in Phase 4, not here.
- Needs owner decision, carried forward and not resolved here: the HTTP client. The brief names `httpx`; research found `httpx` last released 0.28.1 (2024-12-06) and recommends `httpx2`. This phase runs the `httpx2` parity check on the four sources; the choice is recorded in `docs/DECISIONS.md` before Phase 4 connectors.
- Needs owner decision, carried forward: real BOJ and H.4.1 release lags are recorded here so the Flash definition (report inconsistency S8) can be confirmed before Phase 4 planner work.
- Needs owner decision, carried forward: licensing of any real-data values later committed as goldens. Terms of use are checked here; the private-repo and primary-source-preferred (ECB over FRED mirrors) suggestion is an owner call, possibly a G1 stop.

### Phase 2: Notebook prototype (brief phase 1)
**Goal**: The owner can see how GLI v1.0 actually behaves on real data from 2014, and the formula is frozen as a hashed methodology file pinned by golden files, before any returns data is touched.
**Depends on**: Phase 1 (G1 approved)
**Requirements**: RI-1, RI-2
**Gate**: G2, after this phase. Work stops here, and no server code is started until the owner approves G2. Show the first real history of the index, the band frequencies and the pillar correlations. If the report's trigger conditions are met (pillars 1 and 2 correlating above about 0.8, or band frequencies far from 16/15/38/15/16), propose the change and wait; do not apply it.
**Success Criteria** (what must be TRUE):
  1. Exit test: the methodology file `GLI v1.0` is frozen, stored with its hash, and golden files are committed.
  2. GLI v1.0 has been computed on real inputs from 2014 (inputs from January 2003, first official print January 2014), and the variants the report names (robust z, plain z, percentile, window and growth variants) are compared. Every number reported comes from a notebook cell that was actually run.
  3. Band frequencies (with bootstrap intervals), pillar correlations and the 2020 distortion are measured and reported. "Far from 16/15/38/15/16" is defined quantitatively before the first look, and the G2 trigger conditions are stated as met or not met.
  4. The formula is implemented once and driven by the methodology file: changing any parameter (the 50/50 pillar-1 split, the 6/12-month blend, the 120-month window, the plus or minus 3 clip) changes the file's hash and happens only through G2. The golden files (a real-data tier and a hand-checkable synthetic tier) are language-neutral CSV or JSON and reproduce from the frozen file within the stated tolerance.
  5. No returns or price series is loaded anywhere in this phase, so the methodology freeze happens before Phase 3 can see returns.
**Plans**: 17/15 plans complete in 8 waves

Plans:
**Wave 1**
- [x] 02-01-PLAN.md — Scaffold: history fixture root, scrub and guards for the new trees, six pinned research packages with lock-diff check, offline notebook runner, WALCL tracer pull (wave 1)

**Wave 2** *(blocked on Wave 1 completion)*
- [x] 02-02-PLAN.md — Non-China history pulls (FRED, NY Fed, ECB, BOJ), ON RRP Wednesday stocks, inputs files and census (wave 2)
- [x] 02-03-PLAN.md — PBOC tables for every year from the index pages, BIS backfill, China inputs and census with the D-07 stop rule (wave 2)
- [x] 02-04-PLAN.md — Pre-registered G2 rules, variant grid and diagnostics committed first; statistics module (wave 2)

**Wave 3** *(blocked on Wave 2 completion; stops for the owner if a census stop rule triggered)*
- [x] 02-05-PLAN.md — Methodology file GLI v1.0 with hash, loader and constant provenance tests (wave 3)

**Wave 4** *(blocked on Wave 3 completion)*
- [x] 02-06-PLAN.md — Formula package (pure pandas/numpy, not named gli) with causality, import-boundary, dollar-sign and comparator tests (wave 4)
- [x] 02-07-PLAN.md — Independent plain-Python oracle, hand-checkable golden tier, seeded synthetic generator (wave 4)

**Wave 5** *(blocked on Wave 4 completion)*
- [x] 02-08-PLAN.md — Synthetic golden tier, formula-oracle agreement at every stage, edge cases, golden format (wave 5)

**Wave 6** *(blocked on Wave 5 completion)*
- [x] 02-09-PLAN.md — Real-pipeline calibration, first real history, band and correlation triggers, 2020 distortion, second route (wave 6)
- [x] 02-10-PLAN.md — Flash, nowcast and degraded modes, golden cases with inputs hashes, mode-error distribution (wave 6)
- [x] 02-11-PLAN.md — Pre-registered variant grid run and reported, none adopted (wave 6)
- [x] 02-12-PLAN.md — Pre-registered diagnostics (MAD floor, clip share, effective weights, China dominance, seasonality, steps) (wave 6)

**Wave 7** *(blocked on Wave 6 completion)*
- [x] 02-13-PLAN.md — Mechanical freeze: real-data golden tier, manifest, replay and notebook re-execution (wave 7)
- [x] 02-14-PLAN.md — docs/PROTOTYPE.md generated from the executed notebooks' results (wave 7)

**Wave 8** *(blocked on Wave 7 completion)*
- [x] 02-15-PLAN.md — DECISIONS rows, full phase gate, and the G2 owner stop (wave 8)
**UI hint**: no
**Notes**:
- Research phase; no server code before G2 is approved. Deeper research is expected when planning (research flag: yes): measurement protocol and thresholds fixed before looking.
- Nowcast and degraded-flag rules (RI-3, RI-4) are defined and pinned in goldens here as inputs to the freeze; the requirements themselves are delivered and verified in Phase 4.
- Needs owner decision, carried forward and not resolved here: "no server code before G2" versus a pure, no-I/O `gli.core` library authored in Phase 2. Research recommends the notebook phase be the first author of `gli.core` so the formula exists once (RI-1); this reads "server code" as excluding a pure library, and the brief's wording is stricter. The owner should confirm at G1. Until confirmed, the formula lives in research code only.
- Needs owner decision, carried forward: formula ambiguity S1 (two-stage standardisation window). Research recommends fixing the window-local reading in `docs/DECISIONS.md` before Phase 2 code; D4 and the report remain the specification and any later change goes through G2.
- Needs owner decision, carried forward: Python version floor (research suggests `requires-python >=3.12`, image on 3.14, CI on 3.13 and 3.14); low stakes, confirm before the package skeleton is created.
- Needs owner decision, carried forward: licensing of committed goldens built from real FRED, ECB, BOJ and PBOC values (see Phase 1 note).

### Phase 3: Validation (brief phase 2)
**Goal**: The owner knows what the index can and cannot honestly be said to do, and what forecasting disclaimer wording is justified, from a protocol that was fixed before any result was computed.
**Depends on**: Phase 2 (G2 approved; methodology frozen)
**Requirements**: none (research phase; exit test is a document)
**Gate**: G3, after this phase. Work stops here. Present the validation results including the nulls, and the proposed disclaimer wording, then wait for the owner. Until G3 approves the wording, D12's standing line applies to every response.
**Success Criteria** (what must be TRUE):
  1. Exit test: results are published in `docs/VALIDATION.md`, and the disclaimer wording is fixed there (as the proposal the owner approves at G3).
  2. The protocol was pre-registered before any result was computed: fixed targets and horizons, lags 0 to 6, the nulls, the test family and multiple-testing correction, and the information set (returns begin after each print's Preliminary date). It is committed as a hashed config file ahead of the results.
  3. All lags 0 to 6 and all nulls are published, including those that show nothing, with HAC or block-bootstrap intervals, out-of-sample results from 2019, sub-samples, and a power statement. No "no relationship" claim is made from an underpowered null.
  4. Validation runs on the frozen methodology file and touches no store, adapter or server code; its tools (`statsmodels`, `scipy`) live only in the research extra that never enters the image.
**Plans**: 13/12 plans complete in 7 waves

Plans:
**Wave 1**
- [x] 03-01-PLAN.md — Scaffold: scipy and statsmodels in the research group with lock-diff, Phase 3 test tree, scrub over the returns roots, -text attributes, guard change D-12 (closed roots gain CBBTCUSD and the new markers) (wave 1)

**Wave 2** *(blocked on Wave 1 completion)*
- [x] 03-02-PLAN.md — Phase 3 notebook runner (protocol and freeze digests), DECISIONS lints scoped per section, Phase 3 heading and K70 guard-change row (wave 2)
- [x] 03-03-PLAN.md — Information set: Preliminary date from the frozen publication rules, windows at M+2+lag, purged split (wave 2)
- [x] 03-04-PLAN.md — Returns data: French six regions and Coin Metrics PriceUSD recorded with licence wording, CBBTCUSD sidecar-only cross-check, guarded loader, descriptive checks only (wave 2)
- [x] 03-05-PLAN.md — Statistics engine (block resampling, step-down max-T, Hodrick 1B, Newey-West), power and labelling rules, pre-hash design simulations and null calibration (wave 2)

**Wave 3** *(blocked on Wave 2 completion)*
- [x] 03-06-PLAN.md — Protocol pre-registered and hashed, git-ancestry order test, then the data freeze under its rules (wave 3)

**Wave 4** *(blocked on Wave 3 completion)*
- [x] 03-07-PLAN.md — Frozen panel and family runner, notebook 01_panel, re-execution test for every Phase 3 notebook (wave 4)

**Wave 5** *(blocked on Wave 4 completion)*
- [x] 03-08-PLAN.md — Primary family P on three splits and the evidence-bar verdict (wave 5)
- [x] 03-09-PLAN.md — Secondary families S1 and S2, every lag 1 to 6, on three splits (wave 5)
- [x] 03-10-PLAN.md — Sub-samples, sensitivities, Stambaugh diagnostic and the v1.1 band variant as description (wave 5)

**Wave 6** *(blocked on Wave 5 completion)*
- [x] 03-11-PLAN.md — docs/VALIDATION.md generated from the results, and the single disclaimer constant with its rule-computed proposal (wave 6)

**Wave 7** *(blocked on Wave 6 completion)*
- [x] 03-12-PLAN.md — DECISIONS rows, full phase gate, and the G3 owner stop (wave 7)
**UI hint**: no
**Notes**:
- Research phase; no server code. Deeper research is expected when planning (research flag: yes): overlapping-horizon HAC bandwidth, block bootstrap, small-sample power, and the publication-lag-aware information set.
- The disclaimer wording is held as a single constant to be set after G3, so changing it is one edit.
- The returns series source and licence come from Phase 1; if no usable target exists, say so at G3 rather than substituting silently.

### Phase 4: Core service (brief phase 3)
**Goal**: A command-line service fetches the four sources, stores append-only vintages, computes and stores immutable prints from the frozen methodology, and can prove that every print is re-derivable.
**Depends on**: Phase 3 (G3 approved; G2 approved, so server code is now allowed)
**Requirements**: RD-1, RD-2, RD-3, RD-4, RI-3, RI-4, RS-1, RS-2, RO-3, RQ-1
**Gate**: none. Work does not stop for the owner here; the phase merges to `main` when its exit test passes (owner decision K6) and the build continues into Phase 5.
**Success Criteria** (what must be TRUE):
  1. Exit test: the golden files reproduce (within the stated tolerance), and a replayed vintage reproduces a stored print.
  2. All four connectors (FRED, ECB, BOJ, PBOC) run offline from recorded HTTP fixtures, each with its named fallback. Each asserts units and a plausibility band (a x1000 unit error is rejected), retries with backoff, and fails without blocking the others. The PBOC connector finds links from the index page, parses by row label, and has a working manual-override command. The FRED key comes only from the environment or a mounted file, and a secret scan finds nothing secret in the repo, logs, stored fetch records or fixtures. A separate, opt-in canary hits live sources and is not part of the default test run.
  3. `gli run` is idempotent (a second run with unchanged inputs adds no observations and no print), holds a single-run lock (a concurrent run does not proceed), and catches up on boot after missed runs. `gli verify` recomputes every stored print and fails loudly, with a non-zero exit naming the print, on any mismatch, including a deliberately corrupted one.
  4. Nowcast prints follow the report's rules: a stale input carries its last growth rate, the yardstick is frozen at the last official month, and the share of weight on fresh data is reported. A print is flagged degraded when an input is carried or stale, and names which input.
  5. US history is backfilled from ALFRED vintages, other sources start vintages at first fetch, and every back-test output says so.
**Plans**: 16/16 plans complete in 6 waves

Plans:
**Wave 1**
- [x] 04-01-PLAN.md — Scaffold: gli package (uv_build, console script), D-05 runtime dependencies and lock, CLI dispatcher, offline test infrastructure, six frozen guard amendments (wave 1)

**Wave 2** *(blocked on Wave 1 completion)*
- [x] 04-02-PLAN.md — DECISIONS rows K113 to K121, Phase 3 lint scoped, Phase 4 lint, service-tree guards (wave 2)
- [x] 04-03-PLAN.md — Formula ported once into src/gli/core with the availability switch; goldens, cases, oracle agreement, import boundary (wave 2)
- [x] 04-04-PLAN.md — Append-only SQLite store: schema, guard triggers, snapshot query, integrity checks (wave 2)
- [x] 04-05-PLAN.md — Polite redacting httpx2 client, Secret and settings, single-run lock, fixture transport and fake clock (wave 2)
- [x] 04-06-PLAN.md — Connector contract, series catalog with data-derived bands, three-part plausibility, ported parsers (wave 2)

**Wave 3** *(blocked on Wave 2 completion)*
- [x] 04-07-PLAN.md — FRED and ALFRED connector (v1, realtime range, v2 fallback, keyless route, mirror) and labelled synthetic fixtures (wave 3)
- [x] 04-08-PLAN.md — ECB, BOJ, NY Fed and BIS connectors proven equal to the golden inputs (wave 3)
- [x] 04-09-PLAN.md — PBOC connector: links from the index page, parse by row label, missing never zero (wave 3)
- [x] 04-10-PLAN.md — Fallback connectors: DBnomics, Treasury, Board H.6 and H.10 packages (wave 3)
- [x] 04-11-PLAN.md — Ingest with quarantine, prints from store snapshots with digest links, mode cases through the store (wave 3)

**Wave 4** *(blocked on Wave 3 completion)*
- [x] 04-12-PLAN.md — Recorded history seed, gli backfill (latest and us_pit), golden files reproduced through the store (wave 4)
- [x] 04-13-PLAN.md — Level-triggered planner and gli run: lock, isolation, fallbacks, idempotency, catch-up (wave 4)
- [x] 04-14-PLAN.md — gli override pboc and the opt-in live canary; default run proven offline (wave 4)

**Wave 5** *(blocked on Wave 4 completion)*
- [x] 04-15-PLAN.md — gli verify (recompute, corruption, replay, goldens), gli latest and gli status with the derived regime (wave 5)

**Wave 6** *(blocked on Wave 5 completion)*
- [x] 04-16-PLAN.md — Exit test from the CLI, full gate, DECISIONS K122 onward, validation map; nothing pushed to main (wave 6)
**UI hint**: no
**Notes**:
- Library plus CLI, no HTTP surface yet. Research flag: partial. Targeted spikes for ALFRED realtime-range pagination and row shape, the planner's completeness predicate, and the SQLite source decision; store, planner and verify follow established patterns.
- Cross-architecture reproduction (x86-64 versus ARM64) is tested within the stated tolerance when an ARM64 environment is available; the build container is x86-64 only, so the multi-arch check may complete in Phase 5.
- Needs owner decision, carried forward: HTTP client (`httpx` versus `httpx2`), recorded before connectors are written (see Phase 1 note).
- Needs owner decision, carried forward: runtime dependencies beyond the brief's list. Research adds `pydantic` and `tzdata` (needed here for release-date arithmetic) and `uvicorn` (arrives with Phase 5); recommended as clarifications, not new capability. `scipy` stays out.
- Needs owner decision, carried forward: reading of D7 for history (S12). Pre-service months from 2014 would be stored as `kind='final'`, `origin='backfill'` with an explicit vintage basis and never presented as live official prints; no fifth status.
- Needs owner decision, carried forward: reading of D9 "link to the observation vintages they used" (S13). Research proposes a stored observation high-water mark, `known_at` cutoff and policy, plus a per-series digest table, rather than one link row per observation.
- Needs owner decision, carried forward: D6 regime-change storage. Research favours deriving "two consecutive official prints" on read; one research document says store it. D6 is locked as a rule, not a storage choice.
- Needs owner decision, carried forward: Flash definition (S8). Research proposes "whatever is complete, remainder carried, with `fresh_weight_share` and `degraded` saying which", to be confirmed against the real lags from Phase 1.

### Phase 5: Interfaces and packaging (brief phase 4)
**Goal**: A person and an agent on the tailnet can call the same eight operations with the same names and JSON over REST, MCP (Streamable HTTP and stdio) and the CLI, and the service ships as a pinned multi-arch image with a chart page, scheduler and alerts.
**Depends on**: Phase 4
**Requirements**: RA-1, RA-2, RA-3, RO-1, RO-2, RO-4
**Gate**: G4, before deployment. Work stops here. Build and test everything that does not need a host, then stop and ask the owner which host (AI box or OpenClaw machine) and its CPU architecture, and for the Tailscale and OpenClaw details needed to register the server. Do not change anything on either host without approval. The "image runs on the chosen host" half of the exit test, Tailscale Serve, and the OpenClaw registration and skill file can only be completed after the owner approves G4.
**Success Criteria** (what must be TRUE):
  1. Exit test: the MCP smoke test passes on both transports (Streamable HTTP and stdio), and the image runs on the chosen host. The second half is not marked passed until it has been run on that host.
  2. The eight operations have the same names and JSON across REST, MCP and the CLI, proven by a three-surface contract test. The OpenAPI document and the MCP tool schemas are generated from the same data models, and a schema-parity test fails if they drift. Every response carries the D12 not-shown-to-forecast-returns line, and the one privileged operation (`gli_run`, `POST /v1/runs`) requires the static bearer token.
  3. One embedded HTML chart page shows the history and freshness table from `/v1/history`, a stored SVG exists for every official print, and one outbound webhook delivers the Monday update and failure alerts.
  4. `gli serve` runs the in-process scheduler, and `gli run` works from host cron or an OpenClaw automation. A failed run sends a failure notice, and a dead-man alert fires when no run has succeeded for several days, shown by a test in which runs stop.
  5. Dependencies are locked, the base image is pinned by digest, and system SQLite at least 3.51.3 is asserted at image build and at startup and confirmed by running inside the real image. The image builds for x86-64 and ARM64, and the service binds to localhost.
**Plans**: 16 plans in 8 waves

Plans:
**Wave 1**
- [x] 05-01-PLAN.md — Scaffold: fastapi, uvicorn, mcp pinned and locked (exactly 13 packages), guard amendments, DECISIONS K140 to K155 with the Phase 5 lint, svc_worlds and svc_surfaces helpers (wave 1)

**Wave 2** *(blocked on Wave 1 completion)*
- [x] 05-02-PLAN.md — Tracer: one operations layer projected onto REST and MCP Streamable HTTP; latest, status, methodology; error taxonomy; schema parity (wave 2)
- [x] 05-03-PLAN.md — Deterministic string-built SVG renderer with golden files; fixture guard scoped for svg renders (wave 2)
- [x] 05-04-PLAN.md — Phase 5 settings (token, webhook, hosts, tick, dead-man days) and the webhook sender proven against a fake receiver (wave 2)
- [x] 05-05-PLAN.md — In-process asyncio scheduler: read-side decision, hot-loop guard, no second lock, fake-clock tests (wave 2)
- [x] 05-06-PLAN.md — Dockerfile pinned by digest, compose loopback publish, G4 build-and-check script, static image and wheel-matrix tests (wave 2)

**Wave 3** *(blocked on Wave 2 completion)*
- [ ] 05-07-PLAN.md — history (point-in-time asof) and components operations; pillars on every print view (wave 3)
- [ ] 05-08-PLAN.md — Chart SVG stored with live official prints; gli verify re-renders and flags tampering (wave 3)
- [ ] 05-09-PLAN.md — Bearer token on POST /v1/runs and gli_run, Host allow-list, body caps, leak-free bounds errors (wave 3)

**Wave 4** *(blocked on Wave 3 completion)*
- [ ] 05-10-PLAN.md — explain (data versus revision) and recompute (what-if weights, never stored) operations (wave 4)
- [ ] 05-11-PLAN.md — Chart page with nonce CSP and the per-print SVG route (wave 4)
- [ ] 05-12-PLAN.md — Dead-man state on /v1/freshness and notifications from gli run, proven with a fake clock in which runs stop (wave 4)

**Wave 5** *(blocked on Wave 4 completion)*
- [ ] 05-13-PLAN.md — CLI verbs history, components, explain, recompute, methodology; exit codes; eight-operation three-surface contract test (wave 5)

**Wave 6** *(blocked on Wave 5 completion)*
- [ ] 05-14-PLAN.md — gli serve (uvicorn, scheduler, startup checks) and gli mcp (stdio); MCP smoke on both transports and the smoke script (wave 6)

**Wave 7** *(blocked on Wave 6 completion)*
- [ ] 05-15-PLAN.md — README, runbook and skill-file drafts with only real commands; G4 steps marked not run (wave 7)

**Wave 8** *(blocked on Wave 7 completion)*
- [ ] 05-16-PLAN.md — Exit test first half from the command line, full gate, DECISIONS K156 onward, validation map; STOP at gate G4 (wave 8, not autonomous)
**UI hint**: no
**Notes**:
- The chart page is a single server-rendered page, not a frontend app, so no UI design contract is needed.
- Research phase flag: yes, short. `mcp` 2.x mounting, lifespan, Host-header allow-list for the Tailscale hostname and structured output against the pinned version; image SQLite verification.
- README and runbook are drafted here and finalised in Phase 6 (RQ-2).
- Needs owner decision, carried forward: the SQLite floor in RO-4 on the standard base image. Research reports `python:3.14-slim` (Debian trixie) ships SQLite 3.46.1, which would fail RO-4. Candidates are `python:3.14-alpine3.24` pinned by digest or a uv-managed Python bundling SQLite, the latter needing the owner to accept that "system SQLite" means the bundled library. Unverified until run inside the image; backports could make a pure version check false-negative. Decided at G4 with the host and architecture.
- Needs owner decision, carried forward: the dead-man alert needs an out-of-process observer, since a dead process cannot alert about itself. Research recommends a heartbeat ping plus failure notice, with the receiver (or a host cron or OpenClaw automation polling `/v1/freshness`) alerting on absence. This depends on the owner-supplied webhook target (brief section 11, needed in this phase) and goes slightly beyond the "in-process scheduler" wording of RO-1.
- Needs owner decision, carried forward: `uvicorn` as a runtime dependency (see Phase 4 note).

### Phase 6: Parallel run (brief phase 5)
**Goal**: The service proves itself on live data for three months beside the legacy agent, so the owner can decide from evidence whether to retire the legacy agent.
**Depends on**: Phase 5 (G4 approved and the image deployed)
**Requirements**: RQ-2
**Gate**: G5, before retiring the legacy agent. Work stops here. Summarise the parallel-run evidence in plain language and wait for the owner; do not retire or alter the legacy agent without approval.
**Success Criteria** (what must be TRUE):
  1. Exit test: three Preliminary-to-Final revisions are observed and recorded.
  2. All four statuses (Nowcast, Flash, Preliminary, Final) are published for three months alongside the legacy agent. The Monday nowcast and the monthly official print arrive on schedule without anyone touching the box, and `gli verify` passes on a store holding at least three months of live prints.
  3. The weekly opt-in canary runs from the deployment host against live sources and reports shape (units, last-observation date, label set), not values, with any drift recorded. The planner's decisions are recorded in the run table, and observed release days and PBOC behaviour from the real host are written up.
  4. The README and the runbook contain only commands that exist in the code, shown by a test that extracts the documented commands and checks each against the CLI. `docs/` holds the design report, SOURCES, DECISIONS, VALIDATION, README and runbook, all matching the code.
  5. The failure paths work on the deployed host: a deliberately stopped run produces a failure notice and a stopped service produces the dead-man alert, each observed once.
**Plans**: TBD
**UI hint**: no
**Notes**:
- Operate and observe; no new research (research flag: no). A revision-statistics view is a v2 candidate once about 6 to 12 revisions exist, not v1.
- Observed nowcast error against actual revisions is recorded for the owner's G5 summary.
- The canary code is built in Phase 4 under RQ-1; this phase runs it weekly from the real host.

## Progress

**Execution Order:**
Phases execute in numeric order: 1 → 2 → 3 → 4 → 5 → 6 (brief phases 0 to 5). Owner gates: G1 after Phase 1, G2 after Phase 2, G3 after Phase 3, none for Phase 4, G4 in Phase 5 before deployment, G5 in Phase 6 before retiring the legacy agent.

| Phase | Plans Complete | Status | Completed |
|-------|----------------|--------|-----------|
| 1. Source smoke tests (brief phase 0) | 11/10 | Complete    | 2026-11-17 |
| 2. Notebook prototype (brief phase 1) | 17/15 | Complete    | 2026-11-18 |
| 3. Validation (brief phase 2) | 13/12 | Complete    | 2026-11-24 |
| 4. Core service (brief phase 3) | 16/16 | Complete    | 2026-11-25 |
| 5. Interfaces and packaging (brief phase 4) | 0/TBD | Not started | - |
| 6. Parallel run (brief phase 5) | 0/TBD | Not started | - |
