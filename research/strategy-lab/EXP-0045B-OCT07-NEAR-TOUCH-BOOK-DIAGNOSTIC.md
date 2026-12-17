# EXP-0045B — October 7 near-touch book-change diagnostic

**Status:** Complete — exploratory one-day diagnostic only. No executable fills or strategy edge.  
**Date:** 2026-10-07 UTC.  
**Events:** 18 high-rejection shorts and 24 low-rejection longs, all distinct signal-close seconds.  
**Inputs:** EXP-0043 opportunity catalogue; EXP-0041C October 7 event-state and live-update delta artifacts.

## 1. Data and method

The October 7 L2 replay contains 86,400 event-state rows (96 snapshots and 86,304 updates), 86,400 valid one-second bid/ask/midpoint states, no timestamp-order violations, and 30,035,438 live-update price-level delta rows. Snapshot-reset deltas are excluded from this diagnostic.

For each of the 42 frozen rejection events, live update rows within 60 seconds before and 60 seconds after the signal-close second were assigned to the nearest event. Candidate windows do not overlap: 42 unique signal seconds. Each update's price was compared with that update second's reconstructed midpoint and grouped into absolute distance bands (0–1, 1–2, 2–5, 5–10, >10 bps). Quantities remain native exchange units; they are not converted to BTC/notional.

This measures gross displayed additions and reductions in the public book. It does not identify the reason for a reduction. A reduction can reflect execution, cancellation, repricing, aggregation or other feed mechanics. It is not a cancellation-rate estimate and does not prove replenishment/iceberg behaviour.

## 2. Quote alignment correction

The exact join of the EXP-0043 `signal_close_mid` to the final valid EXP-0041C midpoint at the identical `signal_close_sec` matches exactly for all 42 October 7 events: absolute midpoint difference is zero for every event. All 42 have valid bid/ask states.

The earlier EXP-0045A note incorrectly reported 1.3–1.7 bps upper-tail midpoint discrepancies. Those figures came from an invalid alignment calculation and are withdrawn. The corrected signal-time spread medians are 0.011977 bps for high-rejection shorts and 0.011954 bps for low-rejection longs. Across all 86,400 seconds of Oct7, median spread is 0.011962 bps, 95th percentile 0.012039 bps, 99th percentile 0.012061 bps; maximum spread is 1.207961 bps. Thus typical spread was tight, but occasional wide-spread seconds existed. These are displayed spreads, not total round-trip costs.

## 3. First-passage results for this date

At 60m, 2R target / 2R stop, the 18 high-rejection shorts produced 10 target-first, 6 stop-first and 2 neither (55.6%, 33.3%, 11.1%). The 24 low-rejection longs produced 9 target-first, 12 stop-first and 3 neither (37.5%, 50.0%, 12.5%). This is a tiny single-day subset and is not independent confirmation of the full-October result.

## 4. Near-touch gross book changes

The following totals combine the 0–1, 1–2 and 2–5 bps bands. “Net displayed change” = gross additions minus gross reductions. The final column divides by the number of events × 60 seconds to make the two event groups more comparable. All quantities are native units.

| Family | Phase | Side | Gross adds | Gross reductions | Net displayed change / event-second |
|---|---|---|---:|---:|---:|
| High-rejection short (18) | Pre 60s | Ask | 1,600,807 | 1,459,525 | +130.82 |
| High-rejection short (18) | Pre 60s | Bid | 1,396,774 | 1,508,863 | -103.79 |
| High-rejection short (18) | Post 60s | Ask | 1,555,528 | 1,567,658 | -11.23 |
| High-rejection short (18) | Post 60s | Bid | 1,586,886 | 1,534,247 | +48.74 |
| Low-rejection long (24) | Pre 60s | Ask | 2,879,862 | 2,908,810 | -20.10 |
| Low-rejection long (24) | Pre 60s | Bid | 2,576,677 | 2,592,691 | -11.12 |
| Low-rejection long (24) | Post 60s | Ask | 3,259,933 | 3,311,577 | -35.86 |
| Low-rejection long (24) | Post 60s | Bid | 2,923,202 | 2,909,932 | +9.22 |

### Preliminary interpretation

The high-rejection short cohort shows a descriptive pre/post change: near-touch ask additions exceeded reductions before the signal, while bid reductions exceeded additions; after the signal, that balance weakened/reversed. The low-rejection long cohort does not show the same pre-event pattern in this sample.

This is a useful hypothesis for the full event study: does near-touch ask-side liquidity build while bids are depleted before failed upside acceptance, and does the pattern distinguish successful rejection from matched controls?

It is **not yet evidence of a tradable mechanism**. We have no matched non-event controls, no depth-normalized replenishment episodes, no exact cross-feed causal trade ordering, and only 42 events on one day. The gross quantities can be dominated by repeated repricing across levels; they do not reveal unique resting order inventory or participant identity.

## 5. Decision and next test

- Keep high-rejection shorts as the primary candidate for follow-up, not a promoted strategy.
- Build the same event-time book-change features across October, with controls matched on time-of-day, volatility, spread, depth and flow.
- Measure price-level-specific replenishment after verified trade-related depletion, while keeping same-millisecond ambiguity separate.
- Require executable bid/ask/depth replay, partial fills, latency and fee/slippage/funding sensitivity before judging expectancy.
- Purge overlapping windows and use date-cluster inference with multiplicity correction.
- Keep November frozen.

**No strategy promotion.**
\n\n## Independent extraction reconciliation\n\nThe corrected EXP-0045C extraction (workflow 50119274786, artifact 17146119991) independently reproduced the event manifest and all eight gross near-touch group totals in this report to rounding. It verified 42/42 exact timestamp/family/direction matches to EXP-0043 (18 high-rejection shorts, 24 low-rejection longs), zero extra/missing timestamps, 5,082 one-second states and 1,954,730 selected-window live-update rows. The first EXP-0045C pilot (50113164868) remains invalid and withdrawn because its fixture was wrong; it does not invalidate this report. See `EXP-0045C-OCT07-CORRECTED-EXTRACTION-RECONCILIATION.md` for source, midpoint, phase and arithmetic details.\n\n**Decision unchanged:** this is a one-day descriptive hypothesis, not a matched-control result or tradable edge. No cancellation rate, participant intent, replenishment or executable expectancy is established.\n