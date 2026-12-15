# EXP-0015 — Market-wide indicator screen

- Workflow: [49522104151](https://github.com/teddyjeremy/btc-okx-market/actions/runs/49522104151)
- Fix commit: `db95382ae1f9cb73f6a072cd2e85a4fd5006983d`
- Artifact ID: `16870240618`
- Status: completed; discovery only; no rule promoted.

## Scope and method

EXP-0014 produced 8,800 completed 5-minute decision rows and 641 columns. EXP-0015 screened 520 eligible numeric features against long and short outcomes at 1, 5, 15, 30, 60 and 180 minutes. The output contains 12,216 feature/split/side/horizon rows. Features cover 1m, 5m, 15m, 1h and 4h price, volume, flow and order-book context, plus lagged OI, positioning, taker-volume, mark/index and funding data.

The screen calculates Spearman correlation, means, medians, win rates and bottom-versus-top quartile differences. Minimum pairwise sample size is 250. Development is Oct1–20; Oct21–31 is previously inspected, not an untouched holdout. Higher-timeframe features use completed bars; hourly OI/positioning/taker feeds are lagged one hour and daily feeds 24 hours.

Forward outcomes start after the completed 5m close, cross half the observed entry and exit spreads, and deduct an additional 2bps stress. They exclude exchange fees, funding cashflows, depth-aware slippage, queue priority, partial fills and latency. Outcomes overlap, so rows are not independent trades.

## Baseline

Mean net bps / win rate, after the simplified spread estimate and extra 2bps stress:

| Horizon | Side | Oct1–20 | Oct21–31 (inspected) |
|---:|---|---:|---:|
| 1m | Long | -2.04 / 25.0% | -2.25 / 25.9% |
| 1m | Short | -1.98 / 24.9% | -1.77 / 29.8% |
| 15m | Long | -1.91 / 41.9% | -2.51 / 41.9% |
| 15m | Short | -2.08 / 41.5% | -1.49 / 45.6% |
| 60m | Long | -1.54 / 47.9% | -3.90 / 43.9% |
| 60m | Short | -2.37 / 43.3% | +0.00 / 49.4% |
| 180m | Long | -0.26 / 50.0% | -5.38 / 47.5% |
| 180m | Short | -3.45 / 43.7% | +1.72 / 48.4% |

Unfiltered entries are weak and regime-dependent. A feature must select a materially better subset and survive full execution replay.

## Main findings

### 1. Near-touch book imbalance: repeatable but too small alone

For 1m long outcomes, best-level book imbalance had Spearman +0.124 in development and +0.116 later; Q4-minus-Q1 mean was +1.07 and +0.92bps. Yet the Q4 long mean remained negative (-1.44 and -1.78bps) after the modelled spread and stress. The short relationship is approximately inverse.

**Meaning:** the visible book contains some immediate information, but a static imbalance snapshot does not overcome assumed costs. Test changes, replenishment, price response per unit flow and spread/depth context rather than use imbalance alone.

### 2. Higher 1h realised volatility: strongest 30–60m short-side lead

For 60m short outcomes, 1h 24-bar realised volatility had:
- Development: rho +0.191; Q4-minus-Q1 +15.74bps; n=968.
- Later inspected: rho +0.258; Q4-minus-Q1 +17.16bps; n=275.
- Q4 mean/median: +6.67/+8.85bps development; +7.84/+10.58bps later.
- Q1 mean: -9.07bps and -9.32bps.

At 30m, Q4-minus-Q1 was +9.43bps and +10.42bps; Q4 mean +3.87bps and +4.86bps.

This gradient repeats, but the later 60m sample is only 275 observations (about 69 in Q4). Volatility may proxy a bearish move, session, or other regime. It is not evidence that volatility alone creates short opportunities.

### 3. Top-trader positioning divergence: candidate crowding/context feature

`positioning_top_position_vs_top_account_1h` equals:

`top-trader long/short position-size ratio - top-trader long/short account ratio`

For 60m shorts: rho +0.111/+0.098; Q4-minus-Q1 +13.11/+14.51bps; n=1,971/2,937. Q4 mean/median was +2.95/-0.20bps in development and +9.99/+3.74bps later. Q1 means were -10.16/-4.53bps.

The top-trader account ratio alone had the opposite short relationship: rho -0.105/-0.099 and Q4-minus-Q1 -14.82/-14.75bps. Top-trader position-size ratio had a positive short-outcome gradient.

This suggests the distinction between account counts and position sizes may matter. It does not identify institutions or prove liquidation. OKX's top-trader cohort is platform-defined. Test whether this difference adds information beyond its component ratios, OI, volatility and price trend.

### 4. Completed higher-timeframe price context: potentially important at 30–60m

For 60m shorts, completed 4h three-bar return (about 12h of prior movement) had rho +0.134/+0.219 and Q4-minus-Q1 +11.61/+24.68bps, n=2,973/1,461. Q4 mean/median was +0.06/+1.55bps in development and +15.91/+15.06bps later; Q1 means were -11.56/-8.78bps.

Short outcomes were better after stronger positive 12h movement than after the weakest 12h movement. This looks counter-momentum for shorts, but may be regime/volatility confounding, not a reversal edge. A separate 1h trend-efficiency feature had a positive 60m long gradient (rho +0.135/+0.162; Q4-minus-Q1 +10.02/+9.58bps), with short outcomes reversed. Test trend efficiency and volatility together.

### 5. Do not mistake a large 180m correlation for profit

The strongest univariate correlation was 4h six-bar return (about 24h prior movement) versus 180m outcome: long rho -0.323/-0.483 and short +0.323/+0.483. But later Q4 short mean was still -14.93bps, only less negative than Q1 (-34.89bps). Q4-minus-Q1 is a sorting gradient, not proof that the selected quartile makes money. Later sample n=251.

## Limits and interpretation

- No causal claims; no standalone entry/exit system.
- No multiple-testing correction across hundreds of features, horizons, sides and splits.
- Features are correlated/duplicated (e.g. generic and 1m-prefixed book imbalance); long/short outcomes are near-mirrors. These are not independent confirmations.
- Unequal feature coverage; n=250 is only a screening floor.
- Fees, funding, depth-aware impact, queue position, partial fills and latency remain excluded.
- One venue, one month; no direct observation of institutions, individual stops or exact liquidation prices.
- The panel does not yet include every conventional indicator. MACD, Bollinger Bands, ADX, Stochastic, CCI, MFI, OBV, VWAP, Donchian/Keltner, Supertrend, Parabolic SAR, Ichimoku, pivots and volume profile still need causal implementation and controlled tests.

## EXP-0016 — next controlled investigation

Do not run another broad leaderboard yet. Predeclare a smaller test of:
1. 1h realised volatility and 1h trend efficiency;
2. completed 4h 12h return and completed 1h return;
3. top-trader account ratio, position-size ratio and their difference;
4. OI change, 5m flow imbalance, spread and near-touch depth.

Deduplicate aliases. Test 30m and 60m long/short outcomes in volatility × trend-direction/efficiency cells, then add positioning/OI only where sample sizes permit. Report cell counts, means, medians, hit rates, tail losses, day concentration and daily block-bootstrap intervals. Compare every combination with its simpler parent to measure incremental value.

Then replay complete non-overlapping trades with delayed entries, spread, fees, depth-aware slippage, funding, stop/target ordering and exits. Use the 1m path for management, not to move the decision earlier. Oct21–31 remains previously inspected; collect a later unseen period before any promotion.

**Decision:** no indicator or strategy promoted. Best leads are (a) 1h realised volatility conditional on trend, (b) top-trader position/account divergence and (c) completed 4h/1h price context. Static near-touch imbalance is too weak by itself at the modelled costs.
