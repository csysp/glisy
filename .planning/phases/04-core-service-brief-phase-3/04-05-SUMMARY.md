---
phase: 04-core-service-brief-phase-3
plan: 05
subsystem: service-network-secrets
tags: [service, http, httpx2, retry, redaction, secrets, lock, d-07, d-08]

requires:
  - phase: 04-core-service-brief-phase-3
    provides: "04-01 scaffold (src/gli package, socket guard and sentinel_key fixture in tests/service/conftest.py, EXIT_BUSY=4)"
provides:
  - "PoliteClient: the one allow-listed, redirect-free, retrying, size-capped httpx2 client"
  - "Secret, canonical_url, redact_text, RedactingFilter, install_log_redaction"
  - "Settings and load_settings: FRED key only from GLI_FRED_API_KEY or GLI_FRED_API_KEY_FILE"
  - "single_run_lock and Busy: flock on <db>.lock"
  - "tests/service/svc_support.py: FixtureTransport, FakeClock, scripted_transport, raising, load_sidecar"
affects: [04-06 connector contract, every connector plan, runner and CLI run verb]

actuals:
  tokens: 15000   # chars/4 over the files this plan changed (about 61k characters including the 04-01 CLI test file matched by the glob, so slightly overstated)
  tasks: 3
  commits: 3
plan_head_before: a8a9e06514c78541d9ed0741b074e88526d0e549
plan_head_after: bcf9eb8969a9cdc55f94f8f7e20e2dcc3884e309

tech-stack:
  added: []
  patterns:
    - "key held in Secret, revealed only inside request_pairs when the request is built; stored and raised URLs always pass canonical_url"
    - "FetchFailed is raised outside the except block with 'from None', so no cause or context carries the request"
    - "clock, sleep and monotonic are injected; tests use FakeClock and never wait"

key-files:
  created:
    - src/gli/redact.py
    - src/gli/httpclient.py
    - src/gli/config.py
    - src/gli/lock.py
    - tests/service/svc_support.py
    - tests/service/test_svc_http_retry.py
    - tests/service/test_svc_secrets.py
    - tests/service/test_svc_lock.py
  modified: []

key-decisions:
  - "An httpx2 'params' argument replaces the URL's own query (observed), so PoliteClient splits the URL into base plus one ordered pairs list and passes everything as params"
  - "The per-host pause is measured from the end of the previous request to that host (not its start), and recorded in a finally block so failed attempts also count"
  - "A non-library exception inside a request becomes FetchFailed 'transport' without retry; library errors (timeouts, network, protocol, stream) are retried"
  - "The key file need not be mode 0600 (container secret mounts are often 0444); it must be a regular file of at most 256 bytes holding 32 lower-case alphanumerics"
  - "Settings.model_dump_json masks fred_key as ****"

requirements-completed: [RD-2, RO-3, RS-2]

duration: 45min
completed: 2026-11-24
status: complete
---

# Phase 4 Plan 05: HTTP client, secrets and single-run lock Summary

**One polite, allow-listed httpx2 client with proven retry/backoff, a Secret wrapper whose key never reaches logs, exceptions, repr or stored URLs, and an flock-based single-run lock refused in and across processes.**

## What was built

- `src/gli/redact.py`: `Secret` (masked repr, str, format; refuses pickling; immutable), `canonical_url` (same output as the Phase 0 recorder, checked against every recorded sidecar URL), `redact_text`, `RedactingFilter`, `install_log_redaction` (httpx2, httpcore2, httpx, httpcore pinned at WARNING, filter on each logger and on every root handler, idempotent).
- `src/gli/httpclient.py`: `PoliteClient` with `follow_redirects=False`, https-only and port 443 and no userinfo and host allow-list checked before any request, 2 s per-host pause, retry on 429, 500, 502, 503, 504, timeouts and transport errors (3 attempts, backoff 2 s then 4 s, numeric Retry-After capped at 60 s), body cap 5,000,000 bytes, generic User-Agent, no `verify` and no `trust_env`. `FetchFailed(code, url_redacted)` with codes `host_not_allowed`, `timeout`, `transport`, `too_large`. The status-raising helper is never called.
- `src/gli/config.py`: `Settings`, `ConfigError`, `load_settings(env, *, db, methodology)`.
- `src/gli/lock.py`: `single_run_lock`, `Busy`.
- `tests/service/svc_support.py` and three test files.

## Evidence (commands actually run)

- `uv run --group research pytest tests/service/test_svc_secrets.py tests/service/test_svc_lock.py tests/service/test_svc_http_retry.py -q`: `61 passed in 0.26s` (retry 23, secrets 30, lock 8).
- `uv run --group research python -I research/phase0/scrub_check.py --tokens-only src/gli`: `scrub check: 13 files scanned, 0 hits`.
- `uv run --group research pytest tests/service research/phase0/tests/test_naming.py research/phase2/tests/test_guards_phase3.py research/phase1/tests/test_guards_phase1.py -q`: `129 passed, 1 skipped` (skip is the canary opt-in).
- Acceptance greps: `GLI_FRED_API_KEY_FILE` in config.py 4, `LOCK_NB` in lock.py 2, `sentinel_key` in test_svc_secrets.py 51, `raise_for_status` in httpclient.py 0, `follow_redirects=False` present, `synthetic` in the retry test docstring.
- Lock: a child process (`sys.executable -I`) exited with `EXIT_BUSY` (4) while the parent held the lock and 0 after release; a child holding the lock made the parent raise `Busy`; a killed holder (SIGKILL) freed the lock.
- Leak proof: with a planted sentinel key, five shapes (HTTP 500, timeout, transport error, host refusal, 302 whose Location echoes the key) leave the sentinel out of exception str/repr (including the chain), the captured log text at DEBUG on root and the four library loggers, Response repr, headers and `url_redacted`, while the mock transport saw the key in the request query.
- Mutation check run by hand (not committed): with the filter installation disabled in `install_log_redaction`, 5 leak tests failed (500, redirect echo, forced-open INFO log, exception-text filter, idempotency); with `follow_redirects=True`, 2 redirect tests failed. Both mutations were reverted.

## TDD note

Task 1 and Task 2 tests were written after the implementation they cover (the tracer implementation was needed to run any test, and Task 2's behaviours were mostly satisfied by the Task 1 client), so no red phase was observed for them. The mutation checks above stand in for red evidence on the redirect and redaction behaviours. One real failure was seen and fixed during Task 2: the plan requires `__suppress_context__` True on a timeout `FetchFailed`, which needed `from None` in addition to raising outside the `except` block.

## Deviations from Plan

None in scope. Two small additions beyond the plan text (Rule 2, security): `request_pairs` helper in redact.py to merge URL query and params without losing either, and a declared Content-Length check before reading the body. The tracer commit holds the tracer tests only; Task 2 commit added the rest of the retry tests.

## Known Stubs

None.

## Unverified / not run

- The 429 and 5xx shapes are synthetic (never provoked live), as stated in the test docstring.
- No live request was made; the real httpx2 default transport with the environment proxy was not exercised.
- The whole fast suite (`pytest -q -m "not slow"`) and the unscoped scrub were not run, by instruction (the orchestrator runs them after the wave merge).
- Python 3.14 not run.

## Threat Flags

None beyond the plan's threat model (T-4-16 to T-4-20 are mitigated and tested).

## Self-Check: PASSED

Files present: src/gli/{redact,httpclient,config,lock}.py, tests/service/{svc_support,test_svc_http_retry,test_svc_secrets,test_svc_lock}.py. Commits 277626f, c20168d, bcf9eb8 are on the branch.
