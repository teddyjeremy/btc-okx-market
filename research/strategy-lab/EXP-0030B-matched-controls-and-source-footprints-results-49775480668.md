# EXP-0030B v2 — Matched controls and source-separated footprints

**Workflow run:** 49775480668 (successful)  
**Artifact:** 16986409080  
**Instrument:** OKX BTC-USDT-SWAP  
**Research window:** October 2026  
**Panel coverage:** 2026-10-01 00:05 UTC to 2026-10-31 16:00 UTC  
**Decision:** Exploratory findings only. No trading rule promoted.

## 1. What changed and what completed

The first EXP-0030B matching attempt had no eligible controls because the five-bar same-reference contamination exclusion was too restrictive. The support-only audit justified a pre-outcome amendment to exclude only the event bar and its immediately adjacent five-minute bars (±1 bar) for the same exact reference.

The v2 workflow completed successfully. It downloaded and validated the corrected EXP-0030A event catalogue, the frozen EXP-0014 five-minute panel and the EXP-0023A source-separated minute trade aggregates.

The revised matching retained:
- same UTC date and 30-minute time bucket;
- nearest controls based only on strictly pre-event market state;
- up to three controls per event label;
- no matching on event-bar flow or forward outcomes;
- source 0 normal public trades and source 1 RPI kept separate.

Strictly pre-event matching variables were prior five-minute realized volatility, spread, bid/ask top-10 depth, prior returns, range position, and prior five-minute return/range. The event outcome itself was not used to select controls.

## 2. Coverage and control support

| Measure | Result |
|---|---:|
| Five-minute panel rows | 8,800 |
| Event labels | 63,456 |
| Event labels with eligible control pool | 34,436 (54.3%) |
| Event labels with no eligible pool | 28,658 (45.2%) |
| Event labels with missing pre-event features | 362 (0.6%) |
| Matched event-control pairs | 70,472 |
| Unique event timestamps with matches | 7,026 |
| Unique control timestamps | 7,508 |

The 70,472 pair rows are not 70,472 independent events. Multiple event labels can share a timestamp and each event episode can have up to three controls. The control support is materially better than v1, but still incomplete: almost 46% of event labels did not receive a usable control pool or features.

For a less inflated uncertainty view, a post-run audit first averaged the matched-control differences within each event episode (exact reference + event type + direction + timestamp), then resampled UTC-day means. This produced 34,436 event episodes with at least one matched control. It avoids treating the up-to-three control rows for the same event as independent observations. It does not eliminate dependence between different references touched at the same time.

## 3. How to read the outcome

For each event episode, the measured quantity is:

**event directional net return − average matched-control directional net return**

The return estimate uses entry/exit spread crossing plus an additional 2 bps stress. It is not an actual fill simulation. It excludes account-specific fees, funding, queue position, latency, partial fills and market impact.

Positive means the event window's directional outcome was better than its matched controls; negative means it was worse. This is a *relative* comparison, not proof that the event itself made money.

The episode-level daily-cluster intervals below are exploratory 95% bootstrap intervals across UTC dates. They are not adjusted for the 200 family/event/direction/horizon comparisons.

## 4. Most consistent descriptive pattern: volume-profile touches

| Directional event | Horizon | Event episodes | Mean event-minus-control | Median | Positive episodes | Daily-cluster 95% CI |
|---|---:|---:|---:|---:|---:|---:|
| Volume-profile touch, long | 5m | 3,502 | +1.16 bps | +0.65 | 53.4% | [+0.33, +1.85] |
| Volume-profile touch, long | 15m | 3,447 | +1.53 bps | +1.72 | 54.4% | [+0.30, +2.69] |
| Volume-profile touch, long | 30m | 3,432 | +0.50 bps | +1.04 | 52.4% | [-0.86, +1.70] |
| Volume-profile touch, short | 5m | 3,634 | +1.22 bps | +0.86 | 54.5% | [+0.56, +1.93] |
| Volume-profile touch, short | 15m | 3,604 | +2.50 bps | +2.24 | 55.0% | [+1.19, +4.02] |
| Volume-profile touch, short | 30m | 3,591 | +1.50 bps | +2.30 | 54.8% | [+0.20, +2.81] |
| Volume-profile touch, short | 60m | 3,498 | +2.48 bps | +2.30 | 54.8% | [+1.23, +4.00] |
| Volume-profile touch, short | 180m | 3,221 | +1.86 bps | +1.62 | 54.0% | [+0.66, +3.25] |

This is a relative advantage versus matched non-touch bars, not a standalone trading edge. Long profile touches do not retain a clear relative advantage at 30m or 60m in the episode-level bootstrap. Short profile touches show the more persistent positive relative difference in this October sample.

Important caveats:
- The event label pools several profile references (1h/4h/24h and profile types). It does not establish which individual profile level drives the effect.
- A touch event is defined by price/reference geometry and event direction; it is not a complete entry setup.
- The measured outcome is a fixed-horizon net return diagnostic, not stop-first/target-first path execution.
- Multiple testing is substantial; no correction has been applied. The apparent effect may be exaggerated by selection and repeated comparisons.
- The same market timestamps can be labelled against several reference levels.

## 5. Indicator crosses and failed breaks

The broader pattern is not “indicators predict direction.” Many cross events were worse than matched controls at 15–180 minutes.

Examples from the event-episode audit:
- Bollinger cross-up long: approximately -4.89 bps relative at 15m, -7.17 bps at 30m, -8.69 bps at 60m, and -8.31 bps at 180m; daily-cluster intervals were below zero.
- Bollinger cross-down short: approximately -5.06 bps at 15m, -8.74 bps at 30m, -6.87 bps at 60m and -8.98 bps at 180m; intervals were below zero.
- Oscillator/MACD-style indicator crosses also generally underperformed matched controls over 15–180 minutes.
- Failed Bollinger breaks often showed negative relative outcomes at 15–180 minutes rather than a reliable reversal advantage.

These are not instructions to fade every cross. They indicate that a simple indicator cross, even after matching on prior market state, is not a robust standalone opportunity in this sample. We must inspect event sequencing, actual reference level, flow/absorption, and risk path before considering any rule.

## 6. Source-separated pre-event trade activity

The source windows cover the five completed one-minute buckets immediately before each five-minute event/control close. The following are descriptive means across available unique timestamps:

| Source and window | Mean trade count | Mean native quantity | Mean signed delta (native) | Median delta fraction |
|---|---:|---:|---:|---:|
| Source 0 event windows | 8,062.83 | 23,475.87 | -254.07 | -0.45% |
| Source 0 control windows | 7,713.26 | 22,409.87 | -296.34 | -0.66% |
| Source 1 event windows | 20.19 | 565.65 | -24.20 | -7.58% |
| Source 1 control windows | 19.14 | 537.27 | -24.33 | -6.84% |

Source 0 activity is larger by count and quantity, as expected from the prior pooled audit. But the event/control differences are modest: source-0 average quantity is about 4.8% higher in event windows; source-1 average quantity is about 5.3% higher. Source-1 signed delta is almost unchanged in mean, and its delta-fraction difference is based on much sparser activity.

This does not show that RPI is a leading institutional footprint. It does not identify the participants behind either source. Source 1 remains separate and must not be treated as normal public taker flow.

## 7. What we can and cannot conclude

### Supported observations
1. A same-date, same-30-minute, pre-state matched comparison is feasible for a substantial but incomplete subset of reference events after the documented ±1-bar exclusion.
2. Volume-profile touches have a small positive relative directional outcome in several horizons, especially for short-labelled touches, in this October sample.
3. Simple indicator crosses—especially Bollinger and oscillator/MACD-style crosses—often have worse relative outcomes than matched controls at 15–180 minutes.
4. Source 0 dominates measured pre-event volume; source 1 is sparse and does not provide a stable directional clue in this pooled analysis.

### Not supported
- No “institutional stop hunt” or market-maker intent has been demonstrated.
- No specific indicator has been shown to be a reliable standalone signal.
- No trade setup with >3:1 reward/risk or a high win rate has been established.
- No dynamic stop/target policy has been tested by this study.
- No result is independently validated outside October.

## 8. Decision and next experiment

**No promotion.** Retain volume-profile touch as a research lead, not a strategy. Do not tune thresholds on October.

The next test should decompose the pooled volume-profile touch family by exact reference (1h/4h/24h POC, VAH, VAL; normal and RPI profile variants where available), approach direction, distance-to-level, trend/regime and pre-event order-flow response. It must use a frozen, limited hypothesis set and event-level deduplication. Then test stop-first/target-first outcomes with structural invalidation and dynamic exits, using one-second/book data only where the time coverage is valid. Any candidate still needs untouched-date validation and realistic fees, funding, spread, latency, queue and slippage.

October 21–31 has already been inspected and is not a pristine holdout. The final eight hours of October are missing from the panel.
