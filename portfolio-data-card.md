# Data Card — Point-in-Time Signal and Portfolio Estimates

| Field | Definition |
|---|---|
| Dataset | `data/prices.csv` |
| Source | Yahoo Finance Historical Data monthly adjusted closes, retained from Lab 14; the retained file is the application input |
| Source reference | https://finance.yahoo.com/quote/BIL/history/ (repeat the same Historical Data view for IEF, LQD, and VT) |
| Retrieval date | Not preserved with the Lab 14 export; therefore not asserted as known |
| Tickers | BIL (cash/reserve), IEF (Treasury), LQD (investment-grade bonds), VT (global equity) |
| Coverage | 2021-11-01 through 2026-10-01, oldest first; 60 monthly prices |
| As-of date | 2026-10-01, the final dataset row |
| Portfolio estimates | Annualized arithmetic mean and sample volatility of monthly adjusted-price returns; correlations from the same monthly returns |
| Signal | VT trailing 12-month adjusted-price return, positive = risk-on; non-positive = risk-off |
| Transformations | Prices are converted to simple monthly returns; arithmetic mean and sample standard deviation are annualized; no missing values are imputed |
| Look-ahead control | The app reads only rows at or before the final/as-of row and makes no live-data call |
| Limitation | Historical adjusted prices omit future information and do not predict returns; return estimates are especially window-sensitive. The original download response/date was not retained and should be refreshed and archived before real-world use. |

The app exposes a last-36-month-window stress specifically to test the sensitivity of the estimates to this data choice.
