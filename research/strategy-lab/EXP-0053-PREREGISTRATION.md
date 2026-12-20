# EXP-0053 — indicator signal-transition behaviour

**Status:** frozen; workflow run [50623262495](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50623262495) pending at preregistration time. Do not tune after outcomes.
**Input:** completed EXP-0020 indicator panel artifact 16876401106 (not a new data rebuild).
**Discovery window:** October 2026 only. October 21–31 is previously inspected, not pristine OOS. November remains sealed.
**Instrument:** OKX BTC-USDT-SWAP. Primary decision timeframe: completed 5m bars.

## Question

When conventional indicator-following signals transition, does subsequent market behaviour show continuation, reversal, or no unusual response relative to ordinary bars with similar pre-event conditions? The purpose is to study possible crowd behaviour, not to recommend blindly trading indicator signals.

## Frozen event families

Use only completed 5m indicator values from the existing EXP-0020 causal panel. One transition per family is de-duplicated for 30 minutes.

- RSI(14): entry into overbought (cross up 70), entry into oversold (cross down 30), exit below 70, exit above 30.
- Stochastic %K(14): cross up/down 80/20 and exit back across 80/20.
- MACD histogram (12,26,9): zero-line cross up/down.
- Bollinger %B (20,2): upper/lower band break and re-entry across 1/0.

No alternative periods or thresholds are tested.

## Controls

For each event, select up to three non-event bars from the same UTC date and same 30-minute time bucket, at least 10 minutes from the event and with no frozen indicator transition. Nearest controls are selected using lagged (prior completed 5m bar) realised volatility, prior return, spread, bid/ask depth and ATR. Outcomes and event-bar features are not used to select controls. Report event support, matched support and active dates. Controls may be reused; inference is clustered by UTC date and is diagnostic, not a portfolio simulation.

## Outcomes

For each event and matched control, compare both long and short approximate executable-direction returns at 15, 30, 60 and 180 minutes. The inherited EXP-0020 outcome convention approximates spread crossing plus 2bps stress; it is not a true fill simulation. Report event standalone mean/median and win rate as well as paired event-minus-control difference. Apply day-cluster bootstrap intervals and Benjamini-Hochberg correction across event-family × side × horizon × chronological-split comparisons.

## Interpretation gates

- A signal's textbook interpretation (e.g. overbought means short) is not assumed. Long and short outcomes are both reported.
- A positive paired difference is not a tradable edge if the event group's standalone net expectancy is negative.
- A signal transition is only a candidate watched-signal proxy; it does not prove any participant used the indicator.
- No individual, institution, stop placement or liquidation identity is inferred.
- No strategy promotion from this event study. Any surviving mechanism requires a separate frozen, non-overlapping executable replay with structural invalidation, dynamic exits and full cost sensitivity on new data.
- If event/control support is inadequate or no stable effect survives correction, record the negative result and move to a different research family. No threshold tweaking.

## Files

- Script: scripts/analyze_exp0053_indicator_signal_behaviour.py
- Workflow: .github/workflows/exp0053-indicator-signal-behaviour.yml
- Output artifact: exp0053-indicator-signal-behaviour-<run_id>