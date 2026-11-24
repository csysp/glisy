---
phase: 04-core-service-brief-phase-3
plan: 08
subsystem: connectors
tags: [service, connectors, ecb, boj, nyfed, bis, golden-equivalence]

requires:
  - phase: 04-core-service-brief-phase-3
    provides: connector contract, catalog, ported parsers and Wednesday stocks (plan 04-06); polite client and offline test support (plan 04-05)
provides:
  - ECB connector (ILM weekly Eurosystem assets, BSI euro area M2, EXR six reference rates)
  - BOJ connector (BS01 total assets, MD02 M2, history-only definition-step route)
  - NY Fed connector (reverse repo operations to Wednesday stocks)
  - BIS connector (WS_CBTA China times 10, named fallback for cn_pboc_assets)
affects: [04-11, 04-12, 04-13]

actuals:
  tokens: 15800   # chars/4 over the six files changed (63,022 characters), SUMMARY excluded
  tasks: 3
  commits: 3
plan_head_before: 76031406609b6d2647570397ff322e026a943602
plan_head_after: db44f42a981862d3a9e30a475397996cb9a083f2

tech-stack:
  added: []
  patterns:
    - "a connector is a module-level CONNECTOR instance; parse dispatches on Payload.route and raises ParseError(code) so no observations leave a failed payload"
    - "SDMX unit labels are built as '<UNIT> <UNIT_MULT>' (EUR 6, XDC 9) and returned in ParseResult.unit_labels for the catalog check"
    - "live request URLs are the recorded sidecar URLs; only the clock-driven end date varies (BOJ UTC month, NY Fed America/New_York date)"

key-files:
  created:
    - src/gli/connectors/ecb.py
    - src/gli/connectors/boj.py
    - src/gli/connectors/nyfed.py
    - src/gli/connectors/bis.py
    - tests/service/test_svc_ecb_boj.py
    - tests/service/test_svc_nyfed_bis.py
  modified: []

key-decisions:
  - "Definition-step observations carry role history (the route's role); BIS observations carry role fallback and flag bis_backfill; everything else role primary"
  - "ILM and BSI payloads without UNIT and UNIT_MULT columns, or with mixed units, are refused (stricter than 'when present') so a dropped unit column cannot bypass the unit check"
  - "The NY Fed connector exposes MAX_BYTES = 10,000,000 because the recorded full-history body is larger than the polite client's 5,000,000-byte default"

requirements-completed: [RD-1, RD-2]

duration: 50min
completed: 2026-11-24
status: complete
---

# Phase 04 Plan 08: ECB, BOJ, NY Fed and BIS connectors Summary

**Four publisher connectors that parse the recorded history fixtures to the golden inputs with zero missing, extra or differing values (the three BOJ M2 definition-step months come from the second series code), request exactly the recorded URL shapes, and give a failure code with no observations for every recorded failure shape.**

## What was built

- `src/gli/connectors/ecb.py`: `CONNECTOR` with routes `ILM`, `BSI`, `EXR` (primary) and disabled `REVISIONS`, `OTHER_FLOWS` with reasons. Three requests, the exact recorded shapes. Parse: `parsers.parse_ecb_csv`; ILM `TIME_PERIOD` through `ecb_week_to_friday` to `ea_eurosystem_assets`; BSI `YYYY-MM` to `ea_m2`; EXR `CURRENCY` to `ECB_EXR_<CCY>`; OBS_STATUS P gives flag `provisional`; labels `EUR 6`. 404 is `not_found`, other 4xx `bad_request`, other statuses `parse`.
- `src/gli/connectors/boj.py`: routes `BS01`, `MD02` (primary), `MD02_DEFSTEP` (history, enabled, never in `requests`), disabled `GETMETADATA` and `GETDATALAYER`. URLs `format=csv&lang=en&db=..&code=..&startDate=..&endDate=<UTC month of the fetch clock>`. Parse via `parse_boj_csv` (fails closed on NEXTPOSITION); a JSON body where CSV was requested is a `bad_request` failure; a payload that holds another series code, mixed units or a non-monthly frequency is refused; null months are never emitted; `MD02_DEFSTEP` emits only the catalog `definition_step_months`, flag `definition_step`.
- `src/gli/connectors/nyfed.py`: route `rp`. Request `startDate=2003-01-01&endDate=<America/New_York date of ctx.now>&operationType=reverserepo`. Parse: `parse_nyfed_operations`, `overnight_reverse_repo`, `wednesday_stocks` up to the earlier of the payload URL `endDate` and the latest `operationDate` in the body.
- `src/gli/connectors/bis.py`: route `WS_CBTA` (role fallback). `requests` returns nothing; `fallback_requests(ctx, ["cn_pboc_assets"])` returns the recorded request. `bis_rows` and `bis_times_10` ported from `research/phase1/pull_pboc.py`; every row role `fallback`, flag `bis_backfill`, label `XDC 9`.
- The other three connectors return an empty tuple from `fallback_requests`.

## Evidence (all run in this worktree, offline)

`uv run --group research pytest tests/service/test_svc_nyfed_bis.py tests/service/test_svc_ecb_boj.py -q`:

```
........................................                                 [100%]
40 passed in 2.13s
```

(25 in `test_svc_ecb_boj.py`, 15 in `test_svc_nyfed_bis.py`; the plan required at least 10 in the first.) Equivalence results, each as (missing, extra, differing) counts of zero against the golden text compared as floats:

| Input | Rows compared | Result |
|---|---|---|
| `ea_eurosystem_assets` (ILM) | 1,298 (1,250 from 2002-12) | 0 / 0 / 0 |
| `ea_m2` (BSI) | 297 (286 from 2002-12) | 0 / 0 / 0 |
| `ECB_EXR_USD/JPY/GBP/CAD/SEK/CHF` | each against `research/phase1/inputs/ECB_EXR_<CCY>.csv` | 0 / 0 / 0, all six |
| `jp_boj_assets` (BS01) | 287 | 0 / 0 / 0 |
| `jp_m2` (MD02 alone) | 286 golden | exactly the 3 definition-step months missing, 0 extra, 0 differing |
| `jp_m2` (MD02 plus MD02_DEFSTEP) | 286 | 0 / 0 / 0; exactly 3 rows flagged `definition_step`; 2026-11 (null, unpublished) not emitted |
| `us_on_rrp` (NY Fed Wednesday stocks) | 1,246 (541 zeros) | 0 / 0 / 0 |
| `cn_pboc_assets` BIS months | the 73 `bis_backfill` months of the golden provenance | all 73 equal as floats and as exact decimal text; 319 BIS rows parsed in total |

Other checks, each in the two test files:
- Request URLs: ECB ILM, BSI, EXR and BOJ BS01, MD02, NY Fed (clock 2026-11-17 21:00 UTC) and BIS fallback canonical URLs equal the recorded sidecar URLs. The BOJ end date follows the clock (December gives `endDate=202612`); the NY Fed end date uses the New York date (02:00 UTC on 18 Nov gives 2026-11-17, 05:30 UTC gives 2026-11-18); `MAMS3ANM2C` never appears in a live BOJ request.
- Units: ILM and BSI labels `EUR 6` pass `base.check_series` with the catalog entry; a planted `EUR,3` gives exactly `unit:<series>`. BOJ `100 million yen` passes and a planted `million yen` gives `unit:jp_boj_assets`. BIS `XDC 9` passes, a planted UNIT_MULT 6 is refused by the parser and the label `XDC 6` gives `unit:cn_pboc_assets`.
- Failure shapes with no observations: ECB `fail_unknown_key` and `fail_unknown_flow` (404, `not_found`), `fail_malformed_key` (400 HTML, `bad_request`); BOJ `fail_csv_requested`, `fail_unknown_code`, `fail_unknown_db` (400 JSON, `bad_request`; the same body under HTTP 200 is also `bad_request`); a planted BOJ CSV with `NEXTPOSITION,251` raises `ParseError` ("paged"); NY Fed `fail_bad_date` (400, empty body, `bad_request`) and planted non-JSON, `{}`, empty-operations and fractional-dollar bodies; BIS `fail_unknown_structure` (404, `not_found`) and planted `abc`, `NaN`, `Infinity` values.
- Hosts and redirects: for all four, `PoliteClient.get` to a foreign host or to `http://` raises `FetchFailed(host_not_allowed)` with zero transport calls; a scripted 302 is not followed (one call per request) and `parse` refuses it. A transport error becomes a `FetchFailure` (code `transport`, redacted URL) through `fetch_requests`.
- End-to-end replay: ECB and BOJ `fetch` through the real `PoliteClient` and `FixtureTransport` answered every request from the recorded fixtures (no misses) and the payloads parse; with only ILM recorded the other two requests come back 599 and fail without observations.
- NY Fed "no invented Wednesday": the same body with a URL `endDate` a week later returns the identical rows and none after 2026-11-17; an earlier URL `endDate` cuts the series at 2026-01-14.
- Mutation checks (each reverted): removing the `definition_step` flag and the null-skip made 4 BOJ tests fail; changing `Decimal * 10` to `* 100` and removing the latest-operation cap made 4 NY Fed/BIS tests fail.
- `uv run --group research ruff check` over the six files: `All checks passed!`. `research/phase0/scrub_check.py --tokens-only` over the four connector files: `4 files scanned, 0 hits`. Grep for the forbidden dollar-index names over my files: no hits. `git diff --stat HEAD -- research tests/fixtures tests/fixtures_history` prints nothing.

## Deviations from Plan

**1. [Rule 2 - Missing critical functionality] ILM and BSI refuse payloads that carry no unit columns.**
The plan says labels are built "when present". A payload that silently drops `UNIT` or `UNIT_MULT` would skip the catalog unit check (T-4-32), so the parse raises `ParseError` instead; mixed units in one payload are refused too. The EXR payload (no unit columns by design) returns no label. Files: `ecb.py`, test `test_ecb_refuses_a_payload_without_unit_columns_or_with_mixed_units`. Commit 9f15ed0 (tests), 7e30107 (code).

**2. [Rule 2] Stricter BIS port.** `bis_rows` additionally requires `UNIT_MEASURE` equal `XDC` (the label is `XDC 9`) and rejects NaN and infinity (the research copy accepts them through `Decimal`). On the recorded body the output equals the research `pull_pboc.bis_rows` (tested). Commit db44f42.

**3. [Rule 3 - gap found, not fixable in this plan] The polite client's 5,000,000-byte cap is smaller than the NY Fed history.** The recorded `rp_results_2003_onward.json` is 6,758,962 bytes. A `PoliteClient` built with the default cap turns this request into a `too_large` failure (test `test_nyfed_full_history_is_larger_than_the_default_client_cap` shows the failure and shows a client built with `max_bytes=nyfed.MAX_BYTES` fetching and parsing it). I did not edit `httpclient.py` (wave-2 module). The connector exposes `nyfed.MAX_BYTES = 10_000_000`. **Plan 04-11 (the caller that builds the client) must construct the client for `nyfed` with `max_bytes >= nyfed.MAX_BYTES`, or the plan must narrow the live NY Fed window; otherwise the NY Fed leg fails every run.** The full-history request each run also fetches about 6.8 MB for one new Wednesday; the plan fixed the recorded shape so I kept it.

**4. [Process] Small duplication.** `_status_error` (status to failure code) is repeated in `boj.py`, `nyfed.py` and `bis.py`, and public as `status_error` in `ecb.py`, because `base.py` is a frozen wave-2 module. It is a candidate to move into `base.py` later.

**5. [Process] Whole-suite verify not run.** The plan's Task 3 verify also lists the whole fast suite and `scrub_check.py --tokens-only src/gli` over the whole tree. The wave instructions say the orchestrator runs these after the merge, so I ran only my two test files, `ruff check` and the scrub over my four connector files.

**TDD note:** Red-first was not possible for Task 1 (tracer: connector and proof together) and Task 3 (ports with the research copy as oracle). Mutation checks above show the tests fail when the guarded behaviour is removed. All tests passed on their first run after being written; the one failure on first run (`source_key_for` refusing the unknown-flow failure fixture URLs) was a test-helper problem fixed by passing an explicit source key.

## Choices a later plan relies on

- `Obs.role`: `primary` for ECB, BOJ MD02/BS01 and NY Fed rows; `history` for the three `definition_step` rows; `fallback` for every BIS row. Plan 04-11 and the seed plan 04-12 should treat `role` and `flag` as authoritative.
- BOJ `endDate` is the month of the fetch clock in UTC; the NY Fed `endDate` is the America/New_York date.
- `ParseError.code` values used: `not_found` (404), `bad_request` (other 4xx, BOJ JSON error body), `parse` (everything else, including 3xx and 5xx statuses).
- `FetchContext.purpose` is ignored by all four connectors (every request is the recorded shape for run, backfill and canary).

## Known Stubs

None.

## Threat Flags

None beyond the plan's register. T-4-30 (host allow-list refused before any request), T-4-31 (fail-closed parsers, error bodies and statuses give codes, no observations) and T-4-32 (unit labels, planted UNIT_MULT, Decimal times 10) are mitigated and tested.

## Self-Check: PASSED

- Files exist: `src/gli/connectors/{ecb,boj,nyfed,bis}.py`, `tests/service/test_svc_ecb_boj.py`, `tests/service/test_svc_nyfed_bis.py`.
- Commits exist and are ancestors of HEAD: 7e30107, 9f15ed0, db44f42.
