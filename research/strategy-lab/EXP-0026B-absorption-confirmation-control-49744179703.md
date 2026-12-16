# EXP-0026B — Does confirmation add information beyond the absorption setup?

**Run:** [49744179703](https://github.com/teddyjeremy/btc-okx-market/actions/runs/49744179703)  
**Artifact:** `exp0026b-absorption-confirmation-control-49744179703` (artifact ID `16974195832`)  
**Purpose:** Compare confirmed absorption episodes with otherwise qualifying setups that did not confirm on the next minute.  
**Decision:** The long-side confirmation shows a useful development/later difference in mean outcomes, but uncertainty is wide. Carry the long candidate to one-second execution replay; do not promote it. Reject the short mirror for now.

## 1. Why a control was needed

A high-effort/weak-progress setup may simply describe an unusual but ordinary market state. We need to know whether the next-minute confirmation — price breaking the setup-minute extreme while normal public flow turns in the opposite direction — adds information.

The control group is therefore not random market minutes. It consists of the same high-effort, weak-price-progress, depth-supported setups where the next completed minute did **not** confirm the break with opposite-side normal flow.

Both confirmed and unconfirmed setups are measured from the same next-minute close. The same spread approximation and additional 2bps round-trip stress are applied.

## 2. Stricter episode deduplication

This comparison deduplicates same-direction setup episodes **before** assigning them to confirmed or unconfirmed cohorts. If a later trigger occurs within five minutes of an earlier setup, it is treated as the same episode and not counted again, even if the later minute confirms. This is stricter than deduplicating confirmed triggers alone.

| Direction | Cohort | Development episodes | Later diagnostic episodes |
|---|---|---:|---:|
| Long | Confirmed sell-absorption | 60 | 27 |
| Long | Setup without confirmation | 178 | 84 |
| Short | Confirmed buy-absorption | 75 | 39 |
| Short | Setup without confirmation | 155 | 90 |

The development segment contains 20 active dates for the long cohorts; the later segment has 10–11 active dates depending on cohort. The later segment is previously inspected, not untouched validation.

## 3. Long-side results: confirmation is more informative, but not yet conclusive

| Horizon | Cohort | Development mean / median / win rate | Later mean / median / win rate |
|---|---|---|---|
| 30m | Confirmed | +5.02 / -0.34bps / 48.3% | +7.87 / +7.41bps / 74.1% |
| 30m | Unconfirmed setup | -0.70 / -3.80bps / 42.1% | -0.82 / -1.73bps / 45.2% |
| 60m | Confirmed | +6.62 / -1.92bps / 48.3% | +10.63 / +8.68bps / 66.7% |
| 60m | Unconfirmed setup | +0.24 / -3.16bps / 46.1% | +5.55 / -3.87bps / 44.0% |

The confirmed long cohort has a higher mean and better median than the unconfirmed setup control at both 30m and 60m in both segments. But development win rate remains below 50%, and the 60m 10th percentile is -44.53bps in development. This is a positive-skew event candidate, not a low-risk trade yet.

## 4. Paired day-level stability check

For each UTC date with both confirmed and unconfirmed long setups, we calculated the daily mean difference (confirmed minus unconfirmed) and resampled those daily differences with replacement 10,000 times.

| Horizon | Segment | Paired dates | Mean daily difference | 95% bootstrap interval | Dates with positive difference |
|---|---|---:|---:|---:|---:|
| 30m | Development | 20 | +0.61bps | [-9.67, +10.13] | 14 / 20 |
| 30m | Later diagnostic | 10 | +9.12bps | [+1.21, +15.18] | 8 / 10 |
| 60m | Development | 20 | +3.94bps | [-17.28, +25.01] | 12 / 20 |
| 60m | Later diagnostic | 10 | +11.15bps | [+0.13, +25.01] | 8 / 10 |

The development intervals include zero and are wide. The later interval is positive, but it is based on only ten previously inspected dates and cannot be treated as out-of-sample validation. The event outcomes also overlap in time, so the day bootstrap is a stability diagnostic rather than an event-level independent-trade confidence interval.

## 5. Short-side results: do not carry forward

The short-side confirmed buy-absorption cohort had negative mean net outcomes at 30m and 60m in both segments:
- 60m development: -3.67bps mean, -2.85bps median.
- 60m later diagnostic: -4.40bps mean, +1.05bps median.

The short-side paired daily differences versus unconfirmed setups are not consistently positive and their bootstrap intervals include zero. Do not carry this mirror forward based on this dataset.

## 6. What the confirmation is telling us

The setup alone identifies a location where aggressive selling is unusually large relative to the price decline and displayed bid depth has not fallen. But the setup can remain unresolved: it may be a pause before sellers resume, not a completed absorption event.

The next-minute confirmation asks for evidence that the other side has begun to win:
- price closes through the setup-minute high;
- normal public flow turns net positive;
- the move is observed after the selling effort, not inferred from the setup candle alone.

The confirmed long cohort outperforms the unconfirmed setup control on average. That supports investigating the transition from seller pressure to buyer initiative. It does not prove that a particular institution absorbed the selling.

## 7. Decision and next experiment

**Carry the confirmed long-side sell-absorption event to a one-second execution replay.** Keep the unconfirmed setup cohort as a matched control. Do not carry the short mirror forward.

The replay must:
1. Deduplicate setup episodes before confirmation classification, as done here.
2. Enter at the first one-second ask after the confirmation minute closes.
3. Define structural invalidation below the five-minute setup low with a volatility buffer known at entry.
4. Compare the entry-time 1h POC and 1h VAH as profit references.
5. Test a causal trailing stop only after favourable movement, while retaining the structural stop.
6. Replay confirmed and unconfirmed cohorts separately, one position at a time, with observed spread, +2bps round-trip stress, 0/1/2bps-per-side fee sensitivity and full path-gap reporting.
7. Treat 180 minutes only as a hard safety cap, not as the exit rule.

If the confirmed cohort does not retain a positive difference after executable bid/ask path replay and cost stress, reject it. New dates are required before any strategy validation.

**No setup promoted.**
