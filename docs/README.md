# Global Liquidity Index (GLI) service

Draft (GSD Phase 5). Finalised in Phase 6 (RQ-2).

This draft names only things that exist in the code: every `gli` command in it is parsed by the real command-line parser in `tests/service/test_svc_docs_commands.py`, and the operations table, the environment variables, the REST paths and the tool names are checked against the code. Every step that needs a host, the webhook target or the FRED key is a G4 step and sits under a heading marked "G4 (not run yet)". Nothing here says the image has run on a host, because it has not.

## What it is

A small, self-hosted service that computes the Global Liquidity Index from a fixed, published formula (GLI v1.0) and serves it to people and AI agents over REST, MCP and a command line. It is a conditions gauge: it shows where liquidity growth stands relative to the last ten years. It is not a forecast. Every published value can be reproduced from the versioned formula and the exact stored data vintages it used; `gli verify` recomputes them.

The standing line every response carries until the owner approves other wording at gate G3:

> The index has not been shown to forecast returns.

The dollar pillar is the synthetic dollar index, built from the published exchange-rate series.

## One operation set, three surfaces

Agents and humans call the same operations under the same names with the same JSON. The table is generated from the operations registry (`src/gli/operations.py`) and a test fails if this table drifts from it.

| Operation | REST | MCP tool | CLI |
|---|---|---|---|
| `latest` | `GET /v1/latest` | `gli_latest` | `gli latest` |
| `history` | `GET /v1/history` | `gli_history` | `gli history` |
| `components` | `GET /v1/components` | `gli_components` | `gli components` |
| `explain` | `GET /v1/explain` | `gli_explain` | `gli explain` |
| `recompute` | `POST /v1/recompute` | `gli_recompute` | `gli recompute` |
| `status` | `GET /v1/freshness` | `gli_status` | `gli status` |
| `methodology` | `GET /v1/methodology` | `gli_methodology` | `gli methodology` |
| `run` | `POST /v1/runs` | `gli_run` | `gli run` |

`run` is the one privileged operation. Over HTTP (REST and MCP) it needs the bearer token in `GLI_RUN_TOKEN`; with no token configured it is refused. Over stdio (`gli mcp`) and from the command line no token is used.

Other routes, not part of the operations registry: `GET /healthz` (liveness), `GET /` (one embedded chart page), `GET /v1/prints/{print_id}/chart.svg` (the chart of one official print) and `/mcp` (MCP over Streamable HTTP).

Command-line verbs with no REST or MCP counterpart:

| Verb | What it does |
|---|---|
| `gli backfill` | store the history of official prints as back-test values (`--policy latest` or `--policy us_pit`) |
| `gli verify` | recompute every stored print and check the store; `--replay` also re-parses the stored raw payloads; `--goldens DIR` also recomputes the golden files |
| `gli override` | enter a hand-saved PBOC table through the same parse and store path |
| `gli canary` | opt-in live check of the source shapes; refuses to start unless `GLI_CANARY=1` |
| `gli serve` | REST, MCP over Streamable HTTP and the in-process scheduler |
| `gli mcp` | MCP over stdio |

## Quick start (development checkout)

These commands are written for a development checkout. The offline part (backfill from the recorded history, reading and verifying) needs no network. `gli run` and the live canary fetch from the public sources and are G4 steps on the host; see [RUNBOOK.md](RUNBOOK.md).

```sh
uv sync
uv run gli backfill --policy latest --recorded-history .
uv run gli latest --json
uv run gli status
uv run gli verify
```

Fetch the sources and store the prints now due (needs network; the US series need a FRED key, without one those series are skipped, which is not an error):

```sh
uv run gli run
```

Serve the REST API, the chart page and MCP over Streamable HTTP on `127.0.0.1:8080`, or serve MCP over stdio:

```sh
uv run gli serve
uv run gli mcp
```

Every verb takes `--db`, `--methodology` and `--json`. `--json` gives machine-readable output; for the eight operations it is the same JSON the REST route returns.

## Configuration

Settings come from the environment. Secrets are read only from the variable or from a regular file named by its `_FILE` form; setting both is an error. Error messages name variables, never values.

| Variable | Meaning |
|---|---|
| `GLI_DB` | path of the SQLite store (default `gli.db`; the image sets `/data/gli.db`) |
| `GLI_METHODOLOGY` | path of the methodology file (default `methodology/gli-v1.0.toml`) |
| `GLI_FRED_API_KEY` or `GLI_FRED_API_KEY_FILE` | the FRED key, 32 lower-case letters or digits; secret |
| `GLI_FRED_KEYLESS_ROUTE` | `1` lets a run use FRED's key-free route when there is no key (it holds no vintages, so a backfill never uses it) |
| `GLI_ALLOW_OLD_SQLITE` | `1` allows a SQLite older than 3.51.3; for development only, never on a host |
| `GLI_MIN_REFETCH_HOURS` | a source fetched more recently than this is not fetched again unless forced (default 6) |
| `GLI_RUN_TOKEN` or `GLI_RUN_TOKEN_FILE` | bearer token of `POST /v1/runs` and of the `gli_run` tool over HTTP; 24 to 256 characters; secret |
| `GLI_WEBHOOK_URL` or `GLI_WEBHOOK_URL_FILE` | the outbound webhook target; https only; secret |
| `GLI_WEBHOOK_SECRET` or `GLI_WEBHOOK_SECRET_FILE` | the signing secret or bearer token of the webhook; secret |
| `GLI_WEBHOOK_AUTH` | `none`, `bearer` or `hmac` (default `hmac` when a secret is set, else `none`) |
| `GLI_WEBHOOK_ALLOW_HTTP_LOOPBACK` | `1` admits plain http to a loopback webhook receiver |
| `GLI_ALLOWED_HOSTS` | comma-separated Host header allow-list, each `name`, `name:port` or `name:*` (default loopback only) |
| `GLI_TICK_MINUTES` | scheduler tick in minutes, 1 to 1440 (default 15) |
| `GLI_DEADMAN_DAYS` | days without a successful run before `deadman.overdue` is true, more than 0 and at most 60 (default 5) |
| `GLI_CONTEXT` | `1` lets a run also fetch the chart page's context series (S&P 500, Nasdaq Composite and Nasdaq US 500 Large Cap Equal Weight daily closes from FRED; S&P 500 Equal Weight index and RSP monthly closes from Yahoo Finance, host query1.finance.yahoo.com, for this hook only) into a separate store file beside the main one, at most once per UTC day; default off; they never enter an index value |
| `GLI_CANARY` | `1` opts in to `gli canary`; also marks the live canary tests |

## Exit codes

| Code | Meaning |
|---|---|
| 0 | ok |
| 1 | a fault, or `gli verify` found a mismatch |
| 2 | a run completed with connector failures |
| 3 | no print yet for the requested period (the operation verbs; `gli latest` answers 0 with a message) |
| 4 | another run holds the single-run lock |
| 64 | usage error (a bad command line, or `gli canary` without `GLI_CANARY=1`) |

## More

- [RUNBOOK.md](RUNBOOK.md): running, cron, webhook, dead-man watcher, restore, troubleshooting, and the G4 steps that have not been run.
- [SKILL.md](SKILL.md): the agent skill draft (installed at G4).
- [DECISIONS.md](DECISIONS.md): every decision and every deviation from the design report.
- [GLI-design-report.md](GLI-design-report.md): the specification.

## G4 (not run yet): host steps

These steps need the host the owner chooses and happen only after gate G4 is approved. None of them has been run. They are written out in [RUNBOOK.md](RUNBOOK.md).

- Building the container image for both architectures and checking it on the host with `scripts/build-and-check.sh` (it refuses to start unless `GLI_G4_APPROVED=1`; `GLI_PLATFORMS` chooses the platforms).
- Starting the service from `compose.yaml` with the secret files in place.
- Putting Tailscale Serve in front of `127.0.0.1:8080` and adding the tailnet name to `GLI_ALLOWED_HOSTS`.
- Registering the MCP endpoint with OpenClaw and installing the skill file.
- Pointing the webhook at its receiver, creating the FRED key file, and the first live backfill with the US vintages and the live canary.
