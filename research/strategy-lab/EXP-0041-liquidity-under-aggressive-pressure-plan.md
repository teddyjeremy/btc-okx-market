# EXP-0041 — liquidity response to aggressive pressure

**Status:** design/preflight; no results yet.  
**Scope:** OKX BTC-USDT-SWAP, October 1–31, 2026 only. November is excluded. October 21–31 has already been inspected and is not a pristine holdout.

## Research question

When aggressive buyer or seller flow reaches the displayed book, which observable response follows?

1. displayed liquidity is consumed and price progresses;
2. displayed liquidity is replenished while aggressive flow continues and price makes little progress (absorption-consistent);
3. displayed liquidity is reduced without enough same-price aggressive trading to explain the reduction (unmatched-reduction proxy);
4. displayed liquidity appears at nearby prices after reducing at the original price (migration-consistent);
5. the book remains available and aggressive flow fails to move price (effort-without-progress).

The goal is to identify conditional market behaviour, not to infer the identity, intent or strategy of a specific participant.

## Data and timing

- Reconstruct the October 5,000-level L2 feed from daily snapshots and absolute-quantity updates, using exchange timestamps.
- Use normal public trade source 0 for primary visible-book matching. Keep RPI source 1 separate; do not use it to claim execution against displayed public depth.
- Join trades to the book at exact exchange timestamp and price. The matched amount is execution-associated; any excess reduction remains unexplained/ambiguous.
- Keep quantities in native OKX contract units. Do not convert unless the instrument contract multiplier is explicitly verified.
- Compute top-of-book and 1/5/10/25/50-bps bands using the pre-update midpoint, and retain both side and price-level identity.
- Require valid reconstructed book state before and after an update. Track snapshots, update counts, gaps, out-of-order timestamps, missing seconds and coverage by UTC day.
- Use 5-minute bars as the primary decision context. One-second order-book/trade events describe behaviour inside the 5-minute candle; 1m/15m/1h context must be completed and causally aligned.
- Hourly OI and positioning are partial: only join where the source is actually present (approximately October 13–31), with a conservative one-hour availability lag. Never fill earlier gaps or infer zero OI change.

## Predeclared event families

A. **Aggressive pressure:** trailing, past-only quantiles of buy/sell trade quantity and signed imbalance; exclude the current event from threshold estimation.

B. **Effort versus progress:** high aggressive volume with (i) high same-direction price progress, (ii) low progress, or (iii) reversal/close back inside the pre-event range.

C. **Consumption-associated reduction:** same-price/same-side book quantity reduction matched to aggressive trades in the relevant second. Record matched quantity and residual separately.

D. **Replenishment:** after matched execution-associated reduction, same price-level displayed quantity increases again within a predeclared short window while aggressive flow continues. Label this observed replenishment, not proof of a hidden iceberg or the same owner.

E. **Unmatched reduction:** reduction not matched by same-price normal-source aggressive prints within the exact matching window. This is an ambiguous residual, not a cancellation label.

F. **Nearby-price migration:** a reduction at one level followed by an increase within a narrow price-distance window. Label only migration-consistent; do not assert that the same order moved.

G. **Opposing-side response:** compare replenishment/reduction on the opposing side to distinguish one-sided pressure from two-sided repricing.

## Comparisons and inference

- Match each event to non-event controls on the same UTC date and 30-minute bucket, with similar pre-event spread, volatility, 5-minute return, baseline depth and time-of-day.
- Exclude every event timestamp from the control pool. Keep event clusters and control timestamps disjoint.
- Use non-overlapping event spacing and date-cluster bootstrap confidence intervals.
- Apply Benjamini-Hochberg false-discovery-rate correction across all declared event-family × direction × horizon comparisons.
- Report all sample counts, active dates, unmatched events, coverage and missing-data exclusions.
- Separate development (October 1–20) from the previously inspected October 21–31 segment. A sign reversal or broad confidence interval means no promotion.

## Outcomes

Describe forward midpoint response at 1, 5, 15, 30, 60 and 300 seconds for mechanism diagnostics, plus completed 5-minute decision outcomes at 1, 3, 5, 10, 15, 30, 60, 90, 120 and 180 minutes where continuous path coverage permits.

For any candidate that survives event-study controls, perform a separate quote-side replay: long entries cross the ask and exits cross the bid; shorts enter at the bid and exit at the ask. Include observed spread, 1/2 bps per-side fee scenarios, extra slippage, delay, stop/target sequencing and exact funding cashflow where settlement is crossed. Do not equate midpoint outcomes with executable returns.

## Promotion gates

No edge is promoted unless it:
1. has adequate active dates and event counts;
2. differs from matched controls with date-cluster uncertainty excluding zero;
3. survives BH/FDR correction;
4. has consistent sign in development and the previously inspected later-October segment;
5. survives quote-side replay and realistic cost stress;
6. is not dependent on a tiny subgroup, one exceptional day or one parameter value.

Even if all gates pass, October 21–31 is not pristine holdout data. A later unseen period must validate the frozen rule before any live use.

## Known limitations

Aggregate L2 does not identify owners or order IDs. Quantity reductions can arise from execution, cancellation, amendment, repricing or state changes. Displayed liquidity omits hidden reserve liquidity and queue priority. Public prints cannot reveal all internalised, off-book or hidden execution. No event family proves a market maker, institution, spoofing, stop hunting or liquidation intent. Historical liquidation feed is unavailable; liquidation references remain indirect proxies.

## Expected outputs

- daily reconstruction and coverage audit;
- exact trade-to-book matching ledger;
- event catalogue with matched and residual quantity;
- replenishment and nearby-price migration event tables;
- matched-control outcome table and date-cluster bootstrap;
- BH/FDR table;
- candidate-only quote-side replay and cost sensitivity;
- complete report and experiment-register entry, including null/failed tests.


## Implementation staging clarification (2026-12-16)

EXP-0041A is the first-stage, October-only aggregate response study implemented in `scripts/analyze_exp0041a_pressure_liquidity.py` and `.github/workflows/exp0041a-pressure-liquidity.yml`. It joins the EXP-0040 one-second side/band quantity-change series to the existing Q3 one-second signed-flow/depth panel. It tests high buyer/seller aggression with ask/bid additions or reductions, using matched low-pressure controls within the same UTC date and 30-minute bucket, date-cluster bootstrap and BH correction.

**EXP-0041A does not perform exact trade-to-price-level matching.** The EXP-0040 compact daily parquet stores second-level changes aggregated by side and cumulative distance band; it does not retain the individual touched price levels. Accordingly, EXP-0041A labels additions/reductions only as side-level replenishment/consumption proxies. It cannot distinguish execution from cancellation/amendment/repricing or prove same-price replenishment. The exact-price matching, residual attribution and migration hypotheses in the original design require a separate raw L2 + raw trade replay stage (EXP-0041B), and must not be claimed from EXP-0041A results.

EXP-0041A uses existing October artifacts only: EXP-0040 run 49865725608 and Q3 enriched run 49492606057. It does not access November data. October 21–31 remains previously inspected, not pristine holdout.
