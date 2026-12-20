# EXP-0055 — UTC-hour liquidity and aggressive-flow impact: final results

**Status:** COMPLETE — diagnostic only; no strategy promotion.  
**Run:** [50642262606](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50642262606)  
**Artifact:** [17372507656](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50642262606/artifacts/17372507656)  
**Input:** EXP-0020 panel artifact 16876401106. Instrument: OKX BTC-USDT-SWAP. All times UTC.

## Conclusion

UTC-hour liquidity and activity differ descriptively, but the experiment found **no statistically credible evidence** that the relationship between completed-bar aggressive flow and subsequent 15-minute flow-aligned price movement changes by hour after the frozen controls and multiple-testing correction.

Three of 24 hourly flow slopes were nominally p<0.05 (00, 02 and 12 UTC), but **zero survived Benjamini–Hochberg correction**; the smallest adjusted q-value was 0.2089. Model R-squared was 0.0159. No hour-specific trading edge or time filter is established.

## Execution and coverage

Corrected workflow completed successfully end-to-end: checkout, dependency installation, input download, Python compilation, analysis and artifact upload all passed.

- Input panel: 8,800 five-minute rows.
- Primary development slice (Oct 1–20): 5,400 complete model rows across 20 UTC dates.
- Previously inspected diagnostic slice (Oct 21–31): 2,887 complete rows across 11 dates. This is not independent validation.
- Gaps and missing observations were not imputed or bridged.

## Primary model: Oct 1–20

Pooled OLS of flow-aligned approximate executable-direction 15m return on UTC-hour fixed effects, 24 hour-specific current completed-bar flow-ratio slopes, and one-bar-lagged realised volatility, prior 30m return, spread, bid/ask top-10 depth and ATR. Standard errors are clustered by UTC date. BH correction is across the 24 primary slope tests.

| UTC hour | Flow slope (bps per 1.0 flow-ratio unit) | 95% CI | Raw p | BH q |
|---:|---:|---:|---:|---:|
| 00 | +12.83 | [+3.65, +22.01] | 0.0087 | 0.2089 |
| 02 | +5.62 | [+0.28, +10.96] | 0.0403 | 0.3222 |
| 12 | -10.62 | [-19.43, -1.81] | 0.0207 | 0.2487 |

These three are nominal findings only. None passes the preregistered BH threshold. Adjusted q-values across all hours range from 0.2089 to 0.9207. The model R-squared of 0.0159 indicates low explanatory power.

## Descriptive liquidity and activity

Oct 1–20 hourly medians:

- Median total aggressive flow peaked at 14 UTC (38,052 native quantity units per 5m bar), followed by 15 UTC (26,788) and 13 UTC (26,362). It was lowest at 21 UTC (7,193).
- Median 12-bar realised volatility also peaked at 14 UTC (51.13 bps), then 15 UTC (47.11 bps); it was lowest at 00 UTC (17.81 bps).
- Median displayed bid/ask top-10 depth was lowest at 21 UTC (863/828 native units). Highest median bid and ask depth were both at 11 UTC (1,110/1,034).
- Stored median spread values varied narrowly across hours (approximately 0.0120–0.0121 in the panel's spread_bps field). Do not rescale these values without checking the upstream feature definition.
- Median depth imbalance changed sign by hour but remained small; it does not identify inventory or liquidity-provider intent.

The 13–16 UTC period was more active and volatile in this sample. That does not mean aggressive flow was more predictive then: the interaction test did not survive multiple-testing correction. Activity is not automatically opportunity.

## Interpretation and limitations

Supported: time-of-day activity/volatility variation; some hourly variation in displayed top-10 depth; no robust hourly change in flow impact after the frozen controls.

Not supported: institutional or market-maker identification, player intent, manipulation claims, a profitable hour, or any entry/stop/target/exit rule. UTC-hour buckets do not identify sessions or participants.

The inherited +2bps stress outcome is not order-level net P&L. Separate fees, queue position, latency, depth-walk impact and partial fills are omitted. The Oct 21–31 results are diagnostic only and not an untouched holdout.

## Decision and next step

**Close EXP-0055 as a descriptive microstructure study. No hour filter or strategy is promoted. Do not tune thresholds or rerun this same October hypothesis.**

Carry forward only the descriptive observation that 13–16 UTC had higher median flow and realised volatility. A distinct follow-up may test whether comparable aggressive flow produces different price progress and opposing-depth depletion across hours, matched on prior volatility and depth. That is an effort-versus-progress mechanism, not a continuation of this failed hour-prediction test; preregister event support and controls before inspecting outcomes. November remains sealed.

## Reproducibility

- Script: scripts/analyze_exp0055_hourly_study.py
- Workflow: .github/workflows/exp0055-hourly-study.yml
- Preregistration: EXP-0055-PREREGISTRATION.md
- Outputs: hourly_flow_impact_slopes.csv, hourly_liquidity_descriptives.csv, metadata.json
- Run commit: 868d31f130efb85f3271fe64e267f8ffeefbac66
