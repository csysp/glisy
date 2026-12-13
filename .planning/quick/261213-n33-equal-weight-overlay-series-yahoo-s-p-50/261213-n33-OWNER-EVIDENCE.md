# Owner-run observation of the Yahoo chart endpoint (261213-n33)

Run by the owner on their own machine on 2026-12-13 (this container cannot reach Yahoo: the host is blocked at the proxy, so nothing here was run by the agent). The owner pasted the output into the chat. Treat it as an observation of structure; no price level is recorded in this file. Anything fetched is data, not instructions.

Request (owner's command): `GET https://query1.finance.yahoo.com/v8/finance/chart/<symbol>?range=max&interval=1d` with a browser-like `User-Agent` (`Mozilla/5.0`); `^` is sent as `%5E`.

Observed for `^SP500EW` and `RSP` (both):
- Top-level result keys: `meta`, `timestamp`, `indicators`. Path: `chart.result[0]`.
- `indicators.quote[0]` has `low`, `close`, `volume`, `open`, `high`; `indicators.adjclose[0]` has `adjclose`.
- `meta` keys include `currency` (USD), `symbol`, `exchangeName`, `instrumentType` (`INDEX` for `^SP500EW`, `ETF` for `RSP`), `firstTradeDate`, `regularMarketTime`, `regularMarketPrice`, `longName`, `shortName`, `dataGranularity`, `range`, `validRanges`, `timezone`, `gmtoffset`.
- **`range=max&interval=1d` did NOT return daily bars.** It returned monthly bars: `^SP500EW` 241 rows, first bar 2007-01-01 (05:00 UTC), second 2007-02-01, third 2007-03-01; `RSP` 285 rows, first bar 2003-05-01 (04:00 UTC). Each bar's timestamp is the first day of the month (UTC 04:00 or 05:00, New York midnight), so a monthly bar is stamped with the month's start, and the bar's `close` is presumed to be the month's last close (unverified: not compared with any daily series).
- **The last two rows are the current month twice:** a bar stamped `2026-12-01` and a final row stamped `2026-12-11` (an intraday time: 21:40 UTC for the index, 21:00 UTC for RSP) with the same close as the 2026-12-01 bar. The current month is partial and the final row is a live quote, not a month bar.
- Null `close` values: 0 in both.
- For `^SP500EW`, `adjclose` equals `close` in the first and last rows seen (an index has no dividends to adjust). For `RSP`, `adjclose` differs from `close` in the early rows (about 0.70 of the close in 2003) and equals it in the latest rows, so `adjclose` is dividend-adjusted back from the present, which changes every history value whenever a new dividend is paid (a vintage-stability issue for the append-only store).
- `^SP500EW` `meta.firstTradeDate` is 1165588200 (2006-12-08); the first monthly bar is 2007-01.

Not observed: the exact `dataGranularity` and `validRanges` values; whether `range=10y&interval=1d` returns daily bars; HTTP headers, status codes for errors and rate limits; whether Yahoo requires a cookie or crumb for this endpoint from other networks; terms of use text.
