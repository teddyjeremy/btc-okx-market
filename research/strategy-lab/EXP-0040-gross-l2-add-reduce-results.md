# EXP-0040 — gross displayed L2 additions and reductions: first results

**Scope:** OKX BTC-USDT-SWAP, October 1–31, 2026 only.  
**Workflow:** [49865725608](https://github.com/teddyjeremy/btc-okx-market/actions/runs/49865725608)  
**Artifact:** 17040943880 (518,855,365 bytes; 36 files)  
**Decision:** No tradable edge promoted. Continue with accounting audit and matched-control work.

## Coverage and execution

The October 5,000-level L2 replay completed successfully for all 31 daily archives.

- 2,678,400 one-second book states (86,400 per day).
- Each day contained 96 snapshots and 86,304 incremental updates.
- Every replayed second had a reconstructed midpoint.
- 55,772 extreme displayed-quantity change events.
- 278,850 forward-price outcome observations.
- All 31 UTC dates represented in the event summaries.

The script records positive quantity deltas as displayed additions and negative quantity deltas as displayed reductions, by bid/ask side and distance band. The artifact includes the daily/monthly gross accounting CSV, but the 518.9 MB ZIP exceeds the available file-materialization limit in this review environment. Therefore the month-wide native-quantity totals and reduction/addition ratios have **not yet been independently inspected** and are deliberately not quoted here.

## Forward response results

The event summaries use next-exact-second midpoint responses at 5, 15, 30, 60 and 300 seconds. They are event-conditioned descriptive responses, not matched-control estimates or executable trade results. Values below are mean gross bps and mean after the observed spread-crossing estimate plus an additional 2 bps stress.

| Event | Directional interpretation | Events | 5s gross / stressed | 60s gross / stressed | 300s gross / stressed |
|---|---:|---:|---:|---:|---:|
| Ask addition | Short | 14,041 | +0.113 / -1.899 bps | +0.201 / -1.811 bps | +0.266 / -1.747 bps |
| Ask reduction | Long | 13,585 | +0.137 / -1.875 bps | +0.144 / -1.868 bps | +0.018 / -1.994 bps |
| Bid addition | Long | 14,288 | +0.144 / -1.868 bps | +0.194 / -1.818 bps | +0.074 / -1.939 bps |
| Bid reduction | Short | 13,857 | +0.097 / -1.915 bps | +0.171 / -1.841 bps | +0.274 / -1.738 bps |

At 300 seconds, stressed win rates were approximately 37.8–38.4%; at 5 seconds they were only approximately 6.0–7.0%. The gross average response is small (about 0.02–0.27 bps in the displayed 5/60/300-second examples), while every family/horizon in the full 20-row summary has negative mean after spread plus 2 bps stress (roughly -1.74 to -1.99 bps).

The addition and reduction families are strikingly similar at these broad thresholds. This does **not** establish that additions and reductions are behaviourally identical; it says the current unconditioned event labels do not separate a useful directional response after the cost stress.

## Interpretation

1. A large displayed bid reduction is not a short signal by itself; a large ask reduction is not a long signal by itself. Their unconditional forward responses are too small to pay the stated stress.
2. A displayed bid addition or ask addition is also not a reliable standalone directional signal. A visible wall may be passive support/resistance, inventory management, repricing, or temporary displayed liquidity.
3. The current results do not establish spoofing, cancellation intent, market-maker identity, institutional positioning, or stop hunting.
4. A positive displayed quantity delta is a change in aggregate displayed size at a price level, not a count of newly placed orders. A negative delta can reflect executions, cancellations, amendments, repricing, or other state transitions.
5. These are not queue-aware fills. They omit queue priority, latency, partial fills, depth-walk impact, hidden reserve liquidity, account-specific fee tier and exact funding cashflows.

## What is not yet answered

The gross accounting CSV is present in the run artifact but its numerical rows still need direct inspection: monthly and daily gross additions/reductions, net displayed quantity change, reduction/addition ratios and active-second counts by side and distance band. No conclusion about whether the book was net adding or net reducing liquidity should be made until those figures are audited.

The next valid experiment should not repeat a simple wall/withdrawal event sweep. It should:

- audit the gross accounting output and daily coverage first;
- match extreme add/reduce events to controls from the same UTC date and 30-minute bucket, matched on pre-event spread, volatility, return and baseline depth;
- exclude event timestamps from control timestamps and use date-cluster bootstrap plus BH/FDR correction;
- match reductions against same-price/time aggressive trades where possible, labelling only the matched portion execution-associated and leaving the residual ambiguous;
- test nearby-price reappearance as **migration-consistent**, not proof the same order moved;
- test replenishment/absorption only when aggressive flow, price progress and subsequent quote response agree;
- use OI/positioning only on the supported October 13–31 hourly overlap, with the established conservative lag.

**Promotion rule:** no strategy edge unless the effect survives matched controls, date-cluster uncertainty, multiple-testing correction, exact quote-side replay and realistic fee/slippage/funding stress. October 21–31 has been inspected previously and is not a pristine holdout. November remains excluded from discovery and is reserved for later validation.


## Gross displayed-quantity accounting audit (completed)

The compact accounting CSV was independently extracted from the original 518.9 MB artifact by follow-up workflow [49896323919](https://github.com/teddyjeremy/btc-okx-market/actions/runs/49896323919), artifact 17045821413. It contained 12 monthly rows and 372 daily rows. All 12 side/band combinations reconciled exactly within numeric tolerance when the 31 daily rows were summed to the monthly rows.

| Distance band (cumulative) | Side | Gross added (native units) | Gross reduced (native units) | Net cumulative change | Reduction/addition |
|---:|---|---:|---:|---:|---:|
| 1 bps | Ask | 1.3858B | 1.2239B | +161.85M | 0.8832 |
| 1 bps | Bid | 1.3570B | 1.1978B | +159.12M | 0.8827 |
| 2 bps | Ask | 2.4430B | 2.2914B | +151.63M | 0.9379 |
| 2 bps | Bid | 2.4008B | 2.2443B | +156.58M | 0.9348 |
| 5 bps | Ask | 4.7940B | 4.8158B | -21.78M | 1.0045 |
| 5 bps | Bid | 4.7333B | 4.7228B | +10.50M | 0.9978 |
| 10 bps | Ask | 11.1391B | 11.3117B | -172.65M | 1.0155 |
| 10 bps | Bid | 10.6119B | 10.6845B | -72.64M | 1.0068 |
| 25 bps | Ask | 18.2946B | 18.2751B | +19.51M | 0.9989 |
| 25 bps | Bid | 19.2635B | 19.2465B | +17.02M | 0.9991 |
| 50 bps | Ask | 20.2448B | 20.2240B | +20.80M | 0.9990 |
| 50 bps | Bid | 21.2154B | 21.1963B | +19.09M | 0.9991 |

**Interpretation, with an important accounting caveat:** within the nearest 1–2 bps bands, cumulative gross displayed additions exceeded gross reductions on both sides. At 5 bps the totals were close to balanced; at 10 bps reductions modestly exceeded additions on both sides; at 25–50 bps the totals were again close to balanced. This is consistent with more frequent/large replenishment of displayed size close to the touch and roughly balanced churn farther out, but it is not proof of net book inventory growth, a stable liquidity-provider position, or directional intent.

The bands are **cumulative and overlapping** (e.g. 1 bps is included inside 2, 5, 10, 25 and 50 bps); do not sum rows across bands. Gross additions/reductions count repeated changes to the same price level over the month, so net cumulative change is not the same as the difference between beginning and ending book depth. Quantity changes also do not distinguish executions from cancellations, amendments or repricing. Daily-to-month reconciliation verifies aggregation arithmetic, not the economic interpretation.

The monthly accounting therefore gives a useful descriptive footprint: near-touch displayed quantity was added more than reduced in the cumulative 1–2 bps bands, while broader bands were nearly balanced or slightly reduction-heavy. It does not by itself provide a tradable signal. EXP-0041 will test whether this near-touch behaviour changes meaningfully under aggressive buyer/seller pressure, after matching and execution-cost checks.
