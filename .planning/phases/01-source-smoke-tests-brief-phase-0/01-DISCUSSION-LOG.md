# Phase 1: Source smoke tests (brief phase 0) - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-11-16
**Phase:** 1-Source smoke tests (brief phase 0)
**Mode:** `--auto`. No questions were put to the owner in this step; the recommended option was selected for each. The owner chose "gates only" autonomy at kickoff (K7) and will review at G1.
**Areas discussed:** Scope of "every endpoint", FRED access route, Smoke-test code and HTTP client, Fixtures, Series catalog, Terms of use, China, Release calendars

`[--auto] Selected all gray areas: Scope of "every endpoint", FRED access route, Smoke-test code and HTTP client, Fixtures, Series catalog, Terms of use, China, Release calendars.`

---

## Scope of "every endpoint"

| Option | Description | Selected |
|--------|-------------|----------|
| Primaries, fallbacks and the unverified table | Call each primary and each named fallback, and check every row of the report's unverified table that an HTTP call can reach; list the rest as not run | ✓ |
| Primaries only | Call only the primary source per input | |
| Everything including host checks | Also attempt deployment-host items now | |

**User's choice:** `[auto]` Primaries, fallbacks and the unverified table (recommended default)
**Notes:** Host-dependent items cannot be run from this container and are listed as not run. Validation-target candidates are added as metadata only; no returns data is loaded.

---

## FRED access route

| Option | Description | Selected |
|--------|-------------|----------|
| Evidence-ordered: v2 header, then key-free CSV, then v1 only via owner | Try each and choose by whether it serves vintages | ✓ |
| Ask the owner now for the key as an environment variable | Enables v1 directly, but stores the key in plain text on the environment | |
| v2 only | Simplest, vintage coverage unknown | |

**User's choice:** `[auto]` Evidence-ordered (recommended default)
**Notes:** If no route serves vintages from the container, it is raised at G1 rather than worked around.

---

## Smoke-test code and HTTP client

| Option | Description | Selected |
|--------|-------------|----------|
| Throwaway scripts in `research/phase0/`, both clients tested | No `gli` package yet; `httpx` and `httpx2` both exercised for parity evidence | ✓ |
| Start the `gli` package now | Would write package code before G2 | |
| One client only | Leaves the owner's `httpx` vs `httpx2` decision without evidence | |

**User's choice:** `[auto]` Throwaway scripts, both clients (recommended default)
**Notes:** The client choice itself is left to the owner at G1.

---

## Fixtures

| Option | Description | Selected |
|--------|-------------|----------|
| Raw bytes plus JSON sidecar, small windows, scrubbed, committed | Same shape the store will keep; secret scan before commit | ✓ |
| Cassette tool (vcrpy) | Records query strings, so needs careful filtering | |
| Full histories as fixtures | Large; phase 1's job | |

**User's choice:** `[auto]` Raw bytes plus sidecar (recommended default)
**Notes:** Repository confirmed private on 2026-11-16, so committing fixtures is internal use, subject to the terms review.

---

## Series catalog

| Option | Description | Selected |
|--------|-------------|----------|
| Draft JSON catalog in `research/phase0/` | Language-neutral, one record per input, tied to fixtures | ✓ |
| Prose only in `docs/SOURCES.md` | Not machine-readable for phase 1 | |

**User's choice:** `[auto]` Draft JSON catalog (recommended default)

---

## Terms of use

| Option | Description | Selected |
|--------|-------------|----------|
| Fetch and quote each source's terms; stop on a forbidding term | Evidence-based review recorded in `docs/SOURCES.md` | ✓ |
| Defer terms to G4 | Risks building on a source that forbids the use | |

**User's choice:** `[auto]` Fetch and quote (recommended default)

---

## China

| Option | Description | Selected |
|--------|-------------|----------|
| PBOC pages as primary, BIS as backfill check, report plainly at G1 | Locate links from index pages, parse by row label | ✓ |
| Adopt a third-party scraper library | Report allows it only as a cross-check | |

**User's choice:** `[auto]` PBOC primary (recommended default)
**Notes:** If a pillar input has no working source, stop; no silent substitution (brief section 9).

---

## Release calendars

| Option | Description | Selected |
|--------|-------------|----------|
| Record stated schedules and observed lags | Feeds the Flash definition question without settling it | ✓ |
| Fixed rules from the report | Unverified | |

**User's choice:** `[auto]` Record stated and observed (recommended default)

---

## Claude's Discretion

- Names and layout inside `research/phase0/`, fixture window sizes, pause lengths, layout of `docs/SOURCES.md`, number of plans.

## Deferred Ideas

- Full-history pulls and index computation (brief phase 1).
- Any returns data (brief phase 2).
- Production connectors (brief phase 3).
- Deployment-host reachability and the weekly canary (brief phase 5).
- `httpx` vs `httpx2`, base image, and the "no server code before G2" reading for a pure library: owner decisions at G1.
