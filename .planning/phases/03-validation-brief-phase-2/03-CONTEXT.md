# Phase 3: Validation (brief phase 2) - Context

**Gathered:** 2026-11-18
**Status:** Ready for planning
**Mode:** discuss, streamlined: the four owner-level choices below were asked directly in chat with a recommended answer each (the separate "which areas to discuss" step was skipped). The owner's instruction that opened the phase: "dont bother with poor fit data use what is outlined within scope then begin phase 3".

<domain>
## Phase Boundary

Run a pre-registered validation protocol on the frozen GLI v1.0 and find out what the index can and cannot honestly be said to do. The phase delivers:

- **A pre-registered protocol**, committed as a hashed config file before any result is computed: fixed targets and horizons, lags 0 to 6, the nulls, the test family and its multiple-testing correction, the information set (returns begin after each print's Preliminary date), the in-sample and out-of-sample split (out of sample from 2019), the sub-samples, and the evidence bar for any wording change.
- **Return targets** loaded from the data sources the owner approved (D-01 to D-03), stored with provenance and sidecar hashes in a new, separately guarded root.
- **Results** for every pre-registered cell, all lags 0 to 6, **including every null**, with HAC or block-bootstrap intervals, the out-of-sample results from 2019, sub-samples and a power statement. No "no relationship" claim is made from an underpowered null.
- **`docs/VALIDATION.md`**, the exit-test document, generated from executed notebook results as `docs/PROTOTYPE.md` was, with the **proposed disclaimer wording** held as a single constant (changing it must be one edit). The proposal is for the owner to approve at **G3**.

Then stop at gate **G3** and present the results including the nulls, and the proposed wording. Until G3 approves wording, D12's standing line ("the index has not been shown to forecast returns") applies to every response.

The phase runs on the **frozen methodology** (`methodology/gli-v1.0.toml`, SHA-256 829b5693...) and the frozen history (153 official prints, 2014-01 to 2026-09). It changes no methodology, and touches no store, adapter or server code. There is no `src/gli/` (K36). Its tools (`statsmodels`, `scipy`) live only in the research extra that never enters the image.

</domain>

<decisions>
## Implementation Decisions

### Owner answers (asked in chat, 2026-11-18)
- **D-01 (targets, owner):** the fixed targets are the **Kenneth French Data Library value-weighted market total returns in USD** for **US, Developed, Europe, Japan, Asia Pacific ex Japan and North America**, and **Bitcoin** (Coin Metrics Community daily reference rate aggregated to monthly; FRED's Coinbase series `CBBTCUSD` as a private cross-check only). Shiller's US series was not selected and is out. French returns are Mkt-RF plus RF (both columns must be read). **Reversibility:** costly: the target list is part of the pre-registered, hashed protocol; adding a target later is a new pre-registered amendment, not an edit.
- **D-02 (excluded sources, owner):** the poor-fit sources are out and no work is spent on them: FRED `SP500`, `DJIA`, `NASDAQCOM` (copyrighted, written pre-approval, 10-year history), MSCI (terms bar deriving data or indices), the ECB FM equity-index series (third-party data, history length unknown) and JPX (paid). Phase 1's recorded validation-candidate fixtures stay as evidence only.
- **D-03 (the S&P 500, owner):** no licence-clear S&P 500 source exists. The **French US market return is a stated stand-in** for the US equity target; every table and sentence must say it is a stand-in and not the S&P 500. (Roadmap rule: if no usable target exists, say so at G3; never substitute silently.)
- **D-04 (test family, owner):** the index series tested is the **headline score only** (not the three pillar sub-scores). Predictors: the index level and its 1-, 3- and 6-month changes. Outcomes: forward cumulative returns over **1, 3, 6 and 12 months**. Lags **0 to 6**. Intervals by HAC or block bootstrap. **Reversibility:** costly: pre-registered and hashed.
- **D-05 (evidence bar, owner):** the protocol allows proposing weaker wording than D12's standing line at G3 **only if** a result **survives the pre-registered family-wise correction in-sample and keeps its sign and significance out of sample from 2019**. Anything weaker leaves the standing line as it is. The disclaimer wording is held as one constant, set after G3.

### Owner answers added during planning (asked in chat, 2026-11-18, before the protocol is written)
- **D-16 (primary family, owner):** the **primary (confirmatory) family is the index level at the first admissible return month, against 7 targets x 4 horizons = 28 cells**. The first admissible return month is the first month that starts after the print's Preliminary date (the research finds the 27th of the following month, so month M+2); lag 1 is pre-registered as a companion. The three index changes at lag 0 (84 cells) and lags 1 to 6 of every predictor (672 cells) are **secondary families** with their own correction; a secondary result alone cannot justify weaker wording (D-05 applies to the primary family). **Reversibility:** one-way: the structure is hashed in the protocol; changing it after results exist is a new pre-registered protocol version, not an edit.
- **D-17 (standing sentence, owner):** the standing disclaimer sentence held in the single constant `research/phase2/disclaimer.toml` is **"The index has not been shown to forecast returns."** (D12's line as one sentence). The G3 change is one edit to which sentence is `in_force`.
- **D-18 (data facts verified by the orchestrator, 2026-11-18; these correct the research):** the Bitcoin series is Coin Metrics Community **`PriceUSD`, daily, from 2010-07-18** (the community tier's `ReferenceRateUSD` has only about a week of history). The French files are the seven `ftp/*_3_Factors_CSV.zip` (and `F-F_Research_Data_Factors_CSV.zip` for the US) listed in the research's final section; `Developed_ex_US` is not selected. The four hosts are allowed. Packages `statsmodels==0.15.0` and `scipy==1.18.1` (with five dependencies, `narwhals<2.29`) are approved for the research group.

### Standing rules carried in
- **D-06:** K36 (research code only, no `src/gli`, no `gli.core`), K37 (publisher values; no copyrighted FRED level series as inputs), K29 (comply with each source's free-use terms: credit and notice wording from the recorded terms, and the sources and modifications text), and K67 to K69 (G2 outcome) bind. GLI v1.0 is frozen as is; **a change is a new version** with full recompute and an overlap period.
- **D-07 (band proposal carried, K68 item 3):** the empirical-percentile band proposal stays a **named v1.1 candidate**. This phase does not apply it. The researcher decides whether any pre-registered *secondary* analysis can say how the headline's relationship to returns would differ under it; if it adds to the primary family it must be excluded, and it never changes the frozen run.
- **D-08 (information set):** returns begin **after each print's Preliminary date** (roadmap criterion 2). The researcher defines each print's Preliminary date from the methodology file's calendar and the Phase 2 mode rules, and pre-registers it. No return that was observable before the print's information was available may be used as a "forecast" target.
- **D-09 (publish everything):** all lags 0 to 6 and all nulls are published, including those that show nothing. A null from an underpowered cell is reported as "not determined", with its power statement, never as "no relationship".
- **D-10 (order of work):** the protocol file and its hash are committed **before any relationship statistic is computed** (loading data and descriptive checks of the returns files are allowed, regressions, correlations and tests of the index against returns are not). A test checks the git ancestry order as `test_prereg_order.py` did in Phase 2.
- **D-11 (hosts and licences):** the approved sources need hosts that are not on the environment's allowed list (the French library host, and Coin Metrics' community API host; `fred.stlouisfed.org` for `CBBTCUSD` is allowed). Request them with `update_environment` once the researcher has confirmed the exact URLs (the research note's `api.coinmetrics.io/v4` and the French library page URL are unverified). The French library page showed no terms statement: record the licence as unverified and cite the exact wording seen. Coin Metrics Community is CC BY-NC with attribution: record the credit wording (K29).
- **D-12 (guards):** the Phase 2 guards ban returns, price and equity series in `research/phase1`, `tests/fixtures_history`, `tests/golden` and the inputs (`test_no_returns_data`, `test_guards_phase1.py`). Phase 3 needs a **new, separately guarded root** for return series (for example `tests/fixtures_returns/` with evidence under `research/phase2/evidence/`) and a deliberate, documented change of the guards that keeps every other root closed. The change is made once, in the scaffold plan, and says so in DECISIONS.

### Constraints the planner must honour
- **D-13 (family size):** the owner selected seven targets, four horizons, four predictors and seven lags, which is up to 784 cells. With about 153 monthly prints (about 60 in-sample, about 93 out-of-sample) and overlapping horizons, power per cell is low. The protocol must therefore define a **primary family and secondary families** (for example the headline level and changes against the four French regions and Bitcoin at stated horizons, correction applied per family, hierarchically or by Holm and Benjamini-Hochberg as the research supports), without dropping any owner-selected target from reporting, and must state power per family. The structure is fixed in the hashed protocol before results.
- **D-14 (monthly construction):** monthly returns for Bitcoin from the daily reference rate need a pre-registered rule (month-end to month-end log return). French returns are monthly already. Alignment of each return month to the print's reference month and Preliminary date is pre-registered.
- **D-15 (data freeze):** the returns are current-vintage downloads. Record the download date and the file hashes; French and Coin Metrics files can be revised, so a re-pull is a new freeze.

### Claude's Discretion
- HAC bandwidth, block length and number of bootstrap resamples, the exact correction method per family, and the power calculation (research flag: yes). Choices are made in the research step, recorded with sources, pre-registered and hashed.
- Notebook structure, helper module names (under `research/phase2/`, never `gli`), and how `docs/VALIDATION.md` is generated (reuse the Phase 2 builder pattern).

### Deferred Ideas (not this phase)
- Pillar-level predictors, China or other equity and bond targets, Shiller's long US series, FRED `SP500` and other poor-fit sources, and evaluation of the v1.1 band variant as a primary test: new capabilities or later versions.

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Contract and roadmap
- `BUILD_BRIEF.md` section 8 (phase 2 row) and section 9 (gate G3) and decision D12: what the phase must publish and the standing line.
- `.planning/ROADMAP.md` Phase 3 section: goal, success criteria 1 to 4, notes (research flag, the single disclaimer constant).
- `docs/GLI-design-report.md`: the legacy S&P 500 claim analysis (the paragraph on the S&P 500 and the first-differences correlations) and the phase table row for validation.
- `.planning/REQUIREMENTS.md`, `.planning/PROJECT.md`: Phase 3 maps no requirements; constraints and the evidence rule.

### Frozen artefacts the validation runs on
- `methodology/gli-v1.0.toml` (SHA-256 829b5693...) and its loader `research/phase1/liqio/methodology_file.py`.
- `tests/golden/gli-v1.0/real/expected_monthly.csv` and `research/phase1/results/01_history.json`: the frozen 153-print history (2014-01 to 2026-09) the targets are tested against.
- `docs/PROTOTYPE.md`: what G2 saw, including the working readings and the flash and nowcast status definitions (the Preliminary date).

### Decisions and evidence
- `docs/DECISIONS.md`: K36, K37, K29 and K67 to K69 (the G2 outcome and the open items); K35 and the others still open in K69.
- `docs/SOURCES.md` (Terms of use and the validation-candidates findings) and `tests/fixtures/validation/` (Phase 1 availability-and-licence records for the poor-fit candidates, evidence only).
- `research/notes/datapoint-routes-research.md` section 4: the research the owner supplied on validation data (French library, Shiller, Coin Metrics, FRED mirrors and their licences); documentation-derived, unverified, with a reconciliation at its top.

### Patterns to reuse
- `research/phase1/preregistered.toml`, `research/phase1/tests/test_prereg.py`, `test_prereg_order.py`: the hashed pre-registration and the git-ancestry order test.
- `research/phase1/g2stats.py`: moving-block bootstrap and Pearson helpers, calibration harness.
- `research/phase1/nbrun.py`, `research/phase1/build_prototype_doc.py`, `research/phase1/prototype_template.md`, `research/phase1/tests/test_notebooks_reexecute.py`: executed-notebook, results-JSON and generated-document pattern.
- `research/phase0/recorder.py`, `research/phase1/pull_history.py`: recorder with sidecar SHA-256, request budgets and politeness; `research/phase0/scrub_check.py` and the guard tests (see D-12).

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- Recorder, sidecars, scrub check, evidence roots and request-budget helpers (Phases 1 and 2).
- Moving-block bootstrap, Pearson and surrogate helpers in `g2stats.py`; the notebook runner, results writer and doc builder.
- The frozen monthly history in the real golden tier and its results JSON.

### Established Patterns
- Pre-register first (hashed TOML + ancestry test), then pull, then compute, with every number in a document read from an executed notebook's results file (a template-number guard test bans typed numbers).
- Executors in worktrees; whole-suite gates after each wave; slow suite (about 11 minutes today) before G-stops.

### Integration Points
- A new root for returns and a deliberate guard change (D-12); a research extra gains `statsmodels` and `scipy` (never the image); `config.json` test command may need the new tests.

</code_context>

<specifics>
## Specific Ideas

- Say plainly in every results table that French US is a stand-in for the S&P 500 (D-03).
- The legacy claim's pattern (two series that both drifted upward) is the trap to avoid: use changes and returns, never levels against levels.
- Report power: with about 60 in-sample and about 93 out-of-sample months, state the smallest effect each family could detect.

</specifics>

<deferred>
## Deferred Ideas

See "Deferred Ideas" above.

</deferred>

---

*Phase: 03-validation-brief-phase-2*
*Context gathered: 2026-11-18*
