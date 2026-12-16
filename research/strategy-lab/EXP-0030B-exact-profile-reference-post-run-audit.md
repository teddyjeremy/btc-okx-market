# EXP-0030B exact profile-reference post-run audit

**Parent run:** 49775480668  
**Purpose:** post-run decomposition of the pooled volume-profile-touch result by exact normal-source profile reference.  
**Status:** exploratory secondary analysis; not preregistered and not an independent test.

## 1. Why the pooled result needed decomposition

EXP-0030B grouped all 1h, 4h and 24h profile references together. That can hide opposite behaviour at different levels. This audit re-aggregated matched-control differences by exact reference, event type, direction and timestamp. It averaged the up-to-three controls within each event episode and then bootstrapped daily means.

The result remains exploratory because this exact-reference breakdown was performed after the pooled result was visible. Many reference/direction/horizon combinations were examined; intervals below are not multiple-testing adjusted.

## 2. The clearest directional asymmetry

The table shows selected normal-source value-area references. Values are event directional net return minus the average matched-control directional net return, in basis points. These are relative fixed-horizon diagnostics, not actual strategy P&L.

| Exact reference and event direction | Episodes | 15m mean (95% CI) | 30m mean (95% CI) | 60m mean (95% CI) | 180m mean (95% CI) |
|---|---:|---:|---:|---:|---:|
| 1h VAL touch, long | 794 | +8.63 [6.27,11.26] | +9.13 [6.91,11.79] | +7.69 [5.51,10.31] | +9.00 [7.45,11.29] |
| 1h VAL touch, short | 410 | -10.83 [-14.47,-8.02] | -12.47 [-14.86,-8.97] | -12.39 [-15.69,-9.81] | -11.76 [-18.02,-10.19] |
| 1h VAH touch, short | 876 | +7.39 [5.68,9.37] | +6.99 [5.42,8.87] | +8.36 [5.99,11.65] | +8.31 [6.41,10.90] |
| 1h VAH touch, long | 385 | -10.15 [-12.53,-6.77] | -11.70 [-13.91,-9.15] | -12.69 [-15.02,-9.94] | -11.11 [-14.48,-8.55] |
| 4h VAL touch, long | 373 | +8.12 [3.72,10.77] | +7.09 [2.19,10.40] | +7.43 [2.36,11.27] | +8.37 [4.00,12.28] |
| 4h VAL touch, short | 279 | -5.99 [-12.60,-2.66] | -11.39 [-16.26,-5.73] | -8.29 [-13.31,-4.81] | -11.66 [-17.82,-4.83] |
| 4h VAH touch, short | 390 | +9.20 [5.32,12.84] | +9.28 [7.24,14.36] | +11.91 [5.94,17.16] | +9.36 [5.90,15.07] |
| 4h VAH touch, long | 271 | -6.16 [-9.79,-2.59] | -6.77 [-11.21,-2.98] | -9.86 [-14.35,-6.72] | -9.17 [-16.67,-7.26] |

The striking feature is not simply that a level was touched. It is the strong difference between touch episodes labelled on opposite sides of the same reference. For example, 1h VAL touches labelled long have positive relative outcomes, while those labelled short have negative relative outcomes. The mirror pattern appears at 1h VAH and 4h VAH/VAL.

A plausible descriptive explanation is that the event direction encodes whether price is holding above or below a completed value boundary. That may be a proxy for directional acceptance/continuation rather than a magical reaction to the line itself. This interpretation needs testing against trend, distance, approach speed, source-separated flow and liquidity conditions.

## 3. Why this is not a trading signal

1. The event direction is part of the event label; it is not a separately validated entry trigger.
2. The comparisons are relative to matched controls. Positive event-minus-control does not guarantee the event trade itself has positive net expectancy.
3. Outcomes use a fixed horizon with spread crossing and an extra 2bps stress, not stop-first/target-first execution.
4. The match does not prove causality and cannot eliminate unobserved differences.
5. The event labels overlap across references and timestamps.
6. The post-run exact-reference breakdown involved many comparisons and no multiplicity correction.
7. October 21–31 was previously inspected; the dataset is not an untouched validation sample.

## 4. Research implication

Do not combine all volume-profile levels into one rule. Keep 1h, 4h and 24h POC/VAH/VAL distinct, and test long/short sides separately. Next test the event's approach path, whether price accepts or rejects the reference, normal-source flow versus RPI, effort/progress, book depth and replenishment, then replay structural stops and dynamic exits.

The preregistered next experiment is [EXP-0030C — Profile-reference decomposition and path-aware replay plan](EXP-0030C-profile-reference-decomposition-and-path-replay-plan.md).

**Decision: research lead only. No promotion and no threshold tuning on October.**
