---
phase: 02-notebook-prototype-brief-phase-1
plan: 14
subsystem: research-results-document
tags: [research, results-document, g2, owner-facing]
status: complete

requires:
  - phase: 02-notebook-prototype-brief-phase-1
    provides: plans 02-09 to 02-12 results files (calibration, 01_history, 02_variants, 03_diagnostics, 04_modes), census files, sources_and_modifications.md, preregistered.toml, methodology file and stored hashes
provides:
  - research/phase1/build_prototype_doc.py (render, main; standard library only)
  - research/phase1/prototype_template.md (the document template; no typed result number)
  - docs/PROTOTYPE.md (the owner's G2 document, generated; 15 level-2 sections)
  - research/phase1/tests/test_prototype_doc.py (26 tests, V-22)
affects: [02-15]

actuals:
  tokens: 21400   # chars/4 over the three hand-written files (85,727 characters); the generated docs/PROTOTYPE.md is not counted
  tasks: 2
  commits: 3      # measured: git rev-list --count plan_head_before..plan_head_after; the SUMMARY commit follows and is not counted
plan_head_before: fba79a5f198cee421307fa48718e4e19655dfe96
plan_head_after: 7638630164a6c413f80aaa93770a3d664a2a5a36

tech-stack:
  added: []
  patterns:
    - a template with typed fields rendered from committed results, with a hidden marker after every value naming the cell, census file, pre-registered file or file it came from
    - a document test that renders again and compares byte for byte, plus an ast check that each marker names a cell whose source records that key, plus a scan proving the template prose holds no typed number

key-files:
  created:
    - research/phase1/build_prototype_doc.py
    - research/phase1/prototype_template.md
    - docs/PROTOTYPE.md
    - research/phase1/tests/test_prototype_doc.py
  modified: []

key-decisions:
  - "The document reports and proposes nothing as adopted: a met trigger's response is rendered from the pre-registered g2_response text with the words 'Proposal for the owner, not applied'"
  - "Numbers that no results file holds (the 9,744 synthetic comparison cells) are derived by the builder from a committed file and marked with a file marker, not typed"

requirements-completed: []

duration: about 2 hours
completed: 2026-11-18
---

# Phase 2 Plan 14: G2 results document (docs/PROTOTYPE.md) Summary

The owner's G2 document is generated, not written: `build_prototype_doc.py` renders `prototype_template.md` from the five results files, the two census files, the pre-registered file and the stored hashes; 198 hidden markers name where each value came from, and a test proves the committed `docs/PROTOTYPE.md` equals the render and that every marker names a notebook cell that records that key.

## What was built

**Task 1 (tracer), commit c0d7d65.** The renderer and the "G2 trigger verdict" section. Each trigger is stated as met or not met with N. The band trigger reads "met" (N = 153), and the prescribed response is quoted from the pre-registered `g2_response` as "Proposal for the owner, not applied". The correlation trigger reads "not met" and says no change is proposed. The tracer gate (re-run of the verify end to end) passed before expansion: renderer exit 0 and `test_prototype_doc.py` 14 passed.

**Task 2 (TDD), commits d87068e (RED) and 7638630 (GREEN).** Eleven new tests were written first and failed against the tracer document (9 failed). The full template then made them pass.

The document has the fifteen level-2 sections in the required order: Summary for the owner, What was run, First real history, Band frequencies, Pillar correlations, The 2020 distortion, Variants, Diagnostics, Nowcast, flash and degraded cases, G2 trigger verdict, Assumptions and gaps, Exit test status, Sources and modifications, Owner decisions needed at G2, Appendix: monthly scores. Each result section ends with what it does and does not show. Both SVG charts are embedded; the appendix holds all 154 monthly rows (the 2013-12 warm-up row is marked).

Renderer features beyond the plan's field list, all in the builder docstring: `{{prereg:...}}`, `{{verdict:...}}`, `{{proposal:...}}`, `{{derive:...}}`, named table views (`monthly`, `yearly`, `bands`, `correlations`, `variants`, `distortion`, `episodes`, `effective_weights`, `seasonality`, `steps`, `modes`, `by_monday`, `real_cases`, `checks`), list selection by `name=value`, and extra formats (`pct0`, `comma`, `join`, `len`, `sci2`, `signed2`, `yn`, `.5f`).

## Disclosure list (all nine items are in the document, with evidence)

1. Band trigger MET (distance, 4 of 2000 surrogates, p, N, bands vs expected shares in the band table); proposal (empirical percentiles) shown as for the owner, not applied; calibration passed on the primary rule (5.7% and 4.0% against 9.0%); correlation trigger not met, interval reaches above 0.80.
2. Calibration and first look at real values ran in the same parallel wave; synthetic data only; no pre-registered number changed or tuned (Assumptions and gaps).
3. K38 and K40 are working readings; the variants named (Japan no splice, BIS-spliced China assets, ON RRP operation-day average, fresh-weight share in the mode cases).
4. PBOC 404 (census: 2009 to 2014 Balance Sheet pages dead after two attempts, 73 months from BIS; intermittent 404 then 200 on the 2003 page); China M2 single source; PBOC vs BIS maximum difference 1.235E-6 with six months above tolerance; seam 2005-12 to 2006-01 (robust z 4.03) uninvestigated; definition changes reported, not adjusted.
5. Effective weights, China dominance, seasonality, five-Wednesday ratio, weight sensitivity (diagnostics tables).
6. Flash and nowcast same-band shares (76% and 75%); largest misses in 2020-03 not investigated; error excludes revisions.
7. Formula vs oracle: 9,744 synthetic cells, the first real print, and the three real prints named with their test path; the limit (shared misreading; the oracle's author also wrote the hand derivations) is stated.
8. Legacy level check (101.88, 103.41) not run, with the recorded reason (D-11).
9. K24, K26, K27, K30, K33: each with what it needs from the owner, taken from docs/DECISIONS.md.

## Deviations from Plan

**1. [Rule 2 - Missing critical functionality] Number provenance for items the results files do not hold.**
- **Found during:** Task 2
- **Issue:** the disclosure list asks for "9,744 cells synthetic" and the largest misses in 2020-03; no results file records either. Typing them would break "no hand-typed numbers" (T-2-31).
- **Fix:** `derive:golden_synthetic_cells` (rows times value columns of `tests/golden/gli-v1.0/synthetic/expected_monthly.csv`, marked `<!-- file:... -->`) and `derive:modes_largest` (the record with the largest absolute difference in `04_modes` `mode_errors`, marked with its cell). Both are computed by the builder from committed files.
- **Files modified:** research/phase1/build_prototype_doc.py, research/phase1/prototype_template.md
- **Commit:** 7638630

**2. [Rule 2 - Missing critical functionality] Added a template-number guard.**
- **Found during:** Task 2
- **Issue:** the plan's test list does not stop a number being typed into the template prose, which is the T-2-31 threat.
- **Fix:** `test_the_template_types_no_result_number` scans template prose outside fields, code spans, ids and dates and allows only the method's constants (16/31/69/84, 40/35/25, 45/35/20, 120, 1.4826, 0.80 and a few others); `test_the_typed_number_scan_has_teeth` plants a typed number. The scan caught three typed numbers and a decimal that a year pattern had hidden while I wrote the template; all were turned into fields or code spans.
- **Commit:** d87068e, 7638630

**3. [Rule 3 - Blocking] `{{sources}}` supplies its own heading.** The canonical sources file starts with `## Sources and modifications`, so the template has no separate heading (a second one would duplicate it). No effect on the fifteen-heading requirement.

None of these changes a result, a pre-registered rule or the methodology.

## Things stated as limits, not resolved

- The three real prints (2014-01, 2020-06, 2026-09) agreeing in every column is recorded by `test_real_second_route.py`, not by a results file; the document names the test and renders only the first print's comparison from `01_history`.
- The interpretation sentences are written for the current outcomes (band trigger met, correlation trigger not met, calibration passed on the primary rule). `test_the_prose_assumes_the_verdicts_the_results_hold` fails if a results file ever changes those, so the prose cannot drift silently. The verdict and proposal sentences themselves are rendered from the results, so they follow any change.
- The exit test status section names `methodology/gli-v1.0.toml` with its hash and `tests/golden/gli-v1.0/manifest.json` and says plainly that passing is confirmed by running the exit test at the phase gate (plan 02-15), not by this document. I did not read the manifest (plan 02-13 writes it in the same wave).
- The whole-suite run and the unscoped scrub were not run (same-wave isolation). Run here: `test_prototype_doc.py` and `test_guards_phase1.py` (48 passed), the builder (exit 0, deterministic: the test re-renders and compares), `ruff check` and `ruff format --check` on the two Python files, and `scrub_check.py --tokens-only docs/PROTOTYPE.md` (1 file, 0 hits).

## What the owner must decide (listed in the document, none decided here)

Approve GLI v1.0 as frozen or ask for a change (a new methodology file, full recompute, overlap period); the working readings K38 and K40; K33; the proposal attached to the met band trigger; and K24, K26, K27, K30.

## Known Stubs

None. No placeholder text, empty data source or TODO in the four files.

## Threat Flags

None. The builder reads committed files and writes one markdown file; it opens no network connection and adds no endpoint.

## Verification

- `uv run --group research python -I research/phase1/build_prototype_doc.py`: wrote docs/PROTOTYPE.md (561 lines), no traceback.
- `uv run --group research pytest research/phase1/tests/test_prototype_doc.py research/phase1/tests/test_guards_phase1.py -q`: 48 passed.
- Acceptance greps: level-2 headings 15 (need 15), "modified information" 1, "current vintage" 5, marker lines 60 (198 markers; need 30).
- No forbidden dollar-index name and not the pre-registered `wording_never` phrase in the document (tested); the dollar pillar appears only as "synthetic dollar index".
- STATE.md and ROADMAP.md untouched; nothing pushed.

## Self-Check: PASSED

Files found: research/phase1/build_prototype_doc.py, research/phase1/prototype_template.md, docs/PROTOTYPE.md, research/phase1/tests/test_prototype_doc.py. Commits found in the branch: c0d7d65, d87068e, 7638630.
