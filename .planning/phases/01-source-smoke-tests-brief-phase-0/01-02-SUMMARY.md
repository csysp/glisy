---
phase: 01-source-smoke-tests-brief-phase-0
plan: 02
subsystem: research-sources
tags: [research, fred, alfred, vintages, smoke-test, point-in-time, httpx, httpx2]

requires:
  - phase: 01-source-smoke-tests-brief-phase-0
    provides: "Recorder, load_evidence, scrub_check.py and the --families scoping from plan 01-01"
provides:
  - "research/phase0/probe_fred.py: --part tracer|v2|alfred|all, idempotent (a re-run replays recorded fixtures and makes no request)"
  - "FRED API v2 recent and earliest windows plus metadata facts for all 14 series (units, frequency, last_updated, copyright_id, quote_direction for the seven DEX series)"
  - "Route records fred_v2_header, fredgraph_csv, fred_v1_url_key, alfredgraph_csv, alfred_downloaddata_post with serves_vintages and limits"
  - "Vintage count, earliest and latest vintage and observation range for all 14 series from the ALFRED downloaddata forms"
  - "Sample vintages for the five US pillar series and DEXUSEU; WTREGEN and WDTGAL unit-switch facts recomputed by test"
  - "Failure shapes: v2 bad cursor 400, v1 without key 400, fredgraph unknown series 404, ALFRED vintage before the first 404, multi-id and comma-list traps"
  - "One bounded ALFRED bulk POST outcome and the single-vintage backfill request count (not run)"
  - "174 recorded fixtures (114 fred, 60 alfred) with sidecars, evidence in fred.jsonl and alfred.jsonl, 65 offline checks"
affects: [01-09, 01-10, G1 route decision, phase-3 connector design, phase-3 vintage backfill]

actuals:
  tokens: 55000   # chars/4 over the realized diff of code, tests and evidence (research/); recorded fixtures excluded
  tasks: 3
  commits: 3
plan_head_before: ce6a2120324ee7ce8c797766107db2c4658af0ae
plan_head_after: 0bdf2c9b8d0ae66a6251ca8beb93a7d63bbf6a99

tech-stack:
  added: []
  patterns:
    - "Idempotent recording: get() replays a fixture whose sidecar exists, put_fact()/put_route() skip a record equal to the stored one, so a re-run costs no requests and adds no duplicates"
    - "Facts about a page or CSV are tied to the fixture and re-derived by the tests from the fixture bytes, never from constants"
    - "v2 windows: cursor step-back on 400, filter by series_id, follow pages inside the series only when the latest or first value is not yet in view"

key-files:
  created:
    - research/phase0/probe_fred.py
    - research/phase0/tests/test_fred_evidence.py
    - research/phase0/evidence/fred.jsonl
    - research/phase0/evidence/alfred.jsonl
    - research/phase0/scrub_allowlist.d/fred.txt
    - research/phase0/scrub_allowlist.d/alfred.txt
    - tests/fixtures/fred/ (57 bodies and 57 sidecars)
    - tests/fixtures/alfred/ (30 bodies and 30 sidecars)
  modified: []

key-decisions:
  - "FRED v2 with the proxy header and fredgraph.csv serve current values only (vintage parameters ignored, byte-identical body); the container's point-in-time route is ALFRED, alfredgraph.csv one series and one vintage per request, plus the downloaddata POST for several vintages in one request"
  - "The deployed-service route stays FRED v1 with the key in the URL (documented, not callable here); its vintage claim is documentation, not evidence, until the owner runs it with a key"

patterns-established:
  - "A publisher token inside a fixture body (a Google sign-in client id in page JavaScript, a per-chart token in an ALFRED image URL) is allowlisted per family with the SHA-256 of the matched bytes and a reason, never in a sidecar or an evidence file"

requirements-completed: []

coverage:
  - id: D1
    description: "FRED API v2 answered through the proxy-injected header for all 14 series with recent and earliest windows and units, frequency, last_updated and copyright_id from the JSON"
    verification:
      - kind: unit
        ref: "research/phase0/tests/test_fred_evidence.py::test_v2_meta_latest_first_facts_match_their_fixtures (14 parametrised cases)"
        status: pass
    human_judgment: false
  - id: D2
    description: "Route records for fred_v2_header, fredgraph_csv, fred_v1_url_key, alfredgraph_csv and alfred_downloaddata_post, each with what it can and cannot do"
    verification:
      - kind: unit
        ref: "research/phase0/tests/test_fred_evidence.py::test_fred_routes_exist_with_boolean_serves_vintages, test_route_verdicts_agree_with_the_recorded_behaviour, test_alfred_routes_exist, test_bulk_post_outcome_is_recomputed_from_the_zip"
        status: pass
    human_judgment: true
    rationale: "Choosing the FRED access route for the US leg is the owner's decision at G1; this plan records the evidence"
  - id: D3
    description: "Earliest vintage, latest vintage and vintage count for all 14 series; sample vintages; backfill request count written down and not run"
    verification:
      - kind: unit
        ref: "research/phase0/tests/test_fred_evidence.py::test_vintage_facts_match_the_downloaddata_fixture (14 cases), test_sample_vintage_headers_carry_the_requested_vintage, test_full_backfill_request_count_equals_the_recomputed_sums"
        status: pass
    human_judgment: false
  - id: D4
    description: "WTREGEN and WDTGAL values at the 2025-10-16, 2025-11-05 and 2025-12-04 vintages; the scale ratio recomputed from the fixtures"
    verification:
      - kind: unit
        ref: "research/phase0/tests/test_fred_evidence.py::test_wtregen_unit_switch_is_recomputed_from_the_fixtures, test_wdtgal_unit_check_is_recomputed_from_the_fixtures"
        status: pass
    human_judgment: false
  - id: D5
    description: "Failure shapes recorded: v2 invalid cursor 400, v1 without key 400, fredgraph unknown series 404, ALFRED vintage before the first 404, multi-id vintage trap"
    verification:
      - kind: unit
        ref: "research/phase0/tests/test_fred_evidence.py::test_failure_shapes_are_recorded_with_their_status, test_vintage_before_the_first_one_is_a_404, test_multi_id_and_comma_traps_match_their_fixtures"
        status: pass
    human_judgment: false
  - id: D6
    description: "Each FRED host called with both clients (parity); at most 120 FRED and ALFRED requests; no key in any fixture, sidecar or evidence record"
    verification:
      - kind: unit
        ref: "pytest research/phase0/tests/test_fred_evidence.py research/phase0/tests/test_fixtures_integrity.py research/phase0/tests/test_parity.py -q --families=fred,alfred (65 passed)"
        status: pass
      - kind: other
        ref: "uv run --group research python -I research/phase0/scrub_check.py --families=fred,alfred (176 files scanned, 0 hits, exit 0)"
        status: pass
    human_judgment: false

duration: 25min
completed: 2026-11-17
status: complete
---

# Phase 1 Plan 02: FRED and ALFRED Source Smoke Tests Summary

**FRED v2 and fredgraph.csv serve current values only (vintage parameters are ignored); point-in-time vintages come from ALFRED, one GET per series and vintage or several vintages in one zipped download via the downloaddata POST, which worked on its single bounded attempt.**

## Performance

- **Duration:** about 25 min (first live call 13:53Z, last commit 14:12Z; start time was not captured at spawn)
- **Completed:** 2026-11-17
- **Tasks:** 3 (1 tracer, 2 auto)
- **Requests:** 87 call records in `fred.jsonl` and `alfred.jsonl` (57 + 30), 5 parity repeats and 2 retried attempts, so 94 requests recorded in the final evidence; plus 2 requests whose records were removed on purpose (see Deviations). About 96 in all, under the cap of 120 (D-10, D-20).
- **Tests:** 65 passed (`--families=fred,alfred`); scrub check 0 hits

## Accomplishments

- **FRED v2 (route 1), 14 of 14 series.** Recent and earliest windows are recorded for `WALCL`, `WDTGAL`, `WTREGEN`, `RRPONTSYD`, `M2NS`, `ECBASSETSW`, `JPNASSETS` and the seven `DEX*` series. Every series answered HTTP 200 on the first cursor tried; no 400 step-back was needed. Units, frequency, `last_updated` and `copyright_id` are quoted from the JSON. `copyright_id` is `copyrighted: citation required` for `RRPONTSYD`, `ECBASSETSW` and `JPNASSETS` and `public domain: citation requested` for the other eleven. Latest observations as of 2026-11-17: `WALCL`, `WDTGAL`, `WTREGEN` 2026-11-11 (6758867, 912134, 914370 millions of US dollars); `RRPONTSYD` 2026-11-16 (0.182, billions, 2026-11-11 is `.`); `M2NS` 2026-09-01 (23339.6 billions); `ECBASSETSW` 2026-11-06 (5913173 millions of euros); `JPNASSETS` 2026-10-01 (6261882, 100 million yen); the seven `DEX*` series 2026-11-13.
- **Quote directions, read from the `units` string.** `DEXUSEU` and `DEXUSUK` are `usd_per_foreign`; `DEXJPUS`, `DEXCHUS`, `DEXCAUS`, `DEXSDUS`, `DEXSZUS` are `foreign_per_usd`. Each DEX meta, latest and first fact carries `quote_direction`.
- **v2 cannot serve vintages.** With `realtime_start`, `realtime_end`, `series_id` and `observation_start` added, the body is byte-identical to the request without them (same SHA-256, fact `v2_ignores_vintage_params`). The v2 index page lists exactly one endpoint, `fred/v2/release/observations`. A cursor that is not an observation date answers 400 `{"code":400,"message":"Variable next_cursor is invalid."}`.
- **`fredgraph.csv` is current-only.** With `vintage_date=2020-01-09` it still returned 3 rows dated after 2020-01-09 (through 2020-01-29). An unknown series id answers 404 with a 29,443-byte HTML page. The FRED OECD mirror of China M2 (`MABMM201CNM189N`) last observation is 2013-12-01, which agrees with the report's "stopped in 2013".
- **FRED v1 without a `api_key` parameter answers 400** `Variable api_key is not set` even though the proxy adds the key header, so v1 cannot be exercised from this container. The deployed-service route (key from environment or a mounted file, key redacted from URLs in logs, errors, fixtures and stored fetch records) is recorded as documented only; `serves_vintages` is `true` there with the basis stated as documentation, not as run evidence.
- **ALFRED vintage lists, 14 of 14.** Parsed from the `form_selected_vintage_dates` select on each `downloaddata` page. Counts and earliest vintages: `WALCL` 801 from 2011-07-07; `WDTGAL` 801 from 2011-07-07; `WTREGEN` 932 from 2008-12-18; `RRPONTSYD` 2644 from 2016-03-28; `M2NS` 1164 from 1996-12-12; `DEXUSEU` 662 from 2014-03-18; the other DEX series 660 to 662 from 2014-03-18; `ECBASSETSW` 349 from 2020-02-25; `JPNASSETS` 166 from 2013-02-05. Latest vintages run to 2026-11-16 (the DEX series and `RRPONTSYD`).
- **Sample vintages.** `alfredgraph.csv` with one id and one `vintage_date` returned a header suffix equal to the requested vintage in all 7 samples (`WALCL` at 2020-01-09 and at its earliest vintage; the earliest vintage of `WDTGAL`, `WTREGEN`, `RRPONTSYD`, `M2NS`, `DEXUSEU`). In every sample the last row is dated on or before the vintage date. `WALCL` at 2020-01-09 ends 2020-01-08 at 4149544; the current view has later weeks.
- **Unit switch (D-07), from the data.** `WTREGEN` at the common date 2025-10-29 is `957.990` in the 2025-11-05 vintage and `957990` in the 2025-12-04 vintage: ratio 1000.0, `switch_observed` true. `WDTGAL` at the common date 2025-10-15 is `851952` in both the 2025-10-16 and 2025-12-04 vintages: ratio 1.0, `switch_observed` false. The earliest `WTREGEN` vintage (2008-12-18) also holds billions (`79.632`).
- **Traps.** A vintage before the first (`WALCL`, 2010-03-01) answers 404 with an empty body (`text/html` content type). `id=WALCL,WDTGAL` with one vintage gives header `WALCL_20200109,WDTGAL_20261117`: only the first column honours the vintage, and `cosd` and `coed` are ignored (rows from 2002-12-18 to 2026-11-11). `vintage_date=2020-01-09,2020-01-16` applied only the first date.
- **Bulk POST (D-05 evidence, one attempt).** The `downloaddata` form has no hidden fields and no `action`; it posts to its own URL. A single POST with three vintages (2020-01-09, 2020-01-16, 2020-01-23), observations 2019-12-01 to 2020-01-31, file type 2 and file format csv returned HTTP 200 `application/zip` (940 bytes: `README.txt` and one CSV). The CSV header is `observation_date,WALCL_20200109,WALCL_20200116,WALCL_20200123` and unreleased observations are empty fields, not `.`. So several vintages of one series arrive in one request. Only 3 vintages were requested; a full-history POST was not tried.
- **Backfill count, not run.** A full single-vintage GET backfill through `alfredgraph.csv` needs 5410 requests for the four US pillar inputs (`WALCL` 801, `WDTGAL` 801, `RRPONTSYD` 2644, `M2NS` 1164) and 11488 for all 14 series. At the recorder's 2 s pause that is about 3 hours for the pillar inputs. The POST route may cut this to roughly one request per series; that is untested at scale.
- **Parity (D-09).** Five repeats with the other client (`api.stlouisfed.org` three times, `fred.stlouisfed.org` once, `alfred.stlouisfed.org` once): status, decoded body SHA-256 and the three compared headers matched every time. Each of the three hosts was called with both clients.

## Task Commits

1. **Task 1: Tracer, one FRED v2 call for WALCL with parity, facts and an offline test** - `4f876ff` (feat)
2. **Task 2: FRED v2 for 14 series, fredgraph.csv, series pages, v1 failure shape, routes** - `1b825dd` (feat)
3. **Task 3: ALFRED vintage lists, samples, unit switch, traps, one POST, backfill count** - `0bdf2c9` (feat)

**Plan metadata:** committed with this SUMMARY (docs).

## Files Created/Modified

- `research/phase0/probe_fred.py` - the probe (1298 lines); parts `tracer`, `v2`, `alfred`, `all`; helpers `get`, `put_fact`, `put_route`, `v2_window`, `parse_series_page`, `parse_download_form`, `inspect_bulk_response`
- `research/phase0/tests/test_fred_evidence.py` - 65 offline checks tied to fixture bytes
- `research/phase0/evidence/fred.jsonl`, `alfred.jsonl` - call, parity, fact and route records
- `research/phase0/scrub_allowlist.d/fred.txt` (20 entries), `alfred.txt` (14 entries) - publisher tokens inside HTML fixture bodies
- `tests/fixtures/fred/`, `tests/fixtures/alfred/` - recorded bodies and sidecars

## Decisions Made

- The route decision belongs to the owner at G1. The evidence points to: current values from v2 (header) or `fredgraph.csv`; container-side vintages from ALFRED (`alfredgraph.csv` per vintage, or the `downloaddata` POST for several at once); deployed-service vintages from FRED v1 with the key from the environment or a mounted file.
- A re-run of any part is free: recorded fixtures are replayed and equal records are not appended. `--refetch` is not exposed on the command line; set `probe_fred.REFETCH` deliberately to re-request.
- Series page facts are parsed by label from visible text only (`Units:`, `Frequency:`, `Updated:`, `Next Release Date:`, `Source:`, `Release:`); page text is data and never followed.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 2 - Missing critical] "Latest" and "first" facts could not be the latest and first values with the planned window sizes**
- **Found during:** Task 2
- **Issue:** By 2026-11-17 the H.10 release had published through 2026-11-13, but a `limit=8` window from 2026-11-02 ends at 2026-11-11, so the planned "latest" fact would not have been the latest. The `WTREGEN` earliest window (`limit=3`) is all `.`: its values start 2002-12-18, after 884 missing weeks from 1986-01-08.
- **Fix:** `v2_window` follows pages inside the series (`_more2`) for the seven DEX recent windows and, for the earliest windows, continues until a non-missing value is seen (`WTREGEN` needed three extra pages with `limit=300`). Facts record `pages_fetched` and the fixture that holds the value. About 10 extra requests.
- **Files modified:** `research/phase0/probe_fred.py`
- **Commit:** `1b825dd`

**2. [Rule 1 - Bug] Two misdirected fetches were removed and redone**
- **Found during:** Task 2
- **Issue:** (a) The FRED API index (`/docs/api/fred/`) was first stored as `v2_docs_index`, but the real version 2 index is `v2/index.html`, linked from it. (b) The first `WTREGEN` follow page was fetched with `limit=3` while the code said 300.
- **Fix:** Deleted the two fixture pairs and their `call` records from the uncommitted evidence, then refetched: the root page as `fred_docs_root_index`, the linked page as `v2_docs_index`, and `v2_rel20_wtregen_first_more2` at `limit=300`. The two original requests were made (counted in the 96 above) but have no record.
- **Commit:** `1b825dd`

**3. [Plan wording] The bulk POST used file format csv, not the form default**
- **Found during:** Task 3
- **Issue:** The plan says to send the form's default file-type field. The form's `file_type` default (2, observations by vintage date, all observations) was sent; its `file_format` default is `xlsx`.
- **Fix:** Sent `file_format=csv` (zipped CSV) so the response can be read with the standard library. This does not change which vintages the form serves. The fixture extension is `zip`, which matched the response content type.
- **Commit:** `0bdf2c9`

**4. [Rule 3 - Blocking] Publisher tokens in fixture bodies tripped the scrub check**
- **Found during:** Tasks 2 and 3
- **Issue:** 34 `token32` hits, all in HTML bodies: a Google sign-in client id in the pages' JavaScript config (every FRED and ALFRED page) and, in the 8 series pages, a per-chart token in an ALFRED graph image URL (different on every page, so not a shared key). No hit in a sidecar or an evidence file.
- **Fix:** One allowlist line per hit in `scrub_allowlist.d/fred.txt` (20) and `alfred.txt` (14), with the SHA-256 of the matched bytes and the reason, as the plan allows. The generator refuses any hit that does not follow a known marker. I did not read the owner's key to compare it with these tokens; the plan forbids that. The key is added only on `api.stlouisfed.org`, and these bodies come from `fred.stlouisfed.org` and `alfred.stlouisfed.org`.
- **Files modified:** `research/phase0/scrub_allowlist.d/fred.txt`, `alfred.txt`
- **Commits:** `1b825dd`, `0bdf2c9`

**Total deviations:** 4, none changing scope. **Impact:** about 12 more requests than the plan's call list, still under the cap.

## Authentication Gates

None. No code in this plan adds, reads or prints the FRED key; it is added by the proxy on `api.stlouisfed.org`. The FRED v1 call was made without a key on purpose, to record its failure shape.

## Issues Encountered

- Two requests needed a second attempt (`downloaddata_dexcaus`, `vintage_comma_list`); both ended 200.
- Environment: the worktree guard rejects compound git commands and long shell heredocs, so code was applied from the scratchpad. The commit ledger file `gsd-plan-head-before-01-02` was copied into the shared git directory by path; `plan_head_before` is the worktree base asserted at start.
- The scratchpad directory is shared with sibling plans; one file there was overwritten by another executor, so this plan's scratch scripts use the prefix `p0102_`.
- Not exercised: the full-history POST, FRED v1 with a key, and the `fred.stlouisfed.org` multi-series current view.

## Known Stubs

None. No placeholder values, empty data sources or TODO markers in files created by this plan.

## Threat Flags

None beyond the plan's register (T-1-07 to T-1-09, T-1-SC). The one new interaction, the ALFRED `downloaddata` form POST, is a single request on a key-free host and is covered by T-1-09. The Google sign-in client id and the per-chart tokens in page bodies are public publisher markup, handled by the per-family allowlists.

## Next Phase Readiness

Plan 01-09 can add `fred` and `alfred` to the wave join. The G1 summary can state: v2 and `fredgraph.csv` are current-only; ALFRED is the vintage route from this container; the bulk POST works for several vintages; the full single-vintage backfill is 5410 GETs for the pillar inputs. Open point for later plans: `WTREGEN` and `WDTGAL` differ in their pre-2002 coverage (`WTREGEN` values start 2002-12-18 although the series range starts 1986-01-08), and the ALFRED bulk CSV leaves unreleased observations empty where FRED uses `.`.

## Self-Check: PASSED

- All created files exist on disk: `probe_fred.py`, `test_fred_evidence.py`, `fred.jsonl`, `alfred.jsonl`, both allowlists, 114 files in `tests/fixtures/fred/`, 60 in `tests/fixtures/alfred/`.
- Commits `4f876ff`, `1b825dd`, `0bdf2c9` are ancestors of HEAD (3 commits since `ce6a212`).
- `uv run --group research pytest research/phase0/tests/test_fred_evidence.py research/phase0/tests/test_fixtures_integrity.py research/phase0/tests/test_parity.py -q --families=fred,alfred`: 65 passed.
- `uv run --group research python -I research/phase0/scrub_check.py --families=fred,alfred`: 176 files scanned, 0 hits.
- `grep -c '"kind": "call"'` over both evidence files: 87.
