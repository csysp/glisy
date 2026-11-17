---
phase: 01-source-smoke-tests-brief-phase-0
plan: 04
subsystem: research
tags: [research, boj, api, code-discovery, smoke-test, japan-m2, release-timing]

requires:
  - phase: 01-source-smoke-tests-brief-phase-0
    provides: Recorder, fixtures layout, scrub check, --families scoping (plan 01-01)
provides:
  - BOJ total assets code (MABJMTA) and Japan M2 code (MAM1NAM2M2MO) discovered from getMetadata, with data confirming both
  - Japan M2 start facts for the G1 January 2003 baseline decision (null 2003-01 to 2003-03, first value 2003-04; M2+CDs values for the same months)
  - Answer to the ten-day accounts question (not exposed through the API)
  - BOJ failure shapes, default-language behaviour, getDataLayer call and release timing
  - research/phase0/probe_boj.py helpers parse_boj_csv and find_code_by_name
affects: [01-09 wave join, 01-10 phase gate, G1 summary, phase 4 BOJ connector, docs/SOURCES.md]

actuals:
  tokens: 81000
  tasks: 3
  commits: 3
plan_head_before: ce6a2120324ee7ce8c797766107db2c4658af0ae
plan_head_after: 76b3e5cf935003e4ff6d6c55ddb8ae0a34e98f4c

tech-stack:
  added: []
  patterns:
    - "Recorder.fetch plus _fetch reuse: a recorded call is reused on rerun unless --refetch is given"
    - "Codes are discovered from metadata by name at run time and rediscovered from the fixture in the tests"

key-files:
  created:
    - research/phase0/probe_boj.py
    - research/phase0/tests/test_boj_evidence.py
    - research/phase0/evidence/boj.jsonl
    - tests/fixtures/boj/ (18 bodies with sidecars, including the API manual PDF and the release schedule XLSX)
  modified: []

key-decisions:
  - "Fact fields that would collide with Recorder.fact's own 'name' argument are recorded as series_name"
  - "A rerun reuses a call already recorded on disk (body, sidecar and call record agree) so reruns do not add load on a host that warns about access frequency; --refetch forces a new request"
  - "No splice or combined series is derived for M2 before 2003-04; both series are recorded side by side for G1"

patterns-established:
  - "Failure answers are recorded as facts with HTTP status, JSON STATUS, MESSAGEID and message, never raised"
  - "A release schedule published as a spreadsheet is read with stdlib zipfile and ElementTree, no extra dependency"

requirements-completed: []

coverage:
  - id: D1
    description: "BOJ total assets code discovered from BS01 getMetadata by name and its data fetched through getDataCode"
    verification:
      - kind: unit
        ref: "research/phase0/tests/test_boj_evidence.py#test_total_assets_code_is_rediscovered_from_the_metadata_fixture"
        status: pass
    human_judgment: false
  - id: D2
    description: "Japan M2 code discovered from MD02 metadata with unit and averaging basis, and the absence of an end-of-period M2 series"
    verification:
      - kind: unit
        ref: "research/phase0/tests/test_boj_evidence.py#test_m2_codes_are_rediscovered_from_the_md02_metadata"
        status: pass
      - kind: unit
        ref: "research/phase0/tests/test_boj_evidence.py#test_no_end_of_period_m2_row_exists_in_md02"
        status: pass
    human_judgment: false
  - id: D3
    description: "Japan M2 2003-01 to 2003-06 window and the M2+CDs values for the same months, as G1 facts"
    verification:
      - kind: unit
        ref: "research/phase0/tests/test_boj_evidence.py#test_m2_start_2003_facts_match_the_csv_window"
        status: pass
      - kind: unit
        ref: "research/phase0/tests/test_boj_evidence.py#test_m2cds_2003_values_match_the_csv_window"
        status: pass
    human_judgment: true
    rationale: "Whether the January 2003 baseline needs a splice or a later start is the owner's G1 decision, not a test result"
  - id: D4
    description: "Ten-day accounts are not exposed through the API"
    verification:
      - kind: unit
        ref: "research/phase0/tests/test_boj_evidence.py#test_ten_day_accounts_are_not_exposed_per_the_recorded_evidence"
        status: pass
      - kind: unit
        ref: "research/phase0/tests/test_boj_evidence.py#test_ten_day_accounts_are_scheduled_but_not_marked_for_the_data_search"
        status: pass
    human_judgment: false
  - id: D5
    description: "Failure shapes, default-language behaviour, one getDataLayer call and at least three parity records"
    verification:
      - kind: unit
        ref: "research/phase0/tests/test_boj_evidence.py#test_failure_fixtures_carry_the_recorded_statuses"
        status: pass
      - kind: unit
        ref: "research/phase0/tests/test_boj_evidence.py#test_at_least_three_boj_calls_have_parity_records"
        status: pass
    human_judgment: false
  - id: D6
    description: "Observed release lags and the BOJ release schedule for both inputs"
    verification:
      - kind: unit
        ref: "research/phase0/tests/test_boj_evidence.py#test_release_lag_last_updates_equal_the_data_fixtures"
        status: pass
      - kind: unit
        ref: "research/phase0/tests/test_boj_evidence.py#test_release_schedule_dates_match_the_spreadsheet_fixture"
        status: pass
    human_judgment: false

duration: 15min
completed: 2026-11-17
status: complete
---

# Phase 1 Plan 04: BOJ Source Smoke Tests Summary

**Both BOJ series codes (total assets MABJMTA, Japan M2 MAM1NAM2M2MO) were discovered from getMetadata and confirmed with data; Japan M2 starts at 2003-04, the BOJ ten-day accounts are not in the API, and release lags are 5 days (total assets) and 11 days (M2).**

## Performance

- **Duration:** about 15 min
- **Completed:** 2026-11-17
- **Tasks:** 3 of 3 (1 tracer, 2 auto)
- **Files:** probe, test file, evidence file and 18 fixture bodies with sidecars under `tests/fixtures/boj/`

## Accomplishments

- **Total assets code (ROADMAP SC2).** `getMetadata?db=BS01` lists 38 series, all MONTHLY. The only row whose name path is `Assets/Total` is `MABJMTA`, "Bank of Japan Accounts/Assets/Total (Assets, or Liabilities and Net Assets) (s)", unit 100 million yen, 1998-04 to 2026-10, LAST_UPDATE 20261105. `getDataCode` returns 6261882 for 2026-10 (exact JSON text) and 800652 for 1998-04. The code came from the metadata, not from the research notes; the test rediscovers it from the fixture.
- **Japan M2 code (ROADMAP SC2).** `getMetadata?db=MD02` yields exactly one non-seasonally-adjusted M2 level series: `MAM1NAM2M2MO`, "M2/Average Amounts Outstanding/Money Stock", 100 million yen, MONTHLY, 2003-04 to 2026-10, LAST_UPDATE 20261111. The averaging basis is average amounts outstanding, from the name. 2026-10 = 12913808. **No end-of-period M2 series exists** (12 MD02 rows contain "M2"; the end-of-period rows belong to M3 and to the discontinued M2+CDs). CSV and JSON for the same window carry identical values.
- **Japan M2 start (G1 fact).** For `startDate=200301&endDate=200306` the BOJ returns the CSV text `null` for 2003-01, 2003-02 and 2003-03 and 6767067 for 2003-04 (then 6770869, 6777550). The discontinued M2+CDs average series (`MAMS3ANM2C`, 1998-04 to 2008-04, name prefixed "(discontinued)" and marked "(Reference)") has 6756623, 6714952, 6740837, 6795761, 6802107, 6809617 for the same six months. At 2003-04 the two differ (6,767,067 vs 6,795,761), so a splice is a methodology choice. Nothing is spliced or derived here.
- **Ten-day accounts.** Not exposed through the API. The manual lists BS01 as the only Bank of Japan Accounts database (BS02 is Financial Institutions Accounts), BS01 holds MONTHLY series only, and no ten-day wording occurs in the manual. In addition the release schedule spreadsheet lists "Bank of Japan Accounts (Every Ten Days)" (three releases a month, 10:00 a.m., for example 2026-11-04, 11-12, 11-25) **without** the `*` mark that denotes availability on the BOJ Time-Series Data Search. Not checked: series inside other databases (MD06, MD08, MD09); by their names they are not the ten-day accounts.
- **Failure shapes (D-13).** Unknown code gives HTTP 400, JSON `{"STATUS":400,"MESSAGEID":"M181013E","MESSAGE":"Nonexistent series code：1"}` (full-width colon; the 1 counts the missing codes). Unknown database `ZZ99` gives 400 `M181005E` "Invalid database name". `format=csv` with a nonexistent code still returns a JSON error body with `Content-Type: application/json; charset=utf-8`. With `lang` omitted the answer is Japanese, carries both `*_J` and English columns, and is encoded **Shift_JIS** (`text/csv; charset=Shift_JIS`), not UTF-8. In a CSV data answer a missing value is the literal text `null`.
- **getDataLayer (once).** `getDataLayer?format=json&lang=en&db=BS01&frequency=M&layer=1&startDate=202609&endDate=202610` returned STATUS 200 and 38 series, equal to the metadata count (layer 1 is mandatory; layers 2 to 5 are optional; `*` is a wildcard, per manual II.3.(3)).
- **Release timing (D-19).** The BOJ publishes a "Schedule for Releases of Statistical Data (From July 2026 to June 2027)" as an XLSX (`tkohyos.xlsx`, issued June 30, 2026), reached from the statistics index in two links. For `*`-marked rows (on the Time-Series Data Search at around 8:50 a.m. JST): Money Stock (Preliminary Figures) is 2026-11-11 (for Oct.) and 2026-12-09 (for Nov.); Bank of Japan Accounts / Others is 2026-11-05 and 2026-12-03; the two loan rows are 2026-11-09 / 12-07 (Article 33) and 2026-11-11 / 12-09 (Article 38). The observed LAST_UPDATE values equal the scheduled dates (total assets 20261105, M2 20261111). Observed lag from month end to LAST_UPDATE for October 2026: total assets 5 days, M2 11 days; to the UTC date of the run (2026-11-17) 12 and 6 days. The launch notice prints "February 18, 2026" as the API launch date.
- **Parity (D-09).** Five parity records over three calls (`metadata_bs01` recorded three times during the tracer iterations, `metadata_md02`, `fail_unknown_code`). httpx and httpx2 agree on status, body hash and headers for both metadata calls; for `fail_unknown_code` status and headers agree and the body hash differs. The two bodies were not kept, so the cause is not verified; the error body carries a per-request `DATE` timestamp, which is the likely reason.

## Task Commits

1. **Task 1 (tracer): total assets code from BS01 metadata and its data** - `fdd51e3` (feat)
2. **Task 2: Japan M2, 2003 start, ten-day accounts, layer call, failure shapes** - `9391367` (feat)
3. **Task 3: launch notice, release schedule, observed lags** - `76b3e5c` (feat)

The tracer gate ran in place: the tracer's `<verify>` (this plan's tests plus integrity and parity for `boj`, and the scoped scrub check) passed, then expansion continued.

## Verification (this plan's scoped gate)

- `uv run --group research pytest research/phase0/tests/test_boj_evidence.py research/phase0/tests/test_fixtures_integrity.py research/phase0/tests/test_parity.py -q --families=boj`: 41 passed.
- `uv run --group research python -I research/phase0/scrub_check.py --families=boj`: 37 files scanned, 0 hits.
- All task acceptance criteria re-checked: fixtures present; `boj_total_assets_code`, `boj_m2_start_2003`, `ten_day_accounts_exposed`, `boj_release_lags` and `boj_release_schedule` facts present; 3 `fail_*.meta.json`; `layer_bs01.json` and `notice_launch.html` non-empty; at least one parity record.
- The whole suite and the unscoped scrub check were not run (same-wave isolation); they belong to plan 01-09 Task 1.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 3 - Blocking] Fact field `name` collides with `Recorder.fact`'s own argument**
- **Found during:** Task 1
- **Issue:** the plan asks for the series "name" in the fact; `Recorder.fact(name, ...)` already takes `name`, so `**view` raised `TypeError`.
- **Fix:** the field is `series_name`.
- **Files modified:** `research/phase0/probe_boj.py`, `research/phase0/tests/test_boj_evidence.py`
- **Commit:** fdd51e3

**2. [Rule 1 - Bug] BS01 metadata starts with a layer heading row that has no code and no frequency**
- **Found during:** Task 1 (first run recorded frequencies `["", "MONTHLY"]`)
- **Fix:** `bs01_frequencies` and its series count are computed over rows with a SERIES_CODE; the heading rows are counted separately.
- **Commit:** fdd51e3

**3. [Rule 1 - Bug] BOJ CSV prints a missing value as `null`, and the Japanese default answer is Shift_JIS**
- **Found during:** Task 2 (first M2 start fact recorded the text "null" as a value; the default-language fixture failed a UTF-8 decode)
- **Fix:** `csv_periods` maps `null` and empty to `None`; `decode_boj_text` tries UTF-8 and falls back to CP932; the facts were re-recorded (later records supersede earlier ones by key).
- **Commit:** 9391367

**4. [Rule 2 - Missing critical] Reruns reuse recorded calls**
- **Found during:** Task 2 (a crash after most calls had been recorded would otherwise have repeated about 14 requests against a host that warns about access frequency)
- **Fix:** `_fetch` reuses a call whose body, sidecar and call record agree; `--refetch` forces a new request.
- **Commit:** 9391367

**5. [Rule 3 - Blocking] Release schedule is an XLSX, not an HTML page**
- **Found during:** Task 3 (the first link-following run saved the XLSX under an `.html` name and followed a fragment link as a second page)
- **Fix:** anchors are resolved without fragments, the extension follows the URL suffix, and the workbook is read with stdlib `zipfile` and `ElementTree`. The two mis-recorded `call` records and their fixtures (never committed) were deleted from the evidence file and the tree before the corrected run; the evidence diff of the commit holds additions only.
- **Commit:** 76b3e5c

**6. Plan detail adjusted: getDataLayer window.** The plan names no dates for the layer call; `startDate=202609&endDate=202610` was added to keep the answer small (D-13). Also, the plan lists `research/phase0/scrub_allowlist.d/boj.txt`; the scrub check produced no hit in a BOJ body, so no allowlist file was created.

**Total deviations:** 5 auto-fixed (2 Rule 1, 1 Rule 2, 2 Rule 3), 1 plan detail adjusted. **Impact:** none on the facts; items 3 and 5 are findings the G1 summary should carry.

### Load on the BOJ host

About 26 requests reached the BOJ hosts (21 recorded calls plus 5 parity repeats), above the plan's "about 20". The excess is re-recording during the first tracer iterations (the metadata call three times) and the corrected calendar run (two schedule pages). One extra unrecorded `curl` of the MD02 metadata went to scratch space only, to read the series names before writing the selection rule. The recorder's 2 s pause held for every call; nothing was refused or throttled.

## Known Stubs

None. No placeholder values flow anywhere; every fact quotes or recomputes from a fixture.

## Threat Flags

None. No new endpoints, auth paths or secrets. The manual PDF was processed with `pdftotext` into a fresh scratch directory and read as data (T-1-13); no package was installed (T-1-SC).

## Notes for G1 and later plans

- Evidence files are append-only: `boj.jsonl` still holds superseded records from the iterations above; `load_evidence` and every test read the latest record per key.
- The BS01 default-language (Shift_JIS) fixture is stored as the bytes the BOJ sent; any later connector must always send `lang=en`.
- The 857 KB manual PDF and the 48 KB schedule XLSX are stored as fixtures (publisher documents, internal use, D-14). The API terms PDF is for plan 01-08.
- Series codes and the 2003-04 start are observed facts only; no numeric constant was written into methodology files.

## Self-Check: PASSED

- Files exist: `research/phase0/probe_boj.py`, `research/phase0/tests/test_boj_evidence.py`, `research/phase0/evidence/boj.jsonl`, `tests/fixtures/boj/` (18 bodies).
- Commits exist on this branch: fdd51e3, 9391367, 76b3e5c.
