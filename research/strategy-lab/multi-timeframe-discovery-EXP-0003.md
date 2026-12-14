# Multi-timeframe discovery — EXP-0003

## Executive result

The first multi-timeframe analysis completed successfully in GitHub Actions run [49320082810](https://github.com/teddyjeremy/btc-okx-market/actions/runs/49320082810). It proves that the data pipeline can construct a 5-minute decision framework with 1-minute internal-path information and completed 15-minute/1-hour context without exposing future candle information.

It does **not** identify a validated trading strategy. The first measured results show strong time/regime dependence. A 15-minute alignment improved one later-period short diagnostic, but the same filter did not show a consistent benefit in the development period. The long-side momentum baseline was weak in the later period. No timeframe filter is promoted.

## 1. Data and coverage

- Instrument: OKX `BTC-USDT-SWAP`.
- Source: the validated Q3 second-level joined archive from run `49125652559`.
- First five-minute bucket: 2026-10-01 00:00 UTC.
- Last five-minute bucket: 2026-10-31 15:50 UTC.
- Five-minute bars built: **8,831**.
- Eligible bars: **8,807**.
- Development (October 1–20): **5,736 eligible bars**.
- Later October segment: **3,071 eligible bars**.

A five-minute bucket is eligible only when it has at least 270 observed one-second records, begins close to the bucket start, reaches at least the final ten seconds, and has the required next-interval midpoint reference. Missing intervals are not converted into quiet candles.

The later segment is October 21 through the available archive coverage. It was already inspected during earlier research and is **not a pristine untouched holdout**.

## 2. How each timeframe contributes

### 5-minute — the decision framework

The completed 5-minute candle supplies the setup features and the signal. The analysis uses candle return, momentum over several bars, range, body size, close location, realised volatility, volume/activity, taker-flow imbalance, depth imbalance, opposing depth, spread and directional efficiency.

The earliest reference entry is the first available one-second midpoint in the next five-minute interval. This is a research reference, not a guaranteed executable fill.

### 1-minute — the internal path

The source is aggregated into one-minute candles. A minute is accepted only with at least 50 observed seconds and timestamps close to both ends of that minute. The five minutes inside a 5-minute candle are used to calculate:

- Total five-minute path return from the first one-minute open to the final one-minute close.
- Aggregated taker-flow imbalance across those five minutes.
- Final one-minute return and final-minute flow imbalance.
- Directional consistency: the fraction of one-minute returns that moved in the same direction as the complete five-minute path.

Only five fully closed one-minute candles are used for a completed 5-minute decision. This first experiment studies the path at the 5-minute close; it does not yet simulate an earlier entry inside the developing 5-minute candle.

### 15-minute — completed intraday context

A 15-minute candle is built only from three contiguous, valid 5-minute candles. Its return, range, body-to-range, close location, three-period trend and rolling volatility become available only when the 15-minute candle has actually closed.

### 1-hour — completed broader context

An hourly candle is built only from twelve contiguous, valid 5-minute candles. Its features are likewise exposed only at the hourly close.

### Look-ahead protection

At every 5-minute decision timestamp, the code joins the most recent 15-minute and 1-hour candles whose completion time is less than or equal to that decision time. A still-forming higher-timeframe candle is never used. This is essential: a historical test must not see the final hourly close before a live trader could have known it.

## 3. What was compared

The first ablation used a simple 5-minute momentum baseline. Long signals were the upper 40% of development-period three-bar momentum; short signals were the lower 40%. Those cutoffs were learned on October 1–20 and held unchanged in the later segment.

The baseline was compared with:

1. 1-minute path direction agreeing with the proposed trade.
2. Final 1-minute direction agreeing with the proposed trade.
3. Latest completed 15-minute candle direction agreeing.
4. Latest completed 1-hour candle direction agreeing.
5. Both 15-minute and 1-hour candle directions agreeing.
6. 1-minute path, 15-minute and 1-hour directions all agreeing.

Each was measured separately for longs and shorts at 1, 3, 5, 10, 15, 30, 45, 60, 90, 120 and 180-minute forward horizons.

These are overlapping, fixed-horizon midpoint observations. They are not independent completed trades and do not include fees, executable spread crossing, slippage, funding, stops, targets or position management.

## 4. Key measured results

### Short signals: the later period looked much better than development

At the 180-minute horizon:

| Period and filter | Observations | Directional win rate | Mean directional return | Gross gain/loss ratio |
|---|---:|---:|---:|---:|
| Development — 5m only | 2,295 | 47.0% | -0.450 bps | 0.979 |
| Development — 15m agrees | 1,772 | 47.0% | -0.439 bps | 0.979 |
| Development — 1h agrees | 1,166 | 47.9% | -0.355 bps | 0.985 |
| Later segment — 5m only | 1,346 | 51.3% | +7.969 bps | 1.405 |
| Later segment — 15m agrees | 1,058 | 52.3% | +9.804 bps | 1.540 |
| Later segment — final 1m agrees | 741 | 52.0% | +9.269 bps | 1.472 |
| Later segment — 1h agrees | 712 | 51.0% | +6.234 bps | 1.276 |
| Later segment — 15m and 1h agree | 579 | 51.1% | +8.261 bps | 1.408 |
| Later segment — all three agree | 410 | 50.5% | +8.248 bps | 1.427 |

The 15-minute filter improved the later-segment 180-minute short average by **1.835 bps** versus the 5-minute-only baseline, while reducing the sample from 1,346 to 1,058 observations. But this improvement did not appear in development: the corresponding average changed only from -0.450 to -0.439 bps. This is not stable evidence of a durable filter.

At 60 minutes, the later-segment 5-minute-only short baseline averaged +3.251 bps, with a 51.8% directional win rate and 1.286 gross gain/loss ratio. Final-minute agreement averaged +3.690 bps, but the win rate was 50.9% and the sample fell from 1,358 to 745. The apparent improvement in average return therefore does not mean the filter made more trades win.

At 30 minutes, the later-segment short baseline averaged +0.866 bps. Requiring both 15-minute and 1-hour alignment raised the average to +2.143 bps, but the directional win rate fell from 50.1% to 49.2% and the sample fell from 1,361 to 593. This suggests the average may be influenced by a smaller number of larger favourable outcomes. A complete trade replay must inspect the full outcome distribution.

### Long signals: weak in the later segment

At 60 minutes, the later-segment long baseline averaged -2.823 bps, with a 44.6% directional win rate and 0.795 gross gain/loss ratio. Requiring 1-minute path agreement improved the average to -2.471 bps and win rate to 46.2%, but the result remained negative before costs.

At 180 minutes, the long baseline averaged -8.461 bps, with a 48.1% directional win rate and 0.683 gross gain/loss ratio. 1-minute path agreement improved the average to -6.933 bps, but it remained substantially negative. The 1-hour alignment filter made the result worse at -10.754 bps and a 0.574 gross gain/loss ratio.

This does not prove that BTC should be shorted or that long trades never work. It says that this particular simple 5-minute momentum definition behaved very differently across the two sample periods and was poor for later-period longs.

## 5. What this teaches us about the market

1. **Timeframe agreement is not automatically an edge.** A filter can remove trades without improving the quality of the remaining outcomes.
2. **A 15-minute context filter may help in one regime and fail in another.** It improved later-period short continuation at 180 minutes, but development results did not confirm that improvement.
3. **The 1-minute path contains information, but its usefulness depends on the holding horizon and market regime.** Final-minute agreement was more promising than simple full-path agreement for some later-period short horizons, but the evidence is not consistent enough to promote it.
4. **The 1-hour view can be useful context without being a mandatory direction filter.** It helped some development-period 60-minute diagnostics but was not reliably beneficial later.
5. **Long and short rules may need to be different.** The same 5-minute momentum condition should not be assumed to work symmetrically in both directions.
6. **The market regime changed materially between the two chronological samples.** A rule that looks good only in the later segment may simply be describing that segment's market conditions.

## 6. Current decision

**No trading rule is promoted from EXP-0003.**

The 15-minute alignment for short continuation and final-minute confirmation are worth further investigation, not live use. The later-period numbers are gross midpoint diagnostics and the period was previously inspected. A few basis points of midpoint movement may disappear after spread, fees, slippage and delayed execution.

The 5-minute chart remains the primary decision framework. The 1-minute, 15-minute and 1-hour inputs remain evidence sources whose value must be demonstrated rather than assumed.

## 7. Next experiment

EXP-0004 expands the ablation to include:

- 1-minute aggregate flow agreement and final-minute flow agreement.
- 1-minute directional consistency thresholds.
- 15-minute multi-period trend alignment, not just the latest candle's return.
- 1-hour multi-period trend alignment, not just the latest candle's return.
- Combined 1-minute flow with 15-minute and 1-hour trend conditions.

EXP-0004 is explicitly exploratory because it was designed after inspecting EXP-0003. It carries additional multiple-testing risk. If any combination looks promising, the next step is not to declare a strategy: replay complete entries and exits using realistic intrabar paths, spread, fees, slippage, funding, stop/target ordering, maximum favourable/adverse excursion and drawdown. A later, genuinely unseen data period is required before claiming robustness.

## 8. Learning to read the chart manually

When looking at BTC yourself:

1. Start with the latest **completed 1-hour candle**. Describe whether the wider market is trending, ranging or changing direction.
2. Move to the latest **completed 15-minute candle**. Identify the nearer structure and whether price is approaching a meaningful swing area.
3. Use the **5-minute chart** to identify the actual setup. Decide what would prove the idea wrong before considering an entry.
4. Inspect the five **1-minute candles** inside the completed 5-minute candle. Did the move build steadily, happen in one burst, or reverse at the end? Did aggressive flow create actual price progress?
5. If the timeframes disagree, write down the disagreement. Do not force them into a single bullish or bearish vote.
6. Never use the final shape of a still-forming 15-minute or 1-hour candle as if it were already known.

This approach is useful for discretionary trading as well as future automation. It teaches you to separate the broader market environment, the actual setup, the internal path of the move and the quality of execution.
