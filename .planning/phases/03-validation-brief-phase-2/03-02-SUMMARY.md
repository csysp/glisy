---
phase: 03-validation-brief-phase-2
plan: 02
subsystem: research-scaffold
tags: [research, scaffold, notebooks, decisions-lint, d-12]
status: complete

requires:
  - phase: 03-validation-brief-phase-2
    provides: plan 03-01 scaffold (phase2 test tree, scrub coverage, guards, lock-diff)
provides:
  - research/phase2/nbrun2.py, the offline Phase 3 notebook runner that prints and records the protocol, methodology and returns-freeze digests
  - docs/DECISIONS.md Phase 3 section heading and row K70 (the D-12 guard change)
  - per-section DECISIONS lints: Phase 1 and Phase 2 lints stop at the Phase 3 heading, a new Phase 3 lint covers rows from K70
affects: [03-03, 03-04, 03-05, 03-06, 03-12]

actuals:
  tokens: 9500    # chars/4 over the hand-written diff (33.5k chars in three new files, about 3k in K70, about 1k in the two lint edits)
  tasks: 2
  commits: 3      # MEASURED git rev-list --count plan_head_before..HEAD (code commits); the SUMMARY commit follows and is not counted here
plan_head_before: 32cb4ecf7f1c6feaed34e09443c9a1fd3d57c75a
plan_head_after: 0bd845767ba1290c6ebcf034169d83f22a62dc3a

tech-stack:
  added: []
  patterns:
    - the Phase 3 runner imports the argument-driven helpers of research/phase1/nbrun.py unchanged and re-implements everything that reads a Phase 3 constant
    - each DECISIONS lint cuts its block at the first heading of the next phase, so a lint keeps exactly its own scope

key-files:
  created:
    - research/phase2/nbrun2.py
    - research/phase2/tests/test_nbrun2.py
    - research/phase2/tests/test_decisions_phase3.py
  modified:
    - research/phase0/tests/test_decisions_md.py
    - research/phase1/tests/test_decisions_phase2.py
    - docs/DECISIONS.md

key-decisions:
  - "K70 (D-12 guard change) appended to docs/DECISIONS.md under a new Phase 3 heading; rows K1 to K69 untouched"
  - "Lint option B (old lints stop at the Phase 3 heading, new lint from K70) as chosen in the plan"

requirements-completed: []

duration: about 25min
completed: 2026-11-19
---

# Phase 3 Plan 02: Notebook runner and DECISIONS lint scoping Summary

`research/phase2/nbrun2.py` runs Phase 3 percent-format notebooks offline behind a dead proxy and records the protocol, methodology and returns-freeze digests; the two older DECISIONS lints now stop at the Phase 3 heading, a new lint covers rows from K70, and K70 records the D-12 guard change.

## What was run and what it showed

| Check | Result |
|-------|--------|
| `uv run --group research pytest research/phase2/tests/test_nbrun2.py research/phase1/tests/test_nbrun.py -q` | 47 passed (21 new in test_nbrun2.py, 26 in the unchanged Phase 2 runner test) |
| `python -I research/phase2/nbrun2.py <cells> <out.ipynb>` on a one-cell notebook importing `nbrun2` | exit 0 (so the `sys.path` insert for `python -I` and the kernel `PYTHONPATH` work) |
| both older DECISIONS lints, run after the `_split` edit and before touching DECISIONS | 26 passed |
| Phase 3 lint before DECISIONS was edited (RED, committed as 0f91b14) | 4 failed (heading, byte-identity, real rows, K70), 16 planted-text tests passed |
| the three lints after the heading and K70 were appended | 46 passed |
| `git diff --stat -- docs/DECISIONS.md` | 8 insertions, 0 deletions |
| `scrub_check.py --tokens-only docs` | 6 files scanned, 0 hits, exit 0 |
| `research/phase2/tests/test_guards_phase3.py` plus `test_nbrun2.py` | 55 passed |
| acceptance greps | `protocol_sha256` 2, `research/phase2/protocol.toml` 2 in nbrun2.py; `^| K70 |` 1; Phase 3 heading 1; `GSD Phase 3` 1 in each older lint; `^| K69 |` 1 |
| `git diff --stat HEAD -- research/phase1/nbrun.py`; `git ls-files research/phase2/notebooks research/phase2/results` | both print nothing |
| measured hash of DECISIONS before the edit | `d56c3f3b6947c41caf8012a254dad32ffaa25410c017a1a892c00e9a3a598b55`, equal to the value the plan predicted; pinned as `ABOVE_HEADING_SHA256` |

Not run, by the wave rule: the whole fast suite (`pytest -m "not slow"`) and the unscoped whole-tree scrub. The orchestrator runs them after merging the four plans of this wave.

## Deviations from Plan

None. Notes on how the plan's wording was read:

- Task 1 is a tracer, so it was not red-first; tests and runner were written together and run to green once. Task 2 followed RED (0f91b14, 4 real-file failures) then GREEN (0bd8457).
- `print_hashes` checks the methodology digest against `methodology/gli-v1.0.toml.sha256` only when the methodology file exists, as the Phase 2 runner does. The freeze file has no `.sha256` file in this plan's spec, so its digest is printed but not checked against a stored one; `Results.write` records it as `freeze_sha256` (null when the file does not exist).
- The Phase 3 lint reads the two legacy levels from `research/phase1/results/03_diagnostics.json` and a test proves its own source does not type them.
- The Phase 3 lint accepts a `docs/VALIDATION.md § <heading>` citation only when that file exists and has the heading; today the file does not exist, so K70 cites paths.
- The K70 text was composed from the 03-01 summary and from reading `scrub_check.py`, `test_guards_phase3.py` and the lock-diff diff; the six default roots, the seven target ids and the three families in it were each read from those files.

## Auth gates

None.

## Known Stubs

None.

## Threat Flags

None. T-3-06 (dead proxy) is covered by the urllib-inside-the-kernel test; T-3-07 by the raising `print_hashes` and `Results.write`; T-3-08 and T-3-09 by K70, the pinned hash above each heading and the Phase 3 lint's forbidden-name and legacy-level checks.

## Things for the orchestrator and owner

- Nothing for the owner to decide. No open item (K24, K27, K30, K33, K35, the band variant) was touched, and K70 carries no "Open" marker.
- Plan 03-12 extends `test_decisions_phase3.py` with topic and G3 checks, as the plan says. Rows later plans add (K71 onward) are linted by it already.
- A later plan that adds a Phase 3 row citing `docs/VALIDATION.md § ...` must wait until that file and heading exist.
- `nbrun2.Results.write` raises while `research/phase2/protocol.toml` or its `.sha256` is missing. That is intended (D-10): no results file can be written before the protocol is committed.
- Unverified: notebooks that call `print_hashes()` against the real protocol and freeze files, because those files do not exist yet (plans 03-04 and 03-06 create them); the runner was exercised with planted files in `tmp_path` only.
- STATE.md, ROADMAP.md, every frozen path and `research/phase1/nbrun.py` are untouched; nothing was pushed.

## Self-Check: PASSED

- FOUND: research/phase2/nbrun2.py, research/phase2/tests/test_nbrun2.py, research/phase2/tests/test_decisions_phase3.py, docs/DECISIONS.md (K70 present)
- FOUND commits 92398f1, 0f91b14, 0bd8457 (ancestors of HEAD)
