---
phase: quick-261214-jn1
plan: 01
subsystem: api
tags: [chart-page, lazy-windows, window-route, etag, gzip, stub-dom]
requires:
  - phase: quick-261214-jn0
    provides: pagecache.data_version(ops, now), pagecache._try_call and the per-data-version page cache (K196)
provides:
  - GET /v1/chart/window, a read-only route that answers one svg document per window (chart, markers, at most one layer and its sentence)
  - a lazy chart page that ships only the Max chart, the controls and an empty holder, and a script that fetches, validates and caches the other windows
  - K197 to K199 in docs/DECISIONS.md
affects: []
actuals:
  tokens: 37334
  tasks: 4
  commits: 2
plan_head_before: fd9705afc205d49f1813e5f28314ff807c6c2489
plan_head_after: 3978d6a285dc05010efdf7ec0f2e31efe3642c53
tech-stack:
  added: []
  patterns: [window per request from the renderer's own functions, weak ETag keyed by the data version, DOMParser with allow-lists and importNode, stub-DOM runs of the served script against real replies]
key-files:
  created: [tests/service/svc_lazy.py, tests/service/test_svc_chart_lazy.py]
  modified: [src/gli/chart.py, src/gli/api.py, tests/service/test_svc_chart_page.py, tests/service/test_svc_chart_context.py, tests/service/test_svc_chart_shift.py, tests/service/test_svc_chart_gzip.py, tests/service/test_svc_chart_cache.py, docs/DECISIONS.md]
key-decisions:
  - "K197: the page ships only Max; every other window is fetched from GET /v1/chart/window; the window reply is gzip-compressed by the K195 rules (amends K195)"
  - "K197: the drafted lazy script skipped the legend; the guard now applies only to the layer item and the pin moved to d1f278b1...3473 (13,867 bytes)"
  - "K197: one assertion of jn0's cache test widened from whole * 1.01 to whole + 300 by the orchestrator's ruling"
requirements-completed: [RA-3]
status: complete
---

# Phase quick-261214-jn1 Plan 01: Lazy chart page windows Summary

`GET /` now ships only the Max chart, the controls and an empty holder (about 28 KB instead of 1.9 MB with five series, 8 KB gzipped instead of 63 KB), and every other window comes from the new read-only route `GET /v1/chart/window`, built by the same `svg.render_svg`, `overlay_svg` and `context_layers` calls as before and validated by the script before it is shown.

## Tasks and commits

The orchestrator asked for two commits, so the plan's Tasks 1 to 3 are one commit and Task 4 is the other.

| Tasks | Name | Commit |
|-------|------|--------|
| 1 to 3 | tracer (route, lazy page, script), expansion tests and mutation checks, the 81 rewrites and the K-list re-pointing | 1fc0c54 |
| 4 | K197 to K199 and the named gate | 3978d6a |

`commits: 2` is measured from the ledger base (`git rev-list --count fd9705a..HEAD` before this summary was committed).

## Sizes (printed in this session)

| Instrument | Before (fd9705a) | After |
|------------|------------------|-------|
| helper page, 154 months, five series | 1,924,418 plain, 63,080 gzipped | 28,387 plain, 8,006 gzipped |
| helper page, 154 months, no series | 902,744 plain, 41,926 gzipped | 27,061 plain, 7,707 gzipped |
| helper page, 310 months, five series | 3,006,538 plain, 105,822 gzipped | 35,455 plain, 10,127 gzipped |
| service-built page, 154 months, five series (lazy test) | not measured on this instrument | 30,908 plain, 8,471 gzipped |
| service-built page, 154 months, no series | not measured on this instrument | 29,582 plain, 8,179 gzipped |
| service-built page, 310 months, five series | not measured on this instrument | 37,976 plain, 10,608 gzipped |

Growth per added month: 45.3 bytes plain and 13.7 gzipped. Largest window reply: 11,151 plain and 3,327 gzipped. The 1,924,418 figure is the one K192 recorded, so the helper is the same instrument as before. No timing was measured (no browser, no host, no Serve).

## Evidence run

- Baselines on the merged tree before any edit: cache and gzip files 61 passed; page, context and shift files 254 passed and 1 skipped; guard, contract, schema, phase 5, docs and settings files 217 passed; research guards 55 passed; chart store, svg and context files 168 passed; decision selection 239 passed; ruff and mypy clean.
- Red: the new tracer file failed 6 tests at the unedited source. After the source edits the four old files had exactly the 81 functions of the plan's table failing (81 failed, 160 passed, 42 errors), none outside it and none missing.
- Final: new file and gzip file 63 passed; with the cache file 96 passed; page, context and shift files 254 passed, 1 skipped; unedited neighbours 168 passed; guards 217 passed; research guards 55 passed; decision selection 239 passed (3461 deselected); `ruff check src tests/service` 0; `mypy` 0; token scrub 139 files, 0 hits; default scrub 1008 files, 1835 ALLOWED, 0 HIT or BAD-ALLOWLIST.
- Pins: 20 of 20 files verify; plain and context script hashes and the three style hashes unchanged; lazy script `d1f278b143b20a1f4381aeb8c3cf3ca3edb32dafb1c342fbe1f9fbf7798e3473`, 13,867 bytes; methodology hash verifies; D8 count 0.
- Sources: api.py `50b5347f35c33c048e02e0c56d9eabe2c5c85574e80517a98cc04e43409524c8` (86 added, 0 removed); chart.py `0d6d012cc63fa2694831ddaa41dbc5f80a5e60ace735086b7f16bc91cc835601` (412 added, 159 removed). Before: api.py `da386e78...0886`, chart.py `efb658a7...ceda`.
- Nine renames, none removed, nine new names present; one test added to the context file.
- Mutation checks (14 rows: M1a, M1b, M2a, M2b, M3, M4, M4b, M5, M6, M7, M8, M9, M10 and M11): each failed the test or tests named for it; M5 and M6 were run again against the rewritten shift tests (M5 failed the timer test and 4 fixture runs; M6 first passed the old hostile hash list, so two hashes with a bare unknown span were added, after which it failed on both pages). Each source file was restored and its sha256 compared.

## Deviations from Plan

**1. [Rule 1 - Bug] The drafted lazy script skipped the legend**
- **Found during:** Task 2 (tests S6, S7 and S9)
- **Issue:** the plan's script gated the legend item on the layer's `data-loaded` flag, so a window fetched with a series showed a layer without a legend.
- **Fix:** the guard applies only to the layer item; the legend paragraph is created from `desc` whenever that series has no legend yet, by `textContent` only; the script stays ASCII. The drafted pin `55cfd9a6...1cc9` is superseded by `d1f278b1...3473` (13,867 bytes). Approved by the orchestrator. The plain and context script hashes and the three style hashes did not move. A mutation row (M11) restores the old guard and fails the three tests.
- **Files modified:** src/gli/chart.py, tests/service/test_svc_chart_lazy.py
- **Commit:** 1fc0c54

**2. [Rule 3 - Blocking] One assertion of jn0's test widened (orchestrator ruling)**
- **Issue:** `test_the_compressed_page_of_the_154_month_world...` in tests/service/test_svc_chart_cache.py failed against the lazy page: 8,639 joined against 8,449 for one stream, because the fixed splice overhead of about 190 bytes is 2.25 percent of an 8,449-byte page.
- **Fix:** `assert len(packed) <= whole * 1.01` became `assert len(packed) <= whole + 300`. The gate's changed-file check prints this one file outside the plan's list, by design. Recorded in K197.
- **Commit:** 1fc0c54

**3. [Rule 1 - Bug] The data-version, `_try_call` and import hunks were derived again against the merged tree (approved)**
- The route reads `pagecache.data_version(ops, ops.ctx.now())` first, turns a database or file error into a logged `GliError("fault")`, uses `pagecache._try_call`, and re-adds the `gzip`, `hashlib` and `gli.context.view` imports that jn0 removed from api.py. The plan's hunks were drafted against 9b3eff7.

**4. [Rule 1 - Bug] The jn0 compressor test was derived on top of jn0's merged spy**
- `test_nothing_but_the_page_goes_through_the_compressor` became `test_nothing_but_the_page_and_the_window_route_go_through_the_compressor`; the spy counts `gzip.compress` and `zlib.compressobj`, and the claim that only the page and the window route reach the compressor is kept.

**5. [Rule 2 - Missing critical test coverage] The hostile hash list of the shift file lacked a bare unknown span**
- M6 passed the rewritten hostile hash test, so `#span=bogus` and `#span=bogus&ctx=<series>` were added to the list and to the assertion; M6 now fails it on both pages.

**6. Cross-import note.** jn0's cache test imports `test_svc_chart_gzip as base`; this was left as merged. `base.five_series`, `base.long_history_operations`, `base.UNCOMPRESSED_CEILING` and `base.COMPRESSED_CEILING` still exist, and the new lazy tests import no other test module.

**7. Environment.** The worktree has no `.venv`; a symlink to `/home/user/glisy/.venv` was created. The editable install points at the main checkout's `src`, so checks run with `python -I -c` insert `src` first; pytest uses the worktree `src` through the pyproject pythonpath.

**8. State files.** STATE.md and ROADMAP.md were not updated: this is a quick task outside the roadmap phases, and jn0's summary recorded the same, leaving both to the orchestrator.

## Known Stubs

None.

## Not run

The full not-slow suite and the scrub of the fixture roots (orchestrator), any browser, curl or other client against the final route, any request through Tailscale Serve or to the host, Python 3.14, the Alpine zlib. The script was only checked by `node --check` and by runs against a stub DOM.

## Threat Flags

None beyond the plan's threat model. The new route adds no write path, no credential and no dependency.

## Self-Check: PASSED

- FOUND: src/gli/chart.py, src/gli/api.py, tests/service/svc_lazy.py, tests/service/test_svc_chart_lazy.py, docs/DECISIONS.md (K197, K198, K199)
- FOUND commits: 1fc0c54, 3978d6a
