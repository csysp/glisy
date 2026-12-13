---
phase: quick-261213-mha
plan: 01
type: execute
wave: 1
depends_on: []
files_modified:
  - src/gli/chart.py
  - src/gli/context/ecb_context.py
  - src/gli/context/view.py
  - src/gli/context/refresh.py
  - tests/service/svc_context.py
  - tests/service/test_svc_context_ecb.py
  - tests/service/test_svc_context_hook.py
  - tests/service/test_svc_chart_context.py
  - tests/service/test_svc_chart_shift.py
  - docs/README.md
  - docs/DECISIONS.md
autonomous: true
requirements: [RA-3]

estimate:
  tokens: 90000
  raw_tokens: 90000
  tasks: 2
  confidence: low   # estimate-calibration returned factor 1, sample_count 0, confidence low (run in this planning session)

must_haves:
  truths:
    - "OD-1: no file under src/gli names the removed series, its identifier or its source note, and the module src/gli/context/ecb_context.py no longer exists (68 modules before, 67 after). The ECB index connector (src/gli/connectors/ecb.py), parsers.parse_ecb_csv and the ECB host of the index run are untouched"
    - "OD-1: the context refresh hook builds its one PoliteClient over exactly {fred.stlouisfed.org}, returns outcomes for sp500 and nasdaqcom only and makes no request to the ECB host, observed through a spy on refresh.PoliteClient and the transport log"
    - "OD-3: a context file that still holds the ECB rows (fetch rows, observation rows, raw payload) is neither read nor written by any code path: GET / with GLI_CONTEXT=1 shows no ECB button, layer or legend and is byte-equal (nonce aside) to the page of the same store without those rows; a file holding only ECB rows gives the page of the setting off; view.page_series returns only the FRED keys and logs nothing; view.read and view.monthly_series raise KeyError for the old key; refresh_all leaves every stored ECB row byte-identical"
    - "OD-3: chart.context_layers already skips a key that is not in CONTEXT_TEXT, so a caller that still passes an object under the old key gets the pinned page bytes (test)"
    - "OD-4: the monthly completeness branch of view.py (the fetch-month edge) is removed, not kept: it was selected by membership in the ECB registry, no remaining series is monthly, and a generic flag on ContextSeries that nothing sets would be dead code. view.py equals its content at 48585bb byte for byte"
    - "OD-2/OD-6: the page scripts and styles keep their hashes (plain b15c7099...5f54, context 4bec74e0...33eb, STYLE 6c041664...067a, CONTEXT_STYLE 4daf71db...5e82, SHIFT_STYLE 82706713...929e, shift script 9646fe71...2f36), src/gli/svg.py (462f7fd9...e826) and src/gli/api.py (b30f6c97...0d24) and 16 more files keep theirs; chart.py changes only by the removal of one CONTEXT_TEXT entry and two wording hunks (git numstat 4 added, 13 removed against 20e6c10)"
    - "OD-6: the pre-shift page hashes and span wrapper hashes that depended on three series are re-pinned with the two-series values observed at f22f349 (planning session) and reproduced by the strip tests; the byte budget thresholds (1,600,000 with series, 1,000,000 without) are unchanged and the observed sizes are recorded"
    - "OD-5: docs/DECISIONS.md ends with one new dated heading holding exactly K186 (owner removal decision, K111 item 2 and the DataStream licence item moot, what changed, observed versus not run); no existing line of the file changed; docs/README.md GLI_CONTEXT row loses the ECB clause"
    - "OD-7: pyproject.toml, uv.lock and every fixture root are untouched; the changed-file set equals files_modified plus .planning/"
  artifacts:
    - path: tests/service/test_svc_chart_context.py
      provides: "six legacy-ECB-row tests (page, view, hook, absence, unknown key) and the two-series replacements of the removed three-series tests"
      contains: "legacy_ecb"
    - path: tests/service/test_svc_chart_shift.py
      provides: "two_series, the two-series pins and the shift tests that counted three series"
      contains: "def two_series"
    - path: docs/DECISIONS.md
      provides: "K186 under the new dated heading"
      contains: "| K186 |"
  key_links:
    - from: src/gli/context/refresh.py
      to: src/gli/context/fred_context.py
      via: "PoliteClient(allowed_hosts=fred_context.ALLOWED_HOSTS): the only host set of the hook"
    - from: src/gli/context/view.py
      to: src/gli/context/fred_context.py
      via: "SERIES is the whole registry; page_series loops over it and read refuses any other key with KeyError"
    - from: src/gli/chart.py
      to: src/gli/context/fred_context.py
      via: "CONTEXT_TEXT keys equal fred_context.SERIES keys (parity test)"
    - from: tests/service/test_svc_chart_context.py
      to: src/gli/context/store.py
      via: "seed_legacy_ecb_rows writes the old key through store_payload, record_fetch and insert_observations, the store functions that remain"
---

<!-- planner-discipline-allow: ecb_context -->
<!-- planner-discipline-allow: eurostoxx -->
<!-- planner-discipline-allow: EURO STOXX -->
<!-- planner-discipline-allow: DJES50I -->
<!-- planner-discipline-allow: DataStream -->
<!-- planner-discipline-allow: seed_ecb -->
<!-- planner-discipline-allow: standard_ecb -->

<objective>
Remove the EURO STOXX 50 overlay from the chart page, end to end, as the owner decided on 2026-12-13 (OD-1, from the removal half of seed `.planning/seeds/SEED-261213-equalweight-add-equal-weight-sp-remove-euro-stoxx-50.md`). The series was added by slice 3 (quick 261213-guw, K180 to K182). Delete the fetcher module, its registry entry, the fixed strings, its share of the refresh hook (so the hook uses the FRED host only again), the ECB test helpers and the tests that exist only for it, and bring every test that counts three series back to two. The shift windows, the month and year markers, the S&P 500 and Nasdaq Composite overlays and every script, style, REST operation, MCP tool and CLI verb stay as they are (OD-2). The equal-weight S&P half of the seed is not part of this change; no source for it has been observed.

Owner directives carried by this plan (the task statement is the only source; there is no CONTEXT.md for a quick task):
- OD-1 delete the ECB context series end to end and the tests that exist only for it; update tests that count three series back to two.
- OD-2 keep the shift windows, markers, SP500 and Nasdaq behaviour as they are.
- OD-3 stored ECB rows already in a context file stay (append-only); the page ignores unknown keys; state how the code behaves on such a store (it must not break and must not show a button) and test it.
- OD-4 keep the monthly-series handling of view.py only if it is generic and still covered; otherwise justify removing it; a smaller diff is better and no dead code is left behind.
- OD-5 K186 under a new dated heading at the end of docs/DECISIONS.md: the owner removal decision, K111 item 2 and the DataStream licence item (named with K180, open as item 1 of K182) moot, what changed, observed versus not run.
- OD-6 pins: api.py b30f6c97...0d24 and svg.py 462f7fd9...e826 unchanged; the page script and style hashes (plain, context, shift) unchanged unless a change is shown to be needed (none is: the script is data-driven and holds no series key); page hashes that depend on three series are re-pinned as observed; the byte budget thresholds remain.
- OD-7 no change to pyproject.toml, uv.lock or any fixture root.
- OD-8 two tasks, tracer first; the named gate below; executors do not run the full suite.

Purpose: the page offers only series whose sources the owner wants (the two FRED series), the refresh hook reaches one host, and nothing in the repository is left that only the removed series needed.

Output: smaller `src/gli/context/` (one module fewer, two modules and two test files restored to their pre-slice-3 bytes), `src/gli/chart.py` minus one registry entry, updated and new tests, one README clause, and K186.

Source coverage audit (every item covered; nothing deferred):

| Source | Item | Covered by |
|--------|------|------------|
| GOAL | the page no longer offers EURO STOXX 50, the hook asks FRED only | Task 1 (source removal, tracer tests), Task 2 (gate) |
| REQ | RA-3 (the chart page) | Tasks 1 and 2 |
| CONTEXT/owner | OD-1 end-to-end deletion | Task 1 steps 3 and 4 |
| CONTEXT/owner | OD-2 shift windows, markers, SP500, Nasdaq unchanged | Task 2 (shift tests, hash pins); Task 1 pins |
| CONTEXT/owner | OD-3 stored rows stay, behaviour stated and tested | Task 1 step 2 (six tests), Task 2 K186 |
| CONTEXT/owner | OD-4 monthly handling | Task 1 step 3 (view.py restore), R3, K186 |
| CONTEXT/owner | OD-5 K186 | Task 2 step 5 |
| CONTEXT/owner | OD-6 pins and budget | Task 1 verify, Task 2 steps 1, 2 and 4 |
| CONTEXT/owner | OD-7 packaging and fixtures untouched | Task 2 verify |
| RESEARCH (seed facts) | removal is code and docs, hook hosts, K111 and K180 moot, script hashes should not change | Tasks 1 and 2 |
| Excluded | equal-weight S&P overlay (other half of the seed), French and Shiller series (K180, K182), dropping the stored ECB rows from the file | not in this plan: no source observed, and the owner keeps the rows |

Planner resolutions (each is recorded in K186 as a decision or a fact, without these labels):
- R1, exact restores: `src/gli/context/view.py`, `src/gli/context/refresh.py`, `tests/service/svc_context.py` and `tests/service/test_svc_context_hook.py` last changed in slice 3 (commits b0617b9 and 85c8928, checked with git log on each path); k55 did not touch them. They are restored to their content at 48585bb (the parent of b0617b9) with `git checkout 48585bb -- <paths>`, which is the smallest possible diff and leaves nothing to review but the revert. Gate: `git diff --quiet 48585bb -- <paths>`. Planning observed sha256 of the restored blobs: view.py 1eaf16f5...0f4e, refresh.py 28aabbc0...39d7.
- R2, hosts: restoring refresh.py drops its module constant, so the client is built with `fred_context.ALLOWED_HOSTS` directly, as before slice 3. The owner's wording "ALLOWED_HOSTS is the FRED host only again" is therefore observed, not asserted by a name: a spy on `refresh.PoliteClient` records the host set the hook really builds (test 4 of Task 1). The alternative (keep a one-line alias in refresh.py) was rejected because it adds a name nothing needs.
- R3, view.py monthly rule: the branch that treats a stored month as complete only when it is earlier than the month of the latest successful fetch is selected by `key in ecb_context.SERIES`. Both remaining series are daily and take the other branch, so the monthly branch is unreachable once the module is gone. Making it generic would need a per-series flag that no series sets and no test could cover with real data. It is removed with the restore. `chart.context_layers` takes months by `ref_period` from any object and is unchanged, so the page code does not depend on the view branch.
- R4, tests: the six new tests go at the end of `test_svc_chart_context.py`, where the page helpers (`get`, `normalised`, `layers_of`, `db`, `world`) already live, in a section whose test names all contain the token `legacy_ecb` so one `-k` selects them. They are written red first against the unchanged sources. The three-series tests of slice 3 that have no FRED-only twin (the exact Nasdaq legend through GET, the script-has-no-series-key pin) are converted to two series, not deleted; the others have twins from slices 1 and 2 and are deleted with the ECB-only file.
- R5, shift tests: `three_series` becomes `two_series` (the first two ramps, unchanged); tests that used the third key take the first key (the full-length series stays full length); the store test seeds NASDAQCOM through `seed_context` instead of the ECB helper. The two-series page and wrapper hashes are the values the pre-shift code (f22f349, extracted with `git archive`, nothing checked out) produced in the planning session for these exact ramps; the strip tests reproduce them from the current tree, so they are observed twice from independent trees.
- R6, docs: one README clause is deleted; K186 is one row (the rows K180 to K182 stay as written history and are not edited; they are superseded for the ECB series only).
- R7, order and red window: Task 1 leaves exactly one test file red, `test_svc_chart_shift.py` (it imports a helper that no longer exists); Task 2 repairs it. Folding the shift edits into Task 1 would make Task 1 nine files and twelve spots in a 1,400-line file; the split keeps both tasks reviewable. Task 1's verify names the files it runs.
- R8, naming: the name EURO STOXX 50, the key `eurostoxx50` and the host name appear after this change only in docs/DECISIONS.md (history), `.planning/`, and `tests/service/test_svc_chart_context.py` as the key and basis text of stored legacy rows. No guard allow-list changes (K175 and K180: the equity-id guards cover fixture roots and closed research roots only).
</objective>

<execution_context>
@/home/user/glisy/.claude/gsd-core/workflows/execute-plan.md
@/home/user/glisy/.claude/gsd-core/templates/summary.md
</execution_context>

<context>
@.planning/STATE.md
@.claude/CLAUDE.md
@.planning/seeds/SEED-261213-equalweight-add-equal-weight-sp-remove-euro-stoxx-50.md
@.planning/quick/261213-guw-chart-page-index-overlay-slice-3-euro-st/261213-guw-SUMMARY.md
@.planning/quick/261213-k55-chart-page-shiftable-timeframe-window/261213-k55-SUMMARY.md
@src/gli/context/ecb_context.py
@src/gli/context/view.py
@src/gli/context/refresh.py
@src/gli/context/fred_context.py
@src/gli/context/store.py
@tests/service/svc_context.py

Facts observed in the planning session (HEAD 20e6c10, tree clean; per STATE.md nothing has run on any host):
- `src/gli` changes since 48585bb are only chart.py (slice 3 and k55), ecb_context.py, refresh.py and view.py; `git log` on the four restore paths shows only slice 3 commits after slice 2.
- At HEAD the 18 pinned files (svg.py, api.py and 16 more) check OK, the six script and style hashes of the verify block match, view.py is cc0b9a93...4824d, refresh.py c5469d3e...53d1, ecb_context.py 4c04ce94...1493, chart.py 40b01125...b730; `ruff check src tests/service` printed "All checks passed!"; the token scrub printed "scrub check: 144 files scanned, 0 hits"; `pytest --collect-only -k legacy_ecb` on test_svc_chart_context.py printed "no tests collected (94 deselected)".
- ECB-name grep over `src --include=*.py` (case-insensitive: the series name, its identifier, the module name, DataStream): 25 lines. The module name over `tests --include=*.py`: three files (test_svc_context_ecb.py, svc_context.py, test_svc_chart_context.py), 18 lines. The ECB helper names of the verify block: five files (the four context files and test_svc_chart_shift.py).
- Observed in a scratch run that wrote no repository file: the pre-shift page and span wrapper hashes for the two FRED-keyed ramps (120 months from 2016-12, base 100.0, step 3.0; 156 months from 2013-12, base 50.0, step 1.5; keys the first and second of CONTEXT_TEXT), rendered with `render(count, context=...)` of the shift tests (`fake_history(count)`, edges 16/31/69/84, names A to E, standing line S, nonce n), at f22f349 (extracted with git archive into the scratchpad) and at HEAD after `strip_shift`; the two trees gave identical values: page of 13 months 05d749dffdff419b8070069059e1ec85923ef47419c9ac99b43af1fb8dcac9fe; page of 130 months c7fc19492123a5dbb7c895815c40c66fd523da2371a432d42f8a2b3fd0ff96e2; span wrappers of the 130-month page max fbb637aa920dfe838b5131eaede468c5126e94b72b361ac8c2cc601960ec40b8, 10y 7e9a69e99068fc85939dd5a45b3888b96f47f7f68e0b739def358723ba7b32fc, 5y ef4eed3c369fc1a49e3a3bcf5eee3f06fcfa5d1a117d8368f9df206a36f9b74b, 1y 2addc7af176826c0c5d78ea905d017f0147b4a018c5d7d8e3a9e242bd8f7096d. At 154 months the post-shift page with these two series is 1,206,611 bytes and the page without context 839,169 bytes (the latter equals K183).
- Not run in planning: pytest beyond that collect-only call, mypy and node. Every test count below that is not a planning observation is marked "per the K184 record".
</context>

<tasks>

<task type="tracer">
  <name>Task 1: Remove the series along the one path a stored row can take (file, hook, view, GET /), red first</name>
  <files>tests/service/test_svc_chart_context.py, src/gli/context/ecb_context.py, src/gli/context/view.py, src/gli/context/refresh.py, src/gli/chart.py, tests/service/svc_context.py, tests/service/test_svc_context_ecb.py, tests/service/test_svc_context_hook.py</files>
  <precondition>`git merge-base --is-ancestor 48585bb HEAD` exits 0, `git status --short` prints nothing, and `git diff --name-only 20e6c10 HEAD` lists no path of files_modified.</precondition>
  <behavior>
    - Test 1 (GET /): a store with the SP500 series and legacy ECB rows gives a page byte-equal (nonce aside) to the same store without those rows: buttons None and S&P 500 only, one layer, no mention of the removed name or its source note, and the 156 legacy observation rows still stored afterwards.
    - Test 2 (GET /): a context file with only legacy ECB rows gives the page of the setting off, with no overlay group.
    - Test 3 (view): page_series over both FRED series plus legacy rows returns sp500 then nasdaqcom and logs nothing; read and monthly_series for the old key raise KeyError; the legacy rows are still readable through store.visible_rows.
    - Test 4 (hook): refresh_all(force) over such a store builds one client over exactly {fred.stlouisfed.org}, sends exactly two requests, both to fred.stlouisfed.org, returns sp500 and nasdaqcom, and leaves every legacy fetch row, observation row and raw payload digest unchanged.
    - Test 5 (absence): no importable module gli.context.ecb_context, CONTEXT_TEXT keys equal fred_context.SERIES keys equal [sp500, nasdaqcom], fred_context.ALLOWED_HOSTS is the FRED host only, refresh has no attribute for an ECB module.
    - Test 6 (unknown key): page_html with an object under the old key at 13 and 130 months equals the pinned PAGE_HASHES bytes.
  </behavior>
  <read_first>
    - src/gli/context/ecb_context.py, src/gli/context/view.py, src/gli/context/refresh.py (what goes and what is restored)
    - src/gli/context/store.py lines 124 to 330 (open_writer, store_payload, record_fetch, insert_observations, visible_rows: the functions the legacy-row helper uses)
    - tests/service/test_svc_chart_context.py (whole file once; HEAD line anchors: imports 10, 21 and 30; `seeded` fixture 229 to 233; page-series and garbage-file tests 315 to 361; fixed-strings test 942 to 958; slice 3 block 970 to 1250)
    - tests/service/svc_context.py (what the restore removes) and tests/service/test_svc_context_hook.py (the spy pattern at line 147)
  </read_first>
  <action>
Work in this order. Cite OD and R labels in the commit body; do not put them in code.

1. Baseline, no edit. Record `git rev-parse HEAD`, `sha256sum src/gli/chart.py` (planning saw 40b01125...b730), and run the pin commands of the verify block (the pinned-file count must print 18 before the restore, the six script and style hashes must match). Stop and report if either differs.

2. Red first (OD-3, R4). At the end of tests/service/test_svc_chart_context.py, after the last existing test, add a section headed by a comment that says the overlay was removed (K186) and that these tests describe a store that still holds its rows. Add the imports it needs (importlib.util, RUN_AT, context_transport and standard_bodies from svc_context, fred_context and refresh from gli.context, PoliteClient from gli.httpclient) in ruff's import order. Add a constant for the stored key text (the old key) and a helper `seed_legacy_ecb_rows(db)` that writes straight into the context file beside `db` through the store functions that remain: open_writer on `context_store.context_path(db)`, store_payload with a short synthetic body and content type `text/csv`, one record_fetch row for the old key (parse_ok true, http_status 200, rows_seen and rows_new 156, a request text on the removed source's host path, no secret), and insert_observations of 156 consecutive months from 2013-12 to 2026-11 with synthetic values 100.0 plus 0.5 per month and the basis text `monthly average of the historical close`; stamp every row `2026-12-12T12:00:00Z`; close the connection. No real index level is written anywhere. Keep a small `ctx_rows(db, sql)` reader helper (open_reader on the context path) in the section. Do not name the helper or any test with the ECB helper names the verify block greps for. Add the six tests of the behavior block, each name containing `legacy_ecb`: tests 1 and 2 use the `world` and `db` fixtures and `get` and `normalised` already in the file, a second copy of the world through `world_copy` for the side without the rows in test 1 (create its parent directory as `test_off_no_file_and_no_store_give_equal_pages` does), `seed_context(db, bodies={"SP500": standard_bodies()["SP500"]})` for the FRED side, the button regex of the slice 2 tests, `layers_of` and `legends_of`; test 3 uses `seed_context(db)` for both FRED series, `settings_for(db)`, `caplog` at WARNING on logger gli.context, `pytest.raises(KeyError)` and a reader connection for monthly_series; test 4 seeds legacy rows, snapshots the old key's fetch rows, observation rows and the raw payload digests with ctx_rows, builds the transport with `context_transport(standard_bodies(), log=log)`, monkeypatches `refresh.PoliteClient` with a subclass that records `frozenset(kwargs["allowed_hosts"])`, runs `refresh.refresh_all(settings_for(db), context(FakeClock(RUN_AT), transport=transport), force=True)` and compares; tests 5 and 6 as in the behavior block. Now, before any source edit, run the six tests without any pipe (`pytest -q -p no:cacheprovider tests/service/test_svc_chart_context.py -k legacy_ecb`): all six must fail; write one line per failure reason in your notes. A test that passes here proves nothing about the removal: change it until it fails against the unchanged sources.

3. Remove the series from the source (OD-1, OD-4, R1, R2, R3). Check the precondition. Then run `git rm src/gli/context/ecb_context.py tests/service/test_svc_context_ecb.py` and `git checkout 48585bb -- src/gli/context/view.py src/gli/context/refresh.py tests/service/svc_context.py tests/service/test_svc_context_hook.py` (this deletes the monthly branch, the combined registry, the host constant of the hook and every ECB helper of the shared test module). In src/gli/chart.py make exactly three edits with the Edit tool and nothing else: delete the whole `"eurostoxx50"` entry of CONTEXT_TEXT (nine lines); in the module docstring make the two lines read "of a layer comes from the fixed strings in ``CONTEXT_TEXT`` or from numbers that passed validation: a name," and "label or citation inside a context object is never printed." (they replace the two lines that mention the FRED and ECB sources); make the two comment lines above CONTEXT_TEXT read "# Registry order. The names and sources equal ``fred_context.SERIES``; the citation lacks its URL (the page" and "# prints no URL and no double slash)." No script, style, constant or function changes: the context script holds no series key (a test already pins that), so no script or style hash can move.

4. Make tests/service/test_svc_chart_context.py pass without the removed names (OD-1, OD-2, R4). At the header: delete `import datetime as dt`, import from svc_context only what the file still uses, and import from gli.context only `view`, `store as context_store` and what step 2 added. In the `seeded` fixture assert the keys `["sp500", "nasdaqcom"]`. In the garbage-file test expect 2 log lines at both places (it was 3). Restore `test_the_fixed_strings_equal_the_registry` to its pre-slice-3 body: a local import of fred_context, `list(chart.CONTEXT_TEXT) == list(fred_context.SERIES)`, the FRED loop and the two ten-year assertions; delete the `view.REGISTRY` line and the loop over the ECB series. Delete everything from the comment "slice 3: the ECB EURO STOXX 50 series" down to (not including) the new section of step 2, except these converted tests, which stay in that place under a comment "two series through the real route": the constant NASDAQ_LEGEND_TEXT; a fixture `seeded_both` that calls `seed_context(db)` and asserts the outcomes are `[("sp500", "ok"), ("nasdaqcom", "ok")]`; `test_get_root_offers_two_layers_two_legends_and_three_buttons` (the three-layer test with the ECB lines removed: layers and legends in order sp500, nasdaqcom, the exact legend text of both, buttons None, S&P 500, Nasdaq Composite, the plain-page equality of the chart and marker svg, the page rules and the pinned policy); and `test_the_context_script_holds_no_series_key_and_keeps_its_pin` with the two remaining keys and unchanged pins. Everything else of that block is deleted: the ECB fixtures, constants, store, view, GET, REST, span, hostile-title and parity tests (their FRED-only twins from slices 1 and 2 stay and are the coverage), and the three-series page-series test (twin: `test_page_series_returns_both_series_in_registry_order`).

5. Green. Run the commands of the verify block in order. All six legacy tests pass, the chart and context files named there pass, and the restore, deletion, grep, count, numstat and pin checks print their expected values. Do not run the shift file (it fails at import until Task 2) and do not run the full suite.

6. Two mutation checks, each restored byte for byte and confirmed with sha256sum before and after: (a) in src/gli/context/refresh.py make the client's host argument a union with the literal host name data-api.ecb.europa.eu: test 4 must fail; (b) in src/gli/context/view.py make page_series loop over the registry keys plus the old key text: test 3 must fail on its log assertion. Record which test failed. Do not commit the mutations. Commit the task with the plan's commit conventions. Evidence rule: report only what was run; do not mark a check passed on reasoning alone.
  </action>
  <verify>
    <automated>uv run --group research python -I -m pytest -q -p no:cacheprovider tests/service/test_svc_chart_context.py -k legacy_ecb | tail -n 1 | grep -c '^6 passed'   # [HEAD=0 EXPECT==1 @20e6c10] the six legacy tests pass; before step 2 none exist, after step 2 and before step 3 they all fail (checked in the action)</automated>
    <automated>uv run --group research python -I -m pytest -q -p no:cacheprovider tests/service/test_svc_chart_context.py tests/service/test_svc_context_hook.py tests/service/test_svc_context_store.py tests/service/test_svc_chart_page.py tests/service/test_svc_chart_svg.py tests/service/test_svc_chart_store.py | tail -n 1 | grep -cE 'failed|error'   # [HEAD=0 EXPECT==0 GUARD MUTATION: mutation checks (a) and (b) of step 6 make a test in this set fail and the count 1] the shift file is left out on purpose; HEAD passes per the K184 record, not re-run in planning</automated>
    <automated>git diff --quiet 48585bb -- src/gli/context/view.py src/gli/context/refresh.py tests/service/svc_context.py tests/service/test_svc_context_hook.py; echo $?   # [HEAD=1 EXPECT==0 @20e6c10]</automated>
    <automated>ls src/gli/context/ecb_context.py tests/service/test_svc_context_ecb.py 2>/dev/null | wc -l   # [HEAD=2 EXPECT==0 @20e6c10]</automated>
    <automated>grep -rniE 'eurostoxx|euro stoxx|ecb_context|DJES50I|DataStream' src --include=*.py | wc -l   # [HEAD=25 EXPECT==0 @20e6c10]</automated>
    <automated>grep -rl 'ecb_context' tests --include=*.py | grep -vc 'tests/service/test_svc_chart_context.py'   # [HEAD=2 EXPECT==0 @20e6c10] only the absence test of the chart context file may name the module</automated>
    <automated>grep -rlE 'seed_ecb|standard_ecb|synthetic_ecb_csv|ecb_values|with_ecb|ecb_months|_cut_ecb_before|ECB_HOST|ECB_KEY|ECB_PATH' tests --include=*.py | grep -v '^tests/service/test_svc_chart_shift\.py$' | wc -l   # [HEAD=4 EXPECT==0 @20e6c10] the shift file is the fifth file and is repaired in Task 2</automated>
    <automated>find src/gli -name '*.py' | wc -l   # [HEAD=68 EXPECT==67 @20e6c10]</automated>
    <automated>n=$(git diff --numstat 20e6c10 -- src/gli/chart.py) && printf '%s\n' "$n" | awk '{a+=$1;r+=$2} END{print a*100+r}'   # [HEAD=0 EXPECT==413 @20e6c10] added lines times 100 plus removed lines: 4 added and 13 removed is the exact reverse of slice 3, whose chart.py numstat was 13 added and 4 removed (b0617b9)</automated>
    <automated>printf '%s  %s\n' 462f7fd94ec0d132e41c042bbdc2203f5beaef6d403ac33836965239d8a4e826 src/gli/svg.py b30f6c97fac0544528e7c2e11c97d47aecad07758d0278ae2b5e62882ce00d24 src/gli/api.py 71f6e814b839fcb9f0181b2f23e20f7107da728141d14e242682bd91fed36e59 src/gli/connectors/fred.py 5fa61a0183de9805d5b2d0e0d7d92603436fc71d74d0b15eeea5e91cb6d30b39 src/gli/connectors/__init__.py c06efd13f952bf426822e1f91ed6b83b36146f40b5ce11b5774dc1a862c9eb26 src/gli/store/schema.py 00a25827b3dfe0ac5af38593fe064430b4b1d847861f0fd69c7c37e0f3e7a65d src/gli/store/db.py 1135de58e9f4f7a1fb3a2baa2cc8c9d525dc60402150423dbc5d6b9d020bafa9 src/gli/store/integrity.py 1d83493a37a968b12d1602f75d368ff06c1709ecc4d61bf17485e4dd082c509c src/gli/verify.py 41deb171dafc13d93690885842bb60849ac877292879ac191ddf5f5506499f5e src/gli/operations.py 0da01c3f5afd321ebad948d037265889004d94bb20a31dff16fcc0af89301519 src/gli/prints.py 34b6ee610e22b419e111ff72b969673cda3795ddd599c564a5ea5c5ed2c2dd9d src/gli/connectors/base.py e6b1104bba0051e832010c5b447cfaa6ec0c94a9e9e3fac282519b18907ba028 src/gli/httpclient.py c1d91aa87f45d57acbfb1fd61e3dc372541fb2a136bfd950d96efae41f62acff src/gli/context/store.py 23c6317d354d6b3a9e6646d692fa440f1d6b7ed175a21d4a2c0de37110ea9c9c src/gli/context/fred_context.py befb6ea77d2f82cae22688599562fee36541395e7d2a926b1b7963e532e9656e src/gli/config.py d1f29ecb893e0b32be0496582b63b96d07da5949f10901a08e43be6e9b06512f src/gli/runner.py 829914ba3fa4d4a5000bc2773fc91bd2c99202f8d333775ccc36797a1ceaec8f src/gli/connectors/ecb.py 46455f456264af931e24286f3458cb4507df490d50e76a31dca8944a66b30f7c src/gli/connectors/parsers.py 1eaf16f53c10acb2bc90f3d0255e78c5b0fee34e76dbfdb24f786a85bffe0f4e src/gli/context/view.py 28aabbc0c6a42506eb002ca797b2a42314892ae0732fc9672e1b77f3636a39d7 src/gli/context/refresh.py | sha256sum -c - | grep -c ': OK$'   # [HEAD=18 EXPECT==20 @20e6c10] the first 18 files (svg.py and api.py among them) hold at HEAD, the last two (view.py and refresh.py) are the restored blobs of 48585bb</automated>
    <automated>test "$(uv run --group research python -I -c "import hashlib;from gli import chart;h=lambda t:hashlib.sha256(t.encode()).hexdigest();print(h(chart._script('n')),h(chart._script('n',context=True)),h(chart.STYLE),h(chart.CONTEXT_STYLE),h(chart.SHIFT_STYLE),h(chart._script('n',shift=True)))")" = "b15c70994d7fb8a7139475e94afba37cd8a7d294fccbd4ea2bad5874a1cc5f54 4bec74e04dcb67962e7f3fa7749988da5d5a3a225c4308a7ca15379590c733eb 6c041664efff8c6c0abe5c82c9d31fee6a8d246b5b506b3769a2e8d5f129067a 4daf71db91ba1dcbeb132c7ff73f9adf0dfda7cd198a7676695eab5b605d5e82 8270671317d3eb6b4d966397635fe5290d0f1b266afd54372b93b3d732b9929e 9646fe71bf08d39e56e16d33f38b707a6c6c48fece3f05a5695eaa59a0952f36"; echo $?   # [HEAD=0 EXPECT==0 @20e6c10 GUARD MUTATION: any edit that changes a script or a style makes the exit status 1] plain script, context script, STYLE, CONTEXT_STYLE, SHIFT_STYLE, shift script</automated>
    <automated>uv run --group research ruff check src tests/service | tail -n 1 | grep -c 'All checks passed'   # [HEAD=1 EXPECT==1 @20e6c10 GUARD MUTATION: an import left unused after the deletions makes ruff print a finding and the count 0]</automated>
    <automated>uv run --group research mypy | tail -n 1 | grep -c 'no issues found in 67 source files'   # [HEAD=0 EXPECT==1] HEAD reports 68 source files per the K184 record, not re-run in planning</automated>
  </verify>
  <done>With the series removed, a context file that still holds ECB rows gives a page without any ECB button, layer or legend that equals the page of a store without them, the hook asks the FRED host only and leaves the stored rows untouched, the old key is unknown to the view and the page, and the six tests that say so failed before the removal and pass after it. The module, its test file and its helpers are gone, four files are byte-restored to 48585bb, chart.py lost exactly one entry and two wording hunks, and no script, style, svg.py or api.py hash moved. The shift test file is the only red file and is repaired in Task 2.</done>
</task>

<task type="auto">
  <name>Task 2: Bring the shift tests back to two series, re-pin as observed, fix the README clause, record K186, run the named gate</name>
  <files>tests/service/test_svc_chart_shift.py, docs/README.md, docs/DECISIONS.md</files>
  <read_first>
    - tests/service/test_svc_chart_shift.py lines 1 to 90 (imports and pins), 296 to 316 (`ramp`, `three_series`), 916 to 1130 (the layer tests), 1319 to 1400 (hostile, budget, pins)
    - docs/DECISIONS.md lines 296 to 314 (K180 to K185 for wording and row format) and the end of the file
    - docs/README.md line 94 (the GLI_CONTEXT row)
    - .planning/quick/261213-k55-chart-page-shiftable-timeframe-window/261213-k55-PLAN.md lines 226 to 231 (the K183 to K185 structure checks this task adapts)
  </read_first>
  <action>
1. Shift tests to two series (OD-1, OD-2, R5). Find each spot by its quoted text; HEAD line numbers are anchors only.
   - The import `from svc_context import seed_ecb` becomes an import of `seed_context` and `standard_bodies`.
   - In the pins block rename the dictionary keys `"three"` to `"two"` in HEAD_PAGE_HASHES and HEAD_WRAPPER_HASHES and set their values to the planning observations: pages 13 05d749dffdff419b8070069059e1ec85923ef47419c9ac99b43af1fb8dcac9fe and 130 c7fc19492123a5dbb7c895815c40c66fd523da2371a432d42f8a2b3fd0ff96e2; wrappers max fbb637aa920dfe838b5131eaede468c5126e94b72b361ac8c2cc601960ec40b8, 10y 7e9a69e99068fc85939dd5a45b3888b96f47f7f68e0b739def358723ba7b32fc, 5y ef4eed3c369fc1a49e3a3bcf5eee3f06fcfa5d1a117d8368f9df206a36f9b74b, 1y 2addc7af176826c0c5d78ea905d017f0147b4a018c5d7d8e3a9e242bd8f7096d. Extend the comment above the block: the two-series values were observed in the planning session of quick 261213-mha with the pre-shift code of f22f349 extracted by git archive, for the ramps of `two_series`; the plain values are unchanged. The old three-series values are not kept (no code can produce them any more).
   - Rename `three_series` to `two_series` and drop its third ramp; the two remaining ramps keep their months, bases, steps and keys (the first two keys of CONTEXT_TEXT). Rename every call and the test whose name says three: `test_strip_removing_the_additions_recovers_the_head_page_with_three_series` becomes the same name ending `with_two_series` and reads HEAD_PAGE_HASHES["two"]; `test_the_eight_wrapper_bodies_of_the_130_month_page_are_the_pinned_values_with_and_without_context` reads HEAD_WRAPPER_HASHES["two"]. Leave the words "three public functions" in the `direct_body` docstring (they count functions, not series).
   - In the every-window test the last assertion becomes: the second key is seen in all 142 windows and the first key in more than none and fewer than 142 (the first key is the ten-year series that starts at 2016-12).
   - In the late-start test the extra full-length series passed next to the 60-month one takes the first key instead of the third. In the one-month test the full-length series takes the first key and the final assertion expects `[first key]` in every window. Their other assertions are unchanged.
   - The store test (`test_through_the_store_the_window_holds_the_seeded_layer_and_the_other_wrappers_are_unchanged`) seeds NASDAQCOM instead of the ECB series: `seed_context(db, bodies={"NASDAQCOM": standard_bodies()["NASDAQCOM"]})`, assert the second outcome is ok, and use the second key everywhere the third key was used. Every other assertion of that test stays (one window 2014-01, 12 points from 204.00 to 36.00, the exact sentence built from `chart.CONTEXT_TEXT`, the bare-body equalities).
   - In the budget test print "page bytes with two series: {size}", call `two_series()` in both places, and keep the thresholds exactly `< 1_600_000` and `< 1_000_000`.
   Run the shift file once; fix only what the list above covers. Any other failure is a finding: stop and report it.

2. Observed sizes and one mutation (OD-6). Run the budget test with `-s` and record both printed sizes next to the planning observations (1,206,611 with two series and 839,169 without context at 154 months, the latter equal to K183). Then change one hex character of one "two" page pin, confirm the strip test fails, and restore the file byte for byte (compare sha256 before and after).

3. README (R6). In the GLI_CONTEXT row of docs/README.md delete the clause ", EURO STOXX 50 monthly average from the ECB data API" so the parenthesis reads "(S&P 500 and Nasdaq Composite daily closes from FRED)". Nothing else changes in the file.

4. Named gate (OD-8). Run the commands of the verify block that are not yet run, in order, and record each printed result. The executor does not run the full suite and does not run the scrub of the fixture roots (left to the orchestrator). Record the sha256 of the final src/gli/chart.py.

5. K186 (OD-5). Only after step 4, append to the end of docs/DECISIONS.md, after one blank line, the heading `## 2026-12-13 — Chart page index overlay: EURO STOXX 50 removed`, a blank line, the sentence "Rows continue the numbering from K185 (K186). This heading is outside every phase lint.", a blank line, the table header and separator used by the previous sections, and exactly one row `| K186 | **...** ... | ... |` of three cells with no pipe character inside a cell, ending with a single newline. Edit nothing above it. The decision cell starts with a bold lead of the form "Decision (owner, 2026-12-13) and change: the EURO STOXX 50 overlay of the chart page is removed" and then states, using only numbers and results that were printed in this session: (a) the owner request (seed SEED-261213-equalweight, removal half) and that the equal-weight S&P half is not part of this change and has no observed source; (b) what changed, by file, including that view.py, refresh.py, svc_context.py and the hook test equal their content at 48585bb, that the module and its test file are deleted and that chart.py differs from before by one entry and two wording hunks; (c) the behaviour on a store that still holds ECB rows exactly as tested: the three tables keep the rows (the guard triggers forbid update and delete, so only deleting the whole file would drop them, and that also drops the FRED history), no code path reads or writes the old key, the page route offers no button, layer or legend and equals the page without the rows, view.read and monthly_series refuse the old key with KeyError, the hook asks FRED only and leaves the rows byte-identical, and nothing is logged; the rows stay as unread data in the file; (d) K111 item 2 (the length of the ECB equity-index history) and the DataStream licence item (named with K180, open as item 1 of K182) are moot because the series is removed; K182 items 3 and 5 are moot too and item 4 now concerns two series; K180, K181 and K182 stay as written history, superseded for the ECB series only; K182 item 2 (French) and the Shiller finding are unchanged; (e) the monthly completeness branch of view.py is removed, with its reason (R3); the ECB host stays in the index connector's host set because src/gli/connectors/ecb.py is untouched, and no egress changed except that the context hook no longer reaches it; (f) pins, each as observed: the pinned-file check count, the six script and style hashes, svg.py and api.py, the two-series page and wrapper values with how they were observed (f22f349 in planning, strip tests in execution), the budget sizes printed and that the thresholds are unchanged and now have more room; (g) results as printed for every command of the verify blocks and the mutation checks, and what failed and was repaired; (h) not run, stated plainly: the full not-slow suite and the scrub of the fixture roots, any browser (nothing was looked at on screen), any live request (the offline guard forbids it), the real store of the owner (the legacy rows in the tests are synthetic, and per STATE.md nothing has run on any host, so no real ECB row is known to exist), and that the decision selection was re-run after this row was written, with its result in the quick SUMMARY and not in the row; (i) the scoped naming exception of K175 and K180 is no longer needed by any source file. The reason cell cites the owner request, K111, K175, K178 to K185 and the evidence paths (the changed files and this plan). The two dollar-index names must not appear.

6. After the last edit of docs/DECISIONS.md re-run the K186 structure check, the removed-lines check, and the decision selection (the commands of the verify block that read DECISIONS.md). Write `.planning/quick/261213-mha-remove-euro-stoxx-50-chart-overlay/261213-mha-SUMMARY.md` with the counts as printed, deviations, mutation results and the not-run list.
  </action>
  <verify>
    <automated>uv run --group research python -I -m pytest -q -p no:cacheprovider tests/service/test_svc_chart_shift.py | tail -n 1 | grep -cE 'failed|error'   # [HEAD=0 EXPECT==0 GUARD MUTATION: the pin mutation of step 2 makes a strip test fail and the count 1] HEAD passes with 64 passed and 1 skipped per the K184 record, not re-run in planning; after Task 1 the file fails at import until step 1 is done</automated>
    <automated>uv run --group research python -I -m pytest -q -s -p no:cacheprovider tests/service/test_svc_chart_shift.py -k "budget or pin or strip" | grep -c 'page bytes with two series'   # [HEAD=0 EXPECT==1] the budget test prints its two-series size (planning observed 1206611 with two series and 839169 without context at 154 months; record what is printed)</automated>
    <automated>uv run --group research python -I -m pytest -q -p no:cacheprovider tests/service/test_svc_chart_shift.py tests/service/test_svc_chart_page.py tests/service/test_svc_chart_context.py tests/service/test_svc_chart_svg.py tests/service/test_svc_chart_store.py tests/service/test_svc_context_store.py tests/service/test_svc_context_hook.py | tail -n 1 | grep -cE 'failed|error'   # [HEAD=0 EXPECT==0 GUARD MUTATION: any failing test of the chart and context files makes the count 1] HEAD passes per the K184 record with 341 passed and 1 skipped including the deleted ECB file; the count printed now is lower and is recorded</automated>
    <automated>uv run --group research python -I -m pytest -q -p no:cacheprovider tests/service/test_svc_guards.py tests/service/test_svc_contract_surfaces.py tests/service/test_svc_schema_parity.py tests/service/test_svc_phase5_gate.py tests/service/test_svc_docs_commands.py tests/service/test_svc_settings_p5.py | tail -n 1 | grep -c '^217 passed'   # [HEAD=1 EXPECT==1 GUARD MUTATION: a failing or missing test in the six files changes the last line] guard, contract surface, schema parity, phase 5 gate, docs and settings; HEAD value per the K184 record, not re-run in planning</automated>
    <automated>uv run --group research python -I -m pytest -q -p no:cacheprovider research/phase2/tests/test_guards_phase3.py research/phase0/tests/test_no_returns_data.py research/phase1/tests/test_guards_phase1.py | tail -n 1 | grep -c '^55 passed'   # [HEAD=1 EXPECT==1 GUARD MUTATION: a failing or missing guard test changes the last line] research guards; HEAD value per the K184 record, not re-run in planning</automated>
    <automated>uv run --group research python -I -m pytest -q -p no:cacheprovider -m "not slow" -k "decision or phase_gate or docs" | tail -n 1 | grep -c '^239 passed'   # [HEAD=1 EXPECT==1 GUARD MUTATION: a failing decision, phase gate or docs test changes the last line] decision selection, run again after the K186 edit; no new test name holds decision, phase_gate or docs; HEAD value per the K184 record, not re-run in planning</automated>
    <automated>uv run --group research ruff check src tests/service | tail -n 1 | grep -c 'All checks passed'   # [HEAD=1 EXPECT==1 @20e6c10 GUARD MUTATION: an unused import left in a test file makes ruff print a finding and the count 0]</automated>
    <automated>uv run --group research mypy | tail -n 1 | grep -c 'no issues found in 67 source files'   # [HEAD=0 EXPECT==1] HEAD reports 68 source files per the K184 record, not re-run in planning</automated>
    <automated>uv run --group research python -I research/phase0/scrub_check.py --tokens-only src/gli | grep -c ', 0 hits'   # [HEAD=1 EXPECT==1 @20e6c10 GUARD MUTATION: a forbidden token in src makes the hit count non-zero and the count 0] the scanned count varies with compiled caches (133 to 144 seen)</automated>
    <automated>git diff --quiet 48585bb -- src/gli/context/view.py src/gli/context/refresh.py tests/service/svc_context.py tests/service/test_svc_context_hook.py; echo $?   # [HEAD=1 EXPECT==0 @20e6c10] still the restored blobs after Task 2</automated>
    <automated>printf '%s  %s\n' 462f7fd94ec0d132e41c042bbdc2203f5beaef6d403ac33836965239d8a4e826 src/gli/svg.py b30f6c97fac0544528e7c2e11c97d47aecad07758d0278ae2b5e62882ce00d24 src/gli/api.py 829914ba3fa4d4a5000bc2773fc91bd2c99202f8d333775ccc36797a1ceaec8f src/gli/connectors/ecb.py 46455f456264af931e24286f3458cb4507df490d50e76a31dca8944a66b30f7c src/gli/connectors/parsers.py 23c6317d354d6b3a9e6646d692fa440f1d6b7ed175a21d4a2c0de37110ea9c9c src/gli/context/fred_context.py 1eaf16f53c10acb2bc90f3d0255e78c5b0fee34e76dbfdb24f786a85bffe0f4e src/gli/context/view.py 28aabbc0c6a42506eb002ca797b2a42314892ae0732fc9672e1b77f3636a39d7 src/gli/context/refresh.py | sha256sum -c - | grep -c ': OK$'   # [HEAD=5 EXPECT==7 @20e6c10] svg.py, api.py, the ECB index connector, its parser and fred_context.py hold, view.py and refresh.py are the restored blobs; the full 20-file check of Task 1 is the authority</automated>
    <automated>test "$(uv run --group research python -I -c "import hashlib;from gli import chart;h=lambda t:hashlib.sha256(t.encode()).hexdigest();print(h(chart._script('n')),h(chart._script('n',context=True)),h(chart.STYLE),h(chart.CONTEXT_STYLE),h(chart.SHIFT_STYLE),h(chart._script('n',shift=True)))")" = "b15c70994d7fb8a7139475e94afba37cd8a7d294fccbd4ea2bad5874a1cc5f54 4bec74e04dcb67962e7f3fa7749988da5d5a3a225c4308a7ca15379590c733eb 6c041664efff8c6c0abe5c82c9d31fee6a8d246b5b506b3769a2e8d5f129067a 4daf71db91ba1dcbeb132c7ff73f9adf0dfda7cd198a7676695eab5b605d5e82 8270671317d3eb6b4d966397635fe5290d0f1b266afd54372b93b3d732b9929e 9646fe71bf08d39e56e16d33f38b707a6c6c48fece3f05a5695eaa59a0952f36"; echo $?   # [HEAD=0 EXPECT==0 @20e6c10 GUARD MUTATION: any edit that changes a script or a style makes the exit status 1]</automated>
    <automated>( d=$(mktemp -d) && uv run --group research python -I -c "import re,sys;from gli import chart;[open(sys.argv[1]+f'/v{i}.js','w').write(re.search(r'<script nonce=\"n\">\n(.*)</script>', chart._script('n',context=c,shift=s), re.S).group(1)) for i,(c,s) in enumerate([(False,False),(True,False),(False,True),(True,True)])]" "$d" && for f in "$d"/v*.js; do node --check "$f" || exit 1; done; echo NODE_CHECK_FOUR_VARIANTS_OK; rm -rf "$d" ) | grep -c NODE_CHECK_FOUR_VARIANTS_OK   # [HEAD=1 EXPECT==1 GUARD MUTATION: a syntax error in any of the four variants stops the loop and the count is 0] HEAD value per the K184 record, not re-run in planning</automated>
    <automated>grep -c 'EURO STOXX' docs/README.md   # [HEAD=1 EXPECT==0 @20e6c10]</automated>
    <automated>n=$(git diff --numstat 20e6c10 -- docs/README.md) && printf '%s\n' "$n" | awk '{a+=$1;r+=$2} END{print a*100+r}'   # [HEAD=0 EXPECT==101 @20e6c10] one line added and one removed in the README</automated>
    <automated>grep -c '^## 2026-12-13 — Chart page index overlay: EURO STOXX 50 removed$' docs/DECISIONS.md   # [HEAD=0 EXPECT==1 @20e6c10]</automated>
    <automated>python3 -I -c "import sys;t=open('docs/DECISIONS.md',encoding='utf-8').read();h='## 2026-12-13 — Chart page index overlay: EURO STOXX 50 removed\n';tail=t.split(h)[-1] if t.count(h)==1 else '';r=[l for l in tail.splitlines() if l.startswith('| K')];n=sum(t.lower().count(w) for w in ('dx'+'y','us'+'dx'));ok=len(r)==1 and r[0].split(' | ')[0]=='| K186' and len(r[0][2:-2].split(' | '))==3 and n==0 and t.endswith('|\n') and not t.endswith('\n\n');print(int(ok));sys.exit(not ok)"   # [HEAD=0 EXPECT==1 @20e6c10] K186 is the only row under the last heading, three cells, no forbidden names, one trailing newline</automated>
    <automated>n=$(git diff --numstat 20e6c10 -- docs/DECISIONS.md) && printf '%s\n' "$n" | awk '{r+=$2} END{print r+0}'   # [HEAD=0 EXPECT==0 @20e6c10 GUARD MUTATION: editing or removing any existing line of DECISIONS.md makes the removed-line count non-zero]</automated>
    <automated>out=$(git diff --name-only 20e6c10 -- pyproject.toml uv.lock tests/fixtures tests/fixtures_history tests/fixtures_returns tests/fixtures_service tests/golden tests/oracle research methodology Dockerfile compose.yaml .dockerignore) && printf '%s\n' "$out" | sed '/^$/d' | wc -l   # [HEAD=0 EXPECT==0 @20e6c10 GUARD MUTATION: editing pyproject.toml, uv.lock, packaging, or any file under a fixture or closed root makes the count non-zero] runtime dependencies unchanged and no fixture, packaging or closed root touched</automated>
    <automated>out=$({ git diff --name-only 20e6c10 && git ls-files --others --exclude-standard; }) && printf '%s\n' "$out" | sort -u | grep -v -E '^(src/gli/chart\.py$|src/gli/context/(ecb_context|view|refresh)\.py$|tests/service/(svc_context|test_svc_context_ecb|test_svc_context_hook|test_svc_chart_context|test_svc_chart_shift)\.py$|docs/(README|DECISIONS)\.md$|\.planning/)' | sed '/^$/d' | wc -l   # [HEAD=0 EXPECT==0 @20e6c10 GUARD MUTATION: any changed or new file outside files_modified and .planning/ makes the count non-zero] the changed-file set is files_modified plus planning artefacts</automated>
  </verify>
  <done>Every test that counted three series counts two, the two-series pre-shift page and wrapper hashes are pinned as observed and reproduced by the strip tests from the current tree, the byte budget thresholds are unchanged and their printed sizes are recorded, the README names only the two FRED series, K186 is the only new row under its own dated heading and edits no existing line, the named gate prints its expected results (counts as printed, none run on reasoning), and the changed-file set equals files_modified plus .planning/.</done>
</task>

</tasks>

<threat_model>
## Trust Boundaries

| Boundary | Description |
|----------|-------------|
| context file (on disk) to page route | rows written by an earlier version of the service, possibly under a key the code no longer knows, reach `GET /` only through `view.page_series` |
| refresh hook to network | the hook's one client may reach only the hosts it is built with |
| repository history | docs/DECISIONS.md is append-only; pinned hashes are the evidence that pages and scripts did not move |

## STRIDE Threat Register

Threat IDs are unique within the phase: no earlier plan registered IDs under the prefix `T-mha` (quick task 261213-mha). `T-mha-SC` is reserved and kept.

| Threat ID | Category | Component | Severity | Disposition | Mitigation Plan |
|-----------|----------|-----------|----------|-------------|-----------------|
| T-mha-01 | Information Disclosure | page route over a context file holding the removed series' rows (third-party index data of unstated licence) | medium | mitigate | the registry no longer holds the key, `page_series` loops over it only, `chart.context_layers` skips keys outside `CONTEXT_TEXT`; tests 1, 2, 3 and 6 of Task 1 prove no button, layer, legend or value reaches the page, including with a caller that passes the old key |
| T-mha-02 | Denial of Service | refresh hook and page route over a store with unknown stored keys | medium | mitigate | no code path reads or writes the old key; tests 3 and 4 prove no log line, no exception, two requests and unchanged rows; the existing broken-file tests still cover a corrupt file |
| T-mha-03 | Tampering | egress of the hook (a host left in the allowed set after the series is gone) | medium | mitigate | the client is built with `fred_context.ALLOWED_HOSTS` only (R2); a spy on `refresh.PoliteClient` records the real host set and the transport log shows two FRED requests; mutation check (a) shows the test fails if the ECB host returns |
| T-mha-04 | Repudiation | the decision history (K180 to K182 describe the series as live) | low | mitigate | K186 supersedes them in a new row; the removed-line count of `git diff --numstat` proves no existing line of docs/DECISIONS.md changed |
| T-mha-05 | Tampering | re-pinned page hashes hiding an accidental page change | medium | mitigate | the plain pins, the plain, context and shift script hashes, the three style hashes, svg.py and api.py are unchanged and checked; the two-series values come from the pre-shift code of f22f349, an independent tree, and are reproduced by the strip tests; the mutation check of Task 2 shows a changed pin fails |
| T-mha-06 | Information Disclosure | stored ECB rows left in the context file on the owner's disk | low | accept | the owner keeps the append-only rows; the file is on the private store volume and nothing reads it; only deleting the whole file drops them (K186 says so) |
| T-mha-SC | Tampering | npm/pip/cargo installs | high | accept | this change installs nothing: pyproject.toml and uv.lock are untouched (gate) so no package audit or legitimacy checkpoint applies |
</threat_model>

<verification>
The verify blocks of both tasks are the gate. Before the SUMMARY is written all of these must have been run and their printed results recorded: the six legacy tests red then green; the chart and context files (seven, without the deleted ECB file); the guard, contract surface, schema parity, phase 5 gate, docs and settings files; the three research guards; the decision selection (twice, the second after K186); ruff and mypy (67 source files); the token scrub; the pinned-file check; the six script and style hashes; node --check of the four script variants; the restore, deletion, grep, count and numstat checks; the fixture-root and packaging gate; the changed-file allowlist; the K186 structure check. Not run by executors: the full suite, the scrub of the fixture roots, any browser, any live request. Anything that could not be observed is written as not run or unverified.
</verification>

<success_criteria>
- The chart page and the refresh hook know two series (S&P 500, Nasdaq Composite) and one host; `src/gli` has 67 modules and no mention of the removed series.
- A store that still holds ECB rows works, shows no ECB button, and its rows are untouched; the tests that say so failed before the removal and pass after it.
- The shift windows, markers and the two remaining overlays behave as before: every old script, style, svg.py and api.py hash is unchanged, the two-series pre-shift hashes are pinned as observed, the budget thresholds are unchanged.
- docs/README.md and docs/DECISIONS.md (K186 only, appended) match what was done; K111 item 2 and the DataStream licence item are recorded as moot.
- The changed-file set is files_modified plus .planning/; pyproject.toml, uv.lock and every fixture root are untouched.
</success_criteria>

<output>
Create `.planning/quick/261213-mha-remove-euro-stoxx-50-chart-overlay/261213-mha-SUMMARY.md` when done
</output>
