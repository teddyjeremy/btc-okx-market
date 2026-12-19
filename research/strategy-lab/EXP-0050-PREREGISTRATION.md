# EXP-0050 — corrected matched transition study preregistration

**Status:** completed diagnostic; results in [EXP-0050 corrected matched transition report](EXP-0050-CORRECTED-MATCHED-TRANSITION-RESULTS.md). Workflow [50504593488](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50504593488), artifact [17315708986](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50504593488/artifacts/17315708986).  
**Discovery window:** October 2026 only. November remains sealed.  
**Inputs:** Q3 one-second liquidity-enriched panel (run 49487211487), EXP-0049 event ledger and source-0 flow artifact (run 50501939918).  
**Code:** `scripts/analyze_exp0050_transition.py`.

## Why this rerun is necessary

EXP-0049's control sample covered only 172/2,011 events, did not implement volatility matching, left event overlap untreated, lacked day-cluster uncertainty and contained near-zero initial-risk values that destabilized R-multiples. EXP-0050 corrects these issues without adding new indicator screens.

## Frozen event handling

- Keep the four existing EXP-0043 families: high-rejection short, low-rejection long, 12-bar range-breakdown short and 12-bar range-breakout long.
- Use EXP-0049's source-0-only flow series; exclude source-1/RPI.
- Within each family, retain at most one event every three hours, chronologically. This ensures that the same-family 60-minute event outcome windows do not overlap. Different families remain separate and their shared-day dependence is handled by date clustering.
- Require the event, pre-event 30-second context, post-event 30-second context and 60-minute outcome endpoint to be present in the joined panel. Timestamp joins use the nearest observed second within a two-second tolerance; missing intervals are not silently treated as zero.
- Report original risk in bps and applied risk separately.

## Risk normalization

Applied 1R is:
`max(original EXP-0043 risk, 2.0 bps, 2 × tick-size-in-bps at entry, 2 × observed spread)`.

OKX defines `tickSz` as the minimum price increment; the BTC-USDT-SWAP tick size used here is 0.1 USDT. The tick component is converted to bps at each entry price. The 2 bps floor is a measurement guard against near-zero denominators, not a proposed trading stop. Outcomes are also reported in raw bps.

## Control design

- Candidate controls are sampled on the 5-minute grid.
- Same UTC date, same direction, same date-specific quintile of completed prior 5-minute realized volatility.
- Within ±120 minutes of the event time.
- A control's 60-minute forward window must contain no original event from the same event family and must not overlap a retained same-family event's 60-minute outcome window.
- Up to two controls per event; selected control windows within each family are separated by at least 60 minutes.
- Match nearest on signed pre-event source-0 flow, signed pre-event return and spread, with scales estimated from the eligible control pool.
- Report eligible control candidates, matched event coverage, match distances and counts before interpreting differences. If coverage remains low, report infeasibility rather than relaxing constraints after observing outcomes.

Other event families may occur during a control window; family-specific control exclusion does not claim that the entire market is event-free. Cross-family overlap is handled as shared-day dependence, not treated as independent observations. Controls remain observational comparators, not causal counterfactuals.

## Outcomes and inference

Primary outcome: event-minus-mean-matched-control 60-minute terminal net return, in bps, using observed half-spread at entry and exit plus assumed 1 bp/side fee and 1 bp/side slippage. This is a cost sensitivity, not a full executable fill replay.

Secondary diagnostics:
- 1R target-first / stop-first / neither over 60 minutes using midpoint paths.
- MFE and MAE in raw bps and normalized R.
- Pre/post directional source-0 flow, flow flip, signed price progress and opposing 10-level depth change.
- Original versus applied risk distribution.

Inference:
- UTC-day cluster bootstrap, 4,000 resamples, for each family's paired event-control mean difference.
- Benjamini-Hochberg adjustment across the four preregistered family comparisons that have estimable samples.
- No post-hoc family, threshold or cost selection.
- Report event counts, matched coverage and date-cluster counts with every estimate.

## Decision gate

No strategy promotion from this diagnostic. A family may proceed only if matched coverage is adequate, the paired net effect is positive with uncertainty not spanning zero after multiplicity correction, and raw-bps / first-passage diagnostics are consistent. Even then, it is only eligible for a separate non-overlapping executable bid/ask replay with structural invalidation and dynamic exits.

## Known exclusions

This run does not join hourly OI, account ratios, top-trader ratios or taker volume. Those fields require a separate coverage-aware join beginning no earlier than their actual October 13 start and with a conservative one-hour lag. It does not identify institutions, retail traders, actual stops, liquidation events, cancellations or intent. Aggregate depth is not order-level data.
