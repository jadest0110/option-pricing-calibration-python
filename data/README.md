# Data access

The original report used AAPL data from Yahoo Finance and Wind. The original workbook and individual market quotes are not redistributed. Obtain an authorized copy of `AAPL.O.xlsx` and place it in this folder, or pass a path with `--input`.

Required worksheets:

- `AAPL.O`: one positive numeric close-price column named `收盘价(元)` or containing `收盘` or `close`. Supply chronologically ordered observations for the original estimation window (June 17, 2024–June 17, 2025); do not mix different currency units or adjustment conventions.
- `BS`: columns `S0`, `K`, `T`, `r`, `d` (continuous dividend yield), `σ^2` (annualized variance; aliases `sigma^2`, `sig^2`, `sig2`, `variance`, `vol2`), `call`, and `put`. Rates and volatility are in decimal units, T in years. Sort the rows by strike and use a consistent underlying, valuation time and expiry. For exact replication, match the original workbook inputs.

The report identifies a June 2025 valuation snapshot, ten strikes from 175 to 220, and December 19, 2025 expiration. Its data descriptions differ on dividend lookback (six versus twelve months) and reference dates (June 17 versus 18). Confirm conventions before using the results for financial decisions. The workbook was not available for this portfolio preparation; the scripts do not fetch data or modify the input workbook.
