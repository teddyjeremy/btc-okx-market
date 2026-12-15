# EXP-0013 — Day-cluster robustness checks for EXP-0012 feature leads

## Why this follow-up was run

EXP-0012 ranked 110 numeric entry-time fields across four frozen candidate families. That scan is exploratory and produces many correlated comparisons. This follow-up takes a small, preselected set of feature leads from those rankings and asks a stricter question: does the difference between the highest and lowest feature quartiles survive resampling whole UTC days rather than treating every trade as independent?

Source: compact EXP-0007 enriched ledger from workflow [49491353935](https://github.com/teddyjeremy/btc-okx-market/actions/runs/49491353935), artifact `16855138133`.

The sample is frozen to:
- `entry_filter = none`
- `exit_model = stop_target`
- `max_hold_minutes = 60`
- net outcome column: `net_after_spread_cost_and_funding_estimate`

The sample contains 6,129 rows: A long 421 development / 488 later; B short 1,340 / 897; C short 485 / 440; D short 1,200 / 858. The development group is Oct 1–20 and later group Oct 21–31. The latter was already inspected in prior experiments and is not an untouched holdout.

## Method

For each candidate and split, the feature is divided into four within-split quantiles. The contrast is mean net outcome in Q4 minus mean net outcome in Q1. We then resample entire UTC calendar days with replacement 1,500 times, preserving all rows from each selected day, and calculate a 95% percentile interval for the contrast.

This helps account for same-day dependence. It does not correct for all 110-feature multiple testing, candidate overlap, overlapping holding periods, strategy selection, or regime changes. Quartile boundaries are recomputed separately by split, so the contrast compares relative low/high feature states within each period, not identical absolute thresholds.

## 1. Selected OI results: strong-looking signals fail to replicate consistently

| Candidate | Feature | Development Q4−Q1 | Development day-bootstrap 95% interval | Later Q4−Q1 | Later day-bootstrap 95% interval |
|---|---|---:|---:|---:|---:|
| A long | 24h hourly OI contract change | +18.31 bps | [+3.47, +29.82] | −3.74 bps | [−28.89, +17.27] |
| A long | 12h hourly OI contract change | +2.95 bps | [−14.94, +14.24] | +21.28 bps | [+11.45, +25.78] |
| B short | 4h hourly OI contract change | +6.27 bps | [+2.92, +10.59] | +0.09 bps | [−16.12, +6.11] |
| B short | Daily OI contract change | +6.70 bps | [+3.19, +10.26] | −1.41 bps | [−4.90, +2.41] |
| C short | 24h hourly OI contract change | −23.57 bps | [−35.25, −12.43] | +0.54 bps | [−27.27, +16.33] |
| D short | 1h hourly OI contract change | +1.13 bps | [−5.82, +9.95] | −10.20 bps | [−21.89, −2.61] |

The pattern is not a stable universal OI signal. A's 24-hour relationship is positive in development but disappears/reverses later; its 12-hour relationship is weak in development and positive later. B's OI relationships look positive in development but disappear in the later group. C's striking development result does not reproduce. D's one-hour OI relationship is negative in the later period but not in development.

**Interpretation:** open interest is worth keeping as a state variable, but the relevant horizon and sign depend on the candidate and market regime. We should test price/OI quadrants, OI acceleration and position-building/unwinding jointly rather than choose the best-looking OI lookback after the fact.

## 2. Opposing depth is the most consistent selected lead, but its meaning is not yet clear

| Candidate | Feature | Development Q4−Q1 | Development day-bootstrap 95% interval | Later Q4−Q1 | Later day-bootstrap 95% interval |
|---|---|---:|---:|---:|---:|
| D short | `opposing_depth_5` | +5.39 bps | [+1.28, +11.34] | +9.77 bps | [+0.45, +18.13] |

For Candidate D, the lowest opposing-depth quartile averaged −2.95 bps in development and −7.67 bps later. The highest quartile averaged +2.44 and +2.10 bps respectively. Thus the high-depth group was better in both chronological splits.

But we must be precise about the field's definition. The source code defines:

`opposing_depth_5 = ask_depth_5 when signed_flow > 0; otherwise bid_depth_5`

It is the five-level displayed depth opposite to the *instantaneous aggressor flow*, not necessarily depth opposite to the candidate's short position. For a negative-flow second it is bid depth; for a positive-flow second it is ask depth. It is a snapshot, not a measure of replenishment, and does not tell us whether those orders remain available.

This is a conditional research lead, not a ready short filter. Next we must split it by signed-flow direction, pressure ratio, spread, volatility and whether price is making progress against the aggressor. We also need a minimum-volume guard and depth persistence checks.

## 3. Spread and price-level confounding

Spread Q4−Q1 was negative in both D splits: −7.07 bps in development (95% interval [−15.47, +2.05]) and −6.56 bps later ([-37.84, −0.21]). This is directionally consistent with wider spread being associated with worse net outcomes, but spread is also directly related to executable entry cost and can proxy for volatile/unstable conditions. It should be controlled as both a market-state variable and an execution cost, not treated as a predictive indicator by itself.

A separate warning from EXP-0012: raw `mid`, `microprice`, `mark_close` and `index_close` appeared among the strongest correlations in some short candidates. These are absolute price-level fields, not stationary technical indicators. Their association can reflect calendar-time price/regime changes and should not be interpreted as a signal. Future feature ranking must exclude raw absolute price levels and use returns, normalized basis, distance-to-level and relative changes instead.

## 4. What this means for participant behaviour

- **OI:** may indicate aggregate position expansion or contraction, but does not reveal whether new positions are long or short by itself. Pair it with price direction, taker flow and exchange positioning ratios.
- **Top-trader ratios:** remain cohort-level measures, not institution identities. Test divergence between account ratios and position-size ratios, with the feed's partial coverage and one-hour availability lag respected.
- **Displayed depth:** is available liquidity at the snapshot, not guaranteed support/resistance. It can be cancelled. Its meaning depends on which side is being hit, the amount of aggressive flow, and the price response.
- **Aggressor flow:** needs a response measure. A large sell burst with little downward progress is a possible absorption candidate; a large sell burst with rapid downward progress is pressure transmission. EXP-0011's one-second residual data cannot yet distinguish exact order-level replenishment.

## 5. Decisions

1. Do not promote any OI lookback as a universal filter.
2. Carry Candidate D's opposing-depth relationship into a pre-registered interaction test, not directly into the live rule set.
3. Treat spread as an execution/risk control first; do not use high spread as an entry feature.
4. Exclude absolute price-level columns from future indicator rankings.
5. Build a full market-time panel so the next study can test events across all timestamps, including opportunities the current four candidate definitions never selected.
6. Preserve separate long/short analysis, 5m setup / 1m timing / completed 15m-1h-4h context, and 1–180m path-aware exits.

## Reproducibility

Script added at `scripts/analyze_exp0013_day_cluster_bootstrap.py`. It accepts the compact enriched trade-ledger CSV and reproduces the selected day-cluster contrasts with a fixed seed. The current intervals are exploratory and must not be presented as confirmatory statistical proof.

**Current decision:** Candidate D's opposing-flow-side depth is the clearest repeatable lead in this limited candidate sample. It still needs mechanism testing and independent future-period validation. No strategy rule is promoted.
