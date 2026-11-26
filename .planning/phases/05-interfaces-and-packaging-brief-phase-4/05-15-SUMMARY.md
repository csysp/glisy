---
phase: 05-interfaces-and-packaging-brief-phase-4
plan: 15
subsystem: docs
tags: [docs, readme, runbook, skill-file, draft, d-02, d-09, rq-2]
status: complete

requires:
  - phase: 05-interfaces-and-packaging-brief-phase-4
    provides: "the fourteen-verb CLI and its parser (05-13, 05-14), the operations registry (05-02, 05-10), the webhook sender (05-04), the dead-man view (05-12), compose.yaml and scripts/build-and-check.sh (05-06), scripts/mcp_smoke.py (05-14)"
provides:
  - "docs/README.md: draft README (what the service is, operations table, quick start, configuration table, exit codes, G4 host steps marked not run)"
  - "docs/RUNBOOK.md: draft runbook (serve, host cron, webhook receiver contract, dead-man watcher, exit codes, restore and verify, troubleshooting, G4 deployment steps marked not run)"
  - "docs/SKILL.md: draft agent skill file (1,100 characters) naming the read tools, gli latest --json as the fallback, the approval and token on gli_run, and the standing line"
  - "tests/service/test_svc_docs_commands.py: documented_commands, parse_problems, inline_problems, reference_problems and the host-step and host-claim checks, with planted bad text proving each can fail"
affects: [05-16 (DECISIONS rows and the gate tests; the docs files exist now), Phase 6 (RQ-2 finalises these drafts), G4 (the host steps in the runbook)]

actuals:
  tokens: 11000
  tasks: 2
  commits: 2

commits: 2
plan_head_before: 2b23d5270f60e77741e94991131501cefa52efa9
plan_head_after: 2f6bfb3471e3ec1a9248a341b0636f02df970964

tech-stack:
  added: []
  patterns:
    - "documentation checked as data: the docs are parsed by the same argparse tree and registry the code uses, so a documented command, flag, route, tool, variable or file that does not exist fails a test"
    - "host-dependent text is fenced by structure: any line naming docker, tailscale, openclaw or the build script must sit under a heading that says G4 (not run yet)"

key-files:
  created:
    - docs/README.md
    - docs/RUNBOOK.md
    - docs/SKILL.md
    - tests/service/test_svc_docs_commands.py
  modified: []

key-decisions:
  - "No owner item decided. The runbook lists the vintage policy of the one live backfill (K126) as an open owner item and shows both commands under the G4 heading"
  - "OpenClaw and Tailscale option names are not written down (no invented flags): the runbook names the report's steps and says to check the exact options on the installed version, because the vendor documentation was unreachable (research assumption A2) and the Serve forwarding is assumption A1"

requirements-completed: [RO-1, RA-1]
---

# Phase 5 Plan 15: README, runbook and skill-file drafts, checked against the code Summary

Three draft documents exist, each marked as a Phase 6 (RQ-2) draft, and a 43-test module proves every `gli` command, inline verb and flag, REST path, MCP tool name, `GLI_` variable and repository path in them exists in the code. Every host-dependent step is under a "G4 (not run yet)" heading and nothing says the image has run on a host.

## Accomplishments

- **`docs/README.md`**: what the service is (a conditions gauge, not a forecast) with the standing line quoted; the operations table in registry order (operation, REST method and path, MCP tool, CLI verb); the six command-line-only verbs; a quick start of `uv sync` and `uv run gli ...` lines; the configuration table of all 15 environment variables the code reads; the exit-code table; and a "G4 (not run yet): host steps" section listing what has not been done.
- **`docs/RUNBOOK.md`**: `gli serve` defaults, `--no-scheduler`, `--tick-minutes`, the start-up checks and the catch-up rule; host cron entries (`gli run --json`, a Monday and a daily entry with `CRON_TZ=America/New_York` stated) and why they are safe beside the scheduler (idempotent run, single-run lock, exit 4); the webhook receiver contract (three events and when each is sent per K149 and K155, body fields, headers, the HMAC check in seven steps, de-duplication on `event_id`, retry and best-effort delivery); the dead-man watcher (poll `GET /v1/freshness`, alert on `deadman.overdue`, a failed poll, or heartbeats stopping for `GLI_DEADMAN_DAYS`); exit codes with the REST statuses; restore with `gli verify --json`, `--replay` and `--goldens`; a troubleshooting table (421, 401, 400, 409, exit 4, exit 2, SQLite floor, malformed variable); and the G4 deployment steps.
- **`docs/SKILL.md`**: front matter (`name: gli`), the read tools, `gli latest --json` in a fenced block as the fallback, `gli_run` needing the owner's approval and over HTTP the bearer token, the standing line, and a heading "Installed at G4 (not run yet)". 1,100 characters, under the 2,000 cap.
- **`tests/service/test_svc_docs_commands.py`** (43 tests): see Evidence.

## Task Commits

1. Task 1 (tracer): `3ab7cb6` docs(05-15): README draft and the documented-commands test against the real parser
2. Task 2: `2f6bfb3` docs(05-15): runbook and skill-file drafts, G4 host steps marked not run yet

Tracer gate: after Task 1 the `<verify>` command was re-run end to end (14 passed) before the runbook and skill file were written.

## Evidence (everything below was run in this worktree)

- Task 1 verify, `uv run --group research pytest -q tests/service/test_svc_docs_commands.py`: `14 passed`. After Task 2: `43 passed in 0.45s`.
- Tokens-only scrub of the three drafts: `scrub check: 3 files scanned, 0 hits`, exit 0.
- Acceptance greps: `grep -c 'gli latest --json' docs/README.md` 1; `docs/SKILL.md` 1; `grep -c 'def documented_commands'` 1; `grep -c 'G4 (not run yet)' docs/RUNBOOK.md` 3.
- `uv run --group research pytest -q tests/service -m "not slow"`: `1523 passed, 2 skipped, 1 deselected in 354.72s`.
- Whole fast suite, `uv run --group research pytest -q -m "not slow"`: `3155 passed, 2 skipped, 19 deselected in 477.80s` (baseline 3,112 passed, 2 skipped, 19 deselected; the difference is the 43 new tests).
- Whole-tree scrub (`research/phase0/scrub_check.py`, no arguments): `scrub check: 1007 files scanned, 0 hits`. `src/gli` tokens-only: `scrub check: 126 files scanned, 0 hits`. The file counts differ from the 1,013 and 178 in the resume log because this worktree holds only tracked files; no hit in either.
- Freeze check: `git diff --stat` from the plan base to HEAD lists four files (the three drafts and the test); the diff of `methodology`, `research/phase1`, `research/phase2`, `tests/golden`, `tests/oracle`, `docs/PROTOTYPE.md`, `docs/VALIDATION.md`, `docs/DECISIONS.md`, `.planning/STATE.md` and `.planning/ROADMAP.md` is empty. The methodology file SHA-256 is `829b5693...f8c`, unchanged.
- Quick-start commands run offline in a scratch store (not claimed in the docs beyond "written for a development checkout"): `gli backfill --policy latest --recorded-history .` stored 152 prints for 2014-01 to 2026-08 in about 50 s; `gli latest --json` answered; `gli verify` reported `verify: 152 prints checked, 0 mismatches`.
- The test module is also run against deliberately bad text: a planted `gli frobnicate`, `gli history --bogus`, a wrong `--policy` choice, a drifted operations table, a forbidden name, a secret-shaped string, a real-looking URL, a tailnet name, an unknown route, tool and file, a host word outside a G4 heading, a non-G4 heading naming G4, and claims such as "The image was built on the host." are each reported.

## What the test module checks

- Every `gli` command in a fenced block (including indented blocks, `uv run` prefixes, environment assignments, crontab lines, `&&` chains and continuations) parses with `cli._build_parser({})` plus the verb module's `<prefix>_arguments`.
- Inline `gli <verb> ...` spans name a real verb and real flags; standalone `--flag` spans exist on some verb.
- The README operations table equals `OPERATIONS` (name, method, path, `gli_` tool, verb); every verb in `cli.VERBS` is named.
- Every `GLI_` name in any draft appears in the code, scripts, compose file or Dockerfile; every name `config.py` mentions is in the README.
- Every REST path, tool name and repository path named exists; the standing line is quoted exactly and `disclaimer.IN_FORCE == "standing"`.
- Neither forbidden dollar-index name (built from halves), the phrase the plan forbids, a 32-character token shape, a `.ts.net` name, nor a URL outside loopback and angle-bracket placeholders appears.
- Host words sit under a "G4 (not run yet)" heading (nested headings count), every heading naming G4 says "not run yet", and no sentence claims the image was built, run or deployed.
- The skill file is under 2,000 characters and names `gli latest --json`, `gli_latest`, `gli_status`, `gli_run`, the owner's approval and the bearer token.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 2 - Missing critical functionality] The variable check reads the whole code base, not only `config.py`**
- **Found during:** Task 1
- **Issue:** the plan says every `GLI_` name in the README must appear in `src/gli/config.py`, but `GLI_CANARY` (`src/gli/canary.py`), `GLI_G4_APPROVED` and `GLI_PLATFORMS` (`scripts/build-and-check.sh`) are real variables the docs rightly name.
- **Fix:** documented names must appear in `src/gli`, `scripts`, `compose.yaml` or the Dockerfile; the other direction (every name `config.py` mentions is in the README) is as planned.
- **Files modified:** `tests/service/test_svc_docs_commands.py`
- **Commit:** 3ab7cb6

**2. [Rule 2 - Missing critical functionality] Extra checks beyond the plan's list**
- **Found during:** Task 2
- **Issue:** the plan's behaviour list checks fenced commands only; a wrong verb or flag in prose (for example `gli frobnicate` in a sentence) would pass.
- **Fix:** added the inline verb and flag check, a check that links between the drafts resolve, a secret-shape and URL check, and a claim check that ignores negated sentences ("No image has been built").
- **Commit:** 3ab7cb6, 2f6bfb3

**3. [Plan wording] The README links to the runbook and skill file only in Task 2**
- **Issue:** Task 1's verify must pass before those files exist, and the link-resolution test would fail on dangling links.
- **Fix:** the Task 1 README names them in prose; Task 2 adds the links once the files exist.
- **Commit:** 2f6bfb3

The plan's `Rules` line names the branch `claude/admiring-meitner-yupx2k`; this run was dispatched into the worktree branch `worktree-agent-a15b71d86fd050fb2` and the HEAD and base assertions of the dispatch passed, so work stayed there. Nothing was pushed or merged.

## Known Stubs

None. The `<install-dir>`, `<store-path>`, `<path-to-copy>` and `<your-tailnet-name>` stand-ins in the runbook are deliberate placeholders for the owner's own values, not stubs.

## Unverified and not run

- Every step under a "G4 (not run yet)" heading: the image build and check, `docker compose up`, Tailscale Serve, `openclaw mcp add` with the include filter and approval prompt, `openclaw mcp doctor --probe`, the live ALFRED backfill, the canary, the webhook receiver check and the FRED key file. None was run; the OpenClaw and Tailscale steps are as the design report describes them and no option names were written down.
- The example cron times are an example, not a tested schedule; `CRON_TZ` support depends on the host's cron implementation (the runbook says so).
- The copy of the `-wal` and `-shm` files in the restore step is general SQLite practice, not something this plan exercised.

## Threat Flags

None. The drafts add no endpoint, auth path or file access; they describe existing surfaces. T-5-50 is mitigated by the parser-checked commands, the G4 headings and the host-claim check; T-5-51 by angle-bracket stand-ins and the secret-shape, URL and tailnet-name checks plus the tokens-only scrub.

## Self-Check: PASSED

- `docs/README.md`, `docs/RUNBOOK.md`, `docs/SKILL.md`, `tests/service/test_svc_docs_commands.py`: all present.
- Commits `3ab7cb6` and `2f6bfb3` are on the branch; `git rev-list --count 2b23d527..HEAD` was 2 before this summary.
