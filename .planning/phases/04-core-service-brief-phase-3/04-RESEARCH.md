# Phase 4: Core service (brief phase 3) - Research

**Researched:** 2026-11-24
**Domain:** Python library plus CLI: connectors (FRED/ALFRED, ECB, BOJ, PBOC and the publisher sources behind the frozen inputs), append-only SQLite vintage store, level-triggered planner and `gli run`, `gli verify` with replay, port of the frozen GLI v1.0 formula into `src/gli`
**Confidence:** MEDIUM-HIGH (store, formula port, planner, connector parsing: verified by reading and running in this container; the FRED v1 realtime-range row shape is documentation-level only, no recorded fixture exists)

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions

#### History and print links (owner answers, 2026-11-24)
- **D-01:** Pre-service months (2014 to today) are stored as `kind='final'`, `origin='backfill'` with an explicit `vintage_basis`. They are never presented as live official prints, and no fifth status is introduced (a reading of D7). Every back-test output says it comes from backfill (RD-4). They do not count toward Phase 6's "three Preliminary-to-Final revisions". — **Reversibility:** one-way — the stored schema values and the verify rules depend on it; undoing needs a migration of stored prints.
- **D-02:** A print links to the observation vintages it used by an observation high-water mark, a `known_at` cutoff and policy, plus a per-series digest table (about 12 rows per print), not one link row per observation (a reading of D9). Replay recomputes from stored observations up to that mark. — **Reversibility:** one-way — the schema and the replay contract rest on it.
- **D-03:** "Two consecutive official prints" for a regime change (D6) is derived on read from stored prints, not stored on each print. — **Reversibility:** reversible — nothing stored depends on it.
- **D-04:** Flash is "whatever is complete, remainder carried": it uses every input that has arrived, carries the last growth rate for the rest, reports `fresh_weight_share`, and is flagged `degraded` naming each carried or stale input (S8, RI-3, RI-4). Real BOJ and H.4.1 release lags recorded in Phase 1 (`docs/SOURCES.md`) set the calendar; the planner confirms them.

#### Dependencies and layout
- **D-05:** Runtime dependencies are `httpx2` (K24, owner choice 2026-11-23), pandas, numpy, `pydantic` and `tzdata`, plus stdlib sqlite3, argparse and `fcntl`. FastAPI, `mcp` and `uvicorn` arrive in Phase 5. `scipy`, `statsmodels`, notebooks and matplotlib stay in the research group and never enter the image. `pyproject.toml` and `uv.lock` change in this phase for the first time since Phase 3 (record in DECISIONS). `requires-python >= 3.12`.
- **D-06:** The formula is ported once into a new `src/gli` package, driven by `methodology/gli-v1.0.toml` (hash checked on load; a changed file is refused). The frozen research copy `research/phase1/liqindex` and the independent oracle `tests/oracle` stay untouched and act as checks: the goldens must reproduce from `src/gli` and agree with both. K36 (no `src/gli` before G2) is lifted by G2 and G3 approval. — **Reversibility:** costly — the package name and layout are referenced everywhere.

#### FRED key and live data
- **D-07:** No FRED API key exists. The key is read only from an environment variable or a mounted file (RO-3); it never appears in the repo, logs, stored fetch records or fixtures. ALFRED backfill is built and proven offline from recorded ALFRED fixtures. The owner adds the key to the `glisy` environment (credential form) later, and one live backfill then runs; Phase 4 does not block on it. The opt-in canary is built but not part of the default test run, and runs live only when the owner allows it.
- **D-08:** Standing data rules carried from owner decisions: use official free endpoints; cache every fetch and never loop over FRED (K30 stance); 2 s politeness per host; comply with each publisher's free-use policy (K29, obligations implemented at G4); fair use assumed (2026-11-23). The recorder's scrub check and allowed-host list govern all network use.

#### Process
- **D-09:** Phase 4 has no gate. When its exit test passes, work stays on `claude/admiring-meitner-yupx2k` and the owner merges to `main` (main has the owner's other changes); nothing is pushed to or merged into main by the agent. Work continues into Phase 5 on the feature branch as instructed.

#### Settled earlier and carried forward (not reopened)
- D1 to D12 of the brief (first-party core, Python, one SQLite file in WAL mode, GLI v1.0, four statuses, `synthetic dollar index` naming, append-only storage, single-package `gli`, localhost bind, standing disclaimer line).
- Fixtures-first offline tests (`httpx2.MockTransport` over `tests/fixtures*`), connectors with named fallbacks, unit and plausibility-band asserts (a x1000 error is rejected), retry with backoff, failure isolation, PBOC links from the index page and parsed by row label, a manual-override command.
- China M2 / PBOC total assets keep the BIS x10 basis for now (K100); Japan M2 from FRED `MYAGM2JPM189S` (K25); PBOC treated as any API (K28); ICE files stay (K27). SQLite system library at least 3.51.3 for the image (a Phase 5 concern, the store must not rely on a newer API).

### Claude's Discretion
- Schema column details, table names, migration mechanism, module layout inside `src/gli`, CLI flag details, retry and lock-file specifics, and fixture-to-connector mapping, within the decisions above and the design report's schema principles.
- Spike choices for ALFRED realtime-range pagination and row shape, the planner's completeness predicate, and the SQLite source decision (research flag: partial).

### Deferred Ideas (OUT OF SCOPE)
- Band-trigger (empirical percentile bands) as a v1.1 candidate: parked until after the parallel run (K100).
- Opt-in live canary runs and the one-time live ALFRED backfill: wait for the FRED key.
- Cross-architecture (ARM64) reproduction: tested when an ARM64 environment exists; may complete in Phase 5.
- Deployment host (G4), K29 release obligations (G4), PBOC 2011 to 2014 pages, ECB equity-index history length, akshare host decision, China M2 single-source review.
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| RD-1 | Connectors for FRED, ECB, BOJ, PBOC over plain HTTP, each with the report's named fallback | Source-to-connector map and fallback chain in "Connector patterns"; every parser already exists fail-closed in `research/phase1/liqio/loaders.py` and `research/phase0/parse_pboc.py`; recorded fixtures per source listed; the frozen inputs also need NY Fed and BIS adapters (K37, K41) |
| RD-2 | Units and plausibility band, retry with backoff, failure isolation | Static band alone is NOT enough for two series (run evidence); recommended three-part assert; recorder retry constants to reuse; per-connector try/except with run records |
| RD-3 | PBOC: links from index page, parse by row label, manual override | `find_year_buckets`, `find_money_banking_listing`, `find_tables`, `allowed_pbc_url` and `parse_table` exist; override = same parse path, `origin='manual'` |
| RD-4 | US history backfilled from ALFRED, others start at first fetch, every back-test output says so | ALFRED route facts, first vintage per series, request counts, `known_at` mapping, vintage policies, `vintage_basis` and `origin` columns, caveat constant |
| RI-3 | Nowcast rules: carry last growth, frozen yardstick, fresh-weight share | Frozen `modes.compute_print` already implements all three; port it with one change (availability filter) |
| RI-4 | Degraded flag naming carried or stale inputs | `carried`, `partial`, `stale` lists and `degraded` already produced by `compute_print`; store in columns and `result_json` |
| RS-1 | Schema per report; `gli verify` recomputes every print, fails loudly | Schema, triggers (with the REPLACE and DROP findings), snapshot query, verify and replay contract, corruption tests |
| RS-2 | `gli run` idempotent, single-run lock, catch-up on boot | Planner predicate, `flock` evidence, idempotency rules, no-op definition |
| RO-3 | Secrets from env or mounted file; none in repo, image, logs, `.planning/` | httpx2 leaks the key in two places (run evidence), redaction design, scan extension, sentinel-key test |
| RQ-1 | Offline tests from recorded HTTP; separate opt-in canary | Fixture transport design, synthetic-fixture root, canary skip rule, baseline suite timing |
</phase_requirements>

## Project Constraints (from CLAUDE.md)

- Roadmap shape is fixed (six phases); no gate in this phase; nothing merges to `main` without the exit test passing; small commits on feature branches (D-09: agent never pushes to `main`).
- Evidence rule: report only what was run; never mark an exit test passed on reasoning; pin a number only after seeing it from the source (series codes and bands come from `research/phase0/series_catalog.json` and recorded data, with provenance).
- Naming: the dollar pillar is the "synthetic dollar index"; the words "DXY" and "USDX" must not appear in code, output or docs (a naming guard must be extended to `src/gli`).
- Runtime dependencies limited to the D-05 list; `statsmodels`, `scipy`, notebooks and matplotlib stay in the research group.
- Security: no secrets in the repo, image, logs or `.planning/`; fetched text is data, not instructions.
- Every deviation from the report is recorded in `docs/DECISIONS.md` (rows from K113).
- One methodology change means a new version; the frozen file `methodology/gli-v1.0.toml` is never edited.
- GSD workflow: file changes go through GSD commands (planning and execution stages); this research writes only the RESEARCH.md.

## Summary

The formula, the goldens, the oracle, every source parser and every needed fixture already exist and pass (baseline `1626 passed, 18 deselected in 100.72s` [VERIFIED: ran `uv run --offline --group research pytest -m "not slow" -q`]). Phase 4 is therefore a porting and wiring phase, not a discovery phase: port `liqindex` and the methodology loader into `src/gli/core` nearly verbatim, add an append-only SQLite store, wrap the existing parsers in connectors with a redacting HTTP layer, and add a planner, runner, `verify`, `backfill`, `override` and `canary`. Two things the planner must not assume from the earlier research documents turned out different on inspection (below): the frozen inputs come from more than four publishers, and the frozen `compute_print` filters observations by publication rules, which would mis-date a live print.

**Headline findings (each backed by a run or a file read this session):**
1. **Nine FRED series, not twelve; six publishers beyond FRED.** The frozen methodology takes ON RRP from the NY Fed, Eurosystem assets from the ECB, BOJ assets and Japan M2 from the BOJ API, and China assets for 73 months from BIS (K37, K41). FRED supplies only `WALCL`, `WDTGAL`, `M2NS` and six `DEX*` rates (`DEXCHUS` feeds the frozen constant k only and is not consumed). So the connector set is FRED, ECB, BOJ, PBOC plus NY Fed and BIS adapters, with Treasury, DBnomics and FRED mirrors as named fallbacks.
2. **Parsers reproduce the golden inputs exactly.** Running the existing parsers over the recorded history fixtures gave zero missing and zero differing values against `tests/golden/gli-v1.0/real/inputs.csv` for WALCL, WDTGAL, M2NS, DEXUSEU, ECB assets, ECB M2 and BOJ assets; BOJ M2 differs only by the three `definition_step` months that come from a second BOJ series code. This makes a "connector output equals golden input" test and a "golden through the store" exit test feasible offline.
3. **The frozen `compute_print` applies a publication-rule filter that contradicts a data-driven planner.** With the same stored data, an official print for 2025-10 as of 2025-11-26 carries `us_m2` and `ea_m2` (score 28.943, degraded), and as of 2025-11-27 carries nothing (score 29.448) [VERIFIED: ran `modes.compute_print` on the golden inputs]. The rule date for both M2 inputs is month end plus 27 days, while the ECB calendar prints 26 November for October (SOURCES.md line 283). The service must make the availability filter the store snapshot, not the rules; goldens keep the rule filter.
4. **No recorded FRED v1 response exists, so the ALFRED "realtime-range row shape" cannot be verified from the repo.** The recorded ALFRED material is `alfredgraph.csv` (one series and one vintage per request), the `downloaddata` form POST (a vintage matrix) and the vintage-date lists. The v1 JSON shape is documentation-level and tagged `[ASSUMED]`; offline v1 fixtures must be synthetic and labelled so.
5. **SQLite triggers alone do not make a table append-only.** `INSERT OR REPLACE` and `REPLACE` overwrote a trigger-protected row without firing the DELETE trigger (score 1.0 became 77.0); `DROP TRIGGER` and `DROP TABLE` are allowed. A `BEFORE INSERT` guard trigger closes the REPLACE hole (it also blocks `INSERT OR IGNORE`, so idempotency must be a pre-check). Triggers are accident protection; `gli verify` must also check the schema and recompute everything [VERIFIED: ran in scratch scripts].
6. **A static min/max band does not catch two of the sixteen unit errors; a ratio guard does.** For TGA a divide-by-1000 of the latest value (912) sits above 0.5 x historic minimum (796); for ON RRP a x1000 of the latest value sits below 2 x maximum. A "ratio to the median of recent stored values" guard with factor 100 had a worst historical deviation of 22.05 (TGA, 2008-12-17) and 2.44 (Fed assets), so it rejects both error directions with no false positive over 24 years [VERIFIED: ran on the golden inputs].
7. **Canonical input bytes are 0.48 to 0.90 MB per print.** Do not store them; store `inputs_hash` and per-series digests and regenerate on verify. The digest table has 16 rows for an official print and 22 for flash and nowcast, not "about 12" [VERIFIED: ran `modes._consumed_ids`; case files read].
8. **Six frozen tests and one lint will fail when `src/gli` and the new pyproject land**, by design of the earlier guards (list under Pitfalls). New test files need basenames that do not exist in the research trees.
9. **`httpx2` leaks the key in two places.** It logs the full URL at INFO under logger `httpx2`, and `HTTPStatusError` and the `TransportError` request both embed the query string with `api_key` [VERIFIED: ran against `MockTransport`].
10. **A `live_from` marker is needed** so the planner never turns 150 historical months into live Preliminary prints.

**Primary recommendation:** Port the frozen formula verbatim into `src/gli/core` (with an explicit `availability` switch), build the store with a `BEFORE INSERT` guard plus UPDATE and DELETE triggers and a schema-integrity check in `verify`, drive everything from a level-triggered planner whose completeness predicate is the existing `last_complete_month` logic applied to a store snapshot, and prove the exit test by ingesting the recorded history fixtures through the real connectors into a scratch store and recomputing the golden `expected_monthly.csv`.

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| Formula (aggregate, growth, robust z, composite, modes, inputs hash) | Domain core (pure `gli.core`) | none | One implementation (RI-1); no I/O, no clock, import-boundary tested |
| Fetch, retry, redaction, host allow-list | Connector/network layer (`gli.http`, `gli.connectors`) | none | Only layer that touches the network or the key |
| Unit and plausibility assertion, quarantine | Connector layer | Store (rejects NULL/NaN) | Connector knows units; store only stores |
| Raw payloads, observations, prints, run records | Store (SQLite, WAL) | Runner (sole writer) | Append-only, one writer; readers open read-only |
| Single-run lock | Runner (`flock` on a file in the data directory) | none | Kernel releases on crash; spans processes |
| "What should exist now" (statuses, catch-up) | Planner (pure given store snapshot and `now`) | Core calendar (date maths) | Level-triggered so a missed run is harmless |
| Snapshot (high-water mark, `known_at` cutoff, policy) | Store reader | Core (consumes frames) | Same query serves compute, verify and replay |
| Recompute and tamper detection | `verify` | Core, store reader | Non-zero exit naming the print |
| PBOC link discovery and manual override | Connector layer (parse is pure) | CLI (`override` verb) | Override re-enters the same parse path |
| CLI verbs | CLI adapter (argparse) | Library functions | Library first, no HTTP surface in this phase |

## Standard Stack

### Core (runtime, D-05)
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| `httpx2` | 2.16.2 (pinned, already in `uv.lock`) | Sync HTTP client for connectors | Owner decision K24/K100 [CITED: docs/DECISIONS.md K100 item 3]; `Client`, `MockTransport`, `HTTPTransport`, `TimeoutException`, `NetworkError`, `RemoteProtocolError`, `HTTPStatusError`, `ProxyError` all present [VERIFIED: ran `import httpx2`] |
| `pandas` | 3.1.1 (pinned, in lock) | Monthly aggregation, rolling windows in the ported formula | Frozen formula uses it |
| `numpy` | 2.5.5 (pinned, in lock) | Vector maths | Frozen formula uses it |
| `pydantic` | 2.14.4 (resolved by `uv lock` in a scratch probe; adds `annotated-types` 0.8.0, `pydantic-core` 2.50.5, `typing-inspection` 0.4.5) | Config, run reports and CLI JSON models; reused by Phase 5 | D-05 [VERIFIED: ran `uv lock` in scratch dir] |
| `tzdata` | 2026.6 (the lock already lists it, but only behind pandas' marker `sys_platform == 'emscripten' or sys_platform == 'win32'` [VERIFIED: uv.lock line 969], so a Linux install does not get it from pandas; declare it directly per D-05) | `zoneinfo` for America/New_York Monday 08:25; needed on images with no system tz database | `ZoneInfo('America/New_York')` offsets -5 h (November) and -4 h (March, 2026-03-09 is already DST) confirmed against this container's system tz data [VERIFIED: ran]; the declared `tzdata` was installed by the scratch `uv sync` |
| stdlib `sqlite3`, `argparse`, `fcntl`, `tomllib`, `hashlib`, `html.parser`, `zipfile`, `zoneinfo`, `logging` | Python 3.13.18 here; `requires-python >=3.12` | Store, CLI, lock, methodology, parsing | Locked by D3/D9 and the stack notes |

### Supporting (test/dev, already in the research group)
| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| `pytest` | 9.2.0 | Test runner | All tests; project `test_command` is `uv run --group research pytest -q -m "not slow" && uv run --group research python -I research/phase0/scrub_check.py` [VERIFIED: .planning/config.json] |
| `httpx2.MockTransport` | n/a | Offline HTTP replay | Fixture transport maps canonical sidecar URL to body, status and content type |

### Build backend for the console script
`uv_build>=0.11,<0.12` with `[project.scripts] gli = "gli.cli:main"` and the `[tool.uv] package = false` line removed worked: `uv lock` (75 packages) and `uv sync --frozen` installed the project editable and `uv run --frozen gli` ran, in a scratch copy with uv 0.11.32 [VERIFIED: ran]. The project name must change from `gli-phase0-research` to `gli` (the lock entry changes). A wider `uv_build` range for uv 0.13.x is `[ASSUMED]` (A2). Build-system requirements are not recorded in `uv.lock`, so the pin is the only reproducibility lever.

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| `fcntl.flock` | `filelock` | Extra dependency, only for Windows; not needed (container is Linux) |
| Hand-built retry helper (reuse the recorder's constants) | `tenacity` | Extra dependency for a 15-line helper |
| stdlib `html.parser` for PBOC | `lxml` | Only if a later table breaks the parser; not speculative |

**Installation (planning-time shape, `uv lock` verified in scratch):**
```toml
[project]
name = "gli"
requires-python = ">=3.12"
dependencies = ["httpx2==2.16.2", "numpy==2.5.5", "pandas==3.1.1", "pydantic>=2.12,<3", "tzdata"]
[project.scripts]
gli = "gli.cli:main"
[build-system]
requires = ["uv_build>=0.11,<0.12"]
build-backend = "uv_build"
```
Keep the `research` dependency group and `constraint-dependencies = ["narwhals<2.29"]` unchanged. Add `src` and `tests/service` to pytest `testpaths`/`pythonpath` (see Validation Architecture).

## Package Legitimacy Audit

`gsd_run query package-legitimacy check --ecosystem pypi` was run on the five D-05 packages and the three new transitive packages [VERIFIED: ran]. All eight came back `SUS`, for reasons that do not indicate hallucination: `too-new` reflects the date of the latest release (a release within weeks), `unknown-downloads` reflects that PyPI exposes no download counts, `no-repository` for pandas and numpy is a metadata gap. PyPI first-upload dates (run against the PyPI JSON API) show the packages are not new.

| Package | Registry | Age (first upload) | Downloads | Source Repo | Seam verdict | Disposition |
|---------|----------|--------------------|-----------|-------------|--------------|-------------|
| httpx2 | PyPI | 2026-05-11 (6 months, 24 releases) | not exposed | github.com/pydantic/httpx2 | SUS (too-new, unknown-downloads) | Owner-chosen (K24, K100), already pinned and locked since Phase 1; keep, no new install |
| pandas | PyPI | long-lived | not exposed | none in metadata | SUS (too-new, unknown-downloads, no-repository) | Already pinned and locked (K48 lock-diff test); keep |
| numpy | PyPI | long-lived | not exposed | none in metadata | SUS (too-new, unknown-downloads, no-repository) | Already pinned and locked (K48); keep |
| pydantic | PyPI | 2017-05-03 (212 releases) | not exposed | github.com/pydantic/pydantic | SUS (too-new, unknown-downloads) | Owner-listed in D-05; new to the lock; keep |
| tzdata | PyPI | 2016-08-20 (39 releases) | not exposed | github.com/python/tzdata | SUS (too-new, unknown-downloads) | Owner-listed in D-05; already a lock entry (pandas pulls it only on Windows and Emscripten), so the version is already resolved; keep |
| annotated-types | PyPI | 2022-05-02 (9 releases) | not exposed | github.com/annotated-types/annotated-types | SUS (unknown-downloads) | Transitive of pydantic; keep |
| pydantic-core | PyPI | 2022-04-20 (165 releases) | not exposed | github.com/pydantic/pydantic | SUS (too-new, unknown-downloads) | Transitive of pydantic; keep |
| typing-inspection | PyPI | 2025-02-13 (11 releases) | not exposed | github.com/pydantic/typing-inspection | SUS (too-new, unknown-downloads) | Transitive of pydantic; keep |

**Packages removed due to [SLOP] verdict:** none.
**Packages flagged [SUS]:** all eight, as above. The precedent for this project is D-31/K7: an automated lock-diff test in place of a human install checkpoint. Recommendation: extend `test_lock_diff.py` (its `BASELINE` names `gli-phase0-research`, which will become `gli`) so the lock gains exactly pydantic, pydantic-core, annotated-types and typing-inspection, plus the `gli` rename. If the planner prefers the protocol's literal rule, it adds one `checkpoint:human-verify` before the `uv lock`; the packages are owner-named so this is the planner's call. No `postinstall` concept applies to PyPI wheels. Package names came from the owner's D-05 list, not from search.

## Architecture Patterns

### System Architecture Diagram

```
 trigger: `gli run` (host cron / manual) | boot (Phase 5: `gli serve`) | `gli backfill` | `gli override`
        |
        v
  flock(<db>.lock, LOCK_EX|LOCK_NB) --busy--> exit 4 "busy"  (second holder refused; kernel frees on crash)
        | acquired
        v
  open writer (WAL, foreign_keys=ON, busy_timeout) -> assert sqlite_version >= 3.51.3 (dev override) -> migrate (user_version)
        |
        |  per connector (sequential, each in try/except; one run_connector row each)
        |    http.get(url allow-listed, polite 2 s/host, retry 429/5xx/timeouts, body cap)
        |        -> raw_payload (sha256 of decoded bytes, zlib, dedup) + source_fetch (redacted URL, status, error)
        |    parse(bytes)  [pure]  -> Obs rows
        |    assert unit label + static band + ratio-to-recent guard  --fail--> quarantine (no obs; fetch row parse_ok=0)
        |    insert only changed values (known_at = fetch time, or ALFRED realtime_start)
        v
  planner.due(now_utc, snapshot)  [pure]
        |  Preliminary(M)?  Final(M)?  Flash(M)?  Nowcast(week)?   (+ live_from guard)
        v
  for each due item:  snapshot(hwm, cutoff, policy) -> core.compute_print(availability="snapshot")
        |             exists(kind, ref, revision, methodology_hash, inputs_hash)? yes -> skip
        |             no -> ONE txn: INSERT print + print_series (16 or 22 digest rows)
        v
  UPDATE run(status ok|partial|failed) ; exit 0 | 2 (connector failures) | 4 (busy) | 1 (fault)

 read side:  gli latest | status | verify | verify --replay   (read-only handle: file:...?mode=ro)
```

### Recommended Project Structure
```
src/gli/
  __init__.py  __main__.py  cli.py  config.py  redact.py  disclaimer.py
  core/            # PURE, import-boundary tested: methodology.py (parse+validate, bytes+hash), stages.py,
                   #   pipeline.py, modes.py, compare.py, manifest.py (inputs hash + per-series digest), calendar.py
  store/           # schema.py (DDL + ordered migrations), db.py (open rw/ro, pragmas, version assert),
                   #   writer.py, reader.py (snapshot, latest), integrity.py (schema check)
  http.py          # polite client: allow-list, redirects off, size cap, retry, redaction, injected sleep/clock
  connectors/      # base.py (Obs, assertions), catalog.py (+ catalog.toml with provenance), fred.py, ecb.py, boj.py,
                   #   pboc.py + pboc_parse.py, nyfed.py, bis.py, treasury.py, dbnomics.py
  planner.py  runner.py  lock.py  backfill.py  verify.py  override.py  canary.py
tests/service/     # NOT named gli (K36 guard flags any directory called gli); unique test basenames
tests/fixtures_service/   # synthetic fixtures only, own README and integrity test (never under tests/fixtures: the Phase 0 call-log lint)
```
This follows `.planning/research/ARCHITECTURE.md` with Phase 5 items removed. Names are discretion (CONTEXT).

### Pattern 1: Port the formula once, verbatim, with one switch
**What:** Copy `stages.py` (331 lines), `pipeline.py` (349), `modes.py` (548), `compare.py` (87) and the pure half of `methodology_file.py` (406) into `src/gli/core/`, changing only imports and the points below. The frozen copy and `tests/oracle` stay untouched and are the independent checks (D-06).
**Changes allowed:**
- `modes.compute_print` gains `availability: "rules" | "snapshot"`. `"rules"` keeps `obs_f = pseudo_real_time(obs, params, asof)` (this is what generated the golden mode cases and the K63 accuracy statistics); `"snapshot"` uses `obs` as given (the store already limited it). Evidence for why: finding 3 above; the line is `obs_f = pseudo_real_time(obs, params, asof)` [VERIFIED: research/phase1/liqindex/modes.py:447].
- Split IO from pure: `load_methodology(path)` stays IO (read bytes once, hash, compare to `<path>.sha256`, `tomllib`), the parse and validate parts are pure. The service stores the exact file bytes in a `methodology` table and checks the hash again from the stored body.
- Factor a per-month `is_complete(obs, params, month)` out of the loop body of `last_complete_month` (pipeline.py:296 onwards), since the planner needs completeness of a specific month, not only the greatest one.
**Keep:** the public stage vocabulary, `STAGE_COLUMNS`, the comparator constants (`REL_TOL = 1e-9`, `ABS_TOL = 1e-12`, `BOUNDARY_TOL = 1e-9`) and exact-field list.
**Import boundary:** apply the research test pattern (`research/phase1/tests/test_import_boundary.py`: allowed stdlib list, forbid `os`, `sys`, `pathlib`, `httpx*`, `socket`, `open`) to `src/gli/core`, with `hashlib` and `json` allowed for manifest code.

### Pattern 2: One snapshot query serves compute, verify and replay
```sql
-- :hwm = max obs_id at compute time, :cut = known_at cutoff, window bounds from the manifest
SELECT series_id, obs_date, value FROM (
  SELECT series_id, obs_date, value,
         ROW_NUMBER() OVER (PARTITION BY series_id, obs_date ORDER BY known_at DESC, obs_id DESC) rn
  FROM observation
  WHERE obs_id <= :hwm AND known_at <= :cut AND obs_date >= :lo AND obs_date <= :hi)
WHERE rn = 1 AND value IS NOT NULL
```
With an index on `(series_id, obs_date, known_at)` and 100,565 rows (golden size plus 5 percent synthetic revisions) a full-history snapshot returned 48,739 rows in 0.07 to 0.09 s, and ten narrow-window snapshots took 0.07 s in total [VERIFIED: ran in-memory benchmark]. A NULL `value` row means "source withdrew the value"; do not insert NULL rows for first-seen blanks (the golden inputs skipped 560 blank DEXCAUS values and the other missing days, never filling them).

### Pattern 3: Level-triggered planner (what exists vs what should exist)
See "Planner completeness predicate" below. The planner is a pure function `due(now, snapshot, prints, live_from)`; the runner executes it after ingest. Running it twice is a no-op by construction.

### Pattern 4: Append-only DDL (verified shape)
```sql
CREATE TABLE print(print_id INTEGER PRIMARY KEY AUTOINCREMENT, kind TEXT NOT NULL, ref_period TEXT NOT NULL, ... ) STRICT;
CREATE TRIGGER print_no_update  BEFORE UPDATE ON print BEGIN SELECT RAISE(ABORT,'print is append-only'); END;
CREATE TRIGGER print_no_delete  BEFORE DELETE ON print BEGIN SELECT RAISE(ABORT,'print is append-only'); END;
CREATE TRIGGER print_no_replace BEFORE INSERT ON print
  WHEN EXISTS (SELECT 1 FROM print WHERE kind=NEW.kind AND ref_period=NEW.ref_period AND revision=NEW.revision
               AND methodology_hash=NEW.methodology_hash AND inputs_hash=NEW.inputs_hash)
  BEGIN SELECT RAISE(ABORT,'print exists'); END;
```
Same three triggers for `observation`, `raw_payload`, `source_fetch`, `methodology`, `print_series`, `artifact` (Phase 5). Because the guard also blocks `INSERT OR IGNORE`, the writer checks existence first (single writer under the lock, so the check-then-insert is safe) and never emits `OR REPLACE` or `OR IGNORE`. Set `PRAGMA recursive_triggers=ON` as a second layer (it also blocks REPLACE) [VERIFIED: ran sqlcheck scripts].

### Anti-Patterns to Avoid
- **A second formula path in the service** (a "point" print function next to `compute_monthly`): breaks RI-1; the print is the last row of the same pipeline.
- **Trusting triggers as a security boundary:** `DROP TRIGGER`/`DROP TABLE` pass; `verify` compares the schema and recomputes.
- **Storing `inputs_canonical` per print:** 0.5 to 0.9 MB each, about 50 nowcasts a year; regenerate from the snapshot.
- **`raise_for_status()` or `str(exc)` in logs or stored errors:** embeds the URL with the key (run evidence).
- **Applying the publication-rule filter to live prints:** see finding 3.
- **Looping per vintage over FRED** (5,693 single-vintage GETs): conflicts with the K30 standing rule and takes about 3.2 hours at 2 s per request.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Parsing fredgraph, ECB csvdata, BOJ getDataCode, NY Fed operations, PBOC tables | New parsers | Port `liqio/loaders.py`, `liqio/rrp.py`, `parse_pboc.py`, `pboc_history.py` | Already fail-closed and shown equal to the golden inputs (finding 2) |
| Retry and politeness | New policy | Constants of `research/phase0/recorder.py`: `RETRY_STATUS = frozenset({429, 500, 502, 503, 504})` (line 56), `BACKOFF_S = (2.0, 4.0)` (57), `MAX_WAIT_S = 60.0` (58), 2 s per host, Retry-After seconds honoured, body cap 5,000,000 bytes | Same behaviour as the recording phases; the recorder's `_sleep` and `_monotonic` patch points show how to inject a clock |
| Secret scan | New regex set | `research/phase0/scrub_check.py` patterns (`token32`, `api_key_eq`, `Bearer `) | Already allow-list governed; extend by arguments (see Pitfall 7) |
| Tolerant comparison | New comparator | `compare.close`, `compare.compare_rows`, `display_equal` (ported) | Manifest tolerances `rel 1e-9`, `abs 1e-12`, `display_boundary 1e-09`; `verify` and goldens must use the same one |
| Inputs hash | New canonical form | `modes.inputs_canonical` (sorted keys, no whitespace, `repr(float(v))`, includes `asof_date` for every kind) | Pinned by 8 golden case files; any other form breaks them |
| Cross-process lock | Lock-file-exists or a DB lock row | `fcntl.flock` | Same-process second descriptor refused (`BlockingIOError` errno 11), child process refused, acquired after release [VERIFIED: ran] |
| Time zones | Fixed UTC offsets | `zoneinfo` + `tzdata` | Monday 08:25 ET is 13:25 UTC in November and 12:25 UTC after the March change [VERIFIED: ran] |

**Key insight:** every hard part (formula, parsers, comparator, hash, recorder behaviour) was built and frozen in Phases 1 to 3. The risk in this phase is divergence while copying, so copy and test against the frozen copy, never rewrite.

## Findings by research focus area

### 1. ALFRED, FRED routes and the backfill

**What the repo records [VERIFIED: files read]:**
- v1 `series/observations` without a key answers 400: `{"error_code":400,"error_message":"Bad Request.  Variable api_key is not set.  Read https:\/\/fred.stlouisfed.org\/docs\/api\/api_key.html for more information."}` (tests/fixtures/fred/v1_observations_no_key.json:1). v1 takes `api_key` only as a URL parameter (SOURCES.md:158, K15).
- v2 (`fred/v2/release/observations`) accepts the injected Bearer header, returns current values in bulk by cursor, and ignores vintage parameters (byte-identical body, `tests/fixtures/fred/v2_ignored_params.json`). The recorded docs index lists that single v2 endpoint (`tests/fixtures/fred/v2_docs_index.html`).
- `fredgraph.csv` is key-free, one series per request, current values only (header `observation_date,<ID>`, empty fields for missing).
- ALFRED `alfredgraph.csv`: one series and one `vintage_date` per request; header second column ends with the vintage date (`observation_date,WALCL_20200109`); a vintage before the first answers 404 with an empty body (`tests/fixtures/alfred/vintage_before_first_walcl.meta.json`: status 404, bytes 0); a multi-id request honours the vintage for the first id only; a comma list of vintages applies only the first.
- ALFRED `downloaddata` form POST returns a zip holding `README.txt` and `vintages_starting_<date>.csv`, a matrix `observation_date,WALCL_20200109,WALCL_20200116,WALCL_20200123` with empty fields before an observation is released (for example 2020-01-15 is empty in the first column and 4175850 in the second and third). Observation 2020-01-15 therefore became known at vintage 2020-01-16. A full-history POST was never tried (SOURCES.md:172).

**First real vintage per series and counts since 2014-01 [VERIFIED: parsed the `form_selected_vintage_dates` select of each `tests/fixtures/alfred/downloaddata_*.html`]:**

| Series (consumed) | Earliest vintage | Vintages from 2014-01 | Current-vintage rows from 2002-12 (golden inputs) |
|---|---|---|---|
| `WALCL` | 2011-07-07 | 671 | 1,248 |
| `WDTGAL` | 2011-07-07 | 671 | 1,248 |
| `M2NS` | 1996-12-12 | 381 | 286 |
| `DEXUSEU`, `DEXJPUS`, `DEXUSUK`, `DEXCAUS`, `DEXSDUS`, `DEXSZUS` | 2014-03-18 | 662, 662, 662, 662, 660, 662 | 6,004 each |

Consequences: single-vintage GETs for the nine consumed series from 2014-01 would be 671+671+381+3,970 = **5,693 requests (about 3.2 hours at 2 s per request)**; that is a loop over FRED and conflicts with the K30 stance, so it must not be the default. The v1 realtime-range route needs about one request per series (nine requests) if the row count stays under the documented 100,000-row limit per call (SOURCES.md:168, `[CITED]`); current-vintage volume is 38,806 rows for the nine series, and revisions add rows. How many revision rows exist is **not known** (no recorded v1 response). FX has no real vintage before 2014-03-18, so a point-in-time print for 2014-01 or 2014-02 has no FX data under a strict `known_at <= asof` rule.

**Recommended routes (planner's discretion, recommended order):**
1. **v1 `series/observations`** with `realtime_start`/`realtime_end` range, key from environment variable or mounted file, one request per series, `observation_start=2002-12-01`. `known_at` = `realtime_start` at `T00:00:00Z`, `vintage_kind='pit'`. Row shape `{realtime_start, realtime_end, date, value}` with `"."` for missing and `9999-12-31` for current rows is `[ASSUMED]` (A1); FRED docs could not be fetched this session (`fred.stlouisfed.org` did not resolve). The first live run (owner key) must record a real fixture; until then the v1 fixtures are synthetic, generated by a test helper from the recorded ALFRED matrix and labelled synthetic in `tests/fixtures_service/README.md`.
2. **v2 bulk (Bearer)** for current values, then **`fredgraph.csv`** (key-free) as the last current-value route; both have `vintage_kind='snapshot'`. K68 item 4 names "FRED v2 bulk release pulls" as the US fallback.
3. **Offline proof of ALFRED semantics from recorded files:** parse the `downloaddata` matrix and the single-vintage CSVs into the same `(date, value, realtime_start)` rows, assert first-known versus revised handling, and run WDTGAL 2025-10-16 against 2025-12-04 (value 851952 in both, ratio 1.0) and the WTREGEN pair 957.990 versus 957990 (ratio 1000.0) through the unit guard (K23).

**Key handling:** `GLI_FRED_API_KEY` or `GLI_FRED_API_KEY_FILE` (names are discretion). Without a key, skip the keyed routes and record "skipped: no key" (not an error) so a keyless `gli run` still works on `fredgraph.csv` and the unit tests need no key.

### 2. Planner completeness predicate, statuses, no-op

**Release lags in the frozen methodology [VERIFIED: methodology/gli-v1.0.toml, lines quoted]:** `us_fed_total_assets` `publication = { lag_days = 1, from = "observation_date" }` (81); `us_tga` same (95); `us_on_rrp` `{ lag_days = 0, from = "observation_date" }` (114); `ea_eurosystem_assets` `{ lag_days = 4, from = "observation_date" }` (132); `jp_boj_assets` `{ lag_days = 5, from = "period_end" }` (144); `cn_pboc_assets` `{ lag_days = 13, from = "period_end" }` (161); `us_m2` `{ lag_days = 27, from = "period_end" }` (177); `ea_m2` `{ lag_days = 27, from = "period_end" }` (189); `jp_m2` `{ lag_days = 11, from = "period_end" }` (207); `cn_m2` `{ lag_days = 13, from = "period_end" }` (222); H.10 rates `publication = { rule = "following_monday" }` (237 to 279). So the rule Preliminary date is the 27th of M+1 for every month (K74). These are rule dates, not publisher dates: ECB prints 26 Nov 2026 for October (SOURCES.md:283, `tests/fixtures/ecb/calendar_mfm.html`), and BOJ Accounts are listed for 2026-11-05 and 2026-12-03 (SOURCES.md:275), so the BOJ lag is 5 days for October but 3 days for November. Hence completeness must be decided from stored data, with the calendar used only to start polling and to set the backstop.

**Completeness is already coded** in `pipeline.last_complete_month`: "A month M is complete when every native input has a value in M, every avg input has an observation dated after M or on M's last occurrence of its observation weekday, and every dollar-index member has an observation dated after M" (pipeline.py:296-303). The planner reuses it on a store snapshot (as `is_complete(obs, params, month)`). Gap-tolerance rule: a month is complete only if the check holds for that month, not just for a later one.

**Status table (all four are level-triggered; `now` = injected clock, converted with `zoneinfo`):**

| Stored `kind` | Due when | Computed with | Notes |
|---|---|---|---|
| `nowcast` | `now >= Monday 08:25 America/New_York` of an ET week and no nowcast stored with `asof` in that week | `compute_print(kind="nowcast", ref=month of asof)`; `_check_schedule` requires ref equal to the as-of month [VERIFIED: modes.py:368-375] | At most one per ISO week; `asof` is the true run date (never back-filled: a past Monday's knowledge cannot be recreated). Catch-up after downtime emits one nowcast for the current week |
| `flash` | `now >= first Monday of M+1 08:25 ET`, run date inside month M+1, `is_complete(M)` false, no Preliminary(M) and no Flash(M) stored | `compute_print(kind="flash", ref=M)`; requires ref equal to as-of month minus one and fails with "already complete" if M is complete | Per D-04: whatever is complete, remainder carried; reports `fresh_weight_share`, `partial`, `carried`. Mark `late` in `result_json` when run date is after that Monday's week |
| `preliminary` | `is_complete(M)` true on the snapshot and no Preliminary(M) stored, `M >= live_from`; OR backstop: `now >= first Monday of M+2 08:25 ET` | `compute_print(kind="official", ref=M, asof=run date)` | Backstop prints are degraded with `carried` naming the missing inputs (report: "publishes anyway with that input carried") |
| `final` | Preliminary(M+1) stored and no Final(M) stored | same official call, later as-of | Distinct `kind` from Preliminary, so a Final identical in value still creates a row; reruns on unchanged data create nothing |

**No-op rule:** `gli run` with unchanged inputs adds no `observation`, `raw_payload`, `print` or `print_series` rows (fetch log and run rows do grow, and that is stated in the test). Idempotency key: `(kind, ref_period, revision, methodology_hash, inputs_hash)`, with `asof_date` inside the hash for every kind (K62; manifest cases confirm `inputs_canonical` carries `asof_date`), so the same Monday re-run gives the same hash. Choose one date convention for `asof_date` (recommend the America/New_York calendar date) and test across midnight.

**Flash lags, confirmed on a real case:** `flash-2025-10` (as of 2025-11-03) carried `jp_boj_assets`, `cn_pboc_assets`, `us_m2`, `ea_m2`, `jp_m2`, `cn_m2`, listed `ea_eurosystem_assets` as partial, and had `fresh_weight_share` 0.526 [VERIFIED: ran, case file read]. With a 5-day BOJ lag the BOJ month-end value is available on a first Monday only when that Monday is the 6th or 7th, and the last Friday's ECB assets (lag 4) are published after a first Monday that falls on the 1st to 3rd. This confirms S8: Flash membership varies by month, so "whatever is complete" is the only stable definition. The planner should confirm real BOJ and H.4.1 dates against the recorded schedule (BOJ Accounts, SOURCES.md:275; H.4.1 released Thursday 12 Nov for Wednesday 11 Nov, SOURCES.md:270).

**Live versus backfill boundary:** add an append-only `store_meta` row `live_from_period` written once at the first successful backfill or first run. Without it the planner sees 150 months with no Preliminary and fires them as live prints. Months before `live_from` are only ever `final`/`backfill`.

### 3. SQLite source and store design

**Container facts [VERIFIED: ran]:** Python 3.13.18, `sqlite3.sqlite_version` 3.53.1, WAL accepted, `STRICT` tables, `RETURNING`, `Connection.setconfig` and `autocommit` available. The floor of 3.51.3 is an image concern (Phase 5); the store must not depend on anything newer than the floor and uses only features from SQLite 3.37 or older (STRICT 3.37, window functions 3.25, RETURNING 3.35). Assert `sqlite3.sqlite_version_info >= (3, 51, 3)` at open with a documented dev override environment variable (S17). Do not use `sqlite3.version` (deprecated; a DeprecationWarning was printed under 3.13).

**Connection discipline:** writer opened only inside the run, `PRAGMA journal_mode=WAL`, `foreign_keys=ON`, `busy_timeout`, `recursive_triggers=ON`, `BEGIN IMMEDIATE` for writes, `isolation_level=None` with explicit transactions; all other handles `file:...?mode=ro` (a read-only handle refused an INSERT in the check). One transaction per series ingest and one per print.

**Schema (names are discretion; shape follows ARCHITECTURE.md and D-01 to D-03):**

| Table | Key columns and rules |
|---|---|
| `store_meta` | append-only key/value (`live_from_period`, `store_created_at`) |
| `methodology` | `version`, `sha256`, `body` (exact file bytes as TEXT or BLOB; the hash is of those bytes) |
| `raw_payload` | `sha256` of decoded bytes (PK), zlib `bytes`, `size`, `content_type`; matches the fixture convention of storing the decoded body |
| `source_fetch` | `fetch_id`, `run_id`, `connector`, `source_key`, `request_redacted`, `fetched_at`, `http_status`, `payload_sha256`, `parse_ok`, `rows_seen`, `rows_new`, `error_redacted`, `origin` (`live`, `manual`), `connector_version` (parser identity, so replay can detect parser drift) |
| `series` | logical id, source, unit, frequency, agg rule, role |
| `observation` | `obs_id` AUTOINCREMENT, `series_id`, `obs_date`, `value REAL NULL`, `known_at`, `recorded_at`, `vintage_kind` (`pit`, `snapshot`), `fetch_id`, `source_key` (e.g. `MAM1NAM2M2MO` versus `MAMS3ANM2C`), `flag` (e.g. `definition_step`, `bis_backfill`); index `(series_id, obs_date, known_at)` |
| `print` | `print_id`, `kind` CHECK in (`nowcast`,`flash`,`preliminary`,`final`), `ref_period`, `revision`, `origin` CHECK in (`live`,`backfill`), `vintage_basis`, `asof`, `obs_hwm`, `known_at_cutoff`, `vintage_policy`, `methodology_hash`, `inputs_hash`, `score REAL` (full precision), `band`, `degraded`, `fresh_weight_share`, `result_json`, `run_id`, `code_version`, `created_at`; CHECK `origin='backfill'` implies `kind='final'`; UNIQUE `(kind, ref_period, revision, methodology_hash, inputs_hash)` |
| `print_series` | `print_id`, `series_id`, `n_rows`, `first_obs`, `last_obs`, `max_known_at`, `max_obs_id`, `series_digest` (SHA-256 of that series' `[[date, repr(value)]]` list from the canonical form); **16 rows for official, 22 for flash and nowcast** |
| `run`, `run_connector` | operational; `status` ok / partial / failed; never rewritten after `finished_at` |

`obs_hwm` plus `known_at_cutoff` plus `vintage_policy` is the D-02 link. For live prints the cutoff is the run instant and the policy is `strict`; for backfill prints it is the vintage policy below. A revision arriving later raises `obs_id` above the stored mark, so the old print still replays and the next Final gets a different `inputs_hash`.

**Storage size sanity:** `fixtures_history` is 20 MB uncompressed; the snapshot query cost is trivial; the golden full history is 95,777 input rows (48,739 from 2002-12 on after the 1971 FX starts are cut) [VERIFIED: ran]. Fetch with `observation_start` at 2002-12 to avoid storing unused FX history.

**Idempotence rules:** (1) raw payload dedup by SHA-256; (2) observation inserted only when the value differs from the latest visible row for that `(series, date)`; (3) never insert a NULL row for a first-seen blank; (4) print existence pre-check by the idempotency key; (5) one print per kind per period per input set. A re-fetch with changed bytes but unchanged parsed values (for example a per-request token in a page) stores a payload and no observation.

### 4. Formula port, goldens, `gli verify`, replay

**What the goldens pin [VERIFIED: manifest.json read]:** tolerances `{"abs": 1e-12, "display_boundary": 1e-09, "rel": 1e-09}` (lines 379-382); exact fields `band, band_w45_35_20, band_equal, display, official, weight_sensitive, mad_zero1, mad_zero2, mad_zero3, mad_zeroC, degraded, carried, partial, stale, inputs_hash` (lines 13-29); tiers: `hand` (toy methodology, window 4), `synthetic` (168 months 2003-01 to 2016-12, 5 case files), `real` (2003-01 to 2026-09, `expected_monthly.csv` 187 KB, `inputs.csv` 2.5 MB, 3 case files), with SHA-256 for each file and `methodology_sha256` 829b56937576071afc713c6fc68f87c470485a2ae78c8269cf56d068f3800f8c. The golden methodology copy is byte-identical (manifest hash equals the methodology hash).

**Timing [VERIFIED: ran]:** reading real inputs 0.11 s; `compute_monthly` for 285 months 0.10 s; one `compute_print` 0.27 s; so 153 backfill prints in under a minute even computed individually.

**Service-side golden replays (the exit test, SC1):**
1. **Core replay:** `src/gli.core` on `tests/golden/gli-v1.0/*/inputs.csv` with the methodology file reproduces every `expected_monthly.csv` row under the manifest comparator, all three tiers, and the 8 case files (`mode` cases with `availability="rules"`, `inputs_hash` exact). Agreement with `research/phase1/liqindex` and with `tests/oracle/plain_oracle.py` on the same inputs.
2. **Store replay (the stronger proof):** ingest the recorded history fixtures through the real connectors into a scratch store, run `gli backfill` under the `latest` policy, and compare every stored print's stage values to `real/expected_monthly.csv` (153 official months 2014-01 to 2026-09 plus the 2013-12 warm-up that is not stored).
3. **Replayed vintage:** after step 2 add a later vintage that revises one old value; assert the old print still verifies (hwm excludes it), a new print gets a new `inputs_hash`, and `gli verify` is green. Then `gli verify --replay` rebuilds a scratch store from `raw_payload` and `source_fetch` in `fetched_at` order with the same ingest code and recomputes; mismatch fails.
4. **Corruption shows failure:** with a raw `sqlite3` connection that drops the trigger first, (a) change a stored `score`, (b) change an `observation.value` inside a print's window, (c) alter a `raw_payload` blob, (d) drop a trigger, (e) alter the stored methodology body; each must give a non-zero `gli verify` exit that names the print (or the table for (c) to (e)).

**`verify` contract:** per print, rebuild the snapshot from `(obs_hwm, known_at_cutoff, vintage_policy)`, regenerate canonical bytes and per-series digests (exact), recompute with the same `compute_print` call and compare with `compare_rows` (floats within tolerance; bands, flags, `carried`, `partial`, `stale`, `inputs_hash` exact). Output one JSON object per mismatch with `print_id`, `kind`, `ref_period`, `field`, expected, got; exit 1 on any mismatch. Also check: payload SHA-256 equals its key, schema/trigger set equals the expected normalised `sqlite_master` text, methodology body hash equals the stored hash and equals `methodology/*.sha256` when the file is present.

### 5. Connector patterns

**Source map (what each frozen input actually comes from, and its recorded fixtures):**

| Input | Primary adapter (route) | Named fallback | Fixtures (history / recent / failure) |
|---|---|---|---|
| `us_fed_total_assets` (WALCL), `us_tga` (WDTGAL), `us_m2` (M2NS), six `DEX*` | FRED (v1 realtime range with key, else v2/`fredgraph.csv`) | v2 bulk release pulls and the Board's XML packages (K68 item 4); TGA also Treasury Fiscal Data | `tests/fixtures_history/fred/fredgraph_*.csv`; `tests/fixtures/fred/v2_rel*_*.json`; `tests/fixtures/alfred/*`; `tests/fixtures/treasury/ocb_recent.json`; failures `v1_observations_no_key.json` (400), `fredgraph_unknown_series.html` (404 HTML), `v2_bad_cursor.json` (400) |
| `us_on_rrp` | NY Fed Markets API, Wednesday stock built from overnight reverse-repo operations (`liqio/rrp.py`) | FRED `RRPONTSYD` (billions, daily): convert explicitly and record as fallback | `tests/fixtures_history/nyfed/rp_results_2003_onward.json` (7,591 operations), `tests/fixtures/nyfed/*`; failure `fail_bad_date.json` (400, empty body) |
| `ea_eurosystem_assets` | ECB `ILM.W.U2.C.T000000.Z5.Z01` (`TIME_PERIOD` ISO week to Friday) | FRED `ECBASSETSW` | `tests/fixtures_history/ecb/ilm_eurosystem_assets_full.csv`; `tests/fixtures/ecb/ilm_*.csv`, `ilm_updated_after.csv`; failures `fail_unknown_key.json` (404 problem+json), `fail_malformed_key.html` (400 HTML) |
| `ea_m2` | ECB `BSI.M.U2.N.V.M20.X.1.U2.2300.Z01.E` | DBnomics ECB mirror | `bsi_m2_full.csv`, `bsi_m2_include_history_*.csv` (extra columns `ACTION`, `VALID_FROM`, `VALID_TO`), `tests/fixtures/dbnomics/ecb_m2_mirror.json` |
| ECB FX (flash, nowcast) | ECB `EXR.D.<CCY>.EUR.SP00.A` for USD, JPY, GBP, CAD, SEK, CHF | none needed (H.10 is the official-print route) | `ecb/exr_reference_rates_2013_onward.csv`, `tests/fixtures/ecb/exr_recent.csv` |
| `jp_boj_assets` | BOJ `BS01` `MABJMTA` | FRED `JPNASSETS` | `boj/bs01_mabjmta_full.csv`; failures `fail_unknown_code.json` (400, `M181013E`), `fail_unknown_db.json` (400, `M181005E`), `fail_csv_requested.csv` (JSON error body despite csv request) |
| `jp_m2` | BOJ `MD02` `MAM1NAM2M2MO`; for 2003-01 to 2003-03 `MAMS3ANM2C` flagged `definition_step` | none verified (do not invent one; a missing month shows as carried or stale) | `boj/md02_m2_full.csv`, `boj/md02_m2cds_2003q1.csv`, `tests/fixtures_history/boj2/md02_m2cds_200304_200804.csv` |
| `cn_pboc_assets`, `cn_m2` | PBOC Chinese-site tables via index page, year bucket, "货币统计概览" page, attachments; `gb18030` | assets: BIS `WS_CBTA M.CN.B.XDC.CNY.N` times 10 (73 frozen months); M2: none, manual override | `tests/fixtures/pboc/*`, `tests/fixtures_history/pboc/{bs,ms}_YYYY.htm`, `bis/cbta_cn_full.csv`; failure behaviour `is_missing` (404 or 200 without a table is "missing, never zero") |

Method of the BOJ parse: `parse_boj_csv` fails closed on `NEXTPOSITION` not empty; the BOJ manual states the limits `getDataCode` 250 series codes and 60,000 data points per request, with `NEXTPOSITION` feeding `STARTPOSITION` [VERIFIED: tests/fixtures/boj/manual_en.pdf, pdftotext]. One series with a few hundred months never pages, so fail-closed is acceptable. Always send `lang=en` (default answers Japanese in Shift_JIS, SOURCES.md:236).

**Connector-to-golden equivalence evidence [VERIFIED: ran the loaders over the history fixtures against `real/inputs.csv`, rows from 2002-12]:**

| Series | Reference rows | Parsed rows | Missing | Extra | Value differences |
|---|---|---|---|---|---|
| WALCL | 1,248 | 1,248 | 0 | 0 | 0 |
| WDTGAL | 1,248 | 1,248 | 0 | 0 | 0 |
| M2NS | 286 | 286 | 0 | 0 | 0 |
| DEXUSEU | 6,004 | 6,004 | 0 | 0 | 0 |
| ECB ILM | 1,250 | 1,250 | 0 | 0 | 0 |
| ECB BSI M2 | 286 | 286 | 0 | 0 | 0 |
| BOJ assets | 287 | 287 | 0 | 0 | 0 |
| BOJ M2 | 286 | 283 | 3 (the `definition_step` months) | 0 | 0 |

NY Fed and PBOC/BIS equivalence were not run (the Wednesday-stock builder and the PBOC census code are larger); the planner includes them in the same test.

**HTTP layer facts [VERIFIED: ran against `httpx2.MockTransport`, httpx2 2.16.2]:**
- `httpx2.Client(transport=httpx2.MockTransport(handler), timeout=httpx2.Timeout(10.0), follow_redirects=False)`; `HTTPTransport(retries=...)` exists (default 0) so connect retries are the policy's job.
- `HTTPStatusError` text is `Server error '500 Internal Server Error' for url 'https://api.example.test/x?api_key=SECRETKEY&series_id=A'`: the key is in the exception message. `ReadTimeout` carries `e.request.url` with the key.
- Logger `httpx2` logs `HTTP Request: GET https://api.example.test/x?api_key=SECRETKEY "HTTP/1.1 200 OK"` at INFO. Set `httpx2` and `httpcore2` (and `httpx`, `httpcore` as the phase 0 clients did) to WARNING and add a redacting filter on every handler.
- `Retry-After` is read as seconds only (recorder behaviour); `429` was never provoked live, so 429 and 5xx fixtures are synthetic by necessity and must be named so.

**Assertions per connector (recommended, evidence-based):**
1. **Unit label:** assert the publisher's unit text where the response carries one (FRED v2 `units`, ECB `UNIT`/`UNIT_MULT`, BOJ `UNIT`, PBOC unit row `Unit: 100 Million Yuan` and the M2 file's `Unit:100 Million` with a line break before `Yuan`).
2. **Static band** `[0.5 x smallest positive, 2 x largest]` from the full golden history. Observed history bounds (from 2002-12): WALCL 712,809 to about 8.97 million; WDTGAL 1,592 to 1,792,430; M2NS 5,801.1 to 23,339.6; DEXJPUS 75.72 to 163.86; `us_on_rrp` 0 to 2.3668e12 with 541 zeros; others in the run output. Phase 0 bands were provisional and are too narrow for the full history (K56), so compute the service catalog bands from the golden inputs with a recorded rule and provenance (CLAUDE.md: pin numbers only from data).
3. **Ratio to recent stored values** (factor 100 against the median of the last N stored values; N = 26 weekly, 60 daily, 12 monthly; skipped when the median is 0). Worst historical ratio: TGA 22.05 at 2008-12-17, Fed assets 2.44 at 2008-12-10, all FX and monthly series below 1.41 [VERIFIED: ran]. This rejects the TGA divide-by-1000 and the ON RRP x1000 that the static band misses.
4. **Vintage unit switch (ALFRED):** a revised value for an existing `(series, date)` that differs by about 1000 is rejected (the recorded WTREGEN pair, K23).
5. **Quarantine:** a failing assertion stores the raw payload and a `source_fetch` row with `parse_ok=0` and a redacted error, inserts no observations, marks the connector failed in the run, and lets other connectors continue; the affected input then ages and becomes carried or stale (RI-4).

**Failure isolation and exit codes (recommended):** each connector in its own try/except with its own transaction; run status `ok`/`partial`/`failed`; `gli run` exits 0 (ok), 2 (completed with connector failures), 4 (lock busy), 1 (fault). Phase 5 builds the failure notice from `run.status`.

**PBOC:** reuse `find_year_buckets`, `find_money_banking_listing`, `find_tables`, `parse_table_any`, `total_assets_row`, `m2_row`, `is_missing`, `to_https` and `allowed_pbc_url` (host `www.pbc.gov.cn`, prefixes `/diaochatongjisi/` and `/en/3688247/`; `ALLOWED_HOST = "www.pbc.gov.cn"`, `ALLOWED_PREFIXES = ("/diaochatongjisi/", "/en/3688247/")` parse_pboc.py:22-23). A link found in fetched text is fetched only after the allow-list accepts it; links are followed only from index, year and listing pages, never from a table body. Dated paths are never constructed (paths changed between 2025 and 2026). Live use needs only the current and previous year tables; history ingestion for the golden proof reads the year tables in `tests/fixtures_history/pboc`. The frozen history keeps BIS x10 for 2002-12 and 2009-01 to 2014-12 (K41, K68 item 2); whether to adopt the recovered 2002, 2009 and 2010 tables is an owner item, so the connector must reproduce the frozen chain.
**Manual override:** `gli override pboc --table balance_sheet|money_supply --file PATH`: read a local file (size cap, regular file only), store it as `raw_payload`, run the same `parse_table_any` path, insert observations with `origin='manual'`, `known_at` = command time, never UPDATE an existing row. A value that differs from the stored one is a new row, so history is preserved.

### 6. Lock, catch-up, secret scan, CLI, pyproject

- **Lock:** `<db>.lock` opened per run, `LOCK_EX|LOCK_NB`; busy exits 4 with a message that names no secret. Concurrency test uses two descriptors in one process and a child process (both refused while held) [VERIFIED: ran].
- **Catch-up on boot in this phase:** every `gli run` start evaluates the planner, so "boot" is each invocation; `gli serve` boot (Phase 5) calls the same function. Test with a fake clock: run at T0, run again six weeks later, assert the due set equals the missed Preliminary and Final prints plus exactly one current-week nowcast and no old nowcasts.
- **CLI verbs this phase:** `run`, `verify` (`--replay`, optional `--goldens DIR` for a fresh-checkout proof), `backfill`, `override`, `latest`, `status`, `canary`, all with `--db` (or `GLI_DB`) and `--json`. Output of `latest` and any listing includes `origin`, `vintage_basis`, the standing D12 line (read from one constant, copied from `research/phase2/disclaimer.toml`: `standing = "The index has not been shown to forecast returns."`, `in_force = "standing"`) and, for backfill prints, a fixed back-test note (RD-4).
- **Secret scan:** `scrub_check.py` patterns are `token32`, `api_key_eq` (the bytes `api_key=`) and `bearer` (`Bearer `). Planted code `f"Bearer {key}"` and `f"...api_key={key}"` gave two hits and exit 1; with `--tokens-only` it gave 0 hits [VERIFIED: ran]. Allowlist entries are accepted only for fixture bodies, never for source. So: build FRED params as a dict (`params={"api_key": key}`), run `scrub_check.py --tokens-only src/gli`, and add a sentinel test (below) as the real guard.
- **pyproject:** see Installation. After the rename, update `test_lock_diff.py` `BASELINE` and its expected additions, and `test_stack_phase3.py::test_pyproject_keeps_runtime_dependencies_empty` (asserts `data["project"]["dependencies"] == []`).
- **Project config:** `.planning/config.json` `build_command` compiles only `research/phase0 research/phase1 research/phase2`; extend it with `src`.

### 7. Validation (summarised here, detailed below)
Every success criterion maps to an offline test; the opt-in canary is skipped unless `GLI_CANARY=1` because the project `test_command` runs plain `pytest -m "not slow"`.

## Common Pitfalls

### Pitfall 1: Triggers that do not protect
**What goes wrong:** `INSERT OR REPLACE`, `REPLACE` and `DROP TRIGGER`/`DROP TABLE` bypass UPDATE/DELETE triggers; `INSERT OR IGNORE` is blocked by the guard trigger.
**How to avoid:** guard trigger plus `recursive_triggers=ON`, writer pre-checks existence, never emits OR REPLACE/IGNORE; `verify` checks the schema text.
**Warning signs:** a score changed with no new print row; `print_no_replace` missing from `sqlite_master`.

### Pitfall 2: Publication-rule filter in live prints
**What goes wrong:** a Preliminary computed on the day data arrives is degraded because the rule date is a day later (score 28.943 versus 29.448 in the run).
**How to avoid:** `availability="snapshot"` for the service; `"rules"` only for golden mode cases and pseudo-real-time backtests.

### Pitfall 3: Unit errors that pass a static band
**What goes wrong:** TGA divided by 1000 and ON RRP times 1000 stay inside `[0.5 x min, 2 x max]`.
**How to avoid:** unit label assert, ratio-to-recent guard (factor 100), vintage unit-switch guard; test with the WTREGEN fixtures and planted values.

### Pitfall 4: Key leakage through exceptions and logs
**What goes wrong:** `HTTPStatusError`, `TransportError.request.url` and the `httpx2` INFO log carry `api_key=`; `source_fetch.request` and `error` columns persist it.
**How to avoid:** one request wrapper that never lets an exception string escape (catch, map to a code, store the redacted URL), loggers at WARNING plus a redacting filter, a `Secret` wrapper whose `repr` is masked, a sentinel-key test over logs, the DB and exceptions.

### Pitfall 5: Existing guards that will fail by design
These frozen tests assert "no `src/gli`", the old package name or empty runtime dependencies and must change in the first plan, each with a DECISIONS row: `research/phase0/tests/test_naming.py::test_no_service_package_directory` (line 57), `research/phase1/tests/test_formula_tracer.py` (line 103), `research/phase1/tests/test_guards_phase1.py::find_gli_package` (K36 over `research`, `tests`, `methodology`; it flags any directory named `gli` or file `gli.py`, which is why the new tests live in `tests/service`), `research/phase2/tests/test_guards_phase3.py::find_gli_phase3` (line 224), `research/phase1/tests/test_lock_diff.py` (`BASELINE` contains `"gli-phase0-research": "0.0.0"`), `research/phase2/tests/test_stack_phase3.py::test_pyproject_keeps_runtime_dependencies_empty`. Also `research/phase2/tests/test_decisions_phase3.py` reads every row under the Phase 3 heading to end of file and requires evidence paths under `research/phase2`, `research/phase1`, `research/phase0`, `tests/fixtures_returns`, `tests/golden` or `methodology`; K113+ rows citing `src/gli` or `tests/service` would fail it. Fix as K83 did: scope that lint to the next `## ` heading and add a Phase 4 lint.

### Pitfall 6: Test layout collisions
Pytest imports test modules by basename without packages; existing basenames include `test_manifest.py`, `test_modes.py`, `test_stages.py`, `test_naming.py`, `test_scrub_check.py`, `test_pboc_parse.py`, `test_recorder.py`, `test_golden_replay.py`, `test_import_boundary.py`, `test_methodology_hash.py`, `test_comparator.py`. `test_guards_phase3.find_duplicate_test_basenames` enforces uniqueness over its trees. Prefix new files (for example `test_svc_*.py`). Existing `conftest.py` files own the options `--families`, `--history-families`, `--returns-families`; do not register those again. Synthetic fixtures must not go into `tests/fixtures/` (the Phase 0 integrity and call-log lints would fail): use `tests/fixtures_service/` with its own README and integrity test, and pass it to `scrub_check.py` explicitly.

### Pitfall 7: Secret scan false positives and gaps
`token32` matches any 32-character lowercase alphanumeric run, which is the FRED key shape; `api_key=` and `Bearer ` in source are hits. Scan `src/gli` with `--tokens-only`; scan stored fetch records (metadata columns, not payload blobs, which may hold publisher tokens such as the Cloudflare token on the H.4.1 page) with all three patterns; prove the rest with the sentinel test.

### Pitfall 8: Fixture URL coupling
A fixture transport that keys on the recorded canonical URL forces connectors to issue exactly the recorded request shapes. The recorded FRED history shape is `https://fred.stlouisfed.org/graph/fredgraph.csv?id=WALCL`, not v1. Keep route selection in one function so tests can name the route, and generate the synthetic v1 fixtures from the recorded data.

### Pitfall 9: Backfill semantic traps
Non-US sources have `known_at` = first fetch (after any 2014 as-of), so a strict `known_at <= asof` hides them for history; ALFRED has no FX vintage before 2014-03-18; observations older than a series' first vintage need a stated `known_at` (use the first vintage date and say so in `vintage_basis`). Goldens reproduce only under the `latest` policy (current vintage), not under point-in-time US vintages.

### Pitfall 10: Float and canonical-form drift
Only inputs are hashed (never computed floats); store `REAL` (a double such as 0.006691868082201507 round-trips exactly [VERIFIED: ran]); use `repr(float(v))`; never write NaN (becomes NULL). Compare outputs with the manifest tolerance; ARM64 is untested (deferred).

### Pitfall 11: Methodology file location
The frozen file lives at repo-root `methodology/`, outside `src/gli`; `.gitattributes` marks it `-text` so the hash is stable. Resolve the path from configuration, store the exact bytes in the `methodology` table, and re-check the hash from the stored body at open. Phase 5 must copy the file into the image.

## Code Examples

### Redacting request wrapper (shape)
```python
# Source: derived from research/phase0/recorder.py constants and the httpx2 behaviour checked above
RETRY_STATUS = frozenset({429, 500, 502, 503, 504})
BACKOFF_S = (2.0, 4.0)
MAX_WAIT_S = 60.0

def get(self, url, *, params=None, host_key):          # params may hold the key; url never logged raw
    shown = canonical_url(url, params)                   # drops api_key, apikey, access_token, token
    for attempt in range(1, 4):
        self._wait_turn(url)                             # 2 s per host, injected monotonic/sleep
        try:
            r = self._client.get(url, params=params)
        except (httpx2.TimeoutException, httpx2.NetworkError, httpx2.RemoteProtocolError):
            if attempt == 3: raise FetchFailed("transport", shown) from None   # no exc text, no request URL
            self._sleep(BACKOFF_S[min(attempt, 2) - 1]); continue
        if r.status_code in RETRY_STATUS and attempt < 3:
            self._sleep(retry_after_seconds(r, BACKOFF_S[attempt - 1], MAX_WAIT_S)); continue
        return Response(status=r.status_code, body=r.content, headers=whitelist(r.headers), url=shown)
```

### Single-run lock
```python
import fcntl, os
fd = os.open(lock_path, os.O_CREAT | os.O_RDWR, 0o600)
try:
    fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
except BlockingIOError:
    raise Busy()            # exit code 4
```

### Golden-through-store test (outline)
```python
store = open_store(tmp_path / "gli.db")
ingest_history(store, FixtureTransport(roots=("tests/fixtures_history", "tests/fixtures")), clock=fixed_clock)
backfill(store, policy="latest", clock=fixed_clock)
expected = read_expected_monthly("tests/golden/gli-v1.0/real/expected_monthly.csv")
assert compare_stage_values(store.prints(origin="backfill"), expected, tolerances=manifest["tolerances"]) == []
assert verify(store).mismatches == []
```

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| Report: FRED serves vintages via the observations endpoint, all inputs via FRED | v1 key route for vintages; publisher routes for ON RRP, Eurosystem assets, BOJ and Japan M2 | K22, K37 | Nine FRED series; connectors for NY Fed, BIS |
| Report: Fed direct as fallback | FRED v2 bulk and Board XML packages | K68 item 4 | H.4.1 package not run; H.6 and H.10 packages matched page values |
| Phase 0 provisional plausibility bands | Bands from full history plus ratio guard | K56 | Recompute with provenance |
| Architecture note omits `asof_date` for official hashes | `asof_date` in canonical bytes for every kind | K62 | Hash includes the as-of date; same-day reruns are idempotent |

**Deprecated/outdated:** `sqlite3.version` (deprecated); the idea of one link row per observation (D-02); "about 12" digest rows (it is 16 or 22).

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | FRED v1 `series/observations` with `realtime_start`/`realtime_end` returns rows `{realtime_start, realtime_end, date, value}` with `"."` for missing and `9999-12-31` for current rows, `limit` up to 100000, `offset` paging | Findings 1 | The parser and synthetic fixture would mismatch; mitigated because the opt-in canary and first live backfill record a real fixture and the parser fails closed |
| A2 | `uv_build` outside `>=0.11,<0.12` works with uv 0.13.x | Standard Stack | Build backend range must be adjusted (only the verified range was run) |
| A3 | Code is valid on Python 3.12 (container is 3.13.18; no 3.12 interpreter tested) | Standard Stack | A 3.13-only feature could break `requires-python >=3.12`; CI on both is a Phase 5 item |
| A4 | Alpine 3.24 ships SQLite 3.53.x (STACK.md, unverified) | SQLite section | Phase 5 image decision, not this phase |
| A5 | WALCL, WDTGAL and M2NS revisions are rare enough that v1 realtime-range output stays under the 100,000-row limit per call | Findings 1 | Pagination by `offset` needed (the connector should loop on `count`/`offset` anyway) |
| A6 | The factor 100 ratio guard and window sizes N=26, 60, 12 are good defaults | Assertions | Derived from 24 years of history only; tune against live data via the canary |
| A7 | FRED `RRPONTSYD` (billions, rounded to $1M) is numerically close enough to the NY Fed Wednesday stock to serve as a fallback | Source map | Fallback activation would shift ON RRP slightly; record as provenance, do not splice silently |
| A8 | Real publisher release days stay within a few days of the rule dates, so the 75-day staleness cut-off and backstop dates remain sensible | Planner | Real lags are for Phase 6 to observe |
| A9 | pydantic stays at 2.14.4 or a compatible 2.x at lock time (STACK.md said 2.14.3) | Standard Stack | Lock-diff test pins whatever `uv lock` resolves |

## Open Questions

1. **Backfill vintage policy and its label.**
   - Known: goldens reproduce only under current vintage (`latest`); ALFRED has real US vintages from 2011-07-07 (WALCL, WDTGAL), 1996-12-12 (M2NS) and 2014-03-18 (FX); non-US sources have `known_at` = first fetch.
   - Unclear: which policy the stored backfill prints use once the key exists (`latest` for goldens, a `us_pit+others_snapshot` policy for the RD-4 wording, FX from first vintage for early 2014).
   - Recommendation: implement both as named policies recorded in `vintage_policy`/`vintage_basis`; store the `latest` set for the exit test; the planner and owner choose which set the key-time live backfill stores. Do not decide it silently.
2. **Backfill `asof` and re-runs.** `asof_date` is inside the canonical bytes. Recommend the rule Final date of month M (rule Preliminary date of M+1) for backfill so reruns are deterministic, and `revision = max + 1` when a re-backfill sees different inputs. Needs a planner decision and a DECISIONS row.
3. **Does a fallback activation set `degraded`?** RI-4 names carried or stale inputs only. Recommend recording `fallback_sources` in `result_json` and per-series rows, not flipping `degraded`. Planner/owner confirmation.
4. **Keyless FRED behaviour before the owner's key exists.** Recommend `fredgraph.csv` as the key-free current-value route with `vintage_kind='snapshot'`; it sits close to the K30 line ("official free endpoints"), so flag it in the plan for the owner rather than assuming.
5. **PBOC 2009 to 2014 and the recovered tables.** K68 item 2 keeps BIS x10 and says revisit when the connector is built; adopting recovered tables would be a new data freeze. Owner item; the connector reproduces the frozen chain.
6. **Minimum refetch interval.** Optional per-source interval (for example 6 hours) to respect K30 once a scheduler polls; not required for the exit test.
7. **Exit-code contract** (0/1/2/4) and whether `verify` defaults to the whole store: recommended as stated; confirm in the plan.

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| Python | everything | yes | 3.13.18 (`requires-python >=3.12`) | none needed |
| SQLite (system via `sqlite3`) | store | yes | 3.53.1 (floor 3.51.3 is Phase 5) | none needed |
| uv | lock, sync, console script | yes | 0.11.32 | none |
| pytest | tests | yes (research group) | 9.2.0 | none |
| `httpx2`, `pandas`, `numpy`, `tzdata` | runtime | yes (in lock) | 2.16.2, 3.1.1, 2.5.5, 2026.6 | none |
| `pydantic` | models | not yet locked | 2.14.4 resolvable | `uv lock` verified in scratch |
| PyPI | `uv lock`/`uv sync` | yes via proxy | n/a | none |
| FRED hosts (`fred.stlouisfed.org`, ALFRED) | live backfill, canary | not reachable from the fetch tool this session; no key anyway | n/a | offline fixtures; owner key later (D-07) |
| FRED API key | live v1 route | no | n/a | key-free routes; synthetic v1 fixtures |
| Docker | image (Phase 5) | not used here | n/a | n/a |

**Missing with no fallback:** none for the exit test. **Missing with fallback:** the key (offline proof), FRED docs (assumption A1).

## Validation Architecture

### Test Framework
| Property | Value |
|----------|-------|
| Framework | pytest 9.2.0 |
| Config file | `pyproject.toml` `[tool.pytest.ini_options]`: `testpaths` and `pythonpath` need `tests/service` and `src` added; the `slow` marker exists; add a `canary` marker |
| Quick run command | `uv run --offline --group research pytest tests/service -q -m "not slow and not canary"` (once the tree exists) |
| Full suite command | `uv run --group research pytest -q -m "not slow" && uv run --group research python -I research/phase0/scrub_check.py && uv run --group research python -I research/phase0/scrub_check.py --tokens-only src/gli` (baseline before this phase: 1626 passed, 18 deselected, 100.72 s) |

### Phase Requirements to Test Map
| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| SC1 / RS-1 | `src/gli.core` reproduces hand, synthetic and real tiers and the 8 case files; agrees with `liqindex` and the oracle | unit/integration | `pytest tests/service/test_svc_golden_core.py -x` | Wave 0 |
| SC1 | Fixtures through connectors into a scratch store, backfill, compare with `real/expected_monthly.csv` | integration | `pytest tests/service/test_svc_golden_store.py -x` | Wave 0 |
| SC1 | Replayed vintage reproduces a stored print; later revision does not break an old print | integration | `pytest tests/service/test_svc_replay.py -x` | Wave 0 |
| RS-1 | Corrupted score, observation, payload, trigger, methodology body each fail `gli verify` naming the print or table, non-zero exit | integration | `pytest tests/service/test_svc_verify_corruption.py -x` | Wave 0 |
| RS-1 | REPLACE, UPDATE, DELETE and duplicate insert blocked; DROP detected by `verify` | unit | `pytest tests/service/test_svc_store_append_only.py -x` | Wave 0 |
| RD-1 | Each connector parses its recorded fixtures to the golden inputs; each fallback route parses its fixture | unit | `pytest tests/service/test_svc_connectors_equiv.py -x` | Wave 0 |
| RD-2 | WTREGEN-style x1000, planted TGA/1000 and ON RRP x1000, out-of-band and unit-label mismatch rejected; retries on 429/5xx/timeout with injected sleep; one failing connector does not block the others | unit | `pytest tests/service/test_svc_connector_asserts.py tests/service/test_svc_http_retry.py -x` | Wave 0 |
| RD-3 | PBOC links from index page, parse by label, unreachable link rejected by allow-list, `gli override` re-enters parse with `origin='manual'` | unit/integration | `pytest tests/service/test_svc_pboc.py -x` | Wave 0 |
| RD-4 | ALFRED matrix and single-vintage parse to `(date, value, known_at)`; `pit` versus `snapshot`; every backfill print carries `origin` and `vintage_basis`; CLI text states the basis | unit | `pytest tests/service/test_svc_alfred_backfill.py -x` | Wave 0 |
| RI-3, RI-4 | Nowcast and flash carry, frozen yardstick, `fresh_weight_share`; degraded names carried, partial, stale; published through the store | unit/integration | `pytest tests/service/test_svc_modes_store.py -x` | Wave 0 |
| RS-2 | Second run adds no observation, raw payload, print or print_series rows; concurrent run refused (two fds and a child process); catch-up after a gap with a fake clock across both DST changes | integration | `pytest tests/service/test_svc_run_idempotent.py tests/service/test_svc_lock.py tests/service/test_svc_planner.py -x` | Wave 0 |
| RO-3 | Sentinel key never appears in logs, exceptions, `source_fetch` rows, the DB, fixtures or `src/gli`; key from env and from a file | integration | `pytest tests/service/test_svc_secrets.py -x` | Wave 0 |
| RQ-1 | Default run makes no network call (transport asserts no real socket); canary skipped unless `GLI_CANARY=1` | unit | `pytest tests/service/test_svc_offline_canary.py -x` | Wave 0 |
| Guard | `src/gli/core` import boundary; no forbidden dollar-index name in `src/gli`; SQLite version assertion | unit | `pytest tests/service/test_svc_guards.py -x` | Wave 0 |

### Sampling Rate
- **Per task commit:** quick run command above.
- **Per wave merge:** full suite command.
- **Phase gate:** full suite green plus the corruption and replay tests shown failing before they are shown passing, before the exit test is marked passed.

### Wave 0 Gaps
- [ ] `tests/service/conftest.py` (repo root fixture, fake clock, `FixtureTransport` over sidecar URLs, sentinel key fixture) and unique `test_svc_*.py` names
- [ ] `pyproject.toml` (name `gli`, runtime dependencies, build backend, console script, `testpaths`, `pythonpath`, `canary` marker) and `uv lock`
- [ ] `src/gli/` skeleton so the first test imports
- [ ] `tests/fixtures_service/` with README and integrity test (synthetic v1 JSON, 429/5xx/timeout shapes, WTREGEN-style unit switch, planted band violations)
- [ ] Amendments to the six frozen guards and the Phase 3 DECISIONS lint scope (Pitfall 5), each with a K113+ row
- [ ] `scrub_check.py` invocations for `src/gli` (`--tokens-only`) and `tests/fixtures_service`; project `build_command` extended to `src`

## Security Domain

`security_enforcement` is on, ASVS level 1 (`.planning/config.json`).

### Applicable ASVS Categories
| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V2 Authentication | no (no HTTP surface here); yes for outbound API key handling | `Secret` wrapper, env or mounted file only |
| V3 Session Management | no | n/a (Phase 5) |
| V4 Access Control | partial | host allow-list per connector; `override` reads only a named regular file; DB and lock files mode 0600 |
| V5 Input Validation | yes | fail-closed parsers, size caps on bodies and zip members, band and unit asserts, PBOC `allowed_pbc_url` for every discovered link, parameterised SQL only |
| V6 Cryptography | yes | `hashlib.sha256` only; no custom crypto |
| V7 Error handling and logging | yes | redaction filter, no exception text with URLs, loggers at WARNING |
| V8 Data protection | yes | key never stored; stored URL is the canonical redacted form |
| V10 Malicious code and supply chain | yes | package legitimacy audit above, lock-diff test |
| V12 Files and resources | yes | zip handling with member and size limits for the ALFRED and Fed packages; no extraction to disk |

### Known Threat Patterns for this stack
| Pattern | STRIDE | Standard Mitigation |
|---------|--------|---------------------|
| API key in URL leaking via logs, exceptions, stored fetch records | Information disclosure | central wrapper, redaction, sentinel test, scrub scan |
| Fetched text treated as instructions (page text, PBOC notes, error bodies) | Tampering | parse as data only; notes stored, never executed; no eval, no template use |
| SSRF or redirect to an unlisted host from discovered links | Spoofing, tampering | `follow_redirects=False`, per-connector host allow-list, `allowed_pbc_url` |
| Decompression or zip bomb in `downloaddata` or Fed packages | Denial of service | read members into memory with a size cap, cap response bytes (recorder default 5,000,000) |
| Silent history rewrite (REPLACE, DROP, direct UPDATE) | Tampering | guard triggers, `verify` schema and recompute checks, single writer |
| Unit or scale error accepted as data | Tampering | three-part assert, quarantine |
| Path traversal or oversized file through `gli override` | Tampering | resolve to a regular file, size cap, table label required |
| SQL injection | Tampering | parameterised queries only; table and column names never from input |

## Sources

### Primary (HIGH confidence, read or run this session)
- `/home/user/glisy/BUILD_BRIEF.md`, `docs/GLI-design-report.md`, `.planning/REQUIREMENTS.md`, `.planning/ROADMAP.md` (Phase 4), `.planning/STATE.md`, `04-CONTEXT.md`
- `docs/DECISIONS.md` rows K1 to K112 (K22, K23, K24, K26, K37, K38, K40, K41, K56, K62, K68, K69, K74, K100, K112 read in full)
- `docs/SOURCES.md` (FRED route, vintage tables, release calendar, findings by source, not-run list)
- `methodology/gli-v1.0.toml` (lines 28 to 672), `tests/golden/gli-v1.0/manifest.json`, golden case files
- `research/phase1/liqindex/{pipeline,modes,compare}.py`, `liqio/{loaders,rrp,methodology_file}.py`, `research/phase0/{recorder,clients,scrub_check,parse_pboc}.py`, `research/phase1/pboc_history.py`
- `tests/fixtures/{alfred,fred,ecb,boj,pboc,nyfed,bis,treasury}`, `tests/fixtures_history/*`, `tests/fixtures/boj/manual_en.pdf` (via pdftotext)
- Runs in this container: baseline pytest; `httpx2` API, logging and exception checks; SQLite 3.53.1 trigger, REPLACE, DROP, read-only, WAL and flock checks; snapshot-query benchmark; parser-to-golden equivalence; band and ratio analysis; publication-rule versus snapshot print comparison; `scrub_check` on planted code; `uv lock` and `uv sync` in a scratch project; `package-legitimacy check`

### Secondary (MEDIUM confidence)
- `.planning/research/ARCHITECTURE.md`, `PITFALLS.md`, `SUMMARY.md`, `STACK.md` (earlier research; where Phase 1 evidence conflicts, evidence wins, noted above)
- PyPI JSON API for first-upload dates and latest versions of pydantic, tzdata, httpx2, annotated-types, pydantic-core, typing-inspection, uv-build

### Tertiary (LOW confidence, flagged)
- FRED v1 realtime-range response shape (A1): documentation memory only; `fred.stlouisfed.org` could not be fetched this session

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH, versions read from the lock and a verified `uv lock` probe
- Architecture and planner: HIGH, rules come from frozen code and recorded calendars; real release days remain Phase 6
- Store: HIGH, trigger, REPLACE, DROP and WAL behaviour run here on 3.53.1; image SQLite is Phase 5
- Connectors: HIGH for parsing and fixtures, MEDIUM for fallbacks, LOW for the FRED v1 shape
- Pitfalls: HIGH for the guard list and key leakage (both run), MEDIUM for ratio-guard tuning

**Research date:** 2026-11-24
**Valid until:** 2026-12-24 for repo-derived facts (they change only with commits); the FRED v1 shape stays unverified until the first keyed run.
