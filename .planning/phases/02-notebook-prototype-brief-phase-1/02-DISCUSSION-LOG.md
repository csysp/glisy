# Phase 2: Notebook prototype (brief phase 1) - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-11-17
**Phase:** 2-Notebook prototype (brief phase 1)
**Mode:** `--auto`. No questions were put to the owner in this step; the recommended option was selected for each gray area. Two owner questions were asked in chat immediately before (K36, K37) and their answers are carried in as decisions D-01 and D-02.
**Areas discussed:** Formula code location, Real-data handling, History census and stop conditions, Methodology file and freeze, Variants, Pre-registration, Formula implementation, Nowcast and degraded rules, Golden files, Notebooks and dependencies, Results document

`[--auto] Selected all gray areas: Formula code location, Real-data handling, History census and stop conditions, Methodology file and freeze, Variants, Pre-registration, Formula implementation, Nowcast and degraded rules, Golden files, Notebooks and dependencies, Results document.`

---

## Formula code location (owner answered in chat: K36)

| Option | Description | Selected |
|--------|-------------|----------|
| Research code only | Formula under research/, no src/gli until G2 is approved | ✓ |
| Pure library now | No-I/O src/gli/core now so the formula exists once from the start | |

**User's choice:** Research code only (owner, 2026-11-17)

---

## Real-data handling (owner answered in chat: K37)

| Option | Description | Selected |
|--------|-------------|----------|
| Publisher values | Publisher sources where they exist; the three copyright-tagged FRED mirrors replaced by publisher values; private repo | ✓ |
| Commit everything | All inputs as downloaded including the copyright-tagged mirrors | |
| Synthetic only in git | Real data kept out of git | |

**User's choice:** Publisher values (owner, 2026-11-17)

---

## History census and stop conditions

| Option | Description | Selected |
|--------|-------------|----------|
| Census first, stop on a missing pillar history | First plan checks history for all twelve inputs before any index value; stop and tell the owner if a pillar input has no history back to 2003-01 apart from the known Japan M2 gap | ✓ |
| Compute first, report gaps at G2 | Run the formula on whatever exists and describe gaps at the gate | |
| Substitute a nearby source | Fill gaps with a stand-in series | |

**User's choice:** `[auto]` Census first, stop on a missing pillar history (recommended default)
**Notes:** Substituting silently is excluded by the brief's G1 rule; the PBOC fixtures cover only 2025 onward, so the pre-2025 tables are the main risk.

---

## Methodology file and freeze

| Option | Description | Selected |
|--------|-------------|----------|
| TOML file at methodology/gli-v1.0.toml with SHA-256 of its bytes; change means a new file | Language-neutral, hashed, versioned | ✓ |
| Parameters in code constants | Not language-neutral, not hashed | |

**User's choice:** `[auto]` TOML file with hash (recommended default)

---

## Variants

| Option | Description | Selected |
|--------|-------------|----------|
| Fixed grid, reported only, never adopted, committed before the first look | Normalisation, window, growth, weights, pillar-1 split, clip, month-end handling, Japan M2 start, China assets history, dollar pillar | ✓ |
| Search for the best variant | Tune parameters to improve behaviour | |

**User's choice:** `[auto]` Fixed grid, reported only (recommended default)
**Notes:** Tuning is excluded because D4's parameters change only through G2.

---

## Pre-registration

| Option | Description | Selected |
|--------|-------------|----------|
| Commit a pre-registered file defining "far from 16/15/38/15/16" and the correlation trigger before any index value exists | Block bootstrap with fixed block length, resamples and seed | ✓ |
| Judge "far" by eye at G2 | Report band frequencies and decide afterwards | |

**User's choice:** `[auto]` Pre-registered file (recommended default)

---

## Formula implementation

| Option | Description | Selected |
|--------|-------------|----------|
| One vectorised pipeline in research code, with causality, import-boundary and dollar-sign tests | Print is the last row of the history pipeline; Phi via math.erf | ✓ |
| Separate history and print code paths | Two code paths for one formula | |

**User's choice:** `[auto]` One vectorised pipeline (recommended default)

---

## Nowcast and degraded rules

| Option | Description | Selected |
|--------|-------------|----------|
| Define as methodology-file mode tables and pin one flash, one nowcast and one degraded case in goldens | Requirements RI-3 and RI-4 are delivered in Phase 4 | ✓ |
| Leave modes to the service phase | Define nothing here | |

**User's choice:** `[auto]` Mode tables and pinned cases (recommended default)

---

## Golden files

| Option | Description | Selected |
|--------|-------------|----------|
| Three tiers: hand-checkable synthetic, full-spec synthetic checked by an independent plain-Python oracle, real data | Tolerant comparison with stated tolerances | ✓ |
| Real-data goldens generated only by the code under test | Self-confirming | |

**User's choice:** `[auto]` Three tiers with an independent oracle (recommended default)

---

## Notebooks and dependencies

| Option | Description | Selected |
|--------|-------------|----------|
| Executed .ipynb with outputs committed, re-executed offline by a test, exact-pinned research dependencies | Statsmodels and notebooks stay out of the image | ✓ |
| Scripts only, no notebooks | Loses the "every number from a run cell" check | |

**User's choice:** `[auto]` Executed notebooks (recommended default)

---

## Results document

| Option | Description | Selected |
|--------|-------------|----------|
| docs/PROTOTYPE.md built from the executed notebook, written for the owner | Includes sources and modifications section and the G2 trigger verdict | ✓ |
| Notebook only | Owner reads raw notebooks at G2 | |

**User's choice:** `[auto]` docs/PROTOTYPE.md (recommended default)

---

## Claude's Discretion

- Names and layout under `research/phase1/`, notebook split, chart styling, the numbers in the pre-registered file (subject to the structure above), and the number of plans.

## Deferred Ideas

- Returns data and the validation protocol (GSD Phase 3); ALFRED backfill, connectors, store (Phase 4); K24, K26, K27, K30, K33 owner items; independent China M2 cross-check; Python floor and package skeleton.

---

## Addendum after phase research (2026-11-17)

The phase researcher found that the D-12 fixture path would break the frozen Phase 0 suite, that the PBOC Balance Sheet is missing for some early years (BIS is the report's named backfill), that ON RRP should be a Wednesday stock from a different NY Fed endpoint, that the first computable print depends on the Japan M2 treatment, and that a bare bootstrap-interval rule for "far from 16/15/38/15/16" fires far too often on a stationary index. The orchestrator recorded the resolutions as D-23 to D-34 in CONTEXT.md (all `--auto`, recommended options) and as rows K39 and K40 in `docs/DECISIONS.md`. Alternatives considered and not chosen: editing the frozen Phase 0 tests and call log to admit the new fixtures (rejected: rewrites frozen evidence); stopping the phase for the owner on the PBOC gaps (rejected: BIS is the report's own backfill, and the stop rule stays for inputs with no source); freezing "no splice" for Japan M2 (rejected: first print would move to 2014-03, away from the brief's January 2014); a human checkpoint before installing the six well-known packages (rejected: owner chose gates-only autonomy, and the orchestrator checked the PyPI records).
