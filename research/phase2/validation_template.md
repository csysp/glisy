# Validation of GLI v1.0 against returns (brief phase 2)

Status: results of protocol version 2 for the owner, awaiting gate G3. Every number below is the current vintage of the data, read from an executed notebook's results file or from the pre-registered protocol; the marker after a number names the notebook cell or file it came from. Until the owner decides at G3, the standing line applies to every response and nothing in this document is adopted.

## Summary for the owner

**What was tested.** The frozen index (GLI v1.0, headline score only; its dollar pillar is the synthetic dollar index) was compared with later market returns.

- The index has {{01_panel:n_prints}} official prints, {{01_panel:first_print}} to {{01_panel:last_print}}.
- The returns are monthly, {{01_panel:return_first_month}} to {{01_panel:end_month}} ({{01_panel:n_return_months|int}} months): six regional equity markets from the Kenneth R. French Data Library. French US is a stand-in for the S&P 500, not the S&P 500. Bitcoin was a target in protocol version 1 and was removed by the owner; see "Version history".
- The question was whether the index level, or its 1-, 3- or 6-month change, is associated with the returns of the following 1, 3, 6 or 12 months by more than chance would produce, once the correction for making many comparisons is applied.
- The method was fixed and hashed before any return was compared with the index (protocol version {{protocol:meta.version}}, digest {{hash:protocol}}).

**The answer.** The pre-registered tests did not find the index level or its changes to be associated with later returns beyond chance after correction.

- Primary family (the index level against {{derive:fam:P.full:cells|int}} return measures, starting in the month after each print's Preliminary date): cells significant at the family level, {{derive:fam:P.in_sample_purged:survivors|int}} in sample.
- The same family out of sample from 2019: {{derive:fam:P.out_of_sample:survivors|int}}; on the full sample: {{derive:fam:P.full:survivors|int}}.
- Secondary family S1 ({{derive:fam:S1.full:cells|int}} cells, the index changes at lag 0), added over the three samples: {{derive:famsum:S1:survivors|int}}.
- Secondary family S2 ({{derive:fam:S2.full:cells|int}} cells, every predictor at lags 1 to 6), added over the three samples: {{derive:famsum:S2:survivors|int}}.
- The evidence bar for changing the disclaimer wording is therefore **{{verdict:evidence_bar}}**.

**What this does not show.** Most cells are too weak a test to tell. The return windows overlap, and the history is short.

- In sample there are between {{derive:fam:P.in_sample_purged:n_min|int}} and {{derive:fam:P.in_sample_purged:n_max|int}} prints per primary cell; out of sample, between {{derive:fam:P.out_of_sample:n_min|int}} and {{derive:fam:P.out_of_sample:n_max|int}}.
- The smallest correlation the primary family could reliably detect (with {{protocol:power.target_power|pct0}} probability) was between {{derive:fam:P.in_sample_purged:mdc_min|.2f}} and {{derive:fam:P.in_sample_purged:mdc_max|.2f}} in sample.
- Out of sample it was between {{derive:fam:P.out_of_sample:mdc_min|.2f}} and {{derive:fam:P.out_of_sample:mdc_max|.2f}}. That is the minimum detectable correlation (MDC).

A cell labelled "not determined" says the data cannot tell. A cell labelled "effects at or above X excluded" says only that associations of that size or larger are unlikely, and X is often large. Neither label is evidence that the index and returns are unrelated, and this document does not claim that. It claims only that this much data, tested this strictly, did not show an association.

**The wording.** Because the evidence bar is not met, the pre-registered rule leaves the proposed disclaimer wording equal to the standing sentence: "{{disclaimer:proposed}}" The sentence in force is "{{disclaimer:in_force}}" and stays so until the owner decides at G3.

**Open items.** The owner decides at G3 whether to approve these results and the wording. The owner's answers of 2026-11-23 are recorded, and the items still open at later gates are listed undecided, under "Owner decisions needed at G3".

## Version history

This document reports protocol version {{protocol:meta.version}}. A first version was run before it, and it is disclosed here in full.

- **Version 1 was run first.** Its protocol (digest {{hash:protocol_v1}}) had {{protocol_v1:targets|len}} targets: the six French market returns and Bitcoin (Coin Metrics Community PriceUSD), with the same method in every other respect. It was run once in full, on frozen data with digest {{hash:freeze_v1}}. The version 2 protocol records: "{{protocol:amendment.supersedes_run}}".
- **The owner then removed Bitcoin.** The owner's instruction, as the version 2 protocol records it: "{{protocol:amendment.owner_instruction}}".
- **Why a new version was needed.** Removing a target changes the multiple-testing correction. In the protocol's words: "{{protocol:amendment.reason}}".
- **What changed.** Only the removal and what follows from it, in the protocol's words. Changed:
  - {{protocol:amendment.changed.0}}
  - {{protocol:amendment.changed.1}}
  - {{protocol:amendment.changed.2}}
  - {{protocol:amendment.changed.3}}
  - {{protocol:amendment.changed.4}}
  - {{protocol:amendment.changed.5}}
- **Removed with Bitcoin.**
  - {{protocol:amendment.removed.0}}
  - {{protocol:amendment.removed.1}}
  - {{protocol:amendment.removed.2}}
  - {{protocol:amendment.removed.3}}
  - {{protocol:amendment.removed.4}}
  - {{protocol:amendment.removed.5}}
- **Unchanged.** "{{protocol:amendment.unchanged}}". The protocol adds: "{{protocol:amendment.independence}}".
- **What version 1 found.** Family P had {{derive:fam:v1.P.full:cells|int}} cells. Cells significant at the family level: {{derive:fam:v1.P.in_sample_purged:survivors|int}} in sample, {{derive:fam:v1.P.out_of_sample:survivors|int}} out of sample from 2019 and {{derive:fam:v1.P.full:survivors|int}} on the full sample. The smallest adjusted p was {{derive:fam:v1.P.in_sample_purged:min_adjusted_p|.3f}} in sample ({{derive:fam:v1.P.in_sample_purged:min_adjusted_cell}}), {{derive:fam:v1.P.out_of_sample:min_adjusted_p|.3f}} out of sample ({{derive:fam:v1.P.out_of_sample:min_adjusted_cell}}) and {{derive:fam:v1.P.full:min_adjusted_p|.3f}} on the full sample ({{derive:fam:v1.P.full:min_adjusted_cell}}). The secondary families S1 ({{derive:fam:v1.S1.full:cells|int}} cells) and S2 ({{derive:fam:v1.S2.full:cells|int}} cells) had {{derive:famsum:v1.S1:survivors|int}} and {{derive:famsum:v1.S2:survivors|int}} significant cells over the three samples. The evidence bar of version 1 was **{{verdict:evidence_bar_v1}}**.
- **Version 1 data checks closed by the removal.** The private Bitcoin cross-check against the FRED series CBBTCUSD was outside its pre-registered tolerance in version 1 (largest absolute difference {{v1_01_panel:cbbtcusd_cross_check.max_abs_diff|.4f}} against the limit {{v1_01_panel:cbbtcusd_cross_check.tolerance.max_abs_diff_max|.2f}}, in {{v1_01_panel:cbbtcusd_cross_check.max_abs_diff_month}} only), and the Coin Metrics credit and licence wording could not be verified. Both questions concern Bitcoin only and are closed by its removal, not decided on their merits.
- **Where version 1 lives.** Nothing of version 1 was edited or deleted: its protocol, frozen data, notebooks and results stay in `research/phase2/` beside version 2 (`research/phase2/v2/`), and the document as generated from the version 1 results is kept byte for byte in `research/phase2/v1_superseded/VALIDATION.md`. The order of both versions is tested from git history.

## What was pre-registered

Everything in this section was written into a protocol file and hashed before any return was compared with the index. The protocol digest is {{hash:protocol}}, the methodology file it ran on has digest {{hash:methodology}}, and the frozen return data have digest {{hash:freeze}}. The order of the commits is tested from git history.

Terms, in one line each:

- **Family-wise correction.** When many cells are tested some look significant by chance; the correction raises the bar so that the chance of any false finding inside a family stays at that family's alpha.
- **In sample and out of sample.** In sample is the earlier part of the history (prints up to {{protocol:splits.is_end}}, purged so that no return window reaches into the later part). Out of sample from 2019 ({{protocol:splits.oos_start}} on) is the later part; nothing was chosen on it.
- **Minimum detectable correlation (MDC).** The smallest true correlation a test would pick up with {{protocol:power.target_power|pct0}} probability. A cell whose MDC is large can only detect a very strong association.
- **Not determined.** Not significant, and the data cannot rule out effects as large as the MDC.
- **Effects at or above X excluded.** Not significant, and the whole 95 percent interval of the correlation lies inside plus or minus X, the MDC.
- **Current vintage.** Every value is the history as published on the download date, not as it stood in real time.

### The design

- **Index series.** The headline score only ({{protocol:frozen.prints}}).
- **Targets.** Six return series, all from the Kenneth R. French Data Library. French US is a stand-in for the S&P 500, not the S&P 500 (D-03).

{{table:01_panel:targets}}

- **Predictors.** The level is the "{{protocol:predictors.level}}"; a change is "{{protocol:predictors.change}}".
- **Horizons and lags.** Horizons in months: {{protocol:horizons.values|join}}. Lags in months: {{protocol:lags.values|join}}. The target is the forward return, defined in the protocol as the "{{protocol:construction.forward_return}}".
- **Families.** The primary family is the only confirmatory one. The two secondary families have their own corrections and cannot justify weaker wording alone (D-16). The companion, as the protocol words it: "{{protocol:families.companion}}".

{{table:01_panel:families}}

- **The test.** In the protocol's words: "{{protocol:null.method}}".
- **Adjusted p.** "{{protocol:null.adjusted_p}}".
- **Resampling.** {{protocol:null.resamples}} resamples, blocks of {{protocol:null.block}} months, fixed seed {{protocol:null.seed}}.
- **Intervals.** Hodrick: "{{protocol:intervals.hodrick}}". Newey-West: "{{protocol:intervals.newey_west}}".
- **Labels.** "{{protocol:labels.rule}}"
- **Splits.** In sample: "{{protocol:splits.in_sample}}". Embargo: "{{protocol:splits.embargo}}". Out of sample: "{{protocol:splits.out_of_sample}}". Full: "{{protocol:splits.full}}".
- **Order of work.** "{{protocol:order.rule}}"

## Data and information set

All values are current vintage: the files as published on the download date. A re-download could differ slightly and would be a new freeze.

- **Download date.** {{01_panel:download_date}}, between {{01_panel:freeze_facts.downloaded_utc_first}} and {{01_panel:freeze_facts.downloaded_utc_last}}.
- **Series files.** {{01_panel:freeze_facts.n_series_files|int}} files, {{01_panel:freeze_facts.months|int}} months each, from {{01_panel:freeze_facts.first_month}}.
- **End month.** {{01_panel:freeze_facts.end_month_rule}}; that month is {{01_panel:end_month}}.
- **French files.** "{{protocol:construction.french}}".
- **Risk-free check.** "{{protocol:construction.rf_check}}".

French US is a stand-in for the S&P 500, not the S&P 500. North America is nearly collinear with the US and is never independent evidence; the regional files overlap in membership with the Developed file and with one another, so the six targets are not six independent pieces of evidence.

{{table:01_panel:return_summary}}

### Information set

A return counts as a target only if it begins after the information in the print was public. The protocol defines the Preliminary date of a print as "{{protocol:alignment.preliminary_date}}".

- The first Preliminary date is {{01_panel:first_preliminary_date}}.
- The last Preliminary date is {{01_panel:last_preliminary_date}}.
- Every Preliminary date is the same day of the following month (check `preliminary_dates_all_27th`): {{01_panel:preliminary_dates_all_27th|yn}}.
- Every Preliminary date comes before the first admissible return month: {{01_panel:preliminary_before_first_admissible_month|yn}}.
- First admissible return month: {{protocol:alignment.first_admissible_return_month}}. Window: "{{protocol:alignment.window}}".
- Contemporaneous returns: "{{protocol:alignment.contemporaneous}}".
- Companion: "{{protocol:alignment.companion}}".

### Samples and cells

Each sample resamples one shared span of return months, long enough for the longest window any family uses; the table shows that span for every family and sample. The descriptive samples belong to family P only.

{{table:01_panel:cell_counts}}

## What the data can detect

Overlapping windows carry less independent information than their count suggests: the effective number of independent observations of a 12-month return is far below the number of prints. The index level is persistent: its autocorrelation is {{01_panel:predictor_acf.level.0|.3f}} at lag 1, {{01_panel:predictor_acf.level.5|.3f}} at lag 6 and {{01_panel:predictor_acf.level.11|.3f}} at lag 12. This is what makes the windows carry less than their count. For the index level, on the full sample:

- 1-month returns: {{01_panel:n_eff.level.h1.n|int}} prints, about {{01_panel:n_eff.level.h1.n_eff|.1f}} effectively independent observations.
- 3-month returns: {{01_panel:n_eff.level.h3.n|int}} prints, about {{01_panel:n_eff.level.h3.n_eff|.1f}}.
- 6-month returns: {{01_panel:n_eff.level.h6.n|int}} prints, about {{01_panel:n_eff.level.h6.n_eff|.1f}}.
- 12-month returns: {{01_panel:n_eff.level.h12.n|int}} prints, about {{01_panel:n_eff.level.h12.n_eff|.1f}}.

{{table:01_panel:effective_n}}

The power statement follows. For each family and sample it gives the range of the minimum detectable correlation (MDC) over the cells, at the family level, which is what the labels use; the last column gives the single-cell figure for comparison. Where no value on the pre-registered grid reached the target probability the table says "not reached" and the cell is labelled not determined.

{{table:03_secondary:power_summary}}

What follows from it. In the primary family the MDC reaches {{derive:fam:P.in_sample_purged:mdc_max|.2f}} in sample and {{derive:fam:P.out_of_sample:mdc_max|.2f}} out of sample at its largest, so for those cells only a very strong association could have been detected. In family S2, {{derive:fam:S2.in_sample_purged:no_mdc|int}} of {{derive:fam:S2.in_sample_purged:cells|int}} cells in sample reached no MDC on the grid at all. This is a statement about the data and the test, not about the index.

## Primary family

Family P is the index level at lag 0 (the first admissible return month) against six targets at four horizons. French US is a stand-in for the S&P 500, not the S&P 500. Each table below shows, for one sample, every cell: its N, the correlation r, the slope, two 95 percent intervals on r, the raw resampling p, the p adjusted by the step-down max-T rule, the pre-registered label and the family-level minimum detectable correlation. The Newey-West interval is known to over-reject and is shown for comparison only; the decision statistic is the adjusted p.

The numbers in short, all counted from the tables that follow:

| Family P | In sample, purged | Out of sample from 2019 | Full sample |
|---|---|---|---|
| Cells | {{derive:fam:P.in_sample_purged:cells|int}} | {{derive:fam:P.out_of_sample:cells|int}} | {{derive:fam:P.full:cells|int}} |
| Prints per cell, fewest | {{derive:fam:P.in_sample_purged:n_min|int}} | {{derive:fam:P.out_of_sample:n_min|int}} | {{derive:fam:P.full:n_min|int}} |
| Prints per cell, most | {{derive:fam:P.in_sample_purged:n_max|int}} | {{derive:fam:P.out_of_sample:n_max|int}} | {{derive:fam:P.full:n_max|int}} |
| Family alpha | {{derive:fam:P.in_sample_purged:alpha|.3f}} | {{derive:fam:P.out_of_sample:alpha|.3f}} | {{derive:fam:P.full:alpha|.3f}} |
| Family critical value (null standard deviations) | {{derive:fam:P.in_sample_purged:critical_value|.2f}} | {{derive:fam:P.out_of_sample:critical_value|.2f}} | {{derive:fam:P.full:critical_value|.2f}} |
| Cells significant at the family level | {{derive:fam:P.in_sample_purged:significant|int}} | {{derive:fam:P.out_of_sample:significant|int}} | {{derive:fam:P.full:significant|int}} |
| Cells labelled "effects at or above X excluded" | {{derive:fam:P.in_sample_purged:excluded|int}} | {{derive:fam:P.out_of_sample:excluded|int}} | {{derive:fam:P.full:excluded|int}} |
| Cells labelled "not determined" | {{derive:fam:P.in_sample_purged:not_determined|int}} | {{derive:fam:P.out_of_sample:not_determined|int}} | {{derive:fam:P.full:not_determined|int}} |
| Smallest adjusted p | {{derive:fam:P.in_sample_purged:min_adjusted_p|.3f}} | {{derive:fam:P.out_of_sample:min_adjusted_p|.3f}} | {{derive:fam:P.full:min_adjusted_p|.3f}} |
| Smallest minimum detectable correlation | {{derive:fam:P.in_sample_purged:mdc_min|.2f}} | {{derive:fam:P.out_of_sample:mdc_min|.2f}} | {{derive:fam:P.full:mdc_min|.2f}} |
| Largest minimum detectable correlation | {{derive:fam:P.in_sample_purged:mdc_max|.2f}} | {{derive:fam:P.out_of_sample:mdc_max|.2f}} | {{derive:fam:P.full:mdc_max|.2f}} |
| Lowest observed r | {{derive:fam:P.in_sample_purged:r_min|.3f}} | {{derive:fam:P.out_of_sample:r_min|.3f}} | {{derive:fam:P.full:r_min|.3f}} |
| Highest observed r | {{derive:fam:P.in_sample_purged:r_max|.3f}} | {{derive:fam:P.out_of_sample:r_max|.3f}} | {{derive:fam:P.full:r_max|.3f}} |

### In sample, purged

{{table:02_primary:p_in_sample_purged}}

### Out of sample from 2019

{{table:02_primary:p_out_of_sample}}

### Full sample

{{table:02_primary:p_full}}

### The lag 1 companion

The {{03_secondary:companion_lag1_ids|len}} level cells at lag 1 (first return month after the Final date) are the companion pre-registered next to family P. They are members of family S2 and keep their S2-adjusted values; nothing was recomputed for them. They show what stays legitimate if the Final value, rather than the Preliminary value, is the predictor.

{{table:03_secondary:companion}}

## Evidence bar verdict

**Evidence bar: {{verdict:evidence_bar}}** (family {{protocol:evidence_bar.family}}; in-sample survivors: {{02_primary:evidence_bar.survivors|len}}; threshold for an out-of-sample pass: {{02_primary:evidence_bar.threshold|.4f?}}).

The pre-registered rule: {{protocol:evidence_bar.steps}}

{{table:02_primary:evidence_bar}}

- The family alpha used for the survivors: {{02_primary:family_alpha|.3f}}.
- Evidence bar met, as recorded by the notebook: {{02_primary:evidence_bar_met|yn}}.
- Cells that passed the out-of-sample step: {{02_primary:evidence_bar.passing|len}}.

No cell of family P was significant at the family level in sample, so there are no survivors to take to the out-of-sample test and the threshold is not defined. That is a consequence of the rule, not a choice made here. The protocol adds: "{{protocol:evidence_bar.secondary}}" and "{{protocol:evidence_bar.companions}}".

## Secondary families

Family S1 is the three index changes at lag 0; family S2 is every predictor at lags 1 to 6. Each has its own family alpha and critical value. They are secondary: a result in them alone cannot justify weaker wording (D-16), and none was passed to the evidence bar.

Cells by label, for all three families and the three samples:

{{table:03_secondary:label_counts}}

The survivors the notebook recorded, per family and sample:

| Survivors recorded | In sample, purged | Out of sample from 2019 | Full sample |
|---|---|---|---|
| Family S1 | {{03_secondary:secondary_survivors.S1.in_sample_purged|len}} | {{03_secondary:secondary_survivors.S1.out_of_sample|len}} | {{03_secondary:secondary_survivors.S1.full|len}} |
| Family S2 | {{03_secondary:secondary_survivors.S2.in_sample_purged|len}} | {{03_secondary:secondary_survivors.S2.out_of_sample|len}} | {{03_secondary:secondary_survivors.S2.full|len}} |

### Family S1

| Family S1 | In sample, purged | Out of sample from 2019 | Full sample |
|---|---|---|---|
| Cells | {{derive:fam:S1.in_sample_purged:cells|int}} | {{derive:fam:S1.out_of_sample:cells|int}} | {{derive:fam:S1.full:cells|int}} |
| Family alpha | {{derive:fam:S1.in_sample_purged:alpha|.3f}} | {{derive:fam:S1.out_of_sample:alpha|.3f}} | {{derive:fam:S1.full:alpha|.3f}} |
| Family critical value (null standard deviations) | {{derive:fam:S1.in_sample_purged:critical_value|.2f}} | {{derive:fam:S1.out_of_sample:critical_value|.2f}} | {{derive:fam:S1.full:critical_value|.2f}} |
| Cells significant at the family level | {{derive:fam:S1.in_sample_purged:significant|int}} | {{derive:fam:S1.out_of_sample:significant|int}} | {{derive:fam:S1.full:significant|int}} |
| Cells labelled "effects at or above X excluded" | {{derive:fam:S1.in_sample_purged:excluded|int}} | {{derive:fam:S1.out_of_sample:excluded|int}} | {{derive:fam:S1.full:excluded|int}} |
| Cells labelled "not determined" | {{derive:fam:S1.in_sample_purged:not_determined|int}} | {{derive:fam:S1.out_of_sample:not_determined|int}} | {{derive:fam:S1.full:not_determined|int}} |
| Smallest adjusted p | {{derive:fam:S1.in_sample_purged:min_adjusted_p|.3f}} | {{derive:fam:S1.out_of_sample:min_adjusted_p|.3f}} | {{derive:fam:S1.full:min_adjusted_p|.3f}} |
| Largest minimum detectable correlation | {{derive:fam:S1.in_sample_purged:mdc_max|.2f}} | {{derive:fam:S1.out_of_sample:mdc_max|.2f}} | {{derive:fam:S1.full:mdc_max|.2f}} |

{{table:03_secondary:s1_summary}}

### Family S2

| Family S2 | In sample, purged | Out of sample from 2019 | Full sample |
|---|---|---|---|
| Cells | {{derive:fam:S2.in_sample_purged:cells|int}} | {{derive:fam:S2.out_of_sample:cells|int}} | {{derive:fam:S2.full:cells|int}} |
| Family alpha | {{derive:fam:S2.in_sample_purged:alpha|.3f}} | {{derive:fam:S2.out_of_sample:alpha|.3f}} | {{derive:fam:S2.full:alpha|.3f}} |
| Family critical value (null standard deviations) | {{derive:fam:S2.in_sample_purged:critical_value|.2f}} | {{derive:fam:S2.out_of_sample:critical_value|.2f}} | {{derive:fam:S2.full:critical_value|.2f}} |
| Cells significant at the family level | {{derive:fam:S2.in_sample_purged:significant|int}} | {{derive:fam:S2.out_of_sample:significant|int}} | {{derive:fam:S2.full:significant|int}} |
| Cells labelled "effects at or above X excluded" | {{derive:fam:S2.in_sample_purged:excluded|int}} | {{derive:fam:S2.out_of_sample:excluded|int}} | {{derive:fam:S2.full:excluded|int}} |
| Cells labelled "not determined" | {{derive:fam:S2.in_sample_purged:not_determined|int}} | {{derive:fam:S2.out_of_sample:not_determined|int}} | {{derive:fam:S2.full:not_determined|int}} |
| Smallest adjusted p | {{derive:fam:S2.in_sample_purged:min_adjusted_p|.3f}} | {{derive:fam:S2.out_of_sample:min_adjusted_p|.3f}} | {{derive:fam:S2.full:min_adjusted_p|.3f}} |
| Largest minimum detectable correlation | {{derive:fam:S2.in_sample_purged:mdc_max|.2f}} | {{derive:fam:S2.out_of_sample:mdc_max|.2f}} | {{derive:fam:S2.full:mdc_max|.2f}} |

{{table:03_secondary:s2_summary}}

The same family by lag, so that every lag is visible:

{{table:03_secondary:s2_by_lag}}

Cells with a raw resampling p at or below the orientation threshold are counted only to show how many cells look interesting before correction; they are not findings. The family-wise correction is the decision rule. Every cell, with its label, is in Appendices B and C.

## Sub-samples and sensitivities

These are descriptive companions of family P; they are reported next to the verdict and cannot create a pass.

- The excluded range runs from {{04_robustness:subsample_exclude.0}} to {{04_robustness:subsample_exclude.1}}.
- Why: it is the distortion range of the frozen index, from the prototype's distortion diagnostic (brief phase 1).
- The four sub-samples are listed in the table, in the order of the protocol.

{{table:04_robustness:subsamples}}

The sensitivities change one setting at a time: the unpurged in-sample split, and resampling blocks of {{04_robustness:block_sensitivity_lengths|join}} months in place of the protocol's.

{{table:04_robustness:sensitivities}}

No sub-sample or sensitivity run has a cell significant at its family level (see the column of significant cells), and none of them can change the evidence bar.

## Size distortion and the Stambaugh channel

Two things can make tests on persistent predictors and overlapping returns over-reject: overlapping windows, and a predictor whose innovations are correlated with returns (the Stambaugh channel). The Newey-West interval is known to over-reject here, which is why it is only a comparison column. The table below gives the correlation between the index level's AR(1) innovation and the same-month return, per target; it is a descriptive diagnostic, in no family and with no interval because none was pre-registered.

- The level's AR(1) coefficient, over {{05_diagnostics:stambaugh.french_us.n|int}} innovations, is {{05_diagnostics:stambaugh.french_us.ar1|.4f}}.
- The innovation correlation for French US (the stand-in) is {{05_diagnostics:stambaugh.french_us.innovation_corr|signed3}}; the other targets are in the table.

{{table:05_diagnostics:stambaugh}}

Next to it, copied from the pinned design simulations (synthetic data; planning numbers, not validation results; {{05_diagnostics:design_sizes.config.size_reps|int}} replications per row), are the sizes of the three interval or test columns at innovation correlations of {{05_diagnostics:design_sizes.innovation_corrs|join}}. A correct test has size near its nominal level.

{{table:05_diagnostics:design_sizes}}

## Band variant (v1.1 candidate, descriptive)

The protocol's role for it: "{{protocol:diagnostics.band_variant.role}}". The variant is the empirical-percentile band proposal carried from G2 (K68); it is descriptive only here and is not adopted. Adopting it would be a new methodology version with a full recompute and an overlap period.

- Bands recomputed from the level equal the frozen history's band column: {{05_diagnostics:frozen_bands_equal_history|yn}}, for {{05_diagnostics:frozen_bands_checked|int}} prints.
- The frozen edges are {{05_diagnostics:edges_frozen|join}}.
- The bootstrap uses {{05_diagnostics:band_variant.resamples|int}} resamples in blocks of {{05_diagnostics:band_variant.block|int}} months; the statistic is {{05_diagnostics:band_variant.statistic}}.

The table counts the prints in each band under the frozen edges and under the percentile edges, per horizon. Every band holds at least one print in every configuration, but the Expanding band holds very few under the frozen edges, so its bootstrap intervals are fragile and are not interpreted.

{{table:05_diagnostics:band_variant}}

The mean forward 12-month log return by band under the frozen edges follows, with the moving-block bootstrap interval. The other configurations and horizons are in the results file. A band with few prints has a degenerate or undefined interval in many resamples.

{{table:05_diagnostics:band_means}}

Nothing here is a test: no family, no p-value, no effect on the evidence bar or on the frozen run.

## Proposed disclaimer wording

The standing sentence, carried on every response until G3: "{{disclaimer:standing}}"

The proposed sentence, computed by the pre-registered wording rule from the verdict above: "{{disclaimer:proposed}}"

The sentence in force now: "{{disclaimer:in_force}}"

The rule, in the protocol's words: "{{protocol:wording.rule}}". When the bar is met, the proposal is filled from this template: "{{protocol:wording.template_met}}"

The evidence bar is {{verdict:evidence_bar}}, so the proposal equals the standing sentence and the results as they stand cannot justify weaker wording. This is a proposal for the owner to approve or leave at G3. Nothing is adopted here; the change, if the owner makes it, is one edit of the `in_force` key in `research/phase2/disclaimer.toml`.

## Assumptions and limitations

- **Current vintage, and the Final-versus-Preliminary value.** The stored history is the current vintage. Using the value for month M on its Preliminary date presumes that value equalled the later, revised one. Several inputs, and the rolling yardstick built from them, are revised after first publication. The lag 1 companion, whose first return month follows the Final date, is the bound on this: its cells stay legitimate if the Final value is the predictor. The protocol states the limit in its own words: "{{protocol:alignment.limitations}}"
- **Constant weights.** The foreign-currency legs use constant 2025 mean weights for all history, as the frozen methodology fixes them; the relative weights in earlier years therefore use later relative sizes. This cannot be changed in this phase; a change is a new version.
- **Overlapping horizons and effective sample size.** Windows of 3, 6 and 12 months overlap; the effective number of observations is far below the print count (see the table in "What the data can detect"). The resampling test and the Hodrick interval allow for this; the Newey-West interval is known to over-reject.
- **The Stambaugh channel.** A persistent predictor whose innovations are correlated with returns can make tests over-reject; the diagnostic and the design simulations are reported, not corrected for.
- **One regime set.** The prints begin in 2014, so the history is one run of market conditions with few distinct episodes, and it holds one pronounced stretch of index movement, the range {{04_robustness:subsample_exclude.0}} to {{04_robustness:subsample_exclude.1}} that the protocol removes in its sub-samples. The effective sample size, not the print count, is the size of the evidence.
- **Real release dates.** The Preliminary date is computed from the methodology's calendar and the prototype's mode rules (brief phase 1); a real publication can fall after that date, and returns in the gap would then not be a clean target. The lag 1 companion bounds this too.
- **French developed-market source data.** The library page mentions Morgan Stanley Capital International and Bloomberg only once, in the sentence "{{evidence:french:french_library_msci_note.value_collapsed}}" The recorded evidence places that sentence: "{{evidence:french:french_library_msci_note.statement}}". The Developed Markets details page names no data vendor (recorded: "{{evidence:french:french_developed_source_not_found.statement}}"), so the evidence does not say which vendor the six regional market files are built from. D-02 left out MSCI's own series because its terms bar deriving data or indices; whether that bears on the French files is not established.
- **Licence, fair use assumed.** No terms-of-use statement was found on the library page or on the Developed Markets details page, so the French library's licence has not been independently verified. The owner's instruction of 2026-11-23 is to proceed on a fair-use basis; that is the owner's stance, not a verification. K29 compliance still applies: the source is credited (see "Sources and modifications") and the raw files are not redistributed.
- **What was not run.** Pillar-level predictors, other targets, the S&P 500 itself and any real-time vintage of the index were not run (D-02, D-03, D-04). Index levels were never regressed against price or index levels; only forward cumulative log returns are targets.

{{sources}}

## Owner decisions needed at G3

Nothing below is decided in this document.

**For the owner at G3.**

- **The version 2 results and the disclaimer wording.** Approve the results, and either keep the standing sentence or adopt the proposed wording. By the pre-registered rule the proposal equals the standing sentence. The change, if any, is one edit of `in_force`. Open, for the owner.
- **The union split span.** Every sample resamples one span that covers every family's longest window. For the descriptive samples of family P that span is slightly longer than P needs: the unpurged in-sample split's span ends in {{01_panel:split_spans.in_sample_unpurged.last_month}}, although its prints end in {{protocol:splits.is_end}}. It affects only descriptive companions. Approving the results accepts it as fixed in the protocol. Open, for the owner.
- **The descriptive sample definitions.** The excluded range and the four sub-sample definitions are fixed in the protocol and are descriptive only. Open, for the owner.
- **The Preliminary date.** It is computed as the same day of the following month for every print ({{01_panel:first_preliminary_date}} is the first); real release dates may fall later, and the lag 1 companion is the bound. Open, for the owner.
- **Current vintage and constant weights.** The two limits stated under "Assumptions and limitations" cannot be removed without a new methodology version or a real-time history. Open, for the owner.

**Answered by the owner on 2026-11-23 (recorded, not decided here).**

- Bitcoin is removed from the validation; this document is the re-run under protocol version {{protocol:meta.version}}.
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

{{table:02_primary:appendix_p}}

## Appendix B: family S1, every cell

Every cell of family S1 (the three index changes at lag 0).

{{table:03_secondary:appendix_s1}}

## Appendix C: family S2, every cell

Every cell of family S2 (every predictor at lags 1 to 6).

{{table:03_secondary:appendix_s2}}
