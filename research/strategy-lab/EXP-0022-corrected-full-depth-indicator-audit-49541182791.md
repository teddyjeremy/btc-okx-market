# EXP-0022 — Corrected 5,000-level execution audit of the frozen OBV + ATR replay

- **Workflow:** [49541182791](https://github.com/teddyjeremy/btc-okx-market/actions/runs/49541182791) — completed successfully.
- **Artifact:** `exp0022-full-depth-indicator-audit-49541182791` (artifact ID `16881575379`).
- **Source strategy replay:** EXP-0021, run [49536334613](https://github.com/teddyjeremy/btc-okx-market/actions/runs/49536334613).
- **Purpose:** determine whether the apparent EXP-0021 results materially change when entry and exit prices are estimated by walking the reconstructed 5,000-level book rather than using only the best bid/ask.
- **Decision:** execution audit only; no setup or indicator filter is promoted.

## 1. Main finding

The corrected reconstruction successfully matched every requested entry and exit event to a full 5,000-level book state. It does not reveal a large hidden execution-cost penalty for the tested sizes, but it also does not rescue the combined OBV + ATR filter as a robust strategy.

At 50 native units, after the existing 2 bps extra round-trip stress and an additional 2 bps per-side fee sensitivity:

- The combined OBV-high + ATR-low short configuration averaged **+0.23 bps at 60 minutes** in development (57 trades) and **+0.97 bps** in the previously inspected later segment (28 trades).
- At 120 minutes it averaged **+3.50 bps** in development (42 trades) and **+3.52 bps** later (24 trades).
- The simpler 4h-up-only comparator averaged **+0.70 / -0.80 bps** at 60 minutes (141 / 75 trades) and **+3.10 / +2.58 bps** at 120 minutes (83 / 49 trades).

The 60-minute combined-filter results are effectively near break-even under this cost sensitivity. The 120-minute means are positive but the sample is small, the later segment is not untouched validation, and the 120-minute horizon is still only a diagnostic inherited from EXP-0021—not a validated dynamic exit.

## 2. What was reconstructed and checked

The corrected run contains:

| Audit item | Result |
|---|---:|
| Daily 5,000-level book archives processed | 31 |
| Full snapshots per day | 96 |
| Incremental updates per day | 86,304 |
| Records replayed per day | 86,400 |
| Out-of-order timestamp transitions | 0 across all daily reconstructions |
| Frozen trades across both configurations and horizons | 499 |
| Entry states requested and written | 499 |
| Exit states requested and written | 499 |
| Total event states | 998 |
| Events with 5,000 bid and 5,000 ask levels | 998 / 998 |
| Maximum reconstructed-state age | 0.999 seconds |
| Sweep sizes | 1, 5, 10, 25, 50, 100, 250, 500, 1,000 native units |

The event-level join correction is important. The original EXP-0019 parser assigns event IDs locally within each UTC-day archive. EXP-0022 now keys the reconstruction using the event date plus the day-local event identity, rather than treating the local ID as globally unique. The corrected artifact has 998 audit rows, exactly 499 entry and 499 exit rows. Every one of the 31 daily metadata records reports all requested event states written and zero out-of-order timestamps.

All requested sizes were fully sweepable in the reconstructed static books. This means the requested quantity could be consumed from the displayed levels represented in the reconstructed state; it does **not** mean a live order would necessarily receive that fill.

## 3. How the execution estimate works

For the short trade, the entry sells into the bid book and the exit buys back from the ask book. For each requested size, the calculation walks the visible price levels and estimates a volume-weighted average execution price. The midpoint-to-sweep impact is deducted once at entry and once at exit.

The calculation deliberately does not subtract the old top-of-book spread a second time. It then applies:

1. The existing 2 bps extra round-trip stress.
2. A separate fee sensitivity of 0, 1 or 2 bps **per side**.
3. No funding debit or credit, because the historical funding cashflow semantics have not yet been validated for this exact contract representation.

The native unit sizes are retained as native exchange units. They must not be described as BTC, USD notional or a particular account position size until the historical contract multiplier and quantity semantics have been independently verified.

## 4. Results at 50 native units

The following table includes the 2 bps extra round-trip stress and 2 bps per-side fee sensitivity. It also includes the static book-walk impact.

| Configuration | Horizon | Period | Trades | Mean net bps | Median bps | Win rate | Profit factor |
|---|---:|---|---:|---:|---:|---:|---:|
| OBV + ATR | 60m | Development | 57 | +0.23 | +0.69 | 52.6% | 1.02 |
| OBV + ATR | 60m | Later, previously inspected | 28 | +0.97 | +0.53 | 50.0% | 1.17 |
| 4h-up-only | 60m | Development | 141 | +0.70 | -0.08 | 49.6% | 1.05 |
| 4h-up-only | 60m | Later, previously inspected | 75 | -0.80 | +1.97 | 52.0% | 0.94 |
| OBV + ATR | 120m | Development | 42 | +3.50 | +2.89 | 57.1% | 1.24 |
| OBV + ATR | 120m | Later, previously inspected | 24 | +3.52 | +5.41 | 58.3% | 1.39 |
| 4h-up-only | 120m | Development | 83 | +3.10 | -1.00 | 49.4% | 1.20 |
| 4h-up-only | 120m | Later, previously inspected | 49 | +2.58 | +6.27 | 55.1% | 1.14 |

The combined filter is not clearly superior to the comparator. At 60 minutes, both are close to flat after the stressed cost assumptions. At 120 minutes, the combined filter has slightly higher average returns in these samples, but the differences are small relative to the spread of individual outcomes and the number of trades is limited.

The positive 120-minute averages should not be mistaken for proof that holding for two hours is the right exit. These trades were inherited from a fixed-horizon replay. This audit did not test a structural stop, a behavioural invalidation, a liquidity-aware target, a trailing exit or a partial-profit rule.

## 5. What happens as order size increases?

At 1,000 native units, mean entry-plus-exit static book-walk cost was:

| Configuration | Horizon | Period | Mean depth cost |
|---|---:|---|---:|
| OBV + ATR | 60m | Development | 0.568 bps |
| OBV + ATR | 60m | Later, previously inspected | 0.362 bps |
| 4h-up-only | 60m | Development | 0.558 bps |
| 4h-up-only | 60m | Later, previously inspected | 0.441 bps |
| OBV + ATR | 120m | Development | 0.584 bps |
| OBV + ATR | 120m | Later, previously inspected | 0.492 bps |
| 4h-up-only | 120m | Development | 0.581 bps |
| 4h-up-only | 120m | Later, previously inspected | 0.390 bps |

At 1,000 native units and with the 2 bps round-trip stress but before the additional fee sensitivity, the combined-filter mean was +3.70 / +4.63 bps at 60 minutes and +6.98 / +7.07 bps at 120 minutes across development/later segments. The comparator was +4.17 / +2.81 bps at 60 minutes and +6.59 / +6.24 bps at 120 minutes.

The depth cost rises with requested size, as expected, but the results remain close between configurations. This does not show that OBV + ATR has a special execution advantage. The 1,000-unit figures are not directly interpretable as a real account size until contract units are verified.

## 6. Important cautions

This is a better execution-cost approximation than a best-bid/best-ask-only calculation, but it is still not a live fill simulator.

- The reconstructed book is a static state at the target timestamp. A real market order consumes liquidity and may change the book while it executes.
- Queue priority, order latency, partial fills, cancellations, hidden liquidity, replenishment during execution and order-induced market impact are not modelled.
- The book snapshots are reconstructed from periodic full snapshots plus incremental updates. The maximum state age at the requested event was 0.999 seconds, but this does not reveal the exact sub-second path between updates.
- Funding remains excluded.
- Contract quantity conversion remains unverified.
- The later October 21–31 segment has already been examined in previous experiments and is not a pristine holdout.
- These results cover only the previously selected short configurations. They do not establish a general market-wide participant-behaviour edge or say anything conclusive about the long side.

## 7. Research decision and next work

**No promotion.** EXP-0022 answers a narrow but important question: for the frozen trades and requested native sizes, the corrected 5,000-level book reconstruction is complete, and the static sweep cost is generally modest relative to the much larger variation in trade outcomes. The OBV + ATR filter still has not demonstrated a stable advantage over the simpler comparator.

The project should now stay focused on the EXP-0024 direction: discover independent market events across the full market, infer which side is vulnerable from observable behaviour, and test dynamic invalidation and profit-taking. The 60m and 120m exits in this audit are cost-audit horizons only. They must not become the final strategy's fixed exit rules.

The next evidence should come from the corrected EXP-0023 causal trade-print profiles and the full-market event catalogue: prior-high/low sweeps and reclaims, failed breakouts, absorption, effort-versus-price-progress deterioration, liquidity withdrawal/replenishment, and profile acceptance/rejection. For each event, the replay must freeze the reference level before the event, enter only after confirmation, define structural invalidation, and manage profit against subsequent market behaviour rather than a fixed clock.

Only setups that survive realistic costs, dynamic exits, parameter sensitivity and genuinely new-date validation should be retained. October alone cannot certify a repeatable edge.
