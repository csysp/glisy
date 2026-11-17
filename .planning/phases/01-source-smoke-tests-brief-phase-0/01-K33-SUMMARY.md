---
phase: 01-source-smoke-tests-brief-phase-0
plan: K33
subsystem: research
tags: [time-basis, china-m2, japan-m2, pboc-io, evidence]
status: complete
requirements: []
commits: 4
plan_head_before: 62d3ddfd8ca6e4b40680f568044d39afc946f3d8
plan_head_after: e39f06b (HEAD before this summary's own commit)
actuals:
  tasks: 4
  commits: 4
key-files:
  created:
    - research/phase0/probe_k33.py
    - research/phase0/tests/test_k33_evidence.py
    - tests/fixtures (28 recorded calls with SHA-256 sidecars)
  modified:
    - docs/SOURCES.md
    - docs/DECISIONS.md
    - research/phase0/series_catalog.json
    - research/phase0/evidence/*.jsonl (bis, boj, dbnomics, ecb, fed, fred, pboc, terms)
    - research/phase0/scrub_allowlist.d/ (fred, pboc, terms)
decisions: none (findings and options only; K33 stays open, K35 is a finding)
---

# Phase 1 Follow-up K33: deeper look at time bases, China M2 and Japan M2

Follow-up to the owner's G1 answer "K33 - this needs a deeper look". Findings and options only; no owner-decided row was edited, STATE.md and ROADMAP.md were not touched, nothing was pushed.

## What was run

- 33 requests through the recorder (2 s per host, default retries, no key, no FRED API, TLS verification on, no host denied); 28 kept as fixtures with sidecars, 5 removed (two wrong extensions redone, one 3.3 MB DBnomics list removed unused, two PBOC glossary pages redone under the `terms` family). Per host: `www.federalreserve.gov` 2, `stats.bis.org` 3, `data-api.ecb.europa.eu` 2, `pboc.io` 4, `www.pbc.gov.cn` 5, `api.db.nomics.world` 11, `fred.stlouisfed.org` 4, `www.stat-search.boj.or.jp` 2.
- `research/phase0/probe_k33.py` (`--part defs|china|japan|pboc|derive`) reproduces them; the `derive` part re-computes every number from fixtures.
- Gates, all run in this worktree (output in the final report): offline suite 316 passed; whole-tree scrub 0 hits; tokens-only scrub of docs and the phase folder; `render_call_log.py --check`; `test ! -d src/gli`.

## Answers

1. **Time bases.** US M2: monthly average (Fed H.6 Technical Q&A item 7; About page). China M2: month-end balance (the PBOC's monthly report words 359.06 trillion yuan as the end-of-October balance, and the table gives 3590550.61 in 100 million yuan). PBOC total assets: month-end according to BIS (`COLLECTION` = `E`, "End of period"); **no PBOC page states it**, so the catalog entry says "stated by BIS" and reverts to `unknown` if only a PBOC statement is accepted (the one judgement call). Japan M2: BOJ series are "Average Amounts Outstanding" (monthly average); FRED `MYAGM2JPM189S` states only "Monthly" and "Seasonally Adjusted", so average or end of period is not stated there.
2. **China M2 cross-check.** No independent current machine source found. NBS on DBnomics republishes the PBOC figures (12 of 13 months equal) and ends 2026-02; IMF IFS on DBnomics ends 2025-06 at about 0.98 of the PBOC level; FRED IMF mirror ends 2019-08; FRED OECD ends 2013-12; the BIS (29 flows) and ECB (105 flows) portals list no China broad money; akshare hosts are not allowed. **`pboc.io/api.html`** is a page for a "Digital Ledger Initiative" with a ledger SDK and API keys; it names no series, endpoint or format, serves no statistics, and cannot replace parsing the rotating links on `www.pbc.gov.cn`. Its terms page: "This is a static offline snapshot downloaded via wget. No warranties are provided. For the authoritative and most up-to-date terms, please refer to the official publication channels."; its legal page claims copyright for the Initiative and has no non-commercial, licence, scraping or caching wording. The recorded evidence does not show whether the PBOC or a third party runs it.
3. **Japan M2.** The 0.994024 at 2003-04 is seasonal adjustment (FRED SA over BOJ NSA; over BOJ SA it is 1.000147). FRED `MYAGM2JPM189N` (NSA sibling, found through a link on the stored page) equals BOJ `MAM1NAM2M2MO` exactly for 115 of 167 months 2003-04 to 2017-02 (largest ratio 1.002191) and equals BOJ M2+CDs `MAMS3ANM2C` for 2003-01 to 2003-03, so the mirror is the BOJ's data republished, not an independent check; the old and new BOJ definitions differ by 1.00424 at 2003-04. Five combination options (A to E) with consequences are in `docs/SOURCES.md` and the K33 row; none chosen.
4. **Reachability and earlier PBOC years.** Reachability from the deployment host cannot be tested here (recorded as a `not_run` fact). The recorded year list shows a money-and-banking topic for each year 2008 to 2026; one request for the 2008 page lists six tables with links; the tables were not opened.

## Open items

Owner choices: Japan M2 option and seasonal basis; single-source China M2 for version 1; whether the PBOC total-assets basis may rest on the BIS statement; how month-end stocks enter a method that says calendar-month averages (brief phase 1); what `pboc.io` is, if it matters. Not fetched: PBOC 2008 table contents, IMF and NBS terms, `MAMS3ANM2C` after 2003-06 (to test a constant gap), reachability from the deployment host.

## Deviations from Plan

None of the plan kind (there was no PLAN.md). Process notes: two fixtures were first stored under the wrong extension and redone; one oversized response was removed unused; the PBOC glossary pages were moved to the `terms` family because the PBOC statistics test only allows `/diaochatongjisi/` paths; `test_fred_evidence.py` was adjusted (series-page count 9 to 11) because this follow-up added two FRED series pages. The findings changed two owner-decided rows' premises (K25, K28), so a new finding row K35 was added instead of editing them.

## Known Stubs

None.

## Threat Flags

None. The only new network surface is `pboc.io` (four GETs of static pages, no keys, no sign-in flows followed); its page text was treated as data.
