---
phase: quick-261213-tnc
plan: 01
type: execute
wave: 1
depends_on: []
files_modified:
  - src/gli/api.py
  - tests/service/test_svc_chart_gzip.py
  - docs/DECISIONS.md
autonomous: true
requirements: [RA-3]

estimate:
  tokens: 60000
  raw_tokens: 60000
  tasks: 2
  confidence: low   # estimate-calibration returned factor 1, sample_count 0, confidence low (run in this planning session)

must_haves:
  truths:
    - "A client whose Accept-Encoding offers gzip (the token gzip with no quality, or a quality above zero) receives GET / with Content-Encoding gzip, Vary Accept-Encoding and a Content-Length equal to the compressed length; the gunzipped bytes equal chart.page_html(...) encoded as utf-8 for the same nonce"
    - "A client that does not offer gzip (no header, empty, identity, deflate or br only, gzip;q=0, the wildcard, x-gzip, a malformed quality) receives the same body bytes as before this change (equal to chart.page_html(...) encoded as utf-8 for the same nonce) with no Content-Encoding; the only header added is Vary Accept-Encoding, which is correct for a page whose coding depends on the request"
    - "Content-Security-Policy (with its nonce), X-Content-Type-Options nosniff, Referrer-Policy no-referrer and Cache-Control no-store are the same on both codings; every response draws a fresh nonce, so compressed bytes differ per response (caching is not a goal), and for one nonce the compressed bytes are identical (the gzip header carries no clock)"
    - "Only the page is compressed: healthz, the /v1 JSON routes, the OpenAPI document, the per-print SVG, error bodies, the MCP POST replies and the MCP event stream never reach the compressor; the middleware stack holds no compressor; an MCP reply is byte-identical with and without gzip in the request"
    - "The 154-month five-series page served by the route is under 80,000 bytes gzipped (observed in planning about 63,650 of 1,946,982) and the budget guard still measures the uncompressed page with its limits 2,000,000 and 1,000,000 unchanged"
    - "src/gli/api.py changes only by the hunk of this plan (sha256 5d887a22...5c3c, plus 17 and minus 2 lines); src/gli/svg.py (462f7fd9...e826), src/gli/chart.py (efb658a7...ceda), 19 more pinned files, the four old chart script and style hashes and the two shift hashes are unchanged; the OpenAPI document, the operations and the stored charts are unchanged"
    - "docs/DECISIONS.md ends with the new dated heading and exactly one row, K195: the decision, what was built, what was observed and what was not run, and the open owner item (browser check of load time; Tailscale Serve unverified, nothing requested through it)"
  artifacts:
    - path: src/gli/api.py
      provides: "the q-aware gzip offer test, and the chart page route that compresses its own body and sets Vary and Content-Encoding"
      contains: "def _accepts_gzip"
    - path: tests/service/test_svc_chart_gzip.py
      provides: "12 test functions, 28 collected: the page in both codings, the header parity, the nonce, only-the-page, MCP and event stream untouched, the size ceiling, the OpenAPI document"
      contains: "def test_"
    - path: docs/DECISIONS.md
      provides: "K195 under the new dated heading"
      contains: "| K195 |"
  key_links:
    - from: src/gli/api.py
      to: src/gli/chart.py
      via: "chart_page builds body with chart.page_html and the policy with chart.page_csp(nonce) exactly as before; the compressed bytes are gzip.compress of the same utf-8 encoded body"
    - from: tests/service/test_svc_chart_gzip.py
      to: src/gli/api.py
      via: "TestClient raw reads of GET /, a spy on gzip.compress, the api module's secrets name replaced for a fixed nonce, the middleware list, raw ASGI calls of the MCP mount"
    - from: docs/DECISIONS.md
      to: .planning/quick/261213-tnc-compress-the-chart-page-response/261213-tnc-PLAN.md
      via: "K195 cites this plan as evidence and answers K185 item 2 and K192 item 2 (a transport that compresses) on the owner's ruling of 2026-12-13"
---

<objective>
Turn on transport compression for the chart page: `GET /` is sent gzip-compressed to a client whose Accept-Encoding offers gzip, and every other response of the service stays exactly as it is. Owner ruling of 2026-12-13 ("accept all suggestions"), on K185 item 2 and K192 item 2 (the page is about 1.9 MB at 154 months, grows about 14 KB per added month, and is highly repetitive svg that compresses about 30 to 1). The owner also approved the one small `src/gli/api.py` edit this needs; its sha256 pin moves from b30f6c97fac0544528e7c2e11c97d47aecad07758d0278ae2b5e62882ce00d24 to 5d887a2269843e530a6829e56caacf5c827edb669d5c12f7f6fc6a7932105c3c, a value derived in planning by drafting the exact edits in a scratch copy outside the repo (the five edits are in the interfaces section; the executor stops if its result does not hash to that value).

Purpose: the page the reader opens over the tailnet drops from about 1.9 MB to about 64 KB on the wire with no change to what the browser parses, no new dependency (the standard library `gzip` module) and no change to the security headers, the index, the stored charts, the operations, the OpenAPI document or the MCP transport.

Output: `src/gli/api.py` (one helper, one import pair, one route changed), `tests/service/test_svc_chart_gzip.py` (new), and K195 at the end of `docs/DECISIONS.md` under a new dated heading.

Owner requirements (O1 to O13), each covered below and in the source audit:
- O1 standard library or Starlette's built-in gzip only, no new dependency. O2 compress only GET / when the client sends Accept-Encoding with gzip; never the MCP endpoint, never streaming responses, never the JSON /v1 responses (page only). O3 correct Vary, Content-Encoding and a correct Content-Length for the compressed body. O4 the CSP, nonce and Cache-Control no-store headers preserved. O5 deterministic behaviour of the nonce per response. O6 a client without gzip gets the identical uncompressed bytes (pinned for the same nonce). O7 decide where (route or path-scoped middleware) with evidence from the code. O8 no change to the stored charts, the operations, the OpenAPI document or the security headers; the MCP transport byte-for-byte unaffected, with a test that the mounted MCP app and its streaming path do not go through the compressor. O9 measure the compressed size of the synthetic 154-month five-series page and record it as observed; the budget guard keeps measuring the uncompressed page (2,000,000 and 1,000,000 unchanged); a new test pins a compressed ceiling with headroom. O10 K195 (decision, what was built, observed versus not run, the open owner item). O11 the named gate. O12 two tasks, tracer first, executors do not run the full suite. O13 the api.py pin moves to a value derived by drafting the hunk in a scratch copy.

Planner resolutions (read before Task 1; each is recorded in K195 as a decision, without these labels):
- P1, where: in the route. Evidence from the code. The route `chart_page` (src/gli/api.py, the asset routes section) already builds one complete `str` body and returns one `HTMLResponse(body, headers={...})`; the compressed bytes and the headers belong to that one call. It is a plain `def`, which FastAPI runs in the thread pool, so compressing about 1.9 MB (about 11 ms at level 9 on the planning container) never runs on the event loop that also serves the MCP mount and the scheduler. Scope is by construction: only this route can reach the compressor, so the MCP mount (mounted last at "/"), the `/v1` JSON routes, the per-print svg and the error handlers cannot. A path-scoped wrapper would have to repeat the router's decision (method GET and path equal to "/") in a second place, as `_is_mcp_path` does for the guards, and keep it in step with the routes. Diff size, measured in scratch copies and not by estimate: the route-level hunk is +17 and -2 lines and q-aware; a path-gated wrapper around Starlette's built-in gzip middleware is +16 and -0 lines and decides by the substring test "gzip" in the header, so it would send gzip to a client that wrote gzip;q=0. The sizes tie; the tie is broken by scope by construction and by the quality test. The built-in middleware installed app-wide was also tried in a scratch copy: 15 of the 28 draft tests failed, among them both MCP eras and the only-the-page test (the middleware compresses the MCP replies and the JSON routes), which is why it is not used. Starlette's own responder does offload large bodies to a thread and excludes event streams, so the event-loop point is a reason for the route version only against a hand-rolled inline compressor, not against the built-in one; the scope and quality points stand.
- P2, which clients: a client "offers gzip" when Accept-Encoding contains the token gzip (case-insensitive) with no quality or a quality in the RFC 9110 form above zero, found by one compiled pattern. Not offered, so identity: no header, empty, identity, deflate or br or zstd only, gzip;q=0 and gzip;q=0.0, the wildcard, x-gzip, gzipx, a quality that is not 0 to 1 with at most three decimals (abc, nan, 1.5, 0.0005, -1), an extra parameter after the quality. Unclear means identity; the function never raises and never echoes the header.
- P3, coding: `gzip.compress(body.encode("utf-8"), compresslevel=9, mtime=0)`. Level 9 and a zero header clock. Measured in planning on the budget page (1,924,418 bytes): level 1 gives 119,312 bytes, level 6 gives 66,150, level 9 gives 63,080; medians of five runs on the planning container were about 4.0, 7.9 and 10.8 ms. The 3 KB gain over level 6 costs about 3 ms and the page build itself takes about 200 ms, so 9 is used (it is also gzip.compress's and the built-in middleware's default, written out so a library default cannot move the ceiling). `mtime=0` makes the bytes a pure function of the input; without it the same page differs between two seconds. Brotli needs a dependency and zstd is in the standard library only from Python 3.14 while `requires-python` is 3.12 and up, so neither is built (recorded in K195, not decided against forever).
- P4, headers: Vary Accept-Encoding on both codings (a response whose coding depends on a request header must say so, even with Cache-Control no-store); Content-Encoding gzip only on the compressed one; Content-Length is set by Starlette from the body it is given, so it is the compressed length. The four existing header lines are not touched by the diff.
- P5, identity path: the call is the same `HTMLResponse(<str body>, headers=...)` as before, so the body bytes equal `chart.page_html(...).encode("utf-8")` for the same nonce; the test pins this against a direct call of `chart.page_html`.
- P6, nonce: `secrets.token_urlsafe(16)` is still drawn once per response before the body is built, so the nonce, the CSP and the compressed bytes are per response; for a fixed nonce (the test replaces the `secrets` name inside `gli.api`) two compressed responses are equal.
- P7, tests: a new file, not edits of the three chart files; the existing page, context and shift tests already run through the compressed path (the TestClient sends Accept-Encoding gzip, deflate by default and decodes) and passed unedited in the planning scratch tree (468 passed, 1 skipped across nine files).
- P8, ceiling: 80,000 bytes gzipped for the route-served 154-month five-series page. Observed in planning 63,649 and 63,650 (the random nonce moves it by a byte), so the headroom is about 16,350 bytes or 25 per cent; level 3 (94,705 on the budget page) fails it, level 6 passes it. The guard is a regression guard on a fixed synthetic history, not a limit; nothing is raised without the owner. The two uncompressed budget limits stay where they are and keep measuring the uncompressed page, which the server still builds and the browser still parses.
- P9, out of scope and not built: compressing /v1 JSON (small, and the owner asked for the page only), the per-print svg, any MCP response; brotli and zstd; caching or ETag; HEAD and Range requests; a setting to turn compression off (the client decides by its header); a browser look at the page.
- P10, K195 is one row under the new heading `## 2026-12-13 — Chart page response compression`, appended after the last row of the file. The other quick task of the same day (261213-tnb) has merged: K193 and K194 are already at the end of `docs/DECISIONS.md` under `## 2026-12-13 — Backend rulings (owner, final backend pass)` (merge commit 89b7a28), so K195 is the next number and no textual conflict is expected. K193 and K194 are not written, edited or renumbered here.
- P11, coordination, for the orchestrator: the other quick task (261213-tnb) is merged and did not touch `src/gli/api.py`. Its plan quotes the old api.py sha256 b30f6c97...0d24 in its pin gates, its summary records "21 and 5 sha256 pins OK" at its own commit, and K178 quotes the old value as the one after the overlay change; those records are true for the commits they describe and are not edited. Once this change is merged the current value is 5d887a22...5c3c, so any later run of a 21-file pin command that still carries the old api.py value prints 20 instead of 21. No test, source file or guard under src, tests or research pins the old value (searched: the only hits outside `.planning/` are in `docs/DECISIONS.md`, row K178, a historical statement). Stale agent worktree copies under `.claude/worktrees/` also hold the old text; they are not part of this change and are not touched. This plan does not edit any earlier plan or summary.
- P12, base commit: the planner measured the final baselines at 89b7a28 (`Merge quick-261213-tnb: backend rulings, scheduler first-store hold, reader guard tests`), `git status` clean apart from this plan directory; an earlier measurement at 2882269 gave the same values except the line count and hash of `docs/DECISIONS.md` and the deselected count of the decision selection, which the other task's merge changed (the pinned source files, the chart files, the guard set and the scrub counts did not change). Every gate below that names 89b7a28 means the commit the executor starts from: record `git rev-parse HEAD` before the first edit and substitute it if it differs, and then the measured HEAD values of the file-set gates still apply because they count only changes made after that commit; a start commit that carries other merged work changes only the facts that depend on those files, so re-check the sha256 of `docs/DECISIONS.md` and the deselected count first.

Observed in planning (scratch copies under the scratchpad directory, nothing in the repo; the executor re-observes and records its own values, never these): route-served 154-month five-series page 1,946,982 bytes, gzipped 63,649 and 63,650 bytes (ratio 30.6); budget page `render(154, context=five_series())` 1,924,418 bytes, gzipped 63,080; no-context page 902,744 bytes, gzipped 41,926; one TestClient request took about 236 ms gzipped and 226 ms identity; draft tests 28 passed against the draft hunk and 23 of 28 failed against the unedited api.py (the five that pass at HEAD are the MCP, event stream, middleware stack and OpenAPI guards); mutation counts of failed tests in the draft file: no mtime 1, no Vary 11, substring test of the header 6, always compress 12, no Content-Encoding header 9, level 1 1, built-in middleware app-wide 15.

Unverified: everything about a browser (load time, decode, memory), Tailscale Serve (a reverse proxy that may add or strip a coding, unverified, nothing was requested through it), the OpenClaw host, a real client other than the in-process TestClient and httpx2 ASGI transport, the ratio on the real store (planning used synthetic ramp values), Python 3.14 and the Alpine zlib (planning ran 3.13.18; the compressed length can differ by a few bytes or per cent between zlib builds, which is why the ceiling has headroom and no test pins an exact length or the header bytes after the clock field).
</objective>

<execution_context>
@/home/user/glisy/.claude/gsd-core/workflows/execute-plan.md
@/home/user/glisy/.claude/gsd-core/templates/summary.md
</execution_context>

<context>
@.planning/STATE.md
@.claude/CLAUDE.md
@src/gli/api.py
@tests/service/test_svc_chart_page.py
@tests/service/svc_surfaces.py
@tests/service/test_svc_request_bounds.py

<interfaces>
Facts read from the tree and run in planning at 89b7a28 (`git status` showed only this plan's directory as untracked). Do not re-derive; re-check the pins before editing.

- sha256 at HEAD: `src/gli/api.py` b30f6c97fac0544528e7c2e11c97d47aecad07758d0278ae2b5e62882ce00d24 (439 lines); `src/gli/chart.py` efb658a76197eb0eef698865e2ed5e3ddd6349151ceda475a01f3a773837ceda; `src/gli/svg.py` 462f7fd94ec0d132e41c042bbdc2203f5beaef6d403ac33836965239d8a4e826; `tests/service/test_svc_chart_page.py` 66cc8e51896f97869f0e14f1e0e028acdaf09fac99776b8925f90fe8f1078c89; `tests/service/test_svc_chart_context.py` 23d255e1e397d00ec454b07115ab1ac83d4b093c05e5b6936e84cc9b6128036a; `tests/service/test_svc_chart_shift.py` ed3030fa27d6b3bcec5ac7134f258d4e9d5fd8141504432ddef05f78ac9dc89c; `docs/DECISIONS.md` 5de7077001fd1a364e321ff9b024938dd889b70b31863fe7e2b93d1386f51272 (351 lines, ends with row K194 under the heading `## 2026-12-13 — Backend rulings (owner, final backend pass)` and one newline; K193 and K194 are the other quick task's rows). The 21 pinned source files are listed in the pin command of Task 1; at HEAD that command with the old api.py value printed 21 and with the new value prints 20.
- Baselines run in planning with `.venv/bin/python -I -m pytest -q -p no:cacheprovider` (this form was run and works): the three chart files 255 collected (60 page, 90 context, 105 shift), 254 passed and 1 skipped (the skip is the overlay click scenario in the run without overlay buttons); the guard, contract surface, schema parity, phase 5 gate, docs and settings files 217 passed; the research guards 55 passed; `-m "not slow" -k "decision or phase_gate or docs"` 239 passed and 3365 deselected; `.venv/bin/ruff check src tests/service` passes; `.venv/bin/mypy` reports no issues in 68 source files; `.venv/bin/python -I research/phase0/scrub_check.py --tokens-only src/gli` reports 145 files scanned and 0 hits (the count varies with caches); the default scrub `research/phase0/scrub_check.py` reports 1013 files scanned and 0 hits with 1835 ALLOWED lines (the allow-list entries) and no HIT or BAD-ALLOWLIST line. The Task 1 and Task 2 commands below carry these values as their baselines.
- The route today (src/gli/api.py, `_add_asset_routes`): `def chart_page() -> HTMLResponse` with no request parameter; `_try_call` of history, status and methodology; `nonce = secrets.token_urlsafe(16)`; `body = chart.page_html(history=..., status=..., edges=None if methodology is None else methodology.band_edges, names=..., standing_line=disclaimer.STANDING_LINE, nonce=nonce, context=context_view.page_series(ops.settings))`; then `return HTMLResponse(body, headers={"Content-Security-Policy": chart.page_csp(nonce), "X-Content-Type-Options": "nosniff", "Referrer-Policy": "no-referrer", "Cache-Control": "no-store"})`. `Request` is already imported from fastapi. The middleware list (`app.user_middleware`) holds exactly `_SecurityHeaders`, `_HostGuard`, `_BodyCap`, `_QueryTokenGuard`. The MCP app is mounted last at "/" with `streamable_http_path` "/mcp", stateless, JSON replies.
- THE API.PY EDITS. Apply these six edits to `src/gli/api.py` with the Edit tool, each OLD text exactly once in the file, in this order; indentation is part of the text; no OLD or NEW text has a trailing newline or trailing spaces. After the six edits `sha256sum src/gli/api.py` must print 5d887a2269843e530a6829e56caacf5c827edb669d5c12f7f6fc6a7932105c3c and `git diff --numstat` for the file must print 17 and 2. Planning applied exactly these six pairs to a copy of HEAD api.py and got that sha, and then ran ruff, mypy and the draft tests on it. If the sha differs, stop and report the sha and the diff; do not edit the text to make it match.

EDIT 1 OLD:
```text
import contextlib
import inspect
```
EDIT 1 NEW:
```text
import contextlib
import gzip
import inspect
```
EDIT 2 OLD:
```text
import logging
import secrets
```
EDIT 2 NEW:
```text
import logging
import re
import secrets
```
EDIT 3 OLD:
```text
        return text, "rendered"


def _add_asset_routes(
```
EDIT 3 NEW:
```text
        return text, "rendered"


GZIP_OFFER = re.compile(r"(?:^|,)\s*gzip\s*(?:;\s*q=(0(?:\.\d{0,3})?|1(?:\.0{0,3})?))?\s*(?:,|$)", re.IGNORECASE)


def _accepts_gzip(header: str | None) -> bool:
    """True when an ``Accept-Encoding`` value offers gzip with a quality above zero; anything unclear is no."""
    found = GZIP_OFFER.search(header or "")
    return found is not None and float(found[1] or 1) > 0


def _add_asset_routes(
```
EDIT 4 OLD:
```text
    def chart_page() -> HTMLResponse:
```
EDIT 4 NEW:
```text
    def chart_page(request: Request) -> HTMLResponse:
```
EDIT 5 OLD:
```text
        return HTMLResponse(
            body,
            headers={
```
EDIT 5 NEW:
```text
        # this page only: the one place that holds the whole body, and a sync route runs in the thread pool
        packed = _accepts_gzip(request.headers.get("accept-encoding"))
        return HTMLResponse(
            gzip.compress(body.encode("utf-8"), compresslevel=9, mtime=0) if packed else body,
            headers={
```
EDIT 6 OLD:
```text
                "Cache-Control": "no-store",
            },
```
EDIT 6 NEW:
```text
                "Cache-Control": "no-store",
                "Vary": "Accept-Encoding",
                **({"Content-Encoding": "gzip"} if packed else {}),
            },
```

- Test harness facts, all observed in planning in scratch (the new test file is written from these and the Task descriptions, nothing is imported from another test file):
  - The TestClient (`svc_surfaces.rest_client`) sends `Accept-Encoding: gzip, deflate` by default and the client decodes, so `response.content` and `response.text` are always the decoded page. To read the raw body use `client.stream("GET", path, headers=...)` and `b"".join(response.iter_raw())` inside the `with`; `response.headers` is available there; for a request with no Accept-Encoding header at all call `client.headers.pop("accept-encoding", None)` first (the helper `fetch(client, path, accept_encoding)` of the draft did both and returned `(status, headers, raw)`).
  - Fixed nonce: `monkeypatch.setattr(api, "secrets", types.SimpleNamespace(token_urlsafe=lambda _n: NONCE))` where `api` is the module `gli.api` (it holds `import secrets`). Use a 22-character literal with upper-case letters, for example the draft's "FIXEDNONCE0123456789ab": never a 32-character lower-case alphanumeric literal, the token scrub pattern token32 matches those.
  - Expected page: with `ops = Ops(load_settings({}, db=db, methodology=Path(repo_root) / METHODOLOGY), context(FakeClock()), operations=...)` and `methodology = ops.call("methodology", {})`, the bytes are `chart.page_html(history=ops.call("history", {}), status=ops.call("status", {}), edges=methodology.band_edges, names=methodology.band_names, standing_line=disclaimer.STANDING_LINE, nonce=NONCE, context=view.page_series(ops.settings)).encode("utf-8")` (`view` is `gli.context.view`); planning observed the identity response equal to this.
  - World: `combined_world` and `world_copy` fixtures exactly as `tests/service/test_svc_chart_page.py` (module-scope `world`, per-test `db`), `HOSTS = ("127.0.0.1:*",)`, `build_app(ops, allowed_hosts=HOSTS)`, and `with rest_client(app) as client:` so the lifespan runs.
  - Compressor spy: a fixture that wraps `gzip.compress` (`monkeypatch.setattr(gzip, "compress", spy)`, the spy appends `len(data)` to a list and delegates); `gli.api` calls `gzip.compress` through the module, so the patch is seen.
  - MCP raw posts: as `_post_mcp` in `tests/service/test_svc_request_bounds.py`: `httpx2.AsyncClient(transport=httpx2.ASGITransport(app=app), base_url=BASE_URL)` inside `app.router.lifespan_context(app)`, run with `asyncio.run`; headers Content-Type application/json, Accept "application/json, text/event-stream", MCP-Protocol-Version; protocol 2025-11-25 posts an `initialize` message, protocol 2026-07-28 posts a `tools/list` message with the `_meta` protocol keys and the header `Mcp-Method: tools/list` (write `initialize_body` out the same way that file does). Planning observed 200 with 1,164 bytes (2025 era) and 29,020 bytes (2026 era), identical with and without gzip in Accept-Encoding, no Content-Encoding and no Vary.
  - MCP event stream: `GET /mcp` with `Accept: text/event-stream` and the default 2025 protocol header opens a stream that stays open. Do not request it through `httpx2.ASGITransport` (planning observed that call never returned). The SDK sends `http.response.start` only with the first event, a ping (15 s) or the disconnect, so the draft harness runs the ASGI app as an asyncio task with a hand-built scope (type http, method GET, path /mcp, headers as lower-case byte pairs including Host 127.0.0.1:8080), a `receive` that waits on an event and then returns `http.disconnect`, a `send` that records messages; it sleeps 0.3 s, sets the event, awaits the task (timeout 10 s) and returns the recorded `http.response.start` after asserting one exists. Planning observed status 200, content-type text/event-stream and no content-encoding and no vary (the 2026 era answers 405, so use the default header). The mounted app needs the lifespan, as for the posts.
  - 154-month world for the size test: copy these functions verbatim from `tests/service/test_svc_chart_shift.py` (test files do not import one another): `months_from`, `ramp`, `five_series`, `synthetic_points`, `long_history_operations`. Then `monkeypatch.setattr(view, "page_series", lambda _settings: five_series())` (the route calls `context_view.page_series(...)` through the module) and `make_ops(db, repo_root, operations=long_history_operations(154))`. Planning observed 1,946,982 bytes plain and 63,649 and 63,650 gzipped, 142 one year windows and 8 five year windows (`<div class="span win"` 150 times).
  - ruff: the third-party import block holds pytest and the `svc_*` helper modules in alphabetical order, then a blank line, then the `gli` imports (as `tests/service/test_svc_chart_page.py`); an unused loop variable is flagged (B007), name it with a leading underscore.
- Source audit (GOAL / REQ / RESEARCH / CONTEXT):
  - GOAL (owner request): transport compression of the chart page, page only, standard library or built-in, correct headers (Task 1); where, with evidence (objective P1 and K195, Task 2); only the page, MCP and streams untouched (Task 2); sizes measured and a ceiling pinned (Task 2); K195 and the named gate (Task 2); the pin moved with a derived value (Task 1).
  - REQ RA-3: the embedded HTML chart page; no requirement text changes.
  - RESEARCH: none for this task; the planning measurements above stand in for it.
  - CONTEXT (K185 item 2 and K192 item 2 offered a transport that compresses, K177, K178, K183, K190 to K192 for the page rules and the budget guard, D8 for the names, the owner ruling of 2026-12-13): O1 stdlib gzip (Task 1); O2 and O8 (Tasks 1 and 2); O3 to O6 (Task 1); O7 (objective P1, K195); O9 (Task 2); O10 and O11 (Task 2); O12 (the shape of this plan); O13 (Task 1). No deferred idea is planned: shifting 10y or Max, a script-drawn window, finer 5y steps and the other seeds are not touched.
</interfaces>
</context>

<tasks>

<task type="tracer" tdd="true">
  <name>Task 1: gzip on GET / for a gzip-accepting client, end to end (the api.py edits, the moved pin, the first 21 tests)</name>
  <files>src/gli/api.py, tests/service/test_svc_chart_gzip.py</files>
  <precondition>`git status --short` prints nothing and the pin command of this task printed 21 with the old api.py value at the start commit (the baseline sub-step below runs it)</precondition>
  <reversibility rating="reversible">one route's coding and one header; reverting the six edits restores the page bytes and the pin b30f6c97...0d24</reversibility>
  <read_first>src/gli/api.py (the imports, `_add_asset_routes`, the guards and `build_app`), tests/service/test_svc_chart_page.py (helpers `make_ops`, `get`, `nonces`, the world fixtures), tests/service/svc_surfaces.py (`rest_client`), the interfaces section of this plan (the six edits and the test harness facts)</read_first>
  <behavior>
    - A gzip-accepting client gets 200, Content-Encoding gzip, Vary Accept-Encoding, a Content-Length equal to the raw compressed length, a body that starts with the gzip magic bytes 1f 8b, and `gzip.decompress(raw)` equal to the directly built page for the pinned nonce; Content-Type is text/html; the CSP equals `chart.page_csp(NONCE)`, Cache-Control is no-store, X-Content-Type-Options nosniff, Referrer-Policy no-referrer.
    - Each of these Accept-Encoding values (header absent, empty, identity, "deflate, br", "gzip;q=0", "gzip;q=0.0", "gzip ; q=0", "*", "x-gzip", "gzip;q=abc") gets the raw body equal to the directly built page, no Content-Encoding, Content-Length equal to its length, Vary Accept-Encoding and the pinned CSP.
    - Each of these values ("gzip", "GZIP", " gzip ", "gzip, deflate", "deflate, gzip;q=1.0, br", "gzip; q=0.5", "br;q=1.0, gzip;q=0.1") gets Content-Encoding gzip and a body that decompresses to the directly built page.
    - `api._accepts_gzip` over a table: None, "", "identity", "x-gzip", "gzipx", "xgzip", "*", "br, zstd", "gzip;q=0", "gzip;q=0.0", "gzip;q=-1", "gzip;q=abc", "gzip;q=nan", "gzip;q=1.5", "gzip;q=0.0005", "gzip;level=1", "gzip;q=0.5;x=1" and "gzip;q=0, gzip" are false; "gzip", "GZIP", " gzip ", "deflate,gzip", "gzip;q=1", "gzip;q=1.000", "gzip;q=0.001", "GZIP;Q=0.5" and "br;q=1.0, gzip;q=0.1" are true.
    - The header sets of the two codings for the same nonce are equal except Content-Encoding and Content-Length, and the compressed response has exactly one header the identity response lacks (Content-Encoding).
    - For a fixed nonce two compressed responses are byte-equal and bytes 4 to 8 of the stream (the gzip clock field) are zero; with the real `secrets` two compressed responses differ, each CSP nonce is the nonce of the `script` element in its own decoded body, and Cache-Control stays no-store on both.
  </behavior>
  <action>
    Baseline first, before any edit, and stop if any value differs (the pins would be stale): record the start commit with `git rev-parse HEAD` (the planner measured 89b7a28); `git status --short` is empty; run the pin command of this task's verify list with the OLD api.py value b30f6c97fac0544528e7c2e11c97d47aecad07758d0278ae2b5e62882ce00d24 in place of the new one (swap the one value; the planning run printed 21); the three chart files pass (254 passed, 1 skipped); `grep -c 'add_middleware' src/gli/api.py` prints 4.

    Red step (tracer-first, per `workflow.tdd_mode` off but this task is `tdd="true"`): create `tests/service/test_svc_chart_gzip.py` with the module docstring (what it covers, offline, the expected page produced by direct calls of `chart.page_html` with the pinned nonce, never read back from the route), the imports, the fixtures (`world`, `db`, `fixed_nonce`, `compress_calls` spy, which Task 2 also uses), the helpers `make_ops`, `make_app`, `fetch`, `expected_page`, and exactly the six test functions of the behavior list, named: `test_a_gzip_client_gets_a_compressed_page_whose_bytes_are_the_page`, `test_a_client_without_gzip_gets_the_uncompressed_page_byte_for_byte` (parametrised over the ten values), `test_every_form_that_offers_gzip_gets_the_compressed_page` (seven values), `test_accepts_gzip_reads_the_header_value_by_token_and_quality`, `test_the_headers_of_both_encodings_are_the_same_but_the_encoding_and_the_length`, `test_one_nonce_gives_one_compressed_body_and_a_fresh_nonce_a_fresh_one`. That is 21 collected tests. Run the file against the unedited api.py: all 21 must fail (planning observed 21 of 21; one failing for the right reason is the missing Content-Encoding or the missing Vary or the missing `_accepts_gzip`). Record the printed counts.

    Green step: apply the six edits of the interfaces section to `src/gli/api.py` per O1 (standard library only: the import is `gzip` and `re`, both standard library; no dependency, no change to pyproject.toml or uv.lock), O2 and O3 (one route, the coding decided by `_accepts_gzip`, Content-Encoding and Vary set, Content-Length left to Starlette), O4 (the four existing header lines are untouched by the hunk), O5 and O6 (the nonce is drawn once before the body as before; the identity call keeps the str body), per P1 to P6. Check `sha256sum src/gli/api.py` prints 5d887a2269843e530a6829e56caacf5c827edb669d5c12f7f6fc6a7932105c3c and `git diff --numstat 89b7a28 -- src/gli/api.py` prints 17 and 2; if either differs stop and report both outputs, do not adjust the text. Do not add a compression middleware, do not touch the guards, `build_app`, the MCP mount, the error handlers, any operation or `chart.py`, and do not edit any existing test.

    Then run the new file (21 passed), the existing page file (60 passed; it now runs through the compressed path because the TestClient offers gzip), ruff, mypy and the gates of the verify list. Fix only the new test file if ruff reports an import-order or unused-variable finding. Commit the two files (message in the repo's `feat(quick-261213-tnc): ...` style).
  </action>
  <verify>
    <automated>.venv/bin/python -I -m pytest -q -p no:cacheprovider tests/service/test_svc_chart_gzip.py   # [HEAD=error:4 EXPECT: 21 passed, 0 failed (at the unedited api.py the same 21 failed in planning: 21 of 21)]</automated>
    <automated>.venv/bin/python -I -m pytest -q -p no:cacheprovider tests/service/test_svc_chart_page.py   # [HEAD=60 passed EXPECT 60 passed] the existing page tests through the compressed path, unedited</automated>
    <automated>printf '%s  %s\n' 462f7fd94ec0d132e41c042bbdc2203f5beaef6d403ac33836965239d8a4e826 src/gli/svg.py 5d887a2269843e530a6829e56caacf5c827edb669d5c12f7f6fc6a7932105c3c src/gli/api.py 71f6e814b839fcb9f0181b2f23e20f7107da728141d14e242682bd91fed36e59 src/gli/connectors/fred.py 5fa61a0183de9805d5b2d0e0d7d92603436fc71d74d0b15eeea5e91cb6d30b39 src/gli/connectors/__init__.py c06efd13f952bf426822e1f91ed6b83b36146f40b5ce11b5774dc1a862c9eb26 src/gli/store/schema.py 00a25827b3dfe0ac5af38593fe064430b4b1d847861f0fd69c7c37e0f3e7a65d src/gli/store/db.py 1135de58e9f4f7a1fb3a2baa2cc8c9d525dc60402150423dbc5d6b9d020bafa9 src/gli/store/integrity.py 1d83493a37a968b12d1602f75d368ff06c1709ecc4d61bf17485e4dd082c509c src/gli/verify.py 41deb171dafc13d93690885842bb60849ac877292879ac191ddf5f5506499f5e src/gli/operations.py 0da01c3f5afd321ebad948d037265889004d94bb20a31dff16fcc0af89301519 src/gli/prints.py 34b6ee610e22b419e111ff72b969673cda3795ddd599c564a5ea5c5ed2c2dd9d src/gli/connectors/base.py e6b1104bba0051e832010c5b447cfaa6ec0c94a9e9e3fac282519b18907ba028 src/gli/httpclient.py c1d91aa87f45d57acbfb1fd61e3dc372541fb2a136bfd950d96efae41f62acff src/gli/context/store.py 28e9a8029e0d64d60ff0e41bf9e5255f68fb9074d7eda0d4d11f292f5b2b0033 src/gli/context/fred_context.py befb6ea77d2f82cae22688599562fee36541395e7d2a926b1b7963e532e9656e src/gli/config.py d1f29ecb893e0b32be0496582b63b96d07da5949f10901a08e43be6e9b06512f src/gli/runner.py 829914ba3fa4d4a5000bc2773fc91bd2c99202f8d333775ccc36797a1ceaec8f src/gli/connectors/ecb.py 46455f456264af931e24286f3458cb4507df490d50e76a31dca8944a66b30f7c src/gli/connectors/parsers.py 3fa2b5043c813be0c4efd4c6c05ce1478ef440878880786bdc9c396f7675c6fa src/gli/context/view.py 8a949d8ea3ae5dc964428c5343000d794ede8096470bc3f1729eb3161c15c37e src/gli/context/refresh.py 04a1e0101c6992919b7ba2707358596dcf8b4e3a0e379e261f04976455e8a624 src/gli/context/yahoo_context.py | sha256sum -c - | grep -c ': OK$'   # [HEAD=20 EXPECT==21 @89b7a28 GUARD MUTATION: any edit to one of the 21 files other than the intended api.py hunk, or any change to the api.py hunk, drops the count; with the old api.py value HEAD prints 21] svg.py, api.py at its new pin and 19 more</automated>
    <automated>printf '%s  %s\n' efb658a76197eb0eef698865e2ed5e3ddd6349151ceda475a01f3a773837ceda src/gli/chart.py | sha256sum -c - | grep -c ': OK$'   # [HEAD=1 EXPECT==1 @89b7a28 GUARD MUTATION: any edit to src/gli/chart.py drops the count] the page module is untouched</automated>
    <automated>grep -c 'gzip\.compress' src/gli/api.py   # [HEAD=0 EXPECT==1 @89b7a28] exactly one compression call site</automated>
    <automated>grep -c 'GZipMiddleware' src/gli/api.py   # [HEAD=0 EXPECT==0 @89b7a28 GUARD MUTATION: adding the built-in gzip middleware to src/gli/api.py makes the count non-zero]</automated>
    <automated>grep -c 'add_middleware' src/gli/api.py   # [HEAD=4 EXPECT==4 @89b7a28 GUARD MUTATION: adding any middleware to the app makes the count 5 or more]</automated>
    <automated>n=$(git diff --numstat 89b7a28 -- src/gli/api.py) && { test "$(printf '%s' "$n" | cut -f1,2)" = "$(printf '17\t2')" && echo 1 || echo 0; }   # [HEAD=0 EXPECT==1 @89b7a28] the hunk is 17 lines added and 2 removed</automated>
    <automated>out=$(git diff --name-only 89b7a28 -- src) && printf '%s\n' "$out" | grep -v '^src/gli/api\.py$' | sed '/^$/d' | wc -l   # [HEAD=0 EXPECT==0 @89b7a28 GUARD MUTATION: any changed or new source file other than api.py makes the count non-zero]</automated>
    <automated>test "$(.venv/bin/python -I -c "import hashlib;from gli import chart;h=lambda t:hashlib.sha256(t.encode()).hexdigest();print(h(chart._script('n')),h(chart._script('n',context=True)),h(chart.STYLE),h(chart.CONTEXT_STYLE),h(chart.SHIFT_STYLE),h(chart._script('n',shift=True)))")" = "b15c70994d7fb8a7139475e94afba37cd8a7d294fccbd4ea2bad5874a1cc5f54 4bec74e04dcb67962e7f3fa7749988da5d5a3a225c4308a7ca15379590c733eb 6c041664efff8c6c0abe5c82c9d31fee6a8d246b5b506b3769a2e8d5f129067a 4daf71db91ba1dcbeb132c7ff73f9adf0dfda7cd198a7676695eab5b605d5e82 48d259c11960e173d0fbe7d155d91a6f3368513c3437ceeffb7ec8e558e0b34e 00f7d28d451d7d50f6edae1702f278ee3a1942227a14ce628f5ff93bab31f911" && echo 1 || echo 0   # [HEAD=1 EXPECT==1 @89b7a28 GUARD MUTATION: any edit that changes a chart script or style makes the printed value 0] the plain, context and shift scripts and styles</automated>
    <automated>.venv/bin/ruff check src tests/service   # [HEAD=All checks passed EXPECT pass]</automated>
    <automated>.venv/bin/mypy   # [HEAD=no issues in 68 source files EXPECT no issues in 68 source files]</automated>
  </verify>
  <done>A gzip-accepting client gets GET / compressed with the right headers and a body that decompresses to the directly built page; every other client gets the same bytes as before plus Vary; the 21 new tests fail at the unedited api.py and pass after the six edits; the six edits give the planned sha256 and the planned 17 and 2 line counts; the other 20 pinned files, chart.py and the chart script and style hashes are unchanged; the existing page file passes unedited; ruff and mypy pass; committed.</done>
</task>

<task type="auto">
  <name>Task 2: only the page is compressed, MCP and its stream untouched, the size measured and ceilinged, K195, the named gate</name>
  <files>tests/service/test_svc_chart_gzip.py, docs/DECISIONS.md</files>
  <read_first>tests/service/test_svc_chart_gzip.py (as committed by Task 1), tests/service/test_svc_request_bounds.py (`_post_mcp`, `initialize_body`), tests/service/test_svc_chart_shift.py (the five helper functions to copy, the budget test), docs/DECISIONS.md (the tail from the K190 heading to the end, which now includes the K193 and K194 block under `## 2026-12-13 — Backend rulings (owner, final backend pass)`, and the K185, K190 to K192 rows for the style), the interfaces section of this plan (harness facts, K195 outline below)</read_first>
  <behavior>
    - With a spy on `gzip.compress`: requests with Accept-Encoding gzip to /healthz, /v1/latest, /v1/history, /v1/status, /v1/methodology, /openapi.json, the per-print svg of the latest history point and the unknown path /v1/nope answer 200 or 404 with neither Content-Encoding nor Vary and a body that does not start with 1f 8b, and the spy has no call; then GET / with identity leaves the spy at no call and GET / with gzip makes exactly one call.
    - `app.user_middleware` holds no class whose module or name contains gzip or compress (lower-cased), and holds some middleware (the list is not empty).
    - For each protocol era the MCP post with Accept-Encoding identity and with gzip answers 200 with equal bodies longer than 100 bytes, neither response has Content-Encoding or Vary, and the spy has no call.
    - The MCP event stream request (GET /mcp, Accept text/event-stream, Accept-Encoding gzip) records a `http.response.start` with status 200, a content-type that starts with text/event-stream and neither content-encoding nor vary, and the spy has no call.
    - The 154-month five-series page served by the route is under 2,000,000 bytes plain (the budget guard's own limit, restated), has 150 `<div class="span win"` windows, its gzipped raw body is under the ceiling 80,000 and equals its Content-Length, decompresses to the plain body, and the plain body equals the directly built page; the test prints the plain and gzipped sizes and the ratio.
    - The OpenAPI document lists exactly the operation paths, none of the asset routes, and contains none of the words gzip, accept-encoding or content-encoding (lower-cased text of the dumped document).
  </behavior>
  <action>
    Extend `tests/service/test_svc_chart_gzip.py` with exactly six more test functions (seven collected, 28 in all), named: `test_nothing_but_the_page_goes_through_the_compressor`, `test_the_middleware_stack_has_no_compressor`, `test_the_mcp_mount_answers_the_same_bytes_with_and_without_gzip_in_the_request` (parametrised over the two protocol eras), `test_the_mcp_event_stream_is_not_compressed_either`, `test_the_compressed_page_of_154_months_with_five_series_stays_under_its_ceiling`, `test_the_openapi_document_says_nothing_about_encodings_and_lists_no_asset_route`; module constants `COMPRESSED_CEILING = 80_000` and `UNCOMPRESSED_CEILING = 2_000_000` with a comment that the first was chosen from the planning observation of about 63,650 bytes with about 25 per cent headroom, that it is a regression guard on a fixed synthetic history and not a limit, and that the second restates the budget guard of `tests/service/test_svc_chart_shift.py`, which is not edited; the copied world helpers named in the interfaces; the harness for the event stream (per the interfaces, with the 0.3 second pause). Per O2 and O8 these tests are the proof that the mounted MCP app, its JSON replies and its stream, and every JSON and svg route, do not go through the compressor. Do not edit `tests/service/test_svc_chart_shift.py`, `tests/service/test_svc_chart_page.py` or `tests/service/test_svc_chart_context.py`: the budget guard keeps measuring the uncompressed page with 2,000,000 and 1,000,000 as they are.

    Run the file with `-s` and write the printed page bytes, gzipped bytes and ratio down; they are the observed sizes for K195. Also run the read-only measurement command of the verify list (the budget page at levels 1, 6 and 9) and record its output; if the observed gzipped size of the route page is not under 80,000 or is above 76,000, stop and report it instead of moving the ceiling.

    Mutation checks (O11, evidence that the tests bite). Copy `src/gli/api.py` to a temporary directory outside the repository first and record its sha256 (it must be 5d887a22...5c3c). For each mutation: edit `src/gli/api.py` in place, run `.venv/bin/python -I -m pytest -q -p no:cacheprovider tests/service/test_svc_chart_gzip.py`, record the printed failed count and the names of the failing tests, restore the file from the copy and check the sha256 again before the next mutation. Mutations: (1) remove the `mtime=0` argument; (2) remove the `"Vary": "Accept-Encoding"` line; (3) replace the body of `_accepts_gzip` by a test that the lower-cased header merely contains the text gzip; (4) change `if packed else body` to always compress; (5) remove the Content-Encoding line of the header dict; (6) change `compresslevel=9` to 1; (7) add the built-in Starlette gzip middleware to the app at the end of `build_app` (import it inside the function for the mutation only). Planning observed these failed counts in its draft file: 1, 11, 6, 12, 9, 1 and 15; the executor records its own, and each mutation must fail at least one test, and mutations 1, 6 and 7 must fail the nonce test, the ceiling test and the MCP tests respectively. The final sha256 of `src/gli/api.py` must equal the planned value after the last restore.

    Then write K195 (O10). Append to the end of `docs/DECISIONS.md`, as it stands when this task runs (at 89b7a28 the file ends with the other quick task's K194 row; if the file's last row is not K194, stop and report what it is; never edit, move or renumber K193, K194 or any existing line): one blank line, the heading `## 2026-12-13 — Chart page response compression`, a blank line, the one-line intro `Row K195 continues the numbering after K194. This heading is outside every phase lint.`, a blank line, the table header lines `| # | Decision | Reason |` and `|---|---|---|`, then the single row, ending with exactly one newline and no blank line after it. The row has three cells separated by the three-character separator space bar space, and no cell contains that separator or a pipe. The Decision cell is one paragraph in the style of K190, in this order, each statement either observed in this session (with the command and the count as printed) or labelled as a planning observation not repeated here:
      1. `**Decision (owner ruling of 2026-12-13, "accept all suggestions", on K185 item 2 and K192 item 2) and change: the chart page GET / is sent gzip-compressed to a client that offers gzip, and nothing else is compressed; src/gli/api.py changed by a small hunk and its sha256 pin moved, and src/gli/svg.py, src/gli/chart.py, the stored charts, the operations and the OpenAPI document are unchanged.**`
      2. What a client sees: the offer test (token gzip with no quality or a quality above zero; gzip;q=0, the wildcard, x-gzip, malformed qualities and no header get identity), Content-Encoding gzip, Content-Length of the compressed body, Vary Accept-Encoding on both codings (the one header added to the identity response, while its body bytes are equal to the directly built page for the same nonce, pinned), the CSP, nosniff, no-referrer and no-store headers equal on both codings, a fresh nonce per response so compressed bytes differ per response and caching is not a goal, bytes equal for one nonce because the header clock is zero.
      3. Where and why: the route, with the evidence of objective P1 (one complete body in hand, a sync route in the thread pool, scope by construction, the measured diff sizes +17 and -2 against +16 and -0 for a path-gated wrapper around the built-in middleware, the quality test, the app-wide variant failing 15 draft tests), labelled as measured in planning scratch copies unless the executor repeated them (the executor repeats mutation 7 and records its count).
      4. The pin: api.py sha256 before b30f6c97fac0544528e7c2e11c97d47aecad07758d0278ae2b5e62882ce00d24 and after the value printed by `sha256sum`, the numstat as printed, svg.py at 462f7fd94ec0d132e41c042bbdc2203f5beaef6d403ac33836965239d8a4e826 and chart.py at efb658a76197eb0eef698865e2ed5e3ddd6349151ceda475a01f3a773837ceda unchanged, the 21 pinned files as the command printed.
      5. The coding and the size: level 9, zero header clock, the level table of the measurement command (as printed), the page bytes and gzipped bytes and ratio printed by the size test, the ceiling 80,000 and the headroom computed from the printed value, the budget limits 2,000,000 and 1,000,000 unchanged and still measuring the uncompressed page; planner arithmetic, labelled as such and not measured: the live page grows about 14 KB per added month and compresses about 30 to 1, so about 0.5 KB per month on the wire.
      6. Observed in this session (each command with the count as printed): the new file (28 expected), the three chart files, the 217-test guard set, the research guards, the decision selection, ruff, mypy, the source token scrub, the allow-list scrub counts, the pin and hash commands, the seven mutation checks with their counts. Stated plainly: the tests of Task 1 were run red first against the unedited api.py (counts as printed) and the guard tests of Task 2 pass at the unedited api.py by design (they pin what must not change).
      7. Not run: the full not-slow suite and the scrub of the fixture roots (left to the orchestrator), any browser, any request through Tailscale Serve or to the OpenClaw host, any real client, Python 3.14 and the Alpine zlib.
      8. `Open for the owner (not decided here):` (a) a browser check of the load time of the real page over the tailnet and of the page over a phone-sized connection: the wire size drops, the parse and render work of the decoded page does not; (b) Tailscale Serve is a reverse proxy that may add, strip or re-encode a coding: unverified, and nothing was requested through it; (c) brotli (a dependency) and zstd (standard library only from Python 3.14) were not built; (d) the uncompressed guards 2,000,000 and 1,000,000 are untouched and the headroom K192 recorded for the live page still applies to the server's build and the browser's parse; whether to raise them is an owner choice; (e) earlier plans and K178 quote the old api.py sha256 as the value at their commits; the current value is the one printed by `sha256sum` here, and a later run of an older 21-file pin command prints 20 until its api.py value is updated (objective P11).
    The Reason cell cites the owner ruling and K185, K190 to K192, and the evidence paths `src/gli/api.py`, `tests/service/test_svc_chart_gzip.py` and `.planning/quick/261213-tnc-compress-the-chart-page-response/261213-tnc-PLAN.md`. Never write either of the two trademarked dollar-index names (D8); the row says synthetic dollar index if it needs the pillar at all (it does not).

    Finally run the named gate of the verify list in full and record each printed result. Do not run the full suite. Commit the two files.
  </action>
  <verify>
    <automated>.venv/bin/python -I -m pytest -q -s -p no:cacheprovider tests/service/test_svc_chart_gzip.py   # [HEAD=21 passed after Task 1 EXPECT: 28 passed, 0 failed, 0 skipped; the -s output prints the page and gzipped byte counts for K195]</automated>
    <automated>grep -c '^def test_' tests/service/test_svc_chart_gzip.py   # [HEAD=error:2 EXPECT==12 @89b7a28]</automated>
    <automated>.venv/bin/python -I -m pytest -q -p no:cacheprovider tests/service/test_svc_chart_page.py tests/service/test_svc_chart_context.py tests/service/test_svc_chart_shift.py   # [HEAD=254 passed, 1 skipped (255 collected) EXPECT all pass, 255 collected, at most 1 skipped] the chart page, context and shift files, unedited, through the compressed path</automated>
    <automated>.venv/bin/python -I -m pytest -q -p no:cacheprovider tests/service/test_svc_guards.py tests/service/test_svc_contract_surfaces.py tests/service/test_svc_schema_parity.py tests/service/test_svc_phase5_gate.py tests/service/test_svc_docs_commands.py tests/service/test_svc_settings_p5.py   # [HEAD=217 passed EXPECT 217 passed] guard, contract surface, schema parity, phase 5 gate, docs and settings</automated>
    <automated>.venv/bin/python -I -m pytest -q -p no:cacheprovider research/phase2/tests/test_guards_phase3.py research/phase0/tests/test_no_returns_data.py research/phase1/tests/test_guards_phase1.py   # [HEAD=55 passed EXPECT 55 passed] the equity-id and closed-root guards</automated>
    <automated>.venv/bin/python -I -m pytest -q -p no:cacheprovider -m "not slow" -k "decision or phase_gate or docs"   # [HEAD=239 passed, 3365 deselected EXPECT all pass, 239 selected] the decision selection</automated>
    <automated>.venv/bin/ruff check src tests/service   # [HEAD=All checks passed EXPECT pass]</automated>
    <automated>.venv/bin/mypy   # [HEAD=no issues in 68 source files EXPECT no issues in 68 source files]</automated>
    <automated>.venv/bin/python -I research/phase0/scrub_check.py --tokens-only src/gli   # [HEAD=145 files scanned, 0 hits (the scanned count varies with compiled caches) EXPECT 0 hits] the token scrub</automated>
    <automated>.venv/bin/python -I research/phase0/scrub_check.py | grep -c '^ALLOWED'   # [HEAD=1835 EXPECT==1835 GUARD MUTATION: a new allow-list entry or a new un-allowlisted match changes the count or adds a HIT line] the allow-list is unchanged</automated>
    <automated>.venv/bin/python -I research/phase0/scrub_check.py | grep -c -E '^(HIT|BAD-ALLOWLIST)'   # [HEAD=0 EXPECT==0 GUARD MUTATION: a secret-shaped literal in a scanned file, or a stale allow-list entry, makes the count non-zero]</automated>
    <automated>printf '%s  %s\n' 462f7fd94ec0d132e41c042bbdc2203f5beaef6d403ac33836965239d8a4e826 src/gli/svg.py 5d887a2269843e530a6829e56caacf5c827edb669d5c12f7f6fc6a7932105c3c src/gli/api.py 71f6e814b839fcb9f0181b2f23e20f7107da728141d14e242682bd91fed36e59 src/gli/connectors/fred.py 5fa61a0183de9805d5b2d0e0d7d92603436fc71d74d0b15eeea5e91cb6d30b39 src/gli/connectors/__init__.py c06efd13f952bf426822e1f91ed6b83b36146f40b5ce11b5774dc1a862c9eb26 src/gli/store/schema.py 00a25827b3dfe0ac5af38593fe064430b4b1d847861f0fd69c7c37e0f3e7a65d src/gli/store/db.py 1135de58e9f4f7a1fb3a2baa2cc8c9d525dc60402150423dbc5d6b9d020bafa9 src/gli/store/integrity.py 1d83493a37a968b12d1602f75d368ff06c1709ecc4d61bf17485e4dd082c509c src/gli/verify.py 41deb171dafc13d93690885842bb60849ac877292879ac191ddf5f5506499f5e src/gli/operations.py 0da01c3f5afd321ebad948d037265889004d94bb20a31dff16fcc0af89301519 src/gli/prints.py 34b6ee610e22b419e111ff72b969673cda3795ddd599c564a5ea5c5ed2c2dd9d src/gli/connectors/base.py e6b1104bba0051e832010c5b447cfaa6ec0c94a9e9e3fac282519b18907ba028 src/gli/httpclient.py c1d91aa87f45d57acbfb1fd61e3dc372541fb2a136bfd950d96efae41f62acff src/gli/context/store.py 28e9a8029e0d64d60ff0e41bf9e5255f68fb9074d7eda0d4d11f292f5b2b0033 src/gli/context/fred_context.py befb6ea77d2f82cae22688599562fee36541395e7d2a926b1b7963e532e9656e src/gli/config.py d1f29ecb893e0b32be0496582b63b96d07da5949f10901a08e43be6e9b06512f src/gli/runner.py 829914ba3fa4d4a5000bc2773fc91bd2c99202f8d333775ccc36797a1ceaec8f src/gli/connectors/ecb.py 46455f456264af931e24286f3458cb4507df490d50e76a31dca8944a66b30f7c src/gli/connectors/parsers.py 3fa2b5043c813be0c4efd4c6c05ce1478ef440878880786bdc9c396f7675c6fa src/gli/context/view.py 8a949d8ea3ae5dc964428c5343000d794ede8096470bc3f1729eb3161c15c37e src/gli/context/refresh.py 04a1e0101c6992919b7ba2707358596dcf8b4e3a0e379e261f04976455e8a624 src/gli/context/yahoo_context.py | sha256sum -c - | grep -c ': OK$'   # [HEAD=20 EXPECT==21 @89b7a28] the pins: api.py at its new value (the 20 others and svg.py unchanged); after Task 1 a guard against any edit to the 21 files</automated>
    <automated>printf '%s  %s\n' efb658a76197eb0eef698865e2ed5e3ddd6349151ceda475a01f3a773837ceda src/gli/chart.py | sha256sum -c - | grep -c ': OK$'   # [HEAD=1 EXPECT==1 @89b7a28 GUARD MUTATION: any edit to src/gli/chart.py drops the count]</automated>
    <automated>test "$(.venv/bin/python -I -c "import hashlib;from gli import chart;h=lambda t:hashlib.sha256(t.encode()).hexdigest();print(h(chart._script('n')),h(chart._script('n',context=True)),h(chart.STYLE),h(chart.CONTEXT_STYLE),h(chart.SHIFT_STYLE),h(chart._script('n',shift=True)))")" = "b15c70994d7fb8a7139475e94afba37cd8a7d294fccbd4ea2bad5874a1cc5f54 4bec74e04dcb67962e7f3fa7749988da5d5a3a225c4308a7ca15379590c733eb 6c041664efff8c6c0abe5c82c9d31fee6a8d246b5b506b3769a2e8d5f129067a 4daf71db91ba1dcbeb132c7ff73f9adf0dfda7cd198a7676695eab5b605d5e82 48d259c11960e173d0fbe7d155d91a6f3368513c3437ceeffb7ec8e558e0b34e 00f7d28d451d7d50f6edae1702f278ee3a1942227a14ce628f5ff93bab31f911" && echo 1 || echo 0   # [HEAD=1 EXPECT==1 @89b7a28 GUARD MUTATION: any edit that changes a chart script or style makes the printed value 0] the script and style hashes</automated>
    <automated>.venv/bin/python -I -c "import gzip,sys;sys.path[:0]=['tests/service','src'];import test_svc_chart_shift as t;d=t.render(154,context=t.five_series()).encode();print(len(d),[(l,len(gzip.compress(d,compresslevel=l,mtime=0))) for l in (1,6,9)])"   # a measurement, not a gate: at the planning HEAD it printed 1924418 and the pairs 1 and 119312, 6 and 66150, 9 and 63080; a different zlib build may move the compressed lengths by a few bytes, then record the printed values for K195 (the budget page, uncompressed and gzipped)</automated>
    <automated>grep -c "^## 2026-12-13 — Chart page response compression$" docs/DECISIONS.md   # [HEAD=0 EXPECT==1 @89b7a28]</automated>
    <automated>grep -c "^| K195 | " docs/DECISIONS.md   # [HEAD=0 EXPECT==1 @89b7a28]</automated>
    <automated>python3 -I -c "import sys;t=open('docs/DECISIONS.md',encoding='utf-8').read();h='## 2026-12-13 — Chart page response compression\n';block=t.split(h)[1].split('\n## ')[0] if t.count(h)==1 else '';r=[l for l in block.splitlines() if l.startswith('| K')];n=sum(t.lower().count(w) for w in ('dx'+'y','us'+'dx'));ok=len(r)==1 and r[0].startswith('| K195 | ') and r[0].endswith(' |') and len(r[0][2:-2].split(' | '))==3 and n==0 and t.endswith('|\n') and not t.endswith('\n\n');print(int(ok));sys.exit(not ok)"   # [HEAD=0 EXPECT==1 @89b7a28] K195 is the only row under its heading, three cells, no forbidden names, one trailing newline</automated>
    <automated>n=$(git diff --numstat 89b7a28 -- docs/DECISIONS.md) && printf '%s' "$n" | cut -f2 | sed 's/^$/0/'   # [HEAD=0 EXPECT==0 @89b7a28 GUARD MUTATION: removing or changing any existing line of DECISIONS.md makes the count non-zero] no existing line was removed or changed</automated>
    <automated>out=$(git diff --name-only 89b7a28 -- pyproject.toml uv.lock tests/fixtures tests/fixtures_history tests/fixtures_returns tests/fixtures_service tests/golden tests/oracle research methodology Dockerfile compose.yaml .dockerignore) && printf '%s\n' "$out" | sed '/^$/d' | wc -l   # [HEAD=0 EXPECT==0 @89b7a28 GUARD MUTATION: editing pyproject.toml, uv.lock, packaging, or any file under a fixture or closed root makes the count non-zero] no dependency, fixture or packaging change, and no guard allow-list file edited</automated>
    <automated>out=$(git diff 89b7a28 -- tests) && printf '%s\n' "$out" | grep '^-def test_' | wc -l   # [HEAD=0 EXPECT==0 @89b7a28 GUARD MUTATION: removing or renaming a test function anywhere under tests makes the count non-zero]</automated>
    <automated>out=$({ git diff --name-only 89b7a28 && git ls-files --others --exclude-standard; }) && printf '%s\n' "$out" | sort -u | grep -v -E '^(src/gli/api\.py$|tests/service/test_svc_chart_gzip\.py$|docs/DECISIONS\.md$|\.planning/)' | sed '/^$/d' | wc -l   # [HEAD=0 EXPECT==0 @89b7a28 GUARD MUTATION: any changed or new file outside files_modified and .planning/ makes the count non-zero] the changed-file set is exactly files_modified plus planning artefacts</automated>
    <automated>cat src/gli/api.py docs/DECISIONS.md tests/service/test_svc_chart_gzip.py | grep -c -i -E 'dx[y]|usd[x]'   # [HEAD=0 EXPECT==0 @89b7a28 GUARD MUTATION: writing either trademarked dollar-index name in api.py, DECISIONS.md or the new test file makes the count non-zero (D8)]</automated>
  </verify>
  <done>The MCP POST replies, the MCP event stream and every JSON and svg route are proven by test not to reach the compressor and the middleware stack holds no compressor; the 154-month five-series page served by the route is under the 80,000 byte ceiling with its observed sizes printed and recorded; the OpenAPI document is unchanged and silent about codings; seven mutation checks each failed at least one test and each restoration hashed back to the planned api.py value; K195 is the only row under its new dated heading, three cells, states what was built and decided and what was observed and not run, and names the open owner items; the 28 new tests, the 255 chart tests, the 217 guard tests, the 55 research guards, the 239 decision selection, ruff, mypy, the token scrub, the allow-list counts, the 21 pins, the chart script and style hashes, and the changed-file set all hold; no dependency, fixture or packaging change; committed. The full not-slow suite is left to the orchestrator.</done>
</task>

</tasks>

<threat_model>
## Trust Boundaries

| Boundary | Description |
|----------|-------------|
| client request header -> route | Accept-Encoding is untrusted text from the network (or a proxy); it decides only whether the body is compressed |
| chart page body -> reader | the page bytes, the nonce and the CSP must reach the reader unchanged in meaning whichever coding is chosen |
| gzip compression of a page that carries a per-response nonce | a compressed response whose length depends on its content (the BREACH class of attack on compression under TLS) |
| api.py hunk -> index integrity | `src/gli/api.py` is a pinned file; the hunk must be exactly the planned one and no other route may change |
| REST app -> mounted MCP app and JSON routes | other surfaces share the app and its middleware stack and must not be re-encoded |
| host to proxy | Tailscale Serve (not used or observed here) may sit between the service and the reader |

## STRIDE Threat Register

| Threat ID | Category | Component | Severity | Disposition | Mitigation Plan |
|-----------|----------|-----------|----------|-------------|-----------------|
| T-tnc-01 | Tampering (index integrity, page bytes) | `src/gli/api.py` hunk, the page body | critical | mitigate | six exact edits with a derived sha256 (5d887a22...5c3c) and line counts (+17, -2) checked by command; the executor stops on a mismatch; svg.py, chart.py and 19 more files are pinned in every task; the identity body is pinned equal to a direct `chart.page_html` call for the same nonce and the gzip body decompresses to the same bytes; the existing page, context and shift files pass unedited through the compressed path |
| T-tnc-02 | Tampering (surfaces that must not change) | MCP POST replies and event stream, `/v1` JSON, OpenAPI document, per-print svg, error bodies | high | mitigate | compression lives in one route, so no other surface can reach it by construction; tests with a spy on `gzip.compress`, a check that the middleware stack has no compressor, byte-equal MCP replies with and without gzip in both protocol eras, the event stream start message, and an OpenAPI document test; mutation 7 (the built-in middleware added app-wide) is observed to fail those tests |
| T-tnc-03 | Spoofing / Tampering (hostile Accept-Encoding) | `_accepts_gzip` | medium | mitigate | one linear compiled pattern with a bounded quality grammar; anything unclear means identity; the function never raises (a quality that is not 0 to 1 with three decimals does not match, so `float` never sees junk), never echoes the header and never reaches the body; a table of hostile and malformed values is tested through the function and through the route |
| T-tnc-04 | Information disclosure (compression side channel) | compressed page under TLS or a proxy | low | accept | the BREACH class needs a secret in the body next to attacker-chosen text reflected in the same response; the route takes no request input into the body (no query parameter or header is rendered), the body carries no token or cookie, the only per-response secret is the CSP nonce and it is fresh per response, the service is private, single-owner and behind Tailscale; a regression that reflected input into the page would be a bug of its own and is out of this change |
| T-tnc-05 | Denial of service | CPU and memory per request for compression | low | accept | about 11 ms at level 9 and about 2 MB held twice for a 1.9 MB page, measured in planning against a page build of about 200 ms; the sync route runs in the thread pool, not on the event loop; the service is private with one owner; the page request already builds a fixed 1.9 MB body per request, so the change adds a tenth of the existing cost |
| T-tnc-06 | Repudiation / misleading display (security headers lost in the new response shape) | CSP with nonce, nosniff, no-referrer, no-store | high | mitigate | the four header lines are not in the diff; a test compares the header sets of both codings for the same nonce and requires them equal except Content-Encoding and Content-Length; the CSP is pinned to `chart.page_csp(NONCE)`; the pure ASGI guards still add their two headers on every response |
| T-tnc-07 | Tampering (intermediary behaviour) | Tailscale Serve or another proxy in front of the service | low | accept | not used or observed here; `Vary: Accept-Encoding` and `Content-Encoding` are set honestly on every page response, so a conforming proxy keeps them; recorded unverified in K195 with the owner's browser check |
| T-tnc-SC | Tampering | npm/pip/cargo installs | high | mitigate | no package is installed or added: `gzip` and `re` are standard library; `pyproject.toml` and `uv.lock` are checked by the git diff gate; if any task appears to need a package, stop and ask (package-legitimacy gate) |
</threat_model>

<verification>
- New tests: `tests/service/test_svc_chart_gzip.py` has 12 test functions and 28 collected tests, all passing; the 21 of Task 1 fail at the unedited api.py and pass after the six edits.
- Existing gates (baselines at 89b7a28 in the commands): the three chart files 254 passed and 1 skipped (255 collected), unedited; the guard, contract surface, schema parity, phase 5 gate, docs and settings files 217 passed; the research guards 55 passed; `-m "not slow" -k "decision or phase_gate or docs"` 239 passed; `ruff check src tests/service` passes; `mypy` reports no issues in 68 source files; the source token scrub reports 0 hits; the default scrub reports 0 hits, no HIT or BAD-ALLOWLIST line and 1835 ALLOWED lines.
- Pins: 21 files byte-unchanged except api.py, which hashes to 5d887a22...5c3c (17 lines added, 2 removed); svg.py at 462f7fd9...e826 and chart.py at efb658a7...ceda unchanged; the four old chart script and style hashes and the two shift hashes unchanged.
- Not run by the executor: the full `pytest -q -m "not slow"` and the scrub of the fixture roots (the orchestrator runs them), any browser, any request through Tailscale Serve or to the host. K195 must say so.
- Unverified in planning: everything that needs a browser, Tailscale Serve and the host; Python 3.14 and the Alpine zlib compressed lengths (the ceiling has headroom for them); the ratio on the real store (planning used synthetic ramp values).
- Coordination note (orchestrator): the other quick task 261213-tnb has merged (89b7a28); its K193 and K194 are already the last rows of docs/DECISIONS.md and K195 follows them under its own heading, so no merge conflict is expected; its plan quotes the old api.py sha256, which is a historical record; see objective P10 and P11.
</verification>

<success_criteria>
- A client that offers gzip gets the chart page gzip-compressed (Content-Encoding gzip, Vary Accept-Encoding, Content-Length of the compressed body) and the bytes decompress to the page built for the same nonce; every other client gets the same bytes as before plus Vary; the CSP, nosniff, no-referrer and no-store headers are the same on both codings.
- Only `GET /` is compressed: no JSON route, no svg route, no error body, no MCP reply and no MCP event stream reaches the compressor, proven by tests and by an observed mutation (the built-in middleware added app-wide fails them).
- The size is measured and guarded: the synthetic 154-month five-series page served by the route is about 1.95 MB plain and about 64 KB gzipped (observed values printed and recorded by the executor), the gzipped ceiling is 80,000 bytes, and the uncompressed budget guards 2,000,000 and 1,000,000 are unchanged.
- `src/gli/api.py` differs from HEAD by the six planned edits only, hashes to 5d887a2269843e530a6829e56caacf5c827edb669d5c12f7f6fc6a7932105c3c, and no other source file, test file, fixture, packaging file or dependency changed; the stored charts, the operations and the OpenAPI document are unchanged.
- K195 ends `docs/DECISIONS.md` under the heading `## 2026-12-13 — Chart page response compression`, states the decision, what was built, the evidence for the route-level choice, the observed results and what was not run, and the open owner items (a browser check of the load time; Tailscale Serve unverified and nothing requested through it).
</success_criteria>

<output>
Create `.planning/quick/261213-tnc-compress-the-chart-page-response/261213-tnc-SUMMARY.md` when done
</output>
