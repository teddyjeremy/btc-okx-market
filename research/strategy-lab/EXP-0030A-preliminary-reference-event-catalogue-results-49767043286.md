# EXP-0030A — Preliminary causal reference-event catalogue results

**Status: discovery output produced; no signal promotion.** This report summarizes run 49767043286. A later code audit found that confirmed swing-pivot levels were only present on their confirmation bar rather than carried forward to subsequent bars. Pivot event counts in this run are therefore invalid and must be replaced by the corrected rerun. Other reference families are preliminary and still require matched controls.

## Input and coverage audit

- 5m panel: 8,800 rows, 2026-10-01 00:05 UTC through 2026-10-31 16:00 UTC.
- Duplicate timestamps: 0.
- Missing 5m intervals: 30; rolling indicators restart at gaps.
- Causal volume-profile input: 8,800 rows, 392 columns; joined one-to-one.
- Final eight hours of October 31 remain absent in the underlying data, not zero activity.
- Output: 58,629 labelled event rows across 8,418 distinct timestamps.

## Event catalogue counts

| Event | Rows |
|---|---:|
| Price-level touch | 25,182 |
| Failed upward break/re-entry | 8,556 |
| Failed downward break/re-entry | 8,204 |
| Close-through upward | 4,947 |
| Close-through downward | 4,902 |
| RSI/Stochastic threshold crosses, up | 2,922 |
| RSI/Stochastic threshold crosses, down | 2,925 |
| MACD zero/signal-histogram crosses | 991 |

Most frequently encountered references were 1h POC (7,607 rows), EMA20 (5,413), 1h VAL (5,400), 1h VAH (5,098), Bollinger middle (4,529), 4h POC (3,952), EMA50 (3,112), 4h VAH (2,731), 4h VAL (2,578) and session VWAP (2,577). These are counts of labelled bar/reference interactions, not counts of independent trades or traders.

## Unadjusted 60-minute outcome diagnostic

The following is the event-direction outcome after the panel's estimated entry/exit spread crossing and an additional 2 bps stress deduction. It is a descriptive diagnostic, not a matched comparison or executable backtest.

| Event / direction | n | Median bps | Mean bps | Positive outcomes | 10th percentile bps |
|---|---:|---:|---:|---:|---:|
| Touch / long-side label | 12,360 | -2.27 | -2.60 | 43% | -39.32 |
| Touch / short-side label | 12,822 | -2.83 | -1.95 | 43% | -39.07 |
| Failed up / short | 8,556 | -2.95 | -2.06 | 43% | -39.46 |
| Failed down / long | 8,204 | -2.46 | -2.70 | 43% | -40.20 |
| Cross up / long | 4,947 | -2.36 | -2.42 | 42% | -39.34 |
| Cross down / short | 4,902 | -3.40 | -1.97 | 43% | -39.06 |
| Indicator cross up / long | 2,922 | -2.41 | -2.22 | 43% | -35.83 |
| Indicator cross down / short | 2,925 | -2.93 | -2.03 | 43% | -35.78 |
| MACD-style indicator cross / long | 494 | -2.65 | -1.55 | 43% | -35.55 |
| MACD-style indicator cross / short | 497 | -3.67 | -2.90 | 42% | -37.03 |

These baseline outcomes are broadly weak after the stress deduction. Touch direction is assigned by whether the bar closes above or below its reference; it is not an instruction to enter. Events overlap heavily across references and timestamps, so the rows are not independent observations.

## Required next work

1. Corrected run must carry confirmed pivot highs/lows forward until superseded; pivot counts from the first run are excluded.
2. Match event bars to non-event controls on date/time bucket, pre-event volatility, spread, depth, prior return/range and distance to the same reference. Do not match on signed flow or the behaviour being studied.
3. Compare source-0 normal and source-1 RPI volume/flow around events separately where the archived aggregate timestamps permit.
4. Report long/short separately, daily-block uncertainty, sample sizes and missing-data overlap.
5. Only then inspect whether any event family offers an incremental footprint. October 21–31 is previously inspected, not an untouched holdout.

## Interpretation boundary

Public market-data footprints cannot identify which participant acted or prove institutional intent, stop placement or liquidation targeting. A level touch is not a fill. Forward outcomes are appended after event labels and are never used to define the event. The current diagnostic omits account-specific fees, funding, queue position, latency, partial fills and full market impact. No event family is promoted.
