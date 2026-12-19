# EXP-0050 — corrected volatility-matched transition study results

**Status:** completed diagnostic; no strategy promoted.  
**Workflow:** [50504593488](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50504593488)  
**Artifact:** [17315708986](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50504593488/artifacts/17315708986)  
**Code commit:** `be5d2366350984899ac9846e7405a317552e04d6`  
**Discovery window:** October 2026 only.

## Question

After correcting EXP-0049's sparse control design, do the same four frozen event families outperform or underperform comparable same-day, same-direction, same-volatility observations?

## Design and sample

The run reused the existing Q3 one-second book panel and EXP-0049 source-0 flow output. Source-1/RPI remained excluded.

- 2,649,552 joined panel seconds; 2,257,743 seconds with source-0 trade activity.
- Original frozen event catalogue: 2,011 rows.
- Chronological de-overlap: at most one event per family every three hours, yielding 620 usable event observations.
- Matched events: 471/620 (75.97%); 858 controls (up to two per event).
- Same UTC date, same direction and date-specific completed-5m volatility quintile; controls within ±120 minutes, selected on signed pre-event flow, signed pre-event return and spread.
- Controls' 60-minute windows exclude original events from the same family and retained same-family event windows; selected controls within each family are at least 60 minutes apart.
- Applied 1R risk: max(original risk, 2bps, two ticks, two observed spreads). Raw bps and R are both retained.
- Primary paired outcome: 60-minute terminal return less observed half-spread at entry/exit and assumed 1bp/side fee plus 1bp/side slippage. UTC-day cluster bootstrap: 4,000 resamples; Benjamini-Hochberg across four family comparisons.

Controls are observational comparators, not causal counterfactuals. Different event families can overlap; uncertainty is clustered by UTC date.

## Main result: event family changes the relative outcome

| Family | Event n | Matched pairs | Event mean net60 | Control mean net60 | Paired difference | Day-cluster 95% CI | BH q |
|---|---:|---:|---:|---:|---:|---:|---:|
| High rejection → short | 157 | 117 | -4.36 bps | +5.76 bps | **-9.61 bps** | [-17.09, -2.04] | 0.0115 |
| Low rejection → long | 151 | 117 | -9.57 bps | +8.84 bps | **-16.96 bps** | [-26.58, -7.96] | <0.001 |
| Range breakdown → short | 153 | 119 | -0.88 bps | -18.38 bps | **+16.41 bps** | [+8.77, +24.91] | <0.001 |
| Range breakout → long | 159 | 118 | -6.53 bps | -17.21 bps | **+12.36 bps** | [+3.45, +22.05] | 0.0080 |

The bootstrap interval and adjusted q-values show that the paired relative differences are not explained by treating every event as independent. However, the positive breakout/breakdown result means **less bad than matched controls**, not a profitable trade by itself: their own mean net60 estimates remain negative (-6.53 bps breakout; -0.88 bps breakdown), and their medians are -7.73 and -8.32 bps respectively. The control group is especially poor in these cells, so the relative advantage must not be mistaken for standalone positive expectancy.

The rejection families are worse than their controls, by a sizeable and statistically supported margin. This is evidence against taking the frozen high/low rejection labels as direct entries.

## Path diagnostics

| Family | Target first | Stop first | Neither within 60m | Median MFE | Median MAE | Flow sign flip |
|---|---:|---:|---:|---:|---:|---:|
| High rejection short | 47.1% | 52.2% | 0.6% | +16.42 bps | -15.97 bps | 38.9% |
| Low rejection long | 48.3% | 51.7% | 0.0% | +16.89 bps | -18.29 bps | 49.0% |
| Breakdown short | 21.6% | 22.2% | 56.2% | +16.62 bps | -18.57 bps | 39.9% |
| Breakout long | 17.0% | 22.6% | 60.4% | +14.03 bps | -16.75 bps | 47.2% |

Rejection remains approximately balanced on 1R first passage, with adverse excursions comparable to favourable excursions. This is consistent with rejecting the broad rejection labels as entry signals.

Breakouts and breakdowns mostly reach neither 1R barrier within an hour. The positive matched difference is therefore not evidence of clean directional follow-through. It may reflect better relative path quality than poor matched controls, but the event's own 60-minute terminal distribution still fails to establish an executable entry edge.

The flow-flip rates are not sufficiently separated to identify a robust reversal/continuation sequence. Median signed post-event return is close to zero across the families. No inference about institutional intent, stop placement or market-maker identity is possible.

## Decision

1. **Do not promote high-rejection shorts or low-rejection longs as direct entries.** Their paired net outcomes are significantly worse than matched controls.
2. **Retain breakout and breakdown as the only two mechanisms worth a narrowly defined next-stage test.** They outperform controls relatively, but not yet absolutely; neither currently qualifies for an executable strategy replay.
3. Do not call the paired differences a strategy edge or claim a win rate. The terminal outcome is a one-hour endpoint cost approximation, not a dynamic trade replay; it does not model queue, latency, partial fills or market impact.
4. OI/account/top-trader positioning and hourly taker volume were not joined. Any later derivatives-context test must start from their true October 13 coverage and use a conservative lag.
5. October remains discovery-only; November remains sealed.

## Next study

EXP-0051 should test only the two retained mechanisms, not open another broad scan:

- Does the breakout/breakdown event become more selective when price **accepts beyond the broken reference** rather than immediately returning through it?
- Does source-0 directional flow **persist** after the break, or does it flip while price makes little progress?
- Does opposing 10-level depth **remain supportive, thin, or rebuild** during the first 30–60 seconds?
- Does the joint sequence improve raw-bps outcomes and event-versus-control differences beyond the frozen breakout/breakdown label?
- Report all four sequence states with counts and counterexamples; predeclare a small number of tests and day-cluster inference.
- If a state shows positive standalone net expectancy and a coherent first-passage path, only then run a non-overlapping next-bid/ask replay with structural invalidation and dynamic exits.

No OI/positioning feature should be used before the separate coverage-aware October 13+ join. Do not relax control rules after seeing results.
