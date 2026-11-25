---
phase: 05-interfaces-and-packaging-brief-phase-4
plan: 06
subsystem: packaging
tags: [image, dockerfile, digest-pin, sqlite-floor, static-tests, multi-arch, d-01, d-02]
status: complete

requires:
  - phase: 05-interfaces-and-packaging-brief-phase-4
    provides: plan 05-01 pins (fastapi, uvicorn, mcp), the packaging scan in the D8 guard, DECISIONS K152 (uv 0.11.32)
provides:
  - Dockerfile: two stages, both python:3.14-alpine3.24 pinned by one index digest, exact uv, frozen runtime-only sync, non-root, SQLite floor assertion, healthcheck on /healthz
  - .dockerignore and compose.yaml (loopback-only publish, secrets as mounted files, read-only root filesystem, cap_drop ALL)
  - scripts/build-and-check.sh (G4 only, refuses with exit 2 unless GLI_G4_APPROVED=1)
  - tests/service/test_svc_image_static.py (28 static tests, runtime_closure and wheel_problems over uv.lock)
affects: [05-14, 05-16]

requirements-completed: [RO-4]

actuals:
  tokens: 7600   # chars/4 over the files written (30,304 chars)
  tasks: 2
  commits: 3
plan_head_before: e35d695928d1daefd5158c7bb0af0312914e7e68
plan_head_after: 5daab1137d2a128170e0f018ea54d898598957f8

tech-stack:
  added: []
  patterns:
    - "Dockerfile and compose.yaml are checked as text (no Docker daemon, no YAML parser in the environment)"
    - "uv.lock wheel matrix proved with packaging.markers (Linux, Python 3.14, both architectures) and packaging.utils.parse_wheel_filename"

key-files:
  created:
    - Dockerfile
    - .dockerignore
    - compose.yaml
    - scripts/build-and-check.sh
    - tests/service/test_svc_image_static.py
  modified:
    - .gitignore

key-decisions:
  - "No new decision: the digest was unchanged on re-read, so plan 05-16 records the same value with a new read date"

duration: about 12 min
completed: 2026-11-25
---

# Phase 5 Plan 06: Image packaging and static proof Summary

**A digest-pinned, non-root, loopback-published image definition for the GLI service, with a G4-only build script and 28 static tests that prove every property a text check can prove, including a pure-or-musllinux wheel for each of the 34 locked runtime packages on both x86_64 and aarch64.**

No image was built or run in this plan (D-02): no `docker build`, no `docker run`, no run of `scripts/build-and-check.sh` beyond its refusal path with `GLI_G4_APPROVED=0`. The real build, the SQLite version inside the image and the smoke run are G4 steps.

## Accomplishments

- **Dockerfile.** Builder stage and final stage both `FROM python:3.14-alpine3.24@sha256:5862d971...ab67` (full 64-hex value in the file). `pip install uv==0.11.32` (K152), `uv sync --frozen --no-dev --no-install-project --no-build` then `uv sync --frozen --no-dev --no-editable`; no group, extra or apk. Final stage: user `gli` (uid 10001), `methodology/` copied beside the venv, build-time `python -I` assertion `sqlite_version_info >= (3, 51, 3)`, `ENV GLI_DB GLI_METHODOLOGY PATH PYTHONDONTWRITEBYTECODE`, `VOLUME ["/data"]`, `EXPOSE 8080`, `HEALTHCHECK` on `http://127.0.0.1:8080/healthz`, `ENTRYPOINT ["gli"]`, `CMD ["serve","--host","0.0.0.0","--port","8080"]`. No ARG, no secret-like ENV, `GLI_ALLOW_OLD_SQLITE` never set.
- **.dockerignore** excludes the private and generated paths (`.git .planning .claude research tests docs .venv`, caches, stores, `.env*`, `*.pem`, `secrets`, `scripts`, `BUILD_BRIEF.md`) and keeps `pyproject.toml`, `uv.lock`, `src`, `methodology` in the context.
- **compose.yaml.** Port published as `127.0.0.1:8080:8080` only; environment holds only `GLI_RUN_TOKEN_FILE`, `GLI_FRED_API_KEY_FILE` (both under `/run/secrets/`) and `GLI_ALLOWED_HOSTS` (default loopback); secrets from `./secrets/*`; `read_only`, tmpfs `/tmp`, `no-new-privileges`, `cap_drop: ALL`, `stop_grace_period: 60s`, `restart: unless-stopped`; the optional webhook secrets are a commented block. `.gitignore` gained `secrets/`.
- **scripts/build-and-check.sh.** `set -euo pipefail`; exits 2 with the G4 message unless `GLI_G4_APPROVED=1`; then docker version and the Dockerfile digest, multi-arch OCI build, native build, SQLite-in-image check, non-root check, container on `127.0.0.1:18080` with a 60 s `/healthz` poll, `scripts/mcp_smoke.py` over HTTP and stdio (the smoke script arrives with plan 05-14), a trap that removes the container and volume, a result summary. It sets no token, key or URL.
- **Static tests (28).** Dockerfile: every FROM matches the pinned form with one shared digest, exactly two stages, non-root final USER, healthcheck target, frozen/no-dev flags on both `uv sync` lines, no `--group/--extra/...`, exact `uv==`, no apk, SQLite tuple equals `gli.store.db.MIN_SQLITE`, no ARG or secret-like ENV, entrypoint and CMD, volume. `.dockerignore`, compose ports, compose environment (`*_FILE` under `/run/secrets/` only), hardening, `.gitignore`. Parsers are shown to have teeth on planted defects.
- **Wheel matrix.** `runtime_closure(lock)` walks `gli`'s dependencies through the lock edges (Linux, Python 3.14 markers evaluated with `packaging`, win32-only edges skipped, extras followed, dependency groups not walked); `wheel_problems(lock, names)` requires a `py3-none-any`, `cp314`, or `abi3` (cp3x up to 14) musllinux wheel for each of x86_64 and aarch64. On the real lock it reports no problem. Planted locks (sdist-only, manylinux-only, one architecture, win32-only edge, extras, a research-group edge) are each caught or skipped as specified.

## Facts for plan 05-16 (DECISIONS row inputs)

- **Digest re-read 2026-11-25** from `https://hub.docker.com/v2/repositories/library/python/tags/3.14-alpine3.24`: `sha256:5862d971d1f0ae26b258cefa4e893556b1d3aba81bd2ff30888704ad378bab67`, `last_updated` 2026-11-12T05:08:10Z. Identical to the research value (and to STACK.md's 2026-11-16 read), so it did not move. Re-read again at G4 and change both FROM lines together if it moved.
- **Runtime closure size: 34 packages plus `gli` itself (35 names).** The research counted 35 from `uv export`, which also lists `pywin32` and `httpx2-jsfetch` (win32 and emscripten-only edges); the Linux, Python 3.14 closure here excludes those two and `uv export` gives 36 lines, so 34 is the number the image installs. The research group is excluded (no scipy, statsmodels, matplotlib, pytest, ipykernel, httpx, nbclient).

## Verify results

- `uv run --group research pytest -q tests/service/test_svc_image_static.py` -> `28 passed in 0.33s`
- `bash -n scripts/build-and-check.sh` -> exit 0
- `GLI_G4_APPROVED=0 bash scripts/build-and-check.sh; test $? -eq 2` -> refused, exit 2 (message: "gli: build-and-check runs only after gate G4 is approved ...")
- `uv run --group research pytest -q tests/service/test_svc_guards.py` -> `49 passed in 0.77s` (the D8 scan now covers the packaging files)
- `uv run --group research pytest -q tests/service -m "not slow"` -> `933 passed, 2 skipped, 1 deselected in 244.18s`
- `uv run --group research python -I research/phase0/scrub_check.py --tokens-only src/gli` -> `scrub check: 98 files scanned, 0 hits`
- Acceptance greps: `alpine3.24@sha256:` in Dockerfile = 2; `127.0.0.1:8080:8080` in compose.yaml = 1; `^secrets/` in .gitignore = 1; `GLI_G4_APPROVED` in the script = 2 or more (the guard and its message plus the header comment); `def wheel_problems` = 1.

## Task Commits

1. Task 1 (tracer): `bdc72fd` feat(05-06) Dockerfile, .dockerignore, compose.yaml, .gitignore, static test
2. Task 2 RED: `26ee562` test(05-06) wheel matrix and script guard tests (5 script tests failing, as intended)
3. Task 2 GREEN: `5daab11` feat(05-06) build-and-check script

Tracer gate: the tracer's `<verify>` (the static test) was re-run end to end after the commit and passed before the expansion task started.

## Deviations from Plan

None - plan executed exactly as written. (Small additions inside the plan's intent: the compose hardening and `network_mode` checks, an apk/apt check, and a no-secret scan of the script, all static.)

## Known Stubs

None. `scripts/mcp_smoke.py` is referenced by `build-and-check.sh` and does not exist yet; this is deliberate and named in the plan (plan 05-14 creates it, and the script runs only at G4).

## Threat Flags

None. The packaging adds no network endpoint of its own; the published port is covered by T-5-20 (loopback publish, tested).

## Notes for later plans

- Plan 05-14 must make `gli serve` accept `--host`, `--port` and `--no-scheduler`, serve `/healthz`, and provide `scripts/mcp_smoke.py --url` and `--stdio --`; the Dockerfile CMD, the healthcheck and the script already assume them.
- Plan 05-14 or later wires `GLI_ALLOWED_HOSTS`, `GLI_RUN_TOKEN_FILE` as config; compose already sets them.
- A pre-existing `tests/service/__pycache__/conftest.cpython-313-pytest-9.2.0.pyc` trips the token32 scrub if `tests/service` is scanned with `--tokens-only` including bytecode. It is gitignored and not in the gate's scope (`src/gli` only); not touched here.

## Self-Check: PASSED

- Files found: Dockerfile, .dockerignore, compose.yaml, scripts/build-and-check.sh, tests/service/test_svc_image_static.py, .gitignore edit.
- Commits found in HEAD: bdc72fd, 26ee562, 5daab11.
- Commits measured: 3 (`git rev-list --count e35d695..HEAD` before this SUMMARY commit).
