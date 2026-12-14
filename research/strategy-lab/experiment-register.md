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
| EXP-0003 | Multi-timeframe contribution to a 5-minute setup | Compare a development-quantile 5-minute momentum baseline with 1-minute path/flow confirmation, completed 15-minute alignment, completed 1-hour alignment and combinations | Long and short tested separately | Decision only after 5-minute close; entry reference is next interval's first-second midpoint | Fixed-horizon diagnostic outcomes only; no stop/target or fill claim | October 1–20 | October 21–31 (previously inspected; not pristine holdout) | Pending workflow artifact | Gross midpoint directional outcome only; net expectancy not yet measured | Diagnostic ratio only | Not applicable | Discovery/ablation only; keep no timeframe unless it adds robust value and survives full trade replay |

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
