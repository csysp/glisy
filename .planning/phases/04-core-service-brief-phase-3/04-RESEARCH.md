# Phase 4: Core service (brief phase 3) - Research

**Researched:** 2026-11-19
**Domain:** Python service core: HTTP connectors, append-only SQLite vintage store, a once-ported pandas/numpy formula, idempotent runner, replay verification, offline test design
**Confidence:** MEDIUM-HIGH. Everything about the formula port, the store, the guards, the packaging and the recorded sources was read or run this session. The FRED API v1 realtime-range response shape (the documented deployed route for ALFRED) was NOT observed anywhere (no key, FRED hosts unreachable from this session's fetch tool); it is tagged `[ASSUMED]`/`[CITED]` and gated behind a live spike.

Evidence conventions: `[VERIFIED: path:lines]` = file opened this session, values quoted verbatim; `[VERIFIED: ran in scratch clone]` = command run this session in a throwaway clone under the session scratchpad (the repo was not edited); `[CITED: ...]` = documentation read by an earlier phase, not re-read here; `[ASSUMED]` = training knowledge, needs owner or spike confirmation.

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions

**Package, dependencies, tooling**
- **D-01:** New package `src/gli/` (src layout) with `core/` (pure, no I/O: formula, modes, golden-tested), `connectors/`, `store`, `planner`, `runner`, `verify`, `config`, `cli`. The formula is ported once from `research/phase1/liqindex` (behaviour pinned by `tests/golden/gli-v1.0/` and the oracle in `tests/oracle/`); research code stays frozen and is not imported by the service. Reversibility: costly, module layout is referenced by every later phase.
- **D-02:** HTTP client is `httpx2` 2.16.2 (owner answer, K94). Connectors take an injected client; tests use `httpx2.MockTransport` over the recorded fixtures. Phase 4 records any API difference from httpx on the four sources.
- **D-03:** Runtime dependencies: `httpx2`, `pandas`, `numpy`, `pydantic`, `tzdata`, stdlib `sqlite3`/`argparse`/`html.parser`/`fcntl`. `pydantic` and `tzdata` are clarifications of the brief's list (data models shared later by REST/MCP; release-date zones), recorded in DECISIONS as a deviation. `fastapi`, `uvicorn` and `mcp` arrive in Phase 5. `scipy`, `statsmodels`, notebooks stay in the research group.
- **D-04:** `requires-python >= 3.12`; exact pins and `uv.lock` committed; the project becomes an installable package (`[project.scripts] gli`), keeping the research dependency group. A ruff and mypy configuration is added for `src/` and `tests/` (the research tree is excluded; it was never held to ruff, 300 findings).
- **D-05:** Time and units: all stored timestamps UTC ISO-8601; month keys `YYYY-MM`; release-date arithmetic with `zoneinfo`.

**Store and prints**
- **D-06:** SQLite in WAL mode, schema from the design report, append-only enforced by triggers that reject UPDATE and DELETE on observation, fetch, print and component tables. Startup refuses a system SQLite below 3.51.3 unless an explicit, logged override is set (the image pin is Phase 5). Raw fetched bodies are stored as bytes with their SHA-256 (D9); FRED keys are never in stored records.
- **D-07:** History prints (2014 onward) are stored as `kind='final'`, `origin='backfill'` with an explicit `vintage_basis`, never presented as live official prints; no fifth status (research S12). Every back-test output states "US history from ALFRED vintages; other sources start vintages at first fetch" (RD-4).
- **D-08:** A print stores an observation high-water mark, a `known_at` cutoff and policy, plus a per-series digest table, rather than one link row per observation (S13, reading of D9). `gli verify` replays exactly that set.
- **D-09:** Regime change (D6, two consecutive official prints) is derived on read, never stored in a print (S: keeps a print a pure function of methodology plus inputs).
- **D-10:** Flash definition (S8): the Flash uses whatever inputs are complete on its date, carries the last growth rate for the remainder, and reports `fresh_weight_share` and `degraded` with the names of carried or stale inputs; confirmed against the lags recorded in `docs/SOURCES.md`.
- **D-11:** Nowcast rules per the report and methodology file mode tables: stale inputs carry their last growth rate, the yardstick is frozen at the last official month, the share of weight on fresh data is reported (RI-3); degraded names the input (RI-4).

**Connectors**
- **D-12:** One connector per source behind a common interface (fetch, parse, assert units and plausibility band, named fallback). Own backoff helper (exponential with jitter, retry on 429/5xx/timeouts, honour `Retry-After`), no tenacity. A failing connector never blocks the others; the run records per-source status.
- **D-13:** FRED: v1 API with the key in the URL for the deployed service (K15), ALFRED for vintage backfill, key-free `fredgraph.csv` only as the documented fallback for current values; key from `GLI_FRED_API_KEY` or a mounted file path, never logged. FRED terms stay as accepted (K14, K16, K29).
- **D-14:** PBOC: links found from the index page, rows matched by English label part, bytes decoded with `gb18030`, BIS backfill where the Balance Sheet table is missing (K-rows in Phase 2 record); a manual-override command lets the owner supply a file when the page changes. Series codes, units and bands come from `research/phase0/series_catalog.json` and `docs/SOURCES.md`, never retyped from memory.
- **D-15:** China and Japan M2 readings follow the frozen methodology (including the Japan M2 treatment of K40); the owner items K33 and K56 stay open and do not block this phase.

**Run, lock, verify**
- **D-16:** `gli run` is idempotent (second run with unchanged inputs adds nothing), holds a `fcntl.flock` lock file on the data volume (`LOCK_EX|LOCK_NB`), and on boot catches up on missed runs via a planner completeness predicate. Verbs delivered here: `run`, `verify`, `status`, `methodology`, plus the PBOC override; `latest/history/components/explain/recompute` come in Phase 5 with the interfaces unless the planner finds them free by-products of the library.
- **D-17:** `gli verify` recomputes every stored print from its replay set and exits non-zero naming the print on any mismatch, including a deliberately corrupted test row. Numeric tolerance as stated in the methodology and golden manifest.

**Tests**
- **D-18:** Tests run offline from recorded HTTP fixtures (`tests/fixtures/`, `tests/fixtures_history/`); a separate opt-in canary (pytest marker `canary`, off by default) hits live sources. A secret scan covers repo, logs, stored fetch records and fixtures (RO-3). The research tests keep running in the same suite.

### Claude's Discretion
Module and function names below the layout in D-01, table column names beyond the report's schema, log format, the exact name of the PBOC override command, plan count and wave split, and the order of connector plans.

### Deferred Ideas (OUT OF SCOPE)
- REST, MCP, CLI read verbs, chart page, SVG, webhook, scheduler, image, multi-arch check (Phase 5).
- Owner items still open: K27, K30, K33, K56, K35, K16, the v1.1 band candidate.
- Break or seasonal adjustment, revision statistics, release calendar (v2).
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| RD-1 | Connectors for FRED, ECB, BOJ, PBOC (plain HTTP), each with its named fallback | Section 5: per-source request shapes, parse rules and fallback table; finding that the frozen methodology also needs a NY Fed ON RRP connector (K37) and a BIS reader |
| RD-2 | Units and plausibility band asserted, backoff, failure isolation | Section 5: band table computed from full recorded history (catalog bands are too narrow), the x1000 test matrix, retry policy, httpx2 leak points |
| RD-3 | PBOC links from the index page, rows by label, manual override | Section 5 (PBOC chain, parser to re-implement, override as `origin='manual'` through the same parse path) |
| RD-4 | US history from ALFRED vintages; others from first fetch; back-tests say so | Section 1 (ALFRED request shapes, volume, `known_at` mapping, `vintage_basis` text) |
| RI-3 | Nowcast rules: carry, frozen yardstick, fresh-weight share | Section 4: already implemented and golden-pinned in `modes.compute_print`; port unchanged |
| RI-4 | Degraded flag names the carried or stale input | Section 4 (`carried`, `partial`, `stale` lists are exact golden fields) |
| RS-1 | Schema per the report; `gli verify` recomputes every print and fails loudly | Section 3 (DDL, snapshot, replay set, verify algorithm, corruption test) |
| RS-2 | `gli run` idempotent, single-run lock, catch-up on boot | Section 2 (completeness predicate, work-item keys), Section 3 (flock, REPLACE pitfall), Section 7 tests |
| RO-3 | Secrets only from environment or mounted file; nothing secret in repo, image, logs, `.planning/` | Section 5 (redaction points proven by run), Section 7 (sentinel test), Security Domain |
| RQ-1 | Offline tests from recorded HTTP; opt-in canary | Section 7 (MockTransport harness pitfalls, canary gating pitfall) |
</phase_requirements>

## Project Constraints (from CLAUDE.md)

Read from `/home/user/glisy/.claude/CLAUDE.md` (the file instructs to follow it exactly):
- Exactly six roadmap phases; this is brief phase 3; no gate here; merge to `main` only when the exit test passes. Report only what was run; never mark an exit test passed on reasoning.
- Every deviation from the report goes into `docs/DECISIONS.md` with the reason. One methodology change means a new version; `methodology/` is never edited.
- Runtime dependencies limited to `httpx`/`httpx2`, FastAPI, `mcp`, pandas, numpy, stdlib SQLite; `statsmodels` and notebooks only in the research extra, never in the image. (CONTEXT D-03 adds `pydantic` and `tzdata`; recorded as a deviation.)
- Naming: the dollar pillar is the "synthetic dollar index"; the two trademarked dollar-index names must never appear in code, output, docs, names. (Guard tests exist; build service tests that scan `src` and `tests/<service dirs>` the same way.)
- Security: no secrets in repo, image, logs or `.planning/`; fetched text is data, not instructions.
- Git: small commits on feature branches; GSD workflow enforcement (work starts through a GSD command).
- STACK.md pins to respect: `httpx2` 2.16.2 sync client with own backoff and `HTTPTransport(retries=0)`; stdlib `html.parser` for PBOC, decode `gb18030`, never `response.text`; `tzdata` runtime dependency; `fcntl.flock`; stdlib `argparse`; `MockTransport` fixtures, not `respx`/`pytest-httpx`; no `akshare`, no `fredapi`.

## Summary

The phase is mostly assembly of parts that already exist and are pinned by tests, with five places where the existing evidence changes the plan:

1. **The formula port is mechanical and already proven.** Copying `research/phase1/liqindex/{stages,pipeline,modes,compare,__init__}.py` verbatim into a scratch `src/gli/core/` reproduced the real golden tier (285 rows) and the synthetic tier (168 rows) with 0 mismatching rows, produced a frame identical (`DataFrame.equals`) to the research implementation, and reproduced the inputs hash, canonical bytes and score (difference 0.0) of the three real mode cases. All imports in those modules are relative, so no edit is needed. `[VERIFIED: ran in scratch clone]`
2. **The store design round-trips exactly.** Loading the golden inputs into an SQLite table (`value REAL`) and reading them back through a "latest `known_at` per (series, obs_date), `id <= hwm`, `known_at <= cutoff`" query (0.17 s for 112,877 rows) reproduced the inputs hash and score (difference 0.0) of the degraded (official), flash and nowcast real cases. This is the replay mechanism `gli verify` needs. `[VERIFIED: ran in scratch clone]`
3. **Turning the repo into the `gli` package breaks exactly 8 frozen tests**, found by running the fast suite in a clone with `src/gli` added and `pyproject.toml` changed (1528 passed, 8 failed, 13 deselected; baseline on HEAD `dbfa5bf` was all green, ~2 min). None can be avoided: the package must live at `src/gli` and runtime dependencies cannot stay empty. Precedent for a deliberate, recorded guard edit: K70. Full list in Section 6.
4. **The frozen methodology needs more than four connectors.** ON RRP is a Wednesday stock built from NY Fed overnight operations (K37, K40 item 1), not FRED `RRPONTSYD`; China assets need BIS `WS_CBTA` x10 for 73 months (K41); flash and nowcast need ECB reference rates. A NY Fed connector and a BIS reader are therefore in scope although brief R-D1 names four. Record as a DECISIONS row (brief names FRED/ECB/BOJ/PBOC; frozen methodology names NY Fed and BIS; the report itself lists both as fallbacks).
5. **Idempotency cannot rely on the inputs hash for official prints.** The ported canonical bytes include `asof_date` for every kind (K62), so the same data on a later day gives a different hash. Idempotency must come from the planner's print key (`kind`, `ref_period`, revision; for nowcasts the ISO week), with the inputs hash as a secondary check inside the same key. Changing the canonicalisation is not possible: `inputs_hash` is an exact golden field.

Other load-bearing findings: the catalog plausibility bands reject 170 of 286 China M2 months and 83 of 287 China asset months of the frozen history, and level bands alone do not reject a divide-by-1000 error on TGA or any x1000 error on ON RRP whole dollars (a step check and a cross-check are required); `INSERT OR REPLACE` silently bypasses a DELETE trigger unless `PRAGMA recursive_triggers=ON` (run); httpx2 puts the full URL, query string and therefore the FRED key into `raise_for_status()` messages, `ConnectError.request` repr and its INFO log line (run); an `addopts = -m "not canary"` setting is overridden by the project's existing `-m "not slow"` command, so the canary gate must be a collection hook (run).

**Primary recommendation:** Build `src/gli/core` as a verbatim copy of the research modules plus a methodology loader port, prove it with the golden tiers, the oracle and a differential test against `liqindex`; build the store on the validated snapshot-query design with REPLACE-proof triggers; deliver connectors in the order FRED/ECB (current values, recorded shapes), NY Fed, BOJ, PBOC/BIS, then the vintage backfill on the verified `alfredgraph.csv` route with the documented v1 route behind a live spike that needs an owner-supplied key.

## Architectural Responsibility Map

This phase has no browser or HTTP tier; the tiers are the layers of a library plus CLI.

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| Formula, modes, inputs hash, tolerant comparator | `gli.core` (pure) | none | D-01; import-boundary test; golden-pinned |
| Methodology file load, hash check, validation | `gli.core.methodology` (reads one file) | `store` (stores bytes + hash) | R-I1; the loader is the only core module that touches a file |
| Release-date arithmetic (first Monday, ET 08:25, backstops) | `gli.core.calendar` (pure, takes `now`) | `planner` | `zoneinfo` + `tzdata`; no clock reads in core |
| Fetch, parse, unit/band assertion, fallback | `gli.connectors` | `store` writer via runner only | Parse is a pure function of bytes so stored payloads can be re-parsed |
| Append-only persistence, snapshot-at-(hwm, cutoff) | `gli.store` | none | Triggers, schema fingerprint, version floor |
| What should exist but does not (catch-up) | `gli.planner` (pure over store reader + `now`) | `gli.core.calendar` | Level-triggered; never performs I/O |
| One idempotent run, lock, failure isolation | `gli.runner` | connectors, planner, core, store | Single writer |
| Recompute every print and compare | `gli.verify` | core, store reader | Same comparator as goldens |
| Secrets and redaction | `gli.config` + one HTTP wrapper | logging filter | Redaction in one place (key leaves memory only inside the request) |
| Operator verbs (`run`, `verify`, `status`, `methodology`, PBOC override, `backfill`) | `gli.cli` (argparse) | runner, verify | Adapters call operations; no logic in CLI |

## Standard Stack

### Core (runtime)
| Library | Version | Purpose | Why standard |
|---------|---------|---------|--------------|
| `httpx2` | 2.16.2 | Plain HTTP for all connectors | Owner decision K94; already locked; `MockTransport` verified this session |
| `pandas` | 3.1.1 | Monthly aggregation and the ported formula | Locked in `uv.lock`; the research code was written against it |
| `numpy` | 2.5.5 | Vector maths | Locked |
| `pydantic` | 2.14.3 | Shared models (Print, Envelope later) | CONTEXT D-03; `uv lock` resolved it this session |
| `tzdata` | 2026.6 | IANA zones for `zoneinfo` | Already in the lock (pandas dependency); CONTEXT D-03 makes it explicit |
| stdlib | 3.12+ | `sqlite3`, `argparse`, `html.parser`, `fcntl`, `zoneinfo`, `hashlib`, `tomllib`, `decimal` | Brief and stack decisions |

### Supporting (dev group, never in the image)
| Library | Version | Purpose | When to use |
|---------|---------|---------|-------------|
| `ruff` | 0.17.5 | Lint and format of `src` and `tests/service` | CONTEXT D-04 |
| `mypy` | 2.4.1 | Type check of new modules | `pandas` ships no stubs here: see Section 6 |
| `pytest` | 9.2.0 | Test runner | Already pinned in the research group |

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| `uv_build` backend | `hatchling` | `uv_build>=0.11,<0.12` resolved and editable-installed `gli` into the venv in the scratch clone; no reason to add a second build tool |
| Pattern scan for secrets inside `src` | Sentinel-value scan | `src` will contain the text `api_key` (and a Bearer header for the v2 fallback), so the pattern scanner would hit its own code; a random sentinel key through the whole pipeline is stronger |
| `pandas-stubs` | `ignore_missing_imports` override for pandas | Avoids one more dev package; ported core stays untyped (135 mypy `--strict` errors on the verbatim port) |

**Installation (proposed `pyproject.toml` change, tested by `uv lock` in a clone):**
```toml
[build-system]
requires = ["uv_build>=0.11,<0.12"]
build-backend = "uv_build"

[project]
name = "gli"
version = "1.0.0"
requires-python = ">=3.12"
dependencies = ["httpx2==2.16.2", "numpy==2.5.5", "pandas==3.1.1", "pydantic==2.14.3", "tzdata==2026.6"]

[project.scripts]
gli = "gli.cli:main"

[dependency-groups]
dev = ["mypy==2.4.1", "ruff==0.17.5"]
research = [ ...unchanged, exactly the eleven pins... ]
```
`uv lock` result in the clone: 81 packages (HEAD has 71): removed `gli-phase0-research`; added `gli` 1.0.0 (editable), `annotated-types` 0.8.0, `pydantic` 2.14.3, `pydantic-core` 2.50.4, `typing-inspection` 0.4.5 (runtime) and `ast-serialize` 0.13.1, `librt` 0.17.0, `mypy` 2.4.1, `mypy-extensions` 1.2.0, `pathspec` 1.1.1, `ruff` 0.17.5 (dev). `[VERIFIED: ran in scratch clone]`

**Version verification:** versions above are the ones `uv lock` resolved and pinned in the clone; `ruff --version` printed `ruff 0.17.5` and `mypy --version` printed `mypy 2.4.1 (compiled: yes)`. The legitimacy seam reports a newer `pydantic`/`pydantic-core`/`ruff` published 2026-11-19 (today); keep the pins, do not float.

## Package Legitimacy Audit

Run: `gsd-tools query package-legitimacy check --ecosystem pypi pydantic tzdata pydantic-core annotated-types typing-inspection ruff mypy httpx2 numpy pandas` `[VERIFIED: ran]`.

| Package | Registry | Latest published (seam) | Source repo | Verdict | Disposition |
|---------|----------|-------------------------|-------------|---------|-------------|
| pydantic | PyPI | 2026-11-19 | github.com/pydantic/pydantic | SUS (`too-new`, `unknown-downloads`) | Keep; see note |
| pydantic-core | PyPI | 2026-11-19 | github.com/pydantic/pydantic | SUS (same) | Keep; see note |
| typing-inspection | PyPI | 2026-11-04 | github.com/pydantic/typing-inspection | SUS (same) | Keep; see note |
| annotated-types | PyPI | 2026-07-23 | github.com/annotated-types/annotated-types | SUS (`unknown-downloads`) | Keep; see note |
| tzdata | PyPI | 2026-10-28 | github.com/python/tzdata | SUS (same two) | Keep; already in lock |
| ruff / mypy | PyPI | 2026-11-19 / 2026-10-28 | astral / python | SUS (same two) | Keep (dev group) |
| httpx2, numpy, pandas | PyPI | 2026-11-16 / 11-15 / 11-04 | (numpy, pandas: `no-repository`) | SUS (same, plus `no-repository`) | Already locked and in use |

**Packages removed for SLOP:** none. **Flagged SUS:** every package including numpy and pandas, because the seam's two triggers are "latest release is recent" and "download count unavailable"; neither is a name-squatting signal. Package names come from CONTEXT D-03 and STACK.md, not from web search, and all resolve in `uv lock`. Planner choice: the project precedent for new packages is an automated lock-diff test instead of a human checkpoint (K40 item 8, K48, `research/phase1/tests/test_lock_diff.py`); the protocol default is a `checkpoint:human-verify` before install. This is listed as an open question.

## Architecture Patterns

### System Architecture Diagram

```
 gli run (CLI)                      gli backfill / gli override pboc <file>
     |                                          |
     v                                          v
 flock(<data>/gli.lock, LOCK_EX|LOCK_NB) --busy--> exit 4 "busy"
     | acquired
     v
 store.open()  -> assert sqlite >= 3.51.3 (else refuse unless override env, logged)
               -> WAL, foreign_keys, busy_timeout, recursive_triggers=ON
               -> assert guard triggers present (schema fingerprint)
               -> register methodology bytes + sha256 (verify against methodology/*.sha256)
     |
     v
 for each source (sequential, try/except each -> run_connector row):
   fetch (httpx2 client wrapper: redaction, backoff, size cap)
     -> raw_payload (sha256, deduped) + fetch row (url WITHOUT key)
     -> parse(bytes) pure -> [Obs]
     -> assert unit + level band + step band vs previous stored obs
     -> insert only changed observations (known_at = fetch time)
     |   failure: status=failed recorded, other sources continue; fallback chain recorded
     v
 planner.due(now, store) -> [WorkItem(kind, ref_period, asof, key)]   (pure, level-triggered)
     |  Preliminary(M): complete(M) or backstop first Monday of M+2
     |  Final(M): Preliminary(M+1) stored or backstop
     |  Flash(M): first Monday of M+1 reached, M not complete, no Preliminary(M)
     |  Nowcast: Monday 08:25 ET reached, no nowcast this ISO week
     v
 for each item, chronologically:
   snapshot(hwm, cutoff, policy) -> obs frame (object dtype ids)
   core.modes.compute_print(...)  -> print dict (NotComputable -> recorded skip)
   key exists? -> skip.  else one transaction: print + print_series digests + components
     v
 run row finished; exit 0 / 1 (a source failed) / 4 (busy)

 gli verify: for every print -> rebuild snapshot (id <= hwm, known_at <= cutoff, policy)
             -> recompute inputs_hash (exact) and print (compare.py tolerances)
             -> recompute per-series digests -> exit 1 naming print id/kind/ref/field
```

### Recommended Project Structure
```
src/gli/
  __init__.py  cli.py  config.py  secrets.py  logging.py
  core/        stages.py pipeline.py modes.py compare.py   # verbatim copies (+ typed NotComputable)
               methodology.py                              # port of liqio.methodology_file (hash check, validate)
               calendar.py                                 # first Monday, ET 08:25, backstops (pure, takes now)
  connectors/  base.py (client wrapper, backoff, redaction, size cap)  catalog.py (+ packaged catalog json)
               fred.py alfred.py ecb.py boj.py nyfed.py pboc.py bis.py (treasury/dbnomics fallbacks as small readers)
  store/       schema.sql  db.py (open, version floor, triggers fingerprint)  writer.py  snapshot.py
  planner.py  runner.py  verify.py  backfill.py
tests/service/        # NOT named gli (K36 guard scans tests/ for dirs named gli); files prefixed test_svc_
tests/fixtures_service/   # NEW root for synthetic or derived fixtures; never add files to tests/fixtures or tests/fixtures_history
```

### Pattern 1: Level-triggered planning
**What:** `due(now, store)` returns "what should exist" minus "what exists", keyed by a print key. Running twice is a no-op; a box that was off simply finds more due items. (`.planning/research/ARCHITECTURE.md` Pattern 2.)
**Rules fixed by the evidence (Section 2):** the key is `(kind, ref_period, revision)`, plus the ISO week for nowcasts; not the inputs hash.

### Pattern 2: Snapshot = (high-water mark, known_at cutoff, policy)
**What:** a print's inputs are `observation` rows with `id <= hwm` and `known_at <= cutoff`, latest `known_at` per `(series_id, obs_date)` (tie: greatest `id`), plus a per-series digest table. Validated end to end this session (Finding 2).

### Anti-Patterns to Avoid
- **Hashing or comparing by the inputs hash across days for official prints:** the hash includes `asof_date` (K62).
- **`INSERT OR REPLACE` anywhere in the store code:** bypasses DELETE triggers (Section 3).
- **`response.raise_for_status()`, `str(exc)` or `repr(request)` in connector error handling:** all embed the full URL with the key (Section 5).
- **Putting new fixture files in `tests/fixtures` or `tests/fixtures_history`:** frozen Phase 0/1 tests enumerate every sidecar there against the frozen call log (K39). Use `tests/fixtures_service`.
- **A second formula path:** `verify`, `recompute` and `explain` call `core` only.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| The formula and mode rules | A fresh implementation | Verbatim port of `research/phase1/liqindex` | Golden-pinned; port proven identical; a rewrite re-opens K38/K40/K62 |
| Tolerant comparison | New epsilon logic | `compare.py` (`REL_TOL = 1e-9`, `ABS_TOL = 1e-12`, `BOUNDARY_TOL = 1e-9`) | Same comparator as goldens and verify (S16) |
| Methodology validation | New schema checks | Port of `liqio/methodology_file.py` (406 lines: `sha256_of`, `load_methodology`, `validate`) | Refuses a changed file; toy and v1.0 pass through the same code |
| PBOC table and link parsing | New HTML handling | Re-implement `research/phase0/parse_pboc.py` (`parse_table`, `total_assets`, `money_supply_m2`, `extract_links`, `allowed_pbc_url`) and the `pboc_history.py` extensions | Fail-closed, label-based, encoding rules already settled |
| Source body parsers | New parsers | Port `liqio/loaders.py` (`parse_fredgraph`, `parse_ecb_csv`, `ecb_week_to_friday`, `parse_boj_csv`, `parse_nyfed_operations`) and `liqio/rrp.py` (Wednesday stock) | Fail closed on shape change; values stay as published text |
| Single-run lock | A lock file that merely exists | `fcntl.flock(LOCK_EX\|LOCK_NB)` | Released by the kernel on crash; verified across file descriptors in one process and across processes |
| Retry policy numbers | Ad hoc sleeps | The recorder's precedent: statuses 429, 500, 502, 503, 504; waits 2 s then 4 s; cap 60 s (`research/phase0/recorder.py:56-58`) | Already exercised against the real hosts |
| Secret detection in fixtures | New regexes | `research/phase0/scrub_check.py` patterns `token32`, `api_key_eq`, `bearer` (callable with explicit paths) | Existing allowlist machinery; add the sentinel test on top |

**Key insight:** every hard part of this phase already exists once, in research code or in a recorded fixture. The risk is divergence (a second copy that drifts) and leakage (the key in a URL), not missing capability.

## Section 1: ALFRED vintage backfill (focus item 1)

**What is recorded (this is all there is):**
- Route used in the container and recorded: `https://alfred.stlouisfed.org/graph/alfredgraph.csv?id=WALCL&cosd=2019-12-01&coed=2020-01-31&vintage_date=2020-01-09`, one series and one vintage per request, key-free. Header `observation_date,WALCL_20200109`; ISO dates; the last row is the last observation published by that vintage (`2020-01-08,4149544`); the body has no paging (the `cosd`/`coed` window bounds it). `[VERIFIED: tests/fixtures/alfred/vintage_walcl_20200109.csv and .meta.json]`
- Traps (recorded): a vintage before the first one answers HTTP 404 with an empty body (`vintage_before_first_walcl`, status 404, 0 bytes); `id=WALCL,WDTGAL` honours the vintage for the first series only and ignores `cosd`/`coed` (`vintage_multi_id_trap.csv`: header `observation_date,WALCL_20200109,WDTGAL_20261117`, WDTGAL is the current vintage); a comma list of vintages applies only the first. `[VERIFIED: docs/SOURCES.md:164]`
- Bulk form: POST to `https://alfred.stlouisfed.org/series/downloaddata?seid=WALCL` returned a zip (940 bytes) with `README.txt` and a CSV `observation_date,WALCL_20200109,WALCL_20200116,WALCL_20200123`; unreleased observations are empty fields; one attempt only. `[VERIFIED: docs/SOURCES.md:172]`
- Vintage lists (earliest, latest, count) for 14 series come from the `downloaddata` page select `form_selected_vintage_dates`; recorded as `tests/fixtures/alfred/downloaddata_<series>.html`. Counts relevant here: `WALCL` 801 from 2011-07-07, `WDTGAL` 801, `M2NS` 1164 from 1996-12-12, six `DEX*` series 660 to 662 from 2014-03-18. `[VERIFIED: docs/SOURCES.md:178-193]`
- Vintage date for a revisable weekly series is a real release date (Thursday for H.4.1); whether `alfredgraph.csv` accepts a `vintage_date` that is not a release date (for example the 27th) is NOT recorded. Plan on choosing the greatest listed vintage `<=` the as-of date from the recorded vintage list.

**What is NOT recorded: FRED API v1 realtime ranges.** The only recorded v1 call is the no-key 400: body `{"error_code":400,"error_message":"Bad Request.  Variable api_key is not set. ..."}`. `[VERIFIED: tests/fixtures/fred/v1_observations_no_key.json]`. `SOURCES.md` states the vintage behaviour of v1 is documented, not run. `[VERIFIED: docs/SOURCES.md:168]`. This session could not fetch `fred.stlouisfed.org` (host does not resolve for the fetch tool; no `GLI_`/FRED variable exists in the environment). The earlier research note records, citing the FRED docs, that `series/observations` takes `realtime_start`, `realtime_end`, `vintage_dates` (up to 2,000 dates, 1,000 for CSV), `output_type=2` (observations by vintage date), a wide window `realtime_start=1776-07-04&realtime_end=9999-12-31&output_type=1` returns validity intervals per observation, 100,000 rows per call, `fred/series/vintagedates` lists vintages, and one client author reports an unverified quirk where `realtime_start` set to today can fail. `[CITED: research/notes/datapoint-routes-research.md:46,99-103; not re-read from FRED]`. Missing values are the string `.` in the v1 JSON route and empty fields in `fredgraph.csv`. `[VERIFIED: research/phase1/liqio/loaders.py parse_fredgraph docstring]` for the CSV route; the `.` in v1 JSON is `[ASSUMED]` from the same note.

**Row-shape mapping that the design needs (design, not repo fact):** each v1 `output_type=1` row `(date, value, realtime_start, realtime_end)` is a validity interval of one value, so `known_at = realtime_start` at `T00:00:00Z` and "insert only when the value differs" falls out directly; the `alfredgraph.csv` route needs the same result by diffing consecutive sampled vintages.

**How to request (recommended, verified route):**
1. For each print month M in 2014-01..history end, the as-of date is the Final date (Preliminary date of M+1, K74: computed, equals the 27th of the following month for all 153 prints under the frozen publication rules). `[VERIFIED: docs/DECISIONS.md:113 (K74)]`. For back-test prints the report's Final date rule is `Preliminary date of month M+1`. `[VERIFIED: docs/GLI-design-report.md:72]`.
2. For each FRED series used by the index (`WALCL`, `WDTGAL`, `M2NS`, and the six H.10 members `DEXUSEU`, `DEXJPUS`, `DEXUSUK`, `DEXCAUS`, `DEXSDUS`, `DEXSZUS`; `DEXCHUS` is not needed because k is frozen in the methodology file) pick the greatest vintage date `<=` as-of from the series' vintage list and request `alfredgraph.csv?id=<S>&cosd=2002-12-01&vintage_date=<v>`. Several months map to the same vintage: request each distinct vintage once.
3. Insert observations with `known_at = <vintage date>T00:00:00Z` (optimistic by at most a day; state it in docs), `vintage_kind='pit'`, only when the value differs from the latest stored row for `(series, obs_date)`.
4. Volume: 9 series x up to 153 sampled dates = at most 1,377 requests, at the recorder's 2 s per host about 46 minutes, resumable and idempotent; each response carries the whole history from `cosd` (large for the daily H.10 series). Phase 0 estimated 5,410 requests for four pillar series if every vintage were fetched. `[VERIFIED: docs/SOURCES.md:199]`. FRED's plain-language line against "data mining, scraping or extraction" is still open as K30 and is the owner's call before this runs live; the documented v1 route would cut the volume to tens of requests but needs a key and a live spike.
5. Per-series vintage policy is an owner-visible choice: strict RD-4 wording ("US history is backfilled from ALFRED vintages") covers all nine; revisions matter most for `M2NS`; H.10 rates are said to be rarely revised `[ASSUMED]` (`.planning/research/PITFALLS.md` C15). The cheaper reading (vintages for `WALCL`, `WDTGAL`, `M2NS` only) would need an owner answer and a stated exception in `vintage_basis`.

**Every back-test output states its basis:** store one constant string and a short code on each backfill print. Recommended text, from CONTEXT D-07: "US history from ALFRED vintages; other sources start vintages at first fetch". Code: `us_pit+others_first_fetch`. Others' rows carry `known_at` = first fetch; `compute_print` already applies the publication filter at the as-of date, so a backfill print is "pseudo-real-time" for them (label constant in `modes.LABEL`: `"pseudo-real-time, current vintage"`). `[VERIFIED: research/phase1/liqindex/modes.py:45]`

**Replay policy for backfill prints:** strict `known_at <= cutoff` makes every non-US row invisible for a historical as-of (their `known_at` is the backfill run time). The print therefore stores two bounds: `obs_hwm` (max observation id at compute time) and a `policy` string; replay applies `known_at <= asof` to `vintage_kind='pit'` series and `known_at <= known_at_cutoff` (the backfill run time) to `vintage_kind='snapshot'` series, both with `id <= hwm`. `[ASSUMED]` design (ARCHITECTURE "Vintage policy for backfill prints", settle S5).

## Section 2: Completeness predicate, catch-up and the Flash definition (focus item 2)

**Real lags (recorded):** Fed assets and TGA 1 day from the Wednesday; ON RRP 0; Eurosystem assets 4 days from the Friday (published Tuesday); BOJ assets 5 days from month end; Japan M2 11; PBOC assets and M2 13; US M2 27; euro area M2 27 (ECB calendar 26/11/2026 10:00 for October); H.10 by rule the following Monday. `[VERIFIED: docs/SOURCES.md:266-281]`. The methodology's `publication` tables carry the same values: `lag_days = 1` (Fed, TGA), `0` (ON RRP), `4` (Eurosystem), `5` (BOJ assets), `13` (PBOC assets, China M2), `27` (US M2, euro area M2), `11` (Japan M2), and `rule = "following_monday"` for the DEX series. `[VERIFIED: methodology/gli-v1.0.toml:81,95,114,132,144,161,177,189,207,222,237]`.

**Per-input month-M completeness (existing, golden-pinned logic to lift into a per-month function):** "A month M is complete when every native input has a value in M, every avg input has an observation dated after M or on M's last occurrence of its observation weekday, and every dollar-index member has an observation dated after M" `[VERIFIED: research/phase1/liqindex/pipeline.py:296-349]` and `[VERIFIED: methodology/gli-v1.0.toml:57]`. The research function returns only the greatest complete month; the service needs `is_complete(obs, params, M)` (the loop body at `pipeline.py:331-347`). Native inputs: `jp_boj_assets`, `cn_pboc_assets`, `us_m2`, `ea_m2`, `jp_m2`, `cn_m2`. Avg (weekly) inputs: `us_fed_total_assets`, `us_tga`, `us_on_rrp` (Wednesday), `ea_eurosystem_assets` (Friday). Dollar members: six H.10 series. Aggregation still needs `min_obs_per_month = 4` for the avg inputs, so a month that passes the predicate but has fewer than four observations is carried and the print is degraded (not a predicate failure).

**What arrives last:** US M2 and euro area M2 (day 27 of M+1; ECB range 26th to 30th). The computed Preliminary date equals the 27th of M+1 for all 153 history prints. `[VERIFIED: docs/DECISIONS.md:113 (K74)]`.

**Per print kind (derived from the report table `docs/GLI-design-report.md:67-72` and the ported `_check_schedule`):**

| Kind (stored) | compute kind | Due when | Print key | As-of date | Notes |
|---|---|---|---|---|---|
| `nowcast` | `nowcast` | now >= Monday 08:25 `America/New_York` of this ISO week and no nowcast for this ISO week | `nowcast:<ISO week>` | the run date in ET (a Monday when on time) | Reference month = month of the as-of date (`_check_schedule`). Past weeks are never back-filled (ARCHITECTURE Pattern 2); a late one carries its true as-of and a `late` flag |
| `flash` | `flash` | now >= first Monday of M+1 and `Preliminary(M)` not stored and M not complete | `flash:<M>` | run date | `compute_print` raises if M is already complete ("use official"); reference month must be as-of month minus one |
| `preliminary` | `official` | `is_complete(M)` or backstop (first Monday of M+2: publish with carried inputs, degraded) | `preliminary:<M>:0` | the run date on which completeness is first seen | Official-mode requires `ref < as-of month` |
| `final` | `official` | `Preliminary(M)` stored and (`Preliminary(M+1)` stored or backstop) | `final:<M>:0` | run date | Recomputed on the data then known; frozen. Backstop for Final is not in the report: first Monday of M+3 is `[ASSUMED]` by analogy |
| `final` + `origin='backfill'` | `official` | `gli backfill` | `final:<M>:0` | the Final date of M (27th of M+2) | D-07; `vintage_basis` constant (Section 1) |

`compute_kind` values are the three in `modes.KINDS = ("official", "flash", "nowcast")`; the four stored status names are the brief's D7 words. Keep an explicit mapping in one place. `[VERIFIED: research/phase1/liqindex/modes.py:46]`

**Critical interaction (idempotency):** the canonical inputs bytes include `"asof_date"` for every kind, official too (K62; the architecture note had omitted it for official). `[VERIFIED: research/phase1/liqindex/modes.py:337-357]` and DECISIONS K62. So `inputs_hash` of an official print changes every day. Consequence: "second run with unchanged inputs adds no print" must be enforced by the planner's key and `UNIQUE(print_key)`, not by hash dedupe. The hash is still stored and still compared exactly in golden cases (it is an exact field in the manifest). `[VERIFIED: tests/golden/gli-v1.0/manifest.json exact_fields: "band", "band_w45_35_20", "band_equal", "display", "official", "weight_sensitive", "mad_zero1", "mad_zero2", "mad_zero3", "mad_zeroC", "degraded", "carried", "partial", "stale", "inputs_hash"]`

**S8 (Flash definition) resolved against the real lags:** the report's Flash row says calendar-month values for "Fed, ECB, BOJ and dollar inputs; M2 and PBOC carried" (`docs/GLI-design-report.md:70`) but its own October example puts BOJ assets "by 4 November" and the Flash on 2 November (`:63`). With BOJ assets lag 5 days from month end, the BOJ October value is published on 5 November, so on a first Monday the BOJ input is fresh only when that Monday falls on day 5, 6 or 7 (3 of the 7 possible dates); Japan M2 (11), PBOC (13), US M2 and euro area M2 (27) are never fresh on a first Monday; the Eurosystem leg is partial when its last Friday of M plus 4 days is after the Monday. The recorded real case confirms: flash for 2025-10 as of 2025-11-03 has `fresh_weight_share` 0.5259763100754563, `fresh_units` `["us_net_liquidity", "ea_eurosystem_assets", "synthetic_dollar_index"]`, `carried` `["jp_boj_assets", "cn_pboc_assets", "us_m2", "ea_m2", "jp_m2", "cn_m2"]`, `partial` `["ea_eurosystem_assets"]`, `degraded` true. `[VERIFIED: tests/golden/gli-v1.0/real/cases/flash-2025-10.json]`. So D-10 ("whatever is complete, remainder carried, with `fresh_weight_share` and `degraded`") needs no code beyond the ported mode rules; the report sentence is wrong on most dates and goes into DECISIONS as a report/brief reconciliation. The official-print golden with US M2 and euro area M2 missing has `fresh_weight_share` 0.8527456750468959 and `carried` `["us_m2", "ea_m2"]`. `[VERIFIED: tests/golden/gli-v1.0/real/cases/degraded-2025-10.json]`

**Catch-up on boot (RS-2):** there is no separate boot mechanism; every `gli run` evaluates `due()`. Rules that must be explicit (ARCHITECTURE Pattern 2, PITFALLS C21): Preliminary/Final catch up in ascending period order; at most one nowcast for the current ISO week with its true as-of; a late Flash only while `Preliminary(M)` does not exist and the as-of month is still M+1 (otherwise `_check_schedule` raises, record a skip); a `ValueError` from `compute_print` ("not computable now": no yardstick window, dollar index with fewer than 15 days, nothing to carry from) is a recorded skip with its reason, not a failed run. Recommended: raise a `NotComputable(ValueError)` subclass at those sites in the port (behaviour unchanged) so bugs are not swallowed.

**Minimum schema for the predicate:** observations (with `obs_date`, `known_at`), the print table with `print_key UNIQUE`, `run` rows with start/finish/status (for the dead-man later), and per-source `fetch` rows (freshness). No release-calendar table is needed in Phase 4 (calendar is v2/V2-2); the planner uses the frozen publication lags plus data completeness. `[VERIFIED: .planning/REQUIREMENTS.md V2-2]`

## Section 3: SQLite (focus item 3)

**System library:** this session: uv-managed CPython 3.13.18 reports `sqlite3.sqlite_version` 3.53.1 (bundled build); `/usr/bin/python3.12` reports 3.45.1, below the 3.51.3 floor. `[VERIFIED: ran]`. So a default system interpreter would be refused; the check must be unit-testable by monkeypatching `sqlite3.sqlite_version_info`. Check `sqlite3.sqlite_version_info >= (3, 51, 3)` in `store.open()` (every process: `gli run`, `verify`, `status`), refuse with exit code 1 and a message naming the found version unless an explicit override env var is set (name is discretion; log a WARNING on each start). The brief floor is "at least 3.51.3" (`BUILD_BRIEF.md` R-O4); STACK.md notes backports 3.44.6 and 3.50.7 also contain the fix `[CITED: .claude/CLAUDE.md STACK table]`; do not special-case them. The image decision (Alpine 3.24 vs uv-managed Python) stays Phase 5; this phase only checks at runtime and in CI.

**Pragmas (per connection):** `journal_mode=WAL` (persists in the file), `foreign_keys=ON`, `busy_timeout=5000`, `recursive_triggers=ON` (see below), `synchronous=FULL` for the single low-volume writer `[ASSUMED]` preference; writes under `BEGIN IMMEDIATE`; one transaction per series ingest and one per print. Readers (Phase 5) open `file:...?mode=ro` + `PRAGMA query_only=1`.

**Two-process behaviour (run):** WAL created `t.db`, `t.db-shm`, `t.db-wal`; a second `BEGIN IMMEDIATE` while a first writer held the lock failed with `OperationalError: database is locked` after the busy timeout; a reader on another connection read committed rows during the write. `[VERIFIED: ran]`. `flock` check (run): a second file descriptor in the same process and a child process both got `BlockingIOError` (errno 11) while the first held `LOCK_EX|LOCK_NB`; after the first was closed the lock was acquirable. `[VERIFIED: ran]`

**Append-only triggers, and the REPLACE hole (run):** with `BEFORE UPDATE`/`BEFORE DELETE` triggers doing `RAISE(ABORT, ...)`, `UPDATE` and `DELETE` failed with `IntegrityError`. But `INSERT OR REPLACE INTO obs(id, ...) VALUES (1, ...)` on an existing row **succeeded and replaced the value** while `recursive_triggers` was off; with `PRAGMA recursive_triggers=ON` the same statement aborted with the trigger message. A plain duplicate `INSERT` raised on the UNIQUE constraint and `INSERT OR IGNORE` was a no-op. `DROP TRIGGER` also succeeds. `[VERIFIED: ran]`. Therefore: (1) never write REPLACE; use `INSERT ... ON CONFLICT DO NOTHING`; (2) set `recursive_triggers=ON` on every connection and test that a REPLACE aborts; (3) `store.open()` asserts all guard triggers exist (compare `sqlite_master` SQL to the expected DDL) and `gli verify` re-derives digests, so tampering with the file out of band is detected; triggers are tamper-evidence, not security.

**Snapshot query (run, 112,877 rows in memory, 0.17 s):**
```sql
SELECT o.series_id, o.obs_date, o.value FROM observation o
WHERE o.id <= :hwm AND o.known_at <= :cut
  AND o.id = (SELECT o2.id FROM observation o2
              WHERE o2.series_id = o.series_id AND o2.obs_date = o.obs_date
                AND o2.id <= :hwm AND o2.known_at <= :cut
              ORDER BY o2.known_at DESC, o2.id DESC LIMIT 1)
```
with `CREATE INDEX ... ON observation(series_id, obs_date, known_at, id)`. After `pandas.read_sql_query` the id columns come back as pandas 3 `StringDtype`; cast `series_id` and `obs_date` to `object` as `liqio.inputs.load_observations` does. `value REAL` round-trips exactly (the three real cases reproduced hash and score with difference 0.0). Flash and nowcast need the `ECB_EXR_*` rows too: the real tier `inputs.csv` does not hold them, each case carries its own canonical series (`tests/golden/gli-v1.0/manifest.json` tier note). `[VERIFIED: ran]`

**Proposed DDL (recommendation; names are discretion, columns follow ARCHITECTURE "Schema" and CONTEXT D-06/D-08):**
- `raw_payload(sha256 PK, body BLOB, size, content_type)` content-addressed and deduplicated; the stored body is the decoded `response.content` (same convention as fixtures: "The body file holds the DECODED response body (`response.content`)" `[VERIFIED: tests/fixtures/README.md]`).
- `fetch(id PK, source, series_key, url_redacted, method, status, fetched_at, payload_sha256 FK, parse_ok, rows_seen, rows_new, error_redacted, origin ('live'|'manual'|'fixture'))`: freshness comes from here, not from `observation`.
- `observation(id AUTOINCREMENT PK, series_id, obs_date, value REAL, value_text, unit, known_at, recorded_at, vintage_kind ('pit'|'snapshot'), fetch_id FK, flags)`: insert only on change; `flags` carries `definition_step` for Japan M2 2003-01..03 (K42) and `source_chain` for China assets (`pboc_table` or `bis`).
- `methodology(version UNIQUE, sha256 UNIQUE, body BLOB, registered_at)`.
- `print(id PK, print_key UNIQUE, kind, origin ('live'|'backfill'), vintage_basis, ref_period, revision, asof_date, known_at, obs_hwm, policy, methodology_version, methodology_sha256, inputs_hash, score, Z, band, display, official, degraded, fresh_weight_share, yardstick_month, carried, partial, stale (JSON), x1..x3, z1..z3, sub1..sub3, variants JSON, weight_sensitive, result_json, run_id, created_at)`.
- `print_series(print_id, series_id, n_rows, max_known_at, digest)`; `component(print_id, kind, name, value, z, sub, weight, contribution, fresh, carried)` for the pillar and series breakdown the report names for `components`.
- Operational tables `run`, `run_connector` (not guarded; never rewritten after finish). Guard triggers on `raw_payload`, `fetch`, `observation`, `methodology`, `print`, `print_series`, `component`.
- Timestamps UTC `YYYY-MM-DDTHH:MM:SSZ` text (sorts lexicographically); month keys `YYYY-MM`. Use `PRAGMA user_version` for migrations.

**`gli verify` algorithm:** for every print: (a) methodology row hash equals `sha256(body)` and equals the registered file's `.sha256`; (b) rebuild the snapshot from `(obs_hwm, known_at, policy)`; (c) recompute the canonical bytes and require `inputs_hash` equal exactly; (d) recompute the print with `compute_print` and compare with `compare.close`/exact fields (`REL_TOL = 1e-9`, `ABS_TOL = 1e-12`; bands, flags, carried/partial/stale lists, display exact except within `BOUNDARY_TOL = 1e-9` of `xx.x5`) `[VERIFIED: research/phase1/liqindex/compare.py:20-22; tests/golden/gli-v1.0/manifest.json tolerances]`; (e) recompute `print_series` digests. Exit 0 clean; exit 1 printing `MISMATCH print=<id> kind=<k> ref=<M> field=<f>` per failure. Corruption test: copy the store, drop the guard trigger on the copy, `UPDATE print SET score = score + 1e-6 WHERE id = ?` (above tolerance), assert exit 1 naming that id; also flip one observation value and assert the digest/hash check names it.

## Section 4: Porting the formula once (focus item 4)

**Public surface of `research/phase1/liqindex` (all opened this session):**

| Module | Public names | Pure? | Notes |
|---|---|---|---|
| `stages.py` | `to_period`, `month_index`, `aggregate_inputs`, `dollar_index_monthly`, `aggregate_levels`, `growth`, `pillar_signals`, `apply_yardstick`, `stage_one`, `stage_two`, `headline`, `subscore`, `band_index_of`, `band_of`, `display_score`, `StageOne`, `StageTwo` | yes (pandas, numpy, math, decimal) | Phi via `math.erf`; no scipy |
| `pipeline.py` | `STAGE_COLUMNS`, `stage_columns`, `compute_monthly`, `score_from_signals`, `last_complete_month` | yes | stage kernels injectable (`stage_one_fn`); a print is the last row |
| `modes.py` | `LABEL`, `KINDS`, `published_on`, `pseudo_real_time`, `carry_level`, `inputs_canonical`, `inputs_hash`, `compute_print` | yes (adds `hashlib`, `json`, `datetime`) | no file, network or clock access |
| `compare.py` | `REL_TOL`, `ABS_TOL`, `BOUNDARY_TOL`, `close`, `compare_rows`, `display_equal` | yes | |
| `liqio/` (NOT part of the formula) | `methodology_file` (`sha256_of`, `load_methodology`, `validate`), `inputs` (CSV reader), `loaders` (parsers), `rrp` | reads files | port the loader and parsers into `core.methodology` and `connectors` |

**Evidence of equivalence (run):** verbatim copy of the five `liqindex` files into `src/gli/core/` of a scratch clone: `compute_monthly` over `tests/golden/gli-v1.0/real/inputs.csv` (end 2026-09) and over the synthetic tier produced 0 mismatching rows against `expected_monthly.csv` (285 and 168 rows) using the research record typing (`goldens.frame_to_records`: a flag is `None` for a month without a complete window) and `compare.display_equal`; `frame.equals(research_frame)` was `True`; the three real mode cases reproduced `inputs_hash`, `inputs_canonical` and score exactly. `[VERIFIED: ran in scratch clone]`. Gotcha found: comparing the CSV straight to the frame gives 131 false mismatches (`mad_zero*` is empty in the CSV and `False` in the frame before the first window); the service golden test must apply the same typing rule.

**How the golden tiers bind:** `manifest.json` lists files with SHA-256, three tiers (hand with a toy methodology; synthetic 168 months with edge and mode cases; real 285 months with three real mode cases), `exact_fields` (above) and tolerances `abs 1e-12`, `rel 1e-9`, `display_boundary 1e-09`. `[VERIFIED: tests/golden/gli-v1.0/manifest.json]`. The methodology copy inside the golden set has the same digest as `methodology/gli-v1.0.toml` (`829b56937576071afc713c6fc68f87c470485a2ae78c8269cf56d068f3800f8c`). `[VERIFIED: manifest.json files.methodology.toml]`. The hand tier uses `hand/methodology-toy.toml`, so the service loader needs a way to load a methodology without the `.sha256` sidecar check for that tier only. The oracle `tests/oracle/plain_oracle.py` is a stdlib-only second reading (`compute(rows, params, *, end)`, `score_from_signals`); repeat the oracle agreement for `gli.core`.

**How to keep research frozen while `src/gli` reproduces it:** (1) copy, do not import: add a service AST boundary test mirroring `research/phase1/tests/test_import_boundary.py` (allowed: `__future__`, `math`, `decimal`, `dataclasses`, `typing`, `collections`, `itertools`, `functools`, `datetime`, `hashlib`, `json`, `numpy`, `pandas`, own package; forbidden: `os`, `sys`, `pathlib`, `io`, `subprocess`, `socket`, `urllib`, `http`, `httpx`, `httpx2`, `requests`, `liqio`, `tomllib`, `scipy`, `statsmodels`, research helper modules) for `gli.core` except `core/methodology.py` and `core/calendar.py` (`zoneinfo`); (2) a differential test (tests only) importing `liqindex` through the existing `pythonpath` and requiring `compute_monthly` and `compute_print` of `gli.core` to equal research output on the real and synthetic inputs, so any later edit to one copy fails; (3) none of the research files is edited. Allowed port changes: typed `NotComputable`, nothing numeric. The ported modules are mostly untyped; on the verbatim copy mypy default reports "Library stubs not installed for pandas" and `--strict` reports 135 errors, and ruff (default rules) reports one finding (`value != value` in `stages.py`). `[VERIFIED: ran in scratch clone]`. Treat `gli.core` as legacy-typed: per-module mypy overrides and a ruff per-file ignore, new modules strict.

## Section 5: Connector mechanics (focus item 5)

**Common wrapper (one place):** sync `httpx2.Client(timeout=..., follow_redirects=False)`; generic User-Agent without personal details (precedent `research/phase0/clients.py` `USER_AGENT`); loggers `httpx`, `httpcore`, `httpx2`, `httpcore2` held at WARNING; never `raise_for_status()`; response size cap (the research recorder had one; NY Fed full history is 6,758,962 bytes `[VERIFIED: tests/fixtures_history/nyfed/rp_results_2003_onward.meta.json]`, so a cap near 32 MB); redact the key before any log, exception message, fetch row or DB write (`url_redacted` stores the canonical URL without `api_key`, as the fixture sidecars do `[VERIFIED: tests/fixtures/README.md]`).

**httpx2 facts established by running it this session (2.16.2, `MockTransport`):**
- `response.raise_for_status()` raises `HTTPStatusError` with the message `Client error '429 Too Many Requests' for url '<full URL including ?...&api_key=...>'`.
- The INFO log line `INFO:httpx2:HTTP Request: GET <full URL with api_key> "HTTP/1.1 429 ..."` is emitted when the logger is at INFO.
- `ConnectError.request` repr contains the full URL with the key.
- `Retry-After` is readable from `response.headers`; `HTTPTransport(retries=0)` accepts `retries`; `MockTransport` exists.
- A mock response with `content-encoding: gzip` and a plain body raises `DecodingError` on `.content`: fixture sidecars record `content-encoding: gzip` for the wire encoding while bodies are stored decoded, so the harness must drop `content-encoding` and `content-length` when replaying.
- `r.text` honours a declared `gb2312` charset; decode PBOC bytes explicitly with `gb18030`.
- The URL path keeps `+` (ECB multi-key requests); a `[` in a query key is percent-encoded (`page%5Bsize%5D=20`); normalise both sides when matching fixtures.
- Phase 0 parity: 25 calls compared, 23 identical, 2 body-hash differences explained by per-request tokens, `client_api` default headers identical, a refused host fails the same way (`ProxyError` `403 Forbidden`). `[VERIFIED: docs/SOURCES.md:285-306]`. Phase 4 must record "no API difference observed on the four sources" or the differences found; the four above are differences from the research-time assumption, not from httpx.

**Retry policy:** retry on 429, 500, 502, 503, 504, connect errors and timeouts; exponential waits with jitter starting at 2 s, capped at 60 s (recorder precedent `[VERIFIED: research/phase0/recorder.py:56-58]`: `RETRY_STATUS = frozenset({429, 500, 502, 503, 504})`, `BACKOFF_S = (2.0, 4.0)`, `MAX_WAIT_S = 60.0`); honour `Retry-After` as delta-seconds or an HTTP date `[ASSUMED]` (neither form was ever recorded: "HTTP 429 was not provoked" `[VERIFIED: docs/SOURCES.md:228]`, so retry tests use synthetic handlers). FRED documents 400, 404, 423 and 429 ("Up to 120 requests per minute are allowed before being served a 429 error code ... can result in a temporary block"). `[VERIFIED: tests/fixtures/terms/fred_api_errors.html]`. Do not retry 400 or 404, except PBOC where one 404 must never be read as "table gone": 16 PBOC tables answered 404 then 200 on a later pull (K54). Per-host minimum interval (2 s used in Phase 0; BOJ asks for no "excessive access frequency").

**Per source:**

| Source | Request shape (recorded) | Parse / checks | Fallback (frozen reading) |
|---|---|---|---|
| FRED current (WALCL, WDTGAL, M2NS, six DEX) | Deployed: v1 `series/observations` with key in URL (documented; only the no-key 400 recorded). Tested route: `https://fred.stlouisfed.org/graph/fredgraph.csv?id=WALCL&cosd=2026-10-01`, header `observation_date,WALCL`, empty field = missing `[VERIFIED: tests/fixtures/fred/fredgraph_walcl_current.csv]`. v2 bulk `https://api.stlouisfed.org/fred/v2/release/observations?release_id=20&format=json&limit=6&next_cursor=WALCL,2026-10-21` with `Authorization: Bearer`, release ids 20 (H.4.1), 21 (M2NS), 17 (H.10) from the fixture names `v2_rel20_*`, `v2_rel21_*`, `v2_rel17_*`; cursor must be an observation date (bad cursor 400 `Variable next_cursor is invalid.`) | Unit asserted from v2 `units` (`"Millions of U.S. Dollars"` for WALCL/WDTGAL, billions for M2NS) or band+step for CSV; fredgraph unknown id = 404 HTML | After K26/K68: FRED v2 bulk and Board XML replace "Fed direct"; TGA also Treasury Fiscal Data (`operating_cash_balance`, string values, `"$1,000,000"` units, `open_today_bal`) |
| ALFRED | Section 1 | Section 1 | Bulk POST (single bounded attempt recorded) |
| ECB (assets, M2, reference rates) | `https://data-api.ecb.europa.eu/service/data/ILM/W.U2.C.T000000.Z5.Z01?startPeriod=2026-10-01&format=csvdata`; `BSI/M.U2.N.V.M20.X.1.U2.2300.Z01.E?startPeriod=2026-01&format=csvdata`; `EXR/D.USD+JPY+GBP+CAD+SEK+CHF.EUR.SP00.A?startPeriod=2013-12-01&format=csvdata&detail=dataonly` | `TIME_PERIOD` ISO week for assets (`2026-W45` = Friday 2026-11-06; `ecb_week_to_friday`), `UNIT_MULT=6`, `OBS_STATUS` `P` provisional; EXR quoted foreign currency per EUR; unknown key 404 `application/problem+json`, malformed key 400 html; revisions: `updatedAfter` works, `includeHistory=true` returns one row with `VALID_FROM` and no earlier version, so ECB vintages start at first fetch `[VERIFIED: docs/SOURCES.md:140]` | Eurosystem assets: FRED `ECBASSETSW` (copyright tag; fallback only, K37). Euro area M2: DBnomics mirror `https://api.db.nomics.world/v22/series/ECB/BSI/M.U2.N.V.M20.X.1.U2.2300.Z01.E?observations=1&format=json` (148,855 bytes recorded). What the ECB answers for a window beyond the latest data (404 or empty 200) is not recorded: `[ASSUMED]` handle both as "no new data" and let freshness (not HTTP 200) drive the dead-man |
| BOJ | `https://www.stat-search.boj.or.jp/api/v1/getDataCode?format=csv&lang=en&db=BS01&code=MABJMTA&startDate=200212&endDate=202611` (assets), `db=MD02&code=MAM1NAM2M2MO` (Japan M2 from 2003-04), `MAMS3ANM2C` for 2003-01..03 flagged `definition_step` (K42) | Always send `lang=en` (omitted: Japanese, Shift_JIS); csv with a bad code still answers a JSON error body (codes `M181013E` nonexistent series, `M181005E` invalid database); csv metadata block with `STATUS`, `NEXTPOSITION` (non-empty = paged, the research parser fails closed); `null` = missing; units 100 million yen `[VERIFIED: docs/SOURCES.md:236]` | Assets: FRED `JPNASSETS`. Japan M2: none |
| NY Fed (ON RRP, primary per frozen methodology) | `https://markets.newyorkfed.org/api/rp/results/search.json?startDate=2003-01-01&endDate=2026-11-17&operationType=reverserepo` (full history 6,758,962 bytes); latest `.../api/rp/reverserepo/all/results/last/2.json` | Filter in code `operationType == "Reverse Repo"` and `term == "Overnight"` (Repo rows come back though the URL says reverserepo, K43); stock on a Wednesday d = sum `totalAmtAccepted` with `operationDate <= d < maturityDate`, whole dollars (`research/phase1/liqio/rrp.py`); impossible date answers 400 with empty body; no operation on holidays; incremental fetch must reach back past a long weekend `[ASSUMED]` lookback of one week | FRED `RRPONTSYD` (operation-day billions: a different construction, K43 variant; any use must flag degraded) |
| PBOC | Index `https://www.pbc.gov.cn/diaochatongjisi/116219/index.html` -> statistics parent derived from the `YYYY年统计数据` links (`/116319/index.html`) -> `{year}年统计数据` bucket -> `货币统计概览` page -> the table row titled `货币当局资产负债表` or `货币供应量` and its `.htm` link `[VERIFIED: research/phase0/probe_china.py:128-161,200-215]` | Decode `gb18030`; header row first cell starts `项目`; `YYYY.MM` periods; unit row `Unit: 100 Million Yuan` (balance sheet) or `Unit:100 Million` with `Yuan` after a line break (money supply); `Total Assets` bilingual label; M2 row label starts `货币和准货币` and the next row holds `Money & Quasi-money`; blank cell = not yet published; fail closed; follow links only from index/year/listing pages and only for host `www.pbc.gov.cn` under `/diaochatongjisi/` (`allowed_pbc_url`); fetch the previous year too (December base for the 6- and 12-month legs); 404s are intermittent (K54) | BIS `https://stats.bis.org/api/v2/data/dataflow/BIS/WS_CBTA/1.0/M.CN.B.XDC.CNY.N?startPeriod=2025-12&format=csv`, CNY billions (`UNIT_MULT` 9), times `bis_to_native = 10.0` `[VERIFIED: methodology/gli-v1.0.toml:164]`, trails PBOC by about 4 months: backfill and audit only (73 months, K41). China M2 has no fallback and no cross-check (K33, K56 open) |

**Manual override (RD-3):** `gli override pboc <file> [--series assets|m2]` (name is discretion) runs the same `parse_table` on a local file under a size cap, stores the bytes as `raw_payload` with a `fetch` row `origin='manual'`, appends observations with `vintage_kind='snapshot'`, never edits. Test: a changed page structure fails the live parse (fail closed), the override of a recorded fixture succeeds and a second override adds nothing.

**Units and plausibility bands.** The catalog bands are provisional, derived from short recorded windows. `[VERIFIED: research/phase0/series_catalog.json plausibility_band_rule]`. Checked against the full recorded history of `tests/golden/gli-v1.0/real/inputs.csv` (run): the catalog band excludes 170 of 286 `cn_m2` values (first: 2003-01 188918.38 against min 1592623.59), 83 of 287 `cn_pboc_assets` values (2002-12 51107.58 against min 225498.99), 1 `us_tga` value (2004-06-02 1592.0 against min 2210.0) and 705 `us_on_rrp` values (the catalog band is in billions, the frozen series is whole dollars: first 2003-03-19 1250000000.0), and its step bands are narrower than real moves (`us_fed_total_assets` 0.0517 against a recorded 0.216). Full-history bands by the catalog's own rule (0.5 x smallest positive, 2 x largest) accept all history; test results for the latest value of each series:

| Series | Full-history band | x1000 rejected by level band | /1000 rejected by level band | Largest recorded abs log step |
|---|---|---|---|---|
| us_fed_total_assets | [356404, 1.7931e7] | yes | yes | 0.216 |
| us_tga | [796, 3.58487e6] | yes | **no** (912 is inside) | 3.160 |
| us_on_rrp (whole dollars) | [0, 4.7336e12] | **no** | **no** | 6.745 |
| ea_eurosystem_assets, jp_boj_assets, cn_pboc_assets, us_m2, ea_m2, jp_m2, cn_m2 | each rejects both | yes | yes | 0.162, 0.108, 0.066, 0.063, 0.031, 0.020, 0.046 |
| six DEX members | each rejects both | yes | yes | 0.046 to 0.151 |

So the x1000 requirement is met per layer: (1) unit assertion from source metadata where present (FRED v2 `units`, ECB `UNIT`/`UNIT_MULT`, BOJ `UNIT`, PBOC unit row, BIS `UNIT_MULT`, NY Fed `totalAmtAccepted` whole dollars); (2) level band from full history; (3) step band against the previous stored value for live increments (ln 1000 = 6.908 exceeds every recorded step including the catalog TGA band 5.048528; apply the step check to increments only, never to a history load); (4) for ON RRP, a cross-check against `RRPONTSYD` on the same operation dates, which K43 found equal to 1e9 x the NY Fed totals exactly where both exist. The WTREGEN billions-to-millions switch (957.990 then 957990) is on a series the design does not use; `WDTGAL` was in millions at every vintage tested (K23). Tests: for each series feed the latest recorded value x1000 and /1000 and require a named rejection layer.

**Failure isolation:** each connector inside its own try/except and its own transaction; the run row records per-source status (`ok`, `failed`, `skipped`, `fallback:<name>`); a failed source leaves older observations in place and the planner emits degraded prints through the carry rule; a fallback activation is a recorded event and (for a different construction such as `RRPONTSYD`) flags the print degraded.

**Secrets:** key from `GLI_FRED_API_KEY` or the file named by a second variable (name is discretion; the Docker-secrets pattern), read once into a `Secret` wrapper whose repr is redacted. FRED keys are 32 lowercase alphanumeric characters (the `token32` pattern of `scrub_check.py`).

## Section 6: Packaging and the frozen-path guards (focus item 6)

**Experiment (run in a clone of HEAD `dbfa5bf`):** add `src/gli/__init__.py` and `src/gli/cli.py`, change `pyproject.toml` as above, `uv lock`, run `uv run --group research pytest -q -m "not slow"`. Baseline before the change: all green in about 2 min 10 s. After: `8 failed, 1528 passed, 13 deselected in 119.71s`. `[VERIFIED: ran in scratch clone]`

| # | Failing test | Why | Minimal edit (record as one DECISIONS row, K70 precedent) |
|---|---|---|---|
| 1 | `research/phase0/tests/test_naming.py::test_no_service_package_directory` | asserts `src/gli` does not exist | drop the `src/gli` assertion; keep the naming tests |
| 2 | `research/phase1/tests/test_formula_tracer.py::test_no_service_package_directory` | asserts `src/gli` and `research/phase1/gli` do not exist | keep the `research/phase1/gli` half, drop `src/gli` |
| 3 | `research/phase1/tests/test_guards_phase1.py::test_no_src_gli_and_no_module_named_gli` | `find_gli_package` flags `src/gli` | remove the `src/gli` check; keep the scan of `research`, `tests`, `methodology` for a directory named `gli` or a file `gli.py` |
| 4 | `research/phase2/tests/test_guards_phase3.py::test_no_gli_module_in_the_new_roots` | same check in `find_gli_phase3` | same edit; planted-file tests stay |
| 5 | `research/phase1/tests/test_lock_diff.py::test_every_new_lock_package_is_reachable_from_the_six` | new lock packages not reachable from the research six | add the runtime and dev roots to the reachability roots |
| 6 | same file `::test_phase3_adds_exactly_the_seven_packages` | extra packages in the lock | compute "phase 4 additions" as a named set (`gli`, pydantic family, dev tools) |
| 7 | same file `::test_baseline_packages_keep_their_versions_unless_allowed` | `gli-phase0-research` 0.0.0 left the lock | replace the baseline entry by `gli` 1.0.0 (or allow it in `ALLOWED_VERSION_CHANGES`) |
| 8 | `research/phase2/tests/test_stack_phase3.py::test_pyproject_keeps_runtime_dependencies_empty` | asserts `dependencies == []` | assert the exact five-package runtime set and keep the check that `scipy` and `statsmodels` appear only inside the research group |

Not failing and must stay true: `EXPECTED_GROUP` (the research group stays exactly the eleven pins; put `ruff` and `mypy` in a separate `dev` group), `constraint-dependencies == ["narwhals<2.29"]`, the naming scan of `pyproject.toml`. Constraints on new files: no directory named `gli` and no `gli.py` under `tests/`, `research/` or `methodology/` (the scan walks them), no new files in `tests/fixtures` or `tests/fixtures_history`, no edit of `methodology/`, `tests/golden/`, `research/`.

**Pytest:** current `testpaths` are the three research test dirs; `pythonpath` is `research/phase0`, `research/phase1`, `research/phase2`, `tests/oracle`. Add `tests/service` to `testpaths`. With `package = true` (the default after removing `package = false`) the editable install makes `import gli` work in `uv run --group research`; `src` in `pythonpath` is optional. Research conftests register `--families`, `--history-families`, `--returns-families` and define `repo_root`; a new `tests/service/conftest.py` must define its own `repo_root` and register no duplicate option. Test file basenames must be unique across the whole suite: a `tests/service/test_naming.py` next to `research/phase0/tests/test_naming.py` failed collection with "import file mismatch" (run); prefix service tests `test_svc_`. The `slow` marker stays; add `canary`.

**Ruff and mypy:** `ruff check tests src` on the clone found 13 errors, all in the frozen `tests/oracle/plain_oracle.py` (9) and `synthetic_inputs.py` (4); exclude `tests/oracle`, `tests/golden`, `tests/fixtures*` and `research` via `extend-exclude`. mypy: set `files = ["src", "tests/service"]`, an override `ignore_missing_imports = true` for `pandas.*`, `ignore_errors = true` for `gli.core.stages|pipeline|modes|compare` (verbatim port), strict for the new modules.

**Workflow config:** `.planning/config.json` `workflow.build_command` compiles only the three research dirs and `workflow.test_command` is `uv run --group research pytest -q -m "not slow" && uv run --group research python -I research/phase0/scrub_check.py`. `[VERIFIED: .planning/config.json]`. Extend the build command to `src`, and add the service secret scan to the test command.

**Lock and CI:** `uv.lock` committed; `uv sync --frozen --no-dev` for the (Phase 5) image; the lock-diff test is the automated package check. Python 3.13 here; STACK.md wants CI on 3.13 and 3.14 (not testable in this environment: only 3.13.18 and a system 3.12 are present).

## Section 7: Offline test design (focus item 7)

**Fixture harness (`tests/service/svc_fixtures.py`):** an `httpx2.MockTransport` handler that maps `(method, normalised URL without secrets)` to a fixture body and sidecar under `tests/fixtures`, `tests/fixtures_history` or `tests/fixtures_service`. Rules proven above: drop `content-encoding` and `content-length` from the replayed headers; normalise query order and percent-encoding; fail the test on an unmapped request (no silent 404); a handler may also raise `httpx2.ConnectError` and return 429 with `Retry-After` to test retries and isolation. The sidecar gives status, headers and the redacted URL. Frozen roots stay read-only; synthetic or hand-made failure shapes (truncated CSV, HTML error page with 200, `.` values, a doubled-magnitude value, v1 JSON from documentation) go in the new `tests/fixtures_service` root with a README saying each file is synthetic or derived and a test that no sidecar there claims to be a recording.

**Opt-in canary (RQ-1):** registering `addopts = -m "not canary"` does not work with this project's command: with it set, `pytest -q -m "not slow"` printed `2 passed, 1 deselected` (the canary test ran, only the slow one was deselected) because the later `-m` replaces the earlier. `[VERIFIED: ran]`. Gate through a collection hook that skips tests marked `canary` unless `--run-canary` or an environment variable is set, and register the marker. Canary tests hit only the data hosts in `docs/SOURCES.md` (never ICE, K27), send no key in output, and compare shape (units, last observation date, label set), not values.

**Golden and replay exit tests:** (A) `test_svc_goldens.py`: manifest file hashes, the three tiers through `gli.core`, hand tier with the toy methodology, edge cases, the oracle agreement, the eight cases with `inputs_hash` exact and floats within tolerance, plus a planted-damage test per check (a moved value, a changed band, a changed input byte must fail). (B) `test_svc_replay.py`: load the real tier into a temp store through the same insert path as connectors (`known_at` = a fixed UTC stamp), compute the degraded, flash and nowcast cases through `snapshot()`, assert equality with the golden expected values; then append later revised observations and assert the stored print still verifies (hwm) and the same snapshot cutoff reproduces it; corrupt a copy and assert `gli verify` exits 1 naming the print.

**Idempotence and catch-up:** run twice with a frozen fixture world and fake clock: counts of `observation` and `print` rows unchanged after the second run (fetch and run rows grow by design; raw payloads dedupe only when bytes are identical, which BOJ and FRED v1 bodies are not because they embed a per-request date); skip the first, resume mid-month; a run on Wednesday after a missed Monday yields one late nowcast, no back-filled Mondays; Preliminary, Final ascending.

**Lock contention:** hold the flock in the test process and run `gli run` in a subprocess (exit 4, no writes), and open two descriptors in one process (both verified blocking above).

**x1000 and failure shapes:** the matrix in Section 5; a source returning HTTP 200 with the same stale data must surface as freshness, not success.

**Secrets (RO-3):** (1) sentinel test: set the key variable to a random 32-character sentinel, run every connector through the MockTransport with induced 429, 500, timeout and `ConnectError`, capture logs (`caplog`), exception strings, `fetch.url_redacted`, `raw_payload` text and the whole SQLite file bytes, assert the sentinel appears nowhere; (2) repo scan: run the existing scrub script with explicit paths (it accepts paths): on this repo `docs` gave 0 hits, `src`/`pyproject.toml`/`uv.lock` 0 hits, and `.planning` 34 hits with all patterns (prose uses the words) but 0 with `--tokens-only`; the default run scanned 1008 files with 0 hits. `[VERIFIED: ran in scratch clone]`. Use `--tokens-only` for prose roots and the sentinel for code; a Bearer header line in `src` would trip the `bearer` pattern, so do not scan `src` with it.

**Naming guard (D8):** a service test scanning `src` and `tests/service` for the two forbidden names built from halves (the existing guards' technique).

## Section 8: Validation Architecture (focus item 8)

### Test Framework
| Property | Value |
|----------|-------|
| Framework | pytest 9.2.0 (pinned in the research group; `uv run --group research pytest`) |
| Config file | `pyproject.toml` `[tool.pytest.ini_options]` (testpaths and pythonpath to extend; markers `slow`, add `canary`) |
| Quick run command | `uv run --group research pytest -q tests/service -x` (target under 30 s once the suite exists) |
| Full suite command | `uv run --group research pytest -q -m "not slow"` (before this phase: 1,536 tests selected and 13 slow ones deselected, about 2 min 10 s; the count is the 1,528 passed plus 8 failed of the clone run, the baseline on HEAD was all green) |
| Secret scan | `uv run --group research python -I research/phase0/scrub_check.py` (default roots) plus the service sentinel test and `... scrub_check.py --tokens-only docs .planning` |
| Lint, types | `uv run ruff check src tests/service` and `uv run mypy` |

### Phase Requirements to Test Map
| Req ID | Behavior | Test type | Automated command | File exists? |
|--------|----------|-----------|-------------------|-------------|
| RD-1 | each source's recorded body parses to the observations golden inputs hold for the overlap; fallback selected on primary failure | unit | `pytest tests/service/test_svc_connectors_*.py -x` | Wave 0 |
| RD-2 | x1000 and /1000 rejected with a named layer; 429/5xx/timeout retried; one failing source does not block the others | unit/integration | `pytest tests/service/test_svc_bands.py tests/service/test_svc_retry.py tests/service/test_svc_isolation.py` | Wave 0 |
| RD-3 | PBOC chain from the recorded index to the table; label parse; structure change fails closed; override ingests and is idempotent | unit | `pytest tests/service/test_svc_pboc.py` | Wave 0 |
| RD-4 | backfill stores `pit` rows with `known_at` = vintage; prints carry the basis string | integration | `pytest tests/service/test_svc_backfill.py` | Wave 0 |
| RI-3, RI-4 | nowcast/flash/degraded cases reproduce goldens (carried, partial, stale, fresh share) | golden | `pytest tests/service/test_svc_goldens.py` | Wave 0 |
| RS-1 | verify passes on a fixture store; names a corrupted print; REPLACE and UPDATE/DELETE aborted; version floor refuses | integration | `pytest tests/service/test_svc_store.py tests/service/test_svc_verify.py` | Wave 0 |
| RS-2 | second run adds no observation or print; concurrent run exits busy; catch-up creates missed prints ascending | integration | `pytest tests/service/test_svc_run.py tests/service/test_svc_planner.py` | Wave 0 |
| RO-3 | sentinel never appears in logs, errors, fetch rows, DB bytes; repo scan clean | security | `pytest tests/service/test_svc_secrets.py` and the scrub commands | Wave 0 |
| RQ-1 | suite runs with no network; canary skipped by default and under `-m "not slow"` | meta | `pytest tests/service/test_svc_canary_gate.py` | Wave 0 |
| Exit test | goldens reproduce within tolerance; a replayed vintage reproduces a stored print | golden + replay | `pytest tests/service/test_svc_goldens.py tests/service/test_svc_replay.py` | Wave 0 |

### Sampling Rate
- **Per task commit:** `uv run --group research pytest -q tests/service -x`
- **Per wave merge:** `uv run --group research pytest -q -m "not slow"` plus the scrub script and ruff/mypy
- **Phase gate:** full suite green, scrub clean, guard edits recorded, before `/gsd-verify-work`

### Wave 0 Gaps
- [ ] `tests/service/conftest.py` (`repo_root`, clock fixture, canary hook, temp store), `svc_fixtures.py` (MockTransport harness)
- [ ] guard edits (8 tests) and pyproject/lock change as one scaffold plan with a DECISIONS row
- [ ] `tests/fixtures_service/` root with README, and scrub coverage for it
- [ ] differential test importing `liqindex` (research `pythonpath` already provides it)
- [ ] config: `.planning/config.json` build and test commands

## Common Pitfalls

### Pitfall 1: Idempotency by inputs hash
**What goes wrong:** a daily run creates a new official print every day. **Why:** `asof_date` is in the canonical bytes for every kind (K62). **Avoid:** planner key plus `UNIQUE(print_key)`. **Warning sign:** two prints with the same `ref_period` and kind.

### Pitfall 2: REPLACE bypasses the append-only triggers
**What goes wrong:** a value is silently rewritten. **Why:** `INSERT OR REPLACE` deletes without firing DELETE triggers when `recursive_triggers` is off (run). **Avoid:** `ON CONFLICT DO NOTHING`, `recursive_triggers=ON`, trigger-presence check, verify digests.

### Pitfall 3: The key leaks through httpx2 messages
**What goes wrong:** `api_key` appears in a log, exception, fetch row or alert. **Why:** `HTTPStatusError`, `ConnectError.request` and the INFO log all carry the full URL (run). **Avoid:** one wrapper, loggers at WARNING, sanitised re-raise, redacted `url_redacted`, sentinel test.

### Pitfall 4: Bands that cannot see unit errors
**What goes wrong:** a /1000 TGA or any ON RRP scale error passes. **Why:** level bands span the history (Section 5). **Avoid:** unit metadata, step check on increments, ON RRP cross-check.

### Pitfall 5: Catalog bands applied to a history load
**What goes wrong:** 170 China M2 months rejected on first load. **Avoid:** full-history bands for loads, step band only for increments (K56 said the same).

### Pitfall 6: Replaying fixtures with the wire encoding header
**What goes wrong:** `DecodingError` in tests. **Avoid:** strip `content-encoding`/`content-length` in the harness.

### Pitfall 7: Canary not actually off
**What goes wrong:** live calls in the default run. **Avoid:** collection hook, not `addopts` (run).

### Pitfall 8: Putting new fixtures in the frozen roots
**What goes wrong:** frozen Phase 0/1 tests fail against the call log. **Avoid:** `tests/fixtures_service` (K39).

### Pitfall 9: Comparing golden CSV to a raw frame
**What goes wrong:** 131 false mismatches (flags empty versus `False`). **Avoid:** apply the research record typing rule.

### Pitfall 10: PBOC 404 read as "gone", and one-year tables
**What goes wrong:** a table is dropped for good after one 404 (K54), or January lacks the December base (C13). **Avoid:** retry, never conclude absence from one 404, fetch the previous year.

### Pitfall 11: Mixed-basis fallback hidden
**What goes wrong:** FRED `RRPONTSYD` (operation days) replaces the Wednesday stock unnoticed. **Avoid:** record fallback as an event and flag degraded.

### Pitfall 12: pandas 3 string dtype from SQL
**What goes wrong:** id columns arrive as `StringDtype`. **Avoid:** cast to `object` as `load_observations` does.

## Code Examples

Proposed skeletons (design, not repo facts; every named value is either a locked decision, a verified quote above, or a free choice).

### Open with the version floor and guards
```python
# Source: BUILD_BRIEF.md R-O4; experiment in this research (REPLACE bypass)
FLOOR = (3, 51, 3)
def open_store(path, *, allow_old=False):
    if sqlite3.sqlite_version_info < FLOOR and not allow_old:
        raise StoreError(f"SQLite {sqlite3.sqlite_version} is below 3.51.3")
    con = sqlite3.connect(path, isolation_level=None, timeout=5.0)
    con.execute("PRAGMA journal_mode=WAL")
    con.execute("PRAGMA foreign_keys=ON")
    con.execute("PRAGMA recursive_triggers=ON")   # makes REPLACE fire the DELETE guard
    assert_guard_triggers(con)                     # compare sqlite_master to expected DDL
    return con
```

### Redacting HTTP wrapper
```python
# Source: httpx2 behaviour run in this research
def get(client, url, *, params, secret_keys=("api_key",)):
    try:
        r = client.get(url, params=params)
    except httpx2.RequestError as exc:           # message and .request carry the URL
        raise FetchError(type(exc).__name__, redact(str(exc))) from None
    return r                                      # never r.raise_for_status()
```

### Level-triggered key
```python
# Source: ARCHITECTURE Pattern 2 + the K62 finding
def print_key(kind, ref, *, week=None, revision=0):
    return f"{kind}:{ref}:{week or revision}"
```

## State of the Art

| Old approach | Current approach | When changed | Impact |
|--------------|------------------|--------------|--------|
| FRED API v1 for everything | v1 (per series, vintages) plus v2 (release bulk, Bearer header, no vintage parameters) | v2 launched 2025-11-04 `[CITED: research/notes/datapoint-routes-research.md:44]` | two auth routes for one key |
| Fed "direct" DDP as fallback | retired as a fallback (K26/K68): FRED v2 bulk and Board XML | preformatted packages end 2027-03-31 | US fallbacks change |
| `httpx` | `httpx2` 2.16.2 | K94 | `requests`-like API, same MockTransport model |

**Deprecated/outdated:** the design report's "FRED serves vintages through the observations endpoint" (replaced, K22); the report's BIS "quarterly" (monthly but 4 to 5 months old, K21); the report's TGA unit-switch location (WTREGEN, K23).

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | FRED v1 realtime-range response shape and limits (row fields, `.` for missing, 100,000 rows, 2,000 vintage dates, wide-window behaviour) are as the earlier research note read them | 1 | The deployed backfill route needs rework; mitigated by implementing the verified `alfredgraph.csv` route first and a live spike with an owner key |
| A2 | `alfredgraph.csv` accepts only real vintage dates or maps others to the latest earlier vintage (not recorded) | 1 | Choosing from the recorded vintage list avoids the question |
| A3 | H.10 series are rarely revised, so a cheaper vintage policy may be acceptable | 1 | Owner wording of RD-4 may require all US series |
| A4 | Final backstop is the first Monday of M+3 | 2 | A Final could publish earlier or later than the owner expects |
| A5 | Retry-After may come as an HTTP date; ECB answers 404 or empty 200 for a window beyond latest data | 5 | Retry timing or freshness logic needs a fix after the canary |
| A6 | NY Fed incremental fetch needs about one week of lookback past a long weekend | 5 | A Wednesday stock could be missed at a holiday |
| A7 | `synchronous=FULL` preferred over NORMAL | 3 | Only durability on power loss |
| A8 | Backports 3.44.6 and 3.50.7 also fix the WAL-reset bug | 3 | Irrelevant while the floor stays 3.51.3 |
| A9 | `uv_build` is acceptable for the Phase 5 image build | 6 | Switch backend; no code impact |

## Open Questions

1. **ALFRED live route and volume.** What we know: the verified route is `alfredgraph.csv` (at most 1,377 sampled requests for nine series); the documented v1 route is cheaper (tens of requests) but unrun; K30 (FRED "no data mining or scraping" line) is still open. Unclear: which route the owner accepts for the live run and whether to supply a FRED key for a bounded v1 spike. Recommendation: implement the verified route and the interface for v1; schedule the live run and the spike behind an owner action; the offline exit test does not depend on it.
2. **Vintage policy per US series** (nine series or the three revisable ones). Recommendation: all nine, resumable.
3. **Package legitimacy gate.** The seam flags every package SUS on recency and missing download data. Choose the automated lock-diff test (K48 precedent) or a human checkpoint before `uv lock`.
4. **Guard edits.** Eight frozen tests must change (Section 6). Recommendation: one scaffold plan, one DECISIONS row, as in K70.
5. **Catch-up semantics** for nowcast and flash (Section 2) and the Final backstop (A4): confirm or amend.
6. **PBOC history seeding.** The service needs 2003-01 onward for China inputs. Options: crawl the year pages as `pull_pboc.py` did and use BIS x10 for the 73 months (K41; K68 asked to revisit when the connector is built), or load a seed from the frozen publisher inputs. Recommendation: crawl through the same link discovery with `source_chain` flags and the recorded history fixtures; do not retry the dead 2009 to 2014 pages from this phase without an owner go-ahead.
7. **Band policy.** Approve full-history level bands plus an increments-only step band (the catalog bands cannot be used as is, K56).
8. **Connector scope.** Confirm NY Fed (primary ON RRP) and BIS as connectors in scope although brief R-D1 names four; this follows K37 and the frozen methodology.

## DECISIONS.md items (conflicts and deviations to record; numbering continues from K95)

1. **Brief vs frozen methodology on sources:** brief R-D1 names FRED, ECB, BOJ, PBOC; the frozen methodology and K37 make NY Fed (ON RRP) primary and BIS (China assets, 73 months) part of the chain; ECB reference rates feed flash and nowcast. The brief wins on scope text, the owner-approved methodology wins on inputs; record both.
2. **Report vs brief vs lags on Flash (S8):** the report's Flash contains BOJ; recorded lags show BOJ fresh on 3 of 7 first-Monday dates; D-10 stands.
3. **Report vs brief on Final:** report: Final is the Preliminary date of M+1; brief D7: "one cycle later, then frozen". Same reading; backstop for Final added (A4).
4. **`inputs_hash` and `asof_date`:** official prints carry the as-of date in the hash (K62), unlike ARCHITECTURE; idempotency by print key.
5. **Guard edits (8 tests)** and the `pyproject.toml` rename from `gli-phase0-research` to `gli`, runtime dependencies, `uv_build` build backend, `dev` group (K70 precedent).
6. **D-03 additions** `pydantic` and `tzdata` (already in CONTEXT).
7. **Bands:** full-history level bands; step band for increments; unit layers; ON RRP cross-check.
8. **Canary gate** by collection hook, not `addopts`; `tests/fixtures_service` root.
9. **Stored `kind` vocabulary** (`nowcast`, `flash`, `preliminary`, `final`) versus compute kinds (`official`, `flash`, `nowcast`).
10. **Backfill:** `kind='final'`, `origin='backfill'`, `vintage_basis` constant string and code (D-07); replay policy with two bounds.
11. **`NotComputable`** as the only change to the ported core.
12. **Fallback after K26/K68:** FRED v2 bulk with the Bearer header and Board XML.
13. **httpx2 parity:** no difference from httpx observed on 25 recorded calls (23 identical, 2 explained); four httpx2 behaviours that matter for the service (URL in messages, INFO log, content-encoding replay, `+` and `[` handling).

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| uv | lock, env, runs | yes | 0.11.32 | none needed |
| CPython | all code | yes | 3.13.18 (uv-managed, SQLite 3.53.1); `/usr/bin/python3.12` has SQLite 3.45.1 | 3.14 not present; CI on 3.14 not testable here |
| SQLite >= 3.51.3 | store | yes (3.53.1 in the uv Python) | 3.53.1 | refuse + override env |
| git | clones, hooks | yes | 2.43.0 | none |
| Docker | image (Phase 5) | yes | 29.9.2 | not needed this phase |
| FRED API key | v1 and live canary | no (`GLI_*` and FRED variables absent) | none | `fredgraph.csv` and `alfredgraph.csv` (key-free) |
| FRED hosts from the fetch tool | doc reading | no (host does not resolve) | none | earlier recorded docs and the research note |
| ARM64 host | cross-architecture reproduction | no (x86_64 only) | none | defer to Phase 5 (roadmap note) |
| Network to data hosts | canary only | allowed hosts per environment, not used this session | n/a | offline fixtures |

**Missing with no fallback:** none for the offline exit test. **Missing with fallback:** FRED key (live v1 spike only), ARM64, Python 3.14.

## Security Domain

`security_enforcement` is on (`.planning/config.json`: `security_enforcement: true`, `security_asvs_level: 1`, `security_block_on: "high"`).

### Applicable ASVS Categories
| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V2/V3/V4 authentication, sessions, access | no (no HTTP surface this phase) | Phase 5 |
| V5 Input validation | yes | fail-closed parsers (`ValueError` on shape change), pydantic models for stored shapes, parameterised SQL only, size caps, URL allowlist for PBOC link following |
| V6 Cryptography | limited | `hashlib.sha256` only; no custom crypto |
| V7 Error handling and logging | yes | single redaction wrapper; no URL in messages; loggers at WARNING |
| V8 Data protection | yes | key only from environment or mounted file, `Secret` wrapper; none in DB, logs, fixtures, `.planning/` |
| V12 Files | yes | override file size cap and suffix check, lock file mode, DB path from config |
| V14 Configuration | yes | explicit SQLite-floor override is logged; no secrets in `pyproject.toml` or lock |

### Known Threat Patterns
| Pattern | STRIDE | Standard Mitigation |
|---------|--------|---------------------|
| API key in URL leaks via logs, exceptions, stored URL | Information disclosure | redaction wrapper, sentinel test, `url_redacted` column |
| Fetched page text treated as instructions or followed links | Tampering / Elevation | text is data; follow links only from index/year/listing pages and only under the allowlist (`allowed_pbc_url`) |
| Oversized or hostile response | Denial of service | size cap, timeouts, bounded retries, per-host spacing |
| Silent history rewrite in SQLite | Tampering | triggers + recursive_triggers + trigger fingerprint + `gli verify` digests |
| Unit or scale error accepted as data | Tampering | layered unit/band/step/cross-check assertions (Section 5) |
| Stale lock or concurrent writers | Denial of service / Tampering | `flock` (kernel-released), `BEGIN IMMEDIATE`, UNIQUE print key |
| Override file path abuse | Tampering | accept a regular file under a size cap, parse with the same fail-closed parser, store as `origin='manual'` |

## Sources

### Primary (HIGH confidence): opened or run this session
- `BUILD_BRIEF.md`, `docs/GLI-design-report.md`, `docs/DECISIONS.md` (K1 to K94), `docs/SOURCES.md` (sections cited by line), `.planning/{REQUIREMENTS,STATE,ROADMAP}.md`, `.planning/config.json`, `.planning/research/{ARCHITECTURE,PITFALLS}.md`
- `methodology/gli-v1.0.toml`; `research/phase1/liqindex/*.py`, `research/phase1/liqio/*.py`, `research/phase1/goldens.py`, `research/phase0/{clients,recorder,parse_pboc,scrub_check}.py`, `research/phase0/series_catalog.json`, `research/phase1/pboc_history.py`
- `tests/golden/gli-v1.0/manifest.json` and the real cases; `tests/oracle/plain_oracle.py`; fixtures under `tests/fixtures/{alfred,fred,ecb,boj,nyfed,bis,pboc,terms}` and `tests/fixtures_history`
- The guard and lock tests under `research/phase{0,1,2}/tests`
- Runs in a scratch clone and scratch scripts (session scratchpad): fast suite baseline and after-change, golden/port/differential checks, SQLite store spike, trigger and REPLACE experiment, two-process WAL, flock, httpx2 behaviours, pytest marker precedence and basename collision, `uv lock`, `ruff`, `mypy`, the scrub script on several roots, `gsd-tools query package-legitimacy check`

### Secondary (MEDIUM)
- `research/notes/datapoint-routes-research.md` (FRED v1/v2, ALFRED v1 realtime parameters, citing FRED docs not re-read here)
- `.claude/CLAUDE.md` STACK table (versions, SQLite backports)

### Tertiary (LOW)
- None used as authority; training-knowledge items are in the Assumptions Log.

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH, resolved and run in a clone.
- Port, store, planner design: HIGH for the port and the store round trip (run), MEDIUM for planner edge rules (A4).
- Connectors: HIGH for recorded shapes, LOW for the FRED v1 route (not observed).
- Pitfalls: HIGH, most reproduced by run.

**Research date:** 2026-11-19
**Valid until:** about 2026-12-19 for the stack and sources (the packages published the day of research moved: pydantic, ruff); the formula and guard findings are stable until the repo changes.
