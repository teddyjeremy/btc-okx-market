# EXP-0048 — October 7 L2 transition pilot audit

**Status:** COMPLETE — narrow descriptive pilot only; no edge or strategy promotion  
**Date:** 2026-12-19  
**Source event universe:** EXP-0043 October opportunity catalogue (2,892 October events)  
**L2 source:** EXP-0045C corrected October 7 targeted-window artifact, workflow run 50119274786, artifact 17146119991  
**Scope actually measured:** 42 October 7 events only: 18 high-rejection shorts and 24 low-rejection longs. Each event has a 60-second pre-signal and 60-second post-signal L2 window.

## Question

Do the two previously interesting rejection families show a consistent change in displayed liquidity around the signal, followed by immediate directional price response?

This is a pilot to inspect event sequencing, not the month-wide joined transition study. It does not test a profitable entry/exit policy.

## Data and method

- Reused the frozen EXP-0043 event definitions; no thresholds were retuned.
- Used the corrected EXP-0045C reconstructed 5,000-level L2 windows for October 7.
- Grouped gross displayed quantity additions and reductions by event, side, and pre/post window.
- Computed event-level net displayed quantity change as additions minus reductions, across all recorded price levels.
- Compared the first available midpoint at the signal second with the last available midpoint in the 60-second post-signal window.
- Kept long and short families separate.

## Pilot observations

| Family | Events | Pre-signal ask net (mean native units/event) | Pre-signal bid net | Post-signal ask net | Post-signal bid net | Median signed midpoint change in next 60s |
|---|---:|---:|---:|---:|---:|---:|
| High-rejection short | 18 | -414.85 | -2,017.74 | -2,135.03 | +1,572.20 | -0.95 bps |
| Low-rejection long | 24 | -633.79 | -804.28 | +699.93 | -1,863.14 | -0.74 bps |

The signed midpoint change is measured in the intended trade direction. Negative values therefore indicate adverse movement. The mean signed next-60-second change was -0.17 bps for high-rejection shorts and +0.26 bps for low-rejection longs; the medians were adverse for both families.

Gross add/reduce churn was large on both sides. It is not a measure of cancellations, unique orders, owner identity, or same-order replenishment. Net changes are aggregate native exchange quantity across price levels and should not be interpreted as a directional inventory estimate.

## Interpretation

1. **No immediate, consistent directional follow-through is established.** The median next-minute midpoint path was adverse for both rejection families in this 42-event pilot. The means were close to zero and mixed.
2. **The book changes are not a clean "opposing wall holds" signature.** High-rejection shorts showed pre-signal bid-side net reductions and post-signal ask-side net reductions with bid-side net additions. Low-rejection longs showed post-signal ask-side net additions but bid-side net reductions. This asymmetry is descriptive only; the sample is small and unnormalised.
3. **The pilot does not show that a market maker withdrew, replenished, trapped breakout buyers/sellers, or hunted stops.** L2 is anonymous aggregated displayed liquidity. Updates can reflect many mechanisms.
4. **This does not overturn EXP-0044.** EXP-0044's 60-minute first-passage results were midpoint-only, overlapped, and not executable. A one-minute local response is not a test of the longer path or a complete trade.

## Limitations

- One UTC date and 42 events; no statistical promotion or generalisation.
- No matched event-free controls were present in this targeted L2 artifact.
- Event windows overlap in time; repeated observations can occur across samples.
- Gross changes aggregate many price levels and are not depth-normalised in this report.
- No source-0 trade-flow sequence was joined in this pilot.
- No 5m/15m/1h regime stratification, OI/positioning, or taker-volume join was performed here.
- No bid/ask executable entry/exit, fees, slippage, latency, queue, partial fills, or funding replay.
- The one-minute midpoint path is not a realised trade outcome.

## Decision and next action

**Decision: diagnostic only; no candidate promoted.** Do not expand this October 7-only calculation across dates as a standalone study.

The next useful test is the already-preregistered month-wide joined transition study. It must combine the full October EXP-0043 event universe with the existing one-second Q3 panel and event/control windows, add source-0 aggressor flow and prior-second book context, use same-day/time/regime matched controls with disjoint forward windows, and test whether flow failure plus opposing-depth persistence/reduction predicts target-first rather than merely barrier resolution. The current compact October 7 L2 artifact cannot answer that month-wide question by itself.

**Data-access note:** the full Q3 liquidity-enriched workflow artifact (run 49487211487; 2.20 GB) was identified as the required joined source. A direct connector download attempt failed. No month-wide transition run has been claimed or inferred from the October 7 pilot.
