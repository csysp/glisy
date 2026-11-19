---
phase: 03-validation-brief-phase-2
plan: 12
subsystem: research-validation-decisions-and-g3-gate
tags: [research, decisions, phase-gate, owner-gate-g3]
status: partial-awaiting-g3

requires:
  - phase: 03-validation-brief-phase-2
    provides: docs/VALIDATION.md and research/phase2/disclaimer.toml (03-11), results files (03-07 to 03-10), protocol and freeze (03-06), evidence (03-04), the Phase 3 lint and K70 (03-02)
provides:
  - docs/DECISIONS.md rows K71 to K92 under the Phase 3 heading (protocol record, owner-answer records, information set, data freeze, licences, evidence-bar verdict, power, secondary results, 12 deviations, open owner items)
  - research/phase2/tests/test_decisions_phase3.py extended (K71 hash and order, topic coverage, French footer, owner-answer records, deviation topics, open-items last row, no "Decided", in_force still standing)
  - the full phase gate run green on the feature branch
affects: []

actuals:
  tokens: 7400    # chars/4 over the lines added to docs/DECISIONS.md and the lint test
  tasks: 2        # Tasks 1 and 2; Task 3 (the G3 owner checkpoint) is not attempted by design
  commits: 2      # MEASURED git rev-list --count plan_head_before..plan_head_after (code commits); the SUMMARY commit follows and is not counted
plan_head_before: d695e805b545b7f3e2ec72287b6c46e514696af2
plan_head_after: 144b054fe40d2af43cce2f7191d5c90dc14e79e1

tech-stack:
  added: []
  patterns:
    - Phase 3 DECISIONS rows cite stored evidence paths or existing docs/VALIDATION.md headings; owner items start with the Open (owner, G3) marker and no row starts with Decided

key-files:
  created: []
  modified:
    - docs/DECISIONS.md
    - research/phase2/tests/test_decisions_phase3.py

key-decisions:
  - "Owner answers D-01 to D-05 and D-16 to D-18 are recorded as records (K72, K73), never as new decisions"
  - "The evidence-bar verdict row (K77) and the last row (K92) are Open (owner, G3); nothing the owner must decide is decided"
  - "Executor-reported deviations from the plan summaries are recorded as 12 Deviation rows (K80 to K91)"

requirements-completed: []

duration: about 55 min of work, plus 17 min for the slow suite
completed: 2026-11-19
---

# Phase 3 Plan 12: Decisions record and the phase gate Summary

`docs/DECISIONS.md` now carries rows K71 to K92 recording the phase's protocol and hash, the owner's answers as records, the information set, the data freeze, the licences, the evidence-bar verdict (not met; proposed wording equals the standing line), the power statement, the secondary results, 12 deviations with reasons, and a last Open (owner, G3) row listing the owner items still open. The full phase gate is green. Work stops here: Task 3 (gate G3) is the owner's and was not attempted.

## What was built

- **K71 (Task 1, tracer):** the protocol `research/phase2/protocol.toml`, its SHA-256 (3a69019e...6d1be, quoted from the stored `.sha256` file), the single commit that added it (533b01cd87b993d84bc933be45ed8b52288eadcf), the order proof in `test_protocol_order.py` (D-10) and the `[engine]` pins. Test: `test_k71_records_the_protocol_hash_and_order` reads the digest from the `.sha256` file and never types it.
- **K72, K73:** records of D-01 to D-05 and D-16 to D-18, each starting "**Record (owner answers, 2026-11-18)".
- **K74 to K76:** the information set (Preliminary date equals the 27th of M+1 for all 153 prints; first admissible month M+2; lag 1 companion; limitation: real release dates unavailable), the data freeze (download date 2026-11-19, end month 2026-09, manifest and file hashes, 18 requests), and the licences (French footer wording from the evidence file, licence unverified; Coin Metrics credit not found because the terms page redirected to a host that was not followed; CBBTCUSD sidecar-only, cross-check verdict outside tolerance; obligations for G4 added to K65's list).
- **K77:** `Open (owner, G3)`: evidence bar not met (0 in-sample survivors on every split; smallest adjusted p 0.833, 0.598, 0.350), proposed wording equal to the standing line, `in_force` still standing.
- **K78, K79:** the power statement (prints per cell, family-level minimum detectable correlations, label counts per family and split, effective independent observations) and the secondary results, companions, Stambaugh diagnostic and band variant (named v1.1 candidate, not applied).
- **K80 to K91:** twelve Deviation rows: scaffold split 03-01 and 03-02; the DECISIONS lint option B; engine and design simulations pinned by hash; the pairs-bootstrap column not pre-registered; the CBBTCUSD tolerance widened from 0.02 to 0.05 and still exceeded; RF equality recorded descriptively; the evidence bar on family P only and the Bonferroni-over-survivors reading; the French footer correction and extra request; the 25-draw minimum detectable correlation planning and stand-in label in the wording builder; the union span of the splits; the Coin Metrics redirect stop; command re-shaping and the missing ledger file.
- **K92:** `Open (owner, G3)`: approve the results and keep or adopt the wording (one edit of `in_force`); K24; K27 and K30; the China items of K69 (K33, K56); K35; the v1.1 band candidate and any further target or predictor; CBBTCUSD body storage (K16); the CBBTCUSD tolerance; licence wording; the evidence-bar reading; the union span.
- **Lint additions:** topic coverage (protocol.toml, returns_freeze.json, D-01, D-16, D-17, D-18, Preliminary date, CBBTCUSD, Coin Metrics, stand-in, evidence bar, not determined), the French footer read from `research/phase2/evidence/french.jsonl`, owner answers as records, at least five Deviation rows covering 03-02, lint, pinned, pairs and tolerance, the last row Open with K24, K27, K30, K33, K56 and K35, no row starts with Decided, and `in_force = "standing"`.

## Phase gate results (run on the feature branch, 2026-11-19)

| Command | Result |
|---|---|
| `uv run --group research pytest -q -m "not slow"` | `1535 passed, 13 deselected in 116.69s` |
| `uv run --group research pytest -q -m slow` | `13 passed, 1535 deselected in 1024.89s (0:17:04)`, exit 0 |
| `uv run --group research pytest research/phase2/tests/test_decisions_phase3.py research/phase1/tests/test_decisions_phase2.py research/phase0/tests/test_decisions_md.py -q` | `55 passed` |
| `python -I research/phase0/scrub_check.py` | `scrub check: 1008 files scanned, 0 hits`, exit 0 |
| `python -I research/phase0/scrub_check.py --tokens-only docs .planning/phases/03-validation-brief-phase-2` | `scrub check: 36 files scanned, 0 hits` |
| `python -I research/phase0/render_call_log.py --check` | exit 0 |
| `python -I research/phase1/freeze.py --check` | `check: 0 difference(s)` |
| `python -I research/phase2/freeze_returns.py --check` | `freeze check: 2 files identical to a fresh build (end month 2026-09)` |
| `python -I research/phase2/build_validation_doc.py --check` | exit 0 |
| `pull_returns.count_requests()` | `18` (limit 25) |
| `python -m compileall -q research/phase0 research/phase1 research/phase2` | exit 0 |
| `test ! -d src/gli` | exit 0 (no `src/gli`) |
| `sha256sum methodology/gli-v1.0.toml` | `829b56937576071afc713c6fc68f87c470485a2ae78c8269cf56d068f3800f8c` (matches) |
| `sha256sum research/phase2/protocol.toml` | `3a69019e4afe02d1231d4dd709d48481351ee70a9b18ecfcca0a4e8243b6d1be` (equals the stored digest) |
| `pytest research/phase2/tests/test_protocol_order.py -q -rs` | `19 passed`, nothing skipped |
| `git branch --show-current` | `worktree-agent-ae1473853ba9fa003` (not main) |
| Acceptance greps | `Open (owner, G3)` lines: 2; `| **Deviation:` lines: 21 (was 9); `in_force = "standing"`: 1 |

After the slow suite `git status --short` was empty (no tracked file changed). `origin/main` is 3aebb901ad33817819de3dffdd27b0891834e890 at the start and at the end; nothing was pushed or merged.

## Deviations from Plan

None - plan executed as written for Tasks 1 and 2. Notes:

- Task 1 is a tracer: it was committed and its verify command re-run green (47 passed, then 55 after Task 2) before the expansion task.
- The plan-commit ledger file was not written because the worktree guard refused the compound command that creates it; the dispatch's base commit d695e805b545b7f3e2ec72287b6c46e514696af2 is recorded as `plan_head_before` and `commits` was measured with `git rev-list --count` against it (2).
- The plan's wording for row 9 says "and every deviation an executor reported in a SUMMARY"; the rows K87 to K91 carry those that changed or qualified a result, a pin, a source record or a disclosure, and the plan summaries (03-01 to 03-11) remain the full record for the smaller notes on how a plan's wording was read.

## Known Stubs

None.

## Threat Flags

None. This plan adds documentation rows and lint tests only; no endpoint, auth path, file access or schema.

## G3 outcome: approved (owner, 2026-11-19)

Option chosen: `approve`. Owner reply, verbatim: "approve and continue". No answers were given on the open items; K92 stays open. Recorded as K93. The earlier text below describes the state before the reply.

### Before the reply

Task 3 (`checkpoint:decision`, gate `blocking-human`) was not attempted: the owner has not answered. Nothing was pushed or merged to main, `in_force` still names the standing line, no server code exists.

What the owner needs at G3 (all in `docs/VALIDATION.md` and `docs/DECISIONS.md` K71 to K92):

1. Summary: 0 of 28 primary cells survived in sample (smallest adjusted p 0.833 in sample, 0.598 out of sample from 2019, 0.350 full); the evidence bar is not met; 0 survivors in S1 (84 cells) and S2 (672 cells); the data could detect only strong associations (family-level minimum detectable correlation up to 0.90 in sample and 0.95 out of sample for family P); the nulls are "not determined" (5, 8 and 11 of 28 in P) or "effects at or above X excluded", never absence.
2. Wording: the proposed sentence equals the standing line "The index has not been shown to forecast returns."; `in_force` is `standing`; the G3 change, if any, is one edit of `in_force` in `research/phase2/disclaimer.toml`.
3. Data and licences: French US is a stand-in for the S&P 500; French licence and Coin Metrics credit unverified; CBBTCUSD used only as a private cross-check, body withheld, largest difference 0.0534 against the 0.05 limit in 2015-01 only; data freeze 2026-11-19, end month 2026-09.
4. Exit test: `docs/VALIDATION.md` generated from executed notebooks (`--check` exit 0), protocol hash and order proven in git (19 order tests, none skipped), phase gate green (table above).
5. Open items: the last row K92.

Options for the owner: `approve`, `approve-with-answers`, `change`, `redirect`. The owner's reply and answers must be copied verbatim here when received.

## Self-Check: PASSED

- `docs/DECISIONS.md` rows K71 to K92: FOUND (grep for `^| K71 |` and `^| K92 |`)
- `research/phase2/tests/test_decisions_phase3.py` contains `test_k71_records_the_protocol_hash_and_order`: FOUND
- Commits ef616e5 and 144b054 are ancestors of HEAD: FOUND
