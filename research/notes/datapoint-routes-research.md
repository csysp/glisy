# Route every GLI gap to a request (external research note)

**Status of this file: documentation-derived research supplied by the owner on 2026-11-18. It is NOT run evidence.**
It has no fixtures, no sidecars and no call records, and nothing in the repository tests reads it.
The research states that no live API was called while it was written: the sandbox it ran in refused every data host, so every recipe below is untested.
Where this file disagrees with a recorded fixture, the fixture wins (see the reconciliation below).
Edit made when saving: the trademarked name of the legacy dollar index is replaced by "[legacy dollar index]" (rule D8). Nothing else was changed.
Location: `research/notes/` is deliberately outside every scanned root (the legacy-level scan of the diagnostics notebook covers `docs`, `BUILD_BRIEF.md` and `.planning/research`; the naming and equity-id guards cover `research/phase1`, `methodology`, `tests/golden`, `tests/oracle` and `tests/fixtures_history`).

## Reconciliation with the repository's own records (orchestrator, 2026-11-18)

Checked against recorded fixtures before the research was acted on. Settled by our fixtures:

| Research says | What the repository shows | Effect |
|---|---|---|
| H.6 as FRED release 21 is "from memory"; RRPONTSYD's release is unknown | Recorded fixture names show H.4.1 = 20, H.6 = 21, H.10 = 17, RRPONTSYD = 379, ECBASSETSW = 271, JPNASSETS = 266 (`tests/fixtures/fred/`, `tests/fixtures_history/fred/`). | These release ids can be used as recorded. |
| The TGA closing balance is its own `account_type` row, `close_today_bal` is null; units and field unconfirmed | Confirmed in `tests/fixtures/treasury/ocb_recent.json`: row "Treasury General Account (TGA) Closing Balance" carries the value in `open_today_bal` (924618 on 2026-11-13), `close_today_bal` is the string `null`. | The silent-null risk is real. Unit still to be confirmed against WDTGAL. |
| NY Fed reverse-repo path and fields are memory-based | Recorded working calls (HTTP 200): `/api/rp/reverserepo/propositions/search.json?startDate=&endDate=` and `/api/rp/reverserepo/all/results/last/2.json` (`tests/fixtures/nyfed/`). The Phase 2 ON RRP input is built from 7,591 operations from the first. | The research's path differs from the one proven. |
| The old BOJ M2+CDs series code is unconfirmed | Recorded as `MAMS3ANM2C` (`tests/fixtures/boj/metadata_md02.csv`, `data_md02_m2cds_start.csv`). | The 60-month overlap test is ready to run. |
| The BIS x10 conversion "needs one direct test" | Done: 210 common months, maximum relative difference 1.235e-6 (`research/phase1/inputs/census_pboc.json`). | Factor confirmed. |
| Fed Data Download Program retirement dates; the full SDMX ZIP is 121.3 MB | Matches K26 and the recorder's 5 MB cap failure. | Strengthens the case against "Fed direct" as a fallback; the decision remains the owner's (K26). |

Contradicted by our fixtures:

- **"The 2021-08 entry has no support anywhere."** It has. The PBOC Balance Sheet table for 2021 carries the note that in August 2021 the IMF SDR allocation raised China's SDR holdings, booked at RMB 267.9 billion in "other foreign assets" (`tests/fixtures_history/pboc/bs_2021.htm`, quoted in `census_pboc.json`). It is a total-assets note, not an M2 change; the research looked only for M2 changes.
- **"Retrying the same URLs will keep failing, so re-crawl."** Only partly. Recorded retries show intermittent answers: the 2003 and 2004 balance-sheet pages returned 404 and then 200 on the first retry, 2005 to 2007 on the second, and the same money-supply URL flipped 200, 404, 200 (`tests/fixtures_history/pboc/retry_*`, `recheck_*`). The six 2009 to 2014 balance-sheet pages still returned 404 after two attempts each. The research's re-upload explanation is a hypothesis.

Useful and untested (needs a key, a host or an owner decision): the FRED v1/v2 split with one key used two ways (K22 already found the split); the chunked ALFRED backfill (the recorded 801 WALCL vintages fit one request under the 2,000-date cap); the NBS easyquery retirement as a likely reason the DBnomics NBS series stops at 2026-02; the 2026 release calendars; the dates of the legacy dollar levels (they come from news pages that were not fetched, so under the Phase 2 rule, "determinable from files in this repository", the check stays "not run" until a recorded source exists); the ICE methodology page as a source for the dollar-index constant (K27 is still open).

Everything below this line is the research as supplied.

---

# Route every GLI gap to a request

Every item on the owner's gap list now has a named route. There is a host, an endpoint and a concrete request recipe, plus a statement of what still has to be proven from the deployment host. Five findings change the build before any connector is written. First, the Federal Reserve is retiring its Data Download Program: custom packages went on 12 Nov 2026, preformatted packages go on 31 Mar 2027 and the pages disappear on 1 Jul 2027, so "Fed direct" can no longer be a fallback. FRED v2 bulk release pulls, or the Board's new XML release files, replace it. Second, FRED's two API versions authenticate differently and only v1 serves vintages, which explains the 400 the build hit. Third, the ALFRED backfill needs roughly 15 to 50 multi-vintage requests rather than the estimated ~11,488 single-vintage ones. Fourth, China's two weakest points have plausible causes. The NBS easyquery API behind DBnomics' China M2 was retired in May 2026, and the 2009–2014 PBOC 404s line up with a bulk re-upload of the statistics tables in November 2025. Fifth, the remaining "unknowns" turn out to be routine: Japan's current M2 simply starts in April 2003, the legacy dollar values date to 30 Oct and 13 Nov 2026, and the dollar-index constant is printed in ICE's own methodology. **No live API was called in this research.** The sandbox proxy refused every data host, so every recipe below is documentation-derived and untested, and the gap "deployment-host reachability" can only be closed by running these recipes from the chosen host. The work left splits three ways: steps the build can take now with a FRED key, two owner decisions (whether to allow the akshare hosts, and which equity and Bitcoin data licences to accept), and checks blocked until the deployment host is named.

## Five findings that change the build before the connectors are written

The gap list was written on the assumption that each missing route was missing only because nobody had run it yet. For several items the research found that the route itself has moved.

**The Fed Direct fallback is being withdrawn.** The H.4.1 download page states that "the Build Your Package function in the Data Download Program has been retired". It also says the Board "plans to remove the preformatted data package option on March 31, 2027, in preparation for the July 1, 2027, DDP page removal". It names FRED and "the XML format on Board statistical release pages" as the alternatives ([Fed DDP H.4.1](https://www.federalreserve.gov/DataDownload/Choose.aspx?rel=H41)). What remains on that page are eight "Last 1 Obs" table CSVs of 1.1–107.7 KB and a **121.3 MB SDMX ZIP of all H.4.1 data**. That ZIP is why the recorder's 5 MB cap failed. The removal timetable is confirmed in the Board's announcements feed: build-your-package removal was announced on 16 Jul 2026 and carried out on 12 Nov 2026 ([Fed H.4.1 feed](https://www.federalreserve.gov/feeds/h41.html)). The design's fallback for WALCL, WDTGAL and M2NS should therefore become FRED v2 bulk release pulls, backed by the Board's XML release files. Check K26 should be closed as "retired", not re-attempted.

**FRED v1 and v2 are different products.** v2, launched on 4 Nov 2025 ([FRED news](https://news.research.stlouisfed.org/2025/11/fred-launches-new-version-of-api/)), has one documented endpoint, `fred/v2/release/observations`. It takes the key as `Authorization: Bearer <key>` ([FRED v2 key](https://fred.stlouisfed.org/docs/api/fred/v2/api_key.html)) and documents no `realtime_start`, `realtime_end` or `vintage_dates` parameter ([FRED v2 release/observations](https://fred.stlouisfed.org/docs/api/fred/v2/release_observations.html)). The Board's migration guide states the split plainly: "Version 1 retrieves metadata and observations for individual series. Version 2 downloads an entire release" ([Fed Board FRED guide](https://www.federalreserve.gov/data/ddp-fred-user-guide.htm)). v1 expects `api_key=` in the query string and returns 400 when the key is missing ([FRED errors](https://fred.stlouisfed.org/docs/api/fred/errors.html)). That matches the gap list's observation that v1 answers 400 to the header alone. The build therefore needs **one key used two ways**: in the query string for v1 vintage and calendar calls, and as a Bearer header for v2 snapshots.

**The ALFRED backfill is minutes of work, not a volume problem.** v1 `series/observations` accepts a comma-separated `vintage_dates` list of up to 2,000 dates for JSON or XML (1,000 for CSV), and `output_type=2` returns all observations by vintage date ([FRED series/observations](https://fred.stlouisfed.org/docs/api/fred/series_observations.html)). One client author reports that the 2,000 cap is undocumented and cannot be paged past ([pystlouisfed](https://tomaskoutek.github.io/pystlouisfed/strange.html)). With one `vintagedates` call per series and chunks of roughly 600 dates, the 14 series need **about 15 to 50 requests**, against the gap list's 11,488 single-vintage requests (5,410 for the pillar inputs). That count is the research's own estimate, built from inferred vintage counts. It is not a measurement.

**Two China failures have upstream causes.** The `mbk-dev/nbsc` client states that NBS "retired the `easyquery.htm` API (returns 403 since May 2026)" and moved to new endpoints under `data.stats.gov.cn/dg/website/publicrelease/web/external/` ([mbk-dev/nbsc](https://github.com/mbk-dev/nbsc)). That timing matches the DBnomics NBS series stopping at 2026-02, although the link is inferred. Separately, current PBOC table files sit under a new `attachDir/2025/11/` path scheme, and even 2024-year tables were posted there ([PBOC 2024 DCS](https://nanjing.pbc.gov.cn/diaochatongjisi/attachDir/2025/11/2025111416431093495.htm)). The most likely explanation for the six 2009–2014 404s is therefore a November 2025 bulk re-upload that replaced the old URLs. If so, retrying the same URLs will keep failing and the year pages must be re-crawled.

**Several "unknowns" are routine.** BOJ's current Money Stock series begins in April 2003, so the 2003-01..03 nulls are expected ([BOJ ntms25](https://www.boj.or.jp/en/statistics/outline/notice_2008/ntms25.htm)). The legacy values date to the [legacy dollar index] close of 101.88 on Friday 30 Oct 2026 ([RTTNews](https://www.rttnews.com/3707146/dollar-rallied-last-week-amidst-rate-hike-bets.aspx)) and a reading of 103.412 at 15:00 New York time on Friday 13 Nov 2026 ([Xinhua via The Star](https://www.thestar.com.my/news/world/2026/11/14/us-dollar-ticks-up)). ICE's FX Indices methodology v3.1 (valid from 2 Apr 2021) prints "[legacy dollar index]: 50.14348112" in §5.1 on p. 9 and the six weights on p. 10 ([ICE methodology v3.1](https://www.ice.com/publicdocs/data/ICE_FX_Indexes_Methodology.pdf)). One caveat applies to everything above. The research ran by web search and fetch only. The proxy returned 403 at CONNECT for FRED, ECB, BOJ, Treasury, BIS, DBnomics, IMF, NBS, PBOC, Eastmoney and the Wayback Machine. "Verified" in this report therefore means "read on a primary documentation or series page", never "observed in an API response".

The table maps each gap-list item to its route and its status after this research.

| Gap item | Route | Status after research |
|---|---|---|
| 1.1 FRED v1 with key | `api.stlouisfed.org/fred/series/observations?api_key=` | Docs verified; needs key and host test |
| 1.2 FRED release dates | `fred/release/dates?include_release_dates_with_no_data=true` | Docs verified; H.6 and RRP release IDs inferred |
| 1.3 ALFRED backfill, downloaddata POST | v1 `vintagedates` + chunked `vintage_dates`, `output_type=2`; drop the POST | Method verified; counts estimated |
| 1.4 PBOC machine API | None; crawl year pages by link text on www/camlmac/nanjing mirrors | Structure verified; locator untested |
| 1.5 akshare upstreams | Eastmoney `RPT_ECONOMY_CURRENCY_SUPPLY`, Sina `MacPage_Service` events 1/8 | Names from a Rust port; owner decision |
| 1.6 Fed DDP package | Retired; FRED v2 `release_id=20` or Board XML | Closed as retired |
| 1.7 ECB EI code list, FM history | `dataflow/ECB/FM?references=all`; `detail=serieskeysonly` / `nodata` | EI meaning verified; IDs and history open |
| 1.8 Release calendars | FRED release dates; Fed, ECB, BOJ calendars; PBOC Advance Release Calendar | 2026 dates verified; 2027 partly open |
| 1.9 HTTP 429 | Documented only for FRED (120/min) | Others undocumented; policy defined |
| 1.10 DBnomics, IMF, NBS terms | Three terms pages read | Verified; data.stats.gov.cn and PBOC terms open |
| 1.11 Host reachability | Smoke-test script from host | Open until host is named |
| 2 Hosts | Most need no allowlisting; two need decision | See section 2 |
| 3 Datapoints | Per item below | Mostly closed or reduced to one test |
| 4 Returns, licences | French library, Shiller, Coin Metrics, FRED mirrors | Options sourced; owner decision |
| 5 Data quality | 2011-10 and 2018-01 steps, ×10 check, seam tests | Explanations partial; build must test |
| 6 Infrastructure | Measure on host | Open until host is named |

## Section 1: the thirteen routes never run now have recipes

### FRED v1, release dates and the ALFRED backfill (items 1–3)

Getting a key is inferred from the announcement and the key page: create a free fred.stlouisfed.org account and request a key under My Account > API Keys. The key is a 32-character lowercase alphanumeric string. v1 allows **120 requests per minute before a 429**, and "not complying with the throttling can result in a temporary block" ([FRED errors](https://fred.stlouisfed.org/docs/api/fred/errors.html)). The recipes below put the key in the query string for v1 and in the header for v2.

```bash
# v1 point-in-time (key in query string; header alone returns 400)
curl -s "https://api.stlouisfed.org/fred/series/observations?series_id=M2NS&api_key=$FRED_KEY&file_type=json&realtime_start=2020-01-01&realtime_end=2020-01-31"

# v2 current-vintage bulk snapshot of a whole release (key in header)
curl -s -H "Authorization: Bearer $FRED_KEY" \
  "https://api.stlouisfed.org/fred/v2/release/observations?release_id=20&format=json"
# page with &next_cursor=<value> while has_more is true; re-pull a series if its last_updated changed mid-request
```

The v2 response carries `series_id`, `units`, `seasonal_adjustment`, `last_updated` and string `value` fields, with "." for missing values. The page warns that data may be mid-update during a request ([FRED v2 release/observations](https://fred.stlouisfed.org/docs/api/fred/v2/release_observations.html)). Compare `last_updated` before and after each pull. Pulling H.4.1 (release 20), H.6 and H.10 (release 17) this way should take about three requests per run.

Release dates come from v1. With `include_release_dates_with_no_data=true`, `fred/release/dates` returns future scheduled dates as a `release_dates` array of `{release_id, date}`. The default excludes them ([FRED release/dates](https://fred.stlouisfed.org/docs/api/fred/release_dates.html)). H.4.1 is release 20 ([FRED rid=20](https://fred.stlouisfed.org/release/tables?rid=20)) and H.10 is release 17 ([ALFRED rid=17](https://alfred.stlouisfed.org/release?rid=17)). H.6 as release 21 is from memory, and RRPONTSYD's release ID is unknown. Confirm both with `fred/series/release` before hard-coding them.

```bash
curl -s "https://api.stlouisfed.org/fred/series/release?series_id=M2NS&api_key=$FRED_KEY&file_type=json"       # confirm H.6 id
curl -s "https://api.stlouisfed.org/fred/series/release?series_id=RRPONTSYD&api_key=$FRED_KEY&file_type=json"  # unknown id
curl -s "https://api.stlouisfed.org/fred/release/dates?release_id=20&api_key=$FRED_KEY&file_type=json&include_release_dates_with_no_data=true&realtime_start=2026-11-18&sort_order=asc&limit=60"
```

The ALFRED backfill follows the same pattern for each of the 14 series. First call `fred/series/vintagedates?series_id=<id>&limit=10000` once to list every vintage. Then split the list into chunks of about 500–700 dates and call `series/observations` with `output_type=2&vintage_dates=<chunk>` for each chunk. The chunk size is set by URL length, not by the API cap: 2,000 dates at 11 characters each is about 22 KB of query string, beyond the ~8 KB many proxies accept. A wide `realtime_start=1776-07-04&realtime_end=9999-12-31&output_type=1` window avoids the date list entirely. Whether the 2,000 cap binds there is unverified. FRED and ALFRED share these URLs, and ALFRED behaviour comes purely from the real-time period ([FRED vs ALFRED](https://fred.stlouisfed.org/docs/api/fred/fred_vs_alfred.html)). The ALFRED website's "Download Data" POST should be dropped: no documented stable form was found, and the API route does the same job within terms.

The research estimates about four requests each for the weekly H.4.1 and H.10 series and about two for M2NS. It also estimates a total under about 50, or roughly one minute at a self-imposed 60 requests per minute. Every per-series count is inferred. Running the `vintagedates` step first measures them. One documented quirk should go into the client: `realtime_start` set to today can fail as "after today's date", which a client author attributes, unverified, to the server's US/Central clock ([pystlouisfed](https://tomaskoutek.github.io/pystlouisfed/strange.html)). The Philadelphia Fed's real-time M2 file (`m2QvMd.xlsx`) offers quarterly vintages since 1971:Q2. It is **seasonally adjusted**, so it can cross-check M2SL but cannot stand in for M2NS ([Philadelphia Fed RTDSM M2](https://www.philadelphiafed.org/surveys-and-data/real-time-data-research/m2)).

One FRED item stays open: the Terms of Use page could not be fetched. The required notice, caching rules and redistribution limits are unverified, and so are whether v2 has an undocumented rate limit and the exact 429 body and `Retry-After` behaviour.

### PBOC tables and the akshare upstreams (items 4–5)

The PBOC has no machine API, so the route is a crawler. Year index pages live under `/diaochatongjisi/116219/116319/<yearId>/index.html` with opaque numeric IDs, for example 116372 for 2006, 116363 for 2009 and 116360 for 2010. From 2009 these pages split into sub-category pages with IDs in the 1165xx range ([2009 credit page](https://camlmac.pbc.gov.cn/diaochatongjisi/116219/116319/116363/116566/index.html); [2010 credit page](https://www.pbc.gov.cn/diaochatongjisi/116219/116319/116360/116540/index.html)). Table files use two schemes. The older `fileDir/resource/cms/YYYY/MM/<17 digits>.htm` scheme is seen for 2016–2023 ([2015 balance sheet](https://nanjing.pbc.gov.cn/diaochatongjisi/fileDir/resource/cms/2016/01/2016011510420280670.htm)). The newer `attachDir/YYYY/MM/<digits>.htm|.xls|.pdf` scheme is seen for 2025 ([www attachDir](https://www.pbc.gov.cn/diaochatongjisi/attachDir/2025/11/2025110510260596858.htm)). Identical paths are served on the www., camlmac. and nanjing. hosts. Revised files are re-uploaded under new paths: the 2017 money supply table reappeared under `cms/2018/04/` after the January 2018 method change ([2017 money supply](https://camlmac.pbc.gov.cn/diaochatongjisi/fileDir/resource/cms/2018/04/2018041812261055101.htm)). URLs therefore cannot be constructed and must be discovered. The locator procedure, inferred and untested, has six steps:

1. Fetch the 统计数据 root `/diaochatongjisi/116219/116319/index.html`.
2. Collect the anchors matching `^(\d{4})年统计数据`.
3. On each year page and one sub-page level down, keep the links whose text contains 货币当局资产负债表 (Balance Sheet of Monetary Authority) or 货币供应量 / 存款性公司概览 (Money Supply / Depository Corporations Survey).
4. Prefer `.xls` files, then `.htm`, then `.pdf`.
5. Parse rows by label (总资产 for total assets; 货币和准货币 or M2), never by position.
6. On a 404, try the same path on the other two mirrors, then re-crawl the year page.

The page also needs a guard. From memory, not verified, pbc.gov.cn has served a JavaScript cookie challenge with status 412 on some paths. Treat any non-table HTML response as a failure, and do not parse it.

The akshare route is a decision, not a technical gap. A Rust port of akshare shows `macro_china_money_supply` calling the Eastmoney datacenter report `RPT_ECONOMY_CURRENCY_SUPPLY`. It shows `macro_china_supply_of_money` and `macro_china_central_bank_balance` calling `https://quotes.sina.cn/mac/api/jsonp_v3.php/SINAREMOTECALLCALLBACK/MacPage_Service.get_pagedata` with `cate=fininfo` and `event=1` or `event=8` respectively ([docs.rs akshare china.rs](https://docs.rs/crate/akshare/0.1.2/source/src/macro_data/china.rs)). From memory of the Python source, unverified, the direct Eastmoney call would be:

```bash
curl -s "https://datacenter-web.eastmoney.com/api/data/v1/get?reportName=RPT_ECONOMY_CURRENCY_SUPPLY&columns=ALL&sortColumns=REPORT_DATE&sortTypes=-1&pageSize=500"
```

Both upstreams republish PBOC figures. They provide a second channel to the same numbers, not an independent source. The Python akshare source was not read, so host and parameter details may differ from the Rust port.

### The Fed DDP package (item 6)

Close this item as retired. If a Fed-direct check is still wanted until March 2027, the 1.1 KB H.4.1 Table 1 "Last 1 Obs" CSV is the right size for a weekly cross-check. The full archive at `https://www.federalreserve.gov/DataDownload/Output.aspx?rel=H41&filetype=zip` is 121.3 MB ([Fed DDP H.4.1](https://www.federalreserve.gov/DataDownload/Choose.aspx?rel=H41)). By analogy, H.6 and H.10 have also lost custom selection, but their pages were not read. The Board has published a crosswalk from DDP series IDs to FRED IDs ([Fed Board FRED guide](https://www.federalreserve.gov/data/ddp-fred-user-guide.htm)). After March 2027 the only Board-hosted route is the XML file on each release page, under `/releases/h41/<yyyymmdd>/`. Its URL and size were not read, so the build must fetch a release page once to learn the file pattern.

### ECB instrument EI and FM history (item 7)

`EI` is not a BSI code. It is the "Equity/index" value of the FM dataflow's "Financial market instrument" dimension, as shown in the key `FM.M.U2.EUR.DS.EI.DJES50I.HSTA`, which is the monthly EURO STOXX 50 series ([ECB FM series](https://data.ecb.europa.eu/data/datasets/FM/FM.M.U2.EUR.DS.EI.DJES50I.HSTA)). FM is small: DBnomics counts 115 series, with seven instrument codes and three providers ([DBnomics ECB/FM](https://db.nomics.world/ECB/FM)). The ECB documents `references=children` and `references=Codelist` for pulling a structure together with its code lists ([ECB metadata help](https://data.ecb.europa.eu/help/api/metadata); [ECB metadata examples](https://data.ecb.europa.eu/help/metadata-examples)). Those calls resolve the code-list ID without guessing:

```bash
curl -s "https://data-api.ecb.europa.eu/service/dataflow/ECB/FM?references=all"
curl -s "https://data-api.ecb.europa.eu/service/data/FM/D..EUR.DS.EI..HSTA?detail=serieskeysonly&format=csvdata"
curl -s "https://data-api.ecb.europa.eu/service/data/FM/D.U2.EUR.DS.EI.DJES50I.HSTA?firstNObservations=1&format=csvdata"   # history start
```

The availability 404 is consistent with the ECB's own definition of 404 as "no results matching the query", for example from an over-specified key. An unimplemented feature would return 501 instead ([ECB status codes](https://data.ecb.europa.eu/help/api/status-codes)). Treat `availableconstraint` as optional and discover keys with `serieskeysonly`. The likely code-list ID `CL_INSTRUMENT_FM` and DSD ID `ECB_FMD1` are from memory. So is the EURO STOXX 50 history start of around 1986–1991. All three remain open until the calls above run. Two data points argue against relying on FM for validation. Its series page showed "last updated 1 December 2025", which may be a stale cache. And `HSTA` is a monthly average of daily closes, not a month-end close.

(Orchestrator note: the third call above, `firstNObservations=1`, returns an observation value of an equity index. The "before any returns data is touched" rule means it is NOT to be run in this phase; the follow-up check uses structure and availability calls only.)

### Forward release calendars (item 8)

The Fed's 2026 dates are now known. H.4.1 is released Thursdays at 4:30 pm ET, moving to Friday 27 Nov for Thanksgiving. H.6 is released on Tue 24 Nov and Tue 22 Dec at 1:00 pm ET. H.10 is released Mondays at 4:15 pm ET ([Fed calendar Nov 2026](https://www.federalreserve.gov/newsevents/2026-november.htm); [Fed calendar Dec 2026](https://www.federalreserve.gov/newsevents/2026-december.htm)). October US M2 therefore lands on 24 Nov 2026.

Euro area M2 is scheduled for 26 Nov 2026, 30 Dec 2026 and 29 Jan 2027, at 10:00 CET. No later dates are posted ([ECB statistical calendar](https://www.ecb.europa.eu/press/calendars/statscal/mfm/html/stprmp.en.html)).

For Japan, November Money Stock is released on 9 Dec 2026 at 08:50 JST, and the ten-day BOJ Accounts appear at 10:00 JST two to four business days after each 10th, 20th and month-end ([BOJ release schedule](https://www.boj.or.jp/en/about/calendar/index.htm); [BOJ ten-day accounts](https://www.boj.or.jp/en/statistics/boj/other/acmai/index.htm)). BOJ's full July 2026 to June 2027 schedule is an XLSX file at `https://www.boj.or.jp/en/statistics/outline/tkohyos.xlsx` that the fetch tool could not parse ([BOJ outline](https://www.boj.or.jp/en/statistics/outline/index.htm)). The connector should download it and parse it with an XLSX library.

For China, M2 arrives around the 10th–15th of M+1. September 2026 data was published on 14 Oct 2026 ([SMM](https://news.metal.com/newscontent/104157548-pboc-social-financing-rose-rmb2746-trillion-in-first-three-quarters-new-loans-hit-rmb1152-trillion)). The PBOC's Advance Release Calendar XLS sits on its English statistics page and was not opened ([PBOC English statistics](https://camlmac.pbc.gov.cn/en/3688247/3688975/3718246/4467044/index.html)). Chinese New Year 2027 falls on Saturday 6 Feb, with a reported 5–11 Feb holiday ([ExamineChina](https://www.examinechina.com/holidays-in-china-2027/)). The connector should therefore not treat a missing January 2027 print on the 15th as an error.

Still open: the Fed's 2027 calendars, the PBOC balance-sheet release day, and the official State Council holiday notice.

### HTTP 429 behaviour (item 9)

This item cannot be closed by research, and should not be closed by provoking servers. The documented contracts differ by source:

| Source | Documented limit | 429 documented? |
|---|---|---|
| FRED v1 | 120 requests per minute | Yes |
| ECB | None; failure statuses are 500 and 503 | No ([ECB status codes](https://data.ecb.europa.eu/help/api/status-codes)) |
| BOJ | No numeric limit; "excessive access" can lead to suspension | No ([BOJ API notice](https://www.stat-search.boj.or.jp/info/api_notice_en.pdf)) |
| DBnomics | None published | No ([DBnomics legal terms](https://docs.db.nomics.world/legal-terms/)) |
| IMF (legacy) | 10 requests per 5 seconds per IP | No; the page probably describes the retired service ([IMF datahelp](https://datahelp.imf.org/knowledgebase/articles/630877-api)) |
| Treasury Fiscal Data | None documented | 429 possible, per a secondary source only |

The build should apply one policy everywhere. Use a client-side token bucket at no more than one request per second. Honour `Retry-After` when present, otherwise back off for 60, 120 and 240 seconds with jitter. Stop after about five tries and treat repeated 429s, or any unexplained 4xx, as a possible block that pauses the run. Log raw error bodies so that the real contracts accumulate during live running. The BOJ's R client waits at least one second between calls because "the BOJ prohibits high-frequency access" ([bojapi](https://rdrr.io/cran/bojapi/f/README.md)). The ECB supports `If-Modified-Since` (returning 304) and `updatedAfter`, which keep re-polls cheap ([ECB API tips](https://data.ecb.europa.eu/help/api/useful-tips)).

### DBnomics, IMF and NBS terms (item 10)

DBnomics data "is subject to the same license and terms of use as its original source provider". Its aggregated datasets are under the ODbL, and it "will not redistribute paid data" ([DBnomics legal terms](https://docs.db.nomics.world/legal-terms/); [DBnomics FAQ](https://docs.db.nomics.world/faq/)). Attribution must therefore name the IMF or NBS, not DBnomics alone.

The IMF allows download, redistribution and derivative works with attribution. It requires permission for commercial reuse (copyright@imf.org) and for "bulk downloads by automated technology", and it prohibits LLM training without permission ([IMF terms](https://www.imf.org/en/about/copyright-and-terms)). A large IMF backfill should therefore be cleared with datahelp@imf.org first.

NBS allows download and "reasonable and good faith" quoting, provided [www.stats.gov.cn](https://www.stats.gov.cn) is credited in a prominent position ([NBS terms](https://www.stats.gov.cn/english/nbs/200701/t20070104_59236.html)).

Still open: the data.stats.gov.cn portal terms, the PBOC copyright notice that sits behind NBS's M2, the new IMF API base URL and whether its key is mandatory, and China's lag in the IMF MFS datasets (`MFS_MA`, `MFS_CBS`, `MFS_DC`) ([IMF MFS_MA](https://data.imf.org/en/datasets/MFS_MA)). DBnomics stays a fallback only. That role makes sense: its NBS feed is likely broken upstream.

### Deployment-host reachability (item 11)

Research cannot close this item. PBOC table files were readable through an external fetch service from outside China, so there is no evidence of a hard geo-block on those paths ([2015 table](https://nanjing.pbc.gov.cn/diaochatongjisi/fileDir/resource/cms/2016/01/2016011510420280670.htm)). But the sandbox's own 403s say nothing about the AI box or the OpenClaw machine. The closing procedure is a smoke-test script, run once from the named host and committed with its output. It requests one small resource per host:

```text
api.stlouisfed.org              v1 observations (query key) and v2 release (Bearer)
[www.federalreserve.gov](https://www.federalreserve.gov)          H.4.1 release page (XML link discovery)
api.fiscaldata.treasury.gov     operating_cash_balance, page[size]=5
markets.newyorkfed.org          reverse-repo results search (path to confirm)
data-api.ecb.europa.eu          one ILM and one BSI key, plus dataflow/ECB/FM
[www.ecb.europa.eu](https://www.ecb.europa.eu)               monetary-developments calendar page
[www.stat-search.boj.or.jp](https://www.stat-search.boj.or.jp)       getMetadata?db=MD02 and db=BS01
[www.boj.or.jp](https://www.boj.or.jp)                   tkohyos.xlsx
[www.pbc.gov.cn](https://www.pbc.gov.cn), camlmac., nanjing.   statistics root page and one known table file
stats.bis.org / data.bis.org    one WS_CBTA China query
web.archive.org                 one CDX query (only if PBOC re-crawl fails)
```

Record the status, latency, content type and the first bytes of each response. A 200 that returns HTML where CSV or a table was expected counts as a failure.

## Section 2: only two host groups need an allow decision

Most of the hosts on the gap list are not needed. The **Eastmoney and Sina hosts** (data.eastmoney.com, datacenter-web.eastmoney.com, finance.sina.com.cn, quotes.sina.cn) carry the akshare cross-check, and allowing them is the owner's call. The argument for allowing them is a cheap second channel for China M2 and the PBOC balance sheet. The argument against is that both are unofficial scrape targets republishing PBOC figures with no stated terms. The NBS new endpoint, reached through okama-macro's nbsc module ([okama-macro](https://github.com/mbk-dev/okama-macro)), is a more official second channel. If that is preferred, `data.stats.gov.cn` is the host to allow instead.

Of the footer-link hosts, **fiscal.treasury.gov** is a different Fiscal Service site. The API lives at `api.fiscaldata.treasury.gov` ([Fiscal Data DTS](https://fiscaldata.treasury.gov/datasets/daily-treasury-statement/deposits-withdrawals-operating-cash)), so the build never needs the footer host. Nothing found suggests that chinamoney.com.cn carries M2 or the balance sheet; that view comes from memory and is unverified. yield.chinabond.com.cn was not researched and has no role in the inputs. Neither needs requesting.

Stooq and Yahoo stay excluded. Stooq has required an API key since about March 2026 ([pandas-datareader #1012](https://github.com/pydata/pandas-datareader/issues/1012)), and Yahoo's client breakage dates from 2025 ([yfinance #2422](https://github.com/ranaroussi/yfinance/issues/2422)). pboc-dli.cn and pboc.vercel.app were not researched. Since pboc.io is not a statistics API (K35), they have no claim to be requested.

The hosts the build does need are those in the smoke-test list above. Item 3.2 adds **web.archive.org** as a conditional host for the PBOC recovery.

## Section 3: most weak datapoints reduce to one test each

**Point-in-time vintages (3.1).** True vintages exist only for the US leg, via the ALFRED recipe in item 1.3. For the ECB, BOJ, PBOC and BIS legs, vintages start at the service's first stored fetch. Every backtest must state that. Revision sizes (3.10, U-31) cannot be known until live months accumulate. The ALFRED backfill does, however, give the US M2 and H.4.1 revision history immediately, and that history is the first measured revision distribution the flash and nowcast error figures can include.

**China total assets, 73 BIS-filled months (3.2).** Recovery is a ladder of steps, cheapest first. First, retry each 404 path on the camlmac. and nanjing. mirrors. Second, re-crawl the 2009–2014 year pages (IDs near 116360 and 116363) by link text, as in item 1.4. Third, only if both fail, query the Wayback Machine from the host:

```bash
curl -s "https://web.archive.org/cdx/search/cdx?url=pbc.gov.cn/diaochatongjisi/116219/116319/*&output=json&fl=timestamp,original,statuscode,mimetype&filter=statuscode:200&collapse=urlkey"
# replay raw bytes: https://web.archive.org/web/<timestamp>id_/<original>
```

Whether captures exist is unknown. The CDX syntax comes from standard Wayback conventions, not from a page read in this session.

The 2002 survey page should sit in the 1163xx ID range near 2006's 116372; its exact ID was not found. BIS states that its China series is the PBOC monthly balance sheet from January 2002, updated once a quarter ([BIS CBTA documentation](https://www.bis.org/pages/statistics/cbta-documentation.pdf)). The next update is due 26 Nov 2026 ([BIS CBTA](https://data.bis.org/topics/CBTA)). BIS therefore remains the audit series for any month the crawler cannot recover. The BIS API key structure is unconfirmed. The expected form is `https://stats.bis.org/api/v2/data/dataflow/BIS/WS_CBTA/1.0/{key}?format=csv`, from the design-phase notes, unverified.

**PBOC tables before 2008 (3.3).** They exist. A 2006 statistics page lists 16 tables, including the Balance Sheet of Monetary Authority, the Depository Corporations Survey and the Money Supply table ([PBOC 2006 page](https://camlmac.pbc.gov.cn/diaochatongjisi/116219/116319/116372/index.html)). The 2008 listing's six tables and the 2002–2005 and 2007 pages still need opening. Whether 1999–2001 tables are hosted is open.

**China M2 from a single source (3.4).** There is still no independent current machine source, and none is likely, because every channel republishes the PBOC. The candidate second channels, in order of officialness, are:

1. The NBS new endpoints `getEsDataByCidAndDt` and `stream/esData`, keyed by the UUID pairs in nbsc's `codes.json`, with `get_m2` from 1999 ([mbk-dev/nbsc](https://github.com/mbk-dev/nbsc)).
2. IMF MFS, for history.
3. Eastmoney or Sina, if allowed.

News reports of each release, such as September 2026 M2 at RMB 359.63 trillion, +7.2% y/y ([SMM](https://news.metal.com/newscontent/104157548-pboc-social-financing-rose-rmb2746-trillion-in-first-three-quarters-new-loans-hit-rmb1152-trillion)), serve as manual spot checks.

**Japan M2 (3.5).** The current M2 series was published in June 2008 as retroactive data for April 2003 to March 2008. BOJ states that "there is discontinuity between the two series" and publishes no linked series ([BOJ ntms25](https://www.boj.or.jp/en/statistics/outline/notice_2008/ntms25.htm)). The former "M2+CDs" series runs "from April 1998 through April 2008", and "M2 can be analyzed from 1967 onward using data of M2 + CDs in the former series" ([BOJ notest31](https://www.boj.or.jp/en/statistics/outline/note/notest31.htm)).

That gives a **60-month overlap (2003-04 to 2008-03), or 61 months if April 2008 is counted**. The 2003-01..03 fill is therefore a genuine definition splice, and the existing flag is the right treatment. The constant-gap test should not be expected to pass. The current series excludes securities companies, tanshi companies and nonresidents from money holders, and the two series treat nonresident yen deposits differently ([BOJ notest31](https://www.boj.or.jp/en/statistics/outline/note/notest31.htm)). Both differences move over time. Test the level gap and the ratio over the overlap. If the ratio is the more stable of the two, back-cast with a ratio anchored on 2003-04.

The old series code was not confirmed. The likely route, inferred, is `getMetadata` on `MD02` filtered for "M2+CDs", "former" or "Reference", falling back to `MD01` or `MD04`:

```bash
curl -s "https://www.stat-search.boj.or.jp/api/v1/getMetadata?db=MD02&lang=en&format=csv"
curl -s "https://www.stat-search.boj.or.jp/api/v1/getDataCode?db=MD02&code=<code without db prefix>&startDate=199801&endDate=200804&format=csv&lang=en"
```

The BOJ API is key-free. It accepts up to 250 same-frequency codes and 60,000 points per request, with a `NEXTPOSITION` continuation ([BOJ API manual](https://www.stat-search.boj.or.jp/info/api_manual_en.pdf)). It returns message code `M181030I` for "no data", which is not an error, and series codes must be passed without the database prefix ([bojapi](https://rdrr.io/cran/bojapi/f/README.md)). The current M2 code `MAM1NAM2M2MO` is from memory. The FRED mirror MYAGM2JPM189S ends in 2017-02 and is seasonally adjusted, so it cannot be used for current months.

**Latest month (3.6).** BOJ's 2026-11 value is null because November Money Stock is not released until 9 Dec 2026 ([BOJ release schedule](https://www.boj.or.jp/en/about/calendar/index.htm)). ECB's provisional 2026-09 M2 is revised at the next release on 26 Nov. Both are calendar effects, not data gaps. They belong in the status logic, which already carries stale inputs.

**PBOC total-assets time basis (3.7).** This stays inferred. No PBOC page states it, the 2015 table carries no footnote, and BIS does not say whether China's figures are end-of-period ([BIS CBTA documentation](https://www.bis.org/pages/statistics/cbta-documentation.pdf)). M2, from the same monetary-statistics family, is explicitly an end-of-month balance (1月末M2余额) ([PBOC 2024 DCS](https://nanjing.pbc.gov.cn/diaochatongjisi/attachDir/2025/11/2025111416431093495.htm)), so month-end total assets is the strong inference. The PBOC glossary (术语表) page linked from every statistics page is the one unread candidate for closing it.

**Legacy levels (3.8).** Closed. 101.88 is the [legacy dollar index] close on 30 Oct 2026. The prior week closed at 101.81 and the following week at 102.30 ([RTTNews 2 Nov](https://www.rttnews.com/3707146/dollar-rallied-last-week-amidst-rate-hike-bets.aspx); [RTTNews 9 Nov](https://www.rttnews.com/3711870/jobs-led-rate-hike-worries-push-dollar-higher.aspx)). 103.41 is the 13 Nov 2026 reading, taken at 15:00 New York time ([Xinhua via The Star](https://www.thestar.com.my/news/world/2026/11/14/us-dollar-ticks-up)). The source paper's arithmetic checks: 102.30 × 1.0109 ≈ 103.41, and 103.41 / 101.88 − 1 = 1.50%. Because 103.412 is a 15:00 snapshot, not necessarily ICE's 17:00 Friday final, allow about ±0.1 when using it.

**ICE price data and the constant (3.9).** The constant is now cited to ICE: methodology v3.1, §5.1, p. 9. Version 3.0 carries the same value and weights ([ICE methodology v3.0](https://www.nyse.com/publicdocs/nyse/indices/ICE_FX_Indexes_Methodology.pdf)). ICE's close is the last calculated level, taken at 19:15 ET Monday to Thursday and at 17:00 ET on Friday ([ICE methodology v3.1](https://www.ice.com/publicdocs/data/ICE_FX_Indexes_Methodology.pdf)). The Fed's H.10 rates are noon New York buying rates, so a daily U-18 comparison carries 5–7 hours of FX drift. Compare month-end and month-average values instead. The resulting tolerance of a few tenths is estimated, not measured.

No free, licence-clean source of official closes exists. ICE sells end-of-day CSV packages by subscription ([ICE Report Center](https://www.ice.com/report/10)). The practical route has three steps. Export Investing.com's monthly table by hand, once, keep it locally as reference-only, and do not redistribute it ([Investing.com, legacy dollar index](https://www.investing.com/currencies/us-dollar-index-historical-data)); a free account may be needed. Spot-check about ten months against news closes. Then run U-18 against the synthetic index built from H.10 at the last business day of each month. The exponent signs (negative for EUR and GBP) follow from the methodology's "base currency terms" wording and the rulebook, but the rendered formula image could not be checked.

## Section 4: validation data is a licensing decision, not a route problem

The "before any returns data is touched" rule stands. What Phase 3 needs from the owner is a list of the data sources it may use.

The **Kenneth French Data Library** is the cleanest fit. It provides value-weighted market total returns in US dollars for Developed, Developed ex US, Europe, Japan, Asia Pacific ex Japan and North America from July 1990, with data through September 2026 ([French Data Library](https://mba.tuck.dartmouth.edu/pages/faculty/Ken.French/data_library.html); [French developed factors](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/Data_Library/f-f_3developed.html)). It also carries a US series, which from memory starts in 1926. No terms statement appeared on the pages read. French's market return is Mkt−RF plus RF, so both columns must be read.

**Shiller's monthly data from 1871** is a long US cross-check. Its prices are monthly averages of daily closes ([Shiller data](https://dcmpx.remotevs.com/edu/yale/econ/www/PL/~shiller/data.htm)).

The FRED equity mirrors are poor fits. **SP500** is a price index with only 10 years of daily history. "Reproduction... in any form is prohibited except with the prior written permission of S&P Dow Jones Indices" (index_services@spdji.com), and the same 10-year rule covers DJIA ([FRED SP500](https://fred.stlouisfed.org/series/SP500/downloaddataand)). NASDAQCOM's terms were not read. **MSCI** prohibits using site data "to create any other data or index" ([MSCI Index Terms](https://www.msci.com/index-terms)). The **ECB FM equity series** are DataStream-sourced. The ECB's free-reuse policy "does not apply to third-party data without a prior permission from the originator" ([ECB usage policy](https://www.ecb.europa.eu/stats/ecb_statistics/governance_and_quality_framework/html/usage_policy.en.html)). JPX historical index data is paid ([JPX](https://www.jpx.co.jp/english/markets/paid-info-equities/historical/index.html)).

For Bitcoin there are two options.

| Option | Coverage | Licence and limits | Fit |
|---|---|---|---|
| FRED CBBTCUSD | Daily since 1 Dec 2014, as of 5 pm PST | Coinbase copyright: no reproduction without permission ([FRED CBBTCUSD](https://fred.stlouisfed.org/series/CBBTCUSD)) | Private reading and cross-checks only |
| Coin Metrics Community | Daily reference rates | CC BY-NC; key-free at `api.coinmetrics.io/v4`; 10 requests per 6 seconds; granular resolutions limited to the last 7 data points ([Coin Metrics docs](https://docs.coinmetrics.io/packages/coin-metrics-community-data)) | Fits private non-commercial use with attribution |

The research recommendation is to allow the French US and Developed/Europe/Japan returns as primary targets, Shiller as the long US check, and Coin Metrics daily reference rates for Bitcoin, with CBBTCUSD as a cross-check. MSCI, STOXX via the ECB, and FRED SP500 should be kept out of anything published. Two gaps survive whatever the owner decides. There is no free, licence-clear China equity series: the French International set has no China, and emerging-markets files were not examined. And French data lags by about two months, which suits a backtest but not a live check. The licensing readings here are judgements, not legal advice.

## Section 5: data-quality gaps need tests, and some already have explanations

**Plausibility bands.** The 170 China M2 months and 83 China total-assets months that fall below the Phase 0 minimum are what level bands produce on a series that has grown roughly tenfold. China M2 was 1.58 million (in RMB 100 million) in January 2017 ([PBOC 2017 money supply](https://camlmac.pbc.gov.cn/diaochatongjisi/fileDir/resource/cms/2018/04/2018041812261055101.htm)) and 2.98 million in January 2024 ([PBOC 2024 DCS](https://nanjing.pbc.gov.cn/diaochatongjisi/attachDir/2025/11/2025111416431093495.htm)). A band calibrated on recent levels must therefore reject the 2000s. The fix is a band on month-on-month growth, or a level band that drifts with time. This explanation is reasoning from the published levels; the band file itself was not reviewed.

That 83 exceeds the 73 BIS-filled months shows that some PBOC-sourced months also fail, so the band is too narrow regardless of the ×10 question. The **BIS ×10 conversion** still needs one direct test. The PBOC publishes in RMB 100 million and the fill implies BIS publishes in RMB billion. The 2015 PBOC table gives 338,868.05 for 2015-01 and 317,836.97 for 2015-12 ([2015 balance sheet](https://nanjing.pbc.gov.cn/diaochatongjisi/fileDir/resource/cms/2016/01/2016011510420280670.htm)). BIS should therefore show about 33,886.8 and 31,783.7 for those months. Running that comparison across every overlap month either confirms the factor or exposes a basis difference.

**Uninvestigated jumps.** The research found no documented break at the 2005-12 to 2006-01 seam (z 4.03). Its timing matches the PBOC's structure of one file per year, and revised year files are re-uploaded under new paths. A seam at a year boundary is therefore the expected signature of splicing two files of different vintages, or of a sourcing switch. That is a hypothesis. The build should check which source fed each side of the seam and compare both months against BIS.

The z 23.6 jump at 2010-12 to 2011-01 is, by the executor's report (not re-verified), present in the BIS-only series too. If that holds, it is not a scraping artefact, and it falls outside the documented M2 break in 2011-10. The notes offer no explanation for it. December-to-January moves in an unadjusted series also carry year-end and Chinese New Year effects, and the design deliberately uses unadjusted M2. The build should therefore establish two things. First, whether the 2011-01 jump is in M2 or in total assets: the census wording does not say. Second, whether comparable January jumps recur in other years. A one-off jump points to a level break; a recurring one points to seasonality that the z-score needs to handle.

**Definition steps.** The PBOC breaks the research could source are these:

| Date | Change | Size | Back-series |
|---|---|---|---|
| 2011-10 | Deposits of non-depository financial institutions and the housing provident fund added to M2 | October 2010 revised to RMB 72.35 trillion from about 69.98 trillion, about +3.4% | "All adjustments towards the previous M2 figures are not published at this stage" ([MacroBusiness, quoting PBOC](https://www.macrobusiness.com.au/2011/11/china-reboots-money-supply)) |
| 2018-01 | Non-deposit-sector holdings of money market funds replace money market fund deposits | +RMB 1.15 trillion at end-January 2018; +RMB 824.9 billion at end-January 2017; growth 8.6% y/y on the new basis vs 8.5% on the old | 2017 restated ([PBOC 2024 DCS footnote](https://nanjing.pbc.gov.cn/diaochatongjisi/attachDir/2025/11/2025111416431093495.htm); [CGTN](https://news.cgtn.com/news/316b544f32677a6333566d54/index.html)) |
| 2022-12 | e-CNY (RMB 13.61 billion) added to currency in circulation | M1 and M2 growth unchanged | None needed |
| 2025-01 | M1 redefined | M1 only, not M2 | 2024 restated ([PBOC FSR Oct 2025](https://www.pbc.gov.cn/en/3688247/3688978/3709137/5904663/index.html)) |

The gap list's "2017" entry most plausibly refers to the 2018 change's restatement of 2017. Because 2017 was restated, the level step in a stitched series falls at 2016-12 to 2017-01, about RMB 0.82 trillion, not at 2018-01. That reading is inferred. **The 2021-08 entry has no support anywhere in this research.** The China notes searched for it and found no source. The US notes contain no M2 definition change at that date either. The owner's gap list and the research therefore disagree, and the item should be treated as unverified until a PBOC footnote is produced.

For growth-based inputs, PBOC's published y/y rates bridge each break. For level-based inputs, apply step adjustments at 2011-10 and at the 2017 restatement boundary. A ×1.034 back-cast before 2011-10 is crude but documented. No change notes were found for the balance sheet itself, so any balance-sheet item reclassification remains for the build to look for in the 2011–2012 table footnotes.

**The TGA fallback quirk belongs in this section too**, because it is a silent-failure risk. From 1 Oct 2021 "Federal Reserve Account" was renamed "Treasury General Account (TGA)". "The closing balance today column values will be null from April 18, 2022 onwards", and users must "reference the TGA Closing Balance value within the Type of Account column" ([Fiscal Data DTS](https://fiscaldata.treasury.gov/datasets/daily-treasury-statement/deposits-withdrawals-operating-cash)). The research reads this to mean that the TGA closing balance is now its own `account_type` row, with its number in `open_today_bal`. A connector reading `close_today_bal` would get nulls for four years. The exact `account_type` string and the column carrying the value must be confirmed on live data. That the units are USD millions, matching WDTGAL, is also unverified:

```bash
curl -s "https://api.fiscaldata.treasury.gov/services/api/fiscal_service/v1/accounting/dts/operating_cash_balance?fields=record_date,account_type,open_today_bal,close_today_bal&filter=record_date:gte:2026-10-01&sort=-record_date&page[size]=100&format=json"
```

The DTS figure is daily and not identical to the Wednesday H.4.1 TGA. Treat it as a nowcast and sanity check, not as history. The NY Fed's ON RRP fallback is in a similar state. The official doc page was blocked, so the likely path `https://markets.newyorkfed.org/api/rp/reverserepo/all/results/search.json?startDate=…&endDate=…` and the `totalAmtAccepted` field (in USD, whereas RRPONTSYD is in billions) are memory-based. They must be checked against `markets-api.html` ([nyfedapi](https://pypi.org/project/nyfedapi)).

## Section 6: infrastructure items close only on the named host

None of the infrastructure items is a research question. Each closes with one measurement on the chosen machine.

For **SQLite**, run `python3 -c "import sqlite3; print(sqlite3.sqlite_version)"` inside the built image. The result must be at least 3.51.3, the first release without the WAL-reset corruption bug ([SQLite WAL](https://www.sqlite.org/wal.html)).

For **OpenClaw MCP and bearer headers**, register the service with `openclaw mcp add … --transport streamable-http`, then run `openclaw mcp doctor <name> --probe`. The documentation insists on the probe because saving a definition proves nothing ([OpenClaw MCP](https://docs.openclaw.ai/tools/mcp)). The bearer-header syntax is settled by the probe and one authenticated call to the privileged run operation.

For **Tailscale**, sidecar settings matter only if the host lacks tailscaled. Serve does not populate identity headers for tagged devices ([Tailscale Serve](https://tailscale.com/docs/features/tailscale-serve.md)), so authorisation stays with ACLs plus the static token.

**CPU, memory and image size** come from `uname -m`, `nproc`, `free -h` and `docker image inspect --format '{{.Size}}'` after a multi-arch build.

These measurements belong to the same host session as the source smoke test in item 1.11.

## Prioritised closing plan

The order follows dependencies. Nothing involving vintages or calendars can run without a key, and nothing about reachability can run without a host.

| Priority | Action | Closes | Blocked on |
|---|---|---|---|
| 1 | Add a FRED key to the glisy environment. Wire v1 with a query-string key and v2 with a Bearer header. | 1.1 | Nothing |
| 2 | Run `series/release` for M2NS and RRPONTSYD, then `release/dates` for 20, 21 (if confirmed) and 17. | 1.2, part of 1.8 | Priority 1 |
| 3 | Run `vintagedates` for all 14 series, then the chunked `output_type=2` backfill. Drop the downloaddata POST. | 1.3, 3.1 (US), U-31 (US part) | Priority 1 |
| 4 | Replace the "Fed direct" fallback with FRED v2 `release_id=20` and the Board XML. Optionally use the 1.1 KB Table 1 CSV until 31 Mar 2027. | 1.6, K26 | Design edit only |
| 5 | Fix the TGA fallback parser to read the TGA Closing Balance row. | Silent-null risk | Host test to confirm field |
| 6 | Re-crawl the PBOC 2009–2014 year pages by link text on three mirrors, then use Wayback CDX if needed. Open the 2002 and 2008 pages. Run the BIS ×10 overlap test. | 3.2, 3.3, 5 (×10) | Host for pbc.gov.cn reachability |
| 7 | Run BOJ `getMetadata` on MD02, then run the 60-month level and ratio test on old M2+CDs against new M2. | 3.5 | Host |
| 8 | Run the ECB `dataflow/ECB/FM?references=all` and `serieskeysonly` / `firstNObservations` calls. | 1.7 | Host; only matters if FM is allowed in item 4 |
| 9 | Rebase the plausibility bands on growth. Check the sources of the 2005-12/2006-01 seam. Classify the 2011-01 jump and recurring January moves. Apply or flag the 2011-10 and 2017/2018 steps. Drop 2021-08 unless sourced. | 5 | Priority 6 data |
| 10 | Load the BOJ tkohyos.xlsx, the PBOC Advance Release Calendar XLS and the Fed 2027 calendars once posted. Add a Chinese New Year slip rule for January 2027. | 1.8 | Host |
| Owner decision A | Allow Eastmoney and Sina, or allow data.stats.gov.cn for the NBS new endpoint, or neither (BIS plus news spot checks). | 1.5, 2, 3.4 | Owner |
| Owner decision B | Approve the validation data list: French library, Shiller, Coin Metrics CC BY-NC, and private-only use of CBBTCUSD and SP500. Decide on an ICE subscription versus a manual Investing.com export for U-18. | 4, 3.9 | Owner, before Phase 3 |
| Owner decision C | Name the deployment host (AI box or OpenClaw machine). | 1.11, 6 | Owner |
| Host session | Run the smoke-test script and the infrastructure measurements. Commit the outputs as fixtures. | 1.11, 6, confirms 1.9 logging | Decision C |

Items 1.9 (429 contracts) and 1.10's remaining terms (data.stats.gov.cn, PBOC, the IMF key) stay open into live running. They should be logged rather than chased.

## Conclusion

The gap list read as a backlog of unrun calls. The research shows it is really a list of three kinds of item. Some are routes that have changed under the build: the DDP retirement, the FRED v1/v2 split, the NBS easyquery retirement and the PBOC re-upload. Some are cheap with the right parameter: the ALFRED backfill and the TGA row. The rest are decisions the owner has to make: China cross-check hosts, validation licences and the host itself. The China leg should be treated as structurally single-source. No amount of host allowlisting produces an independent M2, so the realistic target is a second channel plus BIS audit plus documented breaks, with that dependence stated in every print's methodology.

The most consequential correction is to the fallback plan rather than to any datapoint. Before 2027 the build should be reorganised around FRED v2 bulk pulls with v1 reserved for vintages, because the Board itself now routes its data through FRED. That makes FRED the single point of failure for the US leg, and an honest design should say so. Only one check can relieve that dependence: the BOJ, ECB and PBOC smoke tests from the deployment host. That host session is the gating event for most of what remains open.
