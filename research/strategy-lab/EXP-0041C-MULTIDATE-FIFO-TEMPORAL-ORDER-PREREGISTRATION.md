# EXP-0041C — multi-date FIFO temporal-order diagnostic preregistration

**Status:** preregistered; source-data run follows code validation  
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
