# 02-FUD summary: datapoint follow-up before gate G2

**Status:** complete (follow-up to phase 02, no PLAN.md of its own; requested by the owner on 2026-11-18, after gate G2 was prepared and before it was answered).
**Branch/commits:** seven commits `1cacb0a` to `0ed2133` from base `ba9c43f`, merged as `c25614d`.
**Findings report:** `research/phase1/followup/FINDINGS.md` (plain language first). Numbers: `research/phase1/followup/results.json`, re-derived offline by `research/phase1/tests/test_followup_datapoints.py` (29 tests). Candidate data: `research/phase1/followup/pboc_assets_candidates.csv`, `pboc_m2_2002_candidates.csv`. Script: `research/phase1/followup_datapoints.py` (parts boj, pboc, ecb, fed, derive).

## What was asked
Save the owner's external research on closing the data gaps (done by the orchestrator: `research/notes/datapoint-routes-research.md`, with a reconciliation against recorded fixtures), then run its key-free, host-allowed checks before G2: a BOJ old-series overlap test, spaced retries and a re-crawl of the six dead PBOC Balance Sheet pages (2009 to 2014), ECB FM structure and availability without values, and Fed release-file discovery. Nothing to be applied to the frozen run.

## Result in four lines
1. Japan M2: the old M2+CDs series is 0.424 to 0.593 percent above the current M2 over the 60 overlap months; the ratio is steadier than the gap, narrowly; a ratio back-cast anchored at 2003-04 would lower 2003-01 to 03 by 0.4222 percent from the frozen default. A method choice, not made.
2. China total assets: 18 spaced retries all 404; the same addresses fetched again in a later run gave 200 for 2009 and 2010 (and 2002), 404 for 2011 to 2013, 2014 not reached. Recovered tables agree with BIS x10 to at most 2.1e-8. If adopted: 25 of 73 BIS months replaced, 48 remain. Not adopted.
3. ECB FM: `EI` is "Equity/index"; the availability endpoint returns 404, so history length is unknown without loading values (none were requested).
4. Fed: one rolling XML package per release at a stable address; dated links come from `releaseDates.json`, which was not fetched.

## Requests, gates, safeguards
- 43 of 45 follow-up requests (BOJ 1 of 3, ECB 5 of 5, Fed 6 of 6, PBOC 31 of 31); phase total 186 of 300. TLS on, 2 s per host, no proxy denial, only allowed hosts, PBOC mirrors not used, no FRED API, no equity or price observation values requested or stored.
- Run by the agent in its worktree: 1033 fast tests passed (1004 plus 29), whole-tree scrub 960 files 0 hits, tokens-only scrub of docs and the phase folder 0 hits, `freeze.py --check` 0 differences, `render_call_log.py --check` exit 0, compileall ok, `test ! -d src/gli` ok, methodology and pre-registered hashes unchanged, request count 186 of 300.
- `git diff` against the base for the frozen paths (methodology, pre-registered rules, `liqindex/`, `inputs/`, `results/`, `notebooks/`, `tests/golden`, `tests/oracle`, `docs/`, STATE.md, ROADMAP.md) is empty; all 93 changes are added files.
- Orchestrator checks, run independently from the stored fixtures: the Japan M2 ratio statistics (mean 1.005031, standard deviation 0.000470, minimum 1.004240 at 2003-04, maximum 1.005930 at 2006-03, gap mean 35,369, back-cast difference -0.4222 percent) and the PBOC-against-BIS comparison (2009: 2.085e-8, 2010: 2.002e-8, 2002: exactly equal in all 12 months) both match.

## Deviations
1. FINDINGS.md and this file could not be written by the agent (the harness refuses report files from subagents); the orchestrator wrote them from its returned text after the independent checks above.
2. Follow-up evidence lives in `research/phase1/followup/evidence/` (not `research/phase1/evidence/`) so that the census tests, which tie `phase_total` to the live count, stay valid; `census_pboc.json` and `docs/PROTOTYPE.md` are therefore untouched.
3. ECB first request exceeded the 5 MB recorder cap (recorded as not run); only one of three availability calls was possible. BOJ used 1 of 3 requests. Fed: two package GETs and one HEAD were chosen before the `releaseDates.json` loader was read. PBOC: 2014 was not retried in the candidate step (budget).

## Open, for the owner (none decided here)
Whether to adopt the recovered PBOC 2002, 2009 and 2010 tables (a new data freeze, not a new methodology version); whether to try 2011 to 2014 again in fresh processes; the Japan M2 method options (K33); whether to allow value-free `detail=nodata` ECB requests; whether to fetch the three `releaseDates.json` files. The research's PBOC mirrors (`camlmac.pbc.gov.cn`, `nanjing.pbc.gov.cn`) are not on the allowed host list.
