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
| SC2 | protocol hash matches bytes; contains every fixed item (targets, horizons, lags, families, alpha split, block, B, seed, split, labels); no CR; forbidden-name free | unit | `pytest research/phase2/tests/test_protocol.py -x` | no, Wave 0 |
| SC2 | protocol commit precedes every guarded commit; results carry `protocol_sha256`; freeze manifest ordered between them; planted-repo tests prove both branches | unit (git) | `pytest research/phase2/tests/test_protocol_order.py -x` | no, Wave 0 |
| SC2 | Preliminary date is the 27th of M+1 for all 153 prints; first return month is M+2; every window starts after its Preliminary date; purge counts equal the table above | unit | `pytest research/phase2/tests/test_alignment.py -x` | no, Wave 0 |
| SC3 | Hodrick statistic equals a brute-force definition on a small case; Newey-West column equals statsmodels `cov_hac`; max-T equals brute-force step-down on a planted case; FWER about 5 percent on null data (marked slow); block resampling reproducible for a fixed seed | unit / slow | `pytest research/phase2/tests/test_engine.py -x` | no, Wave 0 |
| SC3 | monthly construction: French `(Mkt-RF+RF)/100` to log; sentinel raises; RF equality across files; Bitcoin month-end log return on a toy daily series; last-common-month rule | unit (synthetic fixtures) | `pytest research/phase2/tests/test_returns_loader.py -x` | no, Wave 0 |
| SC3 | power table recomputed from N and ACF equals the committed results; "not determined" labelling rule on planted intervals; banned-phrase scan of the generated document | unit | `pytest research/phase2/tests/test_power_and_labels.py -x` | no, Wave 0 |
| SC1 | `docs/VALIDATION.md` equals the render; no typed numbers in the template; stand-in caption on every table; disclaimer constant tests (a to e) | unit | `pytest research/phase2/tests/test_validation_doc.py research/phase2/tests/test_disclaimer.py -x` | no, Wave 0 |
| SC4 | returns-loader and engine import boundaries; no `src/gli`, no `gli` module; lock holds the two pins and the seven packages and the runtime `dependencies` list stays empty | unit | `pytest research/phase2/tests/test_boundaries.py research/phase1/tests/test_lock_diff.py -x` | partly, Wave 0 edits `test_lock_diff.py` |
| D-12 | new-root scrub coverage, host allow-list, sidecar integrity and hash for `tests/fixtures_returns`; closed roots still reject returns ids | unit | `pytest research/phase2/tests/test_returns_fixtures.py research/phase1/tests/test_guards_phase1.py -x` and `python -I research/phase0/scrub_check.py` | no, Wave 0 |
| SC3 | each Phase 3 notebook re-executes offline to its committed results | slow | `pytest research/phase2/tests/test_notebooks_reexecute.py -m slow` | no, Wave 0 |
| DECISIONS | new rows pass both existing lints or the edited lints | unit | `pytest research/phase0/tests/test_decisions_md.py research/phase1/tests/test_decisions_phase2.py` | partly |

*Status: pending until the plans execute.*

---

## Per-Task Verification Map

*Filled by the plans (one row per task with its `<automated>` command and failure signal).*

---

## Wave 0 Requirements

- [ ] `research/phase2/tests/` with a `conftest.py` (reuse `repo_root`); add `research/phase2/tests` and `research/phase2` to `pyproject.toml` `testpaths`/`pythonpath`
- [ ] `test_protocol.py`, `test_protocol_order.py`, `test_alignment.py`, `test_engine.py`, `test_returns_loader.py`, `test_returns_fixtures.py`, `test_power_and_labels.py`, `test_validation_doc.py`, `test_disclaimer.py`, `test_boundaries.py`, `test_notebooks_reexecute.py`
- [ ] edit `research/phase1/tests/test_lock_diff.py` (pins, reachability roots, forbidden list) and `.gitattributes`
- [ ] extend `scrub_check.py` `DEFAULT_PATHS`; new D8/returns-id guard test for the new roots; the decision-lint handling
- [ ] framework install: `uv lock && uv sync --group research --frozen` after adding the two pins and the narwhals constraint

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Confirmatory-family design before the protocol is hashed | SC2 | Irreversible once hashed; an owner choice | `checkpoint:decision` before the hash task; record the answer verbatim |
| Standing disclaimer sentence wording | SC1 | Owner wording | Asked at the same checkpoint; held in `disclaimer.toml` |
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
