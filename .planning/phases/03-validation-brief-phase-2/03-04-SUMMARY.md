---
phase: 03-validation-brief-phase-2
plan: 04
subsystem: research-returns-data
tags: [research, network, returns-data, licences, loader, d-01, d-11, d-14]
status: complete

requires:
  - phase: 03-validation-brief-phase-2
    provides: plan 03-01 scaffold (scrub --returns-families, Phase 3 guards, -text attributes, research/phase2/tests collection)
provides:
  - the six owner-selected French value-weighted market files and Coin Metrics PriceUSD (daily, btc) recorded in tests/fixtures_returns with sidecars and evidence
  - guarded loader research/phase2/returns_loader.py (one-member zip reader, French parser, Bitcoin month-end construction, descriptive helpers, load_targets)
  - budgeted recorder driver research/phase2/pull_returns.py (parts tracer, french, coinmetrics, fred, describe)
  - research/phase2/sources_and_modifications.md (K29 text with the wording actually seen)
  - CBBTCUSD cross-check recorded as statistics only, body withheld
affects: [03-05, 03-06, 03-07, 03-08, 03-09, 03-10, 03-11, 03-12]

actuals:
  tokens: 22800   # chars/4 over the hand-written files (loader, pull script, three test files, sources text, README); fixtures and evidence excluded
  tasks: 3
  commits: 5      # MEASURED git rev-list --count plan_head_before..plan_head_after (code commits); the SUMMARY commit follows and is not counted here
plan_head_before: 32cb4ecf7f1c6feaed34e09443c9a1fd3d57c75a
plan_head_after: 8f8f907f8c91311112c728ff27159e0d0ed63969

tech-stack:
  added: []
  patterns:
    - one budgeted fetch helper (fetch_checked) checks the family host allow-list, the request budget and the redirect rule before every call
    - archives are read in memory, one named CSV member, with name, size, ratio and encryption guards; no extraction anywhere
    - fact extraction functions are pure over the stored fixture text, so a wrong extraction can be re-recorded offline without a new request

key-files:
  created:
    - research/phase2/pull_returns.py
    - research/phase2/returns_loader.py
    - research/phase2/sources_and_modifications.md
    - research/phase2/tests/test_returns_fixtures.py
    - research/phase2/tests/test_returns_loader.py
    - research/phase2/tests/test_loader_boundary.py
    - research/phase2/evidence/french.jsonl
    - research/phase2/evidence/coinmetrics.jsonl
    - research/phase2/evidence/fred.jsonl
    - tests/fixtures_returns/README.md
    - tests/fixtures_returns/french/ (library page, details page, six zips, sidecars)
    - tests/fixtures_returns/coinmetrics/ (definition, daily series, redirect record, sidecars)
    - tests/fixtures_returns/fred/ (two withheld-body sidecars)
  modified: []

key-decisions:
  - "A recorded redirect (empty body plus Location header) is accepted by the integrity test as evidence, and is never followed"
  - "The CBBTCUSD tolerance was NOT loosened after seeing the result; the verdict is recorded as outside tolerance and flagged"
  - "French footer fact quotes the names as they occur in the bytes; the year in the footer is written by a page script, so no contiguous 'Copyright <names>' line exists"

requirements-completed: []

duration: about 35min
completed: 2026-11-19
---

# Phase 3 Plan 04: Returns data and loader Summary

Six French regional market files and Coin Metrics PriceUSD for Bitcoin are recorded through the Phase 0 recorder (18 requests, limit 25) and load through a guarded in-memory loader into seven monthly log-return series, but two findings stop short of a clean pass and need the owner: the Coin Metrics terms page now redirects to another host, and the CBBTCUSD cross-check is outside the pre-registered tolerance by 0.003 in one month.

## STOP findings (plan stop conditions, for the owner; nothing was worked around)

1. **Redirect to another host (Coin Metrics terms page).** `GET https://coinmetrics.io/community-network-data/` answered 301 with `Location: https://www.talos.com/our-solutions/data/community-resources`. `www.talos.com` is not an approved host. The redirect is recorded (`tests/fixtures_returns/coinmetrics/coinmetrics_terms.meta.json`, evidence call record) and was not followed. Consequence: the Coin Metrics credit and licence wording is **unverified** (fact `coinmetrics_credit_not_found`; the sources text says so). The "CC BY-NC" reading in the research came from search summaries only and is NOT confirmed. No further Coin Metrics credit page was tried. Owner decision needed: approve `www.talos.com` (and which page), name a `docs.coinmetrics.io` page to read, or accept the credit as unverified for a private, non-commercial project.
2. **CBBTCUSD cross-check outside tolerance (documented convention).** Over 142 common months (2015-01 to 2026-10) the month-end log returns of PriceUSD (value stamped on the last calendar day) against FRED CBBTCUSD gave: correlation 0.9983 (tolerance at least 0.99, met), median absolute difference 0.0023 (at most 0.01, met), **maximum absolute difference 0.0534 (at most 0.05, NOT met)**. The single month over 0.05 is 2015-01 (the first common month); 14 months exceed 0.02; one month used a fallback to an earlier day in the FRED file. The alternative convention (PriceUSD stamped on the first day of the next month) is clearly worse: correlation 0.9819, maximum 0.1690 (month 2018-02), median 0.0170, 19 months over 0.05. The tolerance was fixed by the plan before the data was seen, so it was not widened; verdict recorded as "outside tolerance" in fact `cbbtcusd_cross_check`. Owner decision needed: accept the documented convention (the definition says the daily value is the price as of 00:00 UTC the following day, i.e. the end of the stamped day, and the data favour it over the alternative), with the one early month noted, or amend the tolerance by a recorded decision before the protocol is hashed. No CBBTCUSD level was written anywhere.

## What was run and what it showed

| Check | Result |
|-------|--------|
| `pull_returns.py --part tracer` (run once) | `french_us: first 1926-07 last 2026-09 count 1203`, `SELF-CHECK OK` twice |
| `--part french` | `french_developed`, `french_europe`, `french_japan`, `french_asia_pacific_ex_japan`, `french_north_america` each `first 1990-07 last 2026-09 count 435`, `SELF-CHECK OK` |
| `--part coinmetrics` | `priceusd_definition: status 200 recorded True`; `priceusd_btc_1d: pages 1 rows 4766 first 2013-11-01 last 2026-11-18`; terms page 301 to another host, printed `STOP: redirect ...; not followed` (exit 2) |
| `--part fred` | cross-check lines above, `STOP: the Coin Metrics month-end convention is outside tolerance against CBBTCUSD` (exit 2); the plan's own verify requires "within tolerance" and so fails as designed |
| `--part describe` | see the block below (exit 0) |
| `pytest research/phase2/tests -q -m "not slow"` | 108 passed |
| plan tests (`test_returns_fixtures`, `test_returns_loader`, `test_loader_boundary`) | all pass (this plan's three files plus Task 1 tracer set: 37 at the tracer commit, 49 after Task 2, then the Task 3 additions) |
| `scrub_check.py --returns-families=french,coinmetrics,fred` | `scrub check: 27 files scanned, 0 hits` |
| `test_guards_phase3.py` and Phase 0 `test_no_returns_data.py` | 34 passed |
| request count | `pull_returns.count_requests()` prints 18 (limit 25): french 8, coinmetrics 3, fred 7 (four fredgraph and three series-page calls; only one of each was planned, the rest are re-runs after a missing `import math`, added diagnostic fields and a tidier citation regex) |
| acceptance greps | `kind: call` count in french.jsonl 2 at the tracer commit; `french_footer` 1; `extractall` 0; `developed_ex_us` in pull_returns.py 0; six zips; `ReferenceRateUSD` in pull_returns.py 0; `cbbtcusd_cross_check` 1; sources heading 1; `stand-in for the S&P 500` 1; `git ls-files tests/fixtures` filtered for coinmetrics, cbbtcusd, _3_factors prints 0 |

Descriptive checks of the returns files only (D-10; nothing reads the index), copied from `--part describe`:

```
french_us: count 1203 first 1926-07 last 2026-09 mean 0.008214 sd 0.052844 min -0.338414 max 0.328656
french_developed: count 435 first 1990-07 last 2026-09 mean 0.006804 sd 0.043736 min -0.216044 max 0.125310
french_europe: count 435 first 1990-07 last 2026-09 mean 0.006129 sd 0.049616 min -0.247692 max 0.153836
french_japan: count 435 first 1990-07 last 2026-09 mean 0.002706 sd 0.053937 min -0.183682 max 0.227773
french_asia_pacific_ex_japan: count 435 first 1990-07 last 2026-09 mean 0.006870 sd 0.057090 min -0.300025 max 0.188552
french_north_america: count 435 first 1990-07 last 2026-09 mean 0.008650 sd 0.043945 min -0.202483 max 0.125134
btc_coinmetrics: count 155 first 2013-12 last 2026-10 mean 0.027331 sd 0.197841 min -0.498645 max 0.509162
rf french_developed vs french_us: overlapping months 435 differing 2 largest abs difference 0.01
rf french_europe vs french_us: overlapping months 435 differing 2 largest abs difference 0.01
rf french_japan vs french_us: overlapping months 435 differing 2 largest abs difference 0.01
rf french_asia_pacific_ex_japan vs french_us: overlapping months 435 differing 2 largest abs difference 0.01
rf french_north_america vs french_us: overlapping months 435 differing 2 largest abs difference 0.01
last common month 2026-09
```

Facts worth knowing (all seen in the recorded bytes):

- The last common month E over the seven series is **2026-09** (French files end 2026-09, Bitcoin's last complete month is 2026-10). Bitcoin returns start 2013-12; the regional French files start 1990-07, the US file 1926-07. All seven series have no gap and start on or before 2013-12.
- The RF column is identical across the US file and the five regional files except two months, 1995-04 (0.44 against 0.45) and 2025-07 (0.34 against 0.35), a rounding-size difference of 0.01 percentage points. The loader takes RF from the same file as Mkt-RF, as planned, so this does not bite.
- The French zips each hold one CSV member (US: `F-F_Research_Data_Factors.csv`, 52,533 bytes), well inside the loader's guards. No sentinel value and no gap occurs in any of the six monthly sections.
- The Coin Metrics catalogue defines PriceUSD as "The fixed closing price of the asset as of 00:00 UTC the following day (i.e., midnight UTC of the current day) denominated in USD." (fact `priceusd_definition`, quoted verbatim). So the value stamped on a calendar day is the price at the end of that day; the "last calendar day" construction of D-14 is consistent with that definition. One page of 4,766 rows came back with `page_size=10000`.

## Accomplishments

- Tracer: library page and US file recorded and parsed end to end by the guarded loader (US 1926-07 to 2026-09, 1,203 months).
- All six French monthly files and Coin Metrics PriceUSD recorded with sidecars, evidence facts and a README; links discovered from the page anchors, not constructed; Developed ex US never fetched.
- Loader with hostile-archive guards (multiple members, path separators, `..`, absolute names, encrypted, size, ratio), strict number pattern, sentinel and gap refusal, no extraction, and an AST boundary test that blocks index and statistics imports.
- Sources and modifications text carrying the wording actually seen, with the unverified items said plainly.

## Task Commits

1. **Task 1 (tracer): French page and US zip, guarded loader** - `a356fe5` (feat)
2. **Task 2 RED: failing tests for Bitcoin construction and helpers** - `1e80714` (test; 12 failed with AttributeError for the missing functions)
3. **Task 2 GREEN: five French regions, Coin Metrics, construction and descriptive helpers** - `cdf4e56` (feat)
4. **Task 3 RED: failing tests for the FRED helper, withheld sidecar, cross-check fact and sources text** - `f7d825e` (test; 3 failed: two missing-function errors and the missing sources file)
5. **Task 3 GREEN: CBBTCUSD cross-check and Sources text** - `8f8f907` (feat)

**Plan metadata:** the docs commit with this SUMMARY follows.

Tracer gate (auto mode): the tracer command was run once end to end and printed `SELF-CHECK OK`; its pytest and scrub checks were re-run green at the commit. It was not re-fetched, to stay within the request budget and the publishers' politeness; logged as "tracer verified end-to-end, expanding".

## TDD Gate Compliance

Tasks 2 and 3 followed RED then GREEN as separate commits (`1e80714` then `cdf4e56`; `f7d825e` then `8f8f907`). The RED runs failed on the planned reason (missing function, missing sources file) rather than a syntax or collection fault. Task 1 is a tracer, written together with its tests; the one real-fixture test was red until the pull ran (FileNotFoundError), then green. `gsd_run check tdd-red-evidence` was not run (the plan is `type: execute` and `TDD_MODE` was not passed).

## Decisions Made

- The integrity test accepts a non-200 sidecar only as a plain redirect record (3xx status, empty body, Location header): that is how the Coin Metrics redirect stays on the record without being followed.
- Request counting uses each call's `attempts` (retries are requests), so `count_requests()` can exceed the plain record count, which is what the test bounds.
- Tolerance not loosened (see STOP 2).

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] French footer extraction matched an HTML comment, not the footer**
- **Found during:** Task 1 (reading the evidence after the first tracer run)
- **Issue:** the first extraction returned "Copyright Notice -->" as `french_footer`. The real footer is `Copyright`, then a script-written year (`document.write(year + " ")`), then `Eugene F. Fama and Kenneth R. French`, so no contiguous line "Copyright Eugene F. Fama and Kenneth R. French" exists in the bytes, contrary to the plan's expectation.
- **Fix:** extraction rewritten; `value_as_published` is the names exactly as in the bytes, `rendered_without_script` is "Copyright Eugene F. Fama and Kenneth R. French", `year_written_by_script` is true. The four fact lines of the first run were removed from french.jsonl (call records untouched) and re-recorded offline from the stored fixture with the corrected function; no extra request. A scratch script (not committed) did the one-off removal and re-record.
- **Files modified:** research/phase2/pull_returns.py, research/phase2/evidence/french.jsonl
- **Committed in:** `a356fe5`

**2. [Rule 2 - Missing critical] Rights wording in the page source, and the MSCI sentence's real scope**
- **Found during:** Task 1 (reading the library page)
- **Issue:** (a) an HTML comment in the page head says "All images and code are property of Ken French. Use in part or whole is illegal -- except by permission of Ken French or Dimensional Fund Advisors". It is not a terms-of-use statement and is about the site's images and code, but it is rights wording the owner should see (K29). (b) The orchestrator's note that the page gives MSCI and Bloomberg as the source of the developed-market returns is not what the page says: the sentence "The raw data are from Morgan Stanley Capital International for 1975 to 2006 and from Bloomberg for 2007 to present" ends the paragraph on International Indices (country value and growth portfolios), not the Developed Markets section; the word MSCI itself does not occur.
- **Fix:** recorded as facts `french_source_comment` and `french_library_msci_note` with the exact scope; `french_terms` now searches visible text and page source separately; the sources text quotes the comment and does not claim an MSCI or Bloomberg source for the regional files.
- **Committed in:** `a356fe5`

**3. [Rule 2 - Missing critical] One extra request: the Developed Markets details page**
- **Found during:** Task 2
- **Issue:** the plan asked for "the page's statement on developed-market source data, if recorded", which the library page does not hold.
- **Fix:** fetched `Data_Library/f-f_3developed.html` (link discovered from the library page, same host, within budget) as `french_developed_details`. It names no data vendor; it states monthly coverage July 1990 to September 2026, US dollars, dividends and capital gains included, not continuously compounded, market factor minus the US one-month T-bill rate (facts `french_developed_source_not_found`, `french_developed_construction`, `french_developed_terms`). Its metadata includes a publisher staff e-mail address as part of the page's document properties; it is publisher data kept as recorded.
- **Committed in:** `cdf4e56`

**4. [Rule 1 - Bug] Evidence and call counting side effects of re-runs**
- The `--part fred` run crashed once after its fredgraph call (missing `import math`), and was re-run twice more (diagnostic fields; tidier citation text). The fact lines of earlier runs were removed from fred.jsonl before each re-run so that exactly one `cbbtcusd_cross_check` fact remains; every call record was kept, so the request count is honest (18). Diagnostic fields `max_abs_diff_month`, `n_months_diff_over_0_02`, `n_months_diff_over_0_05` were added to the cross-check fact (and to the test's allowed keys) so the owner can judge the STOP.
- **Committed in:** `8f8f907`

**5. [Plan stop conditions hit] See STOP findings above.** The coinmetrics part ended at the terms-page redirect (the plan's fallback `coinmetrics_credit_not_found` was recorded instead of credit wording) and the fred part ended on the tolerance verdict. I did finish the work that does not depend on either answer (describe part, sources text, tests) because it makes no decision for the owner.

---

**Total deviations:** 4 auto-fixed (2 bugs, 2 missing-critical) plus 2 stop conditions reported
**Impact on plan:** no scope creep; the plan's expected footer wording and MSCI statement were not what the page holds, and the evidence now says what the bytes say.

## Authentication gates

None. No API key exists or was used; no secret is stored anywhere.

## Known Stubs

None.

## Threat Flags

None new. The redirect from coinmetrics.io to www.talos.com is a finding about an existing boundary (T-3-15: cross-host Location stops the part, which it did), not new surface.

## Issues Encountered

- First tracer run recorded wrong footer facts (fixed offline, see Deviation 1).
- First `--part fred` run crashed on a missing import after one real request; no data was lost (the body is withheld by design), and the part was re-run.

## Things for the orchestrator and owner

- **Owner:** STOP 1 (Coin Metrics credit and licence wording unverified; talos.com host) and STOP 2 (CBBTCUSD max difference 0.0534 against 0.05, one month, 2015-01). Also K29: the French licence stays unverified; the only rights wording seen is the footer and a page-source comment about images and code. No open item (K24, K27, K30, K33, K35, extra targets or predictors) was decided.
- **Orchestrator, STATE.md and ROADMAP.md were not touched** (wave rule). `docs/DECISIONS.md` was not touched; if the owner decides on the tolerance or the Coin Metrics host, that decision needs a row (K71 or later, plan 03-02 owns the numbering).
- **Plan 03-06 (freeze):** `research/phase2/inputs/returns_freeze.json` is not created here. The data to freeze: seven fixtures with sidecar SHA-256 (download times 2026-11-19 01:28 to 01:33 UTC), last common month 2026-09, Bitcoin level series 4,766 rows to 2026-11-18. The Bitcoin file is a live series (a re-pull changes the last rows), so a re-download is a new freeze.
- **Unverified, not assumed:** Coin Metrics credit and licence (CC BY-NC 4.0 came from search summaries); French licence; the developed-region source data vendor (the page names none); behaviour of the redirect target.
- `tests/fixtures_returns/coinmetrics/coinmetrics_terms.html` is a 0-byte file by design (the recorder writes the body of the 301 response); the sidecar is the evidence.

## Self-Check: PASSED

All created files exist (loader, pull script, sources text, three test files, README, three evidence files, fixtures); commits `a356fe5`, `1e80714`, `cdf4e56`, `f7d825e`, `8f8f907` are in the branch history. No change under methodology, research/phase1, tests/golden, tests/oracle, docs, STATE.md, ROADMAP.md or src (checked with `git diff --stat` against the base). Nothing pushed.
