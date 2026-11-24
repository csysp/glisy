# Validation protocol version 1: superseded, kept as the record

Version 1 of the pre-registered validation protocol (seven targets: the six Kenneth R. French Data Library market returns and Bitcoin, Coin Metrics Community `PriceUSD`) was run once in full and is complete at commit `d91326f9033741be490b4ae62f5692987646d0f5`. On 2026-11-23 the owner removed Bitcoin from the validation. Removing a target changes the family-wise correction, so the six-target test was pre-registered as protocol version 2 and run once (`research/phase2/v2/`). Version 2 is the one `docs/VALIDATION.md` reports; version 1 is superseded.

Nothing of version 1 was moved, edited or deleted. Its files stay where they were written:

| Version 1 artefact | Where it lives |
|---|---|
| Protocol and its SHA-256 | `research/phase2/protocol.toml`, `research/phase2/protocol.toml.sha256` |
| Data freeze (seven series) | `research/phase2/inputs/returns_freeze.json`, `research/phase2/inputs/returns_monthly.csv` |
| Notebooks | `research/phase2/notebooks/*.cells.py` and `*.ipynb` |
| Results | `research/phase2/results/*.json` |
| Document as generated from the version 1 results | `research/phase2/v1_superseded/VALIDATION.md` (a byte copy of `docs/VALIDATION.md` at commit `620d3618a5011448fbdffeebf9a68f1571e16cff`) |
| Bitcoin and CBBTCUSD fixtures and evidence | `tests/fixtures_returns/coinmetrics`, `tests/fixtures_returns/fred`, `research/phase2/evidence/coinmetrics.jsonl`, `research/phase2/evidence/fred.jsonl` |

The version 1 document copy is kept byte for byte, including a sentence it got wrong (it attributes the MSCI and Bloomberg vendor sentence of the French library page to the developed-market files; the recorded evidence puts that sentence at the end of the International Indices paragraph). The version 2 document corrects it. `research/phase2/tests/test_protocol_order.py` proves the order of both versions from git history and that no version 1 file changed after the version 1 run.
