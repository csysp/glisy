---
phase: 01-source-smoke-tests-brief-phase-0
plan: 07
subsystem: research-catalog
tags: [research, series-catalog, units, time-basis, release-lags, plausibility-bands, cross-checks]

requires:
  - phase: 01-source-smoke-tests-brief-phase-0
    provides: "recorder.load_evidence and the evidence and fixtures recorded by plans 01-02 to 01-06"
provides:
  - "research/phase0/series_catalog.json: draft catalog of the twelve inputs, routes as first-class objects, provisional bands, schedules, observed lags, nine cross-checks"
  - "research/phase0/digest_evidence.py: read-only compact printer of the latest evidence records, scoped by --family and --kind"
  - "research/phase0/tests/test_catalog.py: 11 offline tests that re-read the fixtures"
affects: [01-09, 01-10, G1 owner decisions, brief phase 1 methodology file, phase 4 connectors]

actuals:
  tokens: 20600   # chars/4 over the three committed files (82,576 bytes); fixtures and evidence not counted
  tasks: 3
  commits: 3
plan_head_before: 5d99c85a8966efee0cd52797008d9262287a89f6
plan_head_after: 67d5a0bd30b3ed43de37fd6e044dd9ffc7cbe254

tech-stack:
  added: []
  patterns:
    - "Hand-off values are asserted to occur in the fixture they cite, both when the catalog is built and again in the test, so a recalled or mistyped number cannot enter"
    - "A fallback is a route object with its own verified flag and a fixture or a not-run reason, keyed under the stable input id (assumption-delta: promote)"

key-files:
  created:
    - research/phase0/digest_evidence.py
    - research/phase0/series_catalog.json
    - research/phase0/tests/test_catalog.py
  modified: []

key-decisions:
  - "Routes are first-class objects under the stable input id, so a later source switch (for example away from FRED) is a data change"
  - "The near-zero band branch is applied to ON RRP only; the 1% trigger also fires mechanically for WDTGAL and is not applied there"
  - "Time basis is recorded as unknown where no source states it (us_m2, cn_pboc_assets, cn_m2) rather than assumed"

requirements-completed: []

coverage:
  - id: D1
    description: "Draft catalog of exactly twelve inputs with unit, scale, time basis, first and latest observation, release schedule, observed lag, provisional band, routes and vintage note, taken from recorded evidence"
    verification:
      - kind: unit
        ref: "research/phase0/tests/test_catalog.py::test_exactly_twelve_ids, test_entry_schema, test_routes_first_class, test_verified_routes_have_fixture, test_values_in_fixture"
        status: pass
    human_judgment: true
    rationale: "Whether each provisional band, time-basis reading and fallback choice is right for the methodology file is an owner decision at G1"
  - id: D2
    description: "Provisional plausibility bands derived by the stated rule from the recorded windows; each first and latest value inside its band"
    verification:
      - kind: unit
        ref: "research/phase0/tests/test_catalog.py::test_band_contains_observations"
        status: pass
    human_judgment: true
    rationale: "Bands come from short recorded windows; brief phase 1 refines them with full history"
  - id: D3
    description: "Nine cross-checks between primary and fallback values with their arithmetic, recomputed from the fixtures"
    verification:
      - kind: unit
        ref: "research/phase0/tests/test_catalog.py::test_cross_checks"
        status: pass
    human_judgment: false
  - id: D4
    description: "Dollar pillar named only as the synthetic dollar index; constant and six weights recorded from the ICE document fixture"
    verification:
      - kind: unit
        ref: "research/phase0/tests/test_catalog.py::test_catalog_naming, test_synthetic_dollar_index_entry"
        status: pass
    human_judgment: true
    rationale: "The constant was read visually from a rendered PDF page (pdftotext does not extract it); the owner confirms it at G1"

duration: about 60 min (start time not captured at spawn; first command about 14:05Z, last commit 15:03Z)
completed: 2026-11-17
status: complete
---

# Phase 1 Plan 07: Draft Series Catalog Summary

**A twelve-entry draft series catalog built only from recorded fixtures: every first, latest and cross-check value is found in the fixture it cites, routes are first-class objects with their own verified flags, and nine primary-versus-fallback cross-checks are recomputed by test (eight match within tolerance, one is informative only).**

## Performance

- **Duration:** about 60 min; start time was not captured at spawn
- **Completed:** 2026-11-17
- **Tasks:** 3 (1 tracer, 2 auto)
- **Files:** 3 created, 0 modified
- **Network calls:** none. Everything was read from recorded fixtures and evidence.
- **Tests:** `uv run --group research pytest research/phase0/tests/test_catalog.py -q` gives 11 passed. The whole suite, the whole-tree naming test and the unscoped scrub check were not run (same-wave isolation: they wait for the 01-09 wave join).

## Accomplishments

- **Evidence digest.** `digest_evidence.py` prints one capped line per latest evidence record (`family kind name | key=value; ...`), opens only the families named with `--family`, and never writes. The acceptance call for `--family fred --kind route` printed 3 lines.
- **Twelve inputs.** `us_fed_total_assets`, `us_tga`, `us_on_rrp`, `ea_eurosystem_assets`, `jp_boj_assets`, `cn_pboc_assets`, `us_m2`, `ea_m2`, `jp_m2`, `cn_m2`, `fx_rates` (seven members) and `synthetic_dollar_index`. The top-level `twelve_input_reading` says how the report's eleven table rows are read as twelve inputs (D-15).
- **Units and scale as published.** US Fed assets and TGA are millions of US dollars; ON RRP billions; Eurosystem assets and euro area M2 EUR millions (UNIT_MULT 6); BOJ and Japan M2 100 million yen; PBOC 100 million yuan; US M2 billions of dollars.
- **Observed release lags (days after the period end or observation date).** Fed assets 1 and TGA 1 (H.4.1 released Thursday 2026-11-12 for Wednesday 2026-11-11); ON RRP 0; Eurosystem 4 (Tuesday 2026-11-10 by the ECB page rule, which FRED's `last_updated` agrees with); BOJ assets 5; PBOC 13 for both inputs; US M2 27; euro area M2 27 (VALID_FROM 2026-10-27 of the 2026-09 observation); Japan M2 11; FX 3 (Friday 2026-11-13 to H.10 release Monday 2026-11-16).
- **Time basis.** `wednesday_level` for WALCL and WDTGAL (FRED page: "Weekly, As of Wednesday"), `weekly_friday_position` for the Eurosystem (the ECB page says the statement relates to the preceding Friday), `month_end_stock` for euro area M2 (TITLE_COMPL says end of the period), `monthly_average` for Japan M2 (series name "Average Amounts Outstanding"), `daily` for ON RRP and FX, `formula` for the dollar pillar, and `unknown` for US M2, PBOC total assets and China M2 because no recorded page states it.
- **Fallback routes.** Seven of twelve inputs have a verified fixture-backed fallback (Fed H.4.1, Treasury, NY Fed, FRED mirrors for Eurosystem and BOJ, BIS, H.6, DBnomics, ECB EXR). Japan M2 and China M2 have only unverified candidates; the akshare upstream hosts are recorded as `not_run` ("not run: host not allowed").
- **Cross-checks (recomputed by test).** ECB vs `ECBASSETSW` (5913173 both, diff 0), BOJ vs `JPNASSETS` (6261882 both), Treasury opening balance 2026-11-12 vs `WDTGAL` 2026-11-11 (912134 both; Veterans Day has no Treasury record), NY Fed 182000000 / 1e9 vs `RRPONTSYD` 0.182, PBOC / 10 vs BIS (49433.498 vs 49433.5, diff 0.002), DBnomics vs ECB M2 (16505676.056411391 both), H.4.1 vs `WALCL` (6,758,867), H.6 vs `M2NS` (23,339.6), and ECB EXR vs `DEXUSEU` for 2026-11-13 (1.1052 vs 1.1034, diff 0.0018, informative only).
- **Findings worth a G1 line.** US M2 notes carry the May 2020 definition change as printed on the FRED page. Japan M2 has no values before 2003-04 (first 6767067); nothing spliced. WDTGAL shows no unit switch in the recorded vintages while WTREGEN does (ratio 1000), so the TGA pillar input is WDTGAL, not WTREGEN.

## Task Commits

1. **Task 1: Tracer, digest, skeleton with us_fed_total_assets, tests** - `a3b1293` (feat)
2. **Task 2: Remaining eleven entries, FX block, synthetic dollar index** - `4878ce7` (feat)
3. **Task 3: Nine cross-checks** - `67d5a0b` (feat)

**Plan metadata:** committed with this SUMMARY (docs).

Tracer gate: `<verify>` was re-run after Task 1 (7 passed, 2 skipped, 2 deselected) before expanding. No `gate="blocking-human"`.

## Files Created/Modified

- `research/phase0/digest_evidence.py` - the read-only digest CLI
- `research/phase0/series_catalog.json` - the draft catalog (twelve inputs, nine cross-checks)
- `research/phase0/tests/test_catalog.py` - schema, route, fixture-hash, value, band, FX member, dollar-index, naming and cross-check tests

## Decisions Made

- **Routes are objects.** Each input has a `primary` route and a `fallbacks` list of route objects `{source, key_or_url, access_route, fixture, verified, not_run, note}`. `test_routes_first_class` fails if a fallback is only a name.
- **Band windows.** The recorded windows for a FRED series are its v2 first and recent windows plus the ALFRED vintage samples and fredgraph samples recorded for it; for ECB, BOJ and PBOC the first, recent and accession-month windows. Each band's `basis` names how many windows and values it used.
- **ON RRP near-zero branch.** min 0, max 4740 (2 x the report's cited peak 2370 USD billions, which is larger than any recorded value, largest 474.591), `max_abs_dlog_step` null.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 2 - Missing critical] Near-zero band rule applied to ON RRP only**
- **Found during:** Task 2
- **Issue:** The plan's rule fires for "a series whose recorded values include a value below 1% of its largest". It fires mechanically for `WDTGAL` too (first value 6595 against a latest 912134), but the report's peak is quoted in billions and the TGA is in millions, so applying it would produce a meaningless band.
- **Fix:** Standard rule for WDTGAL (min 2210, max 2031264); the branch is limited to ON RRP, as the plan names it. The exception is written into `plausibility_band_rule` and into the `us_tga` notes.
- **Files modified:** `research/phase0/series_catalog.json`
- **Commit:** `4878ce7`

**2. [Rule 2 - Missing critical] The 1000x test for ON RRP uses the peak, not the latest value**
- **Found during:** Task 1 (test design)
- **Issue:** The latest ON RRP value is 0.182 billions; with min 0 and max 4740, a value 1000 times the latest (182) is inside the band, so "a value 1000 times the latest falls outside" cannot hold for this series.
- **Fix:** `test_band_contains_observations` checks 1000 x the report's peak for ON RRP and 1000 x the latest value for every other series, and the limitation is written into the `us_on_rrp` notes. The band cannot catch a millions-for-billions mistake at today's tiny take-up.
- **Commit:** `a3b1293`

**3. [Plan wording] Extra fields and enum values**
- `common_unit` is `ratio` for `fx_rates` and `index` for `synthetic_dollar_index` (the plan lists only USD, EUR, JPY, CNY, which do not describe those two entries); `scale_to_common_unit` is 1 for both.
- Observations for weekly and monthly series carry an extra `period` key (for example `1998-W53`, `202604`) next to `date`.
- Cross-check sides carry an extra numeric `factor` and the record an optional `note`, so the test can recompute `a_scaled` and `b_scaled` instead of trusting them.
- The PBOC vs BIS cross-check tolerance is 0.05; the plan gave none. It is half of one unit of the last decimal BIS prints (49433.5); the recorded differences over the seven common months run from 0.000 to 0.034.
- `fx_rates` has no entry-level band (object with null limits and a basis pointing at `members[].plausibility_band`); its entry-level first and latest observation are `DEXUSEU`, the latest-starting member (common start 1999-01-04).
- Two tests beyond the plan: `test_fx_members` and `test_synthetic_dollar_index_entry`.

**4. [Process] The catalog was assembled by a throwaway script that is not committed**
- A scratch script in the session scratchpad read the evidence and fixtures, asserted each value against its fixture and wrote the JSON. The plan lists three files, so the script is not in the repo. `test_catalog.py` re-verifies the values from the fixtures, so the file is checkable without it. If the owner wants the generator kept, it can be added as a research script.

**Total deviations:** 4 (2 rule-based, 1 wording, 1 process). **Impact:** none on the deliverable's contents; limitation 2 is the only place where a plan statement could not be met as written.

## Authentication Gates

None. The plan makes no network calls.

## Issues Encountered

- The worktree command guard rejected several compound or heredoc shell commands; the work was redone as simple commands and scratch files in the scratchpad.
- No whole-suite run was made, as instructed for this wave; nothing failed outside this plan's files.

## Open Items for the Owner (G1 candidates)

- **Time basis unknown** for `us_m2`, `cn_pboc_assets` and `cn_m2`: no recorded page states average versus end of period. RESEARCH assumptions A2 and A3 are not evidence and were not used.
- **Japan M2 has no cross-check source.** The DBnomics searches returned no Japanese M2 series; the report names none. **China M2 has no independent machine cross-check** (BIS covers total assets only); akshare upstream hosts are not reachable from the container.
- **BOJ assets time basis** (`month_end_stock`) rests on the FRED mirror's "Monthly, End of Period" line for the same value; the BOJ metadata does not state it.
- **First observation for PBOC and China M2** is the earliest period in the stored 2025 table (2025-01), not the series start, which was not established from PBOC fixtures.
- **Dollar-pillar constant** (50.14348112) was read visually from the rendered ICE rulebook page; `pdftotext` does not extract it. The entry is marked verified from the ICE document; the owner confirms it before it enters the methodology file. The report says its constant came from a secondary source.
- **DDP retirement** (preformatted packages March 31, 2027; DDP page July 1, 2027, as printed on the DDP choose page) affects the H.4.1 and H.6 direct fallbacks, since the H.4.1 package exceeded the 5 MB cap and H.6 depends on the DDP zip for a machine-readable table.
- **ECB vintages and enlargement breaks:** ECB serves one version per period (no earlier versions), so ECB vintages start at first fetch; break attributes are empty in the 2015, 2023 and 2026 accession windows.
- **H.10 fixing time** is not stated in the recorded H.10 page (the report and plan say New York noon); the ECB EXR vs DEXUSEU check is therefore informative only.

## Known Stubs

None. No placeholders, empty data sources or TODO markers in the files created by this plan. Null values in the catalog are deliberate and explained (formula entries have no observations or band; `earliest_vintage` is null where the source keeps no vintages).

## Threat Flags

None. The plan is offline and adds no network endpoint, auth path or file access outside reading the repository's fixtures.

## Next Phase Readiness

Plan 01-09 can add `test_catalog.py` to the wave join and run the whole suite, the whole-tree naming test and the scrub check over the catalog. The catalog is ready to feed the G1 summary and brief phase 1's methodology file.

## Self-Check: PASSED

- Created files exist: `research/phase0/digest_evidence.py`, `research/phase0/series_catalog.json`, `research/phase0/tests/test_catalog.py`.
- Commits `a3b1293`, `4878ce7`, `67d5a0b` are ancestors of HEAD (3 commits since `5d99c85`).
- `uv run --group research pytest research/phase0/tests/test_catalog.py -q`: 11 passed.
- Acceptance greps: `"catalog_status": "draft"` 1, `"id": "us_fed_total_assets"` 1, `"members"` 1, `"id": "ecb_ilm_vs_fred_ecbassetsw"` 1, `"informative_only"` 9; inputs 12; cross-checks 9; digest printed 3 route lines; `-k naming` 1 passed; `-k twelve` 1 passed.
- Naming: neither forbidden dollar-index name occurs in the three files after URL substrings are removed.
