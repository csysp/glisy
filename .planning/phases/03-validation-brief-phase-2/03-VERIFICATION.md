---
phase: 03-validation-brief-phase-2
verified: 2026-11-24T15:00:00Z
status: passed
score: 4/4 must-haves verified
covered_files:
  - .planning/phases/03-validation-brief-phase-2/03-01-PLAN.md
  - .planning/phases/03-validation-brief-phase-2/03-01-SUMMARY.md
  - .planning/phases/03-validation-brief-phase-2/03-02-PLAN.md
  - .planning/phases/03-validation-brief-phase-2/03-02-SUMMARY.md
  - .planning/phases/03-validation-brief-phase-2/03-03-PLAN.md
  - .planning/phases/03-validation-brief-phase-2/03-03-SUMMARY.md
  - .planning/phases/03-validation-brief-phase-2/03-04-PLAN.md
  - .planning/phases/03-validation-brief-phase-2/03-04-SUMMARY.md
  - .planning/phases/03-validation-brief-phase-2/03-05-PLAN.md
  - .planning/phases/03-validation-brief-phase-2/03-05-SUMMARY.md
  - .planning/phases/03-validation-brief-phase-2/03-06-PLAN.md
  - .planning/phases/03-validation-brief-phase-2/03-06-SUMMARY.md
  - .planning/phases/03-validation-brief-phase-2/03-07-PLAN.md
  - .planning/phases/03-validation-brief-phase-2/03-07-SUMMARY.md
  - .planning/phases/03-validation-brief-phase-2/03-08-PLAN.md
  - .planning/phases/03-validation-brief-phase-2/03-08-SUMMARY.md
  - .planning/phases/03-validation-brief-phase-2/03-09-PLAN.md
  - .planning/phases/03-validation-brief-phase-2/03-09-SUMMARY.md
  - .planning/phases/03-validation-brief-phase-2/03-10-PLAN.md
  - .planning/phases/03-validation-brief-phase-2/03-10-SUMMARY.md
  - .planning/phases/03-validation-brief-phase-2/03-11-PLAN.md
  - .planning/phases/03-validation-brief-phase-2/03-11-SUMMARY.md
  - .planning/phases/03-validation-brief-phase-2/03-12-PLAN.md
  - .planning/phases/03-validation-brief-phase-2/03-12-SUMMARY.md
  - .planning/phases/03-validation-brief-phase-2/03-13-SUMMARY.md
  - docs/VALIDATION.md
  - research/phase2/build_validation_doc.py
  - research/phase2/disclaimer.toml
  - research/phase2/v2/protocol.toml
covered_digest: "v4:sha256:6bbc280e19c8e7d54465716f4d258db4d0ce3b8b4a1154b27fd232fbfa3de39d"
behavior_unverified: 0
overrides_applied: 0
---

# Phase 3: Validation (brief phase 2) Verification Report

**Phase Goal:** The owner knows what the index can and cannot honestly be said to do, and what forecasting disclaimer wording is justified, from a protocol that was fixed before any result was computed.
**Verified:** 2026-11-24
**Status:** passed
**Re-verification:** No, initial verification (no previous VERIFICATION.md)
**Branch / HEAD:** claude/admiring-meitner-yupx2k @ 3f0e5aa (includes 03-13 protocol v2 amendment and K112)

## Goal Achievement

Context: protocol v2 (Bitcoin removed by the owner, 2026-11-23) supersedes protocol v1. v1 results are intact and disclosed, not deleted. The report in `docs/VALIDATION.md` is generated from the v2 results. Result: no cell survived in any family or split, the evidence bar is not met, and the proposed wording equals the standing sentence "The index has not been shown to forecast returns." (`in_force = "standing"`).

### Observable Truths (ROADMAP success criteria SC1 to SC4)

| # | Truth | Status | Evidence (run by the verifier unless marked) |
|---|-------|--------|----------|
| SC1 | Results are published in `docs/VALIDATION.md` and the disclaimer wording is fixed there as the proposal the owner approves at G3 | VERIFIED | `docs/VALIDATION.md` is 1401 lines with sections: Summary, Version history, What was pre-registered, Data and information set, What the data can detect (power), Primary family (three splits plus lag-1 companion), Evidence bar verdict, Secondary families S1/S2, Sub-samples and sensitivities, Stambaugh, Band variant, **Proposed disclaimer wording**, Assumptions and limitations, Sources, Owner decisions, Appendices A to C (every cell). `build_validation_doc.py --check` exit 0 (document byte-identical to a fresh build from the results JSON). `research/phase2/disclaimer.toml` holds standing = proposed = "The index has not been shown to forecast returns.", `in_force = "standing"`. Owner approval recorded as DECISIONS K112 (2026-11-24); the quoted owner reply is the orchestrator's record, not independently verifiable by me. |
| SC2 | Protocol pre-registered and hashed before any result: fixed targets and horizons, lags 0 to 6, nulls, test family and multiple-testing correction, information set (returns begin after each print's Preliminary date) | VERIFIED | `research/phase2/v2/protocol.toml` contains `[[targets]]` (6 French files), `[horizons] 1,3,6,12`, `[lags] 0..6`, `[families]` P/S1/S2 with alphas 0.04/0.008/0.002, `[null]` circular block resampling plus Westfall-Young step-down max-T, `[alignment]` (first admissible return month M+2 after the Preliminary date, window M+2+l), `[evidence_bar]`, `[power]`, `[labels]`, `[wording]`, `[order]`. `sha256sum` of v2 protocol = 6d874e9f...72b2e4, equal to `protocol.toml.sha256`; v1 protocol = 3a69019e...6d1be (as documented). Independent git-order check: v1 protocol commit 533b01c (11-19 15:00) < v1 freeze 9394ab4 (15:02) < first v1 results 6647d21 (16:11) < first doc b7b7bc9 (17:12); v2 protocol 4ec2a2d (11-23 22:26, touches only protocol.toml and .sha256) < v2 freeze 3d31f38 (22:30) < first v2 results 2baab4e (22:33). `pytest research/phase2/tests/test_protocol_order.py`: 33 passed. All ten results JSONs (v1 and v2) carry `protocol_sha256`, `freeze_sha256`, `methodology_sha256`. `methodology/gli-v1.0.toml` sha256 829b5693... matches its `.sha256` and the protocol's pin. |
| SC3 | All lags 0 to 6 and all nulls published including those showing nothing, with HAC or block-bootstrap intervals, out-of-sample from 2019, sub-samples, a power statement; no "no relationship" claim from an underpowered null | VERIFIED | Lag 0 is family P (24 cells) and S1 (72); lags 1 to 6 are S2 (576 cells); all three families are tabulated in full on three splits (in-sample purged, out-of-sample from 2019-01, full) in Appendices A to C. Intervals: Hodrick 1B and Newey-West (HAC) plus null-imposed block resampling p-values (protocol `[intervals]`, `[null]`). Sub-samples and sensitivities (blocks 3/12, unpurged split) in the section "Sub-samples and sensitivities". Power statement: MDC table per family and sample (for example P in sample 0.40 to 0.85; S2 in sample 221 of 576 cells reached no MDC on the grid). Labels "not determined" and "effects at or above X excluded" are used; document states it "does not claim" no association. `grep -i "no relationship"` finds no use in `docs/VALIDATION.md`. Not-significant cells are reported (P smallest adjusted p 0.827 / 0.493 / 0.283). |
| SC4 | Validation runs on the frozen methodology file and touches no store, adapter or server code; `statsmodels` and `scipy` only in the research extra, never in the image | VERIFIED | `git diff --name-status 617cab7 HEAD` outside `research/phase2` and `.planning` shows only `.gitattributes`, `docs/*`, `pyproject.toml`, `uv.lock`, test/scrub guard files in phase0/phase1, and `tests/fixtures_returns/*` (data fixtures). `git diff --stat 617cab7 HEAD -- methodology tests/golden` is empty (frozen files unchanged). `test ! -d src/gli` passes (no `src/` at all). `pyproject.toml`: `dependencies = []`; `scipy==1.18.1` and `statsmodels==0.15.0` appear only in `[dependency-groups] research`. No `gli`, `fastapi`, `uvicorn` or `sqlite3` imports in `research/phase2` (grep empty). No Dockerfile exists. |

**Score:** 4/4 truths verified (0 behavior-unverified).

### Commands run

| Command | Result |
|---|---|
| `uv run --group research pytest -q -m "not slow"` | 1626 passed, 18 deselected, 133 s, exit 0 |
| `python -I research/phase0/scrub_check.py` | 1013 files scanned, 0 hits (only ALLOWED fixture-listing tokens) |
| `research/phase1/freeze.py --check` | 0 differences |
| `research/phase2/freeze_returns.py --check` | 2 files identical to fresh build (end month 2026-09) |
| `research/phase2/freeze_returns.py --version 2 --check` | 2 files identical to fresh build (end month 2026-09) |
| `research/phase2/build_validation_doc.py --check` | exit 0 |
| `pytest research/phase2/tests/test_protocol_order.py` | 33 passed |
| `test ! -d src/gli` | OK |
| Slow suite (18 tests) | NOT re-run, per instruction; "18 passed" is the executor's report in the worktree (03-13-SUMMARY), cited not verified |

### Requirements Coverage

Phase 3 declares no requirements (research phase); none orphaned.

### Anti-Patterns

No debt markers examined as blockers: the guard tests and scrub pass. Banned phrase "no relationship" and the forbidden dollar-index names are absent from `docs/VALIDATION.md`.

### Human Verification Required

None outstanding for this phase. The one human gate, G3, is recorded as approved (K112, 2026-11-24).

## Warnings and things not verified

1. **ROADMAP bookkeeping is stale (WARNING, not a goal failure).** `.planning/ROADMAP.md` still shows Phase 3 unchecked, "Plans: 1/12 plans executed", and plans 03-02 to 03-12 as `[ ]`; 03-13 is not listed. The orchestrator should update ROADMAP and STATE (I did not modify them).
2. **K112 not independently verifiable.** The G3 approval ("approve g3 start phase 4") exists only as a DECISIONS row and summary note written by the agent; I cannot confirm the owner's message. The gate record is consistent across `docs/DECISIONS.md` and 03-12-SUMMARY.
3. **v2 independence is self-asserted.** The v2 protocol states no v1 result informed any choice, but v2 was authored after v1 results were known. It is fully disclosed (Version history, `[amendment]`, v1 kept intact and git-ordered), and both versions give zero survivors, so the choice cannot have produced a pass. Noted for the owner, not a gap.
4. **Licences unverified.** The French library licence and (v1 only) Coin Metrics terms were not verified; the document says so and rests on the owner's 2026-11-23 fair-use instruction, with K29 obligations deferred to G4.
5. **Known minor items carried in the document**: the unrendered appendix tables, and the union split span (disclosed under "Owner decisions needed at G3", accepted by G3 approval per K112).
6. Statistical validity of the engine (block resampling, step-down max-T, Hodrick 1B) was verified only through the presence of passing tests and pinned hashes (inference.py sha256 c3632d26..., etc.), not by independent re-derivation.

## Gaps Summary

No gaps. All four ROADMAP success criteria are satisfied in the repository as it stands, the order-of-work proof holds in git history for both protocol versions, and the phase's findings (evidence bar not met, standing line kept) follow from the pre-registered rule.

---

_Verified: 2026-11-24_
_Verifier: Claude (gsd-verifier)_
