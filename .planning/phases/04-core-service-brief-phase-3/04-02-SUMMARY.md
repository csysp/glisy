---
phase: 04-core-service-brief-phase-3
plan: 02
subsystem: service-decisions-guards
tags: [service, decisions, lint, guards, naming, d-05, d-06]

requires:
  - phase: 04-core-service-brief-phase-3
    provides: plan 04-01 scaffold (src/gli, D-05 lock change, six amended frozen guards, tests/service)
provides:
  - docs/DECISIONS.md Phase 4 heading with rows K113 to K121 (K1 to K112 byte-identical, hash-pinned)
  - Phase 3 DECISIONS lint that stops at the Phase 4 heading
  - Phase 4 DECISIONS lint (tests/service/test_svc_decisions.py) with planted-text teeth
  - service-tree guards (tests/service/test_svc_guards.py): naming, one gli package, import direction, unique basenames, layout
affects: [04-16 continues DECISIONS rows from K122, every later plan that cites src/gli in a row]

actuals:
  tokens: 14000   # chars/4 over the realized diff (about 56k characters)
  tasks: 3
  commits: 3
plan_head_before: a8a9e06514c78541d9ed0741b074e88526d0e549
plan_head_after: 413bbd1 (the SUMMARY commit follows it)

key-files:
  created:
    - tests/service/test_svc_decisions.py
    - tests/service/test_svc_guards.py
  modified:
    - docs/DECISIONS.md
    - research/phase2/tests/test_decisions_phase3.py

key-decisions:
  - "Owner answers D-01 to D-09 recorded as K113 (a record, not a decision); package, dependencies and each of the six guard amendments recorded as K114 to K120; lint scope as K121"
  - "Phase 4 lint accepts evidence only under the listed roots plus pyproject.toml, uv.lock and docs/SOURCES.md"

requirements-completed: [RQ-1]

duration: 25min
completed: 2026-11-24
status: complete
---

# Phase 04 Plan 02: DECISIONS rows, Phase 4 lint and service guards Summary

**Rows K113 to K121 under a new Phase 4 heading (K1 to K112 hash-pinned), the Phase 3 lint cut at that heading, a Phase 4 lint with teeth, and six guards that keep the service trees clean of forbidden names, a second gli package, research imports and duplicate test basenames.**

## Accomplishments

- `docs/DECISIONS.md`: heading `## 2026-11-24 — GSD Phase 4 (brief phase 3) core service` after K112, then K113 (owner answers D-01 to D-09 as a Record), K114 (gli 0.1.0, `uv_build`, the five D-05 runtime dependencies, the four packages the lock gained), K115 to K120 (one row per amended frozen guard, in the plan's order, each saying what it asserted before, the minimal change and the intent kept), K121 (lint scope change and the new guards). No K122 row; plan 04-16 continues from there.
- `research/phase2/tests/test_decisions_phase3.py`: `NEXT_SECTION` plus a `_split` that cuts the block at the Phase 4 heading, a docstring sentence, and one planted test showing a K113 row under the Phase 4 heading is not read. No existing test changed.
- `tests/service/test_svc_decisions.py`: `HEADING`, `G3_HEADING`, `FIRST_NEW_ROW = 113`, `ABOVE_HEADING_SHA256` (pins the file as it stood after K112), `EVIDENCE_PATH`, `OPEN_PREFIX`, `RECORD_PREFIX`, `find_row_problems`, real-file tests (heading once after G3, hash, rows pass, K113 names D-01..D-09, `test_scaffold_rows_record_each_guard_change`) and planted-text tests for every finding kind. Legacy levels are read from the diagnostics JSON, not typed.
- `tests/service/test_svc_guards.py`: `find_forbidden_names_service`, `find_second_gli_package`, `find_research_imports_in_service` (AST walk; forbidden names are the plan's list plus every module stem and package directory found under the research roots and `tests/oracle`), `find_gli_imports_in_research`, `find_duplicate_basenames_all`, `find_service_layout_problems`; 29 tests including planted-file teeth.

## Verification (run in this worktree, scoped)

| Check | Result |
|-------|--------|
| `pytest tests/service/test_svc_decisions.py research/phase2/tests/test_decisions_phase3.py research/phase0/tests/test_decisions_md.py research/phase1/tests/test_decisions_phase2.py -q` (Task 1 command) | 84 passed |
| `pytest tests/service/test_svc_decisions.py research/phase2/tests/test_decisions_phase3.py -q` (Task 2 command) | 60 passed |
| `pytest tests/service/test_svc_guards.py -q` (Task 3 command) | 29 passed (needs 12 or more) |
| `pytest tests/service` plus the eight research test files that read DECISIONS.md or were amended in 04-01, `-m "not slow"` | 187 passed, 1 skipped (the canary test) |
| prefix check of `docs/DECISIONS.md` against `git show HEAD:docs/DECISIONS.md` at the time of Task 1 | `prefix ok` |
| `grep -c '^| K121 |'` / `'^| K122 |'` | 1 / 0 |
| `scrub_check.py --tokens-only` on `docs/DECISIONS.md` and the three test files | 4 files scanned, 0 hits |

Teeth, run rather than argued: the original Phase 3 lint file (from `git show HEAD:`) copied beside the tests and run against the new DECISIONS.md fails 2 tests (`test_the_real_rows_pass_every_row_check`, `test_the_last_row_lists_the_owner_items_still_open`), which is what the scoping fixes. Each of the six service guards, replaced by a function returning `[]`, makes its planted tests fail (5, 1, 7, 1, 1 and 1 failures for naming, second package, research imports, gli imports, basenames and layout).

## Deviations from Plan

**1. [Order] Task 3 was committed before Task 2.** K121 cites `tests/service/test_svc_guards.py`, and the Phase 4 lint requires every cited path to exist, so committing the Task 2 rows first would have left a red commit. The guards file went in first (`7c6fc70`), then the rows (`413bbd1`). Content of each task is as planned.

**2. [Scope] The whole fast suite and the whole-tree scrub were not run**, as the wave instructions say; the orchestrator runs them after the merge. Only the scoped commands above were run. Task 3's second `<automated>` command (`pytest -q -m "not slow"`) therefore remains for the orchestrator.

**3. [TDD] Task 3 red-first by mutation, not by a failing first run.** The guards and their tests were written together; red was shown afterwards by stubbing each guard to return `[]` (above). Task 1 red-first was shown by running the old Phase 3 lint against the new file.

No Rule 1 to 4 fixes were needed.

### Notes

- The plan's pinned hash covers the whole file as committed at base `a8a9e06`, normalised to one trailing newline: `c4bc8dce89343f99000b216c5079b0ef06ce04e2430f571be8bc24d0d93dc628` (the plan said to compute it, not to take a value from the plan text).
- K113 records answers as stated in 04-CONTEXT.md; no owner item was decided and no `Open (owner, ...)` row was added (none belongs to this plan).
- The plan-start ledger under `.git/worktrees/.../` could not be written (the sandbox refused the command form), so `plan_head_before` is the base commit named in the dispatch. `git log a8a9e06..HEAD` shows the three task commits above.
- Not verified: behaviour on Python 3.14 or on other machines; only the 3.13.18 environment here.

## Known Stubs

None.

## Threat Flags

None. T-4-04 (K1 to K112 pinned by `ABOVE_HEADING_SHA256`), T-4-05 (owner answers use the Record prefix, "Decided (owner" is rejected), T-4-06 (AST import guards both ways) and T-4-07 (naming guard) are mitigated and each has planted-text tests. T-4-SC: nothing was installed and the lock is unchanged.

## Self-Check: PASSED

Files exist: `tests/service/test_svc_decisions.py`, `tests/service/test_svc_guards.py`. Commits `f68330c`, `7c6fc70`, `413bbd1` are ancestors of HEAD. STATE.md, ROADMAP.md and frozen paths untouched; nothing pushed.
