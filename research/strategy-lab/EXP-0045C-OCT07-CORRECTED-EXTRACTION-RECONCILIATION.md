# EXP-0045C — Corrected October 7 extraction and EXP-0045B reconciliation

**Status:** corrected extraction complete; exact event-manifest and source-state reconciliation passed. One-day descriptive hypothesis only; no strategy promotion.  
**Corrected workflow:** [50119274786](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50119274786)  
**Artifact:** 17146119991 (19,395,655 bytes).  
**Input:** the 42-row fixture regenerated directly from the EXP-0043 opportunity catalogue.

## 1. Exact event-manifest reconciliation

The corrected artifact contains 42 unique event seconds. A direct outer join against the EXP-0043 opportunity catalogue, filtered to 2026-10-07 UTC and the two frozen rejection families, gives:

- 42/42 catalogue rows matched on exact entry_sec/event_sec, family and direction.
- 0 catalogue events missing from the extraction.
- 0 extra event timestamps.
- 18 high-rejection shorts and 24 low-rejection longs.
- Minimum gap between event timestamps: 300 seconds; each extraction window spans 121 one-second states, so event windows do not overlap.

The first pilot (workflow 50113164868, artifact 17147180049) remains invalid and withdrawn. Its fixture had only 23/42 exact timestamp/family/direction matches. The corrected run is a new extraction from the correct manifest, not a retroactive validation of the first artifact.

## 2. Raw L2 and window extraction QA

| Check | Corrected result |
|---|---:|
| Raw source-day L2 messages replayed | 86,400 |
| Snapshot resets | 96 |
| Live updates in source day | 86,304 |
| Out-of-order raw timestamps | 0 |
| Selected events | 42 |
| Window state rows | 5,082 (=42 × 121) |
| Selected-window live update rows | 1,954,730 |
| Window-start depth-band rows | 336 |
| Individual baseline price levels within 10 bps | 52,064 |
| Invalid midpoint window messages | 0 |
| Baseline state age | 1,000 ms for all 42 windows |
| Quote-state age | 1,000 ms for all 5,082 states |

The artifact metadata confirms the source archive is the October 7 5000-level L2 archive and that snapshot resets are kept separate from live update rows. Selected-window updates are repeated per sample only if windows overlap; the 42 windows are disjoint here.

## 3. Signal-time quote alignment

At the event second, the final extracted one-second midpoint was joined to the original EXP-0043 signal_close_mid:

- 42/42 event midpoints match exactly (maximum absolute difference 0.000 bps).
- High-rejection short median spread: 0.011977 bps; 95th percentile 0.012012 bps.
- Low-rejection long median spread: 0.011954 bps; 95th percentile 0.012050 bps.
- Across all event states, spread median 0.011962 bps and 95th percentile 0.012041 bps.

These are observed displayed spreads only. They are not round-trip costs or proof of fills at midpoint.

## 4. Independent reproduction of EXP-0045B gross near-touch changes

For each update, its price was compared with the reconstructed midpoint for that same sample and second; updates within 0–5 bps were grouped by side. Pre-event is the 60 seconds strictly before the event second; post-event is the 60 seconds strictly after it. The event second itself is excluded from both phases. This exactly reproduces the EXP-0045B calculation convention.

| Family | Phase | Side | Gross adds | Gross reductions | Net / event-second |
|---|---|---|---:|---:|---:|
| High-rejection short (18) | Pre | Ask | 1,600,807 | 1,459,525 | +130.82 |
| High-rejection short (18) | Pre | Bid | 1,396,774 | 1,508,863 | -103.79 |
| High-rejection short (18) | Post | Ask | 1,555,528 | 1,567,658 | -11.23 |
| High-rejection short (18) | Post | Bid | 1,586,886 | 1,534,247 | +48.74 |
| Low-rejection long (24) | Pre | Ask | 2,879,862 | 2,908,810 | -20.10 |
| Low-rejection long (24) | Pre | Bid | 2,576,677 | 2,592,691 | -11.12 |
| Low-rejection long (24) | Post | Ask | 3,259,933 | 3,311,577 | -35.86 |
| Low-rejection long (24) | Post | Bid | 2,923,202 | 2,909,932 | +9.22 |

The independently extracted sums reproduce the prior EXP-0045B table to rounding. The earlier discrepancy was caused by the invalid first pilot's event fixture and by using a different midpoint/phase convention during the initial reconciliation attempt; it is not a reason to quarantine the original EXP-0045B figures.

### What this suggests — and what it does not

In this one-day sample, high-rejection shorts had a distinct pre-event descriptive pattern: near-touch ask-side displayed quantity changes were net positive while bid-side changes were net negative. The same pattern was not present in the low-rejection long comparator. After the event, the high-rejection group's net displayed-change balance weakened/reversed.

This is consistent with a hypothesis that visible ask liquidity was being added/repositioned while bid liquidity was being reduced/repositioned ahead of failed upside acceptance. It does **not** establish that participants intentionally built a sell wall, that bids were cancelled rather than executed/repriced, or that any identifiable institution or market maker caused the move.

## 5. Baseline depth and normalization

Mean baseline displayed depth within 0–5 bps at the start of each pre-event window (native units):

| Family | Ask | Bid |
|---|---:|---:|
| High-rejection short | 13,580.54 | 12,210.67 |
| Low-rejection long | 13,859.91 | 11,397.11 |

Gross add/reduce turnover is large relative to this starting depth, which is a warning that the sums reflect repeated price-level churn, not a count of unique orders or a static inventory change. The band is also defined relative to each second's midpoint; price movement can move a level into or out of the band.

## 6. Depth-normalised churn diagnostic

For each event and side, gross additions/reductions in the 0–5 bps band were divided by that sample's starting 0–5 bps displayed depth and by 60 seconds, then averaged across events. These are **gross book-change turnover rates**, not order arrival/cancellation rates.

| Family | Phase | Side | Gross adds / baseline depth / sec | Gross reductions / baseline depth / sec | Net / baseline depth / sec |
|---|---|---|---:|---:|---:|
| High-rejection short | Pre | Ask | 10.75% | 9.82% | +0.93% |
| High-rejection short | Pre | Bid | 10.61% | 11.49% | -0.88% |
| High-rejection short | Post | Ask | 10.58% | 10.57% | +0.01% |
| High-rejection short | Post | Bid | 12.29% | 11.94% | +0.35% |
| Low-rejection long | Pre | Ask | 15.45% | 15.57% | -0.12% |
| Low-rejection long | Pre | Bid | 16.35% | 16.29% | +0.06% |
| Low-rejection long | Post | Ask | 17.15% | 17.48% | -0.33% |
| Low-rejection long | Post | Bid | 18.59% | 18.66% | -0.08% |

This adds an important nuance: the book is changing rapidly on both sides. In the high-rejection-short pre-window, the net directional imbalance is much smaller than gross churn (about +0.93% of starting ask depth and -0.88% of starting bid depth per second). It is therefore not accurate to say a large static sell wall simply appears or that the bid book is wholly withdrawn. Repeated additions, reductions and repricing dominate the raw tape. The next matched event/control test must determine whether the *directional balance and persistence* are unusual, not merely whether there is a lot of book activity.

## 7. Decision and next experiment

- The corrected event selection, L2 source replay, quote alignment and EXP-0045B aggregation now reconcile.
- Retain the ask-add/bid-reduce pre-event pattern as a **one-day hypothesis**, not a discovered edge.
- Next, compare the same features with non-event controls selected only from covariates strictly before the signal bar begins (time/session, trailing volatility, prior completed range, prior completed flow, spread and pre-window depth).
- Then extend across all October dates using a one-pass source-0 trade scan; preserve same-millisecond ambiguity separately, purge overlapping outcome windows, cluster inference by date and apply BH-FDR.
- Only after a robust event/control difference exists should we test depth-normalised replenishment and executable dynamic exits.
- October 21–31 is not a pristine holdout. November remains frozen.

**No cancellation rate, replenishment proof, participant identity, institutional intent, executable expectancy or strategy edge is established.**
