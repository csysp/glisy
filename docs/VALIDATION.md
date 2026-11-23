# Validation of GLI v1.0 against returns (brief phase 2)

Status: results of protocol version 2 for the owner, awaiting gate G3. Every number below is the current vintage of the data, read from an executed notebook's results file or from the pre-registered protocol; the marker after a number names the notebook cell or file it came from. Until the owner decides at G3, the standing line applies to every response and nothing in this document is adopted.

## Summary for the owner

**What was tested.** The frozen index (GLI v1.0, headline score only; its dollar pillar is the synthetic dollar index) was compared with later market returns.

- The index has 153<!-- cell:01_panel/c02 --> official prints, 2014-01<!-- cell:01_panel/c02 --> to 2026-09<!-- cell:01_panel/c02 -->.
- The returns are monthly, 2013-12<!-- cell:01_panel/c02 --> to 2026-09<!-- cell:01_panel/c02 --> (154<!-- cell:01_panel/c02 --> months): six regional equity markets from the Kenneth R. French Data Library. French US is a stand-in for the S&P 500, not the S&P 500. Bitcoin was a target in protocol version 1 and was removed by the owner; see "Version history".
- The question was whether the index level, or its 1-, 3- or 6-month change, is associated with the returns of the following 1, 3, 6 or 12 months by more than chance would produce, once the correction for making many comparisons is applied.
- The method was fixed and hashed before any return was compared with the index (protocol version 2<!-- file:research/phase2/v2/protocol.toml -->, digest 6d874e9f76320898c116080927d4e7e375105609b8fc77ebe04d9fe15872b2e4<!-- file:research/phase2/v2/protocol.toml.sha256 -->).

**The answer.** The pre-registered tests did not find the index level or its changes to be associated with later returns beyond chance after correction.

- Primary family (the index level against 24<!-- cell:02_primary/c05 --> return measures, starting in the month after each print's Preliminary date): cells significant at the family level, 0<!-- cell:02_primary/c03 --> in sample.
- The same family out of sample from 2019: 0<!-- cell:02_primary/c04 -->; on the full sample: 0<!-- cell:02_primary/c05 -->.
- Secondary family S1 (72<!-- cell:03_secondary/c03 --> cells, the index changes at lag 0), added over the three samples: 0<!-- cell:03_secondary/c04 --><!-- cell:03_secondary/c03 -->.
- Secondary family S2 (576<!-- cell:03_secondary/c07 --> cells, every predictor at lags 1 to 6), added over the three samples: 0<!-- cell:03_secondary/c05 --><!-- cell:03_secondary/c06 --><!-- cell:03_secondary/c07 -->.
- The evidence bar for changing the disclaimer wording is therefore **not met<!-- cell:02_primary/c08 -->**.

**What this does not show.** Most cells are too weak a test to tell. The return windows overlap, and the history is short.

- In sample there are between 47<!-- cell:02_primary/c03 --> and 58<!-- cell:02_primary/c03 --> prints per primary cell; out of sample, between 80<!-- cell:02_primary/c04 --> and 91<!-- cell:02_primary/c04 -->.
- The smallest correlation the primary family could reliably detect (with 80%<!-- file:research/phase2/v2/protocol.toml --> probability) was between 0.40<!-- cell:02_primary/c03 --> and 0.85<!-- cell:02_primary/c03 --> in sample.
- Out of sample it was between 0.30<!-- cell:02_primary/c04 --> and 0.90<!-- cell:02_primary/c04 -->. That is the minimum detectable correlation (MDC).

A cell labelled "not determined" says the data cannot tell. A cell labelled "effects at or above X excluded" says only that associations of that size or larger are unlikely, and X is often large. Neither label is evidence that the index and returns are unrelated, and this document does not claim that. It claims only that this much data, tested this strictly, did not show an association.

**The wording.** Because the evidence bar is not met, the pre-registered rule leaves the proposed disclaimer wording equal to the standing sentence: "The index has not been shown to forecast returns.<!-- file:research/phase2/disclaimer.toml -->" The sentence in force is "The index has not been shown to forecast returns.<!-- file:research/phase2/disclaimer.toml -->" and stays so until the owner decides at G3.

**Open items.** The owner decides at G3 whether to approve these results and the wording. The owner's answers of 2026-11-23 are recorded, and the items still open at later gates are listed undecided, under "Owner decisions needed at G3".

## Version history

This document reports protocol version 2<!-- file:research/phase2/v2/protocol.toml -->. A first version was run before it, and it is disclosed here in full.

- **Version 1 was run first.** Its protocol (digest 3a69019e4afe02d1231d4dd709d48481351ee70a9b18ecfcca0a4e8243b6d1be<!-- file:research/phase2/protocol.toml.sha256 -->) had 7<!-- file:research/phase2/protocol.toml --> targets: the six French market returns and Bitcoin (Coin Metrics Community PriceUSD), with the same method in every other respect. It was run once in full, on frozen data with digest 011ea1ecd4f3d951b068ebc981c5aa7d91938cad553812fd479fd30b348ffe19<!-- file:research/phase2/inputs/returns_freeze.json -->. The version 2 protocol records: "version 1 was run once in full (seven targets including Bitcoin, same method) and stands complete at commit d91326f9033741be490b4ae62f5692987646d0f5; its protocol, freeze, notebooks, results and document stay in the repository unedited and are disclosed, never deleted or rewritten<!-- file:research/phase2/v2/protocol.toml -->".
- **The owner then removed Bitcoin.** The owner's instruction, as the version 2 protocol records it: "2026-11-23: the owner removed Bitcoin from the validation and chose 'Protocol v2 + re-run'; the out-of-sample threshold stays oos_alpha divided by the number of survivors<!-- file:research/phase2/v2/protocol.toml -->".
- **Why a new version was needed.** Removing a target changes the multiple-testing correction. In the protocol's words: "removing a target changes the family-wise correction: the step-down max-T of each family is taken over its own cells, so the adjusted p, the family critical values, the survivors and the family-level minimum detectable correlations of the remaining cells all depend on which targets are in the family; version 1 results with the Bitcoin cells deleted would not be the result of any pre-registered test, so the six-target test is pre-registered here and run once<!-- file:research/phase2/v2/protocol.toml -->".
- **What changed.** Only the removal and what follows from it, in the protocol's words. Changed:
  - targets: six French files in the version 1 order, French US first<!-- file:research/phase2/v2/protocol.toml -->
  - families: cells P 24, S1 72, S2 576 (six targets x four horizons x predictors x lags); alphas unchanged<!-- file:research/phase2/v2/protocol.toml -->
  - families.companion: the 24 level cells at lag 1<!-- file:research/phase2/v2/protocol.toml -->
  - null.method: all six targets with the same block indices<!-- file:research/phase2/v2/protocol.toml -->
  - construction.end_month_rule: the last month present in all six target series<!-- file:research/phase2/v2/protocol.toml -->
  - freeze and order: the version 2 paths under research/phase2/v2<!-- file:research/phase2/v2/protocol.toml -->
- **Removed with Bitcoin.**
  - the target btc_coinmetrics (Coin Metrics Community PriceUSD) and its endpoint<!-- file:research/phase2/v2/protocol.toml -->
  - [cross_check] (the private CBBTCUSD cross-check of the Bitcoin series)<!-- file:research/phase2/v2/protocol.toml -->
  - construction.bitcoin and construction.bitcoin_alternative<!-- file:research/phase2/v2/protocol.toml -->
  - statistic.bitcoin_robustness (Spearman for Bitcoin cells)<!-- file:research/phase2/v2/protocol.toml -->
  - sensitivities.bitcoin_shift_days, bitcoin_shift_scope and bitcoin_spearman<!-- file:research/phase2/v2/protocol.toml -->
  - diagnostics.cross_check_report<!-- file:research/phase2/v2/protocol.toml -->
- **Unchanged.** "everything else, rule for rule and number for number: frozen inputs, engine pins, alignment, predictors, horizons, lags, statistic, family alphas, null block, resamples, seed and stream, intervals, splits, sub-samples, the block-length and unpurged sensitivities, the evidence bar and its threshold, power, labels, the Stambaugh diagnostic, the band-variant description and the wording rule<!-- file:research/phase2/v2/protocol.toml -->". The protocol adds: "no version 1 result informed any choice in this file; the only changes are the owner's removal of Bitcoin and what follows from it mechanically<!-- file:research/phase2/v2/protocol.toml -->".
- **What version 1 found.** Family P had 28<!-- cell:v1_02_primary/c05 --> cells. Cells significant at the family level: 0<!-- cell:v1_02_primary/c03 --> in sample, 0<!-- cell:v1_02_primary/c04 --> out of sample from 2019 and 0<!-- cell:v1_02_primary/c05 --> on the full sample. The smallest adjusted p was 0.833<!-- cell:v1_02_primary/c03 --> in sample (Bitcoin, 12-month, lag 0, level<!-- cell:v1_02_primary/c03 --><!-- file:research/phase2/protocol.toml -->), 0.598<!-- cell:v1_02_primary/c04 --> out of sample (French North America, 1-month, lag 0, level<!-- cell:v1_02_primary/c04 --><!-- file:research/phase2/protocol.toml -->) and 0.350<!-- cell:v1_02_primary/c05 --> on the full sample (French North America, 1-month, lag 0, level<!-- cell:v1_02_primary/c05 --><!-- file:research/phase2/protocol.toml -->). The secondary families S1 (84<!-- cell:v1_03_secondary/c03 --> cells) and S2 (672<!-- cell:v1_03_secondary/c07 --> cells) had 0<!-- cell:v1_03_secondary/c04 --><!-- cell:v1_03_secondary/c03 --> and 0<!-- cell:v1_03_secondary/c05 --><!-- cell:v1_03_secondary/c06 --><!-- cell:v1_03_secondary/c07 --> significant cells over the three samples. The evidence bar of version 1 was **not met<!-- cell:v1_02_primary/c08 -->**.
- **Version 1 data checks closed by the removal.** The private Bitcoin cross-check against the FRED series CBBTCUSD was outside its pre-registered tolerance in version 1 (largest absolute difference 0.0534<!-- cell:v1_01_panel/c06 --> against the limit 0.05<!-- cell:v1_01_panel/c06 -->, in 2015-01<!-- cell:v1_01_panel/c06 --> only), and the Coin Metrics credit and licence wording could not be verified. Both questions concern Bitcoin only and are closed by its removal, not decided on their merits.
- **Where version 1 lives.** Nothing of version 1 was edited or deleted: its protocol, frozen data, notebooks and results stay in `research/phase2/` beside version 2 (`research/phase2/v2/`), and the document as generated from the version 1 results is kept byte for byte in `research/phase2/v1_superseded/VALIDATION.md`. The order of both versions is tested from git history.

## What was pre-registered

Everything in this section was written into a protocol file and hashed before any return was compared with the index. The protocol digest is 6d874e9f76320898c116080927d4e7e375105609b8fc77ebe04d9fe15872b2e4<!-- file:research/phase2/v2/protocol.toml.sha256 -->, the methodology file it ran on has digest 829b56937576071afc713c6fc68f87c470485a2ae78c8269cf56d068f3800f8c<!-- file:methodology/gli-v1.0.toml.sha256 -->, and the frozen return data have digest c9cec5041976cf9fc8764dfe60d959311a31bfe593bff9cac5ee272dde2ddce6<!-- file:research/phase2/v2/inputs/returns_freeze.json -->. The order of the commits is tested from git history.

Terms, in one line each:

- **Family-wise correction.** When many cells are tested some look significant by chance; the correction raises the bar so that the chance of any false finding inside a family stays at that family's alpha.
- **In sample and out of sample.** In sample is the earlier part of the history (prints up to 2018-12<!-- file:research/phase2/v2/protocol.toml -->, purged so that no return window reaches into the later part). Out of sample from 2019 (2019-01<!-- file:research/phase2/v2/protocol.toml --> on) is the later part; nothing was chosen on it.
- **Minimum detectable correlation (MDC).** The smallest true correlation a test would pick up with 80%<!-- file:research/phase2/v2/protocol.toml --> probability. A cell whose MDC is large can only detect a very strong association.
- **Not determined.** Not significant, and the data cannot rule out effects as large as the MDC.
- **Effects at or above X excluded.** Not significant, and the whole 95 percent interval of the correlation lies inside plus or minus X, the MDC.
- **Current vintage.** Every value is the history as published on the download date, not as it stood in real time.

### The design

- **Index series.** The headline score only (every official print; N is reported per cell and never typed here<!-- file:research/phase2/v2/protocol.toml -->).
- **Targets.** Six return series, all from the Kenneth R. French Data Library. French US is a stand-in for the S&P 500, not the S&P 500 (D-03).

French US is a stand-in for the S&P 500, not the S&P 500.
| Target | Source | Stand-in for the S&P 500 | Protocol note |
|---|---|---|---|
| French US (stand-in) | Kenneth R. French Data Library, value-weighted market, US dollars | yes | D-03: no licence-clear S&P 500 source exists; this series stands in for the US equity target and is never called the S&P 500 |
| French Developed | Kenneth R. French Data Library, value-weighted market, US dollars | no | the library page names no data vendor for the regional files |
| French Europe | Kenneth R. French Data Library, value-weighted market, US dollars | no | regional files overlap in membership with Developed; reported separately, never as independent evidence of each other |
| French Japan | Kenneth R. French Data Library, value-weighted market, US dollars | no | regional files overlap in membership with Developed; reported separately, never as independent evidence of each other |
| French Asia Pacific ex Japan | Kenneth R. French Data Library, value-weighted market, US dollars | no | regional files overlap in membership with Developed; reported separately, never as independent evidence of each other |
| French North America | Kenneth R. French Data Library, value-weighted market, US dollars | no | nearly collinear with French US; never presented as independent evidence |

<!-- file:research/phase2/v2/protocol.toml --> <!-- cell:01_panel/c02 -->

- **Predictors.** The level is the "score of official print M<!-- file:research/phase2/v2/protocol.toml -->"; a change is "dK = score(M) - score(M-K), both official prints; missing when M-K precedes the first print<!-- file:research/phase2/v2/protocol.toml -->".
- **Horizons and lags.** Horizons in months: 1, 3, 6, 12<!-- file:research/phase2/v2/protocol.toml -->. Lags in months: 0, 1, 2, 3, 4, 5, 6<!-- file:research/phase2/v2/protocol.toml -->. The target is the forward return, defined in the protocol as the "sum of monthly log returns over the window<!-- file:research/phase2/v2/protocol.toml -->".
- **Families.** The primary family is the only confirmatory one. The two secondary families have their own corrections and cannot justify weaker wording alone (D-16). The companion, as the protocol words it: "the 24 level cells at lag 1 (members of S2) are shown next to P<!-- file:research/phase2/v2/protocol.toml -->".

| Family | Predictors | Lags | Cells | Family alpha | Role |
|---|---|---|---|---|---|
| P | level | 0 | 24 | 0.040 | confirmatory (D-16) |
| S1 | d1, d3, d6 | 0 | 72 | 0.008 | secondary; cannot justify weaker wording alone (D-16) |
| S2 | level, d1, d3, d6 | 1, 2, 3, 4, 5, 6 | 576 | 0.002 | secondary; cannot justify weaker wording alone (D-16) |

<!-- file:research/phase2/v2/protocol.toml -->

- **The test.** In the protocol's words: "null-imposed circular moving-block resampling of the monthly return panel, all six targets with the same block indices, predictor path held fixed (inference.null_r)<!-- file:research/phase2/v2/protocol.toml -->".
- **Adjusted p.** "Westfall-Young step-down max-T within each family (inference.stepdown_maxt); a cell is significant at its family's alpha when its adjusted p is at most that alpha<!-- file:research/phase2/v2/protocol.toml -->".
- **Resampling.** 20000<!-- file:research/phase2/v2/protocol.toml --> resamples, blocks of 6<!-- file:research/phase2/v2/protocol.toml --> months, fixed seed 20261118<!-- file:research/phase2/v2/protocol.toml -->.
- **Intervals.** Hodrick: "Hodrick 1992 1B as implemented in inference.hodrick_1b; 95 percent interval on the long-horizon slope, rescaled to r<!-- file:research/phase2/v2/protocol.toml -->". Newey-West: "OLS with HAC, Bartlett kernel, maxlags max(h, d) where d is 0 for the level and the change length for a change, small-sample correction (inference.newey_west); labelled 'known to over-reject; shown for comparison', next to the design-simulation sizes in design_sims.json (section size)<!-- file:research/phase2/v2/protocol.toml -->".
- **Labels.** "as power_rules.label_cell with the family-level minimum detectable correlation and the Hodrick 1B interval on r: significant at the family level when the adjusted p is at most the family alpha; effects at or above the minimum detectable correlation excluded when the minimum detectable correlation exists and the whole 95 percent interval lies strictly inside plus or minus it; otherwise not determined<!-- file:research/phase2/v2/protocol.toml -->"
- **Splits.** In sample: "purged: prints whose whole window ends on or before is_end<!-- file:research/phase2/v2/protocol.toml -->". Embargo: "prints before oos_start whose window ends after is_end are in neither sample (alignment.split_purged)<!-- file:research/phase2/v2/protocol.toml -->". Out of sample: "prints with reference month oos_start or later whose window ends on or before E<!-- file:research/phase2/v2/protocol.toml -->". Full: "every print whose window ends on or before E<!-- file:research/phase2/v2/protocol.toml -->".
- **Order of work.** "every commit that touches this file touches only this file and its .sha256, is a strict descendant of every commit that touched the version 1 results, and is a strict ancestor of the first commit that adds any path under research/phase2/v2/inputs, research/phase2/v2/notebooks or research/phase2/v2/results; the version 2 freeze manifest is in turn a strict ancestor of the first commit that adds any path under research/phase2/v2/notebooks or research/phase2/v2/results; every commit after this file that changes docs/VALIDATION.md descends from the version 2 freeze; every version 2 results file carries this file's digest and the SHA-256 of the version 2 freeze manifest; the first code cell of every version 2 notebook prints this file's digest<!-- file:research/phase2/v2/protocol.toml -->"

## Data and information set

All values are current vintage: the files as published on the download date. A re-download could differ slightly and would be a new freeze.

- **Download date.** 2026-11-19<!-- cell:01_panel/c02 -->, between 2026-11-19T01:28:06Z<!-- cell:01_panel/c06 --> and 2026-11-19T01:32:29Z<!-- cell:01_panel/c06 -->.
- **Series files.** 6<!-- cell:01_panel/c06 --> files, 154<!-- cell:01_panel/c06 --> months each, from 2013-12<!-- cell:01_panel/c06 -->.
- **End month.** E = the last month present in all six target series at download; no later month is used<!-- cell:01_panel/c06 -->; that month is 2026-09<!-- cell:01_panel/c02 -->.
- **French files.** "R = (Mkt-RF + RF) / 100 from the same file's two columns; monthly log return ln(1 + R); a missing-value sentinel or a gap raises<!-- file:research/phase2/v2/protocol.toml -->".
- **Risk-free check.** "RF of each regional file compared with the US file's RF, descriptive only; each file's own RF is used<!-- file:research/phase2/v2/protocol.toml -->".

French US is a stand-in for the S&P 500, not the S&P 500. North America is nearly collinear with the US and is never independent evidence; the regional files overlap in membership with the Developed file and with one another, so the six targets are not six independent pieces of evidence.

French US is a stand-in for the S&P 500, not the S&P 500.
| Target | Months | First | Last | Mean monthly log return | Standard deviation | Lowest month | Highest month |
|---|---|---|---|---|---|---|---|
| French US (stand-in) | 154 | 2013-12 | 2026-09 | 0.0106 | 0.0432 | -0.1421 | 0.1275 |
| French Developed | 154 | 2013-12 | 2026-09 | 0.0083 | 0.0410 | -0.1468 | 0.1253 |
| French Europe | 154 | 2013-12 | 2026-09 | 0.0056 | 0.0455 | -0.1663 | 0.1538 |
| French Japan | 154 | 2013-12 | 2026-09 | 0.0068 | 0.0393 | -0.1243 | 0.1037 |
| French Asia Pacific ex Japan | 154 | 2013-12 | 2026-09 | 0.0041 | 0.0470 | -0.2102 | 0.1351 |
| French North America | 154 | 2013-12 | 2026-09 | 0.0101 | 0.0432 | -0.1505 | 0.1251 |

<!-- cell:01_panel/c06 --> <!-- file:research/phase2/v2/protocol.toml --> <!-- cell:01_panel/c02 -->

### Information set

A return counts as a target only if it begins after the information in the print was public. The protocol defines the Preliminary date of a print as "the latest publication date over every input and FX series for month M, computed by alignment.preliminary_date through liqindex.modes.published_on on the frozen methodology file; under the frozen rules it equals the 27th of M+1 for every print (checked by a test, never typed as a date)<!-- file:research/phase2/v2/protocol.toml -->".

- The first Preliminary date is 2014-02-27<!-- cell:01_panel/c03 -->.
- The last Preliminary date is 2026-10-27<!-- cell:01_panel/c03 -->.
- Every Preliminary date is the same day of the following month (check `preliminary_dates_all_27th`): yes<!-- cell:01_panel/c03 -->.
- Every Preliminary date comes before the first admissible return month: yes<!-- cell:01_panel/c03 -->.
- First admissible return month: M+2<!-- file:research/phase2/v2/protocol.toml -->. Window: "lag l uses return months M+2+l to M+1+l+h<!-- file:research/phase2/v2/protocol.toml -->".
- Contemporaneous returns: "none: months M and M+1 are never targets in any family<!-- file:research/phase2/v2/protocol.toml -->".
- Companion: "the level at lag 1 (first return month M+3, after the Final date) is reported next to family P<!-- file:research/phase2/v2/protocol.toml -->".

### Samples and cells

Each sample resamples one shared span of return months, long enough for the longest window any family uses; the table shows that span for every family and sample. The descriptive samples belong to family P only.

| Family | Sample | Cells | First return month resampled | Last return month resampled | Return months resampled |
|---|---|---|---|---|---|
| P | In sample, purged | 24 | 2014-03 | 2018-12 | 58 |
| P | Out of sample from 2019 | 24 | 2019-03 | 2026-09 | 91 |
| P | Full sample | 24 | 2014-03 | 2026-09 | 151 |
| P | In sample, not purged | 24 | 2014-03 | 2020-07 | 77 |
| P | Out of sample, excluded range removed | 24 | 2019-03 | 2026-09 | 91 |
| P | Full sample, excluded range removed | 24 | 2014-03 | 2026-09 | 151 |
| P | Prints before the excluded range | 24 | 2014-03 | 2021-09 | 91 |
| P | Prints from the excluded range on | 24 | 2020-05 | 2026-09 | 77 |
| S1 | In sample, purged | 72 | 2014-03 | 2018-12 | 58 |
| S1 | Out of sample from 2019 | 72 | 2019-03 | 2026-09 | 91 |
| S1 | Full sample | 72 | 2014-03 | 2026-09 | 151 |
| S2 | In sample, purged | 576 | 2014-03 | 2018-12 | 58 |
| S2 | Out of sample from 2019 | 576 | 2019-03 | 2026-09 | 91 |
| S2 | Full sample | 576 | 2014-03 | 2026-09 | 151 |

<!-- cell:01_panel/c04 --> <!-- file:research/phase2/v2/protocol.toml -->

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

<!-- cell:01_panel/c05 --> <!-- file:research/phase2/v2/protocol.toml -->

The power statement follows. For each family and sample it gives the range of the minimum detectable correlation (MDC) over the cells, at the family level, which is what the labels use; the last column gives the single-cell figure for comparison. Where no value on the pre-registered grid reached the target probability the table says "not reached" and the cell is labelled not determined.

| Family | Sample | Cells | Family alpha | Family critical value (null standard deviations) | Smallest minimum detectable correlation (family level) | Largest minimum detectable correlation (family level) | Cells where none was reached | Single-cell minimum detectable correlation, range |
|---|---|---|---|---|---|---|---|---|
| P | In sample, purged | 24 | 0.040 | 2.61 | 0.40 | 0.85 | 0 | 0.35 to 0.70 |
| P | Out of sample from 2019 | 24 | 0.040 | 2.53 | 0.30 | 0.90 | 0 | 0.25 to 0.75 |
| P | Full sample | 24 | 0.040 | 2.59 | 0.25 | 0.75 | 0 | 0.20 to 0.65 |
| S1 | In sample, purged | 72 | 0.008 | 3.27 | 0.50 | 0.95 | 6 | 0.35 to 0.70 |
| S1 | Out of sample from 2019 | 72 | 0.008 | 3.37 | 0.40 | 0.90 | 6 | 0.25 to 0.70 |
| S1 | Full sample | 72 | 0.008 | 3.44 | 0.30 | 0.80 | 0 | 0.20 to 0.55 |
| S2 | In sample, purged | 576 | 0.002 | 4.00 | 0.55 | 0.95 | 221 | 0.35 to 0.75 |
| S2 | Out of sample from 2019 | 576 | 0.002 | 4.33 | 0.45 | 0.95 | 180 | 0.25 to 0.80 |
| S2 | Full sample | 576 | 0.002 | 4.29 | 0.35 | 0.95 | 36 | 0.20 to 0.65 |

<!-- file:research/phase2/v2/protocol.toml --> <!-- cell:02_primary/c03 --> <!-- cell:02_primary/c04 --> <!-- cell:02_primary/c05 --> <!-- cell:03_secondary/c04 --> <!-- cell:03_secondary/c03 --> <!-- cell:03_secondary/c05 --> <!-- cell:03_secondary/c06 --> <!-- cell:03_secondary/c07 -->

What follows from it. In the primary family the MDC reaches 0.85<!-- cell:02_primary/c03 --> in sample and 0.90<!-- cell:02_primary/c04 --> out of sample at its largest, so for those cells only a very strong association could have been detected. In family S2, 221<!-- cell:03_secondary/c05 --> of 576<!-- cell:03_secondary/c05 --> cells in sample reached no MDC on the grid at all. This is a statement about the data and the test, not about the index.

## Primary family

Family P is the index level at lag 0 (the first admissible return month) against six targets at four horizons. French US is a stand-in for the S&P 500, not the S&P 500. Each table below shows, for one sample, every cell: its N, the correlation r, the slope, two 95 percent intervals on r, the raw resampling p, the p adjusted by the step-down max-T rule, the pre-registered label and the family-level minimum detectable correlation. The Newey-West interval is known to over-reject and is shown for comparison only; the decision statistic is the adjusted p.

The numbers in short, all counted from the tables that follow:

| Family P | In sample, purged | Out of sample from 2019 | Full sample |
|---|---|---|---|
| Cells | 24 | 24 | 24 <!-- cell:02_primary/c03 --> <!-- cell:02_primary/c04 --> <!-- cell:02_primary/c05 --> |
| Prints per cell, fewest | 47 | 80 | 140 <!-- cell:02_primary/c03 --> <!-- cell:02_primary/c04 --> <!-- cell:02_primary/c05 --> |
| Prints per cell, most | 58 | 91 | 151 <!-- cell:02_primary/c03 --> <!-- cell:02_primary/c04 --> <!-- cell:02_primary/c05 --> |
| Family alpha | 0.040 | 0.040 | 0.040 <!-- cell:02_primary/c03 --> <!-- cell:02_primary/c04 --> <!-- cell:02_primary/c05 --> |
| Family critical value (null standard deviations) | 2.61 | 2.53 | 2.59 <!-- cell:02_primary/c03 --> <!-- cell:02_primary/c04 --> <!-- cell:02_primary/c05 --> |
| Cells significant at the family level | 0 | 0 | 0 <!-- cell:02_primary/c03 --> <!-- cell:02_primary/c04 --> <!-- cell:02_primary/c05 --> |
| Cells labelled "effects at or above X excluded" | 19 | 14 | 13 <!-- cell:02_primary/c03 --> <!-- cell:02_primary/c04 --> <!-- cell:02_primary/c05 --> |
| Cells labelled "not determined" | 5 | 10 | 11 <!-- cell:02_primary/c03 --> <!-- cell:02_primary/c04 --> <!-- cell:02_primary/c05 --> |
| Smallest adjusted p | 0.827 | 0.493 | 0.283 <!-- cell:02_primary/c03 --> <!-- cell:02_primary/c04 --> <!-- cell:02_primary/c05 --> |
| Smallest minimum detectable correlation | 0.40 | 0.30 | 0.25 <!-- cell:02_primary/c03 --> <!-- cell:02_primary/c04 --> <!-- cell:02_primary/c05 --> |
| Largest minimum detectable correlation | 0.85 | 0.90 | 0.75 <!-- cell:02_primary/c03 --> <!-- cell:02_primary/c04 --> <!-- cell:02_primary/c05 --> |
| Lowest observed r | -0.239 | -0.357 | -0.192 <!-- cell:02_primary/c03 --> <!-- cell:02_primary/c04 --> <!-- cell:02_primary/c05 --> |
| Highest observed r | 0.283 | 0.264 | 0.217 <!-- cell:02_primary/c03 --> <!-- cell:02_primary/c04 --> <!-- cell:02_primary/c05 --> |

### In sample, purged

French US is a stand-in for the S&P 500, not the S&P 500.
| Target | Horizon (months) | Prints (N) | r | Slope per +10 index points | Hodrick 95% interval on r | Newey-West 95% interval on r (known to over-reject, shown for comparison) | Raw resampling p | Adjusted p (step-down max-T) | Label | Minimum detectable correlation (family level) |
|---|---|---|---|---|---|---|---|---|---|---|
| French US (stand-in) | 1 | 58 | 0.115 | 0.0019 | -0.119 to 0.350 | -0.092 to 0.322 | 0.3183 | 0.9244 | effects at or above 0.40 excluded | 0.40 |
| French US (stand-in) | 3 | 56 | 0.157 | 0.0040 | -0.258 to 0.572 | -0.116 to 0.430 | 0.4475 | 0.9715 | effects at or above 0.65 excluded | 0.65 |
| French US (stand-in) | 6 | 53 | 0.283 | 0.0081 | -0.347 to 0.913 | -0.053 to 0.619 | 0.3092 | 0.9066 | not determined (MDC 0.80) | 0.80 |
| French US (stand-in) | 12 | 47 | 0.193 | 0.0082 | -0.582 to 0.969 | -0.241 to 0.627 | 0.5609 | 0.9849 | not determined (MDC 0.85) | 0.85 |
| French Developed | 1 | 58 | 0.109 | 0.0017 | -0.110 to 0.328 | -0.088 to 0.306 | 0.3947 | 0.9527 | effects at or above 0.45 excluded | 0.45 |
| French Developed | 3 | 56 | 0.093 | 0.0024 | -0.287 to 0.473 | -0.216 to 0.402 | 0.6713 | 0.9976 | effects at or above 0.65 excluded | 0.65 |
| French Developed | 6 | 53 | 0.039 | 0.0013 | -0.466 to 0.544 | -0.357 to 0.436 | 0.8935 | 0.9995 | effects at or above 0.80 excluded | 0.80 |
| French Developed | 12 | 47 | 0.055 | 0.0026 | -0.603 to 0.713 | -0.369 to 0.479 | 0.8773 | 0.9995 | effects at or above 0.85 excluded | 0.85 |
| French Europe | 1 | 58 | 0.031 | 0.0006 | -0.178 to 0.241 | -0.173 to 0.236 | 0.8190 | 0.9995 | effects at or above 0.45 excluded | 0.45 |
| French Europe | 3 | 56 | -0.070 | -0.0021 | -0.438 to 0.298 | -0.433 to 0.293 | 0.7631 | 0.9995 | effects at or above 0.70 excluded | 0.70 |
| French Europe | 6 | 53 | -0.239 | -0.0108 | -0.687 to 0.209 | -0.635 to 0.157 | 0.4088 | 0.9527 | effects at or above 0.80 excluded | 0.80 |
| French Europe | 12 | 47 | -0.104 | -0.0067 | -0.639 to 0.430 | -0.516 to 0.308 | 0.7660 | 0.9995 | effects at or above 0.85 excluded | 0.85 |
| French Japan | 1 | 58 | 0.135 | 0.0024 | -0.112 to 0.382 | -0.118 to 0.388 | 0.3098 | 0.9138 | effects at or above 0.45 excluded | 0.45 |
| French Japan | 3 | 56 | 0.143 | 0.0043 | -0.270 to 0.557 | -0.198 to 0.485 | 0.5160 | 0.9805 | effects at or above 0.65 excluded | 0.65 |
| French Japan | 6 | 53 | 0.025 | 0.0010 | -0.469 to 0.519 | -0.384 to 0.434 | 0.9353 | 0.9995 | effects at or above 0.80 excluded | 0.80 |
| French Japan | 12 | 47 | 0.122 | 0.0056 | -0.661 to 0.905 | -0.211 to 0.455 | 0.7284 | 0.9986 | not determined (MDC 0.85) | 0.85 |
| French Asia Pacific ex Japan | 1 | 58 | 0.153 | 0.0031 | -0.041 to 0.347 | -0.012 to 0.319 | 0.2261 | 0.8273 | effects at or above 0.45 excluded | 0.45 |
| French Asia Pacific ex Japan | 3 | 56 | 0.159 | 0.0055 | -0.227 to 0.546 | -0.133 to 0.452 | 0.4630 | 0.9715 | effects at or above 0.65 excluded | 0.65 |
| French Asia Pacific ex Japan | 6 | 53 | 0.088 | 0.0041 | -0.498 to 0.673 | -0.339 to 0.514 | 0.7661 | 0.9995 | effects at or above 0.80 excluded | 0.80 |
| French Asia Pacific ex Japan | 12 | 47 | 0.043 | 0.0029 | -0.650 to 0.735 | -0.355 to 0.440 | 0.9005 | 0.9995 | effects at or above 0.85 excluded | 0.85 |
| French North America | 1 | 58 | 0.126 | 0.0021 | -0.109 to 0.362 | -0.076 to 0.329 | 0.2730 | 0.8916 | effects at or above 0.40 excluded | 0.40 |
| French North America | 3 | 56 | 0.167 | 0.0043 | -0.250 to 0.584 | -0.105 to 0.439 | 0.4174 | 0.9608 | effects at or above 0.65 excluded | 0.65 |
| French North America | 6 | 53 | 0.262 | 0.0076 | -0.357 to 0.882 | -0.084 to 0.609 | 0.3487 | 0.9244 | not determined (MDC 0.80) | 0.80 |
| French North America | 12 | 47 | 0.170 | 0.0074 | -0.585 to 0.925 | -0.261 to 0.601 | 0.6102 | 0.9925 | not determined (MDC 0.85) | 0.85 |

<!-- file:research/phase2/v2/protocol.toml --> <!-- cell:02_primary/c03 --> <!-- cell:01_panel/c02 -->

### Out of sample from 2019

French US is a stand-in for the S&P 500, not the S&P 500.
| Target | Horizon (months) | Prints (N) | r | Slope per +10 index points | Hodrick 95% interval on r | Newey-West 95% interval on r (known to over-reject, shown for comparison) | Raw resampling p | Adjusted p (step-down max-T) | Label | Minimum detectable correlation (family level) |
|---|---|---|---|---|---|---|---|---|---|---|
| French US (stand-in) | 1 | 91 | 0.125 | 0.0018 | -0.063 to 0.313 | -0.035 to 0.285 | 0.1555 | 0.5219 | not determined (MDC 0.30) | 0.30 |
| French US (stand-in) | 3 | 89 | 0.190 | 0.0040 | -0.183 to 0.563 | -0.020 to 0.401 | 0.2594 | 0.7054 | not determined (MDC 0.55) | 0.55 |
| French US (stand-in) | 6 | 86 | 0.114 | 0.0032 | -0.419 to 0.646 | -0.272 to 0.500 | 0.6504 | 0.9835 | effects at or above 0.70 excluded | 0.70 |
| French US (stand-in) | 12 | 80 | -0.147 | -0.0059 | -0.845 to 0.551 | -0.741 to 0.447 | 0.6981 | 0.9835 | effects at or above 0.90 excluded | 0.90 |
| French Developed | 1 | 91 | 0.121 | 0.0016 | -0.071 to 0.312 | -0.048 to 0.289 | 0.1785 | 0.5667 | not determined (MDC 0.30) | 0.30 |
| French Developed | 3 | 89 | 0.186 | 0.0037 | -0.189 to 0.561 | -0.047 to 0.419 | 0.2795 | 0.7266 | not determined (MDC 0.55) | 0.55 |
| French Developed | 6 | 86 | 0.128 | 0.0035 | -0.406 to 0.661 | -0.285 to 0.540 | 0.6186 | 0.9723 | effects at or above 0.70 excluded | 0.70 |
| French Developed | 12 | 80 | -0.111 | -0.0043 | -0.793 to 0.571 | -0.740 to 0.517 | 0.7718 | 0.9912 | effects at or above 0.90 excluded | 0.90 |
| French Europe | 1 | 91 | 0.100 | 0.0015 | -0.103 to 0.303 | -0.092 to 0.293 | 0.3045 | 0.7594 | effects at or above 0.35 excluded | 0.35 |
| French Europe | 3 | 89 | 0.149 | 0.0036 | -0.219 to 0.517 | -0.113 to 0.410 | 0.4003 | 0.8409 | effects at or above 0.55 excluded | 0.55 |
| French Europe | 6 | 86 | 0.113 | 0.0037 | -0.420 to 0.646 | -0.315 to 0.541 | 0.6688 | 0.9835 | effects at or above 0.75 excluded | 0.75 |
| French Europe | 12 | 80 | -0.055 | -0.0024 | -0.745 to 0.634 | -0.719 to 0.608 | 0.8868 | 0.9922 | effects at or above 0.90 excluded | 0.90 |
| French Japan | 1 | 91 | 0.038 | 0.0005 | -0.150 to 0.225 | -0.143 to 0.218 | 0.7048 | 0.9876 | effects at or above 0.35 excluded | 0.35 |
| French Japan | 3 | 89 | 0.028 | 0.0006 | -0.312 to 0.369 | -0.250 to 0.306 | 0.8798 | 0.9922 | effects at or above 0.55 excluded | 0.55 |
| French Japan | 6 | 86 | -0.073 | -0.0020 | -0.529 to 0.383 | -0.491 to 0.345 | 0.7875 | 0.9922 | effects at or above 0.75 excluded | 0.75 |
| French Japan | 12 | 80 | -0.357 | -0.0141 | -0.924 to 0.211 | -0.912 to 0.199 | 0.3490 | 0.7594 | not determined (MDC 0.90) | 0.90 |
| French Asia Pacific ex Japan | 1 | 91 | 0.124 | 0.0018 | -0.068 to 0.315 | -0.059 to 0.306 | 0.1710 | 0.5586 | not determined (MDC 0.30) | 0.30 |
| French Asia Pacific ex Japan | 3 | 89 | 0.214 | 0.0050 | -0.146 to 0.574 | -0.059 to 0.487 | 0.2019 | 0.6041 | not determined (MDC 0.55) | 0.55 |
| French Asia Pacific ex Japan | 6 | 86 | 0.264 | 0.0080 | -0.280 to 0.808 | -0.181 to 0.709 | 0.2873 | 0.7266 | not determined (MDC 0.70) | 0.70 |
| French Asia Pacific ex Japan | 12 | 80 | 0.089 | 0.0037 | -0.607 to 0.785 | -0.484 to 0.662 | 0.8142 | 0.9922 | effects at or above 0.90 excluded | 0.90 |
| French North America | 1 | 91 | 0.127 | 0.0018 | -0.061 to 0.315 | -0.033 to 0.287 | 0.1430 | 0.4928 | not determined (MDC 0.30) | 0.30 |
| French North America | 3 | 89 | 0.200 | 0.0042 | -0.176 to 0.576 | -0.011 to 0.411 | 0.2316 | 0.6563 | not determined (MDC 0.55) | 0.55 |
| French North America | 6 | 86 | 0.141 | 0.0039 | -0.401 to 0.683 | -0.245 to 0.527 | 0.5719 | 0.9552 | effects at or above 0.70 excluded | 0.70 |
| French North America | 12 | 80 | -0.106 | -0.0042 | -0.817 to 0.605 | -0.706 to 0.494 | 0.7786 | 0.9922 | effects at or above 0.90 excluded | 0.90 |

<!-- file:research/phase2/v2/protocol.toml --> <!-- cell:02_primary/c04 --> <!-- cell:01_panel/c02 -->

### Full sample

French US is a stand-in for the S&P 500, not the S&P 500.
| Target | Horizon (months) | Prints (N) | r | Slope per +10 index points | Hodrick 95% interval on r | Newey-West 95% interval on r (known to over-reject, shown for comparison) | Raw resampling p | Adjusted p (step-down max-T) | Label | Minimum detectable correlation (family level) |
|---|---|---|---|---|---|---|---|---|---|---|
| French US (stand-in) | 1 | 151 | 0.116 | 0.0016 | -0.041 to 0.273 | -0.017 to 0.249 | 0.0801 | 0.3261 | not determined (MDC 0.25) | 0.25 |
| French US (stand-in) | 3 | 149 | 0.181 | 0.0038 | -0.128 to 0.491 | -0.004 to 0.366 | 0.1490 | 0.4924 | not determined (MDC 0.45) | 0.45 |
| French US (stand-in) | 6 | 146 | 0.166 | 0.0046 | -0.297 to 0.629 | -0.181 to 0.513 | 0.3691 | 0.8195 | not determined (MDC 0.60) | 0.60 |
| French US (stand-in) | 12 | 140 | -0.049 | -0.0019 | -0.651 to 0.553 | -0.588 to 0.491 | 0.8542 | 0.9930 | effects at or above 0.75 excluded | 0.75 |
| French Developed | 1 | 151 | 0.116 | 0.0016 | -0.043 to 0.276 | -0.023 to 0.256 | 0.0950 | 0.3572 | not determined (MDC 0.25) | 0.25 |
| French Developed | 3 | 149 | 0.173 | 0.0036 | -0.133 to 0.478 | -0.031 to 0.376 | 0.1824 | 0.5542 | not determined (MDC 0.45) | 0.45 |
| French Developed | 6 | 146 | 0.149 | 0.0042 | -0.296 to 0.594 | -0.222 to 0.520 | 0.4329 | 0.8637 | effects at or above 0.60 excluded | 0.60 |
| French Developed | 12 | 140 | -0.021 | -0.0008 | -0.581 to 0.539 | -0.560 to 0.518 | 0.9358 | 0.9992 | effects at or above 0.75 excluded | 0.75 |
| French Europe | 1 | 151 | 0.090 | 0.0013 | -0.078 to 0.257 | -0.067 to 0.247 | 0.2483 | 0.6672 | effects at or above 0.30 excluded | 0.30 |
| French Europe | 3 | 149 | 0.116 | 0.0029 | -0.181 to 0.413 | -0.111 to 0.343 | 0.4024 | 0.8461 | effects at or above 0.45 excluded | 0.45 |
| French Europe | 6 | 146 | 0.080 | 0.0028 | -0.344 to 0.504 | -0.305 to 0.466 | 0.6862 | 0.9774 | effects at or above 0.60 excluded | 0.60 |
| French Europe | 12 | 140 | -0.006 | -0.0003 | -0.541 to 0.529 | -0.540 to 0.527 | 0.9831 | 0.9999 | effects at or above 0.75 excluded | 0.75 |
| French Japan | 1 | 151 | 0.060 | 0.0008 | -0.093 to 0.213 | -0.085 to 0.205 | 0.4191 | 0.8637 | effects at or above 0.30 excluded | 0.30 |
| French Japan | 3 | 149 | 0.067 | 0.0014 | -0.206 to 0.341 | -0.161 to 0.296 | 0.6187 | 0.9645 | effects at or above 0.45 excluded | 0.45 |
| French Japan | 6 | 146 | 0.000 | 0.0000 | -0.376 to 0.376 | -0.367 to 0.368 | 0.9996 | 0.9999 | effects at or above 0.60 excluded | 0.60 |
| French Japan | 12 | 140 | -0.192 | -0.0079 | -0.666 to 0.282 | -0.691 to 0.307 | 0.4761 | 0.8679 | effects at or above 0.75 excluded | 0.75 |
| French Asia Pacific ex Japan | 1 | 151 | 0.121 | 0.0019 | -0.032 to 0.275 | -0.023 to 0.266 | 0.0911 | 0.3474 | not determined (MDC 0.25) | 0.25 |
| French Asia Pacific ex Japan | 3 | 149 | 0.184 | 0.0046 | -0.095 to 0.463 | -0.038 to 0.406 | 0.1545 | 0.4931 | not determined (MDC 0.45) | 0.45 |
| French Asia Pacific ex Japan | 6 | 146 | 0.217 | 0.0071 | -0.203 to 0.637 | -0.151 to 0.585 | 0.2514 | 0.6672 | not determined (MDC 0.60) | 0.60 |
| French Asia Pacific ex Japan | 12 | 140 | 0.106 | 0.0047 | -0.421 to 0.633 | -0.340 to 0.552 | 0.6963 | 0.9774 | effects at or above 0.75 excluded | 0.75 |
| French North America | 1 | 151 | 0.121 | 0.0017 | -0.036 to 0.278 | -0.012 to 0.254 | 0.0672 | 0.2829 | not determined (MDC 0.25) | 0.25 |
| French North America | 3 | 149 | 0.193 | 0.0041 | -0.118 to 0.504 | 0.008 to 0.378 | 0.1241 | 0.4283 | not determined (MDC 0.45) | 0.45 |
| French North America | 6 | 146 | 0.189 | 0.0052 | -0.277 to 0.655 | -0.156 to 0.534 | 0.3075 | 0.7366 | not determined (MDC 0.60) | 0.60 |
| French North America | 12 | 140 | -0.012 | -0.0005 | -0.615 to 0.591 | -0.547 to 0.523 | 0.9641 | 0.9999 | effects at or above 0.75 excluded | 0.75 |

<!-- file:research/phase2/v2/protocol.toml --> <!-- cell:02_primary/c05 --> <!-- cell:01_panel/c02 -->

### The lag 1 companion

The 24<!-- cell:03_secondary/c08 --> level cells at lag 1 (first return month after the Final date) are the companion pre-registered next to family P. They are members of family S2 and keep their S2-adjusted values; nothing was recomputed for them. They show what stays legitimate if the Final value, rather than the Preliminary value, is the predictor.

French US is a stand-in for the S&P 500, not the S&P 500.
| Target | Horizon (months) | In sample, purged: N | r | Adjusted p (S2) | Label | Out of sample from 2019: N | r | Adjusted p (S2) | Label | Full sample: N | r | Adjusted p (S2) | Label |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| French US (stand-in) | 1 | 57 | 0.129 | 1.0000 | effects at or above 0.55 excluded | 90 | 0.097 | 0.9988 | effects at or above 0.45 excluded | 150 | 0.095 | 0.9791 | effects at or above 0.35 excluded |
| French US (stand-in) | 3 | 55 | 0.206 | 1.0000 | effects at or above 0.90 excluded | 88 | 0.105 | 1.0000 | effects at or above 0.80 excluded | 148 | 0.129 | 0.9985 | effects at or above 0.60 excluded |
| French US (stand-in) | 6 | 52 | 0.319 | 0.9999 | not determined (MDC not reached) | 85 | 0.034 | 1.0000 | not determined (MDC not reached) | 145 | 0.108 | 1.0000 | effects at or above 0.85 excluded |
| French US (stand-in) | 12 | 46 | 0.157 | 1.0000 | not determined (MDC not reached) | 79 | -0.259 | 1.0000 | not determined (MDC not reached) | 139 | -0.142 | 1.0000 | not determined (MDC not reached) |
| French Developed | 1 | 57 | 0.091 | 1.0000 | effects at or above 0.60 excluded | 90 | 0.095 | 0.9991 | effects at or above 0.45 excluded | 150 | 0.092 | 0.9888 | effects at or above 0.40 excluded |
| French Developed | 3 | 55 | 0.077 | 1.0000 | effects at or above 0.90 excluded | 88 | 0.116 | 1.0000 | effects at or above 0.80 excluded | 148 | 0.120 | 0.9994 | effects at or above 0.65 excluded |
| French Developed | 6 | 52 | 0.051 | 1.0000 | not determined (MDC not reached) | 85 | 0.057 | 1.0000 | not determined (MDC not reached) | 145 | 0.098 | 1.0000 | effects at or above 0.85 excluded |
| French Developed | 12 | 46 | 0.030 | 1.0000 | not determined (MDC not reached) | 79 | -0.220 | 1.0000 | not determined (MDC not reached) | 139 | -0.109 | 1.0000 | not determined (MDC not reached) |
| French Europe | 1 | 57 | -0.014 | 1.0000 | effects at or above 0.60 excluded | 90 | 0.081 | 0.9998 | effects at or above 0.50 excluded | 150 | 0.065 | 0.9997 | effects at or above 0.40 excluded |
| French Europe | 3 | 55 | -0.139 | 1.0000 | effects at or above 0.90 excluded | 88 | 0.105 | 1.0000 | effects at or above 0.80 excluded | 148 | 0.072 | 1.0000 | effects at or above 0.65 excluded |
| French Europe | 6 | 52 | -0.221 | 1.0000 | not determined (MDC not reached) | 85 | 0.063 | 1.0000 | not determined (MDC not reached) | 145 | 0.047 | 1.0000 | effects at or above 0.85 excluded |
| French Europe | 12 | 46 | -0.095 | 1.0000 | not determined (MDC not reached) | 79 | -0.146 | 1.0000 | not determined (MDC not reached) | 139 | -0.074 | 1.0000 | not determined (MDC not reached) |
| French Japan | 1 | 57 | 0.105 | 1.0000 | effects at or above 0.60 excluded | 90 | -0.000 | 1.0000 | effects at or above 0.50 excluded | 150 | 0.025 | 1.0000 | effects at or above 0.40 excluded |
| French Japan | 3 | 55 | 0.089 | 1.0000 | effects at or above 0.90 excluded | 88 | -0.010 | 1.0000 | effects at or above 0.85 excluded | 148 | 0.032 | 1.0000 | effects at or above 0.65 excluded |
| French Japan | 6 | 52 | 0.018 | 1.0000 | not determined (MDC not reached) | 85 | -0.142 | 1.0000 | not determined (MDC not reached) | 145 | -0.049 | 1.0000 | effects at or above 0.85 excluded |
| French Japan | 12 | 46 | 0.126 | 1.0000 | not determined (MDC not reached) | 79 | -0.444 | 0.9930 | not determined (MDC not reached) | 139 | -0.262 | 0.9985 | not determined (MDC not reached) |
| French Asia Pacific ex Japan | 1 | 57 | 0.077 | 1.0000 | effects at or above 0.60 excluded | 90 | 0.133 | 0.9754 | effects at or above 0.45 excluded | 150 | 0.111 | 0.9612 | effects at or above 0.40 excluded |
| French Asia Pacific ex Japan | 3 | 55 | 0.094 | 1.0000 | effects at or above 0.90 excluded | 88 | 0.191 | 0.9976 | effects at or above 0.80 excluded | 148 | 0.156 | 0.9942 | effects at or above 0.65 excluded |
| French Asia Pacific ex Japan | 6 | 52 | 0.042 | 1.0000 | not determined (MDC not reached) | 85 | 0.222 | 0.9995 | not determined (MDC not reached) | 145 | 0.181 | 0.9989 | effects at or above 0.85 excluded |
| French Asia Pacific ex Japan | 12 | 46 | -0.056 | 1.0000 | not determined (MDC not reached) | 79 | -0.011 | 1.0000 | not determined (MDC not reached) | 139 | 0.017 | 1.0000 | not determined (MDC not reached) |
| French North America | 1 | 57 | 0.136 | 1.0000 | effects at or above 0.55 excluded | 90 | 0.101 | 0.9972 | effects at or above 0.45 excluded | 150 | 0.102 | 0.9651 | effects at or above 0.35 excluded |
| French North America | 3 | 55 | 0.202 | 1.0000 | effects at or above 0.90 excluded | 88 | 0.120 | 1.0000 | effects at or above 0.80 excluded | 148 | 0.143 | 0.9964 | effects at or above 0.60 excluded |
| French North America | 6 | 52 | 0.281 | 1.0000 | not determined (MDC not reached) | 85 | 0.066 | 1.0000 | not determined (MDC not reached) | 145 | 0.133 | 0.9999 | effects at or above 0.85 excluded |
| French North America | 12 | 46 | 0.127 | 1.0000 | not determined (MDC not reached) | 79 | -0.218 | 1.0000 | not determined (MDC not reached) | 139 | -0.106 | 1.0000 | not determined (MDC not reached) |

<!-- file:research/phase2/v2/protocol.toml --> <!-- cell:03_secondary/c08 --> <!-- cell:03_secondary/c05 --> <!-- cell:03_secondary/c06 --> <!-- cell:03_secondary/c07 --> <!-- cell:01_panel/c02 -->

## Evidence bar verdict

**Evidence bar: not met<!-- cell:02_primary/c08 -->** (family P<!-- file:research/phase2/v2/protocol.toml -->; in-sample survivors: 0<!-- cell:02_primary/c08 -->; threshold for an out-of-sample pass: not defined<!-- cell:02_primary/c08 -->).

The pre-registered rule: Survivors are the cells of family P whose in-sample purged step-down max-T adjusted p is at most the family alpha. A survivor passes when its out-of-sample r keeps the in-sample sign and its one-sided out-of-sample resampling p (in the in-sample sign direction, resampling out-of-sample months only) is at most oos_alpha divided by the number of survivors. This is Bonferroni over the survivors, that is the first Holm step applied to every survivor, the conservative reading of Holm, exactly as power_rules.evidence_bar computes it. The bar is met when at least one survivor passes.<!-- file:research/phase2/v2/protocol.toml -->

| In-sample survivor (cell id) | Target | Keeps its in-sample sign out of sample | Out-of-sample one-sided resampling p | Passes (p at most the threshold) |
|---|---|---|---|---|
| none: no cell of family P was significant at the family level in sample | - | - | - | - |

<!-- cell:02_primary/c08 --> <!-- file:research/phase2/v2/protocol.toml -->

- The family alpha used for the survivors: 0.040<!-- cell:02_primary/c02 -->.
- Evidence bar met, as recorded by the notebook: no<!-- cell:02_primary/c08 -->.
- Cells that passed the out-of-sample step: 0<!-- cell:02_primary/c08 -->.

No cell of family P was significant at the family level in sample, so there are no survivors to take to the out-of-sample test and the threshold is not defined. That is a consequence of the rule, not a choice made here. The protocol adds: "S1 and S2 survivors are reported and cannot justify weaker wording alone (D-16)<!-- file:research/phase2/v2/protocol.toml -->" and "sub-samples, sensitivities and the lag 1 companion are reported next to the verdict and cannot create a pass<!-- file:research/phase2/v2/protocol.toml -->".

## Secondary families

Family S1 is the three index changes at lag 0; family S2 is every predictor at lags 1 to 6. Each has its own family alpha and critical value. They are secondary: a result in them alone cannot justify weaker wording (D-16), and none was passed to the evidence bar.

Cells by label, for all three families and the three samples:

| Family | Sample | Cells | Significant at the family level | Effects at or above the minimum detectable correlation excluded | Not determined |
|---|---|---|---|---|---|
| P | In sample, purged | 24 | 0 | 19 | 5 |
| P | Out of sample from 2019 | 24 | 0 | 14 | 10 |
| P | Full sample | 24 | 0 | 13 | 11 |
| S1 | In sample, purged | 72 | 0 | 66 | 6 |
| S1 | Out of sample from 2019 | 72 | 0 | 21 | 51 |
| S1 | Full sample | 72 | 0 | 34 | 38 |
| S2 | In sample, purged | 576 | 0 | 350 | 226 |
| S2 | Out of sample from 2019 | 576 | 0 | 348 | 228 |
| S2 | Full sample | 576 | 0 | 456 | 120 |

<!-- file:research/phase2/v2/protocol.toml --> <!-- cell:02_primary/c03 --> <!-- cell:02_primary/c04 --> <!-- cell:02_primary/c05 --> <!-- cell:03_secondary/c04 --> <!-- cell:03_secondary/c03 --> <!-- cell:03_secondary/c05 --> <!-- cell:03_secondary/c06 --> <!-- cell:03_secondary/c07 -->

The survivors the notebook recorded, per family and sample:

| Survivors recorded | In sample, purged | Out of sample from 2019 | Full sample |
|---|---|---|---|
| Family S1 | 0 | 0 | 0 <!-- cell:03_secondary/c08 --> |
| Family S2 | 0 | 0 | 0 <!-- cell:03_secondary/c08 --> |

### Family S1

| Family S1 | In sample, purged | Out of sample from 2019 | Full sample |
|---|---|---|---|
| Cells | 72 | 72 | 72 <!-- cell:03_secondary/c04 --> <!-- cell:03_secondary/c03 --> |
| Family alpha | 0.008 | 0.008 | 0.008 <!-- cell:03_secondary/c04 --> <!-- cell:03_secondary/c03 --> |
| Family critical value (null standard deviations) | 3.27 | 3.37 | 3.44 <!-- cell:03_secondary/c04 --> <!-- cell:03_secondary/c03 --> |
| Cells significant at the family level | 0 | 0 | 0 <!-- cell:03_secondary/c04 --> <!-- cell:03_secondary/c03 --> |
| Cells labelled "effects at or above X excluded" | 66 | 21 | 34 <!-- cell:03_secondary/c04 --> <!-- cell:03_secondary/c03 --> |
| Cells labelled "not determined" | 6 | 51 | 38 <!-- cell:03_secondary/c04 --> <!-- cell:03_secondary/c03 --> |
| Smallest adjusted p | 0.893 | 0.106 | 0.062 <!-- cell:03_secondary/c04 --> <!-- cell:03_secondary/c03 --> |
| Largest minimum detectable correlation | 0.95 | 0.90 | 0.80 <!-- cell:03_secondary/c04 --> <!-- cell:03_secondary/c03 --> |

French US is a stand-in for the S&P 500, not the S&P 500.
| Sample | Cells | Family alpha | Family critical value | Cells significant at the family level | Smallest adjusted p | Cell with the smallest adjusted p | Cells with raw p at most 0.05 (before correction; orientation only) |
|---|---|---|---|---|---|---|---|
| In sample, purged | 72 | 0.008 | 3.27 | 0 | 0.8926 | French Asia Pacific ex Japan, 12-month, lag 0, d6 | 0 |
| Out of sample from 2019 | 72 | 0.008 | 3.37 | 0 | 0.1060 | French US (stand-in), 3-month, lag 0, d3 | 30 |
| Full sample | 72 | 0.008 | 3.44 | 0 | 0.0617 | French North America, 12-month, lag 0, d1 | 29 |

<!-- file:research/phase2/v2/protocol.toml --> <!-- cell:03_secondary/c04 --> <!-- cell:03_secondary/c03 --> <!-- cell:01_panel/c02 -->

### Family S2

| Family S2 | In sample, purged | Out of sample from 2019 | Full sample |
|---|---|---|---|
| Cells | 576 | 576 | 576 <!-- cell:03_secondary/c05 --> <!-- cell:03_secondary/c06 --> <!-- cell:03_secondary/c07 --> |
| Family alpha | 0.002 | 0.002 | 0.002 <!-- cell:03_secondary/c05 --> <!-- cell:03_secondary/c06 --> <!-- cell:03_secondary/c07 --> |
| Family critical value (null standard deviations) | 4.00 | 4.33 | 4.29 <!-- cell:03_secondary/c05 --> <!-- cell:03_secondary/c06 --> <!-- cell:03_secondary/c07 --> |
| Cells significant at the family level | 0 | 0 | 0 <!-- cell:03_secondary/c05 --> <!-- cell:03_secondary/c06 --> <!-- cell:03_secondary/c07 --> |
| Cells labelled "effects at or above X excluded" | 350 | 348 | 456 <!-- cell:03_secondary/c05 --> <!-- cell:03_secondary/c06 --> <!-- cell:03_secondary/c07 --> |
| Cells labelled "not determined" | 226 | 228 | 120 <!-- cell:03_secondary/c05 --> <!-- cell:03_secondary/c06 --> <!-- cell:03_secondary/c07 --> |
| Smallest adjusted p | 0.548 | 0.319 | 0.160 <!-- cell:03_secondary/c05 --> <!-- cell:03_secondary/c06 --> <!-- cell:03_secondary/c07 --> |
| Largest minimum detectable correlation | 0.95 | 0.95 | 0.95 <!-- cell:03_secondary/c05 --> <!-- cell:03_secondary/c06 --> <!-- cell:03_secondary/c07 --> |

French US is a stand-in for the S&P 500, not the S&P 500.
| Sample | Cells | Family alpha | Family critical value | Cells significant at the family level | Smallest adjusted p | Cell with the smallest adjusted p | Cells with raw p at most 0.05 (before correction; orientation only) |
|---|---|---|---|---|---|---|---|
| In sample, purged | 576 | 0.002 | 4.00 | 0 | 0.5478 | French US (stand-in), 12-month, lag 6, d1 | 15 |
| Out of sample from 2019 | 576 | 0.002 | 4.33 | 0 | 0.3185 | French US (stand-in), 3-month, lag 1, d1 | 67 |
| Full sample | 576 | 0.002 | 4.29 | 0 | 0.1601 | French Asia Pacific ex Japan, 6-month, lag 6, d1 | 174 |

<!-- file:research/phase2/v2/protocol.toml --> <!-- cell:03_secondary/c05 --> <!-- cell:03_secondary/c06 --> <!-- cell:03_secondary/c07 --> <!-- cell:01_panel/c02 -->

The same family by lag, so that every lag is visible:

| Lag (months) | Sample | Cells | Significant at the family level | Effects at or above the minimum detectable correlation excluded | Not determined | Smallest adjusted p |
|---|---|---|---|---|---|---|
| 1 | In sample, purged | 96 | 0 | 60 | 36 | 0.9919 |
| 1 | Out of sample from 2019 | 96 | 0 | 46 | 50 | 0.3185 |
| 1 | Full sample | 96 | 0 | 70 | 26 | 0.2537 |
| 2 | In sample, purged | 96 | 0 | 60 | 36 | 0.9893 |
| 2 | Out of sample from 2019 | 96 | 0 | 59 | 37 | 0.7526 |
| 2 | Full sample | 96 | 0 | 75 | 21 | 0.3614 |
| 3 | In sample, purged | 96 | 0 | 59 | 37 | 0.9822 |
| 3 | Out of sample from 2019 | 96 | 0 | 60 | 36 | 0.6774 |
| 3 | Full sample | 96 | 0 | 75 | 21 | 0.3889 |
| 4 | In sample, purged | 96 | 0 | 59 | 37 | 0.7706 |
| 4 | Out of sample from 2019 | 96 | 0 | 57 | 39 | 0.7056 |
| 4 | Full sample | 96 | 0 | 76 | 20 | 0.3766 |
| 5 | In sample, purged | 96 | 0 | 58 | 38 | 0.7815 |
| 5 | Out of sample from 2019 | 96 | 0 | 66 | 30 | 0.7974 |
| 5 | Full sample | 96 | 0 | 82 | 14 | 0.3903 |
| 6 | In sample, purged | 96 | 0 | 54 | 42 | 0.5478 |
| 6 | Out of sample from 2019 | 96 | 0 | 60 | 36 | 0.4095 |
| 6 | Full sample | 96 | 0 | 78 | 18 | 0.1601 |

<!-- file:research/phase2/v2/protocol.toml --> <!-- cell:03_secondary/c05 --> <!-- cell:03_secondary/c06 --> <!-- cell:03_secondary/c07 -->

Cells with a raw resampling p at or below the orientation threshold are counted only to show how many cells look interesting before correction; they are not findings. The family-wise correction is the decision rule. Every cell, with its label, is in Appendices B and C.

## Sub-samples and sensitivities

These are descriptive companions of family P; they are reported next to the verdict and cannot create a pass.

- The excluded range runs from 2020-03<!-- cell:04_robustness/c02 --> to 2022-12<!-- cell:04_robustness/c02 -->.
- Why: it is the distortion range of the frozen index, from the prototype's distortion diagnostic (brief phase 1).
- The four sub-samples are listed in the table, in the order of the protocol.

French US is a stand-in for the S&P 500, not the S&P 500.
| Sub-sample (family P) | Return months resampled | Resampling block (months) | Prints (N) at horizon 1 / 3 / 6 / 12 | Family critical value | Cells significant at the family level | Effects at or above the minimum detectable correlation excluded | Not determined | Smallest adjusted p | Cell with the smallest adjusted p |
|---|---|---|---|---|---|---|---|---|---|
| Out of sample, excluded range removed | 2019-03 to 2026-09 | 6 | 57 / 55 / 52 / 46 | 2.519 | 0 | 14 | 10 | 0.3849 | French Japan, 12-month, lag 0, level |
| Full sample, excluded range removed | 2014-03 to 2026-09 | 6 | 117 / 115 / 112 / 106 | 2.664 | 0 | 17 | 7 | 0.6500 | French Japan, 12-month, lag 0, level |
| Prints before the excluded range | 2014-03 to 2021-09 | 6 | 74 / 74 / 74 / 74 | 2.604 | 0 | 19 | 5 | 0.8636 | French US (stand-in), 6-month, lag 0, level |
| Prints from the excluded range on | 2020-05 to 2026-09 | 6 | 77 / 75 / 72 / 66 | 2.500 | 0 | 9 | 15 | 0.4014 | French North America, 1-month, lag 0, level |

<!-- file:research/phase2/v2/protocol.toml --> <!-- cell:04_robustness/c03 --> <!-- cell:01_panel/c02 -->

The sensitivities change one setting at a time: the unpurged in-sample split, and resampling blocks of 3, 12<!-- cell:04_robustness/c04 --> months in place of the protocol's.

French US is a stand-in for the S&P 500, not the S&P 500.
| Sensitivity (family P) | Resampling block (months) | Prints (N) at horizon 1 / 3 / 6 / 12 | Family critical value | Cells significant at the family level | Effects at or above the minimum detectable correlation excluded | Not determined | Smallest adjusted p | Cell with the smallest adjusted p |
|---|---|---|---|---|---|---|---|---|
| Unpurged in-sample split, protocol block | 6 | 60 / 60 / 60 / 60 | 2.631 | 0 | 19 | 5 | 0.9039 | French US (stand-in), 6-month, lag 0, level |
| In sample, purged, block of 3 | 3 | 58 / 56 / 53 / 47 | 2.578 | 0 | 19 | 5 | 0.8418 | French Asia Pacific ex Japan, 1-month, lag 0, level |
| Full sample, block of 3 | 3 | 151 / 149 / 146 / 140 | 2.614 | 0 | 14 | 10 | 0.3582 | French North America, 1-month, lag 0, level |
| In sample, purged, block of 12 | 12 | 58 / 56 / 53 / 47 | 2.573 | 0 | 19 | 5 | 0.8028 | French Asia Pacific ex Japan, 1-month, lag 0, level |
| Full sample, block of 12 | 12 | 151 / 149 / 146 / 140 | 2.576 | 0 | 13 | 11 | 0.2560 | French North America, 1-month, lag 0, level |

<!-- file:research/phase2/v2/protocol.toml --> <!-- cell:04_robustness/c04 --> <!-- cell:01_panel/c02 -->

No sub-sample or sensitivity run has a cell significant at its family level (see the column of significant cells), and none of them can change the evidence bar.

## Size distortion and the Stambaugh channel

Two things can make tests on persistent predictors and overlapping returns over-reject: overlapping windows, and a predictor whose innovations are correlated with returns (the Stambaugh channel). The Newey-West interval is known to over-reject here, which is why it is only a comparison column. The table below gives the correlation between the index level's AR(1) innovation and the same-month return, per target; it is a descriptive diagnostic, in no family and with no interval because none was pre-registered.

- The level's AR(1) coefficient, over 152<!-- cell:05_diagnostics/c03 --> innovations, is 0.9416<!-- cell:05_diagnostics/c03 -->.
- The innovation correlation for French US (the stand-in) is -0.032<!-- cell:05_diagnostics/c03 -->; the other targets are in the table.

French US is a stand-in for the S&P 500, not the S&P 500.
| Target | AR(1) coefficient of the index level | Correlation of the level's AR(1) innovation with the same-month return | Innovations (N) |
|---|---|---|---|
| French US (stand-in) | 0.9416 | -0.032 | 152 |
| French Developed | 0.9416 | -0.022 | 152 |
| French Europe | 0.9416 | -0.004 | 152 |
| French Japan | 0.9416 | +0.072 | 152 |
| French Asia Pacific ex Japan | 0.9416 | -0.082 | 152 |
| French North America | 0.9416 | -0.036 | 152 |

<!-- cell:05_diagnostics/c03 --> <!-- file:research/phase2/v2/protocol.toml --> <!-- cell:01_panel/c02 -->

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

## Band variant (v1.1 candidate, descriptive)

The protocol's role for it: "D-07: descriptive only; no test, in no family, no effect on the evidence bar or on the frozen run<!-- file:research/phase2/v2/protocol.toml -->". The variant is the empirical-percentile band proposal carried from G2 (K68); it is descriptive only here and is not adopted. Adopting it would be a new methodology version with a full recompute and an overlap period.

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

<!-- cell:05_diagnostics/c02 --> <!-- cell:05_diagnostics/c05 --> <!-- file:research/phase2/v2/protocol.toml --> <!-- cell:01_panel/c02 -->

Nothing here is a test: no family, no p-value, no effect on the evidence bar or on the frozen run.

## Proposed disclaimer wording

The standing sentence, carried on every response until G3: "The index has not been shown to forecast returns.<!-- file:research/phase2/disclaimer.toml -->"

The proposed sentence, computed by the pre-registered wording rule from the verdict above: "The index has not been shown to forecast returns.<!-- file:research/phase2/disclaimer.toml -->"

The sentence in force now: "The index has not been shown to forecast returns.<!-- file:research/phase2/disclaimer.toml -->"

The rule, in the protocol's words: "proposed equals standing unless the evidence bar is met; if met, proposed is template_met filled for every passing P cell, joined with '; '<!-- file:research/phase2/v2/protocol.toml -->". When the bar is met, the proposal is filled from this template: "In a pre-registered test the index level was followed by {direction} {horizon}-month {target_label} returns, in sample and out of sample from 2019; this is a statistical association in past data, not a reliable forecast.<!-- file:research/phase2/v2/protocol.toml -->"

The evidence bar is not met<!-- cell:02_primary/c08 -->, so the proposal equals the standing sentence and the results as they stand cannot justify weaker wording. This is a proposal for the owner to approve or leave at G3. Nothing is adopted here; the change, if the owner makes it, is one edit of the `in_force` key in `research/phase2/disclaimer.toml`.

## Assumptions and limitations

- **Current vintage, and the Final-versus-Preliminary value.** The stored history is the current vintage. Using the value for month M on its Preliminary date presumes that value equalled the later, revised one. Several inputs, and the rolling yardstick built from them, are revised after first publication. The lag 1 companion, whose first return month follows the Final date, is the bound on this: its cells stay legitimate if the Final value is the predictor. The protocol states the limit in its own words: "the stored history is the current vintage: the value of month M used on the Preliminary date presumes it equalled the later, revised value (Final-versus-Preliminary), and the weights of the foreign-currency legs are constant 2025 means applied to all history; both are stated beside every table, and the lag 1 companion is the cells that stay legitimate if the Final value is the predictor<!-- file:research/phase2/v2/protocol.toml -->"
- **Constant weights.** The foreign-currency legs use constant 2025 mean weights for all history, as the frozen methodology fixes them; the relative weights in earlier years therefore use later relative sizes. This cannot be changed in this phase; a change is a new version.
- **Overlapping horizons and effective sample size.** Windows of 3, 6 and 12 months overlap; the effective number of observations is far below the print count (see the table in "What the data can detect"). The resampling test and the Hodrick interval allow for this; the Newey-West interval is known to over-reject.
- **The Stambaugh channel.** A persistent predictor whose innovations are correlated with returns can make tests over-reject; the diagnostic and the design simulations are reported, not corrected for.
- **One regime set.** The prints begin in 2014, so the history is one run of market conditions with few distinct episodes, and it holds one pronounced stretch of index movement, the range 2020-03<!-- cell:04_robustness/c02 --> to 2022-12<!-- cell:04_robustness/c02 --> that the protocol removes in its sub-samples. The effective sample size, not the print count, is the size of the evidence.
- **Real release dates.** The Preliminary date is computed from the methodology's calendar and the prototype's mode rules (brief phase 1); a real publication can fall after that date, and returns in the gap would then not be a clean target. The lag 1 companion bounds this too.
- **French developed-market source data.** The library page mentions Morgan Stanley Capital International and Bloomberg only once, in the sentence "The raw data are from Morgan Stanley Capital International for 1975 to 2006 and from Bloomberg for 2007 to present.<!-- file:research/phase2/evidence/french.jsonl -->" The recorded evidence places that sentence: "The page's only mention of Morgan Stanley Capital International and Bloomberg: the sentence ends the paragraph on International Indices (country value and growth portfolios), not the Developed Markets section<!-- file:research/phase2/evidence/french.jsonl -->". The Developed Markets details page names no data vendor (recorded: "None of Morgan Stanley, MSCI, Bloomberg, raw data occurs in the details page text<!-- file:research/phase2/evidence/french.jsonl -->"), so the evidence does not say which vendor the six regional market files are built from. D-02 left out MSCI's own series because its terms bar deriving data or indices; whether that bears on the French files is not established.
- **Licence, fair use assumed.** No terms-of-use statement was found on the library page or on the Developed Markets details page, so the French library's licence has not been independently verified. The owner's instruction of 2026-11-23 is to proceed on a fair-use basis; that is the owner's stance, not a verification. K29 compliance still applies: the source is credited (see "Sources and modifications") and the raw files are not redistributed.
- **What was not run.** Pillar-level predictors, other targets, the S&P 500 itself and any real-time vintage of the index were not run (D-02, D-03, D-04). Index levels were never regressed against price or index levels; only forward cumulative log returns are targets.

## Sources and modifications

Kenneth R. French Data Library (Tuck School of Business at Dartmouth, mba.tuck.dartmouth.edu): monthly value-weighted market files in US dollars for six regions, namely the US research factors, Developed, Europe, Japan, Asia Pacific ex Japan and North America (the Developed ex US file is not used). The library page ends with the notice "Copyright", then a year that a page script writes at display time, then the names "Eugene F. Fama and Kenneth R. French". No terms-of-use statement was found in the visible text of the library page or of the Developed Markets details page, so the licence has not been independently verified. The owner's instruction of 2026-11-23 is to proceed on a fair-use basis; that is the owner's stance, not a verification of the licence. The source is credited here and wherever results are shown, and the raw files are not redistributed (K29). The only other rights wording seen is inside an HTML comment in the page source, about the site's images and code: "All images and code are property of Ken French. Use in part or whole is illegal -- except by permission of Ken French or Dimensional Fund Advisors". Total monthly returns were built as Mkt-RF plus RF from the two columns of the same file and converted to log returns; they are modified information. The Developed Markets details page states that returns are in US dollars, include dividends and capital gains, and are not continuously compounded, and that the market factor is a region's value-weight market return minus the US one-month T-bill rate.

The French US market return is a stand-in for the S&P 500, not the S&P 500 (D-03).

All values are current vintage: the files as published on the download date recorded in research/phase2/v2/inputs/returns_freeze.json (D-15).

## Owner decisions needed at G3

Nothing below is decided in this document.

**For the owner at G3.**

- **The version 2 results and the disclaimer wording.** Approve the results, and either keep the standing sentence or adopt the proposed wording. By the pre-registered rule the proposal equals the standing sentence. The change, if any, is one edit of `in_force`. Open, for the owner.
- **The union split span.** Every sample resamples one span that covers every family's longest window. For the descriptive samples of family P that span is slightly longer than P needs: the unpurged in-sample split's span ends in 2020-07<!-- cell:01_panel/c04 -->, although its prints end in 2018-12<!-- file:research/phase2/v2/protocol.toml -->. It affects only descriptive companions. Approving the results accepts it as fixed in the protocol. Open, for the owner.
- **The descriptive sample definitions.** The excluded range and the four sub-sample definitions are fixed in the protocol and are descriptive only. Open, for the owner.
- **The Preliminary date.** It is computed as the same day of the following month for every print (2014-02-27<!-- cell:01_panel/c03 --> is the first); real release dates may fall later, and the lag 1 companion is the bound. Open, for the owner.
- **Current vintage and constant weights.** The two limits stated under "Assumptions and limitations" cannot be removed without a new methodology version or a real-time history. Open, for the owner.

**Answered by the owner on 2026-11-23 (recorded, not decided here).**

- Bitcoin is removed from the validation; this document is the re-run under protocol version 2<!-- file:research/phase2/v2/protocol.toml -->.
- The reading of the evidence bar is kept: the out-of-sample alpha divided by the number of survivors (Bonferroni over the survivors, the conservative first step of Holm applied to every survivor), not the full Holm sequence. With no survivor it was not exercised here.
- K24: the HTTP client is `httpx2`. This is a record only; the dependency change is made when the connectors are built.
- K27: the three ICE files stay in this private, single-owner repository and the dollar-index constant stays, under the owner's fair-use stance, with the earlier assessment acknowledged.
- K30: covered by K14, K16 and the fair-use instruction; the standing rule is to cache everything and never loop over FRED, revisited before any published output or release.
- K35: K25 and K28 stay as decided, with their evidence on file, revisited when the connectors are built.
- The China items of K69 (K33, K56): the BIS x10 basis stays for now.
- The v1.1 band candidate is parked until after the parallel run; the descriptive analysis stays, and adoption would be a new methodology version with a full recompute and an overlap period.
- Data licences: fair use of the Kenneth R. French data is assumed (see "Assumptions and limitations").

**Still open at later gates.** None of them bears on the numbers of this validation.

- The PBOC pages for 2011 to 2014. Open, for the owner.
- The length of the ECB equity-index history. Open, for the owner.
- The akshare host decision. Open, for the owner.
- The China M2 single-source review (the BIS x10 basis is kept for now). Open, for the owner.
- The deployment host (G4). Open, for the owner.
- The publisher obligations of K29 at release (G4). Open, for the owner.
- Any further target or predictor would be a new pre-registered amendment, not an edit.

## Appendix A: primary family, every cell

Every cell of family P. The first five columns are the cell id. Labels carry the minimum detectable correlation (MDC); French US is a stand-in for the S&P 500, not the S&P 500.

French US is a stand-in for the S&P 500, not the S&P 500.
| Family|Target|Horizon|Lag|Predictor | Target name | N, full | r, full | Hodrick 95% interval on r, full | Newey-West 95% interval on r, full (known to over-reject) | Adjusted p, full | Label, full | N, in sample | r, in sample | Adjusted p, in sample | Label, in sample | N, out of sample | r, out of sample | Adjusted p, out of sample | Label, out of sample |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| P|french_us|h1|l0|level | French US (stand-in) | 151 | 0.116 | -0.041 to 0.273 | -0.017 to 0.249 | 0.3261 | not determined (MDC 0.25) | 58 | 0.115 | 0.9244 | effects at or above 0.40 excluded | 91 | 0.125 | 0.5219 | not determined (MDC 0.30) |
| P|french_us|h3|l0|level | French US (stand-in) | 149 | 0.181 | -0.128 to 0.491 | -0.004 to 0.366 | 0.4924 | not determined (MDC 0.45) | 56 | 0.157 | 0.9715 | effects at or above 0.65 excluded | 89 | 0.190 | 0.7054 | not determined (MDC 0.55) |
| P|french_us|h6|l0|level | French US (stand-in) | 146 | 0.166 | -0.297 to 0.629 | -0.181 to 0.513 | 0.8195 | not determined (MDC 0.60) | 53 | 0.283 | 0.9066 | not determined (MDC 0.80) | 86 | 0.114 | 0.9835 | effects at or above 0.70 excluded |
| P|french_us|h12|l0|level | French US (stand-in) | 140 | -0.049 | -0.651 to 0.553 | -0.588 to 0.491 | 0.9930 | effects at or above 0.75 excluded | 47 | 0.193 | 0.9849 | not determined (MDC 0.85) | 80 | -0.147 | 0.9835 | effects at or above 0.90 excluded |
| P|french_developed|h1|l0|level | French Developed | 151 | 0.116 | -0.043 to 0.276 | -0.023 to 0.256 | 0.3572 | not determined (MDC 0.25) | 58 | 0.109 | 0.9527 | effects at or above 0.45 excluded | 91 | 0.121 | 0.5667 | not determined (MDC 0.30) |
| P|french_developed|h3|l0|level | French Developed | 149 | 0.173 | -0.133 to 0.478 | -0.031 to 0.376 | 0.5542 | not determined (MDC 0.45) | 56 | 0.093 | 0.9976 | effects at or above 0.65 excluded | 89 | 0.186 | 0.7266 | not determined (MDC 0.55) |
| P|french_developed|h6|l0|level | French Developed | 146 | 0.149 | -0.296 to 0.594 | -0.222 to 0.520 | 0.8637 | effects at or above 0.60 excluded | 53 | 0.039 | 0.9995 | effects at or above 0.80 excluded | 86 | 0.128 | 0.9723 | effects at or above 0.70 excluded |
| P|french_developed|h12|l0|level | French Developed | 140 | -0.021 | -0.581 to 0.539 | -0.560 to 0.518 | 0.9992 | effects at or above 0.75 excluded | 47 | 0.055 | 0.9995 | effects at or above 0.85 excluded | 80 | -0.111 | 0.9912 | effects at or above 0.90 excluded |
| P|french_europe|h1|l0|level | French Europe | 151 | 0.090 | -0.078 to 0.257 | -0.067 to 0.247 | 0.6672 | effects at or above 0.30 excluded | 58 | 0.031 | 0.9995 | effects at or above 0.45 excluded | 91 | 0.100 | 0.7594 | effects at or above 0.35 excluded |
| P|french_europe|h3|l0|level | French Europe | 149 | 0.116 | -0.181 to 0.413 | -0.111 to 0.343 | 0.8461 | effects at or above 0.45 excluded | 56 | -0.070 | 0.9995 | effects at or above 0.70 excluded | 89 | 0.149 | 0.8409 | effects at or above 0.55 excluded |
| P|french_europe|h6|l0|level | French Europe | 146 | 0.080 | -0.344 to 0.504 | -0.305 to 0.466 | 0.9774 | effects at or above 0.60 excluded | 53 | -0.239 | 0.9527 | effects at or above 0.80 excluded | 86 | 0.113 | 0.9835 | effects at or above 0.75 excluded |
| P|french_europe|h12|l0|level | French Europe | 140 | -0.006 | -0.541 to 0.529 | -0.540 to 0.527 | 0.9999 | effects at or above 0.75 excluded | 47 | -0.104 | 0.9995 | effects at or above 0.85 excluded | 80 | -0.055 | 0.9922 | effects at or above 0.90 excluded |
| P|french_japan|h1|l0|level | French Japan | 151 | 0.060 | -0.093 to 0.213 | -0.085 to 0.205 | 0.8637 | effects at or above 0.30 excluded | 58 | 0.135 | 0.9138 | effects at or above 0.45 excluded | 91 | 0.038 | 0.9876 | effects at or above 0.35 excluded |
| P|french_japan|h3|l0|level | French Japan | 149 | 0.067 | -0.206 to 0.341 | -0.161 to 0.296 | 0.9645 | effects at or above 0.45 excluded | 56 | 0.143 | 0.9805 | effects at or above 0.65 excluded | 89 | 0.028 | 0.9922 | effects at or above 0.55 excluded |
| P|french_japan|h6|l0|level | French Japan | 146 | 0.000 | -0.376 to 0.376 | -0.367 to 0.368 | 0.9999 | effects at or above 0.60 excluded | 53 | 0.025 | 0.9995 | effects at or above 0.80 excluded | 86 | -0.073 | 0.9922 | effects at or above 0.75 excluded |
| P|french_japan|h12|l0|level | French Japan | 140 | -0.192 | -0.666 to 0.282 | -0.691 to 0.307 | 0.8679 | effects at or above 0.75 excluded | 47 | 0.122 | 0.9986 | not determined (MDC 0.85) | 80 | -0.357 | 0.7594 | not determined (MDC 0.90) |
| P|french_asia_pacific_ex_japan|h1|l0|level | French Asia Pacific ex Japan | 151 | 0.121 | -0.032 to 0.275 | -0.023 to 0.266 | 0.3474 | not determined (MDC 0.25) | 58 | 0.153 | 0.8273 | effects at or above 0.45 excluded | 91 | 0.124 | 0.5586 | not determined (MDC 0.30) |
| P|french_asia_pacific_ex_japan|h3|l0|level | French Asia Pacific ex Japan | 149 | 0.184 | -0.095 to 0.463 | -0.038 to 0.406 | 0.4931 | not determined (MDC 0.45) | 56 | 0.159 | 0.9715 | effects at or above 0.65 excluded | 89 | 0.214 | 0.6041 | not determined (MDC 0.55) |
| P|french_asia_pacific_ex_japan|h6|l0|level | French Asia Pacific ex Japan | 146 | 0.217 | -0.203 to 0.637 | -0.151 to 0.585 | 0.6672 | not determined (MDC 0.60) | 53 | 0.088 | 0.9995 | effects at or above 0.80 excluded | 86 | 0.264 | 0.7266 | not determined (MDC 0.70) |
| P|french_asia_pacific_ex_japan|h12|l0|level | French Asia Pacific ex Japan | 140 | 0.106 | -0.421 to 0.633 | -0.340 to 0.552 | 0.9774 | effects at or above 0.75 excluded | 47 | 0.043 | 0.9995 | effects at or above 0.85 excluded | 80 | 0.089 | 0.9922 | effects at or above 0.90 excluded |
| P|french_north_america|h1|l0|level | French North America | 151 | 0.121 | -0.036 to 0.278 | -0.012 to 0.254 | 0.2829 | not determined (MDC 0.25) | 58 | 0.126 | 0.8916 | effects at or above 0.40 excluded | 91 | 0.127 | 0.4928 | not determined (MDC 0.30) |
| P|french_north_america|h3|l0|level | French North America | 149 | 0.193 | -0.118 to 0.504 | 0.008 to 0.378 | 0.4283 | not determined (MDC 0.45) | 56 | 0.167 | 0.9608 | effects at or above 0.65 excluded | 89 | 0.200 | 0.6563 | not determined (MDC 0.55) |
| P|french_north_america|h6|l0|level | French North America | 146 | 0.189 | -0.277 to 0.655 | -0.156 to 0.534 | 0.7366 | not determined (MDC 0.60) | 53 | 0.262 | 0.9244 | not determined (MDC 0.80) | 86 | 0.141 | 0.9552 | effects at or above 0.70 excluded |
| P|french_north_america|h12|l0|level | French North America | 140 | -0.012 | -0.615 to 0.591 | -0.547 to 0.523 | 0.9999 | effects at or above 0.75 excluded | 47 | 0.170 | 0.9925 | not determined (MDC 0.85) | 80 | -0.106 | 0.9922 | effects at or above 0.90 excluded |

<!-- file:research/phase2/v2/protocol.toml --> <!-- cell:02_primary/c03 --> <!-- cell:02_primary/c04 --> <!-- cell:02_primary/c05 --> <!-- cell:01_panel/c02 -->

## Appendix B: family S1, every cell

Every cell of family S1 (the three index changes at lag 0).

French US is a stand-in for the S&P 500, not the S&P 500.
| Family|Target|Horizon|Lag|Predictor | Target name | N, full | r, full | Hodrick 95% interval on r, full | Newey-West 95% interval on r, full (known to over-reject) | Adjusted p, full | Label, full | N, in sample | r, in sample | Adjusted p, in sample | Label, in sample | N, out of sample | r, out of sample | Adjusted p, out of sample | Label, out of sample |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| S1|french_us|h1|l0|d1 | French US (stand-in) | 150 | 0.068 | -0.095 to 0.232 | -0.071 to 0.208 | 0.7238 | effects at or above 0.35 excluded | 57 | -0.018 | 1.0000 | effects at or above 0.50 excluded | 91 | 0.095 | 0.8303 | effects at or above 0.45 excluded |
| S1|french_us|h1|l0|d3 | French US (stand-in) | 148 | 0.136 | -0.032 to 0.303 | -0.012 to 0.283 | 0.3989 | not determined (MDC 0.30) | 55 | -0.091 | 0.9991 | effects at or above 0.50 excluded | 91 | 0.210 | 0.1990 | not determined (MDC 0.40) |
| S1|french_us|h1|l0|d6 | French US (stand-in) | 145 | 0.124 | -0.056 to 0.304 | -0.009 to 0.257 | 0.4813 | not determined (MDC 0.30) | 52 | -0.067 | 0.9999 | effects at or above 0.50 excluded | 91 | 0.180 | 0.3532 | not determined (MDC 0.40) |
| S1|french_us|h3|l0|d1 | French US (stand-in) | 148 | 0.167 | -0.041 to 0.376 | -0.003 to 0.338 | 0.3672 | not determined (MDC 0.35) | 55 | -0.095 | 0.9993 | effects at or above 0.55 excluded | 89 | 0.263 | 0.1858 | not determined (MDC 0.45) |
| S1|french_us|h3|l0|d3 | French US (stand-in) | 146 | 0.251 | -0.056 to 0.559 | 0.071 to 0.431 | 0.2882 | not determined (MDC 0.50) | 53 | -0.172 | 0.9966 | effects at or above 0.75 excluded | 89 | 0.397 | 0.1060 | not determined (MDC 0.60) |
| S1|french_us|h3|l0|d6 | French US (stand-in) | 143 | 0.276 | -0.084 to 0.635 | 0.079 to 0.472 | 0.2698 | not determined (MDC 0.55) | 50 | -0.044 | 1.0000 | effects at or above 0.80 excluded | 89 | 0.378 | 0.1995 | not determined (MDC 0.65) |
| S1|french_us|h6|l0|d1 | French US (stand-in) | 145 | 0.179 | -0.083 to 0.440 | -0.024 to 0.381 | 0.4464 | effects at or above 0.45 excluded | 52 | -0.090 | 0.9999 | effects at or above 0.65 excluded | 86 | 0.260 | 0.3497 | not determined (MDC 0.55) |
| S1|french_us|h6|l0|d3 | French US (stand-in) | 143 | 0.324 | -0.100 to 0.748 | 0.089 to 0.559 | 0.2530 | not determined (MDC 0.60) | 50 | -0.064 | 1.0000 | effects at or above 0.90 excluded | 86 | 0.435 | 0.2092 | not determined (MDC 0.70) |
| S1|french_us|h6|l0|d6 | French US (stand-in) | 140 | 0.436 | -0.084 to 0.957 | 0.207 to 0.666 | 0.1205 | not determined (MDC 0.70) | 47 | 0.144 | 0.9999 | effects at or above 0.95 excluded | 86 | 0.511 | 0.2116 | not determined (MDC 0.80) |
| S1|french_us|h12|l0|d1 | French US (stand-in) | 139 | 0.297 | -0.005 to 0.600 | 0.121 to 0.473 | 0.0661 | not determined (MDC 0.45) | 46 | 0.047 | 1.0000 | effects at or above 0.60 excluded | 80 | 0.368 | 0.1811 | not determined (MDC 0.60) |
| S1|french_us|h12|l0|d3 | French US (stand-in) | 137 | 0.434 | -0.041 to 0.909 | 0.210 to 0.658 | 0.1224 | not determined (MDC 0.70) | 44 | 0.142 | 0.9998 | effects at or above 0.85 excluded | 80 | 0.525 | 0.2845 | not determined (MDC 0.90) |
| S1|french_us|h12|l0|d6 | French US (stand-in) | 134 | 0.510 | -0.044 to 1.064 | 0.311 to 0.709 | 0.1431 | not determined (MDC 0.80) | 41 | 0.355 | 0.9691 | not determined (MDC not reached) | 80 | 0.547 | 0.4349 | not determined (MDC not reached) |
| S1|french_developed|h1|l0|d1 | French Developed | 150 | 0.080 | -0.088 to 0.247 | -0.061 to 0.220 | 0.7238 | effects at or above 0.35 excluded | 57 | 0.047 | 1.0000 | effects at or above 0.50 excluded | 91 | 0.085 | 0.8304 | effects at or above 0.45 excluded |
| S1|french_developed|h1|l0|d3 | French Developed | 148 | 0.140 | -0.029 to 0.308 | -0.006 to 0.285 | 0.4022 | effects at or above 0.35 excluded | 55 | 0.006 | 1.0000 | effects at or above 0.50 excluded | 91 | 0.177 | 0.4007 | not determined (MDC 0.40) |
| S1|french_developed|h1|l0|d6 | French Developed | 145 | 0.119 | -0.059 to 0.298 | -0.014 to 0.253 | 0.5512 | effects at or above 0.35 excluded | 52 | -0.041 | 1.0000 | effects at or above 0.55 excluded | 91 | 0.161 | 0.4771 | not determined (MDC 0.40) |
| S1|french_developed|h3|l0|d1 | French Developed | 148 | 0.165 | -0.038 to 0.368 | -0.007 to 0.336 | 0.4022 | effects at or above 0.40 excluded | 55 | 0.014 | 1.0000 | effects at or above 0.55 excluded | 89 | 0.214 | 0.4173 | not determined (MDC 0.45) |
| S1|french_developed|h3|l0|d3 | French Developed | 146 | 0.246 | -0.045 to 0.537 | 0.071 to 0.421 | 0.3348 | not determined (MDC 0.50) | 53 | -0.055 | 1.0000 | effects at or above 0.75 excluded | 89 | 0.343 | 0.2478 | not determined (MDC 0.60) |
| S1|french_developed|h3|l0|d6 | French Developed | 143 | 0.255 | -0.097 to 0.606 | 0.045 to 0.464 | 0.3706 | not determined (MDC 0.55) | 50 | -0.057 | 1.0000 | effects at or above 0.80 excluded | 89 | 0.351 | 0.2845 | not determined (MDC 0.65) |
| S1|french_developed|h6|l0|d1 | French Developed | 145 | 0.163 | -0.082 to 0.407 | -0.028 to 0.353 | 0.5371 | effects at or above 0.45 excluded | 52 | -0.038 | 1.0000 | effects at or above 0.65 excluded | 86 | 0.224 | 0.4976 | not determined (MDC 0.55) |
| S1|french_developed|h6|l0|d3 | French Developed | 143 | 0.293 | -0.107 to 0.694 | 0.063 to 0.524 | 0.3654 | not determined (MDC 0.60) | 50 | -0.066 | 1.0000 | effects at or above 0.85 excluded | 86 | 0.398 | 0.3010 | not determined (MDC 0.70) |
| S1|french_developed|h6|l0|d6 | French Developed | 140 | 0.385 | -0.124 to 0.894 | 0.133 to 0.637 | 0.2420 | not determined (MDC 0.70) | 47 | 0.021 | 1.0000 | effects at or above 0.95 excluded | 86 | 0.482 | 0.2776 | not determined (MDC 0.80) |
| S1|french_developed|h12|l0|d1 | French Developed | 139 | 0.290 | -0.003 to 0.584 | 0.135 to 0.445 | 0.0825 | not determined (MDC 0.45) | 46 | 0.069 | 1.0000 | effects at or above 0.60 excluded | 80 | 0.351 | 0.2262 | not determined (MDC 0.65) |
| S1|french_developed|h12|l0|d3 | French Developed | 137 | 0.423 | -0.039 to 0.885 | 0.214 to 0.632 | 0.1431 | not determined (MDC 0.70) | 44 | 0.149 | 0.9997 | effects at or above 0.85 excluded | 80 | 0.507 | 0.3290 | not determined (MDC 0.90) |
| S1|french_developed|h12|l0|d6 | French Developed | 134 | 0.492 | -0.056 to 1.039 | 0.278 to 0.705 | 0.1839 | not determined (MDC 0.80) | 41 | 0.285 | 0.9950 | not determined (MDC not reached) | 80 | 0.537 | 0.4469 | not determined (MDC not reached) |
| S1|french_europe|h1|l0|d1 | French Europe | 150 | 0.084 | -0.084 to 0.251 | -0.055 to 0.222 | 0.7238 | effects at or above 0.35 excluded | 57 | 0.110 | 0.9984 | effects at or above 0.55 excluded | 91 | 0.065 | 0.8304 | effects at or above 0.45 excluded |
| S1|french_europe|h1|l0|d3 | French Europe | 148 | 0.133 | -0.040 to 0.306 | -0.021 to 0.288 | 0.5265 | effects at or above 0.35 excluded | 55 | 0.102 | 0.9991 | effects at or above 0.55 excluded | 91 | 0.132 | 0.6995 | effects at or above 0.40 excluded |
| S1|french_europe|h1|l0|d6 | French Europe | 145 | 0.099 | -0.075 to 0.273 | -0.038 to 0.236 | 0.6231 | effects at or above 0.35 excluded | 52 | -0.021 | 1.0000 | effects at or above 0.55 excluded | 91 | 0.127 | 0.7115 | effects at or above 0.40 excluded |
| S1|french_europe|h3|l0|d1 | French Europe | 148 | 0.138 | -0.056 to 0.331 | -0.033 to 0.308 | 0.5731 | effects at or above 0.40 excluded | 55 | 0.108 | 0.9991 | effects at or above 0.55 excluded | 89 | 0.135 | 0.7156 | effects at or above 0.50 excluded |
| S1|french_europe|h3|l0|d3 | French Europe | 146 | 0.213 | -0.048 to 0.474 | 0.028 to 0.398 | 0.5141 | effects at or above 0.50 excluded | 53 | 0.056 | 1.0000 | effects at or above 0.75 excluded | 89 | 0.252 | 0.5880 | effects at or above 0.65 excluded |
| S1|french_europe|h3|l0|d6 | French Europe | 143 | 0.193 | -0.135 to 0.521 | -0.029 to 0.415 | 0.5817 | effects at or above 0.55 excluded | 50 | -0.088 | 1.0000 | effects at or above 0.80 excluded | 89 | 0.274 | 0.5642 | not determined (MDC 0.65) |
| S1|french_europe|h6|l0|d1 | French Europe | 145 | 0.120 | -0.095 to 0.335 | -0.048 to 0.288 | 0.6356 | effects at or above 0.45 excluded | 52 | -0.007 | 1.0000 | effects at or above 0.65 excluded | 86 | 0.156 | 0.7156 | effects at or above 0.55 excluded |
| S1|french_europe|h6|l0|d3 | French Europe | 143 | 0.218 | -0.144 to 0.581 | -0.004 to 0.440 | 0.5731 | effects at or above 0.60 excluded | 50 | -0.083 | 1.0000 | effects at or above 0.85 excluded | 86 | 0.311 | 0.5735 | not determined (MDC 0.75) |
| S1|french_europe|h6|l0|d6 | French Europe | 140 | 0.245 | -0.240 to 0.730 | -0.044 to 0.535 | 0.6041 | not determined (MDC 0.70) | 47 | -0.135 | 1.0000 | effects at or above 0.95 excluded | 86 | 0.352 | 0.6047 | not determined (MDC 0.85) |
| S1|french_europe|h12|l0|d1 | French Europe | 139 | 0.240 | -0.049 to 0.530 | 0.106 to 0.374 | 0.2467 | not determined (MDC 0.45) | 46 | 0.054 | 1.0000 | effects at or above 0.60 excluded | 80 | 0.290 | 0.4375 | not determined (MDC 0.65) |
| S1|french_europe|h12|l0|d3 | French Europe | 137 | 0.351 | -0.110 to 0.813 | 0.131 to 0.571 | 0.3380 | not determined (MDC 0.70) | 44 | 0.097 | 1.0000 | effects at or above 0.85 excluded | 80 | 0.430 | 0.4976 | not determined (MDC 0.90) |
| S1|french_europe|h12|l0|d6 | French Europe | 134 | 0.403 | -0.157 to 0.962 | 0.130 to 0.676 | 0.4022 | not determined (MDC 0.80) | 41 | 0.152 | 1.0000 | not determined (MDC not reached) | 80 | 0.464 | 0.6047 | not determined (MDC not reached) |
| S1|french_japan|h1|l0|d1 | French Japan | 150 | 0.122 | -0.071 to 0.315 | -0.020 to 0.264 | 0.5731 | effects at or above 0.35 excluded | 57 | 0.112 | 0.9967 | effects at or above 0.55 excluded | 91 | 0.122 | 0.7156 | effects at or above 0.45 excluded |
| S1|french_japan|h1|l0|d3 | French Japan | 148 | 0.098 | -0.064 to 0.261 | -0.041 to 0.238 | 0.6231 | effects at or above 0.35 excluded | 55 | 0.119 | 0.9965 | effects at or above 0.55 excluded | 91 | 0.083 | 0.8304 | effects at or above 0.40 excluded |
| S1|french_japan|h1|l0|d6 | French Japan | 145 | 0.117 | -0.059 to 0.293 | -0.031 to 0.264 | 0.5731 | effects at or above 0.35 excluded | 52 | -0.017 | 1.0000 | effects at or above 0.55 excluded | 91 | 0.163 | 0.5465 | not determined (MDC 0.40) |
| S1|french_japan|h3|l0|d1 | French Japan | 148 | 0.120 | -0.068 to 0.308 | -0.041 to 0.280 | 0.6041 | effects at or above 0.40 excluded | 55 | 0.139 | 0.9893 | effects at or above 0.55 excluded | 89 | 0.104 | 0.8304 | effects at or above 0.50 excluded |
| S1|french_japan|h3|l0|d3 | French Japan | 146 | 0.193 | -0.077 to 0.463 | 0.006 to 0.380 | 0.5731 | effects at or above 0.50 excluded | 53 | 0.047 | 1.0000 | effects at or above 0.75 excluded | 89 | 0.247 | 0.6047 | effects at or above 0.65 excluded |
| S1|french_japan|h3|l0|d6 | French Japan | 143 | 0.223 | -0.101 to 0.547 | -0.032 to 0.478 | 0.5163 | effects at or above 0.55 excluded | 50 | -0.077 | 1.0000 | effects at or above 0.80 excluded | 89 | 0.340 | 0.3582 | not determined (MDC 0.65) |
| S1|french_japan|h6|l0|d1 | French Japan | 145 | 0.152 | -0.071 to 0.375 | -0.032 to 0.336 | 0.5731 | effects at or above 0.45 excluded | 52 | 0.004 | 1.0000 | effects at or above 0.65 excluded | 86 | 0.213 | 0.5626 | effects at or above 0.55 excluded |
| S1|french_japan|h6|l0|d3 | French Japan | 143 | 0.245 | -0.111 to 0.600 | -0.016 to 0.505 | 0.5371 | not determined (MDC 0.60) | 50 | -0.079 | 1.0000 | effects at or above 0.90 excluded | 86 | 0.367 | 0.4173 | not determined (MDC 0.75) |
| S1|french_japan|h6|l0|d6 | French Japan | 140 | 0.310 | -0.130 to 0.750 | -0.004 to 0.625 | 0.4704 | not determined (MDC 0.70) | 47 | -0.108 | 1.0000 | effects at or above 0.95 excluded | 86 | 0.451 | 0.3792 | not determined (MDC 0.85) |
| S1|french_japan|h12|l0|d1 | French Japan | 139 | 0.220 | -0.039 to 0.478 | 0.077 to 0.363 | 0.3347 | not determined (MDC 0.45) | 46 | 0.001 | 1.0000 | effects at or above 0.60 excluded | 80 | 0.273 | 0.4922 | effects at or above 0.65 excluded |
| S1|french_japan|h12|l0|d3 | French Japan | 137 | 0.304 | -0.105 to 0.714 | 0.095 to 0.514 | 0.4704 | not determined (MDC 0.70) | 44 | 0.024 | 1.0000 | effects at or above 0.85 excluded | 80 | 0.385 | 0.6047 | not determined (MDC 0.90) |
| S1|french_japan|h12|l0|d6 | French Japan | 134 | 0.331 | -0.154 to 0.815 | 0.108 to 0.553 | 0.5731 | not determined (MDC 0.80) | 41 | 0.035 | 1.0000 | not determined (MDC not reached) | 80 | 0.394 | 0.7115 | not determined (MDC not reached) |
| S1|french_asia_pacific_ex_japan|h1|l0|d1 | French Asia Pacific ex Japan | 150 | 0.024 | -0.108 to 0.156 | -0.115 to 0.163 | 0.7657 | effects at or above 0.35 excluded | 57 | 0.125 | 0.9936 | effects at or above 0.55 excluded | 91 | -0.027 | 0.8304 | effects at or above 0.45 excluded |
| S1|french_asia_pacific_ex_japan|h1|l0|d3 | French Asia Pacific ex Japan | 148 | 0.072 | -0.092 to 0.236 | -0.088 to 0.232 | 0.7238 | effects at or above 0.35 excluded | 55 | 0.069 | 0.9999 | effects at or above 0.50 excluded | 91 | 0.063 | 0.8304 | effects at or above 0.40 excluded |
| S1|french_asia_pacific_ex_japan|h1|l0|d6 | French Asia Pacific ex Japan | 145 | 0.076 | -0.091 to 0.244 | -0.046 to 0.199 | 0.7238 | effects at or above 0.35 excluded | 52 | 0.009 | 1.0000 | effects at or above 0.55 excluded | 91 | 0.091 | 0.8035 | effects at or above 0.40 excluded |
| S1|french_asia_pacific_ex_japan|h3|l0|d1 | French Asia Pacific ex Japan | 148 | 0.075 | -0.114 to 0.264 | -0.095 to 0.245 | 0.7238 | effects at or above 0.40 excluded | 55 | 0.071 | 0.9999 | effects at or above 0.55 excluded | 89 | 0.064 | 0.8304 | effects at or above 0.45 excluded |
| S1|french_asia_pacific_ex_japan|h3|l0|d3 | French Asia Pacific ex Japan | 146 | 0.118 | -0.150 to 0.386 | -0.078 to 0.315 | 0.7238 | effects at or above 0.50 excluded | 53 | 0.028 | 1.0000 | effects at or above 0.75 excluded | 89 | 0.140 | 0.8304 | effects at or above 0.60 excluded |
| S1|french_asia_pacific_ex_japan|h3|l0|d6 | French Asia Pacific ex Japan | 143 | 0.178 | -0.130 to 0.487 | -0.012 to 0.369 | 0.6041 | effects at or above 0.55 excluded | 50 | -0.024 | 1.0000 | effects at or above 0.80 excluded | 89 | 0.251 | 0.6047 | not determined (MDC 0.65) |
| S1|french_asia_pacific_ex_japan|h6|l0|d1 | French Asia Pacific ex Japan | 145 | 0.096 | -0.130 to 0.322 | -0.049 to 0.240 | 0.7238 | effects at or above 0.45 excluded | 52 | 0.013 | 1.0000 | effects at or above 0.65 excluded | 86 | 0.120 | 0.8304 | effects at or above 0.55 excluded |
| S1|french_asia_pacific_ex_japan|h6|l0|d3 | French Asia Pacific ex Japan | 143 | 0.210 | -0.151 to 0.572 | 0.015 to 0.406 | 0.5907 | effects at or above 0.60 excluded | 50 | -0.025 | 1.0000 | effects at or above 0.85 excluded | 86 | 0.297 | 0.6047 | not determined (MDC 0.75) |
| S1|french_asia_pacific_ex_japan|h6|l0|d6 | French Asia Pacific ex Japan | 140 | 0.343 | -0.117 to 0.803 | 0.115 to 0.571 | 0.3672 | not determined (MDC 0.70) | 47 | 0.084 | 1.0000 | effects at or above 0.95 excluded | 86 | 0.443 | 0.3659 | not determined (MDC 0.80) |
| S1|french_asia_pacific_ex_japan|h12|l0|d1 | French Asia Pacific ex Japan | 139 | 0.292 | 0.009 to 0.575 | 0.151 to 0.433 | 0.0813 | not determined (MDC 0.45) | 46 | 0.206 | 0.9022 | effects at or above 0.60 excluded | 80 | 0.313 | 0.3532 | not determined (MDC 0.65) |
| S1|french_asia_pacific_ex_japan|h12|l0|d3 | French Asia Pacific ex Japan | 137 | 0.427 | -0.021 to 0.876 | 0.234 to 0.621 | 0.1410 | not determined (MDC 0.70) | 44 | 0.318 | 0.9231 | effects at or above 0.85 excluded | 80 | 0.465 | 0.4178 | not determined (MDC 0.90) |
| S1|french_asia_pacific_ex_japan|h12|l0|d6 | French Asia Pacific ex Japan | 134 | 0.518 | -0.032 to 1.068 | 0.320 to 0.716 | 0.1399 | not determined (MDC 0.80) | 41 | 0.434 | 0.8926 | not determined (MDC not reached) | 80 | 0.541 | 0.4375 | not determined (MDC not reached) |
| S1|french_north_america|h1|l0|d1 | French North America | 150 | 0.063 | -0.100 to 0.225 | -0.077 to 0.203 | 0.7238 | effects at or above 0.35 excluded | 57 | -0.019 | 1.0000 | effects at or above 0.50 excluded | 91 | 0.087 | 0.8304 | effects at or above 0.45 excluded |
| S1|french_north_america|h1|l0|d3 | French North America | 148 | 0.130 | -0.038 to 0.297 | -0.017 to 0.276 | 0.4376 | effects at or above 0.30 excluded | 55 | -0.079 | 0.9997 | effects at or above 0.50 excluded | 91 | 0.196 | 0.2575 | not determined (MDC 0.40) |
| S1|french_north_america|h1|l0|d6 | French North America | 145 | 0.118 | -0.061 to 0.297 | -0.011 to 0.247 | 0.5301 | effects at or above 0.30 excluded | 52 | -0.059 | 1.0000 | effects at or above 0.50 excluded | 91 | 0.166 | 0.4286 | not determined (MDC 0.40) |
| S1|french_north_america|h3|l0|d1 | French North America | 148 | 0.160 | -0.049 to 0.368 | -0.011 to 0.330 | 0.4119 | not determined (MDC 0.35) | 55 | -0.082 | 0.9997 | effects at or above 0.55 excluded | 89 | 0.246 | 0.2478 | not determined (MDC 0.45) |
| S1|french_north_america|h3|l0|d3 | French North America | 146 | 0.242 | -0.065 to 0.548 | 0.065 to 0.418 | 0.3347 | not determined (MDC 0.50) | 53 | -0.149 | 0.9991 | effects at or above 0.75 excluded | 89 | 0.373 | 0.1542 | not determined (MDC 0.60) |
| S1|french_north_america|h3|l0|d6 | French North America | 143 | 0.267 | -0.093 to 0.626 | 0.076 to 0.457 | 0.3066 | not determined (MDC 0.55) | 50 | -0.033 | 1.0000 | effects at or above 0.80 excluded | 89 | 0.359 | 0.2454 | not determined (MDC 0.65) |
| S1|french_north_america|h6|l0|d1 | French North America | 145 | 0.170 | -0.091 to 0.431 | -0.026 to 0.366 | 0.4969 | effects at or above 0.45 excluded | 52 | -0.077 | 1.0000 | effects at or above 0.60 excluded | 86 | 0.243 | 0.4179 | not determined (MDC 0.55) |
| S1|french_north_america|h6|l0|d3 | French North America | 143 | 0.316 | -0.109 to 0.740 | 0.090 to 0.541 | 0.2806 | not determined (MDC 0.60) | 50 | -0.048 | 1.0000 | effects at or above 0.90 excluded | 86 | 0.417 | 0.2474 | not determined (MDC 0.70) |
| S1|french_north_america|h6|l0|d6 | French North America | 140 | 0.433 | -0.089 to 0.956 | 0.213 to 0.654 | 0.1246 | not determined (MDC 0.70) | 47 | 0.145 | 0.9999 | effects at or above 0.95 excluded | 86 | 0.505 | 0.2209 | not determined (MDC 0.80) |
| S1|french_north_america|h12|l0|d1 | French North America | 139 | 0.300 | -0.004 to 0.604 | 0.128 to 0.472 | 0.0617 | not determined (MDC 0.45) | 46 | 0.061 | 1.0000 | effects at or above 0.60 excluded | 80 | 0.368 | 0.1802 | not determined (MDC 0.60) |
| S1|french_north_america|h12|l0|d3 | French North America | 137 | 0.442 | -0.035 to 0.920 | 0.225 to 0.660 | 0.1083 | not determined (MDC 0.70) | 44 | 0.164 | 0.9996 | effects at or above 0.85 excluded | 80 | 0.528 | 0.2759 | not determined (MDC 0.90) |
| S1|french_north_america|h12|l0|d6 | French North America | 134 | 0.523 | -0.036 to 1.081 | 0.324 to 0.721 | 0.1246 | not determined (MDC 0.80) | 41 | 0.373 | 0.9558 | not determined (MDC not reached) | 80 | 0.556 | 0.4178 | not determined (MDC not reached) |

<!-- file:research/phase2/v2/protocol.toml --> <!-- cell:03_secondary/c04 --> <!-- cell:03_secondary/c03 --> <!-- cell:01_panel/c02 -->

## Appendix C: family S2, every cell

Every cell of family S2 (every predictor at lags 1 to 6).

French US is a stand-in for the S&P 500, not the S&P 500.
| Family|Target|Horizon|Lag|Predictor | Target name | N, full | r, full | Hodrick 95% interval on r, full | Newey-West 95% interval on r, full (known to over-reject) | Adjusted p, full | Label, full | N, in sample | r, in sample | Adjusted p, in sample | Label, in sample | N, out of sample | r, out of sample | Adjusted p, out of sample | Label, out of sample |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| S2|french_us|h1|l1|level | French US (stand-in) | 150 | 0.095 | -0.062 to 0.252 | -0.042 to 0.232 | 0.9791 | effects at or above 0.35 excluded | 57 | 0.129 | 1.0000 | effects at or above 0.55 excluded | 90 | 0.097 | 0.9988 | effects at or above 0.45 excluded |
| S2|french_us|h1|l1|d1 | French US (stand-in) | 149 | 0.115 | -0.006 to 0.236 | -0.006 to 0.236 | 0.9777 | effects at or above 0.40 excluded | 56 | 0.041 | 1.0000 | effects at or above 0.60 excluded | 90 | 0.140 | 0.9888 | effects at or above 0.55 excluded |
| S2|french_us|h1|l1|d3 | French US (stand-in) | 147 | 0.166 | -0.005 to 0.338 | 0.055 to 0.277 | 0.5283 | effects at or above 0.40 excluded | 54 | -0.052 | 1.0000 | effects at or above 0.60 excluded | 90 | 0.239 | 0.3360 | not determined (MDC 0.45) |
| S2|french_us|h1|l1|d6 | French US (stand-in) | 144 | 0.160 | -0.033 to 0.354 | 0.051 to 0.270 | 0.6097 | effects at or above 0.40 excluded | 51 | -0.013 | 1.0000 | effects at or above 0.60 excluded | 90 | 0.216 | 0.4766 | not determined (MDC 0.45) |
| S2|french_us|h1|l2|level | French US (stand-in) | 149 | 0.061 | -0.100 to 0.222 | -0.083 to 0.204 | 0.9995 | effects at or above 0.35 excluded | 56 | 0.123 | 1.0000 | effects at or above 0.60 excluded | 89 | 0.063 | 1.0000 | effects at or above 0.45 excluded |
| S2|french_us|h1|l2|d1 | French US (stand-in) | 148 | 0.070 | -0.093 to 0.234 | -0.066 to 0.207 | 0.9995 | effects at or above 0.40 excluded | 55 | -0.180 | 0.9993 | effects at or above 0.65 excluded | 89 | 0.162 | 0.9594 | effects at or above 0.55 excluded |
| S2|french_us|h1|l2|d3 | French US (stand-in) | 146 | 0.079 | -0.097 to 0.255 | -0.060 to 0.218 | 0.9983 | effects at or above 0.40 excluded | 53 | -0.134 | 1.0000 | effects at or above 0.60 excluded | 89 | 0.149 | 0.9662 | effects at or above 0.50 excluded |
| S2|french_us|h1|l2|d6 | French US (stand-in) | 143 | 0.133 | -0.062 to 0.327 | 0.008 to 0.257 | 0.8640 | effects at or above 0.40 excluded | 50 | 0.013 | 1.0000 | effects at or above 0.60 excluded | 89 | 0.172 | 0.8473 | effects at or above 0.45 excluded |
| S2|french_us|h1|l3|level | French US (stand-in) | 148 | 0.037 | -0.127 to 0.200 | -0.109 to 0.183 | 1.0000 | effects at or above 0.35 excluded | 55 | 0.193 | 0.9937 | effects at or above 0.60 excluded | 88 | -0.005 | 1.0000 | effects at or above 0.45 excluded |
| S2|french_us|h1|l3|d1 | French US (stand-in) | 147 | 0.121 | -0.065 to 0.308 | 0.000 to 0.243 | 0.9666 | effects at or above 0.40 excluded | 54 | 0.042 | 1.0000 | effects at or above 0.65 excluded | 88 | 0.150 | 0.9763 | effects at or above 0.55 excluded |
| S2|french_us|h1|l3|d3 | French US (stand-in) | 145 | 0.049 | -0.129 to 0.227 | -0.087 to 0.186 | 1.0000 | effects at or above 0.40 excluded | 52 | -0.026 | 1.0000 | effects at or above 0.65 excluded | 88 | 0.066 | 1.0000 | effects at or above 0.50 excluded |
| S2|french_us|h1|l3|d6 | French US (stand-in) | 142 | 0.153 | -0.040 to 0.346 | 0.042 to 0.263 | 0.6690 | effects at or above 0.40 excluded | 49 | 0.133 | 1.0000 | effects at or above 0.60 excluded | 88 | 0.160 | 0.9005 | effects at or above 0.45 excluded |
| S2|french_us|h1|l4|level | French US (stand-in) | 147 | -0.006 | -0.169 to 0.158 | -0.156 to 0.145 | 1.0000 | effects at or above 0.35 excluded | 54 | 0.148 | 0.9999 | effects at or above 0.60 excluded | 87 | -0.035 | 1.0000 | effects at or above 0.45 excluded |
| S2|french_us|h1|l4|d1 | French US (stand-in) | 146 | -0.046 | -0.208 to 0.115 | -0.195 to 0.102 | 1.0000 | effects at or above 0.45 excluded | 53 | -0.109 | 1.0000 | effects at or above 0.65 excluded | 87 | -0.030 | 1.0000 | effects at or above 0.55 excluded |
| S2|french_us|h1|l4|d3 | French US (stand-in) | 144 | 0.085 | -0.119 to 0.289 | -0.063 to 0.233 | 0.9958 | effects at or above 0.40 excluded | 51 | 0.049 | 1.0000 | effects at or above 0.60 excluded | 87 | 0.096 | 0.9992 | effects at or above 0.45 excluded |
| S2|french_us|h1|l4|d6 | French US (stand-in) | 141 | 0.118 | -0.060 to 0.296 | 0.005 to 0.231 | 0.9146 | effects at or above 0.35 excluded | 48 | 0.120 | 1.0000 | effects at or above 0.60 excluded | 87 | 0.129 | 0.9777 | effects at or above 0.45 excluded |
| S2|french_us|h1|l5|level | French US (stand-in) | 146 | 0.016 | -0.152 to 0.184 | -0.137 to 0.169 | 1.0000 | effects at or above 0.35 excluded | 53 | 0.245 | 0.8751 | effects at or above 0.60 excluded | 86 | -0.026 | 1.0000 | effects at or above 0.45 excluded |
| S2|french_us|h1|l5|d1 | French US (stand-in) | 145 | 0.020 | -0.126 to 0.166 | -0.121 to 0.161 | 1.0000 | effects at or above 0.45 excluded | 52 | 0.034 | 1.0000 | effects at or above 0.65 excluded | 86 | 0.005 | 1.0000 | effects at or above 0.55 excluded |
| S2|french_us|h1|l5|d3 | French US (stand-in) | 143 | 0.121 | -0.065 to 0.308 | -0.014 to 0.257 | 0.9232 | effects at or above 0.40 excluded | 50 | 0.144 | 1.0000 | effects at or above 0.60 excluded | 86 | 0.117 | 0.9936 | effects at or above 0.50 excluded |
| S2|french_us|h1|l5|d6 | French US (stand-in) | 140 | 0.163 | -0.021 to 0.346 | 0.057 to 0.268 | 0.5708 | effects at or above 0.40 excluded | 47 | 0.197 | 0.9951 | effects at or above 0.60 excluded | 86 | 0.167 | 0.8745 | effects at or above 0.50 excluded |
| S2|french_us|h1|l6|level | French US (stand-in) | 145 | 0.003 | -0.171 to 0.177 | -0.164 to 0.170 | 1.0000 | effects at or above 0.35 excluded | 52 | 0.181 | 0.9978 | effects at or above 0.60 excluded | 85 | -0.036 | 1.0000 | effects at or above 0.45 excluded |
| S2|french_us|h1|l6|d1 | French US (stand-in) | 144 | 0.181 | -0.087 to 0.449 | 0.013 to 0.349 | 0.6171 | effects at or above 0.45 excluded | 51 | 0.147 | 1.0000 | effects at or above 0.65 excluded | 85 | 0.207 | 0.8008 | not determined (MDC 0.55) |
| S2|french_us|h1|l6|d3 | French US (stand-in) | 142 | 0.186 | -0.004 to 0.375 | 0.065 to 0.306 | 0.3426 | effects at or above 0.40 excluded | 49 | 0.222 | 0.9733 | effects at or above 0.60 excluded | 85 | 0.184 | 0.7986 | effects at or above 0.50 excluded |
| S2|french_us|h1|l6|d6 | French US (stand-in) | 139 | 0.173 | -0.009 to 0.356 | 0.059 to 0.287 | 0.4875 | effects at or above 0.40 excluded | 46 | 0.214 | 0.9900 | effects at or above 0.60 excluded | 85 | 0.183 | 0.8008 | effects at or above 0.50 excluded |
| S2|french_us|h3|l1|level | French US (stand-in) | 148 | 0.129 | -0.185 to 0.443 | -0.077 to 0.335 | 0.9985 | effects at or above 0.60 excluded | 55 | 0.206 | 1.0000 | effects at or above 0.90 excluded | 88 | 0.105 | 1.0000 | effects at or above 0.80 excluded |
| S2|french_us|h3|l1|d1 | French US (stand-in) | 147 | 0.202 | -0.010 to 0.414 | 0.082 to 0.322 | 0.5041 | effects at or above 0.45 excluded | 54 | -0.057 | 1.0000 | effects at or above 0.65 excluded | 88 | 0.298 | 0.3185 | not determined (MDC 0.55) |
| S2|french_us|h3|l1|d3 | French US (stand-in) | 145 | 0.195 | -0.123 to 0.514 | 0.024 to 0.367 | 0.9481 | effects at or above 0.60 excluded | 52 | -0.130 | 1.0000 | effects at or above 0.90 excluded | 88 | 0.303 | 0.8313 | effects at or above 0.75 excluded |
| S2|french_us|h3|l1|d6 | French US (stand-in) | 142 | 0.297 | -0.078 to 0.672 | 0.118 to 0.476 | 0.5398 | not determined (MDC 0.65) | 49 | 0.077 | 1.0000 | effects at or above 0.95 excluded | 88 | 0.367 | 0.6001 | not determined (MDC 0.75) |
| S2|french_us|h3|l2|level | French US (stand-in) | 147 | 0.063 | -0.253 to 0.378 | -0.160 to 0.286 | 1.0000 | effects at or above 0.60 excluded | 54 | 0.218 | 1.0000 | effects at or above 0.90 excluded | 87 | 0.018 | 1.0000 | effects at or above 0.80 excluded |
| S2|french_us|h3|l2|d1 | French US (stand-in) | 146 | 0.097 | -0.120 to 0.315 | -0.029 to 0.224 | 0.9978 | effects at or above 0.45 excluded | 53 | -0.160 | 1.0000 | effects at or above 0.65 excluded | 87 | 0.189 | 0.9591 | effects at or above 0.60 excluded |
| S2|french_us|h3|l2|d3 | French US (stand-in) | 144 | 0.142 | -0.181 to 0.465 | -0.037 to 0.321 | 0.9962 | effects at or above 0.60 excluded | 51 | -0.070 | 1.0000 | effects at or above 0.90 excluded | 87 | 0.207 | 0.9923 | effects at or above 0.75 excluded |
| S2|french_us|h3|l2|d6 | French US (stand-in) | 141 | 0.270 | -0.091 to 0.632 | 0.094 to 0.446 | 0.6660 | not determined (MDC 0.60) | 48 | 0.144 | 1.0000 | effects at or above 0.90 excluded | 87 | 0.308 | 0.8438 | effects at or above 0.80 excluded |
| S2|french_us|h3|l3|level | French US (stand-in) | 146 | 0.033 | -0.288 to 0.353 | -0.209 to 0.274 | 1.0000 | effects at or above 0.60 excluded | 53 | 0.300 | 0.9978 | effects at or above 0.85 excluded | 86 | -0.041 | 1.0000 | effects at or above 0.80 excluded |
| S2|french_us|h3|l3|d1 | French US (stand-in) | 145 | 0.064 | -0.156 to 0.284 | -0.085 to 0.213 | 0.9999 | effects at or above 0.45 excluded | 52 | -0.013 | 1.0000 | effects at or above 0.70 excluded | 86 | 0.084 | 1.0000 | effects at or above 0.60 excluded |
| S2|french_us|h3|l3|d3 | French US (stand-in) | 143 | 0.170 | -0.162 to 0.502 | -0.003 to 0.344 | 0.9818 | effects at or above 0.60 excluded | 50 | 0.099 | 1.0000 | effects at or above 0.90 excluded | 86 | 0.184 | 0.9964 | effects at or above 0.75 excluded |
| S2|french_us|h3|l3|d6 | French US (stand-in) | 140 | 0.290 | -0.063 to 0.643 | 0.126 to 0.454 | 0.5357 | not determined (MDC 0.60) | 47 | 0.247 | 1.0000 | effects at or above 0.90 excluded | 86 | 0.302 | 0.8626 | not determined (MDC 0.75) |
| S2|french_us|h3|l4|level | French US (stand-in) | 145 | 0.010 | -0.319 to 0.339 | -0.255 to 0.275 | 1.0000 | effects at or above 0.65 excluded | 52 | 0.288 | 0.9985 | effects at or above 0.85 excluded | 85 | -0.062 | 1.0000 | effects at or above 0.80 excluded |
| S2|french_us|h3|l4|d1 | French US (stand-in) | 144 | 0.102 | -0.149 to 0.354 | -0.029 to 0.233 | 0.9958 | effects at or above 0.45 excluded | 51 | 0.043 | 1.0000 | effects at or above 0.70 excluded | 85 | 0.118 | 0.9992 | effects at or above 0.55 excluded |
| S2|french_us|h3|l4|d3 | French US (stand-in) | 142 | 0.262 | -0.099 to 0.622 | 0.089 to 0.435 | 0.6097 | not determined (MDC 0.60) | 49 | 0.247 | 1.0000 | effects at or above 0.90 excluded | 85 | 0.263 | 0.9153 | not determined (MDC 0.75) |
| S2|french_us|h3|l4|d6 | French US (stand-in) | 139 | 0.301 | -0.043 to 0.645 | 0.147 to 0.455 | 0.4749 | not determined (MDC 0.60) | 46 | 0.280 | 0.9996 | effects at or above 0.90 excluded | 85 | 0.314 | 0.8328 | effects at or above 0.80 excluded |
| S2|french_us|h3|l5|level | French US (stand-in) | 144 | -0.018 | -0.344 to 0.307 | -0.300 to 0.263 | 1.0000 | effects at or above 0.65 excluded | 51 | 0.291 | 0.9986 | effects at or above 0.90 excluded | 84 | -0.102 | 1.0000 | effects at or above 0.80 excluded |
| S2|french_us|h3|l5|d1 | French US (stand-in) | 143 | 0.154 | -0.077 to 0.384 | 0.031 to 0.277 | 0.8909 | effects at or above 0.45 excluded | 50 | 0.154 | 1.0000 | effects at or above 0.65 excluded | 84 | 0.146 | 0.9929 | effects at or above 0.55 excluded |
| S2|french_us|h3|l5|d3 | French US (stand-in) | 141 | 0.271 | -0.028 to 0.571 | 0.118 to 0.425 | 0.5528 | effects at or above 0.60 excluded | 48 | 0.280 | 0.9989 | effects at or above 0.85 excluded | 84 | 0.268 | 0.9153 | effects at or above 0.75 excluded |
| S2|french_us|h3|l5|d6 | French US (stand-in) | 138 | 0.285 | -0.029 to 0.598 | 0.137 to 0.432 | 0.6099 | effects at or above 0.65 excluded | 45 | 0.286 | 0.9999 | effects at or above 0.95 excluded | 84 | 0.293 | 0.9073 | effects at or above 0.80 excluded |
| S2|french_us|h3|l6|level | French US (stand-in) | 143 | -0.069 | -0.402 to 0.263 | -0.348 to 0.209 | 1.0000 | effects at or above 0.65 excluded | 50 | 0.190 | 1.0000 | effects at or above 0.90 excluded | 83 | -0.148 | 0.9998 | effects at or above 0.80 excluded |
| S2|french_us|h3|l6|d1 | French US (stand-in) | 142 | 0.231 | -0.003 to 0.464 | 0.125 to 0.337 | 0.2826 | not determined (MDC 0.45) | 49 | 0.237 | 0.9832 | effects at or above 0.65 excluded | 83 | 0.232 | 0.7731 | effects at or above 0.60 excluded |
| S2|french_us|h3|l6|d3 | French US (stand-in) | 140 | 0.278 | 0.007 to 0.549 | 0.146 to 0.409 | 0.5620 | effects at or above 0.60 excluded | 47 | 0.279 | 0.9992 | effects at or above 0.90 excluded | 83 | 0.282 | 0.9037 | effects at or above 0.75 excluded |
| S2|french_us|h3|l6|d6 | French US (stand-in) | 137 | 0.247 | -0.048 to 0.542 | 0.096 to 0.397 | 0.8307 | effects at or above 0.65 excluded | 44 | 0.252 | 1.0000 | effects at or above 0.95 excluded | 83 | 0.255 | 0.9694 | effects at or above 0.80 excluded |
| S2|french_us|h6|l1|level | French US (stand-in) | 145 | 0.108 | -0.363 to 0.579 | -0.282 to 0.499 | 1.0000 | effects at or above 0.85 excluded | 52 | 0.319 | 0.9999 | not determined (MDC not reached) | 85 | 0.034 | 1.0000 | not determined (MDC not reached) |
| S2|french_us|h6|l1|d1 | French US (stand-in) | 144 | 0.234 | -0.047 to 0.515 | 0.084 to 0.384 | 0.5290 | not determined (MDC 0.50) | 51 | -0.014 | 1.0000 | effects at or above 0.75 excluded | 85 | 0.310 | 0.4847 | not determined (MDC 0.65) |
| S2|french_us|h6|l1|d3 | French US (stand-in) | 142 | 0.352 | -0.091 to 0.795 | 0.134 to 0.571 | 0.5014 | not determined (MDC 0.70) | 49 | 0.089 | 1.0000 | not determined (MDC not reached) | 85 | 0.424 | 0.6206 | not determined (MDC 0.90) |
| S2|french_us|h6|l1|d6 | French US (stand-in) | 139 | 0.461 | -0.063 to 0.984 | 0.249 to 0.672 | 0.2637 | not determined (MDC 0.80) | 46 | 0.249 | 1.0000 | not determined (MDC not reached) | 85 | 0.510 | 0.5652 | not determined (MDC not reached) |
| S2|french_us|h6|l2|level | French US (stand-in) | 144 | 0.035 | -0.433 to 0.504 | -0.378 to 0.448 | 1.0000 | effects at or above 0.85 excluded | 51 | 0.336 | 0.9999 | not determined (MDC not reached) | 84 | -0.061 | 1.0000 | not determined (MDC not reached) |
| S2|french_us|h6|l2|d1 | French US (stand-in) | 143 | 0.192 | -0.092 to 0.476 | 0.036 to 0.349 | 0.8299 | effects at or above 0.50 excluded | 50 | -0.008 | 1.0000 | effects at or above 0.75 excluded | 84 | 0.251 | 0.8437 | effects at or above 0.65 excluded |
| S2|french_us|h6|l2|d3 | French US (stand-in) | 141 | 0.319 | -0.108 to 0.747 | 0.107 to 0.531 | 0.6482 | not determined (MDC 0.70) | 48 | 0.149 | 1.0000 | not determined (MDC not reached) | 84 | 0.359 | 0.8591 | not determined (MDC 0.90) |
| S2|french_us|h6|l2|d6 | French US (stand-in) | 138 | 0.426 | -0.059 to 0.911 | 0.229 to 0.623 | 0.3930 | not determined (MDC 0.80) | 45 | 0.325 | 1.0000 | not determined (MDC not reached) | 84 | 0.448 | 0.7848 | not determined (MDC not reached) |
| S2|french_us|h6|l3|level | French US (stand-in) | 143 | -0.027 | -0.503 to 0.449 | -0.451 to 0.397 | 1.0000 | effects at or above 0.85 excluded | 50 | 0.325 | 0.9999 | not determined (MDC not reached) | 83 | -0.139 | 1.0000 | not determined (MDC not reached) |
| S2|french_us|h6|l3|d1 | French US (stand-in) | 142 | 0.228 | -0.053 to 0.510 | 0.088 to 0.369 | 0.5669 | not determined (MDC 0.50) | 49 | 0.176 | 1.0000 | effects at or above 0.75 excluded | 83 | 0.240 | 0.8797 | effects at or above 0.65 excluded |
| S2|french_us|h6|l3|d3 | French US (stand-in) | 140 | 0.347 | -0.070 to 0.763 | 0.154 to 0.539 | 0.4964 | not determined (MDC 0.70) | 47 | 0.283 | 1.0000 | not determined (MDC not reached) | 83 | 0.352 | 0.8706 | effects at or above 0.90 excluded |
| S2|french_us|h6|l3|d6 | French US (stand-in) | 137 | 0.412 | -0.050 to 0.873 | 0.228 to 0.596 | 0.4722 | not determined (MDC 0.80) | 44 | 0.380 | 0.9992 | not determined (MDC not reached) | 83 | 0.416 | 0.8711 | not determined (MDC not reached) |
| S2|french_us|h6|l4|level | French US (stand-in) | 142 | -0.101 | -0.589 to 0.387 | -0.536 to 0.335 | 1.0000 | effects at or above 0.85 excluded | 49 | 0.212 | 1.0000 | not determined (MDC not reached) | 82 | -0.202 | 0.9998 | not determined (MDC not reached) |
| S2|french_us|h6|l4|d1 | French US (stand-in) | 141 | 0.172 | -0.086 to 0.431 | 0.024 to 0.321 | 0.8876 | effects at or above 0.50 excluded | 48 | 0.090 | 1.0000 | effects at or above 0.75 excluded | 82 | 0.187 | 0.9792 | effects at or above 0.65 excluded |
| S2|french_us|h6|l4|d3 | French US (stand-in) | 139 | 0.359 | -0.049 to 0.767 | 0.174 to 0.544 | 0.4385 | not determined (MDC 0.70) | 46 | 0.283 | 1.0000 | not determined (MDC not reached) | 82 | 0.368 | 0.8391 | not determined (MDC 0.90) |
| S2|french_us|h6|l4|d6 | French US (stand-in) | 136 | 0.358 | -0.077 to 0.793 | 0.159 to 0.557 | 0.7195 | effects at or above 0.80 excluded | 43 | 0.353 | 0.9999 | not determined (MDC not reached) | 82 | 0.362 | 0.9580 | not determined (MDC not reached) |
| S2|french_us|h6|l5|level | French US (stand-in) | 141 | -0.154 | -0.659 to 0.350 | -0.600 to 0.291 | 0.9997 | effects at or above 0.85 excluded | 48 | 0.166 | 1.0000 | not determined (MDC not reached) | 81 | -0.253 | 0.9992 | not determined (MDC not reached) |
| S2|french_us|h6|l5|d1 | French US (stand-in) | 140 | 0.245 | -0.021 to 0.511 | 0.116 to 0.374 | 0.4492 | not determined (MDC 0.50) | 47 | 0.237 | 0.9979 | effects at or above 0.75 excluded | 81 | 0.239 | 0.8923 | effects at or above 0.65 excluded |
| S2|french_us|h6|l5|d3 | French US (stand-in) | 138 | 0.342 | -0.034 to 0.719 | 0.169 to 0.516 | 0.5713 | not determined (MDC 0.70) | 45 | 0.338 | 0.9996 | not determined (MDC not reached) | 81 | 0.344 | 0.9126 | effects at or above 0.90 excluded |
| S2|french_us|h6|l5|d6 | French US (stand-in) | 135 | 0.353 | -0.063 to 0.768 | 0.145 to 0.560 | 0.7600 | effects at or above 0.80 excluded | 42 | 0.435 | 0.9978 | not determined (MDC not reached) | 81 | 0.330 | 0.9824 | not determined (MDC not reached) |
| S2|french_us|h6|l6|level | French US (stand-in) | 140 | -0.230 | -0.752 to 0.293 | -0.661 to 0.202 | 0.9919 | effects at or above 0.85 excluded | 47 | 0.053 | 1.0000 | not determined (MDC not reached) | 80 | -0.322 | 0.9927 | not determined (MDC not reached) |
| S2|french_us|h6|l6|d1 | French US (stand-in) | 139 | 0.251 | -0.016 to 0.519 | 0.112 to 0.391 | 0.4216 | not determined (MDC 0.50) | 46 | 0.176 | 1.0000 | effects at or above 0.75 excluded | 80 | 0.268 | 0.7996 | effects at or above 0.65 excluded |
| S2|french_us|h6|l6|d3 | French US (stand-in) | 137 | 0.293 | -0.063 to 0.650 | 0.118 to 0.468 | 0.8280 | effects at or above 0.75 excluded | 44 | 0.287 | 1.0000 | not determined (MDC not reached) | 80 | 0.300 | 0.9755 | effects at or above 0.95 excluded |
| S2|french_us|h6|l6|d6 | French US (stand-in) | 134 | 0.283 | -0.105 to 0.671 | 0.070 to 0.496 | 0.9408 | effects at or above 0.80 excluded | 41 | 0.409 | 0.9991 | not determined (MDC not reached) | 80 | 0.251 | 0.9991 | not determined (MDC not reached) |
| S2|french_us|h12|l1|level | French US (stand-in) | 139 | -0.142 | -0.767 to 0.482 | -0.675 to 0.390 | 1.0000 | not determined (MDC not reached) | 46 | 0.157 | 1.0000 | not determined (MDC not reached) | 79 | -0.259 | 1.0000 | not determined (MDC not reached) |
| S2|french_us|h12|l1|d1 | French US (stand-in) | 138 | 0.258 | -0.031 to 0.547 | 0.100 to 0.415 | 0.4998 | effects at or above 0.55 excluded | 45 | 0.131 | 1.0000 | effects at or above 0.70 excluded | 79 | 0.314 | 0.7910 | effects at or above 0.75 excluded |
| S2|french_us|h12|l1|d3 | French US (stand-in) | 136 | 0.393 | -0.066 to 0.852 | 0.176 to 0.610 | 0.5500 | not determined (MDC 0.80) | 43 | 0.189 | 1.0000 | not determined (MDC not reached) | 79 | 0.451 | 0.8715 | not determined (MDC not reached) |
| S2|french_us|h12|l1|d6 | French US (stand-in) | 133 | 0.497 | -0.034 to 1.027 | 0.308 to 0.686 | 0.4693 | not determined (MDC 0.90) | 40 | 0.474 | 0.9943 | not determined (MDC not reached) | 79 | 0.503 | 0.9208 | not determined (MDC not reached) |
| S2|french_us|h12|l2|level | French US (stand-in) | 138 | -0.223 | -0.874 to 0.428 | -0.737 to 0.291 | 0.9995 | not determined (MDC not reached) | 45 | 0.088 | 1.0000 | not determined (MDC not reached) | 78 | -0.375 | 0.9988 | not determined (MDC not reached) |
| S2|french_us|h12|l2|d1 | French US (stand-in) | 137 | 0.246 | -0.048 to 0.540 | 0.085 to 0.406 | 0.6008 | effects at or above 0.55 excluded | 44 | 0.079 | 1.0000 | effects at or above 0.70 excluded | 78 | 0.293 | 0.8765 | effects at or above 0.75 excluded |
| S2|french_us|h12|l2|d3 | French US (stand-in) | 135 | 0.383 | -0.057 to 0.824 | 0.186 to 0.580 | 0.5852 | not determined (MDC 0.80) | 42 | 0.297 | 1.0000 | not determined (MDC not reached) | 78 | 0.398 | 0.9480 | not determined (MDC not reached) |
| S2|french_us|h12|l2|d6 | French US (stand-in) | 132 | 0.464 | -0.036 to 0.964 | 0.288 to 0.640 | 0.5903 | not determined (MDC 0.90) | 39 | 0.503 | 0.9919 | not determined (MDC not reached) | 78 | 0.447 | 0.9693 | not determined (MDC not reached) |
| S2|french_us|h12|l3|level | French US (stand-in) | 137 | -0.301 | -0.981 to 0.380 | -0.782 to 0.180 | 0.9951 | not determined (MDC not reached) | 44 | 0.041 | 1.0000 | not determined (MDC not reached) | 77 | -0.476 | 0.9842 | not determined (MDC not reached) |
| S2|french_us|h12|l3|d1 | French US (stand-in) | 136 | 0.223 | -0.052 to 0.498 | 0.079 to 0.366 | 0.7230 | effects at or above 0.55 excluded | 43 | 0.137 | 1.0000 | effects at or above 0.75 excluded | 77 | 0.240 | 0.9693 | effects at or above 0.75 excluded |
| S2|french_us|h12|l3|d3 | French US (stand-in) | 134 | 0.369 | -0.048 to 0.786 | 0.207 to 0.531 | 0.6292 | effects at or above 0.80 excluded | 41 | 0.393 | 0.9943 | not determined (MDC not reached) | 77 | 0.354 | 0.9792 | not determined (MDC not reached) |
| S2|french_us|h12|l3|d6 | French US (stand-in) | 131 | 0.420 | -0.048 to 0.888 | 0.244 to 0.596 | 0.7494 | effects at or above 0.90 excluded | 38 | 0.539 | 0.9846 | not determined (MDC not reached) | 77 | 0.391 | 0.9922 | not determined (MDC not reached) |
| S2|french_us|h12|l4|level | French US (stand-in) | 136 | -0.370 | -1.080 to 0.340 | -0.806 to 0.065 | 0.9742 | not determined (MDC not reached) | 43 | -0.031 | 1.0000 | not determined (MDC not reached) | 76 | -0.547 | 0.9551 | not determined (MDC not reached) |
| S2|french_us|h12|l4|d1 | French US (stand-in) | 135 | 0.242 | -0.017 to 0.502 | 0.118 to 0.367 | 0.5952 | effects at or above 0.55 excluded | 42 | 0.339 | 0.8474 | effects at or above 0.75 excluded | 76 | 0.212 | 0.9904 | effects at or above 0.75 excluded |
| S2|french_us|h12|l4|d3 | French US (stand-in) | 133 | 0.395 | -0.006 to 0.795 | 0.254 to 0.536 | 0.5294 | effects at or above 0.80 excluded | 40 | 0.545 | 0.7726 | not determined (MDC not reached) | 76 | 0.357 | 0.9792 | not determined (MDC not reached) |
| S2|french_us|h12|l4|d6 | French US (stand-in) | 130 | 0.363 | -0.080 to 0.806 | 0.173 to 0.553 | 0.9058 | effects at or above 0.95 excluded | 37 | 0.593 | 0.9562 | not determined (MDC not reached) | 76 | 0.318 | 0.9992 | not determined (MDC not reached) |
| S2|french_us|h12|l5|level | French US (stand-in) | 135 | -0.443 | -1.182 to 0.296 | -0.831 to -0.055 | 0.9068 | not determined (MDC not reached) | 42 | -0.173 | 1.0000 | not determined (MDC not reached) | 75 | -0.614 | 0.9059 | not determined (MDC not reached) |
| S2|french_us|h12|l5|d1 | French US (stand-in) | 134 | 0.220 | -0.033 to 0.472 | 0.098 to 0.341 | 0.7436 | effects at or above 0.55 excluded | 41 | 0.270 | 0.9942 | effects at or above 0.80 excluded | 75 | 0.207 | 0.9932 | effects at or above 0.75 excluded |
| S2|french_us|h12|l5|d3 | French US (stand-in) | 132 | 0.350 | -0.023 to 0.723 | 0.208 to 0.493 | 0.7381 | effects at or above 0.80 excluded | 39 | 0.468 | 0.9719 | not determined (MDC not reached) | 75 | 0.315 | 0.9949 | not determined (MDC not reached) |
| S2|french_us|h12|l5|d6 | French US (stand-in) | 129 | 0.283 | -0.146 to 0.712 | 0.071 to 0.495 | 0.9865 | effects at or above 0.95 excluded | 36 | 0.506 | 0.9951 | not determined (MDC not reached) | 75 | 0.239 | 1.0000 | not determined (MDC not reached) |
| S2|french_us|h12|l6|level | French US (stand-in) | 134 | -0.510 | -1.273 to 0.253 | -0.841 to -0.179 | 0.7748 | not determined (MDC not reached) | 41 | -0.304 | 1.0000 | not determined (MDC not reached) | 74 | -0.675 | 0.8317 | not determined (MDC not reached) |
| S2|french_us|h12|l6|d1 | French US (stand-in) | 133 | 0.266 | 0.022 to 0.510 | 0.145 to 0.388 | 0.4482 | effects at or above 0.55 excluded | 40 | 0.416 | 0.5478 | not determined (MDC 0.75) | 74 | 0.246 | 0.9696 | effects at or above 0.80 excluded |
| S2|french_us|h12|l6|d3 | French US (stand-in) | 131 | 0.292 | -0.058 to 0.642 | 0.119 to 0.465 | 0.9208 | effects at or above 0.80 excluded | 38 | 0.420 | 0.9948 | not determined (MDC not reached) | 74 | 0.268 | 0.9992 | not determined (MDC not reached) |
| S2|french_us|h12|l6|d6 | French US (stand-in) | 128 | 0.206 | -0.216 to 0.627 | -0.015 to 0.426 | 0.9989 | effects at or above 0.95 excluded | 35 | 0.490 | 0.9979 | not determined (MDC not reached) | 74 | 0.148 | 1.0000 | not determined (MDC not reached) |
| S2|french_developed|h1|l1|level | French Developed | 150 | 0.092 | -0.067 to 0.251 | -0.051 to 0.236 | 0.9888 | effects at or above 0.40 excluded | 57 | 0.091 | 1.0000 | effects at or above 0.60 excluded | 90 | 0.095 | 0.9991 | effects at or above 0.45 excluded |
| S2|french_developed|h1|l1|d1 | French Developed | 149 | 0.109 | -0.013 to 0.231 | -0.003 to 0.220 | 0.9869 | effects at or above 0.40 excluded | 56 | 0.068 | 1.0000 | effects at or above 0.60 excluded | 90 | 0.118 | 0.9984 | effects at or above 0.55 excluded |
| S2|french_developed|h1|l1|d3 | French Developed | 147 | 0.161 | -0.005 to 0.328 | 0.052 to 0.271 | 0.6294 | effects at or above 0.40 excluded | 54 | -0.002 | 1.0000 | effects at or above 0.60 excluded | 90 | 0.210 | 0.5875 | effects at or above 0.50 excluded |
| S2|french_developed|h1|l1|d6 | French Developed | 144 | 0.155 | -0.042 to 0.352 | 0.034 to 0.276 | 0.7102 | effects at or above 0.40 excluded | 51 | -0.028 | 1.0000 | effects at or above 0.65 excluded | 90 | 0.210 | 0.5535 | not determined (MDC 0.45) |
| S2|french_developed|h1|l2|level | French Developed | 149 | 0.058 | -0.105 to 0.221 | -0.092 to 0.207 | 0.9997 | effects at or above 0.40 excluded | 56 | 0.057 | 1.0000 | effects at or above 0.60 excluded | 89 | 0.067 | 1.0000 | effects at or above 0.45 excluded |
| S2|french_developed|h1|l2|d1 | French Developed | 148 | 0.071 | -0.082 to 0.224 | -0.061 to 0.202 | 0.9995 | effects at or above 0.40 excluded | 55 | -0.105 | 1.0000 | effects at or above 0.65 excluded | 89 | 0.131 | 0.9942 | effects at or above 0.55 excluded |
| S2|french_developed|h1|l2|d3 | French Developed | 146 | 0.084 | -0.084 to 0.252 | -0.050 to 0.217 | 0.9974 | effects at or above 0.40 excluded | 53 | -0.105 | 1.0000 | effects at or above 0.60 excluded | 89 | 0.142 | 0.9786 | effects at or above 0.50 excluded |
| S2|french_developed|h1|l2|d6 | French Developed | 143 | 0.121 | -0.076 to 0.319 | -0.020 to 0.263 | 0.9399 | effects at or above 0.40 excluded | 50 | -0.023 | 1.0000 | effects at or above 0.65 excluded | 89 | 0.166 | 0.8906 | effects at or above 0.50 excluded |
| S2|french_developed|h1|l3|level | French Developed | 148 | 0.033 | -0.134 to 0.200 | -0.121 to 0.187 | 1.0000 | effects at or above 0.40 excluded | 55 | 0.088 | 1.0000 | effects at or above 0.60 excluded | 88 | 0.011 | 1.0000 | effects at or above 0.45 excluded |
| S2|french_developed|h1|l3|d1 | French Developed | 147 | 0.118 | -0.061 to 0.297 | 0.001 to 0.235 | 0.9743 | effects at or above 0.45 excluded | 54 | 0.027 | 1.0000 | effects at or above 0.65 excluded | 88 | 0.148 | 0.9798 | effects at or above 0.55 excluded |
| S2|french_developed|h1|l3|d3 | French Developed | 145 | 0.041 | -0.135 to 0.217 | -0.097 to 0.178 | 1.0000 | effects at or above 0.40 excluded | 52 | -0.078 | 1.0000 | effects at or above 0.65 excluded | 88 | 0.070 | 1.0000 | effects at or above 0.50 excluded |
| S2|french_developed|h1|l3|d6 | French Developed | 142 | 0.138 | -0.060 to 0.336 | 0.013 to 0.263 | 0.8486 | effects at or above 0.40 excluded | 49 | 0.060 | 1.0000 | effects at or above 0.65 excluded | 88 | 0.162 | 0.9037 | effects at or above 0.50 excluded |
| S2|french_developed|h1|l4|level | French Developed | 147 | -0.007 | -0.174 to 0.159 | -0.165 to 0.151 | 1.0000 | effects at or above 0.40 excluded | 54 | 0.051 | 1.0000 | effects at or above 0.60 excluded | 87 | -0.020 | 1.0000 | effects at or above 0.45 excluded |
| S2|french_developed|h1|l4|d1 | French Developed | 146 | -0.034 | -0.188 to 0.120 | -0.181 to 0.113 | 1.0000 | effects at or above 0.45 excluded | 53 | -0.117 | 1.0000 | effects at or above 0.65 excluded | 87 | -0.011 | 1.0000 | effects at or above 0.55 excluded |
| S2|french_developed|h1|l4|d3 | French Developed | 144 | 0.083 | -0.135 to 0.301 | -0.078 to 0.243 | 0.9973 | effects at or above 0.40 excluded | 51 | -0.021 | 1.0000 | effects at or above 0.65 excluded | 87 | 0.116 | 0.9948 | effects at or above 0.50 excluded |
| S2|french_developed|h1|l4|d6 | French Developed | 141 | 0.105 | -0.084 to 0.293 | -0.020 to 0.229 | 0.9770 | effects at or above 0.40 excluded | 48 | 0.055 | 1.0000 | effects at or above 0.65 excluded | 87 | 0.129 | 0.9817 | effects at or above 0.50 excluded |
| S2|french_developed|h1|l5|level | French Developed | 146 | 0.010 | -0.159 to 0.180 | -0.148 to 0.168 | 1.0000 | effects at or above 0.40 excluded | 53 | 0.148 | 1.0000 | effects at or above 0.60 excluded | 86 | -0.019 | 1.0000 | effects at or above 0.50 excluded |
| S2|french_developed|h1|l5|d1 | French Developed | 145 | -0.005 | -0.158 to 0.149 | -0.142 to 0.133 | 1.0000 | effects at or above 0.45 excluded | 52 | -0.037 | 1.0000 | effects at or above 0.65 excluded | 86 | -0.005 | 1.0000 | effects at or above 0.55 excluded |
| S2|french_developed|h1|l5|d3 | French Developed | 143 | 0.103 | -0.100 to 0.306 | -0.057 to 0.263 | 0.9826 | effects at or above 0.40 excluded | 50 | 0.068 | 1.0000 | effects at or above 0.65 excluded | 86 | 0.114 | 0.9952 | effects at or above 0.50 excluded |
| S2|french_developed|h1|l5|d6 | French Developed | 140 | 0.152 | -0.046 to 0.351 | 0.030 to 0.275 | 0.7336 | effects at or above 0.40 excluded | 47 | 0.157 | 1.0000 | effects at or above 0.65 excluded | 86 | 0.162 | 0.9100 | effects at or above 0.50 excluded |
| S2|french_developed|h1|l6|level | French Developed | 145 | 0.009 | -0.167 to 0.186 | -0.163 to 0.182 | 1.0000 | effects at or above 0.40 excluded | 52 | 0.145 | 1.0000 | effects at or above 0.60 excluded | 85 | -0.027 | 1.0000 | effects at or above 0.50 excluded |
| S2|french_developed|h1|l6|d1 | French Developed | 144 | 0.193 | -0.107 to 0.492 | 0.003 to 0.382 | 0.5249 | not determined (MDC 0.45) | 51 | 0.111 | 1.0000 | effects at or above 0.65 excluded | 85 | 0.234 | 0.6220 | not determined (MDC 0.55) |
| S2|french_developed|h1|l6|d3 | French Developed | 142 | 0.173 | -0.029 to 0.375 | 0.034 to 0.312 | 0.5210 | effects at or above 0.40 excluded | 49 | 0.168 | 0.9999 | effects at or above 0.65 excluded | 85 | 0.183 | 0.8212 | effects at or above 0.50 excluded |
| S2|french_developed|h1|l6|d6 | French Developed | 139 | 0.182 | -0.016 to 0.379 | 0.044 to 0.319 | 0.4623 | effects at or above 0.40 excluded | 46 | 0.232 | 0.9859 | effects at or above 0.65 excluded | 85 | 0.185 | 0.8094 | effects at or above 0.50 excluded |
| S2|french_developed|h3|l1|level | French Developed | 148 | 0.120 | -0.190 to 0.431 | -0.105 to 0.345 | 0.9994 | effects at or above 0.65 excluded | 55 | 0.077 | 1.0000 | effects at or above 0.90 excluded | 88 | 0.116 | 1.0000 | effects at or above 0.80 excluded |
| S2|french_developed|h3|l1|d1 | French Developed | 147 | 0.190 | -0.010 to 0.390 | 0.068 to 0.311 | 0.6288 | effects at or above 0.45 excluded | 54 | -0.001 | 1.0000 | effects at or above 0.65 excluded | 88 | 0.256 | 0.5960 | effects at or above 0.55 excluded |
| S2|french_developed|h3|l1|d3 | French Developed | 145 | 0.184 | -0.116 to 0.485 | 0.017 to 0.352 | 0.9692 | effects at or above 0.60 excluded | 52 | -0.107 | 1.0000 | effects at or above 0.90 excluded | 88 | 0.277 | 0.9110 | effects at or above 0.75 excluded |
| S2|french_developed|h3|l1|d6 | French Developed | 142 | 0.270 | -0.104 to 0.645 | 0.062 to 0.479 | 0.7164 | effects at or above 0.65 excluded | 49 | -0.001 | 1.0000 | effects at or above 0.95 excluded | 88 | 0.356 | 0.6722 | not determined (MDC 0.80) |
| S2|french_developed|h3|l2|level | French Developed | 147 | 0.057 | -0.256 to 0.370 | -0.186 to 0.300 | 1.0000 | effects at or above 0.65 excluded | 54 | 0.051 | 1.0000 | effects at or above 0.90 excluded | 87 | 0.042 | 1.0000 | effects at or above 0.80 excluded |
| S2|french_developed|h3|l2|d1 | French Developed | 146 | 0.102 | -0.100 to 0.303 | -0.020 to 0.223 | 0.9966 | effects at or above 0.45 excluded | 53 | -0.119 | 1.0000 | effects at or above 0.65 excluded | 87 | 0.178 | 0.9754 | effects at or above 0.60 excluded |
| S2|french_developed|h3|l2|d3 | French Developed | 144 | 0.135 | -0.178 to 0.449 | -0.043 to 0.313 | 0.9978 | effects at or above 0.60 excluded | 51 | -0.124 | 1.0000 | effects at or above 0.90 excluded | 87 | 0.215 | 0.9884 | effects at or above 0.75 excluded |
| S2|french_developed|h3|l2|d6 | French Developed | 141 | 0.239 | -0.127 to 0.606 | 0.034 to 0.445 | 0.8526 | effects at or above 0.65 excluded | 48 | 0.034 | 1.0000 | effects at or above 0.95 excluded | 87 | 0.304 | 0.8718 | not determined (MDC 0.80) |
| S2|french_developed|h3|l3|level | French Developed | 146 | 0.026 | -0.292 to 0.343 | -0.233 to 0.285 | 1.0000 | effects at or above 0.65 excluded | 53 | 0.108 | 1.0000 | effects at or above 0.90 excluded | 86 | -0.016 | 1.0000 | effects at or above 0.80 excluded |
| S2|french_developed|h3|l3|d1 | French Developed | 145 | 0.053 | -0.159 to 0.264 | -0.089 to 0.194 | 1.0000 | effects at or above 0.45 excluded | 52 | -0.072 | 1.0000 | effects at or above 0.65 excluded | 86 | 0.088 | 1.0000 | effects at or above 0.60 excluded |
| S2|french_developed|h3|l3|d3 | French Developed | 143 | 0.148 | -0.192 to 0.488 | -0.038 to 0.334 | 0.9950 | effects at or above 0.60 excluded | 50 | -0.027 | 1.0000 | effects at or above 0.90 excluded | 86 | 0.197 | 0.9936 | effects at or above 0.75 excluded |
| S2|french_developed|h3|l3|d6 | French Developed | 140 | 0.259 | -0.106 to 0.624 | 0.071 to 0.447 | 0.7594 | effects at or above 0.65 excluded | 47 | 0.133 | 1.0000 | effects at or above 0.95 excluded | 86 | 0.298 | 0.8857 | effects at or above 0.80 excluded |
| S2|french_developed|h3|l4|level | French Developed | 145 | 0.010 | -0.315 to 0.334 | -0.268 to 0.288 | 1.0000 | effects at or above 0.65 excluded | 52 | 0.141 | 1.0000 | effects at or above 0.90 excluded | 85 | -0.040 | 1.0000 | effects at or above 0.80 excluded |
| S2|french_developed|h3|l4|d1 | French Developed | 144 | 0.099 | -0.163 to 0.361 | -0.031 to 0.229 | 0.9966 | effects at or above 0.45 excluded | 51 | -0.031 | 1.0000 | effects at or above 0.70 excluded | 85 | 0.140 | 0.9955 | effects at or above 0.60 excluded |
| S2|french_developed|h3|l4|d3 | French Developed | 142 | 0.236 | -0.147 to 0.618 | 0.029 to 0.443 | 0.7988 | not determined (MDC 0.60) | 49 | 0.116 | 1.0000 | effects at or above 0.90 excluded | 85 | 0.272 | 0.9005 | not determined (MDC 0.75) |
| S2|french_developed|h3|l4|d6 | French Developed | 139 | 0.285 | -0.079 to 0.648 | 0.098 to 0.472 | 0.6182 | effects at or above 0.65 excluded | 46 | 0.221 | 1.0000 | effects at or above 0.95 excluded | 85 | 0.309 | 0.8632 | effects at or above 0.80 excluded |
| S2|french_developed|h3|l5|level | French Developed | 144 | -0.013 | -0.328 to 0.302 | -0.300 to 0.273 | 1.0000 | effects at or above 0.65 excluded | 51 | 0.205 | 1.0000 | effects at or above 0.90 excluded | 84 | -0.087 | 1.0000 | effects at or above 0.80 excluded |
| S2|french_developed|h3|l5|d1 | French Developed | 143 | 0.130 | -0.116 to 0.376 | -0.018 to 0.277 | 0.9712 | effects at or above 0.45 excluded | 50 | 0.069 | 1.0000 | effects at or above 0.65 excluded | 84 | 0.144 | 0.9942 | effects at or above 0.60 excluded |
| S2|french_developed|h3|l5|d3 | French Developed | 141 | 0.236 | -0.079 to 0.550 | 0.051 to 0.420 | 0.8019 | effects at or above 0.60 excluded | 48 | 0.179 | 1.0000 | effects at or above 0.90 excluded | 84 | 0.253 | 0.9491 | effects at or above 0.75 excluded |
| S2|french_developed|h3|l5|d6 | French Developed | 138 | 0.282 | -0.049 to 0.613 | 0.096 to 0.468 | 0.6606 | effects at or above 0.65 excluded | 45 | 0.287 | 0.9999 | effects at or above 0.95 excluded | 84 | 0.284 | 0.9301 | effects at or above 0.80 excluded |
| S2|french_developed|h3|l6|level | French Developed | 143 | -0.050 | -0.367 to 0.268 | -0.330 to 0.231 | 1.0000 | effects at or above 0.65 excluded | 50 | 0.193 | 1.0000 | effects at or above 0.90 excluded | 83 | -0.131 | 1.0000 | effects at or above 0.80 excluded |
| S2|french_developed|h3|l6|d1 | French Developed | 142 | 0.214 | -0.030 to 0.458 | 0.090 to 0.337 | 0.4401 | not determined (MDC 0.45) | 49 | 0.174 | 0.9999 | effects at or above 0.65 excluded | 83 | 0.231 | 0.7948 | effects at or above 0.60 excluded |
| S2|french_developed|h3|l6|d3 | French Developed | 140 | 0.255 | -0.024 to 0.534 | 0.110 to 0.400 | 0.7270 | effects at or above 0.60 excluded | 47 | 0.236 | 1.0000 | effects at or above 0.90 excluded | 83 | 0.263 | 0.9431 | effects at or above 0.75 excluded |
| S2|french_developed|h3|l6|d6 | French Developed | 137 | 0.261 | -0.044 to 0.567 | 0.080 to 0.442 | 0.7878 | effects at or above 0.65 excluded | 44 | 0.310 | 0.9994 | effects at or above 0.95 excluded | 83 | 0.249 | 0.9764 | effects at or above 0.80 excluded |
| S2|french_developed|h6|l1|level | French Developed | 145 | 0.098 | -0.355 to 0.550 | -0.311 to 0.506 | 1.0000 | effects at or above 0.85 excluded | 52 | 0.051 | 1.0000 | not determined (MDC not reached) | 85 | 0.057 | 1.0000 | not determined (MDC not reached) |
| S2|french_developed|h6|l1|d1 | French Developed | 144 | 0.215 | -0.054 to 0.485 | 0.069 to 0.361 | 0.6529 | effects at or above 0.50 excluded | 51 | -0.028 | 1.0000 | effects at or above 0.75 excluded | 85 | 0.292 | 0.5909 | not determined (MDC 0.65) |
| S2|french_developed|h6|l1|d3 | French Developed | 142 | 0.313 | -0.114 to 0.740 | 0.082 to 0.544 | 0.6957 | not determined (MDC 0.70) | 49 | -0.013 | 1.0000 | not determined (MDC not reached) | 85 | 0.406 | 0.7005 | not determined (MDC 0.90) |
| S2|french_developed|h6|l1|d6 | French Developed | 139 | 0.416 | -0.107 to 0.939 | 0.169 to 0.663 | 0.4697 | not determined (MDC 0.80) | 46 | 0.106 | 1.0000 | not determined (MDC not reached) | 85 | 0.492 | 0.6431 | not determined (MDC not reached) |
| S2|french_developed|h6|l2|level | French Developed | 144 | 0.033 | -0.412 to 0.478 | -0.390 to 0.456 | 1.0000 | effects at or above 0.85 excluded | 51 | 0.085 | 1.0000 | not determined (MDC not reached) | 84 | -0.032 | 1.0000 | not determined (MDC not reached) |
| S2|french_developed|h6|l2|d1 | French Developed | 143 | 0.171 | -0.102 to 0.444 | 0.015 to 0.327 | 0.9169 | effects at or above 0.50 excluded | 50 | -0.045 | 1.0000 | effects at or above 0.75 excluded | 84 | 0.237 | 0.8943 | effects at or above 0.65 excluded |
| S2|french_developed|h6|l2|d3 | French Developed | 141 | 0.278 | -0.142 to 0.698 | 0.053 to 0.503 | 0.8475 | effects at or above 0.70 excluded | 48 | 0.001 | 1.0000 | not determined (MDC not reached) | 84 | 0.349 | 0.8889 | not determined (MDC 0.90) |
| S2|french_developed|h6|l2|d6 | French Developed | 138 | 0.389 | -0.100 to 0.879 | 0.153 to 0.625 | 0.5830 | not determined (MDC 0.80) | 45 | 0.202 | 1.0000 | not determined (MDC not reached) | 84 | 0.433 | 0.8293 | not determined (MDC not reached) |
| S2|french_developed|h6|l3|level | French Developed | 143 | -0.017 | -0.463 to 0.430 | -0.444 to 0.411 | 1.0000 | effects at or above 0.85 excluded | 50 | 0.130 | 1.0000 | not determined (MDC not reached) | 83 | -0.106 | 1.0000 | not determined (MDC not reached) |
| S2|french_developed|h6|l3|d1 | French Developed | 142 | 0.199 | -0.074 to 0.472 | 0.057 to 0.341 | 0.7809 | effects at or above 0.50 excluded | 49 | 0.055 | 1.0000 | effects at or above 0.75 excluded | 83 | 0.237 | 0.8927 | effects at or above 0.65 excluded |
| S2|french_developed|h6|l3|d3 | French Developed | 140 | 0.303 | -0.116 to 0.722 | 0.096 to 0.510 | 0.7394 | not determined (MDC 0.70) | 47 | 0.111 | 1.0000 | not determined (MDC not reached) | 83 | 0.343 | 0.8990 | not determined (MDC 0.90) |
| S2|french_developed|h6|l3|d6 | French Developed | 137 | 0.388 | -0.078 to 0.854 | 0.165 to 0.611 | 0.6013 | not determined (MDC 0.80) | 44 | 0.296 | 1.0000 | not determined (MDC not reached) | 83 | 0.403 | 0.9037 | not determined (MDC not reached) |
| S2|french_developed|h6|l4|level | French Developed | 142 | -0.075 | -0.528 to 0.378 | -0.508 to 0.358 | 1.0000 | effects at or above 0.85 excluded | 49 | 0.123 | 1.0000 | not determined (MDC not reached) | 82 | -0.169 | 1.0000 | not determined (MDC not reached) |
| S2|french_developed|h6|l4|d1 | French Developed | 141 | 0.149 | -0.110 to 0.408 | 0.007 to 0.292 | 0.9653 | effects at or above 0.50 excluded | 48 | -0.002 | 1.0000 | effects at or above 0.75 excluded | 82 | 0.184 | 0.9837 | effects at or above 0.65 excluded |
| S2|french_developed|h6|l4|d3 | French Developed | 139 | 0.331 | -0.088 to 0.750 | 0.118 to 0.544 | 0.6072 | not determined (MDC 0.70) | 46 | 0.180 | 1.0000 | not determined (MDC not reached) | 82 | 0.358 | 0.8701 | not determined (MDC 0.90) |
| S2|french_developed|h6|l4|d6 | French Developed | 136 | 0.354 | -0.088 to 0.795 | 0.119 to 0.588 | 0.7519 | effects at or above 0.80 excluded | 43 | 0.337 | 1.0000 | not determined (MDC not reached) | 82 | 0.352 | 0.9680 | not determined (MDC not reached) |
| S2|french_developed|h6|l5|level | French Developed | 141 | -0.114 | -0.581 to 0.353 | -0.553 to 0.325 | 1.0000 | effects at or above 0.85 excluded | 48 | 0.176 | 1.0000 | not determined (MDC not reached) | 81 | -0.220 | 0.9997 | not determined (MDC not reached) |
| S2|french_developed|h6|l5|d1 | French Developed | 140 | 0.220 | -0.054 to 0.494 | 0.089 to 0.351 | 0.6390 | effects at or above 0.50 excluded | 47 | 0.158 | 1.0000 | effects at or above 0.75 excluded | 81 | 0.228 | 0.9252 | effects at or above 0.65 excluded |
| S2|french_developed|h6|l5|d3 | French Developed | 138 | 0.329 | -0.057 to 0.715 | 0.122 to 0.536 | 0.6439 | not determined (MDC 0.70) | 45 | 0.309 | 1.0000 | not determined (MDC not reached) | 81 | 0.330 | 0.9364 | effects at or above 0.90 excluded |
| S2|french_developed|h6|l5|d6 | French Developed | 135 | 0.363 | -0.056 to 0.781 | 0.123 to 0.602 | 0.7347 | effects at or above 0.80 excluded | 42 | 0.460 | 0.9943 | not determined (MDC not reached) | 81 | 0.324 | 0.9855 | not determined (MDC not reached) |
| S2|french_developed|h6|l6|level | French Developed | 140 | -0.176 | -0.660 to 0.309 | -0.600 to 0.248 | 0.9994 | effects at or above 0.85 excluded | 47 | 0.145 | 1.0000 | not determined (MDC not reached) | 80 | -0.284 | 0.9984 | not determined (MDC not reached) |
| S2|french_developed|h6|l6|d1 | French Developed | 139 | 0.252 | -0.023 to 0.527 | 0.098 to 0.405 | 0.4213 | not determined (MDC 0.50) | 46 | 0.178 | 1.0000 | effects at or above 0.75 excluded | 80 | 0.264 | 0.8185 | effects at or above 0.65 excluded |
| S2|french_developed|h6|l6|d3 | French Developed | 137 | 0.300 | -0.058 to 0.658 | 0.102 to 0.498 | 0.8055 | effects at or above 0.75 excluded | 44 | 0.332 | 0.9999 | not determined (MDC not reached) | 80 | 0.289 | 0.9828 | effects at or above 0.95 excluded |
| S2|french_developed|h6|l6|d6 | French Developed | 134 | 0.309 | -0.076 to 0.695 | 0.072 to 0.547 | 0.9004 | effects at or above 0.80 excluded | 41 | 0.462 | 0.9950 | not determined (MDC not reached) | 80 | 0.256 | 0.9990 | not determined (MDC not reached) |
| S2|french_developed|h12|l1|level | French Developed | 139 | -0.109 | -0.686 to 0.467 | -0.635 to 0.417 | 1.0000 | not determined (MDC not reached) | 46 | 0.030 | 1.0000 | not determined (MDC not reached) | 79 | -0.220 | 1.0000 | not determined (MDC not reached) |
| S2|french_developed|h12|l1|d1 | French Developed | 138 | 0.251 | -0.030 to 0.532 | 0.106 to 0.397 | 0.5479 | effects at or above 0.55 excluded | 45 | 0.126 | 1.0000 | effects at or above 0.70 excluded | 79 | 0.305 | 0.8218 | effects at or above 0.75 excluded |
| S2|french_developed|h12|l1|d3 | French Developed | 136 | 0.382 | -0.066 to 0.830 | 0.166 to 0.598 | 0.6078 | not determined (MDC 0.80) | 43 | 0.156 | 1.0000 | not determined (MDC not reached) | 79 | 0.445 | 0.8872 | not determined (MDC not reached) |
| S2|french_developed|h12|l1|d6 | French Developed | 133 | 0.475 | -0.052 to 1.002 | 0.257 to 0.692 | 0.5630 | not determined (MDC 0.90) | 40 | 0.368 | 1.0000 | not determined (MDC not reached) | 79 | 0.495 | 0.9319 | not determined (MDC not reached) |
| S2|french_developed|h12|l2|level | French Developed | 138 | -0.184 | -0.783 to 0.415 | -0.684 to 0.316 | 0.9999 | not determined (MDC not reached) | 45 | -0.014 | 1.0000 | not determined (MDC not reached) | 78 | -0.336 | 0.9992 | not determined (MDC not reached) |
| S2|french_developed|h12|l2|d1 | French Developed | 137 | 0.241 | -0.045 to 0.527 | 0.096 to 0.386 | 0.6290 | effects at or above 0.55 excluded | 44 | 0.081 | 1.0000 | effects at or above 0.70 excluded | 78 | 0.288 | 0.8950 | effects at or above 0.75 excluded |
| S2|french_developed|h12|l2|d3 | French Developed | 135 | 0.370 | -0.065 to 0.805 | 0.170 to 0.570 | 0.6509 | not determined (MDC 0.80) | 42 | 0.227 | 1.0000 | not determined (MDC not reached) | 78 | 0.399 | 0.9493 | not determined (MDC not reached) |
| S2|french_developed|h12|l2|d6 | French Developed | 132 | 0.437 | -0.060 to 0.934 | 0.230 to 0.644 | 0.6958 | effects at or above 0.95 excluded | 39 | 0.383 | 1.0000 | not determined (MDC not reached) | 78 | 0.435 | 0.9755 | not determined (MDC not reached) |
| S2|french_developed|h12|l3|level | French Developed | 137 | -0.258 | -0.884 to 0.367 | -0.721 to 0.204 | 0.9985 | not determined (MDC not reached) | 44 | -0.048 | 1.0000 | not determined (MDC not reached) | 77 | -0.441 | 0.9935 | not determined (MDC not reached) |
| S2|french_developed|h12|l3|d1 | French Developed | 136 | 0.216 | -0.054 to 0.485 | 0.070 to 0.361 | 0.7755 | effects at or above 0.55 excluded | 43 | 0.082 | 1.0000 | effects at or above 0.75 excluded | 77 | 0.246 | 0.9624 | effects at or above 0.75 excluded |
| S2|french_developed|h12|l3|d3 | French Developed | 134 | 0.353 | -0.063 to 0.770 | 0.175 to 0.532 | 0.7184 | effects at or above 0.80 excluded | 41 | 0.286 | 1.0000 | not determined (MDC not reached) | 77 | 0.359 | 0.9776 | not determined (MDC not reached) |
| S2|french_developed|h12|l3|d6 | French Developed | 131 | 0.393 | -0.071 to 0.857 | 0.181 to 0.606 | 0.8406 | effects at or above 0.95 excluded | 38 | 0.416 | 0.9999 | not determined (MDC not reached) | 77 | 0.377 | 0.9945 | not determined (MDC not reached) |
| S2|french_developed|h12|l4|level | French Developed | 136 | -0.323 | -0.975 to 0.330 | -0.736 to 0.090 | 0.9911 | not determined (MDC not reached) | 43 | -0.074 | 1.0000 | not determined (MDC not reached) | 76 | -0.519 | 0.9722 | not determined (MDC not reached) |
| S2|french_developed|h12|l4|d1 | French Developed | 135 | 0.231 | -0.028 to 0.490 | 0.113 to 0.348 | 0.6819 | effects at or above 0.55 excluded | 42 | 0.265 | 0.9912 | effects at or above 0.75 excluded | 76 | 0.215 | 0.9892 | effects at or above 0.75 excluded |
| S2|french_developed|h12|l4|d3 | French Developed | 133 | 0.372 | -0.030 to 0.773 | 0.201 to 0.542 | 0.6418 | effects at or above 0.80 excluded | 40 | 0.420 | 0.9892 | not determined (MDC not reached) | 76 | 0.353 | 0.9823 | not determined (MDC not reached) |
| S2|french_developed|h12|l4|d6 | French Developed | 130 | 0.343 | -0.094 to 0.780 | 0.122 to 0.563 | 0.9392 | effects at or above 0.95 excluded | 37 | 0.499 | 0.9964 | not determined (MDC not reached) | 76 | 0.301 | 0.9992 | not determined (MDC not reached) |
| S2|french_developed|h12|l5|level | French Developed | 135 | -0.389 | -1.071 to 0.293 | -0.751 to -0.027 | 0.9670 | not determined (MDC not reached) | 42 | -0.166 | 1.0000 | not determined (MDC not reached) | 75 | -0.593 | 0.9292 | not determined (MDC not reached) |
| S2|french_developed|h12|l5|d1 | French Developed | 134 | 0.210 | -0.043 to 0.463 | 0.086 to 0.335 | 0.8085 | effects at or above 0.55 excluded | 41 | 0.204 | 1.0000 | effects at or above 0.80 excluded | 75 | 0.208 | 0.9930 | effects at or above 0.75 excluded |
| S2|french_developed|h12|l5|d3 | French Developed | 132 | 0.322 | -0.048 to 0.692 | 0.149 to 0.495 | 0.8454 | effects at or above 0.80 excluded | 39 | 0.363 | 0.9994 | not determined (MDC not reached) | 75 | 0.297 | 0.9972 | not determined (MDC not reached) |
| S2|french_developed|h12|l5|d6 | French Developed | 129 | 0.275 | -0.145 to 0.694 | 0.039 to 0.510 | 0.9900 | effects at or above 0.95 excluded | 36 | 0.460 | 0.9990 | not determined (MDC not reached) | 75 | 0.222 | 1.0000 | not determined (MDC not reached) |
| S2|french_developed|h12|l6|level | French Developed | 134 | -0.450 | -1.159 to 0.259 | -0.756 to -0.144 | 0.9068 | not determined (MDC not reached) | 41 | -0.244 | 1.0000 | not determined (MDC not reached) | 74 | -0.658 | 0.8626 | not determined (MDC not reached) |
| S2|french_developed|h12|l6|d1 | French Developed | 133 | 0.246 | 0.004 to 0.488 | 0.105 to 0.387 | 0.5922 | effects at or above 0.55 excluded | 40 | 0.327 | 0.9437 | effects at or above 0.80 excluded | 74 | 0.236 | 0.9776 | effects at or above 0.80 excluded |
| S2|french_developed|h12|l6|d3 | French Developed | 131 | 0.266 | -0.076 to 0.608 | 0.068 to 0.463 | 0.9617 | effects at or above 0.80 excluded | 38 | 0.345 | 0.9999 | not determined (MDC not reached) | 74 | 0.242 | 0.9995 | not determined (MDC not reached) |
| S2|french_developed|h12|l6|d6 | French Developed | 128 | 0.206 | -0.201 to 0.613 | -0.033 to 0.445 | 0.9989 | effects at or above 0.95 excluded | 35 | 0.480 | 0.9988 | not determined (MDC not reached) | 74 | 0.131 | 1.0000 | not determined (MDC not reached) |
| S2|french_europe|h1|l1|level | French Europe | 150 | 0.065 | -0.102 to 0.232 | -0.095 to 0.225 | 0.9997 | effects at or above 0.40 excluded | 57 | -0.014 | 1.0000 | effects at or above 0.60 excluded | 90 | 0.081 | 0.9998 | effects at or above 0.50 excluded |
| S2|french_europe|h1|l1|d1 | French Europe | 149 | 0.083 | -0.050 to 0.216 | -0.025 to 0.191 | 0.9985 | effects at or above 0.45 excluded | 56 | 0.070 | 1.0000 | effects at or above 0.65 excluded | 90 | 0.080 | 1.0000 | effects at or above 0.55 excluded |
| S2|french_europe|h1|l1|d3 | French Europe | 147 | 0.138 | -0.018 to 0.294 | 0.014 to 0.263 | 0.9068 | effects at or above 0.40 excluded | 54 | 0.040 | 1.0000 | effects at or above 0.60 excluded | 90 | 0.162 | 0.9431 | effects at or above 0.50 excluded |
| S2|french_europe|h1|l1|d6 | French Europe | 144 | 0.131 | -0.071 to 0.334 | -0.010 to 0.273 | 0.9362 | effects at or above 0.40 excluded | 51 | -0.054 | 1.0000 | effects at or above 0.65 excluded | 90 | 0.188 | 0.8332 | effects at or above 0.50 excluded |
| S2|french_europe|h1|l2|level | French Europe | 149 | 0.036 | -0.134 to 0.205 | -0.128 to 0.200 | 1.0000 | effects at or above 0.40 excluded | 56 | -0.072 | 1.0000 | effects at or above 0.60 excluded | 89 | 0.064 | 1.0000 | effects at or above 0.50 excluded |
| S2|french_europe|h1|l2|d1 | French Europe | 148 | 0.079 | -0.075 to 0.233 | -0.055 to 0.213 | 0.9989 | effects at or above 0.40 excluded | 55 | -0.006 | 1.0000 | effects at or above 0.65 excluded | 89 | 0.104 | 0.9992 | effects at or above 0.55 excluded |
| S2|french_europe|h1|l2|d3 | French Europe | 146 | 0.093 | -0.064 to 0.249 | -0.044 to 0.229 | 0.9959 | effects at or above 0.40 excluded | 53 | -0.057 | 1.0000 | effects at or above 0.60 excluded | 89 | 0.137 | 0.9901 | effects at or above 0.55 excluded |
| S2|french_europe|h1|l2|d6 | French Europe | 143 | 0.090 | -0.113 to 0.293 | -0.076 to 0.255 | 0.9968 | effects at or above 0.45 excluded | 50 | -0.071 | 1.0000 | effects at or above 0.65 excluded | 89 | 0.140 | 0.9822 | effects at or above 0.50 excluded |
| S2|french_europe|h1|l3|level | French Europe | 148 | 0.010 | -0.165 to 0.185 | -0.160 to 0.180 | 1.0000 | effects at or above 0.40 excluded | 55 | -0.081 | 1.0000 | effects at or above 0.60 excluded | 88 | 0.020 | 1.0000 | effects at or above 0.50 excluded |
| S2|french_europe|h1|l3|d1 | French Europe | 147 | 0.094 | -0.049 to 0.238 | -0.015 to 0.203 | 0.9958 | effects at or above 0.40 excluded | 54 | 0.004 | 1.0000 | effects at or above 0.60 excluded | 88 | 0.123 | 0.9972 | effects at or above 0.55 excluded |
| S2|french_europe|h1|l3|d3 | French Europe | 145 | 0.019 | -0.150 to 0.188 | -0.130 to 0.168 | 1.0000 | effects at or above 0.40 excluded | 52 | -0.137 | 1.0000 | effects at or above 0.60 excluded | 88 | 0.063 | 1.0000 | effects at or above 0.55 excluded |
| S2|french_europe|h1|l3|d6 | French Europe | 142 | 0.085 | -0.119 to 0.289 | -0.070 to 0.239 | 0.9982 | effects at or above 0.45 excluded | 49 | -0.044 | 1.0000 | effects at or above 0.65 excluded | 88 | 0.124 | 0.9942 | effects at or above 0.50 excluded |
| S2|french_europe|h1|l4|level | French Europe | 147 | -0.019 | -0.195 to 0.157 | -0.192 to 0.155 | 1.0000 | effects at or above 0.40 excluded | 54 | -0.083 | 1.0000 | effects at or above 0.65 excluded | 87 | -0.004 | 1.0000 | effects at or above 0.50 excluded |
| S2|french_europe|h1|l4|d1 | French Europe | 146 | 0.001 | -0.151 to 0.153 | -0.158 to 0.160 | 1.0000 | effects at or above 0.45 excluded | 53 | -0.099 | 1.0000 | effects at or above 0.65 excluded | 87 | 0.033 | 1.0000 | effects at or above 0.55 excluded |
| S2|french_europe|h1|l4|d3 | French Europe | 144 | 0.071 | -0.169 to 0.311 | -0.117 to 0.258 | 0.9995 | effects at or above 0.45 excluded | 51 | -0.104 | 1.0000 | effects at or above 0.65 excluded | 87 | 0.129 | 0.9930 | effects at or above 0.50 excluded |
| S2|french_europe|h1|l4|d6 | French Europe | 141 | 0.052 | -0.155 to 0.258 | -0.108 to 0.211 | 1.0000 | effects at or above 0.40 excluded | 48 | -0.044 | 1.0000 | effects at or above 0.70 excluded | 87 | 0.089 | 0.9996 | effects at or above 0.50 excluded |
| S2|french_europe|h1|l5|level | French Europe | 146 | -0.010 | -0.185 to 0.166 | -0.178 to 0.159 | 1.0000 | effects at or above 0.40 excluded | 53 | 0.022 | 1.0000 | effects at or above 0.65 excluded | 86 | -0.021 | 1.0000 | effects at or above 0.50 excluded |
| S2|french_europe|h1|l5|d1 | French Europe | 145 | -0.053 | -0.227 to 0.120 | -0.190 to 0.084 | 1.0000 | effects at or above 0.45 excluded | 52 | -0.132 | 1.0000 | effects at or above 0.65 excluded | 86 | -0.036 | 1.0000 | effects at or above 0.55 excluded |
| S2|french_europe|h1|l5|d3 | French Europe | 143 | 0.049 | -0.181 to 0.280 | -0.157 to 0.255 | 1.0000 | effects at or above 0.45 excluded | 50 | -0.041 | 1.0000 | effects at or above 0.65 excluded | 86 | 0.079 | 1.0000 | effects at or above 0.50 excluded |
| S2|french_europe|h1|l5|d6 | French Europe | 140 | 0.086 | -0.132 to 0.304 | -0.081 to 0.253 | 0.9982 | effects at or above 0.45 excluded | 47 | 0.050 | 1.0000 | effects at or above 0.70 excluded | 86 | 0.104 | 0.9992 | effects at or above 0.50 excluded |
| S2|french_europe|h1|l6|level | French Europe | 145 | 0.009 | -0.170 to 0.187 | -0.172 to 0.189 | 1.0000 | effects at or above 0.40 excluded | 52 | 0.091 | 1.0000 | effects at or above 0.65 excluded | 85 | -0.018 | 1.0000 | effects at or above 0.50 excluded |
| S2|french_europe|h1|l6|d1 | French Europe | 144 | 0.186 | -0.152 to 0.525 | -0.048 to 0.420 | 0.6079 | not determined (MDC 0.45) | 51 | 0.048 | 1.0000 | effects at or above 0.65 excluded | 85 | 0.247 | 0.5535 | not determined (MDC 0.55) |
| S2|french_europe|h1|l6|d3 | French Europe | 142 | 0.112 | -0.110 to 0.334 | -0.081 to 0.304 | 0.9818 | effects at or above 0.40 excluded | 49 | 0.069 | 1.0000 | effects at or above 0.65 excluded | 85 | 0.130 | 0.9936 | effects at or above 0.55 excluded |
| S2|french_europe|h1|l6|d6 | French Europe | 139 | 0.154 | -0.061 to 0.370 | -0.032 to 0.340 | 0.8307 | effects at or above 0.45 excluded | 46 | 0.198 | 0.9993 | effects at or above 0.70 excluded | 85 | 0.154 | 0.9688 | effects at or above 0.55 excluded |
| S2|french_europe|h3|l1|level | French Europe | 148 | 0.072 | -0.230 to 0.374 | -0.172 to 0.316 | 1.0000 | effects at or above 0.65 excluded | 55 | -0.139 | 1.0000 | effects at or above 0.90 excluded | 88 | 0.105 | 1.0000 | effects at or above 0.80 excluded |
| S2|french_europe|h3|l1|d1 | French Europe | 147 | 0.150 | -0.025 to 0.324 | 0.016 to 0.283 | 0.9204 | effects at or above 0.45 excluded | 54 | 0.043 | 1.0000 | effects at or above 0.65 excluded | 88 | 0.178 | 0.9613 | effects at or above 0.60 excluded |
| S2|french_europe|h3|l1|d3 | French Europe | 145 | 0.151 | -0.106 to 0.408 | -0.026 to 0.328 | 0.9945 | effects at or above 0.60 excluded | 52 | -0.086 | 1.0000 | effects at or above 0.90 excluded | 88 | 0.219 | 0.9865 | effects at or above 0.75 excluded |
| S2|french_europe|h3|l1|d6 | French Europe | 142 | 0.192 | -0.167 to 0.550 | -0.051 to 0.435 | 0.9773 | effects at or above 0.65 excluded | 49 | -0.107 | 1.0000 | effects at or above 0.95 excluded | 88 | 0.282 | 0.9319 | effects at or above 0.80 excluded |
| S2|french_europe|h3|l2|level | French Europe | 147 | 0.023 | -0.284 to 0.330 | -0.239 to 0.285 | 1.0000 | effects at or above 0.65 excluded | 54 | -0.181 | 1.0000 | effects at or above 0.90 excluded | 87 | 0.056 | 1.0000 | effects at or above 0.80 excluded |
| S2|french_europe|h3|l2|d1 | French Europe | 146 | 0.108 | -0.066 to 0.283 | -0.018 to 0.235 | 0.9938 | effects at or above 0.45 excluded | 53 | -0.058 | 1.0000 | effects at or above 0.65 excluded | 87 | 0.162 | 0.9873 | effects at or above 0.60 excluded |
| S2|french_europe|h3|l2|d3 | French Europe | 144 | 0.113 | -0.177 to 0.403 | -0.073 to 0.300 | 0.9995 | effects at or above 0.60 excluded | 51 | -0.178 | 1.0000 | effects at or above 0.90 excluded | 87 | 0.202 | 0.9944 | effects at or above 0.75 excluded |
| S2|french_europe|h3|l2|d6 | French Europe | 141 | 0.146 | -0.216 to 0.508 | -0.105 to 0.397 | 0.9976 | effects at or above 0.65 excluded | 48 | -0.111 | 1.0000 | effects at or above 0.95 excluded | 87 | 0.225 | 0.9901 | effects at or above 0.80 excluded |
| S2|french_europe|h3|l3|level | French Europe | 146 | -0.005 | -0.316 to 0.305 | -0.280 to 0.269 | 1.0000 | effects at or above 0.65 excluded | 53 | -0.126 | 1.0000 | effects at or above 0.95 excluded | 86 | 0.002 | 1.0000 | effects at or above 0.80 excluded |
| S2|french_europe|h3|l3|d1 | French Europe | 145 | 0.027 | -0.162 to 0.216 | -0.122 to 0.176 | 1.0000 | effects at or above 0.45 excluded | 52 | -0.130 | 1.0000 | effects at or above 0.65 excluded | 86 | 0.074 | 1.0000 | effects at or above 0.60 excluded |
| S2|french_europe|h3|l3|d3 | French Europe | 143 | 0.089 | -0.254 to 0.433 | -0.124 to 0.303 | 0.9999 | effects at or above 0.65 excluded | 50 | -0.176 | 1.0000 | effects at or above 0.90 excluded | 86 | 0.169 | 0.9991 | effects at or above 0.75 excluded |
| S2|french_europe|h3|l3|d6 | French Europe | 140 | 0.142 | -0.228 to 0.512 | -0.103 to 0.386 | 0.9982 | effects at or above 0.65 excluded | 47 | -0.044 | 1.0000 | not determined (MDC not reached) | 86 | 0.199 | 0.9970 | effects at or above 0.80 excluded |
| S2|french_europe|h3|l4|level | French Europe | 145 | -0.007 | -0.319 to 0.305 | -0.291 to 0.277 | 1.0000 | effects at or above 0.65 excluded | 52 | -0.025 | 1.0000 | effects at or above 0.95 excluded | 85 | -0.021 | 1.0000 | effects at or above 0.80 excluded |
| S2|french_europe|h3|l4|d1 | French Europe | 144 | 0.081 | -0.189 to 0.350 | -0.065 to 0.226 | 0.9995 | effects at or above 0.45 excluded | 51 | -0.114 | 1.0000 | effects at or above 0.70 excluded | 85 | 0.145 | 0.9949 | effects at or above 0.60 excluded |
| S2|french_europe|h3|l4|d3 | French Europe | 142 | 0.150 | -0.251 to 0.551 | -0.122 to 0.421 | 0.9953 | effects at or above 0.60 excluded | 49 | -0.058 | 1.0000 | effects at or above 0.95 excluded | 85 | 0.215 | 0.9880 | effects at or above 0.75 excluded |
| S2|french_europe|h3|l4|d6 | French Europe | 139 | 0.179 | -0.196 to 0.553 | -0.079 to 0.436 | 0.9877 | effects at or above 0.65 excluded | 46 | 0.089 | 1.0000 | not determined (MDC not reached) | 85 | 0.210 | 0.9953 | effects at or above 0.80 excluded |
| S2|french_europe|h3|l5|level | French Europe | 144 | -0.020 | -0.313 to 0.272 | -0.303 to 0.262 | 1.0000 | effects at or above 0.65 excluded | 51 | 0.103 | 1.0000 | effects at or above 0.95 excluded | 84 | -0.071 | 1.0000 | effects at or above 0.85 excluded |
| S2|french_europe|h3|l5|d1 | French Europe | 143 | 0.067 | -0.194 to 0.328 | -0.127 to 0.262 | 0.9999 | effects at or above 0.45 excluded | 50 | -0.044 | 1.0000 | effects at or above 0.70 excluded | 84 | 0.101 | 0.9998 | effects at or above 0.60 excluded |
| S2|french_europe|h3|l5|d3 | French Europe | 141 | 0.118 | -0.209 to 0.444 | -0.142 to 0.378 | 0.9994 | effects at or above 0.65 excluded | 48 | 0.030 | 1.0000 | effects at or above 0.95 excluded | 84 | 0.144 | 0.9997 | effects at or above 0.75 excluded |
| S2|french_europe|h3|l5|d6 | French Europe | 138 | 0.195 | -0.142 to 0.533 | -0.064 to 0.455 | 0.9770 | effects at or above 0.65 excluded | 45 | 0.217 | 1.0000 | not determined (MDC not reached) | 84 | 0.192 | 0.9987 | effects at or above 0.80 excluded |
| S2|french_europe|h3|l6|level | French Europe | 143 | -0.031 | -0.320 to 0.257 | -0.303 to 0.240 | 1.0000 | effects at or above 0.70 excluded | 50 | 0.188 | 1.0000 | effects at or above 0.95 excluded | 83 | -0.099 | 1.0000 | effects at or above 0.85 excluded |
| S2|french_europe|h3|l6|d1 | French Europe | 142 | 0.138 | -0.113 to 0.388 | -0.055 to 0.330 | 0.9594 | effects at or above 0.45 excluded | 49 | 0.075 | 1.0000 | effects at or above 0.70 excluded | 83 | 0.161 | 0.9873 | effects at or above 0.60 excluded |
| S2|french_europe|h3|l6|d3 | French Europe | 140 | 0.133 | -0.143 to 0.409 | -0.069 to 0.335 | 0.9984 | effects at or above 0.65 excluded | 47 | 0.121 | 1.0000 | effects at or above 0.95 excluded | 83 | 0.137 | 0.9998 | effects at or above 0.80 excluded |
| S2|french_europe|h3|l6|d6 | French Europe | 137 | 0.212 | -0.091 to 0.515 | -0.023 to 0.447 | 0.9583 | effects at or above 0.65 excluded | 44 | 0.305 | 0.9998 | not determined (MDC not reached) | 83 | 0.184 | 0.9992 | effects at or above 0.80 excluded |
| S2|french_europe|h6|l1|level | French Europe | 145 | 0.047 | -0.381 to 0.475 | -0.365 to 0.459 | 1.0000 | effects at or above 0.85 excluded | 52 | -0.221 | 1.0000 | not determined (MDC not reached) | 85 | 0.063 | 1.0000 | not determined (MDC not reached) |
| S2|french_europe|h6|l1|d1 | French Europe | 144 | 0.167 | -0.083 to 0.417 | 0.021 to 0.313 | 0.9228 | effects at or above 0.50 excluded | 51 | -0.051 | 1.0000 | effects at or above 0.70 excluded | 85 | 0.240 | 0.8670 | effects at or above 0.65 excluded |
| S2|french_europe|h6|l1|d3 | French Europe | 142 | 0.216 | -0.182 to 0.615 | -0.030 to 0.463 | 0.9764 | effects at or above 0.70 excluded | 49 | -0.120 | 1.0000 | not determined (MDC not reached) | 85 | 0.321 | 0.9373 | effects at or above 0.90 excluded |
| S2|french_europe|h6|l1|d6 | French Europe | 139 | 0.272 | -0.240 to 0.785 | -0.038 to 0.582 | 0.9583 | effects at or above 0.80 excluded | 46 | -0.083 | 1.0000 | not determined (MDC not reached) | 85 | 0.367 | 0.9486 | not determined (MDC not reached) |
| S2|french_europe|h6|l2|level | French Europe | 144 | 0.002 | -0.412 to 0.415 | -0.417 to 0.420 | 1.0000 | effects at or above 0.85 excluded | 51 | -0.160 | 1.0000 | not determined (MDC not reached) | 84 | -0.011 | 1.0000 | not determined (MDC not reached) |
| S2|french_europe|h6|l2|d1 | French Europe | 143 | 0.124 | -0.129 to 0.378 | -0.031 to 0.279 | 0.9919 | effects at or above 0.50 excluded | 50 | -0.078 | 1.0000 | effects at or above 0.70 excluded | 84 | 0.191 | 0.9792 | effects at or above 0.65 excluded |
| S2|french_europe|h6|l2|d3 | French Europe | 141 | 0.168 | -0.237 to 0.573 | -0.090 to 0.426 | 0.9970 | effects at or above 0.75 excluded | 48 | -0.150 | 1.0000 | not determined (MDC not reached) | 84 | 0.258 | 0.9917 | effects at or above 0.90 excluded |
| S2|french_europe|h6|l2|d6 | French Europe | 138 | 0.251 | -0.234 to 0.735 | -0.061 to 0.563 | 0.9777 | effects at or above 0.80 excluded | 45 | 0.020 | 1.0000 | not determined (MDC not reached) | 84 | 0.311 | 0.9874 | not determined (MDC not reached) |
| S2|french_europe|h6|l3|level | French Europe | 143 | -0.026 | -0.433 to 0.381 | -0.442 to 0.391 | 1.0000 | effects at or above 0.85 excluded | 50 | -0.057 | 1.0000 | not determined (MDC not reached) | 83 | -0.070 | 1.0000 | not determined (MDC not reached) |
| S2|french_europe|h6|l3|d1 | French Europe | 142 | 0.118 | -0.137 to 0.373 | -0.049 to 0.285 | 0.9958 | effects at or above 0.50 excluded | 49 | -0.063 | 1.0000 | effects at or above 0.70 excluded | 83 | 0.173 | 0.9923 | effects at or above 0.65 excluded |
| S2|french_europe|h6|l3|d3 | French Europe | 140 | 0.164 | -0.251 to 0.580 | -0.102 to 0.430 | 0.9976 | effects at or above 0.70 excluded | 47 | -0.099 | 1.0000 | not determined (MDC not reached) | 83 | 0.231 | 0.9971 | effects at or above 0.90 excluded |
| S2|french_europe|h6|l3|d6 | French Europe | 137 | 0.260 | -0.201 to 0.720 | -0.040 to 0.559 | 0.9724 | effects at or above 0.80 excluded | 44 | 0.131 | 1.0000 | not determined (MDC not reached) | 83 | 0.286 | 0.9953 | not determined (MDC not reached) |
| S2|french_europe|h6|l4|level | French Europe | 142 | -0.052 | -0.457 to 0.352 | -0.468 to 0.364 | 1.0000 | effects at or above 0.90 excluded | 49 | 0.036 | 1.0000 | not determined (MDC not reached) | 82 | -0.116 | 1.0000 | not determined (MDC not reached) |
| S2|french_europe|h6|l4|d1 | French Europe | 141 | 0.076 | -0.183 to 0.336 | -0.096 to 0.248 | 0.9999 | effects at or above 0.50 excluded | 48 | -0.102 | 1.0000 | effects at or above 0.75 excluded | 82 | 0.121 | 0.9996 | effects at or above 0.65 excluded |
| S2|french_europe|h6|l4|d3 | French Europe | 139 | 0.208 | -0.215 to 0.631 | -0.080 to 0.495 | 0.9837 | effects at or above 0.75 excluded | 46 | 0.015 | 1.0000 | not determined (MDC not reached) | 82 | 0.248 | 0.9944 | effects at or above 0.90 excluded |
| S2|french_europe|h6|l4|d6 | French Europe | 136 | 0.264 | -0.170 to 0.699 | -0.036 to 0.565 | 0.9703 | effects at or above 0.80 excluded | 43 | 0.227 | 1.0000 | not determined (MDC not reached) | 82 | 0.266 | 0.9982 | not determined (MDC not reached) |
| S2|french_europe|h6|l5|level | French Europe | 141 | -0.062 | -0.475 to 0.351 | -0.482 to 0.358 | 1.0000 | effects at or above 0.90 excluded | 48 | 0.176 | 1.0000 | not determined (MDC not reached) | 81 | -0.149 | 1.0000 | not determined (MDC not reached) |
| S2|french_europe|h6|l5|d1 | French Europe | 140 | 0.120 | -0.156 to 0.397 | -0.053 to 0.294 | 0.9953 | effects at or above 0.50 excluded | 47 | 0.022 | 1.0000 | effects at or above 0.75 excluded | 81 | 0.142 | 0.9992 | effects at or above 0.65 excluded |
| S2|french_europe|h6|l5|d3 | French Europe | 138 | 0.226 | -0.158 to 0.611 | -0.052 to 0.505 | 0.9714 | effects at or above 0.75 excluded | 45 | 0.196 | 1.0000 | not determined (MDC not reached) | 81 | 0.229 | 0.9983 | effects at or above 0.90 excluded |
| S2|french_europe|h6|l5|d6 | French Europe | 135 | 0.303 | -0.103 to 0.710 | 0.010 to 0.596 | 0.9208 | effects at or above 0.85 excluded | 42 | 0.382 | 0.9999 | not determined (MDC not reached) | 81 | 0.268 | 0.9984 | not determined (MDC not reached) |
| S2|french_europe|h6|l6|level | French Europe | 140 | -0.089 | -0.517 to 0.339 | -0.500 to 0.322 | 1.0000 | effects at or above 0.90 excluded | 47 | 0.232 | 1.0000 | not determined (MDC not reached) | 80 | -0.188 | 1.0000 | not determined (MDC not reached) |
| S2|french_europe|h6|l6|d1 | French Europe | 139 | 0.198 | -0.077 to 0.472 | 0.006 to 0.389 | 0.8062 | effects at or above 0.50 excluded | 46 | 0.131 | 1.0000 | effects at or above 0.75 excluded | 80 | 0.206 | 0.9696 | effects at or above 0.70 excluded |
| S2|french_europe|h6|l6|d3 | French Europe | 137 | 0.239 | -0.107 to 0.586 | -0.000 to 0.479 | 0.9617 | effects at or above 0.75 excluded | 44 | 0.293 | 1.0000 | not determined (MDC not reached) | 80 | 0.218 | 0.9992 | effects at or above 0.95 excluded |
| S2|french_europe|h6|l6|d6 | French Europe | 134 | 0.296 | -0.077 to 0.670 | 0.019 to 0.574 | 0.9349 | effects at or above 0.85 excluded | 41 | 0.431 | 0.9983 | not determined (MDC not reached) | 80 | 0.243 | 0.9992 | not determined (MDC not reached) |
| S2|french_europe|h12|l1|level | French Europe | 139 | -0.074 | -0.617 to 0.469 | -0.588 to 0.440 | 1.0000 | not determined (MDC not reached) | 46 | -0.095 | 1.0000 | not determined (MDC not reached) | 79 | -0.146 | 1.0000 | not determined (MDC not reached) |
| S2|french_europe|h12|l1|d1 | French Europe | 138 | 0.209 | -0.073 to 0.492 | 0.063 to 0.356 | 0.8246 | effects at or above 0.55 excluded | 45 | 0.085 | 1.0000 | effects at or above 0.70 excluded | 79 | 0.261 | 0.9412 | effects at or above 0.75 excluded |
| S2|french_europe|h12|l1|d3 | French Europe | 136 | 0.320 | -0.132 to 0.772 | 0.079 to 0.561 | 0.8523 | effects at or above 0.80 excluded | 43 | 0.077 | 1.0000 | not determined (MDC not reached) | 79 | 0.393 | 0.9557 | not determined (MDC not reached) |
| S2|french_europe|h12|l1|d6 | French Europe | 133 | 0.384 | -0.161 to 0.929 | 0.095 to 0.673 | 0.8649 | effects at or above 0.95 excluded | 40 | 0.201 | 1.0000 | not determined (MDC not reached) | 79 | 0.428 | 0.9787 | not determined (MDC not reached) |
| S2|french_europe|h12|l2|level | French Europe | 138 | -0.131 | -0.689 to 0.427 | -0.612 to 0.350 | 1.0000 | not determined (MDC not reached) | 45 | -0.092 | 1.0000 | not determined (MDC not reached) | 78 | -0.246 | 1.0000 | not determined (MDC not reached) |
| S2|french_europe|h12|l2|d1 | French Europe | 137 | 0.203 | -0.083 to 0.489 | 0.069 to 0.337 | 0.8594 | effects at or above 0.55 excluded | 44 | 0.051 | 1.0000 | effects at or above 0.70 excluded | 78 | 0.249 | 0.9631 | effects at or above 0.75 excluded |
| S2|french_europe|h12|l2|d3 | French Europe | 135 | 0.308 | -0.138 to 0.753 | 0.074 to 0.541 | 0.8875 | effects at or above 0.80 excluded | 42 | 0.116 | 1.0000 | not determined (MDC not reached) | 78 | 0.357 | 0.9793 | not determined (MDC not reached) |
| S2|french_europe|h12|l2|d6 | French Europe | 132 | 0.341 | -0.173 to 0.855 | 0.067 to 0.615 | 0.9408 | effects at or above 0.95 excluded | 39 | 0.204 | 1.0000 | not determined (MDC not reached) | 78 | 0.360 | 0.9961 | not determined (MDC not reached) |
| S2|french_europe|h12|l3|level | French Europe | 137 | -0.188 | -0.768 to 0.391 | -0.633 to 0.256 | 0.9999 | not determined (MDC not reached) | 44 | -0.083 | 1.0000 | not determined (MDC not reached) | 77 | -0.344 | 0.9992 | not determined (MDC not reached) |
| S2|french_europe|h12|l3|d1 | French Europe | 136 | 0.183 | -0.090 to 0.457 | 0.023 to 0.343 | 0.9228 | effects at or above 0.55 excluded | 43 | 0.015 | 1.0000 | effects at or above 0.75 excluded | 77 | 0.231 | 0.9777 | effects at or above 0.75 excluded |
| S2|french_europe|h12|l3|d3 | French Europe | 134 | 0.286 | -0.149 to 0.720 | 0.051 to 0.520 | 0.9315 | effects at or above 0.80 excluded | 41 | 0.139 | 1.0000 | not determined (MDC not reached) | 77 | 0.319 | 0.9936 | not determined (MDC not reached) |
| S2|french_europe|h12|l3|d6 | French Europe | 131 | 0.303 | -0.179 to 0.784 | 0.026 to 0.579 | 0.9773 | effects at or above 0.95 excluded | 38 | 0.238 | 1.0000 | not determined (MDC not reached) | 77 | 0.307 | 0.9992 | not determined (MDC not reached) |
| S2|french_europe|h12|l4|level | French Europe | 136 | -0.239 | -0.841 to 0.364 | -0.634 to 0.157 | 0.9994 | not determined (MDC not reached) | 43 | -0.052 | 1.0000 | not determined (MDC not reached) | 76 | -0.423 | 0.9963 | not determined (MDC not reached) |
| S2|french_europe|h12|l4|d1 | French Europe | 135 | 0.188 | -0.084 to 0.460 | 0.055 to 0.320 | 0.9146 | effects at or above 0.55 excluded | 42 | 0.163 | 1.0000 | effects at or above 0.75 excluded | 76 | 0.192 | 0.9964 | effects at or above 0.75 excluded |
| S2|french_europe|h12|l4|d3 | French Europe | 133 | 0.291 | -0.131 to 0.713 | 0.053 to 0.528 | 0.9224 | effects at or above 0.80 excluded | 40 | 0.244 | 1.0000 | not determined (MDC not reached) | 76 | 0.297 | 0.9970 | not determined (MDC not reached) |
| S2|french_europe|h12|l4|d6 | French Europe | 130 | 0.266 | -0.187 to 0.719 | -0.000 to 0.532 | 0.9914 | effects at or above 0.95 excluded | 37 | 0.341 | 1.0000 | not determined (MDC not reached) | 76 | 0.236 | 1.0000 | not determined (MDC not reached) |
| S2|french_europe|h12|l5|level | French Europe | 135 | -0.289 | -0.921 to 0.343 | -0.636 to 0.059 | 0.9974 | not determined (MDC not reached) | 42 | -0.078 | 1.0000 | not determined (MDC not reached) | 75 | -0.495 | 0.9842 | not determined (MDC not reached) |
| S2|french_europe|h12|l5|d1 | French Europe | 134 | 0.162 | -0.105 to 0.430 | 0.023 to 0.302 | 0.9703 | effects at or above 0.55 excluded | 41 | 0.103 | 1.0000 | effects at or above 0.80 excluded | 75 | 0.172 | 0.9991 | effects at or above 0.80 excluded |
| S2|french_europe|h12|l5|d3 | French Europe | 132 | 0.233 | -0.151 to 0.617 | 0.009 to 0.457 | 0.9869 | effects at or above 0.80 excluded | 39 | 0.207 | 1.0000 | not determined (MDC not reached) | 75 | 0.220 | 0.9998 | not determined (MDC not reached) |
| S2|french_europe|h12|l5|d6 | French Europe | 129 | 0.224 | -0.209 to 0.656 | -0.036 to 0.483 | 0.9984 | effects at or above 0.95 excluded | 36 | 0.356 | 1.0000 | not determined (MDC not reached) | 75 | 0.172 | 1.0000 | not determined (MDC not reached) |
| S2|french_europe|h12|l6|level | French Europe | 134 | -0.334 | -0.993 to 0.325 | -0.636 to -0.032 | 0.9910 | not determined (MDC not reached) | 41 | -0.101 | 1.0000 | not determined (MDC not reached) | 74 | -0.552 | 0.9629 | not determined (MDC not reached) |
| S2|french_europe|h12|l6|d1 | French Europe | 133 | 0.189 | -0.064 to 0.441 | 0.017 to 0.360 | 0.9111 | effects at or above 0.55 excluded | 40 | 0.204 | 1.0000 | effects at or above 0.80 excluded | 74 | 0.191 | 0.9972 | effects at or above 0.80 excluded |
| S2|french_europe|h12|l6|d3 | French Europe | 131 | 0.191 | -0.159 to 0.541 | -0.039 to 0.420 | 0.9975 | effects at or above 0.80 excluded | 38 | 0.227 | 1.0000 | not determined (MDC not reached) | 74 | 0.169 | 1.0000 | not determined (MDC not reached) |
| S2|french_europe|h12|l6|d6 | French Europe | 128 | 0.183 | -0.233 to 0.599 | -0.067 to 0.433 | 0.9997 | effects at or above 0.95 excluded | 35 | 0.423 | 0.9999 | not determined (MDC not reached) | 74 | 0.099 | 1.0000 | not determined (MDC not reached) |
| S2|french_japan|h1|l1|level | French Japan | 150 | 0.025 | -0.123 to 0.174 | -0.122 to 0.173 | 1.0000 | effects at or above 0.40 excluded | 57 | 0.105 | 1.0000 | effects at or above 0.60 excluded | 90 | -0.000 | 1.0000 | effects at or above 0.50 excluded |
| S2|french_japan|h1|l1|d1 | French Japan | 149 | 0.025 | -0.091 to 0.140 | -0.096 to 0.145 | 1.0000 | effects at or above 0.40 excluded | 56 | 0.115 | 1.0000 | effects at or above 0.60 excluded | 90 | -0.022 | 1.0000 | effects at or above 0.55 excluded |
| S2|french_japan|h1|l1|d3 | French Japan | 147 | 0.101 | -0.063 to 0.264 | -0.029 to 0.230 | 0.9899 | effects at or above 0.40 excluded | 54 | 0.028 | 1.0000 | effects at or above 0.65 excluded | 90 | 0.123 | 0.9953 | effects at or above 0.50 excluded |
| S2|french_japan|h1|l1|d6 | French Japan | 144 | 0.127 | -0.058 to 0.312 | -0.029 to 0.284 | 0.9375 | effects at or above 0.40 excluded | 51 | -0.040 | 1.0000 | effects at or above 0.65 excluded | 90 | 0.191 | 0.8136 | effects at or above 0.50 excluded |
| S2|french_japan|h1|l2|level | French Japan | 149 | 0.025 | -0.127 to 0.177 | -0.127 to 0.176 | 1.0000 | effects at or above 0.40 excluded | 56 | 0.090 | 1.0000 | effects at or above 0.65 excluded | 89 | 0.008 | 1.0000 | effects at or above 0.50 excluded |
| S2|french_japan|h1|l2|d1 | French Japan | 148 | 0.039 | -0.104 to 0.183 | -0.117 to 0.196 | 1.0000 | effects at or above 0.40 excluded | 55 | -0.006 | 1.0000 | effects at or above 0.65 excluded | 89 | 0.055 | 1.0000 | effects at or above 0.55 excluded |
| S2|french_japan|h1|l2|d3 | French Japan | 146 | 0.110 | -0.067 to 0.288 | -0.037 to 0.258 | 0.9818 | effects at or above 0.40 excluded | 53 | -0.083 | 1.0000 | effects at or above 0.65 excluded | 89 | 0.185 | 0.8884 | effects at or above 0.55 excluded |
| S2|french_japan|h1|l2|d6 | French Japan | 143 | 0.116 | -0.074 to 0.306 | -0.057 to 0.289 | 0.9706 | effects at or above 0.40 excluded | 50 | -0.071 | 1.0000 | effects at or above 0.65 excluded | 89 | 0.190 | 0.8291 | effects at or above 0.50 excluded |
| S2|french_japan|h1|l3|level | French Japan | 148 | 0.005 | -0.147 to 0.158 | -0.151 to 0.161 | 1.0000 | effects at or above 0.40 excluded | 55 | 0.051 | 1.0000 | effects at or above 0.65 excluded | 88 | -0.021 | 1.0000 | effects at or above 0.50 excluded |
| S2|french_japan|h1|l3|d1 | French Japan | 147 | 0.117 | -0.092 to 0.325 | -0.039 to 0.273 | 0.9773 | effects at or above 0.45 excluded | 54 | -0.075 | 1.0000 | effects at or above 0.65 excluded | 88 | 0.200 | 0.8437 | effects at or above 0.55 excluded |
| S2|french_japan|h1|l3|d3 | French Japan | 145 | 0.080 | -0.112 to 0.273 | -0.076 to 0.237 | 0.9985 | effects at or above 0.40 excluded | 52 | -0.144 | 1.0000 | effects at or above 0.65 excluded | 88 | 0.168 | 0.9362 | effects at or above 0.50 excluded |
| S2|french_japan|h1|l3|d6 | French Japan | 142 | 0.140 | -0.053 to 0.332 | -0.035 to 0.314 | 0.8848 | effects at or above 0.40 excluded | 49 | -0.044 | 1.0000 | effects at or above 0.65 excluded | 88 | 0.214 | 0.6774 | effects at or above 0.50 excluded |
| S2|french_japan|h1|l4|level | French Japan | 147 | -0.044 | -0.190 to 0.102 | -0.192 to 0.104 | 1.0000 | effects at or above 0.40 excluded | 54 | 0.017 | 1.0000 | effects at or above 0.65 excluded | 87 | -0.075 | 1.0000 | effects at or above 0.50 excluded |
| S2|french_japan|h1|l4|d1 | French Japan | 146 | 0.042 | -0.111 to 0.194 | -0.102 to 0.186 | 1.0000 | effects at or above 0.45 excluded | 53 | -0.088 | 1.0000 | effects at or above 0.65 excluded | 87 | 0.096 | 0.9996 | effects at or above 0.55 excluded |
| S2|french_japan|h1|l4|d3 | French Japan | 144 | 0.097 | -0.108 to 0.303 | -0.078 to 0.273 | 0.9919 | effects at or above 0.40 excluded | 51 | -0.085 | 1.0000 | effects at or above 0.65 excluded | 87 | 0.172 | 0.9100 | effects at or above 0.50 excluded |
| S2|french_japan|h1|l4|d6 | French Japan | 141 | 0.092 | -0.083 to 0.268 | -0.056 to 0.241 | 0.9953 | effects at or above 0.40 excluded | 48 | -0.029 | 1.0000 | effects at or above 0.65 excluded | 87 | 0.146 | 0.9746 | effects at or above 0.50 excluded |
| S2|french_japan|h1|l5|level | French Japan | 146 | -0.058 | -0.216 to 0.101 | -0.216 to 0.101 | 0.9999 | effects at or above 0.40 excluded | 53 | 0.056 | 1.0000 | effects at or above 0.65 excluded | 86 | -0.104 | 0.9992 | effects at or above 0.50 excluded |
| S2|french_japan|h1|l5|d1 | French Japan | 145 | -0.008 | -0.163 to 0.146 | -0.151 to 0.134 | 1.0000 | effects at or above 0.45 excluded | 52 | -0.094 | 1.0000 | effects at or above 0.65 excluded | 86 | 0.022 | 1.0000 | effects at or above 0.55 excluded |
| S2|french_japan|h1|l5|d3 | French Japan | 143 | 0.073 | -0.119 to 0.266 | -0.102 to 0.249 | 0.9994 | effects at or above 0.40 excluded | 50 | -0.011 | 1.0000 | effects at or above 0.65 excluded | 86 | 0.107 | 0.9990 | effects at or above 0.50 excluded |
| S2|french_japan|h1|l5|d6 | French Japan | 140 | 0.118 | -0.074 to 0.309 | -0.017 to 0.253 | 0.9666 | effects at or above 0.40 excluded | 47 | 0.098 | 1.0000 | effects at or above 0.65 excluded | 86 | 0.127 | 0.9937 | effects at or above 0.50 excluded |
| S2|french_japan|h1|l6|level | French Japan | 145 | -0.049 | -0.214 to 0.117 | -0.214 to 0.117 | 1.0000 | effects at or above 0.40 excluded | 52 | 0.140 | 1.0000 | effects at or above 0.65 excluded | 85 | -0.116 | 0.9981 | effects at or above 0.50 excluded |
| S2|french_japan|h1|l6|d1 | French Japan | 144 | 0.152 | -0.111 to 0.415 | -0.029 to 0.333 | 0.8508 | effects at or above 0.45 excluded | 51 | 0.041 | 1.0000 | effects at or above 0.65 excluded | 85 | 0.206 | 0.8218 | not determined (MDC 0.55) |
| S2|french_japan|h1|l6|d3 | French Japan | 142 | 0.136 | -0.053 to 0.325 | -0.028 to 0.301 | 0.8966 | effects at or above 0.40 excluded | 49 | 0.080 | 1.0000 | effects at or above 0.65 excluded | 85 | 0.162 | 0.9511 | effects at or above 0.50 excluded |
| S2|french_japan|h1|l6|d6 | French Japan | 139 | 0.112 | -0.078 to 0.303 | -0.034 to 0.259 | 0.9773 | effects at or above 0.40 excluded | 46 | 0.143 | 1.0000 | effects at or above 0.70 excluded | 85 | 0.104 | 0.9992 | effects at or above 0.50 excluded |
| S2|french_japan|h3|l1|level | French Japan | 148 | 0.032 | -0.243 to 0.307 | -0.215 to 0.279 | 1.0000 | effects at or above 0.65 excluded | 55 | 0.089 | 1.0000 | effects at or above 0.90 excluded | 88 | -0.010 | 1.0000 | effects at or above 0.85 excluded |
| S2|french_japan|h3|l1|d1 | French Japan | 147 | 0.111 | -0.076 to 0.299 | -0.026 to 0.249 | 0.9910 | effects at or above 0.45 excluded | 54 | 0.026 | 1.0000 | effects at or above 0.65 excluded | 88 | 0.145 | 0.9949 | effects at or above 0.60 excluded |
| S2|french_japan|h3|l1|d3 | French Japan | 145 | 0.179 | -0.123 to 0.482 | -0.016 to 0.375 | 0.9771 | effects at or above 0.60 excluded | 52 | -0.112 | 1.0000 | effects at or above 0.90 excluded | 88 | 0.298 | 0.8738 | effects at or above 0.75 excluded |
| S2|french_japan|h3|l1|d6 | French Japan | 142 | 0.236 | -0.107 to 0.579 | -0.036 to 0.508 | 0.8861 | effects at or above 0.65 excluded | 49 | -0.100 | 1.0000 | effects at or above 0.95 excluded | 88 | 0.370 | 0.6637 | not determined (MDC 0.80) |
| S2|french_japan|h3|l2|level | French Japan | 147 | -0.011 | -0.279 to 0.258 | -0.268 to 0.247 | 1.0000 | effects at or above 0.65 excluded | 54 | 0.035 | 1.0000 | effects at or above 0.90 excluded | 87 | -0.056 | 1.0000 | effects at or above 0.85 excluded |
| S2|french_japan|h3|l2|d1 | French Japan | 146 | 0.121 | -0.083 to 0.325 | -0.022 to 0.265 | 0.9863 | effects at or above 0.45 excluded | 53 | -0.100 | 1.0000 | effects at or above 0.65 excluded | 87 | 0.218 | 0.8888 | effects at or above 0.60 excluded |
| S2|french_japan|h3|l2|d3 | French Japan | 144 | 0.177 | -0.130 to 0.485 | -0.046 to 0.401 | 0.9799 | effects at or above 0.60 excluded | 51 | -0.185 | 1.0000 | effects at or above 0.90 excluded | 87 | 0.328 | 0.7705 | not determined (MDC 0.75) |
| S2|french_japan|h3|l2|d6 | French Japan | 141 | 0.215 | -0.118 to 0.547 | -0.061 to 0.490 | 0.9408 | effects at or above 0.65 excluded | 48 | -0.108 | 1.0000 | effects at or above 0.95 excluded | 87 | 0.342 | 0.7938 | not determined (MDC 0.80) |
| S2|french_japan|h3|l3|level | French Japan | 146 | -0.061 | -0.335 to 0.212 | -0.325 to 0.202 | 1.0000 | effects at or above 0.65 excluded | 53 | 0.014 | 1.0000 | effects at or above 0.90 excluded | 86 | -0.126 | 1.0000 | effects at or above 0.85 excluded |
| S2|french_japan|h3|l3|d1 | French Japan | 145 | 0.093 | -0.129 to 0.315 | -0.056 to 0.242 | 0.9985 | effects at or above 0.45 excluded | 52 | -0.149 | 1.0000 | effects at or above 0.65 excluded | 86 | 0.199 | 0.9336 | effects at or above 0.60 excluded |
| S2|french_japan|h3|l3|d3 | French Japan | 143 | 0.154 | -0.165 to 0.473 | -0.084 to 0.392 | 0.9919 | effects at or above 0.60 excluded | 50 | -0.152 | 1.0000 | effects at or above 0.90 excluded | 86 | 0.277 | 0.9096 | effects at or above 0.75 excluded |
| S2|french_japan|h3|l3|d6 | French Japan | 140 | 0.216 | -0.113 to 0.546 | -0.032 to 0.464 | 0.9362 | effects at or above 0.65 excluded | 47 | -0.016 | 1.0000 | effects at or above 0.95 excluded | 86 | 0.303 | 0.9067 | effects at or above 0.80 excluded |
| S2|french_japan|h3|l4|level | French Japan | 145 | -0.095 | -0.378 to 0.189 | -0.359 to 0.170 | 0.9999 | effects at or above 0.65 excluded | 52 | 0.065 | 1.0000 | effects at or above 0.90 excluded | 85 | -0.185 | 0.9992 | effects at or above 0.85 excluded |
| S2|french_japan|h3|l4|d1 | French Japan | 144 | 0.115 | -0.122 to 0.352 | -0.049 to 0.278 | 0.9905 | effects at or above 0.45 excluded | 51 | -0.088 | 1.0000 | effects at or above 0.65 excluded | 85 | 0.202 | 0.9101 | effects at or above 0.60 excluded |
| S2|french_japan|h3|l4|d3 | French Japan | 142 | 0.188 | -0.152 to 0.529 | -0.062 to 0.439 | 0.9620 | effects at or above 0.60 excluded | 49 | -0.025 | 1.0000 | effects at or above 0.90 excluded | 85 | 0.272 | 0.9210 | effects at or above 0.75 excluded |
| S2|french_japan|h3|l4|d6 | French Japan | 139 | 0.201 | -0.130 to 0.531 | -0.017 to 0.418 | 0.9635 | effects at or above 0.65 excluded | 46 | 0.085 | 1.0000 | effects at or above 0.95 excluded | 85 | 0.236 | 0.9875 | effects at or above 0.80 excluded |
| S2|french_japan|h3|l5|level | French Japan | 144 | -0.125 | -0.409 to 0.159 | -0.381 to 0.130 | 0.9994 | effects at or above 0.65 excluded | 51 | 0.144 | 1.0000 | effects at or above 0.90 excluded | 84 | -0.243 | 0.9902 | effects at or above 0.85 excluded |
| S2|french_japan|h3|l5|d1 | French Japan | 143 | 0.084 | -0.141 to 0.308 | -0.081 to 0.248 | 0.9994 | effects at or above 0.45 excluded | 50 | -0.022 | 1.0000 | effects at or above 0.65 excluded | 84 | 0.122 | 0.9992 | effects at or above 0.60 excluded |
| S2|french_japan|h3|l5|d3 | French Japan | 141 | 0.158 | -0.137 to 0.453 | -0.060 to 0.376 | 0.9910 | effects at or above 0.60 excluded | 48 | 0.041 | 1.0000 | effects at or above 0.90 excluded | 84 | 0.198 | 0.9957 | effects at or above 0.75 excluded |
| S2|french_japan|h3|l5|d6 | French Japan | 138 | 0.172 | -0.148 to 0.492 | -0.023 to 0.367 | 0.9903 | effects at or above 0.65 excluded | 45 | 0.180 | 1.0000 | effects at or above 0.95 excluded | 84 | 0.152 | 0.9998 | effects at or above 0.80 excluded |
| S2|french_japan|h3|l6|level | French Japan | 143 | -0.141 | -0.429 to 0.146 | -0.387 to 0.104 | 0.9985 | effects at or above 0.65 excluded | 50 | 0.218 | 1.0000 | effects at or above 0.95 excluded | 83 | -0.270 | 0.9749 | effects at or above 0.85 excluded |
| S2|french_japan|h3|l6|d1 | French Japan | 142 | 0.159 | -0.061 to 0.379 | 0.008 to 0.311 | 0.8701 | effects at or above 0.45 excluded | 49 | 0.084 | 1.0000 | effects at or above 0.65 excluded | 83 | 0.191 | 0.9500 | effects at or above 0.60 excluded |
| S2|french_japan|h3|l6|d3 | French Japan | 140 | 0.180 | -0.091 to 0.452 | 0.003 to 0.357 | 0.9770 | effects at or above 0.60 excluded | 47 | 0.132 | 1.0000 | effects at or above 0.90 excluded | 83 | 0.191 | 0.9981 | effects at or above 0.80 excluded |
| S2|french_japan|h3|l6|d6 | French Japan | 137 | 0.140 | -0.161 to 0.441 | -0.054 to 0.334 | 0.9984 | effects at or above 0.65 excluded | 44 | 0.212 | 1.0000 | not determined (MDC not reached) | 83 | 0.096 | 1.0000 | effects at or above 0.85 excluded |
| S2|french_japan|h6|l1|level | French Japan | 145 | -0.049 | -0.429 to 0.331 | -0.436 to 0.337 | 1.0000 | effects at or above 0.85 excluded | 52 | 0.018 | 1.0000 | not determined (MDC not reached) | 85 | -0.142 | 1.0000 | not determined (MDC not reached) |
| S2|french_japan|h6|l1|d1 | French Japan | 144 | 0.161 | -0.073 to 0.395 | 0.001 to 0.321 | 0.9408 | effects at or above 0.50 excluded | 51 | -0.050 | 1.0000 | effects at or above 0.75 excluded | 85 | 0.244 | 0.8505 | effects at or above 0.65 excluded |
| S2|french_japan|h6|l1|d3 | French Japan | 142 | 0.258 | -0.118 to 0.635 | -0.026 to 0.543 | 0.9097 | effects at or above 0.70 excluded | 49 | -0.124 | 1.0000 | not determined (MDC not reached) | 85 | 0.399 | 0.7531 | not determined (MDC 0.90) |
| S2|french_japan|h6|l1|d6 | French Japan | 139 | 0.310 | -0.135 to 0.755 | 0.011 to 0.609 | 0.8874 | effects at or above 0.80 excluded | 46 | -0.078 | 1.0000 | not determined (MDC not reached) | 85 | 0.428 | 0.8600 | not determined (MDC not reached) |
| S2|french_japan|h6|l2|level | French Japan | 144 | -0.101 | -0.476 to 0.274 | -0.488 to 0.285 | 1.0000 | effects at or above 0.85 excluded | 51 | 0.038 | 1.0000 | not determined (MDC not reached) | 84 | -0.215 | 0.9998 | not determined (MDC not reached) |
| S2|french_japan|h6|l2|d1 | French Japan | 143 | 0.142 | -0.100 to 0.385 | -0.034 to 0.318 | 0.9789 | effects at or above 0.50 excluded | 50 | -0.097 | 1.0000 | effects at or above 0.75 excluded | 84 | 0.237 | 0.8990 | effects at or above 0.65 excluded |
| S2|french_japan|h6|l2|d3 | French Japan | 141 | 0.234 | -0.132 to 0.601 | -0.050 to 0.518 | 0.9575 | effects at or above 0.70 excluded | 48 | -0.152 | 1.0000 | not determined (MDC not reached) | 84 | 0.367 | 0.8639 | effects at or above 0.90 excluded |
| S2|french_japan|h6|l2|d6 | French Japan | 138 | 0.275 | -0.149 to 0.699 | 0.001 to 0.550 | 0.9509 | effects at or above 0.80 excluded | 45 | -0.002 | 1.0000 | not determined (MDC not reached) | 84 | 0.352 | 0.9684 | not determined (MDC not reached) |
| S2|french_japan|h6|l3|level | French Japan | 143 | -0.148 | -0.525 to 0.230 | -0.524 to 0.229 | 0.9998 | effects at or above 0.85 excluded | 50 | 0.081 | 1.0000 | not determined (MDC not reached) | 83 | -0.281 | 0.9988 | not determined (MDC not reached) |
| S2|french_japan|h6|l3|d1 | French Japan | 142 | 0.177 | -0.068 to 0.422 | -0.010 to 0.364 | 0.8963 | effects at or above 0.50 excluded | 49 | -0.075 | 1.0000 | effects at or above 0.75 excluded | 83 | 0.274 | 0.7669 | effects at or above 0.65 excluded |
| S2|french_japan|h6|l3|d3 | French Japan | 140 | 0.236 | -0.128 to 0.600 | -0.022 to 0.494 | 0.9543 | effects at or above 0.70 excluded | 47 | -0.069 | 1.0000 | not determined (MDC not reached) | 83 | 0.328 | 0.9385 | effects at or above 0.90 excluded |
| S2|french_japan|h6|l3|d6 | French Japan | 137 | 0.258 | -0.152 to 0.669 | 0.009 to 0.508 | 0.9714 | effects at or above 0.80 excluded | 44 | 0.085 | 1.0000 | not determined (MDC not reached) | 83 | 0.290 | 0.9952 | not determined (MDC not reached) |
| S2|french_japan|h6|l4|level | French Japan | 142 | -0.201 | -0.586 to 0.185 | -0.564 to 0.162 | 0.9983 | effects at or above 0.85 excluded | 49 | 0.140 | 1.0000 | not determined (MDC not reached) | 82 | -0.353 | 0.9851 | not determined (MDC not reached) |
| S2|french_japan|h6|l4|d1 | French Japan | 141 | 0.118 | -0.106 to 0.341 | -0.040 to 0.276 | 0.9958 | effects at or above 0.50 excluded | 48 | -0.089 | 1.0000 | effects at or above 0.75 excluded | 82 | 0.183 | 0.9878 | effects at or above 0.65 excluded |
| S2|french_japan|h6|l4|d3 | French Japan | 139 | 0.221 | -0.146 to 0.587 | 0.003 to 0.439 | 0.9718 | effects at or above 0.70 excluded | 46 | 0.014 | 1.0000 | not determined (MDC not reached) | 82 | 0.264 | 0.9908 | effects at or above 0.90 excluded |
| S2|french_japan|h6|l4|d6 | French Japan | 136 | 0.198 | -0.202 to 0.598 | -0.025 to 0.422 | 0.9966 | effects at or above 0.80 excluded | 43 | 0.141 | 1.0000 | not determined (MDC not reached) | 82 | 0.187 | 0.9999 | not determined (MDC not reached) |
| S2|french_japan|h6|l5|level | French Japan | 141 | -0.229 | -0.629 to 0.171 | -0.596 to 0.139 | 0.9953 | effects at or above 0.85 excluded | 48 | 0.251 | 1.0000 | not determined (MDC not reached) | 81 | -0.399 | 0.9620 | not determined (MDC not reached) |
| S2|french_japan|h6|l5|d1 | French Japan | 140 | 0.149 | -0.095 to 0.394 | 0.017 to 0.282 | 0.9703 | effects at or above 0.50 excluded | 47 | 0.064 | 1.0000 | effects at or above 0.75 excluded | 81 | 0.165 | 0.9958 | effects at or above 0.65 excluded |
| S2|french_japan|h6|l5|d3 | French Japan | 138 | 0.192 | -0.163 to 0.547 | 0.003 to 0.382 | 0.9910 | effects at or above 0.75 excluded | 45 | 0.152 | 1.0000 | not determined (MDC not reached) | 81 | 0.184 | 0.9996 | effects at or above 0.90 excluded |
| S2|french_japan|h6|l5|d6 | French Japan | 135 | 0.188 | -0.206 to 0.582 | -0.038 to 0.414 | 0.9982 | effects at or above 0.80 excluded | 42 | 0.265 | 1.0000 | not determined (MDC not reached) | 81 | 0.128 | 1.0000 | not determined (MDC not reached) |
| S2|french_japan|h6|l6|level | French Japan | 140 | -0.269 | -0.682 to 0.144 | -0.631 to 0.094 | 0.9824 | effects at or above 0.90 excluded | 47 | 0.272 | 1.0000 | not determined (MDC not reached) | 80 | -0.442 | 0.9237 | not determined (MDC not reached) |
| S2|french_japan|h6|l6|d1 | French Japan | 139 | 0.148 | -0.097 to 0.393 | 0.019 to 0.277 | 0.9727 | effects at or above 0.50 excluded | 46 | 0.068 | 1.0000 | effects at or above 0.75 excluded | 80 | 0.152 | 0.9988 | effects at or above 0.70 excluded |
| S2|french_japan|h6|l6|d3 | French Japan | 137 | 0.159 | -0.177 to 0.494 | -0.027 to 0.345 | 0.9985 | effects at or above 0.75 excluded | 44 | 0.184 | 1.0000 | not determined (MDC not reached) | 80 | 0.126 | 1.0000 | effects at or above 0.95 excluded |
| S2|french_japan|h6|l6|d6 | French Japan | 134 | 0.143 | -0.229 to 0.515 | -0.085 to 0.371 | 0.9998 | effects at or above 0.80 excluded | 41 | 0.259 | 1.0000 | not determined (MDC not reached) | 80 | 0.072 | 1.0000 | not determined (MDC not reached) |
| S2|french_japan|h12|l1|level | French Japan | 139 | -0.262 | -0.749 to 0.225 | -0.742 to 0.218 | 0.9985 | not determined (MDC not reached) | 46 | 0.126 | 1.0000 | not determined (MDC not reached) | 79 | -0.444 | 0.9930 | not determined (MDC not reached) |
| S2|french_japan|h12|l1|d1 | French Japan | 138 | 0.161 | -0.088 to 0.411 | 0.040 to 0.283 | 0.9703 | effects at or above 0.55 excluded | 45 | 0.050 | 1.0000 | effects at or above 0.70 excluded | 79 | 0.206 | 0.9927 | effects at or above 0.75 excluded |
| S2|french_japan|h12|l1|d3 | French Japan | 136 | 0.256 | -0.144 to 0.657 | 0.052 to 0.461 | 0.9688 | effects at or above 0.80 excluded | 43 | -0.041 | 1.0000 | not determined (MDC not reached) | 79 | 0.337 | 0.9883 | not determined (MDC not reached) |
| S2|french_japan|h12|l1|d6 | French Japan | 133 | 0.287 | -0.177 to 0.752 | 0.082 to 0.493 | 0.9824 | effects at or above 0.95 excluded | 40 | 0.101 | 1.0000 | not determined (MDC not reached) | 79 | 0.322 | 0.9990 | not determined (MDC not reached) |
| S2|french_japan|h12|l2|level | French Japan | 138 | -0.316 | -0.820 to 0.188 | -0.770 to 0.138 | 0.9919 | not determined (MDC not reached) | 45 | 0.089 | 1.0000 | not determined (MDC not reached) | 78 | -0.521 | 0.9721 | not determined (MDC not reached) |
| S2|french_japan|h12|l2|d1 | French Japan | 137 | 0.176 | -0.081 to 0.433 | 0.041 to 0.311 | 0.9452 | effects at or above 0.55 excluded | 44 | -0.011 | 1.0000 | effects at or above 0.70 excluded | 78 | 0.235 | 0.9774 | effects at or above 0.80 excluded |
| S2|french_japan|h12|l2|d3 | French Japan | 135 | 0.242 | -0.146 to 0.631 | 0.050 to 0.435 | 0.9794 | effects at or above 0.80 excluded | 42 | -0.009 | 1.0000 | not determined (MDC not reached) | 78 | 0.302 | 0.9963 | not determined (MDC not reached) |
| S2|french_japan|h12|l2|d6 | French Japan | 132 | 0.239 | -0.199 to 0.678 | 0.048 to 0.431 | 0.9960 | effects at or above 0.95 excluded | 39 | 0.099 | 1.0000 | not determined (MDC not reached) | 78 | 0.245 | 0.9999 | not determined (MDC not reached) |
| S2|french_japan|h12|l3|level | French Japan | 137 | -0.381 | -0.907 to 0.146 | -0.795 to 0.033 | 0.9714 | not determined (MDC not reached) | 44 | 0.047 | 1.0000 | not determined (MDC not reached) | 77 | -0.603 | 0.9229 | not determined (MDC not reached) |
| S2|french_japan|h12|l3|d1 | French Japan | 136 | 0.130 | -0.110 to 0.371 | 0.003 to 0.258 | 0.9946 | effects at or above 0.55 excluded | 43 | -0.132 | 1.0000 | effects at or above 0.75 excluded | 77 | 0.189 | 0.9972 | effects at or above 0.75 excluded |
| S2|french_japan|h12|l3|d3 | French Japan | 134 | 0.214 | -0.156 to 0.584 | 0.046 to 0.381 | 0.9915 | effects at or above 0.80 excluded | 41 | 0.025 | 1.0000 | not determined (MDC not reached) | 77 | 0.244 | 0.9993 | not determined (MDC not reached) |
| S2|french_japan|h12|l3|d6 | French Japan | 131 | 0.176 | -0.231 to 0.584 | -0.012 to 0.364 | 0.9997 | effects at or above 0.95 excluded | 38 | 0.144 | 1.0000 | not determined (MDC not reached) | 77 | 0.144 | 1.0000 | not determined (MDC not reached) |
| S2|french_japan|h12|l4|level | French Japan | 136 | -0.428 | -0.979 to 0.124 | -0.798 to -0.057 | 0.9342 | not determined (MDC not reached) | 43 | 0.080 | 1.0000 | not determined (MDC not reached) | 76 | -0.659 | 0.8638 | not determined (MDC not reached) |
| S2|french_japan|h12|l4|d1 | French Japan | 135 | 0.139 | -0.094 to 0.372 | 0.038 to 0.240 | 0.9910 | effects at or above 0.55 excluded | 42 | 0.118 | 1.0000 | effects at or above 0.75 excluded | 76 | 0.140 | 0.9998 | effects at or above 0.80 excluded |
| S2|french_japan|h12|l4|d3 | French Japan | 133 | 0.197 | -0.156 to 0.550 | 0.045 to 0.349 | 0.9960 | effects at or above 0.80 excluded | 40 | 0.202 | 1.0000 | not determined (MDC not reached) | 76 | 0.175 | 1.0000 | not determined (MDC not reached) |
| S2|french_japan|h12|l4|d6 | French Japan | 130 | 0.118 | -0.267 to 0.503 | -0.087 to 0.324 | 1.0000 | effects at or above 0.95 excluded | 37 | 0.304 | 1.0000 | not determined (MDC not reached) | 76 | 0.039 | 1.0000 | not determined (MDC not reached) |
| S2|french_japan|h12|l5|level | French Japan | 135 | -0.472 | -1.050 to 0.106 | -0.801 to -0.143 | 0.8746 | not determined (MDC not reached) | 42 | 0.027 | 1.0000 | not determined (MDC not reached) | 75 | -0.704 | 0.8098 | not determined (MDC not reached) |
| S2|french_japan|h12|l5|d1 | French Japan | 134 | 0.125 | -0.098 to 0.348 | 0.026 to 0.224 | 0.9960 | effects at or above 0.55 excluded | 41 | 0.066 | 1.0000 | effects at or above 0.80 excluded | 75 | 0.126 | 1.0000 | effects at or above 0.80 excluded |
| S2|french_japan|h12|l5|d3 | French Japan | 132 | 0.136 | -0.190 to 0.463 | -0.021 to 0.294 | 0.9998 | effects at or above 0.80 excluded | 39 | 0.176 | 1.0000 | not determined (MDC not reached) | 75 | 0.085 | 1.0000 | not determined (MDC not reached) |
| S2|french_japan|h12|l5|d6 | French Japan | 129 | 0.056 | -0.315 to 0.427 | -0.179 to 0.291 | 1.0000 | effects at or above 0.95 excluded | 36 | 0.338 | 1.0000 | not determined (MDC not reached) | 75 | -0.053 | 1.0000 | not determined (MDC not reached) |
| S2|french_japan|h12|l6|level | French Japan | 134 | -0.511 | -1.115 to 0.093 | -0.802 to -0.221 | 0.8035 | not determined (MDC not reached) | 41 | -0.001 | 1.0000 | not determined (MDC not reached) | 74 | -0.747 | 0.7433 | not determined (MDC not reached) |
| S2|french_japan|h12|l6|d1 | French Japan | 133 | 0.098 | -0.113 to 0.309 | -0.015 to 0.212 | 0.9995 | effects at or above 0.55 excluded | 40 | 0.202 | 1.0000 | effects at or above 0.80 excluded | 74 | 0.059 | 1.0000 | effects at or above 0.80 excluded |
| S2|french_japan|h12|l6|d3 | French Japan | 131 | 0.060 | -0.245 to 0.366 | -0.120 to 0.240 | 1.0000 | effects at or above 0.80 excluded | 38 | 0.192 | 1.0000 | not determined (MDC not reached) | 74 | -0.018 | 1.0000 | not determined (MDC not reached) |
| S2|french_japan|h12|l6|d6 | French Japan | 128 | -0.024 | -0.385 to 0.337 | -0.275 to 0.227 | 1.0000 | effects at or above 0.95 excluded | 35 | 0.388 | 1.0000 | not determined (MDC not reached) | 74 | -0.160 | 1.0000 | not determined (MDC not reached) |
| S2|french_asia_pacific_ex_japan|h1|l1|level | French Asia Pacific ex Japan | 150 | 0.111 | -0.045 to 0.267 | -0.038 to 0.261 | 0.9612 | effects at or above 0.40 excluded | 57 | 0.077 | 1.0000 | effects at or above 0.60 excluded | 90 | 0.133 | 0.9754 | effects at or above 0.45 excluded |
| S2|french_asia_pacific_ex_japan|h1|l1|d1 | French Asia Pacific ex Japan | 149 | 0.140 | -0.032 to 0.312 | 0.038 to 0.242 | 0.9122 | effects at or above 0.40 excluded | 56 | 0.046 | 1.0000 | effects at or above 0.60 excluded | 90 | 0.177 | 0.9258 | effects at or above 0.55 excluded |
| S2|french_asia_pacific_ex_japan|h1|l1|d3 | French Asia Pacific ex Japan | 147 | 0.114 | -0.057 to 0.285 | -0.026 to 0.254 | 0.9684 | effects at or above 0.40 excluded | 54 | 0.051 | 1.0000 | effects at or above 0.60 excluded | 90 | 0.132 | 0.9842 | effects at or above 0.50 excluded |
| S2|french_asia_pacific_ex_japan|h1|l1|d6 | French Asia Pacific ex Japan | 144 | 0.134 | -0.053 to 0.322 | 0.010 to 0.259 | 0.9014 | effects at or above 0.40 excluded | 51 | -0.021 | 1.0000 | effects at or above 0.65 excluded | 90 | 0.191 | 0.7558 | effects at or above 0.50 excluded |
| S2|french_asia_pacific_ex_japan|h1|l2|level | French Asia Pacific ex Japan | 149 | 0.064 | -0.090 to 0.218 | -0.084 to 0.213 | 0.9995 | effects at or above 0.40 excluded | 56 | 0.040 | 1.0000 | effects at or above 0.60 excluded | 89 | 0.083 | 0.9996 | effects at or above 0.50 excluded |
| S2|french_asia_pacific_ex_japan|h1|l2|d1 | French Asia Pacific ex Japan | 148 | -0.032 | -0.172 to 0.108 | -0.179 to 0.115 | 1.0000 | effects at or above 0.45 excluded | 55 | -0.053 | 1.0000 | effects at or above 0.60 excluded | 89 | -0.031 | 1.0000 | effects at or above 0.55 excluded |
| S2|french_asia_pacific_ex_japan|h1|l2|d3 | French Asia Pacific ex Japan | 146 | 0.013 | -0.143 to 0.169 | -0.112 to 0.138 | 1.0000 | effects at or above 0.40 excluded | 53 | -0.076 | 1.0000 | effects at or above 0.60 excluded | 89 | 0.039 | 1.0000 | effects at or above 0.50 excluded |
| S2|french_asia_pacific_ex_japan|h1|l2|d6 | French Asia Pacific ex Japan | 143 | 0.082 | -0.100 to 0.264 | -0.058 to 0.222 | 0.9981 | effects at or above 0.40 excluded | 50 | -0.031 | 1.0000 | effects at or above 0.65 excluded | 89 | 0.121 | 0.9927 | effects at or above 0.50 excluded |
| S2|french_asia_pacific_ex_japan|h1|l3|level | French Asia Pacific ex Japan | 148 | 0.072 | -0.089 to 0.234 | -0.083 to 0.228 | 0.9988 | effects at or above 0.40 excluded | 55 | 0.046 | 1.0000 | effects at or above 0.60 excluded | 88 | 0.082 | 0.9996 | effects at or above 0.50 excluded |
| S2|french_asia_pacific_ex_japan|h1|l3|d1 | French Asia Pacific ex Japan | 147 | 0.102 | -0.060 to 0.264 | -0.010 to 0.214 | 0.9919 | effects at or above 0.45 excluded | 54 | 0.092 | 1.0000 | effects at or above 0.65 excluded | 88 | 0.101 | 0.9994 | effects at or above 0.55 excluded |
| S2|french_asia_pacific_ex_japan|h1|l3|d3 | French Asia Pacific ex Japan | 145 | 0.046 | -0.114 to 0.205 | -0.074 to 0.165 | 1.0000 | effects at or above 0.40 excluded | 52 | -0.053 | 1.0000 | effects at or above 0.65 excluded | 88 | 0.076 | 1.0000 | effects at or above 0.50 excluded |
| S2|french_asia_pacific_ex_japan|h1|l3|d6 | French Asia Pacific ex Japan | 142 | 0.136 | -0.048 to 0.321 | 0.008 to 0.264 | 0.8867 | effects at or above 0.40 excluded | 49 | 0.044 | 1.0000 | effects at or above 0.65 excluded | 88 | 0.172 | 0.8571 | effects at or above 0.50 excluded |
| S2|french_asia_pacific_ex_japan|h1|l4|level | French Asia Pacific ex Japan | 147 | 0.040 | -0.123 to 0.204 | -0.120 to 0.201 | 1.0000 | effects at or above 0.40 excluded | 54 | -0.001 | 1.0000 | effects at or above 0.60 excluded | 87 | 0.063 | 1.0000 | effects at or above 0.50 excluded |
| S2|french_asia_pacific_ex_japan|h1|l4|d1 | French Asia Pacific ex Japan | 146 | -0.045 | -0.211 to 0.120 | -0.194 to 0.103 | 1.0000 | effects at or above 0.45 excluded | 53 | -0.174 | 0.9999 | effects at or above 0.65 excluded | 87 | 0.004 | 1.0000 | effects at or above 0.55 excluded |
| S2|french_asia_pacific_ex_japan|h1|l4|d3 | French Asia Pacific ex Japan | 144 | 0.100 | -0.104 to 0.303 | -0.059 to 0.258 | 0.9910 | effects at or above 0.40 excluded | 51 | -0.062 | 1.0000 | effects at or above 0.65 excluded | 87 | 0.164 | 0.9237 | effects at or above 0.50 excluded |
| S2|french_asia_pacific_ex_japan|h1|l4|d6 | French Asia Pacific ex Japan | 141 | 0.118 | -0.067 to 0.304 | -0.016 to 0.253 | 0.9512 | effects at or above 0.40 excluded | 48 | 0.049 | 1.0000 | effects at or above 0.65 excluded | 87 | 0.156 | 0.9234 | effects at or above 0.50 excluded |
| S2|french_asia_pacific_ex_japan|h1|l5|level | French Asia Pacific ex Japan | 146 | 0.049 | -0.111 to 0.209 | -0.106 to 0.204 | 1.0000 | effects at or above 0.40 excluded | 53 | 0.047 | 1.0000 | effects at or above 0.60 excluded | 86 | 0.058 | 1.0000 | effects at or above 0.50 excluded |
| S2|french_asia_pacific_ex_japan|h1|l5|d1 | French Asia Pacific ex Japan | 145 | 0.025 | -0.109 to 0.159 | -0.108 to 0.158 | 1.0000 | effects at or above 0.45 excluded | 52 | -0.025 | 1.0000 | effects at or above 0.65 excluded | 86 | 0.039 | 1.0000 | effects at or above 0.55 excluded |
| S2|french_asia_pacific_ex_japan|h1|l5|d3 | French Asia Pacific ex Japan | 143 | 0.110 | -0.087 to 0.307 | -0.069 to 0.289 | 0.9799 | effects at or above 0.40 excluded | 50 | 0.017 | 1.0000 | effects at or above 0.65 excluded | 86 | 0.148 | 0.9631 | effects at or above 0.50 excluded |
| S2|french_asia_pacific_ex_japan|h1|l5|d6 | French Asia Pacific ex Japan | 140 | 0.182 | -0.016 to 0.379 | 0.044 to 0.319 | 0.5099 | effects at or above 0.40 excluded | 47 | 0.212 | 0.9946 | effects at or above 0.65 excluded | 86 | 0.184 | 0.8008 | effects at or above 0.50 excluded |
| S2|french_asia_pacific_ex_japan|h1|l6|level | French Asia Pacific ex Japan | 145 | 0.042 | -0.124 to 0.208 | -0.120 to 0.204 | 1.0000 | effects at or above 0.40 excluded | 52 | 0.061 | 1.0000 | effects at or above 0.60 excluded | 85 | 0.031 | 1.0000 | effects at or above 0.50 excluded |
| S2|french_asia_pacific_ex_japan|h1|l6|d1 | French Asia Pacific ex Japan | 144 | 0.210 | -0.067 to 0.487 | 0.055 to 0.365 | 0.3766 | not determined (MDC 0.45) | 51 | 0.097 | 1.0000 | effects at or above 0.65 excluded | 85 | 0.267 | 0.4095 | not determined (MDC 0.55) |
| S2|french_asia_pacific_ex_japan|h1|l6|d3 | French Asia Pacific ex Japan | 142 | 0.172 | -0.024 to 0.368 | 0.021 to 0.323 | 0.6097 | effects at or above 0.40 excluded | 49 | 0.142 | 1.0000 | effects at or above 0.65 excluded | 85 | 0.193 | 0.7919 | effects at or above 0.50 excluded |
| S2|french_asia_pacific_ex_japan|h1|l6|d6 | French Asia Pacific ex Japan | 139 | 0.217 | 0.015 to 0.420 | 0.072 to 0.362 | 0.2135 | not determined (MDC 0.40) | 46 | 0.329 | 0.5912 | not determined (MDC 0.65) | 85 | 0.198 | 0.7390 | effects at or above 0.50 excluded |
| S2|french_asia_pacific_ex_japan|h3|l1|level | French Asia Pacific ex Japan | 148 | 0.156 | -0.128 to 0.441 | -0.079 to 0.391 | 0.9942 | effects at or above 0.65 excluded | 55 | 0.094 | 1.0000 | effects at or above 0.90 excluded | 88 | 0.191 | 0.9976 | effects at or above 0.80 excluded |
| S2|french_asia_pacific_ex_japan|h3|l1|d1 | French Asia Pacific ex Japan | 147 | 0.125 | -0.072 to 0.323 | -0.038 to 0.289 | 0.9764 | effects at or above 0.45 excluded | 54 | 0.052 | 1.0000 | effects at or above 0.65 excluded | 88 | 0.149 | 0.9908 | effects at or above 0.55 excluded |
| S2|french_asia_pacific_ex_japan|h3|l1|d3 | French Asia Pacific ex Japan | 145 | 0.106 | -0.164 to 0.377 | -0.060 to 0.273 | 0.9997 | effects at or above 0.60 excluded | 52 | -0.046 | 1.0000 | effects at or above 0.90 excluded | 88 | 0.155 | 0.9993 | effects at or above 0.75 excluded |
| S2|french_asia_pacific_ex_japan|h3|l1|d6 | French Asia Pacific ex Japan | 142 | 0.221 | -0.106 to 0.548 | 0.020 to 0.421 | 0.9181 | effects at or above 0.65 excluded | 49 | -0.005 | 1.0000 | effects at or above 0.95 excluded | 88 | 0.311 | 0.8358 | not determined (MDC 0.75) |
| S2|french_asia_pacific_ex_japan|h3|l2|level | French Asia Pacific ex Japan | 147 | 0.114 | -0.175 to 0.403 | -0.131 to 0.359 | 0.9995 | effects at or above 0.65 excluded | 54 | 0.047 | 1.0000 | effects at or above 0.90 excluded | 87 | 0.149 | 0.9996 | effects at or above 0.80 excluded |
| S2|french_asia_pacific_ex_japan|h3|l2|d1 | French Asia Pacific ex Japan | 146 | 0.017 | -0.163 to 0.197 | -0.094 to 0.128 | 1.0000 | effects at or above 0.45 excluded | 53 | -0.081 | 1.0000 | effects at or above 0.65 excluded | 87 | 0.050 | 1.0000 | effects at or above 0.60 excluded |
| S2|french_asia_pacific_ex_japan|h3|l2|d3 | French Asia Pacific ex Japan | 144 | 0.100 | -0.174 to 0.373 | -0.047 to 0.246 | 0.9998 | effects at or above 0.60 excluded | 51 | -0.113 | 1.0000 | effects at or above 0.90 excluded | 87 | 0.178 | 0.9986 | effects at or above 0.75 excluded |
| S2|french_asia_pacific_ex_japan|h3|l2|d6 | French Asia Pacific ex Japan | 141 | 0.213 | -0.113 to 0.539 | 0.013 to 0.413 | 0.9329 | effects at or above 0.65 excluded | 48 | 0.037 | 1.0000 | effects at or above 0.95 excluded | 87 | 0.291 | 0.8884 | effects at or above 0.75 excluded |
| S2|french_asia_pacific_ex_japan|h3|l3|level | French Asia Pacific ex Japan | 146 | 0.104 | -0.189 to 0.396 | -0.150 to 0.358 | 0.9998 | effects at or above 0.65 excluded | 53 | 0.051 | 1.0000 | effects at or above 0.90 excluded | 86 | 0.132 | 0.9999 | effects at or above 0.80 excluded |
| S2|french_asia_pacific_ex_japan|h3|l3|d1 | French Asia Pacific ex Japan | 145 | 0.052 | -0.131 to 0.235 | -0.058 to 0.162 | 1.0000 | effects at or above 0.45 excluded | 52 | -0.065 | 1.0000 | effects at or above 0.65 excluded | 86 | 0.093 | 0.9999 | effects at or above 0.60 excluded |
| S2|french_asia_pacific_ex_japan|h3|l3|d3 | French Asia Pacific ex Japan | 143 | 0.160 | -0.139 to 0.458 | -0.022 to 0.342 | 0.9908 | effects at or above 0.60 excluded | 50 | -0.059 | 1.0000 | effects at or above 0.90 excluded | 86 | 0.247 | 0.9528 | effects at or above 0.75 excluded |
| S2|french_asia_pacific_ex_japan|h3|l3|d6 | French Asia Pacific ex Japan | 140 | 0.274 | -0.061 to 0.609 | 0.082 to 0.466 | 0.6778 | effects at or above 0.65 excluded | 47 | 0.176 | 1.0000 | effects at or above 0.95 excluded | 86 | 0.328 | 0.7604 | not determined (MDC 0.75) |
| S2|french_asia_pacific_ex_japan|h3|l4|level | French Asia Pacific ex Japan | 145 | 0.085 | -0.211 to 0.381 | -0.179 to 0.348 | 1.0000 | effects at or above 0.65 excluded | 52 | 0.060 | 1.0000 | effects at or above 0.90 excluded | 85 | 0.098 | 1.0000 | effects at or above 0.80 excluded |
| S2|french_asia_pacific_ex_japan|h3|l4|d1 | French Asia Pacific ex Japan | 144 | 0.116 | -0.117 to 0.348 | -0.012 to 0.243 | 0.9900 | effects at or above 0.45 excluded | 51 | -0.062 | 1.0000 | effects at or above 0.65 excluded | 85 | 0.192 | 0.9336 | effects at or above 0.60 excluded |
| S2|french_asia_pacific_ex_japan|h3|l4|d3 | French Asia Pacific ex Japan | 142 | 0.241 | -0.105 to 0.588 | 0.018 to 0.464 | 0.7885 | effects at or above 0.60 excluded | 49 | 0.056 | 1.0000 | effects at or above 0.90 excluded | 85 | 0.324 | 0.7056 | not determined (MDC 0.75) |
| S2|french_asia_pacific_ex_japan|h3|l4|d6 | French Asia Pacific ex Japan | 139 | 0.321 | -0.028 to 0.669 | 0.118 to 0.524 | 0.4216 | not determined (MDC 0.65) | 46 | 0.343 | 0.9943 | effects at or above 0.95 excluded | 85 | 0.339 | 0.7316 | not determined (MDC 0.75) |
| S2|french_asia_pacific_ex_japan|h3|l5|level | French Asia Pacific ex Japan | 144 | 0.056 | -0.223 to 0.335 | -0.203 to 0.315 | 1.0000 | effects at or above 0.65 excluded | 51 | 0.132 | 1.0000 | effects at or above 0.90 excluded | 84 | 0.030 | 1.0000 | effects at or above 0.80 excluded |
| S2|french_asia_pacific_ex_japan|h3|l5|d1 | French Asia Pacific ex Japan | 143 | 0.136 | -0.091 to 0.363 | -0.028 to 0.300 | 0.9617 | effects at or above 0.45 excluded | 50 | 0.034 | 1.0000 | effects at or above 0.65 excluded | 84 | 0.182 | 0.9547 | effects at or above 0.60 excluded |
| S2|french_asia_pacific_ex_japan|h3|l5|d3 | French Asia Pacific ex Japan | 141 | 0.233 | -0.072 to 0.537 | 0.009 to 0.456 | 0.8304 | effects at or above 0.60 excluded | 48 | 0.176 | 1.0000 | effects at or above 0.90 excluded | 84 | 0.272 | 0.9097 | effects at or above 0.75 excluded |
| S2|french_asia_pacific_ex_japan|h3|l5|d6 | French Asia Pacific ex Japan | 138 | 0.317 | -0.015 to 0.650 | 0.103 to 0.532 | 0.4722 | effects at or above 0.65 excluded | 45 | 0.450 | 0.8946 | not determined (MDC 0.95) | 84 | 0.289 | 0.9133 | effects at or above 0.80 excluded |
| S2|french_asia_pacific_ex_japan|h3|l6|level | French Asia Pacific ex Japan | 143 | 0.021 | -0.253 to 0.295 | -0.220 to 0.261 | 1.0000 | effects at or above 0.65 excluded | 50 | 0.154 | 1.0000 | effects at or above 0.90 excluded | 83 | -0.028 | 1.0000 | effects at or above 0.80 excluded |
| S2|french_asia_pacific_ex_japan|h3|l6|d1 | French Asia Pacific ex Japan | 142 | 0.202 | -0.022 to 0.427 | 0.068 to 0.337 | 0.5574 | effects at or above 0.45 excluded | 49 | 0.139 | 1.0000 | effects at or above 0.65 excluded | 83 | 0.240 | 0.7418 | effects at or above 0.60 excluded |
| S2|french_asia_pacific_ex_japan|h3|l6|d3 | French Asia Pacific ex Japan | 140 | 0.268 | -0.008 to 0.544 | 0.084 to 0.452 | 0.6615 | effects at or above 0.60 excluded | 47 | 0.340 | 0.9910 | effects at or above 0.90 excluded | 83 | 0.259 | 0.9447 | effects at or above 0.75 excluded |
| S2|french_asia_pacific_ex_japan|h3|l6|d6 | French Asia Pacific ex Japan | 137 | 0.297 | -0.012 to 0.607 | 0.087 to 0.507 | 0.6000 | effects at or above 0.65 excluded | 44 | 0.497 | 0.7945 | not determined (MDC 0.95) | 83 | 0.236 | 0.9836 | effects at or above 0.80 excluded |
| S2|french_asia_pacific_ex_japan|h6|l1|level | French Asia Pacific ex Japan | 145 | 0.181 | -0.245 to 0.608 | -0.209 to 0.572 | 0.9989 | effects at or above 0.85 excluded | 52 | 0.042 | 1.0000 | not determined (MDC not reached) | 85 | 0.222 | 0.9995 | not determined (MDC not reached) |
| S2|french_asia_pacific_ex_japan|h6|l1|d1 | French Asia Pacific ex Japan | 144 | 0.183 | -0.068 to 0.435 | 0.052 to 0.315 | 0.8597 | effects at or above 0.50 excluded | 51 | -0.013 | 1.0000 | effects at or above 0.75 excluded | 85 | 0.263 | 0.7731 | effects at or above 0.65 excluded |
| S2|french_asia_pacific_ex_japan|h6|l1|d3 | French Asia Pacific ex Japan | 142 | 0.262 | -0.122 to 0.646 | 0.047 to 0.477 | 0.9004 | effects at or above 0.70 excluded | 49 | -0.009 | 1.0000 | not determined (MDC not reached) | 85 | 0.368 | 0.8284 | not determined (MDC 0.90) |
| S2|french_asia_pacific_ex_japan|h6|l1|d6 | French Asia Pacific ex Japan | 139 | 0.413 | -0.072 to 0.898 | 0.175 to 0.651 | 0.4886 | not determined (MDC 0.80) | 46 | 0.203 | 1.0000 | not determined (MDC not reached) | 85 | 0.499 | 0.6032 | not determined (MDC not reached) |
| S2|french_asia_pacific_ex_japan|h6|l2|level | French Asia Pacific ex Japan | 144 | 0.127 | -0.289 to 0.543 | -0.255 to 0.509 | 1.0000 | effects at or above 0.85 excluded | 51 | 0.063 | 1.0000 | not determined (MDC not reached) | 84 | 0.137 | 1.0000 | not determined (MDC not reached) |
| S2|french_asia_pacific_ex_japan|h6|l2|d1 | French Asia Pacific ex Japan | 143 | 0.115 | -0.129 to 0.360 | -0.022 to 0.253 | 0.9960 | effects at or above 0.50 excluded | 50 | -0.042 | 1.0000 | effects at or above 0.75 excluded | 84 | 0.179 | 0.9881 | effects at or above 0.65 excluded |
| S2|french_asia_pacific_ex_japan|h6|l2|d3 | French Asia Pacific ex Japan | 141 | 0.249 | -0.137 to 0.635 | 0.043 to 0.455 | 0.9279 | effects at or above 0.70 excluded | 48 | 0.012 | 1.0000 | not determined (MDC not reached) | 84 | 0.342 | 0.8958 | effects at or above 0.90 excluded |
| S2|french_asia_pacific_ex_japan|h6|l2|d6 | French Asia Pacific ex Japan | 138 | 0.407 | -0.068 to 0.881 | 0.171 to 0.642 | 0.5145 | not determined (MDC 0.80) | 45 | 0.333 | 1.0000 | not determined (MDC not reached) | 84 | 0.448 | 0.7824 | not determined (MDC not reached) |
| S2|french_asia_pacific_ex_japan|h6|l3|level | French Asia Pacific ex Japan | 143 | 0.093 | -0.318 to 0.503 | -0.280 to 0.465 | 1.0000 | effects at or above 0.85 excluded | 50 | 0.088 | 1.0000 | not determined (MDC not reached) | 83 | 0.078 | 1.0000 | not determined (MDC not reached) |
| S2|french_asia_pacific_ex_japan|h6|l3|d1 | French Asia Pacific ex Japan | 142 | 0.189 | -0.059 to 0.438 | 0.067 to 0.312 | 0.8387 | effects at or above 0.50 excluded | 49 | 0.039 | 1.0000 | effects at or above 0.75 excluded | 83 | 0.252 | 0.8279 | effects at or above 0.65 excluded |
| S2|french_asia_pacific_ex_japan|h6|l3|d3 | French Asia Pacific ex Japan | 140 | 0.324 | -0.073 to 0.721 | 0.126 to 0.522 | 0.6473 | not determined (MDC 0.70) | 47 | 0.169 | 1.0000 | not determined (MDC not reached) | 83 | 0.387 | 0.7713 | not determined (MDC 0.90) |
| S2|french_asia_pacific_ex_japan|h6|l3|d6 | French Asia Pacific ex Japan | 137 | 0.440 | -0.024 to 0.904 | 0.209 to 0.670 | 0.3889 | not determined (MDC 0.80) | 44 | 0.471 | 0.9879 | not determined (MDC not reached) | 83 | 0.442 | 0.8099 | not determined (MDC not reached) |
| S2|french_asia_pacific_ex_japan|h6|l4|level | French Asia Pacific ex Japan | 142 | 0.039 | -0.368 to 0.446 | -0.318 to 0.396 | 1.0000 | effects at or above 0.85 excluded | 49 | 0.096 | 1.0000 | not determined (MDC not reached) | 82 | 0.003 | 1.0000 | not determined (MDC not reached) |
| S2|french_asia_pacific_ex_japan|h6|l4|d1 | French Asia Pacific ex Japan | 141 | 0.162 | -0.089 to 0.412 | 0.025 to 0.298 | 0.9379 | effects at or above 0.50 excluded | 48 | 0.032 | 1.0000 | effects at or above 0.75 excluded | 82 | 0.215 | 0.9365 | effects at or above 0.65 excluded |
| S2|french_asia_pacific_ex_japan|h6|l4|d3 | French Asia Pacific ex Japan | 139 | 0.381 | -0.033 to 0.795 | 0.165 to 0.597 | 0.3766 | not determined (MDC 0.70) | 46 | 0.330 | 0.9997 | not determined (MDC not reached) | 82 | 0.407 | 0.7130 | not determined (MDC 0.90) |
| S2|french_asia_pacific_ex_japan|h6|l4|d6 | French Asia Pacific ex Japan | 136 | 0.422 | -0.032 to 0.877 | 0.175 to 0.670 | 0.4741 | not determined (MDC 0.80) | 43 | 0.557 | 0.9273 | not determined (MDC not reached) | 82 | 0.386 | 0.9285 | not determined (MDC not reached) |
| S2|french_asia_pacific_ex_japan|h6|l5|level | French Asia Pacific ex Japan | 141 | -0.003 | -0.411 to 0.406 | -0.345 to 0.340 | 1.0000 | effects at or above 0.85 excluded | 48 | 0.128 | 1.0000 | not determined (MDC not reached) | 81 | -0.064 | 1.0000 | not determined (MDC not reached) |
| S2|french_asia_pacific_ex_japan|h6|l5|d1 | French Asia Pacific ex Japan | 140 | 0.255 | -0.012 to 0.523 | 0.112 to 0.399 | 0.3945 | not determined (MDC 0.50) | 47 | 0.243 | 0.9978 | effects at or above 0.75 excluded | 81 | 0.263 | 0.7974 | effects at or above 0.65 excluded |
| S2|french_asia_pacific_ex_japan|h6|l5|d3 | French Asia Pacific ex Japan | 138 | 0.386 | -0.013 to 0.784 | 0.157 to 0.614 | 0.3903 | not determined (MDC 0.75) | 45 | 0.497 | 0.9241 | not determined (MDC not reached) | 81 | 0.359 | 0.8856 | effects at or above 0.90 excluded |
| S2|french_asia_pacific_ex_japan|h6|l5|d6 | French Asia Pacific ex Japan | 135 | 0.425 | -0.012 to 0.862 | 0.173 to 0.677 | 0.4784 | not determined (MDC 0.80) | 42 | 0.643 | 0.7815 | not determined (MDC not reached) | 81 | 0.350 | 0.9713 | not determined (MDC not reached) |
| S2|french_asia_pacific_ex_japan|h6|l6|level | French Asia Pacific ex Japan | 140 | -0.071 | -0.491 to 0.349 | -0.384 to 0.241 | 1.0000 | effects at or above 0.85 excluded | 47 | 0.069 | 1.0000 | not determined (MDC not reached) | 80 | -0.147 | 1.0000 | not determined (MDC not reached) |
| S2|french_asia_pacific_ex_japan|h6|l6|d1 | French Asia Pacific ex Japan | 139 | 0.298 | 0.022 to 0.574 | 0.140 to 0.456 | 0.1601 | not determined (MDC 0.50) | 46 | 0.326 | 0.9203 | effects at or above 0.75 excluded | 80 | 0.289 | 0.6899 | effects at or above 0.65 excluded |
| S2|french_asia_pacific_ex_japan|h6|l6|d3 | French Asia Pacific ex Japan | 137 | 0.361 | -0.013 to 0.735 | 0.138 to 0.584 | 0.5357 | effects at or above 0.75 excluded | 44 | 0.540 | 0.8658 | not determined (MDC not reached) | 80 | 0.303 | 0.9743 | effects at or above 0.95 excluded |
| S2|french_asia_pacific_ex_japan|h6|l6|d6 | French Asia Pacific ex Japan | 134 | 0.365 | -0.043 to 0.773 | 0.113 to 0.616 | 0.7192 | effects at or above 0.80 excluded | 41 | 0.586 | 0.9055 | not determined (MDC not reached) | 80 | 0.281 | 0.9964 | not determined (MDC not reached) |
| S2|french_asia_pacific_ex_japan|h12|l1|level | French Asia Pacific ex Japan | 139 | 0.017 | -0.515 to 0.549 | -0.402 to 0.437 | 1.0000 | not determined (MDC not reached) | 46 | -0.056 | 1.0000 | not determined (MDC not reached) | 79 | -0.011 | 1.0000 | not determined (MDC not reached) |
| S2|french_asia_pacific_ex_japan|h12|l1|d1 | French Asia Pacific ex Japan | 138 | 0.261 | -0.016 to 0.538 | 0.107 to 0.415 | 0.4938 | effects at or above 0.55 excluded | 45 | 0.201 | 0.9997 | effects at or above 0.70 excluded | 79 | 0.296 | 0.8505 | effects at or above 0.75 excluded |
| S2|french_asia_pacific_ex_japan|h12|l1|d3 | French Asia Pacific ex Japan | 136 | 0.398 | -0.044 to 0.840 | 0.191 to 0.606 | 0.5436 | not determined (MDC 0.80) | 43 | 0.295 | 0.9999 | not determined (MDC not reached) | 79 | 0.432 | 0.9042 | not determined (MDC not reached) |
| S2|french_asia_pacific_ex_japan|h12|l1|d6 | French Asia Pacific ex Japan | 133 | 0.507 | -0.036 to 1.050 | 0.306 to 0.708 | 0.4533 | not determined (MDC 0.90) | 40 | 0.458 | 0.9974 | not determined (MDC not reached) | 79 | 0.523 | 0.8945 | not determined (MDC not reached) |
| S2|french_asia_pacific_ex_japan|h12|l2|level | French Asia Pacific ex Japan | 138 | -0.060 | -0.605 to 0.484 | -0.436 to 0.316 | 1.0000 | not determined (MDC not reached) | 45 | -0.138 | 1.0000 | not determined (MDC not reached) | 78 | -0.129 | 1.0000 | not determined (MDC not reached) |
| S2|french_asia_pacific_ex_japan|h12|l2|d1 | French Asia Pacific ex Japan | 137 | 0.237 | -0.042 to 0.516 | 0.100 to 0.374 | 0.6575 | effects at or above 0.55 excluded | 44 | 0.176 | 1.0000 | effects at or above 0.70 excluded | 78 | 0.262 | 0.9421 | effects at or above 0.75 excluded |
| S2|french_asia_pacific_ex_japan|h12|l2|d3 | French Asia Pacific ex Japan | 135 | 0.384 | -0.055 to 0.823 | 0.199 to 0.569 | 0.5956 | not determined (MDC 0.80) | 42 | 0.310 | 0.9999 | not determined (MDC not reached) | 78 | 0.411 | 0.9321 | not determined (MDC not reached) |
| S2|french_asia_pacific_ex_japan|h12|l2|d6 | French Asia Pacific ex Japan | 132 | 0.470 | -0.056 to 0.997 | 0.289 to 0.652 | 0.5830 | not determined (MDC 0.95) | 39 | 0.463 | 0.9979 | not determined (MDC not reached) | 78 | 0.474 | 0.9498 | not determined (MDC not reached) |
| S2|french_asia_pacific_ex_japan|h12|l3|level | French Asia Pacific ex Japan | 137 | -0.134 | -0.696 to 0.428 | -0.470 to 0.202 | 1.0000 | not determined (MDC not reached) | 44 | -0.226 | 1.0000 | not determined (MDC not reached) | 77 | -0.232 | 1.0000 | not determined (MDC not reached) |
| S2|french_asia_pacific_ex_japan|h12|l3|d1 | French Asia Pacific ex Japan | 136 | 0.239 | -0.035 to 0.512 | 0.093 to 0.385 | 0.6191 | effects at or above 0.55 excluded | 43 | 0.167 | 1.0000 | effects at or above 0.75 excluded | 77 | 0.267 | 0.9258 | effects at or above 0.75 excluded |
| S2|french_asia_pacific_ex_japan|h12|l3|d3 | French Asia Pacific ex Japan | 134 | 0.394 | -0.041 to 0.828 | 0.219 to 0.569 | 0.5453 | not determined (MDC 0.80) | 41 | 0.347 | 0.9992 | not determined (MDC not reached) | 77 | 0.419 | 0.9225 | not determined (MDC not reached) |
| S2|french_asia_pacific_ex_japan|h12|l3|d6 | French Asia Pacific ex Japan | 131 | 0.440 | -0.066 to 0.946 | 0.246 to 0.634 | 0.6942 | effects at or above 0.95 excluded | 38 | 0.483 | 0.9978 | not determined (MDC not reached) | 77 | 0.437 | 0.9755 | not determined (MDC not reached) |
| S2|french_asia_pacific_ex_japan|h12|l4|level | French Asia Pacific ex Japan | 136 | -0.205 | -0.787 to 0.376 | -0.500 to 0.089 | 0.9998 | not determined (MDC not reached) | 43 | -0.295 | 1.0000 | not determined (MDC not reached) | 76 | -0.333 | 0.9994 | not determined (MDC not reached) |
| S2|french_asia_pacific_ex_japan|h12|l4|d1 | French Asia Pacific ex Japan | 135 | 0.238 | -0.032 to 0.509 | 0.099 to 0.377 | 0.6235 | effects at or above 0.55 excluded | 42 | 0.238 | 0.9979 | effects at or above 0.75 excluded | 76 | 0.251 | 0.9547 | effects at or above 0.75 excluded |
| S2|french_asia_pacific_ex_japan|h12|l4|d3 | French Asia Pacific ex Japan | 133 | 0.406 | -0.023 to 0.835 | 0.231 to 0.581 | 0.4974 | not determined (MDC 0.80) | 40 | 0.409 | 0.9919 | not determined (MDC not reached) | 76 | 0.427 | 0.9173 | not determined (MDC not reached) |
| S2|french_asia_pacific_ex_japan|h12|l4|d6 | French Asia Pacific ex Japan | 130 | 0.392 | -0.096 to 0.880 | 0.183 to 0.601 | 0.8468 | effects at or above 0.95 excluded | 37 | 0.536 | 0.9901 | not determined (MDC not reached) | 76 | 0.368 | 0.9957 | not determined (MDC not reached) |
| S2|french_asia_pacific_ex_japan|h12|l5|level | French Asia Pacific ex Japan | 135 | -0.274 | -0.880 to 0.332 | -0.536 to -0.012 | 0.9982 | not determined (MDC not reached) | 42 | -0.379 | 1.0000 | not determined (MDC not reached) | 75 | -0.429 | 0.9956 | not determined (MDC not reached) |
| S2|french_asia_pacific_ex_japan|h12|l5|d1 | French Asia Pacific ex Japan | 134 | 0.253 | -0.017 to 0.523 | 0.096 to 0.410 | 0.5304 | effects at or above 0.55 excluded | 41 | 0.253 | 0.9980 | effects at or above 0.80 excluded | 75 | 0.273 | 0.9241 | effects at or above 0.75 excluded |
| S2|french_asia_pacific_ex_japan|h12|l5|d3 | French Asia Pacific ex Japan | 132 | 0.357 | -0.049 to 0.764 | 0.174 to 0.541 | 0.7192 | effects at or above 0.80 excluded | 39 | 0.385 | 0.9987 | not determined (MDC not reached) | 75 | 0.360 | 0.9814 | not determined (MDC not reached) |
| S2|french_asia_pacific_ex_japan|h12|l5|d6 | French Asia Pacific ex Japan | 129 | 0.344 | -0.129 to 0.817 | 0.115 to 0.573 | 0.9395 | effects at or above 0.95 excluded | 36 | 0.514 | 0.9954 | not determined (MDC not reached) | 75 | 0.304 | 0.9992 | not determined (MDC not reached) |
| S2|french_asia_pacific_ex_japan|h12|l6|level | French Asia Pacific ex Japan | 134 | -0.342 | -0.977 to 0.293 | -0.577 to -0.107 | 0.9883 | not determined (MDC not reached) | 41 | -0.447 | 0.9993 | not determined (MDC not reached) | 74 | -0.526 | 0.9722 | not determined (MDC not reached) |
| S2|french_asia_pacific_ex_japan|h12|l6|d1 | French Asia Pacific ex Japan | 133 | 0.259 | 0.001 to 0.517 | 0.096 to 0.422 | 0.5034 | effects at or above 0.55 excluded | 40 | 0.280 | 0.9913 | effects at or above 0.80 excluded | 74 | 0.280 | 0.9194 | effects at or above 0.80 excluded |
| S2|french_asia_pacific_ex_japan|h12|l6|d3 | French Asia Pacific ex Japan | 131 | 0.297 | -0.086 to 0.681 | 0.089 to 0.505 | 0.9146 | effects at or above 0.80 excluded | 38 | 0.375 | 0.9992 | not determined (MDC not reached) | 74 | 0.284 | 0.9988 | not determined (MDC not reached) |
| S2|french_asia_pacific_ex_japan|h12|l6|d6 | French Asia Pacific ex Japan | 128 | 0.280 | -0.181 to 0.741 | 0.048 to 0.512 | 0.9883 | effects at or above 0.95 excluded | 35 | 0.504 | 0.9978 | not determined (MDC not reached) | 74 | 0.221 | 1.0000 | not determined (MDC not reached) |
| S2|french_north_america|h1|l1|level | French North America | 150 | 0.102 | -0.056 to 0.259 | -0.036 to 0.239 | 0.9651 | effects at or above 0.35 excluded | 57 | 0.136 | 1.0000 | effects at or above 0.55 excluded | 90 | 0.101 | 0.9972 | effects at or above 0.45 excluded |
| S2|french_north_america|h1|l1|d1 | French North America | 149 | 0.112 | -0.008 to 0.232 | -0.006 to 0.230 | 0.9824 | effects at or above 0.40 excluded | 56 | 0.047 | 1.0000 | effects at or above 0.60 excluded | 90 | 0.132 | 0.9936 | effects at or above 0.55 excluded |
| S2|french_north_america|h1|l1|d3 | French North America | 147 | 0.161 | -0.009 to 0.332 | 0.053 to 0.270 | 0.5751 | effects at or above 0.40 excluded | 54 | -0.040 | 1.0000 | effects at or above 0.60 excluded | 90 | 0.226 | 0.4189 | not determined (MDC 0.45) |
| S2|french_north_america|h1|l1|d6 | French North America | 144 | 0.156 | -0.037 to 0.350 | 0.050 to 0.263 | 0.6443 | effects at or above 0.40 excluded | 51 | -0.009 | 1.0000 | effects at or above 0.60 excluded | 90 | 0.207 | 0.5380 | not determined (MDC 0.45) |
| S2|french_north_america|h1|l2|level | French North America | 149 | 0.067 | -0.094 to 0.228 | -0.076 to 0.210 | 0.9987 | effects at or above 0.35 excluded | 56 | 0.120 | 1.0000 | effects at or above 0.60 excluded | 89 | 0.070 | 0.9999 | effects at or above 0.45 excluded |
| S2|french_north_america|h1|l2|d1 | French North America | 148 | 0.067 | -0.096 to 0.230 | -0.070 to 0.205 | 0.9997 | effects at or above 0.40 excluded | 55 | -0.168 | 0.9999 | effects at or above 0.65 excluded | 89 | 0.152 | 0.9755 | effects at or above 0.55 excluded |
| S2|french_north_america|h1|l2|d3 | French North America | 146 | 0.074 | -0.100 to 0.249 | -0.063 to 0.211 | 0.9987 | effects at or above 0.40 excluded | 53 | -0.124 | 1.0000 | effects at or above 0.60 excluded | 89 | 0.137 | 0.9823 | effects at or above 0.50 excluded |
| S2|french_north_america|h1|l2|d6 | French North America | 143 | 0.129 | -0.065 to 0.323 | 0.006 to 0.253 | 0.8848 | effects at or above 0.40 excluded | 50 | 0.016 | 1.0000 | effects at or above 0.60 excluded | 89 | 0.164 | 0.8786 | effects at or above 0.45 excluded |
| S2|french_north_america|h1|l3|level | French North America | 148 | 0.044 | -0.120 to 0.208 | -0.102 to 0.190 | 1.0000 | effects at or above 0.35 excluded | 55 | 0.184 | 0.9972 | effects at or above 0.60 excluded | 88 | 0.005 | 1.0000 | effects at or above 0.45 excluded |
| S2|french_north_america|h1|l3|d1 | French North America | 147 | 0.119 | -0.065 to 0.303 | -0.000 to 0.238 | 0.9724 | effects at or above 0.45 excluded | 54 | 0.045 | 1.0000 | effects at or above 0.65 excluded | 88 | 0.144 | 0.9842 | effects at or above 0.55 excluded |
| S2|french_north_america|h1|l3|d3 | French North America | 145 | 0.046 | -0.131 to 0.222 | -0.088 to 0.179 | 1.0000 | effects at or above 0.40 excluded | 52 | -0.025 | 1.0000 | effects at or above 0.65 excluded | 88 | 0.059 | 1.0000 | effects at or above 0.50 excluded |
| S2|french_north_america|h1|l3|d6 | French North America | 142 | 0.151 | -0.042 to 0.343 | 0.042 to 0.259 | 0.6934 | effects at or above 0.40 excluded | 49 | 0.129 | 1.0000 | effects at or above 0.60 excluded | 88 | 0.157 | 0.9086 | effects at or above 0.45 excluded |
| S2|french_north_america|h1|l4|level | French North America | 147 | 0.002 | -0.162 to 0.166 | -0.149 to 0.153 | 1.0000 | effects at or above 0.35 excluded | 54 | 0.133 | 1.0000 | effects at or above 0.60 excluded | 87 | -0.023 | 1.0000 | effects at or above 0.45 excluded |
| S2|french_north_america|h1|l4|d1 | French North America | 146 | -0.049 | -0.210 to 0.112 | -0.195 to 0.097 | 1.0000 | effects at or above 0.45 excluded | 53 | -0.107 | 1.0000 | effects at or above 0.65 excluded | 87 | -0.036 | 1.0000 | effects at or above 0.55 excluded |
| S2|french_north_america|h1|l4|d3 | French North America | 144 | 0.084 | -0.121 to 0.288 | -0.064 to 0.231 | 0.9960 | effects at or above 0.40 excluded | 51 | 0.045 | 1.0000 | effects at or above 0.65 excluded | 87 | 0.095 | 0.9992 | effects at or above 0.45 excluded |
| S2|french_north_america|h1|l4|d6 | French North America | 141 | 0.119 | -0.060 to 0.298 | 0.008 to 0.230 | 0.9112 | effects at or above 0.35 excluded | 48 | 0.117 | 1.0000 | effects at or above 0.60 excluded | 87 | 0.130 | 0.9750 | effects at or above 0.45 excluded |
| S2|french_north_america|h1|l5|level | French North America | 146 | 0.025 | -0.143 to 0.192 | -0.127 to 0.176 | 1.0000 | effects at or above 0.35 excluded | 53 | 0.228 | 0.9385 | effects at or above 0.60 excluded | 86 | -0.012 | 1.0000 | effects at or above 0.45 excluded |
| S2|french_north_america|h1|l5|d1 | French North America | 145 | 0.018 | -0.127 to 0.164 | -0.120 to 0.157 | 1.0000 | effects at or above 0.45 excluded | 52 | 0.030 | 1.0000 | effects at or above 0.65 excluded | 86 | 0.003 | 1.0000 | effects at or above 0.55 excluded |
| S2|french_north_america|h1|l5|d3 | French North America | 143 | 0.121 | -0.065 to 0.308 | -0.014 to 0.257 | 0.9228 | effects at or above 0.40 excluded | 50 | 0.139 | 1.0000 | effects at or above 0.60 excluded | 86 | 0.117 | 0.9928 | effects at or above 0.45 excluded |
| S2|french_north_america|h1|l5|d6 | French North America | 140 | 0.167 | -0.018 to 0.351 | 0.063 to 0.271 | 0.5235 | effects at or above 0.40 excluded | 47 | 0.197 | 0.9950 | effects at or above 0.60 excluded | 86 | 0.172 | 0.8389 | effects at or above 0.45 excluded |
| S2|french_north_america|h1|l6|level | French North America | 145 | 0.012 | -0.162 to 0.187 | -0.154 to 0.179 | 1.0000 | effects at or above 0.35 excluded | 52 | 0.166 | 0.9992 | effects at or above 0.60 excluded | 85 | -0.022 | 1.0000 | effects at or above 0.45 excluded |
| S2|french_north_america|h1|l6|d1 | French North America | 144 | 0.184 | -0.086 to 0.454 | 0.016 to 0.352 | 0.6000 | not determined (MDC 0.45) | 51 | 0.142 | 1.0000 | effects at or above 0.65 excluded | 85 | 0.211 | 0.7731 | not determined (MDC 0.55) |
| S2|french_north_america|h1|l6|d3 | French North America | 142 | 0.186 | -0.003 to 0.376 | 0.067 to 0.306 | 0.3329 | effects at or above 0.40 excluded | 49 | 0.217 | 0.9800 | effects at or above 0.60 excluded | 85 | 0.186 | 0.7714 | effects at or above 0.50 excluded |
| S2|french_north_america|h1|l6|d6 | French North America | 139 | 0.179 | -0.005 to 0.364 | 0.064 to 0.295 | 0.4155 | effects at or above 0.40 excluded | 46 | 0.222 | 0.9843 | effects at or above 0.60 excluded | 85 | 0.189 | 0.7492 | effects at or above 0.50 excluded |
| S2|french_north_america|h3|l1|level | French North America | 148 | 0.143 | -0.173 to 0.458 | -0.063 to 0.348 | 0.9964 | effects at or above 0.60 excluded | 55 | 0.202 | 1.0000 | effects at or above 0.90 excluded | 88 | 0.120 | 1.0000 | effects at or above 0.80 excluded |
| S2|french_north_america|h3|l1|d1 | French North America | 147 | 0.196 | -0.015 to 0.408 | 0.078 to 0.315 | 0.5549 | effects at or above 0.45 excluded | 54 | -0.043 | 1.0000 | effects at or above 0.65 excluded | 88 | 0.283 | 0.4044 | not determined (MDC 0.55) |
| S2|french_north_america|h3|l1|d3 | French North America | 145 | 0.187 | -0.130 to 0.504 | 0.021 to 0.353 | 0.9620 | effects at or above 0.60 excluded | 52 | -0.114 | 1.0000 | effects at or above 0.90 excluded | 88 | 0.283 | 0.8897 | effects at or above 0.75 excluded |
| S2|french_north_america|h3|l1|d6 | French North America | 142 | 0.291 | -0.085 to 0.666 | 0.116 to 0.466 | 0.5741 | not determined (MDC 0.65) | 49 | 0.079 | 1.0000 | effects at or above 0.95 excluded | 88 | 0.356 | 0.6467 | not determined (MDC 0.75) |
| S2|french_north_america|h3|l2|level | French North America | 147 | 0.077 | -0.240 to 0.395 | -0.146 to 0.300 | 1.0000 | effects at or above 0.60 excluded | 54 | 0.199 | 1.0000 | effects at or above 0.90 excluded | 87 | 0.038 | 1.0000 | effects at or above 0.80 excluded |
| S2|french_north_america|h3|l2|d1 | French North America | 146 | 0.092 | -0.125 to 0.309 | -0.031 to 0.215 | 0.9985 | effects at or above 0.45 excluded | 53 | -0.148 | 1.0000 | effects at or above 0.65 excluded | 87 | 0.175 | 0.9773 | effects at or above 0.60 excluded |
| S2|french_north_america|h3|l2|d3 | French North America | 144 | 0.136 | -0.186 to 0.459 | -0.037 to 0.310 | 0.9975 | effects at or above 0.60 excluded | 51 | -0.065 | 1.0000 | effects at or above 0.90 excluded | 87 | 0.195 | 0.9954 | effects at or above 0.75 excluded |
| S2|french_north_america|h3|l2|d6 | French North America | 141 | 0.267 | -0.095 to 0.630 | 0.096 to 0.439 | 0.6849 | not determined (MDC 0.60) | 48 | 0.140 | 1.0000 | effects at or above 0.90 excluded | 87 | 0.304 | 0.8548 | not determined (MDC 0.75) |
| S2|french_north_america|h3|l3|level | French North America | 146 | 0.049 | -0.273 to 0.370 | -0.192 to 0.289 | 1.0000 | effects at or above 0.60 excluded | 53 | 0.270 | 0.9994 | effects at or above 0.85 excluded | 86 | -0.017 | 1.0000 | effects at or above 0.80 excluded |
| S2|french_north_america|h3|l3|d1 | French North America | 145 | 0.060 | -0.159 to 0.278 | -0.085 to 0.205 | 1.0000 | effects at or above 0.45 excluded | 52 | -0.012 | 1.0000 | effects at or above 0.70 excluded | 86 | 0.076 | 1.0000 | effects at or above 0.60 excluded |
| S2|french_north_america|h3|l3|d3 | French North America | 143 | 0.167 | -0.165 to 0.500 | -0.003 to 0.338 | 0.9836 | effects at or above 0.60 excluded | 50 | 0.093 | 1.0000 | effects at or above 0.90 excluded | 86 | 0.180 | 0.9972 | effects at or above 0.75 excluded |
| S2|french_north_america|h3|l3|d6 | French North America | 140 | 0.292 | -0.063 to 0.646 | 0.133 to 0.451 | 0.5217 | not determined (MDC 0.60) | 47 | 0.240 | 1.0000 | effects at or above 0.90 excluded | 86 | 0.306 | 0.8437 | not determined (MDC 0.75) |
| S2|french_north_america|h3|l4|level | French North America | 145 | 0.027 | -0.303 to 0.357 | -0.236 to 0.291 | 1.0000 | effects at or above 0.60 excluded | 52 | 0.255 | 0.9999 | effects at or above 0.85 excluded | 85 | -0.036 | 1.0000 | effects at or above 0.80 excluded |
| S2|french_north_america|h3|l4|d1 | French North America | 144 | 0.101 | -0.151 to 0.354 | -0.026 to 0.229 | 0.9959 | effects at or above 0.45 excluded | 51 | 0.038 | 1.0000 | effects at or above 0.70 excluded | 85 | 0.117 | 0.9992 | effects at or above 0.55 excluded |
| S2|french_north_america|h3|l4|d3 | French North America | 142 | 0.262 | -0.100 to 0.625 | 0.091 to 0.434 | 0.6091 | not determined (MDC 0.60) | 49 | 0.236 | 1.0000 | effects at or above 0.90 excluded | 85 | 0.265 | 0.9060 | not determined (MDC 0.75) |
| S2|french_north_america|h3|l4|d6 | French North America | 139 | 0.309 | -0.038 to 0.656 | 0.157 to 0.462 | 0.4265 | not determined (MDC 0.60) | 46 | 0.279 | 0.9996 | effects at or above 0.90 excluded | 85 | 0.324 | 0.7955 | effects at or above 0.80 excluded |
| S2|french_north_america|h3|l5|level | French North America | 144 | -0.000 | -0.326 to 0.325 | -0.279 to 0.279 | 1.0000 | effects at or above 0.65 excluded | 51 | 0.264 | 0.9999 | effects at or above 0.90 excluded | 84 | -0.075 | 1.0000 | effects at or above 0.80 excluded |
| S2|french_north_america|h3|l5|d1 | French North America | 143 | 0.154 | -0.078 to 0.386 | 0.032 to 0.276 | 0.8884 | effects at or above 0.45 excluded | 50 | 0.147 | 1.0000 | effects at or above 0.65 excluded | 84 | 0.148 | 0.9922 | effects at or above 0.55 excluded |
| S2|french_north_america|h3|l5|d3 | French North America | 141 | 0.274 | -0.027 to 0.575 | 0.124 to 0.424 | 0.5360 | effects at or above 0.60 excluded | 48 | 0.270 | 0.9994 | effects at or above 0.85 excluded | 84 | 0.274 | 0.8983 | effects at or above 0.75 excluded |
| S2|french_north_america|h3|l5|d6 | French North America | 138 | 0.297 | -0.021 to 0.614 | 0.146 to 0.447 | 0.5418 | effects at or above 0.65 excluded | 45 | 0.292 | 0.9996 | effects at or above 0.95 excluded | 84 | 0.306 | 0.8664 | effects at or above 0.80 excluded |
| S2|french_north_america|h3|l6|level | French North America | 143 | -0.050 | -0.381 to 0.281 | -0.326 to 0.227 | 1.0000 | effects at or above 0.65 excluded | 50 | 0.174 | 1.0000 | effects at or above 0.90 excluded | 83 | -0.122 | 1.0000 | effects at or above 0.80 excluded |
| S2|french_north_america|h3|l6|d1 | French North America | 142 | 0.233 | -0.002 to 0.468 | 0.129 to 0.337 | 0.2680 | not determined (MDC 0.45) | 49 | 0.229 | 0.9887 | effects at or above 0.65 excluded | 83 | 0.237 | 0.7400 | effects at or above 0.60 excluded |
| S2|french_north_america|h3|l6|d3 | French North America | 140 | 0.286 | 0.012 to 0.559 | 0.157 to 0.414 | 0.5151 | effects at or above 0.60 excluded | 47 | 0.277 | 0.9993 | effects at or above 0.90 excluded | 83 | 0.292 | 0.8697 | effects at or above 0.75 excluded |
| S2|french_north_america|h3|l6|d6 | French North America | 137 | 0.262 | -0.037 to 0.560 | 0.105 to 0.418 | 0.7571 | effects at or above 0.65 excluded | 44 | 0.269 | 1.0000 | effects at or above 0.95 excluded | 83 | 0.269 | 0.9523 | effects at or above 0.80 excluded |
| S2|french_north_america|h6|l1|level | French North America | 145 | 0.133 | -0.341 to 0.607 | -0.255 to 0.522 | 0.9999 | effects at or above 0.85 excluded | 52 | 0.281 | 1.0000 | not determined (MDC not reached) | 85 | 0.066 | 1.0000 | not determined (MDC not reached) |
| S2|french_north_america|h6|l1|d1 | French North America | 144 | 0.229 | -0.052 to 0.511 | 0.086 to 0.373 | 0.5620 | not determined (MDC 0.50) | 51 | -0.006 | 1.0000 | effects at or above 0.75 excluded | 85 | 0.301 | 0.5399 | not determined (MDC 0.65) |
| S2|french_north_america|h6|l1|d3 | French North America | 142 | 0.348 | -0.096 to 0.792 | 0.137 to 0.558 | 0.5219 | not determined (MDC 0.70) | 49 | 0.092 | 1.0000 | not determined (MDC not reached) | 85 | 0.416 | 0.6519 | not determined (MDC 0.85) |
| S2|french_north_america|h6|l1|d6 | French North America | 139 | 0.464 | -0.063 to 0.991 | 0.258 to 0.670 | 0.2537 | not determined (MDC 0.80) | 46 | 0.247 | 1.0000 | not determined (MDC not reached) | 85 | 0.514 | 0.5490 | not determined (MDC not reached) |
| S2|french_north_america|h6|l2|level | French North America | 144 | 0.061 | -0.409 to 0.532 | -0.349 to 0.472 | 1.0000 | effects at or above 0.85 excluded | 51 | 0.289 | 1.0000 | not determined (MDC not reached) | 84 | -0.026 | 1.0000 | not determined (MDC not reached) |
| S2|french_north_america|h6|l2|d1 | French North America | 143 | 0.190 | -0.095 to 0.474 | 0.037 to 0.342 | 0.8415 | effects at or above 0.50 excluded | 50 | -0.002 | 1.0000 | effects at or above 0.75 excluded | 84 | 0.244 | 0.8665 | effects at or above 0.65 excluded |
| S2|french_north_america|h6|l2|d3 | French North America | 141 | 0.319 | -0.110 to 0.748 | 0.115 to 0.523 | 0.6499 | not determined (MDC 0.70) | 48 | 0.143 | 1.0000 | not determined (MDC not reached) | 84 | 0.358 | 0.8576 | not determined (MDC 0.90) |
| S2|french_north_america|h6|l2|d6 | French North America | 138 | 0.434 | -0.055 to 0.924 | 0.239 to 0.629 | 0.3614 | not determined (MDC 0.80) | 45 | 0.324 | 1.0000 | not determined (MDC not reached) | 84 | 0.458 | 0.7526 | not determined (MDC not reached) |
| S2|french_north_america|h6|l3|level | French North America | 143 | 0.001 | -0.476 to 0.478 | -0.420 to 0.422 | 1.0000 | effects at or above 0.85 excluded | 50 | 0.279 | 1.0000 | not determined (MDC not reached) | 83 | -0.103 | 1.0000 | not determined (MDC not reached) |
| S2|french_north_america|h6|l3|d1 | French North America | 142 | 0.228 | -0.054 to 0.509 | 0.091 to 0.364 | 0.5741 | not determined (MDC 0.50) | 49 | 0.167 | 1.0000 | effects at or above 0.75 excluded | 83 | 0.240 | 0.8783 | effects at or above 0.65 excluded |
| S2|french_north_america|h6|l3|d3 | French North America | 140 | 0.352 | -0.067 to 0.771 | 0.168 to 0.537 | 0.4714 | not determined (MDC 0.70) | 47 | 0.272 | 1.0000 | not determined (MDC not reached) | 83 | 0.361 | 0.8457 | not determined (MDC 0.90) |
| S2|french_north_america|h6|l3|d6 | French North America | 137 | 0.425 | -0.042 to 0.891 | 0.240 to 0.610 | 0.4155 | not determined (MDC 0.80) | 44 | 0.384 | 0.9991 | not determined (MDC not reached) | 83 | 0.429 | 0.8400 | not determined (MDC not reached) |
| S2|french_north_america|h6|l4|level | French North America | 142 | -0.072 | -0.560 to 0.416 | -0.505 to 0.361 | 1.0000 | effects at or above 0.85 excluded | 49 | 0.177 | 1.0000 | not determined (MDC not reached) | 82 | -0.165 | 1.0000 | not determined (MDC not reached) |
| S2|french_north_america|h6|l4|d1 | French North America | 141 | 0.176 | -0.084 to 0.436 | 0.032 to 0.320 | 0.8715 | effects at or above 0.50 excluded | 48 | 0.084 | 1.0000 | effects at or above 0.75 excluded | 82 | 0.193 | 0.9738 | effects at or above 0.65 excluded |
| S2|french_north_america|h6|l4|d3 | French North America | 139 | 0.370 | -0.043 to 0.782 | 0.186 to 0.553 | 0.3878 | not determined (MDC 0.70) | 46 | 0.280 | 1.0000 | not determined (MDC not reached) | 82 | 0.382 | 0.7995 | not determined (MDC 0.90) |
| S2|french_north_america|h6|l4|d6 | French North America | 136 | 0.376 | -0.065 to 0.817 | 0.170 to 0.582 | 0.6434 | not determined (MDC 0.80) | 43 | 0.369 | 0.9999 | not determined (MDC not reached) | 82 | 0.378 | 0.9398 | not determined (MDC not reached) |
| S2|french_north_america|h6|l5|level | French North America | 141 | -0.125 | -0.628 to 0.379 | -0.568 to 0.318 | 1.0000 | effects at or above 0.85 excluded | 48 | 0.143 | 1.0000 | not determined (MDC not reached) | 81 | -0.218 | 0.9997 | not determined (MDC not reached) |
| S2|french_north_america|h6|l5|d1 | French North America | 140 | 0.253 | -0.016 to 0.522 | 0.127 to 0.379 | 0.3948 | not determined (MDC 0.50) | 47 | 0.234 | 0.9981 | effects at or above 0.75 excluded | 81 | 0.250 | 0.8554 | effects at or above 0.65 excluded |
| S2|french_north_america|h6|l5|d3 | French North America | 138 | 0.356 | -0.025 to 0.738 | 0.177 to 0.536 | 0.5026 | not determined (MDC 0.70) | 45 | 0.344 | 0.9994 | not determined (MDC not reached) | 81 | 0.360 | 0.8783 | effects at or above 0.90 excluded |
| S2|french_north_america|h6|l5|d6 | French North America | 135 | 0.373 | -0.048 to 0.795 | 0.156 to 0.590 | 0.6773 | effects at or above 0.80 excluded | 42 | 0.460 | 0.9945 | not determined (MDC not reached) | 81 | 0.347 | 0.9732 | not determined (MDC not reached) |
| S2|french_north_america|h6|l6|level | French North America | 140 | -0.201 | -0.722 to 0.320 | -0.629 to 0.227 | 0.9979 | effects at or above 0.85 excluded | 47 | 0.044 | 1.0000 | not determined (MDC not reached) | 80 | -0.290 | 0.9972 | not determined (MDC not reached) |
| S2|french_north_america|h6|l6|d1 | French North America | 139 | 0.261 | -0.010 to 0.532 | 0.117 to 0.406 | 0.3565 | not determined (MDC 0.50) | 46 | 0.182 | 1.0000 | effects at or above 0.75 excluded | 80 | 0.278 | 0.7492 | effects at or above 0.65 excluded |
| S2|french_north_america|h6|l6|d3 | French North America | 137 | 0.309 | -0.052 to 0.670 | 0.126 to 0.492 | 0.7616 | effects at or above 0.75 excluded | 44 | 0.306 | 1.0000 | not determined (MDC not reached) | 80 | 0.313 | 0.9647 | effects at or above 0.95 excluded |
| S2|french_north_america|h6|l6|d6 | French North America | 134 | 0.304 | -0.089 to 0.697 | 0.081 to 0.527 | 0.9046 | effects at or above 0.80 excluded | 41 | 0.439 | 0.9978 | not determined (MDC not reached) | 80 | 0.267 | 0.9982 | not determined (MDC not reached) |
| S2|french_north_america|h12|l1|level | French North America | 139 | -0.106 | -0.729 to 0.517 | -0.634 to 0.422 | 1.0000 | not determined (MDC not reached) | 46 | 0.127 | 1.0000 | not determined (MDC not reached) | 79 | -0.218 | 1.0000 | not determined (MDC not reached) |
| S2|french_north_america|h12|l1|d1 | French North America | 138 | 0.264 | -0.027 to 0.554 | 0.108 to 0.420 | 0.4600 | not determined (MDC 0.55) | 45 | 0.142 | 1.0000 | effects at or above 0.70 excluded | 79 | 0.318 | 0.7734 | effects at or above 0.75 excluded |
| S2|french_north_america|h12|l1|d3 | French North America | 136 | 0.403 | -0.058 to 0.865 | 0.187 to 0.619 | 0.5060 | not determined (MDC 0.80) | 43 | 0.209 | 1.0000 | not determined (MDC not reached) | 79 | 0.457 | 0.8585 | not determined (MDC not reached) |
| S2|french_north_america|h12|l1|d6 | French North America | 133 | 0.512 | -0.025 to 1.049 | 0.318 to 0.707 | 0.4147 | not determined (MDC 0.90) | 40 | 0.487 | 0.9919 | not determined (MDC not reached) | 79 | 0.516 | 0.9045 | not determined (MDC not reached) |
| S2|french_north_america|h12|l2|level | French North America | 138 | -0.187 | -0.836 to 0.461 | -0.696 to 0.321 | 0.9999 | not determined (MDC not reached) | 45 | 0.056 | 1.0000 | not determined (MDC not reached) | 78 | -0.337 | 0.9992 | not determined (MDC not reached) |
| S2|french_north_america|h12|l2|d1 | French North America | 137 | 0.252 | -0.043 to 0.548 | 0.093 to 0.412 | 0.5551 | effects at or above 0.55 excluded | 44 | 0.095 | 1.0000 | effects at or above 0.70 excluded | 78 | 0.297 | 0.8658 | effects at or above 0.75 excluded |
| S2|french_north_america|h12|l2|d3 | French North America | 135 | 0.395 | -0.050 to 0.840 | 0.197 to 0.593 | 0.5326 | not determined (MDC 0.80) | 42 | 0.313 | 0.9999 | not determined (MDC not reached) | 78 | 0.407 | 0.9371 | not determined (MDC not reached) |
| S2|french_north_america|h12|l2|d6 | French North America | 132 | 0.480 | -0.027 to 0.987 | 0.296 to 0.664 | 0.5294 | not determined (MDC 0.90) | 39 | 0.514 | 0.9893 | not determined (MDC not reached) | 78 | 0.462 | 0.9587 | not determined (MDC not reached) |
| S2|french_north_america|h12|l3|level | French North America | 137 | -0.267 | -0.944 to 0.411 | -0.742 to 0.209 | 0.9982 | not determined (MDC not reached) | 44 | 0.002 | 1.0000 | not determined (MDC not reached) | 77 | -0.441 | 0.9929 | not determined (MDC not reached) |
| S2|french_north_america|h12|l3|d1 | French North America | 136 | 0.230 | -0.047 to 0.507 | 0.083 to 0.377 | 0.6744 | effects at or above 0.55 excluded | 43 | 0.147 | 1.0000 | effects at or above 0.75 excluded | 77 | 0.246 | 0.9609 | effects at or above 0.75 excluded |
| S2|french_north_america|h12|l3|d3 | French North America | 134 | 0.382 | -0.040 to 0.804 | 0.216 to 0.549 | 0.5786 | not determined (MDC 0.80) | 41 | 0.401 | 0.9924 | not determined (MDC not reached) | 77 | 0.367 | 0.9722 | not determined (MDC not reached) |
| S2|french_north_america|h12|l3|d6 | French North America | 131 | 0.437 | -0.038 to 0.912 | 0.250 to 0.624 | 0.6923 | not determined (MDC 0.90) | 38 | 0.545 | 0.9822 | not determined (MDC not reached) | 77 | 0.410 | 0.9863 | not determined (MDC not reached) |
| S2|french_north_america|h12|l4|level | French North America | 136 | -0.337 | -1.043 to 0.369 | -0.767 to 0.093 | 0.9875 | not determined (MDC not reached) | 43 | -0.070 | 1.0000 | not determined (MDC not reached) | 76 | -0.515 | 0.9722 | not determined (MDC not reached) |
| S2|french_north_america|h12|l4|d1 | French North America | 135 | 0.251 | -0.012 to 0.513 | 0.124 to 0.377 | 0.5343 | effects at or above 0.55 excluded | 42 | 0.343 | 0.8292 | effects at or above 0.75 excluded | 76 | 0.220 | 0.9849 | effects at or above 0.75 excluded |
| S2|french_north_america|h12|l4|d3 | French North America | 133 | 0.409 | 0.003 to 0.815 | 0.260 to 0.558 | 0.4683 | not determined (MDC 0.80) | 40 | 0.546 | 0.7706 | not determined (MDC not reached) | 76 | 0.373 | 0.9703 | not determined (MDC not reached) |
| S2|french_north_america|h12|l4|d6 | French North America | 130 | 0.382 | -0.068 to 0.832 | 0.182 to 0.583 | 0.8622 | effects at or above 0.95 excluded | 37 | 0.597 | 0.9526 | not determined (MDC not reached) | 76 | 0.339 | 0.9984 | not determined (MDC not reached) |
| S2|french_north_america|h12|l5|level | French North America | 135 | -0.411 | -1.146 to 0.324 | -0.794 to -0.029 | 0.9421 | not determined (MDC not reached) | 42 | -0.209 | 1.0000 | not determined (MDC not reached) | 75 | -0.587 | 0.9300 | not determined (MDC not reached) |
| S2|french_north_america|h12|l5|d1 | French North America | 134 | 0.229 | -0.026 to 0.484 | 0.102 to 0.355 | 0.6836 | effects at or above 0.55 excluded | 41 | 0.273 | 0.9930 | effects at or above 0.80 excluded | 75 | 0.217 | 0.9884 | effects at or above 0.75 excluded |
| S2|french_north_america|h12|l5|d3 | French North America | 132 | 0.364 | -0.015 to 0.743 | 0.212 to 0.516 | 0.6783 | effects at or above 0.80 excluded | 39 | 0.469 | 0.9717 | not determined (MDC not reached) | 75 | 0.332 | 0.9911 | not determined (MDC not reached) |
| S2|french_north_america|h12|l5|d6 | French North America | 129 | 0.303 | -0.133 to 0.739 | 0.081 to 0.525 | 0.9764 | effects at or above 0.95 excluded | 36 | 0.511 | 0.9946 | not determined (MDC not reached) | 75 | 0.261 | 0.9998 | not determined (MDC not reached) |
| S2|french_north_america|h12|l6|level | French North America | 134 | -0.479 | -1.239 to 0.280 | -0.806 to -0.152 | 0.8448 | not determined (MDC not reached) | 41 | -0.332 | 1.0000 | not determined (MDC not reached) | 74 | -0.652 | 0.8633 | not determined (MDC not reached) |
| S2|french_north_america|h12|l6|d1 | French North America | 133 | 0.275 | 0.028 to 0.523 | 0.146 to 0.405 | 0.3862 | effects at or above 0.55 excluded | 40 | 0.410 | 0.5752 | not determined (MDC 0.75) | 74 | 0.259 | 0.9535 | effects at or above 0.80 excluded |
| S2|french_north_america|h12|l6|d3 | French North America | 131 | 0.306 | -0.050 to 0.661 | 0.123 to 0.488 | 0.8927 | effects at or above 0.80 excluded | 38 | 0.419 | 0.9950 | not determined (MDC not reached) | 74 | 0.285 | 0.9986 | not determined (MDC not reached) |
| S2|french_north_america|h12|l6|d6 | French North America | 128 | 0.227 | -0.201 to 0.655 | -0.002 to 0.455 | 0.9979 | effects at or above 0.95 excluded | 35 | 0.493 | 0.9978 | not determined (MDC not reached) | 74 | 0.170 | 1.0000 | not determined (MDC not reached) |

<!-- file:research/phase2/v2/protocol.toml --> <!-- cell:03_secondary/c05 --> <!-- cell:03_secondary/c06 --> <!-- cell:03_secondary/c07 --> <!-- cell:01_panel/c02 -->
