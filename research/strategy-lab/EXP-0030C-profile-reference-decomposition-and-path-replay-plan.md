# EXP-0030C — Profile-reference decomposition and path-aware replay plan

**Parent result:** EXP-0030B v2, run 49775480668  
**Purpose:** determine whether the pooled volume-profile-touch difference is concentrated in particular completed profile references and whether it survives event-level, path-aware execution tests.  
**Status:** preregistered next experiment; no result claimed yet.

## 1. Why this experiment is next

EXP-0030B v2 found a small pooled relative advantage for volume-profile touches, especially short-labelled events. But pooling 1h, 4h and 24h POC/VAH/VAL references can hide opposite behaviours. Exact-reference post-run decomposition also showed strong directional asymmetry: for example, a touch around 1h VAL labelled long had positive event-minus-control outcomes, while a touch around the same reference labelled short had negative relative outcomes. Similar patterns appeared around 1h VAH and 4h VAH/VAL.

This is an exploratory clue, not a validated edge. The decomposition was performed after examining the pooled results, has many comparisons, and remains October-only. The next test must freeze the reference families and execution definitions before replay.

## 2. Frozen reference set

Test only causal, normal-source completed volume-profile references already present in EXP-0023B:
- 1h normal POC, VAH, VAL;
- 4h normal POC, VAH, VAL;
- 24h normal POC, VAH, VAL.

Keep normal-source profile levels distinct from RPI profile levels. Do not pool them. Do not add thresholds or references because a result looks attractive.

## 3. Event definitions

Use the existing corrected causal event labels, with no future data:
- touch;
- cross up / cross down;
- failed up / failed down.

For touches, retain direction exactly as encoded by the frozen catalogue. Report the number of unique event episodes after deduplicating same reference + event type + direction within the same five-minute close. Also report simultaneous multi-reference events separately; do not count them as independent trades.

Add pre-event descriptors, without changing the event definition:
- signed distance from prior completed 5m close to reference, in bps;
- distance in ATR units;
- approach velocity over prior 1, 3 and 6 completed 5m bars;
- 1m path into the event;
- prior trend state on completed 15m/1h/4h bars;
- normal-source buy/sell delta and RPI separately;
- effort versus price progress;
- spread, top-10 depth and imbalance before event;
- price acceptance/rejection and level migration after event.

## 4. Matched controls

Reuse the v2 matching design as a fixed comparator:
- same UTC date and 30-minute bucket;
- same exact reference;
- controls not event bars for that reference and excluded within ±1 five-minute bar;
- strictly pre-event market state only;
- up to three nearest controls;
- do not match on event-bar flow, event outcome, or forward price movement.

Report support separately for each exact reference and direction. If there is inadequate support, mark that cell insufficient; do not relax the rule after seeing returns.

## 5. Path-aware trade replay

The parent fixed-horizon returns are not a strategy. Replay candidate entries using one-second book/trade data only where valid coverage exists.

Primary entry variants:
1. event-close entry after the event is fully observable;
2. first subsequent one-second executable quote;
3. wait for a defined acceptance/retest, with the acceptance rule frozen before replay.

For every entry, use ask-side entry for longs and bid-side entry for shorts; exit on the opposite executable side. Include fees, funding where applicable, observed spread, a slippage stress, and explicit stale-book/latency assumptions. Exclude events whose required one-second path is incomplete; report coverage.

Structural invalidation:
- initial stop beyond the event's local swing / failed-reclaim extreme, with buffer based on contemporaneous spread and volatility;
- no fixed-time exit as the strategy;
- a time cap is permitted only as a safety stop and must be reported separately.

Dynamic management:
- compare no-trail structural stop with a volatility/structure-aware trail;
- move stop only after a predeclared structural confirmation or favourable excursion threshold;
- partial take profit only at a predeclared opposing liquidity/profile reference;
- final exit when structural premise fails, opposing liquidity is reached and rejected, or trailing stop is hit.

Do not optimize stop/target values on October. Use a small, predeclared parameter grid and report all combinations, including losers.

## 6. Required outputs

For each exact reference and long/short direction:
- event count, unique timestamps, overlap and control match rate;
- entry fill assumptions, book-age and path coverage;
- average/median net R, win rate, payoff ratio, profit factor, expectancy;
- MAE/MFE, stop-first/target-first proportions, hold duration;
- adverse excursion and gap/slippage tail;
- dynamic stop/target exit reason;
- daily-block uncertainty;
- sensitivity to fee and slippage assumptions;
- comparison against matched controls and a simple event-close baseline.

No single average-return statistic is sufficient. A strategy candidate must demonstrate a robust payoff distribution and realistic execution, not merely a statistically different fixed-horizon return.

## 7. Validation and decision rules

- October is discovery only. Oct21–31 is already inspected and is not a holdout.
- Do not promote a candidate from October. Freeze the complete rule and validate on genuinely untouched later data or a newly collected period.
- Require separate long and short evidence; do not mirror one side automatically.
- Require net performance after realistic fees, funding and slippage; robust daily-block uncertainty; and stability across nearby settings.
- Require reward/risk distribution, not a promised >3:1 result. No guaranteed trades.
- If exact-reference results reverse across 1h/4h/24h, treat them as separate regimes, not one blended strategy.
- If the signal disappears after event deduplication, execution costs or controls, record a negative result and stop tuning.

## 8. Hypothesis status

**Research lead only:** a profile touch may encode whether price is holding above or below a completed value-area boundary, and this state may contain directional information beyond matched pre-event volatility/spread/depth/return conditions.

**Not established:** institutional positioning, stop clusters, liquidation magnets, a causal indicator effect, or an executable trading edge.
