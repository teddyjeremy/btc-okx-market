# EXP-0007 — Corrected 1–50-level liquidity, OI and positioning findings

**Instrument:** OKX BTC-USDT-SWAP  
**Expanded Q3 source:** run 49487211487  
**Corrected candidate replay:** run 49492631277  
**Corrected context enrichment:** run 49494053460  
**Status:** Completed first corrected context pass; exploratory only. No strategy promotion.

## 1. What this corrected run contains

The corrected enrichment joins the corrected candidate replay to the expanded 1–50-level order-book data, OI, account and top-trader positioning, taker volume, funding, and mark/index context.

| Data check | Result |
|---|---:|
| Corrected replay trade-ledger rows | 85,545 |
| Enriched trade-ledger rows | 85,545 |
| Candidate signal events | 1,272 |
| Enriched signal events | 1,272 |
| Duplicate one-second book buckets excluded | 7 |
| Signal events without book context because their prior-second bucket was duplicated | 8 |
| Available book/context fields | 58 |

The merge now uses the fully completed second before the entry decision (entry_sec - 1) for explanatory book and trade-flow features. It enforces a many-to-one merge. The row counts match the replay, so this context join does not manufacture extra trades or signal events.

The execution reference remains the latest book snapshot in the next one-second bucket, crossed by half the observed spread. That is a delayed execution approximation, not a guaranteed fill.

## 2. What the 1–50-level book tells us about nearby liquidity

The 50-level book is much more concentrated near the best bid and ask than the level count alone might suggest.

Across the 1,264 signal events with valid book context:

| Side | Depth within 1 bp as share of top-50 depth | Depth within 2 bp as share of top-50 depth | 2 bp depth equals top-50 depth |
|---|---:|---:|---:|
| Bid | Mean 92.6%; median 100% | Mean approximately 100%; median 100% | 99.2% of observations |
| Ask | Mean 92.9%; median 100% | Mean approximately 100%; median 100% | 99.4% of observations |

The 5 bp and 10 bp bands also equal top-50 depth in about 99.4% of observations. In this sample, almost all displayed liquidity represented by the first 50 price levels sits within about 2 basis points of the midpoint.

**Why this matters:** a 50-level snapshot already captures most of the very-near-market displayed depth. The separate 400/5000-level archives are still useful, but their main added value will be measuring deeper liquidity beyond this near-touch zone, large-order capacity, and how much a larger order would move through the book.

### Does a single depth measure explain Candidate A's returns?

Not reliably. Candidate A is the long setup, and its entry-context correlations were calculated separately for the development and later segments, and for 30- and 60-minute exits. Each cell contains only 16–35 trades with the relevant field available.

- Bid depth at levels 1, 5, 10 and 20 had negative Spearman associations with net trade return in all four cells, but the strength varied from almost zero to moderate.
- Total top-50 bid depth was weaker and changed sign in the later 30-minute cell.
- Ask-side depth levels did not show a similarly stable pattern.
- Ask-depth change over 60 seconds was positively associated with returns in all four cells, but the relationship was weak in some cells and is not proof of replenishment.
- Spread was positively associated with return in these samples, especially in the later segment. A wider spread can also mean worse execution and may be acting as a volatility/regime proxy; it is not a reason to prefer expensive entries.
- Book imbalance, microprice, flow imbalance and pressure ratio did not produce a stable, monotonic rule across both periods and both holding horizons.

The depth-change measures come from one-second snapshots. They show that displayed depth changed; they do not identify whether the change came from new limit orders, cancellations, executions or a mixture. We cannot call a snapshot depth increase “institutional replenishment” without event-level evidence.

## 3. Open interest: a multi-horizon clue, not a rule

Several OI changes had different associations depending on the measurement horizon. For Candidate A's long trades, the following Spearman correlations with net return appeared in all four segment/holding-period cells:

| OI feature | Development 30m | Development 60m | Later 30m | Later 60m |
|---|---:|---:|---:|---:|
| 1h OI USD change over 1h | -0.228 | -0.126 | -0.120 | -0.085 |
| 1h OI USD change over 4h | +0.262 | +0.187 | +0.161 | +0.107 |
| 1h OI USD change over 12h | +0.257 | +0.194 | +0.113 | +0.071 |
| 1h OI contracts change over 4h | +0.244 | +0.195 | +0.115 | +0.025 |
| 1h OI contracts change over 24h | +0.481 | +0.327 | +0.018 | +0.017 |

This suggests a testable multi-horizon pattern: a recent one-hour reduction in OI, occurring after OI had expanded over a longer four- or twelve-hour window, may be more favourable for this particular long reversal candidate than a simple “OI is rising” rule.

That is **not yet a trading rule**. The correlations are based on small samples; the longer-horizon contract OI relationship weakens considerably in the later segment; and a correlation does not tell us whether positions were opened, closed, hedged or liquidated. The next experiment must test joint price/OI states directly.

## 4. Account positioning versus top-trader positioning

The ratio fields measure different things:

- The all-trader account ratio compares the number of long and short accounts.
- OKX describes “top traders” as the top 5% of traders with the largest open-position value.
- The top-trader account ratio compares the number of long and short accounts within that top group.
- The top-trader position ratio compares the long and short position amounts within that top group.

These are aggregate positioning statistics. They do not identify a firm, a named trader, a specific entry price, or whether a position is a hedge.

Official definitions: [OKX API — trading statistics](https://www.okx.com/docs-v5/en/).

For Candidate A, the correlations were:

| Positioning feature | Development 30m | Development 60m | Later 30m | Later 60m |
|---|---:|---:|---:|---:|
| All-account long/short account ratio | +0.165 | +0.159 | +0.256 | +0.285 |
| Top-trader long/short account ratio | -0.004 | -0.035 | +0.309 | +0.354 |
| Top-trader long/short position ratio | -0.150 | -0.150 | -0.348 | -0.437 |

The most consistent directional association is that a higher all-account long/short account ratio accompanied better Candidate A long outcomes, while a higher top-trader position ratio accompanied worse outcomes. In plain language, the long candidate tended to do better when the broad account count was more long-biased but the largest-position traders were less long-biased.

That divergence is worth testing. It does **not** prove that large traders were wrong, that institutions were entering shorts, or that they lost money. Top traders are an exchange-defined top 5% group, not a verified list of institutions.

A derived ratio-of-ratios (all-account long/short account ratio divided by top-trader position ratio, expressed in log terms) had positive rank associations in all four cells, but the quartile outcomes were not cleanly monotonic. It is a feature to test, not a filter to adopt.

## 5. Funding, taker volume and mark/index premium

### Funding

The funding archive contains 93 parsed records in the October collection. For the Candidate A baseline 30- and 60-minute time-exit trades, the estimated funding adjustment had:

- Mean change to trade return: about -0.08 bps.
- Median change: 0 bps.
- Range: about -1.00 to +0.47 bps.

Most short-duration trades did not cross a funding settlement. The current estimate is small relative to the tested 2 bps extra round-trip cost stress, but funding timestamp semantics and exact contract cashflow treatment still need final validation.

Funding-rate correlations changed sign across segments and holding periods. No funding threshold is supported as an entry filter.

### Taker volume

Daily taker buy/sell ratio was negatively associated with Candidate A returns in the later segment but was near zero or positive in development. This regime change makes it unsuitable as a fixed filter. Hourly taker-flow changes need to be tested jointly with price and OI rather than interpreted alone.

### Mark/index premium

Mark/index premium correlations with Candidate A outcomes were close to zero in these small samples. It remains useful as a risk and market-state monitor, but this pass did not find evidence for a standalone entry rule.

## 6. Why these findings are not yet an edge

The context correlations use Candidate A's unfiltered baseline and are separated by holding period and chronological segment, avoiding repeated rows across overlapping entry filters. Even so:

- Development cells have only about 16–20 trades with hourly OI/positioning coverage; later cells have about 26–35.
- The October 21–31 segment was already inspected in earlier work and is not an untouched holdout.
- Many metrics were examined. A few moderate correlations can appear by chance.
- Quartile tests were not consistently monotonic. A correlation coefficient alone can be driven by a small number of observations.
- Hourly OI and positioning coverage begins only around October 13, so the early part of the month is not covered by those fields.
- Daily series are joined with a 24-hour availability lag; hourly series use a 1-hour lag.
- The first 50 levels are displayed liquidity, not a guarantee that a market order can execute there.
- The current data is based on one-second book snapshots, not every order-book update.
- There is no dedicated historical liquidation feed in the current dataset. Liquidation-like states remain proxies.
- The October trade archive has incomplete coverage in its final eight hours.

## 7. Can this identify where institutions enter, or whether they usually lose?

No—not at the individual-trader level. Public aggregate trades, order books, OI and top-trader ratios do not reveal a specific institution's account, entry price, position purpose, stop, hedge or realised PnL.

We can investigate institutional-style footprints, such as unusually large aggressive executions, price impact, absorption, liquidity replenishment and subsequent markouts. We can also observe whether the exchange-defined top 5% group is more long- or short-positioned. But we cannot use these aggregates to calculate whether institutions “usually lose.”

To study that question responsibly, the next analysis must measure what happened after observable large-flow events, not guess the identity or profitability of the participants.

## 8. Next experiments

1. **Price/OI quadrant study:** align price returns and OI changes over 1h, 4h and 12h; test price up/down × OI up/down separately for long and short setups. Specifically test whether short-term OI contraction after longer-term OI expansion improves Candidate A.
2. **Positioning divergence study:** add changes in all-account, top-trader account and top-trader position ratios over 1h/4h/12h/24h; test the account-count versus position-size divergence with chronological splits.
3. **400/5000-level depth study:** sample the deeper archives around candidate entries and large-flow events. Compare depth at 10/25/50/100/200/400/5000 levels, distance bands, estimated VWAP and slippage for several order sizes. Measure whether deeper levels add information beyond the first 50.
4. **Aggressive-flow event study:** use individual trade records to identify unusually large buy/sell bursts. Measure immediate and delayed price impact, opposing liquidity consumed, depth recovery, spread changes, microprice, MFE, MAE and markouts at 1s/5s/30s/1m/5m/15m.
5. **Absorption and replenishment tests:** distinguish high aggressive volume with little price progress from moves where price impact persists. Use a sequence of book snapshots and trade events; do not infer cancellations from snapshots alone.
6. **Execution replay:** add actual fee tiers, latency, partial-fill assumptions, stop gaps, market impact and contract/notional conversion.
7. **Fresh validation:** freeze any candidate rules before testing a future untouched period. Do not tune repeatedly against October 21–31.

## Current decision

**No liquidity, OI, positioning, funding or mark/index filter is promoted yet.** The most useful clues to test next are the multi-horizon OI pattern and the divergence between all-account long/short counts and top-trader position amounts. The first 50 book levels show that nearly all of their displayed depth lies within 2 bps, so the 400/5000-level archive is the next necessary step for studying deeper liquidity.

Candidate A remains the only strategy research lead from the corrected replay, but it still needs a proper price/OI state test, event-based liquidity study, execution audit and genuinely new out-of-sample validation.
