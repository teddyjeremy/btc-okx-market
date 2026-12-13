# Question 1.1 Deep Dive — What Drives BTC Perpetual Price Movements?

**Instrument:** OKX BTC-USDT-SWAP  
**Window:** 2026-10-01 00:00:00 UTC to 2026-11-01 00:00:00 UTC (end-exclusive)  
**Evidence:** Raw October trade archive, 31 daily 50-level order-book files, full streaming coverage audit, schema audit, and Q1.1 analysis output.  
**Status:** Descriptive empirical report. It is not causal identification, a full event-by-event book reconstruction, or a profitability test.

---

## 1. Executive answer: what actually moves the perpetual price?

The October sample supports a market-mechanics explanation, not a one-indicator explanation. The strongest directly measured directional relationship is between **aggressive taker flow** and the next short-horizon change in the order-book midpoint. When a second's executed contracts are predominantly buyer-initiated, the next one-second midpoint return is positive on average; when predominantly seller-initiated, it is negative on average. The relationship is measurable but small: the correlation between signed taker-flow imbalance and the next one-second midpoint return is **+0.0571**.

The data also show that the size of a short-horizon move is associated with liquidity displayed on the side that would have to absorb the aggressive flow. In the thinnest opposing-depth quintile, mean absolute five-second midpoint movement is **0.914 bps**; in the deepest quintile it is **0.593 bps**. That is about **54.1% larger** in the thinnest group. But the thin-depth group also has larger average absolute signed trade flow (96.5 contracts versus 53.5), so the current comparison does not isolate the independent causal effect of depth.

The observed flow relationship decays with horizon. The logged correlation falls from **0.0571 at one second** to **0.0205 at 60 seconds**. The one-second result is the cleanest statistic because it uses the exact one-second future-observation filter. Longer-horizon correlation and decile summaries in the original output were not independently filtered for each horizon; they are suggestive, not final estimates.

The evidence therefore supports five conclusions:

1. Aggressive taker buying and selling are associated with immediate directional pressure.
2. Displayed opposing liquidity is associated with the size of the immediate response.
3. The directional relationship is modest and appears to fade with time.
4. The available analysis does not yet separate trade impact from quote revisions, fully control for flow size and market regime, or establish causation.
5. There is no evidence here that a single order-flow threshold is profitable after fees, spread, slippage, latency, and funding.

The report answers the first price-formation sub-question using the actual October archive. It distinguishes measured facts from interpretation and unresolved questions.

## 2. What data was actually examined?

The research uses OKX BTC-USDT-SWAP. The October monthly trades archive is a ZIP containing one CSV member, with columns for instrument, trade ID, side, price, size, creation timestamp, and source. The trade-side field follows OKX's taker-side convention: buy means the aggressor was buying; sell means the aggressor was selling. Contract size is retained in contracts. It is not silently converted to BTC or USD notional.

The trade audit streamed **72,065,031** CSV rows. Of these, **71,415,306** fell inside the exact October UTC interval; **649,725** belonged to the preceding Asia/Shanghai calendar-boundary segment; none were at or after the end of the UTC interval. There were **zero malformed rows** and **zero out-of-order timestamp transitions**. The first in-window trade was at 2026-10-01 00:00:00.165 UTC; the last was at 2026-10-31 15:59:59.878 UTC.

The monthly archive ends at the Asia/Shanghai monthly boundary, not at 2026-11-01 00:00 UTC. Consequently, the final eight UTC hours of October have no trade records. The trade archive contains events in **44,160 of 44,640** October minute bins (98.92% of minute bins), and the missing 480 bins are the final eight hours, not scattered interior gaps. Those hours must be excluded from trade-flow inference; they must not be interpreted as zero trading.

The book audit streamed all 31 daily 50-level files: **218,720,933 rows**, zero malformed timestamp rows, and no audit errors. It found 30 out-of-order exchange-timestamp transitions, zero equal-adjacent exchange timestamps, 12 positive gaps over one second, three over five seconds, none over 60 seconds, and a maximum positive gap of 8.3 seconds. The sampled median difference between local timeMs and exchange exchTimeMs was 23–28 ms across days. Exchange timestamps were used for alignment.

The analysis joined trades and per-second book features for **2,258,401 trade-active seconds**, containing **71,371,878** trades. This is a subset of audited trade rows because the analysis uses eligible buy/sell events that can be aggregated and joined to book seconds. It is not the same as the complete coverage-audit row count.

## 3. What does aggressive buying and selling do?

For each second, the analysis aggregates buy-side contracts and sell-side contracts. Signed flow is buy contracts minus sell contracts. Flow imbalance is signed contracts divided by total contracts. A value near +1 means the second's observed volume was almost entirely buyer-initiated; a value near -1 means it was almost entirely seller-initiated.

Across the joined sample, the analysis recorded approximately **104.63 million buy contracts** and **107.56 million sell contracts**. The net balance is seller-heavy by approximately 2.93 million contracts, or about **1.38% of gross contracts**. The full coverage audit independently counted 35,529,473 buy trades and 35,885,833 sell trades, with archived contract sizes of 104.70 million and 107.62 million respectively. These totals differ slightly because the coverage audit counts every in-window row while the joined analysis applies its own aggregation and join eligibility.

The central directional statistic is the correlation between flow imbalance and the next one-second midpoint return: **+0.0571**. Its positive sign means more buyer-dominated seconds tend, on average, to precede positive midpoint changes, while more seller-dominated seconds tend to precede negative changes. The coefficient is not large. It does not mean price moves 5.71%, nor that 5.71% of trades move price. It describes a weak positive linear association across the joined sample.

A decile example makes the direction concrete. In the most sell-heavy flow decile, the mean next-one-second midpoint return was **−0.02359 bps**. In the most buy-heavy decile, it was **+0.02332 bps**. The spread between those group means was **0.04690 bps**. These are averages, not guaranteed outcomes for any individual trade or signal.

The decile distribution is highly polarized: the lowest and highest deciles have mean flow imbalance exactly −1 and +1. This indicates many seconds in which all observed contracts were on one taker side. Decile rank is therefore not ten equally spaced levels of buying pressure. A useful model must retain both signed imbalance and absolute contract volume/trade intensity.

**Interpretation:** taker flow is a useful short-horizon pressure variable, but not sufficient alone. The effect is modest, and one-second aggregation does not prove every trade occurred before every book update selected for that same second.

## 4. Full flow-decile evidence

The table reproduces the measured decile averages. Each decile contains approximately 225,840 trade-active seconds. The one-second forward return is the most defensible comparison because decile membership was constructed on rows with valid one-second future observations.

| Flow decile | Mean imbalance | Mean next 1s return (bps) | Mean absolute 1s move (bps) | Mean spread (bps) |
|---:|---:|---:|---:|---:|
| 1 — sell-heavy | −1.0000 | −0.02359 | 0.09163 | 0.01207 |
| 2 | −1.0000 | −0.02732 | 0.11041 | 0.01216 |
| 3 | −0.9908 | −0.04650 | 0.16551 | 0.01226 |
| 4 | −0.8464 | −0.04015 | 0.25057 | 0.01224 |
| 5 | −0.3328 | −0.01900 | 0.29358 | 0.01219 |
| 6 | +0.4115 | +0.01541 | 0.30170 | 0.01221 |
| 7 | +0.8760 | +0.04162 | 0.25697 | 0.01226 |
| 8 | +0.9941 | +0.04327 | 0.15876 | 0.01216 |
| 9 | +1.0000 | +0.02940 | 0.12533 | 0.01214 |
| 10 — buy-heavy | +1.0000 | +0.02332 | 0.10353 | 0.01226 |

The pattern is not perfectly monotonic. The most negative mean return occurs in decile 3, not decile 1; the most positive occurs in decile 8, not decile 10. This rejects the simplistic interpretation that the more extreme the imbalance, the larger the next move. Intermediate high-imbalance groups show stronger mean directional movement than the extreme groups, while extreme groups show smaller average absolute one-second moves. One plausible explanation is that extreme bins contain many one-sided but low-volume seconds; this requires direct testing rather than assumption.

The 5s/10s/30s/60s decile columns emitted by the original query are not included as definitive evidence: the query filtered rows for valid one-second outcomes, not separately for each longer horizon. The longer-horizon decile averages must be recalculated with horizon-specific validity.

Average spread across deciles is tightly clustered around 0.0121–0.0123 bps. Within this joined sample, directional differences are not accompanied by a large difference in average quoted spread. This is descriptive, not a regression controlling simultaneously for spread, volatility, depth, and trade intensity.

## 5. How much does available liquidity matter?

The order book provides displayed bid and ask quantities at 50 levels. The analysis computes depth at the top 1, 5, 10, 20, and 50 levels. For a buyer-initiated second, the opposing side is the ask book; for a seller-initiated second, the opposing side is the bid book. Trade-active seconds are sorted into five groups by opposing top-five depth.

| Opposing-depth group | Mean opposing depth (contracts) | Mean absolute signed flow (contracts) | Mean signed 5s response (bps) | Mean absolute 5s move (bps) |
|---:|---:|---:|---:|---:|
| 1 — thinnest | 90.49 | 96.52 | +0.488 | 0.914 |
| 2 | 375.45 | 86.34 | +0.158 | 0.709 |
| 3 | 661.89 | 72.26 | +0.002 | 0.619 |
| 4 | 1,013.71 | 65.26 | −0.098 | 0.599 |
| 5 — deepest | 1,995.95 | 53.48 | −0.213 | 0.593 |

The absolute five-second move declines as opposing depth increases: 0.914 bps in the thinnest group, 0.593 bps in the deepest group. The difference is 0.321 bps, or **54.1%** relative to the deepest group. Mean absolute signed flow also declines from 96.52 to 53.48 contracts. These are not like-for-like flow observations.

The signed five-second response is the sign of the second's signed flow multiplied by the forward five-second midpoint return. Positive means movement in the direction of observed aggressive flow; negative means movement against it. The response is positive in the thinnest groups and negative in the deepest groups. This is consistent with stronger immediate directional response in thin conditions and weaker/negative continuation in deeper conditions. But groups also differ in flow size, volatility, and potentially time of day. The table does not prove depth alone caused the difference.

The required next test is a conditional comparison: match observations with similar signed-flow magnitude, trade count, volatility, and spread but different opposing depth, or fit a robust model with these controls. Another useful measure is impact per unit of aggressive flow. Displayed depth can change between observation and execution, so even this must be interpreted carefully.

## 6. Why flow and liquidity interact

A market order consumes resting liquidity. If an aggressive buyer arrives while ask depth is thin, it may execute across several ask price levels or cause offers to be repriced before the next observation. If the ask book is deep, the same number of contracts may be absorbed with less movement. The sell-side mirror image applies to aggressive selling against bid depth.

The October data are consistent with this mechanism: the thinnest opposing-depth group shows larger absolute five-second movement and larger absolute aggressive flow; the deepest group shows smaller movement and smaller flow. The book is not merely background information. It is part of the state in which aggressive flow arrives.

Displayed depth is not guaranteed executable liquidity. Resting orders can be cancelled, moved, replenished, partially executed, or hidden from the visible book. A static depth snapshot does not tell us whether displayed liquidity remained in place as trades arrived. Nor does the 50-level row reveal the intentions or identities of traders posting it.

The current analysis uses the latest complete 50-level book row within each second. This is a consistent per-second state, but not a fully reconstructed event-by-event book. It does not sequence every trade against every quote update within the second. We therefore cannot determine whether a specific trade consumed the displayed quantity, whether the quote moved first, or whether the book replenished immediately after execution.

**Supported:** thinner opposing displayed depth is associated with larger five-second moves in this sample.  
**Not established:** causal impact at equal trade size, hidden liquidity, or deliberate price movement by a specific participant.

## 7. Does the effect persist, reverse, or fade?

The logged flow/forward-return correlations are:

| Forward horizon | Logged correlation |
|---:|---:|
| 1 second | +0.0571 |
| 5 seconds | +0.0520 |
| 10 seconds | +0.0429 |
| 30 seconds | +0.0281 |
| 60 seconds | +0.0205 |

The direction remains positive, but magnitude declines with horizon. The one-second value uses the exact one-second validity condition. Longer-horizon summary values filter the sample on valid one-second outcomes rather than applying each horizon's own validity flag. They are provisional and must be recalculated before formal use.

The shape is consistent with a short-lived flow association: the immediate response contains more directional information than the price change further into the future. It does **not** show that the market necessarily reverses after one minute. A declining positive correlation is not a negative return or proof of reversal; it only means the linear association weakens.

To identify continuation and reversal, define flow episodes, measure initial impact, then calculate forward returns and adverse/favourable excursion at fixed non-overlapping horizons. Distinguish a move that continues from a move that merely holds its new level. The current data pass does not establish a reversal threshold.

## 8. What quote and book statistics tell us — and do not tell us

The joined sample's mean quoted spread is approximately **0.01220 bps**, and mean top-five depth imbalance is approximately **+0.00262**. The decile table shows mean spread clustered around 0.0121–0.0123 bps. These are averages of selected book rows in trade-active seconds.

A small average depth imbalance does not mean the book was always balanced; monthly averages can conceal large positive and negative states. A narrow average spread does not mean execution was always cheap. Spread is a quote measure, not the realised cost of a market order of a particular size. A taker order can walk multiple levels, and quotes can change before an order reaches the matching engine.

The current pipeline does not decompose midpoint changes into bid quote revisions, ask quote revisions, and trade executions. It cannot yet quantify how much movement came from trades versus quote changes independent of trades. It also does not calculate replenishment speed, cancellation intensity, queue depletion, or book resiliency after a sweep.

The 400/5000-level archives are snapshot-plus-incremental-update streams. They cannot be treated as independent full books. They require correct sequence/time ordering, zero-quantity deletion handling, and consistency checks before their deeper liquidity can be trusted.

**Conclusion:** spread and imbalance summaries provide context, but quote-driven price formation remains unanswered by this run. It is a follow-up analysis, not a conclusion to invent.

## 9. Data quality and statistical confidence

The trade file is structurally sound for the portion it covers: zero malformed rows and zero out-of-order timestamp transitions. Its key limitation is calendar coverage: the final eight hours of October are absent from the monthly trade file. The book audit has 218.7 million rows and zero malformed timestamps, but contains 30 out-of-order transitions and 12 exchange-time gaps above one second. The largest gap is 8.3 seconds, on October 15. These events are small relative to the full month but should be excluded or flagged in event-time studies around those intervals.

The analysis uses 2.258 million joined trade-active seconds. It does not zero-fill quiet seconds; the sample is conditional on at least one eligible trade in a second. This is appropriate for trade-active flow response but not for unconditional behaviour across every second.

The output reports point estimates and averages. It does not include block-bootstrap confidence intervals, heteroskedasticity/autocorrelation-robust errors, multiple-testing adjustments, or a chronological holdout. Seconds are not independent: flow and market conditions cluster over time. Naive standard errors treating every second as independent would overstate confidence. Validation should resample contiguous minute or multi-minute blocks and report uncertainty for flow slopes, decile spreads, and depth-conditioned impact.

October is one month and one instrument. A pattern may be regime-specific. Freeze the analysis specification before testing a later complete period; do not repeatedly tune against October until a desired result appears.

## 10. Final answer and exact next tests

For OKX BTC-USDT-SWAP in the covered part of October 2026, short-horizon price changes are associated with aggressive taker flow and the displayed liquidity available to absorb it. Buy-dominated seconds are followed by small positive midpoint changes on average; sell-dominated seconds by small negative changes. The one-second flow/return correlation is +0.0571, and the most buy-heavy versus most sell-heavy deciles differ by about 0.04690 bps in mean next-one-second return.

The size of the immediate move is also related to opposing displayed depth. The thinnest-depth quintile has a 0.914 bps mean absolute five-second move, compared with 0.593 bps in the deepest quintile. But that thin-depth group also has materially larger flow, so we cannot attribute the full difference to depth itself. The flow relationship appears to fade with horizon, but longer-horizon estimates need corrected per-horizon filtering.

In market terms: aggressive orders create directional pressure; the resting book determines how much visible liquidity is available to meet that pressure; quote changes and replenishment can alter the outcome. The October evidence directly measures the first two only at a descriptive, per-second level. It does not yet quantify the independent role of quote revisions, hidden liquidity, or institutional activity.

Do not build a strategy that buys whenever flow imbalance is positive or sells whenever it is negative. The coefficient is small, extreme deciles contain many one-sided seconds, and the directional difference is measured before execution costs. A usable model needs signed flow, absolute flow/trade intensity, opposing depth, spread, short-term volatility, and book-state age. It should only act when expected post-entry movement exceeds spread, fees, slippage, and latency costs.

### Required follow-up tests using the existing October archive

1. **Correct horizon validity:** calculate each 1s/5s/10s/30s/60s statistic using that horizon's own exact future-second validity condition.
2. **Control depth impact for flow size:** compare depth quintiles within signed-flow magnitude buckets or fit a robust model with flow size, imbalance, spread, volatility, and time-of-day controls.
3. **Decompose quotes versus trades:** measure bid, ask, and midpoint changes separately and align each trade to the immediately preceding book state using exchange timestamps.
4. **Measure persistence and reversal:** define flow episodes and calculate continuation, reversal, and maximum adverse/favourable excursion.
5. **Quantify uncertainty:** use block-bootstrap confidence intervals and report sample counts per condition.
6. **Validate out of sample:** freeze the specification and test it on a later complete period.
7. **Test execution:** simulate realistic latency, marketable order size, depth walking, fees, and funding before calling any effect tradable.

No new October collection is needed for these targeted analyses. The archive is retained; the next work is additional analysis of collected data, with every claim tied to a reproducible output.

## Reproducibility and source runs

- Schema audit: [GitHub Actions run 49088880193](https://github.com/teddyjeremy/btc-okx-market/actions/runs/49088880193)
- Full streaming coverage audit: [GitHub Actions run 49079723807](https://github.com/teddyjeremy/btc-okx-market/actions/runs/49079723807)
- Initial price-formation analysis: [GitHub Actions run 49088880190](https://github.com/teddyjeremy/btc-okx-market/actions/runs/49088880190)
- Raw archive: [Hugging Face dataset ndeda/btc-okx-market-data](https://huggingface.co/datasets/ndeda/btc-okx-market-data)
- OKX API reference: [OKX API documentation](https://www.okx.com/docs-v5/en/)
