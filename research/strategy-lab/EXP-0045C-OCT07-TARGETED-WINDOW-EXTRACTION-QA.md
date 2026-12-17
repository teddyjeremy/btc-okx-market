# EXP-0045C — October 7 targeted event-window extraction QA

**Status:** extraction completed; source/fixture QA passed; descriptive aggregation is provisional and no edge is promoted.  
**Workflow:** [50113164868](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50113164868) — validation and Oct7 extraction succeeded.  
**Artifact:** 17147180049 (exp0045c-oct07-event-windows-50113164868, 20,535,550 bytes).  
**Date:** 2026-10-07 UTC only.  
**Frozen input:** research/strategy-lab/fixtures/EXP-0045C-OCT07-REJECTION-EVENTS.csv.

## 1. Frozen cohort correction

The committed fixture and extracted artifact contain **24 high-rejection shorts and 18 low-rejection longs**. Earlier EXP-0045A/B notes and the register stated the reverse (18/24). That earlier count assignment is incorrect and is corrected by this audit. The fixture has 42 unique sample IDs and 42 unique event seconds. Minimum event gap is 300 seconds, so the requested 60-second-before / 60-second-after windows do not overlap.

This is a cohort-label correction, not a change to the EXP-0043 full-October event counts. The one-day sample is small and is not representative of October.

## 2. Extraction and source QA

| Check | Result |
|---|---:|
| Raw L2 messages replayed | 86,400 |
| Snapshot resets | 96 |
| Live updates in source day | 86,304 |
| Out-of-order raw timestamps | 0 |
| Selected event windows | 42 |
| Raw event-state rows emitted | 5,082 (=42 × 121) |
| Live price-level update rows emitted | 2,078,718 |
| Window-start depth-band rows | 336 (=42 × 8 side/band rows) |
| Individual baseline price levels within 10 bps | 51,752 |
| Invalid midpoint window messages | 0 |
| Baseline state age | 1,000 ms for all 42 windows |
| Quote-state age | 1,000 ms for all 5,082 states |

The raw day spans 2026-10-07 00:00:00 through 23:59:59 UTC. Snapshot resets initialise the book and are not counted as live additions/reductions. The artifact stores individual baseline price levels, not just aggregate depth bands, so later price-level replay is possible.

## 3. Quote-state cross-check

Across the 5,082 emitted states, the median displayed spread is approximately 0.012 bps and the 95th percentile is approximately 0.012 bps. The 42 signal-time states are present for every event. This agrees with the narrow-spread scale in the earlier Oct7 alignment audit; it does not imply that every entry or exit can be filled at midpoint or that fees/impact are negligible.

## 4. Provisional gross book-change aggregation

Using each update's recorded mid_before, update prices were assigned to dynamic absolute-distance bands around that contemporaneous midpoint. In the 0–5 bps bands, the following are total gross additions minus gross reductions per event over the 60-second phase, in native exchange quantity units:

| Correct fixture family | Phase | Ask net / event / 60s | Bid net / event / 60s |
|---|---|---:|---:|
| High-rejection short (n=24) | Pre | -213.5 | +1,142.3 |
| High-rejection short (n=24) | Post | -75.0 | -589.7 |
| Low-rejection long (n=18) | Pre | -319.1 | +3,082.4 |
| Low-rejection long (n=18) | Post | -3,456.5 | +2,819.8 |

These are exploratory arithmetic summaries only. They are **not** changes in total resting depth, inventory, cancellation rates, or replenishment rates: the bands move with midpoint, updates can represent executions/repricing/cancellations/aggregation, and gross level changes can count repeated churn. Native units are not converted to BTC or notional.

## 5. Material reconciliation issue — EXP-0045B is quarantined pending rerun

The new extractor's cohort counts and dynamic-band gross-change summaries do **not** reproduce the family counts and near-touch totals in the earlier EXP-0045A/B reports. In particular, those reports reversed the 24/18 family counts, and their reported directional pre-event pattern is not reproduced by this independently extracted event-window aggregation. The earlier family-specific order-book figures must therefore not be used as evidence or as a strategy feature until the old and new calculations are reconciled on identical event IDs, timestamps, midpoint convention, price bands, and update inclusion rules.

This audit does not silently replace the earlier EXP-0045B table with the new totals: the metrics are not yet demonstrated to be like-for-like. The next task is an explicit row-level reconciliation against the source-day live-update ledger and a corrected EXP-0045B rerun.

## 6. Limitations and decision

- One day, 42 events, no matched non-event controls.
- No source-0 trade join in this artifact; no exact causal ordering of trades and book changes.
- No verified trade-caused depletion, depth-normalised replenishment episode, cancellation rate, hidden order, participant identity, or institutional intent.
- No executable bid/ask/depth fills, fees, latency, partial fills, slippage, funding, or dynamic exit replay.
- The event windows are disjoint on this date, but future control/event windows must still be purged and inference clustered by date.
- October 21–31 is not a pristine holdout; November remains frozen.

**Decision:** engineering extraction succeeded. The old EXP-0045B directional pattern is not currently reliable because of the cohort-count reversal and unreconciled aggregates. No edge or strategy is promoted. Next: reconcile the Oct7 raw update rows, then build strictly pre-signal matched controls and extend the audited extractor across October.
