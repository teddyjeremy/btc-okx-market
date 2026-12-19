# EXP-0051 — delayed-entry breakdown acceptance and flow-persistence replay

**Status: CLOSED — no edge established.** Corrected workflow [50508556186](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50508556186) completed. Final audit: [EXP-0051 results](EXP-0051-DELAYED-ENTRY-FINAL-AUDIT.md). The standalone closed-trade mean is -0.31bps at the primary costs with a day-cluster interval spanning zero; the raw script included one censored path as realized P&L, and its control exclusion bug yielded zero matched controls. Do not tune or promote this family. Code: [analyze_exp0051_delayed_entry.py](../../scripts/analyze_exp0051_delayed_entry.py); workflow: [exp0051-delayed-entry.yml](../../.github/workflows/exp0051-delayed-entry.yml).  
**Discovery window:** October 2026 only. November remains sealed.  
**Inputs:** Q3 one-second liquidity-enriched panel (run 49487211487), frozen EXP-0043 event catalogue (run 50090643372), EXP-0049 source-0 flow output (run 50501939918), and EXP-0050 de-overlapped event/control design (run 50504593488).

## Why this test

EXP-0050 found that frozen breakdown shorts outperformed same-day/same-direction/same-volatility controls by +16.41bps on a 60-minute terminal comparison, but their own mean net outcome was slightly negative and only 21.6% reached the 1R target first. A post-hoc slice found the most promising relative cell was a breakdown that remained beyond its broken reference at +30 seconds while same-direction source-0 sell flow persisted (n=63; paired difference +20.23bps). That slice was not preregistered and measured its original 60-minute outcome from the event time, not from the time the confirmation became observable. It is not tradable evidence.

EXP-0051 tests the actual causal ordering required for a strategy: **observe confirmation first, enter afterward, then measure only the path after entry.**

## Frozen candidate signal

Use only the frozen 12-bar range-breakdown short family. Do not tune event thresholds.

At event close (t_0), define the candidate confirmation at (t_0+30s):
1. Directional distance from the original broken reference remains positive for the short direction (price remains below the reference).
2. Net source-0 aggressive trade flow over ((t_0,t_0+30s]), signed in the short direction, remains positive (sell flow persists).
3. The reference and flow observations must both be complete at the confirmation timestamp. Missing data is not zero.

No long/breakout or rejection families are included in the primary hypothesis. Breakout may be retained as a descriptive comparator only, not used to select or tune the short setup.

## Entry and path measurement

- Decision time is (t_0+30s). No price movement before this timestamp contributes to the trade outcome.
- Enter short at the first available executable bid at or after decision time. If exact bid/ask quotes are not present in the panel, reconstruct a quote from midpoint and spread in consistent units: bid = mid × (1 − spread_bps/20,000), ask = mid × (1 + spread_bps/20,000). Explicitly label it a quote approximation; do not describe it as an exchange fill.
- Exit-side buy prices use ask (or the same explicitly labelled quote approximation).
- Include 1bp/side fee and 1bp/side slippage in the primary cost assumption; also report 0, 1 and 2bps/side slippage sensitivity without selecting the best case.
- Initial structural invalidation is a reclaim of the broken reference plus a buffer equal to max(two ticks, two observed spreads) at decision time. Report initial risk in bps; exclude no event silently. If initial risk is non-positive or exceeds 100bps, flag and report separately rather than changing the threshold after seeing outcomes.
- Primary target is +3R. A protective trailing stop activates after +1R and trails the best favourable price by 1R. Structural invalidation remains active until the trail tightens it. This is one frozen dynamic exit, not a parameter grid.
- Use a 3-hour observation horizon only as right-censoring. Do not force-close at 3h and call that a strategy exit; report still-open/censored paths separately.
- Report target-first, structural-stop-first, trail-stop, still-open, MFE/MAE raw bps and R, holding time, spread/cost components and daily clusters.

## Controls and inference

- Preserve EXP-0050's one-event-per-family-per-3h event de-overlap.
- Candidate and control decision timestamps must be aligned at +30s; controls must be same UTC date, direction, completed-prior-5m volatility quintile and within ±120m.
- Exclude control forward windows overlapping any original same-family breakdown event or retained event window; selected controls remain 60m apart.
- Match on pre-decision source-0 flow, pre-decision return and spread only; never match on post-decision outcomes.
- Report candidate-signal coverage, eligible control counts and match distances before performance.
- Primary inference is candidate-vs-matched-control mean net return from the decision timestamp, with UTC-day cluster bootstrap (8,000 resamples) and BH correction across the single primary family test plus predeclared cost-sensitivity checks reported separately.
- Also report candidate standalone net expectancy and first-passage ordering. A positive paired difference is insufficient if the candidate's own post-entry net expectancy is not positive.
- No threshold or exit tuning after observing October outcomes. No November data in discovery.

## Decision gate

A result may proceed to a second independent strategy replay only if:
1. Candidate coverage is adequate and not concentrated in a few dates.
2. Candidate standalone mean net expectancy is positive after spread, fee and slippage, with a UTC-day cluster interval that does not span zero.
3. Target-first / trail-stop ordering is materially better than structural-stop-first and the matched controls.
4. The effect is not driven by one or two outlier trades or one volatility quintile.
5. Results survive the preregistered cost sensitivity.

Otherwise record no edge and stop this family. No live trading or bot implementation from this diagnostic.

## Interpretation limits

Source-0 trades are public aggregate aggressive-flow prints; displayed depth is aggregate and does not identify order owners. The study cannot identify institutions or prove stop hunting, liquidation, cancellations or intent. The candidate is a measurable market-data sequence, not a participant identity.
