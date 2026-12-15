# EXP-0022 — Corrected 5,000-Level Depth-Aware Execution Audit

**Workflow:** [49541182791](https://github.com/teddyjeremy/btc-okx-market/actions/runs/49541182791)  
**Artifact:** `exp0022-full-depth-indicator-audit-49541182791`  
**Source replay:** EXP-0021, workflow run `49536334613`  
**Status:** execution-cost audit completed; no strategy promoted.

## 1. Why this audit was necessary

EXP-0021 compared the frozen OBV+ATR-filtered short candidate with a simpler 4-hour-up-only comparator. Its replay used next-available execution and a spread/cost stress, but did not yet reconstruct the full 5,000-level book at every entry and exit. EXP-0022 repeats those frozen trades using the historical 5,000-level order book and estimates the cost of sweeping the bid at short entry and the ask at cover.

The first EXP-0022 attempt had a cross-day event-ID matching defect: event IDs restarted on each UTC date but were treated as globally unique. The corrected run keys events by date and within-day event ID. **Only corrected run 49541182791 is used here.**

## 2. Reconstruction and data-quality audit

The corrected run reconstructed order-book state on all 31 October dates:

| Check | Result |
|---|---:|
| Dates reconstructed | 31 |
| Snapshot/update records replayed | 2,678,400 |
| Full snapshots | 2,976 |
| Incremental updates | 2,675,424 |
| Event states requested | 998 |
| Event states written | 998 |
| Out-of-order timestamps | 0 |
| Median entry book age | 0.994 seconds |
| Median exit book age | 0.994 seconds |
| Requested quantity sizes | 1, 5, 10, 25, 50, 100, 250, 500, 1,000 native units |

All requested event states were reconstructed. Every matched event had 5,000 bid levels at entry and 5,000 ask levels at exit. No entry or exit book in the trade ledger was older than one second.

The 998 requested event states correspond to the frozen configuration/horizon/split combinations, not 998 independent market opportunities. The trade ledger contains 499 distinct frozen trade identities across the two configurations, two horizons, and two time segments.

## 3. Execution calculation

For a short trade, the entry sells into historical bids and the exit buys back from historical asks. The model calculates a volume-weighted sweep price through the displayed book for each requested native-unit size. Midpoint-to-sweep impact at entry and exit is deducted once:

`net return = midpoint short return - entry bid sweep impact - exit ask sweep impact - 2 bps round-trip stress - extra fees`

The reported fee sensitivity is 0, 1, or 2 bps **per side** (0, 2, or 4 bps round trip). The built-in 2 bps round-trip stress is present in all reported net results. The audit does not subtract the old spread a second time.

## 4. Main results at 1,000 native units

The table below shows results with the built-in 2 bps round-trip stress **and an additional 2 bps per-side fee sensitivity**. This is the most conservative fee scenario calculated in this audit, not a claim about the user's actual exchange fee tier.

| Configuration | Horizon | Segment | Trades | Mean net bps | Median bps | Win rate | Profit factor | 10th percentile |
|---|---:|---|---:|---:|---:|---:|---:|---:|
| OBV+ATR candidate | 60m | Development Oct 1–20 | 57 | -0.30 | 0.56 | 52.6% | 0.97 | -33.44 |
| OBV+ATR candidate | 60m | Later Oct 21–31* | 28 | +0.63 | 0.35 | 50.0% | 1.11 | -16.54 |
| 4h-up-only comparator | 60m | Development Oct 1–20 | 141 | +0.17 | -0.72 | 49.6% | 1.01 | -37.58 |
| 4h-up-only comparator | 60m | Later Oct 21–31* | 75 | -1.19 | +1.56 | 52.0% | 0.91 | -38.69 |
| OBV+ATR candidate | 120m | Development Oct 1–20 | 42 | +2.98 | +2.83 | 54.8% | 1.20 | -55.51 |
| OBV+ATR candidate | 120m | Later Oct 21–31* | 24 | +3.07 | +5.07 | 58.3% | 1.33 | -28.73 |
| 4h-up-only comparator | 120m | Development Oct 1–20 | 83 | +2.59 | -1.06 | 49.4% | 1.16 | -53.41 |
| 4h-up-only comparator | 120m | Later Oct 21–31* | 49 | +2.24 | +5.94 | 55.1% | 1.12 | -60.84 |

*The later segment had already been inspected in prior experiments and is **not** a pristine out-of-sample holdout.

At 1,000 native units, the candidate's 60-minute average is effectively flat after the fee stress. Its 120-minute average remains mildly positive in both segments, but the 10th-percentile loss is large relative to the average. The comparator is not consistently worse: its development 60-minute result is slightly positive while its later 60-minute result is negative; at 120 minutes both segments are mildly positive.

The 120-minute average should not be mistaken for evidence that a two-hour fixed exit is the correct strategy. These are frozen-horizon diagnostics inherited from EXP-0021. The actual research objective is to develop exits triggered by structural invalidation, opposing-side response, liquidity changes, and the evolving reward opportunity.

## 5. How much does size change execution cost?

At 1,000 native units, mean combined entry-plus-exit sweep cost was approximately:

| Configuration | Horizon | Segment | Mean depth sweep cost |
|---|---:|---|---:|
| OBV+ATR candidate | 60m | Development | 0.568 bps |
| OBV+ATR candidate | 60m | Later | 0.362 bps |
| OBV+ATR candidate | 120m | Development | 0.584 bps |
| OBV+ATR candidate | 120m | Later | 0.492 bps |
| 4h-up-only comparator | 60m | Development | 0.558 bps |
| 4h-up-only comparator | 60m | Later | 0.441 bps |
| 4h-up-only comparator | 120m | Development | 0.581 bps |
| 4h-up-only comparator | 120m | Later | 0.390 bps |

For the candidate's 60-minute development trades, mean net return falls from +4.26 bps at one native unit (with the 2 bps round-trip stress but no additional fee) to +3.70 bps at 1,000 units. Under the extra 2 bps-per-side fee sensitivity, it falls to -0.30 bps. This illustrates that fee assumptions matter more here than the estimated static-book sweep cost for these tested sizes.

The sweep-cost distribution is not uniform. Across the ledger's 1,000-unit rows, the 99th-percentile combined sweep cost is about 1.46 bps, and the maximum is about 3.16 bps. Averages alone conceal the expensive tail.

## 6. What this does—and does not—establish

**Established by this audit**
- The corrected event-to-book matching covers every requested entry and exit state.
- The static 5,000-level book was deep enough to sweep all tested sizes from 1 to 1,000 native units for every frozen event in this ledger.
- At these tested sizes, average displayed-book sweep costs are modest, but tail costs rise.
- Fee sensitivity materially changes the already-small average returns.
- The OBV+ATR candidate does not show a compelling, robust advantage over the 4h-up-only comparator.

**Not established**
- Actual executable fills or queue priority.
- How the book would evolve during a market order, including replenishment, cancellation, hidden liquidity, or other participants reacting.
- Partial fills, latency, market impact beyond the static displayed book, or funding.
- The correct contract conversion for native book quantity. Do not interpret the size column as BTC or USD.
- A profitable strategy or a causal contribution from OBV/ATR.
- Out-of-sample robustness. The later October segment was previously inspected, and the sample sizes are small.

## 7. Decision

**Do not promote the OBV+ATR candidate.** This audit is an execution-cost check, not a new source of alpha. It reinforces the need to stop optimizing indicator filters and instead reconstruct independent market-behaviour events across the full market: failed breakouts, sweep-and-reclaims, absorption, effort-without-result, liquidity withdrawal/replenishment, and price/positioning divergence.

For the next stage, entries must be tied to a specific event and reference level. Stops should be placed at structural or behavioural invalidation; profit-taking should respond to opposing liquidity, loss of directional progress, failed continuation, and changing market structure. Fixed time horizons remain comparison diagnostics, not the final exit logic.

## 8. Limitations and reproducibility

- Source is the October 2026 OKX BTC-USDT-SWAP 5,000-level historical order-book archive and the frozen EXP-0021 trade ledger.
- The 5,000-level state is reconstructed by replaying the daily snapshot and incremental update stream in archive order.
- Static book sweeps do not simulate an order interacting with a changing market.
- Fees are sensitivities, not verified account-specific fees. Funding is excluded.
- All quantity fields remain in native exchange units pending verified contract-size conversion.
- Reproduction: workflow [49541182791](https://github.com/teddyjeremy/btc-okx-market/actions/runs/49541182791), artifact `exp0022-full-depth-indicator-audit-49541182791`.
