# EXP-0052 — large-print concentration versus fragmented aggressive flow

**Status:** completed; no edge; see [final results](EXP-0052-LARGE-PRINT-CONCENTRATION-RESULTS-50513527131.md). Corrected workflow [50513527131](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50513527131) passed and its artifact was audited. No strategy promoted.nd implemented; workflow [50509867795](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50509867795) is queued. No empirical result is available yet. Code: [analyze_exp0052_large_print_concentration.py](../../scripts/analyze_exp0052_large_print_concentration.py); workflow: [exp0052-large-print-concentration.yml](../../.github/workflows/exp0052-large-print-concentration.yml).  
**Discovery period:** October 2026 UTC only.  
**Instrument:** OKX BTC-USDT-SWAP perpetual.  
**Primary decision context:** completed 5-minute bars.  
**Purpose:** test whether concentration of aggressive trade size carries information beyond total traded quantity, signed imbalance and pre-event market state.

## Hypothesis

For 5-minute periods with comparable total source-0 traded quantity and comparable directional imbalance, periods where a larger share of quantity is executed in unusually large prints may have a different subsequent price response from periods where the same directional activity is fragmented across many smaller prints.

This is an aggregate-print footprint test. It cannot identify institutions, execution algorithms, individual traders, hidden orders or intent. A large print is not automatically an institutional trade.

## Data and source rules

- Raw October OKX trades from the Hugging Face archive, including the available pre-October context.
- Source 0 (normal public trades) is the primary population. Source 1/RPI is excluded from the primary test and remains separate.
- Trade side is used as the exchange-provided aggressor-side label; signed flow = buy quantity minus sell quantity.
- Q3 one-second market panel supplies midpoint, spread and top-10 depth. Only completed 5-minute aggregates are used for the event context.
- Keep native trade size units. Do not relabel native quantity as BTC or USD.
- UTC only. The final eight hours of October 31 are missing from the raw trade archive and are excluded by actual data availability, not filled.

## Frozen definitions

1. For each UTC date, calculate the 95th percentile of source-0 individual trade size using the **previous UTC date's** trades only. Assign that prior-day threshold to all 5m bars on the current date. This is causal and prevents a bar's own prints from setting its threshold.
2. For each completed 5m bar calculate total source-0 quantity, buy and sell quantity, trade count, large-print quantity share (individual trade size >= prior-day q95), maximum-print share, top-five-print share, and trade-size HHI.
3. Define directional imbalance as (buy quantity − sell quantity) / total quantity. Retain bars with absolute imbalance >= 0.20 and a valid prior-day threshold.
4. Define large-print concentration as large-print quantity share. Its high/low cutoffs are the trailing 7-day 80th/20th percentiles of completed 5m large-print share, calculated strictly before the current bar; require at least 288 prior 5m observations. The current bar is excluded from its own cutoff.
5. High-concentration events are bars at/above the trailing q80; fragmented-flow comparators are bars at/below trailing q20. Event direction is the sign of the source-0 signed quantity.
6. De-overlap each class and direction to at most one event per 60 minutes. Forward outcome windows are therefore not intentionally stacked within a class/direction.
7. Match high-concentration events to low-concentration comparators on the same UTC date and direction, within 180 minutes but at least 60 minutes apart, and same date-specific completed-5m volatility quintile. Select up to two nearest controls using pre-event features: log total quantity, absolute signed imbalance, 5m realized volatility, prior 5m return, spread and top-10 depth. A control can be used once and selected controls must be at least 60 minutes apart. Report support and match coverage; do not relax criteria after seeing outcomes.

## Outcomes

For each event and matched control, measure directional midpoint return from the completed event-bar close over 5, 15, 30 and 60 minutes; also report MFE/MAE where the one-second panel supports a continuous path. Report gross midpoint outcomes separately from a 60m approximate net diagnostic that crosses half-spread at entry and exit and assumes 1bp/side fee plus 1bp/side slippage. This is not a fill simulation.

Primary comparisons:
- High-concentration event versus its matched fragmented-flow control: paired difference in directional 60m midpoint return.
- Standalone high-concentration 60m directional midpoint and approximate net return.
- High versus low group outcomes at 5/15/30/60m, long and short separately.

Use UTC-day cluster bootstrap (8,000 resamples) and Benjamini-Hochberg correction across the predeclared eight primary family/horizon comparisons (2 directions × 4 horizons). Report medians, quantiles, sample sizes, active dates, match rates and cost sensitivity. Keep event and control distributions visible; a positive paired difference is not a tradable edge if the event group's own net expectancy is not positive.

## Decision gate

This is an event study, not a strategy promotion. It can nominate a distinct mechanism for a later frozen replay only if:
- sufficient event/control support exists across many UTC dates;
- the paired difference is stable with day-cluster uncertainty and multiplicity correction;
- the high-concentration group has a coherent directional path and positive standalone approximate net expectancy at the primary costs;
- results are not driven by one day, one session or a small number of outliers.

If those conditions fail, record the negative/inconclusive result and move on. Do not tune quantile thresholds, windows, event filters or matching after viewing results. No bot or live use.

## Known limitations

- Source-0 trades are public aggregate prints; large size is not a participant identity.
- Prior-day q95 is a coarse causal threshold and can adapt slowly to regime changes.
- A 5m concentration label may combine multiple participants and execution styles.
- One-second midpoint paths and spread-derived costs are approximations; no queue, latency, market impact or partial-fill model.
- Hourly OI/positioning is not used in this experiment. No inference about stops, liquidations, spoofing, cancellations or institutional intent.
- October 21–31 was previously inspected in earlier work and is not a pristine holdout. November remains sealed for future frozen validation.
