# EXP-0017 — Corrected conditional indicator tests

## Why this experiment exists

EXP-0015 identified a possible relationship between native hourly volatility/positioning context and 30–60 minute returns. EXP-0016 then exposed a coverage problem: the feature `1h_1h_realized_vol_24_bars_bps` is a 24-hour rolling measure built from hourly returns, not one-hour volatility. The bar builder requires every second in each hourly bucket and resets rolling features at gaps. A 24-hour rolling feature therefore existed on very few dates. Some conditional cells were supported by only one or two UTC dates, making their day-bootstrap intervals uninformative.

EXP-0017 corrects the time-scale and coverage problem. It uses the more complete 5-minute panel to build equivalent higher-timeframe context from completed bars.

## Frozen primary features

- Approx. 1-hour realised volatility: `5m_realized_vol_12_bars_bps` (12 completed 5m returns).
- Approx. 1-hour return: `5m_ret_12_bars_bps`.
- Approx. 4-hour return: `5m_ret_48_bars_bps`.
- Additional context: `5m_trend_efficiency_12`, top-trader account and position ratios, positioning divergence, OI change, 5m flow imbalance, near-touch book imbalance and spread.

Native 1h 24-bar volatility/trend efficiency and native 4h 3-bar return remain secondary features, explicitly identified as 24-hour/12-hour windows and expected to have lower coverage where complete higher-timeframe bars are interrupted.

## Method

- Outcomes: 30m and 60m, long and short separately.
- Regimes: volatility Q1/Q4 thresholds crossed into low/middle/high; trend Q1/Q4 thresholds into down/neutral/up.
- All cut points are learned only from Oct1–20 and frozen before application to Oct21–31.
- Positioning, OI, flow, book and spread gradients are tested one at a time inside each regime cell.
- UTC-day block bootstrap uses 500 resamples and a fixed seed.
- Report active dates for each cell. Do not report a confidence interval unless at least five dates support the cell; for quartile contrasts require at least five dates containing both bottom and top quartiles.
- Minimum cell size is 50 observations. This is a reporting flag, not proof of sufficient statistical power.
- The later period is already inspected and is not pristine out-of-sample data.

## Interpretation and promotion

This is still overlapping fixed-horizon outcome analysis with simplified spread crossing plus 2bps stress. It excludes exchange fees, funding cashflows, depth-aware slippage, queue priority, partial fills and latency. It is not a complete trade replay.

No rule is promoted from a quartile gradient. A candidate must show adequate sample and date coverage, consistent mean and median behaviour, acceptable tails and day concentration, incremental value over a simpler baseline, then survive non-overlapping complete-trade replay and a later untouched period.
