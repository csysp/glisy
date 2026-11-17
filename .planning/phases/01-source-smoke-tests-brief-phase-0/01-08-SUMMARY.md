---
phase: 01-source-smoke-tests-brief-phase-0
plan: 08
subsystem: research-terms-of-use
tags: [research, terms-of-use, licensing, validation-targets, d-02]
status: complete
requires: ["01-01"]
provides:
  - "Verbatim, fixture-backed terms quotes for FRED (Services and API), ECB, BOJ, PBOC, BIS, Treasury, NY Fed, Federal Reserve Board and ICE; DBnomics recorded as not reviewed"
  - "Validation-target candidates for brief phase 2 by availability, stated history and licence text only (no values)"
  - "research/phase0/probe_terms.py (--part tracer|terms|validation|all) and the D-02 guard test"
affects: [G1 gate, docs/SOURCES.md (plan 01-09), docs/DECISIONS.md (plan 01-10), FRED route decision]
tech-stack:
  added: []
  patterns:
    - "quote-in-fixture verification: every stored quote must occur in the normalised text of a cited fixture (trademarked names elided first)"
    - "withheld-body capture for pages that show index values; metadata taken in memory behind a value guard"
key-files:
  created:
    - research/phase0/probe_terms.py
    - research/phase0/tests/test_terms_evidence.py
    - research/phase0/tests/test_no_returns_data.py
    - research/phase0/evidence/terms.jsonl
    - research/phase0/evidence/validation.jsonl
    - research/phase0/scrub_allowlist.d/terms.txt
    - tests/fixtures/terms/ (21 pages with sidecars, one redirect hop)
    - tests/fixtures/validation/ (ECB keys, two ECB availability 404 bodies, DBnomics search; sidecar-only for FRED and ALFRED pages)
  modified: []
key-decisions:
  - "Owner accepted the risk of the FRED storing/caching clauses (Services prohibition (p), API prohibition (l)), same as K14; decided 2026-11-17, relayed by the orchestrator. Entry in docs/DECISIONS.md belongs to plan 01-10."
requirements-completed: []
duration: 70 min
completed: 2026-11-17
actuals:
  tokens: 60000
  tasks: 3
  commits: 4
plan_head_before: e7962e1ae00ed86a5d05c0f53ff2745b39e12fa6
plan_head_after: 198d0418b9a717d34890763b36fd51d964b96b65
commits: 4
---

# Phase 1 Plan 08: Terms of use and validation targets Summary

**Terms of use are quoted verbatim from stored fixtures for all eight D-17 publishers plus the FRED API, the Federal Reserve Board and DBnomics (not reviewed); the FRED storing/caching clauses are recorded with the owner's accept-the-risk decision; ICE and the PBOC stay flagged for G1; validation-target candidates are recorded by availability and licence with no price value stored.**

Start-to-end: this plan ran in two parts. It first stopped after the tracer (FRED storing/caching clauses found), then resumed after the owner decision below. The first SUMMARY (commit 0c1828e) is superseded by this one.

## Owner decisions (relayed by the orchestrator; to go into docs/DECISIONS.md in plan 01-10, not here)

1. **FRED storing/caching clauses: accepted risk, same as K14. Keep FRED and ALFRED as designed.** Decided 2026-11-17. Covers Services prohibition (p) ("Store, cache, or archive any portion of the FRED Services or FRED Content ... or incorporate any FRED Content in any database, compilation, archive, cache, or other medium") and API prohibition (l) (the same for the FRED API). Recorded as field `owner_decision` on the `fred` and `fred_api` terms records. The `stop` flag and the quotes are unchanged: the flag was correct when raised, and the decision is a separate field. The `fred` record was re-appended (evidence is append-only; the latest record per name wins), the first record and the fixture were not edited.

## What was run

- Network: every request went through the proxy to allowed hosts only. Recorded calls: FRED 3 + 3 (terms and validation), ECB 1 + 1 + 3, BIS 1 + 2 (www.bis.org was reachable), BOJ 2, PBOC 3, Treasury 2, NY Fed 3, Federal Reserve Board 1, ICE 2 (one per page, `max_attempts=1`, no redirect followed, no other ICE request), DBnomics 1, ALFRED 1. Not all of these are in the evidence file: draft runs of the withheld pages were removed from the uncommitted evidence before the final run (see Deviations), so the SP500 page was in fact requested three times (a status peek, one in-memory structure exploration with all digits masked in the output, and the recorded run), NASDAQCOM, DJIA and ALFRED twice each.
- Task 1 (tracer) FRED legal page: see commit 6f58cdd.
- Task 2: `probe_terms.py --part terms`, one record per publisher from stored fixtures.
- Task 3: `probe_terms.py --part validation`.

## What passed

- `uv run --group research pytest research/phase0/tests/test_terms_evidence.py research/phase0/tests/test_no_returns_data.py research/phase0/tests/test_fixtures_integrity.py research/phase0/tests/test_naming.py -q --families=terms,validation`: 48 passed. (test_naming added by me as an extra check of D8; the plan's own command has the same files without it: 46 + the naming tests.)
- `uv run --group research python -I research/phase0/scrub_check.py --families=terms,validation`: 56 files scanned, 0 hits (177 allowlisted publisher-authored identifiers, see Deviations).
- Task acceptance greps: terms records 12 (needs 8); `boj_api_notice.pdf`, `ecb_disclaimer.html`, `bis_legal.html` non-empty; `validation_targets_summary` present; `fred_page_sp500.html` absent and its sidecar present; `test_no_returns_data.py` 6 passed (needs 4); guard mutation (a stored `fred_page_sp500.html`) turned two of those tests red, then the file was removed.
- Not run, by design: the whole suite and the unscoped scrub check (same-wave isolation; plan 01-09 and 01-10 run them).

## Findings by publisher (all quotes are in `research/phase0/evidence/terms.jsonl`, verified against the fixtures by test)

| Publisher | Private non-commercial use | Automated access | Caching / storing | Redistribution | Private-repo fixtures (D-14) | Flag |
|---|---|---|---|---|---|---|
| FRED (Services) | personal non-commercial licence incl. "Create an app using a subset of FRED data through the free API" | only disruptive or excessive scraping barred | **storing, caching or archiving barred (p)** | database clause and AI clause (K14) | appears forbidden (owner accepted) | stop, owner decision recorded |
| FRED API | third-party series need owner permission beyond personal use | 120 requests per minute | barred in the current legal page (l); the older API terms page has no such clause | required notice, keep proprietary notices | appears forbidden (owner accepted) | stop, owner decision recorded |
| ECB | free use, conditions: cite, state modifications | all Data Portal data retrievable by query | API help anticipates local databases | modified data (growth rates named) must be stated as modified | permitted | none |
| BOJ | copy or reproduce with credit, except commercial | no excessive access; BOJ may limit | not addressed | credit line; notify BOJ when "a user releases a service which uses the API" | permitted | raise_at_g1 (low) |
| PBOC | not addressed | not addressed | not addressed | credit line for permitted media; no commercial linking | not addressed | raise_at_g1 |
| BIS | "use of the statistics is unrestricted, provided that" cite, not misleading, no extra charge, no advice | not addressed | not addressed | as left | permitted | none |
| Treasury Fiscal Data | free, without restriction, commercial or not | open API, no key | not addressed | free to copy, adapt, redistribute | permitted | none |
| NY Fed | licence to use, copy and distribute for personal or business purposes | automated access allowed if not disruptive | "Download, store, and use Content in any format" | same permissions on redistribution; reference-rate notice | permitted | none |
| Federal Reserve Board | public domain unless indicated | not addressed | public domain | cite the Board | permitted | none |
| ICE | personal non-commercial licence only | data mining, robots, spiders barred | **collecting, copying, downloading or compiling site content into collections or databases barred without written permission** | formulation of the index claimed as ICE's exclusive property; "any use whatsoever" barred without consent | appears forbidden | raise_at_g1 |
| DBnomics | not reviewed (fallback only; inherits provider terms) | | | | not addressed | none |

## Flags for the owner (not decided here)

1. **ICE, beyond the two known claims.** The two known claims (the formulation and weightings as ICE's exclusive property with "any use whatsoever" barred without written consent; the personal-only licence that excludes data mining and robots) are quoted and flagged `raise_at_g1` as the plan says. New in this run: the Permissible Use clause (quoted in the `ice` record, category `caching`) bars collecting, copying, downloading or compiling site content "through framing or systematic retrieval to create collections, compilations, databases or directories". On its face that reaches stored copies of ICE pages, including the three ICE fixtures kept in this repository (these two pages and the rulebook PDF recorded in an earlier plan). I set the flag to `raise_at_g1`, not `stop`, because the plan designates ICE as a G1 item; the owner should decide whether to keep or drop the ICE fixtures. Two ICE requests were made; no more.
2. **PBOC.** A legal notice exists (Chinese footer link opens a pop-up at `/rmyh/109345/index.html`; the English home page footer has none) but it covers only copyright ownership, a credit line for permitted media and sites, a bar on commercial sites linking, and trademarks. Nothing on private use, automated access or caching. G1 question: use official statistics without an explicit licence?
3. **BOJ credit-and-notify.** The API notice asks that a user who "releases a service which uses the API" notify BOJ by e-mail with a given subject line and show a credit line. "Release" is not defined; on the wording a private single-owner service looks outside the literal trigger, but that is the owner's call.
4. **ECB modified-data rule.** Any index value built on ECB levels (growth rates are the quoted example) must be stated as modified when published.
5. **NY Fed.** Redistribution must carry the same permissions; reference-rate data needs a notice. Whether the reverse repo series counts as reference rate data is not stated.
6. **FRED.** The K14 AI clause appears twice (Services prohibition and API prohibition (k)); the current legal page also has terms for a FRED MCP Connector run through third-party AI platforms. The older API terms page lacks the storing and AI clauses, so it is not a safe source for the current terms.

## Validation-target candidates (availability and licence only; D-02)

- FRED SP500, NASDAQCOM, DJIA series pages: all HTTP 200, bodies withheld, status "Copyrighted: Pre-Approval Required" on each. SP500 notes state "FRED and its associated services will include 10 years of daily history for Standard & Poors and Dow Jones Averages series" and that reproduction is prohibited without written permission of S&P Dow Jones Indices; NASDAQCOM and DJIA pages carry a copyright notice and no history statement was found on them by the extractor (DJIA falls under the same S&P notice wording). No observation start date was printed as a date range.
- ALFRED SP500: HTTP 404.
- ECB FM dataset: 42 series keys with instrument code `EI` (equity indices: a US composite, an euro area index and sector series, a Japan index), monthly, quarterly and annual. The `serieskeysonly` response has no title column, so titles were not available and the meaning of `EI` rests on the series identifiers, not on the code list. The availability endpoint (`availableconstraint`) answered HTTP 404 for both keys tried, so "history length not determined without loading values". Provider code is `DS`; the third-party licence behind it is not stated on the ECB pages read.
- DBnomics search "stock market index": top 10 hits are all Eurostat producer-price datasets, none an equity price index.
- `validation_targets_summary` holds the per-candidate rows. No recommendation is binding; the choice belongs to brief phase 2 pre-registration. No price or returns value was stored, printed or analysed.

## Deviations from Plan

**1. [Owner decision] Resumed after the stop.** Task 1 had stopped the plan (new FRED storing/caching clauses). After the owner decision above, Tasks 2 and 3 ran. Commits: 6f58cdd (tracer), 5be55e3 (terms), 198d041 (validation).

**2. [Plan text vs reality] www.bis.org was reachable.** The plan expected "not reviewed: host not allowed" for `https://www.bis.org/terms_conditions.htm` and a `not_run` record. The host answered (301 to `https://www.bis.org/about/terms-conditions`, then 200), so the `bis` record is `reviewed` with both pages and no `not_run` record. The redirect hop is stored (`bis_terms.*` and `bis_terms_hop1.*`).

**3. [Rule 3 - Blocker] Scrub check hits in publisher-authored markup.** The FRED pages carry the public Google sign-in client id, the Treasury pages hash-named assets, and the PBOC pages CMS page and portlet ids. 177 distinct (path, SHA-256) lines were generated into `research/phase0/scrub_allowlist.d/terms.txt` by a script that first checked that the 45 bytes before each match contain none of key, token, secret, password, authorization or credential. No hit in a sidecar or evidence field was allowlisted. The plan's `scrub_allowlist.d/validation.txt` was not needed (no hits).

**4. [Rule 1 - Bug] `Recorder.fact` always writes `value_as_published`.** The D-02 guard forbids that field in `validation.jsonl`, so the validation facts are written with `Recorder.record("fact", ...)` through a small helper (`_vfact`). `recorder.py` was not changed.

**5. [Plan text vs reality] ECB titles and availability.** The `serieskeysonly` CSV has no TITLE or TITLE_COMPL columns, so equity series were selected by `INSTRUMENT_FM == "EI"` instead. The availability endpoint returned HTTP 404 (JSON "No static resource"); the 404 bodies are stored (small, no values) and the history length is recorded as not determined.

**6. [Method] Draft evidence lines removed before commit.** While building the probe I removed my own earlier, uncommitted evidence lines (draft terms records and the first fetch of the withheld pages) before the final run so each fact appears once. The committed first `fred` record and the `fred_legal` fixture were not touched; the owner-decision `fred` record was appended.

**7. [Design] The probe reuses stored fixtures.** `part_terms` rebuilds quotes from stored bytes and only fetches a page whose sidecar is missing, so re-running never repeats a request and ICE can never be requested a third time.

**Total deviations:** 7 (1 owner-driven, 3 plan-text mismatches, 1 blocker, 1 bug, 1 method). **Impact:** none on the exit criteria; the ICE fixtures question (flag 1) is open for the owner.

## Not verified

- ECB instrument code `EI` as "equity index" (inferred from series identifiers; the code list was not fetched).
- History length of any ECB FM equity series.
- DBnomics' own licence terms (not reviewed).
- The terms of any host not on the allowed list (Treasury's privacy policy on `fiscal.treasury.gov`, the PBOC footer widgets on `chinamoney.com.cn` and `yield.chinabond.com.cn`): not followed.
- Terms pages may change; each quote is tied to the fixture fetched on 2026-11-17.

## Known Stubs

None.

## Threat Flags

None beyond the plan's threat model. T-1-22 (instruction-like text): quotes are data and verified against fixtures. T-1-23 (values reaching disk): withheld bodies, value guard, and `test_no_returns_data.py`. T-1-24 (proxy bypass): none attempted.

## Self-Check: PASSED

- All files listed under key-files exist (checked with `test -s`/`ls` in this worktree); commits 6f58cdd, 5be55e3 and 198d041 are ancestors of HEAD.
- The plan-level verification command passed (48 passed, scrub 0 hits) as listed above.
