# EXP-0036 — Exact OKX funding cashflow audit of corrected EXP-0035 replay

## Decision

**Funding does not change the EXP-0035 decision. No candidate is promoted.** Only 210 of 6,921 simulated trades (3.03%) crossed an actual funding settlement. The average funding adjustment was very small relative to the negative price-execution results. At 1 bp fee per side plus 1 bp extra round-trip slippage, no development configuration was positive after funding; 6 of 32 later-October configurations were positive, but this segment was already inspected and those results do not establish out-of-sample performance.

## Data and timestamp audit

- Corrected source ledger: EXP-0035 run [49833610447](https://github.com/teddyjeremy/btc-okx-market/actions/runs/49833610447), artifact 17017895157.
- Funding source: `raw/okx/funding/2026/10/BTC-USDT-SWAP-fundingrates-2026-10.zip` from `ndeda/btc-okx-market-data`.
- Parsed 93 actual funding records, from 2026-09-30 16:00 UTC through 2026-10-31 08:00 UTC.
- Source fields: `funding_time`, `funding_rate`; rate magnitude passed the decimal-unit guard (absolute rate <= 1%).
- Funding payment applied only when settlement timestamp is strictly after entry and at or before exit.
- Formula in bps of constant notional: long = `-funding_rate × 10,000`; short = `+funding_rate × 10,000`.
- Positive funding charges longs and credits shorts; negative funding reverses the sign.
- Exact settlement timestamps were used, not the as-of-forward-filled panel feature.

## Coverage and magnitude

- 6,921 ledger rows audited.
- 210 trades crossed at least one settlement (3.03%); all crossed exactly one settlement.
- 6,711 trades crossed none.
- Among the 210 settlement-exposed trades, mean funding cashflow was -0.0788 bps, median -0.1663 bps, 25th percentile -0.5494 bps, 75th percentile +0.4326 bps, range [-1.00,+1.00] bps.
- The 93-record archive begins before October and ends at Oct31 08:00 UTC. Trade paths end within the available market-data window, so no trade in this ledger crossed a later settlement.

## Results at 1 bp fee per side + 1 bp extra round-trip slippage

There are 32 configurations in each period. These configuration rows overlap in event timestamps and are not independent tests.

| Split | Positive configurations | Total | Mean of configuration mean returns after funding |
|---|---:|---:|---:|
| Oct1–20 development | 0 | 32 | -3.19 bps |
| Oct21–31 previously inspected | 6 | 32 | -2.79 bps |

The mean funding adjustment across configuration means was -0.0006 bps in development and -0.0088 bps in the later diagnostic segment. It changed individual configuration means by between -0.0259 and +0.0226 bps in development, and -0.1143 to +0.0567 bps later. Funding therefore does not explain the failed results.

Example, 1h VAH failed-down, immediate entry, target-or-trail, labelled long:
- Development: n=205, mean -2.22 bps after funding, PF 0.67, win rate 51.7%, daily 95% interval [-3.25,-0.15].
- Later October: n=110, mean -4.54 bps after funding, PF 0.55, win rate 42.7%, daily 95% interval [-7.28,-0.29].

The counter-side short in the same event family was also negative:
- Development: n=291, mean -3.62 bps, PF 0.41.
- Later October: n=146, mean -2.96 bps, PF 0.49.

## Interpretation

1. Funding is not the reason these failed-reclaim configurations lost money. Their weakness is primarily in the price/entry/exit path and trading costs.
2. Only a small fraction of these short-duration trades crossed funding settlements. For this particular replay, spread crossing and execution quality matter much more than funding.
3. Funding remains useful for longer-held positions and as a positioning/crowding context variable, but a funding extreme is not proof of who is crowded or who will be forced to close.
4. A funding receipt should never be used to rescue a price-only setup that has no robust execution advantage.

## Limitations

- Funding cashflow is normalized to constant notional; no position scaling or partial closes.
- No account-specific fee tier; fee and extra slippage remain sensitivities.
- No queue priority, latency, partial fills or depth-walk market impact.
- Multiple configurations reuse the same events and are not independent.
- Oct21–31 is previously inspected, not a pristine holdout.
- This is a cost audit, not a new signal search.

## Next research priority

Return to participant sequences and use funding as context, not as the primary trigger. Combine aggressive initiation, price progress, opposing depth response, lagged OI/top-trader positioning, and acceptance/rejection at frozen prior-bar references. Keep missing hourly positioning missing before its coverage start. Require matched controls, correction for multiple tests, globally non-overlapping event windows and exact quote replay before any candidate is considered.
