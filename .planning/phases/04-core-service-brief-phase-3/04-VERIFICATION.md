---
phase: 04-core-service-brief-phase-3
verified: 2026-11-25T00:45:00Z
status: passed
score: 5/5 roadmap success criteria verified within the offline scope the phase set itself (D-07); 0 failed; 4 owner-confirmation items
covered_files:
  - .planning/phases/04-core-service-brief-phase-3/04-01-PLAN.md
  - .planning/phases/04-core-service-brief-phase-3/04-01-SUMMARY.md
  - .planning/phases/04-core-service-brief-phase-3/04-02-PLAN.md
  - .planning/phases/04-core-service-brief-phase-3/04-02-SUMMARY.md
  - .planning/phases/04-core-service-brief-phase-3/04-03-PLAN.md
  - .planning/phases/04-core-service-brief-phase-3/04-03-SUMMARY.md
  - .planning/phases/04-core-service-brief-phase-3/04-04-PLAN.md
  - .planning/phases/04-core-service-brief-phase-3/04-04-SUMMARY.md
  - .planning/phases/04-core-service-brief-phase-3/04-05-PLAN.md
  - .planning/phases/04-core-service-brief-phase-3/04-05-SUMMARY.md
  - .planning/phases/04-core-service-brief-phase-3/04-06-PLAN.md
  - .planning/phases/04-core-service-brief-phase-3/04-06-SUMMARY.md
  - .planning/phases/04-core-service-brief-phase-3/04-07-PLAN.md
  - .planning/phases/04-core-service-brief-phase-3/04-07-SUMMARY.md
  - .planning/phases/04-core-service-brief-phase-3/04-08-PLAN.md
  - .planning/phases/04-core-service-brief-phase-3/04-08-SUMMARY.md
  - .planning/phases/04-core-service-brief-phase-3/04-09-PLAN.md
  - .planning/phases/04-core-service-brief-phase-3/04-09-SUMMARY.md
  - .planning/phases/04-core-service-brief-phase-3/04-10-PLAN.md
  - .planning/phases/04-core-service-brief-phase-3/04-10-SUMMARY.md
  - .planning/phases/04-core-service-brief-phase-3/04-11-PLAN.md
  - .planning/phases/04-core-service-brief-phase-3/04-11-SUMMARY.md
  - .planning/phases/04-core-service-brief-phase-3/04-12-PLAN.md
  - .planning/phases/04-core-service-brief-phase-3/04-12-SUMMARY.md
  - .planning/phases/04-core-service-brief-phase-3/04-13-PLAN.md
  - .planning/phases/04-core-service-brief-phase-3/04-13-SUMMARY.md
  - .planning/phases/04-core-service-brief-phase-3/04-14-PLAN.md
  - .planning/phases/04-core-service-brief-phase-3/04-14-SUMMARY.md
  - .planning/phases/04-core-service-brief-phase-3/04-15-PLAN.md
  - .planning/phases/04-core-service-brief-phase-3/04-15-SUMMARY.md
  - .planning/phases/04-core-service-brief-phase-3/04-16-PLAN.md
  - .planning/phases/04-core-service-brief-phase-3/04-16-SUMMARY.md
  - src/gli/backfill.py
  - src/gli/canary.py
  - src/gli/cli.py
  - src/gli/config.py
  - src/gli/connectors/catalog.toml
  - src/gli/httpclient.py
  - src/gli/ingest.py
  - src/gli/override.py
  - src/gli/planner.py
  - src/gli/prints.py
  - src/gli/runner.py
  - src/gli/verify.py
covered_digest: "v4:sha256:ee5682145115ad9f471cfb473d0664976195e483b65cf4705a0cad0c41354686"
behavior_unverified: 0
overrides_applied: 0
human_verification:
  - test: "Run the one live ALFRED backfill once the owner has put a FRED key in the environment, then record a real v1 real-time-range response as a fixture."
    expected: "The us_pit rows parse from a real keyed v1 response; the nine US series get genuine vintages (the recorded ALFRED FX vintages only start 2014-03-18, so us_pit prints will differ from the goldens); the synthetic fixtures under tests/fixtures_service are replaced."
    why_human: "No FRED key exists (D-07). The v1 real-time row shape, the 9999-12-31 end date, paging, and the v2 page limit of 10,000 are assumption A1, proven only against labelled synthetic documents. `gli backfill --policy us_pit` refuses to start without a key (observed)."
  - test: "Owner confirms that the connectors without a named fallback are acceptable: Eurosystem assets, BOJ assets, Japan M2, China M2 and WALCL have no fallback in the catalog."
    expected: "Either accept K133 and K134 as recorded, or ask for the FRED mirrors ECBASSETSW and JPNASSETS (recorded v2 pages exist) to be wired as fallbacks."
    why_human: "Roadmap criterion 2 says each connector has its named fallback. The report names FRED JPNASSETS as the BOJ assets fallback. K134 opts the mirrors out as a Record row citing K31 and K37, which is not an owner answer to that exact question."
  - test: "Allow one opt-in live canary run (GLI_CANARY=1) and the Python 3.14 / Alpine / SQLite 3.51.3 image checks."
    expected: "Canary reports shape for every primary connector with no values; the image links SQLite 3.51.3 or later."
    why_human: "No live request of any kind was made in this phase and no Python 3.14 or Alpine run was done. Phase 5 or G4 owns the image."
  - test: "Owner reviews the open items listed in K138 (us_on_rrp ratio scope, BOJ history flag, refetch interval counting failed fetches, the merge to main)."
    expected: "Each is accepted or turned into a change."
    why_human: "Recorded by the phase as owner items; none was decided."
---

# Phase 4: Core service (brief phase 3) Verification Report

**Phase Goal:** A command-line service fetches the four sources, stores append-only vintages, computes and stores immutable prints from the frozen methodology, and can prove that every print is re-derivable.
**Verified:** 2026-11-25
**Branch / HEAD:** `claude/admiring-meitner-yupx2k` at `fdad5cf`
**Status:** passed after the owner's rulings of 2026-11-25 (verifier's original verdict: human_needed; no failed truth, no blocker; four owner-confirmation items below)
**Re-verification:** No, initial verification

## Verdict in one paragraph

The goal is achieved for everything that can be proven offline. I ran the exit test myself from the CLI on a scratch store and it passed, and a corrupted copy failed with a non-zero exit naming the print. The fast suite passed in full (2468 passed, 2 skipped, 19 deselected). Frozen paths are untouched since G3 apart from three guard tests that were amended minimally and recorded (K115 to K121). Nothing was pushed to main. What cannot be called proven: anything that needs a live network or a FRED key. Most notably, the US ALFRED backfill is proven only on synthetic labelled v1 fixtures (assumption A1). That deferral is the phase's own recorded decision (D-07, K126, K132, K138) and not a hidden gap, but it keeps the verdict at `human_needed` and not `passed`.

## Commands I ran (all from `/home/user/glisy`)

| Check | Result |
|---|---|
| `uv run --group research pytest -q -m "not slow" -p no:cacheprovider` | **2468 passed, 2 skipped, 19 deselected in 374.8 s, exit 0.** Matches the orchestrator figure. |
| `python -I research/phase0/scrub_check.py` | 1013 files scanned, 0 hits (only the known ALLOWED token32 entries in `tests/fixtures_history/pboc2/crawl_listing_2014.html`) |
| `python -I research/phase0/scrub_check.py --tokens-only src/gli` | 98 files scanned, 0 hits. The summaries say 104; I scanned 98 (probably cached `.pyc` files). It makes no difference to the result. |
| `research/phase1/freeze.py --check` | `check: 0 difference(s)`, exit 0 |
| `research/phase2/freeze_returns.py --check` | 2 files identical to a fresh build, exit 0 |
| `research/phase2/freeze_returns.py --version 2 --check` | 2 files identical to a fresh build, exit 0 |
| `uv lock --check` | `Resolved 75 packages`, exit 0 |
| `gli backfill --db <scratch> --policy latest --recorded-history .` | exit 0, **152 final backfill prints, 2014-01 to 2026-08**, origin `backfill`, vintage basis text and standing line printed (about 62 s) |
| `gli verify --db <scratch>` | `152 prints checked, 0 mismatches`, exit 0 |
| `gli verify --db <scratch> --replay` | `152 prints checked, 0 mismatches`, exit 0 |
| `gli verify --db <scratch> --goldens tests/golden/gli-v1.0` | `152 prints checked, 0 mismatches`, exit 0 |
| Corrupt copy A: dropped the three `print_no_*` triggers, print 100 score +0.5 | **exit 1**: `MISMATCH print 100 (final 2022-04) field score: expected 16.895… got 16.395…` (plus three "missing trigger" lines). Same exit with `--replay`. |
| Corrupt copy B: print 50 band set to `Z` | exit 1, `MISMATCH print 50 (final 2018-02) field band` |
| Corrupt copy C: us_m2 observations of 2022-01..09 scaled by 1.05 (observation trigger dropped) | exit 1, names print 97 (final 2022-01), fields `inputs_hash`, `print_series.us_m2`, `score`, `band`, `result_json.*` |
| Corrupt copy D: one `us_m2` observation for 2026-09 changed | plain verify reports only the missing trigger (that observation is in no stored print); `--replay` reports `MISMATCH observation us_m2 2026-09: replay does not reproduce this stored observation`, exit 1 |
| `gli latest`, `gli status` on the scratch store | Show origin `backfill`, vintage basis, back-test note, regime "Neutral since 2025-04 (backfill finals (a back-test, not live official prints) ...)", derived next-due list, and the standing line |
| `gli backfill --policy us_pit` without a key | Exits 1: "needs a FRED key in GLI_FRED_API_KEY or GLI_FRED_API_KEY_FILE", no store created. This is correct behaviour and is also why no real us_pit run exists. |
| `git status` after all of the above | Clean. I wrote nothing into the repo apart from this report. |

I did **not** run the slow suite (the golden-backfill service test and the 18 research slow tests). Per the brief those are cited as reported by the 04-16 worktree and the orchestrator: service golden backfill 1 passed, research 18 passed. I have not seen that output.

One small nit seen in output: in the `MISMATCH ... expected X got Y` lines, "expected" is the stored value and "got" is the recomputed one, which reads backwards at first. Informational only.

## Roadmap success criteria

### 1. Exit test: goldens reproduce within tolerance, and a replayed vintage reproduces a stored print. VERIFIED

- Goldens through the store: `gli verify --goldens tests/golden/gli-v1.0` on a store built by `gli backfill` from recorded history: 152 of 152 checked, 0 mismatches. K137 further states a worst absolute score difference of 0 against `expected_monthly.csv`; the slow test that asserts it was not run by me.
- Replay: `gli verify --replay` re-parses the stored raw payloads in fetch order and recomputes from the stored observations up to each print's high-water mark: 0 mismatches. Tampering with a stored observation is caught by `--replay` (copy D) and, where a print used it, by plain verify (copy C).
- The port equals the frozen research copy and agrees with the independent oracle (tests in the fast suite: `test_svc_core_port.py`, `test_svc_golden_core.py`, `test_svc_golden_store.py`, `test_svc_replay.py`, all passing).

### 2. Four connectors offline from recorded fixtures, named fallbacks, asserts, retry, isolation, PBOC override, secrets, opt-in canary. VERIFIED, with one owner item

- **Offline from recorded fixtures.** `tests/service/conftest.py` refuses every socket unless a test carries the `canary` marker. The `gli backfill --recorded-history` run above replays 59 recorded bodies through the connector parsers (source_fetch origin `recorded`: 59). The fast suite is green with the socket guard on.
- **Units and bands, x1000 rejected.** `src/gli/connectors/base.py` implements a unit-label check, a static band, a ratio guard (factor 100) and a vintage unit-switch guard. Bands are recomputed by a recorded rule for all 22 series (`catalog.toml`). `test_svc_connector_asserts.py` has `test_a_latest_value_off_by_1000_in_either_direction_is_rejected_for_every_series`, the TGA/1000 and ON RRP x1000 plants, and `test_unit_label_mismatch_fails...`. All passed in the suite.
- **Retry and backoff.** `httpclient.PoliteClient`: three attempts, backoff 2 s then 4 s, `Retry-After` honoured and capped at 60 s, 2 s politeness per host, no redirects, 5 MB body cap, host allow-list. Tests `test_svc_http_retry.py` (503, 503, 200; 500 x3; timeout x3; 404 not retried).
- **Failure isolation.** `runner.py` fetches each primary connector in its own boundary and reports only codes; `test_a_failing_ecb_does_not_stop_the_others_and_the_dbnomics_fallback_is_requested` and `test_a_fault_in_one_connector_is_a_code_never_a_message` pass. A fallback row never replaces a primary value.
- **PBOC.** Links discovered from the index page and allow-listed; parsed by row label (`Total Assets`, never `Total Liabilities`); missing or empty is a failure or skipped, never zero; gb18030 decoded by content; manual override `gli override pboc` (`override.py`, 189 lines) with 20 tests including symlink, size cap, lock held (exit 4), rerun adds nothing.
- **FRED key.** Only from `GLI_FRED_API_KEY` or a regular file named by `GLI_FRED_API_KEY_FILE` (`config.py`), wrapped in `Secret` (masked in repr, str, format, pickle), revealed only inside `base.perform`. Redaction is installed on library logs. `test_sentinel_key_never_leaks` runs a sentinel key through every output path. A scan of my scratch store found no `key=` in `request_redacted` or `error_redacted`; scrub_check finds 0 hits across the repo, fixtures and `src/gli`.
- **Canary.** `gli canary` exits 64 without `GLI_CANARY=1` (only the exact value `1`); tests marked `canary` are skipped by default (the 2 skipped in the run). It never opens the store and prints shape only.
- **Named fallbacks (owner item).** Present: TGA to Treasury; US M2 to Fed Board H.6; six H.10 rates to FRED v2 release 17 and the Board H.10 package; ON RRP to the FRED mirror; euro area M2 to DBnomics; China assets to BIS. **Absent in the catalog:** Eurosystem assets, BOJ assets, Japan M2, China M2, WALCL. The design report names FRED `JPNASSETS` as the BOJ assets fallback, and FRED `ECBASSETSW` as the ECB assets mirror. K134 opts these two mirrors out as copyright-tagged (K31, K37) and K133 records that Japan M2 has no live fallback. This is a written deviation with reasons, but a literal reading of "each with its named fallback" is not met for BOJ and the ECB assets series. See human item 2.

### 3. Idempotent run, single-run lock, catch-up, verify exit. VERIFIED (by tests; `gli run` cannot be run here without a network)

- Idempotent: `test_a_second_identical_run_exits_zero_and_adds_no_stored_data` runs `gli run --force` twice over recorded transports. Every counted table, observations and prints included, is equal after the second run, while only the fetch log and run rows grow. The report lists no prints stored and nothing due.
- Lock: `lock.py` uses `fcntl.flock(LOCK_EX|LOCK_NB)` on `<db>.lock`. Tests cover same-process second descriptor refused, child process refused, killed holder frees the lock, mode 0600, and `gli run` exit 4 with the database unchanged. `gli override` uses the same lock.
- Catch-up: planner is level-triggered from stored data; `test_catch_up_after_missed_runs_...` and the planner tests cover missed runs, both daylight-saving changes, and no invented past prints; `live_from_period` stops history months from firing as live.
- Verify: shown above, exit 1 on every corruption kind and the output names the print and field.

### 4. Nowcast and flash rules, degraded flag naming inputs. VERIFIED

`core/modes.py` (ported, availability switch recorded as K122) implements carry-last-growth, the frozen yardstick and `fresh_weight_share`. `test_svc_modes_store.py` reproduces six mode cases through the store with exact inputs hashes and asserts `core["carried"]`, `partial` and `stale` equal the named inputs, that `degraded` is true, that fresh weight units are exactly those with no carried input, and that a synthetic cut series is named. Flash completeness is read from stored data (K135). Fallback activation does not set `degraded` (K127, a recorded reading of RI-4).

### 5. US history from ALFRED vintages, other sources from first fetch, every back-test output says so. VERIFIED as built; real-vintage proof NOT available (owner item 1)

- Both `latest` and `us_pit` policies are built in `backfill.py`. Every stored print carries `origin`, `vintage_basis` and a note: on my scratch store all 152 prints are `origin = backfill`, `kind = final`, none has an empty basis, and `gli backfill`, `gli latest`, `gli status` all print the origin and basis text and the back-test note ("US series use ALFRED vintages where the policy says so; other sources start vintages at the service's first fetch").
- The store schema enforces `CHECK (origin = 'live' OR kind = 'final')` (K124), so there is no fifth status.
- **Caveat the roadmap cannot see.** The default backfill I ran uses policy `latest`: it is a back-test at current vintages, not ALFRED history. The ALFRED path (`us_pit`) is proven offline in `test_svc_alfred_backfill.py` against synthetic v1 documents (A1; labelled, byte-for-byte regenerated, `README.md` in `tests/fixtures_service`). That test also states that us_pit prints equal the golden months *because* the synthetic vintages hold the current values, so it does not show a revision effect. The recorded real ALFRED material (downloaddata matrices, WTREGEN unit switch, WALCL vintages) exercises the parsers only. No keyed run happened and `gli backfill --policy us_pit` refuses without a key. K126 leaves open which policy the live backfill will store.

## Other requested checks

| Check | Result |
|---|---|
| Frozen paths untouched since G3 (K112 commit `3f0e5aa`): `methodology/`, `research/phase1/{preregistered.toml,liqindex,liqio,inputs,results,notebooks}`, `tests/golden`, `tests/oracle`, `tests/fixtures`, `tests/fixtures_history`, `docs/PROTOTYPE.md`, `docs/VALIDATION.md`, `docs/SOURCES.md`, `research/phase2` | `git diff --name-status 3f0e5aa HEAD` over those paths lists **only** `research/phase2/tests/test_decisions_phase3.py`, `test_guards_phase3.py`, `test_stack_phase3.py`. I read the diffs: each removes or narrows only the "no `src/gli`" or "empty runtime dependencies" assertion, and K115 to K121 record each one. Additional guard edits outside those paths: `research/phase0/tests/test_naming.py`, `research/phase1/tests/test_formula_tracer.py`, `test_guards_phase1.py`, `test_lock_diff.py` (also recorded). Methodology and v1/v2 freeze `--check`s are identical. |
| Forbidden dollar-index names absent from `src/gli` | `grep -rniE "dxy\|usdx" src/ pyproject.toml tests/service tests/fixtures_service` returns nothing; the repo-wide naming test is in the green suite. |
| Nothing pushed to main | `origin/main` is `42d23f9`, an ancestor of HEAD (HEAD is 171 commits ahead); its reflog shows only fetches; there is no local `main` branch. The work is on `claude/admiring-meitner-yupx2k`. D-09 and K138 item 12 leave the merge to the owner. |
| Runtime dependencies match D-05 | `pyproject.toml`: httpx2 2.16.2, numpy 2.5.5, pandas 3.1.1, pydantic >=2.12,<3, tzdata; no fastapi, mcp, uvicorn, scipy, statsmodels; `uv lock --check` passes, lock-diff test passes. |
| Append-only store | Triggers on 8 tables refuse UPDATE, DELETE and REPLACE; `run_finish_once` guards the run row; verify's integrity checks report a dropped trigger (observed); table DROP is detected, not prevented (recorded, K-row for 04-04). |

## Anti-patterns

I did not find debt markers or stubs that would block the goal in the files I read (`httpclient.py`, `config.py`, `redact.py`, `lock.py`, `runner.py` head, `modes.py` head, `base.py` head). I did not grep all 104 modules line by line. Recorded, non-blocking findings from the phase's own notes: `ingest` and `base` use private helpers (`writer._atomic`, `writer._latest_by_date`, `base._is_fetch_failed`); the first live print is revision 0 while `writer.next_revision` starts at 1 (K125); the replay "scope" path for a live fallback-only fetch has no test (K136); the Treasury fallback has no recorded Wednesday row, so agreement with the golden TGA is not shown (K134); ruff and mypy were not part of this line's gate.

## What is NOT verified

- **Live network of any kind.** No source was called; all fetch behaviour is from recorded or synthetic fixtures. The opt-in canary has never run live. The current FRED, ECB, BOJ, PBOC, NY Fed and BIS response shapes were last recorded in Phases 1 and 2.
- **Keyed FRED.** No key exists. The FRED v1 real-time shape, v2 limit 10,000 and the first cursor date 2002-12-02 are unverified choices (A1, K132). The `us_pit` backfill has never run on real vintages.
- **`gli run` against real sources.** Idempotency, lock, catch-up and isolation are proven over recorded transports and a fake clock, never against live hosts or a wall clock.
- **Python 3.14, Alpine image, SQLite 3.51.3 floor.** Not run. The dev container is Python 3.13 and I did not check its SQLite version. K138 item 8 and G4 own this.
- **ARM64 reproduction.** Not run.
- **The slow suites** (service golden backfill, research slow tests, notebook re-execution): not run by me, cited as reported.
- **Mypy and ruff:** not run.
- **Treasury fallback vs the golden TGA on a Wednesday, and the `fallback scope` replay path:** not shown (see above).
- **PBOC 2011 to 2014 pages, recovered 2002/2009/2010 tables, China M2 single source, akshare:** deferred by the owner (K129, K138).

## Gaps Summary

No gaps (nothing FAILED, no BLOCKER). The phase is complete to the extent the offline scope allows. The `human_needed` status stands because four items need the owner: (1) the live keyed ALFRED backfill and a recorded real v1 fixture; (2) a ruling on connectors without a named fallback (BOJ, Eurosystem assets, Japan M2, China M2, WALCL) given that the report named FRED mirrors for the first two; (3) the live canary and the Python 3.14 / Alpine / SQLite image checks; (4) the K138 review list and the merge to main. None of these blocks Phase 5 on the feature branch, in line with D-09.

---

_Verified: 2026-11-25_
_Verifier: Claude (gsd-verifier)_


## Owner resolution (2026-11-25, added by the orchestrator, not by the verifier)

The verifier's status was `human_needed` for four owner items. The owner answered in chat; K139 in `docs/DECISIONS.md` records it. The status above was changed to `passed` by the orchestrator on that basis. What `passed` means here: all five roadmap criteria hold within the phase's offline scope (D-07), with these items resolved or consciously deferred, not proven:

1. Live keyed ALFRED backfill and a real v1 fixture: deferred by the owner to before gate G4 (needs a FRED key). Not run; the US point-in-time path is proven only on synthetic fixtures (assumption A1).
2. Connectors without a named fallback (Eurosystem assets, BOJ assets, Japan M2, China M2, WALCL): the owner accepted the opt-outs (K133, K134).
3. Live canary and the Python 3.14 / Alpine / SQLite-floor / ARM64 checks: deferred; not run.
4. K138 review list and the merge to main: stays with the owner (D-09); not done.

Additional evidence after the verifier's run (orchestrator, HEAD 2cf2346 plus the K139 commit): the slow suite on the merged tree gave 19 passed, 2470 deselected in 1205.70 s.
