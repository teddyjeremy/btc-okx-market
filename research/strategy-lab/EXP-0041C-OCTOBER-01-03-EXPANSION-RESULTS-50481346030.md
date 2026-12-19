# EXP-0041C — October 1–3 FIFO temporal-order expansion results

Date: 2026-12-19  
Workflow: [50481346030](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50481346030)  
Artifact: [17312419541](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50481346030/artifacts/17312419541)  
Artifact size: 1,048,320,176 bytes  
Artifact ZIP SHA-256: `b888a276a18228580f7f5bb3d910e26918e6ae7a1928e1f5f5a1d890e9a7963c`

## Execution and QA

The corrected workflow ran the requested UTC dates exactly: 2026-10-01, 2026-10-02 and 2026-10-03. Compilation, synthetic FIFO/no-reuse regression checks, source replay, exact-decimal summary generation and artifact upload all completed successfully. Each date produced 86,400 event-state rows. Each reported zero sequence-gap/duplicate counts, zero timestamp-out-of-order counts and zero event-vs-legacy midpoint mismatches.

Source-0 trades only; source-1 RPI remains excluded. Values below are native quantity units and percentages of gross displayed-book reductions.

| UTC date | Book updates | Source-0 trades | Gross reductions | Same-second overlap | Exact-ms overlap | Strict trade-before-book | Book-before-trade | Same-ms ambiguous | Unmatched reduction |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Oct 1 | 33,214,459 | 2,749,760 | 1,461,867,118.31 | 0.058012% | 0.000065% | 0.001095% | 0.056854% | 0.000063% | 99.941988% |
| Oct 2 | 37,801,794 | 3,809,762 | 1,466,150,092.93 | 0.074662% | 0.000093% | 0.001710% | 0.072862% | 0.000089% | 99.925338% |
| Oct 3 | 13,147,155 | 603,683 | 853,023,084.30 | 0.026616% | 0.000051% | 0.001231% | 0.025334% | 0.000051% | 99.973384% |

## Interpretation

- Strictly earlier source-0 trade allocation is only 0.0011–0.0017% of gross reductions on these dates under the frozen same-second / exact-price / side FIFO convention.
- Same-second overlap is materially larger than strict trade-before-book overlap and must not be called same-event execution.
- The unmatched reduction residual remains about 99.93–99.97%. It is **not** a cancellation estimate. The matching convention cannot distinguish cancellations, amendments, feed aggregation/timing effects, unobserved events or other causes.
- The results are consistent with the three calibration dates (Oct 7, 15, 27): strict trade-before-book matching remains tiny. This is a measurement result, not evidence that displayed liquidity was cancelled or that a particular participant withdrew it.
- No institution, market maker, order owner, hidden liquidity, stop placement, intent or causal order identity can be inferred.
- No directional or executable strategy edge is promoted.

## Decision and next gate

Batch 1 is complete and passes its engineering/QA gate. Preserve Oct 1–3 as new coverage and keep Oct 7/15/27 as calibration dates; do not double-count either set in a pooled estimate. Continue with the next bounded batch, October 4–6, using the same frozen pipeline. Before making month-wide claims, reconcile all date outputs, coverage and missingness, add the planned hour-of-day reduction panel, and report event-time distance bands. October remains discovery-only; November remains sealed.
