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
| High-rejection short | 18 | 18/18 (100%) | 0.011977 bps | 0.012012 bps | 0.000 bps | 0.000 bps | 0.000 bps |
| Low-rejection long | 24 | 24/24 (100%) | 0.011954 bps | 0.012050 bps | 0.000 bps | 0.000 bps | 0.000 bps |

## Interpretation — corrected

The exact join uses the same `signal_close_sec` in the EXP-0043 opportunity catalogue and the final valid EXP-0041C event-state midpoint for that second. All 42 October 7 events match exactly: the absolute midpoint difference is zero for every event. The earlier 1.3–1.7 bps upper-tail discrepancy figures were produced by an invalid alignment calculation and are withdrawn.

The signal-time spread medians are approximately 0.012 bps. Across all 86,400 seconds of October 7, median spread is 0.011962 bps, 95th percentile 0.012039 bps, 99th percentile 0.012061 bps, and maximum 1.207961 bps. Typical displayed spread was tight, but occasional wide-spread seconds existed. Spread alone is not total execution cost: fees, latency, market impact, depth and slippage remain unmeasured.

The 18/24 sample sizes are one day only and do not provide a representative full-month estimate. See the follow-up `EXP-0045B-OCT07-NEAR-TOUCH-BOOK-DIAGNOSTIC.md` for the event-time book-change study.

## What this does not show

- No cancellation rate: a displayed reduction is not automatically a cancellation.
- No replenishment/iceberg inference.
- No proof of market-maker or institutional intent.
- No entry/exit fill or net expectancy.
- No full-month coverage or generalizable spread estimate.
- No strategy promotion.

## Next step

Extend the quote-state comparison across all October dates and resolve any timestamp/source discrepancies before replaying candidate entries. Then add depth-aware bid/ask fills, fee/slippage stress, funding cashflows and matched controls. Keep November frozen.
\n\n## Audit correction — event-family counts\n\nThe frozen fixture and corrected EXP-0045C extraction establish 24 high-rejection shorts and 18 low-rejection longs (not 18/24 as stated in the original table and text above). All 42 same-second quote joins remain valid; this correction changes only the family labels/count allocation, not the all-event exact-midpoint-match result. See `EXP-0045C-OCT07-TARGETED-WINDOW-EXTRACTION-QA.md`.\n