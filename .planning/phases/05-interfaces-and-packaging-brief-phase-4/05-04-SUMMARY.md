---
phase: 05-interfaces-and-packaging-brief-phase-4
plan: 04
subsystem: webhook-and-settings
tags: [webhook, alerts, settings, secrets, hmac, retry, d-03, d-04, d-07]

requires:
  - phase: 05-interfaces-and-packaging-brief-phase-4
    provides: plan 05-01 scaffold (pinned stack, svc_worlds combined world, DECISIONS K140 to K155)
provides:
  - "Settings fields run_token, webhook_url, webhook_secret, webhook_auth, webhook_allow_http_loopback, allowed_hosts, tick_minutes, deadman_days (masked Secrets where secret)"
  - "config.load_secret generic loader (env or _FILE, shape check, cap), validate_webhook_url, TOKEN_SHAPE, DEFAULT_ALLOWED_HOSTS, DEFAULT_TICK_MINUTES, DEFAULT_DEADMAN_DAYS"
  - "src/gli/webhook.py: EVENTS, Freshness, WebhookEvent, event_id, events_for, sign, send, notify_after_run, notify_run_fault"
affects: [05-09, 05-12, 05-14, 05-16]

requirements-completed: [RA-3, RO-2]

actuals:
  tokens: 13850   # chars/4 over the diff (55,369 chars)
  tasks: 3
  commits: 3
plan_head_before: e35d695928d1daefd5158c7bb0af0312914e7e68
plan_head_after: 0ef534ffb0c69c315f159736fe5d7c33a2d57192

tech-stack:
  added: []
  patterns:
    - "exceptions reduced to a type-name code outside the request call, so URL-bearing exception text is never logged or returned"
    - "one generic load_secret(env, NAME, check=...) serves FRED key, run token, webhook URL and webhook secret"

key-files:
  created:
    - src/gli/webhook.py
    - tests/service/test_svc_settings_p5.py
    - tests/service/test_svc_webhook.py
  modified:
    - src/gli/config.py

key-decisions:
  - "Webhook uses its own httpx2.Client (follow_redirects=False, 10 s timeout) and reuses only httpclient.RETRY_STATUS, ATTEMPTS, wait_seconds and USER_AGENT; PoliteClient is GET-only and host-allow-listed"
  - "Delivery codes: delivered, redirect_refused, rejected_<status>, gave_up_<status>, failed_<ExceptionType>, not_configured"
  - "Default auth mode is hmac when a secret is set, else none; bearer or hmac without a secret is a ConfigError"

status: complete
---

# Phase 5 Plan 04: Webhook sender and Phase 5 settings Summary

**One generic JSON webhook (monday_update, failure, heartbeat) with optional bearer or HMAC-SHA256 header, bounded 2 s / 4 s retry, no redirect following and no URL or secret leakage, proven only against httpx2.MockTransport; plus the run token, Host allow-list, tick and dead-man settings loaded with the FRED-key discipline.**

## What was built

- `src/gli/config.py`: `load_secret(env, name, *, check, max_bytes)` refuses both `NAME` and `NAME_FILE`, reads a regular ASCII file under a cap, and wraps the checked value in a `Secret`. The FRED key now loads through it with its messages unchanged (the 30 tests in `test_svc_secrets.py` pass untouched). New settings: `GLI_RUN_TOKEN(_FILE)`, `GLI_WEBHOOK_URL(_FILE)` (cap 2048 bytes, https only, loopback http only with `GLI_WEBHOOK_ALLOW_HTTP_LOOPBACK=1`, no userinfo, no fragment, no whitespace), `GLI_WEBHOOK_SECRET(_FILE)`, `GLI_WEBHOOK_AUTH`, `GLI_ALLOWED_HOSTS` (default loopback only), `GLI_TICK_MINUTES` (1 to 1440, default 15), `GLI_DEADMAN_DAYS` (above 0 to 60, default 5). Every secret field is masked in `model_dump`, `repr` and JSON.
- `src/gli/webhook.py`: `events_for` (pure) maps a `RunReport` per K149; `send` posts the body with `X-GLI-Event`, `X-GLI-Timestamp` and `Authorization: Bearer` or `X-GLI-Signature: sha256=<hmac over timestamp "." body>`; `notify_after_run` reads stored print rows through `open_reader` (a missing or unreadable store gives events without print details), sends nothing and builds no client without a URL, and never raises; `notify_run_fault` sends one failure with `run:<ExceptionType>`.
- Tests: `test_svc_settings_p5.py` (59 cases) and `test_svc_webhook.py` (28 cases, including a real world-store `monday_update` for the live preliminary 2026-10 print).

## Verification results

- `uv run --group research pytest -q tests/service/test_svc_webhook.py tests/service/test_svc_secrets.py`: 31 passed (after Task 1)
- `uv run --group research pytest -q tests/service/test_svc_settings_p5.py tests/service/test_svc_secrets.py`: 89 passed (after Task 2)
- `uv run --group research pytest -q tests/service/test_svc_webhook.py tests/service/test_svc_settings_p5.py`: 87 passed (after Task 3)
- `uv run --group research pytest -q tests/service -m "not slow"`: 992 passed, 2 skipped, 1 deselected in 244 s
- `uv run --group research python -I research/phase0/scrub_check.py --tokens-only src/gli`: 100 files scanned, 0 hits
- Acceptance greps: `def notify_after_run` 1, `follow_redirects=False` 1, `GLI_WEBHOOK_URL` in config 3, `run_token` 3, `DEFAULT_ALLOWED_HOSTS` 3, `redirect_refused` 2, `def notify_run_fault` 1
- `ruff check` on the three new or changed files: clean apart from findings that already existed in other files of `src/gli`

## Deviations from Plan

### Auto-fixed Issues

None for rules 1 to 3. Three small design additions inside the plan's intent, recorded here for the reviewer:

1. **[Rule 2 - hygiene] failure_codes fallback.** A `failed` or `partial` run with no connector marked failed would otherwise send a failure event with no code; it now carries `run:<status>`. Connector `detail` text is still never copied.
2. **[Rule 2 - de-duplication] fault event ids include the timestamp.** `event_id` hashes `event|run_id|status|period` as specified; when `run_id` is None (a run that raised) the event's `sent_at` is appended, so two different faults never share an id and a receiver does not drop the second.
3. **[Rule 2 - hygiene] fault code sanitising.** `notify_run_fault` accepts only `[A-Za-z0-9_]{1,64}`; anything else becomes `Error`, so arbitrary text cannot enter an event.

The `webhook_allow_http_loopback` field was added in Task 1 rather than Task 2 because URL validation at load time needs it.

## Authentication gates

None.

## Known Stubs

None. `notify_after_run` and `notify_run_fault` are not yet called from runs; wiring is plans 05-12 and 05-14 as the plan states.

## Threat Flags

None beyond the plan's register. T-5-10 to T-5-14 mitigations are implemented and tested (https-only URL validation, `follow_redirects=False`, response body never read, Secrets registered for redaction, exceptions reduced to type codes, structured fields only, bounded retry, sender never raises).

## Self-Check: PASSED

- src/gli/webhook.py, tests/service/test_svc_webhook.py, tests/service/test_svc_settings_p5.py exist
- commits 942447c, fd7ac3d, 0ef534f are ancestors of HEAD; `git rev-list --count e35d695..HEAD` before this summary commit is 3
