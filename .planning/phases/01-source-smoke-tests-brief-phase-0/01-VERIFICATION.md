---
phase: 01-source-smoke-tests-brief-phase-0
verified: 2026-11-17T18:00:00Z
status: passed
score: 4/4 must-haves verified
covered_files:
  - ".planning/phases/01-source-smoke-tests-brief-phase-0/01-01-PLAN.md"
  - ".planning/phases/01-source-smoke-tests-brief-phase-0/01-01-SUMMARY.md"
  - ".planning/phases/01-source-smoke-tests-brief-phase-0/01-02-PLAN.md"
  - ".planning/phases/01-source-smoke-tests-brief-phase-0/01-02-SUMMARY.md"
  - ".planning/phases/01-source-smoke-tests-brief-phase-0/01-03-PLAN.md"
  - ".planning/phases/01-source-smoke-tests-brief-phase-0/01-03-SUMMARY.md"
  - ".planning/phases/01-source-smoke-tests-brief-phase-0/01-04-PLAN.md"
  - ".planning/phases/01-source-smoke-tests-brief-phase-0/01-04-SUMMARY.md"
  - ".planning/phases/01-source-smoke-tests-brief-phase-0/01-05-PLAN.md"
  - ".planning/phases/01-source-smoke-tests-brief-phase-0/01-05-SUMMARY.md"
  - ".planning/phases/01-source-smoke-tests-brief-phase-0/01-06-PLAN.md"
  - ".planning/phases/01-source-smoke-tests-brief-phase-0/01-06-SUMMARY.md"
  - ".planning/phases/01-source-smoke-tests-brief-phase-0/01-07-PLAN.md"
  - ".planning/phases/01-source-smoke-tests-brief-phase-0/01-07-SUMMARY.md"
  - ".planning/phases/01-source-smoke-tests-brief-phase-0/01-08-PLAN.md"
  - ".planning/phases/01-source-smoke-tests-brief-phase-0/01-08-SUMMARY.md"
  - ".planning/phases/01-source-smoke-tests-brief-phase-0/01-09-PLAN.md"
  - ".planning/phases/01-source-smoke-tests-brief-phase-0/01-09-SUMMARY.md"
  - ".planning/phases/01-source-smoke-tests-brief-phase-0/01-10-PLAN.md"
  - ".planning/phases/01-source-smoke-tests-brief-phase-0/01-10-SUMMARY.md"
  - ".planning/phases/01-source-smoke-tests-brief-phase-0/01-K33-SUMMARY.md"
  - "docs/DECISIONS.md"
  - "docs/SOURCES.md"
  - "research/phase0/recorder.py"
  - "research/phase0/render_call_log.py"
  - "research/phase0/scrub_check.py"
  - "research/phase0/series_catalog.json"
covered_digest: "v4:sha256:cc5aace8a52e07239a7b60bbeec0e09b58066efbf8e97674c525678217dfbf50"
behavior_unverified: 0
overrides_applied: 0
---

# Phase 1: Source smoke tests (brief phase 0) Verification Report

**Phase Goal:** The owner knows, from calls that were actually run, which of the report's source leads are real, what they return, and whether every pillar input has a usable machine source, so nothing downstream rests on unexercised documentation.
**Verified:** 2026-11-17T18:00:00Z
**Status:** passed
**Re-verification:** No, initial verification

Verification was done against the stored fixtures and evidence, not against the SUMMARY files. Branch `claude/admiring-meitner-yupx2k` at merge commit `90e0cbf`.

## Goal Achievement

### Observable Truths (ROADMAP success criteria are the contract)

| # | Truth | Status | Evidence |
|---|-------|--------|----------|
| 1 | Every unverified row of the report (its "What research did not verify" table and the unconfirmed series-table rows) is confirmed or replaced in `docs/SOURCES.md`, each with evidence of a call that was run; nothing confirmed on reasoning alone | VERIFIED (with caveat, see Warnings) | `docs/SOURCES.md` closure table holds U-01..U-31 (31 distinct rows) and S-01..S-11 (11 ids, primary plus fallback rows). Status counts as written: confirmed or replaced for every row that can be checked from this container; 13 U rows are `not run` with a stated reason and closing phase (U-12, U-13, U-14, U-16, U-18, U-19 are analyses or calendar work; U-25..U-31 need deployment hosts or live months). I re-derived values from fixtures: WALCL 6758867 at 2026-11-11 (`v2_rel20_walcl_recent.json`), ECB ILM 5913173 present in both `ilm_recent.csv` and `v2_rel271_ecbassetsw_recent.json`, BOJ MD02 12913808 in `data_md02_m2_recent.csv`, ECB M2 16505676.056411391 in `bsi_m2_recent.csv`, BIS China 49433.5 in `cbta_cn_recent.csv`, PBOC Total Assets 513769.19 in `cn_2026_balance_sheet.htm`, WTREGEN 957.990 vs 957990 at 2025-10-29 and WDTGAL 851952 in both vintages (K23 holds), ICE weights .576/.136/.119/.091/.042/.036 in the rulebook PDF text, ALFRED WALCL vintage list has 801 options from 2011-07-07. PBOC end-of-month wording "10月末，广义货币(M2)余额359.06万亿元" is in `cn_fsr_latest.html`; the H.6 Technical Q&A "monthly average levels" quote is in `h6_technical_qa.htm`. |
| 2 | Every series-table endpoint called from the build container; BOJ codes discovered through `getMetadata`; one real PBOC table parsed by row label; per input (twelve) units, start date, time basis, release lag and plausibility band in a draft machine-readable catalog | VERIFIED | `research/phase0/series_catalog.json`: `catalog_status: draft`, 12 inputs, each with `unit_as_published`, `first_observation`, `time_basis`, `release_lag_observed_days` and `plausibility_band` (fx_rates carries per-member bands; the synthetic index has no band by design, `basis: formula`), 12 cross-checks, and all 82 fixture paths it cites exist. BOJ codes `MABJMTA` and `MAM1NAM2M2MO` come from `metadata_bs01.csv` and `metadata_md02.csv`. PBOC row `Total Assets` 513769.19 found in the stored table; `parse_pboc.py` plus tests pass. Series-table rows S-01..S-11: all confirmed or replaced except S-09 fallback (none exists) and S-10 fallback (hosts not allowed), both `not run` with reasons. Time bases for US M2, PBOC assets and China M2 were closed by the K33 follow-up from recorded publisher text; the PBOC-assets basis rests on a BIS statement and the document says so. |
| 3 | Fixtures recorded and scrubbed of keys and secrets including failure shapes; recorder script committed; Phase 3 validation-target candidates listed (history length and licence) without loading returns data | VERIFIED | 242 sidecars under `tests/fixtures/`; all 237 stored bodies hash to the sidecar SHA-256 (my script, 0 mismatches); 5 sidecars are body-withheld records. 242 of 242 call-log rows in `docs/SOURCES.md` match their sidecar on HTTP status, fetch time and SHA-256 prefix (my own re-check, 0 mismatches, plus `render_call_log.py --check` rc 0). 17 failure-shape fixtures with 4xx statuses (FRED v1/v2, fredgraph, ALFRED, ECB x3, BOJ x3, BIS, DBnomics, NY Fed, Treasury). `research/phase0/recorder.py` committed. Scrub check: 496 files, 0 hits; allowlist has 19 lines plus per-family files, each tied to a fixture body, a pattern name, a SHA-256 and a reason; no secret-like files tracked. Validation-candidates section lists FRED SP500, NASDAQCOM, DJIA, ALFRED SP500, ECB FM and DBnomics with availability, stated history and licence; their sidecars are body-withheld and `test_no_returns_data.py` guards it. |
| 4 | FRED access route decided and recorded (US leg and ALFRED backfill from this container, plus the deployed service); earliest real vintage per US series recorded; terms of use of each source reviewed, forbidding terms raised as a stop | VERIFIED | "FRED access route" section: five routes compared with fixtures; container route (v2 header for current values, ALFRED `alfredgraph.csv` for vintages, one POST attempt on `downloaddata`); deployed route (FRED API v1, key from environment or file; marked documented, not run, because no key was available). Earliest/latest vintage table for 14 series, backfill request count (5410 for the four pillar inputs, 11488 for all 14). Terms section covers FRED, ECB, BOJ, PBOC, BIS, Treasury, NY Fed, ICE, Fed Board, DBnomics. I re-checked 75 blockquotes: 68 found verbatim in the cited HTML fixtures after tag and entity normalisation; the other 7 are the BOJ API notice quotes (found with `pdftotext` in `boj_api_notice.pdf`, which the repo test also does) and one ICE trademark line where the page's trademarked index name is intentionally elided as "[trademarked index name]" (the stored page prints it, so the elision is a naming-rule choice, not a missing quote). Forbidding terms (FRED AI/database/caching clauses, ICE claims, FRED scraping line, PBOC silence) were raised to the owner as K14, K16, K27, K28, K30 and the G1 summary; none was resolved by an agent. |

**Score:** 4/4 truths verified; 0 behavior-unverified (research phase, no behavior-dependent truths).

### Required Artifacts

| Artifact | Expected | Status | Details |
|----------|----------|--------|---------|
| `docs/SOURCES.md` | Closure of U-01..U-31 and S-01..S-11, call log, terms, owner decisions | VERIFIED | 1210 lines, sections as listed above; call log generated from sidecars |
| `docs/DECISIONS.md` | Rows K15 onward | VERIFIED | K15..K35 present; K25, K28, K29 recorded as owner decisions with verbatim words; K34 records the G1 answer verbatim |
| `research/phase0/series_catalog.json` | Draft catalog, twelve inputs | VERIFIED | see truth 2 |
| `research/phase0/recorder.py` and probes | Redacting recorder | VERIFIED | present; 316 tests pass |
| `research/phase0/scrub_check.py`, `render_call_log.py` | Secret scan and call-log generator | VERIFIED | both run, rc 0 |
| `tests/fixtures/<source>/` | Recorded bodies and sidecars | VERIFIED | 242 sidecars, hashes match |
| `.planning/phases/01-*/01-01..01-10-PLAN.md` must_haves | Plan artifacts | VERIFIED | `verify.artifacts` passed for all ten plans (9/9, 4/4, 3/3, 3/3, 4/4, 3/3, 3/3, 4/4, 3/3, 2/2) |

### Key Link Verification

`verify.key-links` verified every link except three, all pattern-text mismatches where the wiring exists in a different form (checked by reading the files): `probe_boj.py` uses `recorder.Recorder(FAMILY)` with `FAMILY = "boj"` (line 203, line 42) rather than the literal `Recorder("boj")`; `test_fallbacks_evidence.py` loads ICE evidence through `_fact(repo_root, "ice", ...)` and `_raw_records(repo_root, "ice")` (lines 165-180) rather than `load_evidence("ice")`; `test_terms_evidence.py` points at a directory, which the link checker cannot read (EISDIR). Not wiring failures.

### Data-Flow Trace (Level 4)

Not applicable: no rendered or served data in this phase (documents, fixtures and research scripts only).

### Behavioral Spot-Checks

| Behavior | Command | Result | Status |
|----------|---------|--------|--------|
| Offline evidence and integrity suite | `uv run --group research pytest research/phase0/tests -q` | 316 passed | PASS |
| Secret scan over fixtures and repo | `uv run --group research python -I research/phase0/scrub_check.py` | 496 files scanned, 0 hits (allowlisted publisher identifiers printed as ALLOWED) | PASS |
| Secret token scan over docs and phase dir | `... scrub_check.py --tokens-only docs .planning/phases/01-source-smoke-tests-brief-phase-0` | 30 files, 0 hits | PASS |
| Call log matches sidecars | `... render_call_log.py --check` | rc 0; my independent regex re-check 242 rows, 0 mismatches | PASS |
| Fixture hash integrity for every path cited in SOURCES.md | own script | 243 paths cited, 237 bodies hash-matched, 0 missing, 0 mismatched | PASS |
| No server code before G2 | `ls src`; `git ls-files | grep ^src/` | no `src/` directory, 0 tracked files; `test_naming.py` also asserts it | PASS |
| Forbidden dollar-index names (D8) | `grep -riE "\b(DXY|USDX)\b"` over `docs/SOURCES.md`, `docs/DECISIONS.md`, `research/phase0/*.py`, catalog | no hits in phase deliverables. Occurrences exist only in the owner's brief and design report, the pre-existing planning docs, publisher page fixtures (the ICE product page prints "USDX" in its trademark line), and `test_naming.py` which checks for them | PASS |

### Probe Execution

No `probe-*.sh` scripts are declared by the plans. The Python probes (`probe_*.py`) are the recorders for the fixtures; their output is the fixtures, which were verified above. Step 7c: not applicable.

### Requirements Coverage

All ten PLAN files declare `requirements: []`. The ROADMAP lists "none (research phase; exit test is a document)". `.planning/REQUIREMENTS.md` traceability maps no requirement id to Phase 1 (rows map to Phases 2, 4, 5, 6). No requirement is declared, orphaned or unaccounted for.

### Owner decisions and open items (integrity check, not gaps)

- G1 was answered by the owner on 2026-11-17, option `approve-defer`; verbatim text recorded in K34 and in `01-10-SUMMARY.md`.
- K25, K28, K29 are recorded as owner decisions with the owner's own words. K25 does not invent a splice: the row says the FRED series ends in 2017-02 and defers the combination to K33.
- K24, K26, K27, K30, K31, K32 carry the `Open (owner, G1)` marker in their own rows; K34 states that none was decided and each is deferred to Phase 2 by the owner. K33 remains open on purpose. No agent decided any of them. K27 says the three ICE files stay as they are and the constant 50.14348112 is not relied on until decided; U-17 states the constant was read visually from a rendered page.
- K15 and K21-K23 are agent-recorded deviations decided on stored evidence; K15 says the owner can override at G1, and the owner did not.
- K35 is a finding, not a decision. It flags that the K33 follow-up evidence changes the readings behind K25 and K28, and no owner-decided row was edited.
- These open items do not count as gaps.

### Anti-Patterns Found

No debt markers (TBD, FIXME, XXX) or stub code are relevant: deliverables are documents, JSON and recorded fixtures. No secrets found. Generated `__pycache__` directories exist on disk but are not tracked by git.

### Warnings (not blockers)

1. **Roadmap criterion 1 wording versus 13 `not run` rows.** The ROADMAP says every unverified row is "confirmed or replaced". Thirteen U rows are marked `not run`. Eleven are legitimately out of reach of a source smoke test (analyses for Phase 2, deployment hosts, live revisions; ADR D-01 in `01-CONTEXT.md` scopes the work list to items checkable by an HTTP call or publisher page from this container). Two are borderline and are the ones the owner may want to look at: U-12 (holiday shifts including Chinese New Year; partly observed on Veterans Day 2026-11-11 and in the PBOC release dates, but Chinese New Year dates were not read from any source) and U-13 (euro area enlargement breaks; the `detail=full` windows were fetched and show empty break columns, yet the row is conservatively left `not run`). Both are stated honestly with a closing phase, and the owner approved G1 with this document and deferred the rest to Phase 2. Nothing is marked confirmed without evidence, so this is a scope observation, not a failed truth.
2. **PBOC total-assets time basis** rests on the BIS statement (`COLLECTION` E, "End of period"), not on a PBOC page. The document says so and names it as the one judgement; the catalog `time_basis` for `cn_pboc_assets` is annotated accordingly.
3. **FRED API v1 vintage behaviour** (the deployed route) is documented, not run, because no key exists in the build session. The document says so in three places (summary, route section, Not run table).

### Human Verification Required

None. The gate G1 human decision has already been given (K34). The remaining owner items listed above are deferred by the owner and are not verification items of this phase.

### Gaps Summary

No gaps. The exit-test document exists, each claim I sampled traces to a stored fixture whose SHA-256 matches its sidecar, the call log matches the sidecars (242 of 242), the terms quotes occur in the cited fixtures, the twelve-input draft catalog is complete, no server code or `src/gli` exists, scrub checks report 0 hits, and no forbidden dollar-index name appears in the phase deliverables.

---

_Verified: 2026-11-17T18:00:00Z_
_Verifier: Claude (gsd-verifier)_
