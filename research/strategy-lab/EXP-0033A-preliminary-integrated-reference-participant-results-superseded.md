# EXP-0033A — preliminary integrated reference/participant study (superseded for reference timing)

**Run:** [49829247511](https://github.com/teddyjeremy/btc-okx-market/actions/runs/49829247511), successful.  
**Artifact:** 17014688839.

## Scope and coverage

- 8,800 five-minute panel rows.
- 29,018 raw reference-event labels after filtering to normal-source 1h/4h/24h profile references, previous-day extremes and confirmed swings.
- One event selected per timestamp using failed-breakout > cross > touch priority, leaving 7,597 event timestamps.
- 2,139 event timestamps produced matched outcomes; 5,423 were skipped because the event did not have complete pre-event features or eligible same-date/half-hour controls.
- 8,302 matched event/horizon rows.
- Controls were drawn from the same UTC date and 30-minute bucket, at least 10 minutes away, excluded all event timestamps, and matched using one-bar-lagged market-state features.
- Outcome: EXP-0014 estimated spread-crossed return plus 2bps stress. It is not a true quote-side fill; no account fees, funding cashflows, queue priority, latency, partial fills or market impact.

## Preliminary signal requiring correction

The failed_up event is defined as a candle high exceeding a reference by tolerance while the candle closes at/below that reference. Its directional label is short. At the 1h normal-source VAL, this short direction had estimated returns:
- Development Oct1–20: 15m -5.14bps (141 events), 30m -5.88bps (140), 60m -5.64bps (138), 180m -6.35bps (127).
- Previously inspected Oct21–31: 15m -3.55bps (106), 30m -3.67bps (106), 60m +0.59bps (103), 180m +14.76bps (92).

Development short-return differences versus matched controls were negative and passed the initial BH correction at 15/30/60/180m; later October replicated the short-horizon weakness but not the longer-horizon effect. This is a warning against automatically shorting this event, not a long recommendation.

A touch long at 1h VAL looked positive relative to controls in development, but did not reproduce in later October; its later raw long win rate was poor. It is not promoted.

## Critical methodology audit

EXP-0030A event labels compared the current candle's high/low/close with the reference value at the current 5m close. Although the profile series was computed causally at the close, its value could move during the candle and could incorporate information from the candle being tested. That makes it unsuitable as a fixed level for classifying the same candle's intrabar sweep or touch.

Therefore, EXP-0033A is **preliminary and superseded for all profile/swing event conclusions**. Its numerical results are retained for auditability, but must not be treated as strategy evidence.

## Corrective EXP-0033B

The corrected event builder uses the reference value from the preceding completed 5m bar, fixed before the event candle begins. It records current-close reference drift separately. The integrated matched study is rerun against those frozen levels. This removes same-candle profile-level movement from the event definition.

Further limitation: the current matching design does not yet match controls on distance to the same reference level. EXP-0033B should be interpreted as an improved event-timing audit, not final causal identification. A subsequent robustness test should match on pre-event distance to the same reference, as well as volatility, spread, depth, prior return and range.

No strategy is promoted from EXP-0033A.
