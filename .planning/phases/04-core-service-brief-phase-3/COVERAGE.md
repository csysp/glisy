# API Coverage — Phase 4 data sources (FRED, ALFRED, ECB, BOJ, NY Fed, PBOC, BIS, DBnomics, Treasury, Federal Reserve Board)

> Full coverage by default. Opt-outs are explicit, reasoned decisions. The service consumes a fixed set of series named by the frozen methodology `methodology/gli-v1.0.toml`; every capability outside that set is opted out for that reason.

| capability | decision | reason |
|---|---|---|
| fred-v1-series-observations | INTEGRATE | |
| fred-v1-series-observations-realtime-range | INTEGRATE | |
| fred-v1-series-vintagedates | OPT-OUT | not needed: vintage lists come from the ALFRED downloaddata page on the verified route (D-19) |
| fred-v1-series-metadata-search-categories-releases-tags-sources-maps | OPT-OUT | not needed: the series set is fixed by the frozen methodology |
| fred-v2-release-observations | INTEGRATE | |
| fred-v2-other-endpoints | OPT-OUT | not needed: only release observations serve as the US fallback (K68) |
| fredgraph-csv | INTEGRATE | |
| alfred-alfredgraph-csv-one-vintage | INTEGRATE | |
| alfred-downloaddata-vintage-list | INTEGRATE | |
| alfred-downloaddata-bulk-post | OPT-OUT | not needed: one recorded attempt only; the one-series one-vintage route is the verified one (D-19) |
| ecb-data-csvdata-ilm-bsi-exr | INTEGRATE | |
| ecb-data-updatedafter-includehistory | OPT-OUT | not needed: includeHistory returns no earlier versions, so ECB vintages start at first fetch (docs/SOURCES.md) |
| ecb-metadata-dataflow-datastructure | OPT-OUT | not needed: keys fixed by the methodology and recorded in Phase 1 |
| boj-getdatacode | INTEGRATE | |
| boj-getmetadata-getdatalayer | OPT-OUT | not needed: codes were discovered in Phase 1 and are fixed by the methodology |
| nyfed-rp-results-search | INTEGRATE | |
| nyfed-rp-reverserepo-results-last | INTEGRATE | |
| nyfed-other-markets-endpoints | OPT-OUT | not needed: only overnight reverse repo operations enter the index (K37) |
| pboc-statistics-index-year-listing-table-pages | INTEGRATE | |
| pboc-english-site-and-financial-statistics-report | OPT-OUT | not needed: the English site is stale and the Chinese tables are the source (K20) |
| bis-sdmx-v2-data-ws-cbta | INTEGRATE | |
| bis-other-dataflows | OPT-OUT | not needed: BIS serves only China assets backfill and audit (K21, K41) |
| dbnomics-v22-series | INTEGRATE | |
| dbnomics-search-and-other-providers | OPT-OUT | not needed: DBnomics is only the euro area M2 fallback |
| treasury-fiscal-data-operating-cash-balance | INTEGRATE | |
| treasury-fiscal-data-other-datasets | OPT-OUT | not needed: only the TGA fallback is used |
| fedboard-ddp-xml-h6-h10 | INTEGRATE | |
| fedboard-ddp-xml-h41 | OPT-OUT | not needed yet: the H.4.1 package was never recorded (it exceeded the recorder cap, K26); FRED v2 covers WALCL and WDTGAL |
| fedboard-html-release-pages | OPT-OUT | explicitly out of scope: "Fed direct" retired as a fallback (K68) |
