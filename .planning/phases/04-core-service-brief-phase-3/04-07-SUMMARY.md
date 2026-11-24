---
phase: 04-core-service-brief-phase-3
plan: 07
subsystem: connectors
tags: [service, connectors, fred, alfred, vintages, synthetic-fixtures, d-07, d-08]

requires:
  - phase: 04-core-service-brief-phase-3
    provides: connector contract, catalog, ported parsers (plan 04-06); polite client, Secret, settings, FixtureTransport (plan 04-05)
provides:
  - "src/gli/connectors/fred.py: CONNECTOR with v1, v1rt, v2, fredgraph, alfredgraph, downloaddata and mirror routes, select_routes, paging fetch, fetch_fallback"
  - "tests/service/svc_synthetic.py: deterministic generator of labelled synthetic v1 documents from recorded files"
  - "tests/fixtures_service: README and six synthetic files (three v1 real-time documents with sidecars)"
  - "tests/service/test_svc_fred.py (52 tests) and test_svc_fixtures_service.py (10 tests)"
affects: [04-11, 04-13, 04-16]

actuals:
  tokens: 24400   # chars/4 over the files this plan wrote (97,499 characters, including the committed fixtures)
  tasks: 3
  commits: 4
plan_head_before: 76031406609b6d2647570397ff322e026a943602
plan_head_after: d7cab5bd7618b81442373d1bbfc658b5afd8ab0f

tech-stack:
  added: []
  patterns:
    - "one route decision (select_routes) returns the routes to run or the reason text; the key is only a Secret in a params mapping or a header holder, revealed in base.perform"
    - "low-level format parsers are lenient on the series id; the dispatcher parse() refuses a series the service does not consume"
    - "synthetic fixtures live in their own root, are generated and compared byte for byte, and say synthetic in README, sidecar and body"

key-files:
  created:
    - src/gli/connectors/fred.py
    - tests/service/svc_synthetic.py
    - tests/service/test_svc_fred.py
    - tests/service/test_svc_fixtures_service.py
    - tests/fixtures_service/README.md
    - tests/fixtures_service/fred_v1/WALCL_rt_page1.json
    - tests/fixtures_service/fred_v1/WALCL_rt_page1.meta.json
    - tests/fixtures_service/fred_v1/WALCL_rt_page2.json
    - tests/fixtures_service/fred_v1/WALCL_rt_page2.meta.json
    - tests/fixtures_service/fred_v1/WTREGEN_rt.json
    - tests/fixtures_service/fred_v1/WTREGEN_rt.meta.json
  modified:
    - .gitattributes
    - .planning/config.json

key-decisions:
  - "The keyless fredgraph route is built and tested but a live run uses it only when GLI_FRED_KEYLESS_ROUTE=1; without a key and without that flag FRED is skipped with the reason 'no key' (K30 stays an owner decision)"
  - "A backfill needs a key: without one it is skipped even with the keyless flag, because fredgraph holds no vintages"
  - "alfredgraph and downloaddata are parse-only routes (declared disabled, reason K30); no request builder produces them"
  - "RRPONTSYD is the us_on_rrp mirror: Wednesdays only, billions x 10^9 by Decimal, whole dollars required, role fallback whatever route carried it"

patterns-established:
  - "Contract helper beyond the Protocol: fetch_fallback(client, ctx, series_ids) pages the fallback requests; plan 04-11 must call it instead of performing fallback_requests one by one"

requirements-completed: [RD-1, RD-2, RD-4, RO-3, RQ-1]

duration: 100min
completed: 2026-11-24
status: complete
---

# Phase 04 Plan 07: FRED and ALFRED connector Summary

**FRED connector with a single route decision, keyed v1 current and real-time routes, a v2 release 17 fallback for the six H.10 rates, the RRPONTSYD mirror, ALFRED vintage parsers (single-vintage files and the vintage matrix zip) and labelled synthetic v1 fixtures; the recorded history of all nine series reproduces the golden inputs exactly.**

## What was built

- `src/gli/connectors/fred.py`: `CONNECTOR` (satisfies `base.Connector`), `select_routes(settings, purpose)`, `requests`, `fallback_requests`, `fetch` (follows v1 pages by offset, max 200 pages, one request per series per page), `fetch_fallback` (v2 pages by `next_cursor`, stops when the cursor leaves the requested series), `parse` (dispatches by URL shape), `parse_v1`, `parse_v2_release`, `parse_alfredgraph`, `parse_downloaddata_zip`, `parse_fredgraph`, `source_key_for`, and the declared `ROUTES` (seven live or parse routes plus four disabled entries with reasons: ECBASSETSW, JPNASSETS, other v2 releases, MYAGM2JPM189S).
- `tests/service/svc_synthetic.py` and `tests/fixtures_service`: generator and three synthetic v1 real-time documents (WALCL pages 1 and 2 from the recorded vintage matrix, WTREGEN from the two recorded vintage files), each with a sidecar (`synthetic: true`, `generated_by`, `derived_from`, `sha256`, key-free URL, `fetched_utc` set to the never-fetched sentinel 1970-01-01), README listing every file with its sources and citing assumption A1.
- `.gitattributes`: `tests/fixtures_service/** -text`. `.planning/config.json`: `workflow.test_command` now also runs `scrub_check.py tests/fixtures_service` (only that key changed).

## Evidence (every command was run in this worktree)

- Tracer, after the first commit: `uv run --group research pytest tests/service/test_svc_fred.py -q` gave `11 passed`. For each of the nine series the connector parse of the recorded fredgraph file (file named by `research/phase1/inputs/<id>.provenance.json`) has zero missing, zero extra and every value equal by `repr` against the golden inputs from 2002-12 (WALCL 1,248, WDTGAL 1,248, M2NS 286, each of the six H.10 rates 6,004 rows per RESEARCH; the test asserts length and list equality, not the numbers).
- RED then GREEN for Task 2 (tests committed first as `a4ad277`): `30 failed, 22 passed` against the tracer (the 22 passing were the tracer tests plus the request-builder and route tests, which the tracer already satisfied), then `52 passed in 1.81s` after `7cd78e6`.
- Task 3: `62 passed` for `test_svc_fred.py` plus `test_svc_fixtures_service.py`; with the neighbouring service tests (`test_svc_guards`, `test_svc_parsers`, `test_svc_connector_asserts`) `155 passed in 9.81s`.
- `research/phase0/scrub_check.py --tokens-only src/gli`: `44 files scanned, 0 hits`. `research/phase0/scrub_check.py tests/fixtures_service`: `7 files scanned, 0 hits`. `grep -rc 'api_key=' tests/fixtures_service`: 0 for every file. `git check-attr text -- tests/fixtures_service/fred_v1/WALCL_rt_page1.json`: `text: unset`. `git diff --stat HEAD -- tests/fixtures tests/fixtures_history`: empty.
- Mutation checks (each reverted, `diff` against a saved copy printed no difference): disabling the v1 paging condition failed the paging test; disabling the Wednesday rule failed the RRPONTSYD tests (2); removing the "value unchanged" skip in the matrix parser failed 3 tests; disabling the member-count check failed the zip-bomb test only after I rewrote that test (see Deviations); disabling both size guards failed it too.
- Planted-file tests in `test_svc_fixtures_service.py` prove the integrity checks bite: a key parameter in a sidecar URL, an unlabelled sidecar, a changed body (hash), an unlisted file, a missing source and a body without the synthetic flag are each reported.

## What the tests establish about the plan's must-haves

- Routes: with a sentinel key a run is nine v1 requests (one `series_id` each, key a `Secret` in `params`, canonical URL without it); no key and no flag gives `select_routes == "no key"`, no request and `fetch` returns `[Skipped("fred", "no key")]`; with the flag nine fredgraph requests whose canonical URLs equal the recorded history sidecar URLs; a backfill is nine v1rt requests with realtime 1776-07-04 to 9999-12-31. No built request (any config, any purpose, fallbacks included) holds two series ids, a vintage list, an alfred host or `downloaddata`.
- Paging and no per-vintage loop: through a `FixtureTransport` serving the two committed WALCL pages, `fetch` issued offsets 0 then 5 (exactly one further page) and ten requests in total for nine series; a full-history backfill through `v1_realtime_full` made nine requests, one per series.
- Vintages: v1 real-time rows give `known_at = realtime_start` at T00:00:00Z, `vintage_kind pit`; "." is not emitted; a changed value gives one row per vintage. The recorded matrix gives 2020-01-15 first at 2020-01-16 and no second row at 2020-01-23. alfredgraph earliest files are known at the header vintage; the 404 empty-body file gives code `no_vintage`; the multi-id trap file is refused (two series columns).
- Unit switch: the recorded WTREGEN pair (957.990 against 957990 for 2025-10-29, read from `vintage_wtregen_20251105.csv` and `vintage_wtregen_20251204.csv`) and the committed synthetic WTREGEN page both give `unit_switch:us_tga:2025-10-29` through `check_series(previous_by_date=...)`.
- v2: recorded release 17 pages for all six rates (`first` and `recent`) equal the golden values on every returned date and pass `check_unit` against the catalog labels; a page that spills into the next series keeps only the requested one; the chain test followed `next_cursor` twice and stopped when the cursor named DEXUSNZ, with the key seen on the wire only as a Bearer header; the recorded 400 responses (`v2_bad_cursor`, `v1_observations_no_key`) give code `bad_request` and no observations; a 404 gives `not_found`.
- Secrets: with a sentinel key and a transport that answers 500 (three attempts each), the key appears on the wire only; stored payload text, `repr` of the results and the captured DEBUG log do not contain it. The key is revealed in one place in `fred.py` (the Bearer holder); everything else is `base.perform`.

## Deviations from Plan

**1. [Rule 1 - wording of a plan reference] `check_vintage_switch` does not exist.** The plan names it; `base.py` has `is_unit_switch` and `check_series(..., previous_by_date=...)`, whose code is `unit_switch:<series>:<date>`. The tests use `check_series`. No change to base.py.

**2. [Rule 1 - plan premise] Recorded v2 data for ECBASSETSW, JPNASSETS and other releases does exist.** The plan (and COVERAGE.md) say "no recorded data response" for the ECBASSETSW and JPNASSETS mirrors and "release ids never recorded" for other v2 releases, but `tests/fixtures/fred` holds `v2_rel271_ecbassetsw_*`, `v2_rel266_jpnassets_*`, `v2_rel20_*`, `v2_rel21_*` and `v2_rel379_rrpontsyd_*`. The routes are still declared disabled, as the plan and COVERAGE opt-out require, but their reasons say "opted out (COVERAGE.md): copyright-tagged mirror, K31 and K37; no FRED fallback in the catalog" and "only release 17 is a service fallback (K68 item 4)" rather than repeating the incorrect claim. The COVERAGE.md wording is now stale for these rows; plan 04-16 or the orchestrator should correct it.

**3. [Rule 3 - contract gap, additive] Paging needs a helper beyond the Protocol.** `Connector.fallback_requests` returns requests only, and v2 and the mirror page. I added `fred.fetch_fallback(client, ctx, series_ids)` (module level, not on the Protocol). Plan 04-11 must use it (or its own paging) for the H.10 and us_on_rrp fallbacks. I used the private helper `base._is_fetch_failed` from the same package rather than editing base.py.

**4. [Rule 2 - fail closed] Extras beyond the plan text.** The dispatcher `parse` refuses any series outside `SERIES` and `MIRRORS` (code `missing`), while the low-level parsers pass an unmapped id (such as WTREGEN) through under its own id so the unit-switch evidence can be parsed; the three synthetic documents also carry `"synthetic": true` in the body; a v1 or v2 chain that exceeds 200 pages ends with a `FetchFailure` coded `too_many_pages` (a new code, not in the client's list); the mirror requires a whole-dollar result and raises `ParseError` otherwise.

**5. [Test hardening] First zip-bomb test did not discriminate.** My first version used a malformed matrix, so disabling the member-count check did not fail it (found by mutation). Rewritten so each planted zip is a valid matrix apart from the property under test; the mutations then fail it.

**TDD note:** Task 1 (tracer) and its tests were written together, so red-first was not possible for it. Task 2 was red-first (30 failures recorded above). Task 3 added tests for already-existing behaviour, with the planted-file tests and a git attribute check standing in for red evidence.

## Known Stubs

None. The v1 fixtures are synthetic by design (assumption A1) and are not stubs; they are labelled and must be replaced by the first keyed live recording.

## Unverified or not run

- No keyed v1 response and no v2 response from the live service was ever seen by this plan. The v1 real-time shape (A1), `count`/`offset`/`limit` semantics and the 100,000-row limit are documentation-level. The v2 `limit` of 10,000 and the first cursor date 2002-12-02 are my choices: the recorded v2 pages used limits 1, 3 and 8 and cursors on dates the series has; a cursor on a date without an observation was never tried. If the live answer differs, the failure is a code (`bad_request`) and no observation.
- Whether nine requests per run (plus pages) stay within FRED's own rate limits or the K30 line was not measured; no live request was made.
- ALFRED `downloaddata` and `alfredgraph` are parsed from recorded files only.
- The whole fast suite (`pytest -q -m "not slow"`) and the unscoped whole-tree scrub were not run, by instruction (the orchestrator runs them after the merge). Only the scoped files above were run.
- Python 3.14 was not run (3.13.18 here).

## Threat Flags

None beyond the plan's register. T-4-25 (key leakage) and T-4-26 (zip bomb), T-4-27 (synthetic mistaken for recorded), T-4-28 (per-vintage loop) and T-4-29 (unit switch) are mitigated and tested as listed above. T-4-SC: no package added.

## Notes for later plans

- 04-11: use `fred.fetch_fallback` and the `ParseResult.unit_labels` of v2 pages (keyed by series id, text as the page prints it, for `check_unit(entry.labels_for("fred", "v2"), ...)`); v1 and fredgraph carry no label. Obs for v2 and the mirror have `role="fallback"`, v1 and fredgraph `primary`, v1rt and ALFRED files `history`.
- 04-16: record A1 (synthetic v1 fixtures), the K30 handling of the keyless route (`GLI_FRED_KEYLESS_ROUTE`), the COVERAGE.md correction in Deviation 2, and the unverified v2 limit and cursor date.

## Self-Check: PASSED

- Files exist: `src/gli/connectors/fred.py`, `tests/service/svc_synthetic.py`, `tests/service/test_svc_fred.py`, `tests/service/test_svc_fixtures_service.py`, `tests/fixtures_service/README.md`, the six files under `tests/fixtures_service/fred_v1/`.
- Commits are ancestors of HEAD: 43dde45, a4ad277, 7cd78e6, d7cab5b.
