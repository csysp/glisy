---
phase: 03-validation-brief-phase-2
plan: 13
subsystem: validation (research, brief phase 2)
tags: [validation, pre-registration, protocol-v2, amendment, decisions, owner-answers]
status: complete
requires:
  - 03-12 (K71 to K99, v1 run complete at d91326f)
provides:
  - protocol version 2 (six French targets) hashed and committed alone
  - v2 freeze, five v2 notebooks and results, each run once
  - docs/VALIDATION.md regenerated from v2 with version history, corrected vendor sentence, fair-use wording
  - DECISIONS K100 to K111
affects:
  - G3 (owner sees v2 results)
  - Phase 4 (K24 httpx2 recorded; dependency change is Phase 4's job)
tech-stack:
  added: []
  patterns:
    - versioned protocol root research/phase2/v2 beside an untouched v1
    - git-ancestry order proof for two protocol versions plus an amendment record in the protocol itself
key-files:
  created:
    - research/phase2/v2/protocol.toml
    - research/phase2/v2/protocol.toml.sha256
    - research/phase2/v2/inputs/returns_freeze.json
    - research/phase2/v2/inputs/returns_monthly.csv
    - research/phase2/v2/sources_and_modifications.md
    - research/phase2/v2/notebooks/{01_panel,02_primary,03_secondary,04_robustness,05_diagnostics}.{cells.py,ipynb}
    - research/phase2/v2/results/{01_panel,02_primary,03_secondary,04_robustness,05_diagnostics}.json
    - research/phase2/v1_superseded/README.md
    - research/phase2/v1_superseded/VALIDATION.md
    - research/phase2/tests/test_protocol_v2.py
    - research/phase2/tests/test_returns_freeze_v2.py
    - research/phase2/tests/test_validate_v2.py
    - research/phase2/tests/test_results_v2.py
  modified:
    - .gitattributes
    - research/phase2/freeze_returns.py
    - research/phase2/validate/panel.py
    - research/phase2/nbrun2.py
    - research/phase2/build_validation_doc.py
    - research/phase2/validation_template.md
    - docs/VALIDATION.md
    - docs/DECISIONS.md
    - research/phase2/tests/test_protocol_order.py
    - research/phase2/tests/test_notebooks_p3_reexecute.py
    - research/phase2/tests/test_validation_doc.py
    - research/phase2/tests/test_disclaimer.py
    - research/phase2/tests/test_decisions_phase3.py
decisions:
  - "Protocol v2 lives in research/phase2/v2; no v1 file moved or changed; v1 document kept as a byte copy"
  - "No pinned engine file changed: v2 pins the same five SHA-256 values; v2 uses the first six TARGET_IDS through the loader's own functions"
  - "v2 evidence bar NOT met (0 survivors in P, S1, S2, sub-samples and sensitivities); proposed wording equals standing; in_force stays standing"
  - "Vendor sentence now quoted from evidence fact french_library_msci_note via a new evidence: template field"
  - "French licence: not independently verified; owner fair-use instruction 2026-11-23; K29 still applies"
metrics:
  duration: "about 1 h 40 min wall clock (2026-11-23T22:24Z to 2026-11-24T00:05Z, including a usage-limit pause), plus the final slow gate"
  completed: 2026-11-24
actuals:
  tasks: 8
  commits: 15
plan_head_before: d91326f9033741be490b4ae62f5692987646d0f5
plan_head_after: a462df507c3f7555a75f9cc280d4062c979e3294
---

# Phase 3 Plan 13: Protocol version 2 (Bitcoin removed by the owner) and re-run Summary

Six-target protocol v2 (P 24, S1 72, S2 576 cells), committed alone after the complete v1 run, re-frozen offline, every family run once: evidence bar still not met; VALIDATION.md regenerated with a version history drawn from the v1 results, the vendor sentence corrected to the recorded evidence and the fair-use licence wording; DECISIONS K100 to K111.

## Layout chosen (minimal, v1 untouched)

| Version | Protocol | Freeze | Notebooks | Results | Document |
|---|---|---|---|---|---|
| v1 (superseded, unedited) | `research/phase2/protocol.toml` (3a69019e...6d1be) | `research/phase2/inputs/` | `research/phase2/notebooks/` | `research/phase2/results/` | `research/phase2/v1_superseded/VALIDATION.md` (byte copy of `docs/VALIDATION.md` at 620d361) + `README.md` marker |
| v2 (reported) | `research/phase2/v2/protocol.toml` (6d874e9f...72b2e4) | `research/phase2/v2/inputs/` | `research/phase2/v2/notebooks/` | `research/phase2/v2/results/` | `docs/VALIDATION.md` |

Order proof (`research/phase2/tests/test_protocol_order.py`, 33 tests, none skipped): the original v1 checks are unchanged and still pass (v1 protocol < v1 freeze < v1 results); new v2 checks prove the v2 protocol commit touches only `protocol.toml` and its `.sha256`, is a strict descendant of every commit touching a v1 path (and of the v1 completion commit d91326f and the v1 document commit 620d361), precedes the first add under `v2/inputs`, `v2/notebooks`, `v2/results`; the v2 freeze precedes every v2 notebook and result; every change of `docs/VALIDATION.md` after the v2 protocol descends from the v2 freeze; the `[amendment]` table names the owner instruction, the reason (family-wise correction), the v1 digest and the v1 completion commit; and `git diff d91326f HEAD` over every v1 path is empty. Teeth tests on throwaway repositories cover each new checker.

Commit order: 638d48b (`-text` attributes) -> **4ec2a2d (v2 protocol + sha256 alone)** -> 6c8d239 (tests, v1 archive) -> **3d31f38 (v2 freeze)** -> e7a5a2b (panel/nbrun2 parametrisation, v2 sources) -> 2baab4e, c795cee, cb6c1e6, 4679fb6, 312e4b8 (notebooks 01 to 05, one run each) -> 8036761 (tests) -> 502e138 (document) -> fee9c53 (DECISIONS) -> c904c71 (banned-phrase prose fix, markdown only) -> a462df5 (K110 note). `commits: 15` is `git rev-list --count d91326f..a462df5`, measured before this SUMMARY's own commit.

## Pinned engine files

None changed. The v2 `[engine]` table pins `inference.py`, `power_rules.py`, `alignment.py`, `returns_loader.py` and `protocol_sims/design_sims.json` at the same SHA-256 values as v1 (verified against the bytes). `returns_loader.TARGET_IDS` still lists seven; v2 uses `TARGET_IDS[:6]` and builds the series with `load_french_rows`, `french_log_returns` and `last_common_month`. `design_sims.json` is kept and stated in the v2 protocol to be a v1-era (seven-target) planning file; not regenerated.

Unpinned files changed (v1 defaults unchanged): `freeze_returns.py` (`--version 2`), `validate/panel.py` (`load_panel(protocol_file=...)`, `Panel.target_ids`), `nbrun2.py` (`print_hashes(version=2)`, `Results(..., version=2)`, v2 sources cell for cells under `research/phase2/v2`), `build_validation_doc.py` and `validation_template.md`.

## v2 results (each notebook run once; numbers read from the results files)

- Family P (24 cells, alpha 0.04): 0 survivors in sample, out of sample and full; smallest adjusted p 0.827 (French Asia Pacific ex Japan, 1-month), 0.493 and 0.283 (French North America, 1-month). Evidence bar **not met**, threshold undefined. Proposed wording = standing; `in_force = "standing"`.
- S1 (72, alpha 0.008) and S2 (576, alpha 0.002): 0 survivors on every split. Sub-samples, unpurged split, blocks 3 and 12: 0 survivors.
- Smallest adjusted p, S1: 0.893 / 0.106 / 0.062; S2: 0.548 / 0.319 / 0.160 (in sample / out of sample / full).
- Power: N per P cell 47-58 / 80-91 / 140-151. P family-level MDC 0.40-0.85 in sample, 0.30-0.90 out of sample, 0.25-0.75 full (single-cell 0.35-0.70, 0.25-0.75, 0.20-0.65). P labels: 19 / 14 / 13 "effects at or above the MDC excluded", 5 / 10 / 11 "not determined". S2 cells reaching no MDC on the grid: 221 / 180 / 36 of 576.
- Stambaugh: AR(1) 0.9416; innovation correlations -0.082 to +0.072 (six targets).
- The v2 freeze equals the six French columns of v1 exactly; E = 2026-09, 154 months.
- **Change from v1: none in the verdict.** v1 also had 0 survivors in every family and split (P smallest adjusted p 0.833 / 0.598 / 0.350) and the bar not met. What moved: the adjusted p values and critical values (smaller families), the P full-sample MDC maximum (0.75 in v2 against 0.80 in v1), and the label counts. No survivor appeared, so the wording rule still proposes the standing sentence.

## Document changes

- New "Version history" section: v1 run first (seven targets incl. Bitcoin, same method), the owner removed Bitcoin, why v2 (the correction changes), what changed and what did not (quoted from the v2 `[amendment]`), what v1 found, with every v1 figure read by the builder from `research/phase2/results/*.json` (`v1_` notebook prefix, `v1.` run references, `hash:protocol_v1`, `hash:freeze_v1`, `verdict:evidence_bar_v1`). CBBTCUSD and Coin Metrics appear only there, as closed by removal.
- Vendor sentence fixed: quoted from `research/phase2/evidence/french.jsonl` (facts `french_library_msci_note`, `french_developed_source_not_found`) through a new `{{evidence:<family>:<fact>.<key>}}` field: the sentence ends the International Indices paragraph; the Developed Markets page names no vendor.
- Licence: "not been independently verified; the owner's instruction of 2026-11-23 is to proceed on a fair-use basis; K29 compliance (credit, no redistribution) still applies". No claim of verification.
- Removed: Bitcoin cross-check section, Bitcoin shift table, Spearman column, Bitcoin construction and limitation.
- Owner decisions section: G3 items, owner answers of 2026-11-23 recorded, still-open list per the coordinator's message.

## DECISIONS rows (K1 to K99 byte-identical, pinned by hash)

K100 owner answers 2026-11-23 (incl. the coordinator's additional answers: K27 keep ICE files and constant, K30 standing rule, K35 keep K25/K28, band parked); K101 v2 protocol digest, commit, ordering and amendment; K102 engine pins unchanged and the changed unpinned files; K103 v2 freeze; K104 v1 superseded and where it lives; K105 Open (owner, G3) v2 verdict and wording; K106 power/secondary finding; K107 items closed by removal (Coin Metrics credit, CBBTCUSD tolerance and body, Bitcoin sensitivities); K108 to K110 deviations; K111 Open (owner, G3) still-open list: PBOC 2011 to 2014 pages, ECB equity-index history length, akshare host, China M2 single-source review (BIS x10 kept for now), deployment host (G4), K29 release obligations (G4).

## Deviations from Plan

### Auto-fixed / adjusted

1. **[Rule 3 - test scope] v2 protocol content test allows the freeze rule's Bitcoin mention.** The committed v2 `[freeze].rule` states the Bitcoin/CBBTCUSD fixtures are kept as the v1 record and not read. Rather than edit the committed protocol, the test asserts that exact statement and checks every other rule table for Bitcoin words. Commit 6c8d239.
2. **[Rule 1 - test assumption] Prose-assumption test narrowed.** The v2 full-sample family MDC maximum is 0.75 (v1 0.80); the prose interprets only the in-sample and out-of-sample MDC, so the `>= 0.8` check applies to those two splits. Commit 502e138 (K109).
3. **[Rule 3] Marker-line threshold 100 -> 90, and full dates allowed by the typed-number scan** (Bitcoin sections removed; "2026-11-23" is a date). Commit 502e138 (K109).
4. **Lint last-row check split**: K99 keeps the original `LAST_ROW_ITEMS` check; the new last row K111 is checked for the 2026-11-23 open items (K24, K27, K30, K35 are answered, so they are no longer required in the last row). A second hash pins K1 to K99. Commit fee9c53.
5. **Sub-bullets for the amendment lists** in the version history (joined lists were unreadable); content still from protocol fields.
6. **Notebook 04 v2** has no Bitcoin shift cell, so its "How to read" and final cells have ids one lower than v1 (K110).
7. **[Rule 1 - naming rule] Banned phrase in inherited prose.** The v2 01_panel "How to read" markdown, copied from v1, began a sentence with "No relationship statistic ..." (v1 had the same; K97). After the single run it was reworded in the cells file and in the matching markdown cell of the committed notebook (no cell re-executed; code cells and outputs unchanged; the "built equals committed" test passes), and `test_results_v2.py` now scans the v2 notebooks and sources text for the phrase. Commit c904c71, recorded in K110 (a462df5).
8. **Coordinator's additional owner answers** (K27 keep the ICE files and constant, K30 standing rule, K35 keep K25/K28, band parked) were recorded in K100, and the last row K111 lists only the items the coordinator named as still open. The spec's original last-row list (K27, K30, K35, band) was superseded by that message.
9. **Slow suite run twice.** A first full slow run (18 passed, 0:21:13) finished before commits c904c71 and a462df5; it was re-run on the final tree for the gate below.

Not changed, by design: `pyproject.toml` and `uv.lock` (K24 is a record only); `disclaimer.toml` (proposed already equals standing; `in_force = "standing"`).

No pinned or frozen file, hash or v1 artifact was changed; nothing was improvised around a pinned file.

## Final gate (last lines, run in this worktree on branch worktree-agent-af53cac1344116164)

All run on HEAD a462df5 (the final code and data tree; only this SUMMARY is committed after it).

| Command | Last lines |
|---|---|
| `uv run --group research pytest -q -m "not slow"` | `1626 passed, 18 deselected in 140.11s (0:02:20)` |
| `uv run --group research pytest -q -m slow` (v1 and v2 notebook re-execution plus the other slow tests) | `18 passed, 1626 deselected in 1271.71s (0:21:11)` (13 v1-era slow tests, including the five v1 notebooks, plus the five v2 notebooks, each reproducing its committed results) |
| `uv run --group research python -I research/phase0/scrub_check.py` (whole tree) | `scrub check: 1018 files scanned, 0 hits` |
| `uv run --group research python -I research/phase0/scrub_check.py --tokens-only docs .planning/phases/03-validation-brief-phase-2` | `scrub check: 38 files scanned, 0 hits` |
| `uv run --group research python -I research/phase1/freeze.py --check` | `check: 0 difference(s)` |
| `uv run --group research python -I research/phase2/freeze_returns.py --check` (v1) | `freeze check: 2 files identical to a fresh build (end month 2026-09)` |
| `uv run --group research python -I research/phase2/freeze_returns.py --version 2 --check` | `freeze check: 2 files identical to a fresh build (end month 2026-09)` |
| `uv run --group research python -I research/phase2/build_validation_doc.py --check` | exit 0 |
| `uv run --group research pytest -q -rs research/phase2/tests/test_protocol_order.py` (v1 and v2 order) | `33 passed in 2.42s` (no skip reported) |
| `uv run --group research python -m compileall -q research/phase0 research/phase1 research/phase2` | exit 0 |
| `test ! -d src/gli` | `no src/gli` |
| `sha256sum methodology/gli-v1.0.toml` | `829b56937576071afc713c6fc68f87c470485a2ae78c8269cf56d068f3800f8c` (pinned value) |
| `sha256sum research/phase2/protocol.toml research/phase2/v2/protocol.toml` | `3a69019e...6d1be` (v1, unchanged), `6d874e9f76320898c116080927d4e7e375105609b8fc77ebe04d9fe15872b2e4` (v2), each equal to its `.sha256` |
| DECISIONS lints (`test_decisions_phase3.py`, `test_decisions_phase2.py`, `test_decisions_md.py`) | `60 passed in 4.32s` |
| `git diff --stat d91326f HEAD --` methodology, research/phase1, tests/golden, tests/oracle, docs/PROTOTYPE.md, pyproject.toml, uv.lock, every v1 protocol/inputs/notebooks/results path, the five pinned engine files, tests/fixtures_returns, research/phase2/evidence | empty |
| `grep -c '^in_force = "standing"$' research/phase2/disclaimer.toml` | `1` |
| `git branch --show-current` | `worktree-agent-af53cac1344116164`; nothing pushed |

## Known Stubs

None.

## Threat Flags

None. No network use (all builds from recorded fixtures; notebooks run with a dead proxy), no package or lock change (`pyproject.toml`, `uv.lock` unchanged), no new endpoint.

## Notes for the orchestrator

- STATE.md and ROADMAP.md were not touched, as instructed. Nothing was pushed.
- The v2 outcome equals the v1 outcome (bar not met), so the wording rule still proposes the standing sentence; G3 presentation can use docs/VALIDATION.md and K100 to K111.
- K24 is recorded only; `httpx2` still needs to be added to the runtime dependencies in Phase 4.

## Self-Check: PASSED

- FOUND: research/phase2/v2/protocol.toml, research/phase2/v2/inputs/returns_freeze.json, research/phase2/v2/results/05_diagnostics.json, research/phase2/v1_superseded/VALIDATION.md, docs/VALIDATION.md
- FOUND: all 15 plan commits (638d48b to a462df5) in `git log d91326f..HEAD`
- No placeholder left; STATE.md and ROADMAP.md untouched; nothing pushed
