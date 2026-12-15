# EXP-0011 Full matched taker-flow and 5,000-level book-footprint study

- Workflow: [49508325814](https://github.com/teddyjeremy/btc-okx-market/actions/runs/49508325814)
- Artifact: `exp0011-absorption-footprints-49508325814`
- Instrument: OKX BTC-USDT-SWAP
- Study: 40 frozen Candidate A entries across 21 selected dates, with 300 seconds before and after each entry.

## Executive finding

The full extraction works and provides a useful event-level view of public taker flow and displayed liquidity. It does **not** establish a stable absorption or replenishment entry signal. Winner/loser differences change across the chronological development and later-inspected samples, and the event set contains only long-side Candidate A trades. No rule should be promoted from this study.

## Data coverage and matching

- 72,065,031 trade rows scanned from the October archive.
- 1,165,454 trade rows fell inside the 40 event windows.
- 386,682 aggregated event/second/price/side/source trade keys.
- Normal source (source 0) event-window taker volume: 3,275,544.06 contracts.
- RPI source (source 1) event-window volume: 70,338.90 contracts; kept separate from the standard visible-book matching.
- Matched visible-book trade quantity: 2,247,691.88 contracts, equal to 68.62% of normal-source trade quantity in these windows.
- 10,581,815 matched book-change rows were exported.
- Each selected date has 86,400 reconstructed one-second book records, comprising 96 snapshots and 86,304 updates, with no out-of-order timestamps reported.

The 68.62% figure is a same-price/second join-coverage measure. It does not mean 68.62% of executions have been reconstructed with exact queue priority or sub-second sequence. The unmatched remainder must not be treated as zero activity or as confirmed hidden liquidity.

## Frozen candidate outcomes (context, not proof of footprint edge)

The 40 entries split into 20 development events (Oct 1-20) and 20 later events (Oct 21-31, already inspected). In each split, 13 of 20 events had positive frozen net outcome (65%).

| Split | n | Positive outcomes | Mean net outcome (bps) | Median (bps) |
|---|---:|---:|---:|---:|
| Development Oct 1-20 | 20 | 13/20 | +13.99 | +10.28 |
| Later Oct 21-31, previously inspected | 20 | 13/20 | +18.26 | +12.67 |

These are outcomes of the already-selected frozen Candidate A trade set, not a result caused by EXP-0011 footprint measurements. They are not a new independent out-of-sample validation.

## Winner/loser comparisons

All entries are long-side Candidate A. Winners are events with positive frozen net outcome; losers are negative. Each split has only 13 winners and 7 losers.

### Normal taker-flow imbalance

Median normal-flow imbalance within 5 bps of the midpoint:

| Window before entry | Development winners | Development losers | Later winners | Later losers |
|---|---:|---:|---:|---:|
| 10 seconds | 0.469 | 0.011 | 0.381 | 0.646 |
| 60 seconds | 0.063 | 0.232 | 0.205 | 0.350 |
| 300 seconds | 0.136 | 0.202 | 0.182 | 0.081 |

The 10-second winner/loser relationship reverses between the two samples. The 60-second values lean toward lower imbalance among winners in both splits, but the 300-second values do not. With 20 events per split, this is not enough evidence for a threshold or robust directional rule.

### Displayed additions and withdrawals

The touched-level net-add and net-withdrawal proxies also fail to show a stable winner signature. For example, in the 10-second pre-entry window, development winners had lower median bid- and ask-side touched net additions than losers. In the later-inspected sample, winners had slightly lower bid-side additions but substantially higher ask-side additions. This is not a consistent “support is replenishing” or “resistance is being replenished” pattern.

Raw addition/trade ratios can become very large when matched trade volume is small. Such ratios are denominator-sensitive and should not be treated as strong replenishment without minimum-volume filters, persistence, and a price-response test.

## What the measurements mean

For each displayed price level and second, the study compares displayed quantity change with matched normal taker quantity. The residual is:

`net_nontrade_change_qty = displayed_book_delta_qty + matched_normal_taker_qty`

Positive values are net displayed additions beyond the matched executions; negative values are net withdrawals beyond them. This is a residual proxy, not an exact count of cancellations, new orders, hidden liquidity, or replenishment by a particular participant. RPI trades are excluded from standard displayed-book matching.

The reconstruction is based on one-second updates and periodic full snapshots. Sub-second ordering, individual order identity, queue position, and exact add/cancel/execution sequence are unavailable.

## Research conclusion and next test

1. Do not promote raw flow imbalance, touched additions, withdrawals, or add/trade ratios as standalone filters.
2. The next useful test is conditional: compare price progress per unit of aggressive flow, separately for buy and sell pressure, while conditioning on opposing depth, spread, volatility, and whether the level is repeatedly tested.
3. Define absorption as an observable sequence: aggressive volume arrives at a price area, price progress remains unusually small, opposing displayed liquidity persists or is replenished, and subsequent price response is measured over 1-5-15 minutes.
4. Test failed-breakout/reclaim and continuation cases separately; do not pool them.
5. Expand the event universe beyond Candidate A and include short-side events before making a participant-behaviour claim.
6. Treat Oct 21-31 as previously inspected, not pristine holdout data. A future untouched period is required for confirmation.

**Status:** useful measurement pipeline; no confirmed absorption edge; no trading rule promoted.
