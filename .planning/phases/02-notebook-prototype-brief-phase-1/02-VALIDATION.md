---
phase: "2"
slug: "notebook-prototype-brief-phase-1"
# status lifecycle: draft (seeded by plan-phase) → validated (set by validate-phase §6)
# audit-milestone §5.5 distinguishes NOT-VALIDATED (draft) from PARTIAL (validated + nyquist_compliant: false) (#2117)
status: draft
nyquist_compliant: false
wave_0_complete: false
created: "2026-11-17"
---

# Phase 2 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.
> This phase (brief phase 1) delivers history inputs, a methodology file with its hash, one formula implementation, golden files, executed notebooks and a results document. Validation checks reproducibility, independence of the oracle, the order of pre-registration, and the absence of returns data. Source: `02-RESEARCH.md` § Validation Architecture (checks V-01 to V-26).

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest 9.2.0 (research dependency group) |
| **Config file** | root `pyproject.toml` `[tool.pytest.ini_options]` — Wave 0 adds `research/phase1` and `research/phase1/tests`, a `slow` marker, and `--import-mode=importlib` if test basenames collide |
| **Quick run command** | `uv run --group research pytest research/phase1/tests -q -m "not slow"` |
| **Full suite command** | `uv run --group research pytest -q -m "not slow" && uv run --group research python -I research/phase0/scrub_check.py` (this is `workflow.test_command` after plan 02-01; the scrub default paths include `tests/fixtures_history/`, `research/phase1/evidence`, `inputs`, `results`, `notebooks`, `tests/golden/` and `methodology/`), plus `uv run --group research pytest -q -m slow` at the phase gate |
| **Phase 1 regression gate** | `uv run --group research pytest research/phase0/tests -q` (316 tests; must stay green) |
| **Estimated runtime** | quick about 30 seconds; full about 3 minutes including slow checks (notebook re-execution and the trigger calibration) |

---

## Sampling Rate

- **After every task commit:** the quick run (V-01 to V-12 and V-17 to V-23 without the slow ones), scoped to the plan's own test files when plans run in parallel
- **After every plan wave:** the quick run plus V-25 (Phase 1 regression) plus the whole-tree `scrub_check.py`, run once at the wave join
- **Before `/gsd-verify-work`:** the full suite including `-m slow` (V-15, V-19 calibration) and V-13 (history exists), all green
- **Max feedback latency:** 30 seconds for the quick run
- **No exit test is marked passed unless it was run.**
- **Spec-less probe fallback:** skipped by the orchestrator for this phase (research phase with requirement IDs and no SPEC.md); edge and prohibition cases are covered by the D-18 and D-33 diagnostics, the hand and edge golden cases, and the V-01 to V-26 checks mapped below.
- **Wave joins:** the first plan of each wave (02-02, 02-05, 02-06, 02-08, 02-09, 02-13, 02-15) starts by running `uv run --group research pytest -q -m "not slow"` and the whole-tree scrub on the merged previous wave, and stops with the owner plan named if either is red.

---

## Per-Task Verification Map

Filled by the planner with real task IDs (`<plan>-T<task>`). This phase's requirements are RI-1 and RI-2; the "Requirement" column also cites CONTEXT decisions (D-NN) and ROADMAP success criteria (SC1 to SC5). Test names differ from the research sketch where plans merged or split checks: V-06, V-14, V-23 and V-26 live in `test_guards_phase1.py`; V-08 is `test_oracle_hand.py` plus `test_hand_tier_formula.py`; V-19 is `test_g2stats.py`; V-17 is `test_census_core.py` plus `test_census_pboc.py`.

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| 02-01-T1 | 02-01 | 1 | D-12, D-23 | T-2-01 | no secret, no gzip body, one client in the new fixture root | integrity | `uv run --group research pytest research/phase1/tests/test_history_fixtures.py -q --history-families=fred` (V-16) | ❌ W0 | ⬜ pending |
| 02-01-T2 | 02-01 | 1 | D-21, D-31 | T-2-SC, T-2-03 | only the six pinned packages enter; notebooks cannot reach the network | unit | `uv run --group research pytest research/phase1/tests/test_lock_diff.py research/phase1/tests/test_nbrun.py -q` | ❌ W0 | ⬜ pending |
| 02-01-T3 | 02-01 | 1 | D-01, K36, SC5, D-02, D-03, D8 | T-2-02, T-2-04 | scrub covers the history roots; guards cover every new tree | static + regression | `uv run --group research pytest research/phase1/tests/test_scrub_history.py research/phase1/tests/test_guards_phase1.py -q` (V-06, V-14, V-23, V-26) and `uv run --group research pytest research/phase0/tests -q` (V-25) | ❌ W0 | ⬜ pending |
| 02-02-T1 | 02-02 | 2 | D-12, D-24 | T-2-05 | size cap raised for one call only | unit + fixture | `uv run --group research pytest research/phase1/tests/test_rrp_stock.py research/phase1/tests/test_history_fixtures.py -q --history-families=fred,nyfed` | ❌ W0 | ⬜ pending |
| 02-02-T2 | 02-02 | 2 | D-02, D-13, D-26 | T-2-06, T-2-08 | loaders fail closed; key-free routes | unit + fixture | `uv run --group research pytest research/phase1/tests/test_inputs_core.py research/phase1/tests/test_history_fixtures.py -q --history-families=fred,nyfed,ecb,boj` | ❌ W0 | ⬜ pending |
| 02-02-T3 | 02-02 | 2 | D-06, D-07 | T-2-07 | census stop rule; request share | integrity | `uv run --group research pytest research/phase1/tests/test_census_core.py -q --history-families=fred,nyfed,ecb,boj` (V-17, non-China) | ❌ W0 | ⬜ pending |
| 02-03-T1 | 02-03 | 2 | D-06 | T-2-09 | discovered links pass the https host-and-prefix allowlist | unit + fixture | `uv run --group research pytest research/phase1/tests/test_pboc_history.py research/phase1/tests/test_history_fixtures.py -q --history-families=pboc,bis` (V-21) | ❌ W0 | ⬜ pending |
| 02-03-T2 | 02-03 | 2 | D-06, D-25 | T-2-10, T-2-11 | dead page is missing, never zero; source_chain per month | unit + fixture | `uv run --group research pytest research/phase1/tests/test_pboc_history.py -q --history-families=pboc,bis` | ❌ W0 | ⬜ pending |
| 02-03-T3 | 02-03 | 2 | D-07, D-08, D-25, D-33 | T-2-11 | census stop rule | integrity | `uv run --group research pytest research/phase1/tests/test_census_pboc.py -q --history-families=pboc,bis` (V-17, China) | ❌ W0 | ⬜ pending |
| 02-04-T1 | 02-04 | 2 | D-14, D-30 | T-2-13 | rules fixed before the first look | unit | `uv run --group research pytest research/phase1/tests/test_prereg.py -q` | ❌ W0 | ⬜ pending |
| 02-04-T2 | 02-04 | 2 | D-15, D-30 | T-2-14 | stdlib random stream, fixed seeds | unit and slow | `uv run --group research pytest research/phase1/tests/test_g2stats.py -q -m "not slow"` and `... -m slow` (V-19) | ❌ W0 | ⬜ pending |
| 02-04-T3 | 02-04 | 2 | D-14 | T-2-13 | pre-registration precedes index code in git | git history | `uv run --group research pytest research/phase1/tests/test_prereg_order.py -q` (V-13) | ❌ W0 | ⬜ pending |
| 02-05-T1 | 02-05 | 3 | RI-1, D-09, D-27, D-28, D-29 | T-2-15, T-2-16 | changed methodology bytes are refused; census precondition | unit + mutation | `uv run --group research pytest research/phase1/tests/test_methodology_hash.py -q` (V-01) | ❌ W0 | ⬜ pending |
| 02-05-T2 | 02-05 | 3 | RI-1, D-09, D-11, D-29, D-32 | — | N/A | unit | `uv run --group research pytest research/phase1/tests/test_methodology_schema.py -q` (V-02) | ❌ W0 | ⬜ pending |
| 02-06-T1 | 02-06 | 4 | RI-1, D-16 | T-2-17 | parameters only from the methodology dict | tracer | `uv run --group research pytest research/phase1/tests/test_formula_tracer.py -q` | ❌ W0 | ⬜ pending |
| 02-06-T2 | 02-06 | 4 | RI-1, D-27, D-19 | — | N/A | unit | `uv run --group research pytest research/phase1/tests/test_stages.py research/phase1/tests/test_comparator.py -q` (V-12) | ❌ W0 | ⬜ pending |
| 02-06-T3 | 02-06 | 4 | RI-1, D-16 | T-2-18 | formula opens no file and no network | property + static | `uv run --group research pytest research/phase1/tests/test_causality.py research/phase1/tests/test_import_boundary.py research/phase1/tests/test_dollar_sign.py -q` (V-03, V-04, V-05) | ❌ W0 | ⬜ pending |
| 02-07-T1 | 02-07 | 4 | RI-2, D-19 | T-2-19 | N/A | oracle | `uv run --group research pytest research/phase1/tests/test_oracle_hand.py -q` (V-08, oracle half) | ❌ W0 | ⬜ pending |
| 02-07-T2 | 02-07 | 4 | RI-2, D-19 | T-2-19 | oracle imports nothing from the formula | static | `uv run --group research pytest research/phase1/tests/test_oracle_hand.py research/phase1/tests/test_oracle_guards.py -q` | ❌ W0 | ⬜ pending |
| 02-07-T3 | 02-07 | 4 | D-19 | T-2-20 | N/A | unit | `uv run --group research pytest research/phase1/tests/test_oracle_guards.py -q` | ❌ W0 | ⬜ pending |
| 02-08-T1 | 02-08 | 5 | RI-2, D-20 | T-2-21 | N/A | replay | `uv run --group research pytest research/phase1/tests/test_golden_replay.py -q` (V-09, synthetic) | ❌ W0 | ⬜ pending |
| 02-08-T2 | 02-08 | 5 | RI-2, D-19 | T-2-21 | N/A | oracle | `uv run --group research pytest research/phase1/tests/test_oracle_agreement.py research/phase1/tests/test_hand_tier_formula.py -q` (V-07, V-08) | ❌ W0 | ⬜ pending |
| 02-08-T3 | 02-08 | 5 | RI-2, D-19 | — | N/A | static | `uv run --group research pytest research/phase1/tests/test_golden_format.py research/phase1/tests/test_golden_replay.py -q` (V-10) | ❌ W0 | ⬜ pending |
| 02-09-T1 | 02-09 | 6 | D-14, D-30 | T-2-22 | calibration committed before any real value | notebook | `uv run --group research pytest research/phase1/tests/test_calibration_result.py -q` | ❌ W0 | ⬜ pending |
| 02-09-T2 | 02-09 | 6 | SC2, SC3, D-13, D-14, D-18 | T-2-23, T-2-24 | notebooks make no network calls | notebook | `uv run --group research pytest research/phase1/tests/test_history_results.py -q` | ❌ W0 | ⬜ pending |
| 02-09-T3 | 02-09 | 6 | D-20 | — | N/A | oracle + git history | `uv run --group research pytest research/phase1/tests/test_real_second_route.py research/phase1/tests/test_prereg_order.py -q` (V-11, V-13) | ❌ W0 | ⬜ pending |
| 02-10-T1 | 02-10 | 6 | RI-1, D-17 | T-2-25 | mode code stays pure | unit | `uv run --group research pytest research/phase1/tests/test_modes.py research/phase1/tests/test_import_boundary.py -q` | ❌ W0 | ⬜ pending |
| 02-10-T2 | 02-10 | 6 | RI-2, D-17, D-32 | T-2-25, T-2-26 | no observation published after the as-of date | unit + replay | `uv run --group research pytest research/phase1/tests/test_modes.py research/phase1/tests/test_cases.py -q` (V-20) | ❌ W0 | ⬜ pending |
| 02-10-T3 | 02-10 | 6 | D-18, D-03 | — | N/A | notebook | `uv run --group research pytest research/phase1/tests/test_modes.py research/phase1/tests/test_cases.py research/phase1/tests/test_guards_phase1.py -q` | ❌ W0 | ⬜ pending |
| 02-11-T1..T3 | 02-11 | 6 | D-05, D-10 | T-2-27 | no variant adopted; methodology unchanged | static + unit | `uv run --group research pytest research/phase1/tests/test_variant_grid.py -q` (V-18) | ❌ W0 | ⬜ pending |
| 02-12-T1..T3 | 02-12 | 6 | D-18, D-33, D-11 | T-2-28 | N/A | unit | `uv run --group research pytest research/phase1/tests/test_diagnostics.py -q` | ❌ W0 | ⬜ pending |
| 02-13-T1 | 02-13 | 7 | RI-1, RI-2, D-20 | T-2-29 | freeze refuses a changed methodology | static | `uv run --group research pytest research/phase1/tests/test_manifest.py -q` | ❌ W0 | ⬜ pending |
| 02-13-T2 | 02-13 | 7 | RI-2, D-20 | T-2-29 | N/A | replay | `uv run --group research python -I research/phase1/freeze.py --check` and `uv run --group research pytest research/phase1/tests/test_golden_replay.py research/phase1/tests/test_golden_format.py -q` (V-09, V-10) | ❌ W0 | ⬜ pending |
| 02-13-T3 | 02-13 | 7 | D-21 | T-2-30 | notebooks make no network calls | slow integration | `uv run --group research pytest research/phase1/tests/test_notebooks_reexecute.py -q -m slow` (V-15) | ❌ W0 | ⬜ pending |
| 02-14-T1, T2 | 02-14 | 7 | D-22, D-03 | T-2-31, T-2-32 | N/A | static | `uv run --group research pytest research/phase1/tests/test_prototype_doc.py -q` (V-22) | ❌ W0 | ⬜ pending |
| 02-15-T1, T2 | 02-15 | 8 | brief section 10 | T-2-34, T-2-35 | N/A | static | `uv run --group research pytest research/phase1/tests/test_decisions_phase2.py research/phase0/tests/test_decisions_md.py -q` (V-24) | ✅ | ⬜ pending |
| 02-15-T2 | 02-15 | 8 | all | T-2-33, T-2-35 | whole-tree scrub and tokens-only scrub of docs | regression | `uv run --group research pytest -q -m "not slow"`, `uv run --group research pytest -q -m slow`, `uv run --group research pytest research/phase0/tests -q` (V-25) and `uv run --group research python -I research/phase0/scrub_check.py` | ❌ W0 | ⬜ pending |
| 02-15-T3 | 02-15 | 8 | Gate G2 | T-2-33 | no push to main before the owner answers | manual | owner decision (see Manual-Only Verifications) | ❌ W0 | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

Plan 02-01 runs alone in wave 1 and owns the shared files; the other Wave 0 items sit with the plan that first needs them.

- [ ] History fixture root `tests/fixtures_history/` and evidence root `research/phase1/evidence/` created; `scrub_check.py` extended (default roots, `--history-families`, `research/phase1/scrub_allowlist.d/`); naming, no-returns and K36 guards in `test_guards_phase1.py` (D-23) — plan 02-01
- [ ] `pyproject.toml`: the six pinned packages in the `research` group with `test_lock_diff.py`, `research/phase1` and `tests/oracle` on `pythonpath`, `research/phase1/tests` in `testpaths`, a `slow` marker; `uv lock`; `.planning/config.json` `workflow.test_command` and `workflow.build_command` updated — plan 02-01
- [ ] `research/phase1/tests/conftest.py` with `--history-families` (never `--families`, which the Phase 1 conftest owns) and unique test basenames (a scratch check with pytest 9.2.0 showed duplicate basenames abort collection) — plan 02-01
- [ ] `.gitattributes` marking `methodology/*.toml`, `research/phase1/preregistered.toml`, `research/phase1/inputs/**`, `tests/golden/**` and `tests/fixtures_history/**` as `-text` — plan 02-01
- [ ] `research/phase1/nbrun.py` (offline, deterministic notebook builder and runner with `print_hashes` and `Results`) — plan 02-01
- [ ] `research/phase1/pboc_history.py` and its fixture-based tests — plan 02-03
- [ ] NY Fed recorder call with `max_bytes=10_000_000` and a test that the default still raises `ResponseTooLarge` — plan 02-02
- [ ] Framework install: `uv run --group research` syncs the locked group in each worktree — plan 02-01

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Gate G2: owner reads the first real history, band frequencies, pillar correlations, the trigger verdict and the open decisions | Gate G2 (brief section 9) | Owner judgement; the gate is a human stop | Owner reads `docs/PROTOTYPE.md`, then approves, redirects or asks for a methodology change |
| Whether the Japan M2 default, the China total assets chain and the ON RRP rule are acceptable | K33, K40 | Owner judgement on working readings | Owner reads the K40 row and the variant table in `docs/PROTOTYPE.md` |
| The notebooks were actually run, not typed | SC2 | Execution evidence is the stored outputs and the re-execution test | Verifier spot-checks cell outputs against `results/*.json` |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 30s for the quick run
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
