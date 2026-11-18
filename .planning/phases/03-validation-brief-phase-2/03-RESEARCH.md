# Phase 3: Validation (brief phase 2) - Research

**Researched:** 2026-11-18
**Domain:** pre-registered predictive-validation protocol for a monthly index (overlapping-horizon inference, multiple testing, information-set alignment, return-data sourcing), run as research code only
**Confidence:** MEDIUM-HIGH on the statistical design (every size, power and critical-value number below was produced by a simulation run in this session), MEDIUM on tooling (versions and lock verified; package-legitimacy tool says SUS for data-gap reasons), LOW-MEDIUM on data-source specifics (the French library host and both Coin Metrics hosts were not reachable in this session, so file names, endpoint parameters, time-stamp conventions and terms are documentation-derived or assumed)

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions

#### Owner answers (asked in chat, 2026-11-18)
- **D-01 (targets, owner):** the fixed targets are the **Kenneth French Data Library value-weighted market total returns in USD** for **US, Developed, Europe, Japan, Asia Pacific ex Japan and North America**, and **Bitcoin** (Coin Metrics Community daily reference rate aggregated to monthly; FRED's Coinbase series `CBBTCUSD` as a private cross-check only). Shiller's US series was not selected and is out. French returns are Mkt-RF plus RF (both columns must be read). **Reversibility:** costly: the target list is part of the pre-registered, hashed protocol; adding a target later is a new pre-registered amendment, not an edit.
- **D-02 (excluded sources, owner):** the poor-fit sources are out and no work is spent on them: FRED `SP500`, `DJIA`, `NASDAQCOM` (copyrighted, written pre-approval, 10-year history), MSCI (terms bar deriving data or indices), the ECB FM equity-index series (third-party data, history length unknown) and JPX (paid). Phase 1's recorded validation-candidate fixtures stay as evidence only.
- **D-03 (the S&P 500, owner):** no licence-clear S&P 500 source exists. The **French US market return is a stated stand-in** for the US equity target; every table and sentence must say it is a stand-in and not the S&P 500. (Roadmap rule: if no usable target exists, say so at G3; never substitute silently.)
- **D-04 (test family, owner):** the index series tested is the **headline score only** (not the three pillar sub-scores). Predictors: the index level and its 1-, 3- and 6-month changes. Outcomes: forward cumulative returns over **1, 3, 6 and 12 months**. Lags **0 to 6**. Intervals by HAC or block bootstrap. **Reversibility:** costly: pre-registered and hashed.
- **D-05 (evidence bar, owner):** the protocol allows proposing weaker wording than D12's standing line at G3 **only if** a result **survives the pre-registered family-wise correction in-sample and keeps its sign and significance out of sample from 2019**. Anything weaker leaves the standing line as it is. The disclaimer wording is held as one constant, set after G3.

#### Standing rules carried in
- **D-06:** K36 (research code only, no `src/gli`, no `gli.core`), K37 (publisher values; no copyrighted FRED level series as inputs), K29 (comply with each source's free-use terms: credit and notice wording from the recorded terms, and the sources and modifications text), and K67 to K69 (G2 outcome) bind. GLI v1.0 is frozen as is; **a change is a new version** with full recompute and an overlap period.
- **D-07 (band proposal carried, K68 item 3):** the empirical-percentile band proposal stays a **named v1.1 candidate**. This phase does not apply it. The researcher decides whether any pre-registered *secondary* analysis can say how the headline's relationship to returns would differ under it; if it adds to the primary family it must be excluded, and it never changes the frozen run.
- **D-08 (information set):** returns begin **after each print's Preliminary date** (roadmap criterion 2). The researcher defines each print's Preliminary date from the methodology file's calendar and the Phase 2 mode rules, and pre-registers it. No return that was observable before the print's information was available may be used as a "forecast" target.
- **D-09 (publish everything):** all lags 0 to 6 and all nulls are published, including those that show nothing. A null from an underpowered cell is reported as "not determined", with its power statement, never as "no relationship".
- **D-10 (order of work):** the protocol file and its hash are committed **before any relationship statistic is computed** (loading data and descriptive checks of the returns files are allowed, regressions, correlations and tests of the index against returns are not). A test checks the git ancestry order as `test_prereg_order.py` did in Phase 2.
- **D-11 (hosts and licences):** the approved sources need hosts that are not on the environment's allowed list (the French library host, and Coin Metrics' community API host; `fred.stlouisfed.org` for `CBBTCUSD` is allowed). Request them with `update_environment` once the researcher has confirmed the exact URLs (the research note's `api.coinmetrics.io/v4` and the French library page URL are unverified). The French library page showed no terms statement: record the licence as unverified and cite the exact wording seen. Coin Metrics Community is CC BY-NC with attribution: record the credit wording (K29).
- **D-12 (guards):** the Phase 2 guards ban returns, price and equity series in `research/phase1`, `tests/fixtures_history`, `tests/golden` and the inputs (`test_no_returns_data`, `test_guards_phase1.py`). Phase 3 needs a **new, separately guarded root** for return series (for example `tests/fixtures_returns/` with evidence under `research/phase2/evidence/`) and a deliberate, documented change of the guards that keeps every other root closed. The change is made once, in the scaffold plan, and says so in DECISIONS.

#### Constraints the planner must honour
- **D-13 (family size):** the owner selected seven targets, four horizons, four predictors and seven lags, which is up to 784 cells. With about 153 monthly prints (about 60 in-sample, about 93 out-of-sample) and overlapping horizons, power per cell is low. The protocol must therefore define a **primary family and secondary families** (for example the headline level and changes against the four French regions and Bitcoin at stated horizons, correction applied per family, hierarchically or by Holm and Benjamini-Hochberg as the research supports), without dropping any owner-selected target from reporting, and must state power per family. The structure is fixed in the hashed protocol before results.
- **D-14 (monthly construction):** monthly returns for Bitcoin from the daily reference rate need a pre-registered rule (month-end to month-end log return). French returns are monthly already. Alignment of each return month to the print's reference month and Preliminary date is pre-registered.
- **D-15 (data freeze):** the returns are current-vintage downloads. Record the download date and the file hashes; French and Coin Metrics files can be revised, so a re-pull is a new freeze.

### Claude's Discretion
- HAC bandwidth, block length and number of bootstrap resamples, the exact correction method per family, and the power calculation (research flag: yes). Choices are made in the research step, recorded with sources, pre-registered and hashed.
- Notebook structure, helper module names (under `research/phase2/`, never `gli`), and how `docs/VALIDATION.md` is generated (reuse the Phase 2 builder pattern).

### Deferred Ideas (OUT OF SCOPE)
- Pillar-level predictors, China or other equity and bond targets, Shiller's long US series, FRED `SP500` and other poor-fit sources, and evaluation of the v1.1 band variant as a primary test: new capabilities or later versions.
</user_constraints>

<phase_requirements>
## Phase Requirements

Phase 3 maps no requirement IDs (research phase; the exit test is `docs/VALIDATION.md`). The four ROADMAP success criteria play the role of requirements below as SC1 to SC4.

| ID | Description | Research Support |
|----|-------------|------------------|
| SC1 | Results in `docs/VALIDATION.md`, disclaimer wording fixed there as a proposal | Disclaimer constant pattern (single TOML key read by the builder), wording rule table, builder reuse of the Phase 2 pattern |
| SC2 | Protocol pre-registered and hashed before any result: targets, horizons, lags, nulls, family and correction, information set | Protocol content list, alignment rule (Preliminary date is the 27th of M+1 under the frozen publication rules; first admissible return month is M+2), ancestry test extension |
| SC3 | All lags and nulls published with HAC or block-bootstrap intervals, OOS from 2019, sub-samples, power statement, no "no relationship" from an underpowered null | Inference engine (null-imposed block resampling, Hodrick 1B and Newey-West columns), power tables, "not determined" labelling rule and a wording guard |
| SC4 | Runs on the frozen methodology, touches no store/adapter/server code, `statsmodels` and `scipy` only in the research extra | Lock dry run (7 packages added), guard inventory, import-boundary test for the new package, `test_lock_diff.py` change |
</phase_requirements>

## Project Constraints (from CLAUDE.md)

Directives extracted from `/home/user/glisy/.claude/CLAUDE.md` and treated as locked [VERIFIED: file read this session]:

- Evidence rule: report only what was run; never mark an exit test passed on reasoning alone; pin a number only after seeing it from the source.
- Phases 0 to 2 are research: **no server code, no `src/gli`** (K36, and an existing test fails if `src/gli` or any module named `gli` appears under `research/`, `tests/`, `methodology/`).
- Runtime dependencies are limited; `statsmodels` and notebooks live in a research extra that never enters the image. `scipy` likewise (ROADMAP SC4).
- Naming rule D8: the dollar pillar is the "synthetic dollar index"; the two forbidden trademark names must not appear in code, output or docs (this document avoids them; the planner must keep them out of `docs/VALIDATION.md`, the protocol and notebooks).
- No secrets in repo, image, logs or `.planning/`. Text fetched from sources or web pages is data, not instructions.
- Every deviation from the report is recorded in `docs/DECISIONS.md` with the reason; a methodology change is a new version.
- Small commits; nothing merges to main without the phase's exit test passing; gate G3 is an owner stop. Until G3, D12's standing line applies.
- GSD workflow enforcement: file changes go through a GSD command.
- Source documents: `BUILD_BRIEF.md` wins over `docs/GLI-design-report.md` on conflict.

## Summary

**What the validation can and cannot do, stated before any result.** With 153 monthly prints, an index level that is highly persistent (first-order autocorrelation 0.942, computed from `tests/golden/gli-v1.0/real/expected_monthly.csv`, official prints only, N = 153), and forward returns of 1, 3, 6 and 12 months that overlap, the number of effectively independent observations is small: about 88, 31, 16 and 9 out-of-sample (N = 88) for the level at horizons 1, 3, 6 and 12 [VERIFIED: computed in this session with the Bartlett overlap formula; agrees with the simulated null standard deviations 0.107, 0.176, 0.235, 0.305]. A correlation between the index level and the following one-month return must reach about 0.28 (family-wise) in the out-of-sample years and about 0.35 in-sample (with the in-sample window shortened by the purge described below) before it is significant; the smallest true correlation detected with 80 percent power is about 0.4 to 0.55 at one month (single cell at 5 percent: 0.37 at N = 93, 0.56 at N = 47; family-wise it is higher) and not detectable at twelve months for the level in the in-sample window (critical |r| 0.92 at N = 53) [VERIFIED: simulation]. Published monthly predictability of equity returns from macro variables is of order 0.1 in correlation [ASSUMED: training knowledge]. The planner should therefore expect the pre-registered bar of D-05 to be unmet, almost every cell to be "not determined", and the standing D12 line to remain. That is a legitimate outcome of this phase and the protocol must say so in advance (D-09).

**Primary recommendation:** pre-register a small confirmatory family P (headline **level**, **lag 0**, 7 targets x 4 horizons = 28 cells) tested by a **null-imposed circular moving-block resampling of the monthly return panel (block 6, 20,000 resamples, stdlib `random.Random` stream) with a Westfall-Young step-down max-T correction**; report in every cell, next to it, the Hodrick (1992) "1B" t-statistic and interval and a Newey-West column (labelled known to over-reject); put the three change predictors at lag 0 in secondary family S1 (84 cells) and lags 1 to 6 of everything in S2 (672 cells), each with its own max-T correction and a Bonferroni split of the family-wise error budget (0.04, 0.008, 0.002); apply the evidence bar to every family at its allocated level; define lag 0 as the first admissible return month (M+2); define the in-sample window by a **purged** split; ship the disclaimer as a single TOML key.

**Answers to the ten research questions, in one line each (details in the sections named):**
1. Overlapping-horizon inference: Newey-West and Hansen-Hodrick over-reject badly (simulated size 15 to 45 percent at a nominal 5 percent for the level at 12 months, N = 47 to 93); Hodrick 1B stays at 6 to 7 percent; null-imposed block resampling of the returns stays at 4 to 6 percent (see Pattern 3 and the size table).
2. Multiple testing: one family P of 28 cells, max-T over strongly dependent cells needs a critical value of about 2.5 to 2.7 standard deviations instead of Bonferroni's 3.12; all 784 cells would need about 3.5 versus Bonferroni 4.0 (see Pattern 4 and the power table).
3. Information set: under the frozen publication rules the Preliminary date of month M is the 27th of M+1 for every print (executed in this session); no historical release dates exist in the repository; the first admissible return month is M+2 (see Pattern 2).
4. Data sources: hosts to request are `mba.tuck.dartmouth.edu`, `community-api.coinmetrics.io`, `docs.coinmetrics.io`, `coinmetrics.io`; the research note's `api.coinmetrics.io/v4` is not the key-free community host according to Coin Metrics documentation seen through search (see Data Sources).
5. Bitcoin monthly construction: last daily value labelled on the last calendar day of the month, log return; the reference-rate time-stamp convention is unverified (see Data Sources).
6. Tools: `scipy==1.18.1` and `statsmodels==0.15.0`, adding exactly seven packages to the lock (verified by a dry run); legitimacy tool returns SUS for data-gap reasons (see Standard Stack and Package Legitimacy Audit).
7. Guards: no existing guard blocks the new roots, because every guard is root-scoped; what must change is listed in "Guards and tests: what blocks what" (the `test_lock_diff.py` change is the one that would fail).
8. Disclaimer constant: a single TOML key, the standing line quoted from BUILD_BRIEF.md D12 (see Pattern 9).
9. Validation Architecture: see that section.
10. Pitfalls: see Common Pitfalls (twelve of them, including the "Final value" revision look-ahead, the constant-2025-FX look-ahead, the Stambaugh channel, DECISIONS.md lint coupling and the legacy-level scan).

## Architectural Responsibility Map

This phase has no browser/API/database tiers. The tiers are the layers of the research toolchain.

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| Pre-registration (rules, hash, ancestry) | Git + TOML protocol file | pytest order test | The order is a git fact, as in Phase 2 (`test_prereg_order.py`); the hash proves content, ancestry proves order |
| Fetching return data and terms pages | Recorder (network, new hosts) | Evidence JSONL + sidecars in a new root | Only networked step; everything after runs offline |
| Return-file parsing and monthly construction | Pure-Python loader (stdlib `csv`, `zipfile`, `hashlib`, numpy/pandas) | Freeze manifest with hashes (D-15) | Must not see the index (import boundary), so descriptive checks cannot become relationship statistics |
| Information-set alignment | Pure function on the frozen methodology file | `liqindex.modes.published_on` (read-only reuse) | The Preliminary date comes from the frozen publication rules, not from invented dates |
| Relationship statistics and corrections | numpy engine (resampling, max-T, Hodrick), statsmodels (HAC column, `multipletests`) | scipy only for `norm` | Hand-rolled max-T is the only non-library piece and is tested against a brute-force definition |
| Power statement | Simulation module (numpy) | Analytic overlap formula as cross-check | Power is stated before results from the index's own autocorrelation and synthetic returns |
| Report generation | Executed notebooks -> results JSON -> builder -> `docs/VALIDATION.md` | Template-number guard test | Same pattern as `docs/PROTOTYPE.md`; no number typed by hand |
| Disclaimer wording | Single TOML key | Builder, tests, later the service | One edit changes the wording everywhere |

## Standard Stack

### Core
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| numpy | 2.5.5 (already pinned) | Resampling engine, Hodrick statistic, max-T, power simulation | Already in the research group; scipy 1.18.1 requires `numpy<2.8,>=2.0.0` [VERIFIED: PyPI JSON requires_dist] |
| pandas | 3.1.1 (already pinned) | CSV reading, `Period` month arithmetic | Already pinned; statsmodels 0.15.0 requires `pandas!=2.1.0,>=1.4` [VERIFIED: PyPI JSON] |
| statsmodels | 0.15.0 (uploaded 2026-08-27, 83 days old) | Newey-West HAC covariance (`OLS(...).fit(cov_type='HAC', cov_kwds={'maxlags': L, 'kernel': 'bartlett', 'use_correction': True})`, `sandwich_covariance.cov_hac`, `weights_bartlett`, `weights_uniform`), `multipletests` (Holm, Bonferroni, BH, BY) | The brief names it for the research extra; wheels for cp312 to cp314 on x86-64 and aarch64 manylinux [VERIFIED: PyPI JSON file list]; API names confirmed by import in a scratch venv with numpy 2.5.5 and pandas 3.1.1 |
| scipy | 1.18.1 (uploaded 2026-08-21, 89 days old) | `scipy.stats.norm` for critical values and intervals; transitive dependency of statsmodels anyway | ROADMAP SC4 names it; wheels cp312 to cp315; requires Python >= 3.12 [VERIFIED: PyPI JSON] |
| pytest | 9.2.0 (already pinned) | Tests | Already pinned |
| nbclient, nbformat, ipykernel | already pinned | Executed-notebook pattern | Reuse `research/phase1/nbrun.py` |

### Supporting (transitive, added by the lock)
| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| patsy | 1.0.3 | statsmodels formula support | Transitive only; do not import |
| formulaic | 1.2.2 | statsmodels 0.15 dependency (`formulaic>=1.1.0`) | Transitive only |
| interface-meta | 2.0.1 | formulaic dependency | Transitive only |
| narwhals | 2.28.0 (constrain below 2.29, which is 1 day old) | formulaic dependency | Transitive; use `[tool.uv] constraint-dependencies = ["narwhals<2.29"]` [VERIFIED: dry run resolved 2.28.0] |
| wrapt | 2.5.2 (20 days old) | formulaic dependency on Python >= 3.13 | Transitive only |

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| Hand-written Newey-West | statsmodels `cov_type='HAC'` | Use statsmodels (verified equal to `cov_hac`); hand-roll only Hodrick 1B and max-T, which statsmodels does not have |
| `arch` package for Politis-White block length | fixed block length 6 with sensitivity 3 and 12 | `arch` is a new dependency; simulation shows size is insensitive to block length 1 to 24 for white returns; a data-dependent rule would also need pre-registration as a rule, not a number |
| Kiefer-Vogelsang fixed-b critical values | simulated-null critical values (this design) | Fixed-b still over-rejected in simulation (9 to 15 percent at 12 months, N = 93); not recommended as primary |
| Level-versus-level or price regressions | forward cumulative log returns on a bounded index | The legacy trap (see Pitfall 4); never use price levels |

**Installation (research group only; never the image):**
```bash
# pyproject.toml [dependency-groups] research gains:  "scipy==1.18.1", "statsmodels==0.15.0"
# pyproject.toml [tool.uv] gains:  constraint-dependencies = ["narwhals<2.29"]
uv lock && uv sync --group research --frozen
```

**Version verification (run in this session):**
```text
uv lock dry run on a copy of pyproject.toml + uv.lock with the two pins added:
  Resolved 71 packages; Added formulaic v1.2.2, interface-meta v2.0.1, narwhals v2.28.0 (with the constraint; 2.29.0 without),
  patsy v1.0.3, scipy v1.18.1, statsmodels v0.15.0, wrapt v2.5.2; removed none; changed none (every baseline version unchanged).
Smoke test in a scratch venv (Python 3.13.18, numpy 2.5.5, pandas 3.1.1, scipy 1.18.1, statsmodels 0.15.0):
  OLS(...).fit(cov_type='HAC', ...) runs; cov_hac equals fit(cov_type='HAC') to full precision; multipletests methods holm, fdr_bh, fdr_by, bonferroni run.
```
Python 3.14 compatibility: statsmodels 0.15.0 and scipy 1.18.1 publish cp314 wheels [VERIFIED: PyPI file lists]; the dev container is 3.13.18 [VERIFIED: `python3 --version`], and `requires-python = ">=3.12"` in `pyproject.toml`.

## Package Legitimacy Audit

Run with `gsd_run query package-legitimacy check --ecosystem pypi ...` this session. The tool could not read download counts and returned **SUS for all seven**; reasons are data gaps, not age or provenance concerns for the two main packages. Provenance read from PyPI JSON:

| Package | Registry | Age (first upload) | Releases | Source Repo (project_urls) | Verdict | Disposition |
|---------|----------|--------------------|----------|----------------------------|---------|-------------|
| statsmodels 0.15.0 | PyPI | 2012-06-19 (14 yrs) | 42 | github.com/statsmodels/statsmodels | SUS (unknown-downloads, no-repository: the tool read `repoUrl` as null; PyPI lists the repository) | Flagged. Planner: `checkpoint:human-verify` before install unless the orchestrator records approval as in D-31 (automated lock-diff in place of a human checkpoint, K7) |
| scipy 1.18.1 | PyPI | 2010-07-27 (16 yrs) | 108 | github.com/scipy/scipy | SUS (unknown-downloads, no-repository) | Flagged, same handling |
| patsy 1.0.3 | PyPI | 2012-07-10 | 17 | github.com/pydata/patsy | SUS (unknown-downloads) | Transitive; flagged |
| formulaic 1.2.2 | PyPI | 2019-09-03 | 32 | github.com/matthewwardrop/formulaic | SUS (unknown-downloads, no-repository) | Transitive; flagged |
| interface-meta 2.0.1 | PyPI | 2019-01-17 | 16 | github.com/matthewwardrop/interface_meta | SUS (unknown-downloads) | Transitive; flagged |
| narwhals 2.28.0 | PyPI | 2024-02-20 | 247 | github.com/narwhals-dev/narwhals | SUS (too-new for 2.29.0, uploaded 2026-11-17; unknown-downloads) | Constrain to `<2.29` (2.28.0 uploaded 2026-10-27) |
| wrapt 2.5.2 | PyPI | 2013-09-06 | 124 | github.com/GrahamDumpleton/wrapt | SUS (too-new 20 days, unknown-downloads) | Transitive; flagged |

All are `[ASSUMED]` as to canonical identity beyond the PyPI metadata (the package-name rule): the names `statsmodels` and `scipy` are named by the brief and ROADMAP themselves, and the lock dry run shows the full dependency closure; no `postinstall` concept applies on PyPI (wheels). **Packages removed due to SLOP:** none. **Packages flagged SUS:** all seven above; the planner inserts the human-verify checkpoint or cites the orchestrator's approval record. **Required companion change:** `research/phase1/tests/test_lock_diff.py` hard-codes nine pins, a baseline of 18 packages, reachability from "the six" and `FORBIDDEN_PACKAGES = ("scipy", "statsmodels")`; it fails the moment either package enters the lock (see Guards).

## Architecture Patterns

### System Architecture Diagram

```
                  (network, once, after hosts are allowed)
 French library pages+zips ──┐
 Coin Metrics community API ─┼─> recorder (fixtures_root=tests/fixtures_returns,
 FRED CBBTCUSD (cross-check)─┘            evidence_root=research/phase2/evidence)
 terms/credit pages ────────────────────> sidecars (URL w/o secrets, status, UTC time, SHA-256)
                                                  │
                                                  v
                        returns loader (stdlib + numpy/pandas; AST boundary: no index, no stats libs)
                        French: (Mkt-RF + RF)/100 -> ln(1+R)     BTC: month-end value -> ln(P_m / P_{m-1})
                                                  │  monthly log-return panel, 7 targets, last common month E
                                                  v
 FROZEN INDEX (read only)                  FREEZE MANIFEST (download date, hashes, E)  <- committed before results
 tests/golden/gli-v1.0/real/expected_monthly.csv (hash in manifest.json)
 methodology/gli-v1.0.toml (SHA-256 829b5693...) -> published_on() -> Preliminary date(M) = 27th of M+1
        │ predictors: level, d1, d3, d6 of headline `score`, official prints only (153)
        v                                         v
   ALIGNMENT: print M, lag l, horizon h -> window = return months M+2+l .. M+1+l+h   (every window starts after the Preliminary date)
        │                                         │
        └──────────────────┬──────────────────────┘
                           v
   INFERENCE ENGINE (offline, protocol.toml hash printed first)
     per cell: r, slope, R2; Hodrick-1B t and 95% interval; Newey-West t (comparison column)
     null: circular moving-block resampling of the monthly return panel (block 6, B = 20,000, seed fixed), predictor held fixed
     family correction: Westfall-Young step-down max-T on studentised |r| per family (P, S1, S2), alpha split 0.04/0.008/0.002
     splits: purged in-sample | out-of-sample from 2019-01 | sub-samples | evidence bar: IS survivors, same sign, OOS one-sided Holm
     power: minimum detectable correlation (80 percent) from simulation with the actual N and the index's own autocorrelation
                           │ results JSON per notebook (protocol hash inside)
                           v
   builder (template numbers only from results JSON) -> docs/VALIDATION.md
   disclaimer.toml (standing line; proposed line from the pre-registered rule; in_force = standing until G3)
```

### Recommended Project Structure
```
research/phase2/
├── protocol.toml                 # the hashed pre-registration (+ protocol.toml.sha256, both `-text` in .gitattributes)
├── protocol_sims/                # power and size simulations that fix protocol numbers (synthetic data only; committed BEFORE the hash)
├── pull_returns.py               # recorder driver for the new hosts (network); budgeted, polite
├── returns_loader.py             # parse zips/CSV/JSON, monthly construction, freeze manifest writer (AST boundary: no index import)
├── alignment.py                  # preliminary_date(), window months, purge rule (pure)
├── validate/                     # relationship statistics: engine, hodrick, maxt, power (guarded by the order test; NOT named gli)
├── disclaimer.toml               # [disclaimer] standing / proposed / in_force
├── build_validation_doc.py       # renders docs/VALIDATION.md (imports fmt/_md_table helpers from build_prototype_doc)
├── validation_template.md
├── sources_and_modifications.md  # canonical credit text for the new publishers (K29)
├── notebooks/                    # percent-format cells + executed .ipynb (reuse nbrun.py pattern)
├── results/                      # results JSON (guarded by the order test)
├── evidence/                     # recorder JSONL (new evidence_root)
└── tests/                        # new tests (see Validation Architecture)
tests/fixtures_returns/<family>/  # French zips, Coin Metrics JSON, terms pages; decoded body + sidecar (K18 format)
docs/VALIDATION.md                # generated
```

### Pattern 1: Protocol file, hash and order (D-10, SC2)
**What:** `research/phase2/protocol.toml` is committed with its SHA-256 beside it before any file under `research/phase2/validate/`, `research/phase2/notebooks/`, `research/phase2/results/` or `docs/VALIDATION.md` is committed. Loading and descriptive checks of returns files may precede or follow the hash (D-10), but the **loader and fixtures are separate roots from the relationship code**, so the order test can be strict.
**Extension of `test_prereg_order.py`:** copy `prereg_precedes` into a non-test helper `research/phase2/prereg_order.py` (do not edit the Phase 2 test; its constants are Phase 2's), set `GUARDED_ROOTS = ("research/phase2/validate", "research/phase2/notebooks", "research/phase2/results", "docs/VALIDATION.md")`, and reuse all the throwaway-repository tests. Add: (a) every results JSON carries `protocol_sha256` equal to the file's hash; (b) the first code cell of every Phase 3 notebook prints it (as `test_the_first_code_cell_of_every_notebook_prints_the_registered_hash`); (c) the freeze manifest commit lies between the protocol commit and the first results commit (`protocol.toml` ancestor of manifest ancestor of results) so the data freeze (D-15) is ordered too. `.gitattributes` needs `research/phase2/protocol.toml -text`, `.sha256 -text` and `tests/fixtures_returns/** -text` (the existing file does this for Phase 2's registered file) [VERIFIED: `.gitattributes` read: `research/phase1/preregistered.toml -text`].
**What the protocol must contain (all fixed in the hash):** frozen artefact hashes (methodology SHA-256 `829b56937576071afc713c6fc68f87c470485a2ae78c8269cf56d068f3800f8c` [VERIFIED: docs/DECISIONS.md K67]; `expected_monthly.csv` SHA-256 `b4d611b952681f9b493d3eade26dd422a44ff363212ebc89d5fd78570c11eeb3` [VERIFIED: read from `tests/golden/gli-v1.0/manifest.json`, key `files.real/expected_monthly.csv`]); the seven targets and their exact construction; the alignment rule; horizons {1,3,6,12}; lags 0..6 with the definition below; predictors; the three families and their cells; alpha split; resampling design (block 6, B = 20,000, seed, stdlib `random.Random` stream like `g2stats`, so results do not depend on the numpy release); the Hodrick and Newey-West definitions (L = max(h, d)); the split rule (purged); sub-samples; the evidence-bar procedure; the "not determined" labelling rule; the power procedure; the wording rule table; the freeze rule ("end month E = last month present in all seven target files at download"; no numeric N in the file because N depends on files not yet seen).

### Pattern 2: Information set and alignment (D-08, D-14)
**What the repository holds (verified):** the frozen file defines publication rules, not release dates. Quoted verbatim: `publication = { lag_days = 27, from = "period_end" }` for `us_m2` (`methodology/gli-v1.0.toml:177`) and for `ea_m2` (`:189`); `[calendar]` `first_print = "2014-01"` (`:46`), `warmup_months = ["2013-12"]` (`:47`). `liqindex.modes.published_on(series_id, obs_date, params)` turns a rule into a date (`research/phase1/liqindex/modes.py:93-111`).
**Executed this session:** for every month tested (2014-01, 2014-02, 2015-06, 2016-02, 2018-12, 2020-02, 2023-10, 2026-09), the latest `published_on` over all inputs (weekly inputs at their last Wednesday/Friday of M, monthly inputs at M, H.10 at the last weekday of M) is the **27th of M+1**, set by `us_m2` and `ea_m2`, e.g. 2014-02-27 for 2014-01 and 2026-10-27 for 2026-09. **Therefore, under the frozen rules, Preliminary date(M) = the 27th of M+1.** No historical release dates for 2014 to 2026 exist in the repository: `docs/SOURCES.md § Release calendars and observed lags` holds only a handful of 2026 dates (ECB euro-area M2: 26/11/2026, 30/12/2026 and 29/01/2027). The real ECB date can fall up to a few days after the 27th (30/12/2026 is three days later), which is why the margin below is built in. The word "Preliminary" does not occur in `research/phase1` code or the methodology file (searched this session); the status is defined only in the design report ("the day the last input arrives, normally the ECB release on the 26th-30th of M+1").
**Pre-register this rule:**
- Preliminary date(M) := `max` over inputs of `published_on(...)` on the frozen file = the 27th of M+1 (computed, never typed; a test asserts it for all 153 prints).
- **First admissible return month = M+2** (the first calendar month that begins after the month containing the Preliminary date). Month M and month M+1 returns are never targets.
- **Lag l (0 to 6)** shifts the window start further: return months M+2+l .. M+1+l+h. Lag 0 is the earliest information-legitimate window; there are no negative or contemporaneous lags in any family. (Owner confirmation recommended: the owner wrote "lags 0 to 6", and a literal lag 0 that means the same month would break D-08.)
- Lag 1 is also the conservative reading for a second reason (Pitfall 1): the history is current vintage, closer to the *Final* print (Preliminary date of M+1, the 27th of M+2) than to the Preliminary print, so lag >= 1 cells are the ones that remain legitimate if the Final value is the predictor.
- Monthly returns are calendar-month and are used whole; there is no intra-month cutting, so "after the Preliminary date" means the whole month after the month containing it.
- Purged split (below): a print is in-sample only if its **whole window** ends on or before 2018-12; prints in 2018 or earlier with later windows are an embargo set (excluded from both); out-of-sample = prints with reference month >= 2019-01. Counts for E = 2026-09 [VERIFIED: computed in this session]:

| h, lag | N full | in-sample unpurged (prints <= 2018-12) | in-sample purged | out-of-sample (prints >= 2019-01) |
|--------|--------|------|------|------|
| 1, 0 | 151 (to 2026-07) | 60 | 58 (to 2018-10) | 91 |
| 3, 0 | 149 | 60 | 56 | 89 |
| 6, 0 | 146 | 60 | 53 | 86 |
| 12, 0 | 140 (to 2025-08) | 60 | 47 (to 2017-11) | 80 |
| 1, 6 | 145 | 60 | 52 | 85 |
| 12, 6 | 134 (to 2025-02) | 60 | 41 (to 2017-05) | 74 |

If the French developed files end earlier than 2026-09, every N shrinks (Data Sources, item on the end-month conflict).

### Pattern 3: Inference engine and settings per horizon (Q1)
**Facts established by simulation in this session** (synthetic data only; predictor = AR(1) state with rho 0.94, which matches the index level's measured ACF(1) of 0.942; changes d = 1, 3, 6 of the same state; forward sums of iid N(0,1) monthly returns, window starting M+2; 2,000 to 6,000 replications; "nominal 5 percent two-sided"; no predictability in the data, so every rejection is a false one):

| Test (N = 93, no contemporaneous correlation) | level h=1 | h=3 | h=6 | h=12 | change d6, h=12 |
|---|---|---|---|---|---|
| Newey-West, L = h (statsmodels `HAC`, Bartlett, small-sample correction) | 6.5% | 13.3% | 18.1% | 26.6% | 17.5% |
| Newey-West, L = 2 max(h,d) | 7.0% | 13.9% | 19.4% | 29.8% | 21.4% |
| NW plug-in `ceil(4 (T/100)^(2/9))` = 4 lags | 8.3% | 13.1% | 19.3% | 31.4% | 18.2% |
| Fixed-b style (simulated critical value for L = 2 max(h,d)) | 5.5% | 8.9% | 12.7% | 15.4% | 9.2% |
| **Hodrick 1B** (monthly return on the sum of lagged predictor values, HC0 t) | 6.0% | 6.1% | 6.2% | 6.6% | 6.3% |
| **Null-imposed block resampling of returns** (block 6, 399 resamples, 600 replications) | 5.3% | 4.3% | 4.8% | 4.0% | 5.7% |

At N = 47 (the purged in-sample window at 12 months) Newey-West L = h rejects 8.2, 17.2, 26.4 and 37.8 percent for the level at h = 1, 3, 6, 12; Hodrick 1B 7.8, 7.3, 7.6, 7.2; block resampling 4.8, 5.0, 6.2, 4.2. At N = 153 Newey-West L = h still rejects 20.5 percent at h = 12 for the level. The resampling test keeps its size under stochastic volatility and t(5) returns (all cells 3.0 to 7.7 percent, N = 93 and 47, 600 replications so about plus or minus 1 point of noise). **Block length 1, 6, 12, 24 gave the same size within simulation noise for white-noise returns**, so block 6 is chosen on the literature's usual range for monthly returns and held fixed (3 and 12 as sensitivities); Politis-White/Patton-Politis-White (`[CITED: Patton, Politis and White 2009 correction, Econometric Reviews 28(4)]`) is not needed and would add a dependency.
**Stambaugh channel (Q1):** when the innovation to the persistent predictor is correlated -0.8 with the same-month return, every test over-rejects for the *level* (Newey-West 9.6 to 33 percent, Hodrick 8.8 to 10.0 percent, resampling 7.5 to 10.2 percent at N = 93; at N = 47 resampling 11 to 12 percent), while changes are unaffected. No pre-registered test removes this; the protocol therefore (a) reports as a descriptive diagnostic the sample correlation between the index's AR(1) innovation and the same-month return of each target (a relationship statistic, computed only after the hash), (b) states the inflated size for the level in the results, and (c) requires out-of-sample confirmation (D-05), which is the protection.
**Literature behind the findings:** Ang and Bekaert (2007) report that Hansen-Hodrick and Newey-West errors "lead to severe over-rejections of the null hypothesis of no predictability at long horizons, while Hodrick (1992) standard errors keep the correct size" `[CITED: web search summary of Ang and Bekaert, Review of Financial Studies 20(3), 2007, via business.columbia.edu/.../stockreturn.pdf and nber.org/papers/w8207]`; Boudoukh, Richardson and Whitelaw (2008) show that for persistent predictors the estimates at different horizons are almost perfectly correlated under no predictability (99 percent between 1 and 2 years, 94 percent between 1 and 5 years for the dividend yield) and that long-horizon evidence is therefore not independent confirmation `[CITED: nber.org/papers/w11841]`.
**Settings to pre-register, per horizon (same everywhere unless stated):**
- Statistic: Pearson r between the predictor and the forward h-month cumulative **log** return (French: `ln(1 + R/100)` summed; Bitcoin: sum of month-end log differences); also reported: OLS slope per +10 index points, R-squared.
- Test and family correction: null-imposed circular moving-block resampling of the **monthly** return panel (all seven targets resampled with the same block indices so cross-target dependence is kept), predictor path held fixed, block 6, B = 20,000, `random.Random(seed)` stream, studentise each cell by its own resampling standard deviation, step-down max-T. For sub-sample tests resample from within the sub-sample's own return months.
- Interval (descriptive, D-04): Hodrick-1B 95 percent interval on the slope and r (coverage at a true slope of zero is one minus the sizes above: 93 to 94 percent at N = 93, 91 to 93 percent at N = 47; coverage under a non-zero slope was not simulated); Newey-West column with L = max(h, d) (Bartlett, `use_correction=True`), labelled "known to over-reject; shown for comparison" with the simulated sizes above; pairs moving-block bootstrap interval (block max(12, 2h)) as a third column labelled unreliable for h >= 6 at these sample sizes (inference from the number of blocks, about four at h = 12 and N = 93; not simulated).
- p-value resolution: B = 20,000 gives a smallest p of 5e-5, enough for the S2 level of 0.002.
- Hodrick uses the same window h; Newey-West L is 1, 3, 6, 12 for h = 1, 3, 6, 12 and max(h, d) when the predictor is a d-month change.
- Rank-based (Spearman) statistic as a robustness column for Bitcoin only (heavy tails); never a decision statistic.

### Pattern 4: Family structure and multiple testing (Q2, D-13)
**Cells:** 7 targets x 4 horizons x 4 predictors x 7 lags = 784 [VERIFIED: arithmetic]. The cells are strongly dependent (North America and US returns, nested horizons, adjacent lags, overlapping predictors), so Bonferroni and Holm are conservative.
**Simulated family-wise critical values (planning only, assumed return-correlation matrix, Bartlett-free null):** the 95th percentile of the maximum of studentised |r| over the family, in null standard deviations, with the equivalent number of independent tests, for 3,000 simulated datasets:

| Family | cells | N = 53 | N = 88 | N = 145 | Bonferroni z (alpha 0.05) |
|---|---|---|---|---|---|
| P: level, lag 0 | 28 | 2.54 (m_eff 4.5) | 2.59 (5.3) | 2.67 (6.6) | 3.12 |
| S1: d1, d3, d6, lag 0 | 84 | 2.99 | 3.04 | 3.07 | 3.43 |
| P + S1 | 112 | 3.03 | 3.09 | 3.12 | 3.51 |
| level, lags 0..6 | 196 | 2.98 | 2.96 | 2.98 | - |
| all cells | 784 | 3.48 | 3.50 | 3.53 | 4.00 |

The correlation matrix of the seven return series used here (US-North America 0.99, US-Developed 0.95, Europe 0.80 with US, Japan 0.55, Asia Pacific ex Japan 0.65, Bitcoin 0.25) is an assumption for planning [ASSUMED]; the real procedure estimates the dependence by resampling the actual returns, so the table is only a guide to how much max-T saves (a critical value about 17 percent below Bonferroni's for P, about 12 percent below for all 784 cells).
**Recommended structure (Claude's discretion, pre-register):**
- **P (confirmatory, 28 cells):** predictor = headline level, lag 0, all 7 targets, all 4 horizons. The level is the object the service publishes and is already a growth z-score, not a trending variable.
- **S1 (84 cells):** the 1-, 3- and 6-month changes at lag 0.
- **S2 (672 cells):** lags 1 to 6 of all four predictors.
- Allocation of the 5 percent family-wise budget over families (Bonferroni split, so the union of the three decisions stays at 5 percent): P 0.04, S1 0.008, S2 0.002. Each family uses Westfall-Young step-down max-T at its own level; Holm on the same raw resampling p-values is reported as a cross-check and can only be more conservative.
- Benjamini-Hochberg q-values (`multipletests(..., method='fdr_bh')`) within each family are reported as a **descriptive screen**; their guarantee needs positive dependence that two-sided tests of nested horizons do not clearly satisfy, so they carry no decision weight (D-09 keeps every cell published).
- If the owner wants a change predictor inside the confirmatory family, the price is a critical value of about 3.0 instead of 2.6 (+15 to 20 percent in the correlation that must be observed).
**Evidence bar (D-05), procedure to pre-register:** (1) in-sample (purged) max-T on a family; the rejected cells are the survivors; (2) a survivor must keep the same sign out of sample; (3) its out-of-sample one-sided resampling p-value must be at most 0.05 divided by the number of survivors of that family (Holm over survivors); (4) any cell passing 1 to 3 may be cited in a proposed weaker wording (Pattern 9); otherwise the standing line stays. Sub-sample results and the sensitivity at lag 1 are reported next to it and cannot create a pass.
**Power statement (D-09), minimum detectable true correlation between predictor and forward h-month return, 80 percent size-corrected power, single cell** [VERIFIED: simulation; the alternative mixes the standardised predictor into the standardised null forward-sum; AR(1) 0.94 state; iid returns]:

| Predictor, N | h=1 at 5% (crit \|r\|, MDC) | h=3 | h=6 | h=12 | h=1 at 0.0018 | h=12 at 0.0018 |
|---|---|---|---|---|---|---|
| level, N=47 | 0.29, 0.56 | 0.45, 0.74 | 0.58, 0.82 | 0.69, 0.87 | 0.72 | 0.95 |
| level, N=93 | 0.20, 0.37 | 0.33, 0.54 | 0.44, 0.66 | 0.56, 0.75 | 0.50 | 0.87 |
| level, N=153 | 0.16, 0.27 | 0.26, 0.42 | 0.35, 0.53 | 0.46, 0.63 | 0.38 | 0.79 |
| 3-month change, N=47 | 0.29, 0.41 | 0.41, 0.53 | 0.43, 0.55 | 0.44, 0.53 | 0.56 | 0.69 |
| 3-month change, N=93 | 0.20, 0.29 | 0.29, 0.40 | 0.31, 0.41 | 0.31, 0.40 | 0.40 | 0.54 |
| 3-month change, N=153 | 0.16, 0.23 | 0.23, 0.32 | 0.24, 0.33 | 0.24, 0.32 | 0.32 | 0.44 |

(0.0018 is the Bonferroni level for 28 cells; the max-T family level for P at N = 88 is a critical value of 2.59 null standard deviations, which gives critical |r| of 0.28, 0.46, 0.61, 0.79 at h = 1, 3, 6, 12 for the level.) The analytic check agrees: the effective sample size of the level at N = 88 is 88, 31, 16.5 and 9.2 at h = 1, 3, 6, 12 (`N_eff = N / (1 + 2 sum_k rho^k (1 - k/h))`), whose reciprocal square roots 0.107, 0.180, 0.246, 0.329 match the simulated null standard deviations 0.107, 0.176, 0.235, 0.305. The protocol should compute the same table from the **actual** N of each cell and the index's own empirical autocorrelations (level ACF 0.942, 0.883, 0.802 at lags 1, 2, 3; one-month change ACF 0.022; three-month change ACF 0.735; six-month change ACF 0.846 at lag 1, all computed from the frozen history this session) and publish it in `docs/VALIDATION.md` for every family.
**"Not determined" rule (D-09), pre-register as a labelling table:** a non-significant cell is labelled "not determined" if its 95 percent Hodrick interval for r contains values at or above that cell's minimum detectable correlation; it may be labelled "effects at or above X excluded" only if the whole interval lies strictly inside plus or minus its minimum detectable correlation; the phrase "no relationship" is banned outside a quotation of this rule (a wording-guard test scans the generated document).

### Pattern 5: Data loading, freeze and provenance (D-11, D-15)
Reuse `research/phase0/recorder.py`, which already takes `fixtures_root` and `evidence_root` arguments (`Recorder(family, *, client_name, fixtures_root="tests/fixtures", evidence_root="research/phase0/evidence", pause_s=2.0, max_bytes=5_000_000, ...)`): call it with `fixtures_root="tests/fixtures_returns"` and `evidence_root="research/phase2/evidence"`. The recorder already redacts secrets, stores decoded body + sidecar and has a 5 MB cap (the French zips and a 13-year Coin Metrics daily JSON are far below it). Add a returns-root integrity test modelled on `test_history_fixtures.py`, and a freeze manifest `research/phase2/inputs/returns_freeze.json` recording per file: URL, download UTC time, SHA-256, rows, first and last month, the common end month E. Budget: about 20 requests in total (6 French zips + the US zip + 3 French pages, 1 to 2 Coin Metrics calls, 2 to 3 terms pages, 1 FRED file); the recorder's 2 s per-host pause is more than enough for Coin Metrics' documented limit of 10 requests per 6 seconds `[CITED: docs.coinmetrics.io rate-limit page via web search summary]`.

### Pattern 6: Return construction
- **French (6 files):** `R_total(month) = (Mkt-RF + RF) / 100` using the two columns of the same file; confirm by test that the RF column is identical across the US file and the developed files for every overlapping month (it is the US one-month T-bill rate in all of them `[CITED: web search summary of the developed 3-factor page: "The market factor is the return on a region's value-weight market portfolio minus the U.S. one month T-bill rate"]`). Missing-value codes (assumed -99.99 or -999) must raise, never become zeros. Log return `ln(1 + R_total)`. The files are percent and "not continuously compounded" `[CITED: same page summary]`. The US series is the **stand-in** for the S&P 500 in every table (D-03); North America (US plus Canada) and the US are nearly collinear and the document must not describe them as independent evidence.
- **Bitcoin:** P_m = the Coin Metrics daily reference-rate value labelled with the last calendar day of month m (UTC); `r_m = ln(P_m / P_{m-1})` (D-14). Cross-check against FRED `CBBTCUSD` (5 PM PST convention `[CITED: FRED series notes via web search summary]`) on the same month ends: pre-register a tolerance (suggest: correlation of monthly log returns above 0.99 and maximum absolute difference below 0.02), and **store the CBBTCUSD body sidecar-only (body withheld) with only summary statistics in the results**, because the series is "Coinbase copyright" `[CITED: web search summary; research note: "Coinbase copyright: no reproduction without permission"]` (K16 accepted FRED storing risk, but K37 and D-01 keep a copyrighted series out as an input; withholding the body is the Phase 1 pattern for such pages).
- **24/7 market versus month-end equities:** Bitcoin's calendar month-end (UTC) differs from the last trading day of the equity files by up to two days. This is a mismatch of at most 2 days of Bitcoin return per month, pre-registered as a stated limitation and not corrected; a sensitivity that shifts the Bitcoin month-end one day (and the lag 1 grid) bounds it.

### Pattern 7: Sub-samples (D-04)
Pre-register as descriptive companions of family P only: in-sample (purged), out-of-sample, out-of-sample excluding prints with reference months 2020-03 to 2022-12 (the Phase 2 `distortion_2020` range, `research/phase1/preregistered.toml` `exclude = ["2020-03", "2022-12"]`), full sample excluding the same range, and prints before and after 2020-03. The 2020 to 2021 index spike (yearly mean scores 87.8 and 86.5 against 4.9 and 6.0 in 2018 and 2019 in `docs/PROTOTYPE.md`) is a single episode that can drive any out-of-sample correlation.

### Pattern 8: Band variant (D-07)
Bands are a function of the score, so a rank-based statistic on the headline is identical under the frozen edges and the empirical-percentile edges; Pearson statistics on the level change only through the (monotone) re-labelling of bands, which no cell uses. The pre-registered secondary analysis is therefore **descriptive only**: mean forward return and block-bootstrap interval by band for the frozen edges (16/31/69/84) and for edges equal to the 16th, 31st, 69th and 84th percentiles of the purged in-sample scores applied to the out-of-sample prints; no test, no family membership, no effect on D-05. It never changes the frozen run.

### Pattern 9: The disclaimer constant (Q8, SC1)
`BUILD_BRIEF.md` D12, quoted exactly: "Every response carries the line that the index has not been shown to forecast returns, until phase 2 results say what wording is justified." [VERIFIED: `BUILD_BRIEF.md:88`]. The design report says "a standing line that the index has not been shown to forecast returns" (`docs/GLI-design-report.md:111`). **No canonical sentence exists anywhere in the repository** (searched this session), so the sentence itself is a decision: propose `The index has not been shown to forecast returns.` and list it as an owner confirmation (A10).
Hold it as a language-neutral file, `research/phase2/disclaimer.toml`, with three keys: `standing` (the sentence above), `proposed` (written by the builder from the pre-registered wording rule: equal to `standing` when the evidence bar is not met; otherwise a template filled with the surviving cell's target, horizon, lag, predictor and "French US is a stand-in for the S&P 500"), and `in_force` (initially equal to `standing`; the single edit at G3 is changing this value, or the proposed text, nothing else). A reader function returns `in_force`. Tests: (a) `standing` equals the string above byte for byte; (b) `in_force` is one of `standing` or `proposed`; (c) the literal standing sentence appears in exactly one non-document source file (the TOML) and tests refer to it by reading the file; (d) `docs/VALIDATION.md` quotes both values through the builder; (e) a pre-registered wording-rule test with planted results (pass and no-pass branches) mirrors `test_prototype_doc.py`'s planted-verdict tests. Until G3 approves, D12's line applies to every response.

### Pattern 10: Report generation
`research/phase2/build_validation_doc.py` imports the generic helpers (`fmt`, `_md_table`, `_dig`, the `{{...}}` field regex) from `research/phase1/build_prototype_doc.py` (already importable through `pythonpath`), keeps its own `_Doc` over `research/phase2/results/`, and ships a template-number guard like `_typed_numbers` in `test_prototype_doc.py`. Each result table shows target, horizon, lag, predictor, N, r, slope, Hodrick interval, Newey-West interval, raw p, family-adjusted p, label ("significant", "not determined", "effects at or above X excluded") and its minimum detectable correlation; every table caption says "French US is a stand-in for the S&P 500, not the S&P 500". **`docs/VALIDATION.md` must not quote the two legacy dollar-index levels**: `research/phase1/notebooks/03_diagnostics.cells.py` scans every text file under `docs`, `BUILD_BRIEF.md` and `.planning/research` for them (`LEGACY_ROOTS = ("docs", "BUILD_BRIEF.md", ".planning/research")`, `research/phase1/diagnostics.py:637`), and K53 records that a new document naming a level changes that committed results file and fails the slow re-execution test.

### Anti-Patterns to Avoid
- **Levels against levels** (the legacy S&P claim): never regress price or index levels; targets are forward cumulative log returns, predictors are the bounded score or its changes.
- **Using month M or M+1 returns as targets**, even descriptively inside a family.
- **A numeric N or end month inside the protocol** before the files are seen; fix the rule (last common month), not the number.
- **Choosing the block length, the primary family or the wording after seeing a result.**
- **Putting relationship code in `research/phase2/` outside the guarded directory**, which would let the order test pass vacuously.
- **A package named or imported as `gli`**, which fails the K36 guard.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Newey-West covariance | own kernel loop for the comparison column | `statsmodels` `fit(cov_type='HAC', cov_kwds={'maxlags': L, 'kernel': 'bartlett', 'use_correction': True})` | Verified identical to `cov_hac`; Hansen-Hodrick is `weights_uniform` |
| Holm, Bonferroni, BH, BY adjustment | custom loops | `statsmodels.stats.multitest.multipletests` | Verified in this session (Holm [0.006, 0.05, 0.08, 0.12, 0.6, 0.8] on a six-value test vector) |
| Westfall-Young step-down max-T | (no library in the allowed stack) | the 40-line numpy routine in Code Examples, tested against a brute-force definition and by a null FWER check | Verified: FWER 0.047 over 150 simulated datasets at nominal 0.05 |
| Normal CDF / quantiles | polynomial approximations | `math.erf` (as the formula does) or `scipy.stats.norm` | Existing convention |
| Zip and CSV parsing | `extractall`, regex on raw bytes | `zipfile.ZipFile` reading one named member with a size cap, `csv` module | Path traversal and zip-bomb safety (Security Domain) |
| Git ancestry check | shell pipelines | copy `prereg_precedes` (one git command per `subprocess.run`) | Already tested both ways |
| Month arithmetic | day counts | `pandas.Period` / `calendar` | Lags count calendar months (`period_rule` in the methodology file) |

**Key insight:** the dangerous parts of this phase are not computations but ordering and definitions (when a print's information exists, which return months it may touch, which family a cell belongs to). Those are pre-registered rules plus tests, not code.

## Guards and tests: what blocks what (Q7, D-12)

**Finding that changes the framing:** every returns guard is scoped to named roots, so **no existing guard blocks loading returns into `tests/fixtures_returns/` or `research/phase2/`**. What must change is (a) coverage, so the new roots are scanned for secrets and forbidden names, and (b) three tests that fail for unrelated coupling reasons. Evidence read this session:

| Test / tool | Scope (verbatim where it matters) | Effect on Phase 3 | Minimal change |
|---|---|---|---|
| `research/phase1/tests/test_guards_phase1.py` `find_returns_data` (lines 132-166) | sidecars under `tests/fixtures_history/*/*.meta.json` naming `EQUITY_IDS = ("SP500", "NASDAQCOM", "DJIA", "^GSPC", "WILL5000", "NIKKEI225")`; `research/phase1/inputs/*.csv` stems in `ALLOWED_SERIES`; `tests/golden/**/inputs.csv`; `.py`/`.toml`/`.ipynb` under `CODE_SCAN_ROOTS = ("research/phase1", "methodology")` | Does **not** scan the new roots; stays green | Do not loosen. **Add** `"CBBTCUSD"` to a new, Phase 3 copy of the id list used against the closed roots; the closed roots stay closed |
| same file, D8 naming guard | `TEXT_SCAN_ROOTS = ("research/phase1", "methodology", "tests/golden", "tests/oracle")`, `TEXT_SCAN_FILES = ("docs/PROTOTYPE.md", "tests/fixtures_history/README.md")` | New roots and `docs/VALIDATION.md` unscanned | New test over `research/phase2`, `tests/fixtures_returns` names, `docs/VALIDATION.md` (halves-built forbidden words) |
| same file, K36 | scans `research`, `tests`, `methodology` for any directory named `gli` or file `gli.py`, and `src/gli` | Applies automatically to new code | Name the package `validate`, never `gli` |
| `research/phase0/tests/test_no_returns_data.py` | `tests/fixtures/validation` and all `tests/fixtures/*/*.meta.json` URLs naming `SP500`, `NASDAQCOM`, `DJIA` must be `body_withheld` | Not triggered by a new root | None; do **not** record any returns file under `tests/fixtures/` |
| `research/phase0/scrub_check.py` | `DEFAULT_PATHS` lists `tests/fixtures`, `research/phase0/evidence`, `tests/fixtures_history`, `research/phase1/evidence`, `research/phase1/inputs`, `research/phase1/results`, `research/phase1/notebooks`, `tests/golden`, `methodology`; allowlist bodies only under `tests/fixtures/` or `tests/fixtures_history/` | The no-argument run in `.planning/config.json` `test_command` would not scan the new roots | Add `tests/fixtures_returns`, `research/phase2/evidence`, `research/phase2/inputs`, `research/phase2/results`, `research/phase2/notebooks` to `DEFAULT_PATHS` (a tightening); only add an allowlist root if a publisher body hits a pattern |
| `pyproject.toml` | `testpaths = ["research/phase0/tests", "research/phase1/tests"]`, `pythonpath = ["research/phase0", "research/phase1", "tests/oracle"]` | New tests are not collected | Add `research/phase2/tests` and `research/phase2`; extend the `compileall` roots in `.planning/config.json` `build_command` |
| `research/phase1/tests/test_lock_diff.py` | `EXPECTED_GROUP` is exactly nine pins; every package not in the 18-package baseline must be reachable from "the six"; `FORBIDDEN_PACKAGES = ("scipy", "statsmodels")` | **Three tests fail** when `scipy`/`statsmodels` enter the lock | Edit once, in the scaffold plan: add the two pins to `EXPECTED_GROUP`, add them as roots of the reachability check (the seven new packages are all reachable from them), drop them from `FORBIDDEN_PACKAGES`, record in DECISIONS |
| `research/phase1/tests/test_import_boundary.py` | AST boundary over `research/phase1/liqindex` only; `scipy`, `statsmodels` listed as forbidden there | Still true and still passes; Phase 3 modules must not live in `liqindex` | Add a Phase 3 boundary test: `returns_loader.py` may import stdlib `csv`/`zipfile`/`hashlib`/`json`/`datetime`/`math`, numpy, pandas only, and must not import `liqindex`, `liqio`, `statsmodels`, `scipy`; `validate/` and `alignment.py` must not import `recorder`, `clients`, `httpx`, `httpx2`, `urllib`, `socket` |
| `research/phase1/tests/test_prereg_order.py` | Phase 2 constants (`PREREG`, `GUARDED_ROOTS`) | Untouched | New Phase 3 order test (Pattern 1) |
| `docs/DECISIONS.md` lints: `research/phase0/tests/test_decisions_md.py` and `research/phase1/tests/test_decisions_phase2.py` | both read **every row below their heading to the end of the file**: ids must continue consecutively (K70 onward is consecutive), three cells, and each Reason cell must cite `SOURCES.md` or an existing `tests/fixtures/` path **and** `docs/PROTOTYPE.md § <existing heading>` or an existing path under `research/phase1/`, `tests/fixtures_history/`, `tests/golden/` or `methodology/` | New Phase 3 rows citing only `research/phase2/...` or `docs/VALIDATION.md` would fail | Either write each new row with the same two citations the existing rows carry (`SOURCES.md § ...` plus `methodology/gli-v1.0.toml`), or edit both lints once to stop at the next `## ` heading and add a Phase 3 lint; also the text above the Phase 2 heading is pinned by `ABOVE_HEADING_SHA256`, so append only |
| `.gitattributes` | `research/phase1/preregistered.toml -text` etc. | New hashed files could be line-ending normalised | Add `-text` lines for `research/phase2/protocol.toml`, its `.sha256`, `tests/fixtures_returns/**`, `research/phase2/inputs/**` |
| `research/phase1/tests/test_notebooks_reexecute.py` (slow) | executes only the five Phase 2 notebooks | New notebooks need their own re-execution test | Parametrise a copy for `research/phase2/notebooks` |

**Ancestry test extension (Q7):** as in Pattern 1: protocol commit(s) must be ancestors of the first commit adding anything under the guarded relationship roots, and, new for this phase, ancestors-in-order of the freeze manifest and the results.

## Common Pitfalls

### Pitfall 1: Look-ahead through the Final-versus-Preliminary value and revised inputs
**What goes wrong:** the frozen history is current vintage (K38, `docs/PROTOTYPE.md`: "All values are the history as published on the pull date"). Using the value for month M as a forecast made on the Preliminary date presumes the Preliminary value equalled the later, revised value. M2 series, PBOC tables and the 120-month yardstick all revise.
**How to avoid:** state the pseudo-real-time limitation in every table; make lag 1 (first return month M+3, after the *Final* date) a pre-registered companion; never claim a forecast from the Preliminary print without it. ALFRED vintages exist only for the US leg (SOURCES) and are Phase 4 work.

### Pitfall 2: The constant-2025-FX look-ahead
**What goes wrong:** `[fx.k.*]` values are means over calendar 2025 (`methodology/gli-v1.0.toml`: `k_year = 2025`), applied to all history. The relative weights of the four M2 legs and three balance sheets in 2014 therefore use 2025 relative sizes.
**How to avoid:** disclose in `docs/VALIDATION.md`; it is part of the frozen methodology and cannot be changed in this phase (a change is a new version).

### Pitfall 3: Overlapping-return size distortion and Stambaugh bias
**What goes wrong:** Newey-West on 12-month forward returns rejects a true null 15 to 45 percent of the time at N = 47 to 153 for the level (table in Pattern 3); with a persistent predictor whose innovations are correlated with returns, every test is oversized for the level.
**How to avoid:** the null-imposed resampling test and Hodrick 1B; the descriptive contemporaneous-correlation diagnostic; out-of-sample confirmation; report the Newey-West column only as a labelled comparison.

### Pitfall 4: The legacy level-versus-level trap
**What goes wrong:** the design report's S&P claim correlates levels of two upward-drifting series (0.47 unshifted, 0.77 at two months, 0.94 at three), while the same twelve points in first differences give -0.22 and -0.08 (`docs/GLI-design-report.md`, paragraph on the S&P 500). Any level-on-level regression repeats it.
**How to avoid:** only forward cumulative log returns as targets; predictors are the bounded 0-100 score (ACF at lag 12 is 0.167) or its changes.

### Pitfall 5: Data snooping and survivorship
**What goes wrong:** 784 cells at 5 percent would give about 39 false positives; and the target list could be tuned after seeing results.
**How to avoid:** the hashed family structure and alpha split; every cell published; the owner chose targets on licence grounds before any return was loaded (D-02), and the index was frozen before returns were touched (ROADMAP Phase 2 SC5, K67), which limits researcher degrees of freedom. Survivorship in the *targets* is limited (market indices, not stocks).

### Pitfall 6: French and Coin Metrics revisions and format changes
**What goes wrong:** the library "discontinued CRSP's Stock and Indexes Legacy Format (FIZ) files after the December 2024 data release; in the new Flat File Format (CIZ), monthly returns are compounded daily returns with dividends reinvested on their ex-dates" `[CITED: web search summary of the data library page]`; later re-downloads can differ slightly. Coin Metrics rates can be revised.
**How to avoid:** D-15 freeze (download date, SHA-256); a re-pull is a new freeze with the results re-run; never mix files from two downloads.

### Pitfall 7: Index starts in 2014, one regime set
**What goes wrong:** prints begin 2014-01, so the index cannot be evaluated over earlier equity cycles; 2014 to 2026 has few distinct episodes (2015-16, 2018 Q4, 2020, 2022) and one index surge (2020 to 2021).
**How to avoid:** the leave-the-2020-episode sub-samples; say plainly that N_eff, not 153, is the evidence size.

### Pitfall 8: Embargo leakage between in-sample and out-of-sample
**What goes wrong:** an in-sample print from 2018-06 with a 12-month window shares return months with out-of-sample prints.
**How to avoid:** the purged split (Pattern 2); also report the unpurged split as a sensitivity.

### Pitfall 9: The French developed files may end earlier than the US file
**What goes wrong:** two search summaries disagree about the end of the developed series (one says the page reports daily returns "July 1, 1990 - July 31, 2026" `[CITED: web search summary of f-f_3developed.html]`, another says regional sorts run "through September 2026"); the research note says "through September 2026" `[CITED: research/notes/datapoint-routes-research.md, unverified]`.
**How to avoid:** the protocol fixes the rule "E = last month present in all seven files", and the power table is recomputed from actual N before results are read.

### Pitfall 10: DECISIONS.md lint coupling and the legacy-level scan
Covered in Guards and Pattern 10: new rows must carry the two existing citation types, and `docs/VALIDATION.md` must not quote the legacy levels.

### Pitfall 11: Bitcoin heavy tails, 24/7 stamp and unverified reference-rate time convention
Block resampling keeps size under t(5) and stochastic-volatility returns in simulation, but one or two extreme months can dominate a Bitcoin correlation at N around 90; the Spearman column is the robustness check. The reference rate's day-stamp convention is unverified (Data Sources); a one-day shift moves each monthly return by at most one day of Bitcoin return.

### Pitfall 12: Report wording
Reporting a non-significant cell as "no relationship"; presenting North America and the US as independent; presenting French US as the S&P 500. Each has a test: the banned-phrase scan, the stand-in caption check, and a table-caption check.

## Code Examples

### Preliminary date and first admissible return month (verified by execution this session)
```python
# Source: research/phase1/liqindex/modes.py:93-111 (published_on) and methodology/gli-v1.0.toml publication rules
from datetime import date, timedelta
from liqio import methodology_file as mf
from liqindex import modes

params, _sha = mf.load_methodology()          # (dict, str); refuses a changed file

def last_day(y, m):
    return date(y + (m == 12), (m % 12) + 1, 1) - timedelta(days=1)

def preliminary_date(y, m, params):
    ld = last_day(y, m)
    pubs = []
    for spec in params["inputs"].values():
        sid = spec["series_id"]
        if spec["frequency"] == "weekly":
            wd = {"wednesday": 2, "friday": 4}[spec["observation_weekday"]]
            d = ld
            while d.weekday() != wd:
                d -= timedelta(days=1)
            pubs.append(modes.published_on(sid, d.isoformat(), params))
        else:
            pubs.append(modes.published_on(sid, f"{y}-{m:02d}", params))
    d = ld
    while d.weekday() >= 5:
        d -= timedelta(days=1)
    pubs.append(modes.published_on("DEXUSEU", d.isoformat(), params))   # H.10 for the last weekday of M
    return max(pubs)                                                    # 2014-01 -> 2014-02-27

def first_return_month(y, m):                 # M+2: the month after the month containing the preliminary date
    k = y * 12 + (m - 1) + 2
    return k // 12, k % 12 + 1
```

### Hodrick (1992) "1B" t-statistic (the Hodrick-style test, simulated size 6 to 7 percent at N = 93)
```python
# r: monthly log returns indexed by calendar month; x: predictor at print month M; window = months M+2+lag .. M+1+lag+h
# Regress each monthly return r_s on z_s = sum of the predictor values of the h prints whose window contains month s; HC0 standard error.
def hodrick_t(x, r_by_month, print_months, lag, h):
    # z_s = sum_{M: M+2+lag <= s <= M+1+lag+h} x_M   (the h prints whose window contains s)
    ...
    u = r_s - r_s.mean(); zc = z - z.mean()
    beta = (zc * u).sum() / (zc * zc).sum()
    e = u - beta * zc
    var = ((zc * e) ** 2).sum() / ((zc * zc).sum()) ** 2
    return beta / var ** 0.5            # compare with the resampling null; interval: beta +/- 1.96 sqrt(var), rescaled to r
```

### Null-imposed block resampling with Westfall-Young step-down max-T (reference sketch; FWER 0.047 over 150 null datasets, 28 cells, N = 88)
```python
# Source: scratch reference implementation run in this session (ref_maxT.py); the executor must vectorise over resamples
def block_resample(R, block, B, rng):                  # R: months x targets; rng = random.Random(seed); same indices for all targets
    n = R.shape[0]; nb = -(-n // block)
    starts = [[int(rng.random() * n) for _ in range(nb)] for _ in range(B)]
    return [((np.array(s)[:, None] + np.arange(block)[None, :]) % n).ravel()[:n] for s in starts]

def fwd_sums(R, prints, lag, h, gap=1):                # window = months M+2+lag .. M+1+lag+h (gap=1)
    cs = np.vstack([np.zeros((1, R.shape[1])), np.cumsum(R, axis=0)])
    lo = prints + gap + 1 + lag
    return cs[lo + h] - cs[lo]

def maxT_stepdown(r_obs, r_star):                      # r_obs (K,), r_star (B,K): null draws of r per cell
    sd = r_star.std(axis=0, ddof=1)
    z_obs, Z = np.abs(r_obs) / sd, np.abs(r_star) / sd
    order = np.argsort(-z_obs)
    cm = np.maximum.accumulate(Z[:, order][:, ::-1], axis=1)[:, ::-1]      # max over cells not yet rejected
    p = np.maximum.accumulate((1 + (cm >= z_obs[order]).sum(axis=0)) / (r_star.shape[0] + 1))
    out = np.empty_like(p); out[order] = p
    return out                                         # family-wise adjusted p per cell
```

### Newey-West comparison column and multiple-testing helpers (statsmodels 0.15.0, verified)
```python
import statsmodels.api as sm
from statsmodels.stats.multitest import multipletests
res = sm.OLS(y_h, sm.add_constant(x)).fit(
    cov_type="HAC", cov_kwds={"maxlags": max(h, d), "kernel": "bartlett", "use_correction": True})
adj = multipletests(p_raw, alpha=0.05, method="holm")[1]      # also "fdr_bh", "fdr_by", "bonferroni"
```

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| Hansen-Hodrick / Newey-West errors on overlapping returns | Hodrick (1992) 1B errors, or simulation/bootstrap-calibrated null distributions | Ang and Bekaert 2007; Boudoukh et al. 2008 | Long-horizon "significance" is mostly size distortion at these sample sizes |
| Bonferroni across all cells | Westfall-Young max-T with dependence estimated by resampling; hierarchical families | long established | A critical value about 17 percent below Bonferroni's for the 28-cell family (simulated, assumed correlations) |
| Typed numbers in reports | results JSON -> builder with template-number guard | this repository, Phase 2 | Reuse |
| statsmodels 0.14.x | 0.15.0 (2026-08-27) now depends on `formulaic>=1.1.0` as well as patsy | 2026 | Three extra transitive packages, all pure Python |

**Deprecated/outdated:** the research note's `api.coinmetrics.io/v4` as the key-free host (Coin Metrics documentation seen through search lists the community root as `community-api.coinmetrics.io/v4`); US-only `pandas-datareader` access to the French library (not allowed in the stack anyway).

## Data Sources: exact files, hosts and terms (Q4, Q5, D-01 to D-03, D-11, D-15)

**Not verified by fetch.** In this session `curl` through the proxy returned `CONNECT tunnel failed, response 403` for `mba.tuck.dartmouth.edu` and for `community-api.coinmetrics.io`, and `WebFetch` could not resolve `mba.tuck.dartmouth.edu`, `docs.coinmetrics.io` or `fred.stlouisfed.org` [VERIFIED: command output]. Everything below comes from web-search summaries of the publishers' own pages (tagged CITED, secondary because the search tool summarises) or from training knowledge (ASSUMED). The first plan that touches the network must read each page and update this section.

**Hosts to add through `update_environment` (exact):**
| Host | Needed for | Status |
|------|-----------|--------|
| `mba.tuck.dartmouth.edu` | French library pages and `ftp/*.zip` downloads (the library redirects between `ken.french` and `Ken.French` path casings; same host) | not on the allowed list [VERIFIED: 403 CONNECT]; if a first request redirects to another host, the recorder must stop and report, not follow silently |
| `community-api.coinmetrics.io` | Bitcoin daily reference rate, key-free | not on the allowed list [VERIFIED: 403 CONNECT]; host named in Coin Metrics documentation `[CITED: web search summary of docs.coinmetrics.io: "community HTTP root ... community-api.coinmetrics.io/v4 ... API key is not required"]` |
| `docs.coinmetrics.io` | reference-rate documentation (time-stamp convention), community data terms | not reachable (WebFetch DNS failure) |
| `coinmetrics.io` | Terms of Use and attribution guidelines (pages seen only as search titles: `coinmetrics.io/?p=16175` "Terms of Use", `/?p=16936` "Third Party Terms") | not reachable |
| `fred.stlouisfed.org` | `CBBTCUSD` page and `fredgraph.csv` cross-check | on the allowed list per `docs/SOURCES.md`; in this session `curl` to the series page returned an empty reply twice (HTTP/2 and HTTP/1.1) and WebFetch could not resolve it, so reachability is unconfirmed and it must be tried first with the recorder |

**Kenneth French Data Library (monthly, value-weight, USD):**
- Library index page: `https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html` `[CITED: search result URL]`. Developed-market description page: `.../ken.french/Data_Library/f-f_3developed.html` `[CITED: search result URL]`.
- Regions on that page: Developed, Developed ex US, Europe, Japan, Asia Pacific ex Japan, North America `[CITED: page summary]`. All six D-01 French targets except the US are in the developed 3-factor files; the US is in the research factors file. The market factor is "the return on a region's value-weight market portfolio minus the U.S. one month T-bill rate"; returns are in US dollars, include dividends and capital gains, and are not continuously compounded `[CITED: page summary]`. **So the RF to add is the one in the same file (the US one-month T-bill); a test must check it equals the US file's RF.**
- Zip names: the US file `https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/F-F_Research_Data_Factors_CSV.zip` `[CITED: third-party tutorials show this path]`; the six developed monthly files are **assumed** to follow `<Region>_3_Factors_CSV.zip` (`Developed_3_Factors_CSV.zip`, `Europe_3_Factors_CSV.zip`, `Japan_3_Factors_CSV.zip`, `Asia_Pacific_ex_Japan_3_Factors_CSV.zip`, `North_America_3_Factors_CSV.zip`) [ASSUMED]; a search for these exact names found none confirmed (an R package lists `Europe_5_Factors_CSV.zip`). **Discover the file links from the description page instead of constructing them**, as the PBOC connector does.
- Format (all ASSUMED from training): a text preamble, rows `YYYYMM, Mkt-RF, SMB, HML, RF` in percent, then an annual section; a negative sentinel (-99.99 or -999) marks missing. The parser must assert the header and refuse sentinels.
- Coverage: developed regional files start July 1990 `[CITED: page summary, daily series "July 1990"; the research note says monthly from July 1990]`; US file from 1926 [ASSUMED]. All start before the first return month needed (2014-03).
- Lag: the research guide says the library is "updated monthly, typically several weeks after each calendar month closes" `[CITED: search summary of casrai.org guide]`; the research note says data through September 2026 on 2026-11-18, one summary says daily data end 2026-07-31 (conflict, Pitfall 9).
- Terms: **no terms statement was seen** `[CITED: research note]`; no pages were fetchable here. Record "no terms statement found" with the exact page text and date at the first fetch (D-11, K29), and cite the library and the Fama-French papers as the credit (wording unverified).

**Coin Metrics Community Network Data (Bitcoin):**
- Host and root: `https://community-api.coinmetrics.io/v4`, no API key `[CITED: docs.coinmetrics.io summary]`; rate limit "10 requests per 6 seconds per IP address" `[CITED: docs.coinmetrics.io rate-limit page summary]`.
- Endpoint: timeseries asset metrics (`GET /v4/timeseries/asset-metrics`) `[CITED: docs path title cm-api-spec/timeseries/timeseries-rest/asset-metrics]`; parameters `assets=btc`, `metrics=ReferenceRateUSD`, `frequency=1d`, `start_time`, `end_time`, `page_size` and a `next_page_url` pagination field are [ASSUMED]; the metric name `ReferenceRateUSD` is `[CITED: docs summary: "The USD version is exposed as the ReferenceRateUSD metric"]`. About 4,700 daily rows for 2014 to 2026 fit in one or two pages.
- Time-stamp convention: **unverified for the reference rate.** The docs for the related price metric say "the daily frequency represents the price as of the end of the day in UTC time" `[CITED: docs.coinmetrics.io PriceBTC page summary]`. Coin Metrics' current reference-rate methodology uses a 61-minute window ending one minute after the calculation time `[CITED: docs summary]`. Treat the daily value as the end-of-day UTC rate labelled with that day [ASSUMED] and verify by recording the metric's documentation page and comparing the month-end values with `CBBTCUSD` (the pre-registered tolerance).
- History start: reference rates since about 2010 for Bitcoin [ASSUMED]; "limited history for more granular resolutions" applies to sub-daily data `[CITED: docs summary]`.
- Licence and credit: Terms of Use name Attribution-NonCommercial 4.0 International (CC BY-NC 4.0); a third-party repository states the same; attribution "includes the 'Coin Metrics' name or logo and links to the Coin Metrics website (coinmetrics.io) where feasible" `[CITED: web search summaries of coinmetrics.io Terms of Use and attribution guidelines]`. Whether the community tier carries exactly that variant, and the exact credit sentence, are **unconfirmed**: record the page text at the first fetch (K29). The project is private and non-commercial.

**FRED `CBBTCUSD` (private cross-check only):** daily, Coinbase, "all data is as of 5 PM PST", Coinbase copyright (2018) and a FRED suggested citation `[CITED: search summary of fred.stlouisfed.org/series/CBBTCUSD]`; the start date 2014-12-01 is unconfirmed [ASSUMED]; the licence wording quoted in the research note is "Coinbase copyright: no reproduction without permission" (documentation-derived). Handling: sidecar-only body plus summary statistics.

**What the executor can do offline vs needs network:**
- Offline now: protocol and hash, order test, guard changes, dependency lock (needs PyPI, which is reachable), loader and alignment code on tiny synthetic fixtures, engine and power code on synthetic data, disclaimer file, builder and template, notebook skeletons.
- Needs network and the four new hosts (plus a working FRED path): the actual pulls, the terms pages, the cross-check.
- Owner approval: the hosts, the primary-family composition and lag-0 definition, the standing sentence, packages (if a human checkpoint is kept), and G3.

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | Developed monthly zip names follow `<Region>_3_Factors_CSV.zip`; file layout is preamble plus `YYYYMM, Mkt-RF, SMB, HML, RF` in percent with a negative missing-value sentinel | Data Sources | The loader fails on first run; fix is to discover links from the description page and assert the header |
| A2 | The French library has no terms statement, credit wording unknown | Data Sources | A forbidding term appears: that is a stop condition in the brief; record at first fetch |
| A3 | French developed files extend to about 2026-09 (conflicting summaries: 2026-07) | Pattern 2, Pitfall 9 | N and every power number shrink by two months; rule-based E handles it |
| A4 | Coin Metrics endpoint parameters (`assets`, `metrics`, `frequency`, `start_time`, `page_size`), BTC history from 2010, `ReferenceRateUSD` available at daily frequency on the community tier | Data Sources | Pull fails or starts late; fallback is the community CSV dataset or the documentation page |
| A5 | The daily reference-rate value is the end-of-day UTC rate labelled with the day | Pattern 6 | A one-day shift in month ends; bounded by the CBBTCUSD tolerance and a one-day-shift sensitivity |
| A6 | Community tier licence is exactly CC BY-NC 4.0 with the quoted attribution style; CBBTCUSD starts 2014-12-01 | Data Sources | Credit text in VALIDATION.md would need changing |
| A7 | The real Preliminary date (the last input) fell on or before the last day of M+1 for all 153 prints | Pattern 2 | A few windows could start 1 to 3 trading days before the real print; lag 1 is the pre-registered bound |
| A8 | The target correlation matrix in the family simulation and the iid-normal return DGP; state AR(1) with rho 0.94 | Pattern 4 | Real numbers differ; the protocol recomputes from actual N and resampled dependence |
| A9 | Statements about Newey-West (1987), Hansen-Hodrick (1980), Hodrick (1992), Kiefer-Vogelsang (2005), Andrews (1991), Stambaugh (1999), Westfall-Young (1993), Romano-Wolf (2005), Benjamini-Yekutieli (2001) come from training knowledge; Ang-Bekaert, Boudoukh et al. and Patton-Politis-White were checked through search summaries | Pattern 3, Pattern 4 | Low; behaviour that matters is established by the simulations |
| A10 | The standing sentence is `The index has not been shown to forecast returns.` | Pattern 9 | Wording differs from what the owner expects; one edit |
| A11 | The owner accepts lag 0 as the first admissible month (M+2) rather than a same-month lag | Pattern 2 | The pre-registration would need re-wording before the hash |
| A12 | Block length 6 is adequate for real monthly returns (white-noise simulation cannot discriminate lengths 1 to 24) | Pattern 3 | Real returns with stronger dependence; sensitivities 3 and 12 are pre-registered |
| A13 | statsmodels 0.15.0 works with pandas 3.1.1 beyond the smoke test; legitimacy SUS verdicts are data gaps | Standard Stack | Install fails or a package is not what it seems; lock-diff test and checkpoint |
| A14 | Typical monthly predictability of equity returns by macro variables is about 0.1 in correlation | Summary | Changes only the framing sentence, not the protocol |
| A15 | The Coin Metrics and French pages named above exist at the quoted paths today | Data Sources | Link discovery step handles it |

## Open Questions

1. **Does the owner accept "lag 0 = first admissible return month (M+2)" and a primary family of only the level?**
   - Known: D-04 lists lags 0 to 6 and four predictors; D-08 forbids returns observable before the print's information; D-13 leaves family structure to the researcher.
   - Unclear: whether the owner pictured lag 0 as contemporaneous and the changes as primary (D-13's example).
   - Recommendation: the planner adds one `checkpoint:decision` before the hash (the reversibility is "costly"), offering this design as the recommended option and "changes in the confirmatory family" as the alternative with its price.
2. **Exact French file names and the end month of each file.** Unknown until `mba.tuck.dartmouth.edu` is allowed; handle by link discovery and the rule E = last common month.
3. **Coin Metrics daily time-stamp convention and the exact community credit sentence.** Resolve at the first fetch of `docs.coinmetrics.io` and `coinmetrics.io`; falsify by the `CBBTCUSD` comparison.
4. **Should the unpurged in-sample (60 prints) be the headline split?** Recommended purged as primary, unpurged as sensitivity; the owner's wording "out of sample from 2019" is satisfied by both.
5. **Is a FRED `CBBTCUSD` body acceptable to store?** Recommended: sidecar only; owner may allow the body under K16.
6. **Whether to keep the legitimacy human-verify checkpoint** (Phase 2 used an automated lock-diff, D-31).

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| Python | all code | yes | 3.13.18 (`requires-python >=3.12`) | - |
| uv | lock, sync, test runs | yes | 0.11.32 | - |
| PyPI (direct, not proxied) | `uv lock` for scipy/statsmodels | yes (a dry-run lock and a scratch install succeeded) | - | none needed |
| numpy / pandas (system) | quick checks only | yes | 2.5.3 / 3.0.5 (the pinned research versions are 2.5.5 / 3.1.1; `uv run --group research` is authoritative) | - |
| scipy, statsmodels | statistics | installed only in a scratch venv; not in the repo lock yet | 1.18.1 / 0.15.0 | - |
| `mba.tuck.dartmouth.edu` | French data | **no** (403 CONNECT) | - | none: blocks D-01 French targets until allowed |
| `community-api.coinmetrics.io` | Bitcoin | **no** (403 CONNECT) | - | FRED `CBBTCUSD` is a cross-check only (D-01); without Coin Metrics there is no primary Bitcoin target, which must be said at G3 |
| `docs.coinmetrics.io`, `coinmetrics.io` | terms, time-stamp convention | no | - | terms recorded as unverified; convention tested against CBBTCUSD |
| `fred.stlouisfed.org` | cross-check | allowed per SOURCES; empty replies this session | - | retry with the recorder; the cross-check can be skipped and reported |
| git | ancestry tests | yes | - | - |

**Missing dependencies with no fallback:** the French and Coin Metrics hosts (D-11 `update_environment` request, with the four host names above).
**Missing with fallback:** the cross-check (report as not run).

## Validation Architecture

### Test Framework
| Property | Value |
|----------|-------|
| Framework | pytest 9.2.0 (pinned) |
| Config file | `pyproject.toml` `[tool.pytest.ini_options]` (`testpaths`, `pythonpath`, marker `slow`); add `research/phase2/tests` and `research/phase2` |
| Quick run command | `uv run --group research pytest -q -m "not slow" research/phase2/tests` |
| Full suite command | `uv run --group research pytest -q -m "not slow" && uv run --group research python -I research/phase0/scrub_check.py` (the `test_command` in `.planning/config.json`); slow suite: `uv run --group research pytest -q` (about 11 minutes today per CONTEXT) before G3 |

### Phase Requirements -> Test Map
| ID | Behavior | Test Type | Automated Command | File Exists? |
|----|----------|-----------|-------------------|-------------|
| SC2 | protocol hash matches bytes; contains every fixed item (targets, horizons, lags, families, alpha split, block, B, seed, split, labels); no CR; forbidden-name free | unit | `pytest research/phase2/tests/test_protocol.py -x` | no, Wave 0 |
| SC2 | protocol commit precedes every guarded commit; results carry `protocol_sha256`; freeze manifest ordered between them; planted-repo tests prove both branches | unit (git) | `pytest research/phase2/tests/test_protocol_order.py -x` | no, Wave 0 |
| SC2 | Preliminary date is the 27th of M+1 for all 153 prints; first return month is M+2; every window starts after its Preliminary date; purge counts equal the table above | unit | `pytest research/phase2/tests/test_alignment.py -x` | no, Wave 0 |
| SC3 | Hodrick statistic equals a brute-force definition on a small case; Newey-West column equals statsmodels `cov_hac`; max-T equals brute-force step-down on a planted case; FWER about 5 percent on null data (marked slow); block resampling reproducible for a fixed seed | unit / slow | `pytest research/phase2/tests/test_engine.py -x` | no, Wave 0 |
| SC3 | monthly construction: French `(Mkt-RF+RF)/100` to log; sentinel raises; RF equality across files; Bitcoin month-end log return on a toy daily series; last-common-month rule | unit (synthetic fixtures) | `pytest research/phase2/tests/test_returns_loader.py -x` | no, Wave 0 |
| SC3 | power table recomputed from N and ACF equals the committed results; "not determined" labelling rule on planted intervals; banned-phrase scan of the generated document | unit | `pytest research/phase2/tests/test_power_and_labels.py -x` | no, Wave 0 |
| SC1 | `docs/VALIDATION.md` equals the render; no typed numbers in the template; stand-in caption on every table; disclaimer constant tests (a to e) | unit | `pytest research/phase2/tests/test_validation_doc.py research/phase2/tests/test_disclaimer.py -x` | no, Wave 0 |
| SC4 | returns-loader and engine import boundaries; no `src/gli`, no `gli` module; lock holds the two pins and the seven packages and the runtime `dependencies` list stays empty | unit | `pytest research/phase2/tests/test_boundaries.py research/phase1/tests/test_lock_diff.py -x` | partly, Wave 0 edits `test_lock_diff.py` |
| D-12 | new-root scrub coverage, host allow-list, sidecar integrity and hash for `tests/fixtures_returns`; closed roots still reject returns ids | unit | `pytest research/phase2/tests/test_returns_fixtures.py research/phase1/tests/test_guards_phase1.py -x` and `python -I research/phase0/scrub_check.py` | no, Wave 0 |
| SC3 | each Phase 3 notebook re-executes offline to its committed results | slow | `pytest research/phase2/tests/test_notebooks_reexecute.py -m slow` | no, Wave 0 |
| DECISIONS | new rows pass both existing lints or the edited lints | unit | `pytest research/phase0/tests/test_decisions_md.py research/phase1/tests/test_decisions_phase2.py` | partly |

### Sampling Rate
- **Per task commit:** the quick command above (target under 30 seconds; simulation-based tests use small B and are marked `slow` when above that).
- **Per wave merge:** the full suite command (not slow) plus the scrub check.
- **Phase gate:** the slow suite green and the generated document byte-equal to its render, before G3.

### Wave 0 Gaps
- [ ] `research/phase2/tests/` with a `conftest.py` (reuse `repo_root`); add `research/phase2/tests` and `research/phase2` to `pyproject.toml` `testpaths`/`pythonpath`
- [ ] `test_protocol.py`, `test_protocol_order.py`, `test_alignment.py`, `test_engine.py`, `test_returns_loader.py`, `test_returns_fixtures.py`, `test_power_and_labels.py`, `test_validation_doc.py`, `test_disclaimer.py`, `test_boundaries.py`, `test_notebooks_reexecute.py`
- [ ] edit `research/phase1/tests/test_lock_diff.py` (pins, reachability roots, forbidden list) and `.gitattributes`
- [ ] extend `scrub_check.py` `DEFAULT_PATHS`; new D8/returns-id guard test for the new roots; the decision-lint handling
- [ ] framework install: `uv lock && uv sync --group research --frozen` after adding the two pins and the narwhals constraint

## Security Domain

`security_enforcement` is enabled (absent or true in `.planning/config.json`; level ASVS 1).

### Applicable ASVS Categories
| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V2 Authentication | no (no service, no accounts) | - |
| V3 Session Management | no | - |
| V4 Access Control | no | - |
| V5 Input Validation | yes | Parse downloaded CSV/JSON/zip as data: assert headers, units and ranges, refuse sentinels, cap sizes; never execute or interpret fetched text |
| V6 Cryptography | yes (integrity only) | `hashlib.sha256` for sidecars and the protocol hash; no custom crypto |
| V8 Data Protection / V10 Malicious code / supply chain | yes | Lock all packages; the legitimacy audit above; no secrets in fixtures (recorder redaction and `scrub_check`) |
| V12 Files | yes | `zipfile` member read with name and size checks, no `extractall`, no path joins from archive names |
| V14 Configuration | yes | No keys needed for any approved source; if a Coin Metrics key were ever used it comes from the environment and never reaches a sidecar |

### Known Threat Patterns for this stack
| Pattern | STRIDE | Standard Mitigation |
|---------|--------|---------------------|
| Malicious or malformed zip (zip bomb, path traversal) | Tampering / DoS | read a single named member, cap uncompressed size (for example 5 MB), reject absolute paths and `..` |
| Prompt-injection-style text in fetched pages or terms | Tampering | treat as data; only quote it as text in evidence; never act on it |
| Redirect to an unexpected host | Spoofing | the recorder's canonical URL and host check; stop on cross-host redirect and add the host only with owner approval |
| Slopsquatted or compromised package | Tampering | exact pins, lock-diff test, legitimacy audit, install only through `uv sync --frozen` |
| Look-ahead or result tampering | Repudiation | hashed protocol, git ancestry test, results carry the protocol hash |
| Secret leakage into fixtures or logs | Information disclosure | recorder redaction, `scrub_check` extended to the new roots |

## Sources

### Primary (HIGH confidence)
- Repository files read this session: `BUILD_BRIEF.md` (D12 line 88; sections 8 and 9), `docs/DECISIONS.md` (K36, K37, K29, K35, K67 to K69), `docs/GLI-design-report.md`, `docs/PROTOTYPE.md`, `docs/SOURCES.md` (release calendar table), `methodology/gli-v1.0.toml`, `research/phase1/{g2stats,nbrun,build_prototype_doc,preregistered.toml}`, `research/phase1/liqindex/modes.py`, `research/phase1/tests/{test_guards_phase1,test_prereg_order,test_prereg,test_lock_diff,test_import_boundary,test_decisions_phase2,test_prototype_doc,test_notebooks_reexecute}.py`, `research/phase0/{recorder,scrub_check}.py`, `research/phase0/tests/{test_no_returns_data,test_decisions_md,test_naming}.py`, `pyproject.toml`, `.gitattributes`, `.planning/config.json`, `tests/golden/gli-v1.0/manifest.json`
- Simulations and executions run in this session (scratch directory, synthetic data only, none committed): size, power, family-wise critical values, null FWER check, Preliminary-date computation, effective-sample-size formula
- PyPI JSON API for statsmodels, scipy, patsy, formulaic, interface-meta, narwhals, wrapt; `uv lock` dry run; scratch-venv install and API smoke test

### Secondary (MEDIUM confidence, web search summaries of the publishers' pages; direct fetch was blocked)
- Coin Metrics documentation: reference rates overview and methodology, community data package, rate limits, API v4 reference (docs.coinmetrics.io, coinmetrics.io) via WebSearch
- Kenneth French Data Library pages (mba.tuck.dartmouth.edu data library index, developed 3-factor description, archive page) via WebSearch
- FRED series page for `CBBTCUSD` via WebSearch
- Ang and Bekaert, "Stock Return Predictability: Is it There?" (RFS 2007) via WebSearch (business.columbia.edu PDF, nber.org/papers/w8207); Boudoukh, Richardson and Whitelaw, "The Myth of Long-Horizon Predictability" (RFS 2008) via WebSearch (nber.org/papers/w11841); Patton, Politis and White (2009) correction via WebSearch (arch documentation)

### Tertiary (LOW confidence, marked for validation)
- The owner-supplied note `research/notes/datapoint-routes-research.md` section 4 (documentation-derived, unrun)
- Training knowledge for the classical references in A9 and for the French file layout in A1

## Metadata

**Confidence breakdown:**
- Standard stack: MEDIUM-HIGH. Versions, dates, wheels and the lock closure verified by registry JSON and a dry run; legitimacy tool says SUS for data-gap reasons; compatibility beyond a smoke test is A13.
- Architecture and statistical design: MEDIUM-HIGH. Size, power and critical values come from simulations run here under stated assumptions (A8, A12); the real-data behaviour is the thing being measured.
- Information set: HIGH for what the frozen rules imply (executed), MEDIUM for how the real release calendar compared (A7).
- Data sources: LOW-MEDIUM. Hosts verified blocked; every file name, parameter and terms statement is unverified until the first fetch.
- Pitfalls and guards: HIGH (read from the tests).

**Research date:** 2026-11-18
**Valid until:** 2026-12-18 for the tooling and lock (narwhals is moving; re-run the dry run), until the first fetch for the data-source section.

## Orchestrator verification and corrections (2026-11-18, after the research)

Facts checked by the orchestrator from this container after the owner approved the hosts. No return data was downloaded; only a documentation page, a catalogue listing and PyPI records were read. Where this section disagrees with the research above, **this section wins**.

### Hosts
The environment now allows `mba.tuck.dartmouth.edu`, `community-api.coinmetrics.io`, `docs.coinmetrics.io` and `coinmetrics.io` (owner approved the update). `fred.stlouisfed.org` was already allowed. The research's statement that these hosts were unreachable was true of its sandbox only.

### French Data Library (page `https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html`, HTTP 200, 245,761 bytes)
- The monthly CSV files are `ftp/<name>_CSV.zip` relative to that page. The seven three-factor files that carry Mkt-RF and RF are: `ftp/F-F_Research_Data_Factors_CSV.zip` (US), `ftp/Developed_3_Factors_CSV.zip`, `ftp/Developed_ex_US_3_Factors_CSV.zip` (not selected by the owner; not to be pulled), `ftp/Europe_3_Factors_CSV.zip`, `ftp/Japan_3_Factors_CSV.zip`, `ftp/Asia_Pacific_ex_Japan_3_Factors_CSV.zip`, `ftp/North_America_3_Factors_CSV.zip`.
- The owner's six regions therefore map to six files (US, Developed, Europe, Japan, Asia Pacific ex Japan, North America). The page's only rights wording seen is the footer "Copyright Eugene F. Fama and Kenneth R. French"; no terms of use statement was found, so the licence is **unverified** and must be recorded with that exact wording (D-11).
- The page says the developed-market index returns use MSCI data for 1975 to 2006 and Bloomberg for 2007 to present, and that value-weighted portfolios are formed from them. The end month of each file is not stated on the page and must be read from the downloaded file by the data plan (the research's conflicting 2026-07 / 2026-09 remains a rule to be fixed in the protocol: last common month).

### Coin Metrics Community (catalogue `https://community-api.coinmetrics.io/v4/catalog/assets?assets=btc`, HTTP 200)
- **Correction to the research:** the metric `ReferenceRateUSD` exists on the community tier only from 2026-11-11 (about one week), so it **cannot** be used for a 2014 to 2026 return history. The community-tier daily metric with a long history is **`PriceUSD`, frequency `1d`, from 2010-07-18 to 2026-11-17, `community: true`**. The Bitcoin target must be built from `PriceUSD`; its time-stamp and definition convention must be read from the Coin Metrics metric documentation by the data plan and pre-registered (D-14). `PriceBTC` also exists but is not needed.
- Request budget and politeness: the research states 10 requests per 6 seconds for the community API; one `timeseries/asset-metrics` request for `PriceUSD` over the whole history should suffice.

### Packages (provenance checked on PyPI by the orchestrator; owner chose gates-only autonomy at kickoff, K7, so no package-install checkpoint is added, as for the Phase 2 research packages, D-31)
| Package | Version | Uploaded (age at 2026-11-18) | First upload | Releases | Repository |
|---|---|---|---|---|---|
| statsmodels | 0.15.0 | 2026-08-27 (83 d) | 2012 | 42 | github.com/statsmodels/statsmodels |
| scipy | 1.18.1 | 2026-08-21 (89 d) | 2010 | 108 | github.com/scipy/scipy |
| formulaic | 1.2.2 | 2026-06-02 (169 d) | 2019 | 32 | github.com/matthewwardrop/formulaic |
| interface-meta | 2.0.1 | 2026-04-30 (202 d) | 2019 | 16 | github.com/matthewwardrop/interface_meta |
| narwhals | 2.28.0 | 2026-10-27 (22 d) | 2024 | 247 | github.com/narwhals-dev/narwhals |
| patsy | 1.0.3 | 2026-08-29 (81 d) | 2012 | 17 | github.com/pydata/patsy |
| wrapt | 2.5.2 | 2026-10-29 (20 d) | 2013 | 124 | github.com/GrahamDumpleton/wrapt |

All seven are the canonical projects, none yanked, none younger than two weeks (narwhals 2.29.0 is newer and stays excluded by the `narwhals<2.29` constraint). Approved for the research dependency group only; never the image.

### Owner questions the plans must put to the owner (cannot be settled by the planner)
1. The confirmatory-family design before the protocol is hashed (the research recommends the level at lag 0, which means the first admissible month M+2, as the primary family): a `checkpoint:decision` before the hash, because the structure is irreversible once hashed.
2. The standing sentence wording held in the disclaimer constant (the research proposes "The index has not been shown to forecast returns.").
