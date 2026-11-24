---
phase: 04-core-service-brief-phase-3
plan: 16
subsystem: service
tags: [service, phase-gate, exit-test, decisions, evidence, d-09]
status: complete

requires:
  - phase: 04-core-service-brief-phase-3
    provides: "04-02 DECISIONS lint and K113 to K121, 04-12 backfill, 04-13 runner, 04-14 override and canary, 04-15 verify and read operations"
provides:
  - "tests/service/test_svc_phase_gate.py: verb completeness, route evidence, frozen trees, methodology hash, import direction"
  - "docs/DECISIONS.md rows K122 to K138 (implementation decisions, deviations, exit-test evidence, open owner items)"
  - "tests/service/test_svc_decisions.py: PHASE4_TOPICS, row-range, last-row and no-decided checks with planted teeth"
  - "04-VALIDATION.md signed off with the observed gate results"
affects: [phase 5 (interfaces and packaging), owner merge of the feature branch (D-09)]

actuals:
  tokens: 10400   # chars/4 over the 41,562 added characters of the five files this plan changed
  tasks: 3
  commits: 3
plan_head_before: ba76afb1811030cc004a2e26948f8634c3d3d06a
plan_head_after: 48cb5d8

tech-stack:
  added: []
  patterns:
    - "the exit test is run from the command line on a scratch store outside the repository and its output is quoted, not summarised"
    - "DECISIONS rows cite evidence paths that exist; a topic lint requires each implementation topic in some row from K122"

key-files:
  created:
    - tests/service/test_svc_phase_gate.py
  modified:
    - docs/DECISIONS.md
    - tests/service/test_svc_decisions.py
    - .planning/phases/04-core-service-brief-phase-3/04-VALIDATION.md
    - .planning/phases/04-core-service-brief-phase-3/COVERAGE.md

key-decisions:
  - "A manual route (pboc:manual) is the one enabled route allowed to name no fixture: it takes a table the operator downloaded, and its tests use the recorded balance sheet and money supply files"
  - "The ratio-scope exception for us_on_rrp, the BOJ history role stored as primary with a flag, and the refetch interval counting failed fetches are listed in K138 for owner review, not decided"

requirements-completed: [RD-1, RD-2, RD-3, RD-4, RI-3, RI-4, RS-1, RS-2, RO-3, RQ-1]

duration: about 75min of wall clock (the research slow suite took 19min of it, in the background)
completed: 2026-11-24
---

# Phase 4 Plan 16: Exit test, full gate and DECISIONS K122 to K138 Summary

**The Phase 4 exit test ran from the command line on a scratch store: `gli backfill --policy latest --recorded-history` stored 152 final backfill prints that equal the golden `expected_monthly.csv` rows exactly (worst difference 0), `gli verify`, `gli verify --replay` and `gli verify --goldens` report 0 mismatches, and a copy with one score changed makes `gli verify` exit 1 naming print 100 and field `score`; the full gate is green and DECISIONS holds K122 to K138.**

## Start state (D-09)

- `git rev-parse origin/main` at the start: `42d23f97ab618cc80be46d446cf5d0dd71bda595`; at the end: `42d23f97ab618cc80be46d446cf5d0dd71bda595` (same). Nothing was pushed, merged or opened as a pull request.
- `git rev-parse HEAD` at the start: `ba76afb1811030cc004a2e26948f8634c3d3d06a` (branch `worktree-agent-a9217b6a0764f3f44`).

## Exit test, observed (Task 1)

Run from the worktree root with `uv run --group research gli ...`, the real clock (2026-11-24), no network, store `exit16/gli.db` under the session scratchpad (outside the repository). The recorded-history root, the methodology and the golden directory are the worktree's own paths (see Deviation 1).

| # | Command | Exit | Key output |
|---|---------|------|------------|
| 1 | `gli backfill --policy latest --recorded-history . --db <scratch>/gli.db --methodology methodology/gli-v1.0.toml --json` | 0 (66 s) | `recorded_payloads: 59`, `prints_stored: 152`, `prints_existing: 0`, `first_period: 2014-01`, `last_period: 2026-08`, `live_from_period: 2026-09`, `not_computable: []`, `source_problems: []`, `origin: backfill`, `policy: latest`, vintage basis text "this is a back-test ...", the back-test note and the standing line |
| 2 | `gli verify --db ... --json` | 0 | `{"checked_prints": 152, "checks": ["schema", "payloads", "methodology", "prints"], "mismatch_count": 0, "summary": true}` |
| 3 | `gli verify --replay --db ... --json` | 0 (63 s) | `checked_prints: 152`, checks add `replay`, `mismatch_count: 0` |
| 4 | `gli verify --goldens tests/golden/gli-v1.0 --db ... --json` | 0 | `checked_prints: 152`, checks add `goldens`, `mismatch_count: 0` |
| 5 | `gli latest --db ... --json` | 0 | print 152, kind final, ref_period 2026-08, origin backfill, policy latest, asof 2026-10-27, score 29.678520021846232, band Tightening, `degraded: false`, back-test note, standing line; regime Neutral since 2025-04 on "backfill finals ... fewer than two live official months exist (0)" |
| 6 | scratch script (not committed) comparing stored scores and bands with `tests/golden/gli-v1.0/real/expected_monthly.csv` from 2014-01 | n/a | `golden months with a score from 2014-01: 153; stored: 152; equal (score 1e-9 relative, band): 152; worst abs diff 0.000e+00; not stored: ['2026-09']` |
| 7 | backup-API copy, then through a raw sqlite3 connection: drop `print_no_update`, `update print set score = score + 0.5 where print_id = 100`, recreate the trigger from its `sqlite_master` text; `gli verify --db <corrupt copy> --json` | 1 | `print 100 (2022-04): score 16.395603982363877 -> 16.895603982363877`; finding `{"expected": 16.895603982363877, "field": "score", "got": 16.395603982363877, "kind": "final", "print_id": 100, "ref_period": "2022-04"}`; summary `mismatch_count: 1` |

What this shows and what it does not: 152 of the 153 golden months (2014-01 to 2026-09) are reachable at the real clock; 2026-09 has its rule Final date on 2026-11-27, so the service correctly refuses it today. The 153-month comparison is covered by the slow test below (it runs with a fake clock after that date).

## Verify commands of the plan (observed)

| Command | Result |
|---------|--------|
| Task 1: `pytest tests/service/test_svc_phase_gate.py -q` | `21 passed in 0.66s` |
| Task 2: `pytest tests/service/test_svc_decisions.py research/phase2/tests/test_decisions_phase3.py research/phase1/tests/test_decisions_phase2.py research/phase0/tests/test_decisions_md.py -q` | `113 passed in 1.36s` |
| Task 2 acceptance: `grep -c '^| K138 |' docs/DECISIONS.md` | `1`; `grep -c PHASE4_TOPICS tests/service/test_svc_decisions.py` prints `4` (at least 2); `scrub_check.py --tokens-only docs/DECISIONS.md` `1 files scanned, 0 hits`, exit 0 |
| Task 3: `pytest -q -m "not slow"` | `2468 passed, 2 skipped, 19 deselected in 373.16s (0:06:13)`, exit 0 |
| Task 3: `pytest -q -m slow tests/service` | `1 passed, 814 deselected in 133.18s (0:02:13)`, exit 0 |
| Task 3: scrub default | `scrub check: 1018 files scanned, 0 hits`, exit 0 (no `HIT` or `BAD-ALLOWLIST` line) |
| Task 3: scrub `--tokens-only src/gli` | `98 files scanned, 0 hits`, exit 0 |
| Task 3: scrub `tests/fixtures_service` | `7 files scanned, 0 hits`, exit 0 |
| Task 3: `research/phase1/freeze.py --check` | `check: 0 difference(s)`, exit 0 |

## Full gate (every command with its exit code)

| Command | Exit | Result |
|---------|------|--------|
| `uv lock --check` | 0 | `Resolved 75 packages` |
| `uv run --group research python -m compileall -q research/phase0 research/phase1 research/phase2 src` (build command) | 0 | no output |
| `uv run --group research pytest -q -m "not slow"` | 0 | 2468 passed, 2 skipped, 19 deselected |
| `uv run --group research pytest -q -m slow tests/service` | 0 | 1 passed (153-month golden backfill) |
| `uv run --group research pytest -q -m slow research` | 0 | `18 passed, 1629 deselected in 1132.65s (0:18:52)` (run in the background) |
| `uv run --offline --group research pytest tests/service -q -m "not slow and not canary"` (quick command of 04-VALIDATION.md) | 0 | 839 passed, 3 deselected in 257.73s |
| scrub default / `--tokens-only src/gli` / `tests/fixtures_service` / `--tokens-only docs/DECISIONS.md` / `--tokens-only .planning/phases/04-core-service-brief-phase-3` | 0 each | 1018, 98, 7, 1, 38 files scanned, 0 hits (the phase-folder scrub was repeated after this summary was written: 39 files scanned, 0 hits, exit 0) |
| `research/phase1/freeze.py --check` | 0 | `0 difference(s)` |
| `research/phase2/freeze_returns.py --check` | 0 | `2 files identical to a fresh build (end month 2026-09)` |
| `research/phase2/build_validation_doc.py --check` | 0 | prints nothing (0 differences) |
| `pytest -q research/phase2/tests/test_protocol_order.py` | 0 | `33 passed` |
| `sha256sum methodology/gli-v1.0.toml` | 0 | `829b56937576071afc713c6fc68f87c470485a2ae78c8269cf56d068f3800f8c` (unchanged) |
| `git diff --stat 4f54bfc -- research/phase1/liqindex research/phase1/liqio tests/oracle tests/golden methodology` and the same for `tests/fixtures tests/fixtures_history tests/fixtures_returns` | 0 | empty (asserted by `test_svc_phase_gate.py`) |
| `git rev-parse origin/main` | 0 | `42d23f97ab618cc80be46d446cf5d0dd71bda595`, equal to the start value |

Not run: Python 3.14 and the Alpine image (the environment has CPython 3.13.18); `ruff` and `mypy` (not part of this line's gate); the live canary and any live backfill (no key, D-07, nothing live in this phase).

## What was built

- `tests/service/test_svc_phase_gate.py` (21 tests): the seven verbs import with `<prefix>_arguments` and `<prefix>_main` and `gli --help` lists them; every enabled connector route names fixtures that exist (a file, a directory with a file in it, or a glob) and every disabled route carries a reason; a teeth test for the fixture check; the frozen code and data trees equal the planning commit `4f54bfc` (skipped only if that commit is absent); the methodology SHA-256 equals its sidecar and the golden manifest; no `src/gli` file imports a research module (the guard function of `test_svc_guards.py` is re-run by import).
- `docs/DECISIONS.md` K122 to K138 as the plan listed them. Numbers come from the SUMMARYs and from the commands above. The two rows the owner must answer, K126 and K128, and the closing K138 start with "Open (owner, later gates)"; nothing the owner must decide is decided.
- `tests/service/test_svc_decisions.py`: `PHASE4_TOPICS` (20 topics, each in some row from K122), ids consecutive from K113 to K138, last row open and naming D-07, K126, K128, G4 and D-09, no row starting "Decided (owner"; each check has planted teeth (every topic dropped in turn is reported).
- `04-VALIDATION.md`: all 32 rows green, Wave 0 ticked, `status: complete`, `wave_0_complete: true`, `nyquist_compliant: true`, an "Observed" table.

## Deviations from Plan

**1. [Rule 3 - plan defect, path] Task 1 names the main checkout.** The plan's commands use `/home/user/glisy` as the recorded-history root, the golden directory and the methodology path. The worktree guard (`worktree-path-safety.md`, step 0c) says a command naming the main checkout verifies the wrong tree. The commands were run with the worktree-relative equivalents (`.`, `tests/golden/gli-v1.0`, `methodology/gli-v1.0.toml`), which is the same data at the same commit (the frozen trees are identical to the planning commit). Recorded rather than silently rewritten; the plan text itself was not edited.

**2. [Rule 2 - correctness] The route-evidence check handles directory and glob fixture specs and exempts the manual route.** Four enabled routes name a directory (`tests/fixtures_service/fred_v1/`) or a glob (`v2_rel17_*.json`), and `pboc:manual` names none (it takes an operator-supplied table). The check resolves directories and globs, and a test pins that `pboc:manual` is the only enabled route without a fixture. If the owner wants a recorded fixture on that route, `pboc.py` would name one.

**3. [Rule 1 - stale evidence] `COVERAGE.md` corrected (a file outside the plan's list).** The wave-3 notes ask this plan to correct it: two rows said no recorded data response exists for the `ECBASSETSW` and `JPNASSETS` mirrors and that v2 release ids were never recorded. Recorded files `v2_rel20_*`, `v2_rel21_*`, `v2_rel266_*`, `v2_rel271_*` and `v2_rel379_*` exist. The rows stay OPT-OUT with the real reasons (K31 and K37 copyright tags; K68 item 4 names only release 17); K134 records it.

**4. [Interpretation] The plan commit ledger file could not be written.** Writing into the shared `.git/worktrees/...` directory was refused by the sandbox, so `commits:` was counted against the known base commit `ba76afb` instead (`plan_head_before`), which is the value the ledger would hold. The count is 3 task commits; this SUMMARY is committed separately.

**5. [Wording] Rows carry the extra findings of earlier waves inside the planned rows.** The plan fixes K122 to K138; the revision convention, the keyless-route cut, the replay order and wrappers, the Treasury gap, the BOJ history role and the ON RRP ratio scope were folded into K125, K128, K130, K131, K134, K136 and K138 rather than given extra ids.

**6. [Not met] The 04-VALIDATION "feedback latency under 120 s" item.** The quick command takes 257.73 s and the whole fast suite 373.16 s here. The item is left unticked and says so; `nyquist_compliant: true` is set as the plan instructs.

TDD note: the plan marks no task `tdd="true"`. The new checks have teeth tests (planted route, fixture spec, topic and last-row cases), and the exit test shows a failing verify on the corrupted copy.

## Known Stubs

None.

## Threat Flags

None. The plan's register holds: T-4-62 (the exit test is quoted from commands run, K137 states only observed numbers), T-4-63 (origin/main equal at start and end, no push, merge or pull request), T-4-64 (tokens-only scrub of DECISIONS and the phase folder, default scrub of fixtures, 0 hits), T-4-65 (frozen trees empty against `4f54bfc`, freeze checks 0 differences), T-4-SC (no package added, lock check ok).

## Notes for the owner and for later phases

- Work is on the feature branch for the owner to merge (D-09). Open items are in K138; the vintage policy of the one live backfill (K126) and the keyless FRED route (K128) are the two that need an answer before the key is added.
- A live backfill must run on a fresh store (K126: `latest` and `us_pit` sets cannot share one).
- The tokens-only scrub over `tests/service` flags a `.pyc` of the conftest constant (a 32-character constant folded by the compiler); the gate scrub is over `src/gli`, which is clean.

## Self-Check: PASSED

- Files present: `tests/service/test_svc_phase_gate.py`, `docs/DECISIONS.md` (K138 row present), `tests/service/test_svc_decisions.py` (PHASE4_TOPICS), `.planning/phases/04-core-service-brief-phase-3/04-VALIDATION.md`, `.planning/phases/04-core-service-brief-phase-3/COVERAGE.md`.
- Commits on the branch: 829d74f (gate test), e9d2506 (DECISIONS, lint, COVERAGE), 48cb5d8 (validation).
- STATE.md and ROADMAP.md untouched; frozen trees unchanged; origin/main unchanged; nothing pushed.
