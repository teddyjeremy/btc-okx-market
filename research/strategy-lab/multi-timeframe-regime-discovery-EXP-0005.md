# EXP-0005 — 5-minute signals conditioned on 1-hour market regime

## Question

Do 5-minute long and short signals behave differently depending on the larger 1-hour trend and volatility environment, and does completed 1-minute information improve those signals?

## Data and method

- Instrument: OKX BTC-USDT-SWAP.
- Source: validated one-second book/trade observations from Q3 source run [49125652559](https://github.com/teddyjeremy/btc-okx-market/actions/runs/49125652559).
- 8,807 eligible completed 5-minute observations: 5,736 in development (October 1–20 UTC) and 3,071 in the later October segment. Of these, 71 did not yet have a fully completed 1-hour volatility regime and were excluded from regime comparisons rather than being assigned to a default regime.
- The later segment is not an untouched holdout. Earlier experiments had already inspected it.
- 1-hour trend and volatility regimes use completed 1-hour candles only. 1-minute information uses five completed 1-minute candles inside the completed 5-minute setup. No still-forming higher-timeframe candle is used.
- Regime thresholds and momentum quantiles are estimated on October 1–20 and frozen for the later segment.
- Outcomes are directional forward midpoint returns at 5, 15, 30, 60, 90, 120 and 180 minutes. They are not executable trade P&L.

### Regime definitions

The absolute 1-hour three-period trend threshold is the development 60th percentile: 27.8877 bps. A reading above it is classified as an uptrend; below its negative is a downtrend; the rest is range/weak trend.

The 1-hour eight-period realised-volatility thresholds are 18.3847 (30th percentile) and 35.7217 (70th percentile). These divide low, middle and high volatility.

| Regime | 5m observations | Average 5m range |
|---|---:|---:|
| Range/weak trend, low volatility | 1,944 | 7.12 bps |
| Range/weak trend, middle volatility | 2,256 | 11.90 bps |
| Range/weak trend, high volatility | 960 | 12.12 bps |
| Downtrend, low volatility | 120 | 13.04 bps |
| Downtrend, middle volatility | 804 | 15.20 bps |
| Downtrend, high volatility | 972 | 18.46 bps |
| Uptrend, low volatility | 156 | 11.27 bps |
| Uptrend, middle volatility | 804 | 13.02 bps |
| Uptrend, high volatility | 720 | 14.36 bps |
| Excluded: no completed 1-hour regime yet | 71 | 12.49 bps |

The low-volatility trend cells have relatively few observations. Treat results from those cells as exploratory.

## Main findings

### 1. The market environment changes the meaning of a 5-minute signal

The same momentum bucket did not behave consistently across regimes. Some of the more promising observations appeared in middle-volatility conditions. High-volatility conditions generally had wider 5-minute ranges, especially during downtrends. This makes it important to test stops, targets and execution costs relative to current volatility rather than use one fixed distance for every environment.

### 2. A possible long setup in a 1-hour downtrend

Condition: completed 1-hour downtrend, middle volatility, and 5-minute six-bar momentum in the lowest development quintile (Q1). Direction: long. Horizon: 60 minutes.

| Measure | Development | Later October (previously inspected) |
|---|---:|---:|
| Observations | 102 | 124 |
| Mean directional midpoint return | +12.79 bps | +7.01 bps |
| Median directional midpoint return | +11.41 bps | +7.36 bps |
| Win rate | 67.65% | 58.87% |
| Gross midpoint profit factor | 3.43 | 1.63 |
| Days with positive average signal return | 83.3% | 72.7% |

The direction remained positive in both periods, but the average result and gross profit factor weakened later. This is a candidate for replay, not proof that buying into a downtrend is profitable. The strategy may be identifying a short-term rebound after unusually weak 5-minute momentum; the next test must measure adverse movement and whether a stop can survive it.

The 1-minute path-direction filter produced 11.83 bps in development (34 observations) and 13.50 bps later (41 observations), but reduced the sample. A 1-minute consistency threshold of 0.8 was not reliable: its later-period mean was -1.61 bps (35 observations). Do not treat all 1-minute confirmations as interchangeable.

### 3. A possible short setup in a 1-hour downtrend

Condition: completed 1-hour downtrend, middle volatility, and 5-minute three-bar momentum in the highest development quintile (Q5). Direction: short. Horizon: 180 minutes.

| Measure | Development | Later October (previously inspected) |
|---|---:|---:|
| Observations | 107 | 101 |
| Mean directional midpoint return | +29.90 bps | +8.31 bps |
| Win rate | 59.81% | 59.41% |
| Gross midpoint profit factor | 3.39 | 1.38 |
| Days with positive average signal return | 66.7% | 60.0% |

This setup stayed positive in both periods, but its average return fell substantially. It is sensitive to the exact 5-minute momentum condition and has a smaller sample than the broad range-regime candidates.

The 1-minute flow-agreement filter is worth testing further. It produced +33.28 bps in development (29 observations) and +24.28 bps later (33 observations), with gross midpoint profit factors of 3.13 and 2.32. Final-minute flow agreement produced +34.78 and +25.25 bps, respectively, on 34 observations in each segment. In contrast, 1-minute price-path agreement produced only +1.81 bps later (21 observations). This is evidence to test flow confirmation separately from price confirmation, not evidence to automatically add every filter.

### 4. A possible short setup in a range/weak-trend environment

Condition: completed 1-hour range/weak trend, middle volatility, and 5-minute six-bar momentum between the development 60th and 80th percentiles (Q4). Direction: short. Horizon: 180 minutes.

| Measure | Development | Later October (previously inspected) |
|---|---:|---:|
| Observations | 248 | 164 |
| Mean directional midpoint return | +10.00 bps | +5.42 bps |
| Win rate | 58.06% | 54.88% |
| Gross midpoint profit factor | 1.65 | 1.36 |
| Days with positive average signal return | 55.6% | 54.5% |

This result is less dramatic than the strongest candidates but more consistent across the two time segments. It deserves a full replay because a modest, stable effect may be more useful than a spectacular result that fades.

### 5. Another range-regime short candidate needs caution

Condition: range/weak trend, middle volatility, and three-bar momentum between the development 60th and 80th percentiles (Q4). At 180 minutes, the mean was +5.87 bps in development (250 observations) and +8.92 bps later (175 observations), with gross midpoint profit factors of 1.34 and 1.65. Win rate was 53.2% in development and 53.1% later; days with positive average signal return were 55.6% and 60.0%.

The 1-minute filters were not uniformly helpful. In development, path agreement produced +5.07 bps and flow agreement +5.34 bps, both close to the unfiltered +5.87 bps. Later, path agreement rose to +11.81 bps and final-minute flow agreement to +13.71 bps. These later improvements did not reproduce at the same strength in development, so they remain filter hypotheses for full replay rather than established improvements.

## What this does and does not establish

The strongest finding is not “buy this” or “short that.” It is that the 5-minute signal needs to be interpreted in the context of the larger regime, and that 1-minute order-flow confirmation may add value in some specific conditions while price-path confirmation may not.

These are forward midpoint outcomes. They do not include spread crossing, fees, funding, slippage, stop execution, target execution, position overlap or market impact. The horizons overlap, and the later October segment has already been inspected. The number of candidate rules tested also creates selection bias. No strategy has been promoted and no live trading is authorised.

## Next experiment: complete candidate trade replay

EXP-0006 replays four predeclared candidates as non-overlapping positions, separately in development and later October:

1. Downtrend/middle-volatility long after weak six-bar 5m momentum (Q1).
2. Range/middle-volatility short with three-bar 5m momentum Q4.
3. Downtrend/middle-volatility short with three-bar 5m momentum Q5.
4. Range/middle-volatility short with six-bar 5m momentum Q4.

It compares no 1-minute filter, 1-minute aggregate-flow agreement and 1-minute price-path agreement. It measures MFE, MAE, time to MFE/MAE, time exits from 1 minute to 3 hours, and stop/target combinations based on the recent six-bar average 5-minute range. Entry and exit cross the observed spread. Additional round-trip cost sensitivities of 0, 0.5, 1 and 2 bps are shown separately; these are stress assumptions, not claimed OKX fee rates.

The replay will report trade count, net win rate, expectancy, profit factor, average winner/loser, drawdown, worst trade, consecutive losses, holding time and positive trading days. Funding, account-specific fees, queue position, partial fills and market impact remain limitations. A candidate must survive these tests and genuinely unseen later data before it can be called an edge.


## Correction after warm-up validation

The first regime run assigned the first 71 observations without a completed 1-hour volatility measure to a default range/middle-volatility bucket. This was corrected in the analysis code and rerun in [49327208576](https://github.com/teddyjeremy/btc-okx-market/actions/runs/49327208576). Those 71 observations are now excluded from regime classification. This changes the development sample counts and the range/middle-volatility candidate averages shown above. The corrected values in this report supersede the first pass. The column previously described as “positive days” is specifically the share of days with a positive *average signal return*; it is not a daily realised trading P&L measure.

## Follow-on trade replay

The four candidates were then replayed with next-observed-second entry, observed spread crossing, non-overlapping positions, 1m entry-filter ablation, 1m–3h time exits, and volatility-scaled stop/target variants. The full findings are in [EXP-0006](candidate-trade-replay-EXP-0006.md). Candidate A (1h downtrend, middle volatility, 5m six-bar momentum Q1, long) is the only setup so far that held up under a 30–60 minute time exit and 1m path agreement in both inspected segments. It remains a research candidate, not a validated edge.
