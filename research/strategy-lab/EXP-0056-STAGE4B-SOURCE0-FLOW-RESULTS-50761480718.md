# EXP-0056 Stage 4B — causal source-0 trade-flow feature build

**Status:** passed; feature artifact generated and integrity metadata inspected. This is a covariate prerequisite only. No wall outcomes or event/control matches have been calculated.
**Instrument:** OKX BTC-USDT-SWAP perpetual.
**Period:** October 1–31, 2026 UTC.
**Workflow:** [50761480718](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50761480718)
**Artifact:** [17421175660](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50761480718/artifacts/17421175660)
**Code commit:** `5584f2238a4ba45f9d523a8ee44fe2b7d0d6a5c2`
**Workflow commit:** `522e2e330afba102269844cb81264e8b69d736f7`

## Build and integrity

The workflow successfully compiled the builder, streamed the one-member monthly trade ZIP to disk, filtered source `0`, built the second grid and uploaded the artifact.

- Source archive member: `BTC-USDT-SWAP-trades-2026-10.csv`.
- Uncompressed CSV size: **4,286,002,135 bytes**.
- Source-0 trade rows counted: **71,236,484**.
- Dense output: **2,678,400 UTC seconds**, from `1790812800` through `1793491199`.
- Artifact: `source0_flow_1s.parquet` plus `metadata.json`; compressed artifact size about 61.3 MB.
- RPI/source-1 trades are excluded.
- Seconds without a source-0 trade in the preceding 300 seconds are retained and explicitly reported; they are not silently dropped.

## Feature definition

For each UTC second, the feature is the signed aggressor quantity imbalance over the **preceding 300 seconds**, excluding the current second:

`(buy_qty_prev300 - sell_qty_prev300) / (buy_qty_prev300 + sell_qty_prev300)`

The output also retains current-second buy/sell quantities and trade counts, and prior-300-second quantities and count. A null imbalance means there was no source-0 traded quantity in the preceding 300 seconds; it is not converted to a zero directional signal.

## Interpretation and gate

**The data-processing gate passes.** The monthly trade archive is usable as a causal source-0 aggressor-flow covariate for the frozen Stage 4B matching design.

This does not yet answer whether displayed wall episodes reject or traverse more often than matched ordinary levels. That requires the remaining quote/book processing, event/control eligibility and matching, and only then the preregistered forward labels. Do not interpret the flow series as a trading signal.

## Limitations

- No forward outcomes were read in this build.
- No wall event/control matching was performed.
- Aggressor-side flow is an aggregate market statistic; it does not identify institutions, accounts, or intent.
- The Stage 4B outcome study remains subject to the frozen coverage, geometry, causal-covariate, caliper and global non-overlap gates.
