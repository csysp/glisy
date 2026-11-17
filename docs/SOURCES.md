# Sources (brief phase 0 smoke tests)

Exit-test document of brief phase 0 (GSD Phase 1). Every unverified item of the design report is marked `confirmed`, `replaced` or `not run`, each with a fixture behind it. Written from calls made on 2026-11-17 from the build container.

## Summary for gate G1

(Written last, in Task 2.)

### China machine source

(Written last, in Task 2.)

## How to read this document

- **Evidence rule (brief section 10, D-03).** A row is `confirmed` only when a stored fixture shows it. Reasoning is never evidence. A row with no fixture behind it is not confirmed.
- **Status words.** `confirmed`: the call was made and the fixture shows the stated fact. `replaced`: the report's lead was wrong or superseded; the row says what replaces it and cites its evidence. `not run`: not exercised in this phase, with the reason and the closing phase, or "host not allowed", or the owner decision that settles it.
- **Fixtures.** Each fixture is the decoded response body (`tests/fixtures/<family>/<name>.<ext>`) with a JSON sidecar (`<name>.meta.json`) beside it holding the URL with secrets removed, HTTP status, UTC fetch time and SHA-256. The call log at the end of this document is generated from the sidecars.
- **Phase numbers** in this document are the brief's (K11): brief phase 0 is GSD Phase 1, and "brief phase N (GSD Phase N+1)" names a later closing phase.
- **Naming.** The dollar pillar is the "synthetic dollar index" (D8).

## Twelve inputs

(Filled in Task 2.)

## Closure of the report's unverified items

| ID | Report item | Status | Evidence (fixtures) | Finding or reason |
|---|---|---|---|---|
| U-06 | ECB reference-rate keys for the six dollar-index currencies | confirmed | `tests/fixtures/ecb/exr_recent.csv` | One call returned exactly seven keys `EXR.D.{USD,JPY,GBP,CAD,SEK,CHF,CNY}.EUR.SP00.A`, latest 2026-11-16. The quote direction is foreign currency per 1 EUR (`CURRENCY_DENOM` is `EUR` in every row), so the dollar-index legs other than the euro are cross rates against USD, not direct keys. |

## Series-table rows: primary and fallback

| ID | Route | Input | Source and key | Status | Evidence (fixtures) | Finding |
|---|---|---|---|---|---|---|
| S-04 | primary | Eurosystem assets | ECB `ILM.W.U2.C.T000000.Z5.Z01` | confirmed | `tests/fixtures/ecb/ilm_recent.csv` | EUR millions (`UNIT_MULT` 6), weekly by ISO week; 2026-W45 (Friday 2026-11-06) is 5913173. |
| S-04 | fallback | Eurosystem assets | FRED `ECBASSETSW` | confirmed | `tests/fixtures/fred/v2_rel271_ecbassetsw_recent.json` | Cross-check `ecb_ilm_vs_fred_ecbassetsw`: both 5913173 for 2026-11-06, difference 0. |

## Other report statements checked

(Filled in Task 2.)

## FRED access route

(Filled in Task 2.)

## Findings by source

(Filled in Task 2.)

## Release calendars and observed lags

(Filled in Task 2.)

## HTTP client parity (httpx and httpx2)

(Filled in Task 2.)

## Terms of use

(Filled in Task 2.)

## Validation-target candidates (brief phase 2)

(Filled in Task 2.)

## Not run in this phase

(Filled in Task 2.)

## Hosts not allowed

(Filled in Task 2.)

## Call log

<!-- call-log:begin -->
### akshare

| Fixture | URL (secrets removed) | HTTP | Fetched (UTC) | SHA-256 (first 12) | Client | Body |
|---|---|---|---|---|---|---|
| tests/fixtures/akshare/akshare_wheel.meta.json | https://files.pythonhosted.org/packages/c2/df/d41d6716bff96bb600f5ec69f7ddc545dc6148f48b1e855191da4514b576/akshare-1.20.65-py3-none-any.whl | 200 | 2026-11-17T14:02:42Z | 53b734bc6cdb | httpx 0.28.1 | withheld (D-02) |
| tests/fixtures/akshare/pypi_akshare_1_20_65.json | https://pypi.org/pypi/akshare/1.20.65/json | 200 | 2026-11-17T14:02:41Z | 426b95ceca9e | httpx 0.28.1 | stored |

### alfred

| Fixture | URL (secrets removed) | HTTP | Fetched (UTC) | SHA-256 (first 12) | Client | Body |
|---|---|---|---|---|---|---|
| tests/fixtures/alfred/downloaddata_dexcaus.html | https://alfred.stlouisfed.org/series/downloaddata?seid=DEXCAUS | 200 | 2026-11-17T14:04:00Z | 954cfa4235bc | httpx 0.28.1 | stored |
| tests/fixtures/alfred/downloaddata_dexchus.html | https://alfred.stlouisfed.org/series/downloaddata?seid=DEXCHUS | 200 | 2026-11-17T14:03:26Z | e680747fc905 | httpx 0.28.1 | stored |
| tests/fixtures/alfred/downloaddata_dexjpus.html | https://alfred.stlouisfed.org/series/downloaddata?seid=DEXJPUS | 200 | 2026-11-17T14:03:09Z | 8141ffab6e3c | httpx 0.28.1 | stored |
| tests/fixtures/alfred/downloaddata_dexsdus.html | https://alfred.stlouisfed.org/series/downloaddata?seid=DEXSDUS | 200 | 2026-11-17T14:04:08Z | d2b05e4bf89c | httpx 0.28.1 | stored |
| tests/fixtures/alfred/downloaddata_dexszus.html | https://alfred.stlouisfed.org/series/downloaddata?seid=DEXSZUS | 200 | 2026-11-17T14:04:11Z | bf4e2a03298f | httpx 0.28.1 | stored |
| tests/fixtures/alfred/downloaddata_dexuseu.html | https://alfred.stlouisfed.org/series/downloaddata?seid=DEXUSEU | 200 | 2026-11-17T14:02:31Z | 2619d28959e7 | httpx 0.28.1 | stored |
| tests/fixtures/alfred/downloaddata_dexusuk.html | https://alfred.stlouisfed.org/series/downloaddata?seid=DEXUSUK | 200 | 2026-11-17T14:03:49Z | d34f2f28958e | httpx 0.28.1 | stored |
| tests/fixtures/alfred/downloaddata_ecbassetsw.html | https://alfred.stlouisfed.org/series/downloaddata?seid=ECBASSETSW | 200 | 2026-11-17T14:04:16Z | 30eb586e0fca | httpx 0.28.1 | stored |
| tests/fixtures/alfred/downloaddata_jpnassets.html | https://alfred.stlouisfed.org/series/downloaddata?seid=JPNASSETS | 200 | 2026-11-17T14:04:23Z | c4cf2b982086 | httpx 0.28.1 | stored |
| tests/fixtures/alfred/downloaddata_m2ns.html | https://alfred.stlouisfed.org/series/downloaddata?seid=M2NS | 200 | 2026-11-17T14:02:07Z | d2b446bf7126 | httpx 0.28.1 | stored |
| tests/fixtures/alfred/downloaddata_post_walcl.zip | https://alfred.stlouisfed.org/series/downloaddata?seid=WALCL | 200 | 2026-11-17T14:10:47Z | 2bab09787804 | httpx 0.28.1 | stored |
| tests/fixtures/alfred/downloaddata_rrpontsyd.html | https://alfred.stlouisfed.org/series/downloaddata?seid=RRPONTSYD | 200 | 2026-11-17T14:01:44Z | e993555fbdc2 | httpx 0.28.1 | stored |
| tests/fixtures/alfred/downloaddata_walcl.html | https://alfred.stlouisfed.org/series/downloaddata?seid=WALCL | 200 | 2026-11-17T14:01:07Z | 76cc1e81abde | httpx 0.28.1 | stored |
| tests/fixtures/alfred/downloaddata_wdtgal.html | https://alfred.stlouisfed.org/series/downloaddata?seid=WDTGAL | 200 | 2026-11-17T14:01:24Z | 6a05c83adcd4 | httpx 0.28.1 | stored |
| tests/fixtures/alfred/downloaddata_wtregen.html | https://alfred.stlouisfed.org/series/downloaddata?seid=WTREGEN | 200 | 2026-11-17T14:01:37Z | ba065335a10d | httpx 0.28.1 | stored |
| tests/fixtures/alfred/vintage_before_first_walcl.csv | https://alfred.stlouisfed.org/graph/alfredgraph.csv?id=WALCL&cosd=2009-12-01&coed=2010-03-01&vintage_date=2010-03-01 | 404 | 2026-11-17T14:09:38Z | e3b0c44298fc | httpx 0.28.1 | stored |
| tests/fixtures/alfred/vintage_comma_list.csv | https://alfred.stlouisfed.org/graph/alfredgraph.csv?id=WALCL&cosd=2019-12-01&coed=2020-01-31&vintage_date=2020-01-09,2020-01-16 | 200 | 2026-11-17T14:10:38Z | f23813991338 | httpx 0.28.1 | stored |
| tests/fixtures/alfred/vintage_dexuseu_earliest.csv | https://alfred.stlouisfed.org/graph/alfredgraph.csv?id=DEXUSEU&cosd=2013-12-18&coed=2014-03-18&vintage_date=2014-03-18 | 200 | 2026-11-17T14:07:50Z | d7257094824e | httpx 0.28.1 | stored |
| tests/fixtures/alfred/vintage_m2ns_earliest.csv | https://alfred.stlouisfed.org/graph/alfredgraph.csv?id=M2NS&cosd=1995-12-13&coed=1996-12-12&vintage_date=1996-12-12 | 200 | 2026-11-17T14:07:38Z | aab810b3be37 | httpx 0.28.1 | stored |
| tests/fixtures/alfred/vintage_multi_id_trap.csv | https://alfred.stlouisfed.org/graph/alfredgraph.csv?id=WALCL,WDTGAL&cosd=2019-12-01&coed=2020-01-31&vintage_date=2020-01-09 | 200 | 2026-11-17T14:09:54Z | c7d3d8ef5bdd | httpx 0.28.1 | stored |
| tests/fixtures/alfred/vintage_rrpontsyd_earliest.csv | https://alfred.stlouisfed.org/graph/alfredgraph.csv?id=RRPONTSYD&cosd=2015-12-29&coed=2016-03-28&vintage_date=2016-03-28 | 200 | 2026-11-17T14:07:25Z | 7664afceec6b | httpx 0.28.1 | stored |
| tests/fixtures/alfred/vintage_walcl_20200109.csv | https://alfred.stlouisfed.org/graph/alfredgraph.csv?id=WALCL&cosd=2019-12-01&coed=2020-01-31&vintage_date=2020-01-09 | 200 | 2026-11-17T14:06:29Z | f23813991338 | httpx 0.28.1 | stored |
| tests/fixtures/alfred/vintage_walcl_earliest.csv | https://alfred.stlouisfed.org/graph/alfredgraph.csv?id=WALCL&cosd=2011-04-08&coed=2011-07-07&vintage_date=2011-07-07 | 200 | 2026-11-17T14:06:54Z | 8f5ef840683b | httpx 0.28.1 | stored |
| tests/fixtures/alfred/vintage_wdtgal_20251016.csv | https://alfred.stlouisfed.org/graph/alfredgraph.csv?id=WDTGAL&cosd=2025-09-01&coed=2025-12-01&vintage_date=2025-10-16 | 200 | 2026-11-17T14:08:58Z | d3d9c1211efa | httpx 0.28.1 | stored |
| tests/fixtures/alfred/vintage_wdtgal_20251204.csv | https://alfred.stlouisfed.org/graph/alfredgraph.csv?id=WDTGAL&cosd=2025-09-01&coed=2025-12-01&vintage_date=2025-12-04 | 200 | 2026-11-17T14:09:32Z | cd6592673971 | httpx 0.28.1 | stored |
| tests/fixtures/alfred/vintage_wdtgal_earliest.csv | https://alfred.stlouisfed.org/graph/alfredgraph.csv?id=WDTGAL&cosd=2011-04-08&coed=2011-07-07&vintage_date=2011-07-07 | 200 | 2026-11-17T14:07:01Z | b189362997ae | httpx 0.28.1 | stored |
| tests/fixtures/alfred/vintage_wtregen_20251016.csv | https://alfred.stlouisfed.org/graph/alfredgraph.csv?id=WTREGEN&cosd=2025-09-01&coed=2025-12-01&vintage_date=2025-10-16 | 200 | 2026-11-17T14:08:05Z | 52c5c9ae39e2 | httpx 0.28.1 | stored |
| tests/fixtures/alfred/vintage_wtregen_20251105.csv | https://alfred.stlouisfed.org/graph/alfredgraph.csv?id=WTREGEN&cosd=2025-09-01&coed=2025-12-01&vintage_date=2025-11-05 | 200 | 2026-11-17T14:08:18Z | 78e021d2664a | httpx 0.28.1 | stored |
| tests/fixtures/alfred/vintage_wtregen_20251204.csv | https://alfred.stlouisfed.org/graph/alfredgraph.csv?id=WTREGEN&cosd=2025-09-01&coed=2025-12-01&vintage_date=2025-12-04 | 200 | 2026-11-17T14:08:34Z | 325d245f7d64 | httpx 0.28.1 | stored |
| tests/fixtures/alfred/vintage_wtregen_earliest.csv | https://alfred.stlouisfed.org/graph/alfredgraph.csv?id=WTREGEN&cosd=2008-09-19&coed=2008-12-18&vintage_date=2008-12-18 | 200 | 2026-11-17T14:07:12Z | f423f73e50de | httpx 0.28.1 | stored |

### bis

| Fixture | URL (secrets removed) | HTTP | Fetched (UTC) | SHA-256 (first 12) | Client | Body |
|---|---|---|---|---|---|---|
| tests/fixtures/bis/cbta_4areas_last.csv | https://stats.bis.org/api/v2/data/dataflow/BIS/WS_CBTA/1.0/M.JP+XM+US+CN.B.XDC..N?lastNObservations=1&format=csv | 200 | 2026-11-17T14:00:20Z | 6287579d83fa | httpx 0.28.1 | stored |
| tests/fixtures/bis/cbta_cn_first.csv | https://stats.bis.org/api/v2/data/dataflow/BIS/WS_CBTA/1.0/M.CN.B.XDC.CNY.N?firstNObservations=2&format=csv | 200 | 2026-11-17T14:00:13Z | 154d6a108d7a | httpx 0.28.1 | stored |
| tests/fixtures/bis/cbta_cn_recent.csv | https://stats.bis.org/api/v2/data/dataflow/BIS/WS_CBTA/1.0/M.CN.B.XDC.CNY.N?startPeriod=2025-12&format=csv | 200 | 2026-11-17T14:00:15Z | 4c772c4e5d14 | httpx 0.28.1 | stored |
| tests/fixtures/bis/dataflow_ws_cbta.xml | https://stats.bis.org/api/v2/structure/dataflow/BIS/WS_CBTA/1.0 | 200 | 2026-11-17T14:00:10Z | 29a5b2bbc207 | httpx 0.28.1 | stored |
| tests/fixtures/bis/datastructure_cbta.json | https://stats.bis.org/api/v2/structure/datastructure/BIS/CBTA/1.0?references=none&detail=full | 200 | 2026-11-17T14:00:11Z | 5805d877ad92 | httpx 0.28.1 | stored |
| tests/fixtures/bis/fail_unknown_structure.json | https://stats.bis.org/api/v2/structure/datastructure/BIS/NOPE/1.0 | 404 | 2026-11-17T14:00:22Z | 2167dbd79ea2 | httpx 0.28.1 | stored |

### boj

| Fixture | URL (secrets removed) | HTTP | Fetched (UTC) | SHA-256 (first 12) | Client | Body |
|---|---|---|---|---|---|---|
| tests/fixtures/boj/boj_release_schedule_1.html | https://www.boj.or.jp/en/statistics/outline/index.htm | 200 | 2026-11-17T13:59:06Z | 251da158e0c4 | httpx 0.28.1 | stored |
| tests/fixtures/boj/boj_release_schedule_2.xlsx | https://www.boj.or.jp/en/statistics/outline/tkohyos.xlsx | 200 | 2026-11-17T13:59:35Z | 18653cf8a355 | httpx 0.28.1 | stored |
| tests/fixtures/boj/boj_statistics_index.html | https://www.boj.or.jp/en/statistics/index.htm | 200 | 2026-11-17T13:58:40Z | 13c3ceabc7dd | httpx 0.28.1 | stored |
| tests/fixtures/boj/data_bs01_total_assets_first.json | https://www.stat-search.boj.or.jp/api/v1/getDataCode?format=json&lang=en&db=BS01&code=MABJMTA&startDate=199804&endDate=199806 | 200 | 2026-11-17T13:56:34Z | eb3cd79a3408 | httpx 0.28.1 | stored |
| tests/fixtures/boj/data_bs01_total_assets_recent.json | https://www.stat-search.boj.or.jp/api/v1/getDataCode?format=json&lang=en&db=BS01&code=MABJMTA&startDate=202601&endDate=202610 | 200 | 2026-11-17T13:53:52Z | f2feab3d8267 | httpx 0.28.1 | stored |
| tests/fixtures/boj/data_md02_m2_recent.csv | https://www.stat-search.boj.or.jp/api/v1/getDataCode?format=csv&lang=en&db=MD02&code=MAM1NAM2M2MO&startDate=202601&endDate=202610 | 200 | 2026-11-17T13:56:25Z | 86fc7fb24732 | httpx 0.28.1 | stored |
| tests/fixtures/boj/data_md02_m2_recent_json.json | https://www.stat-search.boj.or.jp/api/v1/getDataCode?format=json&lang=en&db=MD02&code=MAM1NAM2M2MO&startDate=202601&endDate=202610 | 200 | 2026-11-17T13:56:28Z | 3e809f0dd1e4 | httpx 0.28.1 | stored |
| tests/fixtures/boj/data_md02_m2_start.csv | https://www.stat-search.boj.or.jp/api/v1/getDataCode?format=csv&lang=en&db=MD02&code=MAM1NAM2M2MO&startDate=200301&endDate=200306 | 200 | 2026-11-17T13:56:29Z | 16fbf7694690 | httpx 0.28.1 | stored |
| tests/fixtures/boj/data_md02_m2cds_start.csv | https://www.stat-search.boj.or.jp/api/v1/getDataCode?format=csv&lang=en&db=MD02&code=MAMS3ANM2C&startDate=200301&endDate=200306 | 200 | 2026-11-17T13:56:32Z | f782346813de | httpx 0.28.1 | stored |
| tests/fixtures/boj/fail_csv_requested.csv | https://www.stat-search.boj.or.jp/api/v1/getDataCode?format=csv&lang=en&db=BS01&code=NOSUCHCODE | 400 | 2026-11-17T13:56:43Z | 3306ae7d2994 | httpx 0.28.1 | stored |
| tests/fixtures/boj/fail_unknown_code.json | https://www.stat-search.boj.or.jp/api/v1/getDataCode?format=json&lang=en&db=BS01&code=NOSUCHCODE | 400 | 2026-11-17T13:56:37Z | f50008e7a1dd | httpx 0.28.1 | stored |
| tests/fixtures/boj/fail_unknown_db.json | https://www.stat-search.boj.or.jp/api/v1/getDataCode?format=json&lang=en&db=ZZ99&code=MABJMTA | 400 | 2026-11-17T13:56:41Z | 017ac0697f62 | httpx 0.28.1 | stored |
| tests/fixtures/boj/layer_bs01.json | https://www.stat-search.boj.or.jp/api/v1/getDataLayer?format=json&lang=en&db=BS01&frequency=M&layer=1&startDate=202609&endDate=202610 | 200 | 2026-11-17T13:56:36Z | 0aba963c4729 | httpx 0.28.1 | stored |
| tests/fixtures/boj/manual_en.pdf | https://www.stat-search.boj.or.jp/info/api_manual_en.pdf | 200 | 2026-11-17T13:54:17Z | 8e289fb77b9e | httpx 0.28.1 | stored |
| tests/fixtures/boj/metadata_bs01.csv | https://www.stat-search.boj.or.jp/api/v1/getMetadata?format=csv&lang=en&db=BS01 | 200 | 2026-11-17T13:53:47Z | 7931235dea8b | httpx 0.28.1 | stored |
| tests/fixtures/boj/metadata_bs01_default_lang.csv | https://www.stat-search.boj.or.jp/api/v1/getMetadata?format=csv&db=BS01 | 200 | 2026-11-17T13:56:45Z | 20960cc914d1 | httpx 0.28.1 | stored |
| tests/fixtures/boj/metadata_md02.csv | https://www.stat-search.boj.or.jp/api/v1/getMetadata?format=csv&lang=en&db=MD02 | 200 | 2026-11-17T13:56:21Z | 8830689c9646 | httpx 0.28.1 | stored |
| tests/fixtures/boj/notice_launch.html | https://www.boj.or.jp/en/statistics/outline/notice_2026/not260218a.htm | 200 | 2026-11-17T13:58:39Z | 1c48b9491cbf | httpx 0.28.1 | stored |

### dbnomics

| Fixture | URL (secrets removed) | HTTP | Fetched (UTC) | SHA-256 (first 12) | Client | Body |
|---|---|---|---|---|---|---|
| tests/fixtures/dbnomics/cand_china_nbs.json | https://api.db.nomics.world/v22/series/NBS/M_A0D01?limit=5&observations=0&format=json | 200 | 2026-11-17T13:56:39Z | 4a1f90c69f09 | httpx 0.28.1 | stored |
| tests/fixtures/dbnomics/ecb_m2_mirror.json | https://api.db.nomics.world/v22/series/ECB/BSI/M.U2.N.V.M20.X.1.U2.2300.Z01.E?observations=1&format=json | 200 | 2026-11-17T13:56:29Z | 14dc6e1404e8 | httpx 0.28.1 | stored |
| tests/fixtures/dbnomics/fail_unknown_series.json | https://api.db.nomics.world/v22/series/ECB/BSI/NOPE?observations=1&format=json | 404 | 2026-11-17T13:56:32Z | a08afc768749 | httpx 0.28.1 | stored |
| tests/fixtures/dbnomics/search_china_m2.json | https://api.db.nomics.world/v22/search?q=China+M2+money+supply&limit=5 | 200 | 2026-11-17T13:56:36Z | 7dc76703814c | httpx 0.28.1 | stored |
| tests/fixtures/dbnomics/search_japan_m2.json | https://api.db.nomics.world/v22/search?q=Japan+M2+money+stock&limit=5 | 200 | 2026-11-17T13:56:34Z | 25a31ecaceff | httpx 0.28.1 | stored |
| tests/fixtures/dbnomics/search_japan_m2_boj.json | https://api.db.nomics.world/v22/search?q=Bank+of+Japan+money+stock&limit=5 | 200 | 2026-11-17T13:56:37Z | 4a512dac6260 | httpx 0.28.1 | stored |

### ecb

| Fixture | URL (secrets removed) | HTTP | Fetched (UTC) | SHA-256 (first 12) | Client | Body |
|---|---|---|---|---|---|---|
| tests/fixtures/ecb/bsi_m2_first.csv | https://data-api.ecb.europa.eu/service/data/BSI/M.U2.N.V.M20.X.1.U2.2300.Z01.E?firstNObservations=2&format=csvdata | 200 | 2026-11-17T14:08:47Z | 096a24ff2b75 | httpx 0.28.1 | stored |
| tests/fixtures/ecb/bsi_m2_full_2015.csv | https://data-api.ecb.europa.eu/service/data/BSI/M.U2.N.V.M20.X.1.U2.2300.Z01.E?startPeriod=2014-12&endPeriod=2015-02&detail=full&format=csvdata | 200 | 2026-11-17T14:09:05Z | 1e799d82a36e | httpx 0.28.1 | stored |
| tests/fixtures/ecb/bsi_m2_full_2023.csv | https://data-api.ecb.europa.eu/service/data/BSI/M.U2.N.V.M20.X.1.U2.2300.Z01.E?startPeriod=2022-12&endPeriod=2023-02&detail=full&format=csvdata | 200 | 2026-11-17T14:09:08Z | fe6093801b3b | httpx 0.28.1 | stored |
| tests/fixtures/ecb/bsi_m2_full_2026.csv | https://data-api.ecb.europa.eu/service/data/BSI/M.U2.N.V.M20.X.1.U2.2300.Z01.E?startPeriod=2025-12&endPeriod=2026-02&detail=full&format=csvdata | 200 | 2026-11-17T14:09:22Z | 49d981a262f5 | httpx 0.28.1 | stored |
| tests/fixtures/ecb/bsi_m2_include_history_latest.csv | https://data-api.ecb.europa.eu/service/data/BSI/M.U2.N.V.M20.X.1.U2.2300.Z01.E?includeHistory=true&startPeriod=2026-09&endPeriod=2026-09&format=csvdata | 200 | 2026-11-17T14:15:27Z | 5686dad4520f | httpx 0.28.1 | stored |
| tests/fixtures/ecb/bsi_m2_include_history_old.csv | https://data-api.ecb.europa.eu/service/data/BSI/M.U2.N.V.M20.X.1.U2.2300.Z01.E?includeHistory=true&startPeriod=2025-01&endPeriod=2025-01&format=csvdata | 200 | 2026-11-17T14:15:22Z | dc97bdb1c54e | httpx 0.28.1 | stored |
| tests/fixtures/ecb/bsi_m2_recent.csv | https://data-api.ecb.europa.eu/service/data/BSI/M.U2.N.V.M20.X.1.U2.2300.Z01.E?startPeriod=2026-01&format=csvdata | 200 | 2026-11-17T14:08:37Z | f1b29e501e01 | httpx 0.28.1 | stored |
| tests/fixtures/ecb/bsi_m2_updated_after.csv | https://data-api.ecb.europa.eu/service/data/BSI/M.U2.N.V.M20.X.1.U2.2300.Z01.E?updatedAfter=2026-10-01T00:00:00Z&format=csvdata | 200 | 2026-11-17T14:15:18Z | 51b9b1367c5a | httpx 0.28.1 | stored |
| tests/fixtures/ecb/calendar_mfm.html | https://www.ecb.europa.eu/press/calendars/statscal/mfm/html/stprmp.en.html | 200 | 2026-11-17T14:15:28Z | ae11510d3648 | httpx 0.28.1 | stored |
| tests/fixtures/ecb/dataflow_bsi.xml | https://data-api.ecb.europa.eu/service/dataflow/ECB/BSI | 200 | 2026-11-17T14:09:37Z | 58ee49628605 | httpx 0.28.1 | stored |
| tests/fixtures/ecb/dataflow_exr.xml | https://data-api.ecb.europa.eu/service/dataflow/ECB/EXR | 200 | 2026-11-17T14:09:42Z | ba2eeab5f9f3 | httpx 0.28.1 | stored |
| tests/fixtures/ecb/datastructure_ecb_bsi1.xml | https://data-api.ecb.europa.eu/service/datastructure/ECB/ECB_BSI1 | 200 | 2026-11-17T14:09:38Z | ff629b94d52d | httpx 0.28.1 | stored |
| tests/fixtures/ecb/datastructure_ecb_ilm1.xml | https://data-api.ecb.europa.eu/service/datastructure/ECB/ECB_ILM1 | 200 | 2026-11-17T14:09:40Z | 991b8b6d7476 | httpx 0.28.1 | stored |
| tests/fixtures/ecb/exr_first_usd.csv | https://data-api.ecb.europa.eu/service/data/EXR/D.USD.EUR.SP00.A?firstNObservations=1&format=csvdata | 200 | 2026-11-17T14:09:01Z | 7883dd667419 | httpx 0.28.1 | stored |
| tests/fixtures/ecb/exr_recent.csv | https://data-api.ecb.europa.eu/service/data/EXR/D.USD+JPY+GBP+CAD+SEK+CHF+CNY.EUR.SP00.A?startPeriod=2026-11-02&format=csvdata | 200 | 2026-11-17T14:08:55Z | 3b1a0d1e9750 | httpx 0.28.1 | stored |
| tests/fixtures/ecb/fail_malformed_key.html | https://data-api.ecb.europa.eu/service/data/FM/D+M..._Z.DS.EI..HSTA | 400 | 2026-11-17T14:10:07Z | 6e0030d04c3d | httpx 0.28.1 | stored |
| tests/fixtures/ecb/fail_unknown_flow.json | https://data-api.ecb.europa.eu/service/data/NOPE/M.X | 404 | 2026-11-17T14:10:05Z | 12b475955366 | httpx 0.28.1 | stored |
| tests/fixtures/ecb/fail_unknown_key.json | https://data-api.ecb.europa.eu/service/data/BSI/M.U2.N.V.M20.X.1.U2.2300.Z01.Q | 404 | 2026-11-17T14:09:58Z | f113b81810b7 | httpx 0.28.1 | stored |
| tests/fixtures/ecb/ilm_first.csv | https://data-api.ecb.europa.eu/service/data/ILM/W.U2.C.T000000.Z5.Z01?firstNObservations=2&format=csvdata | 200 | 2026-11-17T14:08:54Z | 46dd485e0967 | httpx 0.28.1 | stored |
| tests/fixtures/ecb/ilm_full_2015.csv | https://data-api.ecb.europa.eu/service/data/ILM/W.U2.C.T000000.Z5.Z01?startPeriod=2014-W52&endPeriod=2015-W02&detail=full&format=csvdata | 200 | 2026-11-17T14:09:24Z | 3f935b161942 | httpx 0.28.1 | stored |
| tests/fixtures/ecb/ilm_full_2023.csv | https://data-api.ecb.europa.eu/service/data/ILM/W.U2.C.T000000.Z5.Z01?startPeriod=2022-W52&endPeriod=2023-W02&detail=full&format=csvdata | 200 | 2026-11-17T14:09:27Z | e1c827b972ed | httpx 0.28.1 | stored |
| tests/fixtures/ecb/ilm_full_2026.csv | https://data-api.ecb.europa.eu/service/data/ILM/W.U2.C.T000000.Z5.Z01?startPeriod=2025-W52&endPeriod=2026-W02&detail=full&format=csvdata | 200 | 2026-11-17T14:09:31Z | e5801d50cdc6 | httpx 0.28.1 | stored |
| tests/fixtures/ecb/ilm_recent.csv | https://data-api.ecb.europa.eu/service/data/ILM/W.U2.C.T000000.Z5.Z01?startPeriod=2026-10-01&format=csvdata | 200 | 2026-11-17T13:52:56Z | 5f882a691f6f | httpx 0.28.1 | stored |
| tests/fixtures/ecb/ilm_updated_after.csv | https://data-api.ecb.europa.eu/service/data/ILM/W.U2.C.T000000.Z5.Z01?updatedAfter=2026-11-01T00:00:00Z&format=csvdata | 200 | 2026-11-17T14:15:27Z | d014bdc9a276 | httpx 0.28.1 | stored |
| tests/fixtures/ecb/wfs_index.html | https://www.ecb.europa.eu/press/pr/wfs/html/index.en.html | 301 | 2026-11-17T14:15:29Z | e3b0c44298fc | httpx 0.28.1 | stored |
| tests/fixtures/ecb/wfs_index_moved.html | https://www.ecb.europa.eu/press/annual-reports-financial-statements/wfs/html/index.en.html | 200 | 2026-11-17T14:15:31Z | f8365d0625d5 | httpx 0.28.1 | stored |

### fed

| Fixture | URL (secrets removed) | HTTP | Fetched (UTC) | SHA-256 (first 12) | Client | Body |
|---|---|---|---|---|---|---|
| tests/fixtures/fed/ddp_choose_h10.htm | https://www.federalreserve.gov/datadownload/Choose.aspx?rel=H10 | 200 | 2026-11-17T14:01:15Z | 7be2542da692 | httpx 0.28.1 | stored |
| tests/fixtures/fed/ddp_choose_h41.htm | https://www.federalreserve.gov/datadownload/Choose.aspx?rel=H41 | 200 | 2026-11-17T14:01:11Z | d6521c5b2799 | httpx 0.28.1 | stored |
| tests/fixtures/fed/ddp_choose_h6.htm | https://www.federalreserve.gov/datadownload/Choose.aspx?rel=H6 | 200 | 2026-11-17T14:01:13Z | 6b47ec263513 | httpx 0.28.1 | stored |
| tests/fixtures/fed/ddp_output_h10.zip | https://www.federalreserve.gov/datadownload/Output.aspx?rel=H10&filetype=zip | 200 | 2026-11-17T14:00:40Z | c424bcdfe094 | httpx 0.28.1 | stored |
| tests/fixtures/fed/ddp_output_h6.zip | https://www.federalreserve.gov/datadownload/Output.aspx?rel=H6&filetype=zip | 200 | 2026-11-17T14:00:36Z | 05a538726ad8 | httpx 0.28.1 | stored |
| tests/fixtures/fed/h10_current.htm | https://www.federalreserve.gov/releases/h10/current/ | 200 | 2026-11-17T14:01:09Z | dbc4cb8982da | httpx 0.28.1 | stored |
| tests/fixtures/fed/h41_current.htm | https://www.federalreserve.gov/releases/h41/current/h41.htm | 200 | 2026-11-17T14:01:01Z | 686d2b4503e8 | httpx 0.28.1 | stored |
| tests/fixtures/fed/h6_current_default.htm | https://www.federalreserve.gov/releases/h6/current/default.htm | 200 | 2026-11-17T14:01:05Z | 71b916dd6a05 | httpx 0.28.1 | stored |
| tests/fixtures/fed/h6_current_stale.htm | https://www.federalreserve.gov/releases/h6/current/h6.htm | 200 | 2026-11-17T14:01:07Z | 36bcc5414650 | httpx 0.28.1 | stored |

### foundation

| Fixture | URL (secrets removed) | HTTP | Fetched (UTC) | SHA-256 (first 12) | Client | Body |
|---|---|---|---|---|---|---|
| tests/fixtures/foundation/ecb_ilm_tracer.csv | https://data-api.ecb.europa.eu/service/data/ILM/W.U2.C.T000000.Z5.Z01?lastNObservations=2&format=csvdata | 200 | 2026-11-17T01:25:57Z | 906ce19c74f1 | httpx 0.28.1 | stored |

### fred

| Fixture | URL (secrets removed) | HTTP | Fetched (UTC) | SHA-256 (first 12) | Client | Body |
|---|---|---|---|---|---|---|
| tests/fixtures/fred/fred_docs_root_index.html | https://fred.stlouisfed.org/docs/api/fred/ | 200 | 2026-11-17T13:57:44Z | 0978ced81a47 | httpx 0.28.1 | stored |
| tests/fixtures/fred/fredgraph_cn_m2_oecd.csv | https://fred.stlouisfed.org/graph/fredgraph.csv?id=MABMM201CNM189N&cosd=2011-01-01 | 200 | 2026-11-17T13:56:29Z | dd4fe37cab50 | httpx 0.28.1 | stored |
| tests/fixtures/fred/fredgraph_unknown_series.html | https://fred.stlouisfed.org/graph/fredgraph.csv?id=NOTASERIES123 | 404 | 2026-11-17T13:56:25Z | 88dfcc1b0b4e | httpx 0.28.1 | stored |
| tests/fixtures/fred/fredgraph_walcl_current.csv | https://fred.stlouisfed.org/graph/fredgraph.csv?id=WALCL&cosd=2026-10-01 | 200 | 2026-11-17T13:56:19Z | c342c88ad5c2 | httpx 0.28.1 | stored |
| tests/fixtures/fred/fredgraph_walcl_vintage_ignored.csv | https://fred.stlouisfed.org/graph/fredgraph.csv?id=WALCL&cosd=2019-12-01&coed=2020-01-31&vintage_date=2020-01-09 | 200 | 2026-11-17T13:56:24Z | b8669075258a | httpx 0.28.1 | stored |
| tests/fixtures/fred/series_page_dexuseu.html | https://fred.stlouisfed.org/series/DEXUSEU | 200 | 2026-11-17T13:56:46Z | d3b49de41797 | httpx 0.28.1 | stored |
| tests/fixtures/fred/series_page_ecbassetsw.html | https://fred.stlouisfed.org/series/ECBASSETSW | 200 | 2026-11-17T13:56:48Z | 3e1431a2b127 | httpx 0.28.1 | stored |
| tests/fixtures/fred/series_page_jpnassets.html | https://fred.stlouisfed.org/series/JPNASSETS | 200 | 2026-11-17T13:56:50Z | da70a0ce99f0 | httpx 0.28.1 | stored |
| tests/fixtures/fred/series_page_m2ns.html | https://fred.stlouisfed.org/series/M2NS | 200 | 2026-11-17T13:56:43Z | 0856e866879e | httpx 0.28.1 | stored |
| tests/fixtures/fred/series_page_rrpontsyd.html | https://fred.stlouisfed.org/series/RRPONTSYD | 200 | 2026-11-17T13:56:41Z | dfffc25bfcbc | httpx 0.28.1 | stored |
| tests/fixtures/fred/series_page_walcl.html | https://fred.stlouisfed.org/series/WALCL | 200 | 2026-11-17T13:56:31Z | cbed0ea7d83b | httpx 0.28.1 | stored |
| tests/fixtures/fred/series_page_wdtgal.html | https://fred.stlouisfed.org/series/WDTGAL | 200 | 2026-11-17T13:56:35Z | 668cb49330fd | httpx 0.28.1 | stored |
| tests/fixtures/fred/series_page_wtregen.html | https://fred.stlouisfed.org/series/WTREGEN | 200 | 2026-11-17T13:56:38Z | 372fadbae7ea | httpx 0.28.1 | stored |
| tests/fixtures/fred/v1_observations_no_key.json | https://api.stlouisfed.org/fred/series/observations?series_id=WALCL&file_type=json&limit=1 | 400 | 2026-11-17T13:56:15Z | da3c632f9a98 | httpx 0.28.1 | stored |
| tests/fixtures/fred/v2_bad_cursor.json | https://api.stlouisfed.org/fred/v2/release/observations?release_id=20&format=json&limit=1&next_cursor=WALCL,2026-10-01 | 400 | 2026-11-17T13:56:13Z | 337bb2eb77cd | httpx 0.28.1 | stored |
| tests/fixtures/fred/v2_docs_index.html | https://fred.stlouisfed.org/docs/api/fred/v2/index.html | 200 | 2026-11-17T13:57:46Z | f31813a960e8 | httpx 0.28.1 | stored |
| tests/fixtures/fred/v2_docs_release_observations.html | https://fred.stlouisfed.org/docs/api/fred/v2/release_observations.html | 200 | 2026-11-17T13:56:14Z | c27ccd8ea214 | httpx 0.28.1 | stored |
| tests/fixtures/fred/v2_ignored_params.json | https://api.stlouisfed.org/fred/v2/release/observations?release_id=20&format=json&limit=1&realtime_start=2020-01-01&realtime_end=2020-01-01&series_id=WALCL&observation_start=2026-10-01 | 200 | 2026-11-17T13:56:11Z | 593a6bf6df1c | httpx 0.28.1 | stored |
| tests/fixtures/fred/v2_rel17_dexcaus_first.json | https://api.stlouisfed.org/fred/v2/release/observations?release_id=17&format=json&limit=3&next_cursor=DEXCAUS,1971-01-04 | 200 | 2026-11-17T13:55:45Z | 88c1a542a63b | httpx 0.28.1 | stored |
| tests/fixtures/fred/v2_rel17_dexcaus_recent.json | https://api.stlouisfed.org/fred/v2/release/observations?release_id=17&format=json&limit=8&next_cursor=DEXCAUS,2026-11-02 | 200 | 2026-11-17T13:55:41Z | 5d6b02c68cd8 | httpx 0.28.1 | stored |
| tests/fixtures/fred/v2_rel17_dexcaus_recent_more2.json | https://api.stlouisfed.org/fred/v2/release/observations?release_id=17&format=json&limit=8&next_cursor=DEXCAUS,2026-11-12 | 200 | 2026-11-17T13:55:43Z | 0b88886a421b | httpx 0.28.1 | stored |
| tests/fixtures/fred/v2_rel17_dexchus_first.json | https://api.stlouisfed.org/fred/v2/release/observations?release_id=17&format=json&limit=3&next_cursor=DEXCHUS,1981-01-02 | 200 | 2026-11-17T13:55:33Z | f397f269e409 | httpx 0.28.1 | stored |
| tests/fixtures/fred/v2_rel17_dexchus_recent.json | https://api.stlouisfed.org/fred/v2/release/observations?release_id=17&format=json&limit=8&next_cursor=DEXCHUS,2026-11-02 | 200 | 2026-11-17T13:55:29Z | b2b75fae0dbe | httpx 0.28.1 | stored |
| tests/fixtures/fred/v2_rel17_dexchus_recent_more2.json | https://api.stlouisfed.org/fred/v2/release/observations?release_id=17&format=json&limit=8&next_cursor=DEXCHUS,2026-11-12 | 200 | 2026-11-17T13:55:31Z | b1f4c0925da6 | httpx 0.28.1 | stored |
| tests/fixtures/fred/v2_rel17_dexjpus_first.json | https://api.stlouisfed.org/fred/v2/release/observations?release_id=17&format=json&limit=3&next_cursor=DEXJPUS,1971-01-04 | 200 | 2026-11-17T13:55:27Z | 0c6f86763b27 | httpx 0.28.1 | stored |
| tests/fixtures/fred/v2_rel17_dexjpus_recent.json | https://api.stlouisfed.org/fred/v2/release/observations?release_id=17&format=json&limit=8&next_cursor=DEXJPUS,2026-11-02 | 200 | 2026-11-17T13:55:23Z | b9247c1c7ace | httpx 0.28.1 | stored |
| tests/fixtures/fred/v2_rel17_dexjpus_recent_more2.json | https://api.stlouisfed.org/fred/v2/release/observations?release_id=17&format=json&limit=8&next_cursor=DEXJPUS,2026-11-12 | 200 | 2026-11-17T13:55:25Z | c22e122775c2 | httpx 0.28.1 | stored |
| tests/fixtures/fred/v2_rel17_dexsdus_first.json | https://api.stlouisfed.org/fred/v2/release/observations?release_id=17&format=json&limit=3&next_cursor=DEXSDUS,1971-01-04 | 200 | 2026-11-17T13:55:51Z | cc97d0b251a9 | httpx 0.28.1 | stored |
| tests/fixtures/fred/v2_rel17_dexsdus_recent.json | https://api.stlouisfed.org/fred/v2/release/observations?release_id=17&format=json&limit=8&next_cursor=DEXSDUS,2026-11-02 | 200 | 2026-11-17T13:55:47Z | 0936aae51c8e | httpx 0.28.1 | stored |
| tests/fixtures/fred/v2_rel17_dexsdus_recent_more2.json | https://api.stlouisfed.org/fred/v2/release/observations?release_id=17&format=json&limit=8&next_cursor=DEXSDUS,2026-11-12 | 200 | 2026-11-17T13:55:49Z | c2a72c9a4831 | httpx 0.28.1 | stored |
| tests/fixtures/fred/v2_rel17_dexszus_first.json | https://api.stlouisfed.org/fred/v2/release/observations?release_id=17&format=json&limit=3&next_cursor=DEXSZUS,1971-01-04 | 200 | 2026-11-17T13:55:57Z | 97cc1976de4f | httpx 0.28.1 | stored |
| tests/fixtures/fred/v2_rel17_dexszus_recent.json | https://api.stlouisfed.org/fred/v2/release/observations?release_id=17&format=json&limit=8&next_cursor=DEXSZUS,2026-11-02 | 200 | 2026-11-17T13:55:53Z | 1ab409a989a6 | httpx 0.28.1 | stored |
| tests/fixtures/fred/v2_rel17_dexszus_recent_more2.json | https://api.stlouisfed.org/fred/v2/release/observations?release_id=17&format=json&limit=8&next_cursor=DEXSZUS,2026-11-12 | 200 | 2026-11-17T13:55:55Z | 3c151e7bafcc | httpx 0.28.1 | stored |
| tests/fixtures/fred/v2_rel17_dexuseu_first.json | https://api.stlouisfed.org/fred/v2/release/observations?release_id=17&format=json&limit=3&next_cursor=DEXUSEU,1999-01-04 | 200 | 2026-11-17T13:55:21Z | 5df70f2f5da2 | httpx 0.28.1 | stored |
| tests/fixtures/fred/v2_rel17_dexuseu_recent.json | https://api.stlouisfed.org/fred/v2/release/observations?release_id=17&format=json&limit=8&next_cursor=DEXUSEU,2026-11-02 | 200 | 2026-11-17T13:55:17Z | 261999a734fe | httpx 0.28.1 | stored |
| tests/fixtures/fred/v2_rel17_dexuseu_recent_more2.json | https://api.stlouisfed.org/fred/v2/release/observations?release_id=17&format=json&limit=8&next_cursor=DEXUSEU,2026-11-12 | 200 | 2026-11-17T13:55:19Z | 7cf71f873d32 | httpx 0.28.1 | stored |
| tests/fixtures/fred/v2_rel17_dexusuk_first.json | https://api.stlouisfed.org/fred/v2/release/observations?release_id=17&format=json&limit=3&next_cursor=DEXUSUK,1971-01-04 | 200 | 2026-11-17T13:55:39Z | fd577d6b374e | httpx 0.28.1 | stored |
| tests/fixtures/fred/v2_rel17_dexusuk_recent.json | https://api.stlouisfed.org/fred/v2/release/observations?release_id=17&format=json&limit=8&next_cursor=DEXUSUK,2026-11-02 | 200 | 2026-11-17T13:55:36Z | 7fc81c17b613 | httpx 0.28.1 | stored |
| tests/fixtures/fred/v2_rel17_dexusuk_recent_more2.json | https://api.stlouisfed.org/fred/v2/release/observations?release_id=17&format=json&limit=8&next_cursor=DEXUSUK,2026-11-12 | 200 | 2026-11-17T13:55:37Z | 6cd9fc2a7a3a | httpx 0.28.1 | stored |
| tests/fixtures/fred/v2_rel20_first_page.json | https://api.stlouisfed.org/fred/v2/release/observations?release_id=20&format=json&limit=1 | 200 | 2026-11-17T13:56:07Z | 593a6bf6df1c | httpx 0.28.1 | stored |
| tests/fixtures/fred/v2_rel20_walcl_first.json | https://api.stlouisfed.org/fred/v2/release/observations?release_id=20&format=json&limit=3&next_cursor=WALCL,2002-12-18 | 200 | 2026-11-17T13:54:59Z | 63d3e06d404b | httpx 0.28.1 | stored |
| tests/fixtures/fred/v2_rel20_walcl_recent.json | https://api.stlouisfed.org/fred/v2/release/observations?release_id=20&format=json&limit=6&next_cursor=WALCL,2026-10-21 | 200 | 2026-11-17T13:53:07Z | 046636cde444 | httpx 0.28.1 | stored |
| tests/fixtures/fred/v2_rel20_wdtgal_first.json | https://api.stlouisfed.org/fred/v2/release/observations?release_id=20&format=json&limit=3&next_cursor=WDTGAL,2002-12-18 | 200 | 2026-11-17T13:55:03Z | 584f202e1273 | httpx 0.28.1 | stored |
| tests/fixtures/fred/v2_rel20_wdtgal_recent.json | https://api.stlouisfed.org/fred/v2/release/observations?release_id=20&format=json&limit=6&next_cursor=WDTGAL,2026-10-21 | 200 | 2026-11-17T13:55:01Z | cdb116c22fc3 | httpx 0.28.1 | stored |
| tests/fixtures/fred/v2_rel20_wtregen_first.json | https://api.stlouisfed.org/fred/v2/release/observations?release_id=20&format=json&limit=3&next_cursor=WTREGEN,1986-01-08 | 200 | 2026-11-17T13:55:07Z | 0fcaa5628670 | httpx 0.28.1 | stored |
| tests/fixtures/fred/v2_rel20_wtregen_first_more2.json | https://api.stlouisfed.org/fred/v2/release/observations?release_id=20&format=json&limit=300&next_cursor=WTREGEN,1986-01-29 | 200 | 2026-11-17T13:58:08Z | e32de535f78a | httpx 0.28.1 | stored |
| tests/fixtures/fred/v2_rel20_wtregen_first_more3.json | https://api.stlouisfed.org/fred/v2/release/observations?release_id=20&format=json&limit=300&next_cursor=WTREGEN,1991-10-30 | 200 | 2026-11-17T13:58:10Z | e84dddba9fea | httpx 0.28.1 | stored |
| tests/fixtures/fred/v2_rel20_wtregen_first_more4.json | https://api.stlouisfed.org/fred/v2/release/observations?release_id=20&format=json&limit=300&next_cursor=WTREGEN,1997-07-30 | 200 | 2026-11-17T13:58:11Z | 84b765d0ac51 | httpx 0.28.1 | stored |
| tests/fixtures/fred/v2_rel20_wtregen_recent.json | https://api.stlouisfed.org/fred/v2/release/observations?release_id=20&format=json&limit=6&next_cursor=WTREGEN,2026-10-21 | 200 | 2026-11-17T13:55:05Z | 6c24333d914c | httpx 0.28.1 | stored |
| tests/fixtures/fred/v2_rel21_m2ns_first.json | https://api.stlouisfed.org/fred/v2/release/observations?release_id=21&format=json&limit=3&next_cursor=M2NS,1959-01-01 | 200 | 2026-11-17T13:55:15Z | 3fc06fe03463 | httpx 0.28.1 | stored |
| tests/fixtures/fred/v2_rel21_m2ns_recent.json | https://api.stlouisfed.org/fred/v2/release/observations?release_id=21&format=json&limit=6&next_cursor=M2NS,2026-06-01 | 200 | 2026-11-17T13:55:13Z | fb734a48e30a | httpx 0.28.1 | stored |
| tests/fixtures/fred/v2_rel266_jpnassets_first.json | https://api.stlouisfed.org/fred/v2/release/observations?release_id=266&format=json&limit=3&next_cursor=JPNASSETS,1998-04-01 | 200 | 2026-11-17T13:56:05Z | 7a01e418a5a1 | httpx 0.28.1 | stored |
| tests/fixtures/fred/v2_rel266_jpnassets_recent.json | https://api.stlouisfed.org/fred/v2/release/observations?release_id=266&format=json&limit=6&next_cursor=JPNASSETS,2026-07-01 | 200 | 2026-11-17T13:56:03Z | fdaa025d38e5 | httpx 0.28.1 | stored |
| tests/fixtures/fred/v2_rel271_ecbassetsw_first.json | https://api.stlouisfed.org/fred/v2/release/observations?release_id=271&format=json&limit=3&next_cursor=ECBASSETSW,1999-01-01 | 200 | 2026-11-17T13:56:01Z | dee965f2240f | httpx 0.28.1 | stored |
| tests/fixtures/fred/v2_rel271_ecbassetsw_recent.json | https://api.stlouisfed.org/fred/v2/release/observations?release_id=271&format=json&limit=6&next_cursor=ECBASSETSW,2026-10-16 | 200 | 2026-11-17T13:55:59Z | 24dff55083fa | httpx 0.28.1 | stored |
| tests/fixtures/fred/v2_rel379_rrpontsyd_first.json | https://api.stlouisfed.org/fred/v2/release/observations?release_id=379&format=json&limit=3&next_cursor=RRPONTSYD,2003-02-07 | 200 | 2026-11-17T13:55:11Z | 8c3438b61901 | httpx 0.28.1 | stored |
| tests/fixtures/fred/v2_rel379_rrpontsyd_recent.json | https://api.stlouisfed.org/fred/v2/release/observations?release_id=379&format=json&limit=8&next_cursor=RRPONTSYD,2026-11-09 | 200 | 2026-11-17T13:55:09Z | c820152061d5 | httpx 0.28.1 | stored |

### ice

| Fixture | URL (secrets removed) | HTTP | Fetched (UTC) | SHA-256 (first 12) | Client | Body |
|---|---|---|---|---|---|---|
| tests/fixtures/ice/rulebook_dollar_index.pdf | https://www.ice.com/publicdocs/rulebooks/futures_us/15_ICE_USDX_Futures_and_Options.pdf | 200 | 2026-11-17T14:02:03Z | cf253c126129 | httpx 0.28.1 | stored |

### nyfed

| Fixture | URL (secrets removed) | HTTP | Fetched (UTC) | SHA-256 (first 12) | Client | Body |
|---|---|---|---|---|---|---|
| tests/fixtures/nyfed/fail_bad_date.json | https://markets.newyorkfed.org/api/rp/reverserepo/propositions/search.json?startDate=2026-13-01&endDate=2026-13-02 | 400 | 2026-11-17T13:56:27Z | e3b0c44298fc | httpx 0.28.1 | stored |
| tests/fixtures/nyfed/rrp_early.json | https://markets.newyorkfed.org/api/rp/reverserepo/propositions/search.json?startDate=2003-02-01&endDate=2003-02-28 | 200 | 2026-11-17T13:56:25Z | be4f0469b79f | httpx 0.28.1 | stored |
| tests/fixtures/nyfed/rrp_last2.json | https://markets.newyorkfed.org/api/rp/reverserepo/all/results/last/2.json | 200 | 2026-11-17T13:56:20Z | 1172c31df754 | httpx 0.28.1 | stored |
| tests/fixtures/nyfed/rrp_search_window.json | https://markets.newyorkfed.org/api/rp/reverserepo/propositions/search.json?startDate=2026-11-09&endDate=2026-11-13 | 200 | 2026-11-17T13:56:23Z | 9502fbb52ed4 | httpx 0.28.1 | stored |

### pboc

| Fixture | URL (secrets removed) | HTTP | Fetched (UTC) | SHA-256 (first 12) | Client | Body |
|---|---|---|---|---|---|---|
| tests/fixtures/pboc/cn_2025_balance_sheet.htm | https://www.pbc.gov.cn/diaochatongjisi/attachDir/2026/01/2026011515582620291.htm | 200 | 2026-11-17T13:58:30Z | 33e72d1c2ed4 | httpx 0.28.1 | stored |
| tests/fixtures/pboc/cn_2025_bucket.html | https://www.pbc.gov.cn/diaochatongjisi/116219/116319/5570903/index.html | 200 | 2026-11-17T13:58:28Z | 58662cf7f4af | httpx 0.28.1 | stored |
| tests/fixtures/pboc/cn_2025_hbtjgl.html | https://www.pbc.gov.cn/diaochatongjisi/116219/116319/5570903/5570886/index.html | 200 | 2026-11-17T13:58:28Z | 3b9b610b6520 | httpx 0.28.1 | stored |
| tests/fixtures/pboc/cn_2025_money_supply.htm | https://www.pbc.gov.cn/diaochatongjisi/attachDir/2026/01/2026011515582640595.htm | 200 | 2026-11-17T13:58:32Z | c94755c94d40 | httpx 0.28.1 | stored |
| tests/fixtures/pboc/cn_2026_balance_sheet.htm | https://www.pbc.gov.cn/diaochatongjisi/attachDir/2026/11/2026111317255346807.htm | 200 | 2026-11-17T13:54:44Z | e41ac2b1a28f | httpx 0.28.1 | stored |
| tests/fixtures/pboc/cn_2026_bucket.html | https://www.pbc.gov.cn/diaochatongjisi/116219/116319/2026ntjsj/index.html | 200 | 2026-11-17T13:54:39Z | aabe885e1fdc | httpx 0.28.1 | stored |
| tests/fixtures/pboc/cn_2026_hbtjgl.html | https://www.pbc.gov.cn/diaochatongjisi/116219/116319/2026ntjsj/hbtjgl/index.html | 200 | 2026-11-17T13:54:41Z | 3c912a87867d | httpx 0.28.1 | stored |
| tests/fixtures/pboc/cn_2026_money_supply.htm | https://www.pbc.gov.cn/diaochatongjisi/attachDir/2026/11/2026111317321971322.htm | 200 | 2026-11-17T13:59:10Z | 435e52aac890 | httpx 0.28.1 | stored |
| tests/fixtures/pboc/cn_dcs_index.html | https://www.pbc.gov.cn/diaochatongjisi/116219/index.html | 200 | 2026-11-17T13:54:30Z | a49074bb7f27 | httpx 0.28.1 | stored |
| tests/fixtures/pboc/cn_fsr_latest.html | https://www.pbc.gov.cn/diaochatongjisi/116219/116225/2026111317040354319/index.html | 200 | 2026-11-17T13:58:14Z | caf7119e1820 | httpx 0.28.1 | stored |
| tests/fixtures/pboc/cn_fsr_list.html | https://www.pbc.gov.cn/diaochatongjisi/116219/116225/index.html | 200 | 2026-11-17T13:58:11Z | a73fbe36ce1e | httpx 0.28.1 | stored |
| tests/fixtures/pboc/cn_stats_years.html | https://www.pbc.gov.cn/diaochatongjisi/116219/116319/index.html | 200 | 2026-11-17T13:54:39Z | 6314e36292fe | httpx 0.28.1 | stored |
| tests/fixtures/pboc/en_balance_sheet.htm | https://www.pbc.gov.cn/diaochatongjisi/attachDir/2025/11/2025111913535679642.htm | 200 | 2026-11-17T13:58:44Z | d369f03066c0 | httpx 0.28.1 | stored |
| tests/fixtures/pboc/en_data_index.html | https://www.pbc.gov.cn/en/3688247/3688975/index.html | 200 | 2026-11-17T13:58:36Z | 3875d35a792b | httpx 0.28.1 | stored |
| tests/fixtures/pboc/en_latest_bucket.html | https://www.pbc.gov.cn/en/3688247/3688975/5571042/index.html | 200 | 2026-11-17T13:58:40Z | 7570c39ed2cc | httpx 0.28.1 | stored |
| tests/fixtures/pboc/en_money_banking.html | https://www.pbc.gov.cn/en/3688247/3688975/5571042/5571074/index.html | 200 | 2026-11-17T13:58:42Z | 2e4369b232fa | httpx 0.28.1 | stored |

### pypi

| Fixture | URL (secrets removed) | HTTP | Fetched (UTC) | SHA-256 (first 12) | Client | Body |
|---|---|---|---|---|---|---|
| tests/fixtures/pypi/httpx2_json.json | https://pypi.org/pypi/httpx2/json | 200 | 2026-11-17T14:01:38Z | 191d8e49ef2d | httpx 0.28.1 | stored |
| tests/fixtures/pypi/httpx_json.json | https://pypi.org/pypi/httpx/json | 200 | 2026-11-17T14:01:36Z | bb69a37ba295 | httpx 0.28.1 | stored |
| tests/fixtures/pypi/mcp_json.json | https://pypi.org/pypi/mcp/json | 200 | 2026-11-17T14:01:35Z | dbf6d84210b2 | httpx 0.28.1 | stored |

### terms

| Fixture | URL (secrets removed) | HTTP | Fetched (UTC) | SHA-256 (first 12) | Client | Body |
|---|---|---|---|---|---|---|
| tests/fixtures/terms/bis_legal.html | https://data.bis.org/help/legal | 200 | 2026-11-17T15:02:36Z | a7c09b1c978b | httpx 0.28.1 | stored |
| tests/fixtures/terms/bis_terms.html | https://www.bis.org/terms_conditions.htm | 301 | 2026-11-17T15:02:39Z | 2a1817479db0 | httpx 0.28.1 | stored |
| tests/fixtures/terms/bis_terms_hop1.html | https://www.bis.org/about/terms-conditions | 200 | 2026-11-17T15:02:39Z | 991b4821e5e5 | httpx 0.28.1 | stored |
| tests/fixtures/terms/boj_api_notice.pdf | https://www.stat-search.boj.or.jp/info/api_notice_en.pdf | 200 | 2026-11-17T15:02:33Z | 7773abb22c8a | httpx 0.28.1 | stored |
| tests/fixtures/terms/boj_notice.html | https://www.stat-search.boj.or.jp/info/notice_en.html | 200 | 2026-11-17T15:02:34Z | bbc5cd68e3e3 | httpx 0.28.1 | stored |
| tests/fixtures/terms/ecb_api_help.html | https://data.ecb.europa.eu/help/api/data | 200 | 2026-11-17T15:02:32Z | 5f567c12356b | httpx 0.28.1 | stored |
| tests/fixtures/terms/ecb_disclaimer.html | https://www.ecb.europa.eu/services/using-our-site/disclaimer/html/index.en.html | 200 | 2026-11-17T15:02:30Z | b9afe92cd8fb | httpx 0.28.1 | stored |
| tests/fixtures/terms/fed_disclaimer.html | https://www.federalreserve.gov/disclaimer.htm | 200 | 2026-11-17T15:02:39Z | e4175bbec5f5 | httpx 0.28.1 | stored |
| tests/fixtures/terms/fred_api_errors.html | https://fred.stlouisfed.org/docs/api/fred/errors.html | 200 | 2026-11-17T15:02:29Z | 0a3f119056ac | httpx 0.28.1 | stored |
| tests/fixtures/terms/fred_api_terms.html | https://fred.stlouisfed.org/docs/api/terms_of_use.html | 200 | 2026-11-17T15:02:28Z | 48474656e8b2 | httpx 0.28.1 | stored |
| tests/fixtures/terms/fred_legal.html | https://fred.stlouisfed.org/legal/ | 200 | 2026-11-17T14:59:34Z | 7d032ef70fb1 | httpx 0.28.1 | stored |
| tests/fixtures/terms/ice_product_page.html | https://www.ice.com/products/1216 | 200 | 2026-11-17T15:04:15Z | c1e53b20ca8a | httpx 0.28.1 | stored |
| tests/fixtures/terms/ice_website_terms.html | https://www.ice.com/privacy-security-center/terms-of-use | 200 | 2026-11-17T15:04:16Z | 17ee0cc193eb | httpx 0.28.1 | stored |
| tests/fixtures/terms/nyfed_home.html | https://www.newyorkfed.org/ | 200 | 2026-11-17T15:02:50Z | 6ab6f310c098 | httpx 0.28.1 | stored |
| tests/fixtures/terms/nyfed_op_policies.html | https://www.newyorkfed.org/markets/op_policies | 200 | 2026-11-17T15:04:02Z | e6710dbac4dc | httpx 0.28.1 | stored |
| tests/fixtures/terms/nyfed_terms.html | https://www.newyorkfed.org/privacy/termsofuse | 200 | 2026-11-17T15:04:00Z | 99386cb1f69e | httpx 0.28.1 | stored |
| tests/fixtures/terms/pbc_en_home.html | https://www.pbc.gov.cn/en/3688006/index.html | 200 | 2026-11-17T15:03:35Z | c74c813cb77b | httpx 0.28.1 | stored |
| tests/fixtures/terms/pbc_home.html | https://www.pbc.gov.cn/ | 200 | 2026-11-17T15:02:47Z | 63657df2f9f8 | httpx 0.28.1 | stored |
| tests/fixtures/terms/pbc_terms_1.html | https://www.pbc.gov.cn/rmyh/109345/index.html | 200 | 2026-11-17T15:03:35Z | b7c38be7c8a5 | httpx 0.28.1 | stored |
| tests/fixtures/terms/treasury_api_docs.html | https://fiscaldata.treasury.gov/api-documentation/ | 200 | 2026-11-17T15:02:50Z | 2d4de7142721 | httpx 0.28.1 | stored |
| tests/fixtures/terms/treasury_home.html | https://fiscaldata.treasury.gov/ | 200 | 2026-11-17T15:02:48Z | 6977ce0cbab6 | httpx 0.28.1 | stored |

### treasury

| Fixture | URL (secrets removed) | HTTP | Fetched (UTC) | SHA-256 (first 12) | Client | Body |
|---|---|---|---|---|---|---|
| tests/fixtures/treasury/fail_bad_field.json | https://api.fiscaldata.treasury.gov/services/api/fiscal_service/v1/accounting/dts/operating_cash_balance?fields=no_such_field&format=json | 404 | 2026-11-17T13:56:19Z | 0019dfc4b32d | httpx 0.28.1 | stored |
| tests/fixtures/treasury/ocb_first.json | https://api.fiscaldata.treasury.gov/services/api/fiscal_service/v1/accounting/dts/operating_cash_balance?sort=record_date&page[size]=3&format=json | 200 | 2026-11-17T13:56:13Z | d6d2bd8befdf | httpx 0.28.1 | stored |
| tests/fixtures/treasury/ocb_holiday_window.json | https://api.fiscaldata.treasury.gov/services/api/fiscal_service/v1/accounting/dts/operating_cash_balance?filter=record_date:gte:2026-11-09,record_date:lte:2026-11-13&page[size]=100&format=json | 200 | 2026-11-17T13:56:15Z | c25be773e61e | httpx 0.28.1 | stored |
| tests/fixtures/treasury/ocb_recent.json | https://api.fiscaldata.treasury.gov/services/api/fiscal_service/v1/accounting/dts/operating_cash_balance?sort=-record_date&page[size]=20&format=json | 200 | 2026-11-17T13:53:20Z | 25a4a4988731 | httpx 0.28.1 | stored |

### validation

| Fixture | URL (secrets removed) | HTTP | Fetched (UTC) | SHA-256 (first 12) | Client | Body |
|---|---|---|---|---|---|---|
| tests/fixtures/validation/alfred_series_sp500.meta.json | https://alfred.stlouisfed.org/series?seid=SP500 | 404 | 2026-11-17T15:13:18Z | e3b0c44298fc | httpx 0.28.1 | withheld (D-02) |
| tests/fixtures/validation/dbnomics_search_equity.json | https://api.db.nomics.world/v22/search?q=stock+market+index&limit=10 | 200 | 2026-11-17T15:10:28Z | ba0f644f5dd5 | httpx 0.28.1 | stored |
| tests/fixtures/validation/ecb_fm_availability_1.xml | https://data-api.ecb.europa.eu/service/availableconstraint/FM/M.US.USD.DS.EI.S_PCOMP.HSTA | 404 | 2026-11-17T15:12:19Z | 7f88cbbc94cd | httpx 0.28.1 | stored |
| tests/fixtures/validation/ecb_fm_availability_2.xml | https://data-api.ecb.europa.eu/service/availableconstraint/FM/M.U2.EUR.DS.EI.DJES50I.HSTA | 404 | 2026-11-17T15:12:21Z | e0f3811a9df1 | httpx 0.28.1 | stored |
| tests/fixtures/validation/ecb_fm_serieskeys.csv | https://data-api.ecb.europa.eu/service/data/FM?detail=serieskeysonly&format=csvdata | 200 | 2026-11-17T15:10:27Z | cddbdec61a01 | httpx 0.28.1 | stored |
| tests/fixtures/validation/fred_page_djia.meta.json | https://fred.stlouisfed.org/series/DJIA | 200 | 2026-11-17T15:12:59Z | 1a25ab0c3b06 | httpx 0.28.1 | withheld (D-02) |
| tests/fixtures/validation/fred_page_nasdaqcom.meta.json | https://fred.stlouisfed.org/series/NASDAQCOM | 200 | 2026-11-17T15:12:56Z | c0655d8d59ad | httpx 0.28.1 | withheld (D-02) |
| tests/fixtures/validation/fred_page_sp500.meta.json | https://fred.stlouisfed.org/series/SP500 | 200 | 2026-11-17T15:12:54Z | bc8ab4c59ca0 | httpx 0.28.1 | withheld (D-02) |
<!-- call-log:end -->
