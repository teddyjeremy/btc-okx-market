# EXP-0054 — corrected mark/index basis × aggressive flow results

**Decision: inconclusive; no edge. Close this exact hypothesis.**  
**Corrected workflow:** [run 50638021562](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50638021562)  
**Artifact:** [17371270622](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50638021562/artifacts/17371270622)  
**Input:** EXP-0020 panel artifact 16876401106.  
**Code correction:** commit `9aa78088930b9961917aacb80b66b34ce3b04c6c`.

## Question and frozen design

The study asked whether an unusually positive or negative *standardised mark/index basis deviation*, combined with contemporaneous aggregate buyer- or seller-initiated flow, helps distinguish continuation from normalisation/reversal. The basis is derived from mark/index prices and joined to completed 5m bars with a 60s lag. It is not an observation of institutional identity, arbitrage inventory or intent.

The design used a prior-only 288-completed-bar rolling z-score (minimum 96), ±1.5 thresholds, four z-score-sign × flow-sign classes, global 180m event de-overlap, same-UTC-date/same-6h-block controls, lagged matching features and full 180m disjoint control windows. Both directions and 15/30/60m cost-stressed outcomes were recorded. Oct21–31 is previously inspected diagnostic data; November was not used.

## Coverage and feasibility

| Audit item | Result |
|---|---:|
| 5m panel rows | 8,800 |
| Non-null mark/index basis rows | 8,800 (100%) |
| First / last panel close | 2026-10-01 00:05 / 2026-10-31 16:00 UTC |
| Raw extreme-flow events | 1,035 |
| Events after global 180m de-overlap | 141 |
| Matched events | **9 (6.38% of de-overlapped events)** |
| Unique control timestamps | 12 |
| Event/control outcome rows | 48 |
| Events split Oct1–20 / Oct21–31 | 94 / 47 |

The final eight hours of Oct31 remain outside trade coverage; missing bars were not filled with zero. Basis itself was populated for all rows in the inherited panel, but this does not remove the trade-coverage limitation.

Only nine events passed the strict matching and non-overlap requirements. The other 132 de-overlapped events were not matched, overwhelmingly because no eligible disjoint control window was available; a small number lacked prior-bar matching features. This severe attrition makes the matched sample unrepresentative and too small for reliable inference.

The 32 family × side × horizon × split summary cells have tiny support (typically one or two events in the matched subset). Day-cluster confidence intervals and bootstrap p-values are unavailable (null), and BH q-values are null. No statistical significance claim can be made. Apparent positive means or high positive-return fractions in one- or two-event cells are noise-level descriptions, not evidence.

## Important interpretation correction

The family labels refer to the sign of the **rolling basis z-score** (positive/negative deviation relative to its trailing reference distribution), not the sign of the raw mark/index premium in bps. The raw premium in the inspected event rows was often still negative. Therefore these families must be described as positive/negative *relative basis deviations*, not absolute positive/negative premiums.

Flow sign is aggregate signed trade flow divided by total flow. It is not a trader identity, intent or proof of hedging. A basis/flow pattern could reflect arbitrage, hedging, directional demand or venue-specific pressure; these data cannot distinguish the actor.

## Methodology audit and correction history

The first completed implementation was not valid for the preregistered design: it applied 60m rather than 180m event/control spacing and selected controls in a way that allowed the two controls for one event to overlap. Its outputs are superseded and are not used for inference.

The corrected implementation in commit `9aa78088930b9961917aacb80b66b34ce3b04c6c` reserves each 180m control window immediately, so the next selected control is checked against the first as well as all event and previously selected control windows. The corrected workflow passed script validation, panel validation, analysis and artifact upload. The resulting support figures above are from the corrected artifact.

## Outcome interpretation

The output inherits EXP-0014's spread-crossing plus 2bps stress approximation. It is not an order-level execution replay: fees are not separately added, and queue priority, latency, depth-walk impact and partial fills are absent. No direct historical liquidation feed exists, so no event is labelled a liquidation.

The matched sample is too small to compare event and control outcomes reliably. It cannot establish whether basis deviations predict continuation, basis normalisation, reversal, or a participant-specific action.

## Decision and next research gate

**Close EXP-0054 as inconclusive; no edge and no strategy promotion.** Do not lower the z-score threshold, shorten the 180m spacing, relax the same-day/time-block controls or reuse overlapping controls to manufacture support. That would be a new hypothesis and would risk fitting the already inspected October sample.

The useful result is methodological: a strict three-hour non-overlap design leaves too few comparable basis/flow events in October. Basis coverage alone is not enough; matched control feasibility is the binding constraint.

Move to a genuinely different mechanism only if it can be tested using existing validated artifacts with an explicit timestamp feasibility audit before outcomes are calculated. Keep October as discovery and November sealed for later independent validation. No long or short rule is validated; no live bot is authorised.

## Reproducibility

- Script: `scripts/analyze_exp0054_basis_flow.py`
- Workflow: `.github/workflows/exp0054-basis-flow.yml`
- Corrected run: [50638021562](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50638021562)
- Artifact: [17371270622](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50638021562/artifacts/17371270622)
- Input panel: EXP-0020 artifact 16876401106
