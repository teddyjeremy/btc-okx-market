# EXP-0041C — October 7 event-state QA and trade/book matching audit

**Run:** [50083311380](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50083311380)  
**Jobs:** validate 154409609227; replay 154409723069; matching 154419672221 — all completed successfully.  
**Artifacts:** book stage [17129259443](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50083311380/artifacts/17129259443); matching results [17130604365](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50083311380/artifacts/17130604365).  
**Source date:** 2026-10-07 UTC.  
**Status:** source replay and event-state QA passed; causal cancellation classification and trading edge not established.

## 1. Replay and coverage

- 86,400 raw L2 messages: 96 snapshots and 86,304 updates.
- Zero out-of-order exchange timestamps.
- 86,400 valid one-second midpoint rows, covering 00:00:00 through 23:59:59 UTC.
- 86,400 event-state rows.
- 47,807 snapshot-reset delta rows kept separate from live updates.
- 30,035,438 live-update delta rows.
- Event sequence begins at 1 and ends at 86,400; zero gaps or duplicates.
- Zero event-state timestamp-order violations.
- All 86,400 event states have valid midpoints; zero missing/invalid.
- 86,400 legacy midpoint rows; zero mismatches between the final event midpoint in each second and the legacy one-second midpoint.

This closes the source-ledger QA gap for the October 7 pilot. It validates the replayed event-state ledger for this day, not every October date.

## 2. Trade matching scope

- October monthly trade archive scanned: 72,065,031 rows.
- October 7 BTC-USDT-SWAP source-0 trades retained: 2,633,238.
- Invalid/non-millisecond timestamps: zero.
- All 24 UTC-hour partitions processed.
- 30,035,438 live-update price-level rows matched to the partitioned trade data.
- Source-1 RPI trades remain excluded.

## 3. Quantity comparison

| Measure | Native quantity |
|---|---:|
| Gross displayed book reductions | 1,372,175,396.4513295 |
| Same-second, same-side, same-price trade overlap | 876,236.3100009932 |
| Exact-millisecond same-side, same-price overlap | 1,288.0499999999993 |
| Same-second unmatched residual | 1,371,299,160.1417348 |

Same-second overlap is approximately 0.063857% of gross reductions; exact-ms overlap is approximately 0.0000939%.

**Interpretation:** the narrow same-price public source-0 matching rule explains only a small fraction of gross displayed reduction quantity. The residual is ambiguous and is not a cancellation amount or cancellation rate. Same-second coincidence is not causal ordering; exact-millisecond coincidence is also ambiguous because feed sequence across trades and book messages is not established by timestamp equality. Native contract quantities have not been independently converted to BTC/notional using a verified historical contract specification.

Possible unclassified explanations include aggregation/timing, price-level changes, updates not represented by the matched trade subset, and other book-state mechanisms. Do not infer market-maker intent, participant identity, or stop hunting from this result.

## 4. What this enables next

The event-state sequence and midpoint reconstruction are now source-validated for October 7. The next experiment should classify book reductions relative to trades as strictly-before, same-millisecond-ambiguous, or strictly-after using the best available cross-feed sequence constraints; trade quantity must never be reused. Then measure price-distance at the event, later same-price additions/replenishment, near-touch versus deeper levels, and subsequent midpoint response against non-overlapping matched controls.

The present matching artifact does **not** yet compute replenishment episodes or forward-price outcomes. It does not establish a tradable signal.

## 5. Research status

EXP-0041C October 7 pilot: **COMPLETE — source QA and narrow matching diagnostic**.  
Full October event study: **NOT COMPLETE**.  
Cancellation/replenishment mechanism: **NOT ESTABLISHED**.  
Strategy promotion: **NONE**.


## Superseding follow-up — FIFO temporal-order multi-date pilot (2026-12-19)

The October 7 source QA and same-second/exact-ms overlap figures above remain the historical baseline. A new preregistered follow-up adds no-reuse FIFO cumulative-quantity allocation to separate strict trade-before-book, strict book-before-trade and same-millisecond-ambiguous quantities. It also retains event-time midpoint distance bands. The method is an allocation proxy, not proof of causal execution, cancellation or participant identity.

See [EXP-0041C multi-date preregistration](EXP-0041C-MULTIDATE-FIFO-TEMPORAL-ORDER-PREREGISTRATION.md) and workflow [50468286456](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50468286456), which is processing October 7, 15 and 27. Do not treat its results as complete until the three date archives, QA checks and multi-date summary have all passed.
