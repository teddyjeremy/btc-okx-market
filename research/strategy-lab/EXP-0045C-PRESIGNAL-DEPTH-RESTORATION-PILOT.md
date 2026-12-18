# EXP-0045C — pre-signal same-price depth-restoration pilot

**Status:** completed matched-sample diagnostic; exploratory; no strategy promotion.  
**Discovery:** October 2026 only.  
**Validation:** November remains frozen and unused.  
**Parent:** EXP-0045C matched-window L2/source-0 comparison.

## 1. Question

When displayed depth is reduced close to the market, does the same price level return to its pre-reduction quantity quickly? Does this behaviour differ before frozen high-rejection shorts and low-rejection longs versus their pre-signal matched controls?

The original trade-linked replenishment concept proved too strict for this feed pair: exact same-millisecond, same-price, same-side coincidences are very sparse. This pilot therefore measures **same-price depth restoration after any eligible displayed reduction**. It does not claim that the reduction was caused by a trade, that the restoring order belongs to the same participant, or that the behaviour is an iceberg.

## 2. Inputs and integrity

- Frozen matched-pair manifest: workflow 50124370194, artifact 17148796742.
- Targeted L2 windows: workflow 50125009312; artifacts 17156696596, 17157259324, 17153438347.
- One-pass source-0 trade matcher: workflow 50229381180, artifact 17195739638.
- 97 event/control pairs: 55 high-rejection shorts and 42 low-rejection longs, across 30 October dates.
- All 194 sample IDs are present in the L2 and trade-match outputs.
- Three shards contain the selected daily windows for 30 represented dates (Oct19 has no selected samples). Snapshot resets were excluded from live update rows by the validated extractor.
- Reproducible implementation: `scripts/analyze_exp0045c_presignal_replenishment.py`; regression tests: `tests/test_exp0045c_presignal_replenishment.py`. GitHub validation workflow [50235588403](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50235588403) completed successfully: Python 3.12 compilation passed for both analysis scripts and all 3 episode-logic tests passed.

## 3. Frozen measurement rules

1. Only the pre-signal interval **30 to 5 seconds before the 5m signal close** is used for reduction starts. The full 1s/5s follow-up therefore ends no later than the signal close; no post-signal update enters the measurement.
2. A reduction start must be a live same-side price-level update with `old_qty > new_qty`, `old_qty > 0`, and that price within **1 bp of contemporaneous midpoint** at the reduction.
3. The same sample, side and exact price level are followed for up to 5 seconds. All subsequent updates at that price are retained even if the market moves the price outside 1 bp. This is necessary to distinguish same-price restoration from simply filtering away updates after a price move.
4. One depletion episode begins at the first eligible reduction. Further reductions at that price are part of the same episode until either the quantity recovers or the 5s observation window expires. This avoids counting a series of reductions in one unresolved depletion cycle as independent episodes.
5. **Same-price restoration** means a later-millisecond update at the same side/price has `new_qty >= pre-reduction old_qty` within 1s or 5s.
6. **Near-touch restoration** additionally requires that the same price is still within 1 bp of midpoint at the restoration update.
7. Quantities remain native contract units. No BTC/notional conversion is assumed.
8. Exact trade coincidence is checked against source-0 trades on the same sample, millisecond, side and price. Same-millisecond cross-feed ordering is still ambiguous because there is no shared sequence number.

This is a displayed-depth restoration proxy, not an order identity or cancellation/replenishment rate.

## 4. Sample

The analysis identified **80,275** eligible depletion episodes across all 194 event/control samples:

| Cohort | Role | Episodes |
|---|---|---:|
| High-rejection short | Event | 23,154 |
| High-rejection short | Matched control | 20,704 |
| Low-rejection long | Event | 19,402 |
| Low-rejection long | Matched control | 17,015 |

Each matched event/control pair is compared separately by side. Inference averages paired differences within UTC date, then resamples dates; it does not treat every price-level episode as an independent observation.

## 5. Main results

**High-rejection shorts — bid-side support**

| Restoration measure | Event | Control | Paired difference | 95% date-cluster CI | BH q (16 tests) |
|---|---:|---:|---:|---:|---:|
| Same price restored within 1s | 11.83% | 14.03% | -2.62 pp | [-4.47, -1.00] pp | 0.0176 |
| Same price restored within 5s | 29.61% | 33.53% | -5.20 pp | [-8.38, -2.30] pp | 0.0120 |
| Still near-touch when restored, 1s | 10.89% | 13.03% | -2.76 pp | [-4.54, -1.20] pp | 0.0120 |
| Still near-touch when restored, 5s | 25.97% | 29.68% | -4.85 pp | [-7.94, -1.82] pp | 0.0208 |

The high-rejection short cohort has a consistent bid-side difference: after a near-touch bid reduction, the same price level is less likely to regain its pre-reduction quantity quickly than in matched controls. This holds even when restoration is counted regardless of whether the price has moved outside the near-touch band.

The ask side of the high-rejection short cohort does not show a comparable difference: same-price restoration is 12.42% vs 12.40% at 1s and 30.90% vs 28.85% at 5s; none of the ask-side tests survives correction.

**Low-rejection longs — ask-side resistance**

| Restoration measure | Event | Control | Paired difference | 95% date-cluster CI | BH q (16 tests) |
|---|---:|---:|---:|---:|---:|
| Same price restored within 1s | 11.23% | 13.52% | -1.98 pp | [-4.07, +0.31] pp | 0.1604 |
| Same price restored within 5s | 26.72% | 33.02% | -4.78 pp | [-8.68, -0.85] pp | 0.0705 |
| Still near-touch when restored, 1s | 9.80% | 12.09% | -2.32 pp | [-4.53, +0.20] pp | 0.1591 |
| Still near-touch when restored, 5s | 21.69% | 27.85% | -5.97 pp | [-10.07, -1.65] pp | 0.0432 |

For low-rejection longs, the ask-side near-touch restoration difference at 5s survives the 16-test BH correction. Same-price restoration regardless of distance is directionally similar but does not survive correction (q=0.0705). Therefore part of the long-side effect may be that the price moves away from the old offer level, rather than a complete failure of that level to refill.

The low-rejection long bid side does not show a robust difference.

## 6. Inference and multiplicity

- 55 high-rejection short pairs span 27 UTC dates; 42 low-rejection long pairs span 25 dates.
- Pair differences are averaged within date, giving each represented date equal weight.
- 20,000 date-cluster bootstrap draws provide percentile 95% intervals.
- 20,000 date-cluster sign-flip draws provide two-sided p-values.
- Benjamini–Hochberg correction is applied jointly to **16** comparisons: 2 event cohorts × 2 book sides × 2 restoration definitions × 2 horizons.
- High-rejection bid-side same-price and near-touch restoration results all survive q<0.05. The low-rejection ask-side near-touch 5s result survives; the same-price 5s result does not.
- This correction covers the 16 tests in this pilot only. It does not adjust for the wider family of prior EXP-0045C exploratory analyses. Treat all results as discovery evidence, not confirmatory proof.

Full results: `research/strategy-lab/data/EXP-0045C-PRESIGNAL-RESTORATION-TESTS.csv`; event/control rates: `research/strategy-lab/data/EXP-0045C-PRESIGNAL-RESTORATION-RATES.csv`.

## 7. Trade-linkage audit and interpretation

Only **5 of 80,275** depletion episodes (0.0062%) have an exact same-millisecond, same-price, same-side source-0 trade coincidence. That is too sparse to say these are trade-triggered replenishment episodes. Same-millisecond ordering remains ambiguous across feeds, and quantities at coincident keys are not necessarily one-to-one.

The defensible behavioural description is:

- Before high-rejection shorts, near-touch bid reductions are less likely to be followed by rapid same-price restoration than in matched controls.
- Before low-rejection longs, near-touch ask reductions are less likely to be restored while still near touch within 5 seconds.
- This is consistent with weaker displayed support on the short side and weaker nearby offer resistance on the long side, but it does not identify who placed or removed orders or why.

Do **not** call this market-maker withdrawal, stop hunting, cancellation, iceberg activity, or intentional liquidity removal. A reduction can be caused by cancellation, execution, repricing or feed-level aggregation. Same-price restoration can be from a different participant. The near-touch metric can also change because the market midpoint moves away from a level.

## 8. Decision and next experiment

**No strategy promotion.** This is the clearest side-specific liquidity-restoration footprint so far, especially the high-rejection short bid side, but it is not yet an edge or an executable signal. It is conditioned on the frozen rejection cohort and does not show that a trader could enter profitably after observing it.

Next:
1. Extend this exact pre-signal feature extraction to the full EXP-0043 event catalogue, not just the 97 matched pairs, and retain date/session and pre-signal matching controls.
2. Test whether the bid-restoration deficit for shorts and ask-restoration deficit for longs predict post-close signed return, MFE/MAE and EXP-0044 barrier outcomes within each event family.
3. Only if that survives date-cluster and multiplicity controls, run event-time executable replay with bid/ask, depth sweep, partial fills, latency, fee sensitivity and dynamic structural exits.
4. Keep October as discovery. Do not open November until the rule and thresholds are frozen.

No fixed-time exits; no strategy claim until net performance survives realistic costs and independent validation.


## 9. First-passage outcome check — exploratory, not a promotion test

The 97 event samples were joined 97/97 to the frozen EXP-0044 first-passage rows by signal-close second and event family. I examined only the existing 2R target / 2R stop barriers at 30m, 60m, 120m and 180m. Within each event family, events were split at the sample median of the directional-side 5s same-price restoration rate (`restore5`) and near-touch restoration rate (`near5`). The table reports target-first share among resolved target/stop outcomes; neither outcomes are shown separately.

The results do **not** establish a robust filter:
- High-rejection shorts: low bid-side same-price restoration produced a 60m target-first share of 66.7% (16/24 resolved) versus 59.3% (16/27) for higher restoration, but the difference disappears by 180m (59.3% vs 59.3%). The near-touch split does not show the same advantage: at60m it is 62.5% vs62.96%, and at180m 55.6% vs62.96%.
- Low-rejection longs: low ask-side same-price restoration has higher target-first shares (42.1% vs26.3% at60m; 42.9% vs25.0% at120m/180m), but the near-touch split is much weaker (35.0% vs33.3% at60m; 38.1% vs30.0% at120m/180m). The apparent result depends on which restoration definition is used.
- The matched event subset itself has only55 short and42 long events. At60m 2R/2R, it records32 target-first /19 stop-first /4 neither for shorts and13 target-first /25 stop-first /4 neither for longs. These are not the full EXP-0044 catalogue rates and are not executable fills.

This is a post-hoc median split on a small selected sample, with no independent holdout and no multiplicity correction for the outcome comparisons. EXP-0044 uses one-second midpoint threshold ordering, not bid/ask fills, queue, latency, fees, funding or impact. It does not meet the user's desired 3:1 payoff objective and cannot justify a trading rule. Full table: `research/strategy-lab/data/EXP-0045C-PRESIGNAL-OUTCOME-CHECK.csv`; reproducible join: `scripts/analyze_exp0045c_restoration_outcomes.py`.
