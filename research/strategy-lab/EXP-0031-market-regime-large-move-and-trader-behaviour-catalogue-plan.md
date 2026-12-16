# EXP-0031 — Market-regime, large-move and trader-behaviour catalogue

**Status:** research plan; not a strategy or promotion  
**Instrument:** OKX BTC-USDT-SWAP  
**Discovery window:** October 2026 only  
**Primary decision timeframe:** completed 5-minute bars  
**Context/execution:** 1-second and 1-minute observations; completed 15m/1h/4h context  
**Research timestamps:** UTC

## 1. Purpose

Build a causal catalogue of the market situations in which BTC makes substantial directional moves, stalls, reverses or traps participants. The purpose is to understand other participants' likely expectations, positioning, mistakes and forced responses, then use those findings to formulate a small number of selective long/short strategy hypotheses.

This is not an indicator-optimisation exercise. Technical indicators are treated as public reference points that may influence trader decisions. Open interest, account/position ratios, taker flow, CVD, funding, mark/index basis, order-book behaviour, volume profiles and liquidation proxies are used to investigate actual market footprints and test competing explanations.

No public-data pattern can identify a specific institution's intention. Describe observable footprints first; label participant explanations as hypotheses.

## 2. Market-event catalogue

Create mutually auditable event labels, preserving overlapping labels rather than forcing each bar into one category:

1. Strong uptrend / strong downtrend.
2. Weakening trend and trend exhaustion.
3. Range / balance / volatility compression.
4. Upside breakout and downside breakdown.
5. Failed upside breakout and failed downside breakdown.
6. Reversal after an extended move.
7. Liquidity sweep and reclaim of prior swing/session/day levels.
8. Fast expansion / volatility shock.
9. Forced-flow or liquidation-proxy cascade.
10. Absorption / high effort with low price progress.
11. Quiet position-building candidate: price/range quiet while OI changes; explicitly not called accumulation without corroboration.
12. Post-event continuation, retest, failure or mean reversion.

Use only information available at the event timestamp. Define swings only after confirmation and make confirmed levels available from that confirmation onward. Use completed higher-timeframe bars only.

## 3. Causal event definitions to freeze before outcomes

- **Trend:** combine rolling completed 5m returns, swing structure and slope/dispersion; thresholds learned on the development portion only. Report several strengths rather than one arbitrary binary state.
- **Range/compression:** low realised range/volatility relative to a trailing, past-only distribution, plus bounded swing structure.
- **Breakout:** completed 5m close beyond a prior, already-known range/swing boundary by a predeclared buffer.
- **False breakout:** breakout label followed by a close back inside the prior range within a frozen window; keep upside and downside separate.
- **Sweep/reclaim:** price trades beyond a previously confirmed high/low and closes back across it; require the level to pre-exist the event.
- **Reversal:** prior directional extension followed by a confirmed structural failure and opposing close/flow; separate early warning from confirmation.
- **Large move:** forward maximum favourable excursion (MFE) exceeding predeclared thresholds in bps and in units of trailing pre-event volatility/ATR. Define outcomes after labels; never use future excursion to define a predictor.
- **Absorption candidate:** unusually high signed aggressive flow/volume with low price progress or repeated replenishment. It is a footprint proxy, not proof of a particular actor.
- **Crowding candidate:** extreme account/position ratios or funding relative to past-only distribution, combined with price/flow/market response. Ratios are not direct net positioning.

Publish the exact formulas, lookback windows, quantile cutoffs and boundary handling in code and metadata before evaluating forward outcomes. Avoid tuning thresholds on the entire October sample.

## 4. Evidence stack — join without inventing coverage

For each event, assemble:

- Price: 1s/1m/5m OHLC or midpoint path; 5m primary; completed 15m/1h/4h context.
- Open interest: native contract and coin measures kept distinct; actual timestamps only. Hourly OI begins 2026-10-13 15:00 UTC; do not backfill earlier hours or claim intraminute OI.
- Positioning: all-account long/short, top-trader account ratio and top-trader position ratio. Preserve their distinct meanings and partial hourly start around 2026-10-13 16:00 UTC; daily series may be used only at daily resolution.
- Taker volume and signed trade flow/CVD: source 0 normal trades primary; source 1 RPI separate; retain native units.
- Funding and mark/index: exact timestamps and actual sampling cadence; do not interpolate.
- Order book: exact top-of-book plus 5-/10-level depth and wider-depth data where available; measure quote age, spread, replenishment/withdrawal and depth changes. Avoid calling displayed liquidity executable size.
- Liquidations: no dedicated historical liquidation feed was identified; distinguish actual feed observations from inferred liquidation/forced-flow proxies.
- Public indicator references: EMA20/50/200, MACD, RSI, Stochastic, Bollinger, ATR, session VWAP, causal profiles and prior highs/lows. Record touches, crosses, failed crosses and reclaims as possible trader-attention events, not as strategy entries.

For every feature/event publish row count, first/last timestamp, cadence, gap distribution, missingness and exact overlap with the outcome path. Join only on observed timestamps and known publication availability. Never zero-fill or interpolate.

## 5. Participant-role identification and behaviour attribution

Build a participant-role catalogue. The task is to infer role-like behaviour from observable footprints, not to name private entities or assert identity.

### Participant groups to investigate

1. **Liquidity providers / market makers:** two-sided quote provision, spread management, inventory-sensitive quote changes, replenishment, quote withdrawal, adverse-selection avoidance and possible hedging. Test book behaviour alongside executed trades and subsequent price impact; visible depth alone is not proof of intent.
2. **Directional large traders / whales:** unusually large executed flow, persistent one-sided activity, price impact, repeated participation and possible iceberg-like replenishment. Separate observed large prints from claims about a single beneficial owner.
3. **Trend-following and systematic momentum participants:** response around EMA structures, MACD/momentum changes, swing breaks, volatility filters and sustained flow. Infer likely rule families from repeated conditional behaviour, not from indicator coincidence.
4. **Breakout traders:** activity around prior highs/lows, range boundaries, session/day levels and volatility expansion; test genuine acceptance versus failed breakout and trapped-side unwind.
5. **Mean-reversion / liquidity-taking participants:** activity around VWAP, Bollinger extremes, RSI/Stochastic extremes, profile edges and deviations from recent value; test whether fading is rewarded or run over by trend.
6. **Retail/crowd positioning:** account long/short ratios, top-trader account ratios and funding extremes as aggregate proxies. These do not provide a clean retail identity or individual account positions.
7. **Arbitrage / basis traders:** mark/index/perpetual basis, funding, spot-perpetual divergence and rapid convergence. Public BTC perpetual-only data may be insufficient to identify cross-venue or spot legs; label such interpretations low-confidence unless corroborated.
8. **Forced liquidations / stop-driven flow:** distinguish actual liquidation records (none in the current dedicated historical feed) from proxies such as abrupt OI contraction, high aggressive volume, fast price displacement and book thinning. Do not label every fast move a liquidation cascade.
9. **Hedgers / inventory managers:** possible non-directional or risk-transfer flow, including price/flow patterns inconsistent with simple directional speculation. Public data usually cannot identify hedger status; keep as alternative explanations.

### Required attribution discipline

For each participant-role hypothesis, record:
- Observable evidence and exact timestamps.
- Which data sources support it and their coverage.
- Expected footprint if the hypothesis is true.
- At least one competing explanation.
- What observation would falsify or weaken it.
- Confidence grade: high only for directly observed mechanics, medium for repeated multi-source role-like footprints, low for inferred motive or identity.
- Whether the same footprint occurs in controls and other market regimes.

Use language such as "consistent with liquidity provision" or "possible crowded breakout positioning", not "the market maker did X" or "institutions are hunting stops". Never claim an individual player was identified from aggregate public data.

## 6. Opponent behaviour and mistake hypotheses

For each event family test, separately and with controls:

- What a trend-following trader may infer from moving averages and swing structure.
- What breakout traders may infer from range highs/lows, volume expansion and indicator confirmation.
- What mean-reversion traders may infer from RSI/Stochastic/Bollinger extremes, VWAP and profile edges.
- What momentum traders may infer from MACD, CVD and taker imbalance.
- Where stops/invalidations may cluster around confirmed swings, session/day highs/lows and profile levels.
- Whether aggressive entries are rewarded with price progress or absorbed.
- Whether OI/position ratios/funding suggest new exposure, closing exposure or crowding; avoid claiming long-vs-short initiation from OI alone.
- Whether a failed move is followed by trapped-side unwind, liquidation proxy, opposite-side aggression or no repeatable effect.
- Whether liquidity replenishment/withdrawal precedes continuation, rejection or nothing.

For each proposed explanation include at least one competing explanation and the evidence that could falsify it. Do not infer institutional intent from a single book change, ratio or price wick.

## 7. Outcomes and execution-aware measures

At 1m, 5m, 15m, 30m, 60m and 180m, measure:

- Directional return, MFE, MAE and time-to-MFE/MAE.
- MFE/MAE in bps and pre-event volatility units.
- Probability of reaching +1R, +2R and +3R before -1R under predeclared structural risk definitions.
- Continuation, reversal, range re-entry and retest rates.
- Distribution tails, median, p10/p5, day-cluster confidence intervals and event-day counts.
- Long and short separately; event families and regimes separately.
- Matched controls from the same date/time-of-day and similar pre-event volatility, spread, depth, prior return/range and distance-to-level. Never match on event-defining flow or future data.
- Non-overlapping opportunity counts and overlap sensitivity. Repeated parameter rows are not independent trades.

For candidate replay, use exact bid/ask side, explicit fee tiers, funding cashflows when a position crosses funding timestamps, latency/staleness, depth-walk/size stress and conservative stop/target ordering. A one-second sampled quote is not proof of queue position or fill. Keep the 180m maximum as a safety cap only, not the strategy thesis.

## 8. Statistical discipline

- October is discovery only. October 21–31 was already inspected and is not a pristine holdout.
- Freeze a small primary hypothesis family before inferential comparisons.
- Use day-block bootstrap and account for multiple references, directions, horizons and feature families (e.g. Holm/FDR or a predeclared hierarchical procedure).
- Report negative and null results. Log every tested threshold/configuration to prevent repetition.
- Avoid selecting a setup on win rate alone. Require net expectancy, payoff ratio, profit factor, drawdown, adverse tails and stable results across distinct regimes.
- No strategy promotion from discovery results. Reserve later untouched OKX dates for final validation.

## 9. Strategy construction gate

A candidate strategy must be a causal, understandable sequence:

1. Regime/context condition.
2. Opponent-behaviour/event condition.
3. Confirming evidence from independent data families (e.g. price response + OI/positioning + taker flow/liquidity).
4. Entry trigger and executable quote rule.
5. Structural invalidation and stop.
6. Dynamic profit-taking/trailing rule tied to price structure and changing evidence.
7. Conditions that cancel the setup or prohibit entry.
8. Risk sizing and portfolio overlap limits.

Prefer a few exceptional setups over maximising signal count. A high win rate is not sufficient; the payoff distribution must be attractive after realistic costs. The goal of >3:1 reward/risk is a research objective, not a forced constraint or guaranteed outcome.

## 10. Deliverables

- Full-month event catalogue and market-regime timeline.
- Large-move and reversal event tables with precise coverage.
- Feature/event co-occurrence and matched-control analyses.
- Trader-behaviour/mistake catalogue with evidence, alternatives and confidence.
- Candidate strategy hypotheses with exact rules, not vague indicator combinations.
- Experiment register entry for every run, including failed runs.
- Detailed learner-friendly report and reproducible artifacts.

## 11. Explicit non-goals

- No news or narrative-based explanations.
- No assumption that all visible liquidity is real or executable.
- No direct identification of institutions or individual traders.
- No use of partial OI/positioning outside its observed coverage.
- No promotion of October-only results to a live/manual strategy.
