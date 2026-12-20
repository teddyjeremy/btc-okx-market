# EXP-0054 — mark/index basis × aggressive flow

**Status:** closed after corrected run; inconclusive due to severe matched-control attrition. No edge; no strategy promotion.  
**Instrument:** OKX BTC-USDT-SWAP perpetual.  
**Discovery:** October 2026 only. Oct 21–31 is previously inspected diagnostic data, not pristine OOS. November remains sealed.  
**Input:** existing EXP-0020 artifact 16876401106, which contains the EXP-0014 causal 5m panel and mark/index context. No raw archive rebuild.

## Question

When the perpetual mark/index premium becomes unusually positive or negative, does the direction of contemporaneous aggressive trade flow help distinguish continuation from basis normalisation or reversal? This tests a possible basis/hedging pressure footprint, not institutional identity.

## Frozen definitions

1. Basis is the EXP-0014 field `mark_index_premium_bps` = (mark close / index close − 1) × 10,000. The source is 1m mark/index data backward-as-of joined to the 5m panel with a 60-second lag.
2. Calculate a rolling z-score from the preceding 288 completed 5m observations only (minimum 96 observations), using the prior-only rolling mean and population standard deviation. Do not include the current observation in its reference distribution.
3. An event occurs when the current completed 5m basis z-score crosses above +1.5 or below −1.5 and the same completed 5m bar has nonzero aggregate signed trade flow.
4. Classify four mutually exclusive families: positive basis + buyer-initiated flow; positive basis + seller-initiated flow; negative basis + seller-initiated flow; negative basis + buyer-initiated flow. Flow sign is `signed_flow / total_flow`; it is an aggregate aggressor proxy, not an account identity.
5. Globally retain no more than one event every 180 minutes across all four families. No thresholds, lookbacks or event spacing are tuned after outcomes.

## Controls and inference

- Up to two controls per event, same UTC date and same 6-hour UTC block.
- Match on lagged prior completed-bar volatility, return, spread, bid/ask depth, ATR, prior basis z-score and prior flow ratio.
- Each control's full 180-minute forward window must be disjoint from every event window and every previously selected control window. Controls cannot be reused. Store event and control timestamps for audit.
- Report event support, matched support, active dates, mean/median, positive-return fraction, event-minus-control difference and both long/short stressed outcomes at 15, 30 and 60 minutes.
- Cluster uncertainty by UTC date with equal-day weighting and apply BH correction across all family × side × horizon × split comparisons.

## Interpretation gates

- Positive basis is not automatically bearish and negative basis is not automatically bullish; report both directions.
- A paired advantage is not a trade edge if the event group's own standalone outcome is negative or unstable.
- The basis/flow relation may be consistent with hedging, arbitrage, directional demand or venue-specific pressure; this dataset cannot identify which actor caused it.
- No liquidation inference: there is no direct historical liquidation feed.
- Outcomes inherit EXP-0014's spread-crossing plus 2bps stress proxy. They are not order-level fills and omit explicit fees, queue, latency, depth-walk impact and partial fills.
- Missing basis rows remain missing. The final eight hours of Oct 31 without trade coverage are excluded, not zero-filled.
- Oct 21–31 was previously inspected. It is a stability diagnostic, not independent validation.
- If event/control support is poor, windows cannot be made disjoint, or no stable standalone outcome exists, close with no edge. Do not relax thresholds or matching after results.

## Files

- Script: `scripts/analyze_exp0054_basis_flow.py`
- Workflow: `.github/workflows/exp0054-basis-flow.yml`
- Input panel artifact: EXP-0020 run 49532636873, artifact 16876401106.


## Final result

Corrected workflow [50638021562](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50638021562), artifact [17371270622](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50638021562/artifacts/17371270622), passed all workflow steps. The 8,800-row panel had 100% non-null basis values, but the strict design retained 141 de-overlapped events and matched only 9 (6.38%) with 12 unique control timestamps. The 32 summary cells had typically one or two matched events; cluster intervals, bootstrap p-values and BH q-values were null. No inference is possible. The family signs are rolling basis z-score deviations, not absolute premium signs. The first implementation is superseded because it used 60m spacing and allowed same-event control overlap; only the corrected 180m/disjoint implementation is reported. **Close as inconclusive; no edge. Do not relax the frozen design post hoc.** Full audit: [EXP-0054 results](EXP-0054-BASIS-FLOW-RESULTS-50638021562.md).
