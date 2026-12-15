# EXP-0008 — Multi-horizon price/OI quadrants and positioning divergence

**Instrument:** OKX BTC-USDT-SWAP  
**Source context:** expanded 1–50-level enrichment run 49494053460  
**Analysis run:** 49495411861  
**Primary sample:** Candidate A, unfiltered replay trades, 30- and 60-minute time exits  
**Status:** Exploratory state study; no rule promotion.

## 1. What was tested

The question was whether Candidate A's outcomes change depending on the direction of price and open interest over matching 1-hour, 4-hour, 12-hour and 24-hour windows.

For each horizon, the analysis classified the market into four states:

- Price down, OI up.
- Price down, OI down.
- Price up, OI up.
- Price up, OI down.

Price returns were calculated from closed 1-minute mark-price candles. The candle's availability time was set to its close, then the return was joined using a conservative 1-hour lag to align with the OI observation's 1-hour availability lag. OI changes use contract counts, not USD notional, so price changes do not mechanically inflate the OI measure.

The normalized hourly source did not provide a usable coin-denominated OI change series in this run, so the quadrant study uses contract-count changes only. USD-notional OI was deliberately not used for the primary quadrant because its value changes mechanically with price.

The analysis also calculated 1-hour, 4-hour, 12-hour and 24-hour changes in:
- all-account long/short account ratio;
- top-trader long/short account ratio;
- top-trader long/short position ratio.

A ratio divergence was calculated between the all-account account-count ratio and the top-trader position-size ratio.

The replay outcomes include spread crossing, the extra 2 bps round-trip cost stress and the existing funding estimate. The development and later segments are kept separate.

## 2. The strongest state in this sample: 24-hour price down, OI contracts up

The clearest repeated result was the 24-hour **price-down / OI-up** state.

| Segment | Exit | Trades | Win rate | Mean net bps | Median net bps |
|---|---|---:|---:|---:|---:|
| Development | 30m | 6 | 100.0% | +15.50 | +7.69 |
| Later, previously inspected | 30m | 10 | 70.0% | +11.99 | +15.59 |
| Development | 60m | 6 | 83.3% | +27.16 | +13.67 |
| Later, previously inspected | 60m | 8 | 75.0% | +41.67 | +26.93 |

The average 24-hour mark-price return in this state was about -103 bps in development and -123 to -127 bps in the later segment. OI contracts had increased by about 2.0% in development and 3.2% to 3.9% in the later segment.

This is a useful candidate state to investigate: price had fallen substantially over the previous day while the number of open contracts increased. That is compatible with new positions being added during the decline, but OI alone cannot tell us whether those positions were longs, shorts or hedges.

### Contrast with price up / OI down

| Segment | Exit | Trades | Win rate | Mean net bps |
|---|---|---:|---:|---:|
| Development | 30m | 4 | 50.0% | -6.88 |
| Later, previously inspected | 30m | 5 | 40.0% | -8.62 |
| Development | 60m | 3 | 33.3% | -4.70 |
| Later, previously inspected | 60m | 4 | 0.0% | -18.41 |

The contrast is interesting, but the cell sizes are very small. The later period was also inspected previously. These results are not a validated probability estimate.

## 3. The 1-hour price/OI quadrant is not stable

At the 1-hour horizon, price-down / OI-up was positive in development but negative in the later segment:

| Segment | Exit | Price down / OI up trades | Mean net bps | Win rate |
|---|---|---:|---:|---:|
| Development | 30m | 10 | +14.03 | 80.0% |
| Later, previously inspected | 30m | 21 | -3.98 | 47.6% |
| Development | 60m | 8 | +16.31 | 75.0% |
| Later, previously inspected | 60m | 15 | -2.79 | 33.3% |

The opposite price-down / OI-down state also changed direction between segments. This is why a simple “price down plus rising OI” rule at every horizon would be misleading. The 1-hour state did not survive the chronological comparison.

At 4 and 12 hours the results were mixed. The 24-hour price-down / OI-up state was the most consistent of the tested horizons, but still has too few observations to promote.

## 4. Positioning divergence inside the 24-hour state

A notable detail emerged inside the 24-hour price-down / OI-up state.

All 14 Candidate A 60-minute baseline trades in this state had:
- an all-account long/short account ratio above 1; and
- a top-trader long/short position ratio below 1.

The median values were:

| Segment | All-account long/short account ratio | Top-trader long/short position ratio | Top-trader account ratio |
|---|---:|---:|---:|
| Development | 1.759 | 0.943 | 1.255 |
| Later, previously inspected | 2.091 | 0.914 | 1.547 |

This means that more accounts were long than short overall, while the total position amount held by the top-trader group was more short-biased than long-biased. The top-trader account-count ratio was itself above 1, so the number of top-trader accounts leaning long did not necessarily match the direction of the total position size.

OKX defines its top-trader group as the top 5% of traders by open-position value. The account ratio compares the number of long and short accounts in that group; the position ratio compares the amount of long and short positions. These are aggregate exchange statistics, not a list of institutions or named accounts. See [OKX API documentation](https://www.okx.com/docs-v5/en/).

The pattern is compatible with a situation where many accounts are long but the largest positions are more short-biased. It does not prove that the largest traders were opening shorts, that they were institutions, or that they later lost money.

### Does the recent change in account positioning matter?

Across the four Candidate A split/holding-period cells, the 1-hour percentage change in the all-account long/short ratio had negative rank correlations with returns:

- Development 30m: -0.294
- Development 60m: -0.218
- Later 30m: -0.386
- Later 60m: -0.286

The 1-hour percentage change in the top-trader account ratio was also negative in all four cells (-0.352, -0.224, -0.316 and -0.148).

In contrast, the level of the all-account ratio was positively associated with returns, while the level of the top-trader position ratio was negatively associated. This suggests that the level and the recent change may tell different stories: a long-biased account-count level can coexist with a recent easing in that long bias.

That is a hypothesis for a larger sample, not a threshold to trade. The quartile outcomes were not consistently monotonic, and each cell has only 16–35 trades with positioning coverage.

## 5. A smaller sub-sample: 24-hour price down/OI up plus 1-hour OI contraction

Within the 24-hour price-down / OI-up state, adding a requirement that 1-hour OI contracts had fallen selected:

| Segment | Exit | Trades | Mean net bps | Win rate |
|---|---|---:|---:|---:|
| Development | 30m | 2 | +4.75 | 100% |
| Development | 60m | 2 | +11.11 | 100% |
| Later, previously inspected | 30m | 4 | +26.46 | 100% |
| Later, previously inspected | 60m | 3 | +76.29 | 100% |

This looks attractive but is too small to rely on. The later 60-minute result comes from only three trades. It is a candidate interaction to test on more data, not evidence of a high-probability setup.

## 6. Why this is not a promoted rule

- The strongest 24-hour quadrant contains only 6–10 trades per segment/horizon.
- The 1-hour quadrant reverses between development and later segments.
- The later segment was previously inspected and is not a pristine holdout.
- Many horizons, quadrants and positioning changes were examined. Multiple-testing risk is material.
- OI contract count shows the number of open contracts, not which side opened them.
- Top-trader ratios describe an exchange-defined group, not verified institutions.
- No individual trader identities, entry prices, hedges or realised PnL are visible.
- OI and positioning coverage begins around October 13, so it is incomplete for the start of the month.
- The analysis has not yet tested the state on a genuinely new month.

## 7. Current interpretation

The best hypothesis emerging from this state study is narrower than “rising OI is bullish”:

**For Candidate A's long reversal setup, a substantial 24-hour price decline accompanied by rising OI contract count may be more favourable than a price rise accompanied by falling OI.** The 1-hour price/OI state does not show the same stability. The positioning data in the favourable 24-hour state also shows broad account counts leaning long while top-trader position amounts lean short.

This may describe a market where the decline has attracted additional open positions and the largest-position group is more short-biased. It remains an aggregate interpretation, not proof of who entered or why.

## 8. Next tests

1. Validate the 24-hour price-down/OI-up state on a future untouched period before adding more thresholds.
2. Test the same state with the completed-5-minute return confirmation, but keep the sample count visible and do not optimise against October.
3. Add OI coin-denominated changes if the normalized source supports them, and keep contract-count and USD-notional changes separate.
4. Test the 1-hour changes in all-account and top-trader ratios jointly with the 24-hour state.
5. Use 400/5000-level order-book data and raw trade events to test whether the state is accompanied by absorption, depth withdrawal, replenishment or aggressive short-side execution.
6. Keep fees, spread, funding, slippage and liquidation mechanics in the eventual execution replay.

**Decision:** EXP-0008 has produced a specific state worth validating, but no OI or positioning filter is promoted. Candidate A remains research-only until the pattern survives fresh data and realistic execution.
