---
phase: 03-validation-brief-phase-2
plan: 01
subsystem: research-scaffold
tags: [research, scaffold, dependencies, guards, scrub, d-12]
status: complete

requires:
  - phase: 02-notebook-prototype-brief-phase-1
    provides: frozen scrub_check.py, Phase 2 guards, lock-diff test, results/03_diagnostics.json
provides:
  - scipy 1.18.1 and statsmodels 0.15.0 pinned in the research group only, narwhals held below 2.29, lock gains exactly seven packages
  - research/phase2/tests collected by the default pytest run (conftest repo_root, HAC and Holm stack test)
  - scrub_check --returns-families, six new default roots, research/phase2/scrub_allowlist.d limited to bodies under tests/fixtures_returns/<family>/
  - -text attributes for the hashed Phase 3 files and every returns fixture
  - Phase 3 guards: closed roots reject CBBTCUSD, target ids and source markers; naming, legacy levels, K36, families, attributes, basenames, D-10 pre-check
affects: [03-02, 03-03, 03-04, 03-05, 03-06, 03-07, 03-08, 03-09, 03-10, 03-11, 03-12]

actuals:
  tokens: 19000   # chars/4 over the hand-written diff (test files, scrub_check, test_lock_diff, config, attributes); uv.lock excluded
  tasks: 3
  commits: 4      # MEASURED git rev-list --count plan_head_before..plan_head_after (code commits); the SUMMARY commit follows and is not counted here
plan_head_before: 9a7d432421c84afb31d346969ec4db76021adbe1
plan_head_after: 7098dbaa7e20e2a7c246a8bdb51e21321a20efe0

tech-stack:
  added: [scipy 1.18.1, statsmodels 0.15.0, patsy 1.0.3, formulaic 1.2.2, interface-meta 2.0.1, narwhals 2.28.0, wrapt 2.5.2 (research group only; 71 packages in uv.lock, was 64)]
  patterns:
    - one pytest run collects Phase 0, 1 and 2 test trees; the Phase 3 conftest registers no command-line option
    - guard functions take a base directory so planted-file tests run the same code against tmp_path
    - scrub_check loops one tuple per root family (fixtures, history, returns) so a new root is one tuple entry

key-files:
  created:
    - research/phase2/tests/conftest.py
    - research/phase2/tests/test_stack_phase3.py
    - research/phase2/tests/test_scrub_returns.py
    - research/phase2/tests/test_guards_phase3.py
  modified:
    - pyproject.toml
    - uv.lock
    - research/phase1/tests/test_lock_diff.py
    - research/phase0/scrub_check.py
    - .gitattributes
    - .planning/config.json

key-decisions:
  - "No baseline package moved when the two pins were added, so ALLOWED_VERSION_CHANGES stays empty"
  - "Closed code roots exempt research/phase1/tests from the equity-id scan because the Phase 2 guards themselves name the ids; the Phase 0 validation sidecars stay exempt from the equity ids only (bodies withheld), every other marker applies there"
  - "Sidecar URLs match markers as case-insensitive substrings; closed code files match ids as whole tokens and host or file markers case-insensitively"

requirements-completed: []

duration: about 35min
completed: 2026-11-19
---

# Phase 3 Plan 01: Wave 0 scaffold Summary

The two research packages are pinned with a lock-diff check, the Phase 3 test tree is collected by the default run, the secret scan covers the new returns roots, hashed Phase 3 files are marked `-text`, and one new returns root is the only opening while every closed root now also rejects `CBBTCUSD`, the seven target ids and the new source markers.

## What was run and what it showed

| Check | Result |
|-------|--------|
| `uv add --group research scipy==1.18.1 statsmodels==0.15.0` | lock gains exactly formulaic 1.2.2, interface-meta 2.0.1, narwhals 2.28.0, patsy 1.0.3, scipy 1.18.1, statsmodels 0.15.0, wrapt 2.5.2 (`git diff -U0 uv.lock` shows seven added `name =` lines and no changed `version =` line); `grep -c '^name = ' uv.lock` prints 71 (was 64) |
| lock-diff and stack tests | 10 passed (`test_lock_diff.py` 6, `test_stack_phase3.py` 4) |
| import under `python -I` | `1.18.1 0.15.0 2.28.0` |
| `uv lock --check` | exit 0 (71 packages resolved) |
| scrub RED (before the implementation) | `test_scrub_returns.py` 19 failed, 3 passed, committed as the RED commit |
| scrub GREEN | `test_scrub_returns.py` + Phase 0 + Phase 1 scrub tests: 58 passed |
| whole-tree scrub | `python -I research/phase0/scrub_check.py` exit 0, 960 files scanned, 0 hits |
| `--returns-families=no_such_family` | exit 2, "no fixtures or evidence for family" |
| `compileall` over research/phase0, phase1, phase2 | exit 0 |
| guards | `test_guards_phase3.py` + `test_guards_phase1.py` + `test_no_returns_data.py`: 55 passed |
| guard mutation on the real tree | a planted `research/phase1/inputs/zz_plant.csv` naming `CBBTCUSD` turned `test_closed_roots_reject_the_phase3_ids_and_markers` red (1 failed, 27 passed); a planted file under `research/phase2/notebooks` turned the D-10 pre-check red; both planted files were removed and the tree is clean |
| whole fast suite | `uv run --group research pytest -m "not slow" -q`: 1089 passed, 6 deselected (baseline 1034) |
| Phase 2 guards unchanged | `git diff --stat` of `test_guards_phase1.py` and `test_no_returns_data.py` against the pre-guard commit prints nothing |
| `git ls-files` for `research/phase2/validate`, `notebooks`, `results`, `docs/VALIDATION.md` | empty |
| legacy levels not typed in the guard file | the plan's one-line check printed `levels not typed` |
| `test ! -d src/gli` | exit 0 |

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] The closed-root scan would have flagged the Phase 2 guard file itself**
- **Found during:** Task 3 (reading the real tree before writing the guard)
- **Issue:** the plan puts `EQUITY_IDS` into `PHASE3_MARKERS` and scans `.py` files under `research/phase1`; `research/phase1/tests/test_guards_phase1.py` names the equity ids by design, so the guard would fail on the real tree.
- **Fix:** `CLOSED_CODE_EXEMPT = ("research/phase1/tests",)`, the same exemption the Phase 2 guard already uses; a planted-file test pins it (`test_the_phase2_guards_own_tests_are_exempt_from_the_closed_code_scan`). Every other file under the closed roots is scanned.
- **Files modified:** research/phase2/tests/test_guards_phase3.py
- **Commit:** 7098dba

### TDD shape

- Task 1 is a tracer (no RED-first): the tests were written after the packages were locked because the lock-diff edits and the HAC test depend on the resolved lock; the plan's verify commands were run to green once.
- Task 2 followed RED then GREEN as two commits (232f40b, ecb9486).
- Task 3: the guards are themselves the tests, so a RED commit of "failing guards" has no meaning. Their teeth are the planted `tmp_path` tests plus the two real-tree mutations recorded above (plant, observe red, remove), not a separate RED commit.

Otherwise none: the plan was executed as written. Edits to `pyproject.toml`, `.gitattributes` and `scrub_check.py` were made with short Python string replacements rather than the Edit tool, with the same resulting content; `git diff` was read afterwards.

## Auth gates

None. The only network use was PyPI through `uv`.

## Known Stubs

None.

## Threat Flags

None. The new surface (the `--returns-families` flag and the allowlist directory) is the one the plan's threat register covers (T-3-01, T-3-02).

## Things for the orchestrator and owner

- Nothing for the owner to decide here. No open item (K24, K27, K30, K33, K35, band variant) was touched.
- Plan 03-02 records this guard change as row K70 in `docs/DECISIONS.md` (D-12), as the plan says; this plan did not touch `docs/DECISIONS.md`.
- The D-10 pre-check is filesystem-based and static: it will go red for any later plan that creates `research/phase2/validate`, `notebooks`, `results` or `docs/VALIDATION.md` before `research/phase2/protocol.toml` exists. That is the intent; plan 03-06 adds the git-ancestry test.
- `research/phase2/scrub_allowlist.d/` does not exist yet; it is created by whichever later plan first needs an allowlist entry for a returns fixture body.
- Unverified: the `-text` attribute test uses `git check-attr` against the working-tree `.gitattributes`; it needs `git` on the path, which the research environment has.
- STATE.md, ROADMAP.md and every frozen path (methodology, `research/phase1/preregistered.toml`, `liqindex`, `inputs`, `results`, `notebooks`, tests/golden, tests/oracle, docs/PROTOTYPE.md) are untouched; nothing was pushed.

## Self-Check: PASSED

- FOUND: research/phase2/tests/conftest.py, test_stack_phase3.py, test_scrub_returns.py, test_guards_phase3.py
- FOUND commits 3d5d1da, 232f40b, ecb9486, 7098dba (ancestors of HEAD)
