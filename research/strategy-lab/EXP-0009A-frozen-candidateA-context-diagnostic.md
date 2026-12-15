# EXP-0009A — Frozen Candidate A Context Diagnostic

**Instrument:** OKX BTC-USDT-SWAP  
**Source:** corrected EXP-0007 expanded-context artifact from run 49494053460  
**Analysis:** EXP-0009 frozen-entry workflow, run 49498314025  
**Selection:** CAND_A, completed 5-minute return agrees, 60-minute time exit  
**Status:** Exploratory diagnostic. No feature filter promoted.

## 1. Purpose

The integrated synthesis proposed testing liquidity, flow, OI and positioning on the same frozen Candidate A entries. This avoids a common comparison error: changing the entry filter and then attributing a different trade sample's results to a new context metric.

This diagnostic selects only:
- Candidate: `CAND_A_downtrend_midvol_long_mom6_q1`
- Entry filter: `m1_5m_return_agrees`
- Exit: time exit, 60-minute maximum hold
- Outcome: `net_after_spread_cost_and_funding_estimate`

The selected ledger contains 40 distinct entry timestamps: 20 in October 1–20 development and 20 in October 21–31, a previously inspected segment. The latter is not an untouched holdout.

## 2. Frozen benchmark result

| Segment | Trades | Win rate | Mean net bps | Median net bps | Profit factor |
|---|---:|---:|---:|---:|---:|
| Development Oct 1–20 | 20 | 65.0% | +13.99 | +10.28 | 3.38 |
| Later inspected Oct 21–31 | 20 | 65.0% | +18.26 | +12.67 | 3.13 |

The outcome field includes the replay's spread crossing, the additional 2 bps round-trip stress and the existing funding estimate. Funding treatment remains provisional. These are trade-level descriptive results, not portfolio returns.

A trade-resampling bootstrap for the mean produced:
- Development: approximately +0.68 to +27.50 bps.
- Later inspected segment: approximately −1.39 to +40.88 bps.

These intervals are wide. They treat individual trades as resampling units and do not account for dependence between nearby market events, selection bias, parameter search or the fact that the later segment has already been inspected. They must not be read as a robust confidence interval for future performance.

The selected sample is not the same as the unfiltered Candidate A baseline. It is the completed-5m-return-confirmed variant. Its results should not be mixed with unfiltered or last-minute confirmation variants.

## 3. What the context features show

Feature diagnostics use Spearman rank correlation between the value observed before entry and the eventual net trade outcome. Top and bottom quartiles are descriptive slices of very small samples, not optimized thresholds.

### 3.1 Open interest: long-horizon expansion is worth further study, but it does not yet replicate cleanly

| Feature | Development n / rho | Later n / rho |
|---|---:|---:|
| 1h OI contract change over 1h | 11 / +0.182 | 20 / −0.093 |
| 1h OI contract change over 4h | 10 / −0.103 | 20 / +0.170 |
| 1h OI contract change over 12h | 10 / −0.030 | 20 / +0.429 |
| 1h OI contract change over 24h | 9 / +0.783 | 20 / +0.162 |

The 24-hour OI-contract-change association is very strong in the development subset but is much weaker in the later subset. The development value uses only nine observations. It is not evidence for a reliable threshold.

The 12-hour change is more positively associated in the later subset, but it is near zero in development. The direction of the association therefore depends on the horizon and segment. We should retain multi-horizon OI as a research variable, not reduce it to “rising OI is good for longs.”

This also needs careful interpretation: the contract-count series measures open contracts, not which side initiated them. USD-notional OI can move mechanically with price, so contract-count and USD measures must remain separate.

### 3.2 Positioning: top-trader position ratio leans negative, but development evidence is weak

| Feature | Development n / rho | Later n / rho |
|---|---:|---:|
| All-account long/short account ratio | 11 / +0.082 | 20 / +0.063 |
| Top-trader long/short account ratio | 11 / −0.136 | 20 / +0.084 |
| Top-trader long/short position ratio | 11 / −0.082 | 20 / −0.209 |

The top-trader position-size ratio has a negative association in both subsets, but it is weak in development and only modest in the later subset. The all-account ratio is close to zero in both.

This is not strong enough to add a positioning filter. The ratios are exchange aggregates and do not identify institutions, their individual trades, hedges, entry prices, stop locations or realised PnL.

### 3.3 Liquidity: microprice and spread show some repeated direction, but neither is ready as a rule

| Feature | Development n / rho | Later n / rho |
|---|---:|---:|
| Spread | 20 / +0.263 | 20 / +0.250 |
| Microprice basis | 20 / −0.141 | 20 / −0.268 |
| Bid depth at 10 levels | 20 / +0.008 | 20 / −0.098 |
| Ask depth at 10 levels | 20 / +0.054 | 20 / +0.189 |
| 60s bid-depth change | 20 / −0.143 | 20 / +0.095 |
| 60s ask-depth change | 20 / +0.114 | 20 / −0.153 |
| Pressure ratio | 20 / +0.045 | 20 / +0.162 |

Spread has a positive rank association in both samples, but this must not be interpreted as “trade when spreads are wide.” Wider spreads can coincide with volatility, stressed conditions, or larger subsequent moves, while simultaneously making execution worse. A causal or incremental test would need to control for volatility and measure executable fills.

Microprice basis is negatively associated in both samples. For this long strategy, a more negative microprice basis at entry may be consistent with near-term sell-side pressure, but the association is small and not a tested interaction with absorption or reclaim. It is a candidate context descriptor only.

Static bid/ask depth and 60-second depth changes do not show a stable direction across both segments. Snapshot changes also cannot distinguish executions from cancellations or new limit orders. They cannot independently prove absorption or replenishment.

### 3.4 Flow: pressure ratio and flow imbalance do not add a stable entry filter

Flow imbalance had near-zero association in development and a weak negative association in the later segment. Pressure ratio was weakly positive in both, but the correlations were small. Trade count and total flow showed modest positive associations in the later sample, not enough to infer that higher activity improves this reversal setup.

This reinforces the earlier Q3 result: pressure must be judged by the price response and liquidity behaviour it produces. The raw amount of aggressive activity is not enough.

### 3.5 Mark/index premium and funding

Mark/index premium had near-zero association in development and a weak negative association in the later segment. Funding-rate association changed sign between segments. Neither is supported as a standalone entry filter. Funding cashflow calculations remain provisional.

## 4. Integrated interpretation

The frozen-entry test does **not** show that one added context feature reliably separates the better Candidate A trades from the worse ones across both October segments.

The most interesting clues are:
1. Long-horizon OI contract changes (12h/24h), whose associations vary substantially by segment and sample availability.
2. Top-trader position-size ratio, which is negatively associated in both subsets but weak in development.
3. Microprice basis and spread, which have repeated correlation signs but could be proxies for volatility or short-term pressure rather than independent predictive signals.

No single feature has enough stable evidence to be added as a mandatory filter. In particular, the OI 24h result must not be used as a threshold based on nine development trades.

## 5. What this experiment did not test

- It did not identify individual institutional accounts or their realised PnL.
- It did not directly observe historical stop orders or liquidation prices.
- It did not reconstruct order-by-order absorption or queue replenishment. One-second book snapshots cannot fully separate executions, cancellations and new orders.
- It did not parse the 400/5000-level archives.
- It did not test event sequences around swing highs/lows, equal highs/lows, range sweeps or acceptance/reclaim.
- It did not test incremental predictive value with a properly powered out-of-sample sample.
- It did not create a new stop/target execution simulation. The selected 60-minute time-exit outcomes inherit the existing replay's assumptions.

## 6. Next controlled test

Do not tune thresholds from these 40 trades. The next experiment should move from entry-time snapshots to event sequences:

1. Use the frozen Candidate A events as anchors.
2. For each event, reconstruct the preceding 5m and 1m path, prior-second order book, and individual trade bursts.
3. Measure whether aggressive flow is followed by price progress, diminishing impact, opposing depth recovery, spread changes and reclaim/failure at nearby structure.
4. Parse 400/5000-level depth around the same timestamps and compare its incremental value with the 50-level book.
5. Classify events using only pre-entry evidence as pressure-continuation candidate, absorption candidate, sweep/reclaim candidate or ambiguous. Use post-entry path only to score the event.
6. Test the three mechanism families separately, then a small predeclared set of interactions.
7. Keep all thresholds fixed across chronological splits and require a genuinely new data period before promotion.

**Decision:** Candidate A remains the frozen benchmark. No liquidity, flow, OI, positioning, funding or premium feature is promoted as an entry filter by EXP-0009A.
