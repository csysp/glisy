---
phase: 03-validation-brief-phase-2
plan: 06
subsystem: research-pre-registration
tags: [research, pre-registration, protocol, hash, git-ancestry, data-freeze, d-10, d-15, d-16]
status: complete

requires:
  - phase: 03-validation-brief-phase-2
    provides: plan 03-03 alignment, plan 03-04 returns fixtures and loader, plan 03-05 engine, power rules and design simulations
provides:
  - research/phase2/protocol.toml and protocol.toml.sha256 - the hashed pre-registration (SC2)
  - research/phase2/tests/test_protocol.py - content pins, engine and frozen-file hash pins, synthetic primary-family tracer verdict
  - research/phase2/tests/test_protocol_order.py - git-ancestry proof protocol < freeze < any result
  - research/phase2/freeze_returns.py with a --check mode, and the data freeze research/phase2/inputs/returns_monthly.csv and returns_freeze.json
  - research/phase2/tests/test_returns_freeze.py
affects: [03-07, 03-08, 03-09, 03-10, 03-11, 03-12]

actuals:
  tokens: 18700   # chars/4 over the five hand-written files (protocol, three test files, freeze script); the generated inputs are excluded
  tasks: 3
  commits: 4      # MEASURED git rev-list --count plan_head_before..plan_head_after (code commits); the SUMMARY commit follows and is not counted
plan_head_before: 79b95300bb3e6e118060478a7ff185f9bb5d161d
plan_head_after: ddcd674463e938289085d2bceee807ddfd9f246a

tech-stack:
  added: []
  patterns:
    - the protocol is read as bytes by tests; every rule number is pinned and the method code is pinned by SHA-256 in an [engine] table
    - the order of protocol, freeze and results is proved from git history with strict merge-base ancestry, in both directions on throwaway repositories
    - the freeze is rebuilt from recorded fixtures only (no request) and --check compares bytes

key-files:
  created:
    - research/phase2/protocol.toml
    - research/phase2/protocol.toml.sha256
    - research/phase2/tests/test_protocol.py
    - research/phase2/tests/test_protocol_order.py
    - research/phase2/freeze_returns.py
    - research/phase2/inputs/returns_monthly.csv
    - research/phase2/inputs/returns_freeze.json
    - research/phase2/tests/test_returns_freeze.py
  modified: []

key-decisions:
  - "The evidence-bar threshold is worded exactly as the engine computes it: oos_alpha divided by the number of survivors (Bonferroni over the survivors, the first Holm step applied to every survivor), not full Holm (owner-visible)"
  - "cross_check.status records 'outside tolerance' with the measured numbers and says the tolerance is NOT loosened; the owner decision on it is left open"
  - "Label intervals use the Hodrick 1B 95 percent interval on r, as the later plans already assume (03-08, 03-09)"
  - "The freeze manifest carries a supporting_files list (library page, developed-markets details page, PriceUSD definition) in addition to the seven series fixtures"

requirements-completed: []

duration: about 30min
completed: 2026-11-19
---

# Phase 3 Plan 06: Protocol, hash, order test and data freeze Summary

The validation protocol is committed and hashed alone (commit 533b01c, three paths), the git-ancestry test proves protocol before freeze before any result, and the return data are frozen offline from the recorded fixtures (154 months, 2013-12 to 2026-09) in a later commit; no statistic pairing the index with a return exists anywhere.

## What was run and what it showed

| Check | Result |
|-------|--------|
| `pytest research/phase2/tests/test_protocol.py -q` (Task 1, before its commit) | 13 passed |
| hash one-liner (`sha256(protocol.toml) == protocol.toml.sha256`) | `hash ok` (digest `3a69019e4afe02d1231d4dd709d48481351ee70a9b18ecfcca0a4e8243b6d1be`) |
| acceptance greps on the protocol | `^\[evidence_bar\]` 1, `^\[\[targets\]\]` 7, `has not been shown to forecast` 0 |
| `git ls-files` for inputs, validate, notebooks, results, docs/VALIDATION.md at the Task 1 commit | empty (the protocol commit touches exactly its three paths: `git show --stat 533b01c`) |
| `pytest test_protocol_order.py` plus `research/phase1/tests/test_prereg_order.py -q` (Task 2) | 30 passed (the first run had 1 failure, a wrong assertion in my own throwaway-repository test, fixed before its commit) |
| `git diff --stat HEAD -- research/phase1/tests/test_prereg_order.py` | empty |
| `freeze_returns.py` run once (offline), then `--check` | wrote 154 months, 2013-12 to 2026-09, 7 fixtures; check: 2 files identical to a fresh build (end month 2026-09) |
| `pytest test_protocol.py test_protocol_order.py test_returns_freeze.py -q -rs` | 49 passed, 0 skipped (13 + 19 + 17) |
| `research/phase1/freeze.py --check` | `check: 0 difference(s)` (Phase 2 freeze untouched) |
| `pytest -m "not slow" -q` (whole fast suite, alone in the wave) | 1309 passed, 8 deselected, 107.9 s |
| `scrub_check.py` (default paths) | 993 files scanned, 0 hits; `--returns-families=french,coinmetrics,fred`: 27 files, 0 hits |
| `git diff --stat` base..HEAD over methodology, research/phase1, tests/golden, tests/oracle, docs, .planning | empty (frozen paths and DECISIONS untouched) |

The order test now exercises the real history: after the freeze commit its real-checkout test requires 533b01c to be a strict ancestor of 9394ab4 (the commit that adds `research/phase2/inputs/*`), and it passes with nothing skipped. Commit times: protocol 15:00:18, order test 15:01:18, freeze 15:02:20, freeze tests 15:03:12 (UTC, 2026-11-19).

## The protocol (what it fixes)

Tables: meta, frozen, engine, targets (7), cross_check, construction, alignment, predictors, horizons, lags, statistic, families (P, S1, S2), null, intervals, splits, subsamples, sensitivities, evidence_bar, power, labels, diagnostics (with band_variant), wording, freeze, order. Pinned: block 6, 20,000 resamples, seed 20261118; power 2,000 resamples, seed 20261119, target power 0.8, grid 0.00 to 0.95 in 0.05 steps; horizons 1, 3, 6, 12; lags 0 to 6; families P (28 cells, alpha 0.04), S1 (84, 0.008), S2 (672, 0.002); purged split ending 2018-12, out of sample from 2019-01; sub-sample exclusion 2020-03 to 2022-12; block sensitivities 3 and 12; band variant seed 20261120, block 12, 2,000 resamples. No key holds a sample size or an end month; the standing sentence and the forbidden dollar-index names are absent (tests assert it).

Pinned SHA-256 (recomputed from my worktree, not copied from summaries): `methodology/gli-v1.0.toml` 829b5693...800f8c, history `expected_monthly.csv` b4d611b9...5eeb3, `inference.py` c3632d26..., `power_rules.py` 9ba1941f..., `alignment.py` 2d9040d2..., `returns_loader.py` 94d46348..., `protocol_sims/design_sims.json` 7ba2175d... (full digests are in the protocol; `test_protocol.py` compares each with the file bytes).

The tracer (inside `test_protocol.py`) runs family P on a synthetic panel (stdlib `random.Random(7)`, 7 targets, AR(1) level path, 40 in-sample and 40 out-of-sample prints) through `inference.null_r`, `stepdown_maxt`, `one_sided_p`, then `power_rules.evidence_bar` and `proposed_wording` with the protocol's block, resamples, seed, alphas and template and a planted standing string: with no planted signal the bar is not met and the wording equals the planted string; the verdict is identical on a second run; a second case with a planted signal in one target meets the bar and fills the template. Synthetic data only.

## Decisions Made

- **Order of commits (D-10):** protocol, hash and its content test in one commit that touches only those three paths; then the order test; then the freeze; then the freeze test. The ancestry test covers the later steps.
- **Freeze content beyond the plan's key list:** `end_month_rule`, `downloaded_utc_first/last`, `months`, `monthly_csv`, `supporting_files` (the French library page, the Developed Markets details page and the PriceUSD definition page, with hashes), per-entry `first_date`/`last_date` and `return_months` for Bitcoin, and a `rf_differences` record per regional file. `download_date` is the UTC date of the last fetch (all seven series fixtures were fetched on 2026-11-19, 01:28:06 to 01:32:52).
- For Bitcoin, a file entry's `rows` is the number of daily rows (4,766) and `first_month`/`last_month` are the first and last derived return months (2013-12 and 2026-10); for French files they are the rows of the monthly section.

## Facts recorded in the freeze (descriptive, files only)

- **E, the last common month: 2026-09.** French files end 2026-09; Bitcoin's last complete month is 2026-10, so it is cut at E by the rule. First month 2013-12 (Bitcoin's first return month). The CSV has 154 months and 8 columns.
- **Download date: 2026-11-19.** Series file hashes are in the manifest (for example the US file `b03d39e4...8618`, the PriceUSD daily file `56ab5fbf...4197`). Digest of the manifest `011ea1ec...ffe19`, of the CSV `92f51318...c4e0`.
- **RF comparison:** each regional file against the US file, 435 overlapping months, 2 differing (1995-04, 0.45 against 0.44; 2025-07, 0.35 against 0.34), largest difference 0.01 percentage points. Each file's own RF is used, as the protocol says.
- **CBBTCUSD cross-check verdict (copied from the evidence, not decided here):** outside tolerance. Over 142 common months, correlation 0.9983 (limit at least 0.99, met), median absolute difference 0.0023 (limit at most 0.01, met), maximum absolute difference 0.0534 (limit at most 0.05, NOT met), the one month over the limit being 2015-01. The protocol's `cross_check.status` says exactly this and that the tolerance is not loosened.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] A wrong assertion in my own throwaway-repository test**
- **Found during:** Task 2, first run
- **Issue:** `test_a_result_committed_before_the_freeze_is_a_violation` asserted that the protocol-precedes check was non-empty; in that scenario the protocol does precede everything, so it is empty.
- **Fix:** the assertion states the true fact (protocol precedes everything) and the freeze-versus-result check carries the violation.
- **Files modified:** research/phase2/tests/test_protocol_order.py
- **Commit:** 98f166b (fixed before the commit)

Otherwise none: the plan was executed as written. Two small additions the plan did not list (not deviations in behaviour): a merge-commit case in the order test's throwaway repositories, and a `result_digest_problems` helper with planted-file tests so the "results carry the digests" check has teeth before any result exists.

## Items for the owner and the orchestrator (not decided here)

1. **Evidence-bar threshold (owner-visible choice, per 03-05).** The protocol words the survivor test as `oos_alpha` divided by the number of survivors (Bonferroni over the survivors; the conservative reading of Holm), matching `power_rules.evidence_bar`. Full Holm step-down would be slightly less strict; if the owner meant that, it is a pre-hash change to the engine and the protocol, and it is no longer possible without an amendment now that the engine is pinned.
2. **CBBTCUSD tolerance (wave 2 open item 2).** Recorded faithfully as outside tolerance; not loosened; the owner decision (accept the documented convention with the one early month noted, or amend the tolerance by a recorded decision) is open. If the owner later changes the Bitcoin construction or tolerance after results exist, that is a new protocol version (D-16), not an edit.
3. **Coin Metrics credit and licence wording and the French licence** remain unverified (wave 2 items 1 and 3); the protocol quotes only the PriceUSD definition sentence, not any licence wording.
4. **Minimum detectable correlation.** The protocol cites `design_sims.json` (sections `mdc_planning`, `size`, `critical_values`, `fwer`) by name and types no research number. The 03-05 simulation measured a single-cell level minimum detectable correlation median of 0.30 at 93 prints and horizon 1 (not the research's 0.37); the real table is computed from the real counts in plan 03-08.
5. **Label interval.** The protocol says labels use the Hodrick 1B 95 percent interval on r (the plan did not name the interval; plans 03-08 and 03-09 already assume Hodrick `ci_r`).
6. **`docs/DECISIONS.md` was not touched.** Rows for the protocol, the freeze and the open owner items are plan 03-12's job.

## Authentication gates

None. No network use: the freeze is built from the stored fixtures.

## Known Stubs

None.

## Threat Flags

None new. T-3-25 to T-3-29 are mitigated as planned: ancestry test and digests (T-3-25), `[engine]` pins compared with the file bytes (T-3-26), freeze manifest with fixture hashes ordered by the ancestry test and a `--check` mode (T-3-27), a protocol commit that touches no other path and a synthetic-only tracer (T-3-28), lag 0 at M+2 with no contemporaneous lag written in the protocol and computed by the pinned alignment module (T-3-29).

## Unverified

- The statistic-order claim (no index-return statistic) rests on the code reviewed and on the boundary tests; the tracer is the only relationship computation in this plan and uses synthetic data.
- A scoped scrub run over `research/phase2` reports one hit in an ignored, untracked `__pycache__/*.pyc` file (a compiled bytecode copy); the tracked-file scans report 0 hits. Not investigated further.
- Python 3.14 behaviour of the new script and tests (run on the 3.13 dev container only).

## Self-Check: PASSED

- FOUND: research/phase2/protocol.toml, protocol.toml.sha256, freeze_returns.py, inputs/returns_monthly.csv, inputs/returns_freeze.json, tests/test_protocol.py, tests/test_protocol_order.py, tests/test_returns_freeze.py
- FOUND commits 533b01c, 98f166b, 9394ab4, ddcd674 (ancestors of HEAD)
- No change under methodology, research/phase1, tests/golden, tests/oracle, docs or STATE.md and ROADMAP.md; nothing pushed
