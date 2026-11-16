# Architecture Research

**Domain:** Self-hosted, single-owner index service (fixed-formula composite index, append-only vintage store, one operation set over REST / MCP / CLI)
**Researched:** 2026-11-16
**Confidence:** HIGH for everything derived from the brief and report (component boundaries, data flow, schema shape, status machine); MEDIUM for library-specific mechanics (FastAPI + `mcp` SDK mounting, pydantic schema parity), which were reasoned from known behaviour and a quick environment check (container has `mcp` 2.3.0, pydantic 2.13.5, pandas 3.0.5, numpy 2.5.3, system SQLite 3.53.1) but not exercised; LOW where marked "unverified".

Scope note: D1-D12, the six-phase roadmap, and R-* requirements are treated as fixed. Where this document says "settle", it means a detail the report leaves implicit that must be written into `docs/DECISIONS.md` (or the methodology file) before the named phase is planned. Nothing here proposes an alternative to a locked decision; where a detail looks in tension with a locked decision, the tension is stated and a reading that keeps the decision is given.

## Standard Architecture

### System Overview

One package (`gli`), one process (`gli serve`), one SQLite file. Dependencies point strictly downward; `core` has no I/O and imports nothing from the layers above it.

```
 ADAPTERS (thin, generated from one registry)          one process: `gli serve`
┌──────────────┐ ┌──────────────────┐ ┌──────────────┐ ┌──────────────────────┐
│ cli.py       │ │ api/rest.py      │ │ mcp_server.py│ │ scheduler.py         │
│ argparse     │ │ FastAPI /v1,     │ │ ONE module   │ │ asyncio tick loop,   │
│ (gli mcp =   │ │ OpenAPI, chart   │ │ gli_* tools, │ │ calls runner in a    │
│  stdio)      │ │ page, auth       │ │ HTTP + stdio │ │ worker thread        │
└──────┬───────┘ └────────┬─────────┘ └──────┬───────┘ └──────────┬───────────┘
       │ call ops         │ call ops         │ call ops           │ run_once()
═══════╧══════════════════╧══════════════════╧════════════════════╧════════════
 SERVICE LAYER
┌─────────────────────────────────────────────┐ ┌───────────────────────────────┐
│ ops.py  Operation registry (8 ops):         │ │ runner.py  run_once():        │
│  name, Req model, Resp model, handler,      │ │  flock -> fetch -> ingest ->  │
│  privileged flag.  READ-ONLY store handle.  │ │  plan -> compute -> persist   │
│ models/  pydantic: Req/Resp/Envelope/Error  │ │ planner.py  due(now, store)   │
│ regime.py derived-on-read (2-print rule)    │ │ verify.py   verify + replay   │
└───────────────────────┬─────────────────────┘ │ notify.py   outbox + webhook  │
                        │                       │ render.py   print -> SVG      │
                        │                       └───────┬───────────────────────┘
═══════════════════════╧═══════════════════════════════╧═══════════════════════
 DOMAIN CORE (pure: no I/O, no clock, no sqlite, no httpx, no pydantic-from-above)
┌──────────────────────────────────────────────────────────────────────────────┐
│ core/ methodology (load, hash) · aggregate · growth · standardise · composite │
│       score/bands/variants · modes (official|flash|nowcast) · manifest+hash   │
│       calendar rules (pure date math)                                         │
└──────────────────────────────────────────────────────────────────────────────┘
═══════════════════════════════════════════════════════════════════════════════
 INFRASTRUCTURE
┌────────────────────────────┐   ┌─────────────────────────────────────────────┐
│ connectors/ fetch (httpx)  │   │ store/  schema+migrations, writer (runner   │
│  + parse (pure, bytes in)  │──▶│  only), readers (everyone else), snapshot   │
│  fred · ecb · boj · pboc   │   │  query, triggers enforcing append-only      │
│  plausibility, redaction   │   │  ONE sqlite file, WAL, one volume           │
└────────────────────────────┘   └─────────────────────────────────────────────┘
```

### Component Responsibilities and Boundaries

| Component | Owns | Talks to | Must NOT |
|-----------|------|----------|----------|
| `core/` | Methodology parsing and hashing; monthly aggregation; growth; rolling robust z; composite; score, bands, weight variants; official/flash/nowcast modes; used-input manifest and `inputs_hash`; release-calendar date arithmetic | nothing (leaf). Imported by service layer, notebooks, tests | open files/sockets, read the clock, touch SQLite, import `httpx`/`fastapi`/`mcp` (enforce with an import-boundary test) |
| `connectors/` | One class per source: `fetch()` (httpx, returns raw bytes + redacted request meta) and `parse(bytes) -> [Obs]` (pure). Unit/plausibility assertion, retry/backoff, fallback chain, PBOC link discovery, manual override ingest | `store` writer (via runner only), network | compute anything; know about prints; leak the FRED key into URLs that get logged or stored |
| `store/` | DDL, migrations (`PRAGMA user_version`), immutability triggers, writer API (insert payload/obs/print/run), reader API (snapshot-as-of, history), `sqlite_version` assertion | SQLite | contain business rules beyond "visible rows given (hwm, asof, policy)" |
| `runner.py` | The single-run lock; one idempotent run; ordering of work; per-connector failure isolation; run records | connectors, store writer, planner, core, render, notify | be called concurrently (lock) or by adapters other than CLI `run`, REST `POST /v1/runs`, `gli_run`, scheduler |
| `planner.py` | Level-triggered "what should exist but does not" given store state and `now` (the whole catch-up story) | store reader, core calendar | perform I/O itself; hold state between ticks |
| `scheduler.py` | `while True: sleep; if due: run_once()` | planner, runner | be the source of correctness (a missed tick must be harmless) |
| `ops.py` + `models/` | The 8 operations as data: request/response pydantic models, handler functions over a read-only store handle, `GliError` taxonomy, the standing D12 line in a shared `Envelope` | store reader, core (for `recompute`/`explain`), runner (only `run` op) | open a write connection except through `runner` |
| `api/rest.py` | FastAPI app generated by looping over the registry; bearer check on privileged ops; mounts MCP HTTP app and the chart page | ops | contain a handler with logic of its own |
| `mcp_server.py` | The only file importing `mcp`; registers one tool per op from the registry; HTTP (mounted at `/mcp`) and stdio entry points | ops | duplicate schemas or logic (D10) |
| `cli.py` | argparse verbs mapped to ops, `--json` output identical to REST body, exit codes per `GliError` code; plus operator verbs not in the 8 (`serve`, `mcp`, `verify`, `backfill`, `override`, `migrate`) | ops, runner, verify | print anything to stdout other than the JSON body when `--json` |
| `render.py` | Deterministic `print -> SVG` pure function; chart page asset | core result models | read the store |
| `notify.py` | Outbox table rows -> webhook POST with retry; Monday update, failure notice, success heartbeat | store (outbox), httpx | block a run on a dead webhook |
| `verify.py` | `gli verify` (recompute every print from its recorded snapshot) and replay (rebuild observations from raw payloads in a scratch DB) | store reader, core, connectors' `parse` | write to the production store |

### Boundary rules that carry the design

1. **Exactly one writer.** Only `runner` (and `gli migrate`) hold a read-write SQLite connection. Everything else (API handlers, MCP tools incl. stdio, CLI read verbs, notebooks) opens `file:...?mode=ro` with `PRAGMA query_only=1`. WAL then gives lock-free reads while a run is writing.
2. **`core` is the only place the formula exists** (R-I1). Notebooks, the runner, `verify`, `recompute` and `explain` all call it. See "Pattern 1".
3. **`ops` is the only place behaviour is defined for the three surfaces** (R-A1/A2). Adapters are loops over a registry.
4. **Parse is separate from fetch.** `parse(bytes)` is pure, so any stored raw payload can be re-parsed later (this is what "a replayed vintage reproduces a stored print" needs).
5. **No secret ever reaches a stored or logged string.** Secrets are read once into a `Secret` wrapper; the httpx client has an event hook that strips `api_key`/auth query params before any URL is logged, stored in `source_fetch`, or placed in an exception message (httpx error strings include the full URL).

## Recommended Project Structure

```
pyproject.toml / uv.lock           # runtime deps = httpx, fastapi, mcp, pandas, numpy (pydantic arrives via fastapi/mcp: pin it too)
                                   # extra `research` = statsmodels, jupyter... never in the image
src/gli/
  core/                            # PURE. exists from phase 1 (research deliverable), not "server code"
    methodology.py                 # parse + sha256 of the file bytes; typed view
    aggregate.py                   # native-frequency obs -> monthly (per-series agg rule), unit scale, constant-FX k
    growth.py                      # g(L), pillar signals x1..x3
    standardise.py                 # robust z over trailing window, clip; stage hook for research variants
    composite.py                   # weights, re-standardise, headline, bands, 3 weight variants, weight-sensitive flag
    modes.py                       # official | flash | nowcast rules (carry, frozen yardstick, fresh-weight share, degraded)
    manifest.py                    # used-input slice -> canonical bytes -> inputs_hash
    calendar.py                    # first Monday, M+1/M+2 dates, ET 08:25 handling (pure)
    pipeline.py                    # compute_monthly(obs, meth) -> frame ; compute_print(...) = last row of it
  models/                          # pydantic v2: ops Req/Resp, Print, Envelope, GliError codes
  store/                           # schema.sql, migrations/, writer.py, reader.py, snapshot.py
  connectors/                      # base.py, fred.py, ecb.py, boj.py, pboc.py, catalog.py (series catalog)
  ops.py  runner.py  planner.py  scheduler.py  verify.py  notify.py  render.py  regime.py  config.py
  api/rest.py   mcp_server.py   cli.py
methodology/gli-v1.0.toml          # the versioned methodology file (hash stored in DB)
golden/gli-v1.0/                   # language-neutral golden set (see "Golden file format")
tests/fixtures/http/<source>/...   # recorded responses from phase 0 (key redacted)
research/                          # notebooks + validation scripts; imports gli.core; never packaged
docs/ SOURCES.md DECISIONS.md VALIDATION.md README.md RUNBOOK.md
```

### Structure Rationale

- **`core/` born in phase 1, not phase 3.** The brief forbids server code before G2, not a pure library. The formula must exist exactly once, so the notebook prototype is the first author of `gli.core`; phase 3 adds nothing to the formula, only wraps it. Record this reading in DECISIONS.md at the start of phase 1 so it is not mistaken for a violation of "research phases 0-2 have no server code".
- **`store/` vs `core/` split** keeps the Rust-port promise real: `core` + methodology file + golden files are the portable specification; `store/schema.sql` is the second.
- **`connectors/catalog.py`** is the machine-readable form of the series table. Phase 0 produces its first draft from confirmed rows (see "Phase 0 outputs that downstream code depends on").

## Architectural Patterns

### Pattern 1: One vectorised pipeline, a print is its last row

**What:** Implement `compute_monthly(obs, methodology)` over all months as the only formula code path. A single print is `compute_monthly(obs sliced to the window ending t)` and take the last row. Never write a second "point" implementation.
**When:** Always. This is what lets phase 1's 2014-present back-test and phase 3's weekly print be provably the same formula (R-I1) and what makes a causality test possible: `compute_monthly(obs[:t])[-1] == compute_monthly(obs)[t]`.
**Trade-offs:** The single-print path recomputes a 132-month window (trivial cost). Pandas rolling median is fine; MAD needs `rolling.apply` with numpy (~250 windows per history, negligible).
**Stage seam for research variants:** expose stages as separate pure functions (`aggregate -> growth -> pillars -> standardise -> composite -> score`) with `standardise` accepting a callable. Phase 1's plain-z / percentile / window / growth-blend variants are implemented in `research/` by passing a different callable or parameter, so unused variant code never enters the image. Parameters that stay in production (window, blend, clip) come from the methodology file, not constants.

```python
def compute_monthly(obs: ObsSet, m: Methodology, *, standardise=robust_z) -> pd.DataFrame:
    monthly = aggregate(obs, m)              # calendar-month averages, unit scale, constant-FX k
    x = pillars(growth(monthly, m), m)       # x1,x2,x3
    z = standardise_window(x, m, standardise)  # window-local, see settle S1
    return composite(z, m)                   # C, Z, score, bands, variants

def compute_print(obs, m, ref_period, mode) -> PrintResult:
    sliced, manifest = select_window(obs, m, ref_period, mode)   # also yields inputs_hash
    return finalise(compute_monthly(sliced, m).iloc[-1], manifest, mode)
```

### Pattern 2: Level-triggered planning (catch-up for free)

**What:** The scheduler never "fires at 08:25 Monday". Every tick (and every boot, and every `gli run`) evaluates `due(now, store) -> [WorkItem(kind, ref_period, asof)]` = (everything calendar and data completeness say should exist) minus (what the store already holds, by print key). Running it twice is a no-op; a box that was off for a week simply finds more due items.
**When:** Always; it is how R-S2 "idempotent, single-run lock, catch-up on boot" is satisfied with one mechanism instead of three.
**Trade-offs:** Need explicit rules for what catch-up must NOT do: past nowcasts are never back-filled (their value is the knowledge at that Monday, which cannot be recreated); at most one nowcast for the current week, labelled with its true `asof`. A Flash is emitted late only if Preliminary(M) does not yet exist and M+1 is still running, and is marked `late`. Preliminary/Final catch up in chronological order per period.

### Pattern 3: Bitemporal observations, append-only, change-only

**What:** Every observation row carries two clocks: `obs_date` (what period the number describes) and `known_at` (when anyone could have known this value). Rows are inserted only when `value` differs from the latest row for `(series_id, obs_date)`. Nothing is ever updated or deleted (SQLite triggers `RAISE(ABORT)` on UPDATE/DELETE for `raw_payload`, `observation`, `print`, `methodology`, `artifact`).
**When:** All data. US history: `known_at` = ALFRED `realtime_start` (real vintages, `vintage_kind='pit'`). Everything else: `known_at` = fetch time (`vintage_kind='snapshot'`), which is the literal meaning of R-D4 "other sources start vintages at first fetch".
**Trade-offs:** "No change" re-fetches add no observation rows, so freshness must come from the fetch log (`source_fetch.fetched_at`, `rows_seen`), not from `observation`. A separate `recorded_at` (insert time) keeps audit separate from knowledge time (needed because ALFRED history is inserted later but known earlier).

### Pattern 4: Snapshot = (high-water mark, as-of, policy)

**What:** A print's inputs are fully determined by `obs_hwm` (max `observation.obs_id` at compute time) plus the `known_at` cutoff and the vintage policy. Because rows are immutable and `obs_id` is monotonic, `WHERE obs_id <= :hwm AND known_at <= :asof`, taking the row with the greatest `known_at` per `(series_id, obs_date)`, reproduces the exact input set at any later time, even after late backfills or revisions.
**When:** Every compute (`verify`, `explain`, `history?asof=`).
**Trade-offs:** Satisfies D9's "link to the observation vintages they used" compactly (one integer and one timestamp) instead of ~25,000 link rows per print (daily FX x 7 series x 11 years of window, times 52 nowcasts a year). Add a small per-series digest table (below) so a human can see which series moved. Interpretation recorded in DECISIONS.md.

## Data Flow

### Write path (the run)

```
 trigger: scheduler tick | boot | `gli run` | POST /v1/runs | gli_run
        │
        ▼
  flock(<db>.lock, non-blocking) ── busy ──▶ exit "busy" (CLI code / 409 + current run_id)
        │ acquired
        ▼
  INSERT run(started_at, trigger)                          [runtime table, not append-only-guarded]
        │
        ├─ per connector (sequential, failure-isolated, try/except each):
        │     fetch ──▶ raw_payload (sha256 content-addressed, deduped) + source_fetch row
        │     parse(bytes) ─▶ [Obs] ─▶ units+plausibility assert ─▶ INSERT only changed obs
        │     (failure: run_connector row status=failed; other connectors continue)
        ▼
  planner.due(now, store) ─▶ WorkItems in chronological order
        ▼
  for each item:  snapshot(hwm, asof, policy) ─▶ core.compute_print ─▶ PrintResult
        │         exists(kind, ref, revision, inputs_hash, methodology_hash)? ─ yes ─▶ skip
        │         no ─▶ INSERT print + print_series (digests)  [one txn]
        ▼
  post: render SVG for official prints missing one ─▶ artifact ; enqueue outbox(webhook) rows
        ▼
  UPDATE run(finished_at, status) ; heartbeat ; outbox flush (best effort, retried next tick)
```

### Read path

```
 CLI / REST / MCP ──▶ ops.handler(Req) ──▶ reader(mode=ro) ──▶ stored prints
                                  │                              (+ regime derived on read)
                                  └─▶ core (only for `recompute` what-if and `explain`)
 Response = Envelope(D12 line, asof, status, degraded, methodology version+hash, inputs_hash, ...)
```

### Key Data Flows

1. **Back-fill (phase 3):** ALFRED realtime-range observations for US series -> `observation(known_at=realtime_start, vintage_kind='pit')`; other sources bulk-load current history with `known_at=fetch time`. Then `gli backfill` computes one print per historical month, tagged `origin='backfill'` and with an explicit `vintage_basis` string (see settle S5) so every history response states what "as-of" means (R-D4).
2. **Status progression for period M:** Nowcast (weekly, non-official) -> Flash (first Monday of M+1) -> Preliminary (event: completeness predicate satisfied) -> Final (event: Preliminary(M+1) stored). Each is a new immutable row; "status" is a property of a row, never a mutated field.
3. **Replay/verify:** `verify` = recompute from `(obs_hwm, asof, policy)` in the live store and compare. `replay` = in a scratch DB re-run `parse` over stored raw payloads in `fetched_at` order, then recompute, proving observations are reproducible from bytes. Phase 3 exit test uses both.

## Schema (concrete shape; the report only names the principles)

Time columns are UTC ISO-8601 text with `Z`; periods are `YYYY-MM` text; floats are REAL (IEEE-754 double); JSON columns are canonical JSON text.

| Table | Key columns | Notes |
|-------|-------------|-------|
| `raw_payload` | `sha256 PK`, `bytes BLOB` (zlib), `size`, `content_type` | Content-addressed so identical re-fetches cost nothing. Immutable. |
| `source_fetch` | `fetch_id PK`, `connector`, `series_id`, `request_redacted`, `fetched_at`, `http_status`, `payload_sha256 FK`, `parse_ok`, `rows_seen`, `rows_new`, `error`, `origin` (`live`/`manual`) | Freshness comes from here. `origin='manual'` is the PBOC override path (same parse path, different provenance). Immutable. |
| `series` | `series_id PK` (logical, e.g. `fed_assets`), `source`, `source_key`, `unit`, `freq`, `role` (`primary`/`fallback`) | Logical id is stable across primary/fallback; `observation.fetch_id` says who supplied it. |
| `observation` | `obs_id PK AUTOINCREMENT`, `series_id`, `obs_date`, `value REAL NULL`, `known_at`, `recorded_at`, `vintage_kind` (`pit`/`snapshot`), `fetch_id` | `INDEX(series_id, obs_date, known_at)`. `value NULL` = source withdrew/blanked a value (FRED `"."`). Insert only on change versus latest row for `(series_id, obs_date)`. Immutable. |
| `methodology` | `version UNIQUE`, `sha256 UNIQUE`, `body TEXT` (exact file bytes), `created_at` | Hash is SHA-256 of the exact stored bytes: no canonicalisation step to disagree across languages. Immutable. |
| `print` | `print_id PK`, `kind`, `ref_period`, `revision INT DEFAULT 0`, `origin` (`live`/`backfill`), `vintage_basis`, `asof`, `obs_hwm`, `methodology_version`, `methodology_hash`, `inputs_hash`, `score REAL`, `band`, `degraded`, `result_json`, `run_id`, `created_at` | `UNIQUE(kind, ref_period, revision, methodology_hash, inputs_hash)`. `result_json` is the full pillar/variant/yardstick/stale-input payload. Immutable. |
| `print_series` | `print_id`, `series_id`, `n_rows`, `max_known_at`, `series_digest` | 12 rows per print; the human-readable half of the "link to vintages". |
| `artifact` | `print_id PK`, `svg TEXT`, `sha256` | One SVG per official print. Immutable. |
| `run`, `run_connector` | `run_id`, `trigger`, `started_at`, `finished_at`, `status`, redacted `error`; per connector status and counts | Operational tables; not covered by the immutability triggers but never rewritten after `finished_at`. Source of "last success" for the dead-man check. |
| `release_calendar` | `source`, `ref_period`, `expected_at`, `basis` (`publisher`/`fred_release_dates`), `recorded_at` | Append-only; latest per key wins. Input to the planner. |
| `outbox` | `id`, `dedupe_key`, `kind`, `payload`, `attempts`, `delivered_at` | Webhook deliveries retried across runs; dedupe key = `print_id` for updates. |

Two views, not tables: `v_snapshot(hwm, asof)` (latest-known row per obs_date) and `v_latest_print`.

## Point-in-time (`asof`) mechanics

- **Observation-level asof** (used internally by `verify`, `backfill`, `explain`): row visible iff `obs_id <= :hwm AND known_at <= :asof`; among visible rows per `(series_id, obs_date)` pick max `known_at` (tie: max `obs_id`). ALFRED `realtime_start` is date-granular; store it as `T00:00:00Z` of that date (optimistic by at most a day; stated in SOURCES.md).
- **Print-level asof** (the public `history?asof=` and `latest`): "the printed series as the service stated it at T" = for each `ref_period`, the stored print with greatest `created_at <= asof` of the requested kind. This is cheap, exact, and never fabricates a vintage. It returns nothing before the service's first run; that must surface as "no print yet for this period", not a fault (report requirement).
- **Vintage policy for backfill prints** (settle S5): strict `known_at <= asof` makes every non-US input invisible for any historical `asof` (their `known_at` is first-fetch time). So the backfill job uses a named policy, recorded in `print.vintage_basis`: `us_pit+others_latest` (US series as known on the month's Preliminary date; others as of the backfill run). Every history response carries `vintage_basis` and, for backfill rows, the R-D4 caveat. Strict policy remains the default for live prints.

## Inputs hash (idempotent prints)

Definition (implemented in `core/manifest.py`, golden-tested, so a Rust port agrees):

```
inputs_hash = sha256( canonical_json({
   "methodology_sha256": <hash of methodology bytes>,
   "kind": "official"|"flash"|"nowcast",      # mode rules differ, so mode is an input
   "ref_period": "YYYY-MM",
   "asof_date": <ISO date>  # nowcast and flash only; omitted for official (data, not date, decides)
   "series": { "<series_id>": [[obs_date, value_repr], ...sorted by obs_date], ... sorted by key }
}) )
```

- Contains only the observations the core actually consumed: the window `[start of month t-131, end of t]` (120-month window plus 12-month growth lag), for the mode's required series (including the ECB-FX alternative for flash/nowcast). Not the full history: an old revision outside the window must not spawn a new print.
- Values are the chosen snapshot values, not row ids, so two runs that fetched identical data produce identical hashes even though `obs_id`s differ.
- Number formatting: shortest round-trip decimal of the IEEE double (what Python `repr` and Rust `ryu` both emit); dates ISO; JSON with sorted keys, no whitespace, UTF-8 (RFC 8785 style). NaN never appears (absent rather than NaN).
- **Never includes any computed float.** Otherwise `gli verify` on ARM versus x86 (different libm/SIMD paths, possible last-ulp differences in `log`/`erf`) would report false hash mismatches. Hash covers inputs; verify then compares outputs with tolerance (below).
- Idempotency key is `(kind, ref_period, revision, methodology_hash, inputs_hash)`. Consequence: Final(M) is always created even if numerically identical to Preliminary(M) (different `kind`), while a rerun on unchanged data creates nothing.
- Nowcast frozen yardstick: the yardstick medians/MADs come from the last official month's window, so that window's data must also be in the manifest. The manifest includes both windows.

## Status transitions (Nowcast -> Flash -> Preliminary -> Final)

Evaluated by `planner.due()`; "stored" means a print row exists.

| Print | Trigger (level-triggered) | Content | Official |
|-------|---------------------------|---------|----------|
| Nowcast(week Monday W) | `now >= Monday 08:25 America/New_York` and no nowcast with this `ref_period` and current `inputs_hash` | Official formula on trailing-28-day averages; stale series carry last 3-month growth; yardstick frozen at last official month; `fresh_weight_share`; degraded if any input > 75 days old. FX from ECB reference rates | No |
| Flash(M) | first Monday of M+1 reached, Preliminary(M) not stored | Calendar-month-M values where complete; M2 and PBOC carried; FX from ECB reference rates (Monday-morning H.10 gap) | No |
| Preliminary(M) | **completeness predicate** over observations: every required series has its month-M observation (weekly series: last Wednesday of M present). Planner starts polling from the publisher-calendar date; also fires at the backstop (first Monday of M+2) with missing inputs carried and `degraded` listing them | Actual month-M data, official H.10 FX | Yes |
| Final(M) | Preliminary(M+1) stored (event), or backstop date if M+1's is itself late. Recompute M with data then known, then freeze | Month M with first revisions | Yes |
| Final(M), revision n | Annual re-issue of source revisions after Final, `revision` incremented (report: "revision suffix") | | Yes |

Ordering and consequences:
- Preliminary(M) must exist before Final(M); catch-up processes periods ascending.
- Status is data completeness, not weekday (D7): the Preliminary date is discovered, never hard-coded. Calendar knowledge only decides when to start polling and when the backstop applies.
- Preliminary-to-Final revision is published by computing it on read from the two stored rows (no extra table).
- **Regime change (D6: two consecutive official prints) is derived on read** from the sequence of official prints' bands (`regime.py`), not stored in the print. Storing it would make a print depend on earlier prints, breaking "a print is a pure function of methodology + inputs" and complicating verify. The "weight-sensitive" flag (three weight variants land in different bands) is a pure function of inputs and is stored.

## One set of models -> OpenAPI and MCP tool schemas

**Mechanism:** pydantic v2 models in `gli/models/` are the only schema source. `ops.py` holds a registry:

```python
@dataclass(frozen=True)
class Operation:
    name: str                 # "latest","history","components","explain","recompute","status","methodology","run"
    request: type[BaseModel]  # includes path/query/body fields; GET ops use model-as-Query params
    response: type[BaseModel] # all inherit Envelope (carries the D12 line, asof, status, versions, inputs_hash)
    handler: Callable[[Ctx, BaseModel], BaseModel]
    privileged: bool          # only `run`
    rest: tuple[str, str]     # ("GET","/v1/latest")
```

- REST: loop over the registry; FastAPI emits OpenAPI from `request`/`response`.
- MCP: loop over the registry; tool `gli_<name>` with `inputSchema = request.model_json_schema()` and `outputSchema = response.model_json_schema()`, returning the response as structured content plus the same JSON as text.
- CLI: argparse verbs mapped by hand (a model-driven argparse generator is more magic than eight verbs justify); the contract test below is what keeps it honest.
- Errors: a single `GliError(code, message)` with codes such as `no_print_yet`, `bad_request`, `unauthorized`, `busy`, `fault`. Mapping lives in each adapter: REST 404/422/401/409/500; MCP `isError` + structured error; CLI exit codes (0 ok, 3 no print yet, 4 busy, 1 fault). "No print yet" must never look like a fault.
- **Contract test (the real guarantee for R-A2):** for each op and fixture store, call CLI `--json`, REST (TestClient), MCP (in-memory session) and assert byte-equal canonical JSON; also snapshot `openapi.json` and the MCP tool list and assert each tool's input/output schema equals the corresponding OpenAPI component after `$defs` normalisation. Pitfall to test for: pydantic "validation" vs "serialization" JSON-schema modes produce different shapes for defaults/optionals; pick one mode on both sides.
- Naming wrinkle in the report: REST `/v1/freshness`, MCP `gli_status`, CLI `gli status`. Pick the operation name `status` with `/v1/freshness` as its REST path alias and record it (settle S10) so the registry has one name.
- MCP over HTTP is mounted as an ASGI sub-app of the FastAPI app (shared lifespan, one uvicorn worker). stdio (`gli mcp`) is a separate short-lived process using a read-only handle. SDK specifics (`mcp` 2.x transport classes, session-manager lifespan) are unverified and confined to `mcp_server.py` by design (D10).

## Single-run lock and catch-up on boot

- **Lock:** `fcntl.flock` on `<db>.lock` in the volume, non-blocking, held for the whole run. Chosen over a DB lock row because the kernel releases it on crash (no stale-lock cleanup), and it spans processes (`docker exec ... gli run`, host cron on a bind-mounted volume, the scheduler, REST-triggered runs). Works for distinct file descriptors inside one process too. Not valid on network filesystems; the volume is local.
- `POST /v1/runs` / `gli_run`: acquire or return `busy` with the in-progress `run_id`; success returns `run_id` (202-style), since the run may take minutes and must not hold an HTTP request open.
- **Runner is synchronous** (sync `httpx.Client`, plain functions). The scheduler calls it via `asyncio.to_thread`; the CLI calls it directly. No async connector code to keep in sync with the CLI path.
- **Boot:** `gli serve` calls `planner.due()` once immediately, then ticks (suggest 15 minutes, tighter near expected release times). Uvicorn must run a single worker; two workers would run two schedulers (the flock makes it safe but wasteful).
- **Write granularity:** one transaction per series ingest (a failing connector cannot poison others) and one per print. `busy_timeout` set, writer connection opened only inside the run.
- **Dead-man alert (R-O2) needs an out-of-process observer.** A dead process cannot alert about itself. Two layers: (a) in-process: runs that keep failing produce failure notices; (b) heartbeat: each successful run sends a ping to the webhook/health endpoint, and the receiver alerts on absence. Layer (b) depends on the owner supplying a webhook target (phase 4 item in the brief). Settle S11 before phase 4; phase 3 only needs the `Notifier` protocol with a log-only default.

## Golden file format (language-neutral)

```
golden/gli-v1.0/
  manifest.json            # {format_version, methodology_sha256, files:{name:sha256}, tolerances, cases:[...]}
  methodology.toml         # byte-identical copy of methodology/gli-v1.0.toml (hash checked)
  inputs.csv               # long format: series_id,obs_date,value   (native frequency, source units, shortest round-trip floats)
  expected_monthly.csv     # one row per month: monthly aggregates, g(F,R,M,D), x1..x3, z1..z3, C, Z, score, score_4515, score_equal, band
  cases/nowcast-<date>.json  flash-<M>.json  degraded-<M>.json  edge-*.json   # expected PrintResult + the manifest bytes + inputs_hash
```

- `manifest.json` carries tolerances so a Rust port reads them: floats `rel 1e-9, abs 1e-12`; `band`, `inputs_hash` and stale-input lists exact; headline at one decimal exact except within `1e-9` of a rounding boundary.
- Golden outputs pin every intermediate stage, not just the headline, so a mismatch localises to a stage.
- `inputs_hash` and its canonical bytes are in the golden cases so any implementation can validate the hash definition independently of the formula.
- Two tiers: (1) real-data goldens from the phase 1 prototype (the 2014-present history and the named nowcast/flash/degraded cases); (2) a tiny synthetic set (8-10 series, hand-checkable) validated against a test-only plain-Python reference (no pandas, ~80 lines in `tests/`). The reference is an oracle for tests, not a second production implementation, so it does not breach "implement once"; without it the goldens only pin whatever the core happens to do. Recommended; state the distinction in DECISIONS.md.
- `gli verify` and the golden test use the same tolerant comparator.
- Licensing flag: real-data goldens put FRED/ECB/BOJ/PBOC values in the repo. The repo is private and the brief says redistribution terms are uncleared, so keep the repo private and prefer primary-source ECB over copyrighted FRED mirrors in goldens.

## Implicit design details to settle before planning (ordered by phase)

### Before planning phase 1

| # | Detail | Why it blocks | Recommended resolution |
|---|--------|---------------|------------------------|
| S1 | **Two-stage standardisation window.** "Over the 120 months ending at t: z..., then Z = robust z of C in the same window" is ambiguous: re-standardise C using z's frozen at their own earlier windows, or recompute every in-window z with the window ending at t? The stated calendar (inputs 2003-01, growth 2004-01, first print 2014-01) only works for the second: z_i first exists with a 120-month window ending Dec 2013, leaving no 120 months of C by Jan 2014 under the first reading. | Different numbers; goldens depend on it | Window-local: at each t, take the 120 x-values, robust-z each pillar with that window's median/MAD, clip, form C(s) for every s in the window, then Z = clip(robust z of C(t) against the window's C). Each print is then a pure function of 120 x-values per pillar. Record in DECISIONS.md; Phase 1 confirms the timeline fits. |
| S2 | **Per-series aggregation rule.** "Calendar-month averages" is clear for daily/weekly series but M2 sources differ: ECB BSI is end-of-month stock, PBOC M2 end-of-period, BOJ M2 average outstanding, FRED `M2NS` monthly average. Missing daily rates (holidays) and months with 4 vs 5 Wednesdays also need a rule. | Mixed averaging bases inject bias into 6-month growth | `series.agg` in the methodology/catalog (`avg`/`last`/`native`) with the rule per series, decided from phase 0 findings; days without a rate are skipped, not forward-filled. |
| S3 | **Numeric edge rules:** MAD = 0 behaviour; clip placement (per-pillar z and final Z); rounding rule for the 1-decimal headline; one-decimal vs full precision stored. | Golden pinning | Methodology file declares: MAD zero -> z = 0 and flag; clip applied to each z_i and to Z; store full-precision `score`, round only on output (round half to even stated). |
| S4 | **Where unit scaling and constant-FX k live.** Growth is scale-free per series, but net liquidity F = WALCL - WDTGAL - RRP needs consistent units (USD mn vs bn), and R and M sum currencies. | Connector-side scaling would be unhashed, unversioned | Observations stored in source-native units with `unit` recorded; the versioned, hashed methodology holds per-series scale and the k constants (average 2025 USD value per currency, frozen in phase 1 from observed H.10 rates). Connectors only assert unit and plausibility band. |
| S5 | **Back-test provenance.** Phase 1 and the phase 3 `backfill` need a defined vintage policy and a `vintage_basis` label. | R-D4 says every back-test output states its basis | See "Point-in-time" section: record `vintage_basis` strings in the research outputs now, using the same words the service will later store. |
| S6 | **Core boundary and import rule** (S4's sibling): core consumes native-frequency observations (golden `inputs.csv` = exactly what a store snapshot yields), does aggregation inside, takes `mode` and an `asof_date`, returns a typed result plus manifest/hash. | If aggregation lives outside core the notebook and service can diverge | As described in Pattern 1. Add the import-boundary test in phase 1. |
| S7 | **Mode rules in the methodology, not code:** per-mode required series, FX source (ECB reference for flash/nowcast, H.10 for official), staleness cut-off (75 days), carry rule (last 3-month average growth), 28-day window. | Report scatters these in prose | `[modes.*]` tables in `gli-v1.0.toml`, hashed with it. |
| S8 | **Report inconsistency to resolve with phase 0 evidence:** the Flash is described as containing BOJ data, but the report's own October example has the Flash on 2 November and BOJ assets arriving "by 4 November". On early-in-month Mondays BOJ (and possibly the last Fed Wednesday) will not be complete. | Flash contents change | Treat Flash completeness as "whatever is complete, rest carried, `fresh_weight_share` and `degraded` say which" rather than a fixed set; phase 0 records actual BOJ and H.4.1 release lags. |
| S9 | **Golden format and independent oracle** (section above). | Phase 1 exit test is "golden files committed" | Adopt format above in phase 1. |

### Before planning phase 3

| # | Detail | Recommended resolution |
|---|--------|------------------------|
| S10 | Operation names and `kind` values: `freshness` vs `status`; is there an `official` alias for "latest of preliminary/final"; default `kind` on `latest`. | Op name `status`; `kind` in {nowcast, flash, preliminary, final, official}; default `official`. |
| S11 | Dead-man mechanism (above); webhook target supplied in phase 4. | Heartbeat ping plus failure notice; `Notifier` protocol in phase 3. |
| S12 | History prints: how pre-service months (2014-present) are stored without breaking D7's four statuses. | Backfill rows use `kind='final'`, `origin='backfill'`, explicit `vintage_basis`, never presented as live official prints; no new status is introduced. Flag for owner at phase 3 discussion because it is a reading of D7. |
| S13 | Print link to vintages: high-water-mark plus per-series digests rather than one link row per observation (Pattern 4). | Record as an interpretation of D9. |
| S14 | Fetch windows: full history for monthly and weekly series (small), incremental `observation_start = max known - 60 days` for daily FX; ECB `updatedAfter` where phase 0 confirms it works; FRED realtime-range queries paginated for ALFRED. | Decide per series in the catalog after phase 0. |
| S15 | `explain` semantics: data effect = print(M) vs print(M-1) on the new snapshot; revision effect = print(M-1) on new snapshot vs print(M-1) on its original snapshot; both in z-space per pillar. `vs` accepts a period or a print id. | Specify in the ops model; core exposes a two-snapshot diff. |
| S16 | Verify tolerance policy across architectures (multi-arch image): inputs hash exact; band exact; floats rel 1e-9. | Same comparator as goldens. |
| S17 | SQLite version assertion: `sqlite3.sqlite_version_info >= (3, 51, 3)` at open, with an explicit dev override env var. The cloud container has 3.53.1, but a stock slim Debian base may ship an older library that Python links dynamically, so R-O4 is an image-build problem to solve in phase 4, checked at runtime from phase 3. | Add check in `store/` now. |
| S18 | FRED auth strategy as a plug point: v1 key as URL parameter (deployed), phase 0's workaround for the container (per PROJECT.md wrinkle). Redaction hook is mandatory because httpx exceptions embed URLs. | `FredAuth` strategy object; connector code does not care. |

## Build Order within the Fixed Phases

Dependencies drive order; items within a step can be parallel.

### Phase 0: Source smoke tests (no `gli` package yet)
1. `research/phase0/` smoke scripts (plain `httpx`) with a shared **fixture recorder** that saves bodies to `tests/fixtures/http/<source>/<series>/<ts>.<ext>` plus a redacted request sidecar. These fixtures are reused by phase 1 (data) and phase 3 (connector tests), so record the shape phase 3 needs, not ad hoc dumps.
2. Per source: confirm id, unit, start date, plausibility band, release calendar; BOJ `getMetadata` discovery; one PBOC table parse by row label; FRED auth path (v1 key-as-param vs alternatives) and whether ALFRED realtime-range output is compact enough for backfill; ECB revision-history/`updatedAfter` availability; vintage availability per source (decides what `vintage_kind` each source can offer).
3. Output `docs/SOURCES.md` (exit test) plus a machine-readable **draft `series catalog`** (series_id, source, key, unit, freq, agg rule, plausibility band, fallback, release rule). This catalog is the hand-off that lets phase 1 build `inputs.csv` and phase 3 build `connectors/catalog.py`.
4. Resolve S8's BOJ/H.4.1 timing facts.

### Phase 1: Notebook prototype (pure library, no I/O)
1. Settle S1-S4, S6, S7 in DECISIONS.md (before code).
2. Loader: fixtures -> `ObsSet` (long-format `inputs.csv` shape). This is the same shape the service's snapshot will later produce.
3. `core`: `aggregate` -> `growth` -> `standardise` (window-local) -> `composite` -> `score/bands/variants` (including 45/35/20 and equal weights, weight-sensitive flag) -> `compute_monthly` -> `compute_print`. Causality test (truncate-and-recompute equals full-run row).
4. `modes`: flash and nowcast (carry, frozen yardstick, fresh-weight share, degraded + named stale inputs).
5. `manifest.py` and `inputs_hash`; `methodology.toml` v1.0 with hash loader.
6. `research/` notebooks: variant comparison via stage seam, band frequencies, pillar correlations, 2020 distortion. These produce the G2 evidence.
7. Freeze: methodology v1.0 file, then generate goldens (real tier), add the test-only reference oracle (synthetic tier), commit `manifest.json` with hashes. Exit test: goldens committed and `pytest` reproduces them from `gli.core`.

### Phase 2: Validation (research extra only)
1. Commit the pre-registered protocol config (targets, horizons, lags 0-6, nulls) and hash it before computing any result.
2. Consume the phase 1 history from `compute_monthly`; statsmodels/bootstrap in `research/validation/`.
3. Write `docs/VALIDATION.md`; define the disclaimer text as one constant (`models/envelope.py`) to be set after G3. Nothing here touches `store` or adapters.

### Phase 3: Core service (library + CLI; no HTTP)
1. Project skeleton: `pyproject`/`uv.lock`, `config.py` (env or mounted file secrets), logging with redaction, `models/` (Envelope, Print, Error taxonomy).
2. `store/`: schema, migrations, immutability triggers, reader/writer split, snapshot query, version assertion. Property tests: append-only enforced; asof selection; hwm replay.
3. Raw payload and fetch log; `Obs` insert-on-change.
4. Connectors, each as fetch + pure parse, tested offline with `httpx.MockTransport` over phase 0 fixtures: FRED (+ ALFRED backfill, redaction), ECB, BOJ, PBOC (+ `override`). Order: FRED, ECB first (they carry most of the inputs and the US vintages), then BOJ, then PBOC last (most fragile, fallback-heavy).
5. `core/calendar` + `planner` (pure; fake clock tests for all four statuses, backstop, catch-up rules).
6. `runner` (flock, run records, isolation, idempotent print insert, degraded propagation).
7. `ops.py` registry and read operations over the reader; `gli backfill` for history prints.
8. `verify` + replay. Exit tests: goldens reproduce through `core`, replayed vintage reproduces a stored print, `gli verify` green on a fixture store.
9. CLI adapter (first of three): `run`, `verify`, `latest`, `history`, `components`, `explain`, `recompute`, `status`, `methodology`, `backfill`, `override`.
10. `scheduler.tick()` as a library function with fake-clock tests and the `Notifier` protocol (log-only default); not yet wired to a server.

### Phase 4: Interfaces and packaging
1. `api/rest.py` generated from the registry; bearer auth on the privileged op; error mapping.
2. `mcp_server.py`: HTTP (mounted) and stdio. Decide stdio privilege (S11-adjacent): `gli_run` is not offered over stdio unless explicitly enabled, since stdio has no bearer header; over HTTP the token is checked from a request-scoped context.
3. Three-surface contract test and schema-parity snapshot (R-A2); MCP smoke on both transports (exit test).
4. `render.py` SVG at official print (planner gains an "artifact missing" work item, so prints created in phase 3 get SVGs idempotently); embedded chart page reading `/v1/history`.
5. `notify.py` outbox + webhook (Monday update, failure, heartbeat); `gli serve` wires scheduler + REST + MCP in one process, one worker.
6. Image: multi-arch, base pinned by digest, system SQLite >= 3.51.3 verified at build and boot; Tailscale Serve; OpenClaw registration and `SKILL.md` naming `gli latest --json` as fallback.

### Phase 5: Parallel run
Operate; no new components beyond a weekly canary (opt-in live test) and observation of Preliminary-to-Final revisions through existing reads. The planner's nowcast/flash/preliminary/final rules get their first real exercise here, so keep the planner's decisions loggable (`run` table records which work items were considered and why skipped).

## Anti-Patterns

### Anti-Pattern 1: A second implementation of the formula
**What people do:** Vectorised notebook code for history plus a "simple" per-print function in the service.
**Why wrong:** Divergence the first time the notebook is tweaked; breaks R-I1 and the golden guarantee.
**Instead:** Pattern 1. The print is the last row of the same pipeline; research variants substitute stage callables.

### Anti-Pattern 2: Overwriting on re-fetch, or inserting a row per fetch
**What people do:** Upsert latest values (silently rewrites history), or append every fetched row (unbounded growth, no signal).
**Instead:** Insert only on change with two clocks; freshness from `source_fetch`.

### Anti-Pattern 3: Hashing computed outputs, or row ids
**Why wrong:** Cross-architecture float drift and rewritten `obs_id`s make `verify` and idempotency flaky.
**Instead:** Hash the consumed input values only; compare outputs with tolerance.

### Anti-Pattern 4: Storing derived presentation state in prints (regime, revision size)
**Why wrong:** A print would depend on other prints, not just inputs, and verify gets circular.
**Instead:** Derive regime and revisions on read from immutable rows.

### Anti-Pattern 5: Schedule-time correctness
**What people do:** "Fire at 08:25 Monday" with the state of work implicit in whether the timer fired.
**Instead:** Pattern 2; every trigger runs the same idempotent planner.

### Anti-Pattern 6: Opening the DB across a host/VM boundary
**What people do:** Read the WAL database from a notebook or `gli mcp` on the macOS/Windows host through a bind mount of the container volume.
**Why wrong:** WAL needs all processes on the same host (shared-memory file); across a VM boundary it can corrupt or misread.
**Instead:** `docker exec -i gli gli mcp` and `docker exec gli gli ...`; notebooks read a `VACUUM INTO` copy or the REST API.

### Anti-Pattern 7: Secrets in stored or logged URLs
**Why wrong:** FRED v1 takes the key as a query parameter; httpx errors embed URLs; `source_fetch.request` and `run.error` would persist the key (violates R-O3).
**Instead:** Redaction hook at the client; store only the redacted request; test that no fixture or DB row contains the key pattern.

## Scaling Considerations

Single-user private service; scaling is about data volume, not users.

| Concern | Today (12 series, 1 user) | Later |
|---------|---------------------------|-------|
| DB size | Tens of MB: raw payloads dominate; content-addressed dedupe plus zlib | Prune nothing (D9). If payload volume bites, store payloads only on change (already deduped by hash). |
| Print compute | ~132-month window, milliseconds | Vectorised history for backfill: seconds |
| Concurrency | One writer, many readers (WAL) | Not needed; second host would mean a different design, outside D3 |
| Source polling | Hourly-ish ticks, well under FRED 120 req/min | Backoff and per-connector politeness only |

## Integration Points

### External Services

| Service | Integration Pattern | Notes |
|---------|---------------------|-------|
| FRED / ALFRED | `httpx` JSON/CSV, v1 key param in deployment; realtime-range query for vintages | Auth path in the dev container unresolved (PROJECT.md); `FredAuth` strategy isolates it. Row cap per request means paginate. |
| ECB Data Portal | SDMX-CSV over HTTP, `updatedAfter` for increments if phase 0 confirms | Euro-area M2 date drives the Preliminary date; enlargement breaks are a data-property check |
| BOJ API | JSON/CSV, series codes via `getMetadata` | Operator may change without notice; keep the FRED `JPNASSETS` fallback for assets (no verified M2 fallback) |
| PBOC | HTML/XLS scrape: index page -> date-stamped link -> row label parse; manual override | Highest breakage risk; override file enters through the same parse path with `origin='manual'` |
| Webhook target | POST via outbox | Owner supplies in phase 4; heartbeat gives dead-man |
| Tailscale Serve / OpenClaw | Localhost bind; `openclaw mcp add` to `/mcp` | Phase 4 and G4 |

### Internal Boundaries

| Boundary | Communication | Notes |
|----------|---------------|-------|
| adapters -> `ops` | In-process call with pydantic models | Only way to reach behaviour |
| `ops`/`runner`/`verify` -> `core` | Pure function call | `core` has no reverse dependency |
| `connectors` -> `store` | Via runner, writer API | `parse` is pure and used by replay |
| `runner` <-> `scheduler`/REST/CLI | `run_once()` under flock | Single entry point for writes |
| `mcp_server` <-> everything | Only via `ops` | SDK churn confined to one file |

## Sources

- /home/user/glisy/BUILD_BRIEF.md (D1-D12, R-*, phases, gates): HIGH
- /home/user/glisy/docs/GLI-design-report.md (formula, calendar, schema principles, interface table): HIGH; S1 and S8 are inconsistencies found by reading it closely, not stated in it
- /home/user/glisy/.planning/PROJECT.md (constraints, FRED auth wrinkle): HIGH
- Environment check 2026-11-16 (Python 3.13.18, SQLite 3.53.1, `mcp` 2.3.0, pydantic 2.13.5, pandas 3.0.5, numpy 2.5.3 present in the container): HIGH that they are installed, not that they behave as assumed
- Behaviour of FastAPI model-as-Query parameters, `mcp` 2.x structured output/ASGI mounting, FRED realtime-range row shape, `flock` semantics: MEDIUM, from prior knowledge, not exercised; confirm in phase 3/4 spikes

---
*Architecture research for: self-hosted Global Liquidity Index service (GLI v1.0)*
*Researched: 2026-11-16*
