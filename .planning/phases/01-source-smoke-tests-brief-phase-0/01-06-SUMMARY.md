---
phase: 01-source-smoke-tests-brief-phase-0
plan: 06
subsystem: research-fallbacks
tags: [research, fallbacks, treasury, nyfed, federal-reserve, dbnomics, ice, pypi, smoke-test]

requires:
  - phase: 01-source-smoke-tests-brief-phase-0
    provides: "Plan 01-01 Recorder, load_evidence, scrub_check.py, --families scoping, integrity and parity tests"
provides:
  - "Treasury Fiscal Data operating cash balance (TGA) recorded with units, holiday behaviour, failure shape and httpx/httpx2 parity"
  - "NY Fed reverse repo (ON RRP) recorded with unit (dollars), holiday behaviour, history start and failure shape"
  - "DBnomics euro area M2 mirror, provider terms URL, and Japan/China M2 candidates (candidates only)"
  - "Federal Reserve H.4.1, H.6, H.10 release pages and the Data Download Program (DDP): packages, content check, retirement dates from the Fed's own text"
  - "ICE rulebook PDF fetched once; synthetic dollar index constant and six weights read from it"
  - "Current PyPI versions of mcp, httpx and httpx2"
affects: [01-07, 01-08, 01-09, 01-10]

actuals:
  tokens: 40000
  tasks: 3
  commits: 4
plan_head_before: ce6a2120324ee7ce8c797766107db2c4658af0ae
plan_head_after: 74f1367ec8130168aacf84687547e84bcb33a85c

tech-stack:
  added: []
  patterns:
    - "Numbers parsed with parse_int=str / parse_float=str so a fact's value_as_published is the publisher's text, not a re-rendered float"
    - "One request per rate-limited or terms-restricted resource enforced in code (ICE: skip if a call record and fixture exist; DDP package: reuse the stored fixture or the recorded not_run)"
    - "Archives (DDP zips) are opened in memory only; nothing is extracted to disk"

key-files:
  created:
    - research/phase0/probe_fallbacks.py
    - research/phase0/tests/test_fallbacks_evidence.py
    - research/phase0/evidence/treasury.jsonl
    - research/phase0/evidence/nyfed.jsonl
    - research/phase0/evidence/dbnomics.jsonl
    - research/phase0/evidence/fed.jsonl
    - research/phase0/evidence/ice.jsonl
    - research/phase0/evidence/pypi.jsonl
    - research/phase0/scrub_allowlist.d/fed.txt
    - research/phase0/scrub_allowlist.d/pypi.txt
    - tests/fixtures/treasury/
    - tests/fixtures/nyfed/
    - tests/fixtures/dbnomics/
    - tests/fixtures/fed/
    - tests/fixtures/ice/
    - tests/fixtures/pypi/
  modified: []

key-decisions:
  - "Fed DDP packages are SDMX-ML inside a zip and are the only machine-readable direct Fed feed seen; the H.6 and H.10 packages were fetched and matched value for value, the H.4.1 package is over the 5 MB cap and was not stored"
  - "Per-family scrub allowlists cover only publisher-printed 32-character hex digests (PyPI md5 fields, DDP series hashes); each entry was generated after checking the bytes and the preceding context"

patterns-established:
  - "A parity difference is explained from evidence, not waved through: the H.4.1 body hash difference is a per-request Cloudflare token (see Parity)"

requirements-completed: []

coverage:
  - id: D1
    description: "Treasury operating cash balance (TGA) fallback called with bounded windows; units as published, Veterans Day behaviour and a failure shape recorded"
    verification:
      - kind: unit
        ref: "uv run --group research pytest research/phase0/tests/test_fallbacks_evidence.py research/phase0/tests/test_fixtures_integrity.py research/phase0/tests/test_parity.py -q --families=treasury,nyfed,dbnomics,fed,ice,pypi (23 passed)"
        status: pass
    human_judgment: false
  - id: D2
    description: "NY Fed reverse repo and DBnomics euro area M2 fallbacks called; units, holiday behaviour, history start and failure shapes recorded"
    verification:
      - kind: unit
        ref: "same scoped gate (23 passed)"
        status: pass
    human_judgment: false
  - id: D3
    description: "Federal Reserve direct routes exercised (release pages, one DDP request per release) and retirement dates recorded from the Fed's text"
    verification:
      - kind: unit
        ref: "research/phase0/tests/test_fallbacks_evidence.py::test_fed_ddp_notice_and_retirement_dates_come_from_the_fed_text"
        status: pass
    human_judgment: false
  - id: D4
    description: "ICE rulebook requested exactly once; constant and six weights recorded with page and reading method"
    verification:
      - kind: unit
        ref: "research/phase0/tests/test_fallbacks_evidence.py::test_ice_was_requested_exactly_once_and_never_repeated and ::test_synthetic_dollar_index_weights_sum_to_one_and_agree_with_the_pdf_text"
        status: pass
    human_judgment: true
    rationale: "The constant 50.14348112 exists only in the formula image and was read by viewing the rendered page; the offline test cannot re-read it. The owner should confirm it against the ICE document at G1"
  - id: D5
    description: "Japan and China M2 DBnomics candidates and current PyPI versions recorded for the owner (G1 decisions)"
    verification:
      - kind: unit
        ref: "research/phase0/tests/test_fallbacks_evidence.py::test_dbnomics_candidates_are_marked_candidates_only and ::test_pypi_versions_occur_in_their_fixtures"
        status: pass
    human_judgment: true
    rationale: "Whether any candidate is acceptable, and the httpx vs httpx2 choice, are the owner's decisions"

duration: 15min
completed: 2026-11-17
status: complete
---

# Phase 1 Plan 06: Fallbacks, Federal Reserve direct routes, ICE constant, PyPI Summary

**Every named fallback for the US inputs and euro area M2 was called and recorded with its published units; the Fed's DDP still serves H.6 and H.10 as SDMX zips (retiring 2027-03-31 / 2027-07-01); the synthetic dollar index constant and weights were read from the one ICE request; Japan M2 has no DBnomics candidate.**

## Performance

- **Duration:** about 15 min (first command about 13:50Z, SUMMARY about 14:06Z)
- **Tasks:** 3 (1 tracer, 2 auto), 4 commits
- **Files:** 64 changed against the base (probe, test file, 6 evidence files, 2 allowlists, 54 fixture and sidecar files)
- **Gate:** 23 tests passed in `test_fallbacks_evidence.py` + `test_fixtures_integrity.py` + `test_parity.py` with `--families=treasury,nyfed,dbnomics,fed,ice,pypi`; `test_naming.py` 3 passed; scoped scrub check 60 files, 0 hits (exit 0). The whole suite and the unscoped scrub check were not run (same-wave isolation; they belong to the 01-09 wave join).

## What was observed (all from this container, 2026-11-17)

### Treasury Fiscal Data (`api.fiscaldata.treasury.gov`)
- Units: `dataFormats` prints `"$1,000,000"` for both balance fields (USD millions); every value is a JSON string and `close_today_bal` is the string `"null"` on TGA rows. For both the TGA Opening and Closing Balance rows the number sits in `open_today_bal`.
- Latest (record_date 2026-11-13): opening `933127`, closing `924618`.
- Window 2026-11-09 to 11-13: record_dates 09, 10, 12, 13; **no 2026-11-11** (Veterans Day, a Wednesday). Opening/closing as strings: 09 910313/922633, 10 922633/912134, 12 912134/933127, 13 933127/924618. So FRED `WDTGAL` for Wednesday 11-11 (912,134) equals the closing of 11-10 and the opening of 11-12.
- Earliest record: 2005-10-03 (sorted ascending). Failure shape: `?fields=no_such_field` returns HTTP 404, `text/plain`, body `Not Found` (9 bytes).

### NY Fed markets API (`markets.newyorkfed.org`)
- Newest operation 2026-11-16, `totalAmtAccepted` 182000000, Overnight. Amounts are **dollars** (FRED `RRPONTSYD` is in billions: divisor 1e9).
- Window 11-09 to 11-13: operations on 09, 10, 12, 13 only (252000000, 152000000, 250000000, 325000000); none on 2026-11-11.
- February 2003 returns exactly one operation, 2003-02-07 (2500000000): the API history reaches back as far as FRED's start. Bad date (month 13) returns HTTP 400 with an empty body.

### DBnomics (`api.db.nomics.world`)
- Euro area M2 mirror `ECB/BSI/M.U2.N.V.M20.X.1.U2.2300.Z01.E`: last period 2026-09, value `16505676.056411391`; provider `terms_of_use` is the ECB disclaimer URL; `indexed_at` 2026-11-11T07:16:06.324Z. Unknown series returns HTTP 404 JSON with a message.
- **Japan M2: no candidate.** The plan's query returned only ECB `RTD`; one extra query ("Bank of Japan money stock") returned four Eurostat financial-accounts datasets. No BOJ, PBOC or IMF provider came back.
- **China M2: one candidate**, provider NBS (National Bureau of Statistics), dataset `M_A0D01` "Money Supply", monthly series `A0D0101` "Money and Quasi-Money (M2) Supply, period-end" (also dataset `A_A0L03`). The search result shows that NBS data was indexed on 2026-03-22, so the mirror looked stale (the series' last period was not read; `observations=0`). Candidate only, not substituted.

### Federal Reserve (`www.federalreserve.gov`)
- H.4.1 table 5 "Consolidated Statement of Condition of All Federal Reserve Banks", "Millions of dollars": Total assets, Wednesday Nov 11, 2026 = `6,758,867` (release date November 12, 2026).
- H.6 current default page: Release Date October 27, 2026; table 1 (billions of dollars) latest month Sept. 2026, M2 not seasonally adjusted `23,339.6`. `h6.htm` under `/current/` is a stale 2013 page (release date October 17, 2013).
- H.10 weekly, Release Date November 16, 2026, columns Nov. 9 to Nov. 13 (Nov. 11 is `ND`). Latest values: EURO `1.1034` (asterisk row: US dollars per euro), JAPAN YEN `159.9300`, UNITED KINGDOM POUND `1.3212` (asterisk), CANADA `1.4256`, SWEDEN KRONA `10.0750`, SWITZERLAND FRANC `0.8389`, CHINA YUAN `6.6710`. Unasterisked rows are units per US dollar, as the page's own line says.
- **DDP retirement (RESEARCH open question 7):** the H.4.1 page notice says that "during the week of November 9" Build Your Package is removed "in preparation for the eventual retirement of the DDP", with no retirement date. Each DDP Choose page says the preformatted data package option is removed on **March 31, 2027** and the DDP page removed on **July 1, 2027**; the same dates are in the `<message:Source>` header of the H.6 package.
- **DDP packages:** `Output.aspx?rel=H6&filetype=zip` answered 200, 1,419,790 bytes, SDMX-ML in a zip; series `M2_N.M` (ADJUSTED NSA) holds `23339.6` for 2026-09-30, matching the page. `rel=H10` answered 200, 2,088,268 bytes; all seven currency series hold the Nov 13 value from the page and `ND`/`-9999` on Nov 11. `rel=H41` exceeded the 5 MB cap, so it was recorded as `not_run` and nothing was stored: the H.4.1 machine feed is confirmed to exist but its content was not checked.

### ICE rulebook
- One request, HTTP 200, 184,427 bytes. Rule 15.01 on PDF page 2 (printed label 15-2). Weights are in the pdftotext output and the rendered image and agree: euro .576, yen .136, sterling .119, Canadian dollar .091, krona .042, franc .036 (sum 1.000). The constant **50.14348112** is part of the formula image only (`pdftotext` does not extract it); it was read by viewing the page rendered with `pdftoppm -f 2 -l 2 -r 150 -png`. Quote convention as printed: "all exchange rates expressed in European terms, i.e., units of Foreign Currency per U.S. dollar". The formula is the constant times the product over the six currencies of (Spot Rate i) raised to (currency weight i). The rendered image was not committed.

### PyPI (metadata only, nothing installed)
- `mcp` 2.3.0 (uploaded 2026-10-02, requires Python >=3.10, repository github.com/modelcontextprotocol/python-sdk); `httpx` 0.28.1 (uploaded 2024-12-06, >=3.8, github.com/encode/httpx); `httpx2` 2.16.2 (uploaded 2026-11-16, >=3.11, github.com/pydantic/httpx2). These agree with the pins in the lock file.

### Parity (httpx 0.28.1 vs httpx2 2.16.2)
- Match on status, body hash and compared headers for `ocb_recent`, `ocb_holiday_window` (Treasury), `rrp_last2` (NY Fed) and `ecb_m2_mirror` (DBnomics).
- `h41_current` (Fed): same status, same length, same headers, **different body hash**. Two plain requests to the same page with one client (curl, scratch copies, not stored) were also equal in size and differed at exactly one place, a per-request value in an inline Cloudflare script (`__CF$cv$params`). The difference is a per-request token, not a client difference; recorded as fact `fed_h41_parity_difference_explained`.
- ICE and PyPI have no parity record by design (D-09 exemption in `test_parity.py`).

## Task Commits

1. **Task 1 (tracer): Treasury operating cash balance with parity and TGA facts** - `a2228ee` (feat)
2. **Task 2: Treasury windows, NY Fed reverse repo, DBnomics mirror, Asian M2 candidates** - `79ad452` (feat)
3. **Task 3: Fed direct routes, ICE rulebook constant, PyPI versions** - `8c66eb3` (feat)
4. **H.4.1 parity difference explained** - `74f1367` (docs)

The tracer gate was satisfied by its own scoped verify (11 passed, scrub 0 hits) before Task 2 started; Task 2 and Task 3 re-ran it as part of wider scoped gates.

## Deviations from Plan

### Auto-fixed / judgement calls

**1. [Rule 2 - Missing critical] Extra DBnomics requests for the Asian M2 candidates**
- **Found during:** Task 2
- **Issue:** the plan's two searches returned no BOJ/PBOC/IMF provider, so the specified follow-up never ran and Japan had no information at all; China's only hit was NBS.
- **Fix:** added one Japan query ("Bank of Japan money stock") and one list-page fetch for the NBS dataset `M_A0D01`. Both are recorded as candidates only. 
- **Files:** `research/phase0/probe_fallbacks.py`; fixtures `search_japan_m2_boj`, `cand_china_nbs`
- **Commit:** `79ad452`

**2. [Rule 1 - Bug] JSON-escaped slashes broke a fact's byte-for-byte value**
- **Found during:** Task 2 scoped gate
- **Issue:** `dbnomics_provider_terms` quoted the terms URL with plain slashes, but the fixture text escapes every slash, so `test_facts_quote_a_value_that_is_in_the_fixture` failed.
- **Fix:** `value_as_published` now holds the escaped form as it appears in the bytes; the plain URL is kept in `terms_of_use`.
- **Commit:** `79ad452`

**3. [Rule 3 - Blocking] 707 scrub hits on publisher digests**
- **Found during:** Task 3 scoped scrub check
- **Issue:** the PyPI JSON bodies (md5 file digests) and the DDP Choose pages (series hashes) contain 32-character hex strings that match `token32`.
- **Fix:** per-family allowlists `scrub_allowlist.d/pypi.txt` (339 entries) and `fed.txt` (17 entries), generated by a scratch script that accepted only 32-hex bytes preceded by `"md5":"`, `"md5_digest":"` or `&amp;series=` and refused everything else (0 refused). No allowlist was needed or created for treasury, nyfed, dbnomics or ice, although the plan's frontmatter lists them. No sidecar or evidence hit was allowlisted.
- **Commit:** `8c66eb3`

**4. [Judgement] DDP package extension and re-record**
- The plan says "ext from the content type"; the extension is taken from the link's `filetype=` parameter (`zip`), known before the request. The first run stored them as `.bin`; I deleted those two untracked files and re-recorded them as `.zip`, so H6 and H10 received two Output.aspx requests each and H41 one (the `not_run` record stops any repeat). Later re-runs reuse the stored fixture and send no request.

### Request-count disclosure

Re-runs of the `markets` (3 runs), `fed` (4 runs) and `pypi` (2 runs) parts repeated the small windows, release pages and Choose pages; H.4.1 was therefore fetched with both clients on each `fed` run. For the exploration of page structure I made five extra plain requests to `www.federalreserve.gov` (the three release pages, then two H.4.1 copies for the parity check), kept in the scratch directory and not committed. ICE received exactly one request (one `call` record, no parity, `max_attempts=1`).

**Total deviations:** 4 (1 Rule 2, 1 Rule 1, 1 Rule 3, 1 judgement). **Impact:** none on scope; the plan's must-haves are all covered.

## Authentication Gates

None. All hosts answered without keys and no `HostDenied` occurred.

## Issues Encountered

- `ddp_output_h41` is over the 5 MB cap, so the H.4.1 DDP content was not verified (recorded as `ResponseTooLarge`/`not_run`, as the plan accepts).
- The per-plan commit ledger file could not be written by the standard helper in this worktree; it was written directly under the worktree's git directory, so `plan_head_before` is the asserted base `ce6a2120...` and `commits: 4` is measured with `git rev-list --count` from it.

## Points for the owner at G1

- The constant 50.14348112 was read visually from a rendered page; please confirm it against the ICE document. ICE's website terms restrict automated tools; one request was made and ICE must stay out of any loop or canary (plan 01-08 quotes the clause).
- Fed direct routes: the DDP preformatted packages end 2027-03-31 and the DDP page goes 2027-07-01 (Fed text). After that, "Fed direct" for H.4.1, H.6 and H.10 means the release pages (HTML tables) only; the H.4.1 package was not checkable here.
- Japan M2 has no DBnomics fallback; China M2 has one NBS candidate that looked stale on its index date.
- httpx 0.28.1 was last uploaded 2024-12-06; httpx2 2.16.2 was uploaded the day before this run (2026-11-16); `mcp` 2.3.0 is current.

## Known Stubs

None. No placeholder values, empty data sources or TODO markers in files created by this plan. Zero-byte `fail_bad_date.json` (NY Fed 400) is a recorded failure body, not a stub.

## Threat Flags

None. The plan's threat register (T-1-17 ICE terms, T-1-18 DDP size, T-1-19 PDF rendering, T-1-SC) is covered: ICE single request enforced in code and by `test_ice_was_requested_exactly_once_and_never_repeated`; DDP zips opened in memory only and capped at 5 MB; pdftotext/pdftoppm wrote to a scratch directory and the PNG was not committed; no package was installed.

## Self-Check: PASSED

- All 13 spot-checked created files exist (probe, test file, six evidence files, two allowlists, ICE PDF, two DDP zips).
- Commits `a2228ee`, `79ad452`, `8c66eb3`, `74f1367` are ancestors of HEAD; `git rev-list --count` from the base reports 4.
- Task acceptance criteria re-run: fed page fixtures non-empty; ICE `call` records 1; `synthetic_dollar_index_constants` 1; `fed_ddp_notice` 1; PyPI sidecars 3; treasury `treasury_tga_opening_latest` 1 and parity 1 (tracer); nyfed `nyfed_rrp_latest` and DBnomics `dbnomics_candidates_` counts satisfy the thresholds (counts include re-run records).
- Plan-level verification: scoped pytest (23 passed) and scoped scrub check (exit 0, 0 hits) pass. The unscoped suite and scrub check were deliberately not run.
