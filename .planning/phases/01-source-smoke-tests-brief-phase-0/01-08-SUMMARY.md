---
phase: 01-source-smoke-tests-brief-phase-0
plan: 08
subsystem: research-terms-of-use
tags: [research, terms-of-use, licensing, stop-condition]
status: stopped-at-stop-condition
requires: ["01-01"]
provides:
  - "FRED legal page fixture and verbatim quotes (K14 clauses and the newly found storing/caching clauses)"
  - "research/phase0/probe_terms.py helpers (page_text, elide_trademarks, quote_with) for the remaining publishers"
affects: [G1 gate, docs/SOURCES.md, FRED route decision]
tech-stack:
  added: []
  patterns: ["quote-in-fixture verification: every stored quote must occur in the normalised text of a cited fixture"]
key-files:
  created:
    - research/phase0/probe_terms.py
    - research/phase0/tests/test_terms_evidence.py
    - research/phase0/evidence/terms.jsonl
    - research/phase0/scrub_allowlist.d/terms.txt
    - tests/fixtures/terms/fred_legal.html
    - tests/fixtures/terms/fred_legal.meta.json
  modified: []
key-decisions:
  - "Stopped after Task 1 (tracer) under the plan's stop rule: a FRED term not covered by K14 appears to forbid storing FRED content, including fixtures in a private repository (D-14, D-17). Tasks 2 and 3 were NOT run."
requirements-completed: []
duration: 25 min
completed: 2026-11-17
actuals:
  tokens: 14000
  tasks: 1
  commits: 1
plan_head_before: e7962e1ae00ed86a5d05c0f53ff2745b39e12fa6
plan_head_after: 6f58cdd3a00614e4cba362379952becb25757f7c
commits: 1
---

# Phase 1 Plan 08: Terms of use and validation targets Summary

**Plan stopped after the tracer: the FRED legal page contains storing/caching prohibitions, separate from the two K14 clauses the owner accepted, that appear to forbid keeping FRED content in a store or in private fixtures. Tasks 2 and 3 are not done and the owner must decide before they continue.**

## What was run

- Network confirmation: one request to `https://fred.stlouisfed.org/legal/` answered HTTP 200 (this session's allowlist now works).
- Task 1 (tracer): `uv run --group research python -I research/phase0/probe_terms.py --part tracer` fetched `https://fred.stlouisfed.org/legal/` (HTTP 200, `text/html`), stored `tests/fixtures/terms/fred_legal.html` plus sidecar, and wrote the `fred` terms record.
- Gate: `pytest research/phase0/tests/test_terms_evidence.py research/phase0/tests/test_fixtures_integrity.py research/phase0/tests/test_naming.py -q --families=terms` gave 16 passed; `scrub_check.py --families=terms` gave 0 hits (1 allowlisted publisher-authored Google sign-in client id, same id and precedent as the fred and alfred families). Task 1 acceptance greps passed (fixture non-empty; K14 AI clause count 1; `"kind": "terms"` count 1).
- Not run: Task 2 (terms for FRED API page, ECB, BOJ, PBOC, BIS, Treasury, NY Fed, Federal Reserve Board, ICE, DBnomics) and Task 3 (validation-target candidates). No request was made to any host other than fred.stlouisfed.org. No ICE request was made.

## STOP CONDITION found (owner decision needed, raise at G1 or earlier)

Source: `https://fred.stlouisfed.org/legal/`, fixture `tests/fixtures/terms/fred_legal.html` (sha256 in `tests/fixtures/terms/fred_legal.meta.json`), under "Full FRED Services Terms of Use".

K14 (already decided by the owner, quoted verbatim, flagged for G1, not a stop):
- Services: "Use the FRED Services or FRED Content in connection with the development or training of any software program or system or machine learning, including, but not limited to, large language models, deep learning, generative artificial intelligence, or any other program or process commonly known as artificial intelligence."
- "Except as expressly provided in these Terms of Use, FRED Content may not be modified, duplicated, copied, distributed, framed, reproduced, rebranded, republished, uploaded, downloaded, scraped, displayed, posted, transmitted on any Internet, Intranet or Extranet site, nor may the FRED Content be incorporated in any other database or compilation or sold in any form or by any means, in whole or in part, without the Bank's prior written permission, except that ..."
- The same AI clause is repeated for the API as prohibition (k) of "Prohibitions for FRED API".

NEW, not covered by K14 (this is the stop trigger):
- "Prohibitions for FRED Services and FRED Content", item (p), under "You may not, without the Bank's prior written consent": "Store, cache, or archive any portion of the FRED Services or FRED Content; provide any stored, cached, or archived portion of the FRED Services or FRED Content to any third party; or incorporate any FRED Content in any database, compilation, archive, cache, or other medium."
- "Prohibitions for FRED API", item (l), under "You may not": "Use the FRED API in connection with storing, caching, or archiving any portion of the FRED Services or FRED Content; providing any stored, cached, or archived portion of the FRED Services or FRED Content to any third party; or incorporating any FRED Content in any database, compilation, archive, cache, or other medium."

Why this is a stop under the plan (D-14, D-17): these clauses appear to forbid keeping FRED content in the stored fixtures of this phase and, more importantly, the service's append-only vintage store (D9) for FRED data. They say "without the Bank's prior written consent" only in the lead-in of the Services list. The General License on the same page does allow downloading "a copy of any portion of the FRED Content ... solely for your personal, non-commercial use", and the FAQ says personal, non-commercial use of data, including "Make a sweet app using our FRED through our free API", is fine; these pull the other way, so the reading is for the owner, not for this plan. Other relevant quotes (all recorded in `research/phase0/evidence/terms.jsonl`, record `fred`): "Don't do any data mining, scraping or extraction of FRED data."; prohibited "data mining, mirroring, robots, scraping, or similar data-gathering or extraction methods that are disruptive, or adversely impacts the stability, performance, or availability of the FRED Services"; "Use scripts, spiders, scrapers, bots ... to access or collect information from the FRED Services in any manner that is excessive, disruptive, or adversely impacts ..." (the automated-access clauses are limited to disruptive or excessive use, which a polite single-run job is not on its face).

Also on the page, relevant to the owner's reading (not a separate stop): the page now carries "Additional Terms of Use for the FRED MCP Connector", so FRED itself offers an MCP connector through third-party AI platforms.

The `fred` record has `private_repo_fixtures: "appears forbidden"` (basis: the (p) quote) and `flag: "stop"`; its `note` keeps the K14 items as `raise_at_g1` and states the new clause separately.

Already-stored FRED and ALFRED fixtures from plans 01-02 and 01-03 are covered by the same question; this plan did not touch them.

Options the owner may weigh (not decided here): keep FRED as designed and accept the storing clause risk in writing alongside K14; ask the St. Louis Fed for written consent to store (the clause itself names the Bank's prior written consent); switch the US inputs to the primary-publisher routes already smoke-tested as fallbacks (Federal Reserve Board, Treasury, NY Fed) and keep FRED/ALFRED out of the store; limit FRED to ALFRED back-tests without keeping fixtures.

## Deviations from Plan

**1. [Stop rule] Plan stopped after Task 1.** Found during: Task 1. Issue: new FRED storing/caching clauses described above. Fix: none attempted; recorded verbatim, flagged `stop`, reported. Files: `research/phase0/evidence/terms.jsonl`, `tests/fixtures/terms/fred_legal.html`. Commit: 6f58cdd.

**2. [Rule 3 - Blocker] Scrub check hit on the FRED legal fixture.** The page's own JavaScript config carries the public Google sign-in client id that the fred and alfred families already allowlist. Added one line to `research/phase0/scrub_allowlist.d/terms.txt` (this plan's family file) with path, pattern, SHA-256 and reason. No sidecar or evidence field was allowlisted. Commit: 6f58cdd.

**Total deviations:** 2. **Impact:** Tasks 2 and 3 are unfinished; the phase's terms review is incomplete for all publishers except FRED.

## Not verified / still open

- Terms of the ECB, BOJ, PBOC, BIS, Treasury Fiscal Data, NY Fed, Federal Reserve Board, ICE and DBnomics were not fetched in this plan (Task 2 not run). The earlier RESEARCH terms table remains the only record for them.
- Validation-target candidates (Task 3) were not recorded; `tests/fixtures/validation/`, `evidence/validation.jsonl` and `test_no_returns_data.py` do not exist. No returns or price data was touched.
- Because the project note says `www.bis.org` is now allowed while the plan text calls it denied, the BIS general-terms page can be tried on resumption.

## Next step

Owner decides how to handle the FRED storing/caching clauses. After that, a continuation run can execute Task 2 and Task 3 unchanged (the probe already has `page_text`, `elide_trademarks`, `quote_with`, `get_page` with redirect following, and a `_terms_record` helper; `part_terms` and `part_validation` are stubs raising `NotImplementedError`).

## Known Stubs

`part_terms()` and `part_validation()` in `research/phase0/probe_terms.py` raise `NotImplementedError` by design until Tasks 2 and 3 are run.

## Self-Check: PASSED

- `research/phase0/probe_terms.py`, `research/phase0/tests/test_terms_evidence.py`, `research/phase0/evidence/terms.jsonl`, `research/phase0/scrub_allowlist.d/terms.txt`, `tests/fixtures/terms/fred_legal.html` and `.meta.json`: present.
- Commit 6f58cdd is an ancestor of HEAD.
- Gate for the part that was run (Task 1): passed as listed above. The plan-level verification (`--families=terms,validation`) cannot pass because the validation family does not exist; it was not run.
