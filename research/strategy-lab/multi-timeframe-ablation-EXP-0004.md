# Expanded multi-timeframe ablation — EXP-0004

## Executive result

EXP-0004 completed successfully in [GitHub Actions run 49320560223](https://github.com/teddyjeremy/btc-okx-market/actions/runs/49320560223). It extended the first comparison with one-minute flow and consistency, and with multi-period 15-minute and one-hour trend alignment.

The extra filters created several attractive-looking later-period averages. However, most of those gains were not present in the development period. Some combinations also reduced the sample substantially. The correct conclusion is **regime dependence and an unresolved strategy edge**, not a validated long or short rule.

No filter is promoted.

## 1. What changed from EXP-0003

EXP-0003 tested simple direction agreement: did the latest 15-minute or 1-hour candle move in the same direction as the proposed 5-minute trade?

EXP-0004 added:

- Whether the five-minute aggregate one-minute taker flow agreed with the proposed trade.
- Whether the final one-minute taker flow agreed.
- Whether at least 60% or 80% of the five one-minute returns moved in the same direction as the full five-minute path.
- Whether the latest completed 15-minute trend over three 15-minute periods agreed.
- Whether the latest completed one-hour trend over three hourly periods agreed.
- Combined 15-minute and one-hour trend agreement.
- Combined one-minute flow with 15-minute and one-hour trend agreement.

This is a follow-up designed after seeing EXP-0003. It is therefore exploratory and has greater multiple-testing risk.

## 2. The workflow and data passed

- Workflow run: [49320560223](https://github.com/teddyjeremy/btc-okx-market/actions/runs/49320560223).
- Result: successful.
- Eligible five-minute bars: 8,807.
- Development bars: 5,736.
- Later-period bars: 3,071.
- Comparison rows: 660, covering 15 filter sets, two directions, two chronological samples and 11 forward horizons.

The same timing safeguards remain in force: 5-minute signals are evaluated only after a completed 5-minute candle; 1-minute inputs are from closed minutes; 15-minute and 1-hour inputs are used only after their actual candle close. The later October period is previously inspected, not a pristine holdout.

## 3. What the added filters showed

All returns below are **gross directional midpoint basis points** at fixed horizons. They are not net trade profits.

### Short direction

| Period / filter | Horizon | Observations | Win rate | Mean return | Gross gain/loss |
|---|---:|---:|---:|---:|---:|
| Development — 5m baseline | 60m | 2,295 | 46.8% | -0.185 bps | 0.985 |
| Development — 1h candle alignment | 60m | 1,166 | 48.3% | +1.420 bps | 1.110 |
| Development — 1m final-minute flow agreement | 60m | 1,337 | 47.7% | +0.284 bps | 1.023 |
| Development — 5m baseline | 180m | 2,295 | 47.0% | -0.450 bps | 0.979 |
| Development — 1m final-minute direction agreement | 180m | 1,258 | 47.1% | +0.149 bps | 1.007 |
| Development — 1h trend alignment | 180m | 1,116 | 46.8% | -3.491 bps | 0.854 |
| Later segment — 5m baseline | 60m | 1,358 | 51.8% | +3.251 bps | 1.286 |
| Later segment — 15m trend alignment | 60m | 884 | 51.7% | +4.749 bps | 1.432 |
| Later segment — 5m baseline | 180m | 1,346 | 51.3% | +7.969 bps | 1.405 |
| Later segment — 15m trend alignment | 180m | 875 | 52.0% | +10.038 bps | 1.518 |
| Later segment — 1h trend alignment | 180m | 753 | 53.4% | +10.180 bps | 1.473 |

The 15-minute trend filter improved the later-segment short averages at 60 and 180 minutes. The one-hour trend filter also improved the later 180-minute average and directional win rate. But these trend filters did not reproduce in development: the 15-minute trend-aligned short average was -0.515 bps at 60 minutes and -1.324 bps at 180 minutes; the one-hour trend-aligned short average was -1.181 bps at 60 minutes and -3.491 bps at 180 minutes.

This is a major warning. The higher-timeframe trend filters look helpful in the later sample but harmful in the earlier sample. They may be identifying the market regime that happened to dominate the later segment, rather than a stable rule.

### Long direction

| Period / filter | Horizon | Observations | Win rate | Mean return | Gross gain/loss |
|---|---:|---:|---:|---:|---:|
| Later segment — 5m baseline | 60m | 1,233 | 44.6% | -2.823 bps | 0.795 |
| Later segment — 1m consistency at least 0.8 | 60m | 435 | 45.5% | -1.092 bps | 0.915 |
| Later segment — 15m and 1h trend alignment | 60m | 393 | 43.3% | +0.369 bps | 1.031 |
| Later segment — 1m flow plus 15m/1h trends | 60m | 246 | 44.3% | +0.655 bps | 1.057 |
| Later segment — 5m baseline | 180m | 1,227 | 48.1% | -8.461 bps | 0.683 |
| Later segment — 1m consistency at least 0.8 | 180m | 432 | 51.6% | -3.477 bps | 0.852 |
| Later segment — 15m and 1h trend alignment | 180m | 390 | 50.3% | -1.867 bps | 0.897 |
| Later segment — 1m flow plus 15m/1h trends | 180m | 244 | 49.6% | -0.417 bps | 0.977 |

The one-minute consistency filter makes the later long results less negative, particularly at 180 minutes, but the average remains below zero. The two higher-timeframe trend filters together, or the combination with one-minute flow, make some 60-minute results slightly positive, but they are based on only 393 or 246 observations and did not reproduce in development. The 180-minute combined-flow result is still slightly negative.

A result close to zero before costs is not a usable trading edge. Fees, spread and slippage would make these small averages worse.

## 4. Interpretation

### The timeframes may be more useful for classifying the market than for voting on trade direction

A simple rule such as “only short when the 15-minute and 1-hour charts are also falling” looked good in the later sample but did not work in development. This suggests that the next question should be whether the higher timeframes can identify different market environments:

- Directional trend.
- Sideways/ranging market.
- Volatility expansion.
- Volatility contraction.
- Transition or failed breakout.

Then the 5-minute setup can be evaluated separately inside each environment. A continuation setup may behave differently in a strong trend than in a range. A reversal or failed-breakout setup may be more appropriate in another environment. This is a research direction prompted by the measured instability, not a conclusion that any of those strategies is already profitable.

### The one-minute chart is not a simple confirmation light

The 1-minute path and flow filters sometimes improve the average but often reduce the number of observations. A filter can improve an average by keeping only a small subset of larger moves while also missing many opportunities. We must examine the full distribution and actual trade outcomes, not only the mean.

### Long and short behaviour is asymmetric

The tested long momentum signals were generally weak in the later sample. Short momentum signals were much stronger there. That difference should not be converted into a permanent short bias. It should motivate a regime-conditioned study and a genuinely unseen test period.

## 5. Decision

**EXP-0004 does not validate a strategy and promotes no filter.**

The most interesting research leads are:

1. Test 15-minute and one-hour context as regime classifiers rather than simple direction votes.
2. Investigate whether one-minute directional consistency helps identify a better entry or simply selects a smaller subset of moves.
3. Test long and short rules separately.
4. Compare each candidate with a 5-minute-only baseline in chronological samples.
5. Proceed to complete-trade replay only after the conditions are precisely defined.

## 6. What must happen before a strategy can be called an edge

The current diagnostics use overlapping fixed-horizon observations and midpoint prices. They do not yet model a sequence of real positions. The next full replay must define the entry delay and executable side, stop placement, target, trailing stop, early exit, maximum holding time, fee schedule, spread, slippage, funding, stop/target ordering, position sizing and risk limit. It must report net expectancy, profit factor, drawdown, losing streaks, maximum favourable/adverse excursion, trade frequency and performance by regime.

The later October segment was already inspected. It cannot be used as a final untouched test. A new unseen data period is required before a candidate is promoted.

## 7. Manual trading lesson

When trading manually, use the hourly and 15-minute charts to describe the environment, the 5-minute chart to define the setup, and the one-minute chart to inspect the timing and behaviour inside the five-minute candle. Do not require every chart to agree blindly. If a filter has not demonstrated stable value, treat it as context, not as a rule. Above all, do not mistake a strong-looking backtest average from one market period for a reliable edge.
