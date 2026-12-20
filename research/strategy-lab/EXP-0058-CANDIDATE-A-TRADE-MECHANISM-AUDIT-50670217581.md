# EXP-0058 — Candidate A trade-ledger and mechanism audit

Date: 2026-12-20  
Workflow: [50670217581](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50670217581)  
Artifact: [btc-5m-candidate-replay-50670217581](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50670217581#artifacts)  
Code commit: `e3504fdfe5164eea952f8ca5d25f147e313a422d`

## Purpose

EXP-0057 retained one exploratory long candidate. EXP-0058 exports its enriched trade ledger and audits the actual non-overlapping replay trades to determine whether the available evidence distinguishes a reversal mechanism from a temporary bounce inside a downtrend.

This is a diagnostic of an already selected candidate, not a fresh parameter search. No threshold was changed. October 1–20 remains development; October 21–31 is a previously inspected diagnostic slice, not pristine out-of-sample validation. November remains sealed.

## Execution and output QA

The workflow completed successfully. All steps passed: checkout, Python setup, Q3 source download, dependency installation, replay, and artifact upload.

The artifact contains:
- `candidate_trade_ledger.csv` — readable, enriched trade-level ledger.
- `candidate_trade_ledger.parquet` — same ledger in Parquet.
- `candidate_signal_events.csv`
- `candidate_mfe_mae.csv`
- `candidate_trade_replay_summary.csv`
- `candidate_replay_metadata.json`

The enriched ledger has 85,545 rows across all candidates, entry-filter ablations and exit configurations. It includes entry-time 5m momentum and flow, top-5 depth imbalance and its change, volume/trade-count z-scores, spread, completed 1h trend/volatility, 1m context, UTC hour, and exit result. This makes subsequent trade-level analysis possible without copying aggregate summaries.

## Frozen Candidate A configuration

- Completed 1h trend is down, with absolute 3-period trend above the frozen development q60 threshold.
- Completed 1h volatility is between frozen development q30 and q70.
- Completed 5m six-bar momentum is at or below frozen development q20: −13.5765bps.
- Enter long at the next exact observed second after the completed 5m bar.
- Initial stop = 1.5 × mean range of the previous six completed 5m bars.
- Target = 2R.
- Maximum hold = 60 minutes.
- Observed spread crossing plus 1bps additional round-trip cost stress.

## Actual non-overlapping trade results

| Metric | Oct 1–20 development | Oct 21–31 diagnostic |
|---|---:|---:|
| Executed replay trades | 33 | 39 |
| Net win rate | 54.55% | 51.28% |
| Mean net return/trade | +3.84bps | +5.90bps |
| Median net return/trade | +7.08bps | +1.31bps |
| Net profit factor | 1.30 | 1.52 |
| Average winner | +30.49bps | +33.56bps |
| Average loser | −28.13bps | −23.22bps |
| Winner/loser size ratio | 1.08 | 1.45 |
| Mean holding time | 38.4m | 33.3m |
| Maximum sequence drawdown | 111.26bps | 166.50bps |
| Positive trading days | 66.7% (12 days) | 63.6% (11 days) |
| Day-cluster bootstrap 95% CI for mean trade | −0.55 to +10.34bps | −0.68 to +13.88bps |

Exit reason counts:
- Development: 6 target exits, 13 stop exits, 14 time exits.
- Diagnostic: 11 target exits, 15 stop exits, 13 time exits.

The bootstrap intervals include zero in both periods. The apparent positive means are therefore uncertain at this sample size. The average winner/loser ratio is far below the desired 3:1. A nominal 2R target does not mean realised winners average 2R: time exits and observed path behaviour determine realised outcomes.

## What the trade ledger says about mechanism

The entry is deliberately counter-trend: it buys after a strong six-bar 5m decline while the completed 1h trend is still down. The event-level path catalogue shows that these signals often experience a favourable excursion, but also meaningful adverse movement:

| Signal-event path metric | Development | Diagnostic |
|---|---:|---:|
| 60m median favourable excursion | +30.96bps | +26.80bps |
| 60m median adverse excursion | −16.70bps | −20.90bps |
| 60m mean close-directional return | +12.73bps | +7.87bps |
| 180m mean adverse excursion | −47.41bps | −39.00bps |
| 180m mean close-directional return | −5.66bps | +14.76bps |

Important denominator distinction: these are signal-event path measurements (100 development and 114 diagnostic events at 60m; 92 and 113 at 180m), not the 33 and 39 non-overlapping executed replay trades above. They are not trade P&L and do not include spread-crossing exits.

The event paths are consistent with a short-horizon rebound after an unusually negative 5m move. They do **not** establish whether the rebound comes from short covering, long liquidation exhaustion, passive bid replenishment, dealer inventory management, or ordinary mean reversion. The available public aggregate data cannot identify the actors or their intentions.

The executed-trade winner/loser medians do not reveal a stable simple discriminator:
- In development, winning and losing trades had very similar median six-bar momentum (−24.91 vs −24.17bps), 1h trend (−40.23 vs −41.43bps), and 5m aggregate flow imbalance (−0.182 vs −0.160).
- In the diagnostic slice, the medians again overlap: six-bar momentum −24.26 vs −23.69bps; 1h trend −42.33 vs −50.53bps; 5m flow imbalance −0.130 vs −0.226.
- The final 1m return and depth-imbalance-change medians differ somewhat between winners and losers, but these are post-hoc descriptions on only 33/39 trades. They are not validated filters and must not be promoted as rules.

Thus, the present evidence supports only this cautious description: the candidate selects sharp pullbacks in a downtrend that often bounce over the next hour, but its entry context does not yet reliably separate which pullbacks will reverse far enough from those that resume downward or time out.

## Decision

**Keep Candidate A as exploratory only. Do not promote it to a strategy, do not create a short rule from these results, and do not infer forced exits or institutional activity.**

Reasons:
1. Small executed sample: 33 and 39 trades.
2. Both day-cluster bootstrap confidence intervals for mean trade include zero.
3. October 21–31 is previously inspected, not pristine OOS.
4. Many candidate/filter/exit cells were examined, creating selection bias.
5. Actual OKX fee tier, funding cashflows, queue position, partial fills, latency variation, market impact and adverse selection are not modeled.
6. The realised winner/loser size ratio is only 1.08/1.45, not the desired 3:1.

## Next research question

The next useful test is a **matched-control study**: compare Candidate A signals against non-signal 5m bars matched on completed 1h downtrend strength, 1h volatility, six-bar momentum magnitude, UTC hour, spread, recent realised volatility and lagged flow/depth. Enforce same-date matching and globally disjoint forward windows. Compare 15/30/60m favourable/adverse excursions and first-passage outcomes using day-cluster uncertainty.

This will answer the missing strategy question: does the frozen signal add information beyond the ordinary rebound that follows a large short-term decline? Use only information available at the decision timestamp; keep missing OI/positioning fields missing rather than filling them. Do not unseal November until its data coverage and schema are independently QA'd.
