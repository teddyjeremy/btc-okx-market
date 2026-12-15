# EXP-0009 feature diagnostics: preliminary participant-indicator evidence

Source: frozen Candidate A ledger and feature diagnostics from run 49498422010.
Candidate: long-only CAND_A_downtrend_midvol_long_mom6_q1, 60-minute time exit, 40 trades total (20 development, 20 later period previously inspected). This is a narrow candidate-conditioned sample, not a general indicator test.

## What the initial diagnostics say

### Open interest

| Feature | Development n / Spearman rho | Later inspected n / Spearman rho |
|---|---:|---:|
| 1h OI contract change, 1h lookback | 11 / +0.182 | 20 / -0.093 |
| 1h OI contract change, 4h lookback | 10 / -0.103 | 20 / +0.170 |
| 1h OI contract change, 12h lookback | 10 / -0.030 | 20 / +0.429 |
| 1h OI contract change, 24h lookback | 9 / +0.783 | 20 / +0.162 |

The apparently strong development relationship for the 24-hour OI change is based on only nine trades and weakens substantially in the later inspected segment. The 12-hour lookback has the opposite pattern: little relationship in development, a moderate positive rank association later. These are not stable enough to support an OI filter. They do justify a broader test of price/OI states, changes and acceleration with larger samples and properly separated validation.

### Positioning

| Feature | Development n / rho | Later inspected n / rho |
|---|---:|---:|
| All-account long/short account ratio | 11 / +0.082 | 20 / +0.063 |
| Top-trader account ratio | 11 / -0.136 | 20 / +0.084 |
| Top-trader position-size ratio | 11 / -0.082 | 20 / -0.209 |

The simple rank relationships are weak. Top-trader position ratio has a somewhat stronger negative association later, but the top-quartile mean outcome falls to -15.31 bps versus +31.40 bps in the bottom quartile (five trades per quartile). This is a hypothesis to investigate, not a reliable directional rule. The top-trader group is exchange-defined and does not identify institutions.

### Funding, basis and liquidity

- Funding rate Spearman rho: -0.181 development (n=20), +0.106 later (n=20): direction changes.
- Mark-index premium: 0.000 development (n=20), -0.230 later (n=20): no stable relationship.
- Spread: +0.263 development and +0.250 later; top-quartile spread groups had better mean outcomes in these samples, but that does not mean wider spreads are beneficial. It may reflect volatility/market-state confounding and must be retested with execution costs.
- Microprice basis: -0.141 development and -0.268 later; top/bottom quartile outcomes vary and require conditional analysis.
- Trade count: +0.216 development and +0.253 later, a modest positive rank association; could proxy activity/volatility rather than directional information.

### Aggressor flow

- Signed flow: +0.056 development, +0.122 later.
- Flow imbalance: -0.006 development, -0.083 later.
- Total flow: +0.033 development, +0.226 later.
- These values do not show that a simple flow imbalance is a strong standalone predictor for this candidate. The relationship may depend on opposing depth, price response, absorption, regime and timing.

## Interpretation

The strongest-looking individual values are unstable or based on very small subsets. This is exactly why we need to test all available indicators systematically rather than choose the most impressive correlation. The 20-trade split is too small for robust inference, and the later segment was previously inspected, not a pristine holdout.

The current table contains only a small set of candidate-time features. It does not yet constitute the full inventory of all available market indicators. In particular, it does not replace the planned tests of depth at multiple distances, book shape, replenishment/resilience, liquidity withdrawal, price impact, volume profile, multi-timeframe volatility/structure, liquidation proxies, and interactions among OI, positioning, flow and liquidity.

## Next tests

1. Expand each feature across quantiles, changes, acceleration, persistence and extremes.
2. Evaluate long and short separately; this candidate ledger is long-only.
3. Use conditional tests by volatility, trend, liquidity, session and positioning state.
4. Test feature incremental value beyond price/flow baseline using ablations.
5. Use day-clustered uncertainty and chronologically untouched validation.
6. Include spread crossing, fees, slippage, funding and delayed fills.
