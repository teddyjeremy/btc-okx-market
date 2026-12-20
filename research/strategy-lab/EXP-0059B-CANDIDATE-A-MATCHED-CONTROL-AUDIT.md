# EXP-0059B — Candidate A matched-control audit

**Status: corrected paired calculations recovered from the raw ledger; reporting-code fix rerun in progress. No strategy promotion.**

- Original corrected-design workflow: [50673200095](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50673200095), artifact [17384563594](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50673200095#artifacts).
- Reporting-code fix: commit `eb43a8dfc7ce26ac3cbb73a8de3ed65757666122`.
- Reproduction workflow triggered by that commit: [50673975031](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50673975031).
- Raw matched ledger: 17 candidate/control pairs across 14 UTC dates. Each candidate and control has 15/30/60-minute observed one-second midpoint outcomes. The global 60-minute interval-overlap assertion passed.

## Design

Candidate A is the frozen long deep-pullback condition: completed 1h downtrend, middle 1h volatility, and completed 5m six-bar momentum at or below the frozen development q20 (−13.5765bps). Controls are same-regime observations with six-bar momentum above q20 and at/below the frozen q40 (−3.1907bps). Matching is one-to-one, without replacement, within the same UTC date and six-hour block, using lagged 1h trend/volatility, spread, realised volatility, flow imbalance and depth features. Standardised distance must be <=2.5. Candidate/control forward 60-minute windows are globally disjoint.

Thresholds were estimated on October 1–20 only. October 21–31 has already been inspected and is not pristine out-of-sample data.

## Reporting bug and correction

The first workflow completed successfully, and its raw `matched_outcomes.csv` contains the 102 expected rows (17 pairs × 2 roles × 3 horizons). However, the summary pivot incorrectly included `hour` as an index key. Candidate and control observations can be in different hours while remaining in the same six-hour block, so this split each pair into two incomplete rows. The summary therefore reported doubled pair counts and blank paired differences / confidence intervals. **Those summary fields are invalid and must not be cited.**

The raw matched ledger was independently re-pivoted using `pair_id`, date and horizon only. The script was corrected in commit `eb43a8dfc7ce26ac3cbb73a8de3ed65757666122`; the workflow triggered by that commit is [50673975031](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50673975031). The corrected workflow must pass before its regenerated summary is considered canonical.

## Recomputed paired midpoint outcomes

All values are basis points. Differences are candidate A minus its matched control. Negative MAE differences mean the candidate experienced a deeper adverse excursion.

| Horizon | Metric | Candidate mean | Control mean | Paired difference | Date-cluster bootstrap 95% interval |
|---:|---|---:|---:|---:|---:|
| 15m | MFE | 8.55 | 12.90 | −4.36 | [−13.93, +3.54] |
| 15m | MAE | −23.36 | −15.65 | −7.71 | [−23.75, +4.74] |
| 15m | Close | −11.31 | +2.68 | −13.98 | [−36.38, +1.90] |
| 30m | MFE | 14.66 | 22.25 | −7.59 | [−21.51, +2.64] |
| 30m | MAE | −27.99 | −19.01 | −8.98 | [−25.28, +4.03] |
| 30m | Close | −3.37 | +8.36 | −11.73 | [−32.64, +4.26] |
| 60m | MFE | 23.59 | 28.60 | −5.01 | [−20.32, +7.74] |
| 60m | MAE | −40.48 | −20.58 | −19.90 | [−35.56, −4.44] |
| 60m | Close | −8.61 | +8.99 | −17.60 | [−38.88, +5.40] |

## Interpretation and decision

In this small matched sample, Candidate A did **not** outperform near-threshold controls. Its mean favourable excursion was lower at every horizon; its mean close was negative at every horizon while controls were positive. The 60-minute adverse excursion was materially worse for Candidate A, with the unadjusted date-cluster interval below zero. The other eight intervals include zero. There are only 17 pairs and nine descriptive comparisons; residual confounding and greedy matching remain. The interval result is not a multiplicity-adjusted confirmatory test.

These are midpoint path outcomes, not executable fills or net P&L. They omit spread-crossing execution, actual account fees, funding, queue position, latency, partial fills, market impact and adverse selection. There is no direct historical liquidation feed and no participant identity. The study cannot distinguish short covering, liquidation exhaustion, passive absorption or ordinary mean reversion.

**Decision: do not promote Candidate A.** The earlier small replay's positive mean does not establish incremental value over matched observations, and this comparison points in the opposite direction. Do not tune the q20/q40 thresholds or matching after seeing these results. Candidate A remains research-only; no long or short bot rule is approved. Next research should move to a distinct, preregistered market mechanism or a genuinely untouched period with complete source QA—not another Candidate A parameter variation.
