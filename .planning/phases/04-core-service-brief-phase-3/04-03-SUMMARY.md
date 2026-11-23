---
phase: 04-core-service-brief-phase-3
plan: 03
subsystem: decisions
tags: [service, decisions, guard-change, lint, d-22]

requires:
  - phase: 04-core-service-brief-phase-3
    provides: plan 04-01 scaffold (gli rename, five runtime pins, eight edited guard tests)
provides:
  - docs/DECISIONS.md row K95 recording the guard change as one row (D-22, K70 precedent)
  - tests/service/test_svc_decisions_phase4.py, the Phase 4 DECISIONS lint with planted-row teeth
affects: [04-17 (writes rows from K96 and extends this lint), every later Phase 4 DECISIONS row]

plan_head_before: 4b442436f41e1c68dcff7b24d311b5bc03cab780
plan_head_after: 2e26349ed99d6afb2f7d739b8d9a0b2f3c72e721

actuals:
  tokens: 14000
  tasks: 2
  commits: 2

tech-stack:
  added: []
  patterns: [SHA-256 pin of the frozen text above a heading plus a pinned single row line, rows linted by id continuity / three cells / opening marker / existing cited paths]

key-files:
  created: [tests/service/test_svc_decisions_phase4.py]
  modified: [docs/DECISIONS.md]

key-decisions:
  - "K95 records the eight guard edits, the pyproject rename to gli 1.0.0, the five runtime pins, the uv_build backend and the dev group as ONE row (D-22)"
  - "The Phase 4 lint takes the repository root from pytestconfig.rootpath so it does not depend on plan 04-02's conftest"

requirements-completed: [RQ-1]

coverage:
  - id: D1
    description: "docs/DECISIONS.md holds row K95 under the Phase 4 heading, opening 'Guard change (D-22)', naming the eight test ids, pyproject.toml, uv.lock, gli-phase0-research and K70, citing the six edited guard files"
    requirement: RQ-1
    verification:
      - kind: unit
        ref: "tests/service/test_svc_decisions_phase4.py#test_k95_records_the_guard_change"
        status: pass
    human_judgment: false
  - id: D2
    description: "Phase 4 lint pins the text above the heading and the K94 line byte for byte and checks every row from K94 (consecutive ids, three non-empty cells, allowed opening, existing cited path, no Decided, no forbidden name, no legacy level)"
    requirement: RQ-1
    verification:
      - kind: unit
        ref: "tests/service/test_svc_decisions_phase4.py#test_text_above_the_heading_and_the_k94_line_are_byte_identical"
        status: pass
      - kind: unit
        ref: "tests/service/test_svc_decisions_phase4.py#test_the_real_rows_pass_every_row_check"
        status: pass
    human_judgment: false
  - id: D3
    description: "Each lint check fails on a planted row (eighteen planted tests)"
    requirement: RQ-1
    verification:
      - kind: unit
        ref: "tests/service/test_svc_decisions_phase4.py#test_planted_*"
        status: pass
    human_judgment: false

duration: 15min
completed: 2026-11-23
status: complete
---

# Phase 4 Plan 03: Row K95 and the Phase 4 DECISIONS lint Summary

**The scaffold's guard change is recorded as one evidenced row (K95) in `docs/DECISIONS.md`, and a new lint pins everything above the Phase 4 heading and the K94 line by SHA-256 while checking every row from K94, with a planted-row test for each check.**

## Performance

- **Duration:** about 15 min
- **Tasks:** 2 of 2 (Task 1 tracer, Task 2 auto)
- **Files:** 2 (one created, one modified)
- **Commits:** 2 task commits plus this SUMMARY commit

## Accomplishments

- `tests/service/test_svc_decisions_phase4.py`: constants `HEADING`, `ROW`, `FIRST_ROW = 94`, `ALLOWED_OPENINGS`, `PATH_RE`, `FORBIDDEN` (built from halves), `ABOVE_HEADING_SHA256` and `K94_SHA256` (computed from the file before K95 was added), functions `find_row_problems` and `find_frozen_problems`, module fixtures `root` and `text` (from `pytestconfig.rootpath`, no dependency on 04-02's conftest). Legacy levels are read from `research/phase1/results/03_diagnostics.json`, never typed.
- Row K95 appended under the Phase 4 table: names each of the eight Section 6 test ids with its minimal edit, the rename of `pyproject.toml` from `gli-phase0-research` to `gli` 1.0.0, `uv_build`, the five exact pins, the `dev` group, the unchanged eleven-pin research group, the regenerated `uv.lock`, the lock-diff test as the replacement for a human install checkpoint (D-21, K48), and K70 as precedent. Reason cites the six edited guard files, `pyproject.toml`, `uv.lock` and the 04-01 SUMMARY.
- The lint was first run on K94 alone (six passed, only the K95 test red), then K95 was added (green).
- Eighteen `test_planted_*` tests (26 tests in the file): good rows, missing heading, repeated heading, id gap, first row not K94, two-cell row, missing closing bar, empty cell, missing path, row with no path, `Decided` opening, unknown opening, open marker not first, both forbidden names, a planted legacy level (and near-misses that must pass), an edited byte above the heading, an edited K94 line, a missing or duplicated K94 line.

## Verify results

| Command | Result |
|---------|--------|
| `uv run --group research pytest tests/service/test_svc_decisions_phase4.py research/phase2/tests/test_decisions_phase3.py research/phase1/tests/test_decisions_phase2.py research/phase0/tests/test_decisions_md.py -q` | `82 passed in 0.21s` |
| `uv run --group research pytest tests/service/test_svc_decisions_phase4.py -q` | `26 passed in 0.08s` |
| `uv run --group research python -I research/phase0/scrub_check.py --tokens-only docs` | `scrub check: 7 files scanned, 0 hits`, exit 0 |
| `uv run --group research pytest research/phase0/tests/test_naming.py research/phase1/tests/test_guards_phase1.py research/phase2/tests/test_guards_phase3.py research/phase1/tests/test_formula_tracer.py research/phase1/tests/test_lock_diff.py -q` | `63 passed` (new test file does not trip the K36 or naming guards) |
| `uv run --group research ruff check tests/service/test_svc_decisions_phase4.py` | `All checks passed!` |

Acceptance criteria run: `grep -c '^| K95 |'` 1, `grep -c '^| K94 |'` 1, `grep -c ABOVE_HEADING_SHA256` 3 (at least 2), `grep -c test_k95_records_the_guard_change` 1, `grep -c 'def test_planted'` 18 (at least 8). Tracer gate: the tracer verify command was green, so expansion proceeded.

## Task Commits

1. Task 1 (tracer): `25e265a` docs(04-03): record the guard change as K95 and add the Phase 4 DECISIONS lint
2. Task 2: `2e26349` test(04-03): planted-row teeth for every Phase 4 DECISIONS lint check

## Deviations from Plan

None - plan executed exactly as written.

Notes (not deviations): the plan said row K95 names "the eight test ids". Section 6 lists two tests with the same function name `test_no_service_package_directory` (in different files), so K95 names seven distinct function names and disambiguates the pair by file path. K95 also records the two renames made by plan 04-01 (`test_no_src_gli_and_no_module_named_gli` to `test_no_module_named_gli_in_the_research_roots`, and `test_pyproject_keeps_runtime_dependencies_empty` to `test_pyproject_runtime_dependencies_are_the_five_pins`) and that the test in `test_naming.py` was removed outright (its only assertion was the `src/gli` absence), which is how it was actually edited. K94 and every row above it are byte-identical (pinned by the lint).

## Known Stubs

None.

## Threat Flags

None. No new endpoint, auth path, file-access surface or package; a DECISIONS row and a test only. T-4-07 mitigated by the two digests; T-4-08 mitigated by the `Decided` and allowed-opening checks.

## Notes for downstream plans

- Plan 04-17 writes rows from K96 under the same table and extends this file with topic checks. The lint already requires each new row to open with `**Record`, `**Guard change`, `**Deviation`, `**Finding`, `**Disclosure` or `**Open (owner, G4)`, to have three non-empty cells with no literal ` | `, and to cite at least one existing repository path in the Reason cell (bare paths such as `research/phase0/` are accepted).
- `tests/service/` has no `conftest.py` from this plan; the test uses `pytestconfig.rootpath`. `tests/service` is not yet in pytest `testpaths` (plan 04-02 owns that); the file runs when named explicitly.

## Self-Check: PASSED

- `tests/service/test_svc_decisions_phase4.py` and `docs/DECISIONS.md` exist; commits `25e265a` and `2e26349` are ancestors of HEAD; `git rev-list --count 4b44243..HEAD` before this SUMMARY commit = 2.
