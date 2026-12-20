# EXP-0041C — October 11–13 FIFO temporal-order expansion results

Date: 2026-12-20  
Workflow: [50595430408](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50595430408)  
Artifact: [17356744192](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50595430408/artifacts/17356744192)  
Artifact size: 1,018,876,964 bytes (85 files)  
Artifact SHA-256: `cae358f7719b17ed9d94165fbb8f269214d0e158114ee04af2e8207e351e5601`

## Execution and QA

The workflow processed exactly 2026-10-11, 2026-10-12 and 2026-10-13. Compilation, synthetic FIFO/no-reuse regressions, all three source replays, exact-decimal summary generation and artifact upload passed. Each date produced 86,400 event-state rows; sequence-gap/duplicate count, timestamp-out-of-order count and event-vs-legacy midpoint mismatch count were all zero.

Source-0 trades only; source-1 RPI remains excluded. Quantities are native OKX units. Percentages below are shares of gross displayed-book reductions.

| UTC date | Book updates | Source-0 trade rows | Same-second overlap | Exact-ms overlap | Strict trade-before-book | Book-before-trade | Same-ms ambiguous | Unmatched reduction |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Oct 11 | 16,802,284 | 921,130 | 0.038384% | 0.000180% | 0.000807% | 0.037432% | 0.000145% | 99.961616% |
| Oct 12 | 30,207,489 | 2,343,998 | 0.060899% | 0.000121% | 0.000778% | 0.060001% | 0.000121% | 99.939101% |
| Oct 13 | 33,158,779 | 2,636,659 | 0.059684% | 0.000092% | 0.001302% | 0.058293% | 0.000090% | 99.940316% |

## Interpretation

- Strictly earlier source-0 trade allocation is only 0.00078–0.00130% of gross reductions under the frozen same-second / exact-price / side FIFO convention.
- Same-second overlap is much larger, but is not execution matching. Book-before-trade dominates the allocated overlap.
- Unmatched reduction residual is 99.939–99.962%. It is not a cancellation estimate; public feeds and this allocation convention cannot distinguish cancellations, amendments, aggregation/timing effects, unobserved events or other causes.
- This is measurement/source-timing evidence only, not proof of causal matching, participant identity, hidden liquidity, stop placement, intent or a trading edge.

## Decision and next gate

Batch October 11–13 passes engineering and source-QA gates. October 15 is already covered by the original calibration pilot and must not be counted twice. The next three-date batch is October 14, 16 and 17 UTC. Keep the method, matching logic and interpretation frozen. November remains sealed.
