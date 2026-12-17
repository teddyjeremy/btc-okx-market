# EXP-0043 — First October catalogue results and audit

**Workflow:** [run 50090643372](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50090643372) — success  
**Artifact:** 17131814390  
**Source:** Q3 one-second BTC-USDT-SWAP midpoint panel  
**Discovery period:** October 2026 UTC

## Coverage and event counts

- 2,649,577 valid one-second midpoint records.
- Source timestamps span 2026-10-01 00:00:00 through 2026-10-31 15:59:59 UTC.
- 8,832 complete 5-minute bars passed the current bar-quality filter.
- 2,892 candidate events; all 31 October dates represented.
- All 2,892 entries used zero-second delay from the completed 5-minute signal close.
- The last eight hours of October 31 are absent from the source and are not zero activity.
- The catalogue artifact contains event-level CSV and Parquet, family summary CSV, and method/coverage JSON.

## First-pass family results

| Family | Side | Events | Median initial risk | 30m median MFE | 30m reach 2R | 60m median MFE | 60m reach 2R |
|---|---:|---:|---:|---:|---:|---:|---:|
| 12-bar high rejection | Short | 539 | 4.00 bps | 2.96R | 59.9% | 3.94R | 70.9% |
| 12-bar low rejection | Long | 572 | 3.97 bps | 2.87R | 58.0% | 3.89R | 66.1% |
| 12-bar breakout | Long | 450 | 37.10 bps | 0.26R | 2.2% | 0.48R | 4.9% |
| 12-bar breakdown | Short | 461 | 38.32 bps | 0.26R | 2.8% | 0.44R | 7.2% |
| Range expansion | Long | 468 | 26.72 bps | 0.42R | 9.6% | 0.60R | 15.8% |
| Range expansion | Short | 402 | 29.25 bps | 0.35R | 5.0% | 0.48R | 11.7% |

MFE is maximum favourable excursion reached at any point in the horizon, divided by the initial structural-risk proxy. It is not a realised return and does not establish that a target was reached before a stop.

Across all 2,892 events, the fraction whose path ever reached 1R / 2R / 3R was:
- 30m: 38.2% / 25.7% / 20.1%.
- 60m: 46.9% / 32.4% / 25.1%.
- 120m: 55.8% / 39.5% / 32.1%.
- 180m: 62.0% / 44.2% / 35.3%.

Those pooled percentages are descriptive only and mix event families with very different risk distances. They are not win rates.

## Important interpretation

The two rejection families are the strongest candidates for deeper investigation. Their median structural risk is only about 4 bps, so expressing later excursions in R makes the MFE figures look large. That does not mean a 4 bps stop is executable or robust: spread, fees, slippage, price noise and stop execution can overwhelm it. Their median MAE is also material: at 60m it is approximately -3.94R for high rejection and -3.89R for low rejection. This means many paths experienced substantial adverse excursion even though their maximum favourable excursion was large.

The breakout/breakdown families use a much wider opposite-range-edge stop (median about 37–38 bps), so their MFE in R is much smaller. Their 30m and 60m 2R reach rates are poor in this initial definition. This is evidence against treating every close outside a 12-bar range as a high-quality entry, not proof that all breakout trading is ineffective.

The current summary is not a sequential target-versus-stop test. MFE and MAE do not say which barrier was hit first. No dynamic exit, actual fill, fee, funding, impact, queue or marketable-order replay has been tested here.

## Quality and statistical limitations

1. Candidate events overlap in time and can cluster in the same market episode. Event counts are not independent sample counts. Inference needs event clustering and purged/non-overlapping controls.
2. October 21–31 was already inspected during earlier research, so this is not a pristine holdout. November remains reserved for frozen-rule validation.
3. MFE/MAE use one-second midpoint observations, not executable bid/ask fills. No fees or slippage are deducted.
4. The initial stop is a simple opposite edge of the previous 12-bar range. It is a measurement convention, not a selected stop rule.
5. A 4 bps median risk on rejection events is particularly vulnerable to spread and execution costs.
6. Forward windows near the end of the available archive can be incomplete; the event-level coverage flags must be honoured.
7. The workflow completed successfully, but the job step list did not include the intended synthetic pytest step. The tests exist in the repository but were not run by this workflow. Add and verify the test step before relying on the causal implementation.
8. The source ends at Oct 31 15:59:59 UTC; the final eight hours are missing, not inactive.

## Next required tests — EXP-0044

Do not promote a family from these MFE statistics. For rejection candidates, the next experiment must:

- Reconstruct each one-second path and calculate first passage: +1R/+2R/+3R before -1R, -1.5R or -2R, and stop-first rates.
- Test a volatility/spread-aware minimum stop distance and report the resulting reward:risk; do not assume a 4 bps stop is viable.
- Add spread, fee and slippage stresses, with entry at executable ask for longs / bid for shorts and exit at executable opposite side where the book permits.
- Compare each event with matched non-event controls on the same UTC date, time-of-day, volatility and prior-range context; purge overlapping forward windows.
- Report daily distribution, median, mean, tail losses, worst day, and date-clustered uncertainty, not only pooled medians.
- Derive time-to-target and time-to-invalidation from the path, then test dynamic trailing and invalidation policies on identical event cohorts.
- Add volume-profile and participant-flow conditioning only after this baseline is audited.

**Current conclusion:** rejection events are the best candidate family to investigate next; no trading edge is established and no strategy is promoted.
