---
id: SEED-261212-data
status: dormant
planted: 2026-12-12
planted_during: Phase 5 G4 host work (owner dev notes)
trigger_when: before G5 and during Phase 6, the parallel run
scope: unknown
---

# SEED-261212-data: Is the data correct? (validation card)

## Why This Matters

Dev note (owner, 2026-12-12): is the data correct?

## Proven so far (offline and on the host)
- The formula reproduces the golden files offline; the methodology hash is frozen.
- `gli verify` recomputes every stored print from the stored inputs: 156 prints, 0 mismatches on the OpenClaw host after the first live run (relayed by the owner).
- All five primary connectors returned ok on 2026-12-12; the live shape canary was clean on 2026-12-04 from the build container.

## Not proven
- The live-fetched values were never compared with the golden files or with the publishers' own numbers.
- The 2014 to 2025 history rests on the recorded Phase 1 history, not on live fetches; the live PBOC pages hold only 22 months.
- China M2 has a single source and no independent cross-check; the time bases of US M2, PBOC total assets and China M2 rest on publisher text (K33, K56).
- The vintage basis for non-US series begins at the first fetch (2026-11-17) under `us_pit`.
- The legacy agent's index is the thing this replaces; its values were never reproduced.

## How to close it
- A value-by-value spot check of the last 24 months against FRED, ECB, BOJ, NY Fed and PBOC published numbers.
- A comparison of the live fetch with the recorded history where they overlap.
- Phase 6, the parallel run against the legacy agent, and gate G5. Never mark an exit test passed on reasoning alone.

## Scope Estimate

**Unknown**: run `/gsd-capture --seed --enrich SEED-261212-data` to estimate effort.
