# EXP-0039B — Paired dynamic exit comparison with a common entry cohort

## Why this correction is required

The first EXP-0039 replay updated the one-position-at-a-time lockout using each policy's actual exit timestamp. Therefore an early exit could admit a later event that the target-only policy would still have blocked, and the policy samples differed. That makes pooled policy comparisons partly confounded by policy-dependent entry selection. EXP-0039 remains a valid descriptive replay of each policy's own sequence, but it is not a clean paired exit ablation.

## Frozen design

- Keep the same EXP-0035 failed-down 1h/4h VAH and failed-up 1h/4h VAL event family.
- Keep immediate and next-completed-5m confirmation; long and short; event-range structural stop; nearest causal opposing profile target.
- Keep all three exits unchanged: target/structural stop; +1R activated 0.5R trail; completed-5m opposing-flow/weak-progress invalidation after +0.5R favourable excursion.
- **Common entry cohort rule:** after each accepted entry, impose a fixed 180-minute cooldown measured from entry, regardless of when a particular exit policy closes the position. This is deliberately conservative but guarantees that all exit policies see identical accepted event timestamps within each direction/timing configuration.
- All policies replay the exact same event/side/timing entry rows. The script asserts equality of the cohort sets and writes `common_entry_cohort.csv`; it fails rather than report if the sets differ.
- Exact observed 1s topbook quote-side crossing; full 180m path; maximum 2s quote gap; same 0/1/2bps per-side fee and 0/1/2bps extra round-trip slippage grid.
- Preserve UTC split: Oct1–20 development; Oct21–31 previously inspected, not pristine holdout.

## Decision rule

This is a methodology correction, not a new hypothesis or parameter search. Compare exits only on identical entries. No policy is promoted unless net expectancy and profit factor clear costs, risk/tail behaviour is acceptable, and results replicate on genuinely unseen dates. EXP-0035's entry family remains rejected unless a separate entry test overturns that finding.

## Limitations

Same as EXP-0039: 1s topbook is not guaranteed fills; no queue priority, latency, partial fills, market impact, account-specific fees or exact funding cashflows. Flow remains a public aggregate proxy, not participant identity or proof of absorption. Oct21–31 has already been inspected.
