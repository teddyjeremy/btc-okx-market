# EXP-0050 — corrected matched transition study preregistration

**Status:** queued for execution after EXP-0049 audit.  
**Discovery window:** October 2026 only. November remains sealed.  
**Inputs:** Q3 one-second liquidity-enriched panel (run 49487211487), EXP-0049 event ledger and source-0 flow artifact (run 50501939918).  
**Code:** `scripts/analyze_exp0050_transition.py`.

## Why this rerun is necessary

EXP-0049 showed that the four broad event families were not sufficient as entry signals. Its matched-control sample covered only 172/2,011 events, volatility matching was not implemented despite a stale comment, overlapping event windows were untreated, day-cluster uncertainty was absent, and tiny initial-risk values made R-multiples unstable.

EXP-0050 is a measurement correction of those same event families—not a new feature screen and not an attempt to tune a profitable rule.

## Frozen event handling

- Keep the four existing EXP-0043 families: high-rejection short, low-rejection long, 12-bar range-breakdown short and 12-bar range-breakout long.
- Use the EXP-0049 source-0-only flow series; exclude source-1/RPI.
- Sort events chronologically and retain at most one event in each 60-minute forward window across all four families. This avoids overlapping event outcome paths in the primary sample.
- Require event, pre-event 30-second context, post-event 30-second context and 60-minute outcome endpoint to be present in the joined panel. Timestamp joins are as-of/nearest observed within a two-second tolerance; do not silently treat missing intervals as zero.
- Report the original risk in bps and the applied risk separately.

## Risk normalization

The applied 1R barrier is:
`max(original EXP-0043 risk, 2.0 bps, 2 × tick-size-in-bps at entry, 2 × observed spread)`.

OKX documents `tickSz` as the minimum price increment; the BTC-USDT-SWAP tick size used here is 0.1 USDT. The tick component is converted to bps at each entry price. The 2 bps floor is a research guard against near-zero denominators, not a proposed trading stop. Outcomes must also be shown in raw bps so that R normalization cannot hide scale effects.

## Control design

- Candidate controls are sampled on the 5-minute grid.
- Same UTC date, same direction, same date-specific quintile of completed prior 5-minute realized volatility.
- Within ±120 minutes of the event time.
- Candidate controls must be at least 60 minutes from every original EXP-0043 event timestamp, not merely the de-overlapped subset.
- Match nearest on signed pre-event source-0 flow, signed pre-event return and spread, with scales estimated from the eligible control pool.
- Select up to two controls per event; do not reuse selected control windows within 60 minutes.
- Report eligible controls, matched event coverage, match distances and counts before interpreting differences. If coverage remains low, stop and report the design as infeasible rather than relaxing constraints after seeing outcomes.

Controls are observational comparators, not causal counterfactuals. Matching cannot remove unobserved confounding.

## Outcomes and inference

Primary outcome: event-minus-mean-matched-control 60-minute terminal net return, in bps, using observed half-spread at entry and exit plus a fixed assumed 1 bp/side fee and 1 bp/side slippage. This is a cost sensitivity, not a full executable fill replay.

Secondary diagnostics:
- 1R target-first / stop-first / neither over 60 minutes, using midpoint paths.
- MFE and MAE in raw bps and normalized R.
- Pre/post directional source-0 flow, flow flip, signed price progress and opposing 10-level depth change.
- Original versus applied risk distribution.

Inference:
- UTC-day cluster bootstrap, 4,000 resamples, for each family’s paired event-control mean difference.
- Benjamini-Hochberg adjustment across the four preregistered family comparisons.
- No post-hoc family, threshold or cost selection.
- Report sample counts and date-cluster counts with every estimate.

## Decision gate

No strategy promotion from this diagnostic. A family may proceed only if it has adequate matched coverage, a positive paired net effect with uncertainty that does not span zero after multiplicity correction, and consistent raw-bps / first-passage diagnostics. Even then it is only eligible for a separate non-overlapping executable bid/ask replay with structural invalidation and dynamic exits.

## Known exclusions

This run does not join hourly OI, account ratios, top-trader ratios or taker volume. Those fields require a separate coverage-aware join beginning no earlier than their actual October 13 start and with a conservative one-hour lag. It does not identify institutions, retail traders, actual stops, liquidation events, cancellations or intent. Aggregate depth is not order-level data.
