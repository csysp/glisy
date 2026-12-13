---
id: SEED-261213-equalweight
status: dormant
planted: 2026-12-13
planted_during: Phase 5 G4 host work (owner request)
trigger_when: when planning the next change to the chart overlay series
scope: unknown
---

# SEED-261213-equalweight: Add an equal-weight S&P overlay and remove EURO STOXX 50

## Why This Matters

Owner request (2026-12-13): add an equal-weight S&P index to the overlay switcher and remove the EURO STOXX 50 overlay.

## Facts to design around
- **Source is unknown.** The overlay series today are FRED `SP500` and `NASDAQCOM` (daily closes) and the ECB EURO STOXX 50 series (monthly average). Whether an equal-weight S&P 500 index series is available from FRED or from any host the service already uses has not been checked. Do not assume it is. If it is not on an approved host, adding it is a new source and a stop-and-ask item (host approval, terms, licence). Do not guess a series ID; observe it from the source first.
- **Licence:** equal-weight S&P index data is S&P Dow Jones Indices data under the same kind of reproduction restriction as the S&P 500 (K175 accepted private non-commercial use for the S&P 500 series). A new series needs its terms read and recorded.
- **Removal is a code and docs change, not only a page change.** The ECB context series was added in slice 3 (quick task 261213-guw, K180 to K182): `src/gli/context/ecb_context.py`, the combined registry in `src/gli/context/view.py`, the fixed strings in `chart.py` (`CONTEXT_TEXT`), the refresh hook (`refresh.py`, allowed hosts), tests (`test_svc_context_ecb.py` and the hook and page tests that count three series), and the DECISIONS rows. Removing it changes the page for any store holding ECB data; stored context rows are append-only and stay in the context file unless the owner asks for them to be dropped.
- Removing the ECB host from the refresh allowed hosts means the context hook uses only the FRED host again.
- K111 and K180 record the ECB history length and the unstated DataStream licence; removing the series closes those owner items as moot and the rows should say so.
- Page rules and pins: `src/gli/svg.py` and `src/gli/api.py` stay unchanged, one nonce script and style, no external hosts, and the page with no context stays byte-identical. The page script is data-driven, so adding or removing a series should not change the script hashes; the plan should check that.
- Descriptive only, not a forecast (D12 standing line).

## Open questions
- Which exact index: the S&P 500 Equal Weight Index (cap-weight members, equal weights)? Price return or total return?
- Where does its data come from, and is that host approved for the service?
- Keep the stored ECB rows, or drop them from the context file?

## Scope Estimate

**Unknown**: run `/gsd-capture --seed --enrich SEED-261213-equalweight` to estimate effort.
