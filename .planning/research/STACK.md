# Stack Research

**Domain:** Self-hosted Python data service (central-bank fetchers, pandas/numpy composite index, SQLite vintage store, REST + MCP + CLI)
**Researched:** 2026-11-16
**Confidence:** HIGH on versions (read from the PyPI JSON API and Docker Hub API today); MEDIUM on base-image SQLite (cannot run Docker here, so image contents are from third-party reports plus Alpine/Repology listings); MEDIUM-HIGH on the PBOC parser (a real PBOC page was fetched and parsed today).

## Headlines the roadmap must absorb

1. **`httpx` is effectively unmaintained.** Last stable release is 0.28.1 (2024-12-06). The 1.0 line is still dev builds (1.0.dev6, 2026-08-31). Pydantic has taken over stewardship as **`httpx2`** (2.16.2, released today; first release 2026-05-11; Python >=3.11; "requests-compatible", same sync/async API, `import httpx2`). The official `mcp` 2.x SDK and FastAPI's `standard` extra already depend on `httpx2`, not `httpx`. The brief's "httpx" is therefore a naming-level deviation: recommend `httpx2` and record it in `docs/DECISIONS.md` (brief section 10 names httpx, but D1-D12 do not lock it). Fallback if the owner objects: `httpx==0.28.1` works, but then the image carries two HTTP clients because `mcp` pulls `httpx2` anyway.
2. **`mcp` is on 2.x and the 1.x import paths are gone.** `FastMCP` became `MCPServer` (`from mcp.server import MCPServer`); transport options moved from the constructor to `run()` / app builders. The report's "mcp 2.x" is correct and current (2.3.0).
3. **`python:*-slim` (Debian trixie) fails R-O4.** It ships libsqlite3 3.46.1 (no WAL-reset fix). Use an Alpine 3.24 based Python image (sqlite-libs 3.53.x per Repology) or a uv-managed Python (bundles 3.53.1). Assert `sqlite3.sqlite_version_info >= (3, 51, 3)` at startup and in the image build.
4. **No scheduler library is needed.** Idempotent `gli run` plus catch-up on boot makes a tiny asyncio tick loop sufficient. If a library is wanted, APScheduler 3.11.3 only; avoid the 4.x alphas.

## Recommended Stack

### Core Technologies

| Technology | Version (2026-11-16) | Purpose | Why Recommended | Confidence |
|------------|----------------------|---------|-----------------|------------|
| Python | 3.14 (image: 3.14.10); `requires-python = ">=3.12"` | Runtime | 3.14 has bugfix support to 2028; 3.13 is now security-only. numpy 2.5.5 and pandas 3.1.1 ship cp314 wheels including musllinux aarch64 (verified on PyPI). Dev container here is 3.13.18, which also works; CI should run both 3.13 and 3.14. | MEDIUM-HIGH |
| `httpx2` | 2.16.2 | Plain-HTTP connectors (FRED, ECB, BOJ, PBOC), webhook POST | Maintained successor to httpx under Pydantic; already a transitive dep of `mcp` 2.x, so it adds nothing to the image. API is requests/httpx-like (sync and async, timeouts, transports). Use sync client in connectors (they run inside a single-run job) with `httpx2.Client(timeout=..., transport=httpx2.HTTPTransport(retries=0))` and own backoff. | MEDIUM (young package, 6 months; verify API parity in phase 0 smoke tests) |
| FastAPI | 0.163.1 | REST `/v1`, OpenAPI | Current; requires Python >=3.11, Pydantic v2 only. Recent breaking notes (0.160.0, 0.162.0) concern parameter-model extra fields and omitted boolean form fields; neither affects a JSON-only API. Install plain `fastapi`, not `fastapi[standard]` (the extra drags in jinja2, email-validator, fastapi-cli, uvicorn[standard], httpx). | HIGH |
| uvicorn | 0.54.0 | ASGI server (`gli serve`) | `fastapi` does not include a server. Plain `uvicorn` (no `[standard]`) is enough for a localhost single-user service and avoids uvloop/httptools/watchfiles wheels. `mcp` already requires uvicorn. Run it programmatically from `gli serve` with one worker. | HIGH |
| `mcp` (official Python SDK) | 2.3.0 | MCP tools `gli_*`, Streamable HTTP + stdio | Implements spec revision 2026-07-28 and serves 2025-era clients from the same app. Isolate in ONE module (D10); SDK has shipped 2.0 to 2.3 in ten weeks. Pin exactly (`mcp==2.3.0`) and bump deliberately. 1.x remains maintained (1.30.0, 2026-09-07) but is the old API; do not use it. | HIGH on version, MEDIUM on API details (docs read via summary) |
| Pydantic | 2.14.3 | Shared data models for REST schemas, MCP tool schemas, CLI JSON (R-A2) | One model set generates OpenAPI and the MCP tool schemas. `mcp` requires `pydantic>=2.12`, FastAPI `>=2.9`; 2.14.x satisfies both. | HIGH |
| pandas | 3.1.1 | Monthly aggregation, growth, rolling robust z | Major 3.x line (Python >=3.11). See gotchas below. | HIGH on version |
| numpy | 2.5.5 | Vector maths, `Phi` via `math.erf` or numpy | Python >=3.12 required by this release, consistent with `requires-python`. No scipy in the runtime: use `0.5*(1+math.erf(z/math.sqrt(2)))` for the normal CDF so scipy stays out of the image. | HIGH |
| SQLite (stdlib `sqlite3`) | system lib >= 3.51.3 (Alpine 3.24: 3.53.x) | System of record, WAL, append-only | Locked by D3/D9. The WAL-reset corruption bug affects 3.7.0 to 3.51.2 (except backports 3.44.6+ and 3.50.7+); fixed in 3.51.3 (2026-03-13). Trigger needs two connections writing or checkpointing at the same instant, which this design can hit (API reader plus `gli run` plus scheduler), so the version floor is real. | HIGH on bug facts (sqlite.org/wal.html via search), MEDIUM on image contents |
| uv | 0.13.8 (cloud container has 0.11) | Lockfile, env, image build | `uv.lock` committed; `uv sync --frozen --no-dev` in the image; research extra excluded. | HIGH |

### Supporting Libraries

| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| stdlib `html.parser` | n/a | PBOC table parsing | Default. Evidence: fetched `pbc.gov.cn/diaochatongjisi/attachDir/2025/11/2025110510260596858.htm` today (HTTP 200, `text/html`). It is Microsoft Excel 12 "Save as HTML", charset `gb2312`, one `<table>`, balanced `<tr>`/`</tr>`, bilingual labels in one cell (`总资产 Total Assets`), unit row `Unit: 100 Million Yuan`, header row `项目 Item, 2021.01, 2021.02, ...`. A 25-line `HTMLParser` subclass collecting `<td>` text extracted the Total Assets row correctly. Decode bytes with `gb18030` (superset of gb2312), never trust the declared charset or `response.text`. Normalise label whitespace and NBSP; match on the English part. |
| `lxml` | 6.1.3 | Fallback HTML parser | Only if a later PBOC file (Money Supply / Financial Statistics Report) is malformed in ways `html.parser` mishandles. Has musllinux aarch64 wheels. Do not add speculatively. |
| `tzdata` | 2026.6 | Time zones for `zoneinfo` | Required on Alpine/slim images (no system tz database). Monday 08:25 `America/New_York` and `Europe/Berlin` ECB 10:00 CET release dates need real zones. Add as a runtime dependency. |
| stdlib `fcntl.flock` | n/a | Single-run lock (R-S2) | Lock a file on the data volume with `LOCK_EX | LOCK_NB`. Kernel releases it on crash, so no stale locks; works between `gli serve` scheduler and a host-cron `gli run` (separate open file descriptions conflict even inside one process). Container is Linux only. Alternative `filelock` 4.2.10 adds a dep for cross-platform support the project does not need. |
| stdlib `argparse` | n/a | CLI (`gli latest/history/components/explain/recompute/status/methodology/run/verify/serve/mcp`) | Eight verbs with `--json` flags map cleanly to subparsers; zero deps, zero breaking-change surface, fast cold start (matters for the SKILL.md `gli latest --json` fallback). Each subcommand calls the same operation function that REST and MCP call. |
| stdlib string-built SVG | n/a | Stored SVG per official print, embedded chart page | A line chart is `<polyline>` plus a few `<text>` and band rectangles (16/31/69/84). 60 to 100 lines, deterministic output (good for golden-file tests and `gli verify`). Chart page: one static HTML with inline SVG and a few lines of vanilla JS calling `/v1/history`; no CDN (tailnet-only, no external hosts). |
| `tenacity` | 9.2.1 | Retry/backoff | Optional. A 15-line backoff helper (exponential, jitter, retry on 429/5xx/timeouts, honour `Retry-After`) is enough and avoids a dep. Use tenacity only if retry policy grows. |

### Development Tools

| Tool | Version | Purpose | Notes |
|------|---------|---------|-------|
| pytest | 9.2.0 | Test runner | `pytest-httpx` pins `pytest==9.*`; fine. |
| `httpx2.MockTransport` + recorded fixture files | n/a | Offline tests from recorded HTTP (R-Q1) | Recommended over vcrpy: connectors take an injected client; a ~40-line `tests/fixtures.py` maps `(method, url-without-secrets)` to files under `tests/fixtures/<source>/`. A `scripts/record_fixtures.py` (phase 0) saves raw bytes, status and content-type, and strips `api_key`/`Authorization`. Raw bytes are exactly what the store keeps (D9), so one format serves tests, `docs/SOURCES.md` evidence and golden inputs. |
| `vcrpy` 9.4.2 + `pytest-recording` 0.15.0 | | Alternative recorder | Acceptable if cassette tooling is preferred: vcrpy 9.x lists `httpx2` in its test matrix. Gotcha: cassettes record query strings, so `filter_query_parameters=["api_key"]` and `filter_headers=["authorization"]` are mandatory (R-O3). Not recommended as primary because stub-patching an HTTP client that is itself new is extra risk. |
| `respx` 0.23.1 / `pytest-httpx` 0.36.2 | | Do not use | Both are bound to `httpx` (pytest-httpx pins `httpx==0.28.*`), not `httpx2`. |
| `pytest-asyncio` 1.5.0 or anyio's pytest plugin | | Async tests (MCP app, FastAPI) | Only if async tests are needed; Starlette `TestClient` is synchronous. Starlette 1.10.0's `full` extra lists `httpx2`; TestClient's HTTP-client dependency is UNVERIFIED, install `httpx2` in dev and check on first test run. |
| ruff | 0.17.5 | Lint + format | Single tool. |
| mypy | 2.4.1 | Type check | Pydantic plugin optional. Avoid `ty` (0.0.104, pre-release) and pyright (needs Node at runtime). |
| pytest-cov | 7.1.0 | Coverage | Optional. |

### Research extra (never in the image)

`statsmodels` 0.15.0, `scipy` 1.18.1, `matplotlib` 3.11.2, `jupyterlab` 4.6.6 under `[project.optional-dependencies] research` (or a uv `--group research`). Image build uses `uv sync --frozen --no-dev --no-group research`.

## Installation

```bash
# project (runtime) -- in pyproject.toml, then `uv lock`
uv add "httpx2==2.16.2" "fastapi==0.163.1" "uvicorn==0.54.0" "mcp==2.3.0" \
       "pydantic==2.14.3" "pandas==3.1.1" "numpy==2.5.5" "tzdata==2026.6"

# dev
uv add --dev "pytest==9.2.0" "ruff==0.17.5" "mypy==2.4.1"

# research extra (phases 0-2 notebooks, phase 2 validation)
uv add --optional research "statsmodels==0.15.0" "scipy==1.18.1" "matplotlib==3.11.2" "jupyterlab==4.6.6"

# image build
uv sync --frozen --no-dev
```

Pin exact versions in `pyproject.toml` for `mcp`, `fastapi`, `pandas`, `httpx2`; let `uv.lock` carry the transitive set (R-O4). Transitive weight to expect from `mcp` 2.3.0: `starlette`, `sse-starlette`, `anyio`, `jsonschema`, `pyjwt[crypto]` (so `cryptography`), `python-multipart`, `opentelemetry-api`, `mcp-types`. All have musllinux wheels for aarch64 and x86-64 (checked for cryptography, pydantic-core, numpy, pandas, lxml), so no compiler is needed in an Alpine build.

## Base image and SQLite (R-O4)

| Option | SQLite | Verdict |
|--------|--------|---------|
| `python:3.14-alpine3.24` (index digest `sha256:5862d971...ab67` read from Docker Hub 2026-11-16; amd64 and arm64 present) | Alpine 3.24 `sqlite-libs` 3.53.x (Repology 3.53.4; riscv64 page showed 3.53.2); the official image links CPython's `_sqlite3` to the system lib | **Recommended.** Smallest, multi-arch, wheels available. Re-read the digest at G4 and pin it then; tags move weekly. |
| `python:3.14-slim-trixie` | Debian 3.46.1-7+deb13u2, no WAL-reset fix per third-party reports | Reject. Fails R-O4. |
| `debian:forky-slim` or `ghcr.io/astral-sh/uv` image plus `uv python install 3.14` | python-build-standalone statically bundles SQLite (reported 3.53.1) | Good fallback if musl causes trouble. "System SQLite" is then the bundled one; record that reading of R-O4 in DECISIONS.md. |
| `pysqlite3-binary` 0.5.4.post2 | Newer SQLite wheel | Reject: manylinux x86-64 wheels only in the listing seen, extra import shim, and the brief says stdlib sqlite3. |

Guard in code and in the Dockerfile smoke step: `assert sqlite3.sqlite_version_info >= (3, 51, 3)`; log the version at `gli serve` start and expose it in `/v1/freshness`. Also set `PRAGMA journal_mode=WAL`, `busy_timeout`, `synchronous=NORMAL`, and keep write transactions short; open one write connection per process.

## Scheduler (R-O1, R-S2)

Recommendation: **no library**. In `gli serve`, an `asyncio` task wakes every 15 minutes (and once at boot) and calls the same `run_if_due()` that `gli run` calls. `run_if_due()` takes the `flock`, consults a pure function `due_jobs(now, store_state, release_calendar)` (testable with a fake clock) and does the work in a thread (`asyncio.to_thread`) so FastAPI stays responsive. Because runs are idempotent (inputs-hash dedupe) and catch up on boot, drift, missed ticks and DST edges cannot corrupt anything. Release dates come from calendars and FRED's release-dates endpoint, which cron expressions cannot express anyway.

Do not use APScheduler 4.x (still alpha: 4.0.0a6, 2025-04). If a library is insisted on: APScheduler 3.11.3 (2026-06-28), `AsyncIOScheduler`, `coalesce=True`, `misfire_grace_time` large, `max_instances=1`.

## Gotchas by component

**pandas 3.x** (secondary sources; official migration guide not fetched): Copy-on-Write is the only mode, so chained assignment (`df[c][m] = v`) silently does nothing; use `.loc`. Text columns infer the new `str` dtype, not `object`. Datetime resolution is inferred (not always ns): never assume `datetime64[ns]` or convert to integer nanoseconds; set an explicit unit when writing golden files. Offset aliases renamed (`M` to `ME`, `Q` to `QE`, `Y` to `YE`), so calendar-month averaging uses `resample("ME")`. `pytz` is optional; use `zoneinfo`. Do not install `pyarrow` (optional, large). For language-neutral golden files, write CSV with explicit `float_format`/ISO dates and compare with a stated tolerance (for example 1e-9 absolute), since float results differ across numpy builds/architectures (amd64 vs arm64 is a real risk for the multi-arch requirement).

**mcp 2.x:** `streamable_http_app()` returns a Starlette app; mount it in FastAPI with `app.mount("/", ...)` or a prefix, but a mounted sub-app's lifespan never runs, so the host app's lifespan must `async with mcp.session_manager.run():`, else the first call fails with `RuntimeError: Task group is not initialized`. `session_manager` exists only after `streamable_http_app()` has been called. Outside localhost, pass `transport_security=` with an allowlist or requests get 421 (the Tailscale Serve hostname must be on that list). The low-level `Server` no longer validates tool args against the schema; use `MCPServer` tool decorators. Tool registration: build tools from the same Pydantic models as REST. Stdio mode must never write to stdout except protocol frames (log to stderr). Protocol 2026-07-28 removed the handshake/session; keep tools stateless. `@mcp.custom_route()` routes are unauthenticated. `gli_run` privileged auth is custom (static bearer) and must be enforced inside the tool, since MCP-level OAuth is not used (D11).

**FastAPI 0.163:** Python >=3.11, Pydantic v2 only. Bind `127.0.0.1`; behind Tailscale Serve set `--forwarded-allow-ips` appropriately or ignore forwarded headers. Compare the bearer token with `hmac.compare_digest`. Generate OpenAPI at `/openapi.json` from the shared models; add a test that diff-checks MCP tool schemas against the same models (R-A2).

**httpx2:** Young (first release 2026-05-11); minor releases roughly weekly (2.14 to 2.16 in a month). Pin exactly. Set explicit `timeout=httpx2.Timeout(30, connect=10)`, `follow_redirects=True` only where needed (PBOC index links), a fixed `User-Agent` string without personal details, and never log URLs containing `api_key`.

**FRED key (from PROJECT.md):** v1 API needs `api_key` as a URL parameter; the cloud proxy injects only an `Authorization: Bearer` header, which v2 accepts. Not a library issue, but it constrains the connector: build the FRED client so the key location is pluggable (query param for deployed service, header for v2) and redact it in logs and fixtures. Packages `fredapi` (last release 2024-05) and `pandas-datareader` stay out (report).

**PBOC:** The cited file today contains 2021 columns (`2021.01` onward) although the URL path says 2025/11. Date-stamped paths do not guarantee the current-year table; the connector must read the header row, select columns by the period labels, and assert the latest label is the expected month. Row labels are bilingual and may contain NBSP; units are 100 million yuan and must be asserted from the unit row. `.xls` links exist for some tables; do not add `xlrd`/`openpyxl`, prefer the `.htm` twin.

**SQLite:** Never use `check_same_thread=False` shared connections across threads; one connection per thread/job. `journal_mode=WAL` requires the DB and volume on a local filesystem (not NFS/SMB). Back up with `VACUUM INTO` or the `sqlite3` backup API, not file copy while writing. Python 3.12+ `sqlite3` autocommit semantics changed: set `isolation_level=None` and issue explicit `BEGIN IMMEDIATE` for writes.

## Alternatives Considered

| Recommended | Alternative | When to Use Alternative |
|-------------|-------------|-------------------------|
| `httpx2` 2.16.2 | `httpx` 0.28.1 | If the owner insists on the literal brief wording. Safe and stable but unmaintained; image then holds both clients because `mcp` requires `httpx2`. |
| `httpx2` | `requests` / `urllib3` | Only if both httpx forks are rejected; loses async and the unified client style. |
| argparse | Typer 0.29.1 / Click 8.5.1 | If CLI grows beyond about 15 commands or needs shell completion. Typer pulls click plus rich/shellingham; not worth it for eight verbs. |
| flock lock | `filelock` 4.2.10 | If the service must ever run on Windows. |
| asyncio tick loop | APScheduler 3.11.3 | If cron-expression schedules become a requirement. Never 4.x alpha. |
| stdlib `html.parser` | lxml 6.1.3, `pandas.read_html` | When PBOC HTML turns out malformed. `read_html` needs lxml or bs4+html5lib (html5lib last released 2020), so skip it. beautifulsoup4 4.15.0 is unnecessary for one table. |
| hand-built SVG | matplotlib 3.11.2, pygal 3.1.3 | Never in the image (matplotlib adds ~50 MB with pillow/kiwisolver etc.; non-deterministic output hurts `gli verify`). Matplotlib only in the research extra. |
| MockTransport fixtures | vcrpy 9.4.2 + pytest-recording 0.15.0 | If the team prefers cassette tooling; must scrub secrets. |
| Alpine python image | uv-managed Python on `debian:forky-slim` | If a musl-specific wheel or behaviour problem appears. |
| SQLite WAL | DuckDB | Rejected in the report (single read-write process); stands. |

## What NOT to Use

| Avoid | Why | Use Instead |
|-------|-----|-------------|
| `python:3.x-slim` / Debian trixie base | libsqlite3 3.46.1 contains the WAL-reset bug; fails R-O4 | `python:3.14-alpine3.24` pinned by digest, or uv-managed Python |
| `mcp` 1.x or `from mcp.server.fastmcp import FastMCP` | Removed in 2.x, not deprecated | `from mcp.server import MCPServer`, `mcp==2.3.0` |
| `fastapi[standard]` | Pulls jinja2, email-validator, fastapi-cli, uvloop, httptools, httpx etc.; breaks "minimal runtime deps" | `fastapi` + `uvicorn` |
| WebSocket MCP transport, `mcp[ws]` | Removed in SDK 2.x | Streamable HTTP + stdio |
| APScheduler 4.0.0aX | Perpetual alpha, API unstable | asyncio tick loop or 3.11.3 |
| `fredapi`, `pandas-datareader`, `yfinance`, Stooq, SDMX libraries | Stale or blocked per the report; plain HTTP is the decision (R-D1) | `httpx2` plus per-source parsing |
| `akshare` in the image | Large, churny scraping dependency; the report allows it only as a cross-check | Use in the research extra / phase 0 cross-check only |
| `pytz`, `python-dateutil` helpers for zones | Superseded | `zoneinfo` + `tzdata` |
| `pyarrow` in the image | Large; not needed for the data volume (months, tens of series) | Default pandas backends |
| `respx`, `pytest-httpx` | Bound to `httpx`, not `httpx2` | `MockTransport` fixtures |
| Words "DXY" / "USDX" anywhere | D8 | "synthetic dollar index" |
| Writing numeric constants (e.g. 50.14348112, series codes) into code before phase 0 confirms them | Brief rule 10 | Methodology file with provenance |

## Stack Patterns by Variant

**If the owner keeps `httpx` literally:** pin `httpx==0.28.1`, add `httpx2` implicitly via `mcp`, and note the double client in DECISIONS.md; revisit when httpx 1.0 stable ships (not yet; dev6 2026-08-31).

**If the target host is ARM64 (likely for an AI box or small server):** use the same Alpine image (multi-arch manifest); build with `docker buildx --platform linux/amd64,linux/arm64`; all wheels exist, so emulated builds only run `uv sync`. Float results can differ in the last bits across architectures, so golden-file comparisons need a tolerance (see pandas note).

**If MCP clients lag (older harnesses):** nothing to do; SDK 2.x serves both 2025 and 2026-07-28 protocol revisions from one app. Keep the `gli latest --json` CLI path in SKILL.md as the churn-proof fallback.

## Version Compatibility

| Package | Compatible With | Notes |
|---------|-----------------|-------|
| `mcp==2.3.0` | `pydantic>=2.12`, `httpx2>=2.10.0`, `starlette>=0.27` (>=0.48 on py3.14), `anyio>=4.10` on py3.14, `uvicorn>=0.31.1` | All satisfied by the pins above. `mcp-types==2.3.0` is pinned by mcp itself. |
| `fastapi==0.163.1` | `starlette>=0.46` (resolves to 1.10.0), `pydantic>=2.9`, Python >=3.11 | Starlette 1.x is a major; do not pin starlette separately, let uv resolve. |
| `pandas==3.1.1` | `numpy>=2.0.2` (<3.14) / `>=2.3.3` (3.14+), Python >=3.11 | numpy 2.5.5 needs Python >=3.12. |
| `numpy==2.5.5` | Python 3.12 to 3.15 wheels | `requires-python >=3.12` keeps pandas and numpy aligned. |
| `httpx2==2.16.2` | `anyio>=4.10`, `idna>=3.18`, `truststore>=0.10` | `truststore` makes it use the OS trust store: in the container, confirm CA behaviour for outbound HTTPS (proxy CA only matters in this build sandbox). |
| `pytest-httpx` 0.36.2 | `httpx==0.28.*`, `pytest==9.*` | Incompatible with httpx2; not used. |

## Sources

- PyPI JSON API (`pypi.org/pypi/<pkg>/json`), read 2026-11-16: httpx, httpx2, fastapi, uvicorn, mcp, pandas, numpy, pydantic, starlette, apscheduler, filelock, typer, click, vcrpy, pytest-recording, respx, pytest-httpx, pytest, ruff, mypy, lxml, tzdata, statsmodels, scipy, matplotlib, jupyterlab, pysqlite3-binary, wheel availability for numpy/pandas/lxml/cryptography/pydantic-core (HIGH)
- Docker Hub API (`hub.docker.com/v2/repositories/library/python/tags`), 2026-11-16: tag list, Alpine 3.24 and trixie variants, index digests (HIGH)
- MCP Python SDK v2 docs, "What's new" and "Add to an existing app" pages (py.sdk.modelcontextprotocol.io), read through a summarising fetch (MEDIUM)
- sqlite.org WAL page via web search: bug range 3.7.0 to 3.51.2, fixed in 3.51.3, backports 3.44.6 and 3.50.7 (HIGH; direct fetch of sqlite.org was blocked)
- GitHub issues pvliesdonk/fastmcp-server-template #829 and NousResearch/hermes-agent #70480: Debian trixie ships 3.46.1-7+deb13u2 without the WAL-reset fix; uv-managed Python bundles 3.53.1 (MEDIUM, third-party)
- Repology / Alpine package pages via web search: Alpine 3.24 `sqlite-libs` 3.53.x (MEDIUM; not verified by running the image, Docker daemon unavailable here)
- Live fetch of the PBOC "Balance Sheet of Monetary Authority" HTML (2026-11-16) and a stdlib `html.parser` extraction test (HIGH for structure of that file; other PBOC tables UNVERIFIED)
- pandas 3.0 change summaries (Real Python, InfoQ, heise, community posts): secondary sources, official migration guide not read (MEDIUM)
- FastAPI release notes via search (0.160.0, 0.162.0 breaking changes) (MEDIUM)
- UNVERIFIED: Starlette `TestClient` httpx/httpx2 requirement; httpx2 behaviour parity with httpx on the four sources; exact SQLite version inside `python:3.14-alpine3.24` (run `docker run --rm <image> python -c "import sqlite3;print(sqlite3.sqlite_version)"` in phase 3/4 before pinning); python-build-standalone bundled SQLite in the 20261110 release.

---
*Stack research for: GLI self-hosted index service*
*Researched: 2026-11-16*
