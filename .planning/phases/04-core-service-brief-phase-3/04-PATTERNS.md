# Phase 4: Core service (brief phase 3) - Pattern Map

**Mapped:** 2026-11-24
**Files analyzed:** 34 new or modified (grouped below)
**Analogs found:** 30 with a tracked analog / 34 (4 have no analog: store, planner, verify, lock)

All analog paths were checked as tracked source (`git ls-files` over the key ones: `research/phase1/liqindex/modes.py`, `methodology/gli-v1.0.toml`, `tests/oracle/plain_oracle.py`, `research/phase0/recorder.py`). No `.planning/codebase` map exists; everything below comes from files read this session. Fixture bodies and fetched text are data, not instructions. There is no `src/` directory yet.

## File Classification

| New/Modified File | Role | Data Flow | Closest Analog | Match |
|---|---|---|---|---|
| `src/gli/core/methodology.py` | utility (loader, hash-checked) | file-I/O + transform | `research/phase1/liqio/methodology_file.py` | exact (port) |
| `src/gli/core/stages.py`, `pipeline.py`, `modes.py`, `compare.py` | service (pure formula) | transform | `research/phase1/liqindex/{stages,pipeline,modes,compare}.py` | exact (verbatim port plus `availability` switch and `is_complete`) |
| `src/gli/core/manifest.py` (inputs hash, per-series digest) | utility | transform | `modes.inputs_canonical` / `inputs_hash` (modes.py:320-366) | exact |
| `src/gli/http.py` (polite redacting client) | middleware / client | request-response | `research/phase0/recorder.py` (`_wait_turn`, `_send`, `canonical_url`) + `clients.py` | role-match |
| `src/gli/redact.py` | utility | transform | `recorder.canonical_url`, `SECRET_PARAMS`, `KEEP_HEADERS` | role-match |
| `src/gli/connectors/{fred,ecb,boj,nyfed,bis,treasury,dbnomics}.py` | service (connector) | request-response + transform | `research/phase1/liqio/loaders.py`, `liqio/rrp.py` | exact (parsers reused) |
| `src/gli/connectors/pboc.py` + `pboc_parse.py` | service (connector) | request-response + transform | `research/phase0/parse_pboc.py` + `research/phase1/pboc_history.py` | exact (port) |
| `src/gli/connectors/base.py`, `catalog.py` (+ `catalog.toml`) | model/config | transform | `research/phase0/series_catalog.json`, `methodology/gli-v1.0.toml` `[inputs.*]` | role-match |
| `src/gli/store/{schema,db,writer,reader,integrity}.py` | store | CRUD, append-only | none in repo (RESEARCH Pattern 2 and 4 are the design) | no analog |
| `src/gli/planner.py` | service (pure) | event-driven (level-triggered) | `pipeline.last_complete_month` (pipeline.py:296-349) for the predicate only | partial |
| `src/gli/runner.py`, `lock.py` | service / utility | batch, cross-process lock | none; recorder `_wait_turn` for the injected-clock idea | no analog |
| `src/gli/backfill.py`, `override.py`, `canary.py` | service | batch / file-I/O | `research/phase1/goldens.py` (`read_inputs`, `replay`), `pboc_history.parse_table_any` | partial |
| `src/gli/verify.py` | service | transform + compare | `research/phase1/goldens.py::replay`, `liqindex/compare.py::compare_rows` | role-match |
| `src/gli/cli.py`, `__main__.py` | controller (CLI) | request-response | `research/phase1/goldens.py::main` (argparse), `scrub_check.py::main` (exit codes) | role-match |
| `src/gli/config.py`, `disclaimer.py` | config | transform | `research/phase2/disclaimer.toml` | role-match |
| `tests/service/conftest.py` | test support | n/a | `research/phase1/tests/conftest.py` (`repo_root`, options) | role-match |
| `tests/service/test_svc_golden_core.py` | test | transform | `research/phase1/tests/test_golden_replay.py` | exact |
| `tests/service/test_svc_guards.py` (import boundary) | test | AST scan | `research/phase1/tests/test_import_boundary.py` | exact |
| `tests/service/test_svc_http_retry.py`, `test_svc_secrets.py`, `test_svc_connector_asserts.py` | test | request-response | `research/phase0/tests/test_recorder.py` (`MockTransport`, planted key) | exact |
| `tests/service/test_svc_connectors_equiv.py`, `test_svc_pboc.py` | test | transform | `research/phase1/tests/test_history_fixtures.py`, `research/phase0/tests/test_pboc_parse.py` | role-match |
| `tests/service/test_svc_{store_append_only,verify_corruption,replay,run_idempotent,lock,planner,modes_store,alfred_backfill,offline_canary,golden_store}.py` | test | CRUD / integration | `test_golden_replay.py` damage-a-copy pattern | partial |
| `tests/fixtures_service/` (README + integrity test) | fixtures | file-I/O | `tests/fixtures/README.md` and `*.meta.json` sidecars | role-match |
| `pyproject.toml`, `uv.lock` | config | n/a | current `pyproject.toml` | exact (modify) |
| Six frozen guards + Phase 3 DECISIONS lint (modify) | test | scan | the tests themselves (below) | exact |
| `docs/DECISIONS.md` (rows K113+) | doc | n/a | K112 row, `## 2026-11-24` heading | exact |

## Pattern Assignments

### `src/gli/core/*` (service, pure transform) - port, do not rewrite

**Analog:** `research/phase1/liqindex/` (`stages.py` 331 lines, `pipeline.py` 349, `modes.py` 548, `compare.py` 87) and the pure half of `research/phase1/liqio/methodology_file.py` (406). D-06: the frozen copy and `tests/oracle` stay untouched; they are checks.

**Import boundary to keep** (`research/phase1/tests/test_import_boundary.py` 20-65): core may import only `__future__ math decimal dataclasses typing collections itertools functools datetime hashlib json numpy pandas` and itself; forbidden include `os sys pathlib io subprocess socket urllib http httpx httpx2 requests tomllib scipy statsmodels`; calls to `open` and `__import__` forbidden. Consequence: `tomllib` and file reading cannot live inside `core`; put `load_methodology` (IO) outside `core` (for example `src/gli/methodology_io.py`) and keep `validate(params)` pure inside core, exactly as RESEARCH Pattern 1 says.

**Methodology loader to port** (`methodology_file.py` 389-406):
```python
resolved = _resolve(path)
data = resolved.read_bytes()
digest = _digest(data)
if check_hash:
    stored = _stored_digest(resolved.with_name(resolved.name + ".sha256"))
    if stored != digest:
        raise ValueError(f"methodology hash mismatch: {path}")
params = tomllib.loads(data.decode("utf-8"))
validate(params, require_modes=require_modes)
return params, digest
```
`_stored_digest` (378-386) refuses a missing or malformed `.sha256`. `_REPO = Path(__file__).resolve().parents[3]` (line 52) is the research location trick; the service must resolve the path from config instead (RESEARCH Pitfall 11).

**The one allowed change** (`modes.py` 423-447): `compute_print(obs, params, *, kind, ref_period, asof, methodology_sha256)` currently does `obs_f = pseudo_real_time(obs, params, asof)` at line 447. Add `availability: "rules" | "snapshot"`; `"rules"` keeps that line (goldens), `"snapshot"` uses `obs` unfiltered. Result keys to persist: `kind, ref_period, asof_date, score, band, degraded, carried, partial, stale, fresh_weight_share, inputs_canonical, inputs_hash, variants, ...` (docstring 424-433). `_check_schedule` requires ref equal to as-of month (nowcast) or month minus one (flash).

**Completeness predicate to factor out** (`pipeline.py` 296-349): the body of `while month >= first:` (checks native months, avg-input weekday, dollar-index member latest) becomes `is_complete(obs, params, month)`; `last_complete_month` then calls it. Keep the loop semantics so the frozen test results do not move.

**Comparator to port unchanged** (`compare.py` 20-24, 49-66): `REL_TOL = 1e-9`, `ABS_TOL = 1e-12`, `BOUNDARY_TOL = 1e-9`; `close(a, b)` is `abs(a - b) <= abs_ + rel * abs(b)`, both-missing equal; `compare_rows(expected, actual, *, exact_keys, float_keys)` returns `"<key>: expected <e> got <a>"` strings. `verify` must use the same comparator.

**Inputs hash** (`modes.py` 320-366): `_consumed_ids`, `inputs_canonical(obs, params, *, kind, ref_period, asof, methodology_sha256, yardstick_month=None)`, `inputs_hash(canonical)`. Pinned by the eight golden case files; do not alter the canonical form (sorted keys, no whitespace, `repr(float(v))`, includes `asof_date`). Per-series digest rows (16 official, 22 flash and nowcast) are new code built from the same canonical lists.

---

### `src/gli/http.py` and `src/gli/redact.py` (client, request-response)

**Analog:** `research/phase0/recorder.py` (498 lines) and `research/phase0/clients.py`.

**Client construction and logger silencing** (`clients.py` 29-58):
```python
for _logger_name in ("httpx", "httpcore", "httpx2", "httpcore2"):
    logging.getLogger(_logger_name).setLevel(logging.WARNING)
...
return mod.Client(headers={"User-Agent": USER_AGENT}, timeout=timeout,
                  follow_redirects=False, transport=transport)
```
No `verify` and no `trust_env` argument is ever passed (proxy and CA bundle honoured). Generic User-Agent, no personal details. Only `httpx2` in the service (K24). RESEARCH adds a redacting filter on every handler because `httpx2` logs the full URL at INFO.

**Constants and URL redaction** (`recorder.py` 40-86):
```python
SECRET_PARAMS = {"api_key", "apikey", "access_token", "token"}
KEEP_HEADERS = ("content-type", "content-encoding", "content-length", "content-disposition",
                "last-modified", "date", "cache-control", "etag", "location", "retry-after")
RETRY_STATUS = frozenset({429, 500, 502, 503, 504})
BACKOFF_S = (2.0, 4.0)
MAX_WAIT_S = 60.0
_sleep = time.sleep
_monotonic = time.monotonic
def canonical_url(url: str) -> str:
    parts = urlsplit(str(url))
    query = [(k, v) for k, v in parse_qsl(parts.query, keep_blank_values=True)
             if k.lower() not in SECRET_PARAMS]
    netloc = parts.netloc.rpartition("@")[2]
    return urlunsplit((parts.scheme, netloc, parts.path, urlencode(query, safe=",:[]"), ""))
```
`_sleep` and `_monotonic` are module-level patch points; the service client should take them as injected constructor arguments instead (tests need a fake clock).

**Politeness** (`recorder.py` 177-187):
```python
def _wait_turn(self, url: str) -> None:
    host = _host(url)
    last = self._last_request.get(host)
    if last is not None:
        remaining = self.pause_s - (_monotonic() - last)
        if remaining > 0:
            _sleep(remaining)
    self._last_request[host] = _monotonic()
```

**Retry and error mapping** (`recorder.py` 243-347): `_is_retryable` = `TimeoutException | NetworkError | RemoteProtocolError`; `_wait_seconds(attempt, retry_after)` honours `Retry-After` seconds only, capped at `MAX_WAIT_S`, else `BACKOFF_S[min(attempt, 2) - 1]`; `_request_once` streams with `iter_bytes()` and raises `ResponseTooLarge` over `max_bytes` (5,000,000); `_send` catches `Exception` and raises `FetchError(f"{type(exc).__name__} for {shown}") from None` so no exception text and no request URL escapes. Copy this shape; replace the recorder's evidence record with a `source_fetch` row. Do not call `raise_for_status()` or log `str(exc)` (RESEARCH Pitfall 4).

---

### `src/gli/connectors/{fred,ecb,boj,nyfed}.py` (connector, request-response + transform)

**Analog:** `research/phase1/liqio/loaders.py` (185 lines, stdlib, fail-closed) and `research/phase1/liqio/rrp.py`.

**Pattern** (`loaders.py` 1-60): each parser raises `ValueError` on shape mismatch, keeps values as publisher text, validates with `_number` (Decimal, finite), and returns plain rows:
```python
def parse_fredgraph(text, series_id, *, monthly=False):
    """... Returns (rows, skipped): rows is [(date, value_text)] ... monthly dates YYYY-MM-01 become YYYY-MM"""
def parse_ecb_csv(text): ...        # ECB_COLUMNS = TIME_PERIOD, OBS_VALUE, OBS_STATUS, UNIT, UNIT_MULT, CURRENCY
def ecb_week_to_friday(time_period): ...
def parse_boj_csv(text): ...        # fails closed on NEXTPOSITION not empty
def parse_nyfed_operations(raw): ...# json repo.operations
```
`rrp.py`: `overnight_reverse_repo(ops)`, `stock_on(ops, day)`, `wednesday_stocks(ops, start, end)`. RESEARCH evidence: these reproduce the golden inputs with zero differences (BOJ M2 differs only in the 3 `definition_step` months). Wrap, do not rewrite; add the unit-label assert, static band and ratio-to-recent guard in `base.py`. A connector must `try/except` on its own (failure isolation) and write `source_fetch` with `parse_ok=0` on quarantine.

**ALFRED/FRED** has no recorded v1 JSON analog (assumption A1). Parse the recorded `alfredgraph.csv` and `downloaddata` matrix (fixtures `tests/fixtures/alfred/*`, sidecar example `downloaddata_dexcaus.meta.json` with `sha256`, `status`, `url`, `body_encoding: "decoded"`); build synthetic v1 fixtures from them into `tests/fixtures_service/`.

---

### `src/gli/connectors/pboc.py` / `pboc_parse.py` (connector, request-response + transform)

**Analog:** `research/phase0/parse_pboc.py` (246 lines) and `research/phase1/pboc_history.py`.

**Allow-list** (`parse_pboc.py` 22-23, 236-246):
```python
ALLOWED_HOST = "www.pbc.gov.cn"
ALLOWED_PREFIXES = ("/diaochatongjisi/", "/en/3688247/")
def allowed_pbc_url(url: str) -> bool:
    parts = urlsplit(url)
    return (parts.scheme == "https" and parts.hostname == ALLOWED_HOST
            and parts.port in (None, 443) and not parts.username
            and parts.path.startswith(ALLOWED_PREFIXES) and ".." not in parts.path)
```
Decoding is `raw.decode("gb18030")` (`decode_attachment`, line 26); never trust the declared charset. Row parsing is label-based: `parse_table`, `total_assets`, `money_supply_m2`, `extract_links`; the history module adds `parse_table_any` (77), `total_assets_row` (115), `m2_row` (128), `is_missing(status, body)` (199: 404 or no table means missing, never zero), `to_https` (174), `find_year_buckets` (210), `find_money_banking_listing` (220), `find_tables` (276). `override.py` re-enters `parse_table_any` with `origin='manual'`. Follow links only from index, year and listing pages; never construct dated paths. Keep the BIS x10 chain for 2002-12 and 2009-01 to 2014-12 (K41, K100).

---

### `src/gli/cli.py` (controller, request-response)

**Analog:** `research/phase1/goldens.py::main` (line 504) and `research/phase0/scrub_check.py::main` (189-230) for argparse and documented exit codes (`0` clean, `1` finding, `2` usage). Stack rule: stdlib `argparse` subparsers, each verb calls one library function; `--db` or `GLI_DB`, `--json`. RESEARCH proposes exit codes 0 ok, 1 fault or verify mismatch, 2 connector failures, 4 busy. Output of `latest` always carries `origin`, `vintage_basis` and the standing line read from one constant (copy from `research/phase2/disclaimer.toml`: `standing = "The index has not been shown to forecast returns."`, `in_force = "standing"`). Console script: `[project.scripts] gli = "gli.cli:main"`.

---

### `src/gli/verify.py` (service, transform + compare)

**Analog:** `research/phase1/goldens.py::replay` (468) with its `_compare_json` (345) and `compare.compare_rows`. Contract is in RESEARCH section 4: one JSON object per mismatch with `print_id, kind, ref_period, field, expected, got`, exit 1. Exact fields (manifest): `band, band_w45_35_20, band_equal, display, official, weight_sensitive, mad_zero1, mad_zero2, mad_zero3, mad_zeroC, degraded, carried, partial, stale, inputs_hash`; floats under `rel 1e-9, abs 1e-12, display_boundary 1e-09`.

---

### Store, planner, runner, lock (no analog)

No existing code stores, schedules or locks. Use the designs in 04-RESEARCH.md rather than inventing: snapshot query (Pattern 2, `ROW_NUMBER() OVER (PARTITION BY series_id, obs_date ORDER BY known_at DESC, obs_id DESC)`), append-only DDL with three triggers per table plus `PRAGMA recursive_triggers=ON` (Pattern 4), `fcntl.flock(fd, LOCK_EX | LOCK_NB)` with `BlockingIOError` mapped to exit 4, and the planner status table (nowcast, flash, preliminary, final, `live_from_period` guard, `zoneinfo` America/New_York Monday 08:25). Writer pre-checks existence and never emits `OR REPLACE` or `OR IGNORE` (the guard trigger blocks IGNORE). Only SQLite features from 3.37 or older.

---

### `tests/service/*` (tests)

**Basename rule:** pytest imports by basename without packages and `find_duplicate_test_basenames` enforces uniqueness; prefix every file `test_svc_`. The directory must not be called `gli` (K36 guards flag any directory named `gli` or file `gli.py` under `research`, `tests`, `methodology`).

**Golden replay pattern** (`research/phase1/tests/test_golden_replay.py` 17-70): module-scoped `params` fixture from `load_methodology()`, assert replay returns `[]`, plus a non-vacuity test that copies the tier to `tmp_path`, edits one value by `1e-6`, and asserts exactly one problem named `"2014-06 score: expected ..."`. Apply the same shape to `src/gli.core` over `tests/golden/gli-v1.0/{hand,synthetic,real,cases}` and for the corruption tests in `test_svc_verify_corruption.py` (corrupt a copy, assert named failure, also assert tolerance still passes inside 1e-12).

**Import-boundary test** (`test_import_boundary.py` 46-80): copy the function `forbidden_imports(paths)` (AST walk over `Import` and `ImportFrom`, relative imports skipped, `FORBIDDEN_CALLS = {"open", "__import__"}`), point it at `src/gli/core`, and keep planted-module tests so the check is shown failing.

**HTTP tests** (`research/phase0/tests/test_recorder.py` 20-50): `mod.MockTransport(lambda request: ...)` answering through a script, `ok(mod, content=b"a,b\n1,2\n", status=200, headers=None)` helper returning `mod.Response(status, content=content, headers=...)`, a `sleeps` fixture (`pytestmark = pytest.mark.usefixtures("sleeps")`) that patches `_sleep`, `pause_s=0.0`, and a planted secret `FAKE_KEY = "k3y9" * 8  # 32 lower-case alphanumeric characters, built at runtime`, with `all_text(base)` scanning every file under a root for the key. Reuse for the sentinel-key test (logs, DB, exceptions, stored fetch rows). Use only `httpx2` here.

**conftest** (`research/phase1/tests/conftest.py`): `repo_root` session fixture from `pytestconfig.rootpath`. Do not register `--families`, `--history-families` or `--returns-families` (owned by existing conftests). Add fake clock and fixture-transport fixtures here; the transport maps a canonical sidecar URL to body, status and content type from `*.meta.json`.

**Fixtures** `tests/fixtures_service/`: synthetic only, never under `tests/fixtures/` (Phase 0 integrity and call-log lints). Sidecar keys to mimic: `body_encoding, bytes, client, ext, family, fetched_utc, headers, http_version, method, name, sha256, status, url, wire_content_encoding`. Pass the directory to `scrub_check.py` explicitly.

---

### `pyproject.toml` (modify)

**Current** (the whole file): `name = "gli-phase0-research"`, `dependencies = []`, `[dependency-groups] research = [...]` with exact pins, `[tool.uv] package = false` and `constraint-dependencies = ["narwhals<2.29"]`, `[tool.pytest.ini_options]`:
```toml
testpaths = ["research/phase0/tests", "research/phase1/tests", "research/phase2/tests"]
pythonpath = ["research/phase0", "research/phase1", "research/phase2", "tests/oracle"]
markers = ["slow: ..."]
```
Change per RESEARCH "Installation": name `gli`, runtime `httpx2==2.16.2`, `numpy==2.5.5`, `pandas==3.1.1`, `pydantic>=2.12,<3`, `tzdata`; `[project.scripts]`; `uv_build>=0.11,<0.12`; remove `package = false`; append `tests/service` to `testpaths` and `src` to `pythonpath`; add a `canary` marker. Keep the research group and `constraint-dependencies`.

---

### Frozen guards to amend (each needs a K113+ row)

| Test | Current assertion to change |
|---|---|
| `research/phase0/tests/test_naming.py:57` `test_no_service_package_directory` | `assert not (repo_root / "src" / "gli").exists(), "D-08: no src/gli in this phase"` |
| `research/phase1/tests/test_formula_tracer.py:103` (same name) | `assert not (repo_root / "src" / "gli").exists()` (also the `research/phase1/gli` check, which stays) |
| `research/phase1/tests/test_guards_phase1.py::find_gli_package` (K36) | first line flags `src/gli`; the loop over `K36_ROOTS` flags directories named `gli` and files `gli.py` (keep that loop) |
| `research/phase2/tests/test_guards_phase3.py::find_gli_phase3` (224-237) | flags `src/gli` and any `.py` matching `_GLI_IMPORT_RE` under `GLI_ROOTS` |
| `research/phase1/tests/test_lock_diff.py` | `BASELINE` holds `"gli-phase0-research": "0.0.0"`; lock must gain exactly pydantic, pydantic-core, annotated-types, typing-inspection plus the `gli` rename |
| `research/phase2/tests/test_stack_phase3.py:67` | `assert data["project"]["dependencies"] == []` |
| `research/phase2/tests/test_decisions_phase3.py` | `EVIDENCE_PATH` regex allows only `research/phase2|phase1|phase0|tests/fixtures_returns|tests/golden|methodology`; it reads rows to end of file, so scope it to the next `## ` heading (as K83 did for earlier lints) and add a Phase 4 lint that also accepts `src/gli`, `tests/service`, `tests/fixtures_service`, `pyproject.toml` |

Edit minimally and keep each check's intent (as K109 did).

---

### `docs/DECISIONS.md` (modify)

**Analog:** the K112 row under `## 2026-11-24 — Gate G3 answered (brief phase 2 closed)`. Rows are `| K<n> | **Bold label.** text | reason cell ending "Evidence: <paths>." |` with exactly three cells, numbering continues without gaps (next K113), owner items start `Open (owner, ...)`. Add a new dated `## ... — GSD Phase 4 (brief phase 3) ...` heading before the first new row. Rows needed: package and dependency change (D-05, D-06, K36 lifted), the six guard amendments, availability switch (finding 3), 16/22 digest rows versus "about 12", backfill reading of D7 (D-01), `live_from`, key-free fredgraph route (open question 4).

## Shared Patterns

### Secret handling (RO-3)
**Source:** `research/phase0/recorder.py` 40-86 and `research/phase0/scrub_check.py` (patterns `token32`, `api_key_eq` = bytes `api_key=`, `bearer` = bytes `Bearer `; output prints `HIT <path> offset=<n> pattern=<name>`, never the match).
**Apply to:** `http.py`, all connectors, runner logging, stored `source_fetch` rows. Build the key as a dict param (`params={"api_key": key}`), never an f-string; scan `src/gli` with `scrub_check.py --tokens-only`; scan fixtures and stored records with all three patterns; allowlist entries only for fixture bodies, never for source.

### Fail-closed parsing
**Source:** `research/phase1/liqio/loaders.py` (every parser raises `ValueError`).
**Apply to:** every connector. A failing parse or assertion stores the raw payload with `parse_ok=0`, inserts no observations, and does not stop other connectors.

### Hash-pinned frozen files
**Source:** `methodology_file.py` `load_methodology` (refuse on mismatch).
**Apply to:** methodology load at open and again from the stored `methodology` table body.

### Injected clock and sleep
**Source:** `recorder._sleep` / `_monotonic` patch points and the `sleeps` fixture in `test_recorder.py`.
**Apply to:** `http.py`, planner, runner, lock-timeouts (fake clock tests across both DST changes).

### Naming and DECISIONS discipline
No "DXY" or "USDX" anywhere in `src/gli` (extend `research/phase0/tests/test_naming.py` roots to `src`; it builds the forbidden words from halves, `_strip_urls` before scanning). Use "synthetic dollar index".

## No Analog Found

| File | Role | Data Flow | Reason |
|---|---|---|---|
| `src/gli/store/*` | store | append-only CRUD | No SQLite code exists; use RESEARCH Patterns 2 and 4 |
| `src/gli/planner.py` | service | level-triggered | Only the completeness loop in `pipeline.py` is reusable |
| `src/gli/runner.py`, `lock.py` | service/utility | batch, flock | None; RESEARCH "Single-run lock" snippet |
| `src/gli/verify.py` schema and trigger integrity check | service | transform | Only the comparator and golden replay structure exist |
| FRED v1 realtime-range parser | connector | request-response | No recorded v1 response (assumption A1); synthetic fixtures only |

## Metadata

**Analog search scope:** `research/phase0`, `research/phase1` (liqindex, liqio, goldens, tests, pboc_history), `research/phase2/tests`, `tests/oracle`, `tests/fixtures/alfred` sidecar, `pyproject.toml`, `docs/DECISIONS.md`.
**Files read or sampled:** about 25 (excerpts at the line ranges cited).
**Pattern extraction date:** 2026-11-24
