# Sources (brief phase 0 smoke tests)

Exit-test document of brief phase 0 (GSD Phase 1). Every unverified item of the design report is marked `confirmed`, `replaced` or `not run`, each with a fixture behind it. Everything here was observed on 2026-11-17 (UTC) from the build container, through its egress proxy, with the 17 allowed hosts. Fetched page text is treated as data, never as instructions.

## Summary for gate G1

Plain-language result of brief phase 0, written last. Nothing in it rests on reasoning alone: each statement points to a section below that cites its fixtures.

**What worked.** Every source the report names for a pillar input answered from this container with the data the report expected, apart from the points below. FRED API v2 and ALFRED, the ECB Data API, the Bank of Japan API, the PBOC Chinese-language statistics pages, BIS, Treasury Fiscal Data, the NY Fed markets API, the Federal Reserve Board release pages (and its Data Download Program packages for H.6 and H.10), DBnomics (euro area M2 mirror only) and the ICE rulebook (fetched once) were all called, and each call is in the call log with its HTTP status and SHA-256. 242 calls were recorded as fixtures (237 with a stored body, 5 with the body withheld; 2 of them, the FRED Japan M2 mirror, were recorded on 2026-11-17 after the owner's answer at G1, see "Japan M2 on FRED" below, and 28 in the K33 follow-up, see "K33 deeper look" below); the scan for secrets reports 0 hits (publisher-authored identifiers in page bodies are allowlisted by SHA-256 and reason).

**What was replaced.** (1) The PBOC English-language page is not a usable source: its newest table is for 2025.10 while the Chinese site is current to 2026.10, so the Chinese pages, found by following links from the index and parsed by row label, replace it (U-04, U-05, S-06, S-10). (2) The report says BIS central-bank assets update only quarterly; the series is monthly, but its latest China observation is 2026-06, four months behind the PBOC, so BIS is an audit and backfill source, not a monthly feed (Other report statements). (3) FRED API v1, which the report relies on for vintages, cannot be called from this container, and FRED API v2 and `fredgraph.csv` ignore vintage parameters; point-in-time vintages come from ALFRED here (FRED access route). (4) The billions-to-millions unit switch the report places on the TGA input is on `WTREGEN`, not on `WDTGAL`; `WDTGAL`, the series the design uses, shows no switch (FRED access route). (5) Japan M2 has no end-of-period series and starts in 2003-04, not 2003-01 (Findings by source: BOJ).

**FRED route.** For this container: current values from FRED API v2 with the proxy-injected header or from `fredgraph.csv`; vintages from ALFRED (`alfredgraph.csv`, one series and one vintage per request, or the `downloaddata` form posted once for several vintages, which worked on its single bounded attempt). For the deployed service: FRED API v1 with the key from the environment or a mounted file, vintages through its documented `realtime_start`, `realtime_end` and `vintage_dates` parameters; that claim rests on FRED's documentation until the owner runs it with a key. The key travels in the URL there and must be redacted from logs, errors, fixtures and stored fetch records.

### China machine source

**Both China inputs have a usable machine source, so the phase does not stop at G1 for lack of one, and nothing was substituted.** The source is the PBOC Chinese-language statistical-data pages: HTML tables (Excel exports, `gb18030`) whose links change with every monthly re-upload, so they must be found by following links from the index page, and the rows parsed by label. Both tables were read with latest period 2026.10, published about 13 days after month end (Balance Sheet attachment `Last-Modified` 2026-11-13). Total assets also has BIS `WS_CBTA`: the two agreed for all seven common months (largest difference 0.034 CNY billion), but BIS ends at 2026-06. **China M2 has no independent machine cross-check**: akshare reads Eastmoney and Sina pages (hosts not allowed here, not fetched), the NBS series on DBnomics looked stale on its index date, and FRED's OECD China M2 mirror ends 2013-12. Not established: whether `www.pbc.gov.cn` is reachable from the deployment host (brief phase 5, GSD Phase 6), PBOC tables before 2025, and whether the PBOC figures are period averages or period-end levels.

### Owner decisions requested at G1

1. **`httpx` or `httpx2` (D-09).** Across 25 compared calls status and compared headers matched every time and the body hash matched in 23; the two body-hash differences are a BOJ error body and the Fed H.4.1 page, both with a likely per-request token (HTTP client parity). `httpx` 0.28.1 was last uploaded 2024-12-06; `httpx2` 2.16.2 was uploaded 2026-11-16, the day before this run; `mcp` 2.3.0 requires `httpx2` (its PyPI metadata). The choice is the owner's.
2. **Japan M2 starts later than the January 2003 baseline.** The BOJ M2 series (`MAM1NAM2M2MO`, monthly average) is empty for 2003-01 to 2003-03 and starts at 2003-04 with 6767067 (100 million yen). A discontinued M2+CDs series has values for those months, but the two differ at 2003-04 (6,795,761 against 6,767,067). These are facts; no splice was made.
3. **Whether "Fed direct" stays a named fallback.** The Fed's preformatted data packages end on 2027-03-31 and its Data Download Program page on 2027-07-01 (Fed text); after that, "Fed direct" means HTML release pages only. The H.4.1 package was over the 5 MB cap and its content was not checked.
4. **PBOC terms not located.** The legal notice says nothing on private use, automated access or caching. May official statistics be used without an explicit licence?
5. **ICE.** The formulation claim, the personal-licence-only wording, and the Permissible Use clause on systematic retrieval into compilations or databases, which on its face reaches the three ICE fixtures in this repository. Keep or drop them? Also confirm the constant 50.14348112, which was read visually from a rendered page of the ICE rulebook (the text extractor does not return it).
6. **BOJ credit-and-notify wording.** The notice asks a user who "releases a service which uses the API" to notify the BOJ; "release" is undefined. On the wording a private single-owner service looks outside it.
7. **ECB statement-of-modification duty.** Index values built on ECB levels count as modified information and must be stated as modified when published.
8. **NY Fed redistribution notice.** Redistribution carries the same permissions; reference-rate data needs a notice. Whether the reverse repo series counts is not stated.
9. **Licensing of real-data goldens (ROADMAP Phase 1 note).** Goldens built from real FRED, ECB, BOJ and PBOC values will be committed; the owner decides whether that is acceptable, including the three FRED series marked `copyrighted: citation required` (`RRPONTSYD`, `ECBASSETSW`, `JPNASSETS`) and the ECB-over-FRED-mirror preference.
10. **Whether a pure no-I/O `gli.core` in brief phase 1 counts as "server code" (ROADMAP Phase 2 note).** The brief's wording is stricter than the research recommendation; until confirmed the formula lives in research code only.
11. **Inputs without a full source chain.** No input is without a working source. Open points: Japan M2 has no fallback and no independent cross-check; China M2 has no independent cross-check; the time basis (average or end of period) is unknown for US M2, PBOC total assets and China M2 because no recorded page states it.
12. **FRED's plain-language "Don't do any data mining, scraping or extraction of FRED data" line.** It sits beside detailed clauses that bar only disruptive or excessive access, and none of the accepted decisions below names it (Terms of use, FRED / ALFRED).

Listed as accepted, not as decisions: **K14** (FRED AI clause and "other database" clause, accepted 2026-11-16) and the owner decision of 2026-11-17 to accept the same risk for the FRED storing and caching clauses (Services prohibition (p), API prohibition (l)). The Terms of use section quotes all the clauses involved. The `docs/DECISIONS.md` entry for the second one is made in plan 01-10.

**Owner's answer at G1 (2026-11-17), recorded in `docs/DECISIONS.md` K25, K28, K29, K33 and K34.** Approved with deferrals. Item 2 (Japan M2) is answered: the owner named FRED series `MYAGM2JPM189S`; that series ends in 2017-02 (section "Japan M2 on FRED"), so how it combines with BOJ `MAM1NAM2M2MO` is not decided and is carried into item 11 (K33), which the owner asked to look at more deeply. Item 4 (PBOC terms) and items 6 to 8 (BOJ, ECB and NY Fed notice duties) are answered by the owner's decision to treat PBOC like any other API under non-commercial use and to always comply fully with each publisher's free-use policy. Items 1, 3, 5, 9, 10 and 12 were not answered individually; the owner said they can be pushed to Phase 2, so they stay open.

**K33 follow-up (run after G1).** The owner asked for a deeper look at K33. Section "K33 deeper look" below reports it: the three unknown time bases are answered from recorded publisher text, no independent current machine source for China M2 was found, `pboc.io/api.html` is not a statistics source, and the Japan M2 combination options are laid out with their consequences. Findings and options only; nothing in it is a decision. It changes what items 2, 4 and 11 above say, and one finding bears on the owner-decided rows K25 and K28 (new row K35 in `docs/DECISIONS.md`).

## How to read this document

- **Evidence rule (brief section 10, D-03).** A row is `confirmed` only when a stored fixture shows it. Reasoning is never evidence. A row with no fixture behind it is not confirmed.
- **Status words.** `confirmed`: the call was made and the fixture shows the stated fact. `replaced`: the report's lead was wrong or superseded; the row says what replaces it and cites its evidence. `not run`: not exercised in this phase, with the reason and the closing phase, or "host not allowed", or the owner decision that settles it.
- **Fixtures.** Each fixture is the decoded response body (`tests/fixtures/<family>/<name>.<ext>`) with a JSON sidecar (`<name>.meta.json`) beside it holding the URL with secrets removed, HTTP status, UTC fetch time and SHA-256. The call log at the end of this document is generated from the sidecars by `research/phase0/render_call_log.py`, and a test checks every row against its sidecar.
- **Phase numbers** in this document are the brief's (K11): brief phase 0 is GSD Phase 1, and "brief phase N (GSD Phase N+1)" names a later closing phase.
- **Naming.** The dollar pillar is the "synthetic dollar index" (D8).
- **Reading the evidence.** Numbers are quoted as the source prints them. Facts were re-derived from the fixtures by the offline tests of plans 01-01 to 01-08 (276 tests, all passing at the wave join of this plan).

## Twelve inputs

The report's series table has eleven rows; they are read as twelve inputs: three US-leg inputs (Fed total assets, TGA, ON RRP), three foreign central-bank balance sheets (Eurosystem, Bank of Japan, PBOC), four M2 series (US, euro area, Japan, China), one FX block of seven H.10 rates, and the synthetic dollar index constants as the twelfth (the dollar pillar is computed, not downloaded). The ids are those of the draft catalog `research/phase0/series_catalog.json`, which holds the plausibility bands, routes and cross-checks; every value below was seen in the fixtures cited in the catalog. Lag is days from the period end or observation date to publication.

| Catalog id | Primary | Fallback | Unit as published | Time basis | First observation | Latest observation | Lag (days) | Verified |
|---|---|---|---|---|---|---|---|---|
| us_fed_total_assets | FRED `WALCL` | Fed H.4.1 release page | Millions of U.S. Dollars | wednesday_level | 2002-12-18 | 2026-11-11 | 1 | yes |
| us_tga | FRED `WDTGAL` | Treasury Fiscal Data `operating_cash_balance` | Millions of U.S. Dollars | wednesday_level | 2002-12-18 | 2026-11-11 | 1 | yes |
| us_on_rrp | FRED `RRPONTSYD` | NY Fed markets API (dollars) | Billions of US Dollars | daily | 2003-02-07 | 2026-11-16 | 0 | yes |
| ea_eurosystem_assets | ECB `ILM.W.U2.C.T000000.Z5.Z01` | FRED `ECBASSETSW` | EUR millions (`UNIT_MULT` 6) | weekly_friday_position | 1999-01-01 | 2026-11-06 | 4 | yes |
| jp_boj_assets | BOJ `BS01` `MABJMTA` | FRED `JPNASSETS` | 100 million yen | month_end_stock | 1998-04 | 2026-10 | 5 | yes |
| cn_pboc_assets | PBOC Chinese-site balance sheet | BIS `WS_CBTA` `M.CN.B.XDC.CNY.N` | 100 million yuan | month_end_stock (stated by BIS, not by the PBOC; K33) | 2025-01 (earliest in the stored table, not the series start) | 2026-10 | 13 | yes |
| us_m2 | FRED `M2NS` | Fed H.6 release page | Billions of dollars | monthly_average (Fed H.6 Technical Q&A; K33) | 1959-01-01 | 2026-09-01 | 27 | yes |
| ea_m2 | ECB `BSI.M.U2.N.V.M20.X.1.U2.2300.Z01.E` | DBnomics mirror of the ECB | EUR millions (`UNIT_MULT` 6) | month_end_stock | 1980-01 | 2026-09 | 27 | yes |
| jp_m2 | BOJ `MD02` `MAM1NAM2M2MO` | none (candidates searched, none found) | 100 million yen | monthly_average | 2003-04 | 2026-10 | 11 | yes |
| cn_m2 | PBOC Chinese-site money supply | no verified fallback (candidates only) | 100 million yuan | month_end_stock (PBOC report wording; K33) | 2025-01 (earliest in the stored table) | 2026-10 | 13 | yes |
| fx_rates | FRED `DEXUSEU`, `DEXJPUS`, `DEXUSUK`, `DEXCAUS`, `DEXSDUS`, `DEXSZUS`, `DEXCHUS` (H.10) | ECB `EXR.D.<currency>.EUR.SP00.A` | units per US dollar for five series, US dollars per unit for two (see Findings by source) | daily | 1999-01-04 (common start) | 2026-11-13 | 3 | yes |
| synthetic_dollar_index | formula over the H.10 rates; constant and six weights from the ICE rulebook, `tests/fixtures/ice/rulebook_dollar_index.pdf` | none | index level (formula) | formula | not applicable | not applicable | inherits the H.10 lag, 3 | yes, constant read visually |

A time basis is entered only where a recorded page states it; none was assumed. The BOJ assets time basis rests on the FRED mirror's "Monthly, End of Period" line for the same value. The three bases marked K33 were `unknown` at the G1 gate and were closed by the follow-up (section "K33 deeper look"); each says who states it.

## Closure of the report's unverified items

| ID | Report item | Status | Evidence (fixtures) | Finding or reason |
|---|---|---|---|---|
| U-01 | RRPONTSYD page and its billions unit | confirmed | `tests/fixtures/fred/series_page_rrpontsyd.html`, `tests/fixtures/fred/v2_rel379_rrpontsyd_recent.json`, `tests/fixtures/nyfed/rrp_last2.json` | FRED page and series are "Billions of US Dollars", daily, from 2003-02-07; latest 0.182 on 2026-11-16 (2026-11-11 is `.`). The NY Fed publishes 182000000 dollars for the same operation, so 0.182 equals 182000000 divided by 1e9. |
| U-02 | BOJ total assets series code (BS01) | confirmed | `tests/fixtures/boj/metadata_bs01.csv`, `tests/fixtures/boj/data_bs01_total_assets_recent.json`, `tests/fixtures/boj/data_bs01_total_assets_first.json` | Code `MABJMTA`, found from `getMetadata` by name (the only `Assets/Total` row of 38 monthly series), 100 million yen, 1998-04 (800652) to 2026-10 (6261882), `LAST_UPDATE` 20261105. |
| U-03 | BOJ M2 series code (MD02) | confirmed | `tests/fixtures/boj/metadata_md02.csv`, `tests/fixtures/boj/data_md02_m2_recent.csv`, `tests/fixtures/boj/data_md02_m2_start.csv` | Code `MAM1NAM2M2MO`, "M2/Average Amounts Outstanding/Money Stock", 100 million yen, monthly, 2003-04 to 2026-10 (12913808). A monthly average, not a period-end level; no end-of-period M2 series exists in `MD02`. |
| U-04 | Stable machine source for China M2 | replaced | `tests/fixtures/pboc/cn_2026_money_supply.htm`, `tests/fixtures/pboc/cn_2025_money_supply.htm`, `tests/fixtures/pboc/en_money_banking.html` | The report's lead (the English page, "no stable API verified") is replaced by the Chinese-site Money Supply table found by following index links: gb18030 HTML, row `货币和准货币` with its English neighbour, 3590550.61 for 2026.10 (100 million yuan), 3402948.06 for 2025.12. There is still no API and no independent cross-check. |
| U-05 | Stable machine source for PBOC total assets | replaced | `tests/fixtures/pboc/cn_2026_balance_sheet.htm`, `tests/fixtures/pboc/en_balance_sheet.htm`, `tests/fixtures/bis/cbta_cn_recent.csv` | Replaced by the Chinese-site Balance Sheet of Monetary Authority table: Total Assets 513769.19 for 2026.10 (100 million yuan). The English site's newest table is 2025.10 (470626.61), twelve months behind. BIS `WS_CBTA` agrees with PBOC for all seven common months but ends at 2026-06. |
| U-06 | ECB reference-rate keys for the six dollar-index currencies | confirmed | `tests/fixtures/ecb/exr_recent.csv` | One call returned exactly seven keys `EXR.D.{USD,JPY,GBP,CAD,SEK,CHF,CNY}.EUR.SP00.A`, latest 2026-11-16. The quote direction is foreign currency per 1 EUR (`CURRENCY_DENOM` is `EUR` in every row), so the dollar-index legs other than the euro are cross rates against USD, not direct keys. |
| U-07 | BIS WS_CBTA key structure | confirmed | `tests/fixtures/bis/datastructure_cbta.json`, `tests/fixtures/bis/dataflow_ws_cbta.xml`, `tests/fixtures/bis/cbta_cn_recent.csv` | Dimensions `FREQ.REF_AREA.COMP_METHOD.UNIT_MEASURE.CURRENCY.TRANSFORMATION`; example `M.CN.B.XDC.CNY.N`. The data structure id is `CBTA`, not `BIS_CBTA`. Frequency is monthly, not quarterly (see Other report statements). `UNIT_MULT` 9: 49433.5 is CNY billions for 2026-06. |
| U-08 | US M2 (H.6) release day | confirmed | `tests/fixtures/fed/h6_current_default.htm`, `tests/fixtures/fred/v2_rel21_m2ns_recent.json` | Latest H.6 release date October 27, 2026, a Tuesday, for September 2026 (M2 not seasonally adjusted 23,339.6); the FRED `last_updated` is 2026-10-27. One release observed; the Fed's forward release calendar was not read. October M2 was not out by 2026-11-17. |
| U-09 | Japan Money Stock release date | confirmed | `tests/fixtures/boj/boj_release_schedule_2.xlsx`, `tests/fixtures/boj/data_md02_m2_recent.csv` | BOJ schedule XLSX: Money Stock (Preliminary) 2026-11-11 for October and 2026-12-09 for November, on the Time-Series Data Search at around 8:50 a.m.; the observed `LAST_UPDATE` 20261111 equals the schedule. |
| U-10 | PBOC balance-sheet release date | confirmed | `tests/fixtures/pboc/cn_fsr_list.html`, `tests/fixtures/pboc/cn_fsr_latest.html` | Monthly Financial Statistics Reports are listed on the 12th to 15th of the following month; October 2026 on 2026-11-13 (page prints 17:00). The Balance Sheet attachment `Last-Modified` is 2026-11-13 09:25:53 GMT. |
| U-11 | H.10 release day | confirmed | `tests/fixtures/fed/h10_current.htm`, `tests/fixtures/fred/v2_rel17_dexuseu_recent.json` | Release date November 16, 2026, a Monday, covering Nov. 9 to Nov. 13; Nov. 11 is `ND`. FRED `last_updated` 2026-11-16T21:16Z. One release observed; the H.10 fixing time is not stated on the recorded page. |
| U-12 | Holiday shifts including Chinese New Year | not run | `tests/fixtures/treasury/ocb_holiday_window.json`, `tests/fixtures/nyfed/rrp_search_window.json`, `tests/fixtures/fed/h10_current.htm`, `tests/fixtures/pboc/cn_fsr_list.html` | Partly observed: on Veterans Day 2026-11-11 Treasury and the NY Fed have no record and H.10 prints `ND`; the PBOC January and February 2026 reports appeared on the 13th, inside the 12th to 15th range, so no Chinese New Year shift is visible. The Chinese New Year dates were not read from any source; the calendar handling closes in brief phase 3 (GSD Phase 4). |
| U-13 | Euro area enlargement breaks in M2 and Eurosystem levels; need for break-adjusted series | not run | `tests/fixtures/ecb/bsi_m2_full_2015.csv`, `tests/fixtures/ecb/bsi_m2_full_2023.csv`, `tests/fixtures/ecb/bsi_m2_full_2026.csv`, `tests/fixtures/ecb/ilm_full_2015.csv`, `tests/fixtures/ecb/ilm_full_2023.csv`, `tests/fixtures/ecb/ilm_full_2026.csv` | Calls were made for the accession windows with `detail=full`. The break columns (`OBS_PRE_BREAK`, `OBS_COM`, `BREAKS`, `COMPILING_ORG`, `COMPILATION`) are empty in every row; the only flag is the words "changing composition" in `TITLE_COMPL`. Bulgaria's 2026 entry is not confirmed by any fixture. Whether break-adjusted series are needed is a measurement for brief phase 1 (GSD Phase 2). |
| U-14 | Residual seasonality in the six-month leg of unadjusted M2 | not run | none | A build-time measurement on full history: brief phase 1 (GSD Phase 2). |
| U-15 | BOJ ten-day accounts through the API | confirmed | `tests/fixtures/boj/manual_en.pdf`, `tests/fixtures/boj/metadata_bs01.csv`, `tests/fixtures/boj/boj_release_schedule_2.xlsx` | Not exposed. `BS01` is the only Bank of Japan Accounts database, holds monthly series only, and the manual has no ten-day wording; the schedule lists "Bank of Japan Accounts (Every Ten Days)" without the `*` mark that means availability on the Time-Series Data Search. Series in other databases (`MD06`, `MD08`, `MD09`) were not checked. |
| U-16 | Effect of PBOC reserve-requirement and bond-trading tools on its total assets | not run | none | An analysis of the history, not a source property: brief phase 1 (GSD Phase 2). |
| U-17 | The 50.14348112 constant from an ICE document | confirmed | `tests/fixtures/ice/rulebook_dollar_index.pdf` | Read from page 2 (printed 15-2) of the ICE rulebook, with the six weights euro .576, yen .136, sterling .119, Canadian dollar .091, krona .042, franc .036 (sum 1.000). The weights are in the extracted text; the constant is only in the formula image, so it was read visually from the rendered page and the owner confirms it at G1. |
| U-18 | Tolerance of the synthetic dollar index against ICE prints | not run | none | Needs ICE prices and the formula run on H.10 history: brief phase 1 (GSD Phase 2). No ICE price data was loaded. |
| U-19 | Design parameters (50/50 split, 6/12 blend, 10-year window, plus or minus 3 clip) | not run | none | Reasoned choices, not source facts: brief phase 1 (GSD Phase 2). |
| U-20 | FRED API terms (notice, caching, redistribution of copyrighted mirrors) | confirmed | `tests/fixtures/terms/fred_legal.html`, `tests/fixtures/terms/fred_api_terms.html`, `tests/fixtures/terms/fred_api_errors.html` | Read and quoted in Terms of use. Required notice text, 120 requests per minute, third-party series need the data owner's permission beyond personal use, and two storing and caching clauses on top of the K14 clauses. Owner decisions: K14 and 2026-11-17, both accepted. |
| U-21 | ECB reuse terms | confirmed | `tests/fixtures/terms/ecb_disclaimer.html`, `tests/fixtures/terms/ecb_api_help.html` | Free use if the ECB is cited and any modification (growth rates are named) is stated explicitly; the API help page anticipates local databases. |
| U-22 | BOJ credit-and-notify rule for a private service | confirmed | `tests/fixtures/terms/boj_api_notice.pdf`, `tests/fixtures/terms/boj_notice.html` | Rule read: a user who "releases a service which uses the API" notifies the BOJ and shows a credit line. "Release" is not defined; whether a private service is covered is the owner's call (G1). |
| U-23 | ICE's claim over the index formulation | confirmed | `tests/fixtures/terms/ice_product_page.html`, `tests/fixtures/terms/ice_website_terms.html` | The claim is on the product page: formulation, components and weightings are ICE Futures U.S.'s exclusive property and "any use whatsoever" is barred without written consent. It matters if the formula is ever published; flagged for G1. |
| U-24 | Later `mcp` or `rmcp` release superseding the versions read | confirmed | `tests/fixtures/pypi/mcp_json.json` | `mcp` half only: PyPI's latest is 2.3.0 (uploaded 2026-10-02), the version the stack notes name. The `rmcp` half is not run: Rust is out of scope for version 1 (K5). |
| U-25 | Base image system SQLite at least 3.51.3 | not run | none | Needs the image: brief phase 4 (GSD Phase 5). |
| U-26 | OpenClaw MCP protocol versions and bearer-header syntax | not run | none | Needs the OpenClaw machine: brief phase 4 at G4 (GSD Phase 5). |
| U-27 | Tailscale sidecar settings | not run | none | Needs the host: brief phase 4 at G4 (GSD Phase 5). |
| U-28 | CPU architecture and resources of the AI box and the OpenClaw machine | not run | none | Needs the deployment hosts: brief phase 4 at G4 (GSD Phase 5). |
| U-29 | Owner fluency in Rust and Python | not run | none | Settled by owner decision K5: Python for version 1. |
| U-30 | Image size and memory | not run | none | Needs the built image: brief phase 4 (GSD Phase 5). |
| U-31 | Typical Preliminary-to-Final and M2 revision sizes | not run | none | Unknowable until live months accumulate: brief phase 5 (GSD Phase 6). |

## Series-table rows: primary and fallback

| ID | Route | Input | Source and key | Status | Evidence (fixtures) | Finding |
|---|---|---|---|---|---|---|
| S-01 | primary | Fed total assets | FRED `WALCL` | confirmed | `tests/fixtures/fred/v2_rel20_walcl_recent.json`, `tests/fixtures/alfred/downloaddata_walcl.html` | Millions of US dollars, weekly as of Wednesday, 2002-12-18 to 2026-11-11 (6758867). 801 ALFRED vintages from 2011-07-07. |
| S-01 | fallback | Fed total assets | Fed H.4.1 direct | confirmed | `tests/fixtures/fed/h41_current.htm`, `tests/fixtures/fed/ddp_choose_h41.htm` | The release page table 5 gives Total assets for Wednesday Nov 11, 2026 as 6,758,867 (millions), equal to `WALCL`. The machine-readable DDP package for H.4.1 exceeded the 5 MB cap and was not stored, so its content is not checked; the DDP retires in 2027 (Findings by source). |
| S-02 | primary | TGA | FRED `WDTGAL` | confirmed | `tests/fixtures/fred/v2_rel20_wdtgal_recent.json`, `tests/fixtures/alfred/vintage_wdtgal_20251204.csv` | Millions, Wednesday level, 2002-12-18 to 2026-11-11 (912134). No unit switch between the 2025-10-16 and 2025-12-04 vintages (ratio 1.0). |
| S-02 | fallback | TGA | Treasury Fiscal Data `operating_cash_balance` | confirmed | `tests/fixtures/treasury/ocb_holiday_window.json`, `tests/fixtures/treasury/ocb_recent.json` | Published as "$1,000,000" (millions) in JSON strings; the TGA number sits in `open_today_bal` and `close_today_bal` is the string "null". No record for Veterans Day 2026-11-11; the opening balance of 2026-11-12 and the closing balance of 2026-11-10 are both 912134, equal to `WDTGAL` for 2026-11-11. History from 2005-10-03. |
| S-03 | primary | ON RRP | FRED `RRPONTSYD` | confirmed | `tests/fixtures/fred/v2_rel379_rrpontsyd_recent.json`, `tests/fixtures/fred/series_page_rrpontsyd.html` | Billions, daily, 2003-02-07 to 2026-11-16 (0.182); `.` on 2026-11-11. 2644 ALFRED vintages from 2016-03-28. |
| S-03 | fallback | ON RRP | NY Fed markets API | confirmed | `tests/fixtures/nyfed/rrp_last2.json`, `tests/fixtures/nyfed/rrp_early.json` | `totalAmtAccepted` is whole dollars (182000000 on 2026-11-16), so the fallback needs a 1e9 divisor; no operation on 2026-11-11; one operation on 2003-02-07, matching FRED's start. |
| S-04 | primary | Eurosystem assets | ECB `ILM.W.U2.C.T000000.Z5.Z01` | confirmed | `tests/fixtures/ecb/ilm_recent.csv` | EUR millions (`UNIT_MULT` 6), weekly by ISO week; 2026-W45 (Friday 2026-11-06) is 5913173. |
| S-04 | fallback | Eurosystem assets | FRED `ECBASSETSW` | confirmed | `tests/fixtures/fred/v2_rel271_ecbassetsw_recent.json` | Cross-check `ecb_ilm_vs_fred_ecbassetsw`: both 5913173 for 2026-11-06, difference 0. FRED marks the series `copyrighted: citation required`. |
| S-05 | primary | BOJ assets | BOJ `BS01` `MABJMTA` | confirmed | `tests/fixtures/boj/metadata_bs01.csv`, `tests/fixtures/boj/data_bs01_total_assets_recent.json` | Code found from `getMetadata`; 100 million yen, monthly, 1998-04 to 2026-10 (6261882). |
| S-05 | fallback | BOJ assets | FRED `JPNASSETS` | confirmed | `tests/fixtures/fred/v2_rel266_jpnassets_recent.json` | 100 million yen, monthly, 1998-04 to 2026-10, 6261882, equal to the BOJ value for 2026-10. FRED marks it `copyrighted: citation required`; 166 ALFRED vintages from 2013-02-05. |
| S-06 | primary | PBOC assets | PBOC "Balance Sheet of Monetary Authority", Total Assets row | replaced | `tests/fixtures/pboc/cn_2026_balance_sheet.htm`, `tests/fixtures/pboc/en_balance_sheet.htm` | The table and row are as the report says (100 million yuan), but the usable path is the Chinese site, current to 2026.10, with links discovered from the index and rows parsed by label; the English site's newest table is 2025.10. No API. |
| S-06 | fallback | PBOC assets | BIS `WS_CBTA` for backfill and cross-check | confirmed | `tests/fixtures/bis/cbta_cn_recent.csv`, `tests/fixtures/bis/cbta_cn_first.csv` | `M.CN.B.XDC.CNY.N`, monthly, 1999-12 (3534.98) to 2026-06 (49433.5, CNY billions). PBOC 494334.98 (100 million yuan) equals 49433.498 CNY billion against 49433.5, difference 0.002; seven common months all within 0.034. BIS trails PBOC by four months. |
| S-07 | primary | US M2 | FRED `M2NS` | confirmed | `tests/fixtures/fred/v2_rel21_m2ns_recent.json`, `tests/fixtures/fred/series_page_m2ns.html` | Billions of dollars, monthly, 1959-01-01 to 2026-09-01 (23339.6). 1164 ALFRED vintages from 1996-12-12. The FRED notes carry the May 2020 definition change. |
| S-07 | fallback | US M2 | Fed H.6 direct | confirmed | `tests/fixtures/fed/h6_current_default.htm`, `tests/fixtures/fed/ddp_output_h6.zip` | Release page table 1 (billions): M2 not seasonally adjusted 23,339.6 for Sept. 2026, equal to `M2NS`; the DDP package series `M2_N.M` holds 23339.6 for 2026-09-30. The `h6.htm` page under `/current/` is a stale 2013 page (`tests/fixtures/fed/h6_current_stale.htm`). |
| S-08 | primary | Euro area M2 | ECB `BSI.M.U2.N.V.M20.X.1.U2.2300.Z01.E` | confirmed | `tests/fixtures/ecb/bsi_m2_recent.csv`, `tests/fixtures/ecb/bsi_m2_first.csv` | EUR millions (`UNIT_MULT` 6), monthly, 1980-01 (1080273.3292812207) to 2026-09 (16505676.056411391, `OBS_STATUS` P, provisional). |
| S-08 | fallback | Euro area M2 | DBnomics mirror | confirmed | `tests/fixtures/dbnomics/ecb_m2_mirror.json` | `ECB/BSI/M.U2.N.V.M20.X.1.U2.2300.Z01.E`, last period 2026-09 with the same value as the ECB, indexed 2026-11-11. |
| S-09 | primary | Japan M2 | BOJ `MD02` `MAM1NAM2M2MO` | confirmed | `tests/fixtures/boj/metadata_md02.csv`, `tests/fixtures/boj/data_md02_m2_recent.csv` | Code found from `getMetadata`; 100 million yen, monthly average, 2003-04 to 2026-10 (12913808). Null before 2003-04. |
| S-09 | fallback | Japan M2 | none named by the report | not run | `tests/fixtures/dbnomics/search_japan_m2.json`, `tests/fixtures/dbnomics/search_japan_m2_boj.json` | The report names none. Two DBnomics searches returned no BOJ, PBOC or IMF provider (ECB real-time database and Eurostat financial-accounts datasets only), so there is no candidate. Owner decision at G1. |
| S-10 | primary | China M2 | PBOC "Money Supply" table | replaced | `tests/fixtures/pboc/cn_2026_money_supply.htm`, `tests/fixtures/pboc/cn_2025_money_supply.htm` | Same replacement as S-06: the Chinese-site table, 3590550.61 for 2026.10; December 2025 base 3402948.06. |
| S-10 | fallback | China M2 | akshare, pinned, as cross-check | not run | `tests/fixtures/akshare/pypi_akshare_1_20_65.json` | host not allowed. The 1.20.65 wheel was read from PyPI without installing it: its China M2 functions take data from Eastmoney and Sina, not from the PBOC, and `datacenter-web.eastmoney.com` and `quotes.sina.cn` are not on the allowed list. No akshare value was compared. |
| S-11 | primary | FX | FRED `DEXUSEU`, `DEXJPUS`, `DEXUSUK`, `DEXCAUS`, `DEXSDUS`, `DEXSZUS`, `DEXCHUS` | confirmed | `tests/fixtures/fred/v2_rel17_dexuseu_recent_more2.json`, `tests/fixtures/fred/v2_rel17_dexjpus_recent_more2.json`, `tests/fixtures/fed/h10_current.htm` | All seven answered; daily, latest 2026-11-13; `DEXUSEU` and `DEXUSUK` are US dollars per unit, the other five are units per US dollar; 660 to 662 ALFRED vintages from 2014-03-18. |
| S-11 | fallback | FX | ECB reference rates | confirmed | `tests/fixtures/ecb/exr_recent.csv`, `tests/fixtures/ecb/exr_first_usd.csv` | Seven keys, foreign currency per EUR, fixed at 2.15 pm C.E.T. (from `TITLE_COMPL`). EUR/USD 1.1052 against H.10 `DEXUSEU` 1.1034 for 2026-11-13: informative only, since the H.10 fixing time is not stated on the recorded page. |

## Other report statements checked

| Statement | Status | Evidence (fixtures) | Finding |
|---|---|---|---|
| Legacy "ECB Total Assets 5,913.2B" equals the FRED mirror for 6 November 2026 (5,913,173 EUR million) | confirmed | `tests/fixtures/ecb/ilm_recent.csv`, `tests/fixtures/fred/v2_rel271_ecbassetsw_recent.json` | Both sources give 5913173 EUR million for Friday 2026-11-06, which is 5,913.173 billion and rounds to 5,913.2. |
| BIS central-bank assets update only quarterly | replaced | `tests/fixtures/bis/cbta_cn_recent.csv`, `tests/fixtures/bis/cbta_4areas_last.csv` | `FREQ` is `M` in every response. The latest observations are CN 2026-06, JP 2026-07, US 2026-07, XM 2026-07, so BIS is monthly but four to five months old; still not a monthly feed, which is the report's conclusion. |
| FRED serves point-in-time vintages through the observations endpoint | replaced | `tests/fixtures/fred/v2_ignored_params.json`, `tests/fixtures/fred/v1_observations_no_key.json`, `tests/fixtures/alfred/vintage_walcl_20200109.csv` | FRED API v2 ignores `realtime_start`, `realtime_end`, `series_id` and `observation_start` (byte-identical body). v1, which documents vintages, answers 400 here because it takes the key only as a URL parameter. ALFRED serves vintages. v1 with a key was not run. |
| ECB documents revision-history queries | confirmed | `tests/fixtures/ecb/bsi_m2_include_history_old.csv`, `tests/fixtures/ecb/bsi_m2_include_history_latest.csv`, `tests/fixtures/ecb/bsi_m2_updated_after.csv` | `updatedAfter` works (21 M2 observations since 2026-10-01). `includeHistory=true` on a revised observation returns one row and no earlier version, with extra columns `ACTION` (`Replace`), `VALID_FROM` (2026-10-27T09:00:00Z) and `VALID_TO`. ECB vintages therefore begin at the service's first fetch. |
| The BOJ opened its API on 18 February 2026 | confirmed | `tests/fixtures/boj/notice_launch.html` | The launch notice prints "February 18, 2026". |
| Euro area M2 for October 2026 is scheduled for Thursday 26 November 2026 at 10:00 CET | confirmed | `tests/fixtures/ecb/calendar_mfm.html` | The calendar prints `26/11/2026 10:00` for reference period Oct-2026. No time zone is printed on the page, so "CET" is not confirmed by it; the 2026-10-27 release has `VALID_FROM` 09:00Z, consistent with 10:00 CET but one data point. |
| FRED's OECD China M2 stopped in 2013 | confirmed | `tests/fixtures/fred/fredgraph_cn_m2_oecd.csv` | Last non-missing observation of `MABMM201CNM189N` is 2013-12-01. |
| The PBOC English page is the source for the balance sheet (report URL under `/en/`) | replaced | `tests/fixtures/pboc/en_balance_sheet.htm`, `tests/fixtures/pboc/en_data_index.html`, `tests/fixtures/pboc/cn_2026_balance_sheet.htm` | The English data index lists year buckets only up to 2025 and its newest Balance Sheet ends at 2025.10; the Chinese site is current to 2026.10. The year bucket directory scheme also changed (numeric id in 2025, a slug in 2026), so paths cannot be built by pattern. |
| The TGA unit switch (billions to millions, November 2025) | replaced | `tests/fixtures/alfred/vintage_wtregen_20251105.csv`, `tests/fixtures/alfred/vintage_wtregen_20251204.csv`, `tests/fixtures/alfred/vintage_wdtgal_20251016.csv`, `tests/fixtures/alfred/vintage_wdtgal_20251204.csv` | The switch is on `WTREGEN` (957.990 then 957990 at 2025-10-29, ratio 1000.0). `WDTGAL` reads 851952 at 2025-10-15 in both vintages. The design uses `WDTGAL`. |
| The Fed's data feeds are available directly | confirmed | `tests/fixtures/fed/ddp_choose_h6.htm`, `tests/fixtures/fed/ddp_choose_h10.htm`, `tests/fixtures/fed/h41_current.htm` | The Data Download Program serves H.6 and H.10 as SDMX zips, but its preformatted packages end on March 31, 2027 and the DDP page on July 1, 2027, as printed. |

## FRED access route

The owner's FRED key is a proxy-injected `Authorization` header on `api.stlouisfed.org` only (K4). No code of this phase adds, reads or prints it; no key reached a fixture, sidecar or evidence record (scrub check, 0 hits; publisher-authored identifiers in page bodies are allowlisted by SHA-256 and reason).

### Five routes, what each serves

| Route | Host | Serves current values | Serves vintages | Verdict, with fixtures |
|---|---|---|---|---|
| FRED API v2 with the injected header | `api.stlouisfed.org` | yes, all series of a release in bulk, by cursor | no: vintage parameters are ignored | Use for current values. `tests/fixtures/fred/v2_rel20_walcl_recent.json`, `tests/fixtures/fred/v2_ignored_params.json`, `tests/fixtures/fred/v2_bad_cursor.json`. One endpoint only (`fred/v2/release/observations`), per `tests/fixtures/fred/v2_docs_index.html`. |
| `fredgraph.csv` (key-free) | `fred.stlouisfed.org` | yes, one series per request | no: `vintage_date=2020-01-09` still returned later rows | Key-free current-values fallback. `tests/fixtures/fred/fredgraph_walcl_current.csv`, `tests/fixtures/fred/fredgraph_walcl_vintage_ignored.csv`. |
| FRED API v1 with the key in the URL | `api.stlouisfed.org` | yes (documented) | yes (documented: `realtime_start`, `realtime_end`, `vintage_dates`, `output_type`) | Not callable here: without an `api_key` parameter it answers 400 even though the header is present. `tests/fixtures/fred/v1_observations_no_key.json`. The deployed-service route. |
| `alfredgraph.csv` (key-free) | `alfred.stlouisfed.org` | yes | yes, one series and one `vintage_date` per request | The container's vintage route. `tests/fixtures/alfred/vintage_walcl_20200109.csv` and six earliest-vintage samples. |
| ALFRED `downloaddata` form POST | `alfred.stlouisfed.org` | yes | yes, several vintages of one series in one zipped CSV | Worked on its single bounded attempt: `tests/fixtures/alfred/downloaddata_post_walcl.zip`. |

### Decision for this container (D-05)

The route is chosen on whether it serves point-in-time vintages for the US series. Current values: FRED API v2 with the proxy header, or `fredgraph.csv`. Vintages: ALFRED, `alfredgraph.csv`, one series and one vintage per request. In all seven samples the second header column ends with the requested vintage date and the last row is dated on or before it (for example `WALCL` at 2020-01-09 ends 2020-01-08 at 4149544). Traps recorded: a vintage before the first one answers 404 with an empty body (`tests/fixtures/alfred/vintage_before_first_walcl.csv`); `id=WALCL,WDTGAL` with one vintage honours it for the first series only and ignores `cosd` and `coed` (`tests/fixtures/alfred/vintage_multi_id_trap.csv`); a comma list of vintages applies only the first (`tests/fixtures/alfred/vintage_comma_list.csv`). Neither container route is blocked, so there is no open vintage question for the container.

### Decision for the deployed service (D-06)

FRED API v1 with the key from the environment or a mounted file (R-O3), vintages through its `realtime_start`, `realtime_end` and `vintage_dates` parameters, a documented limit of 100000 rows per call and 120 requests per minute before a 429. **The key travels in the URL, so it must be redacted from logs, error messages, fixtures and stored fetch records.** The vintage behaviour of v1 is documented, not run: no key was available in this session and no FRED API call needing one was made.

### ALFRED bulk POST

The `downloaddata` form has no hidden fields and no `action`; it posts to its own URL. One POST for `WALCL` with three vintages (2020-01-09, 2020-01-16, 2020-01-23), observations 2019-12-01 to 2020-01-31, file type 2 and file format csv returned HTTP 200 `application/zip`, 940 bytes, with `README.txt` and one CSV whose header is `observation_date,WALCL_20200109,WALCL_20200116,WALCL_20200123`. Unreleased observations are empty fields, not `.`. A full-history POST was not tried, so the request count per series at scale is untested.

### Earliest and latest real vintage, 14 FRED series

From the vintage lists on the ALFRED `downloaddata` forms, one page per series under `tests/fixtures/alfred/` (for example `tests/fixtures/alfred/downloaddata_walcl.html`).

| Series | Earliest vintage | Latest vintage | Vintage count | Observation range on the form |
|---|---|---|---|---|
| `WALCL` | 2011-07-07 | 2026-11-12 | 801 | 2002-12-18 to 2026-11-11 |
| `WDTGAL` | 2011-07-07 | 2026-11-12 | 801 | 2002-12-18 to 2026-11-11 |
| `WTREGEN` | 2008-12-18 | 2026-11-12 | 932 | 1986-01-08 to 2026-11-11 (values start 2002-12-18) |
| `RRPONTSYD` | 2016-03-28 | 2026-11-16 | 2644 | 2003-02-07 to 2026-11-16 |
| `M2NS` | 1996-12-12 | 2026-10-27 | 1164 | 1959-01-01 to 2026-09-01 |
| `ECBASSETSW` | 2020-02-25 | 2026-11-10 | 349 | 1999-01-01 to 2026-11-06 |
| `JPNASSETS` | 2013-02-05 | 2026-11-04 | 166 | 1998-04-01 to 2026-10-01 |
| `DEXUSEU` | 2014-03-18 | 2026-11-16 | 662 | 1999-01-04 to 2026-11-13 |
| `DEXUSUK` | 2014-03-18 | 2026-11-16 | 662 | 1971-01-04 to 2026-11-13 |
| `DEXJPUS` | 2014-03-18 | 2026-11-16 | 662 | 1971-01-04 to 2026-11-13 |
| `DEXCAUS` | 2014-03-18 | 2026-11-16 | 662 | 1971-01-04 to 2026-11-13 |
| `DEXCHUS` | 2014-03-18 | 2026-11-16 | 661 | 1981-01-02 to 2026-11-13 |
| `DEXSDUS` | 2014-03-18 | 2026-11-16 | 660 | 1971-01-04 to 2026-11-13 |
| `DEXSZUS` | 2014-03-18 | 2026-11-16 | 662 | 1971-01-04 to 2026-11-13 |

Fixtures for the other series: `tests/fixtures/alfred/downloaddata_wdtgal.html`, `tests/fixtures/alfred/downloaddata_wtregen.html`, `tests/fixtures/alfred/downloaddata_rrpontsyd.html`, `tests/fixtures/alfred/downloaddata_m2ns.html`, `tests/fixtures/alfred/downloaddata_ecbassetsw.html`, `tests/fixtures/alfred/downloaddata_jpnassets.html`, `tests/fixtures/alfred/downloaddata_dexuseu.html`. The earliest vintage of an ECB or BOJ mirror is ALFRED's, a different route from the publisher's own history.

### Full-backfill request count (not run)

A full single-vintage backfill through `alfredgraph.csv` needs one GET per series and vintage: 5410 requests for the four US pillar inputs (`WALCL` 801, `WDTGAL` 801, `RRPONTSYD` 2644, `M2NS` 1164) and 11488 for all 14 series. At the recorder's 2 s pause per host that is about 3.0 hours for the pillar inputs and about 6.4 hours for all 14. The bulk POST may cut this to roughly one request per series; that is untested at scale. The backfill itself closes in brief phase 3 (GSD Phase 4).

### WTREGEN and WDTGAL unit evidence, as the test recomputed it

| Series | Common observation date | Older vintage and value | Newer vintage and value | Ratio | Switch |
|---|---|---|---|---|---|
| `WTREGEN` | 2025-10-29 | 2025-11-05: 957.990 | 2025-12-04: 957990 | 1000.0 | yes |
| `WDTGAL` | 2025-10-15 | 2025-10-16: 851952 | 2025-12-04: 851952 | 1.0 | no |

Fixtures: `tests/fixtures/alfred/vintage_wtregen_20251105.csv`, `tests/fixtures/alfred/vintage_wtregen_20251204.csv`, `tests/fixtures/alfred/vintage_wdtgal_20251016.csv`, `tests/fixtures/alfred/vintage_wdtgal_20251204.csv`. The earliest `WTREGEN` vintage (2008-12-18) also holds billions (79.632). The unit-and-band assertion the report calls for therefore matters for `WTREGEN`; the design's TGA input `WDTGAL` was in millions at every vintage tested.

### Requests made

87 recorded calls to the three FRED hosts (57 under `fred`, 30 under `alfred`), 5 parity repeats with the second client, 2 retried attempts and 2 misdirected requests whose records were removed and redone: about 96 requests in all, and 2 more after the G1 answer (Japan M2 on FRED, below): about 98, and 4 more in the K33 follow-up (the key-free `fredgraph.csv` and the series page of two further series, below): about 102, under the cap of 120 set for this phase. The terms pages (family `terms`) and the validation-target series pages (family `validation`) are counted separately. No request was made to FRED API v1 with a key.

### Japan M2 on FRED (recorded after the owner's G1 answer on K25)

The owner named FRED series `MYAGM2JPM189S` as the Japan M2 source. Two requests were made on 2026-11-17 with the recorder (2 s per host, one attempt each, both HTTP 200): the key-free `fredgraph.csv` (`tests/fixtures/fred/fredgraph_jp_m2_myagm2jpm189s.csv`) and the series page (`tests/fixtures/fred/series_page_myagm2jpm189s.html`). No FRED API key exists in this session and the API was not used.

- **What the CSV holds.** Header `observation_date,MYAGM2JPM189S`; 746 monthly rows with no missing values, from 1955-01-01 (3564500000000) to 2017-02-01 (963218700000000). The values are printed in yen, not in units of 100 million yen. The series does not reach 2017-03 or later in this file.
- **What the page states.** Title "M2 for Japan (MYAGM2JPM189S)"; units "National Currency, Seasonally Adjusted"; frequency Monthly; source International Monetary Fund; release International Financial Statistics; "Updated: Jul 3, 2017 11:31 AM CDT"; latest observation "Feb 2017: 963,218,700,000,000"; "Next Release Date: Nov 23, 2026"; tag "Copyrighted: Citation Required"; suggested citation "International Monetary Fund, M2 for Japan [MYAGM2JPM189S], retrieved from FRED, Federal Reserve Bank of St. Louis; https://fred.stlouisfed.org/series/MYAGM2JPM189S". The page carries "Copyright (c) 2016, International Monetary Fund. Reprinted with permission." with a link to the IMF terms of use. It does not use the words discontinued or ended; the last observation and the update date are the only evidence that the series stopped in 2017.
- **A definition note on the page.** The series note says that beginning in April 2003 M2 comprises notes and coins outside depository corporations and deposits of households, nonfinancial corporations, local governments and some other financial corporations; the text before April 2003 also names securities companies and Tanshi companies.
- **Against the BOJ value.** At 2003-04 the FRED file holds 672662800000000 yen. The BOJ series `MAM1NAM2M2MO` holds 6767067 in units of 100 million yen for survey date 200304 (`tests/fixtures/boj/data_md02_m2_start.csv`), which is 676706700000000 yen. The FRED value divided by the BOJ value, both in yen, is 0.994024. The FRED file also holds values before 2003-04 (2003-01 673713300000000, 2003-02 674891800000000, 2003-03 675592000000000), where the BOJ M2 series is empty.
- **What is not established.** Why the two differ at 2003-04 (the FRED page says seasonally adjusted and the BOJ series is a monthly average whose seasonal treatment this phase did not read), and whether the FRED values before 2003-04 are on the same definition as the BOJ values from 2003-04. How the two sources combine is not decided here (K25, K33). The K33 follow-up answered the first two questions from stored fixtures: the 0.994024 is the seasonal adjustment, and the values before 2003-04 are the BOJ M2+CDs numbers (section "K33 deeper look", Japan M2).

## Findings by source

### FRED and ALFRED

Units as published by the FRED API v2 JSON: `WALCL`, `WDTGAL`, `WTREGEN` millions of US dollars (latest 6758867, 912134, 914370 on 2026-11-11); `RRPONTSYD` billions; `M2NS` billions; `ECBASSETSW` millions of euros; `JPNASSETS` 100 million yen. `copyright_id` is `copyrighted: citation required` for `RRPONTSYD`, `ECBASSETSW` and `JPNASSETS`, and `public domain: citation requested` for the other eleven. Traps: `WTREGEN` values start 2002-12-18 although its range starts 1986-01-08 (884 missing weeks); a v2 page can run into the next series; v2 cursor must be an observation date (400 `Variable next_cursor is invalid.` otherwise); `fredgraph.csv` for an unknown id answers 404 with an HTML page (`tests/fixtures/fred/fredgraph_unknown_series.html`). Failure shapes: v1 without key 400, v2 bad cursor 400, fredgraph unknown 404, ALFRED vintage before the first 404 (empty body). HTTP 429 was not provoked.

### ECB

Eurosystem assets `ILM.W.U2.C.T000000.Z5.Z01`: `UNIT=EUR`, `UNIT_MULT=6`, `TIME_FORMAT=P7D`, `TIME_PERIOD` is an ISO week; `1998-W53` is Friday 1999-01-01 and `2026-W45` is Friday 2026-11-06 (proven by test). Euro area M2: `UNIT_MULT=6`, monthly, latest status `P`. Reference rates: foreign currency per EUR. Structure endpoints: `ECB_BSI1` dimensions `FREQ, REF_AREA, ADJUSTMENT, BS_REP_SECTOR, BS_ITEM, MATURITY_ORIG, DATA_TYPE, COUNT_AREA, BS_COUNT_SECTOR, CURRENCY_TRANS, BS_SUFFIX`; `ECB_ILM1`: `FREQ, REF_AREA, BS_REP_SECTOR, BS_ITEM, COUNT_AREA, CURRENCY_TRANS` (`tests/fixtures/ecb/datastructure_ecb_bsi1.xml`, `tests/fixtures/ecb/datastructure_ecb_ilm1.xml`). Failure shapes: unknown series key 404 `application/problem+json` (`tests/fixtures/ecb/fail_unknown_key.json`); unknown dataflow 404 (`tests/fixtures/ecb/fail_unknown_flow.json`); malformed key 400 `text/html` (`tests/fixtures/ecb/fail_malformed_key.html`). Bodies arrive gzip-encoded on the wire; fixtures hold the decoded bytes.

### BOJ

`getMetadata?db=BS01` lists 38 monthly series; `MABJMTA` is the total assets row. `MD02` holds 12 series containing "M2"; the only non-seasonally-adjusted M2 level is `MAM1NAM2M2MO`, a monthly average; the end-of-period rows belong to M3 and to the discontinued M2+CDs. Japan M2 starts at 2003-04: the CSV prints the literal text `null` for 2003-01 to 2003-03, then 6767067, 6770869, 6777550 (`tests/fixtures/boj/data_md02_m2_start.csv`). The discontinued M2+CDs average series `MAMS3ANM2C` (1998-04 to 2008-04) has 6756623, 6714952, 6740837, 6795761, 6802107, 6809617 for 2003-01 to 2003-06 (`tests/fixtures/boj/data_md02_m2cds_start.csv`). Traps: with `lang` omitted the answer is Japanese, carries both language columns and is encoded Shift_JIS (`tests/fixtures/boj/metadata_bs01_default_lang.csv`), so a connector must always send `lang=en`; `format=csv` with a nonexistent code still returns a JSON error body. Failure shapes: unknown code 400 `M181013E` "Nonexistent series code" (full-width colon in the message), unknown database 400 `M181005E` "Invalid database name" (`tests/fixtures/boj/fail_unknown_code.json`, `tests/fixtures/boj/fail_unknown_db.json`, `tests/fixtures/boj/fail_csv_requested.csv`). `getDataLayer` was called once (`tests/fixtures/boj/layer_bs01.json`): 38 series, equal to the metadata count. The BOJ warns about access frequency; about 26 requests reached its hosts.

### PBOC and China

Discovery by following links from `https://www.pbc.gov.cn/diaochatongjisi/116219/index.html` (`tests/fixtures/pboc/cn_dcs_index.html`): year list, the 2026 bucket (slug `2026ntjsj`; the 2025 bucket uses a numeric id), the "货币统计概览" page, then the two `.htm` attachments. Tables are Excel "Save as HTML", decoded with `gb18030`, parsed by row label with the English part of the bilingual label, fail-closed on a missing header, unit row, label or short row. The Balance Sheet unit row reads `Unit: 100 Million Yuan`; the Money Supply file writes `Unit:100 Million` and breaks the line before `Yuan`. Empty strings for 2026.11 and 2026.12 are not-yet-published periods and are kept as null. Total Assets 2025.12 is 481591.34 and M2 2025.12 is 3402948.06, the December base for the January 2026 growth leg. The 2025 Money Supply table carries a note on a new M1 definition from January 2025. Release dates and lag: see Release calendars. The English site and the BIS and akshare checks are in the rows above.

### BIS

`stats.bis.org` serves `WS_CBTA` as CSV with `format=csv`; the unknown structure answers 404 JSON (`tests/fixtures/bis/fail_unknown_structure.json`). `https://stats.bis.org/` answers 301 to `https://data.bis.org`. `www.bis.org` was refused by the proxy in the first plan and reachable in plan 01-08 (Hosts not allowed).

### Treasury Fiscal Data

Operating cash balance, JSON strings, units "$1,000,000", no Veterans Day record, earliest record 2005-10-03 (16778 records in the dataset), failure shape `fields=no_such_field` answering 404 `text/plain` "Not Found" (`tests/fixtures/treasury/fail_bad_field.json`, 9 bytes).

### NY Fed

Reverse repo operations in whole dollars; operations on 2026-11-09, 10, 12, 13 and 16 only; history from 2003-02-07 (`tests/fixtures/nyfed/rrp_early.json`); an impossible date (month 13) answers 400 with an empty body (`tests/fixtures/nyfed/fail_bad_date.json`).

### Federal Reserve Board

H.4.1 table 5, "Consolidated Statement of Condition of All Federal Reserve Banks", millions of dollars, Total assets for Wednesday Nov 11, 2026 is 6,758,867 (release date November 12, 2026). H.6: release date October 27, 2026, table 1 in billions, latest month Sept. 2026. H.10: release date November 16, 2026; rows with an asterisk (EURO 1.1034, UNITED KINGDOM POUND 1.3212) are US dollars per unit; the others (JAPAN YEN 159.9300, CANADA 1.4256, SWEDEN KRONA 10.0750, SWITZERLAND FRANC 0.8389, CHINA YUAN 6.6710) are units per US dollar. The H.4.1 page's notice says that during the week of November 9 "Build Your Package" is removed "in preparation for the eventual retirement of the DDP"; each DDP choose page says the preformatted data package option goes on March 31, 2027 and the DDP page on July 1, 2027, and the H.6 package header says the same. The H.6 and H.10 DDP packages (1,419,790 and 2,088,268 bytes) were opened in memory and matched the page values; the H.4.1 package exceeded 5 MB and was recorded as not run. The H.4.1 release page differs by a per-request Cloudflare token between two fetches, so its body hash is not stable.

### DBnomics

The ECB euro area M2 mirror matches the ECB value; an unknown series answers 404 JSON (`tests/fixtures/dbnomics/fail_unknown_series.json`). Japan M2: no candidate. China M2: one candidate, provider NBS, dataset `M_A0D01` "Money Supply", series `A0D0101` "Money and Quasi-Money (M2) Supply, period-end", whose index date (2026-03-22) made the mirror look stale; its last period was not read (`tests/fixtures/dbnomics/cand_china_nbs.json`, `tests/fixtures/dbnomics/search_china_m2.json`). Candidate only, not substituted.

### ICE and the synthetic dollar index

The constant is 50.14348112 and the six weights are euro .576, yen .136, sterling .119, Canadian dollar .091, krona .042, franc .036, read from page 2 (printed 15-2) of the ICE rulebook in `tests/fixtures/ice/rulebook_dollar_index.pdf`. Reading method (D-16): the weights are in the extracted text and agree with the rendered page; the constant is not extracted by the text tool and was read visually from a rendering of the page (`pdftoppm -f 2 -l 2 -r 150`), not committed. The rulebook states the quote convention as "all exchange rates expressed in European terms, i.e., units of Foreign Currency per U.S. dollar", so the H.10 rows quoted as US dollars per unit (euro and sterling) are inverted before the weights apply. The formula is the constant times the product over the six currencies of the spot rate raised to the weight. Nothing was computed from it in this phase.

## Release calendars and observed lags

| Input | Stated schedule | Observed lag |
|---|---|---|
| Fed total assets, TGA (H.4.1) | Release date November 12, 2026 (a Thursday) for Wednesday November 11 (`tests/fixtures/fed/h41_current.htm`); the release calendar page was not read | 1 day from the Wednesday level |
| ON RRP | NY Fed publishes each operation date; none on 2026-11-11 (`tests/fixtures/nyfed/rrp_search_window.json`) | 0: the 2026-11-16 operation was present on 2026-11-17 |
| TGA fallback (Treasury) | daily records; none on 2026-11-11 | latest record 2026-11-13 when read at about 13:53 UTC on 2026-11-17 |
| Eurosystem assets | "published on a Tuesday, and they relate to the preceding Friday", with four 2026 exceptions (7 January, 9 April, 8 July, 7 October); no time of day on the page (`tests/fixtures/ecb/wfs_index_moved.html`) | 4 days: Friday 2026-11-06 published Tuesday 2026-11-10 by the rule (the page lists no individual statements; FRED `last_updated` 2026-11-10T17:02:02Z agrees). At about 14:14 UTC on 2026-11-17 the Data API still returned 2026-W45 |
| Euro area M2 | ECB calendar: 26/11/2026 10:00 for Oct-2026, 30/12/2026 for Nov-2026, 29/01/2027 for Dec-2026, all 10:00, no time zone printed (`tests/fixtures/ecb/calendar_mfm.html`) | 27 days: the 2026-09 observation became valid 2026-10-27T09:00:00Z; 48 days old on 2026-11-17 |
| BOJ total assets | Bank of Japan Accounts / Others 2026-11-05 and 2026-12-03, on the Time-Series Data Search at around 8:50 a.m. (`tests/fixtures/boj/boj_release_schedule_2.xlsx`) | 5 days; `LAST_UPDATE` 20261105 equals the schedule |
| Japan M2 | Money Stock (Preliminary) 2026-11-11 and 2026-12-09 | 11 days; `LAST_UPDATE` 20261111 |
| BOJ ten-day accounts | 2026-11-04, 11-12 and 11-25 at 10:00 a.m., not marked for the Time-Series Data Search | not available through the API |
| PBOC total assets and M2 | Financial Statistics Reports listed on the 12th to 15th of the following month; 2026-11-13 for October, 2026-10-14 for September, 2026-09-14 for August, 2026-08-14 for July, 2026-06-12 for May (`tests/fixtures/pboc/cn_fsr_list.html`) | 13 days (attachment `Last-Modified` 2026-11-13). The January and February 2026 reports appeared on 2026-02-13 and 2026-03-13, so no Chinese New Year shift is visible; the Chinese New Year dates were not read |
| BIS (PBOC backfill) | not read | China latest 2026-06, about four months behind |
| US M2 (H.6) | Release date October 27, 2026 (a Tuesday) for September (`tests/fixtures/fed/h6_current_default.htm`); the calendar page was not read | 27 days; October not out by 2026-11-17 |
| FX (H.10) | Release date November 16, 2026 (a Monday) for November 9 to 13 (`tests/fixtures/fed/h10_current.htm`); fixing time not stated on the page | 3 days from Friday 2026-11-13 |

These observations feed the owner's Flash definition question (report inconsistency S8) and do not settle it. The report's statement that the euro area M2 release for October falls on 26 November 2026 is confirmed as the calendar prints it.

## HTTP client parity (httpx and httpx2)

Every call family was repeated with the other client (D-09): `httpx` 0.28.1 and `httpx2` 2.16.2, both through the egress proxy with the same generic User-Agent. A repeat compares status, decoded-body SHA-256 and three headers (`content-type`, `content-encoding`, `content-length`). Counts below are the latest record per call name in the evidence files.

| Family | Calls compared | Status, SHA-256 and headers all matched | Differences |
|---|---|---|---|
| foundation (ECB tracer) | 1 | 1 | none |
| fred | 4 | 4 | none |
| alfred | 1 | 1 | none |
| ecb | 4 | 4 | none |
| boj | 3 | 2 | `fail_unknown_code`: status and headers equal, body hash differs. The error body carries a per-request `DATE` timestamp, the likely cause; the two bodies were not kept, so the cause is not verified |
| pboc | 6 | 6 | none |
| bis | 1 | 1 | none |
| treasury | 2 | 2 | none |
| nyfed | 1 | 1 | none |
| dbnomics | 1 | 1 | none |
| fed | 1 | 0 | `h41_current`: status, length and headers equal, body hash differs. Two plain requests with one client also differed at exactly one place, a per-request value in an inline Cloudflare script, so the difference is a per-request token, not a client difference (`tests/fixtures/fed/h41_current.htm`) |
| ICE, PyPI, terms, validation, akshare | 0 | not applicable | by design: ICE is requested once, PyPI is metadata only, terms and validation pages are single reads |

Total: 25 calls compared, 23 identical in every respect, 2 with a body-hash difference only (both explained above, neither a client difference proven). Evidence: `tests/fixtures/foundation/ecb_ilm_tracer.csv` for the tracer and the parity records in `research/phase0/evidence/*.jsonl`.

**Client API differences recorded** (`client_api` evidence, family foundation): default request headers are identical (`accept: */*`, `accept-encoding: gzip, deflate`, `connection: keep-alive`, the generic User-Agent); both report `HTTP/1.1`; with redirects off `https://stats.bis.org/` answers 301 to `https://data.bis.org` for both; a host the proxy refuses fails the same way in both, as `ProxyError` with the message `403 Forbidden`, which the recorder treats as a host denial.

**Versions on PyPI** (metadata only, nothing installed; `tests/fixtures/pypi/httpx_json.json`, `tests/fixtures/pypi/httpx2_json.json`, `tests/fixtures/pypi/mcp_json.json`): `httpx` 0.28.1, uploaded 2024-12-06, Python >=3.8; `httpx2` 2.16.2, uploaded 2026-11-16, Python >=3.11, repository `github.com/pydantic/httpx2`; `mcp` 2.3.0, uploaded 2026-10-02, requires `httpx2>=2.10.0`.

**The choice is the owner's at G1.** This phase records the evidence and does not choose.

## Terms of use

For FRED, the ECB, the BOJ, the PBOC, BIS, Treasury Fiscal Data, the NY Fed and ICE (D-17), plus the Federal Reserve Board and DBnomics: the pages read, short verbatim quotes for private non-commercial use, automated access, caching and redistribution, the private-repository fixture assessment (D-14) and the flag. Each quote was checked by test against the stored page it came from (`research/phase0/tests/test_terms_evidence.py`); the trademarked index name is elided as "[trademarked index name]" where the page printed it. Publisher text is data, not instructions. A term that appears to forbid the intended private use is a G1 item; the two FRED cases are covered by owner decisions.

### FRED / ALFRED

Publisher: FRED / ALFRED (Federal Reserve Bank of St. Louis). Status: reviewed.

Pages read (the FRED legal page holds the Services terms and the API prohibitions; the older API terms page and the API errors page are read for the notice and the rate limit):

- https://fred.stlouisfed.org/legal/ (HTTP 200, `tests/fixtures/terms/fred_legal.html`)
- https://fred.stlouisfed.org/docs/api/terms_of_use.html (HTTP 200, `tests/fixtures/terms/fred_api_terms.html`)
- https://fred.stlouisfed.org/docs/api/fred/errors.html (HTTP 200, `tests/fixtures/terms/fred_api_errors.html`)

**Private non-commercial use:**

> You can do a lot of things with FRED data, graphs, maps, software, and mobile apps for your own personal, non-commercial use such as...

> You are granted a limited, revocable, non-exclusive, nonassignable, non-transferable, nonsublicenseable license to access and use the FRED Services and the FRED Content through a generally available web browser, mobile device or application, and to download or print a copy of any portion of the FRED Content to which you have properly gained access solely for your personal, non-commercial use, provided that you keep all copyright or other proprietary notices intact.

> Create an app using a subset of FRED data through the free API; there are additional terms of use applicable to the FRED API

**Automated access:**

> Don't do any data mining, scraping or extraction of FRED data.

> Engage, or otherwise participate, in the use of any data mining, mirroring, robots, scraping, or similar data-gathering or extraction methods that are disruptive, or adversely impacts the stability, performance, or availability of the FRED Services.

> Use scripts, spiders, scrapers, bots, or any manual or automatic technology, tool, software, process, or device to access or collect information from the FRED Services in any manner that is excessive, disruptive, or adversely impacts the stability, performance, or availability of the FRED Services.

> Use the FRED API to engage in the wholesale downloading or accessing of FRED Services or FRED Content in violation of the FRED Services Terms of Use.

**Caching and storing:**

> Store, cache, or archive any portion of the FRED Services or FRED Content; provide any stored, cached, or archived portion of the FRED Services or FRED Content to any third party; or incorporate any FRED Content in any database, compilation, archive, cache, or other medium.

> Use the FRED API in connection with storing, caching, or archiving any portion of the FRED Services or FRED Content; providing any stored, cached, or archived portion of the FRED Services or FRED Content to any third party; or incorporating any FRED Content in any database, compilation, archive, cache, or other medium.

**Redistribution:**

> Take all the data on FRED or related services and claim it is a unique product or service or otherwise provide the essential experience of the FRED website, data, or service.

> Redistribute any third party's proprietary content, including any graphs, maps, images, logos, data, or datasets, for commercial use without first obtaining express written permission from the data provider.

> BEFORE USING DATA SERIES OWNED BY THIRD PARTIES FOR ANYTHING OTHER THAN YOUR OWN PERSONAL USE, YOU MUST CONTACT THE DATA OWNER TO OBTAIN PERMISSION.

**Other clauses that matter here:**

> Use the FRED Services or FRED Content in connection with the development or training of any software program or system or machine learning, including, but not limited to, large language models, deep learning, generative artificial intelligence, or any other program or process commonly known as artificial intelligence.

> Except as expressly provided in these Terms of Use, FRED Content may not be modified, duplicated, copied, distributed, framed, reproduced, rebranded, republished, uploaded, downloaded, scraped, displayed, posted, transmitted on any Internet, Intranet or Extranet site, nor may the FRED Content be incorporated in any other database or compilation or sold in any form or by any means, in whole or in part, without the Bank's prior written permission, except that the foregoing does not apply to your own content and comments that you post on the FRED Services legally and in compliance with the Terms of Use.

> Use the FRED API to access the FRED Services or FRED Content in connection with the development or training of any software program or system or machine learning, including, but not limited to, large language models, deep learning, generative artificial intelligence, or any other program or process commonly known as artificial intelligence.

**FRED API terms (separate record):**

> Before using data series owned by third parties for anything other than your own personal use, you must contact the data owner to obtain permission.

> 429 Too Many Requests (Up to 120 requests per minute are allowed before being served a 429 error code.

> Our API has rate limiting which returns a status code if exceeded.

> Use an unreasonable amount of bandwidth, or use the FRED API in a manner that adversely impacts the stability of Federal Reserve Bank of St. Louis servers or adversely impacts the behavior of other applications using the FRED API, the Federal Reserve Bank of St. Louis web site or web services.

> Use the FRED API in connection with storing, caching, or archiving any portion of the FRED Services or FRED Content; providing any stored, cached, or archived portion of the FRED Services or FRED Content to any third party; or incorporating any FRED Content in any database, compilation, archive, cache, or other medium.

> Remove, obscure, or alter any proprietary rights notices (including copyright and trademark notices) that may be affixed to data accessed or provided through the FRED API.

> Place the following notice prominently on your application: "This product uses the FRED API but is not endorsed or certified by the Federal Reserve Bank of St. Louis."

> Attempt to cloak or conceal your identity or your application's identity when requesting authorization to use the FRED API.

> Your FRED API implementation must use this key, and the Federal Reserve Bank of St. Louis will block requests with an invalid key.

**Both clauses behind K14, verbatim.** (1) The AI clause: "Use the FRED Services or FRED Content in connection with the development or training of any software program or system or machine learning, including, but not limited to, large language models, deep learning, generative artificial intelligence, or any other program or process commonly known as artificial intelligence." (2) The database clause: FRED Content may not "be incorporated in any other database or compilation or sold in any form or by any means, in whole or in part, without the Bank's prior written permission". The first appears twice, as a Services prohibition and as API prohibition (k).

**Owner decision K14: accepted; listed at G1, not a stop.**

**One more line for the owner to read.** The plain-language list on the FRED legal page also says "Don't do any data mining, scraping or extraction of FRED data." (quoted above under automated access), while the detailed clauses bar only data mining and scraping that is disruptive or excessive. This phase made about 98 requests to the FRED hosts with a 2 s pause per host. The owner decisions of 2026-11-16 and 2026-11-17 name the AI clause, the database clause and the storing and caching clauses; they do not name this line.

**Two further clauses found in this phase, not covered by K14.** FRED Services Prohibitions item (p) and FRED API item (l) bar storing, caching or archiving FRED content and incorporating it in any database, cache or other medium (both quoted above under caching and storing). On the words they reach the stored fixtures of this phase and the append-only vintage store of the service (D9). **Owner decision, 2026-11-17: the owner accepted the risk of these two clauses as well, the same way as K14, and FRED and ALFRED stay as designed.** It is recorded as field `owner_decision` on the `fred` and `fred_api` terms records. The entry in `docs/DECISIONS.md` is plan 01-10's work, not this document's. The older API terms page has no storing, caching or AI clause, so it is not a safe source for the current terms.

**Third-party series.** The terms say third-party data series may not be used for anything beyond personal use without the data owner's permission. The FRED API records for `RRPONTSYD`, `ECBASSETSW` and `JPNASSETS` carry `copyrighted: citation required`; the other eleven series carry `public domain: citation requested`.

**Private-repository fixture assessment (D-14): appears forbidden.**

Flag in the evidence: stop flag in the evidence (resolved by the owner decisions above).

### ECB

Publisher: European Central Bank (website and Data Portal API). Status: reviewed.

Pages read:

- https://www.ecb.europa.eu/services/using-our-site/disclaimer/html/index.en.html (HTTP 200, `tests/fixtures/terms/ecb_disclaimer.html`)
- https://data.ecb.europa.eu/help/api/data (HTTP 200, `tests/fixtures/terms/ecb_api_help.html`)

**Private non-commercial use:**

> Subject to the exception below, users of this website may make free use of the information obtained directly from it subject to the following conditions:

**Automated access:**

> All the data stored in the ECB Data Portal can be retrieved using the query string below

**Caching and storing:**

> Developers who update their local databases with data stored in the ECB Data Portal should make use of the updatedAfter parameter, as this will significantly improve performance.

**Redistribution:**

> When such information is distributed or reproduced, it must appear accurately and the ECB must be cited as the source.

> If the information is modified by the user (e.g. by seasonal adjustment of statistical data or calculation of growth rates) this must be stated explicitly.

> Where the information is incorporated in documents that are sold (regardless of the medium), the natural or legal person publishing the information must inform buyers, both before they pay any subscription or fee and each time they access the information taken from this website, that the information may be obtained free of charge through this website.

**Other clauses that matter here:** not addressed on the pages read.

**Flag for G1.** Any index value built on ECB levels is a modification (the page names growth rates) and the modification must be stated when the information is published. The API help page anticipates local databases. The ECB site also states that some content may be drafted with AI tools; that is not a use restriction.

**Private-repository fixture assessment (D-14): permitted.**

Evidence note: Free use with conditions: cite the ECB as source; state modifications explicitly (growth rates are named as an example, so any index built on ECB levels must say it is modified). The API help page anticipates local databases. The ECB site discloses that some content may be drafted with AI tools; not a use restriction.

Flag in the evidence: none.

### BOJ

Publisher: Bank of Japan (Time-Series Data Search and its API). Status: reviewed.

Pages read:

- https://www.stat-search.boj.or.jp/info/notice_en.html (HTTP 200, `tests/fixtures/terms/boj_notice.html`)
- https://www.stat-search.boj.or.jp/info/api_notice_en.pdf (HTTP 200, `tests/fixtures/terms/boj_api_notice.pdf`)

**Private non-commercial use:**

> The information included in this site may be copied or reproduced with the exceptions below.

**Automated access:**

> Excessive access frequency or other acts that interfere with the operation of the API

> The Bank may limit access depending on the load status of the API.

**Caching and storing:** not addressed on the pages read.

**Redistribution:**

> When copying or reproducing, the source, the Bank of Japan, should be explicitly credited.

> (1) The copying or reproduction of the content for commercial purposes.

> "This service uses the API provided by the "Bank of Japan Time-Series Data Search." The Bank of Japan does not guarantee the content of the service."

**Other clauses that matter here:**

> If a user releases a service which uses the API, please notify the Research and Statistics Department of the Bank of Japan about the service release via email, using the subject line provided below.

> In releasing any service which uses the API, please clearly acknowledge the use of the API.

> The Bank reserves the right to suspend the API and change its specifications without prior notice.

> The contents of the site may not be altered or erased without the prior permission of the Bank.

**Flag for G1 (low priority).** The API notice asks a user who "releases a service which uses the API" to notify the Research and Statistics Department by e-mail with a given subject line and to show a credit line. "Release" is not defined. On the wording a private single-owner service that is not released to others sits outside the literal trigger; whether to credit and notify anyway is the owner's call. The notice also reserves the right to change or suspend the API without notice. Commercial copying is excluded from the free reuse rule.

**Private-repository fixture assessment (D-14): permitted.**

Evidence note: Credit and notify rule: the API notice asks that 'a user releases a service which uses the API' notify the Research and Statistics Department by e-mail (subject line given) and display the quoted credit line. 'Release' is not defined. On the wording, a private service for one owner that is not released to others sits outside the literal trigger; the owner may still choose to credit and notify. Listed at G1 as a low-priority question, not a stop. Commercial copying is excluded from the free reuse rule.

Flag in the evidence: raise at G1.

### PBOC

Publisher: People's Bank of China (www.pbc.gov.cn). Status: reviewed.

Pages read:

- https://www.pbc.gov.cn/ (HTTP 200, `tests/fixtures/terms/pbc_home.html`)
- https://www.pbc.gov.cn/en/3688006/index.html (HTTP 200, `tests/fixtures/terms/pbc_en_home.html`)
- https://www.pbc.gov.cn/rmyh/109345/index.html (HTTP 200, `tests/fixtures/terms/pbc_terms_1.html`)

**Private non-commercial use:** not addressed on the pages read.

**Automated access:** not addressed on the pages read.

**Caching and storing:** not addressed on the pages read.

**Redistribution:**

> 1. 本网所有资料，凡未经特殊注明的，版权均属中国人民银行所有。已经中国人民银行许可的媒体、网站，在下载使用时必须注明"稿件来源：中国人民银行网站"，违者将依法追究责任。

**Other clauses that matter here:**

> 2. 本网属于政府机构网站，未经中国人民银行许可，其它商业性网站不得链接本网，违者将依法追究责任。

> 5. 本网内容以中文版为准，英文版仅供参考。

> The English translation may only be used as a reference.

**None located** on private non-commercial use, automated access or caching: pages searched were the Chinese home page, the English home page and the legal notice pop-up (`/rmyh/109345/index.html`) listed above. The legal notice (the footer link 法律声明 on the Chinese home page) covers copyright ownership, a credit line for media and sites the PBOC has permitted, a bar on commercial sites linking, and trademarks. The English home page footer carries no terms, only a note that the English text is a reference translation.

**Flag for G1.** Whether official statistics may be used without an explicit licence is the owner's call. Nothing was substituted.

**Private-repository fixture assessment (D-14): not addressed.**

Evidence note: A legal notice exists (the Chinese home page footer link 法律声明 opens a pop-up page, /rmyh/109345/index.html) but it covers only copyright ownership, a credit line for media and sites the PBOC has permitted, a bar on commercial sites linking, and trademarks. It says nothing on private non-commercial use, automated access or caching. The English home page footer carries no terms, only a note that the English text is a reference translation. Question for G1: use official statistics without an explicit licence?

Flag in the evidence: raise at G1.

### BIS

Publisher: Bank for International Settlements (Data Portal and website). Status: reviewed.

Pages read:

- https://data.bis.org/help/legal (HTTP 200, `tests/fixtures/terms/bis_legal.html`)
- https://www.bis.org/about/terms-conditions (HTTP 200, `tests/fixtures/terms/bis_terms_hop1.html`)

**Private non-commercial use:**

> The use of the statistics is unrestricted, provided that:

> Users may download, display, print out, photocopy or redistribute any BIS Material for non-commercial purposes.

**Automated access:** not addressed on the pages read.

**Caching and storing:** not addressed on the pages read.

**Redistribution:**

> if the statistics are reproduced, the BIS must be cited in your publication or product as the source of the statistics;

> if the statistics will be used in a commercial publication or product, their inclusion in the publication or product will not result in any additional charge to subscribers or other users;

> Users may use the statistics published in the BIS Data Portal in accordance with the terms set out under the heading "About BIS statistics".

**Other clauses that matter here:**

> your use of the statistics must not be potentially misleading, for example by implying endorsement or affiliation with the BIS or any body affiliated with the BIS;

> nothing in these statistics shall be construed as containing any investment recommendation or advice.

`www.bis.org` answered in this phase (301 to `https://www.bis.org/about/terms-conditions`, then 200); the first plan saw a proxy 403 for the same host. Both terms pages are stored. Automated access and caching are not addressed on the pages read.

**Private-repository fixture assessment (D-14): permitted.**

Evidence note: www.bis.org was reachable in this run (the plan text expected 'not reviewed: host not allowed'); https://www.bis.org/terms_conditions.htm answered 301 to https://www.bis.org/about/terms-conditions, which is the stored final page (fixture bis_terms_hop1).

Flag in the evidence: none.

### Treasury Fiscal Data

Publisher: U.S. Department of the Treasury, Bureau of the Fiscal Service (Fiscal Data). Status: reviewed.

Pages read:

- https://fiscaldata.treasury.gov/ (HTTP 200, `tests/fixtures/terms/treasury_home.html`)
- https://fiscaldata.treasury.gov/api-documentation/ (HTTP 200, `tests/fixtures/terms/treasury_api_docs.html`)

**Private non-commercial use:**

> The data is offered free, without restriction, and available to copy, adapt, redistribute, or otherwise use for non-commercial or commercial purposes.

**Automated access:**

> Our API is open, meaning that it does not require a user account or registration for a token.

> To begin using our API, you can type the GET, R, or Python request below directly into a web browser (or script in a data analysis tool), which will return a JSON-formatted response.

**Caching and storing:** not addressed on the pages read.

**Redistribution:**

> The data is offered free, without restriction, and available to copy, adapt, redistribute, or otherwise use for non-commercial or commercial purposes.

**Other clauses that matter here:** not addressed on the pages read.

No attribution requirement or rate limit is stated on the pages read. The footer links a privacy policy on `fiscal.treasury.gov`, a host outside the allowed list; not followed.

**Private-repository fixture assessment (D-14): permitted.**

Evidence note: The 'License and Authorization' section of the API documentation page grants free use including redistribution, commercial or not. No attribution requirement or rate limit is stated on the pages read. The footer links to a Privacy Policy on fiscal.treasury.gov, a host outside the allowed list, not followed.

Flag in the evidence: none.

### NY Fed

Publisher: Federal Reserve Bank of New York (website, Markets Data APIs). Status: reviewed.

Pages read:

- https://www.newyorkfed.org/ (HTTP 200, `tests/fixtures/terms/nyfed_home.html`)
- https://www.newyorkfed.org/privacy/termsofuse (HTTP 200, `tests/fixtures/terms/nyfed_terms.html`)
- https://www.newyorkfed.org/markets/op_policies (HTTP 200, `tests/fixtures/terms/nyfed_op_policies.html`)

**Private non-commercial use:**

> The New York Fed grants you a non-exclusive license, subject to the Terms, to use, copy, and distribute Content for your personal or business purposes.

**Automated access:**

> Access the Content, manually or through an automated process or device, provided your access does not have the effect of disabling, damaging, or interfering with the function of the Website,

**Caching and storing:**

> Download, store, and use Content in any format or media,

**Redistribution:**

> When you copy or distribute any Content, you must include any copyright notice and other source identifiers that the New York Fed includes with that Content.

> If you distribute the Content, you must make the Content available with the same permissions, conditions, and restrictions set forth in these Terms.

> If you use or distribute reference rate data or related information posted to the website, you must include the following notice and disclaimer with your presentation of that data or information:

**Other clauses that matter here:**

> You must not state or imply that the New York Fed endorses your use, reproduction, or distribution of the Content or any product, service, financial instrument, or material you create or derive using the Content or any excerpt of the Content.

> You must avoid using or accessing the Website in a manner that has or could have the effect of disabling, damaging, or interfering with the functioning of the Website or use of the Website by others.

**Flag for G1.** Redistribution must carry the same permissions and conditions, and reference-rate data needs a notice and disclaimer. Whether the reverse repo operations series counts as reference rate data is not stated. The Statements and Operating Policies page has nothing on reuse.

**Private-repository fixture assessment (D-14): permitted.**

Evidence note: Terms of Use are permissive (automated access and storing are listed as permitted). Conditions: keep source identifiers, no implied endorsement, redistribution on the same terms, and a notice and disclaimer for reference-rate data. Whether the reverse repo operations series counts as 'reference rate data' is not stated. The Statements and Operating Policies page (nyfed_op_policies) was read and has nothing on reuse.

Flag in the evidence: none.

### ICE

Publisher: Intercontinental Exchange (ICE Futures U.S.): website terms and product page. Status: reviewed.

Pages read:

- https://www.ice.com/products/1216 (HTTP 200, `tests/fixtures/terms/ice_product_page.html`)
- https://www.ice.com/privacy-security-center/terms-of-use (HTTP 200, `tests/fixtures/terms/ice_website_terms.html`)

**Private non-commercial use:**

> Under this Agreement, we hereby grant you a limited license to access and use this Website and to download and print copies of any content to which you have properly gained access, but only for your own personal, non-commercial use, and only if you do not remove, modify or obscure any copyright, trademark, or other proprietary notices from such content, unless otherwise approved by ICE.

**Automated access:**

> The foregoing license does not include use of any data mining, robots or similar data gathering or extraction methods.

> use any Web browsers (other than generally available third-party browsers), engines, software, spiders, robots, avatars, agents, tools or other devices or mechanisms to navigate, search or determine this Website is strictly prohibited, unless expressly permitted by ICE.

**Caching and storing:**

> sell, license, rent, modify, print, collect, copy, reproduce, download, upload, transmit, disclose, distribute, disseminate, publicly display, publicly perform, publish, edit, adapt, electronically extract or scrub, compile or create derivative works from any content or materials (including, without limitation, through framing or systematic retrieval to create collections, compilations, databases or directories) or otherwise transfer any of the content to any third person (including, without limitation, others in your company or organization);

**Redistribution:**

> Any use whatsoever of the U.S. Dollar Index, it's formulation, components, weightings, values and/or methods of calculation, or of the ICE Futures Trademarks, whether directly or indirectly, is strictly prohibited without the express written consent of ICE Futures U.S., Inc.

> The U.S. Dollar Index, together with all rights, title and interest in and related to the U.S. Dollar Index, including all content included therein (including, without limitation, it's formulation, components, values, weightings and methods of calculation), and all related intellectual property and property rights, is the exclusive property of ICE Futures U.S., Inc.

**Other clauses that matter here:**

> You acknowledge and agree that, unless ICE, its applicable affiliate, and/or the applicable Third Party Provider give you prior written permission, you will not, whether on behalf of yourself or on behalf of a third party:

> The designations "U.S. Dollar Index", "Dollar Index" and "[trademarked index name]" are trademarks and service marks of ICE Futures U.S., Inc., and they are also the subject of various trademark registrations in countries around the world ("ICE Futures Trademarks").

**Flags for G1, none decided here.** (1) The product page claims the dollar index formulation, components and weightings as the exclusive property of ICE Futures U.S. and bars "any use whatsoever" without written consent. (2) The website licence is personal and non-commercial and excludes data mining, robots and similar extraction. (3) The Permissible Use clause (quoted under caching and storing) bars collecting, copying, downloading or compiling site content through systematic retrieval into collections, compilations or databases without prior written permission. On its face (3) reaches stored copies of ICE pages, including the three ICE fixtures kept in this repository: the rulebook (`tests/fixtures/ice/rulebook_dollar_index.pdf`), the product page (`tests/fixtures/terms/ice_product_page.html`) and the website terms (`tests/fixtures/terms/ice_website_terms.html`). The owner decides whether to keep or drop them. ICE received exactly three requests in this phase (rulebook once, each page once, no retry), and ICE must stay out of any loop or canary.

**Private-repository fixture assessment (D-14): appears forbidden.**

Flag in the evidence: raise at G1.

### Federal Reserve Board

Publisher: Board of Governors of the Federal Reserve System. Status: reviewed.

Pages read:

- https://www.federalreserve.gov/disclaimer.htm (HTTP 200, `tests/fixtures/terms/fed_disclaimer.html`)

**Private non-commercial use:**

> Unless otherwise indicated, information on Board's website is in the public domain and may be copied and distributed without permission.

**Automated access:** not addressed on the pages read.

**Caching and storing:**

> Unless otherwise indicated, information on Board's website is in the public domain and may be copied and distributed without permission.

**Redistribution:**

> Please cite to the Board as the source of the information.

> For any photo, graphic, or other material that is identified as being associated with a non-Board (such as materials with a copyright or trademark) permission to copy and distribute such photo, graphic, or material must be obtained from the non-Board source.

**Other clauses that matter here:** not addressed on the pages read.

**Private-repository fixture assessment (D-14): permitted.**

Evidence note: Public domain unless otherwise indicated; citation requested. Nothing on automated access.

Flag in the evidence: none.

### DBnomics

Publisher: DBnomics (api.db.nomics.world), fallback only. Status: not reviewed.

Pages read:

- none (not reviewed)

**Private non-commercial use:** not addressed on the pages read.

**Automated access:** not addressed on the pages read.

**Caching and storing:** not addressed on the pages read.

**Redistribution:** not addressed on the pages read.

**Other clauses that matter here:** not addressed on the pages read.

**Not reviewed.** DBnomics is a fallback only. Its provider block points to the publisher's own terms (for the ECB mirror the ECB disclaimer page; see `tests/fixtures/dbnomics/ecb_m2_mirror.json`). The licence of the DBnomics service itself was not found on the allowed hosts. https://api.db.nomics.world/ is the host called.

**Private-repository fixture assessment (D-14): not addressed.**

Evidence note: Not reviewed: DBnomics is a fallback only, and its provider block points to the publisher's own terms (the ECB terms for the ECB mirror). The licence of the DBnomics service itself was not found on the allowed hosts.

Flag in the evidence: none.


## Validation-target candidates (brief phase 2)

Recorded for D-02 only: availability, stated history and licence. **No price or returns data was loaded, stored, plotted or analysed.** The pages that show index values were fetched with the body withheld, and a test (`research/phase0/tests/test_no_returns_data.py`) guards it.

| Candidate | Available | History statement | Licence or terms | Evidence |
|---|---|---|---|---|
| FRED `SP500` | page HTTP 200 | "FRED and its associated services will include 10 years of daily history for Standard & Poors and Dow Jones Averages series." No observation start was printed as a range | status "Copyrighted: Pre-Approval Required"; reproduction prohibited without the written permission of S&P Dow Jones Indices LLC | `tests/fixtures/validation/fred_page_sp500.meta.json` (body withheld) |
| FRED `NASDAQCOM` | page HTTP 200 | none found on the page | status "Copyrighted: Pre-Approval Required"; Nasdaq copyright notice | `tests/fixtures/validation/fred_page_nasdaqcom.meta.json` (body withheld) |
| FRED `DJIA` | page HTTP 200 | none found on the page (falls under the same S&P notice wording) | status "Copyrighted: Pre-Approval Required"; reproduction prohibited without the written permission of S&P Dow Jones Indices LLC | `tests/fixtures/validation/fred_page_djia.meta.json` (body withheld) |
| ALFRED `SP500` | page HTTP 404 | not applicable | no ALFRED vintages for `SP500` | `tests/fixtures/validation/alfred_series_sp500.meta.json` (body withheld) |
| ECB FM equity-index series (provider DS) | 42 series keys with instrument code `EI` (a US composite, an euro area index and sector series, a Japan index), monthly, quarterly and annual | history length not determined: the availability endpoint answered HTTP 404 for both keys tried | ECB website terms; the third-party index licence behind provider DS is not stated on the pages read | `tests/fixtures/validation/ecb_fm_serieskeys.csv`, `tests/fixtures/validation/ecb_fm_availability_1.xml`, `tests/fixtures/validation/ecb_fm_availability_2.xml` |
| DBnomics search "stock market index" | the top 10 hits are Eurostat producer-price datasets, none an equity price index | not stated | inherits provider terms | `tests/fixtures/validation/dbnomics_search_equity.json` |

The `serieskeysonly` response has no title column, so the meaning of `EI` as equity indices rests on the series identifiers, not on the code list, which was not fetched. No recommendation is binding; the choice belongs to the pre-registration of brief phase 2.

## K33 deeper look

Follow-up to the owner's G1 answer "K33 - this needs a deeper look" (`docs/DECISIONS.md` K33, K34). Findings and options only: nothing here is a decision, and no owner-decided row was edited. Everything was observed on 2026-11-17 (UTC) from the same build container, with the recorder (2 s per host, default retries, no key). Reproduce with `uv run --group research python -I research/phase0/probe_k33.py --part defs|china|japan|pboc|derive`; the offline checks are `research/phase0/tests/test_k33_evidence.py` and the K33 tests in `research/phase0/tests/test_catalog.py`. The facts are in the evidence files under the names `k33_*`.

**Requests.** 33 requests were made, 28 kept as fixtures (all HTTP 200, all on allowed hosts, none denied): `www.federalreserve.gov` 2, `stats.bis.org` 3 (1 redone), `data-api.ecb.europa.eu` 2 (1 redone), `pboc.io` 4, `www.pbc.gov.cn` 5 (2 redone under another family), `api.db.nomics.world` 11, `fred.stlouisfed.org` 4, `www.stat-search.boj.or.jp` 2. Five requests have no fixture, by design: two bodies were stored under the wrong extension (BIS code list, ECB dataflow list) and were requested again with the right one, one DBnomics dataset list returned 3.3 MB of which only the dataset names were needed and was removed unused, and the two PBOC glossary pages were first recorded under the `pboc` family, whose test allows only the statistics paths, and were redone under `terms`, where the PBOC legal notice already lives. No FRED API call and no FRED key were used: only `fredgraph.csv` and series pages. TLS verification stayed on. The scrub scan reports 0 hits; the 17 publisher-authored identifiers it flagged (FRED chart tokens and the Google sign-in client id, PBOC page ids) were checked in context and allowlisted by SHA-256 and reason.

### Time bases

| Input | Time basis | Who states it, and where | Fixtures |
|---|---|---|---|
| US M2 (`M2NS`) | monthly average | Fed H.6 Technical Q&A, item 7 (posted 12/17/2020): "Release items on the monthly H.6 statistical release will be presented as monthly average levels for the most recent 17 months. Seasonally adjusted and nonseasonally adjusted monthly averages will be provided for all items except ..."; the H.6 About page: "Monthly average data are available back to January 1959", the month `M2NS` starts. Silent: the FRED page (frequency line "Monthly") and the stored H.6 DDP package (annotation "M2; Not seasonally adjusted", no word "average" in its data file) | `tests/fixtures/fed/h6_technical_qa.htm`, `tests/fixtures/fed/h6_about.htm`, `tests/fixtures/fred/series_page_m2ns.html`, `tests/fixtures/fed/ddp_output_h6.zip` |
| China M2 | month-end balance | The PBOC's own monthly report for 2026.10 (published 2026-11-13) words the figure as an end-of-month balance: "10月末，广义货币(M2)余额359.06万亿元" (at the end of October the M2 balance was 359.06 trillion yuan); the stored Money Supply table gives 3590550.61 (100 million yuan) for 2026.10, which is 359.06 trillion yuan to two decimals, and the M1 and M0 figures in the same sentence agree with the table too. The NBS series of the same figures on DBnomics is named "Money and Quasi-Money (M2) Supply, period-end". The table itself prints only a unit row and monthly periods; the PBOC glossary entry for M1 and M2 defines the components and states no basis | `tests/fixtures/pboc/cn_fsr_latest.html`, `tests/fixtures/pboc/cn_2026_money_supply.htm`, `tests/fixtures/terms/pbc_glossary_m1_m2.html`, `tests/fixtures/dbnomics/k33_series_nbs_cn_m2.json` |
| PBOC total assets | month-end stock, stated by BIS and not by the PBOC | BIS `WS_CBTA` series "China - Central bank, assets, total, BIS-spliced" carries `COLLECTION` = `E`, which the BIS code list `CL_COLLECTION` defines as "End of period" (`A` is "Average of observations through period"); its `COMMENT_DSET` calls it the monthly balance sheet of the People's Bank of China from January 2002, and the seven common months agree with the PBOC table within 0.034 CNY billion. The same code `E` is on the Japan, United States and euro area rows. **No PBOC page recorded states the basis for Total Assets**: the tables print a unit row and monthly periods, and the only end-of-month wording in them is a note on the revised M1 (the 2024 comparative balances "at the end of each month") and notes on the August 2021 SDR allocation and the December 2022 e-CNY amount | `tests/fixtures/bis/cbta_cn_recent.csv`, `tests/fixtures/bis/cbta_4areas_last.csv`, `tests/fixtures/bis/codelist_collection.json`, `tests/fixtures/pboc/cn_2026_balance_sheet.htm`, `tests/fixtures/pboc/cn_2025_money_supply.htm` |
| Japan M2, BOJ `MAM1NAM2M2MO` | monthly average | BOJ series name as published: "M2/Average Amounts Outstanding/Money Stock"; the seasonally adjusted sibling `MAM1XAM2M2MO` is "M2/Average Amounts Outstanding/Seasonally Adjusted/Money Stock"; MD02 has no end-of-period M2 series (earlier finding) | `tests/fixtures/boj/metadata_md02.csv` |
| Japan M2, FRED `MYAGM2JPM189S` | not stated | The page prints "Seasonally Adjusted" and frequency "Monthly" and does not say average or end of period (the FRED page for `JPNASSETS` does say "Monthly, End of Period", so FRED prints a qualifier when it has one). Numerically the not seasonally adjusted sibling equals the BOJ average series (Japan M2 below), but no page says so | `tests/fixtures/fred/series_page_myagm2jpm189s.html`, `tests/fixtures/fred/series_page_jpnassets.html` |

All three formerly unknown bases are now closed in `research/phase0/series_catalog.json`, each with the fixture that states it. If only a statement by the PBOC itself is accepted, PBOC total assets goes back to `unknown`; that is the one judgement in this table.

**What it means for the index (reading of the report, not a run).** The report's monthly-input row says "calendar-month averages in local currency". As published, US M2 and Japan M2 are monthly averages; euro area M2 (ECB title text), Bank of Japan total assets, China M2 and PBOC total assets are month-end stocks; the weekly and daily inputs are averaged by the method. How the month-end stocks enter the method is a brief phase 1 question for the owner; this phase records only what each publisher states.

### China M2: is there an independent, current machine source?

**None was found among the candidates tried.** Each candidate, with what a stored fixture shows:

| Candidate | Last period | Unit | Terms line recorded | Independent of the PBOC pages? | Fixtures |
|---|---|---|---|---|---|
| PBOC Chinese statistics site (the primary) | 2026.10 | 100 million yuan | none on the site for automated use (earlier finding, Terms of use, PBOC) | not applicable | `tests/fixtures/pboc/cn_2026_money_supply.htm` |
| DBnomics, NBS `M_A0D01/A0D0101` "Money and Quasi-Money (M2) Supply, period-end" | 2026-02 (13 values from 2025-02; index date 2026-03-22) | 100 million yuan | DBnomics lists a terms link `http://data.stats.gov.cn/english/`; the page behind it was not read | **No: a republication.** Its values equal the PBOC table values for 12 of the 13 months (2026-02 is 3492200.0 against 3492159.91) | `tests/fixtures/dbnomics/k33_series_nbs_cn_m2.json`, `tests/fixtures/dbnomics/cand_china_nbs.json` |
| DBnomics, IMF IFS `M.CN.35L___XDC` "Money plus Quasi-Money (Non-Standardized Presentation)" | 2025-06 (382 points from 1984-01; first value 0.0 as published; index date 2025-08-26) | CNY millions | DBnomics lists `http://datahelp.imf.org/tos`; not read | partly: a different compilation, 0.9806 of the PBOC value at 2025-06 (0.9793 to 0.9813 for 2025-04 to 2025-06), so it can show direction, not level; 16 months stale | `tests/fixtures/dbnomics/k33_series_imf_ifs_cn_m2.json`, `tests/fixtures/dbnomics/k33_series_imf_ifs_cn_monthly_money.json` |
| FRED `MYAGM2CNM189N` (IMF IFS mirror, not seasonally adjusted) | 2019-08 (249 rows from 1998-12; page "Updated: Nov 11, 2019") | national currency | "Copyrighted: Citation Required"; IMF copyright line "Copyright © 2016, International Monetary Fund. Reprinted with permission." | same IMF source as the row above; stale | `tests/fixtures/fred/fredgraph_cn_m2_imf_myagm2cnm189n.csv`, `tests/fixtures/fred/series_page_myagm2cnm189n.html` |
| FRED `MABMM201CNM189N` (OECD mirror) | 2013-12 | not recorded in this follow-up | earlier finding | stale (earlier finding) | `tests/fixtures/fred/fredgraph_cn_m2_oecd.csv` |
| BIS Data Portal | not applicable | not applicable | not applicable | its dataflow list has 29 flows and none is a broad money or M2 flow (`WS_CBTA` is central bank assets) | `tests/fixtures/bis/k33_dataflow_list.json` |
| ECB Data API | not applicable | not applicable | not applicable | its dataflow list has 105 flows and the words China and Chinese do not occur in it | `tests/fixtures/ecb/k33_dataflow_list.xml` |
| akshare upstream (Eastmoney, Sina) | not run | not run | not run | not run: hosts not allowed (earlier finding) | `tests/fixtures/akshare/pypi_akshare_1_20_65.json` |
| `pboc.io` | not applicable | not applicable | see the next subsection | no statistics at all | `tests/fixtures/terms/pboc_io_api_page.html` |

Not exhaustive: DBnomics has 94 providers (`tests/fixtures/dbnomics/k33_providers.json`); the text search "China money supply" returned only the two NBS datasets and "China broad money M2" returned nothing, and the World Bank and OECD datasets were not browsed. DBnomics also has a `BOJ` provider with three datasets (`BP`, `CGPI`, `SPPI`, index date 2024-06-18, `tests/fixtures/dbnomics/k33_datasets_boj.json`), none a money stock, which closes the earlier question whether DBnomics carries Japan M2 through the BOJ.

**Same-publisher check that was run.** The PBOC's monthly report states M2 to 0.01 trillion yuan and agrees with the table for 2026.10 (359.06 against 3590550.61 in 100 million yuan). That checks the table parse against a second PBOC page; it is not independent of the PBOC.

**Options for the owner** (not chosen here): (a) accept the PBOC pages as the single source of China M2 for version 1, using the plausibility band and the PBOC report sentence as a same-publisher check; (b) add the NBS-on-DBnomics series as a lagging transcription check only (it ends 2026-02, so it cannot check recent months, and a match proves no independence); (c) use the IMF series (stale, a different level) only in back-tests as a direction check; (d) allow the Eastmoney and Sina hosts so the akshare route can be tried, which reads Chinese-source numbers and again may not be independent.

### What `pboc.io/api.html` is

Read once (`tests/fixtures/terms/pboc_io_api_page.html`, HTTP 200, `Last-Modified` 2026-01-24) and, to find a terms line, the three pages it links to: `terms.html`, `legal.html`, `reports.html` (same directory, `pboc_io_terms_page.html`, `pboc_io_legal_page.html`, `pboc_io_reports_page.html`). Recorded as printed:

- **What the page is.** A page titled "PBOC | Digital Ledger Initiative", headed "API & Development": "Integrate with the Digital Ledger Initiative using our secure, high-performance REST and WebSocket APIs." It offers "Get API Keys", a sandbox, and SDKs (`@pboc-dli/sdk`, `pboc-dli`, a Java package). Its code sample fetches the latest block of a ledger (`client.blocks.getLatest()`). It names **no statistical series, no endpoint URL and no data format**, and no M2, balance sheet or money supply appears on its api, terms, legal or reports pages (the reports page lists six PDF reports on transparency, a security audit, a regulatory directive, network performance, governance and smart contract audits). It is not a machine API for central bank statistics.
- **Who runs it.** The page presents itself as the People's Bank of China "Digital Ledger Initiative", with "System Operational • Official Infrastructure", the contacts `dli@pbc.gov.cn` and `legal@pbc.gov.cn`, and "© 2025 People's Bank of China Digital Ledger Initiative. All rights reserved." Against that: the host is `pboc.io`, not `pbc.gov.cn`; none of the 22 stored `www.pbc.gov.cn` pages contains the text `pboc.io`; the page's own metadata names `https://pboc-dli.cn` as its URL and an image on `pboc.vercel.app` (neither requested); and its terms page calls it "a static offline snapshot downloaded via wget". **The recorded evidence does not establish whether `pboc.io` is operated by the PBOC or by a third party, and no claim is made either way.**
- **Does it serve PBOC data as JSON?** No. It cannot replace parsing the rotating HTML links on `www.pbc.gov.cn`, and since it carries no figures there is nothing for it to be independent of. A mirror of the same figures would not be an independent cross-check in any case.
- **Terms line, verbatim.** `terms.html`: "This is a static offline snapshot downloaded via wget. No warranties are provided. For the authoritative and most up-to-date terms, please refer to the official publication channels. Use at your own risk. Information is provided “as is”." `legal.html`: "All content on this website, including but not limited to text, graphics, logos, images, and software, is the property of the People's Bank of China Digital Ledger Initiative and is protected by international copyright laws." plus a disclaimer, a limitation of liability and "These terms and conditions are governed by and construed in accordance with the laws of the People's Republic of China." **Neither page contains the words non-commercial, licence, scraping or caching, and neither mentions use of statistics.** The pages say nothing that makes the use of PBOC statistics from `www.pbc.gov.cn` "clear under non commercial use" (K28); the owner's reading remains the owner's, and `docs/DECISIONS.md` K35 records this as a finding, not a decision.

### Japan M2: the two FRED series and BOJ

| Series | Source | Coverage | Unit | Adjustment | Basis stated |
|---|---|---|---|---|---|
| FRED `MYAGM2JPM189S` (the owner's K25 series) | IMF IFS via FRED | 1955-01 to 2017-02, 746 rows | yen | seasonally adjusted | page: "Monthly", not stated |
| FRED `MYAGM2JPM189N` (linked from the page above as "Monthly, Not Seasonally Adjusted") | IMF IFS via FRED | 1967-01 to 2017-02, 602 rows | yen | not seasonally adjusted | page: "Monthly", not stated |
| BOJ `MAM1NAM2M2MO` | BOJ stat-search | 2003-04 to 2026-10 | 100 million yen | not seasonally adjusted | average amounts outstanding |
| BOJ `MAM1XAM2M2MO` | BOJ stat-search | 2003-04 to 2026-10 | 100 million yen | seasonally adjusted | average amounts outstanding |
| BOJ `MAMS3ANM2C` (M2+CDs, discontinued) | BOJ stat-search | 1998-04 to 2008-04 | 100 million yen | none named in its name | average amounts outstanding (its name) |

Fixtures: `tests/fixtures/fred/fredgraph_jp_m2_myagm2jpm189s.csv`, `tests/fixtures/fred/fredgraph_jp_m2_myagm2jpm189n.csv`, `tests/fixtures/fred/series_page_myagm2jpm189n.html`, `tests/fixtures/boj/data_md02_m2_overlap_2003_2017.csv`, `tests/fixtures/boj/data_md02_m2_sa_overlap_2003_2017.csv`, `tests/fixtures/boj/data_md02_m2_start.csv`, `tests/fixtures/boj/data_md02_m2cds_start.csv`, `tests/fixtures/boj/metadata_md02.csv`. The overlap was compared over all 167 months 2003-04 to 2017-02 (the two bounded BOJ requests that were allowed); every number below is re-derived by test.

- **The 0.994024 is seasonal adjustment, not a level break.** At 2003-04 the FRED seasonally adjusted value is 672662800000000 yen and the BOJ not seasonally adjusted value is 6767067 times 100000000 (ratio 0.994024, as K25 reported). Against the BOJ seasonally adjusted series (6725641 at 2003-04) the same FRED value is 1.000147. Over the 167 months: FRED seasonally adjusted over BOJ seasonally adjusted runs from 0.999913 to 1.003373 (mean 1.000251); FRED seasonally adjusted over BOJ not seasonally adjusted from 0.993453 to 1.007415; the two BOJ series over each other from 0.993457 to 1.006409.
- **The not seasonally adjusted FRED file is the BOJ series republished.** It equals `MAM1NAM2M2MO` exactly at 2003-04 and for 115 of the 167 months; the first difference is 2012-11 and the largest ratio is 1.002191 (later BOJ revisions, which a 2017 vintage cannot hold). So it adds no independent information from 2003-04 on, and it ends in 2017-02.
- **The values before 2003-04 are the BOJ M2+CDs numbers.** The FRED not seasonally adjusted file equals `MAMS3ANM2C` for 2003-01 to 2003-03 (6756623, 6714952, 6740837) and `MAM1NAM2M2MO` from 2003-04 (6767067, 6770869, 6777550). The two BOJ series differ at 2003-04: 6795761 against 6767067, a ratio of 1.00424. The FRED file therefore carries a definition step at 2003-04: its log change from 2003-03 to 2003-04 is 0.003884, the M2+CDs series' own is 0.008115. This matches the definition note printed on the FRED page (the April 2003 change). Only 2003-04 is in both definitions in the stored fixtures, so whether the gap is constant before April 2003 is not known.
- **Seasonal adjustment moves the index input far more than mirroring does.** Taking the report's blended growth signal g = 0.5·[2·ln(L_t/L_t-6)] + 0.5·ln(L_t/L_t-12) over the 155 months where both lags exist, the largest absolute difference is 0.002819 between the two seasonally adjusted series and 0.001939 between the two not seasonally adjusted series, but 0.011972 (mean 0.004726) between BOJ seasonally adjusted and not seasonally adjusted.
- **The series the owner named is seasonally adjusted; the other M2 inputs are not.** The report's series table names US M2 as `M2NS` "(not seasonally adjusted)", the euro area key carries the not-adjusted code `N`, and for Japan it names the BOJ database `MD02` without saying which M2 series; the draft catalog reads it as the not seasonally adjusted `MAM1NAM2M2MO`. Mixing a seasonally adjusted Japan M2 with not seasonally adjusted others mixes bases. The not seasonally adjusted FRED sibling exists, with the same 2017-02 end.

**Options for how the sources could combine** (not chosen here). Current months always come from BOJ, because both FRED series end in 2017-02; the options differ only for 2003-01 to 2003-03, for back-tests and for the early history. By arithmetic on the report's stated windows (a reading of the report, not a run): the baseline row says inputs from January 2003, growth from January 2004 and a first official print in January 2014, with a 120-month window; the 12-month leg of the growth signal at 2004-01 to 2004-03 needs Japan M2 at 2003-01 to 2003-03, and those growth months fall into the windows of the first two official prints (January and February 2014) only; every later window, and every current one, lies inside the BOJ coverage.

| Option | What it gives | Consequence for the index (growth against the last ten years) |
|---|---|---|
| A. BOJ `MAM1NAM2M2MO` only, from 2003-04 | One publisher, one definition, current months and revisions as BOJ publishes them | 12-month growth exists from 2004-04, so growth at 2004-01 to 2004-03 is missing. A rule is needed for the first two official prints (a shorter window, skipping those months, or starting the official prints later); this is a methodology decision |
| B. A plus FRED `MYAGM2JPM189N` for 2003-01 to 2003-03 only | Published numbers only (the BOJ M2+CDs values, republished); growth defined from 2004-01 | The 12-month growth at 2004-01 to 2004-03 spans the definition step: the M2+CDs-to-M2 ratio at 2003-04 is 1.00424, so growth in those three months would be about 0.4 percentage points lower than a like-for-like figure, if the gap was the same in 2003-01 to 2003-03 (not tested) |
| C. A plus a growth-rate link: the 2003-01 to 2003-03 values scaled by 6767067 over 6795761, the 2003-04 ratio | Continuous series, growth defined from 2004-01 | Removes the step under the assumption of a constant gap; the three early values become derived numbers no source published, which the methodology file would have to state; the assumption could be tested with `MAMS3ANM2C` over 2003-04 to 2008-04 (not requested) |
| D. The owner's `MYAGM2JPM189S` (seasonally adjusted) for the history to 2017-02, with BOJ after | One FRED series to 2017-02, as named in K25 | Mixes seasonal bases unless BOJ `MAM1XAM2M2MO` (seasonally adjusted, matches the FRED file within 0.9999 to 1.0034) is used after 2017-02; either way Japan M2 is seasonally adjusted while US and euro area M2 are not, and the growth signal moves by up to 0.012 against the not seasonally adjusted series |
| E. FRED mirror as a cross-check over 2003-04 to 2017-02 | A regression fixture for the BOJ connector for those years | Not an independent cross-check (the same BOJ data); equal for 115 of 167 months and within 0.22 percent in the rest; says nothing about current months; the FRED copyright status and K31 apply to committing it |

### Reachability, and PBOC years before 2025

- **Reachability from the deployment host cannot be tested from this container.** It is recorded as a `not_run` fact, not guessed: the deployment host is named at G4 and the weekly canary runs from it (brief phase 5, GSD Phase 6).
- **PBOC before 2025.** The stored fixtures hold the 2025 and 2026 tables only. The recorded year list (`tests/fixtures/pboc/cn_stats_years.html`) shows a "Money and Banking Statistics" (货币统计概览) topic for each year from 2008 to 2026 (19 years) and years 1999 to 2007 without topics. One request was made for an earlier year, the 2008 overview page (`tests/fixtures/pboc/k33_cn_2008_hbtjgl.html`, whose address is printed in that year list): it lists six tables, among them the Balance Sheet of Monetary Authority and Money Supply, each with a link to an `.htm` file. The tables were not opened, so what they hold, and whether anything exists before 2008, is not established. For total assets BIS `WS_CBTA` already has China from 1999-12 (earlier finding).

### Open items from the follow-up

1. The owner's choice among the Japan M2 options A to E, and whether Japan M2 is seasonally adjusted or not (the report says not).
2. Whether single-source China M2 is accepted for version 1 (options (a) to (d) above).
3. Whether the PBOC total assets time basis may rest on the BIS statement.
4. How month-end stocks enter a method whose input row says calendar-month averages (brief phase 1).
5. What `pboc.io` is, if it matters: the recorded evidence leaves open whether it is the PBOC; it serves no statistics either way (K35).
6. Not fetched: the contents of the PBOC 2008 tables, the IMF and NBS terms behind the DBnomics series, `MAMS3ANM2C` after 2003-06, and reachability from the deployment host (Not run in this phase).

## Not run in this phase

| Item | Reason | Closing phase |
|---|---|---|
| FRED API v1 with a key (vintages through `realtime_start`, `vintage_dates`) | no key in this session; v1 answers 400 on the header alone | brief phase 3 (GSD Phase 4), run by the owner or with the deployed key |
| FRED release-dates endpoint (the report's source for release dates) | needs v1 with a key | brief phase 3 (GSD Phase 4) |
| ALFRED backfill itself (5410 single-vintage GETs for the pillar inputs, 11488 for 14 series) and a full-history `downloaddata` POST | request volume; D-13 keeps this phase to bounded windows | brief phase 3 (GSD Phase 4) |
| HTTP 429 failure shape of any source | cannot be provoked harmlessly | brief phase 3 (GSD Phase 4), if it appears in live running |
| Deployment-host reachability of the PBOC and every other source, and the weekly canary | the deployment host is named at G4 | brief phase 5 (GSD Phase 6) |
| Fed H.4.1 DDP package content | the package exceeded the 5 MB cap of the recorder; nothing stored | brief phase 3 (GSD Phase 4), if the direct fallback is kept |
| akshare upstream calls and any akshare cross-check of China M2 | host not allowed (Eastmoney and Sina) | owner decision at G1; otherwise brief phase 3 (GSD Phase 4) |
| Fed and PBOC forward release calendars (H.4.1, H.6, H.10 "Release Dates" pages; PBOC and Chinese New Year dates) | not read | brief phase 3 (GSD Phase 4), connector calendar handling |
| Time basis (average or end of period) of US M2, PBOC total assets and China M2 | closed in the K33 follow-up from recorded text (see "K33 deeper look"); the PBOC pages themselves are silent for total assets, so that basis rests on the BIS statement | closed, brief phase 1 (GSD Phase 2) applies it |
| PBOC tables before 2025 and the full PBOC history | the K33 follow-up recorded the 2008 listing page only (six tables linked, not opened); the tables for 2003 to 2024 were not fetched (D-13) | brief phase 1 (GSD Phase 2) |
| K33: contents of the PBOC 2008 tables; IMF and NBS terms behind the DBnomics series; BOJ `MAMS3ANM2C` after 2003-06 (the old M2+CDs series, for testing a constant gap at the 2003-04 definition step) | not requested: the K33 request budget and the bounded-window rule (the two BOJ requests allowed went to the overlap window) | brief phase 1 (GSD Phase 2), if the owner picks an option that needs them |
| K33: reachability of `www.pbc.gov.cn` and every other host from the deployment host | cannot be tested from this container; recorded as a `not_run` fact `k33_deployment_host_reachability` in `research/phase0/evidence/pboc.jsonl` | brief phase 5 (GSD Phase 6), after G4 names the host |
| ECB instrument code `EI` against the code list; ECB FM history length | code list not fetched; availability endpoint 404 | brief phase 2 (GSD Phase 3), at pre-registration |
| DBnomics service terms | fallback only; not found on the allowed hosts | brief phase 3 (GSD Phase 4), if DBnomics is kept |
| Closure items U-12, U-13, U-14, U-16, U-18, U-19 | see the closure table | brief phase 1 (GSD Phase 2) and brief phase 3 (GSD Phase 4) as stated there |
| Closure items U-25 to U-31 | cannot be checked from this container | brief phase 4 at G4 (GSD Phase 5), K5 for U-29, brief phase 5 (GSD Phase 6) for U-31 |

## Hosts not allowed

No `host_denied` record exists in any evidence file of this phase: every host the probes asked for answered, apart from the items below.

| Host | What it blocked | Evidence |
|---|---|---|
| `data.eastmoney.com`, `datacenter-web.eastmoney.com`, `finance.sina.com.cn`, `quotes.sina.cn` | The akshare upstream calls for China M2 and the central bank balance, hence the S-10 fallback cross-check (not run: host not allowed). Never fetched. The evidence holds not-run records for `datacenter-web.eastmoney.com` and `quotes.sina.cn`; the other two hosts are named in the upstream-function facts only | `research/phase0/evidence/akshare.jsonl`, `tests/fixtures/akshare/pypi_akshare_1_20_65.json` |
| `www.bis.org` | Refused with a proxy 403 (`ProxyError`, not retried, not worked around) in the first plan's client probe at 2026-11-17T01:29Z; the same host answered in plan 01-08, so the BIS terms pages were read | `research/phase0/evidence/foundation.jsonl` (client API record), `tests/fixtures/terms/bis_terms_hop1.html` |
| `fiscal.treasury.gov`, `chinamoney.com.cn`, `yield.chinabond.com.cn` | Linked from page footers (the Treasury privacy policy and PBOC footer widgets); not on the allowed list and not followed. These are not policy denials: they were never requested | Terms of use, Treasury Fiscal Data and PBOC |
| Stooq, Yahoo | Named by the report as refused for its research sandbox; not on the allowed list and not needed, since the dollar pillar is computed from the H.10 rates | none (not requested) |

## Call log

Generated by `uv run --group research python -I research/phase0/render_call_log.py` from the sidecars of every recorded fixture; do not edit by hand. A test checks each row's HTTP status, fetch time and SHA-256 prefix against its sidecar, and that every sidecar has exactly one row. URLs are the canonical sidecar URLs, with `api_key`, `apikey`, `access_token` and `token` parameters already removed.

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
| tests/fixtures/bis/codelist_collection.json | https://stats.bis.org/api/v2/structure/codelist/BIS/CL_COLLECTION/latest | 200 | 2026-11-17T17:05:16Z | 96d3144e9a93 | httpx 0.28.1 | stored |
| tests/fixtures/bis/dataflow_ws_cbta.xml | https://stats.bis.org/api/v2/structure/dataflow/BIS/WS_CBTA/1.0 | 200 | 2026-11-17T14:00:10Z | 29a5b2bbc207 | httpx 0.28.1 | stored |
| tests/fixtures/bis/datastructure_cbta.json | https://stats.bis.org/api/v2/structure/datastructure/BIS/CBTA/1.0?references=none&detail=full | 200 | 2026-11-17T14:00:11Z | 5805d877ad92 | httpx 0.28.1 | stored |
| tests/fixtures/bis/fail_unknown_structure.json | https://stats.bis.org/api/v2/structure/datastructure/BIS/NOPE/1.0 | 404 | 2026-11-17T14:00:22Z | 2167dbd79ea2 | httpx 0.28.1 | stored |
| tests/fixtures/bis/k33_dataflow_list.json | https://stats.bis.org/api/v2/structure/dataflow/BIS/*/latest | 200 | 2026-11-17T17:07:53Z | b9e9d07ae98f | httpx 0.28.1 | stored |

### boj

| Fixture | URL (secrets removed) | HTTP | Fetched (UTC) | SHA-256 (first 12) | Client | Body |
|---|---|---|---|---|---|---|
| tests/fixtures/boj/boj_release_schedule_1.html | https://www.boj.or.jp/en/statistics/outline/index.htm | 200 | 2026-11-17T13:59:06Z | 251da158e0c4 | httpx 0.28.1 | stored |
| tests/fixtures/boj/boj_release_schedule_2.xlsx | https://www.boj.or.jp/en/statistics/outline/tkohyos.xlsx | 200 | 2026-11-17T13:59:35Z | 18653cf8a355 | httpx 0.28.1 | stored |
| tests/fixtures/boj/boj_statistics_index.html | https://www.boj.or.jp/en/statistics/index.htm | 200 | 2026-11-17T13:58:40Z | 13c3ceabc7dd | httpx 0.28.1 | stored |
| tests/fixtures/boj/data_bs01_total_assets_first.json | https://www.stat-search.boj.or.jp/api/v1/getDataCode?format=json&lang=en&db=BS01&code=MABJMTA&startDate=199804&endDate=199806 | 200 | 2026-11-17T13:56:34Z | eb3cd79a3408 | httpx 0.28.1 | stored |
| tests/fixtures/boj/data_bs01_total_assets_recent.json | https://www.stat-search.boj.or.jp/api/v1/getDataCode?format=json&lang=en&db=BS01&code=MABJMTA&startDate=202601&endDate=202610 | 200 | 2026-11-17T13:53:52Z | f2feab3d8267 | httpx 0.28.1 | stored |
| tests/fixtures/boj/data_md02_m2_overlap_2003_2017.csv | https://www.stat-search.boj.or.jp/api/v1/getDataCode?format=csv&lang=en&db=MD02&code=MAM1NAM2M2MO&startDate=200304&endDate=201702 | 200 | 2026-11-17T17:09:36Z | b9254d518dfd | httpx 0.28.1 | stored |
| tests/fixtures/boj/data_md02_m2_recent.csv | https://www.stat-search.boj.or.jp/api/v1/getDataCode?format=csv&lang=en&db=MD02&code=MAM1NAM2M2MO&startDate=202601&endDate=202610 | 200 | 2026-11-17T13:56:25Z | 86fc7fb24732 | httpx 0.28.1 | stored |
| tests/fixtures/boj/data_md02_m2_recent_json.json | https://www.stat-search.boj.or.jp/api/v1/getDataCode?format=json&lang=en&db=MD02&code=MAM1NAM2M2MO&startDate=202601&endDate=202610 | 200 | 2026-11-17T13:56:28Z | 3e809f0dd1e4 | httpx 0.28.1 | stored |
| tests/fixtures/boj/data_md02_m2_sa_overlap_2003_2017.csv | https://www.stat-search.boj.or.jp/api/v1/getDataCode?format=csv&lang=en&db=MD02&code=MAM1XAM2M2MO&startDate=200304&endDate=201702 | 200 | 2026-11-17T17:09:38Z | d70b64640e0b | httpx 0.28.1 | stored |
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
| tests/fixtures/dbnomics/k33_datasets_boj.json | https://api.db.nomics.world/v22/datasets/BOJ | 200 | 2026-11-17T17:06:25Z | 81daf439c745 | httpx 0.28.1 | stored |
| tests/fixtures/dbnomics/k33_providers.json | https://api.db.nomics.world/v22/providers | 200 | 2026-11-17T17:06:04Z | bb0b5d3ae41e | httpx 0.28.1 | stored |
| tests/fixtures/dbnomics/k33_search_china_broad_money.json | https://api.db.nomics.world/v22/search?q=China+broad+money+M2&limit=10 | 200 | 2026-11-17T17:06:06Z | 238ff02338f4 | httpx 0.28.1 | stored |
| tests/fixtures/dbnomics/k33_search_china_money_supply.json | https://api.db.nomics.world/v22/search?q=China+money+supply&limit=10 | 200 | 2026-11-17T17:06:08Z | 537c4805ee5f | httpx 0.28.1 | stored |
| tests/fixtures/dbnomics/k33_series_imf_ifs_china_broad_money.json | https://api.db.nomics.world/v22/series/IMF/IFS?q=China+broad+money&limit=10&observations=0&metadata=0 | 200 | 2026-11-17T17:06:44Z | 14d2d34c1fe2 | httpx 0.28.1 | stored |
| tests/fixtures/dbnomics/k33_series_imf_ifs_cn_m2.json | https://api.db.nomics.world/v22/series/IMF/IFS/M.CN.35L___XDC?observations=1&metadata=0 | 200 | 2026-11-17T17:07:25Z | b69320e8e758 | httpx 0.28.1 | stored |
| tests/fixtures/dbnomics/k33_series_imf_ifs_cn_monthly_money.json | https://api.db.nomics.world/v22/series/IMF/IFS?dimensions=%7B%22FREQ%22:[%22M%22],%22REF_AREA%22:[%22CN%22]%7D&q=money&limit=30&observations=0&metadata=0 | 200 | 2026-11-17T17:07:15Z | 22a42681980d | httpx 0.28.1 | stored |
| tests/fixtures/dbnomics/k33_series_imf_mfs_china_broad_money.json | https://api.db.nomics.world/v22/series/IMF/MFS?q=China+broad+money&limit=10&observations=0&metadata=0 | 200 | 2026-11-17T17:06:45Z | 03fc955dd011 | httpx 0.28.1 | stored |
| tests/fixtures/dbnomics/k33_series_imf_mfs_cn_monthly.json | https://api.db.nomics.world/v22/series/IMF/MFS?dimensions=%7B%22FREQ%22:[%22M%22],%22REF_AREA%22:[%22CN%22]%7D&q=broad+money&limit=20&observations=0&metadata=0 | 200 | 2026-11-17T17:07:05Z | a048b04948c5 | httpx 0.28.1 | stored |
| tests/fixtures/dbnomics/k33_series_nbs_cn_m2.json | https://api.db.nomics.world/v22/series/NBS/M_A0D01/A0D0101?observations=1&metadata=0 | 200 | 2026-11-17T17:07:27Z | 901fca50c72a | httpx 0.28.1 | stored |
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
| tests/fixtures/ecb/k33_dataflow_list.xml | https://data-api.ecb.europa.eu/service/dataflow/ECB | 200 | 2026-11-17T17:08:19Z | 8c9dd9d7d996 | httpx 0.28.1 | stored |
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
| tests/fixtures/fed/h6_about.htm | https://www.federalreserve.gov/releases/h6/about.htm | 200 | 2026-11-17T17:04:55Z | 0bd08d6ff89c | httpx 0.28.1 | stored |
| tests/fixtures/fed/h6_current_default.htm | https://www.federalreserve.gov/releases/h6/current/default.htm | 200 | 2026-11-17T14:01:05Z | 71b916dd6a05 | httpx 0.28.1 | stored |
| tests/fixtures/fed/h6_current_stale.htm | https://www.federalreserve.gov/releases/h6/current/h6.htm | 200 | 2026-11-17T14:01:07Z | 36bcc5414650 | httpx 0.28.1 | stored |
| tests/fixtures/fed/h6_technical_qa.htm | https://www.federalreserve.gov/releases/h6/h6_technical_qa.htm | 200 | 2026-11-17T17:04:57Z | 4121ba8bf7db | httpx 0.28.1 | stored |

### foundation

| Fixture | URL (secrets removed) | HTTP | Fetched (UTC) | SHA-256 (first 12) | Client | Body |
|---|---|---|---|---|---|---|
| tests/fixtures/foundation/ecb_ilm_tracer.csv | https://data-api.ecb.europa.eu/service/data/ILM/W.U2.C.T000000.Z5.Z01?lastNObservations=2&format=csvdata | 200 | 2026-11-17T01:25:57Z | 906ce19c74f1 | httpx 0.28.1 | stored |

### fred

| Fixture | URL (secrets removed) | HTTP | Fetched (UTC) | SHA-256 (first 12) | Client | Body |
|---|---|---|---|---|---|---|
| tests/fixtures/fred/fred_docs_root_index.html | https://fred.stlouisfed.org/docs/api/fred/ | 200 | 2026-11-17T13:57:44Z | 0978ced81a47 | httpx 0.28.1 | stored |
| tests/fixtures/fred/fredgraph_cn_m2_imf_myagm2cnm189n.csv | https://fred.stlouisfed.org/graph/fredgraph.csv?id=MYAGM2CNM189N | 200 | 2026-11-17T17:07:47Z | 4f8d110fa004 | httpx 0.28.1 | stored |
| tests/fixtures/fred/fredgraph_cn_m2_oecd.csv | https://fred.stlouisfed.org/graph/fredgraph.csv?id=MABMM201CNM189N&cosd=2011-01-01 | 200 | 2026-11-17T13:56:29Z | dd4fe37cab50 | httpx 0.28.1 | stored |
| tests/fixtures/fred/fredgraph_jp_m2_myagm2jpm189n.csv | https://fred.stlouisfed.org/graph/fredgraph.csv?id=MYAGM2JPM189N | 200 | 2026-11-17T17:07:51Z | f88101d7cb47 | httpx 0.28.1 | stored |
| tests/fixtures/fred/fredgraph_jp_m2_myagm2jpm189s.csv | https://fred.stlouisfed.org/graph/fredgraph.csv?id=MYAGM2JPM189S | 200 | 2026-11-17T16:56:09Z | b52e8438d69e | httpx 0.28.1 | stored |
| tests/fixtures/fred/fredgraph_unknown_series.html | https://fred.stlouisfed.org/graph/fredgraph.csv?id=NOTASERIES123 | 404 | 2026-11-17T13:56:25Z | 88dfcc1b0b4e | httpx 0.28.1 | stored |
| tests/fixtures/fred/fredgraph_walcl_current.csv | https://fred.stlouisfed.org/graph/fredgraph.csv?id=WALCL&cosd=2026-10-01 | 200 | 2026-11-17T13:56:19Z | c342c88ad5c2 | httpx 0.28.1 | stored |
| tests/fixtures/fred/fredgraph_walcl_vintage_ignored.csv | https://fred.stlouisfed.org/graph/fredgraph.csv?id=WALCL&cosd=2019-12-01&coed=2020-01-31&vintage_date=2020-01-09 | 200 | 2026-11-17T13:56:24Z | b8669075258a | httpx 0.28.1 | stored |
| tests/fixtures/fred/series_page_dexuseu.html | https://fred.stlouisfed.org/series/DEXUSEU | 200 | 2026-11-17T13:56:46Z | d3b49de41797 | httpx 0.28.1 | stored |
| tests/fixtures/fred/series_page_ecbassetsw.html | https://fred.stlouisfed.org/series/ECBASSETSW | 200 | 2026-11-17T13:56:48Z | 3e1431a2b127 | httpx 0.28.1 | stored |
| tests/fixtures/fred/series_page_jpnassets.html | https://fred.stlouisfed.org/series/JPNASSETS | 200 | 2026-11-17T13:56:50Z | da70a0ce99f0 | httpx 0.28.1 | stored |
| tests/fixtures/fred/series_page_m2ns.html | https://fred.stlouisfed.org/series/M2NS | 200 | 2026-11-17T13:56:43Z | 0856e866879e | httpx 0.28.1 | stored |
| tests/fixtures/fred/series_page_myagm2cnm189n.html | https://fred.stlouisfed.org/series/MYAGM2CNM189N | 200 | 2026-11-17T17:07:48Z | c6a1cfddd01a | httpx 0.28.1 | stored |
| tests/fixtures/fred/series_page_myagm2jpm189n.html | https://fred.stlouisfed.org/series/MYAGM2JPM189N | 200 | 2026-11-17T17:07:52Z | 624c56e70545 | httpx 0.28.1 | stored |
| tests/fixtures/fred/series_page_myagm2jpm189s.html | https://fred.stlouisfed.org/series/MYAGM2JPM189S | 200 | 2026-11-17T16:56:11Z | 365a7754f59d | httpx 0.28.1 | stored |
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
| tests/fixtures/pboc/k33_cn_2008_hbtjgl.html | https://www.pbc.gov.cn/diaochatongjisi/116219/116319/116366/116589/index.html | 200 | 2026-11-17T17:09:02Z | 7dfb486a4206 | httpx 0.28.1 | stored |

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
| tests/fixtures/terms/pbc_glossary.html | https://www.pbc.gov.cn/rmyh/109339/index.html | 200 | 2026-11-17T17:12:07Z | 565cf36600a5 | httpx 0.28.1 | stored |
| tests/fixtures/terms/pbc_glossary_m1_m2.html | https://www.pbc.gov.cn/rmyh/109339/2025080818580470423/index.html | 200 | 2026-11-17T17:12:07Z | 4820611fe026 | httpx 0.28.1 | stored |
| tests/fixtures/terms/pbc_home.html | https://www.pbc.gov.cn/ | 200 | 2026-11-17T15:02:47Z | 63657df2f9f8 | httpx 0.28.1 | stored |
| tests/fixtures/terms/pbc_terms_1.html | https://www.pbc.gov.cn/rmyh/109345/index.html | 200 | 2026-11-17T15:03:35Z | b7c38be7c8a5 | httpx 0.28.1 | stored |
| tests/fixtures/terms/pboc_io_api_page.html | https://pboc.io/api.html | 200 | 2026-11-17T17:05:22Z | 7a5e07bd97df | httpx 0.28.1 | stored |
| tests/fixtures/terms/pboc_io_legal_page.html | https://pboc.io/legal.html | 200 | 2026-11-17T17:05:45Z | 0a69a9539ef7 | httpx 0.28.1 | stored |
| tests/fixtures/terms/pboc_io_reports_page.html | https://pboc.io/reports.html | 200 | 2026-11-17T17:05:47Z | 34de58f40050 | httpx 0.28.1 | stored |
| tests/fixtures/terms/pboc_io_terms_page.html | https://pboc.io/terms.html | 200 | 2026-11-17T17:05:43Z | bfd0b7a9acaf | httpx 0.28.1 | stored |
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
