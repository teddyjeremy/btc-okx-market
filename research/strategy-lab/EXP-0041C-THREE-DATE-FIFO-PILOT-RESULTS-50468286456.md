# EXP-0041C — three-date FIFO temporal-order pilot results

**Status:** COMPLETE — pilot measurement / expand only after full audit  
**Workflow:** [50468286456](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50468286456)  
**Artifact:** [17305732687](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50468286456/artifacts/17305732687)  
**Artifact SHA-256:** `c51e78dc19f949afbd7d07c33736c33b0042dd891f268924085e257ef3458eb6`  
**Source dates:** 2026-10-07, 2026-10-15, 2026-10-27 UTC  
**Instrument:** OKX BTC-USDT-SWAP  
**Interpretation:** measurement diagnostic only; no strategy promotion.

## 1. Execution and QA

The GitHub Actions run completed successfully. The job compiled the pipeline, ran the no-reuse/FIFO regression suite, replayed the three preregistered dates, generated the exact-decimal multi-date comparison table, and uploaded the source and matching outputs.

Per date, the event-state QA reported 86,400 event-state rows, zero sequence-gap/duplicate counts, zero timestamp-out-of-order counts and zero event-vs-legacy midpoint mismatches. The three-date artifact contains 85 uploaded files and is 1,288,220,350 bytes. Its published ZIP digest is recorded above.

## 2. Results

All percentages below are shares of gross displayed-book reductions in native OKX quantity units, as allocated by the preregistered within-second / exact-price / side FIFO convention.

| UTC date | Gross reductions (native) | Same-second overlap (%) | Exact-ms overlap (%) | Trade strictly before book reduction (%) | Book reduction strictly before trade (%) | Same-ms ambiguous (%) | Unmatched reduction (%) |
|---|---:|---:|---:|---:|---:|---:|---:|
| 2026-10-07 | 1,372,175,396.451354 | 0.063857 | 0.000094 | 0.001027 | 0.062759 | 0.000072 | 99.936143 |
| 2026-10-15 | 2,093,745,451.3400395 | 0.055308 | 0.000119 | 0.002112 | 0.053108 | 0.000087 | 99.944692 |
| 2026-10-27 | 1,453,011,944.088397 | 0.056634 | 0.000057 | 0.001285 | 0.055292 | 0.000057 | 99.943366 |

The FIFO matched totals reconcile to same-second overlap totals. Trade-before-book, book-before-trade and same-millisecond ambiguous components are mutually exclusive under the implemented allocation. Unmatched reduction quantity remains a residual, not a cancellation estimate.

## 3. What this means

1. Same-second matching materially overstates strict temporal overlap. Only about 0.055–0.064% of gross reductions overlap source-0 trades within the same second under the same-price/same-side cumulative-quantity comparison.
2. Of gross reductions, only about 0.0010–0.0021% are allocated to source-0 trades timestamped strictly before the book reduction. About 0.0531–0.0628% are allocated to reductions timestamped strictly before a trade; these are not executions proven to have caused the earlier reduction.
3. Approximately 99.936–99.945% of gross reduction quantity is unmatched under this deliberately strict join.
4. This does not establish that unmatched reductions are cancellations. Potential explanations include cancellations, amendments, aggregation/feed semantics, cross-feed timing limitations, quantity granularity and events outside the matching key/window. The current data cannot partition those explanations reliably.
5. The high unmatched share is a warning not to equate gross displayed-book reductions with executions or cancellations. Nor does the small trade-before-book share prove that all other reductions were cancellations.

## 4. Limitations

- Source 1 RPI trades remain excluded; this diagnostic uses normal source-0 prints only.
- The cumulative-quantity FIFO allocation is a transparent bookkeeping convention, not exchange matching-engine reconstruction or order identity.
- The book event sequence orders book messages only; there is no shared cross-feed sequence for trades and book updates.
- Same-millisecond ordering remains ambiguous.
- Native quantities are retained; they are not silently converted into BTC or USD notional.
- The three dates are a deliberately varied pilot, not a full-month estimate or independent holdout.
- Event-time distance totals describe where reductions occurred, not hidden liquidity, queue priority, or participant intent.

## 5. Decision and next work

**Pilot decision: engineering and measurement gates passed; expand the same frozen method to the remaining October dates in bounded batches.** Preserve the three pilot dates as a calibration set and do not silently count them twice in full-month summaries. Keep exact-decimal accounting, no-reuse checks, snapshot-reset exclusion, source-0 filtering, event-time midpoint attachment and per-date QA.

The next full-month pass must publish per-date results and a coverage/missingness ledger before pooling. It must also report results by reduction distance band and hour, and compare strict FIFO with the already reported same-second/exact-ms baselines. Any sensitivity to a different allocation convention must be labelled separately. Do not infer cancellations, spoofing, market-maker inventory, institutional identity, or a directional strategy from this diagnostic.

October remains discovery-only; November remains sealed.
