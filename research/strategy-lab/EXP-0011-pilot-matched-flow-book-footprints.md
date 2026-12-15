# EXP-0011 pilot: matched taker flow and 5,000-level book footprints

Status: preliminary pilot only; do not promote any signal.
Source summary workflow: 49505470941 (success), artifact 16860849398.
Underlying extraction: selected two UTC dates only (2026-10-07 and 2026-10-22), 7 of 40 frozen Candidate A entries. A broader 21-date extraction run is separate and must finish before a full event study is claimed.

## Data and matching checks

- October trade archive scanned: 72,065,031 rows; no out-of-order trade timestamps.
- Rows inside the seven event windows: 168,276; aggregated keys: 51,793.
- Normal taker volume in windows: 557,685.71 contracts.
- RPI volume: 5,535.73 contracts (kept separate).
- Normal taker volume with a corresponding visible-book update at the same event/second/price/side: 413,975.79 contracts, or 74.23%.
- This 74.23% is matching coverage under the defined same-second key, not proof that 74.23% of all executions were fully reconciled to individual book events.
- Book reconstruction: 86,400 records per selected day; 96 snapshots and 86,304 updates per day; zero out-of-order timestamps.
- Matched book/trade table: 1,659,527 event/second/price/side rows.
- Summary: 35 rows (7 events x 5 windows).

## Preliminary observations

The 7 entries comprised 2 development events and 5 events from the later period that had already been inspected in earlier experiments. Their frozen 60-minute net outcomes were:
- Development: -16.03 bps and +7.60 bps.
- Later inspected period: -50.24, -27.37, +26.01, -8.72 and +21.12 bps.

Pre-entry flow was not a stable one-direction predictor in this tiny sample. For example, 10-second pre-entry normal flow imbalance was:
- Development loss: -0.979; development winner: +0.129.
- Later losses: +0.590, +0.647 and -0.737.
- Later winners: +0.606 and -0.331.

This immediately warns against treating a positive or negative short-window aggressor-flow reading as a standalone trigger.

In the pre-60-second window, mean midpoint move across the two development events was -1.44 bps; across the five later inspected events it was +3.14 bps. The 5-minute pre-entry window and 60-second post-entry window also varied materially across individual events. These aggregates are descriptive only and mix different market conditions and trade directions.

Touched-level net-add-to-trade ratios sometimes appear very large (including >100x in a few low-volume 10-second windows). These ratios are unstable when matched trade volume is small and should not be interpreted as direct replenishment strength. They are sensitive to same-second aggregation and the distance-band denominator.

## Critical interpretation limitations

1. One-second book updates and public trades are aligned by second, not by sub-second sequence. We cannot tell whether an order was added before or after a trade within that second.
2. The residual `displayed book delta + matched normal taker quantity` is a net non-trade-change proxy. It is not exact cancellation, queue replenishment, iceberg activity, or participant identity.
3. Price-level updates may reflect several order events within the second. Aggregating deltas to event/second/price/side avoids duplicating the same aggregated trade quantity across multiple book-update rows, but does not restore queue order.
4. RPI trades are reported separately because they should not be assumed to consume the standard visible L2 book.
5. Only 7/40 frozen Candidate A events were covered in this pilot. October 21–31 was already inspected and is not an untouched holdout.
6. Winner/loser comparisons with n=1 or n=2 per cell are not statistically meaningful.

## Interim conclusion

The pilot validates that trade and deep-book data can be joined for targeted events with useful coverage, but it does not establish an absorption, replenishment, withdrawal, or liquidation-related trading edge. The observed event footprints are heterogeneous. No indicator or rule is promoted.

## Next validation

- Complete the current 21-date extraction for all eligible frozen Candidate A events.
- Confirm event coverage against the full 40-row frozen ledger and document exclusions.
- Re-run winner/loser diagnostics with long/short separated and sample counts visible.
- Add matched non-event controls and compare event windows with equivalent times lacking the hypothesized footprint.
- Test alternative time aggregation and price matching tolerances; quantify how conclusions change.
- Only then test incremental predictive value over the existing 5m/1m price-flow baseline, with realistic execution costs.
