---
phase: 02-notebook-prototype-brief-phase-1
plan: 13
subsystem: research-freeze
tags: [research, freeze, golden, manifest, replay, reproducibility, notebooks]
status: complete

requires:
  - phase: 02-notebook-prototype-brief-phase-1
    provides: plans 02-05 (frozen methodology file and loader), 02-06 (formula), 02-07 (oracle, hand tier), 02-08 (synthetic and edge tiers, replay), 02-09 (real history, results/01_history.json), 02-10 (six mode cases), 02-11 and 02-12 (notebooks 02 and 03 with results files)
provides:
  - research/phase1/freeze.py (freeze, check, main; CLI --check)
  - research/phase1/goldens.py: build_real, real_series_ids, real_history_end, replay tiers hand, real and cases
  - tests/golden/gli-v1.0/manifest.json, tests/golden/gli-v1.0/methodology.toml
  - tests/golden/gli-v1.0/real/inputs.csv (17 series, 2.5 MB) and real/expected_monthly.csv (285 months)
  - tests test_manifest (12), test_notebooks_reexecute (31 fast plus 5 slow), extended test_golden_replay (22) and test_golden_format (25)
affects: [02-14, 02-15]

actuals:
  tokens: 17000   # chars/4 over the new code and test files and the lines added to the three extended files (67,821 characters); the 2.7 MB of generated real-tier CSV, the manifest and the executed notebooks are not counted
  tasks: 3
  commits: 4      # measured: git rev-list --count plan_head_before..plan_head_after; the SUMMARY commit follows and is not counted
plan_head_before: fba79a5f198cee421307fa48718e4e19655dfe96
plan_head_after: 9622e07d23c9c2b79abd9c9406711a97a3a28a92

tech-stack:
  added: []
  patterns:
    - one script (freeze.py) is the only writer of the golden set; its check mode regenerates into temporary directories and compares with the shared comparator
    - the manifest is built from code (manifest_body) plus a hash of every file on disk, so a listed hash, an unlisted file or a changed tolerance each show up as a named difference
    - replay messages for monthly rows start with the period; freeze.check prefixes the file name

key-files:
  created:
    - research/phase1/freeze.py
    - research/phase1/tests/test_manifest.py
    - research/phase1/tests/test_notebooks_reexecute.py
    - tests/golden/gli-v1.0/manifest.json
    - tests/golden/gli-v1.0/methodology.toml
    - tests/golden/gli-v1.0/real/inputs.csv
    - tests/golden/gli-v1.0/real/expected_monthly.csv
  modified:
    - research/phase1/goldens.py
    - research/phase1/tests/test_golden_replay.py
    - research/phase1/tests/test_golden_format.py

key-decisions:
  - "none taken: the publishers' credit and notice wording is recorded in the manifest as obligations (K29); no open item (K24, K26, K27, K30, K33) is decided"

requirements-completed: [RI-1, RI-2]

duration: about 35 min (13 min 23 s of it the slow notebook re-execution)
completed: 2026-11-18
---

# Phase 2 Plan 13: Freeze of GLI v1.0, real golden tier, manifest, replay and notebook re-execution Summary

The golden set is frozen against the hashed methodology file: `freeze.py` regenerated the synthetic, edge and mode-case tiers byte-identically, wrote the real tier (17 recorded publisher series and every stage for the 285 months 2003-01 to 2026-09, current vintage) and a manifest that pins the methodology hash, the tolerances and the hash of all 16 other files; `freeze.py --check` and the tests replay all five tiers, and all five notebooks re-executed offline and reproduced their committed results files.

## What was built

**Task 1 (tracer), commit 19bc268.** `freeze.py`, `goldens.build_real`, `test_manifest.py`. `freeze()` loads the methodology with `check_hash=True` (a mismatch raises `methodology hash mismatch`; `main` prints it and exits 2 before anything is written), takes `history_end` from `last_complete_month` of the recorded inputs and requires it to equal `results/01_history.json` (2026-09 both), rebuilds every tier and case, copies the methodology bytes to `tests/golden/gli-v1.0/methodology.toml` (`cmp` exits 0) and writes `manifest.json` (keys `format_version, methodology_version, methodology_sha256, methodology_file, tolerances, comparator, exact_fields, tiers, cases, files`). The tracer gate was re-run end to end before Task 2: `freeze.py` exit 0, 12 manifest tests passed, working tree unchanged after a second freeze.

**Task 2, commit eb3861d (plus 9622e07).** `freeze.check(golden_dir)` and the replay tests. `goldens.replay` now takes `hand`, `synthetic`, `edges`, `real`, `cases` and `all`. The tests plant damage (a score moved by 1e-6, a changed band, a changed input byte, a missing file, a changed list, a wrong inputs hash, a changed methodology copy, a deleted manifest) and each is reported with file, period and column (for example `real/expected_monthly.csv: 2020-06 score: expected ...`). Commit 9622e07 added the hand tier to `replay`: the formula on the toy methodology is compared with every value of `hand/expected.json`.

**Task 3, commit 386941c.** `test_notebooks_reexecute.py`. Fast: a static scan of every code cell (imports, names and fetch calls; planted `import httpx`, `urllib`, `socket`, `recorder`, `clients`, `requests`, `pull_history`, `fetch_*` are each found), each committed `.ipynb` equals `nbrun.build` of its cells file (same sources, order and ids), five notebooks each with the canonical sources cell, and the value-by-value comparison shown to find a 1e-6 relative change, a flipped boolean, a changed string or list and a missing key. Slow: each notebook is executed by `nbrun` with a dead proxy into a temporary directory (`NBRUN_RESULTS_DIR`) and its results file compared with the committed one.

## Results (every number from a run in this worktree, `uv run --group research`)

| Check | Result |
|---|---|
| `freeze.py` | exit 0; methodology sha256 829b5693...; `history_end` 2026-09; manifest lists 16 files |
| Files changed by the freeze against their committed versions (synthetic tier, two edge cases, six mode cases) | none: `git status` showed only the new files, so no finding (no case or synthetic file differs) |
| `freeze.py --check` | `check: 0 difference(s)`, exit 0 (about 3.5 s) |
| Real tier | `inputs.csv` 2,523,776 bytes, 17 series; `expected_monthly.csv` 285 rows (2003-01 to 2026-09), 153 official prints, 2013-12 a warm-up row with a score and `official` false; every one of the 154 rows of the notebook's `monthly_table` equals the golden row within the shared tolerances |
| `test_manifest` | 12 passed |
| `test_golden_replay` | 22 passed (about 35 s) |
| `test_golden_format` | 25 passed |
| `test_cases` (plan 02-10) | passed; the four-file run of this plan's verify command (replay, format, manifest, cases): 86 passed |
| `test_notebooks_reexecute`, fast | 31 passed |
| `test_notebooks_reexecute`, slow | 5 passed in 803.24 s (00_calibration 422.17 s, 04_modes 365.58 s, 01_history 9.21 s, 02_variants 4.18 s, 03_diagnostics 1.80 s); the charts under `docs/prototype/` came out byte-identical; no committed file changed |
| Scoped regression of everything that imports `goldens` or the case code | `test_prereg_order`, `test_real_second_route`, `test_guards_phase1`, `test_history_results`, `test_modes`, `test_oracle_agreement`, `test_hand_tier_formula`, `test_import_boundary`, `test_dollar_sign`: all passed |
| `git diff --stat HEAD` for `methodology/`, `preregistered.toml`, `liqindex/`, notebooks, results files, STATE.md, ROADMAP.md | empty |

## The real tier and the publishers' terms

Inputs come from `research/phase1/inputs/` with the value text as recorded (the test compares each series with `read_series`, text for text): 17 series = 10 inputs, 6 dollar-index members and DEXCHUS (the yuan rate; the methodology file stores the k constant for CNY, which is computed from it, and the formula does not read the series; recorded in the manifest notes). No `RRPONTSYD`, `ECBASSETSW` or `JPNASSETS` is in the tier (K37; a test checks the series ids and the recorded copyright tags): ON RRP is the NY Fed's, Eurosystem assets the ECB's, Japan assets the BOJ's. The FRED series that are in (Fed total assets, TGA, US M2, the seven H.10 rates) are tagged "public domain: citation requested" and are committed as downloaded, as K37 says. The repository is private (K37).

The manifest (`tiers.real.series` and `tiers.real.obligations`) records, per publisher, what the recorded terms require of published output under K29: the BOJ credit line verbatim, the BOJ credit and the notification rule (whether a private single-owner service triggers it is stated as not decided); the ECB citation and the statement that values built on ECB levels are modified; the NY Fed notices, source identifiers and no-endorsement rule (whether the reverse repo series counts as reference-rate data is stated as not established); the BIS citation for the months of China total assets taken from BIS; the PBOC entry (no terms stated, use per K28 and K29); the FRED/Board citation request. These are obligations on a later release, not decisions. A test requires that every series has at least one recorded obligation.

## Deviations from Plan

**1. [Process] Step 0 (wave join) not run.** The dispatch for this parallel wave forbids the unscoped fast suite and the whole-tree scrub check in this wave (the orchestrator runs them after merging 02-13 and 02-14). I ran only the checks scoped to this plan's files plus the regression files listed above.

**2. [Interpretation] DEXCHUS is in the real tier although the formula does not read it.** The plan's frozen set has 17 series including DEXCHUS; the methodology file's `inputs` and dollar-index members name 16. `goldens.real_series_ids` derives the set from the file (inputs, members, and the `series` of each `fx.k` entry) and refuses to write when it differs from the plan's list.

**3. [Interpretation] The manifest's real tier carries the provenance and the obligations** (the plan asked for the credit and notice wording to be recorded in the golden tier's provenance). They are nested under `tiers.real`, so no file outside the plan's list was added; the manifest keys are exactly the ten of the plan.

**4. [Rule 3 - blocking] `test_golden_format.py` check for case files.** The existing mode-case test wrote its case with `json.dumps`; the new canonical-form rule (indent 2, sorted keys, final newline; canonical inputs without whitespace) needs `dump_json` text, so that planted case now uses `goldens.dump_json`. The rules of plan 02-10 are unchanged.

**5. [Extra beyond the plan] The hand tier is replayed.** `goldens.replay("hand")` recomputes the hand tier with the formula (the hand tier is derived by hand and cannot be regenerated), so `freeze.py --check` covers every tier.

**6. [Extra beyond the plan] `goldens._compare_json` cuts long strings** in a mismatch message (the canonical-input text of a case is up to 1 MB). Comparison logic unchanged.

**7. [TDD] No red run.** Every test of Tasks 2 and 3 was written against code that already existed (the replay and `check` took the golden directory from the start, nbrun already had the redirect), so each passed at first run, except one test of my own that failed on a wrong assertion text (a list-length message) and one planted-scan example (`pull_history.run()`) that exposed a missing module name in the scan's list, which I added. Evidence that the checks can fail is the planted-damage tests listed above, not a red run; the red-evidence classifier was not run.

Otherwise the plan executed as written.

## Observations for the owner and for the orchestrator

- No replay or re-execution mismatch appeared, so nothing is reported against plans 02-09 to 02-12.
- The slow notebook test takes about 13 min 23 s on this machine (calibration and modes are 96 percent of it). It is marked `slow` and excluded by `-m "not slow"`.
- `test_golden_replay.py` is now about 35 s in the fast suite (it regenerates the real tier and the six cases several times); the whole fast suite will be longer by about that much.
- The real tier is 2.5 MB of inputs and the three real case files are 0.56 to 1.05 MB each; the golden directory is about 8.5 MB in all.
- The golden numbers are current vintage (D-13): a later pull of the same series will differ, and the real tier would then be a new freeze, not an edit.
- The methodology copy is protected from line-ending changes by `.gitattributes` (`tests/golden/** -text`), which already existed.

## Not verified

- Another Python version (the research group runs 3.13) or another CPU architecture: the tolerances are the shared ones and `test_freeze_writes_the_same_bytes_again_from_the_frozen_file` only shows byte-identical output on this machine.
- The static scan checks the source of each cell and the dead proxy blocks the network at run time; a notebook that read a file written by a network call earlier would not be caught by either (none does: all inputs are read from committed files).
- `check` compares the manifest's content and file hashes; it does not decide whether the credit and notice obligations are met by any later output (they apply at release, G4).

## Known Stubs

None.

## Threat Flags

None. T-2-29 (goldens from a changed methodology) is mitigated as planned: `freeze` and `check` refuse on a hash mismatch (tested with a tampered copy), the manifest pins the methodology hash and every file hash, `test_manifest` finds a changed, unlisted or missing file, and the methodology copy is compared byte for byte. T-2-30 (results that cannot be reproduced) is mitigated: all five notebooks re-executed offline and matched value by value, and every tier and case replays; no mismatch was patched.

## Self-Check: PASSED

Files found: research/phase1/freeze.py, research/phase1/tests/test_manifest.py, research/phase1/tests/test_notebooks_reexecute.py, tests/golden/gli-v1.0/manifest.json, tests/golden/gli-v1.0/methodology.toml, tests/golden/gli-v1.0/real/inputs.csv, tests/golden/gli-v1.0/real/expected_monthly.csv. Commits 19bc268, eb3861d, 386941c and 9622e07 are ancestors of HEAD. STATE.md, ROADMAP.md, the methodology file and the pre-registered file are untouched; nothing pushed.
