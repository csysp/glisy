---
phase: quick-261214-jn0
plan: 01
subsystem: api
tags: [chart-page, cache, gzip, nonce, sqlite]
requires:
  - phase: quick-261213-tnc
    provides: gzip coding of GET / and the api.py pin (K195)
provides:
  - src/gli/pagecache.py, an in-memory cache of the rendered chart page, one entry per data version
  - GET / served from the cache with a per-response nonce and status clock
  - K196 in docs/DECISIONS.md
affects: [quick-261214-jn1]
actuals:
  tokens: 14070
  tasks: 3
  commits: 3
plan_head_before: 3f8c31ef1f2e80130a20b98cf3b49d528cc8812d
plan_head_after: 24763dda678c7cc6e14fc4b9893205fc696193ca
tech-stack:
  added: []
  patterns: [marker-stamped page parts, single-member gzip spliced from raw deflate parts, key read before build]
key-files:
  created: [src/gli/pagecache.py, tests/service/test_svc_chart_cache.py]
  modified: [src/gli/api.py, tests/service/test_svc_chart_gzip.py, docs/DECISIONS.md]
key-decisions:
  - "K196: the chart page is cached per data version; each response stamps its own nonce and status clock"
  - "Single-member gzip splice, not per-request compression and not concatenated members"
requirements-completed: [RA-3]
status: complete
---

# Phase quick-261214-jn0 Plan 01: Chart page render cache Summary

`GET /` now renders the chart page once per data version and serves every later request from memory with its own nonce and status clock stamped in, in the coding the client asked for; the warm request fell from about 280 and 356 ms to about 3 ms.

## Tasks and commits

| Task | Name | Commit |
|------|------|--------|
| 1 | tracer: module, route, gzip fixture, 15 tests, before timing | d277358 |
| 2 | cache-level tests and twenty mutation checks | ead45fd |
| 3 | after timing, K196, named gate | 24763dd |

## Timing (harness of the plan, K195 world, 1 cold and 15 warm requests, this container, noisy)

| Run | Coding | First | Bytes | Warm median (min, max) |
|-----|--------|-------|-------|------------------------|
| Before (HEAD) | gzip | 300.2 ms | 63654 | 280.3 ms (262.9, 404.7) |
| Before (HEAD) | identity | 300.0 ms | 1946982 | 356.2 ms (267.2, 377.0) |
| After task 1 | gzip | 279.9 ms | 63427 | 3.3 ms (2.6, 4.1) |
| After task 1 | identity | 304.0 ms | 1946982 | 3.6 ms (3.0, 6.2) |
| After (committed tree) | gzip | 295.7 ms | 63427 | 2.7 ms (2.5, 3.7) |
| After (committed tree) | identity | 287.8 ms | 1946982 | 3.8 ms (3.2, 4.5) |

The 154-month test printed: page bytes 1946982, joined gzip bytes 63427, one-stream level 9 bytes 63649.

## Evidence run

- Red first (Task 1, unedited api.py, module absent): 14 failed, 29 passed over the new file (Task 1 form, 15 tests) and the adapted gzip file. 13 of the 15 new tests failed on build counts that were not 1 (assert 2 == 1, 3 == 1, 4 == 1, 3 == 2, 4 == 3 seven times, (4, 12, 4) == (1, 3, 1)) and one on ModuleNotFoundError; the adapted gzip test failed on `assert []`.
- Green: 43 passed (Task 1), 61 passed with the full new file (33 collected, 25 functions).
- Three chart files unedited: 254 passed, 1 skipped. Baseline before any edit: those three plus the gzip file 282 passed, 1 skipped.
- Guard, contract surface, schema parity, phase 5 gate, docs and settings files: 217 passed. Research guards: 55 passed.
- `-m "not slow" -k "decision or phase_gate or docs"`: 239 passed, 3426 deselected (run before and after K196).
- ruff on src and tests/service: 0 findings. mypy: no issues in 69 source files.
- Token scrub of src/gli: 0 hits (135 files before K196, 139 after compiled caches changed). Default scrub: 0 hits, 1835 ALLOWED, no HIT or BAD-ALLOWLIST line.
- Pins: 21-file pin command 21 with the old api.py value at baseline and 21 with the new one; chart.py, methodology, pagecache.py, the cache test file and the gzip test file 5 of 5 matching; script and style hashes 1; api.py sha256 da386e787ffb4eb8250dc4aaf222bbf569a6d3efeb149a6c796d56ef91190886, numstat 5 added and 26 removed; pagecache.py sha256 e804ed428dd7b200f762bdaa808506656e0634316e65fefbeeee83cff18d8803, 247 lines; gzip test file numstat 20 and 7.
- Twenty mutation checks, failed counts as printed: M1 2, M2 2, M3 3, M4 4, M5 2, M6 1, M7 2, M8 1, M9 16, M10 1, M11 1, M12 2, M13 1, M14 3, M15 1, M16 1, M17 1, M18 8, M19 1, M20 2. Each failed at least the named tests, counts equal to the planning table, module restored (sha256 OK, `git status` clean for src).
- Changed-file set outside .planning: src/gli/api.py, src/gli/pagecache.py, the two test files, docs/DECISIONS.md. No pyproject.toml, uv.lock, fixture or packaging change; no removed test function; neither trademarked dollar-index name.

## Deviations from Plan

None in the code or tests. Starting commit was 3f8c31e (two planning commits after the planned 9b3eff7); `git diff --name-only 9b3eff7 HEAD` listed only the two plan files, the pins and `docs/DECISIONS.md` sha256 (542204f3...5ae8, last row K195) matched, so the plan's 9b3eff7 baselines were applied to it.

Environment note: the worktree has no `.venv`; a symlink `.venv` to `/home/user/glisy/.venv` was created and excluded through the worktree's `info/exclude` (not committed). Tests and the harness were confirmed to import `gli` from the worktree `src`.

STATE.md and ROADMAP.md were not updated: this is a quick task outside the roadmap phases and those files are left to the orchestrator.

## Known Stubs

None.

## Not run

The full not-slow suite and the scrub of the fixture roots (orchestrator), any browser, curl or other client against the final route, any request through Tailscale Serve or to the host, Python 3.14, the Alpine zlib.

## Threat Flags

None beyond the plan's threat model.

## Self-Check: PASSED

- FOUND: src/gli/pagecache.py, tests/service/test_svc_chart_cache.py, docs/DECISIONS.md (K196)
- FOUND commits: d277358, ead45fd, 24763dd
