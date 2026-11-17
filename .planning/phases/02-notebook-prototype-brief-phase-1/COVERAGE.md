# API Coverage - GSD Phase 2 (brief phase 1) notebook prototype

> Full coverage by default. Opt-outs are explicit, reasoned decisions.
> In this research phase "INTEGRATE" means: called from the build container through the Phase 0 recorder (one client, `parity=False`, 2 s per host, request cap 300 for the phase, D-12) and recorded under `tests/fixtures_history/` (D-23, K39). No production connector is built here (connectors are brief phase 3, GSD Phase 4, RD-1). The reason column names the plan that exercises each capability. Capabilities already exercised and recorded in GSD Phase 1 are not repeated; see `.planning/phases/01-source-smoke-tests-brief-phase-0/COVERAGE.md`.
> The detector fired on the word "API" in the plans (the phase pulls history from publisher APIs). This matrix is the decided subtraction record for those integrations.

## FRED (fred.stlouisfed.org)

| capability | decision | reason |
|---|---|---|
| fredgraph.csv key-free full-history download | INTEGRATE | 02-01 (WALCL tracer) and 02-02 (WDTGAL, M2NS, seven H.10 rates, DTWEXBGS); one request per series, current vintage (D-13) |
| series page (copyright tag) | INTEGRATE | 02-02: DTWEXBGS only, to evidence its public-domain tag before the optional D-10 variant is committed (D-02, K37) |
| fredgraph.csv for RRPONTSYD, ECBASSETSW, JPNASSETS | OPT-OUT | explicitly out of scope: copyright-tagged mirrors replaced by NY Fed, ECB and BOJ values (K37, D-02) |
| FRED API v1 and v2 | OPT-OUT | not needed: the key-free route returns full history; the key is never used in this phase (K15, orchestrator note 11) |
| ALFRED vintage downloads | OPT-OUT | explicitly out of scope: history is current vintage; the vintage backfill is RD-4 in GSD Phase 4 (D-13) |

## NY Fed markets API (markets.newyorkfed.org)

| capability | decision | reason |
|---|---|---|
| rp/results/search.json with startDate and endDate | INTEGRATE | 02-02: full history 2003 onward in one request (max_bytes raised to 10 MB), filtered client-side to Reverse Repo and Overnight; Wednesday stocks built per D-24 |
| rp/reverserepo/propositions/search.json | OPT-OUT | not needed: it adds term operations to the overnight facility and lacks term and maturityDate (RESEARCH 1.2) |
| other markets endpoints | OPT-OUT | repo, SOMA, rates, securities lending: not GLI inputs |

## ECB Data Portal (data-api.ecb.europa.eu)

| capability | decision | reason |
|---|---|---|
| data, csvdata, startPeriod (ILM weekly Eurosystem assets) | INTEGRATE | 02-02: one request from 2002-W01 |
| data, csvdata, startPeriod (BSI monthly euro area M2) | INTEGRATE | 02-02: one request from 2002-01 |
| data, csvdata, detail=dataonly (EXR daily reference rates for six currencies) | INTEGRATE | 02-02: one request from 2013-12 for the flash and nowcast cases and the mode-error diagnostic (D-17, D-18) |
| updatedAfter, includeHistory, structure queries | OPT-OUT | not needed: full history at current vintage in one request each; exercised in GSD Phase 1 |

## Bank of Japan API (www.stat-search.boj.or.jp)

| capability | decision | reason |
|---|---|---|
| getDataCode (CSV, lang=en) with startDate and endDate | INTEGRATE | 02-02: BS01 MABJMTA from 2002-12, MD02 MAM1NAM2M2MO from 2003-01, MD02 MAMS3ANM2C for 2003-01 to 2003-03 (D-26) |
| STARTPOSITION and NEXTPOSITION paging | OPT-OUT | not needed: 286 points per series come back whole; the loader fails closed if NEXTPOSITION is ever non-empty (02-02) |
| getMetadata, getDataLayer | OPT-OUT | not needed: codes were discovered in GSD Phase 1 |

## PBOC (www.pbc.gov.cn, Chinese-site statistics pages; not an API)

| capability | decision | reason |
|---|---|---|
| year list, year bucket and money-and-banking listing pages (link discovery) | INTEGRATE | 02-03: every year 2002 onward, links followed only from index, year and listing pages (D-06) |
| Balance Sheet of Monetary Authority table (htm), every year | INTEGRATE | 02-03: dead links recorded as missing (D-06, D-25) |
| Money Supply table (htm) and the 2003 monetary survey | INTEGRATE | 02-03: every year 2002 onward (D-06, D-08) |
| xlsx and pdf twins, other PBOC tables | OPT-OUT | not needed: the htm twin parses with the standard library; other tables are not GLI inputs |
| English-site pages | OPT-OUT | not needed: stale against the Chinese site (K20) |

## BIS (stats.bis.org)

| capability | decision | reason |
|---|---|---|
| SDMX v2 data (format=csv) for WS_CBTA M.CN.B.XDC.CNY.N | INTEGRATE | 02-03: full history in one request; backfill and audit source for China total assets (D-25) |
| other BIS datasets and structure queries | OPT-OUT | not GLI inputs; structure exercised in GSD Phase 1 |

## PyPI (pypi.org)

| capability | decision | reason |
|---|---|---|
| package install of the six research packages | INTEGRATE | 02-01: pandas 3.1.1, numpy 2.5.5, matplotlib 3.11.2, nbformat 5.11.1, nbclient 0.11.0, ipykernel 7.4.0 via `uv add --group research` with exact pins and a lock-diff test (D-31) |
| any other package (scipy, statsmodels, jupyter metapackage) | OPT-OUT | explicitly out of scope in this phase (D-21, D-31) |
