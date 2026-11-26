---
phase: 05-interfaces-and-packaging-brief-phase-4
plan: 16
subsystem: phase-gate
tags: [phase-gate, exit-test, decisions, evidence, g4, d-01, d-02, d-09]
status: complete
tasks_completed: "3 of 4 (task 4 is the blocking-human G4 checkpoint, not attempted)"

requires:
  - phase: 05-interfaces-and-packaging-brief-phase-4
    provides: plans 05-01 to 05-15 (operations layer, adapters, scheduler, webhook, image files, docs)
provides:
  - "tests/service/test_svc_phase5_gate.py: interface table across registry, REST, MCP (both eras) and CLI; standing line on every response model; stored charts on live official prints only; D8 and D10 guards; frozen trees since bed97b0; methodology hash; Dockerfile digest recorded in DECISIONS; build script references"
  - "docs/DECISIONS.md rows K156 to K167 (K167 is the open G4 owner row)"
  - "tests/service/test_svc_decisions_p5.py: PHASE5_TOPICS, last-row and no-decided checks"
  - "05-VALIDATION.md closed (rows green except the manual G4 row)"
affects: [G4 owner review, phase 6 parallel run]

requirements-completed: [RA-1, RA-2, RA-3, RO-1, RO-2, RO-4]

key-decisions:
  - "Rows K156 to K166 record what was built, the guard changes, the observed exit-test evidence and what is not done; K167 lists the open owner items and records none as decided"

actuals:
  tokens: 21000   # chars/4 over the files written (about 84,000 characters across the test files, the DECISIONS rows and the validation edits)
  tasks: 3
  commits: 3      # measured: git rev-list --count abdffe5dcbe4f909da0400abcd7383845ab6dd21..HEAD before this SUMMARY commit
plan_head_before: abdffe5dcbe4f909da0400abcd7383845ab6dd21
plan_head_after: f7f643e2e03384a8f330ebef38d97aa59b01987d

duration: about 1 h 40 min
completed: 2026-11-26
---

# Phase 5 Plan 16: Phase gate, exit-test evidence and G4 hand-off Summary

**The first half of the Phase 5 exit test was run from the command line on loopback HTTP and stdio (MCP smoke ok in both protocol eras on both transports), the full gate is green, DECISIONS continues from K156 to K167 ending with the open G4 owner items, and work stops at gate G4 with the second half (the image on a host) recorded as not done.**

Tasks 1 to 3 were executed. Task 4 (the blocking-human G4 checkpoint) was NOT attempted, as instructed: no host was touched, `scripts/build-and-check.sh` was not run, no `docker` command was run, and nothing was pushed or merged.

## Start and end markers (D-09)

- `git rev-parse origin/main` at start: `42d23f97ab618cc80be46d446cf5d0dd71bda595`; at the end: `42d23f97ab618cc80be46d446cf5d0dd71bda595` (unchanged).
- Worktree HEAD at start: `abdffe5dcbe4f909da0400abcd7383845ab6dd21` on `worktree-agent-ae85eb0d54bd85d68`.

## Task 1: the exit test's first half, observed from the command line

All of it ran in this build container, with a scratch store under the session scratchpad (outside the repository), no network and the server bound to 127.0.0.1 only.

| Step | Command (abridged) | Exit | Key output |
|------|--------------------|------|------------|
| Seed | `gli backfill --policy latest --recorded-history <repo> --from 2026-07 --to 2026-09 --db <scratch>/gli.db --methodology methodology/gli-v1.0.toml --json` | 0 | `prints_stored: 3`, `months_requested: 3`, `not_computable: []`, `source_problems: []`, `recorded_payloads: 59` |
| Serve | `gli serve --db <scratch>/gli.db --methodology methodology/gli-v1.0.toml --no-scheduler --port 18080` (background) | n/a | stderr `gli serve: listening on http://127.0.0.1:18080 (scheduler off)`; `/healthz` answered `{"ok":true,"scheduler":{"enabled":false},...}` on the first poll |
| HTTP smoke | `python scripts/mcp_smoke.py --url http://127.0.0.1:18080/mcp --mode both` | 0 | `mcp smoke: ok (streamable-http, auto)` and `mcp smoke: ok (streamable-http, legacy)` |
| REST vs CLI | `curl /v1/latest` against `gli latest --json` on the same store, parsed JSON compared | 0 | `REST==CLI parsed JSON equal: True`, prints `[('final', '2026-09')]` |
| Foreign Host | `curl -H 'Host: evil.example' -X POST /mcp` | 0 | HTTP `421` |
| No token | `curl -X POST /v1/runs -H 'Content-Type: application/json' -d '{}'` | 0 | HTTP `401` |
| Stop | `pkill` of the `gli serve` process | n/a | process gone, port 18080 closed (`curl` to `/healthz` failed) |
| Stdio smoke | `python scripts/mcp_smoke.py --stdio --mode both -- <repo>/.venv/bin/python -m gli mcp --db <scratch>/gli.db --methodology <repo>/methodology/gli-v1.0.toml` | 0 | `mcp smoke: ok (stdio, auto)` and `mcp smoke: ok (stdio, legacy)` |

After the run `pgrep` showed no `gli serve` or `gli mcp` process, and `git status --porcelain` listed nothing outside the plan's files (the scratch store is in the scratchpad). Binding 127.0.0.1 was not refused in this container, so no transport fell back to the offline smoke test. Curl was called with `--noproxy '*'` because the container routes outbound HTTPS through a proxy; the smoke script needed no proxy setting.

Gate test `tests/service/test_svc_phase5_gate.py` (commit `55a55db`): `uv run --group research pytest -q tests/service/test_svc_phase5_gate.py tests/service/test_svc_mcp_smoke.py tests/service/test_svc_contract_surfaces.py tests/service/test_svc_schema_parity.py` gave `87 passed in 38.74s` (first run `1 failed, 86 passed`: the REST route comparison picked up the `/v1/{path:path}` fallback route; the test now compares only registry-named routes and asserts that the only other `/v1` routes are the chart asset route and the fallback). `grep -c PLANNING_COMMIT` prints 5 (needs at least 2).

The exit test's SECOND half, "the image runs on the chosen host", is NOT done and NOT marked passed.

## Task 2: DECISIONS rows and the topic lint

Commit `9eb14a9`. Rows K156 to K167 appended under the Phase 5 heading: K156 operations layer, K157 and K158 guard changes (fixtures_service guard; the verb lists of `test_svc_phase_gate.py`, `test_svc_cli.py`, `test_svc_ops_cli.py`), K159 digest as re-read plus the container bind reading, K160 webhook client, K161 scheduler rules, K162 stored charts, K163 error and exit codes, K164 MCP mount and bounds, K165 exit-test evidence, K166 not done and not claimed, K167 `Open (owner, G4)`. Facts in the rows come from the plan SUMMARYs, RESUME-LOG and the commands above. The Dockerfile digest check was added to the gate test in this commit (it needs K159).

Verify: `uv run --group research pytest -q tests/service/test_svc_decisions_p5.py tests/service/test_svc_decisions.py research/phase2/tests/test_decisions_phase3.py research/phase1/tests/test_decisions_phase2.py research/phase0/tests/test_decisions_md.py tests/service/test_svc_phase5_gate.py` gave `158 passed in 12.06s`. `grep -c '^| K167 |' docs/DECISIONS.md` prints 1; `grep -c PHASE5_TOPICS` prints 2; `scrub_check.py --tokens-only docs/DECISIONS.md` reports 0 hits.

## Task 3: the full gate (2026-11-26)

| Command | Exit | Summary line |
|---------|------|--------------|
| `uv lock --check` | 0 | `Resolved 88 packages` |
| build command `python -m compileall -q research/phase0 research/phase1 research/phase2 src` | 0 | no output |
| `pytest -q -m "not slow"` | 0 | `3171 passed, 2 skipped, 19 deselected in 549.00s (0:09:08)` |
| `pytest -q -m slow tests/service` | 0 | `1 passed, 1541 deselected in 130.65s (0:02:10)` |
| `scrub_check.py` (default) | 0 | `1018 files scanned, 0 hits` |
| `scrub_check.py --tokens-only src/gli` | 0 | `188 files scanned, 0 hits` |
| `scrub_check.py tests/fixtures_service` | 0 | `10 files scanned, 0 hits` |
| `scrub_check.py --tokens-only docs/DECISIONS.md docs/README.md docs/RUNBOOK.md docs/SKILL.md` | 0 | `4 files scanned, 0 hits` |
| `scrub_check.py --tokens-only .planning/phases/05-interfaces-and-packaging-brief-phase-4` | 0 | `38 files scanned, 0 hits` (re-run after the validation edit) |
| `research/phase1/freeze.py --check` | 0 | `check: 0 difference(s)` |
| `research/phase2/freeze_returns.py --check` | 0 | `freeze check: 2 files identical to a fresh build (end month 2026-09)` |
| `research/phase2/build_validation_doc.py --check` | 0 | no difference reported |
| `pytest -q research/phase2/tests/test_protocol_order.py` | 0 | `33 passed in 6.60s` |
| `sha256sum methodology/gli-v1.0.toml` | n/a | `829b56937576071afc713c6fc68f87c470485a2ae78c8269cf56d068f3800f8c`, equal to the sidecar and to the value in the plan |
| `git diff --stat bed97b0 -- methodology tests/golden tests/oracle tests/fixtures tests/fixtures_history tests/fixtures_returns research docs/PROTOTYPE.md docs/VALIDATION.md` | 0 | only `research/phase1/tests/test_lock_diff.py` and `research/phase2/tests/test_stack_phase3.py` (the guard edits of K141 and K142, plan 05-01); the frozen trees themselves are empty (also asserted by the gate test) |
| `git diff --stat bed97b0 -- docs` | 0 | additive only: DECISIONS (rows K140 onward), README, RUNBOOK, SKILL |
| `git rev-parse origin/main` | 0 | `42d23f97ab618cc80be46d446cf5d0dd71bda595` (unchanged) |

Python 3.14 (D-01, best effort): CPython 3.14.6 was not installed; `uv python install 3.14` fetched it into uv's user directory (outside the repository). `UV_PROJECT_ENVIRONMENT=<scratch>/venv314 uv run --python 3.14 --group research pytest -q -m "not slow" tests/service` gave `1534 passed, 2 skipped, 1 deselected in 430.57s (0:07:10)`. Not run under 3.14: the root suite, the slow suite, and the image's own interpreter (3.14.10). The repository `.venv` (CPython 3.13.18) was not touched.

`05-VALIDATION.md` (commit `f7f643e`): every row green except `05-16-T4`, which stays pending (manual G4); Wave 0 and the sign-off boxes ticked; frontmatter `status: complete`, `wave_0_complete: true`, `nyquist_compliant: true` (`grep -c 'nyquist_compliant: true'` prints 1).

## G4 outcome: pending owner

Task 4 was not attempted. Nothing was run on any host. Gate G4 (brief section 9) is waiting for the owner, in plain language:

**Built and proven here.** The eight operations with the same names and JSON on REST, MCP and the CLI (contract test; the gate test compares the report's interface table with the registry, the REST routes, the MCP tools in both protocol eras and the CLI verbs); OpenAPI and MCP schemas from the same models (parity test with a planted drift); the standing line in every response; the webhook and the chart page; the bearer token on the one privileged operation, with a foreign Host answering 421 and a run without a token 401 (both observed above); the scheduler; the dead-man state on `/v1/freshness` proven with a fake clock; the stored SVG per live preliminary and final print, checked by `gli verify`; the static image checks and the wheel matrix for both architectures. The MCP smoke test passed on both transports in both protocol eras (above).

**Not done and not claimed.** The second half of the exit test (the image running on the chosen host); the real image build for x86-64 and ARM64; the SQLite version check inside the image; Tailscale Serve; the OpenClaw registration and skill-file install; the live canary; the one live ALFRED backfill; webhook delivery to a real receiver.

**For the owner to review.** K149 (a run ending ok or partial counts as alive; partial also sends a failure notice); the container bind reading in K159 (0.0.0.0 inside the container, published on 127.0.0.1 only); the defaults K146 to K154. The 13 packages added to the lock (fastapi, uvicorn, mcp and ten dependencies, K141 and K145), the base image digest as re-read (`sha256:5862d971...ab67`, K159) and the pinned uv version (0.11.32, K152).

**Needed from the owner.** The host (the AI box or the OpenClaw machine), its CPU architecture and memory; the tailnet name for `GLI_ALLOWED_HOSTS` and whether Serve on 443 is wanted (A1); the OpenClaw registration details (A2); the webhook URL and auth mode (bearer or HMAC); the FRED key, as an environment variable or a mounted file on the host, never in chat or the repository; approval to run `scripts/build-and-check.sh` on the host. The merge to main stays with the owner (D-09).

Owner reply: none yet (the checkpoint was not presented by this run).

## Deviations from Plan

**1. [Rule 3 - Blocking] Gate-test route comparison widened to ignore the `/v1` fallback**
- **Found during:** Task 1
- **Issue:** the first version of the REST-route comparison counted every `APIRoute` under `/v1/`, which includes the catch-all `/v1/{path:path}` fallback and the chart asset route, so the interface-table comparison failed.
- **Fix:** compare routes by registry operation name, and separately assert that the only other `/v1` routes are exactly the chart asset route and the fallback.
- **Files modified:** `tests/service/test_svc_phase5_gate.py`
- **Commit:** `55a55db`

**2. [Ordering] The Dockerfile-digest test was added in Task 2, not Task 1**
- The plan says the check runs "after Task 2"; adding it in Task 1 would have left the Task 1 verify red. It joined the gate test in the Task 2 commit (`9eb14a9`) together with K159.

**3. [Ledger] The plan-head ledger file was not written**
- The worktree guard refused the shell command that wrote `gsd-plan-head-before-05-16` under the git directory. `plan_head_before` is the worktree base recorded by the branch check (`abdffe5...`) and `commits: 3` was measured with `git rev-list --count` against it.

**Total deviations:** 3 (one Rule 3 test fix, two process notes). **Impact:** none on results.

## Known Stubs

None found in the files this plan created or changed.

## Threat Flags

None: no new network endpoint, auth path or schema was added by this plan (it adds tests, DECISIONS rows and validation records). The loopback server used for the smoke ran only on 127.0.0.1 against a scratch store and was stopped.

## Unverified

- The hover script on the chart page was not run in a browser, and the explain revision effect was never non-zero in a test (carried from the earlier plans).
- Everything in K166 and K167: image, Tailscale, OpenClaw, canary, live backfill, webhook receiver.
- The slow service suite holds a single test; the 19 slow tests outside `tests/service` were not run (the plan asks only for the service slow suite).
- The gate test's frozen-tree comparison is against `bed97b0`; `docs` additions are checked by reading the diff stat above, not by a test.

## Self-Check: PASSED

- Files exist: `tests/service/test_svc_phase5_gate.py`, `tests/service/test_svc_decisions_p5.py`, `docs/DECISIONS.md` (K156 to K167), `05-VALIDATION.md`.
- Commits exist on this branch: `55a55db`, `9eb14a9`, `f7f643e` (3 task commits since base `abdffe5`).
- `git rev-parse origin/main` equals `42d23f97ab618cc80be46d446cf5d0dd71bda595`; no stray process; `git status --porcelain` was clean before this file.
