# Phase 3: Validation (brief phase 2) - Discussion Log

> Audit trail only; not consumed by downstream agents. Decisions are in `03-CONTEXT.md`.

**Date:** 2026-11-18
**Opening instruction (owner):** "dont bother with poor fit data use what is outlined within scope then begin phase 3". Read as: skip the poor-fit sources named in the research note (FRED S&P 500, Dow and Nasdaq, MSCI, ECB FM equity series, JPX) and use the sources that note recommends within the design report's protocol.

**Mode note:** the "which areas to discuss" step was skipped; the four owner-level choices were asked directly in one multi-question prompt, each with a recommended answer. Everything else (HAC bandwidth, block length, correction method, power) is research and was left to the researcher and planner.

## Q1 Targets (multi-select)
Options: French US/Developed/Europe/Japan (recommended); French Asia Pacific ex Japan and North America; Bitcoin (Coin Metrics, FRED CBBTCUSD cross-check); Shiller US as cross-check.
**Owner selected:** French US/Developed/Europe/Japan; French Asia Pacific ex Japan and North America; Bitcoin. Not selected: Shiller.
**Note raised afterwards (planner constraint D-13):** seven targets x four horizons x four predictors x seven lags is up to 784 cells; the protocol must structure primary and secondary families without dropping a selected target from reporting.

## Q2 Test family
Options: headline with 4 horizons (recommended); headline plus three pillars; headline, 1 and 3 months only.
**Owner selected:** headline, 4 horizons (forward 1, 3, 6, 12 months; predictors level and 1-, 3-, 6-month changes; lags 0 to 6).

## Q3 Evidence bar for any wording change
Options: survive correction in- and out-of-sample (recommended); out-of-sample after correction only; never loosen in version 1.
**Owner selected:** survive correction in-sample and keep sign and significance out of sample from 2019.

## Q4 The S&P 500 target
Options: French US as a stated stand-in (recommended); report no S&P target.
**Owner selected:** French US as a stated stand-in.

## Claude's discretion
HAC bandwidth, block length, resamples, correction method per family, power calculation, notebook and module structure, document generation.

## Deferred ideas
Pillar-level predictors; China and other equity or bond targets; Shiller; FRED SP500 and other poor-fit sources; the v1.1 band variant as a primary test.
