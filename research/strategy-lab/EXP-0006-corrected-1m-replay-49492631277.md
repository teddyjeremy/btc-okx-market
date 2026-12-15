# Corrected 1-minute confirmation and trade replay — run 49492631277

**Instrument:** OKX BTC-USDT-SWAP  
**Replay run:** https://github.com/teddyjeremy/btc-okx-market/actions/runs/49492631277  
**Artifact:** btc-5m-candidate-replay-49492631277 (2.29 MB)  
**Status:** Exploratory candidate results; no strategy promotion.

## 1. Why this replay was corrected

The previous EXP-0006 filter labels were misleading. The old filter called “1m path agreement” used the return reconstructed from all five 1-minute candles inside the completed 5-minute bar. The old “1m flow agreement” used aggregate flow across those five minutes. Those values were available at the 5-minute decision point, but they did not test whether the final 1-minute candle or final 1-minute flow added information.

The corrected replay now separates seven entry variants:

1. No additional confirmation.
2. Completed 5-minute aggregate flow agrees with the candidate direction.
3. Completed 5-minute return agrees with the candidate direction.
4. Final 1-minute flow agrees with the candidate direction.
5. Final 1-minute return agrees with the candidate direction.
6. Completed 5-minute return agrees and at least 60% of its 1-minute candles agree with that 5-minute direction.
7. Completed 5-minute return agrees and at least 80% of its 1-minute candles agree with that 5-minute direction.

This is the proper comparison for deciding whether 1-minute information contributes something beyond the 5-minute setup.

## 2. Replay timing and what the features mean

The setup is calculated only after the 5-minute candle is complete. The decision timestamp is the next 5-minute boundary. The replay uses the latest observed book snapshot in the following one-second bucket as its entry reference, so the fill is a delayed approximation of up to about one second after the decision—not a guaranteed first-tick fill.

The 1-minute path and final-minute features are computed only from fully closed minutes inside the completed 5-minute candle. The 15-minute and 1-hour regime features are aligned using the latest fully completed higher-timeframe candle available at the decision time.

The stop-distance field called atr_bps in the original replay code is **not a standard ATR**. It is the mean high-low range of the previous six completed 5-minute candles, expressed in basis points. Stop multiples below are multiples of that six-bar mean 5-minute range.

The replay crosses half the observed spread on entry and exit. The tables below use an additional 2 bps round-trip cost stress on top of that spread-crossing result. It still does not include account-specific exchange fees, queue position, partial fills, variable latency, market impact or funding cashflows. Stop/target triggers are based on one-second midpoint observations, so exact intra-second sequencing remains unresolved.

## 3. Candidate A: fixed 60-minute exits

Candidate A is the long setup: completed 1-hour downtrend, middle 1-hour volatility regime, and 5-minute six-bar momentum in the development-period bottom quintile. It generated 102 development and 124 later-segment signal events before entry filtering.

All figures below are net of spread crossing plus the extra 2 bps round-trip stress.

| Entry condition | Segment | Trades | Win rate | Mean bps | Median bps | Profit factor | Day-cluster 95% interval for mean |
|---|---|---:|---:|---:|---:|---:|---:|
| None | Development | 26 | 65.4% | +9.91 | +11.22 | 2.75 | +4.11 to +19.84 |
| None | Later, previously inspected | 26 | 50.0% | +9.96 | -1.14 | 1.75 | -9.75 to +36.02 |
| Completed 5m return agrees | Development | 20 | 65.0% | +14.07 | +10.28 | 3.43 | +4.43 to +26.44 |
| Completed 5m return agrees | Later, previously inspected | 20 | 65.0% | +18.43 | +12.91 | 3.17 | +1.05 to +43.79 |
| Final 1m return agrees | Development | 18 | 72.2% | +14.99 | +15.53 | 3.88 | +3.10 to +28.13 |
| Final 1m return agrees | Later, previously inspected | 22 | 59.1% | +17.39 | +8.83 | 2.79 | -10.25 to +49.46 |
| Final 1m flow agrees | Development | 19 | 63.2% | +8.86 | +17.07 | 2.08 | +0.96 to +15.45 |
| Final 1m flow agrees | Later, previously inspected | 22 | 63.6% | +16.27 | +7.91 | 2.47 | -5.89 to +41.61 |

### Interpretation

- Completed-5m return agreement is the strongest repeatable-looking confirmation in this small sample. It improves mean return and profit factor over the unfiltered baseline in both segments.
- Final-1m return agreement is promising, particularly on the 60-minute exit, but its later-segment uncertainty interval is very wide and includes zero.
- Final-1m flow agreement does not consistently improve mean return or profit factor. It should not be retained merely because flow confirmation sounds useful.
- The 80% path-consistency filter has only 7–8 trades in some cells. Those results are too fragile to interpret.
- The filters select overlapping subsets of the same signals. These comparisons are not independent experiments, and filtering changes which later signals can be taken under the one-position-at-a-time rule.

## 4. Candidate A: stop/target replay

A particularly useful configuration to investigate further is a stop at 1.5 times the six-bar mean 5-minute candle range, a target at 2R, and a 60-minute maximum holding period.

| Entry condition | Segment | Trades | Win rate | Mean bps | Median bps | Profit factor | Max trade-return drawdown bps | Day-cluster 95% interval |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| None | Development | 33 | 51.5% | +2.84 | +6.08 | 1.21 | 114.3 | -1.55 to +9.34 |
| None | Later, previously inspected | 39 | 51.3% | +4.90 | +0.31 | 1.42 | 173.5 | -1.68 to +12.88 |
| Completed 5m return agrees | Development | 23 | 65.2% | +10.75 | +7.60 | 2.06 | 115.1 | -0.75 to +27.67 |
| Completed 5m return agrees | Later, previously inspected | 23 | 56.5% | +9.96 | +8.01 | 2.03 | 89.9 | +1.44 to +21.42 |
| Final 1m return agrees | Development | 23 | 56.5% | +9.17 | +6.08 | 1.78 | 86.6 | -2.72 to +23.35 |
| Final 1m return agrees | Later, previously inspected | 28 | 57.1% | +9.33 | +10.23 | 1.97 | 121.1 | -1.19 to +25.67 |
| Final 1m flow agrees | Development | 27 | 48.1% | +1.62 | -11.65 | 1.11 | 133.3 | -4.34 to +8.42 |
| Final 1m flow agrees | Later, previously inspected | 29 | 51.7% | +1.30 | +1.99 | 1.10 | 166.8 | -6.41 to +13.05 |

This is a research lead, not a validated setup. The completed-5m-return filter has the strongest balance of positive mean, median and profit factor in these two inspected segments. However, the development confidence interval still crosses zero, and the later segment was already inspected during earlier experiments.

The final-1m return filter also remains worth testing. It does not beat the completed-5m-return filter in this configuration. The final-1m flow filter is weak and should not be promoted as an entry requirement.

## 5. Holding-period and excursion evidence

For Candidate A, the midpoint path metrics show the following average favourable and adverse excursions:

| Maximum horizon | Segment | Mean MFE bps | Mean MAE bps | Mean directional close bps |
|---|---|---:|---:|---:|
| 5m | Development | +9.96 | -8.06 | +2.56 |
| 5m | Later | +9.47 | -9.48 | +0.54 |
| 15m | Development | +18.60 | -13.67 | +6.49 |
| 15m | Later | +16.59 | -15.86 | +2.69 |
| 30m | Development | +27.32 | -17.63 | +12.02 |
| 30m | Later | +23.45 | -20.51 | +4.81 |
| 60m | Development | +36.45 | -23.17 | +12.73 |
| 60m | Later | +34.03 | -27.18 | +7.87 |
| 180m | Development | +53.45 | -47.41 | -5.66 |
| 180m | Later | +52.05 | -39.00 | +14.76 |

MFE is the best favourable midpoint excursion reached during the horizon; MAE is the worst adverse midpoint excursion. These are path diagnostics, not guaranteed executable profit. The 180-minute horizon shows why holding longer is not automatically better: the path can experience a large adverse excursion, and the development-period mean close was negative despite a large average MFE.

The next exit experiment should investigate whether partial profit-taking or a trailing exit captures a useful share of the 30–60-minute favourable excursion without allowing the adverse excursion to become too large. This must be tested on event-level paths and with realistic execution costs, not inferred from the average MFE alone.

## 6. Other candidate families

The short-side candidate families did not show stable results under the same 60-minute stop/target baseline (1.5 × six-bar mean range, 2R target, 2 bps extra cost):

| Candidate | Development mean bps | Later mean bps | Later profit factor |
|---|---:|---:|---:|
| B — range / middle volatility / short momentum-Q4 | -1.81 | -0.60 | 0.94 |
| C — downtrend / middle volatility / short momentum-Q5 | +4.64 | -2.90 | 0.81 |
| D — range / middle volatility / short momentum-Q4 | +0.59 | -2.78 | 0.76 |

Candidate C's development result reverses later. B and D are negative or weak in both periods. No short candidate should be promoted from this replay.

## 7. Current decision

**Candidate A remains the only candidate worth carrying forward from this replay, but it is not a live strategy.**

The leading research configuration is:

- 1-hour downtrend and middle-volatility regime;
- 5-minute six-bar momentum in the development-frozen bottom quintile;
- completed 5-minute return agrees with the long direction;
- 60-minute maximum holding period;
- initial stop at 1.5 times the six-bar mean 5-minute candle range;
- target at 2R.

The final 1-minute return may add information, but the present sample does not show that it is superior to completed-5-minute return confirmation. Final-1-minute flow alone does not appear useful as a filter.

This configuration has only 20–23 trades per segment after filtering. October 21–31 is not an untouched holdout. The experiment also tested many filters, stop/target combinations and holding periods, creating multiple-testing risk. The day-cluster intervals remain wide.

The next required steps are to enrich this corrected replay with prior-second liquidity and flow context, test OI/positioning interactions without lookahead, improve stop/target execution sequencing, and validate frozen rules on genuinely new dates. Do not increase leverage or move to live execution based on these October results.
