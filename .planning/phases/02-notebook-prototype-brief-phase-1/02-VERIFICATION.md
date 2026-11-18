---
phase: 02-notebook-prototype-brief-phase-1
verified: 2026-11-18T12:00:00Z
status: passed
score: 5/5 roadmap success criteria verified (plus 13/13 requested spot-checks)
covered_files:
  - .planning/phases/02-notebook-prototype-brief-phase-1/02-01-PLAN.md
  - .planning/phases/02-notebook-prototype-brief-phase-1/02-01-SUMMARY.md
  - .planning/phases/02-notebook-prototype-brief-phase-1/02-02-PLAN.md
  - .planning/phases/02-notebook-prototype-brief-phase-1/02-02-SUMMARY.md
  - .planning/phases/02-notebook-prototype-brief-phase-1/02-03-PLAN.md
  - .planning/phases/02-notebook-prototype-brief-phase-1/02-03-SUMMARY.md
  - .planning/phases/02-notebook-prototype-brief-phase-1/02-03b-SUMMARY.md
  - .planning/phases/02-notebook-prototype-brief-phase-1/02-04-PLAN.md
  - .planning/phases/02-notebook-prototype-brief-phase-1/02-04-SUMMARY.md
  - .planning/phases/02-notebook-prototype-brief-phase-1/02-05-PLAN.md
  - .planning/phases/02-notebook-prototype-brief-phase-1/02-05-SUMMARY.md
  - .planning/phases/02-notebook-prototype-brief-phase-1/02-06-PLAN.md
  - .planning/phases/02-notebook-prototype-brief-phase-1/02-06-SUMMARY.md
  - .planning/phases/02-notebook-prototype-brief-phase-1/02-07-PLAN.md
  - .planning/phases/02-notebook-prototype-brief-phase-1/02-07-SUMMARY.md
  - .planning/phases/02-notebook-prototype-brief-phase-1/02-08-PLAN.md
  - .planning/phases/02-notebook-prototype-brief-phase-1/02-08-SUMMARY.md
  - .planning/phases/02-notebook-prototype-brief-phase-1/02-09-PLAN.md
  - .planning/phases/02-notebook-prototype-brief-phase-1/02-09-SUMMARY.md
  - .planning/phases/02-notebook-prototype-brief-phase-1/02-10-PLAN.md
  - .planning/phases/02-notebook-prototype-brief-phase-1/02-10-SUMMARY.md
  - .planning/phases/02-notebook-prototype-brief-phase-1/02-11-PLAN.md
  - .planning/phases/02-notebook-prototype-brief-phase-1/02-11-SUMMARY.md
  - .planning/phases/02-notebook-prototype-brief-phase-1/02-12-PLAN.md
  - .planning/phases/02-notebook-prototype-brief-phase-1/02-12-SUMMARY.md
  - .planning/phases/02-notebook-prototype-brief-phase-1/02-13-PLAN.md
  - .planning/phases/02-notebook-prototype-brief-phase-1/02-13-SUMMARY.md
  - .planning/phases/02-notebook-prototype-brief-phase-1/02-14-PLAN.md
  - .planning/phases/02-notebook-prototype-brief-phase-1/02-14-SUMMARY.md
  - .planning/phases/02-notebook-prototype-brief-phase-1/02-15-PLAN.md
  - .planning/phases/02-notebook-prototype-brief-phase-1/02-15-SUMMARY.md
  - .planning/phases/02-notebook-prototype-brief-phase-1/02-FUD-SUMMARY.md
  - docs/DECISIONS.md
  - docs/PROTOTYPE.md
  - methodology/gli-v1.0.toml
  - methodology/gli-v1.0.toml.sha256
  - research/phase1/build_prototype_doc.py
  - research/phase1/freeze.py
  - research/phase1/goldens.py
  - research/phase1/liqindex/compare.py
  - research/phase1/liqindex/modes.py
  - research/phase1/liqindex/pipeline.py
  - research/phase1/liqindex/stages.py
  - research/phase1/liqio/methodology_file.py
  - research/phase1/preregistered.toml
  - tests/golden/gli-v1.0/manifest.json
  - tests/oracle/plain_oracle.py
  - tests/oracle/synthetic_inputs.py
covered_digest: "v4:sha256:e5d6bac7e699113b44a5589710e313148a6c9c3f378009c82ba6ff47cdd1def1"
behavior_unverified: 0
overrides_applied: 0
---

# Phase 2: Notebook prototype (brief phase 1) Verification Report

**Phase Goal:** The owner can see how GLI v1.0 actually behaves on real data from 2014, and the formula is frozen as a hashed methodology file pinned by golden files, before any returns data is touched.
**Verified:** 2026-11-18
**Status:** passed
**Re-verification:** No, initial verification (no earlier VERIFICATION.md existed)
**Tree verified:** branch `claude/admiring-meitner-yupx2k`, commit 1f1b897.

Starting hypothesis was that the tasks were complete and the goal missed. Every claim below was checked against the files, the git history or a command run in this session. Nothing rests on SUMMARY.md.

## Goal Achievement

### Observable Truths (ROADMAP success criteria, the contract)

| # | Truth | Status | Evidence |
|---|-------|--------|----------|
| 1 | Exit test: methodology file `GLI v1.0` is frozen, stored with its hash, and golden files are committed | VERIFIED | `sha256sum` of `methodology/gli-v1.0.toml` = `829b5693...800f8c`; equals `methodology/gli-v1.0.toml.sha256` and `tests/golden/gli-v1.0/methodology.toml`. `research/phase1/preregistered.toml` = `67972ef4...c9671`, equals its `.sha256`. Loader run by me on a copy with `min_periods` 119 and the original hash file: `ValueError: methodology hash mismatch`. The original loads. All 16 files in `tests/golden/gli-v1.0/manifest.json` match their recorded SHA-256; the only unlisted file is the manifest itself. |
| 2 | GLI v1.0 computed on real inputs from 2014 (inputs from Jan 2003, first print Jan 2014); the variants the report names (robust z, plain z, percentile, window, growth) are compared; every reported number comes from a notebook cell actually run | VERIFIED | Real golden has 285 monthly rows from 2003-01, 153 official prints 2014-01 to 2026-09. `docs/PROTOTYPE.md` "Variants" table lists norm_robust_z / norm_plain_z / norm_percentile, window_120 / window_expanding, growth_blend / growth_6m / growth_12m / growth_3m, each marked reported, not adopted. Notebook re-execution slow tests passed (6 passed, 10 min 42 s). PROTOTYPE.md equals a fresh in-memory render of `build_prototype_doc.render()` (561 lines, byte equal); every number carries a `<!-- cell:... -->` marker. |
| 3 | Band frequencies (with bootstrap intervals), pillar correlations and the 2020 distortion measured and reported; "far from 16/15/38/15/16" defined quantitatively before the first look; G2 trigger conditions stated met or not met | VERIFIED | `preregistered.toml` defines `band_trigger` (total-variation distance, phase-randomised surrogate null, 2000 surrogates, seed 20261117, met iff Monte Carlo p <= 0.05) and a calibration. Committed `e855fbb` (2026-11-17 20:39:39), a strict ancestor of the first commits of `liqindex` (e7e52fd), `methodology` (9226fab), `tests/golden` (0bac750) and notebooks/results (4a37c67). Results: band trigger met (p=0.0025, N=153), correlation trigger not met (r(z1,z2)=0.737 vs line 0.80, interval 0.156 to 0.890). PROTOTYPE sections "Band frequencies" (with b6/b12/b24 bootstrap intervals), "Pillar correlations", "The 2020 distortion", "G2 trigger verdict" exist. The band proposal (empirical percentiles) is recorded as a proposal and was not applied (`methodology` bands still 16/31/69/84; K68 (3)). |
| 4 | Formula implemented once, driven by the methodology file; changing a parameter changes the hash and happens only through G2; golden files (real and hand-checkable synthetic tiers) are language-neutral CSV/JSON and reproduce from the frozen file within stated tolerance | VERIFIED | `research/phase1/liqindex/` (1327 lines) holds no method constants outside docstrings (grep for 120, 0.4/0.35/0.25, 3.0, 1.4826, 16/31/69/84 hits only docstrings). Diagnostics and variants call `stages.stage_one`/`stage_two`. I ran `pipeline.compute_monthly` on `tests/golden/gli-v1.0/real/inputs.csv`: 154 scored rows (153 prints plus warm-up 2013-12), max abs difference to `expected_monthly.csv` score = 0.0. Mutating window 120 to 96 changed the latest score 29.671 to 38.316; weights 40/35/25 to 45/35/20 changed it to 29.62. `freeze.py --check`: `0 difference(s)`. Goldens are CSV/JSON; tolerances rel 1e-9, abs 1e-12 in the manifest. |
| 5 | No returns or price series loaded anywhere in this phase; freeze happens before Phase 3 can see returns | VERIFIED | The 17 series_ids in the real and synthetic goldens are the twelve formula inputs (seven H.10 FX legs and ten level series, no equity or price-return series); `research/phase1/inputs/*.csv` contains only the same input names, ECB reference-rate FX, DTWEXBGS and PBOC/BIS cross-checks. Grep for equity names in inputs/results/goldens/methodology/liqindex/liqio/notebooks: no hits. Guard tests (`test_guards_phase1.py`: `test_no_returns_or_price_series_in_the_new_trees`) pass. Freeze (methodology, goldens) precedes any phase 3 work by construction: `src/gli` does not exist. |

**Score:** 5/5 truths verified, 0 present but behaviour-unverified.

### Requested spot-checks (1 to 9 of the run context)

| # | Check | Status | Evidence |
|---|-------|--------|----------|
| 1 | Hashes and loader | VERIFIED | See truth 1. Both hash values equal the ones given. |
| 2 | Golden tiers replay; `freeze.py --check` 0 differences; oracle independent | VERIFIED | `check: 0 difference(s)`. `tests/oracle/plain_oracle.py` imports only `csv, math, statistics, tomllib, decimal`; `synthetic_inputs.py` only `datetime, math, random`. Grep for `oracle` in `liqindex/` and `liqio/`: no hits. The formula does not import the oracle and the oracle does not import the formula. Oracle agreement tests pass in the fast suite. |
| 3 | PROTOTYPE.md equals a fresh render and matches results files | VERIFIED | Byte equal to `render()`. Figures I recomputed independently from `tests/golden/gli-v1.0/real/expected_monthly.csv` with the standard library: 153 prints; band shares Crunch 0.3595, Tightening 0.2418, Neutral 0.2614, Expanding 0.0196, Abundant 0.1176 (match `01_history.json` and the document); latest 2026-09 score 29.67, Tightening; r(z1,z2)=0.7373, r(z1,z3)=0.4251. From results JSON: band trigger met / correlation trigger not met; effective weights mean 0.510/0.384/0.106 (doc: 0.510/0.384/0.106); flash 129 prints, same band 75.97% (doc 76.0%), nowcast 561, 75.2%; flash MAE 4.46; weight-sensitive 33 of 153 (21.6%). |
| 4 | Ordering: formula frozen before returns data touched | VERIFIED | No returns series exist (truth 5). `test_prereg_order.py` passes; I confirmed by `git merge-base --is-ancestor` that `e855fbb` precedes the first commit of each guarded root. `research/phase1/inputs` first commit d17955d (20:41, a parallel-wave commit) is not a descendant of e855fbb but is outside the guarded roots and holds no formula output. |
| 5 | No src/gli, no gli package (K36); no forbidden dollar-index names (D8); no secrets | VERIFIED | `test ! -d src/gli` true, no directory named `gli` anywhere outside `.git`. `DXY`/`USDX` occur only in phase 0 artefacts (ICE rulebook URL and fixtures, `probe_fallbacks.py`, SOURCES.md URL table) and the design report, none in phase 2 trees; the guard test for the phase 2 text roots passes. `scrub_check.py`: 965 files scanned, 0 hits (the 1835 ALLOWED lines are hash-pinned, reasoned allowlist entries for publisher page identifiers); `--tokens-only docs .planning/phases/02-... research/phase1/followup`: 53 files, 0 hits. |
| 6 | Goldens use publisher values per K37 | VERIFIED | No `RRPONTSYD`, `ECBASSETSW` or `JPNASSETS` in `tests/golden` data files or `research/phase1/inputs`; they appear only in `methodology.toml` source strings and the manifest note saying they are replaced by the NY Fed, ECB and BOJ values. |
| 7 | 02-FUD changed nothing frozen | VERIFIED | `git diff ba9c43f HEAD --stat -- methodology research/phase1/preregistered.toml research/phase1/liqindex research/phase1/inputs research/phase1/results research/phase1/notebooks tests/golden tests/oracle docs/PROTOTYPE.md` prints nothing. The only edited non-new files since ba9c43f are `02-15-SUMMARY.md` and `research/phase1/tests/test_decisions_phase2.py` (diff read: it moves the "last row is open" assertion to K66 and adds an assertion that K67 to K69 record the owner's answers; no weakening). |
| 8 | Request count under the cap of 300 | VERIFIED | `kind == "call"` records: 143 in `research/phase1/evidence`, 42 call plus 1 `not_run` (counted as 43 in the test) in `followup/evidence`; 186 <= 300. The test asserts per-family limits and the total. |
| 9 | DECISIONS K1 to K40 byte-identical; K41 to K69 consecutive | VERIFIED | Text above the Phase 2 results heading, normalised to one trailing newline, hashes to `fdafcfff...e103ed618` (the pinned value) and equals `git show 60819fb:docs/DECISIONS.md` byte for byte. Rows after the heading are K41 through K69 with no gaps. |

### Test and command evidence (run here)

| Command | Result |
|---------|--------|
| `uv run --group research pytest -m "not slow" -q` | 1034 passed, 6 deselected (67 s) |
| `uv run --group research pytest -m slow -q` | 6 passed, 1034 deselected (10 min 42 s) |
| `scrub_check.py` (full) | 965 files, 0 hits |
| `scrub_check.py --tokens-only docs .planning/phases/02-... research/phase1/followup` | 53 files, 0 hits |
| `freeze.py --check` | `0 difference(s)` |
| `render_call_log.py --check` | exit 0 |
| `python -m compileall research/phase0 research/phase1` | ok |
| `test ! -d src/gli` | true |
| Independent replay of the real tier through `pipeline.compute_monthly` | max abs difference 0.0 on 154 scored rows |
| Debt-marker scan (`TBD`, `FIXME`, `XXX`, `TODO`, `HACK`) over phase files | one `"XXX"` string literal in a schema-negative test, not a marker; no others |

### Required Artifacts

| Artifact | Expected | Status | Details |
|----------|----------|--------|---------|
| `methodology/gli-v1.0.toml` and `.sha256` | frozen methodology with hash | VERIFIED | Exists, hash matches, loader refuses a changed copy, `.gitattributes` marks it `-text` |
| `research/phase1/preregistered.toml` and `.sha256` | rules committed first | VERIFIED | One commit, precedes guarded roots |
| `research/phase1/liqindex/` | one formula implementation | VERIFIED | Substantive (stages, pipeline, modes, compare), wired to freeze, goldens, notebooks, diagnostics, variants |
| `research/phase1/liqio/methodology_file.py` | loader with hash check | VERIFIED | Refusal exercised by me and by `test_methodology_hash.py` |
| `tests/oracle/plain_oracle.py`, `synthetic_inputs.py` | independent oracle | VERIFIED | Standard library only, no shared code with the formula |
| `tests/golden/gli-v1.0/` hand, synthetic, real tiers plus cases and manifest | goldens | VERIFIED | Hashes match the manifest, replay exact |
| `research/phase1/results/*.json` (5 files) and notebooks (5, executed) | results from run cells | VERIFIED | Re-executed offline by the slow tests |
| `docs/PROTOTYPE.md` | generated owner document | VERIFIED | Byte equal to a fresh render |
| `docs/DECISIONS.md` K41 to K69 | records, open owner items marked open | VERIFIED | Open items remain marked `Open (owner, ...)` in K69; K67 and K68 are recorded as the owner's answers |

### Key Links

| From | To | Via | Status |
|------|----|-----|--------|
| methodology file | formula | `load_methodology` (hash check, then parse) then `compute_monthly(obs, params, ...)` | WIRED (mutating window or weights changes output) |
| methodology file | oracle | `tomllib` read in `plain_oracle.py` | WIRED |
| goldens | formula | `freeze.py --check` replays every tier from the stored file | WIRED, 0 differences |
| results JSON | PROTOTYPE.md | `build_prototype_doc.py` template fields with cell markers | WIRED, byte-equal render |
| pre-registered file | notebooks | first code cell prints its hash; `test_prereg_order.py` | WIRED |

### Data-Flow Trace (Level 4)

| Artifact | Data | Source | Real data | Status |
|----------|------|--------|-----------|--------|
| `01_history.json` band shares | score, band | `compute_monthly` on `research/phase1/inputs` (recorded publisher fixtures) | Yes; equals my stdlib recomputation from the golden CSV | FLOWING |
| `PROTOTYPE.md` figures | results JSON | template render | Yes | FLOWING |
| Real golden tier | 17 series | recorded publisher fixtures with sidecars and evidence jsonl | Yes | FLOWING |

### Requirements Coverage

| Requirement | Claimed by plans | Description | Status | Evidence |
|-------------|------------------|-------------|--------|----------|
| RI-1 | 02-05, 02-06, 02-10, 02-13 | GLI v1.0 implemented once, driven by a versioned methodology file stored with its hash | SATISFIED | Truths 1 and 4; loader refuses a changed file; no constants in `liqindex`; one implementation reused by modes, diagnostics, variants |
| RI-2 | 02-07, 02-08, 02-10, 02-13 | Golden input and output files pin the formula, language-neutral CSV or JSON | SATISFIED | Truths 1 and 4; hand, synthetic, real tiers and cases; manifest hashes; replay 0 differences |

Both IDs are mapped to Phase 2 in ROADMAP.md and REQUIREMENTS.md and appear in no other phase. No orphaned requirements: no other ID maps to Phase 2.

### Anti-Patterns Found

None blocking. No debt markers, no stubbed formula pieces, no returns data. No `advisory` items (initial verification).

### Behavioral Spot-Checks

Causality, cleanup and ordering invariants (window ends at t, no look-ahead, mode carry rules) are covered by `test_causality.py`, `test_stages.py` and `test_modes.py`, all passing in the fast suite, and by exact replay of the golden tiers. No truth was left present-but-behaviour-unverified.

### Probe Execution

The phase declares no `probe-*.sh` scripts. Step 7c: not applicable.

### Deferred Items

None. The band-edge proposal, Japan M2 and PBOC choices are owner decisions recorded in K67 and K68, not deferred gaps.

## Warnings (known limits, not blockers)

1. Agreement between formula and oracle cannot reveal a misreading of the specification shared by every reader, and the oracle's author also wrote the hand derivations, so the hand tier is not an independent human check.
2. Only Python 3.13 and one machine were used; the 3.14 image build is Phase 5/deployment territory.
3. The flash and nowcast misses in 2020-03 were not investigated (stated as such in PROTOTYPE.md).
4. The legacy level check was not run (D-11).
5. Several tests had no true RED-first run; the SUMMARY files say which. I did not treat that as a failure because the tests pass and the mutation checks above show they bite.
6. `methodology/gli-v1.0.toml` header comments still call K26 an open owner item. K68 (4) later decided K26 at G2. The file is frozen byte for byte, so the comment cannot be corrected without a hash change; K67 and K68 are the record. Informational only.
7. `inputs` first commit is on a parallel wave branch and is not a git descendant of the pre-registration commit. It is not a guarded root and holds no index output, but the order test does not cover it.

## Bookkeeping for the orchestrator (not code gaps, not modified by me)

- `.planning/REQUIREMENTS.md` still shows RI-1 and RI-2 as unchecked and "Pending" in the traceability table, and `.planning/ROADMAP.md` shows 02-15 unchecked ("14/15 plans") and does not list 02-03b or 02-FUD. These should be updated when the phase is closed.
- Open owner items (K24, K27, K30, China M2 single source, K35, others in K69) are open on purpose and are not counted as gaps. I found no place where an agent decided an owner item: K67 and K68 are the only "Decided" rows after K41, are recorded as the owner's replies of 2026-11-18, and the rows before K67 are enforced by test to contain no "Decided" entries.

## Human Verification Required

None outstanding for this phase. Gate G2 was answered by the owner on 2026-11-18 (approve-with-answers, K67 to K69). I could not check the owner's reply itself, only that it is recorded verbatim in `docs/DECISIONS.md` and in `02-15-SUMMARY.md` as the run context states.

## Gaps Summary

No gaps. The frozen methodology file, its hash, the loader refusal, the three golden tiers, the independent oracle, the real-data history, the pre-registered triggers and the generated owner document all exist, are wired, and reproduce under commands run in this session. The ordering constraint (rules and formula frozen before any returns data) holds by git ancestry and by the absence of any returns series.

---

_Verified: 2026-11-18_
_Verifier: Claude (gsd-verifier)_
