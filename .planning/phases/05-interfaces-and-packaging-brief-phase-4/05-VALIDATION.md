---
phase: "5"
slug: "interfaces-and-packaging-brief-phase-4"
status: complete
nyquist_compliant: true
wave_0_complete: true
created: "2026-11-25"
---

# Phase 5 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution. Source: `05-RESEARCH.md` § Validation Architecture.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest 9.2.0 (research group); `[tool.pytest.ini_options]` in `pyproject.toml` (`testpaths` include `tests/service`; markers `slow`, `canary`) |
| **Config file** | `pyproject.toml`; `tests/service/conftest.py` (socket guard, canary marker) |
| **Quick run command** | `uv run --group research pytest -q -m "not slow" tests/service/<new test file>` |
| **Full suite command** | `uv run --group research pytest -q -m "not slow" && uv run --group research python -I research/phase0/scrub_check.py && uv run --group research python -I research/phase0/scrub_check.py --tokens-only src/gli && uv run --group research python -I research/phase0/scrub_check.py tests/fixtures_service` |
| **Estimated runtime** | ~7 minutes full fast suite (baseline 2468 passed, 2 skipped, 19 deselected) |

---

## Sampling Rate

- **After every task commit:** quick run command on the task's own test file
- **After every plan wave:** full suite command
- **Before `/gsd-verify-work`:** full suite green; slow suite run once on the merged tree
- **Max feedback latency:** 120 seconds for a task's own tests

---

## Per-Task Verification Map

*The planner fills this table from its plans (task id, requirement, test, command). Requirement-level behaviours the plans must cover are listed in 05-RESEARCH.md § Validation Architecture (three-surface contract, schema parity, MCP smoke on both transports, bearer token, request bounds, chart SVG, chart page, webhook, dead-man, scheduler, serve/mcp verbs, new CLI verbs, image static checks, lock checks).*

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| 05-01-T1 | 01 | 1 | RO-4 | T-5-SC | exactly 13 packages added, no earlier version moved, three exact pins | unit | `uv lock --check && uv run --group research pytest -q research/phase1/tests/test_lock_diff.py research/phase2/tests/test_stack_phase3.py tests/service/test_svc_phase5_scaffold.py` | amend + ❌ W0 | ✅ green |
| 05-01-T2 | 01 | 1 | RO-4, RA-1 | T-5-01, T-5-02 | K1-K139 hash-pinned; D8 scan widened; only mcp_server.py imports mcp | unit | `uv run --group research pytest -q tests/service/test_svc_decisions.py tests/service/test_svc_decisions_p5.py tests/service/test_svc_guards.py` | amend + ❌ W0 | ✅ green |
| 05-01-T3 | 01 | 1 | RA-1 | T-5-03 | world and helpers offline under the socket guard | integration | `uv run --group research pytest -q tests/service/test_svc_phase5_scaffold.py` | ❌ W0 | ✅ green |
| 05-02-T1 | 02 | 2 | RA-1 | T-5-06, T-5-07 | read-only handlers; /mcp Host allow-list | integration | `uv run --group research pytest -q tests/service/test_svc_contract_surfaces.py` | ❌ W0 | ✅ green |
| 05-02-T2 | 02 | 2 | RA-1 | T-5-04, T-5-05 | errors never echo input; run not projected without a token | integration | `uv run --group research pytest -q tests/service/test_svc_contract_surfaces.py` | ❌ W0 | ✅ green |
| 05-02-T3 | 02 | 2 | RA-2 | T-5-04 | planted drift reported | unit | `uv run --group research pytest -q tests/service/test_svc_schema_parity.py` | ❌ W0 | ✅ green |
| 05-03-T1 | 03 | 2 | RA-3 | T-5-08 | escaped, script-free deterministic SVG | unit | `uv run --group research pytest -q tests/service/test_svc_chart_svg.py` | ❌ W0 | ✅ green |
| 05-03-T2 | 03 | 2 | RA-3 | T-5-09 | fixture guard keeps fred_v1 rules; scrub clean | unit | `uv run --group research pytest -q tests/service/test_svc_fixtures_service.py && uv run --group research python -I research/phase0/scrub_check.py tests/fixtures_service` | amend | ✅ green |
| 05-04-T1 | 04 | 2 | RA-3, RO-2 | T-5-10, T-5-12 | https only, no redirect, HMAC header | unit | `uv run --group research pytest -q tests/service/test_svc_webhook.py` | ❌ W0 | ✅ green |
| 05-04-T2 | 04 | 2 | RO-2 | T-5-11 | token and secrets masked; errors name variables only | unit | `uv run --group research pytest -q tests/service/test_svc_settings_p5.py tests/service/test_svc_secrets.py` | ❌ W0 | ✅ green |
| 05-04-T3 | 04 | 2 | RA-3, RO-2 | T-5-11, T-5-13, T-5-14 | bounded retry, silent when unconfigured, no leaks | unit | `uv run --group research pytest -q tests/service/test_svc_webhook.py` | ❌ W0 | ✅ green |
| 05-05-T1 | 05 | 2 | RO-1 | T-5-15, T-5-17 | idle tick writes nothing; run off the event loop | integration | `uv run --group research pytest -q tests/service/test_svc_scheduler.py` | ❌ W0 | ✅ green |
| 05-05-T2 | 05 | 2 | RO-1 | T-5-15, T-5-16 | no hot loop; no second lock; `gli run` exits 4 beside it | integration | `uv run --group research pytest -q tests/service/test_svc_scheduler.py tests/service/test_svc_lock.py` | ❌ W0 | ✅ green |
| 05-06-T1 | 06 | 2 | RO-4 | T-5-18 to T-5-22 | digest pin, non-root, loopback publish, no secrets, floor = MIN_SQLITE | unit | `uv run --group research pytest -q tests/service/test_svc_image_static.py` | ❌ W0 | ✅ green |
| 05-06-T2 | 06 | 2 | RO-4 | T-5-SC | musl or pure wheels for x86_64 and aarch64; script refuses before G4 | unit | `bash -n scripts/build-and-check.sh && uv run --group research pytest -q tests/service/test_svc_image_static.py` | ❌ W0 | ✅ green |
| 05-07-T1 | 07 | 3 | RA-1, RA-2 | T-5-23, T-5-25 | parameterised SQL; back-test points labelled | integration | `uv run --group research pytest -q tests/service/test_svc_ops_history.py tests/service/test_svc_schema_parity.py` | ❌ W0 | ✅ green |
| 05-07-T2 | 07 | 3 | RA-1 | T-5-23 | strict period and kind | integration | `uv run --group research pytest -q tests/service/test_svc_ops_components.py tests/service/test_svc_readops.py` | ❌ W0 | ✅ green |
| 05-07-T3 | 07 | 3 | RA-1 | T-5-23, T-5-24 | bounded limit; no echo | integration | `uv run --group research pytest -q tests/service/test_svc_ops_history.py` | ❌ W0 | ✅ green |
| 05-08-T1 | 08 | 3 | RA-3 | T-5-27 | no schema change | integration | `uv run --group research pytest -q tests/service/test_svc_chart_store.py tests/service/test_svc_run_idempotent.py` | ❌ W0 | ✅ green |
| 05-08-T2 | 08 | 3 | RA-3 | T-5-26 | verify flags a tampered SVG | integration | `uv run --group research pytest -q tests/service/test_svc_chart_store.py tests/service/test_svc_verify_corruption.py` | ❌ W0 | ✅ green |
| 05-09-T1 | 09 | 3 | RA-1 | T-5-28 | bearer token on run, fail closed | integration | `uv run --group research pytest -q tests/service/test_svc_run_token.py` | ❌ W0 | ✅ green |
| 05-09-T2 | 09 | 3 | RA-1 | T-5-28, T-5-29, T-5-31 | constant-time compare; sentinel leak test; busy at once | integration | `uv run --group research pytest -q tests/service/test_svc_run_token.py` | ❌ W0 | ✅ green |
| 05-09-T3 | 09 | 3 | RA-1, RA-2 | T-5-30 to T-5-33 | 421 foreign Host on REST and /mcp; body caps; no echo | integration | `uv run --group research pytest -q tests/service/test_svc_request_bounds.py` | ❌ W0 | ✅ green |
| 05-10-T1 | 10 | 4 | RA-1, RA-2 | T-5-34, T-5-36 | never stored | integration | `uv run --group research pytest -q tests/service/test_svc_ops_recompute.py` | ❌ W0 | ✅ green |
| 05-10-T2 | 10 | 4 | RA-1 | T-5-34 | read-only recomputation | integration | `uv run --group research pytest -q tests/service/test_svc_ops_explain.py` | ❌ W0 | ✅ green |
| 05-10-T3 | 10 | 4 | RA-1 | T-5-34, T-5-35 | weights bounded; two heavy calls at most | integration | `uv run --group research pytest -q tests/service/test_svc_ops_recompute.py` | ❌ W0 | ✅ green |
| 05-11-T1 | 11 | 4 | RA-3 | T-5-37, T-5-38 | CSP nonce; no external resource | integration | `uv run --group research pytest -q tests/service/test_svc_chart_page.py` | ❌ W0 | ✅ green |
| 05-11-T2 | 11 | 4 | RA-3 | T-5-37, T-5-39 | escaping; SVG route CSP and nosniff | integration | `uv run --group research pytest -q tests/service/test_svc_chart_page.py` | ❌ W0 | ✅ green |
| 05-12-T1 | 12 | 4 | RO-2 | T-5-41 | dead-man fires when runs stop (fake clock) | integration | `uv run --group research pytest -q tests/service/test_svc_deadman.py` | ❌ W0 | ✅ green |
| 05-12-T2 | 12 | 4 | RO-2 | T-5-41 | edge cases; configurable threshold | integration | `uv run --group research pytest -q tests/service/test_svc_deadman.py` | ❌ W0 | ✅ green |
| 05-12-T3 | 12 | 4 | RO-2, RA-3, RO-1 | T-5-42, T-5-43 | failure notice from `gli run`; no leaks | integration | `uv run --group research pytest -q tests/service/test_svc_notify_runs.py` | ❌ W0 | ✅ green |
| 05-13-T1 | 13 | 5 | RA-1 | T-5-45 | registry-generated verbs | integration | `uv run --group research pytest -q tests/service/test_svc_ops_cli.py tests/service/test_svc_phase_gate.py` | ❌ W0 + amend | ✅ green |
| 05-13-T2 | 13 | 5 | RA-1 | T-5-44 | exit codes; no exception text | integration | `uv run --group research pytest -q tests/service/test_svc_ops_cli.py tests/service/test_svc_deadman.py` | ❌ W0 | ✅ green |
| 05-13-T3 | 13 | 5 | RA-1, RA-2 | T-5-45 | eight operations equal on three surfaces | integration | `uv run --group research pytest -q tests/service/test_svc_contract_surfaces.py tests/service/test_svc_schema_parity.py` | ❌ W0 | ✅ green |
| 05-14-T1 | 14 | 6 | RO-1, RO-4 | T-5-46, T-5-49 | loopback default; SQLite floor at startup | integration | `uv run --group research pytest -q tests/service/test_svc_serve_cli.py tests/service/test_svc_phase_gate.py` | ❌ W0 + amend | ✅ green |
| 05-14-T2 | 14 | 6 | RO-1, RA-1 | T-5-47, T-5-48 | stdio without token; logs redacted | integration | `uv run --group research pytest -q tests/service/test_svc_serve_cli.py` | ❌ W0 | ✅ green |
| 05-14-T3 | 14 | 6 | RA-1 (SC1 first half) | T-5-47 | gli_run without token refused over HTTP | integration | `uv run --group research pytest -q tests/service/test_svc_mcp_smoke.py` | ❌ W0 | ✅ green |
| 05-15-T1 | 15 | 7 | RO-1, RA-1 | T-5-50, T-5-51 | docs commands exist; no secrets | unit | `uv run --group research pytest -q tests/service/test_svc_docs_commands.py` | ❌ W0 | ✅ green |
| 05-15-T2 | 15 | 7 | RO-1 | T-5-50, T-5-51 | G4 steps fenced as not run | unit | `uv run --group research pytest -q tests/service/test_svc_docs_commands.py` | ❌ W0 | ✅ green |
| 05-16-T1 | 16 | 8 | RA-1, RA-2, RA-3, RO-1 | T-5-52, T-5-55 | smoke observed on both transports; frozen trees unchanged | integration + CLI | `uv run --group research pytest -q tests/service/test_svc_phase5_gate.py tests/service/test_svc_mcp_smoke.py` | ❌ W0 | ✅ green |
| 05-16-T2 | 16 | 8 | all | T-5-52 | no owner item recorded as decided | unit | `uv run --group research pytest -q tests/service/test_svc_decisions_p5.py` | amend | ✅ green |
| 05-16-T3 | 16 | 8 | all | T-5-54, T-5-55 | scrubs clean; origin/main unchanged | suite | full suite command above, slow service tests, freeze checks | existing | ✅ green |
| 05-16-T4 | 16 | 8 | RO-4, SC1 second half | T-5-53 | blocking-human G4; no host touched | manual | `git rev-parse origin/main` | n/a | ⬜ pending (manual G4; the owner answers) |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

*Plan 05-16 run (2026-11-27, CPython 3.14.6, `.venv`): each automated row is green because its test file passed in the whole fast suite (`3187 passed, 2 skipped, 19 deselected`) and the slow service suite (`1 passed, 1557 deselected`); `uv lock --check`, `bash -n scripts/build-and-check.sh`, the scrubs and the freeze checks also passed. Row 05-16-T4 and the manual rows below stay pending: the owner answers G4 and nothing ran on any host.*

---

## Wave 0 Requirements

- [x] `tests/service/svc_worlds.py` and `tests/service/svc_surfaces.py` helpers (plan 05-01); golden SVGs under `tests/fixtures_service/svg/` (plan 05-03, with the fixture-guard amendment)
- [x] Amendments to `research/phase1/tests/test_lock_diff.py`, `research/phase2/tests/test_stack_phase3.py`, the Phase 4 DECISIONS lint scope and `tests/service/test_svc_guards.py`, each with a decision row (K141 to K144, plan 05-01); the new Phase 5 lint `tests/service/test_svc_decisions_p5.py`
- [x] `pyproject.toml` runtime dependencies (fastapi, uvicorn, mcp pinned exactly) and `uv lock` (plan 05-01)
- [x] Later guard amendments by their designated plans: `tests/service/test_svc_fixtures_service.py` (05-03), `tests/service/test_svc_phase_gate.py` verb list (05-13, 05-14); rows K157 and K158 by plan 05-16

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Image build and run on the chosen host; SQLite assertion inside the image; MCP smoke inside the container | RO-4, SC1, SC5 | No Docker daemon here; the host is chosen at G4 | Run the build-and-check script on the host after G4 approval and record the output |
| Tailscale Serve, OpenClaw `mcp add` and SKILL.md | RA-1 | Needs the owner's tailnet and OpenClaw | Follow the runbook after G4 approval |
| Webhook delivery to the real receiver | RA-3, RO-2 | Needs the owner's URL | Send a heartbeat after G4 approval |

---

## Validation Sign-Off

- [x] All tasks have `<automated>` verify or Wave 0 dependencies
- [x] Sampling continuity: no 3 consecutive tasks without automated verify
- [x] Wave 0 covers all MISSING references
- [x] No watch-mode flags
- [ ] Feedback latency < 120s (not met for the whole suite, about 8 minutes; each task's own test files ran in about a minute or less per the plan summaries)
- [x] `nyquist_compliant` set to true in the frontmatter

**Approval:** pending (automated checks green; gate G4 and the manual rows are the owner's)
