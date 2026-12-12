# GLI service runbook

Draft (GSD Phase 5). Finalised in Phase 6 (RQ-2).

This is a draft. Every `gli` command in it is parsed by the real command-line parser in `tests/service/test_svc_docs_commands.py`, and the variables, REST paths, tool names and script names it mentions are checked against the code. Every step that needs a host, the tailnet, the agent platform, the webhook target or the FRED key sits under a heading marked "G4 (not run yet)". Nothing in this runbook says the image has run on a host, because it has not.

The variables are in the table in [README.md](README.md). The standing line is: The index has not been shown to forecast returns.

## Running the service

`gli serve` runs the REST API, the chart page, MCP over Streamable HTTP at `/mcp` and the in-process scheduler in one process with one worker.

```sh
gli serve
gli serve --host 127.0.0.1 --port 8080 --tick-minutes 15
gli serve --no-scheduler
```

- It binds `127.0.0.1` port 8080 unless `--host` and `--port` say otherwise. `GET /healthz` answers liveness.
- At start-up it checks that the linked SQLite is at least 3.51.3 (exit 1 if older; `GLI_ALLOW_OLD_SQLITE=1` is for development only) and creates or migrates the store under the single-run lock. If another run holds the lock it waits up to about a minute, then serves if the store file already exists, else exits 4.
- The scheduler wakes every `--tick-minutes` (default `GLI_TICK_MINUTES`, else 15) and reads the store without writing. It runs only when a print is owed that this process has not yet attempted, or when a primary source was last fetched longer ago than `GLI_MIN_REFETCH_HOURS` (default 6). An idle tick writes nothing.
- Catch-up: what is owed depends only on the stored state and the clock, never on how many runs happened. After a stop, the next tick runs whatever is still owed. A print is never invented for a moment that has passed, so there is no past nowcast and no past flash. A run that was stopped part-way is safe to repeat.
- `--no-scheduler` serves the read routes without scheduling; use it when cron drives the runs.
- `gli mcp` serves the same eight tools over stdio for a local client. It uses no token, writes nothing to stdout but the protocol, and exits 1 with `gli: no store at <path>` when the store does not exist.

## Runs from host cron

`gli run` fetches the sources, stores the prints that are due and exits. It is safe beside the scheduler and beside a second cron entry: a run that finds nothing new stores nothing, and the single-run lock lets only one run work at a time. A run that finds the lock held exits 4 at once and stores nothing; the scheduler records the same refusal and leaves the run alone.

Example crontab entries (an example, not a requirement). The first nowcast of a week can be computed from Monday 08:25 America/New_York, so the Monday entry is set after it; the daily entry catches late sources. Cron implementations that do not support `CRON_TZ` need the times converted to the host's own zone.

```crontab
CRON_TZ=America/New_York
30 8 * * 1 cd <install-dir> && GLI_DB=<store-path> gli run --json
15 6 * * * cd <install-dir> && GLI_DB=<store-path> gli run --json
```

Put the secret variables the run needs (`GLI_FRED_API_KEY_FILE`, and the webhook variables from the README table when the webhook is used) in the cron environment as file paths, never as values on the command line.

`gli run` exits 0 when the run finished ok, 2 when it finished with connector failures (the report names the failure codes), 4 when another run holds the lock and 1 on a fault. Use `--force` to fetch every source even inside the refetch interval, and `--no-fetch` to compute only the prints that are due from what is stored.

### G4 (not run yet): runs from an OpenClaw automation

An OpenClaw automation can start a run in one of two ways: by calling the `gli_run` tool (the client asks the owner to approve it, and over HTTP the tool needs the bearer token), or by running the command below on the host. Neither has been tried. The command is checked against the parser only.

```sh
gli run --json
```

## Webhook receiver

One outbound webhook sends JSON events to the URL in `GLI_WEBHOOK_URL`. Nothing is sent when no URL is configured. Delivery is best effort: it never changes a run's outcome or exit code.

Events (K149, K155):

| Event | Sent when |
|---|---|
| `monday_update` | once for every live print a run newly stores; the body field `status` says the kind (nowcast, flash, preliminary or final) |
| `failure` | a run ended partial or failed (the body lists the failure codes, as `<connector>:<status>`), or a run raised (one code, `run:<exception type>`, nothing else) |
| `heartbeat` | a run ended ok or partial |

A run that ends ok sends a heartbeat; partial sends a failure and a heartbeat; failed sends a failure only.

Body: a JSON object with `event`, `event_id`, `sent_at`, `run_id`, `run_status`, `period`, `status`, `print_id`, `score`, `display`, `band`, `degraded`, `freshness` (`fresh_weight_share`, `stale`, `carried`, `max_input_age_days`), `failure_codes`, `methodology_hash`, `inputs_hash` and `disclaimer` (the standing line). Fields that do not apply are `null` or empty. Text that came from a data source is never copied into a body.

Headers: `Content-Type: application/json`, `X-GLI-Event` (the event name), `X-GLI-Timestamp` (the `sent_at` value) and, depending on `GLI_WEBHOOK_AUTH`:

- `hmac` (the default when a secret is set): `X-GLI-Signature: sha256=<hex>`.
- `bearer`: `Authorization: Bearer <secret>`.
- `none`: neither.

Checking the signature, step by step:

1. Read the raw request body as bytes before parsing it. Do not re-serialise the JSON.
2. Read the `X-GLI-Timestamp` header.
3. Build the message: the timestamp text, one dot, then the raw body bytes.
4. Compute HMAC-SHA256 of the message with the webhook secret as the key and write it as lower-case hex.
5. Compare `sha256=` plus that hex with the `X-GLI-Signature` header in constant time. Reject the request when they differ.
6. Optionally reject a timestamp that is too old for your receiver.
7. De-duplicate on `event_id` (the SHA-256 hex of the event name, run id, print kind and period joined with `|`; a failure with no run id also includes its timestamp). A receiver can see the same event twice.

Delivery: at most three attempts per event. A timeout, a transport error or a 429, 500, 502, 503 or 504 answer is retried after 2 seconds and then 4 seconds (a numeric `Retry-After` is honoured, capped at 60 seconds). Any other 4xx answer is not retried. A redirect is not followed. The response body is never read. The target must be https; http is admitted only for a loopback host with `GLI_WEBHOOK_ALLOW_HTTP_LOOPBACK=1`.

## Dead-man watcher

A service that has stopped cannot report that it has stopped, so the watcher runs outside it and polls `GET /v1/freshness` (the `gli_status` tool and `gli status` return the same view). The `deadman` object holds `last_success_at`, `days_since_success`, `threshold_days` (from `GLI_DEADMAN_DAYS`, default 5), `overdue` and a `reason`. Alert when:

- `deadman.overdue` is true; or
- the request fails or times out; or
- no `heartbeat` event has arrived for `GLI_DEADMAN_DAYS` days.

A run that ended ok or partial counts as alive. With no run at all nothing is overdue and the reason says so.

```sh
curl -fsS http://127.0.0.1:8080/v1/freshness
gli status --json
```

## Exit codes

| Code | Meaning |
|---|---|
| 0 | ok |
| 1 | a fault, or `gli verify` found a mismatch |
| 2 | a run completed with connector failures |
| 3 | no print yet for the requested period (the operation verbs; `gli latest` answers 0 with a message) |
| 4 | another run holds the single-run lock |
| 64 | usage error |

Over REST the same conditions are 404 (no print yet, or no such resource), 400 (bad request, or a token in the query string), 401 (missing or wrong bearer token), 409 (busy) and 500 (fault).

## Restore and verify

To restore a store from a copy: stop the service, put the copy where `GLI_DB` points (copy any `-wal` and `-shm` files that sit beside it too), then check it before starting the service again.

```sh
gli verify --json
gli verify --replay --json
gli verify --goldens tests/golden/gli-v1.0
```

`gli verify` recomputes every stored print from its own snapshot and checks the schema text, the raw payload hashes and the stored methodology bodies; it exits 0 when there is no finding and 1 otherwise. `--replay` also parses every stored raw payload again into a scratch store and compares. `--goldens` also recomputes the committed golden files and needs a repository checkout. The store is opened read-only and is never written. To check a copy that `GLI_DB` does not point at, pass `--db <path-to-copy>`.

## Troubleshooting

| You see | Cause and fix |
|---|---|
| HTTP 421 | the Host header is not in `GLI_ALLOWED_HOSTS`; add the name the client uses (`name`, `name:port` or `name:*`) |
| HTTP 401 on `POST /v1/runs` or `gli_run` | the bearer token is missing or wrong, or `GLI_RUN_TOKEN` is not set (then the route is always refused) |
| HTTP 400 on the run route | the token was sent in the query string; send it in an `Authorization: Bearer` header |
| HTTP 409, or exit 4 | another run holds the single-run lock; wait and retry |
| exit 2 from `gli run` | the run finished but some sources failed; the report names the failure codes |
| exit 1 with `SQLite ... is older than the required 3.51.3` | the linked SQLite is too old for WAL mode; use a newer one |
| exit 1 with a message that names a `GLI_` variable | that variable is malformed or two forms of it are set; the message names the variable, never the value |
| no print yet (exit 3, or HTTP 404) | no print exists for that period; `gli status` shows what is due |

## G4 (not run yet): deployment steps

None of these steps has been run. They need the host the owner chooses and happen only after gate G4 is approved. Everything about the agent platform and Tailscale below is as described in the design report and unverified until G4 (the vendor documentation could not be reached while this was drafted, research assumption A2; the Tailscale Serve forwarding is assumption A1).

1. Create the secret files that `compose.yaml` mounts: `secrets/gli_run_token` (a random token of 24 to 256 characters) and `secrets/gli_fred_api_key` (the FRED key). The `secrets/` directory is not tracked by git. To use the webhook, create `secrets/gli_webhook_url` and `secrets/gli_webhook_secret` and uncomment the matching lines in `compose.yaml`.
2. Build and check the image on the host: the script refuses to start unless `GLI_G4_APPROVED=1`, builds for both architectures, checks the SQLite version and the non-root user inside the image, starts the service on the host loopback and runs the MCP smoke on both transports.

   ```sh
   GLI_G4_APPROVED=1 scripts/build-and-check.sh
   ```

3. Start the service. The port is published on the host loopback only.

   ```sh
   docker compose up -d --build
   ```

4. Put Tailscale Serve in front of `127.0.0.1:8080` with the `tailscale serve` command of the installed version, then add the Host the clients will send, with its port, to `GLI_ALLOWED_HOSTS` in the host environment (for example `127.0.0.1:*,localhost:*,<your-tailnet-name>:8443`; an entry with a port matches only that port, an entry with no port matches only a Host header that carries none). Restart the service after changing it. On the OpenClaw host port 443 was already held by the gateway's own Serve listener (`foreground listener already exists for port 443`), so GLI uses `sudo tailscale serve --bg --https=8443 http://127.0.0.1:8080`; the port-443 address then answers with the gateway, not GLI (K172).
5. Run the MCP smoke against the running service from a repository checkout:

   ```sh
   uv run python scripts/mcp_smoke.py --url http://127.0.0.1:8080/mcp
   ```

6. Register the endpoint with OpenClaw using `openclaw mcp add`, pointing at `https://<your-tailnet-name>:8443/mcp`. OpenClaw 2026.12.6 refuses to edit its MCP config while its gateway runs (`mcp add` and `mcp doctor` with probing are offline-only there), so register with its no-probe option and test through an agent (K172). Two entries keep the run tool apart; the commands are in the block below. Check the exact option names with the installed version. Install [SKILL.md](SKILL.md) as the skill file.

   ```sh
   openclaw mcp add gli --no-probe --transport streamable-http --url https://<your-tailnet-name>:8443/mcp --include gli_latest,gli_history,gli_components,gli_explain,gli_recompute,gli_status,gli_methodology
    openclaw mcp add gli-run --no-probe --transport streamable-http --url https://<your-tailnet-name>:8443/mcp --header "Authorization=Bearer $(cat <token-file>)" --include gli_run --approval prompt
   ```

   The second line starts with a space so a shell with `HISTCONTROL=ignorespace` keeps it out of its history. OpenClaw stores the header in its own config file.
7. The one live backfill and the canary, once the FRED key exists. The owner chose `us_pit` on 2026-12-12 (K171); `latest` also exists and every output labels the basis, but the two cannot share one store, so the choice is made on a fresh store. The order matters, and the service must not be started before the backfill, because its scheduler would store current rows for the US series first and `us_pit` would then refuse the store. Run the backfill with the recorded history: the live PBOC pages hold only about 22 months of China M2 and total assets, and a print needs a 120-month window, so without `--recorded-history` every month is "not computable". The recorded history is read from the repository checkout (mount it read-only into the container), and the run was observed on the OpenClaw host to store 153 prints and verify with 0 mismatches (K171). Start the service afterwards and run `gli run --force` once to add the live rows. The canary is opt-in and reports shapes only.

   ```sh
   gli backfill --policy us_pit --recorded-history <repo-root>
   gli verify
   gli run --force
   GLI_CANARY=1 gli canary
   ```

   With the compose file this is `docker compose run --rm -v "$PWD":/repo:ro gli backfill --policy us_pit --recorded-history /repo`, run before `docker compose up -d`.

8. Point `GLI_WEBHOOK_URL_FILE` at the receiver and check that a heartbeat arrives after a run.
