# 5-Minute BTC Perpetual Strategy Research

> **Research navigation:** Start with the [master chronological inventory and continuation roadmap](MASTER-RESEARCH-ROADMAP.md), then consult the [experiment register](experiment-register.md) for exact runs, metrics, corrections and decisions. The roadmap separates completed, partial, blocked and not-started work and defines the next batched research sequence. The first successful source-data liquidity-matching pilot is documented in [EXP-0041C October 7 audit](EXP-0041C-OCT07-PILOT-AUDIT.md).

## Strategy mandate

The primary trading chart is the **5-minute chart** for OKX `BTC-USDT-SWAP`.

The intended trade duration is approximately **1 minute to 3 hours**. This is not a seconds-based scalping project. Seconds-level trades and order-book observations are supporting evidence used to explain activity inside a 5-minute setup; they are not the strategy's primary decision timeframe.

The objective is to discover and validate one complete, data-supported strategy before building a live bot. Long and short rules may differ. No rule is accepted because it sounds plausible: candidate setups must be discovered from measured historical behaviour, replayed as complete trades, compared with alternatives and validated.

## Timeframe hierarchy

| Timeframe / data | Role |
|---|---|
| 5-minute | Primary decision chart; setup discovery, structure, signal evaluation and trade management |
| 1-minute | Shows the five-minute candle's internal path, late/early pressure, flow and entry timing; only fully closed minutes are used |
| 15-minute | Completed intraday structure, trend and volatility context |
| 1-hour | Completed broader regime, trend and volatility context |
| Trade/order-book event data | Explains pressure, absorption, liquidity and execution conditions inside the chart candles |

The 1-minute, 15-minute and 1-hour inputs are all part of the research design, but they are not automatically mandatory entry filters. The 1-minute view describes the five one-minute pieces inside a completed five-minute candle. The 15-minute and 1-hour views provide the latest fully completed higher-timeframe candle available at the decision timestamp. We must compare the 5-minute-only baseline against each timeframe separately and combinations of them. Keep a timeframe only if it adds stable predictive or risk-management value; do not assume that more confirmation is better.

**No look-ahead rule:** a 5-minute decision at 10:10 may use the completed 5-minute candle ending at 10:10 and 1-minute candles ending no later than 10:10. It may use the latest 15-minute candle that had already closed by 10:10, and the latest 1-hour candle that had already closed by 10:10. It must not use the still-forming 15-minute or 1-hour candle. Higher-timeframe features are aligned backward from their actual completion time.

## Data construction and timing rules

1. Convert timestamps to UTC and use exchange event time for cross-feed alignment.
2. Construct 5-minute bars from validated 1-minute candles and, where useful, independently from trades. Reconcile OHLCV differences and document the source chosen for each field.
3. Aggregate trade-flow and order-book features into 5-minute intervals. Keep within-bar paths where needed for realistic entry, stop and target sequencing.
4. A completed 5-minute candle may only be used after its close. Do not use its final high, low, close, volume or order-book summary to make a decision earlier inside that candle.
5. If a signal is calculated at a candle close, the earliest simulated fill must occur after that decision time, with a stated execution delay and executable-price assumption.
6. Do not assume that a candle's high or low tells us which of a stop or target was reached first. Use lower-timeframe/event sequencing; if ordering cannot be resolved, apply a conservative ambiguity rule and report it.
7. Preserve missing intervals as missing. Do not turn data gaps into zero-volume candles or valid no-signal periods.
8. Include fees, spread, slippage, funding where applicable, and delay. Report gross and net outcomes separately.

## Research sequence

For each original project question, follow this order:

1. Inspect the actual data and coverage relevant to the question.
2. Measure distributions, conditional outcomes, differences and stability before proposing trading rules.
3. Identify data-supported opportunity regions, including counterexamples and conditions where the relationship fails.
4. Convert only supported findings into precise candidate long and short setups.
5. Replay complete trades on the 5-minute framework, varying entry, confirmation, stop, target, trailing, partial exit and time exit separately.
6. Compare candidates against simple baselines and against each other.
7. Record every experiment, including failed experiments and all parameter settings.
8. Promote only robust candidates; carry them into the next question for further testing.

Do not skip ahead in the original question sequence or rewrite its wording. A question's market-behaviour result is not automatically a profitable strategy rule.

## Required trade horizons

Evaluate outcomes and trade management across the intended range, with a maximum holding period of 3 hours. Include short-duration trades around 1 minute only where the data shows a real opportunity; do not optimise the project toward second-level flips.

Report results at useful horizons such as 1, 3, 5, 10, 15, 30, 45, 60, 90, 120 and 180 minutes, while distinguishing fixed-horizon outcome analysis from a complete stop/target trade simulation.

## Required experiment outputs

Every candidate must report, separately for longs and shorts:

- Number of signals and completed trades; trades per day and exposure time.
- Gross and net P&L, win rate, average win, average loss, expectancy and profit factor.
- Average and distribution of reward-to-risk; do not confuse reward-to-risk with win rate.
- Maximum drawdown, losing streaks, daily/weekly stability and return concentration.
- Maximum favourable excursion and maximum adverse excursion.
- Stop-first, target-first, time-exit and ambiguous intrabar outcomes.
- Fees, spread, slippage, funding and execution-delay assumptions.
- Performance by volatility/trend/range regime and by time-of-day where coverage permits.
- Parameter sensitivity and comparison with a simpler baseline.
- Chronological development/validation results and untouched holdout results when available.

## Validation and anti-overfitting

- Use chronological splits, never random shuffling of time-series rows.
- The October 21–31 segment has already been inspected in prior research; it must not be described as a pristine untouched holdout.
- Keep a record of the full number of experiments and parameter combinations tested.
- Avoid selecting the single best parameter from a broad search. Prefer stable regions where nearby settings behave similarly.
- Check whether performance depends on a few exceptional trades or days.
- Stress execution costs and delays.
- A strategy is not validated by correlation, directional accuracy, gross P&L, or an attractive win rate alone.
- If the available October sample is insufficient for reliable holdout validation, collect a later unseen period before declaring an edge.

## Status of the first flow replay

The initial replay in run [49306133956](https://github.com/teddyjeremy/btc-okx-market/actions/runs/49306133956) completed successfully, but it tests next-second entries and time exits only up to 60 seconds. It is a preliminary diagnostic of three flow definitions, **not a test of the intended 5-minute-chart strategy** and not proof of profitability. Its results must not be promoted directly into live trading rules.

The next strategy replay must build and evaluate 5-minute setups from the underlying October data, then test complete trades with realistic intrabar sequencing and holding periods up to 3 hours.


## First 5-minute discovery experiment

Experiment EXP-0002 is implemented in `scripts/analyze_5m_strategy_discovery.py` and runs through `.github/workflows/5m-strategy-discovery.yml`. It rebuilds completed 5-minute bars from the validated Q3 second-level archive, excludes incomplete bars, breaks rolling calculations at missing intervals, and measures feature-conditioned forward midpoint outcomes at 1, 3, 5, 15, 30, 60, 120 and 180 minutes.

The scan includes candle structure, momentum, realised volatility, range, volume/trade activity, taker-flow imbalance and persistence proxies, order-book depth imbalance, flow relative to opposing depth, spread and directional efficiency. It also derives internal 1-minute path/flow features and completed 15-minute/1-hour trend, range, candle-shape and volatility features. A separate timeframe-ablation output compares a 5-minute-only momentum baseline with 1-minute, 15-minute and 1-hour confirmations individually and in combinations. Quantile thresholds are estimated on October 1–20 and applied unchanged to October 21–31. The latter segment has already been inspected in earlier research and is **not** a pristine holdout.

This is a discovery stage, not a complete trade backtest. It does not yet claim fills, stops, targets, net profitability or a validated edge. Promising conditional relationships must be converted into precise long/short candidate rules and replayed with intrabar paths, realistic costs, stop/target sequencing and risk metrics.

## Learning for discretionary trading

The project also maintains a practical learning guide at [trading-learning-guide.md](trading-learning-guide.md). It teaches how to read 5-minute market structure, interpret candle progress versus activity, understand liquidity and absorption, evaluate breakouts, define invalidation, size risk and keep a decision journal. These lessons are useful whether decisions are ultimately manual or automated.

## Multi-timeframe discovery outputs

The workflow writes `multi_timeframe_confirmation_outcomes.csv`. It compares long and short 5-minute momentum signals against a 5-minute-only baseline and ablations for 1-minute path direction, final-minute direction, 1-minute flow direction, final-minute flow, 1-minute directional consistency thresholds, 15-minute candle alignment and multi-period trend alignment, 1-hour candle alignment and multi-period trend alignment, plus selected combinations of these inputs. Development quantile cutoffs are carried unchanged into the later October segment. Outcomes are gross fixed-horizon midpoint diagnostics, not completed trades or net returns. These comparisons identify which combinations deserve a more realistic trade replay; they do not establish a profitable strategy.

The feature table also includes 1-minute path/flow, 15-minute completed-candle and 1-hour completed-candle features. Higher-timeframe features are only made available at their actual candle close. Missing or incomplete component candles are not silently filled.


## Current multi-timeframe discovery status

The first completed run is [49320082810](https://github.com/teddyjeremy/btc-okx-market/actions/runs/49320082810). It produced 8,831 five-minute bars, of which 8,807 passed eligibility checks: 5,736 in October 1–20 development and 3,071 in the later October segment available in the source archive. Initial findings are recorded in `multi-timeframe-discovery-EXP-0003.md`. The first pass is not a profitable strategy: long momentum signals were weak in the later segment, and short momentum outcomes changed substantially between development and the later segment. A 15-minute alignment improved the later-segment 180-minute short diagnostic but did not show stable benefit in development. No timeframe filter is promoted.

EXP-0004 completed successfully in [run 49320560223](https://github.com/teddyjeremy/btc-okx-market/actions/runs/49320560223). It added 1-minute flow and path-consistency filters plus 15-minute/1-hour multi-period trend alignment. Later-period short diagnostics improved with 15-minute and 1-hour trend alignment at 180 minutes, but the same filters were negative in development. Some long-side combinations approached zero or turned slightly positive only in the later sample, with small sample counts, while remaining negative or weaker in development. These are exploratory gross midpoint results and no rule is promoted. See [EXP-0004 findings](multi-timeframe-ablation-EXP-0004.md). Because EXP-0004 follows inspection of EXP-0003, it carries additional multiple-testing risk. Independent later data and a realistic trade-level replay are still required.


## EXP-0005 — regime-conditioned 5-minute discovery

Run [49327208576](https://github.com/teddyjeremy/btc-okx-market/actions/runs/49327208576) completed successfully. It classified 8,807 eligible 5-minute observations into nine completed-1h trend/volatility regimes and compared 5m momentum quintiles with 1m path, consistency and flow confirmations over 5m–180m forward horizons. A few exact combinations were positive in both the development and later previously-inspected October segments, but they remain gross midpoint diagnostics, not executable P&L. The most repeatable higher-sample short candidate so far is range/weak-trend + middle volatility + 6-bar 5m momentum Q4, with 180m mean returns +10.00 bps development and +5.42 bps later, gross midpoint PF 1.65 and 1.36. The corrected rerun excludes 71 observations without a completed 1h regime; see the correction note in the EXP-0005 report. A downtrend/middle-volatility long Q1 candidate was positive at 60m in both segments but weakened later. A downtrend/middle-volatility short Q5 candidate showed a promising 1m flow confirmation, but on smaller samples. No strategy is promoted. See [EXP-0005 report](multi-timeframe-regime-discovery-EXP-0005.md).

EXP-0006 now performs non-overlapping candidate trade replay with observed spread crossing, 1m filter ablation, MFE/MAE, 1m–3h time exits, stop/target combinations scaled to the six-bar mean 5-minute candle range (not a standard ATR) and additional cost sensitivities. It is still limited by one month of data, the previously inspected later segment, and missing funding, account-specific fees, queue position, partial fills and market impact.


## EXP-0006 — non-overlapping trade replay

The corrected candidate replay completed successfully in [run 49327781330](https://github.com/teddyjeremy/btc-okx-market/actions/runs/49327781330). It replayed 1,272 candidate events across four regime-conditioned rules, three 1-minute entry-filter variants, time exits from 1 to 180 minutes, ATR-scaled stop/target combinations, and 0/0.5/1/2 bps additional round-trip cost stresses. Entries and exits crossed the observed spread, and each configuration allowed only one open position at a time. The summary records 55 metrics, including win/loss/breakeven rates, mean/median/percentile trade return, profit factor, payoff ratio, drawdown and recovery, consecutive wins/losses, holding time, daily Sharpe/Sortino (unannualised), R-multiples for stop/target trades, and day-cluster bootstrap confidence intervals.

An initial result suggested Candidate A: completed 1h downtrend + middle volatility + 5m six-bar momentum Q1 + completed-bar confirmation, long. With a 30-minute time exit and 2 bps extra round-trip stress, mean net returns were +13.13 bps development and +6.42 bps later; with a 60-minute exit, +14.07 and +18.43 bps. However, the EXP-0007 replay audit found that the old filter labelled “1m path agreement” actually used the return reconstructed from all five 1-minute candles inside the completed 5-minute bar. It was a completed-5m-return confirmation, not a distinct final-1m trigger. These small-sample results must not be described as evidence for a separate 1m timing signal. The later October segment is not untouched validation, and no candidate is promoted or authorised for live trading. See [EXP-0006 full report](candidate-trade-replay-EXP-0006.md) and [EXP-0007 first findings](EXP-0007-liquidity-positioning-first-findings.md).



### EXP-0006 corrected final-1m replay

The corrected replay completed successfully in [run 49492631277](https://github.com/teddyjeremy/btc-okx-market/actions/runs/49492631277). It separates completed-5m return/flow, final-1m return/flow and 1m path-consistency filters. For Candidate A, the 60-minute time exit with completed-5m return agreement produced +14.07 bps development and +18.43 bps in the later previously-inspected segment after the 2 bps extra round-trip cost stress (20 trades per segment). Final-1m return agreement was also positive (+14.99/+17.39 bps, 18/22 trades), but its uncertainty interval is wide; final-1m flow agreement was not consistently stronger. Under a 60-minute stop/target replay using a stop of 1.5 × the six-bar mean 5m candle range and a 2R target, completed-5m return agreement produced +10.75/+9.96 bps (23 trades per segment). These are small-sample exploratory results, not validated out-of-sample performance. See [corrected replay findings](EXP-0006-corrected-1m-replay-49492631277.md).

This replay still does not include account-specific OKX fees, funding, queue position, partial fills, variable latency or market impact. Stop/target triggers are detected from one-second midpoint observations and may miss intra-second events. Drawdown is equal-notional cumulative trade-return drawdown in bps, not account drawdown. The next step is to investigate the candidate A entry/exit behaviour, then validate it on genuinely new dates before any strategy claim.

## EXP-0007 — liquidity and positioning enrichment

The next experiment extends candidate replay beyond price and momentum. The verified Hugging Face inventory contains October 50-, 400- and 5,000-level order-book archives; complete daily open-interest and positioning series; partial hourly OI, contract taker-volume and positioning series from October 13 onward; complete one-minute mark/index candles; and an October funding archive whose schema still requires validation.

The analysis plan is [EXP-0007 liquidity, positioning and funding plan](liquidity-positioning-funding-EXP-0007-plan.md). The first implementation retains 1–50 level depth, order counts, 1/2/5/10 bps depth bands, microprice, depth imbalance and depth changes from 1 second through 5 minutes. Candidate trades are joined to hourly/daily OI and positioning, taker volume, closed mark/index candles and funding records using conservative backward availability lags.

The first enriched output completed in [run 49487211487](https://github.com/teddyjeremy/btc-okx-market/actions/runs/49487211487); a compact export completed in [run 49491353935](https://github.com/teddyjeremy/btc-okx-market/actions/runs/49491353935). The initial findings and limitations are recorded in [EXP-0007 first findings](EXP-0007-liquidity-positioning-first-findings.md); their first-pass tables are now marked superseded. The corrected expanded-book analysis completed in [run 49494053460](https://github.com/teddyjeremy/btc-okx-market/actions/runs/49494053460) and is documented in [EXP-0007 corrected context findings](EXP-0007-corrected-context-49494053460.md). It joins the corrected replay to 1–50-level book features and lagged OI, positioning, funding and mark/index data; it excludes duplicate book seconds and preserves the 85,545 trade-ledger rows and 1,272 signal events.

The audit corrected the 1m terminology: the old filters were completed-5m return/flow confirmations built from the five 1m candles, not separate final-minute triggers. The corrected replay [49492631277](https://github.com/teddyjeremy/btc-okx-market/actions/runs/49492631277) has completed and its separate final-1m results are recorded in EXP-0006-corrected-1m-replay-49492631277.md. A second timing audit found that the first context enrichment used same-second book/trade-flow buckets and an older 5-level source; that run is superseded. The corrected 1–50-level run uses the fully completed prior second for context and is complete in [49494053460](https://github.com/teddyjeremy/btc-okx-market/actions/runs/49494053460).

Important coverage limits:
- Hourly OI: 441 observations, October 13 15:00 through October 31 23:00 UTC.
- Hourly long/short account and top-trader ratios: 440 observations, beginning October 13 16:00 UTC.
- Daily OI and positioning: 31 observations each.
- Mark and index candles: 44,640 one-minute observations each.
- Funding archive parsed to 93 rows; settlement semantics and exact contract cashflow still require validation.
- No dedicated historical liquidation feed was found in the current dataset inventory. OI/volume/price liquidation-like proxies must not be called confirmed liquidations.
- 400/5,000-level archives are available but are not yet included in the first enriched replay; they require a separate deep-book sampling pass.

The corrected replay and expanded-book context are complete. EXP-0008 completed in [run 49495411861](https://github.com/teddyjeremy/btc-okx-market/actions/runs/49495411861). Its most promising state is a 24-hour price decline with rising OI contracts: Candidate A averaged +15.50/+11.99 bps at 30m and +27.16/+41.67 bps at 60m across development/later segments, but only 6–10 trades per cell. The 1-hour price/OI state reversed between segments. This remains a candidate for fresh-period validation, not a promoted filter. See [EXP-0008 findings](EXP-0008-price-oi-positioning-quadrants-49495411861.md). The next major study is the 400/5000-level book and event-based aggressive-flow footprints (absorption, replenishment, price impact and markouts).

## Integrated market-mechanism synthesis

The integrated evidence from price formation, flow persistence, multi-timeframe replay, liquidity, OI and positioning is consolidated in [EXP-0009 — Integrated BTC Perpetual Market Mechanism Synthesis](EXP-0009-integrated-market-mechanism-synthesis.md). It defines continuation/liquidity-vacuum, absorption/reversal and sweep/reclaim mechanisms and specifies the next frozen-entry ablation. This is a research synthesis, not a promoted strategy.

### EXP-0009A frozen-entry context diagnostic

The frozen Candidate A context diagnostic is documented in [EXP-0009A](EXP-0009A-frozen-candidateA-context-diagnostic.md). The reproducible script is `scripts/analyze_exp0009_frozen_context.py`, run by [workflow run 49498422010](https://github.com/teddyjeremy/btc-okx-market/actions/runs/49498422010). The result did not promote any additional entry filter; the samples remain small and October 21–31 is previously inspected.


## EXP-0018 — frozen short candidate non-overlapping replay

The EXP-0018 replay completed successfully in [run 49524446609](https://github.com/teddyjeremy/btc-okx-market/actions/runs/49524446609). It froze the EXP-0017 thresholds (5m-derived 1h volatility 16.2692–36.9648 bps; 5m-derived 4h return above +32.0895 bps) and replayed short entries at the first one-second book snapshot after the completed 5m close. Each configuration held at most one position at a time. Time exits covered 30–180 minutes; candidate stop/target alternatives were also tested. Net results include observed spread crossing and an extra 2 bps round-trip stress, with additional 0/1/2 bps-per-side fee sensitivities.

The key result is that the middle-volatility filter did **not** improve on the simpler four-hour-up-only short comparator in development. At 60 minutes, the frozen candidate averaged +1.23 bps across 93 development trades (median -0.30, PF 1.12), while four-hour-up-only averaged +4.80 bps across 141 trades (median +2.46, PF 1.45). The candidate's development mean fell to -0.77 bps with 1 bp per side in additional fees. Ten-thousand-sample UTC-day block bootstrap intervals for both rules included zero. The later October 21–31 segment looked better for the candidate, but it had already been inspected and is not untouched validation. No stop/target combination established a robust development result.

**Decision: do not promote the EXP-0017 candidate.** Retain four-hour-up-only as a research benchmark, not a trading rule. The report also identifies an execution audit requirement: the replay does not explicitly reject one-second path gaps, does not walk the book for VWAP/market impact, and excludes funding cashflows. Those mechanics must be corrected and audited before interpreting stop/target or execution-sensitive results as robust. See [EXP-0018 full findings](EXP-0018-frozen-short-non-overlapping-replay-49524446609.md).


### EXP-0018 path-gap audit correction

The replay script was extended and rerun in [workflow 49526478989](https://github.com/teddyjeremy/btc-okx-market/actions/runs/49526478989). The resulting artifact includes `path_gap_audit.csv` and per-trade path-gap fields. The frozen candidate had no gaps above one second in any 30–120m path; one 180m development trade had a two-second gap. No candidate stop/target trigger followed a gap greater than one second. The four-hour-up-only benchmark had the same single two-second 180m development gap. By contrast, three unfiltered 60m baseline trades had gaps: 2 seconds in development, and 21 seconds and 8 seconds in the previously inspected later segment. The candidate's sampled path continuity is therefore strong for this particular concern, but the strategy is still **not promoted**: the volatility filter did not improve development results over four-hour-up-only, uncertainty remains wide, the later segment is not untouched validation, depth shares are not a book-walk execution model, and funding is excluded. Full correction is in the [EXP-0018 report](EXP-0018-frozen-short-non-overlapping-replay-49524446609.md).


### EXP-0019 — full-depth execution audit (running)

[Workflow 49527958792](https://github.com/teddyjeremy/btc-okx-market/actions/runs/49527958792) reconstructs the 5,000-level order book at the exact entry and exit timestamps of the frozen EXP-0018 60-minute candidate and four-hour-up-only comparator. It estimates static sweep VWAP for 1–1,000 native exchange quantity units, separately selling into bids at entry and buying into asks at exit. This adds spread and displayed depth impact once, then applies the same extra 2 bps round-trip stress and fee sensitivities. It does not simulate queue priority, cancellations, hidden liquidity, evolving partial fills or funding. Native units remain unconverted until contract-size semantics are verified. [Experiment plan](EXP-0019-full-depth-execution-plan.md).


## EXP-0019 — full-depth execution audit completed

The 5,000-level execution audit completed successfully in [run 49527958792](https://github.com/teddyjeremy/btc-okx-market/actions/runs/49527958792). It reconstructed all 736 requested entry/exit events for 368 frozen EXP-0018 60-minute short trades, with 5,000 bid and ask levels available at every event and a maximum reconstructed-state age of 0.999 seconds. Two strategy configurations sometimes share an exact timestamp; the same public book state is correctly attached to both trades. The parser restarts event IDs within each daily archive, so the analysis matches by exact UTC event second and trade identity rather than treating those local IDs as globally unique.

The static sweep-VWAP audit deducts bid-side entry and ask-side exit impact once, then applies the EXP-0018 extra 2 bps round-trip stress and separate 0/1/2 bps-per-side fee sensitivities. Combined mean book-walk cost was approximately 0.013 bps at 1 native unit, 0.052 bps at 100 units and 0.487 bps at 1,000 units. At 1,000 units and zero additional fee, the middle-volatility + 4h-up candidate averaged +0.72 bps development / +4.67 later, while the simpler 4h-up-only comparator averaged +4.28 / +2.97 bps. All day-block bootstrap intervals include zero; the later October segment was previously inspected and is not a pristine holdout. At 1 bp per side, the candidate's development mean is -1.28 bps and the comparator's is +2.28 bps. No strategy is promoted.

The audit is a static displayed-book sweep, not a live fill simulation: queue priority, latency, cancellations, hidden liquidity, partial fills, order-induced market impact and funding remain outside the model. Quantities are retained as native exchange units until historical contract metadata is independently verified. Full results and calculation details: [EXP-0019 findings](EXP-0019-full-depth-execution-findings-49527958792.md), plan: [EXP-0019 plan](EXP-0019-full-depth-execution-plan.md).


**Execution note:** first full calculation attempt [49532396619](https://github.com/teddyjeremy/btc-okx-market/actions/runs/49532396619) reconstructed complete bars at all five timeframes (1m 44,127; 5m 8,800; 15m 2,913; 1h 705; 4h 153), then stopped at the correlation stage because SciPy was missing. No screen output was accepted from that failed run. SciPy has now been added; corrected rerun [49532636873](https://github.com/teddyjeremy/btc-okx-market/actions/runs/49532636873) is running.


## EXP-0020 — conventional technical-indicator family screen completed

The corrected indicator workflow completed successfully in [run 49532636873](https://github.com/teddyjeremy/btc-okx-market/actions/runs/49532636873), producing artifact `exp0020-technical-indicator-families-49532636873` (artifact ID `16876401106`). The artifact contains the enriched 5m panel, 395 indicator features across 1m/5m/15m/1h/4h, 6,374 market-wide tests and 2,457 conditional median-bucket tests inside the frozen short-side states. The full interpretation, measured tables and limitations are in [EXP-0020 findings](EXP-0020-technical-indicator-family-findings-49532636873.md).

The main strategy-relevant lead is not a standalone oscillator signal. Inside the frozen middle-1h-volatility + positive-4h-return short state, 5m OBV z-score-50 above its development median (0.278657) was associated with better 5–180m short outcomes: at the 60m diagnostic, the above-median bucket averaged +2.81 bps versus -5.49 bps below the threshold in development, and +7.44 versus -0.30 bps in the later previously-inspected segment. A second coherent lead was lower 5m ATR-7 (below the development median of 10.785648 bps), which had better conditional short outcomes in both segments. These are overlapping fixed-horizon observations, not executable trade results. OBV/MFI/Chaikin calculations use aggregate trade-quantity proxies, not participant identity or confirmed institutional activity.

**No indicator is promoted.** The screen covered hundreds of related features on one month of one venue, and October 21–31 is not an untouched holdout. The next controlled test is to freeze the development median thresholds for 5m OBV z-score-50 and 5m ATR-7, replay each filter separately and together using the existing non-overlapping short-trade execution framework, and compare against both frozen baselines. No thresholds should be re-optimized on the later segment. After that, the work should move to trade-print volume-profile reconstruction and genuinely new-date validation.

The initial EXP-0020 attempts failed first because SciPy was missing; those failed runs produced no accepted findings. The corrected run 49532636873 completed bar reconstruction, feature calculation, screen generation and artifact upload. Its SciPy constant-input warnings indicate undefined correlations for constant subsets; undefined values are not interpreted as zero.


## EXP-0021 — frozen indicator filters in non-overlapping replay

The follow-up is now implemented in [workflow 49536334613](https://github.com/teddyjeremy/btc-okx-market/actions/runs/49536334613). It freezes the two EXP-0020 development thresholds (5m OBV z-score-50 above 0.278657; 5m ATR-7 below 10.785648 bps) and compares the baseline candidate, each filter separately, both together, and the simpler 4h-up-only comparator. It uses the EXP-0018 one-position-at-a-time execution discipline, first observed one-second entry after the completed 5m close, 30–180m time exits, spread crossing, 2 bps extra round-trip stress and 0/1/2 bps-per-side fee sensitivities. No threshold search is allowed. Funding remains excluded and the later October segment remains previously inspected. See [EXP-0021 plan](EXP-0021-frozen-indicator-filter-replay-plan.md).


## EXP-0021 — indicator-filter replay completed

[Workflow 49536334613](https://github.com/teddyjeremy/btc-okx-market/actions/runs/49536334613) completed successfully and its artifact was inspected. The full report is [EXP-0021 findings](EXP-0021-frozen-indicator-filter-replay-findings-49536334613.md).

The OBV-high and ATR-low filters were replayed separately and together with frozen EXP-0020 development thresholds. The combined filter gave relatively even 60m and 120m average outcomes across the two October splits (+4.39/+4.98 bps at 60m; +7.63/+6.77 bps at 120m), but used only 57/28 trades at 60m and 42/24 at 120m. It did not reliably beat the simpler 4h-up-only comparator. Its 180m development result was strong (+11.16 bps) but was weaker than the original candidate in the later segment (+8.40 vs +14.39 bps), exposing regime dependence.

A 20,000-resample paired UTC-day block bootstrap found wide intervals. At 60m the combined rule's development advantage over 4h-up-only was -0.33 bps per trade (95% interval [-6.82,+6.52]); the later difference was +1.92 ([-7.51,+11.44]). At 180m the combined rule beat the candidate baseline in development by +11.40 bps, but underperformed it later by -5.99 bps. These results do not establish a stable incremental edge.

**Decision: no promotion.** The next research task is a full 5,000-level depth-walk execution audit for the combined OBV+ATR configuration at 60/120m against the 4h-up-only benchmark, followed by trade-print volume-profile reconstruction and genuinely new-date validation. Funding, full depth costs and queue/partial-fill effects remain unmodelled in EXP-0021.


## EXP-0022 — full-depth execution audit of indicator filters

The next execution audit is implemented in [workflow definition](../.github/workflows/exp0022-full-depth-indicator-audit.yml). It takes the frozen EXP-0021 non-overlapping trades for the combined 5m OBV-high + ATR-low configuration and the simpler 4h-up-only comparator, at 60- and 120-minute exits. It reconstructs the 5,000-level order book at each exact entry and exit timestamp, then calculates sweep VWAP costs for 1–1,000 native exchange quantity units. Spread/depth impact is deducted once, followed by the existing 2 bps round-trip stress and 0/1/2 bps per-side fee sensitivity. Funding remains excluded; quantities remain native units pending verified contract conversion. See [EXP-0022 plan](EXP-0022-full-depth-indicator-execution-plan.md).


## EXP-0023 — trade-print volume profile (schema verification first)

The next market-structure study is based on the original individual OKX trade prints, not candle-volume approximations. The first step is [schema-probe run 49537826862](https://github.com/teddyjeremy/btc-okx-market/actions/runs/49537826862), which inspects the monthly archive members and exact record fields before a parser is written. The planned study will build causal rolling 1h/4h/24h and UTC-session profiles, measure POC/VAH/VAL, HVN/LVN, profile concentration and aggressor delta, and test acceptance/rejection/reclaim/retest events. It will keep normal trades and RPI source separate, use only prints strictly before each completed 5m decision close, and retain native exchange quantity units. See [EXP-0023 plan](EXP-0023-trade-print-volume-profile-plan.md).


EXP-0023's schema probe has now completed in [run 49537998264](https://github.com/teddyjeremy/btc-okx-market/actions/runs/49537998264). It verified a single plain CSV member inside the monthly ZIP, 4.286 GB uncompressed, with columns `instrument_name, trade_id, side, price, size, created_time, source`. `created_time` is Unix milliseconds; `side` is the aggressor side; `source` is parsed separately; and `size` remains native quantity. The first sample begins at 2026-09-30 16:00 UTC, eight hours before the October window, providing pre-window context. The volume-profile implementation can now use a streaming CSV parser rather than assuming JSONL.


The causal profile builder is now running in [workflow 49538836509](https://github.com/teddyjeremy/btc-okx-market/actions/runs/49538836509). It streams the CSV member, builds rolling profiles from exact observed trade prices, keeps source 0/source 1/all-source profiles distinct, and joins only trades timestamped before each completed 5m close. Two early attempts caught implementation issues in session-state rollover and minute-gap handling; those fixes are included in the latest run. Earlier failed artifacts are not accepted as findings.

## EXP-0024 — participant behaviour and dynamic exits

The next strategy phase is not another round of indicator stacking. It will reconstruct market events to infer which side is acting, whether aggressive orders are making progress, whether passive liquidity is absorbing or withdrawing, where participants may be trapped, and what observable evidence invalidates a trade thesis. Indicators are used as measurements inside those event sequences, not as a pile of independent entry filters.

The research target is a shortlist of up to ten repeatable, high reward-to-risk trade archetypes, with long and short evidence kept separate. Ten is not a quota and no trade is described as certain. Each candidate must have an explicit event definition, causal entry, structural/behavioural invalidation, and dynamic profit objective.

Dynamic stop research will include structural invalidation, volatility-aware buffers, changes in opposing price impact, loss of absorption/defence and profit-protection trails. Dynamic take-profit research will include opposing liquidity pools, prior extremes, volume-profile nodes, flow deterioration, opposing absorption and partial exits with a runner. Fixed time exits remain comparison benchmarks or a maximum safety cap, not the strategy's main exit.

Plan: [EXP-0024 behavioural-event and dynamic-exit research](EXP-0024-behavioural-event-and-dynamic-exit-research-plan.md). The immediate dependencies are the corrected EXP-0022 full-depth event join and the verified EXP-0023 causal trade-print volume profiles.



## EXP-0022 — corrected full-depth execution audit completed

The corrected 5,000-level reconstruction completed successfully in [run 49541182791](https://github.com/teddyjeremy/btc-okx-market/actions/runs/49541182791). The earlier cross-day event-ID issue was fixed by matching the UTC date together with the day-local event identity. The artifact contains 499 frozen trades and 998 entry/exit states; all 998 states were matched with 5,000 bid and ask levels, the maximum reconstructed-state age was 0.999 seconds, and all 31 daily archives had zero out-of-order timestamp transitions.

For the combined OBV-high + ATR-low filter, 50 native units and the 2 bps round-trip stress plus 2 bps-per-side fee sensitivity produced +0.23/+0.97 bps at 60 minutes and +3.50/+3.52 bps at 120 minutes across development/later previously-inspected periods. The simpler 4h-up-only comparator produced +0.70/-0.80 bps at 60 minutes and +3.10/+2.58 bps at 120 minutes. The 60-minute results are close to break-even; the 120-minute results are modestly positive but small-sample and not evidence that a fixed two-hour exit is optimal. At 1,000 native units, mean static book-walk cost was approximately 0.36–0.58 bps. Native quantities remain unconverted pending verified contract metadata.

**Decision: no promotion.** The static book-walk does not establish a stable incremental advantage for OBV + ATR. It omits queue priority, latency, cancellations, hidden liquidity, dynamic replenishment, partial fills, order-induced impact and funding. The full report is [EXP-0022 corrected findings](EXP-0022-corrected-full-depth-indicator-audit-49541182791.md). These 60/120-minute exits remain audit horizons only; the next strategy work is event-based entry and dynamic behavioural/structural exits under EXP-0024.



### EXP-0024A — independent full-market event catalogue implementation

The first independent event-catalogue builder is implemented in `scripts/build_exp0024_behavioural_event_catalogue.py`, with a manual workflow at [EXP-0024 event catalogue](../.github/workflows/exp0024-behavioural-event-catalogue.yml). It is deliberately not seeded from the old Candidate A trades. It detects prior 4h/24h/session sweep-reclaims, failed 24h breakouts and breakdowns with a frozen breakout reference, causal profile VAH/VAL crosses and reclaims, high aggressive effort with weak price progress, and extreme top-10 depth withdrawal/replenishment. Lagged OI, public positioning, completed multi-timeframe context and normal-trade volume-profile context are attached to each event where available.

The event builder uses prior completed bars for rolling thresholds, resets calculations at data gaps, and de-duplicates repeated same-family/same-direction/reference triggers into episodes. It attaches existing forward net-return and MFE/MAE fields only after the event is defined. These are overlapping discovery outcomes, not a complete-trade replay; the builder does not yet claim dynamic stop/target performance. Cross-family episode overlap, event counts, date coverage and outcome paths must be audited before selecting any candidate. The workflow is manual because it depends on the corrected EXP-0023 artifact, currently processing in [run 49542599678](https://github.com/teddyjeremy/btc-okx-market/actions/runs/49542599678). Its VAH/VAL event tests use a frozen prior completed profile level, not a moving current-row reference.


### EXP-0040 — October L2 displayed additions/reductions: first results

The 5,000-level October replay completed in [run 49865725608](https://github.com/teddyjeremy/btc-okx-market/actions/runs/49865725608): all 31 daily archives, 2,678,400 one-second states, 55,772 extreme add/reduce events and 278,850 forward outcome rows. All 20 unconditional event-family/horizon summaries were negative after the observed spread-crossing estimate plus an additional 2bps stress (approximately -1.74 to -1.99bps). The event labels do not distinguish a standalone directional edge. The artifact includes daily/monthly gross quantity accounting, but those CSV totals still require direct audit before saying whether displayed liquidity was net added or reduced. No cancellations, spoofing or participant identity are inferred from aggregate L2 changes. See [EXP-0040 first results](EXP-0040-gross-l2-add-reduce-results.md) and the [experiment register](experiment-register.md).



### EXP-0041A — corrected-run audit: no mechanism or edge promoted

The corrected October-only run [49902195327](https://github.com/teddyjeremy/btc-okx-market/actions/runs/49902195327) completed with 98.92% book/flow overlap across all 31 dates. The audit then found that ask additions and reductions occurred in the same selected seconds 99.997% of the time under the cumulative 10bps band definition; bid additions and reductions overlapped 99.981%. The current proxy cannot distinguish replenishment from consumption.

The run also mislabeled a positive-difference share as a win-rate difference and used an uncentred bootstrap for p-values. Those p/q values are invalid and must not be used. Descriptive midpoint differences were mostly positive, but they are not a tradable edge and do not establish participant intent. **No edge is promoted.** Next step is a mutually exclusive add-only / reduce-only / mixed-state test with corrected null inference and event-overlap reporting. See [EXP-0041A corrected-run audit](EXP-0041A-corrected-run-audit.md) and the [experiment register](experiment-register.md). October remains the only discovery data; November stays reserved.


### EXP-0041B — mutually exclusive liquidity-state rerun

A corrected follow-up is implemented in `scripts/analyze_exp0041b_disjoint_states.py` and `.github/workflows/exp0041b-disjoint-states.yml`. It separates add-only, reduce-only and mixed aggregate book-change seconds, repeats matching with signed and absolute trailing five-minute return, and uses null-centred date-cluster inference. This directly addresses the overlap and inference defects found in EXP-0041A. It remains an aggregate 10bps-band diagnostic, not exact order-level or participant identification. Await artifact audit before interpreting results. See the [experiment register](experiment-register.md).


### EXP-0041B — disjoint aggregate liquidity states: no edge promoted

The corrected run [49905433959](https://github.com/teddyjeremy/btc-okx-market/actions/runs/49905433959) found that 99.87% of high-pressure events are mixed additions and reductions within the cumulative 10bps band. Pure add-only and reduce-only samples are too rare to analyse reliably. Mixed events show a small gross midpoint association (+0.3 to +0.47bps versus matched controls at 5–60s), but event windows and control windows overlap heavily, especially at 60–300s; this is not an executable edge. No participant mechanism or strategy is promoted. Next work moves to price-level book reconstruction and same-price trade matching, with non-overlapping episodes and event-free controls. See [EXP-0041B results](EXP-0041B-disjoint-liquidity-state-results.md) and [experiment register](experiment-register.md).


### EXP-0041C — raw price-level matching pilot: blocked, no results

The one-day October 7 price-level replay did not produce an artifact. Both [attempt 1](https://github.com/teddyjeremy/btc-okx-market/actions/runs/49909530751) and [attempt 2](https://github.com/teddyjeremy/btc-okx-market/actions/runs/49912198273) failed; the second run's log archive is unavailable and its step status is inconsistent, so the exact failure cause is unknown. No matching ratios or market conclusions can be reported.

Static review found float-based price keys and unnecessary full-month CSV extraction. Both are corrected in script commits `30d306a94777978b32efe4e8e91e7b1ab2236e77` and `a77ccf0dd8d86876d57062779331ef9136859f1f`: canonical Decimal price keys are preserved through L2 JSON and trade CSV parsing, and only the requested UTC day's source-0 trades are streamed from the ZIP. The corrected code still needs a successful one-day workflow run and artifact audit; no results exist yet. The full audit and required checks are in [EXP-0041C pilot attempt 2 audit](EXP-0041C-pilot-attempt-2-failure-audit.md) and the [experiment register](experiment-register.md). No edge or participant mechanism is promoted. October remains discovery-only; November remains reserved.

### EXP-0041C — bounded-memory Stage2 update

The actual Stage2 log for [run 50040351715](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50040351715) confirmed DuckDB exhausted its 5.5 GiB memory limit during the one-shot whole-day matching query. Stage1 had succeeded; there was no matching artifact and no market result. Stage2 has now been redesigned to partition book updates and source-0 trades into 24 UTC-hour chunks, process one hour at a time with a 3 GiB memory limit and disk-backed temporary storage, and preserve separate hourly result parts. Unused pandas was removed. [Validation run 50045486641](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50045486641) passed compilation and all synthetic checks, including UTC-hour partition boundaries. This push validation did not run source data. **Next step: manually dispatch the October 7 pilot and audit its complete matching artifact before expanding.**


## Current evidence snapshot — 2026-12-19

The experiment register and master roadmap are authoritative for detailed run IDs, numerical results, corrections and next actions.

- No validated long or short rule exists; no live bot is authorised.
- Persistent aggressive flow has a modest, decaying association with short-horizon midpoint returns; static depth and imbalance are unstable when depth definition changes.
- Sweep/reclaim, absorption/reversal, liquidity contraction, positioning quadrants, indicator filters, profile-reclaim and several dynamic-exit variants have not produced a robust, cost-aware strategy.
- EXP-0043/0044 rejection events are descriptive opportunity labels, not proven setups. Midpoint first-passage rates are not executable win rates.
- EXP-0045C restoration appears more informative about path development/barrier resolution than direction. Its matched-control pilot did not establish trade-triggered replenishment.
- EXP-0047's first corrected run found small out-of-date improvements for high-rejection-short barrier resolution only; no target-first-conditional or MFE/MAE improvement survived the primary correction. The first model omitted preregistered event geometry, so those findings remain provisional.
- EXP-0047 is complete: three of32 full-catalogue primary comparisons survive BH, all high-rejection-short barrier-resolution results; no target-first-conditional or MFE/MAE predictive improvement survives. The frozen 97-event matched subset has zero BH-significant comparisons. Both full and matched outputs passed byte-identical rerun hashes. No directional edge or strategy is promoted; see [the final diagnostic](EXP-0047-FINAL-DIAGNOSTIC-50467778257.md).

The active workstream is the multi-date EXP-0041C FIFO temporal-order measurement, preregistered in [EXP-0041C-MULTIDATE-FIFO-TEMPORAL-ORDER-PREREGISTRATION.md](EXP-0041C-MULTIDATE-FIFO-TEMPORAL-ORDER-PREREGISTRATION.md). Continue from [the master roadmap](MASTER-RESEARCH-ROADMAP.md). Do not repeat completed experiments, infer participant identities, treat order-book reductions as cancellations, or promote any result without complete cost-aware trade replay and genuinely unseen validation.

 
### EXP-0041C — three-date FIFO temporal-order pilot completed

The October 7, 15 and 27 pilot completed successfully in [workflow 50468286456](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50468286456); [artifact 17305732687](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50468286456/artifacts/17305732687). Synthetic FIFO/no-reuse tests, source replay, exact-decimal summary and event-state QA passed. Each date had 86,400 event-state rows and zero reported sequence/timestamp/midpoint QA errors.

Strict trade-before-book allocation accounted for only 0.0010–0.0021% of gross reductions; 99.936–99.945% remained unmatched. Same-second overlap was 0.055–0.064%. This shows why same-second co-occurrence must not be called an execution match. The unmatched amount is not a cancellation estimate. The result is a measurement diagnostic, not participant attribution or a trading edge. See [pilot report](EXP-0041C-THREE-DATE-FIFO-PILOT-RESULTS-50468286456.md).

The next action is a bounded expansion to the remaining October dates, retaining per-date QA and publishing hour/distance-band summaries before pooling. October remains discovery-only; November remains sealed.


### EXP-0051 — delayed-entry breakdown family closed; no edge

The corrected run [50508556186](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50508556186) retained 81/154 signals, but its raw summary counted one 3h-censored mark-to-market as realized P&L. The 80 closed trades averaged -0.31bps net at the primary 1bp/side slippage assumption (day-cluster 95% interval [-4.17,+4.23]bps). The matched-control comparison was not performed because a control-exclusion bug removed every nearby control. No edge is established; this exact family is closed and must not be tuned or promoted. See [EXP-0051 final audit](EXP-0051-DELAYED-ENTRY-FINAL-AUDIT.md).


### EXP-0052 — completed; no edge

Corrected [workflow 50513527131](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50513527131) passed and its artifact was audited. The raw-trade/Q3 timestamp-unit mismatch was corrected; all 8,832 trade bars joined. However, only 23/495 high-concentration events found eligible matched support (4.65%), all eight paired comparisons had confidence intervals crossing zero and BH q-values >=0.263, and full-catalogue approximate 60m net means were negative for both directions (-2.59bps long, -3.57bps short). No edge or strategy is promoted. Close this hypothesis; do not tune thresholds. See [EXP-0052 final report](EXP-0052-LARGE-PRINT-CONCENTRATION-RESULTS-50513527131.md). October remains discovery-only; November remains sealed.


### EXP-0041C — bounded expansion batch 2 completed: October 4–6

Workflow [50514549805](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50514549805) passed all steps. The 85-file artifact [17323330882](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50514549805/artifacts/17323330882) uploaded successfully (906,788,074 bytes; SHA-256 61556472fa1d3883671a7b88bc1ef099cb890530ee0a99fb5d4e37107123d825). All three dates passed event-state QA: 86,400 rows each, zero sequence gaps/duplicates, zero timestamp-order errors, zero midpoint mismatches. Strict trade-before-book quantity was 0.000712% (Oct 4), 0.001757% (Oct 5), and 0.001391% (Oct 6) of gross reductions; unmatched residual was 99.940–99.964%, not a cancellation estimate. Same-second overlap must not be mistaken for execution. Full per-date results are in the preregistration/results log. Next batch: Oct 8–10; Oct 7 is already a calibration date. No strategy or participant mechanism is promoted.


### EXP-0041C — bounded expansion batch 3 completed: October 8–10

Corrected [workflow 50531080242](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50531080242) passed compilation, FIFO/no-reuse regressions, all three replays, exact-decimal summary and artifact upload. [Artifact 17332829971](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50531080242/artifacts/17332829971) contains 85 files (946,772,930 bytes; SHA-256 `aef57d7dc6f5740adbfd337a45477a00431c9f77fd89395d2a769bd5add34731`). Each date had 86,400 event-state rows and zero sequence, timestamp-order or midpoint QA errors. Strict source-0 trade-before-book allocation was 0.001410% (Oct 8), 0.000812% (Oct 9) and 0.000423% (Oct 10) of gross reductions; unmatched residual was 99.934–99.978%, not a cancellation estimate. Same-second overlap is not execution matching. The prior [run 50521935508](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50521935508) replayed correctly but failed its summary due to the stale Oct 4–6 summary default; it is excluded. See [full Oct 8–10 report](EXP-0041C-OCTOBER-08-10-EXPANSION-RESULTS-50531080242.md) and the [updated preregistration/results log](EXP-0041C-MULTIDATE-FIFO-TEMPORAL-ORDER-PREREGISTRATION.md).

Next frozen batch is October 11–13. The replay input, replay environment default and summary environment default have all been changed together to these exact dates; no matching logic or interpretation changed. November remains sealed. No participant mechanism or trading rule is promoted.


### EXP-0041C — bounded expansion batch 4 completed: October 11–13

[Workflow 50595430408](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50595430408) passed compilation, FIFO/no-reuse regressions, all three replays, exact-decimal summary and artifact upload. [Artifact 17356744192](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50595430408/artifacts/17356744192) contains 85 files (1,018,876,964 bytes; SHA-256 `cae358f7719b17ed9d94165fbb8f269214d0e158114ee04af2e8207e351e5601`). Each date had 86,400 event-state rows and zero sequence, timestamp-order or midpoint QA errors. Strict source-0 trade-before-book allocation was 0.000807% (Oct 11), 0.000778% (Oct 12) and 0.001302% (Oct 13) of gross reductions; unmatched residual was 99.939–99.962%, not a cancellation estimate. Same-second overlap is not execution matching. See [full Oct 11–13 report](EXP-0041C-OCTOBER-11-13-EXPANSION-RESULTS-50595430408.md).

Next frozen batch: October 14, 16 and 17. October 15 is already a calibration date. The detailed preregistration/results log records the batch and avoids double-counting. October remains discovery-only; November remains sealed. No participant mechanism or trading rule is promoted.


## EXP-0041C closed — no further routine FIFO expansion

The final October 14/16/17 expansion is documented in [the closure report](EXP-0041C-OCTOBER-14-16-17-CLOSURE-50604409151.md). All three daily QA checks passed (86,400 event-state rows per date; zero sequence, timestamp-order or midpoint mismatches), but strict source-0 trade-before-book allocation was only 0.000693–0.001293% of gross reductions. Same-second overlap is not execution matching, and the unmatched residual is not a cancellation estimate. **EXP-0041C is closed as a measurement diagnostic, with no strategy promotion.** Do not repeat date batches or variants of the same FIFO join. The workflow now runs automatically only when its underlying measurement scripts/tests change; documentation and workflow edits will not trigger duplicate runs. Research should move to a distinct behavioural hypothesis family.


## EXP-0053 now running — indicator signal-transition behaviour

A new frozen study reuses the already-completed EXP-0020 October indicator panel (artifact 16876401106), avoiding another full archive build. It tests 14 fixed 5m transitions across RSI(14), Stochastic %K(14), MACD histogram zero-crosses and Bollinger %B breaks/re-entries. It compares both long and short 15/30/60/180m stressed outcomes against up to three same-date/same-half-hour non-signal controls matched on lagged volatility, prior return, spread, depth and ATR. No thresholds will be tuned after seeing results; October 21–31 remains previously inspected, and November remains sealed.

Workflow [50623262495](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50623262495) is running. The existing indicator artifact downloaded successfully; dependency installation was in progress at last check. Preregistration: [EXP-0053](EXP-0053-PREREGISTRATION.md). Script: scripts/analyze_exp0053_indicator_signal_behaviour.py. No result or strategy promotion is claimed until the run and artifact are audited.


## Latest strategy decision — EXP-0059B

Candidate A's corrected matched-control study found no incremental advantage over near-threshold observations: 17 disjoint pairs across 14 dates, with lower mean favourable excursion and negative mean close differences for Candidate A at 15/30/60 minutes. Its 60-minute adverse excursion was materially worse. The first summary export had a pivot-key defect; the raw ledger was independently recomputed and the script fix is being reproduced in [run 50673975031](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50673975031). See [the full audit](EXP-0059B-CANDIDATE-A-MATCHED-CONTROL-AUDIT.md), [roadmap](MASTER-RESEARCH-ROADMAP.md) and [experiment register](experiment-register.md). **Candidate A is not promoted; no live strategy is approved.**
