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
| **Full suite command** | `uv run --group research pytest -q && uv run --group research python -I research/phase0/scrub_check.py` (the scrub check is extended to `tests/fixtures_history/`, `tests/golden/` and `research/phase1/inputs/`; `workflow.test_command` and `build_command` are updated to match) |
| **Phase 1 regression gate** | `uv run --group research pytest research/phase0/tests -q` (316 tests; must stay green) |
| **Estimated runtime** | quick about 30 seconds; full about 3 minutes including slow checks (notebook re-execution and the trigger calibration) |

---

## Sampling Rate

- **After every task commit:** the quick run (V-01 to V-12 and V-17 to V-23 without the slow ones), scoped to the plan's own test files when plans run in parallel
- **After every plan wave:** the quick run plus V-25 (Phase 1 regression) plus the whole-tree `scrub_check.py`, run once at the wave join
- **Before `/gsd-verify-work`:** the full suite including `-m slow` (V-15, V-19 calibration) and V-13 (history exists), all green
- **Max feedback latency:** 30 seconds for the quick run
- **No exit test is marked passed unless it was run.**

---

## Per-Task Verification Map

Filled by the planner with real task IDs. This phase's requirements are RI-1 and RI-2; the "Requirement" column also cites CONTEXT decisions (D-NN) and ROADMAP success criteria (SC1 to SC5).

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| TBD | TBD | 2 | RI-1, D-09 | — | N/A | unit + mutation | `uv run --group research pytest research/phase1/tests/test_methodology_hash.py -q` (V-01: file hash equals stored hash; changing window, clip, split, blend or one weight changes it and the check rejects the file) | ❌ W0 | ⬜ pending |
| TBD | TBD | 2 | RI-1, D-09 | — | N/A | unit | `uv run --group research pytest research/phase1/tests/test_methodology_schema.py -q` (V-02: every required table present; `k` recomputes from committed DEX files at 1e-12) | ❌ W0 | ⬜ pending |
| TBD | TBD | 3 | RI-1, D-16 | — | N/A | property | `uv run --group research pytest research/phase1/tests/test_causality.py -q` (V-03) | ❌ W0 | ⬜ pending |
| TBD | TBD | 3 | RI-1, D-16 | T-2-xx / — | formula module opens no file and no network | static | `uv run --group research pytest research/phase1/tests/test_import_boundary.py -q` (V-04) | ❌ W0 | ⬜ pending |
| TBD | TBD | 3 | RI-1, D-16 | — | N/A | unit | `uv run --group research pytest research/phase1/tests/test_dollar_sign.py -q` (V-05: a 5 percent dollar rise lowers x3 and does not raise the headline) | ❌ W0 | ⬜ pending |
| TBD | TBD | 1 | D-01, K36 | — | N/A | static | `uv run --group research pytest research/phase0/tests/test_naming.py research/phase1/tests/test_k36.py -q` (V-06: no `src/gli`, no package named `gli` under `research/`) | partly | ⬜ pending |
| TBD | TBD | 3 | RI-2, D-19 | — | N/A | oracle | `uv run --group research pytest research/phase1/tests/test_oracle_agreement.py -q` (V-07: full-spec synthetic tier vs the plain-Python oracle at every stage within 1e-9 relative and 1e-12 absolute; bands and flags exact) | ❌ W0 | ⬜ pending |
| TBD | TBD | 3 | RI-2, D-19 | — | N/A | unit | `uv run --group research pytest research/phase1/tests/test_hand_tier.py -q` (V-08: toy methodology, expected values written as literals with the arithmetic in comments) | ❌ W0 | ⬜ pending |
| TBD | TBD | 4 | RI-2, D-20 | — | N/A | replay | `uv run --group research pytest research/phase1/tests/test_golden_replay.py -q` (V-09: regenerate every tier from the frozen file and compare with the committed files; manifest hashes and tolerances) | ❌ W0 | ⬜ pending |
| TBD | TBD | 4 | RI-2, D-19 | — | N/A | static | `uv run --group research pytest research/phase1/tests/test_golden_format.py -q` (V-10: CSV or JSON only, long-format inputs, canonical inputs-hash bytes recompute) | ❌ W0 | ⬜ pending |
| TBD | TBD | 4 | RI-2, D-20 | — | N/A | oracle | `uv run --group research pytest research/phase1/tests/test_real_second_route.py -q` (V-11: oracle recomputes at least three real prints, including the first print and a 2020 print) | ❌ W0 | ⬜ pending |
| TBD | TBD | 3 | RI-2 | — | N/A | unit | `uv run --group research pytest research/phase1/tests/test_comparator.py -q` (V-12) | ❌ W0 | ⬜ pending |
| TBD | TBD | 1 | D-14 | — | N/A | git history | `uv run --group research pytest research/phase1/tests/test_prereg_order.py -q` (V-13: the pre-registered file's commit precedes any index code, notebook, result or golden; first notebook cell prints the file hash) | ❌ W0 | ⬜ pending |
| TBD | TBD | 1 | SC5, D-02 | — | no returns or price data anywhere | static | `uv run --group research pytest research/phase1/tests/test_no_returns_phase1.py -q` (V-14) | ❌ W0 | ⬜ pending |
| TBD | TBD | 5 | D-21 | T-2-xx / — | notebooks make no network calls | slow integration | `uv run --group research pytest research/phase1/tests/test_notebooks_reexecute.py -q -m slow` (V-15: re-execute each notebook with a dead proxy and compare `results/*.json` at 1e-9 relative) | ❌ W0 | ⬜ pending |
| TBD | TBD | 1 | D-23 | T-2-xx / — | no secret or gzip body in any new fixture | integrity | `uv run --group research pytest research/phase1/tests/test_history_fixtures.py -q` and `uv run --group research python -I research/phase0/scrub_check.py` (V-16) | ❌ W0 | ⬜ pending |
| TBD | TBD | 1 | D-06, D-07 | — | N/A | integrity | `uv run --group research pytest research/phase1/tests/test_census.py -q` (V-17: census matches fixtures; first month at or before 2003-01 for every input except documented gaps; request count at most 300) | ❌ W0 | ⬜ pending |
| TBD | TBD | 5 | D-05, D-10 | — | N/A | static | `uv run --group research pytest research/phase1/tests/test_variant_grid.py -q` (V-18: executed variants equal the pre-registered grid; running variants leaves the methodology hash unchanged) | ❌ W0 | ⬜ pending |
| TBD | TBD | 1 | D-14, D-15, D-30 | — | N/A | unit and slow | `uv run --group research pytest research/phase1/tests/test_stats.py -q` and `... -m slow` (V-19: block bootstrap, surrogates preserve circular autocovariance, calibration through the real pipeline at most 0.09) | ❌ W0 | ⬜ pending |
| TBD | TBD | 4 | D-17, D-32 | — | N/A | unit + replay | `uv run --group research pytest research/phase1/tests/test_modes.py -q` (V-20: no observation with date plus lag after the as-of date; 75-day staleness; carry rule; frozen yardstick; fresh-weight share; degraded flag names the carried inputs) | ❌ W0 | ⬜ pending |
| TBD | TBD | 1 | D-06, D-25 | — | N/A | unit on fixtures | `uv run --group research pytest research/phase1/tests/test_pboc_history.py -q` (V-21: BOM decode, header variants, 2003 M2 label, https rewrite, extended allowlist, 404 treated as missing) | ❌ W0 | ⬜ pending |
| TBD | TBD | 6 | D-22 | — | N/A | static | `uv run --group research pytest research/phase1/tests/test_prototype_doc.py -q` (V-22: numbers in `docs/PROTOTYPE.md` equal `results/*.json`; sources and ECB modified-information sentence present; labelled current vintage) | ❌ W0 | ⬜ pending |
| TBD | TBD | 5 | D-03 | — | N/A | static | `uv run --group research pytest research/phase1/tests/test_sources_section.py -q` (V-23: each notebook has a "Sources and modifications" cell naming every publisher) | ❌ W0 | ⬜ pending |
| TBD | TBD | all | — | — | N/A | static | `uv run --group research pytest research/phase0/tests/test_decisions_md.py -q` (V-24: rows added by this phase pass the three-cell lint and cite existing evidence) | ✅ | ⬜ pending |
| TBD | TBD | all | — | — | N/A | regression | `uv run --group research pytest research/phase0/tests -q` (V-25: Phase 1 suite green after the fixture-root change) | ✅ | ⬜ pending |
| TBD | TBD | all | D8 | — | N/A | static | extended `research/phase0/tests/test_naming.py` roots (V-26: the two forbidden dollar-index names appear in no new text root, URLs stripped) | partly | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] History fixture root `tests/fixtures_history/` and evidence root `research/phase1/evidence/` created; `scrub_check.py` (roots and per-family allowlist directory), `test_naming.py` and `test_no_returns_data.py` extended to cover them (D-23)
- [ ] `pyproject.toml`: the six pinned packages added to the `research` group, `research/phase1` added to `pythonpath` and `testpaths`, a `slow` marker; `uv lock`; `.planning/config.json` `workflow.test_command` and `workflow.build_command` updated
- [ ] `research/phase1/tests/conftest.py` without a duplicate `--families` option, and unique test basenames (or `--import-mode=importlib`)
- [ ] `.gitattributes` marking `methodology/*.toml`, `tests/golden/**` and `research/phase1/inputs/**` as `-text`
- [ ] `research/phase1/pboc_history.py` skeleton and its fixture-based tests
- [ ] NY Fed recorder call with `max_bytes=10_000_000` (or windowed) and a test that it does not raise `ResponseTooLarge`
- [ ] Framework install: `uv sync --group research` after `uv add`

---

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
