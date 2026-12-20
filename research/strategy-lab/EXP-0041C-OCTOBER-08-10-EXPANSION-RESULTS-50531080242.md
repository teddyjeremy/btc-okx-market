# EXP-0041C — October 8–10 FIFO temporal-order expansion results

Date: 2026-12-20  
Workflow: [50531080242](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50531080242)  
Artifact: [17332829971](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50531080242/artifacts/17332829971)  
Artifact size: 946,772,930 bytes (85 files)  
Artifact ZIP SHA-256: `aef57d7dc6f5740adbfd337a45477a00431c9f77fd89395d2a769bd5add34731`

## Execution and QA

The corrected workflow processed exactly 2026-10-08, 2026-10-09 and 2026-10-10. Compilation, synthetic FIFO/no-reuse regressions, all three source replays, exact-decimal comparison-table generation and artifact upload passed. Each date produced 86,400 event-state rows; sequence-gap/duplicate count, timestamp-out-of-order count and event-vs-legacy midpoint mismatch count were all zero.

Source-0 trades only; source-1 RPI remains excluded. Quantities are native OKX units. Percentages below are shares of gross displayed-book reductions.

| UTC date | Book updates | Source-0 trades | Same-second overlap | Exact-ms overlap | Strict trade-before-book | Book-before-trade | Same-ms ambiguous | Unmatched reduction |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Oct 8 | 38,784,347 | 3,983,315 | 0.065684% | 0.000135% | 0.001410% | 0.064145% | 0.000130% | 99.934316% |
| Oct 9 | 26,943,242 | 1,966,249 | 0.055992% | 0.000125% | 0.000812% | 0.055075% | 0.000105% | 99.944008% |
| Oct 10 | 13,496,586 | 528,989 | 0.022086% | 0.000052% | 0.000423% | 0.021611% | 0.000051% | 99.977914% |

## Interpretation

- Strictly earlier source-0 trade allocation is only 0.00042–0.00141% of gross reductions under the frozen same-second / exact-price / side FIFO convention.
- Same-second overlap is materially larger and cannot be described as execution matching. Book-before-trade dominates the allocated overlap.
- Unmatched reduction residual is 99.934–99.978%. It is not a cancellation estimate: the public feeds and this allocation convention cannot distinguish cancellations, amendments, aggregation/timing effects, unobserved events or other causes.
- These are measurement/source-timing results, not proof that trades caused book reductions, and not evidence of order owner, market maker, institution, hidden liquidity, stop placement or intent.
- No directional or executable strategy edge is tested or promoted.

## Workflow correction record

Run [50521935508](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50521935508) replayed the same requested dates successfully but failed its summary step because that step retained the previous Oct 4–6 default. It is not an accepted batch result. The summary date default was corrected in commit `71b8c9f0d88d325b96166b820dcb309f352a78f2`; corrected run 50531080242 then passed every step and uploaded the artifact above. The duplicate/failed run is not counted as a separate sample.

## Decision and next gate

Batch Oct 8–10 passes engineering and source-QA gates. Keep its three dates distinct from the Oct 7/15/27 calibration dates and prior Oct 1–6 batches when reporting date coverage. Next frozen batch: October 11–13 UTC, with no method, matching, threshold or interpretation changes. Continue requiring exact date agreement, 86,400 event-state rows per complete UTC day, zero QA errors, a complete artifact and exact-decimal summary. October remains discovery-only; November remains sealed.
