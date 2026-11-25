# Phase 5: Interfaces and packaging - Pattern Map

**Mapped:** 2026-11-25
**Files analyzed:** 27 (new or modified)
**Analogs found:** 22 / 27 (5 have no in-repo analog: Dockerfile family, SVG, scheduler loop, MCP module, FastAPI app)

All analog paths are git-tracked under `src/`, `tests/`, `research/`, `docs/` (checked with `git ls-files` on the listing). Nothing here points to a gitignored mirror.

## File Classification

| New/Modified File | Role | Data Flow | Closest Analog | Match |
|---|---|---|---|---|
| `src/gli/models.py` (shared pydantic views for the 8 ops) | model | transform | `src/gli/readops.py` lines 55-135 (PrintView, LatestView, StatusView) | exact |
| `src/gli/operations.py` (one ops layer, 8 ops) | service | request-response | `src/gli/readops.py` `latest()`/`status()` + `runner.run_once` | exact |
| `src/gli/api.py` (FastAPI `/v1`) | controller | request-response | none for HTTP; reuse `readops._open`/`_params_for`, `runner.run_main` error mapping | partial |
| `src/gli/mcp_server.py` (ONE MCP module, D10) | controller | request-response | none; wraps `operations.py` | no analog |
| `src/gli/chart.py` (HTML page) and `src/gli/svg.py` (deterministic SVG) | utility | transform | `readops._latest_text` (pure view-to-text); golden pattern in `tests/service/test_svc_golden_core.py` | role-match |
| `src/gli/webhook.py` | service | event-driven | `src/gli/httpclient.py` (PoliteClient, backoff, redaction) + `config.Secret` | role-match |
| `src/gli/scheduler.py` | service | event-driven/batch | `src/gli/planner.py`, `runner.run_once`, `lock.single_run_lock` | role-match |
| `src/gli/serve.py` (`serve_arguments`/`serve_main`) | controller (verb) | request-response | `runner.py` `run_arguments`/`run_main` | exact |
| CLI verbs `mcp`, `history`, `components`, `explain`, `recompute`, `methodology` (in `operations.py` or small modules) | controller (verb) | request-response | `readops.py` `latest_arguments`/`latest_main` | exact |
| `src/gli/cli.py` (modify `VERBS`) | config | n/a | itself, lines 34-42 | exact |
| `src/gli/config.py` (add token, webhook secret, tick, heartbeat days) | config | n/a | itself, `load_key`, `_key_from_file`, `Settings` | exact |
| `pyproject.toml`, `uv.lock` | config | n/a | itself | exact |
| `Dockerfile`, `.dockerignore`, `compose.yaml`, `scripts/build-and-check.sh` | config | n/a | none | no analog |
| `tests/service/test_svc_ops_parity.py`, `test_svc_api.py`, `test_svc_mcp.py`, `test_svc_webhook.py`, `test_svc_scheduler.py`, `test_svc_svg.py`, `test_svc_token.py`, `test_svc_image_static.py` | test | request-response | `tests/service/test_svc_readops.py`, `test_svc_lock.py`, `test_svc_http_retry.py` | exact |
| `tests/service/svc_*.py` helpers (new e.g. `svc_surfaces.py`) | test helper | n/a | `svc_stores.py`, `svc_support.py` | exact |
| `tests/fixtures_service/svg/*.svg` (golden) | fixture | file-I/O | `tests/fixtures_service/` layout (README.md, `fred_v1`) | role-match |
| `research/phase1/tests/test_lock_diff.py` (amend) | test | batch | itself, lines 58-70 and 214-237 | exact |
| `research/phase2/tests/test_stack_phase3.py` (amend) | test | batch | itself, `test_pyproject_runtime_dependencies_are_the_d05_list` | exact |
| `tests/service/test_svc_phase_gate.py` (amend verbs list) | test | batch | itself, line 50-51 | exact |
| Phase 5 DECISIONS lint (`tests/service/test_svc_decisions_p5.py`) | test | batch | `tests/service/test_svc_decisions.py` | exact |
| `docs/DECISIONS.md` rows from K140 | doc | n/a | K113-K139 section | exact |
| README / runbook drafts | doc | n/a | none | no analog |

## Pattern Assignments

### Verb modules (`serve`, `mcp`, `history`, `components`, `explain`, `recompute`, `methodology`)

**Analog:** `src/gli/readops.py` lines 399-457 and `src/gli/cli.py` lines 34-42, 111-132.

Registration (cli.py 34-42): add entries to `VERBS: dict[str, tuple[str, str]]`, `"serve": ("gli.serve", "serve")` etc. A verb module exposes `<prefix>_arguments(parser)` and `<prefix>_main(args, ctx) -> int`. The dispatcher already adds `--db`, `--methodology`, `--json` to every verb, and imports the module lazily. Heavy imports (fastapi, uvicorn, mcp) must stay inside `serve_main`/`mcp_main` or the module, never in `cli.py`, to keep cold start fast (cli.py docstring lines 3-5).

Verb body (readops.py 440-457):
```python
def _open(args, ctx) -> sqlite3.Connection | None:
    try:
        return open_reader(args.db)
    except FileNotFoundError:
        ctx.stderr.write(f"gli: no store at {args.db}\n")
        return None

def latest_main(args, ctx) -> int:
    conn = _open(args, ctx)
    if conn is None:
        return EXIT_FAULT
    try:
        view = latest(conn, kind=getattr(args, "kind", None))
    finally:
        conn.close()
    ctx.stdout.write((view.model_dump_json(indent=2) + "\n") if args.json else _latest_text(view))
    return EXIT_OK
```
Rule for Phase 5: every verb calls the same operation function REST and MCP call, then `model_dump_json`. The CLI never prints exception text (cli.py 128-132 writes `gli: failed (TypeName)`).

Methodology resolution for ops that need params (readops.py 460-468): copy `_params_for(conn, methodology_path)`.

Run verb with lock and exit codes (runner.py 574-589):
```python
def run_main(args, ctx: Context) -> int:
    try:
        settings = load_settings(ctx.env, db=args.db, methodology=args.methodology)
    except ConfigError as exc:  # the text names variables, never values
        ctx.stderr.write(f"gli: {exc}\n")
        return EXIT_FAULT
    try:
        report = run_once(settings, ctx=ctx, force=args.force, fetch=not args.no_fetch)
    except Busy:
        ctx.stderr.write(BUSY_MESSAGE + "\n")
        return EXIT_BUSY
```
`gli_run` (REST `POST /v1/runs`, MCP) should call `runner.run_once(settings, ctx=ctx)` and map `Busy` to HTTP 409 (CLI exit 4); `RunReport.status` maps via `STATUS_EXIT` (runner.py line 61).

### `src/gli/models.py` and `src/gli/operations.py` (model/service)

**Analog:** `src/gli/readops.py` lines 55-135.

Views are pydantic `BaseModel`s with `Field(default_factory=...)` and a `disclaimer: str = disclaimer.STANDING_LINE` default on every response model (RA-2, D12):
```python
class LatestView(BaseModel):
    prints: list[PrintView] = Field(default_factory=list)
    regime: RegimeView
    message: str | None = None
    disclaimer: str = disclaimer.STANDING_LINE
```
New response models (HistoryView, ComponentsView, ExplainView, RecomputeView, MethodologyView, and a "no print for this period" error model) copy this shape and must carry `disclaimer`. Leave existing readops models in place (or re-export them) so the golden and `test_svc_readops.py` expectations (`doc["disclaimer"] == disclaimer.STANDING_LINE`) still pass. Operations take an open connection (`sqlite3.Connection` from `store.open_reader`) plus explicit `now`, as `readops.status(conn, params, *, now=...)` does; no wall clock inside.

Errors: "no print yet for this period" versus a fault. `latest()` already uses `message: str | None` for the empty case (readops 199-217); new ops should use a typed not-found result (REST 404 with body, MCP tool result with `isError` false plus the message, CLI exit 0 with message) while faults raise (REST 500, CLI exit 1).

### `src/gli/api.py` (FastAPI) and `src/gli/serve.py`

**No in-repo analog for FastAPI.** Reusable pieces:
- Store access: `open_reader(path)` per request, closed in `finally` (readops 448-457 shape).
- Settings: `config.load_settings(env, db=..., methodology=...)`; env comes from `Context.env`.
- Privileged route: token check via new `config` loader copying `load_key`/`_key_from_file` (below); compare with `hmac.compare_digest`; 401 without token.
- Reads need no token (D-07).
- Bind `127.0.0.1` only; one uvicorn worker; run programmatically from `serve_main`.
- Response models: pass the shared pydantic views as `response_model` so OpenAPI derives from them.

### `src/gli/config.py` additions (token, webhook secret)

**Analog:** `src/gli/config.py` lines 50-91, 107-120 (the FRED key discipline).

```python
def load_key(env: Mapping[str, str]) -> Secret | None:
    direct = env.get("GLI_FRED_API_KEY", "")
    from_file = env.get("GLI_FRED_API_KEY_FILE", "")
    if direct.strip() and from_file.strip():
        raise ConfigError("set only one of GLI_FRED_API_KEY and GLI_FRED_API_KEY_FILE")
    ...
    if from_file.strip():
        return _key_from_file("GLI_FRED_API_KEY_FILE", from_file.strip())
    return None
```
Copy for `GLI_RUN_TOKEN` / `GLI_RUN_TOKEN_FILE` and the webhook secret. `_key_from_file` (57-78) already enforces regular file, size cap, ascii, and never echoes content; generalise it with a shape check parameter rather than copying the 32-char FRED regex (`KEY_SHAPE`). `Settings` (30-43) is `frozen=True` with `arbitrary_types_allowed`; new secret fields use `Secret | None = None` plus a `@field_serializer` returning `MASK`. Error text names variables, never values.

Secret wrapper (`src/gli/redact.py` 31-50): `Secret(value)` masks repr/str/format, registers the value in `_REGISTERED` so `redact_text` scrubs it, and `reveal()` is called only where the value is placed in a request or compare. The `_BEARER_RE` and `_AUTH_RE` regexes (lines 25-27) already scrub bearer text. Log filter: `install_log_redaction` (imported by httpclient.py line 28). Install it in `serve_main` so uvicorn/httpx2 logs cannot leak the token.

### `src/gli/webhook.py` (service, event-driven)

**Analog:** `src/gli/httpclient.py` (lines 1-60 shown).

Constants and policy to copy: `RETRY_STATUS = frozenset({429, 500, 502, 503, 504})`, `BACKOFF_S = (2.0, 4.0)`, `MAX_WAIT_S = 60.0`, `ATTEMPTS = 3`, `USER_AGENT`. Failures raise a redacted error outside the `except` block (docstring lines 11-13): httpx2 exception text embeds the full URL, so the webhook target URL must also pass `redact_text`/`canonical_url` before any log. Never use the library's status-raising helper. Sleep and transport come only from `Context` (`ctx.sleep`, `ctx.transport`) so tests use `httpx2.MockTransport` and a fake clock. Note `PoliteClient` enforces a host allow-list; the webhook target is owner-supplied, so either bypass that class and reuse only the backoff constants, or extend the allow-list deliberately (decide in the plan, record in DECISIONS).

Body fields (D-03): event, period, status, score, band, degraded plus stale inputs, freshness, `disclaimer.STANDING_LINE`, timestamp (take from `ctx.now()`).

### `src/gli/scheduler.py` (service, event-driven)

**Analog:** `src/gli/runner.py` `run_once` (lines 493-548) and `src/gli/lock.py`.

The scheduler tick calls `run_once(settings, ctx=ctx)` and treats `Busy` as "someone else is running", not a fault:
```python
@contextlib.contextmanager
def single_run_lock(db_path):
    lock_path = Path(f"{os.fspath(db_path)}.lock")
    fd = os.open(lock_path, os.O_CREAT | os.O_RDWR, 0o600)
    ...
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    ...
            raise Busy(f"another run holds {lock_path.name}") from None
```
Do not take a second lock in the scheduler; `run_once` already holds it. Due decisions come from `planner.py` (what is due; `runner._planner_state` lines 392-402 and `readops._next_due` 355-375 show how state is built). Use `ctx.now`, `ctx.sleep`, `ctx.monotonic` only, so the dead-man test advances a `FakeClock` (tests/service/svc_support.py 109-131). Time zones via `zoneinfo` (`America/New_York`, `Europe/Berlin`), `tzdata` already a dependency. Heartbeat: after `run_once` returns `status == "ok"` send `heartbeat`; failure sends `failure`. Dead-man overdue condition surfaces in the `status` view (`StatusView.last_run`, readops 111-135); add an overdue field to the freshness model rather than a new endpoint.

### `src/gli/svg.py` and `src/gli/chart.py` (utility, transform)

**Analog:** `readops._latest_text` (426-437), a pure function from a view to text with no I/O; golden testing style from `tests/service/test_svc_golden_core.py`. Output must be deterministic (no timestamps, fixed float formatting) so golden SVGs under `tests/fixtures_service/svg/` compare byte-for-byte and `gli verify` can re-derive them. Band rectangles at 16/31/69/84 per STACK.md. The synthetic fixtures must be labelled synthetic (tests/fixtures_service/README.md convention). No "DXY"/"USDX" anywhere (guard scans `src/gli` and fixtures names, `test_svc_guards.py` lines 116-129, 196).

### `pyproject.toml` / `uv.lock` and the lock tests

**Analog:** `pyproject.toml` lines 6-12 (runtime dependencies are exact pins except `pydantic>=2.12,<3`; `[project.scripts] gli = "gli.cli:main"`).

Add `fastapi`, `uvicorn`, `mcp==2.3.0` (exact pins per D-05). Two existing tests will fail and must be amended in the same plan:
- `research/phase2/tests/test_stack_phase3.py` `test_pyproject_runtime_dependencies_are_the_d05_list`: the list equality at the `data["project"]["dependencies"] == [...]` assertion must gain the new pins, and the final loop `for name in ("fastapi", "mcp", "uvicorn"): assert name not in text` (lines ~80-82, "the HTTP surface is Phase 5") must be removed or inverted.
- `research/phase1/tests/test_lock_diff.py`: add a `PHASE5 = {...}` dict beside `PHASE4` (line 58), add a test modelled on `test_phase4_adds_exactly_pydantic_its_three_dependencies_and_the_rename` (214-225: `phase4_only = new - _reachable(packages, SIX) - PHASE3 names`, compare to expected set plus `"gli"`), subtract PHASE4/PHASE5 names in the phase-4 test, and update `test_gli_lock_entry_is_editable_with_the_d05_dependencies` (228-) whose expected dependency name list is `["httpx2","numpy","pandas","pydantic","tzdata"]`. Note `EXPECTED_GROUP` (research group) must stay free of fastapi/mcp/uvicorn.

### Test files (`tests/service/test_svc_*.py`)

**Analog:** `tests/service/test_svc_readops.py` lines 1-67; helpers `svc_stores.py`, `svc_support.py`, `conftest.py`.

Module docstring states plan and scope; imports (readops test 8-21):
```python
from __future__ import annotations
import pytest
import svc_stores
from svc_stores import copy_store, file_digest, run_cli
from svc_support import FakeClock
from gli import disclaimer, planner, prints, readops
from gli.store import open_reader, open_writer
```
Fixture pattern: `built` is `scope="module"` calling `svc_stores.backfill_store(tmp_path_factory, repo_root)`; `work` copies it with `copy_store(built, tmp_path / "gli.db")`; read-only operations assert `file_digest(built)` unchanged. `run_cli(verb_args, db, repo_root, clock=...)` returns `(code, out, err)` and appends `--db`/`--methodology`. `svc_stores.context(clock, env=..., transport=...)` builds a `cli.Context` with StringIO stdout/stderr, which is the way to inject `GLI_RUN_TOKEN` and a `MockTransport` for the webhook. For REST, use Starlette `TestClient` (STACK.md flags its httpx2 dependency as unverified; check on first run). Three-surface parity test: run the op through `run_cli([... "--json"])`, through the TestClient, and through the MCP module's tool function, then compare parsed JSON.

Network guard: `conftest.py` autouse `_offline_sockets` patches `socket.connect`, `getaddrinfo` etc. to raise; `TestClient` uses in-process ASGI, no sockets, but a real uvicorn bind test would hit it, so the serve test should assert the bind configuration without starting a listener.

Leak test pattern: use the `sentinel_key` fixture idea (conftest 47-54), build a sentinel token at runtime (`"ab12cd34" * 4` style, never a literal), plant it in env/file, then assert it is absent from stdout, stderr, caplog, response bodies and the db bytes.

Unique basenames across all trees and the agreed `tests/service` layout are enforced (`test_svc_guards.py` lines 213-218). New helper modules named `svc_*.py` live beside the existing ones (pythonpath includes `tests/service`, pyproject line 41). `src/gli` may not import any research module (guards 205-206).

`tests/service/test_svc_phase_gate.py` line 50-51 hard-codes `sorted(cli.VERBS) == ["backfill","canary","latest","override","run","status","verify"]`: amend to the full Phase 5 list. Line 55 parametrises over all verbs and checks each module has `<prefix>_arguments` and `<prefix>_main`, so every new verb needs both functions (even if arguments is an empty docstring function, as `status_arguments`, readops 403-404).

### DECISIONS lint (Phase 5 section)

**Analog:** `tests/service/test_svc_decisions.py` lines 1-75.

Pattern: `HEADING` regex for the dated heading, `ROW = r"^\| (K\d+) \| "`, `FIRST_NEW_ROW`, `EVIDENCE_PATH` regex of allowed evidence roots, `OPEN_PREFIX = "Open (owner, "`, `RECORD_PREFIX`, `FORBIDDEN = ("DX" + "Y", "US" + "DX")` built from halves, `_split` scopes the block to the next `## ` heading (comment at 59-62: Phase 4 rows end at the next dated heading). New K140+ rows go under a new dated heading such as `## 2026-11-25 — GSD Phase 5 (brief phase 4) interfaces and packaging`; the new lint sets `FIRST_NEW_ROW = 140`, extends `EVIDENCE_PATH` to include `Dockerfile`, `compose.yaml`, `scripts/` and `.planning/phases/05-interfaces-and-packaging-brief-phase-4`, and each row has exactly three cells. The existing Phase 4 lint stops at the next `## ` heading, so adding a heading does not break it; the frozen text above the Phase 4 heading is SHA-pinned (`ABOVE_HEADING_SHA256`), so do not edit rows K1-K112. Rows must not contain the forbidden names.

## Shared Patterns

### Secrets and redaction
**Source:** `src/gli/redact.py` (Secret lines 31-50, `MASK`, `_BEARER_RE`), `src/gli/config.py` lines 50-91.
**Apply to:** token loader, webhook secret, `api.py`, `webhook.py`, `serve.py`, logging setup. Load from env var or `*_FILE` only; wrap in `Secret`; `reveal()` only at compare/send; compare with `hmac.compare_digest`; errors name variables not values.

### CLI exit codes and failure printing
**Source:** `src/gli/cli.py` lines 27-31, 128-132.
**Apply to:** all verb mains. 0 ok, 1 fault, 2 partial run, 4 lock held, 64 usage. Never print exception messages (they may carry a URL with a key); REST and MCP error bodies follow the same rule.

### Injected clock, sleep, transport
**Source:** `src/gli/cli.py` `Context` (lines 49-59), `tests/service/svc_support.py` `FakeClock`.
**Apply to:** scheduler, webhook, dead-man logic, token tests. Nothing calls `datetime.now`, `time.sleep` or builds its own transport inside operations.

### Standing line on every response
**Source:** `src/gli/disclaimer.py` `STANDING_LINE`; models default `disclaimer: str = disclaimer.STANDING_LINE` (readops 82, 92, 99, 135).
**Apply to:** every new response model, webhook body, chart page, SVG text or `<desc>`, MCP server instructions. `tests/service/test_svc_prints.py` pins the constant to `research/phase2/disclaimer.toml`.

### Read-only store access
**Source:** `store.open_reader` usage in `readops._open`; test assertion `file_digest(built) == before`.
**Apply to:** all read operations, REST reads, chart. Only `run`/`recompute-if-stores` paths use `open_writer` and go through `single_run_lock`.

### Single-run lock
**Source:** `src/gli/lock.py` 20-35; used inside `runner.run_once` (line 499).
**Apply to:** `gli_run`, scheduler, `gli run` from host cron. Do not re-lock around `run_once`.

### Naming guard
**Source:** `tests/service/test_svc_guards.py` lines 116-129 and 196-197.
**Apply to:** all new files under `src/gli`, tests, fixtures, docs: never write the two trademarked dollar-index short names; use "synthetic dollar index".

## No Analog Found

| File | Role | Data Flow | Reason |
|---|---|---|---|
| `src/gli/api.py` | controller | request-response | no HTTP framework code exists yet; use RESEARCH.md FastAPI notes plus the patterns above |
| `src/gli/mcp_server.py` | controller | request-response | `mcp` 2.x not used yet; keep to one module (D10), wrap `operations.py`, follow RESEARCH.md spike results |
| `Dockerfile`, `.dockerignore`, `compose.yaml`, build script | config | n/a | no container files exist; static tests only (D-02); follow STACK.md "Base image" section |
| `src/gli/svg.py` | utility | transform | no SVG code; deterministic string building per STACK.md |
| README / runbook drafts | doc | n/a | none; include only commands that exist |

## Metadata

**Analog search scope:** `src/gli/*.py`, `tests/service/*`, `research/phase1/tests/test_lock_diff.py`, `research/phase2/tests/test_stack_phase3.py`, `pyproject.toml`, `docs/DECISIONS.md` tail.
**Files read:** cli.py, config.py, lock.py, disclaimer.py, readops.py (partial), runner.py (partial), httpclient.py (head), redact.py (head), conftest.py, svc_stores.py, svc_support.py (head and FakeClock), test_svc_readops.py (head), test_svc_decisions.py (head), test_svc_phase_gate.py (verbs), test_lock_diff.py (parts), test_stack_phase3.py (tail), pyproject.toml.
**Not read in full (planner should open if needed):** `planner.py`, `prints.py`, `verify.py`, `store/*`, `canary.py`, `test_svc_lock.py`, `test_svc_http_retry.py`, `test_svc_golden_core.py`.
**Pattern extraction date:** 2026-11-25
