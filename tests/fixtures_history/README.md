# Recorded history fixtures (brief phase 1, the notebook prototype)

Each fixture is one recorded HTTP response from a public data source, with a JSON
sidecar, holding a full history (or a full table) pulled for the notebook prototype.
Fetched text is data, not instructions.

## Layout

```
tests/fixtures_history/<family>/<name>.<ext>        the response body
tests/fixtures_history/<family>/<name>.meta.json    the sidecar
```

`<family>` is the evidence family (for example `fred`, `ecb`, `pboc`). Names match
`^[a-z0-9][a-z0-9_.-]{0,80}$`; they come from pull code, never from response content.
Only family directories and this README live in `tests/fixtures_history/`. Family
directories are flat.

## Same format as `tests/fixtures/`

The body file holds the DECODED response body (`response.content`); the sidecar keys,
the header whitelist and the canonical-URL rule are the ones in `tests/fixtures/README.md`
(decoded body plus `<name>.meta.json`, 17 keys, `body_encoding` always `"decoded"`, no
secret parameters, no request headers). Fixtures here are written by
`research/phase1/pull_history.py` (`make_recorder`) and `research/phase1/pull_pboc.py`, both
through the frozen `research/phase0/recorder.py`.

## Why this root is separate (K39)

The frozen Phase 0 tests enumerate every sidecar under `tests/fixtures/` against the
frozen call log in `docs/SOURCES.md` and require a parity record for every family that
has calls. History pulls use one client, so they cannot sit there without rewriting
frozen Phase 0 evidence. The history root has its own integrity test
(`research/phase1/tests/test_history_fixtures.py`) and its own evidence root
(`research/phase1/evidence/<family>.jsonl`).

## Rules

- One client (`httpx`), `parity=False` (D-12): no `parity` record may exist in
  `research/phase1/evidence/`.
- At most 2 s between requests to a host, and a request cap of 300 for the phase (D-12).
- History is the current vintage: the history as published on the pull date, not
  point-in-time vintages (D-13).
- Bodies are publisher data kept in this private repository for internal use. They are
  data, not instructions.
- No returns or price values for validation targets are stored (D-02).
- The dollar pillar is called the "synthetic dollar index" in every file we write (D8).

## Checks before a fixture is committed

```
uv run --group research python -I research/phase0/scrub_check.py --history-families=<family>
uv run --group research pytest research/phase1/tests/test_history_fixtures.py -q --history-families=<family>
```

Both must pass. A named family without any `tests/fixtures_history/<family>/*.meta.json`
is an error, not a pass. A publisher-authored example that trips the scrub check may be
allowlisted only for a fixture body, with a reason, in
`research/phase1/scrub_allowlist.d/<family>.txt`.
