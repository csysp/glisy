# GLI v1.0 notebook prototype: results for gate G2

Status: awaiting gate G2. This document is generated from the executed notebooks' results files by `research/phase1/build_prototype_doc.py`; no number in it is typed by hand, and each one is followed by a hidden marker that names the notebook cell (or file) it came from. Every number is current vintage: the history as published on the pull date, not point-in-time vintages. The document reports what was run. It does not recommend adopting any change, variant or reading; the owner decides at G2.

## G2 trigger verdict

Two checks were written down before any index value existed, in `research/phase1/preregistered.toml` (SHA-256 67972ef4362cc6af9b32143c784d4d7f1d45be88bf6f852e8994206dff5c9671<!-- file:research/phase1/preregistered.toml.sha256 -->). Each is stated here as met or not met, with the number of monthly prints N it rests on. Where a check is met, the design report's prescribed response is shown as a proposal. Nothing is applied: the frozen index is unchanged.

### Band trigger

The question: are the realised band shares far from the shares the scale would give if scores were spread evenly over 0 to 100, which is 16/15/38/15/16 percent for the five bands (Crunch, Tightening, Neutral, Expanding, Abundant)? "Far" is decided by a test fixed in advance. The distance between realised and expected shares (half the sum of the five absolute differences) is compared with the same distance on made-up histories, called surrogates. A surrogate is a scrambled copy of the three pillar signals that keeps each signal's own smoothness over time and the way the three move together, but not the timing of events; it goes through the full two-stage calculation of the frozen method. The trigger is met if at most 99<!-- cell:01_history/c06 --> of 2000<!-- cell:01_history/c06 --> surrogate distances are at least as large as the observed one.

Before the test was used on real values it was calibrated on invented stationary data run through the real pipeline: 300<!-- cell:calibration/c02 --> repetitions with 199<!-- cell:calibration/c02 --> surrogates each. The false-alarm rate was 5.7%<!-- cell:calibration/c03 --> at autocorrelation 0.5<!-- cell:calibration/c02 --> and 4.0%<!-- cell:calibration/c03 --> at 0.9<!-- cell:calibration/c02 -->, against a pre-registered limit of 9.0%<!-- cell:calibration/c02 -->. Calibration passed: yes<!-- cell:calibration/c04 -->, rule used: primary<!-- cell:calibration/c04 -->, fallback rule run: no<!-- cell:calibration/c04 -->.

Result on the real prints (2014-01<!-- cell:01_history/c02 --> to 2026-09<!-- cell:01_history/c02 -->): observed distance 0.2913<!-- cell:01_history/c06 -->; 4<!-- cell:01_history/c06 --> of 2000<!-- cell:01_history/c06 --> surrogate distances were at least that large; Monte Carlo p-value 0.0025<!-- cell:01_history/c06 -->; N = 153<!-- cell:01_history/c06 -->.

**Band trigger: met<!-- cell:01_history/c06 -->** (N = 153<!-- cell:01_history/c02 -->). Proposal for the owner, not applied: propose replacing band edges with empirical percentiles.<!-- cell:01_history/c06 --><!-- prereg:preregistered.toml -->

### Correlation trigger

The question: do pillar 1 and pillar 2 move together so closely that they count twice? The pre-registered statistic is the Pearson correlation r between z1 and z2, the two pillar scores before squashing, over the official print months. The trigger is met only if the point estimate is above 0.80<!-- prereg:preregistered.toml -->.

Result: r(z1, z2) = 0.7373<!-- cell:01_history/c07 -->, 95% block-bootstrap interval 0.1560<!-- cell:01_history/c07 --> to 0.8904<!-- cell:01_history/c07 -->, N = 153<!-- cell:01_history/c07 -->.

**Correlation trigger: not met<!-- cell:01_history/c07 -->** (N = 153<!-- cell:01_history/c07 -->). No change is proposed under the pre-registered rule.<!-- cell:01_history/c07 -->
