# EXP-0021 — Frozen indicator filters: non-overlapping short replay

- **Workflow:** [49536334613](https://github.com/teddyjeremy/btc-okx-market/actions/runs/49536334613) — completed successfully.
- **Artifact:** `exp0021-indicator-filter-replay-49536334613` (artifact ID `16877603646`).
- **Purpose:** test whether EXP-0020's two indicator leads improve the frozen short-side setup when converted from overlapping five-minute observations into one-position-at-a-time trades.
- **No promotion:** none of the tested filters is approved as a production rule.

## 1. Executive finding

The replay gives a more cautious answer than the EXP-0020 overlapping screen.

- **OBV by itself is not a dependable development-period improvement.** It was only slightly better than the candidate baseline at 60 minutes in development (+1.41 vs +1.02 bps), although it looked stronger in the later previously inspected segment (+8.16 vs +4.57 bps).
- **Low ATR by itself helped in development but did not carry the improvement into the later segment.** At 60 minutes it averaged +4.84 bps in development and +2.30 bps later, but its later median was -1.02 bps and it fell to +0.30 bps at 1 bp per-side fee sensitivity.
- **Combining OBV-high and ATR-low produced the most even 60–120-minute results among the filtered candidate variants**, but did not reliably beat the simpler 4h-up-only comparator. At 60 minutes it averaged +4.39/+4.98 bps across the two periods; at 120 minutes +7.63/+6.77 bps. The sample was only 57/28 trades at 60 minutes and 42/24 at 120 minutes.
- **The 180-minute combined filter looked strong in development but weaker than the original candidate in the later period.** It averaged +11.16 bps in development and +8.40 later, while the unfiltered middle-volatility candidate averaged -0.24 and +14.39 bps respectively. This is a classic warning against selecting a rule based on its best development result.
- **The simpler 4h-up-only comparator remains difficult to beat.** It produced more trades and generally competitive 60–180-minute results without the extra indicator conditions.

The right conclusion is not that OBV and ATR are useless. They may describe a useful market state. But this one-month replay has not shown a sufficiently stable incremental advantage to add them to the bot.

## 2. What was replayed

The signal thresholds were frozen; no threshold was optimized in this replay:

| Feature | Frozen rule |
|---|---:|
| 1h realized-volatility proxy from 12 completed 5m returns | 16.26924–36.96484 bps |
| 4h return proxy from 48 completed 5m returns | Greater than +32.08946 bps |
| 5m OBV z-score over 50 bars | Greater than 0.278657 |
| 5m ATR-7 | Less than 10.785648 bps |

The five configurations were:

1. Candidate baseline: middle 1h volatility + 4h-up.
2. Candidate + OBV-high.
3. Candidate + ATR-low.
4. Candidate + both OBV-high and ATR-low.
5. 4h-up-only comparator.

The workflow used the completed 5m signal close, entered short at the first observed one-second book snapshot strictly after that close, and covered at the observed ask at 30, 60, 90, 120 or 180 minutes. Each configuration held at most one position at a time; new signals were ignored while an earlier position remained open.

The trade ledger contains 3,091 executed trades across all configurations and horizons. Eligible signal counts, before non-overlap and execution constraints, were:

| Configuration | Eligible signals | Development | Later inspected |
|---|---:|---:|---:|
| Candidate baseline | 1,028 | 658 | 370 |
| Candidate + OBV | 871 | 572 | 299 |
| Candidate + ATR | 507 | 340 | 167 |
| Candidate + both | 441 | 308 | 133 |
| 4h-up-only comparator | 1,860 | 1,199 | 661 |

These are signal counts before the one-position-at-a-time replay; they are not trade counts. The replay's executed counts are shown in the results below.

## 3. Cost and execution assumptions

The short entry is estimated at the observed bid and the cover at the observed ask. This includes the observed top-of-book spread crossing once. An additional 2 bps round-trip stress is deducted from every trade. The report also shows extra fee sensitivities of 0, 1 and 2 bps per side.

Funding is excluded. The replay does not model queue position, partial fills, hidden liquidity, order-induced impact or dynamic book changes during a market order. The one-second feed provides sampled snapshots, not the exact intrasecond sequence. Top-10 depth is recorded as a diagnostic only; it is not a depth-walk VWAP.

The fee sensitivities are deliberately important: a small apparent edge can disappear after a realistic fee schedule is added. Actual fees depend on the account's maker/taker tier and execution behaviour.

## 4. Main results: 60-minute exit

All means below are net of the observed bid/ask crossing and the additional 2 bps round-trip stress, but before the extra fee sensitivity unless the fee column says otherwise.

| Configuration | Period | Trades | Mean | Median | Win rate | Profit factor |
|---|---|---:|---:|---:|---:|---:|
| Candidate baseline | Dev | 93 | +1.02 | -0.30 | 49.5% | 1.10 |
| Candidate baseline | Later | 58 | +4.57 | +4.76 | 56.9% | 1.57 |
| Candidate + OBV | Dev | 85 | +1.41 | +0.77 | 51.8% | 1.15 |
| Candidate + OBV | Later | 51 | +8.16 | +5.91 | 58.8% | 2.29 |
| Candidate + ATR | Dev | 62 | +4.84 | +4.59 | 58.1% | 1.63 |
| Candidate + ATR | Later | 33 | +2.30 | -1.02 | 45.5% | 1.42 |
| Candidate + both | Dev | 57 | +4.39 | +4.69 | 59.6% | 1.57 |
| Candidate + both | Later | 28 | +4.98 | +3.31 | 53.6% | 2.25 |
| 4h-up-only | Dev | 141 | +4.72 | +2.95 | 55.3% | 1.43 |
| 4h-up-only | Later | 75 | +3.06 | +5.31 | 56.0% | 1.27 |

### What this table tells us

The OBV filter's strongest improvement is in the later segment, not development. This makes it a candidate for further investigation, but not a robust conclusion. A filter discovered from the same month can appear to work in a previously inspected sub-period without being a stable property of the market.

The ATR filter is more interesting in development: it lifts the 60-minute mean from +1.02 to +4.84 bps and improves the median and win rate. But the later-period median is negative, and the later win rate is below 50%. It does not behave consistently enough to promote.

The combined filter has similar means in both periods, but it removes many trades. At 60 minutes, it produces 57 development trades and 28 later trades, versus 141 and 75 for the 4h-up-only comparator. Its mean is close to the comparator in development and higher later, but the small later sample makes that difference uncertain.

### Fee sensitivity at 60 minutes

| Configuration | Period | 0 extra fee | 1 bp/side | 2 bps/side |
|---|---|---:|---:|---:|
| Candidate baseline | Dev | +1.02 | -0.98 | -2.98 |
| Candidate baseline | Later | +4.57 | +2.57 | +0.57 |
| Candidate + OBV | Dev | +1.41 | -0.59 | -2.59 |
| Candidate + OBV | Later | +8.16 | +6.16 | +4.16 |
| Candidate + ATR | Dev | +4.84 | +2.84 | +0.84 |
| Candidate + ATR | Later | +2.30 | +0.30 | -1.70 |
| Candidate + both | Dev | +4.39 | +2.39 | +0.39 |
| Candidate + both | Later | +4.98 | +2.98 | +0.98 |
| 4h-up-only | Dev | +4.72 | +2.72 | +0.72 |
| 4h-up-only | Later | +3.06 | +1.06 | -0.94 |

The combined filter and the 4h-up-only comparator remain slightly positive at 2 bps per-side extra fee sensitivity in development, while the comparator turns slightly negative in the later segment. This is not enough to declare the combined filter superior: the difference is small, sample sizes are limited, and funding and depth-aware execution remain excluded.

## 5. Results at 120 and 180 minutes

| Configuration | Period | Trades at 120m | Mean at 120m | Trades at 180m | Mean at 180m |
|---|---|---:|---:|---:|---:|
| Candidate baseline | Dev | 60 | -1.30 | 51 | -0.24 |
| Candidate baseline | Later | 41 | +7.97 | 31 | +14.39 |
| Candidate + OBV | Dev | 58 | +0.78 | 49 | +0.29 |
| Candidate + OBV | Later | 38 | +11.12 | 30 | +10.09 |
| Candidate + ATR | Dev | 44 | +7.82 | 38 | +9.14 |
| Candidate + ATR | Later | 27 | +1.29 | 22 | +1.01 |
| Candidate + both | Dev | 42 | +7.63 | 36 | +11.16 |
| Candidate + both | Later | 24 | +6.77 | 21 | +8.40 |
| 4h-up-only | Dev | 83 | +7.08 | 70 | +8.00 |
| 4h-up-only | Later | 49 | +6.87 | 40 | +6.41 |

The 120-minute combined filter is close to the simpler 4h-up-only comparator in both periods. It does improve materially on the candidate baseline in development, but not in the later period.

At 180 minutes, the combined filter's development result is the strongest in this table. It also remains positive in the later segment. However, the original candidate baseline is much stronger in the later segment (+14.39 bps), so the indicator conditions actually remove some of the later-period opportunity. The 180-minute combined sample is only 36 development trades and 21 later trades.

The ATR-only filter has a particularly clear regime dependence: it is strong in development at 120–180 minutes and weak in the later segment. That is not a stable filter.

At 2 bps per-side extra fee sensitivity, the combined 180-minute mean remains +7.16 bps in development and +4.40 bps later. The 4h-up-only comparator remains +4.00 and +2.41 bps. These are encouraging numbers for a research candidate, but they do not remove the small-sample and regime-dependence concerns.

## 6. Day-block uncertainty: does the combined filter beat the baselines?

I performed a paired UTC-day block bootstrap using the exported daily performance file, with 20,000 resamples and fixed seed 42. Each sampled day carries that configuration's total net bps and trade count; the bootstrap mean is total bps divided by total trades. The difference is calculated between the two configurations on the same resampled dates. This preserves within-day clustering better than treating each trade as independent.

At 60 minutes, the combined filter's mean advantage over the candidate baseline was +3.36 bps per trade in development, but the 95% bootstrap interval was [-0.38, +7.78] bps. Against 4h-up-only, its development difference was -0.33 bps with interval [-6.82, +6.52]. In the later segment, its advantage over the candidate baseline was +0.40 bps with interval [-7.55, +8.23]; against 4h-up-only it was +1.92 bps with interval [-7.51, +11.44].

At 180 minutes, the combined filter exceeded the candidate baseline by +11.40 bps in development, with a day-block interval [+0.06, +25.06]. But in the later inspected segment it underperformed the candidate baseline by -5.99 bps, with interval [-25.02, +8.28]. Against 4h-up-only, the development difference was +3.17 bps with interval [-11.45, +17.73], and the later difference +1.99 bps with interval [-16.36, +17.39].

These intervals are wide. The 180-minute development result is a promising clue, not proof. The fact that the combined rule's relative advantage changes when compared with the original candidate versus the simpler comparator is another reason not to choose it yet.

## 7. Adverse excursion and path quality

At 60 minutes, the combined filter's median maximum adverse excursion (MAE) was 10.34 bps in development and 12.40 bps later. Its 90th-percentile MAE was 38.34 and 31.84 bps. This is better than the 4h-up-only comparator's median MAE (15.74 and 12.51 bps) and 90th-percentile MAE (53.13 and 51.99 bps) in these samples.

At 120 minutes, combined-filter median MAE was 15.41/14.59 bps and 90th-percentile MAE 55.16/43.53 bps. At 180 minutes it was 20.40/22.13 bps median and 65.17/55.59 bps at the 90th percentile. Longer holding periods expose the trade to much larger adverse movement, even when the final time-exit return is positive.

Path coverage was 100% by the exported one-second snapshot count for the median trade in every configuration/horizon/split. All 30–120-minute paths had maximum observed gap of one second. At 180 minutes, one development trade in each configuration had a two-second maximum gap; no later path had a gap above one second. This narrows the concern about missing sampled seconds but does not reveal intrasecond order flow or exact stop triggers.

The entry and exit spread medians were approximately 0.012 bps in the exported source. That is unusually small in practical execution terms and is one reason the separate 5,000-level depth-walk and actual fee/funding audits remain essential before treating these results as tradable.

## 8. What we learned about the indicators

### OBV

The original EXP-0020 conditional screen made high OBV look consistently useful for the short candidate. The non-overlapping replay weakens that conclusion. At 60 minutes, the development improvement is small, while the later segment is stronger. At 120 and 180 minutes, OBV alone is not materially better than the baseline in development. Its apparent value may depend on a particular market regime or holding horizon.

This result also warns against reading OBV as a direct measure of institutional buying or selling. It is a price-direction-weighted aggregate quantity proxy, not participant identity.

### ATR

Low 5m ATR appears to identify quieter immediate conditions within a broader middle-volatility 1h state. It improves development results at 60–180 minutes, but the later segment is substantially weaker. The feature may be describing a local pause before continuation in one part of the month, rather than a stable rule.

### Their interaction

The combined filter has more even 60–120-minute means across the two splits than either single filter. It also tends to reduce median adverse excursion in the 60-minute sample. But it reduces the number of trades and does not statistically beat the simpler 4h-up-only benchmark. The interaction is worth retaining as a hypothesis, not as a bot rule.

## 9. Decision

**No promotion.**

The replay has not shown that either indicator, alone or together, adds a robust, cost-resilient edge to the selected short strategy. The combined OBV + ATR condition is the most interesting follow-up candidate for 60–120-minute holding periods, while the 180-minute development result deserves attention but is contradicted by the stronger unfiltered candidate result later in October.

The simpler 4h-up-only comparator remains the more useful benchmark: it generates more trades, has competitive average results and avoids two extra indicator gates. It is still not validated; this dataset is too short and the later segment has already been inspected.

## 10. Next work

The next experiment should not search more OBV/ATR cutoffs. The thresholds are frozen, and this replay has answered the first practical question.

The highest-value next steps are:

1. **Full-depth execution audit of the combined OBV + ATR configuration** at 60 and 120 minutes, compared with the 4h-up-only benchmark. Use exact entry/exit timestamps and the 5,000-level book to calculate sweep VWAP across multiple native quantity sizes. Keep the contract units explicitly native until conversion metadata is verified.
2. **Trade-print volume profile reconstruction.** Build rolling and session profiles from individual trade prints, not candle approximations. Test POC, value-area high/low, high-volume nodes, low-volume nodes, acceptance, rejection and retests as event-conditioned features.
3. **Indicator redundancy analysis.** Group highly correlated indicators into independent concepts (trend, momentum, volatility, range location, volume/flow and reference levels) so we do not count MACD, EMA, Supertrend and Ichimoku as four independent discoveries.
4. **Genuinely new-date validation.** Collect a new period that has not been used in prior analysis. Freeze every rule before looking at it. October 21–31 is not a pristine holdout.

Do not move to live execution based on EXP-0021.

## 11. Reproducibility

Artifact `exp0021-indicator-filter-replay-49536334613` contains:

- `metadata.json` — frozen thresholds and execution assumptions.
- `signal_counts.csv` — eligible signal counts by configuration.
- `trade_ledger.csv` — each non-overlapping trade, entry/exit, return, MFE/MAE and path diagnostics.
- `replay_summary.csv` — per-configuration/horizon/split results and fee sensitivities.
- `daily_performance.csv` — daily aggregates used for day-block uncertainty analysis.
- `path_gap_audit.csv` — path continuity by configuration and horizon.

The full run is [49536334613](https://github.com/teddyjeremy/btc-okx-market/actions/runs/49536334613). The experiment is discovery/replay evidence only; it does not authorize a production strategy change.
