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
