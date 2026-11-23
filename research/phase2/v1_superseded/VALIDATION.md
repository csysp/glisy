# Validation of GLI v1.0 against returns (brief phase 2)

Status: results for the owner, awaiting gate G3. Every number below is the current vintage of the data, read from an executed notebook's results file or from the pre-registered protocol; the marker after a number names the notebook cell or file it came from. Until the owner decides at G3, the standing line applies to every response and nothing in this document is adopted.

## Summary for the owner

**What was tested.** The frozen index (GLI v1.0, headline score only; its dollar pillar is the synthetic dollar index) was compared with later market returns.

- The index has 153<!-- cell:01_panel/c02 --> official prints, 2014-01<!-- cell:01_panel/c02 --> to 2026-09<!-- cell:01_panel/c02 -->.
- The returns are monthly, 2013-12<!-- cell:01_panel/c02 --> to 2026-09<!-- cell:01_panel/c02 --> (154<!-- cell:01_panel/c02 --> months): six regional equity markets from the Kenneth R. French Data Library, and Bitcoin. French US is a stand-in for the S&P 500, not the S&P 500.
- The question was whether the index level, or its 1-, 3- or 6-month change, is associated with the returns of the following 1, 3, 6 or 12 months by more than chance would produce, once the correction for making many comparisons is applied.
- The method was fixed and hashed before any return was compared with the index (protocol digest 3a69019e4afe02d1231d4dd709d48481351ee70a9b18ecfcca0a4e8243b6d1be<!-- file:research/phase2/protocol.toml.sha256 -->).

**The answer.** The pre-registered tests did not find the index level or its changes to be associated with later returns beyond chance after correction.

- Primary family (the index level against 28<!-- cell:02_primary/c05 --> return measures, starting in the month after each print's Preliminary date): cells significant at the family level, 0<!-- cell:02_primary/c03 --> in sample.
- The same family out of sample from 2019: 0<!-- cell:02_primary/c04 -->; on the full sample: 0<!-- cell:02_primary/c05 -->.
- Secondary family S1 (84<!-- cell:03_secondary/c03 --> cells, the index changes at lag 0), added over the three samples: 0<!-- cell:03_secondary/c04 --><!-- cell:03_secondary/c03 -->.
- Secondary family S2 (672<!-- cell:03_secondary/c07 --> cells, every predictor at lags 1 to 6), added over the three samples: 0<!-- cell:03_secondary/c05 --><!-- cell:03_secondary/c06 --><!-- cell:03_secondary/c07 -->.
- The evidence bar for changing the disclaimer wording is therefore **not met<!-- cell:02_primary/c08 -->**.

**What this does not show.** Most cells are too weak a test to tell. The return windows overlap, and the history is short.

- In sample there are between 47<!-- cell:02_primary/c03 --> and 58<!-- cell:02_primary/c03 --> prints per primary cell; out of sample, between 80<!-- cell:02_primary/c04 --> and 91<!-- cell:02_primary/c04 -->.
- The smallest correlation the primary family could reliably detect (with 80%<!-- file:research/phase2/protocol.toml --> probability) was between 0.40<!-- cell:02_primary/c03 --> and 0.90<!-- cell:02_primary/c03 --> in sample.
- Out of sample it was between 0.30<!-- cell:02_primary/c04 --> and 0.95<!-- cell:02_primary/c04 -->. That is the minimum detectable correlation (MDC).

A cell labelled "not determined" says the data cannot tell. A cell labelled "effects at or above X excluded" says only that associations of that size or larger are unlikely, and X is often large. Neither label is evidence that the index and returns are unrelated, and this document does not claim that. It claims only that this much data, tested this strictly, did not show an association.

**The wording.** Because the evidence bar is not met, the pre-registered rule leaves the proposed disclaimer wording equal to the standing sentence: "The index has not been shown to forecast returns.<!-- file:research/phase2/disclaimer.toml -->" The sentence in force is "The index has not been shown to forecast returns.<!-- file:research/phase2/disclaimer.toml -->" and stays so until the owner decides at G3.

**Open items.** Several items are open, for the owner, and are listed undecided under "Owner decisions needed at G3": a Bitcoin data cross-check outside its pre-registered tolerance, source licence wording that could not be verified, and choices recorded in the protocol.

## What was pre-registered

Everything in this section was written into a protocol file and hashed before any return was compared with the index. The protocol digest is 3a69019e4afe02d1231d4dd709d48481351ee70a9b18ecfcca0a4e8243b6d1be<!-- file:research/phase2/protocol.toml.sha256 -->, the methodology file it ran on has digest 829b56937576071afc713c6fc68f87c470485a2ae78c8269cf56d068f3800f8c<!-- file:methodology/gli-v1.0.toml.sha256 -->, and the frozen return data have digest 011ea1ecd4f3d951b068ebc981c5aa7d91938cad553812fd479fd30b348ffe19<!-- file:research/phase2/inputs/returns_freeze.json -->. The order of the commits is tested from git history.

Terms, in one line each:

- **Family-wise correction.** When many cells are tested some look significant by chance; the correction raises the bar so that the chance of any false finding inside a family stays at that family's alpha.
- **In sample and out of sample.** In sample is the earlier part of the history (prints up to 2018-12<!-- file:research/phase2/protocol.toml -->, purged so that no return window reaches into the later part). Out of sample from 2019 (2019-01<!-- file:research/phase2/protocol.toml --> on) is the later part; nothing was chosen on it.
- **Minimum detectable correlation (MDC).** The smallest true correlation a test would pick up with 80%<!-- file:research/phase2/protocol.toml --> probability. A cell whose MDC is large can only detect a very strong association.
- **Not determined.** Not significant, and the data cannot rule out effects as large as the MDC.
- **Effects at or above X excluded.** Not significant, and the whole 95 percent interval of the correlation lies inside plus or minus X, the MDC.
- **Current vintage.** Every value is the history as published on the download date, not as it stood in real time.

### The design

- **Index series.** The headline score only (every official print; N is reported per cell and never typed here<!-- file:research/phase2/protocol.toml -->).
- **Targets.** Seven return series. French US is a stand-in for the S&P 500, not the S&P 500 (D-03).

French US is a stand-in for the S&P 500, not the S&P 500.
| Target | Source | Stand-in for the S&P 500 | Protocol note |
|---|---|---|---|
| French US (stand-in) | Kenneth R. French Data Library, value-weighted market, US dollars | yes | D-03: no licence-clear S&P 500 source exists; this series stands in for the US equity target and is never called the S&P 500 |
| French Developed | Kenneth R. French Data Library, value-weighted market, US dollars | no | the library page names no data vendor for the regional files |
| French Europe | Kenneth R. French Data Library, value-weighted market, US dollars | no | regional files overlap in membership with Developed; reported separately, never as independent evidence of each other |
| French Japan | Kenneth R. French Data Library, value-weighted market, US dollars | no | regional files overlap in membership with Developed; reported separately, never as independent evidence of each other |
| French Asia Pacific ex Japan | Kenneth R. French Data Library, value-weighted market, US dollars | no | regional files overlap in membership with Developed; reported separately, never as independent evidence of each other |
| French North America | Kenneth R. French Data Library, value-weighted market, US dollars | no | nearly collinear with French US; never presented as independent evidence |
| Bitcoin | Coin Metrics Community API, asset btc, metric PriceUSD, daily | no | D-18: PriceUSD, because ReferenceRateUSD has only about a week of community history; the time-stamp convention is recorded under [construction] |

<!-- file:research/phase2/protocol.toml --> <!-- cell:01_panel/c02 -->

- **Predictors.** The level is the "score of official print M<!-- file:research/phase2/protocol.toml -->"; a change is "dK = score(M) - score(M-K), both official prints; missing when M-K precedes the first print<!-- file:research/phase2/protocol.toml -->".
- **Horizons and lags.** Horizons in months: 1, 3, 6, 12<!-- file:research/phase2/protocol.toml -->. Lags in months: 0, 1, 2, 3, 4, 5, 6<!-- file:research/phase2/protocol.toml -->. The target is the forward return, defined in the protocol as the "sum of monthly log returns over the window<!-- file:research/phase2/protocol.toml -->".
- **Families.** The primary family is the only confirmatory one. The two secondary families have their own corrections and cannot justify weaker wording alone (D-16). The companion, as the protocol words it: "the 28 level cells at lag 1 (members of S2) are shown next to P<!-- file:research/phase2/protocol.toml -->".

| Family | Predictors | Lags | Cells | Family alpha | Role |
|---|---|---|---|---|---|
| P | level | 0 | 28 | 0.040 | confirmatory (D-16) |
| S1 | d1, d3, d6 | 0 | 84 | 0.008 | secondary; cannot justify weaker wording alone (D-16) |
| S2 | level, d1, d3, d6 | 1, 2, 3, 4, 5, 6 | 672 | 0.002 | secondary; cannot justify weaker wording alone (D-16) |

<!-- file:research/phase2/protocol.toml -->

- **The test.** In the protocol's words: "null-imposed circular moving-block resampling of the monthly return panel, all seven targets with the same block indices, predictor path held fixed (inference.null_r)<!-- file:research/phase2/protocol.toml -->".
- **Adjusted p.** "Westfall-Young step-down max-T within each family (inference.stepdown_maxt); a cell is significant at its family's alpha when its adjusted p is at most that alpha<!-- file:research/phase2/protocol.toml -->".
- **Resampling.** 20000<!-- file:research/phase2/protocol.toml --> resamples, blocks of 6<!-- file:research/phase2/protocol.toml --> months, fixed seed 20261118<!-- file:research/phase2/protocol.toml -->.
- **Intervals.** Hodrick: "Hodrick 1992 1B as implemented in inference.hodrick_1b; 95 percent interval on the long-horizon slope, rescaled to r<!-- file:research/phase2/protocol.toml -->". Newey-West: "OLS with HAC, Bartlett kernel, maxlags max(h, d) where d is 0 for the level and the change length for a change, small-sample correction (inference.newey_west); labelled 'known to over-reject; shown for comparison', next to the design-simulation sizes in design_sims.json (section size)<!-- file:research/phase2/protocol.toml -->".
- **Labels.** "as power_rules.label_cell with the family-level minimum detectable correlation and the Hodrick 1B interval on r: significant at the family level when the adjusted p is at most the family alpha; effects at or above the minimum detectable correlation excluded when the minimum detectable correlation exists and the whole 95 percent interval lies strictly inside plus or minus it; otherwise not determined<!-- file:research/phase2/protocol.toml -->"
- **Splits.** In sample: "purged: prints whose whole window ends on or before is_end<!-- file:research/phase2/protocol.toml -->". Embargo: "prints before oos_start whose window ends after is_end are in neither sample (alignment.split_purged)<!-- file:research/phase2/protocol.toml -->". Out of sample: "prints with reference month oos_start or later whose window ends on or before E<!-- file:research/phase2/protocol.toml -->". Full: "every print whose window ends on or before E<!-- file:research/phase2/protocol.toml -->".
- **Order of work.** "every commit that touches protocol.toml is a strict ancestor of the first commit that adds any path under research/phase2/inputs, research/phase2/validate, research/phase2/notebooks, research/phase2/results or docs/VALIDATION.md; the freeze manifest is in turn a strict ancestor of the first commit that adds any path under validate, notebooks, results or docs/VALIDATION.md; every results file carries the protocol digest and the SHA-256 of the freeze manifest; the first code cell of every notebook prints the protocol digest<!-- file:research/phase2/protocol.toml -->"

## Data and information set

All values are current vintage: the files as published on the download date. A re-download could differ slightly and would be a new freeze.

- **Download date.** 2026-11-19<!-- cell:01_panel/c02 -->, between 2026-11-19T01:28:06Z<!-- cell:01_panel/c06 --> and 2026-11-19T01:32:52Z<!-- cell:01_panel/c06 -->.
- **Series files.** 7<!-- cell:01_panel/c06 --> files, 154<!-- cell:01_panel/c06 --> months each, from 2013-12<!-- cell:01_panel/c06 -->.
- **End month.** E = the last month present in all seven target series at download; no later month is used<!-- cell:01_panel/c06 -->; that month is 2026-09<!-- cell:01_panel/c02 -->.
- **French files.** "R = (Mkt-RF + RF) / 100 from the same file's two columns; monthly log return ln(1 + R); a missing-value sentinel or a gap raises<!-- file:research/phase2/protocol.toml -->".
- **Bitcoin.** "P_m = the PriceUSD value stamped on the last calendar day of month m; r_m = ln(P_m / P_{m-1}); a missing month-end value raises. Coin Metrics defines the daily value as: 'The fixed closing price of the asset as of 00:00 UTC the following day (i.e., midnight UTC of the current day) denominated in USD.' (research/phase2/evidence/coinmetrics.jsonl, fact priceusd_definition), so the value stamped on a calendar day is the price at the end of that day, which is what the last-calendar-day rule uses<!-- file:research/phase2/protocol.toml -->".
- **Risk-free check.** "RF of each regional file compared with the US file's RF, descriptive only; each file's own RF is used<!-- file:research/phase2/protocol.toml -->".

French US is a stand-in for the S&P 500, not the S&P 500. North America is nearly collinear with the US and is never independent evidence; the regional files overlap in membership with the Developed file and with one another, so the seven targets are not seven independent pieces of evidence.

French US is a stand-in for the S&P 500, not the S&P 500.
| Target | Months | First | Last | Mean monthly log return | Standard deviation | Lowest month | Highest month |
|---|---|---|---|---|---|---|---|
| French US (stand-in) | 154 | 2013-12 | 2026-09 | 0.0106 | 0.0432 | -0.1421 | 0.1275 |
| French Developed | 154 | 2013-12 | 2026-09 | 0.0083 | 0.0410 | -0.1468 | 0.1253 |
| French Europe | 154 | 2013-12 | 2026-09 | 0.0056 | 0.0455 | -0.1663 | 0.1538 |
| French Japan | 154 | 2013-12 | 2026-09 | 0.0068 | 0.0393 | -0.1243 | 0.1037 |
| French Asia Pacific ex Japan | 154 | 2013-12 | 2026-09 | 0.0041 | 0.0470 | -0.2102 | 0.1351 |
| French North America | 154 | 2013-12 | 2026-09 | 0.0101 | 0.0432 | -0.1505 | 0.1251 |
| Bitcoin | 154 | 2013-12 | 2026-09 | 0.0280 | 0.1983 | -0.4986 | 0.5092 |

<!-- cell:01_panel/c06 --> <!-- file:research/phase2/protocol.toml --> <!-- cell:01_panel/c02 -->

### Information set

A return counts as a target only if it begins after the information in the print was public. The protocol defines the Preliminary date of a print as "the latest publication date over every input and FX series for month M, computed by alignment.preliminary_date through liqindex.modes.published_on on the frozen methodology file; under the frozen rules it equals the 27th of M+1 for every print (checked by a test, never typed as a date)<!-- file:research/phase2/protocol.toml -->".

- The first Preliminary date is 2014-02-27<!-- cell:01_panel/c03 -->.
- The last Preliminary date is 2026-10-27<!-- cell:01_panel/c03 -->.
- Every Preliminary date is the same day of the following month (check `preliminary_dates_all_27th`): yes<!-- cell:01_panel/c03 -->.
- Every Preliminary date comes before the first admissible return month: yes<!-- cell:01_panel/c03 -->.
- First admissible return month: M+2<!-- file:research/phase2/protocol.toml -->. Window: "lag l uses return months M+2+l to M+1+l+h<!-- file:research/phase2/protocol.toml -->".
- Contemporaneous returns: "none: months M and M+1 are never targets in any family<!-- file:research/phase2/protocol.toml -->".
- Companion: "the level at lag 1 (first return month M+3, after the Final date) is reported next to family P<!-- file:research/phase2/protocol.toml -->".

### Samples and cells

Each sample resamples one shared span of return months, long enough for the longest window any family uses; the table shows that span for every family and sample. The descriptive samples belong to family P only.

| Family | Sample | Cells | First return month resampled | Last return month resampled | Return months resampled |
|---|---|---|---|---|---|
| P | In sample, purged | 28 | 2014-03 | 2018-12 | 58 |
| P | Out of sample from 2019 | 28 | 2019-03 | 2026-09 | 91 |
| P | Full sample | 28 | 2014-03 | 2026-09 | 151 |
| P | In sample, not purged | 28 | 2014-03 | 2020-07 | 77 |
| P | Out of sample, excluded range removed | 28 | 2019-03 | 2026-09 | 91 |
| P | Full sample, excluded range removed | 28 | 2014-03 | 2026-09 | 151 |
| P | Prints before the excluded range | 28 | 2014-03 | 2021-09 | 91 |
| P | Prints from the excluded range on | 28 | 2020-05 | 2026-09 | 77 |
| S1 | In sample, purged | 84 | 2014-03 | 2018-12 | 58 |
| S1 | Out of sample from 2019 | 84 | 2019-03 | 2026-09 | 91 |
| S1 | Full sample | 84 | 2014-03 | 2026-09 | 151 |
| S2 | In sample, purged | 672 | 2014-03 | 2018-12 | 58 |
| S2 | Out of sample from 2019 | 672 | 2019-03 | 2026-09 | 91 |
| S2 | Full sample | 672 | 2014-03 | 2026-09 | 151 |

<!-- cell:01_panel/c04 --> <!-- file:research/phase2/protocol.toml -->

## What the data can detect

Overlapping windows carry less independent information than their count suggests: the effective number of independent observations of a 12-month return is far below the number of prints. The index level is persistent: its autocorrelation is 0.942<!-- cell:01_panel/c05 --> at lag 1, 0.550<!-- cell:01_panel/c05 --> at lag 6 and 0.167<!-- cell:01_panel/c05 --> at lag 12. This is what makes the windows carry less than their count. For the index level, on the full sample:

- 1-month returns: 151<!-- cell:01_panel/c05 --> prints, about 151.0<!-- cell:01_panel/c05 --> effectively independent observations.
- 3-month returns: 149<!-- cell:01_panel/c05 --> prints, about 52.4<!-- cell:01_panel/c05 -->.
- 6-month returns: 146<!-- cell:01_panel/c05 --> prints, about 27.9<!-- cell:01_panel/c05 -->.
- 12-month returns: 140<!-- cell:01_panel/c05 --> prints, about 16.2<!-- cell:01_panel/c05 -->.

| Predictor | Horizon (months) | Prints (full sample) | Effective number of independent observations | Effective share of the prints |
|---|---|---|---|---|
| index level | 1 | 151 | 151.0 | 1.00 |
| index level | 3 | 149 | 52.4 | 0.35 |
| index level | 6 | 146 | 27.9 | 0.19 |
| index level | 12 | 140 | 16.2 | 0.12 |
| 1-month change | 1 | 150 | 150.0 | 1.00 |
| 1-month change | 3 | 148 | 127.2 | 0.86 |
| 1-month change | 6 | 145 | 106.2 | 0.73 |
| 1-month change | 12 | 139 | 98.4 | 0.71 |
| 3-month change | 1 | 148 | 148.0 | 1.00 |
| 3-month change | 3 | 146 | 63.2 | 0.43 |
| 3-month change | 6 | 143 | 46.7 | 0.33 |
| 3-month change | 12 | 137 | 40.1 | 0.29 |
| 6-month change | 1 | 145 | 145.0 | 1.00 |
| 6-month change | 3 | 143 | 55.0 | 0.38 |
| 6-month change | 6 | 140 | 33.7 | 0.24 |
| 6-month change | 12 | 134 | 25.3 | 0.19 |

<!-- cell:01_panel/c05 --> <!-- file:research/phase2/protocol.toml -->

The power statement follows. For each family and sample it gives the range of the minimum detectable correlation (MDC) over the cells, at the family level, which is what the labels use; the last column gives the single-cell figure for comparison. Where no value on the pre-registered grid reached the target probability the table says "not reached" and the cell is labelled not determined.

| Family | Sample | Cells | Family alpha | Family critical value (null standard deviations) | Smallest minimum detectable correlation (family level) | Largest minimum detectable correlation (family level) | Cells where none was reached | Single-cell minimum detectable correlation, range |
|---|---|---|---|---|---|---|---|---|
| P | In sample, purged | 28 | 0.040 | 2.64 | 0.40 | 0.90 | 0 | 0.35 to 0.75 |
| P | Out of sample from 2019 | 28 | 0.040 | 2.60 | 0.30 | 0.95 | 0 | 0.25 to 0.80 |
| P | Full sample | 28 | 0.040 | 2.67 | 0.25 | 0.80 | 0 | 0.20 to 0.65 |
| S1 | In sample, purged | 84 | 0.008 | 3.29 | 0.50 | 0.95 | 8 | 0.35 to 0.75 |
| S1 | Out of sample from 2019 | 84 | 0.008 | 3.42 | 0.40 | 0.90 | 7 | 0.25 to 0.70 |
| S1 | Full sample | 84 | 0.008 | 3.48 | 0.30 | 0.80 | 0 | 0.20 to 0.55 |
| S2 | In sample, purged | 672 | 0.002 | 4.00 | 0.55 | 0.95 | 269 | 0.35 to 0.75 |
| S2 | Out of sample from 2019 | 672 | 0.002 | 4.33 | 0.45 | 0.95 | 210 | 0.25 to 0.80 |
| S2 | Full sample | 672 | 0.002 | 4.29 | 0.35 | 0.95 | 42 | 0.20 to 0.65 |

<!-- file:research/phase2/protocol.toml --> <!-- cell:02_primary/c03 --> <!-- cell:02_primary/c04 --> <!-- cell:02_primary/c05 --> <!-- cell:03_secondary/c04 --> <!-- cell:03_secondary/c03 --> <!-- cell:03_secondary/c05 --> <!-- cell:03_secondary/c06 --> <!-- cell:03_secondary/c07 -->

What follows from it. In the primary family the MDC reaches 0.90<!-- cell:02_primary/c03 --> in sample and 0.95<!-- cell:02_primary/c04 --> out of sample at its largest, so for those cells only a very strong association could have been detected. In family S2, 269<!-- cell:03_secondary/c05 --> of 672<!-- cell:03_secondary/c05 --> cells in sample reached no MDC on the grid at all. This is a statement about the data and the test, not about the index.

## Primary family

Family P is the index level at lag 0 (the first admissible return month) against seven targets at four horizons. French US is a stand-in for the S&P 500, not the S&P 500. Each table below shows, for one sample, every cell: its N, the correlation r, the slope, two 95 percent intervals on r, the raw resampling p, the p adjusted by the step-down max-T rule, the pre-registered label and the family-level minimum detectable correlation. The Newey-West interval is known to over-reject and is shown for comparison only; the decision statistic is the adjusted p.

The numbers in short, all counted from the tables that follow:

| Family P | In sample, purged | Out of sample from 2019 | Full sample |
|---|---|---|---|
| Cells | 28 | 28 | 28 <!-- cell:02_primary/c03 --> <!-- cell:02_primary/c04 --> <!-- cell:02_primary/c05 --> |
| Prints per cell, fewest | 47 | 80 | 140 <!-- cell:02_primary/c03 --> <!-- cell:02_primary/c04 --> <!-- cell:02_primary/c05 --> |
| Prints per cell, most | 58 | 91 | 151 <!-- cell:02_primary/c03 --> <!-- cell:02_primary/c04 --> <!-- cell:02_primary/c05 --> |
| Family alpha | 0.040 | 0.040 | 0.040 <!-- cell:02_primary/c03 --> <!-- cell:02_primary/c04 --> <!-- cell:02_primary/c05 --> |
| Family critical value (null standard deviations) | 2.64 | 2.60 | 2.67 <!-- cell:02_primary/c03 --> <!-- cell:02_primary/c04 --> <!-- cell:02_primary/c05 --> |
| Cells significant at the family level | 0 | 0 | 0 <!-- cell:02_primary/c03 --> <!-- cell:02_primary/c04 --> <!-- cell:02_primary/c05 --> |
| Cells labelled "effects at or above X excluded" | 23 | 20 | 17 <!-- cell:02_primary/c03 --> <!-- cell:02_primary/c04 --> <!-- cell:02_primary/c05 --> |
| Cells labelled "not determined" | 5 | 8 | 11 <!-- cell:02_primary/c03 --> <!-- cell:02_primary/c04 --> <!-- cell:02_primary/c05 --> |
| Smallest adjusted p | 0.833 | 0.598 | 0.350 <!-- cell:02_primary/c03 --> <!-- cell:02_primary/c04 --> <!-- cell:02_primary/c05 --> |
| Smallest minimum detectable correlation | 0.40 | 0.30 | 0.25 <!-- cell:02_primary/c03 --> <!-- cell:02_primary/c04 --> <!-- cell:02_primary/c05 --> |
| Largest minimum detectable correlation | 0.90 | 0.95 | 0.80 <!-- cell:02_primary/c03 --> <!-- cell:02_primary/c04 --> <!-- cell:02_primary/c05 --> |
| Lowest observed r | -0.428 | -0.357 | -0.211 <!-- cell:02_primary/c03 --> <!-- cell:02_primary/c04 --> <!-- cell:02_primary/c05 --> |
| Highest observed r | 0.283 | 0.264 | 0.217 <!-- cell:02_primary/c03 --> <!-- cell:02_primary/c04 --> <!-- cell:02_primary/c05 --> |

### In sample, purged

French US is a stand-in for the S&P 500, not the S&P 500.
| Target | Horizon (months) | Prints (N) | r | Slope per +10 index points | Hodrick 95% interval on r | Newey-West 95% interval on r (known to over-reject, shown for comparison) | Raw resampling p | Adjusted p (step-down max-T) | Label | Minimum detectable correlation (family level) |
|---|---|---|---|---|---|---|---|---|---|---|
| French US (stand-in) | 1 | 58 | 0.115 | 0.0019 | -0.119 to 0.350 | -0.092 to 0.322 | 0.3183 | 0.9550 | effects at or above 0.40 excluded | 0.40 |
| French US (stand-in) | 3 | 56 | 0.157 | 0.0040 | -0.258 to 0.572 | -0.116 to 0.430 | 0.4475 | 0.9877 | effects at or above 0.65 excluded | 0.65 |
| French US (stand-in) | 6 | 53 | 0.283 | 0.0081 | -0.347 to 0.913 | -0.053 to 0.619 | 0.3092 | 0.9408 | not determined (MDC 0.80) | 0.80 |
| French US (stand-in) | 12 | 47 | 0.193 | 0.0082 | -0.582 to 0.969 | -0.241 to 0.627 | 0.5609 | 0.9929 | not determined (MDC 0.85) | 0.85 |
| French Developed | 1 | 58 | 0.109 | 0.0017 | -0.110 to 0.328 | -0.088 to 0.306 | 0.3947 | 0.9749 | effects at or above 0.45 excluded | 0.45 |
| French Developed | 3 | 56 | 0.093 | 0.0024 | -0.287 to 0.473 | -0.216 to 0.402 | 0.6713 | 0.9992 | effects at or above 0.65 excluded | 0.65 |
| French Developed | 6 | 53 | 0.039 | 0.0013 | -0.466 to 0.544 | -0.357 to 0.436 | 0.8935 | 0.9995 | effects at or above 0.80 excluded | 0.80 |
| French Developed | 12 | 47 | 0.055 | 0.0026 | -0.603 to 0.713 | -0.369 to 0.479 | 0.8773 | 0.9995 | effects at or above 0.85 excluded | 0.85 |
| French Europe | 1 | 58 | 0.031 | 0.0006 | -0.178 to 0.241 | -0.173 to 0.236 | 0.8190 | 0.9995 | effects at or above 0.45 excluded | 0.45 |
| French Europe | 3 | 56 | -0.070 | -0.0021 | -0.438 to 0.298 | -0.433 to 0.293 | 0.7631 | 0.9995 | effects at or above 0.70 excluded | 0.70 |
| French Europe | 6 | 53 | -0.239 | -0.0108 | -0.687 to 0.209 | -0.635 to 0.157 | 0.4088 | 0.9749 | effects at or above 0.80 excluded | 0.80 |
| French Europe | 12 | 47 | -0.104 | -0.0067 | -0.639 to 0.430 | -0.516 to 0.308 | 0.7660 | 0.9995 | effects at or above 0.90 excluded | 0.90 |
| French Japan | 1 | 58 | 0.135 | 0.0024 | -0.112 to 0.382 | -0.118 to 0.388 | 0.3098 | 0.9466 | effects at or above 0.45 excluded | 0.45 |
| French Japan | 3 | 56 | 0.143 | 0.0043 | -0.270 to 0.557 | -0.198 to 0.485 | 0.5160 | 0.9929 | effects at or above 0.65 excluded | 0.65 |
| French Japan | 6 | 53 | 0.025 | 0.0010 | -0.469 to 0.519 | -0.384 to 0.434 | 0.9353 | 0.9995 | effects at or above 0.80 excluded | 0.80 |
| French Japan | 12 | 47 | 0.122 | 0.0056 | -0.661 to 0.905 | -0.211 to 0.455 | 0.7284 | 0.9994 | not determined (MDC 0.90) | 0.90 |
| French Asia Pacific ex Japan | 1 | 58 | 0.153 | 0.0031 | -0.041 to 0.347 | -0.012 to 0.319 | 0.2261 | 0.8738 | effects at or above 0.45 excluded | 0.45 |
| French Asia Pacific ex Japan | 3 | 56 | 0.159 | 0.0055 | -0.227 to 0.546 | -0.133 to 0.452 | 0.4630 | 0.9877 | effects at or above 0.65 excluded | 0.65 |
| French Asia Pacific ex Japan | 6 | 53 | 0.088 | 0.0041 | -0.498 to 0.673 | -0.339 to 0.514 | 0.7661 | 0.9995 | effects at or above 0.80 excluded | 0.80 |
| French Asia Pacific ex Japan | 12 | 47 | 0.043 | 0.0029 | -0.650 to 0.735 | -0.355 to 0.440 | 0.9005 | 0.9995 | effects at or above 0.85 excluded | 0.85 |
| French North America | 1 | 58 | 0.126 | 0.0021 | -0.109 to 0.362 | -0.076 to 0.329 | 0.2730 | 0.9284 | effects at or above 0.40 excluded | 0.40 |
| French North America | 3 | 56 | 0.167 | 0.0043 | -0.250 to 0.584 | -0.105 to 0.439 | 0.4174 | 0.9812 | effects at or above 0.65 excluded | 0.65 |
| French North America | 6 | 53 | 0.262 | 0.0076 | -0.357 to 0.882 | -0.084 to 0.609 | 0.3487 | 0.9552 | not determined (MDC 0.80) | 0.80 |
| French North America | 12 | 47 | 0.170 | 0.0074 | -0.585 to 0.925 | -0.261 to 0.601 | 0.6102 | 0.9966 | not determined (MDC 0.85) | 0.85 |
| Bitcoin | 1 | 58 | 0.110 | 0.0121 | -0.140 to 0.361 | -0.162 to 0.383 | 0.5143 | 0.9929 | effects at or above 0.55 excluded | 0.55 |
| Bitcoin | 3 | 56 | 0.153 | 0.0317 | -0.204 to 0.510 | -0.255 to 0.562 | 0.5373 | 0.9929 | effects at or above 0.70 excluded | 0.70 |
| Bitcoin | 6 | 53 | -0.106 | -0.0361 | -0.464 to 0.252 | -0.553 to 0.340 | 0.7266 | 0.9994 | effects at or above 0.80 excluded | 0.80 |
| Bitcoin | 12 | 47 | -0.428 | -0.2237 | -0.773 to -0.082 | -0.743 to -0.113 | 0.2060 | 0.8327 | effects at or above 0.90 excluded | 0.90 |

<!-- file:research/phase2/protocol.toml --> <!-- cell:02_primary/c03 --> <!-- cell:01_panel/c02 -->

### Out of sample from 2019

French US is a stand-in for the S&P 500, not the S&P 500.
| Target | Horizon (months) | Prints (N) | r | Slope per +10 index points | Hodrick 95% interval on r | Newey-West 95% interval on r (known to over-reject, shown for comparison) | Raw resampling p | Adjusted p (step-down max-T) | Label | Minimum detectable correlation (family level) |
|---|---|---|---|---|---|---|---|---|---|---|
| French US (stand-in) | 1 | 91 | 0.125 | 0.0018 | -0.063 to 0.313 | -0.035 to 0.285 | 0.1555 | 0.6292 | not determined (MDC 0.30) | 0.30 |
| French US (stand-in) | 3 | 89 | 0.190 | 0.0040 | -0.183 to 0.563 | -0.020 to 0.401 | 0.2594 | 0.8120 | not determined (MDC 0.55) | 0.55 |
| French US (stand-in) | 6 | 86 | 0.114 | 0.0032 | -0.419 to 0.646 | -0.272 to 0.500 | 0.6504 | 0.9968 | effects at or above 0.75 excluded | 0.75 |
| French US (stand-in) | 12 | 80 | -0.147 | -0.0059 | -0.845 to 0.551 | -0.741 to 0.447 | 0.6981 | 0.9968 | effects at or above 0.90 excluded | 0.90 |
| French Developed | 1 | 91 | 0.121 | 0.0016 | -0.071 to 0.312 | -0.048 to 0.289 | 0.1785 | 0.6795 | not determined (MDC 0.30) | 0.30 |
| French Developed | 3 | 89 | 0.186 | 0.0037 | -0.189 to 0.561 | -0.047 to 0.419 | 0.2795 | 0.8333 | not determined (MDC 0.55) | 0.55 |
| French Developed | 6 | 86 | 0.128 | 0.0035 | -0.406 to 0.661 | -0.285 to 0.540 | 0.6186 | 0.9936 | effects at or above 0.75 excluded | 0.75 |
| French Developed | 12 | 80 | -0.111 | -0.0043 | -0.793 to 0.571 | -0.740 to 0.517 | 0.7718 | 0.9968 | effects at or above 0.90 excluded | 0.90 |
| French Europe | 1 | 91 | 0.100 | 0.0015 | -0.103 to 0.303 | -0.092 to 0.293 | 0.3045 | 0.8639 | effects at or above 0.35 excluded | 0.35 |
| French Europe | 3 | 89 | 0.149 | 0.0036 | -0.219 to 0.517 | -0.113 to 0.410 | 0.4003 | 0.9280 | effects at or above 0.55 excluded | 0.55 |
| French Europe | 6 | 86 | 0.113 | 0.0037 | -0.420 to 0.646 | -0.315 to 0.541 | 0.6688 | 0.9968 | effects at or above 0.75 excluded | 0.75 |
| French Europe | 12 | 80 | -0.055 | -0.0024 | -0.745 to 0.634 | -0.719 to 0.608 | 0.8868 | 0.9968 | effects at or above 0.95 excluded | 0.95 |
| French Japan | 1 | 91 | 0.038 | 0.0005 | -0.150 to 0.225 | -0.143 to 0.218 | 0.7048 | 0.9968 | effects at or above 0.35 excluded | 0.35 |
| French Japan | 3 | 89 | 0.028 | 0.0006 | -0.312 to 0.369 | -0.250 to 0.306 | 0.8798 | 0.9968 | effects at or above 0.60 excluded | 0.60 |
| French Japan | 6 | 86 | -0.073 | -0.0020 | -0.529 to 0.383 | -0.491 to 0.345 | 0.7875 | 0.9968 | effects at or above 0.75 excluded | 0.75 |
| French Japan | 12 | 80 | -0.357 | -0.0141 | -0.924 to 0.211 | -0.912 to 0.199 | 0.3490 | 0.8639 | effects at or above 0.95 excluded | 0.95 |
| French Asia Pacific ex Japan | 1 | 91 | 0.124 | 0.0018 | -0.068 to 0.315 | -0.059 to 0.306 | 0.1710 | 0.6675 | effects at or above 0.35 excluded | 0.35 |
| French Asia Pacific ex Japan | 3 | 89 | 0.214 | 0.0050 | -0.146 to 0.574 | -0.059 to 0.487 | 0.2019 | 0.7164 | not determined (MDC 0.55) | 0.55 |
| French Asia Pacific ex Japan | 6 | 86 | 0.264 | 0.0080 | -0.280 to 0.808 | -0.181 to 0.709 | 0.2873 | 0.8333 | not determined (MDC 0.75) | 0.75 |
| French Asia Pacific ex Japan | 12 | 80 | 0.089 | 0.0037 | -0.607 to 0.785 | -0.484 to 0.662 | 0.8142 | 0.9968 | effects at or above 0.90 excluded | 0.90 |
| French North America | 1 | 91 | 0.127 | 0.0018 | -0.061 to 0.315 | -0.033 to 0.287 | 0.1430 | 0.5979 | not determined (MDC 0.30) | 0.30 |
| French North America | 3 | 89 | 0.200 | 0.0042 | -0.176 to 0.576 | -0.011 to 0.411 | 0.2316 | 0.7684 | not determined (MDC 0.55) | 0.55 |
| French North America | 6 | 86 | 0.141 | 0.0039 | -0.401 to 0.683 | -0.245 to 0.527 | 0.5719 | 0.9869 | effects at or above 0.75 excluded | 0.75 |
| French North America | 12 | 80 | -0.106 | -0.0042 | -0.817 to 0.605 | -0.706 to 0.494 | 0.7786 | 0.9968 | effects at or above 0.90 excluded | 0.90 |
| Bitcoin | 1 | 91 | 0.086 | 0.0045 | -0.143 to 0.315 | -0.168 to 0.341 | 0.4771 | 0.9680 | effects at or above 0.40 excluded | 0.40 |
| Bitcoin | 3 | 89 | 0.080 | 0.0078 | -0.282 to 0.442 | -0.301 to 0.461 | 0.6845 | 0.9968 | effects at or above 0.60 excluded | 0.60 |
| Bitcoin | 6 | 86 | 0.094 | 0.0131 | -0.409 to 0.598 | -0.396 to 0.585 | 0.7366 | 0.9968 | effects at or above 0.75 excluded | 0.75 |
| Bitcoin | 12 | 80 | -0.165 | -0.0325 | -0.807 to 0.476 | -0.719 to 0.388 | 0.6837 | 0.9968 | effects at or above 0.95 excluded | 0.95 |

<!-- file:research/phase2/protocol.toml --> <!-- cell:02_primary/c04 --> <!-- cell:01_panel/c02 -->

### Full sample

French US is a stand-in for the S&P 500, not the S&P 500.
| Target | Horizon (months) | Prints (N) | r | Slope per +10 index points | Hodrick 95% interval on r | Newey-West 95% interval on r (known to over-reject, shown for comparison) | Raw resampling p | Adjusted p (step-down max-T) | Label | Minimum detectable correlation (family level) |
|---|---|---|---|---|---|---|---|---|---|---|
| French US (stand-in) | 1 | 151 | 0.116 | 0.0016 | -0.041 to 0.273 | -0.017 to 0.249 | 0.0801 | 0.4025 | not determined (MDC 0.25) | 0.25 |
| French US (stand-in) | 3 | 149 | 0.181 | 0.0038 | -0.128 to 0.491 | -0.004 to 0.366 | 0.1490 | 0.5923 | not determined (MDC 0.45) | 0.45 |
| French US (stand-in) | 6 | 146 | 0.166 | 0.0046 | -0.297 to 0.629 | -0.181 to 0.513 | 0.3691 | 0.9061 | not determined (MDC 0.60) | 0.60 |
| French US (stand-in) | 12 | 140 | -0.049 | -0.0019 | -0.651 to 0.553 | -0.588 to 0.491 | 0.8542 | 0.9988 | effects at or above 0.75 excluded | 0.75 |
| French Developed | 1 | 151 | 0.116 | 0.0016 | -0.043 to 0.276 | -0.023 to 0.256 | 0.0950 | 0.4418 | not determined (MDC 0.25) | 0.25 |
| French Developed | 3 | 149 | 0.173 | 0.0036 | -0.133 to 0.478 | -0.031 to 0.376 | 0.1824 | 0.6634 | not determined (MDC 0.45) | 0.45 |
| French Developed | 6 | 146 | 0.149 | 0.0042 | -0.296 to 0.594 | -0.222 to 0.520 | 0.4329 | 0.9345 | effects at or above 0.60 excluded | 0.60 |
| French Developed | 12 | 140 | -0.021 | -0.0008 | -0.581 to 0.539 | -0.560 to 0.518 | 0.9358 | 0.9999 | effects at or above 0.75 excluded | 0.75 |
| French Europe | 1 | 151 | 0.090 | 0.0013 | -0.078 to 0.257 | -0.067 to 0.247 | 0.2483 | 0.7764 | effects at or above 0.30 excluded | 0.30 |
| French Europe | 3 | 149 | 0.116 | 0.0029 | -0.181 to 0.413 | -0.111 to 0.343 | 0.4024 | 0.9202 | effects at or above 0.50 excluded | 0.50 |
| French Europe | 6 | 146 | 0.080 | 0.0028 | -0.344 to 0.504 | -0.305 to 0.466 | 0.6862 | 0.9921 | effects at or above 0.60 excluded | 0.60 |
| French Europe | 12 | 140 | -0.006 | -0.0003 | -0.541 to 0.529 | -0.540 to 0.527 | 0.9831 | 0.9999 | effects at or above 0.75 excluded | 0.75 |
| French Japan | 1 | 151 | 0.060 | 0.0008 | -0.093 to 0.213 | -0.085 to 0.205 | 0.4191 | 0.9345 | effects at or above 0.30 excluded | 0.30 |
| French Japan | 3 | 149 | 0.067 | 0.0014 | -0.206 to 0.341 | -0.161 to 0.296 | 0.6187 | 0.9852 | effects at or above 0.45 excluded | 0.45 |
| French Japan | 6 | 146 | 0.000 | 0.0000 | -0.376 to 0.376 | -0.367 to 0.368 | 0.9996 | 0.9999 | effects at or above 0.60 excluded | 0.60 |
| French Japan | 12 | 140 | -0.192 | -0.0079 | -0.666 to 0.282 | -0.691 to 0.307 | 0.4761 | 0.9345 | effects at or above 0.75 excluded | 0.75 |
| French Asia Pacific ex Japan | 1 | 151 | 0.121 | 0.0019 | -0.032 to 0.275 | -0.023 to 0.266 | 0.0911 | 0.4280 | not determined (MDC 0.25) | 0.25 |
| French Asia Pacific ex Japan | 3 | 149 | 0.184 | 0.0046 | -0.095 to 0.463 | -0.038 to 0.406 | 0.1545 | 0.5955 | not determined (MDC 0.45) | 0.45 |
| French Asia Pacific ex Japan | 6 | 146 | 0.217 | 0.0071 | -0.203 to 0.637 | -0.151 to 0.585 | 0.2514 | 0.7742 | not determined (MDC 0.60) | 0.60 |
| French Asia Pacific ex Japan | 12 | 140 | 0.106 | 0.0047 | -0.421 to 0.633 | -0.340 to 0.552 | 0.6963 | 0.9921 | effects at or above 0.75 excluded | 0.75 |
| French North America | 1 | 151 | 0.121 | 0.0017 | -0.036 to 0.278 | -0.012 to 0.254 | 0.0672 | 0.3499 | not determined (MDC 0.25) | 0.25 |
| French North America | 3 | 149 | 0.193 | 0.0041 | -0.118 to 0.504 | 0.008 to 0.378 | 0.1241 | 0.5224 | not determined (MDC 0.45) | 0.45 |
| French North America | 6 | 146 | 0.189 | 0.0052 | -0.277 to 0.655 | -0.156 to 0.534 | 0.3075 | 0.8411 | not determined (MDC 0.60) | 0.60 |
| French North America | 12 | 140 | -0.012 | -0.0005 | -0.615 to 0.591 | -0.547 to 0.523 | 0.9641 | 0.9999 | effects at or above 0.75 excluded | 0.75 |
| Bitcoin | 1 | 151 | 0.087 | 0.0055 | -0.080 to 0.253 | -0.094 to 0.267 | 0.3592 | 0.9061 | effects at or above 0.35 excluded | 0.35 |
| Bitcoin | 3 | 149 | 0.094 | 0.0112 | -0.168 to 0.355 | -0.176 to 0.363 | 0.5396 | 0.9670 | effects at or above 0.50 excluded | 0.50 |
| Bitcoin | 6 | 146 | 0.018 | 0.0034 | -0.319 to 0.356 | -0.332 to 0.369 | 0.9257 | 0.9999 | effects at or above 0.65 excluded | 0.65 |
| Bitcoin | 12 | 140 | -0.211 | -0.0570 | -0.633 to 0.211 | -0.615 to 0.192 | 0.4458 | 0.9345 | effects at or above 0.80 excluded | 0.80 |

<!-- file:research/phase2/protocol.toml --> <!-- cell:02_primary/c05 --> <!-- cell:01_panel/c02 -->

### The lag 1 companion

The 28<!-- cell:03_secondary/c08 --> level cells at lag 1 (first return month after the Final date) are the companion pre-registered next to family P. They are members of family S2 and keep their S2-adjusted values; nothing was recomputed for them. They show what stays legitimate if the Final value, rather than the Preliminary value, is the predictor.

French US is a stand-in for the S&P 500, not the S&P 500.
| Target | Horizon (months) | In sample, purged: N | r | Adjusted p (S2) | Label | Out of sample from 2019: N | r | Adjusted p (S2) | Label | Full sample: N | r | Adjusted p (S2) | Label |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| French US (stand-in) | 1 | 57 | 0.129 | 1.0000 | effects at or above 0.55 excluded | 90 | 0.097 | 0.9998 | effects at or above 0.45 excluded | 150 | 0.095 | 0.9941 | effects at or above 0.35 excluded |
| French US (stand-in) | 3 | 55 | 0.206 | 1.0000 | effects at or above 0.90 excluded | 88 | 0.105 | 1.0000 | effects at or above 0.80 excluded | 148 | 0.129 | 0.9998 | effects at or above 0.60 excluded |
| French US (stand-in) | 6 | 52 | 0.319 | 1.0000 | not determined (MDC not reached) | 85 | 0.034 | 1.0000 | not determined (MDC not reached) | 145 | 0.108 | 1.0000 | effects at or above 0.85 excluded |
| French US (stand-in) | 12 | 46 | 0.157 | 1.0000 | not determined (MDC not reached) | 79 | -0.259 | 1.0000 | not determined (MDC not reached) | 139 | -0.142 | 1.0000 | not determined (MDC not reached) |
| French Developed | 1 | 57 | 0.091 | 1.0000 | effects at or above 0.60 excluded | 90 | 0.095 | 0.9998 | effects at or above 0.45 excluded | 150 | 0.092 | 0.9974 | effects at or above 0.40 excluded |
| French Developed | 3 | 55 | 0.077 | 1.0000 | effects at or above 0.90 excluded | 88 | 0.116 | 1.0000 | effects at or above 0.80 excluded | 148 | 0.120 | 1.0000 | effects at or above 0.65 excluded |
| French Developed | 6 | 52 | 0.051 | 1.0000 | not determined (MDC not reached) | 85 | 0.057 | 1.0000 | not determined (MDC not reached) | 145 | 0.098 | 1.0000 | effects at or above 0.85 excluded |
| French Developed | 12 | 46 | 0.030 | 1.0000 | not determined (MDC not reached) | 79 | -0.220 | 1.0000 | not determined (MDC not reached) | 139 | -0.109 | 1.0000 | not determined (MDC not reached) |
| French Europe | 1 | 57 | -0.014 | 1.0000 | effects at or above 0.60 excluded | 90 | 0.081 | 1.0000 | effects at or above 0.50 excluded | 150 | 0.065 | 1.0000 | effects at or above 0.40 excluded |
| French Europe | 3 | 55 | -0.139 | 1.0000 | effects at or above 0.90 excluded | 88 | 0.105 | 1.0000 | effects at or above 0.80 excluded | 148 | 0.072 | 1.0000 | effects at or above 0.65 excluded |
| French Europe | 6 | 52 | -0.221 | 1.0000 | not determined (MDC not reached) | 85 | 0.063 | 1.0000 | not determined (MDC not reached) | 145 | 0.047 | 1.0000 | effects at or above 0.85 excluded |
| French Europe | 12 | 46 | -0.095 | 1.0000 | not determined (MDC not reached) | 79 | -0.146 | 1.0000 | not determined (MDC not reached) | 139 | -0.074 | 1.0000 | not determined (MDC not reached) |
| French Japan | 1 | 57 | 0.105 | 1.0000 | effects at or above 0.60 excluded | 90 | -0.000 | 1.0000 | effects at or above 0.50 excluded | 150 | 0.025 | 1.0000 | effects at or above 0.40 excluded |
| French Japan | 3 | 55 | 0.089 | 1.0000 | effects at or above 0.90 excluded | 88 | -0.010 | 1.0000 | effects at or above 0.85 excluded | 148 | 0.032 | 1.0000 | effects at or above 0.65 excluded |
| French Japan | 6 | 52 | 0.018 | 1.0000 | not determined (MDC not reached) | 85 | -0.142 | 1.0000 | not determined (MDC not reached) | 145 | -0.049 | 1.0000 | effects at or above 0.85 excluded |
| French Japan | 12 | 46 | 0.126 | 1.0000 | not determined (MDC not reached) | 79 | -0.444 | 0.9986 | not determined (MDC not reached) | 139 | -0.262 | 0.9998 | not determined (MDC not reached) |
| French Asia Pacific ex Japan | 1 | 57 | 0.077 | 1.0000 | effects at or above 0.60 excluded | 90 | 0.133 | 0.9931 | effects at or above 0.50 excluded | 150 | 0.111 | 0.9852 | effects at or above 0.40 excluded |
| French Asia Pacific ex Japan | 3 | 55 | 0.094 | 1.0000 | effects at or above 0.90 excluded | 88 | 0.191 | 0.9994 | effects at or above 0.80 excluded | 148 | 0.156 | 0.9989 | effects at or above 0.65 excluded |
| French Asia Pacific ex Japan | 6 | 52 | 0.042 | 1.0000 | not determined (MDC not reached) | 85 | 0.222 | 0.9999 | not determined (MDC not reached) | 145 | 0.181 | 0.9999 | effects at or above 0.85 excluded |
| French Asia Pacific ex Japan | 12 | 46 | -0.056 | 1.0000 | not determined (MDC not reached) | 79 | -0.011 | 1.0000 | not determined (MDC not reached) | 139 | 0.017 | 1.0000 | not determined (MDC not reached) |
| French North America | 1 | 57 | 0.136 | 1.0000 | effects at or above 0.55 excluded | 90 | 0.101 | 0.9994 | effects at or above 0.45 excluded | 150 | 0.102 | 0.9877 | effects at or above 0.35 excluded |
| French North America | 3 | 55 | 0.202 | 1.0000 | effects at or above 0.90 excluded | 88 | 0.120 | 1.0000 | effects at or above 0.80 excluded | 148 | 0.143 | 0.9994 | effects at or above 0.60 excluded |
| French North America | 6 | 52 | 0.281 | 1.0000 | not determined (MDC not reached) | 85 | 0.066 | 1.0000 | not determined (MDC not reached) | 145 | 0.133 | 1.0000 | effects at or above 0.85 excluded |
| French North America | 12 | 46 | 0.127 | 1.0000 | not determined (MDC not reached) | 79 | -0.218 | 1.0000 | not determined (MDC not reached) | 139 | -0.106 | 1.0000 | not determined (MDC not reached) |
| Bitcoin | 1 | 57 | 0.132 | 1.0000 | effects at or above 0.70 excluded | 90 | 0.041 | 1.0000 | effects at or above 0.60 excluded | 150 | 0.060 | 1.0000 | effects at or above 0.50 excluded |
| Bitcoin | 3 | 55 | 0.052 | 1.0000 | effects at or above 0.95 excluded | 88 | 0.043 | 1.0000 | effects at or above 0.90 excluded | 148 | 0.027 | 1.0000 | effects at or above 0.70 excluded |
| Bitcoin | 6 | 52 | -0.187 | 1.0000 | not determined (MDC not reached) | 85 | 0.058 | 1.0000 | not determined (MDC not reached) | 145 | -0.034 | 1.0000 | effects at or above 0.90 excluded |
| Bitcoin | 12 | 46 | -0.441 | 0.9998 | not determined (MDC not reached) | 79 | -0.252 | 1.0000 | not determined (MDC not reached) | 139 | -0.276 | 0.9998 | not determined (MDC not reached) |

<!-- file:research/phase2/protocol.toml --> <!-- cell:03_secondary/c08 --> <!-- cell:03_secondary/c05 --> <!-- cell:03_secondary/c06 --> <!-- cell:03_secondary/c07 --> <!-- cell:01_panel/c02 -->

## Evidence bar verdict

**Evidence bar: not met<!-- cell:02_primary/c08 -->** (family P<!-- file:research/phase2/protocol.toml -->; in-sample survivors: 0<!-- cell:02_primary/c08 -->; threshold for an out-of-sample pass: not defined<!-- cell:02_primary/c08 -->).

The pre-registered rule: Survivors are the cells of family P whose in-sample purged step-down max-T adjusted p is at most the family alpha. A survivor passes when its out-of-sample r keeps the in-sample sign and its one-sided out-of-sample resampling p (in the in-sample sign direction, resampling out-of-sample months only) is at most oos_alpha divided by the number of survivors. This is Bonferroni over the survivors, that is the first Holm step applied to every survivor, the conservative reading of Holm, exactly as power_rules.evidence_bar computes it. The bar is met when at least one survivor passes.<!-- file:research/phase2/protocol.toml -->

| In-sample survivor (cell id) | Target | Keeps its in-sample sign out of sample | Out-of-sample one-sided resampling p | Passes (p at most the threshold) |
|---|---|---|---|---|
| none: no cell of family P was significant at the family level in sample | - | - | - | - |

<!-- cell:02_primary/c08 --> <!-- file:research/phase2/protocol.toml -->

- The family alpha used for the survivors: 0.040<!-- cell:02_primary/c02 -->.
- Evidence bar met, as recorded by the notebook: no<!-- cell:02_primary/c08 -->.
- Cells that passed the out-of-sample step: 0<!-- cell:02_primary/c08 -->.

No cell of family P was significant at the family level in sample, so there are no survivors to take to the out-of-sample test and the threshold is not defined. That is a consequence of the rule, not a choice made here. The protocol adds: "S1 and S2 survivors are reported and cannot justify weaker wording alone (D-16)<!-- file:research/phase2/protocol.toml -->" and "sub-samples, sensitivities and the lag 1 companion are reported next to the verdict and cannot create a pass<!-- file:research/phase2/protocol.toml -->".

## Secondary families

Family S1 is the three index changes at lag 0; family S2 is every predictor at lags 1 to 6. Each has its own family alpha and critical value. They are secondary: a result in them alone cannot justify weaker wording (D-16), and none was passed to the evidence bar.

Cells by label, for all three families and the three samples:

| Family | Sample | Cells | Significant at the family level | Effects at or above the minimum detectable correlation excluded | Not determined |
|---|---|---|---|---|---|
| P | In sample, purged | 28 | 0 | 23 | 5 |
| P | Out of sample from 2019 | 28 | 0 | 20 | 8 |
| P | Full sample | 28 | 0 | 17 | 11 |
| S1 | In sample, purged | 84 | 0 | 74 | 10 |
| S1 | Out of sample from 2019 | 84 | 0 | 32 | 52 |
| S1 | Full sample | 84 | 0 | 45 | 39 |
| S2 | In sample, purged | 672 | 0 | 398 | 274 |
| S2 | Out of sample from 2019 | 672 | 0 | 406 | 266 |
| S2 | Full sample | 672 | 0 | 545 | 127 |

<!-- file:research/phase2/protocol.toml --> <!-- cell:02_primary/c03 --> <!-- cell:02_primary/c04 --> <!-- cell:02_primary/c05 --> <!-- cell:03_secondary/c04 --> <!-- cell:03_secondary/c03 --> <!-- cell:03_secondary/c05 --> <!-- cell:03_secondary/c06 --> <!-- cell:03_secondary/c07 -->

The survivors the notebook recorded, per family and sample:

| Survivors recorded | In sample, purged | Out of sample from 2019 | Full sample |
|---|---|---|---|
| Family S1 | 0 | 0 | 0 <!-- cell:03_secondary/c08 --> |
| Family S2 | 0 | 0 | 0 <!-- cell:03_secondary/c08 --> |

### Family S1

| Family S1 | In sample, purged | Out of sample from 2019 | Full sample |
|---|---|---|---|
| Cells | 84 | 84 | 84 <!-- cell:03_secondary/c04 --> <!-- cell:03_secondary/c03 --> |
| Family alpha | 0.008 | 0.008 | 0.008 <!-- cell:03_secondary/c04 --> <!-- cell:03_secondary/c03 --> |
| Family critical value (null standard deviations) | 3.29 | 3.42 | 3.48 <!-- cell:03_secondary/c04 --> <!-- cell:03_secondary/c03 --> |
| Cells significant at the family level | 0 | 0 | 0 <!-- cell:03_secondary/c04 --> <!-- cell:03_secondary/c03 --> |
| Cells labelled "effects at or above X excluded" | 74 | 32 | 45 <!-- cell:03_secondary/c04 --> <!-- cell:03_secondary/c03 --> |
| Cells labelled "not determined" | 10 | 52 | 39 <!-- cell:03_secondary/c04 --> <!-- cell:03_secondary/c03 --> |
| Smallest adjusted p | 0.419 | 0.133 | 0.077 <!-- cell:03_secondary/c04 --> <!-- cell:03_secondary/c03 --> |
| Largest minimum detectable correlation | 0.95 | 0.90 | 0.80 <!-- cell:03_secondary/c04 --> <!-- cell:03_secondary/c03 --> |

French US is a stand-in for the S&P 500, not the S&P 500.
| Sample | Cells | Family alpha | Family critical value | Cells significant at the family level | Smallest adjusted p | Cell with the smallest adjusted p | Cells with raw p at most 0.05 (before correction; orientation only) |
|---|---|---|---|---|---|---|---|
| In sample, purged | 84 | 0.008 | 3.29 | 0 | 0.4189 | Bitcoin, 3-month, lag 0, d6 | 2 |
| Out of sample from 2019 | 84 | 0.008 | 3.42 | 0 | 0.1334 | French US (stand-in), 3-month, lag 0, d3 | 32 |
| Full sample | 84 | 0.008 | 3.48 | 0 | 0.0766 | French North America, 12-month, lag 0, d1 | 35 |

<!-- file:research/phase2/protocol.toml --> <!-- cell:03_secondary/c04 --> <!-- cell:03_secondary/c03 --> <!-- cell:01_panel/c02 -->

### Family S2

| Family S2 | In sample, purged | Out of sample from 2019 | Full sample |
|---|---|---|---|
| Cells | 672 | 672 | 672 <!-- cell:03_secondary/c05 --> <!-- cell:03_secondary/c06 --> <!-- cell:03_secondary/c07 --> |
| Family alpha | 0.002 | 0.002 | 0.002 <!-- cell:03_secondary/c05 --> <!-- cell:03_secondary/c06 --> <!-- cell:03_secondary/c07 --> |
| Family critical value (null standard deviations) | 4.00 | 4.33 | 4.29 <!-- cell:03_secondary/c05 --> <!-- cell:03_secondary/c06 --> <!-- cell:03_secondary/c07 --> |
| Cells significant at the family level | 0 | 0 | 0 <!-- cell:03_secondary/c05 --> <!-- cell:03_secondary/c06 --> <!-- cell:03_secondary/c07 --> |
| Cells labelled "effects at or above X excluded" | 398 | 406 | 545 <!-- cell:03_secondary/c05 --> <!-- cell:03_secondary/c06 --> <!-- cell:03_secondary/c07 --> |
| Cells labelled "not determined" | 274 | 266 | 127 <!-- cell:03_secondary/c05 --> <!-- cell:03_secondary/c06 --> <!-- cell:03_secondary/c07 --> |
| Smallest adjusted p | 0.271 | 0.372 | 0.063 <!-- cell:03_secondary/c05 --> <!-- cell:03_secondary/c06 --> <!-- cell:03_secondary/c07 --> |
| Largest minimum detectable correlation | 0.95 | 0.95 | 0.95 <!-- cell:03_secondary/c05 --> <!-- cell:03_secondary/c06 --> <!-- cell:03_secondary/c07 --> |

| Sample | Cells | Family alpha | Family critical value | Cells significant at the family level | Smallest adjusted p | Cell with the smallest adjusted p | Cells with raw p at most 0.05 (before correction; orientation only) |
|---|---|---|---|---|---|---|---|
| In sample, purged | 672 | 0.002 | 4.00 | 0 | 0.2705 | Bitcoin, 1-month, lag 6, d1 | 22 |
| Out of sample from 2019 | 672 | 0.002 | 4.33 | 0 | 0.3724 | Bitcoin, 1-month, lag 5, d6 | 92 |
| Full sample | 672 | 0.002 | 4.29 | 0 | 0.0635 | Bitcoin, 1-month, lag 6, d1 | 205 |

<!-- file:research/phase2/protocol.toml --> <!-- cell:03_secondary/c05 --> <!-- cell:03_secondary/c06 --> <!-- cell:03_secondary/c07 -->

The same family by lag, so that every lag is visible:

| Lag (months) | Sample | Cells | Significant at the family level | Effects at or above the minimum detectable correlation excluded | Not determined | Smallest adjusted p |
|---|---|---|---|---|---|---|
| 1 | In sample, purged | 112 | 0 | 70 | 42 | 0.6891 |
| 1 | Out of sample from 2019 | 112 | 0 | 57 | 55 | 0.3775 |
| 1 | Full sample | 112 | 0 | 85 | 27 | 0.3030 |
| 2 | In sample, purged | 112 | 0 | 69 | 43 | 0.8483 |
| 2 | Out of sample from 2019 | 112 | 0 | 70 | 42 | 0.7130 |
| 2 | Full sample | 112 | 0 | 90 | 22 | 0.4064 |
| 3 | In sample, purged | 112 | 0 | 67 | 45 | 0.9920 |
| 3 | Out of sample from 2019 | 112 | 0 | 70 | 42 | 0.5728 |
| 3 | Full sample | 112 | 0 | 90 | 22 | 0.4594 |
| 4 | In sample, purged | 112 | 0 | 66 | 46 | 0.8337 |
| 4 | Out of sample from 2019 | 112 | 0 | 66 | 46 | 0.3959 |
| 4 | Full sample | 112 | 0 | 91 | 21 | 0.3236 |
| 5 | In sample, purged | 112 | 0 | 65 | 47 | 0.8426 |
| 5 | Out of sample from 2019 | 112 | 0 | 73 | 39 | 0.3724 |
| 5 | Full sample | 112 | 0 | 97 | 15 | 0.3171 |
| 6 | In sample, purged | 112 | 0 | 61 | 51 | 0.2705 |
| 6 | Out of sample from 2019 | 112 | 0 | 70 | 42 | 0.4810 |
| 6 | Full sample | 112 | 0 | 92 | 20 | 0.0635 |

<!-- file:research/phase2/protocol.toml --> <!-- cell:03_secondary/c05 --> <!-- cell:03_secondary/c06 --> <!-- cell:03_secondary/c07 -->

Cells with a raw resampling p at or below the orientation threshold are counted only to show how many cells look interesting before correction; they are not findings. The family-wise correction is the decision rule. Every cell, with its label, is in Appendices B and C.

## Sub-samples and sensitivities

These are descriptive companions of family P; they are reported next to the verdict and cannot create a pass.

- The excluded range runs from 2020-03<!-- cell:04_robustness/c02 --> to 2022-12<!-- cell:04_robustness/c02 -->.
- Why: it is the distortion range of the frozen index, from the prototype's distortion diagnostic (brief phase 1).
- The four sub-samples are listed in the table, in the order of the protocol.

French US is a stand-in for the S&P 500, not the S&P 500.
| Sub-sample (family P) | Return months resampled | Resampling block (months) | Prints (N) at horizon 1 / 3 / 6 / 12 | Family critical value | Cells significant at the family level | Effects at or above the minimum detectable correlation excluded | Not determined | Smallest adjusted p | Cell with the smallest adjusted p |
|---|---|---|---|---|---|---|---|---|---|
| Out of sample, excluded range removed | 2019-03 to 2026-09 | 6 | 57 / 55 / 52 / 46 | 2.590 | 0 | 15 | 13 | 0.4713 | French Japan, 12-month, lag 0, level |
| Full sample, excluded range removed | 2014-03 to 2026-09 | 6 | 117 / 115 / 112 / 106 | 2.739 | 0 | 21 | 7 | 0.7484 | French Japan, 12-month, lag 0, level |
| Prints before the excluded range | 2014-03 to 2021-09 | 6 | 74 / 74 / 74 / 74 | 2.658 | 0 | 23 | 5 | 0.9304 | French US (stand-in), 6-month, lag 0, level |
| Prints from the excluded range on | 2020-05 to 2026-09 | 6 | 77 / 75 / 72 / 66 | 2.567 | 0 | 12 | 16 | 0.4700 | French North America, 1-month, lag 0, level |

<!-- file:research/phase2/protocol.toml --> <!-- cell:04_robustness/c03 --> <!-- cell:01_panel/c02 -->

The sensitivities change one setting at a time: the unpurged in-sample split, and resampling blocks of 3, 12<!-- cell:04_robustness/c04 --> months in place of the protocol's.

French US is a stand-in for the S&P 500, not the S&P 500.
| Sensitivity (family P) | Resampling block (months) | Prints (N) at horizon 1 / 3 / 6 / 12 | Family critical value | Cells significant at the family level | Effects at or above the minimum detectable correlation excluded | Not determined | Smallest adjusted p | Cell with the smallest adjusted p |
|---|---|---|---|---|---|---|---|---|
| Unpurged in-sample split, protocol block | 6 | 60 / 60 / 60 / 60 | 2.673 | 0 | 24 | 4 | 0.9579 | French US (stand-in), 6-month, lag 0, level |
| In sample, purged, block of 3 | 3 | 58 / 56 / 53 / 47 | 2.640 | 0 | 23 | 5 | 0.8177 | Bitcoin, 12-month, lag 0, level |
| Full sample, block of 3 | 3 | 151 / 149 / 146 / 140 | 2.694 | 0 | 19 | 9 | 0.4478 | French North America, 1-month, lag 0, level |
| In sample, purged, block of 12 | 12 | 58 / 56 / 53 / 47 | 2.621 | 0 | 23 | 5 | 0.8580 | French Asia Pacific ex Japan, 1-month, lag 0, level |
| Full sample, block of 12 | 12 | 151 / 149 / 146 / 140 | 2.638 | 0 | 17 | 11 | 0.3159 | French North America, 1-month, lag 0, level |

<!-- file:research/phase2/protocol.toml --> <!-- cell:04_robustness/c04 --> <!-- cell:01_panel/c02 -->

Bitcoin month-ends were also moved one day earlier.

- The daily file's SHA-256 digest is 56ab5fbfdefdfc2e70958267d40e357487983285b4b0a8f7f242151eb8fc4197<!-- cell:04_robustness/c05 -->.
- It equals the freeze manifest's entry: yes<!-- cell:04_robustness/c05 -->.
- Bitcoin monthly returns that changed under the shift: 154<!-- cell:04_robustness/c05 -->.

| Sample | Horizon (months) | Prints (N) | r, month-end one day earlier | r, frozen construction | Adjusted p, one day earlier | Adjusted p, frozen construction | Label, one day earlier | Label, frozen construction |
|---|---|---|---|---|---|---|---|---|
| Full sample | 1 | 151 | 0.085 | 0.087 | 0.9070 | 0.9061 | effects at or above 0.35 excluded | effects at or above 0.35 excluded |
| Full sample | 3 | 149 | 0.090 | 0.094 | 0.9713 | 0.9670 | effects at or above 0.50 excluded | effects at or above 0.50 excluded |
| Full sample | 6 | 146 | 0.018 | 0.018 | 0.9999 | 0.9999 | effects at or above 0.65 excluded | effects at or above 0.65 excluded |
| Full sample | 12 | 140 | -0.213 | -0.211 | 0.9327 | 0.9345 | effects at or above 0.80 excluded | effects at or above 0.80 excluded |
| Out of sample from 2019 | 1 | 91 | 0.084 | 0.086 | 0.9690 | 0.9680 | effects at or above 0.40 excluded | effects at or above 0.40 excluded |
| Out of sample from 2019 | 3 | 89 | 0.076 | 0.080 | 0.9967 | 0.9968 | effects at or above 0.60 excluded | effects at or above 0.60 excluded |
| Out of sample from 2019 | 6 | 86 | 0.091 | 0.094 | 0.9967 | 0.9968 | effects at or above 0.75 excluded | effects at or above 0.75 excluded |
| Out of sample from 2019 | 12 | 80 | -0.167 | -0.165 | 0.9967 | 0.9968 | effects at or above 0.95 excluded | effects at or above 0.95 excluded |

<!-- file:research/phase2/protocol.toml --> <!-- cell:04_robustness/c05 -->

No sub-sample or sensitivity run has a cell significant at its family level (see the column of significant cells), and none of them can change the evidence bar.

## Size distortion and the Stambaugh channel

Two things can make tests on persistent predictors and overlapping returns over-reject: overlapping windows, and a predictor whose innovations are correlated with returns (the Stambaugh channel). The Newey-West interval is known to over-reject here, which is why it is only a comparison column. The table below gives the correlation between the index level's AR(1) innovation and the same-month return, per target; it is a descriptive diagnostic, in no family and with no interval because none was pre-registered.

- The level's AR(1) coefficient, over 152<!-- cell:05_diagnostics/c03 --> innovations, is 0.9416<!-- cell:05_diagnostics/c03 -->.
- The innovation correlation for French US (the stand-in) is -0.032<!-- cell:05_diagnostics/c03 -->; for Bitcoin it is +0.023<!-- cell:05_diagnostics/c03 -->.

French US is a stand-in for the S&P 500, not the S&P 500.
| Target | AR(1) coefficient of the index level | Correlation of the level's AR(1) innovation with the same-month return | Innovations (N) |
|---|---|---|---|
| French US (stand-in) | 0.9416 | -0.032 | 152 |
| French Developed | 0.9416 | -0.022 | 152 |
| French Europe | 0.9416 | -0.004 | 152 |
| French Japan | 0.9416 | +0.072 | 152 |
| French Asia Pacific ex Japan | 0.9416 | -0.082 | 152 |
| French North America | 0.9416 | -0.036 | 152 |
| Bitcoin | 0.9416 | +0.023 | 152 |

<!-- cell:05_diagnostics/c03 --> <!-- file:research/phase2/protocol.toml --> <!-- cell:01_panel/c02 -->

Next to it, copied from the pinned design simulations (synthetic data; planning numbers, not validation results; 400<!-- cell:05_diagnostics/c04 --> replications per row), are the sizes of the three interval or test columns at innovation correlations of 0.0, -0.4, -0.8<!-- cell:05_diagnostics/c04 -->. A correct test has size near its nominal level.

| Prints (N) | Innovation correlation | Horizon (months) | Hodrick 1B size | Resampling test size | Newey-West size (known to over-reject) | Replications |
|---|---|---|---|---|---|---|
| 47 | 0.0 | 1 | 0.0350 | 0.0400 | 0.0800 | 400 |
| 47 | 0.0 | 3 | 0.0425 | 0.0525 | 0.1450 | 400 |
| 47 | 0.0 | 6 | 0.0450 | 0.0525 | 0.2700 | 400 |
| 47 | 0.0 | 12 | 0.0575 | 0.0425 | 0.4375 | 400 |
| 47 | -0.4 | 1 | 0.0475 | 0.0475 | 0.0750 | 400 |
| 47 | -0.4 | 3 | 0.0600 | 0.0700 | 0.2050 | 400 |
| 47 | -0.4 | 6 | 0.0725 | 0.0850 | 0.3100 | 400 |
| 47 | -0.4 | 12 | 0.0575 | 0.0650 | 0.3800 | 400 |
| 47 | -0.8 | 1 | 0.0775 | 0.0750 | 0.1075 | 400 |
| 47 | -0.8 | 3 | 0.0700 | 0.0975 | 0.2525 | 400 |
| 47 | -0.8 | 6 | 0.0675 | 0.1225 | 0.3725 | 400 |
| 47 | -0.8 | 12 | 0.0725 | 0.1250 | 0.5350 | 400 |
| 93 | 0.0 | 1 | 0.0550 | 0.0425 | 0.0775 | 400 |
| 93 | 0.0 | 3 | 0.0400 | 0.0500 | 0.1250 | 400 |
| 93 | 0.0 | 6 | 0.0500 | 0.0475 | 0.1775 | 400 |
| 93 | 0.0 | 12 | 0.0700 | 0.0700 | 0.2750 | 400 |
| 93 | -0.4 | 1 | 0.0550 | 0.0600 | 0.0750 | 400 |
| 93 | -0.4 | 3 | 0.0400 | 0.0350 | 0.1175 | 400 |
| 93 | -0.4 | 6 | 0.0700 | 0.0650 | 0.1950 | 400 |
| 93 | -0.4 | 12 | 0.0625 | 0.0850 | 0.2975 | 400 |
| 93 | -0.8 | 1 | 0.0750 | 0.0950 | 0.1150 | 400 |
| 93 | -0.8 | 3 | 0.0800 | 0.0925 | 0.1950 | 400 |
| 93 | -0.8 | 6 | 0.0825 | 0.0925 | 0.2425 | 400 |
| 93 | -0.8 | 12 | 0.0700 | 0.1025 | 0.3400 | 400 |

<!-- cell:05_diagnostics/c04 -->

## Bitcoin cross-check

The Bitcoin series is Coin Metrics Community PriceUSD. As a private cross-check only, never a target and never in a family, its month-end log returns were compared with the Coinbase series CBBTCUSD held at the Federal Reserve Bank of St. Louis; only summary statistics are kept. Scope, as the protocol states it: "a data-quality check of the Bitcoin construction, not a statistic of the index<!-- file:research/phase2/protocol.toml -->".

- Correlation of the month-end log returns: 0.9983<!-- cell:01_panel/c06 -->.
- Largest absolute difference: 0.0534<!-- cell:01_panel/c06 -->, in 2015-01<!-- cell:01_panel/c06 -->.
- Median absolute difference: 0.0023<!-- cell:01_panel/c06 -->.
- Common months compared: 142<!-- cell:01_panel/c06 -->, 2015-01<!-- cell:01_panel/c06 --> to 2026-10<!-- cell:01_panel/c06 -->.
- Verdict recorded when the freeze was written: outside tolerance<!-- cell:01_panel/c06 -->.

| Statistic | Value | Pre-registered limit | Within the limit |
|---|---|---|---|
| Correlation of month-end log returns | 0.9983 | at least 0.99 | yes |
| Largest absolute difference (month 2015-01) | 0.0534 | at most 0.05 | no |
| Median absolute difference | 0.0023 | at most 0.01 | yes |
| Months compared | 142 | - | - |
| Months with a difference over 0.05 | 1 | - | - |
| Alternative convention (PriceUSD value stamped on the first day of the next month): correlation | 0.9819 | at least 0.99 | no |
| Alternative convention: largest absolute difference (month 2018-02) | 0.1690 | at most 0.05 | no |

<!-- cell:01_panel/c06 -->

The protocol records the outcome as: "outside tolerance: over the common months the maximum absolute difference of month-end log returns is 0.0534 against the 0.05 limit, in one month only (2015-01, the first common month); the correlation (0.9983) and the median absolute difference (0.0023) are within tolerance; the tolerance was fixed before the data were seen and is NOT loosened here; an owner decision on the documented convention is open (reported at G3, not taken in this file)<!-- file:research/phase2/protocol.toml -->"

The Spearman rank correlation for every Bitcoin cell is in the last column of the appendices; it is a robustness column and never a decision statistic.

## Band variant (v1.1 candidate, descriptive)

The protocol's role for it: "D-07: descriptive only; no test, in no family, no effect on the evidence bar or on the frozen run<!-- file:research/phase2/protocol.toml -->". The variant is the empirical-percentile band proposal carried from G2 (K68); it is descriptive only here and is not adopted. Adopting it would be a new methodology version with a full recompute and an overlap period.

- Bands recomputed from the level equal the frozen history's band column: yes<!-- cell:05_diagnostics/c02 -->, for 153<!-- cell:05_diagnostics/c02 --> prints.
- The frozen edges are 16.0, 31.0, 69.0, 84.0<!-- cell:05_diagnostics/c02 -->.
- The bootstrap uses 2000<!-- cell:05_diagnostics/c05 --> resamples in blocks of 12<!-- cell:05_diagnostics/c05 --> months; the statistic is mean forward return at lag 0 by band<!-- cell:05_diagnostics/c05 -->.

The table counts the prints in each band under the frozen edges and under the percentile edges, per horizon. Every band holds at least one print in every configuration, but the Expanding band holds very few under the frozen edges, so its bootstrap intervals are fragile and are not interpreted.

| Configuration | Horizon (months) | Prints (N) | Band edges | Prints in Crunch | Prints in Tightening | Prints in Neutral | Prints in Expanding | Prints in Abundant |
|---|---|---|---|---|---|---|---|---|
| Frozen band edges, all prints | 1 | 151 | 16.0, 31.0, 69.0, 84.0 | 55 | 35 | 40 | 3 | 18 |
| Frozen band edges, all prints | 3 | 149 | 16.0, 31.0, 69.0, 84.0 | 55 | 35 | 38 | 3 | 18 |
| Frozen band edges, all prints | 6 | 146 | 16.0, 31.0, 69.0, 84.0 | 55 | 35 | 35 | 3 | 18 |
| Frozen band edges, all prints | 12 | 140 | 16.0, 31.0, 69.0, 84.0 | 55 | 34 | 30 | 3 | 18 |
| Frozen band edges, out-of-sample prints | 1 | 91 | 16.0, 31.0, 69.0, 84.0 | 31 | 17 | 24 | 1 | 18 |
| Frozen band edges, out-of-sample prints | 3 | 89 | 16.0, 31.0, 69.0, 84.0 | 31 | 17 | 22 | 1 | 18 |
| Frozen band edges, out-of-sample prints | 6 | 86 | 16.0, 31.0, 69.0, 84.0 | 31 | 17 | 19 | 1 | 18 |
| Frozen band edges, out-of-sample prints | 12 | 80 | 16.0, 31.0, 69.0, 84.0 | 31 | 16 | 14 | 1 | 18 |
| Percentile band edges from the purged in-sample scores, out-of-sample prints | 1 | 91 | 3.5, 10.5, 30.3, 40.1 | 13 | 12 | 23 | 9 | 34 |
| Percentile band edges from the purged in-sample scores, out-of-sample prints | 3 | 89 | 5.9, 12.6, 31.7, 40.5 | 18 | 8 | 23 | 7 | 33 |
| Percentile band edges from the purged in-sample scores, out-of-sample prints | 6 | 86 | 7.0, 15.0, 32.9, 40.5 | 21 | 9 | 20 | 6 | 30 |
| Percentile band edges from the purged in-sample scores, out-of-sample prints | 12 | 80 | 7.8, 16.8, 34.3, 45.3 | 23 | 10 | 17 | 2 | 28 |

<!-- cell:05_diagnostics/c02 --> <!-- cell:05_diagnostics/c05 -->

The mean forward 12-month log return by band under the frozen edges follows, with the moving-block bootstrap interval. The other configurations and horizons are in the results file. A band with few prints has a degenerate or undefined interval in many resamples.

French US is a stand-in for the S&P 500, not the S&P 500.
| Target | Band | Prints in the band | Mean forward 12-month log return | 95% moving-block bootstrap interval | Resamples in which the band had a print |
|---|---|---|---|---|---|
| French US (stand-in) | Crunch | 55 | 0.133 | 0.078 to 0.190 | 2000 |
| French US (stand-in) | Tightening | 34 | 0.140 | 0.096 to 0.190 | 2000 |
| French US (stand-in) | Neutral | 30 | 0.102 | -0.001 to 0.177 | 2000 |
| French US (stand-in) | Expanding | 3 | 0.018 | -0.192 to 0.125 | 1841 |
| French US (stand-in) | Abundant | 18 | 0.138 | -0.154 to 0.372 | 1873 |
| French Developed | Crunch | 55 | 0.100 | 0.046 to 0.158 | 2000 |
| French Developed | Tightening | 34 | 0.118 | 0.059 to 0.172 | 2000 |
| French Developed | Neutral | 30 | 0.086 | -0.003 to 0.160 | 2000 |
| French Developed | Expanding | 3 | -0.032 | -0.217 to 0.062 | 1841 |
| French Developed | Abundant | 18 | 0.117 | -0.176 to 0.358 | 1873 |
| French Europe | Crunch | 55 | 0.061 | 0.006 to 0.126 | 2000 |
| French Europe | Tightening | 34 | 0.092 | 0.007 to 0.172 | 2000 |
| French Europe | Neutral | 30 | 0.065 | -0.010 to 0.140 | 2000 |
| French Europe | Expanding | 3 | -0.128 | -0.296 to -0.041 | 1841 |
| French Europe | Abundant | 18 | 0.091 | -0.261 to 0.368 | 1873 |
| French Japan | Crunch | 55 | 0.082 | 0.028 to 0.139 | 2000 |
| French Japan | Tightening | 34 | 0.111 | 0.034 to 0.177 | 2000 |
| French Japan | Neutral | 30 | 0.104 | 0.006 to 0.179 | 2000 |
| French Japan | Expanding | 3 | -0.008 | -0.281 to 0.144 | 1841 |
| French Japan | Abundant | 18 | -0.002 | -0.239 to 0.222 | 1873 |
| French Asia Pacific ex Japan | Crunch | 55 | 0.014 | -0.048 to 0.086 | 2000 |
| French Asia Pacific ex Japan | Tightening | 34 | 0.092 | 0.006 to 0.160 | 2000 |
| French Asia Pacific ex Japan | Neutral | 30 | 0.056 | -0.013 to 0.129 | 2000 |
| French Asia Pacific ex Japan | Expanding | 3 | -0.072 | -0.253 to 0.021 | 1841 |
| French Asia Pacific ex Japan | Abundant | 18 | 0.078 | -0.158 to 0.349 | 1873 |
| French North America | Crunch | 55 | 0.125 | 0.068 to 0.182 | 2000 |
| French North America | Tightening | 34 | 0.134 | 0.087 to 0.184 | 2000 |
| French North America | Neutral | 30 | 0.096 | 0.001 to 0.171 | 2000 |
| French North America | Expanding | 3 | 0.013 | -0.181 to 0.111 | 1841 |
| French North America | Abundant | 18 | 0.145 | -0.144 to 0.376 | 1873 |
| Bitcoin | Crunch | 55 | 0.611 | 0.380 to 0.960 | 2000 |
| Bitcoin | Tightening | 34 | 0.581 | 0.060 to 1.130 | 2000 |
| Bitcoin | Neutral | 30 | 0.105 | -0.540 to 0.896 | 2000 |
| Bitcoin | Expanding | 3 | -0.837 | -1.098 to -0.685 | 1841 |
| Bitcoin | Abundant | 18 | 0.453 | -0.751 to 1.499 | 1873 |

<!-- cell:05_diagnostics/c02 --> <!-- cell:05_diagnostics/c05 --> <!-- file:research/phase2/protocol.toml --> <!-- cell:01_panel/c02 -->

Nothing here is a test: no family, no p-value, no effect on the evidence bar or on the frozen run.

## Proposed disclaimer wording

The standing sentence, carried on every response until G3: "The index has not been shown to forecast returns.<!-- file:research/phase2/disclaimer.toml -->"

The proposed sentence, computed by the pre-registered wording rule from the verdict above: "The index has not been shown to forecast returns.<!-- file:research/phase2/disclaimer.toml -->"

The sentence in force now: "The index has not been shown to forecast returns.<!-- file:research/phase2/disclaimer.toml -->"

The rule, in the protocol's words: "proposed equals standing unless the evidence bar is met; if met, proposed is template_met filled for every passing P cell, joined with '; '<!-- file:research/phase2/protocol.toml -->". When the bar is met, the proposal is filled from this template: "In a pre-registered test the index level was followed by {direction} {horizon}-month {target_label} returns, in sample and out of sample from 2019; this is a statistical association in past data, not a reliable forecast.<!-- file:research/phase2/protocol.toml -->"

The evidence bar is not met<!-- cell:02_primary/c08 -->, so the proposal equals the standing sentence and the results as they stand cannot justify weaker wording. This is a proposal for the owner to approve or leave at G3. Nothing is adopted here; the change, if the owner makes it, is one edit of the `in_force` key in `research/phase2/disclaimer.toml`.

## Assumptions and limitations

- **Current vintage, and the Final-versus-Preliminary value.** The stored history is the current vintage. Using the value for month M on its Preliminary date presumes that value equalled the later, revised one. Several inputs, and the rolling yardstick built from them, are revised after first publication. The lag 1 companion, whose first return month follows the Final date, is the bound on this: its cells stay legitimate if the Final value is the predictor. The protocol states the limit in its own words: "the stored history is the current vintage: the value of month M used on the Preliminary date presumes it equalled the later, revised value (Final-versus-Preliminary), and the weights of the foreign-currency legs are constant 2025 means applied to all history; both are stated beside every table, and the lag 1 companion is the cells that stay legitimate if the Final value is the predictor<!-- file:research/phase2/protocol.toml -->"
- **Constant weights.** The foreign-currency legs use constant 2025 mean weights for all history, as the frozen methodology fixes them; the relative weights in earlier years therefore use later relative sizes. This cannot be changed in this phase; a change is a new version.
- **Overlapping horizons and effective sample size.** Windows of 3, 6 and 12 months overlap; the effective number of observations is far below the print count (see the table in "What the data can detect"). The resampling test and the Hodrick interval allow for this; the Newey-West interval is known to over-reject.
- **The Stambaugh channel.** A persistent predictor whose innovations are correlated with returns can make tests over-reject; the diagnostic and the design simulations are reported, not corrected for.
- **One regime set.** The prints begin in 2014, so the history is one run of market conditions with few distinct episodes, and it holds one pronounced stretch of index movement, the range 2020-03<!-- cell:04_robustness/c02 --> to 2022-12<!-- cell:04_robustness/c02 --> that the protocol removes in its sub-samples. The effective sample size, not the print count, is the size of the evidence.
- **Real release dates.** The Preliminary date is computed from the methodology's calendar and the prototype's mode rules (brief phase 1); a real publication can fall after that date, and returns in the gap would then not be a clean target. The lag 1 companion bounds this too.
- **Bitcoin against equity month-ends.** Bitcoin trades every day and is stamped at the last calendar day of the month; the equity files are month-end values of their own calendars. The one-day-earlier shift above is the sensitivity.
- **French developed-market source data.** The library page describes the developed-market files as built from MSCI data until 2006 and Bloomberg data from 2007, as read when the sources were chosen and not re-verified here. D-02 left out MSCI's own series because its terms bar deriving data or indices. Whether that bears on the French files is not established.
- **Licences, not verified.** The French library's terms were not found; the licence is recorded as unverified. The Coin Metrics credit and licence wording was not found either (the terms page redirected to a host that was not followed). Both are open, for the owner.
- **What was not run.** Pillar-level predictors, other targets, the S&P 500 itself and any real-time vintage of the index were not run (D-02, D-03, D-04). Index levels were never regressed against price or index levels; only forward cumulative log returns are targets.

## Sources and modifications

Kenneth R. French Data Library (Tuck School of Business at Dartmouth, mba.tuck.dartmouth.edu): monthly value-weighted market files in US dollars for six regions, namely the US research factors, Developed, Europe, Japan, Asia Pacific ex Japan and North America (the Developed ex US file is not used). The library page ends with the notice "Copyright", then a year that a page script writes at display time, then the names "Eugene F. Fama and Kenneth R. French". No terms-of-use statement was found in the visible text of the library page or of the Developed Markets details page, so the licence is recorded as unverified. The only other rights wording seen is inside an HTML comment in the page source, about the site's images and code: "All images and code are property of Ken French. Use in part or whole is illegal -- except by permission of Ken French or Dimensional Fund Advisors". Total monthly returns were built as Mkt-RF plus RF from the two columns of the same file and converted to log returns; they are modified information. The Developed Markets details page states that returns are in US dollars, include dividends and capital gains, and are not continuously compounded, and that the market factor is a region's value-weight market return minus the US one-month T-bill rate.

Coin Metrics (Community Network Data, `PriceUSD`, daily, Bitcoin, from the community API): the Coin Metrics credit and licence wording was not found: the terms page request answered with a redirect to another host (www.talos.com), which was not followed, so the credit and licence stay unverified and are flagged for the owner (K29). Monthly log returns derived from `PriceUSD` (the value stamped on the last calendar day of each month, which the catalogue defines as the price as of 00:00 UTC the following day) are modified information.

Federal Reserve Bank of St. Louis (FRED) and Coinbase: the series `CBBTCUSD` is used only as a private cross-check of the Bitcoin series. Its body is not stored; only summary statistics of the cross-check are kept. The series page reads "Copyright, 2018, Coinbase." and "Suggested Citation: Coinbase, Coinbase Bitcoin [CBBTCUSD], retrieved from FRED, Federal Reserve Bank of St. Louis; https://fred.stlouisfed.org/series/CBBTCUSD". This work is not endorsed or certified by the Federal Reserve Bank of St. Louis or by Coinbase.

The French US market return is a stand-in for the S&P 500, not the S&P 500 (D-03).

All values are current vintage: the files as published on the download date recorded in research/phase2/inputs/returns_freeze.json (D-15).

## Owner decisions needed at G3

Nothing below is decided in this document. Each item is open, for the owner.

- **The disclaimer wording.** Approve the results, and either keep the standing sentence or adopt the proposed wording. By the pre-registered rule the proposal equals the standing sentence. The change, if any, is one edit of `in_force`. Open, for the owner.
- **K24, K27 and K30.** Still open from G1: which HTTP client the service uses; the ICE terms and the dollar-index constant; FRED's plain-language line on data mining. They concern the service and its sources, not this validation, and are listed because K69 carries them. Open, for the owner.
- **The China items of K69 (K33, K56).** China M2 as a single source, and the PBOC total-assets time basis that rests on a BIS statement, are due for review at G3. This validation used the frozen history as it is. Open, for the owner.
- **K35.** The finding that two decided rows rest on readings the evidence changes. Open, for the owner.
- **The Bitcoin cross-check.** The largest absolute difference is 0.0534<!-- cell:01_panel/c06 --> against the pre-registered limit of 0.05<!-- cell:01_panel/c06 -->, in the month 2015-01<!-- cell:01_panel/c06 --> only; the correlation (0.9983<!-- cell:01_panel/c06 -->) and the median difference (0.0023<!-- cell:01_panel/c06 -->) are within their limits. The tolerance was fixed before the data were seen and is not loosened here; whether to accept the documented convention is open, for the owner.
- **Licence wording.** The Coin Metrics credit and licence wording is unverified. The French library's licence is unverified; the head comment in its page source, quoted under "Sources and modifications", concerns images and code, and whether it bears on the return files is not established. Open, for the owner.
- **The reading of the evidence bar.** The pinned reading divides the out-of-sample alpha by the number of survivors (Bonferroni over the survivors), which is the conservative first step of Holm applied to every survivor, rather than the full Holm sequence. It is pinned in the protocol; changing it is a protocol amendment. With no survivors it was not exercised here. Open, for the owner.
- **The union split span.** Every sample resamples one span that covers every family's longest window. For the descriptive samples of family P alone that span is slightly longer than P needs: the unpurged in-sample split's span ends in 2020-07<!-- cell:01_panel/c04 -->, although its prints end in 2018-12<!-- file:research/phase2/protocol.toml -->. It affects only descriptive companions. Open, for the owner.
- **The descriptive sample definitions.** The excluded range and the four sub-sample definitions are fixed in the protocol and are descriptive only. Open, for the owner.
- **Current vintage and constant weights.** The two limits stated under "Assumptions and limitations" cannot be removed without a new methodology version or a real-time history. Open, for the owner.
- **The Preliminary date.** It is computed as the same day of the following month for every print (2014-02-27<!-- cell:01_panel/c03 --> is the first); real release dates may fall later, and the lag 1 companion is the bound. Open, for the owner.
- **The v1.1 band candidate.** Described only; adoption would be a new methodology version. Deferred.
- **Further targets or predictors.** Any further target or predictor would be a new pre-registered amendment, not an edit.

## Appendix A: primary family, every cell

Every cell of family P. The first five columns are the cell id. Labels carry the minimum detectable correlation (MDC); French US is a stand-in for the S&P 500, not the S&P 500.

French US is a stand-in for the S&P 500, not the S&P 500.
| Family|Target|Horizon|Lag|Predictor | Target name | N, full | r, full | Hodrick 95% interval on r, full | Newey-West 95% interval on r, full (known to over-reject) | Adjusted p, full | Label, full | N, in sample | r, in sample | Adjusted p, in sample | Label, in sample | N, out of sample | r, out of sample | Adjusted p, out of sample | Label, out of sample | Spearman r, full (Bitcoin only) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| P|french_us|h1|l0|level | French US (stand-in) | 151 | 0.116 | -0.041 to 0.273 | -0.017 to 0.249 | 0.4025 | not determined (MDC 0.25) | 58 | 0.115 | 0.9550 | effects at or above 0.40 excluded | 91 | 0.125 | 0.6292 | not determined (MDC 0.30) | - |
| P|french_us|h3|l0|level | French US (stand-in) | 149 | 0.181 | -0.128 to 0.491 | -0.004 to 0.366 | 0.5923 | not determined (MDC 0.45) | 56 | 0.157 | 0.9877 | effects at or above 0.65 excluded | 89 | 0.190 | 0.8120 | not determined (MDC 0.55) | - |
| P|french_us|h6|l0|level | French US (stand-in) | 146 | 0.166 | -0.297 to 0.629 | -0.181 to 0.513 | 0.9061 | not determined (MDC 0.60) | 53 | 0.283 | 0.9408 | not determined (MDC 0.80) | 86 | 0.114 | 0.9968 | effects at or above 0.75 excluded | - |
| P|french_us|h12|l0|level | French US (stand-in) | 140 | -0.049 | -0.651 to 0.553 | -0.588 to 0.491 | 0.9988 | effects at or above 0.75 excluded | 47 | 0.193 | 0.9929 | not determined (MDC 0.85) | 80 | -0.147 | 0.9968 | effects at or above 0.90 excluded | - |
| P|french_developed|h1|l0|level | French Developed | 151 | 0.116 | -0.043 to 0.276 | -0.023 to 0.256 | 0.4418 | not determined (MDC 0.25) | 58 | 0.109 | 0.9749 | effects at or above 0.45 excluded | 91 | 0.121 | 0.6795 | not determined (MDC 0.30) | - |
| P|french_developed|h3|l0|level | French Developed | 149 | 0.173 | -0.133 to 0.478 | -0.031 to 0.376 | 0.6634 | not determined (MDC 0.45) | 56 | 0.093 | 0.9992 | effects at or above 0.65 excluded | 89 | 0.186 | 0.8333 | not determined (MDC 0.55) | - |
| P|french_developed|h6|l0|level | French Developed | 146 | 0.149 | -0.296 to 0.594 | -0.222 to 0.520 | 0.9345 | effects at or above 0.60 excluded | 53 | 0.039 | 0.9995 | effects at or above 0.80 excluded | 86 | 0.128 | 0.9936 | effects at or above 0.75 excluded | - |
| P|french_developed|h12|l0|level | French Developed | 140 | -0.021 | -0.581 to 0.539 | -0.560 to 0.518 | 0.9999 | effects at or above 0.75 excluded | 47 | 0.055 | 0.9995 | effects at or above 0.85 excluded | 80 | -0.111 | 0.9968 | effects at or above 0.90 excluded | - |
| P|french_europe|h1|l0|level | French Europe | 151 | 0.090 | -0.078 to 0.257 | -0.067 to 0.247 | 0.7764 | effects at or above 0.30 excluded | 58 | 0.031 | 0.9995 | effects at or above 0.45 excluded | 91 | 0.100 | 0.8639 | effects at or above 0.35 excluded | - |
| P|french_europe|h3|l0|level | French Europe | 149 | 0.116 | -0.181 to 0.413 | -0.111 to 0.343 | 0.9202 | effects at or above 0.50 excluded | 56 | -0.070 | 0.9995 | effects at or above 0.70 excluded | 89 | 0.149 | 0.9280 | effects at or above 0.55 excluded | - |
| P|french_europe|h6|l0|level | French Europe | 146 | 0.080 | -0.344 to 0.504 | -0.305 to 0.466 | 0.9921 | effects at or above 0.60 excluded | 53 | -0.239 | 0.9749 | effects at or above 0.80 excluded | 86 | 0.113 | 0.9968 | effects at or above 0.75 excluded | - |
| P|french_europe|h12|l0|level | French Europe | 140 | -0.006 | -0.541 to 0.529 | -0.540 to 0.527 | 0.9999 | effects at or above 0.75 excluded | 47 | -0.104 | 0.9995 | effects at or above 0.90 excluded | 80 | -0.055 | 0.9968 | effects at or above 0.95 excluded | - |
| P|french_japan|h1|l0|level | French Japan | 151 | 0.060 | -0.093 to 0.213 | -0.085 to 0.205 | 0.9345 | effects at or above 0.30 excluded | 58 | 0.135 | 0.9466 | effects at or above 0.45 excluded | 91 | 0.038 | 0.9968 | effects at or above 0.35 excluded | - |
| P|french_japan|h3|l0|level | French Japan | 149 | 0.067 | -0.206 to 0.341 | -0.161 to 0.296 | 0.9852 | effects at or above 0.45 excluded | 56 | 0.143 | 0.9929 | effects at or above 0.65 excluded | 89 | 0.028 | 0.9968 | effects at or above 0.60 excluded | - |
| P|french_japan|h6|l0|level | French Japan | 146 | 0.000 | -0.376 to 0.376 | -0.367 to 0.368 | 0.9999 | effects at or above 0.60 excluded | 53 | 0.025 | 0.9995 | effects at or above 0.80 excluded | 86 | -0.073 | 0.9968 | effects at or above 0.75 excluded | - |
| P|french_japan|h12|l0|level | French Japan | 140 | -0.192 | -0.666 to 0.282 | -0.691 to 0.307 | 0.9345 | effects at or above 0.75 excluded | 47 | 0.122 | 0.9994 | not determined (MDC 0.90) | 80 | -0.357 | 0.8639 | effects at or above 0.95 excluded | - |
| P|french_asia_pacific_ex_japan|h1|l0|level | French Asia Pacific ex Japan | 151 | 0.121 | -0.032 to 0.275 | -0.023 to 0.266 | 0.4280 | not determined (MDC 0.25) | 58 | 0.153 | 0.8738 | effects at or above 0.45 excluded | 91 | 0.124 | 0.6675 | effects at or above 0.35 excluded | - |
| P|french_asia_pacific_ex_japan|h3|l0|level | French Asia Pacific ex Japan | 149 | 0.184 | -0.095 to 0.463 | -0.038 to 0.406 | 0.5955 | not determined (MDC 0.45) | 56 | 0.159 | 0.9877 | effects at or above 0.65 excluded | 89 | 0.214 | 0.7164 | not determined (MDC 0.55) | - |
| P|french_asia_pacific_ex_japan|h6|l0|level | French Asia Pacific ex Japan | 146 | 0.217 | -0.203 to 0.637 | -0.151 to 0.585 | 0.7742 | not determined (MDC 0.60) | 53 | 0.088 | 0.9995 | effects at or above 0.80 excluded | 86 | 0.264 | 0.8333 | not determined (MDC 0.75) | - |
| P|french_asia_pacific_ex_japan|h12|l0|level | French Asia Pacific ex Japan | 140 | 0.106 | -0.421 to 0.633 | -0.340 to 0.552 | 0.9921 | effects at or above 0.75 excluded | 47 | 0.043 | 0.9995 | effects at or above 0.85 excluded | 80 | 0.089 | 0.9968 | effects at or above 0.90 excluded | - |
| P|french_north_america|h1|l0|level | French North America | 151 | 0.121 | -0.036 to 0.278 | -0.012 to 0.254 | 0.3499 | not determined (MDC 0.25) | 58 | 0.126 | 0.9284 | effects at or above 0.40 excluded | 91 | 0.127 | 0.5979 | not determined (MDC 0.30) | - |
| P|french_north_america|h3|l0|level | French North America | 149 | 0.193 | -0.118 to 0.504 | 0.008 to 0.378 | 0.5224 | not determined (MDC 0.45) | 56 | 0.167 | 0.9812 | effects at or above 0.65 excluded | 89 | 0.200 | 0.7684 | not determined (MDC 0.55) | - |
| P|french_north_america|h6|l0|level | French North America | 146 | 0.189 | -0.277 to 0.655 | -0.156 to 0.534 | 0.8411 | not determined (MDC 0.60) | 53 | 0.262 | 0.9552 | not determined (MDC 0.80) | 86 | 0.141 | 0.9869 | effects at or above 0.75 excluded | - |
| P|french_north_america|h12|l0|level | French North America | 140 | -0.012 | -0.615 to 0.591 | -0.547 to 0.523 | 0.9999 | effects at or above 0.75 excluded | 47 | 0.170 | 0.9966 | not determined (MDC 0.85) | 80 | -0.106 | 0.9968 | effects at or above 0.90 excluded | - |
| P|btc_coinmetrics|h1|l0|level | Bitcoin | 151 | 0.087 | -0.080 to 0.253 | -0.094 to 0.267 | 0.9061 | effects at or above 0.35 excluded | 58 | 0.110 | 0.9929 | effects at or above 0.55 excluded | 91 | 0.086 | 0.9680 | effects at or above 0.40 excluded | 0.065 |
| P|btc_coinmetrics|h3|l0|level | Bitcoin | 149 | 0.094 | -0.168 to 0.355 | -0.176 to 0.363 | 0.9670 | effects at or above 0.50 excluded | 56 | 0.153 | 0.9929 | effects at or above 0.70 excluded | 89 | 0.080 | 0.9968 | effects at or above 0.60 excluded | 0.050 |
| P|btc_coinmetrics|h6|l0|level | Bitcoin | 146 | 0.018 | -0.319 to 0.356 | -0.332 to 0.369 | 0.9999 | effects at or above 0.65 excluded | 53 | -0.106 | 0.9994 | effects at or above 0.80 excluded | 86 | 0.094 | 0.9968 | effects at or above 0.75 excluded | -0.068 |
| P|btc_coinmetrics|h12|l0|level | Bitcoin | 140 | -0.211 | -0.633 to 0.211 | -0.615 to 0.192 | 0.9345 | effects at or above 0.80 excluded | 47 | -0.428 | 0.8327 | effects at or above 0.90 excluded | 80 | -0.165 | 0.9968 | effects at or above 0.95 excluded | -0.178 |

<!-- file:research/phase2/protocol.toml --> <!-- cell:02_primary/c03 --> <!-- cell:02_primary/c04 --> <!-- cell:02_primary/c05 --> <!-- cell:01_panel/c02 -->

## Appendix B: family S1, every cell

Every cell of family S1 (the three index changes at lag 0).

French US is a stand-in for the S&P 500, not the S&P 500.
| Family|Target|Horizon|Lag|Predictor | Target name | N, full | r, full | Hodrick 95% interval on r, full | Newey-West 95% interval on r, full (known to over-reject) | Adjusted p, full | Label, full | N, in sample | r, in sample | Adjusted p, in sample | Label, in sample | N, out of sample | r, out of sample | Adjusted p, out of sample | Label, out of sample | Spearman r, full (Bitcoin only) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| S1|french_us|h1|l0|d1 | French US (stand-in) | 150 | 0.068 | -0.095 to 0.232 | -0.071 to 0.208 | 0.7238 | effects at or above 0.35 excluded | 57 | -0.018 | 1.0000 | effects at or above 0.55 excluded | 91 | 0.095 | 0.8303 | effects at or above 0.45 excluded | - |
| S1|french_us|h1|l0|d3 | French US (stand-in) | 148 | 0.136 | -0.032 to 0.303 | -0.012 to 0.283 | 0.4819 | not determined (MDC 0.30) | 55 | -0.091 | 0.9995 | effects at or above 0.50 excluded | 91 | 0.210 | 0.2508 | not determined (MDC 0.40) | - |
| S1|french_us|h1|l0|d6 | French US (stand-in) | 145 | 0.124 | -0.056 to 0.304 | -0.009 to 0.257 | 0.5562 | not determined (MDC 0.30) | 52 | -0.067 | 1.0000 | effects at or above 0.50 excluded | 91 | 0.180 | 0.4379 | not determined (MDC 0.40) | - |
| S1|french_us|h3|l0|d1 | French US (stand-in) | 148 | 0.167 | -0.041 to 0.376 | -0.003 to 0.338 | 0.4448 | not determined (MDC 0.35) | 55 | -0.095 | 0.9996 | effects at or above 0.55 excluded | 89 | 0.263 | 0.2341 | not determined (MDC 0.45) | - |
| S1|french_us|h3|l0|d3 | French US (stand-in) | 146 | 0.251 | -0.056 to 0.559 | 0.071 to 0.431 | 0.3485 | not determined (MDC 0.50) | 53 | -0.172 | 0.9986 | effects at or above 0.75 excluded | 89 | 0.397 | 0.1334 | not determined (MDC 0.60) | - |
| S1|french_us|h3|l0|d6 | French US (stand-in) | 143 | 0.276 | -0.084 to 0.635 | 0.079 to 0.472 | 0.3265 | not determined (MDC 0.55) | 50 | -0.044 | 1.0000 | effects at or above 0.80 excluded | 89 | 0.378 | 0.2517 | not determined (MDC 0.65) | - |
| S1|french_us|h6|l0|d1 | French US (stand-in) | 145 | 0.179 | -0.083 to 0.440 | -0.024 to 0.381 | 0.5322 | effects at or above 0.45 excluded | 52 | -0.090 | 1.0000 | effects at or above 0.65 excluded | 86 | 0.260 | 0.4336 | not determined (MDC 0.55) | - |
| S1|french_us|h6|l0|d3 | French US (stand-in) | 143 | 0.324 | -0.100 to 0.748 | 0.089 to 0.559 | 0.3112 | not determined (MDC 0.60) | 50 | -0.064 | 1.0000 | effects at or above 0.90 excluded | 86 | 0.435 | 0.2632 | not determined (MDC 0.75) | - |
| S1|french_us|h6|l0|d6 | French US (stand-in) | 140 | 0.436 | -0.084 to 0.957 | 0.207 to 0.666 | 0.1502 | not determined (MDC 0.70) | 47 | 0.144 | 1.0000 | effects at or above 0.95 excluded | 86 | 0.511 | 0.2664 | not determined (MDC 0.85) | - |
| S1|french_us|h12|l0|d1 | French US (stand-in) | 139 | 0.297 | -0.005 to 0.600 | 0.121 to 0.473 | 0.0821 | not determined (MDC 0.45) | 46 | 0.047 | 1.0000 | effects at or above 0.60 excluded | 80 | 0.368 | 0.2279 | not determined (MDC 0.65) | - |
| S1|french_us|h12|l0|d3 | French US (stand-in) | 137 | 0.434 | -0.041 to 0.909 | 0.210 to 0.658 | 0.1527 | not determined (MDC 0.70) | 44 | 0.142 | 1.0000 | effects at or above 0.85 excluded | 80 | 0.525 | 0.3609 | not determined (MDC 0.90) | - |
| S1|french_us|h12|l0|d6 | French US (stand-in) | 134 | 0.510 | -0.044 to 1.064 | 0.311 to 0.709 | 0.1793 | not determined (MDC 0.80) | 41 | 0.355 | 0.9828 | not determined (MDC not reached) | 80 | 0.547 | 0.5409 | not determined (MDC not reached) | - |
| S1|french_developed|h1|l0|d1 | French Developed | 150 | 0.080 | -0.088 to 0.247 | -0.061 to 0.220 | 0.7238 | effects at or above 0.35 excluded | 57 | 0.047 | 1.0000 | effects at or above 0.55 excluded | 91 | 0.085 | 0.8304 | effects at or above 0.45 excluded | - |
| S1|french_developed|h1|l0|d3 | French Developed | 148 | 0.140 | -0.029 to 0.308 | -0.006 to 0.285 | 0.4857 | effects at or above 0.35 excluded | 55 | 0.006 | 1.0000 | effects at or above 0.50 excluded | 91 | 0.177 | 0.4960 | not determined (MDC 0.40) | - |
| S1|french_developed|h1|l0|d6 | French Developed | 145 | 0.119 | -0.059 to 0.298 | -0.014 to 0.253 | 0.6263 | effects at or above 0.35 excluded | 52 | -0.041 | 1.0000 | effects at or above 0.55 excluded | 91 | 0.161 | 0.5952 | not determined (MDC 0.40) | - |
| S1|french_developed|h3|l0|d1 | French Developed | 148 | 0.165 | -0.038 to 0.368 | -0.007 to 0.336 | 0.4857 | effects at or above 0.40 excluded | 55 | 0.014 | 1.0000 | effects at or above 0.55 excluded | 89 | 0.214 | 0.5162 | effects at or above 0.50 excluded | - |
| S1|french_developed|h3|l0|d3 | French Developed | 146 | 0.246 | -0.045 to 0.537 | 0.071 to 0.421 | 0.4036 | not determined (MDC 0.50) | 53 | -0.055 | 1.0000 | effects at or above 0.75 excluded | 89 | 0.343 | 0.3138 | not determined (MDC 0.60) | - |
| S1|french_developed|h3|l0|d6 | French Developed | 143 | 0.255 | -0.097 to 0.606 | 0.045 to 0.464 | 0.4493 | not determined (MDC 0.55) | 50 | -0.057 | 1.0000 | effects at or above 0.80 excluded | 89 | 0.351 | 0.3609 | not determined (MDC 0.65) | - |
| S1|french_developed|h6|l0|d1 | French Developed | 145 | 0.163 | -0.082 to 0.407 | -0.028 to 0.353 | 0.6110 | effects at or above 0.45 excluded | 52 | -0.038 | 1.0000 | effects at or above 0.65 excluded | 86 | 0.224 | 0.6124 | not determined (MDC 0.55) | - |
| S1|french_developed|h6|l0|d3 | French Developed | 143 | 0.293 | -0.107 to 0.694 | 0.063 to 0.524 | 0.4406 | not determined (MDC 0.60) | 50 | -0.066 | 1.0000 | effects at or above 0.85 excluded | 86 | 0.398 | 0.3789 | not determined (MDC 0.75) | - |
| S1|french_developed|h6|l0|d6 | French Developed | 140 | 0.385 | -0.124 to 0.894 | 0.133 to 0.637 | 0.2978 | not determined (MDC 0.70) | 47 | 0.021 | 1.0000 | effects at or above 0.95 excluded | 86 | 0.482 | 0.3518 | not determined (MDC 0.85) | - |
| S1|french_developed|h12|l0|d1 | French Developed | 139 | 0.290 | -0.003 to 0.584 | 0.135 to 0.445 | 0.1024 | not determined (MDC 0.45) | 46 | 0.069 | 1.0000 | effects at or above 0.60 excluded | 80 | 0.351 | 0.2859 | not determined (MDC 0.65) | - |
| S1|french_developed|h12|l0|d3 | French Developed | 137 | 0.423 | -0.039 to 0.885 | 0.214 to 0.632 | 0.1793 | not determined (MDC 0.70) | 44 | 0.149 | 0.9999 | effects at or above 0.85 excluded | 80 | 0.507 | 0.4089 | not determined (MDC 0.90) | - |
| S1|french_developed|h12|l0|d6 | French Developed | 134 | 0.492 | -0.056 to 1.039 | 0.278 to 0.705 | 0.2288 | not determined (MDC 0.80) | 41 | 0.285 | 0.9975 | not determined (MDC not reached) | 80 | 0.537 | 0.5600 | not determined (MDC not reached) | - |
| S1|french_europe|h1|l0|d1 | French Europe | 150 | 0.084 | -0.084 to 0.251 | -0.055 to 0.222 | 0.7238 | effects at or above 0.35 excluded | 57 | 0.110 | 0.9994 | effects at or above 0.55 excluded | 91 | 0.065 | 0.8304 | effects at or above 0.45 excluded | - |
| S1|french_europe|h1|l0|d3 | French Europe | 148 | 0.133 | -0.040 to 0.306 | -0.021 to 0.288 | 0.5981 | effects at or above 0.35 excluded | 55 | 0.102 | 0.9995 | effects at or above 0.55 excluded | 91 | 0.132 | 0.7487 | effects at or above 0.40 excluded | - |
| S1|french_europe|h1|l0|d6 | French Europe | 145 | 0.099 | -0.075 to 0.273 | -0.038 to 0.236 | 0.6575 | effects at or above 0.35 excluded | 52 | -0.021 | 1.0000 | effects at or above 0.55 excluded | 91 | 0.127 | 0.7608 | effects at or above 0.40 excluded | - |
| S1|french_europe|h3|l0|d1 | French Europe | 148 | 0.138 | -0.056 to 0.331 | -0.033 to 0.308 | 0.6500 | effects at or above 0.40 excluded | 55 | 0.108 | 0.9995 | effects at or above 0.55 excluded | 89 | 0.135 | 0.7782 | effects at or above 0.50 excluded | - |
| S1|french_europe|h3|l0|d3 | French Europe | 146 | 0.213 | -0.048 to 0.474 | 0.028 to 0.398 | 0.5838 | effects at or above 0.55 excluded | 53 | 0.056 | 1.0000 | effects at or above 0.80 excluded | 89 | 0.252 | 0.7026 | effects at or above 0.65 excluded | - |
| S1|french_europe|h3|l0|d6 | French Europe | 143 | 0.193 | -0.135 to 0.521 | -0.029 to 0.415 | 0.6575 | effects at or above 0.55 excluded | 50 | -0.088 | 1.0000 | effects at or above 0.80 excluded | 89 | 0.274 | 0.6802 | not determined (MDC 0.65) | - |
| S1|french_europe|h6|l0|d1 | French Europe | 145 | 0.120 | -0.095 to 0.335 | -0.048 to 0.288 | 0.6575 | effects at or above 0.45 excluded | 52 | -0.007 | 1.0000 | effects at or above 0.65 excluded | 86 | 0.156 | 0.7782 | effects at or above 0.55 excluded | - |
| S1|french_europe|h6|l0|d3 | French Europe | 143 | 0.218 | -0.144 to 0.581 | -0.004 to 0.440 | 0.6575 | effects at or above 0.60 excluded | 50 | -0.083 | 1.0000 | effects at or above 0.85 excluded | 86 | 0.311 | 0.6869 | not determined (MDC 0.75) | - |
| S1|french_europe|h6|l0|d6 | French Europe | 140 | 0.245 | -0.240 to 0.730 | -0.044 to 0.535 | 0.6575 | not determined (MDC 0.70) | 47 | -0.135 | 1.0000 | effects at or above 0.95 excluded | 86 | 0.352 | 0.7207 | not determined (MDC 0.85) | - |
| S1|french_europe|h12|l0|d1 | French Europe | 139 | 0.240 | -0.049 to 0.530 | 0.106 to 0.374 | 0.3035 | not determined (MDC 0.45) | 46 | 0.054 | 1.0000 | effects at or above 0.60 excluded | 80 | 0.290 | 0.5467 | not determined (MDC 0.65) | - |
| S1|french_europe|h12|l0|d3 | French Europe | 137 | 0.351 | -0.110 to 0.813 | 0.131 to 0.571 | 0.4074 | not determined (MDC 0.70) | 44 | 0.097 | 1.0000 | effects at or above 0.85 excluded | 80 | 0.430 | 0.6136 | not determined (MDC 0.90) | - |
| S1|french_europe|h12|l0|d6 | French Europe | 134 | 0.403 | -0.157 to 0.962 | 0.130 to 0.676 | 0.4857 | not determined (MDC 0.80) | 41 | 0.152 | 1.0000 | not determined (MDC not reached) | 80 | 0.464 | 0.7207 | not determined (MDC not reached) | - |
| S1|french_japan|h1|l0|d1 | French Japan | 150 | 0.122 | -0.071 to 0.315 | -0.020 to 0.264 | 0.6575 | effects at or above 0.35 excluded | 57 | 0.112 | 0.9988 | effects at or above 0.55 excluded | 91 | 0.122 | 0.7782 | effects at or above 0.45 excluded | - |
| S1|french_japan|h1|l0|d3 | French Japan | 148 | 0.098 | -0.064 to 0.261 | -0.041 to 0.238 | 0.6575 | effects at or above 0.35 excluded | 55 | 0.119 | 0.9986 | effects at or above 0.55 excluded | 91 | 0.083 | 0.8304 | effects at or above 0.45 excluded | - |
| S1|french_japan|h1|l0|d6 | French Japan | 145 | 0.117 | -0.059 to 0.293 | -0.031 to 0.264 | 0.6575 | effects at or above 0.35 excluded | 52 | -0.017 | 1.0000 | effects at or above 0.55 excluded | 91 | 0.163 | 0.6639 | not determined (MDC 0.40) | - |
| S1|french_japan|h3|l0|d1 | French Japan | 148 | 0.120 | -0.068 to 0.308 | -0.041 to 0.280 | 0.6575 | effects at or above 0.40 excluded | 55 | 0.139 | 0.9950 | effects at or above 0.55 excluded | 89 | 0.104 | 0.8304 | effects at or above 0.50 excluded | - |
| S1|french_japan|h3|l0|d3 | French Japan | 146 | 0.193 | -0.077 to 0.463 | 0.006 to 0.380 | 0.6500 | effects at or above 0.50 excluded | 53 | 0.047 | 1.0000 | effects at or above 0.75 excluded | 89 | 0.247 | 0.7207 | effects at or above 0.65 excluded | - |
| S1|french_japan|h3|l0|d6 | French Japan | 143 | 0.223 | -0.101 to 0.547 | -0.032 to 0.478 | 0.5870 | effects at or above 0.55 excluded | 50 | -0.077 | 1.0000 | effects at or above 0.80 excluded | 89 | 0.340 | 0.4451 | not determined (MDC 0.65) | - |
| S1|french_japan|h6|l0|d1 | French Japan | 145 | 0.152 | -0.071 to 0.375 | -0.032 to 0.336 | 0.6500 | effects at or above 0.45 excluded | 52 | 0.004 | 1.0000 | effects at or above 0.65 excluded | 86 | 0.213 | 0.6802 | effects at or above 0.55 excluded | - |
| S1|french_japan|h6|l0|d3 | French Japan | 143 | 0.245 | -0.111 to 0.600 | -0.016 to 0.505 | 0.6110 | not determined (MDC 0.60) | 50 | -0.079 | 1.0000 | effects at or above 0.90 excluded | 86 | 0.367 | 0.5162 | not determined (MDC 0.75) | - |
| S1|french_japan|h6|l0|d6 | French Japan | 140 | 0.310 | -0.130 to 0.750 | -0.004 to 0.625 | 0.5435 | not determined (MDC 0.70) | 47 | -0.108 | 1.0000 | effects at or above 0.95 excluded | 86 | 0.451 | 0.4712 | not determined (MDC 0.85) | - |
| S1|french_japan|h12|l0|d1 | French Japan | 139 | 0.220 | -0.039 to 0.478 | 0.077 to 0.363 | 0.4016 | not determined (MDC 0.45) | 46 | 0.001 | 1.0000 | effects at or above 0.60 excluded | 80 | 0.273 | 0.6052 | effects at or above 0.65 excluded | - |
| S1|french_japan|h12|l0|d3 | French Japan | 137 | 0.304 | -0.105 to 0.714 | 0.095 to 0.514 | 0.5435 | not determined (MDC 0.70) | 44 | 0.024 | 1.0000 | effects at or above 0.85 excluded | 80 | 0.385 | 0.7207 | not determined (MDC 0.90) | - |
| S1|french_japan|h12|l0|d6 | French Japan | 134 | 0.331 | -0.154 to 0.815 | 0.108 to 0.553 | 0.6500 | not determined (MDC 0.80) | 41 | 0.035 | 1.0000 | not determined (MDC not reached) | 80 | 0.394 | 0.7608 | not determined (MDC not reached) | - |
| S1|french_asia_pacific_ex_japan|h1|l0|d1 | French Asia Pacific ex Japan | 150 | 0.024 | -0.108 to 0.156 | -0.115 to 0.163 | 0.7657 | effects at or above 0.35 excluded | 57 | 0.125 | 0.9967 | effects at or above 0.55 excluded | 91 | -0.027 | 0.8304 | effects at or above 0.45 excluded | - |
| S1|french_asia_pacific_ex_japan|h1|l0|d3 | French Asia Pacific ex Japan | 148 | 0.072 | -0.092 to 0.236 | -0.088 to 0.232 | 0.7238 | effects at or above 0.35 excluded | 55 | 0.069 | 1.0000 | effects at or above 0.50 excluded | 91 | 0.063 | 0.8304 | effects at or above 0.40 excluded | - |
| S1|french_asia_pacific_ex_japan|h1|l0|d6 | French Asia Pacific ex Japan | 145 | 0.076 | -0.091 to 0.244 | -0.046 to 0.199 | 0.7238 | effects at or above 0.35 excluded | 52 | 0.009 | 1.0000 | effects at or above 0.55 excluded | 91 | 0.091 | 0.8035 | effects at or above 0.40 excluded | - |
| S1|french_asia_pacific_ex_japan|h3|l0|d1 | French Asia Pacific ex Japan | 148 | 0.075 | -0.114 to 0.264 | -0.095 to 0.245 | 0.7238 | effects at or above 0.40 excluded | 55 | 0.071 | 1.0000 | effects at or above 0.55 excluded | 89 | 0.064 | 0.8304 | effects at or above 0.50 excluded | - |
| S1|french_asia_pacific_ex_japan|h3|l0|d3 | French Asia Pacific ex Japan | 146 | 0.118 | -0.150 to 0.386 | -0.078 to 0.315 | 0.7238 | effects at or above 0.50 excluded | 53 | 0.028 | 1.0000 | effects at or above 0.75 excluded | 89 | 0.140 | 0.8304 | effects at or above 0.60 excluded | - |
| S1|french_asia_pacific_ex_japan|h3|l0|d6 | French Asia Pacific ex Japan | 143 | 0.178 | -0.130 to 0.487 | -0.012 to 0.369 | 0.6575 | effects at or above 0.55 excluded | 50 | -0.024 | 1.0000 | effects at or above 0.80 excluded | 89 | 0.251 | 0.7207 | not determined (MDC 0.65) | - |
| S1|french_asia_pacific_ex_japan|h6|l0|d1 | French Asia Pacific ex Japan | 145 | 0.096 | -0.130 to 0.322 | -0.049 to 0.240 | 0.7238 | effects at or above 0.45 excluded | 52 | 0.013 | 1.0000 | effects at or above 0.65 excluded | 86 | 0.120 | 0.8304 | effects at or above 0.55 excluded | - |
| S1|french_asia_pacific_ex_japan|h6|l0|d3 | French Asia Pacific ex Japan | 143 | 0.210 | -0.151 to 0.572 | 0.015 to 0.406 | 0.6575 | effects at or above 0.60 excluded | 50 | -0.025 | 1.0000 | effects at or above 0.90 excluded | 86 | 0.297 | 0.7207 | not determined (MDC 0.75) | - |
| S1|french_asia_pacific_ex_japan|h6|l0|d6 | French Asia Pacific ex Japan | 140 | 0.343 | -0.117 to 0.803 | 0.115 to 0.571 | 0.4426 | not determined (MDC 0.70) | 47 | 0.084 | 1.0000 | effects at or above 0.95 excluded | 86 | 0.443 | 0.4551 | not determined (MDC 0.85) | - |
| S1|french_asia_pacific_ex_japan|h12|l0|d1 | French Asia Pacific ex Japan | 139 | 0.292 | 0.009 to 0.575 | 0.151 to 0.433 | 0.1009 | not determined (MDC 0.45) | 46 | 0.206 | 0.9415 | effects at or above 0.60 excluded | 80 | 0.313 | 0.4379 | not determined (MDC 0.65) | - |
| S1|french_asia_pacific_ex_japan|h12|l0|d3 | French Asia Pacific ex Japan | 137 | 0.427 | -0.021 to 0.876 | 0.234 to 0.621 | 0.1760 | not determined (MDC 0.70) | 44 | 0.318 | 0.9487 | effects at or above 0.85 excluded | 80 | 0.465 | 0.5189 | not determined (MDC 0.90) | - |
| S1|french_asia_pacific_ex_japan|h12|l0|d6 | French Asia Pacific ex Japan | 134 | 0.518 | -0.032 to 1.068 | 0.320 to 0.716 | 0.1760 | not determined (MDC 0.80) | 41 | 0.434 | 0.9338 | not determined (MDC not reached) | 80 | 0.541 | 0.5467 | not determined (MDC not reached) | - |
| S1|french_north_america|h1|l0|d1 | French North America | 150 | 0.063 | -0.100 to 0.225 | -0.077 to 0.203 | 0.7238 | effects at or above 0.35 excluded | 57 | -0.019 | 1.0000 | effects at or above 0.50 excluded | 91 | 0.087 | 0.8304 | effects at or above 0.45 excluded | - |
| S1|french_north_america|h1|l0|d3 | French North America | 148 | 0.130 | -0.038 to 0.297 | -0.017 to 0.276 | 0.5193 | effects at or above 0.30 excluded | 55 | -0.079 | 0.9999 | effects at or above 0.50 excluded | 91 | 0.196 | 0.3270 | not determined (MDC 0.40) | - |
| S1|french_north_america|h1|l0|d6 | French North America | 145 | 0.118 | -0.061 to 0.297 | -0.011 to 0.247 | 0.6025 | effects at or above 0.30 excluded | 52 | -0.059 | 1.0000 | effects at or above 0.50 excluded | 91 | 0.166 | 0.5327 | not determined (MDC 0.40) | - |
| S1|french_north_america|h3|l0|d1 | French North America | 148 | 0.160 | -0.049 to 0.368 | -0.011 to 0.330 | 0.5009 | not determined (MDC 0.35) | 55 | -0.082 | 0.9999 | effects at or above 0.55 excluded | 89 | 0.246 | 0.3138 | not determined (MDC 0.45) | - |
| S1|french_north_america|h3|l0|d3 | French North America | 146 | 0.242 | -0.065 to 0.548 | 0.065 to 0.418 | 0.4016 | not determined (MDC 0.50) | 53 | -0.149 | 0.9995 | effects at or above 0.75 excluded | 89 | 0.373 | 0.1943 | not determined (MDC 0.60) | - |
| S1|french_north_america|h3|l0|d6 | French North America | 143 | 0.267 | -0.093 to 0.626 | 0.076 to 0.457 | 0.3690 | not determined (MDC 0.55) | 50 | -0.033 | 1.0000 | effects at or above 0.80 excluded | 89 | 0.359 | 0.3102 | not determined (MDC 0.65) | - |
| S1|french_north_america|h6|l0|d1 | French North America | 145 | 0.170 | -0.091 to 0.431 | -0.026 to 0.366 | 0.5645 | effects at or above 0.45 excluded | 52 | -0.077 | 1.0000 | effects at or above 0.65 excluded | 86 | 0.243 | 0.5195 | not determined (MDC 0.55) | - |
| S1|french_north_america|h6|l0|d3 | French North America | 143 | 0.316 | -0.109 to 0.740 | 0.090 to 0.541 | 0.3395 | not determined (MDC 0.60) | 50 | -0.048 | 1.0000 | effects at or above 0.90 excluded | 86 | 0.417 | 0.3130 | not determined (MDC 0.75) | - |
| S1|french_north_america|h6|l0|d6 | French North America | 140 | 0.433 | -0.089 to 0.956 | 0.213 to 0.654 | 0.1560 | not determined (MDC 0.70) | 47 | 0.145 | 1.0000 | effects at or above 0.95 excluded | 86 | 0.505 | 0.2784 | not determined (MDC 0.85) | - |
| S1|french_north_america|h12|l0|d1 | French North America | 139 | 0.300 | -0.004 to 0.604 | 0.128 to 0.472 | 0.0766 | not determined (MDC 0.45) | 46 | 0.061 | 1.0000 | effects at or above 0.60 excluded | 80 | 0.368 | 0.2268 | not determined (MDC 0.65) | - |
| S1|french_north_america|h12|l0|d3 | French North America | 137 | 0.442 | -0.035 to 0.920 | 0.225 to 0.660 | 0.1354 | not determined (MDC 0.70) | 44 | 0.164 | 0.9998 | effects at or above 0.85 excluded | 80 | 0.528 | 0.3498 | not determined (MDC 0.90) | - |
| S1|french_north_america|h12|l0|d6 | French North America | 134 | 0.523 | -0.036 to 1.081 | 0.324 to 0.721 | 0.1560 | not determined (MDC 0.80) | 41 | 0.373 | 0.9737 | not determined (MDC not reached) | 80 | 0.556 | 0.5189 | not determined (MDC not reached) | - |
| S1|btc_coinmetrics|h1|l0|d1 | Bitcoin | 150 | 0.119 | -0.030 to 0.267 | -0.044 to 0.281 | 0.6575 | effects at or above 0.35 excluded | 57 | 0.061 | 1.0000 | effects at or above 0.55 excluded | 91 | 0.162 | 0.7207 | effects at or above 0.45 excluded | 0.137 |
| S1|btc_coinmetrics|h1|l0|d3 | Bitcoin | 148 | 0.205 | 0.047 to 0.363 | 0.052 to 0.359 | 0.3112 | effects at or above 0.40 excluded | 55 | 0.214 | 0.9484 | effects at or above 0.60 excluded | 91 | 0.207 | 0.5977 | effects at or above 0.50 excluded | 0.220 |
| S1|btc_coinmetrics|h1|l0|d6 | Bitcoin | 145 | 0.178 | 0.021 to 0.335 | 0.030 to 0.326 | 0.5017 | effects at or above 0.40 excluded | 52 | 0.216 | 0.9487 | effects at or above 0.65 excluded | 91 | 0.167 | 0.7207 | effects at or above 0.50 excluded | 0.162 |
| S1|btc_coinmetrics|h3|l0|d1 | Bitcoin | 148 | 0.206 | 0.051 to 0.360 | 0.019 to 0.392 | 0.3192 | effects at or above 0.40 excluded | 55 | 0.208 | 0.9487 | effects at or above 0.60 excluded | 89 | 0.219 | 0.5600 | effects at or above 0.50 excluded | 0.242 |
| S1|btc_coinmetrics|h3|l0|d3 | Bitcoin | 146 | 0.252 | 0.035 to 0.469 | 0.070 to 0.433 | 0.5127 | effects at or above 0.55 excluded | 53 | 0.385 | 0.7891 | effects at or above 0.85 excluded | 89 | 0.186 | 0.7962 | effects at or above 0.65 excluded | 0.254 |
| S1|btc_coinmetrics|h3|l0|d6 | Bitcoin | 143 | 0.347 | 0.099 to 0.595 | 0.149 to 0.545 | 0.2052 | effects at or above 0.60 excluded | 50 | 0.493 | 0.4189 | not determined (MDC 0.85) | 89 | 0.299 | 0.6802 | effects at or above 0.70 excluded | 0.297 |
| S1|btc_coinmetrics|h6|l0|d1 | Bitcoin | 145 | 0.181 | 0.029 to 0.332 | -0.013 to 0.374 | 0.5341 | effects at or above 0.45 excluded | 52 | 0.214 | 0.9487 | effects at or above 0.65 excluded | 86 | 0.191 | 0.7207 | effects at or above 0.55 excluded | 0.219 |
| S1|btc_coinmetrics|h6|l0|d3 | Bitcoin | 143 | 0.351 | 0.109 to 0.594 | 0.137 to 0.566 | 0.2488 | effects at or above 0.60 excluded | 50 | 0.460 | 0.5968 | not determined (MDC 0.85) | 86 | 0.336 | 0.6383 | effects at or above 0.75 excluded | 0.306 |
| S1|btc_coinmetrics|h6|l0|d6 | Bitcoin | 140 | 0.453 | 0.148 to 0.758 | 0.222 to 0.684 | 0.1760 | not determined (MDC 0.70) | 47 | 0.491 | 0.7773 | not determined (MDC not reached) | 86 | 0.507 | 0.3660 | not determined (MDC 0.85) | 0.385 |
| S1|btc_coinmetrics|h12|l0|d1 | Bitcoin | 139 | 0.245 | 0.078 to 0.412 | 0.072 to 0.418 | 0.2891 | effects at or above 0.45 excluded | 46 | 0.156 | 0.9955 | effects at or above 0.60 excluded | 80 | 0.331 | 0.3806 | effects at or above 0.65 excluded | 0.304 |
| S1|btc_coinmetrics|h12|l0|d3 | Bitcoin | 137 | 0.304 | 0.031 to 0.577 | 0.068 to 0.540 | 0.5625 | effects at or above 0.70 excluded | 44 | 0.277 | 0.9865 | effects at or above 0.90 excluded | 80 | 0.411 | 0.6802 | effects at or above 0.90 excluded | 0.352 |
| S1|btc_coinmetrics|h12|l0|d6 | Bitcoin | 134 | 0.325 | -0.020 to 0.669 | 0.086 to 0.563 | 0.6575 | effects at or above 0.80 excluded | 41 | 0.260 | 0.9994 | not determined (MDC not reached) | 80 | 0.469 | 0.7207 | not determined (MDC not reached) | 0.344 |

<!-- file:research/phase2/protocol.toml --> <!-- cell:03_secondary/c04 --> <!-- cell:03_secondary/c03 --> <!-- cell:01_panel/c02 -->

## Appendix C: family S2, every cell

Every cell of family S2 (every predictor at lags 1 to 6).

French US is a stand-in for the S&P 500, not the S&P 500.
| Family|Target|Horizon|Lag|Predictor | Target name | N, full | r, full | Hodrick 95% interval on r, full | Newey-West 95% interval on r, full (known to over-reject) | Adjusted p, full | Label, full | N, in sample | r, in sample | Adjusted p, in sample | Label, in sample | N, out of sample | r, out of sample | Adjusted p, out of sample | Label, out of sample | Spearman r, full (Bitcoin only) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| S2|french_us|h1|l1|level | French US (stand-in) | 150 | 0.095 | -0.062 to 0.252 | -0.042 to 0.232 | 0.9941 | effects at or above 0.35 excluded | 57 | 0.129 | 1.0000 | effects at or above 0.55 excluded | 90 | 0.097 | 0.9998 | effects at or above 0.45 excluded | - |
| S2|french_us|h1|l1|d1 | French US (stand-in) | 149 | 0.115 | -0.006 to 0.236 | -0.006 to 0.236 | 0.9936 | effects at or above 0.40 excluded | 56 | 0.041 | 1.0000 | effects at or above 0.60 excluded | 90 | 0.140 | 0.9976 | effects at or above 0.55 excluded | - |
| S2|french_us|h1|l1|d3 | French US (stand-in) | 147 | 0.166 | -0.005 to 0.338 | 0.055 to 0.277 | 0.6105 | effects at or above 0.40 excluded | 54 | -0.052 | 1.0000 | effects at or above 0.60 excluded | 90 | 0.239 | 0.3975 | not determined (MDC 0.45) | - |
| S2|french_us|h1|l1|d6 | French US (stand-in) | 144 | 0.160 | -0.033 to 0.354 | 0.051 to 0.270 | 0.6956 | effects at or above 0.40 excluded | 51 | -0.013 | 1.0000 | effects at or above 0.60 excluded | 90 | 0.216 | 0.5569 | not determined (MDC 0.45) | - |
| S2|french_us|h1|l2|level | French US (stand-in) | 149 | 0.061 | -0.100 to 0.222 | -0.083 to 0.204 | 1.0000 | effects at or above 0.35 excluded | 56 | 0.123 | 1.0000 | effects at or above 0.60 excluded | 89 | 0.063 | 1.0000 | effects at or above 0.45 excluded | - |
| S2|french_us|h1|l2|d1 | French US (stand-in) | 148 | 0.070 | -0.093 to 0.234 | -0.066 to 0.207 | 1.0000 | effects at or above 0.40 excluded | 55 | -0.180 | 0.9999 | effects at or above 0.65 excluded | 89 | 0.162 | 0.9861 | effects at or above 0.55 excluded | - |
| S2|french_us|h1|l2|d3 | French US (stand-in) | 146 | 0.079 | -0.097 to 0.255 | -0.060 to 0.218 | 0.9998 | effects at or above 0.40 excluded | 53 | -0.134 | 1.0000 | effects at or above 0.60 excluded | 89 | 0.149 | 0.9889 | effects at or above 0.50 excluded | - |
| S2|french_us|h1|l2|d6 | French US (stand-in) | 143 | 0.133 | -0.062 to 0.327 | 0.008 to 0.257 | 0.9226 | effects at or above 0.40 excluded | 50 | 0.013 | 1.0000 | effects at or above 0.60 excluded | 89 | 0.172 | 0.9119 | effects at or above 0.45 excluded | - |
| S2|french_us|h1|l3|level | French US (stand-in) | 148 | 0.037 | -0.127 to 0.200 | -0.109 to 0.183 | 1.0000 | effects at or above 0.35 excluded | 55 | 0.193 | 0.9979 | effects at or above 0.60 excluded | 88 | -0.005 | 1.0000 | effects at or above 0.45 excluded | - |
| S2|french_us|h1|l3|d1 | French US (stand-in) | 147 | 0.121 | -0.065 to 0.308 | 0.000 to 0.243 | 0.9881 | effects at or above 0.40 excluded | 54 | 0.042 | 1.0000 | effects at or above 0.65 excluded | 88 | 0.150 | 0.9933 | effects at or above 0.55 excluded | - |
| S2|french_us|h1|l3|d3 | French US (stand-in) | 145 | 0.049 | -0.129 to 0.227 | -0.087 to 0.186 | 1.0000 | effects at or above 0.40 excluded | 52 | -0.026 | 1.0000 | effects at or above 0.65 excluded | 88 | 0.066 | 1.0000 | effects at or above 0.50 excluded | - |
| S2|french_us|h1|l3|d6 | French US (stand-in) | 142 | 0.153 | -0.040 to 0.346 | 0.042 to 0.263 | 0.7569 | effects at or above 0.40 excluded | 49 | 0.133 | 1.0000 | effects at or above 0.60 excluded | 88 | 0.160 | 0.9503 | effects at or above 0.45 excluded | - |
| S2|french_us|h1|l4|level | French US (stand-in) | 147 | -0.006 | -0.169 to 0.158 | -0.156 to 0.145 | 1.0000 | effects at or above 0.35 excluded | 54 | 0.148 | 1.0000 | effects at or above 0.60 excluded | 87 | -0.035 | 1.0000 | effects at or above 0.45 excluded | - |
| S2|french_us|h1|l4|d1 | French US (stand-in) | 146 | -0.046 | -0.208 to 0.115 | -0.195 to 0.102 | 1.0000 | effects at or above 0.45 excluded | 53 | -0.109 | 1.0000 | effects at or above 0.65 excluded | 87 | -0.030 | 1.0000 | effects at or above 0.55 excluded | - |
| S2|french_us|h1|l4|d3 | French US (stand-in) | 144 | 0.085 | -0.119 to 0.289 | -0.063 to 0.233 | 0.9993 | effects at or above 0.40 excluded | 51 | 0.049 | 1.0000 | effects at or above 0.60 excluded | 87 | 0.096 | 0.9998 | effects at or above 0.50 excluded | - |
| S2|french_us|h1|l4|d6 | French US (stand-in) | 141 | 0.118 | -0.060 to 0.296 | 0.005 to 0.231 | 0.9578 | effects at or above 0.35 excluded | 48 | 0.120 | 1.0000 | effects at or above 0.60 excluded | 87 | 0.129 | 0.9937 | effects at or above 0.45 excluded | - |
| S2|french_us|h1|l5|level | French US (stand-in) | 146 | 0.016 | -0.152 to 0.184 | -0.137 to 0.169 | 1.0000 | effects at or above 0.35 excluded | 53 | 0.245 | 0.9215 | effects at or above 0.60 excluded | 86 | -0.026 | 1.0000 | effects at or above 0.45 excluded | - |
| S2|french_us|h1|l5|d1 | French US (stand-in) | 145 | 0.020 | -0.126 to 0.166 | -0.121 to 0.161 | 1.0000 | effects at or above 0.45 excluded | 52 | 0.034 | 1.0000 | effects at or above 0.65 excluded | 86 | 0.005 | 1.0000 | effects at or above 0.55 excluded | - |
| S2|french_us|h1|l5|d3 | French US (stand-in) | 143 | 0.121 | -0.065 to 0.308 | -0.014 to 0.257 | 0.9637 | effects at or above 0.40 excluded | 50 | 0.144 | 1.0000 | effects at or above 0.60 excluded | 86 | 0.117 | 0.9987 | effects at or above 0.50 excluded | - |
| S2|french_us|h1|l5|d6 | French US (stand-in) | 140 | 0.163 | -0.021 to 0.346 | 0.057 to 0.268 | 0.6555 | effects at or above 0.40 excluded | 47 | 0.197 | 0.9986 | effects at or above 0.60 excluded | 86 | 0.167 | 0.9326 | effects at or above 0.50 excluded | - |
| S2|french_us|h1|l6|level | French US (stand-in) | 145 | 0.003 | -0.171 to 0.177 | -0.164 to 0.170 | 1.0000 | effects at or above 0.35 excluded | 52 | 0.181 | 0.9995 | effects at or above 0.60 excluded | 85 | -0.036 | 1.0000 | effects at or above 0.45 excluded | - |
| S2|french_us|h1|l6|d1 | French US (stand-in) | 144 | 0.181 | -0.087 to 0.449 | 0.013 to 0.349 | 0.7031 | effects at or above 0.45 excluded | 51 | 0.147 | 1.0000 | effects at or above 0.65 excluded | 85 | 0.207 | 0.8733 | not determined (MDC 0.55) | - |
| S2|french_us|h1|l6|d3 | French US (stand-in) | 142 | 0.186 | -0.004 to 0.375 | 0.065 to 0.306 | 0.4053 | effects at or above 0.40 excluded | 49 | 0.222 | 0.9875 | effects at or above 0.60 excluded | 85 | 0.184 | 0.8712 | effects at or above 0.50 excluded | - |
| S2|french_us|h1|l6|d6 | French US (stand-in) | 139 | 0.173 | -0.009 to 0.356 | 0.059 to 0.287 | 0.5659 | effects at or above 0.40 excluded | 46 | 0.214 | 0.9964 | effects at or above 0.60 excluded | 85 | 0.183 | 0.8734 | effects at or above 0.50 excluded | - |
| S2|french_us|h3|l1|level | French US (stand-in) | 148 | 0.129 | -0.185 to 0.443 | -0.077 to 0.335 | 0.9998 | effects at or above 0.60 excluded | 55 | 0.206 | 1.0000 | effects at or above 0.90 excluded | 88 | 0.105 | 1.0000 | effects at or above 0.80 excluded | - |
| S2|french_us|h3|l1|d1 | French US (stand-in) | 147 | 0.202 | -0.010 to 0.414 | 0.082 to 0.322 | 0.5851 | effects at or above 0.45 excluded | 54 | -0.057 | 1.0000 | effects at or above 0.65 excluded | 88 | 0.298 | 0.3775 | not determined (MDC 0.55) | - |
| S2|french_us|h3|l1|d3 | French US (stand-in) | 145 | 0.195 | -0.123 to 0.514 | 0.024 to 0.367 | 0.9783 | effects at or above 0.60 excluded | 52 | -0.130 | 1.0000 | effects at or above 0.90 excluded | 88 | 0.303 | 0.8992 | effects at or above 0.75 excluded | - |
| S2|french_us|h3|l1|d6 | French US (stand-in) | 142 | 0.297 | -0.078 to 0.672 | 0.118 to 0.476 | 0.6219 | not determined (MDC 0.65) | 49 | 0.077 | 1.0000 | effects at or above 0.95 excluded | 88 | 0.367 | 0.6905 | not determined (MDC 0.75) | - |
| S2|french_us|h3|l2|level | French US (stand-in) | 147 | 0.063 | -0.253 to 0.378 | -0.160 to 0.286 | 1.0000 | effects at or above 0.60 excluded | 54 | 0.218 | 1.0000 | effects at or above 0.90 excluded | 87 | 0.018 | 1.0000 | effects at or above 0.80 excluded | - |
| S2|french_us|h3|l2|d1 | French US (stand-in) | 146 | 0.097 | -0.120 to 0.315 | -0.029 to 0.224 | 0.9997 | effects at or above 0.45 excluded | 53 | -0.160 | 1.0000 | effects at or above 0.65 excluded | 87 | 0.189 | 0.9860 | effects at or above 0.60 excluded | - |
| S2|french_us|h3|l2|d3 | French US (stand-in) | 144 | 0.142 | -0.181 to 0.465 | -0.037 to 0.321 | 0.9993 | effects at or above 0.60 excluded | 51 | -0.070 | 1.0000 | effects at or above 0.90 excluded | 87 | 0.207 | 0.9985 | effects at or above 0.75 excluded | - |
| S2|french_us|h3|l2|d6 | French US (stand-in) | 141 | 0.270 | -0.091 to 0.632 | 0.094 to 0.446 | 0.7542 | not determined (MDC 0.60) | 48 | 0.144 | 1.0000 | effects at or above 0.90 excluded | 87 | 0.308 | 0.9093 | effects at or above 0.80 excluded | - |
| S2|french_us|h3|l3|level | French US (stand-in) | 146 | 0.033 | -0.288 to 0.353 | -0.209 to 0.274 | 1.0000 | effects at or above 0.60 excluded | 53 | 0.300 | 0.9995 | effects at or above 0.85 excluded | 86 | -0.041 | 1.0000 | effects at or above 0.80 excluded | - |
| S2|french_us|h3|l3|d1 | French US (stand-in) | 145 | 0.064 | -0.156 to 0.284 | -0.085 to 0.213 | 1.0000 | effects at or above 0.45 excluded | 52 | -0.013 | 1.0000 | effects at or above 0.70 excluded | 86 | 0.084 | 1.0000 | effects at or above 0.60 excluded | - |
| S2|french_us|h3|l3|d3 | French US (stand-in) | 143 | 0.170 | -0.162 to 0.502 | -0.003 to 0.344 | 0.9952 | effects at or above 0.60 excluded | 50 | 0.099 | 1.0000 | effects at or above 0.90 excluded | 86 | 0.184 | 0.9992 | effects at or above 0.75 excluded | - |
| S2|french_us|h3|l3|d6 | French US (stand-in) | 140 | 0.290 | -0.063 to 0.643 | 0.126 to 0.454 | 0.6179 | not determined (MDC 0.60) | 47 | 0.247 | 1.0000 | effects at or above 0.90 excluded | 86 | 0.302 | 0.9233 | not determined (MDC 0.75) | - |
| S2|french_us|h3|l4|level | French US (stand-in) | 145 | 0.010 | -0.319 to 0.339 | -0.255 to 0.275 | 1.0000 | effects at or above 0.65 excluded | 52 | 0.288 | 0.9998 | effects at or above 0.85 excluded | 85 | -0.062 | 1.0000 | effects at or above 0.80 excluded | - |
| S2|french_us|h3|l4|d1 | French US (stand-in) | 144 | 0.102 | -0.149 to 0.354 | -0.029 to 0.233 | 0.9993 | effects at or above 0.45 excluded | 51 | 0.043 | 1.0000 | effects at or above 0.70 excluded | 85 | 0.118 | 0.9999 | effects at or above 0.55 excluded | - |
| S2|french_us|h3|l4|d3 | French US (stand-in) | 142 | 0.262 | -0.099 to 0.622 | 0.089 to 0.435 | 0.6964 | not determined (MDC 0.60) | 49 | 0.247 | 1.0000 | effects at or above 0.90 excluded | 85 | 0.263 | 0.9615 | not determined (MDC 0.75) | - |
| S2|french_us|h3|l4|d6 | French US (stand-in) | 139 | 0.301 | -0.043 to 0.645 | 0.147 to 0.455 | 0.5524 | not determined (MDC 0.60) | 46 | 0.280 | 0.9999 | effects at or above 0.90 excluded | 85 | 0.314 | 0.9008 | effects at or above 0.80 excluded | - |
| S2|french_us|h3|l5|level | French US (stand-in) | 144 | -0.018 | -0.344 to 0.307 | -0.300 to 0.263 | 1.0000 | effects at or above 0.65 excluded | 51 | 0.291 | 0.9998 | effects at or above 0.90 excluded | 84 | -0.102 | 1.0000 | effects at or above 0.80 excluded | - |
| S2|french_us|h3|l5|d1 | French US (stand-in) | 143 | 0.154 | -0.077 to 0.384 | 0.031 to 0.277 | 0.9417 | effects at or above 0.45 excluded | 50 | 0.154 | 1.0000 | effects at or above 0.65 excluded | 84 | 0.146 | 0.9986 | effects at or above 0.55 excluded | - |
| S2|french_us|h3|l5|d3 | French US (stand-in) | 141 | 0.271 | -0.028 to 0.571 | 0.118 to 0.425 | 0.6360 | effects at or above 0.60 excluded | 48 | 0.280 | 0.9998 | effects at or above 0.85 excluded | 84 | 0.268 | 0.9615 | effects at or above 0.75 excluded | - |
| S2|french_us|h3|l5|d6 | French US (stand-in) | 138 | 0.285 | -0.029 to 0.598 | 0.137 to 0.432 | 0.6964 | effects at or above 0.65 excluded | 45 | 0.286 | 1.0000 | effects at or above 0.95 excluded | 84 | 0.293 | 0.9549 | effects at or above 0.80 excluded | - |
| S2|french_us|h3|l6|level | French US (stand-in) | 143 | -0.069 | -0.402 to 0.263 | -0.348 to 0.209 | 1.0000 | effects at or above 0.65 excluded | 50 | 0.190 | 1.0000 | effects at or above 0.90 excluded | 83 | -0.148 | 0.9999 | effects at or above 0.80 excluded | - |
| S2|french_us|h3|l6|d1 | French US (stand-in) | 142 | 0.231 | -0.003 to 0.464 | 0.125 to 0.337 | 0.3366 | not determined (MDC 0.45) | 49 | 0.237 | 0.9926 | effects at or above 0.65 excluded | 83 | 0.232 | 0.8479 | effects at or above 0.60 excluded | - |
| S2|french_us|h3|l6|d3 | French US (stand-in) | 140 | 0.278 | 0.007 to 0.549 | 0.146 to 0.409 | 0.6463 | effects at or above 0.60 excluded | 47 | 0.279 | 0.9999 | effects at or above 0.90 excluded | 83 | 0.282 | 0.9526 | effects at or above 0.75 excluded | - |
| S2|french_us|h3|l6|d6 | French US (stand-in) | 137 | 0.247 | -0.048 to 0.542 | 0.096 to 0.397 | 0.8948 | effects at or above 0.65 excluded | 44 | 0.252 | 1.0000 | effects at or above 0.95 excluded | 83 | 0.255 | 0.9901 | effects at or above 0.80 excluded | - |
| S2|french_us|h6|l1|level | French US (stand-in) | 145 | 0.108 | -0.363 to 0.579 | -0.282 to 0.499 | 1.0000 | effects at or above 0.85 excluded | 52 | 0.319 | 1.0000 | not determined (MDC not reached) | 85 | 0.034 | 1.0000 | not determined (MDC not reached) | - |
| S2|french_us|h6|l1|d1 | French US (stand-in) | 144 | 0.234 | -0.047 to 0.515 | 0.084 to 0.384 | 0.6114 | not determined (MDC 0.50) | 51 | -0.014 | 1.0000 | effects at or above 0.75 excluded | 85 | 0.310 | 0.5664 | not determined (MDC 0.65) | - |
| S2|french_us|h6|l1|d3 | French US (stand-in) | 142 | 0.352 | -0.091 to 0.795 | 0.134 to 0.571 | 0.5818 | not determined (MDC 0.70) | 49 | 0.089 | 1.0000 | not determined (MDC not reached) | 85 | 0.424 | 0.7119 | not determined (MDC 0.90) | - |
| S2|french_us|h6|l1|d6 | French US (stand-in) | 139 | 0.461 | -0.063 to 0.984 | 0.249 to 0.672 | 0.3148 | not determined (MDC 0.80) | 46 | 0.249 | 1.0000 | not determined (MDC not reached) | 85 | 0.510 | 0.6535 | not determined (MDC not reached) | - |
| S2|french_us|h6|l2|level | French US (stand-in) | 144 | 0.035 | -0.433 to 0.504 | -0.378 to 0.448 | 1.0000 | effects at or above 0.85 excluded | 51 | 0.336 | 1.0000 | not determined (MDC not reached) | 84 | -0.061 | 1.0000 | not determined (MDC not reached) | - |
| S2|french_us|h6|l2|d1 | French US (stand-in) | 143 | 0.192 | -0.092 to 0.476 | 0.036 to 0.349 | 0.8939 | effects at or above 0.50 excluded | 50 | -0.008 | 1.0000 | effects at or above 0.75 excluded | 84 | 0.251 | 0.9092 | effects at or above 0.65 excluded | - |
| S2|french_us|h6|l2|d3 | French US (stand-in) | 141 | 0.319 | -0.108 to 0.747 | 0.107 to 0.531 | 0.7360 | not determined (MDC 0.70) | 48 | 0.149 | 1.0000 | not determined (MDC not reached) | 84 | 0.359 | 0.9207 | not determined (MDC 0.90) | - |
| S2|french_us|h6|l2|d6 | French US (stand-in) | 138 | 0.426 | -0.059 to 0.911 | 0.229 to 0.623 | 0.4635 | not determined (MDC 0.80) | 45 | 0.325 | 1.0000 | not determined (MDC not reached) | 84 | 0.448 | 0.8588 | not determined (MDC not reached) | - |
| S2|french_us|h6|l3|level | French US (stand-in) | 143 | -0.027 | -0.503 to 0.449 | -0.451 to 0.397 | 1.0000 | effects at or above 0.85 excluded | 50 | 0.325 | 1.0000 | not determined (MDC not reached) | 83 | -0.139 | 1.0000 | not determined (MDC not reached) | - |
| S2|french_us|h6|l3|d1 | French US (stand-in) | 142 | 0.228 | -0.053 to 0.510 | 0.088 to 0.369 | 0.6514 | not determined (MDC 0.50) | 49 | 0.176 | 1.0000 | effects at or above 0.75 excluded | 83 | 0.240 | 0.9372 | effects at or above 0.65 excluded | - |
| S2|french_us|h6|l3|d3 | French US (stand-in) | 140 | 0.347 | -0.070 to 0.763 | 0.154 to 0.539 | 0.5767 | not determined (MDC 0.70) | 47 | 0.283 | 1.0000 | not determined (MDC not reached) | 83 | 0.352 | 0.9292 | effects at or above 0.90 excluded | - |
| S2|french_us|h6|l3|d6 | French US (stand-in) | 137 | 0.412 | -0.050 to 0.873 | 0.228 to 0.596 | 0.5494 | not determined (MDC 0.80) | 44 | 0.380 | 0.9999 | not determined (MDC not reached) | 83 | 0.416 | 0.9297 | not determined (MDC not reached) | - |
| S2|french_us|h6|l4|level | French US (stand-in) | 142 | -0.101 | -0.589 to 0.387 | -0.536 to 0.335 | 1.0000 | effects at or above 0.85 excluded | 49 | 0.212 | 1.0000 | not determined (MDC not reached) | 82 | -0.202 | 1.0000 | not determined (MDC not reached) | - |
| S2|french_us|h6|l4|d1 | French US (stand-in) | 141 | 0.172 | -0.086 to 0.431 | 0.024 to 0.321 | 0.9398 | effects at or above 0.50 excluded | 48 | 0.090 | 1.0000 | effects at or above 0.75 excluded | 82 | 0.187 | 0.9943 | effects at or above 0.65 excluded | - |
| S2|french_us|h6|l4|d3 | French US (stand-in) | 139 | 0.359 | -0.049 to 0.767 | 0.174 to 0.544 | 0.5130 | not determined (MDC 0.70) | 46 | 0.283 | 1.0000 | not determined (MDC not reached) | 82 | 0.368 | 0.9051 | not determined (MDC 0.90) | - |
| S2|french_us|h6|l4|d6 | French US (stand-in) | 136 | 0.358 | -0.077 to 0.793 | 0.159 to 0.557 | 0.8027 | effects at or above 0.80 excluded | 43 | 0.353 | 1.0000 | not determined (MDC not reached) | 82 | 0.362 | 0.9854 | not determined (MDC not reached) | - |
| S2|french_us|h6|l5|level | French US (stand-in) | 141 | -0.154 | -0.659 to 0.350 | -0.600 to 0.291 | 1.0000 | effects at or above 0.85 excluded | 48 | 0.166 | 1.0000 | not determined (MDC not reached) | 81 | -0.253 | 0.9999 | not determined (MDC not reached) | - |
| S2|french_us|h6|l5|d1 | French US (stand-in) | 140 | 0.245 | -0.021 to 0.511 | 0.116 to 0.374 | 0.5247 | not determined (MDC 0.50) | 47 | 0.237 | 0.9996 | effects at or above 0.75 excluded | 81 | 0.239 | 0.9457 | effects at or above 0.65 excluded | - |
| S2|french_us|h6|l5|d3 | French US (stand-in) | 138 | 0.342 | -0.034 to 0.719 | 0.169 to 0.516 | 0.6560 | not determined (MDC 0.70) | 45 | 0.338 | 0.9999 | not determined (MDC not reached) | 81 | 0.344 | 0.9594 | effects at or above 0.90 excluded | - |
| S2|french_us|h6|l5|d6 | French US (stand-in) | 135 | 0.353 | -0.063 to 0.768 | 0.145 to 0.560 | 0.8347 | effects at or above 0.80 excluded | 42 | 0.435 | 0.9995 | not determined (MDC not reached) | 81 | 0.330 | 0.9955 | not determined (MDC not reached) | - |
| S2|french_us|h6|l6|level | French US (stand-in) | 140 | -0.230 | -0.752 to 0.293 | -0.661 to 0.202 | 0.9986 | effects at or above 0.85 excluded | 47 | 0.053 | 1.0000 | not determined (MDC not reached) | 80 | -0.322 | 0.9986 | not determined (MDC not reached) | - |
| S2|french_us|h6|l6|d1 | French US (stand-in) | 139 | 0.251 | -0.016 to 0.519 | 0.112 to 0.391 | 0.4940 | not determined (MDC 0.50) | 46 | 0.176 | 1.0000 | effects at or above 0.75 excluded | 80 | 0.268 | 0.8723 | effects at or above 0.65 excluded | - |
| S2|french_us|h6|l6|d3 | French US (stand-in) | 137 | 0.293 | -0.063 to 0.650 | 0.118 to 0.468 | 0.8922 | effects at or above 0.75 excluded | 44 | 0.287 | 1.0000 | not determined (MDC not reached) | 80 | 0.300 | 0.9931 | effects at or above 0.95 excluded | - |
| S2|french_us|h6|l6|d6 | French US (stand-in) | 134 | 0.283 | -0.105 to 0.671 | 0.070 to 0.496 | 0.9737 | effects at or above 0.80 excluded | 41 | 0.409 | 0.9999 | not determined (MDC not reached) | 80 | 0.251 | 0.9998 | not determined (MDC not reached) | - |
| S2|french_us|h12|l1|level | French US (stand-in) | 139 | -0.142 | -0.767 to 0.482 | -0.675 to 0.390 | 1.0000 | not determined (MDC not reached) | 46 | 0.157 | 1.0000 | not determined (MDC not reached) | 79 | -0.259 | 1.0000 | not determined (MDC not reached) | - |
| S2|french_us|h12|l1|d1 | French US (stand-in) | 138 | 0.258 | -0.031 to 0.547 | 0.100 to 0.415 | 0.5800 | effects at or above 0.55 excluded | 45 | 0.131 | 1.0000 | effects at or above 0.70 excluded | 79 | 0.314 | 0.8645 | effects at or above 0.75 excluded | - |
| S2|french_us|h12|l1|d3 | French US (stand-in) | 136 | 0.393 | -0.066 to 0.852 | 0.176 to 0.610 | 0.6331 | not determined (MDC 0.80) | 43 | 0.189 | 1.0000 | not determined (MDC not reached) | 79 | 0.451 | 0.9300 | not determined (MDC not reached) | - |
| S2|french_us|h12|l1|d6 | French US (stand-in) | 133 | 0.497 | -0.034 to 1.027 | 0.308 to 0.686 | 0.5466 | not determined (MDC 0.90) | 40 | 0.474 | 0.9984 | not determined (MDC not reached) | 79 | 0.503 | 0.9651 | not determined (MDC not reached) | - |
| S2|french_us|h12|l2|level | French US (stand-in) | 138 | -0.223 | -0.874 to 0.428 | -0.737 to 0.291 | 1.0000 | not determined (MDC not reached) | 45 | 0.088 | 1.0000 | not determined (MDC not reached) | 78 | -0.375 | 0.9998 | not determined (MDC not reached) | - |
| S2|french_us|h12|l2|d1 | French US (stand-in) | 137 | 0.246 | -0.048 to 0.540 | 0.085 to 0.406 | 0.6865 | effects at or above 0.55 excluded | 44 | 0.079 | 1.0000 | effects at or above 0.70 excluded | 78 | 0.293 | 0.9344 | effects at or above 0.75 excluded | - |
| S2|french_us|h12|l2|d3 | French US (stand-in) | 135 | 0.383 | -0.057 to 0.824 | 0.186 to 0.580 | 0.6702 | not determined (MDC 0.80) | 42 | 0.297 | 1.0000 | not determined (MDC not reached) | 78 | 0.398 | 0.9794 | not determined (MDC not reached) | - |
| S2|french_us|h12|l2|d6 | French US (stand-in) | 132 | 0.464 | -0.036 to 0.964 | 0.288 to 0.640 | 0.6753 | not determined (MDC 0.90) | 39 | 0.503 | 0.9971 | not determined (MDC not reached) | 78 | 0.447 | 0.9900 | not determined (MDC not reached) | - |
| S2|french_us|h12|l3|level | French US (stand-in) | 137 | -0.301 | -0.981 to 0.380 | -0.782 to 0.180 | 0.9991 | not determined (MDC not reached) | 44 | 0.041 | 1.0000 | not determined (MDC not reached) | 77 | -0.476 | 0.9960 | not determined (MDC not reached) | - |
| S2|french_us|h12|l3|d1 | French US (stand-in) | 136 | 0.223 | -0.052 to 0.498 | 0.079 to 0.366 | 0.8063 | effects at or above 0.55 excluded | 43 | 0.137 | 1.0000 | effects at or above 0.75 excluded | 77 | 0.240 | 0.9899 | effects at or above 0.75 excluded | - |
| S2|french_us|h12|l3|d3 | French US (stand-in) | 134 | 0.369 | -0.048 to 0.786 | 0.207 to 0.531 | 0.7162 | effects at or above 0.80 excluded | 41 | 0.393 | 0.9983 | not determined (MDC not reached) | 77 | 0.354 | 0.9943 | not determined (MDC not reached) | - |
| S2|french_us|h12|l3|d6 | French US (stand-in) | 131 | 0.420 | -0.048 to 0.888 | 0.244 to 0.596 | 0.8262 | effects at or above 0.90 excluded | 38 | 0.539 | 0.9934 | not determined (MDC not reached) | 77 | 0.391 | 0.9985 | not determined (MDC not reached) | - |
| S2|french_us|h12|l4|level | French US (stand-in) | 136 | -0.370 | -1.080 to 0.340 | -0.806 to 0.065 | 0.9919 | not determined (MDC not reached) | 43 | -0.031 | 1.0000 | not determined (MDC not reached) | 76 | -0.547 | 0.9842 | not determined (MDC not reached) | - |
| S2|french_us|h12|l4|d1 | French US (stand-in) | 135 | 0.242 | -0.017 to 0.502 | 0.118 to 0.367 | 0.6808 | effects at or above 0.55 excluded | 42 | 0.339 | 0.8984 | effects at or above 0.75 excluded | 76 | 0.212 | 0.9979 | effects at or above 0.75 excluded | - |
| S2|french_us|h12|l4|d3 | French US (stand-in) | 133 | 0.395 | -0.006 to 0.795 | 0.254 to 0.536 | 0.6118 | effects at or above 0.80 excluded | 40 | 0.545 | 0.8351 | not determined (MDC not reached) | 76 | 0.357 | 0.9943 | not determined (MDC not reached) | - |
| S2|french_us|h12|l4|d6 | French US (stand-in) | 130 | 0.363 | -0.080 to 0.806 | 0.173 to 0.553 | 0.9518 | effects at or above 0.95 excluded | 37 | 0.593 | 0.9783 | not determined (MDC not reached) | 76 | 0.318 | 0.9998 | not determined (MDC not reached) | - |
| S2|french_us|h12|l5|level | French US (stand-in) | 135 | -0.443 | -1.182 to 0.296 | -0.831 to -0.055 | 0.9525 | not determined (MDC not reached) | 42 | -0.173 | 1.0000 | not determined (MDC not reached) | 75 | -0.614 | 0.9537 | not determined (MDC not reached) | - |
| S2|french_us|h12|l5|d1 | French US (stand-in) | 134 | 0.220 | -0.033 to 0.472 | 0.098 to 0.341 | 0.8214 | effects at or above 0.55 excluded | 41 | 0.270 | 0.9982 | effects at or above 0.80 excluded | 75 | 0.207 | 0.9986 | effects at or above 0.75 excluded | - |
| S2|french_us|h12|l5|d3 | French US (stand-in) | 132 | 0.350 | -0.023 to 0.723 | 0.208 to 0.493 | 0.8202 | effects at or above 0.80 excluded | 39 | 0.468 | 0.9867 | not determined (MDC not reached) | 75 | 0.315 | 0.9989 | not determined (MDC not reached) | - |
| S2|french_us|h12|l5|d6 | French US (stand-in) | 129 | 0.283 | -0.146 to 0.712 | 0.071 to 0.495 | 0.9966 | effects at or above 0.95 excluded | 36 | 0.506 | 0.9986 | not determined (MDC not reached) | 75 | 0.239 | 1.0000 | not determined (MDC not reached) | - |
| S2|french_us|h12|l6|level | French US (stand-in) | 134 | -0.510 | -1.273 to 0.253 | -0.841 to -0.179 | 0.8478 | not determined (MDC not reached) | 41 | -0.304 | 1.0000 | not determined (MDC not reached) | 74 | -0.675 | 0.8996 | not determined (MDC not reached) | - |
| S2|french_us|h12|l6|d1 | French US (stand-in) | 133 | 0.266 | 0.022 to 0.510 | 0.145 to 0.388 | 0.5239 | effects at or above 0.55 excluded | 40 | 0.416 | 0.6163 | not determined (MDC 0.75) | 74 | 0.246 | 0.9901 | effects at or above 0.80 excluded | - |
| S2|french_us|h12|l6|d3 | French US (stand-in) | 131 | 0.292 | -0.058 to 0.642 | 0.119 to 0.465 | 0.9624 | effects at or above 0.80 excluded | 38 | 0.420 | 0.9986 | not determined (MDC not reached) | 74 | 0.268 | 0.9998 | not determined (MDC not reached) | - |
| S2|french_us|h12|l6|d6 | French US (stand-in) | 128 | 0.206 | -0.216 to 0.627 | -0.015 to 0.426 | 0.9999 | effects at or above 0.95 excluded | 35 | 0.490 | 0.9996 | not determined (MDC not reached) | 74 | 0.148 | 1.0000 | not determined (MDC not reached) | - |
| S2|french_developed|h1|l1|level | French Developed | 150 | 0.092 | -0.067 to 0.251 | -0.051 to 0.236 | 0.9974 | effects at or above 0.40 excluded | 57 | 0.091 | 1.0000 | effects at or above 0.60 excluded | 90 | 0.095 | 0.9998 | effects at or above 0.45 excluded | - |
| S2|french_developed|h1|l1|d1 | French Developed | 149 | 0.109 | -0.013 to 0.231 | -0.003 to 0.220 | 0.9967 | effects at or above 0.40 excluded | 56 | 0.068 | 1.0000 | effects at or above 0.60 excluded | 90 | 0.118 | 0.9997 | effects at or above 0.55 excluded | - |
| S2|french_developed|h1|l1|d3 | French Developed | 147 | 0.161 | -0.005 to 0.328 | 0.052 to 0.271 | 0.7164 | effects at or above 0.40 excluded | 54 | -0.002 | 1.0000 | effects at or above 0.60 excluded | 90 | 0.210 | 0.6761 | effects at or above 0.50 excluded | - |
| S2|french_developed|h1|l1|d6 | French Developed | 144 | 0.155 | -0.042 to 0.352 | 0.034 to 0.276 | 0.7944 | effects at or above 0.40 excluded | 51 | -0.028 | 1.0000 | effects at or above 0.65 excluded | 90 | 0.210 | 0.6399 | not determined (MDC 0.45) | - |
| S2|french_developed|h1|l2|level | French Developed | 149 | 0.058 | -0.105 to 0.221 | -0.092 to 0.207 | 1.0000 | effects at or above 0.40 excluded | 56 | 0.057 | 1.0000 | effects at or above 0.60 excluded | 89 | 0.067 | 1.0000 | effects at or above 0.45 excluded | - |
| S2|french_developed|h1|l2|d1 | French Developed | 148 | 0.071 | -0.082 to 0.224 | -0.061 to 0.202 | 1.0000 | effects at or above 0.40 excluded | 55 | -0.105 | 1.0000 | effects at or above 0.65 excluded | 89 | 0.131 | 0.9988 | effects at or above 0.55 excluded | - |
| S2|french_developed|h1|l2|d3 | French Developed | 146 | 0.084 | -0.084 to 0.252 | -0.050 to 0.217 | 0.9996 | effects at or above 0.40 excluded | 53 | -0.105 | 1.0000 | effects at or above 0.60 excluded | 89 | 0.142 | 0.9940 | effects at or above 0.50 excluded | - |
| S2|french_developed|h1|l2|d6 | French Developed | 143 | 0.121 | -0.076 to 0.319 | -0.020 to 0.263 | 0.9729 | effects at or above 0.40 excluded | 50 | -0.023 | 1.0000 | effects at or above 0.65 excluded | 89 | 0.166 | 0.9448 | effects at or above 0.50 excluded | - |
| S2|french_developed|h1|l3|level | French Developed | 148 | 0.033 | -0.134 to 0.200 | -0.121 to 0.187 | 1.0000 | effects at or above 0.40 excluded | 55 | 0.088 | 1.0000 | effects at or above 0.60 excluded | 88 | 0.011 | 1.0000 | effects at or above 0.45 excluded | - |
| S2|french_developed|h1|l3|d1 | French Developed | 147 | 0.118 | -0.061 to 0.297 | 0.001 to 0.235 | 0.9920 | effects at or above 0.45 excluded | 54 | 0.027 | 1.0000 | effects at or above 0.65 excluded | 88 | 0.148 | 0.9945 | effects at or above 0.55 excluded | - |
| S2|french_developed|h1|l3|d3 | French Developed | 145 | 0.041 | -0.135 to 0.217 | -0.097 to 0.178 | 1.0000 | effects at or above 0.40 excluded | 52 | -0.078 | 1.0000 | effects at or above 0.65 excluded | 88 | 0.070 | 1.0000 | effects at or above 0.50 excluded | - |
| S2|french_developed|h1|l3|d6 | French Developed | 142 | 0.138 | -0.060 to 0.336 | 0.013 to 0.263 | 0.9099 | effects at or above 0.40 excluded | 49 | 0.060 | 1.0000 | effects at or above 0.65 excluded | 88 | 0.162 | 0.9527 | effects at or above 0.50 excluded | - |
| S2|french_developed|h1|l4|level | French Developed | 147 | -0.007 | -0.174 to 0.159 | -0.165 to 0.151 | 1.0000 | effects at or above 0.40 excluded | 54 | 0.051 | 1.0000 | effects at or above 0.60 excluded | 87 | -0.020 | 1.0000 | effects at or above 0.45 excluded | - |
| S2|french_developed|h1|l4|d1 | French Developed | 146 | -0.034 | -0.188 to 0.120 | -0.181 to 0.113 | 1.0000 | effects at or above 0.45 excluded | 53 | -0.117 | 1.0000 | effects at or above 0.65 excluded | 87 | -0.011 | 1.0000 | effects at or above 0.55 excluded | - |
| S2|french_developed|h1|l4|d3 | French Developed | 144 | 0.083 | -0.135 to 0.301 | -0.078 to 0.243 | 0.9995 | effects at or above 0.40 excluded | 51 | -0.021 | 1.0000 | effects at or above 0.65 excluded | 87 | 0.116 | 0.9989 | effects at or above 0.50 excluded | - |
| S2|french_developed|h1|l4|d6 | French Developed | 141 | 0.105 | -0.084 to 0.293 | -0.020 to 0.229 | 0.9936 | effects at or above 0.40 excluded | 48 | 0.055 | 1.0000 | effects at or above 0.65 excluded | 87 | 0.129 | 0.9951 | effects at or above 0.50 excluded | - |
| S2|french_developed|h1|l5|level | French Developed | 146 | 0.010 | -0.159 to 0.180 | -0.148 to 0.168 | 1.0000 | effects at or above 0.40 excluded | 53 | 0.148 | 1.0000 | effects at or above 0.60 excluded | 86 | -0.019 | 1.0000 | effects at or above 0.50 excluded | - |
| S2|french_developed|h1|l5|d1 | French Developed | 145 | -0.005 | -0.158 to 0.149 | -0.142 to 0.133 | 1.0000 | effects at or above 0.45 excluded | 52 | -0.037 | 1.0000 | effects at or above 0.65 excluded | 86 | -0.005 | 1.0000 | effects at or above 0.55 excluded | - |
| S2|french_developed|h1|l5|d3 | French Developed | 143 | 0.103 | -0.100 to 0.306 | -0.057 to 0.263 | 0.9952 | effects at or above 0.40 excluded | 50 | 0.068 | 1.0000 | effects at or above 0.65 excluded | 86 | 0.114 | 0.9990 | effects at or above 0.50 excluded | - |
| S2|french_developed|h1|l5|d6 | French Developed | 140 | 0.152 | -0.046 to 0.351 | 0.030 to 0.275 | 0.8158 | effects at or above 0.40 excluded | 47 | 0.157 | 1.0000 | effects at or above 0.65 excluded | 86 | 0.162 | 0.9574 | effects at or above 0.50 excluded | - |
| S2|french_developed|h1|l6|level | French Developed | 145 | 0.009 | -0.167 to 0.186 | -0.163 to 0.182 | 1.0000 | effects at or above 0.40 excluded | 52 | 0.145 | 1.0000 | effects at or above 0.60 excluded | 85 | -0.027 | 1.0000 | effects at or above 0.50 excluded | - |
| S2|french_developed|h1|l6|d1 | French Developed | 144 | 0.193 | -0.107 to 0.492 | 0.003 to 0.382 | 0.6066 | not determined (MDC 0.45) | 51 | 0.111 | 1.0000 | effects at or above 0.65 excluded | 85 | 0.234 | 0.7130 | not determined (MDC 0.55) | - |
| S2|french_developed|h1|l6|d3 | French Developed | 142 | 0.173 | -0.029 to 0.375 | 0.034 to 0.312 | 0.6022 | effects at or above 0.40 excluded | 49 | 0.168 | 1.0000 | effects at or above 0.65 excluded | 85 | 0.183 | 0.8899 | effects at or above 0.50 excluded | - |
| S2|french_developed|h1|l6|d6 | French Developed | 139 | 0.182 | -0.016 to 0.379 | 0.044 to 0.319 | 0.5391 | effects at or above 0.40 excluded | 46 | 0.232 | 0.9940 | effects at or above 0.65 excluded | 85 | 0.185 | 0.8803 | effects at or above 0.50 excluded | - |
| S2|french_developed|h3|l1|level | French Developed | 148 | 0.120 | -0.190 to 0.431 | -0.105 to 0.345 | 1.0000 | effects at or above 0.65 excluded | 55 | 0.077 | 1.0000 | effects at or above 0.90 excluded | 88 | 0.116 | 1.0000 | effects at or above 0.80 excluded | - |
| S2|french_developed|h3|l1|d1 | French Developed | 147 | 0.190 | -0.010 to 0.390 | 0.068 to 0.311 | 0.7158 | effects at or above 0.45 excluded | 54 | -0.001 | 1.0000 | effects at or above 0.65 excluded | 88 | 0.256 | 0.6855 | effects at or above 0.55 excluded | - |
| S2|french_developed|h3|l1|d3 | French Developed | 145 | 0.184 | -0.116 to 0.485 | 0.017 to 0.352 | 0.9899 | effects at or above 0.60 excluded | 52 | -0.107 | 1.0000 | effects at or above 0.90 excluded | 88 | 0.277 | 0.9584 | effects at or above 0.75 excluded | - |
| S2|french_developed|h3|l1|d6 | French Developed | 142 | 0.270 | -0.104 to 0.645 | 0.062 to 0.479 | 0.7995 | effects at or above 0.65 excluded | 49 | -0.001 | 1.0000 | effects at or above 0.95 excluded | 88 | 0.356 | 0.7582 | not determined (MDC 0.80) | - |
| S2|french_developed|h3|l2|level | French Developed | 147 | 0.057 | -0.256 to 0.370 | -0.186 to 0.300 | 1.0000 | effects at or above 0.65 excluded | 54 | 0.051 | 1.0000 | effects at or above 0.90 excluded | 87 | 0.042 | 1.0000 | effects at or above 0.80 excluded | - |
| S2|french_developed|h3|l2|d1 | French Developed | 146 | 0.102 | -0.100 to 0.303 | -0.020 to 0.223 | 0.9994 | effects at or above 0.45 excluded | 53 | -0.119 | 1.0000 | effects at or above 0.65 excluded | 87 | 0.178 | 0.9929 | effects at or above 0.60 excluded | - |
| S2|french_developed|h3|l2|d3 | French Developed | 144 | 0.135 | -0.178 to 0.449 | -0.043 to 0.313 | 0.9997 | effects at or above 0.60 excluded | 51 | -0.124 | 1.0000 | effects at or above 0.90 excluded | 87 | 0.215 | 0.9976 | effects at or above 0.75 excluded | - |
| S2|french_developed|h3|l2|d6 | French Developed | 141 | 0.239 | -0.127 to 0.606 | 0.034 to 0.445 | 0.9136 | effects at or above 0.65 excluded | 48 | 0.034 | 1.0000 | effects at or above 0.95 excluded | 87 | 0.304 | 0.9303 | not determined (MDC 0.80) | - |
| S2|french_developed|h3|l3|level | French Developed | 146 | 0.026 | -0.292 to 0.343 | -0.233 to 0.285 | 1.0000 | effects at or above 0.65 excluded | 53 | 0.108 | 1.0000 | effects at or above 0.90 excluded | 86 | -0.016 | 1.0000 | effects at or above 0.80 excluded | - |
| S2|french_developed|h3|l3|d1 | French Developed | 145 | 0.053 | -0.159 to 0.264 | -0.089 to 0.194 | 1.0000 | effects at or above 0.45 excluded | 52 | -0.072 | 1.0000 | effects at or above 0.65 excluded | 86 | 0.088 | 1.0000 | effects at or above 0.60 excluded | - |
| S2|french_developed|h3|l3|d3 | French Developed | 143 | 0.148 | -0.192 to 0.488 | -0.038 to 0.334 | 0.9991 | effects at or above 0.60 excluded | 50 | -0.027 | 1.0000 | effects at or above 0.90 excluded | 86 | 0.197 | 0.9987 | effects at or above 0.75 excluded | - |
| S2|french_developed|h3|l3|d6 | French Developed | 140 | 0.259 | -0.106 to 0.624 | 0.071 to 0.447 | 0.8340 | effects at or above 0.65 excluded | 47 | 0.133 | 1.0000 | effects at or above 0.95 excluded | 86 | 0.298 | 0.9415 | effects at or above 0.80 excluded | - |
| S2|french_developed|h3|l4|level | French Developed | 145 | 0.010 | -0.315 to 0.334 | -0.268 to 0.288 | 1.0000 | effects at or above 0.65 excluded | 52 | 0.141 | 1.0000 | effects at or above 0.90 excluded | 85 | -0.040 | 1.0000 | effects at or above 0.80 excluded | - |
| S2|french_developed|h3|l4|d1 | French Developed | 144 | 0.099 | -0.163 to 0.361 | -0.031 to 0.229 | 0.9994 | effects at or above 0.45 excluded | 51 | -0.031 | 1.0000 | effects at or above 0.70 excluded | 85 | 0.140 | 0.9991 | effects at or above 0.60 excluded | - |
| S2|french_developed|h3|l4|d3 | French Developed | 142 | 0.236 | -0.147 to 0.618 | 0.029 to 0.443 | 0.8680 | not determined (MDC 0.60) | 49 | 0.116 | 1.0000 | effects at or above 0.90 excluded | 85 | 0.272 | 0.9503 | not determined (MDC 0.75) | - |
| S2|french_developed|h3|l4|d6 | French Developed | 139 | 0.285 | -0.079 to 0.648 | 0.098 to 0.472 | 0.7049 | effects at or above 0.65 excluded | 46 | 0.221 | 1.0000 | effects at or above 0.95 excluded | 85 | 0.309 | 0.9235 | effects at or above 0.80 excluded | - |
| S2|french_developed|h3|l5|level | French Developed | 144 | -0.013 | -0.328 to 0.302 | -0.300 to 0.273 | 1.0000 | effects at or above 0.65 excluded | 51 | 0.205 | 1.0000 | effects at or above 0.90 excluded | 84 | -0.087 | 1.0000 | effects at or above 0.80 excluded | - |
| S2|french_developed|h3|l5|d1 | French Developed | 143 | 0.130 | -0.116 to 0.376 | -0.018 to 0.277 | 0.9907 | effects at or above 0.45 excluded | 50 | 0.069 | 1.0000 | effects at or above 0.65 excluded | 84 | 0.144 | 0.9988 | effects at or above 0.60 excluded | - |
| S2|french_developed|h3|l5|d3 | French Developed | 141 | 0.236 | -0.079 to 0.550 | 0.051 to 0.420 | 0.8706 | effects at or above 0.60 excluded | 48 | 0.179 | 1.0000 | effects at or above 0.90 excluded | 84 | 0.253 | 0.9800 | effects at or above 0.75 excluded | - |
| S2|french_developed|h3|l5|d6 | French Developed | 138 | 0.282 | -0.049 to 0.613 | 0.096 to 0.468 | 0.7484 | effects at or above 0.65 excluded | 45 | 0.287 | 1.0000 | effects at or above 0.95 excluded | 84 | 0.284 | 0.9707 | effects at or above 0.80 excluded | - |
| S2|french_developed|h3|l6|level | French Developed | 143 | -0.050 | -0.367 to 0.268 | -0.330 to 0.231 | 1.0000 | effects at or above 0.65 excluded | 50 | 0.193 | 1.0000 | effects at or above 0.90 excluded | 83 | -0.131 | 1.0000 | effects at or above 0.80 excluded | - |
| S2|french_developed|h3|l6|d1 | French Developed | 142 | 0.214 | -0.030 to 0.458 | 0.090 to 0.337 | 0.5150 | not determined (MDC 0.45) | 49 | 0.174 | 1.0000 | effects at or above 0.65 excluded | 83 | 0.231 | 0.8678 | effects at or above 0.60 excluded | - |
| S2|french_developed|h3|l6|d3 | French Developed | 140 | 0.255 | -0.024 to 0.534 | 0.110 to 0.400 | 0.8092 | effects at or above 0.60 excluded | 47 | 0.236 | 1.0000 | effects at or above 0.90 excluded | 83 | 0.263 | 0.9763 | effects at or above 0.75 excluded | - |
| S2|french_developed|h3|l6|d6 | French Developed | 137 | 0.261 | -0.044 to 0.567 | 0.080 to 0.442 | 0.8583 | effects at or above 0.65 excluded | 44 | 0.310 | 0.9999 | effects at or above 0.95 excluded | 83 | 0.249 | 0.9933 | effects at or above 0.80 excluded | - |
| S2|french_developed|h6|l1|level | French Developed | 145 | 0.098 | -0.355 to 0.550 | -0.311 to 0.506 | 1.0000 | effects at or above 0.85 excluded | 52 | 0.051 | 1.0000 | not determined (MDC not reached) | 85 | 0.057 | 1.0000 | not determined (MDC not reached) | - |
| S2|french_developed|h6|l1|d1 | French Developed | 144 | 0.215 | -0.054 to 0.485 | 0.069 to 0.361 | 0.7407 | effects at or above 0.50 excluded | 51 | -0.028 | 1.0000 | effects at or above 0.75 excluded | 85 | 0.292 | 0.6798 | not determined (MDC 0.65) | - |
| S2|french_developed|h6|l1|d3 | French Developed | 142 | 0.313 | -0.114 to 0.740 | 0.082 to 0.544 | 0.7813 | not determined (MDC 0.70) | 49 | -0.013 | 1.0000 | not determined (MDC not reached) | 85 | 0.406 | 0.7853 | not determined (MDC 0.90) | - |
| S2|french_developed|h6|l1|d6 | French Developed | 139 | 0.416 | -0.107 to 0.939 | 0.169 to 0.663 | 0.5469 | not determined (MDC 0.80) | 46 | 0.106 | 1.0000 | not determined (MDC not reached) | 85 | 0.492 | 0.7300 | not determined (MDC not reached) | - |
| S2|french_developed|h6|l2|level | French Developed | 144 | 0.033 | -0.412 to 0.478 | -0.390 to 0.456 | 1.0000 | effects at or above 0.85 excluded | 51 | 0.085 | 1.0000 | not determined (MDC not reached) | 84 | -0.032 | 1.0000 | not determined (MDC not reached) | - |
| S2|french_developed|h6|l2|d1 | French Developed | 143 | 0.171 | -0.102 to 0.444 | 0.015 to 0.327 | 0.9600 | effects at or above 0.50 excluded | 50 | -0.045 | 1.0000 | effects at or above 0.75 excluded | 84 | 0.237 | 0.9470 | effects at or above 0.65 excluded | - |
| S2|french_developed|h6|l2|d3 | French Developed | 141 | 0.278 | -0.142 to 0.698 | 0.053 to 0.503 | 0.9090 | effects at or above 0.70 excluded | 48 | 0.001 | 1.0000 | not determined (MDC not reached) | 84 | 0.349 | 0.9437 | not determined (MDC 0.90) | - |
| S2|french_developed|h6|l2|d6 | French Developed | 138 | 0.389 | -0.100 to 0.879 | 0.153 to 0.625 | 0.6682 | not determined (MDC 0.80) | 45 | 0.202 | 1.0000 | not determined (MDC not reached) | 84 | 0.433 | 0.8974 | not determined (MDC not reached) | - |
| S2|french_developed|h6|l3|level | French Developed | 143 | -0.017 | -0.463 to 0.430 | -0.444 to 0.411 | 1.0000 | effects at or above 0.85 excluded | 50 | 0.130 | 1.0000 | not determined (MDC not reached) | 83 | -0.106 | 1.0000 | not determined (MDC not reached) | - |
| S2|french_developed|h6|l3|d1 | French Developed | 142 | 0.199 | -0.074 to 0.472 | 0.057 to 0.341 | 0.8523 | effects at or above 0.50 excluded | 49 | 0.055 | 1.0000 | effects at or above 0.75 excluded | 83 | 0.237 | 0.9460 | effects at or above 0.65 excluded | - |
| S2|french_developed|h6|l3|d3 | French Developed | 140 | 0.303 | -0.116 to 0.722 | 0.096 to 0.510 | 0.8211 | not determined (MDC 0.70) | 47 | 0.111 | 1.0000 | not determined (MDC not reached) | 83 | 0.343 | 0.9497 | not determined (MDC 0.90) | - |
| S2|french_developed|h6|l3|d6 | French Developed | 137 | 0.388 | -0.078 to 0.854 | 0.165 to 0.611 | 0.6872 | not determined (MDC 0.80) | 44 | 0.296 | 1.0000 | not determined (MDC not reached) | 83 | 0.403 | 0.9526 | not determined (MDC not reached) | - |
| S2|french_developed|h6|l4|level | French Developed | 142 | -0.075 | -0.528 to 0.378 | -0.508 to 0.358 | 1.0000 | effects at or above 0.85 excluded | 49 | 0.123 | 1.0000 | not determined (MDC not reached) | 82 | -0.169 | 1.0000 | not determined (MDC not reached) | - |
| S2|french_developed|h6|l4|d1 | French Developed | 141 | 0.149 | -0.110 to 0.408 | 0.007 to 0.292 | 0.9877 | effects at or above 0.50 excluded | 48 | -0.002 | 1.0000 | effects at or above 0.75 excluded | 82 | 0.184 | 0.9959 | effects at or above 0.65 excluded | - |
| S2|french_developed|h6|l4|d3 | French Developed | 139 | 0.331 | -0.088 to 0.750 | 0.118 to 0.544 | 0.6928 | not determined (MDC 0.70) | 46 | 0.180 | 1.0000 | not determined (MDC not reached) | 82 | 0.358 | 0.9290 | not determined (MDC 0.90) | - |
| S2|french_developed|h6|l4|d6 | French Developed | 136 | 0.354 | -0.088 to 0.795 | 0.119 to 0.588 | 0.8282 | effects at or above 0.80 excluded | 43 | 0.337 | 1.0000 | not determined (MDC not reached) | 82 | 0.352 | 0.9894 | not determined (MDC not reached) | - |
| S2|french_developed|h6|l5|level | French Developed | 141 | -0.114 | -0.581 to 0.353 | -0.553 to 0.325 | 1.0000 | effects at or above 0.85 excluded | 48 | 0.176 | 1.0000 | not determined (MDC not reached) | 81 | -0.220 | 0.9999 | not determined (MDC not reached) | - |
| S2|french_developed|h6|l5|d1 | French Developed | 140 | 0.220 | -0.054 to 0.494 | 0.089 to 0.351 | 0.7264 | effects at or above 0.50 excluded | 47 | 0.158 | 1.0000 | effects at or above 0.75 excluded | 81 | 0.228 | 0.9678 | effects at or above 0.65 excluded | - |
| S2|french_developed|h6|l5|d3 | French Developed | 138 | 0.329 | -0.057 to 0.715 | 0.122 to 0.536 | 0.7314 | not determined (MDC 0.70) | 45 | 0.309 | 1.0000 | not determined (MDC not reached) | 81 | 0.330 | 0.9729 | effects at or above 0.90 excluded | - |
| S2|french_developed|h6|l5|d6 | French Developed | 135 | 0.363 | -0.056 to 0.781 | 0.123 to 0.602 | 0.8169 | effects at or above 0.80 excluded | 42 | 0.460 | 0.9983 | not determined (MDC not reached) | 81 | 0.324 | 0.9964 | not determined (MDC not reached) | - |
| S2|french_developed|h6|l6|level | French Developed | 140 | -0.176 | -0.660 to 0.309 | -0.600 to 0.248 | 1.0000 | effects at or above 0.85 excluded | 47 | 0.145 | 1.0000 | not determined (MDC not reached) | 80 | -0.284 | 0.9997 | not determined (MDC not reached) | - |
| S2|french_developed|h6|l6|d1 | French Developed | 139 | 0.252 | -0.023 to 0.527 | 0.098 to 0.405 | 0.4936 | not determined (MDC 0.50) | 46 | 0.178 | 1.0000 | effects at or above 0.75 excluded | 80 | 0.264 | 0.8876 | effects at or above 0.65 excluded | - |
| S2|french_developed|h6|l6|d3 | French Developed | 137 | 0.300 | -0.058 to 0.658 | 0.102 to 0.498 | 0.8735 | effects at or above 0.75 excluded | 44 | 0.332 | 1.0000 | not determined (MDC not reached) | 80 | 0.289 | 0.9956 | effects at or above 0.95 excluded | - |
| S2|french_developed|h6|l6|d6 | French Developed | 134 | 0.309 | -0.076 to 0.695 | 0.072 to 0.547 | 0.9482 | effects at or above 0.80 excluded | 41 | 0.462 | 0.9986 | not determined (MDC not reached) | 80 | 0.256 | 0.9998 | not determined (MDC not reached) | - |
| S2|french_developed|h12|l1|level | French Developed | 139 | -0.109 | -0.686 to 0.467 | -0.635 to 0.417 | 1.0000 | not determined (MDC not reached) | 46 | 0.030 | 1.0000 | not determined (MDC not reached) | 79 | -0.220 | 1.0000 | not determined (MDC not reached) | - |
| S2|french_developed|h12|l1|d1 | French Developed | 138 | 0.251 | -0.030 to 0.532 | 0.106 to 0.397 | 0.6306 | effects at or above 0.55 excluded | 45 | 0.126 | 1.0000 | effects at or above 0.70 excluded | 79 | 0.305 | 0.8906 | effects at or above 0.75 excluded | - |
| S2|french_developed|h12|l1|d3 | French Developed | 136 | 0.382 | -0.066 to 0.830 | 0.166 to 0.598 | 0.6938 | not determined (MDC 0.80) | 43 | 0.156 | 1.0000 | not determined (MDC not reached) | 79 | 0.445 | 0.9422 | not determined (MDC not reached) | - |
| S2|french_developed|h12|l1|d6 | French Developed | 133 | 0.475 | -0.052 to 1.002 | 0.257 to 0.692 | 0.6475 | not determined (MDC 0.90) | 40 | 0.368 | 1.0000 | not determined (MDC not reached) | 79 | 0.495 | 0.9710 | not determined (MDC not reached) | - |
| S2|french_developed|h12|l2|level | French Developed | 138 | -0.184 | -0.783 to 0.415 | -0.684 to 0.316 | 1.0000 | not determined (MDC not reached) | 45 | -0.014 | 1.0000 | not determined (MDC not reached) | 78 | -0.336 | 0.9999 | not determined (MDC not reached) | - |
| S2|french_developed|h12|l2|d1 | French Developed | 137 | 0.241 | -0.045 to 0.527 | 0.096 to 0.386 | 0.7161 | effects at or above 0.55 excluded | 44 | 0.081 | 1.0000 | effects at or above 0.70 excluded | 78 | 0.288 | 0.9476 | effects at or above 0.75 excluded | - |
| S2|french_developed|h12|l2|d3 | French Developed | 135 | 0.370 | -0.065 to 0.805 | 0.170 to 0.570 | 0.7390 | not determined (MDC 0.80) | 42 | 0.227 | 1.0000 | not determined (MDC not reached) | 78 | 0.399 | 0.9801 | not determined (MDC not reached) | - |
| S2|french_developed|h12|l2|d6 | French Developed | 132 | 0.437 | -0.060 to 0.934 | 0.230 to 0.644 | 0.7813 | effects at or above 0.95 excluded | 39 | 0.383 | 1.0000 | not determined (MDC not reached) | 78 | 0.435 | 0.9931 | not determined (MDC not reached) | - |
| S2|french_developed|h12|l3|level | French Developed | 137 | -0.258 | -0.884 to 0.367 | -0.721 to 0.204 | 0.9999 | not determined (MDC not reached) | 44 | -0.048 | 1.0000 | not determined (MDC not reached) | 77 | -0.441 | 0.9986 | not determined (MDC not reached) | - |
| S2|french_developed|h12|l3|d1 | French Developed | 136 | 0.216 | -0.054 to 0.485 | 0.070 to 0.361 | 0.8482 | effects at or above 0.55 excluded | 43 | 0.082 | 1.0000 | effects at or above 0.75 excluded | 77 | 0.246 | 0.9873 | effects at or above 0.75 excluded | - |
| S2|french_developed|h12|l3|d3 | French Developed | 134 | 0.353 | -0.063 to 0.770 | 0.175 to 0.532 | 0.8014 | effects at or above 0.80 excluded | 41 | 0.286 | 1.0000 | not determined (MDC not reached) | 77 | 0.359 | 0.9937 | not determined (MDC not reached) | - |
| S2|french_developed|h12|l3|d6 | French Developed | 131 | 0.393 | -0.071 to 0.857 | 0.181 to 0.606 | 0.9033 | effects at or above 0.95 excluded | 38 | 0.416 | 1.0000 | not determined (MDC not reached) | 77 | 0.377 | 0.9989 | not determined (MDC not reached) | - |
| S2|french_developed|h12|l4|level | French Developed | 136 | -0.323 | -0.975 to 0.330 | -0.736 to 0.090 | 0.9982 | not determined (MDC not reached) | 43 | -0.074 | 1.0000 | not determined (MDC not reached) | 76 | -0.519 | 0.9913 | not determined (MDC not reached) | - |
| S2|french_developed|h12|l4|d1 | French Developed | 135 | 0.231 | -0.028 to 0.490 | 0.113 to 0.348 | 0.7683 | effects at or above 0.55 excluded | 42 | 0.265 | 0.9968 | effects at or above 0.75 excluded | 76 | 0.215 | 0.9976 | effects at or above 0.75 excluded | - |
| S2|french_developed|h12|l4|d3 | French Developed | 133 | 0.372 | -0.030 to 0.773 | 0.201 to 0.542 | 0.7296 | effects at or above 0.80 excluded | 40 | 0.420 | 0.9961 | not determined (MDC not reached) | 76 | 0.353 | 0.9953 | not determined (MDC not reached) | - |
| S2|french_developed|h12|l4|d6 | French Developed | 130 | 0.343 | -0.094 to 0.780 | 0.122 to 0.563 | 0.9726 | effects at or above 0.95 excluded | 37 | 0.499 | 0.9992 | not determined (MDC not reached) | 76 | 0.301 | 0.9999 | not determined (MDC not reached) | - |
| S2|french_developed|h12|l5|level | French Developed | 135 | -0.389 | -1.071 to 0.293 | -0.751 to -0.027 | 0.9883 | not determined (MDC not reached) | 42 | -0.166 | 1.0000 | not determined (MDC not reached) | 75 | -0.593 | 0.9704 | not determined (MDC not reached) | - |
| S2|french_developed|h12|l5|d1 | French Developed | 134 | 0.210 | -0.043 to 0.463 | 0.086 to 0.335 | 0.8763 | effects at or above 0.55 excluded | 41 | 0.204 | 1.0000 | effects at or above 0.80 excluded | 75 | 0.208 | 0.9986 | effects at or above 0.75 excluded | - |
| S2|french_developed|h12|l5|d3 | French Developed | 132 | 0.322 | -0.048 to 0.692 | 0.149 to 0.495 | 0.9073 | effects at or above 0.80 excluded | 39 | 0.363 | 0.9999 | not determined (MDC not reached) | 75 | 0.297 | 0.9994 | not determined (MDC not reached) | - |
| S2|french_developed|h12|l5|d6 | French Developed | 129 | 0.275 | -0.145 to 0.694 | 0.039 to 0.510 | 0.9975 | effects at or above 0.95 excluded | 36 | 0.460 | 0.9998 | not determined (MDC not reached) | 75 | 0.222 | 1.0000 | not determined (MDC not reached) | - |
| S2|french_developed|h12|l6|level | French Developed | 134 | -0.450 | -1.159 to 0.259 | -0.756 to -0.144 | 0.9528 | not determined (MDC not reached) | 41 | -0.244 | 1.0000 | not determined (MDC not reached) | 74 | -0.658 | 0.9233 | not determined (MDC not reached) | - |
| S2|french_developed|h12|l6|d1 | French Developed | 133 | 0.246 | 0.004 to 0.488 | 0.105 to 0.387 | 0.6775 | effects at or above 0.55 excluded | 40 | 0.327 | 0.9709 | effects at or above 0.80 excluded | 74 | 0.236 | 0.9937 | effects at or above 0.80 excluded | - |
| S2|french_developed|h12|l6|d3 | French Developed | 131 | 0.266 | -0.076 to 0.608 | 0.068 to 0.463 | 0.9856 | effects at or above 0.80 excluded | 38 | 0.345 | 1.0000 | not determined (MDC not reached) | 74 | 0.242 | 0.9999 | not determined (MDC not reached) | - |
| S2|french_developed|h12|l6|d6 | French Developed | 128 | 0.206 | -0.201 to 0.613 | -0.033 to 0.445 | 0.9999 | effects at or above 0.95 excluded | 35 | 0.480 | 0.9998 | not determined (MDC not reached) | 74 | 0.131 | 1.0000 | not determined (MDC not reached) | - |
| S2|french_europe|h1|l1|level | French Europe | 150 | 0.065 | -0.102 to 0.232 | -0.095 to 0.225 | 1.0000 | effects at or above 0.40 excluded | 57 | -0.014 | 1.0000 | effects at or above 0.60 excluded | 90 | 0.081 | 1.0000 | effects at or above 0.50 excluded | - |
| S2|french_europe|h1|l1|d1 | French Europe | 149 | 0.083 | -0.050 to 0.216 | -0.025 to 0.191 | 0.9999 | effects at or above 0.45 excluded | 56 | 0.070 | 1.0000 | effects at or above 0.65 excluded | 90 | 0.080 | 1.0000 | effects at or above 0.55 excluded | - |
| S2|french_europe|h1|l1|d3 | French Europe | 147 | 0.138 | -0.018 to 0.294 | 0.014 to 0.263 | 0.9525 | effects at or above 0.40 excluded | 54 | 0.040 | 1.0000 | effects at or above 0.60 excluded | 90 | 0.162 | 0.9763 | effects at or above 0.50 excluded | - |
| S2|french_europe|h1|l1|d6 | French Europe | 144 | 0.131 | -0.071 to 0.334 | -0.010 to 0.273 | 0.9706 | effects at or above 0.40 excluded | 51 | -0.054 | 1.0000 | effects at or above 0.65 excluded | 90 | 0.188 | 0.9010 | effects at or above 0.50 excluded | - |
| S2|french_europe|h1|l2|level | French Europe | 149 | 0.036 | -0.134 to 0.205 | -0.128 to 0.200 | 1.0000 | effects at or above 0.40 excluded | 56 | -0.072 | 1.0000 | effects at or above 0.60 excluded | 89 | 0.064 | 1.0000 | effects at or above 0.50 excluded | - |
| S2|french_europe|h1|l2|d1 | French Europe | 148 | 0.079 | -0.075 to 0.233 | -0.055 to 0.213 | 0.9999 | effects at or above 0.40 excluded | 55 | -0.006 | 1.0000 | effects at or above 0.65 excluded | 89 | 0.104 | 0.9999 | effects at or above 0.55 excluded | - |
| S2|french_europe|h1|l2|d3 | French Europe | 146 | 0.093 | -0.064 to 0.249 | -0.044 to 0.229 | 0.9993 | effects at or above 0.40 excluded | 53 | -0.057 | 1.0000 | effects at or above 0.60 excluded | 89 | 0.137 | 0.9978 | effects at or above 0.55 excluded | - |
| S2|french_europe|h1|l2|d6 | French Europe | 143 | 0.090 | -0.113 to 0.293 | -0.076 to 0.255 | 0.9994 | effects at or above 0.45 excluded | 50 | -0.071 | 1.0000 | effects at or above 0.65 excluded | 89 | 0.140 | 0.9953 | effects at or above 0.50 excluded | - |
| S2|french_europe|h1|l3|level | French Europe | 148 | 0.010 | -0.165 to 0.185 | -0.160 to 0.180 | 1.0000 | effects at or above 0.40 excluded | 55 | -0.081 | 1.0000 | effects at or above 0.60 excluded | 88 | 0.020 | 1.0000 | effects at or above 0.50 excluded | - |
| S2|french_europe|h1|l3|d1 | French Europe | 147 | 0.094 | -0.049 to 0.238 | -0.015 to 0.203 | 0.9993 | effects at or above 0.40 excluded | 54 | 0.004 | 1.0000 | effects at or above 0.60 excluded | 88 | 0.123 | 0.9994 | effects at or above 0.55 excluded | - |
| S2|french_europe|h1|l3|d3 | French Europe | 145 | 0.019 | -0.150 to 0.188 | -0.130 to 0.168 | 1.0000 | effects at or above 0.40 excluded | 52 | -0.137 | 1.0000 | effects at or above 0.60 excluded | 88 | 0.063 | 1.0000 | effects at or above 0.55 excluded | - |
| S2|french_europe|h1|l3|d6 | French Europe | 142 | 0.085 | -0.119 to 0.289 | -0.070 to 0.239 | 0.9998 | effects at or above 0.45 excluded | 49 | -0.044 | 1.0000 | effects at or above 0.65 excluded | 88 | 0.124 | 0.9988 | effects at or above 0.50 excluded | - |
| S2|french_europe|h1|l4|level | French Europe | 147 | -0.019 | -0.195 to 0.157 | -0.192 to 0.155 | 1.0000 | effects at or above 0.40 excluded | 54 | -0.083 | 1.0000 | effects at or above 0.65 excluded | 87 | -0.004 | 1.0000 | effects at or above 0.50 excluded | - |
| S2|french_europe|h1|l4|d1 | French Europe | 146 | 0.001 | -0.151 to 0.153 | -0.158 to 0.160 | 1.0000 | effects at or above 0.45 excluded | 53 | -0.099 | 1.0000 | effects at or above 0.65 excluded | 87 | 0.033 | 1.0000 | effects at or above 0.55 excluded | - |
| S2|french_europe|h1|l4|d3 | French Europe | 144 | 0.071 | -0.169 to 0.311 | -0.117 to 0.258 | 1.0000 | effects at or above 0.45 excluded | 51 | -0.104 | 1.0000 | effects at or above 0.65 excluded | 87 | 0.129 | 0.9986 | effects at or above 0.50 excluded | - |
| S2|french_europe|h1|l4|d6 | French Europe | 141 | 0.052 | -0.155 to 0.258 | -0.108 to 0.211 | 1.0000 | effects at or above 0.40 excluded | 48 | -0.044 | 1.0000 | effects at or above 0.70 excluded | 87 | 0.089 | 0.9999 | effects at or above 0.50 excluded | - |
| S2|french_europe|h1|l5|level | French Europe | 146 | -0.010 | -0.185 to 0.166 | -0.178 to 0.159 | 1.0000 | effects at or above 0.40 excluded | 53 | 0.022 | 1.0000 | effects at or above 0.65 excluded | 86 | -0.021 | 1.0000 | effects at or above 0.50 excluded | - |
| S2|french_europe|h1|l5|d1 | French Europe | 145 | -0.053 | -0.227 to 0.120 | -0.190 to 0.084 | 1.0000 | effects at or above 0.45 excluded | 52 | -0.132 | 1.0000 | effects at or above 0.65 excluded | 86 | -0.036 | 1.0000 | effects at or above 0.55 excluded | - |
| S2|french_europe|h1|l5|d3 | French Europe | 143 | 0.049 | -0.181 to 0.280 | -0.157 to 0.255 | 1.0000 | effects at or above 0.45 excluded | 50 | -0.041 | 1.0000 | effects at or above 0.65 excluded | 86 | 0.079 | 1.0000 | effects at or above 0.50 excluded | - |
| S2|french_europe|h1|l5|d6 | French Europe | 140 | 0.086 | -0.132 to 0.304 | -0.081 to 0.253 | 0.9998 | effects at or above 0.45 excluded | 47 | 0.050 | 1.0000 | effects at or above 0.70 excluded | 86 | 0.104 | 0.9999 | effects at or above 0.50 excluded | - |
| S2|french_europe|h1|l6|level | French Europe | 145 | 0.009 | -0.170 to 0.187 | -0.172 to 0.189 | 1.0000 | effects at or above 0.40 excluded | 52 | 0.091 | 1.0000 | effects at or above 0.65 excluded | 85 | -0.018 | 1.0000 | effects at or above 0.50 excluded | - |
| S2|french_europe|h1|l6|d1 | French Europe | 144 | 0.186 | -0.152 to 0.525 | -0.048 to 0.420 | 0.6938 | not determined (MDC 0.45) | 51 | 0.048 | 1.0000 | effects at or above 0.65 excluded | 85 | 0.247 | 0.6399 | not determined (MDC 0.55) | - |
| S2|french_europe|h1|l6|d3 | French Europe | 142 | 0.112 | -0.110 to 0.334 | -0.081 to 0.304 | 0.9952 | effects at or above 0.40 excluded | 49 | 0.069 | 1.0000 | effects at or above 0.65 excluded | 85 | 0.130 | 0.9987 | effects at or above 0.55 excluded | - |
| S2|french_europe|h1|l6|d6 | French Europe | 139 | 0.154 | -0.061 to 0.370 | -0.032 to 0.340 | 0.8947 | effects at or above 0.45 excluded | 46 | 0.198 | 0.9999 | effects at or above 0.70 excluded | 85 | 0.154 | 0.9897 | effects at or above 0.55 excluded | - |
| S2|french_europe|h3|l1|level | French Europe | 148 | 0.072 | -0.230 to 0.374 | -0.172 to 0.316 | 1.0000 | effects at or above 0.65 excluded | 55 | -0.139 | 1.0000 | effects at or above 0.90 excluded | 88 | 0.105 | 1.0000 | effects at or above 0.80 excluded | - |
| S2|french_europe|h3|l1|d1 | French Europe | 147 | 0.150 | -0.025 to 0.324 | 0.016 to 0.283 | 0.9621 | effects at or above 0.45 excluded | 54 | 0.043 | 1.0000 | effects at or above 0.65 excluded | 88 | 0.178 | 0.9869 | effects at or above 0.60 excluded | - |
| S2|french_europe|h3|l1|d3 | French Europe | 145 | 0.151 | -0.106 to 0.408 | -0.026 to 0.328 | 0.9990 | effects at or above 0.60 excluded | 52 | -0.086 | 1.0000 | effects at or above 0.90 excluded | 88 | 0.219 | 0.9968 | effects at or above 0.75 excluded | - |
| S2|french_europe|h3|l1|d6 | French Europe | 142 | 0.192 | -0.167 to 0.550 | -0.051 to 0.435 | 0.9936 | effects at or above 0.65 excluded | 49 | -0.107 | 1.0000 | effects at or above 0.95 excluded | 88 | 0.282 | 0.9710 | effects at or above 0.80 excluded | - |
| S2|french_europe|h3|l2|level | French Europe | 147 | 0.023 | -0.284 to 0.330 | -0.239 to 0.285 | 1.0000 | effects at or above 0.65 excluded | 54 | -0.181 | 1.0000 | effects at or above 0.90 excluded | 87 | 0.056 | 1.0000 | effects at or above 0.80 excluded | - |
| S2|french_europe|h3|l2|d1 | French Europe | 146 | 0.108 | -0.066 to 0.283 | -0.018 to 0.235 | 0.9989 | effects at or above 0.45 excluded | 53 | -0.058 | 1.0000 | effects at or above 0.65 excluded | 87 | 0.162 | 0.9972 | effects at or above 0.60 excluded | - |
| S2|french_europe|h3|l2|d3 | French Europe | 144 | 0.113 | -0.177 to 0.403 | -0.073 to 0.300 | 1.0000 | effects at or above 0.65 excluded | 51 | -0.178 | 1.0000 | effects at or above 0.90 excluded | 87 | 0.202 | 0.9989 | effects at or above 0.75 excluded | - |
| S2|french_europe|h3|l2|d6 | French Europe | 141 | 0.146 | -0.216 to 0.508 | -0.105 to 0.397 | 0.9997 | effects at or above 0.65 excluded | 48 | -0.111 | 1.0000 | effects at or above 0.95 excluded | 87 | 0.225 | 0.9978 | effects at or above 0.80 excluded | - |
| S2|french_europe|h3|l3|level | French Europe | 146 | -0.005 | -0.316 to 0.305 | -0.280 to 0.269 | 1.0000 | effects at or above 0.65 excluded | 53 | -0.126 | 1.0000 | effects at or above 0.95 excluded | 86 | 0.002 | 1.0000 | effects at or above 0.80 excluded | - |
| S2|french_europe|h3|l3|d1 | French Europe | 145 | 0.027 | -0.162 to 0.216 | -0.122 to 0.176 | 1.0000 | effects at or above 0.45 excluded | 52 | -0.130 | 1.0000 | effects at or above 0.65 excluded | 86 | 0.074 | 1.0000 | effects at or above 0.60 excluded | - |
| S2|french_europe|h3|l3|d3 | French Europe | 143 | 0.089 | -0.254 to 0.433 | -0.124 to 0.303 | 1.0000 | effects at or above 0.65 excluded | 50 | -0.176 | 1.0000 | effects at or above 0.90 excluded | 86 | 0.169 | 0.9998 | effects at or above 0.75 excluded | - |
| S2|french_europe|h3|l3|d6 | French Europe | 140 | 0.142 | -0.228 to 0.512 | -0.103 to 0.386 | 0.9998 | effects at or above 0.65 excluded | 47 | -0.044 | 1.0000 | not determined (MDC not reached) | 86 | 0.199 | 0.9993 | effects at or above 0.80 excluded | - |
| S2|french_europe|h3|l4|level | French Europe | 145 | -0.007 | -0.319 to 0.305 | -0.291 to 0.277 | 1.0000 | effects at or above 0.65 excluded | 52 | -0.025 | 1.0000 | effects at or above 0.95 excluded | 85 | -0.021 | 1.0000 | effects at or above 0.80 excluded | - |
| S2|french_europe|h3|l4|d1 | French Europe | 144 | 0.081 | -0.189 to 0.350 | -0.065 to 0.226 | 1.0000 | effects at or above 0.45 excluded | 51 | -0.114 | 1.0000 | effects at or above 0.70 excluded | 85 | 0.145 | 0.9989 | effects at or above 0.60 excluded | - |
| S2|french_europe|h3|l4|d3 | French Europe | 142 | 0.150 | -0.251 to 0.551 | -0.122 to 0.421 | 0.9992 | effects at or above 0.60 excluded | 49 | -0.058 | 1.0000 | effects at or above 0.95 excluded | 85 | 0.215 | 0.9975 | effects at or above 0.75 excluded | - |
| S2|french_europe|h3|l4|d6 | French Europe | 139 | 0.179 | -0.196 to 0.553 | -0.079 to 0.436 | 0.9969 | effects at or above 0.65 excluded | 46 | 0.089 | 1.0000 | not determined (MDC not reached) | 85 | 0.210 | 0.9991 | effects at or above 0.80 excluded | - |
| S2|french_europe|h3|l5|level | French Europe | 144 | -0.020 | -0.313 to 0.272 | -0.303 to 0.262 | 1.0000 | effects at or above 0.65 excluded | 51 | 0.103 | 1.0000 | effects at or above 0.95 excluded | 84 | -0.071 | 1.0000 | effects at or above 0.85 excluded | - |
| S2|french_europe|h3|l5|d1 | French Europe | 143 | 0.067 | -0.194 to 0.328 | -0.127 to 0.262 | 1.0000 | effects at or above 0.45 excluded | 50 | -0.044 | 1.0000 | effects at or above 0.70 excluded | 84 | 0.101 | 0.9999 | effects at or above 0.60 excluded | - |
| S2|french_europe|h3|l5|d3 | French Europe | 141 | 0.118 | -0.209 to 0.444 | -0.142 to 0.378 | 1.0000 | effects at or above 0.65 excluded | 48 | 0.030 | 1.0000 | effects at or above 0.95 excluded | 84 | 0.144 | 0.9999 | effects at or above 0.75 excluded | - |
| S2|french_europe|h3|l5|d6 | French Europe | 138 | 0.195 | -0.142 to 0.533 | -0.064 to 0.455 | 0.9936 | effects at or above 0.65 excluded | 45 | 0.217 | 1.0000 | not determined (MDC not reached) | 84 | 0.192 | 0.9998 | effects at or above 0.80 excluded | - |
| S2|french_europe|h3|l6|level | French Europe | 143 | -0.031 | -0.320 to 0.257 | -0.303 to 0.240 | 1.0000 | effects at or above 0.70 excluded | 50 | 0.188 | 1.0000 | effects at or above 0.95 excluded | 83 | -0.099 | 1.0000 | effects at or above 0.85 excluded | - |
| S2|french_europe|h3|l6|d1 | French Europe | 142 | 0.138 | -0.113 to 0.388 | -0.055 to 0.330 | 0.9843 | effects at or above 0.45 excluded | 49 | 0.075 | 1.0000 | effects at or above 0.70 excluded | 83 | 0.161 | 0.9972 | effects at or above 0.60 excluded | - |
| S2|french_europe|h3|l6|d3 | French Europe | 140 | 0.133 | -0.143 to 0.409 | -0.069 to 0.335 | 0.9998 | effects at or above 0.65 excluded | 47 | 0.121 | 1.0000 | effects at or above 0.95 excluded | 83 | 0.137 | 0.9999 | effects at or above 0.80 excluded | - |
| S2|french_europe|h3|l6|d6 | French Europe | 137 | 0.212 | -0.091 to 0.515 | -0.023 to 0.447 | 0.9837 | effects at or above 0.65 excluded | 44 | 0.305 | 1.0000 | not determined (MDC not reached) | 83 | 0.184 | 0.9998 | effects at or above 0.80 excluded | - |
| S2|french_europe|h6|l1|level | French Europe | 145 | 0.047 | -0.381 to 0.475 | -0.365 to 0.459 | 1.0000 | effects at or above 0.85 excluded | 52 | -0.221 | 1.0000 | not determined (MDC not reached) | 85 | 0.063 | 1.0000 | not determined (MDC not reached) | - |
| S2|french_europe|h6|l1|d1 | French Europe | 144 | 0.167 | -0.083 to 0.417 | 0.021 to 0.313 | 0.9635 | effects at or above 0.50 excluded | 51 | -0.051 | 1.0000 | effects at or above 0.70 excluded | 85 | 0.240 | 0.9271 | effects at or above 0.65 excluded | - |
| S2|french_europe|h6|l1|d3 | French Europe | 142 | 0.216 | -0.182 to 0.615 | -0.030 to 0.463 | 0.9931 | effects at or above 0.70 excluded | 49 | -0.120 | 1.0000 | not determined (MDC not reached) | 85 | 0.321 | 0.9735 | effects at or above 0.90 excluded | - |
| S2|french_europe|h6|l1|d6 | French Europe | 139 | 0.272 | -0.240 to 0.785 | -0.038 to 0.582 | 0.9837 | effects at or above 0.80 excluded | 46 | -0.083 | 1.0000 | not determined (MDC not reached) | 85 | 0.367 | 0.9797 | not determined (MDC not reached) | - |
| S2|french_europe|h6|l2|level | French Europe | 144 | 0.002 | -0.412 to 0.415 | -0.417 to 0.420 | 1.0000 | effects at or above 0.85 excluded | 51 | -0.160 | 1.0000 | not determined (MDC not reached) | 84 | -0.011 | 1.0000 | not determined (MDC not reached) | - |
| S2|french_europe|h6|l2|d1 | French Europe | 143 | 0.124 | -0.129 to 0.378 | -0.031 to 0.279 | 0.9986 | effects at or above 0.50 excluded | 50 | -0.078 | 1.0000 | effects at or above 0.70 excluded | 84 | 0.191 | 0.9943 | effects at or above 0.65 excluded | - |
| S2|french_europe|h6|l2|d3 | French Europe | 141 | 0.168 | -0.237 to 0.573 | -0.090 to 0.426 | 0.9995 | effects at or above 0.75 excluded | 48 | -0.150 | 1.0000 | not determined (MDC not reached) | 84 | 0.258 | 0.9984 | effects at or above 0.90 excluded | - |
| S2|french_europe|h6|l2|d6 | French Europe | 138 | 0.251 | -0.234 to 0.735 | -0.061 to 0.563 | 0.9936 | effects at or above 0.80 excluded | 45 | 0.020 | 1.0000 | not determined (MDC not reached) | 84 | 0.311 | 0.9972 | not determined (MDC not reached) | - |
| S2|french_europe|h6|l3|level | French Europe | 143 | -0.026 | -0.433 to 0.381 | -0.442 to 0.391 | 1.0000 | effects at or above 0.85 excluded | 50 | -0.057 | 1.0000 | not determined (MDC not reached) | 83 | -0.070 | 1.0000 | not determined (MDC not reached) | - |
| S2|french_europe|h6|l3|d1 | French Europe | 142 | 0.118 | -0.137 to 0.373 | -0.049 to 0.285 | 0.9993 | effects at or above 0.50 excluded | 49 | -0.063 | 1.0000 | effects at or above 0.70 excluded | 83 | 0.173 | 0.9985 | effects at or above 0.65 excluded | - |
| S2|french_europe|h6|l3|d3 | French Europe | 140 | 0.164 | -0.251 to 0.580 | -0.102 to 0.430 | 0.9997 | effects at or above 0.75 excluded | 47 | -0.099 | 1.0000 | not determined (MDC not reached) | 83 | 0.231 | 0.9994 | effects at or above 0.90 excluded | - |
| S2|french_europe|h6|l3|d6 | French Europe | 137 | 0.260 | -0.201 to 0.720 | -0.040 to 0.559 | 0.9914 | effects at or above 0.80 excluded | 44 | 0.131 | 1.0000 | not determined (MDC not reached) | 83 | 0.286 | 0.9991 | not determined (MDC not reached) | - |
| S2|french_europe|h6|l4|level | French Europe | 142 | -0.052 | -0.457 to 0.352 | -0.468 to 0.364 | 1.0000 | effects at or above 0.90 excluded | 49 | 0.036 | 1.0000 | not determined (MDC not reached) | 82 | -0.116 | 1.0000 | not determined (MDC not reached) | - |
| S2|french_europe|h6|l4|d1 | French Europe | 141 | 0.076 | -0.183 to 0.336 | -0.096 to 0.248 | 1.0000 | effects at or above 0.50 excluded | 48 | -0.102 | 1.0000 | effects at or above 0.75 excluded | 82 | 0.121 | 0.9999 | effects at or above 0.65 excluded | - |
| S2|french_europe|h6|l4|d3 | French Europe | 139 | 0.208 | -0.215 to 0.631 | -0.080 to 0.495 | 0.9957 | effects at or above 0.75 excluded | 46 | 0.015 | 1.0000 | not determined (MDC not reached) | 82 | 0.248 | 0.9988 | effects at or above 0.90 excluded | - |
| S2|french_europe|h6|l4|d6 | French Europe | 136 | 0.264 | -0.170 to 0.699 | -0.036 to 0.565 | 0.9902 | effects at or above 0.80 excluded | 43 | 0.227 | 1.0000 | not determined (MDC not reached) | 82 | 0.266 | 0.9995 | not determined (MDC not reached) | - |
| S2|french_europe|h6|l5|level | French Europe | 141 | -0.062 | -0.475 to 0.351 | -0.482 to 0.358 | 1.0000 | effects at or above 0.90 excluded | 48 | 0.176 | 1.0000 | not determined (MDC not reached) | 81 | -0.149 | 1.0000 | not determined (MDC not reached) | - |
| S2|french_europe|h6|l5|d1 | French Europe | 140 | 0.120 | -0.156 to 0.397 | -0.053 to 0.294 | 0.9992 | effects at or above 0.50 excluded | 47 | 0.022 | 1.0000 | effects at or above 0.75 excluded | 81 | 0.142 | 0.9998 | effects at or above 0.65 excluded | - |
| S2|french_europe|h6|l5|d3 | French Europe | 138 | 0.226 | -0.158 to 0.611 | -0.052 to 0.505 | 0.9909 | effects at or above 0.75 excluded | 45 | 0.196 | 1.0000 | not determined (MDC not reached) | 81 | 0.229 | 0.9996 | effects at or above 0.90 excluded | - |
| S2|french_europe|h6|l5|d6 | French Europe | 135 | 0.303 | -0.103 to 0.710 | 0.010 to 0.596 | 0.9624 | effects at or above 0.85 excluded | 42 | 0.382 | 1.0000 | not determined (MDC not reached) | 81 | 0.268 | 0.9998 | not determined (MDC not reached) | - |
| S2|french_europe|h6|l6|level | French Europe | 140 | -0.089 | -0.517 to 0.339 | -0.500 to 0.322 | 1.0000 | effects at or above 0.90 excluded | 47 | 0.232 | 1.0000 | not determined (MDC not reached) | 80 | -0.188 | 1.0000 | not determined (MDC not reached) | - |
| S2|french_europe|h6|l6|d1 | French Europe | 139 | 0.198 | -0.077 to 0.472 | 0.006 to 0.389 | 0.8740 | effects at or above 0.50 excluded | 46 | 0.131 | 1.0000 | effects at or above 0.75 excluded | 80 | 0.206 | 0.9901 | effects at or above 0.70 excluded | - |
| S2|french_europe|h6|l6|d3 | French Europe | 137 | 0.239 | -0.107 to 0.586 | -0.000 to 0.479 | 0.9856 | effects at or above 0.75 excluded | 44 | 0.293 | 1.0000 | not determined (MDC not reached) | 80 | 0.218 | 0.9999 | effects at or above 0.95 excluded | - |
| S2|french_europe|h6|l6|d6 | French Europe | 134 | 0.296 | -0.077 to 0.670 | 0.019 to 0.574 | 0.9698 | effects at or above 0.85 excluded | 41 | 0.431 | 0.9997 | not determined (MDC not reached) | 80 | 0.243 | 0.9999 | not determined (MDC not reached) | - |
| S2|french_europe|h12|l1|level | French Europe | 139 | -0.074 | -0.617 to 0.469 | -0.588 to 0.440 | 1.0000 | not determined (MDC not reached) | 46 | -0.095 | 1.0000 | not determined (MDC not reached) | 79 | -0.146 | 1.0000 | not determined (MDC not reached) | - |
| S2|french_europe|h12|l1|d1 | French Europe | 138 | 0.209 | -0.073 to 0.492 | 0.063 to 0.356 | 0.8893 | effects at or above 0.55 excluded | 45 | 0.085 | 1.0000 | effects at or above 0.70 excluded | 79 | 0.261 | 0.9754 | effects at or above 0.75 excluded | - |
| S2|french_europe|h12|l1|d3 | French Europe | 136 | 0.320 | -0.132 to 0.772 | 0.079 to 0.561 | 0.9134 | effects at or above 0.80 excluded | 43 | 0.077 | 1.0000 | not determined (MDC not reached) | 79 | 0.393 | 0.9844 | not determined (MDC not reached) | - |
| S2|french_europe|h12|l1|d6 | French Europe | 133 | 0.384 | -0.161 to 0.929 | 0.095 to 0.673 | 0.9235 | effects at or above 0.95 excluded | 40 | 0.201 | 1.0000 | not determined (MDC not reached) | 79 | 0.428 | 0.9940 | not determined (MDC not reached) | - |
| S2|french_europe|h12|l2|level | French Europe | 138 | -0.131 | -0.689 to 0.427 | -0.612 to 0.350 | 1.0000 | not determined (MDC not reached) | 45 | -0.092 | 1.0000 | not determined (MDC not reached) | 78 | -0.246 | 1.0000 | not determined (MDC not reached) | - |
| S2|french_europe|h12|l2|d1 | French Europe | 137 | 0.203 | -0.083 to 0.489 | 0.069 to 0.337 | 0.9187 | effects at or above 0.55 excluded | 44 | 0.051 | 1.0000 | effects at or above 0.70 excluded | 78 | 0.249 | 0.9876 | effects at or above 0.75 excluded | - |
| S2|french_europe|h12|l2|d3 | French Europe | 135 | 0.308 | -0.138 to 0.753 | 0.074 to 0.541 | 0.9397 | effects at or above 0.80 excluded | 42 | 0.116 | 1.0000 | not determined (MDC not reached) | 78 | 0.357 | 0.9943 | not determined (MDC not reached) | - |
| S2|french_europe|h12|l2|d6 | French Europe | 132 | 0.341 | -0.173 to 0.855 | 0.067 to 0.615 | 0.9737 | effects at or above 0.95 excluded | 39 | 0.204 | 1.0000 | not determined (MDC not reached) | 78 | 0.360 | 0.9992 | not determined (MDC not reached) | - |
| S2|french_europe|h12|l3|level | French Europe | 137 | -0.188 | -0.768 to 0.391 | -0.633 to 0.256 | 1.0000 | not determined (MDC not reached) | 44 | -0.083 | 1.0000 | not determined (MDC not reached) | 77 | -0.344 | 0.9999 | not determined (MDC not reached) | - |
| S2|french_europe|h12|l3|d1 | French Europe | 136 | 0.183 | -0.090 to 0.457 | 0.023 to 0.343 | 0.9635 | effects at or above 0.55 excluded | 43 | 0.015 | 1.0000 | effects at or above 0.75 excluded | 77 | 0.231 | 0.9937 | effects at or above 0.75 excluded | - |
| S2|french_europe|h12|l3|d3 | French Europe | 134 | 0.286 | -0.149 to 0.720 | 0.051 to 0.520 | 0.9685 | effects at or above 0.80 excluded | 41 | 0.139 | 1.0000 | not determined (MDC not reached) | 77 | 0.319 | 0.9987 | not determined (MDC not reached) | - |
| S2|french_europe|h12|l3|d6 | French Europe | 131 | 0.303 | -0.179 to 0.784 | 0.026 to 0.579 | 0.9936 | effects at or above 0.95 excluded | 38 | 0.238 | 1.0000 | not determined (MDC not reached) | 77 | 0.307 | 0.9999 | not determined (MDC not reached) | - |
| S2|french_europe|h12|l4|level | French Europe | 136 | -0.239 | -0.841 to 0.364 | -0.634 to 0.157 | 1.0000 | not determined (MDC not reached) | 43 | -0.052 | 1.0000 | not determined (MDC not reached) | 76 | -0.423 | 0.9992 | not determined (MDC not reached) | - |
| S2|french_europe|h12|l4|d1 | French Europe | 135 | 0.188 | -0.084 to 0.460 | 0.055 to 0.320 | 0.9578 | effects at or above 0.55 excluded | 42 | 0.163 | 1.0000 | effects at or above 0.75 excluded | 76 | 0.192 | 0.9992 | effects at or above 0.75 excluded | - |
| S2|french_europe|h12|l4|d3 | French Europe | 133 | 0.291 | -0.131 to 0.713 | 0.053 to 0.528 | 0.9632 | effects at or above 0.80 excluded | 40 | 0.244 | 1.0000 | not determined (MDC not reached) | 76 | 0.297 | 0.9992 | not determined (MDC not reached) | - |
| S2|french_europe|h12|l4|d6 | French Europe | 130 | 0.266 | -0.187 to 0.719 | -0.000 to 0.532 | 0.9983 | effects at or above 0.95 excluded | 37 | 0.341 | 1.0000 | not determined (MDC not reached) | 76 | 0.236 | 1.0000 | not determined (MDC not reached) | - |
| S2|french_europe|h12|l5|level | French Europe | 135 | -0.289 | -0.921 to 0.343 | -0.636 to 0.059 | 0.9995 | not determined (MDC not reached) | 42 | -0.078 | 1.0000 | not determined (MDC not reached) | 75 | -0.495 | 0.9960 | not determined (MDC not reached) | - |
| S2|french_europe|h12|l5|d1 | French Europe | 134 | 0.162 | -0.105 to 0.430 | 0.023 to 0.302 | 0.9904 | effects at or above 0.55 excluded | 41 | 0.103 | 1.0000 | effects at or above 0.80 excluded | 75 | 0.172 | 0.9998 | effects at or above 0.80 excluded | - |
| S2|french_europe|h12|l5|d3 | French Europe | 132 | 0.233 | -0.151 to 0.617 | 0.009 to 0.457 | 0.9967 | effects at or above 0.80 excluded | 39 | 0.207 | 1.0000 | not determined (MDC not reached) | 75 | 0.220 | 0.9999 | not determined (MDC not reached) | - |
| S2|french_europe|h12|l5|d6 | French Europe | 129 | 0.224 | -0.209 to 0.656 | -0.036 to 0.483 | 0.9998 | effects at or above 0.95 excluded | 36 | 0.356 | 1.0000 | not determined (MDC not reached) | 75 | 0.172 | 1.0000 | not determined (MDC not reached) | - |
| S2|french_europe|h12|l6|level | French Europe | 134 | -0.334 | -0.993 to 0.325 | -0.636 to -0.032 | 0.9980 | not determined (MDC not reached) | 41 | -0.101 | 1.0000 | not determined (MDC not reached) | 74 | -0.552 | 0.9874 | not determined (MDC not reached) | - |
| S2|french_europe|h12|l6|d1 | French Europe | 133 | 0.189 | -0.064 to 0.441 | 0.017 to 0.360 | 0.9554 | effects at or above 0.55 excluded | 40 | 0.204 | 1.0000 | effects at or above 0.80 excluded | 74 | 0.191 | 0.9994 | effects at or above 0.80 excluded | - |
| S2|french_europe|h12|l6|d3 | French Europe | 131 | 0.191 | -0.159 to 0.541 | -0.039 to 0.420 | 0.9997 | effects at or above 0.80 excluded | 38 | 0.227 | 1.0000 | not determined (MDC not reached) | 74 | 0.169 | 1.0000 | not determined (MDC not reached) | - |
| S2|french_europe|h12|l6|d6 | French Europe | 128 | 0.183 | -0.233 to 0.599 | -0.067 to 0.433 | 1.0000 | effects at or above 0.95 excluded | 35 | 0.423 | 1.0000 | not determined (MDC not reached) | 74 | 0.099 | 1.0000 | not determined (MDC not reached) | - |
| S2|french_japan|h1|l1|level | French Japan | 150 | 0.025 | -0.123 to 0.174 | -0.122 to 0.173 | 1.0000 | effects at or above 0.40 excluded | 57 | 0.105 | 1.0000 | effects at or above 0.60 excluded | 90 | -0.000 | 1.0000 | effects at or above 0.50 excluded | - |
| S2|french_japan|h1|l1|d1 | French Japan | 149 | 0.025 | -0.091 to 0.140 | -0.096 to 0.145 | 1.0000 | effects at or above 0.40 excluded | 56 | 0.115 | 1.0000 | effects at or above 0.60 excluded | 90 | -0.022 | 1.0000 | effects at or above 0.55 excluded | - |
| S2|french_japan|h1|l1|d3 | French Japan | 147 | 0.101 | -0.063 to 0.264 | -0.029 to 0.230 | 0.9975 | effects at or above 0.40 excluded | 54 | 0.028 | 1.0000 | effects at or above 0.65 excluded | 90 | 0.123 | 0.9991 | effects at or above 0.50 excluded | - |
| S2|french_japan|h1|l1|d6 | French Japan | 144 | 0.127 | -0.058 to 0.312 | -0.029 to 0.284 | 0.9716 | effects at or above 0.40 excluded | 51 | -0.040 | 1.0000 | effects at or above 0.65 excluded | 90 | 0.191 | 0.8838 | effects at or above 0.50 excluded | - |
| S2|french_japan|h1|l2|level | French Japan | 149 | 0.025 | -0.127 to 0.177 | -0.127 to 0.176 | 1.0000 | effects at or above 0.40 excluded | 56 | 0.090 | 1.0000 | effects at or above 0.65 excluded | 89 | 0.008 | 1.0000 | effects at or above 0.50 excluded | - |
| S2|french_japan|h1|l2|d1 | French Japan | 148 | 0.039 | -0.104 to 0.183 | -0.117 to 0.196 | 1.0000 | effects at or above 0.40 excluded | 55 | -0.006 | 1.0000 | effects at or above 0.65 excluded | 89 | 0.055 | 1.0000 | effects at or above 0.55 excluded | - |
| S2|french_japan|h1|l2|d3 | French Japan | 146 | 0.110 | -0.067 to 0.288 | -0.037 to 0.258 | 0.9952 | effects at or above 0.40 excluded | 53 | -0.083 | 1.0000 | effects at or above 0.65 excluded | 89 | 0.185 | 0.9430 | effects at or above 0.55 excluded | - |
| S2|french_japan|h1|l2|d6 | French Japan | 143 | 0.116 | -0.074 to 0.306 | -0.057 to 0.289 | 0.9905 | effects at or above 0.40 excluded | 50 | -0.071 | 1.0000 | effects at or above 0.65 excluded | 89 | 0.190 | 0.8971 | effects at or above 0.50 excluded | - |
| S2|french_japan|h1|l3|level | French Japan | 148 | 0.005 | -0.147 to 0.158 | -0.151 to 0.161 | 1.0000 | effects at or above 0.40 excluded | 55 | 0.051 | 1.0000 | effects at or above 0.65 excluded | 88 | -0.021 | 1.0000 | effects at or above 0.50 excluded | - |
| S2|french_japan|h1|l3|d1 | French Japan | 147 | 0.117 | -0.092 to 0.325 | -0.039 to 0.273 | 0.9936 | effects at or above 0.45 excluded | 54 | -0.075 | 1.0000 | effects at or above 0.65 excluded | 88 | 0.200 | 0.9087 | effects at or above 0.55 excluded | - |
| S2|french_japan|h1|l3|d3 | French Japan | 145 | 0.080 | -0.112 to 0.273 | -0.076 to 0.237 | 0.9999 | effects at or above 0.40 excluded | 52 | -0.144 | 1.0000 | effects at or above 0.65 excluded | 88 | 0.168 | 0.9729 | effects at or above 0.50 excluded | - |
| S2|french_japan|h1|l3|d6 | French Japan | 142 | 0.140 | -0.053 to 0.332 | -0.035 to 0.314 | 0.9379 | effects at or above 0.40 excluded | 49 | -0.044 | 1.0000 | effects at or above 0.65 excluded | 88 | 0.214 | 0.7635 | effects at or above 0.50 excluded | - |
| S2|french_japan|h1|l4|level | French Japan | 147 | -0.044 | -0.190 to 0.102 | -0.192 to 0.104 | 1.0000 | effects at or above 0.40 excluded | 54 | 0.017 | 1.0000 | effects at or above 0.65 excluded | 87 | -0.075 | 1.0000 | effects at or above 0.50 excluded | - |
| S2|french_japan|h1|l4|d1 | French Japan | 146 | 0.042 | -0.111 to 0.194 | -0.102 to 0.186 | 1.0000 | effects at or above 0.45 excluded | 53 | -0.088 | 1.0000 | effects at or above 0.65 excluded | 87 | 0.096 | 0.9999 | effects at or above 0.55 excluded | - |
| S2|french_japan|h1|l4|d3 | French Japan | 144 | 0.097 | -0.108 to 0.303 | -0.078 to 0.273 | 0.9986 | effects at or above 0.40 excluded | 51 | -0.085 | 1.0000 | effects at or above 0.65 excluded | 87 | 0.172 | 0.9574 | effects at or above 0.50 excluded | - |
| S2|french_japan|h1|l4|d6 | French Japan | 141 | 0.092 | -0.083 to 0.268 | -0.056 to 0.241 | 0.9992 | effects at or above 0.40 excluded | 48 | -0.029 | 1.0000 | effects at or above 0.65 excluded | 87 | 0.146 | 0.9926 | effects at or above 0.50 excluded | - |
| S2|french_japan|h1|l5|level | French Japan | 146 | -0.058 | -0.216 to 0.101 | -0.216 to 0.101 | 1.0000 | effects at or above 0.40 excluded | 53 | 0.056 | 1.0000 | effects at or above 0.65 excluded | 86 | -0.104 | 0.9999 | effects at or above 0.50 excluded | - |
| S2|french_japan|h1|l5|d1 | French Japan | 145 | -0.008 | -0.163 to 0.146 | -0.151 to 0.134 | 1.0000 | effects at or above 0.45 excluded | 52 | -0.094 | 1.0000 | effects at or above 0.65 excluded | 86 | 0.022 | 1.0000 | effects at or above 0.55 excluded | - |
| S2|french_japan|h1|l5|d3 | French Japan | 143 | 0.073 | -0.119 to 0.266 | -0.102 to 0.249 | 1.0000 | effects at or above 0.40 excluded | 50 | -0.011 | 1.0000 | effects at or above 0.65 excluded | 86 | 0.107 | 0.9998 | effects at or above 0.50 excluded | - |
| S2|french_japan|h1|l5|d6 | French Japan | 140 | 0.118 | -0.074 to 0.309 | -0.017 to 0.253 | 0.9881 | effects at or above 0.40 excluded | 47 | 0.098 | 1.0000 | effects at or above 0.65 excluded | 86 | 0.127 | 0.9987 | effects at or above 0.50 excluded | - |
| S2|french_japan|h1|l6|level | French Japan | 145 | -0.049 | -0.214 to 0.117 | -0.214 to 0.117 | 1.0000 | effects at or above 0.40 excluded | 52 | 0.140 | 1.0000 | effects at or above 0.65 excluded | 85 | -0.116 | 0.9995 | effects at or above 0.50 excluded | - |
| S2|french_japan|h1|l6|d1 | French Japan | 144 | 0.152 | -0.111 to 0.415 | -0.029 to 0.333 | 0.9114 | effects at or above 0.45 excluded | 51 | 0.041 | 1.0000 | effects at or above 0.65 excluded | 85 | 0.206 | 0.8905 | not determined (MDC 0.55) | - |
| S2|french_japan|h1|l6|d3 | French Japan | 142 | 0.136 | -0.053 to 0.325 | -0.028 to 0.301 | 0.9451 | effects at or above 0.40 excluded | 49 | 0.080 | 1.0000 | effects at or above 0.65 excluded | 85 | 0.162 | 0.9813 | effects at or above 0.50 excluded | - |
| S2|french_japan|h1|l6|d6 | French Japan | 139 | 0.112 | -0.078 to 0.303 | -0.034 to 0.259 | 0.9936 | effects at or above 0.40 excluded | 46 | 0.143 | 1.0000 | effects at or above 0.70 excluded | 85 | 0.104 | 0.9999 | effects at or above 0.50 excluded | - |
| S2|french_japan|h3|l1|level | French Japan | 148 | 0.032 | -0.243 to 0.307 | -0.215 to 0.279 | 1.0000 | effects at or above 0.65 excluded | 55 | 0.089 | 1.0000 | effects at or above 0.90 excluded | 88 | -0.010 | 1.0000 | effects at or above 0.85 excluded | - |
| S2|french_japan|h3|l1|d1 | French Japan | 147 | 0.111 | -0.076 to 0.299 | -0.026 to 0.249 | 0.9978 | effects at or above 0.45 excluded | 54 | 0.026 | 1.0000 | effects at or above 0.65 excluded | 88 | 0.145 | 0.9989 | effects at or above 0.60 excluded | - |
| S2|french_japan|h3|l1|d3 | French Japan | 145 | 0.179 | -0.123 to 0.482 | -0.016 to 0.375 | 0.9936 | effects at or above 0.60 excluded | 52 | -0.112 | 1.0000 | effects at or above 0.90 excluded | 88 | 0.298 | 0.9319 | effects at or above 0.75 excluded | - |
| S2|french_japan|h3|l1|d6 | French Japan | 142 | 0.236 | -0.107 to 0.579 | -0.036 to 0.508 | 0.9390 | effects at or above 0.65 excluded | 49 | -0.100 | 1.0000 | effects at or above 0.95 excluded | 88 | 0.370 | 0.7501 | not determined (MDC 0.80) | - |
| S2|french_japan|h3|l2|level | French Japan | 147 | -0.011 | -0.279 to 0.258 | -0.268 to 0.247 | 1.0000 | effects at or above 0.65 excluded | 54 | 0.035 | 1.0000 | effects at or above 0.90 excluded | 87 | -0.056 | 1.0000 | effects at or above 0.85 excluded | - |
| S2|french_japan|h3|l2|d1 | French Japan | 146 | 0.121 | -0.083 to 0.325 | -0.022 to 0.265 | 0.9966 | effects at or above 0.45 excluded | 53 | -0.100 | 1.0000 | effects at or above 0.65 excluded | 87 | 0.218 | 0.9433 | effects at or above 0.60 excluded | - |
| S2|french_japan|h3|l2|d3 | French Japan | 144 | 0.177 | -0.130 to 0.485 | -0.046 to 0.401 | 0.9945 | effects at or above 0.60 excluded | 51 | -0.185 | 1.0000 | effects at or above 0.90 excluded | 87 | 0.328 | 0.8454 | not determined (MDC 0.75) | - |
| S2|french_japan|h3|l2|d6 | French Japan | 141 | 0.215 | -0.118 to 0.547 | -0.061 to 0.490 | 0.9737 | effects at or above 0.65 excluded | 48 | -0.108 | 1.0000 | effects at or above 0.95 excluded | 87 | 0.342 | 0.8672 | not determined (MDC 0.80) | - |
| S2|french_japan|h3|l3|level | French Japan | 146 | -0.061 | -0.335 to 0.212 | -0.325 to 0.202 | 1.0000 | effects at or above 0.65 excluded | 53 | 0.014 | 1.0000 | effects at or above 0.90 excluded | 86 | -0.126 | 1.0000 | effects at or above 0.85 excluded | - |
| S2|french_japan|h3|l3|d1 | French Japan | 145 | 0.093 | -0.129 to 0.315 | -0.056 to 0.242 | 0.9998 | effects at or above 0.45 excluded | 52 | -0.149 | 1.0000 | effects at or above 0.65 excluded | 86 | 0.199 | 0.9716 | effects at or above 0.60 excluded | - |
| S2|french_japan|h3|l3|d3 | French Japan | 143 | 0.154 | -0.165 to 0.473 | -0.084 to 0.392 | 0.9986 | effects at or above 0.60 excluded | 50 | -0.152 | 1.0000 | effects at or above 0.90 excluded | 86 | 0.277 | 0.9569 | effects at or above 0.75 excluded | - |
| S2|french_japan|h3|l3|d6 | French Japan | 140 | 0.216 | -0.113 to 0.546 | -0.032 to 0.464 | 0.9706 | effects at or above 0.65 excluded | 47 | -0.016 | 1.0000 | effects at or above 0.95 excluded | 86 | 0.303 | 0.9545 | effects at or above 0.80 excluded | - |
| S2|french_japan|h3|l4|level | French Japan | 145 | -0.095 | -0.378 to 0.189 | -0.359 to 0.170 | 1.0000 | effects at or above 0.65 excluded | 52 | 0.065 | 1.0000 | effects at or above 0.90 excluded | 85 | -0.185 | 0.9999 | effects at or above 0.85 excluded | - |
| S2|french_japan|h3|l4|d1 | French Japan | 144 | 0.115 | -0.122 to 0.352 | -0.049 to 0.278 | 0.9976 | effects at or above 0.45 excluded | 51 | -0.088 | 1.0000 | effects at or above 0.70 excluded | 85 | 0.202 | 0.9575 | effects at or above 0.60 excluded | - |
| S2|french_japan|h3|l4|d3 | French Japan | 142 | 0.188 | -0.152 to 0.529 | -0.062 to 0.439 | 0.9859 | effects at or above 0.60 excluded | 49 | -0.025 | 1.0000 | effects at or above 0.90 excluded | 85 | 0.272 | 0.9653 | effects at or above 0.75 excluded | - |
| S2|french_japan|h3|l4|d6 | French Japan | 139 | 0.201 | -0.130 to 0.531 | -0.017 to 0.418 | 0.9868 | effects at or above 0.65 excluded | 46 | 0.085 | 1.0000 | effects at or above 0.95 excluded | 85 | 0.236 | 0.9973 | effects at or above 0.80 excluded | - |
| S2|french_japan|h3|l5|level | French Japan | 144 | -0.125 | -0.409 to 0.159 | -0.381 to 0.130 | 1.0000 | effects at or above 0.65 excluded | 51 | 0.144 | 1.0000 | effects at or above 0.90 excluded | 84 | -0.243 | 0.9979 | effects at or above 0.85 excluded | - |
| S2|french_japan|h3|l5|d1 | French Japan | 143 | 0.084 | -0.141 to 0.308 | -0.081 to 0.248 | 1.0000 | effects at or above 0.45 excluded | 50 | -0.022 | 1.0000 | effects at or above 0.65 excluded | 84 | 0.122 | 0.9998 | effects at or above 0.60 excluded | - |
| S2|french_japan|h3|l5|d3 | French Japan | 141 | 0.158 | -0.137 to 0.453 | -0.060 to 0.376 | 0.9977 | effects at or above 0.60 excluded | 48 | 0.041 | 1.0000 | effects at or above 0.90 excluded | 84 | 0.198 | 0.9991 | effects at or above 0.75 excluded | - |
| S2|french_japan|h3|l5|d6 | French Japan | 138 | 0.172 | -0.148 to 0.492 | -0.023 to 0.367 | 0.9976 | effects at or above 0.65 excluded | 45 | 0.180 | 1.0000 | effects at or above 0.95 excluded | 84 | 0.152 | 0.9999 | effects at or above 0.80 excluded | - |
| S2|french_japan|h3|l6|level | French Japan | 143 | -0.141 | -0.429 to 0.146 | -0.387 to 0.104 | 0.9998 | effects at or above 0.65 excluded | 50 | 0.218 | 1.0000 | effects at or above 0.95 excluded | 83 | -0.270 | 0.9927 | effects at or above 0.85 excluded | - |
| S2|french_japan|h3|l6|d1 | French Japan | 142 | 0.159 | -0.061 to 0.379 | 0.008 to 0.311 | 0.9275 | effects at or above 0.45 excluded | 49 | 0.084 | 1.0000 | effects at or above 0.65 excluded | 83 | 0.191 | 0.9805 | effects at or above 0.60 excluded | - |
| S2|french_japan|h3|l6|d3 | French Japan | 140 | 0.180 | -0.091 to 0.452 | 0.003 to 0.357 | 0.9936 | effects at or above 0.60 excluded | 47 | 0.132 | 1.0000 | effects at or above 0.90 excluded | 83 | 0.191 | 0.9995 | effects at or above 0.80 excluded | - |
| S2|french_japan|h3|l6|d6 | French Japan | 137 | 0.140 | -0.161 to 0.441 | -0.054 to 0.334 | 0.9998 | effects at or above 0.65 excluded | 44 | 0.212 | 1.0000 | not determined (MDC not reached) | 83 | 0.096 | 1.0000 | effects at or above 0.85 excluded | - |
| S2|french_japan|h6|l1|level | French Japan | 145 | -0.049 | -0.429 to 0.331 | -0.436 to 0.337 | 1.0000 | effects at or above 0.85 excluded | 52 | 0.018 | 1.0000 | not determined (MDC not reached) | 85 | -0.142 | 1.0000 | not determined (MDC not reached) | - |
| S2|french_japan|h6|l1|d1 | French Japan | 144 | 0.161 | -0.073 to 0.395 | 0.001 to 0.321 | 0.9737 | effects at or above 0.50 excluded | 51 | -0.050 | 1.0000 | effects at or above 0.75 excluded | 85 | 0.244 | 0.9144 | effects at or above 0.65 excluded | - |
| S2|french_japan|h6|l1|d3 | French Japan | 142 | 0.258 | -0.118 to 0.635 | -0.026 to 0.543 | 0.9544 | effects at or above 0.70 excluded | 49 | -0.124 | 1.0000 | not determined (MDC not reached) | 85 | 0.399 | 0.8300 | not determined (MDC 0.90) | - |
| S2|french_japan|h6|l1|d6 | French Japan | 139 | 0.310 | -0.135 to 0.755 | 0.011 to 0.609 | 0.9396 | effects at or above 0.80 excluded | 46 | -0.078 | 1.0000 | not determined (MDC not reached) | 85 | 0.428 | 0.9215 | not determined (MDC not reached) | - |
| S2|french_japan|h6|l2|level | French Japan | 144 | -0.101 | -0.476 to 0.274 | -0.488 to 0.285 | 1.0000 | effects at or above 0.85 excluded | 51 | 0.038 | 1.0000 | not determined (MDC not reached) | 84 | -0.215 | 0.9999 | not determined (MDC not reached) | - |
| S2|french_japan|h6|l2|d1 | French Japan | 143 | 0.142 | -0.100 to 0.385 | -0.034 to 0.318 | 0.9940 | effects at or above 0.50 excluded | 50 | -0.097 | 1.0000 | effects at or above 0.75 excluded | 84 | 0.237 | 0.9497 | effects at or above 0.65 excluded | - |
| S2|french_japan|h6|l2|d3 | French Japan | 141 | 0.234 | -0.132 to 0.601 | -0.050 to 0.518 | 0.9833 | effects at or above 0.70 excluded | 48 | -0.152 | 1.0000 | not determined (MDC not reached) | 84 | 0.367 | 0.9245 | effects at or above 0.90 excluded | - |
| S2|french_japan|h6|l2|d6 | French Japan | 138 | 0.275 | -0.149 to 0.699 | 0.001 to 0.550 | 0.9801 | effects at or above 0.80 excluded | 45 | -0.002 | 1.0000 | not determined (MDC not reached) | 84 | 0.352 | 0.9895 | not determined (MDC not reached) | - |
| S2|french_japan|h6|l3|level | French Japan | 143 | -0.148 | -0.525 to 0.230 | -0.524 to 0.229 | 1.0000 | effects at or above 0.85 excluded | 50 | 0.081 | 1.0000 | not determined (MDC not reached) | 83 | -0.281 | 0.9998 | not determined (MDC not reached) | - |
| S2|french_japan|h6|l3|d1 | French Japan | 142 | 0.177 | -0.068 to 0.422 | -0.010 to 0.364 | 0.9451 | effects at or above 0.50 excluded | 49 | -0.075 | 1.0000 | effects at or above 0.75 excluded | 83 | 0.274 | 0.8420 | effects at or above 0.65 excluded | - |
| S2|french_japan|h6|l3|d3 | French Japan | 140 | 0.236 | -0.128 to 0.600 | -0.022 to 0.494 | 0.9818 | effects at or above 0.70 excluded | 47 | -0.069 | 1.0000 | not determined (MDC not reached) | 83 | 0.328 | 0.9743 | effects at or above 0.90 excluded | - |
| S2|french_japan|h6|l3|d6 | French Japan | 137 | 0.258 | -0.152 to 0.669 | 0.009 to 0.508 | 0.9908 | effects at or above 0.80 excluded | 44 | 0.085 | 1.0000 | not determined (MDC not reached) | 83 | 0.290 | 0.9990 | not determined (MDC not reached) | - |
| S2|french_japan|h6|l4|level | French Japan | 142 | -0.201 | -0.586 to 0.185 | -0.564 to 0.162 | 0.9998 | effects at or above 0.85 excluded | 49 | 0.140 | 1.0000 | not determined (MDC not reached) | 82 | -0.353 | 0.9964 | not determined (MDC not reached) | - |
| S2|french_japan|h6|l4|d1 | French Japan | 141 | 0.118 | -0.106 to 0.341 | -0.040 to 0.276 | 0.9993 | effects at or above 0.50 excluded | 48 | -0.089 | 1.0000 | effects at or above 0.75 excluded | 82 | 0.183 | 0.9973 | effects at or above 0.65 excluded | - |
| S2|french_japan|h6|l4|d3 | French Japan | 139 | 0.221 | -0.146 to 0.587 | 0.003 to 0.439 | 0.9912 | effects at or above 0.70 excluded | 46 | 0.014 | 1.0000 | not determined (MDC not reached) | 82 | 0.264 | 0.9981 | effects at or above 0.90 excluded | - |
| S2|french_japan|h6|l4|d6 | French Japan | 136 | 0.198 | -0.202 to 0.598 | -0.025 to 0.422 | 0.9994 | effects at or above 0.80 excluded | 43 | 0.141 | 1.0000 | not determined (MDC not reached) | 82 | 0.187 | 1.0000 | not determined (MDC not reached) | - |
| S2|french_japan|h6|l5|level | French Japan | 141 | -0.229 | -0.629 to 0.171 | -0.596 to 0.139 | 0.9992 | effects at or above 0.90 excluded | 48 | 0.251 | 1.0000 | not determined (MDC not reached) | 81 | -0.399 | 0.9872 | not determined (MDC not reached) | - |
| S2|french_japan|h6|l5|d1 | French Japan | 140 | 0.149 | -0.095 to 0.394 | 0.017 to 0.282 | 0.9903 | effects at or above 0.50 excluded | 47 | 0.064 | 1.0000 | effects at or above 0.75 excluded | 81 | 0.165 | 0.9991 | effects at or above 0.65 excluded | - |
| S2|french_japan|h6|l5|d3 | French Japan | 138 | 0.192 | -0.163 to 0.547 | 0.003 to 0.382 | 0.9978 | effects at or above 0.75 excluded | 45 | 0.152 | 1.0000 | not determined (MDC not reached) | 81 | 0.184 | 0.9999 | effects at or above 0.90 excluded | - |
| S2|french_japan|h6|l5|d6 | French Japan | 135 | 0.188 | -0.206 to 0.582 | -0.038 to 0.414 | 0.9998 | effects at or above 0.80 excluded | 42 | 0.265 | 1.0000 | not determined (MDC not reached) | 81 | 0.128 | 1.0000 | not determined (MDC not reached) | - |
| S2|french_japan|h6|l6|level | French Japan | 140 | -0.269 | -0.682 to 0.144 | -0.631 to 0.094 | 0.9952 | effects at or above 0.90 excluded | 47 | 0.272 | 1.0000 | not determined (MDC not reached) | 80 | -0.442 | 0.9669 | not determined (MDC not reached) | - |
| S2|french_japan|h6|l6|d1 | French Japan | 139 | 0.148 | -0.097 to 0.393 | 0.019 to 0.277 | 0.9915 | effects at or above 0.50 excluded | 46 | 0.068 | 1.0000 | effects at or above 0.75 excluded | 80 | 0.152 | 0.9998 | effects at or above 0.70 excluded | - |
| S2|french_japan|h6|l6|d3 | French Japan | 137 | 0.159 | -0.177 to 0.494 | -0.027 to 0.345 | 0.9998 | effects at or above 0.75 excluded | 44 | 0.184 | 1.0000 | not determined (MDC not reached) | 80 | 0.126 | 1.0000 | effects at or above 0.95 excluded | - |
| S2|french_japan|h6|l6|d6 | French Japan | 134 | 0.143 | -0.229 to 0.515 | -0.085 to 0.371 | 1.0000 | effects at or above 0.80 excluded | 41 | 0.259 | 1.0000 | not determined (MDC not reached) | 80 | 0.072 | 1.0000 | not determined (MDC not reached) | - |
| S2|french_japan|h12|l1|level | French Japan | 139 | -0.262 | -0.749 to 0.225 | -0.742 to 0.218 | 0.9998 | not determined (MDC not reached) | 46 | 0.126 | 1.0000 | not determined (MDC not reached) | 79 | -0.444 | 0.9986 | not determined (MDC not reached) | - |
| S2|french_japan|h12|l1|d1 | French Japan | 138 | 0.161 | -0.088 to 0.411 | 0.040 to 0.283 | 0.9902 | effects at or above 0.55 excluded | 45 | 0.050 | 1.0000 | effects at or above 0.70 excluded | 79 | 0.206 | 0.9986 | effects at or above 0.75 excluded | - |
| S2|french_japan|h12|l1|d3 | French Japan | 136 | 0.256 | -0.144 to 0.657 | 0.052 to 0.461 | 0.9897 | effects at or above 0.80 excluded | 43 | -0.041 | 1.0000 | not determined (MDC not reached) | 79 | 0.337 | 0.9976 | not determined (MDC not reached) | - |
| S2|french_japan|h12|l1|d6 | French Japan | 133 | 0.287 | -0.177 to 0.752 | 0.082 to 0.493 | 0.9952 | effects at or above 0.95 excluded | 40 | 0.101 | 1.0000 | not determined (MDC not reached) | 79 | 0.322 | 0.9998 | not determined (MDC not reached) | - |
| S2|french_japan|h12|l2|level | French Japan | 138 | -0.316 | -0.820 to 0.188 | -0.770 to 0.138 | 0.9986 | not determined (MDC not reached) | 45 | 0.089 | 1.0000 | not determined (MDC not reached) | 78 | -0.521 | 0.9911 | not determined (MDC not reached) | - |
| S2|french_japan|h12|l2|d1 | French Japan | 137 | 0.176 | -0.081 to 0.433 | 0.041 to 0.311 | 0.9768 | effects at or above 0.55 excluded | 44 | -0.011 | 1.0000 | effects at or above 0.70 excluded | 78 | 0.235 | 0.9936 | effects at or above 0.80 excluded | - |
| S2|french_japan|h12|l2|d3 | French Japan | 135 | 0.242 | -0.146 to 0.631 | 0.050 to 0.435 | 0.9943 | effects at or above 0.80 excluded | 42 | -0.009 | 1.0000 | not determined (MDC not reached) | 78 | 0.302 | 0.9992 | not determined (MDC not reached) | - |
| S2|french_japan|h12|l2|d6 | French Japan | 132 | 0.239 | -0.199 to 0.678 | 0.048 to 0.431 | 0.9993 | effects at or above 0.95 excluded | 39 | 0.099 | 1.0000 | not determined (MDC not reached) | 78 | 0.245 | 1.0000 | not determined (MDC not reached) | - |
| S2|french_japan|h12|l3|level | French Japan | 137 | -0.381 | -0.907 to 0.146 | -0.795 to 0.033 | 0.9908 | not determined (MDC not reached) | 44 | 0.047 | 1.0000 | not determined (MDC not reached) | 77 | -0.603 | 0.9665 | not determined (MDC not reached) | - |
| S2|french_japan|h12|l3|d1 | French Japan | 136 | 0.130 | -0.110 to 0.371 | 0.003 to 0.258 | 0.9990 | effects at or above 0.55 excluded | 43 | -0.132 | 1.0000 | effects at or above 0.75 excluded | 77 | 0.189 | 0.9994 | effects at or above 0.75 excluded | - |
| S2|french_japan|h12|l3|d3 | French Japan | 134 | 0.214 | -0.156 to 0.584 | 0.046 to 0.381 | 0.9984 | effects at or above 0.80 excluded | 41 | 0.025 | 1.0000 | not determined (MDC not reached) | 77 | 0.244 | 0.9999 | not determined (MDC not reached) | - |
| S2|french_japan|h12|l3|d6 | French Japan | 131 | 0.176 | -0.231 to 0.584 | -0.012 to 0.364 | 1.0000 | effects at or above 0.95 excluded | 38 | 0.144 | 1.0000 | not determined (MDC not reached) | 77 | 0.144 | 1.0000 | not determined (MDC not reached) | - |
| S2|french_japan|h12|l4|level | French Japan | 136 | -0.428 | -0.979 to 0.124 | -0.798 to -0.057 | 0.9694 | not determined (MDC not reached) | 43 | 0.080 | 1.0000 | not determined (MDC not reached) | 76 | -0.659 | 0.9242 | not determined (MDC not reached) | - |
| S2|french_japan|h12|l4|d1 | French Japan | 135 | 0.139 | -0.094 to 0.372 | 0.038 to 0.240 | 0.9978 | effects at or above 0.55 excluded | 42 | 0.118 | 1.0000 | effects at or above 0.75 excluded | 76 | 0.140 | 0.9999 | effects at or above 0.80 excluded | - |
| S2|french_japan|h12|l4|d3 | French Japan | 133 | 0.197 | -0.156 to 0.550 | 0.045 to 0.349 | 0.9993 | effects at or above 0.80 excluded | 40 | 0.202 | 1.0000 | not determined (MDC not reached) | 76 | 0.175 | 1.0000 | not determined (MDC not reached) | - |
| S2|french_japan|h12|l4|d6 | French Japan | 130 | 0.118 | -0.267 to 0.503 | -0.087 to 0.324 | 1.0000 | effects at or above 0.95 excluded | 37 | 0.304 | 1.0000 | not determined (MDC not reached) | 76 | 0.039 | 1.0000 | not determined (MDC not reached) | - |
| S2|french_japan|h12|l5|level | French Japan | 135 | -0.472 | -1.050 to 0.106 | -0.801 to -0.143 | 0.9312 | not determined (MDC not reached) | 42 | 0.027 | 1.0000 | not determined (MDC not reached) | 75 | -0.704 | 0.8807 | not determined (MDC not reached) | - |
| S2|french_japan|h12|l5|d1 | French Japan | 134 | 0.125 | -0.098 to 0.348 | 0.026 to 0.224 | 0.9993 | effects at or above 0.55 excluded | 41 | 0.066 | 1.0000 | effects at or above 0.80 excluded | 75 | 0.126 | 1.0000 | effects at or above 0.80 excluded | - |
| S2|french_japan|h12|l5|d3 | French Japan | 132 | 0.136 | -0.190 to 0.463 | -0.021 to 0.294 | 1.0000 | effects at or above 0.80 excluded | 39 | 0.176 | 1.0000 | not determined (MDC not reached) | 75 | 0.085 | 1.0000 | not determined (MDC not reached) | - |
| S2|french_japan|h12|l5|d6 | French Japan | 129 | 0.056 | -0.315 to 0.427 | -0.179 to 0.291 | 1.0000 | effects at or above 0.95 excluded | 36 | 0.338 | 1.0000 | not determined (MDC not reached) | 75 | -0.053 | 1.0000 | not determined (MDC not reached) | - |
| S2|french_japan|h12|l6|level | French Japan | 134 | -0.511 | -1.115 to 0.093 | -0.802 to -0.221 | 0.8719 | not determined (MDC not reached) | 41 | -0.001 | 1.0000 | not determined (MDC not reached) | 74 | -0.747 | 0.8257 | not determined (MDC not reached) | - |
| S2|french_japan|h12|l6|d1 | French Japan | 133 | 0.098 | -0.113 to 0.309 | -0.015 to 0.212 | 1.0000 | effects at or above 0.55 excluded | 40 | 0.202 | 1.0000 | effects at or above 0.80 excluded | 74 | 0.059 | 1.0000 | effects at or above 0.80 excluded | - |
| S2|french_japan|h12|l6|d3 | French Japan | 131 | 0.060 | -0.245 to 0.366 | -0.120 to 0.240 | 1.0000 | effects at or above 0.80 excluded | 38 | 0.192 | 1.0000 | not determined (MDC not reached) | 74 | -0.018 | 1.0000 | not determined (MDC not reached) | - |
| S2|french_japan|h12|l6|d6 | French Japan | 128 | -0.024 | -0.385 to 0.337 | -0.275 to 0.227 | 1.0000 | effects at or above 0.95 excluded | 35 | 0.388 | 1.0000 | not determined (MDC not reached) | 74 | -0.160 | 1.0000 | not determined (MDC not reached) | - |
| S2|french_asia_pacific_ex_japan|h1|l1|level | French Asia Pacific ex Japan | 150 | 0.111 | -0.045 to 0.267 | -0.038 to 0.261 | 0.9852 | effects at or above 0.40 excluded | 57 | 0.077 | 1.0000 | effects at or above 0.60 excluded | 90 | 0.133 | 0.9931 | effects at or above 0.50 excluded | - |
| S2|french_asia_pacific_ex_japan|h1|l1|d1 | French Asia Pacific ex Japan | 149 | 0.140 | -0.032 to 0.312 | 0.038 to 0.242 | 0.9560 | effects at or above 0.40 excluded | 56 | 0.046 | 1.0000 | effects at or above 0.60 excluded | 90 | 0.177 | 0.9684 | effects at or above 0.55 excluded | - |
| S2|french_asia_pacific_ex_japan|h1|l1|d3 | French Asia Pacific ex Japan | 147 | 0.114 | -0.057 to 0.285 | -0.026 to 0.254 | 0.9892 | effects at or above 0.40 excluded | 54 | 0.051 | 1.0000 | effects at or above 0.60 excluded | 90 | 0.132 | 0.9960 | effects at or above 0.50 excluded | - |
| S2|french_asia_pacific_ex_japan|h1|l1|d6 | French Asia Pacific ex Japan | 144 | 0.134 | -0.053 to 0.322 | 0.010 to 0.259 | 0.9487 | effects at or above 0.40 excluded | 51 | -0.021 | 1.0000 | effects at or above 0.65 excluded | 90 | 0.191 | 0.8324 | effects at or above 0.50 excluded | - |
| S2|french_asia_pacific_ex_japan|h1|l2|level | French Asia Pacific ex Japan | 149 | 0.064 | -0.090 to 0.218 | -0.084 to 0.213 | 1.0000 | effects at or above 0.40 excluded | 56 | 0.040 | 1.0000 | effects at or above 0.60 excluded | 89 | 0.083 | 0.9999 | effects at or above 0.50 excluded | - |
| S2|french_asia_pacific_ex_japan|h1|l2|d1 | French Asia Pacific ex Japan | 148 | -0.032 | -0.172 to 0.108 | -0.179 to 0.115 | 1.0000 | effects at or above 0.45 excluded | 55 | -0.053 | 1.0000 | effects at or above 0.60 excluded | 89 | -0.031 | 1.0000 | effects at or above 0.55 excluded | - |
| S2|french_asia_pacific_ex_japan|h1|l2|d3 | French Asia Pacific ex Japan | 146 | 0.013 | -0.143 to 0.169 | -0.112 to 0.138 | 1.0000 | effects at or above 0.40 excluded | 53 | -0.076 | 1.0000 | effects at or above 0.60 excluded | 89 | 0.039 | 1.0000 | effects at or above 0.50 excluded | - |
| S2|french_asia_pacific_ex_japan|h1|l2|d6 | French Asia Pacific ex Japan | 143 | 0.082 | -0.100 to 0.264 | -0.058 to 0.222 | 0.9997 | effects at or above 0.40 excluded | 50 | -0.031 | 1.0000 | effects at or above 0.65 excluded | 89 | 0.121 | 0.9986 | effects at or above 0.50 excluded | - |
| S2|french_asia_pacific_ex_japan|h1|l3|level | French Asia Pacific ex Japan | 148 | 0.072 | -0.089 to 0.234 | -0.083 to 0.228 | 0.9999 | effects at or above 0.40 excluded | 55 | 0.046 | 1.0000 | effects at or above 0.60 excluded | 88 | 0.082 | 0.9999 | effects at or above 0.50 excluded | - |
| S2|french_asia_pacific_ex_japan|h1|l3|d1 | French Asia Pacific ex Japan | 147 | 0.102 | -0.060 to 0.264 | -0.010 to 0.214 | 0.9986 | effects at or above 0.45 excluded | 54 | 0.092 | 1.0000 | effects at or above 0.65 excluded | 88 | 0.101 | 0.9999 | effects at or above 0.55 excluded | - |
| S2|french_asia_pacific_ex_japan|h1|l3|d3 | French Asia Pacific ex Japan | 145 | 0.046 | -0.114 to 0.205 | -0.074 to 0.165 | 1.0000 | effects at or above 0.40 excluded | 52 | -0.053 | 1.0000 | effects at or above 0.65 excluded | 88 | 0.076 | 1.0000 | effects at or above 0.50 excluded | - |
| S2|french_asia_pacific_ex_japan|h1|l3|d6 | French Asia Pacific ex Japan | 142 | 0.136 | -0.048 to 0.321 | 0.008 to 0.264 | 0.9392 | effects at or above 0.40 excluded | 49 | 0.044 | 1.0000 | effects at or above 0.65 excluded | 88 | 0.172 | 0.9194 | effects at or above 0.50 excluded | - |
| S2|french_asia_pacific_ex_japan|h1|l4|level | French Asia Pacific ex Japan | 147 | 0.040 | -0.123 to 0.204 | -0.120 to 0.201 | 1.0000 | effects at or above 0.40 excluded | 54 | -0.001 | 1.0000 | effects at or above 0.60 excluded | 87 | 0.063 | 1.0000 | effects at or above 0.50 excluded | - |
| S2|french_asia_pacific_ex_japan|h1|l4|d1 | French Asia Pacific ex Japan | 146 | -0.045 | -0.211 to 0.120 | -0.194 to 0.103 | 1.0000 | effects at or above 0.45 excluded | 53 | -0.174 | 1.0000 | effects at or above 0.65 excluded | 87 | 0.004 | 1.0000 | effects at or above 0.55 excluded | - |
| S2|french_asia_pacific_ex_japan|h1|l4|d3 | French Asia Pacific ex Japan | 144 | 0.100 | -0.104 to 0.303 | -0.059 to 0.258 | 0.9978 | effects at or above 0.40 excluded | 51 | -0.062 | 1.0000 | effects at or above 0.65 excluded | 87 | 0.164 | 0.9669 | effects at or above 0.50 excluded | - |
| S2|french_asia_pacific_ex_japan|h1|l4|d6 | French Asia Pacific ex Japan | 141 | 0.118 | -0.067 to 0.304 | -0.016 to 0.253 | 0.9804 | effects at or above 0.40 excluded | 48 | 0.049 | 1.0000 | effects at or above 0.65 excluded | 87 | 0.156 | 0.9668 | effects at or above 0.50 excluded | - |
| S2|french_asia_pacific_ex_japan|h1|l5|level | French Asia Pacific ex Japan | 146 | 0.049 | -0.111 to 0.209 | -0.106 to 0.204 | 1.0000 | effects at or above 0.40 excluded | 53 | 0.047 | 1.0000 | effects at or above 0.60 excluded | 86 | 0.058 | 1.0000 | effects at or above 0.50 excluded | - |
| S2|french_asia_pacific_ex_japan|h1|l5|d1 | French Asia Pacific ex Japan | 145 | 0.025 | -0.109 to 0.159 | -0.108 to 0.158 | 1.0000 | effects at or above 0.45 excluded | 52 | -0.025 | 1.0000 | effects at or above 0.65 excluded | 86 | 0.039 | 1.0000 | effects at or above 0.55 excluded | - |
| S2|french_asia_pacific_ex_japan|h1|l5|d3 | French Asia Pacific ex Japan | 143 | 0.110 | -0.087 to 0.307 | -0.069 to 0.289 | 0.9945 | effects at or above 0.40 excluded | 50 | 0.017 | 1.0000 | effects at or above 0.65 excluded | 86 | 0.148 | 0.9876 | effects at or above 0.50 excluded | - |
| S2|french_asia_pacific_ex_japan|h1|l5|d6 | French Asia Pacific ex Japan | 140 | 0.182 | -0.016 to 0.379 | 0.044 to 0.319 | 0.5917 | effects at or above 0.40 excluded | 47 | 0.212 | 0.9985 | effects at or above 0.65 excluded | 86 | 0.184 | 0.8734 | effects at or above 0.50 excluded | - |
| S2|french_asia_pacific_ex_japan|h1|l6|level | French Asia Pacific ex Japan | 145 | 0.042 | -0.124 to 0.208 | -0.120 to 0.204 | 1.0000 | effects at or above 0.40 excluded | 52 | 0.061 | 1.0000 | effects at or above 0.60 excluded | 85 | 0.031 | 1.0000 | effects at or above 0.50 excluded | - |
| S2|french_asia_pacific_ex_japan|h1|l6|d1 | French Asia Pacific ex Japan | 144 | 0.210 | -0.067 to 0.487 | 0.055 to 0.365 | 0.4444 | not determined (MDC 0.45) | 51 | 0.097 | 1.0000 | effects at or above 0.65 excluded | 85 | 0.267 | 0.4810 | not determined (MDC 0.55) | - |
| S2|french_asia_pacific_ex_japan|h1|l6|d3 | French Asia Pacific ex Japan | 142 | 0.172 | -0.024 to 0.368 | 0.021 to 0.323 | 0.6956 | effects at or above 0.40 excluded | 49 | 0.142 | 1.0000 | effects at or above 0.65 excluded | 85 | 0.193 | 0.8652 | effects at or above 0.50 excluded | - |
| S2|french_asia_pacific_ex_japan|h1|l6|d6 | French Asia Pacific ex Japan | 139 | 0.217 | 0.015 to 0.420 | 0.072 to 0.362 | 0.2550 | not determined (MDC 0.40) | 46 | 0.329 | 0.6608 | not determined (MDC 0.65) | 85 | 0.198 | 0.8220 | effects at or above 0.50 excluded | - |
| S2|french_asia_pacific_ex_japan|h3|l1|level | French Asia Pacific ex Japan | 148 | 0.156 | -0.128 to 0.441 | -0.079 to 0.391 | 0.9989 | effects at or above 0.65 excluded | 55 | 0.094 | 1.0000 | effects at or above 0.90 excluded | 88 | 0.191 | 0.9994 | effects at or above 0.80 excluded | - |
| S2|french_asia_pacific_ex_japan|h3|l1|d1 | French Asia Pacific ex Japan | 147 | 0.125 | -0.072 to 0.323 | -0.038 to 0.289 | 0.9930 | effects at or above 0.45 excluded | 54 | 0.052 | 1.0000 | effects at or above 0.65 excluded | 88 | 0.149 | 0.9981 | effects at or above 0.55 excluded | - |
| S2|french_asia_pacific_ex_japan|h3|l1|d3 | French Asia Pacific ex Japan | 145 | 0.106 | -0.164 to 0.377 | -0.060 to 0.273 | 1.0000 | effects at or above 0.60 excluded | 52 | -0.046 | 1.0000 | effects at or above 0.90 excluded | 88 | 0.155 | 0.9999 | effects at or above 0.75 excluded | - |
| S2|french_asia_pacific_ex_japan|h3|l1|d6 | French Asia Pacific ex Japan | 142 | 0.221 | -0.106 to 0.548 | 0.020 to 0.421 | 0.9607 | effects at or above 0.65 excluded | 49 | -0.005 | 1.0000 | effects at or above 0.95 excluded | 88 | 0.311 | 0.9029 | not determined (MDC 0.75) | - |
| S2|french_asia_pacific_ex_japan|h3|l2|level | French Asia Pacific ex Japan | 147 | 0.114 | -0.175 to 0.403 | -0.131 to 0.359 | 1.0000 | effects at or above 0.65 excluded | 54 | 0.047 | 1.0000 | effects at or above 0.90 excluded | 87 | 0.149 | 0.9999 | effects at or above 0.80 excluded | - |
| S2|french_asia_pacific_ex_japan|h3|l2|d1 | French Asia Pacific ex Japan | 146 | 0.017 | -0.163 to 0.197 | -0.094 to 0.128 | 1.0000 | effects at or above 0.45 excluded | 53 | -0.081 | 1.0000 | effects at or above 0.65 excluded | 87 | 0.050 | 1.0000 | effects at or above 0.60 excluded | - |
| S2|french_asia_pacific_ex_japan|h3|l2|d3 | French Asia Pacific ex Japan | 144 | 0.100 | -0.174 to 0.373 | -0.047 to 0.246 | 1.0000 | effects at or above 0.60 excluded | 51 | -0.113 | 1.0000 | effects at or above 0.90 excluded | 87 | 0.178 | 0.9998 | effects at or above 0.75 excluded | - |
| S2|french_asia_pacific_ex_japan|h3|l2|d6 | French Asia Pacific ex Japan | 141 | 0.213 | -0.113 to 0.539 | 0.013 to 0.413 | 0.9692 | effects at or above 0.65 excluded | 48 | 0.037 | 1.0000 | effects at or above 0.95 excluded | 87 | 0.291 | 0.9430 | effects at or above 0.75 excluded | - |
| S2|french_asia_pacific_ex_japan|h3|l3|level | French Asia Pacific ex Japan | 146 | 0.104 | -0.189 to 0.396 | -0.150 to 0.358 | 1.0000 | effects at or above 0.65 excluded | 53 | 0.051 | 1.0000 | effects at or above 0.90 excluded | 86 | 0.132 | 1.0000 | effects at or above 0.80 excluded | - |
| S2|french_asia_pacific_ex_japan|h3|l3|d1 | French Asia Pacific ex Japan | 145 | 0.052 | -0.131 to 0.235 | -0.058 to 0.162 | 1.0000 | effects at or above 0.45 excluded | 52 | -0.065 | 1.0000 | effects at or above 0.65 excluded | 86 | 0.093 | 1.0000 | effects at or above 0.60 excluded | - |
| S2|french_asia_pacific_ex_japan|h3|l3|d3 | French Asia Pacific ex Japan | 143 | 0.160 | -0.139 to 0.458 | -0.022 to 0.342 | 0.9976 | effects at or above 0.60 excluded | 50 | -0.059 | 1.0000 | effects at or above 0.90 excluded | 86 | 0.247 | 0.9832 | effects at or above 0.75 excluded | - |
| S2|french_asia_pacific_ex_japan|h3|l3|d6 | French Asia Pacific ex Japan | 140 | 0.274 | -0.061 to 0.609 | 0.082 to 0.466 | 0.7648 | effects at or above 0.65 excluded | 47 | 0.176 | 1.0000 | effects at or above 0.95 excluded | 86 | 0.328 | 0.8364 | not determined (MDC 0.75) | - |
| S2|french_asia_pacific_ex_japan|h3|l4|level | French Asia Pacific ex Japan | 145 | 0.085 | -0.211 to 0.381 | -0.179 to 0.348 | 1.0000 | effects at or above 0.65 excluded | 52 | 0.060 | 1.0000 | effects at or above 0.90 excluded | 85 | 0.098 | 1.0000 | effects at or above 0.80 excluded | - |
| S2|french_asia_pacific_ex_japan|h3|l4|d1 | French Asia Pacific ex Japan | 144 | 0.116 | -0.117 to 0.348 | -0.012 to 0.243 | 0.9975 | effects at or above 0.45 excluded | 51 | -0.062 | 1.0000 | effects at or above 0.65 excluded | 85 | 0.192 | 0.9716 | effects at or above 0.60 excluded | - |
| S2|french_asia_pacific_ex_japan|h3|l4|d3 | French Asia Pacific ex Japan | 142 | 0.241 | -0.105 to 0.588 | 0.018 to 0.464 | 0.8588 | effects at or above 0.60 excluded | 49 | 0.056 | 1.0000 | effects at or above 0.90 excluded | 85 | 0.324 | 0.7901 | not determined (MDC 0.75) | - |
| S2|french_asia_pacific_ex_japan|h3|l4|d6 | French Asia Pacific ex Japan | 139 | 0.321 | -0.028 to 0.669 | 0.118 to 0.524 | 0.4940 | not determined (MDC 0.65) | 46 | 0.343 | 0.9984 | effects at or above 0.95 excluded | 85 | 0.339 | 0.8160 | effects at or above 0.80 excluded | - |
| S2|french_asia_pacific_ex_japan|h3|l5|level | French Asia Pacific ex Japan | 144 | 0.056 | -0.223 to 0.335 | -0.203 to 0.315 | 1.0000 | effects at or above 0.65 excluded | 51 | 0.132 | 1.0000 | effects at or above 0.90 excluded | 84 | 0.030 | 1.0000 | effects at or above 0.80 excluded | - |
| S2|french_asia_pacific_ex_japan|h3|l5|d1 | French Asia Pacific ex Japan | 143 | 0.136 | -0.091 to 0.363 | -0.028 to 0.300 | 0.9856 | effects at or above 0.45 excluded | 50 | 0.034 | 1.0000 | effects at or above 0.65 excluded | 84 | 0.182 | 0.9842 | effects at or above 0.60 excluded | - |
| S2|french_asia_pacific_ex_japan|h3|l5|d3 | French Asia Pacific ex Japan | 141 | 0.233 | -0.072 to 0.537 | 0.009 to 0.456 | 0.8943 | effects at or above 0.60 excluded | 48 | 0.176 | 1.0000 | effects at or above 0.90 excluded | 84 | 0.272 | 0.9570 | effects at or above 0.75 excluded | - |
| S2|french_asia_pacific_ex_japan|h3|l5|d6 | French Asia Pacific ex Japan | 138 | 0.317 | -0.015 to 0.650 | 0.103 to 0.532 | 0.5494 | effects at or above 0.65 excluded | 45 | 0.450 | 0.9369 | not determined (MDC 0.95) | 84 | 0.289 | 0.9599 | effects at or above 0.80 excluded | - |
| S2|french_asia_pacific_ex_japan|h3|l6|level | French Asia Pacific ex Japan | 143 | 0.021 | -0.253 to 0.295 | -0.220 to 0.261 | 1.0000 | effects at or above 0.65 excluded | 50 | 0.154 | 1.0000 | effects at or above 0.90 excluded | 83 | -0.028 | 1.0000 | effects at or above 0.80 excluded | - |
| S2|french_asia_pacific_ex_japan|h3|l6|d1 | French Asia Pacific ex Japan | 142 | 0.202 | -0.022 to 0.427 | 0.068 to 0.337 | 0.6411 | effects at or above 0.45 excluded | 49 | 0.139 | 1.0000 | effects at or above 0.65 excluded | 83 | 0.240 | 0.8246 | effects at or above 0.60 excluded | - |
| S2|french_asia_pacific_ex_japan|h3|l6|d3 | French Asia Pacific ex Japan | 140 | 0.268 | -0.008 to 0.544 | 0.084 to 0.452 | 0.7493 | effects at or above 0.60 excluded | 47 | 0.340 | 0.9967 | effects at or above 0.90 excluded | 83 | 0.259 | 0.9772 | effects at or above 0.75 excluded | - |
| S2|french_asia_pacific_ex_japan|h3|l6|d6 | French Asia Pacific ex Japan | 137 | 0.297 | -0.012 to 0.607 | 0.087 to 0.507 | 0.6855 | effects at or above 0.65 excluded | 44 | 0.497 | 0.8536 | not determined (MDC 0.95) | 83 | 0.236 | 0.9958 | effects at or above 0.80 excluded | - |
| S2|french_asia_pacific_ex_japan|h6|l1|level | French Asia Pacific ex Japan | 145 | 0.181 | -0.245 to 0.608 | -0.209 to 0.572 | 0.9999 | effects at or above 0.85 excluded | 52 | 0.042 | 1.0000 | not determined (MDC not reached) | 85 | 0.222 | 0.9999 | not determined (MDC not reached) | - |
| S2|french_asia_pacific_ex_japan|h6|l1|d1 | French Asia Pacific ex Japan | 144 | 0.183 | -0.068 to 0.435 | 0.052 to 0.315 | 0.9190 | effects at or above 0.50 excluded | 51 | -0.013 | 1.0000 | effects at or above 0.75 excluded | 85 | 0.263 | 0.8481 | effects at or above 0.65 excluded | - |
| S2|french_asia_pacific_ex_japan|h6|l1|d3 | French Asia Pacific ex Japan | 142 | 0.262 | -0.122 to 0.646 | 0.047 to 0.477 | 0.9482 | effects at or above 0.70 excluded | 49 | -0.009 | 1.0000 | not determined (MDC not reached) | 85 | 0.368 | 0.8965 | not determined (MDC 0.90) | - |
| S2|french_asia_pacific_ex_japan|h6|l1|d6 | French Asia Pacific ex Japan | 139 | 0.413 | -0.072 to 0.898 | 0.175 to 0.651 | 0.5674 | not determined (MDC 0.80) | 46 | 0.203 | 1.0000 | not determined (MDC not reached) | 85 | 0.499 | 0.6940 | not determined (MDC not reached) | - |
| S2|french_asia_pacific_ex_japan|h6|l2|level | French Asia Pacific ex Japan | 144 | 0.127 | -0.289 to 0.543 | -0.255 to 0.509 | 1.0000 | effects at or above 0.85 excluded | 51 | 0.063 | 1.0000 | not determined (MDC not reached) | 84 | 0.137 | 1.0000 | not determined (MDC not reached) | - |
| S2|french_asia_pacific_ex_japan|h6|l2|d1 | French Asia Pacific ex Japan | 143 | 0.115 | -0.129 to 0.360 | -0.022 to 0.253 | 0.9993 | effects at or above 0.50 excluded | 50 | -0.042 | 1.0000 | effects at or above 0.75 excluded | 84 | 0.179 | 0.9975 | effects at or above 0.65 excluded | - |
| S2|french_asia_pacific_ex_japan|h6|l2|d3 | French Asia Pacific ex Japan | 141 | 0.249 | -0.137 to 0.635 | 0.043 to 0.455 | 0.9664 | effects at or above 0.70 excluded | 48 | 0.012 | 1.0000 | not determined (MDC not reached) | 84 | 0.342 | 0.9482 | effects at or above 0.90 excluded | - |
| S2|french_asia_pacific_ex_japan|h6|l2|d6 | French Asia Pacific ex Japan | 138 | 0.407 | -0.068 to 0.881 | 0.171 to 0.642 | 0.5962 | not determined (MDC 0.80) | 45 | 0.333 | 1.0000 | not determined (MDC not reached) | 84 | 0.448 | 0.8562 | not determined (MDC not reached) | - |
| S2|french_asia_pacific_ex_japan|h6|l3|level | French Asia Pacific ex Japan | 143 | 0.093 | -0.318 to 0.503 | -0.280 to 0.465 | 1.0000 | effects at or above 0.85 excluded | 50 | 0.088 | 1.0000 | not determined (MDC not reached) | 83 | 0.078 | 1.0000 | not determined (MDC not reached) | - |
| S2|french_asia_pacific_ex_japan|h6|l3|d1 | French Asia Pacific ex Japan | 142 | 0.189 | -0.059 to 0.438 | 0.067 to 0.312 | 0.9016 | effects at or above 0.50 excluded | 49 | 0.039 | 1.0000 | effects at or above 0.75 excluded | 83 | 0.252 | 0.8962 | effects at or above 0.65 excluded | - |
| S2|french_asia_pacific_ex_japan|h6|l3|d3 | French Asia Pacific ex Japan | 140 | 0.324 | -0.073 to 0.721 | 0.126 to 0.522 | 0.7348 | not determined (MDC 0.70) | 47 | 0.169 | 1.0000 | not determined (MDC not reached) | 83 | 0.387 | 0.8462 | not determined (MDC 0.90) | - |
| S2|french_asia_pacific_ex_japan|h6|l3|d6 | French Asia Pacific ex Japan | 137 | 0.440 | -0.024 to 0.904 | 0.209 to 0.670 | 0.4594 | not determined (MDC 0.80) | 44 | 0.471 | 0.9952 | not determined (MDC not reached) | 83 | 0.442 | 0.8808 | not determined (MDC not reached) | - |
| S2|french_asia_pacific_ex_japan|h6|l4|level | French Asia Pacific ex Japan | 142 | 0.039 | -0.368 to 0.446 | -0.318 to 0.396 | 1.0000 | effects at or above 0.85 excluded | 49 | 0.096 | 1.0000 | not determined (MDC not reached) | 82 | 0.003 | 1.0000 | not determined (MDC not reached) | - |
| S2|french_asia_pacific_ex_japan|h6|l4|d1 | French Asia Pacific ex Japan | 141 | 0.162 | -0.089 to 0.412 | 0.025 to 0.298 | 0.9718 | effects at or above 0.50 excluded | 48 | 0.032 | 1.0000 | effects at or above 0.75 excluded | 82 | 0.215 | 0.9731 | effects at or above 0.65 excluded | - |
| S2|french_asia_pacific_ex_japan|h6|l4|d3 | French Asia Pacific ex Japan | 139 | 0.381 | -0.033 to 0.795 | 0.165 to 0.597 | 0.4444 | not determined (MDC 0.70) | 46 | 0.330 | 1.0000 | not determined (MDC not reached) | 82 | 0.407 | 0.7976 | not determined (MDC 0.90) | - |
| S2|french_asia_pacific_ex_japan|h6|l4|d6 | French Asia Pacific ex Japan | 136 | 0.422 | -0.032 to 0.877 | 0.175 to 0.670 | 0.5515 | not determined (MDC 0.80) | 43 | 0.557 | 0.9600 | not determined (MDC not reached) | 82 | 0.386 | 0.9702 | not determined (MDC not reached) | - |
| S2|french_asia_pacific_ex_japan|h6|l5|level | French Asia Pacific ex Japan | 141 | -0.003 | -0.411 to 0.406 | -0.345 to 0.340 | 1.0000 | effects at or above 0.85 excluded | 48 | 0.128 | 1.0000 | not determined (MDC not reached) | 81 | -0.064 | 1.0000 | not determined (MDC not reached) | - |
| S2|french_asia_pacific_ex_japan|h6|l5|d1 | French Asia Pacific ex Japan | 140 | 0.255 | -0.012 to 0.523 | 0.112 to 0.399 | 0.4652 | not determined (MDC 0.50) | 47 | 0.243 | 0.9995 | effects at or above 0.75 excluded | 81 | 0.263 | 0.8701 | effects at or above 0.65 excluded | - |
| S2|french_asia_pacific_ex_japan|h6|l5|d3 | French Asia Pacific ex Japan | 138 | 0.386 | -0.013 to 0.784 | 0.157 to 0.614 | 0.4608 | not determined (MDC 0.75) | 45 | 0.497 | 0.9578 | not determined (MDC not reached) | 81 | 0.359 | 0.9414 | effects at or above 0.90 excluded | - |
| S2|french_asia_pacific_ex_japan|h6|l5|d6 | French Asia Pacific ex Japan | 135 | 0.425 | -0.012 to 0.862 | 0.173 to 0.677 | 0.5565 | not determined (MDC 0.80) | 42 | 0.643 | 0.8426 | not determined (MDC not reached) | 81 | 0.350 | 0.9908 | not determined (MDC not reached) | - |
| S2|french_asia_pacific_ex_japan|h6|l6|level | French Asia Pacific ex Japan | 140 | -0.071 | -0.491 to 0.349 | -0.384 to 0.241 | 1.0000 | effects at or above 0.85 excluded | 47 | 0.069 | 1.0000 | not determined (MDC not reached) | 80 | -0.147 | 1.0000 | not determined (MDC not reached) | - |
| S2|french_asia_pacific_ex_japan|h6|l6|d1 | French Asia Pacific ex Japan | 139 | 0.298 | 0.022 to 0.574 | 0.140 to 0.456 | 0.1909 | not determined (MDC 0.50) | 46 | 0.326 | 0.9554 | effects at or above 0.75 excluded | 80 | 0.289 | 0.7753 | effects at or above 0.65 excluded | - |
| S2|french_asia_pacific_ex_japan|h6|l6|d3 | French Asia Pacific ex Japan | 137 | 0.361 | -0.013 to 0.735 | 0.138 to 0.584 | 0.6179 | effects at or above 0.75 excluded | 44 | 0.540 | 0.9140 | not determined (MDC not reached) | 80 | 0.303 | 0.9926 | effects at or above 0.95 excluded | - |
| S2|french_asia_pacific_ex_japan|h6|l6|d6 | French Asia Pacific ex Japan | 134 | 0.365 | -0.043 to 0.773 | 0.113 to 0.616 | 0.8021 | effects at or above 0.80 excluded | 41 | 0.586 | 0.9448 | not determined (MDC not reached) | 80 | 0.281 | 0.9992 | not determined (MDC not reached) | - |
| S2|french_asia_pacific_ex_japan|h12|l1|level | French Asia Pacific ex Japan | 139 | 0.017 | -0.515 to 0.549 | -0.402 to 0.437 | 1.0000 | not determined (MDC not reached) | 46 | -0.056 | 1.0000 | not determined (MDC not reached) | 79 | -0.011 | 1.0000 | not determined (MDC not reached) | - |
| S2|french_asia_pacific_ex_japan|h12|l1|d1 | French Asia Pacific ex Japan | 138 | 0.261 | -0.016 to 0.538 | 0.107 to 0.415 | 0.5736 | effects at or above 0.55 excluded | 45 | 0.201 | 1.0000 | effects at or above 0.70 excluded | 79 | 0.296 | 0.9144 | effects at or above 0.75 excluded | - |
| S2|french_asia_pacific_ex_japan|h12|l1|d3 | French Asia Pacific ex Japan | 136 | 0.398 | -0.044 to 0.840 | 0.191 to 0.606 | 0.6257 | not determined (MDC 0.80) | 43 | 0.295 | 1.0000 | not determined (MDC not reached) | 79 | 0.432 | 0.9530 | not determined (MDC not reached) | - |
| S2|french_asia_pacific_ex_japan|h12|l1|d6 | French Asia Pacific ex Japan | 133 | 0.507 | -0.036 to 1.050 | 0.306 to 0.708 | 0.5292 | not determined (MDC 0.95) | 40 | 0.458 | 0.9994 | not determined (MDC not reached) | 79 | 0.523 | 0.9472 | not determined (MDC not reached) | - |
| S2|french_asia_pacific_ex_japan|h12|l2|level | French Asia Pacific ex Japan | 138 | -0.060 | -0.605 to 0.484 | -0.436 to 0.316 | 1.0000 | not determined (MDC not reached) | 45 | -0.138 | 1.0000 | not determined (MDC not reached) | 78 | -0.129 | 1.0000 | not determined (MDC not reached) | - |
| S2|french_asia_pacific_ex_japan|h12|l2|d1 | French Asia Pacific ex Japan | 137 | 0.237 | -0.042 to 0.516 | 0.100 to 0.374 | 0.7454 | effects at or above 0.55 excluded | 44 | 0.176 | 1.0000 | effects at or above 0.70 excluded | 78 | 0.262 | 0.9757 | effects at or above 0.75 excluded | - |
| S2|french_asia_pacific_ex_japan|h12|l2|d3 | French Asia Pacific ex Japan | 135 | 0.384 | -0.055 to 0.823 | 0.199 to 0.569 | 0.6812 | not determined (MDC 0.80) | 42 | 0.310 | 1.0000 | not determined (MDC not reached) | 78 | 0.411 | 0.9710 | not determined (MDC not reached) | - |
| S2|french_asia_pacific_ex_japan|h12|l2|d6 | French Asia Pacific ex Japan | 132 | 0.470 | -0.056 to 0.997 | 0.289 to 0.652 | 0.6682 | not determined (MDC 0.95) | 39 | 0.463 | 0.9996 | not determined (MDC not reached) | 78 | 0.474 | 0.9803 | not determined (MDC not reached) | - |
| S2|french_asia_pacific_ex_japan|h12|l3|level | French Asia Pacific ex Japan | 137 | -0.134 | -0.696 to 0.428 | -0.470 to 0.202 | 1.0000 | not determined (MDC not reached) | 44 | -0.226 | 1.0000 | not determined (MDC not reached) | 77 | -0.232 | 1.0000 | not determined (MDC not reached) | - |
| S2|french_asia_pacific_ex_japan|h12|l3|d1 | French Asia Pacific ex Japan | 136 | 0.239 | -0.035 to 0.512 | 0.093 to 0.385 | 0.7059 | effects at or above 0.55 excluded | 43 | 0.167 | 1.0000 | effects at or above 0.75 excluded | 77 | 0.267 | 0.9686 | effects at or above 0.75 excluded | - |
| S2|french_asia_pacific_ex_japan|h12|l3|d3 | French Asia Pacific ex Japan | 134 | 0.394 | -0.041 to 0.828 | 0.219 to 0.569 | 0.6280 | not determined (MDC 0.80) | 41 | 0.347 | 0.9999 | not determined (MDC not reached) | 77 | 0.419 | 0.9662 | not determined (MDC not reached) | - |
| S2|french_asia_pacific_ex_japan|h12|l3|d6 | French Asia Pacific ex Japan | 131 | 0.440 | -0.066 to 0.946 | 0.246 to 0.634 | 0.7798 | effects at or above 0.95 excluded | 38 | 0.483 | 0.9995 | not determined (MDC not reached) | 77 | 0.437 | 0.9931 | not determined (MDC not reached) | - |
| S2|french_asia_pacific_ex_japan|h12|l4|level | French Asia Pacific ex Japan | 136 | -0.205 | -0.787 to 0.376 | -0.500 to 0.089 | 1.0000 | not determined (MDC not reached) | 43 | -0.295 | 1.0000 | not determined (MDC not reached) | 76 | -0.333 | 0.9999 | not determined (MDC not reached) | - |
| S2|french_asia_pacific_ex_japan|h12|l4|d1 | French Asia Pacific ex Japan | 135 | 0.238 | -0.032 to 0.509 | 0.099 to 0.377 | 0.7100 | effects at or above 0.55 excluded | 42 | 0.238 | 0.9996 | effects at or above 0.75 excluded | 76 | 0.251 | 0.9842 | effects at or above 0.75 excluded | - |
| S2|french_asia_pacific_ex_japan|h12|l4|d3 | French Asia Pacific ex Japan | 133 | 0.406 | -0.023 to 0.835 | 0.231 to 0.581 | 0.5774 | not determined (MDC 0.80) | 40 | 0.409 | 0.9970 | not determined (MDC not reached) | 76 | 0.427 | 0.9626 | not determined (MDC not reached) | - |
| S2|french_asia_pacific_ex_japan|h12|l4|d6 | French Asia Pacific ex Japan | 130 | 0.392 | -0.096 to 0.880 | 0.183 to 0.601 | 0.9083 | effects at or above 0.95 excluded | 37 | 0.536 | 0.9964 | not determined (MDC not reached) | 76 | 0.368 | 0.9991 | not determined (MDC not reached) | - |
| S2|french_asia_pacific_ex_japan|h12|l5|level | French Asia Pacific ex Japan | 135 | -0.274 | -0.880 to 0.332 | -0.536 to -0.012 | 0.9998 | not determined (MDC not reached) | 42 | -0.379 | 1.0000 | not determined (MDC not reached) | 75 | -0.429 | 0.9991 | not determined (MDC not reached) | - |
| S2|french_asia_pacific_ex_japan|h12|l5|d1 | French Asia Pacific ex Japan | 134 | 0.253 | -0.017 to 0.523 | 0.096 to 0.410 | 0.6127 | effects at or above 0.55 excluded | 41 | 0.253 | 0.9997 | effects at or above 0.80 excluded | 75 | 0.273 | 0.9672 | effects at or above 0.75 excluded | - |
| S2|french_asia_pacific_ex_japan|h12|l5|d3 | French Asia Pacific ex Japan | 132 | 0.357 | -0.049 to 0.764 | 0.174 to 0.541 | 0.8021 | effects at or above 0.80 excluded | 39 | 0.385 | 0.9998 | not determined (MDC not reached) | 75 | 0.360 | 0.9950 | not determined (MDC not reached) | - |
| S2|french_asia_pacific_ex_japan|h12|l5|d6 | French Asia Pacific ex Japan | 129 | 0.344 | -0.129 to 0.817 | 0.115 to 0.573 | 0.9727 | effects at or above 0.95 excluded | 36 | 0.514 | 0.9988 | not determined (MDC not reached) | 75 | 0.304 | 0.9999 | not determined (MDC not reached) | - |
| S2|french_asia_pacific_ex_japan|h12|l6|level | French Asia Pacific ex Japan | 134 | -0.342 | -0.977 to 0.293 | -0.577 to -0.107 | 0.9971 | not determined (MDC not reached) | 41 | -0.447 | 0.9999 | not determined (MDC not reached) | 74 | -0.526 | 0.9912 | not determined (MDC not reached) | - |
| S2|french_asia_pacific_ex_japan|h12|l6|d1 | French Asia Pacific ex Japan | 133 | 0.259 | 0.001 to 0.517 | 0.096 to 0.422 | 0.5840 | effects at or above 0.55 excluded | 40 | 0.280 | 0.9969 | effects at or above 0.80 excluded | 74 | 0.280 | 0.9640 | effects at or above 0.80 excluded | - |
| S2|french_asia_pacific_ex_japan|h12|l6|d3 | French Asia Pacific ex Japan | 131 | 0.297 | -0.086 to 0.681 | 0.089 to 0.505 | 0.9578 | effects at or above 0.80 excluded | 38 | 0.375 | 0.9999 | not determined (MDC not reached) | 74 | 0.284 | 0.9998 | not determined (MDC not reached) | - |
| S2|french_asia_pacific_ex_japan|h12|l6|d6 | French Asia Pacific ex Japan | 128 | 0.280 | -0.181 to 0.741 | 0.048 to 0.512 | 0.9971 | effects at or above 0.95 excluded | 35 | 0.504 | 0.9995 | not determined (MDC not reached) | 74 | 0.221 | 1.0000 | not determined (MDC not reached) | - |
| S2|french_north_america|h1|l1|level | French North America | 150 | 0.102 | -0.056 to 0.259 | -0.036 to 0.239 | 0.9877 | effects at or above 0.35 excluded | 57 | 0.136 | 1.0000 | effects at or above 0.55 excluded | 90 | 0.101 | 0.9994 | effects at or above 0.45 excluded | - |
| S2|french_north_america|h1|l1|d1 | French North America | 149 | 0.112 | -0.008 to 0.232 | -0.006 to 0.230 | 0.9952 | effects at or above 0.40 excluded | 56 | 0.047 | 1.0000 | effects at or above 0.60 excluded | 90 | 0.132 | 0.9987 | effects at or above 0.55 excluded | - |
| S2|french_north_america|h1|l1|d3 | French North America | 147 | 0.161 | -0.009 to 0.332 | 0.053 to 0.270 | 0.6598 | effects at or above 0.40 excluded | 54 | -0.040 | 1.0000 | effects at or above 0.60 excluded | 90 | 0.226 | 0.4915 | not determined (MDC 0.45) | - |
| S2|french_north_america|h1|l1|d6 | French North America | 144 | 0.156 | -0.037 to 0.350 | 0.050 to 0.263 | 0.7318 | effects at or above 0.40 excluded | 51 | -0.009 | 1.0000 | effects at or above 0.60 excluded | 90 | 0.207 | 0.6243 | not determined (MDC 0.45) | - |
| S2|french_north_america|h1|l2|level | French North America | 149 | 0.067 | -0.094 to 0.228 | -0.076 to 0.210 | 0.9999 | effects at or above 0.35 excluded | 56 | 0.120 | 1.0000 | effects at or above 0.60 excluded | 89 | 0.070 | 1.0000 | effects at or above 0.45 excluded | - |
| S2|french_north_america|h1|l2|d1 | French North America | 148 | 0.067 | -0.096 to 0.230 | -0.070 to 0.205 | 1.0000 | effects at or above 0.40 excluded | 55 | -0.168 | 1.0000 | effects at or above 0.65 excluded | 89 | 0.152 | 0.9931 | effects at or above 0.55 excluded | - |
| S2|french_north_america|h1|l2|d3 | French North America | 146 | 0.074 | -0.100 to 0.249 | -0.063 to 0.211 | 0.9999 | effects at or above 0.40 excluded | 53 | -0.124 | 1.0000 | effects at or above 0.60 excluded | 89 | 0.137 | 0.9953 | effects at or above 0.50 excluded | - |
| S2|french_north_america|h1|l2|d6 | French North America | 143 | 0.129 | -0.065 to 0.323 | 0.006 to 0.253 | 0.9379 | effects at or above 0.40 excluded | 50 | 0.016 | 1.0000 | effects at or above 0.60 excluded | 89 | 0.164 | 0.9363 | effects at or above 0.45 excluded | - |
| S2|french_north_america|h1|l3|level | French North America | 148 | 0.044 | -0.120 to 0.208 | -0.102 to 0.190 | 1.0000 | effects at or above 0.35 excluded | 55 | 0.184 | 0.9993 | effects at or above 0.60 excluded | 88 | 0.005 | 1.0000 | effects at or above 0.45 excluded | - |
| S2|french_north_america|h1|l3|d1 | French North America | 147 | 0.119 | -0.065 to 0.303 | -0.000 to 0.238 | 0.9914 | effects at or above 0.45 excluded | 54 | 0.045 | 1.0000 | effects at or above 0.65 excluded | 88 | 0.144 | 0.9960 | effects at or above 0.55 excluded | - |
| S2|french_north_america|h1|l3|d3 | French North America | 145 | 0.046 | -0.131 to 0.222 | -0.088 to 0.179 | 1.0000 | effects at or above 0.40 excluded | 52 | -0.025 | 1.0000 | effects at or above 0.65 excluded | 88 | 0.059 | 1.0000 | effects at or above 0.50 excluded | - |
| S2|french_north_america|h1|l3|d6 | French North America | 142 | 0.151 | -0.042 to 0.343 | 0.042 to 0.259 | 0.7789 | effects at or above 0.40 excluded | 49 | 0.129 | 1.0000 | effects at or above 0.60 excluded | 88 | 0.157 | 0.9559 | effects at or above 0.45 excluded | - |
| S2|french_north_america|h1|l4|level | French North America | 147 | 0.002 | -0.162 to 0.166 | -0.149 to 0.153 | 1.0000 | effects at or above 0.35 excluded | 54 | 0.133 | 1.0000 | effects at or above 0.60 excluded | 87 | -0.023 | 1.0000 | effects at or above 0.45 excluded | - |
| S2|french_north_america|h1|l4|d1 | French North America | 146 | -0.049 | -0.210 to 0.112 | -0.195 to 0.097 | 1.0000 | effects at or above 0.45 excluded | 53 | -0.107 | 1.0000 | effects at or above 0.65 excluded | 87 | -0.036 | 1.0000 | effects at or above 0.55 excluded | - |
| S2|french_north_america|h1|l4|d3 | French North America | 144 | 0.084 | -0.121 to 0.288 | -0.064 to 0.231 | 0.9993 | effects at or above 0.40 excluded | 51 | 0.045 | 1.0000 | effects at or above 0.65 excluded | 87 | 0.095 | 0.9999 | effects at or above 0.45 excluded | - |
| S2|french_north_america|h1|l4|d6 | French North America | 141 | 0.119 | -0.060 to 0.298 | 0.008 to 0.230 | 0.9556 | effects at or above 0.35 excluded | 48 | 0.117 | 1.0000 | effects at or above 0.60 excluded | 87 | 0.130 | 0.9927 | effects at or above 0.45 excluded | - |
| S2|french_north_america|h1|l5|level | French North America | 146 | 0.025 | -0.143 to 0.192 | -0.127 to 0.176 | 1.0000 | effects at or above 0.35 excluded | 53 | 0.228 | 0.9677 | effects at or above 0.60 excluded | 86 | -0.012 | 1.0000 | effects at or above 0.45 excluded | - |
| S2|french_north_america|h1|l5|d1 | French North America | 145 | 0.018 | -0.127 to 0.164 | -0.120 to 0.157 | 1.0000 | effects at or above 0.45 excluded | 52 | 0.030 | 1.0000 | effects at or above 0.65 excluded | 86 | 0.003 | 1.0000 | effects at or above 0.55 excluded | - |
| S2|french_north_america|h1|l5|d3 | French North America | 143 | 0.121 | -0.065 to 0.308 | -0.014 to 0.257 | 0.9635 | effects at or above 0.40 excluded | 50 | 0.139 | 1.0000 | effects at or above 0.60 excluded | 86 | 0.117 | 0.9986 | effects at or above 0.45 excluded | - |
| S2|french_north_america|h1|l5|d6 | French North America | 140 | 0.167 | -0.018 to 0.351 | 0.063 to 0.271 | 0.6050 | effects at or above 0.40 excluded | 47 | 0.197 | 0.9986 | effects at or above 0.60 excluded | 86 | 0.172 | 0.9049 | effects at or above 0.45 excluded | - |
| S2|french_north_america|h1|l6|level | French North America | 145 | 0.012 | -0.162 to 0.187 | -0.154 to 0.179 | 1.0000 | effects at or above 0.35 excluded | 52 | 0.166 | 0.9999 | effects at or above 0.60 excluded | 85 | -0.022 | 1.0000 | effects at or above 0.45 excluded | - |
| S2|french_north_america|h1|l6|d1 | French North America | 144 | 0.184 | -0.086 to 0.454 | 0.016 to 0.352 | 0.6855 | not determined (MDC 0.45) | 51 | 0.142 | 1.0000 | effects at or above 0.65 excluded | 85 | 0.211 | 0.8479 | not determined (MDC 0.55) | - |
| S2|french_north_america|h1|l6|d3 | French North America | 142 | 0.186 | -0.003 to 0.376 | 0.067 to 0.306 | 0.3941 | effects at or above 0.40 excluded | 49 | 0.217 | 0.9911 | effects at or above 0.60 excluded | 85 | 0.186 | 0.8464 | effects at or above 0.50 excluded | - |
| S2|french_north_america|h1|l6|d6 | French North America | 139 | 0.179 | -0.005 to 0.364 | 0.064 to 0.295 | 0.4872 | effects at or above 0.40 excluded | 46 | 0.222 | 0.9931 | effects at or above 0.60 excluded | 85 | 0.189 | 0.8267 | effects at or above 0.50 excluded | - |
| S2|french_north_america|h3|l1|level | French North America | 148 | 0.143 | -0.173 to 0.458 | -0.063 to 0.348 | 0.9994 | effects at or above 0.60 excluded | 55 | 0.202 | 1.0000 | effects at or above 0.90 excluded | 88 | 0.120 | 1.0000 | effects at or above 0.80 excluded | - |
| S2|french_north_america|h3|l1|d1 | French North America | 147 | 0.196 | -0.015 to 0.408 | 0.078 to 0.315 | 0.6382 | effects at or above 0.45 excluded | 54 | -0.043 | 1.0000 | effects at or above 0.65 excluded | 88 | 0.283 | 0.4750 | not determined (MDC 0.55) | - |
| S2|french_north_america|h3|l1|d3 | French North America | 145 | 0.187 | -0.130 to 0.504 | 0.021 to 0.353 | 0.9859 | effects at or above 0.60 excluded | 52 | -0.114 | 1.0000 | effects at or above 0.90 excluded | 88 | 0.283 | 0.9443 | effects at or above 0.75 excluded | - |
| S2|french_north_america|h3|l1|d6 | French North America | 142 | 0.291 | -0.085 to 0.666 | 0.116 to 0.466 | 0.6588 | not determined (MDC 0.65) | 49 | 0.079 | 1.0000 | effects at or above 0.95 excluded | 88 | 0.356 | 0.7337 | not determined (MDC 0.75) | - |
| S2|french_north_america|h3|l2|level | French North America | 147 | 0.077 | -0.240 to 0.395 | -0.146 to 0.300 | 1.0000 | effects at or above 0.60 excluded | 54 | 0.199 | 1.0000 | effects at or above 0.90 excluded | 87 | 0.038 | 1.0000 | effects at or above 0.80 excluded | - |
| S2|french_north_america|h3|l2|d1 | French North America | 146 | 0.092 | -0.125 to 0.309 | -0.031 to 0.215 | 0.9998 | effects at or above 0.45 excluded | 53 | -0.148 | 1.0000 | effects at or above 0.65 excluded | 87 | 0.175 | 0.9936 | effects at or above 0.60 excluded | - |
| S2|french_north_america|h3|l2|d3 | French North America | 144 | 0.136 | -0.186 to 0.459 | -0.037 to 0.310 | 0.9997 | effects at or above 0.60 excluded | 51 | -0.065 | 1.0000 | effects at or above 0.90 excluded | 87 | 0.195 | 0.9991 | effects at or above 0.75 excluded | - |
| S2|french_north_america|h3|l2|d6 | French North America | 141 | 0.267 | -0.095 to 0.630 | 0.096 to 0.439 | 0.7711 | not determined (MDC 0.60) | 48 | 0.140 | 1.0000 | effects at or above 0.90 excluded | 87 | 0.304 | 0.9178 | not determined (MDC 0.75) | - |
| S2|french_north_america|h3|l3|level | French North America | 146 | 0.049 | -0.273 to 0.370 | -0.192 to 0.289 | 1.0000 | effects at or above 0.60 excluded | 53 | 0.270 | 0.9999 | effects at or above 0.85 excluded | 86 | -0.017 | 1.0000 | effects at or above 0.80 excluded | - |
| S2|french_north_america|h3|l3|d1 | French North America | 145 | 0.060 | -0.159 to 0.278 | -0.085 to 0.205 | 1.0000 | effects at or above 0.45 excluded | 52 | -0.012 | 1.0000 | effects at or above 0.70 excluded | 86 | 0.076 | 1.0000 | effects at or above 0.60 excluded | - |
| S2|french_north_america|h3|l3|d3 | French North America | 143 | 0.167 | -0.165 to 0.500 | -0.003 to 0.338 | 0.9957 | effects at or above 0.60 excluded | 50 | 0.093 | 1.0000 | effects at or above 0.90 excluded | 86 | 0.180 | 0.9994 | effects at or above 0.75 excluded | - |
| S2|french_north_america|h3|l3|d6 | French North America | 140 | 0.292 | -0.063 to 0.646 | 0.133 to 0.451 | 0.6033 | not determined (MDC 0.60) | 47 | 0.240 | 1.0000 | effects at or above 0.90 excluded | 86 | 0.306 | 0.9087 | not determined (MDC 0.75) | - |
| S2|french_north_america|h3|l4|level | French North America | 145 | 0.027 | -0.303 to 0.357 | -0.236 to 0.291 | 1.0000 | effects at or above 0.60 excluded | 52 | 0.255 | 1.0000 | effects at or above 0.85 excluded | 85 | -0.036 | 1.0000 | effects at or above 0.80 excluded | - |
| S2|french_north_america|h3|l4|d1 | French North America | 144 | 0.101 | -0.151 to 0.354 | -0.026 to 0.229 | 0.9993 | effects at or above 0.45 excluded | 51 | 0.038 | 1.0000 | effects at or above 0.70 excluded | 85 | 0.117 | 0.9999 | effects at or above 0.55 excluded | - |
| S2|french_north_america|h3|l4|d3 | French North America | 142 | 0.262 | -0.100 to 0.625 | 0.091 to 0.434 | 0.6948 | not determined (MDC 0.60) | 49 | 0.236 | 1.0000 | effects at or above 0.90 excluded | 85 | 0.265 | 0.9538 | not determined (MDC 0.75) | - |
| S2|french_north_america|h3|l4|d6 | French North America | 139 | 0.309 | -0.038 to 0.656 | 0.157 to 0.462 | 0.5000 | not determined (MDC 0.60) | 46 | 0.279 | 0.9999 | effects at or above 0.90 excluded | 85 | 0.324 | 0.8686 | effects at or above 0.80 excluded | - |
| S2|french_north_america|h3|l5|level | French North America | 144 | -0.000 | -0.326 to 0.325 | -0.279 to 0.279 | 1.0000 | effects at or above 0.65 excluded | 51 | 0.264 | 1.0000 | effects at or above 0.90 excluded | 84 | -0.075 | 1.0000 | effects at or above 0.80 excluded | - |
| S2|french_north_america|h3|l5|d1 | French North America | 143 | 0.154 | -0.078 to 0.386 | 0.032 to 0.276 | 0.9404 | effects at or above 0.45 excluded | 50 | 0.147 | 1.0000 | effects at or above 0.65 excluded | 84 | 0.148 | 0.9985 | effects at or above 0.55 excluded | - |
| S2|french_north_america|h3|l5|d3 | French North America | 141 | 0.274 | -0.027 to 0.575 | 0.124 to 0.424 | 0.6181 | effects at or above 0.60 excluded | 48 | 0.270 | 0.9999 | effects at or above 0.85 excluded | 84 | 0.274 | 0.9496 | effects at or above 0.75 excluded | - |
| S2|french_north_america|h3|l5|d6 | French North America | 138 | 0.297 | -0.021 to 0.614 | 0.146 to 0.447 | 0.6241 | effects at or above 0.65 excluded | 45 | 0.292 | 0.9999 | effects at or above 0.95 excluded | 84 | 0.306 | 0.9265 | effects at or above 0.80 excluded | - |
| S2|french_north_america|h3|l6|level | French North America | 143 | -0.050 | -0.381 to 0.281 | -0.326 to 0.227 | 1.0000 | effects at or above 0.65 excluded | 50 | 0.174 | 1.0000 | effects at or above 0.90 excluded | 83 | -0.122 | 1.0000 | effects at or above 0.80 excluded | - |
| S2|french_north_america|h3|l6|d1 | French North America | 142 | 0.233 | -0.002 to 0.468 | 0.129 to 0.337 | 0.3192 | not determined (MDC 0.45) | 49 | 0.229 | 0.9957 | effects at or above 0.65 excluded | 83 | 0.237 | 0.8229 | effects at or above 0.60 excluded | - |
| S2|french_north_america|h3|l6|d3 | French North America | 140 | 0.286 | 0.012 to 0.559 | 0.157 to 0.414 | 0.5962 | effects at or above 0.60 excluded | 47 | 0.277 | 0.9999 | effects at or above 0.90 excluded | 83 | 0.292 | 0.9287 | effects at or above 0.75 excluded | - |
| S2|french_north_america|h3|l6|d6 | French North America | 137 | 0.262 | -0.037 to 0.560 | 0.105 to 0.418 | 0.8322 | effects at or above 0.65 excluded | 44 | 0.269 | 1.0000 | effects at or above 0.95 excluded | 83 | 0.269 | 0.9829 | effects at or above 0.80 excluded | - |
| S2|french_north_america|h6|l1|level | French North America | 145 | 0.133 | -0.341 to 0.607 | -0.255 to 0.522 | 1.0000 | effects at or above 0.85 excluded | 52 | 0.281 | 1.0000 | not determined (MDC not reached) | 85 | 0.066 | 1.0000 | not determined (MDC not reached) | - |
| S2|french_north_america|h6|l1|d1 | French North America | 144 | 0.229 | -0.052 to 0.511 | 0.086 to 0.373 | 0.6463 | not determined (MDC 0.50) | 51 | -0.006 | 1.0000 | effects at or above 0.75 excluded | 85 | 0.301 | 0.6262 | not determined (MDC 0.65) | - |
| S2|french_north_america|h6|l1|d3 | French North America | 142 | 0.348 | -0.096 to 0.792 | 0.137 to 0.558 | 0.6037 | not determined (MDC 0.70) | 49 | 0.092 | 1.0000 | not determined (MDC not reached) | 85 | 0.416 | 0.7378 | not determined (MDC 0.85) | - |
| S2|french_north_america|h6|l1|d6 | French North America | 139 | 0.464 | -0.063 to 0.991 | 0.258 to 0.670 | 0.3030 | not determined (MDC 0.80) | 46 | 0.247 | 1.0000 | not determined (MDC not reached) | 85 | 0.514 | 0.6355 | not determined (MDC not reached) | - |
| S2|french_north_america|h6|l2|level | French North America | 144 | 0.061 | -0.409 to 0.532 | -0.349 to 0.472 | 1.0000 | effects at or above 0.85 excluded | 51 | 0.289 | 1.0000 | not determined (MDC not reached) | 84 | -0.026 | 1.0000 | not determined (MDC not reached) | - |
| S2|french_north_america|h6|l2|d1 | French North America | 143 | 0.190 | -0.095 to 0.474 | 0.037 to 0.342 | 0.9041 | effects at or above 0.50 excluded | 50 | -0.002 | 1.0000 | effects at or above 0.75 excluded | 84 | 0.244 | 0.9266 | effects at or above 0.65 excluded | - |
| S2|french_north_america|h6|l2|d3 | French North America | 141 | 0.319 | -0.110 to 0.748 | 0.115 to 0.523 | 0.7379 | not determined (MDC 0.70) | 48 | 0.143 | 1.0000 | not determined (MDC not reached) | 84 | 0.358 | 0.9198 | not determined (MDC 0.90) | - |
| S2|french_north_america|h6|l2|d6 | French North America | 138 | 0.434 | -0.055 to 0.924 | 0.239 to 0.629 | 0.4271 | not determined (MDC 0.80) | 45 | 0.324 | 1.0000 | not determined (MDC not reached) | 84 | 0.458 | 0.8295 | not determined (MDC not reached) | - |
| S2|french_north_america|h6|l3|level | French North America | 143 | 0.001 | -0.476 to 0.478 | -0.420 to 0.422 | 1.0000 | effects at or above 0.85 excluded | 50 | 0.279 | 1.0000 | not determined (MDC not reached) | 83 | -0.103 | 1.0000 | not determined (MDC not reached) | - |
| S2|french_north_america|h6|l3|d1 | French North America | 142 | 0.228 | -0.054 to 0.509 | 0.091 to 0.364 | 0.6588 | not determined (MDC 0.50) | 49 | 0.167 | 1.0000 | effects at or above 0.75 excluded | 83 | 0.240 | 0.9361 | effects at or above 0.65 excluded | - |
| S2|french_north_america|h6|l3|d3 | French North America | 140 | 0.352 | -0.067 to 0.771 | 0.168 to 0.537 | 0.5487 | not determined (MDC 0.70) | 47 | 0.272 | 1.0000 | not determined (MDC not reached) | 83 | 0.361 | 0.9108 | not determined (MDC 0.90) | - |
| S2|french_north_america|h6|l3|d6 | French North America | 137 | 0.425 | -0.042 to 0.891 | 0.240 to 0.610 | 0.4872 | not determined (MDC 0.80) | 44 | 0.384 | 0.9999 | not determined (MDC not reached) | 83 | 0.429 | 0.9059 | not determined (MDC not reached) | - |
| S2|french_north_america|h6|l4|level | French North America | 142 | -0.072 | -0.560 to 0.416 | -0.505 to 0.361 | 1.0000 | effects at or above 0.85 excluded | 49 | 0.177 | 1.0000 | not determined (MDC not reached) | 82 | -0.165 | 1.0000 | not determined (MDC not reached) | - |
| S2|french_north_america|h6|l4|d1 | French North America | 141 | 0.176 | -0.084 to 0.436 | 0.032 to 0.320 | 0.9287 | effects at or above 0.50 excluded | 48 | 0.084 | 1.0000 | effects at or above 0.75 excluded | 82 | 0.193 | 0.9924 | effects at or above 0.65 excluded | - |
| S2|french_north_america|h6|l4|d3 | French North America | 139 | 0.370 | -0.043 to 0.782 | 0.186 to 0.553 | 0.4581 | not determined (MDC 0.70) | 46 | 0.280 | 1.0000 | not determined (MDC not reached) | 82 | 0.382 | 0.8722 | not determined (MDC 0.90) | - |
| S2|french_north_america|h6|l4|d6 | French North America | 136 | 0.376 | -0.065 to 0.817 | 0.170 to 0.582 | 0.7309 | not determined (MDC 0.80) | 43 | 0.369 | 1.0000 | not determined (MDC not reached) | 82 | 0.378 | 0.9747 | not determined (MDC not reached) | - |
| S2|french_north_america|h6|l5|level | French North America | 141 | -0.125 | -0.628 to 0.379 | -0.568 to 0.318 | 1.0000 | effects at or above 0.85 excluded | 48 | 0.143 | 1.0000 | not determined (MDC not reached) | 81 | -0.218 | 0.9999 | not determined (MDC not reached) | - |
| S2|french_north_america|h6|l5|d1 | French North America | 140 | 0.253 | -0.016 to 0.522 | 0.127 to 0.379 | 0.4656 | not determined (MDC 0.50) | 47 | 0.234 | 0.9997 | effects at or above 0.75 excluded | 81 | 0.250 | 0.9184 | effects at or above 0.65 excluded | - |
| S2|french_north_america|h6|l5|d3 | French North America | 138 | 0.356 | -0.025 to 0.738 | 0.177 to 0.536 | 0.5833 | not determined (MDC 0.70) | 45 | 0.344 | 0.9999 | not determined (MDC not reached) | 81 | 0.360 | 0.9360 | effects at or above 0.90 excluded | - |
| S2|french_north_america|h6|l5|d6 | French North America | 135 | 0.373 | -0.048 to 0.795 | 0.156 to 0.590 | 0.7643 | effects at or above 0.80 excluded | 42 | 0.460 | 0.9984 | not determined (MDC not reached) | 81 | 0.347 | 0.9920 | not determined (MDC not reached) | - |
| S2|french_north_america|h6|l6|level | French North America | 140 | -0.201 | -0.722 to 0.320 | -0.629 to 0.227 | 0.9997 | effects at or above 0.85 excluded | 47 | 0.044 | 1.0000 | not determined (MDC not reached) | 80 | -0.290 | 0.9994 | not determined (MDC not reached) | - |
| S2|french_north_america|h6|l6|d1 | French North America | 139 | 0.261 | -0.010 to 0.532 | 0.117 to 0.406 | 0.4214 | not determined (MDC 0.50) | 46 | 0.182 | 1.0000 | effects at or above 0.75 excluded | 80 | 0.278 | 0.8267 | effects at or above 0.65 excluded | - |
| S2|french_north_america|h6|l6|d3 | French North America | 137 | 0.309 | -0.052 to 0.670 | 0.126 to 0.492 | 0.8364 | effects at or above 0.75 excluded | 44 | 0.306 | 1.0000 | not determined (MDC not reached) | 80 | 0.313 | 0.9880 | effects at or above 0.95 excluded | - |
| S2|french_north_america|h6|l6|d6 | French North America | 134 | 0.304 | -0.089 to 0.697 | 0.081 to 0.527 | 0.9510 | effects at or above 0.80 excluded | 41 | 0.439 | 0.9995 | not determined (MDC not reached) | 80 | 0.267 | 0.9995 | not determined (MDC not reached) | - |
| S2|french_north_america|h12|l1|level | French North America | 139 | -0.106 | -0.729 to 0.517 | -0.634 to 0.422 | 1.0000 | not determined (MDC not reached) | 46 | 0.127 | 1.0000 | not determined (MDC not reached) | 79 | -0.218 | 1.0000 | not determined (MDC not reached) | - |
| S2|french_north_america|h12|l1|d1 | French North America | 138 | 0.264 | -0.027 to 0.554 | 0.108 to 0.420 | 0.5364 | not determined (MDC 0.55) | 45 | 0.142 | 1.0000 | effects at or above 0.70 excluded | 79 | 0.318 | 0.8484 | effects at or above 0.75 excluded | - |
| S2|french_north_america|h12|l1|d3 | French North America | 136 | 0.403 | -0.058 to 0.865 | 0.187 to 0.619 | 0.5872 | not determined (MDC 0.80) | 43 | 0.209 | 1.0000 | not determined (MDC not reached) | 79 | 0.457 | 0.9205 | not determined (MDC not reached) | - |
| S2|french_north_america|h12|l1|d6 | French North America | 133 | 0.512 | -0.025 to 1.049 | 0.318 to 0.707 | 0.4863 | not determined (MDC 0.90) | 40 | 0.487 | 0.9970 | not determined (MDC not reached) | 79 | 0.516 | 0.9531 | not determined (MDC not reached) | - |
| S2|french_north_america|h12|l2|level | French North America | 138 | -0.187 | -0.836 to 0.461 | -0.696 to 0.321 | 1.0000 | not determined (MDC not reached) | 45 | 0.056 | 1.0000 | not determined (MDC not reached) | 78 | -0.337 | 0.9999 | not determined (MDC not reached) | - |
| S2|french_north_america|h12|l2|d1 | French North America | 137 | 0.252 | -0.043 to 0.548 | 0.093 to 0.412 | 0.6387 | effects at or above 0.55 excluded | 44 | 0.095 | 1.0000 | effects at or above 0.70 excluded | 78 | 0.297 | 0.9261 | effects at or above 0.75 excluded | - |
| S2|french_north_america|h12|l2|d3 | French North America | 135 | 0.395 | -0.050 to 0.840 | 0.197 to 0.593 | 0.6147 | not determined (MDC 0.80) | 42 | 0.313 | 1.0000 | not determined (MDC not reached) | 78 | 0.407 | 0.9735 | not determined (MDC not reached) | - |
| S2|french_north_america|h12|l2|d6 | French North America | 132 | 0.480 | -0.027 to 0.987 | 0.296 to 0.664 | 0.6118 | not determined (MDC 0.90) | 39 | 0.514 | 0.9962 | not determined (MDC not reached) | 78 | 0.462 | 0.9858 | not determined (MDC not reached) | - |
| S2|french_north_america|h12|l3|level | French North America | 137 | -0.267 | -0.944 to 0.411 | -0.742 to 0.209 | 0.9998 | not determined (MDC not reached) | 44 | 0.002 | 1.0000 | not determined (MDC not reached) | 77 | -0.441 | 0.9986 | not determined (MDC not reached) | - |
| S2|french_north_america|h12|l3|d1 | French North America | 136 | 0.230 | -0.047 to 0.507 | 0.083 to 0.377 | 0.7615 | effects at or above 0.55 excluded | 43 | 0.147 | 1.0000 | effects at or above 0.75 excluded | 77 | 0.246 | 0.9868 | effects at or above 0.75 excluded | - |
| S2|french_north_america|h12|l3|d3 | French North America | 134 | 0.382 | -0.040 to 0.804 | 0.216 to 0.549 | 0.6641 | not determined (MDC 0.80) | 41 | 0.401 | 0.9974 | not determined (MDC not reached) | 77 | 0.367 | 0.9913 | not determined (MDC not reached) | - |
| S2|french_north_america|h12|l3|d6 | French North America | 131 | 0.437 | -0.038 to 0.912 | 0.250 to 0.624 | 0.7782 | not determined (MDC 0.90) | 38 | 0.545 | 0.9920 | not determined (MDC not reached) | 77 | 0.410 | 0.9967 | not determined (MDC not reached) | - |
| S2|french_north_america|h12|l4|level | French North America | 136 | -0.337 | -1.043 to 0.369 | -0.767 to 0.093 | 0.9968 | not determined (MDC not reached) | 43 | -0.070 | 1.0000 | not determined (MDC not reached) | 76 | -0.515 | 0.9912 | not determined (MDC not reached) | - |
| S2|french_north_america|h12|l4|d1 | French North America | 135 | 0.251 | -0.012 to 0.513 | 0.124 to 0.377 | 0.6164 | effects at or above 0.55 excluded | 42 | 0.343 | 0.8835 | effects at or above 0.75 excluded | 76 | 0.220 | 0.9962 | effects at or above 0.75 excluded | - |
| S2|french_north_america|h12|l4|d3 | French North America | 133 | 0.409 | 0.003 to 0.815 | 0.260 to 0.558 | 0.5458 | not determined (MDC 0.80) | 40 | 0.546 | 0.8337 | not determined (MDC not reached) | 76 | 0.373 | 0.9905 | not determined (MDC not reached) | - |
| S2|french_north_america|h12|l4|d6 | French North America | 130 | 0.382 | -0.068 to 0.832 | 0.182 to 0.583 | 0.9209 | effects at or above 0.95 excluded | 37 | 0.597 | 0.9761 | not determined (MDC not reached) | 76 | 0.339 | 0.9998 | not determined (MDC not reached) | - |
| S2|french_north_america|h12|l5|level | French North America | 135 | -0.411 | -1.146 to 0.324 | -0.794 to -0.029 | 0.9747 | not determined (MDC not reached) | 42 | -0.209 | 1.0000 | not determined (MDC not reached) | 75 | -0.587 | 0.9707 | not determined (MDC not reached) | - |
| S2|french_north_america|h12|l5|d1 | French North America | 134 | 0.229 | -0.026 to 0.484 | 0.102 to 0.355 | 0.7697 | effects at or above 0.55 excluded | 41 | 0.273 | 0.9978 | effects at or above 0.80 excluded | 75 | 0.217 | 0.9976 | effects at or above 0.75 excluded | - |
| S2|french_north_america|h12|l5|d3 | French North America | 132 | 0.364 | -0.015 to 0.743 | 0.212 to 0.516 | 0.7650 | effects at or above 0.80 excluded | 39 | 0.469 | 0.9866 | not determined (MDC not reached) | 75 | 0.332 | 0.9983 | not determined (MDC not reached) | - |
| S2|french_north_america|h12|l5|d6 | French North America | 129 | 0.303 | -0.133 to 0.739 | 0.081 to 0.525 | 0.9933 | effects at or above 0.95 excluded | 36 | 0.511 | 0.9985 | not determined (MDC not reached) | 75 | 0.261 | 0.9999 | not determined (MDC not reached) | - |
| S2|french_north_america|h12|l6|level | French North America | 134 | -0.479 | -1.239 to 0.280 | -0.806 to -0.152 | 0.9068 | not determined (MDC not reached) | 41 | -0.332 | 1.0000 | not determined (MDC not reached) | 74 | -0.652 | 0.9236 | not determined (MDC not reached) | - |
| S2|french_north_america|h12|l6|d1 | French North America | 133 | 0.275 | 0.028 to 0.523 | 0.146 to 0.405 | 0.4567 | effects at or above 0.55 excluded | 40 | 0.410 | 0.6443 | not determined (MDC 0.75) | 74 | 0.259 | 0.9836 | effects at or above 0.80 excluded | - |
| S2|french_north_america|h12|l6|d3 | French North America | 131 | 0.306 | -0.050 to 0.661 | 0.123 to 0.488 | 0.9427 | effects at or above 0.80 excluded | 38 | 0.419 | 0.9986 | not determined (MDC not reached) | 74 | 0.285 | 0.9998 | not determined (MDC not reached) | - |
| S2|french_north_america|h12|l6|d6 | French North America | 128 | 0.227 | -0.201 to 0.655 | -0.002 to 0.455 | 0.9997 | effects at or above 0.95 excluded | 35 | 0.493 | 0.9996 | not determined (MDC not reached) | 74 | 0.170 | 1.0000 | not determined (MDC not reached) | - |
| S2|btc_coinmetrics|h1|l1|level | Bitcoin | 150 | 0.060 | -0.108 to 0.227 | -0.127 to 0.246 | 1.0000 | effects at or above 0.50 excluded | 57 | 0.132 | 1.0000 | effects at or above 0.70 excluded | 90 | 0.041 | 1.0000 | effects at or above 0.60 excluded | 0.041 |
| S2|btc_coinmetrics|h1|l1|d1 | Bitcoin | 149 | 0.088 | -0.044 to 0.219 | -0.064 to 0.239 | 0.9998 | effects at or above 0.45 excluded | 56 | 0.074 | 1.0000 | effects at or above 0.65 excluded | 90 | 0.100 | 0.9999 | effects at or above 0.55 excluded | 0.166 |
| S2|btc_coinmetrics|h1|l1|d3 | Bitcoin | 147 | 0.142 | -0.003 to 0.287 | 0.017 to 0.268 | 0.9856 | effects at or above 0.50 excluded | 54 | 0.236 | 0.9988 | effects at or above 0.70 excluded | 90 | 0.086 | 1.0000 | effects at or above 0.60 excluded | 0.152 |
| S2|btc_coinmetrics|h1|l1|d6 | Bitcoin | 144 | 0.236 | 0.071 to 0.402 | 0.095 to 0.378 | 0.4615 | effects at or above 0.50 excluded | 51 | 0.355 | 0.6891 | effects at or above 0.70 excluded | 90 | 0.182 | 0.9875 | effects at or above 0.60 excluded | 0.178 |
| S2|btc_coinmetrics|h1|l2|level | Bitcoin | 149 | 0.034 | -0.139 to 0.206 | -0.162 to 0.230 | 1.0000 | effects at or above 0.50 excluded | 56 | 0.109 | 1.0000 | effects at or above 0.70 excluded | 89 | 0.026 | 1.0000 | effects at or above 0.60 excluded | -0.003 |
| S2|btc_coinmetrics|h1|l2|d1 | Bitcoin | 148 | 0.174 | -0.005 to 0.353 | 0.022 to 0.326 | 0.8211 | effects at or above 0.45 excluded | 55 | 0.247 | 0.9865 | effects at or above 0.65 excluded | 89 | 0.129 | 0.9992 | effects at or above 0.55 excluded | 0.140 |
| S2|btc_coinmetrics|h1|l2|d3 | Bitcoin | 146 | 0.131 | -0.029 to 0.290 | -0.015 to 0.276 | 0.9931 | effects at or above 0.45 excluded | 53 | 0.267 | 0.9775 | effects at or above 0.65 excluded | 89 | 0.050 | 1.0000 | effects at or above 0.60 excluded | 0.078 |
| S2|btc_coinmetrics|h1|l2|d6 | Bitcoin | 143 | 0.245 | 0.062 to 0.427 | 0.097 to 0.393 | 0.4064 | effects at or above 0.50 excluded | 50 | 0.326 | 0.8483 | effects at or above 0.70 excluded | 89 | 0.221 | 0.9228 | effects at or above 0.60 excluded | 0.167 |
| S2|btc_coinmetrics|h1|l3|level | Bitcoin | 148 | -0.036 | -0.210 to 0.138 | -0.240 to 0.168 | 1.0000 | effects at or above 0.50 excluded | 55 | -0.075 | 1.0000 | effects at or above 0.70 excluded | 88 | 0.020 | 1.0000 | effects at or above 0.60 excluded | -0.059 |
| S2|btc_coinmetrics|h1|l3|d1 | Bitcoin | 147 | -0.007 | -0.151 to 0.137 | -0.150 to 0.135 | 1.0000 | effects at or above 0.45 excluded | 54 | 0.078 | 1.0000 | effects at or above 0.65 excluded | 88 | -0.067 | 1.0000 | effects at or above 0.55 excluded | -0.039 |
| S2|btc_coinmetrics|h1|l3|d3 | Bitcoin | 145 | 0.073 | -0.076 to 0.221 | -0.058 to 0.203 | 1.0000 | effects at or above 0.45 excluded | 52 | 0.120 | 1.0000 | effects at or above 0.65 excluded | 88 | 0.055 | 1.0000 | effects at or above 0.60 excluded | 0.037 |
| S2|btc_coinmetrics|h1|l3|d6 | Bitcoin | 142 | 0.195 | 0.028 to 0.361 | 0.045 to 0.344 | 0.8290 | effects at or above 0.50 excluded | 49 | 0.220 | 0.9999 | effects at or above 0.75 excluded | 88 | 0.212 | 0.9514 | effects at or above 0.60 excluded | 0.166 |
| S2|btc_coinmetrics|h1|l4|level | Bitcoin | 147 | -0.033 | -0.210 to 0.145 | -0.240 to 0.174 | 1.0000 | effects at or above 0.50 excluded | 54 | -0.111 | 1.0000 | effects at or above 0.70 excluded | 87 | 0.055 | 1.0000 | effects at or above 0.60 excluded | -0.052 |
| S2|btc_coinmetrics|h1|l4|d1 | Bitcoin | 146 | 0.078 | -0.066 to 0.221 | -0.084 to 0.239 | 1.0000 | effects at or above 0.45 excluded | 53 | 0.150 | 1.0000 | effects at or above 0.65 excluded | 87 | 0.034 | 1.0000 | effects at or above 0.55 excluded | 0.147 |
| S2|btc_coinmetrics|h1|l4|d3 | Bitcoin | 144 | 0.228 | 0.055 to 0.401 | 0.070 to 0.387 | 0.4926 | effects at or above 0.45 excluded | 51 | 0.303 | 0.9234 | effects at or above 0.70 excluded | 87 | 0.211 | 0.9455 | effects at or above 0.60 excluded | 0.205 |
| S2|btc_coinmetrics|h1|l4|d6 | Bitcoin | 141 | 0.249 | 0.067 to 0.432 | 0.081 to 0.418 | 0.4665 | effects at or above 0.50 excluded | 48 | 0.245 | 0.9998 | effects at or above 0.80 excluded | 87 | 0.297 | 0.5545 | effects at or above 0.60 excluded | 0.201 |
| S2|btc_coinmetrics|h1|l5|level | Bitcoin | 146 | -0.052 | -0.232 to 0.128 | -0.264 to 0.160 | 1.0000 | effects at or above 0.50 excluded | 53 | -0.161 | 1.0000 | effects at or above 0.75 excluded | 86 | 0.038 | 1.0000 | effects at or above 0.60 excluded | -0.046 |
| S2|btc_coinmetrics|h1|l5|d1 | Bitcoin | 145 | 0.070 | -0.108 to 0.247 | -0.098 to 0.238 | 1.0000 | effects at or above 0.45 excluded | 52 | -0.010 | 1.0000 | effects at or above 0.65 excluded | 86 | 0.138 | 0.9986 | effects at or above 0.55 excluded | 0.059 |
| S2|btc_coinmetrics|h1|l5|d3 | Bitcoin | 143 | 0.253 | 0.052 to 0.454 | 0.071 to 0.434 | 0.3171 | effects at or above 0.50 excluded | 50 | 0.225 | 0.9996 | effects at or above 0.70 excluded | 86 | 0.309 | 0.3931 | not determined (MDC 0.60) | 0.167 |
| S2|btc_coinmetrics|h1|l5|d6 | Bitcoin | 140 | 0.211 | 0.026 to 0.396 | 0.018 to 0.403 | 0.7407 | effects at or above 0.50 excluded | 47 | 0.108 | 1.0000 | effects at or above 0.75 excluded | 86 | 0.325 | 0.3724 | not determined (MDC 0.60) | 0.156 |
| S2|btc_coinmetrics|h1|l6|level | Bitcoin | 145 | -0.063 | -0.244 to 0.118 | -0.270 to 0.143 | 1.0000 | effects at or above 0.50 excluded | 52 | -0.107 | 1.0000 | effects at or above 0.75 excluded | 85 | -0.007 | 1.0000 | effects at or above 0.60 excluded | -0.045 |
| S2|btc_coinmetrics|h1|l6|d1 | Bitcoin | 144 | 0.285 | 0.071 to 0.500 | 0.139 to 0.432 | 0.0635 | not determined (MDC 0.45) | 51 | 0.411 | 0.2705 | effects at or above 0.70 excluded | 85 | 0.225 | 0.8267 | not determined (MDC 0.55) | 0.275 |
| S2|btc_coinmetrics|h1|l6|d3 | Bitcoin | 142 | 0.227 | 0.036 to 0.418 | 0.057 to 0.397 | 0.5703 | effects at or above 0.50 excluded | 49 | 0.205 | 1.0000 | effects at or above 0.75 excluded | 85 | 0.277 | 0.6577 | effects at or above 0.60 excluded | 0.201 |
| S2|btc_coinmetrics|h1|l6|d6 | Bitcoin | 139 | 0.190 | 0.007 to 0.374 | 0.010 to 0.371 | 0.8605 | effects at or above 0.50 excluded | 46 | 0.119 | 1.0000 | effects at or above 0.75 excluded | 85 | 0.286 | 0.6246 | effects at or above 0.60 excluded | 0.174 |
| S2|btc_coinmetrics|h3|l1|level | Bitcoin | 148 | 0.027 | -0.237 to 0.291 | -0.262 to 0.316 | 1.0000 | effects at or above 0.70 excluded | 55 | 0.052 | 1.0000 | effects at or above 0.95 excluded | 88 | 0.043 | 1.0000 | effects at or above 0.90 excluded | -0.025 |
| S2|btc_coinmetrics|h3|l1|d1 | Bitcoin | 147 | 0.133 | -0.009 to 0.274 | -0.019 to 0.284 | 0.9937 | effects at or above 0.50 excluded | 54 | 0.215 | 0.9997 | effects at or above 0.70 excluded | 88 | 0.089 | 1.0000 | effects at or above 0.60 excluded | 0.156 |
| S2|btc_coinmetrics|h3|l1|d3 | Bitcoin | 145 | 0.179 | -0.027 to 0.386 | 0.008 to 0.351 | 0.9960 | effects at or above 0.65 excluded | 52 | 0.338 | 0.9978 | effects at or above 0.90 excluded | 88 | 0.101 | 1.0000 | effects at or above 0.80 excluded | 0.176 |
| S2|btc_coinmetrics|h3|l1|d6 | Bitcoin | 142 | 0.354 | 0.100 to 0.608 | 0.150 to 0.558 | 0.5213 | effects at or above 0.70 excluded | 49 | 0.492 | 0.8706 | effects at or above 0.95 excluded | 88 | 0.322 | 0.9537 | effects at or above 0.85 excluded | 0.301 |
| S2|btc_coinmetrics|h3|l2|level | Bitcoin | 147 | -0.021 | -0.289 to 0.247 | -0.325 to 0.283 | 1.0000 | effects at or above 0.75 excluded | 54 | -0.080 | 1.0000 | effects at or above 0.95 excluded | 87 | 0.051 | 1.0000 | effects at or above 0.90 excluded | -0.083 |
| S2|btc_coinmetrics|h3|l2|d1 | Bitcoin | 146 | 0.125 | -0.029 to 0.280 | -0.020 to 0.271 | 0.9952 | effects at or above 0.45 excluded | 53 | 0.253 | 0.9841 | effects at or above 0.65 excluded | 87 | 0.051 | 1.0000 | effects at or above 0.60 excluded | 0.137 |
| S2|btc_coinmetrics|h3|l2|d3 | Bitcoin | 144 | 0.225 | 0.011 to 0.439 | 0.053 to 0.397 | 0.9558 | effects at or above 0.65 excluded | 51 | 0.372 | 0.9858 | effects at or above 0.90 excluded | 87 | 0.169 | 0.9999 | effects at or above 0.80 excluded | 0.192 |
| S2|btc_coinmetrics|h3|l2|d6 | Bitcoin | 141 | 0.361 | 0.098 to 0.624 | 0.141 to 0.581 | 0.5274 | effects at or above 0.70 excluded | 48 | 0.418 | 0.9918 | not determined (MDC not reached) | 87 | 0.391 | 0.7992 | effects at or above 0.85 excluded | 0.302 |
| S2|btc_coinmetrics|h3|l3|level | Bitcoin | 146 | -0.066 | -0.339 to 0.208 | -0.382 to 0.251 | 1.0000 | effects at or above 0.75 excluded | 53 | -0.227 | 1.0000 | not determined (MDC not reached) | 86 | 0.059 | 1.0000 | effects at or above 0.90 excluded | -0.120 |
| S2|btc_coinmetrics|h3|l3|d1 | Bitcoin | 145 | 0.073 | -0.071 to 0.217 | -0.068 to 0.215 | 1.0000 | effects at or above 0.45 excluded | 52 | 0.123 | 1.0000 | effects at or above 0.65 excluded | 86 | 0.058 | 1.0000 | effects at or above 0.60 excluded | 0.131 |
| S2|btc_coinmetrics|h3|l3|d3 | Bitcoin | 143 | 0.289 | 0.049 to 0.529 | 0.087 to 0.491 | 0.7326 | effects at or above 0.65 excluded | 50 | 0.350 | 0.9969 | effects at or above 0.95 excluded | 86 | 0.307 | 0.9407 | effects at or above 0.80 excluded | 0.240 |
| S2|btc_coinmetrics|h3|l3|d6 | Bitcoin | 140 | 0.344 | 0.078 to 0.610 | 0.109 to 0.579 | 0.6469 | effects at or above 0.70 excluded | 47 | 0.299 | 1.0000 | not determined (MDC not reached) | 86 | 0.451 | 0.5728 | not determined (MDC 0.85) | 0.294 |
| S2|btc_coinmetrics|h3|l4|level | Bitcoin | 145 | -0.080 | -0.356 to 0.196 | -0.399 to 0.239 | 1.0000 | effects at or above 0.75 excluded | 52 | -0.249 | 1.0000 | not determined (MDC not reached) | 85 | 0.043 | 1.0000 | effects at or above 0.90 excluded | -0.127 |
| S2|btc_coinmetrics|h3|l4|d1 | Bitcoin | 144 | 0.226 | 0.058 to 0.395 | 0.073 to 0.380 | 0.5239 | effects at or above 0.45 excluded | 51 | 0.288 | 0.9453 | effects at or above 0.70 excluded | 85 | 0.216 | 0.9497 | effects at or above 0.60 excluded | 0.249 |
| S2|btc_coinmetrics|h3|l4|d3 | Bitcoin | 142 | 0.371 | 0.100 to 0.642 | 0.141 to 0.601 | 0.3236 | effects at or above 0.65 excluded | 49 | 0.392 | 0.9940 | not determined (MDC not reached) | 85 | 0.425 | 0.5189 | not determined (MDC 0.80) | 0.324 |
| S2|btc_coinmetrics|h3|l4|d6 | Bitcoin | 139 | 0.344 | 0.069 to 0.619 | 0.088 to 0.600 | 0.6466 | effects at or above 0.70 excluded | 46 | 0.229 | 1.0000 | not determined (MDC not reached) | 85 | 0.494 | 0.3959 | not determined (MDC 0.85) | 0.283 |
| S2|btc_coinmetrics|h3|l5|level | Bitcoin | 144 | -0.138 | -0.414 to 0.138 | -0.449 to 0.174 | 1.0000 | effects at or above 0.75 excluded | 51 | -0.329 | 0.9999 | not determined (MDC not reached) | 84 | -0.033 | 1.0000 | effects at or above 0.90 excluded | -0.169 |
| S2|btc_coinmetrics|h3|l5|d1 | Bitcoin | 143 | 0.248 | 0.048 to 0.447 | 0.077 to 0.418 | 0.3660 | effects at or above 0.50 excluded | 50 | 0.220 | 0.9996 | effects at or above 0.70 excluded | 84 | 0.308 | 0.4607 | not determined (MDC 0.60) | 0.220 |
| S2|btc_coinmetrics|h3|l5|d3 | Bitcoin | 141 | 0.335 | 0.062 to 0.609 | 0.094 to 0.577 | 0.5460 | effects at or above 0.65 excluded | 48 | 0.252 | 1.0000 | not determined (MDC not reached) | 84 | 0.447 | 0.4563 | not determined (MDC 0.80) | 0.293 |
| S2|btc_coinmetrics|h3|l5|d6 | Bitcoin | 138 | 0.231 | -0.037 to 0.499 | -0.038 to 0.500 | 0.9825 | effects at or above 0.70 excluded | 45 | 0.077 | 1.0000 | not determined (MDC not reached) | 84 | 0.416 | 0.7235 | effects at or above 0.85 excluded | 0.179 |
| S2|btc_coinmetrics|h3|l6|level | Bitcoin | 143 | -0.201 | -0.476 to 0.074 | -0.482 to 0.080 | 0.9976 | effects at or above 0.75 excluded | 50 | -0.370 | 0.9988 | not determined (MDC not reached) | 83 | -0.129 | 1.0000 | effects at or above 0.90 excluded | -0.209 |
| S2|btc_coinmetrics|h3|l6|d1 | Bitcoin | 142 | 0.225 | 0.036 to 0.413 | 0.080 to 0.370 | 0.5962 | effects at or above 0.50 excluded | 49 | 0.201 | 1.0000 | effects at or above 0.75 excluded | 83 | 0.283 | 0.6664 | effects at or above 0.60 excluded | 0.232 |
| S2|btc_coinmetrics|h3|l6|d3 | Bitcoin | 140 | 0.246 | 0.006 to 0.486 | 0.018 to 0.475 | 0.9375 | effects at or above 0.65 excluded | 47 | 0.103 | 1.0000 | not determined (MDC not reached) | 83 | 0.391 | 0.7193 | effects at or above 0.85 excluded | 0.231 |
| S2|btc_coinmetrics|h3|l6|d6 | Bitcoin | 137 | 0.106 | -0.156 to 0.368 | -0.170 to 0.382 | 1.0000 | effects at or above 0.70 excluded | 44 | -0.037 | 1.0000 | not determined (MDC not reached) | 83 | 0.279 | 0.9926 | effects at or above 0.85 excluded | 0.073 |
| S2|btc_coinmetrics|h6|l1|level | Bitcoin | 145 | -0.034 | -0.375 to 0.308 | -0.405 to 0.338 | 1.0000 | effects at or above 0.90 excluded | 52 | -0.187 | 1.0000 | not determined (MDC not reached) | 85 | 0.058 | 1.0000 | not determined (MDC not reached) | -0.115 |
| S2|btc_coinmetrics|h6|l1|d1 | Bitcoin | 144 | 0.231 | 0.072 to 0.390 | 0.062 to 0.400 | 0.6040 | effects at or above 0.50 excluded | 51 | 0.317 | 0.8850 | effects at or above 0.70 excluded | 85 | 0.203 | 0.9873 | effects at or above 0.65 excluded | 0.257 |
| S2|btc_coinmetrics|h6|l1|d3 | Bitcoin | 142 | 0.359 | 0.108 to 0.609 | 0.148 to 0.569 | 0.5962 | effects at or above 0.70 excluded | 49 | 0.448 | 0.9688 | not determined (MDC not reached) | 85 | 0.358 | 0.9446 | effects at or above 0.90 excluded | 0.314 |
| S2|btc_coinmetrics|h6|l1|d6 | Bitcoin | 139 | 0.456 | 0.139 to 0.773 | 0.211 to 0.701 | 0.4951 | effects at or above 0.85 excluded | 46 | 0.438 | 0.9996 | not determined (MDC not reached) | 85 | 0.549 | 0.6589 | not determined (MDC not reached) | 0.385 |
| S2|btc_coinmetrics|h6|l2|level | Bitcoin | 144 | -0.102 | -0.444 to 0.240 | -0.483 to 0.279 | 1.0000 | effects at or above 0.90 excluded | 51 | -0.321 | 1.0000 | not determined (MDC not reached) | 84 | 0.013 | 1.0000 | not determined (MDC not reached) | -0.173 |
| S2|btc_coinmetrics|h6|l2|d1 | Bitcoin | 143 | 0.247 | 0.069 to 0.424 | 0.092 to 0.402 | 0.5104 | effects at or above 0.50 excluded | 50 | 0.292 | 0.9554 | effects at or above 0.70 excluded | 84 | 0.250 | 0.9189 | effects at or above 0.65 excluded | 0.223 |
| S2|btc_coinmetrics|h6|l2|d3 | Bitcoin | 141 | 0.367 | 0.104 to 0.630 | 0.153 to 0.580 | 0.6070 | effects at or above 0.75 excluded | 48 | 0.377 | 0.9994 | not determined (MDC not reached) | 84 | 0.414 | 0.8490 | effects at or above 0.95 excluded | 0.322 |
| S2|btc_coinmetrics|h6|l2|d6 | Bitcoin | 138 | 0.387 | 0.069 to 0.705 | 0.129 to 0.645 | 0.7883 | effects at or above 0.85 excluded | 45 | 0.293 | 1.0000 | not determined (MDC not reached) | 84 | 0.536 | 0.7130 | not determined (MDC not reached) | 0.334 |
| S2|btc_coinmetrics|h6|l3|level | Bitcoin | 143 | -0.173 | -0.514 to 0.169 | -0.545 to 0.200 | 1.0000 | effects at or above 0.90 excluded | 50 | -0.435 | 0.9995 | not determined (MDC not reached) | 83 | -0.050 | 1.0000 | not determined (MDC not reached) | -0.212 |
| S2|btc_coinmetrics|h6|l3|d1 | Bitcoin | 142 | 0.193 | 0.031 to 0.356 | 0.045 to 0.341 | 0.8986 | effects at or above 0.50 excluded | 49 | 0.189 | 1.0000 | effects at or above 0.75 excluded | 83 | 0.229 | 0.9710 | effects at or above 0.65 excluded | 0.230 |
| S2|btc_coinmetrics|h6|l3|d3 | Bitcoin | 140 | 0.349 | 0.080 to 0.618 | 0.104 to 0.593 | 0.7158 | effects at or above 0.75 excluded | 47 | 0.261 | 1.0000 | not determined (MDC not reached) | 83 | 0.460 | 0.7161 | effects at or above 0.95 excluded | 0.328 |
| S2|btc_coinmetrics|h6|l3|d6 | Bitcoin | 137 | 0.293 | -0.017 to 0.604 | 0.010 to 0.577 | 0.9793 | effects at or above 0.85 excluded | 44 | 0.143 | 1.0000 | not determined (MDC not reached) | 83 | 0.484 | 0.8674 | not determined (MDC not reached) | 0.268 |
| S2|btc_coinmetrics|h6|l4|level | Bitcoin | 142 | -0.223 | -0.565 to 0.118 | -0.574 to 0.128 | 0.9997 | effects at or above 0.90 excluded | 49 | -0.480 | 0.9962 | not determined (MDC not reached) | 82 | -0.123 | 1.0000 | not determined (MDC not reached) | -0.249 |
| S2|btc_coinmetrics|h6|l4|d1 | Bitcoin | 141 | 0.245 | 0.066 to 0.425 | 0.101 to 0.390 | 0.6127 | effects at or above 0.55 excluded | 48 | 0.189 | 1.0000 | effects at or above 0.80 excluded | 82 | 0.305 | 0.7370 | effects at or above 0.70 excluded | 0.273 |
| S2|btc_coinmetrics|h6|l4|d3 | Bitcoin | 139 | 0.345 | 0.067 to 0.623 | 0.070 to 0.620 | 0.7301 | effects at or above 0.75 excluded | 46 | 0.179 | 1.0000 | not determined (MDC not reached) | 82 | 0.502 | 0.5546 | not determined (MDC 0.95) | 0.308 |
| S2|btc_coinmetrics|h6|l4|d6 | Bitcoin | 136 | 0.225 | -0.093 to 0.543 | -0.076 to 0.525 | 0.9986 | effects at or above 0.85 excluded | 43 | 0.036 | 1.0000 | not determined (MDC not reached) | 82 | 0.435 | 0.9497 | not determined (MDC not reached) | 0.192 |
| S2|btc_coinmetrics|h6|l5|level | Bitcoin | 141 | -0.288 | -0.630 to 0.055 | -0.604 to 0.028 | 0.9945 | effects at or above 0.90 excluded | 48 | -0.510 | 0.9887 | not determined (MDC not reached) | 81 | -0.229 | 0.9999 | not determined (MDC not reached) | -0.303 |
| S2|btc_coinmetrics|h6|l5|d1 | Bitcoin | 140 | 0.213 | 0.030 to 0.396 | 0.024 to 0.402 | 0.8073 | effects at or above 0.50 excluded | 47 | 0.087 | 1.0000 | effects at or above 0.75 excluded | 81 | 0.338 | 0.5283 | effects at or above 0.70 excluded | 0.213 |
| S2|btc_coinmetrics|h6|l5|d3 | Bitcoin | 138 | 0.234 | -0.040 to 0.508 | -0.045 to 0.514 | 0.9900 | effects at or above 0.75 excluded | 45 | 0.048 | 1.0000 | not determined (MDC not reached) | 81 | 0.432 | 0.8267 | effects at or above 0.95 excluded | 0.219 |
| S2|btc_coinmetrics|h6|l5|d6 | Bitcoin | 135 | 0.114 | -0.202 to 0.430 | -0.184 to 0.412 | 1.0000 | effects at or above 0.85 excluded | 42 | -0.068 | 1.0000 | not determined (MDC not reached) | 81 | 0.332 | 0.9977 | not determined (MDC not reached) | 0.082 |
| S2|btc_coinmetrics|h6|l6|level | Bitcoin | 140 | -0.339 | -0.686 to 0.008 | -0.606 to -0.073 | 0.9692 | effects at or above 0.90 excluded | 47 | -0.469 | 0.9977 | not determined (MDC not reached) | 80 | -0.333 | 0.9991 | not determined (MDC not reached) | -0.343 |
| S2|btc_coinmetrics|h6|l6|d1 | Bitcoin | 139 | 0.190 | 0.008 to 0.373 | 0.016 to 0.364 | 0.9136 | effects at or above 0.55 excluded | 46 | 0.059 | 1.0000 | effects at or above 0.75 excluded | 80 | 0.307 | 0.7161 | effects at or above 0.70 excluded | 0.183 |
| S2|btc_coinmetrics|h6|l6|d3 | Bitcoin | 137 | 0.108 | -0.163 to 0.379 | -0.151 to 0.366 | 1.0000 | effects at or above 0.75 excluded | 44 | -0.044 | 1.0000 | not determined (MDC not reached) | 80 | 0.296 | 0.9964 | effects at or above 0.95 excluded | 0.140 |
| S2|btc_coinmetrics|h6|l6|d6 | Bitcoin | 134 | 0.027 | -0.294 to 0.348 | -0.223 to 0.278 | 1.0000 | effects at or above 0.85 excluded | 41 | -0.090 | 1.0000 | not determined (MDC not reached) | 80 | 0.186 | 1.0000 | not determined (MDC not reached) | 0.012 |
| S2|btc_coinmetrics|h12|l1|level | Bitcoin | 139 | -0.276 | -0.703 to 0.150 | -0.662 to 0.109 | 0.9998 | not determined (MDC not reached) | 46 | -0.441 | 0.9998 | not determined (MDC not reached) | 79 | -0.252 | 1.0000 | not determined (MDC not reached) | -0.245 |
| S2|btc_coinmetrics|h12|l1|d1 | Bitcoin | 138 | 0.176 | 0.001 to 0.351 | 0.011 to 0.341 | 0.9763 | effects at or above 0.55 excluded | 45 | 0.198 | 1.0000 | effects at or above 0.70 excluded | 79 | 0.231 | 0.9939 | effects at or above 0.75 excluded | 0.235 |
| S2|btc_coinmetrics|h12|l1|d3 | Bitcoin | 136 | 0.244 | -0.034 to 0.523 | 0.012 to 0.477 | 0.9950 | effects at or above 0.80 excluded | 43 | 0.230 | 1.0000 | not determined (MDC not reached) | 79 | 0.345 | 0.9972 | not determined (MDC not reached) | 0.294 |
| S2|btc_coinmetrics|h12|l1|d6 | Bitcoin | 133 | 0.289 | -0.062 to 0.640 | 0.067 to 0.512 | 0.9966 | effects at or above 0.95 excluded | 40 | 0.238 | 1.0000 | not determined (MDC not reached) | 79 | 0.434 | 0.9952 | not determined (MDC not reached) | 0.305 |
| S2|btc_coinmetrics|h12|l2|level | Bitcoin | 138 | -0.322 | -0.746 to 0.103 | -0.687 to 0.043 | 0.9988 | not determined (MDC not reached) | 45 | -0.476 | 0.9996 | not determined (MDC not reached) | 78 | -0.316 | 0.9999 | not determined (MDC not reached) | -0.293 |
| S2|btc_coinmetrics|h12|l2|d1 | Bitcoin | 137 | 0.145 | -0.029 to 0.318 | -0.016 to 0.306 | 0.9974 | effects at or above 0.55 excluded | 44 | 0.164 | 1.0000 | effects at or above 0.70 excluded | 78 | 0.202 | 0.9991 | effects at or above 0.80 excluded | 0.207 |
| S2|btc_coinmetrics|h12|l2|d3 | Bitcoin | 135 | 0.215 | -0.062 to 0.492 | -0.009 to 0.439 | 0.9986 | effects at or above 0.80 excluded | 42 | 0.168 | 1.0000 | not determined (MDC not reached) | 78 | 0.335 | 0.9984 | not determined (MDC not reached) | 0.248 |
| S2|btc_coinmetrics|h12|l2|d6 | Bitcoin | 132 | 0.247 | -0.100 to 0.593 | 0.042 to 0.452 | 0.9993 | effects at or above 0.95 excluded | 39 | 0.130 | 1.0000 | not determined (MDC not reached) | 78 | 0.402 | 0.9986 | not determined (MDC not reached) | 0.260 |
| S2|btc_coinmetrics|h12|l3|level | Bitcoin | 137 | -0.358 | -0.782 to 0.067 | -0.693 to -0.022 | 0.9967 | not determined (MDC not reached) | 44 | -0.491 | 0.9995 | not determined (MDC not reached) | 77 | -0.372 | 0.9999 | not determined (MDC not reached) | -0.333 |
| S2|btc_coinmetrics|h12|l3|d1 | Bitcoin | 136 | 0.137 | -0.035 to 0.309 | -0.002 to 0.275 | 0.9986 | effects at or above 0.55 excluded | 43 | 0.068 | 1.0000 | effects at or above 0.75 excluded | 77 | 0.210 | 0.9986 | effects at or above 0.80 excluded | 0.189 |
| S2|btc_coinmetrics|h12|l3|d3 | Bitcoin | 134 | 0.212 | -0.069 to 0.493 | 0.019 to 0.406 | 0.9990 | effects at or above 0.80 excluded | 41 | 0.115 | 1.0000 | not determined (MDC not reached) | 77 | 0.341 | 0.9980 | not determined (MDC not reached) | 0.236 |
| S2|btc_coinmetrics|h12|l3|d6 | Bitcoin | 131 | 0.201 | -0.140 to 0.542 | 0.006 to 0.396 | 1.0000 | effects at or above 0.95 excluded | 38 | 0.049 | 1.0000 | not determined (MDC not reached) | 77 | 0.357 | 0.9995 | not determined (MDC not reached) | 0.210 |
| S2|btc_coinmetrics|h12|l4|level | Bitcoin | 136 | -0.387 | -0.811 to 0.037 | -0.685 to -0.089 | 0.9930 | not determined (MDC not reached) | 43 | -0.442 | 0.9999 | not determined (MDC not reached) | 76 | -0.436 | 0.9992 | not determined (MDC not reached) | -0.364 |
| S2|btc_coinmetrics|h12|l4|d1 | Bitcoin | 135 | 0.126 | -0.047 to 0.299 | -0.010 to 0.262 | 0.9994 | effects at or above 0.55 excluded | 42 | 0.100 | 1.0000 | effects at or above 0.75 excluded | 76 | 0.215 | 0.9986 | effects at or above 0.80 excluded | 0.162 |
| S2|btc_coinmetrics|h12|l4|d3 | Bitcoin | 133 | 0.219 | -0.065 to 0.503 | 0.043 to 0.395 | 0.9986 | effects at or above 0.80 excluded | 40 | 0.136 | 1.0000 | not determined (MDC not reached) | 76 | 0.350 | 0.9976 | not determined (MDC not reached) | 0.232 |
| S2|btc_coinmetrics|h12|l4|d6 | Bitcoin | 130 | 0.144 | -0.191 to 0.479 | -0.058 to 0.346 | 1.0000 | effects at or above 0.95 excluded | 37 | 0.082 | 1.0000 | not determined (MDC not reached) | 76 | 0.281 | 0.9999 | not determined (MDC not reached) | 0.153 |
| S2|btc_coinmetrics|h12|l5|level | Bitcoin | 135 | -0.415 | -0.842 to 0.012 | -0.674 to -0.156 | 0.9848 | not determined (MDC not reached) | 42 | -0.404 | 1.0000 | not determined (MDC not reached) | 75 | -0.508 | 0.9962 | not determined (MDC not reached) | -0.382 |
| S2|btc_coinmetrics|h12|l5|d1 | Bitcoin | 134 | 0.138 | -0.041 to 0.318 | 0.041 to 0.235 | 0.9986 | effects at or above 0.55 excluded | 41 | 0.076 | 1.0000 | effects at or above 0.80 excluded | 75 | 0.211 | 0.9986 | effects at or above 0.80 excluded | 0.162 |
| S2|btc_coinmetrics|h12|l5|d3 | Bitcoin | 132 | 0.180 | -0.101 to 0.461 | 0.014 to 0.347 | 0.9999 | effects at or above 0.80 excluded | 39 | 0.041 | 1.0000 | not determined (MDC not reached) | 75 | 0.308 | 0.9994 | not determined (MDC not reached) | 0.190 |
| S2|btc_coinmetrics|h12|l5|d6 | Bitcoin | 129 | 0.074 | -0.255 to 0.404 | -0.132 to 0.281 | 1.0000 | effects at or above 0.95 excluded | 36 | 0.068 | 1.0000 | not determined (MDC not reached) | 75 | 0.185 | 1.0000 | not determined (MDC not reached) | 0.096 |
| S2|btc_coinmetrics|h12|l6|level | Bitcoin | 134 | -0.446 | -0.877 to -0.015 | -0.666 to -0.226 | 0.9692 | not determined (MDC not reached) | 41 | -0.358 | 1.0000 | not determined (MDC not reached) | 74 | -0.571 | 0.9879 | not determined (MDC not reached) | -0.406 |
| S2|btc_coinmetrics|h12|l6|d1 | Bitcoin | 133 | 0.148 | -0.033 to 0.329 | 0.043 to 0.254 | 0.9968 | effects at or above 0.55 excluded | 40 | 0.108 | 1.0000 | effects at or above 0.80 excluded | 74 | 0.226 | 0.9976 | effects at or above 0.80 excluded | 0.147 |
| S2|btc_coinmetrics|h12|l6|d3 | Bitcoin | 131 | 0.107 | -0.165 to 0.380 | -0.077 to 0.292 | 1.0000 | effects at or above 0.80 excluded | 38 | -0.022 | 1.0000 | not determined (MDC not reached) | 74 | 0.226 | 0.9999 | not determined (MDC not reached) | 0.121 |
| S2|btc_coinmetrics|h12|l6|d6 | Bitcoin | 128 | -0.006 | -0.332 to 0.320 | -0.216 to 0.204 | 1.0000 | effects at or above 0.95 excluded | 35 | 0.093 | 1.0000 | not determined (MDC not reached) | 74 | 0.073 | 1.0000 | not determined (MDC not reached) | 0.034 |

<!-- file:research/phase2/protocol.toml --> <!-- cell:03_secondary/c05 --> <!-- cell:03_secondary/c06 --> <!-- cell:03_secondary/c07 --> <!-- cell:01_panel/c02 -->
