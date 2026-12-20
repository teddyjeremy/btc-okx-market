# EXP-0055 — UTC-hour liquidity supply and aggressive-flow impact

**Status:** COMPLETE — diagnostic only; no strategy promotion. **Instrument:** OKX BTC-USDT-SWAP. **Discovery:** October 2026; Oct 1–20 primary development, Oct 21–31 previously inspected diagnostic only. November sealed. **Input:** EXP-0020 artifact 16876401106.

## Question
Does UTC hour change displayed top-10 liquidity conditions and the relationship between completed-bar aggressive flow and subsequent price movement in the direction of that flow? UTC-hour buckets do not identify sessions, institutions or participant groups.

## Feasibility gate — passed
Corrected audit: 8,800 panel rows; all 24 UTC hours represented; 343–372 rows/hour; 30–31 active dates/hour; core signed-flow, total-flow, spread and bid/ask depth complete on all 8,800 rows. Realised volatility present on 8,437 rows and ATR on 8,407. Only contiguous five-minute observations are eligible; no gap bridging or imputation.

## Frozen outcome design
- Current completed-bar flow ratio = signed_flow / total_flow; require total_flow > 0.
- Lag one completed five-minute bar for realised volatility, prior 30m return, spread, bid/ask top-10 depth and ATR.
- Outcome at 15m: inherited EXP-0020 approximate executable-direction return with +2bps stress; positive flow selects long outcome, negative flow selects short outcome.
- Descriptive liquidity: per UTC hour and split, median/IQR spread, bid/ask depth, depth imbalance, total flow, absolute flow ratio and realised volatility.
- Primary model on Oct 1–20: pooled OLS of flow-aligned 15m outcome on UTC-hour fixed effects, hour-specific flow-ratio slopes and lagged controls; UTC-date cluster-robust standard errors. Report 24 slopes and 95% CIs; BH across these 24 primary tests.
- Oct 21–31 is a previously inspected diagnostic slice only, not independent validation. No raw-return hour ranking.

## Results — completed 2026-12-20

Corrected run [50642262606](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50642262606) completed successfully; artifact [17372507656](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50642262606/artifacts/17372507656). The primary Oct1–20 regression used 5,400 complete rows across 20 dates. Three of 24 hour-specific flow slopes were nominally p<.05 (00, 02, 12 UTC), but none survived BH correction (minimum q=0.2089); R²=0.0159. Oct21–31 diagnostic only (2,887 rows, 11 dates), not independent validation. Descriptively, median flow and 12-bar realised volatility peaked at 14 UTC; 13–16 UTC were generally more active/volatile. No hour-specific flow-impact edge or trading filter is promoted. Full report: [EXP-0055 final results](EXP-0055-HOURLY-LIQUIDITY-RESULTS-50642262606.md).

## Limits
The outcome is not order-level fill or net P&L; separate fees, queue, latency, depth-walk impact and partial fills are omitted. Flow-aligned association is not causal. Displayed top-10 depth is not hidden liquidity or participant identity. No liquidation attribution. Missing intervals remain missing. No strategy promotion from this study alone.
