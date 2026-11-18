# GLI v1.0 notebook prototype: results for gate G2

Status: awaiting gate G2. This document is generated from the executed notebooks' results files by `research/phase1/build_prototype_doc.py`; no number in it is typed by hand, and each one is followed by a hidden marker that names the notebook cell (or file) it came from. Every number is current vintage: the history as published on the pull date, not point-in-time vintages. The document reports what was run. It does not recommend adopting any change, variant or reading; the owner decides at G2.

## G2 trigger verdict

Two checks were written down before any index value existed, in `research/phase1/preregistered.toml` (SHA-256 {{hash:preregistered}}). Each is stated here as met or not met, with the number of monthly prints N it rests on. Where a check is met, the design report's prescribed response is shown as a proposal. Nothing is applied: the frozen index is unchanged.

### Band trigger

The question: are the realised band shares far from the shares the scale would give if scores were spread evenly over 0 to 100, which is 16/15/38/15/16 percent for the five bands (Crunch, Tightening, Neutral, Expanding, Abundant)? "Far" is decided by a test fixed in advance. The distance between realised and expected shares (half the sum of the five absolute differences) is compared with the same distance on made-up histories, called surrogates. A surrogate is a scrambled copy of the three pillar signals that keeps each signal's own smoothness over time and the way the three move together, but not the timing of events; it goes through the full two-stage calculation of the frozen method. The trigger is met if at most {{01_history:band_trigger.max_count}} of {{01_history:band_trigger.surrogates}} surrogate distances are at least as large as the observed one.

Before the test was used on real values it was calibrated on invented stationary data run through the real pipeline: {{calibration:reps}} repetitions with {{calibration:surrogates_per_rep}} surrogates each. The false-alarm rate was {{calibration:rate_rho_0_5|pct1}} at autocorrelation {{calibration:rho_values.0|.1f}} and {{calibration:rate_rho_0_9|pct1}} at {{calibration:rho_values.1|.1f}}, against a pre-registered limit of {{calibration:max_rejection_rate|pct1}}. Calibration passed: {{calibration:primary_passes|yn}}, rule used: {{calibration:selected_rule}}, fallback rule run: {{calibration:fallback_rerun|yn}}.

Result on the real prints ({{01_history:first_print}} to {{01_history:last_print}}): observed distance {{01_history:band_trigger.tv_obs|.4f}}; {{01_history:band_trigger.count_ge}} of {{01_history:band_trigger.surrogates}} surrogate distances were at least that large; Monte Carlo p-value {{01_history:band_trigger.p_value|.4f}}; N = {{01_history:band_trigger.n_prints}}.

**Band trigger: {{verdict:band}}** (N = {{01_history:n_prints}}). {{proposal:band}}

### Correlation trigger

The question: do pillar 1 and pillar 2 move together so closely that they count twice? The pre-registered statistic is the Pearson correlation r between z1 and z2, the two pillar scores before squashing, over the official print months. The trigger is met only if the point estimate is above {{prereg:correlation_trigger.threshold|.2f}}.

Result: r(z1, z2) = {{01_history:r_z1_z2|.4f}}, 95% block-bootstrap interval {{01_history:r_z1_z2_interval.lower|.4f}} to {{01_history:r_z1_z2_interval.upper|.4f}}, N = {{01_history:r_z1_z2_interval.n}}.

**Correlation trigger: {{verdict:correlation}}** (N = {{01_history:r_z1_z2_interval.n}}). {{proposal:correlation}}
