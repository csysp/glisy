---
phase: 04-core-service-brief-phase-3
plan: 14
subsystem: service
tags: [service, override, pboc, canary, offline, d-07]
status: complete

requires:
  - phase: 04-core-service-brief-phase-3
    provides: "04-09 PBOC connector (manual route), 04-11 ingest_payload, 04-05 PoliteClient/lock/settings, 04-07/04-08/04-10 connectors"
provides:
  - "gli.override: MAX_FILE_BYTES, override_arguments, override_main (gli override pboc --table balance_sheet|money_supply --file PATH)"
  - "gli.canary: CanaryReport, ConnectorShape, canary_arguments, canary_main (gli canary [--connectors NAMES] [--json], needs GLI_CANARY=1)"
affects: [04-15 verify and replay, 04-16 decisions and docs]

actuals:
  tokens: 10182
  tasks: 2
  commits: 2
plan_head_before: 1b9daaa31634dd204be9d8c3db80984cfa22ee82
plan_head_after: 96b1b297e6e9d34fa0f2fdbc14802bae7974c758

tech-stack:
  added: []
  patterns:
    - "manual entry reuses ingest_payload with the PBOC connector's parse (route manual gives role manual); the only addition is a table-kind check that stores table_mismatch"
    - "canary: one pass per connector through PoliteClient, parse in memory, a pydantic report whose fields cannot hold a value; no store import"

key-files:
  created:
    - src/gli/override.py
    - src/gli/canary.py
    - tests/service/test_svc_pboc_override.py
    - tests/service/test_svc_offline_canary.py
  modified: []

key-decisions:
  - "The override keeps the plan's source key pboc:manual:<table>; the connector's own key-versus-table check cannot fire for that key (the second key part is 'manual'), so a thin wrapper (_OverrideParse) checks the table kind first and raises ParseError code table_mismatch, then delegates to pboc.CONNECTOR.parse unchanged. No connector file was edited."
  - "A fallback-only connector (bis, treasury, fedboard, dbnomics) has no primary requests, so the canary asks it for the catalog series it backs up through fallback_requests."
  - "A connector skipped by design (FRED with no key) is reported status skipped and does not fail the canary; a connector with no failures but zero rows is failed with shape:no_rows."

requirements-completed: [RD-3, RQ-1]
---

# Phase 4 Plan 14: PBOC Manual Override and Opt-in Canary Summary

**`gli override pboc` enters a hand-saved PBOC table through the shared parse and append-only store (role manual, known_at the command time, changed values only), and `gli canary` is an opt-in, shape-only live check that never opens the store; the default run is proven offline.**

## Accomplishments

- `override_main`: strict path resolve, regular file only, 5,000,000 byte cap (read with a cap+1 bound), checks run before the store is opened; takes the single-run lock (exit 4 when held), opens the writer, begins a run with trigger `override`, builds a `Payload` (origin manual, route manual, key `pboc:manual:<table>`, url `manual:<basename>`, fetched_at the command time) and sends it through `ingest_payload`. Prints rows seen, rows new, origin manual and the standing line (JSON with `--json`). A table of the wrong kind, a page with no table or a plausibility failure stores a failed fetch row (parse_ok 0, code `table_mismatch`, `missing`, `plausibility`) and no observation, and exits 1.
- `canary_main`: refuses with exit 64 unless `GLI_CANARY` is exactly `1`; validates `--connectors` against `KNOWN`; builds a `PoliteClient` per connector (2 s pause per host from settings, NY Fed cap raised to its `MAX_BYTES`), runs one pass with purpose `canary`, parses each payload in memory and reports per connector: status, HTTP statuses, unit labels, series ids, last observation date, row count, failure codes. Exit 0 when no connector failed, 2 otherwise. No store import or file is created.

## Verification (real runs)

- `uv run --group research pytest tests/service/test_svc_pboc_override.py -q`: `18 passed in 1.31s`
- `uv run --group research pytest tests/service/test_svc_offline_canary.py -q -rs`: `21 passed, 1 skipped in 4.17s`; skip line: `SKIPPED [1] tests/service/test_svc_offline_canary.py:282: test_live_canary_shape makes live calls to the publishers; set GLI_CANARY=1 to run it`
- `uv run --group research pytest -q -m "not slow"`: `2282 passed, 2 skipped, 18 deselected in 223.00s` (the 2 skips are the Wave 1 canary placeholder and `test_live_canary_shape`)
- `uv run --group research python -I research/phase0/scrub_check.py --tokens-only src/gli`: `scrub check: 85 files scanned, 0 hits`
- Acceptance greps: `def override_main` 1, `MAX_FILE_BYTES` present, `table_mismatch` in the test present, `GLI_CANARY` in canary.py 2, `pytest.mark.canary` 1, `open_writer` in canary.py 0.
- The live canary was NOT run (D-07): no live host was contacted in this plan. Its real-host behaviour is therefore unverified; only the offline path over recorded sources was exercised.

## What the tests prove

- Override on an empty store: one raw payload, one fetch row (origin manual, parse_ok 1), `cn_pboc_assets` rows with role manual and known_at equal to the fake clock, values equal to the golden 2026 inputs; rerun adds no payload and no observation; a copy with one Total Assets value changed (2026-08) adds exactly one row a day later, the earlier row is intact, and the `latest` snapshot shows the new value; the money-supply file enters `cn_m2` as manual; wrong table gives exit 1, `table_mismatch` fetch row, run status failed, zero observations; directory, missing path, symlink to `/dev/null`, symlink to a directory, 5,000,001-byte sparse file and an empty file exit 1 with the database not created; lock held gives 4; missing `--table`/`--file` or an unknown table gives 64.
- Canary: the opt-in gate (only the exact value `1`), shape fields, no parsed value of length 5 or more appears in the output (over 10,000 value texts checked across all five primary connectors), no file created in the working directory, `--connectors ecb,boj` hits only those two hosts, fallback-only BIS works, FRED without a key is `skipped`, unknown names (including `ice`) exit 64, failures exit 2 with their codes (`rp:timeout`, `index:transport`, HTTP 599), the key sentinel never reaches output, and the 2 s pause is applied through the injected sleep.
- Offline default: a `PoliteClient` with no transport raises `FetchFailed` code `transport` at the socket guard, and `socket.create_connection`, `getaddrinfo` and `connect` raise `RuntimeError` naming RQ-1.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] The PBOC connector's table check cannot fire for the plan's manual source key**
- **Found during:** Task 1 (reading `pboc.py` parse)
- **Issue:** The plan says the connector's parse "checks the table kind against the key", but with key `pboc:manual:<table>` the key part is `manual`, not a table kind, and route `manual` is not in `TABLE_KINDS`, so a balance-sheet file passed with `--table money_supply` would have been accepted as `cn_pboc_assets`. A mismatch also would not carry the code `table_mismatch` the plan requires.
- **Fix:** `override.py` wraps parse in `_OverrideParse`: it reads the table kind with the connector's own `pboc_parse` helpers, raises `ParseError(code="table_mismatch")` on a difference and otherwise delegates to `pboc.CONNECTOR.parse`. `pboc.py` is untouched.
- **Files modified:** `src/gli/override.py`
- **Commit:** 9572af0

**2. [Rule 3 - Blocking] Test helper for the skip line**
- **Found during:** Task 2 (verify command expects a SKIPPED line naming `test_live_canary_shape`)
- **Issue:** The conftest skip reason does not name the test, so `-rs` printed only file and line.
- **Fix:** the live test also carries `skipif(GLI_CANARY != "1")` with a reason that names the test; `conftest.py` is unchanged.
- **Commit:** 96b1b29

**Total deviations:** 2, both inside files this plan owns.

## Known Stubs

None.

## Items for later plans

- The canary treats a connector skipped by design (FRED without a key) as not failed. A canary run with no FRED key therefore does not check FRED; the owner may prefer to make that a failure when the live canary is first run. Not decided here.
- `gli canary` exercises the same fetch path as a run (FRED: the primary route only; FRED fallback routes and `fred.fetch_fallback` are not covered). Fallback-only connectors are covered through `fallback_requests`.
- A first live canary run is the only evidence that real response shapes (headers, content types, redirects, sizes) still match the recordings.

## Threat Flags

None. The plan's threats T-4-54 to T-4-57 are mitigated as registered: strict resolve, regular-file check, size cap and checks before any store write (T-4-54); the same append-only ingest path with an intact earlier row (T-4-55); the `GLI_CANARY=1` gate, shape-only report and no store (T-4-56); 2 s per host, one pass, no ICE connector (T-4-57).

## Self-Check: PASSED

- FOUND: src/gli/override.py, src/gli/canary.py, tests/service/test_svc_pboc_override.py, tests/service/test_svc_offline_canary.py
- FOUND commits 9572af0 and 96b1b29 (both ancestors of HEAD)
