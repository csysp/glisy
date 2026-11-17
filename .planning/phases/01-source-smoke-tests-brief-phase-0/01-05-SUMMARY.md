---
phase: 01-source-smoke-tests-brief-phase-0
plan: 05
subsystem: research-china-sources
tags: [research, pboc, china, bis, html-parsing, smoke-test, gb18030]

requires:
  - phase: 01-source-smoke-tests-brief-phase-0
    provides: "Recorder, load_evidence, scrub_check.py and the --families scoping from plan 01-01"
provides:
  - "research/phase0/parse_pboc.py: stdlib gb18030 PBOC table parser by row label (fail-closed) and the https www.pbc.gov.cn link guard"
  - "research/phase0/probe_china.py: --part tracer|pboc|bis|akshare|all (plus --steps and --scratch)"
  - "Fixtures tests/fixtures/{pboc,bis,akshare}/ and evidence research/phase0/evidence/{pboc,bis,akshare}.jsonl"
  - "china_machine_source_verdict fact (family pboc) for gate G1"
  - "pboc_vs_bis_total_assets cross-check record (family bis)"
affects: [01-09, 01-10, G1]

actuals:
  tokens: 60000
  tasks: 3
  commits: 3
plan_head_before: ce6a2120324ee7ce8c797766107db2c4658af0ae
plan_head_after: 41ae44caf862598164cb45e47b42991b23c08c9e

tech-stack:
  added: []
  patterns:
    - "PBOC links are chosen by anchor text from the previous fixture; every hop is a pboc_link_* fact whose URL path must occur in the fixture it came from"
    - "Facts quote value_as_published byte-for-byte from the gb18030 fixture, including a unit text the source splits over a line break"
    - "Derived facts (release lag, verdict, BIS cross-check) are recomputed offline from fixtures and earlier evidence"

key-files:
  created:
    - research/phase0/parse_pboc.py
    - research/phase0/probe_china.py
    - research/phase0/tests/test_pboc_parse.py
    - research/phase0/tests/test_china_evidence.py
    - research/phase0/evidence/pboc.jsonl
    - research/phase0/evidence/bis.jsonl
    - research/phase0/evidence/akshare.jsonl
    - research/phase0/scrub_allowlist.d/pboc.txt
    - research/phase0/scrub_allowlist.d/akshare.txt
    - tests/fixtures/pboc/ (32 files, bodies and sidecars)
    - tests/fixtures/bis/ (12 files)
    - tests/fixtures/akshare/ (3 files: PyPI release JSON, its sidecar, the withheld-wheel sidecar)
  modified: []

key-decisions:
  - "The Chinese site is the only usable PBOC path; the English site trails it by a year and is recorded as not usable"
  - "BIS WS_CBTA is a backfill and cross-check for PBOC total assets only; China M2 has no independent machine cross-check tested in this plan"
  - "Nothing was substituted for any China input"

patterns-established:
  - "A sidecar header that the secret scan cannot tell from a key (a PyPI ETag, which is an md5) is dropped by the probe and the sidecar says so in headers_dropped"

requirements-completed: []

coverage:
  - id: D1
    description: "Current 2026 PBOC Balance Sheet of Monetary Authority and Money Supply tables located by following index links, decoded gb18030, parsed by row label; latest period 2026.10 (Total Assets 513769.19, M2 3590550.61, 100 Million Yuan)"
    verification:
      - kind: unit
        ref: "research/phase0/tests/test_pboc_parse.py (29 passed) and test_china_evidence.py link-chain tests"
        status: pass
    human_judgment: false
  - id: D2
    description: "Parser fails closed on a missing header row, unit row, label, short row or missing English M2 neighbour row"
    verification:
      - kind: unit
        ref: "research/phase0/tests/test_pboc_parse.py::test_missing_unit_row_fails_closed and 5 sibling tests"
        status: pass
    human_judgment: false
  - id: D3
    description: "December 2025 base, English-site status and PBOC release dates recorded from fixtures"
    verification:
      - kind: unit
        ref: "research/phase0/tests/test_pboc_parse.py (previous-year, English, release-date and lag tests)"
        status: pass
    human_judgment: false
  - id: D4
    description: "BIS WS_CBTA key structure, China monthly series and four-area latest recorded; PBOC and BIS agree for every common month"
    verification:
      - kind: unit
        ref: "research/phase0/tests/test_china_evidence.py (BIS and cross-check tests; arithmetic recomputed from both fixtures)"
        status: pass
    human_judgment: false
  - id: D5
    description: "akshare upstream read from the published wheel without installing, importing or executing it; no wheel in the repository"
    verification:
      - kind: unit
        ref: "research/phase0/tests/test_china_evidence.py::test_akshare_* and test_no_wheel_or_archive_anywhere_in_the_repository"
        status: pass
    human_judgment: false
  - id: D6
    description: "Plain verdict on whether each China pillar input has a working machine source, for gate G1"
    verification:
      - kind: unit
        ref: "research/phase0/tests/test_china_evidence.py::test_verdict_* (facts and fixture paths agree)"
        status: pass
    human_judgment: true
    rationale: "Whether PBOC-only China M2 (no independent cross-check) is acceptable is the owner's call at G1"

duration: about 50 min
completed: 2026-11-17
status: complete
---

# Phase 1 Plan 05: China sources Summary

**China has a working machine source for both pillar inputs: PBOC Chinese-site tables, parsed by row label, are current to 2026.10 (13 days after month end), with BIS WS_CBTA agreeing on total assets; the English site is a year stale; China M2 has no independent cross-check.**

## Performance

- **Duration:** about 50 min (start time was not captured at spawn)
- **Tasks:** 3 (1 tracer, 2 auto)
- **Files:** 4 code and test files, 3 evidence files, 2 allowlist files, 47 fixture files created
- **Gate results at the end:** scoped pytest `--families=pboc,bis,akshare` 54 passed; scoped scrub check 50 files, 0 hits

## Accomplishments

- **Discovery (D-18).** From `https://www.pbc.gov.cn/diaochatongjisi/116219/index.html` the chain was followed by anchor text through the year list, the 2026 bucket (`2026ntjsj`, a slug) and the 货币统计概览 page to the two `.htm` tables. The 2025 bucket uses a numeric id (`5570903`): recorded as `pboc_bucket_id_scheme`. Every hop is a `pboc_link_*` fact, and a test checks each followed URL path occurs in the fixture it came from and passes `allowed_pbc_url`.
- **Chinese site, latest period 2026.10.** Total Assets `513769.19` and M2 `3590550.61`, both "Unit: 100 Million Yuan" (the Money Supply file writes `Unit:100 Million` and breaks the line before `Yuan`; the fact quotes the bytes as published). 2026.11 and 2026.12 are empty strings, kept as null (not yet published). The Balance Sheet attachment's `Last-Modified` is 2026-11-13 09:25:53 GMT; release lag from month end 2026-10-31 is 13 days for both tables.
- **December base.** The 2025 tables hold 2025.01 to 2025.12: Total Assets 2025.12 = `481591.34`, M2 2025.12 = `3402948.06`. The 2025 Money Supply table carries an M1 methodology note (new M1 definition from January 2025), kept as a footnote row, not a unit row.
- **English site (separate, D-18).** The data index lists year buckets only up to 2025; walking its newest bucket to "Money and Banking Statistics" gives a Balance Sheet whose latest period is 2025.10 (`470626.61`, attachment `Last-Modified` 2026-06-11). The English site is not current: it trails the Chinese site by twelve months. Attachments sit on the same host and `/diaochatongjisi/attachDir/` path.
- **Release dates (D-19).** The list page shows the monthly 金融统计数据报告 published on the 12th to 15th of the following month (2026-11-13 for October, 2026-10-14 for September, 2026-09-14 for August, 2026-08-14 for July, 2026-06-12 for May, and so on). The January 2026 report was listed 2026-02-13 and the February report 2026-03-13, both inside the 12-to-15 range of every other report, so no Chinese New Year shift is visible in the first-page entries. The newest report page prints `2026-11-13 17:00:00` (meta `createDate` 17:04:13). Chinese New Year dates were not read from any source in this plan.
- **BIS WS_CBTA (D-18).** Structure id `CBTA`; key `FREQ.REF_AREA.COMP_METHOD.UNIT_MEASURE.CURRENCY.TRANSFORMATION`; `M.CN.B.XDC.CNY.N` starts 1999-12 (3534.98) and ends **2026-06** (49433.5, `UNIT_MULT` 9, `OBS_STATUS` A). BIS therefore trails PBOC by four months. Wildcard call returned latest per area: CN 2026-06, JP 2026-07, US 2026-07, XM 2026-07. Unknown structure id returns 404 JSON. The `Accept` header for data was not used; `format=csv` was.
- **Cross-check.** Latest common month 2026.06: PBOC 494334.98 (100 million yuan) = 49433.498 CNY billion against BIS 49433.5; difference 0.002 CNY billion, `match` true. All seven common months (2025.12 to 2026.06) differ by under 0.1 CNY billion.
- **akshare (D-18, not installed).** PyPI release 1.20.65 wheel (1,146,639 bytes) was fetched into a scratch directory outside the repo, its SHA-256 equalled the PyPI digest, and it was read with `zipfile` only. Its China M2 functions (`macro_china_money_supply_em`, `macro_china_money_supply_sina`) and central bank balance function (`macro_china_central_bank_balance`) take data from Eastmoney (`data.eastmoney.com`, `datacenter-web.eastmoney.com`) and Sina (`finance.sina.com.cn`, `quotes.sina.cn`), not from PBOC. The two hosts not allowed here were recorded as `not_run: host not allowed` and never fetched.
- **Verdict for G1 (`china_machine_source_verdict`).** PBOC primary works for both inputs. Total Assets has a BIS cross-check and backfill that agreed but trails PBOC. China M2 has no independent machine cross-check tested here (akshare is a scraper of Eastmoney/Sina, two of whose hosts are blocked from this environment). Nothing was substituted.
- **Parity (D-09).** Seven calls have httpx vs httpx2 parity records, all with matching status, body and compared headers: `cn_dcs_index`, `cn_2026_balance_sheet`, `cn_2026_money_supply`, `cn_2025_money_supply`, `en_data_index`, `cn_fsr_list`, `cbta_cn_recent`.

## Task Commits

1. **Task 1 (tracer): discover and parse the 2026 balance sheet by label** - `07732f8`
2. **Task 2: money supply, December base, English site, release dates** - `2b40cda`
3. **Task 3: BIS backfill and cross-check, akshare upstream read, verdict** - `41ae44c`

**Plan metadata:** committed with this SUMMARY (docs).

The tracer feedback gate ran in auto mode: the tracer's `<verify>` was re-run and passed before Task 2 started; no expansion began on a failing tracer.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug in the plan's assumption] No anchor reads "统计数据" on the index page**
- **Found during:** Task 1
- **Issue:** The plan says to follow the link whose text is "统计数据". On the live page that heading is an image; the only anchor to the section is the "更多>>" link beside it, and the year buckets are listed directly on the index.
- **Fix:** `_stats_years_link` derives the section index URL from the year-bucket links on the same page (the parent directory of `2026年统计数据`) and picks the anchor that points at it. Still discovered from the fixture, nothing hard-coded; recorded as `pboc_link_cn_stats_years` with anchor text `更多>>`.
- **Files modified:** `research/phase0/probe_china.py`
- **Commit:** `07732f8`

**2. [Rule 2 - Secret-scan hygiene] A PyPI ETag is a 32-hex md5 and tripped the scan in a sidecar**
- **Found during:** Task 3
- **Issue:** The wheel's sidecar stored the `etag` response header (the file's md5). The scrub check flagged it, and the rules forbid allowlisting a sidecar. The recorder is not to be changed in this plan.
- **Fix:** After the fetch, `probe_china.py` removes the `etag` header from that one sidecar and records `headers_dropped` with the reason in it. The file's identity remains its sha256.
- **Files modified:** `research/phase0/probe_china.py`, `tests/fixtures/akshare/akshare_wheel.meta.json`
- **Commit:** `41ae44c`

### Additions beyond the plan text (no plan content dropped)

- `pboc_release_dates` also lists quarter-end report titles (前三季度, 上半年, 一季度, full-year) with the reference month inferred from the title and `kind: quarter-end`, so every report on the page is covered; the strict "YYYY年M月" entries are `kind: month`.
- Per-family allowlists hold publisher-authored identifiers only: `scrub_allowlist.d/pboc.txt` (162 hex page, portlet, content and list ids in PBOC page markup) and `scrub_allowlist.d/akshare.txt` (2 md5 digests in the PyPI release JSON). No sidecar or evidence hit was allowlisted.
- The BIS cross-check record also carries `all_common_abs_differences_cny_billions` for every common month.
- `pboc_en_latest_period` carries `english_site_current` and `chinese_site_latest_period`, so "is the English site current" is a recorded boolean.
- Unit-row detection requires the row's first cell to start with "Unit" or "单位"; a footnote that merely contains 单位活期存款 is not a unit row (found when the 2025 Money Supply table's M1 note appeared in `unit_rows`).

### Environment notes

- `plan_head_before` is the worktree base asserted at start (`ce6a212...`); the per-plan commit ledger under the git directory was not used. `commits: 3` was measured with `git rev-list --count ce6a212..HEAD` before this SUMMARY commit.
- Re-runs of the probe append evidence records (append-only); `load_evidence` returns the latest per key, so earlier duplicates are harmless.
- The first tracer run stopped at the missing "统计数据" anchor after recording `cn_dcs_index`; that record remains in `pboc.jsonl` as an earlier call.

**Total deviations:** 2 auto-fixed (Rule 1, Rule 2), 5 additions. **Impact:** none on scope; all facts the plan asked for exist.

## Authentication Gates

None. All hosts used (`www.pbc.gov.cn`, `stats.bis.org`, `pypi.org`, `files.pythonhosted.org`) answered without a key. `www.bis.org`, `datacenter-web.eastmoney.com` and `quotes.sina.cn` were not requested.

## Issues Encountered

None blocking. The BIS series ends four months before PBOC, so BIS can audit the PBOC history but not extend it to the present.

## Known Stubs

None. No placeholder values, empty data sources or TODO markers in files created by this plan.

## Threat Flags

None beyond the plan's register (T-1-14 to T-1-16, T-1-SC); each is covered by a test (link guard, withheld and digest-checked wheel read in memory only, fail-closed parser, no archive in the repository).

## Next Phase Readiness

For gate G1: China has a machine source for both inputs; the owner should decide whether PBOC-only China M2 (no independent cross-check) is acceptable, and that historic PBOC tables before 2025 were not fetched here (the index lists year buckets back to 2015; BIS gives total assets back to 1999-12). Plan 01-09 runs the whole-suite and whole-tree scrub gates at the wave join.

## Self-Check: PASSED

- Created files exist: `parse_pboc.py`, `probe_china.py`, `test_pboc_parse.py`, `test_china_evidence.py`, the three evidence files, the two allowlists, and the fixture directories `tests/fixtures/{pboc,bis,akshare}/`.
- Commits `07732f8`, `2b40cda`, `41ae44c` are ancestors of HEAD.
- `uv run --group research pytest research/phase0/tests/test_pboc_parse.py research/phase0/tests/test_china_evidence.py research/phase0/tests/test_fixtures_integrity.py research/phase0/tests/test_parity.py -q --families=pboc,bis,akshare`: 54 passed.
- `uv run --group research python -I research/phase0/scrub_check.py --families=pboc,bis,akshare`: 50 files scanned, 0 hits.
- Acceptance criteria: fixtures non-empty; `pboc_total_assets_latest` 2 records, `pboc_link_` 20 records (12 distinct hops, re-runs append), `pboc_m2_latest` 2, `pboc_release_dates` 2, `pboc_vs_bis_total_assets` 2, `china_machine_source_verdict` 2; withheld-body sidecars 1; `.whl` files in the repository 0.
- Whole-suite and unscoped scrub runs were not made (same-wave isolation).
