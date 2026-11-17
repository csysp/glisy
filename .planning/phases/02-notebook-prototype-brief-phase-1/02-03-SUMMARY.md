---
phase: 02-notebook-prototype-brief-phase-1
plan: 03
subsystem: research-history-pull-china
tags: [research, history-pull, census, pboc, bis, china]
status: complete

requires:
  - phase: 02-notebook-prototype-brief-phase-1
    provides: plan 02-01 scaffold (history fixture root, pull_history.make_recorder and count_calls, scrub roots, --history-families)
provides:
  - PBOC year-by-year table discovery and parsing (BOM, no-BOM UTF-8 and gb18030 pages, two header forms, two M2 label forms)
  - 109 pboc and 1 bis recorded calls (fixtures under tests/fixtures_history/{pboc,bis})
  - inputs cn_m2 (2003-01 to 2026-10, 286 months), cn_pboc_assets (2002-12 to 2026-10, 287 months, PBOC table else BIS x10), cn_pboc_assets_bis (D-10 variant)
  - research/phase1/inputs/census_pboc.json with coverage, PBOC-BIS comparison, continuity, definition checks and stop_rule (not triggered)
affects: [02-05, 02-14]

actuals:
  tokens: 26700   # chars/4 over the five code and test files written (106895 chars); excludes fixtures, evidence and inputs
  tasks: 3
  commits: 5
plan_head_before: db5802bc21e6ee07603f8d3488d7dc23c137a867
plan_head_after: ab1bc1a4f0eadda2e4b42d879a04329fa1cbd255

tech-stack:
  added: []
  patterns:
    - disk-first fetching: a page with a sidecar is read from disk, so a re-run never spends a request twice
    - several attempts at one URL are kept under separate fixture names (recheck, recheck2, retry); the builder takes the first live attempt
    - evidence is append-only and the latest record per (family, kind, name) wins

key-files:
  created:
    - research/phase1/pboc_history.py
    - research/phase1/pull_pboc.py
    - research/phase1/census_pboc.py
    - research/phase1/tests/test_pboc_history.py
    - research/phase1/tests/test_census_pboc.py
    - research/phase1/evidence/pboc.jsonl
    - research/phase1/evidence/bis.jsonl
    - research/phase1/scrub_allowlist.d/pboc.txt
    - research/phase1/inputs/cn_m2.csv
    - research/phase1/inputs/cn_pboc_assets.csv
    - research/phase1/inputs/cn_pboc_assets_bis.csv
    - research/phase1/inputs/cn_m2.provenance.json
    - research/phase1/inputs/cn_pboc_assets.provenance.json
    - research/phase1/inputs/cn_pboc_assets_bis.provenance.json
    - research/phase1/inputs/census_pboc.json
    - tests/fixtures_history/pboc/ (109 fixtures with sidecars)
    - tests/fixtures_history/bis/cbta_cn_full.csv
  modified: []

key-decisions:
  - "The old PBOC path /eportal/fileDir/defaultCurSite/resource/cms/ answers intermittently, so a 404 there is not proof the page is gone; every still-missing M2 table was fetched again once"
  - "cn_pboc_assets uses BIS x10 for 133 months (2002-12 to 2014-12) because the PBOC Balance Sheet pages for 2003-2007 and 2009-2014 answered 404 once and the request share was used up before they could be tried again"

requirements-completed: []

duration: about 40 min of wall clock, of which about 6 min of polite requests
completed: 2026-11-17
---

# Phase 2 Plan 03: PBOC and BIS history, China inputs and census Summary

The 2003-2026 China inputs are in place and the D-07 stop rule is not triggered: China M2 is complete from 2003-01 to 2026-10 from PBOC tables, and China total assets run 2002-12 to 2026-10 as PBOC table (154 months) else BIS x10 (133 months, 2002-12 to 2014-12). The main finding is that the old PBOC path answers HTTP 404 intermittently, which the research had read as "dead pages".

## What was built

**Task 1 (tracer), commit 03c5f7d.** `pboc_history.py` (decoder, header and label forms, https rewrite, history URL allowlist, two listing formats, missing-page rule) and `pull_pboc.py --part tracer`. The 2008 year was located from the recorded year list (`cn_stats_years`, byte-identical to the Phase 1 fixture, sha256 6314e362...) to the 2008 year page, the money-and-banking listing and both tables; BIS WS_CBTA China was recorded once. 2008 Total Assets agree with BIS x10 exactly on all twelve months (maximum relative difference 0 in decimal arithmetic). First and last 2008 values of Total Assets and M2 are facts quoting the fixture bytes (for example Total Assets 2008.01 as published: 174462.87, checked by the fixture-integrity test). `parse_pboc.py` is untouched (`git diff --stat` empty).

**Task 2 (TDD), commits 12a44d4 (RED), b5779c1 (GREEN) and 7d1ed12 (fix, below).** `pull_pboc.py --part years` takes every year 2002 to 2026 from the year list, records the year page, the listing where the year page has no tables, and each table link. 2025 and 2026 were re-recorded, not reused. Inputs are rebuilt offline from the fixtures by `build_series()`; the tests recompute both chains and compare them with the files exactly.

**Task 3 (TDD), commit ab1bc1a.** `census_pboc.py` writes `census_pboc.json`; `test_census_pboc.py` recomputes it (the saved file equals a fresh build except `generated_utc`).

## Results (from the files; all current vintage)

- **Requests:** 109 `call` records in `pboc.jsonl` plus 1 in `bis.jsonl` = 110 of the plan's share of 110 (planned about 95). Of the 110: 1 year list, 25 year pages, 19 listings, 24 Balance Sheet tables, 25 Money Supply or survey tables (the 2002 survey, the 2003 survey and Money Supply 2004 to 2026), 1 BIS, plus 5 recheck fetches and 10 retry fetches described below (95 + 15 = 110). The phase total visible in this worktree is 111 (1 from 02-01); other plans' counts are not visible here. No proxy denial, no 403, TLS verification stayed on.
- **cn_m2:** 2003-01 to 2026-10, 286 months, no gap. 2003 comes from the monetary survey row (`survey_2003`, the single bilingual label form); 2004 to 2007 and 2009 to 2014 from the Money Supply tables fetched on the second try; 2008 and 2015 to 2026 as first fetched. Single source (D-08).
- **cn_pboc_assets:** 2002-12 to 2026-10, 287 months: 154 `pboc_table` (2008-01 to 2008-12 and 2015-01 to 2026-10) and 133 `bis` (2002-12 to 2014-12), recorded per month in provenance `source_chain` and as `bis_backfill` flags. **cn_pboc_assets_bis** (variant): BIS x10 for 283 months (to 2026-06), PBOC table for 2026-07 to 2026-10.
- **PBOC vs BIS:** 150 common months (2008-01 to 2008-12 and 2015-01 to 2026-06). Maximum absolute difference 0.44 (100 million yuan), maximum relative difference 1.235e-6. Six months exceed 1e-6 relative (2018-03, 2018-05, 2018-06, 2019-02, 2019-03, 2019-04); in those months BIS x10 is a whole number where the PBOC table has two decimals, so the difference is BIS rounding. **Agreement is shown only for 2008 and 2015 onward. The 133 BIS months (2002-12 to 2014-12, except 2008) were not compared with PBOC tables because those pages were not in hand.**
- **Same-publisher check:** the recorded PBOC monthly report (title month 2026-10) says M2 balance 359.06 trillion yuan; the latest cn_m2 value 3590550.61 (100 million yuan) is 359.055061 trillion, which rounds to 359.06: agrees.
- **Dec 2003 to Jan 2004 across the 2003 survey definition:** ln change 0.026446, robust z 2.48 against 12 neighbouring changes: not an outlier by the |z| > 3 rule.
- **Continuity (Dec to Jan, listed, not adjusted):** cn_m2, 23 boundaries, one outlier (2007-12 to 2008-01, ln 0.035182, z 3.92, both from PBOC tables of different years). cn_pboc_assets, 24 boundaries, six outliers: 2005-12 to 2006-01 (z 4.03), 2010-12 to 2011-01 (z 23.58), 2011-12 to 2012-01 (z 4.97), 2013-12 to 2014-01 (z 7.26) are all inside the BIS months, so they are not seams between PBOC files; 2015-12 to 2016-01 (z 5.17) and 2024-12 to 2025-01 (z 3.22) are between PBOC tables of different years. January log changes are positive in most years in both series; I did not investigate the cause (a seasonal pattern is a reading, not tested here).
- **Definition notes found in the recorded tables (quoted in the census):** 2011-10 housing-fund deposits (2 M2 tables), 2018-01 money-market-fund method (5), 2017 net basis (10), August 2021 SDR allocation (6), December 2022 e-CNY (7 tables). Reported jumps, no adjustment: M2 2011-10 ln 0.036686 (z 2.55), 2018-01 ln 0.017930 (z 2.43); total assets 2017-01 ln 0.013168 (z 0.73), 2021-08 ln -0.002669 (z -0.81), 2022-12 ln 0.037291 (z 1.49).
- **Plausibility band (Phase 0 catalog, provisional):** 170 cn_m2 months (2003-01 to 2017-02) fall below its minimum and 83 cn_pboc_assets months (2002-12 to 2009-10) fall below theirs; none above the maximum or over the step limit. The catalog says the band was built from two bounded windows and must be refined with full history; the census records the same rule applied to the full history (cn_m2 min 94222.18, step 0.138371; cn_pboc_assets min 25553.79, step 0.196809) as a proposal for G2, not adopted.
- **stop_rule.triggered: false.**

## Deviations from Plan

**1. [Rule 1 - Bug] The old PBOC path answers HTTP 404 intermittently; the first pull recorded 23 transient 404s as "dead".** In the `years` pull every table under `/eportal/fileDir/defaultCurSite/resource/cms/2015/07/` except 2008 answered 404 (2002 survey, 2003 survey and Balance Sheet, 2004 to 2007 and 2009 to 2014 both tables). The research had seen 200 for some of these the same day, so I re-fetched. Observed, all from sidecar `date` headers and evidence: `ms_2008` answered 200 at 20:42 UTC (tracer), 404 at the first recheck, and 200 at recheck round 2; `ms_2005` answered 404, 404, then 200. A retry of ten M2 tables (`survey_2003`, `ms_2004`, `ms_2006`, `ms_2007`, `ms_2009` to `ms_2014`) gave 200 for all ten. 11 tables in total flipped from 404 to 200. The cause (a flapping back end, a time-limited outage, or rate limiting) is not known; the same URL was requested again without any change (no header, no other path, no other scheme). New parts `recheck` (rounds 1 and 2) and `retry` in `pull_pboc.py`; fixtures `recheck_*`, `recheck2_*`, `retry_*` sit beside the first attempt; `load_year_tables` takes the first live attempt and keeps all attempts in the census. 15 requests (5 recheck, 10 retry) were unplanned; they brought the share to exactly 110. Files: `pull_pboc.py`, `test_pboc_history.py`. Commit 7d1ed12.

**2. [Rule 1 - Bug] Decoder.** The 2017 Balance Sheet is UTF-8 without a BOM (WPS Office export), which the plan's rule (BOM then utf-8-sig, else gb18030) fails on. `decode_any` now also accepts bytes that are strictly valid UTF-8 (pure ASCII lands there too and decodes the same); everything else is gb18030. The declared charset is still not trusted. Tested in `test_pboc_history.py`. Commit b5779c1.

**3. [Rule 1 - Bug] `table_notes`.** The plan said rows whose first cell starts with 注 or contains Note, but the 2021 and later notes (SDR, e-CNY) sit in the numbered rows after the first note row. It now returns every non-empty row from the first note row to the end of the table. The evidence facts for note rows were appended again with the new statement (the latest record per key wins). Commit 7d1ed12.

**4. [Rule 3 - Blocking] Tests changed after the real data arrived.** The RED test "cn_m2 covers every month from 2003-01" could not hold on the first pull. It was replaced by a test that every month absent from the file belongs to a table with no live attempt, and, once the retries made M2 complete, a test that M2 has no gap was added. The test that "a dead link is parsed as zero" runs over all years and attempts. Commits b5779c1 and 7d1ed12.

**5. Task 3 was not RED first.** The tests for the census were written after `census_pboc.py` because the shape of the real data (which tables were live) was not known until the retries; they recompute everything from the inputs, fixtures and evidence and compare with the saved file. No separate `test(02-03)` RED commit exists for Task 3 (commits: 03c5f7d, 12a44d4, b5779c1, 7d1ed12, ab1bc1a).

**6. Plausibility band, notes, and keyword list.** The census keyword for the 2017 net-basis and 2021 SDR notes was first the Chinese terms I assumed; the recorded notes use 净头寸, "net basis" and "SDR", so the topic keywords were corrected after looking at the tables.

## D-07 stop condition

Not triggered. It was triggered by the first pull (132 months of cn_m2 missing, 2003-01 to 2007-12 and 2009-01 to 2014-12) and cleared only by the retries described in deviation 1.

## Open points for the orchestrator or the owner

- **Balance Sheet pages for 2003 to 2007 and 2009 to 2014 (11 tables, plus the 2002 survey) are still recorded as 404 and were not fetched again** because the share of 110 was used up. They very probably exist on the PBOC site (the same path served other 2003 to 2014 tables on a second try). Fetching them (about 11 requests, name them `retry_bs_<yyyy>`) would turn up to 133 BIS months in `cn_pboc_assets` into PBOC-table months; the chain rule in D-25 says PBOC where the site has the month. The cost is within the phase cap of 300 but above this plan's share of 110, so it needs the orchestrator's permission. Until then D-25 is applied literally to what was recorded. The effect on values should be small where BIS and the tables were compared (relative difference at most 1.3e-6 on 150 months), but that comparison does not cover the 133 months.
- **Disclosure at G2 (for plan 02-14):** the D-25 chain as built; the intermittency of the old PBOC path as a source-reliability finding for the service design; the M2 single-source status; the six months where BIS rounds.
- **Plausibility bands** in the Phase 0 catalog are too narrow for the full history (see Results); how to refine them is for the methodology, not decided here.
- **Credit lines and licence:** PBOC states no licence or terms for statistics (K35); the copyright tags in provenance say so and cite K28 and K29 as the owner's readings. BIS: non-commercial use permitted per its terms page. The sources text of plan 02-01 already names both.
- **320 allowlist entries** in `research/phase1/scrub_allowlist.d/pboc.txt` (SHA-256 and reason each): all are 32-character page identifiers in PBOC index, year and listing page markup (`pageId=`, `id="`, `value="`, `data-id='`), none in a table body (checked by context). `bis.txt` is not needed.
- `phase_total` in the census counts only the evidence files present in this worktree (fred 1 plus 110); the orchestrator should add the counts of plans 02-02 and 02-04 against the cap of 300.

## Known Stubs

None.

## Threat Flags

None beyond the plan's register. The new request surface (www.pbc.gov.cn under `/eportal/fileDir/defaultCurSite/resource/cms/`) is covered by T-2-09: each URL was checked by `to_https` and `allowed_history_url` before fetching, and the tests reject http, other hosts, userinfo, ports, `..` and other path prefixes.

## Verification (run in this worktree)

- `uv run --group research pytest research/phase1/tests/test_pboc_history.py research/phase1/tests/test_census_pboc.py research/phase1/tests/test_history_fixtures.py -q --history-families=pboc,bis`: 76 passed.
- `uv run --group research python -I research/phase0/scrub_check.py --history-families=pboc,bis`: 222 files scanned, 0 hits.
- `uv run --group research python -I research/phase1/pull_pboc.py --part tracer` and `--part years` re-run from disk: SELF-CHECK OK, no new request (109 pboc calls).
- `uv run --group research python -I research/phase1/census_pboc.py`: stop_rule.triggered = False.
- `git diff --stat HEAD -- research/phase0/parse_pboc.py`: empty.
- `uv run --group research pytest research/phase1/tests/test_guards_phase1.py`: 21 passed (guards over my files).
- Not run, by instruction: the whole suite and the unscoped whole-tree scrub check (the orchestrator runs them after merging the wave).

## Self-Check: PASSED

All created files exist; commits 03c5f7d, 12a44d4, b5779c1, 7d1ed12 and ab1bc1a are ancestors of HEAD.
