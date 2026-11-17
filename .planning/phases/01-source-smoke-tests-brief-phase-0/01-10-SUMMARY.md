---
phase: 01-source-smoke-tests-brief-phase-0
plan: 10
subsystem: research-decisions
tags: [research, decisions, phase-gate, owner-gate-g1]
status: checkpoint-awaiting-owner

requires:
  - phase: 01-source-smoke-tests-brief-phase-0
    provides: "docs/SOURCES.md, call-log generator and doc-lint (01-09); catalog (01-07); fixtures, evidence and tests of plans 01-01 to 01-08"
provides:
  - "docs/DECISIONS.md section '2026-11-17 - GSD Phase 1 (brief phase 0) results' with rows K15 to K33"
  - "research/phase0/tests/test_decisions_md.py: 9 doc-lint tests for the new rows"
affects: [G1 owner decisions, brief phase 1 planning]

actuals:
  tokens: 6000   # chars/4 over the two changed files (18,515 added bytes in DECISIONS.md, 5,356 bytes of test)
  tasks: 2       # of 3; Task 3 is the blocking owner checkpoint, not yet answered
  commits: 2     # measured: git rev-list --count ${PLAN_HEAD_BEFORE}..HEAD before this SUMMARY commit
plan_head_before: ceccda105569b63e62eb35f9627b38c51b0aa2ea
plan_head_after: 69cc3b418769a85e2209a9d2e23210524231e60a

key-files:
  created:
    - research/phase0/tests/test_decisions_md.py
  modified:
    - docs/DECISIONS.md

key-decisions:
  - "Recorded as DECIDED (owner, 2026-11-17): FRED storing, caching and database clauses accepted (K16). Everything else raised for the owner is recorded as 'Open (owner, G1)' (K24 to K33), none decided by the agent."

requirements-completed: []
---

# Phase 1 Plan 10: Decisions, phase gate and G1 stop Summary

**Eighteen new rows (K16 to K33) in `docs/DECISIONS.md` after the FRED route row K15, with a doc-lint test that freezes K1 to K14 by SHA-256, and a green phase gate; work stops at gate G1 for the owner.**

Status: **checkpoint-awaiting-owner, 2 of 3 tasks complete.** Task 3 (gate G1) is a blocking-human decision and has not been answered. Nothing was pushed or merged.

## Tasks

| Task | Name | Commit | Files |
|---|---|---|---|
| 1 (tracer) | Phase heading, FRED route row K15, doc-lint | `9220e6e` | `docs/DECISIONS.md`, `research/phase0/tests/test_decisions_md.py` |
| 2 | Remaining decision and deviation rows, phase gate | `69cc3b4` | `docs/DECISIONS.md`, `research/phase0/tests/test_decisions_md.py` |
| 3 | Gate G1 owner review | none | decision only, awaiting owner |

## What was recorded in docs/DECISIONS.md

| Row | Kind | Subject |
|---|---|---|
| K15 | decided on evidence, owner can override | FRED route: this container (FRED API v2 or `fredgraph.csv` for current values, ALFRED for vintages); deployed service (FRED API v1, key from environment or mounted file, redaction rule). Environment fact stated as observed: the glisy environment has no FRED key, no FRED API call was made in it, and it is not claimed that the key route works from this session |
| K16 | decided (owner, 2026-11-17) | FRED storing, caching and database clauses (Prohibitions item (p), FRED API item (l)) accepted; FRED stays as designed; K14 not reopened |
| K17 to K19 | decisions | research tooling and no `src/gli` (D-08); fixture format (D-11); reading of "twelve inputs" copied from the catalog |
| K20 to K23 | deviations from the report | PBOC source is the Chinese-site table; BIS `WS_CBTA` is monthly, role unchanged; FRED vintages come through ALFRED here; the unit switch is on `WTREGEN`, not `WDTGAL` |
| K24 to K33 | Open (owner, G1) | HTTP client; Japan M2 start; Fed direct fallback; ICE terms and the constant; PBOC terms not located; BOJ, ECB and NY Fed notice duties; FRED plain-language scraping line; licensing of real-data goldens; whether a pure `gli.core` is server code; inputs without a full source chain and unknown time bases |

Every Reason cell cites a `SOURCES.md` section and, for all but one, existing fixture paths; the doc-lint checks every cited fixture path exists.

## Phase gate (all run in this worktree, real output)

| Command | Result |
|---|---|
| `uv run --group research pytest research/phase0/tests -q` | `293 passed in 2.52s` |
| `uv run --group research python -I research/phase0/scrub_check.py` | `scrub check: 436 files scanned, 0 hits` (the ALLOWED lines are publisher-authored identifiers allowlisted by SHA-256); exit 0 |
| `uv run --group research python -I research/phase0/scrub_check.py --tokens-only docs .planning/phases/01-source-smoke-tests-brief-phase-0` | `scrub check: 28 files scanned, 0 hits`; exit 0 |
| `uv run --group research python -I research/phase0/render_call_log.py --check` | no output other than a uv deprecation warning; exit 0 |
| `test ! -d src/gli` | passes (no `src/gli` directory) |
| `git branch --show-current` | `worktree-agent-abf41ebd8a2e6ebff` (see Deviations: the plan expects `claude/charming-galileo-7m5f3p`) |

Fixtures recorded: 212 sidecars under `tests/fixtures/` (207 with a stored body, 5 with the body withheld), per `docs/SOURCES.md`.

Guard mutation run: renaming the K14 row id made `test_rows_above_heading_are_unchanged` and `test_row_ids_continue_from_k14_without_gaps` fail; the file was restored from a copy and the tests pass again.

## Deviations from Plan

1. **[Environment] Branch name.** The plan says to stay on `claude/charming-galileo-7m5f3p` and the gate step expects `git branch --show-current` to print it. This run executes in an orchestrator-owned worktree on `worktree-agent-abf41ebd8a2e6ebff`, based on `ceccda1`, and I must not switch branches. The branch assertion in Task 2's verify therefore reads a different name; every other gate check passed. The orchestrator decides how the branch reaches the feature branch. Nothing was pushed or merged.
2. **[Owner decision] Extra row K16.** The plan's Task 1 names only K15; the owner's decision of 2026-11-17 on the FRED storing and caching clauses was to be recorded by this plan (RESUME-LOG, SOURCES.md), so it is K16 and the rest continue from K17. Recorded as decided, with the alternatives the owner did not choose.
3. **[Rule 1 - Bug, own mistake] Stray backup file.** For the guard mutation I copied `docs/DECISIONS.md` to a path that resolved to `/d.bak` (an empty `TMPDIR`), restored the file from it, and the safety check then refused my `rm /d.bak`. The restore was verified (K14 present, K14x absent, 9 tests pass, `git status` clean apart from the intended changes). `/d.bak` is outside the repository; remove it with `rm /d.bak` if it is still there.
4. **[Scope] Test extended in Task 2.** `test_decisions_md.py` gained three tests (open-marker rows, owner-decided FRED row, deviation coverage) beyond the four-plus the plan asks for; 9 tests in all.

Total deviations: 4 (none changes scope).

## Known Stubs

None.

## Threat Flags

None. No network calls, no package installs and no new endpoints in this plan.

## G1 outcome

**Not yet answered.** Gate G1 (Task 3, `gate="blocking-human"`) is returned to the orchestrator for the owner. Options: `approve`, `approve-defer`, `redirect`. The owner's reply and answers are to be copied verbatim here when received.

## Self-Check: PASSED

- `docs/DECISIONS.md`, `research/phase0/tests/test_decisions_md.py` exist; commits `9220e6e` and `69cc3b4` are on HEAD.
- `grep -c '^| K15 |'` = 1, `grep -c 'brief phase 0) results'` = 1, `grep -c '^| K14 |'` = 1, 18 rows K16 to K33, 10 rows with `Open (owner, G1)`.
- STATE.md and ROADMAP.md untouched; nothing pushed or merged.
