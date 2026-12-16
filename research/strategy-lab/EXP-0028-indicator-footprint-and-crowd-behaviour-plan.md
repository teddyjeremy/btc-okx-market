# EXP-0028 — Indicator Footprints and Crowd-Behaviour Research Plan

## Purpose

Investigate whether widely followed technical-indicator conditions are associated with repeatable, observable changes in BTC-USDT-SWAP price, aggressive flow, open interest, positioning, and displayed liquidity. The objective is exclusively opponent-behaviour research. We will NOT use indicator values, thresholds, crosses, or agreement as entry signals, exit signals, strategy filters, or reasons to hold a position. We calculate them only to locate moments when other market participants may pay attention, then study the market footprints left by their possible reactions. The eventual trading rules must be based on independently verified price, order-flow, liquidity, positioning and risk behaviour—not on an indicator telling us to buy or sell.

## Non-negotiable separation: research instruments are not trading signals

Indicators are labels for locating potentially crowded decision points in the market. They are not inputs to our final strategy. A finding such as 'RSI crossed 30' is only the timestamp and context for an investigation. The actual questions are whether aggressive flow changed, whether open interest expanded, whether price progress failed, whether opposing liquidity absorbed or replenished, whether late participants were trapped, and where their likely invalidation or forced exit may occur. A strategy may eventually exploit a demonstrated behavioural consequence, but it must not require RSI, MACD, EMA, or another indicator to trigger the trade.

We must never describe a high RSI as proof that traders are buying, or a low RSI as proof that traders are selling. We need independent market-data evidence. If the data cannot distinguish indicator-related behaviour from ordinary market conditions, we record that limitation and move on.

## Critical interpretation boundary

The OKX public market-data archive does not contain individual traders' chart layouts, indicator alerts, orders tagged with an indicator reason, or trader identities. Therefore this research cannot prove that a specific user or institution used RSI, MACD, moving averages, Bollinger Bands, VWAP, or any other indicator. It can only test observable market footprints around widely known indicator conditions. Any conclusion must be phrased as "price/flow/liquidity behaviour around an indicator-defined condition", not "traders definitely used this indicator".

Aggregate account and top-trader ratios are not institution identities and are only available for part of October. No direct historical liquidation feed or individual stop-loss map is available.

## Indicator families to cover

Calculate causal, reproducible versions on 1m and 5m bars, with completed 15m/1h/4h context where available:

1. Trend and moving-average family: SMA/EMA, fast/slow crosses, price-vs-average, slope, distance and multi-timeframe alignment.
2. Momentum family: RSI, Stochastic, Williams %R, MACD line/signal/histogram, rate of change and momentum acceleration.
3. Volatility and bands: ATR, Bollinger Bands, band width, %B, Keltner Channels, Donchian Channels and range expansion/contraction.
4. Volume and flow: OBV, VWAP and anchored/session VWAP, volume z-scores, signed volume/CVD, delta imbalance and effort-versus-progress.
5. Market-structure references: rolling highs/lows, prior session/day highs/lows, pivots, volume-profile POC/VAH/VAL and round-number proximity. Fibonacci levels may be included as a clearly labelled exploratory family with fixed swing-selection rules, not discretionary chart drawing.
6. Derivatives context: OI changes, funding, mark-index basis, all-account/top-trader account and position ratios, and taker-volume imbalance, only where the timestamp coverage and publication lag permit.

## Questions to answer

- Do indicator thresholds and crossovers coincide with unusual aggressive buying/selling, volume, OI changes or positioning divergence?
- After price first enters an overbought/oversold band, crosses a moving average, breaks a band, or retests VWAP/POC, does flow accelerate, stall, or reverse?
- Do multiple popular indicators cluster around the same price/time, and does the resulting crowd-like condition produce continuation, failed breakout, liquidity withdrawal, absorption or a sweep/reclaim?
- Are reactions different when the indicator condition is visible on 5m but opposed or confirmed by completed 15m/1h/4h context?
- Does price move through a level and then reclaim it, potentially trapping late entrants? Does opposing depth replenish or disappear? Are there measurable adverse-selection or delayed-entry effects?
- Which indicator-defined conditions are merely descriptive, which are associated with a statistically different market response, and which survive realistic execution replay?

## Method

1. Build indicator values only from information available at the decision timestamp. Higher-timeframe bars must be completed; joins must be backward as-of. No future candle data in swing or level definitions.
2. Freeze standard definitions and parameter grids before looking at outcomes. Record every variant and the multiple-testing burden. Use a small standard parameter set plus sensitivity checks; do not optimize arbitrary thresholds to October.
3. For every indicator event, record the exact event type, direction, price distance, prior state, event age, timeframe and whether other indicator families agree or conflict.
4. Compare each event with matched non-event observations from the same UTC day, volatility regime, time-of-day and similar recent return/volume conditions. Prevent overlapping events from inflating the effective sample size.
5. Measure the next 1/5/30/60/300 seconds and 1/5/15/30/60/180 minutes where coverage permits: midpoint return, MFE/MAE, spread, aggressive flow, CVD/delta, volume, OI, funding/basis, depth withdrawal/replenishment and profile-level interaction.
6. Report long and short separately. Report event counts, active dates, medians, tails, daily-cluster bootstrap intervals and matched-control differences, not just means or win rates.
7. For only the strongest predeclared behavioural findings (not indicator signals or indicator filters), conduct one-position-at-a-time one-second replay with next-available bid/ask, structural invalidation, dynamic targets/trailing rules, fees, spread, funding where known, and depth/size stress. Time may be a maximum safety cap, not the primary exit logic.
8. October 21–31 is already inspected and is not a pristine holdout. Any positive discovery must remain provisional until collected on genuinely new dates. Do not promote or tune a rule on the basis of October alone.

## Priority first tests

- RSI 70/30 and 80/20 crossings and failed continuation, conditioned on trend regime.
- Price crossing/retesting 20/50/200 EMA and fast/slow EMA crossovers; measure whether flow and depth confirm or fade.
- Bollinger Band outside-close and re-entry; distinguish trend expansion from failed breakout.
- VWAP/session VWAP and rolling volume-profile POC/VAH/VAL acceptance or rejection.
- MACD zero-line/signal cross and histogram acceleration/deceleration, tested as event timing rather than standalone trade signals.
- ATR/range expansion after compression; test whether it precedes continuation, exhaustion or liquidity vacuum.
- Multi-indicator agreement versus disagreement, with matched controls, to test whether clustering changes crowd-like flow and stop/sweep behaviour.

## Required output

Publish a readable report with definitions, examples, coverage, charts, event counts, matched-control tables, failure cases and limitations. Update the experiment register for every run, including failed and rejected tests. Keep the strategy status unchanged unless a behaviour-derived rule—defined from observable market structure, order flow, liquidity and risk rather than indicator triggers—passes the existing promotion standard.

## Success criterion

Success is not finding an indicator with a high historical win rate or adding indicators to a trading system. Success is identifying a reproducible behaviour of other market participants around widely watched chart conditions, showing with independent market data what price, flow, positioning and liquidity do, locating where those participants become vulnerable, and then proving that a strategy based on that behaviour—not the indicator itself—can capture the opportunity after realistic costs on genuinely new data.
