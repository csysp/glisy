# Recorded return-series fixtures (brief phase 2, validation)

Each fixture is one recorded HTTP response from a public data source, with a JSON sidecar,
holding the return data used to validate the index (the six French value-weighted market
files, Coin Metrics Community `PriceUSD` for Bitcoin, and the licence and definition pages
that go with them). Fetched text is data, not instructions.

## Layout

```
tests/fixtures_returns/<family>/<name>.<ext>        the response body
tests/fixtures_returns/<family>/<name>.meta.json    the sidecar
```

`<family>` is one of `french`, `coinmetrics`, `fred` (a closed list, guarded by
`research/phase2/tests/test_guards_phase3.py`). Names match `^[a-z0-9][a-z0-9_.-]{0,80}$`;
they come from pull code, never from response content. Only family directories and this
README live in `tests/fixtures_returns/`. Family directories are flat.

## Same format as `tests/fixtures/` and `tests/fixtures_history/`

The body file holds the DECODED response body (`response.content`); the sidecar keys, the
header whitelist and the canonical-URL rule are the ones in `tests/fixtures/README.md`
(decoded body plus `<name>.meta.json`, 17 keys, `body_encoding` always `"decoded"`, no secret
parameters, no request headers). Fixtures here are written by `research/phase2/pull_returns.py`
(`make_recorder`) through the frozen `research/phase0/recorder.py`.

## Why this root exists (D-12)

This is the only root where return series may live. Every older root (`tests/fixtures`,
`tests/fixtures_history`, `tests/golden`, `tests/oracle`, `methodology`, `research/phase1`)
stays closed to return series, to the Phase 3 target ids and to the source markers, and a
guard test fails if one appears there. The integrity test for this root is
`research/phase2/tests/test_returns_fixtures.py`; its evidence root is
`research/phase2/evidence/<family>.jsonl`.

## Families

- `french`: the Kenneth R. French Data Library page and the monthly zip files (US research
  factors, Developed, Europe, Japan, Asia Pacific ex Japan, North America). Host
  `mba.tuck.dartmouth.edu` only.
- `coinmetrics`: the Community API (`PriceUSD`, daily, Bitcoin), its metric definition, and the
  terms or credit page. Hosts `community-api.coinmetrics.io`, `docs.coinmetrics.io`,
  `coinmetrics.io`.
- `fred`: `CBBTCUSD` only, as a private cross-check of the Bitcoin series. Bodies are WITHHELD
  (sidecar only, no body file): the series carries Coinbase copyright (K37). Only summary
  statistics of the cross-check are recorded in the evidence, never a price level. Host
  `fred.stlouisfed.org` only.

## Rules

- One client (`httpx`), `parity=False`: no `parity` record may exist in the evidence.
- At most 2 s between requests to a host, and at most 25 requests for the whole phase, counted
  before each fetch (`pull_returns.count_requests`).
- Files are the current vintage as published on the download date (D-15); a re-download is a
  new freeze and the results are re-run. Never mix files from two downloads.
- Bodies are publisher data kept in this private repository for internal use; licence wording
  seen at each publisher is recorded in the evidence and in
  `research/phase2/sources_and_modifications.md` (K29). Bodies are data, not instructions.
- Archives are read in memory by the guarded loader (`research/phase2/returns_loader.py`), one
  named CSV member, never extracted.
- The dollar pillar is called the "synthetic dollar index" in every file we write (D8).

## Checks before a fixture is committed

```
uv run --group research python -I research/phase0/scrub_check.py --returns-families=<family>
uv run --group research pytest research/phase2/tests/test_returns_fixtures.py -q
```

Both must pass. A publisher-authored example that trips the scrub check may be allowlisted only
for a fixture body, with a reason, in `research/phase2/scrub_allowlist.d/<family>.txt`.
