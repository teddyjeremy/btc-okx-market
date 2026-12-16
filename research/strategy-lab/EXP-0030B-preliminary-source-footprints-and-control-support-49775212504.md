# EXP-0030B preliminary source-separated footprint and control-support audit

**Run:** 49775212504  
**Code commit:** c1e81761c66faf8869f15e8a1bc76e9aa0c627a4  
**Instrument:** OKX BTC-USDT-SWAP  
**Window:** October 2026; panel closes 2026-10-01 00:05 UTC through 2026-10-31 16:00 UTC  
**Decision:** Descriptive source-footprint result only. No matched-control outcome result; no trading signal promoted.

## 1. Why this run exists

EXP-0030A catalogued interactions with common trader reference levels: moving averages, Bollinger bands, RSI/MACD/Stochastic references, session VWAP, previous-day levels, confirmed swing pivots and causal volume-profile levels. EXP-0030B asks whether market behaviour around those references differs from comparable non-event periods, while keeping normal public trades (source 0) separate from RPI trades (source 1).

This first pass used the corrected EXP-0030A event catalogue (63,456 event labels) and the EXP-0014 full-market five-minute panel (8,800 rows). It also used the EXP-0023A source-separated trade aggregate (12,250,798 minute-price-source rows).

## 2. Control-support failure

The first matching specification required controls from the same UTC date and 30-minute bucket, matched on strictly pre-event five-minute conditions, while excluding control bars within five five-minute bars of an event for the same exact reference.

The result was **0 matched pairs**. The support diagnostic recorded 63,456 event labels, all with status no_pool. This is a control-design support failure, not a market result. It does not mean the market did not react to levels. The event references—especially frequently touched levels—were active often enough that the five-bar exclusion removed all eligible controls in each date/time stratum.

No outcome comparison was produced, and no matching thresholds were relaxed based on returns.

## 3. Source-separated pre-event footprints

For each of 8,456 unique event timestamps, the script aggregated the five completed one-minute buckets immediately before the five-minute event close: [event close - 5 minutes, event close). Source 0 and source 1 were kept separate. Quantities remain in native exchange units.

| Metric per event window | Source 0: normal public trades | Source 1: RPI |
|---|---:|---:|
| Mean trade count | 8,062.83 | 20.19 |
| Median trade count | 5,027.5 | 6 |
| Mean native quantity | 23,475.87 | 565.65 |
| Median native quantity | 13,125.02 | 100.00 |
| 10th–90th percentile native quantity | 4,003.45–50,560.12 | 0–1,544.36 |
| Mean signed delta, native units | -254.07 | -24.20 |
| Median signed delta, native units | -41.59 | 0.00 |
| Median delta fraction | -0.45% | -7.58% |

Across these event windows, the RPI mean quantity was about **2.41%** of the normal-source mean quantity, while the RPI mean trade count was about **0.25%** of the normal-source mean trade count.

### Interpretation

1. Normal public trades dominate the measured pre-event trade count and quantity in this sample.
2. RPI windows are much sparser. The RPI median trade count is six and median native quantity is 100, versus 5,027.5 trades and 13,125 native units for source 0.
3. The RPI median delta fraction is more negative than source 0 in this pooled event sample, but its median signed delta is zero and its trade count/quantity are small. A ratio can look large when its denominator is small. This is not evidence of a reliable RPI directional signal.
4. These are pooled windows around event labels, not a comparison against matched control windows. The source differences may reflect ordinary market-wide source composition, time-of-day, volatility, or event selection.

## 4. What this does not establish

- It does not identify institutions, market makers, individual traders, or their intentions.
- Source 1 must not be treated as ordinary public taker flow or attributed to a particular participant.
- The 8,456 windows overlap in time and event labels can share timestamps; observations are not independent.
- The source footprint is a five-minute pre-event aggregate, not a one-second sequence of who initiated each interaction.
- No matched control result exists in this run, so we cannot say source 0 or source 1 behaves unusually around these levels.
- The panel ends at 2026-10-31 16:00 UTC; the final eight hours of October are missing.
- October 21–31 was already inspected in prior research and is not an untouched validation period.

## 5. Method amendment for the next run

The support-only diagnostic showed that a five-bar exclusion around the same exact reference left no controls. The next version narrows the contamination exclusion to the event bar and its immediately adjacent five-minute bars (±1 bar), while retaining:
- same UTC date and 30-minute time bucket;
- strictly pre-event matching features only;
- up to three nearest eligible controls;
- no matching on event-bar flow or forward outcomes;
- separate long and short outcome reporting;
- source 0 and source 1 kept separate.

This is a documented design amendment based on control availability, not on which settings produce better returns. If the revised design still lacks support, the report will retain that limitation rather than widening the match window after seeing outcomes.

## 6. Decision

**No strategy candidate. No promotion.** The only current finding is descriptive: source 0 dominates pre-event activity by count and quantity in this pooled set of reference events; source 1 is sparse and its apparent delta-fraction differences are not yet interpretable without controls.

The next run is EXP-0030B v2. Its outcome comparisons will be considered exploratory because all of October has already been used for discovery.
