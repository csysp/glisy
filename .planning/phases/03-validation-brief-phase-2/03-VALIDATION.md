---
phase: "03"
slug: "validation-brief-phase-2"
# status lifecycle: draft (seeded by plan-phase) -> validated (set by validate-phase)
status: draft
nyquist_compliant: false
wave_0_complete: false
created: "2026-11-18"
---

# Phase 3 - Validation Strategy

> Per-phase validation contract for feedback sampling during execution. Derived from the "Validation Architecture" section of `03-RESEARCH.md`; the per-task map below is filled by the plans.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest 9.2.0 (pinned) |
| **Config file** | `pyproject.toml` `[tool.pytest.ini_options]` (add `research/phase2/tests` to `testpaths` and `research/phase2` to `pythonpath`; marker `slow`) |
| **Quick run command** | `uv run --group research pytest -q -m "not slow" research/phase2/tests` |
| **Full suite command** | `uv run --group research pytest -q -m "not slow" && uv run --group research python -I research/phase0/scrub_check.py` |
| **Slow suite** | `uv run --group research pytest -q -m slow` (about 11 minutes at the end of Phase 2; notebook re-execution and simulation-based checks) |
| **Estimated runtime** | quick under 30 s; full about 90 s |

---

## Sampling Rate

- **After every task commit:** run the quick command (simulation-based tests use small B and are marked `slow` when above 30 s)
- **After every plan wave:** run the full suite command plus the scrub check
- **Before the phase gate (G3):** the slow suite green and `docs/VALIDATION.md` byte-equal to its render
- **Max feedback latency:** 30 seconds for the quick command

---

## Requirement-to-Test Map (from the research; the plans bind these to tasks)

| ID | Behavior | Test Type | Automated Command | File Exists? |
|----|----------|-----------|-------------------|-------------|
| SC2 | protocol hash matches bytes; contains every fixed item (targets, horizons, lags, families, alpha split, block, B, seed, split, labels); engine and design simulations pinned; no CR; forbidden-name free | unit | `pytest research/phase2/tests/test_protocol.py -x` | no, plan 03-06 |
| SC2 | protocol commit precedes the freeze and every guarded commit; the freeze precedes every result; results carry `protocol_sha256` and `freeze_sha256`; planted-repo tests prove both branches | unit (git) | `pytest research/phase2/tests/test_protocol_order.py -x` | no, plan 03-06 |
| SC2 | Preliminary date is the 27th of M+1 for all 153 prints; first return month is M+2; every window starts after its Preliminary date; purge counts equal the research table at a planted end month | unit | `pytest research/phase2/tests/test_alignment.py -x` | no, plan 03-03 |
| SC3 | Hodrick statistic equals a brute-force definition on a small case; Newey-West column equals statsmodels HAC; max-T equals brute-force step-down on a planted case; block resampling reproducible for a fixed seed; boundary | unit | `pytest research/phase2/tests/test_inference.py -x` | no, plan 03-05 |
| SC3 | FWER of the step-down max-T near 5 percent on simulated nulls; single-cell size at h 12 | slow | `pytest research/phase2/tests/test_inference_null.py -m slow` | no, plan 03-05 |
| SC3 | monthly construction: French `(Mkt-RF+RF)/100` to log; sentinel and gap raise; hostile zips refused; RF comparison; Bitcoin month-end log return; last-common-month rule | unit (synthetic and real fixtures) | `pytest research/phase2/tests/test_returns_loader.py research/phase2/tests/test_loader_boundary.py -x` | no, plan 03-04 |
| SC3 | minimum detectable correlation, "not determined" labelling rule on planted intervals, evidence bar on P only, wording rule, banned phrase | unit | `pytest research/phase2/tests/test_power_rules.py -x` | no, plan 03-05 |
| SC3 | every cell of P, S1, S2 recorded per split; labels and the verdict recomputable from stored values; companions descriptive | unit | `pytest research/phase2/tests/test_primary_results.py research/phase2/tests/test_secondary_results.py research/phase2/tests/test_robustness_results.py -x` | no, plans 03-08 to 03-10 |
| SC1 | `docs/VALIDATION.md` equals the render; no typed numbers in the template (with teeth); stand-in caption on every French US table; every cell, lag and null published; disclaimer constant tests (a to e) | unit | `pytest research/phase2/tests/test_validation_doc.py research/phase2/tests/test_disclaimer.py -x` | no, plan 03-11 |
| SC4 | lock holds the two pins and exactly seven new packages, runtime `dependencies` empty; HAC fit runs from a collected Phase 3 test; no `src/gli`, no `gli` module | unit | `pytest research/phase2/tests/test_stack_phase3.py research/phase1/tests/test_lock_diff.py research/phase2/tests/test_guards_phase3.py -x` | partly, plan 03-01 edits `test_lock_diff.py` |
| D-12 | new-root scrub coverage and allowlists; host allow-list, sidecar integrity, withheld CBBTCUSD body and request count for `tests/fixtures_returns`; closed roots reject CBBTCUSD, target ids and source markers | unit | `pytest research/phase2/tests/test_scrub_returns.py research/phase2/tests/test_guards_phase3.py research/phase2/tests/test_returns_fixtures.py -x` and `python -I research/phase0/scrub_check.py` | no, plans 03-01 and 03-04 |
| SC3 | each Phase 3 notebook equals its cells file, makes no network call, and re-executes offline to its committed results | static / slow | `pytest research/phase2/tests/test_notebooks_p3_reexecute.py -m slow` | no, plan 03-07 |
| DECISIONS | old lints stop at the Phase 3 heading with unchanged scope; Phase 3 rows pass the Phase 3 lint | unit | `pytest research/phase0/tests/test_decisions_md.py research/phase1/tests/test_decisions_phase2.py research/phase2/tests/test_decisions_phase3.py` | partly, plans 03-02 and 03-12 |

*Status: pending until the plans execute.*

---

## Per-Task Verification Map

One row per task: its first `<automated>` command (the plan lists further commands) and the failure signal. All commands run from the repository root with `uv run --group research` in front of `pytest` / `python`.

| Plan-Task | Wave | Automated command | Fails when |
|-----------|------|-------------------|------------|
| 03-01-1 (tracer) | 1 | `pytest research/phase1/tests/test_lock_diff.py research/phase2/tests/test_stack_phase3.py -q` | non-zero exit, "no tests ran", fewer than 9 passed |
| 03-01-2 | 1 | `pytest research/phase2/tests/test_scrub_returns.py research/phase0/tests/test_scrub_check.py research/phase1/tests/test_scrub_history.py -q` | non-zero exit, "no tests ran", "failed" |
| 03-01-3 | 1 | `pytest research/phase2/tests/test_guards_phase3.py research/phase1/tests/test_guards_phase1.py research/phase0/tests/test_no_returns_data.py -q` | non-zero exit, "failed", fewer than 15 passed |
| 03-02-1 (tracer) | 2 | `pytest research/phase2/tests/test_nbrun2.py research/phase1/tests/test_nbrun.py -q` | non-zero exit, "failed", fewer than 8 passed |
| 03-02-2 | 2 | `pytest research/phase2/tests/test_decisions_phase3.py research/phase1/tests/test_decisions_phase2.py research/phase0/tests/test_decisions_md.py -q` | non-zero exit, "no tests ran", "failed" |
| 03-03-1 (tracer) | 2 | `pytest research/phase2/tests/test_alignment.py -q` | non-zero exit, fewer than 3 passed |
| 03-03-2 | 2 | `pytest research/phase2/tests/test_alignment.py -q` | non-zero exit, "failed", fewer than 8 passed |
| 03-04-1 (tracer) | 2 | `python -I research/phase2/pull_returns.py --part tracer` | non-zero exit, "SELF-CHECK FAILED", "STOP:", "DENIED:", or "SELF-CHECK OK" absent |
| 03-04-2 | 2 | `python -I research/phase2/pull_returns.py --part french` | non-zero exit, "STOP:" or "DENIED:", fewer than five " last 20" lines |
| 03-04-3 | 2 | `python -I research/phase2/pull_returns.py --part fred` | non-zero exit, "STOP:" or "DENIED:", "within tolerance" absent |
| 03-05-1 (tracer) | 2 | `pytest research/phase2/tests/test_inference.py -q` | non-zero exit, fewer than 9 passed |
| 03-05-2 | 2 | `pytest research/phase2/tests/test_power_rules.py research/phase2/tests/test_inference.py -q` | non-zero exit, "failed", fewer than 17 passed |
| 03-05-3 | 2 | `python -I research/phase2/protocol_sims/design_sims.py` | non-zero exit, "Traceback", JSON absent afterwards |
| 03-06-1 (tracer) | 3 | `pytest research/phase2/tests/test_protocol.py -q` | non-zero exit, fewer than 8 passed |
| 03-06-2 | 3 | `pytest research/phase2/tests/test_protocol_order.py research/phase1/tests/test_prereg_order.py -q` | non-zero exit, "skipped" or "failed" |
| 03-06-3 | 3 | `python -I research/phase2/freeze_returns.py --check` | non-zero exit, a line naming a differing file |
| 03-07-1 (tracer) | 4 | `python -I research/phase2/nbrun2.py research/phase2/notebooks/01_panel.cells.py research/phase2/notebooks/01_panel.ipynb` | non-zero exit, "CellExecutionError" or "Traceback" |
| 03-07-2 | 4 | `pytest research/phase2/tests/test_validate.py -q` | non-zero exit, "failed", fewer than 6 passed |
| 03-08-1 (tracer) | 5 | `python -I research/phase2/nbrun2.py research/phase2/notebooks/02_primary.cells.py research/phase2/notebooks/02_primary.ipynb` | non-zero exit, "CellExecutionError" or "Traceback" |
| 03-08-2 | 5 | `pytest research/phase2/tests/test_primary_results.py -q` | non-zero exit, "failed", fewer than 6 passed |
| 03-09-1 (tracer) | 5 | `python -I research/phase2/nbrun2.py research/phase2/notebooks/03_secondary.cells.py research/phase2/notebooks/03_secondary.ipynb` | non-zero exit, "CellExecutionError" or "Traceback" |
| 03-09-2 | 5 | `pytest research/phase2/tests/test_secondary_results.py -q` | non-zero exit, "failed", fewer than 6 passed |
| 03-10-1 (tracer) | 5 | `python -I research/phase2/nbrun2.py research/phase2/notebooks/04_robustness.cells.py research/phase2/notebooks/04_robustness.ipynb` | non-zero exit, "CellExecutionError" or "Traceback" |
| 03-10-2 | 5 | `pytest research/phase2/tests/test_robustness_results.py -q` | non-zero exit, "failed", fewer than 5 passed |
| 03-10-3 | 5 | `python -I research/phase2/nbrun2.py research/phase2/notebooks/05_diagnostics.cells.py research/phase2/notebooks/05_diagnostics.ipynb` | non-zero exit, "CellExecutionError" or "Traceback" |
| 03-11-1 (tracer) | 6 | `python -I research/phase2/build_validation_doc.py` | non-zero exit, "Traceback", "wrote docs/VALIDATION.md" absent |
| 03-11-2 | 6 | `pytest research/phase2/tests/test_validation_doc.py research/phase2/tests/test_guards_phase3.py -q` | non-zero exit, "failed", fewer than 18 passed |
| 03-11-3 | 6 | `pytest research/phase2/tests/test_disclaimer.py research/phase2/tests/test_validation_doc.py research/phase2/tests/test_protocol_order.py -q` | non-zero exit, "skipped" or "failed", fewer than 25 passed |
| 03-12-1 (tracer) | 7 | `pytest research/phase2/tests/test_decisions_phase3.py research/phase1/tests/test_decisions_phase2.py research/phase0/tests/test_decisions_md.py -q` | non-zero exit, "no tests ran", "failed" |
| 03-12-2 | 7 | `pytest -q -m "not slow"` (then the slow suite, scrubs, freeze checks, request count, hashes) | non-zero exit, "failed" or "error" |
| 03-12-3 | 7 | checkpoint:decision G3 (blocking-human) | owner reply absent or not one of the four option ids |

Sampling continuity: every task has an automated command; no three consecutive tasks lack one.

---

## Wave 0 Requirements

- [ ] `research/phase2/tests/` with its own `conftest.py` (`repo_root`); `research/phase2/tests` and `research/phase2` in `pyproject.toml` `testpaths`/`pythonpath` (plan 03-01)
- [ ] test files, with basenames unique across all three test trees: `test_stack_phase3.py`, `test_scrub_returns.py`, `test_guards_phase3.py` (03-01); `test_nbrun2.py`, `test_decisions_phase3.py` (03-02); `test_alignment.py` (03-03); `test_returns_fixtures.py`, `test_returns_loader.py`, `test_loader_boundary.py` (03-04); `test_inference.py`, `test_power_rules.py`, `test_inference_null.py` (03-05); `test_protocol.py`, `test_protocol_order.py`, `test_returns_freeze.py` (03-06); `test_validate.py`, `test_notebooks_p3_reexecute.py` (03-07); `test_primary_results.py`, `test_secondary_results.py`, `test_robustness_results.py` (03-08 to 03-10); `test_validation_doc.py`, `test_disclaimer.py` (03-11)
- [ ] edit `research/phase1/tests/test_lock_diff.py` (pins, reachability roots, forbidden list) and `.gitattributes` (plan 03-01)
- [ ] extend `scrub_check.py` `DEFAULT_PATHS` and `--returns-families`; new returns-id, marker, D8, K36 and legacy-level guard test; the decision-lint handling (option B: old lints stop at the Phase 3 heading, plan 03-02)
- [ ] framework install: `uv add --group research scipy==1.18.1 statsmodels==0.15.0` after adding the `narwhals<2.29` constraint (plan 03-01)

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Confirmatory-family design before the protocol is hashed | SC2 | Irreversible once hashed; an owner choice | Answered by the owner during planning (D-16); recorded in DECISIONS by plan 03-12; no further checkpoint |
| Standing disclaimer sentence wording | SC1 | Owner wording | Answered by the owner during planning (D-17); held in `research/phase2/disclaimer.toml`, pinned by `test_disclaimer.py` |
| Gate G3 approval of results and proposed wording | SC1, SC3 | Owner gate | Present results including nulls; wait for the owner |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 30 s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
