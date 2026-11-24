---
phase: 04-core-service-brief-phase-3
plan: 10
subsystem: connectors-fallbacks
tags: [service, connectors, fallbacks, treasury, federal-reserve-board, dbnomics, zip-hardening, k68]

requires:
  - phase: 04-core-service-brief-phase-3
    provides: "04-05 PoliteClient, canonical_url and the fixture transport; 04-06 connector contract (base.py), catalog and fixed loader list"
provides:
  - "dbnomics.CONNECTOR: ea_m2 fallback from the ECB BSI M2 mirror, equal to golden on all 297 overlapping months"
  - "treasury.CONNECTOR: us_tga fallback on Wednesdays from the TGA closing balance, no holiday carry"
  - "fedboard.CONNECTOR: us_m2 (H.6 M2_N.M) and the six H.10 rates from the Board XML packages, equal to golden on every overlapping month and day, with archive and XML hardening"
  - "fedboard.read_package, MAX_MEMBERS, MAX_MEMBER_BYTES, MAX_RATIO (and MAX_TOTAL_BYTES)"
affects: [04-11 runner and fallback routing, 04-13, 04-14 canary]

actuals:
  tokens: 18000   # chars/4 over the files this plan changed (71,841 characters)
  tasks: 3
  commits: 3
plan_head_before: 76031406609b6d2647570397ff322e026a943602
plan_head_after: 3b7e13cf5dd7ae7ace2c5779cd753075ecb1dc4e

tech-stack:
  added: []
  patterns:
    - "fallback-only connector: requests() is empty, fallback_requests(ctx, series_ids) builds the recorded request shape, every Obs has role fallback"
    - "a series is matched by code and then verified against the attributes and description the XML states; a mismatch fails closed instead of reading another series"
    - "zip read in memory with declared-size, ratio, member-count, total-size, nested and encrypted refusals; XML refused before parsing, then streamed with iterparse and clear()"

key-files:
  created:
    - src/gli/connectors/dbnomics.py
    - src/gli/connectors/treasury.py
    - src/gli/connectors/fedboard.py
    - tests/service/test_svc_fallbacks.py
  modified: []

key-decisions:
  - "Treasury value is read from open_today_bal of the TGA Closing Balance row, not close_today_bal as the plan text says: the recorded file and SOURCES.md S-02 show close_today_bal is the string null on every post-2022 row. If close_today_bal ever holds a number it must equal open_today_bal, else the parse fails closed."
  - "A fallback activation emits no row for a holiday Wednesday (Treasury has no record). The primary carries the previous day (golden 2026-11-11 equals Treasury 2026-11-10); the fallback does not invent that carry."
  - "DOCTYPE/ENTITY scan covers .xml members only: the genuine frb_common.xsd in both packages holds a bare DOCTYPE line and is never parsed."
  - "Board H6 and H10 requests use the package-level source key fedboard:H6:package and fedboard:H10:package; observation keys are fedboard:H6:<code> and fedboard:H10:<code>."

requirements-completed: [RD-1, RD-2]

duration: 75min
completed: 2026-11-24
status: complete
---

# Phase 4 Plan 10: Fallback connectors Summary

**Three fallback-only connectors (DBnomics ECB M2 mirror, Treasury TGA closing balance, Federal Reserve Board H.6 and H.10 XML packages), each reproducing the golden primary values on every overlapping date in the recorded data, with zip-bomb and XML-entity hardening proven on planted inputs.**

## What was built

- `src/gli/connectors/dbnomics.py`: route `ECB_BSI_M2` (fallback for `ea_m2`), source key `dbnomics:ECB_BSI:M.U2.N.V.M20.X.1.U2.2300.Z01.E`. Parses `series.docs[0]` period and value arrays; checks provider, dataset, series code and monthly frequency against the pinned values; null and "NA" months skipped. Three disabled routes (providers/datasets, search, other series) carry reasons.
- `src/gli/connectors/treasury.py`: route `dts_operating_cash_balance` (fallback for `us_tga`), source key `treasury:dts:operating_cash_balance`. `window_request(start, end)` is the recorded request shape; `fallback_requests` uses clock minus 35 days to clock date, `page[size]=100`. `closing_balances(document)` reads the TGA closing row; only Wednesdays become rows. Fails closed on a changed unit format (`$1,000,000`), a paged response, a garbled number, two closing rows for a date, or disagreeing balance fields.
- `src/gli/connectors/fedboard.py`: routes `H6` and `H10` (fallback) and `H41` (disabled, K26). `read_package`, `refuse_xml_declarations`, a streaming `iterparse` collector, the pinned series (`M2_N.M` in dataset `H6_M2`; the six H.10 codes with currency and quote direction), and `ND` handling.
- `tests/service/test_svc_fallbacks.py`: 65 tests.

## Evidence (commands actually run, in this worktree)

- `uv run --group research pytest tests/service/test_svc_fallbacks.py -q -s`: `65 passed in 4.75s` (13 after Task 1, 26 after Task 2, 65 after Task 3). Printed reports from that run:
  - `dbnomics ea_m2: 561 mirror rows, 297 overlapping golden months, 0 differences` (and every golden month is present in the mirror).
  - `fedboard H6 us_m2: 813 rows, 813 overlapping golden months, 0 differences`.
  - `fedboard H10 overlapping golden days, 0 differences: DEXUSEU 6988 (ND skipped 282), DEXJPUS 14003 (ND skipped 572), DEXUSUK 14009 (ND skipped 566), DEXCAUS 14015 (ND skipped 560), DEXSDUS 14008 (ND skipped 567), DEXSZUS 14009 (ND skipped 566)`; the package days equal the golden days exactly, no -9999 in any row.
  - `treasury us_tga: 0 recorded Wednesdays overlap golden, worst relative difference 0.0000` and `golden Wednesday 2026-11-11 equals Treasury closing balance of 2026-11-10 (912134)`.
- `uv run --group research pytest tests/service/test_svc_fallbacks.py tests/service/test_svc_connector_asserts.py tests/service/test_svc_parsers.py -q`: `129 passed in 11.96s`.
- `uv run --group research python -I research/phase0/scrub_check.py --tokens-only src/gli/connectors`: `scrub check: 14 files scanned, 0 hits`. `ruff check` on my four files: all checks passed. A grep for the forbidden dollar-index names over my four files finds nothing. `git diff --stat HEAD -- tests/fixtures tests/fixtures_history research` prints nothing.
- Acceptance greps: `fallback_requests` in dbnomics 1, `api.db.nomics.world` 3, `Closing Balance` in treasury 2, `api.fiscaldata.treasury.gov` 2, `MAX_RATIO` in fedboard 6, `iterparse` 2, `DOCTYPE` 6.
- Red first: Task 2 and Task 3 tests were written and run before the connector modules existed (ImportError at collection), then implemented. Task 1 is a tracer (implementation and test together).
- Mutation checks, by hand, each reverted and verified with `cmp`: `MAX_RATIO` raised to 10**9 gave 2 failures (the ratio-bomb test and the constants test); the DOCTYPE/ENTITY refusal disabled gave 6 failures; the Treasury Wednesday filter removed gave 5 failures.
- Planted hostile inputs, all refused with `ParseError` and nothing written to disk (zip `extract` and `extractall` patched to raise, working directory emptied and checked): 33 members (32 accepted); a member of 64,000,001 bytes (refused from its declared size, zero bytes decompressed); an incompressible member over a lowered cap; 5,000,000 zero bytes (ratio far over 100); a forged central-directory size of 50 on that bomb; nested zip by name and by content; duplicate member names; encrypted flag; total size cap; DOCTYPE with entities, bare DOCTYPE, bare ENTITY, lowercase, `<! DOCTYPE`, in the data member and in another `.xml` member; a UTF-16 document. For the DOCTYPE cases `ET.iterparse` is patched to fail the test if reached, so the refusal is proven to come before parsing.

## Deviations from Plan

**1. [Rule 1 - plan premise wrong] Treasury reads `open_today_bal`, not `close_today_bal`**
- **Found during:** Task 2 data exploration. Every recorded post-2022 TGA row has `close_today_bal` = the string `"null"`; the closing balance sits in `open_today_bal` of the "Closing Balance" row (SOURCES.md S-02 says the same). Following the plan literally would give zero rows always.
- **Fix:** value taken from `open_today_bal` of the closing row; a numeric `close_today_bal` must equal it or the parse fails closed. A test proves the arithmetic on the recorded rows (opening + deposits - withdrawals = closing, and each day's opening equals the previous recorded day's closing).
- **Files:** `src/gli/connectors/treasury.py`, `tests/service/test_svc_fallbacks.py`. **Commit:** d976dd1.

**2. [Rule 1 - plan premise wrong] The Wednesday agreement test has no data to compare**
- The plan expects a relative-difference report on Wednesdays present in both the Treasury responses and golden. The three recorded Treasury responses contain no Wednesday (the 2026-11-11 Wednesday is Veterans Day with no record; `ocb_recent` covers 11-06 to 11-13 without it; `ocb_first` is from 2005 and uses other account types). The overlap is therefore 0 and the tolerance check (< 0.05) ran on nothing. The test prints that count instead of passing silently, and adds the one recorded comparison that exists (golden Wednesday 2026-11-11 equals Treasury's closing balance of 2026-11-10, 912134, exact). The Wednesday-row logic is proven on rows synthesised from the recorded Tuesday rows (labelled synthetic in the tests). **The tolerance claim "Treasury agrees with the H.4.1 Wednesday level within a stated tolerance" is not demonstrated by recorded data.** It needs a recorded Treasury window containing a Wednesday with a record (a one-off recording or the canary).
- **Commit:** d976dd1.

**3. [Rule 3 - blocking] DOCTYPE scan limited to `.xml` members**
- The genuine `frb_common.xsd` in both packages begins with a bare `<!DOCTYPE xs:schema>`; scanning every `.xml` and `.xsd` member (my first version) refused the real packages. The `.xsd` members are never parsed or written, so only `.xml` members are scanned. A test pins this fact for both recorded packages. **Commit:** 3b7e13c.

**4. [Rule 2 - security addition] `MAX_TOTAL_BYTES` = 128,000,000**
- The plan names three limits; 32 members of 64 MB each held in memory would still be 2 GB. Added a total cap and refusals for encrypted members, duplicate member names and a declared size above the ratio limit (checked before any decompression). **Commit:** 3b7e13c.

**5. [Rule 2 - correctness] Fail-closed series checks beyond the plan text**
- Treasury: paged response (more than one page means a truncated 35-day window), unit-format change, two closing rows for one date. Board: series attributes (`FREQ`, `UNIT`, `UNIT_MULT`, `FX`, `ADJUSTED`), dataset id, exact description and quote direction, month-end dating for H.6, unrecognised `OBS_STATUS`, the `-9999` placeholder under an available status. DBnomics: provider, dataset, series code, frequency, duplicate periods. `closing_balances(..., allow_paged=True)` exists only so tests can read the recorded probe pages (`ocb_recent`, `ocb_first`), which `parse` itself refuses as paged.

## Contract gaps and notes for the runner (plan 04-11) and the owner

- `base.fetch_requests` only walks `connector.requests(ctx)`, so the `fetch` of these three connectors returns an empty list. A fallback must be fetched by calling `fallback_requests(ctx, series_ids)` and `base.perform` for each request. There is no fallback-fetch helper in `base.py` (not edited, by instruction); the runner has to provide the loop and the `FetchFailed` handling.
- One H.10 package request returns all six rates and one H.6 request returns `us_m2`; `parse` returns every series of the package regardless of which `series_ids` triggered the request, so the runner should filter rows to the series it needs.
- Both Board packages are served by `www.federalreserve.gov`; the compressed zips are 1,419,790 and 2,088,268 bytes, under `PoliteClient`'s 5,000,000-byte cap (parsing the H.6 and H.10 data members takes about 0.4 s and 1.5 s).
- **WALCL (US Fed total assets) has no verified fallback.** The H.4.1 package was never recorded (it exceeded the 5 MB recorder cap, K26) and FRED mirror pages for H.4.1 were never recorded either, so no connector, route request or catalog fallback exists for it. `fedboard` declares the `H41` route disabled with that reason. Nothing was invented. Likewise the FRED mirrors `ECBASSETSW` and `JPNASSETS` have no recorded data response and are opted out (COVERAGE.md).
- K26 (whether "Fed direct" stays a named fallback) is still an open owner item. The Board's packages end 2027-03-31 and the Data Download Program page 2027-07-01; after that `fedboard` has nothing to read. This plan builds the connector against the recorded files and decides nothing about K26.
- A fallback activation must not set `degraded`; the rows carry `source_key`s `dbnomics:ECB_BSI:...`, `treasury:dts:operating_cash_balance`, `fedboard:H6:M2_N.M`, `fedboard:H10:<code>`, from which the runner can record `fallback_sources`.
- No unit label is emitted by any of the three (the DBnomics document and Treasury's response state none the catalog could compare; the Board's `UNIT_MULT` is verified inside the parse instead). `catalog.toml` has no `dbnomics`, `treasury` or `fedboard` label keys, consistent with this.
- Treasury's holiday behaviour differs from the primary: on 2026-11-11 FRED (and so golden) holds 912134 (the 2026-11-10 balance carried), while the fallback has no row. If the primary is missing on a holiday Wednesday, the fallback cannot fill it.

## Known Stubs

None.

## Unverified / not run

- No live request was made; no canary. The request URLs are checked against the recorded sidecar URLs, not against the live service.
- The Treasury Wednesday agreement tolerance (see Deviation 2) was not demonstrated on recorded data.
- The whole fast suite (`pytest -q -m "not slow"`) and the unscoped scrub were not run, by instruction (the orchestrator runs them after the wave merge).
- Python 3.14 not run (3.13.18 here). `ruff format` was not applied: the existing source files are not format-clean either, so it is not a project convention yet.

## Threat Flags

None beyond the plan's register: T-4-37 (zip bomb) and T-4-38 (XML entities) are mitigated and tested with planted inputs; T-4-39 (fallback overriding a primary) holds at the connector side (every row has role `fallback`; the store-side drop is plan 04-04 and was not re-tested here); T-4-40 (holiday as zero or carried) is mitigated and tested; T-4-SC (package installs): none, stdlib only.

## Self-Check: PASSED

- Files exist: `src/gli/connectors/{dbnomics,treasury,fedboard}.py`, `tests/service/test_svc_fallbacks.py`.
- Commits exist and are ancestors of HEAD: 0ffeb3d (Task 1), d976dd1 (Task 2), 3b7e13c (Task 3).
