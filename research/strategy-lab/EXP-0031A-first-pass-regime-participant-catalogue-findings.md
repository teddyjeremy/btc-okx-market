# EXP-0031A — first-pass regime and participant-footprint catalogue

**Status:** completed descriptive catalogue; all candidate patterns remain unvalidated.  
**Run:** [49817743035](https://github.com/teddyjeremy/btc-okx-market/actions/runs/49817743035), successful.  
**Final de-duplicated run:** [49819308065](https://github.com/teddyjeremy/btc-okx-market/actions/runs/49819308065), successful. **Artifact:** 17010082219.

**Important correction:** the earlier run-4 catalogue counted held hourly OI/positioning values repeatedly on multiple 5m bars. That inflated several OI/cohort event counts and made the initial forced-flow and price/OI outcome figures below unreliable. The corrected builder now emits hourly-context labels at most once per UTC hour/continuous segment and exports the diagnostic features. All corrected counts and OI-dependent outcomes below supersede the preliminary figures from run 4.

## What was built

The catalogue labels completed 5m bars using past-only thresholds and structural context: strong up/down regimes, range/compression, high volatility, upside/downside breaks, failed breaks, aggressive-flow events, low price progress relative to aggressive flow, trend-following and RSI attention contexts, depth changes, price/OI quadrants, account/top-trader positioning divergences, funding/basis extremes and a forced-flow candidate proxy.

The 8,800-row panel spans 1 October 00:05 to 31 October 16:00 UTC. October 21–31 was previously inspected and is diagnostic, not a clean holdout.

## Coverage discipline

The catalogue's coverage.rows=5,151 for hourly OI and positioning means 5m panel rows with a non-null lagged hourly value. It does **not** mean 5,151 independent hourly observations. The underlying hourly source contains 441 observations beginning 13 October 15:00 UTC for OI and similar coverage for account/top-trader ratios. These values are held across multiple 5m bars. Daily OI is a separate, coarser feed and cannot be used as intraday confirmation.

Funding and mark/index premium were present on all 8,800 panel rows. This does not mean the underlying funding source updates every five minutes; the last known value is carried forward causally.

No dedicated historical liquidation feed is available. The forced-flow label is a conjunction of low-tail hourly OI change, high absolute aggressive flow and high volatility; it is not an observed liquidation.

## Descriptive observations worth testing

The forward outcomes below are the EXP-0014 spread-crossed return estimates with an additional 2 bps stress. They are **not** actual fills, and the stress columns exclude account-specific fees and funding cashflows. Events are overlapping 5m states; repeated rows are not independent trades. No matched controls, non-overlap replay or multiple-testing correction has yet been applied.

### 1. Failed upside breakout — possible short-side rejection

- 17 labels across only 4 UTC dates (15 development, 2 later diagnostic).
- Short direction at 15m: mean +2.34 bps, median +3.17 bps, 64.7% positive, p10 -9.77 bps.
- Short direction at 30m: mean +5.72 bps, median +3.73 bps, 76.5% positive, p10 -9.77 bps.
- At 60m the mean turned to -2.69 bps; the 180m mean was -7.18 bps.

This is consistent with an initial rejection after a breakout attempt, but it does not establish a reliable fade. Four dates and 17 events are far too few for promotion. The reversal after 30m also means any future test must examine the path and dynamic exit, not just fixed-horizon returns.

### 2. OI contraction + large flow + high volatility — too rare after de-duplication

- Only **5 hourly-context event bars across 5 dates** remain after preventing held hourly OI values from being counted repeatedly.
- The 30m long outcome was +4.56 bps mean but -11.04 bps median, 40% positive, p10 -48.02 bps.
- The 60m long outcome was +50.16 bps mean, +13.95 bps median, 80% positive, p10 -13.55 bps; at 180m mean +66.23 bps, median +34.25 bps, p10 -20.32 bps.
- These are only five observations, with extreme skew. The short-side outcomes were correspondingly poor, but also only five observations.

The five events show mixed signed flow and price context; all five have positive progress in the aggressor's direction under the current definition. This is **not** evidence of passive absorption. The sample is too small for inference, and the large 60m/180m means may be driven by one or two observations. We must inspect each path and compare with controls before any interpretation. No liquidation event was directly observed.

### 3. Price down + OI up — weak later long skew, not a standalone signal

- **120 de-duplicated hourly-context event bars across 19 dates**, instead of 1,463 repeated 5m states.
- Long at 60m: +0.19 bps mean, +0.96 median, 50% positive, p10 -41.42 bps.
- Long at 180m: +2.62 bps mean, +5.62 median, 55.6% positive, p10 -62.67 bps.
- Short at 180m: -6.32 bps mean, -9.64 median, 40.7% positive, p10 -56.82 bps.

This leaves a modest long-side skew at the longest horizon, but the adverse tail is large and the effect is not yet compared with matched price-down controls. Rising OI does not reveal whether new positions are longs or shorts.

### 4. Cross-cohort positioning divergence — intriguing but only four dates

Top-trader account ratio versus all-account ratio divergence falls to **35 hourly-context events across 4 dates** after de-duplication. Short at 180m shows +17.54 bps mean, +9.47 median, 65.5% positive, but p10 is -45.23 bps. Long at 180m is -21.21 bps mean. This is a potentially interesting asymmetry, but only four active dates means it could be a single-regime artifact.

Top-trader position-versus-account divergence has 414 hourly-context events across 18 dates; its 180m means are negative on both sides (-2.75 bps long, -0.93 bps short). The all-account-long/top-position-short state has 425 events across 19 dates, while the opposite state has zero events in this month. That asymmetry needs a ratio-distribution and source-schema audit before any crowding interpretation.

### 5. Aggressive flow with low progress — timing matters

The catalogue found 76 labels across 25 dates. Long outcomes were mildly positive at 15m (+2.27 bps mean) but negative by 60m; short outcomes were negative early and had a highly skewed +11.93 bps mean at 180m, with p10 -66.98 bps. The current label does not distinguish whether aggressive buyers or sellers were responsible. Next test must split signed aggressor direction, price progress in the aggressor's direction, and what the book did immediately afterward.

### 6. Strong trend labels did not imply immediate continuation

The raw strong-up context had 576 labels across 23 dates. Long mean return was -4.88 bps at 60m and -10.18 bps at 180m; short mean at 180m was +6.35 bps. Strong-down labels did not show a symmetric continuation edge. This could reflect trend exhaustion, label timing, volatility clustering or the outcome construction; it is not enough to claim that fading trends works. A causal event-onset and matched-control test is required.

## Breakout sample scarcity

Only 23 upside breakouts, 7 downside breakdowns, 17 failed upside breakouts and 4 failed downside breakdowns were labelled. These events occur on very few dates. Any large win-rate or mean-return estimate from these small groups is unstable. We should not tune thresholds to make the counts larger after seeing their outcomes.

## What this says about participant behaviour — and what it does not

The first-pass data suggests a useful distinction between:
- public reference/context states (trend, RSI, profile, prior highs/lows);
- aggressive participation (signed flow and flow intensity);
- price response (progress or failure to progress);
- positioning change (OI and account/top-trader ratios);
- available liquidity response (depth changes);
- potential forced-flow conditions (only a proxy).

These dimensions should be joined as a sequence. For example, high aggressive selling plus falling price and rising OI is different from high aggressive selling with little downside progress and replenishing bid depth. The latter may be consistent with absorption; neither identifies a specific institution. We must test competing explanations such as hedging, basis arbitrage, ordinary volatility and data aggregation.

## Required corrections before treating these as event statistics

1. Hourly OI and positioning are now de-duplicated to at most one context event per UTC hour/continuous segment. Source coverage remains 441 hourly OI observations and 440 observations for each account/top-trader ratio, not thousands of independent 5m events.
2. Event CSVs now export signed flow, flow imbalance, aggressor-aligned price progress, OI, account ratios, depth changes, basis, funding, ATR/RSI and returns for audit.
3. Depth labels are named bid/ask depth replenishment/withdrawal proxies, not market-maker actions. A depth change alone cannot distinguish cancellations, executions or a particular liquidity provider.
4. Outcome columns are explicitly spread-crossed +2bps stress estimates, not net returns; account fees and funding are absent.
5. EXP-0031B now matches each event to up to three same-date/same-half-hour controls using only prior-bar volatility, spread, depth, return, ATR, range position and EMA context. Daily-cluster uncertainty and 180m non-overlap sensitivity are included. The matched-control workflow is running; no result is claimed yet.

## Decision

No EXP-0031 setup is promoted. The highest-priority next tests are:

1. Price down + OI up, de-duplicated and matched to comparable pre-state controls; current long skew is small and tail risk is substantial.
2. Failed upside breakout short, with only 17 events over four dates; test matched controls and the 15–30m rejection/reclaim path before considering a quote-side replay.
3. Top-trader account ratio versus all-account divergence, only 35 events over four dates; audit the underlying ratios and controls before interpretation.
4. OI-contraction/large-flow/high-volatility, now only five events after de-duplication; keep as case-study inspection, not a statistical candidate.
5. Aggressive flow with low progress, split by buyer/seller aggression and joined to depth replenishment/withdrawal.

These are research priorities, not trade recommendations. October remains discovery-only; all final rules need untouched later dates and exact execution-cost replay.
