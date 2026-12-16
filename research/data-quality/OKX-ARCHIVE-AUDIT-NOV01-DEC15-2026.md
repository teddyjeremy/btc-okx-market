# OKX public archive availability audit — 2026-11-01 to 2026-12-15

**Instrument requested:** `BTC-USDT-SWAP`  
**Source:** OKX public market-data-history archive listings  
**Workflow:** [run 49858895128](https://github.com/teddyjeremy/btc-okx-market/actions/runs/49858895128) — completed successfully on 2026-12-16.  
**Scope:** listing-only audit. No archive payloads were downloaded, parsed, or validated.

## Results

| Module | Dataset | Listing result for requested window | Interpretation |
|---|---|---:|---|
| 1 | Trades (monthly) | November 2026 archive listed; no December monthly archive listed | November archive is discoverable. December may not yet be published because the month is incomplete; recheck after month-end. |
| 2 | 1-minute candles (monthly) | November 2026 archive listed; no December monthly archive listed | Same publication caveat. |
| 3 | Funding rates (monthly) | November 2026 archive listed; no December monthly archive listed | Same publication caveat. |
| 4 | 400-level order book (daily) | 44/45 dates listed: 2026-11-01 through 2026-12-14 | Only 2026-12-15 was absent from the listing. |
| 5 | 5000-level order book (daily) | 44/45 dates listed: 2026-11-01 through 2026-12-14 | Only 2026-12-15 was absent from the listing. |
| 6 | 50-level order book (daily) | 38/45 dates listed | Missing: 2026-11-21, 2026-12-04, 2026-12-05, 2026-12-06, 2026-12-13, 2026-12-14, 2026-12-15. |
| 11 | Borrowing rates (daily, all-margin archive) | 45 date entries listed, spanning 2026-10-31 through 2026-12-14 | Supplementary only. This is an all-margin borrowing-rate archive, not the OKX SWAP funding-rate series; do not treat it as swap positioning or funding. |

The audit returned **zero listing-query errors**. The JSON manifest is attached to the workflow artifact `okx-archive-availability-nov01-dec15-2026`.

## What this does and does not establish

1. The daily 400- and 5000-level book listings provide a promising near-contiguous November 1–December 14 extension. The absent December 15 file may simply reflect publication timing.
2. The 50-level archive has seven missing dates in this window. Do not silently fill those dates or assume the deeper books can substitute for the exact 50-level feed.
3. Monthly trade, candle, and funding listings expose November only. The absence of a December monthly archive on December 16 is not evidence that December data will never be available.
4. A listed archive is not proof that its download is valid, complete, parseable, or has continuous timestamps. Before adding data to the research dataset, download a small sample, inspect the archive members/schema, then validate daily row counts, timestamp bounds, gaps, duplicates, and instrument identifiers.
5. This audit does not check open interest, account/top-trader positioning ratios, taker buy/sell volume, or historical liquidations. Their availability must be audited separately; do not infer availability from these modules.

## Recommended next sequence

- First validate one November trade archive, one 1m candle archive, one funding archive, and one day each of 400/5000/50-level books. Confirm member names, schemas, timestamps, units, and compression before bulk collection.
- If schemas validate, collect November trades/candles/funding and the daily 400/5000 book archives through December 14, with December 15 retried later.
- Collect 50-level order book only for dates actually listed, preserving an explicit coverage manifest. Do not backfill missing dates with zeros or interpolation.
- Keep the October 2026 research results separate from this extension. The October period has already been inspected and is not a pristine holdout. Use later, previously unseen dates as validation only after collection and quality checks.

**Decision:** archive availability is encouraging for a second research period, especially the 400/5000-level books, but do not start a full bulk download until sample archives pass integrity and schema validation.
