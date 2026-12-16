# EXP-0039 — Frozen failed-reclaim entries, dynamic flow-invalidation exit ablation

## Motivation
EXP-0035 rejected failed profile reclaims as a robust entry edge. EXP-0038 showed that aggressive flow must be interpreted jointly with price progress, but its forward-horizon panel outcomes were not executable dynamic exits. This experiment does not reopen or optimize the failed-reclaim entry thesis. It asks whether a causal flow-deterioration exit changes risk on the exact same frozen entries.

## Frozen design
- Reuse the same EXP-0033B failed-down at 1h/4h VAH and failed-up at 1h/4h VAL event families as EXP-0035.
- Same immediate and next-completed-5m confirmation entries; long and short separately.
- Same structural stop beyond event sweep extreme by 0.5 × event range and same nearest causal opposing profile target.
- Compare only three exit policies: target+structural stop; target+structural stop+existing +1R/0.5R trailing rule; target+structural stop+flow invalidation.
- Flow invalidation may trigger only after +0.5R favourable excursion, at a completed 5m close, when opposite-side signed flow is at/above its past-only 24h rolling 75th percentile and aggressor-direction price progress is at/below its past-only 25th percentile. Exit at the first quote at/after that completed bar close.
- Exact 1s top-of-book quote-side entry/exit; full 180m path; max 2s quote gap; one position at a time per configuration.
- Report observed spread crossing plus 0/1/2bps per-side fees and 0/1/2bps extra round-trip slippage.

## Decision rule
This is an exit-policy ablation on an entry family already rejected in EXP-0035. A better exit cannot make a weak entry a validated edge. No promotion based on a positive subgroup or on later-October alone. Report all skips, exit reasons, costs and both date splits.

## Limitations
No queue priority, latency, partial fills, market impact, account-specific fee tier or exact funding cashflows. One-second topbook is not guaranteed execution. Flow invalidation is aggregate public data, not proof of absorption or participant identity. Oct21–31 is previously inspected, not a pristine holdout.
