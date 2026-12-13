# Findings — Question 1.1: What drives BTC perpetual price movements?

**Status:** In progress — actual archive schemas have been sampled and parsed for trades and all three order-book formats. Full-month event coverage and price-response analysis remain outstanding.  
**Instrument:** OKX BTC-USDT-SWAP  
**Research window:** October 1–31, 2026 UTC

## Confirmed archive inventory

1. The Hugging Face dataset contains the October monthly trade archive:
   raw/okx/trades/2026/10/BTC-USDT-SWAP-trades-2026-10.zip (421,898,309 compressed bytes).
2. The October order-book inventory contains daily 50-level CSV.GZ files and daily 400/5000-level TAR.GZ files.
3. The REST collection manifest for run [48988092612](https://github.com/teddyjeremy/btc-okx-market/actions/runs/48988092612) records 44,640 mark-price 1m rows and 44,640 index-price 1m rows. These are reference series, not executed futures trades.
4. The five partial hourly positioning datasets are not required for this first investigation.

## Schema reconnaissance — verified from actual archive bytes

The corrected schema-audit workflow succeeded: [run 49078568081](https://github.com/teddyjeremy/btc-okx-market/actions/runs/49078568081). Its downloadable artifact is attached to that run.

### Monthly trades ZIP

- ZIP member: BTC-USDT-SWAP-trades-2026-10.csv.
- Member uncompressed size: 4,286,002,135 bytes.
- CSV columns: instrument_name, trade_id, side, price, size, created_time, source.
- The first sampled event has created_time=1790784000099, which converts to **2026-09-30 16:00:00.099 UTC**.
- The archive therefore starts on the Asia/Shanghai monthly boundary, not the UTC October boundary. Filter every row by created_time to 2026-10-01 00:00:00 UTC through 2026-10-31 23:59:59.999 UTC.
- The ZIP member CRC test completed successfully. This validates the compressed member integrity, not timestamp continuity or the absence of missing observations.

### Daily 50-level order book

- Container: gzip-compressed CSV.
- The sampled file has 303 columns: timeMs, exchTimeMs, 50 bid price/quantity/order-count triplets, 50 ask triplets, and symbol.
- The first sampled row has timeMs=1790812800031 (2026-10-01 00:00:00.031 UTC) and exchTimeMs=1790812800006 (2026-10-01 00:00:00.006 UTC).
- Both record and exchange timestamps must be retained during analysis. The exchange timestamp is a strong candidate for cross-feed alignment, but the final choice needs full-file comparison and validation.
- The rows carry a full 50-level bid/ask representation. Confirm whether each row is a complete snapshot and test the two timestamp fields across all 31 files before treating it as a synchronized book state.

### Daily 400-level order book

- Container: TAR.GZ.
- Member: BTC-USDT-SWAP-L2orderbook-400lv-2026-10-01.data (2,490,850,602 uncompressed bytes).
- The member is NDJSON. Each sampled JSON record has keys: instId, action, ts, asks, bids.
- The first sampled record is action=snapshot at ts=1790812800006 and contains 400 ask levels and 400 bid levels.
- Subsequent sampled records are action=update; one sample at ts=1790812800016 contains 13 ask updates and 30 bid updates.
- This is a snapshot-plus-incremental-update stream. A correct book reconstruction must apply updates to the snapshot, interpret zero quantity as deletion, preserve sequence/time order, and validate the source's update semantics before calculating depth.

### Daily 5000-level order book

- Container: TAR.GZ.
- Member: BTC-USDT-SWAP-L2orderbook-5000lv-2026-10-01.data (780,153,494 uncompressed bytes).
- The member is NDJSON with the same keys: instId, action, ts, asks, bids.
- The first sampled record is action=snapshot at ts=1790812800006 and contains 5,000 ask levels and 5,000 bid levels.
- Subsequent sampled records are action=update; one sample at ts=1790812801006 contains 442 ask updates and 504 bid updates.
- The 5000-level stream is much heavier than the 400-level stream. It should be used for deeper liquidity only if it materially adds information after the 50/400-level analysis.

## Data-quality conclusions so far

1. **UTC filtering is mandatory for trades.** The monthly archive begins at 2026-09-30 16:00 UTC; this is expected from the Asia/Shanghai monthly calendar and must not be counted as October.
2. **50-level time alignment needs both clocks audited.** timeMs and exchTimeMs differ in the sampled row by 25 milliseconds.
3. **400/5000-level archives are snapshot-plus-update NDJSON, not CSV.** They can potentially support reconstructed-book analysis, but sequence integrity and update semantics must be tested before trusting reconstructed states.
4. A successful sample parse is not a full-month coverage audit. All 31 daily files and the complete October trade interval still need streaming checks for row counts, first/last UTC times, timestamp ordering, duplicates, malformed records, and gaps.
5. No aggressor-flow relationship, price-impact coefficient, liquidity effect, or reversal behaviour is reported as an empirical finding yet.


## Trade-side interpretation — official OKX definition

The historical trade CSV's `side` field uses the same taker-side convention documented by OKX: `buy` and `sell` identify the aggressor/taker direction. Therefore, signed aggressive flow can be calculated directly as buy-side size minus sell-side size (and separately as buy notional minus sell notional). This is not an inference from price movement. See [OKX API documentation — trade response parameters](https://www.okx.com/docs-v5/en/).

Important unit control: the archived `size` for a SWAP is in contracts, not automatically BTC. Preserve contract counts as the raw measure and convert to BTC only after verifying the instrument's contract value for the historical instrument specification. Keep signed contract flow and signed quote notional as separate measures.

## Empirical conclusions

**None yet.** We have validated the on-disk schema and identified the exact time-boundary issue. We have not yet calculated what drove BTC's October price movements.

## Next execution

1. Run a full streaming coverage audit over the monthly trades archive, filtering to the exact UTC October window.
2. Stream all 31 daily 50-level files and measure timestamp coverage, gaps, duplicates, monotonicity, and timeMs-versus-exchTimeMs offsets.
3. Validate 400/5000 snapshot/update sequencing on representative periods, then decide whether the 400-level stream is the appropriate deeper-liquidity input.
4. Once coverage is established, generate trade-flow aggregates, quote/depth features, strictly forward price responses, and statistical tests.

## Research references

- [OKX Historical Market Data](https://www.okx.com/historical-data) — official description of tick-level trade history and high-resolution L2 history.
- [OKX API documentation](https://www.okx.com/docs-v5/en/) — source API documentation.
- [Project dataset](https://huggingface.co/datasets/ndeda/btc-okx-market-data) — raw and normalized collection.
