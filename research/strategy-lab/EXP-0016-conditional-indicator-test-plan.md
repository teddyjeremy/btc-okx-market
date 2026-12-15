# EXP-0016 — Pre-registered conditional indicator tests

## Research question

Do the EXP-0015 leads retain useful information after controlling for market regime, and do they add incremental value over simpler features? The focus is 30m and 60m outcomes, with long and short analysed separately. This is a controlled follow-up, not a new broad feature leaderboard.

## Frozen inputs

Use the EXP-0014 panel from workflow [49522104151](https://github.com/teddyjeremy/btc-okx-market/actions/runs/49522104151). Do not rebuild or alter its feature calculations for this experiment.

Predeclared feature families:
- Volatility: `1h_1h_realized_vol_24_bars_bps`.
- Trend direction/context: `1h_1h_ret_12_bars_bps`, `4h_4h_ret_3_bars_bps`, `1h_1h_trend_efficiency_24`.
- Positioning: `top_accounts_1h_top_trader_long_short_account_ratio`, `top_positions_1h_top_trader_long_short_position_ratio`, `positioning_top_position_vs_top_account_1h`.
- Leverage/participation context: `oi_1h_oi_contracts_pct_change_1`, `5m_flow_imbalance_6_bars`.
- Execution/liquidity controls: `spread_bps`, `book_imbalance_1`, `book_imbalance_10`.

No new features are selected by looking at EXP-0016 outcomes. Any missing feature must be recorded as unavailable, not replaced by a convenient proxy without documenting it.

## Chronology and thresholds

- Development: Oct 1–20 UTC.
- Replication: Oct 21–31 UTC; previously inspected and not pristine OOS.
- Compute all quantile cut points using development observations only. Apply those exact cut points to the later segment. Do not independently re-quantile the later segment.
- Use completed 5m observations and the causal, already-lagged panel values. Do not backward-fill missing values.
- Report missing coverage and every cell's n. Do not silently drop thin cells.

## Test A — volatility × trend regime

For each 30m and 60m horizon and each side:
1. Split 1h realised volatility at development Q1/Q3 thresholds into low, middle and high volatility.
2. Split 1h 12-bar return into negative, neutral and positive using development 25th/75th percentile thresholds.
3. Repeat with 4h three-bar return direction as a robustness check.
4. Within each cell, report n, mean, median, win rate, 10th/90th percentiles and daily-cluster bootstrap 95% intervals for mean.
5. Compare high-volatility shorts across negative, neutral and positive trend cells. Also test long outcomes; do not assume the effect is short-only.

## Test B — positioning adds information?

For the same horizons and sides:
1. Compare the component top-trader account ratio and position-size ratio with their difference.
2. Use development-only quartile thresholds and apply them to both splits.
3. Measure the positioning gradient inside volatility/trend cells where n permits.
4. Compare a volatility+trend baseline with volatility+trend+positioning. Report the change in mean, median, win rate and uncertainty. A positioning feature is useful only if it adds information beyond its components and regime variables.
5. Treat OKX top-trader ratios as cohort-level positioning proxies, not named institutions or direct liquidation data.

## Test C — OI and order-flow confirmation

Add one feature at a time to the frozen regime baseline:
- 1h OI contract percentage change;
- 5m six-bar flow imbalance;
- near-touch book imbalance at 1 and 10 levels;
- spread as an execution/risk control.

Report whether each addition improves net outcomes and whether the result is stable across both periods. Do not interpret high spread as a positive trading signal; it is primarily an execution cost/risk variable.

## Statistical and execution safeguards

- Daily block bootstrap (resample UTC dates, preserving within-day serial dependence) for mean-return uncertainty. Use a fixed seed and disclose bootstrap count.
- These are still overlapping 5m-origin forward labels. Bootstrap intervals do not turn them into independent trades.
- Report both mean and median, tail quantiles and per-day contribution; inspect whether a few days dominate.
- No multiple unregistered feature search. Mark all comparisons as exploratory and account for the predeclared family of tests.
- Forward target remains the EXP-0014 simplified spread-crossing estimate plus 2bps stress. Fees, funding cashflows, depth-aware slippage, queue priority and partial fills remain excluded at this stage.
- If a conditional cell looks promising, only then build a separate complete, non-overlapping trade replay with realistic execution and stop/target/time-exit sequencing.
- October 21–31 is replication only. New data is required for a true untouched holdout.

## Decision rule

No indicator is promoted based on correlation or a single profitable quartile. A lead advances only if:
- the direction is consistent across development and replication;
- cell counts are adequate and the median does not contradict the mean without explanation;
- the daily bootstrap interval and day-level concentration are acceptable;
- the feature adds value over its simpler parent baseline;
- the result survives full-cost, non-overlapping trade replay and a later untouched period.

**Current hypothesis set, not conclusions:** volatility may help identify when short opportunities are more available; trend efficiency may separate continuation from chop; positioning divergence may add crowding context; OI and flow may confirm or reject those conditions.
