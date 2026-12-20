# EXP-0056 Stage 3 — local wall concentration and episode catalogue results

**Status:** Stage 3 complete; outcome analysis is now eligible to be designed. No forward outcomes were read in this stage.
**Instrument:** OKX BTC-USDT-SWAP perpetual.
**Period:** October 1–31, 2026 UTC. October 1–20 is development; October 21–31 is previously inspected diagnostic only. November remains sealed.
**Corrected workflow:** [50674570711](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50674570711)
**Artifact:** [17387570364](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50674570711/artifacts/17387570364)
**Code commit:** `218792ca87e110ce5c9da2e8d2ea5188355dc043`

## Result

The corrected workflow completed successfully, including compilation, the full 31-day past-only catalogue build and artifact upload. The first implementation run [50674558693](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50674558693) failed because the outer SQL projection omitted `band_depth`; its output is invalid and must not be used. The corrected-head run above includes the missing projection and is canonical.

- All 31 daily archives processed; no day had zero qualifying candidate appearances.
- 31,002 candidate appearances in total.
- 27,623 deterministic same-side-band, exact-price episodes.
- 2,295 episodes (8.31%) had more than one appearance within the frozen 60-second grouping rule.
- Median appearances per episode: 1; 90th percentile: 1; 95th percentile: 2; 99th percentile: 3; maximum: 33.
- No 2–5 bp events qualified. This is consistent with the Stage 1 near-touch coverage limitation; do not widen the range after seeing outcomes.

### Candidate appearances by side and distance

| Side / distance | All October | Oct 1–20 development | Oct 21–31 diagnostic | Active dates |
|---|---:|---:|---:|---:|
| Bid 0–1 bp | 11,202 | 6,644 | 4,558 | 31 |
| Ask 0–1 bp | 11,316 | 6,670 | 4,646 | 31 |
| Bid 1–2 bp | 4,022 | 2,775 | 1,247 | 31 |
| Ask 1–2 bp | 4,462 | 3,016 | 1,446 | 30 |
| Bid 2–5 bp | 0 | 0 | 0 | 0 |
| Ask 2–5 bp | 0 | 0 | 0 | 0 |
| **Total** | **31,002** | **19,105** | **11,897** | **31** |

### Grouped episodes

| Side / distance | Episodes, all October | Development | Diagnostic |
|---|---:|---:|---:|
| Bid 0–1 bp | 9,958 | 5,825 | 4,133 |
| Ask 0–1 bp | 10,106 | 5,893 | 4,213 |
| Bid 1–2 bp | 3,580 | 2,481 | 1,099 |
| Ask 1–2 bp | 3,979 | 2,678 | 1,301 |
| **Total** | **27,623** | **16,877** | **10,746** |

## Interpretation

The 10% same-band-depth filter is selective but still produces a large number of candidate appearances. However, only 8.31% of grouped episodes contain repeated appearances within 60 seconds. The typical qualifying large displayed level is therefore a transient observation under this operational definition, not a persistent wall. This does not prove it was cancelled: the feed cannot distinguish executions, cancellations, amendments, repricing or aggregation effects.

The event definition is now frozen before forward outcomes:
1. Per-second maximum single-level quantity within each side/distance band, compared with a past-only trailing one-hour q99 excluding the current second; at least 1,800 historical observations.
2. Largest level must be at least 10% of total displayed quantity in the same side/distance band across valid levels 1–50.
3. A new threshold crossing is a candidate appearance.
4. Same exact price and side-band appearances no more than 60 seconds apart form one episode.

No forward price, return, rejection, traversal, or control outcomes were loaded. The counts are event support, not evidence that walls predict price movement.

## Gate decision and next test

Stage 3 passes the event-support gate. The next test must use only Oct 1–20 for discovery and keep Oct 21–31 diagnostic. It must:
- follow each frozen episode's exact price level and side through approach, touch, rejection or traversal;
- compare to non-wall control levels matched on date/time block, distance, prior volatility, spread, same-side band depth and lagged aggressor flow;
- globally de-overlap all event and control forward windows before inference;
- report level persistence/size changes separately from midpoint outcomes and source-0 aggressive trade flow;
- use 5m decision horizons with short intrabar path diagnostics;
- cluster uncertainty by UTC date and correct the declared comparison family;
- fail closed as underpowered if matched support or independent dates are insufficient.

A disappearance or reduction in displayed quantity must not be labelled a cancellation. A wall being crossed does not identify who traded against it. No institution, market maker, stop, liquidation, spoofing or intent attribution is possible from this anonymous aggregate feed. No strategy is promoted from this stage; any promising result still requires separate quote-side execution replay with actual fee/funding assumptions and realistic fill/latency stress, followed by untouched validation.
