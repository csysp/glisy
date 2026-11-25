---
name: gli
description: Read the Global Liquidity Index (GLI v1.0), a monthly conditions gauge of global liquidity growth against the last ten years. Use for where liquidity stands, why it moved, or what a print was.
---

# Global Liquidity Index

Draft (GSD Phase 5). Finalised in Phase 6 (RQ-2).

The index is a conditions gauge, not a forecast. Say with every answer: The index has not been shown to forecast returns.

## Read tools

- `gli_latest`: newest print of each kind (nowcast, flash, preliminary, final)
- `gli_status`: freshness of every input and what is due next
- `gli_history`, `gli_components`, `gli_explain`, `gli_methodology`
- `gli_recompute`: what-if weights, never stored

## If the tools are not reachable

Run the command for the same JSON:

```sh
gli latest --json
```

## gli_run

`gli_run` fetches the sources and stores new prints. Ask the owner before every call. Over HTTP it also needs the bearer token. Never call it on your own.

## Installed at G4 (not run yet)

Registering the server with OpenClaw and installing this file are G4 steps. Neither has been done.
