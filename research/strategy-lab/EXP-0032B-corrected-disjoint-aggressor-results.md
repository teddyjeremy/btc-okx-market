# EXP-0032B — corrected disjoint aggressor/progress/depth results

**Final corrected run:** [49827955953](https://github.com/teddyjeremy/btc-okx-market/actions/runs/49827955953), successful.  
**Artifact:** 17014770672.

## Audit trail and correction

The first EXP-0032B run (49827620757) correctly separated the flow bands and excluded all event timestamps from control pools, but a code error assigned the q50 threshold as both the lower and upper bound for the q25–q50 progress band. That made all eight middle-progress groups empty. Those first-run results are superseded.

The correction set the lower bound to q25 and upper bound to q50, then reran the entire study. The final run passed the key invariants:
- 8,800 panel rows.
- 409 event timestamps and 409 event identities; no event timestamp appears in more than one event group.
- 16 mutually exclusive groups.
- 2,504 matched event/control outcome rows.
- Controls exclude every event timestamp, not merely the current event label.
- 30-minute non-overlap is global across all groups. 180-minute non-overlap is also global.
- Inferential bootstrap intervals and p-values are withheld unless at least eight active UTC dates are represented.

## Corrected coverage

The 409 event timestamps divide into 213 q0–q25 progress events and 196 q25–q50 progress events across the mutually exclusive flow tiers and depth-response groups.

Development (Oct1–20) has 260 events; later October diagnostic (Oct21–31) has 149. OI is missing for most development events because the hourly source begins on Oct13; those events remain in the oi_missing state, not imputed.

## Findings

- No matched comparison survives Benjamini–Hochberg correction at 5%.
- In the development segment, the smallest q-value among comparisons with at least eight active dates is approximately **0.279**.
- In the later diagnostic segment, no matched-summary subgroup reaches the eight-date inference minimum; its maximum active-date count is seven.
- Under global 30m non-overlap, the few eligible development comparisons have q-values no lower than approximately **0.398**.
- Under global 180m non-overlap, no subgroup reaches eight active dates, so no inferential interval or p-value is produced.

Some unadjusted event-minus-control means are positive or negative, including a small development subgroup with buyer aggression, low aggressor-aligned progress and no positive ask-depth change. But the uncertainty and multiplicity results do not support treating any of these as a repeatable edge. No event family is promoted.

## Interpretation

The corrected test does not establish that aggressive flow with little price progress is absorption, nor that opposing depth replenishment identifies a market maker. It does show why simple footprint labels are insufficient: effects vary by aggressor side, progress band, visible depth response and market segment.

The most defensible conclusion is that these variables should be read as a **sequence** around a structural event, not traded as a standalone combination. We need a sweep/failure/acceptance/retest event to establish what the market is attempting; flow and depth then help interpret whether that attempt is succeeding or failing.

## Next step

Proceed with EXP-0033's four composite event families:
1. sweep → reclaim at prior highs/lows or causal profile edges;
2. failed breakout → rejection/acceptance;
3. breakout acceptance → continuation;
4. trend exhaustion → structural reversal.

Each event will combine 5m regime, causal profile location, aggressor effort/progress, opposing-depth response, and hourly OI/positioning only where available. Exact bid/ask replay and dynamic structural exits are mandatory before promotion. October remains discovery/diagnostic only; later untouched dates are required.
