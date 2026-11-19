---
phase: 04-core-service-brief-phase-3
plan: 01
subsystem: packaging
tags: [service, scaffold, packaging, dependencies, guards, uv, d-21, d-22]

requires:
  - phase: 03-statistical-validation
    provides: frozen research guard tests, uv.lock baseline, methodology/gli-v1.0.toml
provides:
  - gli 1.0.0 installable src-layout package (uv_build backend)
  - five exact runtime pins (httpx2, numpy, pandas, pydantic, tzdata) and a dev group (mypy, ruff)
  - uv.lock with 81 packages, gli plus exactly ten new packages, no baseline package moved
  - eight guard tests edited minimally so they hold with src/gli present
affects: [04-02, 04-03, every later Phase 4 plan]

plan_head_before: 5ca4e1b076d5fd6fdbad7856e2e30d31e8cfb626
plan_head_after: 85f412e739e6fa49e58697cf5603db8a1730b652

actuals:
  tokens: 9000
  tasks: 2
  commits: 2

tech-stack:
  added: [pydantic 2.14.3 (runtime), mypy 2.4.1 (dev), ruff 0.17.5 (dev), uv_build backend]
  patterns: [lock-diff test as the automated package-legitimacy check (D-21), src layout]

key-files:
  created: [src/gli/__init__.py]
  modified:
    - pyproject.toml
    - uv.lock
    - research/phase1/tests/test_lock_diff.py
    - research/phase2/tests/test_stack_phase3.py
    - research/phase0/tests/test_naming.py
    - research/phase1/tests/test_formula_tracer.py
    - research/phase1/tests/test_guards_phase1.py
    - research/phase2/tests/test_guards_phase3.py

key-decisions:
  - "Lock-diff test names the eleven Phase 4 lock additions and proves no baseline package moved (D-21, replaces a human install checkpoint)"
  - "The four src/gli absence guards drop only their src/gli assertion; the K36 walk over research roots stays (D-22, K95 to be recorded by plan 04-03)"

requirements-completed: [RQ-1]

coverage:
  - id: D1
    description: "pyproject.toml is the gli 1.0.0 package with five exact runtime pins, a dev group and an unchanged eleven-pin research group; uv.lock is current"
    requirement: RQ-1
    verification:
      - kind: other
        ref: "uv lock --check"
        status: pass
      - kind: unit
        ref: "research/phase1/tests/test_lock_diff.py#test_runtime_and_dev_groups_are_exact"
        status: pass
    human_judgment: false
  - id: D2
    description: "import gli prints 1.0.0 alongside httpx2, pydantic, pandas, numpy and zoneinfo America/New_York"
    requirement: RQ-1
    verification:
      - kind: other
        ref: "uv run --group research python -I -c 'import gli, ...; print(gli.__version__, pydantic.VERSION)' prints 1.0.0 2.14.3"
        status: pass
    human_judgment: false
  - id: D3
    description: "Lock gains exactly gli plus ten packages and no baseline package moves"
    requirement: RQ-1
    verification:
      - kind: unit
        ref: "research/phase1/tests/test_lock_diff.py#test_phase4_adds_exactly_the_eleven_packages"
        status: pass
    human_judgment: false
  - id: D4
    description: "Eight frozen guard tests edited minimally; whole fast suite and the scrub green with src/gli present"
    requirement: RQ-1
    verification:
      - kind: unit
        ref: "uv run --group research pytest -q -m 'not slow' -> 1537 passed, 13 deselected"
        status: pass
      - kind: other
        ref: "uv run --group research python -I research/phase0/scrub_check.py -> 0 hits"
        status: pass
    human_judgment: false

duration: 25min
completed: 2026-11-19
status: complete
---

# Phase 4 Plan 01: Scaffold the gli package and fix the guards Summary

**The repository is now the installable `gli` 1.0.0 package (src layout, uv_build, five exact runtime pins, ruff and mypy in a dev group) with a regenerated lock, and the eight frozen guard tests that would have rejected `src/gli` are minimally edited so the fast suite stays green.**

## Performance

- **Duration:** about 25 min
- **Tasks:** 2 of 2 (Task 1 tracer, Task 2 auto)
- **Files modified:** 9 (one created, eight modified)
- **Commits:** 2 task commits plus this SUMMARY commit

## Accomplishments

- `pyproject.toml` renamed to `gli` 1.0.0 with `[build-system] uv_build>=0.11,<0.12`, runtime pins `httpx2==2.16.2`, `numpy==2.5.5`, `pandas==3.1.1`, `pydantic==2.14.3`, `tzdata==2026.6`, `dev = ["mypy==2.4.1", "ruff==0.17.5"]`; the research group is byte-identical (eleven pins); `package = false` removed, `narwhals<2.29` constraint kept.
- `uv lock` resolved 81 packages: removed `gli-phase0-research`, added exactly `gli` 1.0.0, `annotated-types` 0.8.0, `pydantic` 2.14.3, `pydantic-core` 2.50.4, `typing-inspection` 0.4.5 (runtime) and `ast-serialize` 0.13.1, `librt` 0.17.0, `mypy` 2.4.1, `mypy-extensions` 1.2.0, `pathspec` 1.1.1, `ruff` 0.17.5 (dev). This equals the research list; a before/after lock comparison shows no baseline package moved. `tzdata`, `httpx2`, `numpy` and `pandas` were already in the lock.
- `test_lock_diff.py` gained `RUNTIME`, `DEV`, `PHASE4`, `test_phase4_adds_exactly_the_eleven_packages` and `test_runtime_and_dev_groups_are_exact`; `gli-phase0-research` left `BASELINE` (K95).
- `test_stack_phase3.py` now asserts the five runtime pins in order and still asserts scipy and statsmodels appear only in the research group.
- Four `src/gli` guards edited (test_naming, test_formula_tracer, test_guards_phase1, test_guards_phase3); the K36 walks, `gli.py` and `import gli` checks are intact; the planted `src/gli` tests now assert it is not reported.

## Verify results

| Command | Result |
|---------|--------|
| `uv lock --check` | exit 0, "Resolved 81 packages" |
| `uv run --group research python -I -c "import gli, httpx2, pydantic, pandas, numpy, zoneinfo; ..."` | `1.0.0 2.14.3` |
| `uv run --group research pytest research/phase1/tests/test_lock_diff.py research/phase2/tests/test_stack_phase3.py -q` | `12 passed` |
| `uv run --group research pytest research/phase0/tests/test_naming.py research/phase1/tests/test_formula_tracer.py research/phase1/tests/test_guards_phase1.py research/phase2/tests/test_guards_phase3.py -q` | `55 passed` |
| `uv run --group research pytest -q -m "not slow"` | `1537 passed, 13 deselected` |
| `uv run --group research python -I research/phase0/scrub_check.py` | `scrub check: 1008 files scanned, 0 hits`, exit 0, no HIT or BAD-ALLOWLIST line |
| `sha256sum methodology/gli-v1.0.toml` | `829b56937576071afc713c6fc68f87c470485a2ae78c8269cf56d068f3800f8c` (unchanged) |
| `git diff --name-only 5ca4e1b -- research methodology tests/golden tests/fixtures tests/fixtures_history tests/fixtures_returns` | exactly the six guard files named in the plan |

Acceptance criteria for both tasks were run and pass (grep counts: `name = "gli"` 1, `pydantic==2.14.3` 1, `httpx2==2.16.2` 2, `package = false` 0, lock `name =` 81, `gli-phase0-research` in lock 0, `PHASE4` 6, old empty-dependencies assertion 0, `__version__ = "1.0.0"` 1, four src/gli guard greps 0).

## Task Commits

1. Task 1 (tracer): `702f3d1` feat(04-01): gli package scaffold with five runtime pins and dependency guards
2. Task 2: `85f412e` test(04-01): drop the four src/gli absence assertions now that src/gli exists

## Deviations from Plan

None - plan executed exactly as written. Two small, non-semantic additions inside already-listed files: the `test_stack_phase3.py` module docstring sentence "the runtime dependencies list stays empty" now says it holds the five Phase 4 pins (otherwise false), and the `test_lock_diff.py` BASELINE comment says 17 packages. The `test_guards_phase1.py` module docstring line 3 still says "no src/gli" (left byte-identical per the minimal-edit rule; it is stale prose, not an assertion). Plan 04-17 may note this.

No lock version differed from the research list, so no stop was needed.

## Known Stubs

None.

## Threat Flags

None. No new network endpoint, auth path or file-access surface; PyPI was reached only through uv.

## Notes for downstream plans

- K95 (the guard change and the project rename) is NOT yet in `docs/DECISIONS.md`; plan 04-03 owns it. The edited tests cite K95 in comments.
- `[project.scripts]`, pytest paths and ruff/mypy configuration are plan 04-02; `[tool.pytest.ini_options]` is untouched here.
- `uv sync --group research` also installs the `dev` group (uv default groups), so `ruff` and `mypy` are available in the same environment.
- A local `.venv` was created in the worktree (gitignored).

## Self-Check: PASSED

- src/gli/__init__.py, pyproject.toml, uv.lock exist; commits 702f3d1 and 85f412e are ancestors of HEAD; `git rev-list --count 5ca4e1b..HEAD` before this SUMMARY commit = 2.
