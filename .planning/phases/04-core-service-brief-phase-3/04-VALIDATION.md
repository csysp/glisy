---
phase: "4"
slug: "core-service-brief-phase-3"
status: draft
nyquist_compliant: false
wave_0_complete: false
created: "2026-11-24"
---

# Phase 4 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution. Source: `04-RESEARCH.md` § Validation Architecture.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest 9.2.0 |
| **Config file** | `pyproject.toml` `[tool.pytest.ini_options]` (Wave 0 adds `tests/service` and `src` to `testpaths` and `pythonpath`, and a `canary` marker) |
| **Quick run command** | `uv run --offline --group research pytest tests/service -q -m "not slow and not canary"` |
| **Full suite command** | `uv run --group research pytest -q -m "not slow" && uv run --group research python -I research/phase0/scrub_check.py && uv run --group research python -I research/phase0/scrub_check.py --tokens-only src/gli` |
| **Estimated runtime** | ~100 s baseline (1626 passed before this phase) plus the service tests |

---

## Sampling Rate

- **After every task commit:** Run the quick run command
- **After every plan wave:** Run the full suite command
- **Before `/gsd-verify-work`:** Full suite must be green; the corruption and replay tests must be shown failing before passing
- **Max feedback latency:** 120 seconds

---

## Per-Task Verification Map

| Req | Behavior | Test Type | Automated Command | File Exists | Status |
|-----|----------|-----------|-------------------|-------------|--------|
| SC1 / RS-1 | `src/gli` core reproduces hand, synthetic, real tiers and 8 case files; agrees with `liqindex` and the oracle | unit/integration | `pytest tests/service/test_svc_golden_core.py -x` | ❌ W0 | ⬜ pending |
| SC1 | Fixtures through connectors into a scratch store, compared with `real/expected_monthly.csv` | integration | `pytest tests/service/test_svc_golden_store.py -x` | ❌ W0 | ⬜ pending |
| SC1 | Replayed vintage reproduces a stored print | integration | `pytest tests/service/test_svc_replay.py -x` | ❌ W0 | ⬜ pending |
| RS-1 | Corrupted score, observation, payload, trigger or methodology body fails `gli verify` naming the print, non-zero exit | integration | `pytest tests/service/test_svc_verify_corruption.py -x` | ❌ W0 | ⬜ pending |
| RS-1 | REPLACE, UPDATE, DELETE, duplicate insert blocked; DROP detected | unit | `pytest tests/service/test_svc_store_append_only.py -x` | ❌ W0 | ⬜ pending |
| RD-1 | Each connector and fallback parses its recorded fixtures to the golden inputs | unit | `pytest tests/service/test_svc_connectors_equiv.py -x` | ❌ W0 | ⬜ pending |
| RD-2 | x1000 and out-of-band rejected, retries with injected sleep, a failing connector does not block the others | unit | `pytest tests/service/test_svc_connector_asserts.py tests/service/test_svc_http_retry.py -x` | ❌ W0 | ⬜ pending |
| RD-3 | PBOC links from index page, parse by label, allow-list, `gli override` | unit/integration | `pytest tests/service/test_svc_pboc.py -x` | ❌ W0 | ⬜ pending |
| RD-4 | ALFRED parse, `origin` and `vintage_basis` on every backfill print, output states the basis | unit | `pytest tests/service/test_svc_alfred_backfill.py -x` | ❌ W0 | ⬜ pending |
| RI-3, RI-4 | Nowcast and flash carry, frozen yardstick, `fresh_weight_share`, degraded names inputs | unit/integration | `pytest tests/service/test_svc_modes_store.py -x` | ❌ W0 | ⬜ pending |
| RS-2 | Second run adds nothing; concurrent run refused; catch-up with a fake clock | integration | `pytest tests/service/test_svc_run_idempotent.py tests/service/test_svc_lock.py tests/service/test_svc_planner.py -x` | ❌ W0 | ⬜ pending |
| RO-3 | Sentinel key never in logs, exceptions, DB, fixtures, source | integration | `pytest tests/service/test_svc_secrets.py -x` | ❌ W0 | ⬜ pending |
| RQ-1 | Default run makes no network call; canary skipped unless `GLI_CANARY=1` | unit | `pytest tests/service/test_svc_offline_canary.py -x` | ❌ W0 | ⬜ pending |
| Guard | Import boundary, forbidden dollar-index names absent, SQLite version assertion | unit | `pytest tests/service/test_svc_guards.py -x` | ❌ W0 | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `tests/service/conftest.py` — repo root fixture, fake clock, fixture transport, sentinel key fixture; unique `test_svc_*.py` basenames
- [ ] `pyproject.toml` — name `gli`, runtime dependencies, build backend, console script, `testpaths`, `pythonpath`, `canary` marker; `uv lock`
- [ ] `src/gli/` skeleton so the first test imports
- [ ] `tests/fixtures_service/` — README, integrity test, synthetic v1 JSON, 429/5xx/timeout shapes, unit-switch and band-violation fixtures
- [ ] Amendments to the six frozen guards and the Phase 3 DECISIONS lint scope, each with a K113+ row
- [ ] `scrub_check.py` over `src/gli` and `tests/fixtures_service`; `build_command` extended to `src`

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Live ALFRED backfill and the opt-in canary | RD-4, RQ-1 | No FRED key yet (D-07) | After the owner adds the key, run the documented live commands once and record the output |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 120s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
