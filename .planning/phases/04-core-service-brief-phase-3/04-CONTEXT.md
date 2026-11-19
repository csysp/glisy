# Phase 4: Core service (brief phase 3) - Context

**Gathered:** 2026-11-19
**Status:** Ready for planning
**Mode:** `--auto` (recommended option chosen for each area; every choice is a working reading the owner can reverse at G4, the next gate, or earlier on request)

<domain>
## Phase Boundary

A library plus CLI, no HTTP surface yet: four connectors (FRED incl. ALFRED, ECB, BOJ, PBOC) running offline from recorded fixtures; an append-only vintage store (SQLite, WAL); the formula GLI v1.0 implemented once in the service package from `methodology/gli-v1.0.toml`; immutable prints; `gli run` (idempotent, single-run lock, catch-up on boot); `gli verify` (recompute every stored print, non-zero exit naming a mismatch); nowcast and degraded rules; ALFRED backfill with every back-test output stating its vintage basis; secrets from environment or a mounted file only.

Requirements: RD-1, RD-2, RD-3, RD-4, RI-3, RI-4, RS-1, RS-2, RO-3, RQ-1. No gate: merges to `main` when the exit test passes (K6). Server code is now allowed (G2 and G3 approved). Not in this phase: REST, MCP, chart page, SVG, webhook, scheduler, image (Phase 5).
</domain>

<decisions>
## Implementation Decisions

### Package, dependencies, tooling
- **D-01:** New package `src/gli/` (src layout) with `core/` (pure, no I/O: formula, modes, golden-tested), `connectors/`, `store`, `planner`, `runner`, `verify`, `config`, `cli`. The formula is ported once from `research/phase1/liqindex` (behaviour pinned by `tests/golden/gli-v1.0/` and the oracle in `tests/oracle/`); research code stays frozen and is not imported by the service. — **Reversibility:** costly — module layout is referenced by every later phase.
- **D-02:** HTTP client is `httpx2` 2.16.2 (owner answer, K94). Connectors take an injected client; tests use `httpx2.MockTransport` over the recorded fixtures. Phase 4 records any API difference from httpx on the four sources.
- **D-03:** Runtime dependencies: `httpx2`, `pandas`, `numpy`, `pydantic`, `tzdata`, stdlib `sqlite3`/`argparse`/`html.parser`/`fcntl`. `pydantic` and `tzdata` are clarifications of the brief's list (data models shared later by REST/MCP; release-date zones), recorded in DECISIONS as a deviation. `fastapi`, `uvicorn` and `mcp` arrive in Phase 5. `scipy`, `statsmodels`, notebooks stay in the research group.
- **D-04:** `requires-python >= 3.12`; exact pins and `uv.lock` committed; the project becomes an installable package (`[project.scripts] gli`), keeping the research dependency group. A ruff and mypy configuration is added for `src/` and `tests/` (the research tree is excluded; it was never held to ruff, 300 findings).
- **D-05:** Time and units: all stored timestamps UTC ISO-8601; month keys `YYYY-MM`; release-date arithmetic with `zoneinfo`.

### Store and prints
- **D-06:** SQLite in WAL mode, schema from the design report, append-only enforced by triggers that reject UPDATE and DELETE on observation, fetch, print and component tables. Startup refuses a system SQLite below 3.51.3 unless an explicit, logged override is set (the image pin is Phase 5). Raw fetched bodies are stored as bytes with their SHA-256 (D9); FRED keys are never in stored records.
- **D-07:** History prints (2014 onward) are stored as `kind='final'`, `origin='backfill'` with an explicit `vintage_basis`, never presented as live official prints; no fifth status (research S12). Every back-test output states "US history from ALFRED vintages; other sources start vintages at first fetch" (RD-4).
- **D-08:** A print stores an observation high-water mark, a `known_at` cutoff and policy, plus a per-series digest table, rather than one link row per observation (S13, reading of D9). `gli verify` replays exactly that set.
- **D-09:** Regime change (D6, two consecutive official prints) is derived on read, never stored in a print (S: keeps a print a pure function of methodology plus inputs).
- **D-10:** Flash definition (S8): the Flash uses whatever inputs are complete on its date, carries the last growth rate for the remainder, and reports `fresh_weight_share` and `degraded` with the names of carried or stale inputs; confirmed against the lags recorded in `docs/SOURCES.md`.
- **D-11:** Nowcast rules per the report and methodology file mode tables: stale inputs carry their last growth rate, the yardstick is frozen at the last official month, the share of weight on fresh data is reported (RI-3); degraded names the input (RI-4).

### Connectors
- **D-12:** One connector per source behind a common interface (fetch, parse, assert units and plausibility band, named fallback). Own backoff helper (exponential with jitter, retry on 429/5xx/timeouts, honour `Retry-After`), no tenacity. A failing connector never blocks the others; the run records per-source status.
- **D-13:** FRED: v1 API with the key in the URL for the deployed service (K15), ALFRED for vintage backfill, key-free `fredgraph.csv` only as the documented fallback for current values; key from `GLI_FRED_API_KEY` or a mounted file path, never logged. FRED terms stay as accepted (K14, K16, K29).
- **D-14:** PBOC: links found from the index page, rows matched by English label part, bytes decoded with `gb18030`, BIS backfill where the Balance Sheet table is missing (K-rows in Phase 2 record); a manual-override command lets the owner supply a file when the page changes. Series codes, units and bands come from `research/phase0/series_catalog.json` and `docs/SOURCES.md`, never retyped from memory.
- **D-15:** China and Japan M2 readings follow the frozen methodology (including the Japan M2 treatment of K40); the owner items K33 and K56 stay open and do not block this phase.

### Run, lock, verify
- **D-16:** `gli run` is idempotent (second run with unchanged inputs adds nothing), holds a `fcntl.flock` lock file on the data volume (`LOCK_EX|LOCK_NB`), and on boot catches up on missed runs via a planner completeness predicate. Verbs delivered here: `run`, `verify`, `status`, `methodology`, plus the PBOC override; `latest/history/components/explain/recompute` come in Phase 5 with the interfaces unless the planner finds them free by-products of the library.
- **D-17:** `gli verify` recomputes every stored print from its replay set and exits non-zero naming the print on any mismatch, including a deliberately corrupted test row. Numeric tolerance as stated in the methodology and golden manifest.

### Tests
- **D-18:** Tests run offline from recorded HTTP fixtures (`tests/fixtures/`, `tests/fixtures_history/`); a separate opt-in canary (pytest marker `canary`, off by default) hits live sources. A secret scan covers repo, logs, stored fetch records and fixtures (RO-3). The research tests keep running in the same suite.

### Claude's Discretion
- Module and function names below the layout in D-01, table column names beyond the report's schema, log format, the exact name of the PBOC override command, plan count and wave split, and the order of connector plans.

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Contract and specification
- `BUILD_BRIEF.md` — locked decisions, section 7 requirements, section 8 phase 3 exit test, section 9 stop conditions
- `docs/GLI-design-report.md` — formula, series, calendar, schema, nowcast and degraded rules, interface table
- `docs/DECISIONS.md` — K1 to K94; especially K6, K10, K14-K16, K24 (K94), K29, K33, K39, K40, K56, K69
- `methodology/gli-v1.0.toml` — frozen formula and mode tables (SHA-256 829b5693...); never edited

### Evidence and research
- `docs/SOURCES.md` — per-source findings, lags, units, fallbacks, terms
- `docs/PROTOTYPE.md`, `docs/VALIDATION.md` — formula behaviour and the disclaimer position (standing line unchanged)
- `.planning/research/ARCHITECTURE.md`, `SUMMARY.md`, `PITFALLS.md`, `STACK.md` — module boundaries, S8/S12/S13, pitfalls, version choices
- `research/phase0/series_catalog.json`, `research/phase0/clients.py`, `research/phase0/parse_pboc.py`, `research/phase0/recorder.py` — series codes, working request shapes, PBOC parser, fixture format

### Formula and goldens
- `research/phase1/liqindex/` — the prototype pipeline to port once
- `tests/golden/gli-v1.0/`, `tests/oracle/` — hand, synthetic and real golden tiers and the plain-Python oracle
- `tests/fixtures/`, `tests/fixtures_history/` — recorded HTTP for offline tests

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- `research/phase1/liqindex` (pipeline, stages, modes, compare): the formula to port; goldens already pin it.
- `research/phase0/parse_pboc.py`, `clients.py`, `recorder.py`: parser and request shapes to re-implement in `src/gli/connectors`.
- `tests/fixtures*/`: recorded bodies with JSON sidecars; scrub check `research/phase0/scrub_check.py` runs over the whole tree.

### Established Patterns
- Frozen evidence paths (methodology, protocol, call log) are guarded by tests; never edit them.
- Every deviation is a DECISIONS row; every number comes from a recorded source.
- Worktree executors per wave; a post-merge fast suite plus scrub gate.

### Integration Points
- `pyproject.toml` is currently `package = false` with an empty runtime dependency list; Phase 4 turns it into the `gli` package and keeps the research group.
- pytest `testpaths` and `pythonpath` must gain `tests/` and `src`.
</code_context>

<specifics>
## Specific Ideas

- Exit test is literal: goldens reproduce within tolerance, and a replayed vintage reproduces a stored print.
- A x1000 unit error must be rejected by a connector test.
</specifics>

<deferred>
## Deferred Ideas

- REST, MCP, CLI read verbs, chart page, SVG, webhook, scheduler, image, multi-arch check (Phase 5).
- Owner items still open: K27, K30, K33, K56, K35, K16, the v1.1 band candidate.
- Break or seasonal adjustment, revision statistics, release calendar (v2).
</deferred>

---

*Phase: 04-core-service-brief-phase-3*
*Context gathered: 2026-11-19*

<addendum>
## Addendum after phase research (2026-11-19)

The researcher (04-RESEARCH.md) raised eight questions and thirteen DECISIONS items. All were resolved with the recommended option under the owner's gates-only autonomy (K7); none touches a locked decision. Each is a working reading, listed for the owner at G4 and reversible before then.

- **D-19 ALFRED backfill (RD-4):** implement the verified key-free `alfredgraph.csv` route (one series and one vintage per request, resumable) and the interface for the v1 realtime-range route. The exit test runs offline from recorded vintages. The live backfill run (about 1,377 requests) is NOT part of this phase; it is scheduled before deployment behind an owner action, because K30 (the FRED no-scraping line) is still open. No live backfill is run here.
- **D-20 Vintage policy:** all nine US FRED series are backfilled from vintages (strict reading of RD-4), resumable. Replay policy for backfill prints has two bounds (research Section 1).
- **D-21 Package legitimacy:** an automated lock-diff test (K48 precedent) replaces a human checkpoint; the seam's SUS verdicts are recency and missing download data, not name-squatting.
- **D-22 Guard edits:** one scaffold plan edits the eight frozen guard tests the research lists (four `src/gli` guards, three lock-diff tests, one runtime-dependency test) with the minimal change for each, and one DECISIONS row (K70 precedent). `pyproject.toml` is renamed from `gli-phase0-research` to `gli`; the research dependency group stays exactly eleven pins; `ruff` and `mypy` go in a separate `dev` group.
- **D-23 Catch-up rules (assumption A4 recorded):** missed nowcasts are never back-filled, at most one late nowcast per ISO week with its true as-of date; a late Flash is allowed only while Preliminary(M) is absent; the Final backstop is the first Monday of M+3.
- **D-24 PBOC history seeding:** crawl through the same link discovery with `source_chain` flags and BIS x10 for the 73 months (K41). The dead 2009 to 2014 year pages are not retried from this phase without an owner go-ahead (K68 item 2).
- **D-25 Bands (K56):** full-history level bands plus an increments-only step band, unit metadata checks, and an ON RRP cross-check against FRED `RRPONTSYD`; the catalog bands are not applied to a history load as they stand.
- **D-26 Connector scope:** NY Fed (primary ON RRP, K37), BIS (China assets) and ECB reference rates (Flash and nowcast) are in scope alongside the brief's four connectors. The brief wins on the scope text, the owner-approved frozen methodology wins on inputs; both recorded.
- **D-27 Idempotency:** by print key, not inputs hash: `UNIQUE(print_key)` over `(kind, ref_period, revision)` plus the ISO week for nowcasts. Official prints keep `asof_date` in the hash (K62).
- **D-28 Test harness:** the canary is gated by a collection hook, not `addopts`; new fixtures live in `tests/fixtures_service/`; service test files use a `test_svc_` prefix; no directory named `gli` under `tests/`.
- **D-29 Store safety:** `PRAGMA recursive_triggers=ON` so `INSERT OR REPLACE` cannot bypass the append-only triggers; `gli verify` also checks trigger presence and per-series digests.
- **D-30 Secret hygiene:** all HTTP goes through a redacting wrapper; URLs carrying a key never appear in messages or logs (httpx2 puts the full URL in `raise_for_status`, `ConnectError.request` and its INFO log line).
- **D-31 Core port:** the ported core differs from the research code only by a `NotComputable` signal; stored `kind` names are `nowcast`, `flash`, `preliminary`, `final`, mapped from the compute kinds; the backfill basis is one constant string with a code.
- **D-32 Fallbacks after K26/K68:** FRED v2 bulk with the Bearer header and the Board XML are the named fallbacks; httpx2 shows no difference from httpx on 25 recorded calls (23 identical, 2 explained); the service records the four httpx2 behaviours that matter.

</addendum>
