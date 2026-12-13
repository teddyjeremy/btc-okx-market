# Question 1.1 Deep Dive — What Drives BTC Perpetual Price Movements?

**Instrument:** OKX BTC-USDT-SWAP  
**Window:** 2026-10-01 00:00:00 UTC to 2026-11-01 00:00:00 UTC (end-exclusive)  
**Evidence:** Raw October trade archive, 31 daily 50-level order-book files, full streaming coverage audit, schema audit, and Q1.1 analysis output.  
**Status:** Descriptive empirical report. It is not causal identification, a full event-by-event book reconstruction, or a profitability test.

---

## 1. Executive answer: what actually moves the perpetual price?

The October sample supports a market-mechanics explanation, not a one-indicator explanation. The strongest directly measured directional relationship is between **aggressive taker flow** and the next short-horizon change in the order-book midpoint. When a second's executed contracts are predominantly buyer-initiated, the next one-second midpoint return is positive on average; when predominantly seller-initiated, it is negative on average. The relationship is measurable but small: the correlation between signed taker-flow imbalance and the next one-second midpoint return is **+0.05710**.

The data also show that the size of a short-horizon move is associated with liquidity displayed on the side that would have to absorb the aggressive flow. In the thinnest opposing-depth quintile, mean absolute five-second midpoint movement is **0.914 bps**; in the deepest quintile it is **0.593 bps**. That is about **54.1% larger** in the thinnest group. But the thin-depth group also has larger average absolute signed trade flow (96.5 contracts versus 53.5), so the current comparison does not isolate the independent causal effect of depth.

The corrected run applies a separate exact-future-second validity condition at every horizon. Flow/return correlations are **+0.05710 (1s), +0.05205 (5s), +0.04298 (10s), +0.02828 (30s), and +0.02070 (60s)**. These are now the final descriptive estimates for this analysis pass; the earlier longer-horizon values were provisional and are superseded.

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

The analysis joined trades and per-second book features for **2,258,408 trade-active seconds**, containing **71,378,952** trades. This is a subset of audited trade rows because the analysis uses eligible buy/sell events that can be aggregated and joined to book seconds. It is not the same as the complete coverage-audit row count.

## 3. What does aggressive buying and selling do?

For each second, the analysis aggregates buy-side contracts and sell-side contracts. Signed flow is buy contracts minus sell contracts. Flow imbalance is signed contracts divided by total contracts. A value near +1 means the second's observed volume was almost entirely buyer-initiated; a value near -1 means it was almost entirely seller-initiated.

Across the joined sample, the analysis recorded approximately **104.64 million buy contracts** and **107.57 million sell contracts**. The net balance is seller-heavy by approximately 2.93 million contracts, or about **1.38% of gross contracts**. The full coverage audit independently counted 35,529,473 buy trades and 35,885,833 sell trades, with archived contract sizes of 104.70 million and 107.62 million respectively. These totals differ slightly because the coverage audit counts every in-window row while the joined analysis applies its own aggregation and join eligibility.

The central directional statistic is the correlation between flow imbalance and the next one-second midpoint return: **+0.0571**. Its positive sign means more buyer-dominated seconds tend, on average, to precede positive midpoint changes, while more seller-dominated seconds tend to precede negative changes. The coefficient is not large. It does not mean price moves 5.71%, nor that 5.71% of trades move price. It describes a weak positive linear association across the joined sample.

A decile example makes the direction concrete. In the most sell-heavy flow decile, the mean next-one-second midpoint return was **−0.02896 bps**. In the most buy-heavy decile, it was **+0.02264 bps**. The spread between those group means was **0.05160 bps**. These are averages, not guaranteed outcomes for any individual trade or signal.

The decile distribution is highly polarized: the lowest and highest deciles have mean flow imbalance exactly −1 and +1. This indicates many seconds in which all observed contracts were on one taker side. Decile rank is therefore not ten equally spaced levels of buying pressure. A useful model must retain both signed imbalance and absolute contract volume/trade intensity.

**Interpretation:** taker flow is a useful short-horizon pressure variable, but not sufficient alone. The effect is modest, and one-second aggregation does not prove every trade occurred before every book update selected for that same second.

## 4. Full flow-decile evidence

![Corrected one-second flow-decile forward returns](figures/flow-decile-next-1s.svg)

The table reproduces the measured decile averages. Each decile contains approximately 225,840 trade-active seconds. The one-second forward return is the most defensible comparison because decile membership was constructed on rows with valid one-second future observations.

| Flow decile | Mean imbalance | Mean next 1s return (bps) | Mean next 5s return (bps) | Mean next 10s return (bps) | Mean next 30s return (bps) | Mean next 60s return (bps) |
|---:|---:|---:|---:|---:|---:|---:|
| 1 — sell-heavy | −1.0000 | −0.02896 | −0.07164 | −0.09306 | −0.11608 | −0.11767 |
| 2 | −1.0000 | −0.02120 | −0.05241 | −0.06750 | −0.08922 | −0.10562 |
| 3 | −0.9908 | −0.04725 | −0.10293 | −0.12293 | −0.14075 | −0.13974 |
| 4 | −0.8464 | −0.04015 | −0.08369 | −0.09740 | −0.10859 | −0.12536 |
| 5 | −0.3328 | −0.01900 | −0.03478 | −0.03417 | −0.04853 | −0.04502 |
| 6 | +0.4115 | +0.01541 | +0.02936 | +0.03048 | +0.02304 | −0.00577 |
| 7 | +0.8760 | +0.04164 | +0.08344 | +0.09247 | +0.10017 | +0.08862 |
| 8 | +0.9941 | +0.04786 | +0.09817 | +0.11170 | +0.12070 | +0.12715 |
| 9 | +1.0000 | +0.02547 | +0.05996 | +0.07529 | +0.09003 | +0.09979 |
| 10 — buy-heavy | +1.0000 | +0.02264 | +0.05578 | +0.07060 | +0.08621 | +0.09110 |

The pattern is not perfectly monotonic. The most negative mean return occurs in decile 3, not decile 1; the most positive occurs in decile 8, not decile 10. This rejects the simplistic interpretation that the more extreme the imbalance, the larger the next move. Intermediate high-imbalance groups show stronger mean directional movement than the extreme groups, while extreme groups show smaller average absolute one-second moves. One plausible explanation is that extreme bins contain many one-sided but low-volume seconds; this requires direct testing rather than assumption.

Every forward-return column in the corrected table uses its own horizon-specific validity flag. Valid observations are 2,258,401 at 1s; 2,258,370 at 5s; 2,258,332 at 10s; 2,258,181 at 30s; and 2,257,946 at 60s. Decile membership is based on the full trade-active sample, while each reported forward-return mean uses only observations valid at that horizon.

Average spread across deciles is tightly clustered around 0.0121–0.0123 bps. Within this joined sample, directional differences are not accompanied by a large difference in average quoted spread. This is descriptive, not a regression controlling simultaneously for spread, volatility, depth, and trade intensity.

## 5. How much does available liquidity matter?

![Opposing displayed depth and five-second movement](figures/opposing-depth-5s-move.svg)

![Depth contrast within absolute-flow-size quintiles](figures/depth-within-flow-size.svg)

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

| Forward horizon | Corrected correlation |
|---:|---:|
| 1 second | +0.05710 |
| 5 seconds | +0.05205 |
| 10 seconds | +0.04298 |
| 30 seconds | +0.02828 |
| 60 seconds | +0.02070 |

The direction remains positive, but magnitude declines with horizon. Each value above now uses the matching exact-horizon validity condition, so the earlier validity mismatch is corrected.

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

For OKX BTC-USDT-SWAP in the covered part of October 2026, short-horizon price changes are associated with aggressive taker flow and the displayed liquidity available to absorb it. Buy-dominated seconds are followed by small positive midpoint changes on average; sell-dominated seconds by small negative changes. The one-second flow/return correlation is +0.05710, and the most buy-heavy versus most sell-heavy deciles differ by about 0.05160 bps in mean next-one-second return.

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

No new October collection is needed. The corrected analysis is reproducible from the retained archive and is recorded in workflow run [49111270610](https://github.com/teddyjeremy/btc-okx-market/actions/runs/49111270610). The remaining limitations below are substantive boundaries of what this first descriptive pass can establish, not missing reruns.

## Reproducibility and source runs

- Schema audit: [GitHub Actions run 49088880193](https://github.com/teddyjeremy/btc-okx-market/actions/runs/49088880193)
- Full streaming coverage audit: [GitHub Actions run 49079723807](https://github.com/teddyjeremy/btc-okx-market/actions/runs/49079723807)
- Initial price-formation analysis: [GitHub Actions run 49088880190](https://github.com/teddyjeremy/btc-okx-market/actions/runs/49088880190)\n- Corrected exact-horizon and flow-size-stratified analysis: [GitHub Actions run 49111270610](https://github.com/teddyjeremy/btc-okx-market/actions/runs/49111270610)
- Raw archive: [Hugging Face dataset ndeda/btc-okx-market-data](https://huggingface.co/datasets/ndeda/btc-okx-market-data)
- OKX API reference: [OKX API documentation](https://www.okx.com/docs-v5/en/)


## 11. Corrected analysis pass: exact horizons, flow-size stratification, and daily stability

The first version of this report contained a horizon-alignment defect: several 5–60 second outcomes were summarized using the one-second validity filter. That is now corrected in analysis run [49111270610](https://github.com/teddyjeremy/btc-okx-market/actions/runs/49111270610). The code computes a separate validity flag for each horizon and uses it consistently for correlations, absolute forward moves, and decile averages. The corrected joined sample contains 2,258,408 trade-active seconds and 71,378,952 trades. Exact-horizon valid counts are 2,258,401 (1s), 2,258,370 (5s), 2,258,332 (10s), 2,258,181 (30s), and 2,257,946 (60s). The seven invalid 1-second rows and 462 invalid 60-second rows are excluded only from the corresponding horizon calculations.

The corrected correlations are +0.05710, +0.05205, +0.04298, +0.02828, and +0.02070 for 1, 5, 10, 30, and 60 seconds respectively. This supports a weak positive short-horizon association that attenuates over time. It does not imply a reversal: all five full-sample coefficients remain positive. The 60-second relationship is weaker, not negative.

The corrected decile table above now reports all five horizons. It shows a directional ordering between sell-dominated and buy-dominated seconds, but not a perfectly monotonic gradient. The most negative mean outcomes occur in decile 3, while the strongest positive mean outcomes occur in decile 8. The extreme deciles (1, 2, 9, 10) have imbalance values at or near exactly −1 or +1, meaning many seconds have trades on only one taker side. An extreme imbalance can therefore represent a small amount of one-sided activity, not necessarily a large aggressive order. A practical predictor must combine imbalance with absolute contract flow and trade intensity.

The corrected run also compared opposing depth within five absolute-flow-size buckets. In each bucket, the thinnest opposing-depth quintile had a larger mean absolute 5-second move than the deepest opposing-depth quintile: flow-size Q1, 0.494 versus 0.350 bps; Q2, 0.655 versus 0.479 bps; Q3, 0.807 versus 0.583 bps; Q4, 0.978 versus 0.732 bps; Q5, 1.287 versus 1.037 bps. This is materially stronger descriptive evidence than the unconditioned comparison because flow magnitudes are broadly comparable within each bucket. It is still not a causal estimate: the buckets are broad, the within-bucket flow means are not identical, and volatility, spread, time-of-day, book age, and quote dynamics are not jointly controlled. The defensible statement is that lower displayed opposing depth remains associated with larger short-horizon moves after coarse stratification by absolute flow size.

Daily stability was checked by calculating the 1-second flow/return correlation separately for each UTC day. All 31 daily correlations are positive. Their unweighted mean is 0.06000. October 31 is only partially covered by the trade archive (the final eight UTC hours are absent), so its daily estimate is based on a shorter sample than the other dates. A 10,000-resample bootstrap over the 31 daily estimates gives a 95% percentile interval of [0.05645, 0.06342]. This interval describes variation across UTC-day estimates; it is not an event-level confidence interval and does not remove within-day serial dependence. Daily correlations range from 0.03770 to 0.07736, indicating the sign is not being driven by a single day, while the strength varies by day.

The corrected output therefore strengthens the descriptive answer in three ways: it repairs horizon-specific sample selection, shows the depth relationship within coarse flow-size strata, and checks whether the one-second association appears across individual days. It does not close the event-time sequencing, quote-versus-trade decomposition, multivariate confounder control, or out-of-sample validation gaps. Those are real research limitations, not reasons to repeat the same October pipeline.


---

# Learning edition: understand perpetual futures price formation from first principles

This section is written as a lesson for someone learning perpetual futures. It explains the market before discussing the statistics. The examples with round prices and small order sizes are **illustrative teaching examples**, not trades taken from the October archive.

## A. What a BTC perpetual contract is

A BTC perpetual swap is a derivative contract whose value is linked to BTC. A trader who goes long benefits from a rise in the contract price; a trader who goes short benefits from a fall. The trader does not need to buy or deliver a bitcoin. The position is managed through the exchange's margin and settlement rules.

A traditional dated future has an expiry. A perpetual contract normally has no scheduled expiry. To help keep it close to the underlying spot reference, the exchange uses periodic funding payments between long and short holders. Funding is a holding-cost mechanism and an incentive for the perpetual to stay near its reference; it is not an instruction that directly sets every order-book tick.

A beginner must distinguish four prices:

- **Last traded price:** the price of the most recent completed transaction.
- **Best bid:** the highest price currently offered by a buyer.
- **Best ask:** the lowest price currently offered by a seller.
- **Midpoint:** the average of best bid and best ask.
- **Index price:** a reference derived from underlying spot markets.
- **Mark price:** an exchange-calculated reference commonly used for margin and liquidation calculations.

These prices can differ. A chart showing last price does not necessarily show the exact price used by the exchange to calculate liquidation risk.

### Leverage and funding example

Suppose a trader controls a $10,000 position using $1,000 of initial margin. That is approximately 10x leverage. A 1% favourable move produces about $100 gross profit; a 1% adverse move produces about $100 gross loss, before fees and other adjustments. The contract did not move ten times as far: the position's change is large relative to the margin posted.

If the position's notional value is $20,000 and a funding payment rate is +0.01%, the approximate payment is $20,000 × 0.0001 = $2. Under the usual positive-funding convention, longs pay shorts. Exact payment timing and calculations depend on the exchange's rules. Funding affects the economics of holding a position; aggressive orders and resting liquidity still determine the immediate auction.

## B. The order book is the live auction

The order book is a list of limit orders waiting to trade. A limit buy says, "I will buy at this price or lower." A limit sell says, "I will sell at this price or higher." The highest bid and lowest ask are the top of the book.

Imagine the best bid is $99,990 and the best ask is $100,000.

- Spread = $100,000 − $99,990 = $10.
- Midpoint = ($99,990 + $100,000) ÷ 2 = $99,995.

A buyer who wants an immediate fill generally pays the ask. A seller who wants an immediate fill generally receives the bid. The midpoint is a useful neutral reference for measuring quote movement, but it is not normally an immediately executable price.

### How a market order walks the book

Assume the sell offers are:

| Ask price | Quantity offered |
|---:|---:|
| $100,000 | 2 contracts |
| $100,010 | 5 contracts |
| $100,020 | 10 contracts |

A market buy for one contract can fill at $100,000. A market buy for four contracts consumes two at $100,000 and two at $100,010. Its average price is:

\[
\frac{(2 \times 100{,}000)+(2 \times 100{,}010)}{4}=100{,}005
\]

The four-contract order pays a worse average price because it consumes the cheapest available offers and then reaches the next level. This is one form of market impact and slippage. The larger the order relative to available depth, the farther it may have to travel through the book.

**Depth** is the quantity waiting at selected price levels. Top-five ask depth is the sum of the quantities at the first five ask levels; top-five bid depth is defined the same way on the buy side. Displayed orders are not guaranteed to stay there. They can be cancelled, changed or replenished.

## C. Maker, taker and the meaning of buy/sell volume

A maker adds an order that rests in the book. A taker immediately trades against an order already resting there. A marketable limit order can be a taker if it crosses the spread and executes immediately.

Every completed trade has both a buyer and a seller. It is therefore misleading to say that the market had "more buyers than sellers" simply because every trade has a buyer and seller. What matters for short-term pressure is **which side initiated the trade**:

- A buyer-initiated trade means the buyer crossed the spread and accepted a seller's offer.
- A seller-initiated trade means the seller crossed the spread and hit a buyer's bid.

The October archive's side field is interpreted as taker/aggressor side. It does not identify the trader, prove that the trade opened a new position, or reveal whether the participant was an institution.

## D. Why aggressive orders move prices

A market buyer consumes offers from the cheapest ask upward. If the best ask is exhausted, the next available ask may be higher. A market seller consumes bids from the highest bid downward. If the best bid is exhausted, the next bid may be lower.

For example, suppose the best bid is $99,990 and the best ask is $100,000, so the midpoint is $99,995. If buyers consume the $100,000 offer and the next offer is $100,010 while the bid stays unchanged, the new midpoint is $100,000. The midpoint rose by $5. If the bid also moves to $100,000, the midpoint becomes $100,005.

Notice that the midpoint responds to both sides of the quote. Price can also move without a trade at the new price. A seller may cancel a cheap offer, raising the best ask; a buyer may cancel a high bid, lowering the best bid. Market makers can reprice quotes when volatility or information changes. Price formation is therefore the interaction of executed trades **and** quote revisions.

## E. Why the same flow has a different effect in a thin or deep book

Think of aggressive flow as pressure and the opposing book as the resistance available to absorb it. A buyer-initiated order faces the ask book. A seller-initiated order faces the bid book. If the opposing side is deep, the same order may consume only a small part of the available quantity. If it is thin, the same order may consume several price levels.

This is why the same order can move price more in one market state than another. But a single depth snapshot is not the whole story. If new orders quickly appear after a level is consumed, the book is replenishing. If resting orders disappear before execution, the visible depth was not durable. To measure resilience properly, researchers need the sequence of order-book updates, not just a snapshot.

## F. How the October study measures flow

For each second, the analysis adds buyer-initiated contracts and seller-initiated contracts.

- Signed flow = buy contracts − sell contracts.
- Total flow = buy contracts + sell contracts.
- Flow imbalance = signed flow ÷ total flow.

Example: 80 buyer-initiated contracts and 20 seller-initiated contracts produce signed flow of +60, total flow of 100, and imbalance +0.60. The second is buyer-dominated. If the values are 20 and 80, imbalance is −0.60. If both sides initiate 50 contracts, imbalance is zero.

Imbalance describes the **ratio**, not the amount. Eight buys and two sells produce +0.60, just like 800 buys and 200 sells. The second example has one hundred times the activity. A serious interpretation therefore combines imbalance with absolute contract flow, trade count and available depth.

The forward midpoint return compares the midpoint in the predictor second with the midpoint exactly one, five, ten, thirty or sixty seconds later. A basis point (bp) is 0.01%. At a BTC price of $100,000, one basis point corresponds to $10. A 0.5 bp move corresponds to $5 at that price.

## G. What the corrected October results mean

The corrected run calculates a separate valid-observation condition for each future horizon. The resulting correlations between one-second taker-flow imbalance and forward midpoint return are:

| Forward horizon | Correlation | Valid seconds |
|---|---:|---:|
| 1 second | +0.05710 | 2,258,401 |
| 5 seconds | +0.05205 | 2,258,370 |
| 10 seconds | +0.04298 | 2,258,332 |
| 30 seconds | +0.02828 | 2,258,181 |
| 60 seconds | +0.02070 | 2,257,946 |

A positive coefficient means that more buyer-dominated seconds tend to be followed by higher midpoints, while more seller-dominated seconds tend to be followed by lower midpoints. The coefficients are small. A correlation of 0.057 is **not** a 5.7% return, a 5.7% chance of winning, or the percentage of price movement caused by trades.

The association weakens as the horizon grows. This is consistent with immediate order-flow information losing strength as other orders, quotes and information arrive. It does not show that the market reverses: all five full-sample correlations remain positive.

## H. Why flow deciles are not a ready-made trading signal

The observations are grouped into ten flow-imbalance deciles. The sell-heavy groups generally have negative future midpoint returns and the buy-heavy groups generally have positive returns, but the pattern is not perfectly monotonic. Decile 3 is more negative than decile 1; decile 8 is more positive than decile 10; and decile 6 has a slightly negative sixty-second average despite positive average imbalance.

The extreme deciles often have imbalance equal to +1 or −1. That only means all recorded trades in the second were initiated from one side. It does not mean the activity was large. A tiny one-sided burst and a very large one-sided burst can both have imbalance +1.

For that reason, a rule such as "buy whenever imbalance exceeds 0.8" is incomplete. It needs a minimum absolute-flow condition, trade-intensity check, opposing-depth condition, acceptable spread, and fresh book observation. It also needs a realistic delayed entry price.

## I. The depth result and why the corrected comparison matters

In the unconditional comparison, mean opposing top-five depth rises from about 90.49 contracts in the thinnest quintile to about 1,995.95 contracts in the deepest. Mean absolute five-second midpoint movement falls from about 0.914 bps to about 0.593 bps. But the thin-depth group also has larger average absolute flow, so the unconditional comparison cannot isolate depth.

The corrected run therefore divides observations into five absolute-flow-size buckets and compares the thinnest and deepest opposing-depth groups within each bucket:

| Absolute-flow bucket | Thinnest depth: mean absolute 5s move | Deepest depth: mean absolute 5s move |
|---|---:|---:|
| Q1 | 0.494 bps | 0.350 bps |
| Q2 | 0.655 bps | 0.479 bps |
| Q3 | 0.807 bps | 0.583 bps |
| Q4 | 0.978 bps | 0.732 bps |
| Q5 | 1.287 bps | 1.037 bps |

The thinnest-depth group has the larger average move in all five flow-size buckets. This is more informative than the unconditional comparison because the observations are compared within broad flow-size ranges. It is still not a causal estimate: the buckets are broad and do not jointly control volatility, spread, time of day, book age and quote changes.

## J. A worked trading interpretation — and why it is not yet a strategy

Imagine a hypothetical second with buyer-initiated flow. Before acting, a trader should ask:

1. Was the flow large in absolute terms, or was the imbalance extreme only because very few contracts traded?
2. Is the ask side actually thin, or is there enough displayed quantity to absorb the order?
3. Is the spread narrow enough that a possible midpoint move is larger than the cost of crossing the spread?
4. Is the order-book observation fresh, or could the displayed liquidity already have changed?
5. Has the price already moved before the trader's order can reach the exchange?
6. What are the actual entry and exit prices after fees, slippage and funding?

A midpoint increase is not automatically a tradable profit. A long typically enters by buying at or near the ask and exits by selling at or near the bid. The spread is paid on both sides of a round trip, in addition to fees and any market impact. The research measures midpoint movement; it does not claim that the measured movement is available to a trader after execution costs.

A responsible follow-up strategy test would define a signal in advance, simulate delayed execution against the order book, include fees and slippage, record missed and partial fills, and test on a later chronological period that was not used to tune the rule.

## K. What this answer establishes — and what it does not

The October data support this plain-language explanation: aggressive taker orders create immediate directional pressure, and the amount of available liquidity on the opposing side is associated with how large the short-term midpoint response is. Thin opposing depth is associated with larger five-second moves even within broad absolute-flow-size groups.

The analysis does not identify the participant behind each order, prove institutional intent, fully separate trade-driven price changes from quote revisions, or establish a profitable strategy. It uses a one-second joined view rather than a fully reconstructed event-by-event book. The trade archive also lacks the final eight UTC hours of 31 October; those hours are not treated as zero-volume observations.

The corrected descriptive answer to Question 1.1 is therefore complete at this level: perpetual prices form through a continuous auction in which aggressive order flow interacts with resting and changing liquidity. A deeper causal decomposition and execution test are separate research questions, not reasons to repeat the same October descriptive run.

**Corrected evidence source:** [GitHub Actions run 49111270610](https://github.com/teddyjeremy/btc-okx-market/actions/runs/49111270610).


## More beginner examples: spot basis, liquidations, open interest and reading the market

### How the perpetual relates to spot

The perpetual is a derivative; spot is the market where BTC itself changes hands. The perpetual can trade above or below its index reference. The difference is the basis. If the index is $100,000 and the perpetual trades at $100,080, the perpetual is $80 above the reference. If the perpetual later trades at $100,020 while the index is unchanged, the premium has narrowed by $60 without spot having moved. Funding and arbitrage incentives can influence this relationship, but they do not force an instantaneous match.

Funding is a periodic transfer between long and short holders under the exchange's rules. A positive funding rate usually means longs pay shorts. It can make holding a long more expensive, but it is not an automatic instruction to sell and does not set every next trade price. The order book still determines immediate execution.

### Liquidations can add forced orders

A liquidation occurs when a position no longer meets the exchange's margin requirements. Closing a long requires selling; closing a short requires buying. If many leveraged longs are liquidated during a fall, forced selling can add to aggressive sell flow. If the bid book is thin, that extra flow may push price farther and bring other positions closer to liquidation. A rising market can produce the reverse sequence with short liquidations and forced buying.

A fast candle is not proof of a liquidation cascade. To establish that explanation, liquidation events must be aligned with trades, order-book changes and price movement. Without those records, liquidation is a possible mechanism, not a confirmed cause.

### Open interest is not a count of bullish traders

Open interest counts outstanding contracts. It differs from volume, which counts contracts traded during an interval. Every open contract has both a long and a short. Rising open interest therefore does not mean there are more longs than shorts. It means more contracts remain open. Price, taker-side flow, funding, positioning ratios and liquidation data must be interpreted together.

### Five simple reading exercises

1. **Spread and midpoint:** best bid $49,990, best ask $50,010. Spread is $20 and midpoint is $50,000. If ask moves to $50,030 while bid stays fixed, midpoint becomes $50,010. It has risen $10 even if no trade printed at $50,010.
2. **Imbalance versus size:** 9 buyer-initiated and 1 seller-initiated contract gives +0.80 imbalance. So does 900 buys and 100 sells. The ratio is identical, but the second second has one hundred times more contracts. Signal strength should not be judged by imbalance alone.
3. **Thin versus deep offers:** a six-contract market buy meets 30 contracts near the ask in one case, but only four contracts across the first two levels in another. The same order can have a very different average fill price because it consumes a different share of available depth.
4. **Funding:** positive funding means longs pay shorts at settlement under the usual convention. It does not mean the next candle must be red.
5. **Open interest:** an increase of 5,000 contracts means more contracts remain open. It does not mean there are 5,000 net new longs; each contract has both sides.

### Beginner's checklist

Identify whether the chart shows last price, mark price, index price or midpoint. Inspect spread and depth. Identify the aggressor side, then check absolute contract flow and trade count. Ask whether the opposing book is thin and whether the displayed depth is fresh. Compare perpetual price with index, and interpret funding and open interest as context rather than standalone direction signals. Finally, compare any expected price move with spread, fees, slippage, latency and funding. A directional prediction is not a trading edge unless it remains profitable after realistic execution costs and an untouched chronological test.
