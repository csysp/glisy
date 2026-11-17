# Phase 2: Notebook prototype (brief phase 1) - Context

**Gathered:** 2026-11-17
**Status:** Ready for planning
**Mode:** `--auto` (recommended defaults selected without prompting, on top of the two owner answers K36 and K37 asked in chat just before this step; owner chose "gates only" autonomy at kickoff, K7)

<domain>
## Phase Boundary

First contact between the GLI v1.0 formula and real data. The phase delivers:

- **Inputs.** Full history for the twelve inputs back to January 2003 (or as far back as each exists), from the publisher sources chosen under K37, stored as language-neutral CSV with provenance, plus a census of what history actually exists for each input.
- **The formula, once, in research code** (K36): a pure pandas/numpy implementation under `research/phase1/`, driven by a versioned methodology file `methodology/gli-v1.0.toml` that is stored with its hash.
- **Measurements for gate G2**, from notebook cells that were actually run: the index history from January 2014, band frequencies with bootstrap intervals, pillar correlations, the 2020 distortion, the variant comparison the report names, and the diagnostics listed in D-18.
- **Frozen artefacts:** the methodology file `GLI v1.0` with its hash, and golden files (a hand-checkable synthetic tier, a full-spec synthetic tier checked against an independent oracle, and a real-data tier), all language-neutral.
- **A results document** `docs/PROTOTYPE.md` for the owner at G2.

Then stop at gate **G2** for the owner. Work stops there; no server code is started.

This is research. There is no `src/gli/` package (K36), no connector, store, scheduler, API or CLI, and **no returns or price series is loaded anywhere** (success criterion 5; the Phase 1 test `test_no_returns_data.py` stays in force and is extended to the new directories). Phase numbering: this is GSD Phase 2, the brief's phase 1 (K11).

</domain>

<decisions>
## Implementation Decisions

### Owner answers and standing rules carried in
- **D-01:** K36 binds: the formula lives in research code only. Name the research package `research/phase1/` with a module name that is **not** `gli` (the name is reserved for the future service package and must not be shadowed). Nothing is created under `src/`.
- **D-02:** K37 binds: inputs come from publisher sources where a publisher has one (ECB Data API, BOJ API, PBOC Chinese-site tables, NY Fed markets API, Treasury, Federal Reserve Board), and the three FRED series tagged "copyrighted: citation required" (`RRPONTSYD`, `ECBASSETSW`, `JPNASSETS`) are replaced by their publishers' values (NY Fed, ECB, BOJ). FRED series tagged public domain (`WALCL`, `WDTGAL`, `M2NS`, the `DEX*` rates) are committed as downloaded, at current vintage. The repository stays private.
- **D-03:** K29 binds: every output that carries source-derived numbers (notebooks, `docs/PROTOTYPE.md`) has a "Sources and modifications" section naming each publisher, and states that the ECB levels are modified information (growth rates, z-scores and an index built on them) as the ECB's terms require. K14, K16, K25 and K28 are not reopened.
- **D-04:** K38 binds as the working readings for S1 (window-local two-stage standardisation), S2 (per-series aggregation rule), S3 (numeric edge rules), S4 (native units; scale factors and constant-FX `k` in the hashed file), S6 (the formula takes native-frequency observations and aggregates itself) and S7 (mode rules in the methodology file). They are not frozen until G2 approves them; report any place where real data shows one of them is wrong.
- **D-05:** The notebook **never tunes parameters** to improve a result. The frozen file is D4 as the brief specifies it (growth-based pillars, constant 2025 FX, 120-month robust z, weights 40/35/25, clip at plus or minus 3, bands 16/31/69/84) plus the constants the brief leaves to this phase (the `k` values, per-series scale and aggregation rules, mode rules). Everything else is a reported variant. Parameters inside D4 change only through G2 (brief section 5).

### History census and stop conditions
- **D-06:** The first plan of the phase is a **history census**, run before any index value is computed: for each of the twelve inputs, the first and last observation available from the chosen publisher route, the number of months and the gaps, checked against what January 2003 inputs need. Known gaps: Japan M2 starts 2003-04 (K33, run both ways under D-10); the PBOC fixtures cover only 2025-01 onward, so **the PBOC Balance Sheet and Money Supply tables for each year back to 2003 must be located from the index pages** (year buckets changed scheme between 2025 and 2026, K20), parsed by label with the phase 0 parser, and checked for definition breaks (the revised M1 note, August 2021 SDR allocation, December 2022 e-CNY); BIS `WS_CBTA` (China total assets, 1999-12 to 2026-06) is the backfill and audit source for total assets only.
- **D-07:** **Stop and tell the owner, without waiting for G2,** if any pillar input has no usable history back to January 2003 apart from the known Japan M2 gap (most likely China M2 or PBOC assets before 2025). Do not substitute a source silently (brief section 9, G1 rule applied again). Also stop if the request cap in D-12 would be exceeded, or if a publisher's terms appear to forbid the use.
- **D-08:** China M2 has a single source (the PBOC Chinese-site tables); the K33 options for an independent cross-check are not pursued in this phase. Use the plausibility band and the PBOC monthly-report sentence as same-publisher checks, and report the single-source status at G2.

### Methodology file, hash and freeze
- **D-09:** `methodology/gli-v1.0.toml` (repo root, language-neutral, D2) holds: meta; per-input table (id, source route, native unit, scale to the common unit, aggregation rule `avg`/`last`/`native`, time basis); the constant-FX `k` values for EUR, JPY and CNY (average 2025 US dollar value of each currency, computed from H.10 rates recorded in this phase and written with the evidence date range); growth (6-month and 12-month legs, blend); pillar construction (pillar 1 split 50/50 between the US leg and the sum of the three foreign balance sheets); normalisation (window 120, MAD scale 1.4826, clip 3, MAD-zero rule); weights (40/35/25 plus the 45/35/20 and equal-weight variants carried on every print, D5); bands (16/31/69/84); calendar (inputs from 2003-01, growth from 2004-01, first print 2014-01); and `[modes.*]` tables. The hash is the SHA-256 of the file's bytes, stored beside it and in a manifest; a test fails if the file changes without the hash changing. A methodology change is a new file (`gli-v1.1.toml`), never an edit (brief section 10).
- **D-10:** Variants that must be run and reported (fixed in the pre-registered config before the first look, D-14): normalisation (robust z frozen; plain z; percentile rank in the window); window (60, 120 frozen, 180, expanding from 2003); growth (frozen blend; 6-month only; 12-month only; 3-month); weights (40/35/25 frozen; 45/35/20; equal); pillar-1 split (50/50 frozen; plain dollar sum; US leg only); clip (3 frozen; none); how month-end stocks enter the method (as published, frozen; two-month average of adjacent month-ends); Japan M2 for 2003-01 to 2003-03 (no splice, which moves the first official print later or flags it; BOJ M2+CDs values for those three months); China total assets history (PBOC tables; BIS-spliced); dollar pillar (synthetic six-currency index frozen; the Fed broad index as a robustness variant over its own span if its series can be recorded at current vintage, otherwise recorded as not run). Variants are reported, never adopted.
- **D-11:** The methodology file's constants come only from values seen in recorded data: `k` from the recorded H.10 2025 averages, the six dollar-index weights from the ICE rulebook text (K27: the rulebook's constant 50.14348112 is read from an image and is **not relied on**; it cancels in log growth, so the index values do not depend on it, and the acceptance check against the legacy transcript's 101.88 and 103.41 is attempted only if the dates are determinable from files in this repository, otherwise recorded as not run).

### Evidence discipline for inputs
- **D-12:** History pulls use the phase 0 recorder (`research/phase0/recorder.py`): decoded body plus sidecar under `tests/fixtures/<family>/`, 2 s between requests per host, secrets stripped, scrub check before every commit. Request volume stays low: one request per series where the API returns full history (`fredgraph.csv` for FRED; ECB `startPeriod`; BOJ with a date range), windows where an API caps ranges, one page per year per PBOC table. **Cap: 300 requests for the whole phase**; stop and report before exceeding it. Parity between `httpx` and `httpx2` was established in Phase 0, so these pulls use one client (`httpx`, the one the brief names) with `parity=False`; K24 stays open.
- **D-13:** History is at **current vintage**. Every number in notebooks and `docs/PROTOTYPE.md` is labelled "current vintage"; the ALFRED vintage backfill (RD-4) stays with GSD Phase 4, and no ALFRED vintage pull is made here. K30 (FRED's plain-language line on scraping and extraction) stays open and is the reason for the low request count.

### Pre-registration of what "far" means
- **D-14:** **Before any index value is computed,** commit a pre-registered diagnostics file (`research/phase1/preregistered.toml` or equivalent, hash recorded in the first notebook cell) that fixes: (a) what "far from 16/15/38/15/16" means, quantitatively (the realised band frequencies over the official-print period are compared with 16/15/38/15/16 using a moving-block bootstrap with fixed block length, resample count and seed; state the exact rule that declares the G2 trigger met); (b) the pillar-correlation trigger (the report says pillars 1 and 2 correlating above roughly 0.8: use the Pearson correlation of the standardised pillar scores over the print period, and also report the correlation of the raw signals over the full growth history); (c) the variant grid in D-10; (d) the list of diagnostics in D-18. The researcher proposes the numbers with reasons; the planner commits the file in the first task that touches index code, and verification checks the commit order.
- **D-15:** Under the standard-normal reading the headline is uniform on 0 to 100, so the expected band frequencies are 16/15/38/15/16 exactly; "far" must account for 12 years of overlapping, autocorrelated monthly observations (about 144 prints), which is why a block bootstrap and not a plain binomial interval is required.

### Formula implementation
- **D-16:** One implementation: stage functions (aggregate, growth, pillar signals, window-local standardise, composite, headline, bands, weight variants) in a pandas/numpy module that takes native-frequency observations and the parsed methodology file and returns every intermediate stage. The normal CDF is `math.erf`; scipy is not used in the formula module. A print is the last row of the same vectorised pipeline that produces the history. Variants substitute stage functions inside research code only. Tests: a **causality test** (the value at month t is unchanged when later observations are appended or altered), an **import-boundary test** (the formula module imports no HTTP client, recorder or file-fetching code), a **dollar-pillar sign test** (a 5 percent dollar rise lowers pillar 3 and the headline, all else equal), and the K36 `src/gli` absence test.
- **D-17:** Nowcast and flash rules (RI-3, RI-4 are delivered in GSD Phase 4) are defined here as `[modes.*]` tables and pinned in goldens as inputs to the freeze: required series per mode, FX source (ECB reference rates for flash and nowcast, H.10 for official), 75-day staleness cut-off, the carry rule (a stale series keeps growing at its last three-month average growth rate), the frozen yardstick (medians and MADs frozen at the latest official month), the 28-day window, the fresh-weight share, and the degraded flag naming the carried inputs. Pin at least one flash case, one weekly nowcast case and one degraded case, built from recorded data at a past as-of date and from the synthetic tier.

### Diagnostics reported at G2 (from `.planning/research/PITFALLS.md`)
- **D-18:** Besides band frequencies, pillar correlations and the 2020 distortion, report: MAD floor (smallest MAD over all windows, and the share of windows where MAD is near zero), clip share (fraction of z values and of Z values at the clip), effective weights (variance share of each standardised pillar in the composite against the nominal 40/35/25), China dominance (share of the constant-FX pillar growth coming from China M2 and PBOC assets at 2025 FX, and the headline with China excluded), month-of-year seasonality in the six-month leg of the unadjusted M2 growth (share of variance explained by month of year; Chinese New Year timing), euro area enlargement steps (growth jumps in euro area M2 and Eurosystem assets around 2015-01, 2023-01 and 2026-01, since the ECB data carries no break flags, K-finding in `SOURCES.md`), the US M2 reclassification of May 2020, the robust-versus-plain scale ratio by window end, and the nowcast and flash error distribution against later official values where data allow. Every statement about index behaviour cites the notebook cell that produced it.

### Golden files
- **D-19:** Golden set under `tests/golden/gli-v1.0/` (language-neutral CSV and JSON), following `.planning/research/ARCHITECTURE.md` § "Golden file format": a `manifest.json` (file hashes, tolerances, methodology hash), `inputs.csv` in long format, expected output per stage (not only the headline), and case files that include the canonical inputs-hash bytes. Comparison is tolerant (relative 1e-9, absolute 1e-12, stated in the manifest) so a different architecture does not false-fail. Three tiers: **(1) hand-checkable synthetic** (a handful of series and a toy methodology with a short window, small enough to check by hand; this tier uses its own toy methodology file, not GLI v1.0); **(2) full-spec synthetic** (a deterministic seeded generator at the full 120-month window, checked against a **test-only independent oracle** written in plain Python without pandas or numpy, so the goldens do not confirm only the code under test); **(3) real-data** (the 2014-to-latest history from the recorded publisher inputs under K37, plus the named flash, nowcast and degraded cases). The oracle is a test oracle, not a second implementation of the formula for use.
- **D-20:** The freeze is mechanical: a script computes the methodology hash, regenerates the goldens, writes the manifest, and a test replays the goldens from the frozen file. The goldens are generated by the notebook-phase code **and** validated by the oracle for the synthetic tiers; real-data goldens are validated by a second route where one exists (a hand recomputation of one print from raw inputs in the notebook).

### Notebooks and dependencies
- **D-21:** Notebooks are Jupyter `.ipynb` files with outputs committed, executed non-interactively (for example with `nbclient`) so that "every number comes from a cell that was run" is checkable; a test re-executes the notebook offline from the committed inputs and compares its key results with the stored ones. The research dependency group in `pyproject.toml` gains exactly the packages this needs (pandas, numpy, matplotlib, jupyter execution packages), pinned to exact versions read from the package registry on the day, with `uv.lock` committed. `statsmodels` and notebooks never enter the service image (brief section 10); the Python floor decision (research suggests `requires-python >=3.12`) stays open and is not settled by this phase.
- **D-22:** The results document is `docs/PROTOTYPE.md`, written for the owner in plain language: what was run, the first real history (a table of monthly scores and one or two charts), band frequencies with intervals, pillar correlations, the 2020 distortion, the variant table, the diagnostics, the G2 trigger verdict stated as met or not met, every assumption and gap, a "Sources and modifications" section (D-03), and the owner decisions still needed. Each number cites the notebook and cell; the document is built from the executed notebook, not retyped.

### Claude's Discretion
- File and function names under `research/phase1/`, notebook split and order, chart styling (the `dataviz` skill may be used), the exact numbers in the pre-registered file (subject to D-14), and how many plans the phase is split into. A natural split: census and inputs first; pre-registration and methodology file; formula and tests; oracle and synthetic goldens; real-data run and diagnostics; variants; modes and cases; freeze, goldens and `docs/PROTOTYPE.md`.
- Whether the real-data run uses weekly-to-monthly aggregation inside the formula module or a preprocessing step, provided S6 holds (aggregation is part of the frozen formula and covered by goldens).

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Contract and specification
- `BUILD_BRIEF.md` — section 5 (locked decisions D1-D12), section 7 (RI-1, RI-2), section 8 (phase 1 work, exit test, gate G2), section 9 (G2 and the stop conditions), section 10 (rules of work: report only what was run; one methodology change means a new version).
- `docs/GLI-design-report.md` — the formula table ("GLI v1.0 scores growth against ten years of history"), the bands paragraph, "Why 40/35/25 wins, narrowly", the dollar-index paragraph, the series table and its traps, the nowcast rules, and the closing paragraph of "Five phases" (what to do if pillars 1 and 2 correlate above roughly 0.8 or band frequencies are far from 16/15/38/15/16).

### Decisions and sources
- `docs/DECISIONS.md` — K15 to K35 (Phase 1 results, especially K25, K28, K29, K33, K35) and K36 to K38 (this phase's opening decisions). K24, K26, K27, K30, K32 (answered by K36), K31 (answered by K37) and K33 are the status of the open items.
- `docs/SOURCES.md` — § "Twelve inputs", § "Series-table rows: primary and fallback", § "K33 deeper look" (time bases, Japan M2 options, China M2 candidates), § "Findings by source", § "FRED access route", § "Terms of use".
- `research/phase0/series_catalog.json` — the draft machine-readable catalog of the twelve inputs (units, time bases, routes, plausibility-band rule, cross-checks).

### Research
- `.planning/research/ARCHITECTURE.md` — § "Golden file format (language-neutral)", § "Implicit design details to settle" (S1 to S7), § "Build Order" for the notebook phase, Pattern 1 (one vectorised pipeline, a print is its last row), Anti-Pattern 1 (a second implementation of the formula).
- `.planning/research/PITFALLS.md` — C1 (units), C2 (time bases), C3 (vintages), C5 (no returns data in this phase), C8 to C12 (yardstick, clipping, effective weights, China dominance, dollar-pillar direction, enlargement steps, seasonality), C17 to C19 (reproducibility, goldens must not be generated only by the code under test).
- `.planning/research/SUMMARY.md` — Phase 1 (brief) implications.

### Planning
- `.planning/ROADMAP.md` — GSD Phase 2 goal, success criteria, gate and notes. `.planning/REQUIREMENTS.md` — RI-1, RI-2.

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- `research/phase0/recorder.py`: `Recorder("<family>").fetch(name, url, ext, parity=..., ...)`, `fact()`, `record()`, `load_evidence(family)`; decoded-body fixtures with JSON sidecars, 2 s per host, redaction, `HostDenied`/`FetchError`. Reuse it for every history pull.
- `research/phase0/clients.py` (pinned `httpx` 0.28.1 and `httpx2` 2.16.2), `research/phase0/parse_pboc.py` (PBOC table parser, row-label based), `research/phase0/scrub_check.py` (secret scan with per-family allowlists in `scrub_allowlist.d/`), `research/phase0/render_call_log.py` (call log from sidecars).
- `research/phase0/series_catalog.json`: the twelve inputs with units, time bases and fixtures; `tests/fixtures/<family>/` holds 496 scanned files (242 recorded calls) from Phase 0 including the bounded recent windows for every input.
- The pytest scaffold (`research/phase0/tests/`, `--families` option, 316 tests) and the `pyproject.toml` `research` dependency group.

### Established Patterns
- Evidence first: every claim cites a fixture or a run; a row is "confirmed" only with a fixture behind it.
- Same-wave plans write disjoint files and gate on their own families (`--families=...`); the whole-suite run and whole-tree scrub run once at a wave join.
- Decisions and deviations go in `docs/DECISIONS.md` as numbered rows with a Reason cell that cites evidence (a lint enforces three cells and an existing evidence path).
- Executors run in isolated worktrees; compound git commands are refused there, so run git one command per call.

### Integration Points
- The `pyproject.toml` `testpaths` and `pythonpath` cover `research/phase0` only; Phase 2 adds `research/phase1` without breaking the Phase 0 suite (316 tests must still pass).
- Network: only the hosts allowed in the `glisy` environment are reachable; a proxy 403 is a policy denial, not a source failure. The FRED API key is proxy-injected for `api.stlouisfed.org` and is not used here (D-12 uses `fredgraph.csv`).
- Build environment: Python 3.13, uv 0.11, x86-64 Linux; PyPI is reachable for installing the pinned research packages.

</code_context>

<specifics>
## Specific Ideas

- The expected band frequencies 16/15/38/15/16 are exactly those of a uniform 0-100 headline, which is the property a correctly standardised index should approximately show; deviations carry information about how non-stationary the growth signals are.
- A quick sanity check worth running early: the sign and rough size of each pillar in 2020-2021 (net liquidity expansion), 2022-2023 (tightening, TGA and ON RRP swings) and 2025-2026, so that the first real history can be read against well-known episodes without using any returns data.
- The Japan M2 and PBOC history questions are the two places where the first plan may find that January 2003 inputs do not exist; the stop rule in D-07 exists for that.

</specifics>

<deferred>
## Deferred Ideas

- Any use of returns, equity or price series, and the pre-registered validation protocol: GSD Phase 3 (brief phase 2).
- ALFRED vintage backfill, connectors, the append-only store, `gli run` and `gli verify`: GSD Phase 4 (brief phase 3).
- Choosing `httpx` or `httpx2` for the service (K24), the base image and the SQLite source: before the connectors (Phase 4) and at G4.
- K26 (Fed direct fallback), K27 (the three ICE files in the repository), K30 (FRED scraping line), K33 (how Japan M2 and China M2 combine and are cross-checked): open owner items; this phase only reports what the data show about K33.
- An independent China M2 cross-check (K33 options b to d) and the Eastmoney and Sina hosts: not pursued.
- The Python version floor and the package skeleton: Phase 4.

</deferred>

---

*Phase: 2-Notebook prototype (brief phase 1)*
*Context gathered: 2026-11-17*
