# Pitfalls Research

**Domain:** Self-hosted composite macro-liquidity index service (FRED/ALFRED, ECB, BOJ, scraped PBOC; robust-z over a rolling 10-year window; append-only vintage store; pre-registered validation; REST/MCP/CLI behind Tailscale)
**Researched:** 2026-11-16
**Overall confidence:** MEDIUM. The pitfalls are derived from the design report, the build brief, PROJECT.md and the researcher's domain knowledge. **No live web verification was performed in this pass and no API was called.** Each pitfall carries its own confidence tag:
- **[HIGH]** follows from the project documents themselves, or is stable, well-documented behaviour of a library or API.
- **[MEDIUM]** is domain knowledge that is probably right but must be confirmed by a phase 0 call or a phase 1 measurement.
- **[LOW]** is recalled or inferred and must not be acted on without checking.

Phase key: **P0** source smoke tests, **P1** notebook prototype, **P2** validation, **P3** core service, **P4** interfaces and packaging, **P5** parallel run.

---

## Critical Pitfalls

### C1: Unit and scale errors that pass every "does it parse" check

**What goes wrong:** Net liquidity F = WALCL − WDTGAL − RRPONTSYD mixes USD millions (WALCL, WDTGAL) with USD billions (RRPONTSYD). Omitting the x1000 makes the RRP term vanish silently. The TGA billions-to-millions switch (Nov 2025, per the report) means ALFRED vintages for the TGA series straddle two scales. Foreign legs add more: PBOC and BOJ in ¥100 million, ECB in EUR million, FRED JPNASSETS in ¥100 million, and a Treasury Fiscal Data fallback in USD millions.
**Why it happens:** A level-only plausibility band ("TGA between 0 and 2,000,000") is wide enough to accept a 1000x error. Values still parse as floats.
**Consequences:** A x1000 error gives negative F, so `ln` returns NaN, or a one-month spike that the robust z clips at ±3 and hides. A scale change inside a vintage history corrupts any as-of replay.
**Prevention:**
- Store the raw payload and a per-series, per-version unit factor in metadata. Never put the factor in code that can change without a record.
- Assert units from the source's own metadata (the FRED `units` field, the SDMX `UNIT_MULT` attribute, the PBOC table header). Do not infer them from the magnitude.
- Add a month-on-month jump check on the derived log change (for example |Δln| above a per-series threshold quarantines the observation), not only a level band. A 1000x error is a Δln of about 6.9.
- Treat a unit change mid-history as a break. Assert the unit on every vintage during the ALFRED backfill.
- Bands come from observed data (brief rule: pin a number only after seeing it from the source).
**Warning signs:** Negative or NaN F. RRP contributing under 0.1% to F while the facility was large in 2022-23. Any series with a Δln above about 0.5 in one month. Fed assets in the quadrillions.
**Phase:** P0 (record units and magnitudes in SOURCES.md, record fixtures). P3 (enforcement in connectors, plus a test that feeds a x1000 fixture and expects quarantine). **[HIGH]**

### C2: Mixed time-basis conventions (Wednesday level, week average, month-end, monthly average)

**What goes wrong:** The spec says "calendar-month averages", but the sources use different bases. Fed assets and TGA are Wednesday levels. RRP is daily, "sampled Wednesdays" per the report. The Eurosystem weekly statement is, to my recollection, a Friday-dated position published the following Tuesday (FRED labels its mirror differently). PBOC assets and M2 and ECB M2 are end-of-month stocks. US M2NS and Japan M2 are, as I recall, monthly averages of daily or outstanding balances. Averaging Wednesday observations gives 4 or 5 observations per month. Wednesday holidays leave gaps in daily series such as RRPONTSYD.
**Why it happens:** Each connector is written separately and each "works". The basis is never recorded.
**Consequences:** The six-month leg compares months built on different bases. Quarter-end and year-end spikes in ON RRP and in China M2 enter some months and not others. A Wednesday-sampled RRP and a mean over all business days differ by large amounts at quarter-ends. A holiday-Wednesday join on exact dates drops RRP or fills it with zero.
**Prevention:**
- Record the basis (average, end-of-period, Wednesday level) per series in the methodology file and SOURCES.md.
- Aggregate to months through a single function that enforces a minimum count of observations per month and flags partial months. Use a documented holiday rule (last prior business day) for the Wednesday sample.
- Never average a partial current month and call it the month's value. The Flash and Nowcast use different, labelled windows (28-day averages for Nowcast).
- Measure, in P1, how much the headline moves if all series are put on one basis (for example month-end for all). If it matters, record it as a limitation.
**Warning signs:** Months with 5 Wednesdays showing a step in F. RRP NaN on Wednesday holidays. Count of observations per month not recorded in the stored print. Nowcast systematically differing from the later Preliminary around tax dates.
**Phase:** P0 (confirm the basis of every series), P1 (basis sensitivity), P3 (monthly aggregation function, tests). **[MEDIUM]** (bases recalled, not confirmed).

### C3: Look-ahead bias from current-vintage data, and false "as first published" claims

**What goes wrong:** Back-test histories built from today's FRED view use revised values and benchmark revisions that the market and the service did not have at the time. Only the US leg has real vintages (ALFRED). ECB, BOJ and PBOC vintages start at first fetch, so most of the index is current-vintage for any back-test. Further traps:
- ALFRED stamps observations older than its first archived vintage with that first vintage date, so "as of 2014" replays are not what was published in 2014.
- Series added to FRED later have vintage dates equal to the addition date.
- Using `output_type=4` (initial release only) is not the same as "what was known on the print date". The Preliminary for month M uses the latest vintage available on the print date, not the first release.
- The constant-2025-FX weights (k) are knowledge from 2026 applied to 2014 prints.
**Why it happens:** The FRED API returns today's view by default (the report cites this). It is easy to forget that `realtime_start=realtime_end=today`.
**Consequences:** Validation results look better than a live service would have achieved, and every back-test output would claim more than it can.
**Prevention:**
- Every back-test output carries a fixed statement: US = ALFRED vintages, other sources = current vintage as first fetched on date X (R-D4).
- Replay uses "as-of date" semantics (latest vintage with vintage date ≤ as-of date).
- Check in P0 which ALFRED vintage coverage exists per series, and record the earliest real vintage per series.
- Record the forward-looking k weights as a known limitation. Optionally test sensitivity to the k year in P1.
**Warning signs:** Back-test and live prints for the same month differ by more than typical revision size. A back-test claiming "as first published" for a non-US series. ALFRED vintage dates clustered on one early date.
**Phase:** P0 (vintage coverage per series), P1 and P2 (label every output), P3 (as-of replay is a tested operation). **[HIGH]** for the principle; **[MEDIUM]** for ALFRED coverage details.

### C4: Validation signal is not available when the regression assumes it is (publication lag)

**What goes wrong:** The index for month M is only official around the 26th-30th of M+1. A regression of returns in M+1 on the index for M uses a number that did not exist at the start of M+1. Lags 0 and 1 are contemporaneous or look-ahead by construction.
**Why it happens:** Panels are indexed by reference month, and "lag 0 to 6" is applied to reference months.
**Consequences:** Spurious predictability at short lags. The published "nulls" are not nulls.
**Prevention:** Pre-register the information set: the return window starts after the Preliminary date (about the end of M+1). Report lags as "months after the Preliminary date", not months after reference month. Label lag 0 as contemporaneous and exclude it from any claim of forecasting.
**Warning signs:** Best lag at 0 or 1. Results that weaken when the target window is shifted one month.
**Phase:** P2 (protocol); the pre-registration text must be written before returns data are opened. **[HIGH]**

### C5: Parameter-tuning leakage between phase 1 and phase 2 (garden of forking paths)

**What goes wrong:** Phase 1 compares robust-z vs plain-z vs percentile, windows, growth blends, and tests the pillar-1 split. If the notebook also looks at returns or the S&P series while doing this, the "pre-registered" validation in phase 2 is contaminated and "out-of-sample from 2019" is not out of sample, because parameters (10-year window, 6/12 blend, ±3 clip, weights) were chosen looking at a sample that includes 2019-2026.
**Why it happens:** Convenience. One notebook, one data frame.
**Consequences:** Overfit design reported as validated. Multiple comparisons (lags 0-6 x targets x horizons x sub-samples x variants) inflate false positives.
**Prevention:**
- Keep returns data out of the phase 1 notebook entirely. Phase 1 criteria are distributional only (band frequencies, pillar correlations, 2020 distortion, stability).
- Freeze the methodology file at G2 before any returns are loaded.
- Pre-register the family of tests and the correction (Holm or Benjamini-Hochberg, or a block-bootstrap max-statistic). Publish all lags and all nulls, as the brief requires.
- State plainly that the "out-of-sample" period is out-of-sample only for parameters fitted after seeing returns, which should be none.
**Warning signs:** A phase 1 notebook importing a price series. A "preferred variant" that changes after G2. A validation write-up that lists significant lags without a family size.
**Phase:** P1 (discipline), P2 (protocol). **[HIGH]**

### C6: Wrong inference on overlapping growth, trending levels and a persistent regressor

**What goes wrong:**
- The signal is built from 6- and 12-month overlapping growth, and returns over horizon h overlap. The residuals are autocorrelated, so naive OLS standard errors are far too small.
- HAC (Newey-West) with a short lag truncation, and about 150 monthly observations (about 90 after 2019), has large size distortion.
- A persistent regressor adds Stambaugh bias.
- Regressing levels, or the index level on price levels, gives the same spurious correlation the legacy claim had (0.77 at two months, rising to 0.94 at three).
- The report cites a practitioner regression with a 3-4% R-squared, so power is very low. A non-significant result is not evidence of no relation.
**Why it happens:** HAC is treated as a checkbox. The sample is small and effective degrees of freedom are fewer (roughly 12 independent 12-month windows).
**Prevention:**
- Use changes, or growth rates at non-overlapping horizons, as the primary specification.
- Set the HAC bandwidth at least h-1 plus the overlap of the signal (and report the sensitivity). Add a block or stationary bootstrap and Hodrick-type standard errors as a cross-check.
- Report confidence intervals and a power or minimum-detectable-effect statement. Never write "no relationship" for an underpowered null.
- Keep `statsmodels` in the research extra only (constraint). Test that the runtime image does not import it.
**Warning signs:** t-statistics above 3 with R-squared below 5%. Results that flip when HAC lags change. Index-level correlation shown without the differenced counterpart.
**Phase:** P2. **[HIGH]**

### C7: Validation target data not in scope for the source work (returns series, licensing)

**What goes wrong:** The protocol needs equity or other return series from 2014 or earlier. FRED's `SP500` is, to my recollection, limited to a rolling ten years of history under the S&P licence. The report records that Stooq now wants a key and Yahoo blocks default Python clients. Phase 0's exit test only covers the index inputs, so the target data are discovered missing in phase 2.
**Prevention:** Add the validation target series (identifier, history length, licence, fixture) to the phase 0 work list and SOURCES.md. Decide the target definition (total return vs price, currency) before P2. Do not let the production service depend on it (research only).
**Warning signs:** Target series shorter than the index history. No licence note for the returns source.
**Phase:** P0 (list it), P2 (use it). **[MEDIUM]** (FRED SP500 limit recalled).

### C8: Rolling-window yardstick artefacts (MAD, window contamination, clipping, double standardisation)

**What goes wrong:**
- MAD collapses toward zero when growth is flat or quantised, so z explodes and then clips at ±3. This is plausible for the BOJ and ON RRP-type series and any series with long flat spells.
- The 2020-23 swing (M2 growth from about +27% year on year down to negative) occupies up to 25-35% of the window for years. The median/MAD yardstick is robust but biased by this fraction, so the index is compressed toward 50 until about 2030.
- Clipping at ±3 on the pillar and again on the composite creates flat-top runs (headline stuck at 99.9 or 0.1) and loses ordering during extremes.
- Re-standardising the composite (Z = robust z of C on the same window) hides the effective weights, which differ from 40/35/25 when the pillars correlate (the report's trigger: pillars 1 and 2 above about 0.8). The current observation is included in its own window unless the convention is fixed.
- Index values for an old month depend on window convention, so changing "window includes t" or not changes every print.
- Trailing-window normalisation with a non-normal growth distribution (fat tails, regime persistence) means MAD x 1.4826 underestimates the standard deviation, so |Z| above 1 occurs more often than 31.7% of the time.
**Prevention:**
- Fix and document in the methodology file: window includes or excludes t, minimum observations, treatment of missing months, MAD constant, clip rule. Golden files pin this.
- In P1 measure: MAD over time per pillar (flag any below a stated floor), share of months clipped, effective weights (variance contribution of each pillar to Z), band occupancy by year, and the 2020 distortion with and without the 2020-22 months.
- Pick, before looking, a MAD floor policy (carry the previous yardstick, or flag degraded), and record it as a methodology choice, not a silent guard in code.
- Compare against a "naive" pure level-percentile variant as the report suggests.
**Warning signs:** Headline stuck at the cap. Pillar MAD declining over time. Sub-score and headline correlation above 0.95 with one pillar. Band frequencies by calendar year far from expected.
**Phase:** P1 (measure and freeze), P3 (golden files). **[HIGH]** for the mechanics; **[MEDIUM]** for how large the effects are (unknown until run).

### C9: Band-frequency expectations that assume normality and independence

**What goes wrong:** The bands (16/31/69/84) imply 16/15/38/15/16 percent occupancy only for iid normal z. A trailing-window yardstick, serially correlated growth, fat tails and clipping give different frequencies, and with 12 years of monthly data (about 150 months, a handful of independent episodes) there is almost no power to say a deviation is "far" from the expected split.
**Prevention:** Define the G2 trigger quantitatively before running: use a block-bootstrap confidence interval around the expected frequencies, rather than an eyeballed "far from". Report occupancy with intervals. Remember that the first ten prints are the least informative.
**Warning signs:** A decision to change band edges made on a single noisy split.
**Phase:** P1 (and G2). **[HIGH]**

### C10: Direction and construction errors in the dollar pillar and FX aggregation

**What goes wrong:**
- FRED quotes differ in direction: `DEXUSEU` and `DEXUSUK` are USD per foreign unit, while `DEXJPUS`, `DEXCHUS`, `DEXCAUS`, `DEXSDUS`, `DEXSZUS` are foreign units per USD. The synthetic index uses EURUSD^-0.576, USDJPY^0.136, GBPUSD^-0.119, USDCAD^0.091, USDSEK^0.042, USDCHF^0.036. Inverting the wrong ones silently produces a plausible-looking but wrong series. The k constants for CNY and JPY must be inverted to USD per unit.
- Sign of x3 = −g(D) (the legacy documents disagreed on the sign). A dollar rise must lower the index.
- H.10 rates are noon buying rates, ICE index is real-time. The 50.14348112 constant is from a secondary source (report).
- Index of monthly-average rates vs monthly average of a daily index differ (geometric versus arithmetic). Fix one.
- Nowcast uses ECB reference rates while official prints use H.10. The basis changes the headline slightly.
- Aggregating at 2025 average FX: China M2 dominates global M2 (about half at 2025 FX), and PBOC plus ECB dominate R. Pillar 2 is effectively a China M2 pillar, and China is the series with unknown seasonality and the least reliable source.
**Prevention:**
- Unit tests with a hand-computed rate vector. Acceptance test: reproduce the transcript's 101.88 and 103.41 within a few tenths, as the report suggests (P0 or P1).
- A directional test: a synthetic +5% dollar move lowers the headline.
- P1 reports the contribution of each region to each aggregate, and the sensitivity of the index to excluding China.
- Document the monthly-averaging convention for the dollar index.
**Warning signs:** The synthetic index not tracking the Fed's broad index in direction. A dollar-up episode (2022) raising the dollar sub-score.
**Phase:** P1 (construction, acceptance test, contribution analysis), P3 (unit tests). **[HIGH]**

### C11: Euro-area composition breaks and mismatched weekday/stock bases in ECB series

**What goes wrong:** The report's ECB keys use the "U2" reference area, which, as I recall, is the changing-composition euro area. Levels jump on each enlargement (Lithuania 2015, Croatia 2023, Bulgaria 2026 recalled in the report, not confirmed). Each jump is a few tenths of a percent, comparable to a noticeable fraction of 6-month growth, and the Eurosystem balance sheet gains the new national central bank's assets. Log growth over the break window shows a one-month step. ECB growth-rate and index series are break-adjusted, levels are not.
**Prevention:** In P0 check whether break-adjusted or fixed-composition variants exist for M2 and for Eurosystem assets; if not, splice by removing the step using the ECB's own break-adjusted index. Record each break date in the methodology. P1 tests for steps at 2015-01, 2023-01 and 2026-01 in the growth series.
**Warning signs:** Visible one-month spikes in ECB-derived growth at January 2015, 2023, 2026.
**Phase:** P0 (discover keys), P1 (confirm effect). **[MEDIUM]**

### C12: Source-specific discontinuities in M2 definitions and seasonality (US reclassification, China, Japan)

**What goes wrong:**
- US M2: the May 2020 reclassification of savings deposits made a one-month level jump. Annual H.6 benchmark revisions rewrite history.
- China M2: unadjusted, with strong seasonal patterns (quarter-end window dressing, January-February cash flows) and Chinese New Year moves between January and February, so fixed-month seasonal adjustment fails and the 12-month leg at January/February is affected. PBOC has also revised definitions and history over time.
- Japan M2: BOJ redefined money stock in 2008 (M2+CD to M2), so a splice may be needed for pre-2008 data (LOW confidence, verify).
- The report mixes unadjusted M2 on purpose; whether the residual seasonality is tolerable is declared a build-time measurement.
**Prevention:** In P1 measure residual seasonality (autocorrelation at lag 12 of the 6-month growth, month-of-year means, with the CNY-shifted months marked). Treat a break as a data property recorded in the methodology; do not smooth silently. If tolerable thresholds are exceeded, that is a G2 item, not a quiet fix.
**Warning signs:** Pillar 2 showing a regular January or June pattern. A March-July 2020 step.
**Phase:** P0 (history, definitions, revision behaviour), P1 (measurement). **[MEDIUM]**

### C13: PBOC scraping fragility (links, row labels, encodings, restatements, reachability)

**What goes wrong:**
- Table URLs are date-stamped and change with each re-upload (the report says so), so hard-coded links break and old links may 404.
- Row-label matching fails on footnote markers (`Total Assets 1)`), non-breaking spaces, indentation, label changes, or the same label appearing in several tables (the Balance Sheet of the Monetary Authority vs the Survey of Depository Corporations).
- Whole-year tables mean the January table has no December of the previous year; fetching only the current year's file loses the 12-month lag base.
- Header dates may be in several formats (`2025.10`, Chinese date characters); encodings may be GBK or UTF-8; blanks and dashes need a defined meaning; units in 100 million yuan.
- Prior-month values are restated in later tables, which must become new vintages, never overwrites.
- Reachability: the build container could reach `www.pbc.gov.cn` (PROJECT.md), but that proves nothing about the deployment host's IP. Chinese government sites may rate-limit or geo-filter, and may need cookies or JavaScript challenges (LOW confidence, verify).
**Prevention:** Parse by normalised label plus a structural assertion (the expected neighbouring labels and the unit text on the page). Fail closed with a clear error when the assertion fails. Fetch the previous year too. Keep the manual-override command, and record manual values as observations with `source=manual` and provenance, never as edits. Store raw bytes and hash. The canary runs from the real host (P5), and P4/G4 smoke-tests the PBOC fetch from the deployment host.
**Warning signs:** A "Total Assets" value that is exactly the same as last month. A label parsed from a different table. A scraper that returns a value when the page structure changed.
**Phase:** P0 (parse a real table, record fixtures, identify China M2 machine source for G1), P3 (connector and override), P5 (canary from real host). **[MEDIUM]**

### C14: FRED v1 vs v2 key handling and key leakage into logs, fixtures, SQLite and alerts

**What goes wrong:** FRED v1 takes `api_key` only as a URL parameter (PROJECT.md observed this); v2 accepts a Bearer header but exposes (so far) the bulk release endpoint, not the v1 vintage queries the design relies on. Consequences:
- `httpx` logs request URLs at INFO level through its logger, so `api_key=` lands in container logs. `HTTPStatusError` and timeout messages include the URL, so the key leaks into tracebacks, failure-alert webhooks and `/v1/freshness` error fields.
- A recording library (vcrpy, respx dumps, a hand-written recorder) writes the full URL and headers into cassettes committed to git.
- A `source_url` column or raw-payload metadata that stores the request URL stores the key.
- The cloud container cannot inject a URL parameter, so phase 0 may be tempted to paste the key into the environment or chat, against the brief.
**Prevention:**
- Strip or redact the key in one place (a central request wrapper) before logging or storing: set the `httpx` and `httpcore` loggers to WARNING, catch and re-raise exceptions with a sanitised message.
- Store a canonical URL without the key for provenance.
- Scrub fixtures with an explicit filter (query parameters `api_key`, headers `Authorization`, cookies) and run a secret scan (a test that greps fixtures and logs for the key pattern, plus a CI secret scanner) before every commit.
- Decide in P0 how the US leg and the vintage backfill are fetched here (v2 bulk, key-free CSV endpoints, or owner-supplied key), and record the choice in DECISIONS.md. Check FRED API and website terms for key-free CSV use before relying on it, and note that the key-free `fredgraph.csv` header has, as I recall, changed names over time (`DATE` to `observation_date`), so parse by position or tolerate both.
- The deployed service takes the key from env or a mounted file (R-O3). Prefer v2 Bearer where it covers the need.
**Warning signs:** `grep -r api_key` hitting any committed file, log or database row. Non-empty key-shaped strings in the `.planning/` tree.
**Phase:** P0 (key path decision, fixture scrubbing from the first recording), P3 (central redaction, tests), P4 (alert payloads). **[HIGH]**

### C15: FRED/ALFRED API mechanics that produce partial or wrong vintage backfills

**What goes wrong:**
- Default real-time window is today only. A full vintage history needs `realtime_start=1776-07-04&realtime_end=9999-12-31`, which returns validity intervals per observation, not a vintage table; there are limits on rows per request (100,000) and on vintage dates per request (about 2,000), so daily series need pagination.
- Looping one request per vintage date for daily series (FX, RRP) needs thousands of calls against the 120 requests/minute limit. H.10 rates are rarely revised, so decide in P0 which series need real vintages at all.
- Missing values come as the string `.`; unparsed they become NaN or text.
- Mirrors lag or are discontinued (the report notes the discontinued monthly ECB sibling), so a fallback activation changes basis and timing silently.
- FRED copyrighted mirror series carry a notice requirement and caching limits (terms unverified in the report).
**Prevention:** Per-series vintage policy in the methodology or SOURCES.md. Backoff and rate limiting with jitter. Treat fallback activation as a recorded event: provenance in the print, degraded flag, overlap check before splicing. Test with a fixture containing `.`.
**Warning signs:** Backfill taking hours. Replayed vintages identical across all dates.
**Phase:** P0 (probe limits, coverage), P3 (backfill implementation). **[MEDIUM]**

### C16: Release-calendar and holiday errors that cause wrong status or false degraded flags

**What goes wrong:**
- Hard-coding "ECB M2 on the 28th" or "first Monday" ignores the publishers' calendars. The report says release dates must come from the calendars and FRED's release-dates endpoint.
- Holiday shifts: US Wednesday holidays, Japan Golden Week and year-end, China Spring Festival and National Day, ECB TARGET holidays.
- Timezone arithmetic for ECB 10:00 CET against Monday 08:25 ET changes by an hour in the weeks the US and EU change clocks on different dates.
- The "Preliminary lands the day the last input arrives" rule needs a polling or catch-up design, not a single fixed fire date, and a rule for when an input arrives but contains only an old month.
- "Flash on the first Monday of M+1" can fall on the 1st or 2nd, before the last Wednesday's H.4.1 is published in odd calendars.
**Prevention:** Calendars are data (recorded in P0 from real releases), and the scheduler polls daily during the release window and decides completeness from data, not date. Tests inject dates around DST and holidays using a frozen clock. Record the expected-vs-actual release date for each run, which feeds the dead-man and freshness views.
**Warning signs:** Preliminary printed with a stale input but no degraded flag. Alerts firing on every holiday.
**Phase:** P0 (observed release days), P3 (polling and completeness logic, frozen-clock tests), P5 (observe real lags). **[MEDIUM]**

### C17: Non-reproducible prints (append-only schema, hashing, floats, `gli verify`)

**What goes wrong:**
- "Observations gain a new row only when a value changes" loses the fact that a fetch checked and found no change. Without a fetch log you cannot say what was known at an as-of time.
- Vintage time is stamped with the service's fetch time. A late catch-up run stamps a vintage later than the source released it, so a replay "as of Monday" differs.
- Prints must link to immutable observation row ids (or content hashes), not to "latest value for series X". If `gli verify` recomputes from the current view, any later revision produces false mismatches (or, worse, a print that silently re-derives).
- Unit conversions applied at read time, or constants in code, rewrite history when changed. Manual overrides done as UPDATE break append-only.
- Hash inputs include fetch timestamps, dict ordering, platform float formatting or `NaN`; the methodology file hash changes with line endings or YAML key order.
- Floats: last-bit differences across numpy and pandas versions, BLAS and x86 vs ARM (the image is multi-arch), so bit-equality checks in `gli verify` fail on the other CPU. Band assignment from a rounded versus unrounded score at exactly 16.0 or 31.0 disagrees between codepaths.
- Code changes that alter output without a methodology version change (a pandas upgrade changing a rolling or interpolation default) are silent methodology edits.
**Prevention:**
- Schema: observations(series, period, value_text, unit_version, known_at, fetch_id, raw_payload_ref, supersedes), fetches(id, source, time, status, payload_hash), prints(…, methodology_version, methodology_hash, inputs_hash, code_version), print_inputs(print_id, observation_id).
- Hash canonical bytes: sorted keys, source-text values (strings), UTC timestamps excluded from the inputs hash, normalised line endings for the methodology file.
- Compare outputs by tolerance (for example relative 1e-9) in `gli verify` and golden tests; compare hashes only for inputs. Compute band from the unrounded score and define the boundary inequality in the methodology.
- Store code version (git SHA and lock hash) in each print. Lock dependencies (R-O4), run golden files in CI on both architectures.
- Golden files must not be generated by the code under test. Use the phase 1 notebook as the oracle, plus a few hand-checked points, otherwise they only prove self-consistency.
**Warning signs:** `gli verify` passing on the same machine but failing on the other architecture. A print that changes after a re-fetch with no new vintage. Golden file diff in the last decimal only.
**Phase:** P3 (schema, verify, hashing, golden files), P1 (oracle and fixtures for goldens). **[HIGH]**

### C18: Pandas and numeric implementation traps in the formula

**What goes wrong:**
- `shift(6)` shifts rows, not months. A missing month silently misaligns the 6- and 12-month growth. Reindex to a complete monthly `PeriodIndex` first.
- `resample('M')` is deprecated in favour of `'ME'` in pandas 2.2 and later, and month-start versus month-end indices mismatch on join.
- The old `Series.mad()` is mean absolute deviation about the mean, and was removed in pandas 2.0. `scipy.stats.median_abs_deviation` has `scale=1.0` by default. Implementing "MAD x 1.4826" by hand is correct, but using the wrong function gives a different yardstick. **scipy is not in the allowed runtime dependencies**, so Phi must come from `math.erf` (0.5·(1+erf(x/√2))).
- Interpolating a missing month fabricates data. Rolling `min_periods` below 120 silently uses a short window.
- pandas 3.x changed defaults (copy-on-write, string dtype); a lock file protects, an unpinned upgrade does not.
- Log growth requires positive levels; F can go non-positive if a unit error occurs (see C1).
**Prevention:** One tested function per step with golden vectors, including a case with a missing month, a window shorter than 120 and a constant series. Strict rule: no interpolation; missing inputs produce a degraded flag. Pin pandas and numpy via the lock.
**Warning signs:** First official print appearing before the window is full. Differences between notebook and service of order 1e-3 rather than 1e-12.
**Phase:** P1 (notebook oracle), P3 (implementation and tests). **[HIGH]**

### C19: Nowcast and Flash design traps

**What goes wrong:**
- Carrying a stale series at its last three-month average growth compounds error; the "share of weight on fresh data" can be misread as accuracy.
- Trailing 28-day averages versus calendar-month averages in the history: the growth lags (182 or 365 days vs 6 or 12 calendar months) are not the same, so Nowcast differs systematically from the Preliminary around month boundaries and tax dates.
- Yardstick frozen at the last official month means the Nowcast and the last official print can show a step when the window rolls.
- Nowcast uses ECB reference rates but the official print uses H.10 (report), which is a deliberate difference but must be in the degraded or provenance data.
- Users read the Nowcast as an index value; the report's honesty rule (non-official, never labelled Preliminary) must hold in every interface.
**Prevention:** In P1, back-test the Nowcast and Flash against the later official value and publish the error distribution, which P5 then compares with real Preliminary-to-Final revisions. Every response carries status, degraded flag and fresh-weight share.
**Phase:** P1 (error distribution), P3 (rules), P5 (observed revisions). **[MEDIUM]**

### C20: SQLite WAL on container volumes, backups, readers and the version gate

**What goes wrong:**
- WAL needs shared memory (`-shm`) on a local filesystem. It is unsafe on network filesystems and unreliable on some desktop bind mounts (macOS and Windows virtualised shares). A host process reading the DB while the container writes through a VM boundary is not supported.
- A long-lived reader (a notebook cursor, a CLI left open) stops checkpoints, so the WAL file grows without bound.
- Copying the `.db` file alone while the WAL holds recent writes gives a stale or inconsistent backup. Use the backup API, `VACUUM INTO` or `sqlite3 .backup`.
- The report says the WAL-reset corruption bug is fixed from SQLite 3.51.3 (I recall backports to some older branches, LOW confidence; verify against sqlite.org). The requirement is "system SQLite at least 3.51.3" (R-O4). Debian bookworm ships 3.40.x and trixie 3.46.x (MEDIUM), so the usual `python:3.13-slim` images fail the requirement. Distro security patches may backport a fix without bumping the version number, so the version check can false-negative.
- The bug involves multiple connections or processes writing and checkpointing; `gli serve` plus a cron `gli run` is exactly that pattern.
**Prevention:**
- At start-up and in CI assert `sqlite3.sqlite_version_info`, and refuse to run (or alert) below the gate. Decide the source of a new SQLite in P3 (a python build that bundles a recent SQLite, a source build in the image, or a documented backport exception recorded in DECISIONS.md).
- Single writer discipline: in-process lock plus a cross-process lock (see C21). Short transactions, `busy_timeout`, `BEGIN IMMEDIATE` for writes.
- Document that readers must be in the same host kernel as the writer; give readers the HTTP interface instead of the file when remote.
- A scheduled `.backup` plus a restore test (`gli verify` on the restored file).
**Phase:** P3 (schema, locks, backup, version gate), P4 (image, volume, multi-arch). **[HIGH]** for the mechanics; **[MEDIUM]** for distro versions.

### C21: Idempotency, locks and scheduling (DST, double triggers, silent death)

**What goes wrong:**
- "Monday 08:25 ET" implemented as a fixed UTC cron drifts by an hour across US DST. Containers default to UTC. Use an IANA zone (`America/New_York`) in the scheduler. The Monday time is not inside the US DST transition hour (Sunday 02:00), but the UTC approach is still wrong half the year.
- An in-process scheduler and a host cron or OpenClaw automation both calling `gli run` can run concurrently. A lock file that merely exists goes stale after a crash. Use an OS advisory lock (`flock`, released on process death) or a database lock with a heartbeat, and make it cross-process.
- A print is keyed on (period, kind, inputs hash). Two triggers racing before the unique constraint exists produce duplicates, so enforce uniqueness in the schema.
- Catch-up on boot after downtime can publish several Nowcasts for missed Mondays; decide whether missed Nowcasts are skipped or back-filled (a Nowcast for a past Monday is not a Nowcast).
- Silent unattended failure: the scheduler thread dies, or connectors return HTTP 200 with the same stale data. "Request succeeded" is not freshness. A dead-man alert emitted by the dead process itself never arrives.
**Prevention:** Zone-aware scheduling with tests on a frozen clock across both DST changes. Cross-process lock and unique constraints. Freshness defined as "latest observation date versus expected by calendar", not "HTTP 200". An out-of-process heartbeat (a host cron or an OpenClaw automation calling `/v1/freshness` and alerting on staleness), since R-O2 cannot be satisfied from inside the process alone. A container healthcheck on the scheduler loop, not only on HTTP.
**Warning signs:** Two prints with different `computed_at` and the same inputs hash. No alert during a long outage test.
**Phase:** P3 (lock, idempotency, scheduler), P4 (healthcheck, external heartbeat, webhook), P5 (observed). **[HIGH]**

### C22: Recorded HTTP fixtures that go stale, hide failure or contain secrets

**What goes wrong:** Offline tests pass forever on frozen responses, so a changed source format or retired series is not noticed. Fixtures contain keys (C14). Large vintage and PBOC fixtures bloat the repo. Redistribution terms for copyrighted mirror data and PBOC files in a repo have not been cleared (the repo is private).
**Prevention:** Fixture files carry source, retrieval date and scrubbed-key assertion, and a test fails if the fixture's key pattern appears. The opt-in canary (R-Q1) runs weekly from the real host in P5 and compares shape (units, last-observation date, label set), not values. Keep a fixture manifest and refresh policy. Fixtures should include failure shapes (empty body, HTML error page with 200, `.` values, truncated CSV, 404 for no data from the ECB, rate limit 429).
**Phase:** P0 (record and scrub), P3 (harness), P5 (canary). **[HIGH]**

### C23: MCP SDK and interface pitfalls (SDK churn, transports, Host validation, stdout)

**What goes wrong:**
- The official `mcp` SDK had a breaking v2 (the report). Unpinned installs or documentation drift break `gli_*` tools. Isolation in one module (D10) is right; the pitfall is not pinning and not smoke-testing.
- stdio transport: any `print` or default log handler on stdout corrupts the protocol stream. `gli mcp` shares imports with the service, so log to stderr only.
- Streamable HTTP mounted inside FastAPI needs its session manager started in the app lifespan, or requests fail at runtime (known behaviour of the v1 SDK; MEDIUM).
- The SDK's transport security (DNS-rebinding protection) validates the Host header. Behind Tailscale Serve the Host is the tailnet name, not localhost, so requests can be rejected (421 or 403) unless allowed hosts are configured (MEDIUM; verify against the pinned version).
- Container "binds to localhost" (D11) must be 0.0.0.0 inside the container with the published port limited to `127.0.0.1` on the host. Binding 127.0.0.1 inside the container makes the port unreachable from the host and from Tailscale Serve.
- OpenAPI and MCP schemas generated from the same models can still diverge in naming or defaults (the same JSON across REST, MCP and CLI); the standing disclaimer line must appear in all three.
- Compare the static bearer token with `hmac.compare_digest`; never log it.
**Prevention:** Pin the SDK exactly; a contract test per operation across the three surfaces on the same fixture store; the MCP smoke test on both transports through the real Tailscale hostname (P4 exit test).
**Phase:** P4. **[MEDIUM]**

### C24: Mis-stated claims in the output (disclaimer, naming, legacy comparability)

**What goes wrong:** Responses imply forecasting or comparability with the legacy 62.8/40.0 values; the dollar pillar is called "DXY" or "USDX" in a column name, docstring, log line, chart label or test name (D8); "Preliminary" applied to an estimate; D12 line dropped on one interface or in the chart SVG; a null result worded as "no relation".
**Prevention:** A test that greps the code, docs, generated schemas and rendered chart for forbidden strings; a shared response model that always includes the disclaimer; wording for D12 fixed only at G3 from reported intervals and power (C6).
**Phase:** P3 (models and grep test), P4 (chart/SVG), P2 (wording). **[HIGH]**

### C25: Terms-of-use and redistribution assumptions

**What goes wrong:** FRED API terms (notice, caching, copyrighted mirrors), ECB reuse terms, BOJ credit-and-notify, PBOC site terms and ICE's claim over the dollar index formulation are all listed as unverified in the report. A webhook or chart page that republishes data could breach terms. Storing raw payloads of copyrighted FRED mirror series may be restricted.
**Prevention:** Read and record the terms in P0 (the brief's stop-and-ask gate applies if a term forbids the use). Keep the service private (out of scope: public publication). Keep raw payloads in the volume, not in git, except scrubbed small fixtures.
**Phase:** P0 (G1 item), P4 (webhook and chart content). **[MEDIUM]**

---

## Technical Debt Patterns

| Shortcut | Immediate Benefit | Long-term Cost | When Acceptable |
|----------|-------------------|----------------|-----------------|
| Hard-code unit factors in connector code | Fast to write | Silent history rewrite when changed; vintages straddling a unit switch break replay | Never; store per-series unit versions in metadata |
| Overwrite observations on re-fetch | Simple schema | Destroys vintages, non-reproducible prints | Never (D9) |
| Interpolate a missing PBOC or M2 month | Keeps the window full | Invented data in a published index | Never; flag degraded or carry with a flag |
| Golden files generated by the service itself | Quick green tests | Proves only self-consistency | Never; use the P1 notebook as the oracle |
| Notebook and service use separate normalisation code | Faster notebook | Divergent formulas and look-ahead differences | Only in P1; P3 must reproduce the notebook to tolerance |
| Fixed-UTC cron for "Monday 08:25 ET" | No timezone library | One hour off half the year | Never |
| Fetch fallback series silently when primary fails | Fewer outages | Basis/timing change unseen in prints | Only with provenance recorded and degraded flag |
| Skip BOJ/PBOC vintage capture at first fetch | Less storage | Can never reconstruct what was known | Never |
| Keep `statsmodels` or scipy in runtime | Convenience | Violates dependency constraint, bigger image | Never; use `math.erf` and the research extra |
| Plain `print`/default logging in shared code | Easy debugging | Breaks stdio MCP and may leak URLs | Never in `gli mcp`, route to stderr |

## Integration Gotchas

| Integration | Common Mistake | Correct Approach |
|-------------|----------------|------------------|
| FRED v1 | Key in URL logged by `httpx`; assuming header auth works | Central wrapper that redacts; key from env or file; decide v2 vs v1 in P0 |
| FRED v2 | Assuming it covers vintage queries | Verify endpoint coverage in P0 before designing around it |
| ALFRED | Per-vintage-date loop; today-only default window; `.` values | Full real-time window with pagination; per-series vintage policy; parse `.` |
| ECB Data Portal | Treating HTTP 404 as failure when no new data; changing-composition keys; parsing period strings by assumption | Define "no new data" handling; check break-adjusted variants; tolerant period parser; use revision/history options only after testing them |
| BOJ API | Assuming codes from the report; ignoring request size and pagination limits; heavy polling | Discover codes by metadata in P0; paginate; poll gently; record the exact basis (average vs end of month) |
| PBOC | Fixed link; label match on raw text; single-year fetch | Link discovery from index page; normalised label plus structural assertions; fetch prior year; manual override as an observation |
| FRED mirrors of foreign data | Using them as primary or switching silently | Fallback only, recorded, degraded flag, overlap check |
| Treasury fiscal data fallback | Different TGA definition (includes tax-and-loan balances) | Document the definition difference before using it as a fallback |
| MCP SDK | Unpinned, stdout logging, Host-header rejection, lifespan not started | Pin; stderr logging; configure allowed hosts; run session manager in lifespan |
| Tailscale Serve | Binding 127.0.0.1 inside the container; relying on identity headers for tagged nodes | Publish port on host loopback; ACLs plus bearer token on `gli_run` |

## Performance Traps

Scale is tiny (about 12 series, about 250 months). The traps are about quotas and recomputation, not load.

| Trap | Symptoms | Prevention | When It Breaks |
|------|----------|------------|----------------|
| Per-vintage-date requests for daily series | Backfill takes hours, 429 responses | Real-time window request with pagination; decide which series need vintages | Backfill of daily FX or RRP |
| Recomputing all history on every request or run | Slow `/v1/history` | Compute only changed periods; cache by inputs hash | A few hundred prints x methodology versions |
| `gli verify` loading all raw payloads | Memory spikes on small hosts | Verify from stored observations, stream raw payloads | Many months of PBOC and ALFRED payloads |
| Unbounded WAL growth with a long reader | Disk usage grows | Short read transactions; checkpoint policy | Any notebook left connected |
| Multi-arch build under emulation | Very slow CI | Build natively per arch or use cached layers | Phase 4 |

## Security Mistakes

| Mistake | Risk | Prevention |
|---------|------|------------|
| FRED key in URL appearing in logs, tracebacks, alerts, cassettes, SQLite `source_url` (HIGH) | Key leak, quota theft | Central redaction, secret-scan test, canonical URL storage |
| Webhook URL (often itself a secret) logged or placed in repo | Alert-channel hijack | Secret from env or mounted file, mask in logs |
| Treating fetched text (PBOC pages, API error bodies) as instructions or interpolating it into alerts unescaped | Prompt injection to an MCP agent that reads `explain` or `status` text | Return structured fields only; sanitise and truncate upstream text; label as data |
| Static bearer token compared with `==`, logged or passed in a query string | Token leak or timing leak | `hmac.compare_digest`, header only, never log |
| Tailscale Serve assumed to authenticate every caller (identity headers absent for tagged devices, per the report) | Any tailnet peer can trigger runs | ACLs plus bearer token on `POST /v1/runs` and `gli_run` |
| Secret baked into the image layers (build args) | Leak via the image | Runtime env or mounted file only (R-O3) |
| Unauthenticated `gli_recompute` as an expensive endpoint | Resource abuse | Cap inputs, rate limit, never store |

## UX Pitfalls

| Pitfall | User Impact | Better Approach |
|---------|-------------|-----------------|
| A Nowcast or Flash read as an official value | Decisions on an estimate | Status, degraded flag and fresh-weight share in every response and chart; dotted provisional point |
| Hiding which input is carried or stale | Cannot judge a degraded print | R-I4: name the inputs; show age in the freshness table |
| Error "no print yet for this period" shown as a fault (or the reverse) | Alert fatigue or silent gaps | Distinct error classes, as the report requires |
| Headline stuck at cap or floor | Loses information at extremes | Show the pillar z-values and the clip flag |
| Weight variants disagree but no flag | False confidence in the band | "weight-sensitive" flag when the three variants fall in different bands |
| Regime change on a single print | Whipsaw | Two consecutive official prints rule (D6), implemented in the stored status |
| Expecting legacy-like values (62.8) | Confusion when 2025-26 prints Neutral | Explain in README and responses that legacy values are retired |

## "Looks Done But Isn't" Checklist

- [ ] **Connector:** often missing unit assertion and jump check, not only a level band; verify with a x1000 fixture that is quarantined.
- [ ] **Monthly aggregation:** often missing minimum observations and partial-month flag; verify with a 4-Wednesday and a 5-Wednesday month and a Wednesday-holiday case.
- [ ] **Vintage store:** often missing a fetch log and stable as-of semantics; verify that replaying "as of date D" after a later revision reproduces the stored print exactly.
- [ ] **`gli verify`:** often recomputes from the current view; verify by revising a source value then running verify on an old print.
- [ ] **Golden files:** often produced by the code under test; verify the oracle is the P1 notebook and a hand-checked point exists.
- [ ] **Dollar pillar:** often direction-inverted for some currencies; verify against the transcript's 101.88 and 103.41 and a +5% dollar move.
- [ ] **ALFRED backfill:** often covers only the current vintage; verify that distinct vintages exist for M2NS and that the earliest vintage date per series is recorded.
- [ ] **PBOC connector:** often tested on one table; verify with a re-upload at a new URL, a footnoted label, and a January file without the prior December.
- [ ] **SQLite:** often assumed version-safe; verify `sqlite_version` inside the final image, a backup restore, and WAL size under a held reader.
- [ ] **Scheduler:** often tested only at the happy time; verify with a frozen clock across both DST changes, a missed Monday, and two simultaneous `gli run` processes.
- [ ] **Dead-man alert:** often implemented inside the process; verify by killing the process and seeing the alert arrive.
- [ ] **Fixtures:** often contain keys or go stale; verify the secret scan passes and the canary has run from the deployment host.
- [ ] **MCP:** often tested on one transport or via localhost only; verify stdio and Streamable HTTP through the Tailscale hostname.
- [ ] **Disclaimer and naming:** often missing on the chart or SVG; verify the grep test for "DXY" and "USDX" and the presence of the D12 line in all three interfaces and the SVG.
- [ ] **Validation write-up:** often reports only significant lags; verify all lags 0-6 and all nulls are present, with the family size and the information-set definition (C4).

## Recovery Strategies

| Pitfall | Recovery Cost | Recovery Steps |
|---------|---------------|----------------|
| Unit error discovered after publication (C1) | MEDIUM | Quarantine the bad observation as a new row (superseding), add the unit version, recompute affected prints under a new print revision, record in DECISIONS.md; prints stay immutable, new ones supersede |
| Methodology or code drift detected by `gli verify` (C17) | MEDIUM | Identify code version per print, restore the locked environment, replay; if the formula changed, publish a new methodology version with full history and overlap |
| Key leaked in logs or fixtures (C14) | HIGH | Rotate the FRED key immediately, purge logs, rewrite fixture history (the repo is private and small), add the secret scan to CI |
| PBOC page change breaks parsing (C13) | LOW | Manual-override command with provenance, mark prints degraded, fix the parser against the saved raw bytes |
| WAL corruption or stale backup (C20) | HIGH | Restore from the latest `.backup`, re-fetch with ALFRED backfill for US vintages; non-US vintages before the loss are not recoverable except from retained raw payloads, so keep them |
| Wrong band thresholds or window convention found after G2 (C8, C9) | HIGH | New methodology version, full recompute, twelve-month overlap per the report; only before the first official print is a quiet edit allowed |
| Scheduler silently dead (C21) | LOW | Catch-up on boot, run `gli run`, review the missed Monday policy |
| Validation protocol contaminated (C5) | HIGH | Cannot be undone; re-register a new protocol with a held-out period not seen before, and state the contamination |

## Pitfall-to-Phase Mapping

| Pitfall | Prevention Phase | Verification |
|---------|------------------|--------------|
| C1 Unit and scale errors | P0 record, P3 enforce | x1000 fixture quarantined; units in SOURCES.md |
| C2 Mixed time bases | P0 confirm, P1 sensitivity, P3 aggregation | Month-count tests; sensitivity table |
| C3 Look-ahead and vintage claims | P0 coverage, P1/P2 labels, P3 replay | As-of replay test; every back-test output carries the vintage statement |
| C4 Publication lag in validation | P2 | Pre-registration text defines information set |
| C5 Parameter leakage | P1 discipline, P2 protocol | No returns data in P1 notebook; frozen file hash before P2 |
| C6 Overlap, HAC, spurious levels | P2 | HAC bandwidth and bootstrap sensitivity table; power statement |
| C7 Target data availability | P0 list, P2 use | Returns series in SOURCES.md with licence and length |
| C8 Yardstick artefacts | P1 measure, P3 golden | MAD, clip share, effective weights reported at G2 |
| C9 Band-frequency expectations | P1 (G2) | Bootstrap intervals for occupancy |
| C10 Dollar pillar and FX | P1 construct, P3 tests | 101.88 and 103.41 reproduced; sign test |
| C11 Euro-area breaks | P0 keys, P1 test | Growth step check at 2015, 2023, 2026 |
| C12 M2 definitions and seasonality | P0 history, P1 measure | Seasonality table; break list |
| C13 PBOC scraping | P0 parse, P3 connector, P5 canary | Fixture suite incl. re-upload and label drift; canary from real host |
| C14 FRED key handling and leaks | P0 decide, P3 redact | Secret scan finds nothing in repo, logs, DB |
| C15 ALFRED mechanics | P0 probe, P3 backfill | Backfill produces multiple vintages within rate limit |
| C16 Calendars and holidays | P0 observe, P3 logic, P5 confirm | Frozen-clock tests; observed release days |
| C17 Non-reproducible prints | P3 (oracle from P1) | `gli verify` on both architectures; replayed vintage reproduces a print |
| C18 Pandas and numeric traps | P1 oracle, P3 tests | Golden vectors for gaps, short windows, constants |
| C19 Nowcast and Flash design | P1 error, P3 rules, P5 observe | Error distribution published; three Preliminary-to-Final revisions logged |
| C20 SQLite WAL and version | P3 gate, P4 image | `sqlite_version` assert in image; backup-restore test |
| C21 Idempotency, scheduling, silent failure | P3, P4, P5 | Dual-trigger test; kill-process alert test |
| C22 Fixtures | P0, P3, P5 | Secret-scan test; canary green weekly |
| C23 MCP and interfaces | P4 | MCP smoke test on both transports via Tailscale hostname |
| C24 Claims and naming | P2 wording, P3 models, P4 SVG | Grep test; disclaimer present in all interfaces |
| C25 Terms of use | P0 (G1) | Recorded in SOURCES.md; gate raised if terms forbid use |

### Items that most need phase-specific research (flags for the roadmap)

- **P0:** FRED v1 vs v2 vintage route; ALFRED vintage coverage; unit and basis of every series; ECB break-adjusted keys; BOJ series codes and basis; PBOC label and link behaviour including reachability from the deployment host; returns-series source; terms of use.
- **P1:** MAD and clip diagnostics, effective weights, China dominance, seasonality, enlargement steps, nowcast error distribution, bootstrap intervals for band frequencies.
- **P2:** Pre-registration of information set, family size and correction, HAC/bootstrap design, power.
- **P3:** Source of SQLite at least 3.51.3 in the image, schema semantics for as-of replay, cross-architecture float tolerance.
- **P4:** MCP Host validation and lifespan behaviour on the pinned SDK version, container bind and Tailscale Serve.

## Sources

- `/home/user/glisy/docs/GLI-design-report.md` (units, series table, calendar, WAL note, TGA unit switch, FRED/ECB/BOJ/PBOC notes, validation protocol): HIGH for what the project states; the report's own external claims are unverified in this pass.
- `/home/user/glisy/BUILD_BRIEF.md` and `/home/user/glisy/.planning/PROJECT.md` (locked decisions, requirements R-D1 to R-Q2, FRED v1/v2 observation of 2026-11-16, dependency constraints): HIGH.
- Researcher domain knowledge, not verified by fetch in this pass: FRED API real-time-period and row-limit behaviour, `.` missing-value marker, `httpx` INFO logging of request URLs, pandas `mad` and `resample` changes, SQLite WAL constraints and checkpoint starvation, Debian SQLite package versions, MCP SDK Host-header validation and lifespan requirements, FRED `SP500` ten-year limit, M2 reclassification in May 2020, BOJ money-stock redefinition in 2008. Confidence MEDIUM unless tagged otherwise; confirm each in the named phase before relying on it.

---
*Pitfalls research for: composite macro liquidity index data service (GLI)*
*Researched: 2026-11-16*
