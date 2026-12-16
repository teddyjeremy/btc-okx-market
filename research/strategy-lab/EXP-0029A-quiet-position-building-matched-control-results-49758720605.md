# EXP-0029A — Quiet Position-Building Matched-Control Results

**Run:** [49758720605](https://github.com/teddyjeremy/btc-okx-market/actions/runs/49758720605)  
**Commit:** `9cddedd6cdb75abe3dee646746625763a1953e89`  
**Artifact:** [16980208118](https://github.com/teddyjeremy/btc-okx-market/actions/runs/49758720605/artifacts/16980208118)  
**Status:** Completed successfully; discovery only; no rule promoted.

## 1. Question and frozen event definition

Does unusually high aggressive trading effort with unusually little price progress, while opposing displayed depth does not decline, behave differently from comparable non-event minutes?

- **Long interpretation:** trailing five-minute normal-source sell quantity at or above its trailing six-hour 90th percentile; downside price progress per 1,000 native units at or below its trailing six-hour 25th percentile; bid top-10 depth change non-negative.
- **Short interpretation:** mirrored normal-source buy effort, weak upside progress and non-decreasing ask top-10 depth.
- Same-direction events within five minutes were deduplicated.
- Up to three controls were selected from the same UTC date and 30-minute time bucket, matched on realised volatility, spread, average top-10 depth, previous five-minute return and range. Controls near event windows were excluded.
- Normal trades define the event; RPI remains separate. Quantities remain in native units.
- Outcomes are midpoint-based forward diagnostics at 5, 15, 30, 60 and 180 minutes, charged the observed endpoint spread-crossing estimate plus 2 bps. This is **not** a fill simulation.

## 2. Data coverage and sample

The successful workflow processed **44,160 one-minute book bars**, covering the available window through 31 October 16:00 UTC. The final eight hours of October are absent from the underlying collection; they are not zero activity. Events with forward horizons unavailable near the end of the data are omitted from those horizon outcomes.

| Cohort | Events | UTC dates | Events with matched controls |
|---|---:|---:|---:|
| Long, Oct 1–20 development | 305 | 20 | 277 |
| Long, Oct 21–31 previously inspected | 146 | 11 | 134 |
| Short, Oct 1–20 development | 282 | 20 | 262 |
| Short, Oct 21–31 previously inspected | 154 | 11 | 142 |
| **Total** | **887** | **31** | **815** |

There were 2,445 matched-control rows (up to three per event). The 72 events without a valid matched-control set are excluded from paired event-minus-control comparisons. The later October segment was already inspected in earlier research and is **not** a pristine holdout.

## 3. Main results

Values below are average event-minus-matched-control net bps. Negative means the event cohort performed worse in its hypothesised direction than its matched controls.

| Direction / period | 5m | 15m | 30m | 60m | 180m |
|---|---:|---:|---:|---:|---:|
| Long, Oct 1–20 | -0.12 | -0.55 | -3.41 | **-5.97** | **-4.68** |
| Long, Oct 21–31* | -1.19 | -0.65 | -0.97 | +1.43 | +0.07 |
| Short, Oct 1–20 | -1.55 | **-5.50** | **-4.87** | **-4.84** | **-5.32** |
| Short, Oct 21–31* | +1.82 | **-6.80** | **-6.33** | **-4.75** | **-7.41** |

*Previously inspected segment; not independent validation.*

### Daily-cluster bootstrap audit

I independently resampled UTC dates with replacement 10,000 times, calculating the mean daily event-minus-control difference for each direction, period and horizon. These are descriptive 95% percentile intervals, not adjusted for the many horizons and event families examined.

| Direction / period | Horizon | Mean difference | 95% daily-bootstrap interval |
|---|---:|---:|---:|
| Long, Oct 1–20 | 30m | -3.41 | [-6.31, -1.16] |
| Long, Oct 1–20 | 60m | -5.97 | [-9.96, -2.55] |
| Long, Oct 1–20 | 180m | -4.68 | [-7.91, -2.21] |
| Short, Oct 1–20 | 15m | -5.50 | [-9.43, -2.31] |
| Short, Oct 1–20 | 30m | -4.87 | [-8.59, -2.55] |
| Short, Oct 1–20 | 60m | -4.84 | [-7.80, -0.60] |
| Short, Oct 1–20 | 180m | -5.32 | [-8.23, -1.57] |

The other development horizons and all five horizons in the later segment had intervals crossing zero. The later segment is not an untouched test set.

The raw event means tell the same cautionary story: the hypothesised long cohort averaged -0.87 bps at 60m in development, while its matched controls averaged +2.03 bps. The hypothesised short cohort averaged -3.50 bps at 60m, while matched controls averaged +3.96 bps. These are cohort diagnostics, not complete-trade expectancy.

## 4. Interpretation

This predeclared footprint did **not** identify a reliable directional opportunity in October.

- High sell effort with weak downside progress and supported bids did not produce a robust subsequent long advantage over matched controls.
- The mirrored high-buy-effort / weak-upside-progress / supported-ask condition performed poorly as a short hypothesis in the development period and most later horizons.
- Some later-period long results were positive in absolute terms, but the paired advantage over controls was near zero at 180 minutes and uncertain at 60 minutes.
- Negative event-minus-control results do not prove the opposite side is a trade. The study has no structural stop, dynamic take-profit, path-dependent exit, or complete execution model.

These observations do not identify institutions, market makers or private intent. The footprints can also arise from ordinary liquidity provision, hedging, arbitrage, inventory management, changing volatility or measurement effects.

## 5. Important limitations and audit notes

1. The event definition is built from one-minute aggregates derived from the sampled one-second book/trade source. It is not a direct observation of a hidden parent order or participant identity.
2. Matching is observational and cannot remove unmeasured confounding. Same date and 30-minute bucket plus five covariates is a useful baseline, not causal identification.
3. The return calculation starts from the event minute's midpoint close and uses later minute closes. The spread-plus-2-bps stress is a simple endpoint cost estimate, not order-book replay; no queue position, latency, partial fills, market impact, account-specific fees or funding is modelled.
4. Fixed forward horizons overlap. Bootstrap resampling by UTC date reduces within-day dependence but does not remove all dependence or correct for multiple testing.
5. The last eight hours of October are missing; no missing observations were zero-filled.
6. Hourly OI and positioning were not used to infer minute-level accumulation. Their coarser sampling cannot support such claims.
7. October 21–31 is previously inspected, not pristine holdout data.

## 6. Decision and next research step

**Decision: do not promote either direction; do not tune this exact event threshold on October.** The event family has failed to show a stable directional advantage against matched controls.

Keep the result in the experiment register as a completed negative/inconclusive research result. The next useful investigation is not another threshold sweep. It is to test whether indicator-reference events (EMA/VWAP, RSI/MACD/Stochastic/Bollinger, prior highs/lows and causal volume-profile levels) change the *behavioural footprint* of aggressive effort, price progress and displayed-liquidity response, using predeclared matched controls. Indicators remain reference levels other traders may watch, not signals to add to our own trading system. Require genuinely new dates for validation.
