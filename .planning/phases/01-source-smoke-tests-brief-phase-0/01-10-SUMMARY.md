---
phase: 01-source-smoke-tests-brief-phase-0
plan: 10
subsystem: research-decisions
tags: [research, decisions, phase-gate, owner-gate-g1]
status: complete

requires:
  - phase: 01-source-smoke-tests-brief-phase-0
    provides: "docs/SOURCES.md, call-log generator and doc-lint (01-09); catalog (01-07); fixtures, evidence and tests of plans 01-01 to 01-08"
provides:
  - "docs/DECISIONS.md section '2026-11-17 - GSD Phase 1 (brief phase 0) results' with rows K15 to K34"
  - "research/phase0/tests/test_decisions_md.py: 10 doc-lint tests for the new rows, including the G1 outcome"
  - "FRED Japan M2 fixture MYAGM2JPM189S (CSV and series page) with evidence facts, for the owner's K25 answer"
affects: [G1 follow-up on K33, brief phase 1 planning, Phase 2 deferred owner rows]

actuals:
  tokens: 21000   # chars/4 over the changed files, rough: DECISIONS.md rows and tests, SOURCES.md section, probe script, fixture facts (the 19,867-byte CSV and 77,446-byte page are data, not counted)
  tasks: 3        # of 3; Task 3 (gate G1) answered by the owner
  commits: 7      # measured: git rev-list --count ${PLAN_HEAD_BEFORE}..HEAD before this SUMMARY commit (includes the merge commit 7008ae1 and the log commit 4f5f6a5, which are not task commits)
plan_head_before: ceccda105569b63e62eb35f9627b38c51b0aa2ea
plan_head_after: e655350bb41bbdd855b46ac12a62a5b4ecfdf2f4

key-files:
  created:
    - research/phase0/tests/test_decisions_md.py
    - research/phase0/probe_fred_jp_m2.py
    - tests/fixtures/fred/fredgraph_jp_m2_myagm2jpm189s.csv
    - tests/fixtures/fred/series_page_myagm2jpm189s.html
  modified:
    - docs/DECISIONS.md
    - docs/SOURCES.md
    - research/phase0/evidence/fred.jsonl
    - research/phase0/scrub_allowlist.d/fred.txt
    - research/phase0/tests/test_fred_evidence.py

key-decisions:
  - "Recorded as DECIDED (owner, 2026-11-17): FRED storing, caching and database clauses accepted (K16)."
  - "Recorded as DECIDED (owner, G1, 2026-11-17): Japan M2 from FRED series MYAGM2JPM189S (K25; the series ends 2017-02, the combination with BOJ is NOT decided and goes to K33), PBOC treated like any other API under non-commercial use (K28), standing policy of full compliance with each publisher's free-use policy (K29)."
  - "K33 stays open under a deeper look (separate follow-up). K24, K26, K27, K30, K31, K32 stay open, deferred to Phase 2 by the owner (K34)."

requirements-completed: []
---

# Phase 1 Plan 10: Decisions, phase gate and G1 stop Summary

**Nineteen new rows (K16 to K34) in `docs/DECISIONS.md` after the FRED route row K15, a doc-lint test that freezes K1 to K14 by SHA-256, a green phase gate, and the owner's G1 answer (approved with deferrals) recorded with one new FRED fixture for Japan M2.**

Status: **complete, 3 of 3 tasks.** Gate G1 was answered by the owner on 2026-11-17. Nothing was pushed or merged.

## Tasks

| Task | Name | Commit | Files |
|---|---|---|---|
| 1 (tracer) | Phase heading, FRED route row K15, doc-lint | `9220e6e` | `docs/DECISIONS.md`, `research/phase0/tests/test_decisions_md.py` |
| 2 | Remaining decision and deviation rows, phase gate | `69cc3b4` | `docs/DECISIONS.md`, `research/phase0/tests/test_decisions_md.py` |
| 3a | FRED Japan M2 fixture for the owner's K25 answer | `11db144` | `tests/fixtures/fred/fredgraph_jp_m2_myagm2jpm189s.*`, `tests/fixtures/fred/series_page_myagm2jpm189s.*`, `research/phase0/probe_fred_jp_m2.py`, `research/phase0/evidence/fred.jsonl`, `research/phase0/scrub_allowlist.d/fred.txt`, `research/phase0/tests/test_fred_evidence.py`, `docs/SOURCES.md` |
| 3b | Gate G1 outcome recorded in DECISIONS (K25, K28, K29, K33, K34) | `e655350` | `docs/DECISIONS.md`, `docs/SOURCES.md`, `research/phase0/tests/test_decisions_md.py` |

## What was recorded in docs/DECISIONS.md

| Row | Kind | Subject |
|---|---|---|
| K15 | decided on evidence, owner can override | FRED route: this container (FRED API v2 or `fredgraph.csv` for current values, ALFRED for vintages); deployed service (FRED API v1, key from environment or mounted file, redaction rule). The glisy environment has no FRED key and the key route was not run |
| K16 | decided (owner, 2026-11-17) | FRED storing, caching and database clauses accepted; FRED stays as designed; K14 not reopened |
| K17 to K19 | decisions | research tooling and no `src/gli` (D-08); fixture format (D-11); reading of "twelve inputs" |
| K20 to K23 | deviations from the report | PBOC source is the Chinese-site table; BIS `WS_CBTA` is monthly; FRED vintages come through ALFRED here; the unit switch is on `WTREGEN`, not `WDTGAL` |
| K24, K26, K27, K30, K31, K32 | Open (owner, G1), deferred to Phase 2 by the owner | HTTP client; Fed direct fallback; ICE terms and the constant; FRED plain-language scraping line; licensing of real-data goldens; whether a pure `gli.core` is server code |
| K25 | **decided (owner, G1, 2026-11-17)** | Japan M2 is pulled from FRED `MYAGM2JPM189S`; the series ends 2017-02; combination with BOJ not decided, carried into K33 |
| K28 | **decided (owner, G1, 2026-11-17)** | PBOC treated like any other API, clear under non-commercial use (owner); `pboc.io` not fetched in this phase |
| K29 | **decided (owner, G1, 2026-11-17)** | standing policy of full compliance with each publisher's free-use policy; obligations listed for later implementation, none done |
| K33 | Open (owner, G1), deeper look | inputs without a full source chain and unknown time bases; follow-up investigation running separately |
| K34 | record | G1 approved with deferrals (option `approve-defer`), the verbatim answer, the decided, open and deferred rows |

## G1 outcome

**Answered by the owner on 2026-11-17. Option id `approve-defer`** (the orchestrator's reading; the owner's words are the primary record).

Owner's answer, verbatim:

> approved g1 with some caveats  - K25 pull japan m2 from FRED API (https://fred.stlouisfed.org/series/MYAGM2JPM189S) -- for licencing issues this is a internal not for profit research tool which is allowed under FREDs usage terms(https://fred.stlouisfed.org/legal/) we arent scraping or mining site data just pulling from official free APIs. K28 PBOC should be treated as any other API https://pboc.io/api.html - clear under non commercial use. K29 - always fully comply with whatever free use policies they have. K33 - this needs a deeper look. other than that everything can be pushed to phase 2

| Rows | State after G1 |
|---|---|
| K25, K28, K29 | Decided by the owner (see above) |
| K33 | Open; the owner asked for a deeper look, being run as a separate follow-up (time bases, China M2 and Japan M2 source chains, the Japan M2 role given K25) |
| K24 | Open, deferred to Phase 2; deadline: the HTTP client is chosen before the connectors are built |
| K26 | Open, deferred to Phase 2; deadline: Fed direct is decided before the connector phase |
| K27 | Open, deferred to Phase 2; until decided the three ICE files stay in the repository as they are and the constant 50.14348112 is not relied on |
| K30, K31 | Open, deferred to Phase 2; deadline: before goldens are committed from real data |
| K32 | Open, deferred to Phase 2; until confirmed the formula lives in research code only |

None of the open rows was decided by the agent. K34 records all of this.

### New FRED fixture facts (all from the stored fixtures)

Two requests on 2026-11-17 through the project recorder (`research/phase0/probe_fred_jp_m2.py`, family `fred`, 2 s per host, one attempt each, both HTTP 200, no FRED API key, the API not used):

- `tests/fixtures/fred/fredgraph_jp_m2_myagm2jpm189s.csv` (key-free `fredgraph.csv?id=MYAGM2JPM189S`, 19,867 bytes, SHA-256 `b52e8438d69e...`): 746 monthly rows, no missing values, first 1955-01-01 = 3564500000000, last **2017-02-01 = 963218700000000**. Values are in yen.
- `tests/fixtures/fred/series_page_myagm2jpm189s.html` (77,446 bytes, SHA-256 `365a7754f59d...`): units "National Currency, Seasonally Adjusted", frequency Monthly, source International Monetary Fund, release International Financial Statistics, "Updated: Jul 3, 2017 11:31 AM CDT", latest observation "Feb 2017: 963,218,700,000,000", "Next Release Date: Nov 23, 2026", tag "Copyrighted: Citation Required", IMF copyright line (reprinted with permission). The page does not say discontinued or ended; the last observation and update date are the evidence that the series stopped in 2017. A note on the page states that from April 2003 M2 covers depository corporations and a list of depositors, a different definition from the earlier text.
- At 2003-04 the FRED file holds 672662800000000 yen; the BOJ `MAM1NAM2M2MO` value in `tests/fixtures/boj/data_md02_m2_start.csv` is 6767067 in units of 100 million yen, that is 676706700000000 yen. Ratio, both in yen: **0.994024**. The FRED file also holds 2003-01 to 2003-03 (673713300000000, 674891800000000, 675592000000000 yen), where BOJ M2 is empty.
- Consequence recorded in K25: the series cannot supply current months; BOJ is the only recorded source after 2017-02; how they combine is not decided and goes to K33.
- Evidence facts `jp_m2_fred_series`, `myagm2jpm189s_series_page` and `jp_m2_fred_vs_boj_2003_04` in `research/phase0/evidence/fred.jsonl`; `docs/SOURCES.md` has a new section "Japan M2 on FRED" and the call log is regenerated (214 sidecars).

## Phase gate (all run in this worktree after the final edits, real output)

| Command | Result |
|---|---|
| `uv run --group research pytest research/phase0/tests -q` | `295 passed in 2.21s` |
| `uv run --group research python -I research/phase0/scrub_check.py` | `scrub check: 440 files scanned, 0 hits`; exit 0 (1469 ALLOWED lines, publisher-authored identifiers allowlisted by SHA-256) |
| `uv run --group research python -I research/phase0/scrub_check.py --tokens-only docs .planning/phases/01-source-smoke-tests-brief-phase-0` | `scrub check: 29 files scanned, 0 hits` (re-run after this SUMMARY was written: same result, exit 0) |
| `uv run --group research python -I research/phase0/render_call_log.py --check` | exit 0 (only a uv deprecation warning) |
| `test ! -d src/gli` | passes |
| `test_fixtures_integrity`, `test_sources_md`, `test_decisions_md` | pass (part of the 295) |

Earlier guard mutation (plan task 2): renaming the K14 row id made `test_rows_above_heading_are_unchanged` and `test_row_ids_continue_from_k14_without_gaps` fail; restored, they pass.

## Deviations from Plan

1. **[Environment] Branch name.** The plan says to stay on `claude/charming-galileo-7m5f3p`. This run executes in orchestrator-owned worktrees on `worktree-agent-*` branches; I must not switch branches. Nothing was pushed or merged.
2. **[Owner decision] Extra row K16.** The owner's decision of 2026-11-17 on the FRED storing and caching clauses was recorded as K16, so the rest continue from K17.
3. **[Rule 1 - Bug, own mistake] Stray backup file.** For the guard mutation an earlier agent copied `docs/DECISIONS.md` to `/d.bak` (empty `TMPDIR`); the restore was verified. Remove `/d.bak` if it is still there.
4. **[Scope] Test extended.** `test_decisions_md.py` has 10 tests (the plan asks for four-plus); the last one covers the G1 outcome.
5. **[Rule 3 - blocking, own edits] Tests and allowlist adjusted for the new FRED fixture (this continuation).** `test_fred_evidence.py` counted exactly 8 `series_page_*` sidecars; with the Japan M2 page there are 9, so the count was changed to 9 with a comment and a test was added that re-derives the three new facts from the stored fixtures. `scrub_check.py` reported two 32-character tokens in the new series page (a Google sign-in OAuth client id and a per-chart token in an ALFRED graph URL, the same two kinds already allowlisted for the other FRED series pages); two entries were added to `research/phase0/scrub_allowlist.d/fred.txt` in the existing form (path, pattern, SHA-256, reason). The first run of the probe wrote a wrong ratio (BOJ units of 100 million yen not converted, 99402414.67); I removed that uncommitted evidence line and re-ran with the ratio computed in yen (0.994024). Request counts and call records were not duplicated (the second run replayed the stored fixtures).
6. **[Doc counts] `docs/SOURCES.md` prose updated** for the two extra requests (212 to 214 fixtures; about 96 to about 98 FRED-host requests, still under the cap of 120), a new section "Japan M2 on FRED", and a note on the owner's G1 answer under "Owner decisions requested at G1".
7. **[Scope] A probe script was added** (`research/phase0/probe_fred_jp_m2.py`) rather than a one-off command, so the two requests and the facts can be reproduced and are tied to the fixtures. Research tooling only, no `src/gli`.
8. **[Commit count] `commits: 7`** counts every commit since `plan_head_before`, including the merge of the earlier executor worktree (`7008ae1`) and the session log commit (`4f5f6a5`); the plan's own task commits are `9220e6e`, `69cc3b4`, `e1da4c3` (earlier SUMMARY), `11db144`, `e655350`.

Total deviations: 8 (none changes scope).

## Known Stubs

None.

## Threat Flags

None. Two GET requests to `fred.stlouisfed.org` (an allowed host), no key, no new endpoints, no secrets stored; the scrub check reports 0 hits.

## Self-Check: PASSED

- `docs/DECISIONS.md`, `research/phase0/tests/test_decisions_md.py`, `research/phase0/probe_fred_jp_m2.py`, `tests/fixtures/fred/fredgraph_jp_m2_myagm2jpm189s.csv` and `tests/fixtures/fred/series_page_myagm2jpm189s.html` exist; commits `9220e6e`, `69cc3b4`, `11db144` and `e655350` are on HEAD.
- Rows K15 to K34 are consecutive; K1 to K14 unchanged (hash test passes); K25, K28 and K29 start with `**Decided (owner, G1, 2026-11-17)`; K33 starts with `**Open (owner, G1)`; K34 does not contain the open marker.
- STATE.md and ROADMAP.md untouched; nothing pushed or merged.
