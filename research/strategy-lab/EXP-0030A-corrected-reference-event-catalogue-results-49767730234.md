# EXP-0030A corrected reference-event catalogue — run 49767730234

## Status

Corrected full October catalogue completed successfully.

- GitHub Actions run: [49767730234](https://github.com/teddyjeremy/btc-okx-market/actions/runs/49767730234)
- Job: 153318597680
- Artifact: 16985130167
- Commit used by run: f68ecca81a5b7bb26f60ba18a2d197fbfd53657
- Synthetic tests: 5/5 passed before full build.
- Corrected outputs: `reference_events.parquet`, `reference_events.csv`, `coverage_and_counts.json`, `methodology.md`.

## Coverage and integrity

- Panel: 8,800 completed 5-minute bars.
- First bar close: 2026-10-01 00:05 UTC.
- Last bar close: 2026-10-31 16:00 UTC.
- Duplicate timestamps: 0.
- Non-5-minute gaps: 30.
- Causal profile join: 8,800 rows, 392 profile columns.
- Event labels: 63,456 rows.
- Forward 60-minute paths valid: 60,627; invalid/incomplete: 2,829.
- Source coverage still ends at 2026-10-31 16:00 UTC. The missing final eight hours of October are missing data, not zero activity.

The 30 gaps are retained as breaks. Rolling features restart at gaps; no synthetic bars or interpolated values are inserted.

## Pivot correction

The first full catalogue had a pivot-level persistence bug: a confirmed pivot was visible only on its confirmation bar, rather than remaining an active reference until superseded. The corrected implementation forward-fills each pivot only after its three right-hand confirmation bars have closed, within each contiguous data segment.

Corrected counts:
- Confirmed pivot low reference: 2,455 event labels.
- Confirmed pivot high reference: 2,432 event labels.

These counts are substantially larger than the defective first run and supersede its pivot-level counts. Pivot levels are causal at the time they become visible; the pivot's original extreme is not treated as known before confirmation.

## Catalogue breadth

Reference families include:
- EMA20/50/200.
- RSI14 thresholds 30/50/70.
- MACD zero and signal-line crosses.
- Stochastic 14/3/3 K and D thresholds 20/50/80.
- Bollinger(20,2) upper/middle/lower.
- ATR14-derived tolerance.
- UTC session VWAP.
- Previous completed UTC-day high/low, only when the prior day has all 288 five-minute bars.
- Confirmed 3-left/3-right swing highs/lows.
- Causal normal-source 1h/4h/24h volume-profile POC/VAH/VAL.

Event rows by type:
| Event | Rows |
|---|---:|
| Touch | 27,466 |
| Failed break above | 9,380 |
| Failed break below | 8,981 |
| Cross above | 5,426 |
| Cross below | 5,365 |
| Indicator cross down | 2,925 |
| Indicator cross up | 2,922 |
| MACD-style zero/signal cross | 991 |
| **Total** | **63,456** |

Largest reference counts include 1h normal POC 7,607; EMA20 5,413; 1h normal VAL 5,400; 1h normal VAH 5,098; Bollinger middle 4,529; 4h normal POC 3,952; confirmed pivot low 2,455; confirmed pivot high 2,432; EMA50 3,112; session VWAP 2,577.

## Unmatched, unadjusted outcome diagnostic

This is a catalogue-wide descriptive screen, not a matched-control result and not a trade replay. It uses the catalogue's directional outcome columns with the spread-crossing estimate plus an additional 2 bps stress. It does not include account-specific fees, funding cashflows, queue position, latency, partial fills, or market impact. Labels overlap heavily and are not independent trades.

| Horizon | Valid directional rows | Median (bps) | Mean (bps) | Positive fraction | 10th percentile (bps) |
|---|---:|---:|---:|---:|---:|
| 5m | 63,251 | -2.23 | -2.21 | 35.6% | -13.41 |
| 15m | 62,778 | -2.48 | -2.34 | 40.5% | -20.58 |
| 30m | 61,957 | -2.57 | -2.19 | 43.1% | -27.78 |
| 60m | 60,627 | -2.65 | -2.24 | 44.9% | -38.89 |
| 180m | 55,482 | -2.77 | -2.25 | 46.5% | -68.35 |

60-minute descriptive summaries by reference family (same limitations):
| Reference family | Rows | Median (bps) | Mean (bps) | Positive fraction |
|---|---:|---:|---:|---:|
| Bollinger | 8,458 | -2.85 | -2.40 | 44.4% |
| Moving averages | 8,710 | -2.76 | -2.75 | 44.0% |
| Oscillator/MACD | 6,557 | -2.75 | -2.14 | 44.7% |
| Previous-day levels | 159 | -8.95 | -8.44 | 36.5% |
| Confirmed swing pivots | 4,670 | -3.02 | -1.87 | 44.0% |
| Normal volume profile | 29,555 | -2.49 | -2.13 | 45.3% |
| Session VWAP | 2,518 | -2.02 | -1.77 | 46.4% |

The broad pattern is not an edge: raw labelled events have negative medians and low positive fractions. Some small subgroups can have positive means because of outliers; that does not establish a repeatable response. The 180-minute left tail is particularly large.

## What this does and does not say about other traders

A touch, cross, failed break, or indicator threshold crossing is only a public price-path observation. It does not reveal who placed orders, whether a stop was present, whether an institution watched that indicator, or whether a move was deliberately engineered. A reference can attract attention from discretionary traders, systematic rules, execution algorithms, hedgers, and arbitrageurs simultaneously. We must measure whether the response is unusual versus comparable non-event periods before attributing behavioural significance.

The technical indicators remain reference coordinates for opponent-behaviour research. They are not proposed as the user's own indicator-based entry system.

## Decision

- Corrected catalogue accepted as the descriptive source for the next analysis stage.
- No indicator, level, direction, or event type promoted to a strategy.
- Do not tune October thresholds based on these descriptive outcomes.
- October 21–31 was already inspected in earlier research and is not an untouched holdout.

## Required next stages

1. Matched non-event controls for each reference/event family, same UTC date and 30-minute time bucket, excluding event bars and nearby contaminated bars. Match only on strictly pre-event volatility, spread, depth, prior return/range, and distance-to-reference. Do not match on event-defining flow or event-bar outcomes. If support is inadequate, report unmatched/insufficient rather than loosening the rules after seeing results.
2. Source-separated trade-flow footprint study using EXP-0023A minute-price-source aggregates: source 0 normal public trades and source 1 RPI must remain separate. Compare aggressive volume/delta and effort-versus-price-progress around the event windows. Do not treat RPI as ordinary public taker flow or infer trader identity.
3. Daily-block bootstrap and multiplicity-aware summaries across reference families, long/short, and 5m/15m/30m/60m/180m horizons.
4. Only if a matched effect survives these checks should a smaller number of frozen events proceed to one-second book/flow sequencing and realistic dynamic-stop/target replay.
