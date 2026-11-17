---
phase: 01-source-smoke-tests-brief-phase-0
plan: 01
subsystem: research-tooling
tags: [research, fixtures, recorder, scrub-check, http-client-parity, httpx, httpx2, pytest]

requires:
  - phase: none
    provides: first plan of the project; nothing existed before
provides:
  - "Pinned research dependency group (httpx 0.28.1, httpx2 2.16.2, pytest 9.2.0) locked with hashes in uv.lock"
  - "research/phase0/clients.py: make_client, client_version, USER_AGENT for both HTTP clients"
  - "research/phase0/recorder.py: redacting Recorder (fixtures, sidecars, evidence, httpx/httpx2 parity, politeness, retries, size cap, host denial, withheld bodies, form POST) and load_evidence"
  - "research/phase0/scrub_check.py: D-12 secret scan with --tokens-only, --families and per-family allowlists"
  - "pytest --families option and selected_families fixture for same-wave isolation"
  - "tests/fixtures/README.md: fixture layout and sidecar contract"
  - "One real ECB call recorded end to end with both clients (tests/fixtures/foundation/ecb_ilm_tracer.*)"
affects: [01-02, 01-03, 01-04, 01-05, 01-06, 01-07, 01-08, 01-09, 01-10]

actuals:
  tokens: 23500
  tasks: 3
  commits: 4
plan_head_before: 6e613c5db53b0623a7932a0a2c13e93bc45142b2
plan_head_after: 8ac14e5fa452d0050e3613229df3417401c3c2b1

tech-stack:
  added: [httpx==0.28.1, httpx2==2.16.2, pytest==9.2.0]
  patterns:
    - "Every call goes through Recorder.fetch; no script calls an HTTP client directly"
    - "Fixture body is the decoded response body; wire Content-Encoding goes in the sidecar"
    - "Evidence is append-only JSONL per family; load_evidence returns the latest record per (family, kind, name)"
    - "Same-wave isolation: --families scoping on pytest and scrub_check, per-family allowlist files"

key-files:
  created:
    - pyproject.toml
    - uv.lock
    - .gitignore
    - research/phase0/clients.py
    - research/phase0/recorder.py
    - research/phase0/probe_foundation.py
    - research/phase0/scrub_check.py
    - research/phase0/scrub_allowlist.txt
    - research/phase0/tests/conftest.py
    - research/phase0/tests/test_recorder.py
    - research/phase0/tests/test_parity.py
    - research/phase0/tests/test_scrub_check.py
    - research/phase0/tests/test_fixtures_integrity.py
    - research/phase0/tests/test_naming.py
    - research/phase0/evidence/foundation.jsonl
    - tests/fixtures/README.md
    - tests/fixtures/foundation/ecb_ilm_tracer.csv
    - tests/fixtures/foundation/ecb_ilm_tracer.meta.json
  modified: []

key-decisions:
  - "A failure status after the allowed attempts (for example four 503s) is returned and recorded as a failure shape, not raised; only a proxy denial (HostDenied), an oversized body (ResponseTooLarge) and a transport error after retries (FetchError) raise"
  - "client-api evidence reads status, headers and request headers without reading bodies and writes no fixture"
  - "Per-family allowlist files are read only for the families named by --families, so one plan's scrub gate is never decided by another plan's allowlist"

patterns-established:
  - "Offline recorder tests use each library's own MockTransport through Recorder(transports=...) with a patched sleep"
  - "Planted secrets in tests are built at runtime; no 32-character token sits in test source"
  - "Allowlist entries are limited to publisher-authored text in fixture bodies; sidecars and evidence are never allowlistable"

requirements-completed: []

coverage:
  - id: D1
    description: "One real GET to the ECB Data API through the egress proxy with httpx 0.28.1 and again with httpx2 2.16.2, stored as decoded-body fixture, sidecar and call/parity/fact evidence"
    verification:
      - kind: other
        ref: "uv run --group research python -I research/phase0/probe_foundation.py --part tracer (SELF-CHECK OK; parity match_body true, match_headers true)"
        status: pass
    human_judgment: false
  - id: D2
    description: "Recorder redaction, politeness, retries, size cap, host denial, withheld bodies and form POST proven offline"
    verification:
      - kind: unit
        ref: "research/phase0/tests/test_recorder.py (28 passed)"
        status: pass
    human_judgment: false
  - id: D3
    description: "Scrub check exits 1 on planted token, Bearer and api_key= and 0 on the real tree; --families and per-family allowlist scoping"
    verification:
      - kind: unit
        ref: "research/phase0/tests/test_scrub_check.py (15 passed); scrub_check.py exits 0 on the real tree"
        status: pass
    human_judgment: false
  - id: D4
    description: "Fixture, sidecar and evidence integrity, naming guard and no src/gli guard"
    verification:
      - kind: unit
        ref: "research/phase0/tests/test_fixtures_integrity.py, test_naming.py, test_parity.py (13 passed)"
        status: pass
    human_judgment: false
  - id: D5
    description: "httpx vs httpx2 client API differences recorded as evidence for the owner's G1 choice"
    verification:
      - kind: other
        ref: "uv run --group research python -I research/phase0/probe_foundation.py --part client-api (4 client_api records)"
        status: pass
    human_judgment: true
    rationale: "The choice between httpx and httpx2 is the owner's at G1; this plan only records the evidence"

duration: 12min
completed: 2026-11-17
status: complete
---

# Phase 1 Plan 01: Research Foundation Summary

**Redacting fixture recorder with httpx 0.28.1 vs httpx2 2.16.2 parity, a family-scoped secret scrub check and integrity tests, proven by one live ECB call recorded end to end.**

## Performance

- **Duration:** about 12 min (start time was not captured at spawn; estimated from the first live call at 01:25:57Z to the SUMMARY at about 01:33Z)
- **Completed:** 2026-11-17
- **Tasks:** 3 (1 tracer, 2 TDD)
- **Files created:** 18 (no existing file modified)
- **Test result:** 56 passed in `research/phase0/tests`; `scrub_check.py` 0 hits on the real tree

## Accomplishments

- Tracer: `GET https://data-api.ecb.europa.eu/service/data/ILM/W.U2.C.T000000.Z5.Z01?lastNObservations=2&format=csvdata` went through the egress proxy with both clients and returned identical bodies (SHA-256 `906ce19c...fc38d`, 901 bytes, HTTP 200, `Content-Encoding: gzip` on the wire, stored decoded). Parity record: `match_status`, `match_body` and `match_headers` all true, no differences. The fact record keeps the latest observation as published: week 2026-W45, value `5913173`, `UNIT=EUR UNIT_MULT=6`, which agrees with the legacy 5,913.2 billion euro figure and the FRED mirror value quoted in the phase context (cross-check against the FRED mirror itself is plan 01-02/01-03 work, not done here).
- Recorder hardening, all proven offline against `httpx.MockTransport` and `httpx2.MockTransport`: `api_key` removed from stored URLs, no request header stored, Set-Cookie and Authorization never reach a sidecar, gzip stored decoded, at most 3 attempts with 2 s then 4 s backoff or a capped Retry-After, 2 s pause per host only, 5,000,000-byte streaming cap, `HostDenied` without retry, withheld bodies, form POST with field names only.
- Client API differences recorded as `client_api` evidence (observed 2026-11-17): default request headers are identical between the clients (`accept: */*`, `accept-encoding: gzip, deflate`, `connection: keep-alive`, the generic User-Agent); both report `HTTP/1.1`; with redirects off `https://stats.bis.org/` answers 301 to `https://data.bis.org` for both; the policy-denied host `https://www.bis.org/` fails the same way in both, as `ProxyError` with message `403 Forbidden`, which the recorder treats as `HostDenied`.
- Scrub check with `--tokens-only`, `--families` and per-family allowlists (`research/phase0/scrub_allowlist.d/<family>.txt`) that may only name fixture bodies of the owning family; anything else prints `BAD-ALLOWLIST` and fails. `pytest --families` fails on a family with no sidecars (exit 4, names the family) instead of passing vacuously.
- Mutation checks run once by hand: creating `src/gli` turned `test_no_service_package_directory` red; appending a byte to the tracer body turned the sidecar integrity test red; both were restored.

## Task Commits

1. **Task 1: Tracer - one real ECB call recorded end to end** - `5dde20b` (feat)
2. **Task 2: Recorder hardening and client API evidence** - `b48d946` (test, RED) then `13fdab5` (feat, GREEN)
3. **Task 3: Scrub check, integrity, naming tests, fixture README** - `8ac14e5` (feat)

**Plan metadata:** committed with this SUMMARY (docs).

## Files Created/Modified

- `pyproject.toml`, `uv.lock` - research dependency group, exact pins, `package = false`, pytest `testpaths` and `pythonpath`
- `research/phase0/clients.py` - `make_client`, `client_version`, `USER_AGENT`; library TLS and proxy defaults kept; loggers at WARNING
- `research/phase0/recorder.py` - `Recorder`, `Fetch`, `canonical_url`, `safe_name`, `load_evidence`, `HostDenied`, `ResponseTooLarge`, `FetchError`
- `research/phase0/probe_foundation.py` - `--part tracer|client-api|all`
- `research/phase0/scrub_check.py`, `scrub_allowlist.txt` - D-12 scan and allowlist format
- `research/phase0/tests/` - `conftest.py` (`--families`, `selected_families`, `tmp_roots`, `planted_dir`, `sleeps`), `test_recorder.py`, `test_parity.py`, `test_scrub_check.py`, `test_fixtures_integrity.py`, `test_naming.py`
- `research/phase0/evidence/foundation.jsonl` - call, parity, fact and four client_api records
- `tests/fixtures/README.md`, `tests/fixtures/foundation/ecb_ilm_tracer.{csv,meta.json}`

## Decisions Made

- A failure status after the attempt limit is returned and recorded rather than raised, because D-13 wants failure shapes as evidence. The exceptions that raise are `HostDenied`, `ResponseTooLarge` and `FetchError` (transport error after retries, message holds the canonical URL only).
- Parameters passed to `fetch(params=...)` are merged into the URL before canonicalisation, so a secret passed as a parameter is stripped the same way as one in the URL.
- The `client-api` part uses the recorder's clients and politeness wait directly (it must read exception classes and request headers), reads no response bodies and writes no fixture.
- `scrub_check.py` prints an `ALLOWED <path> offset=<n> pattern=<name>` line for each suppressed hit, never the matched text, so an allowlisted hit stays visible in the log.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] Test temp-directory names tripped a redaction assertion**
- **Found during:** Task 2 (RED run)
- **Issue:** Two redaction tests scanned all files under pytest's temp directory, whose name contains the test function name; the words `api_key` and `authorization` in those names matched the assertions, so the tests failed for the wrong reason.
- **Fix:** Renamed the tests (`test_secret_param_never_reaches_disk`, `test_sensitive_headers_are_not_stored`).
- **Files modified:** `research/phase0/tests/test_recorder.py`
- **Commit:** `b48d946`

**2. [Rule 1 - Bug] README tripped its own scrub check**
- **Found during:** Task 3
- **Issue:** `tests/fixtures/README.md` sits inside the scanned tree; writing the literal strings `api_key=` and `Bearer ` there would be reported as hits.
- **Fix:** The README describes the two patterns in words and says why.
- **Files modified:** `tests/fixtures/README.md`
- **Commit:** `8ac14e5`

### Environment notes (not deviations from the plan's content)

- The commit-ledger file under the shared git directory (`gsd-plan-head-before-01-01`) could not be written from the isolated worktree, and the worktree guard refused compound git commands. `plan_head_before` is therefore the worktree base SHA asserted at start (`6e613c5...`), and `commits: 4` was measured with `git rev-list --count` from it.
- Task 1 is a `type="tracer"` in auto mode: its `<verify>` was re-run after the commit through Task 2's and Task 3's own runs of the probe path and the full suite; no expansion started on a failing tracer.

**Total deviations:** 2 auto-fixed (both Rule 1, test or doc wording); no plan content changed. **Impact:** none on scope.

## Authentication Gates

None. The FRED key is proxy-injected on `api.stlouisfed.org` only; no code in this plan reads, adds or prints it.

## Issues Encountered

None blocking. `uv` prints a harmless `UV_NATIVE_TLS` deprecation warning on every run.

## Known Stubs

None. No placeholder values, empty data sources or TODO markers in files created by this plan.

## Threat Flags

None. The plan's threat register (T-1-01 to T-1-06, T-1-SC) is covered by offline tests; no new network endpoint, auth path or trust boundary was added beyond the ones listed. One point worth the owner's attention at G1: the egress proxy refuses `www.bis.org` with `403 Forbidden` at CONNECT for both clients, recorded as a policy denial and not worked around.

## Next Phase Readiness

Plans 01-02 to 01-06 can run in parallel in wave 2, each calling `Recorder("<family>")` and gating on `pytest <own tests> test_fixtures_integrity.py test_parity.py --families=<own>` and `scrub_check.py --families=<own>`. Open point for later plans: the integrity test requires a `fact`'s `value_as_published` to occur byte-for-byte in its fixture, so values that a publisher prints with thousands separators must be quoted in that form.

## Self-Check: PASSED

- All 18 created files exist on disk.
- Commits `5dde20b`, `b48d946`, `13fdab5`, `8ac14e5` are ancestors of HEAD.
- `uv run --group research pytest research/phase0/tests -q`: 56 passed.
- `uv run --group research python -I research/phase0/scrub_check.py`: 4 files scanned, 0 hits (exit 0); scoped `--families=foundation`: 3 files scanned, 0 hits.
- `scrub_check.py tests/no_such_dir` and `--families=no_such_family` both exit 2; `pytest --families=no_such_family` exits 4 and names the family.
- `test ! -d src/gli` passes.
