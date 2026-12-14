---
id: SEED-261214-formula
status: dormant
planted: 2026-12-14
planted_during: Frontend slice 1 planning (owner dev note)
trigger_when: during the parallel run (Phase 6), before G5
scope: unknown
---

# SEED-261214-formula: GLI formula review card

## Why This Matters

Dev note (owner, 2026-12-14): create a GLI formula review card.

The service reproduces the frozen GLI v1.0 formula exactly (methodology hash `829b5693...800f8c`), but reproducing a formula is not the same as the formula being right. This card is a deliberate, written review of the formula itself: its parts, its weights and its known weak points. It is a review, not a change. Any change it recommends is a new methodology version (full history recomputed, overlap period, no silent edits).

## What the review covers (the formula as frozen)

- Growth: `0.5 * [2 * ln(Lt / Lt-6)] + 0.5 * ln(Lt / Lt-12)` for each pillar level `L`.
- Three pillars: central bank liquidity (40%), broad money (35%), synthetic dollar index inverted (25%).
- Window-local robust z-score over 120 months, clipped to plus or minus 3.
- Headline `100 * Phi(Z)`; band edges 16 / 31 / 69 / 84.

## Known questions already on record (not re-decided here)

- Band edges (K50): the G2 trigger was met (N = 153; realised shares 35.9 / 24.2 / 26.1 / 2.0 / 11.8 percent against 16 / 15 / 38 / 15 / 16). The empirical-percentile proposal is a named v1.1 candidate, not applied (K68).
- "Twelve inputs" is a reading of an eleven-row table (K19).
- Time bases of US M2, PBOC total assets and China M2 rest on publisher text (K33, K56); China M2 has a single source.
- Japan M2 definition step in 2003 and the PBOC BIS-based months are frozen choices (K68).
- Pillar weights (40/35/25), the 6 and 12 month blend, the 120 month window and the clip at 3 were fixed by the report; none was tuned on this data, and none has been reviewed against alternatives.
- The synthetic dollar index constants and their licence reading (K27).

## Questions the review should answer, each with evidence

- Is each parameter (weights, lookbacks, window, clip) defended by a stated reason, or only inherited?
- How sensitive are the headline and the band shares to each parameter? A one-at-a-time sensitivity run on stored data, with no change to the frozen file.
- Which months move bands under plausible alternatives, and how many?
- Does the growth blend double count the 6 month move inside the 12 month move?
- Are the pillar inputs comparable in scale and time basis (K33 follow-ups)?
- What would a v1.1 look like if the owner wanted one, and what would the overlap period be?

## How to close it

- A written review (suggested `docs/FORMULA-REVIEW.md`) with the sensitivity runs reproducible from stored data; research extra only, never in the image.
- Findings listed as: no action, record only, or v1.1 candidate. Nothing is applied without the owner.
- Evidence rule: report only what was run. Never mark a finding confirmed on reasoning alone.
- Pair it with the parallel run (G5) and the first-month value-by-value data check (`SEED-261212-data`).

## Scope Estimate

**Unknown**: run `/gsd-capture --seed --enrich SEED-261214-formula` to estimate effort.
