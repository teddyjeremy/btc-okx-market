# EXP-0045A — October 7 quote-alignment pilot

**Parent:** EXP-0045 preregistration  
**Status:** COMPLETE — narrow source-alignment diagnostic only; no executable replay or strategy result.  
**Date:** 2026-10-07 UTC only.

## Method

Joined the already-produced EXP-0043 opportunity catalogue to the independently replayed EXP-0041C October 7 event-state ledger by the signal-close UTC second. Kept only the two frozen rejection families. The L2 ledger contains 86,400 event states with valid bid/ask states for every second on this date. For each event, used the final valid event-state bid/ask in the signal-close second and compared its midpoint with the EXP-0043 entry midpoint.

This is a same-second source-alignment check, not a latency-aware fill simulation. It does not walk depth, simulate queue position, model partial fills or fees, or measure forward P&L.

## Results

| Family | Events | Valid same-second L2 quote | Median spread | 95th percentile spread | Median absolute Q3-vs-L2 midpoint difference | 95th percentile absolute difference | Maximum absolute difference |
|---|---:|---:|---:|---:|---:|---:|---:|
| High-rejection short | 18 | 18/18 (100%) | 0.011977 bps | 0.012012 bps | 0.000 bps | 1.431 bps | 1.463 bps |
| Low-rejection long | 24 | 24/24 (100%) | 0.011954 bps | 0.012050 bps | 0.000 bps | 1.293 bps | 1.669 bps |

## Interpretation

1. Same-second L2 quote availability is complete for these 42 October 7 events.
2. The displayed spread is extremely tight in this narrow sample (about 0.012 bps at the median). This is not a round-trip cost estimate: it excludes fees, latency, market impact, depth and slippage.
3. The Q3 entry midpoint and the independently reconstructed L2 midpoint agree exactly at the median, but the upper-tail absolute discrepancy reaches about 1.4–1.7 bps. This is material relative to the narrow structural risk of many rejection candidates. It means the executable replay must use the reconstructed L2 bid/ask state as its execution reference and explicitly audit the source/timestamp alignment; it must not silently assume the Q3 midpoint is the executable book midpoint.
4. The 18/24 sample sizes are only one day and are not representative estimates for October. Several events are close together, so event-level observations are not independent.

## What this does not show

- No cancellation rate: a displayed reduction is not automatically a cancellation.
- No replenishment/iceberg inference.
- No proof of market-maker or institutional intent.
- No entry/exit fill or net expectancy.
- No full-month coverage or generalizable spread estimate.
- No strategy promotion.

## Next step

Extend the quote-state comparison across all October dates and resolve any timestamp/source discrepancies before replaying candidate entries. Then add depth-aware bid/ask fills, fee/slippage stress, funding cashflows and matched controls. Keep November frozen.
