# EXP-0012: broad entry-feature diagnostics across four frozen 5m candidates

## Purpose and sample

This analysis uses the compact EXP-0007 enriched trade ledger from workflow run [49491353935](https://github.com/teddyjeremy/btc-okx-market/actions/runs/49491353935), artifact `16855138133`. The ledger contains 46,760 replay rows across four pre-defined 5-minute candidate families, with 125 columns including 5m/1m features, book depth/imbalance, book changes, flow, OI, positioning, funding, mark/index basis and net outcome.

For a consistent first comparison, this diagnostic selects:
- no additional entry filter (`entry_filter=none`);
- stop/target exit model;
- maximum hold of 60 minutes;
- long and short candidate families kept separate;
- development Oct 1–20 and later Oct 21–31 reported separately.

This produces 6,129 trade rows. The four candidate families are:
- A: downtrend / middle volatility / long momentum lower-quintile candidate (long);
- B: range / middle volatility / short momentum upper-quartile candidate (short);
- C: downtrend / middle volatility / short momentum upper-quintile candidate (short);
- D: range / middle volatility / short momentum upper-quartile candidate (short; different lookback).

This is an entry-feature diagnostic, not a fresh independent backtest. Signals can overlap in time and therefore are not statistically independent. The later October segment was previously inspected and is not a pristine holdout. Correlations are exploratory and must not be treated as p-values, causal effects or ready-to-trade thresholds.

## 1. Baseline outcomes before adding indicators

Net outcome below includes the EXP-0007 spread-cost and provisional funding estimate.

| Candidate | Split | Trades | Win rate | Mean net bps |
|---|---|---:|---:|---:|
| A long | Development | 421 | 49.4% | -0.20 |
| A long | Later inspected | 488 | 45.3% | -0.47 |
| B short | Development | 1,340 | 50.7% | +0.43 |
| B short | Later inspected | 897 | 47.9% | -1.32 |
| C short | Development | 485 | 40.2% | -1.71 |
| C short | Later inspected | 440 | 47.0% | -1.96 |
| D short | Development | 1,200 | 51.4% | +0.80 |
| D short | Later inspected | 858 | 42.9% | -2.80 |

The most important first result is not an indicator: the unfiltered 60-minute stop/target baseline weakens in the later inspected segment for all four candidates. B and D move from slightly positive average net results to negative; A remains slightly negative; C remains negative. A filter that looks good only in the development period is not enough.

## 2. Strongest development-period feature relationships

The table shows the largest absolute Spearman rank correlations with net outcome within each candidate's development sample. Only features with at least 30 non-missing rows are included.

| Candidate | Feature | n | Spearman rho | Directional interpretation |
|---|---|---:|---:|---|
| A long | 24h hourly OI contract change | 203 | +0.303 | Higher OI change associated with better outcomes in this split |
| A long | 1h OI contract change | 236 | +0.221 | Same positive direction, weaker |
| A long | Bid depth at 20 levels | 421 | +0.165 | Weak positive association |
| B short | 4h hourly OI contract change | 644 | +0.179 | Weak positive association |
| B short | Daily OI contract change | 1,250 | +0.172 | Weak positive association |
| B short | Top-trader account ratio | 653 | -0.139 | Weak negative association |
| C short | 24h hourly OI contract change | 239 | -0.562 | Strong-looking inverse relationship in development |
| C short | Spread | 485 | -0.264 | Wider spread associated with worse outcomes |
| C short | 4h hourly OI contract change | 303 | +0.224 | Different OI horizons point in different directions |
| D short | Spread | 1,200 | -0.195 | Wider spread associated with worse outcomes |
| D short | Signed flow | 1,200 | -0.144 | Weak inverse association |
| D short | ATR | 1,200 | +0.140 | Higher volatility associated with somewhat better outcomes in this split |

## 3. What survives in the later inspected period?

The strongest later-period relationships are different:

| Candidate | Feature | n | Spearman rho |
|---|---|---:|---:|
| A long | 12h hourly OI contract change | 488 | +0.249 |
| A long | Spread | 488 | +0.229 |
| A long | 1h hourly OI contract change | 488 | -0.195 |
| A long | 1d OI contract change | 488 | -0.190 |
| B short | Bid depth 10-level change over 30s | 883 | -0.173 |
| B short | Ask depth 10-level change over 300s | 883 | +0.171 |
| B short | 24h hourly OI contract change | 897 | -0.166 |
| B short | Ask depth at 20 levels | 897 | +0.162 |
| C short | 12h hourly OI contract change | 440 | -0.202 |
| C short | ATR | 440 | -0.197 |
| C short | Spread | 440 | -0.170 |
| D short | Opposing depth at 5 levels | 858 | +0.254 |
| D short | 1h hourly OI contract change | 858 | -0.235 |
| D short | Ask depth 10-level change over 300s | 846 | +0.197 |
| D short | ATR | 858 | -0.185 |

The prominent development signal for C—24h OI change at rho -0.562—falls to a much weaker -0.103 later. For A, the most prominent OI horizon shifts: 24h OI is important in development, while 12h OI is the strongest later association. For B, book depth-change features and OI change become more prominent later than in development. For D, opposing depth at five levels becomes the strongest later relationship, while it was only +0.104 in development.

These changes indicate regime dependence and feature interactions. They do not support one universal OI, depth, spread or flow threshold.

## 4. Quartile shape matters more than a single correlation

Some relationships are not smoothly monotonic.

- **A long, development, 24h OI change:** mean net outcome by feature quartile was -2.85, -9.04, +4.04 and +15.46 bps (quartile counts 54, 50, 63, 36). This looks like a potentially useful high-OI-change state, but the later sample's strongest OI feature is 12h change, not 24h; and the 24h feature has only 203 available development observations because hourly OI begins partway through October.
- **C short, development, 24h OI change:** mean net outcome by quartile was +9.45, -5.15, -9.11 and -14.11 bps (counts 65, 68, 52, 54). This striking inverse gradient is not preserved later: the 24h OI correlation weakens to -0.103. It is not safe to convert into a short filter.
- **D short, later, opposing depth:** mean net outcome by opposing-depth quartile was -7.67, -6.50, +1.06 and +2.10 bps (counts 222, 211, 210, 215). This is a reasonably ordered later-period pattern, but in development the association was only +0.104. It is a candidate interaction to test, not a promoted filter.
- **Spread:** in several groups wider spreads correlate with worse results, especially C and D. A's later sample has a positive spread correlation, but this can reflect volatility/regime selection and must be separated from the direct cost of crossing the spread. Never interpret wider spreads as beneficial without executable-price and market-state controls.

## 5. Participant-behaviour interpretation

### Open interest
OI change is one of the more interesting candidate context variables, but the relevant horizon and sign differ by candidate and chronological split. This argues for testing joint price/OI states, changes and acceleration rather than using a single OI direction. Hourly OI coverage begins Oct 13 15:00 UTC, so development sample counts are lower for longer hourly lookbacks. The daily OI feed is more complete but is slow context, not a 5-minute trigger.

### Positioning cohorts
Top-trader account and position ratios appear among some of the stronger correlations, but their rank relationships are generally modest and vary across candidates and splits. These are exchange-defined aggregate cohorts, not identified institutions. Their value should be tested through divergence from all-account positioning and price/OI states, not read as a direct institutional buy/sell signal.

### Liquidity and book dynamics
Static depth and imbalance sometimes appear in the top correlations, but the strongest feature varies by side, candidate and split. Book-depth changes at 1s/5s/30s/60s/300s can encode very different processes. They must be tested with spread, volatility, trade activity and pressure relative to opposing depth. A large visible bid is not automatically support; it may be withdrawn.

### Aggressor flow
Signed flow, total flow and flow imbalance are not consistently among the strongest variables. This agrees with the EXP-0011 event study: aggression alone is not enough. The relevant question is how much price progress aggressive flow produces, whether the opposing book replenishes, and whether price holds after the attack.

### Funding and basis
Funding cashflow estimate and mark-index premium appear in some lower-ranked relationships but do not show a stable, universal effect. Funding cashflow remains provisional until archive semantics are independently verified. Funding and basis should be context features, not assumed triggers.

## 6. Critical limitations

1. October 21–31 was already inspected; it is not untouched out-of-sample validation.
2. The feature panel is attached to replay entries from four pre-defined candidates, not every possible market timestamp. Results are conditional on these candidate definitions.
3. Rows may overlap in time; day clustering and event de-duplication are required for inferential work.
4. The analysis searches many correlated features. The largest observed correlation is subject to multiple-testing and selection bias.
5. Hourly OI and positioning coverage is partial; missingness is structured by date, not random.
6. Funding cashflow is estimated and still needs semantic validation.
7. Correlation with a completed trade outcome does not prove that a feature was available early enough or would improve entry decisions. All features must be confirmed causal at the decision timestamp.
8. No direct historical liquidation feed is available. No liquidation event should be claimed from OI/flow proxies alone.

## 7. Decisions and next tests

- Do not add a universal OI, depth, spread, positioning or flow filter to any candidate.
- Carry forward three conditional research leads only: (a) price/OI state and OI acceleration, (b) opposing depth relative to aggressive flow, and (c) liquidity withdrawal/recovery after a price-level test.
- Test each lead with fixed, pre-registered definitions; separate long and short; compare the same feature in development and genuinely new data; report sample counts and full quartile distributions.
- Add event de-duplication and day-clustered bootstrap confidence intervals.
- Build a full market-time panel, not just candidate entry rows, so we can discover events that the current four candidates do not capture.
- Keep 5m as the setup timeframe, 1m for entry/exit timing and completed 15m/1h/4h for context. Evaluate full trades from 1 to 180 minutes with executable prices, realistic costs, MFE/MAE and path-aware stop/target sequencing.

**Current decision:** the full enriched ledger confirms that OI, depth, volatility and positioning can contain conditional information, but the useful direction/horizon changes by candidate and regime. No indicator has earned promotion as a standalone filter.
