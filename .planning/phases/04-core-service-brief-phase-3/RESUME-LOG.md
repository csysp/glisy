# Phase 4 resume log

## Wave 1 (plan 04-01) merged 2026-11-24
- `src/gli` scaffold (uv_build, console script `gli`, lazy CLI dispatcher, exit codes 0/1/2/4/64), D-05 runtime deps; uv.lock gained exactly annotated-types, pydantic, pydantic-core, typing-inspection (+ project rename); six frozen guards amended minimally; service test infra (socket guard, canary marker); build/test commands cover src.
- Gates on merged tree: 1,644 passed, 1 skipped (canary), 18 deselected; scrub 1013 files 0 hits; freeze checks (v1 and v2) identical, doc check 0, order test 33 passed; `gli --version` prints `gli 0.1.0`; frozen paths and DECISIONS unchanged. A first attempt of this plan was cut off by a usage limit with no output; the retry succeeded.
- Needed from plan 04-02 (wave 2): DECISIONS rows K113+ for the six guard amendments and the project rename gli-phase0-research -> gli.
- Not run: Python 3.14, Alpine image.
- Next: wave 2 = 04-02 (DECISIONS), 04-03 (formula port), 04-04 (store), 04-05 (HTTP client/secrets/lock), 04-06 (connector contract) in parallel.
