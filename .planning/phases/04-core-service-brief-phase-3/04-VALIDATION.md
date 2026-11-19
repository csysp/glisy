---
phase: "04"
slug: "core-service-brief-phase-3"
status: draft
nyquist_compliant: false
wave_0_complete: false
created: "2026-11-19"
---

# Phase 4 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution. Source: `04-RESEARCH.md` Section 8.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest 9.2.0 (pinned in the research group; `uv run --group research pytest`) |
| **Config file** | `pyproject.toml` `[tool.pytest.ini_options]` (testpaths and pythonpath extended for `tests/service` and `src`; markers `slow` and `canary`) |
| **Quick run command** | `uv run --group research pytest -q tests/service -x` |
| **Full suite command** | `uv run --group research pytest -q -m "not slow"` followed by `uv run --group research python -I research/phase0/scrub_check.py` |
| **Lint and types** | `uv run ruff check src tests/service` and `uv run mypy` |
| **Estimated runtime** | ~130 seconds full; quick run target under 30 seconds |

---

## Sampling Rate

- **After every task commit:** the quick run command
- **After every plan wave:** the full suite command plus ruff and mypy
- **Before `/gsd-verify-work`:** full suite green, scrub clean, guard edits recorded
- **Max feedback latency:** 150 seconds

---

## Per-Task Verification Map

| Requirement | Behavior | Test Type | Automated Command | File Exists | Status |
|-------------|----------|-----------|-------------------|-------------|--------|
| RD-1 | each source's recorded body parses to the observations the golden inputs hold; fallback selected on primary failure | unit | `uv run --group research pytest tests/service/test_svc_connectors_*.py -x` | ❌ W0 | ⬜ pending |
| RD-2 | x1000 and /1000 rejected with a named layer; 429/5xx/timeout retried; one failing source does not block the others | unit/integration | `uv run --group research pytest tests/service/test_svc_bands.py tests/service/test_svc_retry.py tests/service/test_svc_isolation.py` | ❌ W0 | ⬜ pending |
| RD-3 | PBOC chain from the recorded index to the table; label parse; structure change fails closed; override ingests and is idempotent | unit | `uv run --group research pytest tests/service/test_svc_pboc.py` | ❌ W0 | ⬜ pending |
| RD-4 | backfill stores point-in-time rows with `known_at` = vintage; prints carry the basis string | integration | `uv run --group research pytest tests/service/test_svc_backfill.py` | ❌ W0 | ⬜ pending |
| RI-3, RI-4 | nowcast, flash and degraded cases reproduce goldens (carried, partial, stale, fresh share) | golden | `uv run --group research pytest tests/service/test_svc_goldens.py` | ❌ W0 | ⬜ pending |
| RS-1 | verify passes on a fixture store; names a corrupted print; REPLACE, UPDATE and DELETE aborted; version floor refuses | integration | `uv run --group research pytest tests/service/test_svc_store.py tests/service/test_svc_verify.py` | ❌ W0 | ⬜ pending |
| RS-2 | second run adds no observation or print; concurrent run exits busy; catch-up creates missed prints ascending | integration | `uv run --group research pytest tests/service/test_svc_run.py tests/service/test_svc_planner.py` | ❌ W0 | ⬜ pending |
| RO-3 | sentinel key never appears in logs, errors, fetch rows or database bytes; repo scan clean | security | `uv run --group research pytest tests/service/test_svc_secrets.py` and the scrub script | ❌ W0 | ⬜ pending |
| RQ-1 | suite runs with no network; canary skipped by default and under `-m "not slow"` | meta | `uv run --group research pytest tests/service/test_svc_canary_gate.py` | ❌ W0 | ⬜ pending |
| Exit test | goldens reproduce within tolerance; a replayed vintage reproduces a stored print | golden + replay | `uv run --group research pytest tests/service/test_svc_goldens.py tests/service/test_svc_replay.py` | ❌ W0 | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `tests/service/conftest.py` (repo root, clock fixture, canary collection hook, temp store) and `svc_fixtures.py` (MockTransport harness)
- [ ] guard edits (eight frozen tests) and the `pyproject.toml` and lock change as one scaffold plan with a DECISIONS row
- [ ] `tests/fixtures_service/` root with a README, covered by the scrub check
- [ ] differential test importing `liqindex` (the research `pythonpath` already provides it)
- [ ] config: `.planning/config.json` build and test commands

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Live canary against the real sources | RQ-1 | needs network and, for FRED v1, an owner key | run the opt-in canary marker by hand; never part of the default run |
| Live ALFRED backfill (about 1,377 requests) | RD-4 | K30 still open; behind an owner action before deployment | not run in this phase |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 150s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
