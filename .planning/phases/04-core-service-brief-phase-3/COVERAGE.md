# API Coverage — Phase 4 core service (FRED/ALFRED, ECB, BOJ, PBOC, NY Fed, BIS, Treasury, Federal Reserve Board, DBnomics)

> Full coverage by default. Opt-outs are explicit, reasoned decisions.
> Scope rule for this phase: the service integrates the capabilities the frozen methodology GLI v1.0 consumes and the named fallbacks the design report and the owner (K68 item 4) give for them. Every other capability of each external API is opted out with a one-line reason. Every integrated capability is proven offline from recorded fixtures (synthetic and labelled only where no recorded response exists, assumption A1); no live call is made in this phase (D-07, D-08). Plans: FRED 04-07, ECB/BOJ/NY Fed/BIS 04-08, PBOC 04-09, fallbacks 04-10, canary 04-14.

| capability | decision | reason |
|---|---|---|
| FRED v1 series/observations, current values (keyed run route) | INTEGRATE | covers WALCL, WDTGAL, M2NS and the six H.10 rates; primary US route with the key from env or mounted file (D-07); parser proven on synthetic fixtures (A1) |
| FRED v1 series/observations realtime range (ALFRED vintages) for the US backfill | INTEGRATE | RD-4; one request per series per page; offline proof only until the owner adds the key |
| FRED v2 release/observations bulk, release 17 (H.10 rates) as fallback | INTEGRATE | named US fallback per K68 item 4; recorded release 17 pages |
| FRED v2 release/observations for releases other than 17 (H.4.1 release 20, H.6 release 21, the mirrors) | OPT-OUT | recorded v2 pages exist for them (`v2_rel20_*`, `v2_rel21_*`, `v2_rel266_*`, `v2_rel271_*`, `v2_rel379_*`; corrected in plan 04-16, the earlier wording said the release ids were never recorded), but K68 item 4 names only release 17 as a service fallback and no catalog fallback uses them; WALCL has no fallback and those series use other fallbacks or carry |
| FRED fredgraph.csv key-free current values | INTEGRATE | built and used for the recorded history and offline tests; live use disabled unless GLI_FRED_KEYLESS_ROUTE=1 pending the owner (near the K30 line) |
| FRED mirror RRPONTSYD as the ON RRP fallback | INTEGRATE | design report named source, now the fallback behind the NY Fed (K37); recorded ALFRED vintage file |
| FRED mirrors ECBASSETSW and JPNASSETS as fallbacks | OPT-OUT | copyright-tagged mirrors (K31, K37) replaced by their publishers' own values; recorded v2 pages exist (`v2_rel271_ecbassetsw_*`, `v2_rel266_jpnassets_*`; corrected in plan 04-16, the earlier wording said no data response was recorded) but no catalog fallback uses them |
| FRED series MYAGM2JPM189S (K25 Japan M2) | OPT-OUT | ends 2017-02 and is seasonally adjusted (K35), so it cannot supply a live month; the frozen methodology uses BOJ MD02 |
| FRED categories, releases, sources, tags, search, maps, updates, release dates | OPT-OUT | not consumed by the frozen methodology; the planner reads completeness from stored data |
| ALFRED alfredgraph.csv and downloaddata matrix (recorded files) | INTEGRATE | parsers prove first-known versus revised semantics and the unit-switch guard on recorded files |
| ALFRED live per-vintage requests | OPT-OUT | 5,693 single-vintage requests would loop over FRED, against the K30 standing rule |
| ECB Data API ILM weekly Eurosystem total assets | INTEGRATE | frozen input ea_eurosystem_assets |
| ECB Data API BSI euro area M2 | INTEGRATE | frozen input ea_m2 |
| ECB Data API EXR daily reference rates for USD, JPY, GBP, CAD, SEK, CHF | INTEGRATE | flash and nowcast dollar index (D-17 of Phase 2) |
| ECB Data API updatedAfter and includeHistory revision queries | OPT-OUT | a full-series fetch per run plus the append-only changed-value rule covers revisions more simply |
| ECB Data API other dataflows, structure, codelist and availability queries | OPT-OUT | not consumed by the frozen methodology |
| ECB statistical release calendar page | OPT-OUT | completeness comes from stored data; the calendar is documentation only |
| BOJ getDataCode BS01 MABJMTA | INTEGRATE | frozen input jp_boj_assets |
| BOJ getDataCode MD02 MAM1NAM2M2MO | INTEGRATE | frozen input jp_m2 |
| BOJ getDataCode MD02 MAMS3ANM2C for the three definition-step months | INTEGRATE | recorded history only (K42, K68 item 1); never requested live |
| BOJ getMetadata and getDataLayer | OPT-OUT | codes were discovered and pinned in Phase 1; not needed at run time |
| BOJ ten-day accounts and release schedule pages | OPT-OUT | not consumed by the frozen methodology |
| PBOC statistics index, year bucket and money-and-banking listing discovery | INTEGRATE | RD-3: links found from the index page, every link allow-listed before fetch |
| PBOC Balance Sheet of Monetary Authority, Total Assets row | INTEGRATE | frozen input cn_pboc_assets |
| PBOC Money Supply table, M2 row | INTEGRATE | frozen input cn_m2 |
| PBOC monetary survey (2003 M2) | INTEGRATE | recorded history only, as frozen |
| PBOC manual override of a downloaded table | INTEGRATE | RD-3 manual-override command |
| PBOC English-site tables | OPT-OUT | the frozen methodology uses the Chinese-site tables |
| PBOC Financial Statistics Report pages | OPT-OUT | not consumed |
| PBOC recovered 2002, 2009 and 2010 tables (eportal crawl) | OPT-OUT | owner item (K68 item 2, K100); adopting them would be a new data freeze |
| NY Fed Markets API reverse repo operation results to Wednesday stocks | INTEGRATE | frozen input us_on_rrp (K37, K40) |
| NY Fed Markets API other endpoints | OPT-OUT | not consumed |
| BIS SDMX API WS_CBTA M.CN.B.XDC.CNY.N | INTEGRATE | 73 frozen China asset months and the PBOC assets fallback (K41, K100) |
| BIS SDMX API other WS_CBTA areas, dataflows and structure queries | OPT-OUT | not consumed |
| Treasury Fiscal Data DTS operating cash balance (TGA) | INTEGRATE | design report fallback for the TGA |
| Treasury Fiscal Data other datasets | OPT-OUT | not consumed |
| Federal Reserve Board H.6 XML release package (M2 not seasonally adjusted) | INTEGRATE | US M2 fallback (K68 item 4); recorded package matched page values (K26) |
| Federal Reserve Board H.10 XML release package (six rates) | INTEGRATE | H.10 rates fallback (K68 item 4); recorded package |
| Federal Reserve Board H.4.1 XML release package | OPT-OUT | never recorded (exceeded the 5 MB recorder cap, K26), so it cannot be verified; packages retire 2027-03-31 |
| Federal Reserve Board HTML release pages | OPT-OUT | packages and FRED cover the role; no page scraping |
| DBnomics ECB BSI M2 mirror series | INTEGRATE | design report fallback for euro area M2 |
| DBnomics other providers, datasets and search | OPT-OUT | not consumed |
| ICE rulebook and product pages | OPT-OUT | K27: never fetched by the service; the constant comes from the frozen methodology |
| akshare | OPT-OUT | host not allowed; cross-check only and deferred (CONTEXT deferred ideas) |
| Opt-in live canary over every integrated live route | INTEGRATE | RQ-1; built and skipped by default, run live only when the owner allows (D-07) |
