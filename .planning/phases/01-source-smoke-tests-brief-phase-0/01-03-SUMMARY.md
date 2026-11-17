---
phase: 01-source-smoke-tests-brief-phase-0
plan: 03
subsystem: research
tags: [research, ecb, sdmx-csv, smoke-test, release-calendar, revisions]

requires:
  - phase: 01-source-smoke-tests-brief-phase-0
    provides: "plan 01-01 Recorder, fixture and evidence layout, scrub check, integrity and parity tests"
provides:
  - "ECB Data API observed from this container: Eurosystem assets (ILM), euro area M2 (BSI) and seven reference FX keys (EXR), each with units, time basis and status flags from the CSV"
  - "Accession-month break windows, structure endpoints, failure shapes and revision behaviour recorded as fixtures plus facts"
  - "ECB release calendar entry for Oct-2026 monetary developments and the weekly statement publication rule"
  - "probe_ecb.py with parse_sdmx_csv and iso_week_friday"
affects: [01-07 cross-checks, 01-09 wave join, 01-10 phase gate, docs/SOURCES.md, G1 summary, connector tests in phase 3]

# Actuals (#2632): chars/4 over the whole realized diff (code, tests, evidence, fixtures)
actuals:
  tokens: 132000
  tasks: 3
  commits: 3
plan_head_before: ce6a2120324ee7ce8c797766107db2c4658af0ae
plan_head_after: 4fe442cc3b141253cfe3877848de2c039a02abd0

tech-stack:
  added: []
  patterns:
    - "One Recorder('ecb') per part; every fact is recomputed from its fixture by an offline test"
    - "Append-only evidence: load_evidence('ecb') returns the latest record per (kind, name)"

key-files:
  created:
    - research/phase0/probe_ecb.py
    - research/phase0/tests/test_ecb_evidence.py
    - research/phase0/evidence/ecb.jsonl
    - research/phase0/scrub_allowlist.d/ecb.txt
    - tests/fixtures/ecb/ (26 fixtures with sidecars)
  modified: []

key-decisions:
  - "includeHistory serves no earlier versions on an observation the updatedAfter call showed as revised: ECB vintages start at first fetch, as the report assumes"
  - "Week-to-date rule for ILM: map the ISO week to its Friday; 2026-W45 is Friday 2026-11-06"
  - "Reference-rate quote direction is foreign currency per 1 EUR, read from CURRENCY_DENOM=EUR and UNIT=CURRENCY in the CSV"

requirements-completed: []

coverage:
  - id: D1
    description: "Eurosystem assets and euro area M2 called with recent and earliest windows; UNIT, UNIT_MULT, TITLE_COMPL, OBS_STATUS recorded; week 2026-W45 mapped to Friday 2026-11-06"
    verification:
      - kind: unit
        ref: "research/phase0/tests/test_ecb_evidence.py (ilm and m2 tests)"
        status: pass
    human_judgment: false
  - id: D2
    description: "Seven reference-rate keys confirmed in one EXR call with quote direction recorded"
    verification:
      - kind: unit
        ref: "research/phase0/tests/test_ecb_evidence.py#test_exr_keys_lists_exactly_the_seven_keys_in_the_fixture"
        status: pass
    human_judgment: false
  - id: D3
    description: "Accession-month windows around 2015, 2023 and 2026 requested with detail=full for M2 and ILM; break attributes recorded"
    verification:
      - kind: unit
        ref: "research/phase0/tests/test_ecb_evidence.py#test_break_fact_values_appear_in_their_fixture"
        status: pass
    human_judgment: true
    rationale: "Whether the empty break attributes are acceptable evidence for the enlargement-break methodology choice is an owner judgment at G1"
  - id: D4
    description: "updatedAfter and includeHistory tested on a revised M2 observation"
    verification:
      - kind: unit
        ref: "research/phase0/tests/test_ecb_evidence.py#test_include_history_fact_matches_the_two_fixtures"
        status: pass
    human_judgment: false
  - id: D5
    description: "ECB release calendar page fetched; Oct-2026 monetary developments date and time recorded"
    verification:
      - kind: unit
        ref: "research/phase0/tests/test_ecb_evidence.py#test_calendar_oct_2026_date_time_text_is_in_the_page"
        status: pass
    human_judgment: false
  - id: D6
    description: "Failure shapes (404, 404, 400) recorded and four ECB calls repeated with both HTTP clients"
    verification:
      - kind: unit
        ref: "research/phase0/tests/test_parity.py --families=ecb; test_failure_fixture_has_the_recorded_status"
        status: pass
    human_judgment: false

duration: 31min
completed: 2026-11-17
status: complete
---

# Phase 01 Plan 03: ECB Data Portal smoke test Summary

**ECB Data API observed end to end from this container: Eurosystem assets, euro area M2 and seven EUR reference rates recorded with parity, revision behaviour tested on a revised M2 observation (no earlier versions served), and the Oct-2026 release printed as 26/11/2026 10:00 with no time zone shown.**

## Performance

- **Duration:** 31 min
- **Started:** 2026-11-17T13:45:00Z (approximate; first call recorded 13:52:56Z)
- **Completed:** 2026-11-17T14:20:00Z
- **Tasks:** 3 (tracer, data, revisions)
- **Files created:** 4 research files plus 26 fixtures with sidecars (53 files in the diff)

## What was observed

All values below are from this plan's recorded calls on 2026-11-17 (UTC); fixtures are under `tests/fixtures/ecb/`, facts in `research/phase0/evidence/ecb.jsonl`.

- **Eurosystem total assets** `ILM.W.U2.C.T000000.Z5.Z01`: `UNIT=EUR`, `UNIT_MULT=6`, `TIME_FORMAT=P7D`, `OBS_STATUS=A` throughout the window. `TIME_PERIOD` is an ISO week. Latest returned: `2026-W45` = `5913173` (Friday 2026-11-06). Earliest: `1998-W53` = `697160` (Friday 1999-01-01) then `1999-W01`. The mapping is proven by test (`1998-W53` is 1999-01-01, `2026-W45` is 2026-11-06).
- **Euro area M2** `BSI.M.U2.N.V.M20.X.1.U2.2300.Z01.E`: `UNIT=EUR`, `UNIT_MULT=6`, `DECIMALS=2`, `TIME_FORMAT=P1M`. Latest `2026-09` = `16505676.056411391` with `OBS_STATUS=P` (provisional); earlier months `A`. Earliest `1980-01` = `1080273.3292812207`.
- **Reference FX**: one EXR call returned exactly the seven keys `EXR.D.{USD,JPY,GBP,CAD,SEK,CHF,CNY}.EUR.SP00.A`, latest date 2026-11-16 (USD 1.1014, JPY 175.78, GBP 0.8345, CAD 1.5734, SEK 11.095, CHF 0.9244, CNY 7.3425). Quote direction is foreign currency per 1 EUR: `CURRENCY_DENOM` is `EUR` and `UNIT` equals `CURRENCY` in every row; the fixing is the 2.15 pm (C.E.T.) rate (from `TITLE_COMPL`). Earliest EUR/USD: 1999-01-04 = 1.1789.
- **Enlargement break windows** (detail=full, six windows, three rows each; the weekly windows were accepted so no date fallback was needed): the columns `OBS_PRE_BREAK`, `OBS_COM`, `BREAKS`, `COMPILING_ORG` and `COMPILATION` are **empty in every row of every window**. The only non-empty column matching the "COM" marker is `TITLE_COMPL`, which reads "Euro area (changing composition) ..." for both series in all six windows. The API therefore flags the changing composition in words only; it carries no machine-readable break marker at January 2015, January 2023 or January 2026 in these windows.
- **Revision behaviour**: `updatedAfter=2026-10-01T00:00:00Z` on M2 returned 21 observations, 2025-01 to 2026-09. `includeHistory=true` on the oldest of them (2025-01) and the latest (2026-09) returned **one row each, no earlier version**. The `includeHistory` response adds three columns the plain CSV does not have: `ACTION` (`Replace`), `VALID_FROM` (`2026-10-27T09:00:00Z` for both observations) and `VALID_TO` (empty, i.e. current). So the ECB exposes when the current version became valid, but not the superseded values: our vintage history starts at first fetch, as the report assumes. For ILM, `updatedAfter=2026-11-01T00:00:00Z` returned weeks 2026-W44 and 2026-W45 only.
- **Release calendar** (D-19): `calendar_mfm` prints `26/11/2026 10:00 Monetary developments in the euro area (Dataset: BSI) Reference period: Oct-2026`. **No time zone is printed** on the page (the report's "CET" is not confirmed by this page; the `VALID_FROM` of the 2026-10-27 release, 09:00Z, is consistent with 10:00 CET but that is an inference from one data point). The page also lists the following releases through Dec-2027 (30/12/2026 Nov-2026, 29/01/2027 Dec-2026, ... all printed at 10:00).
- **Weekly statement timing**: the old `press/pr/wfs/html/index.en.html` path answers 301 to `press/annual-reports-financial-statements/wfs/html/index.en.html`. That page states the weekly statements "are published on a Tuesday, and they relate to the preceding Friday" and lists four 2026 exceptions (all first-of-quarter statements published on a Wednesday or Thursday, latest 7 October 2026 for 2 October). It lists no individual statements, so the latest two reporting dates are derived by the rule (Friday 2026-11-06 published Tuesday 2026-11-10; Friday 2026-11-13 due Tuesday 2026-11-17), marked `derived: true` in the fact. Neither falls in the exceptions table. Observation: at about 14:14 UTC on Tuesday 2026-11-17 the Data API still returned 2026-W45 as the latest week, so the 17 November statement was not yet in the API at that time. Time of day of the statement is not given on the page.
- **Release lags** (fact `ecb_release_lags`, UTC date 2026-11-17): M2 2026-09 (provisional) is 48 days after month end; ILM latest Friday is 11 days old.
- **Failure shapes**: unknown series key -> 404 `application/problem+json`; unknown dataflow -> 404 `application/problem+json`; malformed key -> 400 `text/html`. No 200-with-HTML or empty-200 case was seen.
- **Structure endpoints** (all 200): `ECB_BSI1` dimensions in order `FREQ, REF_AREA, ADJUSTMENT, BS_REP_SECTOR, BS_ITEM, MATURITY_ORIG, DATA_TYPE, COUNT_AREA, BS_COUNT_SECTOR, CURRENCY_TRANS, BS_SUFFIX`; `ECB_ILM1`: `FREQ, REF_AREA, BS_REP_SECTOR, BS_ITEM, COUNT_AREA, CURRENCY_TRANS`. Dataflows BSI and EXR resolve to `ECB_BSI1` and `ECB_EXR1`.
- **httpx vs httpx2 parity** (D-09): four ECB calls made with both clients (`ilm_recent`, `bsi_m2_recent`, `exr_recent`, `fail_unknown_key`); status, decoded body SHA-256 and the three compared headers matched on all four (empty `differences`).

## Task Commits

1. **Task 1: Tracer, ILM recent window with parity, week-to-Friday test** - `fec5d92` (feat)
2. **Task 2: M2, FX, earliest windows, accession-month breaks, structure endpoints, failure shapes** - `a4efd59` (feat)
3. **Task 3: revision behaviour, release calendar, weekly statement timing** - `4fe442c` (feat)

**Plan metadata:** the `docs(01-03)` commit that adds this file follows `4fe442c`.

## Files Created/Modified

- `research/phase0/probe_ecb.py` - parts `tracer`, `data`, `revisions`; helpers `parse_sdmx_csv`, `iso_week_friday`, plus `calendar_entries`, `page_text`, `period_end`, `wfs_rule`, `wfs_exceptions`, `structure_summary`
- `research/phase0/tests/test_ecb_evidence.py` - 33 offline tests recomputing facts from fixtures
- `research/phase0/evidence/ecb.jsonl` - call, parity and fact records (append-only; the data and revisions parts were re-run during development, so superseded records of the same key remain and `load_evidence` returns the latest)
- `research/phase0/scrub_allowlist.d/ecb.txt` - two entries for a 32-hex cache-busting value in publisher HTML image URLs
- `tests/fixtures/ecb/*` - 26 fixtures with sidecars

## Decisions Made

None beyond following the plan; the statements above are findings, not new decisions. Nothing from this plan changes the report's formula or a locked decision.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] Quote-direction check in the probe was wrong**
- **Found during:** Task 2
- **Issue:** The first version tested whether each EXR title ends with "/euro"; the real titles read "US dollar/Euro ECB reference exchange rate", so the recorded flag was false and the new test failed.
- **Fix:** The fact now derives direction from the CSV columns (`CURRENCY_DENOM` all `EUR`, `UNIT` equals `CURRENCY`) and the "/Euro " title pattern; the test recomputes all three from the fixture. The data part was re-run so the evidence holds the corrected fact.
- **Files modified:** research/phase0/probe_ecb.py, research/phase0/tests/test_ecb_evidence.py
- **Committed in:** `a4efd59`

**2. [Rule 3 - Blocking] Weekly statement index page moved (301)**
- **Found during:** Task 3
- **Issue:** `wfs_index` returned 301 with an empty body, so the plan's "if 200 ... else FRED pointer" branch would have lost the ECB's own statement on timing.
- **Fix:** Followed the `Location` once (same host, `/press/` path checked before following) as `wfs_index_moved`; the old-path 301 stays recorded as `wfs_index`. One extra ECB request beyond the plan's single fetch.
- **Files modified:** research/phase0/probe_ecb.py (fixtures wfs_index and wfs_index_moved)
- **Committed in:** `4fe442c`

**3. [Plan mechanism - scrub allowlist] Two scrub hits in publisher HTML**
- **Found during:** Task 3
- **Issue:** `token32` matched a 32-hex cache-busting query value on the `social-default.jpg` image URL in `calendar_mfm.html` and `wfs_index_moved.html` (two matches per file, one distinct value per file).
- **Fix:** One allowlist line per file in `research/phase0/scrub_allowlist.d/ecb.txt` with path, pattern, SHA-256 of the matched bytes and reason, as the plan allows. The main allowlist and sidecars were not touched.
- **Committed in:** `4fe442c`

---

**Total deviations:** 3 (1 bug in the probe, 1 blocking redirect, 1 planned allowlist mechanism)
**Impact on plan:** No scope change; the redirect follow adds the page the plan wanted for item 5.

## Issues Encountered

- The plan's literal break-column filter ("contains BREAK, PRE_BREAK or COM") also matches `TITLE_COMPL`, which is the composition wording, not a break attribute. The fact keeps both lists apart (`nonempty_values` and `nonempty_break_attribute_values`) so the reading "break attributes are empty" is explicit and tested.
- The wider suite (`pytest research/phase0/tests`) and the unscoped scrub check were not run, per the same-wave isolation rule; they belong to the plan 01-09 wave join.

## Authentication Gates

None. All requests were key-free; no host was denied by the proxy.

## Known Stubs

None.

## Threat Flags

None. No new network endpoints, auth paths or schema changes beyond the two ECB hosts in the plan's threat model. The one XML parse (structure endpoints) refuses a document with a DOCTYPE or ENTITY (T-1-11 mitigation); page text from the calendar and statement pages was read by pattern only.

## Next Phase Readiness

- Plan 01-07 can compare the ILM 2026-W45 value (5913173, Friday 2026-11-06) with FRED `ECBASSETSW`, and the M2 history with DBnomics.
- For the G1 summary: the ECB releases M2 at 10:00 on the printed dates with no zone printed on the page; weekly assets arrive on Tuesdays for the preceding Friday; ECB history is not available as superseded values.
- No blockers.

## Self-Check: PASSED

All created files exist; commits `fec5d92`, `a4efd59` and `4fe442c` are ancestors of HEAD; the plan's scoped gate (`pytest research/phase0/tests/test_ecb_evidence.py research/phase0/tests/test_fixtures_integrity.py research/phase0/tests/test_parity.py -q --families=ecb`, 39 passed) and the scoped scrub check (`--families=ecb`, 53 files, 0 hits, 4 allowed) were re-run after the last commit.

---
*Phase: 01-source-smoke-tests-brief-phase-0*
*Completed: 2026-11-17*
