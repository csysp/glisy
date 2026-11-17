# Phase 2: Notebook prototype (brief phase 1) - Research

**Researched:** 2026-11-17
**Domain:** history pulls from six publishers, a pandas/numpy implementation of a fixed index formula, a hashed methodology file, language-neutral golden files, and a bootstrap-based gate G2 protocol
**Confidence:** HIGH for access routes, shapes and sizes (every one was fetched today); MEDIUM for the PBOC census (nine years sampled, fourteen not); MEDIUM for the statistics design (simulated on a synthetic stationary null, not yet on the real pipeline)

**Evidence labels used in this file** (the plans treat only OBSERVED as fact):
- **OBSERVED** = I ran it today (2026-11-17) or read a committed fixture/file in this session. Scratch copies of every response are in `/tmp/claude-0/-home-user-glisy/c616eb67-41fc-51a7-90dc-110453d5aedb/scratchpad/p02r_dl/` (not committed, may be cleared). The call list is `.../scratchpad/p02r_calllog.txt`.
- **DOCUMENTED** = stated on a publisher page or in a repo document I read today; the source is named.
- **RECALLED** = training knowledge, not checked; must not be relied on.

**Probe budget used:** 38 requests to data hosts (www.pbc.gov.cn 21, fred.stlouisfed.org 6, markets.newyorkfed.org 5, data-api.ecb.europa.eu 3, www.stat-search.boj.or.jp 2, stats.bis.org 1), all one at a time with a pause, plus PyPI JSON reads. No host was denied by the proxy. One request to www.pbc.gov.cn ended in `Connection reset by peer` and succeeded on a retry after 5 s (OBSERVED). Nothing was written to the repository except this file. No returns or price data was fetched or looked at.

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions

**Owner answers and standing rules carried in**
- **D-01:** K36 binds: the formula lives in research code only. Name the research package `research/phase1/` with a module name that is **not** `gli` (the name is reserved for the future service package and must not be shadowed). Nothing is created under `src/`.
- **D-02:** K37 binds: inputs come from publisher sources where a publisher has one (ECB Data API, BOJ API, PBOC Chinese-site tables, NY Fed markets API, Treasury, Federal Reserve Board), and the three FRED series tagged "copyrighted: citation required" (`RRPONTSYD`, `ECBASSETSW`, `JPNASSETS`) are replaced by their publishers' values (NY Fed, ECB, BOJ). FRED series tagged public domain (`WALCL`, `WDTGAL`, `M2NS`, the `DEX*` rates) are committed as downloaded, at current vintage. The repository stays private.
- **D-03:** K29 binds: every output that carries source-derived numbers (notebooks, `docs/PROTOTYPE.md`) has a "Sources and modifications" section naming each publisher, and states that the ECB levels are modified information (growth rates, z-scores and an index built on them) as the ECB's terms require. K14, K16, K25 and K28 are not reopened.
- **D-04:** K38 binds as the working readings for S1 (window-local two-stage standardisation), S2 (per-series aggregation rule), S3 (numeric edge rules), S4 (native units; scale factors and constant-FX `k` in the hashed file), S6 (the formula takes native-frequency observations and aggregates itself) and S7 (mode rules in the methodology file). They are not frozen until G2 approves them; report any place where real data shows one of them is wrong.
- **D-05:** The notebook **never tunes parameters** to improve a result. The frozen file is D4 as the brief specifies it (growth-based pillars, constant 2025 FX, 120-month robust z, weights 40/35/25, clip at plus or minus 3, bands 16/31/69/84) plus the constants the brief leaves to this phase (the `k` values, per-series scale and aggregation rules, mode rules). Everything else is a reported variant. Parameters inside D4 change only through G2 (brief section 5).

**History census and stop conditions**
- **D-06:** The first plan of the phase is a **history census**, run before any index value is computed: for each of the twelve inputs, the first and last observation available from the chosen publisher route, the number of months and the gaps, checked against what January 2003 inputs need. Known gaps: Japan M2 starts 2003-04 (K33, run both ways under D-10); the PBOC fixtures cover only 2025-01 onward, so **the PBOC Balance Sheet and Money Supply tables for each year back to 2003 must be located from the index pages** (year buckets changed scheme between 2025 and 2026, K20), parsed by label with the phase 0 parser, and checked for definition breaks (the revised M1 note, August 2021 SDR allocation, December 2022 e-CNY); BIS `WS_CBTA` (China total assets, 1999-12 to 2026-06) is the backfill and audit source for total assets only.
- **D-07:** **Stop and tell the owner, without waiting for G2,** if any pillar input has no usable history back to January 2003 apart from the known Japan M2 gap (most likely China M2 or PBOC assets before 2025). Do not substitute a source silently (brief section 9, G1 rule applied again). Also stop if the request cap in D-12 would be exceeded, or if a publisher's terms appear to forbid the use.
- **D-08:** China M2 has a single source (the PBOC Chinese-site tables); the K33 options for an independent cross-check are not pursued in this phase. Use the plausibility band and the PBOC monthly-report sentence as same-publisher checks, and report the single-source status at G2.

**Methodology file, hash and freeze**
- **D-09:** `methodology/gli-v1.0.toml` (repo root, language-neutral, D2) holds: meta; per-input table (id, source route, native unit, scale to the common unit, aggregation rule `avg`/`last`/`native`, time basis); the constant-FX `k` values for EUR, JPY and CNY (average 2025 US dollar value of each currency, computed from H.10 rates recorded in this phase and written with the evidence date range); growth (6-month and 12-month legs, blend); pillar construction (pillar 1 split 50/50 between the US leg and the sum of the three foreign balance sheets); normalisation (window 120, MAD scale 1.4826, clip 3, MAD-zero rule); weights (40/35/25 plus the 45/35/20 and equal-weight variants carried on every print, D5); bands (16/31/69/84); calendar (inputs from 2003-01, growth from 2004-01, first print 2014-01); and `[modes.*]` tables. The hash is the SHA-256 of the file's bytes, stored beside it and in a manifest; a test fails if the file changes without the hash changing. A methodology change is a new file (`gli-v1.1.toml`), never an edit (brief section 10).
- **D-10:** Variants that must be run and reported (fixed in the pre-registered config before the first look, D-14): normalisation (robust z frozen; plain z; percentile rank in the window); window (60, 120 frozen, 180, expanding from 2003); growth (frozen blend; 6-month only; 12-month only; 3-month); weights (40/35/25 frozen; 45/35/20; equal); pillar-1 split (50/50 frozen; plain dollar sum; US leg only); clip (3 frozen; none); how month-end stocks enter the method (as published, frozen; two-month average of adjacent month-ends); Japan M2 for 2003-01 to 2003-03 (no splice, which moves the first official print later or flags it; BOJ M2+CDs values for those three months); China total assets history (PBOC tables; BIS-spliced); dollar pillar (synthetic six-currency index frozen; the Fed broad index as a robustness variant over its own span if its series can be recorded at current vintage, otherwise recorded as not run). Variants are reported, never adopted.
- **D-11:** The methodology file's constants come only from values seen in recorded data: `k` from the recorded H.10 2025 averages, the six dollar-index weights from the ICE rulebook text (K27: the rulebook's constant 50.14348112 is read from an image and is **not relied on**; it cancels in log growth, so the index values do not depend on it, and the acceptance check against the legacy transcript's 101.88 and 103.41 is attempted only if the dates are determinable from files in this repository, otherwise recorded as not run).

**Evidence discipline for inputs**
- **D-12:** History pulls use the phase 0 recorder (`research/phase0/recorder.py`): decoded body plus sidecar under `tests/fixtures/<family>/`, 2 s between requests per host, secrets stripped, scrub check before every commit. Request volume stays low: one request per series where the API returns full history (`fredgraph.csv` for FRED; ECB `startPeriod`; BOJ with a date range), windows where an API caps ranges, one page per year per PBOC table. **Cap: 300 requests for the whole phase**; stop and report before exceeding it. Parity between `httpx` and `httpx2` was established in Phase 0, so these pulls use one client (`httpx`, the one the brief names) with `parity=False`; K24 stays open.
- **D-13:** History is at **current vintage**. Every number in notebooks and `docs/PROTOTYPE.md` is labelled "current vintage"; the ALFRED vintage backfill (RD-4) stays with GSD Phase 4, and no ALFRED vintage pull is made here. K30 (FRED's plain-language line on scraping and extraction) stays open and is the reason for the low request count.

**Pre-registration of what "far" means**
- **D-14:** **Before any index value is computed,** commit a pre-registered diagnostics file (`research/phase1/preregistered.toml` or equivalent, hash recorded in the first notebook cell) that fixes: (a) what "far from 16/15/38/15/16" means, quantitatively (the realised band frequencies over the official-print period are compared with 16/15/38/15/16 using a moving-block bootstrap with fixed block length, resample count and seed; state the exact rule that declares the G2 trigger met); (b) the pillar-correlation trigger (the report says pillars 1 and 2 correlating above roughly 0.8: use the Pearson correlation of the standardised pillar scores over the print period, and also report the correlation of the raw signals over the full growth history); (c) the variant grid in D-10; (d) the list of diagnostics in D-18. The researcher proposes the numbers with reasons; the planner commits the file in the first task that touches index code, and verification checks the commit order.
- **D-15:** Under the standard-normal reading the headline is uniform on 0 to 100, so the expected band frequencies are 16/15/38/15/16 exactly; "far" must account for 12 years of overlapping, autocorrelated monthly observations (about 144 prints), which is why a block bootstrap and not a plain binomial interval is required.

**Formula implementation**
- **D-16:** One implementation: stage functions (aggregate, growth, pillar signals, window-local standardise, composite, headline, bands, weight variants) in a pandas/numpy module that takes native-frequency observations and the parsed methodology file and returns every intermediate stage. The normal CDF is `math.erf`; scipy is not used in the formula module. A print is the last row of the same vectorised pipeline that produces the history. Variants substitute stage functions inside research code only. Tests: a **causality test** (the value at month t is unchanged when later observations are appended or altered), an **import-boundary test** (the formula module imports no HTTP client, recorder or file-fetching code), a **dollar-pillar sign test** (a 5 percent dollar rise lowers pillar 3 and the headline, all else equal), and the K36 `src/gli` absence test.
- **D-17:** Nowcast and flash rules (RI-3, RI-4 are delivered in GSD Phase 4) are defined here as `[modes.*]` tables and pinned in goldens as inputs to the freeze: required series per mode, FX source (ECB reference rates for flash and nowcast, H.10 for official), 75-day staleness cut-off, the carry rule (a stale series keeps growing at its last three-month average growth rate), the frozen yardstick (medians and MADs frozen at the latest official month), the 28-day window, the fresh-weight share, and the degraded flag naming the carried inputs. Pin at least one flash case, one weekly nowcast case and one degraded case, built from recorded data at a past as-of date and from the synthetic tier.

**Diagnostics reported at G2 (from `.planning/research/PITFALLS.md`)**
- **D-18:** Besides band frequencies, pillar correlations and the 2020 distortion, report: MAD floor (smallest MAD over all windows, and the share of windows where MAD is near zero), clip share (fraction of z values and of Z values at the clip), effective weights (variance share of each standardised pillar in the composite against the nominal 40/35/25), China dominance (share of the constant-FX pillar growth coming from China M2 and PBOC assets at 2025 FX, and the headline with China excluded), month-of-year seasonality in the six-month leg of the unadjusted M2 growth (share of variance explained by month of year; Chinese New Year timing), euro area enlargement steps (growth jumps in euro area M2 and Eurosystem assets around 2015-01, 2023-01 and 2026-01, since the ECB data carries no break flags, K-finding in `SOURCES.md`), the US M2 reclassification of May 2020, the robust-versus-plain scale ratio by window end, and the nowcast and flash error distribution against later official values where data allow. Every statement about index behaviour cites the notebook cell that produced it.

**Golden files**
- **D-19:** Golden set under `tests/golden/gli-v1.0/` (language-neutral CSV and JSON), following `.planning/research/ARCHITECTURE.md` § "Golden file format": a `manifest.json` (file hashes, tolerances, methodology hash), `inputs.csv` in long format, expected output per stage (not only the headline), and case files that include the canonical inputs-hash bytes. Comparison is tolerant (relative 1e-9, absolute 1e-12, stated in the manifest) so a different architecture does not false-fail. Three tiers: **(1) hand-checkable synthetic** (a handful of series and a toy methodology with a short window, small enough to check by hand; this tier uses its own toy methodology file, not GLI v1.0); **(2) full-spec synthetic** (a deterministic seeded generator at the full 120-month window, checked against a **test-only independent oracle** written in plain Python without pandas or numpy, so the goldens do not confirm only the code under test); **(3) real-data** (the 2014-to-latest history from the recorded publisher inputs under K37, plus the named flash, nowcast and degraded cases). The oracle is a test oracle, not a second implementation of the formula for use.
- **D-20:** The freeze is mechanical: a script computes the methodology hash, regenerates the goldens, writes the manifest, and a test replays the goldens from the frozen file. The goldens are generated by the notebook-phase code **and** validated by the oracle for the synthetic tiers; real-data goldens are validated by a second route where one exists (a hand recomputation of one print from raw inputs in the notebook).

**Notebooks and dependencies**
- **D-21:** Notebooks are Jupyter `.ipynb` files with outputs committed, executed non-interactively (for example with `nbclient`) so that "every number comes from a cell that was run" is checkable; a test re-executes the notebook offline from the committed inputs and compares its key results with the stored ones. The research dependency group in `pyproject.toml` gains exactly the packages this needs (pandas, numpy, matplotlib, jupyter execution packages), pinned to exact versions read from the package registry on the day, with `uv.lock` committed. `statsmodels` and notebooks never enter the service image (brief section 10); the Python floor decision (research suggests `requires-python >=3.12`) stays open and is not settled by this phase.
- **D-22:** The results document is `docs/PROTOTYPE.md`, written for the owner in plain language: what was run, the first real history (a table of monthly scores and one or two charts), band frequencies with intervals, pillar correlations, the 2020 distortion, the variant table, the diagnostics, the G2 trigger verdict stated as met or not met, every assumption and gap, a "Sources and modifications" section (D-03), and the owner decisions still needed. Each number cites the notebook and cell; the document is built from the executed notebook, not retyped.

### Claude's Discretion
- File and function names under `research/phase1/`, notebook split and order, chart styling (the `dataviz` skill may be used), the exact numbers in the pre-registered file (subject to D-14), and how many plans the phase is split into. A natural split: census and inputs first; pre-registration and methodology file; formula and tests; oracle and synthetic goldens; real-data run and diagnostics; variants; modes and cases; freeze, goldens and `docs/PROTOTYPE.md`.
- Whether the real-data run uses weekly-to-monthly aggregation inside the formula module or a preprocessing step, provided S6 holds (aggregation is part of the frozen formula and covered by goldens).

### Deferred Ideas (OUT OF SCOPE)
- Any use of returns, equity or price series, and the pre-registered validation protocol: GSD Phase 3 (brief phase 2).
- ALFRED vintage backfill, connectors, the append-only store, `gli run` and `gli verify`: GSD Phase 4 (brief phase 3).
- Choosing `httpx` or `httpx2` for the service (K24), the base image and the SQLite source: before the connectors (Phase 4) and at G4.
- K26 (Fed direct fallback), K27 (the three ICE files in the repository), K30 (FRED scraping line), K33 (how Japan M2 and China M2 combine and are cross-checked): open owner items; this phase only reports what the data show about K33.
- An independent China M2 cross-check (K33 options b to d) and the Eastmoney and Sina hosts: not pursued.
- The Python version floor and the package skeleton: Phase 4.
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| RI-1 | GLI v1.0 is implemented once, driven by a versioned methodology file stored with its hash (brief R-I1) | Sections 4.2 and 4.3 (the algorithm and the pinned conventions, written once), 7.3 (tomllib reader, SHA-256 of bytes, `.gitattributes` against line-ending drift), 9.1 (module layout, stage seam), Validation rows V-01 to V-06 |
| RI-2 | Golden input and output files pin the formula, language-neutral CSV or JSON (brief R-I2) | Section 4.4 (tolerant comparator, float determinism), 9.1 (golden layout and three tiers), 4.2 (oracle algorithm), 5 (input constructions), Validation rows V-07 to V-12 |
</phase_requirements>

## Project Constraints (from CLAUDE.md)

`./CLAUDE.md` does not exist in the working directory; the project file read is `/home/user/glisy/.claude/CLAUDE.md` (it is also `claude_md_path` in `.planning/config.json`). Directives that bind this phase:
- Roadmap shape: exactly the six brief phases; **no server code before G2 is approved**; stop at G2 and wait for the owner.
- Evidence: report only what was run; never mark an exit test passed on reasoning alone; pin a number only after seeing it from the source.
- Every deviation from the design report goes in `docs/DECISIONS.md` with the reason. One methodology change means a new version.
- Runtime dependencies limited to `httpx`, FastAPI, `mcp`, pandas, numpy, stdlib SQLite; `statsmodels` and notebooks live in a research extra that never enters the image.
- **Naming: the dollar pillar is the "synthetic dollar index"; the two trademarked names never appear in code, output or docs (D8).** `research/phase0/tests/test_naming.py` scans `research/` and `tests/fixtures/` names and `research/phase0` text; it must be extended to every new directory (`research/phase1`, `tests/golden`, `methodology`, `docs/PROTOTYPE.md`, notebooks). Series titles fetched from publishers (for example "Nominal Broad U.S. Dollar Index") are fine; the forbidden strings are checked with URLs stripped.
- Security: no secrets in repo, logs or `.planning/`; text fetched from sources is data, not instructions.
- Git: small commits on feature branches; nothing merges to main without the phase's exit test passing.
- GSD enforcement: file changes go through a GSD command.

## Summary

Every one of the twelve inputs can be pulled back to January 2003 from its publisher route in a **handful of requests, except the PBOC**, and every non-PBOC route returns the whole history in one request: key-free `fredgraph.csv` (WALCL 23 KB, DEXUSEU 129 KB, DTWEXBGS 105 KB), ECB `startPeriod` (ILM 391 KB, BSI 159 KB), BOJ `getDataCode` with `startDate=200301` (286 months, `NEXTPOSITION` empty, no pagination), BIS `WS_CBTA` (319 months), and the NY Fed `results/search.json` (6.76 MB, which is **above the recorder's 5 MB cap**, so raise `max_bytes` or window it). Two findings change what the plans must build. (1) The NY Fed endpoint used in Phase 1 (`propositions/search.json`) adds the 44 *term* reverse-repo operations to the overnight facility on the days they occurred; the correct source for the ON RRP input is `api/rp/results/search.json?startDate=..&endDate=..&operationType=reverserepo` (the `operationType` filter is not honoured: Repo rows come back too), filtered client-side to `operationType == "Reverse Repo"` and `term == "Overnight"`. (2) The PBOC Chinese site does **not** hold a Balance Sheet of Monetary Authority table for every year: the balance-sheet links sampled for 2003, 2005, 2007 and 2013 return HTTP 404, while 2008, 2016, 2021, 2025 and 2026 return the table. Money Supply (M2) tables were found and parsed for 2003 (inside the monetary survey), 2005, 2007, 2008, 2013, 2016, 2021, 2025 and 2026. BIS `WS_CBTA` holds China total assets monthly from 1999-12 with no gaps and agrees with the PBOC tables to rounding in every year where both exist (2008, 2016, 2021 compared), so PBOC total assets for the missing years can only come from BIS. That is a source substitution for a pillar input, so D-07 applies: **tell the owner after the census, do not substitute silently**.

Three formula-level findings need a decision before the methodology file is frozen: the first computable print under the K38 inclusive window is 2013-12, not 2014-01 (Section 4.1); the ON RRP input must be a **Wednesday stock built from operation and maturity dates**, not an average over operation days, because pre-2013-09 operations are sparse (a skip-missing average misstates the 2008-09 US leg by 1.8 percent of assets, OBSERVED; Section 3.4); and the proposed "far from 16/15/38/15/16" rule cannot be a bare "any band's moving-block-bootstrap interval excludes the expected share", because on a stationary AR(1) null with 153 prints that rule fires **33 to 73 percent** of the time (OBSERVED in a scratch simulation). The recommended rule is a total-variation distance calibrated against phase-randomised surrogates of the observed pillar signals (false-trigger rate 3.7 to 8.3 percent in the same simulation), with the block-bootstrap intervals reported alongside.

**Primary recommendation:** Run the census plan first against the routes in Section 1 (history pulls into a **new fixture root**, because Phase 0's `test_sources_md.py` requires every sidecar under `tests/fixtures/` to appear in the frozen SOURCES.md call log; Section 8 pitfall 1), tell the owner about the PBOC balance-sheet gaps with the BIS backfill as the proposed path, commit `preregistered.toml` before any index value exists, implement one pandas pipeline plus a plain-Python oracle in parallel from the same written algorithm (Section 4.2), and treat every number in Section 6 as a proposal for the pre-registered file, not a result. Wave order is in Section 9.3.

## Architectural Responsibility Map

This phase is an offline research pipeline, not a multi-tier application; the tiers are processing stages.

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| Fetch and record history (HTTP, redaction, size caps) | Recorder + census scripts (`research/phase0/recorder.py` reused) | Scrub check | Only code allowed to touch the network; the formula must never import it (D-16 import boundary) |
| Parse sources to language-neutral `inputs` CSV | Loader module (I/O allowed) | Phase 0 `parse_pboc.py` (extended by import, not edited) | Keeps source quirks (BOM, gb18030, `null`, blank values) out of the formula |
| Formula (aggregate to growth to pillars to window-local standardise to composite to bands) | Pure library `research/phase1/<non-gli name>/` | Methodology TOML | One implementation; no I/O; takes native-frequency observations (S6) |
| Methodology file, hash, manifest | `methodology/gli-v1.0.toml` + freeze script | tests | Parameters live in the hashed file, not in code |
| Independent check | Test-only plain-Python oracle in `tests/` | none | Goldens must not be generated only by the code under test (C17) |
| G2 statistics (bootstrap, surrogates, diagnostics) | Research module + notebooks | `preregistered.toml` | Rule fixed before first look |
| Evidence for the owner | Executed notebooks + `docs/PROTOTYPE.md` | `docs/DECISIONS.md` | Every number cites a notebook cell |

## Standard Stack

### Core (research dependency group only; nothing enters a service image)
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| pandas | 3.1.1 (uploaded 2026-11-04) | monthly aggregation, rolling windows, growth | named in the brief and STACK.md; cp313 manylinux x86_64 and aarch64 wheels present [OBSERVED: PyPI JSON] |
| numpy | 2.5.5 (2026-11-15) | vector maths, `sliding_window_view`, FFT for surrogates | requires Python >=3.12; cp313 manylinux x86_64 and aarch64 wheels present [OBSERVED: PyPI JSON] |
| matplotlib | 3.11.2 (2026-09-11) | charts for the G2 document only | research extra only; cp313 wheels present [OBSERVED: PyPI JSON] |
| nbformat | 5.11.1 (2026-08-17) | read/write `.ipynb`, deterministic cell ids | needed by nbclient [OBSERVED] |
| nbclient | 0.11.0 (2026-06-05) | non-interactive notebook execution in a test | minimal executor; avoids the `jupyter` metapackage [OBSERVED] |
| ipykernel | 7.4.0 (2026-09-29) | the `python3` kernel nbclient launches | provides the kernelspec; pulled in 46 packages in total with the others [OBSERVED: throwaway env] |
| pytest | 9.2.0 (already in the group) | tests | existing pin |

`httpx==0.28.1` stays in the group for the recorder (D-12 uses `httpx`, `parity=False`); `httpx2` stays because `research/phase0/clients.py` imports both.

### Supporting
| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| `tomllib` (stdlib, Python 3.11+) | n/a | read the methodology and pre-registered TOML | always; it is read-only, so the files are written by hand (they are frozen artefacts with comments) |
| `hashlib`, `json`, `csv`, `math`, `random`, `statistics`, `datetime` (stdlib) | n/a | hashing, golden I/O, `math.erf`, oracle, seeded stdlib RNG | oracle and bootstrap use only these |

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| `nbclient` + `ipykernel` | `jupyter` 1.1.1 metapackage (2024-08-30), `nbconvert` 7.17.2 | pulls the whole Jupyter application stack; nothing here needs it. Use `nbconvert` only if an HTML export is wanted (not required by D-22) |
| numpy RNG for the bootstrap | stdlib `random.Random(seed).random()` | numpy `Generator` stream stability across releases is RECALLED to be conditional; the stdlib `random()` stream is documented stable, so bootstrap results are reproducible across versions and architectures |
| scipy / statsmodels | none | not needed in this phase: `Phi` is `math.erf`, bootstrap and FFT surrogates are 15 lines of numpy. `statsmodels` is allowed in the research extra but first needed by Phase 3 (HAC errors) |

**Installation (do not run during research; the executor does it with a lockfile update):**
```bash
uv add --group research pandas==3.1.1 numpy==2.5.5 matplotlib==3.11.2 nbformat==5.11.1 nbclient==0.11.0 ipykernel==7.4.0
```
`uv add` inside the repository was **not** run (instruction). A throwaway `uv run --no-project --python 3.13 --with pandas==3.1.1 --with numpy==2.5.5 --with matplotlib==3.11.2 --with nbclient==0.11.0 --with nbformat==5.11.1 --with ipykernel==7.4.0 python -I ...` resolved and installed 46 packages in a few seconds through the proxy, so PyPI access for `uv add` is OBSERVED to work (it printed only a deprecation warning for the `UV_NATIVE_TLS` variable).

**Version verification:** read from `https://pypi.org/pypi/<pkg>/json` today (OBSERVED); version and first-upload dates are in the audit table.

## Package Legitimacy Audit

`gsd-tools query package-legitimacy check --ecosystem pypi pandas numpy matplotlib nbformat nbclient ipykernel` returned **SUS for all six** (OBSERVED). The reasons are heuristic artefacts: `too-new` (pandas, numpy) reflects the upload date of the *latest release*, not package age; `unknown-downloads` and `no-repository` reflect PyPI exposing no download counts or repository field in the data the seam reads. First-upload dates and release counts from the PyPI JSON API (OBSERVED) are below. All six are named by the owner in CONTEXT D-21 or the brief/STACK, so they are not discovered via web search.

| Package | Registry | Age (first upload) | Releases | Source repo (PyPI project URLs) | Verdict (seam) | Disposition |
|---------|----------|--------------------|----------|----------------------------------|----------------|-------------|
| pandas | PyPI | 2009-12-25 | 121 | pandas.pydata.org docs/changelog | SUS (too-new, unknown-downloads, no-repository) | Approved by owner decision D-21; pin exact version; planner adds one lock-diff review step, not a per-package checkpoint |
| numpy | PyPI | 2006-12-02 | 153 | numpy.org | SUS (same) | same |
| matplotlib | PyPI | 2006-01-09 | 143 | github.com/matplotlib/matplotlib | SUS (unknown-downloads) | same |
| nbformat | PyPI | 2015-07-02 | 43 | github.com/jupyter/nbformat | SUS (unknown-downloads) | same |
| nbclient | PyPI | 2020-02-11 | 46 | nbclient.readthedocs.io, jupyter.org | SUS (unknown-downloads) | same |
| ipykernel | PyPI | 2015-07-14 | 147 | ipython.org | SUS (unknown-downloads) | same |

**Packages removed due to SLOP verdict:** none. **Packages flagged SUS:** all six, as heuristic false positives; the planner must still put a `checkpoint:human-verify` (a single one covering the `uv.lock` diff, listing the six names and versions) before the first `uv add`, to satisfy the gate literally. No `postinstall` scripts exist for PyPI wheels.

## 1. Full-history access, per input (K37 publisher-value rule)

All URLs below were fetched today from the build container. "Rows" are data rows. Missing values in `fredgraph.csv` are **empty fields** (e.g. `2025-01-01,`), whereas the Phase 1 FRED v2 JSON used `"."`; the loader must treat both as missing (OBSERVED: 282 empty values in DEXUSEU, zero `.`).

### 1.1 FRED public-domain series (current vintage, key-free)

| Input | URL (key-free) | One request gives full history? | Size / rows (OBSERVED) | First, last | Copyright tag |
|-------|----------------|-------------------------------|------------------------|-------------|----------------|
| WALCL | `https://fred.stlouisfed.org/graph/fredgraph.csv?id=WALCL` | yes | 23,434 B, 1,248 rows | 2002-12-18 (719542) to 2026-11-11 (6758867) | public domain: citation requested [OBSERVED: `tests/fixtures/fred/v2_rel20_walcl_recent.json` `copyright_id`] |
| WDTGAL, M2NS | same shape, `id=WDTGAL` / `id=M2NS` | yes (same route; **not fetched today**, shape inferred from WALCL) | not measured | Phase 1: 2002-12-18 to 2026-11-11; 1959-01 to 2026-09 | public domain: citation requested [OBSERVED: v2 fixtures] |
| DEXUSEU | `...fredgraph.csv?id=DEXUSEU` | yes | 129,193 B, 7,270 rows, 282 empty | 1999-01-04 (1.1812) to 2026-11-13 (1.1034) | public domain: citation requested [OBSERVED: v2 fixture] |
| DEXJPUS | `...id=DEXJPUS` | yes | 257,429 B, 14,003 non-missing | 1971-01-04 to 2026-11-13 | public domain: citation requested [OBSERVED] |
| DEXCHUS | `...id=DEXCHUS` | yes | 212,311 B, 11,449 non-missing | 1981-01-02 to 2026-11-13 | public domain: citation requested [OBSERVED] |
| DEXUSUK, DEXCAUS, DEXSDUS, DEXSZUS | same shape | yes (not fetched today) | not measured | Phase 1 `first` windows show start 1999-01 or earlier | public domain: citation requested [OBSERVED: v2 fixtures] |
| **DTWEXBGS** (optional variant) | `...fredgraph.csv?id=DTWEXBGS` | yes | 105,121 B, 5,445 rows | **2006-01-02 (101.4155)** to 2026-11-13 (122.6503), daily | public domain: citation requested [OBSERVED: series page keywords; I fetched `https://fred.stlouisfed.org/series/DTWEXBGS`, title "Nominal Broad U.S. Dollar Index"] |

`cosd=`/`coed=` are optional and were not needed; the Phase 1 fixture `fredgraph_walcl_current.csv` shows `cosd=2026-10-01` works (OBSERVED, fixture URL). Header is `observation_date,<ID>`; content type `application/csv`.

**Direction (OBSERVED, fixtures + Fed page):** DEXUSEU and DEXUSUK are US dollars per unit; DEXJPUS, DEXCHUS, DEXCAUS, DEXSDUS, DEXSZUS are units per US dollar.

**DTWEXBGS consequence (OBSERVED arithmetic):** it starts 2006-01, so growth exists from 2007-01 and the first 120-month window ends 2016-12. The robustness variant can only report prints from 2017-01; compare it with the baseline on the same months only.

### 1.2 ON RRP from the NY Fed (replacement for `RRPONTSYD`)

- **Use:** `https://markets.newyorkfed.org/api/rp/results/search.json?startDate=2003-01-01&endDate=2026-11-16&operationType=reverserepo` [OBSERVED: HTTP 200, 6,756,752 bytes, JSON `{"repo":{"operations":[...]}}`]. **Exceeds the recorder's 5,000,000-byte default `max_bytes`**: pass `max_bytes=10_000_000` or window it (per year is about 0.1 to 0.4 MB, the 2014-12 month alone is 26 KB).
- **No range cap observed.** One request returned 23 years. The earlier-phase route `.../reverserepo/propositions/search.json?startDate&endDate` also returned everything (1,371,996 bytes, 3,439 operations).
- **`operationType=reverserepo` is not honoured:** the 7,588 rows hold 4,149 `Repo` and 3,439 `Reverse Repo` operations. Filter on `operationType == "Reverse Repo"` [OBSERVED].
- **Fields per operation (OBSERVED):** `operationId, auctionStatus, operationDate, settlementDate, maturityDate, operationType, operationMethod, settlementType, termCalenderDays, term, closeTime, note, lastUpdated, participatingCpty, acceptedCpty, totalAmtSubmitted, totalAmtAccepted, details, propositions`. The `propositions` endpoint lacks `term` and `maturityDate`.
- **Units: whole US dollars** (`totalAmtAccepted: 182000000` on 2026-11-16), so FRED's 0.182 (billions) equals 182000000 / 1e9 [OBSERVED]. WALCL is in millions: scale factors must be in the methodology file (K38 S4).
- **Overnight versus term:** among 3,439 reverse-repo operations, 3,395 are `term == "Overnight"` and **44 are `term == "Term"`** (2009-12-08 to 2019-11-19; 13 in 2015). On 2014-12-08 the operations were a 28-day term operation of 50,000,000,000 and an overnight one of 104,199,000,000: the propositions-based daily total (154,199,000,000) is wrong for the ON RRP input; the overnight-only total (104,199,000,000) is right [OBSERVED]. `termCalenderDays` is 1, 2 or 3 for overnight operations placed before weekends and holidays.
- **History start:** the API returns operations from 2003-01-02 (any type); the first **Reverse Repo** operation is 2003-02-07 (2,500,000,000) [OBSERVED], the same date and value as FRED `RRPONTSYD` first observation (2.5 billions; `tests/fixtures/fred/v2_rel379_rrpontsyd_first.json`).
- **Sparse before late 2013 (OBSERVED, distinct operation dates per year):** 2003 10, 2004 2, 2007 4, 2008 55, 2009 3, 2010 2, 2011 6, 2012 4, 2013 76, then 249 to 251 per year from 2014. Most months before 2013-09 have **no** operation.
- **Multiple operations on one date:** 42 dates (for example 2014-12-08 term plus overnight; 2025-01-24 two operations). Always sum overnight operations per date.
- **Cross-check against the FRED mirror on overlapping recorded dates (OBSERVED, exact):** FRED `RRPONTSYD` 2026-11-09 0.252, 11-10 0.152, 11-12 0.25, 11-13 0.325, 11-16 0.182 equal NY Fed overnight sums 252000000, 152000000, 250000000, 325000000, 182000000; FRED prints `.` on 2026-11-11 and 2003-02-10, 2003-02-11, and the NY Fed has no operation on those dates. FRED does not zero-fill either.
- **Do not fetch the whole mirror to cross-check**: the K37 rule keeps the copyright-tagged mirror out of the goldens; the existing Phase 1 fixtures are the allowed cross-check.
- **A failed probe to record:** `.../reverserepo/all/results/search.json?startDate=..&endDate=..` returned **HTTP 400, empty body** (OBSERVED). Do not use it.

How to build the Wednesday series: Section 5.1 (with the code).

### 1.3 ECB Data API

| Input | URL (OBSERVED, HTTP 200) | Size / rows | First, last | Notes |
|-------|--------------------------|-------------|-------------|-------|
| Eurosystem assets | `https://data-api.ecb.europa.eu/service/data/ILM/W.U2.C.T000000.Z5.Z01?startPeriod=2002-W01&format=csvdata` | 390,807 B, 1,298 rows | 2002-W01 (Fri 2002-01-04, 899232) to 2026-W46 (Fri 2026-11-13, 5906258) | `startPeriod` accepts an ISO week; omit it for the series start (Phase 1: `1998-W53` = Friday 1999-01-01, 697160). All `OBS_STATUS=A`; zero blank values; **every week is exactly 7 days after the previous one** (no gaps, Friday 2002-01-04 to 2026-11-13 via `date.fromisocalendar(y, w, 5)`). `UNIT=EUR`, `UNIT_MULT=6` (millions). |
| Euro area M2 | `https://data-api.ecb.europa.eu/service/data/BSI/M.U2.N.V.M20.X.1.U2.2300.Z01.E?startPeriod=2002-01&format=csvdata` | 158,764 B, 297 rows | 2002-01 (4655663) to 2026-09 (16505676.056411391) | 296 rows `A`, one `P` (2026-09 provisional); `UNIT_MULT=6`; values carry decimals (not integers). Series itself starts 1980-01. |
| ECB reference rates (flash/nowcast FX) | `https://data-api.ecb.europa.eu/service/data/EXR/D.USD+JPY+GBP+CAD+SEK+CHF+CNY.EUR.SP00.A?startPeriod=2025-10-01&endPeriod=2026-02-28&format=csvdata&detail=dataonly` | 41,962 B, 735 rows | first row 2025-10-01 | `detail=dataonly` cuts columns to `KEY,FREQ,CURRENCY,CURRENCY_DENOM,EXR_TYPE,EXR_SUFFIX,TIME_PERIOD,OBS_VALUE`. Quote: foreign currency per 1 EUR. USD-per-unit cross rates: EURUSD = USD per EUR; USDJPY = JPY / USD; GBPUSD = USD / GBP; USDCAD = CAD / USD; USDSEK = SEK / USD; USDCHF = CHF / USD (each = the two per-EUR quotes divided). Fixing time 2.15 pm C.E.T. (Phase 1 `TITLE_COMPL`). |

- **ISO-week handling:** `datetime.date.fromisocalendar(year, week, 5)` gives the Friday for every one of the 1,298 rows (OBSERVED). Do not use `strptime('%G-W%V-%u')` ad hoc; use one tested function.
- **Enlargement steps (OBSERVED, scratch computation from the full pulls; not a conclusion about breaks):** euro area M2 monthly log change at 2015-01 +0.00446, 2023-01 -0.00691, 2026-01 +0.00039 (the series' mean monthly log change is 0.00428, sd 0.0057, so none is distinguishable from ordinary months); Eurosystem assets weekly log change +0.03012 in the week of 2015-01-02 then -0.02152, +0.00154 at 2023-01-06, +0.02529 at 2026-01-02 then -0.00483. The January 2015 and January 2026 weekly jumps reverse the next week, which looks like year-end balance-sheet movement rather than a composition step. The census notebook should report these as measured, not as confirmed breaks.
- **ECB terms (DOCUMENTED, Phase 1 `SOURCES.md` § Terms):** free use if the ECB is cited and modification is stated explicitly; D-03 carries this.

### 1.4 Bank of Japan API

- **Total assets:** `https://www.stat-search.boj.or.jp/api/v1/getDataCode?format=csv&lang=en&db=BS01&code=MABJMTA&startDate=200301&endDate=202610` [OBSERVED: 200, 46,378 B, 286 months 2003-01 (1245386) to 2026-10 (6261882), unit `100 million yen`, `LAST_UPDATE` 20261105].
- **M2:** `...db=MD02&code=MAM1NAM2M2MO&startDate=200301&endDate=202610` [OBSERVED: 200, 33,602 B]. **The value text for 2003-01, 2003-02, 2003-03 is the literal `null`** (not empty); 2003-04 is 6767067, 2003-05 6770869, 2003-06 6777550; 2026-10 is 12913808; `LAST_UPDATE` 20261111.
- **Per-call caps and pagination:** none was reached. Each response carries a header block (`STATUS,200` ... `NEXTPOSITION,` empty); 286 data points per series are returned whole. The documented cap (a per-call series/data count with `STARTPOSITION`/`NEXTPOSITION` paging) was not hit and is RECALLED, not observed. Always parse `NEXTPOSITION` and fail if it is non-empty.
- **Response layout (OBSERVED):** ten metadata lines, a header row `SERIES_CODE,NAME_OF_TIME_SERIES,UNIT,FREQUENCY,CATEGORY,LAST_UPDATE,SURVEY_DATES,VALUES`, then one row per month (`SURVEY_DATES` is `YYYYMM`). Always send `lang=en` (Phase 1: the default is Japanese Shift_JIS).
- **K33 variant (M2 plus CDs, discontinued):** `MAMS3ANM2C` values for 2003-01 to 2003-06 are already in the repository: `tests/fixtures/boj/data_md02_m2cds_start.csv` = 6756623, 6714952, 6740837, 6795761, 6802107, 6809617 (OBSERVED, fixture and `SOURCES.md` § BOJ). **No new request is needed** for the three variant months unless the census wants the file re-recorded under the new fixture root (1 request, recommended so the inputs have one provenance route).
- **Time basis (DOCUMENTED, `SOURCES.md` K33):** BOJ total assets month-end; BOJ M2 monthly average.
- **BOJ terms (DOCUMENTED, K29):** credit line and notification duties; D-03 carries the credit line.

### 1.5 PBOC Chinese-site tables (the key risk)

**Index structure (OBSERVED, `tests/fixtures/pboc/cn_stats_years.html` parsed with the Phase 0 link extractor, plus the pages fetched today).** The year list at `https://www.pbc.gov.cn/diaochatongjisi/116219/116319/index.html` links one bucket per year, 1999 to 2026 ("YYYY年统计数据"). Bucket URLs:

| Years | Year bucket (path under `/diaochatongjisi/116219/116319/`) | Money-and-banking page | Table links |
|-------|---------------------------------------------------------|--------------------------|--------------|
| 2026 | `2026ntjsj/` (slug) | `2026ntjsj/hbtjgl/` ("货币统计概览") | `/diaochatongjisi/attachDir/2026/MM/<id>.htm` |
| 2025 | `5570903/` | `5570903/5570886/` | `attachDir/2025|2026/..` |
| 2024 / 2023 / 2022 / 2021 / 2020 / 2019 | `5225358/`, `4780803/`, `4458449/`, `4184109/`, `3959050/`, `3750274/` | `5225358/5225360/`, `4780803/4780805/`, `4458449/4458451/`, `4184109/4184111/`, `3959050/3959052/`, `3750274/3750284/` | attachDir (2021 listing: tables at `attachDir/2025/11/...`) |
| 2018, 2017 | `3471721/`, `3245697/` | `3471721/3471760/`, `3245697/3245856/` | not fetched |
| 2016 | `3013637/` | `3013637/3013641/` | `/diaochatongjisi/fileDir/resource/cms/2017/01/<id>.htm` |
| 2015, 2014 | `2161324/`, `116348/` | `2161324/2161340/`, `116348/116422/` | not fetched |
| 2013 | `116351/` | `116351/116453/` | `http://www.pbc.gov.cn/eportal/fileDir/defaultCurSite/resource/cms/2015/07/2013s0N.htm` |
| 2012, 2011, 2010, 2009 | `116354/`, `116357/`, `116360/`, `116363/` | `116354/116484/`, `116357/116511/`, `116360/116537/`, `116363/116563/` | not fetched |
| 2008 | `116366/` | `116366/116589/` | `.../2015/07/2008S0N.htm` |
| **2007, 2006, 2005, 2004, 2003** | `116369/`, `116372/`, `116375/`, `116378/`, `116381/` | **none: the year page itself lists the tables** | `.../2015/07/2007S0N.htm` etc. |
| 2002, 2001, 2000, 1999 | `116384/`, `116387/`, `116390/`, `116393/` | not needed | not needed |

(The 2025/2026 year pages have 12 monthly `.xls` links plus the annual `.htm`; the annual `.htm` holds all twelve month columns of that year.)

**Findings from the tables fetched today (all HTTP 200 unless noted; OBSERVED):**

| Year | Table | Result |
|------|-------|--------|
| 2003 | Balance Sheet (`2003S2.htm`) | **HTTP 404** (the link is on the year page) |
| 2003 | Monetary survey `货币概览` (`2003S3.htm`) | 200, 54,302 B; row `货币和准货币 Money & Quasi money` (one bilingual cell, no "(M2)"); Jan 188918.38 ... Dec 219226.81 (100 million yuan) |
| 2005 | Balance Sheet (`2005S2.htm`) | **HTTP 404** |
| 2005 | `货币供应量` (`2005S14.htm`) | 200; M2 Jan 257708.47 ... Dec 298755.48; parses with the Phase 0 `parse_table` |
| 2007 | Balance Sheet (`2007S04.htm`, two attempts) | **HTTP 404** |
| 2007 | `货币供应量表` (`2007S07.htm`) | 200; M2 Jan 351498.77 ... Dec 403401.30; parses |
| 2008 | Balance Sheet (`2008S04.htm`) | 200, 62,233 B; `总资产 Total Assets` Jan 174462.87 ... Dec 207095.99; **Phase 0 `parse_table` raises** (header cell is `报表项目 Items`, not `项目 ...`) |
| 2008 | `货币供应量表` (`2008S07.htm`) | 200; M2 Jan 417846.17 ... Dec 475166.60; parses |
| 2013 | Balance Sheet (`2013s04.htm`) | **HTTP 404** |
| 2013 | `货币供应量表` (`2013s07.htm`) | 200; M2 Jan 992129.25 ... Dec 1106524.98; parses |
| 2016 | both | 200; Total Assets Jan 337038.84 ... Dec 343711.59; M2 Jan 1416319.55 ... Dec 1550066.67; parse |
| 2021 | both | 200; Total Assets Jan 389131.46 ... Dec 395702.25; M2 Jan 2213047.33 ... Dec 2382899.56; parse |
| 2025, 2026 | both | in `tests/fixtures/pboc/` (Phase 1); 2026 table latest 2026.10: Total Assets 513769.19, M2 3590550.61 |

**Not fetched (so unknown; the census plan must do them):** the Balance Sheet and Money Supply tables for 2004, 2006, 2009 to 2012, 2014, 2015, 2017 to 2020 and 2022 to 2024, and the Balance Sheet for 2003 to 2007 beyond the three dead links seen. M2 was parsed for 2003, 2005, 2007, 2008, 2013, 2016, 2021, 2025 and 2026 (nine of 24 years). **Pattern so far for the balance sheet: dead (404) for 2003, 2005, 2007, 2013; live for 2008, 2016, 2021, 2025, 2026.** Treat "Balance Sheet of Monetary Authority exists on the Chinese site for every year" as false and plan for per-year gaps.

**What differs by year (OBSERVED unless stated):**
- **Format:** one HTML table per year with twelve `YYYY.MM` columns, one row per item, in every year fetched. Both pre-2015 pages and attachDir pages are "Excel Save as HTML".
- **Encoding:** `/eportal/fileDir/defaultCurSite/resource/cms/2015/07/*.htm` files are **UTF-8 with a byte-order mark** (`file`: "UTF-8 (with BOM)", `<meta charset=utf-8>`). The Phase 0 `decode_attachment` (gb18030) raises `UnicodeDecodeError` on them. The 2016 `fileDir/resource/cms/2017/01` and the 2021, 2025, 2026 `attachDir` files decode with gb18030 and parse. A decoder must: if bytes start with `EF BB BF` use `utf-8-sig`, else `gb18030`.
- **Header cell:** `项目 Item` (Money Supply every year; Balance Sheet 2016, 2021, 2025, 2026) versus **`报表项目 Items`** (2003 monetary survey, 2008 Balance Sheet). `parse_table` requires the first cell to start with `项目`.
- **Row labels:** Balance sheet `总资产 Total Assets` (one bilingual cell) in 2008, 2016, 2021, 2025, 2026. M2 `货币和准货币（M2）` in one cell with the English `Money & Quasi-money` in the **next row** (2005, 2007, 2008, 2013, 2016, 2021, 2025, 2026); in 2003 it is one bilingual cell `货币和准货币 Money & Quasi money` in the monetary survey. `money_supply_m2` in Phase 0 fails closed on the 2003 form.
- **Units:** `单位：亿元人民币` / `Unit: 100 Million Yuan` (balance sheets, Money Supply `Unit:100 Million Yuan`); 2005 prints `单位：人民币亿元`; 2003 `单位：亿元` / `Unit: 100 million yuan` (lower-case "million"). Match case-insensitively on `100 million`.
- **Link discovery has two page formats and three path schemes.** 2015 to 2026 listings put the title in `<div class="titp20">货币当局资产负债表<br />Balance Sheet of Monetary Authority</div>` followed by three anchors with text `htm`, `xls`, `pdf` (2021 listing: eight tables each; the first `.htm` after the title is the table). 2003 to 2013 listings anchor the Chinese table name directly (`货币当局资产负债表` linking to `.../2013s04.htm`). Path schemes: (a) absolute **`http://www.pbc.gov.cn/eportal/fileDir/defaultCurSite/resource/cms/2015/07/<YYYY>S0N.htm`** (2003 to 2013; note lower-case `s` in 2013, and 2003/2005 use `S2`, `S14` numbering), (b) `/diaochatongjisi/fileDir/resource/cms/<YYYY+1>/<MM>/<id>.htm` (2016), (c) `/diaochatongjisi/attachDir/<YYYY>/<MM>/<id>.htm` (2021 to 2026).
- **The `http://` scheme fails here:** `curl http://www.pbc.gov.cn/...` answered "Could not resolve host" through the proxy; the same path over `https://` works. The discovered links must be rewritten to `https`.
- **`allowed_pbc_url` rejects the old path:** it allows only prefixes `/diaochatongjisi/` and `/en/3688247/`; the 2003 to 2013 tables live under `/eportal/fileDir/defaultCurSite/resource/cms/`. Extend the allowlist (in a new Phase 1 module that imports Phase 0, do not edit Phase 0) with that one prefix and keep https-only, host-exact, no userinfo, no `..`.
- **Dead links return a 146-byte nginx 404 page** (`<title>404 Not Found</title>`), not an error: the census must treat `status != 200` or a body without a table as "missing", never as zero.
- **Fragility seen once:** `Connection reset by peer` on one request; the recorder retries transport errors up to three times with 2 s then 4 s waits.

**Definition notes printed on the tables (OBSERVED, row text):**
- M2, 2013 and 2016 tables: "自2011年10月起，货币供应量已包括住房公积金中心存款和非存款类金融机构在存款类金融机构的存款" (from October 2011 money supply includes housing provident fund centre deposits and non-bank financial institutions' deposits in depository institutions). A **level step in M2 at 2011-10** sits inside the window of every print from 2014-01 until about 2021-09; 2013 table note 2 says the table holds "正式数" (final figures).
- M2, 2021 table: from January 2018 the money-market-fund component is measured differently (a note with the revised 2017 monthly M2 growth rates follows). The tables carry no restated levels.
- Balance sheet, 2021 table: from 2017 RMB accounts with international financial organisations are net; August 2021 the SDR allocation added 2679 hundred million yuan (267.9 billion RMB, as the note prints it) to "Other Foreign Assets" at the end of August, which is about 0.7 percent of the roughly 380,000 hundred million yuan of total assets (arithmetic on the table values); the census should report the note and the month-to-month change, not infer the effect. The new M1 definition note (2025) and the December 2022 e-CNY amount note are from Phase 1 (`SOURCES.md` § PBOC) and were not re-observed today.
- No note about total-asset time basis exists on any table; month-end rests on BIS (Phase 1, K33).

### 1.6 BIS `WS_CBTA` (China total assets, backfill and audit)

- `https://stats.bis.org/api/v2/data/dataflow/BIS/WS_CBTA/1.0/M.CN.B.XDC.CNY.N?format=csv` [OBSERVED: 200, 214,881 B, **319 monthly rows 1999-12 (3534.98) to 2026-06 (49433.5), no missing month between them**]. `UNIT_MULT=9`: values are **CNY billions**, so multiply by 10 to compare with the PBOC tables (100 million yuan). `COLLECTION=E` (end of period, Phase 1 code list). 2003-01 is 5233.655 (52336.55 in 100 million yuan), 2007-12 is 16913.98, 2008-01 is 17446.287.
- **Agreement with the PBOC tables where both exist (OBSERVED, computed today):** 2008 (Jan to Dec) maximum relative difference 2.2e-16; 2016 1.5e-7 (max absolute 0.05 in 100 million yuan); 2021 1.3e-7 (0.05). That is rounding (BIS reports three decimals in billions). BIS is therefore the same PBOC data for the years compared, month-end basis.
- Ends 2026-06, four months behind the PBOC site, so it can backfill gaps in the PBOC site's history but never feeds the latest months.

### 1.7 Constant-FX `k` (2025 average US-dollar value)

Computed today from the full DEX files (OBSERVED, 250 daily observations in 2025 each; missing days skipped):
- EUR: mean of DEXUSEU over 2025 = **1.130622** USD per EUR.
- JPY: DEXJPUS is yen per dollar. Mean of the daily USD value `1/DEXJPUS` = **0.00669187**; reciprocal of the mean rate (`1/149.56864`) = 0.00668589 (0.09 percent apart).
- CNY: DEXCHUS yuan per dollar. Mean of `1/DEXCHUS` = **0.13914705**; reciprocal of the mean rate (`1/7.187543`) = 0.1391296 (0.13 percent apart).
- **Rule to pin in the methodology file:** `k` = arithmetic mean over calendar 2025 of the daily USD value of one unit of the currency, taking the USD value as `rate` for DEXUSEU/DEXUSUK and `1/rate` for the five units-per-dollar series, days with an empty value skipped. This is the literal reading of "average 2025 USD value", and the file should record the evidence range (first and last 2025 date used) and the count (250). The file stores the numbers to full precision; a test recomputes them from the committed DEX files and compares at 1e-12 relative.
- Recomputing with the reciprocal-of-mean variant changes only the relative scale of Japan and China inside R and M by 0.1 percent; report it as a note, not a variant.

## 2. Request budget (D-12 cap 300)

Estimate for a clean full-history pull (recorder, `parity=False`, 2 s per host):

| Source | Requests | Notes |
|--------|----------|-------|
| FRED `fredgraph.csv` | 11 (WALCL, WDTGAL, M2NS, 7 DEX series; +1 for DTWEXBGS = 12; +1 if the DTWEXBGS series page is recorded for the copyright tag) | 12 to 13; all one request per series |
| NY Fed | 1 (full range, `max_bytes` 10 MB) or 3 windows (2003 to 2013, 2014 to 2020, 2021 to 2026) | take 3 as the budget |
| ECB | ILM 1, BSI 1, EXR for the flash and nowcast case windows 2 to 3 | 5 |
| BOJ | BS01 1, MD02 M2 1, `MAMS3ANM2C` 1 (optional) | 3 |
| BIS | 1 | |
| PBOC | year list + data index 2; year pages 2003 to 2007 = 5; money-and-banking listings 2008 to 2026 = 19; Balance Sheet tables 2008 to 2026 = 19 (reuse the Phase 1 2025 and 2026 tables, refresh 2026 = 1); Money Supply tables 2003 to 2026 = 24; retries for resets | **about 70 to 75, budget 85** |
| **Total** | **about 105 to 110** | budget 130; the cap of 300 is not at risk |

**Per-year pages needed (PBOC):** yes, one listing page per year and one page per table per year; every PBOC request goes to one host at 2 s each, so the PBOC part alone takes about 3 minutes of paced time. **Windows needed (NY Fed):** none required by the API; only the recorder cap forces windows (or raise `max_bytes`). FRED request volume is 12 to 13 against an open K30; the Phase 1 total was about 96.

## 3. Aggregation semantics (S2): one frozen rule and the D-10 variant

### 3.1 Recommended frozen rule (per input, written in the methodology file as `agg` plus `agg_note`)

| Input | Native observation | Monthly value (frozen) | Why |
|-------|--------------------|------------------------|-----|
| WALCL, WDTGAL | Wednesday level, weekly | mean of the Wednesday observations whose date falls in the calendar month (4 or 5 values) | matches the report's "calendar-month averages"; every month has at least four Wednesdays, so no minimum-count problem |
| ON RRP | **overnight stock on each Wednesday**, built from operations (Section 5.1) | mean of the Wednesday stocks in the month | same Wednesday dating as WALCL and WDTGAL (they are all H.4.1 Wednesday levels), so `F_m = mean(WALCL) - mean(WDTGAL) - mean(RRP)` equals the mean of the weekly net-liquidity values; zero when no overnight operation is outstanding |
| Eurosystem assets | Friday position by ISO week | mean of the Fridays (by their calendar date) in the month | the weekly statement is a Friday position; 4 or 5 per month |
| EUR/JPY/CNY/other FX (H.10) | daily, empty on US holidays | for the dollar index: compute the daily synthetic index on days where all six rates exist, then take the arithmetic mean of the daily index within the month; for `k` use the 2025 rule in 1.7 | the report lists `D` itself as a calendar-month average; compute-then-average and average-then-compute differ (geometric versus arithmetic, PITFALLS C10), so one is pinned. Minimum 15 usable days per month, otherwise the month is missing (flag, no fill) |
| Euro area M2, BOJ assets, China M2, PBOC assets | month-end stock | the published value of the month | each input's publisher states the basis (Phase 1 K33) |
| US M2, Japan M2 | monthly average | the published value | same |

No forward fill, no interpolation. A month with fewer observations than its minimum, or whose last expected observation has not been published, is missing and makes every window containing it incomplete (Section 4.1).

### 3.2 4-week versus 5-week months, holidays, partial months

- The mean is over observations, not over weeks of equal calendar weight, so a 5-Wednesday month averages five values. TGA swings of $100 to 200 bn at tax dates make a 5-week month differ from a 4-week one by up to a few percent of the TGA but about 0.1 to 0.3 percent of F; this is accepted noise, not tuned. [RECALLED magnitude; the census notebook should measure the sd of month-to-month changes of F with 4 and 5 Wednesdays.]
- A month ends with the last Wednesday or Friday on or before month end. For official prints this is always complete because prints are made about four weeks after month end. For the history, the **last month is the last month in which every input has a value**: as of 2026-11-17 that is **2026-09** (US M2 latest 2026-09, euro area M2 latest 2026-09 provisional; October is out for China, Japan, BOJ assets only). 2014-01 to 2026-09 is **153 prints** [OBSERVED arithmetic: 144 + 9].
- Holidays: Wednesday holidays still have a WALCL and WDTGAL value (Veterans Day 2026-11-11 has WALCL 6758867 and WDTGAL 912134); the RRP stock on that date is the previous day's maturing operation (OBSERVED: stock on 2026-11-11 = 152000000 from the 11-10 operation with maturity 11-12).

### 3.3 Variant for D-10 ("how month-end stocks enter the method")

Frozen: month-end stocks as published. Variant: `mid`, for the four month-end inputs only, the monthly value is the mean of the current and the previous month-end (an average-basis proxy). Pin the first usable month (2003-01 needs the 2002-12 stock; the files hold it: ECB BSI and BOJ BS01 from 2002 or earlier, BIS from 1999-12). For China M2 the 2002-12 value is not on the PBOC site if the 2003 year table starts in 2003.01: the variant's first growth month for China M2 moves one month later, or the table must be extended with the 2002 bucket; decide in the census.

### 3.4 Variant for the ON RRP rule (report-only)

The literal K38 reading "average of operation days, skip missing" is a worthwhile variant because it is what the simple FRED route gives. Effect measured today (OBSERVED, scratch, NY Fed overnight sums, WALCL full history): over 2004-01 to 2014-12 the skip-missing average differs from the Wednesday-stock average by more than 0.5 percent of Fed assets in 4 of 132 months, worst 2008-09 (assets 1.009 tn, Wednesday stock 6.2 bn, skip-missing 24.3 bn, difference 1.79 percent of assets), 2007-04 (0.68), 2008-12 (0.67), 2014-01 (-0.55), 2013-09 (0.48). These months are inside the window of the first prints, so the rule is not cosmetic, but its effect on the headline is small; run it as a variant in the grid.

## 4. Formula details that can silently differ between implementations

### 4.1 Calendar and window arithmetic (decide before the file is frozen)

- Growth `g` needs `L_{t-12}`, so with inputs from 2003-01 the first `g` is 2004-01 (matches the report and D-09).
- K38 S1 uses "the 120 values ending at t", **inclusive of t**. The first window of 120 growth months is 2004-01 to 2013-12, so the **first computable print is 2013-12**, not 2014-01. The report and D-09 pin the first official print at 2014-01, whose window is 2004-02 to 2014-01. Recommendation: pin `first_print = "2014-01"` in the calendar table and treat 2013-12 as a computed warm-up row that is **not** reported as a print (it can sit in the golden `expected_monthly.csv` flagged `official = false`). State this reading in `DECISIONS.md`; D-15's "about 144 prints" is 153 (2014-01 to 2026-09).
- Rule for a window with any missing pillar value: **no print and no short window** (`min_periods = 120`). No interpolation (C18).
- **Japan M2 and the first prints (arithmetic, OBSERVED inputs):** BOJ `MAM1NAM2M2MO` is `null` for 2003-01 to 2003-03 and starts 2003-04, so the 12-month leg and therefore `g(M)` is missing for 2004-01, 2004-02, 2004-03. Window of the 2014-01 print = 2004-02..2014-01 (misses 2 months), 2014-02 print = 2004-03..2014-02 (misses 1), 2014-03 print = 2004-04..2014-03 (complete). **With no splice the first print is 2014-03, and 2014-01 and 2014-02 are not computable.** With the BOJ M2+CDs values for 2003-01..03 (6756623, 6714952, 6740837) every print from 2014-01 is computable.
- Size of the definition step if the M2+CDs values are used (arithmetic on fixture values, OBSERVED): the two BOJ definitions differ by a ratio of 1.00424 at 2003-04 (6795761 against 6767067). The 12-month leg at 2004-01..2004-03 is therefore about 0.4 percentage points low for Japan, and Japan is about 4.5 trillion dollars of `M` at the 2025 rate (6767067 hundred million yen times 0.00669187, arithmetic on observed values), a sizeable but minority share of the four-region sum, so the effect on `g(M)` is of the order 0.5 x 0.0042 x (Japan's share) which is below about 0.001, well under a pillar-2 MAD that is likely of the order 0.01 to 0.03 [RECALLED order of magnitude for the share and the MAD; the census notebook measures both]. Recommendation for the frozen default: **use the M2+CDs values for 2003-01..03 (published numbers, no derived values), flag the three months `definition_step`, and run "no splice" as the variant**. This keeps the report's calendar and is a decision for G2; K33 stays open.
- A **growth-rate link** (scaling the three early values by 6767067/6795761) fabricates numbers no source published; do not use it.

### 4.2 The window-local two-stage algorithm, written once (use verbatim as the oracle and as the spec for the pandas module)

```
inputs: monthly pillar signals x_i[s], i in {1,2,3}, s a month index with no gaps; weights w=(0.40,0.35,0.25); W=120; c=3; K=1.4826
for each month t with s in [t-W+1 .. t] all present for all three pillars:
    for i in 1..3:
        win_i = [x_i[s] for s in t-W+1..t]
        m_i   = median(win_i)                      # even length: mean of the two middle values
        d_i   = median([abs(v - m_i) for v in win_i])   # MAD, unscaled, about the window median
        for s in t-W+1..t:
            z_i[s] = 0 if d_i == 0 else clip((x_i[s] - m_i) / (K * d_i), -c, c)   # flag mad_zero if d_i == 0
    for s in t-W+1..t:
        C[s] = w1*z_1[s] + w2*z_2[s] + w3*z_3[s]    # left to right, clipped z's
    mC = median(C[t-W+1..t]); dC = median(|C[s] - mC|)
    Z[t]     = 0 if dC == 0 else clip((C[t] - mC) / (K * dC), -c, c)               # flag mad_zero if dC == 0
    score[t] = 100 * 0.5 * (1 + erf(Z[t] / sqrt(2)))                                # full precision stored
    pillar sub-score_i[t] = 100 * Phi(z_i[t])      # z_i at s = t, with the current window's median and MAD
```

Notes that decide whether two implementations agree:
- **Every in-window z uses the current window's median and MAD** (not the z values computed at their own earlier windows). The z history of a pillar is the diagonal `z_i[t; window ending t]`; the in-window values for `s < t` are recomputed at each `t` and must never be read as "the history" (look-ahead is impossible because every window ends at `t`, but the picture is easy to misread).
- The current observation `x[t]` **is in its own window** (inclusive); the report's sentence "over the 120 months ending at t" supports it. Pin `window_includes_t = true` in the file and test that flipping it changes the hash.
- 45/35/20 and equal-weight variants use **the same clipped `z_i[s]`** but a **separate second stage**: their own `C_v[s]`, their own median and MAD over the window, their own `Z_v` and score. Pin this; otherwise variants carry the base variant's yardstick.
- Weight sum is checked to be 1 within 1e-12; the sum order is fixed (1, 2, 3).

### 4.3 Numeric conventions to pin in the methodology file (each is a place implementations drift)

| Convention | Pin | What goes wrong otherwise |
|------------|-----|---------------------------|
| Median of an even-length window | mean of the two middle values (`np.median`, `statistics.median`) | `np.percentile` with other interpolation, or `lower`/`higher`, shifts MAD |
| MAD | median of absolute deviations from the window **median**; scale constant `1.4826` applied after; `pandas.Series.mad()` (mean absolute deviation about the mean) was removed in pandas 2.0 [DOCUMENTED: PITFALLS C18], `scipy.stats.median_abs_deviation` defaults to scale 1 | wrong yardstick |
| Plain-z variant | mean and **population** standard deviation (`ddof = 0`) over the window; record `ddof` in the file | pandas `rolling.std` defaults to `ddof=1`, numpy `std` to `ddof=0` |
| Percentile-rank variant | mid-rank percentile of the current value among the `n` in-window values: `(count(v < x_t) + 0.5 * count(v == x_t)) / n`; used in place of `Phi(z)`; second stage uses the same rank on `C` | `pandas.Series.rank(pct=True)` returns `average_rank / n`, which differs by `0.5 / n`; ties are common in clipped series |
| Clip order | `z_i` clipped at +-3, composite built from clipped `z_i`, `Z` clipped at +-3 | clipping only at the end changes `C` |
| MAD zero | `z = 0`, flag `mad_zero`, in stage one per pillar and stage two | division by zero, or a floor that is a silent tuning parameter (D-05) |
| Growth leg arithmetic | `g = 0.5 * (2 * ln(L_t / L_{t-6})) + 0.5 * ln(L_t / L_{t-12})`; write legs as a table (`weight`, `annualisation`, `lag`) = `(0.5, 2, 6)`, `(0.5, 1, 12)`; compute `log(ratio)` not `log(a) - log(b)` | last-bit differences, and variants (6-month only = `(1.0, 2, 6)`, 12-month only = `(1.0, 1, 12)`, 3-month = `(1.0, 4, 3)`) become file edits |
| Rounding | store full precision; the displayed headline is `Decimal(repr(score)).quantize(Decimal("0.1"), ROUND_HALF_EVEN)`; the band is taken from the **unrounded** score | `round()` behaviour differs across languages; a score of 15.96 must not be in "Tightening" by rounding |
| Band boundaries | lower-inclusive: `[0,16)` Crunch, `[16,31)` Tightening, `[31,69)` Neutral, `[69,84)` Expanding, `[84,100]` Abundant | the report says "above 84" and "16-31" without saying which side an exact edge belongs to |
| Expanding window | start fixed at the first growth month (2004-01), length at `t` is `t - 2003-12`, requires at least 120 values | a "from 2003" start would include months with no `g` |
| Windows 60 and 180 | prints exist from 2008-12 (60) and 2018-12 (180) at the earliest; **180 cannot cover 2014 to 2018** | compare variants only on months where both exist and say so |
| `shift` | reindex to a complete monthly `PeriodIndex` first; lags are in months, not rows | silent misalignment (C18) |

### 4.4 Float determinism across x86 and ARM

- Operations that are exact on both: selection (median), subtraction, comparison, clip. Operations that can differ in the last bits: `log`, `erf`, sums. Tolerance `rel 1e-9, abs 1e-12` (the comparator is `abs(a-b) <= abs + rel*abs(b)`) covers them provided no step amplifies by more than about 1e3. The amplifier is the division by `1.4826 * MAD`; the MAD-near-zero flag in D-18 identifies windows where this is large.
- Pin summation order (left to right over pillars 1, 2, 3); the oracle uses the same order. Use `math.erf` for `Phi` in both pandas module (`np.array([math.erf(v) for v in z])`, no scipy) and oracle.
- Compare band and flags exactly; compare the one-decimal headline exactly except within 1e-9 of a rounding boundary (ARCHITECTURE golden format).
- Do not hash any computed float (inputs hash only, ARCHITECTURE "Inputs hash").

## 5. Input constructions that the formula takes as given (S6: inside the frozen aggregation, covered by goldens)

### 5.1 ON RRP as a Wednesday stock

```python
# Source: NY Fed results/search.json fields observed today (operationDate, maturityDate, term, operationType, totalAmtAccepted)
def rrp_stock(ops, day):               # day: ISO date string; ops: filtered overnight reverse-repo operations
    return sum(o["totalAmtAccepted"] for o in ops
               if o["operationDate"] <= day < o["maturityDate"])   # whole dollars
# ops = [o for o in operations if o["operationType"] == "Reverse Repo" and o["term"] == "Overnight"]
```

OBSERVED check: stock on Wednesday 2026-11-11 (no operation that day) = 152000000, from the 2026-11-10 operation with maturity 2026-11-12; stock on Saturday 2026-11-14 = 325000000 (the Friday 11-13 operation, `termCalenderDays` 3). No operation has `maturityDate <= operationDate` (0 of 3,439). Term operations are excluded by definition (D-02: the replacement is for the overnight facility series `RRPONTSYD`).

### 5.2 Dollar pillar construction

- `D_daily = c * EURUSD^-0.576 * USDJPY^0.136 * GBPUSD^-0.119 * USDCAD^0.091 * USDSEK^0.042 * USDCHF^0.036` with EURUSD = DEXUSEU and GBPUSD = DEXUSUK (USD per unit), USDJPY = DEXJPUS, USDCAD = DEXCAUS, USDSEK = DEXSDUS, USDCHF = DEXSZUS (units per USD) [OBSERVED directions; weights from the ICE rulebook text, DOCUMENTED `SOURCES.md` § ICE]. The six weights sum to 1.000 (0.576+0.136+0.119+0.091+0.042+0.036).
- `c = 50.14348112` is K27's visually read constant. It cancels in `g(D)` and in `x3 = -g(D)`; store it in the file with `constant_status = "read visually from an image; not relied on; cancels in log growth"` or store `1.0`; either way no golden value of `x3` or later depends on it. Only a golden `D` level would, so compare growth rates and scores, not `D` levels, or mark the `D` column informational.
- Monthly `D` = arithmetic mean of `D_daily` over days where all six rates exist (Section 3.1).
- Flash and nowcast use ECB reference rates: the six cross rates in 1.3, from the same formula, on days where the ECB publishes all of EUR/USD, JPY, GBP, CAD, SEK, CHF.
- The sign test: scale all six USD-per-unit rates by 1/1.05 (dollar up 5 percent) and check that `x3` decreases and the headline does not increase.

### 5.3 China total assets chain (needs an owner notification, D-07)

- PBOC Chinese-site tables supply the months they cover; where the site has no Balance Sheet (404 for 2003, 2005, 2007, 2013 so far, others unknown), the BIS value times 10 supplies the month. For the **frozen** series the chain is: PBOC table value when present, else BIS. For the **D-10 variant** "BIS-spliced" use BIS for every month up to 2026-06 and the PBOC table for 2026-07 onward. Because the two agree to rounding in the three years compared, the variant will move `x` by far less than the MAD; the census notebook should compare them on all common months before this is stated as a result.
- Record `source_chain` per month in the inputs CSV provenance (`pboc_table` or `bis`), so the golden `inputs.csv` is unambiguous.

### 5.4 Flash, nowcast and degraded cases (D-17): what recorded data can and cannot give

- History is current vintage, so a "past as-of date" case is **pseudo-real-time**: keep each observation only if `observation date + publication lag <= as-of date`, with the lags observed in Phase 1 (`SOURCES.md` § Release calendars): WALCL and WDTGAL 1 day (Thursday for Wednesday), NY Fed operations same day, ECB weekly statement published Tuesday for the preceding Friday (4 days), BOJ assets about 5 days after month end, BOJ M2 about 11, PBOC about 13, ECB M2 and US M2 about 27, H.10 rates the following Monday (3 days after Friday), ECB reference rates the same day. Label these cases "pseudo-real-time, current vintage".
- Report S8 inconsistency honestly: on a first Monday the previous Friday ECB position is not out until Tuesday, so a Flash on Monday 2025-11-03 has ECB Fridays only to 2025-10-24; the mode table must say whether a partial-month average (3 of 4 Fridays) or a carry is used for such inputs. This is an open item for the planner (Open Question 5).
- Fresh-weight share definition to pin: sum of the nominal weights of the pillars whose inputs are all non-carried, or the share of weight carried per input? Not defined by the report; pin one in `[modes.*]` and test it with the synthetic tier.

## 6. Statistics for G2 (numbers to put in `preregistered.toml`, with reasons)

### 6.1 What a simulation on a stationary Gaussian null showed (OBSERVED; scratch scripts `p02r_sim.py`, `p02r_sim2.py`, numpy 2.5.5, seeds 20261117 and 7; `W=120`, `N=153` prints, rolling robust z inclusive of t, clip 3, bands 16/31/69/84; one standardisation stage, not the full two-stage pipeline)

Null band frequencies of a stationary AR(1) series with lag-1 autocorrelation `rho` (1,500 simulated series per row):

| rho | mean freq Crunch / Tight / Neutral / Expand / Abundant | sd of the Crunch share | 95th percentile of total variation distance (TV) | 95th percentile of the largest single-band deviation |
|-----|------------------------------------------------------|------------------------|---------------------------------------|---------------------------------------------|
| 0.0 | .159 .152 .378 .150 .161 | 0.030 | 0.098 | 0.078 |
| 0.5 | .163 .151 .376 .149 .161 | 0.037 | 0.114 | 0.088 |
| 0.8 | .169 .149 .368 .147 .167 | 0.055 | 0.160 | 0.128 |
| 0.9 | .181 .147 .354 .144 .175 | 0.075 | 0.219 | 0.180 |
| 0.95 | .191 .141 .332 .140 .196 | 0.101 | 0.298 | 0.245 |

Two consequences: (1) with persistent signals the expected band shares of a *correctly* behaving index are not 16/15/38/15/16 (outer bands are over-represented because a 120-month window of a persistent series is a noisy yardstick), and (2) 12 years carry almost no power: at `rho = 0.9` the Crunch share has mean 0.181 and sd 0.075, so anything from about 0.03 to 0.33 is within the stationary null's approximate 95 percent range. The G2 document must say "not detectably far", never "the bands are fine".

False-trigger rates (300 simulated series per cell; binomial sd about 0.013):

| rho | "any of 5 bands has its 95% moving-block-bootstrap interval excluding the nominal share", block length 6 / 12 / 24 / 36 | "TV above the 95th percentile of phase-randomised surrogates" |
|-----|------------------------------------------|---------------------------------|
| 0.8 | 0.33 / 0.36 / 0.42 / 0.54 | 0.037 |
| 0.9 | 0.50 / 0.44 / 0.50 / 0.60 | 0.047 |
| 0.95 | 0.68 / 0.58 / 0.63 / 0.73 | 0.083 |

**The bare bootstrap-interval rule is badly miscalibrated** (it tests the observed shares against 16/15/38/15/16, but even a perfectly stationary index does not produce those shares in 12 years, and intervals for five dependent shares are anti-conservative). It must not be the trigger. Block length changes it only slightly.

### 6.2 Proposed pre-registered rules

(a) **Band-frequency trigger ("far").**
- Statistic: `TV = 0.5 * sum_i |f_i - e_i|`, with `f` the realised band shares over the official prints (2014-01 to the last complete month, `N` prints) and `e = (0.16, 0.15, 0.38, 0.15, 0.16)`.
- Null: **multivariate phase-randomised surrogates** of the observed pillar signals `x1, x2, x3` over the same span the prints use (2004-02 to the last complete month, length `119 + N`): FFT each column, multiply by `exp(i*theta_k)` with **the same** uniform random phases `theta_k` for all three columns (theta_0 = 0, and the Nyquist phase 0 when the length is even), inverse FFT. This preserves each pillar's whole autocorrelation function and the cross-correlations, makes them Gaussian and stationary, and the **full pipeline** (window-local standardise, composite, second stage, bands) is run on each surrogate.
- Resamples `S = 2000`; seed fixed; one-sided `alpha = 0.05`. **The G2 band trigger is met iff `TV_obs` exceeds the 95th percentile of the surrogate TVs.** Report the Monte Carlo p-value `(1 + #{TV* >= TV_obs}) / (1 + S)`.
- Calibration check (a test, marked slow): apply the whole procedure to 300 fresh stationary AR(1) series at `rho = 0.5, 0.9` with a fixed seed and require a rejection rate at most 0.09 (the scratch run gave 0.047 at 0.9 with 199 surrogates per series; 0.083 at 0.95).
- Reported alongside, not deciding: moving-block-bootstrap 95 percent intervals for each band share (overlapping blocks of 12 months, resample count 10,000, percentile method, seed fixed); sensitivity at block lengths 6 and 24. **Block length 12** because the 12-month leg of `g` makes the signal dependent by construction at least to lag 12 (neighbouring months share eleven of twelve monthly changes), it is far above `N^(1/3)` of about 5.3 that suits near-independent data, and the scratch results show the choice between 6 and 36 barely moves the rate. State in the file that these intervals are descriptive and anti-conservative.
- Use the stdlib `random.Random(seed).random()` stream for resampling and phases so results do not depend on the numpy release.

(b) **Pillar-correlation trigger.** Pearson `r` between the current-window pillar scores `z1[t]` and `z2[t]` (the diagonal) over the print months. **Trigger met iff `r > 0.80`** (point estimate, strict), with the 95 percent block-bootstrap interval (block 12) reported, and the raw-signal correlation `r(x1, x2)` over the full growth history 2004-01 onward reported with the same interval (D-14b). Report also `r(z1, z3)`, `r(z2, z3)`.

(c) **Effective weights.** Per window ending at `t`: `EW_i = w_i * cov(z_i, C) / var(C)` over the 120 in-window values (population moments); the three sum to 1; report their mean and range over prints against 0.40/0.35/0.25.

(d) **2020 distortion.** For each print month `t` from 2020-03: recompute the median and 1.4826*MAD of each pillar signal over its window **excluding** the months 2020-03 to 2022-12, report the log ratio of scale (with / without) per pillar and the change in the headline when the stage-one and stage-two yardsticks are replaced by those; also the share of each window occupied by the excluded months (up to 46 of 120). The roll-off cliff (about 2030) is outside the data and is reported as not observable.

(e) **MAD flag.** Smallest `1.4826*MAD` over all windows per pillar; share of windows with `1.4826*MAD < 0.002` (0.2 percentage points of blended annualised log growth). The threshold is a **reporting flag**, not a floor applied to the calculation (D-05). State it in the file.

(f) **Clip share.** Fraction of print months with `|z_i[t]| = 3` per pillar, and with `|Z[t]| = 3` (scores 0.135 and 99.865; the displayed headline can show 0.1 and 99.9); also the fraction of in-window `z_i[s]` clipped, over all windows.

(g) **Seasonality.** For each unadjusted M2 series, the six-month leg `2*ln(L_t/L_{t-6})` over its full available growth span: `R2 = SS_between(month-of-year) / SS_total`; list January and February separately for China (Chinese New Year); in the scratch data China M2 moved 3.5 percent from 2007-12 to 2008-01 (OBSERVED, table values 403401.30 and 417846.17), a visible January effect.

(h) **China dominance.** Contribution of each region to `g(M)` and of PBOC to `g(R)` at 2025 FX: `contribution_j = share_j(t-12 level at k) * g_j`; headline with China excluded (set the China terms out of `M` and `R`, recompute everything); report the share of `M` and `R` levels at 2025 FX.

(i) **Robust-versus-plain scale ratio by window end:** `1.4826*MAD / sd` per pillar per window.

(j) **Euro area steps and US M2 reclassification:** report monthly (M2) and weekly (assets) log changes within +-2 months of 2015-01, 2023-01, 2026-01 and, for US M2, 2020-04 to 2020-07; no adjustment applied.

What the research group may use: pandas, numpy, matplotlib, nbclient, nbformat, ipykernel, stdlib. No scipy, no statsmodels in this phase. If the planner wants a cross-check of the FFT surrogate or the AR(1) fit, do it in a test with plain numpy; do not add a dependency.

## 7. Tooling, pandas 3, notebooks

### 7.1 Versions and wheels (OBSERVED, PyPI JSON read today)
Listed in Standard Stack. All of pandas, numpy and matplotlib have manylinux `cp313` x86_64 and aarch64 wheels; the other three are pure Python. Python in the container is 3.13.18 (printed by the throwaway env); `requires-python >=3.12` already matches numpy 2.5.5.

### 7.2 pandas 3.1.1 gotchas for this work (OBSERVED in a throwaway env unless marked)
- Default datetime resolution is **microseconds**: `pd.to_datetime([...]).dtype` is `datetime64[us]`. Mixing with `datetime64[ns]` arrays from numpy can fail or force casts in joins; build every index once from `pd.period_range` / `PeriodIndex("M")` and avoid raw `datetime64`.
- `freq='M'` is gone: `ValueError: 'M' is no longer supported for offsets. Please use 'ME' instead.` Month-end is `'ME'`, month-start `'MS'`. For this work use `PeriodIndex` with freq `M`, which sidesteps both.
- The default string dtype is `str` (`pd.Series(['a','b']).dtype` prints `str`), not `object`; code that tests `dtype == object` breaks.
- Copy-on-write is always on: chained assignment `df[col][mask] = ...` no longer modifies `df`. Setting the `mode.copy_on_write` option emits a deprecation warning (`Pandas4Warning`); do not set it.
- `Series.mad()` does not exist; write MAD as `median(|x - median(x)|)` with numpy.
- For the window-local second stage use `numpy.lib.stride_tricks.sliding_window_view(x, 120)` and axis-1 `np.median` rather than `rolling.apply`; it yields all windows at once and is exact.

### 7.3 Methodology file and hash
- Read with `tomllib.load(open(path, "rb"))`; there is no stdlib TOML writer, so write the file by hand (it is a frozen artefact with comments) and generate nothing from it that needs writing back.
- Hash: SHA-256 of the **bytes** as committed; store `methodology/gli-v1.0.toml.sha256` beside it (`<hex>  gli-v1.0.toml`) and in `tests/golden/gli-v1.0/manifest.json`. Add a repo `.gitattributes` line `methodology/*.toml -text` (and `tests/golden/** -text`) so line-ending normalisation can never change the hash (C17). A test fails if the stored hash differs from the file's, and a mutation test changes each of window, clip, split, blend, one weight in a temp copy and asserts the hash differs and the loader's integrity check rejects it.
- Reading the file does not require a hash module in the formula package: the loader returns `(params_dict, sha256_hex)`; the formula takes the dict.

### 7.4 Making notebooks deterministic, diff-reviewable and re-executable offline (OBSERVED in a throwaway env)
- Run twice with `nbclient.NotebookClient(nb, timeout=..., kernel_name="python3", resources={"metadata": {"path": nb_dir}}, record_timing=False)`. With the defaults, two runs differ in **random cell ids** (`"id": "b10ec18a"` versus `"9266ae63"`) and per-cell `metadata.execution` timings. Fix: assign ids by hand (`cell.id = "c01"`, ...), `record_timing=False`, set `nb.metadata.kernelspec` and strip `nb.metadata.language_info.version` before writing (the kernel's patch version, 3.13.18 here, would change the file on another host).
- Matplotlib: `savefig` of SVG is byte-reproducible only with `matplotlib.rcParams["svg.hashsalt"] = "<fixed>"` **and** `metadata={"Date": None}` (two runs each: default and Date-only gave different hashes between runs, both set gave identical `185a85f01b` twice); PNG with `metadata={"Software": None}` was identical across two runs on the same host. Do not compare image bytes in tests across hosts; commit figures as files and test only the numbers.
- Each notebook ends with a cell that writes `research/phase1/results/<name>.json` (all numbers cited by `docs/PROTOTYPE.md`, one key per cell id). The re-execution test runs the notebook, loads the new JSON and compares with the committed JSON at 1e-9 relative. Outputs in the `.ipynb` are for reading; the JSON is the contract.
- Offline guarantee for the test: (1) static scan of every code cell for `httpx`, `httpx2`, `requests`, `urllib`, `socket`, `recorder`, `clients`; (2) run the kernel with `HTTP_PROXY=HTTPS_PROXY=http://127.0.0.1:9` and no `NO_PROXY` so any outbound call fails; (3) the notebook reads only committed files under `research/phase1/inputs/`.
- The kernel prints `Kernel is running over TCP without encryption` (a harmless warning) and a `MissingIDFieldWarning` if cell ids are absent.
- `uv add --group research` could not be run in the repo (instruction); a throwaway install of the six packages succeeded through the proxy, so it is expected to work. The plan must run `uv lock` and commit `uv.lock`.

## 8. Pitfalls specific to this phase (beyond PITFALLS.md)

1. **New history fixtures break the frozen Phase 0 suite.** `research/phase0/tests/test_sources_md.py` iterates every sidecar under `tests/fixtures/` (`test_every_sidecar_in_call_log` at lines 140 to 148 asserts each sidecar's fixture is in `docs/SOURCES.md`'s generated call log, and `test_summary_fixture_counts_match_the_sidecars` at 241 to 247 asserts the total) and `test_parity.py::test_every_data_family_has_a_parity_record` (lines 53 to 62) fails any family with `call` evidence but no `parity` record (exempt: `ice, terms, validation, pypi, akshare`). D-12 says history goes under `tests/fixtures/<family>/` with `parity=False`; as written that **fails the 316-test Phase 0 gate that CONTEXT says must still pass**. Resolve in Wave 0 before any pull: **recommended: a new root `tests/fixtures_history/<family>/` and `research/phase1/evidence/`** (pass `fixtures_root=` and `evidence_root=` to `Recorder`), extend `scrub_check.py` and the naming and no-returns tests to the new root, and record the deviation from the wording of D-12 in `DECISIONS.md`. The alternative (editing Phase 0 tests and SOURCES.md) rewrites a document the owner approved at G1.
2. **First computable month is 2013-12** under the inclusive window (4.1); a plan that says "first print 2014-01" without stating the warm-up row will produce an off-by-one between notebook and oracle.
3. **Japan M2 without a splice removes the 2014-01 and 2014-02 prints** (4.1); the pre-registered band statistics then have `N = 151`. Run both and report `N` with every statistic.
4. **Unit and scale errors:** NY Fed amounts are dollars, WALCL and WDTGAL millions, M2NS billions, ECB millions of euros, BOJ and PBOC hundred millions, BIS CNY billions. Scale factors belong in the hashed file; add a plausibility test in the loader (`0 < RRP <= WALCL`, `F > 0`, ratios of consecutive months within a band) so a factor-1000 slip fails before any growth is computed (C1).
5. **PBOC cross-vintage continuity:** each year's table is the version uploaded then (the 2003 to 2013 pages carry the path `.../cms/2015/07/`, i.e. loaded in July 2015), so December of year `y` and January of `y+1` come from different files; the census should compare `ln(Jan/Dec)` with neighbouring months and report outliers. The 2011-10 inclusion of housing-fund deposits in M2 (printed note) is a level step inside the early windows; do not adjust it.
6. **Reading the 2020-2023 episode:** windows ending 2020-03 onward contain the M2 surge, TGA and ON RRP swings; the median and MAD are robust but shifted. The episode occupies at most 46 months of a window until it starts leaving in 2030, so the roll-off cliff cannot be observed with data to 2026; say so.
7. **Euro area enlargement and the US M2 reclassification** were measured above only for euro area levels; the US M2 May 2020 step size is not measured here (RECALLED to exist, FRED notes carry it, Phase 1 S-07).
8. **Windows and variants have different spans:** 180-month window and DTWEXBGS cannot report 2014 to 2018; 60-month and 3-month variants can report earlier than 2014. Report every variant on the common months and on its own span, and say which.
9. **FRED blanks** are empty strings in `fredgraph.csv`; ECB and BOJ use `null` text (BOJ) or absent rows; PBOC uses empty cells for unpublished months. One loader per source, tested on the committed fixtures.
10. **PBOC pages:** 404 bodies with status 404 are "missing", the 2003 M2 row has no `（M2）`, the balance sheet header is `报表项目`, the `http` links need `https`, the old path prefix needs to be allowed. A parser that "falls back" silently would turn a dead year into a gap in a pillar input; fail the census loudly instead.
11. **pytest module collisions:** `research/phase0/tests/conftest.py` defines `--families`; a second `conftest.py` in `research/phase1/tests` must not redefine it, and test file basenames must be unique across both trees or the run needs `--import-mode=importlib`. Update `pyproject.toml` `testpaths` and `pythonpath` and the `test_command`/`build_command` in `.planning/config.json` (they name `research/phase0` only).
12. **Pre-registration ordering is a git fact, not a file fact.** The hash in the first notebook cell proves what the file said when the notebook ran, not that it was committed first; verify with `git merge-base --is-ancestor <prereg-commit> <first-commit-that-adds-formula-or-notebook>`.
13. **The `statistics` of the 2020 and China-exclusion diagnostics use variants of the pipeline:** each needs its own golden-free test (a unit test on synthetic data), because variants are not in the frozen goldens.
14. **FX day sets differ:** H.10 has no value on US holidays; ECB has no value on TARGET holidays; the flash-case dollar index uses ECB days. Never mix the two sources inside one month in a case.

## 9. Architecture patterns, structure, plan split and wave order

### 9.1 Recommended structure
```
methodology/gli-v1.0.toml  (+ .sha256)                 # frozen, hashed; K36: no src/
research/phase1/
  liqindex/                  # formula package; NOT named gli. no I/O, no network
    methodology.py           # load_methodology(path) -> (dict, sha256_hex); schema check
    stages.py                # aggregate, growth, pillars, standardise_window, composite, headline, bands
    pipeline.py              # compute_monthly(obs, m) -> every intermediate stage; print = last row
    variants.py              # stage substitutions (plain z, percentile, windows, growth, split, clip, stock-mid)
    modes.py                 # flash / nowcast / degraded using [modes.*]
  io/                        # loaders (I/O allowed): fixtures -> long-format observations CSV
  stats.py                   # moving-block bootstrap, phase surrogates, diagnostics (stdlib RNG)
  pboc_history.py            # discovery + decode + parse extensions (imports research/phase0/parse_pboc)
  preregistered.toml         # committed before any index value exists
  inputs/                    # language-neutral input CSV + provenance JSON per input, census.json
  notebooks/                 # 01_history.ipynb, 02_variants.ipynb, 03_diagnostics.ipynb, 04_modes.ipynb
  results/                   # JSON written by notebooks (the numbers docs/PROTOTYPE.md cites)
  tests/                     # phase 1 tests (unique basenames)
tests/fixtures_history/<family>/   # recorder output (decoded body + sidecar), outside Phase 0's tree
tests/golden/gli-v1.0/            # manifest.json, methodology.toml copy, inputs.csv, expected_*.csv, cases/*.json, synthetic tiers
tests/oracle/oracle.py           # plain Python, no pandas/numpy, imports nothing from research/phase1/liqindex
docs/PROTOTYPE.md
```
Pattern: **one vectorised pipeline, a print is its last row** (ARCHITECTURE Pattern 1) with stage seams for variants; the oracle is a *test-only* second reading of the written algorithm (4.2), not a second production implementation (ARCHITECTURE Anti-Pattern 1 and D-19).

### 9.2 Data flow
```
publisher APIs --(recorder, paced, redacted)--> tests/fixtures_history/<family>/*.{csv,json,htm} + sidecars
   --(loaders, per-source parsing)--> research/phase1/inputs/<input_id>.csv (native units, provenance)
   --> inputs.csv (long format: series_id,obs_date,value) --+--> liqindex.compute_monthly(obs, methodology) --> stages
                                                           +--> oracle (plain Python) on the same CSV -------> compare (tolerant)
methodology/gli-v1.0.toml --(tomllib, sha256)------------------------^
stages --> stats.py (bootstrap, surrogates, diagnostics) --> notebooks --> results/*.json --> docs/PROTOTYPE.md
freeze script: hash file, regenerate goldens, write manifest -> test replays goldens
```

### 9.3 Plan split and waves (disjoint files per wave; nothing computes an index value before the pre-registered file is committed)

**Wave 1 (parallel; no index code exists yet)**
- **02-01 History census and non-PBOC pulls.** Wave 0 items first (fixture-root decision, `max_bytes`, loaders). Pull FRED (12), NY Fed (1 to 3), ECB (4 to 5), BOJ (3), BIS (1) into `tests/fixtures_history/`; write `research/phase1/inputs/*.csv`, census JSON (first and last observation, months, gaps, units, copyright tag, request count) for ten of twelve inputs and `k` evidence. Files: `research/phase1/io/*`, `inputs/*`, `tests/fixtures_history/{fred,nyfed,ecb,boj,bis}/`, tests `test_inputs_*`.
- **02-02 PBOC discovery and census.** `pboc_history.py` (decoder with BOM, header variants, 2003 M2 form, extended allowlist, https rewrite), 19 listings, up to 5 year pages, 43 tables, parse and continuity check, BIS comparison, definition-note capture. Files: `pboc_history.py`, `tests/fixtures_history/pboc/`, `inputs/cn_*.csv`, `census_pboc.json`, `test_pboc_history*`.
- **02-03 Pre-registration.** `preregistered.toml` (variant grid D-10, trigger rules 6.2, diagnostics list D-18, block length, `B`, `S`, seeds, thresholds), `stats.py` with unit tests on synthetic data only (moving-block bootstrap, surrogates, calibration check). Commit this before Wave 3. Files: `preregistered.toml`, `stats.py`, `test_stats*`.

**Checkpoint after Wave 1 (D-07):** census report to the owner (PBOC balance-sheet gaps and the BIS backfill, Japan M2 choice, PBOC pre-2008 M2 and any 2004/2006 gaps), recorded as `K39` in `DECISIONS.md`. Do not start Wave 2 formula work until the notification exists. If China M2 is missing for any year, stop.

**Wave 2**
- **02-04 Methodology file, hash and loader.** `methodology/gli-v1.0.toml`, `.sha256`, `.gitattributes`, `methodology.py`, toy methodology for the hand-checkable tier, the TOML schema in the plan text (both formula and oracle plans read it), mutation tests. `k` computed from the committed DEX files.

**Wave 3 (parallel)**
- **02-05 Formula package and tests** (`liqindex/*`, causality, import boundary, sign test, K36 absence).
- **02-06 Oracle and synthetic generators** (`tests/oracle/oracle.py`, seeded generator, hand-checkable tier files with hand-computed expected values written into the test).

**Wave 4 (parallel)**
- **02-07 Synthetic goldens and replay tests** (needs 05 and 06).
- **02-08 Real-data run notebook** (`01_history.ipynb`): history, bands, correlations, 2020 distortion, G2 triggers via 6.2, second-route recomputation of one print through the oracle.
- **02-09 Modes** (`modes.py`, cases from recorded data and synthetic, degraded flags).

**Wave 5 (parallel)**
- **02-10 Variants notebook** (the D-10 grid on common months and own spans).
- **02-11 Diagnostics notebook** (D-18 list).

**Wave 6**
- **02-12 Freeze and results:** freeze script, real-data goldens and cases, notebook re-execution test, `docs/PROTOTYPE.md` built from `results/*.json`, DECISIONS rows, whole-suite and whole-tree scrub run, **then stop at G2**.

Same-wave plans gate on their own test files; whole-suite and scrub run once at each wave join (established pattern).

## 10. Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| ISO-week to date | string slicing | `datetime.date.fromisocalendar(y, w, 5)` | week 53 and year boundaries (1998-W53 is 1999-01-01) |
| Normal CDF | a polynomial approximation | `0.5 * (1 + math.erf(z / math.sqrt(2)))` | scipy is banned from the formula; erf is exact to a few ulp |
| TOML | a parser | `tomllib` | stdlib |
| File hash | any custom digest | `hashlib.sha256(bytes)` | D-09 |
| HTML table extraction | regex over HTML | `research/phase0/parse_pboc.py` (`HTMLParser`) extended in a new module | Phase 0 already handles NBSP, entities, bilingual labels |
| Notebook execution | a subprocess around `jupyter` | `nbclient` | cell ids, timeouts, errors |
| Float comparison | `==` | one comparator `abs(a-b) <= abs_tol + rel_tol*abs(b)` shared by goldens and tests | ARCHITECTURE "same tolerant comparator" |
| Bootstrap RNG | numpy `default_rng` for published numbers | `random.Random(seed).random()` | stream stability across versions |
| Canonical JSON for goldens | hand formatting | `json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)` | inputs-hash bytes must be identical across languages |

**Key insight:** every silent disagreement in this phase is a convention (median of an even window, MAD scale, `ddof`, tie handling, week-to-month mapping, inclusive window), so each convention is written in the methodology file or the pre-registered file, not in code.

## 11. Code Examples

### 11.1 Fred and ECB loaders (the two shapes that differ from Phase 1)
```python
# fredgraph.csv: header observation_date,<ID>; blanks are empty fields (observed today), not ".".
def load_fredgraph(text, series_id):
    rows = list(csv.DictReader(io.StringIO(text)))
    return {r["observation_date"]: float(r[series_id])
            for r in rows if r[series_id] not in ("", ".")}

# ECB ILM: TIME_PERIOD like "2026-W46"; Friday date:
y, w = tp.split("-W"); friday = datetime.date.fromisocalendar(int(y), int(w), 5)
```

### 11.2 Multivariate phase-randomised surrogate (observed to give 3.7 to 8.3 percent false triggers in the scratch run)
```python
def phase_surrogate(X, uniform):             # X: (T, 3) array; uniform: callable returning U[0,1) from random.Random(seed)
    T = X.shape[0]; F = np.fft.rfft(X, axis=0)
    theta = 2 * np.pi * np.array([uniform() for _ in range(F.shape[0])]); theta[0] = 0.0
    if T % 2 == 0: theta[-1] = 0.0
    return np.fft.irfft(F * np.exp(1j * theta)[:, None], n=T, axis=0)
```

### 11.3 Moving-block bootstrap of band shares
```python
def mbb_band_ci(ind, b=12, B=10000, seed=20261117, lo=2.5, hi=97.5):   # ind: (N,5) 0/1 band indicators
    rng = random.Random(seed); n = len(ind); starts = n - b + 1; nb = -(-n // b)
    cs = np.vstack([np.zeros((1, ind.shape[1])), np.cumsum(ind, axis=0)])
    idx = np.array([[int(rng.random() * starts) for _ in range(nb)] for _ in range(B)])
    f = (cs[idx + b] - cs[idx]).sum(axis=1) / (nb * b)
    return np.percentile(f, [lo, hi], axis=0)
```
(The scratch simulation resampled `ceil(N/b)` full blocks and used `nb*b` as the denominator; keep that convention so the calibration table applies.)

### 11.4 Re-execute a notebook offline (test skeleton)
```python
nb = nbformat.read(path, as_version=4)
for i, c in enumerate(nb.cells): c.id = f"c{i:02d}"
client = nbclient.NotebookClient(nb, timeout=600, kernel_name="python3",
                                 resources={"metadata": {"path": str(path.parent)}}, record_timing=False)
env = {**os.environ, "HTTP_PROXY": "http://127.0.0.1:9", "HTTPS_PROXY": "http://127.0.0.1:9"}
```
(Pass `env` to the kernel through the process environment of the pytest run; unset `NO_PROXY`.)

## State of the Art

| Old approach | Current approach | When changed | Impact |
|--------------|------------------|--------------|--------|
| `resample('M')`, `freq='M'` | `'ME'`, `'MS'` or `PeriodIndex` | removed in pandas 3 (OBSERVED error text) | silent misalignment becomes an error; use periods |
| `object` string columns | `str` dtype default | pandas 3 | dtype checks break |
| `Series.mad()` | none | removed in 2.0 [DOCUMENTED: PITFALLS C18] | write MAD by hand |
| FRED `.` for missing in the API JSON | empty field in `fredgraph.csv` | n/a | loader must accept both |
| PBOC English site | Chinese-site tables only; English newest balance sheet 2025.10 | K20 | year buckets via links, three path schemes |

## Runtime State Inventory

Not applicable: this is not a rename/refactor/migration phase. Nothing in the repository is renamed; the only existing-state interaction is adding a fixture root and test paths (Pitfall 1 and 11).

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| Python | everything | yes | 3.13.18 (OBSERVED in throwaway env) | none needed |
| uv | lockfile, `uv run --group research` | yes | 0.11 (per environment note; `UV_NATIVE_TLS` deprecation warning only) | none |
| PyPI through the proxy | `uv add` | yes (46 packages installed in a throwaway env) | | none |
| Data hosts: fred.stlouisfed.org, markets.newyorkfed.org, data-api.ecb.europa.eu, www.stat-search.boj.or.jp, stats.bis.org, www.pbc.gov.cn | pulls | yes, all answered, none denied | | none |
| `http://` scheme to www.pbc.gov.cn | PBOC links printed as `http://` | **no** ("Could not resolve host" through the proxy) | | rewrite to `https` (works) |
| matplotlib fonts / display | charts | not tested; Agg backend (no display) used in the throwaway env | | headless Agg |
| Docker, Node | not needed this phase | n/a | | |

**Missing dependencies with no fallback:** none. **Hosts the phase needs that are not allowed:** none observed. `fred.stlouisfed.org/series/<id>` pages also answered.

## Validation Architecture

> `workflow.nyquist_validation` is `true` in `.planning/config.json` (OBSERVED), so this section is required.

### Test Framework
| Property | Value |
|----------|-------|
| Framework | pytest 9.2.0 (research group) |
| Config file | root `pyproject.toml` `[tool.pytest.ini_options]` (currently `testpaths = ["research/phase0/tests"]`, `pythonpath = ["research/phase0"]`); Wave 0 adds `research/phase1`, `research/phase1/tests`, a `slow` marker, and `--import-mode=importlib` if basenames collide |
| Quick run command | `uv run --group research pytest research/phase1/tests -q -m "not slow"` |
| Full suite command | `uv run --group research pytest -q && uv run --group research python -I research/phase0/scrub_check.py` (the scrub check must be extended to `tests/fixtures_history/`, `tests/golden/`, `research/phase1/inputs/`; update `workflow.test_command` and `build_command` accordingly) |
| Phase-0 gate (must stay green) | `uv run --group research pytest research/phase0/tests -q` (316 tests) |

### Phase Requirements and Decisions to Test Map
| ID | Behavior | Test Type | Automated Command | File Exists? |
|----|----------|-----------|-------------------|-------------|
| V-01 (RI-1, D-09) | methodology file bytes hash equals stored `.sha256` and manifest; mutation of window, clip, split, blend, one weight in a temp copy changes the hash and the integrity check rejects the file | unit | `pytest research/phase1/tests/test_methodology_hash.py -q` | no, Wave 2 |
| V-02 (D-09) | `gli-v1.0.toml` has every required table (meta, inputs with scale/agg/time basis, k, growth, pillars, normalisation, weights, bands, calendar, modes) and `k` equals the recomputation from committed DEX files at 1e-12 | unit | `pytest .../test_methodology_schema.py -q` | no |
| V-03 (D-16) | causality: stage outputs at month t are identical for obs truncated at t and for obs with later values appended or altered | property | `pytest .../test_causality.py -q` | no |
| V-04 (D-16) | import boundary: AST of `liqindex/*` imports only `math, numpy, pandas, tomllib?, hashlib, json, dataclasses, typing, datetime, decimal, collections, itertools, functools`; no `httpx, httpx2, requests, urllib, socket, recorder, clients, parse_pboc, os, pathlib, io, subprocess, open()` | static | `pytest .../test_import_boundary.py -q` | no |
| V-05 (D-16) | dollar sign test: all six USD-per-unit rates scaled by 1/1.05 lowers `x3` and does not raise the headline | unit | `pytest .../test_dollar_sign.py -q` | no |
| V-06 (D-01, K36) | no `src/gli`, no top-level package named `gli` under `research/` | static | `pytest research/phase0/tests/test_naming.py research/phase1/tests/test_k36.py -q` | partly (phase 0 test exists) |
| V-07 (RI-2, D-19) | full-spec synthetic tier: seeded generator output compared with the plain-Python oracle at every stage and month within rel 1e-9 / abs 1e-12; bands, flags exact | oracle | `pytest .../test_oracle_agreement.py -q` | no |
| V-08 (D-19) | hand-checkable tier: toy methodology (window 4 to 6) expected values written as literals in the test with the arithmetic in comments; formula and oracle both reproduce them | unit | `pytest .../test_hand_tier.py -q` | no |
| V-09 (RI-2, D-20) | golden replay: regenerate every tier from the frozen file in a temp dir and compare with the committed files; manifest file hashes match; manifest tolerances equal the comparator constants | replay | `pytest .../test_golden_replay.py -q` | no |
| V-10 (D-19) | golden files are CSV or JSON only; `inputs.csv` is long format `series_id,obs_date,value` with shortest round-trip floats; cases contain the canonical inputs-hash bytes and the hash recomputes | static | `pytest .../test_golden_format.py -q` | no |
| V-11 (D-20) | real-data second route: the oracle recomputes at least three real prints (including the first print and a 2020 print) from `inputs.csv` and agrees with the pandas module | oracle | `pytest .../test_real_second_route.py -q` | no |
| V-12 | comparator unit tests: near-rounding-boundary headline, exact band, NaN absence, tolerance symmetry | unit | `pytest .../test_comparator.py -q` | no |
| V-13 (D-14) | pre-registration order: the commit that adds `preregistered.toml` is an ancestor of the first commit that adds anything under `research/phase1/liqindex/`, `notebooks/`, `results/` or `tests/golden/`; first notebook cell prints the file hash which equals the file's | git history | `pytest .../test_prereg_order.py -q` (uses `git merge-base --is-ancestor`; run at verification where history exists) | no |
| V-14 (SC5, D-02) | no returns data: extend `test_no_returns_data.py` logic to `research/phase1`, notebooks, `tests/golden`, `tests/fixtures_history`: no equity ids (`SP500, NASDAQCOM, DJIA, ^GSPC`), every series id in `inputs.csv` is in the twelve-input allowlist | static | `pytest .../test_no_returns_phase1.py -q` | no |
| V-15 (D-21) | notebook re-execution offline: execute each notebook with a dead proxy, compare `results/*.json` at 1e-9 relative; static scan finds no network imports | slow integration | `pytest .../test_notebooks_reexecute.py -q -m slow` | no |
| V-16 (D-12) | new fixture root integrity: sidecar keys, sha256, no secrets, no gzip bodies, evidence linkage; scrub check passes on all new roots | integrity | `pytest research/phase1/tests/test_history_fixtures.py -q` and `python -I research/phase0/scrub_check.py` | no |
| V-17 (D-06) | census: census JSON matches fixtures; each of the twelve inputs has first month <= 2003-01 except the documented Japan M2 gap and any PBOC years recorded as missing; request count <= 300 | integrity | `pytest .../test_census.py -q` | no |
| V-18 (D-10, D-05) | variant grid completeness: executed variants (results JSON) equal the pre-registered grid keys; the frozen methodology hash is unchanged by running variants (no variant adopted) | static | `pytest .../test_variant_grid.py -q` | no |
| V-19 (D-14, D-15) | statistics: MBB on a known sequence, surrogate preserves circular autocovariance to 1e-9 for lags 0 to 12, same seed same result, calibration of the trigger at rho 0.5 and 0.9 (rate <= 0.09, 300 reps) | unit and slow | `pytest .../test_stats.py -q` and `-m slow` | no |
| V-20 (D-17) | modes: no observation with `date + lag > as_of` is used; staleness 75 days; carry rule; frozen yardstick equals the last official window's median and MAD; fresh-weight share; degraded flag lists carried inputs; flash, nowcast, degraded cases replay | unit + replay | `pytest .../test_modes.py -q` | no |
| V-21 (D-06) | PBOC parser extensions: BOM decode, `报表项目` header, 2003 M2 single-cell label, `https` rewrite, extended allowlist rejects other paths, 404 body treated as missing, committed tables parse to the expected first and last values | unit on fixtures | `pytest .../test_pboc_history.py -q` | no |
| V-22 (D-22) | `docs/PROTOTYPE.md` numbers equal `results/*.json` (markers `<!-- cell:ID -->` cite notebook cell ids); contains "Sources and modifications" and the ECB modified-information sentence; contains no forbidden dollar-index names; labels "current vintage" | static | `pytest .../test_prototype_doc.py -q` | no |
| V-23 (D-03) | each notebook has a "Sources and modifications" cell naming every publisher | static | `pytest .../test_sources_section.py -q` | no |
| V-24 | DECISIONS rows added by this phase pass the existing three-cell lint and cite an existing evidence path | static | `pytest research/phase0/tests/test_decisions_md.py -q` | yes |
| V-25 | Phase 0 suite unchanged and green after the fixture-root change | regression | `pytest research/phase0/tests -q` | yes |
| V-26 (naming) | new text roots contain neither forbidden dollar-index name (URLs stripped) | static | extend `test_naming.py` roots | partly |

### Sampling Rate
- **Per task commit:** the quick run (V-01 to V-12, V-17 to V-23 minus slow).
- **Per wave merge:** quick run plus V-25 plus `scrub_check.py`.
- **Phase gate:** full suite including `-m slow` (V-15, V-19 calibration) and V-13, all green before `/gsd-verify-work`; **no exit test is marked passed unless it was run**.

### Wave 0 Gaps
- [ ] Decide and create the history fixture root and evidence root (Pitfall 1); extend `scrub_check.py` (roots, per-family allowlist directory), `test_naming.py`, `test_no_returns_data.py` to cover them.
- [ ] `pyproject.toml`: add the six pinned packages to the `research` group, `research/phase1` to `pythonpath`/`testpaths`, `slow` marker; `uv lock`; update `.planning/config.json` `test_command` and `build_command`.
- [ ] `research/phase1/tests/conftest.py` (no duplicate `--families` option), unique test basenames.
- [ ] `.gitattributes` for `methodology/*.toml`, `tests/golden/**`, `research/phase1/inputs/**` (`-text`).
- [ ] `research/phase1/pboc_history.py` skeleton and its fixture-based tests.
- [ ] Recorder call with `max_bytes=10_000_000` for the NY Fed route (or window it) and a test that it does not raise `ResponseTooLarge`.
- [ ] Framework install: `uv sync --group research` after `uv add`.

## Security Domain

`security_enforcement` is enabled (absent or true), ASVS level 1, block on high.

### Applicable ASVS Categories
| ASVS Category | Applies | Standard Control |
|---------------|---------|------------------|
| V2 Authentication | no | no credentials used (FRED key-free route; the key is never read or printed) |
| V3 Session Management | no | none |
| V4 Access Control | no | none |
| V5 Input Validation | yes | treat every fetched body as data: size cap (`max_bytes`, raise it only for the one NY Fed call), URL allowlist (https, host exact, path prefixes, no userinfo, no `..`), `safe_name` for fixture names, parse with stdlib `HTMLParser`, `csv`, `json`, `tomllib`; fail closed on structure mismatch |
| V6 Cryptography | partial | `hashlib.sha256` only; no custom crypto |
| V10 Malicious code / supply chain | yes | exact version pins, `uv.lock` committed, one lock-diff review (all six packages are SUS-by-heuristic), no `postinstall` on PyPI wheels |
| V12 Files | yes | notebooks are executed only from the repository; outputs are JSON numbers; do not render untrusted HTML outputs; no pickle in goldens |
| V14 Configuration | yes | no secrets in repo, notebooks, logs; `scrub_check.py` run before every commit on all new roots |

### Known Threat Patterns
| Pattern | STRIDE | Standard Mitigation |
|---------|--------|---------------------|
| Link discovered on a PBOC page leads off-host or to an unexpected path (SSRF) | Tampering | `allowed_pbc_url`-style check with the one added prefix; https only; never follow a link from a fetched table body |
| Fetched text containing instructions (a page note, a 404 body) | Spoofing/Tampering | data, not instructions; no fetched string is ever executed, evaluated or put in a shell |
| Oversized or malformed response exhausts memory | DoS | `max_bytes`, streaming, 30 s timeout |
| Secret leaks into a fixture URL or sidecar | Information disclosure | recorder strips `api_key`, `token`; scrub check; key-free routes only |
| Silent source substitution for a pillar input | Repudiation | census file records `source_chain` per month; D-07 owner notification |
| Notebook output carries a stale or hand-typed number | Tampering | numbers come from `results/*.json` written by executed cells; V-15 and V-22 |

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | `fredgraph.csv` for WDTGAL, M2NS, DEXUSUK, DEXCAUS, DEXSDUS, DEXSZUS returns full history in one request with the same shape as WALCL and DEXUSEU (only 5 of 12 FRED series fetched today; DEX copyright tags come from Phase 1 v2 JSON) | 1.1 | one extra request or a different blank convention; low |
| A2 | The BOJ per-call data cap with `NEXTPOSITION` paging exists as documented; not reached with 286 points | 1.4 | a later wider pull might need paging; handled by failing on non-empty `NEXTPOSITION` |
| A3 | PBOC Balance Sheet tables are missing (404) for more years than the four tested; Money Supply tables exist for 2004 and 2006 | 1.5 | China M2 gap would trigger the D-07 stop; BIS covers only total assets |
| A4 | The effect of the Japan M2+CDs definition step on `g(M)` is below about 0.001 against a pillar-2 MAD of order 0.01 to 0.03 (both RECALLED magnitudes) | 4.1 | only the first prints are affected; the census notebook measures it |
| A5 | A 5-Wednesday month moves F by about 0.1 to 0.3 percent | 3.2 | variant needed if larger; measure in the census |
| A6 | Phase-randomised surrogates on the real pipeline behave like the scratch AR(1) result (3.7 to 8.3 percent false triggers) | 6 | the calibration test (V-19) catches it; fall back to an AR(p) parametric null |
| A7 | `numpy.random.Generator` stream stability across releases is conditional (reason for using stdlib `random`) | 6.2, 10 | none: stdlib stream is the safe choice either way |
| A8 | The US M2 May 2020 reclassification and the ECB-calendar facts used for the flash case (Friday position published Tuesday) | 5.4, 8 | affect the diagnostic and case design, not the formula |
| A9 | The recommended frozen default for Japan M2 2003-01..03 (BOJ M2+CDs values, "no splice" as variant) and for the China total assets chain (PBOC table else BIS) are the planner's and owner's to confirm | 4.1, 5.3 | changes the first print and the golden inputs; K33 stays open and G2 approves |
| A10 | `svg.hashsalt` and `metadata={"Date": None}` make SVG output reproducible on other hosts (tested on one host only) | 7.4 | tests do not compare image bytes, so low |

## Open Questions

1. **Fixture root.** Use `tests/fixtures_history/` (recommended) or edit Phase 0 tests and SOURCES.md? Needs a Wave 0 decision and a DECISIONS row because D-12 names `tests/fixtures/<family>/`.
   - What we know: the Phase 0 tests enumerate all sidecars under `tests/fixtures/` (Pitfall 1).
   - Recommendation: new root; extend scrub and naming tests.
2. **PBOC Balance Sheet gaps and the BIS chain (D-07).**
   - What we know: 404 for 2003, 2005, 2007, 2013; BIS has every month from 1999-12 to 2026-06 and agrees to rounding where compared.
   - What's unclear: 2004, 2006, 2009 to 2012, 2014, 2015, 2017 to 2020, 2022 to 2024 are untested; whether the Chinese site has any other route for the missing years.
   - Recommendation: census first, notify the owner, proceed with "PBOC table else BIS" as the frozen chain only after the notification is recorded.
3. **Japan M2 2003-01..03 frozen default (K33, G2).** Recommended: BOJ M2+CDs values with a flag; variant: no splice (first print 2014-03).
4. **First print month and warm-up row (4.1).** Recommended: pin 2014-01, keep 2013-12 as a non-reported warm-up row.
5. **Flash partial-month rule (S8).** Average of the observations available at the as-of date, or carry? Decide in `[modes.flash]`; the case must show the choice.
6. **Fresh-weight share definition** (5.4): by pillar weight or by input weight.
7. **Whether the ON RRP Wednesday-stock rule replaces the K38 literal "average over operation days"** (3.1, 3.4). Recommended: yes, with the literal rule as a reported variant; it is a deviation from a working reading, not from a locked decision.
8. **Whether to store the visually read constant 50.14348112** in the methodology file at all (5.2); it cancels and nothing may rely on it.
9. **2003 M2 definition** in the monetary-survey table versus the later "Money Supply" tables (2003-12 value 219226.81 in the survey): the census should compare Dec 2003 with Jan 2004 from the 2004 table before the series is accepted.

## Sources

### Primary (OBSERVED today; HIGH confidence for what they show)
- `https://fred.stlouisfed.org/graph/fredgraph.csv?id=WALCL | DEXUSEU | DEXJPUS | DEXCHUS | DTWEXBGS` and `https://fred.stlouisfed.org/series/DTWEXBGS` (6 requests)
- `https://markets.newyorkfed.org/api/rp/reverserepo/propositions/search.json?...`, `.../api/rp/results/search.json?startDate&endDate&operationType=reverserepo` (full range and 2014-12), and the 400 from `.../reverserepo/all/results/search.json` (5 requests)
- `https://data-api.ecb.europa.eu/service/data/ILM/...`, `BSI/...`, `EXR/...` (3 requests)
- `https://www.stat-search.boj.or.jp/api/v1/getDataCode?...` for BS01 `MABJMTA` and MD02 `MAM1NAM2M2MO` (2 requests)
- `https://stats.bis.org/api/v2/data/dataflow/BIS/WS_CBTA/1.0/M.CN.B.XDC.CNY.N?format=csv` (1 request)
- `https://www.pbc.gov.cn/...` year pages for 2003, 2005, 2007; money-and-banking listings 2013, 2016, 2021; tables 2003S3, 2005S14, 2007S07, 2008S04, 2008S07, 2013s07, 2016 balance sheet and money supply, 2021 balance sheet and money supply; 404s for 2003S2, 2005S2, 2007S04 (twice), 2013s04 (21 requests)
- PyPI JSON `https://pypi.org/pypi/<package>/json` for pandas, numpy, matplotlib, nbformat, nbclient, ipykernel, jupyter-client, jupyter-core, traitlets, jupyter, nbconvert, pytest
- Repository files read: `02-CONTEXT.md`, `BUILD_BRIEF.md`, `docs/GLI-design-report.md`, `docs/DECISIONS.md`, `docs/SOURCES.md` (§ Twelve inputs, § Findings by source, § K33), `research/phase0/{recorder,parse_pboc,series_catalog.json}`, `research/phase0/tests/{conftest,test_fixtures_integrity,test_parity,test_naming,test_no_returns_data,test_sources_md}.py`, `pyproject.toml`, `.planning/config.json`, `ARCHITECTURE.md`, `PITFALLS.md`, and the Phase 1 fixtures cited inline
- Scratch computations and simulations: `.../scratchpad/p02r_*.py`, `p02r_calllog.txt`

### Secondary (MEDIUM)
- `gsd-tools query package-legitimacy check` output (heuristic; see audit)

### Tertiary (LOW, RECALLED, not relied on)
- Magnitudes marked RECALLED (pillar MAD order of magnitude, 5-Wednesday effect, US M2 May 2020 step size, BOJ paging cap, numpy stream stability)

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH, versions read from PyPI today and a throwaway environment resolved them
- Input access: HIGH for FRED (5 of 12 series fetched), NY Fed, ECB, BOJ, BIS; MEDIUM for PBOC (9 of 23 years sampled, balance-sheet gaps observed, remaining years unknown)
- Formula conventions: HIGH that they are the places implementations drift; the recommended pins are proposals for the file
- Statistics: MEDIUM; simulation on a single-stage stationary Gaussian null, not the real pipeline
- Pitfalls: HIGH for the repository-integration items (read in source), MEDIUM for magnitudes

**Research date:** 2026-11-17
**Valid until:** 2026-11-24 for the data-source facts (pages and API responses change weekly; ECB, BOJ and PBOC releases land in the next two weeks); 30 days for the tooling and statistics design
