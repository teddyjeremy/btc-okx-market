# EXP-0026A — Full-market aggressive-flow absorption event catalogue

**Run:** [49743653093](https://github.com/teddyjeremy/btc-okx-market/actions/runs/49743653093)  
**Artifact:** `exp0026a-absorption-event-catalogue-49743653093` (artifact ID `16973626301`)  
**Instrument:** OKX BTC-USDT-SWAP, October 2026 UTC.  
**Decision:** A long-side sell-absorption confirmation is worth an execution audit. The short-side mirror is not carried forward. No strategy is promoted.

## 1. Why this experiment was different

The earlier sweep/reclaim experiments began with a candle pattern. This experiment starts with the interaction between aggressive traders and visible liquidity:

- How much normal public sell volume hit the market?
- Did that selling actually push price down?
- Did displayed bid depth persist or increase while the selling occurred?
- Did the book lean toward bids?
- Did buyers then show initiative by pushing through the setup-minute high while normal public trade flow turned positive?

The mirror image tests aggressive buying at resistance and a subsequent seller takeover.

Trade prints were aggregated by minute and exact price from EXP-0023A, preserving source 0 (normal public trades) and source 1 (RPI) separately. Book and midpoint observations came from the one-second 50-level archive. One-minute OHLC values in this experiment are derived from sampled one-second midpoints, not official OKX one-minute candles.

All sizes remain in native exchange contract units. No unverified BTC/USD conversion is applied.

## 2. Event definitions

The thresholds were fixed as follows:

**Long-side setup — possible sell absorption**
1. Normal public sell effort over the completed five-minute window is at or above its trailing six-hour 90th percentile.
2. Downward price progress per 1,000 normal sell contracts is at or below its trailing six-hour 25th percentile. High sell effort is therefore producing unusually little downward progress.
3. Average displayed top-10 bid depth over the current five minutes is not lower than the preceding five minutes.
4. Average top-10 book imbalance over the setup window is non-negative.

**Long confirmation**
- On the next completed one-minute bar, midpoint closes above the setup-minute high.
- Normal public trade flow during that confirmation minute is net buying.

**Short-side setup and confirmation**
- Mirror the conditions: high normal buy effort, weak upward price progress, non-decreasing displayed ask depth, non-positive book imbalance, followed by a close below the setup-minute low and net normal selling.

All six-hour quantile thresholds exclude the current minute and require at least 180 prior valid minute observations. RPI is retained as context, not merged into the normal-trade setup trigger.

These are observable event definitions, not claims that a market maker or institution was responsible. Displayed depth can change through additions, cancellations or executions; the data cannot identify private intent.

## 3. Catalogue size

| Direction | Raw setups | Raw next-minute confirmations | Episodes after same-direction five-minute trigger deduplication |
|---|---:|---:|---:|
| Long after sell absorption | 733 | 184 | 129 |
| Short after buy absorption | 730 | 218 | 163 |

These first episode counts deduplicate confirmation triggers. EXP-0026B applies a stricter rule that deduplicates all setup episodes **before** assigning confirmed versus unconfirmed cohorts, to prevent a later confirmation inside the same setup episode from being counted separately.

## 4. Initial forward outcomes

Outcomes below use the confirmation close as the reference point, then measure future one-minute midpoint paths. Net returns include the observed entry/exit spread approximation plus 2bps additional round-trip stress. They are event-study diagnostics, not executed trades.

### Long after sell absorption

| Horizon | Development: n / mean / median / win rate | Later diagnostic: n / mean / median / win rate |
|---|---|---|
| 15m | 86 / -0.23bps / -1.31bps / 44.2% | 43 / +0.09bps / +0.16bps / 51.2% |
| 30m | 86 / +5.60bps / -0.34bps / 47.7% | 43 / +4.78bps / +2.88bps / 60.5% |
| 60m | 86 / +4.95bps / -2.76bps / 45.3% | 43 / +11.93bps / +8.68bps / 65.1% |
| 180m | 86 / -4.95bps / -3.02bps / 48.8% | 43 / +6.77bps / +13.71bps / 60.5% |

The 30m and 60m means are positive in both segments, but development medians are negative and the 10th-percentile 60m outcome is -49.85bps in development and -28.14bps later. Positive means are therefore not evidence of a safe or high win-rate setup. The 180m result changes sign across segments.

### Short after buy absorption

The short mirror is weaker. Its 60m mean was -1.75bps in development and -4.10bps in the later diagnostic segment. Its 180m means were also negative in both. Do not carry the short mirror forward as a strategy candidate from this screen.

## 5. RPI and profile context

RPI flow remains separately visible in the event records. It is not assumed to be displayed book liquidity. The event catalogue also attaches the latest completed 1h/4h profile references available at the confirmation time. This permits later testing of whether an opposing traded-volume node is a plausible objective.

The profile fields do not change the event trigger in this experiment. They are context for the next execution replay, not an additional filter selected after seeing outcomes.

## 6. Interpretation and limitations

The long-side pattern is worth further investigation because it links four observable facts: unusually high aggressive selling, weak downside price progress, visible bid-side support, and a subsequent minute in which buyers take price through the setup high while normal flow turns positive.

But it is not yet a trade:
- The 1m OHLC is derived from sampled one-second midpoint observations.
- Forward horizons overlap; events are not independent executed trades.
- The event screen does not yet determine whether a structural stop is hit before a profit objective.
- The visible bid can be withdrawn or consumed; persistence is not proof of passive absorption.
- RPI is a separate trade source and is not assumed to be displayed-book liquidity.
- There is no dedicated historical liquidation feed or participant identity data.
- October 21–31 has already been inspected and is not a pristine holdout.
- This is one instrument on one venue over one month.

## 7. Decision

Carry only the long-side sell-absorption confirmation to the stricter setup-versus-confirmation control and one-second execution audit. Do not carry the short mirror forward based on these results. Do not promote the long event yet: its adverse tails are large, its development median is negative at 60m, and a non-overlapping executable replay is still required.

See [EXP-0026B control comparison](EXP-0026B-absorption-confirmation-control-49744179703.md) for the stricter comparison against unconfirmed setups.
