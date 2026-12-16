# EXP-0027A post-run audit — liquidity-contraction measurement review

## Run and artifact
- Corrected workflow run: [49748008100](https://github.com/teddyjeremy/btc-okx-market/actions/runs/49748008100)
- Artifact: [16974308947](https://github.com/teddyjeremy/btc-okx-market/actions/runs/49748008100)
- Job 153252236719 completed successfully; source download, preparation, analysis and artifact upload all succeeded.
- Artifact files inspected: event_counts.csv, event_outcome_summary.csv, event_outcomes.csv, liquidity_contraction_events.csv and metadata.json.

## What the artifact actually shows
- 18,203 deduplicated events: 11,901 development observations and 6,302 October 21–31 observations (the latter were previously inspected, not a holdout).
- Across all four event families, median top-10 depth before contraction was approximately 900–977 native units; median depth after contraction was approximately 8.8–10.9 units. Median measured contraction was approximately 98.7–99.0%.
- Event-time book imbalance was near +0.99 for ask contraction and -0.99 for bid contraction. This indicates an extremely one-sided displayed book state at the event, not participant identity or intent.
- Median opposing-depth recovery by 60 seconds was approximately 281–317% of the post-event depth. The ratio can become very large because the post-event denominator is small; it must not be interpreted as a comparable absolute liquidity increase.
- For the continuation direction tested (ask contraction -> long; bid contraction -> short), the 60-second median net response after observed spread plus 2bps stress was approximately -1.49 to -1.71bps across families and periods. The 300-second medians remained negative, approximately -1.42 to -1.74bps. Low-flow and high-flow event classes did not separate usefully.

## Audit interpretation and caveats
The extreme 98.7–99.0% depth collapse and near-unit book imbalance mean this experiment is selecting exceptionally one-sided displayed-book states. The rapid percentage recovery may be amplified by the very small post-event denominator. A depth drop in snapshots cannot distinguish executions, cancellations, quote migration, price-level movement, or feed-state effects. The result therefore does not establish that market makers withdrew liquidity, that large traders consumed it, or that a directional move was being prepared.

The script's timestamp continuity check, trailing-threshold exclusion, event deduplication and forward-path continuity were reviewed. The next required test is not threshold tuning: compare these events with matched non-event seconds in the same day/time-of-day, volatility, recent-return, spread, depth and imbalance regimes, and audit absolute depth changes plus price-level migration. If the event does not differ from matched controls, retire this contraction family as a standalone signal.

## Decision
- EXP-0027A is a completed descriptive event study, not a strategy.
- No directional edge or institutional intent identified.
- No promotion and no further threshold tuning on October.
- October 21–31 is previously inspected, not a pristine holdout; genuinely new dates are required for validation.
