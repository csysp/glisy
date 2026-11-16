# API Coverage - GSD Phase 1 (brief phase 0) source smoke tests

> Full coverage by default. Opt-outs are explicit, reasoned decisions.
> In this research phase "INTEGRATE" means: called from the build container and recorded as a fixture with evidence. No production connector is built here (connectors are brief phase 3, GSD Phase 4). The reason column names the plan that exercises each capability.

## FRED / ALFRED (api.stlouisfed.org, fred.stlouisfed.org, alfred.stlouisfed.org)

| capability | decision | reason |
|---|---|---|
| fred-api-v2 release/observations | INTEGRATE | 01-02: all 14 series, recent and earliest windows, invalid-cursor failure shape |
| fred-api-v1 series/observations | INTEGRATE | 01-02: failure shape without key recorded; deployed-service route documented (key not usable in the URL from this container, K4) |
| fred-api-v1 other endpoints | OPT-OUT | search, categories, releases, tags, sources, release dates: not callable here (key must go in the URL, K4); release dates come from series pages and publishers |
| fredgraph.csv key-free download | INTEGRATE | 01-02: current view, vintage_date ignored, unknown-series 404 |
| alfredgraph.csv single-vintage download | INTEGRATE | 01-02: sample vintages, unit-switch vintages, traps |
| alfred series/downloaddata (vintage list, GET) | INTEGRATE | 01-02: vintage lists for all 14 series |
| alfred series/downloaddata (bulk file, POST) | INTEGRATE | 01-02: one bounded attempt only |
| fred series pages | INTEGRATE | 01-02: units, frequency, next release date for 8 series; 01-08: validation candidates with body withheld |
| fred legal and API terms pages | INTEGRATE | 01-08 |

## ECB Data Portal (data-api.ecb.europa.eu, www.ecb.europa.eu, data.ecb.europa.eu)

| capability | decision | reason |
|---|---|---|
| data (csvdata) with period and first/last-N windows | INTEGRATE | 01-03: startPeriod, endPeriod, firstNObservations, lastNObservations |
| data detail=full | INTEGRATE | 01-03: accession-month break windows |
| data detail=serieskeysonly | INTEGRATE | 01-08: FM validation candidates without values |
| data updatedAfter | INTEGRATE | 01-03 |
| data includeHistory | INTEGRATE | 01-03: tested on a revised observation |
| dataflow and datastructure | INTEGRATE | 01-03 |
| availableconstraint | INTEGRATE | 01-08: at most two FM keys, time range only |
| codelist, conceptscheme, other structure queries | OPT-OUT | not needed: the CSV carries TITLE, UNIT and UNIT_MULT; dimension order comes from datastructure |
| data in non-CSV formats | OPT-OUT | jsondata, genericdata, structurespecificdata not needed: csvdata carries the same observations and attributes; no SDMX library allowed (report) |
| statistical release calendar page | INTEGRATE | 01-03 (D-19) |
| weekly financial statement index page | INTEGRATE | 01-03 |
| disclaimer and API help pages | INTEGRATE | 01-08 |

## Bank of Japan API (www.stat-search.boj.or.jp, www.boj.or.jp)

| capability | decision | reason |
|---|---|---|
| getMetadata | INTEGRATE | 01-04: BS01, MD02, any ten-day candidate DB, default-language call |
| getDataCode (JSON and CSV) | INTEGRATE | 01-04 |
| getDataLayer | INTEGRATE | 01-04: one call |
| STARTPOSITION and NEXTPOSITION paging | OPT-OUT | not needed yet: bounded windows stay far below the 60,000-point limit; full-history paging belongs to brief phase 1 and 3 |
| API manual, notice PDF, launch notice, release calendars | INTEGRATE | 01-04 and 01-08 |

## PBOC (www.pbc.gov.cn)

| capability | decision | reason |
|---|---|---|
| Chinese-site index and year-bucket pages (link discovery) | INTEGRATE | 01-05 |
| Balance Sheet of Monetary Authority table (htm) | INTEGRATE | 01-05: 2026 and 2025 |
| Money Supply table (htm) | INTEGRATE | 01-05: 2026 and 2025 |
| English-site data pages | INTEGRATE | 01-05: recorded separately (stale check) |
| Financial statistics report list and latest report page | INTEGRATE | 01-05: release dates |
| xlsx and pdf twins of the tables | OPT-OUT | not needed: the htm twin parses with the standard library; xlsx would add a dependency |
| other PBOC tables | OPT-OUT | official reserves, depository corporations survey, exchange rate: not GLI inputs |
| site terms search | INTEGRATE | 01-08 |

## BIS (stats.bis.org, data.bis.org)

| capability | decision | reason |
|---|---|---|
| SDMX v2 data (format=csv) for WS_CBTA | INTEGRATE | 01-05 |
| dataflow and datastructure for WS_CBTA | INTEGRATE | 01-05 |
| other BIS datasets | OPT-OUT | not GLI inputs |
| data.bis.org legal page | INTEGRATE | 01-08 |
| www.bis.org general terms | OPT-OUT | host not allowed by the network policy; recorded as not reviewed |

## Treasury Fiscal Data (api.fiscaldata.treasury.gov, fiscaldata.treasury.gov)

| capability | decision | reason |
|---|---|---|
| dts/operating_cash_balance with sort, filter, page size, fields | INTEGRATE | 01-06 |
| other Daily Treasury Statement tables and other datasets | OPT-OUT | not GLI inputs |
| documentation and terms pages | INTEGRATE | 01-08 (host approved by the owner) |

## NY Fed markets API (markets.newyorkfed.org, www.newyorkfed.org)

| capability | decision | reason |
|---|---|---|
| rp/reverserepo results (last N) and propositions search | INTEGRATE | 01-06 |
| other markets endpoints | OPT-OUT | repo, SOMA, rates, securities lending: not GLI inputs; the report's ON RRP fallback is the reverse repo endpoint only |
| terms of use page | INTEGRATE | 01-08 (host approved by the owner) |

## Federal Reserve Board (www.federalreserve.gov)

| capability | decision | reason |
|---|---|---|
| H.4.1, H.6, H.10 current release pages | INTEGRATE | 01-06 |
| Data Download Program Choose and Output pages | INTEGRATE | 01-06: one Output request per release; retirement dates recorded |
| disclaimer page | INTEGRATE | 01-08 |

## DBnomics (api.db.nomics.world)

| capability | decision | reason |
|---|---|---|
| series endpoint | INTEGRATE | 01-06: ECB M2 mirror and up to two candidate datasets |
| search endpoint | INTEGRATE | 01-06 (Asian M2 candidates) and 01-08 (validation candidates) |
| providers and datasets listing endpoints | OPT-OUT | not needed: search returns provider and dataset codes |

## ICE (www.ice.com)

| capability | decision | reason |
|---|---|---|
| rulebook PDF | INTEGRATE | 01-06: exactly one request |
| product page and website terms page | INTEGRATE | 01-08: one request each |
| market data or index values | OPT-OUT | explicitly out of scope: the synthetic dollar index is computed from Fed H.10 rates (D8); ICE website terms restrict automated tools |

## PyPI (pypi.org)

| capability | decision | reason |
|---|---|---|
| project JSON (mcp, httpx, httpx2, akshare 1.20.65) | INTEGRATE | 01-05 and 01-06 |
| package install | OPT-OUT | only httpx, httpx2 and pytest are installed (01-01); akshare is read, never installed |
