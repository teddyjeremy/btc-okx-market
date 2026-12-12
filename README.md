# BTC–OKX Market Data Collection

Automated, resumable collection of official OKX public historical archives for **BTC-USDT-SWAP**, with direct upload to **Hugging Face Dataset `ndeda/btc-okx-market-data`**. No laptop runtime and no paid data provider are required.

## Data flow

```
GitHub Actions runner
  -> OKX public historical archive listing API
  -> download original OKX archive files
  -> verify HTTP/file integrity and record metadata
  -> upload each original archive immediately to Hugging Face
  -> publish collection manifest and audit report
  -> later download the dataset locally for offline research
```

## Important coverage rules

The official OKX historical data page currently lists:
- Tick-level trades from September 2021.
- Candles from July 2023.
- Funding from March 2022.
- High-resolution L2 order books from March 2023.
- Borrowing rates from December 2021.

Those are category-level start dates, **not proof that every instrument/date archive exists**. The workflow queries the live archive listing and records actual returned files. Missing files remain missing and are reported; the collector does not manufacture data.

Official sources:
- https://www.okx.com/historical-data
- https://www.okx.com/docs-v5/en/
- Historical archive listing endpoint: `GET /api/v5/public/market-data-history`

OKX's endpoint supports module IDs 1 (trades), 2 (1-minute candles), 3 (funding), 4 (400-level order book), 5 (5000-level order book), 6 (50-level order book), and 11 (borrowing rate). The API query window is currently limited to 10 calendar days for daily aggregation and 10 calendar months for monthly aggregation. The workflow splits requests accordingly.

**Historical liquidations, historical OI, mark/index history and long/short statistics are not included in these six archive modules.** They require separate endpoint coverage checks or forward live collection. They will not be falsely represented as archived historical data.

## Fixed research collection window\n\nThe active collection target is **2026-10-01 through 2026-10-31** for `BTC-USDT-SWAP`. Do not substitute another month. Run **October 2026 historical data preflight** first; it checks each supported archive module (1, 2, 3, 4, 5, 6, 11), downloads and validates one representative archive where available, and probes historical candle, mark/index, open-interest, taker-volume and positioning endpoints. Its report is retained as a GitHub Actions artifact. The REST probes record the actual response and coverage; they do not claim that a one-row probe is a complete historical download.\n\nThe project candle outputs are 1m, 5m, 15m and 1h. Archive module 2 is 1m only; higher intervals must be derived from complete 1m source bars (or separately retrieved from the corresponding historical candle endpoint) and must retain source/provenance metadata.\n\n## GitHub Actions setup

1. Open repository Settings → Secrets and variables → Actions.
2. Add repository secret **`HF_TOKEN`** with a Hugging Face write token that can write to `ndeda/btc-okx-market-data`.
3. Open Actions → **Collect OKX historical data** → Run workflow.
4. Supply a date range and modules. Start with a short date window and modules `1,2,3,4,5,6,11` to verify the archive response and storage before expanding.
5. The workflow uploads archives directly to Hugging Face. The GitHub runner is temporary; the dataset persists on Hugging Face.

No OKX API key is required for these public market-data archives.

## Download for offline laptop research

After collection, on your laptop:

```bash
python -m pip install -U huggingface_hub
hf download ndeda/btc-okx-market-data --repo-type dataset --local-dir ./btc-okx-market-data
```

The downloaded ZIP files can then be inspected and normalized locally. For private datasets, authenticate first with `hf auth login`.

## Local audit

```bash
python -m pip install -r requirements.txt
python -m src.collect --start 2026-12-01 --end 2026-12-02 --modules 1,2,3,4 --dry-run
```

## Storage and execution limits

High-resolution order-book archives can be very large. Run date ranges in bounded batches. Each file is uploaded as soon as it is downloaded, instead of accumulating the entire history on the runner. GitHub Actions execution time, runner disk, Hugging Face storage quota, and OKX rate limits still apply. A full multi-year collection may require many workflow runs.

## Data integrity

- Original ZIP archives are stored unchanged under `raw/okx/<module>/...`.
- API listing responses and per-file metadata are retained.
- SHA-256 and byte size are recorded after download.
- HTTP errors, corrupt ZIPs, empty files and missing archive entries are reported.
- No interpolation, synthetic liquidation records or invented order-book updates.
- Each workflow run writes a run manifest and a coverage report to the dataset.

## Current project phase

This repository implements the **archive discovery + raw archive download + Hugging Face upload** stage. It does not claim that any data has been collected until a workflow run succeeds and the Hugging Face files are verified. Normalization to Parquet and deeper quality checks follow after the raw archives have been collected.
