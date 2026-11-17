---
phase: 01-source-smoke-tests-brief-phase-0
plan: 09
subsystem: research-write-up
tags: [research, sources, exit-test, write-up, doc-lint]

requires:
  - phase: 01-source-smoke-tests-brief-phase-0
    provides: "fixtures, evidence and tests of plans 01-01 to 01-08; series_catalog.json and digest_evidence.py (01-07); terms and validation evidence (01-08)"
provides:
  - "docs/SOURCES.md: brief phase 0 exit-test document (31 closure rows, 22 series rows, FRED route, terms, calendars, parity, validation targets, not-run list, G1 summary)"
  - "research/phase0/render_call_log.py: generates the call-log tables from the 212 sidecars between markers, with --check"
  - "research/phase0/tests/test_sources_md.py: 8 doc-lint tests (headings, call log vs sidecars, cited fixtures, closure ids, series rows, terms, twelve inputs)"
affects: [01-10, G1 owner decisions, brief phase 1 methodology file]

actuals:
  tokens: 38000   # chars/4 over the three committed files (152,051 bytes, of which the generated call log is about 48,000 bytes)
  tasks: 2
  commits: 2
plan_head_before: 77ccf9cea91eb76d99315b1b1e89652fcc036f20
plan_head_after: be422550e20f0ee23dccf334b48a629a1e50db6b

tech-stack:
  added: []
  patterns:
    - "Call log is generated from the sidecars and linted against them, so the document cannot drift from the fixtures"
    - "Doc-lint: a confirmed or replaced row must cite an existing fixture; a not-run row must name a closing phase or reason"

key-files:
  created:
    - docs/SOURCES.md
    - research/phase0/render_call_log.py
    - research/phase0/tests/test_sources_md.py
  modified: []

key-decisions:
  - "No new decisions. Owner decisions are carried as stated (K14, and 2026-11-17 for the FRED storing and caching clauses); the DECISIONS.md entry is plan 01-10's"

requirements-completed: []

coverage:
  - id: D1
    description: "Every unverified item of the report (U-01 to U-31) and every series-table route (S-01 to S-11, primary and fallback) is confirmed, replaced or not run, with a cited fixture for the first two statuses"
    verification:
      - kind: unit
        ref: "research/phase0/tests/test_sources_md.py::test_closure_ids, test_series_rows, test_cited_fixtures_exist"
        status: pass
    human_judgment: true
    rationale: "Whether each status reading (for example U-12 and U-13 left as not run, S-06 and S-10 primary as replaced) is the right call is for the owner at G1"
  - id: D2
    description: "Call log lists every fixture with URL, HTTP status, UTC fetch time and SHA-256 prefix, and each row matches its sidecar"
    verification:
      - kind: unit
        ref: "research/phase0/tests/test_sources_md.py::test_call_log_matches_sidecars, test_every_sidecar_in_call_log; render_call_log.py --check exits 0"
        status: pass
    human_judgment: false
  - id: D3
    description: "FRED route written up for the container and the deployed service, with vintages for 14 series, the backfill request count and the WTREGEN and WDTGAL unit evidence"
    verification:
      - kind: other
        ref: "docs/SOURCES.md section FRED access route; numbers copied from the evidence records and checked against the fixtures by the plan 01-02 tests"
        status: pass
    human_judgment: true
    rationale: "The choice of route is the owner's at G1; this plan records the evidence"
  - id: D4
    description: "Terms of use for ten publishers with verbatim quotes, both K14 clauses quoted, private-repository assessment per source"
    verification:
      - kind: unit
        ref: "research/phase0/tests/test_sources_md.py::test_terms"
        status: pass
    human_judgment: true
    rationale: "ICE, PBOC, BOJ, ECB and NY Fed readings are flagged for owner decision, not decided here"
  - id: D5
    description: "Naming (D8) and tokens-only scrub of the document"
    verification:
      - kind: unit
        ref: "research/phase0/tests/test_naming.py (docs/SOURCES.md is in its file list); scrub_check.py --tokens-only docs/SOURCES.md: 0 hits"
        status: pass
    human_judgment: false

duration: about 2 h (start time not captured at spawn)
completed: 2026-11-17
status: complete
---

# Phase 1 Plan 09: SOURCES.md exit-test document Summary

**docs/SOURCES.md closes all 31 unverified items and all 22 series-table routes as confirmed, replaced or not run with cited fixtures, carries the FRED route, terms of use, calendars, parity and the G1 summary, and a generated call log of all 212 recorded calls is linted against the sidecars.**

## Performance

- **Tasks:** 2 (1 tracer, 1 auto)
- **Commits:** 2 task commits (`c089f0b`, `be42255`) plus this SUMMARY commit
- **Network calls:** none. Everything was read from fixtures, evidence and plan SUMMARYs. No FRED API call was made.
- **Tests:** whole suite 284 passed (276 from earlier plans plus 8 in `test_sources_md.py`); whole-tree scrub 436 files, 0 hits; `--tokens-only docs/SOURCES.md` 0 hits; `render_call_log.py --check` exit 0.

## Wave join (Task 1, step 0)

Run on the settled tree before any file was written: `pytest research/phase0/tests -q` gave 276 passed, and `scrub_check.py` gave 436 files scanned, 0 hits. Both green, so nothing was reported against another plan.

## Accomplishments

- **Call-log generator.** `render_call_log.py` reads every `*.meta.json`, writes one table per family between `<!-- call-log:begin -->` and `<!-- call-log:end -->`, exits 2 if a marker is missing, and `--check` exits 1 on drift.
- **Doc-lint.** `test_sources_md.py` checks headings and order, every call-log row against its sidecar, one row per sidecar, every cited `tests/fixtures/` path, U-01 to U-31 exactly once with a valid status and a fixture or a closing phase, S-01 to S-11 each with a primary and a fallback row, the ten terms subsections with their quotes and URLs, and the twelve catalog ids. Three mutations were run by hand (a `confirmed` row with no fixture, a changed SHA-256 prefix, a non-existent fixture path); each turned the suite red, and the document was restored.
- **Closure statuses.** Of 31 items: confirmed 16 (U-01, U-02, U-03, U-06 to U-11, U-15, U-17, U-20 to U-24), replaced 2 (U-04, U-05), not run 13 (U-12, U-13, U-14, U-16, U-18, U-19, U-25 to U-31). Of 22 series rows: confirmed 18, replaced 2 (S-06 and S-10 primary), not run 2 (S-09 fallback, S-10 fallback). "Other report statements" replaces three report leads: BIS "quarterly", FRED vintages "through the observations endpoint", and the TGA unit switch on `WDTGAL` (it is on `WTREGEN`).
- **G1 summary.** What worked, what was replaced, the FRED route for container and service, the China verdict (both inputs have a usable PBOC Chinese-site source; China M2 has no independent cross-check; nothing substituted) and twelve numbered owner decisions.

## Task Commits

1. **Task 1: Tracer, call-log generator, skeleton, doc-lint** - `c089f0b` (feat)
2. **Task 2: Complete SOURCES.md and test_terms** - `be42255` (docs)

Tracer gate: the tracer's `<verify>` was re-run after Task 1 (276 passed excluding this plan's tests, scrub 0 hits, 4 doc-lint tests passed, call-log check exit 0) before Task 2 started. No `gate="blocking-human"`.

## Files Created/Modified

- `docs/SOURCES.md` - the exit-test document (the call log is generated)
- `research/phase0/render_call_log.py` - call-log generator
- `research/phase0/tests/test_sources_md.py` - doc-lint

## Decisions Made

None new. The owner decision of 2026-11-17 on the FRED storing and caching clauses is carried into the document as stated and is not decided further. The `docs/DECISIONS.md` entry belongs to plan 01-10.

## Deviations from Plan

### Judgement calls (none changed scope)

**1. Statuses for items the plan left open.** U-12 (holiday shifts including Chinese New Year) and U-13 (enlargement breaks, need for break-adjusted series) are `not run`, each with the partial observations cited and a closing phase: the Chinese New Year dates were not read from any source, and whether break-adjusted series are needed is a measurement. U-24 is `confirmed` for the `mcp` half only, with the `rmcp` half stated as not run (K5), as the plan directs. U-04, U-05, S-06 and S-10 primary are `replaced` because the report's lead (the English PBOC page) is not the usable source; the table and row are as the report says.

**2. Terms section generated from the evidence.** The ten terms subsections were produced by a scratch script that copies the quotes from `terms.jsonl`, so they are verbatim; the script is not committed (the plan lists three files). The wave join, the 25 parity records and the per-series vintage table were also read through scratch scripts.

**3. One extra owner flag.** While reading the quotes I found the FRED legal page's plain-language line "Don't do any data mining, scraping or extraction of FRED data", which the earlier plan's summary table reduced to "only disruptive or excessive scraping barred". It is quoted, flagged in the FRED subsection and listed as G1 item 12. This is a reading of the stored fixture, not a new decision.

**4. Counts.** The document counts parity as the latest record per call name (25 calls, 23 identical, 2 body-hash differences). Plan 01-05's summary says seven PBOC parity calls and the evidence holds six (latest per name); the document uses the evidence count.

**Total deviations:** 4 judgement calls, 0 rule-based fixes, 0 plan-content changes.

## Authentication Gates

None. No network call.

## Issues Encountered

- The worktree command guard rejected heredocs and compound commands for some calls; scratch scripts were written to the scratchpad directory and run by path. One test-file append used a here-document that the guard allowed.
- `uv` prints a harmless `UV_NATIVE_TLS` deprecation warning on every run.

## Open Items for the Owner (all in docs/SOURCES.md, Summary for gate G1)

- httpx or httpx2; Japan M2 start (2003-04); whether "Fed direct" stays a fallback given the DDP retirement dates (2027-03-31, 2027-07-01); PBOC terms not located; ICE formulation claim, automated-tools and compilation clauses (three ICE fixtures in the repository) and confirming the constant 50.14348112 read visually; BOJ credit-and-notify wording; ECB statement of modification; NY Fed redistribution notice; licensing of real-data goldens; whether a pure `gli.core` counts as server code; the unknown time basis of US M2, PBOC total assets and China M2; no fallback for Japan M2 and no cross-check for China M2; the FRED plain-language scraping line.
- Carried from plan 01-07: the dollar-index constant was read from a rendered page; H.10 fixing time not stated.

## Known Stubs

None. The section placeholders written in Task 1 ("Filled in Task 2") were all replaced; `grep -c 'Filled in Task 2'` over the document prints 0.

## Threat Flags

None. The plan adds no endpoint, auth path or file access. T-1-25 (secrets in the document): call log generated from sidecars, tokens-only scrub 0 hits. T-1-26 (overclaiming): the closure and series tests require a cited existing fixture for every confirmed or replaced row.

## Self-Check: PASSED

- Created files exist: `docs/SOURCES.md`, `research/phase0/render_call_log.py`, `research/phase0/tests/test_sources_md.py`.
- Commits `c089f0b` and `be42255` are ancestors of HEAD; `git rev-list --count 77ccf9c..HEAD` before this SUMMARY commit is 2.
- `uv run --group research pytest research/phase0/tests -q`: 284 passed.
- `render_call_log.py --check`: exit 0. `scrub_check.py --tokens-only docs/SOURCES.md`: 0 hits. Whole-tree scrub: 0 hits.
- Acceptance greps: `^| U-nn |` rows 31, `^| S-nn |` rows 22, `^### China machine source` 1, FRED AI clause quote 3, `synthetic dollar index` 4, `^| U-06 |` 1, `^| S-04 |` 2.
