# GLI v1.0 notebook prototype: results for gate G2

Status: awaiting gate G2. This document is generated from the executed notebooks' results files by `research/phase1/build_prototype_doc.py`; no number in it is typed by hand, and each one is followed by a hidden marker that names the notebook cell (or file) it came from. Every number is current vintage: the history as published on the pull date, not point-in-time vintages. The document reports what was run. It does not recommend adopting any change, variant or reading; the owner decides at G2.

## Summary for the owner

This is the first time the frozen GLI v1.0 formula has been run on real data. It is a research prototype: the formula lives in research code only (decision K36) and no service code exists. At gate G2 you decide whether GLI v1.0 is approved as it stands. What follows is what was found, in plain terms, and what each finding does and does not show.

- **A history now exists.** The index produced {{01_history:n_prints}} monthly prints, from {{01_history:first_print}} to {{01_history:last_print}}. The latest, {{01_history:monthly_table.-1.period}}, scores {{01_history:monthly_table.-1.display}} and sits in the band {{01_history:monthly_table.-1.band}}. A score from 0 to 100 is a conditions gauge: it says where liquidity growth stands compared with the previous ten years of its own history. It is not a forecast and not advice.
- **The five bands are used very unevenly.** If scores were spread evenly over the scale, the bands would hold 16/15/38/15/16 percent of the prints. Here Crunch holds {{01_history:band_shares.0|pct1}}, Tightening {{01_history:band_shares.1|pct1}}, Neutral {{01_history:band_shares.2|pct1}}, Expanding {{01_history:band_shares.3|pct1}} and Abundant {{01_history:band_shares.4|pct1}}. The pre-registered test calls this far from even: **band trigger {{verdict:band}}**, N = {{01_history:n_prints}}. {{proposal:band}} The test was calibrated on invented data through the real pipeline (see "Assumptions and gaps" for the order of work).
- **Pillars 1 and 2 move together, but not past the line drawn in advance.** r(z1, z2) is {{01_history:r_z1_z2|.3f}} against a line of {{01_history:correlation_threshold|.2f}}: **correlation trigger {{verdict:correlation}}**, N = {{01_history:r_z1_z2_interval.n}}. The 95% interval runs from {{01_history:r_z1_z2_interval.lower|.3f}} to {{01_history:r_z1_z2_interval.upper|.3f}}, so it reaches above the line; the data do not rule out a stronger link.
- **A second, independent calculation agrees with the formula where it was tried.** On the synthetic tests it agreed on all {{derive:golden_synthetic_cells|comma}} compared cells; on the first real print it agreed in {{01_history:second_route_first_print.columns_compared}} columns with {{01_history:second_route_first_print.mismatches|len}} mismatches. Agreement cannot show a misreading of the specification that every reader shares.
- **China weighs heavily.** China M2 is {{03_diagnostics:china_dominance.level_share.M.cn_m2.last|pct1}} of the money-supply total at the last print. Recomputing the index with the two China inputs removed moves {{03_diagnostics:china_dominance.without_china.share_in_a_different_band|pct1}} of the prints into a different band. China M2 has a single source.
- **Early readings are less certain.** A flash print on the first Monday of the next month lands in the official band in {{04_modes:mode_errors.flash.same_band_share|pct0}} of {{04_modes:mode_errors.flash.count}} prints; nowcasts in {{04_modes:mode_errors.nowcast.same_band_share|pct0}} of {{04_modes:mode_errors.nowcast.count}}. The largest flash miss is in {{derive:modes_largest:flash:period}} and the largest nowcast miss in {{derive:modes_largest:nowcast:period}}; neither was investigated.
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

The method, in one paragraph, is the frozen file `methodology/gli-v1.0.toml` (SHA-256 {{hash:methodology}}). Three pillar signals are growth rates, each a blend of a six-month and a twelve-month rate: pillar 1 is central bank balance sheets (US net liquidity and the foreign central banks, weighted evenly), pillar 2 is broad money (M2), pillar 3 is the synthetic dollar index with its sign reversed, so a weaker dollar counts as easier conditions. Each signal is compared with its own previous {{03_diagnostics:run_context.window}} months using a robust z (median and 1.4826 times the median absolute deviation, MAD), clipped at plus or minus 3. The pillars are weighted 40/35/25, the composite is standardised again in the same window and clipped, and the result is turned into a 0 to 100 score with the normal curve. Bands change at 16, 31, 69 and 84. The first official print needs {{03_diagnostics:run_context.window}} complete months, which is why prints start in {{01_history:first_print}}; the month {{01_history:warmup_months.0}} is computed as a warm-up row and is not an official print. The pre-registered rules for this gate are in `research/phase1/preregistered.toml` (SHA-256 {{hash:preregistered}}) and were not changed after the first look.

## First real history

Each point below is one monthly print, {{01_history:first_print}} to {{01_history:last_print}} (N = {{01_history:chart_points}}, current vintage). The first chart is the headline score against the five bands; the second shows the three pillar z values, the pillar signals after comparison with their own history and clipping.

![GLI v1.0 headline score by month, with the five bands](prototype/gli_history.svg)

![The three pillar z values by month](prototype/pillars.svg)

Chart files recorded by the notebook: {{01_history:chart_files|join}}.

Yearly summary of the official prints (the full monthly table is in the appendix):

{{table:01_history:yearly}}

What this shows: the level and spread of the first real history under the frozen choices. What it does not show: that the history is right (it is one reading of the inputs, see "Assumptions and gaps"), or what comes next.

## Band frequencies

How often did each band occur? A band share is the number of prints in the band divided by N = {{01_history:n_prints}}. The interval column is a block bootstrap, resampling runs of months so that neighbouring months, which share eleven of twelve monthly changes, are not treated as independent. Its status in the pre-registered file: {{prereg:band_intervals.status}}.

{{table:01_history:bands}}

The distance between the realised and the evenly spread shares is {{01_history:tv_distance_observed|.4f}} (half the sum of the five absolute differences). Whether that distance is "far" is decided by the surrogate test in the G2 trigger verdict below, not by these intervals.

What this shows: where the first {{01_history:n_prints}} prints fell. What it does not show: whether the band edges or the history are the cause. Twelve years of data carry little power: the pre-registered file notes that a correct but persistent index can show a very wide range of shares in any one band.

## Pillar correlations

Do the pillars carry separate information? The first row is the report's trigger pair measured on the growth signals themselves; the second is the pre-registered trigger statistic.

{{table:01_history:correlations}}

The pre-registered line is {{01_history:correlation_threshold|.2f}} on the point estimate. The interval of the trigger statistic is wide ({{01_history:r_z1_z2_interval.n}} prints, strongly overlapping). What this shows: the size of each pairwise correlation, with its uncertainty. What it does not show: that pillars 1 and 2 are below the line, since the interval reaches above it.

## The 2020 distortion

The months {{01_history:distortion_2020_summary.excluded_range.0}} to {{01_history:distortion_2020_summary.excluded_range.1}} ({{01_history:distortion_2020_summary.excluded_months_in_range}} months) are the months the pre-registered diagnostic sets aside, and they sit inside many {{03_diagnostics:run_context.window}}-month windows. This diagnostic recomputes each print from {{01_history:distortion_2020_summary.first_print_month}} with those months left out of the yardstick (the median and the scale) and compares the headline. Nothing is applied to the frozen index.

Across the {{01_history:distortion_2020_summary.prints}} prints from {{01_history:distortion_2020_summary.first_print_month}} on the largest headline change is {{01_history:distortion_2020_summary.max_abs_headline_change|.1f}} points (in {{01_history:distortion_2020_summary.month_of_max_abs_headline_change}}). The share of a window occupied by excluded months reaches {{01_history:distortion_2020_summary.max_excluded_share|pct0}}. At the last print the log ratio of each pillar's scale with the excluded months to its scale without them is {{01_history:distortion_2020_summary.log_scale_ratio_at_last_print.1|.2f}}, {{01_history:distortion_2020_summary.log_scale_ratio_at_last_print.2|.2f}} and {{01_history:distortion_2020_summary.log_scale_ratio_at_last_print.3|.2f}} for pillars 1 to 3 (a positive ratio means the scale is larger with them). The band would change in {{01_history:distortion_2020_summary.prints_with_a_band_change|len}} of the {{01_history:distortion_2020_summary.prints}} prints; they are listed here:

{{table:01_history:distortion}}

What this shows: how much the choice to keep those months in the yardstick matters. What it does not show: which yardstick is right. Also, {{01_history:distortion_2020_summary.roll_off}}.

Episodes, recorded without any returns data: the sign and size of each pillar signal and z.

{{table:01_history:episodes}}

## Variants

The pre-registered grid has {{02_variants:variants|len}} entries. Each frozen choice is listed with its alternatives; every alternative was run against the frozen run and is reported, not adopted (D-05). A variant with its own second stage uses its own median and scale, never the frozen run's. The band-share distance is the same statistic as in the band trigger. The differences are in score points on the months both runs share; the last column names the notebook cell that computed the variant.

{{table:02_variants:variants}}

Some entries to read with care. The Fed broad dollar index alternative runs only from {{02_variants:variants.dollar_fed_broad.own.first}} (N = {{02_variants:variants.dollar_fed_broad.own.N}}), so its comparison is on a shorter span. The Japan no-splice alternative starts at {{02_variants:variants.jp_m2_no_splice.own.first}} (N = {{02_variants:variants.jp_m2_no_splice.own.N}}). The `window_60` alternative starts at {{02_variants:variants.window_60.own.first}} (N = {{02_variants:variants.window_60.own.N}}). The `window_180` alternative cannot cover the early prints and starts at {{02_variants:variants.window_180.own.first}}. The frozen run has N = {{02_variants:frozen.N}} prints and band-share distance {{02_variants:frozen.tv_distance|.3f}}; the methodology file was unchanged by the grid ({{02_variants:methodology_unchanged|yn}}).

What this shows: how far each alternative would have moved the headline and the bands. What it does not show: which choice is better. Nothing here is a recommendation.

## Diagnostics

All are pre-registered, reported only, and none is applied to the calculation (D-05). Run context: {{03_diagnostics:run_context.n_official_prints}} official prints, {{03_diagnostics:run_context.first_print}} to {{03_diagnostics:run_context.last_print}}.

### Effective weights

The weights are 40/35/25, but a pillar that moves more, or moves with the composite, counts for more than its nominal weight. The effective weight is each pillar's share of the composite's movement in each window, reported over the {{03_diagnostics:effective_weights.n_windows}} print windows.

{{table:03_diagnostics:effective_weights}}

What this shows: pillar 1 carries about {{03_diagnostics:effective_weights.mean.0|pct0}} of the composite on average, against a nominal 40, and pillar 3 about {{03_diagnostics:effective_weights.mean.2|pct0}} against a nominal 25. What it does not show: whether the nominal or the effective weights are the intended ones. {{03_diagnostics:effective_weights.n_degenerate}} windows were degenerate.

### Weight sensitivity

A print is weight-sensitive when the base weights, the 45/35/20 weights and equal weights do not all give the same band. {{03_diagnostics:weight_sensitivity.n_flagged}} of {{03_diagnostics:weight_sensitivity.n_print_months}} prints are flagged ({{03_diagnostics:weight_sensitivity.share|pct1}}). The monthly table in the appendix shows both alternative scores and bands for every print.

### China dominance

Level share is each region's share of the pooled level (at 2025 exchange rates); the contribution is each region's share of the pooled growth.

At the last print China M2 is {{03_diagnostics:china_dominance.level_share.M.cn_m2.last|pct1}} of M (the maximum over the prints is {{03_diagnostics:china_dominance.level_share.M.cn_m2.max|pct1}}); PBOC total assets are {{03_diagnostics:china_dominance.level_share.R.cn_pboc_assets.last|pct1}} of the foreign central bank balance sheets R. Summed over the print months, China M2 accounts for {{03_diagnostics:china_dominance.china_share_of_growth.M.cn_m2|pct1}} of the growth of M and PBOC assets for {{03_diagnostics:china_dominance.china_share_of_growth.R.cn_pboc_assets|pct1}} of the growth of R. With both China inputs removed and every stage recomputed, the mean absolute change in the headline is {{03_diagnostics:china_dominance.without_china.mean_abs_difference|.1f}} points, the largest is {{03_diagnostics:china_dominance.without_china.max_abs_difference|.1f}} points (in {{03_diagnostics:china_dominance.without_china.period_of_max_abs_difference}}), and {{03_diagnostics:china_dominance.without_china.share_in_a_different_band|pct1}} of prints change band. What this shows: how much the index leans on two Chinese series. What it does not show: whether that is too much.

### Scale floor, clipping and robust against plain scale

The smallest scaled MAD in any window, per pillar: pillar 1 {{03_diagnostics:mad_floor.x1.min_scaled_mad|.4f}}, pillar 2 {{03_diagnostics:mad_floor.x2.min_scaled_mad|.4f}}, pillar 3 {{03_diagnostics:mad_floor.x3.min_scaled_mad|.4f}}, composite {{03_diagnostics:mad_floor.C.min_scaled_mad|.4f}}, against a reporting flag of {{03_diagnostics:mad_floor.flag_threshold|.3f}}. Windows below the flag: {{03_diagnostics:mad_floor.x1.n_below}}, {{03_diagnostics:mad_floor.x2.n_below}}, {{03_diagnostics:mad_floor.x3.n_below}} and {{03_diagnostics:mad_floor.C.n_below}}. The flag is a report, never a floor applied.

The composite is clipped at plus or minus 3 in {{03_diagnostics:clip_share.composite_month_count}} of {{03_diagnostics:clip_share.n_print_months}} prints ({{03_diagnostics:clip_share.composite_month_share|pct1}}); pillar 1 in {{03_diagnostics:clip_share.pillar_month_count.x1}}, pillar 2 in {{03_diagnostics:clip_share.pillar_month_count.x2}} and pillar 3 in {{03_diagnostics:clip_share.pillar_month_count.x3}}. {{03_diagnostics:clip_share.note}}.

The robust scale divided by the plain standard deviation averages {{03_diagnostics:robust_plain_ratio.mean.x1|.2f}} for pillar 1, {{03_diagnostics:robust_plain_ratio.mean.x2|.2f}} for pillar 2 and {{03_diagnostics:robust_plain_ratio.mean.x3|.2f}} for pillar 3. A value well below 1 means the robust scale ignores large swings that the plain one counts.

### Seasonality and five-Wednesday months

The share of variation in the six-month growth leg that the month of the year explains (R2), against the share expected if it explained nothing:

{{table:03_diagnostics:seasonality}}

China is listed separately because of the Chinese New Year timing:

{{table:03_diagnostics:seasonality_china}}

US net liquidity F is a Wednesday figure. The standard deviation of its monthly log changes is {{03_diagnostics:five_wednesday_effect.F.five.sd|.4f}} in five-Wednesday months and {{03_diagnostics:five_wednesday_effect.F.four.sd|.4f}} in four-Wednesday months, a ratio of {{03_diagnostics:five_wednesday_effect.F.sd_ratio_five_over_four|.2f}}; for the M2 control the ratio is {{03_diagnostics:five_wednesday_effect.M_control.sd_ratio_five_over_four|.2f}}. What this shows: how much larger or smaller the spread of monthly changes is in five-Wednesday months, for F and for the control. What it does not show: that any correction is needed.

### Known steps

Log changes within two periods either side of each date where a source changed its definition or reclassified. No adjustment is applied: {{03_diagnostics:steps.adjustment_applied|yn}}.

{{table:03_diagnostics:steps}}

### Japan M2 definition step

The ratio of the two BOJ M2 definitions at 2003-04 is {{03_diagnostics:japan_m2_step.ratio_2003_04|.4f}}. Its effect on the growth of M at {{03_diagnostics:japan_m2_step.months.0.month}} is {{03_diagnostics:japan_m2_step.months.0.effect_on_g_m|.5f}}, which is {{03_diagnostics:japan_m2_step.months.0.effect_over_pillar2_scale|.3f}} of the pillar 2 scale of the first print window. The headline change from the Japan splice choice on the official prints is at most {{03_diagnostics:japan_m2_step.headline.max_abs_difference|.1f}} points over {{03_diagnostics:japan_m2_step.headline.n_common}} common prints.

### Working-reading checks

Checks that the readings do not contradict the data, and what they touch in the print windows.

{{table:01_history:checks}}

The BIS backfill of China total assets ({{01_history:working_readings_check.check=bis_backfill_in_print_windows.detail.bis_backfill_months}} months) enters {{01_history:working_readings_check.check=bis_backfill_in_print_windows.detail.official_prints_touched}} of {{01_history:working_readings_check.check=bis_backfill_in_print_windows.detail.official_prints_total}} official prints' windows; the Japan definition-step months enter {{01_history:working_readings_check.check=japan_definition_step_in_print_windows.detail.official_prints_touched}} of them. ON RRP is zero in {{01_history:working_readings_check.check=on_rrp_zero_spans.detail.months_with_zero_stock}} months of the input history, none of them a print month.

## Nowcast, flash and degraded cases

A flash print is computed on the first Monday after a month ends, from what had been published by then. A nowcast is computed on each Monday during the month. Both are compared with the later official print of the same month, over every month from {{04_modes:mode_errors.first_month}} to {{04_modes:mode_errors.last_month}}. The difference is {{04_modes:mode_errors.difference}}. Percentiles: {{04_modes:mode_errors.percentile_method}}.

{{table:04_modes:modes}}

The nowcast by Monday number (descriptive only):

{{table:04_modes:by_monday}}

The largest flash miss is in {{derive:modes_largest:flash:period}}: the official score is {{derive:modes_largest:flash:official_score|.1f}} and the flash was {{derive:modes_largest:flash:mode_score|.1f}}. The largest nowcast miss is in {{derive:modes_largest:nowcast:period}}, a difference of {{derive:modes_largest:nowcast:diff|.1f}} points. Those misses were not investigated; carried inputs and the frozen yardstick are candidates, unverified. The error excludes revisions: the official print used for comparison is computed from the same current-vintage data, so it does not show how a published value would later be revised.

Three real cases, built from recorded inputs with the as-of date shown (pseudo-real-time, current vintage). A case is degraded when some input is carried from an earlier month or only partly present; the fresh-weight share is the share of the index weight that rests on fresh inputs (an input that is only partly present counts as fresh).

{{table:04_modes:real_cases}}

What this shows: how far an early print has been from the official one on the history. What it does not show: how it behaves in live use, or the effect of data revisions.

## G2 trigger verdict

Two checks were written down before any index value existed, in `research/phase1/preregistered.toml` (SHA-256 {{hash:preregistered}}). Each is stated here as met or not met, with the number of monthly prints N it rests on. Where a check is met, the design report's prescribed response is shown as a proposal. Nothing is applied: the frozen index is unchanged.

### Band trigger

The question: are the realised band shares far from the shares the scale would give if scores were spread evenly over 0 to 100, which is 16/15/38/15/16 percent for the five bands (Crunch, Tightening, Neutral, Expanding, Abundant)? "Far" is decided by a test fixed in advance. The distance between realised and expected shares (half the sum of the five absolute differences) is compared with the same distance on made-up histories, called surrogates. A surrogate is a scrambled copy of the three pillar signals that keeps each signal's own smoothness over time and the way the three move together, but not the timing of events; it goes through the full two-stage calculation of the frozen method. The trigger is met if at most {{01_history:band_trigger.max_count}} of {{01_history:band_trigger.surrogates}} surrogate distances are at least as large as the observed one.

Before the test was used on real values it was calibrated on invented stationary data run through the real pipeline: {{calibration:reps}} repetitions with {{calibration:surrogates_per_rep}} surrogates each. The false-alarm rate was {{calibration:rate_rho_0_5|pct1}} at autocorrelation {{calibration:rho_values.0|.1f}} and {{calibration:rate_rho_0_9|pct1}} at {{calibration:rho_values.1|.1f}}, against a pre-registered limit of {{calibration:max_rejection_rate|pct1}}. Calibration passed: {{calibration:primary_passes|yn}}, rule used: {{calibration:selected_rule}}, fallback rule run: {{calibration:fallback_rerun|yn}}.

Result on the real prints ({{01_history:first_print}} to {{01_history:last_print}}): observed distance {{01_history:band_trigger.tv_obs|.4f}}; {{01_history:band_trigger.count_ge}} of {{01_history:band_trigger.surrogates}} surrogate distances were at least that large; Monte Carlo p-value {{01_history:band_trigger.p_value|.4f}}; N = {{01_history:band_trigger.n_prints}}. For comparison, the 95th percentile of the surrogate distances is {{01_history:band_trigger.tv_star_quantiles.p95|.4f}}.

**Band trigger: {{verdict:band}}** (N = {{01_history:n_prints}}). {{proposal:band}}

What this shows: the realised shares are further from the evenly spread ones than almost all of the surrogate histories, which have the same smoothness and co-movement as the real signals. What it does not show: why. The cause could be the band edges, the two-stage standardisation, the 2020 months or the inputs. Twelve years of data carry little power, which is why a result that was not met would have been worded "{{prereg:band_trigger.wording_not_met}}" and never as a clean bill of health. The proposal above is the design report's prescribed response; it has not been applied and the owner decides.

### Correlation trigger

The question: do pillar 1 and pillar 2 move together so closely that they count twice? The pre-registered statistic is the Pearson correlation r between z1 and z2, the two pillar scores before squashing, over the official print months. The trigger is met only if the point estimate is above {{prereg:correlation_trigger.threshold|.2f}}.

Result: r(z1, z2) = {{01_history:r_z1_z2|.4f}}, 95% block-bootstrap interval {{01_history:r_z1_z2_interval.lower|.4f}} to {{01_history:r_z1_z2_interval.upper|.4f}}, N = {{01_history:r_z1_z2_interval.n}}.

**Correlation trigger: {{verdict:correlation}}** (N = {{01_history:r_z1_z2_interval.n}}). {{proposal:correlation}}

What this shows: the point estimate does not exceed the line. What it does not show: that the true correlation is below it; the interval reaches above the line, so the data are consistent with a correlation above it.

## Assumptions and gaps

Every assumption and gap known at the time of writing, with its evidence. None is resolved here.

**Current vintage only.** All values are the history as published on the pull date. No point-in-time vintages (ALFRED) are used; that backfill stays with RD-4 in GSD Phase 4. A value a source later revised appears here as revised, so the mode errors above exclude revisions.

**The order of the calibration and the first look.** The band-trigger calibration (plan `02-09`, notebook `00_calibration`) and the first look at real-input values (plan `02-12`, notebook `03_diagnostics`, which has to compute the frozen run on the real inputs) ran in the same parallel wave, so git history does not enforce that the calibration came first. The calibration used synthetic data only, the diagnostics do not use the band-trigger rule, thresholds or surrogates, and no pre-registered number was changed or tuned. The digest of the pre-registered file is {{hash:preregistered}}.

**China total assets chain.** The PBOC table value is used where the PBOC Chinese site has the month, and BIS WS_CBTA otherwise: {{census:pboc:source_chain_counts.cn_pboc_assets.bis}} months from BIS and {{census:pboc:source_chain_counts.cn_pboc_assets.pboc_table}} from the PBOC tables. The BIS figure is converted as "{{census:pboc:pboc_bis_comparison.bis_conversion}}". The PBOC Balance Sheet pages for 2009 to 2014 answer {{census:pboc:tables_by_year.2009.balance_sheet.attempts.0.http_status}} after {{census:pboc:tables_by_year.2009.balance_sheet.attempts|len}} attempts each (state of the 2009 page: {{census:pboc:tables_by_year.2009.balance_sheet.state}}; of the 2014 page: {{census:pboc:tables_by_year.2014.balance_sheet.state}}), so those months come from BIS. The old PBOC file path answers with a not-found error intermittently: the 2003 Balance Sheet page answered with status {{census:pboc:tables_by_year.2003.balance_sheet.attempts.0.http_status}} and then {{census:pboc:tables_by_year.2003.balance_sheet.attempts.1.http_status}} on retry. This matters because the BIS months enter {{01_history:working_readings_check.check=bis_backfill_in_print_windows.detail.official_prints_touched}} of {{01_history:working_readings_check.check=bis_backfill_in_print_windows.detail.official_prints_total}} official prints' windows.

**PBOC and BIS agree closely where both exist.** On {{census:pboc:pboc_bis_comparison.common_months}} common months the largest relative difference is {{census:pboc:pboc_bis_comparison.max_rel_diff}}, with {{census:pboc:pboc_bis_comparison.months_above_tolerance|len}} months above the tolerance of {{census:pboc:pboc_bis_comparison.tolerance_rel}}. An uninvestigated seam appears at {{census:pboc:continuity.cn_pboc_assets.outliers.0.boundary}} (robust z {{census:pboc:continuity.cn_pboc_assets.outliers.0.robust_z|.2f}}). Definition changes in the PBOC tables (2011-10 and 2018-01 for China M2; 2017 and August 2021 for PBOC assets) are reported, not adjusted.

**China M2 has a single source.** The census records: "{{census:pboc:single_source.statement}}" The same-publisher check agrees: {{census:pboc:same_publisher_check.agrees|yn}}.

**Japan M2 in 2003.** The frozen default fills 2003-01 to 2003-03 with the BOJ M2+CDs published values, flagged as a definition step (a working reading, K40 item 3; K33 stays open). The alternative with no splice is reported: its first computable print is {{02_variants:variants.jp_m2_no_splice.own.first}}.

**ON RRP is a Wednesday stock.** The overnight reverse repo facility is built from NY Fed operations as a stock on each Wednesday, so net liquidity sits on one Wednesday basis (working reading K40 item 1). The alternative that averages operation-day totals is reported as a variant ({{02_variants:variants.rrp_opday_average.own.N}} prints, band-share distance {{02_variants:variants.rrp_opday_average.own.tv_distance|.3f}}).

**The Fed broad dollar index alternative.** Status: {{02_variants:variants.dollar_fed_broad.status}}, on its own span from {{02_variants:variants.dollar_fed_broad.own.first}}.

**Dollar-index level constant not relied on.** Only growth enters, so the level constant of the synthetic dollar index cancels (working reading K40 item 5; K27 stays open).

**The legacy level check was not run.** The recorded reason: {{03_diagnostics:legacy_level_check.reason}}. The legacy levels were {{03_diagnostics:legacy_level_check.levels.0|.2f}} and {{03_diagnostics:legacy_level_check.levels.1|.2f}}. Status: {{03_diagnostics:legacy_level_check.status}} (D-11).

**Working readings K38 and K40.** The two-stage standardisation within a window, the aggregation rules, the Wednesday stock, the China chain, the Japan default and the first-print rules are working readings, not owner decisions; they wait for approval at G2. Their alternatives are the variants above.

**Effective weights and fresh weight.** The effective weights differ from the nominal ones (see "Diagnostics"). For early prints the fresh-weight share, the share of the weight resting on fresh inputs, is reported with every flash, nowcast and degraded case (see above).

**The oracle and its limits.** A second calculation written independently, in plain Python, agrees with the formula on the synthetic tier ({{derive:golden_synthetic_months}} months and {{derive:golden_synthetic_columns}} columns, {{derive:golden_synthetic_cells|comma}} cells) and on the real prints 2014-01, 2020-06 and 2026-09 in every column (test `research/phase1/tests/test_real_second_route.py`); for the first print the notebook records {{01_history:second_route_first_print.mismatches|len}} mismatches, with a largest relative difference of {{01_history:second_route_first_print.largest_relative_difference|sci2}}. Agreement cannot show a misreading of the specification that every reader shares, and the oracle's author also wrote the hand derivations of the hand tier, so the independence is partial.

## Exit test status

The calculation under test is `methodology/gli-v1.0.toml`, SHA-256 {{hash:methodology}} (the loader refuses a changed file). The golden set is `tests/golden/gli-v1.0/manifest.json`, written by plan `02-13`; this document does not copy numbers from it. Whether the exit test has passed is confirmed at the phase gate (plan `02-15`) by running it, not stated here. What this document records is what the notebooks ran: the formula against the independent oracle (see above) and the first real history.

{{sources}}

## Owner decisions needed at G2

Nothing below is decided here. Each item says what the owner is asked.

1. **Approve GLI v1.0 as frozen, or ask for a change.** A change is not an edit: it is a new methodology file, the full history recomputed and an overlap period.
2. **The working readings K38 and K40.** K38 covers the window-local two-stage standardisation, the aggregation rules per input (average, last or native), the handling of a zero MAD, source-native units, the formula taking native-frequency observations and the mode rules. K40 covers ON RRP as a Wednesday stock, the China total assets chain (PBOC table, BIS otherwise), Japan M2 for 2003-01 to 2003-03, the first print and window rules, the dollar-index level constant, the 2025 mean for the constant exchange rates, the surrogate rule for "far" and the research packages. Each has a reported alternative in the variants above.
3. **K33, inputs without a full source chain and unknown time bases.** Japan M2 has no fallback and no independent cross-check; China M2 has a single source; the options for combining Japan M2 and for a China M2 check are in `docs/DECISIONS.md`. It stays open until the owner chooses.
4. **The proposal attached to a met trigger.** The band trigger is {{verdict:band}}. {{proposal:band}} The correlation trigger is {{verdict:correlation}}. {{proposal:correlation}}
5. **Items deferred to later phases, each needing an owner answer.** K24: which HTTP client the service uses. K26: whether "Fed direct" stays a named fallback given the Federal Reserve Board's data package retirement dates. K27: whether to keep or drop the three ICE files in the repository, and the constant, which this prototype does not rely on. K30: whether FRED's plain-language line against data mining is covered by K14 and K16 or needs its own decision.

## Appendix: monthly scores

Every monthly print, with the headline score shown to one decimal, its band, the three pillar sub-scores (0 to 100) and the two alternative weight sets. The row marked warm-up is computed but not an official print. All values are current vintage.

{{table:01_history:monthly}}
