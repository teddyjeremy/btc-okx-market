# EXP-0030 — Indicator reference levels × large-participant footprints

## Purpose

Join the two research tracks. Indicators and chart references are **not proposed as our trading indicators**. They are observable public reference points that other traders may monitor. The question is whether participant behaviour changes around those references, and whether those changes create a measurable opportunity.

This study must not infer that all traders use an indicator, identify a specific institution, or claim that a level was deliberately targeted. It tests observable reactions against matched ordinary conditions.

## Research questions

1. Do aggressive buy/sell effort, price impact, spread and displayed liquidity change when price reaches or crosses widely watched technical references?
2. Do failed breaks, reclaim/acceptance and repeated tests produce different footprints from clean continuation?
3. Are reactions stronger when several independent reference families converge, or does convergence simply reflect ordinary volatility and trend?
4. Does any footprint occur before the obvious move, or only after price has already moved?
5. Do results differ by long/short direction, time of day, volatility regime and data-coverage period?

## Predeclared reference families

Calculate only from completed candles, with parameters frozen before evaluation:

- Trend references: EMA 20, 50 and 200; MACD (12,26,9) state/cross.
- Momentum crowd references: RSI(14) zones 30/50/70; Stochastic (14,3,3) zones 20/50/80.
- Volatility references: Bollinger Bands (20,2); ATR(14) normalized to price.
- Participation/value references: session VWAP and causal 1h/4h/24h traded-volume POC, VAH and VAL where coverage permits.
- Price structure references: prior completed 5m/15m/1h swing highs/lows and prior session/day high/low.

Do not treat every parameter variation as a new discovery opportunity. No parameter optimization in this experiment.

## Event definitions

For each reference family, create separate event labels:
- touch / approach within a predeclared distance scaled by contemporaneous spread or ATR;
- cross and close beyond;
- failed cross followed by close back inside;
- reclaim after a sweep;
- repeated test within a fixed observation window.

Events are timestamped only after the relevant candle closes. Store the reference value and distance as known at that time. Deduplicate same-family events and report overlapping families rather than silently counting one market episode many times.

## Participant-footprint measurements

Use source-separated normal public trades and keep RPI separate:
- aggressive buy and sell native quantity, signed imbalance and CVD;
- effort versus price progress / impact per 1,000 native contracts;
- top-1/top-5/top-10 displayed bid and ask depth, spread, imbalance and microprice where reliable;
- replenishment, depletion and price-level migration, with no automatic claim of cancellation or hidden orders;
- one-second sequence around event where valid, plus completed 1m and 5m summaries.

OI, account long/short ratio and top-trader ratios are contextual only at their actual hourly/daily sampling frequency. Hourly OI begins 13 Oct 15:00 UTC; daily OI covers Oct 1–31. Never use hourly OI to label earlier October events or interpolate missing hours.

## Controls and outcome design

For each event, select non-event controls from the same UTC date and 30-minute time-of-day bucket, matched on pre-event realised volatility, spread, depth, prior return/range and distance to the relevant reference. Do not match on the event-defining flow/impact variables. Exclude controls near other events.

Measure pre-event footprint windows (e.g. -5 to 0 minutes) and post-event response (5/15/30/60/180 minutes). Show event and control distributions, paired differences, daily-cluster bootstrap intervals, sample sizes and unmatched counts. Separate long and short.

A second-stage replay is allowed only for frozen footprints that survive the matched comparison. It must use next-available bid/ask, non-overlapping positions, structural invalidation, dynamic stop/trailing/target logic, actual spread, fee/funding sensitivities and realistic path coverage. A time cap is safety only, not the strategy exit.

## Timeframes and data coverage

- 5m is the primary decision/context timeframe.
- 1m contributes sequencing and execution context, not a replacement decision timeframe.
- 15m/1h/4h context must use completed bars only.
- One-second book/trade analysis requires valid overlapping timestamps.
- Every source is joined on UTC timestamps; every experiment reports each source's first/last timestamp, missing intervals and overlap window.
- October 21–31 was previously inspected and is not a pristine holdout. October discovery cannot be presented as independent validation.

## Decision rules

- Report evidence and alternative explanations separately.
- Correct for multiple testing / report the number of tested families and event variants.
- A statistically interesting footprint is not a strategy. No indicator is added to the user's system because it screened well.
- If effects reverse across periods, disappear against matched controls, have severe tails, or vanish after costs, record the negative result and stop tuning that October definition.
- Promotion requires genuinely new dates and complete-trade replay. No certainty claims or guaranteed trade counts.

## Relationship to ongoing work

EXP-0029A first tests quiet high-effort / low-impact behaviour without indicator conditioning. EXP-0030 then tests whether the same participant footprints change around widely watched references. This order avoids selecting an indicator level because it happens to coincide with an already selected event.
