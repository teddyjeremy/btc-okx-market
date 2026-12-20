# EXP-0041C — multi-date FIFO temporal-order diagnostic preregistration

**Status:** three-date pilot COMPLETE; bounded full-October expansion approved after pilot QA  
**Discovery window:** October 2026 only  
**Dates:** 2026-10-07 (method bridge), 2026-10-15 and 2026-10-27 (additional date samples)  
**Purpose:** classify displayed-book reductions relative to source-0 aggressive prints without reusing trade quantity. This is a measurement diagnostic, not a strategy test.

## 1. Research question

When the displayed quantity at an exact BTC-USDT-SWAP price level decreases, how much same-price/same-side source-0 trade quantity can be allocated as occurring strictly before the book reduction, strictly after it, or at the same millisecond with ambiguous cross-feed ordering? How do those quantities vary by distance from the contemporaneous event-time midpoint?

This experiment does **not** attempt to identify an order owner, institution, market maker, cancellation, stop order or intent.

## 2. Frozen source scope

- OKX BTC-USDT-SWAP 5000-level L2 daily archives.
- OKX monthly public trades archive, source 0 only; source 1 RPI remains excluded.
- Book snapshot-reset deltas are retained separately and excluded from live-update reduction matching.
- The Stage 1 event ledger provides a unique event_seq for each book message and a post-message midpoint. This sequence orders book messages only; it is not a cross-feed sequence shared with trades.
- All source timestamps are UTC milliseconds; equal milliseconds across book and trade feeds remain ambiguous.
- Quantities remain native OKX quantities. No conversion to BTC or notional is assumed.

## 3. Temporal allocation rule

Within each UTC second, exact price and book side, aggregate book reductions by timestamp and source-0 trades by timestamp. Construct cumulative quantity intervals independently for the reduction stream and trade stream, ordered by timestamp. Match the overlap of these cumulative intervals (FIFO by cumulative quantity), so no unit of trade quantity can be allocated more than once and no reduction quantity can be allocated more than once.

Each matched quantity is classified by timestamp:
- **trade_before_book:** trade timestamp is strictly earlier than the book-reduction timestamp;
- **book_before_trade:** book-reduction timestamp is strictly earlier than the trade timestamp;
- **same_ms_ambiguous:** timestamps are equal; no cross-feed sequence is available to order the two messages.

Unmatched reduction and trade quantities remain separate residuals. They are not called cancellations or unexecuted orders.

This is an explicit FIFO quantity-allocation convention within a one-second/price/side key. It is not an exchange matching-engine reconstruction, order identity, or proof that a trade caused a book reduction. Sensitivity to alternative allocation rules and tighter time windows remains future work.

## 4. Event-time location

For each live book update, the Stage 1 replay attaches the midpoint immediately after that book message using the unique book event_seq. Reductions are partitioned into absolute distance bands:
- 0–1 bps;
- 1–2 bps;
- 2–5 bps;
- at least 5 bps;
- invalid/missing event midpoint, retained separately.

The final midpoint of the second is not used as a substitute for the event-time midpoint.

## 5. Outputs and checks

For each date:
- 24 hourly book/trade partitions and exact price-level rows;
- same-second overlap and exact-millisecond overlap retained for comparability with the October 7 pilot;
- FIFO trade-before-book, book-before-trade, same-ms-ambiguous, total matched, unmatched reduction and unmatched trade quantities;
- event-time reduction-distance totals;
- event-state sequence, timestamp and midpoint QA;
- native-unit and source-coverage metadata.

The synthetic regression must prove:
1. same-second trade volume is not reused;
2. fractional decimal quantities are preserved;
3. millisecond and UTC-hour boundaries are handled correctly;
4. same-millisecond book messages join to their own event-state midpoint through event_seq;
5. FIFO temporal categories reconcile exactly to total matched quantity and residuals.

## 6. Interpretation limits

A large trade-before-book quantity does not prove that the trade caused the reduction; the FIFO pairing is a measurement convention, not an order-level causal join. A large book-before-trade quantity does not prove cancellation or a passive order's intent. Same-ms quantity remains ambiguous. Unmatched reduction residual is not a cancellation estimate. Event-time distance bands describe where displayed reductions occurred, not hidden liquidity or queue priority.

No forward-price edge, replenishment mechanism, executable fill, market-maker identity or strategy conclusion is tested in this batch. Those require separate preregistered work after source-data QA.

## 7. Decision rule

Run the three dates only as a deliberately varied pilot. If all source QA and reconciliation gates pass, compare day-level distributions and decide whether the same measurement can safely expand across the rest of October. Do not promote any behavioural hypothesis or strategy from this pilot alone. November remains sealed.


## 8. Pilot results — workflow 50468286456

The three-date source-data pilot completed successfully on October 7, 15 and 27. Per-date event-state QA reported 86,400 rows, zero sequence-gap/duplicate counts, zero timestamp-order errors and zero event-vs-legacy midpoint mismatches. The exact-decimal comparison table and 85-file source/matching artifact were uploaded successfully (artifact 17305732687; SHA-256 `c51e78dc19f949afbd7d07c33736c33b0042dd891f268924085e257ef3458eb6`).

Strict FIFO allocations as a share of gross reductions:

| Date | Same-second overlap | Exact-ms overlap | Trade before book | Book before trade | Same-ms ambiguous | Unmatched reduction |
|---|---:|---:|---:|---:|---:|---:|
| Oct 7 | 0.063857% | 0.000094% | 0.001027% | 0.062759% | 0.000072% | 99.936143% |
| Oct 15 | 0.055308% | 0.000119% | 0.002112% | 0.053108% | 0.000087% | 99.944692% |
| Oct 27 | 0.056634% | 0.000057% | 0.001285% | 0.055292% | 0.000057% | 99.943366% |

The same-second baseline is much larger than strict timestamp-ordered trade-before-book allocation. The approximately 99.94% unmatched reduction residual is not a cancellation estimate. The FIFO join is an allocation convention, not matching-engine reconstruction or causal proof. Source 1 RPI remains excluded; quantities remain native units. See [three-date pilot results](EXP-0041C-THREE-DATE-FIFO-PILOT-RESULTS-50468286456.md).

**Decision:** measurement and engineering pilot gates passed. Expand the frozen method to remaining October dates in bounded batches; preserve the three pilot dates as calibration dates and avoid double-counting them in pooled summaries. Require per-date coverage, QA, distance-band and hour-of-day outputs before drawing a month-wide conclusion. No participant mechanism or trading rule is promoted.


## 9. Bounded expansion batch 1 — October 1–3 completed

Corrected workflow [50481346030](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50481346030) completed successfully; artifact [17312419541](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50481346030/artifacts/17312419541), SHA-256 `b888a276a18228580f7f5bb3d910e26918e6ae7a1928e1f5f5a1d890e9a7963c`. Compilation, synthetic FIFO/no-reuse checks, replay, exact-decimal summaries and upload passed. Each date had 86,400 event-state rows and zero sequence/timestamp/midpoint QA errors.

Strict trade-before-book allocation was 0.001095% (Oct 1), 0.001710% (Oct 2) and 0.001231% (Oct 3) of gross reductions. Same-second overlap was 0.058012%, 0.074662% and 0.026616%; unmatched reduction residual remained 99.925–99.973%. This residual is not a cancellation estimate. Keep these three dates separate from the Oct 7/15/27 calibration dates when summarising.

**Next frozen batch:** October 4–6 UTC. The workflow's default date list is exactly these dates. No method, matching rule, threshold or interpretation changes are made for this batch. Require all three dates in the summary and per-date QA before accepting the artifact.


## EXP-0041C — bounded expansion batch 2: October 4–6 completed

Workflow [50514549805](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50514549805) completed successfully. Compilation, synthetic FIFO/no-reuse regressions, all three daily replays, exact-decimal summary generation and artifact upload passed. Artifact [17323330882](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50514549805/artifacts/17323330882) contains 85 files; ZIP size 906,788,074 bytes; SHA-256 61556472fa1d3883671a7b88bc1ef099cb890530ee0a99fb5d4e37107123d825.

Per-date event-state QA: all three dates contain 86,400 rows; sequence gap/duplicate count = 0; timestamp out-of-order count = 0; event-vs-legacy midpoint mismatches = 0; valid event midpoints = 86,400/86,400.

| UTC date | Book update rows | Source-0 trade rows | Same-second overlap / gross reductions | Exact-ms overlap / gross reductions | Strict trade-before-book / gross reductions | Book-before-trade / gross reductions | Same-ms ambiguous / gross reductions | Unmatched reduction residual |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Oct 4 | 17,129,658 | 1,091,818 | 0.035870% | 0.000068% | 0.000712% | 0.035089% | 0.000068% | 99.964131% |
| Oct 5 | 30,927,994 | 2,534,997 | 0.059512% | 0.000111% | 0.001757% | 0.057665% | 0.000090% | 99.940488% |
| Oct 6 | 25,941,556 | 1,879,014 | 0.055994% | 0.000052% | 0.001391% | 0.054556% | 0.000047% | 99.944006% |

Strict timestamp-ordered source-0 trade-before-book allocation is extremely small (0.0007–0.0018% of gross reductions), while broader same-second overlap is much larger. Same-second overlap must not be treated as executed quantity. The approximately 99.94–99.96% unmatched reduction residual is ambiguous and is not a cancellation estimate. FIFO is a quantity-allocation convention, not matching-engine reconstruction or proof of causality; source-1 RPI remains excluded and quantities remain native units.

Decision: batch 2 passes engineering and source-QA gates; no participant identity, cancellation, hidden-order or trading mechanism is inferred. Keep dates separate. Next bounded batch is Oct 8–10 (Oct 7 is already a pilot/calibration date); no method changes.

Next frozen batch: October 8–10 UTC. October 7 is already part of the three-date calibration pilot, so it is not repeated. No method, matching rule, threshold or interpretation changes. The workflow default is updated to these three dates. November remains sealed.


## EXP-0041C — bounded expansion batch 3: October 8–10 completed

Corrected workflow [50531080242](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50531080242) completed successfully. All steps passed: compilation, synthetic FIFO/no-reuse regressions, three daily replays, exact-decimal summary generation and artifact upload. The 85-file artifact [17332829971](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50531080242/artifacts/17332829971) is 946,772,930 bytes; ZIP SHA-256 `aef57d7dc6f5740adbfd337a45477a00431c9f77fd89395d2a769bd5add34731`.

Each date had 86,400 event-state rows, zero sequence gap/duplicate counts, zero timestamp-out-of-order counts and zero event-vs-legacy midpoint mismatches.

| UTC date | Book update rows | Source-0 trade rows | Same-second overlap / gross reductions | Exact-ms overlap / gross reductions | Strict trade-before-book / gross reductions | Book-before-trade / gross reductions | Same-ms ambiguous / gross reductions | Unmatched reduction residual |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Oct 8 | 38,784,347 | 3,983,315 | 0.065684% | 0.000135% | 0.001410% | 0.064145% | 0.000130% | 99.934316% |
| Oct 9 | 26,943,242 | 1,966,249 | 0.055992% | 0.000125% | 0.000812% | 0.055075% | 0.000105% | 99.944008% |
| Oct 10 | 13,496,586 | 528,989 | 0.022086% | 0.000052% | 0.000423% | 0.021611% | 0.000051% | 99.977914% |

Strict trade-before-book allocation remains extremely small (0.00042–0.00141% of gross reductions). Same-second overlap is not execution matching; book-before-trade dominates the allocated overlap. The 99.934–99.978% unmatched residual is ambiguous and is not a cancellation estimate. This remains source timing/measurement evidence only, not causal matching, participant identification or a strategy edge. See [October 8–10 results](EXP-0041C-OCTOBER-08-10-EXPANSION-RESULTS-50531080242.md).

**Run correction record:** [50521935508](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50521935508) replayed Oct 8–10 but failed its summary step because its summary default still specified Oct 4–6. It is not counted as a result. The summary default was corrected in commit `71b8c9f0d88d325b96166b820dcb309f352a78f2`; corrected run 50531080242 passed all steps and uploaded the accepted artifact.

**Next frozen batch:** October 11–13 UTC. No method, matching rule, threshold or interpretation changes. Require exact date agreement in both replay and summary, all three dates, full event-state QA and artifact audit. October remains discovery-only; November remains sealed.


## EXP-0041C — bounded expansion batch 4: October 11–13 completed

Corrected workflow [50595430408](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50595430408) completed successfully. Compilation, synthetic FIFO/no-reuse regressions, all three daily replays, exact-decimal summary generation and artifact upload passed. The 85-file artifact [17356744192](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50595430408/artifacts/17356744192) is 1,018,876,964 bytes; SHA-256 `cae358f7719b17ed9d94165fbb8f269214d0e158114ee04af2e8207e351e5601`.

Each date had 86,400 event-state rows, zero sequence gap/duplicate counts, zero timestamp-out-of-order counts and zero event-vs-legacy midpoint mismatches.

| UTC date | Book update rows | Source-0 trade rows | Same-second overlap / gross reductions | Exact-ms overlap / gross reductions | Strict trade-before-book / gross reductions | Book-before-trade / gross reductions | Same-ms ambiguous / gross reductions | Unmatched reduction residual |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Oct 11 | 16,802,284 | 921,130 | 0.038384% | 0.000180% | 0.000807% | 0.037432% | 0.000145% | 99.961616% |
| Oct 12 | 30,207,489 | 2,343,998 | 0.060899% | 0.000121% | 0.000778% | 0.060001% | 0.000121% | 99.939101% |
| Oct 13 | 33,158,779 | 2,636,659 | 0.059684% | 0.000092% | 0.001302% | 0.058293% | 0.000090% | 99.940316% |

Strict trade-before-book allocation is only 0.00078–0.00130% of gross reductions. Same-second overlap is not execution matching; book-before-trade dominates allocated overlap. The 99.939–99.962% unmatched residual is ambiguous and not a cancellation estimate. No participant mechanism or strategy edge is inferred. See [October 11–13 results](EXP-0041C-OCTOBER-11-13-EXPANSION-RESULTS-50595430408.md).

**Next frozen batch:** October 14, 16 and 17 UTC. October 15 is already included in the initial calibration pilot and must not be counted twice. No method, matching rule, threshold or interpretation changes. November remains sealed.


## 10. Final bounded expansion — October 14, 16 and 17; EXP-0041C closed

Workflow [50604409151](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50604409151) completed successfully. Artifact [17364875024](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50604409151/artifacts/17364875024), 1,092,760,785 bytes, SHA-256 `6e21b685690d2c3dad5f2616b2ee66e7f3e09ae40171b4f352c7316e9823ea81`. Compilation, synthetic FIFO/no-reuse regressions, daily replay, exact-decimal summary and artifact upload passed. Each date had 86,400 event-state rows and zero sequence, timestamp-order or midpoint QA errors.

| UTC date | Book updates | Source-0 trades | Same-second overlap | Exact-ms overlap | Strict trade-before-book | Book-before-trade | Same-ms ambiguous | Unmatched reduction residual |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Oct 14 | 35,994,778 | 2,853,214 | 0.055516% | 0.000268% | 0.001202% | 0.054065% | 0.000249% | 99.944484% |
| Oct 16 | 36,513,352 | 2,539,385 | 0.050568% | 0.000089% | 0.001293% | 0.049188% | 0.000087% | 99.949432% |
| Oct 17 | 18,540,880 | 743,287 | 0.028590% | 0.000052% | 0.000693% | 0.027845% | 0.000052% | 99.971410% |

Same-second overlap is not execution matching. Strict trade-before-book allocation remains tiny and book-before-trade dominates. Unmatched residual is not a cancellation estimate. Across the completed date expansions, the method has not produced reliable order-level execution/cancellation attribution or a strategy signal.

**Final decision: EXP-0041C CLOSED.** No more routine date-by-date expansions or repeat FIFO variants. Keep outputs as measurement QA only. Reopen only for a materially different source or preregistered mechanism. See [final October 14/16/17 closure report](EXP-0041C-OCTOBER-14-16-17-CLOSURE-50604409151.md). The broader research programme moves to distinct market-behaviour hypotheses.
