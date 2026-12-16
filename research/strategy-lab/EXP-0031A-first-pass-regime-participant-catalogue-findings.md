# EXP-0031A — first-pass regime and participant-footprint catalogue

**Status:** completed descriptive catalogue; all candidate patterns remain unvalidated.  
**Run:** [49817743035](https://github.com/teddyjeremy/btc-okx-market/actions/runs/49817743035), successful.  
**Artifact:** 17008958294 (exp0031-participant-regime-catalogue-49817743035).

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

### 2. OI contraction + large flow + high volatility — possible forced-deleveraging aftermath

- 57 labelled 5m rows across 10 dates (27 development, 30 later diagnostic).
- Long direction at 30m: mean +9.91 bps, median +5.35 bps, 61.8% positive, p10 -21.13 bps.
- Long direction at 60m: mean +22.82 bps, median +9.01 bps, 61.8% positive, p10 -25.60 bps.
- Short direction was strongly negative: mean -13.83 bps at 30m and -26.49 bps at 60m.

This is a high-priority hypothesis, not proof of liquidation or a guaranteed long. The event definition uses an hourly OI contraction threshold plus 5m flow and volatility. Since the hourly value is held over 5m bars, these 57 labels may include repeated states from the same hourly observation. The next experiment must collapse to one observation episode per new hourly context, inspect the sign of flow and price progress, and compare with matched controls before drawing any conclusion.

### 3. Price down + OI up — possible crowded-position / later-reversal context

- 1,463 5m labels, but hourly OI is repeated across 5m rows and must be de-duplicated by observation episode.
- Long direction at 180m: mean +6.54 bps, median +2.97 bps, 53.1% positive, p10 -60.89 bps.
- Short direction at 180m: mean -10.21 bps, median -6.99 bps, p10 -70.03 bps.

This is consistent with a possible later rebound after price weakness while open interest expands, but the extreme adverse tail and overlapping hourly states are major warnings. OI alone cannot say whether new positions are longs or shorts.

### 4. Cross-cohort positioning divergence — too few independent dates

Top-trader account ratio versus all-account ratio divergence produced 405 5m rows but only 4 active dates. The short-side 180m mean was +13.09 bps, with median +2.45 and p10 -42.96 bps. This is not robust evidence; it needs hourly episode de-duplication and a control group. The top-trader position-versus-account divergence label also occurs on thousands of held 5m rows and must not be counted as thousands of independent observations.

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

1. Hourly OI and positioning are held across multiple 5m bars. Add a one-observation-per-hour episode key or retain source observation timestamps; never treat repeated 5m rows as independent hourly observations.
2. Export the actual diagnostic features (signed flow, flow imbalance, price progress, OI, account ratios, depth changes, basis, funding, ATR/RSI and returns) alongside each event. The current event CSV is too thin to audit the participant hypothesis.
3. Rename the current depth-change labels as bid/ask depth replenishment/withdrawal proxies, not market-maker actions. A depth change alone cannot distinguish cancellations, executions or a particular liquidity provider.
4. Label outcome columns as spread-crossed +2bps stress returns, not net returns; account fees and funding are absent.
5. Match controls on strictly pre-event conditions, bootstrap by UTC day, test non-overlap, and correct for the family of hypotheses. Then replay only the strongest small set with exact bid/ask and dynamic structural exits.

## Decision

No EXP-0031 setup is promoted. The highest-priority next tests are:

1. OI contraction + high aggressive flow + high volatility, de-duplicated to hourly observations and split by aggressor direction/price progress.
2. Price down + OI up, de-duplicated and matched to comparable price-down states without OI expansion.
3. Failed upside breakout short, with a path study of rejection, acceptance/reclaim, and the point where the initial short thesis fails.
4. Aggressive flow with low progress, separated into buyer and seller aggression and joined to depth replenishment/withdrawal.

These are research priorities, not trade recommendations. October remains discovery-only; all final rules need untouched later dates and exact execution-cost replay.
