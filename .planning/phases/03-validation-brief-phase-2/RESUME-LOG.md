# Resume log: Phase 3 (validation, brief phase 2)

Hand-over between Claude sessions, newest last.

## Session 2, 2026-11-18 to 2026-11-19

### Where this session started (Phase 3)
- Phase 2 complete and verified; G2 answered (approve-with-answers, K67 to K69). Owner then said: skip the poor-fit validation data, use the in-scope data, begin Phase 3.
- Discussion (03-CONTEXT.md D-01 to D-18): targets = six French regions + Bitcoin (Coin Metrics `PriceUSD`; CBBTCUSD private cross-check only); headline only; horizons 1/3/6/12; lags 0 to 6; evidence bar = survive correction in-sample and keep sign and significance out of sample; French US stands in for the S&P 500; primary family = level at the first admissible month (28 cells); standing sentence = "The index has not been shown to forecast returns."
- Research (03-RESEARCH.md; orchestrator corrections at its end win): expected outcome is that the standing line stays; recommended test = null-imposed circular block resampling with Westfall-Young step-down max-T; hosts added to the environment (mba.tuck.dartmouth.edu, community-api.coinmetrics.io, docs.coinmetrics.io, coinmetrics.io); statsmodels 0.15.0 and scipy 1.18.1 approved after a PyPI provenance check; Coin Metrics `ReferenceRateUSD` has only about a week of community history so `PriceUSD` is used.
- Plans: 12 plans in 7 waves (03-01 to 03-12), committed dc589b5. Plan check: 0 blockers, 0 warnings, 2 info (the checker read 03-02, 03-04, 03-06 and 03-12 in full and sampled the others).

### Where this session left off
(updated as waves complete)
