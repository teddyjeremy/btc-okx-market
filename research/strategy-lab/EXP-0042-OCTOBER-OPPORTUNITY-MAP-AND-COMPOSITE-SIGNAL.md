# EXP-0042 — October opportunity map and composite directional signal

**Status:** Research specification / implementation plan. No price-zone ranking or composite score has yet been computed from source data.
**Discovery data:** October 2026 only. November is reserved for independent validation after rules and weights are frozen.
**Primary decision timeframe:** 5-minute. Supporting context: trade/1-second/1-minute, 15-minute, 1-hour and 4-hour.
**Objective:** identify repeatable long and short opportunity locations from actual October price movement, quantify realistic entry/invalidity/exit outcomes, and test whether a transparent multi-factor score improves selection.

## 1. Research question

Where in October could a trader have entered BTC-USDT-SWAP, in which direction, with a defensible invalidation point and sufficient net opportunity after costs? Which observable conditions distinguished favourable moves from similar-looking failures?

This track starts from price movement and opportunity locations, not from a preselected indicator. It must catalogue both upward and downward opportunities, including moves that did not fit known patterns.

## 2. Opportunity map: build the universe before scoring

Construct a chronological event catalogue from October 1–31 using the available 1-minute and 5-minute data. Preserve UTC timestamps and coverage flags. The 5-minute bar is the decision unit; lower-frequency records provide sequencing/context, not replacement decisions.

Candidate location families to label separately:
- prior-day and prior-session highs/lows;
- rolling swing highs/lows and range boundaries, using causal pivots only;
- causal volume-profile POC, VAH, VAL, HVN/LVN approximations and distances;
- breakout, breakdown, retest, failed breakout and failed breakdown;
- sweep-and-reclaim / sweep-and-acceptance;
- trend pullback and continuation;
- range rotation and range-edge rejection;
- liquidity/absorption/replenishment candidates, only after EXP-0041C event-time QA and causal matching;
- volatility expansion/contraction transitions.

No level may use future data. Profile and pivot calculations must be explicitly lagged/causal. Each opportunity records the level's construction time, first approach, trigger time, entry reference, invalidation, and subsequent outcomes.

## 3. Measure actual opportunity, not just signal direction

For every candidate event, compute forward paths at 1m resolution and 5m decision horizons:
- maximum favourable excursion (MFE) and maximum adverse excursion (MAE);
- time to MFE/MAE;
- reachability of 0.5R, 1R, 1.5R, 2R, 3R before invalidation;
- net outcome under explicit spread, fees, slippage and funding assumptions;
- stop-first/target-first ordering using the finest trustworthy available data; if ordering is ambiguous within a bar, mark ambiguous or apply conservative stop-first treatment;
- dynamic exit ablations on identical entry cohorts (structure invalidation, opposing-flow exit, trailing stop after threshold, partial target plus runner). No fixed-time exit is promoted as a strategy.

Use both long and short candidates. Do not cherry-pick only the largest moves. Report counts, coverage, all-event distributions, median and tail outcomes, drawdown, expectancy, profit factor, win rate, reward/risk, trade frequency and date concentration.

## 4. Matched controls and dependence

For each event family, compare to non-event controls matched on date/session, volatility regime, trend/range state and distance-to-level where feasible. Controls must exclude the event timestamp and overlapping forward outcome windows. Cluster/bootstrap by UTC date or non-overlapping event blocks; do not treat every 1m observation as independent. Correct multiple comparisons (e.g. Benjamini–Hochberg) across declared families. Record failed and inconclusive tests.

## 5. Composite directional score (research candidate, not probability)

Create two independent scores at each eligible 5m decision time: long_score and short_score, each on 0–100. A score means **relative evidence points under this model**, not percentage chance of winning.

Initial transparent factor budget to test (not assumed optimal):
- **Location / structure: 20 points.** Proximity to causal levels, quality of retest, range/trend context, room to next opposing level.
- **Aggressive flow: 20 points.** Signed trade flow, CVD/delta, taker activity and persistence/acceleration, evaluated directionally.
- **Liquidity behaviour: 20 points.** Event-time near-touch/depth changes, replenishment, absorption and liquidity acceptance/withdrawal. This block is disabled or marked unavailable until EXP-0041C source QA and causal sequence tests pass.
- **Price response / acceptance: 15 points.** Progress per unit of aggressive flow, rejection/reclaim, hold above/below level, follow-through.
- **Positioning: 10 points.** OI change and account/top-trader ratios; only active where hourly data is available and properly lagged. Before October 13 coverage, mark unavailable, never zero or imputed as neutral.
- **Regime / volatility / session: 10 points.** Trend/range state, realised volatility and UTC session context; session effects must be tested, not presumed.
- **Execution feasibility: 5 points.** Spread, visible depth, expected slippage and room to target after costs.

Long and short sub-scores must use mirrored directional evidence where appropriate, but factors need not be exact mathematical opposites. A factor can be neutral, adverse, unavailable or supportive. Missing data must not silently contribute zero. Publish a separate coverage_confidence / available-weight fraction with every score and minimum coverage gate.

Test equal-weight/transparent rules first. Avoid double-counting highly correlated features (e.g. CVD, signed volume and taker imbalance). Any learned weights must be fit only on earlier chronological development blocks, with date-grouped/purged validation. Freeze weights before November. Do not optimize on November.

## 6. Score interpretation and opportunity tiers

Initial operational labels for analysis only:
- 0–39: weak evidence;
- 40–59: mixed / watch;
- 60–74: candidate;
- 75–100: high-confluence candidate.

These cutoffs are provisional bins, not calibrated probabilities or trade permissions. Require minimum data coverage, acceptable execution feasibility, and explicit invalidation. A high score with poor reward-to-risk or insufficient room to target is rejected. If long and short scores are both high, label conflict/transition rather than force a direction. If both are low, no trade.

Later, if enough independent outcomes exist, calibrate scores to empirical outcome frequencies using chronological out-of-sample data and reliability diagrams / Brier score. Only then may the interface show an estimated probability, with uncertainty and sample count.

## 7. Avoid leakage and selection bias

- October is discovery, not a pristine holdout; October 21–31 has already been inspected in prior work.
- Use expanding/rolling chronological splits within October as robustness diagnostics, clearly labelled as reused discovery data.
- Freeze event definitions, feature transformations, weights, thresholds, cost assumptions and exit logic before November.
- November is independent validation. Never revise rules based on November results and continue calling it validation.
- Use only OKX-native/free data already collected; no paid data services.
- Preserve raw timestamps, native units and component coverage. OI/positioning/taker hourly fields start around October 13; never backfill them into early October.
- No news or external narrative features.

## 8. Deliverables

1. opportunity_catalogue with one row per candidate event and complete provenance.
2. opportunity_zone_summary ranking level families by net outcomes, repeatability, date coverage and drawdown.
3. long_short_score_timeseries with component contributions, missingness and coverage confidence.
4. score_bucket_report comparing outcomes across score bands and long/short directions.
5. entry_exit_ablation on identical cohorts with realistic costs and explicit stop/target ordering.
6. date_replication_report showing which families survive different October date blocks.
7. A concise plain-language report with actual examples and charts, plus all scripts/tests and failed-test records in GitHub.

## 9. Promotion gate

No setup is promoted because it has a high score or attractive gross MFE. It must:
- have adequate event count and representation across multiple UTC dates;
- show positive net expectancy after conservative execution costs;
- have a credible reward-to-risk profile and tolerable MAE/drawdown;
- survive matched controls, overlap-aware inference and multiplicity correction;
- remain directionally and economically consistent across chronological October blocks;
- have no critical data-coverage or event-ordering defect;
- be frozen and then independently tested on November.

A 3:1 target is a research objective, not an assumed achieved result. No strategy can promise certainty.

## 10. Immediate sequence

1. Finish the current EXP-0041C source replay and event-state QA; do not enable unvalidated liquidity features.
2. Build the broad October price-movement/opportunity catalogue from causal 1m/5m data, including ordinary and failed moves.
3. Rank candidate location families by net reachable opportunity before adding complex participant features.
4. Add the two directional scores and publish their component explanations and missing-data coverage.
5. Test simple baselines against the composite score on identical chronological samples.
6. Run dynamic exit ablations and matched controls.
7. Record negative results; freeze a small number of candidate rules for November validation.

**Current finding:** this document defines the research design. It does not claim that any October zone, score threshold or strategy is profitable.

## 11. Risk-first evaluation: a 50% win rate can be profitable

The objective is not to maximize win rate. A strategy may be viable near 50% winners if average winners are materially larger than average losers and execution costs are controlled. Evaluate entry quality, invalidation and exit management jointly.

For every trade define initial risk R as the entry-to-initial-stop distance, converted consistently to bps/notional. Report net trade outcomes in R after fees, spread, slippage and funding. Mandatory metrics: win rate; average net winner R; average net loser R; payoff ratio; expectancy; profit factor; cumulative R; maximum drawdown R; longest losing streak; tail loss/expected shortfall; trade count and date concentration; MAE/MFE in R; and whether stop or target was reached first.

Illustration only: 50% wins with +3R average winners and -1R average losers has +1R expectancy before omitted costs. 50% wins with +1R winners and -2R losers has -0.5R expectancy. Never optimize hit rate alone or assume a nominal 3R target is reachable.

### Initial risk and invalidation
- Initial stop belongs where the setup thesis is invalidated, not at an arbitrary fixed percentage or time.
- Stop distance determines position size; never widen the stop after entry to avoid realizing a loss. No averaging down.
- Exit when a predeclared structural invalidation condition occurs, even before the protective stop if the rule specifies it.
- Use volatility/spread buffers only when causal and validated. Reject entries whose next realistic opposing level does not offer sufficient net reward after conservative costs.

### Dynamic management families on identical entry cohorts
1. Structural invalidation exit.
2. Hard protective stop plus structural early exit.
3. Break-even transition only after a predeclared favourable excursion, accounting for fees/spread.
4. Volatility-aware trailing stop behind causal swing/volatility structure.
5. Opposing-flow exit when independently defined opposing flow and price acceptance weaken the thesis; unvalidated EXP-0041C liquidity features remain disabled.
6. Partial profit plus dynamically managed runner.

Compare every policy on identical entries. Use 1m paths and the finest trustworthy event sequencing. If stop/target ordering is ambiguous within a bar, mark ambiguous or conservatively apply stop-first. Fixed-time exits are not the primary strategy; time may only be a separate risk safeguard.

### Composite signal percentage
Long_score and short_score are 0–100 evidence/confluence scores, not win probabilities. A score of 80 must never be presented as an 80% chance of winning. Publish component contributions, missing-data coverage and directional conflict. Judge score buckets by net expectancy and payoff ratio, not just win rate. Report sample count, distinct dates, win rate, average winner/loser R, expectancy R/trade, profit factor, drawdown and cost sensitivity. Only after chronological out-of-sample calibration may a separate empirical probability estimate be shown, with uncertainty and sample count.

### Risk-policy evaluation
After signal/exit rules are frozen, test fixed-fractional equity-risk scenarios such as 0.25%, 0.5% and 1% per trade as simulations, not recommendations. Preserve clustering in drawdown/risk-of-ruin resampling. Start with one position at a time; evaluate overlapping entries separately.

Every promoted candidate must show score threshold, trade count, distinct dates, win rate, average winner/loser R, payoff ratio, expectancy R, profit factor, maximum drawdown R, worst loss, longest losing streak, average hold, net bps/trade and cost stress. A near-50% win-rate system is acceptable only if net expectancy and drawdown remain robust across chronological October blocks and independent November validation.

**Status:** this changes the research objective and evaluation design; it does not claim a profitable strategy has been found.


## 12. High-asymmetry opportunity objective — 5R and 10R research (2026-12-17)

The user's clarified objective is **low-frequency, high-quality opportunities**, not maximizing trade count. Treat 5R and 10R potential reward-to-initial-risk as explicit aspirational research tiers, while testing whether they are actually reachable and repeatable. A sample outcome such as 7 winners and 3 losers in 10 trades is an illustration of the desired combination, not a promised win rate or a required optimization target.

### Opportunity selection
- Catalogue all eligible long and short events first; do not filter away ordinary or failed events before measuring them.
- Rank opportunities by net expected value, payoff distribution, tail risk, drawdown and date/regime replication—not by gross MFE or score alone.
- Report separately the fraction reaching 2R, 3R, 5R and 10R **before** the invalidation/stop, plus time-to-target, adverse excursion beforehand, and whether a realistic entry was available.
- For 5R/10R candidates, measure target reachability after conservative fees, spread, slippage and funding; include realistic stop distance and price path. A nominal distant target is not a captured win.
- Report opportunity frequency per day/week/month and the waiting time between qualifying setups. Do not relax thresholds merely to increase trade count.

### Loss control and trade management
- Define initial R at entry from a causal structural invalidation level plus a validated execution/volatility buffer. Position size is derived from this initial risk.
- Never widen the protective stop or average down after entry. Test early thesis invalidation separately from the hard protective stop, and record why each exit fired.
- Compare dynamic stop/trail/partial-exit/runner policies on identical entry cohorts. A winner that reaches 5R or 10R in hindsight counts only what the causal exit policy could actually capture.
- Include gap/latency and stop-through stress where supported; report worst loss and tail loss, not just average loss.

### Required score and strategy reports
For each score bucket and each candidate setup, publish trade count, distinct dates, frequency, win rate, average net winner R, average net loser R, payoff ratio, expectancy R/trade, profit factor, maximum drawdown R, worst loss, longest losing streak, MAE/MFE, 2R/3R/5R/10R reach rates, net bps after costs, and sensitivity to cost assumptions. Report long and short separately.

A 7/10 win-rate aspiration combined with 5R/10R winners is a hypothesis to evaluate, not a condition to force through parameter tuning. Also report less frequent systems with lower hit rates if their net expectancy and drawdown are stronger. The composite 0–100 score remains evidence/confluence, not a probability. Optimize for robust net expectancy and controlled downside, with trade frequency as a descriptive constraint rather than the objective.

**No 5R/10R edge is currently established.** This section changes the research target and reporting requirements only.
 

## 13. Data-derived holding period and multi-timeframe policy (2026-12-17)

The examples of 30 minutes, one hour and two hours are illustrative, not fixed requirements or preselected buckets. **Derive the actual holding-period distribution from the October opportunity catalogue and trade-path replay.** Do not hard-code a preferred duration or force trades to last a chosen number of minutes.

- The 5-minute timeframe is the primary decision timeframe. Entry/exit timing can use 1-minute and event/trade/book sequencing. Completed 15-minute, 1-hour and 4-hour candles provide higher-timeframe context, not substitute entry decisions.
- For each candidate setup and exit policy, report realised holding time, time-to-target, time-to-invalidation, MFE/MAE path, and the distribution of outcomes by actual elapsed time.
- Analyse a broad enough path to discover where the edge exists. Then determine whether the best net opportunities naturally resolve in minutes, tens of minutes or a few hours.
- The intended strategy is short-term, approximately within the prior 1-minute to 3-hour research envelope. This is a broad research boundary, not a fixed hold time. An 8-hour hold is outside the intended strategy objective.
- A time-based maximum may be tested as a risk safeguard, but it must not replace structural invalidation or dynamic trade management. Do not use fixed-time exits as the primary strategy.
- Test whether a trade reaches 2R/3R/5R/10R before invalidation within the empirically observed holding horizon, after costs. Count only what a causal exit policy could capture.
- Report holding-time distributions separately by long/short, setup, volatility/regime and exit policy. Avoid selecting a time bucket after looking at all outcomes without chronological validation.

The goal is to derive the useful trade duration from actual 5m-decision opportunities and their supporting lower/higher timeframe evidence—not to assume it in advance.

**Status:** binding research design; no strategy performance is implied.


## 12. Implementation status — EXP-0043

The first executable catalogue implementation is now committed as EXP-0043:
- `scripts/build_exp0043_opportunity_catalogue.py`
- `.github/workflows/exp0043-opportunity-catalogue.yml`
- `research/strategy-lab/EXP-0043-OCTOBER-5M-OPPORTUNITY-CATALOGUE.md`

It starts with causal 12-bar range breaks, range-edge rejection and range expansion. It records both directions, uses the next observed second after the completed 5m close, and measures midpoint MFE/MAE and 1R/2R/3R reachability out to 180 minutes. This is an implementation milestone only: no empirical results have been generated yet, no family is ranked, and no composite score or strategy is promoted. The workflow must be run against the validated Q3 one-second artifact before we can report counts or outcomes.


## EXP-0043 first results — run 50090643372

The first full October catalogue completed successfully: 2,892 events across all 31 dates from 8,832 complete 5m bars. The 12-bar high-rejection short family had 539 events and low-rejection long had 572. Their median initial structural risk was ~4.0bps; median MFE reached 2R in 30m on 59.9% and 58.0% of event paths respectively. But median 60m MAE was approximately -3.94R and -3.89R, respectively. These are favourable-excursion statistics, not target-before-stop win rates. The breakout/breakdown definitions showed only 2.2–2.8% 30m 2R MFE reachability and wide median structural risk (~37–38bps).

No family is promoted. The rejection results are vulnerable to tiny-stop execution costs, overlapping events, and severe adverse excursions. The required next test is sequential first-passage (+1R/+2R/+3R before -1R/-1.5R/-2R), spread/fee/slippage stress, matched non-event controls and date-clustered inference. Full details: `research/strategy-lab/EXP-0043-OCTOBER-FIRST-RESULTS-AUDIT.md`.

The workflow's first successful run did not execute the synthetic pytest step despite tests being present. The workflow has now been amended to install pytest and run `tests/test_exp0043_opportunity_catalogue.py` before building; this amendment is not yet verified by a subsequent run.
