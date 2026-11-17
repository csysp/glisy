---
phase: 02-notebook-prototype-brief-phase-1
plan: 01
subsystem: research-scaffold
tags: [research, scaffold, fixtures-root, dependencies, notebooks, guards, scrub]
status: complete

requires:
  - phase: 01-source-smoke-tests-brief-phase-0
    provides: frozen recorder.py, clients.py, scrub_check.py, 316 Phase 1 tests
provides:
  - tests/fixtures_history/ root and research/phase1/evidence/ with an integrity test (V-16)
  - one real full-history FRED WALCL fixture recorded through the Phase 0 recorder
  - six pinned research packages with a lock-diff test
  - research/phase1/nbrun.py offline deterministic notebook runner, print_hashes, Results
  - scrub_check.py coverage of the new roots, --history-families, phase 1 allowlist directory
  - guards for K36, no-returns, naming and notebook sources over the new trees
  - canonical Sources and modifications text
affects: [02-02, 02-03, 02-04, 02-05, 02-06, 02-07, 02-08, 02-09, 02-10, 02-11, 02-12, 02-13, 02-14, 02-15]

actuals:
  tokens: 20000   # chars/4 over the realized diff, excluding uv.lock and the WALCL csv body
  tasks: 3
  commits: 5
plan_head_before: 7ae449dfb02f498816fdd6358c6d836eb47236c8
plan_head_after: 981efef5faa1acee8ecfb112a43eec8586f955ff

tech-stack:
  added: [pandas 3.1.1, numpy 2.5.5, matplotlib 3.11.2, nbformat 5.11.1, nbclient 0.11.0, ipykernel 7.4.0 (research group only; 46 packages enter uv.lock in total)]
  patterns:
    - history fixtures live in tests/fixtures_history with evidence in research/phase1/evidence (K39)
    - one pytest run collects both phases; the Phase 2 conftest registers --history-families, never --families
    - guard functions take a base directory so planted-file tests run the same code against tmp_path

key-files:
  created:
    - research/phase1/pull_history.py
    - research/phase1/nbrun.py
    - research/phase1/sources_and_modifications.md
    - research/phase1/tests/conftest.py
    - research/phase1/tests/test_history_fixtures.py
    - research/phase1/tests/test_lock_diff.py
    - research/phase1/tests/test_nbrun.py
    - research/phase1/tests/test_scrub_history.py
    - research/phase1/tests/test_guards_phase1.py
    - research/phase1/evidence/fred.jsonl
    - tests/fixtures_history/README.md
    - tests/fixtures_history/fred/fredgraph_walcl.csv
    - tests/fixtures_history/fred/fredgraph_walcl.meta.json
    - .gitattributes
  modified:
    - pyproject.toml
    - uv.lock
    - .planning/config.json
    - research/phase0/scrub_check.py

key-decisions:
  - "No baseline package moved when the six were added, so ALLOWED_VERSION_CHANGES stays empty"
  - "Test basenames are unique across research/phase0/tests and research/phase1/tests; the Phase 2 conftest owns --history-families only"

requirements-completed: []

duration: 8min
completed: 2026-11-17
---

# Phase 2 Plan 01: Wave 0 scaffold Summary

The history fixture root, six pinned research packages with a lock-diff test, an offline deterministic notebook runner, the scrub check and guards extended to the new trees, and both phases collected in one pytest run; proven by one real full-history WALCL pull recorded into the new root.

## What was built

**Task 1 (tracer), commit 8bd9c86.** `research/phase1/pull_history.py --part walcl` made one request to `https://fred.stlouisfed.org/graph/fredgraph.csv?id=WALCL` (key-free route, no FRED key used) through the Phase 0 `Recorder` with `client_name="httpx"`, `parity=False`. The decoded body is `tests/fixtures_history/fred/fredgraph_walcl.csv` with its sidecar; evidence is `research/phase1/evidence/fred.jsonl` (one `call` record, one `fact` record, zero `parity`). From the fact record: 1248 rows, first date 2002-12-18, last date 2026-11-11, 0 missing, last value as published 6758867 (httpx 0.28.1, HTTP 200, fetched 2026-11-17T20:29:18Z). The script printed `SELF-CHECK OK`. The history integrity test passes scoped to `fred` (9 tests) and the scrub check on the two paths reports `3 files scanned, 0 hits`. `--history-families=no_such_family` exits 4 (pytest usage error) naming the family.

**Task 2 (TDD), commits 625eba1 (RED) and ef0f7b8 (GREEN).** `uv add --group research` with the six exact pins; `uv.lock` grows from 18 to 64 packages. `test_lock_diff` proves the nine exact group pins, the six at exact lock versions, every new package reachable from the six through uv.lock dependency edges, scipy and statsmodels absent, and all 18 baseline versions unchanged. `nbrun.py` builds percent cells with ids `c00...`, runs them through `nbclient` with `record_timing=False`, a dead proxy in six proxy variables, `NO_PROXY` removed, repo-local `PYTHONPATH` and `MPLBACKEND=Agg`, and restores the environment. Two runs write byte-identical files; the language_info version is removed; a cell that opens `https://example.org` fails inside the kernel with a connection error class; a raising cell makes `main()` return 1 and print the cell id. `Results` rejects keys that are not lower-case identifiers, converts NaN to null and honours `NBRUN_RESULTS_DIR`; `print_hashes` raises on a stored-hash mismatch.

**Task 3 (TDD), commits 242d40f (RED) and 981efef (GREEN).** `scrub_check.py` gains `--history-families`, scans `tests/fixtures_history`, `research/phase1/{evidence,inputs,results,notebooks}`, `tests/golden` and `methodology` by default, and reads `research/phase1/scrub_allowlist.d/<family>.txt` limited to bodies under `tests/fixtures_history/<family>/` (a sidecar, another family, `tests/fixtures/` or traversal is `BAD-ALLOWLIST`). `test_guards_phase1.py` holds the K36 guard, the no-returns guard (`EQUITY_IDS`, `ALLOWED_SERIES`), the naming guard and the notebook-sources guard, each with a planted-file test. `sources_and_modifications.md`, `.gitattributes` and the two `.planning/config.json` commands are in place.

## Verification (all run in this worktree)

- `uv run --group research pytest research/phase0/tests -q`: 316 passed.
- `uv run --group research pytest -q -m "not slow"`: 392 passed (both trees in one run).
- `uv run --group research python -I research/phase0/scrub_check.py`: `500 files scanned, 0 hits`, exit 0.
- `uv run --group research python -I research/phase0/scrub_check.py --history-families=no_such_family`: exit 2.
- `python -m compileall -q research/phase0 research/phase1`: exit 0.
- `uv run --group research python -I -c "import pandas, numpy, ..."`: `3.1.1 2.5.5 3.11.2 5.11.1 0.11.0 7.4.0`.
- Guard mutation run: creating `src/gli` turned `test_no_src_gli_and_no_module_named_gli` red; removed again. `src/gli` does not exist; `research/phase1/notebooks/` does not exist.

## TDD Gate Compliance

The plan is `type: execute` with `tdd="true"` on tasks 2 and 3, so the plan-level gate is not enforced, but the sequence was followed: `test(02-01)` commits 625eba1 and 242d40f precede `feat(02-01)` commits ef0f7b8 and 981efef.

- **RED, task 2:** `test_lock_diff.py` failed on 2 assertions for the planned behaviour (group pins absent, pandas absent from the lock); the other 3 of its tests passed already (baseline-only checks). `test_nbrun.py` failed at COLLECTION with `ModuleNotFoundError: No module named 'nbformat'` (package not installed, `nbrun` absent). Semantic assessment: this is a missing-dependency and missing-module failure, which `gsd_run check tdd-red-evidence` would classify as INVALID_RED (`fixture_or_load_failure`); no assertion in `test_nbrun` ran red. The classifier was not run (no record file was produced).
- **RED, task 3:** 19 of 21 scrub tests failed on planned behaviour (missing flag and roots), plus the sources-file guard test (file absent): 20 red tests (the commit message of 242d40f says 18; the count here is the measured one). Two scrub tests passed in RED because the old code already satisfied them (an invalid family name and a phase 0 allowlist naming a history body both already exit non-zero as the tests expect, the first through argparse); the other guard tests are self-contained functions in the test file over empty trees, so they were green from the start and are proved by their planted-file tests.
- **GREEN:** all tests green after the implementation commits. No REFACTOR commit.

## Deviations from Plan

**1. [Rule 2 - Missing critical functionality] `Results` and `nbrun` hardening beyond the plan text.** `Results.record` also rejects a `cell` that is not a notebook cell id, rejects a duplicate key and rejects infinity (JSON cannot hold it; NaN still becomes null). `nbrun` also points `ALL_PROXY`/`all_proxy` at the dead proxy. Tests added for each. Commit ef0f7b8.

**2. [Rule 3 - Blocking] Tracer verify not re-run in full.** The tracer's first automated check is the pull itself; re-running it would add a second `call` record, break the "exactly one call" rule and spend a second D-12 request. Its `SELF-CHECK OK` from the single real run, plus re-runs of the other two checks (history integrity test, scrub check) after the later tasks, serve as the end-to-end verification. Request count so far in `research/phase1/evidence`: 1 of the phase cap of 300.

**3. Sidecar key list copied, not imported.** `test_history_fixtures.py` carries a literal `SIDECAR_KEYS` set (17 keys) instead of importing it from `research/phase0/tests/test_fixtures_integrity.py`, so it does not depend on another test module being importable.

None of these changes `docs/DECISIONS.md` rows; no deviation from the report or brief.

## Open points for the orchestrator or the owner

- **FRED credit wording (unverified reading).** The recorded FRED notice is "This product uses the FRED API but is not endorsed or certified by the Federal Reserve Bank of St. Louis." This work reads `fredgraph.csv`, not the API, so `sources_and_modifications.md` says "This work is not endorsed or certified by the Federal Reserve Bank of St. Louis" rather than quoting the API notice. Whether that sentence is needed for `fredgraph.csv` use is not stated in the recorded terms.
- **Japan M2 series `MYAGM2JPM189S`** (owner's K25 choice, `copyrighted: citation required`, IMF copyright line) is not in the sources text because its use is tied to K33, which is still open. If a later plan uses it, the sources text needs its citation and the IMF line, and the notebook-sources guard will then need the new canonical text.
- **Packages entering uv.lock.** 46 new packages enter `uv.lock` (for example jupyter-client, pyzmq, ipython, pillow, python-dateutil 4.0.0, tzdata 2026.6). All are reachable from the six by the lock-diff test; provenance on PyPI was not independently re-checked in this plan (D-31 assigned that to the orchestrator).
- The `.pytest_cache` and `__pycache__` directories are gitignored; nothing generated is left untracked.

## Known Stubs

None.

## Threat Flags

None. The only new network surface is one request to `fred.stlouisfed.org` through the recorder, which the plan's threat model (T-2-01) already covers; the kernel runs with a dead proxy (T-2-03), proven by `test_a_notebook_cannot_reach_the_network_through_the_dead_proxy`.

## Self-Check: PASSED

All created files exist and all five commits (8bd9c86, 625eba1, ef0f7b8, 242d40f, 981efef) are ancestors of HEAD; checks listed under Verification were run after the last code commit.
