---
phase: quick-261213-tnc
plan: 01
subsystem: api
tags: [gzip, chart-page, transport-compression, fastapi]
requires: []
provides:
  - "GET / gzip-compressed for clients that offer gzip (q above zero); Vary Accept-Encoding on both codings"
affects: [src/gli/api.py, tests/service/test_svc_chart_gzip.py, docs/DECISIONS.md]
tech-stack:
  added: []
  patterns: ["route-level compression of the one complete body (sync route, thread pool)"]
key-files:
  created: [tests/service/test_svc_chart_gzip.py]
  modified: [src/gli/api.py, docs/DECISIONS.md]
key-decisions:
  - "K195: compress in the route, gzip level 9, mtime=0, stdlib only; page only"
requirements-completed: [RA-3]
status: complete
actuals:
  tokens: 0
  tasks: 2
  commits: 2
plan_start_commit: d6c55f9237e9fa30d412e904172adb6002819baa
plan_head_before: d6c55f9237e9fa30d412e904172adb6002819baa
plan_head_after: 0f8c933d9107ffcdc6e2f90e69193d1ec235de40
completed: 2026-12-13
---

# Phase quick-261213-tnc Plan 01: Compress the chart page response Summary

GET / is sent gzip-compressed (level 9, zero header clock, standard library) to a client whose Accept-Encoding offers gzip with a quality above zero, with Vary Accept-Encoding on both codings; no other response is compressed.

## Commits

- d583fe8: feat(quick-261213-tnc): gzip the chart page for clients that offer it (api.py six edits plus the first 21 tests)
- 0f8c933: test(quick-261213-tnc): only the page is compressed, size ceiling, K195 (7 more tests, K195)

Start commit was d6c55f9 (the plan commit on top of the planned base 89b7a28, an ancestor; git status was clean).

## Observed (commands run, counts as printed)

- Red first: the 21 Task 1 tests against the unedited api.py: 21 failed (KeyError vary 10, KeyError content-encoding 8, missing `_accepts_gzip` 1, header set 1 and clock field 1 by their assertions).
- api.py after the six edits: sha256 5d887a2269843e530a6829e56caacf5c827edb669d5c12f7f6fc6a7932105c3c (matches), numstat 17 and 2.
- tests/service/test_svc_chart_gzip.py: 28 passed; 12 test functions.
- chart page, context, shift files: 254 passed, 1 skipped (unedited, through the compressed path).
- guard set: 217 passed. research guards: 55 passed. `-m "not slow" -k "decision or phase_gate or docs"`: 239 passed, 3393 deselected (3365 at planning plus the 28 new tests).
- ruff check src tests/service: all checks passed. mypy: no issues in 68 source files.
- token scrub: 137 files scanned, 0 hits. default scrub: 1008 files scanned, 0 HIT or BAD-ALLOWLIST lines, 1835 ALLOWED lines.
- 21-file pin command with the new api.py value: 21 (with the old value at the start commit: 21). chart.py pin 1; script and style hashes 1; gzip.compress call sites 1; GZipMiddleware 0; add_middleware 4; changed files outside files_modified and .planning: 0; removed test functions: 0; packaging, fixture and research diff: 0; forbidden names: 0.
- Size test (-s): page 1,946,982 bytes, gzipped 63,649 bytes, ratio 30.6; ceiling 80,000 (headroom 16,351). Measurement command on the budget page: 1,924,418 bytes; level 1 119,312, level 6 66,150, level 9 63,080.
- Mutations (each restored, api.py re-hashed to the pinned value): no mtime 1 failed (nonce test); no Vary 19; substring test 6; always compress 13; no Content-Encoding 10; level 1 1 (ceiling test); app-wide built-in middleware 15 (including both MCP era tests, the only-the-page test and the middleware stack test).

## Deviations from Plan

- [Rule 1 - test bug in my own new file] The Task 1 nonce test first reused one app for two `with rest_client(...)` blocks; the MCP session manager runs once per app, so it raised. Restructured to one client with the nonce patch scoped by `monkeypatch.context()`. No source change.
- The plan's example path `/v1/status` does not exist (the status operation is `/v1/freshness`); the only-the-page test uses the real path.
- `ruff format` was applied to the new test file (wrapped three long lines); `ruff check` was already clean.
- Counts for mutation 2 (19) and mutation 4 (13) differ from the planning draft (11 and 12) because the test file is not the draft; each mutation fails at least one test and mutations 1, 6 and 7 fail the nonce, ceiling and MCP tests as required.
- STATE.md and ROADMAP.md were not updated (quick task in a worktree; left to the orchestrator).

## Not run

The full not-slow suite, the scrub of the fixture roots, any browser, anything through Tailscale Serve or to the OpenClaw host, Python 3.14 and the Alpine zlib. These are listed in K195 with the open owner items.

## Known Stubs

None.

## Self-Check: PASSED

- tests/service/test_svc_chart_gzip.py, src/gli/api.py, docs/DECISIONS.md present; commits d583fe8 and 0f8c933 are ancestors of HEAD.
