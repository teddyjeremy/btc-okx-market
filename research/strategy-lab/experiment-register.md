# Strategy Experiment Register

This register is the audit trail for every strategy experiment. Add a row for every run, including failed and rejected candidates. Never overwrite an earlier result; create a new experiment ID/version when a rule or parameter changes.

## Current strategy status

- Strategy version: **V0.0 — no validated trading rules**
- Primary chart: **5-minute**
- Intended holding range: **approximately 1 minute to 3 hours**
- Long rules: not yet validated
- Short rules: not yet validated
- Live bot: not authorised; wait until a complete strategy specification has passed validation
- First flow replay: diagnostic only; maximum 60-second time exit; does not meet the strategy timeframe

## Experiment log

| Experiment ID | Research question / data finding | Candidate rule and exact definition | Direction | Entry and execution assumptions | Stop / target / exit | Development period | Validation period | Trades | Net expectancy | Profit factor | Max drawdown | Decision |
|---|---|---|---|---|---|---|---|---:|---:|---:|---:|---|
| EXP-0001 | Q3 persistent-flow measurements | Three directional-flow definitions; next-second entry; fixed time exits up to 60 seconds | Long / short / combined | Next observed second; observed spread crossing; extra cost sensitivities | 5s, 10s, 30s, 60s time exits; no stop/target | October 1–20 | October 21–31 (previously inspected; not pristine holdout) | See run 49306133956 artifact | Not established after all costs | See artifact | See artifact | Diagnostic only; not a 5-minute strategy test |
| EXP-0002 | 5-minute market-structure and order-flow discovery | Completed 5-minute bars; scan predeclared feature quantiles against forward returns from 1 minute to 3 hours | Long and short outcomes reported separately | Signal at completed 5-minute close; next-interval first-second midpoint reference; not guaranteed fill | Forward outcome scan only; no stop/target claims | October 1–20 | October 21–31 (previously inspected; not pristine holdout) | Pending corrected workflow artifact | Not yet measured as complete trades | Not applicable | Not applicable | Discovery only; candidate rules require a separate complete-trade replay |
| EXP-0003 | Initial multi-timeframe contribution to a 5-minute setup | Compare a development-quantile 5-minute momentum baseline with 1-minute price-path confirmation, completed 15-minute alignment, completed 1-hour alignment and combinations | Long and short tested separately | Decision after completed 5-minute close; next interval first-second midpoint reference | Fixed-horizon diagnostic outcomes only; no stop/target or fill claim | October 1–20 | October 21–31 (previously inspected; not pristine holdout) | 2,295 baseline signals per side in development; 1,227 long / 1,346 short in later segment at 180m | Gross only. Short baseline 180m: -0.450 bps development vs +7.969 bps later segment; 15m alignment later +9.804 bps, but no stable cross-period confirmation | Gross gain/loss diagnostic only; short 180m later 1.405 baseline / 1.540 with 15m alignment | Not applicable | Not promoted. Strong regime dependence; later segment is not pristine holdout; overlapping fixed-horizon outcomes and no execution costs. See run 49320082810 artifact and multi-timeframe-discovery-EXP-0003.md | 
| EXP-0005 | Does the 5m signal change by completed 1h trend/volatility regime, and does completed 1m confirmation add value? | Nine 1h trend/volatility regimes; development-frozen 5m momentum quintiles; 1m path, consistency and flow ablations; 4 candidates carried to complete trade replay | Long and short separately | Completed 5m signal; next exact observed second; regime and momentum thresholds learned on Oct 1–20 only | Discovery phase: forward midpoint outcomes only; full spread-crossing stop/target/time replay is EXP-0006 | October 1–20 | October 21–31 (previously inspected; not pristine holdout) | 8,807 eligible 5m observations; 10,612 conditional outcome rows | Several specific regime/momentum combinations positive in both periods, but midpoint gross only; examples include downtrend/mid-vol long Q1 60m (+12.79/+7.01 bps) and range/mid-vol short Q4 180m (+7.45/+5.42 bps) | Gross midpoint PF only; candidate examples 3.43/1.63 and 1.43/1.36 respectively | Not applicable | No promotion. Later segment was already inspected; overlapping horizons, multiple testing and no execution costs. See multi-timeframe-regime-discovery-EXP-0005.md and run 49324575052 |
| EXP-0004 | Expanded multi-timeframe flow/structure ablation (exploratory follow-up to EXP-0003) | Add 1-minute flow alignment and path consistency thresholds, 15-minute/1-hour multi-period trend alignment, and combined flow-plus-trend filters | Long and short tested separately | Same completed-5m decision and next-interval midpoint reference | Fixed-horizon diagnostics only | October 1–20 | October 21–31 (previously inspected; not pristine holdout) | Run 49320560223 completed; 660 filter/direction/split/horizon rows | Later short trend filters reached +10.038 bps (15m trend) and +10.180 bps (1h trend) at 180m, but development-period results were negative; long combinations remained near/below zero | Gross diagnostic only; later short ratios 1.518 / 1.473 respectively | Not applicable | No promotion. Strong period dependence and multiple-testing risk; see multi-timeframe-ablation-EXP-0004.md. Requires fresh unseen data and realistic full-trade replay |

## Required fields for each new experiment

Record:

1. Experiment ID, date, code commit and workflow run.
2. Original research question and exact empirical finding motivating the test.
3. Data sources, exact UTC coverage, exclusions and missingness.
4. Exact 5-minute setup definition, including every condition and lookback.
5. Long and short rules separately.
6. Any 1-minute / 15-minute / 1-hour inputs and an ablation test showing whether each adds value.
7. Signal time, candle-close availability, entry time, delay, order type, fill and price assumptions.
8. Initial stop, target, trailing stop, partial exit, early exit and maximum holding time.
9. Fees, spread, slippage, funding and stress-cost scenarios.
10. All metrics listed in `README.md`, not just the best-performing result.
11. Chronological split, parameter sensitivity, benchmark comparison and robustness checks.
12. Decision: reject, investigate, candidate, or validated; include the evidence and reason.

## Promotion rule

A rule can move from candidate to validated only after it demonstrates positive net expectancy under realistic costs, acceptable drawdown, adequate trade count, stability across time/regimes, parameter robustness and positive chronological out-of-sample performance. If no genuinely untouched period exists, label it provisional and collect later data. Never label a candidate as an edge merely because it has positive historical gross returns.
