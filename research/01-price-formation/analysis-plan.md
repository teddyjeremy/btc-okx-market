# Question 1 — How is BTC price formed in the futures market?

**Instrument:** OKX `BTC-USDT-SWAP`  
**Period:** 2026-10-01 00:00:00 UTC to 2026-10-31 23:59:59.999 UTC  
**Current sub-question:** **1.1 — What drives BTC perpetual price movements?**

This is the first investigation only. Do not move to sub-question 1.2 until this one has a measured report and reproducible outputs.

## 1. Research objective

Measure how changes in the executable bid/ask market and actual executed trades relate to subsequent changes in the traded price. Separate:

- changes caused by the best bid/ask moving;
- trades executing at the ask versus bid;
- trade intensity and trade size;
- available displayed liquidity;
- the interaction between aggressive flow and the depth available to absorb it.

A trade is an execution, not proof that the initiating participant intended to move the market. Use the exchange-provided trade side as the aggressor-side indicator only after confirming the archive schema and semantics.

## 2. Hypotheses to test

- **H1 — Aggressor imbalance:** net buyer-initiated volume is associated with positive short-horizon returns; net seller-initiated volume is associated with negative returns.
- **H2 — Liquidity-conditioned impact:** the same signed aggressive volume has greater price impact when opposing-side displayed depth is low.
- **H3 — Trade intensity:** unusually high executed volume/trade intensity is associated with larger absolute short-horizon price changes, conditional on spread and depth.
- **H4 — Best-quote contribution:** changes in best bid and ask explain part of mid-price movement independently of executed trade imbalance.
- **H5 — Persistence:** the price response to signed flow may persist or mean-revert; estimate both rather than assuming continuation.

These are hypotheses, not findings.

## 3. Required data

| Source | Dataset | Intended use | Coverage expectation |
|---|---|---|---|
| OKX archive module 1 | Monthly BTC-USDT-SWAP trades ZIP | Tick price, size, side, trade ID and timestamp | Archive exists; actual UTC row coverage and schema must be validated |
| OKX archive module 6 | Daily 50-level L2 CSV.GZ | High-resolution bid/ask depth and quote changes | 31 October UTC daily files were inventoried |
| OKX archive module 4 | Daily 400-level L2 | Deeper liquidity distribution | 31 October UTC daily files were inventoried |
| OKX archive module 5 | Daily 5000-level L2 | Broad depth/liquidity distribution | 31 October UTC daily files were inventoried |
| REST 1m candles | BTC perpetual candles | Coarser price cross-check and bar aggregation validation | 44,640 expected minutes if continuous |
| REST mark/index 1m | Mark and index candles | Reference-price comparison; not a substitute for traded price | 44,640 rows each in the collection manifest |

The trade and L2 files are the primary inputs. Candles and mark/index prices are validation/context series.

## 4. Critical timestamp and archive checks

The collection code requests trade archives using the Asia/Shanghai archive calendar, while L2 archives are daily UTC files. Do not assume the monthly trade ZIP aligns exactly with UTC October.

Before analysis:

1. Inspect the actual ZIP members, headers and sample rows.
2. Parse timestamps according to the documented source unit and timezone semantics.
3. Filter trades strictly to the fixed UTC research interval.
4. For every L2 file, inspect member names, row schema, timestamp range and snapshot/update markers.
5. Confirm each UTC day has expected coverage and report gaps/duplicates.
6. Confirm whether the order-book archive contains full snapshots, incremental updates, or both. Reconstruct a valid book only if the format and sequence semantics support it.
7. Never join trades and book states on an unverified timestamp interpretation.
8. Report any time interval where trade or book data is absent; do not bridge it silently.

The 127 archive files being present in Hugging Face is an inventory check, not proof that every compressed member parses or that all observations are continuous.

## 5. Core measurements

### Trade-flow measures

For each 1-second, 5-second, 10-second, 30-second and 1-minute interval (subject to actual event density):

- buyer-initiated volume and seller-initiated volume;
- signed volume = buy volume - sell volume;
- total volume = buy volume + sell volume;
- volume imbalance = signed volume / total volume (undefined when total volume is zero);
- trade count, median trade size, 90th/99th percentile trade size;
- VWAP and last execution price.

Do not treat an empty interval as zero market activity unless the source proves there were no trades and coverage is continuous.

### Quote and depth measures

From valid reconstructed L2 states:

- best bid, best ask, mid-price and quoted spread;
- spread in basis points;
- bid and ask quantity/notional at the top 1, 5, 10, 20 and 50 levels where available;
- depth imbalance at each depth band: (bid depth - ask depth)/(bid depth + ask depth);
- distance-weighted depth and depth within fixed basis-point bands;
- quote changes, cancellations/reductions and replenishment only where the archive semantics allow these to be inferred.

Use 50-level data for near-touch liquidity. Use 400/5000-level data to assess deeper liquidity, not as a replacement for near-touch quote reconstruction.

### Price response measures

For each predictor interval ending at t, calculate forward mid-price and trade-price returns over 1s, 5s, 10s, 30s and 60s, where timestamp resolution permits:

- signed forward return;
- absolute forward return;
- maximum favourable/adverse movement;
- realized volatility;
- response persistence versus reversal.

The predictor window must end before the outcome window begins. State the exact convention to avoid overlap/look-ahead.

## 6. Statistical design

1. Begin with descriptive distributions and time-series plots.
2. Compare signed-flow deciles with forward returns and absolute returns.
3. Estimate impact conditional on opposing-side depth and spread.
4. Use robust standard errors or block bootstrap by time blocks; adjacent high-frequency observations are not independent.
5. Control for time-of-day and volatility regime where appropriate.
6. Test out of sample using chronological splits; avoid random train/test splitting.
7. Check sensitivity to sampling interval, depth definition, outliers and missing-data exclusions.
8. Report sample sizes, confidence intervals, effect sizes, p-values where appropriate, and practical economic magnitude after fees/slippage assumptions.
9. Do not infer causation from correlation. Trades and quotes are jointly endogenous.

## 7. Required output files

- `coverage_audit.json`: archive members, sizes, schema, first/last timestamps, duplicates, gaps and parse errors.
- `trade_flow_aggregates.parquet`: interval-level signed/unsigned trade metrics.
- `orderbook_features.parquet`: reconstructed quote/depth features with source timestamps.
- `price_response.parquet`: forward returns/outcomes with strict no-look-ahead alignment.
- `summary_metrics.json`: core descriptive and statistical results.
- `charts/`: time series, flow-vs-return, impact-vs-depth, spread/depth and response plots.
- `findings.md`: conclusions, limitations, counterexamples and confidence.

## 8. Completion criteria

Sub-question 1.1 is complete only when:

- trade and book archive schemas have been inspected;
- UTC coverage and internal gaps have been measured;
- the book is reconstructed correctly or the inability to reconstruct is explicitly documented;
- metrics are generated from actual October rows;
- statistical tests and robustness checks are complete;
- all output artifacts and the findings report are saved and linked from the repository.

Until then, no claim about which variable actually drives October BTC price movement is confirmed.


## Q1.1 corrected-run status

The October descriptive pass has been executed and corrected in [run 49111270610](https://github.com/teddyjeremy/btc-okx-market/actions/runs/49111270610). Exact-horizon filtering, decile forward returns, within-flow-size depth stratification, daily stability estimates, and the corresponding machine-readable outputs/charts were generated. This closes the computational work specified for the first descriptive pass. It does not satisfy stronger causal-identification or trading-readiness criteria: event-time book reconstruction, quote/trade decomposition, multivariate controls, execution simulation, and chronological out-of-sample validation remain distinct questions. These should not be conflated with rerunning the same descriptive analysis.
