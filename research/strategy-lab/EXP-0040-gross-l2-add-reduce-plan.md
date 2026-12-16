# EXP-0040 — October gross displayed limit-liquidity additions and reductions

## Question

When and where does visible BTC-USDT-SWAP limit-order quantity build, reduce, reprice or replenish, and how does price behave afterwards? In particular, do bids/asks add more displayed quantity than they reduce, and does the balance change near the market before price movement?

## Scope and data lock

- October 1–31, 2026 only. November is excluded from discovery and all calculations.
- Primary decision context remains completed 5-minute bars; 1-second book updates are used to reconstruct the event and execution context.
- Source: OKX 5,000-level L2 daily archives, snapshots plus incremental updates.
- Native exchange quantities are preserved. No BTC/USD conversion is assumed.
- October 21–31 has already been inspected in earlier work and is not a pristine holdout.

## Why this is a new experiment

EXP-0027A measured extreme one-second top-10 depth contractions in a joined 50-level/flow panel. It found 18,203 events and no useful directional continuation/reversal edge after spread plus 2bps stress; the very large percentage contractions were often from tiny remaining depth and could include migration/feed-state effects. EXP-0040 does not repeat that test. It reconstructs the 5,000-level archive's per-price absolute quantity updates and measures gross quantity additions and reductions separately, across distance bands.

## Definitions

For every touched price level, compare the previous displayed quantity (q_{t-1}) with the absolute updated quantity (q_t):

- displayed quantity added: (max(q_t-q_{t-1},0))
- displayed quantity reduced: (max(q_{t-1}-q_t,0))

These are quantity changes, not counts of individual orders. A reduction is not automatically a cancellation; execution, cancellation, amendment and other causes cannot be fully separated from aggregated L2 alone. A quantity increase may be a new order or a size increase at an existing price.

Measure bid and ask changes independently within 1, 2, 5, 10, 25 and 50 bps of the pre-update midpoint. Aggregate gross additions, gross reductions and touched-level counts into exchange-time second buckets. Retain midpoint and spread from the last update in each bucket.

## Primary test

- Primary event families: top-10-bps bid additions, bid reductions, ask additions and ask reductions.
- Threshold: past-only rolling one-hour 99th percentile of positive per-second changed quantity.
- De-duplicate same-family events within 60 seconds.
- Entry reference: next exact second's reconstructed book midpoint.
- Forward horizons: 5, 15, 30, 60 and 300 seconds.
- Record gross signed midpoint response, observed spread-crossing estimate, and a further +2 bps round-trip stress.
- Missing exact second outcomes are omitted, never interpolated.

## Required next-stage tests before any edge claim

1. Match each event to non-event controls from the same UTC date and 30-minute bucket, matched on pre-event volatility, spread, prior return and baseline depth.
2. Test event families separately by distance band, side and volatility regime; use BH/FDR correction across the declared family.
3. Distinguish price-level migration from net liquidity removal by tracking quantity that disappears at one price and reappears at nearby prices.
4. Match reductions to contemporaneous same-price aggressive trades where timestamp/price/quantity resolution permits. Residual reductions remain ambiguous, not cancellations.
5. Test replenishment after executed flow and whether price progress remains low.
6. Combine with CVD/trade flow and OI/positioning only using strict as-of joins. Hourly OI/ratios begin Oct13 15:00–17:00 UTC depending series; do not impute earlier observations or infer intraminute positioning.
7. Convert only stable, predeclared event families into quote-side trade replay with structural invalidation, dynamic stop/target and fee/slippage/funding stresses.

## Interpretation and decision rules

- More displayed quantity added than reduced means only that measured displayed quantity grew in the chosen band; it does not prove net trader demand or new independent orders.
- More reductions than additions may mean execution, cancellation, repricing or migration.
- A directional response is not an edge until it beats matched controls, survives date-cluster uncertainty and multiplicity correction, and remains positive after realistic execution costs.
- No participant identity, spoofing, iceberg activity or institutional intent is inferred from L2 aggregates.
- No strategy promotion is authorised by this event study alone.

## Existing evidence to retain

- EXP-0010 showed 5,000-level depth is materially larger than the first 50 levels and that imbalance relationships can change with depth definition; static depth is not a standalone signal.
- EXP-0011 found no stable absorption winner/loser signature in a small frozen event sample.
- EXP-0027A found extreme top-10 depth contraction had negative mean 60-second response after spread plus 2bps stress in both previously examined segments; do not reuse its contraction threshold as a trading rule.
- EXP-0032B found no aggressor-effort/progress/depth comparison survived BH FDR 5%.
- EXP-0038 positioning × flow × structure interactions were unstable across the chronological split.
- EXP-0039B found no dynamic exit policy rescued the rejected entry family.

## Current status

This plan and the October-only pipeline are registered before results. The pipeline must complete and its artifact must be audited before reporting any measured additions/reductions or claiming an edge.
