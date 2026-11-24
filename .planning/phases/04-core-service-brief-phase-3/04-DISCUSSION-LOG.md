# Phase 4: Core service (brief phase 3) - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-11-24
**Phase:** 4-Core service (brief phase 3)
**Areas discussed:** History and print links; Regime change and Flash; Dependencies and layout; FRED key and live data; Process (main merge)

---

## History and print links

| Option | Description | Selected |
|--------|-------------|----------|
| Final, origin=backfill | kind='final', origin='backfill', explicit vintage_basis, never shown as live | ✓ |
| Separate history table | Own table for backfill prints | |

| Option | Description | Selected |
|--------|-------------|----------|
| High-water mark + digests | Stored mark, known_at cutoff, per-series digests (~12 rows/print) | ✓ |
| One link row per observation | Literal D9 reading, ~25,000 rows/print | |

**User's choice:** both recommended options.

## Regime change and Flash

| Option | Description | Selected |
|--------|-------------|----------|
| Derive on read | Compute the two-consecutive-prints rule from stored prints | ✓ |
| Store it on each print | Write the flag at print time | |

| Option | Description | Selected |
|--------|-------------|----------|
| Whatever is complete | Carry the rest; report fresh_weight_share and degraded | ✓ |
| Wait for a fixed set | Publish only when a defined set is in | |

**User's choice:** both recommended options.

## Dependencies and layout

| Option | Description | Selected |
|--------|-------------|----------|
| Add pydantic + tzdata | with httpx2, pandas, numpy; uvicorn later | ✓ |
| Only the brief's list | dataclasses, stdlib zoneinfo | |

| Option | Description | Selected |
|--------|-------------|----------|
| src/gli, ported once | Single implementation; research copy and oracle kept as checks | ✓ |
| Import the research copy | Service imports research tree | |

**User's choice:** both recommended options.

## FRED key and live data; main merge

| Option | Description | Selected |
|--------|-------------|----------|
| Offline now, live when key arrives | Fixtures prove backfill; key from env or mounted file | ✓ |
| Block until key supplied | Pause the phase | |

| Option | Description | Selected |
|--------|-------------|----------|
| Stay on branch, owner merges | Agent never pushes or merges to main | ✓ |
| Agent merges when exit passes | Rebase on current main, then merge | |

**User's choice:** both recommended options.

## Claude's Discretion

Schema details, module layout, CLI flags, lock and retry specifics, spike choices (ALFRED pagination, completeness predicate, SQLite source).

## Deferred Ideas

Band-trigger v1.1; live canary and live backfill (key); ARM64 reproduction; G4 items; PBOC 2011 to 2014; ECB equity-index history; akshare host; China M2 single-source review.
