# Findings — Question 1.1: What drives BTC perpetual price movements?

**Status:** In progress — archive schema reconnaissance completed for trades and the 50-level book; 400/5000-level JSON parsing is being rerun with the correct container parser. No price-impact statistics have been calculated yet.  
**Instrument:** OKX BTC-USDT-SWAP  
**Research window:** October 1–31, 2026 UTC

## Confirmed archive inventory

1. The Hugging Face dataset contains the October monthly trade archive:
   raw/okx/trades/2026/10/BTC-USDT-SWAP-trades-2026-10.zip (421,898,309 compressed bytes).
2. The October order-book inventory contains daily 50-level CSV.GZ files and daily 400/5000-level TAR.GZ files. The 400/5000 archives are not CSV.GZ files; their names use the L2orderbook-{400|5000}lv pattern.
3. The REST collection manifest for run [48988092612](https://github.com/teddyjeremy/btc-okx-market/actions/runs/48988092612) records 44,640 mark-price 1m rows and 44,640 index-price 1m rows. These are reference series, not executed futures trades.
4. The five partial hourly positioning datasets are not required for this first investigation.

## Schema reconnaissance — observations from actual archive bytes

### Monthly trades ZIP

- ZIP member: BTC-USDT-SWAP-trades-2026-10.csv.
- Member uncompressed size: 4,286,002,135 bytes.
- CSV columns: instrument_name, trade_id, side, price, size, created_time, source.
- The first sampled event has created_time=1790784000099, which converts to **2026-09-30 16:00:00.099 UTC**.
- This confirms the monthly archive's calendar boundary is not the UTC October boundary. The archive must be filtered by event timestamp to the exact UTC research window.
- The ZIP member CRC test completed successfully in the reconnaissance run. This is evidence for this ZIP's member integrity, not proof that its event-time coverage has no gaps.

### Daily 50-level order book

- Container: gzip-compressed CSV.
- The sampled file has 303 columns: timeMs, exchTimeMs, 50 bid price/quantity/order-count triplets, 50 ask triplets, and symbol.
- The first sampled row has timeMs=1790812800031 (2026-10-01 00:00:00.031 UTC) and exchTimeMs=1790812800006 (2026-10-01 00:00:00.006 UTC).
- These are timestamped depth records with both local/record time and exchange time fields. The correct clock for alignment still needs to be established by comparing the two fields throughout the files and checking source documentation.
- The 50-level sample does not by itself establish whether rows are complete snapshots or updates; the presence of full depth columns is not enough to infer that.

### Daily 400- and 5000-level order books

- Their actual archive containers are TAR.GZ, each with a .data member, not CSV.GZ.
- Initial byte inspection indicates JSON-shaped records with fields including instId, action, ts, asks, and bids; observed action labels include snapshot and update.
- The first schema-audit implementation mistakenly treated the .data stream as CSV. That was a parser mistake, not missing source data. The parser has been corrected to read NDJSON and retain only compact samples of record keys, action, timestamp, and depth counts.
- The corrected workflow is [run 49078568081](https://github.com/teddyjeremy/btc-okx-market/actions/runs/49078568081). Its output must be checked before claiming the 400/5000 record schema is validated.

## Data-quality conclusions so far

1. **UTC filtering is mandatory for trades.** Do not assume the monthly ZIP starts at 2026-10-01 00:00 UTC.
2. **Do not align using the wrong book timestamp.** The 50-level rows expose both timeMs and exchTimeMs; the correct alignment convention remains to be validated.
3. **The 400/5000-level data require an NDJSON parser.** They are event-like snapshot/update records, not flat CSV rows.
4. Archive presence and sampled parseability are not a full-month coverage audit. All 31 daily book files and the complete trade stream still need full streaming checks for parse errors, first/last UTC times, duplicates, and gaps.
5. No aggressor-flow relationship, price-impact coefficient, liquidity effect, or reversal behaviour is reported as an empirical finding yet.

## Empirical conclusions

**None yet.** The work so far is schema reconnaissance and boundary validation. It is not a finding about what drove BTC's October price movements.

## Next execution

1. Finish the corrected NDJSON schema inspection for both 400- and 5000-level archives.
2. Determine the exact semantics and clock choice for 50-level timeMs versus exchTimeMs.
3. Build a streaming full-month coverage audit: parse all October trades after UTC filtering and all 31 daily book archives, recording first/last timestamps, gaps, duplicates, malformed records, and snapshot/update counts.
4. Establish whether the 50-level rows are snapshots and whether the 400/5000 streams can be reliably reconstructed from snapshots plus updates.
5. Only after validation, generate trade-flow aggregates, quote/depth features, strictly forward price responses, and statistical tests.

## Research references

- [OKX Historical Market Data](https://www.okx.com/historical-data) — official description of tick-level trade history and high-resolution L2 history.
- [OKX API documentation](https://www.okx.com/docs-v5/en/) — source API documentation.
- [Project dataset](https://huggingface.co/datasets/ndeda/btc-okx-market-data) — raw and normalized collection.
