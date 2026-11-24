# Resume log: Phase 3 (validation, brief phase 2)

Hand-over between Claude sessions, newest last.

## Session 2, 2026-11-18 to 2026-11-19

### Where this session started (Phase 3)
- Phase 2 complete and verified; G2 answered (approve-with-answers, K67 to K69). Owner then said: skip the poor-fit validation data, use the in-scope data, begin Phase 3.
- Discussion (03-CONTEXT.md D-01 to D-18): targets = six French regions + Bitcoin (Coin Metrics `PriceUSD`; CBBTCUSD private cross-check only); headline only; horizons 1/3/6/12; lags 0 to 6; evidence bar = survive correction in-sample and keep sign and significance out of sample; French US stands in for the S&P 500; primary family = level at the first admissible month (28 cells); standing sentence = "The index has not been shown to forecast returns."
- Research (03-RESEARCH.md; orchestrator corrections at its end win): expected outcome is that the standing line stays; recommended test = null-imposed circular block resampling with Westfall-Young step-down max-T; hosts added to the environment (mba.tuck.dartmouth.edu, community-api.coinmetrics.io, docs.coinmetrics.io, coinmetrics.io); statsmodels 0.15.0 and scipy 1.18.1 approved after a PyPI provenance check; Coin Metrics `ReferenceRateUSD` has only about a week of community history so `PriceUSD` is used.
- Plans: 12 plans in 7 waves (03-01 to 03-12), committed dc589b5. Plan check: 0 blockers, 0 warnings, 2 info (the checker read 03-02, 03-04, 03-06 and 03-12 in full and sampled the others).

### Where this session left off
- Wave 1 (03-01 scaffold) merged: scipy 1.18.1 and statsmodels 0.15.0 pinned in the research group only (lock gained exactly the seven planned packages, none changed, 64 to 71, all from PyPI); `narwhals<2.29` constraint; returns-root scrub (`--returns-families`); guard tests for the closed roots, naming, legacy levels, K36 and the D-10 pre-check. Gate after merge: 1089 fast tests, scrub 0 hits (965 files), `freeze.py --check` 0 differences, `uv lock --check` ok, runtime dependencies empty, no `src/gli`.
- Next: wave 2 (03-02 scaffold B, 03-03 alignment, 03-04 data pull, 03-05 engine), then 03-06 protocol and hash, 03-07 panel, 03-08 to 03-10 results, 03-11 document, 03-12 decisions and the G3 checkpoint.

(Where this session left off is updated at the end of each wave.)

## Wave 2 (plans 03-02..03-05) merged 2026-11-19
- Merged all four; fast suite 1,260 passed (8 deselected), scrub 996 files 0 hits, freeze --check 0 differences, no src/gli, frozen paths diff empty.
- Open for owner (carry to G3, not decided): (1) Coin Metrics terms page redirects to talos.com (not an allowed host), so credit/licence wording unverified; (2) CBBTCUSD cross-check max abs diff 0.0534 vs 0.05 pre-registered limit (only 2015-01 exceeds; corr 0.9983, median 0.0023); tolerance NOT loosened; (3) French licence unverified; (4) evidence-bar threshold is oos_alpha/number of survivors (not full Holm) per 03-05; (5) design-sim minimum detectable correlation 0.30 vs research 0.37, cite design_sims.json.
- Plan 03-06 must pin SHA-256 of alignment.py, inference.py, power_rules.py, design_sims.json, returns_loader.py at its own time.

## Wave 3 (plan 03-06) merged 2026-11-19
- Protocol committed alone (533b01c) then freeze (9394ab4); ancestry test passes. Protocol sha256 3a69019e...6d1be. E = 2026-09 (154 months from 2013-12), download date 2026-11-19.
- Gates on merged tree: 1,309 fast passed, scrub 998 files 0 hits, freeze checks 0 differences, no src/gli, frozen paths unchanged.
- Owner-visible: evidence-bar threshold oos_alpha/survivors (pinned; change = amendment); CBBTCUSD max diff 0.0534 > 0.05 recorded as outside tolerance, not loosened; Coin Metrics and French licence unverified.
- Next: wave 4 = 03-07 (panel/runner/notebook), then 03-08/09/10.

## Wave 4 (plan 03-07) merged 2026-11-19
- validate/{panel,run}.py, notebook 01_panel (descriptive only), re-execution test. Gates: 1,385 fast passed, scrub 1001 files 0 hits, freeze checks 0 differences, order test 19 passed, no src/gli, pinned files/frozen paths unchanged. Runner proven on planted synthetic panels only; real family results begin in wave 5.
- Design choice: each split uses one union span over all families' lags/horizons (descriptive P-only splits are slightly longer, e.g. unpurged in-sample ends 2020-07). Must be revisited before any real result if a P-only span is wanted.
- Next: wave 5 = 03-08 (family P), 03-09 (S1/S2), 03-10 (sub-samples/sensitivities) in parallel.

## Wave 5 (plans 03-08, 03-09, 03-10) merged 2026-11-19
- Real results, each run once under the hashed protocol, no tuning.
- Family P (28 cells): 0 in-sample survivors at alpha 0.04 on every split; D-05 evidence bar NOT met (standing sentence unchanged by rule). Smallest adjusted p: 0.833 IS, 0.598 OOS, 0.350 full. Labels: "effects excluded" 23/20/17 of 28 but family MDC reaches 0.90-0.95, so document wording must not read as "no effect".
- S1/S2: no survivors on any split (smallest adjusted p S1 0.4189/0.1334/0.0766; S2 0.2705/0.3724/0.0635). Lag-1 level companion smallest adj p > 0.98.
- Sub-samples, sensitivities (unpurged, blocks 3/12, BTC shift), Stambaugh (AR1 0.9416; innovation corr -0.082..+0.072), band variant described only; none creates a pass.
- Gates on merged tree: 1,466 fast passed, scrub 1013 files 0 hits, freeze checks 0 differences, order test 19 passed, no src/gli, protocol/engine/frozen paths unchanged. Slow suites passed in each worktree (not re-run on merged tree).
- Next: wave 6 = 03-11 (docs/VALIDATION.md builder + disclaimer.toml), wave 7 = 03-12 (decisions, full gate, blocking G3 checkpoint).

## Wave 6 (plan 03-11) merged 2026-11-19
- docs/VALIDATION.md generated from results (18 sections, 28/84/672 cells, 19 stand-in captions), disclaimer.toml (standing/proposed/in_force=standing). Proposed wording equals standing (bar not met).
- Gates on merged tree: 1,526 fast passed, scrub 1013 files 0 hits, freeze 0 differences, order test 19 passed, no src/gli, results/notebooks/protocol/DECISIONS/frozen paths unchanged; banned phrase and forbidden dollar-index names absent from VALIDATION.md. Executor ran slow suite alone: 13 passed.
- Flag for 03-12/owner: pinned wording template would read "...return (stand-in...) returns" if the bar were ever met (not an issue now); appendix tables unrendered by a Markdown renderer.
- Next: wave 7 = 03-12 (DECISIONS rows from K71, full gate, blocking G3 checkpoint).

## Wave 7 (plan 03-12 tasks 1-2) merged 2026-11-23: STOPPED AT GATE G3
- DECISIONS rows K71..K99 (protocol record, owner-answer records, info set, freeze, licences, verdict, power, secondary results, 17 new deviation rows, last row = open owner items). K1..K70 unchanged. in_force = standing.
- Gates on merged tree: 1,535 fast passed, scrub 1013 files 0 hits, freeze 0 differences, order test 19 passed, no src/gli. Executor ran slow suite: 13 passed (not re-run on merged tree). Requests 18 of 25. origin/main is 42d23f9 (plan expected 3aebb90; nothing pushed to main by us).
- Known issue for G3: docs/VALIDATION.md "Assumptions and limitations" attributes the MSCI/Bloomberg vendor sentence to the Developed Markets files, but evidence says it ends the International Indices paragraph. Recorded in K76/K99, not fixed (fix = back to G3).
- Waiting on owner: G3 answer (approve / approve-with-answers / change / redirect). Do not start Phase 4 or push to main before it.

## Post-G3 amendment 03-13 merged 2026-11-24: protocol v2 (Bitcoin dropped)
- Owner (2026-11-23): fix vendor sentence; drop Bitcoin (v2 + full re-run); assume fair use of data; threshold stays oos_alpha/survivors; K24 = httpx2 (record only); China items keep BIS x10; K27 keep ICE files; K30 covered by fair-use stance; K35 keep K25/K28; band candidate parked until after parallel run.
- v2: six French targets, P 24 / S1 72 / S2 576 cells. No survivors anywhere; evidence bar not met; wording unchanged (in_force = standing). v1 intact in git, superseded copy of doc at research/phase2/v1_superseded/. v2 protocol sha256 6d874e9f...72b2e4 committed alone (4ec2a2d) before v2 freeze/results. No pinned engine file changed.
- DECISIONS K100..K111 (K1..K99 byte-identical). Still open: PBOC 2011-2014 pages, ECB equity-index history length, akshare host, China M2 single-source review, deployment host (G4), K29 release obligations (G4).
- Gates on merged tree: 1,626 fast passed, scrub 1013 files 0 hits, freeze v1/v2 identical, doc --check 0, order tests 33 passed, no src/gli, methodology hash matches. Executor ran slow suite: 18 passed.
- STATE: still at gate G3 (owner re-approval of v2 results needed). Phase 4 not started.
