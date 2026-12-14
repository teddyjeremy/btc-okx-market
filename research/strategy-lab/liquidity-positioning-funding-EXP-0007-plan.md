# EXP-0007 — Liquidity, open interest, positioning and funding enrichment

## Purpose

Extend the candidate trade replay beyond price and momentum. Test whether the market's available liquidity, changes in open interest, positioning, funding, mark/index premium and aggressive flow explain when the leading 5-minute candidate works, fails, or offers better/worse execution.

This is a measurement experiment, not a new strategy hypothesis. Candidate A remains the anchor, but every result must also be compared with non-candidate observations and the other replay candidates where sample size allows.

## Verified source inventory

Dataset: `ndeda/btc-okx-market-data`; instrument: `BTC-USDT-SWAP`; research window: October 2026 UTC.

| Source | Verified availability | Resolution / limitation |
|---|---|---|
| 50-level order book | Daily October archives | High-frequency snapshots; retain levels 1–50, not only top five |
| 400-level order book | Daily October archives | Deep snapshots; use to measure liquidity beyond the top 50 |
| 5,000-level order book | Daily October archives | Very deep snapshots; sample around candidate and matched control times due data size |
| Open-interest history | 31 daily observations; 441 hourly observations | Hourly series begins 2026-10-13 15:00 UTC; not a complete hourly month |
| Contracts open-interest/volume | 31 daily observations | Broad BTC contracts statistic, not a five-minute series |
| Contract-specific taker volume | 31 daily observations; 441 hourly observations | Hourly series begins 2026-10-13 15:00 UTC |
| Long/short contract account ratio | 31 daily observations; 440 hourly observations | Hourly series begins 2026-10-13 16:00 UTC |
| Top-trader account ratio | 31 daily observations; 440 hourly observations | Hourly series begins 2026-10-13 16:00 UTC |
| Top-trader position ratio | 31 daily observations; 440 hourly observations | Hourly series begins 2026-10-13 16:00 UTC |
| Mark price candles | 44,640 one-minute observations | Complete October coverage |
| Index price candles | 44,640 one-minute observations | Complete October coverage |
| Funding archive | Monthly October ZIP exists | Schema, row count, timestamps and event coverage must be validated before use |
| Trade archive | October trade archive | Contract quantities and aggressor side; final eight hours of Oct 31 absent |

The hourly OI and positioning observations are partial. They must never be forward-filled backwards or described as full-month coverage. Daily series are useful for slow context but cannot validate five-minute timing by themselves.

No dedicated historical liquidation feed is present in the current dataset file inventory. We must not label a price/OI/volume pattern as a confirmed liquidation. OI collapses, abrupt volume and price dislocations may be tested as liquidation-like proxies and must be labelled as proxies only.

## Liquidity metrics

### A. Spread and top-of-book quality
- Quoted spread in bps; median, percentiles, tails and volatility.
- Best bid/ask size and order count.
- Microprice and microprice-minus-midpoint basis.
- Top-of-book imbalance and persistence.
- Frequency and duration of spread widening.
- Spread immediately before entry, at entry, during the trade and at exit.

### B. Cumulative depth and book shape
For each side, compute cumulative contract quantity and contract notional at levels 1, 5, 10, 20 and 50; and within 1, 2, 5 and 10 bps of midpoint.
- Bid/ask depth ratio and normalized imbalance at every depth.
- Depth slope, convexity and concentration by level.
- Distance to the 10th, 20th and 50th level.
- Order counts and average displayed size per order where the archive supports it.
- Liquidity walls: size, distance, persistence and movement.
- Compare 50-level with 400-level and 5,000-level depth to see whether apparent support/resistance is only near the touch or exists deeper in the book.

### C. Liquidity changes and resilience
- 1s, 5s, 30s and 1m depth changes.
- Bid/ask liquidity addition and withdrawal.
- Imbalance changes and persistence.
- Replenishment after aggressive trades.
- Depth recovery time after a liquidity shock.
- Absorption proxy: large aggressive volume with limited price movement and replenishing opposing depth.
- Exhaustion proxy: diminishing aggressive volume, declining depth support and weakening price response.
- Distinguish observed replenishment from inferred intent; snapshots cannot identify a participant or prove spoofing.

### D. Execution and impact
- Estimated market-order VWAP and slippage for fixed contract sizes across 1–50 and deeper levels where data permits.
- Price impact by order size and side.
- Effective spread, realized spread and post-trade markout at 1s, 5s, 30s and 1m.
- Adverse selection after entry and after exit.
- Liquidity-adjusted expected return and minimum depth required for the candidate to be executable.
- Compare midpoint results with spread-crossing and depth-walk execution.

## Open-interest and volume metrics
- OI absolute and percentage changes over 1h, 4h, 12h and 24h where hourly coverage exists; daily changes for the full month.
- OI acceleration and rolling z-scores/percentiles.
- Price change versus OI change quadrants: price up/OI up, price up/OI down, price down/OI up, price down/OI down.
- OI change per unit of traded volume and per unit of price movement.
- OI divergence from price, CVD and taker flow.
- Volume/OI and taker buy/sell volume ratios.
- Whether candidate A's rebound from weak 5m momentum is more reliable when OI contracts, expands or remains stable.
- Separate instrument-specific OI from broad BTC-contract aggregates; do not merge them as if they were the same universe.

## Positioning metrics
- Long/short account ratio: level, change, z-score and percentile.
- Top-trader account ratio versus all-account ratio.
- Top-trader position ratio versus top-trader account ratio.
- Divergence between account count and position size.
- Crowding and extreme-percentile states.
- Changes in positioning before and after price moves.
- Whether crowded positioning increases reversal risk or continuation risk.
- Treat ratios as aggregated exchange statistics, not individual wallet identities or proof of institutional intent.

## Funding and basis metrics
- Funding rate level, changes, percentiles and rolling z-scores.
- Time to next funding settlement and proximity to funding events.
- Price movement and volatility before/after funding timestamps.
- Mark-index premium in bps, premium changes and volatility.
- Mark/index divergence versus perpetual midpoint.
- Funding paid/received by a hypothetical long/short trade using the actual funding timestamps and position holding interval.
- Separate historical funding rates from predicted/estimated funding rates if the archive contains both.

## Flow and trade metrics
- Signed taker contract flow, CVD, imbalance and flow acceleration.
- Buy/sell volume and trade-count imbalance.
- Trade-size distributions, large-trade share and volume concentration.
- Flow per unit of opposing depth.
- Price impact per contract and per unit of notional only after contract conversion is verified.
- Flow/OI divergence and flow/positioning divergence.

## Candidate-specific tests

1. Attach only information available at or before the signal/entry timestamp. For completed hourly and daily observations, use conservative availability lags until timestamp semantics are validated.
2. Join the above features to every candidate signal and trade, not just winning trades.
3. Compare Candidate A (1h downtrend, middle volatility, 5m six-bar momentum Q1, 1m path agreement, long) with:
   - same candidate without 1m confirmation;
   - same candidate with 1m flow confirmation;
   - other candidate rules;
   - matched non-signal times in the same regime and time-of-day.
4. Report conditional trade expectancy, win rate, PF, drawdown, MFE/MAE, adverse excursion, fill cost and sample size across feature quantiles.
5. Test interactions, not only single metrics: e.g. OI change × book imbalance; funding × positioning crowding; liquidity depth × aggressive flow; mark-index premium × volatility.
6. Evaluate long and short separately.
7. Use day-cluster uncertainty, chronological development/validation and a final untouched period when new data becomes available.

## Anti-lookahead and data rules
- All timestamps converted to UTC.
- Use backward as-of joins only; never use future observations.
- Do not use daily statistics at the start of a day unless their release/period semantics prove they were already available. Default to a full-day lag.
- Do not fill missing hourly observations as if observed.
- Preserve source units. Contract quantities are not automatically BTC or USD notional.
- Report exact coverage and valid sample count for every metric.
- Treat order-book snapshots as displayed liquidity, not guaranteed executable liquidity.
- A 50-level snapshot cannot prove the order-level sequence of cancellations and fills.
- Do not infer liquidation events or institution identity from indirect proxies.

## Required outputs
- Source coverage and schema audit.
- Per-second/per-minute enriched liquidity features.
- Candidate signal and trade ledger enriched with OI, positioning, funding, mark/index and liquidity metrics.
- Feature distributions and candidate-vs-control comparisons.
- Conditional expectancy and execution-cost tables.
- Interaction/ablation tables.
- Charts, a plain-language report and updated experiment register.
- Explicit list of unavailable metrics and what additional collection would be needed.

## Promotion status

EXP-0007 does not promote Candidate A. It identifies which market-context metrics are associated with candidate outcomes and whether those metrics improve trade selection and execution after realistic costs. Any apparent edge remains provisional until tested on genuinely unseen dates.


## Entry timing: when to go long or short

The 5-minute candle is the decision frame. One-minute data is used to time the entry within or after a completed 5-minute setup; 15-minute and 1-hour data define the broader regime. No signal may use an unfinished higher-timeframe candle.

For every candidate signal, record:
- setup time, first eligible entry time, trigger price and latest acceptable entry price;
- 1m confirmation sequence, 5m setup state, 15m/1h regime and their data-availability timestamps;
- whether entry occurs immediately, on a pullback/retest, or after a breakout/reclaim;
- missed-entry rate, late-entry penalty and return after the signal has moved 0.25/0.5/1 ATR;
- trade outcomes for 1m, 3m, 5m, 10m and 15m confirmation windows;
- false-break rate, maximum adverse excursion before favorable movement, and time-to-MFE/time-to-MAE.

Long and short rules must be symmetric tests, not assumed mirrors. Test continuation and reversal separately. For reversal candidates, require evidence of selling exhaustion/absorption and a reclaim/failed breakdown; for continuation candidates, require aligned higher-timeframe structure and sustained aggressive flow with sufficient opposing depth. These are test families, not promoted rules until replay supports them.

A valid trigger must specify an observable event, not vague language such as "momentum looks strong." Examples of event definitions to test include a completed 1m close back above/below a pre-defined level, a retest that holds/fails, a microprice/imbalance shift that persists for a defined number of seconds, or a breakout with minimum depth and trade-flow confirmation. Compare these triggers out of sample and after realistic entry delay.

## Open-interest interpretation and rule tests

Open interest (OI) is the number of outstanding contracts, not a direct count of buyers or sellers. Every open contract has both a long and a short side. Rising OI means positions are being added on balance; falling OI means positions are being closed on balance. OI alone cannot identify which side is informed or predict direction.

Test the following four states separately, conditioned on price direction, taker flow, book liquidity and volatility:
1. Price rising + OI rising: new exposure accompanies the rise; test continuation only when aggressive buy flow and price acceptance persist.
2. Price falling + OI rising: new exposure accompanies the fall; test downside continuation only when sell flow and bids fail to replenish.
3. Price rising + OI falling: positions are being closed during the rise; test short-covering/position reduction and whether the move fades after flow cools.
4. Price falling + OI falling: positions are being closed during the fall; test long liquidation/position reduction proxies and whether selling exhausts or continues.

For each state, calculate OI changes over 1h/4h/12h/24h where hourly data exists, daily changes across the full month, rolling percentiles, acceleration, and OI change relative to contract volume. Use only observations available before the entry. The hourly series begins partway through October, so publish results for its actual covered interval and separately for the full daily series. Never fill missing hourly values with daily values or imply hourly precision from daily records.

## Leverage, stop distance and position-risk research

Leverage is not a confidence score. A stronger-looking signal does not justify increasing leverage unless the stop distance, volatility, liquidity, execution cost and account-risk budget all permit it. The research must first choose the stop from market structure/volatility, then calculate position size and the maximum leverage consistent with the risk budget. Leverage is a consequence of position size and margin, not the primary sizing input.

For each replayed trade, calculate:
- stop distance in price and percent, ATR-normalized stop distance, and whether the stop is beyond a genuine invalidation level;
- account equity risk at stop (including fee, spread, slippage and funding allowance);
- notional position size from the fixed risk budget and stop distance;
- initial margin and effective leverage (notional divided by equity);
- liquidation price / liquidation buffer using the venue's actual maintenance-margin tiers and fee assumptions where historical rules are available;
- gap/fast-market stress, stop slippage and whether liquidation could occur before the stop;
- outcomes under leverage caps of 2x, 3x, 5x, 10x, 20x, 50x and 100x, with isolated/cross margin assumptions stated.

Do not recommend 100x merely because it is available. At high leverage, small adverse price moves can consume nearly all posted margin, and liquidation may occur before a planned stop during volatility or slippage. If maintenance-margin tiers or liquidation mechanics cannot be reconstructed, label the leverage simulation approximate and do not use it to approve high leverage.

Use a fixed fractional account-risk budget as the baseline (test 0.25%, 0.5% and 1.0% of equity at the planned stop, not per-trade notional). Include a hard maximum notional/leverage cap and reduce size when depth is thin, spread is wide, volatility is elevated, data coverage is incomplete, or the stop is structurally wide. A no-trade outcome is valid when the calculated position would breach any cap.

## Risk and exit replay

Test stop placement alternatives: structural swing invalidation, ATR multiples, volatility-adjusted distance and liquidity-aware buffers. Test targets and management separately: fixed R multiples, partial exits, trailing behind 1m/5m structure, time stops, failed-follow-through exits and early exit when the original setup invalidates.

For every configuration report net expectancy, win rate, profit factor, average win/loss, realized R, maximum drawdown, longest loss streak, exposure, turnover, trade count, MFE/MAE, time in trade, stop slippage, funding paid/received and sensitivity to doubled execution costs. Report both the distribution and median/quantiles; do not rely on a single average.

## Promotion standard

No long/short timing rule or leverage tier is promoted from in-sample results alone. Require chronological development and validation periods, adequate trade counts, stability across volatility/liquidity/OI regimes, realistic execution and costs, and a final untouched holdout when additional data becomes available. October 21–31 has already been inspected and is not a pristine holdout. Partial hourly data is useful for conditional discovery but cannot support full-month claims.
