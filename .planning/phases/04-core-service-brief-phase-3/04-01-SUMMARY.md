---
phase: 04-core-service-brief-phase-3
plan: 01
subsystem: service-scaffold
tags: [service, scaffold, packaging, dependencies, guards, offline-tests, d-05, d-06]

requires:
  - phase: 03-validation-brief-phase-2
    provides: frozen research guards, lock-diff precedent (K7), G2 and G3 approvals that lift K36 for src/gli
provides:
  - installable gli package (src layout, uv_build) with console script gli and python -m gli
  - D-05 runtime dependency list and a lock gaining exactly four packages plus the project rename
  - lazy argparse dispatcher (Context, VERBS, exit codes 0/1/2/4/64) that later plans plug verb modules into
  - offline test infrastructure for tests/service (socket guard, canary opt-in, sentinel_key)
affects: [04-02 DECISIONS rows K113+ for these guard amendments, every later phase 4 plan]

actuals:
  tokens: 9000   # chars/4 over the realized diff (about 36k characters including uv.lock)
  tasks: 3
  commits: 3
plan_head_before: 5c87e473b31e88cc3130bb782f5edda4ab7e9cd3
plan_head_after: e6ea8de7dd35f6cd894b376cd4fdc5a8f2935da1

tech-stack:
  added: [pydantic 2.14.4, pydantic-core 2.50.5, annotated-types 0.8.0, typing-inspection 0.4.5, uv_build build backend]
  patterns:
    - "verb modules expose <prefix>_arguments(parser) and <prefix>_main(args, ctx) -> int and are imported only after the verb is chosen"
    - "every verb takes clock, sleep, monotonic and transport only from Context"
    - "service tests are offline by default; canary-marked tests need GLI_CANARY=1"

key-files:
  created:
    - src/gli/__init__.py
    - src/gli/__main__.py
    - src/gli/cli.py
    - tests/service/conftest.py
    - tests/service/test_svc_cli.py
  modified:
    - pyproject.toml
    - uv.lock
    - research/phase1/tests/test_lock_diff.py
    - research/phase2/tests/test_stack_phase3.py
    - research/phase0/tests/test_naming.py
    - research/phase1/tests/test_formula_tracer.py
    - research/phase1/tests/test_guards_phase1.py
    - research/phase2/tests/test_guards_phase3.py
    - .planning/config.json

key-decisions:
  - "K36 is lifted for src/gli only: the four guards drop the src/gli branch and keep the research/ and tests/ checks; plan 04-02 records this in DECISIONS"
  - "Argparse errors return 64 (EXIT_USAGE) and --help returns 0 from main(), because exit 2 is reserved for a partial run"
  - "A verb module that fails to import for a reason other than being absent prints only the exception type (never the message)"

requirements-completed: [RQ-1]

duration: 40min
completed: 2026-11-24
status: complete
---

# Phase 04 Plan 01: Service scaffold Summary

**Installable gli 0.1.0 package (src layout, uv_build, console script) with the D-05 runtime dependencies, a lock that gained exactly pydantic, pydantic-core, annotated-types and typing-inspection, a lazy CLI dispatcher, an offline-by-default test harness, and six minimally amended frozen guards.**

## Performance

- **Duration:** about 40 min
- **Tasks:** 3 of 3
- **Commits:** 3 task commits (SUMMARY committed separately afterwards)

## Accomplishments

- `pyproject.toml`: project `gli` 0.1.0, runtime dependencies exactly `httpx2==2.16.2`, `numpy==2.5.5`, `pandas==3.1.1`, `pydantic>=2.12,<3`, `tzdata`; `[project.scripts] gli = "gli.cli:main"`; `uv_build>=0.11,<0.12`; `tests/service` on testpaths; `src` and `tests/service` on pythonpath; `canary` marker. `package = false` removed; `constraint-dependencies` and the research group unchanged. FastAPI, mcp and uvicorn are absent.
- `uv lock` output: "Resolved 75 packages"; Added annotated-types v0.8.0, gli v0.1.0, pydantic v2.14.4, pydantic-core v2.50.5, typing-inspection v0.4.5; Removed gli-phase0-research v0.0.0. No existing version moved. `uv.lock` has 75 packages (was 71).
- `src/gli/cli.py`: stdlib-only import, `Context`, `VERBS` (run, verify, backfill, override, latest, status, canary), exit constants, per-verb `--db`, `--methodology`, `--json`, exception text never printed. Verb modules do not exist yet; each reports "not available in this build" until later plans add them.
- `tests/service/conftest.py`: `repo_root`, autouse socket guard (connect, connect_ex, create_connection, getaddrinfo raise RuntimeError naming RQ-1), canary skip unless `GLI_CANARY=1`, `sentinel_key`; registers no command-line option.
- Six frozen guards amended (see below) plus `PHASE4` and `RENAMED` in the lock-diff test with the two new tests the plan names.
- `.planning/config.json`: build command compiles `src`; test command appends the tokens-only scan of `src/gli`.

## Verification (all run in this worktree)

| Check | Result |
|-------|--------|
| `uv lock --check` | Resolved 75 packages, exit 0 |
| `uv run --group research gli --version` | `gli 0.1.0` |
| `uv run --group research python -m gli --version` | `gli 0.1.0` |
| the seven tracer test files | 71 passed |
| `pytest tests/service -q -m "not slow"` | 16 passed, 1 skipped (the canary test) |
| `GLI_CANARY=1 pytest ... -k canary` | the canary-marked test runs and fails, proving it is skipped only by the opt-in rule |
| `pytest -q -m "not slow"` (whole fast suite) | 1644 passed, 1 skipped, 18 deselected (baseline 1626 passed, 18 deselected; +2 lock-diff tests, +16 service tests, +1 skipped canary) |
| `compileall` build command | exit 0 |
| `scrub_check.py` (whole tree) | 1018 files scanned, 0 hits |
| `scrub_check.py --tokens-only src/gli` | 6 files scanned, 0 hits |
| `research/phase1/freeze.py --check` | 0 difference(s) |
| `research/phase2/freeze_returns.py --check` | 2 files identical to a fresh build |
| `research/phase2/freeze_returns.py --version 2 --check` | 2 files identical to a fresh build |
| `research/phase2/build_validation_doc.py --check` | exit 0 |
| `pytest -q research/phase2/tests/test_protocol_order.py` | 33 passed |
| frozen-path diff (methodology, tests/golden, tests/oracle, liqindex, docs) | empty |

## The six amended guards

1. `research/phase0/tests/test_naming.py`: `test_no_service_package_directory` became `test_service_package_lives_only_in_src` and asserts no `gli` directory under `research/`.
2. `research/phase1/tests/test_formula_tracer.py`: kept the `research/phase1/gli` assertion, removed the `src/gli` one.
3. `research/phase1/tests/test_guards_phase1.py`: `find_gli_package` lost its `src/gli` branch; the planted test now asserts `src/gli` is not reported while `research/phase1/gli` and `tests/oracle/gli.py` still are. The module docstring bullet was trimmed to match.
4. `research/phase2/tests/test_guards_phase3.py`: same change for `find_gli_phase3`; the `research/phase2/gli` directory, `gli.py` file and `import gli` checks remain.
5. `research/phase2/tests/test_stack_phase3.py`: now `test_pyproject_runtime_dependencies_are_the_d05_list`.
6. `research/phase1/tests/test_lock_diff.py`: admits `PHASE4` and `RENAMED`.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 3 - Blocking] Tracer test used pytestconfig instead of the repo_root fixture**
- **Found during:** Task 1
- **Issue:** the plan creates `tests/service/conftest.py` (which defines `repo_root`) in Task 2, but the Task 1 tracer test needed the project root.
- **Fix:** the Task 1 version of `test_svc_cli.py` used `pytestconfig.rootpath`; Task 2 moved it to `repo_root`.
- **Commits:** dafbc87, 5780140

**2. [Rule 2 - Missing critical] Verb-module import failures handled in cli.main**
- **Issue:** the plan names only the missing-module case; an import that raises another exception would escape with its message. Added a handler that prints only the exception type, plus a test.
- **Commit:** dafbc87 (code), 5780140 (test)

### Notes

- **TDD red-first was not possible for Task 2:** the plan has Task 1 write the complete dispatcher before Task 2 adds its tests, so those tests were written against existing code and pass on first run. I confirmed the canary opt-in has teeth by running with `GLI_CANARY=1`, which makes the canary test run and fail. I did not run mutation checks on the other dispatcher tests.
- No documentation of the guard amendments was added to `docs/DECISIONS.md` (plan 04-02 owns it); the amended functions carry the comment line the plan specifies.
- Nothing was pushed or fetched; the local `origin/main` ref reads 42d23f97ab618cc80be46d446cf5d0dd71bda595 and was not changed.

## Known Stubs

None. The verb modules (`gli.runner`, `gli.verify`, `gli.backfill`, `gli.override`, `gli.readops`, `gli.canary`) do not exist yet by design; `gli <verb>` reports "not available in this build" until plans 04-02 onward add them.

## Threat Flags

None beyond the plan's threat model. T-4-01 (guard edits), T-4-02 (socket guard) and T-4-03 (exception text) are mitigated and tested; T-4-SC is covered by the lock-diff tests.

## Unverified

- The legitimacy tool returned SUS for the D-05 packages in RESEARCH for data-gap reasons; this plan relied on the automated lock-diff test (K7 precedent), not a human check. The four added versions came from `uv lock` against PyPI.
- Nothing was run on Python 3.14 or on the Alpine image; only the 3.13.18 environment here.

## Self-Check: PASSED

All created files exist (`src/gli/__init__.py`, `__main__.py`, `cli.py`, `tests/service/conftest.py`, `tests/service/test_svc_cli.py`) and commits dafbc87, 5780140 and e6ea8de are ancestors of HEAD.
