# EXP-0032 — aggressor effort, price progress and opposing-liquidity response

## Question

When unusually aggressive buyers or sellers hit the BTC perpetual market, does price progress in the aggressor's direction? Does opposing-side visible depth replenish or withdraw? Which combinations precede continuation, reversal or failed pressure, and do they add information beyond matched pre-event market conditions?

This is a study of observable public footprints, not direct identification of market makers, institutions or individual traders.

## Frozen design

- Primary timeframe: completed 5m bars; forward outcomes use the next 1m path for 1/5/15/30/60/180m horizons.
- Aggressor direction: sign of signed taker flow.
- Effort: absolute signed flow, binned using past-only rolling 24h thresholds at the 75th and 90th percentiles. Native quantities are not converted.
- Price progress: sign(flow) × completed-bar log return in bps. Progress bins use past-only 25th and 50th percentiles.
- Opposing depth response: ask 10-level average-depth percentage change for buyer aggression; bid 10-level average-depth percentage change for seller aggression. Positive is a replenishment proxy; zero/negative is not replenishing. This cannot distinguish executions from cancellations or identify a liquidity provider.
- Context: hourly OI change state (up/down/flat/missing), funding and mark/index premium. Hourly OI is lagged and partial from 13 October; missing earlier data remains missing.
- Event groups: flow75/flow90 × progress25/progress50 × buyer/seller aggression × opposing-depth-replenishing/not-replenishing. Thresholds are causal and predeclared.
- Controls: up to three non-event bars from the same UTC date and half-hour bucket, with at least 10m separation; match only on one-bar-lagged volatility, spread, bid/ask depth, prior returns, ATR, range position, EMA distance, flow z-score, funding and basis. Never match on current event-defining flow/progress/depth or forward outcomes.
- Report both all-event and 30m/180m non-overlap sensitivities. Daily UTC block bootstrap; Benjamini–Hochberg FDR across the predeclared comparison family.
- Outcomes use EXP-0014 spread-crossed +2bps stress estimates, not actual fills; fees/funding cashflows and exact quote-side fills are not included.
- October 1–20 development; October 21–31 previously inspected diagnostic, not untouched validation.

## Interpretation discipline

High effort + low progress may be consistent with absorption, but also with hedging, basis arbitrage, thin liquidity, offsetting flow, or aggregation artefacts. Depth replenishment/withdrawal is a visible-book proxy, not proof of a market maker's intention. OI cannot identify whether new positions are long or short. No liquidation feed is available.

## Promotion gate

No pattern is promoted from this experiment. A candidate must show stable event-minus-control advantage in both segments, survive FDR and non-overlap checks, have tolerable adverse tails, then pass exact bid/ask replay with dynamic structural exits, fee/funding/depth/latency stress and untouched later-date validation.
