---
phase: 02-notebook-prototype-brief-phase-1
plan: 15
subsystem: research
tags: [research, decisions, phase-gate, owner-gate-g2]

requires:
  - phase: 02-notebook-prototype-brief-phase-1
    provides: PROTOTYPE.md (02-14), frozen methodology and golden manifest (02-05, 02-13), results files (02-09 to 02-12), census files (02-02, 02-03, 02-03b)
provides:
  - docs/DECISIONS.md section "GSD Phase 2 (brief phase 1) results", rows K41 to K66
  - research/phase1/tests/test_decisions_phase2.py (doc-lint for those rows)
  - full phase gate results, one slow-suite failure reported
affects: [gate G2, GSD Phase 3 (brief phase 2, validation)]

actuals:
  tokens: 26000
  tasks: 2
  commits: 3
plan_head_before: 4df9aa5fc3d97497935be5a58287b92bc7b90e53
plan_head_after: d3c8d859bf5d90f17db271939c3fe4c647dddec7

tech-stack:
  added: []
  patterns:
    - decision rows are linted for numbering, three cells, evidence paths and an open marker that is always first

key-files:
  created:
    - research/phase1/tests/test_decisions_phase2.py
  modified:
    - docs/DECISIONS.md

key-decisions:
  - "none taken: every owner item is recorded as Open (owner, G2); K24, K26, K27, K30, K33, the working readings and the met band trigger's proposal are not decided"

requirements-completed: []

duration: about 5 h elapsed including two usage-limit interruptions (the slow suite alone takes 11 min)
completed: 2026-11-18
status: complete
---

# Phase 2 Plan 15: Decisions, full phase gate and gate G2 Summary

**25 new DECISIONS rows (K41 to K66) record every disclosure, working-reading check, finding, deviation and open owner item of brief phase 1, the phase gate is green except one slow notebook re-execution that two other plans own, and work stops at gate G2 for the owner.**

## Status

Tasks 1 and 2 are done and committed. Task 3 (gate G2) is a blocking owner checkpoint and is NOT approved: nothing was pushed or merged, and no server code exists. One gate step is red (see "Phase gate"); it is reported and was not fixed because the cause is in files of plans 02-12 and 02-14.

## Task Commits

1. **Task 1 (tracer): heading, K41, Phase 2 doc-lint** - `1b87715`
2. **Task 2: rows K42 to K66 and the extended lint** - `9a3e28b`
3. **Task 2 follow-up: K53 reworded so the notebook scan of docs is not changed by it** - `d3c8d85`
4. **Task 3: gate G2** - not approved; returned to the orchestrator as a blocking-human checkpoint.

## What the rows cover

Owner decisions already made stay where they were (K25, K28, K29 and the G1 answer K34; K36, K37). The new rows, by kind:

- **Disclosures and working-reading checks (not decisions):** K41 China total assets (PBOC table else BIS, 214 and 73 months, dead 2009 to 2014 pages, 1.235E-6 maximum difference, D-07 history); K42 Japan M2 default and measured effect; K43 ON RRP Wednesday stock; K44 first print and window rules; K45 level constant not relied on; K46 the three `k` values; K47 the "far" rule and its calibration; K48 the six research packages.
- **Open for the owner at G2 (marker first in the Decision cell):** K49 the frozen file and golden set; K50 the met band trigger with its proposal (not applied); K66 the list of owner items still open (approval, working readings, band proposal, K33, the dead PBOC pages, flash and nowcast accuracy, K24, K26, K27, K30).
- **Findings:** K51 correlation trigger not met; K52 the DTWEXBGS variant was run; K53 legacy level check not run (D-11); K55 year-boundary jumps in the China series (including the 2005-12 to 2006-01 seam, and several larger ones the census lists that the G2 document does not name); K56 China M2 single source and the Phase 0 plausibility bands; K63 flash and nowcast accuracy and the uninvestigated 2020-03 misses; K64 diagnostics.
- **Deviations:** K54 the research list of dead PBOC pages was wrong in both directions; K57 the 14-request follow-up budget; K58 calibration and first look ran in one wave; K59 wave shape; K60 the formula-oracle reconciliation fix of 02-08; K61 arithmetic corrections in plan text; K62 working readings added during execution (modes, variants, diagnostics).
- **Record:** K65 publisher obligations under K29 to implement at release (G4).

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug in my own row] K53 added a file to the legacy-level scan.**
- **Found during:** Task 2 (slow suite, `03_diagnostics` re-execution)
- **Issue:** the notebook scans every text file under `docs` for the two legacy levels and records the undated ones; my first K53 quoted them, so the re-execution found five files against three committed.
- **Fix:** K53 no longer quotes the levels (it points to `docs/PROTOTYPE.md § Assumptions and gaps`). The count fell to four.
- **Files modified:** `docs/DECISIONS.md`
- **Committed in:** `d3c8d85`

**2. [Process] The plan's branch assertion was not met literally.** The plan asks for `git branch --show-current` to print `claude/charming-galileo-7m5f3p`. This work ran in an orchestrator-owned worktree on `worktree-agent-a79ab6907f14a34ca` (checked at spawn: not main, not detached, base `4df9aa5`), and I did not switch branches. Reported as observed.

**3. [Process] Plan commit ledger.** Written to `gsd-plan-head-before-02-15` in the worktree git directory; the commit count of 3 is measured from it.

**Total deviations:** 1 auto-fix, 2 process notes. No scope creep; no pre-registered rule, methodology file or other plan's file was touched.

## Phase gate (real output)

Run on the final tree at `d3c8d85` (plus this summary), in the worktree, with `uv run --group research`.

| Step | Result |
|---|---|
| `pytest -q -m "not slow"` | `1004 passed, 6 deselected in 76.09s` |
| `pytest -q -m slow` | **`1 failed, 5 passed, 1000 deselected in 672.74s (0:11:12)`** (RED, see below) |
| `pytest research/phase0/tests -q` | `316 passed in 2.33s` |
| `scrub_check.py` (whole tree) | `scrub check: 877 files scanned, 0 hits`, exit 0 |
| `scrub_check.py --tokens-only docs .planning/phases/02-notebook-prototype-brief-phase-1` | `scrub check: 43 files scanned, 0 hits` |
| `render_call_log.py --check` | exit 0 |
| `freeze.py --check` | `check: 0 difference(s)`, exit 0 |
| `pull_history.count_calls()` | `143` (cap 300) |
| `test ! -d src/gli` | OK, no `src/gli` |
| `git branch --show-current` | `worktree-agent-a79ab6907f14a34ca` (the plan expects `claude/charming-galileo-7m5f3p`; not switched, see deviation 2) |
| `git log -1 --format=%H origin/main` | `3aebb901ad33817819de3dffdd27b0891834e890`, the same before and after; nothing pushed |

The slow suite was first started in an earlier turn and cut off by a usage limit with no result; the run above is the complete rerun after the reset (the same command, started from a clean tree).

### The one red step: `test_re_executing_a_notebook_offline_reproduces_its_committed_results[03_diagnostics]`

```
AssertionError: 03_diagnostics: results.values.legacy_level_check.value.files_naming_a_level_without_a_date: committed length 3, re-executed 4
```

- **Cause:** the notebook (plan 02-12) lists, at run time, the text files under `docs`, `BUILD_BRIEF.md` and `.planning/research` that name a legacy level without a date. The committed results list three (`.planning/research/PITFALLS.md`, `.planning/research/SUMMARY.md`, `docs/GLI-design-report.md`). The generated `docs/PROTOTYPE.md` (plan 02-14, merged after the notebook ran) quotes both levels, so the re-execution finds a fourth. My own K53 was the fifth and is fixed; I confirmed the count is now exactly four by re-running that one test (2.5 s).
- **What it is not:** no number changed. The legacy check is "not run" either way, and the other four notebooks re-executed to their committed results (`5 passed`).
- **Owner of the fix:** plans 02-12 (notebook scan roots, `research/phase1/notebooks/03_diagnostics.cells.py`, `research/phase1/diagnostics.py`) and 02-14 (`docs/PROTOTYPE.md` and its template). Possible fixes, for the orchestrator to choose: make the scan skip the generated document (this changes the notebook and requires re-running it and its results file), or stop the document quoting the two levels as literals. I did not edit either, as the plan forbids editing another plan's files.
- **Consequence:** per the plan the gate is not green and G2 should not be put to the owner until the orchestrator has this closed or has decided to accept it.

## Issues Encountered

- A usage limit stopped the first attempt after the tracer; the worktree was clean at `1b87715` when resumed, and the slow suite was rerun from the start.
- The plan's slow-suite command mixed with a trailing `&` in my first launch did not survive the interruption; the rerun used the harness background mode.

## Known Stubs

None.

## Threat Flags

None. No network call, no new endpoint, no secret; both scrubs clean (T-2-35). Nothing pushed or merged and `origin/main` is unchanged (T-2-33). Owner items are recorded as open and the rows are linted (T-2-34).

## G2 outcome

**Gate G2 answered by the owner on 2026-11-18: option `approve-with-answers`.** GLI v1.0 is frozen as is (`methodology/gli-v1.0.toml`, SHA-256 829b56937576071afc713c6fc68f87c470485a2ae78c8269cf56d068f3800f8c, golden manifest `tests/golden/gli-v1.0/manifest.json`). The owner's answers to the four G2 questions, as given:

| Question | Owner's answer |
|---|---|
| Japan M2 in 2003 (K33) | "Keep frozen default" |
| PBOC months recovered by the follow-up (2002, 2009, 2010) | "Keep BIS x10 for now" |
| The band-trigger proposal (empirical percentiles) | "Carry to Phase 3" |
| Accept as stated for version 1 (multi-select) | "Working readings K38/K40", "Retire 'Fed direct' (K26)", "Flash/nowcast accuracy" |

Not selected, so open with their existing deadlines: China M2 as a single source and the PBOC total-assets time basis (review at G3), K24 (before connectors), K27 and K30 (before any release or published output). Recorded in `docs/DECISIONS.md` rows K67 (record), K68 (decided, row by row) and K69 (still open). The Phase 2 lint tests were updated minimally for the new rows (the checks of "nothing decided" and "last row lists the open items" now apply to K1 to K66, with new checks for K67 to K69).

## Self-Check: PASSED

- `docs/DECISIONS.md` heading and rows K41 to K66 present; `research/phase1/tests/test_decisions_phase2.py` present; this summary present.
- Commits `1b87715`, `9a3e28b` and `d3c8d85` are ancestors of HEAD.
- `STATE.md` and `ROADMAP.md` untouched; `methodology/gli-v1.0.toml` (SHA-256 829b56937576071afc713c6fc68f87c470485a2ae78c8269cf56d068f3800f8c) and `research/phase1/preregistered.toml` unchanged.

---
*Phase: 02-notebook-prototype-brief-phase-1*
*Completed (tasks 1 and 2): 2026-11-18*

## Orchestrator addendum (2026-11-18, after the executor returned)

The slow-suite step recorded above as red (`03_diagnostics` re-execution, 3 against 4 undated files) was closed by the orchestrator in commit `c5f158f`: the notebook was re-executed once with unchanged code, its results file refreshed (the only difference: `docs/PROTOTYPE.md` joined the list), the generated G2 document rebuilt byte-identical, and the deviation recorded in the K53 row of `docs/DECISIONS.md`. Final gate on the merged tree, run by the orchestrator:

- `pytest -q -m slow`: 6 passed, 1004 deselected in 671.04s.
- `pytest -q -m "not slow"`: 1004 passed, 6 deselected in 75.60s.
- whole-tree scrub: 882 files scanned, 0 hits; tokens-only scrub of `docs` and the phase folder: 44 files, 0 hits.
- `freeze.py --check`: 0 difference(s); `render_call_log.py --check`: exit 0; request count 143 of 300; `test ! -d src/gli` holds; build (compileall) ok.
- methodology SHA-256 829b56937576071afc713c6fc68f87c470485a2ae78c8269cf56d068f3800f8c and the pre-registered hash unchanged; `origin/main` still 3aebb90.

Task 3 (gate G2) is still awaiting the owner.

Task 3 (gate G2) is answered: 3 of 3 tasks complete.
