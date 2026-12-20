# EXP-0056 — displayed-liquidity wall feasibility results

**Run:** [50655859454](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50655859454)  
**Commit:** `fb6dfbba216830856e12e73bfa46d807c5865cc9`  
**Artifact:** `17380060447` (`exp0056-wall-feasibility-50655859454`)  
**Period:** 2026-10-01 through 2026-10-31 UTC  
**Instrument:** OKX BTC-USDT-SWAP  
**Decision:** source audit passes for a near-touch study; broad 10bp ladder study is infeasible on the 50-level feed. Stage 2 may proceed only in tightly scoped near-touch bands.

## Audit integrity

The workflow completed successfully, including Python compilation, all 31 daily archive audits and artifact upload. It processed all 31 daily files and 218,720,933 raw rows. There were 2,678,350 observed seconds and 22 invalid quote seconds excluded from depth metrics. There were 54 adjacent-day boundary spill rows, 7 gaps longer than one second, and a maximum observed gap of 8 seconds. The 50-level price ordering check found a median of zero bid and ask inversions per second.

## Actual ladder reach

The audit calculated the maximum distance across every one of the 50 price levels, not merely the 50th-level field.

- Median maximum bid-level distance: **0.9970 bps** (daily range 0.9248–1.1275).
- Median maximum ask-level distance: **1.0069 bps** (daily range 0.9144–1.1389).
- No recorded second had any bid or ask level reach 10 bps.
- The 50th-level distance and maximum-across-50 distance agree, consistent with the expected sorted level order.

Therefore, this archive is effectively a very tight near-touch ladder for most seconds. It cannot support a broad 5–10bp wall lifecycle study as a continuously observable book.

## Single-level size summaries

Daily q95 maximum single-level quantity was available on all 31 days in each of the 0–1, 1–2 and 2–5bp bands. The median daily q95 values (native exchange quantity units, not converted) were:

| Side | 0–1 bps | 1–2 bps | 2–5 bps | 5–10 bps |
|---|---:|---:|---:|---:|
| Bid | 2,318.062 | 403.120 | 674.278 | 537.778 |
| Ask | 2,237.731 | 410.260 | 724.102 | 576.085 |

The 5–10bp q95 was non-null on only 23 bid days and 22 ask days. This is a conditional distribution over seconds/levels where a quantity existed in that band; it does **not** mean that band was continuously present. These daily q95 values are descriptive only and must not be used as event thresholds.

## Stage 1 decision and Stage 2 scope

Proceed to a separate, frozen Stage 2 event-catalogue feasibility pass using:
- **Primary bands:** 0–1bp and 1–2bp, bid and ask separately.
- **Secondary sensitivity band:** 2–5bp, clearly labelled sparse/outer-band.
- **Exclude 5–10bp from primary inference**; retain only as descriptive context if it appears.
- Use a past-only rolling threshold for single-price-level quantity, exclude the current observation from its reference window, require minimum history, and trigger only on a new threshold crossing at an exact price.
- First Stage 2 output is event counts, date support, persistence and coverage only. Do not inspect forward returns until event definitions and matched-control/non-overlap design are frozen.

If primary bands do not produce adequate independent events across dates, close EXP-0056 as infeasible/underpowered rather than widening thresholds after looking at outcomes. October 21–31 remains diagnostic only; November remains sealed.

## Interpretation limits

The source is anonymous aggregated displayed depth. It does not identify institutions, owners, order intent, stops, liquidations, spoofing or cancellations. Quantity reductions may reflect executions, cancellations, amendments, repricing or aggregation. This audit has not tested any forward outcome and makes no trading claim.
