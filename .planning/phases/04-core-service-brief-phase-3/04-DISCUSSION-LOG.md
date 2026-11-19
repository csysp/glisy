# Phase 4: Core service (brief phase 3) - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.

**Date:** 2026-11-19
**Mode:** `--auto`. One owner question was asked first (K24, HTTP client): the owner chose `httpx2` 2.16.2 (recorded as K94). Every other area took the recommended option and is a working reading, reversible at G4.
**Areas:** package layout and tooling, store and prints, connectors, run/lock/verify, tests; then eight research questions (addendum).

Alternatives considered and not chosen: httpx 0.28.1 or requests (owner chose httpx2); pure library under `src/gli/core` only without connectors (rejected: roadmap scope); one link row per observation (research S13 prefers a high-water mark and digests); storing the regime change in the print (derived on read instead); a human checkpoint before `uv lock` (automated lock-diff instead); running the live ALFRED backfill in this phase (deferred behind an owner action because K30 is open); retrying the dead PBOC 2009 to 2014 pages (needs an owner go-ahead).
