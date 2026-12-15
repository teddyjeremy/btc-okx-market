# EXP-0009 — Integrated BTC Perpetual Market Mechanism Synthesis

**Instrument:** OKX BTC-USDT-SWAP  
**Data window:** October 2026 UTC, with known partial coverage  
**Purpose:** Combine price-formation, aggressive-flow, liquidity, multi-timeframe, replay, open-interest and positioning evidence into one coherent market model.  
**Status:** Research synthesis only. No strategy is approved for live trading.

## Executive conclusion

The strongest common lesson is that aggressive flow matters conditionally. It is not enough to know that buyers or sellers are active. We need to know how much opposing liquidity is available, whether that liquidity is replenished or withdrawn, how much price moves in response, whether open interest and positioning suggest new exposure or position reduction, and whether the move occurs at a meaningful market-structure location.

The current research supports three mechanisms to investigate:

1. **Pressure continuation / liquidity vacuum:** one side trades aggressively while the opposing book is thin or withdrawing; price impact per unit of flow rises.
2. **Absorption / trapped aggressors:** aggressive flow continues but price response weakens, while opposing liquidity remains or replenishes. The aggressors may be trapped if price subsequently reclaims the level.
3. **Liquidity sweep / failed breakout:** price trades through an obvious prior high or low, but cannot sustain acceptance beyond it; a reclaim and confirming flow may create a reversal opportunity. The historical liquidation and stop map is not directly observed, so these zones must be estimated from public market structure and liquidity proxies.

These mechanisms are not mutually exclusive. A sweep can first create a liquidity vacuum and then become an absorption/reversal event. The sequence and the price response matter more than a single indicator reading.

## 1. Evidence already established

### 1.1 Price formation: flow has a measurable but decaying relationship with short-term price response

The Q1 price-formation study found the correlation between signed one-second flow imbalance and forward midpoint return was:

| Forward horizon | Correlation |
|---|---:|
| 1 second | +0.05710 |
| 5 seconds | +0.05205 |
| 10 seconds | +0.04298 |
| 30 seconds | +0.02828 |
| 60 seconds | +0.02070 |

This is a weak positive association that decays with time. It is not a return forecast, win probability, or proof of causation.

The liquidity-conditioned comparison was more informative. In the thinnest opposing-depth group, mean absolute opposing depth was about 90.49 contracts and mean absolute 5-second movement was 0.914 bps. In the deepest group, corresponding values were about 1,995.95 contracts and 0.593 bps. Within every flow quintile, the thin-book group showed larger absolute 5-second movement than the deep-book group. In the highest flow quintile, the comparison was about 1.287 bps versus 1.037 bps.

**Interpretation:** aggressive flow has more price impact when it meets less opposing liquidity. Flow and liquidity must be studied together.

### 1.2 Persistent aggressive flow can move price first, then lose force

Q3 compared isolated flow with persistent and escalating flow. Directional midpoint response over the first five seconds was stronger for persistent escalating flow:

- Isolated flow: +0.0503 bps over seconds 0–5.
- Persistent, not escalating: +0.1065 bps.
- Persistent and escalating: +0.1346 bps.

But the next five-second response was much smaller:

- Isolated: +0.0092 bps over seconds 5–10.
- Persistent, not escalating: +0.0208 bps.
- Persistent and escalating: +0.0247 bps.

The calculated acceleration (second five-second response minus first five-second response) was negative in all three groups: −0.0411, −0.0856 and −0.1099 bps respectively. A daily paired bootstrap comparing persistent escalating with isolated flow put the acceleration difference around −0.0699 bps, with a 95% interval from approximately −0.0827 to −0.0578 bps.

**Interpretation:** more persistent and escalating aggression was associated with a stronger initial move, but not sustained acceleration. This is an important warning against chasing a large candle or high CVD reading after much of the immediate impact may already have occurred.

### 1.3 Multi-timeframe context: one long reversal candidate deserves a controlled challenge

The leading exploratory candidate, CAND_A, is a selective countertrend long:

- Completed 1-hour regime classified as downtrend.
- Completed 1-hour volatility in the development-defined middle range.
- Completed 5-minute six-bar momentum at or below the development 20th percentile (approximately −13.58 bps).
- Completed 1-minute path over the five-minute setup agrees with the long direction.
- Entry only after the five-minute close, using the next available quote approximation.

With a 60-minute time exit and an additional 2 bps round-trip cost stress on top of the replay's spread crossing:

| Segment | Trades | Win rate | Mean net bps | Profit factor |
|---|---:|---:|---:|---:|
| Oct 1–20 development | 20 | 65.0% | +14.07 | 3.43 |
| Oct 21–31, previously inspected | 20 | 65.0% | +18.43 | 3.17 |

The 30-minute variant was +13.13 bps on 24 development trades and +6.42 bps on 25 later-segment trades. The 180-minute result was unstable. The later segment has already been examined and is not a pristine holdout. These small samples do not establish a durable edge.

The 1-minute *price path* confirmation was more consistently useful than a flow-only confirmation in this candidate. A very strict path-consistency threshold (>=0.8) performed poorly in the later segment and sharply reduced sample size. More confirmation is not automatically better.

### 1.4 Near-book liquidity: the first 50 levels mostly describe the near touch

In the corrected 1–50-level enrichment, about 92.6% of bid-side and 92.9% of ask-side top-50 depth was within 1 bp on average; the median was 100%. Approximately 99% of observations had the 2 bp depth equal to the top-50 depth.

This means the 50-level snapshot captures most of the very-near-market displayed liquidity in this sample. The deeper 400/5000-level archives remain valuable for measuring liquidity farther from the touch, larger-order capacity and the shape of deeper liquidity. Static displayed depth is not a reliable standalone signal: orders can be cancelled, replenished, hidden, or consumed.

### 1.5 OI and positioning: a promising 24-hour state, but not an institutional footprint

In EXP-0008, the strongest repeated price/OI state for Candidate A was 24-hour price down with OI contract count up:

| Segment | Exit | Trades | Win rate | Mean net bps |
|---|---|---:|---:|---:|
| Development | 30m | 6 | 100.0% | +15.50 |
| Later inspected | 30m | 10 | 70.0% | +11.99 |
| Development | 60m | 6 | 83.3% | +27.16 |
| Later inspected | 60m | 8 | 75.0% | +41.67 |

The 1-hour price/OI quadrant did not remain stable between the two segments. The 24-hour result is therefore a narrow candidate state, not a general rule that rising OI during a decline is bullish.

Inside the 24-hour price-down/OI-up state, all 14 Candidate A 60-minute trades with positioning coverage had an all-account long/short account ratio above 1 and a top-trader long/short position-size ratio below 1. In plain language, more accounts were long overall while the aggregate position amount of OKX's top-trader group was more short-biased. OKX's top-trader group is an exchange-defined group based on open-position value; it is not a verified list of institutions. These ratios do not reveal identities, opening direction, hedges, stop levels or realised PnL.

Across Candidate A 30- and 60-minute samples, the top-trader position ratio had negative Spearman correlations with long trade returns in both segments (approximately −0.15 in development and −0.35 to −0.44 in the later inspected segment). Hourly OI contract-count levels were positively associated with returns in the same small samples. These are descriptive associations with substantial multiple-testing and small-sample risk.

### 1.6 Order-book changes and spread may matter more than a static snapshot, but findings are preliminary

The corrected EXP-0007 context joins explanatory book/flow features from the fully completed second before the entry decision, avoiding the earlier same-second leakage risk. The corrected ledger preserves the replay rows.

In the Candidate A context correlations, several features had the same correlation sign in the development and later segments across 30- and 60-minute exits: spread, bid depth, selected bid/ask depth changes, hourly OI contract count, and top-trader position ratio. However, the sample sizes are only around 16–35 trades per cell, many features were examined, and correlation is not evidence of incremental predictive value. For example, the positive relationship between spread and long outcomes may simply reflect volatility or event selection; it is not a reason to prefer wide spreads.

The first-pass funding archive contains 93 observations, but the funding cashflow estimate and semantics remain provisional. It must not be treated as fully validated realised funding.

## 2. The integrated market model

The evidence suggests that a trade setup should be evaluated as a chain of conditions, not as a vote among indicators.

### Layer A — Location: where is price relative to meaningful liquidity?

Build a map from:
- Previous day/week highs and lows.
- Completed 1-hour and 4-hour swing highs/lows.
- Equal or clustered highs/lows.
- Range boundaries and failed breakout levels.
- Session highs/lows and anchored VWAP references.
- Volume profile levels (POC/value area) where source data supports a defensible reconstruction.

These are *potentially vulnerable areas*, not known stop orders. Public data does not expose every trader's stop-loss or liquidation price.

### Layer B — Regime: what type of market are we in?

Use completed 1-hour and 15-minute information to classify:
- Directional trend versus range.
- Volatility regime using ATR/realised volatility and range expansion/contraction.
- Whether the market is extended relative to its recent range.
- Whether price is near a major structure boundary or in the middle of a range.

The 5-minute chart remains the decision chart. The 1-minute path is for timing and sequencing, not for replacing the 5-minute setup. All higher-timeframe values must be completed and available before the decision.

### Layer C — Pressure: who is currently crossing the spread?

Measure:
- Signed taker flow and flow imbalance.
- Cumulative volume delta and its slope.
- Trade count, average trade size and unusually large trade bursts.
- Flow persistence and acceleration.
- Flow relative to opposing depth (pressure ratio).

The sign of the flow says which side is more aggressive; the size relative to available liquidity says how much work that aggression must do.

### Layer D — Response: is pressure actually moving price?

Measure:
- Midprice response per unit of signed flow.
- Price impact over 1s, 5s, 30s and 1m windows.
- Directional efficiency: net price displacement divided by total path movement.
- Whether same-direction flow is producing smaller incremental returns.
- Whether the market accepts price beyond a breakout level or quickly reclaims it.

This is where continuation and absorption begin to separate.

### Layer E — Liquidity behaviour: is the other side holding, replenishing or disappearing?

Measure:
- Depth by side at 1/5/10/20/50 levels and distance bands (1/2/5/10 bps).
- Depth change over short and longer windows.
- Order-count changes and book concentration.
- Replenishment after trades consume displayed liquidity.
- Liquidity withdrawal ahead of price.
- Spread and microprice movement.
- Realised impact and subsequent markouts.

A static imbalance is only a snapshot. The change in depth and the response to executed trades are more informative about whether displayed liquidity is durable.

### Layer F — Positioning and leverage pressure

Use:
- OI contract-count changes separately from USD-notional changes.
- Price/OI quadrants at 1h, 4h, 12h and 24h, with each horizon tested independently.
- All-account long/short account ratio.
- Top-trader account ratio.
- Top-trader position-size ratio.
- Funding and mark/index premium.

Interpret combinations, not single readings. Rising OI means more contracts are open; it does not reveal whether new positions are long or short. A ratio above one is an aggregate tilt, not proof of crowdedness or an institution's direction. Funding is a cost/positioning signal, not a standalone reversal trigger.

### Layer G — Entry and invalidation

A low-risk entry is not simply an entry at a low price. It is an entry where:
- The location has a defensible market-structure reason.
- The proposed direction has evidence from pressure and response.
- The trade can be entered after the signal is observable.
- The invalidation point is close enough that the potential reward justifies the risk and costs.
- The path to the first opposing liquidity area is large enough after fees, spread, slippage and funding.

The stop should be beyond the actual structural invalidation, with volatility used to avoid placing it inside ordinary noise. Position size should be calculated from the stop distance and a fixed account-risk budget. Leverage changes margin usage and liquidation exposure; it does not make a poor entry lower risk.

## 3. Three testable trade mechanisms

### Mechanism 1 — Continuation after a liquidity vacuum

Potential sequence:
1. Higher-timeframe context supports the direction.
2. Price approaches or breaks a meaningful level.
3. Aggressive flow increases.
4. Opposing depth is thin or withdraws.
5. Price impact per unit of flow rises and price accepts beyond the level.
6. Entry occurs on a controlled retest or continuation trigger, not simply after an extended impulse.

Failure conditions:
- Opposing depth replenishes.
- Flow remains aggressive but price stops advancing.
- Price quickly reclaims the broken level.
- Spread/slippage makes the remaining move unattractive.

### Mechanism 2 — Absorption and reversal

Potential sequence:
1. Price reaches a known structure/liquidity area after an extended move.
2. Aggressive flow remains one-sided.
3. Price response per unit of flow declines.
4. Opposing depth holds or replenishes.
5. The market fails to make a new meaningful extreme and reclaims the level.
6. The 1-minute path confirms the turn inside a completed 5-minute setup.

This is consistent with the broad lesson from Q3: persistent aggression can create a strong initial move while subsequent response fades. It is not sufficient to label every slowdown as absorption; a price reclaim and durable follow-through are needed.

### Mechanism 3 — Sweep, reclaim and trapped-position release

Potential sequence:
1. Price trades beyond an obvious prior high/low or range boundary.
2. Activity and possibly OI change increase around the event.
3. Price cannot sustain acceptance beyond the level.
4. Aggressive flow or book behaviour changes.
5. Price reclaims the level; the opposite side becomes vulnerable if it entered late.
6. Entry is taken after reclaim confirmation with invalidation beyond the sweep extreme.

A sweep is not automatically a reversal. Some breaks are genuine continuation. The study must distinguish failed acceptance from successful acceptance and track the subsequent 1m/5m path.

## 4. What the current evidence does not establish

- No historical feed in the current dataset directly identifies every liquidation event.
- No public aggregate ratio identifies named institutions, their entry prices, hedges, stops or realised PnL.
- A book snapshot cannot prove that displayed liquidity was genuine or would remain available.
- OI increase alone cannot distinguish new longs from new shorts.
- The October 21–31 segment has already been inspected; it is not an untouched holdout.
- OI and hourly positioning coverage begins around October 13, so it cannot be used as if it covered the entire month.
- The 24-hour OI/positioning result has small sample counts and a material multiple-testing risk.
- Current replay execution approximates delayed fills and spread crossing; it does not yet fully model queue priority, partial fills, market impact, variable latency or every intrasecond stop/target sequence.
- Funding history is parsed but its cashflow implementation still needs validation.
- The current sample is insufficient to claim a stable edge or estimate live win probability.

## 5. Next integrated experiment — freeze entries, test mechanisms separately

The next experiment should not search hundreds of new thresholds. It should use the fixed Candidate A entry events as a controlled benchmark and ask whether the integrated market-mechanism variables explain *which trades work and which fail*.

1. Freeze the existing Candidate A entry events and original development thresholds.
2. Reconstruct, for every event, the preceding 5m/15m/1h context and the 1m path available at the decision time.
3. Add pressure, price-response, depth-change, replenishment, spread and microprice features from strictly prior observations.
4. Add the 24h price/OI state and account-versus-top-trader positioning only where those observations are available with the correct lag. Report the coverage loss explicitly.
5. Label events descriptively as continuation-like, absorption-like, sweep/reclaim-like, or ambiguous. Do not use future data to define an entry feature; future path is used only to score the outcome label.
6. Compare each feature family individually against the frozen baseline before testing interactions.
7. Test a small number of predeclared interactions: pressure × opposing depth; aggressive flow × price response; OI state × positioning divergence; structure reclaim × 1m path.
8. Keep long and short results separate. The current Candidate A is a long-only candidate; it must not be assumed to generalise to shorts.
9. Replay 30/60/90/180-minute management variants with conservative stop/target sequencing, realistic delays, actual fee tier when supplied, validated funding, and additional slippage stress.
10. Report sample counts, missing-data coverage, net expectancy, profit factor, drawdown, losing streaks, MFE/MAE, daily concentration and sensitivity. Do not promote a filter because it improves a small selected sample.

The 400/5000-level archives should be parsed next for selected event windows first. Their purpose is to test whether deeper liquidity adds information beyond the near-touch 50-level book, not to add more columns without a research question.

## 6. Indicator library: what to test and what each family is allowed to contribute

The following are candidate measurements, not pre-approved signals:

- **Trend/structure:** EMA/SMA slopes and alignment, swing structure, higher highs/lows, range boundaries, Donchian channels, ADX.
- **Momentum/exhaustion:** RSI, MACD histogram/slope, ROC, CCI, Williams %R, stochastic measures, momentum divergence.
- **Volatility:** ATR, realised volatility, Bollinger width, Keltner width, range expansion, volatility percentile.
- **Price/volume reference:** session VWAP, anchored VWAP, volume profile/POC/value area, relative volume, volume climax.
- **Order flow:** CVD, taker buy/sell imbalance, trade-size distribution, large-trade bursts, flow persistence, flow/price divergence.
- **Liquidity/microstructure:** spread, depth at levels and price bands, depth slope, imbalance, microprice, pressure ratio, replenishment, withdrawal, impact and markout.
- **Derivatives/positioning:** OI changes, price/OI quadrants, account and top-trader ratios, funding, mark/index premium, liquidation estimates where independently sourced.
- **Time/regime:** session and UTC hour, weekday, trend/range regime, volatility regime, event windows.

Indicators that measure the same underlying thing should be treated as correlated alternatives, not independent votes. For example, RSI, ROC and MACD can all encode recent momentum. The experiment should measure redundancy and incremental value, then retain the simplest stable representation.

## 7. Decision

**No final strategy is selected.** Candidate A remains the fixed benchmark because it is the only current replay candidate with a repeated positive result across the two inspected October segments under the stated cost stress. The integrated market model provides a way to explain and challenge that result. The next objective is to determine whether pressure, liquidity response and positioning improve the quality of the same entries, not to invent a new strategy from attractive-looking indicators.
