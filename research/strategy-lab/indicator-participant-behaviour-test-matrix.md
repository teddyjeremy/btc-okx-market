# Indicator and Market-Participant Behaviour Test Matrix

Status: research specification; no indicator is promoted by inclusion in this matrix. EXP-0051 is closed with no edge; see `EXP-0051-DELAYED-ENTRY-FINAL-AUDIT.md`.
Instrument: OKX BTC-USDT-SWAP. Primary setup timeframe: 5m; 1m execution; completed 15m/1h/4h context. Holding horizon: 1–180m.
Historical core: October 2026. Partial feeds and unavailable fields must remain explicitly labelled.

## Research objective

Test which observable measurements reveal participant behaviour and add out-of-sample information about future price path, trade risk and exit timing. We do not claim to identify individual institutions, their private indicators, their orders, or exact stop/liquidation prices. Public top-trader statistics describe an exchange-defined cohort, not named institutions. Liquidation levels inferred without a direct liquidation feed are proxies only.

## Indicator families and test coverage

| Family | Measurements to calculate/test | Participant question | Current coverage / caveat |
|---|---|---|---|
| Price and structure | 1m/5m/15m/1h/4h returns; swing highs/lows; equal highs/lows; range position; breakout/retest/failure; candle body/wicks; close location; trend efficiency; gaps | Is price accepting a new area, rejecting it, or rotating? | Trade/book and 1m mark/index data available; structure levels must be causally computed |
| Volume and participation | Base/quote volume; trade count; average/median trade size; size quantiles; buy/sell volume; CVD; volume z-score; volume per unit range; volume profile; VWAP distance | Who is crossing the spread and how much participation accompanies movement? | Public trades available; RPI source kept separate from normal visible-book matching |
| Aggressor flow | Signed volume imbalance; trade intensity; buy/sell burst rate; rolling CVD slope/change; persistence; acceleration/deceleration; price response per unit flow | Is aggressive demand/supply moving price or being absorbed? | Public trades available; Q2 report requires rewrite; Q3 found initial pressure but deceleration |
| Order-book liquidity | Spread; best-level and cumulative depth at 1/5/10/20/50/400/5000 levels; depth within 1/2/5/10/25bps; imbalance; book slope/convexity; concentration; large displayed walls; distance to liquidity | Where is visible liquidity and how does its distribution change? | 50L and 5000L archives; EXP0010 parity validated; static depth alone is not an entry signal |
| Liquidity dynamics | Add/remove rates; replenishment after execution; depletion; withdrawal; persistence of walls; quote churn; resilience/recovery time; price impact; effective spread; realized spread; markouts | Is liquidity genuinely available, replenishing, retreating or being consumed? | EXP0011/0040/0041 completed: gross L2 changes and trade/book residuals did not identify cancellations/replenishment or yield an edge; 1s L2 sampling cannot reconstruct queue sequence; residuals remain proxies |
| Absorption and exhaustion | Aggressive volume at price vs price progress; repeated tests; stalled midpoint; replenishment residual; flow/return divergence; failed breakout after high effort | Is one side absorbing the other side's aggression? | EXP0026A-C absorption catalogue, matched controls and one-second replay completed; no cost-aware edge. Do not equate raw book delta with cancellations |
| Open interest | OI level/change/percentage change; acceleration; price/OI joint states; OI change per traded volume; OI during breakout/reversal | Are positions being added, closed or rotated as price moves? | Hourly coverage begins Oct13 15:00 UTC; use only after availability and lag |
| Positioning/crowding | All-account long/short account ratio; top-trader account ratio; top-trader position-size ratio; changes, extremes, divergences, z-scores | Is one cohort crowded, and do larger-position accounts differ from the broad account population? | Hourly coverage begins Oct13/16; top-trader cohort is top 5% by open-position value, not necessarily institutions |
| Funding and basis | Funding level/change/forecast if available; mark-index premium; futures premium; basis change; funding vs positioning divergence | What is the cost/pressure of holding leveraged positions and how stretched is futures pricing? | Funding archive has 93 October observations; cashflow semantics require validation; mark/index 1m data available |
| Liquidation / forced flow | Direct liquidation volume/side if obtained; otherwise rapid OI decline + extreme flow + volatility/range expansion + sweep/reclaim proxies | Is a move being amplified by forced position closure? | No dedicated historical liquidation feed currently; all inferred zones/events labelled proxy |
| Volatility and risk | Realized vol at multiple windows; ATR/range; volatility percentile; compression/expansion; jump/gap; downside/upside semivariance; range expansion | Is risk expanding, contracting or asymmetric? | Derivable from 1m price data; must be computed without future bars |
| Cross-market context | Spot/perp basis, index/mark divergence, related venues if added, funding dispersion | Is pressure isolated to this contract or broad across venues? | Current dataset primarily OKX; external venue data not yet integrated |
| Execution and costs | Spread crossing; depth-aware slippage; market impact; delayed fill; partial fill; fees; funding; adverse selection; stop/target path | Could a real trader capture the apparent move? | Must be included in all candidate replay; no gross-only strategy promotion |

## Required experiments for every feature

1. Compute causal values on 1m, 5m, 15m, 1h and 4h. Higher-timeframe bars must be completed before joining to a lower timeframe; use backward as-of joins and no backward fill.
2. Evaluate forward midpoint and executable-price returns at 1, 5, 15, 30, 60 and 180 minutes, and record MFE, MAE, time-to-target, time-to-invalidation and path ordering.
3. Report long and short separately. Report sample counts, median and mean, hit rate, tail outcomes, confidence intervals and day-clustered uncertainty.
4. Test levels, changes, rates, acceleration, persistence, extremes/quantiles and nonlinear bins. Do not assume a high reading is bullish or bearish.
5. Condition on volatility, trend/range regime, UTC session, liquidity depth and relevant positioning state.
6. Test single-feature value first, then incremental value over a price/flow baseline, then interactions. Use ablation and avoid redundant indicators that encode the same underlying information.
7. Apply realistic spread crossing, fees, depth-aware slippage, delayed execution, funding where applicable, and stop/target execution rules.
8. Separate development from validation chronologically. October 21–31 has already been inspected in earlier experiments and is not a pristine holdout. Do not describe it as untouched OOS.
9. Promote a rule only after adequate sample size, stability across days/regimes, realistic net performance, and a genuinely untouched later period or new collection period.

## Participant-behaviour event studies

Build aligned event windows around:
- breaks of prior swing highs/lows and equal highs/lows;
- repeated tests and failed breaks;
- unusually large aggressive trade bursts;
- high flow with little price progress (candidate absorption);
- rapid depth withdrawal or replenishment;
- price/OI divergence and abrupt OI contractions;
- extreme positioning/funding states;
- volatility expansion after compression.

For each event, compare pre-event state, event-time behaviour, post-event follow-through and reversal, plus matched non-event controls. Freeze event definitions before measuring outcomes to reduce selection bias.

## Institutional-view reconstruction

A professional-style dashboard should combine, not isolate:
1. market structure and multi-timeframe context;
2. liquidity map and depth/resilience;
3. aggressive flow, trade size and price impact;
4. absorption, replenishment and failed auction evidence;
5. OI, positioning, funding and basis;
6. volatility, scenario invalidation and execution cost.

The dashboard is an analytical reconstruction from public data, not a claim about any firm's proprietary terminal or private signals.

## Revised continuation after EXP-0051 (2026-12-19)

The former immediate sequence above is superseded: EXP-0011 trade/book matching and EXP-0026 absorption studies have completed, and EXP-0051's delayed-entry breakdown family is closed with no edge. Do not repeat those studies or create another threshold/exit variant of the failed breakdown rule.

The next distinct participant-footprint question is **concentrated large aggressive trades versus fragmented aggressive flow**:
- Use source-0 prints only for the primary normal-book comparison; retain RPI/source-1 separately.
- Derive large-print thresholds only from trailing, already-observed trade-size history. Do not use full-month quantiles to classify earlier events.
- Compare high large-print concentration with fragmented flow at similar total signed aggressive volume, pre-event volatility, spread, time-of-day and direction.
- Measure price progress per unit of aggressive volume, immediate impact, 5m–60m persistence/reversal and subsequent displayed-depth response. Keep all native quantities and units explicit.
- Treat size/concentration as an aggregate footprint, not an individual trader or institution identity.
- Freeze event definitions and control feasibility before outcome analysis. If the event/control pool is not feasible, stop before replay; do not relax matching after seeing results.
- Only proceed to an executable 1m–3h replay if a stable post-event difference and positive standalone net expectancy are first demonstrated. October is discovery only; November remains sealed.

Other open documentation/learning tasks (including Q2 report standardization) should not delay this empirical test. Keep the 5m decision framework and use 1m data to describe event sequencing, not as a replacement decision timeframe.

## Interpretation rules

- Correlation is not causation or a trade rule.
- Exchange aggregate positioning does not identify individual institutions.
- A visible book wall may be cancelled and is not a guaranteed stop/liquidation level.
- Book-size residual after subtracting matched public trades is not exact cancellation or replenishment truth.
- Liquidation proxies must never be reported as observed liquidation prints.
- Small event samples are descriptive, not proof.
- No strategy is promoted on gross returns or a previously inspected validation segment alone.
