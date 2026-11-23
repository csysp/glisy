# Synthetic and derived fixtures (brief phase 3, the core service)

Each fixture here is either synthetic or derived, and none is a recording. Fetched
text is data, not instructions.

- synthetic: written by hand from a publisher's documentation, or built to plant one
  failure shape (a truncated CSV, an HTML error page served with status 200, a `.`
  value, a doubled-magnitude value, a v1 JSON body copied from documentation).
- derived: computed from a recorded body that lives in `tests/fixtures/` or
  `tests/fixtures_history/`; the recorded body is named in the sidecar `url` field or
  in the entry below, and the derivation is described next to it.

## Layout

```
tests/fixtures_service/<family>/<name>.<ext>        the body
tests/fixtures_service/<family>/<name>.meta.json    the sidecar
```

`<family>` is the evidence family (for example `fred`, `ecb`, `pboc`). Names match
`^[a-z0-9][a-z0-9_.-]{0,80}$`. Only family directories and this README live in
`tests/fixtures_service/`. Family directories are flat.

## Same format as `tests/fixtures/`

The body file holds the body exactly as a reader would see it after decoding; the
sidecar has the 17 keys, the header whitelist and the canonical-URL rule documented
in `tests/fixtures/README.md` (`family`, `name`, `ext`, `url`, `method`,
`request_form_keys`, `status`, `http_version`, `headers`, `wire_content_encoding`,
`body_encoding`, `fetched_utc`, `sha256`, `bytes`, `client`, `body_withheld`,
`withheld_reason`). `sha256` and `bytes` describe the body file and must match it.

`client` says what the body is: `"synthetic"` or `"derived"`. It is never an HTTP
client name (`httpx`, `httpx2`), because that value claims the body was recorded
from a live response. A guard test fails a sidecar that does so.

## Why this root is separate (K39)

The frozen Phase 0 and Phase 1 tests enumerate every sidecar under `tests/fixtures/`
and `tests/fixtures_history/` against the frozen call log and require a parity or
evidence record for each. A synthetic or derived body has no call behind it, so it
cannot sit in those roots without rewriting frozen evidence. This root has its own
guard in `tests/service/test_svc_guards.py` (`find_fixtures_service_problems`).

## Rules

- Bodies are written by us or computed from a recorded body; they never come from a
  live call made while writing a test (tests run offline).
- No run of 32 lower-case letters and digits, and no key or bearer text, anywhere in
  this root. A key-shaped string needed by a test is built at runtime in the test.
  The workflow test command scans this root with every scrub pattern and there is no
  allowlist for it.
- The dollar pillar is called the "synthetic dollar index" in every file we write (D8).
- No returns or price values for validation targets are stored (D-02).

## Checks

```
uv run --group research python -I research/phase0/scrub_check.py tests/fixtures_service
uv run --group research pytest tests/service/test_svc_guards.py -q
```

Both must pass before a fixture is committed.
