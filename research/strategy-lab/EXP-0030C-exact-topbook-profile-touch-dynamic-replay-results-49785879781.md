# EXP-0030C exact top-of-book profile-touch replay — results

**Run:** [49785879781](https://github.com/teddyjeremy/btc-okx-market/actions/runs/49785879781)  
**Top-of-book extraction:** [49783281977](https://github.com/teddyjeremy/btc-okx-market/actions/runs/49783281977)  
**Artifact:** `exp0030c-profile-touch-replay-49785879781` (ID 16991809794)  
**Date recorded:** 2026-12-16

## Question

Do normal-source causal 1h/4h/24h volume-profile POC/VAH/VAL touch events, separated by reference and direction, produce better executable outcomes than same-reference matched controls when using structural stops and dynamic profile-target/trailing exits?

This is an October discovery experiment, not an independent validation. October 21–31 was previously inspected and is not pristine holdout.

## Data and execution audit

- Exact top-of-book extraction from the native OKX 50-level archive: 2,678,378 one-second rows.
- Coverage: 2026-09-30 23:59:59 UTC through 2026-10-31 23:59:59 UTC.
- Zero invalid quotes. Median and p95 gap 1s; maximum gap 21s; eight gaps >1s and seven >2s.
- Fields include observed best bid/ask prices and quantities, midpoint, spread, microprice, and 5-/10-level depth.
- The replay independently validated the exact topbook schema, the 8,800-row 5m panel and profile inputs.
- Entry is first exact quote strictly after completed 5m close (<=5s): long at ask, short at bid. Exit is long at bid / short at ask. This explicitly crosses the observed spread.
- The one-second quote sample does not guarantee queue position, fill size, latency, partial fills or market impact. Funding cashflows and account-specific fee tiers are absent. A small account's fillability is not guaranteed by top-of-book presence.

## Frozen replay

- Normal-source 1h/4h/24h POC/VAH/VAL touch labels only; long and short kept separate.
- Up to three same-reference matched controls from EXP-0030B v2, same UTC date and 30-minute bucket, using pre-event matching features.
- Structural stop buffers: 0.25, 0.50 or 1.00 times the completed 5m candle range beyond its low (long) / high (short).
- Exit styles: profile target; trailing stop activated only after +1R and kept 0.5R behind best executable-side price; or target-or-trail.
- 180 minutes is a safety cap, not the exit thesis.
- Costs tested at 0/1/2 bps per side fee and 0/1/2 bps extra round-trip slippage.

## Run accounting

The job completed all validation and replay stages. It processed 29,221 eligible cases (15,281 event cases and 13,940 control cases), producing 30,282 ledger trades across the configuration grid and 324 summary rows. It recorded 232,707 skipped case/config combinations: 229,515 overlap exclusions (121,971 event; 107,544 control), 3,061 path-gap exclusions (1,820 event; 1,241 control), 123 invalid-bar/entry exclusions and 123 invalid-risk exclusions. These are case/config skip counts, not unique market events. One-position-at-a-time overlap control is intentionally conservative and materially reduces the usable sample.

The ledger contains 13,723 event trade-config rows and 16,559 control trade-config rows. The same underlying cases recur across stop/exit/cost configurations; do not treat rows as independent observations.

## Main results

### 1. High win rate did not translate into robust profitability

At zero fee and zero extra slippage (but still crossing observed bid/ask):

- Event, 0.50-range buffer, target-or-trail, development Oct 1–20: 1,322 trades; mean +0.15 bps; median +2.59 bps; win rate 66.8%; average-win/average-loss ratio 0.51; profit factor 1.03; 10th percentile -19.45 bps. Daily-mean 95% CI [-0.79, +0.99] bps.
- Event, 1.00-range buffer, target-or-trail, development: 927 trades; mean +0.18 bps; median +3.55 bps; win rate 71.2%; average-win/average-loss ratio 0.42; profit factor 1.03; 10th percentile -25.44 bps. Daily-mean 95% CI [-1.29, +1.55] bps.
- Event, 0.25-range buffer, target-or-trail, development: 1,695 trades; mean +0.03 bps; win rate 63.9%; profit factor 1.01; 10th percentile -16.51 bps. Daily-mean CI [-0.89, +1.08] bps.

These are near-flat before fees. The high hit rates are bought with a poor average win/loss ratio and a substantial left tail. They do not establish a high-payoff strategy.

### 2. Ordinary costs erase the apparent edge

For the 0.50-range event target-or-trail configuration in development, mean falls from +0.15 bps gross to -1.85 bps with 1 bp fee per side (2 bps round trip), before extra slippage. Profit factor falls from 1.03 to 0.72; daily-mean 95% CI becomes [-2.77, -0.96] bps.

For the 1.00-range event target-or-trail configuration, mean falls from +0.18 to -1.82 bps at 1 bp fee per side; profit factor falls from 1.03 to 0.76. Adding 1 bp extra round-trip slippage takes the mean to -2.82 bps.

Across the development split, all event configurations ranked near the top at zero costs become negative under 1 bp/side fees. Under 2 bp/side fees and 2 bps extra round-trip slippage, the strongest zero-cost configurations are substantially negative. The small positive later-period exception (1.00-range trail) is only 206 trades, is highly variable, and falls to -0.25 bps mean at 2 bp/side fees even before extra slippage (95% daily CI crosses zero). No cost-robust configuration emerges.

### 3. Event versus matched controls: some gross differences, no stable tradable conclusion

Paired event-minus-control gross outcomes were bootstrapped by UTC day, separately by split. Observed bid/ask crossing is already included, but fees and extra slippage are not. Selected examples:

| Stop buffer | Exit | Oct 1–20 paired cases | Event minus control (bps) | Daily 95% CI | Oct 21–31 paired cases | Event minus control (bps) | Daily 95% CI |
|---:|---|---:|---:|---:|---:|---:|---:|
| 0.25 | target-or-trail | 267 | +2.51 | [+0.40, +4.61] | 145 | +0.34 | [-3.54, +4.19] |
| 0.25 | trail | 100 | +5.50 | [+0.43, +10.42] | 73 | +2.78 | [-1.09, +6.24] |
| 0.50 | target-or-trail | 188 | +2.48 | [-0.25, +5.38] | 104 | +2.44 | [-1.65, +6.76] |
| 1.00 | target-or-trail | 101 | -2.43 | [-7.67, +2.40] | 52 | +8.84 | [-0.10, +19.03] |

Some discovery-period matched differences are positive, but they are not stable in the previously inspected later segment. The larger-buffer later estimates have small samples and wide intervals. These are post hoc comparisons across many references/configurations; no multiplicity correction was applied. They cannot be promoted as a reliable edge.

## What we learned

1. **The execution audit mattered.** Midpoint-only replay could overstate results. Using actual best bid/ask confirms that spread crossing is already a meaningful drag even before fees.
2. **A high hit rate is not enough.** Several target-or-trail variants win around 64–71% of the time but average wins are only about 42–57% of average losses. The downside tail is large.
3. **Wider structural stops do not automatically improve expectancy.** They raise hit rates but permit larger losses; the average payoff ratio falls.
4. **The profile-touch event family is not yet a strategy.** Matched gross differences appear in parts of discovery, but later results are unstable and plausible costs erase the apparent advantage.
5. **Do not infer institutional intent.** A touch/reaction at a profile reference is an observable market pattern, not proof of a market maker's plan, stop hunting, or institutional positioning.

## Decision

**No strategy or exit configuration is promoted.** Do not deploy these rules manually or in a bot based on this October replay. No claim of >3:1 reward/risk or “sure trades” is supported.

## Next research steps

1. Audit the replay implementation against a small hand-calculated set of event paths, especially same-second stop/target ordering, target availability, stop gaps and trail activation. Confirm no optimistic intrasecond ordering assumptions.
2. Recompute paired event/control comparisons with a pre-specified small family of profile references and directions, multiplicity-aware inference, and event-day clustering across references.
3. Add funding cashflows using actual funding timestamps/rates where a position crosses a funding event; keep fee tiers explicit rather than assuming a single user fee.
4. Add depth-aware execution stress (walk the observed 5-/10-level book for stated order sizes) and quote staleness/latency sensitivity. Top-of-book is not proof that a whole order fills.
5. Freeze any surviving hypothesis and test on untouched later OKX dates. October 21–31 is not a holdout.
6. Keep the broader opponent-behaviour research separate: test whether price accepts/rejects profile levels alongside OI/positioning/taker flow and liquidity changes, without claiming those public footprints identify specific institutions.

## Reproducibility

- Top-of-book artifact: `exp0030c-topbook-1s-49783281977`, artifact ID 16994165586.
- Replay artifact: `exp0030c-profile-touch-replay-49785879781`, artifact ID 16991809794.
- Output files: `replay_summary.csv`, `paired_event_control.csv`, `skipped_event_audit.csv`, `trade_ledger.csv`, `metadata.json`.
- No raw data was modified. October coverage gaps remain gaps; no interpolation or zero-filling.
