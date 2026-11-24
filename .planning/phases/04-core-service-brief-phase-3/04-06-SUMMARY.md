---
phase: 04-core-service-brief-phase-3
plan: 06
subsystem: connectors
tags: [service, connectors, catalog, plausibility, parsers, d-08]

requires:
  - phase: 04-core-service-brief-phase-3
    provides: gli package scaffold and offline test harness (plan 04-01)
provides:
  - connector contract (Request, Payload, Obs, ParseResult, RouteInfo, FetchContext, Skipped, FetchFailure, ParseError.code, Connector protocol) with perform and fetch_requests
  - fixed-list loader (KNOWN, PRIMARY_ORDER, load) that refuses any other name
  - package-data catalog of the 22 consumed series with bands computed by a recorded rule
  - three-part plausibility check plus the vintage unit-switch guard (check_series)
  - ported fail-closed parsers and Wednesday stocks, proven equal to the frozen research copies
affects: [04-07, 04-08, 04-09, 04-10, 04-11, 04-13]

actuals:
  tokens: 19000   # chars/4 over the realized diff (75,976 characters)
  tasks: 3
  commits: 3
plan_head_before: a8a9e06514c78541d9ed0741b074e88526d0e549
plan_head_after: 5c64608d9aa3b3df5267b4bc491f3c05cc0c7c1f

tech-stack:
  added: []
  patterns:
    - "secrets are anything with reveal(); revealed only inside perform, never stored on a record"
    - "catalog.toml is package data read through importlib.resources; bands carry band_rule and band_source and a test recomputes them"
    - "a value failing any check is rejected and does not enter the rolling window"

key-files:
  created:
    - src/gli/connectors/__init__.py
    - src/gli/connectors/base.py
    - src/gli/connectors/catalog.py
    - src/gli/connectors/catalog.toml
    - src/gli/connectors/parsers.py
    - src/gli/connectors/rrp.py
    - tests/service/test_svc_connector_asserts.py
    - tests/service/test_svc_parsers.py
  modified: []

key-decisions:
  - "ON RRP is ratio-checked on the newest row of a payload only (catalog ratio_scope = latest), because the measured history cannot be walked row by row at factor 100"
  - "Unit labels are recorded only where a recorded response carries one (FRED v2 units, ECB and BIS csv UNIT and UNIT_MULT, BOJ UNIT, PBOC unit row); none is invented"
  - "base.py depends on no unmerged module: a Secret is anything with reveal(), a client failure is recognised by the FetchFailed shape (code and url_redacted)"

requirements-completed: [RD-1, RD-2]

duration: 55min
completed: 2026-11-24
status: complete
---

# Phase 04 Plan 06: Connector framework Summary

**One connector contract with a name-only loader, a 22-series catalog whose bands are recomputed from data by a test, a ratio guard (factor 100) plus unit-switch guard that rejects TGA divided by 1000, ON RRP times 1000 and the recorded WTREGEN switch, and the research parsers ported and proven equal.**

## What was built

- `src/gli/connectors/base.py`: frozen records, `ParseError(code=...)`, the `Connector` protocol (with `fallback_requests`), `perform` (reveals `Secret` values only at call time, stores the client's redacted URL), `fetch_requests` (a client `FetchFailed` becomes a `FetchFailure` with code and redacted URL only, any other exception is a fault and propagates), and the checks `normalise_label`, `check_unit`, `check_band`, `is_unit_switch`, `check_series`.
- `src/gli/connectors/__init__.py`: `KNOWN`, `PRIMARY_ORDER`, `load(name)` (ValueError for a name outside `KNOWN`; `load("os")`, `load("fred.__init__")`, `load("../fred")` all refused).
- `src/gli/connectors/catalog.toml` and `catalog.py`: 22 series (ten inputs, six H.10 rates, six ECB rates) with frequency, unit labels, band, band_rule, band_source, zero_allowed, ratio_window (26 weekly, 60 daily, 12 monthly), primary, ordered fallbacks, `definition_step_months` (jp_m2) and `bis_to_native = 10.0` (cn_pboc_assets, read from the methodology file).
- `src/gli/connectors/parsers.py`, `rrp.py`: byte copies of `research/phase1/liqio/loaders.py` and `rrp.py` with only the docstring edited.

## How the catalog bands were derived (not typed)

Rule, stored beside every band as `band_rule`: lo = 0.5 x smallest positive value, or 0.0 when the series has exact zeros (then `zero_allowed = true`); hi = 2 x largest value; over the rows dated 2002-12 or later of `band_source` (`tests/golden/gli-v1.0/real/inputs.csv`, or `research/phase1/inputs/ECB_EXR_*.csv` for the six ECB rates). A one-off script (in the session scratchpad, not committed) applied the rule and wrote each number with `repr(float)`. `test_every_catalog_band_equals_the_band_recomputed_by_its_rule` recomputes all 22 from the named files at test time and compares `repr` strings. Only `us_on_rrp` has zeros (541 of 1,246 rows), so only it has `zero_allowed = true` and lo 0.0. Fallback lists follow COVERAGE.md: us_tga treasury; us_m2 fedboard; the six H.10 rates fred (route v2) then fedboard; us_on_rrp fred (RRPONTSYD mirror); ea_m2 dbnomics; cn_pboc_assets bis; the rest none.

## Evidence (all run in this worktree)

- `uv run --group research pytest tests/service/test_svc_parsers.py tests/service/test_svc_connector_asserts.py -q`: `64 passed in 7.09s` (27 in the asserts file, 37 in the parsers file; the plan required at least 25 in the asserts file).
- No false positive: `check_series` over every consumed series' full history from 2002-12, empty window and seeded with stored values, returns no problem for all 22.
- Largest measured ratio to the window median per series (test recomputes): all FX and monthly series below 1.41 (ECB EXR below 1.23, DEX below 1.22), Fed assets 2.44 (2008-12-10), TGA 22.05 (2008-12-17). These match RESEARCH finding 6.
- Planted errors, both directions: TGA latest value divided by 1000 and ON RRP latest non-zero value times 1000 each pass `check_band` and are rejected with exactly one `ratio:` code. For all 22 series a latest value x1000 or /1000 of the last positive value is rejected (band or ratio code). A value 3 x the band hi gives exactly one `band:` code; a Billions label against an expected Millions label gives `unit:us_fed_total_assets`; a missing label gives no failure.
- Unit-switch guard: the recorded WTREGEN pair for 2025-10-29 (957.990 in `vintage_wtregen_20251105.csv`, 957990 in `vintage_wtregen_20251204.csv`, read at test time, ratio exactly 1000) gives `unit_switch:us_tga:2025-10-29` with the value inside the band; the WDTGAL pair for 2025-10-15 (851952 in both vintages) gives none.
- Parsers: the ported `parse_fredgraph` (ten files), `parse_ecb_csv` and `ecb_week_to_friday` (three files), `parse_boj_csv` (three files), `parse_nyfed_operations` plus `wednesday_stocks` equal the research functions on the recorded fixtures; the same port also reproduces the golden `us_fed_total_assets`, `us_tga`, `us_m2` and `us_on_rrp` rows exactly (the NY Fed and Wednesday-stock equivalence RESEARCH had not run). Each parser raises the same error as the research copy on planted malformed headers, a paged BOJ response (`NEXTPOSITION` non-empty), bad NY Fed bodies and non-whole-dollar amounts.
- Mutation checks (to show the tests bite, each reverted afterwards): raising `RATIO_FACTOR` to 1e18 made 7 tests fail; replacing the BOJ `NEXTPOSITION` fail-closed check made the paged-response test fail with `DID NOT RAISE ValueError`.
- `research/phase0/scrub_check.py --tokens-only src/gli/connectors`: `11 files scanned, 0 hits`. `git diff --stat HEAD -- research/phase1/liqio` prints nothing. A grep for the forbidden dollar-index names over my files finds nothing.
- `load('os')` raises `ValueError: unknown connector name`.

## Deviations from Plan

### Auto-fixed / design findings

**1. [Rule 1 - Bug in plan premise] The ratio guard cannot be walked row by row on ON RRP**
- **Found during:** Task 1 data exploration (before writing the catalog), confirmed in Task 2.
- **Issue:** RESEARCH finding 6 reported the worst ratio for TGA, Fed assets, FX and monthly series, and the plan states the guard has "no false positive over the golden history" for all series. Run over `us_on_rrp` (the near-zero series, 541 zeros) with factor 100 and a 26-value window, the real history exceeds the factor many times: 16,788x the window median at 2021-03-31 (the 2021 ramp from about 1e7 to 1.3e11 dollars), 4,219x downward at 2020-06-17, 162x at 2013-12-11, and more. A row-by-row walk with scope `all` rejects 265 of 1,246 weekly rows (rejections cascade because a rejected value does not enter the window). Raising the factor was not an option (plan forbids it, and a x1000 error sits inside the range these real swings cover).
- **Fix:** catalog field `ratio_scope` (`all` default, `latest`), set to `latest` for `us_on_rrp` only, with a mandatory `ratio_scope_note`. With `latest`, only the newest row of a payload is ratio-checked against the median of the window made of the stored values plus the payload's earlier rows. A full-history payload therefore passes, and a new weekly value 100x off its recent median is quarantined. Tested: scope `all` flags real history including `ratio:us_on_rrp:2021-03-31`, scope `latest` accepts the same payload and still rejects the planted x1000 value.
- **Files modified:** `src/gli/connectors/base.py`, `catalog.py`, `catalog.toml`, `tests/service/test_svc_connector_asserts.py`.
- **Commit:** 7a24dd7 (code), 3bc2d24 (evidence tests).
- **Consequences to know (unresolved, for the owner or planner):** (a) A genuine 2021-style ramp in a live weekly feed (new value over 100 times the 26-week median) would be quarantined until released; it fails safe, not silent. (b) A whole-payload x1000 scale error on a first-ever backfill of ON RRP, with nothing stored to compare against, is caught only by the static band (hi about 4.73e12) and the whole-dollar integer check in the NY Fed parser; once values are stored, the unit-switch guard (overlapping dates) and the latest-row ratio guard cover it. (c) The plan's must-have wording "no false positive over the golden history" holds for 21 series row by row and for ON RRP only under `ratio_scope = latest`.

**2. [Rule 3 - Blocking] Plan signature gaps filled**
- `check_series` as written has no way to receive a unit label, yet returns a `unit:<series>` code and plan 04-11 does the unit check itself. Added optional keyword arguments `connector`, `route`, `unit_seen`, plus `CatalogEntry.labels_for(connector, route)` (looks up `connector:route`, then `connector`). Plan 04-11's own use of `check_unit(entry.labels_for(...), ParseResult.unit_labels[series])` is unaffected.
- `base.py` cannot import `gli.redact` or `gli.httpclient` (plan 04-05 runs in parallel and is unmerged), so it duck-types: a secret is anything with `reveal()`; a client failure is recognised by class name `FetchFailed` with string `code` and `url_redacted`. This matches the interfaces plan 04-05 specifies; the contract tests use stand-ins with that shape. Not yet exercised against the real classes.
- Label format for SDMX-style csv sources is `"<UNIT> <UNIT_MULT>"` (`"EUR 6"`, `"XDC 9"`), recorded in the catalog header; the ECB and BIS connectors of plan 04-08 must build labels in that form. The six ECB reference rates have no label (the dataonly csv has no unit column).

**3. [Process] Whole-suite verify not run**
- The Task 3 verify block also lists the whole fast suite and the whole-tree scrub. The wave instructions say the orchestrator runs these after merging, so I did not run them; I ran only the scoped files and the tokens-only scrub of `src/gli/connectors`. One attempt to run the whole suite was refused by the permission layer and was not retried.

**TDD note:** all three tasks were written implementation-first because Task 1 is a tracer (framework and first proof together) and Task 3 is a port (the research copy is the oracle, so the tests cannot be red before the copy exists). Red-first was therefore not possible; mutation checks above show the tests fail when the guarded behaviour is removed. One test expectation of mine was wrong on first run (`md02_m2_full` also has a null for the newest unpublished month, 2026-11) and was corrected; no source change.

## Known Stubs

None. `catalog.toml` records no unit label for routes whose recorded responses carry none (Treasury, Fed Board, DBnomics, the ECB reference-rate csv); that is deliberate (no label invented), not a stub.

## Threat Flags

None beyond the plan's register. T-4-21 (unit errors), T-4-23 (module import by name, `load` refuses names outside `KNOWN`), T-4-24 (hand-typed bands) are mitigated and tested; T-4-22 holds (parsers treat bodies as data and fail closed).

## Issues Encountered

- `load` cannot yet be exercised against the real connector modules (04-07 to 04-10 add them); a fake module in `sys.modules` proves it returns `CONNECTOR`.
- A foreign `inspect.py` sits in the session scratchpad directory and shadows the stdlib when a script is run from there; scripts were run from the repo root instead. Not part of the repo.

## Self-Check: PASSED

- Files exist: `src/gli/connectors/{__init__,base,catalog,parsers,rrp}.py`, `catalog.toml`, `tests/service/test_svc_connector_asserts.py`, `tests/service/test_svc_parsers.py`.
- Commits exist: 7a24dd7, 3bc2d24, 5c64608 (all ancestors of HEAD).
