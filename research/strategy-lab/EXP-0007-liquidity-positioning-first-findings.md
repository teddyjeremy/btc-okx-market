# EXP-0007 — First liquidity and positioning findings

**Instrument:** OKX BTC-USDT-SWAP  
**Source window:** October 2026 UTC  
**Source workflow:** https://github.com/teddyjeremy/btc-okx-market/actions/runs/49487211487  
**Compact export:** https://github.com/teddyjeremy/btc-okx-market/actions/runs/49491353935  
**Status:** Exploratory findings; no strategy promotion.

> **Superseded first-pass note:** the initial 46,760-row ledger and its pooled results below came from the earlier candidate replay and same-second context join. They are retained as an audit trail, not as the current result. Use [the corrected replay findings](EXP-0006-corrected-1m-replay-49492631277.md) and [the corrected 1–50-level context findings](EXP-0007-corrected-context-49494053460.md) as the current evidence. The corrected context contains 85,545 rows, 1,272 signal events, prior-second book/flow features and no row inflation.

## 1. What was actually analysed

The compact export contains 46,760 candidate trade-ledger rows across four candidate families and multiple entry/exit configurations; 1,272 signal-event rows; 1,269 distinct candidate/split/entry-time events; and 294 rows in the focused Candidate A ablation table.

Entry-time order-book features cover spread, microprice, depth at multiple levels and price distances, order counts, depth changes, imbalance, signed trade flow and pressure ratio. The enrichment also joins open interest, account long/short ratios, top-trader account and position ratios, taker-volume context, mark/index premium and funding.

**Important sample-size correction:** 46,760 is not 46,760 independent market opportunities. The 1,269 distinct signal events are expanded into many stop/target/time-exit and entry-filter variants (about 36.8 ledger rows per event on average). Some candidate families also share entry timestamps. Treating every ledger row as an independent trade would overstate the evidence.

## 2. First outcome check: the candidate set is not robust yet

Across all ledger configurations, broad averages were:

| Segment | Rows (not independent trades) | Win rate | Mean net bps | Profit factor |
|---|---:|---:|---:|---:|
| Development, Oct 1–20 | 26,288 | 48.54% | +0.32 | 1.05 |
| Later, Oct 21–31 | 20,472 | 46.45% | -1.09 | 0.86 |

The later segment is weaker overall. It was also inspected in earlier experiments, so it is not an untouched out-of-sample test. These pooled figures mix candidates and parameter variants and are not a fair estimate of one deployable strategy.

By candidate family, broad ledger means change sign across the two segments:

| Candidate | Development mean bps | Later mean bps |
|---|---:|---:|
| A — downtrend / mid-vol / long momentum-Q1 | +1.86 | -0.25 |
| B — range / mid-vol / short momentum-Q4 | +0.12 | -1.57 |
| C — downtrend / mid-vol / short momentum-Q5 | -0.77 | +0.16 |
| D — range / mid-vol / short momentum-Q4 | +0.37 | -1.64 |

These are grid-expanded ledger summaries, not independent-event performance estimates. The sign changes reinforce that an in-sample configuration cannot be promoted from this month alone.

## 3. Focused Candidate A: fixed-time exit ablation

The most directly interpretable first comparison is Candidate A with no extra 1-minute entry filter, using a fixed 30- or 60-minute exit. The reported net return subtracts the configured extra 2 bps round-trip cost from the replay's gross-after-spread result.

| Segment | Hold | Trades | Win rate | Mean net bps | Median net bps | Profit factor |
|---|---:|---:|---:|---:|---:|---:|
| Development | 30m | 33 | 69.7% | +8.27 | +7.47 | 2.95 |
| Later, previously inspected | 30m | 35 | 57.1% | +3.07 | +6.92 | 1.33 |
| Development | 60m | 26 | 65.4% | +9.91 | +11.22 | 2.75 |
| Later, previously inspected | 60m | 26 | 50.0% | +9.96 | -1.14 | 1.75 |

This is a candidate worth investigating further, not a validated edge. Samples are small, entry events can overlap in time, the later segment is not pristine, and the replay does not yet establish realistic queue position, partial fills, latency or stop-market slippage.

### Completed 5-minute return/flow filters (previously mislabeled as 1-minute filters)

The previous m1_path_agrees label actually meant that the completed 5-minute bar's return (reconstructed from its five 1-minute candles) agreed with the candidate direction. Likewise, m1_flow_agrees meant aggregate flow across that completed 5-minute bar. These are available at the 5-minute decision point, but they are not tests of the final 1-minute trigger. The results below therefore describe completed-5-minute confirmation, not independent 1-minute timing:

| Segment | Hold | Trades | Win rate | Mean net bps | Median net bps | Profit factor |
|---|---:|---:|---:|---:|---:|---:|
| Development | 30m | 24 | 66.7% | +13.13 | +11.39 | 5.05 |
| Later, previously inspected | 30m | 25 | 64.0% | +6.42 | +7.49 | 1.91 |
| Development | 60m | 20 | 65.0% | +14.07 | +10.28 | 3.43 |
| Later, previously inspected | 60m | 20 | 65.0% | +18.43 | +12.91 | 3.17 |

Completed-5-minute return agreement is a research lead because it is directionally positive in both segments in this limited sample. It is not yet evidence that the filter generalises: trade counts are only 20–25 per cell, filters overlap with the unfiltered set, and the later segment has already been examined. It must be retested on a new chronological period before promotion. A corrected replay is now being run with separate final-1-minute return, final-1-minute flow, and 1-minute path-consistency filters.

## 4. What the added market context says so far

The focused Candidate A correlation export contains 294 selected rows, combining 30- and 60-minute time exits and overlapping entry-filter variants. The larger correlations included:

- 12-hour hourly OI percentage change: Spearman +0.253.
- Top-trader long/short position ratio: Spearman -0.208.
- One-day OI USD percentage change: Spearman -0.221.
- Seven-day daily OI USD percentage change: Spearman -0.220.
- Four-hour hourly OI percentage change: Spearman +0.143.
- One-hour account long/short ratio: Spearman +0.177.

These are exploratory associations, not established rules. The sample mixes horizons and overlapping filters; hourly OI and positioning are available only from around October 13, reducing coverage to roughly 221–232 rows for several fields. The daily series is lagged by at least 24 hours and should be treated as slow context, not a 5-minute trigger.

The signs are not a simple “rising OI is bullish” story. OI must be interpreted jointly with price direction, taker flow, position ratios and the location of liquidity. The next test should classify price/OI states and measure outcomes separately for longs and shorts rather than applying one global correlation.

Order-book snapshots and pressure metrics have not yet demonstrated a stable, strong standalone relationship with Candidate A outcomes in this small sample. A single entry snapshot is not enough to establish absorption or replenishment; those behaviours require a time sequence around aggressive executions and subsequent liquidity recovery.

## 5. Replay-mechanics audit

The source replay code confirms that the 5-minute decision is made after a completed 5-minute bar: the entry timestamp is the next exact second at bar_start + 300, and the 15-minute/1-hour context is attached only after those higher-timeframe candles are complete. This is the intended no-lookahead structure for those features.

The previous entry-filter names were misleading. The old path filter used the return reconstructed from all five 1-minute candles inside the completed 5-minute bar; the old flow filter used aggregate flow across those same five minutes. The corrected replay now separates:
- completed 5-minute return agreement;
- completed 5-minute aggregate flow agreement;
- final 1-minute return agreement;
- final 1-minute flow agreement;
- path consistency across the five completed 1-minute candles (at least 60% or 80% in the completed 5-minute direction).

The replay approximates a marketable fill by crossing half the observed spread at entry and exit. It does not include exchange fee tier, actual queue position, partial fills, latency, or market impact. Stop/target triggers use one-second midpoint observations. The current code exits at the first sampled second that satisfies a trigger; it cannot determine the exact intra-second order of stop and target touches. This needs to remain an explicit limitation until a trade-tick/event-level execution replay is built.

**Additional same-second context warning:** the first EXP-0007 enrichment joined entry-context book and trade-flow features using the one-second bucket labelled with the entry second. Q3 buckets retain the latest book snapshot in that second and aggregate all trades in that second. Some of that flow may occur after the 5-minute decision. Therefore the first-pass book/flow entry correlations and winner/loser comparisons are provisional and must not be used to formulate filters. A corrected enrichment script now uses the fully completed prior second (entry_sec - 1) for explanatory book and flow features, while keeping the next-second spread-crossing fill approximation separate. Hourly/daily OI and positioning joins already use conservative 1-hour/24-hour availability lags and are not affected by this specific issue.

**Source and duplicate-row correction:** the first prior-second enrichment workflow (49493218189) used the older Q3 artifact from run 49125652559, which exposed only 5-level depth fields rather than the expanded 1–50-level set. Its Q3 join also contained eight duplicated second buckets at candidate entry times; the enrichment merge consequently expanded 1,272 signal events to 1,280 rows and added 486 duplicate trade-ledger rows. Do not use that run's ledger or book correlations as final evidence. The new v3 enrichment workflow (49494053460) uses the completed expanded 1–50-level artifact from run 49487211487, excludes any duplicated second buckets from the book-context join rather than selecting an arbitrary snapshot, and enforces a many-to-one merge so signal/trade row counts cannot inflate. Its results are pending.

## 6. Funding and cost treatment

The funding archive was parsed successfully: 93 records with funding_rate and funding_time, spanning 2026-09-30 16:00 UTC through 2026-10-31 08:00 UTC. The current cashflow estimate sums funding records strictly after entry and at or before exit, with positive funding paid by longs and received by shorts.

For the focused Candidate A ablation, estimated funding changed mean results only modestly in the current export (generally around a few hundredths to a few tenths of a basis point). Do not treat this as final funding validation until settlement timestamp semantics and exact position notional/contract conversion are checked. The additional 2 bps cost is a stress assumption, not a complete execution model.

## 7. Data coverage and limitations

- Hourly OI: 441 observations, October 13 15:00 through October 31 23:00 UTC.
- Hourly account and top-trader ratios: 440 observations each, beginning October 13 16:00 UTC.
- Daily OI and daily positioning series: 31 observations, but only usable as lagged context.
- Mark and index 1-minute series: 44,640 observations each.
- Funding: 93 observations in the parsed archive.
- The source October window has incomplete trade coverage in the final eight hours of October 31.
- The current context enrichment uses available 1–50-level book features. Separate 400/5000-level archives have not yet been integrated into this first pass.
- Order-book depth is displayed liquidity, not a guarantee that an order can execute there.
- No dedicated historical liquidation feed is available in this dataset inventory. Liquidation-like conditions must remain explicitly labelled proxies.
- No untouched out-of-sample period exists in the October sample.

## 8. Institutional-footprint question: what can and cannot be inferred

Public aggregate trade and order-book data cannot identify a specific institution, its account, or its actual entry price. We should not claim that a large trade belongs to an institution or that institutions usually win or lose.

What can be investigated is institutional-style activity proxies:

1. Large aggressive executions relative to recent volume.
2. Price progress (or lack of progress) after those executions.
3. Opposing-side liquidity consumed and whether it replenishes.
4. Changes in spread, depth, order counts and microprice around the event.
5. OI and positioning changes that accompany the move.
6. Whether the subsequent move reaches a favourable excursion before adverse excursion, after realistic costs.

The next analysis should build event windows around large aggressive-flow bursts and test absorption, replenishment, liquidity withdrawal and failed breakouts. It should compare subsequent MFE, MAE, time-to-MFE, time-to-MAE and executable outcomes for both directions. These are footprints, not proof of trader identity.

## 9. Next experiments — in order

1. **Audit replay mechanics:** verify entry timestamp availability, stop/target ordering when both are touched within one bar, spread treatment, fee assumptions, contract-to-notional conversion and funding settlement treatment.
2. **De-duplicate the statistical unit:** use one row per candidate signal for each explicitly chosen exit rule. Cluster or block-bootstrap by day and avoid treating parameter variants as independent observations.
3. **Build a proper OI/positioning state table:** price up/down × OI up/down, then split by long/short candidate and top-trader account versus position-ratio divergence. Respect hourly/daily availability lags.
4. **Build event-based liquidity footprints:** large taker flow, opposing depth, subsequent replenishment/withdrawal, microprice and price response at 1s/5s/30s/1m/5m.
5. **Run conditional outcome tests:** compare winners and losers by entry location, liquidity state, OI state, positioning divergence, funding and mark/index premium. Report sample counts and distributions, not just averages.
6. **Test execution and risk:** use realistic taker/maker fees, spread, latency, slippage, stop gaps, position size and maintenance-margin/liquidation constraints. Leverage must follow stop distance and account-risk limits, not subjective confidence.
7. **Validate on new data:** freeze rules before testing a future untouched period. Do not tune repeatedly against October 21–31.

## Current decision

**Do not promote Candidate A or any other candidate to a live strategy yet.** Candidate A with completed-5-minute return agreement is the clearest small-sample lead in this export, while broad grid results show instability. It is not yet a 1-minute trigger result. The corrected replay is complete. The expanded, de-duplicated prior-second context enrichment (run 49494053460) is the remaining step before interpreting 1–50-level liquidity alongside OI and positioning; event-based large-flow footprints and fresh-date validation follow.
