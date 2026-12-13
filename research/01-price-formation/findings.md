# Findings — Question 1.1: What drives BTC perpetual price movements?

**Status:** In progress — empirical analysis not yet run  
**Instrument:** OKX BTC-USDT-SWAP  
**Research window:** October 1–31, 2026 UTC

## What is established so far

1. The Hugging Face dataset inventory contains the October monthly trade archive:
   `raw/okx/trades/2026/10/BTC-USDT-SWAP-trades-2026-10.zip` (421,898,309 bytes).
2. The October order-book archive inventory contains daily 50-level files, and the project inventory previously recorded all 31 days for each of the 50-, 400- and 5000-level modules.
3. The REST collection manifest for run [48988092612](https://github.com/teddyjeremy/btc-okx-market/actions/runs/48988092612) records 44,640 mark-price 1m rows and 44,640 index-price 1m rows. These are reference series, not executed futures trades.
4. The five partial hourly positioning datasets are not required for this first investigation.
5. The raw archive inventory and nonzero file sizes do **not** prove that all compressed members are valid, all rows parse, or trade and book timestamps cover every UTC interval.

## Important unresolved data-quality issue

The collector uses the Asia/Shanghai calendar for monthly trade archive requests, while it uses UTC daily boundaries for order-book archives. Therefore, the trade ZIP must be parsed and filtered by actual event timestamps to the fixed UTC October interval. It must not be assumed to be an exact UTC-month file.

The order-book file formats, member structures, snapshot/update semantics, sequence continuity and exact first/last timestamps also need direct inspection before reconstructing the book or calculating impact.

## Empirical conclusions

**None yet.** No correlation, regression, impact estimate, order-flow relationship or price-formation conclusion is reported as a measured result in this initial record. Reporting such a result before parsing the raw trade and L2 rows would be fabrication.

## Next execution

1. Parse and validate the October trade ZIP and one representative daily archive from each L2 module.
2. Confirm schemas, timestamp units, timezone interpretation, snapshot/update structure and day coverage.
3. Build a complete coverage audit.
4. If L2 semantics permit reliable reconstruction, create quote/depth features and align them with trade flow.
5. Compute signed trade flow and forward price response at multiple horizons; condition results on spread and opposing-side depth.
6. Run robustness and chronological out-of-sample tests.
7. Replace this file's status and empty empirical-conclusions section only after generated outputs support the findings.

## Research references

- [OKX Historical Market Data](https://www.okx.com/historical-data) — official description of tick-level trade history and high-resolution L2 history.
- [OKX API documentation](https://www.okx.com/docs-v5/en/) — source API documentation.
- [Project dataset](https://huggingface.co/datasets/ndeda/btc-okx-market-data) — raw and normalized collection.
