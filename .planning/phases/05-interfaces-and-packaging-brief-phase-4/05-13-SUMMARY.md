---
phase: 05-interfaces-and-packaging-brief-phase-4
plan: 13
subsystem: cli
tags: [cli, verbs, exit-codes, three-surface-contract, dead-man, d-06]
status: complete

requires:
  - phase: 05-interfaces-and-packaging-brief-phase-4
    provides: "plan 05-10 request models and the eight-operation registry; plan 05-12 readops.status(deadman_days=...)"
provides:
  - "gli history, components, explain, recompute and methodology, generated from the operations registry (gli.opscli)"
  - "cli.EXIT_NO_PRINT = 3 and uniform CLI exit codes taken from errors.EXIT_CODE"
  - "GLI_DEADMAN_DAYS honoured by gli status, GET /v1/freshness and gli_status alike"
  - "eight-operation three-surface contract test (CLI, REST, MCP Streamable HTTP, both protocol eras)"
affects: [05-14 (serve and mcp verbs; VERBS gains two more entries and the phase-gate list follows), 05-16 (DECISIONS rows: phase-gate verb list, test_svc_cli VERB_NAMES)]

actuals:
  tokens: 26000
  tasks: 3
  commits: 4

commits: 4
plan_head_before: a5aa5ad99491a0434f7ce26cf61a8f5327ded3be
plan_head_after: 71ba11e303fd46bbd741c09e96a17d0650afed0e

tech-stack:
  added: []
  patterns:
    - "CLI verb flags derived from the request-model fields; one validation path (Ops.call)"
    - "one table of (operation, CLI argv, REST params or body, MCP arguments) cases for the contract test"

key-files:
  created:
    - src/gli/opscli.py
    - tests/service/test_svc_ops_cli.py
  modified:
    - src/gli/cli.py
    - src/gli/operations.py
    - tests/service/test_svc_phase_gate.py
    - tests/service/test_svc_contract_surfaces.py
    - tests/service/test_svc_cli.py

key-decisions:
  - "Flags come from the request-model fields (alias or field name, underscores to hyphens); argparse does no value validation, so a bad value is a bad_request ErrorBody naming the field (exit 64) exactly as on REST and MCP"
  - "list[float] weights is one comma-separated flag; items are passed as strings and the request model coerces them, so a non-number is reported as field weights.0 and never echoed"
  - "Errors with --json print the ErrorBody JSON on stdout; without --json a fixed message goes to stderr as 'gli: <message> (<fields>)'; exit codes come from errors.EXIT_CODE (3 no print, 64 bad request, 4 busy, 1 fault)"
  - "A missing store is exit 1 with 'gli: no store at <db>' on stderr and nothing on stdout, with or without --json (same as latest and status)"

requirements-completed: [RA-1]
---

# Phase 5 Plan 13: CLI verbs from the registry, exit code 3, eight-operation contract Summary

The CLI now has twelve verbs: `history`, `components`, `explain`, `recompute` and `methodology` are generated from the same registry and request models as REST and MCP, `--json` prints the same JSON (success and error), and one contract test proves it for all eight operations.

## Accomplishments

- `src/gli/opscli.py` (new): `_verb(name)` returns `(<name>_arguments, <name>_main)`. Arguments: one flag per request-model field, booleans as `store_true`, `list[float]` as one comma-separated string, `default=argparse.SUPPRESS` so only supplied flags reach the payload, help from the field description. Main: settings from `ctx.env`, `--db`, `--methodology` (ConfigError prints the variable-naming message, exit 1); missing store exit 1; `Ops(settings, ctx).call(name, payload)`; success prints `model_dump_json(indent=2)` with `--json` or a short text form ending with the standing line; `GliError` prints the ErrorBody (with `--json`) or a fixed stderr message and exits with `errors.EXIT_CODE[code]`. Imports only argparse, typing, pathlib, pydantic-backed gli modules; no fastapi, uvicorn or mcp.
- `src/gli/cli.py`: `EXIT_NO_PRINT = 3` (K150), docstring exit codes, five new `VERBS` entries `("gli.opscli", name)`.
- `src/gli/operations.py`: `_status` passes `deadman_days=ops.settings.deadman_days`.
- `tests/service/test_svc_ops_cli.py` (new, 48 tests): flags, exit codes 0/1/3/64, JSON-only stdout, text form, `--include-params`, the dead-man threshold on three surfaces.
- `tests/service/test_svc_contract_surfaces.py`: the latest-only test is replaced by one table of 13 read cases (latest x3, history x3, components x2, explain, recompute, status, methodology x2) run on CLI, REST and MCP in both protocol eras, plus a run case on three identical copies, two error cases (no_print_yet, bad_request), registry order/routes/tool-name/verb-name assertions and a digest check on the shared read copy. The earlier named latest cases keep their ids (`latest-no-kind`, `latest-preliminary`, `latest-final`).
- `tests/service/test_svc_phase_gate.py`: `test_the_twelve_verbs_are_the_agreed_ones` (twelve verbs, sorted); the parametrised import check covers the new verbs automatically.

## Evidence (what was run)

All under `uv run --group research`.

- Task 1: `pytest -q tests/service/test_svc_ops_cli.py tests/service/test_svc_phase_gate.py tests/service/test_svc_cli.py` -> `50 passed, 1 skipped in 11.54s`. Acceptance greps: EXIT_NO_PRINT 1, `"history"` 1, twelve-verbs test name 1; `python -c "import sys, gli.cli; assert 'fastapi' not in sys.modules and 'mcp' not in sys.modules"` printed ok. A subprocess test also asserts that `gli.cli` plus `gli.opscli` import none of fastapi, starlette, uvicorn, mcp.
- Task 2 red first: with the behaviour tests written and `_status` unchanged, `pytest -q tests/service/test_svc_ops_cli.py tests/service/test_svc_deadman.py` -> `2 failed, 60 passed`; the failures were `threshold_days` 5.0 on REST and MCP against 7.0 on the CLI for `GLI_DEADMAN_DAYS=7` (and 5.0 against 0.5). After the one-line change: `62 passed in 21.48s`. The other 58 new behaviour tests passed on first run (opscli was written in Task 1).
- Task 3: `pytest -q tests/service/test_svc_contract_surfaces.py tests/service/test_svc_schema_parity.py` -> `53 passed in 21.74s`; the contract file alone: `41 passed in 20.85s` (16 new parametrised/single cases plus the earlier tests; slowest case run: the run-on-three-copies test, 2.77 s). The tests passed on first run; I did not run a mutation on them (the red evidence above shows the equal-JSON comparison does catch surface divergence).
- Whole fast suite (`pytest -q -m "not slow"`, alone in the worktree): `3047 passed, 2 skipped, 19 deselected in 467.75s` (baseline 2,979 passed, 2 skipped, 19 deselected; +68).
- Scrubs: whole tree `scrub check: 1008 files scanned, 0 hits`; `--tokens-only src/gli` `124 files scanned, 0 hits`; `tests/fixtures_service` `10 files scanned, 0 hits`. The file counts differ from the orchestrator's last figures (1013, 178) because a fresh worktree holds no untracked or generated files; 0 hits in each. A grep for the two forbidden dollar-index short names over the seven changed code and test files found none.
- Freeze: `research/phase1/freeze.py --check` -> `check: 0 difference(s)`; `research/phase2/freeze_returns.py --check` and `--version 2 --check` -> `2 files identical to a fresh build (end month 2026-09)` each. `git diff a5aa5ad..HEAD` over methodology, research, tests/golden, tests/oracle, docs, STATE.md and ROADMAP.md is empty.
- `ruff check` on `src/gli/opscli.py`: `All checks passed!`. On `cli.py` and `operations.py` it reports only the pre-existing BLE001 findings (not in lines this plan touched). The two new/changed test files show an import-ordering finding that the unmodified contract test already had at the base commit.
- By hand: `gli --help` lists the verbs; `gli history --db /nonexistent.db --json` printed `gli: no store at /nonexistent.db` and exited 1.

Exit codes proven by test: `components`/`explain`/`recompute --period 2030-01` and `history --from 2030-01 --to 2030-06` exit 3 with the no_print_yet ErrorBody; `components --period 2026-13` and `recompute --weights 1,2` exit 64 naming `period` and `weights` without the value; an unknown flag exits 64 through the parser with empty stdout; a missing store exits 1; a non-database file exits 1 with the fault ErrorBody; `latest --json` on an empty store exits 0 with its message. Contract error cases: REST 404/400, MCP isError with the same structured body, CLI exit 3/64, bodies equal.

## Task Commits

1. Task 1 (tracer): `32b0d7a` feat(05-13): registry-generated CLI verbs with gli history matching REST and MCP
2. Task 2: `e958f51` feat(05-13): CLI exit codes and one dead-man threshold on every surface
3. Task 3: `5cec600` test(05-13): eight-operation three-surface contract on the CLI, REST and MCP
4. Cleanup: `71ba11e` chore(05-13): drop an unused import from the CLI verb tests

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 3 - Blocking] `tests/service/test_svc_cli.py` hard-codes the verb tuple**
- **Found during:** Task 1
- **Issue:** `test_exit_code_constants` asserts `tuple(cli.VERBS) == VERB_NAMES` with the seven old verbs; adding five verbs breaks it. The file is not in the plan's files_modified (the plan only named the phase-gate test).
- **Fix:** `VERB_NAMES` extended to the twelve verbs in `VERBS` order; the help test renamed `test_help_lists_the_twelve_verbs_and_returns_zero`. Plan 05-16 should record this beside the phase-gate verb-list change.
- **Files modified:** tests/service/test_svc_cli.py. **Commit:** 32b0d7a.

### Other notes

- The plan's text-form details were left to me: each verb prints a few key lines then the standing line; `methodology --include-params` in text form points to `--json` for the full parameters.
- Tracer and Task 1 tests were written together with the code (the tracer task is not `tdd="true"`); only Task 2 has a witnessed red run, for the dead-man threshold.

## Known Stubs

None.

## Threat Flags

None. No new endpoint or trust boundary; the CLI output carries fixed messages only (T-5-44) and the equal-JSON contract test covers T-5-45.

## Notes for later plans

- 05-14 adds `serve` and `mcp` to `VERBS` and must extend the phase-gate and `test_svc_cli.py` verb lists again (fourteen verbs).
- 05-16 records: the phase-gate verb list, the `test_svc_cli.py` `VERB_NAMES` change, text-form output of the new verbs, and that history with an explicit range and no points is exit 3 while history without a range answers an empty list with exit 0.
- Unverified: the text forms are checked only for shape (non-JSON, at least three lines, ending with the standing line) and a few key phrases, not for every field.

## Self-Check: PASSED

- Files exist: src/gli/opscli.py, tests/service/test_svc_ops_cli.py, and the five modified files (all committed).
- Commits 32b0d7a, e958f51, 5cec600, 71ba11e are ancestors of HEAD; `git rev-list --count a5aa5ad..HEAD` was 4 before this SUMMARY.
- STATE.md, ROADMAP.md and frozen paths untouched; nothing pushed.
