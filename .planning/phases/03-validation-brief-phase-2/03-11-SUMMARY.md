---
phase: 03-validation-brief-phase-2
plan: 11
subsystem: research-validation-results-document
tags: [research, results-document, disclaimer, exit-test, d-05, d-09, d-17]
status: complete

requires:
  - phase: 03-validation-brief-phase-2
    provides: results files 01_panel to 05_diagnostics (plans 03-07 to 03-10), hashed protocol and data freeze (03-06), pinned engine and power rules (03-05), builder pattern research/phase1/build_prototype_doc.py
provides:
  - research/phase2/disclaimer.toml - the single disclaimer constant (standing, proposed, in_force = "standing")
  - research/phase2/build_validation_doc.py - template renderer over the results files, the protocol and the disclaimer; --check mode
  - research/phase2/validation_template.md - the 18-section template (no result number typed)
  - docs/VALIDATION.md - the G3 exit-test document, generated, 1545 lines, 105 lines carrying cell markers
  - research/phase2/tests/test_validation_doc.py and test_disclaimer.py - 60 tests including the typed-number guard with teeth and the five disclaimer pins
affects: [03-12]

actuals:
  tokens: 30700   # chars/4 over the five hand-written files (122,667 chars); the generated document (291,761 chars) is excluded
  tasks: 3
  commits: 3      # MEASURED git rev-list --count plan_head_before..plan_head_after (code commits); the SUMMARY commit follows and is not counted
plan_head_before: 2aae859a3822a18ff05f172a378b1385505a7bc1
plan_head_after: 7f3bf33650113875087e0a855e7014d168b2b89c

tech-stack:
  added: []
  patterns:
    - template fields resolved against committed results only; every value followed by a cell or file marker
    - the proposed disclaimer wording computed by power_rules.proposed_wording and written back to one line of disclaimer.toml by the builder
    - appendices write the cell id as five table columns separated by unescaped pipes, so a cell id is greppable

key-files:
  created:
    - research/phase2/disclaimer.toml
    - research/phase2/build_validation_doc.py
    - research/phase2/validation_template.md
    - docs/VALIDATION.md
    - research/phase2/tests/test_validation_doc.py
    - research/phase2/tests/test_disclaimer.py
  modified: []

key-decisions:
  - "The proposed wording labels a stand-in target with the stand-in statement (protocol label plus '(stand-in for the S&P 500, not the S&P 500)'), so no wording the rule produces can name French US as the S&P 500 (D-03)"
  - "Views compute label, survivor and MDC counts from the recorded cells; the recorded label_counts and survivor maps are cross-checked against them by a test instead of being quoted"
  - "No owner item is decided in the document: each is listed as open, for the owner, and in_force stays standing"

requirements-completed: []

duration: about 30 min by the git clock, plus 16 min for the slow suite
completed: 2026-11-19
---

# Phase 3 Plan 11: The G3 validation document and the disclaimer constant Summary

`docs/VALIDATION.md` is now generated from the five executed results files by a template and a builder (every number carries a cell marker, a test proves the committed document equals the render and that the template types no result number), and the disclaimer sits in one file with `standing`, a rule-computed `proposed` (equal to `standing`, because the evidence bar is not met) and `in_force = "standing"`.

## What was built

- **`research/phase2/disclaimer.toml`**: `[disclaimer]` with `standing`, `proposed` and `in_force`. The builder rewrites only the `proposed = ...` line; the G3 change is one edit of `in_force`.
- **`research/phase2/build_validation_doc.py`**: imports `fmt`, `_md_table`, `_dig`, `_FIELD`, `_split_path` and `_marker_for` from the frozen Phase 2 builder (not edited), keeps its own `_Doc` over `research/phase2/results/`. Field kinds: `{{<nb>:<key>.<path>|<fmt>}}`, `{{table:<nb>:<view>}}`, `{{hash:protocol|methodology|freeze}}`, `{{protocol:<key>}}`, `{{disclaimer:standing|proposed|in_force}}`, `{{verdict:evidence_bar}}`, `{{derive:...}}`, `{{sources}}`. 26 table views read only recorded values. `read_disclaimer`, `in_force_text`, `proposed_from_results`, `render`, `main` (with `--check`).
- **`research/phase2/validation_template.md`** and the generated **`docs/VALIDATION.md`**: the 18 level-2 headings of the plan in the plan's order. Plain-language summary first (what was tested, the answer, what it does not show, the wording, the open items), then the design, data, power, every family, sub-samples, the Stambaugh diagnostic, the Bitcoin cross-check, the band variant (descriptive only), the proposed wording, limits, sources (the canonical text) and the owner items.
- **Tests**: 60 tests (40 in `test_validation_doc.py`, 20 in `test_disclaimer.py`, parametrised cases counted).

## What the document says (from the results, nothing retyped)

- Family P (28 cells): no cell significant at the family level in sample, out of sample from 2019 or on the full sample; evidence bar **not met**, threshold not defined (no survivors); the proposal equals the standing sentence by the protocol's rule.
- Families S1 (84 cells) and S2 (672 cells): no survivors on any of the three samples.
- Power is stated plainly: the family-level minimum detectable correlation reaches 0.90 in sample and 0.95 out of sample for the primary family, and 269 of 672 S2 cells in sample reach none on the grid. Labels are "not determined" and "effects at or above X excluded" with X the MDC. The phrase the protocol bans appears nowhere; the summary says explicitly that neither label is evidence that the index and returns are unrelated.
- Every French US table carries the stand-in caption on the line directly above (19 captions); North America is described as nearly collinear with the US; every number is labelled current vintage; the dollar pillar is the synthetic dollar index; neither legacy level is quoted.
- Open items are stated as open, for the owner, and none is decided: the CBBTCUSD cross-check (largest absolute difference 0.0534 against the 0.05 limit in 2015-01 only, correlation and median within tolerance), the unverified Coin Metrics credit and French licence wording (including the page-source head comment about images and code), the evidence-bar threshold reading (oos_alpha divided by survivors, not full Holm), the union split span and the descriptive sample definitions, the current-vintage and constant-weights limits, the Preliminary date and the lag 1 companion, K24, K27, K30, K33, K56, K35, the v1.1 band candidate, and the rule that further targets or predictors are a new amendment.

## What was run and what it showed

| Check | Result |
|-------|--------|
| precondition `pytest research/phase2/tests/test_protocol_order.py -q` | 19 passed before the first commit, 19 passed at the end |
| Task 1 verify: `python -I research/phase2/build_validation_doc.py` and `pytest test_validation_doc.py test_disclaimer.py -q` | wrote 25 lines; 23 passed; re-run end to end after the commit (auto mode tracer gate), same result; logged "Tracer verified end-to-end, expanding" |
| Task 2 verify: builder, then `pytest test_validation_doc.py test_guards_phase3.py -q` | wrote 1545 lines; 68 passed |
| Task 3 verify: `pytest test_disclaimer.py test_validation_doc.py test_protocol_order.py -q` | 79 passed, none skipped |
| `build_validation_doc.py --check` | exit 0 |
| `pytest research/phase1/tests/test_notebooks_reexecute.py -q -m slow -k 03_diagnostics` (K53: the new document does not change the Phase 2 diagnostics results) | 1 passed |
| `uv run --group research pytest -q -m "not slow"` (whole fast suite, run alone in the wave) | 1526 passed, 13 deselected, 123 s |
| `uv run --group research pytest -q -m slow` (whole slow suite) | 13 passed, 1526 deselected, 982 s |
| `python -I research/phase0/scrub_check.py` (whole tree) | 1007 files scanned, 0 hits |
| `python -I research/phase0/scrub_check.py --tokens-only docs/VALIDATION.md` | 1 file, 0 hits |
| `python -I research/phase1/freeze.py --check` and `python -I research/phase2/freeze_returns.py --check` | 0 differences; 2 files identical to a fresh build |
| `ruff check` on the builder and both test files | all checks passed |
| acceptance greps on `docs/VALIDATION.md` | `^## ` 18; `<!-- cell:` 105 lines; `French US is a stand-in ...` 19; `no relationship` (any case) 0; `S2\|` 672 lines; `{{` 0; `in_force = "standing"` 1 in the disclaimer file; the standing sentence in exactly 1 tracked source file; `def in_force_text` 1 |
| `git diff --stat` base..HEAD | only the six planned files, all new; protocol, pinned engine, results, notebooks, inputs, validate, methodology, research/phase1, tests/golden, tests/oracle, docs/PROTOTYPE.md, docs/DECISIONS.md, STATE.md and ROADMAP.md untouched |

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 2 - Missing critical functionality] Stand-in label in the proposed wording**
- **Found during:** Task 1 (behaviour: the proposed wording for a passing French US cell contains the French US label with "stand-in")
- **Issue:** the protocol's label for the target is "French US market return", which does not say it is a stand-in, and D-03 forbids any sentence that lets French US read as the S&P 500.
- **Fix:** `_target_labels` appends " (stand-in for the S&P 500, not the S&P 500)" to the label of every target the protocol marks `stand_in`; other labels are the protocol's, verbatim. `power_rules`, the protocol and the pinned engine are untouched.
- **Consequence to know:** the pre-registered template ends "{target_label} returns" and the protocol labels end in "return", so a filled sentence would read "French US market return (stand-in ...) returns". The wording is pinned by the protocol and was not edited; it only arises if the bar is ever met, which it is not here. Flagged for plan 03-12 and the owner.
- **Files modified:** research/phase2/build_validation_doc.py. **Commit:** b7b7bc9.

**2. [Rule 3 - Blocking] Typed-number guard and the name "S&P 500"**
- **Issue:** the plan says to copy `_typed_numbers` verbatim with `ALLOWED_NUMBERS = {"12", "80", "95"}`, but the template must name "S&P 500" (the stand-in sentence), which reads as the number 500.
- **Fix:** the guard drops the exact name "S&P 500" before scanning (as it already drops "SHA-256"); the allowed set is unchanged and a test proves a planted "0.73" is still found.
- **Files modified:** research/phase2/tests/test_validation_doc.py. **Commit:** 620d361.

### Notes on how the plan's wording was read (not changes of behaviour)

- Grammar additions beyond the plan's list, all inside the new builder: a `{{derive:...}}` field kind (`fam`, `famsum`, `cells_total`, `survivors_all`) so counts and extremes are computed from recorded cells and never typed; a trailing `?` on a format (renders a recorded null as "not defined", needed for the threshold when there are no survivors); a `signed3` format; per-row markers for template-written table rows (the key-number tables).
- `main(argv=None, *, root=None)` takes an optional root so the tests can run the builder and `--check` on planted copies; the command line is unchanged.
- The plan lists `_cell_marker` among the imports; it is not needed and is not imported (the other six helpers are).
- Appendix rows write the cell id as five columns with unescaped pipes (`| S2|french_us|h1|l1|level | ...`, header `Family|Target|Horizon|Lag|Predictor`), so that the acceptance grep `S2|` counts one line per cell and the table keeps one logical column per field. A test checks every table row has the width of its header.
- Per-table markers follow each generated table (the plan's grammar); 105 lines of the document carry cell markers against the acceptance floor of 100, reached by writing the key figures as short lines and key-number tables with one marker group per row.
- The "Sources and modifications" heading comes from `sources_and_modifications.md` itself (the template adds none), so there are 18 level-2 headings, not 19.
- The disclaimer test (a) also checks D-17's sentence against `03-CONTEXT.md` when that file is present (a plain `if`, not a skip).

## Decisions Made

See key-decisions. No pre-registered quantity, protocol key, pinned engine file, result or notebook was touched; the builder only reads them. No owner item is decided; `in_force` stays `"standing"`.

## Items for the orchestrator and plan 03-12 (not decided here)

1. DECISIONS rows (for example the S&P 500 label suffix in the proposed wording, and the owner items above) are plan 03-12's job; none was written here.
2. `research/phase2/notebooks/01_panel.cells.py` and its `.ipynb` contain the capitalised words "No relationship statistic of the index with ..." (a scope sentence, not a claim). The new document contains the banned phrase in no case; if a whole-tree scan for the phrase is case-insensitive it will find the notebook (already noted in plan 03-10's summary).
3. The tracer, Task 2 and Task 3 verify commands were all run exactly as written; the plan's `<automated>` commands use root-relative paths, so the worktree path guard found nothing to halt on.

## Authentication gates

None. No network use.

## Known Stubs

None.

## Threat Flags

None new. T-3-42 (hand-typed numbers) is mitigated by the template-and-results rendering, render-equals-document, `--check`, markers resolving to recording cells and the typed-number guard with teeth; T-3-43 (overclaiming) by the banned phrase absent, labels from the pinned rule, the proposal computed by rule, `in_force` unchanged and the proposes-nothing-as-adopted test; T-3-44 by the legacy levels read from the frozen results file and checked absent, forbidden names built from halves, and the Phase 2 diagnostics slow re-execution passing; T-3-45 by the canonical sources text and the caption above every French US table; T-3-46 by the one-file test with its teeth test and the single `in_force` edit.

## Unverified

- Python 3.14 behaviour (run on the 3.13 dev container only).
- How a Markdown renderer lays out the appendix tables: they are 21-logical-column tables whose first five columns are written without spaces around their pipes. The text parses as intended by the tests' own column counts; no renderer was run.
- The sentence about the French developed-market files (built from MSCI data to 2006 and Bloomberg data from 2007) comes from the research note read when the sources were chosen; it is stated in the document as not re-verified here.
- The plain-language prose has not been read by the owner; it is written to the results as they stand, and a different result would need the prose rewritten (the test `test_the_prose_assumes_the_results_the_files_hold` fails first).

## Self-Check: PASSED

- FOUND: research/phase2/disclaimer.toml, research/phase2/build_validation_doc.py, research/phase2/validation_template.md, docs/VALIDATION.md, research/phase2/tests/test_validation_doc.py, research/phase2/tests/test_disclaimer.py
- FOUND commits b7b7bc9, 620d361 and 7f3bf33 (ancestors of HEAD)
- Nothing pushed; STATE.md, ROADMAP.md, protocol, pinned engine, results, notebooks and frozen paths untouched
