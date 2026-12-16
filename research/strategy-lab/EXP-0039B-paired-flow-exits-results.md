# EXP-0039B — Paired dynamic exit comparison results

## Decision

**No exit policy is promoted.** The paired replay removes EXP-0039's policy-dependent entry-cohort confound, but all three policies remain negative even before adding fees. The opposing-flow invalidation rule is too rare to materially alter the result. The trailing policy is the least negative on this sample, but its paired improvement is small, statistically uncertain, and nowhere near enough to offset costs.

This is an exit ablation on the already-rejected EXP-0035 failed-reclaim entry family. It does not revive that entry hypothesis.

## Run and data

- GitHub Actions run: [49857429167](https://github.com/teddyjeremy/btc-okx-market/actions/runs/49857429167), successful.
- Artifact: `exp0039b-paired-flow-exits-49857429167` (artifact ID 17026524824).
- Inputs: EXP-0014 5m full-market panel, EXP-0023B causal profile features, EXP-0030C exact 1s topbook, and the frozen EXP-0033B reference-event catalogue.
- Panel coverage: 2026-10-01 00:05 through 2026-10-31 16:00 UTC.
- Topbook coverage: 2026-09-30 23:59:59 through 2026-10-31 23:59:59 UTC.
- Frozen event catalogue: 1,835 qualifying event rows. The replay generated 792 accepted trades per policy, 2,376 ledger rows total, across 545 unique event timestamps (359 development, 186 previously inspected later segment).
- Each policy has exactly the same entries: 520 development and 272 later-segment trades. The exported common-entry cohort contains 792 unique event/side/timing rows. The script asserts the three cohort sets are identical.
- 19,644 skipped event/configuration attempts were retained in the audit. These are not additional trades.

## Frozen comparison

Entry events: 1h/4h VAH failed-down and 1h/4h VAL failed-up; long/short; immediate or next-completed-5m confirmation. The event-range structural stop and nearest causal opposing profile target are unchanged.

Exit policies:
1. Target or structural stop.
2. Same, plus a 0.5R trailing stop activated after +1R favourable excursion.
3. Same, plus completed-5m opposing high-flow / weak-progress invalidation after +0.5R favourable excursion.

The flow rule uses only prior completed bars: opposing signed flow at or above the past-only rolling 24h 75th percentile, with aggressor-direction progress at or below its past-only rolling 25th percentile. Exit is at the first topbook quote at/after the completed 5m bar close.

To guarantee identical entry cohorts, the replay imposes a fixed 180-minute cooldown from each accepted entry, independent of when each exit policy closes. Full 180-minute quote paths are required; maximum quote gap is 2 seconds. Observed quote-side crossing is included, then fee/slippage sensitivities are applied.

## Main results — gross of added fee/slippage

All values below already reflect crossing the observed top-of-book spread.

| Exit policy | Trades | Mean bps | Median bps | Win rate | Profit factor | 10th percentile |
|---|---:|---:|---:|---:|---:|---:|
| Target only | 792 | -0.780 | +1.748 | 56.1% | 0.885 | -20.07 |
| + 0.5R trail after +1R | 792 | -0.538 | +2.444 | 61.7% | 0.912 | -19.43 |
| + flow invalidation | 792 | -0.825 | +1.772 | 56.4% | 0.876 | -19.94 |

The flow invalidation fired only **14 times in 792 trades (1.77%)**: 8 development and 6 later-segment. It therefore changed very few outcomes. It did not improve the aggregate mean or profit factor versus target-only.

The trail exited 95 trades; it improved average gross return by +0.242 bps per trade versus target-only, while 88.0% of paired trade outcomes were exactly unchanged. This small average difference is not robust: event-timestamp cluster bootstrap 95% intervals for the paired mean difference were [-0.70, +0.92] bps in development and [-0.27, +1.21] bps in the previously inspected later segment. Both include zero.

For flow invalidation versus target-only, paired mean differences were -0.223 bps development and +0.295 bps later; corresponding event-cluster bootstrap 95% intervals were [-0.84, +0.24] and [-0.54, +1.18] bps. Both include zero. The sign changes between segments.

## Cost sensitivity

| Added cost assumption | Target only mean | Trail mean | Flow invalidation mean |
|---|---:|---:|---:|
| 0 fee, 0 extra slip | -0.780 | -0.538 | -0.825 |
| 1 bp fee/side, 0 extra slip | -2.780 | -2.538 | -2.825 |
| 1 bp fee/side + 1 bp round-trip slip | -3.780 | -3.538 | -3.825 |
| 2 bp fee/side + 2 bp round-trip slip | -6.780 | -6.538 | -6.825 |

Profit factors at 1 bp fee/side plus 1 bp extra round-trip slippage were 0.541, 0.525 and 0.528 respectively. None approaches break-even. These are sensitivity assumptions, not a claim about the user's actual OKX fee tier.

## Development versus previously inspected dates

| Split / policy | N | Gross mean bps | Gross PF | Mean with 1bp/side fee |
|---|---:|---:|---:|---:|
| Oct 1–20 target only | 520 | -0.344 | 0.945 | -2.344 |
| Oct 1–20 trail | 520 | -0.202 | 0.963 | -2.202 |
| Oct 1–20 flow invalidation | 520 | -0.567 | 0.907 | -2.567 |
| Oct 21–31 target only | 272 | -1.614 | 0.795 | -3.614 |
| Oct 21–31 trail | 272 | -1.181 | 0.840 | -3.181 |
| Oct 21–31 flow invalidation | 272 | -1.319 | 0.827 | -3.319 |

Oct21–31 was already inspected during prior research and is **not** a pristine holdout. Its results are reported for stability diagnostics only.

## Interpretation

- The trail is the least-negative exit on this fixed cohort, but the paired improvement is small, most trades are unchanged, cluster intervals include zero, and even the zero-added-fee profit factor is below 1.
- The flow trigger is too sparse (14 activations) to serve as a reliable dynamic exit in this configuration. It is not evidence that large traders or market makers are absorbing or reversing flow.
- A win rate above 56% does not imply positive expectancy: the losses are larger than the wins. The mean, PF and lower-tail results remain negative.
- The event family's weak entry expectancy dominates. Exit tuning cannot manufacture a durable edge from an entry family already rejected in EXP-0035.
- This is a historical observational replay, not a live-fill simulation or evidence of participant identity.

## Output audit note

The first successful artifact's `exit_policy_summary.csv` omitted the fee and extra-slippage values from each row, making its repeated cost-sensitivity rows ambiguous. All cost results in this report were independently recomputed from the trade-level `trade_ledger.csv` using the documented formula: gross bps minus twice the per-side fee minus extra round-trip slippage. The script was patched in commit `eb6e31605f1d19aaf67f2c51066f90131314442c` to label both cost dimensions explicitly in future output. The numerical findings above come from the successful trade ledger, not from the ambiguous summary CSV.

## Limitations

- 1-second topbook quotes are not guaranteed fills. No queue priority, order latency, partial fills, market impact, depth-walk, or account-specific fee tier.
- Exact funding cashflows are not included in this replay. The earlier EXP-0036 audit found funding small relative to execution losses for the EXP-0035 family, but that is not a substitute for trade-by-trade funding here.
- Public aggregate signed flow cannot identify a trader, distinguish every execution from cancellation, or prove intent/absorption.
- October21–31 has been inspected already. No untouched validation month is present in this experiment.
- A fixed 180-minute cooldown is a cohort-control device, not a proposed live trading rule.

## Final disposition

**Reject all three exit policies for strategy promotion; retire the EXP-0035 failed-reclaim entry family from further exit optimization.** Keep the paired replay as a documented negative result. Next research should return to entry discovery: isolate a small number of structural event hypotheses with plausible asymmetry, preregister them, then test on genuinely unseen data with exact quote-side execution and realistic costs. Do not continue sweeping trail distances or flow quantiles on this same October sample.
