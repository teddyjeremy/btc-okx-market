# EXP-0053 — indicator signal-transition behaviour

**Status: CLOSED — diagnostic only; no strategy edge promoted.** Corrected successful workflow [50623357085](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50623357085); results and post-run audit: [EXP-0053 results](EXP-0053-INDICATOR-SIGNAL-RESULTS-50623357085.md). Do not tune thresholds, periods or exits from this study.
**Input:** completed EXP-0020 indicator panel artifact 16876401106.
**Discovery window:** October 2026 only. October 21–31 was previously inspected, not pristine OOS. November remains sealed.
**Instrument:** OKX BTC-USDT-SWAP. Primary decision timeframe: completed 5m bars.

## Question

When conventional indicator-following signals transition, does subsequent market behaviour show continuation, reversal, or no unusual response relative to ordinary bars with similar pre-event conditions? The purpose is to study possible crowd behaviour, not to recommend blindly trading indicator signals.

## Frozen event families

Use only completed 5m indicator values from the existing EXP-0020 causal panel. One transition per family is de-duplicated for 30 minutes.

- RSI(14): entry into overbought (cross up 70), entry into oversold (cross down 30), exit below 70, exit above 30.
- Stochastic %K(14): cross up/down 80/20 and exit back across 80/20.
- MACD histogram (12,26,9): zero-line cross up/down.
- Bollinger %B (20,2): upper/lower band break and re-entry across 1/0.

No alternative periods or thresholds were tested.

## Controls and outcomes

For each event, the script selected up to three non-event bars from the same UTC date and same 30-minute time bucket, at least 10 minutes from the event, using lagged volatility, prior return, spread, bid/ask depth and ATR. Both long and short approximate executable-direction outcomes were measured at 15, 30, 60 and 180 minutes. The inherited EXP-0020 outcome convention approximates spread crossing plus 2bps stress; it is not a true fill simulation.

## Final interpretation

- The corrected workflow used 8,800 panel rows, generated 3,466 de-duplicated events and 25,442 outcome rows.
- RSI oversold-cross long results looked strong in Oct 1–20 (n=40 at 180m; mean +25.24bps, 70% positive) but reversed in the previously inspected Oct 21–31 slice (n=25; mean -15.33bps, 48% positive). This is unstable.
- Stochastic oversold-cross long and Bollinger lower-break long results also weakened or reversed in the later October slice.
- MACD bullish-cross long outcomes were negative in both slices at 30m and 60m.
- Positive event-minus-control differences often coexisted with negative standalone event returns; relative advantage is not an edge.

## Post-run audit limitations

- Control forward windows were not required to be disjoint from event windows or one another. They can overlap and contaminate the comparison.
- Control timestamps were not retained, preventing retrospective audit of before/after timing and reuse.
- Controls may be reused; day clustering does not fix overlapping paths or create a causal counterfactual.
- Confidence intervals use equal-weight daily means, while displayed paired differences are event-weighted.
- October 21–31 was previously inspected; November was not used.
- Indicator transitions are only candidate watched-level proxies. No trader identity, intent, stop placement, liquidation or institutional activity can be inferred.

The low BH q-values do not overcome these design limitations. The results are descriptive diagnostics, not causal evidence. **Decision: close this experiment; no strategy promotion and no threshold/period variants.** Any redesigned matched event study would be a new preregistered experiment and should only be justified by a distinct research question.

## Files

- Script: `scripts/analyze_exp0053_indicator_signal_behaviour.py`
- Workflow: `.github/workflows/exp0053-indicator-signal-behaviour.yml`
- Results: [EXP-0053 results and audit](EXP-0053-INDICATOR-SIGNAL-RESULTS-50623357085.md)
- Successful artifact: [17364961685](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50623357085/artifacts/17364961685)
