# EXP-0039 — Dynamic flow-invalidation exit ablation results

## Decision

**No exit policy promoted. The failed-reclaim entry family remains rejected.** The causal opposing-flow exit was rarely activated and did not improve development-period expectancy. A conventional trailing exit lifted gross win rate and reduced the left-tail loss quantile, but did not produce positive expectancy or profit factor above 1 before fees. With 1bp fee per side plus 1bp extra round-trip slippage, every pooled policy/split remained negative.

This is an exit ablation on EXP-0035's already-rejected entry family. A better exit cannot create a validated entry edge. **Important comparison caveat:** this first replay updated the one-position-at-a-time lockout at each policy's actual exit time. That caused policy-specific entry cohorts, so the pooled exit-policy ranking is confounded. Treat these figures as descriptive only; EXP-0039B replays all policies on an identical, exit-independent cohort.

## Reproducibility and coverage

- Workflow [49856126345](https://github.com/teddyjeremy/btc-okx-market/actions/runs/49856126345) succeeded; artifact 17025404193.
- Code: `scripts/replay_exp0039_dynamic_flow_exits.py`; plan: `EXP-0039-dynamic-flow-exits-plan.md`.
- Panel: 2026-10-01 00:05 through 2026-10-31 16:00 UTC. 1-second topbook: 2026-09-30 23:59:59 through 2026-10-31 23:59:59 UTC.
- Catalogue: 1,835 qualifying rows; 1,655 unique event timestamps in executed trades. Ledger: 10,276 rows across configurations; skip audit: 11,744 attempts.
- Oct1–20 is development. Oct21–31 was previously inspected and is not a pristine holdout.
- Hourly OI/positioning partial-coverage limits remain in force; no missing OI or positioning observations were filled. This exit trigger uses completed 5m signed-flow/progress features.

## Frozen comparison

Entries and structural risk were held fixed from EXP-0035: failed-down at 1h/4h VAH and failed-up at 1h/4h VAL; immediate and next-completed-5m confirmation; long and short; event-range structural stop with 0.5× event-range buffer; nearest causal opposing profile target.

Only exit policy changed:
1. Target or structural stop.
2. Same, plus a 0.5R trailing stop activated after +1R favourable excursion.
3. Same, plus completed-5m opposing-flow invalidation after +0.5R favourable excursion. Trigger requires opposing signed flow at/above its past-only rolling 24h 75th percentile and aggressor-direction price progress at/below its past-only 25th percentile. Exit is at the first quote after that completed 5m close.

Entries/exits cross observed top-of-book. A complete 180-minute quote path and max 2-second quote gap are required; one position at a time per configuration. The 180-minute cap is a safety limit, not a time-exit thesis.

## Pooled results before additional fees and slippage

Observed bid/ask crossing is included; additional fee and slippage stresses are not.

| Exit policy | Split | Trades | Mean gross bps | Median bps | Win rate | Profit factor | 10th percentile bps | Median hold |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Target only | Oct1–20 | 2,170 | -0.312 | 1.806 | 58.0% | 0.947 | -18.55 | 6.22m |
| Target only | Oct21–31* | 1,136 | -0.267 | 2.436 | 58.1% | 0.962 | -21.33 | 6.63m |
| Target + flow invalidation | Oct1–20 | 2,192 | -0.343 | 1.834 | 58.3% | 0.941 | -18.53 | 6.25m |
| Target + flow invalidation | Oct21–31* | 1,163 | -0.091 | 2.575 | 58.7% | 0.987 | -21.02 | 6.58m |
| Target + trail | Oct1–20 | 2,339 | -0.136 | 2.361 | 62.8% | 0.975 | -17.69 | 5.43m |
| Target + trail | Oct21–31* | 1,276 | -0.102 | 3.174 | 63.6% | 0.984 | -20.60 | 6.03m |

*Oct21–31 was previously inspected, not independent validation.*

The trailing rule is the most encouraging exit-only diagnostic: win rate rises and the 10th-percentile outcome becomes less negative. But mean gross expectancy remains negative and profit factor remains below 1 in both periods. It fails even a pre-fee promotion threshold.

Flow invalidation is not consistent: slightly worse than target-only in development, less negative in the previously inspected segment. This cross-period difference is not robust evidence.

## Flow-trigger activation

Only **42 of 3,355** flow-policy trade rows exited by flow invalidation (~1.25%):
- Development: 23 (10 long, 13 short).
- Previously inspected later segment: 19 (10 long, 9 short).

The rule seldom coincided with an eligible position. The selected flow-exited subset had positive gross outcomes, but that is post-entry selection and is not proof of predictive power, absorption, or institutional intent.

The trail generated 428 trailing-stop exits across 3,615 rows. Its broader impact explains the higher win rate, but did not create positive expectancy.

## Cost sensitivity

Observed spread crossing is already included. Additional costs equal 2× per-side fee plus extra round-trip slippage.

| Exit policy | Split | 0 fee / 0 extra slip | 1bp/side + 1bp slip | 2bp/side + 2bp slip |
|---|---|---:|---:|---:|
| Target only | Oct1–20 | -0.312 | -3.312 | -6.312 |
| Target only | Oct21–31* | -0.267 | -3.267 | -6.267 |
| Target + flow invalidation | Oct1–20 | -0.343 | -3.343 | -6.343 |
| Target + flow invalidation | Oct21–31* | -0.091 | -3.091 | -6.091 |
| Target + trail | Oct1–20 | -0.136 | -3.136 | -6.136 |
| Target + trail | Oct21–31* | -0.102 | -3.102 | -6.102 |

Mean net bps per trade. At the middle stress, pooled win rates and profit factors also deteriorate; no policy/split is profitable.

## Skip and execution audit

The 11,744 skipped attempts comprise:
- 5,484 next-bar confirmations not met.
- 4,908 overlap skips from the one-position-at-a-time guard.
- 969 events without a causal opposing target.
- 338 quote-gap exclusions.
- 42 missing next bars.
- 3 invalid-risk cases.

Rows repeat market events across policy, direction and timing configurations; they are not independent trades. Quote-gap exclusions mean this is a conservative eligible subset. Because the lockout depended on each policy's exit time, the accepted entry sets differed by policy; this prevents a clean paired causal comparison. EXP-0039B corrects this by imposing a fixed 180-minute entry cooldown regardless of exit time.

## Participant-behaviour interpretation

This does not show that institutions or market makers deliberately trap traders, and it does not identify who generated the flow. The trigger is a public aggregate footprint. Its low activation rate says this particular conjunction — strong opposing flow plus weak aggressor-direction progress after a half-R favourable move — seldom coincided with eligible positions in this frozen sample.

The trail's higher win rate is consistent with harvesting some retracements after favourable movement, but negative expectancy and PF below 1 show it cannot compensate for the weak entry family. Keep entry quality and exit quality separate; do not let exit optimisation disguise an unprofitable entry.

## Limitations

- 1-second topbook crossing is not guaranteed execution.
- No queue priority, latency, partial fills, market impact, depth-walk fills, account-specific fee tier or exact funding cashflows.
- Aggregate signed flow cannot identify a participant or prove absorption.
- Oct21–31 was previously inspected, not a pristine holdout.
- Related configurations create multiple-testing risk.
- This is not an approved trading strategy or bot specification.

## Next research action

Retire this failed-reclaim family as an entry candidate and stop spending parameter-search budget on its exits. The next candidate must start from a stronger entry hypothesis supported by the joint sequence of price acceptance/rejection, aggressor effort versus price progress, liquidity response and lagged positioning where coverage exists. Freeze it before testing on genuinely unseen dates.
