# EXP-0044 — October candidate first-passage replay

**Status:** completed successfully. Workflow [50099223400](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50099223400); artifact 17137069170.  
**Input:** same causal candidate universe as EXP-0043, source run 49125652559.  
**Purpose:** replace the misleading question “did price ever reach 2R?” with the sequential question “did the target occur before the stop?”

## Method and coverage

For each EXP-0043 event, the replay measures first passage to target thresholds 1R, 2R and 3R against stop thresholds 1R, 1.5R and 2R, over 15m, 30m, 60m, 120m and 180m horizons. It records target-first, stop-first, neither and same-second ambiguous outcomes. Same-second ties are not assigned a favourable order because one-second midpoint samples cannot resolve intrasecond sequencing.

- 2,892 candidate events from the EXP-0043 catalogue.
- 129,924 event/configuration/horizon outcome rows.
- 270 family/configuration/horizon summary rows.
- Daily counts retained across all 31 October dates.
- Artifact files: event CSV/Parquet, family summary CSV, daily counts CSV, and coverage/method JSON.

## Main result: 2R target versus 2R stop

At 60 minutes:

| Candidate family | n | Target first | Stop first | Neither |
|---|---:|---:|---:|---:|
| 12-bar high rejection short | 538 | 48.0% | 45.0% | 7.1% |
| 12-bar low rejection long | 572 | 41.1% | 50.0% | 8.9% |
| 12-bar range breakdown short | 461 | 7.2% | 2.4% | 90.5% |
| 12-bar range breakout long | 449 | 4.9% | 4.5% | 90.6% |
| Range-expansion context long | 467 | 14.8% | 9.4% | 75.8% |
| Range-expansion context short | 402 | 10.0% | 11.2% | 78.9% |

The rejection candidates look much less compelling after barrier ordering than the EXP-0043 MFE reach rates suggested. High-rejection shorts are the strongest candidate family so far, but their 60m 2R/2R target-first advantage over stop-first is only +2.97 percentage points. A date-cluster bootstrap over 31 daily clusters gives a 95% interval of [-4.02%, +10.00%], so this is not statistically persuasive. Low-rejection longs have a -8.92 percentage-point target-minus-stop incidence difference, with 95% date-cluster interval [-17.30%, +0.19%].

For context, the high-rejection short 2R/2R difference remains small at 30m (+5.39%, 95% date-cluster interval [-1.33%, +12.14%]), 120m (+3.16%, [-4.37%, +10.71%]) and 180m (+2.97%, [-4.76%, +10.76%]). The intervals include zero at every horizon.

Breakout and breakdown candidates rarely reach either barrier inside 60m; their large “neither” shares must not be misrepresented as profitable trades. Range-expansion groups also have high neither shares. A barrier that is not reached by the horizon is unresolved, not a win.

## Interpretation

1. **No strategy is promoted.** The high-rejection short is only a follow-up candidate, not an established edge.
2. A high target-first *share* does not guarantee positive expectancy. For example, a 1R target paired with a 2R stop needs a much higher win frequency than a 2R target paired with a 2R stop. Barrier incidence must be converted to net trade expectancy under an explicit exit policy.
3. The 2R/2R high-rejection result is near-flat before costs and uncertainty; spread, fees, slippage and adverse selection can readily erase it.
4. EXP-0043's high rejection and low rejection median structural risk was approximately 4bps. Such tight stops make executable bid/ask and latency treatment especially important.
5. The 2,892 signals are not independent trades. Events can overlap in time and share price paths. Date-cluster intervals are more cautious than event-iid standard errors, but do not fully remove overlapping-window dependence or multiple-testing bias.
6. No participant identity or intent can be inferred from these price-only outcomes.

## Limitations

This is one-second midpoint threshold ordering, not executable trading. It does not include bid/ask entry/exit, fees, slippage, impact, queue, partial fills or funding. The structural stop remains the EXP-0043 opposite 12-bar boundary. Same-second ties are explicitly retained as ambiguous (none occurred in this artifact). Results are discovery-only on October, not independent validation.

## Next work

- Reconstruct entry and exit against contemporaneous bid/ask and available order-book depth; stress fees, latency and slippage.
- Purge overlapping event and forward-outcome windows; compare candidates with matched controls.
- Test dynamic invalidation/trailing exits on identical event cohorts, not a fixed time exit.
- Examine high-rejection shorts first, while retaining low-rejection longs as a negative/contrast group.
- Keep November untouched for frozen-rule validation after a rule survives October cost-aware and dependence-aware testing.

See the EXP-0043 first-results audit and EXP-0044 implementation-repair note for the upstream catalogue and the import-path failure that was fixed before this successful run.
