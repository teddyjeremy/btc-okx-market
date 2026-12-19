# EXP-0052 — large-print concentration versus fragmented source-0 flow: final results

**Decision: no edge; close this experiment.** The corrected workflow completed successfully, but the matched sample is too small and no primary comparison is statistically robust. Neither high-concentration direction has positive standalone mean net expectancy across the full event catalogue under the stated approximate cost model.

- Workflow: [50513527131](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50513527131)
- Code commit: `f293b8371b1b37cf2744610d05cb8b5908c033bf`
- Artifact: `17319753665` (SHA-256 `247e88f416fe82cfeac8d48ef81e4f8e57b6188cbff7efba1e09cd41c69c98ce`)
- Preregistration: [EXP-0052-PREREGISTRATION.md](EXP-0052-PREREGISTRATION.md)
- Discovery period: October 2026 UTC only. November was not used.

## 1. Execution and data QA

The first corrected attempt failed because the raw-trade five-minute bucket key was in milliseconds while the Q3 panel key was in seconds. The merge therefore produced no joined trade bars and the event builder correctly stopped with an empty-event error. This was an implementation defect, not a market finding.

The code was fixed to convert the raw trade bucket to seconds before joining and to fail fast if zero trade bars match. The successful rerun reports:

| QA item | Result |
|---|---:|
| Q3 five-minute bars | 8,832 |
| Raw source-0 trade five-minute bars | 8,832 |
| Joined trade bars | 8,832 |
| Event ledger rows | 996 |
| High-concentration events | 495 |
| Low-tail / fragmented-label events in full ledger | 501 |
| Low-tail controls remaining after exclusion of windows overlapping any high event | 157 |
| Matched high-concentration events | 23 |
| Matched controls | 25 |
| Matched high-event coverage | 4.65% |
| Dates represented in event ledger | 30 (Oct 2–31) |

The daily prior-day q95 table contains 32 dates, including pre-October context; the first date has no previous-day threshold, as expected. The event ledger and matched-pair files have no null fields in their emitted columns. The artifact contains all expected outputs: event ledger, matched pairs, matched summary, daily thresholds, and summary JSON.

The low-tail count of 157 is the eligible control pool after excluding low events within 60 minutes of any high event. It is not the original low-tail event count; the full event ledger contains 501 such events.

## 2. Main results

The preregistered primary comparison is the paired difference in directional gross midpoint return between high-concentration events and matched low-tail events, separately by direction and horizon. Matching retained only 9 long high events and 14 short high events, with 10 and 15 control rows respectively (some high events have two controls). The matched samples span 9 long dates and 12 short dates.

| Direction | Horizon | Matched events | Event mean | Control mean | Paired difference | Day-cluster 95% CI | BH q |
|---|---:|---:|---:|---:|---:|---:|---:|
| Long | 5m | 9 | -4.38 bps | +1.63 bps | -6.01 bps | [-12.89, +0.34] | 0.263 |
| Long | 15m | 9 | -3.45 bps | +3.77 bps | -7.22 bps | [-17.34, +0.99] | 0.263 |
| Long | 30m | 9 | -5.92 bps | +6.74 bps | -12.66 bps | [-25.00, +0.74] | 0.263 |
| Long | 60m | 9 | -12.80 bps | +4.57 bps | -17.37 bps | [-36.94, +7.41] | 0.311 |
| Short | 5m | 14 | +2.21 bps | +0.53 bps | +1.68 bps | [-3.11, +5.88] | 0.593 |
| Short | 15m | 14 | +9.08 bps | +0.90 bps | +8.18 bps | [-4.96, +28.43] | 0.593 |
| Short | 30m | 14 | +8.54 bps | +0.65 bps | +7.89 bps | [-11.94, +29.22] | 0.593 |
| Short | 60m | 14 | +5.61 bps | +12.32 bps | -6.71 bps | [-19.35, +6.49] | 0.560 |

All eight day-cluster intervals include zero. No comparison survives Benjamini-Hochberg correction. The positive short 15m/30m point estimates are particularly uncertain and do not establish an edge.

## 3. Standalone economics and concentration profiles

Across all high-concentration events (not just the small matched subset), the approximate 60m net diagnostic averaged:

- High-concentration long events: **-2.59 bps**, median **-4.11 bps**.
- High-concentration short events: **-3.57 bps**, median **-5.21 bps**.

The approximate net diagnostic deducts observed half-spread at entry and exit plus assumed 1 bp per side fee and 1 bp per side slippage. It is not a fill simulation and does not model queue, latency, market impact, partial fills or funding. These standalone means are negative, so even a relative matched-control advantage would not by itself qualify as a tradable edge.

The high-tail label had mean large-print quantity share around 86.1%; the low-tail label around 67.6%. These are relative trailing-quantile labels, not proof that low-tail bars contain no large trades. Mean total native quantity differed substantially between groups, reinforcing the importance of matching; the actual match support was inadequate.

## 4. Interpretation

This experiment does not show that large prints reliably signal informed institutional activity, accumulation, distribution, or future direction. Public prints do not identify the participant, execution algorithm, intent, or beneficial owner. A large print can be one component of mixed activity and does not establish who initiated a position.

The main limitation is not merely statistical significance: only 23 of 495 high-concentration events found eligible matched support under the frozen same-date, same-direction, same-volatility, time-separation and feature-matching rules. We must not loosen those rules after observing the outcomes. The matched estimates are therefore low-support diagnostics, not a basis for entry rules.

## 5. Decision and next steps

1. **Close EXP-0052 with no edge and no strategy promotion.**
2. Do not tune q95/q80/q20 thresholds, matching distance, time windows, or exit horizons to rescue this hypothesis.
3. Retain the data-engineering correction: trade timestamps are milliseconds; Q3 panel timestamps are seconds. The explicit conversion and zero-join guard must remain.
4. Move to a distinct, preregistered hypothesis rather than another variant of this concentration threshold. Candidate next work should add information not already tested—e.g. trade-size concentration conditional on observed liquidity replenishment/depletion at the same price—only if the necessary causal, exact-price data and adequate control support can be established before looking at outcomes.
5. October remains discovery-only. November remains sealed for a future frozen validation.

**Final status:** workflow passed; artifact inspected; implementation bug fixed; empirical hypothesis inconclusive/negative for strategy use; no long or short rule promoted.
