# EXP-0053 — indicator signal-transition results and audit

**Decision: close as diagnostic only. No strategy edge promoted.**  
Workflow: [50623357085](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50623357085)  
Artifact: [17364961685](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50623357085/artifacts/17364961685)  
Artifact SHA-256: `3a582a8e5ac72ab0bc6090721bf0bdfd87b999219fa6a45aefe423d9fe895f7e`  
Input: EXP-0020 indicator panel artifact 16876401106. Corrected code commit: `41e2148bbf32bbfeeb18498b4cd82988c520b2f2`.

## Execution and coverage

The corrected workflow completed every step successfully. It reused the existing 8,800-row October 5m panel; no raw archive rebuild was needed. The frozen 14 transition definitions produced 3,466 de-duplicated events and 25,442 event/control outcome rows. The summary contains 224 family × side × horizon × split cells. The script applied Benjamini–Hochberg correction across those 224 cells; 156 have q < .05. That large count must not be mistaken for 156 independent discoveries: families, horizons, sides and event windows are related.

## What the measurements show

The clearest development-period standout was RSI(14) crossing down through 30, measured as a long outcome:
- Oct 1–20, 15m: 43 events, mean +5.91 bps, median +5.81 bps, 60.5% positive; paired event-minus-control +20.57 bps (day-cluster interval +10.03 to +34.01; q=.0078).
- Oct 1–20, 30m: 43 events, mean +6.00 bps, median +4.78 bps, 62.8% positive; paired difference +20.68 bps (interval +7.39 to +26.82; q=.0023).
- Oct 1–20, 180m: 40 events, mean +25.24 bps, median +24.13 bps, 70.0% positive; paired difference +21.50 bps (interval +11.11 to +30.90; q=.0016).

But this did **not** carry into the previously inspected Oct 21–31 slice. For the same RSI oversold-cross long at 180m, 25 events averaged -15.33 bps, median -4.71 bps, with 48.0% positive; the paired difference was +3.50 bps with interval -8.81 to +36.07 and q=.377. This is a material instability, not a candidate to tune.

Other examples reinforce the distinction between relative and standalone outcomes:
- Stochastic oversold-cross long at 180m: development mean +3.25 bps (n=245), but Oct 21–31 mean -1.29 bps (n=145). Paired differences were positive in both slices, but standalone returns were small and did not establish a robust trade.
- Bollinger lower-band break long at 180m: development mean +6.79 bps (n=96), versus -5.07 bps in Oct 21–31 (n=55). The result changes sign.
- MACD bullish zero-cross long outcomes were negative in both slices at 30m (-0.82 and -5.24 bps) and 60m (-1.39 and -2.35 bps). Their event-minus-control differences were also negative. This is inconsistent with blindly buying the bullish cross.
- Many other statistically significant paired differences arise because matched control outcomes were worse; a positive paired difference does not make the event itself profitable.

All returns above inherit EXP-0020's approximate spread-crossing plus 2bps stress convention. They are not verified order-level fills or a complete trade simulation.

## Audit limitations discovered after execution

The study is useful as a broad diagnostic screen, but its matched comparisons cannot support causal claims about crowd behaviour:
1. **Control windows are not disjoint.** The code selects controls at least 10 minutes from an event but does not require their 15–180m forward outcome windows to avoid the event window or other event windows. A control's future path can therefore overlap the event being studied.
2. **Control timestamps are not retained in the outcome file.** Only the average control return and control count are stored. We cannot retrospectively audit whether selected controls were before or after the event, how often controls were reused, or the extent of forward-window overlap.
3. **Control reuse is allowed.** Date clustering helps with common daily shocks but does not repair overlapping event/control paths or turn the comparison into a clean counterfactual.
4. **The confidence interval estimand is not identical to the reported event-weighted mean.** Bootstrap intervals are formed from equal-weight daily mean differences, while the summary paired difference is event-weighted. The interval should be read as a diagnostic day-level estimate, not as a confidence interval for every displayed weighted mean.
5. **October 21–31 is not pristine out-of-sample data.** It was previously inspected. November remains sealed and was not used.
6. A 5m indicator crossing is only a proxy for a level some traders may watch. It does not establish who watched it, who acted, their intent, stop placement, or liquidation behaviour.

These limitations mean the low q-values are not enough to establish a participant reaction or causal effect. A full redesign with disjoint windows and retained control timestamps would be a new experiment, not a reason to tune this one. Given the unstable standalone results and the project's need to move beyond repeated screens, **do not rerun EXP-0053 or create threshold/period variants**.

## Research conclusion

The October evidence does not justify using RSI, Stochastic, MACD or Bollinger transitions as standalone entries. The most attractive RSI oversold long result is unstable across the two October slices. MACD bullish-cross longs were consistently weak in the tested horizons. These are observations about aggregate price paths, not proof of indicator-following participants or institutional behaviour.

**No strategy candidate is promoted.** Close EXP-0053 and move to a materially different market-mechanism question using already-built artifacts. Do not touch November until a complete rule is frozen for validation.

## Reproducibility

Artifact files: `metadata.json`, `signal_events.csv`, `matched_event_control_outcomes.csv`, `skipped_events.csv`, and `summary.csv`.  
Script: `scripts/analyze_exp0053_indicator_signal_behaviour.py`.  
Preregistration: `EXP-0053-PREREGISTRATION.md`.
