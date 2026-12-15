# EXP-0018 — Frozen short candidate: non-overlapping execution replay

**Workflow:** [49524446609](https://github.com/teddyjeremy/btc-okx-market/actions/runs/49524446609)  
**Commit:** `5cf2abd077106fa1c5a38679a1bb0fa170ef75c1`  
**Artifact:** `exp0018-candidate-short-replay-49524446609` (artifact ID `16870737340`)  
**Status:** Completed successfully; **candidate not promoted**.

## 1. What this experiment was meant to answer

EXP-0017 found one conditional short-side research lead in fixed-horizon outcome tests:

- completed-5m-derived one-hour realised volatility between the development Q25 and Q75 thresholds: **16.2692–36.9648 bps**;
- completed-5m-derived four-hour return above its development Q75 threshold: **+32.0895 bps**;
- short after the completed 5m bar.

That screen showed +1.60 bps at 60 minutes in development and +6.10 bps in the later October segment. But those were overlapping fixed-horizon outcomes, not a realistic sequence of trades. EXP-0018 froze the thresholds and asked the harder question: does the idea survive one-position-at-a-time replay, spread crossing, a two-basis-point round-trip stress, fee sensitivity, and stop/target alternatives?

This is a test of the exact frozen candidate, not a search for new thresholds.

## 2. Data, timing and execution assumptions

The workflow successfully downloaded the EXP-0007 one-second joined market/book source and the EXP-0014 full-market 5m panel. The panel signal is evaluated only after the 5m bar has closed. The entry is the first observed one-second book snapshot strictly after that close. The replay short sells at an estimated bid and covers at an estimated ask.

- Entry delay in the generated ledger: **1 second for every trade**.
- Each configuration allows only one open trade at a time. A new signal is ignored until the previous trade has exited.
- Time exits tested: 30, 60, 90, 120 and 180 minutes.
- Candidate stop/target tests: 20/30, 30/45 and 40/60 bps, with a 60-minute maximum holding time.
- The reported net results subtract the observed entry/exit spread crossing, an additional **2 bps round-trip stress**, and then fee sensitivities of 0, 1 or 2 bps **per side**.
- Funding cashflows are excluded. The fee scenarios are not a claim about the user's actual OKX fee tier.
- Top-10 opposing depth and 1/5/10-contract depth shares are diagnostics only. They are not a full depth-based VWAP, market-impact or partial-fill simulation.

The chronological split is October 1–20 for development and October 21–31 for the later segment. The latter was already inspected in previous research and is **not an untouched out-of-sample period**.

The artifact contains 2,758 trade-ledger rows across configurations, 84 summary rows across fee scenarios, and daily performance records. The main candidate produced 139 development / 87 later trades at 30 minutes, 93 / 58 at 60 minutes, 70 / 45 at 90 minutes, 60 / 41 at 120 minutes, and 51 / 31 at 180 minutes. Counts fall with longer horizons because the replay prevents overlapping positions.

## 3. The central result: the volatility filter did not survive convincingly

The most important comparison is not simply whether the candidate made money. It is whether its extra middle-volatility condition improved on the simpler four-hour-up condition.

### 60-minute time exit, after spread crossing and 2 bps extra round-trip stress

| Rule | Period | Trades | Mean net bps | Median bps | Win rate | Profit factor |
|---|---|---:|---:|---:|---:|---:|
| Middle-vol + 4h-up candidate | Dev | 93 | +1.23 | -0.30 | 49.5% | 1.12 |
| Middle-vol + 4h-up candidate | Later* | 58 | +5.03 | +6.34 | 60.3% | 1.63 |
| 4h-up only | Dev | 141 | +4.80 | +2.46 | 53.2% | 1.45 |
| 4h-up only | Later* | 76 | +3.40 | +5.93 | 59.2% | 1.31 |
| Every 5m close (unfiltered) | Dev | 380 | -2.14 | -3.58 | 43.4% | 0.82 |
| Every 5m close (unfiltered) | Later* | 203 | +1.70 | +0.15 | 51.2% | 1.15 |

*Later = October 21–31, previously inspected.

The broad four-hour-up condition outperformed the frozen middle-volatility candidate in development: +4.80 versus +1.23 bps mean, with more trades and a better profit factor. In the later segment the middle-volatility candidate had the higher mean, but this period was already inspected and the result does not establish a genuine holdout advantage.

This is a useful negative result. EXP-0017's conditional screen made the middle-volatility band look important; the non-overlapping replay does not confirm that it improves the simpler four-hour context. It may be filtering out useful trades in development without reliably improving trade quality.

### Fee sensitivity: 60-minute exits

These figures include spread crossing and the 2 bps extra round-trip stress. The fee column is an additional charge per side.

| Rule / period | 0 bps fee per side | 1 bp per side | 2 bps per side |
|---|---:|---:|---:|
| Candidate — Dev | +1.23 | -0.77 | -2.77 |
| Candidate — Later* | +5.03 | +3.03 | +1.03 |
| 4h-up only — Dev | +4.80 | +2.80 | +0.80 |
| 4h-up only — Later* | +3.40 | +1.40 | -0.60 |

The candidate's development expectancy turns negative with only 1 bp per side of additional fees. The four-hour-up-only version is more resilient in development, although its later segment also turns slightly negative at 2 bps per side. This is why a gross or low-cost positive average is not enough.

### Day-cluster bootstrap uncertainty

I independently recalculated 10,000 bootstrap samples by resampling active UTC dates, keeping all trades from a selected date together. These are 95% intervals for mean trade return, not guarantees and not account-level risk estimates.

| Rule / period | Fee per side | Mean bps | 95% day-bootstrap interval |
|---|---:|---:|---:|
| Candidate 60m — Dev | 0 | +1.23 | [-4.86, +7.04] |
| Candidate 60m — Dev | 1 | -0.77 | [-6.77, +5.13] |
| Candidate 60m — Dev | 2 | -2.77 | [-8.97, +3.18] |
| Candidate 60m — Later* | 0 | +5.03 | [-0.29, +11.02] |
| Candidate 60m — Later* | 1 | +3.03 | [-2.58, +8.95] |
| Candidate 60m — Later* | 2 | +1.03 | [-4.50, +6.97] |
| 4h-up-only 60m — Dev | 0 | +4.80 | [-0.30, +10.83] |
| 4h-up-only 60m — Dev | 1 | +2.80 | [-2.35, +8.78] |
| 4h-up-only 60m — Dev | 2 | +0.80 | [-4.35, +6.94] |
| 4h-up-only 60m — Later* | 0 | +3.40 | [-1.97, +9.37] |
| 4h-up-only 60m — Later* | 1 | +1.40 | [-3.93, +7.20] |
| 4h-up-only 60m — Later* | 2 | -0.60 | [-6.20, +5.24] |

Every interval includes zero. The data do not yet distinguish a repeatable positive mean from sampling variation at this scale.

## 4. What happens at different holding periods?

For the frozen candidate, the mean net return (after spread crossing and 2 bps extra round-trip stress, before additional fee scenarios) changes substantially with the exit horizon:

| Exit | Dev trades | Dev mean | Dev median | Dev PF | Later trades | Later mean | Later median | Later PF |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 30m | 139 | -2.48 | -0.50 | 0.73 | 87 | +3.14 | +0.22 | 1.73 |
| 60m | 93 | +1.23 | -0.30 | 1.12 | 58 | +5.03 | +6.34 | 1.63 |
| 90m | 70 | -2.67 | -4.81 | 0.79 | 45 | +9.11 | +9.50 | 2.35 |
| 120m | 60 | -1.26 | -0.89 | 0.91 | 41 | +9.12 | +8.36 | 1.83 |
| 180m | 51 | +0.05 | +2.35 | 1.00 | 31 | +16.40 | +13.12 | 2.66 |

This is not a stable horizon profile. In development, only the 60-minute average is slightly positive and the 180-minute average is effectively flat. The later segment becomes more positive as the holding period increases, but the 180-minute cell has only 31 later trades and is exposed to large adverse tails. For example, its 10th percentile is -36.42 bps later and -46.86 bps in development, before extra fee scenarios. Longer holding did not rescue the candidate consistently in the development period.

The simpler four-hour-up-only condition has a more coherent development profile: 60m +4.80, 90m +2.83, 120m +7.73 and 180m +8.01 bps. But its bootstrap intervals remain wide and include zero, and it is not a validated strategy. It is a more useful research comparator than the middle-volatility candidate, not a rule to deploy.

## 5. Stop/target tests did not establish a robust exit

All stop/target tests use the frozen middle-volatility + four-hour-up entry condition, a 60-minute maximum hold, and snapshot-level one-second midpoint observations.

| Stop / target | Period | Trades | Mean net bps | Median bps | Win rate | PF |
|---|---|---:|---:|---:|---:|---:|
| 20 / 30 | Dev | 127 | -0.48 | -3.63 | 45.7% | 0.95 |
| 20 / 30 | Later* | 75 | +0.42 | +2.83 | 54.7% | 1.05 |
| 30 / 45 | Dev | 106 | -0.74 | -1.72 | 48.1% | 0.94 |
| 30 / 45 | Later* | 63 | +3.42 | +8.11 | 60.3% | 1.40 |
| 40 / 60 | Dev | 99 | +0.39 | -0.30 | 49.5% | 1.04 |
| 40 / 60 | Later* | 59 | +4.61 | +6.89 | 61.0% | 1.52 |

None of the three settings is convincingly positive in development. All become weaker after additional fees; at 2 bps per side their development means are -4.48, -4.74 and -3.61 bps respectively. The later-segment results are better but not untouched validation. The 20/30 stop/target also shows why a higher win rate is not enough: the development median is -3.63 bps and profit factor is below one.

These are not final stop recommendations. Stop/target triggers are evaluated from observed snapshots. The true intrasecond sequence is unknown, so a candle or snapshot path can miss a stop or target being touched and reversed between observations.

## 6. What the book-depth diagnostics do and do not say

The ledger records visible top-10-level opposing depth at entry and exit, and the share represented by hypothetical 1-, 5- and 10-contract orders. Across the time-exit candidate ledger, the median 10-contract share of entry bid depth was about **1.16%**; the 90th percentile was about **7.38%**, and the 99th percentile about **87.34%**. At the exit ask, the corresponding median was about **1.07%**, 90th percentile **6.80%**, and 99th percentile **130.14%**.

This tells us that most hypothetical small orders are small relative to the recorded top-10 displayed depth, but the tail contains thin-book situations where a 10-contract order could be large relative to that visible depth. It does **not** tell us the actual slippage for those orders. The current replay does not walk the book level by level, model cancellations during execution, estimate queue priority, or simulate partial fills. Depth-share ratios above 100% simply mean the hypothetical size exceeds the recorded top-10 depth; they are not a fill model.

## 7. Important implementation and data-quality caveats

1. **Per-trade snapshot-gap audit completed in the corrected rerun.** The audit replay (run 49526478989) added maximum gap, counts of gaps greater than 1/2/5 seconds, path coverage and stop/target trigger-gap fields to every trade. For the frozen candidate, all 30/60/90/120m paths had a maximum gap of 1 second; among 180m candidate trades, one development trade on October 20 had a 2-second gap (99.9907% path coverage), and every other candidate path had a maximum gap of 1 second. No candidate stop/target trigger followed a gap greater than 1 second. The four-hour-up-only comparator had the same single 2-second gap in its 180m development set. The unfiltered 60m baseline had three affected trades: one 2-second gap in development, one 21-second gap on October 21 and one trade with 8-second maximum gap on October 29 in the previously inspected later segment. No stop/target trigger occurred after a greater-than-one-second gap. The candidate's sampled paths are therefore sufficiently continuous for this specific gap concern, although one-second observations still cannot reveal intrasecond price order or unobserved trades between book snapshots. The unfiltered comparator's affected trades should be flagged or excluded in any direct robustness comparison.
2. **No full depth-aware execution.** Depth shares are diagnostic only; no VWAP sweep, partial fills or market impact.
3. **No funding cashflows.** Funding could matter for 90–180 minute holds, especially near settlement.
4. **No untouched validation.** Both October segments have been examined repeatedly during discovery.
5. **One venue and one month.** Results may be specific to OKX BTC-USDT-SWAP and October market regimes.
6. **No direct liquidation feed.** This experiment does not identify actual liquidation prints or private stop locations.
7. **Short-only result.** It says nothing about a symmetric long rule.
8. **Costs remain scenario assumptions.** The 2 bps stress and fee sensitivity are transparent tests, not measured live fills for a particular account.

## 8. Research decision

**Decision: do not promote the EXP-0017 middle-volatility + four-hour-up short candidate.**

The non-overlapping replay weakens the case for its volatility filter:

- its 60m development mean is only +1.23 bps before additional fees, with a negative median and a day-bootstrap interval spanning zero;
- a 1 bp-per-side fee scenario makes the development mean negative;
- the simpler four-hour-up-only comparison is stronger in development at 60m and across 120–180m;
- no tested stop/target combination is robust in development;
- the later segment is not an untouched holdout.

The four-hour-up-only short condition is retained as a **research benchmark**, not a trading signal. It performed better than the frozen candidate in development, but its uncertainty remains large and it also fails to demonstrate positive performance across every cost scenario.

## 9. What the next experiment must resolve

Before another strategy hypothesis is introduced, correct and audit the replay mechanics:

1. Measure the actual timestamp-gap distribution inside every candidate entry-to-exit path, not only the overall source feed.
2. Record maximum path gap and missing-snapshot count per trade; reject or separately classify stop/target trades with excessive gaps.
3. Re-run the exact frozen candidate and four-hour-up-only comparator with identical entry/exit logic after the gap audit.
4. Add depth-walk VWAP estimates for explicitly stated order sizes, while keeping the existing visible-depth ratios as diagnostics.
5. Validate funding cashflow sign, settlement timing and contract conversion before including funding.
6. Keep all thresholds frozen. The next genuine test must use newly collected dates not previously inspected.

Do not broaden into another indicator search until this execution audit is complete. The corrected gap audit does not change the strategy decision: the EXP-0017 volatility condition has not earned its place as a mandatory filter. It does, however, narrow the execution caveat: candidate path continuity is good in this replay, while the unfiltered baseline contains a few isolated gaps.

---

### Reproducibility

- Workflow: [EXP-0018 run 49524446609](https://github.com/teddyjeremy/btc-okx-market/actions/runs/49524446609)
- Script: `scripts/replay_exp0018_candidate_short.py`
- Output artifact: `exp0018-candidate-short-replay-49524446609`
- Output files: `trade_ledger.csv`, `replay_summary.csv`, `daily_performance.csv`, `metadata.json`
