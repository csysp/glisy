---
phase: 04-core-service-brief-phase-3
plan: 09
subsystem: connectors
tags: [service, connectors, pboc, link-discovery, row-labels, gb18030, k28, k100]

requires:
  - phase: 04-core-service-brief-phase-3
    provides: connector contract, catalog and plausibility checks (plan 04-06); polite client and test support (plan 04-05)
provides:
  - PBOC connector (CONNECTOR, INDEX_URL, routes index, bucket, listing, balance_sheet, money_supply, monetary_survey, manual, three disabled)
  - pboc_parse module (decode_any, parse_table_any, total_assets_row, m2_row, table_kind, find_year_buckets, find_money_banking_listing, find_tables, allowed_pbc_url, allowed_history_url, to_https, is_missing)
  - proof that the recorded live pages and recorded history tables reproduce the golden cn_pboc_assets and cn_m2 inputs
affects: [04-11, 04-14]

actuals:
  tokens: 16300   # chars/4 over the three files written (65,353 characters)
  tasks: 3
  commits: 3      # MEASURED: git rev-list --count 76031406609b6d2647570397ff322e026a943602..HEAD before this docs commit
plan_head_before: 76031406609b6d2647570397ff322e026a943602
plan_head_after: 108acad670d7a1566ab0eab690f421f79a09f0f7

tech-stack:
  added: []
  patterns:
    - "every discovered link passes to_https then allowed_pbc_url before the client sees it; a refused link is a link_not_allowed failure record"
    - "tables decoded by content (BOM, strict UTF-8, else gb18030), parsed by row label, unit row required"
    - "a missing page is a failure record with no observations, never a zero"

key-files:
  created:
    - src/gli/connectors/pboc_parse.py
    - src/gli/connectors/pboc.py
    - tests/service/test_svc_pboc.py
  modified: []

key-decisions:
  - "Discovery pages (index, bucket, listing) are judged missing on HTTP status alone; the research is_missing (no table element) applies only to attachments, because a discovery page is not a table"
  - "A fetch that raises anything other than the client's FetchFailed becomes a FetchFailure with code fault (no exception text stored), so one PBOC fault never blocks the other connectors (RD-2)"
  - "source_key_for returns None for a URL neither allow-list accepts (the plan's wording), although the Connector protocol annotation says str"
  - "Obs.role follows the route: primary for balance_sheet and money_supply, history for monetary_survey, manual for manual"

requirements-completed: [RD-1, RD-2, RD-3]

duration: 70min
completed: 2026-11-24
status: complete
---

# Phase 04 Plan 09: PBOC connector Summary

**PBOC connector that walks index page to year bucket to listing to attachment with an allow-list on every discovered link, decodes by content, parses by row label with the unit row required, and reproduces the golden China inputs (214 asset months, 286 M2 months) from the recorded pages.**

## What was built

- `src/gli/connectors/pboc_parse.py`: the research `parse_pboc.py` and `pboc_history.py` as one stdlib module (imports `ParseError` from the connector base only), plus `table_kind` (reads the title rows) and `unit_label`.
- `src/gli/connectors/pboc.py`: `NAME = "pboc"`, `VERSION = "1"`, `ALLOWED_HOSTS`, `INDEX_URL`, `CONNECTOR`. `fetch` GETs the index, finds the year buckets, and for the current and previous year (from `ctx.now`) GETs the bucket, the 货币统计概览 listing (or uses the bucket page itself when it has no listing link), then the Balance Sheet and Money Supply attachments. Source keys `pboc:page:<index|bucket|listing>`, `pboc:balance_sheet:<year>`, `pboc:money_supply:<year>`. `parse` returns no observations for discovery pages (only the allowed links they hold); for attachments it decodes, parses, checks the table kind against the source key and route, and emits `cn_pboc_assets` or `cn_m2` rows (months `YYYY.MM` to `YYYY-MM`, empty cells skipped) with the unit label from the English unit row.
- `tests/service/test_svc_pboc.py`: 66 tests.

## Evidence (all run in this worktree)

- `uv run --group research pytest tests/service/test_svc_pboc.py -q`: `66 passed in 1.83s`.
- Discovery walk over the recorded live pages: 9 requests (index, two buckets, two listings, four attachments), `transport.misses == []`, every requested URL passes `allowed_pbc_url`.
- Golden reproduction, read at test time from `tests/golden/gli-v1.0/real/inputs.csv` and the provenance fixtures lists (no typed values): the 2026 and 2025 live Balance Sheets equal golden `cn_pboc_assets` for exactly their golden months; the 2025 and 2026 live Money Supply tables equal golden `cn_m2`; the provenance PBOC tables give exactly the 214 non-`bis_backfill` asset months (set equality, every value equal) and exactly the 286 M2 months including the 2003 monetary survey (`retry_survey_2003.htm`). None of the 73 `bis_backfill` months (2002-12, 2009-01 to 2014-12) is supplied by a PBOC table, and no provenance fixture is from `pboc2` (K68 item 2, K100).
- Research equality: `parse_table_any`, `total_assets_row`, `m2_row`, `table_notes`, `decoded_with` equal the research copy on every recorded `.htm` table (at least 40 tables); `find_year_buckets`, `find_money_banking_listing`, `find_tables` equal it on every recorded year and listing page (at least 30 pages); the strict phase 0 `parse_table`, `total_assets`, `money_supply_m2` equal their research originals.
- Allow-list: ten planted bad links (other host, http to another host, ftp scheme, other path prefix, `..`, userinfo, password-only userinfo, port 8443, host-suffix trick, encoded dots) each give a `link_not_allowed` failure for that attachment, no request whose URL contains the bad host or path, and the other attachment still fetched. Bad bucket and listing links are refused the same way. A link inside a table body is never requested.
- Missing: 404, 500 and 200-without-table attachments give code `missing`, no payload; a stored payload of that shape parses to `ParseError(code="missing")`. An empty value cell is skipped.
- Mutation checks (each reverted afterwards, `git diff --stat -- src` empty): scaling the parsed value by 1.0001 made 5 golden tests fail; removing the `allowed_pbc_url` check in `fetch` made 12 tests fail.
- `research/phase0/scrub_check.py --tokens-only` on my three files: `3 files scanned, 0 hits`. `ruff check` on my three files: clean. No forbidden dollar-index name in my files.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 2 - Security] allowed_pbc_url is stricter than the research copy**
- **Found during:** Task 1
- **Issue:** the research `allowed_pbc_url` checks the user name only, so `https://:pw@www.pbc.gov.cn/diaochatongjisi/x.htm` (empty user, set password) and a bad port string passed or raised.
- **Fix:** one shared checker also refuses a password, `@` in the host part, a backslash, `%2e` and `%5c`, an unparseable port, and requires port 443 or none. It is stricter on adversarial input only; every recorded legitimate URL behaves as before (proved by the research equality tests and the 9-request walk).
- **Files modified:** src/gli/connectors/pboc_parse.py
- **Commit:** dbdcae3

**2. [Rule 2 - Security] a unit row naming only trillions is not accepted**
- **Issue:** `亿元` is a substring of `万亿元` (trillion yuan), so the research check would accept a table in the wrong unit.
- **Fix:** `万亿元` is removed before the `亿元` test. No recorded table is affected.
- **Commit:** dbdcae3

**3. [Rule 1 - clarification] pages are decoded by content for discovery as well**
- The research page decoder trusted a meta charset; the plan says the declared charset is never trusted. `find_*` now use `decode_any`; `decode_page` is kept only for the equality tests. A planted gb18030 page declaring utf-8 decodes correctly.

### Plan wording that could not be followed literally

- The task 3 behaviour list says an `http://www.pbc.gov.cn/...` link is refused. The same plan requires `to_https` before `allowed_pbc_url`, and `to_https` exists to upgrade exactly that host (the research pages link that way). The implementation upgrades it to https and requests only the https URL; `http://` links to any other host, and any other scheme, are refused. The test asserts no plain-http request is ever made. If the owner wants a literal refusal, `to_https` must be dropped from the chain; this needs a decision, not an executor change.

### TDD order

The tracer and Task 2 and 3 tests were written after the code they cover (a port of already-frozen research code), so there was no red-first run. The tests were shown to bite by the two mutation checks above.

## Contract notes and gaps for later plans

- `source_key_for(url)` returns `None` for a refused URL; `base.Connector.source_key_for` is annotated `-> str`. Callers (plan 04-11) must handle `None` for this connector.
- `base._is_fetch_failed` (private) is imported by name by `pboc.py`; it recognises the real `PoliteClient` `FetchFailed` (exercised here against the real client class: a `ConnectError` gives code `transport`).
- A year with no anchor on the index page (for example the current year in early January) is recorded as a `missing` failure on route `bucket`, so ingest sees one failure per run until PBOC publishes it.
- `monetary_survey` is parse-only: `fetch` never requests it (the recorded 2003 survey exists only as history). The 2025 and 2026 listings carry no survey link.
- Plan 04-14 manual override can call `parse` with route `manual` and any source key (`pboc:page:attachment` or a `pboc:<kind>:<year>` key); kind comes from the table title.

## Known Stubs

None.

## Threat Flags

None beyond the plan's threat model (T-4-33 to T-4-36 are mitigated and tested).

## Self-Check: PASSED

- FOUND: src/gli/connectors/pboc_parse.py, src/gli/connectors/pboc.py, tests/service/test_svc_pboc.py
- FOUND commits: dbdcae3, a13045b, 108acad
- `git diff --stat HEAD -- research tests/fixtures tests/fixtures_history` prints nothing; STATE.md, ROADMAP.md, DECISIONS.md and wave-2 modules untouched; nothing pushed.
