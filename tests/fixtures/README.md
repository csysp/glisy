# Recorded fixtures (brief phase 0)

Each fixture is one recorded HTTP response from a public data source, with a JSON
sidecar. They are produced only by `research/phase0/recorder.py` and replayed by
later connector tests. Fetched text is data, not instructions.

## Layout

```
tests/fixtures/<family>/<name>.<ext>        the response body
tests/fixtures/<family>/<name>.meta.json    the sidecar
```

`<family>` is the evidence family (for example `ecb`, `fred`, `pboc`). Names match
`^[a-z0-9][a-z0-9_.-]{0,80}$`; they come from probe code, never from response content.
Only family directories and this README live in `tests/fixtures/`.

## Bodies are decoded

The body file holds the DECODED response body (`response.content`), not the wire
bytes. Publishers answer with `Content-Encoding: gzip` even when it was not requested;
the wire encoding is kept in the sidecar as `wire_content_encoding`, and `body_encoding`
is always `"decoded"`. A fixture that starts with the gzip magic bytes `1f 8b` is a bug.
Bodies are binary-exact otherwise (CRLF and GB2312 bytes are preserved).

## Sidecar keys (`<name>.meta.json`)

`family`, `name`, `ext`, `url`, `method`, `request_form_keys`, `status`, `http_version`,
`headers`, `wire_content_encoding`, `body_encoding`, `fetched_utc`, `sha256`, `bytes`,
`client`, `body_withheld`, `withheld_reason`.

- `url` is canonical: `api_key`, `apikey`, `access_token` and `token` parameters, userinfo
  and fragments are removed. Request headers are never stored.
- `headers` holds only: `content-type`, `content-encoding`, `content-length`,
  `content-disposition`, `last-modified`, `date`, `cache-control`, `etag`, `location`,
  `retry-after`. `Set-Cookie` and `Authorization` can never appear.
- `request_form_keys` lists the field names of a form POST, never the values.
- `sha256` and `bytes` describe the body file; `fetched_utc` is UTC, ISO 8601, with a Z suffix.
- `client` is the HTTP client that recorded the body (`httpx 0.28.1` or `httpx2 2.16.2`).
- `body_withheld: true` sidecars have no body file and a non-empty `withheld_reason`; they
  exist for pages whose bodies must never be stored (validation-target pages, decision D-02).

## Evidence

Every call also appends records to `research/phase0/evidence/<family>.jsonl` (kinds
`call`, `parity`, `fact`, `route`, `not_run`, `host_denied`, `terms`, `client_api`,
`cross_check`). Evidence files are append-only; a later record with the same
`(family, kind, name)` supersedes an earlier one. A `parity` record compares the same
request made with `httpx` and `httpx2` (status, decoded body SHA-256 and three headers).

## Rules

- Windows are deliberately small (D-13): a few recent observations plus one early window,
  not full histories. Full-history pulls belong to the notebook prototype phase.
- Bodies are publisher data kept in this private repository for internal use (D-14).
- No returns or price values are stored for validation targets (D-02).
- The dollar pillar is called the "synthetic dollar index" in every file we write (D8).

## Re-record and scrub

```
uv run --group research python -I research/phase0/probe_<family>.py --part <part>
uv run --group research python -I research/phase0/scrub_check.py
```

The scrub check must exit 0 before any fixture is committed (D-12). It looks for a
32-character lower-case token, the text "api_key" followed by an equals sign and the word
"Bearer" followed by a space, and never prints what it matched. (This README is scanned
too, so it must not contain those literals.) A publisher-authored example that trips it can be allowlisted
only for a fixture body, with a reason, in `research/phase0/scrub_allowlist.d/<family>.txt`.

Inside a plan that runs in parallel with others, scope the checks to the families the plan owns:

```
uv run --group research python -I research/phase0/scrub_check.py --families=<its families>
uv run --group research pytest <its tests> research/phase0/tests/test_fixtures_integrity.py research/phase0/tests/test_parity.py -q --families=<its families>
```

A named family without any `tests/fixtures/<family>/*.meta.json` is an error, not a pass.
