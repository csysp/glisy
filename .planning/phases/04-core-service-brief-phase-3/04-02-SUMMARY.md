---
phase: 04-core-service-brief-phase-3
plan: 02
subsystem: testing
tags: [service, scaffold, cli, test-harness, canary, guards, ruff, mypy, d-18, d-28]

requires:
  - phase: 04-core-service-brief-phase-3
    provides: "04-01 gli 1.0.0 package, five runtime pins, dev group (mypy, ruff), lock"
provides:
  - "gli console script (gli.cli:main) with one-module-per-verb discovery in gli.commands"
  - "tests/service collected by the default pytest run, src on pythonpath"
  - "opt-in canary gate by collection hook and an offline socket guard for every other service test"
  - "tests/fixtures_service root for synthetic and derived fixtures, with its own guard"
  - "service guards: forbidden names, gli dirs under tests, duplicate basenames, fixtures_service, forbidden calls in src"
  - "ruff and mypy configuration; workflow build and test commands covering src, tests/service and tests/fixtures_service"
affects: [04-03, 04-04, every later Phase 4 plan, phase 5 contract test, phase 6 runbook test]

plan_head_before: 4b442436f41e1c68dcff7b24d311b5bc03cab780
plan_head_after: 15a77c05002c6b3451ca5de455191b318e94dbb2

actuals:
  tokens: 8000
  tasks: 3
  commits: 4

tech-stack:
  added: []
  patterns:
    - "verbs are discovered by pkgutil from gli.commands; each module exposes register(subparsers) and sets func"
    - "canary gate is a pytest_collection_modifyitems hook, never addopts"
    - "find_* guard functions take a base path, run on repo_root (empty) and on tmp_path with a planted file (non-empty)"

key-files:
  created:
    - src/gli/cli.py
    - src/gli/commands/__init__.py
    - tests/service/conftest.py
    - tests/service/test_svc_canary_gate.py
    - tests/service/test_svc_guards.py
    - tests/fixtures_service/README.md
  modified:
    - pyproject.toml
    - .planning/config.json

key-decisions:
  - "Escaping exceptions from a verb print only gli: <command> failed: <exception type name> and exit 1 (D-30, T-4-06)"
  - "mypy resolves service tests as tests.service.* (mypy_path = src only) because mypy rejects prefix globs such as test_svc_*; one override covers every present and future service test module"
  - "ruff per-file ignore for src/gli/core/stages.py is PLR0124, the one code ruff reports on the verbatim research file"

requirements-completed: [RQ-1, RO-3]

coverage:
  - id: D1
    description: "gli console script prints gli 1.0.0; main(argv) returns int; subcommands discovered from gli.commands"
    requirement: RQ-1
    verification:
      - kind: other
        ref: "uv run gli --version prints gli 1.0.0"
        status: pass
      - kind: unit
        ref: "tests/service/test_svc_guards.py#test_cli_version_in_process_and_console_script"
        status: pass
    human_judgment: false
  - id: D2
    description: "canary tests skipped unless --run-canary or GLI_RUN_CANARY=1, under -m 'not slow'; other service tests refuse internet sockets"
    requirement: RQ-1
    verification:
      - kind: unit
        ref: "tests/service/test_svc_canary_gate.py (5 tests, subprocess pytest in a temporary project)"
        status: pass
    human_judgment: false
  - id: D3
    description: "service guards with planted teeth: names, gli dirs, duplicate basenames, fixtures_service sidecars, raise_for_status and conflict-replace SQL in src"
    requirement: RO-3
    verification:
      - kind: unit
        ref: "tests/service/test_svc_guards.py (14 guard tests)"
        status: pass
    human_judgment: false
  - id: D4
    description: "scrub covers tests/fixtures_service (all patterns) and src, tests/service, docs (tokens); ruff and mypy configured and green"
    requirement: RO-3
    verification:
      - kind: other
        ref: "scrub_check.py tests/fixtures_service -> 1 files scanned, 0 hits; --tokens-only src tests/service docs -> 19 files, 0 hits"
        status: pass
      - kind: other
        ref: "uv run ruff check src tests/service -> All checks passed; uv run mypy -> Success: no issues found in 6 source files"
        status: pass
    human_judgment: false

duration: 7min
completed: 2026-11-23
status: complete
---

# Phase 4 Plan 02: CLI entry point, service test harness and guards Summary

**The `gli` console script discovers one verb per module in `gli.commands`, `tests/service` is collected by the default run with a hook-gated opt-in canary and an offline socket guard, and five planted-tooth guards plus ruff, mypy and scrub coverage protect `src`, `tests/service` and the new `tests/fixtures_service` root.**

## Performance

- **Duration:** about 7 min
- **Started:** 2026-11-23T23:10:51Z
- **Completed:** 2026-11-23T23:17:06Z
- **Tasks:** 3 (Task 1 tracer, Tasks 2 and 3 auto)
- **Files:** 6 created, 2 modified
- **Commits:** 4 task commits (Task 2 as a red then green pair) plus this SUMMARY commit

## Accomplishments

- `src/gli/cli.py`: `main(argv=None) -> int`, `--version` prints `gli 1.0.0`, no command prints usage to stderr and returns 2, an exception escaping a verb prints only its type name and returns 1. Verbs are found by `pkgutil.iter_modules` in sorted order; a module without `register` raises ImportError naming it. Later plans add `override.py`, `verify.py`, `methodology.py`, `backfill.py`, `run.py`, `status.py` without touching `cli.py`.
- `pyproject.toml`: `[project.scripts] gli = "gli.cli:main"`, `tests/service` in `testpaths`, `src` in `pythonpath`, the `canary` marker, `[tool.ruff]` and `[tool.mypy]`. No `addopts`.
- `tests/service/conftest.py`: `repo_root`, `tmp_data_dir`, `--run-canary`, `GLI_RUN_CANARY=1`, the `pytest_collection_modifyitems` skip hook, and an autouse fixture that makes AF_INET and AF_INET6 `connect`, `connect_ex` and `socket.create_connection` raise `RuntimeError("network disabled in service tests (RQ-1)")` for every non-canary test (AF_UNIX allowed). No research option is re-registered.
- `tests/service/test_svc_canary_gate.py`: subprocess pytest in a temporary project holding a copy of the conftest. `-m "not slow"` gives 1 passed, 1 skipped, 1 deselected; `--run-canary` and `GLI_RUN_CANARY=1` give 2 passed, 1 deselected; `GLI_RUN_CANARY=0` still skips; a plain connect to a local listener fails with the guard message while the same connect under the canary marker with `--run-canary` is not blocked; a collection plugin proves every canary item in the real tree is skipped by default.
- `tests/service/test_svc_guards.py`: `find_forbidden_names`, `find_gli_dirs_under_tests`, `find_duplicate_basenames`, `find_fixtures_service_problems`, `find_forbidden_calls`, each empty on the repository and non-empty on a planted file; scrub subprocess tests (`sys.executable -I`, absolute script path) pass on the repo and exit 1 on a planted 32-character token (built at runtime), a key-parameter shape and a bearer shape in the fixture root.
- `tests/fixtures_service/README.md`: synthetic and derived fixtures only, 17-key sidecar, `client` is `synthetic` or `derived`, why the root is separate (K39), no allowlist.
- `.planning/config.json`: `workflow.build_command` also compiles `src tests/service`; `workflow.test_command` appends the fixtures_service scrub, the tokens-only scrub of `src tests/service docs`, `ruff check` and `mypy`.

## Verify results

| Command | Result |
|---------|--------|
| `uv run gli --version` | `gli 1.0.0` |
| `uv run --group research pytest tests/service -q` | `19 passed in 2.96s` |
| `uv run --group research pytest tests/service/test_svc_canary_gate.py -q` | `5 passed in 2.30s` (red commit before the hook: 4 failed, 1 passed) |
| `uv run --group research pytest -q -m "not slow" --co tests/service` | lists `test_svc_guards.py` items, exit 0 |
| `uv run ruff check src tests/service` | `All checks passed!` |
| `uv run mypy` | `Success: no issues found in 6 source files` |
| `uv run --group research python -I research/phase0/scrub_check.py tests/fixtures_service` | `scrub check: 1 files scanned, 0 hits` |
| `uv run --group research python -I research/phase0/scrub_check.py --tokens-only src tests/service docs` | `scrub check: 19 files scanned, 0 hits` |
| `uv run --group research python -I research/phase0/scrub_check.py` | `scrub check: 1008 files scanned, 0 hits` |
| `uv run --group research pytest -q -m "not slow"` | `1556 passed, 13 deselected in 139.79s` (1537 baseline plus 19 new) |
| `uv lock --check` | exit 0, `Resolved 81 packages` |
| build command (`compileall` over research, src, tests/service) | exit 0 |
| `git diff --name-only 4b44243 -- research methodology tests/golden tests/fixtures tests/fixtures_history tests/fixtures_returns docs uv.lock` | empty |

Task acceptance criteria were run and pass: `gli = "gli.cli:main"` 1, `tests/service` in pyproject 1 (at Task 1), `def main` 1, `pytest_collection_modifyitems` 1, `GLI_RUN_CANARY` 3, `^addopts` 0, `canary:` 1, `tests/fixtures_service` in config.json 1, `ruff check src tests/service` in config.json 1, `^[tool.mypy]` 1, `"synthetic"` in the guards file 3, `def find_` 5.

## Task Commits

1. Task 1 (tracer): `1c3dbeb` feat(04-02): gli console script with one-module-per-verb discovery and tests/service collected by default. Tracer gate: auto mode, `<verify>` re-run end to end passed ("Tracer verified end-to-end, expanding").
2. Task 2 red: `9bc5cb8` test(04-02): canary gate and offline socket guard cases (4 failed, 1 passed)
3. Task 2 green: `63dbb59` feat(04-02): opt-in canary by collection hook and offline socket guard for service tests
4. Task 3: `15a77c0` feat(04-02): service guards, tests/fixtures_service root, ruff and mypy config, workflow commands

## Decisions Made

- Exceptions escaping a verb print only the type name (D-30, T-4-06); `find_forbidden_calls` rejects `raise_for_status` in `src`.
- The canary gate is a hook, not `addopts`, because the workflow's own `-m "not slow"` replaces an `addopts` marker expression (research section 7); one test asserts `^addopts` never appears in `pyproject.toml`.
- Two subclasses of the offline guard behaviour fixed by the plan: AF_UNIX stays allowed, and subprocesses are not covered (a test that starts one must set dead proxies itself).

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 3 - Blocking] mypy override pattern for service test modules**
- **Found during:** Task 3 (mypy configuration)
- **Issue:** the plan names the override modules `conftest`, `svc_*`, `test_svc_*`. mypy rejects prefix globs ("Patterns must be fully-qualified module names, optionally with '*' in some components") and, with `tests/service` in `mypy_path`, would still need one name per test file.
- **Fix:** `mypy_path = ["src"]` only, so files under `tests/service` resolve as `tests.service.*` (namespace package under `explicit_package_bases`), and one override `module = ["tests.service.*"]` sets `disallow_untyped_defs = false` and `disallow_incomplete_defs = false` for every present and future service test module. `files = ["src", "tests/service"]` as planned.
- **Files modified:** `pyproject.toml`
- **Verification:** `uv run mypy` reports no issues in 6 source files.
- **Committed in:** `15a77c0`

**2. [Rule 1 - plan detail] ruff rule code for the verbatim port**
- The plan left the code to be read from ruff. `ruff check --isolated research/phase1/liqindex/` reports exactly one finding, `PLR0124` (`value != value` at `stages.py:329`); the per-file ignore for `src/gli/core/stages.py` is that single code. The file does not exist yet (a later plan ports it), so the ignore is untested until then.

---

**Total deviations:** 1 auto-fixed (Rule 3), 1 plan detail resolved from tool output. **Impact:** none on behaviour; for plan 04-17 to record if it records tooling deviations.

## Issues Encountered

- The worktree guard refused a compound `git` shell command twice and refused Write to the shared `.git/worktrees` path; the plan-start ledger was written with a plain `echo` instead, and `commits:` above is measured with `git rev-list --count 4b44243..HEAD` before this SUMMARY commit (4).

## Known Stubs

None.

## Threat Flags

None. The plan adds no network endpoint, auth path or file access beyond the offline guard it introduces; T-4-04, T-4-05 and T-4-06 mitigations are in place and covered by the planted tests.

## Notes for downstream plans

- The offline socket guard is autouse in `tests/service/conftest.py`, so tests from plans 04-03 and 04-04 that merge into the same tree also run with internet sockets refused. A test that needs a local TCP server must mark itself `canary` or use AF_UNIX; `httpx2.MockTransport` needs no socket.
- Test modules under `tests/service` must be named `test_svc_*.py` (unique basenames, guarded) and contain no run of 32 lower-case alphanumerics (the tokens-only scrub scans `tests/service`); build key-shaped strings at runtime.
- `docs/DECISIONS.md` was not touched. Plan 04-17 may record: the `tests.service.*` mypy override, the hook-based canary gate, and the new `tests/fixtures_service` root with its `synthetic` or `derived` sidecar rule.
- `uv run mypy` and `uv run ruff check` need no `--group research`; `uv run --group research pytest` is still required for the research modules.

## Self-Check: PASSED

- Created files exist: src/gli/cli.py, src/gli/commands/__init__.py, tests/service/conftest.py, tests/service/test_svc_canary_gate.py, tests/service/test_svc_guards.py, tests/fixtures_service/README.md.
- Commits 1c3dbeb, 9bc5cb8, 63dbb59, 15a77c0 are ancestors of HEAD; `git rev-list --count 4b44243..HEAD` before this SUMMARY commit = 4.
