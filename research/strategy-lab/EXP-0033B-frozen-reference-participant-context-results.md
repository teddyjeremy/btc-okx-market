# EXP-0033B — frozen prior-bar reference and participant-context results

**Corrected run:** [49830979435](https://github.com/teddyjeremy/btc-okx-market/actions/runs/49830979435), successful.  
**Artifact:** 17016032359.

## Why this rerun matters

EXP-0033A classified the current candle against the reference level calculated at that same candle close. A rolling profile level can move during the candle, so it is not a fixed level that was known before the high/low test. EXP-0033B now freezes each reference at the preceding completed 5m bar. The current-close reference is not used to classify the event. This is the correct causal timing for the event label.

## Coverage

- 8,800 five-minute panel rows.
- 28,190 raw event labels across 13 references before selecting one event per timestamp.
- 7,281 unique event timestamps after the predeclared priority rule: failed breakout > cross > touch, then closest reference.
- 2,451 timestamps matched to controls and produced at least one forward outcome (9,485 event/horizon rows).
- 4,795 timestamps skipped because pre-event feature/control support was unavailable; a further 35 had no valid forward outcome rows.
- The matched share is only about 33.7% of event timestamps. Results therefore describe the matched subset, not all reference events.

## Main statistical result

The matched outcomes use EXP-0014 estimated spread-crossed directional returns with an additional 2bps stress. They are not true top-of-book fill replays and exclude account fees, funding cashflows, queue position, partial fills, latency and market impact.

Across 178 event-group × direction × horizon × split comparisons, only two comparisons have BH-adjusted q-values below 0.05:

| Event group | Split | Horizon | Events | Event return | Control return | Event minus control | BH q |
|---|---|---:|---:|---:|---:|---:|---:|
| Failed breakout short at confirmed swing | Oct21–31 diagnostic | 30m | 60 | -3.93 bps | +7.34 bps | -11.27 bps | 0.0416 |
| Failed breakout short at 1h profile VAL | Oct1–20 development | 60m | 183 | -5.26 bps | -1.00 bps | -4.25 bps | 0.0416 |

Neither is a stable replicated setup: the confirmed-swing effect appears in the previously inspected segment but not the development segment at the same horizon; the 1h VAL effect appears in development but not later October. Both are negative for the labelled short direction, so they are warnings against blindly shorting these failures, not evidence for an automatic long entry.

The 1h VAL failed-up short results illustrate the instability:
- Development: event returns -2.27, -2.65, -5.26 and -8.72bps at 15/30/60/180m. Only the 60m event-minus-control comparison survives BH correction.
- Later diagnostic: -0.63, +0.78, +4.02 and +10.57bps at 15/30/60/180m. None survives correction; the later longer-horizon direction differs.

The majority of other event families do not survive multiplicity correction. No setup is promoted.

## Participant interpretation

The output retains aggressor side, aggressor-aligned price progress, opposing-depth change, regime and hourly OI/positioning/funding/basis context. These are descriptive context fields, not proof of participant identity or intent. The participant-context decomposition contains many small combinations and has not received a separate multiplicity correction; do not select a trade from its smallest unadjusted p-values.

This aligns with earlier work:
- Q3: persistent escalating flow had a stronger immediate impulse but more negative subsequent acceleration than isolated flow, warning against chasing late acceleration.
- EXP-0027: depth contraction/recovery did not prove market-maker withdrawal or stop hunting.
- EXP-0032B: no mutually exclusive aggressor-effort/progress/depth combination survived BH correction.
- EXP-0030C: broad profile-touch target/trail replay was near flat before modest costs and negative under cost stress.

Together, these results say the market's response to a level is more informative than the label alone, but our current flow/depth and level-event combinations are not yet sufficient to create a robust trade.

## Remaining limitations and next experiment

1. The matcher does not yet match controls on distance to the same reference level. It matches same UTC date/30m bucket using one-bar-lagged volatility, spread, depth, prior return, range and trend features. Add pre-event distance to the frozen reference and reference identity to the control design.
2. Multiple event timestamps can occur close together. Daily clustering handles day-level dependence but does not fully remove overlapping event paths across reference families.
3. The event label is confirmed at 5m close; no intrabar ordering is inferred from candle OHLC.
4. Exact quote-side replay is still required for any candidate. Dynamic structural stops, causal targets and trailing exits must be tested with costs and funding cashflows where reconstructable.
5. October 21–31 was previously inspected, not a pristine holdout. Later untouched dates are required for validation.

Next: EXP-0034 matched-distance control and event-sequence decomposition. For failed-up/failed-down events, test whether the next 1m/5m sequence accepts back through the frozen level, retests it, or fails again; then compare immediate versus confirmed entry using exact bid/ask quotes. Include 5m regime, aggressor progress and opposing depth as opponent context, not standalone entry indicators.
