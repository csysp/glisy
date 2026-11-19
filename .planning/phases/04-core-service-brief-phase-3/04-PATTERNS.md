# Phase 4: Core service (brief phase 3) - Pattern Map

**Mapped:** 2026-11-19
**Files analyzed:** 52 (new or modified, grouped where a family shares one analog)
**Analogs found:** 49 / 52 (3 with no in-repo analog, listed at the end)

All analog paths below were checked as git-tracked source (`git ls-files` listing of `research/`, `tests/`, `docs/`, `pyproject.toml`, `uv.lock`). There are no gitignored mirrors involved. `src/` has no tracked files yet.

## File Classification

| New/Modified File | Role | Data Flow | Closest Analog | Match |
|---|---|---|---|---|
| `src/gli/core/{stages,pipeline,modes,compare}.py` | utility (pure formula) | transform | `research/phase1/liqindex/{stages,pipeline,modes,compare}.py` | exact (verbatim copy) |
| `src/gli/core/methodology.py` | utility (loader) | file-I/O | `research/phase1/liqio/methodology_file.py` | exact (port) |
| `src/gli/core/calendar.py` | utility | transform | `research/phase1/liqindex/modes.py` (`published_on`, `_check_schedule`) | partial |
| `src/gli/connectors/base.py` (client wrapper, backoff, redaction, size cap) | service | request-response | `research/phase0/recorder.py` + `clients.py` | role-match |
| `src/gli/connectors/{fred,alfred,ecb,boj,nyfed,bis}.py` | connector | request-response | `research/phase1/liqio/loaders.py`, `rrp.py` (parsers) + `clients.py`/`recorder.py` (request shape) | role-match |
| `src/gli/connectors/pboc.py` | connector | request-response + parse | `research/phase0/parse_pboc.py` | exact (re-implement) |
| `src/gli/connectors/catalog.py` (+ packaged catalog json) | config | file-I/O | `research/phase0/series_catalog.json` | exact |
| `src/gli/store/{schema.sql,db.py,writer.py,snapshot.py}` | store | CRUD, append-only | none in repo (design in RESEARCH Section 3) | no analog |
| `src/gli/planner.py` | service | batch | `research/phase1/liqindex/pipeline.py` (`last_complete_month`, lines 296-349) | role-match |
| `src/gli/runner.py`, `verify.py`, `backfill.py` | service | batch | `research/phase1/goldens.py` (`replay`, `_compare_json`) for verify; none for runner | partial |
| `src/gli/config.py`, `secrets.py`, `logging.py` | config | request-response | `research/phase0/clients.py` (logger hold, UA) + `recorder.py` (`SECRET_PARAMS`, `canonical_url`) | role-match |
| `src/gli/cli.py` | controller (argparse) | request-response | `research/phase0/scrub_check.py` `main()` (argparse, exit codes) | role-match |
| `tests/service/conftest.py` | test config | n/a | `research/phase0/tests/conftest.py`, `research/phase1/tests/conftest.py` | exact |
| `tests/service/svc_fixtures.py` (MockTransport harness) | test util | request-response | `research/phase0/tests/test_recorder.py` (`make_recorder`, `ok`) | role-match |
| `tests/service/test_svc_goldens.py`, `test_svc_core_diff.py`, `test_svc_oracle.py` | test | golden compare | `research/phase1/tests/test_golden_replay.py`, `test_oracle_agreement.py` | exact |
| `tests/service/test_svc_import_boundary.py` | test | AST scan | `research/phase1/tests/test_import_boundary.py` | exact |
| `tests/service/test_svc_pboc.py`, `test_svc_connectors_*.py` | test | parse recorded bytes | `research/phase0/tests/test_pboc_parse.py` | exact |
| `tests/service/test_svc_retry.py`, `_isolation.py`, `_secrets.py`, `_bands.py` | test | MockTransport | `research/phase0/tests/test_recorder.py` | role-match |
| `tests/service/test_svc_store.py`, `_verify.py`, `_run.py`, `_planner.py`, `_replay.py`, `_backfill.py` | test | integration | `research/phase1/tests/test_golden_replay.py` (planted damage) | partial |
| `tests/service/test_svc_naming.py` (names from halves) | test | file scan | `research/phase0/tests/test_naming.py` | exact |
| `tests/service/test_svc_canary_gate.py` | test | meta | none (RESEARCH Section 7) | no analog |
| `tests/fixtures_service/**` + README | fixture | n/a | `tests/fixtures/README.md`, `tests/fixtures_history/README.md`, `tests/fixtures/alfred/*.meta.json` | exact format |
| `pyproject.toml` | config | n/a | current `pyproject.toml` | modify |
| 8 guard-test edits | test | n/a | the tests themselves | modify |
| `docs/DECISIONS.md` (new rows from K95) | doc | n/a | `research/phase2/tests/test_decisions_phase3.py` lint conventions | exact |
| `research/phase0/scrub_allowlist*`, scrub default paths | config | n/a | `research/phase0/scrub_check.py` | see "Scrub" below |

## Critical repo conventions (read before any plan)

### How tests locate the repo root and fixtures
Every research test uses a session fixture returning pytest's rootpath, never `__file__` arithmetic (except the AST boundary test). Copy this into `tests/service/conftest.py` (it must define its own `repo_root`; research conftests are per-directory, so no clash):

`research/phase0/tests/conftest.py` lines 72-74:
```python
@pytest.fixture(scope="session")
def repo_root(pytestconfig):
    return pytestconfig.rootpath
```
Fixture bodies are then read as `(repo_root / "tests/fixtures/pboc" / name).read_bytes()` (`research/phase0/tests/test_pboc_parse.py` lines 22-35, `FIXTURES = "tests/fixtures/pboc"`, `_raw(repo_root, name)`). Evidence files are loaded with `recorder.load_evidence("pboc", root=root / "research" / "phase0" / "evidence")`.

Registering options: `--families` is owned by phase0 conftest, `--history-families` by phase1 conftest; the phase1 conftest comment says a duplicate registration breaks a whole-suite run. The service conftest must register only new things (the canary option, if any) and must not re-register those two. Test basenames must be unique repo-wide (RESEARCH Section 6: collision when `test_naming.py` was duplicated) so use the `test_svc_` prefix. Research modules (`recorder`, `parse_pboc`, `liqindex`, `liqio`, `goldens`, `plain_oracle`) import by bare name because `pyproject.toml` `pythonpath` lists `research/phase0`, `research/phase1`, `research/phase2`, `tests/oracle`; the service differential test may import `liqindex` that way (tests only, never from `src`).

### Fixture sidecar format (frozen; reuse for `tests/fixtures_service`)
Layout: `tests/fixtures/<family>/<name>.<ext>` plus `<name>.meta.json` (`tests/fixtures/README.md`). 17 sidecar keys, exactly (`research/phase0/tests/test_fixtures_integrity.py` lines 17-35): `family, name, ext, url, method, request_form_keys, status, http_version, headers, wire_content_encoding, body_encoding, fetched_utc, sha256, bytes, client, body_withheld, withheld_reason`. Real example `tests/fixtures/alfred/vintage_walcl_20200109.meta.json`: `"body_encoding": "decoded"`, `"url": "https://alfred.stlouisfed.org/graph/alfredgraph.csv?id=WALCL&cosd=2019-12-01&coed=2020-01-31&vintage_date=2020-01-09"` (canonical, no key), `"headers"` limited to the whitelist, `"wire_content_encoding": null`, `"sha256"` and `"bytes"` describe the body file, `"fetched_utc": "2026-11-17T14:06:29Z"`.

Rules a MockTransport harness must honour (README + RESEARCH Pitfall 6): the body is DECODED `response.content`; replay without the `content-encoding` and `content-length` headers; key the lookup on `(method, canonical_url)`. `recorder.canonical_url` (lines 71-85 of `recorder.py`) is the normaliser to copy: drops `SECRET_PARAMS = {"api_key","apikey","access_token","token"}`, userinfo and fragment, `urlencode(query, safe=",:[]")`.

`tests/fixtures_service` is a NEW root. Do not add files to `tests/fixtures` or `tests/fixtures_history`: their frozen tests enumerate every sidecar against the call log (`test_fixtures_integrity.py` lines 61, 115, 161: strays other than `README.md` fail; `test_history_fixtures.py` lines 86, 140, 198 likewise). Sidecars that are synthetic must not claim to be recordings (RESEARCH Section 7); give the root its own README and a test of its own, modelled on `tests/fixtures_history/README.md` ("Same format as tests/fixtures", "Why this root is separate (K39)").

### How the scrub check scans the tree (so new files do not trip it)
`research/phase0/scrub_check.py`:
- Three byte patterns (lines 78-82): `token32 = (?<![a-z0-9])[a-z0-9]{32}(?![a-z0-9])`, `api_key=`, `Bearer ` (capital B plus space). `--tokens-only` checks only token32.
- A default run (no args) scans only `DEFAULT_PATHS` (lines 84-100): `tests/fixtures`, `research/phase0/evidence`, `tests/fixtures_history`, `research/phase1/{evidence,inputs,results,notebooks}`, `tests/golden`, `methodology`, `tests/fixtures_returns`, `research/phase2/{evidence,inputs,results,notebooks,protocol_sims}`. `src/`, `tests/service/` and `tests/fixtures_service/` are NOT in the default scan. To cover `tests/fixtures_service`, either add it to `DEFAULT_PATHS` (an edit of a research file; check `research/phase0/tests/test_scrub_check.py` first, it may pin the tuple) or pass explicit paths in the workflow test command (`scrub_check.py tests/fixtures_service`), which the script supports (`paths` argument, exit 2 on a missing path).
- Allowlists are only honoured for fixture BODIES under `tests/fixtures/<family>/` (phase0 dir), `tests/fixtures_history/<family>/` (phase1 dir), `tests/fixtures_returns/<family>/` (phase2 dir); entries are `path<TAB>pattern<TAB>sha256 of matched bytes<TAB>reason`; `.meta.json` entries are rejected (`read_allowlist` lines 176-182). So a new root `tests/fixtures_service` has no allowlist path: any publisher-authored 32-char token or the words `api_key=` / `Bearer ` in a new fixture body would be an unallowlisted HIT unless the script is extended. Keep synthetic fixtures free of 32-char lowercase alphanumeric runs (a 64-hex SHA-256 does not match because of the lookarounds).
- Consequence for `src`: a `Bearer ` header string or `api_key=` text in `src/gli` is a HIT if `src` is ever scanned with all patterns (RESEARCH Section 7: scan `src` with the sentinel test, not the pattern scan; prose roots with `--tokens-only`). Build the test strings from halves in tests, as `test_recorder.py` does (`FAKE_KEY = "k3y9" * 8`, "built at runtime so no 32-character token sits in this source file").

### Guards that scan the tree
- K36 guard (`research/phase1/tests/test_guards_phase1.py` lines 26, 114-121; same in `research/phase2/tests/test_guards_phase3.py` lines 222-230): walks `research`, `tests`, `methodology` for a directory named `gli` or a file `gli.py`, plus `src/gli`. So no `tests/**/gli` directory or `gli.py`; `tests/service` is fine. The `src/gli` line is what must be removed (guard edits 3 and 4). The planted tests (`test_guards_phase1.py` lines 257-264, `test_guards_phase3.py` line 454) assert `"src/gli" in find_gli_package(tmp_path)` for a planted `src/gli`; when `src/gli` is dropped from the finder those planted assertions must be dropped or changed in the same edit, or they fail.
- Naming guards (D8): `find_forbidden_names` scans names under `tests/fixtures_history`, `tests/golden` and text under `research/phase1`, `methodology`, `tests/golden`, `tests/oracle` plus two files (lines 66-68). Phase 0 `test_naming.py` scans `research/phase0`, `pyproject.toml`, `tests/fixtures/README.md`, `docs/SOURCES.md`. None scans `src` or `tests/service`, so a new service naming test is required (CLAUDE.md). The forbidden words are built from halves: `FORBIDDEN = ("DX" + "Y", "US" + "DX")` with URLs stripped by regex first. Copy that exactly; never type either name, in `src`, tests, DECISIONS rows, or this file.
- Equity-id guard (`find_returns_data`): `CODE_SCAN_ROOTS = ("research/phase1", "methodology")`, series ids in `tests/golden/**/inputs.csv` must be in `ALLOWED_SERIES` (lines 28-60). New service code is outside that scan but should not introduce the equity ids anyway.
- Oracle guard: `tests/oracle/*.py` must import stdlib only; `research/phase1/liqindex` must not import the oracle (`test_oracle_guards.py` lines 29-30, 69-95). `pyproject.toml` `pythonpath` includes `tests/oracle`, so `import plain_oracle` works from service tests.
- Wheel/archive guard: no `.whl`/`.egg` anywhere in the repo (`test_china_evidence.py` ~line 150). `uv_build` output must not be committed.

### DECISIONS.md lint conventions (for the new rows from K95)
Heading already exists at `docs/DECISIONS.md` line 134: `## 2026-11-19 — GSD Phase 4 (brief phase 3) core service`, text "Rows continue the numbering from K94. The Phase 3 lint stops at this heading." Table header `| # | Decision | Reason |`; last row is K94 (line 140). Row grammar from the existing lints (`research/phase0/tests/test_decisions_md.py` lines 22, 51-60; `research/phase2/tests/test_decisions_phase3.py` lines 40-85):
- Row line matches `^\| (K\d+) \| ` and ends with ` |`; `cells = line[2:-2].split(" | ")` must give exactly three non-empty cells. A literal ` | ` inside a cell breaks the split; use no pipes in prose.
- Ids continue consecutively with no gaps (K95, K96, ...).
- Each Reason cell cites evidence that exists: Phase 1 lint wants `SOURCES.md` or a `tests/fixtures/...` path that exists; Phase 3 lint accepts `research/phase2|phase1|phase0/...`, `tests/fixtures_returns`, `tests/golden`, `methodology/` paths or `docs/VALIDATION.md § <heading>`. Those lints stop at their own section ends, so Phase 4 rows are not bound by them; a new `tests/service/test_svc_decisions_phase4.py` modelled on `test_decisions_phase3.py` should: pin the SHA-256 of the whole file text above the Phase 4 heading (frozen-above pattern, `ABOVE_HEADING_SHA256`, line 43-45), require consecutive ids from K95 (`FIRST_NEW_ROW = 70` pattern), three cells, and path-based evidence that exists. NOTE: the Phase 3 lint's `_split` takes text from its heading up to the next `^## `, which is the Phase 4 heading, so adding rows under the Phase 4 heading does not disturb it. But the Phase 3 test pins the hash of text ABOVE ITS OWN heading (K1-K69), not the whole file, so appending is safe.
- Open owner items start the Decision cell with `**Open (owner, G4)` style markers; decided rows `**Decided (owner, ...)`; deviations `**Deviation: ...`; records `**Record (...)`. Do not edit any existing row (owner-decided rows are pinned by SHA in `test_decisions_md.py` lines 177-187).
- A Phase 4 doc-lint must be careful with the K70 precedent for guard edits: record the 8 guard edits and the `pyproject.toml` rename as ONE row (D-22).

## Pattern Assignments

### `src/gli/core/{stages,pipeline,modes,compare}.py` (utility, transform)

**Analog:** `research/phase1/liqindex/{stages.py (331 lines), pipeline.py (349), modes.py (548), compare.py (87)}`, plus `__init__.py` (12 lines). Verbatim copy; RESEARCH Section 4 proved 0 mismatching golden rows and `DataFrame.equals` against the research frame. All imports are relative, so no edit is needed. Only permitted change: a `NotComputable(ValueError)` subclass raised at the `ValueError` sites that mean "not computable now" (`modes.py` lines 163, 177, 196, 199, 286, 371-375, 419, 438, 453, 473, 482, 486). Do not change any numeric.

**Constants to preserve** (from RESEARCH, verified): `compare.REL_TOL = 1e-9`, `ABS_TOL = 1e-12`, `BOUNDARY_TOL = 1e-9`; `modes.KINDS = ("official", "flash", "nowcast")`; `modes.LABEL = "pseudo-real-time, current vintage"`.

**Import-boundary test to copy** (`research/phase1/tests/test_import_boundary.py` lines 14-60): `LIQINDEX = Path(__file__).resolve().parents[1] / "liqindex"`; `ALLOWED = {__future__, math, decimal, dataclasses, typing, collections, itertools, functools, datetime, hashlib, json, numpy, pandas, liqindex}`; `FORBIDDEN` includes `os, sys, pathlib, io, subprocess, socket, urllib, http, httpx, httpx2, requests, recorder, clients, parse_pboc, pboc_history, liqio, tomllib, nbclient, scipy, statsmodels`; `FORBIDDEN_CALLS = {"open", "__import__"}`. Service version: replace `liqindex` by `gli` (own package), add the research helper names plus `liqindex`, and exempt `core/methodology.py` (tomllib, pathlib) and `core/calendar.py` (zoneinfo). The test runs the function on the real package and on planted modules ("shown to fail when it should").

**Typing:** research code is untyped (RESEARCH: 135 mypy `--strict` errors); mypy overrides `ignore_errors = true` for `gli.core.stages|pipeline|modes|compare`, ruff per-file ignore (one finding, `value != value` in `stages.py`).

### `src/gli/core/methodology.py` (utility, file-I/O)

**Analog:** `research/phase1/liqio/methodology_file.py` (406 lines). Public surface: `sha256_of(path)` (line 57), `validate(params, *, require_modes=True)` (line 160), `_stored_digest(hash_path)` (378), `load_methodology(path=METHODOLOGY_PATH, *, check_hash=True, require_modes=True)` (389). Imports at lines 18-24: `hashlib, math, re, tomllib, pathlib.Path`. Loader returns a tuple whose `[0]` is params (`load_methodology()[0]` in `test_golden_replay.py` line 24 and `test_oracle_agreement.py`). The hand tier needs a load without the `.sha256` sidecar check: `check_hash=False` plus `require_modes=False` already exist, keep them. Frozen file: `methodology/gli-v1.0.toml` with `methodology/gli-v1.0.toml.sha256` (digest `829b5693...`). Never edit either.

### `src/gli/core/calendar.py` (utility, transform)

**Analog:** `research/phase1/liqindex/modes.py` `published_on` (publication rules at lines ~90-134, errors `unknown publication rule`) and `_check_schedule` (lines 371-375). No in-repo `zoneinfo` code exists (grep not found in research); this is partial. Use RESEARCH Section 2 table for the print keys and the first-Monday / 08:25 `America/New_York` rules. Pure functions taking `now`; no clock reads.

### `src/gli/connectors/base.py` (service, request-response)

**Analog:** `research/phase0/recorder.py` and `research/phase0/clients.py`.

**Client factory** (`clients.py` lines 25-52): generic UA, `follow_redirects=False`, loggers held at WARNING, no `verify`/`trust_env` argument, injectable transport:
```python
USER_AGENT = "gli-research-smoke/0.1 (public statistics smoke test)"
for _logger_name in ("httpx", "httpcore", "httpx2", "httpcore2"):
    logging.getLogger(_logger_name).setLevel(logging.WARNING)

def make_client(name: str, *, transport=None, timeout: float = 60.0):
    mod = _module(name)
    return mod.Client(headers={"User-Agent": USER_AGENT}, timeout=timeout,
                      follow_redirects=False, transport=transport)
```
Service: `httpx2` only, new UA string (no personal details), `HTTPTransport(retries=0)`.

**Retry/backoff constants** (`recorder.py` lines 56-58): `RETRY_STATUS = frozenset({429, 500, 502, 503, 504})`, `BACKOFF_S = (2.0, 4.0)`, `MAX_WAIT_S = 60.0`. Wait computation (lines 263-271): numeric `Retry-After` honoured and capped at 60 s; an HTTP-date is NOT honoured in the recorder ("an HTTP-date form is not honoured; fall back to backoff"); the service decision D-12 says honour both (assumption A5), so extend, with jitter.

**Size-capped streaming read** (`recorder.py` lines 273-291): `client.stream(...)`, `iter_bytes()`, raise on `total > max_bytes` (recorder default `5_000_000`; NY Fed full history is 6,758,962 bytes so the service cap is about 32 MB).

**Retry classification** (lines 330-347): retry on retryable status or timeout/network/remote-protocol errors up to `max_attempts=3`; failure statuses are returned, not raised; error messages carry only the canonical URL (`raise FetchError(f"{type(exc).__name__} for {shown}") from None`, line 341). Copy the `from None` and "type name plus redacted URL" form. Do NOT use `raise_for_status()` (httpx2 puts the full URL, key included, into the message).

**Per-host politeness** (lines 177-185): `_wait_turn` with `pause_s=2.0` per host using injectable `_sleep` and `_monotonic` module globals; tests monkeypatch `_sleep` (see `sleeps` fixture below). Copy the injectable-global approach so retry tests never wait.

**Redaction** (`recorder.py` lines 38, 71-85): `SECRET_PARAMS`, `canonical_url`. Use for `fetch.url_redacted`.

### `src/gli/connectors/{fred,alfred,ecb,boj,nyfed,bis}.py` (connector, request-response)

**Analog for parsing:** `research/phase1/liqio/loaders.py` (imports `csv, datetime as dt, io, json, re, Decimal`): `parse_nyfed_operations(raw)` line 38, `parse_fredgraph(text, series_id, *, monthly=False)` line 53 (empty field = missing), `parse_ecb_csv(text)` 84, `ecb_week_to_friday(time_period)` 104, `parse_boj_csv(text)` 115; and `research/phase1/liqio/rrp.py` (`overnight_reverse_repo`, `stock_on`, `wednesday_stocks`, `opday_totals`). Port as pure functions of bytes/text that fail closed with `ValueError` on shape change; values stay as published text then `Decimal`.

**Analog for request shapes:** RESEARCH Section 5 table and the recorded sidecars (`tests/fixtures/alfred/vintage_walcl_20200109.*`, `tests/fixtures/fred/fredgraph_walcl_current.csv`, `tests/fixtures/fred/v1_observations_no_key.json`, `tests/fixtures_history/nyfed/rp_results_2003_onward.meta.json`). Also read `research/phase0/probe_fred.py`, `probe_ecb.py`, `probe_boj.py` for the exact working URLs and params (not read in detail by this mapping; consult before writing each connector). Series ids, units and bands come from `research/phase0/series_catalog.json` (D-14), not from memory.

**Band policy:** NOT the catalog's `plausibility_band_rule` bands as they stand (RESEARCH Section 5: they reject 170 of 286 China M2 months). Full-history level bands, increments-only step band, unit metadata checks, ON RRP cross-check.

### `src/gli/connectors/pboc.py` (connector, request-response + HTML parse)

**Analog:** `research/phase0/parse_pboc.py` (246 lines), re-implemented, fail-closed. Key excerpts:

Decode (lines 26-28): `return raw.decode("gb18030")`; never `response.text`.

Row parser (lines 50-112): `HTMLParser` subclass `_RowParser` with `convert_charrefs=False`, collects td/th per tr, `_clean` collapses NBSP and whitespace (line 46-47).

Fail-closed table parse (lines 122-151):
```python
header_index = None
for index, row in enumerate(rows):
    if _first_nonempty(row).startswith("项目"):
        header_index = index; break
if header_index is None:
    raise ValueError("no header row (first cell starting with 项目)")
periods = [c for c in rows[header_index] if PERIOD_RE.match(c)]   # PERIOD_RE = ^\d{4}\.\d{2}$
...
if not unit_text:
    raise ValueError("no unit row (a row containing Unit or 单位)")
```
Row extractors: `total_assets(table)` matches `"Total Assets" in cell` (165-171); `money_supply_m2(table)` matches label starting `货币和准货币` and requires the next row to contain `Money & Quasi-money` else raises (174-186); `_values_for` maps cells after the label to header periods, blank to `None` (154-162); `latest_period`.

Link discovery and allowlist (lines 200-246): `extract_links(html_text, base_url)` skipping `javascript:`/`mailto:`/`#`; `allowed_pbc_url(url)`:
```python
return (parts.scheme == "https" and parts.hostname == ALLOWED_HOST   # "www.pbc.gov.cn"
        and parts.port in (None, 443) and not parts.username
        and parts.path.startswith(ALLOWED_PREFIXES)  # ("/diaochatongjisi/", "/en/3688247/")
        and ".." not in parts.path)
```
History extensions live in `research/phase1/pboc_history.py` (not read here; read before writing the history seeding, D-24). Chain: `research/phase0/probe_china.py` lines 128-161, 200-215 (cited by RESEARCH). PBOC 404s are intermittent (K54): never conclude absence from one 404.

**Manual override:** same `parse_table` on a local file under a size cap, stored with `fetch.origin='manual'`.

### `src/gli/connectors/catalog.py` (config, file-I/O)

**Analog:** `research/phase0/series_catalog.json` (tracked). Package a copy as package data; a test must prove the copy equals the source catalog or document the provenance. `research/phase0/tests/test_catalog.py` shows how the catalog is validated (read before writing).

### `src/gli/store/*` (store, append-only CRUD): no in-repo analog

Use RESEARCH Section 3 (DDL list, snapshot query, pragmas, trigger design, REPLACE hole). Code skeleton in RESEARCH "Code Examples" (`open_store`). Rules to carry into plans: `PRAGMA recursive_triggers=ON` every connection; `INSERT ... ON CONFLICT DO NOTHING`, never `OR REPLACE`; `BEGIN IMMEDIATE`; cast `series_id`/`obs_date` to `object` after `pandas.read_sql_query` (pandas 3 `StringDtype`); version floor `(3, 51, 3)` testable by monkeypatching `sqlite3.sqlite_version_info`.

### `src/gli/planner.py` (service, batch)

**Analog:** `research/phase1/liqindex/pipeline.py` `last_complete_month` (lines 296-349; the per-month loop body at 331-347 is what `is_complete(obs, params, M)` must lift). Rule text in the file docstring and `methodology/gli-v1.0.toml:57`. Print key table: RESEARCH Section 2 (`nowcast:<ISO week>`, `flash:<M>`, `preliminary:<M>:0`, `final:<M>:0`). `NotComputable` becomes a recorded skip.

### `src/gli/verify.py` (service, batch)

**Analog:** `research/phase1/goldens.py` `_compare_json` (line 345), `frame_to_records` (116-142), `replay` (468) and `research/phase1/tests/test_golden_replay.py` for the planted-damage idiom. Comparison primitives: `liqindex.compare.close`, `compare_rows`, `display_equal`.

**Record typing gotcha** (RESEARCH Pitfall 9): flags are `None` for a month without a complete window when compared with expected files; apply `goldens.frame_to_records` typing, else 131 false mismatches. The service needs its own copy of that typing rule (do not import `goldens` from `src`).

**Output contract:** exit 1 printing `MISMATCH print=<id> kind=<k> ref=<M> field=<f>`; exit 4 for lock busy (RESEARCH diagram).

### `src/gli/cli.py` (controller, argparse)

**Analog:** `research/phase0/scrub_check.py` `main(argv=None) -> int` (lines 189-280): `argparse.ArgumentParser`, `args = parser.parse_args(argv)`, early validation returning `2` for usage errors with a `scrub check: ...` message on stderr, `return 1 if (hits or bad_total) else 0`, and `sys.exit(main())` under `__main__`. Output never echoes secret text. Service: `[project.scripts] gli = "gli.cli:main"`, subparsers `run`, `verify`, `status`, `methodology`, PBOC override, `backfill`. `main` must return an int and accept `argv` so tests call it in-process.

### `src/gli/config.py`, `secrets.py`, `logging.py` (config)

**Analog:** `clients.py` logger hold (lines 29-30) and `recorder.py` `SECRET_PARAMS`. Key from `GLI_FRED_API_KEY` or a mounted file; `Secret` wrapper with redacted `repr`; nothing in the repo may contain a literal key.

### `tests/service/conftest.py` (test config)

**Analog:** `research/phase0/tests/conftest.py` (96 lines), `research/phase1/tests/conftest.py`. Copy: `repo_root` fixture (above), `sleeps` fixture:
```python
@pytest.fixture
def sleeps(monkeypatch):
    recorded: list[float] = []
    monkeypatch.setattr(recorder, "_sleep", recorded.append)
    return recorded
```
(service: monkeypatch the new connector module's `_sleep`), `tmp_roots`/`planted_dir` over `tmp_path`. Canary: marker `canary` registered in `pyproject.toml` `markers`, skipped by a `pytest_collection_modifyitems` hook unless an option or env var is set (NOT `addopts = -m "not canary"`: overridden by the project's own `-m "not slow"`, RESEARCH Section 7). `pytest_addoption` here may add `--run-canary` only.

### `tests/service/svc_fixtures.py` (MockTransport harness)

**Analog:** `research/phase0/tests/test_recorder.py` lines 17-50:
```python
def make_recorder(tmp_roots, script, family="t", **kwargs):
    transports = {name: mod.MockTransport(lambda request, mod=mod: script(mod, request))
                  for name, mod in MODS.items()}
    kwargs.setdefault("pause_s", 0.0)
    ...
def ok(mod, content=b"a,b\n1,2\n", status=200, headers=None):
    return mod.Response(status, content=content, headers=headers or {})
```
Planted secrets built at runtime: `FAKE_KEY = "k3y9" * 8  # 32 lower-case alphanumeric characters, built at runtime`. Service harness maps `(method, canonical URL)` to a fixture body plus sidecar in `tests/fixtures`, `tests/fixtures_history`, `tests/fixtures_service`; unmapped request fails the test; strips `content-encoding`/`content-length`; can raise `httpx2.ConnectError` and return 429 with `Retry-After`. `all_text(base)` (lines 47-50) is the model for "sentinel appears nowhere" scans over logs and the SQLite file bytes.

### `tests/service/test_svc_goldens.py`, `test_svc_oracle.py`, `test_svc_core_diff.py` (golden tests)

**Analogs:** `research/phase1/tests/test_golden_replay.py` and `test_oracle_agreement.py`.

Imports (golden replay lines 14-24; oracle lines 18-40): `import goldens`, `from liqindex import compare, pipeline`, `from liqio.methodology_file import load_methodology`, `import plain_oracle`, `INPUTS = "tests/golden/gli-v1.0/synthetic/inputs.csv"`, `@functools.lru_cache` helpers `_params()`. Service tests replace `liqindex`/`liqio` with `gli.core`; the differential test imports BOTH and requires equal output on the real and synthetic inputs.

Planted-damage idiom (golden replay lines 27-34, 50-70): copy a tier to `tmp_path`, edit one value by 1e-6, expect the replay to name the period and column; "inside the tolerance the same edit is not a mismatch". Reuse for `verify` (corrupt a copy of the store, drop the guard trigger on the copy, `UPDATE print SET score = score + 1e-6`).

Golden files: `tests/golden/gli-v1.0/{manifest.json, methodology.toml, hand/, synthetic/, real/}`; `manifest.json` lists file SHA-256, `exact_fields`, tolerances; `real/cases/{flash-2025-10,degraded-2025-10,...}.json` carry the exact mode fields. `test_manifest.py` line 56 fails if a file under the golden dir is not in the manifest: never add files to `tests/golden`.

### `tests/service/test_svc_pboc.py`, `test_svc_connectors_*.py` (parse tests)

**Analog:** `research/phase0/tests/test_pboc_parse.py` (231 lines). Idioms: module-scope `facts` fixture from `recorder.load_evidence`, `_raw(repo_root, name)`, synthetic table builder
```python
def _synthetic(rows_html: str) -> bytes:
    return f"<html><body><table>{rows_html}</table></body></html>".encode("gb18030")
HEADER = "<tr><td>项目 Item</td><td>2026.01</td><td>2026.02</td></tr>"
UNIT = "<tr><td>Unit: 100 Million Yuan</td></tr>"
TA = "<tr><td>总资产 Total Assets</td><td>1.00</td><td></td></tr>"
```
and `pytest.raises(ValueError)` for fail-closed cases. Recorded names: `tests/fixtures/pboc/cn_2026_balance_sheet.htm`.

### `tests/service/test_svc_naming.py` (naming guard)

**Analog:** `research/phase0/tests/test_naming.py` lines 8-54: halves-built `FORBIDDEN`, `URL` regex stripping, `TEXT_SUFFIXES = {".py", ".json", ".jsonl", ".md", ".txt", ".toml"}`, `_names_under(root)` using `rglob`, assertions of the form `assert word.lower() not in lowered, f"{path.relative_to(repo_root)} contains a forbidden name"`. Roots for the service version: `src`, `tests/service`, `tests/fixtures_service`, `pyproject.toml`, `docs/DECISIONS.md`, `.planning/` not required.

### `pyproject.toml` (config, modify)

**Analog:** current file (read in full above; 38 lines). Current: `name = "gli-phase0-research"`, `dependencies = []`, `[tool.uv] package = false` plus `constraint-dependencies = ["narwhals<2.29"]`, pytest `testpaths` of the three research test dirs and `pythonpath` of `research/phase0`, `research/phase1`, `research/phase2`, `tests/oracle`, marker `slow`. Target (RESEARCH "Installation"): `uv_build` backend, `name = "gli"`, five exact runtime pins, `[project.scripts] gli = "gli.cli:main"`, `[dependency-groups] dev = [mypy==2.4.1, ruff==0.17.5]` separate from `research` (which must stay exactly the 11 pins, enforced by `EXPECTED_GROUP` in `research/phase1/tests/test_lock_diff.py`), remove `package = false`, keep `constraint-dependencies`, add `tests/service` to `testpaths`, add `canary` marker, ruff `extend-exclude` for `tests/oracle`, `tests/golden`, `tests/fixtures*`, `research`; mypy `files = ["src", "tests/service"]`. Mind `test_naming.py` scanning `pyproject.toml` for the forbidden names.

### The 8 frozen guard tests (modify; record as ONE DECISIONS row, K70 precedent)

| # | File and location | Current assertion | Minimal edit |
|---|---|---|---|
| 1 | `research/phase0/tests/test_naming.py` lines 56-57 `test_no_service_package_directory` | `assert not (repo_root / "src" / "gli").exists(), "D-08: no src/gli in this phase"` | remove the test (naming tests at lines 27-53 stay) |
| 2 | `research/phase1/tests/test_formula_tracer.py` lines 101-103 | asserts `research/phase1/gli` and `src/gli` absent | keep the first assert, drop the second |
| 3 | `research/phase1/tests/test_guards_phase1.py` `find_gli_package` lines 114-121, test at ~218-220, planted test lines 257-264 | `if (base / "src" / "gli").exists(): problems.append("src/gli")` | drop that `if`; keep the `K36_ROOTS` walk; fix the planted test that asserts `"src/gli" in ...` (lines 263-264) |
| 4 | `research/phase2/tests/test_guards_phase3.py` `find_gli_phase3` lines 222-230, planted at line 454-455 | same | same edit; same planted-test fix |
| 5-7 | `research/phase1/tests/test_lock_diff.py` (`EXPECTED_GROUP`, `SIX`, `PHASE3`, `BASELINE` at lines ~20-80; tests `test_every_new_lock_package_is_reachable_from_the_six`, `test_phase3_adds_exactly_the_seven_packages`, `test_baseline_packages_keep_their_versions_unless_allowed`) | baseline lists `"gli-phase0-research": "0.0.0"`; lock may only add the seven Phase 3 packages | add Phase 4 named set (`gli`, pydantic family, dev tools: RESEARCH lists the 10 added and the removal), add runtime and dev roots to reachability, replace or allow the `gli` baseline entry (`ALLOWED_VERSION_CHANGES`, "empty unless ..." comment) |
| 8 | `research/phase2/tests/test_stack_phase3.py` lines 68-70 `test_pyproject_keeps_runtime_dependencies_empty` | `assert data["project"]["dependencies"] == []` | assert the exact five-package runtime set; keep a check that `scipy` and `statsmodels` are only in the research group |

Not to break: `EXPECTED_GROUP` (eleven pins), `constraint-dependencies == ["narwhals<2.29"]`, naming scan of `pyproject.toml`. A plan that edits these should re-read each file in full first (this mapping read only the quoted ranges).

### `docs/DECISIONS.md` new rows and its lint

See "DECISIONS.md lint conventions" above. Items to record are listed in RESEARCH "DECISIONS.md items" (13 items, K95 onward) plus D-19 to D-32 addendum.

## Shared Patterns

### Secret hygiene (RO-3)
**Sources:** `recorder.py` lines 38, 71-85, 341 (`from None`), `clients.py` lines 29-30.
**Apply to:** every connector, the runner, logging, store `fetch` rows.
Never log or raise with the original URL or exception text; the stored form is `canonical_url`; key only in memory inside the request; loggers `httpx`, `httpcore`, `httpx2`, `httpcore2` at WARNING. Sentinel test pattern from `test_recorder.py` (key built at runtime, scan all produced bytes).

### Fail-closed parsing
**Sources:** `parse_pboc.py` (every extractor raises `ValueError`), `loaders.py` docstrings ("fail closed on shape change").
**Apply to:** every connector parser. A parser never returns a guess; an HTTP 200 with an error page must raise.

### Injectable time and sleep
**Source:** `recorder.py` lines 62-63 `_sleep = time.sleep`, `_monotonic = time.monotonic`; test fixture `sleeps`.
**Apply to:** the backoff helper and per-host pacing; planner and calendar take `now` as an argument.

### Offline tests from recorded bytes
**Source:** `test_pboc_parse.py` `_raw`, `recorder.load_evidence`, golden manifests.
**Apply to:** all connector tests. Use `tests/fixtures`, `tests/fixtures_history` read-only; synthetic shapes only in `tests/fixtures_service`.

### Planted-damage tests
**Source:** `test_golden_replay.py` lines 27-70; `test_guards_phase1.py` lines 257-300 (planted `gli` directory, planted inputs); `test_import_boundary.py` (planted modules).
**Apply to:** every guard or checker in this phase (import boundary, naming scan, verify, trigger presence, scrub on `tests/fixtures_service`): show it fails when it should.

### Suite commands
`.planning/config.json` `workflow.test_command` is `uv run --group research pytest -q -m "not slow" && uv run --group research python -I research/phase0/scrub_check.py`; `build_command` compiles only the three research dirs (to be extended to `src`).

## No Analog Found

| File | Role | Data Flow | Reason |
|---|---|---|---|
| `src/gli/store/*` | store | append-only CRUD | no SQLite code anywhere in the repo; use RESEARCH Section 3 (run-verified in a scratch clone) |
| `src/gli/runner.py` (flock single-run lock, run rows) | service | batch | no process or lock code in research; use RESEARCH diagram and Section 3 flock result |
| `tests/service/test_svc_canary_gate.py` | test | meta | no canary or live-network test exists; RESEARCH Section 7 gives the collection-hook design |

Partial analogs only (planner should lean on RESEARCH): `calendar.py` (no zoneinfo code), `backfill.py` (ALFRED requests exist only as recorded fixtures and `research/phase1/pull_history.py`, not read here), `planner.py` completeness predicate.

## Metadata

**Analog search scope:** `research/phase0` (recorder, clients, parse_pboc, scrub_check, tests), `research/phase1` (liqindex, liqio listing, goldens, guards, lock_diff, import_boundary, conftest), `research/phase2/tests` (guards, stack, decisions lint), `tests/` (fixtures READMEs, a sample sidecar, golden and oracle layout), `docs/DECISIONS.md` structure, `pyproject.toml`, `.gitignore`.
**Not read in full (read before the plan that depends on them):** `research/phase1/pboc_history.py`, `research/phase1/pull_history.py`, `research/phase0/probe_*.py`, `research/phase0/tests/test_scrub_check.py`, `research/phase1/tests/test_lock_diff.py` lines 80 onward, `research/phase1/liqindex/*.py` bodies (RESEARCH verified the port by running it).
**Pattern extraction date:** 2026-11-19
