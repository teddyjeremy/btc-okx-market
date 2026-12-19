# EXP-0051 — delayed-entry breakdown replay: final audit and no-promotion decision

**Status: CLOSED — no edge established.** October 2026 discovery only; November remains sealed.

- Workflow: [50508556186](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50508556186)
- Artifact: [17317759005](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50508556186/artifacts/17317759005)
- Implementation commit: `52b785925398d5fe6ab68a929f96eb9ac3f03a27`
- Frozen preregistration: [EXP-0051](EXP-0051-PREREGISTRATION.md)

## Hypothesis

A 12-bar range-breakdown short might improve if, after the original 5m signal, price remains below the broken reference and source-0 aggressive sell flow remains positive for 30 seconds. Entry and all outcome measurement begin only after that confirmation. The frozen exit used reference-reclaim structural invalidation, +3R target, a 1R giveback trail activated after +1R, and a 3-hour right-censor boundary.

## Signal funnel

| Measure | Result |
|---|---:|
| De-overlapped original breakdown events | 154 |
| Confirmed candidate signals | 81 |
| Rejected | 73 |
| Sell flow not persistent | 54 |
| Reference not accepted at +30s | 19 |
| Candidate coverage | 52.60% |
| Candidate UTC dates | 30 |

The confirmation is selective: it rejects almost half the original events. That selectivity alone does not establish predictive value.

## Execution and outcome audit

The corrected implementation uses midpoint ± half the observed spread to reconstruct bid/ask quotes, not actual exchange fills. It applies 1bp/side fees and 1bp/side slippage in the primary scenario, with 0/1/2bps per-side slippage sensitivity.

The raw ledger contains 81 candidates: 34 structural stops, 32 trailing stops, 14 +3R targets and one still-open/right-censored path. The raw script summary mistakenly included the censored path's 3-hour mark-to-market as though it were a completed trade. That violates the preregistration and must not be used as realized expectancy.

Excluding the one censored trade leaves 80 closed trades across 30 dates:

- Mean net return at 1bp/side slippage: **-0.31bps**.
- Median net return: **-3.01bps**.
- Positive-return share: **33.75%**.
- Day-cluster 95% interval for mean: approximately **[-4.17,+4.23]bps**.
- The interval includes zero; there is no statistically supported positive expectancy.

Closed-trade cost sensitivity, recalculated without the censored path:

| Slippage per side | Mean net return | Day-cluster 95% interval |
|---:|---:|---:|
| 0bps | +1.69bps | [-2.22,+6.04] |
| 1bp | -0.31bps | [-4.17,+4.23] |
| 2bps | -2.31bps | [-6.25,+2.21] |

These are quote-based replay estimates, not fills. The positive 0bps mean is not statistically distinguishable from zero and is not the preregistered primary cost case.

## Critical control-design failure

The artifact reports zero matched pairs and zero controls. Code audit identified a deterministic exclusion bug: the control pool's event-window filter excludes any original event within three hours before or after a control timestamp. The candidate's own event is in that original-event array. Since candidate controls are constrained to within ±120 minutes of that event, every otherwise eligible nearby control is removed. Thus the matched comparison was never performed.

No candidate-versus-control result, paired effect, or relative edge can be claimed from this run. Do not repair the matching and rerun this same family as a way to rescue the hypothesis: the preregistered standalone expectancy gate already fails after correct censor treatment, so the family is closed rather than tuned.

## Decision

**Do not promote the delayed-entry breakdown short. Do not use it in a bot or live trading. Stop this exact hypothesis family.**

Reasons:
1. Correctly closed candidate trades have negative mean net return at the primary cost assumption.
2. Day-cluster uncertainty spans zero.
3. The higher-cost sensitivity is negative.
4. The target-first outcome is only 14/81 (17.3%); structural stops and trailing stops account for most exits.
5. The matched-control analysis is invalid because no controls survived a faulty exclusion rule.
6. Quote reconstruction omits queue position, latency, market impact and partial fills.

## What this says about the market hypothesis

The +30-second combination of price acceptance and persistent aggregate sell flow was a plausible sequence to test, but this replay did not show that it creates a tradable short edge after entry. A participant's aggressive sell prints and a price remaining below a reference are observable aggregate conditions; they do not identify institutions, reveal intent, or prove that stops/liquidations were targeted.

The rejection funnel may still describe how often breakdown attempts fail to retain acceptance or sell-flow persistence, but this experiment does not establish that those rejected signals are profitable reversal opportunities. That would be a separate, independently preregistered hypothesis—not a post-hoc rescue of EXP-0051.

## Reproducibility and limitations

Artifact files: candidate trade ledger, rejected-signal ledger, cost-sensitivity table, matched-controls CSV, paired-comparisons CSV and summary JSON. The matched-control and paired-comparison files are empty because the control algorithm removed all candidates. The summary's standalone mean and bootstrap include the censored mark-to-market and are superseded by the closed-trade recalculation above.

No OI/positioning was joined in EXP-0051. No November data was used. No actual exchange fills were available.
