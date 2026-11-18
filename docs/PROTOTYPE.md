# GLI v1.0 notebook prototype: results for gate G2

Status: awaiting gate G2. This document is generated from the executed notebooks' results files by `research/phase1/build_prototype_doc.py`; no number in it is typed by hand, and each one is followed by a hidden marker that names the notebook cell (or file) it came from. Every number is current vintage: the history as published on the pull date, not point-in-time vintages. The document reports what was run. It does not recommend adopting any change, variant or reading; the owner decides at G2.

## Summary for the owner

This is the first time the frozen GLI v1.0 formula has been run on real data. It is a research prototype: the formula lives in research code only (decision K36) and no service code exists. At gate G2 you decide whether GLI v1.0 is approved as it stands. What follows is what was found, in plain terms, and what each finding does and does not show.

- **A history now exists.** The index produced 153<!-- cell:01_history/c02 --> monthly prints, from 2014-01<!-- cell:01_history/c02 --> to 2026-09<!-- cell:01_history/c02 -->. The latest, 2026-09<!-- cell:01_history/c03 -->, scores 29.7<!-- cell:01_history/c03 --> and sits in the band Tightening<!-- cell:01_history/c03 -->. A score from 0 to 100 is a conditions gauge: it says where liquidity growth stands compared with the previous ten years of its own history. It is not a forecast and not advice.
- **The five bands are used very unevenly.** If scores were spread evenly over the scale, the bands would hold 16/15/38/15/16 percent of the prints. Here Crunch holds 35.9%<!-- cell:01_history/c05 -->, Tightening 24.2%<!-- cell:01_history/c05 -->, Neutral 26.1%<!-- cell:01_history/c05 -->, Expanding 2.0%<!-- cell:01_history/c05 --> and Abundant 11.8%<!-- cell:01_history/c05 -->. The pre-registered test calls this far from even: **band trigger met<!-- cell:01_history/c06 -->**, N = 153<!-- cell:01_history/c02 -->. Proposal for the owner, not applied: propose replacing band edges with empirical percentiles.<!-- cell:01_history/c06 --><!-- prereg:preregistered.toml --> The test was calibrated on invented data through the real pipeline (see "Assumptions and gaps" for the order of work).
- **Pillars 1 and 2 move together, but not past the line drawn in advance.** r(z1, z2) is 0.737<!-- cell:01_history/c07 --> against a line of 0.80<!-- cell:01_history/c07 -->: **correlation trigger not met<!-- cell:01_history/c07 -->**, N = 153<!-- cell:01_history/c07 -->. The 95% interval runs from 0.156<!-- cell:01_history/c07 --> to 0.890<!-- cell:01_history/c07 -->, so it reaches above the line; the data do not rule out a stronger link.
- **A second, independent calculation agrees with the formula where it was tried.** On the synthetic tests it agreed on all 9,744<!-- file:tests/golden/gli-v1.0/synthetic/expected_monthly.csv --> compared cells; on the first real print it agreed in 58<!-- cell:01_history/c11 --> columns with 0<!-- cell:01_history/c11 --> mismatches. Agreement cannot show a misreading of the specification that every reader shares.
- **China weighs heavily.** China M2 is 49.7%<!-- cell:03_diagnostics/c15 --> of the money-supply total at the last print. Recomputing the index with the two China inputs removed moves 34.0%<!-- cell:03_diagnostics/c15 --> of the prints into a different band. China M2 has a single source.
- **Early readings are less certain.** A flash print on the first Monday of the next month lands in the official band in 76%<!-- cell:04_modes/c07 --> of 129<!-- cell:04_modes/c07 --> prints; nowcasts in 75%<!-- cell:04_modes/c07 --> of 561<!-- cell:04_modes/c07 -->. The largest flash miss is in 2020-03<!-- cell:04_modes/c07 --> and the largest nowcast miss in 2020-03<!-- cell:04_modes/c07 -->; neither was investigated.
- **Several readings are working readings, not decisions.** K38 and K40 name them, with their alternatives; all go to you at G2. The legacy level check was not run. Open owner items K24, K26, K27, K30 and K33 are listed with what each needs under "Owner decisions needed at G2".

## What was run

Five notebooks were executed offline from committed inputs by `research/phase1/nbrun.py`. Each writes an executed notebook and a results file; every number in this document is read from one of those files by the builder.

| Notebook | Results file | What it does |
|---|---|---|
| `00_calibration` | `research/phase1/results/calibration.json` | Calibrates the band trigger on invented stationary data through the real pipeline (see "Assumptions and gaps" for the order of work). |
| `01_history` | `research/phase1/results/01_history.json` | First real history, band shares and intervals, pillar correlations, the 2020 distortion, the episodes, the trigger verdicts. |
| `02_variants` | `research/phase1/results/02_variants.json` | The pre-registered grid of alternatives, each run against the frozen choice. |
| `03_diagnostics` | `research/phase1/results/03_diagnostics.json` | The pre-registered diagnostics: effective weights, scale floor, clipping, China, seasonality, steps and more. |
| `04_modes` | `research/phase1/results/04_modes.json` | Flash, nowcast and degraded prints, with their errors against the later official print. |

The method, in one paragraph, is the frozen file `methodology/gli-v1.0.toml` (SHA-256 829b56937576071afc713c6fc68f87c470485a2ae78c8269cf56d068f3800f8c<!-- file:methodology/gli-v1.0.toml.sha256 -->). Three pillar signals are growth rates, each a blend of a six-month and a twelve-month rate: pillar 1 is central bank balance sheets (US net liquidity and the foreign central banks, weighted evenly), pillar 2 is broad money (M2), pillar 3 is the synthetic dollar index with its sign reversed, so a weaker dollar counts as easier conditions. Each signal is compared with its own previous 120<!-- cell:03_diagnostics/c03 --> months using a robust z (median and 1.4826 times the median absolute deviation, MAD), clipped at plus or minus 3. The pillars are weighted 40/35/25, the composite is standardised again in the same window and clipped, and the result is turned into a 0 to 100 score with the normal curve. Bands change at 16, 31, 69 and 84. The first official print needs 120<!-- cell:03_diagnostics/c03 --> complete months, which is why prints start in 2014-01<!-- cell:01_history/c02 -->; the month 2013-12<!-- cell:01_history/c02 --> is computed as a warm-up row and is not an official print. The pre-registered rules for this gate are in `research/phase1/preregistered.toml` (SHA-256 67972ef4362cc6af9b32143c784d4d7f1d45be88bf6f852e8994206dff5c9671<!-- file:research/phase1/preregistered.toml.sha256 -->) and were not changed after the first look.

## First real history

Each point below is one monthly print, 2014-01<!-- cell:01_history/c02 --> to 2026-09<!-- cell:01_history/c02 --> (N = 153<!-- cell:01_history/c04 -->, current vintage). The first chart is the headline score against the five bands; the second shows the three pillar z values, the pillar signals after comparison with their own history and clipping.

![GLI v1.0 headline score by month, with the five bands](prototype/gli_history.svg)

![The three pillar z values by month](prototype/pillars.svg)

Chart files recorded by the notebook: docs/prototype/gli_history.svg, docs/prototype/pillars.svg<!-- cell:01_history/c04 -->.

Yearly summary of the official prints (the full monthly table is in the appendix):

| Year | Prints | Mean score | Lowest score | Highest score | Prints in Crunch | Prints in Tightening | Prints in Neutral | Prints in Expanding | Prints in Abundant |
|---|---|---|---|---|---|---|---|---|---|
| 2014 | 12 | 39.9 | 2.2 | 74.9 | 4 | 1 | 5 | 2 | 0 |
| 2015 | 12 | 15.7 | 3.3 | 29.6 | 6 | 6 | 0 | 0 | 0 |
| 2016 | 12 | 24.6 | 6.5 | 48.0 | 3 | 4 | 5 | 0 | 0 |
| 2017 | 12 | 30.2 | 16.6 | 50.4 | 0 | 6 | 6 | 0 | 0 |
| 2018 | 12 | 4.9 | 0.2 | 24.1 | 11 | 1 | 0 | 0 | 0 |
| 2019 | 12 | 6.0 | 0.6 | 23.2 | 10 | 2 | 0 | 0 | 0 |
| 2020 | 12 | 87.8 | 24.4 | 99.9 | 0 | 1 | 1 | 0 | 10 |
| 2021 | 12 | 86.5 | 56.7 | 99.9 | 0 | 0 | 3 | 1 | 8 |
| 2022 | 12 | 13.8 | 0.3 | 58.5 | 8 | 1 | 3 | 0 | 0 |
| 2023 | 12 | 11.2 | 5.1 | 24.1 | 10 | 2 | 0 | 0 | 0 |
| 2024 | 12 | 21.5 | 9.3 | 33.9 | 3 | 8 | 1 | 0 | 0 |
| 2025 | 12 | 41.3 | 24.5 | 64.2 | 0 | 3 | 9 | 0 | 0 |
| 2026 | 9 | 44.1 | 29.7 | 57.3 | 0 | 2 | 7 | 0 | 0 |

<!-- cell:01_history/c02 --> <!-- cell:01_history/c03 -->

What this shows: the level and spread of the first real history under the frozen choices. What it does not show: that the history is right (it is one reading of the inputs, see "Assumptions and gaps"), or what comes next.

## Band frequencies

How often did each band occur? A band share is the number of prints in the band divided by N = 153<!-- cell:01_history/c02 -->. The interval column is a block bootstrap, resampling runs of months so that neighbouring months, which share eleven of twelve monthly changes, are not treated as independent. Its status in the pre-registered file: descriptive only; anti-conservative for five dependent shares; never decides the trigger<!-- prereg:preregistered.toml -->.

| Band | Score range | Prints | Share of prints | Share if the scale were evenly spread | 95% interval, blocks of 12 months (main) | 95% interval, blocks of 6 | 95% interval, blocks of 24 |
|---|---|---|---|---|---|---|---|
| Crunch | below 16 | 55 | 35.9% | 16.0% | 21.2% to 57.1% | 23.1% to 52.6% | 22.0% to 58.3% |
| Tightening | 16 up to, not including, 31 | 37 | 24.2% | 15.0% | 14.7% to 35.3% | 14.7% to 34.0% | 14.3% to 35.1% |
| Neutral | 31 up to, not including, 69 | 40 | 26.1% | 38.0% | 10.3% to 38.5% | 13.5% to 39.1% | 10.1% to 33.3% |
| Expanding | 69 up to, not including, 84 | 3 | 2.0% | 15.0% | 0.0% to 2.6% | 0.0% to 3.2% | 0.0% to 2.4% |
| Abundant | 84 and above | 18 | 11.8% | 16.0% | 0.0% to 29.5% | 1.9% to 25.0% | 0.0% to 33.3% |

<!-- cell:01_history/c02 --> <!-- cell:01_history/c05 -->

The distance between the realised and the evenly spread shares is 0.2913<!-- cell:01_history/c05 --> (half the sum of the five absolute differences). Whether that distance is "far" is decided by the surrogate test in the G2 trigger verdict below, not by these intervals.

What this shows: where the first 153<!-- cell:01_history/c02 --> prints fell. What it does not show: whether the band edges or the history are the cause. Twelve years of data carry little power: the pre-registered file notes that a correct but persistent index can show a very wide range of shares in any one band.

## Pillar correlations

Do the pillars carry separate information? The first row is the report's trigger pair measured on the growth signals themselves; the second is the pre-registered trigger statistic.

| Pair | Correlation r | 95% interval (block bootstrap, blocks of 12) | N | Months used |
|---|---|---|---|---|
| Pillar 1 and pillar 2 signals, x1 and x2 | 0.656 | 0.495 to 0.857 | 273 | months of growth since 2004-01 |
| Pillar 1 and pillar 2 scores before squashing, z1 and z2 | 0.737 | 0.156 to 0.890 | 153 | official prints (the trigger statistic) |
| Pillar 1 and pillar 3, z1 and z3 | 0.425 | 0.161 to 0.634 | 153 | official prints |
| Pillar 2 and pillar 3, z2 and z3 | 0.081 | -0.426 to 0.417 | 153 | official prints |

<!-- cell:01_history/c07 -->

The pre-registered line is 0.80<!-- cell:01_history/c07 --> on the point estimate. The interval of the trigger statistic is wide (153<!-- cell:01_history/c07 --> prints, strongly overlapping). What this shows: the size of each pairwise correlation, with its uncertainty. What it does not show: that pillars 1 and 2 are below the line, since the interval reaches above it.

## The 2020 distortion

The months 2020-03<!-- cell:01_history/c08 --> to 2022-12<!-- cell:01_history/c08 --> (34<!-- cell:01_history/c08 --> months) are the months the pre-registered diagnostic sets aside, and they sit inside many 120<!-- cell:03_diagnostics/c03 -->-month windows. This diagnostic recomputes each print from 2020-03<!-- cell:01_history/c08 --> with those months left out of the yardstick (the median and the scale) and compares the headline. Nothing is applied to the frozen index.

Across the 79<!-- cell:01_history/c08 --> prints from 2020-03<!-- cell:01_history/c08 --> on the largest headline change is 18.8<!-- cell:01_history/c08 --> points (in 2021-11<!-- cell:01_history/c08 -->). The share of a window occupied by excluded months reaches 28%<!-- cell:01_history/c08 -->. At the last print the log ratio of each pillar's scale with the excluded months to its scale without them is 0.50<!-- cell:01_history/c08 -->, 0.32<!-- cell:01_history/c08 --> and 0.13<!-- cell:01_history/c08 --> for pillars 1 to 3 (a positive ratio means the scale is larger with them). The band would change in 13<!-- cell:01_history/c08 --> of the 79<!-- cell:01_history/c08 --> prints; they are listed here:

| Print month | Excluded months in its window | Score as published | Band as published | Score without 2020 to 2022 | Band without 2020 to 2022 | Headline change |
|---|---|---|---|---|---|---|
| 2021-09 | 19 | 82.2 | Expanding | 95.0 | Abundant | 12.8 |
| 2021-10 | 20 | 66.7 | Neutral | 84.3 | Abundant | 17.6 |
| 2021-11 | 21 | 58.3 | Neutral | 77.1 | Expanding | 18.8 |
| 2021-12 | 22 | 56.7 | Neutral | 75.3 | Expanding | 18.7 |
| 2022-01 | 23 | 58.5 | Neutral | 74.3 | Expanding | 15.8 |
| 2023-03 | 34 | 16.6 | Tightening | 14.0 | Crunch | -2.6 |
| 2025-06 | 34 | 64.2 | Neutral | 75.7 | Expanding | 11.5 |
| 2025-07 | 34 | 60.9 | Neutral | 72.1 | Expanding | 11.2 |
| 2025-10 | 34 | 29.4 | Tightening | 32.3 | Neutral | 2.9 |
| 2026-04 | 34 | 54.3 | Neutral | 72.1 | Expanding | 17.8 |
| 2026-05 | 34 | 57.3 | Neutral | 75.8 | Expanding | 18.5 |
| 2026-08 | 34 | 29.7 | Tightening | 34.4 | Neutral | 4.8 |
| 2026-09 | 34 | 29.7 | Tightening | 33.3 | Neutral | 3.6 |

<!-- cell:01_history/c02 --> <!-- cell:01_history/c08 -->

What this shows: how much the choice to keep those months in the yardstick matters. What it does not show: which yardstick is right. Also, the roll-off around 2030 is outside the data and reported as not observable<!-- cell:01_history/c08 -->.

Episodes, recorded without any returns data: the sign and size of each pillar signal and z.

| Episode | Months | Mean score | Score range | Mean z1 | Mean z2 | Mean z3 |
|---|---|---|---|---|---|---|
| 2020-03..2021-12 | 22 | 92.4 | 56.7 to 99.9 | 2.30 | 1.92 | 0.68 |
| 2022-01..2023-12 | 24 | 12.5 | 0.3 to 58.5 | -1.26 | -1.14 | -0.48 |
| 2025-01..history_end | 21 | 42.5 | 24.5 to 64.2 | -0.41 | -0.29 | 0.55 |

<!-- cell:01_history/c09 -->

## Variants

The pre-registered grid has 29<!-- cell:02_variants/c27 --> entries. Each frozen choice is listed with its alternatives; every alternative was run against the frozen run and is reported, not adopted (D-05). A variant with its own second stage uses its own median and scale, never the frozen run's. The band-share distance is the same statistic as in the band trigger. The differences are in score points on the months both runs share; the last column names the notebook cell that computed the variant.

| Variant | Family | Status | N | Span | Band-share distance | r(z1, z2) | Mean score difference on common months | Largest score difference | Common months in a different band | Computed in cell |
|---|---|---|---|---|---|---|---|---|---|---|
| norm_robust_z | normalisation | frozen choice (the reference run) | 153 | 2014-01 to 2026-09 | 0.291 | 0.737 | - | - | - | c03 |
| norm_plain_z | normalisation | reported alternative, not adopted | 153 | 2014-01 to 2026-09 | 0.304 | 0.801 | 4.47 | 27.06 | 13.7% | c03 |
| norm_percentile | normalisation | reported alternative, not adopted | 153 | 2014-01 to 2026-09 | 0.311 | 0.676 | 3.58 | 12.10 | 11.1% | c03 |
| window_120 | window | frozen choice (the reference run) | 153 | 2014-01 to 2026-09 | 0.291 | 0.737 | - | - | - | c05 |
| window_60 | window | reported alternative, not adopted | 214 | 2008-12 to 2026-09 | 0.114 | 0.665 | 9.69 | 28.64 | 37.3% | c05 |
| window_180 | window | reported alternative, not adopted | 94 | 2018-12 to 2026-09 | 0.350 | 0.788 | 5.70 | 16.35 | 22.3% | c05 |
| window_expanding | window | reported alternative, not adopted | 153 | 2014-01 to 2026-09 | 0.402 | 0.767 | 7.45 | 36.00 | 28.1% | c05 |
| growth_blend | growth | frozen choice (the reference run) | 153 | 2014-01 to 2026-09 | 0.291 | 0.737 | - | - | - | c07 |
| growth_6m | growth | reported alternative, not adopted | 153 | 2014-01 to 2026-09 | 0.259 | 0.649 | 6.14 | 29.10 | 24.2% | c07 |
| growth_12m | growth | reported alternative, not adopted | 153 | 2014-01 to 2026-09 | 0.311 | 0.776 | 7.08 | 24.25 | 30.7% | c07 |
| growth_3m | growth | reported alternative, not adopted | 153 | 2014-01 to 2026-09 | 0.206 | 0.487 | 14.66 | 63.89 | 48.4% | c07 |
| weights_40_35_25 | weights | frozen choice (the reference run) | 153 | 2014-01 to 2026-09 | 0.291 | 0.737 | - | - | - | c09 |
| weights_45_35_20 | weights | reported alternative, not adopted | 153 | 2014-01 to 2026-09 | 0.317 | 0.737 | 1.64 | 6.74 | 7.8% | c09 |
| weights_equal | weights | reported alternative, not adopted | 153 | 2014-01 to 2026-09 | 0.265 | 0.737 | 2.91 | 11.57 | 14.4% | c09 |
| split_50_50 | pillar1_split | frozen choice (the reference run) | 153 | 2014-01 to 2026-09 | 0.291 | 0.737 | - | - | - | c11 |
| split_dollar_sum | pillar1_split | reported alternative, not adopted | 153 | 2014-01 to 2026-09 | 0.232 | 0.775 | 6.81 | 27.53 | 24.2% | c11 |
| split_us_only | pillar1_split | reported alternative, not adopted | 153 | 2014-01 to 2026-09 | 0.246 | 0.582 | 7.60 | 27.69 | 34.0% | c11 |
| clip_3 | clip | frozen choice (the reference run) | 153 | 2014-01 to 2026-09 | 0.291 | 0.737 | - | - | - | c13 |
| clip_none | clip | reported alternative, not adopted | 153 | 2014-01 to 2026-09 | 0.291 | 0.830 | 0.01 | 0.50 | 0.0% | c13 |
| stocks_as_published | month_end_stocks | frozen choice (the reference run) | 153 | 2014-01 to 2026-09 | 0.291 | 0.737 | - | - | - | c15 |
| stocks_two_month_mean | month_end_stocks | reported alternative, not adopted | 153 | 2014-01 to 2026-09 | 0.304 | 0.743 | 1.93 | 10.35 | 12.4% | c15 |
| jp_m2_m2cds | japan_m2_2003 | frozen choice (the reference run) | 153 | 2014-01 to 2026-09 | 0.291 | 0.737 | - | - | - | c17 |
| jp_m2_no_splice | japan_m2_2003 | reported alternative, not adopted | 151 | 2014-03 to 2026-09 | 0.299 | 0.740 | 0.00 | 0.00 | 0.0% | c17 |
| cn_assets_pboc_else_bis | china_assets | frozen choice (the reference run) | 153 | 2014-01 to 2026-09 | 0.291 | 0.737 | - | - | - | c19 |
| cn_assets_bis_spliced | china_assets | reported alternative, not adopted | 153 | 2014-01 to 2026-09 | 0.291 | 0.737 | 0.00 | 0.00 | 0.0% | c19 |
| dollar_synthetic | dollar_pillar | frozen choice (the reference run) | 153 | 2014-01 to 2026-09 | 0.291 | 0.737 | - | - | - | c21 |
| dollar_fed_broad | dollar_pillar | reported alternative, not adopted | 117 | 2017-01 to 2026-09 | 0.256 | 0.782 | 2.00 | 8.70 | 11.1% | c21 |
| rrp_wednesday_stock | on_rrp_rule | frozen choice (the reference run) | 153 | 2014-01 to 2026-09 | 0.291 | 0.737 | - | - | - | c23 |
| rrp_opday_average | on_rrp_rule | reported alternative, not adopted | 153 | 2014-01 to 2026-09 | 0.298 | 0.734 | 0.35 | 1.69 | 1.3% | c23 |

<!-- cell:02_variants/c27 -->

Some entries to read with care. The Fed broad dollar index alternative runs only from 2017-01<!-- cell:02_variants/c27 --> (N = 117<!-- cell:02_variants/c27 -->), so its comparison is on a shorter span. The Japan no-splice alternative starts at 2014-03<!-- cell:02_variants/c27 --> (N = 151<!-- cell:02_variants/c27 -->). The `window_60` alternative starts at 2008-12<!-- cell:02_variants/c27 --> (N = 214<!-- cell:02_variants/c27 -->). The `window_180` alternative cannot cover the early prints and starts at 2018-12<!-- cell:02_variants/c27 -->. The frozen run has N = 153<!-- cell:02_variants/c27 --> prints and band-share distance 0.291<!-- cell:02_variants/c27 -->; the methodology file was unchanged by the grid (yes<!-- cell:02_variants/c27 -->).

What this shows: how far each alternative would have moved the headline and the bands. What it does not show: which choice is better. Nothing here is a recommendation.

## Diagnostics

All are pre-registered, reported only, and none is applied to the calculation (D-05). Run context: 153<!-- cell:03_diagnostics/c03 --> official prints, 2014-01<!-- cell:03_diagnostics/c03 --> to 2026-09<!-- cell:03_diagnostics/c03 -->.

### Effective weights

The weights are 40/35/25, but a pillar that moves more, or moves with the composite, counts for more than its nominal weight. The effective weight is each pillar's share of the composite's movement in each window, reported over the 153<!-- cell:03_diagnostics/c05 --> print windows.

| Pillar | Nominal weight | Effective weight, mean over prints | Lowest | Highest |
|---|---|---|---|---|
| Pillar 1 | 0.400 | 0.510 | 0.440 | 0.610 |
| Pillar 2 | 0.350 | 0.384 | 0.302 | 0.458 |
| Pillar 3 | 0.250 | 0.106 | -0.021 | 0.180 |

<!-- cell:03_diagnostics/c05 -->

What this shows: pillar 1 carries about 51%<!-- cell:03_diagnostics/c05 --> of the composite on average, against a nominal 40, and pillar 3 about 11%<!-- cell:03_diagnostics/c05 --> against a nominal 25. What it does not show: whether the nominal or the effective weights are the intended ones. 0<!-- cell:03_diagnostics/c05 --> windows were degenerate.

### Weight sensitivity

A print is weight-sensitive when the base weights, the 45/35/20 weights and equal weights do not all give the same band. 33<!-- cell:03_diagnostics/c13 --> of 153<!-- cell:03_diagnostics/c13 --> prints are flagged (21.6%<!-- cell:03_diagnostics/c13 -->). The monthly table in the appendix shows both alternative scores and bands for every print.

### China dominance

Level share is each region's share of the pooled level (at 2025 exchange rates); the contribution is each region's share of the pooled growth.

At the last print China M2 is 49.7%<!-- cell:03_diagnostics/c15 --> of M (the maximum over the prints is 49.8%<!-- cell:03_diagnostics/c15 -->); PBOC total assets are 39.3%<!-- cell:03_diagnostics/c15 --> of the foreign central bank balance sheets R. Summed over the print months, China M2 accounts for 58.4%<!-- cell:03_diagnostics/c15 --> of the growth of M and PBOC assets for 21.9%<!-- cell:03_diagnostics/c15 --> of the growth of R. With both China inputs removed and every stage recomputed, the mean absolute change in the headline is 12.8<!-- cell:03_diagnostics/c15 --> points, the largest is 43.7<!-- cell:03_diagnostics/c15 --> points (in 2016-07<!-- cell:03_diagnostics/c15 -->), and 34.0%<!-- cell:03_diagnostics/c15 --> of prints change band. What this shows: how much the index leans on two Chinese series. What it does not show: whether that is too much.

### Scale floor, clipping and robust against plain scale

The smallest scaled MAD in any window, per pillar: pillar 1 0.0448<!-- cell:03_diagnostics/c07 -->, pillar 2 0.0096<!-- cell:03_diagnostics/c07 -->, pillar 3 0.0648<!-- cell:03_diagnostics/c07 -->, composite 0.5709<!-- cell:03_diagnostics/c07 -->, against a reporting flag of 0.002<!-- cell:03_diagnostics/c07 -->. Windows below the flag: 0<!-- cell:03_diagnostics/c07 -->, 0<!-- cell:03_diagnostics/c07 -->, 0<!-- cell:03_diagnostics/c07 --> and 0<!-- cell:03_diagnostics/c07 -->. The flag is a report, never a floor applied.

The composite is clipped at plus or minus 3 in 8<!-- cell:03_diagnostics/c09 --> of 153<!-- cell:03_diagnostics/c09 --> prints (5.2%<!-- cell:03_diagnostics/c09 -->); pillar 1 in 8<!-- cell:03_diagnostics/c09 -->, pillar 2 in 6<!-- cell:03_diagnostics/c09 --> and pillar 3 in 0<!-- cell:03_diagnostics/c09 -->. |Z| = 3 is a score of 0.135 or 99.865, which the displayed headline shows as 0.1 or 99.9<!-- cell:03_diagnostics/c09 -->.

The robust scale divided by the plain standard deviation averages 0.59<!-- cell:03_diagnostics/c11 --> for pillar 1, 0.81<!-- cell:03_diagnostics/c11 --> for pillar 2 and 0.96<!-- cell:03_diagnostics/c11 --> for pillar 3. A value well below 1 means the robust scale ignores large swings that the plain one counts.

### Seasonality and five-Wednesday months

The share of variation in the six-month growth leg that the month of the year explains (R2), against the share expected if it explained nothing:

| Series | Months of growth | Share of variation explained by month of year (R2) | R2 expected if month of year explained nothing |
|---|---|---|---|
| China M2 | 273 | 0.199 | 0.040 |
| Euro area M2 | 273 | 0.019 | 0.040 |
| Japan M2 | 273 | 0.295 | 0.040 |
| US M2 | 273 | 0.042 | 0.040 |

<!-- cell:03_diagnostics/c17 -->

China is listed separately because of the Chinese New Year timing:

| China M2, month | Years | Mean six-month growth leg (annualised) | Effect against the overall mean |
|---|---|---|---|
| January | 23 | 0.136 | +0.012 |
| February | 23 | 0.134 | +0.010 |

<!-- cell:03_diagnostics/c17 -->

US net liquidity F is a Wednesday figure. The standard deviation of its monthly log changes is 0.0608<!-- cell:03_diagnostics/c21 --> in five-Wednesday months and 0.0263<!-- cell:03_diagnostics/c21 --> in four-Wednesday months, a ratio of 2.31<!-- cell:03_diagnostics/c21 -->; for the M2 control the ratio is 1.01<!-- cell:03_diagnostics/c21 -->. What this shows: how much larger or smaller the spread of monthly changes is in five-Wednesday months, for F and for the control. What it does not show: that any correction is needed.

### Known steps

Log changes within two periods either side of each date where a source changed its definition or reclassified. No adjustment is applied: no<!-- cell:03_diagnostics/c19 -->.

| Series and step date | Frequency | Step months | Largest log change within two periods of the date | Median size of the neighbouring log changes |
|---|---|---|---|---|
| China M2 2011-10 | monthly | 2011-10 | 0.0367 | 0.0104 |
| China M2 2018-01 | monthly | 2018-01 | 0.0179 | 0.0064 |
| Eurosystem total assets 2015-01 | weekly | 2015-01 | 0.0301 | 0.0073 |
| Eurosystem total assets 2023-01 | weekly | 2023-01 | 0.0082 | 0.0008 |
| Eurosystem total assets 2026-01 | weekly | 2026-01 | 0.0253 | 0.0014 |
| Euro area M2 2015-01 | monthly | 2015-01 | 0.0045 | 0.0081 |
| Euro area M2 2023-01 | monthly | 2023-01 | 0.0069 | 0.0003 |
| Euro area M2 2026-01 | monthly | 2026-01 | 0.0004 | 0.0059 |
| PBOC total assets 2017-01 | monthly | 2017-01 | 0.0132 | 0.0098 |
| PBOC total assets 2021-08 | monthly | 2021-08 | 0.0027 | 0.0160 |
| US M2 | monthly | 2020-04, 2020-05, 2020-06, 2020-07 | 0.0628 | 0.0078 |

<!-- cell:03_diagnostics/c19 -->

### Japan M2 definition step

The ratio of the two BOJ M2 definitions at 2003-04 is 1.0042<!-- cell:03_diagnostics/c23 -->. Its effect on the growth of M at 2004-01<!-- cell:03_diagnostics/c23 --> is -0.00052<!-- cell:03_diagnostics/c23 -->, which is -0.039<!-- cell:03_diagnostics/c23 --> of the pillar 2 scale of the first print window. The headline change from the Japan splice choice on the official prints is at most 0.0<!-- cell:03_diagnostics/c23 --> points over 153<!-- cell:03_diagnostics/c23 --> common prints.

### Working-reading checks

Checks that the readings do not contradict the data, and what they touch in the print windows.

| Check | Outcome |
|---|---|
| mad zero windows | no contradiction |
| provenance flags | observation |
| japan definition step in print windows | observation |
| bis backfill in print windows | observation |
| on rrp zero spans | observation |
| level plausibility | no contradiction |
| first print and completeness | no contradiction |
| largest monthly level changes | observation |

<!-- cell:01_history/c10 -->

The BIS backfill of China total assets (73<!-- cell:01_history/c10 --> months) enters 143<!-- cell:01_history/c10 --> of 153<!-- cell:01_history/c10 --> official prints' windows; the Japan definition-step months enter 2<!-- cell:01_history/c10 --> of them. ON RRP is zero in 109<!-- cell:01_history/c10 --> months of the input history, none of them a print month.

## Nowcast, flash and degraded cases

A flash print is computed on the first Monday after a month ends, from what had been published by then. A nowcast is computed on each Monday during the month. Both are compared with the later official print of the same month, over every month from 2016-01<!-- cell:04_modes/c07 --> to 2026-09<!-- cell:04_modes/c07 -->. The difference is mode score minus the official score of the same month, score points<!-- cell:04_modes/c07 -->. Percentiles: linear interpolation between order statistics (numpy default)<!-- cell:04_modes/c07 -->.

| Mode | Prints | Mean difference | Standard deviation | Mean absolute difference | 5th percentile | Median | 95th percentile | Same band as the official print |
|---|---|---|---|---|---|---|---|---|
| flash | 129 | -0.19 | 6.36 | 4.46 | -8.9 | +0.0 | +11.7 | 76.0% |
| nowcast | 561 | -0.35 | 8.39 | 5.20 | -11.7 | -0.1 | +14.0 | 75.2% |

<!-- cell:04_modes/c07 -->

The nowcast by Monday number (descriptive only):

| Monday number in the month | Nowcasts | Mean absolute difference | Same band as the official print |
|---|---|---|---|
| 1 | 129 | 5.98 | 75.2% |
| 2 | 129 | 5.52 | 74.4% |
| 3 | 129 | 4.99 | 74.4% |
| 4 | 129 | 4.73 | 75.2% |
| 5 | 45 | 4.05 | 80.0% |

<!-- cell:04_modes/c08 -->

The largest flash miss is in 2020-03<!-- cell:04_modes/c07 -->: the official score is 96.8<!-- cell:04_modes/c07 --> and the flash was 69.5<!-- cell:04_modes/c07 -->. The largest nowcast miss is in 2020-03<!-- cell:04_modes/c07 -->, a difference of -57.5<!-- cell:04_modes/c07 --> points. Those misses were not investigated; carried inputs and the frozen yardstick are candidates, unverified. The error excludes revisions: the official print used for comparison is computed from the same current-vintage data, so it does not show how a published value would later be revised.

Three real cases, built from recorded inputs with the as-of date shown (pseudo-real-time, current vintage). A case is degraded when some input is carried from an earlier month or only partly present; the fresh-weight share is the share of the index weight that rests on fresh inputs (an input that is only partly present counts as fresh).

| Case | Kind | As-of date | Month scored | Score | Band | Official score of that month, later | Official band of that month, later | Share of weight on fresh inputs | Inputs carried from an earlier month | Inputs only partly present | Weight-sensitive |
|---|---|---|---|---|---|---|---|---|---|---|---|
| degraded-2025-10 | official | 2025-11-20 | 2025-10 | 28.9 | Tightening | 29.4 | Tightening | 85.3% | us_m2, ea_m2 | none | yes |
| flash-2025-10 | flash | 2025-11-03 | 2025-10 | 31.2 | Neutral | 29.4 | Tightening | 52.6% | jp_boj_assets, cn_pboc_assets, us_m2, ea_m2, jp_m2, cn_m2 | ea_eurosystem_assets | yes |
| nowcast-2025-11-17 | nowcast | 2025-11-17 | 2025-11 | 25.9 | Tightening | 31.2 | Neutral | 52.6% | jp_boj_assets, cn_pboc_assets, us_m2, ea_m2, jp_m2, cn_m2 | ea_eurosystem_assets | yes |

<!-- cell:04_modes/c04 -->

What this shows: how far an early print has been from the official one on the history. What it does not show: how it behaves in live use, or the effect of data revisions.

## G2 trigger verdict

Two checks were written down before any index value existed, in `research/phase1/preregistered.toml` (SHA-256 67972ef4362cc6af9b32143c784d4d7f1d45be88bf6f852e8994206dff5c9671<!-- file:research/phase1/preregistered.toml.sha256 -->). Each is stated here as met or not met, with the number of monthly prints N it rests on. Where a check is met, the design report's prescribed response is shown as a proposal. Nothing is applied: the frozen index is unchanged.

### Band trigger

The question: are the realised band shares far from the shares the scale would give if scores were spread evenly over 0 to 100, which is 16/15/38/15/16 percent for the five bands (Crunch, Tightening, Neutral, Expanding, Abundant)? "Far" is decided by a test fixed in advance. The distance between realised and expected shares (half the sum of the five absolute differences) is compared with the same distance on made-up histories, called surrogates. A surrogate is a scrambled copy of the three pillar signals that keeps each signal's own smoothness over time and the way the three move together, but not the timing of events; it goes through the full two-stage calculation of the frozen method. The trigger is met if at most 99<!-- cell:01_history/c06 --> of 2000<!-- cell:01_history/c06 --> surrogate distances are at least as large as the observed one.

Before the test was used on real values it was calibrated on invented stationary data run through the real pipeline: 300<!-- cell:calibration/c02 --> repetitions with 199<!-- cell:calibration/c02 --> surrogates each. The false-alarm rate was 5.7%<!-- cell:calibration/c03 --> at autocorrelation 0.5<!-- cell:calibration/c02 --> and 4.0%<!-- cell:calibration/c03 --> at 0.9<!-- cell:calibration/c02 -->, against a pre-registered limit of 9.0%<!-- cell:calibration/c02 -->. Calibration passed: yes<!-- cell:calibration/c04 -->, rule used: primary<!-- cell:calibration/c04 -->, fallback rule run: no<!-- cell:calibration/c04 -->.

Result on the real prints (2014-01<!-- cell:01_history/c02 --> to 2026-09<!-- cell:01_history/c02 -->): observed distance 0.2913<!-- cell:01_history/c06 -->; 4<!-- cell:01_history/c06 --> of 2000<!-- cell:01_history/c06 --> surrogate distances were at least that large; Monte Carlo p-value 0.0025<!-- cell:01_history/c06 -->; N = 153<!-- cell:01_history/c06 -->. For comparison, the 95th percentile of the surrogate distances is 0.2130<!-- cell:01_history/c06 -->.

**Band trigger: met<!-- cell:01_history/c06 -->** (N = 153<!-- cell:01_history/c02 -->). Proposal for the owner, not applied: propose replacing band edges with empirical percentiles.<!-- cell:01_history/c06 --><!-- prereg:preregistered.toml -->

What this shows: the realised shares are further from the evenly spread ones than almost all of the surrogate histories, which have the same smoothness and co-movement as the real signals. What it does not show: why. The cause could be the band edges, the two-stage standardisation, the 2020 months or the inputs. Twelve years of data carry little power, which is why a result that was not met would have been worded "not detectably far from 16/15/38/15/16<!-- prereg:preregistered.toml -->" and never as a clean bill of health. The proposal above is the design report's prescribed response; it has not been applied and the owner decides.

### Correlation trigger

The question: do pillar 1 and pillar 2 move together so closely that they count twice? The pre-registered statistic is the Pearson correlation r between z1 and z2, the two pillar scores before squashing, over the official print months. The trigger is met only if the point estimate is above 0.80<!-- prereg:preregistered.toml -->.

Result: r(z1, z2) = 0.7373<!-- cell:01_history/c07 -->, 95% block-bootstrap interval 0.1560<!-- cell:01_history/c07 --> to 0.8904<!-- cell:01_history/c07 -->, N = 153<!-- cell:01_history/c07 -->.

**Correlation trigger: not met<!-- cell:01_history/c07 -->** (N = 153<!-- cell:01_history/c07 -->). No change is proposed under the pre-registered rule.<!-- cell:01_history/c07 -->

What this shows: the point estimate does not exceed the line. What it does not show: that the true correlation is below it; the interval reaches above the line, so the data are consistent with a correlation above it.

## Assumptions and gaps

Every assumption and gap known at the time of writing, with its evidence. None is resolved here.

**Current vintage only.** All values are the history as published on the pull date. No point-in-time vintages (ALFRED) are used; that backfill stays with RD-4 in GSD Phase 4. A value a source later revised appears here as revised, so the mode errors above exclude revisions.

**The order of the calibration and the first look.** The band-trigger calibration (plan `02-09`, notebook `00_calibration`) and the first look at real-input values (plan `02-12`, notebook `03_diagnostics`, which has to compute the frozen run on the real inputs) ran in the same parallel wave, so git history does not enforce that the calibration came first. The calibration used synthetic data only, the diagnostics do not use the band-trigger rule, thresholds or surrogates, and no pre-registered number was changed or tuned. The digest of the pre-registered file is 67972ef4362cc6af9b32143c784d4d7f1d45be88bf6f852e8994206dff5c9671<!-- file:research/phase1/preregistered.toml.sha256 -->.

**China total assets chain.** The PBOC table value is used where the PBOC Chinese site has the month, and BIS WS_CBTA otherwise: 73<!-- census:census_pboc.json --> months from BIS and 214<!-- census:census_pboc.json --> from the PBOC tables. The BIS figure is converted as "BIS WS_CBTA CNY billions times 10, decimal<!-- census:census_pboc.json -->". The PBOC Balance Sheet pages for 2009 to 2014 answer 404<!-- census:census_pboc.json --> after 2<!-- census:census_pboc.json --> attempts each (state of the 2009 page: dead<!-- census:census_pboc.json -->; of the 2014 page: dead<!-- census:census_pboc.json -->), so those months come from BIS. The old PBOC file path answers with a not-found error intermittently: the 2003 Balance Sheet page answered with status 404<!-- census:census_pboc.json --> and then 200<!-- census:census_pboc.json --> on retry. This matters because the BIS months enter 143<!-- cell:01_history/c10 --> of 153<!-- cell:01_history/c10 --> official prints' windows.

**PBOC and BIS agree closely where both exist.** On 210<!-- census:census_pboc.json --> common months the largest relative difference is 1.235E-6<!-- census:census_pboc.json -->, with 6<!-- census:census_pboc.json --> months above the tolerance of 0.000001<!-- census:census_pboc.json -->. An uninvestigated seam appears at 2005-12 to 2006-01<!-- census:census_pboc.json --> (robust z 4.03<!-- census:census_pboc.json -->). Definition changes in the PBOC tables (2011-10 and 2018-01 for China M2; 2017 and August 2021 for PBOC assets) are reported, not adjusted.

**China M2 has a single source.** The census records: "China M2 has a single source, the PBOC Chinese-site tables. The K33 options for an independent cross-check are not pursued in this phase (D-08); the plausibility band and the PBOC monthly-report sentence are the same-publisher checks.<!-- census:census_pboc.json -->" The same-publisher check agrees: yes<!-- census:census_pboc.json -->.

**Japan M2 in 2003.** The frozen default fills 2003-01 to 2003-03 with the BOJ M2+CDs published values, flagged as a definition step (a working reading, K40 item 3; K33 stays open). The alternative with no splice is reported: its first computable print is 2014-03<!-- cell:02_variants/c27 -->.

**ON RRP is a Wednesday stock.** The overnight reverse repo facility is built from NY Fed operations as a stock on each Wednesday, so net liquidity sits on one Wednesday basis (working reading K40 item 1). The alternative that averages operation-day totals is reported as a variant (153<!-- cell:02_variants/c27 --> prints, band-share distance 0.298<!-- cell:02_variants/c27 -->).

**The Fed broad dollar index alternative.** Status: run<!-- cell:02_variants/c27 -->, on its own span from 2017-01<!-- cell:02_variants/c27 -->.

**Dollar-index level constant not relied on.** Only growth enters, so the level constant of the synthetic dollar index cancels (working reading K40 item 5; K27 stays open).

**The legacy level check was not run.** The recorded reason: no repository text file pairs 101.88 or 103.41 with a calendar date in the same sentence, so the dates behind the legacy levels are not determinable from this repository (D-11)<!-- cell:03_diagnostics/c25 -->. The legacy levels were 101.88<!-- cell:03_diagnostics/c25 --> and 103.41<!-- cell:03_diagnostics/c25 -->. Status: not run<!-- cell:03_diagnostics/c25 --> (D-11).

**Working readings K38 and K40.** The two-stage standardisation within a window, the aggregation rules, the Wednesday stock, the China chain, the Japan default and the first-print rules are working readings, not owner decisions; they wait for approval at G2. Their alternatives are the variants above.

**Effective weights and fresh weight.** The effective weights differ from the nominal ones (see "Diagnostics"). For early prints the fresh-weight share, the share of the weight resting on fresh inputs, is reported with every flash, nowcast and degraded case (see above).

**The oracle and its limits.** A second calculation written independently, in plain Python, agrees with the formula on the synthetic tier (168<!-- file:tests/golden/gli-v1.0/synthetic/expected_monthly.csv --> months and 58<!-- file:tests/golden/gli-v1.0/synthetic/expected_monthly.csv --> columns, 9,744<!-- file:tests/golden/gli-v1.0/synthetic/expected_monthly.csv --> cells) and on the real prints 2014-01, 2020-06 and 2026-09 in every column (test `research/phase1/tests/test_real_second_route.py`); for the first print the notebook records 0<!-- cell:01_history/c11 --> mismatches, with a largest relative difference of 4.10e-14<!-- cell:01_history/c11 -->. Agreement cannot show a misreading of the specification that every reader shares, and the oracle's author also wrote the hand derivations of the hand tier, so the independence is partial.

## Exit test status

The calculation under test is `methodology/gli-v1.0.toml`, SHA-256 829b56937576071afc713c6fc68f87c470485a2ae78c8269cf56d068f3800f8c<!-- file:methodology/gli-v1.0.toml.sha256 --> (the loader refuses a changed file). The golden set is `tests/golden/gli-v1.0/manifest.json`, written by plan `02-13`; this document does not copy numbers from it. Whether the exit test has passed is confirmed at the phase gate (plan `02-15`) by running it, not stated here. What this document records is what the notebooks ran: the formula against the independent oracle (see above) and the first real history.

## Sources and modifications

Federal Reserve Bank of St. Louis (FRED): WALCL, WDTGAL, M2NS, DEXUSEU, DEXJPUS, DEXUSUK, DEXCAUS, DEXSDUS, DEXSZUS, DEXCHUS, and DTWEXBGS where it is used. These series are tagged public domain, citation requested, and are cited here as Source: Federal Reserve Bank of St. Louis, FRED. The originator of the underlying statistics is the Board of Governors of the Federal Reserve System (releases H.4.1, H.6 and H.10). This work is not endorsed or certified by the Federal Reserve Bank of St. Louis.

Federal Reserve Bank of New York (Markets Data API, reverse repo operation results): the source identifiers of the operations are kept. The Federal Reserve Bank of New York does not endorse this work.

European Central Bank (ECB Data Portal: ILM, BSI and EXR datasets). Source: European Central Bank. Values derived from ECB data (growth rates, z-scores and an index built on them) are modified information; the ECB is not responsible for them.

Bank of Japan (Time-Series Data Search): This service uses the API provided by the "Bank of Japan Time-Series Data Search." The Bank of Japan does not guarantee the content of the service. Source: Bank of Japan.

People's Bank of China (statistics tables at www.pbc.gov.cn). Source: People's Bank of China website.

Bank for International Settlements (BIS Data Portal, dataset WS_CBTA): used for China total assets in months the People's Bank of China site does not hold. Source: Bank for International Settlements.

All values are current vintage: the history as published on the pull date, not point-in-time vintages (D-13).

## Owner decisions needed at G2

Nothing below is decided here. Each item says what the owner is asked.

1. **Approve GLI v1.0 as frozen, or ask for a change.** A change is not an edit: it is a new methodology file, the full history recomputed and an overlap period.
2. **The working readings K38 and K40.** K38 covers the window-local two-stage standardisation, the aggregation rules per input (average, last or native), the handling of a zero MAD, source-native units, the formula taking native-frequency observations and the mode rules. K40 covers ON RRP as a Wednesday stock, the China total assets chain (PBOC table, BIS otherwise), Japan M2 for 2003-01 to 2003-03, the first print and window rules, the dollar-index level constant, the 2025 mean for the constant exchange rates, the surrogate rule for "far" and the research packages. Each has a reported alternative in the variants above.
3. **K33, inputs without a full source chain and unknown time bases.** Japan M2 has no fallback and no independent cross-check; China M2 has a single source; the options for combining Japan M2 and for a China M2 check are in `docs/DECISIONS.md`. It stays open until the owner chooses.
4. **The proposal attached to a met trigger.** The band trigger is met<!-- cell:01_history/c06 -->. Proposal for the owner, not applied: propose replacing band edges with empirical percentiles.<!-- cell:01_history/c06 --><!-- prereg:preregistered.toml --> The correlation trigger is not met<!-- cell:01_history/c07 -->. No change is proposed under the pre-registered rule.<!-- cell:01_history/c07 -->
5. **Items deferred to later phases, each needing an owner answer.** K24: which HTTP client the service uses. K26: whether "Fed direct" stays a named fallback given the Federal Reserve Board's data package retirement dates. K27: whether to keep or drop the three ICE files in the repository, and the constant, which this prototype does not rely on. K30: whether FRED's plain-language line against data mining is covered by K14 and K16 or needs its own decision.

## Appendix: monthly scores

Every monthly print, with the headline score shown to one decimal, its band, the three pillar sub-scores (0 to 100) and the two alternative weight sets. The row marked warm-up is computed but not an official print. All values are current vintage.

| Period | Score | Band | Pillar 1 | Pillar 2 | Pillar 3 | Score, weights 45/35/20 | Band, weights 45/35/20 | Score, equal weights | Band, equal weights | Weight-sensitive |
|---|---|---|---|---|---|---|---|---|---|---|
| 2013-12 (warm-up, not an official print) | 69.1 | Expanding | 87.3 | 29.6 | 44.2 | 72.0 | Expanding | 63.4 | Neutral | yes |
| 2014-01 | 74.9 | Expanding | 85.1 | 44.6 | 46.5 | 75.9 | Expanding | 70.6 | Expanding | no |
| 2014-02 | 66.1 | Neutral | 78.1 | 42.0 | 45.8 | 66.4 | Neutral | 61.6 | Neutral | no |
| 2014-03 | 72.7 | Expanding | 75.1 | 52.2 | 55.0 | 71.9 | Expanding | 68.6 | Neutral | yes |
| 2014-04 | 67.7 | Neutral | 57.4 | 70.5 | 49.1 | 66.2 | Neutral | 65.4 | Neutral | no |
| 2014-05 | 64.7 | Neutral | 49.8 | 70.7 | 55.6 | 63.6 | Neutral | 64.8 | Neutral | no |
| 2014-06 | 57.4 | Neutral | 49.0 | 69.4 | 45.0 | 58.9 | Neutral | 56.6 | Neutral | no |
| 2014-07 | 40.4 | Neutral | 47.6 | 38.3 | 49.5 | 41.1 | Neutral | 40.1 | Neutral | no |
| 2014-08 | 23.5 | Tightening | 33.9 | 32.3 | 34.1 | 24.1 | Tightening | 22.1 | Tightening | no |
| 2014-09 | 4.7 | Crunch | 25.6 | 7.2 | 15.7 | 4.9 | Crunch | 3.5 | Crunch | no |
| 2014-10 | 2.2 | Crunch | 26.2 | 3.1 | 9.5 | 2.4 | Crunch | 1.4 | Crunch | no |
| 2014-11 | 2.6 | Crunch | 25.1 | 7.0 | 5.4 | 3.1 | Crunch | 1.5 | Crunch | no |
| 2014-12 | 2.4 | Crunch | 21.8 | 10.2 | 3.5 | 3.1 | Crunch | 1.5 | Crunch | no |
| 2015-01 | 3.3 | Crunch | 19.7 | 29.6 | 0.8 | 4.2 | Crunch | 1.7 | Crunch | no |
| 2015-02 | 6.7 | Crunch | 27.3 | 42.6 | 0.8 | 8.8 | Crunch | 3.3 | Crunch | no |
| 2015-03 | 11.0 | Crunch | 32.7 | 57.7 | 0.4 | 14.4 | Crunch | 4.9 | Crunch | no |
| 2015-04 | 18.3 | Tightening | 33.0 | 71.1 | 0.8 | 22.2 | Tightening | 10.1 | Crunch | yes |
| 2015-05 | 18.3 | Tightening | 18.0 | 75.8 | 3.9 | 19.9 | Tightening | 12.9 | Crunch | yes |
| 2015-06 | 13.9 | Crunch | 17.0 | 62.3 | 5.5 | 14.7 | Crunch | 10.1 | Crunch | no |
| 2015-07 | 29.6 | Tightening | 21.4 | 84.6 | 7.8 | 31.2 | Neutral | 24.3 | Tightening | yes |
| 2015-08 | 26.6 | Tightening | 19.8 | 73.5 | 13.6 | 27.1 | Tightening | 23.3 | Tightening | no |
| 2015-09 | 17.4 | Tightening | 14.3 | 47.5 | 30.8 | 16.4 | Tightening | 18.1 | Tightening | no |
| 2015-10 | 20.2 | Tightening | 21.6 | 40.8 | 32.8 | 19.6 | Tightening | 20.7 | Tightening | no |
| 2015-11 | 14.9 | Crunch | 23.4 | 43.3 | 13.9 | 16.3 | Tightening | 13.2 | Crunch | yes |
| 2015-12 | 7.7 | Crunch | 8.2 | 38.5 | 18.1 | 7.2 | Crunch | 6.7 | Crunch | no |
| 2016-01 | 16.0 | Tightening | 13.8 | 46.1 | 26.6 | 14.3 | Crunch | 14.2 | Crunch | yes |
| 2016-02 | 20.4 | Tightening | 18.1 | 42.2 | 37.5 | 19.1 | Tightening | 20.1 | Tightening | no |
| 2016-03 | 33.1 | Neutral | 14.6 | 69.9 | 47.4 | 30.6 | Tightening | 35.1 | Neutral | yes |
| 2016-04 | 37.9 | Neutral | 12.6 | 74.9 | 58.4 | 34.1 | Neutral | 41.8 | Neutral | no |
| 2016-05 | 34.7 | Neutral | 16.3 | 54.6 | 66.9 | 31.1 | Neutral | 39.4 | Neutral | no |
| 2016-06 | 48.0 | Neutral | 35.0 | 57.2 | 63.1 | 45.6 | Neutral | 50.4 | Neutral | no |
| 2016-07 | 28.2 | Tightening | 29.0 | 30.4 | 57.2 | 25.4 | Tightening | 30.1 | Tightening | no |
| 2016-08 | 33.3 | Neutral | 23.0 | 49.8 | 56.1 | 30.2 | Tightening | 35.4 | Neutral | yes |
| 2016-09 | 19.7 | Tightening | 21.5 | 25.8 | 50.5 | 18.2 | Tightening | 21.2 | Tightening | no |
| 2016-10 | 6.5 | Crunch | 9.9 | 19.1 | 27.7 | 6.2 | Crunch | 6.6 | Crunch | no |
| 2016-11 | 9.4 | Crunch | 12.8 | 27.2 | 24.1 | 9.6 | Crunch | 9.3 | Crunch | no |
| 2016-12 | 8.2 | Crunch | 15.1 | 25.3 | 14.7 | 8.7 | Crunch | 7.1 | Crunch | no |
| 2017-01 | 18.8 | Tightening | 17.4 | 45.0 | 28.2 | 18.3 | Tightening | 17.2 | Tightening | no |
| 2017-02 | 16.6 | Tightening | 25.0 | 30.7 | 25.1 | 17.9 | Tightening | 13.6 | Crunch | yes |
| 2017-03 | 37.8 | Neutral | 47.4 | 56.1 | 23.9 | 41.6 | Neutral | 33.5 | Neutral | no |
| 2017-04 | 50.4 | Neutral | 62.9 | 54.2 | 32.7 | 53.7 | Neutral | 46.9 | Neutral | no |
| 2017-05 | 31.8 | Neutral | 48.1 | 22.0 | 52.7 | 31.4 | Neutral | 31.7 | Neutral | no |
| 2017-06 | 40.5 | Neutral | 49.4 | 24.8 | 70.8 | 39.0 | Neutral | 44.4 | Neutral | no |
| 2017-07 | 28.3 | Tightening | 47.1 | 6.0 | 82.1 | 25.6 | Tightening | 33.8 | Neutral | yes |
| 2017-08 | 36.7 | Neutral | 44.0 | 11.5 | 86.3 | 33.2 | Neutral | 42.8 | Neutral | no |
| 2017-09 | 24.1 | Tightening | 34.1 | 3.6 | 90.0 | 20.4 | Tightening | 29.8 | Tightening | no |
| 2017-10 | 17.9 | Tightening | 31.1 | 2.3 | 86.0 | 14.8 | Crunch | 21.9 | Tightening | yes |
| 2017-11 | 35.0 | Neutral | 45.7 | 10.2 | 82.6 | 31.7 | Neutral | 39.0 | Neutral | no |
| 2017-12 | 24.4 | Tightening | 41.9 | 3.5 | 84.6 | 21.7 | Tightening | 28.0 | Tightening | no |
| 2018-01 | 24.1 | Tightening | 25.4 | 7.1 | 88.8 | 20.1 | Tightening | 29.4 | Tightening | no |
| 2018-02 | 12.5 | Crunch | 20.1 | 2.0 | 87.9 | 10.2 | Crunch | 16.9 | Tightening | yes |
| 2018-03 | 9.5 | Crunch | 12.5 | 3.0 | 85.1 | 8.1 | Crunch | 13.2 | Crunch | no |
| 2018-04 | 6.2 | Crunch | 5.5 | 3.9 | 86.3 | 5.2 | Crunch | 9.2 | Crunch | no |
| 2018-05 | 1.6 | Crunch | 4.3 | 1.7 | 69.2 | 1.3 | Crunch | 2.3 | Crunch | no |
| 2018-06 | 2.3 | Crunch | 4.7 | 4.5 | 57.0 | 1.9 | Crunch | 2.9 | Crunch | no |
| 2018-07 | 1.1 | Crunch | 5.4 | 2.4 | 37.3 | 0.9 | Crunch | 0.8 | Crunch | no |
| 2018-08 | 0.4 | Crunch | 2.9 | 4.5 | 25.0 | 0.4 | Crunch | 0.4 | Crunch | no |
| 2018-09 | 0.2 | Crunch | 2.7 | 3.4 | 28.1 | 0.3 | Crunch | 0.4 | Crunch | no |
| 2018-10 | 0.2 | Crunch | 2.4 | 1.9 | 26.1 | 0.2 | Crunch | 0.2 | Crunch | no |
| 2018-11 | 0.6 | Crunch | 1.6 | 5.7 | 34.0 | 0.5 | Crunch | 0.8 | Crunch | no |
| 2018-12 | 0.5 | Crunch | 1.5 | 4.1 | 36.6 | 0.4 | Crunch | 0.6 | Crunch | no |
| 2019-01 | 0.9 | Crunch | 0.5 | 12.8 | 37.6 | 0.6 | Crunch | 1.0 | Crunch | no |
| 2019-02 | 0.6 | Crunch | 0.5 | 7.3 | 35.2 | 0.4 | Crunch | 0.5 | Crunch | no |
| 2019-03 | 1.6 | Crunch | 0.8 | 21.7 | 29.0 | 1.0 | Crunch | 1.2 | Crunch | no |
| 2019-04 | 2.1 | Crunch | 0.7 | 29.9 | 31.3 | 1.5 | Crunch | 2.2 | Crunch | no |
| 2019-05 | 1.8 | Crunch | 0.8 | 19.2 | 43.0 | 1.2 | Crunch | 1.9 | Crunch | no |
| 2019-06 | 4.5 | Crunch | 1.6 | 28.3 | 53.5 | 3.5 | Crunch | 5.7 | Crunch | no |
| 2019-07 | 1.9 | Crunch | 2.2 | 11.8 | 45.9 | 1.6 | Crunch | 3.2 | Crunch | no |
| 2019-08 | 7.2 | Crunch | 3.6 | 32.1 | 46.7 | 5.5 | Crunch | 8.2 | Crunch | no |
| 2019-09 | 2.3 | Crunch | 2.1 | 18.4 | 41.9 | 2.5 | Crunch | 4.0 | Crunch | no |
| 2019-10 | 6.5 | Crunch | 8.6 | 19.9 | 51.3 | 7.0 | Crunch | 8.9 | Crunch | no |
| 2019-11 | 19.1 | Tightening | 14.5 | 37.5 | 56.9 | 17.9 | Tightening | 23.3 | Tightening | no |
| 2019-12 | 23.2 | Tightening | 23.3 | 29.2 | 58.0 | 21.7 | Tightening | 26.6 | Tightening | no |
| 2020-01 | 34.2 | Neutral | 27.3 | 45.5 | 58.0 | 32.7 | Neutral | 36.1 | Neutral | no |
| 2020-02 | 24.4 | Tightening | 22.5 | 35.1 | 51.0 | 24.0 | Tightening | 25.5 | Tightening | no |
| 2020-03 | 96.8 | Abundant | 92.3 | 98.1 | 55.3 | 96.7 | Abundant | 94.8 | Abundant | no |
| 2020-04 | 99.9 | Abundant | 99.9 | 99.9 | 45.7 | 99.9 | Abundant | 99.5 | Abundant | no |
| 2020-05 | 99.9 | Abundant | 99.9 | 99.9 | 48.8 | 99.9 | Abundant | 99.5 | Abundant | no |
| 2020-06 | 99.9 | Abundant | 99.9 | 99.9 | 63.9 | 99.9 | Abundant | 99.7 | Abundant | no |
| 2020-07 | 99.8 | Abundant | 99.9 | 99.9 | 78.1 | 99.9 | Abundant | 99.8 | Abundant | no |
| 2020-08 | 99.9 | Abundant | 99.9 | 99.9 | 94.2 | 99.9 | Abundant | 99.9 | Abundant | no |
| 2020-09 | 99.9 | Abundant | 99.9 | 99.9 | 93.0 | 99.9 | Abundant | 99.9 | Abundant | no |
| 2020-10 | 99.9 | Abundant | 99.9 | 99.8 | 94.5 | 99.9 | Abundant | 99.9 | Abundant | no |
| 2020-11 | 99.7 | Abundant | 99.4 | 99.3 | 95.6 | 99.7 | Abundant | 99.8 | Abundant | no |
| 2020-12 | 99.7 | Abundant | 99.5 | 97.9 | 96.4 | 99.7 | Abundant | 99.8 | Abundant | no |
| 2021-01 | 99.9 | Abundant | 99.8 | 99.4 | 95.0 | 99.9 | Abundant | 99.9 | Abundant | no |
| 2021-02 | 99.9 | Abundant | 99.8 | 99.7 | 89.8 | 99.9 | Abundant | 99.9 | Abundant | no |
| 2021-03 | 99.9 | Abundant | 99.9 | 99.4 | 84.6 | 99.9 | Abundant | 99.9 | Abundant | no |
| 2021-04 | 99.6 | Abundant | 99.6 | 98.0 | 87.8 | 99.7 | Abundant | 99.6 | Abundant | no |
| 2021-05 | 98.1 | Abundant | 97.7 | 90.6 | 91.1 | 98.3 | Abundant | 98.0 | Abundant | no |
| 2021-06 | 94.9 | Abundant | 95.0 | 89.8 | 75.0 | 95.7 | Abundant | 94.0 | Abundant | no |
| 2021-07 | 91.8 | Abundant | 97.2 | 79.7 | 56.0 | 93.5 | Abundant | 89.0 | Abundant | no |
| 2021-08 | 90.0 | Abundant | 97.4 | 77.0 | 48.9 | 92.4 | Abundant | 86.3 | Abundant | no |
| 2021-09 | 82.2 | Expanding | 93.6 | 60.6 | 57.5 | 85.1 | Abundant | 78.4 | Expanding | yes |
| 2021-10 | 66.7 | Neutral | 82.2 | 53.4 | 46.1 | 70.6 | Expanding | 61.4 | Neutral | yes |
| 2021-11 | 58.3 | Neutral | 78.8 | 56.4 | 24.7 | 64.0 | Neutral | 49.8 | Neutral | no |
| 2021-12 | 56.7 | Neutral | 79.2 | 58.5 | 17.3 | 63.0 | Neutral | 46.5 | Neutral | no |
| 2022-01 | 58.5 | Neutral | 61.3 | 76.5 | 25.0 | 62.5 | Neutral | 51.1 | Neutral | no |
| 2022-02 | 38.1 | Neutral | 37.1 | 62.8 | 26.9 | 41.4 | Neutral | 34.0 | Neutral | no |
| 2022-03 | 32.2 | Neutral | 24.3 | 76.9 | 15.3 | 35.7 | Neutral | 27.2 | Tightening | yes |
| 2022-04 | 16.4 | Tightening | 5.5 | 79.6 | 8.5 | 17.8 | Tightening | 13.7 | Crunch | yes |
| 2022-05 | 4.7 | Crunch | 1.0 | 62.7 | 3.5 | 5.6 | Crunch | 4.6 | Crunch | no |
| 2022-06 | 5.6 | Crunch | 1.1 | 63.7 | 4.1 | 5.0 | Crunch | 4.4 | Crunch | no |
| 2022-07 | 2.8 | Crunch | 1.6 | 45.9 | 1.0 | 2.9 | Crunch | 1.8 | Crunch | no |
| 2022-08 | 2.8 | Crunch | 1.6 | 47.9 | 1.1 | 3.2 | Crunch | 1.8 | Crunch | no |
| 2022-09 | 0.3 | Crunch | 0.7 | 21.1 | 0.5 | 0.5 | Crunch | 0.2 | Crunch | no |
| 2022-10 | 0.3 | Crunch | 2.4 | 7.0 | 0.9 | 0.4 | Crunch | 0.2 | Crunch | no |
| 2022-11 | 2.1 | Crunch | 5.7 | 10.9 | 10.8 | 2.5 | Crunch | 2.8 | Crunch | no |
| 2022-12 | 2.1 | Crunch | 5.5 | 2.9 | 36.8 | 2.4 | Crunch | 4.1 | Crunch | no |
| 2023-01 | 9.0 | Crunch | 6.6 | 8.3 | 66.0 | 7.4 | Crunch | 12.6 | Crunch | no |
| 2023-02 | 7.7 | Crunch | 7.5 | 5.1 | 59.4 | 5.6 | Crunch | 9.1 | Crunch | no |
| 2023-03 | 16.6 | Tightening | 16.6 | 5.8 | 79.6 | 12.9 | Crunch | 20.2 | Tightening | yes |
| 2023-04 | 24.1 | Tightening | 18.7 | 6.1 | 93.5 | 18.6 | Tightening | 32.5 | Neutral | yes |
| 2023-05 | 14.1 | Crunch | 20.7 | 2.3 | 84.7 | 11.9 | Crunch | 18.6 | Tightening | yes |
| 2023-06 | 15.2 | Crunch | 22.4 | 5.1 | 68.8 | 13.5 | Crunch | 18.9 | Tightening | yes |
| 2023-07 | 6.2 | Crunch | 15.0 | 0.5 | 78.5 | 5.4 | Crunch | 11.2 | Crunch | no |
| 2023-08 | 6.3 | Crunch | 17.6 | 0.6 | 71.3 | 6.2 | Crunch | 11.0 | Crunch | no |
| 2023-09 | 5.6 | Crunch | 15.6 | 0.3 | 64.8 | 4.0 | Crunch | 8.9 | Crunch | no |
| 2023-10 | 5.1 | Crunch | 17.2 | 0.3 | 50.1 | 3.4 | Crunch | 7.4 | Crunch | no |
| 2023-11 | 10.7 | Crunch | 24.2 | 0.9 | 61.0 | 7.5 | Crunch | 15.6 | Crunch | no |
| 2023-12 | 13.8 | Crunch | 32.7 | 0.8 | 66.8 | 10.1 | Crunch | 20.1 | Tightening | yes |
| 2024-01 | 21.5 | Tightening | 43.2 | 3.5 | 51.2 | 18.7 | Tightening | 26.4 | Tightening | no |
| 2024-02 | 23.3 | Tightening | 41.4 | 4.6 | 53.9 | 20.5 | Tightening | 28.2 | Tightening | no |
| 2024-03 | 33.9 | Neutral | 34.8 | 13.0 | 68.5 | 30.3 | Tightening | 40.4 | Neutral | yes |
| 2024-04 | 23.6 | Tightening | 25.5 | 10.7 | 55.7 | 22.9 | Tightening | 28.5 | Tightening | no |
| 2024-05 | 14.6 | Crunch | 17.5 | 5.5 | 51.9 | 14.3 | Crunch | 19.7 | Tightening | yes |
| 2024-06 | 13.5 | Crunch | 15.8 | 7.0 | 42.2 | 12.7 | Crunch | 17.4 | Tightening | yes |
| 2024-07 | 9.3 | Crunch | 16.8 | 2.7 | 44.0 | 8.8 | Crunch | 13.2 | Crunch | no |
| 2024-08 | 20.8 | Tightening | 20.9 | 4.9 | 72.6 | 17.0 | Tightening | 27.0 | Tightening | no |
| 2024-09 | 23.0 | Tightening | 21.6 | 4.1 | 82.5 | 18.2 | Tightening | 31.2 | Neutral | yes |
| 2024-10 | 27.4 | Tightening | 22.8 | 8.9 | 77.1 | 22.7 | Tightening | 35.1 | Neutral | yes |
| 2024-11 | 27.7 | Tightening | 24.9 | 18.0 | 50.3 | 24.7 | Tightening | 31.8 | Neutral | yes |
| 2024-12 | 19.6 | Tightening | 19.3 | 15.2 | 36.8 | 17.1 | Tightening | 22.2 | Tightening | no |
| 2025-01 | 25.6 | Tightening | 27.0 | 29.1 | 24.2 | 24.1 | Tightening | 25.9 | Tightening | no |
| 2025-02 | 24.5 | Tightening | 28.7 | 25.9 | 24.1 | 23.3 | Tightening | 24.7 | Tightening | no |
| 2025-03 | 35.1 | Neutral | 32.7 | 34.4 | 40.4 | 32.8 | Neutral | 36.8 | Neutral | no |
| 2025-04 | 52.7 | Neutral | 35.6 | 40.4 | 84.0 | 48.9 | Neutral | 62.6 | Neutral | no |
| 2025-05 | 49.8 | Neutral | 32.2 | 27.9 | 92.4 | 45.7 | Neutral | 61.4 | Neutral | no |
| 2025-06 | 64.2 | Neutral | 40.1 | 34.4 | 97.9 | 58.3 | Neutral | 75.2 | Expanding | yes |
| 2025-07 | 60.9 | Neutral | 35.4 | 29.2 | 98.8 | 54.2 | Neutral | 72.3 | Expanding | yes |
| 2025-08 | 53.4 | Neutral | 31.2 | 33.5 | 96.4 | 49.2 | Neutral | 63.8 | Neutral | no |
| 2025-09 | 34.7 | Neutral | 20.4 | 22.1 | 91.0 | 31.4 | Neutral | 44.0 | Neutral | no |
| 2025-10 | 29.4 | Tightening | 20.3 | 25.0 | 76.6 | 26.7 | Tightening | 35.6 | Neutral | yes |
| 2025-11 | 31.2 | Neutral | 18.1 | 33.7 | 73.2 | 27.8 | Tightening | 36.1 | Neutral | yes |
| 2025-12 | 33.8 | Neutral | 19.9 | 36.8 | 75.9 | 30.2 | Tightening | 38.9 | Neutral | yes |
| 2026-01 | 49.4 | Neutral | 29.5 | 59.2 | 79.3 | 47.3 | Neutral | 53.9 | Neutral | no |
| 2026-02 | 50.7 | Neutral | 32.5 | 58.7 | 82.3 | 50.3 | Neutral | 55.9 | Neutral | no |
| 2026-03 | 49.5 | Neutral | 41.1 | 66.8 | 56.5 | 50.7 | Neutral | 50.4 | Neutral | no |
| 2026-04 | 54.3 | Neutral | 49.7 | 68.0 | 59.2 | 55.6 | Neutral | 55.4 | Neutral | no |
| 2026-05 | 57.3 | Neutral | 58.4 | 63.0 | 64.4 | 59.1 | Neutral | 58.7 | Neutral | no |
| 2026-06 | 44.1 | Neutral | 49.5 | 56.1 | 39.4 | 46.4 | Neutral | 43.2 | Neutral | no |
| 2026-07 | 31.9 | Neutral | 46.0 | 31.0 | 30.6 | 33.2 | Neutral | 30.0 | Tightening | yes |
| 2026-08 | 29.7 | Tightening | 36.6 | 28.0 | 39.4 | 29.6 | Tightening | 30.4 | Tightening | no |
| 2026-09 | 29.7 | Tightening | 43.1 | 18.9 | 45.3 | 29.6 | Tightening | 30.6 | Tightening | no |

<!-- cell:01_history/c03 -->
