---
phase: "5"
slug: "interfaces-and-packaging-brief-phase-4"
status: draft
nyquist_compliant: false
wave_0_complete: false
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

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `tests/service/svc_worlds.py` and `tests/service/svc_surfaces.py` helpers; golden SVGs under `tests/fixtures_service/svg/`
- [ ] Amendments to `research/phase1/tests/test_lock_diff.py`, `research/phase2/tests/test_stack_phase3.py` and the Phase 4 DECISIONS lint scope, each with a decision row
- [ ] `pyproject.toml` runtime dependencies (fastapi, uvicorn, mcp pinned exactly) and `uv lock`

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Image build and run on the chosen host; SQLite assertion inside the image; MCP smoke inside the container | RO-4, SC1, SC5 | No Docker daemon here; the host is chosen at G4 | Run the build-and-check script on the host after G4 approval and record the output |
| Tailscale Serve, OpenClaw `mcp add` and SKILL.md | RA-1 | Needs the owner's tailnet and OpenClaw | Follow the runbook after G4 approval |
| Webhook delivery to the real receiver | RA-3, RO-2 | Needs the owner's URL | Send a heartbeat after G4 approval |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 120s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
