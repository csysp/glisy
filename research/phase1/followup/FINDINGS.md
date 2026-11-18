# Datapoint follow-up before gate G2 (02-FUD): findings

Run on 2026-11-18, after the owner supplied external research on how to close the data gaps (saved as `research/notes/datapoint-routes-research.md`, documentation-derived, not run evidence) and asked for its key-free, host-allowed checks to be run before G2.

This is a findings and options report. **Nothing was decided, applied or recomputed.** The frozen methodology (`methodology/gli-v1.0.toml`, SHA-256 829b5693...), the pre-registered rules, the inputs, the goldens, the results files and `docs/PROTOTYPE.md` are byte-identical to before; `freeze.py --check` still reports 0 differences. Recovered or new data is in new files only. Every number below is in `results.json` in this folder and is re-derived offline from stored fixtures by `research/phase1/tests/test_followup_datapoints.py`. The orchestrator also recomputed the Japan M2 statistics and the PBOC-against-BIS comparison independently from the stored fixtures and got the same numbers.

## In plain language

1. **Japan M2: the old and new series differ by a small, fairly steady step.** The old M2+CDs series sits 0.42 to 0.59 percent above the current M2 over the 60 overlap months (2003-04 to 2008-03). Taking the ratio is steadier than taking the gap, but only slightly. If the three missing months of 2003 were rebuilt from the current definition with a ratio anchored at 2003-04, each would be 0.42 percent lower than the published old-series values the frozen run uses. Which to use is a method choice for the owner.
2. **China total assets: two of the six dead 2009 to 2014 pages came back, and so did 2002.** Eighteen spaced retries all returned 404, but fetching the same addresses again in a later, separate run returned 200 for 2009 and 2010 (404 for 2011, 2012 and 2013; 2014 was not reached). Both agree with BIS x10 to within 2.1e-8 relative. The 2002 Balance Sheet also answered and equals BIS x10 exactly. If adopted these would replace 25 of the 73 BIS months and leave 48 (2011-01 to 2014-12).
3. **ECB equity-index series (FM): the code is explained, the history length is not.** `EI` means "Equity/index". The availability endpoint is not routed on this API (404), so no first or last period could be learned without loading values, and no values were requested.
4. **Fed machine-readable files: one rolling package per release at a stable address.** Not one XML file per release. The package changes on each release, so a conditional request (ETag or Last-Modified) tells a connector whether there is something new.

## Requests

43 of the follow-up's 45 were used (BOJ 1 of 3, ECB 5 of 5, Fed 6 of 6, PBOC 31 of 31); the phase total is 186 of 300. One wire request per counted call, TLS on, at least 2 s per host, no proxy denial, no host outside the four allowed ones. The PBOC mirrors, which are not on the allowed list, were not used. No FRED API and no key.

## Part A: BOJ, old M2+CDs series (`MAMS3ANM2C`, unit 100 million yen)

Fixtures: `tests/fixtures_history/boj2/md02_m2cds_200304_200804.csv` (61 months), `tests/fixtures_history/boj/md02_m2_full.csv` (current series), `tests/fixtures_history/boj/md02_m2cds_2003q1.csv`. Checks passed: the current series equals the Phase 2 input `jp_m2.csv` for 2003-04 to 2008-04; the first three old values equal the Phase 0 fixture.

| Over the 60 months 2003-04 to 2008-03 | Ratio old/new | Gap old minus new |
|---|---|---|
| Mean | 1.005031 | 35,369 |
| Standard deviation (sample) | 0.000470 | 3,971 |
| Minimum | 1.004240 (2003-04) | 28,694 (2003-04) |
| Maximum | 1.005930 (2006-03) | 41,899 (2006-04) |
| Coefficient of variation | 0.0467 % | 11.23 % |
| Trend per month | 2.307e-05 | 206.2 |

2008-04 separately: old 7,385,144, new 7,345,919, ratio 1.005340, gap 39,225.

**The ratio is more stable on both measures**, but the margin is small. Predicting the old level from the new one, with each held at its mean, the error as a percent of the old level is: ratio RMS 0.0463 % (worst 0.0894 %), gap RMS 0.0558 % (worst 0.0982 %). Anchored at 2003-04, months 1 to 3 after the anchor (a stand-in for a three-month back-cast): ratio RMS 0.0456 % (worst 0.0497 %), gap 0.0470 % (worst 0.0526 %). Largest month-to-month change: ratio 0.0709 %, gap 0.0739 % of level.

Back-cast of 2003-01 to 03 (frozen default = old series as published; ratio back-cast = default x new/old at 2003-04, i.e. x 6,767,067 / 6,795,761):

| Month | Frozen default | Ratio back-cast | Difference |
|---|---|---|---|
| 2003-01 | 6,756,623 | 6,728,094.254 | -0.4222 % |
| 2003-02 | 6,714,952 | 6,686,599.203 | -0.4222 % |
| 2003-03 | 6,740,837 | 6,712,374.908 | -0.4222 % |

A gap anchored at 2003-04 (subtract 28,694) gives 6,727,929 / 6,686,258 / 6,712,143 (-0.4247, -0.4273, -0.4257 %). A 60-month mean-ratio anchor (1.005031) gives -0.5006 % each.

Reading: the step is several times the month-to-month noise (about 0.05 %). The ratio before 2003-04 cannot be observed, so every back-cast is an assumption. The 2003-04 ratio is the lowest of the 60 months.

**Options (not chosen):**
1. Keep the frozen default: published numbers, `definition_step` flag (K42).
2. Ratio back-cast anchored at 2003-04 (K33 option C): derived numbers no source published; a methodology change (new version, full recompute, overlap period).
3. Mean-ratio or gap anchor: same consequences.
4. Start Japan M2 at 2003-04 (K33 option A): growth at 2004-01 to 03 is missing and needs a first-prints rule.

## Part B: PBOC Balance Sheet pages 2009 to 2014, and 2002

**Retries.** Three rounds over the six addresses, at least 62 s between two attempts on the same address (checked by a test), all 18 returned HTTP 404 (`retry3_bs_<yyyy>` to `retry5_bs_<yyyy>`, 17:17 to 17:19 UTC). **Re-crawl.** Six fresh year listing pages (all 200, byte-identical to the recorded ones, none a JavaScript challenge) link the same old addresses; the link was found by the text 货币当局资产负债表, never constructed. **Fetching those addresses again in a later, separate run:** 2009 and 2010 returned 200 (38,290 and 57,778 bytes); 2011, 2012 and 2013 returned 404; 2014 was not attempted (budget). **2002:** the recorded 2002 year page links the Balance Sheet (`2002S2.htm`) and the survey (`2002S3.htm`) directly; both answered 200 (the survey had been 404 in plan 02-03). There is no 2002 listing and no pre-2008 listing.

| Year | Attempt statuses in order | Result |
|---|---|---|
| 2009 | 404 x5, 200 | recovered |
| 2010 | 404 x5, 200 | recovered |
| 2011, 2012, 2013 | 404 x6 | still 404 |
| 2014 | 404 x5 | still 404 (last attempt not made) |

Compared with BIS x10 (`tests/fixtures_history/bis/cbta_cn_full.csv`, exact decimals):

| Table | Months | Max relative difference | Months above 1e-6 | Exactly equal |
|---|---|---|---|---|
| 2002 (`y2002_bs`) | 12 | 0 | none | 12 |
| 2009 (`crawl_bs_2009`) | 12 | 2.085e-08 | none | 2 |
| 2010 (`crawl_bs_2010`) | 12 | 2.002e-08 | none | 4 |

Candidate values: `pboc_assets_candidates.csv` (36 rows). If adopted they would replace 25 of the 73 BIS months of `cn_pboc_assets` (2002-12 and 2009-01 to 2010-12) and leave 48 (2011-01 to 2014-12). `research/phase1/inputs/` is unchanged: still 214 PBOC-table months and 73 BIS months.

The 2002 monetary survey also parses (M2 for 2002-01 to 12: 157,853.45 to 183,246.94; `pboc_m2_2002_candidates.csv`). No input uses 2002 M2. The log step from 2002-12 to the first 2003 value (188,918.38) is 0.030480, against 0.001596 to 0.028948 for the 11 steps inside 2002; there is no second source and the cause was not investigated.

**Open.** Four pages (48 months) are still BIS x10. Why 2009 and 2010 answered after 18 failures in one process and 2011 to 2013 did not is unknown. One untested reading: the old path answers 404 on some connections or back-end nodes and 200 on others (all 18 failing retries shared one connection pool; the recoveries came in a new process, as in plan 02-03b). That is a reading, not a finding.

**Options (not chosen):**
- (a) Adopt the 2002, 2009 and 2010 tables into the chain. The effect on index values is tiny, but it changes `cn_pboc_assets`, so the inputs, the golden tier and the census are regenerated and K41 and K57 restated: a new data freeze, not a new methodology version. Only after the owner approves.
- (b) Keep BIS x10 for all 73 months.
- (c) Try 2011 to 2014 again in fresh processes (about 4 to 8 requests).
- (d) Either way, the old path's intermittency is a service-design reliability finding.

## Part C: ECB FM structure (no observation values)

Run: (1) `dataflow/ECB/FM?references=all` exceeded the 5,000,000-byte recorder cap (recorded as `not_run`, nothing stored, request counted). (2) `references=children` (36,244 bytes, no code lists). (3) `codelist/ECB/CL_INSTRUMENT_FM`, taken from the structure's own reference (53,406 bytes). (4) `data/FM/M..EUR.DS.EI..HSTA?detail=serieskeysonly&format=csvdata` (802 bytes, checked to have no observation columns). (5) one availability call in the documented form `availableconstraint/FM/<key>/ECB/all?mode=available&references=none`.

- Structure `ECB_FMD2` has 7 key dimensions in this order: FREQ, REF_AREA, CURRENCY, PROVIDER_FM, INSTRUMENT_FM, PROVIDER_FM_ID, DATA_TYPE_FM, plus TIME_PERIOD. The research's key form fits as written.
- `EI` = "Equity/index" (`CL_INSTRUMENT_FM`, 257 codes).
- The listing holds 12 series, all `M.U2.EUR.DS.EI.<id>.HSTA` (DJES50I, DJEURST, S1ESBME, S1ESCGE, S1ESCSE, S1ESFNE, S1ESG1E, S1ESH1E, S1ESIDE, S1ESO1E, S1EST1E, S1ESU1E). Whole FM (Phase 0 listing): 115 series, 42 of them `EI`, 14 each at A, M, Q.
- Availability: HTTP 404, `application/problem+json`, "No static resource service/availableconstraint/..." (the two Phase 0 plain-form calls also gave 404). The structure response carries no content constraint or time range. So first and last periods cannot be learned from this API without loading values, as far as these calls show.

**Open:** the history length of the `EI` series. A value-free `detail=nodata` query was not run, so whether it carries a period range is unknown. **Options (not chosen):** leave it to the post-G2 calibration step where loading values is allowed; or allow one or two `detail=nodata` requests.

## Part D: Fed release files

Run: landing pages `https://www.federalreserve.gov/releases/{h41,h6,h10}/default.htm` (200; 78,755 / 80,170 / 79,898 bytes), then the linked packages: H.4.1 by HEAD (size only), H.6 and H.10 by GET under the 5 MB cap. The zips were read as untrusted data (member names, sizes, attributes) and never extracted.

- Each page links one machine-readable file: `/releases/h41/data/FRB_h41_xml.zip`, `/releases/h6/data/FRB_h6_xml.zip`, `/releases/h10/data/FRB_h10_xml.zip`. No per-release XML, CSV or JSON link on these pages.
- The date-folder pattern `/releases/<release>/<YYYYMMDD>` is built by the page script from `releaseDates.json` (`https://www.federalreserve.gov/releases/h41/releaseDates.json`, same under h6 and h10). It was **not fetched**. Whether dated folders carry XML is not shown and was not tested.
- Stated schedules: H.4.1 each Thursday, generally 4:30 p.m.; H.6 fourth Tuesday of every month, generally 1:00 p.m.; H.10 Mondays at 4:15 p.m. Last update on the pages: Nov 12, 2026 (H.4.1), Oct 27, 2026 (H.6), Nov 16, 2026 (H.10). All three pages repeat the retirement of the Data Download Program packages (March 31, 2027; page removal July 1, 2027) and say the XML format remains available on Board statistical release pages.

| File | Bytes | Last-Modified (GMT) | Notes |
|---|---|---|---|
| FRB_h41_xml.zip (HEAD) | 9,105,650 | Thu, 12 Nov 2026 21:30:14 | over 5 MB, not downloaded |
| FRB_h6_xml.zip | 1,419,790 | Fri, 13 Nov 2026 01:40:19 | 8 members; 5 datasets, 165 series, 213,575 observations; prepared 2026-10-19; differs from the Phase 0 DDP package |
| FRB_h10_xml.zip | 2,088,268 | Mon, 16 Nov 2026 21:15:12 | 4 members; 87 series, 348,366 observations, latest period 2026-11-13; prepared 2026-11-16; byte-identical to the Phase 0 `ddp_output_h10.zip` |

The H.4.1 and H.10 package times equal the release minute (21:30 GMT Thursday is 4:30 p.m. in New York; 21:15 GMT Monday is 4:15 p.m.). The H.6 package was modified on 2026-11-13, after the page's last update (2026-10-27), with an earlier prepared stamp; this was not investigated.

**Connector discovery:** the package address never changes, so a conditional request (ETag or Last-Modified) says whether a release is in it. For the HTML route, the dated address needs the date from `releaseDates.json` (shape inferred from the page script only), the stated schedule, or the dateless `current/` pages.

**Open:** the H.4.1 package content (over the cap), the `releaseDates.json` shape, whether dated folders carry XML, the H.6 time stamps. **Options (not chosen):** up to three requests for the three `releaseDates.json` files; lift the cap once for H.4.1; or design on the stable package address with a conditional request and HTML as the fallback. K26 is unchanged.

## Deviations and what was not verified

1. The agent could not write this file or its SUMMARY (the harness refused report files from subagents); the orchestrator wrote them from the agent's returned text, after re-checking the BOJ statistics and the PBOC-against-BIS comparison independently from the stored fixtures.
2. Evidence for this follow-up is in `research/phase1/followup/evidence/`, not `research/phase1/evidence/`, because the census tests tie `phase_total` to the live count in the latter. As a result `census_pboc.json` and `docs/PROTOTYPE.md` are untouched. Fixtures are in new families `boj2`, `ecb2`, `fed2`, `pboc2` under `tests/fixtures_history/`; no existing guard needed a change.
3. ECB: the first request was over the cap, so `references=children` plus the code list stood in, and only one of three availability calls was possible. BOJ: 1 of 3 requests used. Fed: the script chose two package GETs and one HEAD before the page script that loads `releaseDates.json` had been read; a different split would have fetched the date list instead of one package. PBOC: the order inside the 31 requests was 18 retries, 6 fresh listings, 2 pages of 2002, 5 candidates (2014 was not tried).
4. Unverified: the cause of the 404-to-200 flips, the shape of `releaseDates.json`, the H.4.1 package content, the ECB `EI` history length, whether the recovered PBOC pages keep answering 200.
5. The scrub allowlist `research/phase1/scrub_allowlist.d/pboc2.txt` has 24 entries; each flagged token was checked in context (all follow `pageId=` in navigation markup of the fresh listing pages, none in a table body).
6. A stray one-line file `/tmp/claude-0/-home-user/glisy-placeholder.txt` was written outside the worktree by the agent; it is harmless and was not deleted.
