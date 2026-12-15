# GLI open cards

Open cards from `.planning/seeds/`, as of 2026-12-15. Built cards are left out. The `status:` line inside each seed file still says `dormant` for built ones too, so this list is the real state.

| Card | What | Waits for |
|---|---|---|
| `SEED-261214-frontend` | Implement the design canvas as the served page. Slice 1 (shell, hero, early readings, pillar cards) is built; slice 2 (History card restyle) needs an owner size-budget decision; slice 3 (months list, hover line, freshness table, polish) after that. | Slice 2 or later, or any change to the look of `GET /` |
| `SEED-261214-formula` | GLI formula review: parameters, sensitivity, band edges (K50), time bases. Review only; a change is a new version. | Parallel run, before G5 |
| `SEED-261212-data` | Is the data correct? Value-by-value check of the last 24 months against publishers. Blocks G5. | Parallel run, before G5 |
| `SEED-261212-cursor` | Crosshair on the chart with month, score and band. | Chart page work |
| `SEED-261213-prices` | Price of each overlay index at each price point. | After the overlay and cursor work |
| `SEED-261212-dollars` | Y axis in dollars for total liquidity, not only the 0 to 100 score. | Chart page or history work |
| `SEED-261212-gradation` | Finer gradation of the chart's movement (change per N time). | Chart page or history work |
| `SEED-261212-resize` | Resizable chart window. | Chart page work |
| `SEED-261212-dark` | Dark mode for the chart page. | Chart page work |
| `SEED-261212-why` | Explain why the line moved over a span (pillar attribution first, news second). | v1.1 chart and agent work |
| `SEED-261212-ontology` | How GLI ties into the ontology and the orchestrator (open question). | Orchestration layer deployed, or Phase 6 integration |
| `SEED-261125-btf` | One dynamic `query_index(query_type, params)` tool for agents. | Post-v1 milestone, or when agent operations outgrow the eight tools |

## Not yet a card

- Host chores for the owner (webhook URL, canary, `gli_run` approval prompt, daveclaw registration, `docs/SKILL.md` install).
- Parked until G5: China M2 single source, PBOC total-assets basis and 2011 to 2014 pages, band proposal (K50, new version), Fed package dates (K26, before 2027-03-31).
- Load-time levers left open in K196 and K199: `/v1/history` (about 56 KB per load) and the status operation cost.
