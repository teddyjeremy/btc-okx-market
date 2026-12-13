# Question 1.2 — How Does Price Respond to Aggressive Buying and Selling?

**Status:** Descriptive October 2026 investigation completed using the existing archive and corrected Q1.1 analysis output. This is a focused answer to the second Module 1 question, not a new collection run, causal identification, or profitability test.  
**Instrument:** OKX BTC-USDT-SWAP  
**Research window:** 2026-10-01 00:00:00 UTC inclusive to 2026-11-01 00:00:00 UTC exclusive  
**Primary data:** October individual trades and 50-level order-book stream  
**Raw dataset:** [ndeda/btc-okx-market-data](https://huggingface.co/datasets/ndeda/btc-okx-market-data)  
**Corrected analysis evidence:** [GitHub Actions run 49111270610](https://github.com/teddyjeremy/btc-okx-market/actions/runs/49111270610)

## 1. The question and direct answer

This investigation answers exactly: **How does price respond to aggressive buying and selling?**

In the covered October sample, buyer-initiated trade flow is associated with small positive changes in the subsequent order-book midpoint, while seller-initiated flow is associated with small negative changes. The relationship is strongest at the shortest measured horizon and becomes weaker as the forward horizon increases. The response also depends on the amount of displayed liquidity on the side opposing the aggressive flow.

The evidence supports a market-mechanics explanation: aggressive buyers consume resting asks; aggressive sellers consume resting bids. If the quantity available at the best price is insufficient, execution can continue into worse price levels. The same order quantity can therefore have different effects in a thin and a deep book. Quotes can also be cancelled, replenished, or repriced, so executed flow is only one part of the price response.

These are descriptive associations. They do not prove that aggressive flow causes the whole subsequent price move, that every buy raises price or every sell lowers it, or that the relationship is profitable after execution costs.

## 2. What “aggressive” means

Every executed trade has both a buyer and a seller. The distinction used in order-flow research is which side initiated the execution.

- An **aggressive buyer / taker buyer** demands immediate execution against resting sell orders (the ask side).
- An **aggressive seller / taker seller** demands immediate execution against resting buy orders (the bid side).
- A **passive or maker order** rests in the book and supplies liquidity until another order executes against it.

The OKX trade archive's side field follows the taker-side convention. A buy trade is buyer-initiated; a sell trade is seller-initiated. Aggressor status describes execution mechanics, not trader identity, sophistication, size, or motive.

A market order is not the only possible aggressive order. A limit order priced so that it immediately crosses the spread and executes can also be marketable/taker flow. The key property is immediate execution against resting liquidity.

## 3. How aggressive flow can change price

The order book contains resting bids and asks. The best bid is the highest displayed buy price; the best ask is the lowest displayed sell price. The quoted spread is best ask minus best bid. The midpoint is:

**midpoint = (best bid + best ask) / 2**

Consider an illustrative ask book:

| Ask price | Resting quantity |
|---:|---:|
| 100,010 | 2 contracts |
| 100,020 | 3 contracts |
| 100,030 | 5 contracts |

An aggressive buy for one contract can execute at 100,010. A buy for four contracts can consume the two contracts at 100,010 and two at 100,020. A buy for eight contracts can consume all of the first two levels and part of the third. This is commonly described as **walking the book**.

The buyer is not moving the price by an arbitrary fixed amount. The order is consuming the available quantity at successive prices. If the ask side is thin, a given order can exhaust more price levels. If the ask side is deep, the same order may execute entirely at the best ask. The mirror image applies to aggressive selling against bids.

This is why the response depends on more than the sign of flow. Relevant conditions include order size, depth at the best quote and nearby levels, spread, quote cancellations, new limit orders, replenishment, competing flow, and the speed at which the book changes.

Displayed liquidity is not guaranteed executable liquidity. Orders can be cancelled or repriced before an incoming order reaches them. Hidden liquidity may not appear in the displayed book. A static snapshot therefore describes visible resting quantity at its observation time, not a guarantee that the quantity remains available.

## 4. Measurement design

Trades were aggregated into one-second buckets. For each second:

- Buy contracts = sum of buyer-initiated contract quantities.
- Sell contracts = sum of seller-initiated contract quantities.
- Signed flow = buy contracts minus sell contracts.
- Total flow = buy contracts plus sell contracts.
- Flow imbalance = signed flow divided by total flow.

**signed flow = buy contracts − sell contracts**  
**flow imbalance = (buy contracts − sell contracts) / (buy contracts + sell contracts)**

A value near +1 means nearly all observed contracts in that second were buyer-initiated. A value near −1 means nearly all were seller-initiated. A value near zero means the two taker sides were more balanced.

Example: 120 buyer-initiated contracts and 80 seller-initiated contracts produce signed flow of +40, total flow of 200, and imbalance of +0.20. A second with 100 buy and 100 sell contracts has zero imbalance despite the same total activity. Both direction and absolute activity must therefore be retained. A 100% imbalance on one contract is not equivalent to a 100% imbalance on 10,000 contracts.

The response variable is the forward return of the order-book midpoint. Midpoint is used rather than relying only on the last trade because the best bid and ask can change even when no execution occurs at the new quote. Midpoint is not an executable price: an immediate buyer generally pays the ask and an immediate seller receives the bid.

Contract quantities remain in contracts. They are not silently converted into BTC or USD notional.

## 5. Data and coverage

The trade coverage audit streamed 72,065,031 CSV rows. Exactly 71,415,306 fell inside the October UTC window. The audit found zero malformed trade rows and zero out-of-order timestamp transitions. The first in-window trade was at 2026-10-01 00:00:00.165 UTC and the last was at 2026-10-31 15:59:59.878 UTC.

The monthly trade archive ends at the Asia/Shanghai calendar boundary. Consequently, the final eight UTC hours of October are absent. Trades appear in 44,160 of 44,640 UTC minute bins (98.92%); the 480 missing minutes are concentrated at the end of the month. They are not interpreted as zero trading. Conclusions apply only to the covered part of October.

The 50-level book audit streamed 218,720,933 rows. It found zero malformed timestamp rows, 30 out-of-order exchange-timestamp transitions, 12 positive gaps above one second, three above five seconds, none above 60 seconds, and a maximum positive gap of 8.3 seconds. Exchange timestamps were used for alignment.

The joined analysis contains approximately 2.258 million trade-active seconds and approximately 71.38 million eligible trades. It does not insert synthetic zero-flow observations into quiet seconds. Results therefore describe trade-active seconds with eligible book observations, not every second of the month.

## 6. Main directional result

The corrected correlations between signed flow imbalance and forward midpoint return are:

| Forward horizon | Correlation |
|---:|---:|
| 1 second | +0.05710 |
| 5 seconds | +0.05205 |
| 10 seconds | +0.04298 |
| 30 seconds | +0.02828 |
| 60 seconds | +0.02070 |

Each horizon uses its own exact-future-observation validity check. The valid sample counts are 2,258,401 at 1s; 2,258,370 at 5s; 2,258,332 at 10s; 2,258,181 at 30s; and 2,257,946 at 60s.

The positive one-second correlation means that buyer-dominated seconds tend, on average, to precede positive midpoint changes, while seller-dominated seconds tend to precede negative midpoint changes. The coefficient is small. A correlation of +0.05710 is not a 5.71% return, not a 5.71% chance of profit, and not the fraction of trades that move price. It is a weak positive linear association between two variables.

The mean next-one-second midpoint return in the most sell-heavy decile is -0.02896 bps. In the most buy-heavy decile it is +0.02264 bps. The difference is 0.05160 bps. One basis point is 0.01%, so this average difference is small. It is not an individual-trade forecast.

**Interpretation:** taker flow contains directional information at short horizons, but the measured linear relationship is modest. Flow imbalance alone is not a sufficient trading rule.

## 7. How the response changes with time

The correlation decreases from +0.05710 at one second to +0.02070 at sixty seconds. This indicates that the linear association between the current second's flow imbalance and the forward midpoint return becomes weaker over longer horizons.

A declining positive correlation does **not** establish a reversal. It does not mean that price must fall after buyer flow or rise after seller flow at sixty seconds. It means only that the original flow observation has a weaker linear relationship with the longer-horizon return. Other trades, quote changes, new information, and opposing flow can alter the path.

To establish continuation or reversal, an event study would need to define flow episodes, measure the immediate response, then calculate subsequent returns and adverse/favourable excursions at pre-specified horizons. A negative conditional return after the initial move would be evidence relevant to reversal; the declining correlations alone are not.

## 8. Flow deciles: the response is not perfectly monotonic

The mean next-one-second midpoint returns by flow decile are:

| Decile | Mean flow imbalance | Mean next 1s return (bps) |
|---:|---:|---:|
| 1 — sell-heavy | -1.0000 | -0.02896 |
| 2 | -1.0000 | -0.02120 |
| 3 | -0.9908 | -0.04725 |
| 4 | -0.8464 | -0.04015 |
| 5 | -0.3328 | -0.01900 |
| 6 | +0.4115 | +0.01541 |
| 7 | +0.8760 | +0.04164 |
| 8 | +0.9941 | +0.04786 |
| 9 | +1.0000 | +0.02547 |
| 10 — buy-heavy | +1.0000 | +0.02264 |

The strongest negative mean is in decile 3, not decile 1. The strongest positive mean is in decile 8, not decile 10. This rejects a simplistic rule that the more extreme the imbalance, the larger the next price response.

Several deciles have mean imbalance exactly -1 or +1. That means those seconds had trades on only one taker side; it does not guarantee high volume. Some one-sided seconds may contain very little trading. A useful model must combine direction with absolute contract volume, trade count or intensity, and market state.

The decile results are descriptive averages. They do not show that the extreme deciles are the best entry triggers, and they do not include realistic fills or transaction costs.

## 9. The role of opposing displayed depth

For buyer-initiated flow, the opposing side is the ask book. For seller-initiated flow, it is the bid book. The analysis groups trade-active seconds by displayed top-five depth on that opposing side.

| Opposing-depth group | Mean opposing depth (contracts) | Mean absolute signed flow (contracts) | Mean absolute 5s move (bps) |
|---|---:|---:|---:|
| 1 — thinnest | 90.49 | 96.52 | 0.914 |
| 2 | 375.45 | 86.34 | 0.709 |
| 3 | 661.89 | 72.26 | 0.619 |
| 4 | 1,013.71 | 65.26 | 0.599 |
| 5 — deepest | 1,995.95 | 53.48 | 0.593 |

The thinnest-depth group has a 0.914 bps mean absolute five-second midpoint move, compared with 0.593 bps in the deepest group. That is about 54.1% larger. However, the thinnest group also has larger average absolute signed flow (96.52 contracts versus 53.48). This raw comparison does not isolate the effect of depth.

A further comparison within broad absolute-flow-size quintiles finds that thin-depth observations have larger average absolute five-second moves in every bucket:

| Absolute-flow quintile | Thin opposing depth (bps) | Deep opposing depth (bps) |
|---:|---:|---:|
| Q1 — smallest flow | 0.494 | 0.350 |
| Q2 | 0.655 | 0.479 |
| Q3 | 0.807 | 0.583 |
| Q4 | 0.978 | 0.732 |
| Q5 — largest flow | 1.287 | 1.037 |

This strengthens the descriptive evidence that thin opposing depth is associated with a larger response even when broad flow size is made more comparable. It is not a fully controlled causal estimate: within-bucket flow still varies, and volatility, spread, time of day, book freshness, quote revisions, and event clustering are not all controlled simultaneously.

## 10. Worked example: same buy, different book

Suppose an aggressive buyer wants to buy 10 contracts.

- In a thin book, the best ask has 2 contracts, the next ask has 3, and the next has 5. The order consumes all three levels. If offers are not replenished, the best ask after execution may be higher and the midpoint may rise.
- In a deep book, the best ask has 100 contracts. The same 10-contract order executes at the best ask and leaves 90 contracts displayed. If the remaining offer stays in place and the bid does not independently move, the immediate quote response may be much smaller.

The order quantity is identical; the available liquidity differs. This illustrates why aggressive flow and book depth should be studied together. It is a mechanics example, not a claim that these exact levels occurred in the October sample.

## 11. Trade price, midpoint, and quote revisions

The last traded price is the price of the most recent execution. The midpoint is the average of the best bid and ask. These are not interchangeable.

For example, if the bid is 100,000 and the ask is 100,010, the midpoint is 100,005. If the ask is cancelled and replaced at 100,020 while the bid remains unchanged, the midpoint becomes 100,010 even if no trade occurs at 100,020. The market has repriced its quote without a trade at the new ask.

The current analysis measures forward midpoint returns. It does not fully decompose midpoint changes into trades consuming resting liquidity, cancellations, new submissions, and replenishment. One-second aggregation also does not prove exact event ordering between every trade and every book update within the same second. A full event-by-event reconstruction is required for that stronger claim.

## 12. What is supported and what is not

### Supported by the October sample

1. Buyer-dominated taker-flow seconds are associated with positive forward midpoint returns.
2. Seller-dominated taker-flow seconds are associated with negative forward midpoint returns.
3. The measured flow/return association weakens from one second through sixty seconds.
4. Flow-decile responses are not perfectly monotonic; the most extreme imbalance does not produce the largest mean response.
5. Thinner opposing displayed depth is associated with larger absolute five-second movement, including within broad flow-size quintiles.

### Not established

1. Aggressive flow causes the entire subsequent price move.
2. Every aggressive buy raises price or every aggressive sell lowers it.
3. The largest imbalance is the best predictor.
4. The effect is profitable after spread, fees, slippage, latency, partial fills and funding.
5. A specific institution or trader caused the observed flow.
6. The displayed book snapshot was fully executable at the moment of every trade.
7. Price reverses after sixty seconds.

## 13. Statistical and data limitations

The observations are time-dependent. Consecutive seconds share market conditions and flow can arrive in bursts. Treating every second as independent would overstate statistical confidence. The current result does not include a full event-level block-bootstrap confidence interval for the flow coefficient or decile spread, nor a chronological untouched holdout for predictive validation.

The trade archive is missing the final eight UTC hours of October. The order-book audit also found a small number of out-of-order timestamp transitions and gaps. These intervals should be flagged in event-time work. The analysis uses trade-active seconds and valid book observations; quiet seconds are not zero-filled.

The one-second aggregation does not enforce exact ordering between every trade and selected book update within the second. The depth comparison is observational and not a complete multivariable control. October is one month on one instrument, so the result may depend on the market regime.

## 14. Trading-system relevance

A possible future feature could combine signed taker contracts, total taker contracts, flow imbalance, trade count, opposing top-five depth, spread, recent volatility, and the age of the latest book update. A pressure measure normalized by opposing depth may be worth testing, but its exact formula and thresholds must be specified and validated rather than chosen after inspecting the same month.

The feature must use only information available at the decision time. Replay and live operation must use the same feature calculation. A realistic replay must model signal availability, network and execution delay, the price available at order arrival, spread crossing, walking the book, slippage, partial fills, missed fills, fees, position management, and funding where relevant.

**Current status: research candidate, not a validated edge.** The measured average response is small. The flow feature may still be useful as one input to a broader market-state model, but only if it adds predictive value out of sample and survives realistic executable replay.

## 15. Final conclusion

For OKX BTC-USDT-SWAP in the covered part of October 2026, aggressive buying and selling are associated with immediate directional movement in the order-book midpoint. Buyer-initiated flow is followed by small positive midpoint changes on average; seller-initiated flow is followed by small negative midpoint changes on average. The one-second flow-imbalance/forward-return correlation is +0.05710 and declines to +0.02070 at sixty seconds.

The response depends on the order book. The thinnest opposing-depth group has a mean absolute five-second move of 0.914 bps, compared with 0.593 bps in the deepest group. The thin-versus-deep difference remains in each broad flow-size bucket, but this is still observational evidence, not causal identification.

The practical lesson is: **aggressive orders express urgency; the resting book determines how much visible liquidity is available to meet that urgency; quote changes and replenishment shape the final response.** Directional flow is useful information, but its size, depth, timing, and execution cost matter. The October evidence supports further testing of a combined flow-and-liquidity feature. It does not support a stand-alone trading rule or a profitability claim.

## Reproducibility

- Corrected analysis run: [49111270610](https://github.com/teddyjeremy/btc-okx-market/actions/runs/49111270610)
- Raw October archive: [Hugging Face dataset](https://huggingface.co/datasets/ndeda/btc-okx-market-data)
- Project specification: Module 1 — Price Formation and Market Structure, second question.
- The accompanying DOCX/PDF report contains the expanded teaching explanations and charts.
