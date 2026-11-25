
## Plan check (2026-11-25, continuing session)
- gsd-plan-checker on plans 05-01 to 05-16: 1 blocker, 2 warnings, 1 info.
- Blocker (SVG for every official print vs live prints only): owner ruling 2026-11-25 "Live prints only" (asked in chat). Plans 05-01 (K155 text) and 05-16 (K167, G4 review list) amended so the reading is recorded as the owner's ruling, not left for G4; no code plan changes (05-08 and 05-16 gate test already implement live-only).
- Warning, plan 05-01 has 11 files and 3 tasks (above the 8-file guide): accepted as written; it states its own overage and the work is one scaffold that cannot be split without leaving the suite red between waves.
- Warning, 05-01 writes DECISIONS rows K140 to K155 early (05-16 writes K156 to K167): accepted, same pattern as Phase 4 plan 04-02 (the lint in 05-01 needs the section to exist); the guard-change rows stay four separate rows.
- Info, plan 05-03 adds golden SVGs under tests/fixtures_service (a service-owned synthetic root, not the recorded fixture trees): accepted, recorded as K157.
- Next: wave 1 = 05-01 alone.

## Wave 1 merged (2026-11-25T17:46:41Z)
Plan 05-01 (fastapi, uvicorn, mcp exact pins and lock-diff; Phase 5 DECISIONS section K140-K155 with lint; guard amendments; shared world and three-surface test helpers) merged. Gate on merged tree: 2,537 passed, 2 skipped, 19 deselected; scrub 1013 files 0 hits; src/gli tokens-only 104 files 0 hits; tests/fixtures_service 7 files 0 hits; lock ok (88 packages); methodology hash unchanged. Interfaces: tests/service/svc_worlds.py and svc_surfaces.py; only src/gli/mcp_server.py may import mcp; a mounted MCP app cannot be reused across clients (single-entry session manager); DECISIONS rows from K156 only by plan 05-16. Next: wave 2 = 05-02, 05-03, 05-04, 05-05, 05-06.
